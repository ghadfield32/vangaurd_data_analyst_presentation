import json
import shutil
from pathlib import Path
from typing import Any

import pandas as pd


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    normalized = df.copy()
    normalized.columns = [str(column).strip() for column in normalized.columns]
    return normalized


def read_excel_workbook(workbook_path: Path) -> dict[str, pd.DataFrame]:
    excel_file = pd.ExcelFile(workbook_path)
    return {
        sheet_name: normalize_columns(excel_file.parse(sheet_name))
        for sheet_name in excel_file.sheet_names
    }


def write_sheet_exports(tables: dict[str, pd.DataFrame], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for sheet_name, table in tables.items():
        table.to_csv(output_dir / f"{sheet_name}.csv", index=False)
        table.to_parquet(output_dir / f"{sheet_name}.parquet", index=False)


def load_parquet_tables(directory: Path, sheet_names: tuple[str, ...]) -> dict[str, pd.DataFrame]:
    return {
        sheet_name: pd.read_parquet(directory / f"{sheet_name}.parquet")
        for sheet_name in sheet_names
    }


def copy_artifact(source_path: Path, destination_path: Path) -> None:
    if source_path.resolve() == destination_path.resolve():
        return
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, destination_path)


def write_json(payload: dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as output_file:
        json.dump(payload, output_file, indent=2, default=_json_default)


def _json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if hasattr(value, "item"):
        return value.item()
    return str(value)
