-- One row per player with analysis flags. Base view for every other query and for Looker Studio.
CREATE OR REPLACE VIEW `{{dataset}}.v_players` AS
SELECT
  userid,
  version,
  version = 'gate_40' AS is_treatment,
  sum_gamerounds,
  retention_1,
  retention_7,
  -- 14 days x ~700 rounds a day: above this the record is not a plausible human player
  sum_gamerounds > 10000 AS is_outlier,
  CASE
    WHEN sum_gamerounds = 0 THEN 1
    WHEN sum_gamerounds < 30 THEN 2
    WHEN sum_gamerounds < 40 THEN 3
    WHEN sum_gamerounds < 100 THEN 4
    ELSE 5
  END AS engagement_band_order,
  CASE
    WHEN sum_gamerounds = 0 THEN '0 rounds'
    WHEN sum_gamerounds < 30 THEN '1-29 rounds (before gate 30)'
    WHEN sum_gamerounds < 40 THEN '30-39 rounds (between the gates)'
    WHEN sum_gamerounds < 100 THEN '40-99 rounds'
    ELSE '100+ rounds'
  END AS engagement_band
FROM `{{dataset}}.players`;
