-- Rounds played in the first 14 days, bucketed, per variant (Looker Studio histogram).
CREATE OR REPLACE VIEW `{{dataset}}.v_rounds_distribution` AS
SELECT
  version,
  LEAST(DIV(sum_gamerounds, 10) * 10, 200) AS rounds_bucket,
  COUNT(*) AS players,
  COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY version) AS share_of_variant
FROM `{{dataset}}.v_players`
WHERE NOT is_outlier
GROUP BY version, rounds_bucket;
