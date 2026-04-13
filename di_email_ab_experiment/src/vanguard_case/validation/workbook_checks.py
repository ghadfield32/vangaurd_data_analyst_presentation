from collections.abc import Iterable
from typing import Any

import pandas as pd

from vanguard_case.contracts.workbook_contract import EXPERIMENT_START_DT, WORKBOOK_SHEET_CONTRACTS


def build_workbook_validation_summary(
    tables: dict[str, pd.DataFrame], workbook_path: str
) -> dict[str, Any]:
    findings = validate_workbook_contract(tables)
    findings.extend(build_cross_table_findings(tables))
    sheet_profiles = {
        sheet_name: profile_sheet(sheet_name, table) for sheet_name, table in tables.items()
    }
    return {
        "workbook_path": workbook_path,
        "expected_sheets": list(WORKBOOK_SHEET_CONTRACTS.keys()),
        "sheet_profiles": sheet_profiles,
        "findings": findings,
    }


def validate_workbook_contract(tables: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    expected_sheets = set(WORKBOOK_SHEET_CONTRACTS)
    actual_sheets = set(tables)

    missing_sheets = sorted(expected_sheets - actual_sheets)
    if missing_sheets:
        findings.append(
            _finding(
                severity="error",
                check_name="missing_sheets",
                message=f"Missing workbook sheets: {', '.join(missing_sheets)}.",
                value=missing_sheets,
            )
        )

    unexpected_sheets = sorted(actual_sheets - expected_sheets)
    if unexpected_sheets:
        findings.append(
            _finding(
                severity="warning",
                check_name="unexpected_sheets",
                message=f"Unexpected workbook sheets present: {', '.join(unexpected_sheets)}.",
                value=unexpected_sheets,
            )
        )

    for sheet_name, contract in WORKBOOK_SHEET_CONTRACTS.items():
        if sheet_name not in tables:
            continue

        table = tables[sheet_name]
        missing_columns = [
            column for column in contract.required_columns if column not in table.columns
        ]
        if missing_columns:
            findings.append(
                _finding(
                    severity="error",
                    check_name="missing_columns",
                    sheet_name=sheet_name,
                    message=f"{sheet_name} is missing required columns.",
                    value=missing_columns,
                )
            )

        unexpected_columns = [
            column for column in table.columns if column not in contract.required_columns
        ]
        if unexpected_columns:
            findings.append(
                _finding(
                    severity="warning",
                    check_name="unexpected_columns",
                    sheet_name=sheet_name,
                    message=f"{sheet_name} contains unexpected columns.",
                    value=unexpected_columns,
                )
            )

        for column_name, allowed_values in contract.enum_columns.items():
            if column_name not in table.columns:
                continue
            invalid_values = sorted(
                value
                for value in table[column_name].dropna().unique().tolist()
                if value not in allowed_values
            )
            if invalid_values:
                findings.append(
                    _finding(
                        severity="error",
                        check_name="invalid_enum_values",
                        sheet_name=sheet_name,
                        column_name=column_name,
                        message=f"{sheet_name}.{column_name} contains invalid enum values.",
                        value=invalid_values,
                    )
                )

        if contract.primary_key:
            duplicate_primary_keys = int(table.duplicated(list(contract.primary_key)).sum())
            if duplicate_primary_keys:
                findings.append(
                    _finding(
                        severity="warning",
                        check_name="duplicate_primary_key_rows",
                        sheet_name=sheet_name,
                        message=f"{sheet_name} has duplicate primary-key rows.",
                        value=duplicate_primary_keys,
                    )
                )

    return findings


def profile_sheet(sheet_name: str, table: pd.DataFrame) -> dict[str, Any]:
    profile: dict[str, Any] = {
        "row_count": int(len(table)),
        "column_count": int(len(table.columns)),
        "columns": list(table.columns),
        "null_counts": {column: int(table[column].isna().sum()) for column in table.columns},
        "exact_duplicate_rows": int(table.duplicated().sum()),
    }

    if "part_id" in table.columns:
        profile["distinct_part_id_count"] = int(table["part_id"].nunique(dropna=True))

    contract = WORKBOOK_SHEET_CONTRACTS.get(sheet_name)
    if contract and contract.primary_key:
        profile["duplicate_primary_key_rows"] = int(
            table.duplicated(list(contract.primary_key)).sum()
        )

    return profile


def build_cross_table_findings(tables: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    demos = tables.get("demos")
    web_data = tables.get("web_data")
    enroll_data = tables.get("enroll_data")

    if demos is not None and "part_id" in demos.columns:
        demo_ids = set(demos["part_id"].dropna().tolist())

        for sheet_name, table in (("web_data", web_data), ("enroll_data", enroll_data)):
            if table is None or "part_id" not in table.columns:
                continue
            orphan_count = int((~table["part_id"].isin(demo_ids)).sum())
            if orphan_count:
                findings.append(
                    _finding(
                        severity="warning",
                        check_name="orphan_part_id_values",
                        sheet_name=sheet_name,
                        message=f"{sheet_name} contains part_id values not present in demos.",
                        value=orphan_count,
                    )
                )

        if {"campaign", "open_dt"}.issubset(demos.columns):
            no_email_open_count = int(
                ((demos["campaign"] == 2) & demos["open_dt"].notna()).sum()
            )
            if no_email_open_count:
                findings.append(
                    _finding(
                        severity="warning",
                        check_name="no_email_with_open_dt",
                        sheet_name="demos",
                        message="Advisors marked as not receiving an email still have open_dt populated.",
                        value=no_email_open_count,
                    )
                )

        if {"campaign", "click_dt"}.issubset(demos.columns):
            no_email_click_count = int(
                ((demos["campaign"] == 2) & demos["click_dt"].notna()).sum()
            )
            if no_email_click_count:
                findings.append(
                    _finding(
                        severity="warning",
                        check_name="no_email_with_click_dt",
                        sheet_name="demos",
                        message="Advisors marked as not receiving an email still have click_dt populated.",
                        value=no_email_click_count,
                    )
                )

    if enroll_data is not None and "enrll_dt" in enroll_data.columns:
        enrollment_dates = pd.to_datetime(enroll_data["enrll_dt"], errors="coerce")
        pre_experiment_count = int((enrollment_dates < EXPERIMENT_START_DT).sum())
        if pre_experiment_count:
            findings.append(
                _finding(
                    severity="warning",
                    check_name="pre_experiment_enrollment",
                    sheet_name="enroll_data",
                    message="Enrollment records exist before the experiment start date.",
                    value=pre_experiment_count,
                )
            )

    return findings


def _finding(
    *,
    severity: str,
    check_name: str,
    message: str,
    value: Any,
    sheet_name: str | None = None,
    column_name: str | None = None,
) -> dict[str, Any]:
    finding = {
        "severity": severity,
        "check_name": check_name,
        "message": message,
        "value": value,
    }
    if sheet_name:
        finding["sheet_name"] = sheet_name
    if column_name:
        finding["column_name"] = column_name
    return finding


def findings_to_frame(findings: Iterable[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(list(findings))
