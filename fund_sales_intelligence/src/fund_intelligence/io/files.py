import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def read_transaction_file(path: Path, source_file_name: str) -> pd.DataFrame:
    """Read one semicolon-delimited transaction file and tag with source name."""
    df = pd.read_csv(path, sep=";", dtype=str, keep_default_na=False)
    df.columns = [c.strip().strip('"') for c in df.columns]
    df["source_file"] = source_file_name
    return df


def combine_transaction_files(paths: list[Path]) -> pd.DataFrame:
    """Read and vertically concatenate all transaction files."""
    frames = [read_transaction_file(p, p.name) for p in paths]
    combined = pd.concat(frames, ignore_index=True)
    return combined


def read_decoder_sheet(path: Path, sheet_name: str) -> pd.DataFrame:
    """Read one sheet from the decoder Excel file."""
    df = pd.read_excel(path, sheet_name=sheet_name, dtype=str)
    df.columns = [c.strip() for c in df.columns]
    return df


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, path)


def load_parquet(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path)


def write_json(obj: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    def _default(o):
        if isinstance(o, Path):
            return str(o)
        raise TypeError(f"Cannot serialize {type(o)}")

    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, default=_default)
