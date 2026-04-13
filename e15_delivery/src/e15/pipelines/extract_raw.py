import argparse
from pathlib import Path

from e15.config.paths import (
    RAW_DIR,
    SOURCE_WORKBOOK_PATH,
    VALIDATION_DIR,
    ensure_project_directories,
)
from e15.contracts.delivery_contract import RAW_COLUMNS, SHEET_NAME, WORKBOOK_NAME
from e15.io.data_io import read_delivery_workbook, write_json, write_table


def run(source_workbook: str | None = None) -> dict:
    ensure_project_directories()

    workbook_path = Path(source_workbook) if source_workbook else SOURCE_WORKBOOK_PATH
    if not workbook_path.exists():
        raise FileNotFoundError(f"Workbook not found: {workbook_path}")

    df = read_delivery_workbook(workbook_path, SHEET_NAME)

    missing_cols = [c for c in RAW_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")

    duplicate_count = int(df.duplicated(subset=["Order ID"]).sum())
    null_counts = df[list(RAW_COLUMNS)].isnull().sum().to_dict()

    write_table(df, RAW_DIR, "delivery_raw")

    summary = {
        "source_workbook": str(workbook_path),
        "workbook_name": WORKBOOK_NAME,
        "sheet_name": SHEET_NAME,
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": list(df.columns),
        "duplicate_order_ids": duplicate_count,
        "null_counts": {k: int(v) for k, v in null_counts.items()},
    }
    write_json(summary, VALIDATION_DIR / "raw_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract E15 delivery workbook to raw Parquet/CSV.")
    parser.add_argument("--source-workbook", dest="source_workbook", default=None)
    args = parser.parse_args()

    summary = run(args.source_workbook)
    print(f"Extracted {summary['row_count']} rows from {summary['workbook_name']}")
    print(f"Duplicate Order IDs: {summary['duplicate_order_ids']}")
    print(f"Null counts: {summary['null_counts']}")


if __name__ == "__main__":
    main()
