"""File loading and required-column validation."""

from __future__ import annotations

import csv
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from . import config
from .cleaner import normalize_header
from .config import ImportProfile
from .models import InputError, RawCell, RawRow, RawTable
from .xlsx_reader import read_sheet


def _csv_rows(data: bytes, profile: ImportProfile):
    with TextIOWrapper(BytesIO(data), encoding=profile.encoding, newline="") as stream:
        # A valid quoted cell can double every quote on disk. Bound a whole
        # logical record even if the dialect permits embedded physical newlines.
        record_limit = config.MAX_COLUMNS * (2 * config.MAX_CELL_CHARS + 3) + 2
        remaining = record_limit

        def lines():
            nonlocal remaining
            while line := stream.readline(remaining + 1):
                remaining -= len(line)
                if remaining < 0:
                    raise InputError("record_limit", "CSV record exceeds the supported width or cell size.")
                yield line

        try:
            for index, fields in enumerate(csv.reader(lines(), delimiter=profile.delimiter, strict=True)):
                remaining = record_limit
                if index > config.MAX_DATA_ROWS or len(fields) > config.MAX_COLUMNS:
                    raise InputError("shape_limit", "CSV exceeds the data row or column limit.")
                if any(len(field) > config.MAX_CELL_CHARS for field in fields):
                    raise InputError("cell_limit", "CSV cell exceeds the character limit.")
                yield RawRow(index, tuple(RawCell(field, "csv") for field in fields))
        except (UnicodeError, csv.Error) as exc:
            raise InputError("invalid_csv", "Check CSV encoding, delimiter, quoting and field length.") from exc


def load_raw(upload: str | Path | BinaryIO, filename: str | None = None, sheet: str | None = None,
             *, profile: ImportProfile = ImportProfile()) -> RawTable:
    """Read a path or rewound binary upload once. Preserve literal values and physical provenance."""
    name = Path(filename or getattr(upload, "name", str(upload))).name
    suffix = Path(name).suffix.lower()
    if suffix not in {".csv", ".xlsx"}:
        raise InputError("unsupported_type", "Choose a .csv or .xlsx file.")
    try:
        if isinstance(upload, (str, Path)):
            with Path(upload).open("rb") as stream:
                data = stream.read(config.MAX_UPLOAD_BYTES + 1)
        else:
            upload.seek(0)
            data = upload.read(config.MAX_UPLOAD_BYTES + 1)
    except (OSError, ValueError) as exc:
        raise InputError("read_failed", "Could not read the selected input.") from exc
    if not isinstance(data, bytes):
        raise InputError("binary_required", "Supply file bytes through a binary stream.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise InputError("upload_limit", "File exceeds the upload size limit.")

    sheet_names = ()
    if suffix == ".csv":
        if sheet is not None:
            raise InputError("sheet", "Sheet selection applies to XLSX files.")
        records = iter(_csv_rows(data, profile))
    else:
        sheet, sheet_names, worksheet_rows = read_sheet(data, sheet)
        records = (row for row in worksheet_rows if row.cells)
    header = next(records, None)
    if header is None or not header.cells or any(
        not isinstance(cell.value, str) or cell.kind == "e" or not normalize_header(cell.value)
        for cell in header.cells
    ):
        raise InputError("invalid_header", "Supply a nonblank text header for each column.")
    headers = tuple(cell.value for cell in header.cells)
    if len(set(map(normalize_header, headers))) != len(headers):
        raise InputError("duplicate_header", "Rename headers that are identical after normalization.")
    rows = []
    for row in records:
        if not row.cells:
            continue
        missing = len(headers) - len(row.cells)
        if missing < 0 or (suffix == ".csv" and missing):
            raise InputError("row_width", f"Record {row.position} has a different width from its header.")
        cells = row.cells + (RawCell(None, "blank"),) * missing
        rows.append(RawRow(row.position, cells))
    return RawTable(name, sha256(data).hexdigest(), sheet, sheet_names, profile, headers, tuple(rows))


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

    raw = load_raw(file, filename)
    for index, header in enumerate(raw.headers):
        name = " ".join(header.strip().split())
        if name in {"SKU", "Supplier SKU"}:
            for row in raw.rows:
                cell = row.cells[index]
                if cell.value is not None and cell.kind not in {"csv", "s", "inlineStr", "str"}:
                    raise InputError("identifier_type", f"Store the SKU in worksheet row {row.position} as text.")
    df = standardize_columns(pd.DataFrame(
        ([cell.value for cell in row.cells] for row in raw.rows), columns=raw.headers,
    ))
    validate_required_columns(df, required_columns)
    return df
