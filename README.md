# Cookie Cats A/B test: does a later gate keep more players?

**Live dashboard:** [Tableau Public](https://public.tableau.com/views/Cookie_Cats_AB_Test/CookieCatsABTest)

In the mobile puzzle game Cookie Cats, players hit a **gate** that makes them wait or pay before they continue.
The studio tested moving the first gate from **level 30 (control)** to **level 40 (treatment)** with 90,189 new players.

## Result

**Keep the gate at level 30.** Moving it to level 40 **lowered 7-day retention from 19.02% to 18.20%**
(−0.82 percentage points, 95% CI −1.33 to −0.31, p = 0.0016). The chance that level 40 is better is 0.08%.

| | gate_30 | gate_40 | Difference | p (Holm) |
|---|---:|---:|---:|---:|
| **7-day retention (primary)** | 19.02% | 18.20% | **−0.82 pp** | **0.0016** |
| 1-day retention | 44.82% | 44.23% | −0.59 pp | 0.102 |
| Rounds in 14 days (mean) | 51.3 | 51.3 | −0.04 | 0.102 |

**What makes this more than a t-test.** The traffic split came out 49.56% / 50.44%, and a **sample ratio mismatch
check flags it (p = 0.009)**. I bounded how much that could matter. Adding the "missing" control players back as
all-retained or none-retained still leaves level 30 ahead in both cases (−1.53 pp and −0.65 pp). So the imbalance
alone does not explain the result, but it would be raised with engineering before the next test.

![Retention by variant](docs/figures/retention_by_variant.png)

Full write-up: [`docs/findings.md`](docs/findings.md). One-page decision: [`memo/decision_memo.md`](memo/decision_memo.md).

## The plan, fixed before looking at outcomes

| | |
|---|---|
| Primary metric | 7-day retention. The gate's risk is long-term churn, not the first session |
| Secondary | 1-day retention, rounds played (14 days), Holm-corrected as a family |
| Test | Two-sided two-proportion z-test, α = 0.05; bootstrap and Bayesian (Beta-Binomial) as checks |
| Guardrail | Sample ratio mismatch (χ² against 50/50) |
| Power | Minimum detectable effect at 80% power = 0.73 pp, so the test was sized to see a change this big |
| Not causal | Retention by "rounds played" band is post-treatment and shown as descriptive only |

## Two engines, one answer: BigQuery SQL and Python

The statistics are computed twice and checked against each other on every push:

- **BigQuery SQL** (`sql/`). Views for the variant summary, the SRM χ², the z-tests with CIs and p-values (normal CDF
  via an Abramowitz-Stegun erfc, since BigQuery has none), and a **1,000-replicate Poisson bootstrap written entirely
  in SQL** (`FARM_FINGERPRINT` hashing, `GENERATE_ARRAY`, `APPROX_QUANTILES`). These views feed Looker Studio.
- **Python** (`abtest/`): scipy-based tests, a bootstrap, a Bayesian posterior, the MDE, the SRM bound, figures, and the memo.
- **CI** transpiles the BigQuery SQL to DuckDB with sqlglot, runs it, and asserts it matches Python.

```
data/raw/cookie_cats.csv
   ├─► BigQuery: players ─► v_players ─► v_variant_summary · v_srm_check · v_retention_tests
   │                                    · bootstrap_retention_7 · v_rounds_distribution · v_engagement_bands
   │                                         └─► Looker Studio report (looker/README.md)
   └─► Python: abtest.analysis ─► results/results.json ─► abtest.report ─► docs/findings.md, memo/, figures
```

## Run it

```bash
make setup && source .venv/bin/activate
make all                                              # fetch data, analyse, write report
make sql                                              # the BigQuery SQL, locally on DuckDB
make bigquery DATASET=your-project.ab_cookie_cats     # load to BigQuery and create the views
make test
```

## Data

90,189 players, one row each: `userid`, `version` (gate_30 / gate_40), `sum_gamerounds` (first 14 days),
`retention_1`, `retention_7`. From the DataCamp project *Mobile Games A/B Testing with Cookie Cats* (data from
Tactile Entertainment), also on Kaggle. Not redistributed here; `make data` fetches a public copy.
One record with 49,854 rounds in 14 days is excluded from the rounds metric only.
`tests/fixtures/sample_players.csv` is **synthetic**.
