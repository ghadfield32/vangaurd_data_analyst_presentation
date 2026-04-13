import argparse

import pandas as pd

from vanguard_case.config.paths import GOLD_DIR, OUTPUTS_DIR, ensure_project_directories

TABLEAU_EXPORTS = (
    "campaign_funnel_summary",
    "campaign_balance_diagnostics",
    "hypothesis_tests",
    "data_quality_findings",
    "segment_performance",
    "stage_reconciliation",
)

POWER_BI_EXPORTS = TABLEAU_EXPORTS + ("ab_population",)


def run() -> None:
    ensure_project_directories()

    tableau_dir = OUTPUTS_DIR / "tables" / "tableau"
    power_bi_dir = OUTPUTS_DIR / "tables" / "power_bi"
    tableau_dir.mkdir(parents=True, exist_ok=True)
    power_bi_dir.mkdir(parents=True, exist_ok=True)

    for table_name in TABLEAU_EXPORTS:
        table = pd.read_parquet(GOLD_DIR / f"{table_name}.parquet")
        table.to_csv(tableau_dir / f"{table_name}.csv", index=False)

    for table_name in POWER_BI_EXPORTS:
        table = pd.read_parquet(GOLD_DIR / f"{table_name}.parquet")
        table.to_parquet(power_bi_dir / f"{table_name}.parquet", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export gold-layer datasets for Tableau CSV loading and Power BI Parquet loading."
    )
    parser.parse_args()
    run()
    print("Exported BI-ready files to outputs/tables/tableau and outputs/tables/power_bi.")


if __name__ == "__main__":
    main()
