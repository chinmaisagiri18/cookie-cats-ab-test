import json
import math
from pathlib import Path

import pytest
from scipy import stats as sps

from abtest import analysis, data, report, sql_runner, stats

FIX = Path(__file__).parent / "fixtures" / "sample_players.csv"


def test_two_proportion_matches_textbook():
    r = stats.two_proportion(200, 1000, 150, 1000)
    p = 350 / 2000
    z = (0.15 - 0.20) / math.sqrt(p * (1 - p) * (2 / 1000))
    assert r["z"] == pytest.approx(z)
    assert r["p_value"] == pytest.approx(2 * sps.norm.sf(abs(z)))
    assert r["ci_low"] < r["diff"] < r["ci_high"] < 0


def test_srm():
    assert stats.srm_test(5000, 5000)["p_value"] == pytest.approx(1.0)
    r = stats.srm_test(44700, 45489)
    assert r["p_value"] == pytest.approx(sps.chisquare([44700, 45489]).pvalue)


def test_holm():
    out = stats.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert out["a"]["p_adjusted"] == pytest.approx(0.03)
    assert out["c"]["p_adjusted"] == pytest.approx(0.06)
    assert out["b"]["p_adjusted"] == pytest.approx(0.06)  # monotone: never below the previous step


def test_mde_shrinks_with_n():
    assert stats.mde_two_proportion(0.2, 10_000, 10_000) < stats.mde_two_proportion(0.2, 1_000, 1_000)


def test_bootstrap_agrees_with_wald():
    w = stats.two_proportion(2000, 10000, 1900, 10000)
    b = stats.bootstrap_proportion_diff(2000, 10000, 1900, 10000, reps=20_000)
    assert b["ci_low"] == pytest.approx(w["ci_low"], abs=0.002)
    assert b["ci_high"] == pytest.approx(w["ci_high"], abs=0.002)


def test_load_flags_outlier():
    df = data.load(FIX)
    assert df["is_outlier"].sum() == 1
    dq = data.quality_report(df)
    assert dq["duplicate_userids"] == 0 and dq["unknown_versions"] == []


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    out = tmp_path_factory.mktemp("results")
    return out, analysis.run(FIX, out, boot_reps=2000, mean_reps=200)


def test_bigquery_sql_matches_python(results):
    """The BigQuery SQL, transpiled to DuckDB, must give the same numbers as the Python analysis."""
    _, r = results
    con = sql_runner.run_duckdb(FIX)
    srm = con.sql("SELECT * FROM ab.v_srm_check").df().iloc[0]
    assert srm["chi2"] == pytest.approx(r["srm"]["chi2"], rel=1e-9)
    assert srm["p_value"] == pytest.approx(r["srm"]["p_value"], abs=1e-6)  # erfc approximation
    t = con.sql("SELECT * FROM ab.v_retention_tests").df().set_index("metric")
    for m, py in (("retention_7", r["primary"]), ("retention_1", r["secondary"]["retention_1"])):
        for k in ("rate_control", "rate_treatment", "diff", "z", "ci_low", "ci_high"):
            assert t.loc[m, k] == pytest.approx(py[k], rel=1e-6, abs=1e-9), (m, k)
        assert t.loc[m, "p_value"] == pytest.approx(py["p_value"], abs=1e-6)
    boot = con.sql("SELECT * FROM ab.v_bootstrap_retention_7_ci").df().iloc[0]
    assert boot["replicates"] == 1000
    assert boot["ci_low"] == pytest.approx(r["primary"]["ci_low"], abs=0.01)
    assert boot["ci_high"] == pytest.approx(r["primary"]["ci_high"], abs=0.01)
    vs = con.sql("SELECT * FROM ab.v_variant_summary").df()
    assert int(vs["players"].sum()) == r["data_quality"]["players"]
    eb = con.sql("SELECT SUM(players) AS n FROM ab.v_engagement_bands").df()
    assert int(eb["n"].iloc[0]) == r["data_quality"]["players"]


def test_srm_bound_brackets_main_result(results):
    _, r = results
    b = r["srm_bound"]
    lo = min(b["all_missing_retained"]["diff"], b["none_missing_retained"]["diff"])
    hi = max(b["all_missing_retained"]["diff"], b["none_missing_retained"]["diff"])
    assert lo <= r["primary"]["diff"] <= hi


def test_report(results, tmp_path):
    out, _ = results
    report.run(out, FIX, tmp_path / "docs", tmp_path / "memo")
    assert "## Result" in (tmp_path / "docs" / "findings.md").read_text()
    assert (tmp_path / "memo" / "decision_memo.md").read_text().startswith("# Decision memo")
    json.loads((out / "results.json").read_text())
