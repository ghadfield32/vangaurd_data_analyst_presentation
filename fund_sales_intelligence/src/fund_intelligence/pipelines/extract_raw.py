"""
Stage 1: Extract raw data.

Reads the four transaction files, validates schema and integrity, writes
the transactions parquet and a partial validation summary. Then loads
Decoder-file.xlsx, validates decoder coverage, writes decoder parquets,
and finalizes the validation summary.

Decoder is required: the pipeline raises FileNotFoundError if it is absent.
"""

import sys

import pandas as pd

from fund_intelligence.config import paths
from fund_intelligence.contracts.sales_contract import DECODER_CONTRACT
from fund_intelligence.io.files import (
    combine_transaction_files,
    read_decoder_sheet,
    write_json,
    write_parquet,
)
from fund_intelligence.validation.raw_checks import (
    check_decoder_coverage,
    profile_combined,
    validate_numeric_columns,
    validate_territory_codes,
    validate_transaction_schema,
)


def run() -> None:
    paths.ensure_project_directories()

    # --- Read and combine transaction files ---
    transaction_paths = paths.require_transaction_files()
    print("Reading transaction files...")
    combined = combine_transaction_files(transaction_paths)
    print(f"  Combined rows: {len(combined):,}")

    # --- Validate schema; stop on schema errors ---
    findings: list[dict] = []
    findings.extend(validate_transaction_schema(combined, "combined"))
    schema_errors = [f for f in findings if f["severity"] == "ERROR"]
    if schema_errors:
        for err in schema_errors:
            print(f"  SCHEMA ERROR: {err['check']} - {err['detail']}")
        raise ValueError(
            f"Schema validation failed with {len(schema_errors)} error(s). "
            "Fix the source files before continuing."
        )

    # --- Cast numeric columns ---
    for col in ["client", "opportunity"]:
        combined[col] = pd.to_numeric(combined[col], errors="coerce")

    # --- Numeric integrity checks (client>opportunity = WARNING, not stop) ---
    findings.extend(validate_numeric_columns(combined, "combined"))
    findings.extend(validate_territory_codes(combined, "combined"))

    # --- Profile and write transactions parquet ---
    profile = profile_combined(combined)
    print("Writing transactions parquet...")
    write_parquet(combined, paths.RAW_EXTRACTED_DIR / "transactions.parquet")

    # --- Require decoder file (fails loudly if absent) ---
    decoder_path = paths.require_decoder()

    # --- Read decoder file (single sheet, multiple decoder pairs) ---
    # Sheet is cached so it is read only once even when all keys share the same sheet.
    # Each key's parquet is deduplicated on its id_column — the raw sheet has 6,822
    # rows (one per broker/city/category combo) so the same ID repeats across rows.
    print("Reading decoder file...")
    decoder_frames: dict[str, pd.DataFrame] = {}
    _sheet_cache: dict[str, pd.DataFrame] = {}
    for key, contract in DECODER_CONTRACT.items():
        try:
            if contract.sheet_name not in _sheet_cache:
                _sheet_cache[contract.sheet_name] = read_decoder_sheet(
                    decoder_path, contract.sheet_name
                )
            sheet_df = _sheet_cache[contract.sheet_name]
            subset = sheet_df[[contract.id_column, contract.name_column]].drop_duplicates(
                subset=[contract.id_column]
            )
            decoder_frames[key] = subset
            print(
                f"  Decoder '{key}': {len(subset):,} unique IDs "
                f"(from {len(sheet_df):,} rows in '{contract.sheet_name}')"
            )
        except KeyError as exc:
            raise ValueError(
                f"Decoder column not found for key '{key}'. "
                f"Expected '{contract.id_column}' and '{contract.name_column}'. "
                f"Available: {list(sheet_df.columns)}. "
                "Update DECODER_CONTRACT in contracts/sales_contract.py."
            ) from exc

    # --- Cross-check decoder coverage ---
    col_map = {
        "broker": ("broker_decoder", DECODER_CONTRACT["broker"].id_column),
        "city": ("city_decoder", DECODER_CONTRACT["city"].id_column),
        "category": ("ms_cat_decoder", DECODER_CONTRACT["category"].id_column),
    }
    for key, (tx_col, dec_col) in col_map.items():
        if key in decoder_frames:
            findings.extend(
                check_decoder_coverage(combined, decoder_frames[key], tx_col, dec_col, key)
            )

    # --- Write decoder parquets ---
    for key, df in decoder_frames.items():
        write_parquet(df, paths.RAW_EXTRACTED_DIR / f"decoder_{key}.parquet")

    # --- Write validation summary ---
    error_count = sum(1 for f in findings if f["severity"] == "ERROR")
    warning_count = sum(1 for f in findings if f["severity"] == "WARNING")
    summary = {
        "stage": "raw_extract",
        "profile": profile,
        "findings": findings,
        "rows_per_source_file": profile["rows_per_source_file"],
        "total_rows": profile["total_rows"],
        "error_count": error_count,
        "warning_count": warning_count,
    }
    write_json(summary, paths.VALIDATION_DIR / "raw_summary.json")

    print(
        f"Extract complete: {profile['total_rows']:,} rows, "
        f"{error_count} errors, {warning_count} warnings"
    )
    print(f"  client sum:      ${profile.get('client_sum', 0):,.2f}")
    print(f"  opportunity sum: ${profile.get('opportunity_sum', 0):,.2f}")
    for src, cnt in sorted(profile["rows_per_source_file"].items()):
        print(f"  {src}: {cnt:,} rows")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    run()


if __name__ == "__main__":
    main()
