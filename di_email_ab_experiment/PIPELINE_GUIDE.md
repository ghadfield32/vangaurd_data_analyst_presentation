# Direct Indexing Email Campaign: A/B Experiment Readout


> **Interview slot:** 9:30am — Vanguard Financial Advisor Services
> **Deliverable:** 10–15 minute presentation
> **Assignment:** Evaluate whether Email A or Email B drives higher DI enrollment; identify which advisor segments respond most strongly.

**Pipeline:** `di_email_ab_experiment/`
**Business Question:** Which email variant (A or B) drives higher engagement and enrollment in Vanguard's Direct Indexing product, and are the experiment results trustworthy enough to act on?

## Purpose

This pipeline is the canonical working area for the Vanguard 9:30am case study: a direct indexing email A/B experiment readout. The project is organized to do four things well:

1. Preserve the original case inputs exactly as received.
2. Move the data through a clean `raw -> bronze -> silver -> gold -> dbt` pipeline.
3. Validate the data and the experiment logic at each stage without patch fixes, fabricated defaults, or hard coded business outcomes.
4. Produce analysis tables and documentation that support a final 10 to 15 minute presentation for data analysts, business partners, and product managers.

The `ab_testing/` and `de_template/` folders at the repo root are retained as reference assets only. This pipeline lives in `di_email_ab_experiment/` and is self-contained.

## Module Tree

This is the working module tree for the actual case-study implementation:

```text
src/vanguard_case/
├── config/
│   └── paths.py                     <- canonical project paths and directory creation
├── contracts/
│   └── workbook_contract.py        <- explicit sheet contracts, enums, experiment dates, KPI constants
├── io/
│   └── workbook.py                 <- workbook reads, sheet exports, artifact copy helpers, JSON writes
├── validation/
│   ├── workbook_checks.py          <- sheet presence, schema, null, duplicate, and cross-table checks
│   └── kpi_checks.py               <- campaign balance diagnostics and business-quality findings
├── analysis/
│   └── ab_readout.py               <- funnel summaries, A/B tests, segmentation, stage reconciliation
└── pipelines/
    ├── extract_raw_workbook.py     <- organize workbook and split tabs into raw assets
    ├── build_bronze.py             <- land raw-preserving bronze tables with lineage
    ├── build_silver.py             <- type, dedupe, join, and build advisor-level analytical base
    ├── build_gold.py               <- produce KPI, A/B, QA, segment, and reconciliation outputs
    └── export_bi_assets.py         <- export curated gold outputs for Tableau and Power BI
```

Basic meaning by module:
- `config`: keeps the repository deterministic.
- `contracts`: prevents silent schema drift and undocumented logic changes.
- `io`: centralizes raw-file and structured-output handling.
- `validation`: records data facts and experiment-quality issues instead of patching them away.
- `analysis`: computes the actual business readout from the cleaned analytical base.
- `pipelines`: defines the ordered execution flow another analyst can rerun.

## Repository Map

```text
vangaurd/di_email_ab_experiment/
├── PIPELINE_GUIDE.md                <- primary project guide and status log
├── pyproject.toml                   <- dependency and CLI definition
├── data/
│   ├── raw/
│   │   ├── workbook/                <- canonical Excel workbook location
│   │   └── extracted/               <- sheet-level CSV and Parquet exports
│   ├── bronze/                      <- raw-preserving landed tables
│   ├── silver/                      <- typed, deduped, conformed tables
│   ├── gold/                        <- analyst-facing KPI and experiment marts
│   ├── reference/                   <- static supporting source artifacts
│   └── validation/                  <- machine-readable QA summaries
├── dbt/                             <- dbt project over silver/gold outputs
├── docs/
│   ├── analysis/                    <- data model and analytical approach notes
│   ├── presentation/                <- DECK_OUTLINE.md + PRESENTATION_SPEAKER_NOTES.md
│   ├── reference/                   <- copied case prompt assets
│   └── validation/                  <- written validation standards
├── notebooks/                       <- optional exploratory notebooks
├── outputs/
│   ├── figures/
│   ├── reports/
│   └── tables/
├── src/vanguard_case/
│   ├── analysis/                    <- experiment readout logic
│   ├── config/                      <- project paths
│   ├── contracts/                   <- explicit workbook and KPI contracts
│   ├── io/                          <- file loading and persistence helpers
│   ├── pipelines/                   <- raw/bronze/silver/gold pipeline entrypoints
│   └── validation/                  <- QA and experiment-diagnostic checks
└── tests/                           <- unit and pipeline smoke tests
```

## dbt Standard For This Project

The dbt project should follow a standard layered shape:

1. `sources`
2. `staging`
3. `intermediate`
4. `marts`

That means:
- `sources` point to the silver-layer Parquet outputs produced by the Python pipeline.
- `staging` is the only dbt layer allowed to reference `source()`.
- `intermediate` contains reusable analytical shaping logic such as the A/B population filter and campaign funnel rollups.
- `marts` contains stakeholder-facing tables that are ready for Tableau, Power BI, slide tables, or ad hoc SQL review.

For this repository, the standard is:
- `dbt/models/staging/sources.yml` declares the silver-layer sources.
- `dbt/models/staging/` contains thin pass-through staging models.
- `dbt/models/intermediate/` contains reusable experiment logic.
- `dbt/models/marts/` contains final readout and quality-review tables.
- `dbt/tests/` contains singular tests for business-critical logic that generic schema tests do not fully cover.

This is the correct pattern for this assignment because the Python pipeline owns ingestion and silver conformance, while dbt owns reusable analytical SQL and downstream semantic consistency.

## Ordered Execution Plan

The project should be executed in the order below. Do not skip validation between layers. If a validation fails, document the finding, isolate the issue, and decide whether the problem is a data fact, an experiment-design issue, or a true data-processing defect.

## Stage-By-Stage Setup And What Each Stage Did

The sections below describe what the project currently does at each stage, why it does it, what was validated, and what the observed outputs were on the provided workbook.

### 1. Establish the canonical raw inputs

Objective: make the raw workbook and case prompt reproducible from one known location.

Actions:
- Place the original workbook at `data/raw/workbook/raw_data.xlsx`.
- Keep the original top-level workbook and PDF only as received artifacts until the organized copies are in place.
- Copy the assignment prompt PDF to `docs/reference/` so the analytical questions remain versioned with the project.

Validation:
- Confirm the workbook exists once and is readable from the canonical raw path.
- Confirm the workbook contains exactly the expected tabs: `demos`, `web_data`, and `enroll_data`.
- Confirm each tab contains the expected columns from the assignment prompt.

What we actually did:
- Copied the workbook to `data/raw/workbook/raw_data.xlsx`.
- Copied the assignment PDF to `docs/reference/`.
- Centralized all downstream reads on the canonical raw path so the workbook is not being loaded ad hoc from multiple locations.

Observed result:
- Canonical raw workbook exists and is the source used by the pipeline.

### 2. Extract each workbook tab into raw sheet assets

Objective: convert the Excel workbook into stable, inspectable tab-level datasets that the rest of the pipeline can use.

Command:

```bash
uv run vanguard-extract-raw
```

Expected outputs:
- `data/raw/extracted/demos.csv`
- `data/raw/extracted/demos.parquet`
- `data/raw/extracted/web_data.csv`
- `data/raw/extracted/web_data.parquet`
- `data/raw/extracted/enroll_data.csv`
- `data/raw/extracted/enroll_data.parquet`
- `data/validation/raw_workbook_summary.json`

