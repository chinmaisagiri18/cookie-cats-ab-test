-- Sample ratio mismatch: is the 50/50 split what we actually got?
-- Chi-square with 1 degree of freedom; p = erfc(sqrt(chi2 / 2)).
-- BigQuery has no normal CDF, so erfc uses the Abramowitz-Stegun 7.1.26 approximation (error < 1.5e-7).
CREATE OR REPLACE VIEW `{{dataset}}.v_srm_check` AS
WITH counts AS (
  SELECT
    COUNTIF(version = 'gate_30') AS n_control,
    COUNTIF(version = 'gate_40') AS n_treatment,
    COUNT(*) AS n
  FROM `{{dataset}}.v_players`
),
chi AS (
  SELECT
    *,
    POW(n_control - n / 2, 2) / (n / 2) + POW(n_treatment - n / 2, 2) / (n / 2) AS chi2
  FROM counts
),
erfc AS (
  SELECT *, SQRT(chi2 / 2) AS x, 1 / (1 + 0.3275911 * SQRT(chi2 / 2)) AS t FROM chi
)
SELECT
  n_control,
  n_treatment,
  n_control / n AS share_control,
  chi2,
  t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429))))
    * EXP(-x * x) AS p_value
FROM erfc;
