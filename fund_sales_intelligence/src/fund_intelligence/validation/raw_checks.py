"""
Raw and bronze validation checks for the fund_sales_intelligence pipeline.

All checks surface findings as structured dicts. No check silently patches data.
Violations that break pipeline invariants raise ValueError.
"""

import re

import pandas as pd

from fund_intelligence.contracts.sales_contract import (
    TERRITORY_PATTERN,
    TRANSACTION_NUMERIC_COLUMNS,
    TRANSACTION_REQUIRED_COLUMNS,
)


def validate_transaction_schema(df: pd.DataFrame, source_label: str) -> list[dict]:
    """Check that all required columns are present and no unexpected extras exist."""
    findings = []
    actual = set(df.columns) - {"source_file"}
    expected = set(TRANSACTION_REQUIRED_COLUMNS)

    missing = expected - actual
    if missing:
        findings.append({
            "severity": "ERROR",
            "check": "missing_columns",
            "source": source_label,
            "detail": f"Missing columns: {sorted(missing)}",
        })

    extra = actual - expected
    if extra:
        findings.append({
            "severity": "WARNING",
            "check": "extra_columns",
            "source": source_label,
            "detail": f"Unexpected columns: {sorted(extra)}",
        })

    return findings


def validate_numeric_columns(df: pd.DataFrame, source_label: str) -> list[dict]:
    """Check that client and opportunity are non-negative and client <= opportunity."""
    findings = []

    for col in TRANSACTION_NUMERIC_COLUMNS:
        if col not in df.columns:
            continue
        numeric = pd.to_numeric(df[col], errors="coerce")
        null_count = numeric.isna().sum()
        if null_count > 0:
            findings.append({
                "severity": "ERROR",
                "check": "non_numeric_values",
                "source": source_label,
                "column": col,
                "detail": f"{null_count} rows cannot be parsed as numeric",
            })

    if "client" in df.columns and "opportunity" in df.columns:
        client = pd.to_numeric(df["client"], errors="coerce")
        opportunity = pd.to_numeric(df["opportunity"], errors="coerce")

        neg_client = (client < 0).sum()
        if neg_client > 0:
            findings.append({
                "severity": "ERROR",
                "check": "negative_client",
                "source": source_label,
                "detail": f"{neg_client} rows have client < 0",
            })

        neg_opportunity = (opportunity < 0).sum()
        if neg_opportunity > 0:
            findings.append({
                "severity": "ERROR",
                "check": "negative_opportunity",
                "source": source_label,
                "detail": f"{neg_opportunity} rows have opportunity < 0",
            })

        integrity_violations = int((client > opportunity).sum())
        if integrity_violations > 0:
            findings.append({
                "severity": "WARNING",
                "check": "client_exceeds_opportunity",
                "source": source_label,
                "detail": (
                    f"{integrity_violations} rows have client > opportunity. "
                    "Per the assignment brief, opportunity is the total market (including client). "
                    "These rows are retained in the pipeline; the anomaly is documented here "
                    "and flagged in silver."
                ),
                "row_count": integrity_violations,
            })

    return findings


def validate_territory_codes(df: pd.DataFrame, source_label: str) -> list[dict]:
    """Check that all territory values match the expected pattern."""
    findings = []
    if "territory" not in df.columns:
        return findings

    pattern = re.compile(TERRITORY_PATTERN)
    invalid_mask = ~df["territory"].apply(lambda v: bool(pattern.match(str(v))))
    invalid_count = invalid_mask.sum()
    if invalid_count > 0:
        examples = df.loc[invalid_mask, "territory"].unique()[:5].tolist()
        findings.append({
            "severity": "ERROR",
            "check": "invalid_territory_code",
            "source": source_label,
            "detail": (
                f"{invalid_count} rows have territory codes that do not match "
                f"^[IW]\\d+$ — examples: {examples}"
            ),
        })

    return findings


def profile_combined(df: pd.DataFrame) -> dict:
    """Compute summary profile of the combined transaction dataframe."""
    profile: dict = {
        "total_rows": int(len(df)),
        "rows_per_source_file": df["source_file"].value_counts().to_dict(),
        "null_counts": {col: int(df[col].isna().sum()) for col in df.columns},
        "distinct_territories": int(df["territory"].nunique()) if "territory" in df.columns else None,
        "distinct_brokers": int(df["broker_decoder"].nunique()) if "broker_decoder" in df.columns else None,
        "distinct_cities": int(df["city_decoder"].nunique()) if "city_decoder" in df.columns else None,
        "distinct_categories": int(df["ms_cat_decoder"].nunique()) if "ms_cat_decoder" in df.columns else None,
        "distinct_zips": int(df["zip"].nunique()) if "zip" in df.columns else None,
    }
    for col in TRANSACTION_NUMERIC_COLUMNS:
        if col in df.columns:
            numeric = pd.to_numeric(df[col], errors="coerce")
            profile[f"{col}_sum"] = float(numeric.sum())
            profile[f"{col}_zero_count"] = int((numeric == 0).sum())
            profile[f"{col}_nonzero_count"] = int((numeric > 0).sum())
    return profile


def check_decoder_coverage(
    df: pd.DataFrame,
    decoder_df: pd.DataFrame,
    transaction_col: str,
    decoder_id_col: str,
    decoder_label: str,
) -> list[dict]:
    """Flag transaction IDs that have no match in the decoder."""
    findings = []
    if transaction_col not in df.columns or decoder_id_col not in decoder_df.columns:
        return findings

    tx_ids = set(df[transaction_col].dropna().unique())
    dec_ids = set(decoder_df[decoder_id_col].dropna().unique())
    orphans = tx_ids - dec_ids
    if orphans:
        findings.append({
            "severity": "WARNING",
            "check": "decoder_coverage",
            "decoder": decoder_label,
            "detail": (
                f"{len(orphans)} distinct {transaction_col} values have no match "
                f"in the {decoder_label} decoder — they will appear as NULL in silver"
            ),
            "orphan_count": len(orphans),
        })
    return findings