Validation:
- Row counts by tab.
- Distinct `part_id` counts by tab.
- Exact duplicate row counts by tab.
- Null counts by column.
- Unexpected enum values for `campaign`, `gender`, `curr_enrll_fl`, and `unenrll_fl`.
- Cross-table key checks: orphan `part_id` values in `web_data` or `enroll_data` relative to `demos`.

What we actually did:
- Loaded all three workbook tabs through the explicit sheet contract.
- Wrote CSV and Parquet copies for each sheet.
- Persisted raw-stage validation findings to `data/validation/raw_workbook_summary.json`.

Observed result:
- `demos`: 41,767 rows, 41,767 distinct advisors, 0 exact duplicate rows.
- `web_data`: 77,304 rows, 5,027 distinct advisors, 54,789 exact duplicate rows.
- `enroll_data`: 164 rows, 143 distinct advisors, 21 exact duplicate rows.

Observed raw-stage findings:
- `Did not receive email` with `open_dt`: 2,213 advisors.
- `Did not receive email` with `click_dt`: 1,119 advisors.
- Pre-experiment enrollment records in raw enrollment rows: 69.

### 3. Land the bronze layer

Objective: preserve row-level raw content with lineage metadata and no business transformations.

Command:

```bash
uv run vanguard-build-bronze
```

Expected outputs:
- `data/bronze/demos.parquet`
- `data/bronze/web_data.parquet`
- `data/bronze/enroll_data.parquet`
- `data/validation/bronze_summary.json`

Bronze rules:
- Preserve every row from the raw extracted tables.
- Add lineage columns only: source workbook name, source sheet name, source row number, load timestamp, and deterministic row hash.
- Do not deduplicate, infer business outcomes, or repair source anomalies here.

Validation:
- Bronze row counts must exactly match raw extracted row counts.
- Bronze lineage columns must be fully populated.
- Any mismatch between raw and bronze counts is a pipeline defect, not a business-data issue.

What we actually did:
- Added `source_row_number`, `source_sheet_name`, `source_workbook_name`, `bronze_loaded_at`, and `bronze_row_hash`.
- Preserved all raw rows without deduplication or business filtering.

Observed result:
- `demos`: 41,767 bronze rows.
- `web_data`: 77,304 bronze rows.
- `enroll_data`: 164 bronze rows.

Interpretation:
- Bronze is a pure landing layer. Row counts match raw exactly, which means the pipeline is not losing data at ingestion.

### 4. Build the silver layer

Objective: standardize types, separate true source issues from pipeline logic, and create the advisor-level analytical base.

Command:

```bash
uv run vanguard-build-silver
```

Expected outputs:
- `data/silver/demos.parquet`
- `data/silver/web_events.parquet`
- `data/silver/web_funnel.parquet`
- `data/silver/enrollment_status.parquet`
- `data/silver/advisor_experiment_base.parquet`
- `data/validation/silver_summary.json`

Silver rules:
- Convert dates and timestamps to typed datetime fields.
- Preserve the original coded fields and add human-readable label fields.
- Deduplicate only when the duplication logic is explicit and auditable.
- Surface experiment anomalies instead of masking them.

Required derived fields in the advisor base:
- `campaign_label`
- `received_email_flag`
- `opened_email_flag`
- `clicked_email_flag`
- `bounced_email_flag`
- `entered_web_experience_flag`
- `started_web_process_flag`
- `pre_experiment_enrollment_flag`
- `post_experiment_enrollment_flag`

Silver validation:
- Verify one row per advisor in `demos`.
- Quantify exact duplicate removal in `web_data` and `enroll_data`.
- Quantify advisors in the `Did not receive email` group with open or click timestamps.
- Quantify enrollments that predate the experiment start date.
- Compare baseline balance between Email A and Email B on `fund_ct`, `logon_ct`, `call_ct`, `balance`, `tenure`, and `age`.
- Verify funnel chronology statistics and document any violations rather than suppressing them.

What we actually did:
- Typed dates and timestamps.
- Preserved original numeric and coded fields.
- Added readable labels for `campaign` and `gender`.
- Deduplicated exact web rows and exact enrollment rows.
- Built `web_funnel`, `enrollment_status`, and `advisor_experiment_base`.
- Defined `analysis_population_ab_flag` as received Email A/B and not enrolled before `2020-07-30`.

Observed result:
- `demos`: 41,767 rows.
- `web_events`: 22,515 rows after removing 54,789 exact duplicate web rows.
- `web_funnel`: 5,027 advisor rows with web activity.
- `enrollment_status`: 143 advisor rows after removing 21 exact duplicate enrollment rows.
- `advisor_experiment_base`: 41,767 rows.

Observed silver-stage findings:
- `Did not receive email` with `open_dt`: 2,213 advisors.
- `Did not receive email` with `click_dt`: 1,119 advisors.
- Pre-experiment enrollment at advisor grain: 67 advisors.
- `call_ct` imbalance between Email A and Email B:
  - Email A mean: 0.0572
  - Email B mean: 2.0882
  - Standardized mean difference: 6.0202

Interpretation:
- Silver does not patch or hide problems.
- The advisor base preserves all advisors and isolates the exact rows that should not be used in the primary A/B comparison.

### 5. Build the gold layer

Objective: publish analyst-ready KPI and experiment readout tables.

Command:

```bash
uv run vanguard-build-gold
```

Expected outputs:
- `data/gold/ab_population.parquet`
- `data/gold/campaign_funnel_summary.parquet`
- `data/gold/campaign_balance_diagnostics.parquet`
- `data/gold/hypothesis_tests.parquet`
- `data/gold/data_quality_findings.parquet`
- `data/validation/gold_summary.json`

Gold rules:
- Use Email A vs Email B as the primary experiment comparison.
- Treat `Did not receive email` as descriptive context unless later business validation proves it is a true holdout.
- Keep pre-experiment enrollees visible and quantified; do not silently drop them from every table.
- Report exact counts, rates, uplifts, and p-values rather than only pass/fail labels.

Gold validation:
- Funnel counts must be internally reconcilable to the advisor base.
- KPI rates must be traceable back to raw advisor counts.
- Hypothesis-test inputs must show exact numerator and denominator values.
- All exclusions or filtered populations must be documented explicitly.

What we actually did:
- Built the primary A/B population for Email A and Email B only.
- Built campaign funnel, hypothesis-test, balance, quality, segment, and stage-reconciliation outputs.
- Kept no-email and timing anomalies visible in QA outputs.

Current gold outputs:
- `ab_population.parquet`
- `campaign_funnel_summary.parquet`
- `campaign_balance_diagnostics.parquet`
- `hypothesis_tests.parquet`
- `segment_performance.parquet`
- `data_quality_findings.parquet`
- `stage_reconciliation.parquet`

Observed result:
- `ab_population`: 37,296 advisor rows.
- Excluded from primary A/B population: 4,471 rows.
  - 4,469 no-email advisors.
  - 2 pre-experiment Email A enrollees.

Primary KPI results:
- Accessed web process (`started_web_process_flag`)
  - Email A: 274 / 15,497 = 1.7681%
  - Email B: 367 / 21,799 = 1.6836%
  - Difference, B minus A: -0.0845 percentage points
  - p-value: 0.5360

- Enrolled in DI (`post_experiment_enrollment_flag`)
  - Email A: 6 / 15,497 = 0.0387%
  - Email B: 28 / 21,799 = 0.1284%
  - Difference, B minus A: 0.0897 percentage points
  - 95% CI: [0.0293 pp, 0.1506 pp]
  - p-value: 0.0047

Secondary KPI results:
- Open rate:
  - Email A: 50.3130%
  - Email B: 50.5023%
  - p-value: 0.7185

