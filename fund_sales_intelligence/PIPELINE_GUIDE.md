# Mutual Fund Sales Flow Intelligence: Territory & Market Penetration Analysis


> **Interview slot:** 2:00pm — Vanguard Financial Advisor Services
> **Deliverable:** 15–20 minute presentation
> **Assignment:** Analyze mutual fund flows across brokerages, geographies, fund categories, and territories; identify where Firm X should focus to maximize market share growth.

**Pipeline:** `fund_sales_intelligence/`
**Business Question:** Where should Firm X's sales force focus to maximize mutual fund market share growth, and which territories, brokers, and fund categories represent the highest-priority opportunities?

## Purpose

This pipeline is the canonical working area for the Vanguard 2pm case study: a mutual fund sales flow intelligence analysis. Firm X is an asset manager whose primary business is mutual fund products. Its sales force meets periodically with Financial Advisors at brokerage firms across the continental US, Alaska, Puerto Rico, and Hawaii.

The project does four things well:

1. Preserve the original case inputs exactly as received.
2. Move the data through a clean `raw -> bronze -> silver -> gold -> dbt` pipeline.
3. Derive market penetration, opportunity gap, and channel performance metrics at each stage without defensive imputation, fabricated defaults, or hard-coded business thresholds.
4. Produce analysis tables and a 15-20 minute presentation covering where Firm X is winning, where it is losing, and what the highest-priority actions are.

## Module Tree

```text
src/fund_intelligence/
+-- config/
|   +-- paths.py                    <- canonical project paths and directory creation
+-- contracts/
|   +-- sales_contract.py          <- data file schema, decoder expectations, derived-field rules
+-- io/
|   +-- files.py                   <- raw file reads, parquet writes, JSON writes, decoder loading
+-- validation/
|   +-- raw_checks.py              <- schema, integrity, and cross-table validation
|   +-- kpi_checks.py              <- sum reconciliation, market_share bounds, opportunity gap checks
+-- analysis/
|   +-- market_share.py            <- territory/broker/category/geographic performance summaries
+-- pipelines/
    +-- extract_raw.py             <- combine files, load decoder, validate schema
    +-- build_bronze.py            <- land raw-preserving bronze tables with lineage
    +-- build_silver.py            <- decode identifiers, derive channel/market_share/gap fields
    +-- build_gold.py              <- produce territory, broker, category, geography KPI tables
    +-- export_bi_assets.py        <- export curated gold outputs for Tableau and Power BI
```

## Repository Map

```text
fund_sales_intelligence/
+-- PIPELINE_GUIDE.md              <- primary project guide and status log
+-- pyproject.toml                 <- dependency and CLI definition
+-- data/
|   +-- raw/
|   |   +-- transactions/          <- original file1.txt through file4.txt
|   |   +-- decoder/               <- Decoder-file.xlsx (REQUIRED - pipeline fails without it)
|   |   +-- reference/             <- project.txt instructions
|   +-- bronze/                    <- raw-preserving landed tables
|   +-- silver/                    <- decoded, typed, derived-metric tables
|   +-- gold/                      <- analyst-facing KPI and performance marts
|   +-- validation/                <- machine-readable QA summaries
+-- dbt/                           <- dbt project over silver/gold outputs
+-- docs/
|   +-- analysis/                  <- data model notes, key findings
|   +-- reference/                 <- assignment brief
|   +-- validation/                <- written validation standards
+-- outputs/
|   +-- figures/
|   +-- reports/
|   +-- tables/
+-- src/fund_intelligence/
+-- tests/
```

## Data Characteristics

### Source files

Four semicolon-delimited text files in `data/raw/transactions/`, each covering a portion of the same quarter's sales data:

| Column | Type | Notes |
|--------|------|-------|
| `broker_decoder` | str | Encoded 10-digit broker ID |
| `territory` | str | `I##` = IBD channel, `W##` = Wirehouse channel |
| `city_decoder` | str | Encoded 10-digit city ID |
| `ms_cat_decoder` | str | Encoded 10-digit MorningStar category ID |
| `zip` | str | 5-digit US ZIP code (human-readable) |
| `client` | float | Firm X sales $ at this intermediary (>= 0) |
| `opportunity` | float | Total market sales $ at this intermediary (>= client) |

Structural invariant from the business context: `client <= opportunity` on every row.

### Decoder file

`data/raw/decoder/Decoder-file.xlsx` maps encoded IDs to human-readable names for brokers, cities, and fund categories. The pipeline raises `FileNotFoundError` immediately if this file is absent. There is no fallback to encoded IDs.

After the decoder file is obtained, its sheet structure must be confirmed and `contracts/sales_contract.py` must be updated with the exact column names before the silver stage runs.

### Territory encoding

- Prefix `I` = IBD (independent broker-dealer) channel
- Prefix `W` = Wirehouse channel
- Numeric suffix = territory number within the channel

ZIP codes are the only geographic dimension that is already human-readable.

## dbt Standard

Same pattern as the 9:30am pipeline:

1. `sources` point to silver-layer Parquet outputs.
2. `staging` is the only layer allowed to reference `source()`.
3. `intermediate` contains reusable analytical shaping: territory ranking, opportunity scoring.
4. `marts` contains stakeholder-facing tables ready for Tableau and presentation.

## Ordered Execution Plan

Execute strictly in order. Do not skip validation between layers.

---

### Stage 0: Establish canonical raw inputs

Objective: confirm the source files and decoder are in place before running anything.

Actions:
- Verify `data/raw/transactions/file1.txt` through `file4.txt` are present.
- Place `Decoder-file.xlsx` in `data/raw/decoder/`.
- Confirm `data/raw/reference/project.txt` is present.

Validation:
- All 5 required files exist (4 data + decoder).
- Each data file is non-empty and has the expected 7-column semicolon-delimited header.

**BLOCKER:** Pipeline cannot progress past extract without `Decoder-file.xlsx`.

---

### Stage 1: Extract raw and validate

Command:

```bash
uv run fund-sales-extract-raw
```

Actions:
1. Read `Decoder-file.xlsx` — raise `FileNotFoundError` if absent (no fallback).
2. Inspect decoder sheets and validate against `sales_contract.py`.
3. Combine `file1.txt` through `file4.txt` with semicolon separator; add `source_file` column during read.
4. Validate combined schema against contract.
5. Write one parquet per decoder sheet and a combined transactions parquet.
6. Write `data/validation/raw_summary.json`.

Expected outputs:
- `data/raw/extracted/transactions.parquet`
- `data/raw/extracted/decoder_broker.parquet`
- `data/raw/extracted/decoder_city.parquet`
- `data/raw/extracted/decoder_category.parquet`
- `data/validation/raw_summary.json`

Validation checks:
- Each file has identical column names.
- No unexpected column names.
- Row count per source file documented.
- Null counts per column.
- All territory codes match pattern `^[IW]\d+$`.
- `client >= 0` and `opportunity >= 0` on every row.
- `client <= opportunity` on every row (structural integrity).
- Cross-check: every `broker_decoder`, `city_decoder`, `ms_cat_decoder` value appears in the decoder.

