import argparse

import pandas as pd

from vanguard_case.config.paths import (
    BRONZE_DIR,
    CANONICAL_WORKBOOK_PATH,
    RAW_EXTRACTED_DIR,
    VALIDATION_DIR,
    ensure_project_directories,
)
from vanguard_case.contracts.workbook_contract import WORKBOOK_SHEET_CONTRACTS
from vanguard_case.io.workbook import load_parquet_tables, write_json


def build_bronze_table(sheet_name: str, table: pd.DataFrame) -> pd.DataFrame:
    bronze = table.copy()
    bronze.insert(0, "source_row_number", pd.RangeIndex(start=1, stop=len(bronze) + 1))
    bronze["source_sheet_name"] = sheet_name
    bronze["source_workbook_name"] = CANONICAL_WORKBOOK_PATH.name
    bronze["bronze_loaded_at"] = pd.Timestamp.utcnow()
    bronze["bronze_row_hash"] = pd.util.hash_pandas_object(
        table.fillna("<NA>").astype("string"), index=False
    ).astype(str)
    return bronze


def run() -> dict:
    ensure_project_directories()
    tables = load_parquet_tables(RAW_EXTRACTED_DIR, tuple(WORKBOOK_SHEET_CONTRACTS.keys()))

    table_summaries: dict[str, dict[str, int]] = {}
    for sheet_name, table in tables.items():
        bronze = build_bronze_table(sheet_name, table)
        bronze.to_parquet(BRONZE_DIR / f"{sheet_name}.parquet", index=False)
        table_summaries[sheet_name] = {
            "row_count": int(len(bronze)),
            "lineage_columns_added": 5,
        }

    summary = {
        "tables": table_summaries,
        "source_workbook": str(CANONICAL_WORKBOOK_PATH),
    }
    write_json(summary, VALIDATION_DIR / "bronze_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build bronze Parquet tables from extracted raw sheets.")
    parser.parse_args()
    summary = run()
    for sheet_name, table_summary in summary["tables"].items():
        print(f"{sheet_name}: bronze rows={table_summary['row_count']}")


if __name__ == "__main__":
    main()
