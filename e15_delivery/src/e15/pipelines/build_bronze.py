import argparse

import pandas as pd

from e15.config.paths import (
    BRONZE_DIR,
    RAW_DIR,
    SOURCE_WORKBOOK_PATH,
    VALIDATION_DIR,
    ensure_project_directories,
)
from e15.io.data_io import load_parquet, write_json, write_table


def build_bronze_table(df: pd.DataFrame) -> pd.DataFrame:
    bronze = df.copy()
    bronze.insert(0, "source_row_number", pd.RangeIndex(start=1, stop=len(bronze) + 1))
    bronze["source_sheet_name"] = "Delivery"
    bronze["source_workbook_name"] = SOURCE_WORKBOOK_PATH.name
    bronze["bronze_loaded_at"] = pd.Timestamp.utcnow()
    bronze["bronze_row_hash"] = pd.util.hash_pandas_object(
        df.fillna("<NA>").astype("string"), index=False
    ).astype(str)
    return bronze


def run() -> dict:
    ensure_project_directories()
    df = load_parquet(RAW_DIR, "delivery_raw")
    bronze = build_bronze_table(df)
    write_table(bronze, BRONZE_DIR, "delivery_bronze")

    summary = {
        "row_count": int(len(bronze)),
        "lineage_columns_added": 5,
        "source_workbook": str(SOURCE_WORKBOOK_PATH),
    }
    write_json(summary, VALIDATION_DIR / "bronze_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build bronze layer with lineage columns.")
    parser.parse_args()
    summary = run()
    print(f"Bronze rows: {summary['row_count']} (+{summary['lineage_columns_added']} lineage columns)")


if __name__ == "__main__":
    main()
