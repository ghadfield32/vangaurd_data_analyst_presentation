import argparse

from vanguard_case.config.paths import (
    CANONICAL_CASE_PROMPT_PATH,
    CANONICAL_WORKBOOK_PATH,
    RAW_EXTRACTED_DIR,
    TOP_LEVEL_CASE_PROMPT_PATH,
    VALIDATION_DIR,
    ensure_project_directories,
    resolve_source_workbook,
)
from vanguard_case.io.workbook import (
    copy_artifact,
    read_excel_workbook,
    write_json,
    write_sheet_exports,
)
from vanguard_case.validation.workbook_checks import build_workbook_validation_summary


def run(source_workbook: str | None = None) -> dict:
    ensure_project_directories()

    workbook_path = resolve_source_workbook(source_workbook)
    copy_artifact(workbook_path, CANONICAL_WORKBOOK_PATH)
    if TOP_LEVEL_CASE_PROMPT_PATH.exists():
        copy_artifact(TOP_LEVEL_CASE_PROMPT_PATH, CANONICAL_CASE_PROMPT_PATH)

    tables = read_excel_workbook(CANONICAL_WORKBOOK_PATH)
    write_sheet_exports(tables, RAW_EXTRACTED_DIR)

    summary = build_workbook_validation_summary(
        tables=tables,
        workbook_path=str(CANONICAL_WORKBOOK_PATH),
    )
    write_json(summary, VALIDATION_DIR / "raw_workbook_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract workbook tabs into raw CSV and Parquet files.")
    parser.add_argument(
        "--source-workbook",
        dest="source_workbook",
        default=None,
        help="Optional explicit workbook path. Defaults to data/raw/workbook/raw_data.xlsx or ./raw_data.xlsx.",
    )
    args = parser.parse_args()

    summary = run(args.source_workbook)
    print(f"Workbook extracted to {CANONICAL_WORKBOOK_PATH}.")
    for sheet_name, profile in summary["sheet_profiles"].items():
        print(
            f"{sheet_name}: rows={profile['row_count']}, "
            f"distinct_part_id_count={profile.get('distinct_part_id_count', 'n/a')}, "
            f"exact_duplicate_rows={profile['exact_duplicate_rows']}"
        )
    print(f"Validation findings captured: {len(summary['findings'])}")


if __name__ == "__main__":
    main()
