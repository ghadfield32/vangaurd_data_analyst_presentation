from typing import Any

import pandas as pd
from scipy.stats import fisher_exact
from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest

from vanguard_case.contracts.workbook_contract import FUNNEL_METRICS

QUARTILE_LABELS = ("Q1", "Q2", "Q3", "Q4")


def summarize_campaign_funnel(advisor_base: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []

    for campaign_label, campaign_slice in advisor_base.groupby("campaign_label", dropna=False):
        population = int(len(campaign_slice))
        for metric_name in FUNNEL_METRICS:
            success_count = int(campaign_slice[metric_name].astype(int).sum())
            rows.append(
                {
                    "campaign_label": campaign_label,
                    "metric_name": metric_name,
                    "population_count": population,
                    "success_count": success_count,
                    "success_rate": success_count / population if population else 0.0,
                }
            )

    return pd.DataFrame(rows)


def run_ab_hypothesis_tests(advisor_base: pd.DataFrame) -> pd.DataFrame:
    if "analysis_population_ab_flag" in advisor_base.columns:
        ab_population = advisor_base.loc[advisor_base["analysis_population_ab_flag"]].copy()
    else:
        ab_population = advisor_base[advisor_base["campaign_label"].isin(["Email A", "Email B"])].copy()
    email_a = ab_population[ab_population["campaign_label"] == "Email A"]
    email_b = ab_population[ab_population["campaign_label"] == "Email B"]

    rows: list[dict[str, Any]] = []
    for metric_name in FUNNEL_METRICS:
        email_a_success = int(email_a[metric_name].astype(int).sum())
        email_b_success = int(email_b[metric_name].astype(int).sum())
        email_a_population = int(len(email_a))
        email_b_population = int(len(email_b))

        contingency_table = [
            [email_a_success, email_a_population - email_a_success],
            [email_b_success, email_b_population - email_b_success],
        ]

        rare_cells_present = min(min(row) for row in contingency_table) < 5
        if rare_cells_present:
            _, p_value = fisher_exact(contingency_table)
            test_name = "fisher_exact"
        else:
            _, p_value = proportions_ztest(
                [email_a_success, email_b_success], [email_a_population, email_b_population]
            )
            test_name = "two_sample_proportion_z_test"

        confidence_interval = confint_proportions_2indep(
            count1=email_b_success,
            nobs1=email_b_population,
            count2=email_a_success,
            nobs2=email_a_population,
            method="newcomb",
            compare="diff",
        )

        email_a_rate = email_a_success / email_a_population if email_a_population else 0.0
        email_b_rate = email_b_success / email_b_population if email_b_population else 0.0

        rows.append(
            {
                "metric_name": metric_name,
                "test_name": test_name,
                "email_a_success_count": email_a_success,
                "email_a_population_count": email_a_population,
                "email_a_rate": email_a_rate,
                "email_b_success_count": email_b_success,
                "email_b_population_count": email_b_population,
                "email_b_rate": email_b_rate,
                "rate_difference_b_minus_a": email_b_rate - email_a_rate,
                "confidence_interval_low": confidence_interval[0],
                "confidence_interval_high": confidence_interval[1],
                "p_value": p_value,
            }
        )

    return pd.DataFrame(rows)


def _build_quantile_segment_frame(
    series: pd.Series,
    *,
    segment_name: str,
    default_display_name: str,
    fallback_display_name: str | None = None,
    fallback_value_labels: tuple[str, ...] | None = None,
    requested_segment_count: int = 4,
) -> pd.DataFrame:
    quantiles = pd.qcut(series, q=requested_segment_count, duplicates="drop")
    raw_values = quantiles.astype("string")
    realized_categories = [str(category) for category in quantiles.cat.categories]
    realized_segment_count = len(realized_categories)

    if realized_segment_count == requested_segment_count:
        segment_display_name = default_display_name
        segment_value_labels = QUARTILE_LABELS[:realized_segment_count]
        segmentation_method = "quantile"
    else:
        segment_display_name = fallback_display_name or default_display_name
        if fallback_value_labels and len(fallback_value_labels) == realized_segment_count:
            segment_value_labels = fallback_value_labels
        else:
            segment_value_labels = tuple(f"Band {index}" for index in range(1, realized_segment_count + 1))
        segmentation_method = "quantile_collapsed"

    value_label_lookup = dict(zip(realized_categories, segment_value_labels, strict=True))
    order_lookup = {category: index for index, category in enumerate(realized_categories, start=1)}

    segment_value_label = raw_values.map(value_label_lookup).fillna("Unknown")
    segment_order = raw_values.map(order_lookup).fillna(realized_segment_count + 1).astype(int)

    return pd.DataFrame(
        {
            "segment_name": segment_name,
            "segment_display_name": segment_display_name,
            "segment_value": raw_values,
            "segment_value_label": segment_value_label,
            "segment_value_detail": raw_values,
            "segment_order": segment_order,
            "requested_segment_count": requested_segment_count,
            "realized_segment_count": realized_segment_count,
            "segmentation_method": segmentation_method,
        },
        index=series.index,
    )


def _build_categorical_segment_frame(
    series: pd.Series,
    *,
    segment_name: str,
    segment_display_name: str,
    value_order: tuple[str, ...] | None = None,
) -> pd.DataFrame:
    raw_values = series.fillna("Unknown").astype("string")
    observed_values = raw_values.dropna().unique().tolist()

    order_lookup = {value: index for index, value in enumerate(observed_values, start=1)}
    if value_order:
        for index, value in enumerate(value_order, start=1):
            if value in observed_values:
                order_lookup[value] = index

    segment_order = raw_values.map(order_lookup).fillna(len(order_lookup) + 1).astype(int)

    return pd.DataFrame(
        {
            "segment_name": segment_name,
            "segment_display_name": segment_display_name,
            "segment_value": raw_values,
            "segment_value_label": raw_values,
            "segment_value_detail": raw_values,
            "segment_order": segment_order,
            "requested_segment_count": pd.NA,
            "realized_segment_count": raw_values.nunique(dropna=True),
            "segmentation_method": "categorical",
        },
        index=series.index,
    )


def build_segment_performance(advisor_base: pd.DataFrame) -> pd.DataFrame:
    ab_population = advisor_base.loc[advisor_base["analysis_population_ab_flag"]].copy()
    segment_frames = (
        _build_quantile_segment_frame(
            ab_population["balance"],
            segment_name="balance_quartile",
            default_display_name="Balance Quartile",
        ),
        _build_quantile_segment_frame(
            ab_population["tenure"],
            segment_name="tenure_quartile",
            default_display_name="Tenure Quartile",
        ),
        _build_quantile_segment_frame(
            ab_population["logon_ct"],
            segment_name="logon_ct_quartile",
            default_display_name="Logon Count Quartile",
        ),
        _build_quantile_segment_frame(
            ab_population["fund_ct"],
            segment_name="fund_ct_quartile",
            default_display_name="Fund Count Quartile",
            fallback_display_name="Fund Count Bands",
            fallback_value_labels=("Low", "Medium", "High"),
        ),
        _build_categorical_segment_frame(
            ab_population["gender_label"],
            segment_name="gender_label",
            segment_display_name="Gender",
            value_order=("Female", "Male", "Unknown"),
        ),
    )

    rows: list[dict[str, Any]] = []
    for segment_frame in segment_frames:
        segmented = pd.concat([ab_population, segment_frame], axis=1)
        grouped = (
            segmented.groupby(
                [
                    "segment_name",
                    "segment_display_name",
                    "segment_value",
                    "segment_value_label",
                    "segment_value_detail",
                    "segment_order",
                    "segmentation_method",
                    "requested_segment_count",
                    "realized_segment_count",
                    "campaign_label",
                ],
                dropna=False,
            )
            .agg(
                population_count=("part_id", "size"),
                opened_email_count=("opened_email_flag", "sum"),
                clicked_email_count=("clicked_email_flag", "sum"),
                started_web_process_count=("started_web_process_flag", "sum"),
                post_experiment_enrollment_count=("post_experiment_enrollment_flag", "sum"),
            )
            .reset_index()
        )
        grouped["opened_email_rate"] = grouped["opened_email_count"] / grouped["population_count"]
        grouped["clicked_email_rate"] = grouped["clicked_email_count"] / grouped["population_count"]
        grouped["started_web_process_rate"] = (
            grouped["started_web_process_count"] / grouped["population_count"]
        )
        grouped["post_experiment_enrollment_rate"] = (
            grouped["post_experiment_enrollment_count"] / grouped["population_count"]
        )
        rows.extend(grouped.to_dict(orient="records"))

    return pd.DataFrame(rows)[
        [
            "segment_name",
            "segment_display_name",
            "segment_value",
            "segment_value_label",
            "segment_value_detail",
            "segment_order",
            "segmentation_method",
            "requested_segment_count",
            "realized_segment_count",
            "campaign_label",
            "population_count",
            "opened_email_count",
            "opened_email_rate",
            "clicked_email_count",
            "clicked_email_rate",
            "started_web_process_count",
            "started_web_process_rate",
            "post_experiment_enrollment_count",
            "post_experiment_enrollment_rate",
        ]
    ]


def build_stage_reconciliation(
    advisor_base: pd.DataFrame,
    raw_summary: dict[str, Any],
    bronze_summary: dict[str, Any],
    silver_summary: dict[str, Any],
    gold_summary: dict[str, Any],
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []

    def add_row(
        stage_name: str,
        dataset_name: str,
        row_count: int,
        expected_change_reason: str,
        delta_from_previous_stage: int | None = None,
    ) -> None:
        rows.append(
            {
                "stage_name": stage_name,
                "dataset_name": dataset_name,
                "row_count": row_count,
                "delta_from_previous_stage": delta_from_previous_stage,
                "expected_change_reason": expected_change_reason,
            }
        )

    raw_profiles = raw_summary["sheet_profiles"]
    add_row("raw", "demos", raw_profiles["demos"]["row_count"], "Original demos sheet.")
    add_row("bronze", "demos", bronze_summary["tables"]["demos"]["row_count"], "Lineage columns added only.", 0)
    add_row("silver", "demos", silver_summary["tables"]["demos"]["row_count"], "Typed advisor table.", 0)
    add_row(
        "silver",
        "advisor_experiment_base",
        silver_summary["tables"]["advisor_experiment_base"]["row_count"],
        "Advisor-level analytical base after left joins; row preservation expected.",
        0,
    )

    add_row("raw", "web_data", raw_profiles["web_data"]["row_count"], "Original web_data sheet.")
    add_row(
        "bronze",
        "web_data",
        bronze_summary["tables"]["web_data"]["row_count"],
        "Lineage columns added only.",
        0,
    )
    add_row(
        "silver",
        "web_events",
        silver_summary["tables"]["web_events"]["row_count"],
        "Exact duplicate web rows removed.",
        silver_summary["tables"]["web_events"]["row_count"] - bronze_summary["tables"]["web_data"]["row_count"],
    )
    add_row(
        "silver",
        "web_funnel",
        silver_summary["tables"]["web_funnel"]["row_count"],
        "Web events collapsed to one row per advisor with web activity.",
        silver_summary["tables"]["web_funnel"]["row_count"] - silver_summary["tables"]["web_events"]["row_count"],
    )

    add_row("raw", "enroll_data", raw_profiles["enroll_data"]["row_count"], "Original enroll_data sheet.")
    add_row(
        "bronze",
        "enroll_data",
        bronze_summary["tables"]["enroll_data"]["row_count"],
        "Lineage columns added only.",
        0,
    )
    add_row(
        "silver",
        "enrollment_status",
        silver_summary["tables"]["enrollment_status"]["row_count"],
        "Exact duplicate enrollment rows removed and collapsed to one row per advisor.",
        silver_summary["tables"]["enrollment_status"]["row_count"]
        - bronze_summary["tables"]["enroll_data"]["row_count"],
    )

    add_row(
        "gold",
        "ab_population",
        gold_summary["tables"]["ab_population"]["row_count"],
        "Email A/B analytical population after excluding non-email advisors and pre-experiment enrollees.",
        gold_summary["tables"]["ab_population"]["row_count"]
        - silver_summary["tables"]["advisor_experiment_base"]["row_count"],
    )

    excluded_population_count = int(
        len(advisor_base) - gold_summary["tables"]["ab_population"]["row_count"]
    )
    rows.append(
        {
            "stage_name": "gold",
            "dataset_name": "ab_population_excluded_records",
            "row_count": excluded_population_count,
            "delta_from_previous_stage": None,
            "expected_change_reason": "4469 no-email advisors and 2 pre-experiment Email A enrollees excluded from the primary A/B population.",
        }
    )

    return pd.DataFrame(rows)
