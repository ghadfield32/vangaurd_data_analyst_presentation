from typing import Any

import numpy as np
import pandas as pd

from vanguard_case.contracts.workbook_contract import BASELINE_BALANCE_METRICS, EXPERIMENT_END_DT


def standardized_mean_difference(left: pd.Series, right: pd.Series) -> float:
    left_numeric = pd.to_numeric(left, errors="coerce").dropna()
    right_numeric = pd.to_numeric(right, errors="coerce").dropna()

    if left_numeric.empty or right_numeric.empty:
        return float("nan")

    left_variance = left_numeric.var(ddof=1)
    right_variance = right_numeric.var(ddof=1)
    pooled_std = np.sqrt((left_variance + right_variance) / 2)

    if pooled_std == 0 or np.isnan(pooled_std):
        return float("nan")

    return float((right_numeric.mean() - left_numeric.mean()) / pooled_std)


def campaign_balance_diagnostics(demos: pd.DataFrame) -> pd.DataFrame:
    ab_population = demos[demos["campaign"].isin([0, 1])].copy()
    if ab_population.empty:
        return pd.DataFrame()

    email_a = ab_population[ab_population["campaign"] == 0]
    email_b = ab_population[ab_population["campaign"] == 1]

    rows: list[dict[str, Any]] = []
    for metric in BASELINE_BALANCE_METRICS:
        rows.append(
            {
                "metric_name": metric,
                "email_a_mean": pd.to_numeric(email_a[metric], errors="coerce").mean(),
                "email_b_mean": pd.to_numeric(email_b[metric], errors="coerce").mean(),
                "mean_difference": pd.to_numeric(email_b[metric], errors="coerce").mean()
                - pd.to_numeric(email_a[metric], errors="coerce").mean(),
                "standardized_mean_difference": standardized_mean_difference(
                    email_a[metric], email_b[metric]
                ),
                "email_a_non_null_count": int(email_a[metric].notna().sum()),
                "email_b_non_null_count": int(email_b[metric].notna().sum()),
            }
        )

    diagnostics = pd.DataFrame(rows)
    diagnostics = diagnostics.sort_values(
        "standardized_mean_difference",
        key=lambda series: series.abs(),
        ascending=False,
    ).reset_index(drop=True)
    diagnostics["imbalance_rank"] = diagnostics.index + 1
    return diagnostics


def build_quality_findings(
    advisor_base: pd.DataFrame, web_events: pd.DataFrame | None = None
) -> pd.DataFrame:
    findings: list[dict[str, Any]] = [
        {
            "finding_name": "no_email_with_open_dt",
            "value": int(
                ((advisor_base["campaign"] == 2) & advisor_base["opened_email_flag"]).sum()
            ),
            "description": "Advisors marked as not receiving an email but with open_dt populated.",
        },
        {
            "finding_name": "no_email_with_click_dt",
            "value": int(
                ((advisor_base["campaign"] == 2) & advisor_base["clicked_email_flag"]).sum()
            ),
            "description": "Advisors marked as not receiving an email but with click_dt populated.",
        },
        {
            "finding_name": "pre_experiment_enrollment_count",
            "value": int(advisor_base["pre_experiment_enrollment_flag"].sum()),
            "description": "Advisors with enrollment dates before the experiment start.",
        },
        {
            "finding_name": "clicked_without_open_count",
            "value": int(
                (advisor_base["clicked_email_flag"] & ~advisor_base["opened_email_flag"]).sum()
            ),
            "description": "Advisors with click activity but no recorded open timestamp.",
        },
        {
            "finding_name": "bounced_with_open_count",
            "value": int(
                (advisor_base["bounced_email_flag"] & advisor_base["opened_email_flag"]).sum()
            ),
            "description": "Advisors with both bounce_dt and open_dt populated.",
        },
        {
            "finding_name": "open_after_experiment_end_count",
            "value": int((advisor_base["open_dt"].notna() & (advisor_base["open_dt"] > EXPERIMENT_END_DT)).sum()),
            "description": "Open timestamps recorded after the stated experiment end date.",
        },
        {
            "finding_name": "click_after_experiment_end_count",
            "value": int((advisor_base["click_dt"].notna() & (advisor_base["click_dt"] > EXPERIMENT_END_DT)).sum()),
            "description": "Click timestamps recorded after the stated experiment end date.",
        },
        {
            "finding_name": "welcome_after_experiment_end_count",
            "value": int(
                (advisor_base["first_welcome_dt"].notna() & (advisor_base["first_welcome_dt"] > EXPERIMENT_END_DT)).sum()
            ),
            "description": "Welcome-page visits recorded after the stated experiment end date.",
        },
        {
            "finding_name": "enrollment_after_experiment_end_count",
            "value": int(
                (advisor_base["first_enrollment_dt"].notna() & (advisor_base["first_enrollment_dt"] > EXPERIMENT_END_DT)).sum()
            ),
            "description": "First enrollment dates recorded after the stated experiment end date.",
        },
    ]

    if web_events is not None and not web_events.empty:
        findings.append(
            {
                "finding_name": "web_events_with_missing_page",
                "value": int(web_events["page"].isna().sum()),
                "description": "Deduplicated web events with missing page names.",
            }
        )

    return pd.DataFrame(findings)
