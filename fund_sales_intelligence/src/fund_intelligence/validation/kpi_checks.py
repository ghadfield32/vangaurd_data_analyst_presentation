"""
KPI and reconciliation checks for silver and gold layers.
"""

import pandas as pd


def check_row_count_match(
    upstream_count: int, downstream_count: int, upstream_label: str, downstream_label: str
) -> list[dict]:
    """Verify that downstream row count exactly matches upstream (no rows gained or lost)."""
    findings = []
    if upstream_count != downstream_count:
        findings.append({
            "severity": "ERROR",
            "check": "row_count_mismatch",
            "upstream": upstream_label,
            "downstream": downstream_label,
            "upstream_count": upstream_count,
            "downstream_count": downstream_count,
            "delta": downstream_count - upstream_count,
        })
    return findings


def check_sum_reconciliation(
    upstream_df: pd.DataFrame,
    downstream_df: pd.DataFrame,
    columns: list[str],
    upstream_label: str,
    downstream_label: str,
) -> list[dict]:
    """Verify that dollar sums are preserved through a pipeline layer."""
    findings = []
    for col in columns:
        if col not in upstream_df.columns or col not in downstream_df.columns:
            continue
        upstream_sum = float(pd.to_numeric(upstream_df[col], errors="coerce").sum())
        downstream_sum = float(pd.to_numeric(downstream_df[col], errors="coerce").sum())
        delta = abs(downstream_sum - upstream_sum)
        tolerance = 0.01  # floating-point rounding tolerance only
        if delta > tolerance:
            findings.append({
                "severity": "ERROR",
                "check": "sum_mismatch",
                "column": col,
                "upstream": upstream_label,
                "downstream": downstream_label,
                "upstream_sum": upstream_sum,
                "downstream_sum": downstream_sum,
                "delta": downstream_sum - upstream_sum,
            })
    return findings


def check_market_share_bounds(df: pd.DataFrame) -> list[dict]:
    """Verify market_share_pct is NULL or in [0.0, 1.0]."""
    findings = []
    if "market_share_pct" not in df.columns:
        return findings

    share = pd.to_numeric(df["market_share_pct"], errors="coerce")
    non_null = share.dropna()
    out_of_bounds = ((non_null < 0) | (non_null > 1)).sum()
    if out_of_bounds > 0:
        findings.append({
            "severity": "ERROR",
            "check": "market_share_out_of_bounds",
            "detail": f"{out_of_bounds} rows have market_share_pct outside [0, 1]",
            "out_of_bounds_count": int(out_of_bounds),
        })

    null_count = int(share.isna().sum())
    return findings + [{
        "severity": "INFO",
        "check": "market_share_null_count",
        "detail": (
            f"{null_count} rows have NULL market_share_pct "
            "(expected: rows where opportunity == 0)"
        ),
        "null_count": null_count,
    }]


def check_opportunity_gap_nonnegative(df: pd.DataFrame) -> list[dict]:
    """Verify opportunity_gap >= 0 on all rows."""
    findings = []
    if "opportunity_gap" not in df.columns:
        return findings

    gap = pd.to_numeric(df["opportunity_gap"], errors="coerce")
    negative_count = int((gap < -0.01).sum())  # allow minor float rounding
    if negative_count > 0:
        findings.append({
            "severity": "ERROR",
            "check": "negative_opportunity_gap",
            "detail": f"{negative_count} rows have opportunity_gap < 0 (client > opportunity)",
            "negative_count": negative_count,
        })
    return findings


def build_stage_reconciliation(stages: list[dict]) -> pd.DataFrame:
    """
    Build a stage reconciliation table.

    stages: list of dicts with keys:
        stage, row_count, client_sum, opportunity_sum
    """
    rows = []
    for i, stage in enumerate(stages):
        prev = stages[i - 1] if i > 0 else None
        rows.append({
            "stage": stage["stage"],
            "row_count": stage["row_count"],
            "client_sum": stage.get("client_sum"),
            "opportunity_sum": stage.get("opportunity_sum"),
            "row_delta_from_prev": (
                stage["row_count"] - prev["row_count"] if prev else None
            ),
            "client_delta_from_prev": (
                stage.get("client_sum", 0) - prev.get("client_sum", 0) if prev else None
            ),
        })
    return pd.DataFrame(rows)
