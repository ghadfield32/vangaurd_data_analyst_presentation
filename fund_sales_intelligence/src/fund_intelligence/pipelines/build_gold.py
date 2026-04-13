"""
Stage 4: Build gold layer.

Produces analyst-ready KPI and performance tables from the silver layer.
All rankings and quantile thresholds are data-derived — no hard-coded cutoffs.
"""

import sys

from fund_intelligence.analysis.market_share import (
    build_channel_comparison,
    build_opportunity_gaps,
    build_stage_reconciliation,
    compute_cross_performance,
    compute_performance_summary,
)
from fund_intelligence.config import paths
from fund_intelligence.io.files import load_parquet, write_json, write_parquet
from fund_intelligence.validation.kpi_checks import check_sum_reconciliation


def run() -> None:
    paths.ensure_project_directories()

    print("Loading silver transactions...")
    silver = load_parquet(paths.SILVER_DIR / "transactions.parquet")
    print(f"  Silver rows: {len(silver):,}")

    findings: list[dict] = []

    # --- Territory performance ---
    print("Building territory_performance...")
    territory_perf = compute_performance_summary(
        silver, group_col="territory", label_col="channel"
    )
    write_parquet(territory_perf, paths.GOLD_DIR / "territory_performance.parquet")
    print(f"  {len(territory_perf):,} territories")

    # --- Channel comparison ---
    print("Building channel_comparison...")
    channel_comp = build_channel_comparison(silver)
    write_parquet(channel_comp, paths.GOLD_DIR / "channel_comparison.parquet")

    # --- Broker performance ---
    print("Building broker_performance...")
    broker_perf = compute_performance_summary(silver, group_col="broker_name")
    write_parquet(broker_perf, paths.GOLD_DIR / "broker_performance.parquet")
    print(f"  {len(broker_perf):,} brokers")

    # --- Category performance ---
    print("Building category_performance...")
    cat_perf = compute_performance_summary(silver, group_col="category_name")
    write_parquet(cat_perf, paths.GOLD_DIR / "category_performance.parquet")
    print(f"  {len(cat_perf):,} categories")

    # --- Geographic performance (by ZIP) ---
    print("Building geographic_performance...")
    geo_perf = compute_performance_summary(silver, group_col="zip")
    write_parquet(geo_perf, paths.GOLD_DIR / "geographic_performance.parquet")
    print(f"  {len(geo_perf):,} ZIPs")

    # --- Opportunity gaps (top decile by gap, zero client sales) ---
    print("Building opportunity_gaps...")
    opp_gaps = build_opportunity_gaps(
        silver,
        group_cols=["broker_name", "territory", "channel"],
        gap_quantile=0.9,
    )
    write_parquet(opp_gaps, paths.GOLD_DIR / "opportunity_gaps.parquet")
    print(f"  {len(opp_gaps):,} high-opportunity gaps identified")

    # --- Broker x Category cross-tab ---
    print("Building broker_category_performance...")
    broker_cat = compute_cross_performance(silver, "broker_name", "category_name")
    write_parquet(broker_cat, paths.GOLD_DIR / "broker_category_performance.parquet")
    print(f"  {len(broker_cat):,} broker-category pairs")

    # --- Territory x Category cross-tab ---
    print("Building territory_category_performance...")
    territory_cat = compute_cross_performance(silver, "territory", "category_name")
    write_parquet(
        territory_cat, paths.GOLD_DIR / "territory_category_performance.parquet"
    )
    print(f"  {len(territory_cat):,} territory-category pairs")

    # --- Channel x Category cross-tab ---
    print("Building channel_category_performance...")
    channel_cat = compute_cross_performance(silver, "channel", "category_name")
    write_parquet(channel_cat, paths.GOLD_DIR / "channel_category_performance.parquet")
    print(f"  {len(channel_cat):,} channel-category pairs")

    # --- Sum reconciliation gold vs silver ---
    territory_perf_recon = territory_perf.rename(
        columns={"total_client": "client", "total_opportunity": "opportunity"}
    )
    findings.extend(
        check_sum_reconciliation(
            silver,
            territory_perf_recon,
            ["client", "opportunity"],
            "silver",
            "territory_performance",
        )
    )

    # --- Stage reconciliation ---
    bronze_df = load_parquet(paths.BRONZE_DIR / "transactions.parquet")
    stages = [
        {
            "stage": "raw_extracted",
            "row_count": len(bronze_df),
            "client_sum": None,
            "opportunity_sum": None,
        },
        {
            "stage": "bronze",
            "row_count": len(bronze_df),
            "client_sum": float(bronze_df["client"].sum()),
            "opportunity_sum": float(bronze_df["opportunity"].sum()),
        },
        {
            "stage": "silver",
            "row_count": len(silver),
            "client_sum": float(silver["client"].sum()),
            "opportunity_sum": float(silver["opportunity"].sum()),
        },
        {
            "stage": "gold_territory_performance",
            "row_count": len(territory_perf),
            "client_sum": float(territory_perf["total_client"].sum()),
            "opportunity_sum": float(territory_perf["total_opportunity"].sum()),
        },
    ]
    stage_recon = build_stage_reconciliation(stages)
    write_parquet(stage_recon, paths.GOLD_DIR / "stage_reconciliation.parquet")

    error_count = sum(1 for f in findings if f["severity"] == "ERROR")
    write_json(
        {
            "stage": "gold",
            "findings": findings,
            "error_count": error_count,
            "tables": {
                "territory_performance": len(territory_perf),
                "channel_comparison": len(channel_comp),
                "broker_performance": len(broker_perf),
                "category_performance": len(cat_perf),
                "geographic_performance": len(geo_perf),
                "opportunity_gaps": len(opp_gaps),
                "broker_category_performance": len(broker_cat),
                "territory_category_performance": len(territory_cat),
                "channel_category_performance": len(channel_cat),
            },
        },
        paths.VALIDATION_DIR / "gold_summary.json",
    )

    print(f"Gold complete: {error_count} errors")
    print(f"  Overall market share: {silver['client'].sum() / silver['opportunity'].sum():.2%}")
    if len(opp_gaps) > 0:
        print(f"  Top opportunity gap: ${opp_gaps['opportunity_gap'].iloc[0]:,.0f}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    run()


if __name__ == "__main__":
    main()
