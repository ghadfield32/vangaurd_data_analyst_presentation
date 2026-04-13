# BI Handoff

## Recommendation

Use Tableau for the final assignment submission.

Reasoning:
- The role description explicitly emphasizes advanced Tableau capability.
- The case prompt says the team predominantly works in SQL, Tableau, and Python.
- Tableau is the cleaner match for a polished interview readout with a small number of curated presentation tables.

Use Power BI only as a fallback if you already have a stronger personal workflow there and need faster layout iteration.

## Export Process

Run:

```bash
uv run vanguard-export-bi
```

This writes:
- Tableau-ready CSVs to `outputs/tables/tableau/`
- Power BI-ready Parquet files to `outputs/tables/power_bi/`

## Tableau Load Pattern

Recommended files:
- `campaign_funnel_summary.csv`
- `campaign_balance_diagnostics.csv`
- `hypothesis_tests.csv`
- `data_quality_findings.csv`
- `segment_performance.csv`
- `stage_reconciliation.csv`

Steps:
1. Open Tableau Desktop.
2. Connect using the Text File connector.
3. Load one curated CSV at a time from `outputs/tables/tableau/`.
4. Build each dashboard from the curated gold-layer tables instead of connecting Tableau directly to the raw workbook.
5. Use `campaign_funnel_summary.csv` for funnel views and campaign KPI cards.
6. Use `campaign_balance_diagnostics.csv` and `data_quality_findings.csv` for experiment-QA views.
7. Use `hypothesis_tests.csv` for confidence interval and significance annotation tables.
8. Use `segment_performance.csv` for targeting and follow-up segment cuts.
9. Use `stage_reconciliation.csv` for the process-and-controls appendix slide.

Recommended Tableau dashboard set:
1. Executive funnel and key recommendation.
2. Experiment QA and randomization validity.
3. Segment drilldown and targeting recommendations.

## Power BI Load Pattern

Recommended files:
- `ab_population.parquet`
- `campaign_funnel_summary.parquet`
- `campaign_balance_diagnostics.parquet`
- `hypothesis_tests.parquet`
- `data_quality_findings.parquet`
- `segment_performance.parquet`
- `stage_reconciliation.parquet`

Steps:
1. Open Power BI Desktop.
2. Use the Parquet connector.
3. Load the curated gold-layer Parquet files from `outputs/tables/power_bi/`.
4. Keep any DAX logic minimal; primary KPI definitions should remain in the pipeline/dbt layer.
5. Use Power BI only for presentation visuals, not for redefining the experiment logic.

## Modeling Rule

The BI layer is a consumption layer only.

Do not:
- recalculate enrollment definitions differently in Tableau or Power BI
- recreate experiment filters manually in the dashboard tool
- hide data-quality issues from the stakeholder-facing version

Do:
- consume the gold-layer outputs as the source of truth
- annotate the experiment-quality caveats directly in the dashboard
- keep visual metrics tied back to documented KPI definitions in `VANGUARD_PROJECT.md`
