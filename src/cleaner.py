"""Data cleaning helpers for catalog and supplier inputs."""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal

import pandas as pd

from .utils import add_warning
from .models import MappingError, RawCell, RowIssue


def normalize_header(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    text = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(re.findall(r"[^\W_]+", text))


MONEY_FIELDS = {"old_cost", "new_cost", "selling_price"}
INTEGER_FIELDS = {"stock_quantity", "available_quantity", "lead_time_days", "pack_quantity"}
IDENTIFIER_FIELDS = {"sku", "manufacturer_ref", "manufacturer_ref_namespace", "model"}


def canonical_value(field: str, cell: RawCell, profile: str, required: bool) -> tuple[str | Decimal | int | None, RowIssue | None]:
    """Return (typed value, optional issue) for one explicitly mapped source cell."""
    value = cell.value
    text = "" if value is None else str(value).strip()
    if not text:
        return None, RowIssue(field, "missing_required") if required else None
    if field in IDENTIFIER_FIELDS and cell.kind not in {"s", "inlineStr", "str", "csv"}:
        raise MappingError("identifier_type", f"Map {field} to a text column or leave it unmapped.")
    if cell.kind == "e":
        return None, RowIssue(field, "excel_error")
    if field not in MONEY_FIELDS | INTEGER_FIELDS:
        if field == "product_name" and not isinstance(value, str):
            return None, RowIssue(field, "expected_text")
        return (str(value) if field in IDENTIFIER_FIELDS else text), None

    if cell.kind == "n" and isinstance(value, Decimal):
        amount = value
    else:
        pattern = r"[+-]?[0-9]+(?:\.[0-9]+)?" if profile == "dot_decimal" else r"[+-]?[0-9]+(?:,[0-9]+)?"
        if not re.fullmatch(pattern, text):
            return None, RowIssue(field, "invalid_number")
        amount = Decimal(text.replace(",", "."))
    if not amount.is_finite() or amount < 0 or (field in {"selling_price", "pack_quantity"} and amount == 0):
        return None, RowIssue(field, "out_of_range")
    if field in INTEGER_FIELDS:
        if amount != amount.to_integral_value():
            return None, RowIssue(field, "invalid_quantity")
        return int(amount), None
    return amount, None


def normalize_sku(value: object) -> str:
    """Normalize SKU values for exact matching."""

    if value is None or pd.isna(value):
        return ""
    text = str(value).strip().upper()
    return re.sub(r"\s+", "", text)


def clean_string(value: object) -> str:
    """Return a clean string value, preserving blanks as empty strings."""

    if value is None or pd.isna(value):
        return ""
    return " ".join(str(value).strip().split())


def _clean_numeric_column(df: pd.DataFrame, column: str, invalid_warning: str) -> None:
    original = df[column]
    normalized = original.map(lambda value: "" if value is None or pd.isna(value) else str(value).strip())
    converted = pd.to_numeric(normalized.replace("", pd.NA), errors="coerce")

    invalid_mask = normalized.ne("") & converted.isna()
    df[column] = converted
    df.loc[invalid_mask, "Validation Warnings"] = df.loc[invalid_mask, "Validation Warnings"].map(
        lambda existing: add_warning(existing, invalid_warning)
    )


def clean_current_catalog(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the current catalog while collecting row-level warnings."""

    cleaned = df.copy()
    cleaned["Validation Warnings"] = ""

    for column in ["SKU", "Product Name", "Category", "Supplier"]:
        cleaned[column] = cleaned[column].map(clean_string)

    cleaned["Normalized SKU"] = cleaned["SKU"].map(normalize_sku)
    missing_sku = cleaned["Normalized SKU"].eq("")
    cleaned.loc[missing_sku, "Validation Warnings"] = cleaned.loc[missing_sku, "Validation Warnings"].map(
        lambda existing: add_warning(existing, "Missing SKU")
    )

    _clean_numeric_column(cleaned, "Current Cost", "Invalid old cost")
    _clean_numeric_column(cleaned, "Selling Price", "Invalid selling price")
    _clean_numeric_column(cleaned, "Stock Quantity", "Invalid stock quantity")

    missing_supplier = cleaned["Supplier"].eq("")
    cleaned.loc[missing_supplier, "Validation Warnings"] = cleaned.loc[missing_supplier, "Validation Warnings"].map(
        lambda existing: add_warning(existing, "Missing supplier")
    )
    return cleaned


def clean_supplier_update(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the supplier update while collecting row-level warnings."""

    cleaned = df.copy()
    cleaned["Validation Warnings"] = ""

    for column in ["Supplier SKU", "Product Name", "Supplier Status"]:
        cleaned[column] = cleaned[column].map(clean_string)

    cleaned["Normalized SKU"] = cleaned["Supplier SKU"].map(normalize_sku)
    missing_sku = cleaned["Normalized SKU"].eq("")
    cleaned.loc[missing_sku, "Validation Warnings"] = cleaned.loc[missing_sku, "Validation Warnings"].map(
        lambda existing: add_warning(existing, "Missing SKU")
    )

    _clean_numeric_column(cleaned, "New Cost", "Invalid new cost")
    _clean_numeric_column(cleaned, "Available Quantity", "Invalid available quantity")
    _clean_numeric_column(cleaned, "Lead Time Days", "Invalid lead time")

    missing_status = cleaned["Supplier Status"].eq("")
    cleaned.loc[missing_status, "Validation Warnings"] = cleaned.loc[missing_status, "Validation Warnings"].map(
        lambda existing: add_warning(existing, "Missing supplier status")
    )
    return cleaned
