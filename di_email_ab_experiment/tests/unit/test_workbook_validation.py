import pandas as pd

from vanguard_case.validation.workbook_checks import build_workbook_validation_summary


def test_workbook_validation_flags_missing_columns() -> None:
    tables = {
        "demos": pd.DataFrame(
            {
                "part_id": [1],
                "fund_ct": [2],
                "logon_ct": [3],
                "call_ct": [0],
                "balance": [100.0],
                "tenure": [5],
                "age": [45],
                "gender": [0],
                "click_dt": [pd.NaT],
                "bounce_dt": [pd.NaT],
                "open_dt": [pd.NaT],
            }
        ),
        "web_data": pd.DataFrame(
            {
                "part_id": [1],
                "web_session_id": ["s1"],
                "hit_dt": [pd.Timestamp("2020-08-01")],
                "page": ["welcome"],
            }
        ),
        "enroll_data": pd.DataFrame(
            {
                "part_id": [1],
                "curr_enrll_fl": [0],
                "unenrll_fl": [0],
                "curr_enrll_status": ["Not enrolled"],
                "enrll_dt": [pd.NaT],
                "unenrll_dt": [pd.NaT],
            }
        ),
    }

    summary = build_workbook_validation_summary(tables, "raw_data.xlsx")
    finding_names = {finding["check_name"] for finding in summary["findings"]}

    assert "missing_columns" in finding_names


def test_workbook_validation_profiles_duplicates() -> None:
    demos = pd.DataFrame(
        {
            "part_id": [1, 1],
            "fund_ct": [2, 2],
            "logon_ct": [3, 3],
            "call_ct": [0, 0],
            "balance": [100.0, 100.0],
            "tenure": [5, 5],
            "age": [45, 45],
            "gender": [0, 0],
            "campaign": [0, 0],
            "click_dt": [pd.NaT, pd.NaT],
            "bounce_dt": [pd.NaT, pd.NaT],
            "open_dt": [pd.NaT, pd.NaT],
        }
    )

    summary = build_workbook_validation_summary(
        {
            "demos": demos,
            "web_data": pd.DataFrame(columns=["part_id", "web_session_id", "hit_dt", "page"]),
            "enroll_data": pd.DataFrame(
                columns=[
                    "part_id",
                    "curr_enrll_fl",
                    "unenrll_fl",
                    "curr_enrll_status",
                    "enrll_dt",
                    "unenrll_dt",
                ]
            ),
        },
        "raw_data.xlsx",
    )

    assert summary["sheet_profiles"]["demos"]["duplicate_primary_key_rows"] == 1
