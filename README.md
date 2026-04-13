# Vanguard Data Analyst Case Studies

Two self-contained analytical pipelines built for a Vanguard Financial Advisor Services interview. Each project follows a `raw -> bronze -> silver -> gold -> dbt` medallion architecture and produces a stakeholder-facing presentation deck.

---

## Projects

| Project | Slot | Deliverable |
|---------|------|-------------|
| [Direct Indexing Email A/B Experiment](di_email_ab_experiment/README.md) | 9:30am | 10-15 min presentation |
| [Mutual Fund Sales Flow Intelligence](fund_sales_intelligence/README.md) | 2:00pm | 15-20 min presentation |
| [E15 Mobile Game Delivery Analysis](e15_delivery/README.md) | Tertiary | PowerPoint report |

---

## [Direct Indexing Email A/B Experiment](di_email_ab_experiment/README.md)

**Business question:** Did Vanguard's email campaign drive incremental Digital Financial Advisor adoption among Direct Indexing-eligible clients, and which advisor segments responded most strongly?

**Dataset:** 3-tab Excel workbook — `demos` (41,767 advisors), `web_data` (77,304 events), `enroll_data` (164 enrollment records).

**Pipeline:** raw Excel -> bronze (row-preserving landing) -> silver (typed advisor experiment base) -> gold (KPI + A/B readout tables) -> dbt (semantic layer) -> BI export.

**Key outputs:** Funnel summary, A/B test statistics, segment-level response tables, 7-slide deck.

[Full pipeline guide](di_email_ab_experiment/PIPELINE_GUIDE.md)

---

## [Mutual Fund Sales Flow Intelligence](fund_sales_intelligence/README.md)

**Business question:** Where should Firm X's sales force focus to maximize mutual fund market share growth across territories, brokers, and fund categories?

**Dataset:** 4 semicolon-delimited transaction files (1,753,349 rows) covering $5.66B in client sales against a $137.35B total market opportunity (~4.12% overall market share). Encoded IDs decoded via `Decoder-file.xlsx`.

**Pipeline:** raw text files + decoder -> bronze (row-preserving landing) -> silver (decoded identifiers, market share and opportunity gap metrics) -> gold (territory, broker, category, geography KPI tables) -> dbt -> BI export.

**Key outputs:** Territory ranking, broker performance tables, category penetration analysis, priority opportunity map.

[Full pipeline guide](fund_sales_intelligence/PIPELINE_GUIDE.md)

---

## [E15 Mobile Game Delivery Analysis](e15_delivery/README.md)

**Business question:** What does delivery performance look like across game phases, item buckets, vendors, and time for the E15 mobile game?

**Dataset:** Mobile game delivery records (28K raw rows) covering demand, fulfillment, and vendor performance dimensions.

**Pipeline:** raw CSV -> bronze -> silver -> gold (KPI tables by phase, section, vendor, item bucket, time trend) -> PowerPoint deck.

**Key outputs:** 5 analysis figures, `E15_Mobile_Delivery_Analysis.pptx`.

---

## Reference Assets

| Folder | Purpose |
|--------|---------|
| `ab_testing/` | Statistical A/B testing reference implementations (not a deliverable) |
| `de_template/` | Local-first data engineering template: Parquet -> Redpanda -> Flink -> Iceberg -> dbt (not a deliverable) |

---

## Repository Structure

```
vangaurd/
├── di_email_ab_experiment/    # 9:30am case study: DI email A/B experiment
├── fund_sales_intelligence/   # 2:00pm case study: mutual fund sales intelligence
├── e15_delivery/              # Tertiary: mobile game delivery analysis
├── ab_testing/                # Reference: A/B testing framework
├── de_template/               # Reference: data engineering template
├── data/                      # Shared staging area
└── outputs/                   # Shared output aggregation
```

Each deliverable project is self-contained with its own `pyproject.toml`, `uv.lock`, `src/`, `data/`, `dbt/`, `outputs/`, and `PIPELINE_GUIDE.md`.

## Setup

Each project uses `uv` for dependency management:

```bash
cd di_email_ab_experiment   # or fund_sales_intelligence / e15_delivery
uv sync
uv run <pipeline-command>   # see each project's README for commands
```
