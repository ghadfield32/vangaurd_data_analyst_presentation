# Data Model

## Grain by Layer

- `data/raw/*`: sheet grain exactly as delivered in the workbook.
- `data/bronze/*`: raw sheet grain plus lineage columns.
- `data/silver/demos.parquet`: one row per advisor.
- `data/silver/web_events.parquet`: one row per deduplicated web event.
- `data/silver/web_funnel.parquet`: one row per advisor with web-entry and welcome-page rollups.
- `data/silver/enrollment_status.parquet`: one row per advisor with enrollment chronology.
- `data/silver/advisor_experiment_base.parquet`: one row per advisor with experiment-ready flags.
- `data/gold/campaign_funnel_summary.parquet`: one row per campaign and KPI.
- `data/gold/campaign_balance_diagnostics.parquet`: one row per baseline metric for A vs B balance review.
- `data/gold/hypothesis_tests.parquet`: one row per KPI tested for Email A vs Email B.
- `data/gold/segment_performance.parquet`: one row per segment value and campaign with KPI counts and rates.
- `data/gold/stage_reconciliation.parquet`: one row per dataset-stage checkpoint showing row preservation or expected reduction.

## Primary KPI Definitions

- `opened_email_flag`: `open_dt` is populated.
- `clicked_email_flag`: `click_dt` is populated.
- `entered_web_experience_flag`: advisor appears anywhere in `web_data`.
- `started_web_process_flag`: advisor reached the `welcome` page.
- `pre_experiment_enrollment_flag`: first enrollment date is before `2020-07-30`.
- `post_experiment_enrollment_flag`: first enrollment date is on or after `2020-07-30`.

## Analysis Population

The primary causal comparison should be Email A versus Email B. The `Did not receive email` group should remain visible in descriptive QA outputs, but it should not be treated as the clean control group unless the business confirms the instrumentation and assignment behavior are valid.
