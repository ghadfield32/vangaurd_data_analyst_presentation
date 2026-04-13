"""
Stage 6: Export BI assets.

Exports curated gold outputs as Tableau CSVs and Power BI Parquets.
BI layer consumes gold outputs only — no KPI logic is redefined here.
"""

import sys

import pyarrow as pa
import pyarrow.parquet as pq

from fund_intelligence.config import paths
from fund_intelligence.io.files import load_parquet

GOLD_TABLES = [
    "territory_performance",
    "channel_comparison",
    "broker_performance",
    "category_performance",
    "geographic_performance",
    "opportunity_gaps",
    "broker_category_performance",
    "territory_category_performance",
    "channel_category_performance",
    "stage_reconciliation",
]


def run() -> None:
    paths.ensure_project_directories()
    tableau_dir = paths.OUTPUTS_DIR / "tables" / "tableau"
    power_bi_dir = paths.OUTPUTS_DIR / "tables" / "power_bi"

    for name in GOLD_TABLES:
        src = paths.GOLD_DIR / f"{name}.parquet"
        if not src.exists():
            raise FileNotFoundError(
                f"Gold table not found: {src}. Run fund-sales-build-gold first."
            )
        df = load_parquet(src)

        # Tableau CSV
        csv_path = tableau_dir / f"{name}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8")

        # Power BI Parquet
        pq_path = power_bi_dir / f"{name}.parquet"
        pq.write_table(pa.Table.from_pandas(df, preserve_index=False), pq_path)

        print(f"  Exported {name}: {len(df):,} rows")

    print(f"BI export complete: {len(GOLD_TABLES)} tables to tableau/ and power_bi/")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    run()


if __name__ == "__main__":
    main()
