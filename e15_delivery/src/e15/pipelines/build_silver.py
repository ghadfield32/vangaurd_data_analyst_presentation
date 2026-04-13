"""
Silver layer: type conversion, feature engineering, derived columns.

Derived columns added:
  delivery_min            - end-to-end cycle time in minutes
  submit_15min_bin        - submission time floored to nearest 15-minute interval
  minutes_from_event_start - signed minutes relative to 1:20 PM event start
  game_phase              - categorical game period
  item_bucket             - order complexity bucket
  long_delay_flag         - True if delivery_min >= system P90
  within_10_flag          - delivery_min <= 10
  within_15_flag          - delivery_min <= 15
  within_20_flag          - delivery_min <= 20
"""

import argparse
import datetime

import pandas as pd

from e15.config.paths import (
    BRONZE_DIR,
    SILVER_DIR,
    VALIDATION_DIR,
    ensure_project_directories,
)
from e15.contracts.delivery_contract import (
    EVENT_START_MINUTES_FROM_MIDNIGHT,
    GAME_PHASE_BINS,
    GAME_PHASE_LABELS,
    ITEM_BUCKET_BINS,
    ITEM_BUCKET_LABELS,
    LONG_DELAY_PERCENTILE,
    SLA_10,
    SLA_15,
    SLA_20,
)
from e15.io.data_io import load_parquet, write_json, write_table

# Base date for converting time objects to full datetimes (arbitrary, same for all rows)
_BASE_DATE = datetime.date(2000, 1, 1)


def _time_col_to_minutes(series: pd.Series) -> pd.Series:
    """Convert a column of datetime.time objects to float minutes from midnight."""
    def _t_to_min(t):
        if isinstance(t, datetime.time):
            return t.hour * 60 + t.minute + t.second / 60
        if isinstance(t, (int, float)):
            # Excel serial fraction of day
            return t * 1440
        return float("nan")

    return series.apply(_t_to_min)


def _time_col_to_dt(series: pd.Series) -> pd.Series:
    """Convert a column of datetime.time objects to full datetime64 (base date 2000-01-01)."""
    def _t_to_dt(t):
        if isinstance(t, datetime.time):
            return datetime.datetime.combine(_BASE_DATE, t)
        return None

    return pd.to_datetime(series.apply(_t_to_dt))


def _minutes_to_timestamp_bin(minutes: pd.Series) -> pd.Series:
    """Floor minutes-from-midnight to 15-min bins and return as Timestamp."""
    floored = (minutes // 15).astype(int) * 15
    return floored.apply(
        lambda m: pd.Timestamp(_BASE_DATE) + pd.Timedelta(minutes=int(m))
    )


def build_silver(df: pd.DataFrame) -> pd.DataFrame:
    silver = df.copy()

    submit_min = _time_col_to_minutes(silver["Order Submitted"])
    deliver_min = _time_col_to_minutes(silver["Order Delivered"])

    # Delivery duration in minutes
    silver["delivery_min"] = deliver_min - submit_min

    # 15-minute submission bin (as Timestamp for readable labels downstream)
    silver["submit_15min_bin"] = _minutes_to_timestamp_bin(submit_min)

    # Minutes from event start (1:20 PM = 800 min from midnight)
    silver["minutes_from_event_start"] = submit_min - EVENT_START_MINUTES_FROM_MIDNIGHT

    # Game phase categorical
    silver["game_phase"] = pd.cut(
        silver["minutes_from_event_start"],
        bins=GAME_PHASE_BINS,
        labels=GAME_PHASE_LABELS,
        right=True,
    )

    # Item count bucket
    silver["item_bucket"] = pd.cut(
        silver["Item Count"],
        bins=ITEM_BUCKET_BINS,
        labels=ITEM_BUCKET_LABELS,
        right=True,
    )

    # Long-delay flag: orders in the top decile of system delivery time
    p90_threshold = silver["delivery_min"].quantile(LONG_DELAY_PERCENTILE)
    silver["long_delay_flag"] = silver["delivery_min"] >= p90_threshold

    # Service-level flags
    silver["within_10_flag"] = silver["delivery_min"] <= SLA_10
    silver["within_15_flag"] = silver["delivery_min"] <= SLA_15
    silver["within_20_flag"] = silver["delivery_min"] <= SLA_20

    return silver


def run() -> dict:
    ensure_project_directories()
    df = load_parquet(BRONZE_DIR, "delivery_bronze")
    silver = build_silver(df)
    write_table(silver, SILVER_DIR, "delivery_silver")

    p90 = float(silver["delivery_min"].quantile(0.90))
    summary = {
        "row_count": int(len(silver)),
        "delivery_min_mean": round(float(silver["delivery_min"].mean()), 2),
        "delivery_min_median": round(float(silver["delivery_min"].median()), 2),
        "delivery_min_p90": round(p90, 2),
        "delivery_min_max": round(float(silver["delivery_min"].max()), 2),
        "long_delay_threshold_min": round(p90, 2),
        "long_delay_order_count": int(silver["long_delay_flag"].sum()),
        "null_delivery_min": int(silver["delivery_min"].isnull().sum()),
        "game_phase_counts": silver["game_phase"].value_counts().to_dict(),
        "item_bucket_counts": silver["item_bucket"].value_counts().to_dict(),
    }
    write_json(summary, VALIDATION_DIR / "silver_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build silver layer with derived delivery columns.")
    parser.parse_args()
    summary = run()
    print(f"Silver rows: {summary['row_count']}")
    print(f"Delivery time - mean={summary['delivery_min_mean']} min, "
          f"median={summary['delivery_min_median']} min, "
          f"P90={summary['delivery_min_p90']} min")
    print(f"Long-delay threshold (P90): {summary['long_delay_threshold_min']} min "
          f"({summary['long_delay_order_count']} orders flagged)")


if __name__ == "__main__":
    main()
