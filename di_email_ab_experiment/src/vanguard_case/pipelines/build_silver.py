import argparse
from typing import Any

import pandas as pd

from vanguard_case.config.paths import (
    BRONZE_DIR,
    SILVER_DIR,
    VALIDATION_DIR,
    ensure_project_directories,
)
from vanguard_case.contracts.workbook_contract import (
    EMAIL_GROUP_LABELS,
    EXPERIMENT_START_DT,
    GENDER_LABELS,
    WORKBOOK_SHEET_CONTRACTS,
)
from vanguard_case.io.workbook import load_parquet_tables, write_json
from vanguard_case.validation.kpi_checks import campaign_balance_diagnostics


def prepare_demos(table: pd.DataFrame) -> pd.DataFrame:
    contract = WORKBOOK_SHEET_CONTRACTS["demos"]
    demos = table[list(contract.required_columns)].copy()

    for column_name in contract.numeric_columns:
        demos[column_name] = pd.to_numeric(demos[column_name], errors="coerce")

    for column_name in ("gender", "campaign"):
        demos[column_name] = pd.to_numeric(demos[column_name], errors="coerce").astype("Int64")

    for column_name in contract.datetime_columns:
        demos[column_name] = pd.to_datetime(demos[column_name], errors="coerce")

    demos["gender_label"] = demos["gender"].map(GENDER_LABELS)
    demos["campaign_label"] = demos["campaign"].map(EMAIL_GROUP_LABELS)
    demos["received_email_flag"] = demos["campaign"].isin([0, 1]).astype(bool)
    demos["opened_email_flag"] = demos["open_dt"].notna().astype(bool)
    demos["clicked_email_flag"] = demos["click_dt"].notna().astype(bool)
    demos["bounced_email_flag"] = demos["bounce_dt"].notna().astype(bool)
    return demos


def prepare_web_events(table: pd.DataFrame) -> pd.DataFrame:
    contract = WORKBOOK_SHEET_CONTRACTS["web_data"]
    web_events = table[list(contract.required_columns)].drop_duplicates().copy()
    web_events["hit_dt"] = pd.to_datetime(web_events["hit_dt"], errors="coerce")
    web_events["page"] = web_events["page"].astype("string").str.strip()
    web_events["page_normalized"] = web_events["page"].str.lower()
    return web_events


def build_web_funnel(web_events: pd.DataFrame) -> pd.DataFrame:
    if web_events.empty:
        return pd.DataFrame(
            columns=[
                "part_id",
                "entered_web_experience_flag",
                "started_web_process_flag",
                "first_hit_dt",
                "first_welcome_dt",
                "web_event_count",
                "web_session_count",
            ]
        )

    overall = (
        web_events.groupby("part_id", as_index=False)
        .agg(
            first_hit_dt=("hit_dt", "min"),
            web_event_count=("part_id", "size"),
            web_session_count=("web_session_id", "nunique"),
        )
        .assign(entered_web_experience_flag=True)
    )

    welcome = (
        web_events.loc[web_events["page_normalized"] == "welcome"]
        .groupby("part_id", as_index=False)
        .agg(first_welcome_dt=("hit_dt", "min"))
        .assign(started_web_process_flag=True)
    )

    funnel = overall.merge(welcome, on="part_id", how="left")
    funnel["started_web_process_flag"] = funnel["started_web_process_flag"].fillna(False)
    return funnel


def prepare_enrollment_status(table: pd.DataFrame) -> pd.DataFrame:
    contract = WORKBOOK_SHEET_CONTRACTS["enroll_data"]
    enrollments = table[list(contract.required_columns)].drop_duplicates().copy()
    enrollments["curr_enrll_fl"] = pd.to_numeric(
        enrollments["curr_enrll_fl"], errors="coerce"
    ).astype("Int64")
    enrollments["unenrll_fl"] = pd.to_numeric(
        enrollments["unenrll_fl"], errors="coerce"
    ).astype("Int64")
    enrollments["curr_enrll_status"] = enrollments["curr_enrll_status"].astype("string").str.strip()
    enrollments["enrll_dt"] = pd.to_datetime(enrollments["enrll_dt"], errors="coerce")
    enrollments["unenrll_dt"] = pd.to_datetime(enrollments["unenrll_dt"], errors="coerce")

    summary = (
        enrollments.sort_values(["part_id", "enrll_dt", "unenrll_dt"], na_position="last")
        .groupby("part_id", as_index=False)
        .agg(
            first_enrollment_dt=("enrll_dt", "min"),
            first_unenrollment_dt=("unenrll_dt", "min"),
            currently_enrolled_flag=("curr_enrll_fl", "max"),
            ever_unenrolled_flag=("unenrll_fl", "max"),
            current_enrollment_status=(
                "curr_enrll_status",
                lambda values: values.dropna().iloc[-1] if not values.dropna().empty else pd.NA,
            ),
            enrollment_record_count=("part_id", "size"),
        )
    )
    summary["pre_experiment_enrollment_flag"] = summary["first_enrollment_dt"] < EXPERIMENT_START_DT
    summary["post_experiment_enrollment_flag"] = summary["first_enrollment_dt"] >= EXPERIMENT_START_DT
    return summary


