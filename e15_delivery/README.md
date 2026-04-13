# E15 Mobile Game Delivery Analysis

> **Type:** Tertiary case study
> **Deliverable:** PowerPoint report (`E15_Mobile_Delivery_Analysis.pptx`)

## Business Question

What does delivery performance look like across game phases, item buckets, vendors, and time for the E15 mobile game, and where are the highest-impact improvement opportunities?

## Assignment Overview

Analysis of mobile game delivery performance data. The pipeline ingests raw delivery records, cleans and structures them through a medallion architecture, computes KPIs across multiple analytical dimensions, and produces both static figures and a slide deck.

## Dataset

Raw delivery CSV (`data/raw/delivery_raw.csv`) — approximately 28K rows covering delivery events with dimensions for:
- Game phase
- Delivery section
- Item bucket / complexity
- Vendor
- Time trend

## Pipeline Architecture

```
delivery_raw.csv
    |
    v
[Stage 1] Extract raw    -> data/raw/delivery_raw.parquet
    |
    v
[Stage 2] Build bronze   -> data/bronze/delivery_bronze.parquet
    |                       (row-preserving landing + lineage columns)
    v
[Stage 3] Build silver   -> data/silver/delivery_silver.parquet
    |                       (typed, cleaned, derived fields)
    v
[Stage 4] Build gold     -> data/gold/kpi_overall.parquet
    |                       data/gold/kpi_game_phase.parquet
    |                       data/gold/kpi_section.parquet
    |                       data/gold/kpi_item_bucket.parquet
    |                       data/gold/kpi_vendor.parquet
    |                       data/gold/kpi_time_trend.parquet
    v
[Stage 5] Build deck     -> outputs/reports/E15_Mobile_Delivery_Analysis.pptx
                            outputs/figures/fig_demand_trend.png
                            outputs/figures/fig_game_phase.png
                            outputs/figures/fig_item_complexity.png
                            outputs/figures/fig_service_level.png
                            outputs/figures/fig_vendor_performance.png
```

## Module Structure

```
src/e15/
├── config/         # canonical project paths
├── contracts/      # data schema and field rules
├── io/             # file reading and writing helpers
├── analysis/       # KPI computation logic
└── pipelines/
    ├── extract_raw.py      # load and export raw CSV
    ├── build_bronze.py     # land with lineage columns
    ├── build_silver.py     # type, clean, derive fields
    ├── build_gold.py       # KPI tables by dimension
    └── build_deck.py       # generate figures and PowerPoint
```

## How to Run

```bash
uv sync

uv run e15-extract-raw
uv run e15-build-bronze
uv run e15-build-silver
uv run e15-build-gold
uv run e15-build-deck
```

## Outputs

| File | Description |
|------|-------------|
| `outputs/reports/E15_Mobile_Delivery_Analysis.pptx` | Full slide deck |
| `outputs/figures/fig_demand_trend.png` | Delivery demand over time |
| `outputs/figures/fig_game_phase.png` | Performance by game phase |
| `outputs/figures/fig_item_complexity.png` | Delivery by item complexity bucket |
| `outputs/figures/fig_service_level.png` | Service level KPIs |
| `outputs/figures/fig_vendor_performance.png` | Vendor comparison |

## Project Layout

```
e15_delivery/
├── README.md
├── pyproject.toml
├── uv.lock
├── data/
│   ├── raw/          # delivery_raw.csv (original source)
│   ├── bronze/       # row-preserving landing
│   ├── silver/       # cleaned and typed
│   ├── gold/         # KPI tables by dimension
│   └── validation/   # JSON QA summaries per stage
├── outputs/
│   ├── figures/      # PNG charts
│   ├── reports/      # PowerPoint deck
│   └── tables/
├── src/e15/
└── tests/
```