- Click rate:
  - Email A: 24.8048%
  - Email B: 25.4324%
  - p-value: 0.1688

Observed gold-stage QA findings:
- `Did not receive email` with open timestamps: 2,213
- `Did not receive email` with click timestamps: 1,119
- Pre-experiment enrollment count: 67
- Clicked without open: 2
- Bounced with open: 19
- Open after experiment end: 17,500
- Click after experiment end: 10,322
- Welcome-page visit after experiment end: 3,969
- Enrollment after experiment end: 50
- Deduplicated web events with missing page: 233

Interpretation:
- Email B is the better downstream enrollment variant in the current processed A/B population.
- That result is decision-useful but should still be framed with caution because the experiment-quality findings are material.

### 6. Add the dbt analytical layer

Objective: create a reproducible SQL-first semantic layer for Tableau and stakeholder-ready analysis.

Suggested commands:

```bash
uv run dbt parse --profiles-dir dbt --project-dir dbt
uv run dbt build --profiles-dir dbt --project-dir dbt
```

dbt scope:
- Staging models over silver outputs.
- Intermediate models for A/B population filtering and KPI rollups.
- Mart models for campaign readouts, quality findings, and presentation tables.
- dbt tests for grain, nullability, and business-rule consistency.

Required dbt standard checks:
- `source` declarations for silver-layer inputs.
- `not_null`, `unique`, `accepted_values`, and `relationships` tests where appropriate.
- singular tests to ensure the A/B population excludes pre-experiment enrollees
- singular tests to ensure web funnel flags are logically consistent
- marts restricted to the actual experiment population when presenting causal readouts

What we actually did:
- Declared the silver-layer Parquet datasets as dbt `sources`.
- Kept source access restricted to the staging layer.
- Used `intermediate` for experiment-population logic.
- Used `marts` for stakeholder-facing readout tables.
- Added generic and singular dbt tests for source validity, population validity, and funnel logic.

Observed verification state:
- 2 dbt sources
- 6 dbt models
- 33 passing dbt checks

Interpretation:
- The dbt layer is now standardized and explainable for an interview discussion.
- It is not a second ingestion pipeline; it is a semantic and analytical SQL layer over the silver outputs.

### 7. Create the final analysis and presentation artifacts

Command:

```bash
uv run python outputs/reports/build_report.py
```

Outputs produced:
- `outputs/figures/01_funnel.png` — Email A vs B grouped bar chart across all 5 funnel stages.
- `outputs/figures/02_balance_diagnostics.png` — Horizontal SMD chart; call_ct highlighted (SMD=6.02).
- `outputs/figures/03_hypothesis_tests.png` — Forest plot of all 5 hypothesis tests with 95% CIs and p-values.
- `outputs/figures/04_data_quality.png` — Bar chart of 10 data quality findings (execution + design issues).
- `outputs/figures/05_segment_enrollment.png` — Three-panel: AUM balance quartile, advisor tenure quartile, gender (A vs B).
- `outputs/figures/06_bonus_findings.png` — Three-panel: time to enrollment (A:71d, B:37d), 100% retention, bounce rates.
- `outputs/reports/di_email_ab_readout.pptx` — 15-slide PowerPoint deck (9 main + 6 appendix), 915 KB.

Speaker notes script: `docs/presentation/PRESENTATION_SPEAKER_NOTES.md` — full spoken script for all 15 deck sections (9 main slides + 6 appendix slides). Each section has two parts: **SPEAK** (verbatim script to say aloud) and **NOTES** (background detail for answering follow-up questions). It includes the KPI reference card, plain-English translation guide, timing guide, and one-sentence anchor per slide. Slides are numbered starting from Slide 1. Use this as the rehearsal reference.

Deck slide map (15 slides — 9 main + 6 appendix, numbered from Slide 1):
1. Project Context & Assignment Overview — what DI is, business question, tools, deliverable
2. Title slide
3. Executive Summary — 6 KPI cards: A rate, B rate, absolute lift (+0.0897 pp), p-value, relative uplift (3.32x), 100% retention
4. Experiment Design & Analysis Population — date range, group sizes, KPI definitions, no-email exclusion rationale
5. Was Execution True to Design? — balance chart (call_ct SMD=6.02) + 3 execution issues
6. Email A vs B Funnel Readout — all 5 funnel stages, separation only at enrollment
7. A/B Hypothesis Test Results — forest plot + rate table, direct Q1/Q2 answers
8. What Else We Found — bonus: time to enrollment (B:37d vs A:71d), 100% retention, bounce rates
9. Recommendation — 3-column: decision / confidence / next step
Appendix A: Next Experiment Design — instrumentation fixes + design improvements + questions for business + additional data needed
Appendix B: Segment Performance — 3-panel: AUM balance quartile, tenure quartile, gender; descriptive only
Appendix C: Data Quality Detail — all 10 findings, none silently dropped
Appendix D: Reproducibility — 6-step pipeline commands (Bronze/Silver/Gold combined into one medallion-layer step), all verified to exist
Appendix E: Secondary KPI Definitions — time-to-enrollment, retention, bounce, NNT methodology
Appendix F: What I'd Do Next — four buckets: causal validity, richer data, robustness checks, business next steps

Speaker notes: all 15 slides have full spoken-English scripts. The canonical script with anchor sentences, legends, and phrases to avoid is `docs/presentation/PRESENTATION_SPEAKER_NOTES.md`. The canonical deck on disk is `outputs/reports/di_email_ab_readout.pptx`, and its notes pages follow the same SPEAK/NOTES structure.

Recommended slide order (matches assignment questions, 1-indexed):
1. Project context and assignment overview.
2. Title.
3. Executive summary — headline KPI answer.
4. Data used and experiment structure.
5. Data quality and experiment-execution assessment.
6. A vs B funnel readout.
7. Enrollment outcome and statistical interpretation.
8. Secondary business insights.
9. Recommendation and next steps.

Current artifact audit (2026-04-13):
- `outputs/reports/di_email_ab_readout.pptx` on disk is 915 KB and contains 15 slides with 15 notes pages.
- Appendix B updated to 3-panel segment figure (balance + tenure + gender).
- All figures generated directly from gold parquet files — no manual steps.
- All Appendix D file references verified to exist on disk.
- `docs/analysis/STAKEHOLDER_NOTES.md`: full Q&A with all 5 segment dimensions documented.

Complete KPI inventory in the deck:
- Primary KPIs: started_web_process_flag (KPI 1), post_experiment_enrollment_flag (KPI 2)
- Funnel: open rate, click rate, entered web experience, started process, enrollment
- Statistical: absolute lift +0.0897 pp, relative uplift 3.32x, p=0.0047, 95% CI [+0.029, +0.151 pp]
- Experiment quality: call_ct SMD (6.02), no-email contamination counts, post-window counts
- Bonus: time to enrollment (B: 37d, A: 71d), 100% retention (34/34), bounce rates, NNT (~1,114)
- Segments: balance quartile (Q1-Q4), tenure quartile (Q1-Q4), gender, logon_ct quartile, fund_ct tier
- Largest targeting signals: tenure Q1 (+0.161 pp B-A gap), balance Q4 (+0.150 pp B-A gap)
- Speaker notes: full verbal scripts for all 15 deck sections (including Appendix F Q&A answers)

