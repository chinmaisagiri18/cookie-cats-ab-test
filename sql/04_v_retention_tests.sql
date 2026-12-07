-- Two-proportion z-tests for 1-day and 7-day retention (treatment gate_40 minus control gate_30).
-- z uses the pooled SE (the test); the 95% CI uses the unpooled SE (the estimate).
CREATE OR REPLACE VIEW `{{dataset}}.v_retention_tests` AS
WITH long AS (
  SELECT 'retention_1' AS metric, is_treatment, CAST(retention_1 AS INT64) AS y FROM `{{dataset}}.v_players`
  UNION ALL
  SELECT 'retention_7' AS metric, is_treatment, CAST(retention_7 AS INT64) AS y FROM `{{dataset}}.v_players`
),
agg AS (
  SELECT
    metric,
    COUNTIF(NOT is_treatment) AS n_c,
    SUM(IF(NOT is_treatment, y, 0)) AS x_c,
    COUNTIF(is_treatment) AS n_t,
    SUM(IF(is_treatment, y, 0)) AS x_t
  FROM long
  GROUP BY metric
),
rates AS (
  SELECT
    *,
    x_c / n_c AS p_c,
    x_t / n_t AS p_t,
    (x_c + x_t) / (n_c + n_t) AS p_pool
  FROM agg
),
z AS (
  SELECT
    *,
    p_t - p_c AS diff,
    (p_t - p_c) / SQRT(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t)) AS z,
    SQRT(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t) AS se
  FROM rates
),
erfc AS (
  SELECT *, ABS(z) / SQRT(2) AS x, 1 / (1 + 0.3275911 * ABS(z) / SQRT(2)) AS t FROM z
)
SELECT
  metric,
  n_c AS players_control,
  n_t AS players_treatment,
  p_c AS rate_control,
  p_t AS rate_treatment,
  diff,
  diff / p_c AS relative_lift,
  z,
  t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429))))
    * EXP(-x * x) AS p_value,
  diff - 1.959963985 * se AS ci_low,
  diff + 1.959963985 * se AS ci_high
FROM erfc;
