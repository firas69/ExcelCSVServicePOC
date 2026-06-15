"""File loading and required-column validation."""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import pandas as pd


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim column names and collapse repeated spaces."""

    cleaned = df.copy()
    cleaned.columns = [" ".join(str(column).strip().split()) for column in cleaned.columns]
    return cleaned


def validate_required_columns(df: pd.DataFrame, required_columns: list[str]) -> None:
    """Raise a ValueError when required columns are missing."""

    missing = [column for column in required_columns if column not in df.columns]
    if missing:
        missing_text = ", ".join(missing)
        raise ValueError(f"Missing required columns: {missing_text}")


def load_table(file: str | Path | BinaryIO, required_columns: list[str], filename: str | None = None) -> pd.DataFrame:
    """Load a CSV or Excel table and validate its expected columns."""

    source_name = filename or getattr(file, "name", str(file))
    suffix = Path(source_name).suffix.lower()

    if suffix == ".csv":
        df = pd.read_csv(file)
    elif suffix in {".xlsx", ".xlsm", ".xltx", ".xltm"}:
        df = pd.read_excel(file)
    else:
        raise ValueError("Unsupported file type. Please upload a .xlsx or .csv file.")

    df = standardize_columns(df)
    validate_required_columns(df, required_columns)
    return df
