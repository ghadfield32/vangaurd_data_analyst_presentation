"""
Core KPI computation for the E15 mobile delivery dataset.

All functions accept the silver-layer DataFrame (with derived columns already applied)
and return summary DataFrames suitable for the gold layer.
"""

import pandas as pd

from e15.contracts.delivery_contract import (
    LONG_DELAY_PERCENTILE,
    MIN_SECTION_ORDERS,
    SLA_10,
    SLA_15,
    SLA_20,
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _percentile(pct: float):
    return lambda x: x.quantile(pct)


# ---------------------------------------------------------------------------
# KPI tables
# ---------------------------------------------------------------------------

def compute_kpi_overall(df: pd.DataFrame) -> pd.DataFrame:
    """Single-row headline KPI block."""
    dm = df["delivery_min"]
    rows = [
        {
            "total_orders": int(len(df)),
            "mean_min": round(float(dm.mean()), 2),
            "median_min": round(float(dm.median()), 2),
            "p90_min": round(float(dm.quantile(0.90)), 2),
            "p95_min": round(float(dm.quantile(0.95)), 2),
            "max_min": round(float(dm.max()), 2),
            "avg_items_per_order": round(float(df["Item Count"].mean()), 2),
            "peak_15min_order_volume": int(df.groupby("submit_15min_bin").size().max()),
            "pct_within_10": round(float((dm <= SLA_10).mean()), 4),
            "pct_within_15": round(float((dm <= SLA_15).mean()), 4),
            "pct_within_20": round(float((dm <= SLA_20).mean()), 4),
            "orders_exceeding_p90": int((df["long_delay_flag"]).sum()),
        }
    ]
    return pd.DataFrame(rows)


def compute_kpi_time_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Delivery performance by 15-minute submission window."""
    agg = (
        df.groupby("submit_15min_bin", observed=True)
        .agg(
            order_count=("Order ID", "count"),
            mean_min=("delivery_min", "mean"),
            median_min=("delivery_min", "median"),
            p90_min=("delivery_min", _percentile(0.90)),
            pct_within_15=("within_15_flag", "mean"),
        )
        .reset_index()
        .rename(columns={"submit_15min_bin": "time_bin"})
    )
    agg["mean_min"] = agg["mean_min"].round(2)
    agg["median_min"] = agg["median_min"].round(2)
    agg["p90_min"] = agg["p90_min"].round(2)
    agg["pct_within_15"] = agg["pct_within_15"].round(4)
    # Add readable label for charting
    agg["time_bin_label"] = agg["time_bin"].dt.strftime("%I:%M %p")
    return agg


def compute_kpi_vendor(df: pd.DataFrame) -> pd.DataFrame:
    """Delivery performance and workload by vendor (territory)."""
    agg = (
        df.groupby("Vendor", observed=True)
        .agg(
            order_count=("Order ID", "count"),
            mean_min=("delivery_min", "mean"),
            median_min=("delivery_min", "median"),
            p90_min=("delivery_min", _percentile(0.90)),
            max_min=("delivery_min", "max"),
            avg_items=("Item Count", "mean"),
            pct_within_10=("within_10_flag", "mean"),
            pct_within_15=("within_15_flag", "mean"),
            pct_within_20=("within_20_flag", "mean"),
            pct_long_delay=("long_delay_flag", "mean"),
        )
        .reset_index()
    )
    for col in ("mean_min", "median_min", "p90_min", "max_min", "avg_items"):
        agg[col] = agg[col].round(2)
    for col in ("pct_within_10", "pct_within_15", "pct_within_20", "pct_long_delay"):
        agg[col] = agg[col].round(4)
    # Add primary sections served (top 5 by order volume)
    section_top = (
        df.groupby(["Vendor", "Section"], observed=True)
        .size()
        .reset_index(name="n")
        .sort_values(["Vendor", "n"], ascending=[True, False])
        .groupby("Vendor")
        .head(5)
        .groupby("Vendor")["Section"]
        .apply(lambda s: ", ".join(str(x) for x in s))
        .reset_index()
        .rename(columns={"Section": "top_sections"})
    )
    agg = agg.merge(section_top, on="Vendor", how="left")
    return agg.sort_values("p90_min")


def compute_kpi_section(df: pd.DataFrame) -> pd.DataFrame:
    """Delivery performance by section (min-volume filtered)."""
    agg = (
        df.groupby("Section", observed=True)
        .agg(
            order_count=("Order ID", "count"),
            mean_min=("delivery_min", "mean"),
            median_min=("delivery_min", "median"),
            primary_vendor=("Vendor", lambda s: s.value_counts().index[0]),
        )
        .reset_index()
    )
    agg = agg[agg["order_count"] >= MIN_SECTION_ORDERS].copy()
    agg["mean_min"] = agg["mean_min"].round(2)
    agg["median_min"] = agg["median_min"].round(2)
    return agg.sort_values("mean_min", ascending=False)


def compute_kpi_item_bucket(df: pd.DataFrame) -> pd.DataFrame:
    """Delivery performance by item count bucket."""
    agg = (
        df.groupby("item_bucket", observed=True)
        .agg(
            order_count=("Order ID", "count"),
            mean_min=("delivery_min", "mean"),
            median_min=("delivery_min", "median"),
            p90_min=("delivery_min", _percentile(0.90)),
            pct_within_15=("within_15_flag", "mean"),
        )
        .reset_index()
    )
    for col in ("mean_min", "median_min", "p90_min"):
        agg[col] = agg[col].round(2)
    agg["pct_within_15"] = agg["pct_within_15"].round(4)
    return agg


def compute_kpi_game_phase(df: pd.DataFrame) -> pd.DataFrame:
    """Delivery performance and demand by game phase."""
    agg = (
        df.groupby("game_phase", observed=True)
        .agg(
            order_count=("Order ID", "count"),
            mean_min=("delivery_min", "mean"),
            median_min=("delivery_min", "median"),
            p90_min=("delivery_min", _percentile(0.90)),
            pct_within_15=("within_15_flag", "mean"),
            pct_long_delay=("long_delay_flag", "mean"),
        )
        .reset_index()
    )
    for col in ("mean_min", "median_min", "p90_min"):
        agg[col] = agg[col].round(2)
    for col in ("pct_within_15", "pct_long_delay"):
        agg[col] = agg[col].round(4)
    return agg
