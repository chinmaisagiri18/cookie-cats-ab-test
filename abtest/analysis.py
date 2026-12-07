"""Run the full analysis and write results/results.json.

Pre-registered plan (decided before looking at outcomes, see README):
  primary metric     7-day retention (long-term engagement is what the gate placement risks)
  secondary metrics  1-day retention, rounds played in 14 days
  alpha              0.05 two-sided; Holm correction across the two secondary metrics
  guardrail          sample ratio mismatch (SRM) check on the 50/50 split
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from abtest import data, stats

RESULTS = Path("results")


def srm_bound(df: pd.DataFrame, metric: str = "retention_7") -> dict:
    """If the SRM came from players missing from the smaller arm, how much could it move the primary result?

    Adds the 'missing' players back to the under-filled arm, all retained (best case for that arm) or none
    retained (worst case), and re-runs the test. If both extremes agree with the main result, the SRM
    cannot explain it away.
    """
    n_c = int((df["version"] == data.CONTROL).sum())
    n_t = int((df["version"] == data.TREATMENT).sum())
    k = abs(n_c - n_t) // 2
    x_c = int(df.loc[df["version"] == data.CONTROL, metric].sum())
    x_t = int(df.loc[df["version"] == data.TREATMENT, metric].sum())
    out = {"missing_players_assumed": k, "arm_filled": data.CONTROL if n_c < n_t else data.TREATMENT}
    for label, retained in (("all_missing_retained", True), ("none_missing_retained", False)):
        if n_c < n_t:
            r = stats.two_proportion(x_c + (k if retained else 0), n_c + k, x_t, n_t)
        else:
            r = stats.two_proportion(x_c, n_c, x_t + (k if retained else 0), n_t + k)
        out[label] = {"diff": r["diff"], "p_value": r["p_value"], "ci_low": r["ci_low"], "ci_high": r["ci_high"]}
    return out


def run(csv: Path = data.RAW, out: Path = RESULTS, boot_reps: int = 10_000, mean_reps: int = 2_000) -> dict:
    df = data.load(csv)
    dq = data.quality_report(df)
    c = df[df["version"] == data.CONTROL]
    t = df[df["version"] == data.TREATMENT]
    res: dict = {"data_quality": dq}

    res["srm"] = stats.srm_test(len(c), len(t))
    res["srm_bound"] = srm_bound(df)

    tests = {}
    for m in ("retention_7", "retention_1"):
        x_c, x_t = int(c[m].sum()), int(t[m].sum())
        r = stats.two_proportion(x_c, len(c), x_t, len(t))
        r["bootstrap"] = stats.bootstrap_proportion_diff(x_c, len(c), x_t, len(t), reps=boot_reps)
        r["bayes"] = stats.bayes_beta_binomial(x_c, len(c), x_t, len(t))
        r["mde_80_power"] = stats.mde_two_proportion(r["rate_control"], len(c), len(t))
        tests[m] = r

    rc = c.loc[~c["is_outlier"], "sum_gamerounds"].to_numpy()
    rt = t.loc[~t["is_outlier"], "sum_gamerounds"].to_numpy()
    rounds = {
        "mean_control": float(rc.mean()), "mean_treatment": float(rt.mean()),
        "median_control": float(np.median(rc)), "median_treatment": float(np.median(rt)),
        "bootstrap_mean": stats.bootstrap_mean_diff(rc, rt, reps=mean_reps),
        "mann_whitney": stats.mann_whitney(rc, rt),
        "outliers_excluded": int(df["is_outlier"].sum()),
    }
    tests["sum_gamerounds"] = rounds

    res["primary"] = {"metric": "retention_7", **tests["retention_7"]}
    res["secondary"] = {"retention_1": tests["retention_1"], "sum_gamerounds": rounds}
    res["secondary_holm"] = stats.holm({"retention_1": tests["retention_1"]["p_value"],
                                        "sum_gamerounds": rounds["mann_whitney"]["p_value"]})

    # descriptive only: bands are post-treatment
    bands = pd.cut(df["sum_gamerounds"], [-1, 0, 29, 39, 99, np.inf],
                   labels=["0", "1-29", "30-39", "40-99", "100+"])
    eb = (df.assign(band=bands).groupby(["version", "band"], observed=True)
          .agg(players=("userid", "size"), retention_7=("retention_7", "mean")).reset_index())
    eb["share"] = eb["players"] / eb.groupby("version")["players"].transform("sum")
    res["engagement_bands"] = eb.to_dict("records")

    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(res, indent=2, default=_json))
    return res


def _json(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return str(o)


if __name__ == "__main__":
    r = run()
    p = r["primary"]
    print(f"SRM p={r['srm']['p_value']:.4f}; 7-day retention {p['rate_control']:.4f} -> {p['rate_treatment']:.4f} "
          f"(diff {p['diff']:+.4f}, 95% CI {p['ci_low']:+.4f} to {p['ci_high']:+.4f}, p={p['p_value']:.4f})")
