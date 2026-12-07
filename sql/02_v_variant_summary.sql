-- Headline metrics per variant (Looker Studio scorecards and the summary table).
CREATE OR REPLACE VIEW `{{dataset}}.v_variant_summary` AS
SELECT
  version,
  COUNT(*) AS players,
  COUNT(*) / SUM(COUNT(*)) OVER () AS share_of_players,
  COUNTIF(retention_1) AS retained_1,
  COUNTIF(retention_7) AS retained_7,
  AVG(CAST(retention_1 AS INT64)) AS retention_1_rate,
  AVG(CAST(retention_7 AS INT64)) AS retention_7_rate,
  AVG(IF(is_outlier, NULL, sum_gamerounds)) AS mean_rounds_excl_outlier,
  COUNTIF(sum_gamerounds = 0) / COUNT(*) AS share_zero_rounds,
  COUNTIF(is_outlier) AS outliers
FROM `{{dataset}}.v_players`
GROUP BY version;