def build_advisor_experiment_base(
    demos: pd.DataFrame, web_funnel: pd.DataFrame, enrollment_status: pd.DataFrame
) -> pd.DataFrame:
    advisor_base = demos.merge(web_funnel, on="part_id", how="left").merge(
        enrollment_status, on="part_id", how="left"
    )

    for column_name in (
        "entered_web_experience_flag",
        "started_web_process_flag",
        "pre_experiment_enrollment_flag",
        "post_experiment_enrollment_flag",
    ):
        advisor_base[column_name] = advisor_base[column_name].fillna(False).astype(bool)

    advisor_base["currently_enrolled_flag"] = advisor_base["currently_enrolled_flag"].fillna(0).astype(
        "Int64"
    )
    advisor_base["ever_unenrolled_flag"] = advisor_base["ever_unenrolled_flag"].fillna(0).astype("Int64")
    advisor_base["enrollment_record_count"] = advisor_base["enrollment_record_count"].fillna(0).astype(
        "Int64"
    )
    advisor_base["analysis_population_ab_flag"] = (
        advisor_base["campaign"].isin([0, 1]).astype(bool)
        & advisor_base["pre_experiment_enrollment_flag"].eq(False)
    ).astype(bool)
    return advisor_base


def run() -> dict[str, Any]:
    ensure_project_directories()
    bronze_tables = load_parquet_tables(BRONZE_DIR, tuple(WORKBOOK_SHEET_CONTRACTS.keys()))

    demos = prepare_demos(bronze_tables["demos"])
    web_events = prepare_web_events(bronze_tables["web_data"])
    web_funnel = build_web_funnel(web_events)
    enrollment_status = prepare_enrollment_status(bronze_tables["enroll_data"])
    advisor_base = build_advisor_experiment_base(demos, web_funnel, enrollment_status)

    demos.to_parquet(SILVER_DIR / "demos.parquet", index=False)
    web_events.to_parquet(SILVER_DIR / "web_events.parquet", index=False)
    web_funnel.to_parquet(SILVER_DIR / "web_funnel.parquet", index=False)
    enrollment_status.to_parquet(SILVER_DIR / "enrollment_status.parquet", index=False)
    advisor_base.to_parquet(SILVER_DIR / "advisor_experiment_base.parquet", index=False)

    balance_diagnostics = campaign_balance_diagnostics(demos)

    summary = {
        "tables": {
            "demos": {"row_count": int(len(demos))},
            "web_events": {"row_count": int(len(web_events))},
            "web_funnel": {"row_count": int(len(web_funnel))},
            "enrollment_status": {"row_count": int(len(enrollment_status))},
            "advisor_experiment_base": {"row_count": int(len(advisor_base))},
        },
        "deduplication": {
            "web_exact_duplicates_removed": int(
                len(bronze_tables["web_data"])
                - len(
                    bronze_tables["web_data"][
                        list(WORKBOOK_SHEET_CONTRACTS["web_data"].required_columns)
                    ].drop_duplicates()
                )
            ),
            "enrollment_exact_duplicates_removed": int(
                len(bronze_tables["enroll_data"])
                - len(
                    bronze_tables["enroll_data"][
                        list(WORKBOOK_SHEET_CONTRACTS["enroll_data"].required_columns)
                    ].drop_duplicates()
                )
            ),
        },
        "anomalies": {
            "no_email_with_open_dt": int(
                ((advisor_base["campaign"] == 2) & advisor_base["opened_email_flag"]).sum()
            ),
            "no_email_with_click_dt": int(
                ((advisor_base["campaign"] == 2) & advisor_base["clicked_email_flag"]).sum()
            ),
            "pre_experiment_enrollment_count": int(
                advisor_base["pre_experiment_enrollment_flag"].sum()
            ),
        },
        "campaign_balance_diagnostics": balance_diagnostics.to_dict(orient="records"),
    }
    write_json(summary, VALIDATION_DIR / "silver_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build typed and conformed silver tables.")
    parser.parse_args()
    summary = run()
    for table_name, table_summary in summary["tables"].items():
        print(f"{table_name}: silver rows={table_summary['row_count']}")


if __name__ == "__main__":
    main()
