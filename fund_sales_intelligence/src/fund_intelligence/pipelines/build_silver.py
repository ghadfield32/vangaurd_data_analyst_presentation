"""
Stage 3: Build silver layer.

Loads bronze transactions and decoder parquets. Applies decoder mappings,
derives channel/territory_num/market_share_pct/opportunity_gap, and writes
the silver transactions table and a broker master.

Requires decoder parquets to be present (written by extract stage).
"""

import sys

import pandas as pd

from fund_intelligence.config import paths
from fund_intelligence.contracts.sales_contract import (
    DECODER_CONTRACT,
    SILVER_CHANNEL_COLUMN,
    SILVER_HAS_CLIENT_COLUMN,
    SILVER_HAS_OPPORTUNITY_COLUMN,
    SILVER_MARKET_SHARE_COLUMN,
    SILVER_OPPORTUNITY_GAP_COLUMN,
    SILVER_TERRITORY_NUM_COLUMN,
    TERRITORY_IBD_PREFIX,
    TERRITORY_WIREHOUSE_PREFIX,
)
from fund_intelligence.io.files import load_parquet, write_json, write_parquet
from fund_intelligence.validation.kpi_checks import (
    check_market_share_bounds,
    check_opportunity_gap_nonnegative,
    check_row_count_match,
    check_sum_reconciliation,
)


def _require_decoder_parquet(key: str) -> pd.DataFrame:
    path = paths.RAW_EXTRACTED_DIR / f"decoder_{key}.parquet"
    if not path.exists():
        raise FileNotFoundError(
            f"Decoder parquet not found: {path}. "
            "Run fund-sales-extract-raw with Decoder-file.xlsx present first."
        )
    return load_parquet(path)


def _parse_channel(territory: pd.Series) -> pd.Series:
    return territory.str[0].map(
        {TERRITORY_IBD_PREFIX: "IBD", TERRITORY_WIREHOUSE_PREFIX: "Wirehouse"}
    )


def _parse_territory_num(territory: pd.Series) -> pd.Series:
    return pd.to_numeric(territory.str[1:], errors="coerce").astype("Int64")


def run() -> None:
    paths.ensure_project_directories()

    # --- Load bronze ---
    print("Loading bronze transactions...")
    bronze = load_parquet(paths.BRONZE_DIR / "transactions.parquet")
    print(f"  Bronze rows: {len(bronze):,}")

    # --- Load decoder parquets (must exist from extract stage) ---
    decoders: dict[str, pd.DataFrame] = {}
    for key, contract in DECODER_CONTRACT.items():
        print(f"Loading decoder: {key}...")
        decoders[key] = _require_decoder_parquet(key)
        print(f"  {key}: {len(decoders[key]):,} rows")

    # --- Join decoder mappings (left join; unmatched rows get NULL names) ---
    df = bronze.copy()
    tx_to_decoder = {
        "broker_decoder": ("broker", "broker_name"),
        "city_decoder": ("city", "city_name"),
        "ms_cat_decoder": ("category", "category_name"),
    }
    findings: list[dict] = []
    for tx_col, (dec_key, name_col) in tx_to_decoder.items():
        contract = DECODER_CONTRACT[dec_key]
        dec_df = decoders[dec_key][[contract.id_column, contract.name_column]].copy()
        dec_df = dec_df.rename(
            columns={contract.id_column: tx_col, contract.name_column: name_col}
        )
        before = len(df)
        df = df.merge(dec_df, on=tx_col, how="left")
        after = len(df)
        unmatched = int(df[name_col].isna().sum())
        if unmatched > 0:
            findings.append(
                {
                    "severity": "WARNING",
                    "check": "decoder_mismatch",
                    "column": tx_col,
                    "unmatched_rows": unmatched,
                    "detail": (
                        f"{unmatched} rows have no decoder match for {tx_col}; "
                        f"{name_col} will be NULL"
                    ),
                }
            )
        if before != after:
            raise ValueError(
                f"Merge on {tx_col} changed row count: {before} -> {after}. "
                "Decoder has duplicate IDs — fix the decoder before continuing."
            )

    # --- Derive fields ---
    df[SILVER_CHANNEL_COLUMN] = _parse_channel(df["territory"])
    df[SILVER_TERRITORY_NUM_COLUMN] = _parse_territory_num(df["territory"])

    has_opp = df["opportunity"] > 0
    df[SILVER_MARKET_SHARE_COLUMN] = pd.Series(dtype="float64")
    df.loc[has_opp, SILVER_MARKET_SHARE_COLUMN] = (
        df.loc[has_opp, "client"] / df.loc[has_opp, "opportunity"]
    )

    df[SILVER_OPPORTUNITY_GAP_COLUMN] = df["opportunity"] - df["client"]
    df[SILVER_HAS_CLIENT_COLUMN] = df["client"] > 0
    df[SILVER_HAS_OPPORTUNITY_COLUMN] = df["opportunity"] > 0

    # --- Validate ---
    findings.extend(check_row_count_match(len(bronze), len(df), "bronze", "silver"))
    findings.extend(
        check_sum_reconciliation(bronze, df, ["client", "opportunity"], "bronze", "silver")
    )
    findings.extend(check_market_share_bounds(df))
    findings.extend(check_opportunity_gap_nonnegative(df))

    # --- Build broker master (one row per broker with aggregate metrics) ---
    broker_master = (
        df.groupby(["broker_decoder", "broker_name"], dropna=False)
        .agg(
            total_client=("client", "sum"),
            total_opportunity=("opportunity", "sum"),
            row_count=("client", "count"),
        )
        .reset_index()
    )
    broker_master["opportunity_gap"] = (
        broker_master["total_opportunity"] - broker_master["total_client"]
    )
    broker_master["market_share_pct"] = broker_master.apply(
        lambda r: r["total_client"] / r["total_opportunity"]
        if r["total_opportunity"] > 0
        else None,
        axis=1,
    )

    # --- Write ---
    print("Writing silver parquets...")
    write_parquet(df, paths.SILVER_DIR / "transactions.parquet")
    write_parquet(broker_master, paths.SILVER_DIR / "broker_master.parquet")

    client_sum = float(df["client"].sum())
    opp_sum = float(df["opportunity"].sum())
    null_share = int(df[SILVER_MARKET_SHARE_COLUMN].isna().sum())
    error_count = sum(1 for f in findings if f["severity"] == "ERROR")
    warning_count = sum(1 for f in findings if f["severity"] == "WARNING")

    summary = {
        "stage": "silver",
        "row_count": len(df),
        "client_sum": client_sum,
        "opportunity_sum": opp_sum,
        "null_market_share_pct_count": null_share,
        "broker_count": len(broker_master),
        "error_count": error_count,
        "warning_count": warning_count,
        "findings": findings,
    }
    write_json(summary, paths.VALIDATION_DIR / "silver_summary.json")

    print(f"Silver complete: {len(df):,} rows, {error_count} errors, {warning_count} warnings")
    print(f"  client sum:      ${client_sum:,.2f}")
    print(f"  opportunity sum: ${opp_sum:,.2f}")
    print(f"  overall market share: {client_sum / opp_sum:.2%}")
    print(f"  NULL market_share_pct (zero-opp rows): {null_share:,}")
    print(f"  distinct brokers: {len(broker_master):,}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    run()


if __name__ == "__main__":
    main()