Reference documents:
- `docs/analysis/EXPERIMENT_READOUT.md`
- `docs/analysis/BI_HANDOFF.md`
- `docs/analysis/STAKEHOLDER_NOTES.md`
- `docs/presentation/PRESENTATION_SPEAKER_NOTES.md` — canonical spoken script (anchor sentences, KPI legends, phrases to avoid)
- `docs/presentation/DECK_OUTLINE.md` — high-level slide structure
- `outputs/reports/di_email_ab_readout.pptx` — canonical 14-slide deck with notes embedded
- `outputs/reports/update_speaker_notes.py` — optional utility that reapplies notes from `outputs/reports/PRESENTATION_SPEAKER_NOTES.md` and writes an `_updated` copy

## Presentation Delivery

The deck is analytically complete. This section documents the spoken-delivery pass done on 2026-04-09.

### Canonical spoken script

`docs/presentation/PRESENTATION_SPEAKER_NOTES.md` is the authoritative rehearsal reference. It contains:
- One anchor sentence per slide (what to say if interrupted mid-slide)
- Full spoken script for all 15 deck sections (~4–8 sentences each, plain English)
- KPI reference card mapping field names to plain descriptions
- Legend blocks for terms defined on first use (pp, absolute lift, balance gap/SMD, statistically significant, NNT)
- Quick-reference table of anchor sentences
- Phrase guide: what to say vs. what to avoid

### One-sentence anchor

> "Email B looks better on downstream enrollment, but because the test was not executed cleanly enough for final proof, the right call is to choose Email B now and validate it in a cleaner follow-up experiment."

### Translation guide

| Technical term (on slide) | Plain spoken version |
|---|---|
| primary A/B population | main comparison group |
| two-proportion z-test | standard test comparing two rates |
| statistically significant | unlikely to be random noise |
| confidence interval excludes zero | the likely range stays above zero |
| causal claim | proof the email alone caused the difference |
| directional | strong enough to act on carefully |
| contaminated holdout | the no-email group is not a clean control |
| standardized mean difference / SMD | balance gap (say SMD once on Slide 5 only) |
| measurement window | how long after the email we count activity |
| UTM / attribution | tracking tags linking visits to the email |
| started_web_process_flag | started the DI sign-up process |
| post_experiment_enrollment_flag | enrolled in DI after the experiment started |
| NNT | additional Email B sends needed per extra enrollment |

### Presentation standards

- Minimum font size: 10pt across all PowerPoint text elements and matplotlib figure labels.
- Speaker notes structure: every slide uses SPEAK (verbatim) and NOTES (background for Q&A) sections.
- Slide numbering: 1-indexed (Slide 1 = Project Context, Slide 2 = Title, ..., Slide 9 = Recommendation).
- All on-slide cross-references use 1-indexed numbering.

### Updated PPTX

`outputs/reports/update_speaker_notes.py` reparses the canonical `outputs/reports/PRESENTATION_SPEAKER_NOTES.md` file and reapplies notes to the current 14-slide deck.

```bash
# From the project root:
uv run python outputs/reports/update_speaker_notes.py
```

The refreshed copy is saved as `outputs/reports/di_email_ab_readout_updated.pptx`. This is a retrofit utility for an existing deck copy; the normal canonical build path remains `uv run python outputs/reports/build_report.py`, which writes `outputs/reports/di_email_ab_readout.pptx` directly.

## BI Consumption Standard

The BI tool should consume curated gold-layer outputs, not the raw workbook and not the bronze or silver layers directly.

Recommended default:
- Tableau for the assignment deliverable.

Why Tableau is the better fit here:
- The role description explicitly calls out advanced Tableau expertise.
- The case prompt says the team predominantly works in SQL, Tableau, and Python.
- Tableau is a better signal for this interview than Power BI unless you already have a materially stronger Power BI story.

Fallback:
- Power BI is acceptable for a personal workflow, but it should still consume the same gold-layer outputs and KPI definitions.

Export command:

```bash
uv run vanguard-export-bi
```

This creates:
- `outputs/tables/tableau/*.csv`
- `outputs/tables/power_bi/*.parquet`

Detailed handoff notes live in `docs/analysis/BI_HANDOFF.md`.

## Assignment Questions And Direct Answers

### Does the email make a difference in likelihood to access the web enrollment process?

No clear difference between Email A and Email B on the current processed A/B population.

### Does the email make a difference in likelihood to enroll in DI?

Yes, directionally and statistically on the processed A/B population: Email B outperforms Email A on post-experiment enrollment.

### What do we recommend?

- Prefer Email B if a business decision is required now.
- Present the result as directional, not as a fully clean causal win.
- Pair the recommendation with explicit experiment-instrumentation fixes before the next rollout.

### What else did we learn that the business did not explicitly ask?

- Open and click rates are nearly identical between A and B.
- Most no-email advisors show web activity, which invalidates that group as a clean control.
- The provided observation period appears open-ended, because large volumes of opens, clicks, welcome hits, and enrollments happen after `2020-08-29`.

### What questions should we ask the business?

- What was the exact email send timestamp for each advisor?
- Was there a defined measurement window after send?
- Should opens and clicks after the experiment end still count toward the readout?
- What rules defined eligibility, and why were some already-enrolled advisors still present?
- Is `web_data` supposed to represent all DI site traffic or only campaign-attributed traffic?

### What additional data would be helpful?

- Send timestamp, delivery status, suppression status
- campaign/UTM web attribution
- eligibility snapshot at send time
- other advisor touches during the experiment
- prior DI interest or product-specific history

## Standardization And Non-Overengineering Principles

This project is intentionally opinionated but not overbuilt.

What we did:
- used one Python pipeline for ingestion and conformance
- used dbt for semantic SQL over silver outputs
- used gold tables for BI consumption
- persisted validation artifacts at every stage

What we did not do:
- no defensive imputations
- no fabricated defaults
- no hard coded business success thresholds
- no silent dropping of contaminated records
- no hidden dashboard-only logic

The only hard-coded business dates in the project are the experiment dates from the assignment prompt itself. Segment boundaries are derived from the current analytical population; low-cardinality fields may collapse below four realized groups and are labeled as bands rather than quartiles.

### Tableau Steps

1. Run the full pipeline and dbt build.
2. Run `uv run vanguard-export-bi`.
3. Open Tableau Desktop.
4. Use the Text File connector.
5. Connect to the curated CSVs in `outputs/tables/tableau/`.
6. Build the dashboard from:
   - `campaign_funnel_summary.csv`
   - `campaign_balance_diagnostics.csv`
   - `hypothesis_tests.csv`
   - `data_quality_findings.csv`
7. Keep KPI logic in Python/dbt; do not redefine experiment logic inside Tableau calculations.

### Power BI Steps

1. Run the full pipeline and dbt build.
2. Run `uv run vanguard-export-bi`.
3. Open Power BI Desktop.
4. Use the Parquet connector.
5. Connect to the curated Parquet files in `outputs/tables/power_bi/`.
6. Prefer imported gold-layer tables over rebuilding logic in Power Query or DAX.

### Dashboard Rule

Regardless of tool:
- use the gold layer as the source of truth
- keep the experiment-QA story visible
- do not hide the randomization and instrumentation issues
- do not redefine KPI numerators or denominators in the BI layer

## Validation Standard

This project explicitly avoids:
- defensive coding that patches source anomalies without documenting them
- hard coded success thresholds for business outcomes
- fabricated fallback values
- leakage of post-treatment information into pre-treatment segmentation logic

This project explicitly requires:
- deterministic paths and file outputs
- auditable transformations
- exact row-count reconciliation between layers
- clear separation of source-data issues versus processing defects
- reproducible KPI definitions
- explicit documentation of experiment-design limitations

## Actual Observations From The Initial Verified Run

Observed on 2026-04-01 after running:

