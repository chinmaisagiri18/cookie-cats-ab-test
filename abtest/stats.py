"""Statistical tests used in the analysis. Pure functions, unit-tested."""
from __future__ import annotations

import numpy as np
from scipy import stats


def srm_test(n_control: int, n_treatment: int, expected_share: float = 0.5) -> dict:
    """Sample ratio mismatch: chi-square goodness of fit against the planned split."""
    n = n_control + n_treatment
    exp = np.array([n * expected_share, n * (1 - expected_share)])
    obs = np.array([n_control, n_treatment])
    chi2 = float(((obs - exp) ** 2 / exp).sum())
    return {"n_control": n_control, "n_treatment": n_treatment, "share_control": n_control / n,
            "chi2": chi2, "p_value": float(stats.chi2.sf(chi2, df=1))}


def two_proportion(x_c: int, n_c: int, x_t: int, n_t: int, alpha: float = 0.05) -> dict:
    """Two-sided z-test (pooled SE) and a Wald CI for the difference treatment - control (unpooled SE)."""
    p_c, p_t = x_c / n_c, x_t / n_t
    p_pool = (x_c + x_t) / (n_c + n_t)
    se_pool = np.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z = (p_t - p_c) / se_pool
    se = np.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    zc = stats.norm.ppf(1 - alpha / 2)
    diff = p_t - p_c
    return {"rate_control": p_c, "rate_treatment": p_t, "diff": diff, "relative_lift": diff / p_c,
            "z": float(z), "p_value": float(2 * stats.norm.sf(abs(z))),
            "ci_low": float(diff - zc * se), "ci_high": float(diff + zc * se)}


def bootstrap_proportion_diff(x_c, n_c, x_t, n_t, reps: int = 10_000, alpha: float = 0.05, seed: int = 0) -> dict:
    """Non-parametric bootstrap of a difference in proportions.

    Resampling n Bernoulli outcomes with replacement gives Binomial(n, p_hat) successes,
    so this draws binomials directly: identical to resampling rows, and fast.
    """
    rng = np.random.default_rng(seed)
    bc = rng.binomial(n_c, x_c / n_c, reps) / n_c
    bt = rng.binomial(n_t, x_t / n_t, reps) / n_t
    d = bt - bc
    return {"ci_low": float(np.quantile(d, alpha / 2)), "ci_high": float(np.quantile(d, 1 - alpha / 2)),
            "share_below_zero": float((d < 0).mean())}


def bootstrap_mean_diff(a, b, reps: int = 2_000, alpha: float = 0.05, seed: int = 0) -> dict:
    """Bootstrap CI for mean(b) - mean(a)."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    d = np.empty(reps)
    for i in range(reps):
        d[i] = rng.choice(b, b.size).mean() - rng.choice(a, a.size).mean()
    return {"diff": float(b.mean() - a.mean()), "ci_low": float(np.quantile(d, alpha / 2)),
            "ci_high": float(np.quantile(d, 1 - alpha / 2))}


def mann_whitney(a, b) -> dict:
    r = stats.mannwhitneyu(b, a, alternative="two-sided")
    # common-language effect size: P(random treatment player plays more than random control player)
    auc = r.statistic / (len(a) * len(b))
    return {"u": float(r.statistic), "p_value": float(r.pvalue), "prob_treatment_higher": float(auc)}


def holm(pvalues: dict[str, float], alpha: float = 0.05) -> dict[str, dict]:
    """Holm-Bonferroni adjustment across a family of tests."""
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m = len(items)
    out, running = {}, 0.0
    for i, (k, p) in enumerate(items):
        adj = min(1.0, max(running, (m - i) * p))
        running = adj
        out[k] = {"p_value": p, "p_adjusted": adj, "significant": adj < alpha}
    return out


def mde_two_proportion(p_base: float, n_c: int, n_t: int, alpha: float = 0.05, power: float = 0.8) -> float:
    """Smallest absolute difference detectable with the given power (normal approximation)."""
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    return float(z * np.sqrt(p_base * (1 - p_base) * (1 / n_c + 1 / n_t)))




def bayes_beta_binomial(x_c, n_c, x_t, n_t, draws: int = 200_000, seed: int = 0) -> dict:
    """Beta(1,1) priors. Probability treatment beats control, and the expected loss of each choice
    (how much retention we expect to give up, in absolute terms, if we pick it and are wrong)."""
    rng = np.random.default_rng(seed)
    c = rng.beta(1 + x_c, 1 + n_c - x_c, draws)
    t = rng.beta(1 + x_t, 1 + n_t - x_t, draws)
    return {"prob_treatment_better": float((t > c).mean()),
            "expected_loss_choose_treatment": float(np.maximum(c - t, 0).mean()),
            "expected_loss_choose_control": float(np.maximum(t - c, 0).mean())}
