-- Poisson bootstrap of the 7-day retention difference, entirely in SQL.
-- Each player gets a Poisson(1) weight in each of 1,000 replicates, drawn deterministically
-- from a hash of (userid, replicate) through the inverse Poisson(1) CDF. Weighted rates per
-- replicate give the bootstrap distribution; its 2.5th and 97.5th percentiles are the CI.
CREATE OR REPLACE TABLE `{{dataset}}.bootstrap_retention_7` AS
WITH draws AS (
  SELECT
    p.is_treatment,
    CAST(p.retention_7 AS INT64) AS y,
    rep,
    MOD(ABS(FARM_FINGERPRINT(CONCAT(CAST(p.userid AS STRING), '-', CAST(rep AS STRING)))), 1000000) / 1000000 AS u
  FROM `{{dataset}}.v_players` AS p
  CROSS JOIN UNNEST(GENERATE_ARRAY(1, 1000)) AS rep
),
weighted AS (
  SELECT
    rep,
    is_treatment,
    y,
    CASE
      WHEN u < 0.367879 THEN 0
      WHEN u < 0.735759 THEN 1
      WHEN u < 0.919699 THEN 2
      WHEN u < 0.981012 THEN 3
      WHEN u < 0.996340 THEN 4
      WHEN u < 0.999406 THEN 5
      ELSE 6
    END AS w
  FROM draws
),
per_rep AS (
  SELECT
    rep,
    SUM(IF(is_treatment, w * y, 0)) / SUM(IF(is_treatment, w, 0))
      - SUM(IF(NOT is_treatment, w * y, 0)) / SUM(IF(NOT is_treatment, w, 0)) AS diff
  FROM weighted
  GROUP BY rep
)
SELECT rep, diff FROM per_rep;

CREATE OR REPLACE VIEW `{{dataset}}.v_bootstrap_retention_7_ci` AS
SELECT
  COUNT(*) AS replicates,
  AVG(diff) AS mean_diff,
  APPROX_QUANTILES(diff, 1000)[OFFSET(25)] AS ci_low,
  APPROX_QUANTILES(diff, 1000)[OFFSET(975)] AS ci_high,
  COUNTIF(diff < 0) / COUNT(*) AS share_below_zero
FROM `{{dataset}}.bootstrap_retention_7`;