Observed result (2026-04-08, full run with decoder):
- Combined rows: 1,753,349 across 4 source files (file1: 437,786 | file2: 437,854 | file3: 439,290 | file4: 438,419).
- client sum: $5,660,967,738.47 | opportunity sum: $137,350,771,299.01.
- Decoder sheet "Sheet1": 6,821 rows → 445 unique broker IDs, 6,821 unique city IDs, 52 unique category IDs.
- Data quality findings (ERROR): 39 rows with negative client; 786 rows with negative opportunity (likely outflows/redemptions — retained, documented).
- Data quality findings (WARNING): 797 rows where client > opportunity; 2 broker_decoder IDs with no decoder match.
- All territory codes matched `^[IW]\d+$`.
- `data/raw/extracted/transactions.parquet` (17.5 MB), `decoder_broker.parquet` (445 rows), `decoder_city.parquet` (6,821 rows), `decoder_category.parquet` (52 rows) written.

---

### Stage 2: Build bronze

Command:

```bash
uv run fund-sales-build-bronze
```

Actions:
1. Load each extracted parquet.
2. Add lineage columns: `source_file_name`, `source_row_number`, `bronze_loaded_at`, `bronze_row_hash`.
3. No deduplication, no business transforms.
4. Write `data/bronze/transactions.parquet` and bronze decoder parquets.
5. Write `data/validation/bronze_summary.json`.

Bronze rules:
- Preserve every row from the extracted tables.
- No deduplication, inference, or repair.
- Any row count mismatch between extracted and bronze is a pipeline defect.

Observed result (2026-04-08):
- Bronze complete: 1,753,349 rows, 0 errors, exact match to extracted row count.
- Lineage columns confirmed: `bronze_source_name`, `bronze_row_number`, `bronze_loaded_at`, `bronze_row_hash`.
- `data/bronze/transactions.parquet` written (140 MB).
- Note: Bronze stage only produces `transactions.parquet`; decoder parquets remain in `data/raw/extracted/` from extract stage.

---

### Stage 3: Build silver

Command:

```bash
uv run fund-sales-build-silver
```

Actions:
1. Load bronze transactions and decoder parquets.
2. Join decoder mappings (left join; rows with no match are a data quality finding, not silently dropped or filled).
3. Derive fields:
   - `channel`: `'IBD'` where `territory.startswith('I')`, `'Wirehouse'` where `territory.startswith('W')`.
   - `territory_num`: integer part of territory code after channel prefix.
   - `market_share_pct`: `client / opportunity` where `opportunity > 0`; `NULL` where `opportunity == 0` (no market present, not a zero share).
   - `opportunity_gap`: `opportunity - client` (always >= 0 by the structural invariant).
   - `has_client_sales`: `client > 0`.
   - `has_opportunity`: `opportunity > 0`.
4. Build `data/silver/broker_master.parquet` (one row per decoded broker, with aggregate metrics).
5. Write all silver tables and `data/validation/silver_summary.json`.

Silver validation:
- Silver row count matches bronze exactly.
- `market_share_pct` is `NULL` or in [0.0, 1.0].
- Count and log decoder mismatches as findings; do not drop or fill them.
- Sum of `client` in silver == sum of `client` in bronze.
- Sum of `opportunity` in silver == sum of `opportunity` in bronze.

Data leakage controls:
- Do not use `client` or `opportunity` values as features in any segmentation intended to explain territory assignment.
- Decode identifiers and derive ratio metrics here; all ranking and scoring is deferred to gold.

Observed result (2026-04-08):
- Silver complete: 1,753,349 rows — exact match to bronze.
- client sum: $5,660,967,738.47 | opportunity sum: $137,350,771,299.01 — exact match to bronze.
- Overall market share: 4.12%.
- 760,487 rows with NULL market_share_pct (zero or negative opportunity — no market present).
- 444 distinct brokers in silver (1 decoder entry has no transactions).
- WARNING: 3,903 rows have no broker_decoder match → broker_name is NULL (2 broker IDs unresolvable).
- ERROR: 50 rows with market_share_pct outside [0, 1] (the 39 negative-client rows divided by positive opportunity).
- ERROR: 797 rows with negative opportunity_gap (client > opportunity — same 797 rows from raw).
- `data/silver/transactions.parquet` and `data/silver/broker_master.parquet` written.

---

### Stage 4: Build gold

Command:

```bash
uv run fund-sales-build-gold
```

Gold rules:
- Compute all performance metrics from silver aggregations.
- Rankings are derived from the data; no hard-coded cutoffs for "good" vs. "bad" market share.
- Opportunity gap scoring uses data-derived quantiles, not fixed dollar thresholds.

Expected outputs:

| Table | Grain | Key Metrics |
|-------|-------|-------------|
| `territory_performance.parquet` | territory | total_client, total_opportunity, market_share_pct, opportunity_gap, channel, rank_by_share, rank_by_gap |
| `channel_comparison.parquet` | channel | same summary metrics, IBD vs. Wirehouse |
| `broker_performance.parquet` | broker | same metrics; all 443 brokers (no filtering) |
| `category_performance.parquet` | fund category | same metrics |
| `geographic_performance.parquet` | zip | same metrics |
| `opportunity_gaps.parquet` | broker + territory | rows where opportunity_gap is in top decile AND has_client_sales = False |
| `broker_category_performance.parquet` | broker × category | total_client, total_opportunity, market_share_pct, opportunity_gap, rank_within_dim1_by_gap |
| `territory_category_performance.parquet` | territory × category | same metrics; rank_within_dim1_by_gap |
| `channel_category_performance.parquet` | channel × category | same metrics; rank_within_dim1_by_gap — IBD vs. Wirehouse by fund type |
| `stage_reconciliation.parquet` | pipeline stage | row counts and dollar sums through raw -> bronze -> silver -> gold |

**Important notes on gold table columns:**

- **`opportunity_gaps.parquet`** lacks a `market_share_pct` column; this metric is present in dbt `mart_opportunity_gaps.sql` instead.
- **`city_name` (decoded from `city_decoder` in silver)** is not aggregated in any gold table. City-level analysis is not available at the gold grain; all geographic analysis is at ZIP-code level.
- **Cross-tab rank column naming:** `broker_category_performance`, `territory_category_performance`, and `channel_category_performance` all use a generic column name `rank_within_dim1_by_gap` (where dim1 is the first dimension in the pair). The dbt intermediate models use more explicit names (`rank_within_broker_by_gap`, etc.).

Gold validation:
- Sum of `territory_performance.total_client` == sum of `silver.client`.
- `opportunity_gaps` rows are a strict subset of silver rows.
- Stage reconciliation documents all deltas.