```bash
uv sync
uv run vanguard-extract-raw
uv run vanguard-build-bronze
uv run vanguard-build-silver
uv run vanguard-build-gold
uv run pytest -q -s
uv run ruff check src tests
uv run dbt build --profiles-dir dbt --project-dir dbt
```

Raw workbook facts:
- `demos`: 41,767 rows, 41,767 distinct advisors, 0 exact duplicate rows.
- `web_data`: 77,304 rows, 5,027 distinct advisors, 54,789 exact duplicate rows.
- `enroll_data`: 164 rows, 143 distinct advisors, 21 exact duplicate rows.

Validated anomalies already surfaced by the pipeline:
- `Did not receive email` with `open_dt`: 2,213 advisors.
- `Did not receive email` with `click_dt`: 1,119 advisors.
- Pre-experiment enrollment records in raw enrollment data: 69 records.
- Pre-experiment enrollment at advisor grain in silver: 67 advisors.
- Deduplicated web events with missing `page`: 233 rows.
- `clicked_email_flag = True` but `opened_email_flag = False`: 2 advisors.
- `bounce_dt` and `open_dt` both populated: 19 advisors.

Campaign-balance result worth highlighting immediately:
- `call_ct` is materially imbalanced between Email A and Email B.
- Email A mean `call_ct`: 0.0572
- Email B mean `call_ct`: 2.0882
- Standardized mean difference: 6.0202
- Interpretation: this does not look like a clean randomized split on that baseline behavior.

Initial A/B funnel readout from the gold layer:
- Email A open rate: 50.31%
- Email B open rate: 50.50%
- Email A click rate: 24.80%
- Email B click rate: 25.43%
- Email A start-web-process rate: 1.77%
- Email B start-web-process rate: 1.68%
- Email A post-experiment enrollment rate: 0.0387%
- Email B post-experiment enrollment rate: 0.1284%

Initial hypothesis-test output:
- Opens: no meaningful difference (`p = 0.7185`).
- Clicks: no clear difference (`p = 0.1666`).
- Started web process: no clear difference (`p = 0.5370`).
- Post-experiment enrollment: Email B is higher than Email A on the current processed data (`p = 0.0047`).

Important interpretation constraint:
- The no-email population has 98.10% web-entry activity and 97.85% welcome-page activity in the current file, so it should not be treated as a clean experimental holdout without business validation of the tracking logic.

## Data-Leakage Controls

When building the analytical base and any downstream segmentation:
- Use only pre-treatment advisor attributes for targeting or heterogeneity analysis: `fund_ct`, `logon_ct`, `call_ct`, `balance`, `tenure`, `age`, `gender`.
- Treat `open_dt`, `click_dt`, web events, and enrollment outcomes as post-treatment behavior.
- Do not use post-email behaviors as features in any model that is intended to explain or predict treatment assignment quality.
- Keep any descriptive modeling or segmentation separate from the causal experiment readout.

## Current Status

Completed on 2026-04-01:
- Created the project scaffold and canonical folder structure for `raw -> bronze -> silver -> gold -> dbt`.
- Added `pyproject.toml` with core pipeline and dbt dependencies; CLI entry points for all pipeline stages.
- Installed environment with `uv sync`; confirmed `uv sync` works.
- Copied workbook to `data/raw/workbook/raw_data.xlsx`; case prompt PDF to `docs/reference/`.
- Extracted all workbook tabs into `data/raw/extracted/` as both CSV and Parquet.
- Built bronze, silver, and gold outputs successfully.
- Verified scaffold with `pytest`, `ruff`, and `dbt build`.
- Upgraded dbt to explicit `sources -> staging -> intermediate -> marts` pattern.
- Added stronger dbt schema and singular tests for A/B population and funnel logic.
- Added BI export command and documented Tableau/Power BI ingestion guidance.
- Verified: 2 declared sources, 6 models, 33 passing dbt checks.

Completed on 2026-04-02:
- Reorganized repo: pipeline moved into `di_email_ab_experiment/` subfolder (self-contained).
- `fund_sales_intelligence/` pipeline created as a parallel sibling for the 2pm Vanguard case study.

Re-verified on 2026-04-02 after reorganization:
- `uv sync` in `di_email_ab_experiment/` created clean `.venv`.
- `uv run pytest` -> 7 passed.
- `uv run ruff check src tests` -> All checks passed.
- `uv run dbt build --profiles-dir dbt --project-dir dbt` -> PASS=33, WARN=0, ERROR=0.

Completed on 2026-04-03 (audit pass):
- Segment-level gold tables: `segment_performance.parquet` produced with 5 dimensions (balance, tenure, logon_ct, fund_ct quartiles, gender). COMPLETE.
- Presentation-ready QA table: `data_quality_findings.parquet` produced with 10 findings separating source-data issues from experiment-design issues. COMPLETE.
- Figures and export tables: 6 Tableau workbooks in `outputs/figures/930/`; 6 CSVs in `outputs/tables/tableau/`; 7 Parquets in `outputs/tables/power_bi/`. COMPLETE.

Completed on 2026-04-08 (Stage 7 — presentation deliverables, final pass):
- Historical note: the incremental presentation log below includes earlier 13-slide passes that predate the 2026-04-13 addition of the Project Context slide. The current canonical deck state is 14 slides.

- `outputs/reports/build_report.py` written and verified: generates 6 figures + 13-slide .pptx.
- `outputs/reports/di_email_ab_readout.pptx` (719 KB): 8 main slides + 5 appendix slides covering all assignment questions.
- `outputs/figures/`: 6 production-quality PNG figures (funnel, balance, hypothesis, DQ, segment [3-panel], bonus).
- `docs/analysis/STAKEHOLDER_NOTES.md`: full Q&A covering all 5 segment dimensions (balance, tenure, logon_ct, fund_ct, gender).
- Appendix B expanded: segment figure now shows balance quartile + tenure quartile + gender side-by-side.
- `python-pptx` added to project dependencies.

Completed on 2026-04-09 (presentation polish pass — round 1):
- `docs/presentation/PRESENTATION_SPEAKER_NOTES.md` created: full 13-slide spoken script with anchor sentences, KPI legends, translation guide, and phrases to avoid.
- `outputs/reports/update_speaker_notes.py` written: rewrites all 13 PPTX speaker notes to plain spoken English via python-pptx.
- `outputs/reports/di_email_ab_readout_updated.pptx` (13 slides): deck with polished spoken-English notes. To adopt as canonical, close PowerPoint and replace original file.
- `PIPELINE_GUIDE.md` updated: Presentation Delivery section added, reference documents updated.

Completed on 2026-04-09 (presentation polish pass — round 2, full build_report.py overhaul):
- `fig_funnel()`: removed `*`/`**` asterisks from Y-axis labels; labels now read "Started Sign-Up Process (KPI 1)" and "Enrolled in DI (KPI 2)"; chart subtitle updated; "how to read this" annotation added.
- `fig_balance()`: inline labels shortened to `SMD=X.XX` only; dedicated callout annotation added for Call Count (the only material imbalance); x-axis expanded; chart title clarified.
- `add_legend_box()` helper added: small "Key Terms" box placed in bottom-right of every slide (2–13).
- "How to read this" cue added to Slides 2, 4, 5, 6, 7, 8.
- Takeaway boxes updated on Slides 4, 6, 7, 8 — plainer language, answer-first structure.
- Slide 7: three section headers added above panels (SPEED / STICKINESS / DELIVERY).
- All 13 `add_notes()` calls rewritten: answer-first, plain spoken English, no jargon, field names removed.
- `di_email_ab_readout.pptx` regenerated: 754 KB, 13 slides, all figures and notes verified.

