"""Shared helpers for report generation and data preparation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable

from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet


def current_timestamp() -> str:
    """Return a readable timestamp for report metadata."""

    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_directory(path: Path) -> None:
    """Create a directory and its parents when needed."""

    path.mkdir(parents=True, exist_ok=True)


def split_warnings(value: object) -> list[str]:
    """Split a semicolon-separated warning field into clean unique parts."""

    if value is None:
        return []
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return []
    parts: list[str] = []
    for item in text.split(";"):
        cleaned = item.strip()
        if cleaned and cleaned not in parts:
            parts.append(cleaned)
    return parts


def combine_warnings(*values: object) -> str:
    """Combine warning fields while preserving order and removing duplicates."""

    warnings: list[str] = []
    for value in values:
        for warning in split_warnings(value):
            if warning not in warnings:
                warnings.append(warning)
    return "; ".join(warnings)


def add_warning(existing: object, warning: str) -> str:
    """Append a warning to a semicolon-separated warning field."""

    return combine_warnings(existing, warning)


def has_any_warning(value: object, keywords: Iterable[str]) -> bool:
    """Return True when a warning field contains any keyword."""

    lowered = str(value or "").lower()
    return any(keyword.lower() in lowered for keyword in keywords)


def adjust_column_widths(ws: Worksheet, min_width: int = 10, max_width: int = 42) -> None:
    """Resize worksheet columns based on the visible values."""

    for column_cells in ws.columns:
        letter = get_column_letter(column_cells[0].column)
        longest = max(len(str(cell.value)) if cell.value is not None else 0 for cell in column_cells)
        ws.column_dimensions[letter].width = min(max(longest + 2, min_width), max_width)