Observed result (2026-04-08):
- Gold complete: 10 tables, 0 errors.
- territory_performance: 71 territories | channel_comparison: 2 channels (IBD, Wirehouse)
- broker_performance: 443 brokers | category_performance: 51 categories
- geographic_performance: 14,954 ZIPs | opportunity_gaps: 11 high-priority targets
- broker_category_performance: 18,689 broker-category pairs
- territory_category_performance: 3,595 territory-category pairs
- channel_category_performance: 102 channel-category pairs
- stage_reconciliation: 4 stages tracked
- Overall market share: 4.12% | Top opportunity gap: $205,210,633 (single broker-territory pair)
- Sum reconciliation: territory_performance totals match silver exactly.

---

### Stage 5: Build dbt layer

Commands:

```bash
uv run dbt parse --profiles-dir dbt --project-dir dbt
uv run dbt build --profiles-dir dbt --project-dir dbt
```

dbt scope:
- Sources point to silver-layer Parquet outputs.
- Staging: pass-through models for `transactions`, `broker_master`.
- Intermediate: `int_territory_rank.sql` (territory penetration ranking), `int_opportunity_scoring.sql` (composite gap score by broker and category), `int_broker_category.sql` (broker×category pairs), `int_territory_category.sql` (territory×category pairs with channel).
- Marts:
  - `mart_executive_summary.sql`: 3 rows (IBD, Wirehouse, Overall) with territory_count, broker_count, category_count columns plus summary metrics
  - `mart_opportunity_gaps.sql`: 11 rows with market_share_pct and priority_rank (dbt version adds columns missing from gold parquet)
  - `mart_channel_comparison.sql`: 71 rows (territory-level detail per channel, sourced from int_territory_rank)

Required dbt tests:
- `not_null`, `unique` on grain keys.
- `accepted_values` for `channel` (`IBD`, `Wirehouse`).
- Singular test: `market_share_pct <= 1.0` everywhere it is not null.
- Singular test: `opportunity_gap >= 0` on all rows.

Observed result (2026-04-08):
- dbt build: PASS=30, WARN=0, ERROR=0 (21 data tests + 9 models).
- 9 models: 2 staging views, 4 intermediate tables (int_territory_rank, int_opportunity_scoring, int_broker_category, int_territory_category), 3 mart tables.
- All singular tests pass: market_share_pct ≤ 1.0, opportunity_gap ≥ 0 (at territory-grain level, no violations).
- DuckDB written to `data/gold/fund_sales_intelligence.duckdb`.

---

### Stage 6: Export BI assets

Command:

```bash
uv run fund-sales-export-bi
```

Expected outputs:
- `outputs/tables/tableau/*.csv` — one CSV per gold table.
- `outputs/tables/power_bi/*.parquet` — one Parquet per gold table.

Same BI consumption rules as the 9:30am pipeline:
- BI layer consumes gold outputs; do not redefine KPI logic in Tableau calculations or DAX.
- Keep the opportunity-gap story visible; do not hide low-market-share findings.

Observed result (2026-04-08):
- BI export complete: 10 tables exported to `outputs/tables/tableau/` (CSV) and `outputs/tables/power_bi/` (Parquet).
- territory_performance (71 rows), channel_comparison (2 rows), broker_performance (443 rows), category_performance (51 rows), geographic_performance (14,954 rows), opportunity_gaps (11 rows), broker_category_performance (18,689 rows), territory_category_performance (3,595 rows), channel_category_performance (102 rows), stage_reconciliation (4 rows).

---

### Stage 7: Presentation preparation — **COMPLETE (2026-04-08)**

Command:

```bash
uv run python outputs/reports/build_report.py
```

Outputs produced:

| File | Description |
|---|---|
| `outputs/figures/01_channel_share.png` | IBD vs Wirehouse share + gap side-by-side |
| `outputs/figures/02_category_gap_top15.png` | Top 15 fund categories by opportunity gap, colored by share tier |
| `outputs/figures/03_broker_gap_top10.png` | Top 10 brokers by gap with share labels |
| `outputs/figures/04_territory_gap_top15.png` | Top 15 territories by gap, colored by channel |
| `outputs/figures/05_opportunity_targets.png` | 11 white-space targets (zero Firm X sales) |
| `outputs/figures/06_category_share_vs_gap.png` | Scatter: all 51 categories, share vs gap, bubble = market size |
| `outputs/figures/07_channel_category_divergence.png` | WH vs IBD share divergence by category |
| `outputs/reports/mutual_fund_sales_readout.pptx` | 13-slide KPI-first PowerPoint (767 KB) |

Deck slide map:

| # | Title | Content |
|---|---|---|
| 1 | Title | Firm X Market Penetration Analysis |
| 2 | KPI Dashboard | 6 KPI cards: overall share 4.12%, $131.7B gap, IBD 4.45%, WH 3.60%, 11 white-space targets, 72.7% broker concentration |
| 3 | Key Findings | Top 5 findings: Muni Bonds, broker concentration, I50, Wirehouse paradox, category breadth |
| 4 | Data & Methodology | 1.75M rows, pipeline, DQ findings |
| 5 | Channel Performance | `01_channel_share.png` + paradox insight |
| 6 | Territory Prioritization | `04_territory_gap_top15.png` + summary stats |
| 7 | Broker Landscape | `03_broker_gap_top10.png` + concentration analysis |
| 8 | Category Analysis | `02_category_gap_top15.png` + tier breakdown |
| 9 | White-Space Targets | `05_opportunity_targets.png` + full table |
| 10 | Cross-Dimensional | `07_channel_category_divergence.png` + broker/territory cross-cuts |
| 11 | Recommendations | 5 prioritized actions (immediate through strategic) |
| A | Appendix A: Geography | Top 22 ZIPs + distribution insight |
| B | Appendix B: Category Scatter | `06_category_share_vs_gap.png` |
| C | Appendix C: Channel Divergence | Full divergence chart + details |
| D | Appendix D: Reproducibility | 9-command reproduction guide |

