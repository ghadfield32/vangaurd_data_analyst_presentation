# Direct Indexing Email Campaign: A/B Experiment Readout

> **Interview slot:** 9:30am — Vanguard Financial Advisor Services
> **Deliverable:** 10-15 minute presentation
> **Assignment:** Evaluate whether Email A or Email B drives higher DI enrollment; identify which advisor segments respond most strongly.

## Business Question

Which email variant (A or B) drives higher engagement and enrollment in Vanguard's Direct Indexing product, and are the experiment results trustworthy enough to act on?

## Assignment Overview

Vanguard ran an email A/B experiment targeting Financial Advisors eligible for Direct Indexing (DI). The goal is to determine:

1. Whether the email campaign drove statistically significant differences in web engagement and enrollment between variants A and B.
2. Which advisor demographic and behavioral segments responded most strongly to each variant.
3. Whether the experiment design is sound enough (balanced, uncontaminated) to support a business decision.

The deliverable is a 10-15 minute data analyst presentation covering experiment quality, funnel analysis, A/B test results, and segment-level findings.

## Dataset

Three tabs from a single Excel workbook (`data/raw/workbook/raw_data.xlsx`):

| Tab | Rows | Description |
|-----|------|-------------|
| `demos` | 41,767 | One row per advisor; contains campaign assignment (A/B/control), demographics, enrollment eligibility flags |
| `web_data` | 77,304 | Web engagement events per advisor; 54,789 exact duplicate rows (multi-event per advisor) |
| `enroll_data` | 164 | Enrollment records; 21 exact duplicates; 69 pre-experiment records |

**Notable raw-stage data quality findings:**
- 2,213 advisors flagged `Did not receive email` still have an `open_dt` — treated as a data anomaly, documented, not patched.
- 1,119 advisors flagged `Did not receive email` still have a `click_dt`.
- 69 enrollment records pre-date the experiment window.

## Pipeline Architecture

```
raw_data.xlsx
    |
    v
[Stage 1] Extract raw      -> data/raw/extracted/{demos,web_data,enroll_data}.{csv,parquet}
    |
    v
[Stage 2] Build bronze     -> data/bronze/{demos,web_data,enroll_data}.parquet
    |                         (row-preserving landing + lineage columns)
    v
[Stage 3] Build silver     -> data/silver/{demos,web_events,web_funnel,enrollment_status,advisor_experiment_base}.parquet
    |                         (typed, deduped, advisor-level experiment base)
    v
[Stage 4] Build gold       -> data/gold/*.parquet + vanguard_case.duckdb
    |                         (funnel KPIs, A/B test results, segment tables, QA tables)
    v
[Stage 5] dbt              -> sources -> staging -> intermediate -> marts
    |
    v
[Stage 6] BI export        -> outputs/tables/ (Tableau/Power BI ready)
```

## Module Structure

```
src/vanguard_case/
├── config/
│   └── paths.py                    # canonical project paths and directory creation
├── contracts/
│   └── workbook_contract.py        # sheet contracts, enums, experiment dates, KPI constants
├── io/
│   └── workbook.py                 # workbook reads, sheet exports, artifact helpers, JSON writes
├── validation/
│   ├── workbook_checks.py          # schema, null, duplicate, and cross-table checks
│   └── kpi_checks.py               # campaign balance diagnostics and experiment-quality findings
├── analysis/
│   └── ab_readout.py               # funnel summaries, A/B tests, segmentation, stage reconciliation
└── pipelines/
    ├── extract_raw_workbook.py     # split workbook tabs into raw assets
    ├── build_bronze.py             # land raw-preserving bronze with lineage
    ├── build_silver.py             # type, dedupe, join, build advisor experiment base
    ├── build_gold.py               # produce KPI, A/B, QA, segment, reconciliation outputs
    └── export_bi_assets.py         # export curated gold for Tableau / Power BI
```

## How to Run

```bash
uv sync

# Stage 1: extract workbook tabs
uv run vanguard-extract-raw

# Stage 2: land bronze
uv run vanguard-build-bronze

# Stage 3: build silver (advisor experiment base)
uv run vanguard-build-silver

# Stage 4: build gold (KPI + A/B readout)
uv run vanguard-build-gold

# Stage 5: dbt (semantic layer)
cd dbt && dbt run && dbt test

# Stage 6: BI export
uv run vanguard-export-bi
```

## dbt Layer

| Layer | Role |
|-------|------|
| `sources` | Points to silver-layer Parquet outputs |
| `staging` | Thin pass-through; only layer that references `source()` |
| `intermediate` | A/B population filter, campaign funnel rollups |
| `marts` | Stakeholder-facing readout tables for Tableau / Power BI / slide decks |

## Observed Pipeline Results

| Stage | Table | Rows |
|-------|-------|------|
| Raw | demos | 41,767 |
| Raw | web_data | 77,304 |
| Raw | enroll_data | 164 |
| Bronze | demos | 41,767 (exact match) |
| Bronze | web_data | 77,304 (exact match) |
| Bronze | enroll_data | 164 (exact match) |

Bronze lineage columns: `source_row_number`, `source_sheet_name`, `source_workbook_name`, `bronze_loaded_at`, `bronze_row_hash`.

## Key Validation Rules

- Bronze row counts must exactly match raw extracted counts — any mismatch is a pipeline defect.
- Experiment anomalies (pre-experiment enrollments, non-recipients with open/click events) are documented as findings, never silently dropped or patched.
- `market_share_pct` equivalent KPIs are `NULL` where denominator is zero, not zero (no market present != zero share).
- Cross-table key checks: orphan `part_id` values in `web_data` or `enroll_data` relative to `demos` are flagged.

## Project Layout

```
di_email_ab_experiment/
├── PIPELINE_GUIDE.md              # full execution guide and status log
├── README.md                      # this file
├── pyproject.toml
├── uv.lock
├── data/
│   ├── raw/
│   │   ├── workbook/              # raw_data.xlsx (original, do not modify)
│   │   └── extracted/             # tab-level CSV + Parquet exports
│   ├── bronze/                    # row-preserving landing tables
│   ├── silver/                    # typed, deduped, conformed tables
│   ├── gold/                      # KPI and experiment mart tables
│   ├── reference/                 # static supporting artifacts
│   └── validation/                # JSON QA summaries per stage
├── dbt/                           # dbt project (sources -> staging -> intermediate -> marts)
├── docs/
│   ├── analysis/                  # data model and analytical approach notes
│   ├── presentation/              # DECK_OUTLINE.md, speaker notes
│   ├── reference/                 # case prompt PDF
│   └── validation/                # written validation standards
├── notebooks/
├── outputs/
│   ├── figures/
│   ├── reports/
│   └── tables/
├── src/vanguard_case/
└── tests/
```
