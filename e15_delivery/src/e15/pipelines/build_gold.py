import argparse

from e15.analysis.delivery_analysis import (
    compute_kpi_game_phase,
    compute_kpi_item_bucket,
    compute_kpi_overall,
    compute_kpi_section,
    compute_kpi_time_trend,
    compute_kpi_vendor,
)
from e15.config.paths import (
    GOLD_DIR,
    SILVER_DIR,
    VALIDATION_DIR,
    ensure_project_directories,
)
from e15.io.data_io import load_parquet, write_json, write_table


def run() -> dict:
    ensure_project_directories()
    silver = load_parquet(SILVER_DIR, "delivery_silver")

    tables = {
        "kpi_overall": compute_kpi_overall(silver),
        "kpi_time_trend": compute_kpi_time_trend(silver),
        "kpi_vendor": compute_kpi_vendor(silver),
        "kpi_section": compute_kpi_section(silver),
        "kpi_item_bucket": compute_kpi_item_bucket(silver),
        "kpi_game_phase": compute_kpi_game_phase(silver),
    }

    for name, df in tables.items():
        write_table(df, GOLD_DIR, name)

    summary = {name: {"row_count": int(len(df))} for name, df in tables.items()}
    write_json(summary, VALIDATION_DIR / "gold_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build gold KPI tables.")
    parser.parse_args()
    summary = run()
    for name, info in summary.items():
        print(f"{name}: {info['row_count']} rows")


if __name__ == "__main__":
    main()