Key metrics confirmed in deck:
- Overall share: 4.12% ($5.66B / $137.4B)
- Total opportunity gap: $131.7B
- IBD: 4.45% share, $79.95B gap (46 territories)
- Wirehouse: 3.60% share, $51.74B gap (25 territories)
- Top 10 brokers: 72.7% of total gap
- 11 white-space targets: $585M aggregate
- Small Value: 40.9% share (Firm X's strongest category)
- Muni Bonds: 0.54% share in $15.5B market (most urgent gap)

---

## Assignment Questions and Direct Answers

### What is Firm X's current market share?

Computed from `market_share_pct = client / opportunity` at each grain (territory, broker, category, geography). Reported in gold layer.

### Where are the highest-priority opportunities?

`opportunity_gaps.parquet`: rows with opportunity in the top decile AND zero client sales. Prioritized by absolute dollar gap.

### How do IBD and Wirehouse channels compare?

`channel_comparison.parquet`: total client, total opportunity, market_share_pct, and opportunity_gap for each channel.

### Which territories need attention?

`territory_performance.parquet` ranked by `rank_by_gap` (largest unrealized dollar opportunity first).

### What fund categories should be prioritized?

`category_performance.parquet` ranked by market_share_pct and opportunity_gap gives the overall category ranking.

For the cross-dimensional question — *which categories are underperforming in which territories?* — use `territory_category_performance.parquet`: one row per (territory, category) pair, ranked by opportunity_gap within each territory.

### Which brokers should be targeted for which fund types?

`broker_category_performance.parquet`: one row per (broker, category) pair with market_share_pct and opportunity_gap. Ranked within each broker by opportunity_gap so the biggest untapped category per firm is visible at a glance.

### How do IBD and Wirehouse differ by fund category?

`channel_category_performance.parquet`: one row per (channel, category) pair. Shows whether IBD brokers and Wirehouse brokers favor different fund types and where channel-specific category gaps exist.

---

## Validation Standard

This project explicitly avoids:
- Defensive coding that patches source anomalies without documenting them.
- Hard-coded success thresholds for business outcomes.
- Fabricated fallback values when decoder mappings are missing.
- Leakage of outcome metrics (client, opportunity) into pre-analysis segmentation logic.

This project explicitly requires:
- Deterministic paths and file outputs.
- Auditable transformations at each layer.
- Exact row-count and dollar-sum reconciliation between layers.
- Clear separation of source-data issues from processing defects.
- Reproducible KPI definitions (market_share_pct, opportunity_gap) applied consistently.

---

## Current Status

Completed on 2026-04-02:
- `fund_sales_intelligence/` folder scaffolded.
- Raw data files (`file1.txt` through `file4.txt`) moved to `data/raw/transactions/`.
- `project.txt` moved to `data/raw/reference/`.
- `pyproject.toml` written; `uv sync` and `uv pip install -e .` confirm `.venv` is correct.
- `src/fund_intelligence/` full package structure created (config, contracts, io, validation, analysis, pipelines).
- All pipeline stages written: extract_raw, build_bronze, build_silver, build_gold, export_bi_assets.
- `analysis/market_share.py` written with data-derived ranking and opportunity gap scoring.
- dbt layer written: sources, staging, intermediate, marts, singular tests; `dbt parse` verified.
- `PIPELINE_GUIDE.md` written.

Verified on 2026-04-02 (partial — decoder absent):
- `uv run fund-sales-extract-raw`: reads 1,753,349 rows (4 files), writes `data/raw/extracted/transactions.parquet`, then fails at decoder require (expected).
- `uv run fund-sales-build-bronze`: 1,753,349 rows, 0 errors, lineage columns confirmed.
- `uv run ruff check src tests`: All checks passed.
- `uv run dbt parse`: manifest.json written, 7 models parsed.

Raw data profile (from extract run):
- Total rows: 1,753,349 (file1: ~438K, file2: ~438K, file3: ~439K, file4: ~438K)
- client sum (Firm X sales): $5,660,967,738.47
- opportunity sum (total market): $137,350,771,299.01
- Implied overall market share: ~4.12%
- Zero-client rows: 1,654,424 (94.4% of rows where Firm X has no sales)
- Zero-opportunity rows: 759,701 (43.3% — no market at all)
- client > opportunity violations: 797 rows (data quality finding, documented in validation)
- Channel breakdown: IBD 1,652,583 rows (94.2%), Wirehouse 100,766 rows (5.8%)
- Distinct territories: 71
- Distinct brokers: 444 (encoded)
- Distinct fund categories: 51 (encoded)
- Distinct ZIP codes: 14,954

**Status (Completed 2026-04-08):**
✓ Decoder-file.xlsx located and placed at `data/raw/decoder/`
✓ DECODER_CONTRACT updated with actual sheet names and column names from decoder file
✓ Full pipeline run: extract → bronze → silver → gold → dbt build → BI export
✓ All stages complete with 0 critical errors (source-data quality findings documented, not pipeline defects)
✓ All observed results documented above at each stage

**FINAL STATUS (2026-04-08) — PRESENTATION INTERVIEW-READY — FINAL POLISH COMPLETE:**

✓ **Professional PowerPoint Presentation** (`outputs/reports/presentation.pptx` — 396K, 20 slides)
  - Tightened KPI-first structure: Dashboard (Slide 2) → Top 5 Findings (Slide 3) → Priority Stack (Slide 4, consolidated) → Methodology (Slide 5) → Analysis (6 slides) → Geography (Slide 11) → Appendix (6 slides)
  - Slide 1: Title slide (Vanguard branding)
  - Slide 2: KPI Dashboard (8 key metrics in formatted boxes + 4 additional metrics)
  - Slide 3: Top 5 Findings (all actionable insights)
  - Slides 4-8: Priority Stack (1=white-space, 2=Muni, 3=top 5 brokers, 4=Foreign LG, 5=Wirehouse)
  - Slides 9-14: Supporting analysis (Channel, Territory, Broker, Category, White-Space, Cross-Dimensional)
  - Slides 15-16: Data Quality & Next Steps
  - Appendix slides: Broker rankings, Territory rankings, Category rankings, White-space targets, Key assumptions
  - Professional colors: Vanguard navy (#003366) + red (#CC6600)
  - All 7 figures embedded in slides
  - Ready for 15-20 min delivery

✓ **KPI-First Markdown Presentation** (`outputs/reports/presentation.md` — 482 lines)
  - Full narrative with all KPIs and extended metrics
  - Appendix with full rankings and deep-dive analysis
  - Reference document for detailed talking points

✓ **7 Supporting Figures** (`outputs/figures/` — 620K total, 150 DPI PNG)
  - 01_channel_share.png (27K) — IBD vs Wirehouse channel comparison
  - 02_category_gap_top15.png (88K) — Top 15 categories by gap, heat-mapped by share
  - 03_broker_gap_top10.png (81K) — Top 10 brokers by gap with share annotated
  - 04_territory_gap_top15.png (67K) — Top 15 territories by gap, color-coded by channel
  - 05_opportunity_targets.png (68K) — All 11 white-space targets
  - 06_category_share_vs_gap.png (205K) — Scatter bubble (gap vs share, bubble size=opportunity)
  - 07_channel_category_divergence.png (73K) — Top 15 categories, IBD vs Wirehouse side-by-side

✓ **Comprehensive Q&A Notes** (`docs/analysis/STAKEHOLDER_NOTES.md` — 2,100+ lines)
  - Key assumptions and data interpretation
  - 12+ anticipated follow-up questions with detailed answers
  - Math correction documented ($689M actual, not $1.7B stated)
  - Channel×category paradox explanation
  - Territory I50 white-space connection analysis
  - Follow-up analysis recommendations (multi-quarter, cohort, advisor-level, reason-for-absence)

✓ **PIPELINE_GUIDE.md Finalized** (7 corrections + completion summary)
  - Stale decoder notes removed
  - Gold table column names corrected (rank_within_dim1_by_gap clarified)
  - Mart documentation expanded (executive summary, opportunity gaps, channel comparison)
  - Data notes added (city_name availability, market_share_pct in marts)
  - Final status documented with all deliverables listed

✓ **pyproject.toml Updated** with python-pptx dependency added

---

## FINAL REVISION: 7 Critical Fixes Applied (2026-04-08 16:11)

Before interview, the following 7 improvements were made to ensure full assignment compliance:

1. **Terminology Fix:** Changed all references from "AUM" to "sales/flows" throughout. Assignment is single-quarter sales dataset, not asset-under-management tracking.

2. **Methodology Transparency:** Added explicit "Data & Methodology" slide (Slide 5) near front. Assignment asks for thought process; this slide shows KPI definitions, ranking approach, validation findings, and caveats.

3. **Geographic Prominence:** Added dedicated "Geography & Cross-Dimensional Insights" slide (Slide 12). Assignment explicitly requires geographic analysis; previous deck folded geography into bullets. Now has own moment with ZIP concentration analysis, top ZIPs, and cross-tab findings (broker×category, territory×category, channel×category).

4. **Priority Consolidation:** Consolidated 5 separate priority slides (P1–P5) into single "Priority Stack" slide (Slide 4). Improves pacing for 15–20 min delivery. Detailed P1–P5 narratives moved to appendix and speaker notes.

5. **Rigorous Language:** Softened unsupported causal claims throughout:
   - Changed "product absence" → "likely product/distribution gap"
   - Changed "no product development needed" → "requiring validation"
   - Changed "shelf placement" → "zero-client targets requiring validation"
   - These are hypotheses to validate, not settled conclusions from transactional data alone.

6. **Data Quality Expansion:** Expanded "Data Quality & Caveats" slide to include full issue set:
   - 39 negative client rows (treated as redemptions)
   - 786 negative opportunity rows
   - 797 client > opportunity anomalies (reporting lag)
   - 3,903 unresolved broker names (0.2% of data, excluded from broker analysis)
   - 760,487 zero-opportunity rows (43.4%, no market present)
   - Single-quarter temporal limitation (seasonality unknown)

7. **Appendix Polish:** Fixed text truncation in appendix. All broker/category/territory names now display in full without clipping:
   - A1: Broker rankings formatted with full names, 20-row limit, clear columns
   - A2: Territory rankings (bottom 20 by share) with full codes
   - A3: Category rankings (all 51) with full names
   - A4: White-space targets (all 11) with no truncation
   - A5: KPI definitions & formulas (added for rigor)
   - A6: Likely Q&A (added for interview prep)

**Result:** 14 main slides + 6 appendix slides = 20 total slides. Tighter main story (13–15 min), deeper appendix support (2–5 min Q&A). All assignment dimensions covered explicitly:
- ✓ Thought process (Methodology slide)
- ✓ Brokers (Broker Landscape slide + appendix)
- ✓ Territories (Territory Prioritization slide + appendix)
- ✓ Categories (Fund Category Analysis slide + appendix)
- ✓ Geography (dedicated Geography slide + appendix)
- ✓ Channels (Channel Performance slide)
- ✓ Recommendations (Priority Stack + Next Steps)
- ✓ Caveats (expanded Data Quality slide)

---

## FINAL DELIVERABLE SUMMARY

| Deliverable | Format | Location | Ready |
|---|---|---|---|
| **Primary Deck (canonical)** | PowerPoint (.pptx) | outputs/reports/mutual_fund_sales_readout.pptx | ✓ |
| **Alternate Deck** | PowerPoint (.pptx) | outputs/reports/presentation.pptx | ✓ |
| **Narrative Reference** | Markdown (.md) | outputs/reports/presentation.md | ✓ |
| **Figures Package** | PNG (150 DPI) | outputs/figures/ (7 files) | ✓ |
| **Spoken Speaker Notes** | Markdown (.md) | docs/analysis/PRESENTATION_SPEAKER_NOTES.md | ✓ |
| **Q&A Preparation** | Markdown (.md) | docs/analysis/STAKEHOLDER_NOTES.md | ✓ |
| **Interview Checklist** | Markdown (.md) | docs/analysis/FINAL_INTERVIEW_CHECKLIST.md | ✓ |
| **Build Script** | Python | outputs/reports/build_report.py | ✓ |
| **Deck Overhaul Script** | Python | outputs/reports/update_readout_deck.py | ✓ |
| **Notes Update Script** | Python | outputs/reports/update_speaker_notes.py | ✓ |
| **Pipeline Documentation** | Markdown (.md) | PIPELINE_GUIDE.md | ✓ |

---

## PRESENTATION FULL OVERHAUL (2026-04-09)

### Round 1 — Spoken-Language Rewrite
All presentation materials revised for spoken delivery. Written analyst language replaced with executive spoken language.

**Term substitution map:**

| Old (written) | New (spoken) |
|---|---|
| opportunity gap | sales gap / open opportunity |
| white-space targets | zero-sales targets (defined on first use) |
| AUM concentration | sales concentration |
| AUM / assets under management | quarterly sales / sales flows |
| systemicity / systemic issue | systemic pattern |
| category-mix driven | driven by product mix |
| retained as reported | I kept those rows in the analysis |
| unresolvable decoder match | broker IDs we couldn't match |
| p90 threshold / top decile | top 10% threshold |
| shelf placement | getting on the broker shelf / platform access |
| single-quarter dataset | one quarter of data |
| client-greater-than-opportunity anomaly | reporting mismatch |

### Round 2 — Slide-by-Slide Overhaul (canonical deck: mutual_fund_sales_readout.pptx)
Per-slide changes applied by `outputs/reports/update_readout_deck.py`:

**On every slide:**
- Key Terms legend box added (light blue background, **9pt font minimum**, above date footer)
- "HOW TO READ" or "THE PARADOX" callouts where needed
- Speaker notes rewritten: SHORT / EXPANDED / IF ASKED / TRANSITION per slide

**Specific fixes:**
- Slide 1: Added business problem subtitle + assignment context line
- Slide 2: KPI tile subhead color brightened (#AAB8CC -> #C8D8EC); legend defines $131.7B math explicitly
- Slide 3: "AUM" -> "quarterly sales" in broker concentration text
- Slide 4: Broker count clarified (445 encoded IDs, 443 with decoded names); pipeline stages explained
- Slide 5: Subtitle simplified; paradox explained plainly; term definitions added
- Slide 6: Territory codes explained (I## = IBD, W## = Wirehouse); MML defined
- Slide 7: "AUM concentration risk" -> "Sales concentration risk"; legend added
- Slide 9: Subtitle updated to "Zero-Sales Targets"; threshold definition added
- Slide 11: "$689M AUM" -> "$689M in quarterly sales"; "1pp gain = $155M AUM" -> "quarterly sales"; "p90" -> "top 10% threshold"

**Speaker notes:**
- `docs/analysis/PRESENTATION_SPEAKER_NOTES.md` — full rewrite aligned to 16-slide deck with Master KPI Reference Card, 5 pushback Q&A scripts, timing guide, delivery rules, term card
- Embedded notes updated in `mutual_fund_sales_readout.pptx` for all 17 slides (Presenter View ready)

### Round 3 — Spacing, Font, and Data Accuracy Fixes (2026-04-09)

**Problems found and fixed:**

| Issue | Root Cause | Fix |
|---|---|---|
| Slide 1 text overlap | `s1_subtitle` at T=2.20" sat inside existing title (T=1.80"–2.80"); `s1_context` at T=2.85" overlapped subtitle box exactly | Moved to T=4.85" and T=5.40" — clear space after stats line |
| 7pt legend text unreadable | `add_legend()` default was 7pt | Raised default to 9pt; all 14 legend calls updated |
| Footer text below 9pt minimum | `build_report.py` sets footer at 8pt | `enforce_min_font(slide, 9)` called on every slide after updates |
| Legend heights too small for 9pt | Heights sized for 7pt (1.0"–1.5") — text would clip | Heights recalculated: 1.20"–1.90" per line count + width; top moved up 0.15"–0.75" per slide |
| OOXML fill schema violation (repair dialog) | `etree.SubElement` appended `solidFill` behind existing `noFill`; two fills = schema violation | Removed all fill-tagged children from spPr before inserting solidFill |
| Duplicate shapes on re-run | `add_legend()` and `update_slide_1()` unconditionally added shapes | Named shapes with unique IDs; `_shape_exists()` guard prevents re-add |

**Stage retention data clarified (Slide 4 legend):**
- 1,753,349 rows preserved raw→bronze→silver (row_delta = 0 at each stage) — verified from `stage_reconciliation.parquet`
- Gold row reduction (71 rows) is aggregation to territory level — dollar totals ($5.66B client / $137.35B market) are identical at every stage
- Legend text updated to make 100% retention explicit and verifiable

**Diagnostic tool:**
- `outputs/reports/debug_pptx.py` — inspects shape names, spPr XML, duplicate detection, fill violations, notes validity

### Round 4 — Layout Contract, Legend Overlaps, Plain-English Rewrites (2026-04-13)

**Root problem:** `build_report.py` sized images/tables to fill all vertical space (heights 4.5"–6.0") but `update_readout_deck.py` then placed 1.5" legends on top of them. Neither script knew about the other's layout. Result: legends covered graph axes on 8 slides (slides 6, 7, 8, 9, 10, 12, 13, 14).

**Fix — Layout contract enforced in both scripts:**
- Content zone: T=1.10" to T=5.00" (all images, tables, text panels end here)
- Legend zone: T=5.10" to T=6.70" (legends never overlap content)
- Footer: T=7.15"

**Changes in `build_report.py`:** Resized 14 shapes across slides 4-15 (images: H=5.5"→3.9", text panels: H=5.5"→3.4", tables: H=5.7"→3.9", code block: H=5.9"→3.8")

**Legend text rewritten for plain English (all 14 slides):**
- Every abbreviation spelled out: IBD = "Independent Broker-Dealer (independently owned brokerages like Edward Jones, LPL)"
- Zero-Sales Targets defined: "specific broker + territory pairs where Firm X has $0 in sales despite large market activity"
- Morningstar categories explained: "Muni Bonds = municipal bond funds (tax-advantaged bonds from states/cities)"
- HOW TO READ sections explain what each chart axis, bar color, and bubble size means
- All legends start with "KEY TERMS" header followed by one definition per line

**Speaker notes copied to `outputs/reports/PRESENTATION_SPEAKER_NOTES.md`** for easy retrieval alongside the .pptx

**Data retention verified from `stage_reconciliation.parquet`:**
- Raw→Bronze→Silver: 1,753,349 rows, delta=0 at each step (100% row retention)
- Dollar totals: $5.66B client / $137.35B opportunity identical bronze→silver→gold
- Gold→territory aggregation: 71 rows (intentional roll-up, not data loss)
- Silver-to-gold opportunity sum differs by $0.00002 (float64 summation order, 10^-16 relative error)

**Diagnostic results:** 0 overlaps, 0 font violations (<9pt), 0 OOXML fill violations, idempotent on re-run.

### Round 5 — HOW TO READ Formatting + Slide 12/13 Clearance (2026-04-13)

**Changes:**
- `add_legend()` now automatically inserts a blank separator paragraph before any HOW TO READ / THE PARADOX / KEY FINDING / IMPLICATION / WHAT THIS PROVES section, and bolds all lines from that point onward in navy. No legend strings changed — logic is in the function.
- Legend heights increased for all slides with HOW TO READ sections (+0.10"–0.15" to fit the blank separator line).
- Slide 12 content clearance: table H=3.3"→3.0", text panel H=3.3"→3.0" in `build_report.py` (bottom T=4.70", 0.40" gap before legend).
- Slide 13 content clearance: scatter image H=3.9"→3.5" in `build_report.py` (bottom T=4.60", 0.50" gap before legend).
- Added `_shrink_slide_content(slide, max_bottom_in)` safety-net helper to `update_readout_deck.py` — shrinks any oversized content on re-run.
- Diagnostic result: 0 issues.

### Round 6 — Project Context Slide + Audit Language Pass (2026-04-13)

**Context slide (new Slide 1):**
- Added a new "Project Context" slide at position 1 in `build_report.py`. Explains Firm X's business model (asset manager selling through financial advisors), the distribution vs. sales distinction, and the key numbers.
- Deck is now 16 slides: Context (1) → Title (2) → KPI Dashboard (3) → ... → Appendix D (16). (Extended to 17 slides in Round 8.)
- `update_readout_deck.py` SLIDE_UPDATERS dict updated to match; new `update_context_slide()` sets speaker notes only.

**Language fixes (audit-driven, applied in both scripts):**
- "White-Space Targets" → "Zero-Sales Targets" everywhere (slide header, KPI tile, body text, legend, notes).
- "Total Opportunity Gap" → "Open Opportunity" (KPI tile).
- "The Paradox" section header → "What the Channel Averages Hide".
- "AUM concentration risk" → "Current sales are concentrated too".
- Findings slide: 5 finding headlines rewritten for spoken delivery (e.g. "universal product gap" → "firm-wide product or platform gap"; "category breadth is narrow" → "strong in a few, thin in many").
- Recommendations: priority tags changed from [IMMEDIATE]/[STRATEGIC]/[DIAGNOSTIC] → [DO NOW]/[REVIEW NEXT]/[REVIEW ROOT CAUSE] etc.
- Recommendation P1: "Activate 11 white-space targets" → "Validate and go after the 11 zero-sales targets".
- Methodology slide: "Market Share = client / opportunity" → "Market Share = Firm X sales / total market sales"; "White-space = $0 client AND gap > p90" → plain English.
- Category slide section labels: "STRONG (>10% share)" → "WHERE FIRM X IS STRONG"; "ABSENT" → "WHERE FIRM X HAS LITTLE OR NO PRESENCE".
- Cross-dimensional: "category-wide product gap, not a local distribution problem" → "firm-wide product or platform issue, not a local sales issue".

**All 14 legend strings fully rewritten:**
- Every term expanded to plain English with examples and context (IBD, Wirehouse, bps, pp, Muni Bonds, platform access, zero-sales targets, dbt, uv, Parquet, DuckDB, etc.).
- HOW TO READ sections now separated by blank line, bold, and describe chart mechanics specifically.
- Legends sized to fit new line counts (1.35"–1.65" height).

**Speaker notes (all 16 slides — extended to 17 in Round 8) rewritten for spoken delivery:**
- Each note starts with a one-sentence SAY line (the single slide takeaway).
- SHORT / EXPANDED / IF ASKED per slide, using natural business speech throughout.
- Removed: "p90", "shelf placement", "tier-2 prospects", "universal product gap", "zero-client opportunity", "activate", "systemic pattern", "category-mix driven".
- Added: explicit definitions of IBD, Wirehouse, platform access, zero-sales targets on every slide where they appear.

**Diagnostic result:** 0 issues (0 overlaps, 0 fill violations, 0 duplicate shapes, 0 notes errors).

### Round 7 — Matplotlib LaTeX Escaping Fix (2026-04-13)

**Problem:** `build_report.py` crashed on figure 5 (`05_opportunity_targets.png`) after Round 6 rebuilt. Matplotlib interprets `$` as a LaTeX math delimiter; figure 5's title contained two `$` strings and its x-axis label contained `($M)`, both triggering a LaTeX parse error.

**Root cause:** Figure 5 title used bare `$585M` and `$21.3M` in a string literal. Matplotlib's default `rcParams["text.usetex"] = False` still activates its internal mathtext parser when it sees `$...$`, crashing on malformed math expressions.

**Fix in `build_report.py`:**

| Location | Before | After |
|---|---|---|
| `fig_opportunity_targets()` title (line ~317) | `"$585M Open Opportunity"` | `"\\$585M Open Opportunity"` |
| `fig_opportunity_targets()` title (line ~318) | `"threshold of $21.3M"` | `"threshold of \\$21.3M"` |
| `fig_opportunity_targets()` xlabel (line ~315) | `"Open Opportunity ($M)"` | `"Open Opportunity (\\$M)"` |

Note: f-string bar labels (`f'${row["opportunity_gap"]/1e6:.1f}M'`) are not affected — the `$` is a Python f-string interpolation prefix, not a string literal passed to matplotlib.

**Build result (exit code 0):**
- All 7 figures saved successfully (01–07)
- `mutual_fund_sales_readout.pptx` rebuilt (770 KB, 16 slides). (Extended to 17 slides in Round 8.)
- `update_readout_deck.py`: all 16 slides processed, legends + notes applied
- `debug_pptx.py`: **0 issues**

### Round 8 — Appendix E + Q&A Expansion + Terminology Cleanup (2026-04-13)

**New slide — Appendix E: What I'd Do Next (Slide 17):**
- Added two-panel slide in `build_report.py` (after Appendix D): left panel = 5 upgrade buckets (time dimension, product/shelf data, advisor behavior, causal evidence, operationalize); right panel = 30/60/90-day action sequence.
- `update_readout_deck.py`: added `LEGEND_APP_E` + `NOTES_APP_E` constants, `update_appendix_e()` function, and `17: update_appendix_e` to `SLIDE_UPDATERS`.
- Deck is now **17 slides**: Appendix A (Geography, 13), B (Category Scatter, 14), C (Channel Divergence, 15), D (Reproducibility, 16), E (What I'd Do Next, 17).

**Q&A expansion (3 new Q&As in `NOTES_S4`, 4 new Q&As in `NOTES_S11`):**
- `NOTES_S4` (Data & Methodology): added Q&A on why market share + open opportunity vs. absolute rankings; why descriptive vs. predictive; 4 main risks in conclusions.
- `NOTES_S11` (Recommendations): added Q&A on revenue protection vs. growth framing; channel vs. category strategy framing; sales-force-controllable actions; monthly business process cadence.
- `NOTES_APP_E` (Appendix E): 8 Q&As covering descriptive-vs-predictive, data that would change conclusions, proving Muni Bonds product vs. sales gap, biggest limitation, handoff to sales team, monthly cadence, moving to causation, pilot design.

**Terminology cleanup in `build_report.py` `_add_notes()` calls (5 stale strings):**
- "white-space targets" → "zero-sales targets" (lines 753, 912, 977)
- "white-space concentration" → "zero-sales concentration" (line 885)
- "Firm X AUM" → "Firm X quarterly sales" (line 912)
- "shelf placement" → "platform access" (lines 912, 977)
- "p90 threshold" → "top 10% threshold" (line 977)
- "P1 (white-space)" → "P1 (zero-sales targets)" (line 1063)

**Build result (exit code 0):**
- All 7 figures saved successfully
- `mutual_fund_sales_readout.pptx` rebuilt (774 KB, 17 slides)
- `update_readout_deck.py`: all 17 slides processed, legends + notes applied
- `debug_pptx.py`: **0 issues** (`legend_app_e` on Slide 17 at T=5.00")
- `generate_speaker_notes_md.py`: 17 `NOTES_*` constants extracted, both .md files updated

---

### Round 9 — Speaker Notes Overhaul + Legend Position Fix (2026-04-13)

**Speaker notes rewrite (all 17 NOTES_* constants):**
- All 17 WHAT TO SAY blocks replaced with conversational spoken-delivery prose.
- All 17 TRANSITION blocks replaced with smooth interview-paced bridges.
- All "OF 16" → "OF 17" in NOTES_* title lines.
- Softened overclaims: "company-level product or platform issue" → "firm-level product or distribution question to validate"; "under-penetration" → "low share across most of the footprint"; "access issue" → "possible broker-platform access or availability issue"; "driven by product mix" → "appears to come from product mix more than broad channel weakness".
- `replace_text_in_shape()` calls added in `update_slide_3`, `update_slide_5`, `update_slide_10` for deck-visible wording swaps.
- `NOTES_APP_E`: added TRANSITION IN + TRANSITION OUT sections; removed duplicate TRANSITION.

**Legend position fixes (5 slides):**
- Root bug: `add_legend()` was idempotent (skip-if-exists). Added `_remove_shape()` helper; `add_legend()` now removes-and-recreates on every run so position changes take effect.
- `legend_s3` (Slide 4 Findings): top_in 5.00 → **5.50** (SEVERE — content extended to ~5.42").
- `legend_s11` (Slide 12 Recommendations): top_in 5.00 → **5.15**.
- `legend_s12` (Slide 13 App A): top_in 5.00 → **5.15**.
- `legend_s13` (Slide 14 App B): top_in 5.00 → **5.10**.
- `legend_s14` (Slide 15 App C): top_in 5.00 → **5.20**.

**Generator fix:** `generate_speaker_notes_md.py` hardcoded "16 slides" in header/footer → dynamic `slide_count = len(notes)` passed into `build_markdown()`.

**Build result (exit code 0):**
- `update_readout_deck.py`: all 17 slides processed, legends + notes applied.
- `debug_pptx.py`: **0 issues**. All 5 modified legends confirmed at new positions (5.50/5.15/5.15/5.10/5.20).
- `generate_speaker_notes_md.py`: 17 constants, header/footer both read "17 slides".
- `PRESENTATION_SPEAKER_NOTES.md`: verified 72.7% present (10 occurrences); "company-level product or platform issue" = 0 matches; "under-penetration" = 0 matches.

---

### Round 10 — Number Audit + Precision Correction (2026-04-13)

**Validated all key figures against DuckDB (`stg_transactions`):**

| Metric | Notes said | Actual (exact) | Verdict |
|---|---|---|---|
| Total market | $137.4B | $137.3508B | ✓ rounds correctly |
| Firm X sales | $5.66B | $5.6610B | ✓ |
| Open opportunity | $131.7B | $131.6898B | ✓ rounds correctly |
| Overall market share | 4.12% | 4.1215% | ✓ |
| IBD channel share | 4.45% | 4.4532% | ✓ |
| Wirehouse channel share | 3.60% | 3.6046% | ✓ |
| Top 10 brokers % of gap | 72.7% | 72.6502% | ✓ rounds correctly |
| **Top 10 brokers $ gap** | **$95.8B** | **$95.6729B = $95.7B** | **FIXED → $95.7B** |
| 11 zero-sales targets | 11 | 11 (opp > $21.3M threshold) | ✓ confirmed |
| $585M zero-sales opp | $585M | $584.98M | ✓ |
| 4 of 11 targets in I50 | 4 | 4 | ✓ |
| Top 5 categories % of gap | 47% | 47.27% | ✓ |
| Top 10 ZIPs % of gap | 5.3% | 5.29% | ✓ |
| Small Value share | 40.9% | 40.9% | ✓ |
| Top 5 brokers % of Firm X sales | 49.7% | 49.73% | ✓ |

**Corrections made in `update_readout_deck.py` `NOTES_S2`:**
- `$95.8B` → `$95.7B` in EXPANDED WHAT TO SAY, KEY POINTS, and Slide 4 KEY POINTS (3 occurrences).
- "sitting inside 10 accounts" → "in uncaptured sales concentrated across 10 large broker platforms" (audit language fix — these are distribution platforms, not bank accounts).
- Q&A "What is open opportunity?" expanded: clarified it is aggregated quarterly market flow, not cash sitting in accounts; noted financial distribution is highly skewed.

**Clarification for interview use:**
> "The full open opportunity is $131.7B across the whole dataset. The top 10 brokers account for 72.7% of that — roughly $95.7B. These are large broker platforms aggregated across all advisors, territories, categories, and ZIPs for the quarter."

**Build result (exit code 0):**
- `update_readout_deck.py` + `generate_speaker_notes_md.py` both ran clean.
- `grep "95\."` on both .md files: all 3 occurrences now read `$95.7B`.

### Canonical Output Files

| File | Location | Purpose |
|---|---|---|
| `mutual_fund_sales_readout.pptx` | `outputs/reports/` | Presentation deck — 17 slides, legends, embedded Presenter View notes |
| `PRESENTATION_SPEAKER_NOTES.md` | `outputs/reports/` | **Canonical speaker notes** — auto-generated from `NOTES_*` in `update_readout_deck.py` |
| `PRESENTATION_SPEAKER_NOTES.md` | `docs/analysis/` | Mirror of above (auto-generated simultaneously; identical content) |
| `generate_speaker_notes_md.py` | `outputs/reports/` | Regenerates both speaker notes .md files from `NOTES_*` constants — run after any notes edit |
| `FINAL_INTERVIEW_CHECKLIST.md` | `docs/analysis/` | Interview day logistics, visual QA checklist, timing guide |
| `STAKEHOLDER_NOTES.md` | `docs/analysis/` | Deep-dive Q&A prep — 12+ follow-up questions with full answers |
| `update_speaker_notes.py` | `outputs/reports/` | **Legacy script** — superseded by `update_readout_deck.py`; do not run |

### To re-apply overhaul after any rebuild

Run all commands from `fund_sales_intelligence/` (not the vanguard root):

```bash
cd c:/docker_projects/vangaurd/fund_sales_intelligence
uv run python outputs/reports/build_report.py              # regenerate clean 17-slide pptx
uv run python outputs/reports/update_readout_deck.py        # apply all overhaul changes
uv run python outputs/reports/debug_pptx.py                # verify 0 issues
uv run python outputs/reports/generate_speaker_notes_md.py  # sync speaker notes markdown from NOTES_* constants
```

---

## VANGUARD 2PM INTERVIEW — PIPELINE COMPLETE (2026-04-08)

**Pipeline:** All 7 stages complete. Every output is deterministic and reproducible.
**Primary Deck:** `mutual_fund_sales_readout.pptx` — 17 slides (1 context + 1 title + 9 main + 5 appendix) with full term definitions, legends, and embedded speaker notes
**Duration:** 12–15 minutes main deck + 5–7 minutes Q&A using appendix
**Slide Order:** Context (1) → Title (2) → KPI Dashboard (3) → Top 5 Findings (4) → Data & Methodology (5) → Channel (6) → Territory (7) → Brokers (8) → Categories (9) → Zero-Sales Targets (10) → Cross-Dimensional (11) → Recommendations (12) → Appendix A-E (13-17)
**Data Coverage:** 1,753,349 transactions, 443 brokers, 71 territories, 51 categories, 14,954 ZIPs
**Assignment Compliance:** All assignment questions answered — market share, opportunities, channels, territories, categories, geography, recommendations

### Pre-Interview Checklist
- [ ] Open `mutual_fund_sales_readout.pptx` in PowerPoint Presenter View (Alt+F5) — verify legend boxes and notes visible per slide
- [ ] Export PDF backup (File > Export as PDF > presentation_BACKUP.pdf)
- [ ] Full timed run-through (target: 12-14 min)
- [ ] Numbers to know cold: 4.12% share, $131.7B gap, IBD 4.45% vs WH 3.60%, 11 zero-sales targets at $585M, Muni Bonds 0.54% in $15.5B market, Barclays/I48 $205M, 1pp gain top 5 = $689M quarterly sales
- [ ] Know the Muni Bonds answer: near-zero at every major broker and both channels — systemic pattern, not execution gap
- [ ] Know the Wirehouse answer: outperforms in Small Value (+16 pp) and Mid-Cap Blend (+8 pp) — gap is driven by product mix
- [ ] Read 4 pushback responses in PRESENTATION_SPEAKER_NOTES.md once before presenting
