# Mutual Fund Sales Flow Intelligence: Territory & Market Penetration Analysis

> **Interview slot:** 2:00pm — Vanguard Financial Advisor Services
> **Deliverable:** 15-20 minute presentation
> **Assignment:** Analyze mutual fund flows across brokerages, geographies, fund categories, and territories; identify where Firm X should focus to maximize market share growth.

## Business Question

Where should Firm X's sales force focus to maximize mutual fund market share growth, and which territories, brokers, and fund categories represent the highest-priority opportunities?

## Assignment Overview

Firm X is an asset manager whose primary business is mutual fund products. Its sales force meets periodically with Financial Advisors at brokerage firms across the continental US, Alaska, Puerto Rico, and Hawaii. The goal is to:

1. Identify which territories, channels (IBD vs Wirehouse), and geographic markets offer the highest untapped opportunity.
2. Rank brokers and fund categories by market share and opportunity gap.
3. Surface where Firm X is winning, where it is losing, and what the highest-priority actions are for the sales force.

The deliverable is a 15-20 minute data analyst presentation covering market penetration, territory performance, broker ranking, category analysis, and a prioritized set of sales force recommendations.

## Dataset

Four semicolon-delimited transaction files (`data/raw/transactions/file1.txt` through `file4.txt`) plus a decoder spreadsheet:

| Column | Type | Description |
|--------|------|-------------|
| `broker_decoder` | str | Encoded 10-digit broker ID |
| `territory` | str | `I##` = IBD channel, `W##` = Wirehouse channel |
| `city_decoder` | str | Encoded 10-digit city ID |
| `ms_cat_decoder` | str | Encoded 10-digit Morningstar category ID |
| `zip` | str | 5-digit US ZIP code (human-readable) |
| `client` | float | Firm X sales $ at this intermediary (>= 0) |
| `opportunity` | float | Total market sales $ at this intermediary (>= client) |

**Structural invariant:** `client <= opportunity` on every row (Firm X cannot have more sales than total market).

**Decoder file:** `data/raw/decoder/Decoder-file.xlsx` — maps encoded broker, city, and category IDs to human-readable names. **Pipeline raises `FileNotFoundError` immediately if absent; there is no fallback.**

**Observed raw-stage results (full run):**

| Metric | Value |
|--------|-------|
| Total rows | 1,753,349 |
| File breakdown | file1: 437,786 / file2: 437,854 / file3: 439,290 / file4: 438,419 |
| Client sales sum | $5,660,967,738.47 |
| Opportunity sum | $137,350,771,299.01 |
| Overall market share | 4.12% |
| Unique broker IDs | 445 |
| Unique city IDs | 6,821 |
| Unique fund categories | 52 |

**Data quality findings documented (not patched):**
- 39 rows with negative `client` (likely redemptions/outflows — retained)
- 786 rows with negative `opportunity`
- 797 rows where `client > opportunity` (violates structural invariant — flagged)
- 2 broker IDs with no decoder match -> `broker_name` is NULL

## Pipeline Architecture

```
file1.txt ... file4.txt + Decoder-file.xlsx
    |
    v
[Stage 0] Establish raw inputs  -> confirm all 5 files present
    |
    v
[Stage 1] Extract raw           -> data/raw/extracted/transactions.parquet
    |                               data/raw/extracted/decoder_{broker,city,category}.parquet
    v
[Stage 2] Build bronze          -> data/bronze/transactions.parquet (140 MB)
    |                               (row-preserving landing + lineage columns)
    v
[Stage 3] Build silver          -> data/silver/transactions.parquet
    |                               data/silver/broker_master.parquet
    |                               (decoded IDs, market_share_pct, opportunity_gap, channel)
    v
[Stage 4] Build gold            -> data/gold/*.parquet + fund_intelligence.duckdb
    |                               (territory, broker, category, geography KPI tables)
    v
[Stage 5] dbt                   -> sources -> staging -> intermediate -> marts
    |
    v
[Stage 6] BI export             -> outputs/tables/ (Tableau/Power BI ready)
```

## Module Structure

