"""
Market share analysis functions for the fund_sales_intelligence pipeline.

All ranking and quantile thresholds are derived from the data.
No hard-coded cutoffs for 'good' vs. 'bad' market share.
"""

import pandas as pd


def compute_performance_summary(
    df: pd.DataFrame,
    group_col: str,
    label_col: str | None = None,
) -> pd.DataFrame:
    """
    Aggregate silver transactions to performance metrics at a given grain.

    Parameters
    ----------
    df : silver transactions DataFrame (must have client, opportunity, market_share_pct)
    group_col : column to group by (e.g. 'territory', 'broker_name', 'category_name', 'zip')
    label_col : optional human-readable label column (e.g. 'channel' added alongside territory)

    Returns
    -------
    DataFrame with one row per group_col value, sorted by opportunity_gap descending.
    """
    agg_cols: dict = {
        "client": "sum",
        "opportunity": "sum",
    }
    if label_col and label_col in df.columns:
        agg_cols[label_col] = "first"

    summary = df.groupby(group_col, dropna=False).agg(agg_cols).reset_index()
    summary.columns = [group_col] + (
        ["total_client", "total_opportunity", label_col]
        if label_col and label_col in df.columns
        else ["total_client", "total_opportunity"]
    )

    summary["opportunity_gap"] = summary["total_opportunity"] - summary["total_client"]
    summary["market_share_pct"] = summary.apply(
        lambda row: row["total_client"] / row["total_opportunity"]
        if row["total_opportunity"] > 0
        else None,
        axis=1,
    )
    summary["rank_by_gap"] = (
        summary["opportunity_gap"].rank(method="min", ascending=False).astype(int)
    )
    summary["rank_by_share"] = summary["market_share_pct"].rank(
        method="min", ascending=False, na_option="bottom"
    ).astype(int)

    return summary.sort_values("rank_by_gap").reset_index(drop=True)


def build_opportunity_gaps(
    df: pd.DataFrame,
    group_cols: list[str],
    gap_quantile: float = 0.9,
) -> pd.DataFrame:
    """
    Return rows where opportunity_gap is in the top quantile AND client == 0.

    The quantile threshold is derived from the data — no hard-coded dollar value.
    """
    agg = (
        df.groupby(group_cols, dropna=False)
        .agg(total_client=("client", "sum"), total_opportunity=("opportunity", "sum"))
        .reset_index()
    )
    agg["opportunity_gap"] = agg["total_opportunity"] - agg["total_client"]

    gap_threshold = agg["opportunity_gap"].quantile(gap_quantile)
    high_gap = agg["opportunity_gap"] >= gap_threshold
    zero_client = agg["total_client"] == 0

    result = agg[high_gap & zero_client].copy()
    result["gap_quantile_threshold"] = gap_threshold
    return result.sort_values("opportunity_gap", ascending=False).reset_index(drop=True)


def build_channel_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate performance by channel (IBD vs. Wirehouse)."""
    return compute_performance_summary(df, group_col="channel")


def compute_cross_performance(
    df: pd.DataFrame,
    dim1: str,
    dim2: str,
) -> pd.DataFrame:
    """
    Aggregate client/opportunity at the intersection of two dimensions.

    Returns one row per (dim1, dim2) pair with opportunity_gap and
    market_share_pct. Rows are ranked by opportunity_gap descending
    within each dim1 group so the highest-gap category per broker (or
    territory, or channel) sorts to the top.

    market_share_pct is NULL where total_opportunity == 0 (no market present).
    All thresholds are data-derived — no hard-coded cutoffs.
    """
    agg = (
        df.groupby([dim1, dim2], dropna=False)
        .agg(total_client=("client", "sum"), total_opportunity=("opportunity", "sum"))
        .reset_index()
    )
    agg["opportunity_gap"] = agg["total_opportunity"] - agg["total_client"]
    agg["market_share_pct"] = pd.NA
    mask = agg["total_opportunity"] > 0
    agg.loc[mask, "market_share_pct"] = (
        agg.loc[mask, "total_client"] / agg.loc[mask, "total_opportunity"]
    )
    agg["market_share_pct"] = agg["market_share_pct"].astype("Float64")
    agg["rank_within_dim1_by_gap"] = (
        agg.groupby(dim1, dropna=False)["opportunity_gap"]
        .rank(ascending=False, method="min")
        .astype("Int64")
    )
    return agg.sort_values([dim1, "rank_within_dim1_by_gap"]).reset_index(drop=True)


def build_stage_reconciliation(stages: list[dict]) -> pd.DataFrame:
    """
    Build a stage-level reconciliation table.

    Each stage dict must have: stage, row_count, client_sum, opportunity_sum.
    """
    rows = []
    for i, stage in enumerate(stages):
        prev = stages[i - 1] if i > 0 else None
        rows.append(
            {
                "stage": stage["stage"],
                "row_count": stage["row_count"],
                "client_sum": stage.get("client_sum"),
                "opportunity_sum": stage.get("opportunity_sum"),
                "row_delta": (
                    stage["row_count"] - prev["row_count"] if prev else None
                ),
                "client_delta": (
                    (stage.get("client_sum") or 0) - (prev.get("client_sum") or 0)
                    if prev
                    else None
                ),
            }
        )
    return pd.DataFrame(rows)