Completed on 2026-04-09 (presentation polish pass — round 3, layout and clarity fixes):
- `fig_balance()`: figure height reduced to (9, 3.9); callout annotation rewritten to explain WHY Call Count imbalance matters (ratio, threshold, business implication); x-axis label rewritten to plain English definition of SMD; xlim expanded to 10.5.
- `add_legend_box()`: font increased to 9pt minimum across all slides; `word_wrap=True`; line height increased to 0.22 inches.
- All `add_takeaway_box()` calls: width narrowed to `Inches(7.3)` so takeaway boxes no longer overlap the Key Terms box on the right side.
- Slide 4 Key Terms updated: SMD definition expanded, AUM Balance added as explicit term, five terms total.
- Slide 4 "How to read this" cue repositioned to below the balance chart (top=4.6) — no longer overlaps the image.
- Slide 2 enrollment retention KPI card: subtext updated to "point-in-time snapshot" to clarify the 100% retention figure.
- Enrollment retention validated: 34 post-experiment enrollees all have currently_enrolled_flag=1 and ever_unenrolled_flag=0; 8 formally unenrolled advisors in raw data have no overlap with the 34.
- `di_email_ab_readout.pptx` regenerated: 792 KB, 13 slides.

Completed on 2026-04-13 (presentation polish pass — round 4, readability and layout overhaul):
- `add_legend_box()` helper: narrowed to 4.2" wide (from 5.2"), tighter line height (0.18"), `top_override` param added. All 12 slide-level Key Terms boxes now pinned to specific vertical positions so they never overlap charts, takeaway boxes, or axis labels.
- `add_how_to_read()` helper added: bold "How to read this:" label in a blue-accented box, placed at fixed bottom-left position on each slide with its own reserved space.
- Slides 2, 4, 5, 6, 7, 8: old inline `add_body_text` "How to read this" cues replaced with the new helper.
- `fig_funnel()`: removed baked-in "Read top to bottom" text from the PNG; now a slide-level element.
- Slides 10, 11 (Appendix B, C): chart images constrained to explicit heights so x-axis labels are not covered by Key Terms.
- Slide 13 (Appendix E): KPI definition boxes shortened (col_h from 2.55" to 2.35"); field-name references replaced with plain English; Key Terms pinned below boxes.
- Slide 12 (Appendix D): source line moved up; Key Terms pinned at 6.55".
- All Key Terms across all 12 slides reviewed for unexplained jargon: every abbreviation (SMD, AUM, UTM, NNT, CI, dbt, uv, pp) now has a plain-English expansion.
- `PRESENTATION_SPEAKER_NOTES.md` copied to `outputs/reports/` alongside the PPTX for easy retrieval.
- `di_email_ab_readout.pptx` regenerated: 782 KB, 13 slides.

Completed on 2026-04-13 (presentation polish pass — round 5, audit-driven language and readability pass):
- Slide 3: raw field names (`started_web_process_flag`, `post_experiment_enrollment_flag`) replaced with plain-English KPI descriptions.
- Slide 5: unexplained asterisk removed from "Enrolled in DI (KPI 2)" line.
- Slide 6: subtitle changed from "Two-proportion z-test" to "Standard comparison of two rates" for a mixed audience.
- Slide 8: recommendation heading changed to "Choose Email B provisionally"; closing quote and notes aligned.
- Slide 2: bottom-line takeaway simplified and shortened per audit guidance.
- All 13 speaker notes fully rewritten: answer-first structure, plain spoken English, audit-derived per-slide coaching tips, explicit timing cues for the 10-15 minute target.
- `PRESENTATION_SPEAKER_NOTES.md` in `outputs/reports/` fully updated to match: includes polished per-slide scripts, KPI reference card, term translation guide, timing guide, one-sentence test per slide.
- `di_email_ab_readout.pptx` regenerated: 783 KB, 13 slides.

Completed on 2026-04-13 (presentation polish pass — round 6, formatting and structure):
- Minimum font size enforced at 10pt across all PowerPoint text (Pt()) and matplotlib figure labels (fontsize=). Previously had Pt(8), Pt(9), Pt(9.5), fontsize=8, 8.5, 9 in various places.
- `fig_balance()`: widened from (9, 3.9) to (10.5, 3.9), xlim expanded to (-1.0, 11.5), callout repositioned to accommodate larger labels.
- `fig_hypothesis()`: table fontsize raised to 10, scale increased to (1, 2.3), width_ratios adjusted to [2.0, 1.2].
- `fig_segment()`: widened from (14, 5.5) to (15, 5.5) to accommodate 10pt bar labels.
- Slide 1 (Project Context): added TOOLS & DELIVERABLE section with case prompt tool references (Python, R, Tableau, SQL) and deliverable format (10-15 min PowerPoint).
- Slide 5 (Execution Quality): Key Terms box moved from top_override=5.0" to 5.6" to stop overlapping body text. Balance chart image widened from 7.6" to 8.2".
- All slides renumbered from 0-indexed to 1-indexed: Slide 1 = Project Context through Slide 9 = Recommendation. All on-slide cross-references updated.
- All 13 `add_notes()` calls restructured with SPEAK (verbatim script) and NOTES (background for Q&A) sections.
- Speaker notes expanded: Slide 3 (Exec Summary) adds breakdown of +0.09 pp, 3.32x, p=0.0047 and validity assurance. Slide 4 (Experiment Design) adds deep check on no-email group contamination. Slide 5 (Execution Quality) adds call count context and SMD threshold citation (Austin 2008). Slide 7 (Hypothesis Tests) adds verified exact p-values and CIs.
- `PRESENTATION_SPEAKER_NOTES.md` fully rewritten with SPEAK/NOTES structure for all 13 slides, 1-indexed numbering throughout.
- `docs/presentation/PRESENTATION_SPEAKER_NOTES.md` synced.
- `PIPELINE_GUIDE.md` updated: slide map, speaker notes documentation, presentation standards section added.

Completed on 2026-04-13 (presentation polish pass — round 6, project context slide and final audit fixes):
- Project Context added as the new first slide (Slide 1 in the final numbering): explains Direct Indexing, the two assignment questions, experiment populations, and a slide-by-slide roadmap for the audience.
- Slide 6 Q2 takeaway reworded: "Strong enough to act on carefully" replaced with "The result is real in the data -- but not strong enough to prove the email alone caused it."
- Slide 6 Key Terms: "z-test" reference removed; replaced with "Likely range stays above zero = Email B is genuinely higher, not just noise."
- Slide 4 spoken note tightened per audit: confounding sentence shortened to plain English.
- Appendix C (Slide 12) image height reduced to 4.4" and body text column matched; legend at Inches(6.15) cleared of chart overlap.
- Appendix B (Slide 11) image height reduced to 4.6"; takeaway and legend positions raised to Inches(5.95).
- `PRESENTATION_SPEAKER_NOTES.md` in `outputs/reports/` updated: Project Context notes added, timing guide updated (~12 min, 14 slides), one-sentence test for Slide 1 added.
- `di_email_ab_readout.pptx` regenerated: 905 KB, 14 slides (Slide 1 = Project Context, Slide 2 = title, Slides 3-14 = results and appendices).
- Historical note: deck expanded to 15 slides (added Appendix F) in round 8 (2026-04-13).

Completed on 2026-04-13 (presentation polish pass — round 7, layout and language overhaul):
- `add_legend_box()`: box widened to 4.8", line height raised to 0.22" to accommodate 10pt text without clipping.
- Slide 3 (Executive Summary): key terms box moved down to 5.5" so it has its own clear space below the takeaway.
- Slide 5 (Execution Quality): KEY FINDINGS text box moved right of the balance chart (left=8.5", clear of image right edge at 8.3"). Content expanded to explain WHY we use SMD, what it means for this analysis, and why the call_ct imbalance is significant. Key terms updated with plain-English SMD definition including the 60x overage context.
- Slide 8 (What Else We Found): SPEED/RETENTION/DELIVERY section headers moved to a dedicated strip (y=1.22") above the figure; image constrained to height=4.05" starting at y=1.58" so headers and key terms are never covered. Takeaway and key terms repositioned to y=5.78".
- Appendix D (Reproducibility): restructured from 8 separate boxes to 6 boxes (Bronze+Silver+Gold combined into one Medallion layer box). Each box now includes a description line explaining what the step produces. Key terms updated to include "Medallion architecture = Bronze (raw) > Silver (clean) > Gold (analysis-ready)".
- Slide 5 speaker notes: full SPEAK section rewritten to introduce SMD as a "balance gap", explain why it matters for interpretation, and answer the question "is this significant enough to show?" (answer: yes — SMD=6.02 on one variable while all others are under 0.02 is a striking pattern that demonstrates analytical rigor).
- `PRESENTATION_SPEAKER_NOTES.md` (both `docs/presentation/` and `outputs/reports/`): Slide 5 section updated with new SMD explanation.
- `di_email_ab_readout.pptx` regenerated: 905 KB, 14 slides.

Completed on 2026-04-13 (presentation final-polish pass — round 8, Q&A answers + Appendix F):
- Added Appendix F slide: "What I'd Do Next to Strengthen the Experiment" (four-bucket layout: causal validity, richer data, robustness checks, business next steps).
- Added "If asked..." Q&A answers to NOTES sections for Slides 3, 4, 5, 6, 7, 8, and Appendix D.
- Language tightening: Slide 6 takeaway ("look the same until the final step"), Slide 7 CI phrasing ("The whole likely range is above zero"), Slide 8 "Stickiness" -> "Retention" everywhere.
- `PRESENTATION_SPEAKER_NOTES.md` updated: Appendix F section added; Slides 3, 4, 5, 6, 7, 8, Appendix D all updated with Q&A answers.
- `docs/presentation/DECK_OUTLINE.md` updated: Appendix F entry added; slide count updated to 15 (9 main + 6 appendix).
- `di_email_ab_readout.pptx` regenerated: 911 KB, 15 slides (Slide 1 = Project Context, Slide 2 = title, Slides 3-15 = results and appendices including new Appendix F).

Completed on 2026-04-13 (presentation final-polish pass — round 9, language + reframing):
- First-person language: all "we/our" analyst-voice references converted to "I/my" in build_report.py, both PRESENTATION_SPEAKER_NOTES.md copies, and Slide 1 subtitle ("What I was given • What I am measuring • What this presentation covers"). "What Else We Found" slide title kept as stylistic neutral.
- Slide 1 tools line rewritten to include Tableau explicitly: "I built this analysis in Python and Tableau — using pandas, scipy, matplotlib, python-pptx, and dbt for automated SQL testing. The case encouraged Python, R, or Tableau, so I used Python for a reproducible pipeline and Tableau for a dashboard the audience can use to explore the data and results." Applied to both the on-slide TOOLS & DELIVERABLE block and the Slide 1 SPEAK paragraph.
- Meta-coaching phrases removed from SPEAK sections: "This slide is setup…" (Slide 4), "This is the easiest slide to explain…" (Slide 6), "This should sound like the answer slide…" (Slide 7), "Only go here if asked…" (Appendix A), "The key point is transparency…" (Appendix C), "The caution I would add…" (Slide 7).
- Slide-to-slide transitions added so each SPEAK ending flows into the next slide (Slide 1→2→3→4→5→6→7→8→9).
- Slide 5 reframed: plain-English definitions for all six pre-treatment variables (balance/AUM, tenure, age, logon_ct, fund_ct, call_ct) with "why compare" rationale; explicit data-definition gap note (lookback windows for count variables are not documented in `workbook_contract.py`); post-Aug-29 activity reframed as a measurement-window-clarity issue, not a validity failure; no-email contamination reduced to one bullet (holdout does not affect A vs. B winner).
- "Provisional" reframed globally as **"business-usable but causally limited"** on Slides 3, 5, 7, 9, and Appendix F. New anchor sentence: "Email B shows a strong observed enrollment lift and is the right business choice for the next send. The remaining limitation is causal certainty — not whether the difference exists."
- Appendix A holdout bullet replaced: "Either fix holdout integrity or drop the holdout and run a clean two-arm A vs. B randomized test — whichever the business decision actually needs."
- Appendix B NOTES: added AUM definition + "why these three cuts" Q&A.
- Appendix C SPEAK: reframed from "transparency" to ownership-driven pipeline-design framing ("I built the pipeline to preserve important source behavior, document every issue…").
- Appendix F SPEAK tightened with four-bucket opening sentence: "If I had more time, here is what I would do next. I would focus on four things: strengthen the causal design, bring in richer advisor-behavior data, run robustness checks, and retest Email B in a cleaner experiment."
- `outputs/reports/PRESENTATION_SPEAKER_NOTES.md` synced to match `docs/presentation/PRESENTATION_SPEAKER_NOTES.md` exactly (was previously missing Appendix F; both files now identical at 32,625 bytes).
- DuckDB answer documented in Slide 1 NOTES: dbt already runs on DuckDB (`data/gold/vanguard_case.duckdb`); no pre-interview pandas→DuckDB rewrite needed.
- Verification greps (all zero hits): "This slide is setup", "easiest slide to explain", "sound like the answer slide", "Only go here if asked", "transparency: nothing was hidden". Slide 1 subtitle "What I was given" confirmed present.
- `di_email_ab_readout.pptx` regenerated: 912 KB, 15 slides.

Completed on 2026-04-13 (presentation final-polish pass — round 10, transitions + precision + reframe):
- Slide 1 tools line: DuckDB added explicitly; Tableau dashboard framed for Q&A exploration. "I built this analysis in Python and Tableau — pandas, scipy, matplotlib, python-pptx, DuckDB, and dbt for automated SQL testing. The case encouraged Python, R, or Tableau, so I used Python for a reproducible pipeline and Tableau for a dashboard the audience can explore during Q&A."
- Slide 3 KPI 1 wording fixed for precision: "did the email change who started the sign-up process" → **"between the two email versions, there is no real difference in who starts the sign-up process"** (clarifies that the test was A vs. B, not email vs. no-email).
- Slide 4: focus shifted to setup/KPI construction; reduced no-email emphasis in SPEAK; added visible **Exposure window: July 30 – August 29, 2020 (30 days)** on the slide body; added "future tests should pre-lock a response window" note; NOTES now explicitly state the no-email group does NOT determine the A vs. B winner.
- Slide 5: simpler spoken wording ("Before the email goes out, the two groups should already look similar on things that might affect enrollment later. I checked six of those: balance, tenure, age, logins, fund count, and call count."); simpler causal line ("That limits how strongly I can say the email caused the lift. It does not change the fact that Email B performed better in the observed data."); post-Aug-29 activity reframed as "the response window was not clearly locked upfront" instead of a validity failure.
- Slide 6: removed "Read it top to bottom"; cleaner transition into Slide 7.
- Slide 7: removed redundant "remaining limitation is causal certainty" line; shorter, more conversational SPEAK; takeaway box tightened to "for the observed A versus B comparison, Email B is the stronger performer".
- Slide 9 takeaway + anchor updated: "Email B is the stronger performer in the observed A versus B comparison, and it is the right business choice for the next send. The main limitation is how confidently I can say the email alone caused that lift." Confidence-column re-test fixes updated to match Appendix A's new top-3.
- Appendix A: SPEAK replaced with three focused fixes — capture send time, check pre-treatment balance (re-randomize or stratify), decide whether a no-email holdout is actually needed. Added Q&A notes covering: "How would you fix the Call Count issue?", "What would that change for the experiment?", "What does locking the response window change?", "What does fixing the holdout change?", "What would adding UTM tracking change?", "What would adding delivery/suppression status change?"
- Appendix B: spoken line reframed for opportunity framing — "useful for opportunity spotting and future targeting, not for changing the main A versus B conclusion."
- Appendix C: "avoid losing signal through silent filtering or cleanup" removed; replaced with "I built the pipeline so every important filter is explicit and justified... any exclusions from the main A versus B population are deliberate and traceable."
- Appendix F: simplified jargon ("covariate-adjusted model" → "statistical adjustments after the fact"; "Strengthen Causal Validity" → "Strengthen the Test Design"; "Run Robustness Checks" → "Run Practical Robustness Checks"). On-slide bullets rewritten in plain English (re-randomize, stratify on call activity, lock response window, 14-day/30-day check, down-weight heavy callers, Aug-29-capped sanity check). Eight Q&A answers now cover: What would you do first, What extra data matters most, Would you still retest Email B, Why not just use more complex modeling, How long would the follow-up take, What would change your recommendation away from Email B, Why down-weight instead of exclude.
- Slide-to-slide transitions verified: every main slide now ends with a natural handoff into the next slide.
- `outputs/reports/PRESENTATION_SPEAKER_NOTES.md` re-synced from `docs/presentation/` (both 36 KB, identical; "duckb" typo fixed to DuckDB; Tableau dashboard line restored).
- Verification greps (all zero hits in deck/docs): "Read it top to bottom", "silent filtering", "covariate-adjusted model", "duckb". New phrases present as expected ("Exposure window: July 30", "stronger performer in the observed", "no real difference in who starts", "stratif[y/ied]").
- `di_email_ab_readout.pptx` regenerated: 914 KB, 15 slides.

Completed on 2026-04-13 (presentation final-polish pass — round 11, strict-window sensitivity check + Call Count reframe):
- Added `compute_kpi2_strict_window_sensitivity(ab_pop)` helper to [outputs/reports/build_report.py](outputs/reports/build_report.py) right after the gold-table loads. Reads `first_enrollment_dt` / `campaign_label` from `ab_population.parquet`, caps enrollments at `2020-08-29 23:59:59`, and recomputes the Email A vs. Email B KPI 2 rate, absolute lift, relative multiplier, and p-value. Uses `scipy.stats.fisher_exact` when any contingency cell has fewer than 5 rows (small-count regime) and `statsmodels.stats.proportion.proportions_ztest` otherwise.
- Result is computed live at build time and printed to stdout for quick verification: `A = 1/15,497 (0.0065%) | B = 9/21,799 (0.0413%) | diff = +0.0348 pp | rel = 6.4x | p = 0.0537 (fisher_exact)`. The numbers are then injected directly into the Slide 5 on-slide Key Findings box and NOTES section via an f-string against the returned dict, so the notes stay accurate if the underlying data ever changes.
- Interpretation in the notes: direction and relative magnitude HOLD (Email B still ~6x higher than Email A). Statistical power weakens because only 10 total enrollments remain, so p rises to just above the conventional 0.05 threshold. That is a small-sample effect, not a reversal of the result.
- Slide 5 SPEAK reframed per the audit: Call Count is no longer framed as "the experiment is broken." New wording: "Five of the six pre-email characteristics are well balanced. Call Count is the one exception. That does not change the fact that Email B performed better. It does mean I should be careful about claiming the email alone created the full lift, because Email B's group may have been more enrollment-ready to begin with." Post-Aug-29 activity reframed as a measurement-design question, not a validity failure: "August 29 is clearly the end of the send window, but the response window was not locked upfront. I treat that as a measurement-design question, not as evidence the result is wrong: I kept the observed readout as the primary answer and confirmed it with a strict-window sensitivity check."
- Slide 5 Key Findings on-slide text box rewritten to match the new framing: 5-of-6 balanced (checkmark), Call Count as "one exception" with targeting-insight framing, and a dynamic strict-window sensitivity footer showing `~6x` and `p = 0.054`.
- Slide 5 takeaway box tightened: "5 of 6 pre-email characteristics are well balanced. Call Count is the one exception -- Email B may have been more enrollment-ready to begin with, so I'm careful about claiming the email alone caused the full lift. Strict-window sensitivity check confirms direction holds."
- Slide 5 Q&A NOTES expanded with four new "if asked" answers that directly address the interview challenge questions the audit flagged: (1) "Why didn't you just filter after August 29?" (2) "So is the test invalid because of Call Count?" (3) "Is the result invalid because of all this?" (4) Call Count as a targeting opportunity, separate from its role as a causal limitation.
- Both PRESENTATION_SPEAKER_NOTES.md copies synced to match (docs → outputs/reports via `cp`). Real sensitivity numbers copied into the markdown file so the narrative is consistent even when reading the .md directly.
- Verification: build prints the sensitivity result at each run; Slide 5 NOTES now contain the exact numbers (1/15,497, 9/21,799, +0.0348 pp, 6.4x, p = 0.0537, fisher_exact).
- `di_email_ab_readout.pptx` regenerated: 915 KB, 15 slides.

Completed on 2026-04-13 (presentation final-polish pass — round 12, targeted phrasing fixes):
- Slide 1 SPEAK (and on-slide TOOLS & DELIVERABLE box): Tableau line now points to the actual dashboard folder — `outputs/final_send/campaign_readout/Direct Indexing Email Experiment Readout Dash.twb` — and mentions the five additional workbooks (Balance Diagnostics, Hypothesis Tests, Email A vs. Email B Funnel Performance, Data Quality Graph, APPENDIX Segment Performance) that are in the same folder. Audience can open the .twb files directly in Tableau or review them as a handoff artifact.
- Slide 3 SPEAK: tightened the KPI 1 wording per user request — "Between the two email versions, there is no real difference in who starts the sign-up process -- it's in who enrolls." Closing line changed to "with some clear ways to improve this test next time so we can improve our confidence in the result" (less abstract "causal certainty" jargon).
- Slide 4 SPEAK: reframed as "the main transformation I made to the data" rather than "why the comparison is Email A versus Email B only." No-email exclusion now flagged explicitly as a possible source-data issue to examine ("it was odd that the no-email advisors had opens, clicks, and web visits, so that is a possible data issue to examine at the source").
- Slide 5 SPEAK: Call Count sentence smoothed toward audit-preferred phrasing — "So Email B is still the stronger observed performer, but I should be careful about claiming the email alone caused the full lift, because Email B's group may have been more enrollment-ready before the test even started." Rest of Slide 5 (sensitivity check, measurement-window framing) unchanged from round 11.
- Both PRESENTATION_SPEAKER_NOTES.md files mirrored and re-synced (docs → outputs/reports via `cp`).
- `di_email_ab_readout.pptx` regenerated: 915 KB, 15 slides.

**Pipeline is COMPLETE. All stages 1–7 verified. Presentation fully polished (2026-04-13, round 12). 15 slides (9 main + 6 appendix).**