```
src/fund_intelligence/
├── config/
│   └── paths.py                    # canonical project paths and directory creation
├── contracts/
│   └── sales_contract.py           # data file schema, decoder expectations, derived-field rules
├── io/
│   └── files.py                    # raw file reads, parquet writes, JSON writes, decoder loading
├── validation/
│   ├── raw_checks.py               # schema, integrity, and cross-table validation
│   └── kpi_checks.py               # sum reconciliation, market_share bounds, opportunity gap checks
├── analysis/
│   └── market_share.py             # territory/broker/category/geographic performance summaries
└── pipelines/
    ├── extract_raw.py              # combine files, load decoder, validate schema
    ├── build_bronze.py             # land raw-preserving bronze tables with lineage
    ├── build_silver.py             # decode identifiers, derive channel/market_share/gap fields
    ├── build_gold.py               # produce territory, broker, category, geography KPI tables
    └── export_bi_assets.py         # export curated gold for Tableau / Power BI
```

## How to Run

> **Prerequisite:** Place `Decoder-file.xlsx` in `data/raw/decoder/` before running any pipeline stage.

```bash
uv sync

# Stage 1: extract and validate raw files
uv run fund-sales-extract-raw

# Stage 2: land bronze
uv run fund-sales-build-bronze

# Stage 3: build silver (decode IDs, derive market share + opportunity gap)
uv run fund-sales-build-silver

# Stage 4: build gold (territory, broker, category, geography KPI tables)
uv run fund-sales-build-gold

# Stage 5: dbt (semantic layer)
cd dbt && dbt run && dbt test

# Stage 6: BI export
uv run fund-sales-export-bi
```

## Territory Encoding

| Prefix | Channel |
|--------|---------|
| `I` | IBD (independent broker-dealer) |
| `W` | Wirehouse |

The numeric suffix is the territory number within the channel.

## Derived Fields (Silver Layer)

| Field | Definition |
|-------|-----------|
| `channel` | `'IBD'` where territory starts with `I`; `'Wirehouse'` where starts with `W` |
| `territory_num` | Integer part of territory code after channel prefix |
| `market_share_pct` | `client / opportunity` where `opportunity > 0`; `NULL` where `opportunity == 0` |
| `opportunity_gap` | `opportunity - client` (the addressable sales upside) |
| `has_client_sales` | `client > 0` |
| `has_opportunity` | `opportunity > 0` |

## dbt Layer

| Layer | Role |
|-------|------|
| `sources` | Points to silver-layer Parquet outputs |
| `staging` | Thin pass-through; only layer that references `source()` |
| `intermediate` | Territory ranking, opportunity scoring logic |
| `marts` | Stakeholder-facing tables ready for Tableau and presentation slides |

## Observed Pipeline Results

| Stage | Rows | Notes |
|-------|------|-------|
| Raw extracted | 1,753,349 | Exact sum across 4 files |
| Bronze | 1,753,349 | Exact match to extracted (pipeline integrity confirmed) |
| Silver | 1,753,349 | Exact match; client sum and opportunity sum match bronze exactly |
| Silver (NULL market_share_pct) | 760,487 | Zero or negative opportunity — no market present |
| Silver (decoded brokers) | 444 distinct | 1 decoder entry has no transactions |

## Project Layout

```
fund_sales_intelligence/
├── PIPELINE_GUIDE.md              # full execution guide and status log
├── README.md                      # this file
├── pyproject.toml
├── uv.lock
├── data/
│   ├── raw/
│   │   ├── transactions/          # file1.txt through file4.txt (original, do not modify)
│   │   ├── decoder/               # Decoder-file.xlsx (REQUIRED - pipeline fails without it)
│   │   └── reference/             # project.txt instructions
│   ├── bronze/                    # row-preserving landing tables
│   ├── silver/                    # decoded, typed, derived-metric tables
│   ├── gold/                      # territory / broker / category KPI marts
│   └── validation/                # JSON QA summaries per stage
├── dbt/                           # dbt project (sources -> staging -> intermediate -> marts)
├── docs/
│   ├── analysis/                  # data model notes, key findings
│   ├── reference/                 # assignment brief
│   └── validation/                # written validation standards
├── outputs/
│   ├── figures/
│   ├── reports/
│   └── tables/
├── src/fund_intelligence/
└── tests/
```
