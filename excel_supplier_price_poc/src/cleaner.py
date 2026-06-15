"""Data cleaning helpers for catalog and supplier inputs."""

from __future__ import annotations

import re

import pandas as pd

from .utils import add_warning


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
