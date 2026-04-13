"""
Stage 2: Build bronze layer.

Adds lineage columns to every raw extracted table. No business logic.
Row count must match extracted exactly.
"""

import hashlib
import sys
from datetime import datetime, timezone

import pandas as pd

from fund_intelligence.config import paths
from fund_intelligence.io.files import load_parquet, write_json, write_parquet
from fund_intelligence.validation.kpi_checks import check_row_count_match


def add_lineage(df: pd.DataFrame, source_name: str) -> pd.DataFrame:
    loaded_at = datetime.now(timezone.utc).isoformat()
    df = df.copy()
    df["bronze_source_name"] = source_name
    df["bronze_row_number"] = range(1, len(df) + 1)
    df["bronze_loaded_at"] = loaded_at
    df["bronze_row_hash"] = df.apply(
        lambda row: hashlib.sha256(
            "|".join(str(v) for v in row.values).encode()
        ).hexdigest(),
        axis=1,
    )
    return df


def run() -> None:
    paths.ensure_project_directories()

    extracted_dir = paths.RAW_EXTRACTED_DIR
    bronze_dir = paths.BRONZE_DIR

    findings: list[dict] = []
    stage_summary: dict = {"stage": "bronze", "tables": {}}

    # Process transactions
    print("Building bronze: transactions...")
    tx = load_parquet(extracted_dir / "transactions.parquet")
    tx_bronze = add_lineage(tx, "transactions")
    findings.extend(check_row_count_match(len(tx), len(tx_bronze), "extracted", "bronze"))
    write_parquet(tx_bronze, bronze_dir / "transactions.parquet")
    stage_summary["tables"]["transactions"] = {
        "extracted_rows": len(tx),
        "bronze_rows": len(tx_bronze),
    }
    print(f"  transactions: {len(tx_bronze):,} rows")

    # Process decoder tables
    for key in ("broker", "city", "category"):
        src_path = extracted_dir / f"decoder_{key}.parquet"
        if src_path.exists():
            print(f"Building bronze: decoder_{key}...")
            dec = load_parquet(src_path)
            dec_bronze = add_lineage(dec, f"decoder_{key}")
            findings.extend(
                check_row_count_match(len(dec), len(dec_bronze), f"extracted_{key}", f"bronze_{key}")
            )
            write_parquet(dec_bronze, bronze_dir / f"decoder_{key}.parquet")
            stage_summary["tables"][f"decoder_{key}"] = {
                "extracted_rows": len(dec),
                "bronze_rows": len(dec_bronze),
            }
            print(f"  decoder_{key}: {len(dec_bronze):,} rows")

    error_count = sum(1 for f in findings if f["severity"] == "ERROR")
    if error_count > 0:
        for err in [f for f in findings if f["severity"] == "ERROR"]:
            print(f"  ERROR: {err}")
        raise ValueError(
            f"Bronze build failed: {error_count} row count mismatch error(s). "
            "This is a pipeline defect."
        )

    stage_summary["findings"] = findings
    write_json(stage_summary, paths.VALIDATION_DIR / "bronze_summary.json")
    print(f"Bronze complete: {error_count} errors")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    run()


if __name__ == "__main__":
    main()
