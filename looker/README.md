# Looker Studio report

The report reads the BigQuery views that `make bigquery` creates, so the numbers in the report are the SQL results.
Looker Studio and the BigQuery sandbox are both free. The sandbox needs a Google account, not a credit card.

## Setup (one time)

1. In the [Google Cloud console](https://console.cloud.google.com/), create a project, for example `cookie-cats-ab`. BigQuery opens in sandbox mode.
2. Install the Google Cloud CLI and sign in: `gcloud auth application-default login`.
3. Run `make bigquery DATASET=cookie-cats-ab.ab_cookie_cats`. This loads the CSV and creates every view in `sql/`.
4. In [Looker Studio](https://lookerstudio.google.com/), create a blank report and add the BigQuery views below as data sources.

## Pages

| Page | Data source | Charts |
|---|---|---|
| 1. Result | `v_retention_tests`, `v_variant_summary` | Scorecards: 7-day retention per variant, difference, p-value. Bar chart of retention by variant. Table with the CI columns. |
| 2. Trust checks | `v_srm_check`, `v_bootstrap_retention_7_ci` | Scorecards: split share and SRM p-value (conditional colour red if p < 0.01). Bootstrap CI table. |
| 3. Engagement (descriptive) | `v_rounds_distribution`, `v_engagement_bands` | Line chart of `share_of_variant` by `rounds_bucket`, one line per version. Table of retention by band, with a text box saying bands are post-treatment and not a causal comparison. |

Style: one colour per variant on every page (gate_30 blue, gate_40 orange), and percentages shown with one decimal.
Put the decision memo's first sentence as a text box at the top of page 1.

Share the report as "Anyone with the link can view" and put the link in the main README.
