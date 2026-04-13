import pandas as pd

from vanguard_case.analysis.ab_readout import (
    build_segment_performance,
    run_ab_hypothesis_tests,
    summarize_campaign_funnel,
)
from vanguard_case.validation.kpi_checks import campaign_balance_diagnostics


def _sample_advisor_base() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "part_id": [1, 2, 3, 4],
            "campaign": [0, 0, 1, 1],
            "campaign_label": ["Email A", "Email A", "Email B", "Email B"],
            "opened_email_flag": [True, False, True, True],
            "clicked_email_flag": [False, False, True, False],
            "entered_web_experience_flag": [False, False, True, True],
            "started_web_process_flag": [False, False, True, False],
            "post_experiment_enrollment_flag": [False, False, True, False],
            "analysis_population_ab_flag": [True, True, True, True],
            "fund_ct": [1, 2, 3, 4],
            "logon_ct": [2, 2, 5, 5],
            "call_ct": [0, 0, 2, 2],
            "balance": [100.0, 200.0, 300.0, 400.0],
            "tenure": [5, 6, 7, 8],
            "age": [40, 41, 42, 43],
            "gender_label": ["Female", "Male", "Female", "Unknown"],
        }
    )


def test_summarize_campaign_funnel_contains_all_metrics() -> None:
    summary = summarize_campaign_funnel(_sample_advisor_base())
    assert len(summary) == 10
    assert set(summary["campaign_label"]) == {"Email A", "Email B"}


def test_run_ab_hypothesis_tests_returns_one_row_per_metric() -> None:
    test_results = run_ab_hypothesis_tests(_sample_advisor_base())
    assert len(test_results) == 5
    opened_row = test_results.loc[test_results["metric_name"] == "opened_email_flag"].iloc[0]
    assert opened_row["email_a_success_count"] == 1
    assert opened_row["email_b_success_count"] == 2


def test_campaign_balance_diagnostics_ranks_metrics() -> None:
    diagnostics = campaign_balance_diagnostics(_sample_advisor_base())
    assert len(diagnostics) == 6
    assert diagnostics["imbalance_rank"].tolist() == [1, 2, 3, 4, 5, 6]


def test_build_segment_performance_adds_display_labels_for_true_quartiles() -> None:
    segments = build_segment_performance(_sample_advisor_base())
    balance_segments = segments.loc[segments["segment_name"] == "balance_quartile"]

    assert balance_segments["segment_display_name"].iloc[0] == "Balance Quartile"
    assert set(balance_segments["segment_value_label"]) == {"Q1", "Q2", "Q3", "Q4"}
    assert balance_segments["realized_segment_count"].unique().tolist() == [4]
    assert balance_segments["segmentation_method"].unique().tolist() == ["quantile"]


def test_build_segment_performance_marks_collapsed_quantiles_as_bands() -> None:
    advisor_base = pd.DataFrame(
        {
            "part_id": list(range(1, 17)),
            "campaign_label": ["Email A"] * 8 + ["Email B"] * 8,
            "opened_email_flag": [True, False] * 8,
            "clicked_email_flag": [False, True] * 8,
            "started_web_process_flag": [False, False, True, False] * 4,
            "post_experiment_enrollment_flag": [False] * 16,
            "analysis_population_ab_flag": [True] * 16,
            "fund_ct": [5, 6, 6, 6, 6, 7, 7, 8] * 2,
            "logon_ct": list(range(1, 17)),
            "call_ct": [0] * 16,
            "balance": [float(value) for value in range(100, 116)],
            "tenure": [float(value) for value in range(1, 17)],
            "age": list(range(40, 56)),
            "gender_label": ["Female", "Male", "Unknown", "Female"] * 4,
        }
    )

    segments = build_segment_performance(advisor_base)
    fund_segments = segments.loc[segments["segment_name"] == "fund_ct_quartile"]

    assert fund_segments["segment_display_name"].iloc[0] == "Fund Count Bands"
    assert set(fund_segments["segment_value_label"]) == {"Low", "Medium", "High"}
    assert fund_segments["realized_segment_count"].unique().tolist() == [3]
    assert fund_segments["segmentation_method"].unique().tolist() == ["quantile_collapsed"]
