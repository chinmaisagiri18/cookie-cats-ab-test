-- Retention by how far players got, per variant. DESCRIPTIVE ONLY:
-- rounds played happen after assignment and the gate itself changes them, so comparing
-- variants within a band is not a randomised comparison (post-treatment conditioning).
CREATE OR REPLACE VIEW `{{dataset}}.v_engagement_bands` AS
SELECT
  version,
  engagement_band_order,
  engagement_band,
  COUNT(*) AS players,
  COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY version) AS share_of_variant,
  AVG(CAST(retention_1 AS INT64)) AS retention_1_rate,
  AVG(CAST(retention_7 AS INT64)) AS retention_7_rate
FROM `{{dataset}}.v_players`
GROUP BY version, engagement_band_order, engagement_band;
