"""SKU matching between current catalog and supplier update rows."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .utils import add_warning, combine_warnings


@dataclass
class MatchResult:
    """Container for the main row groups produced by matching."""

    matched: pd.DataFrame
    missing_from_supplier: pd.DataFrame
    new_supplier_products: pd.DataFrame
    invalid_rows: pd.DataFrame


def _mark_duplicates(df: pd.DataFrame, sku_column: str = "Normalized SKU") -> pd.DataFrame:
    marked = df.copy()
    valid_sku = marked[sku_column].ne("")
    duplicate_mask = valid_sku & marked.duplicated(subset=[sku_column], keep=False)
    marked["Duplicate SKU"] = duplicate_mask
    marked.loc[duplicate_mask, "Validation Warnings"] = marked.loc[duplicate_mask, "Validation Warnings"].map(
        lambda existing: add_warning(existing, "Duplicate SKU found")
    )
    return marked


def match_products(current_catalog: pd.DataFrame, supplier_update: pd.DataFrame) -> MatchResult:
    """Match products by normalized SKU and identify unmatched row groups."""

    current = _mark_duplicates(current_catalog)
    supplier = _mark_duplicates(supplier_update)

    current_valid = current[current["Normalized SKU"].ne("")].copy()
    supplier_valid = supplier[supplier["Normalized SKU"].ne("")].copy()

    current_first = current_valid.drop_duplicates(subset=["Normalized SKU"], keep="first")
    supplier_first = supplier_valid.drop_duplicates(subset=["Normalized SKU"], keep="first")

    current_skus = set(current_valid["Normalized SKU"])
    supplier_skus = set(supplier_valid["Normalized SKU"])

    matched = current_first.merge(
        supplier_first,
        on="Normalized SKU",
        how="inner",
        suffixes=("_current", "_supplier"),
    )
    if not matched.empty:
        matched["Validation Warnings"] = matched.apply(
            lambda row: combine_warnings(
                row.get("Validation Warnings_current", ""),
                row.get("Validation Warnings_supplier", ""),
            ),
            axis=1,
        )

    missing = current_valid[~current_valid["Normalized SKU"].isin(supplier_skus)].copy()
    missing["Warning"] = missing["Validation Warnings"].map(
        lambda existing: add_warning(existing, "Product not found in supplier update")
    )

    new_products = supplier_valid[~supplier_valid["Normalized SKU"].isin(current_skus)].copy()
    new_products["Warnings"] = new_products["Validation Warnings"].map(
        lambda existing: add_warning(existing, "New product found in supplier file")
    )

    invalid_current = current[current["Normalized SKU"].eq("") | current["Duplicate SKU"]].copy()
    invalid_current["Source"] = "Current Catalog"
    invalid_current["SKU"] = invalid_current["SKU"]
    invalid_supplier = supplier[supplier["Normalized SKU"].eq("") | supplier["Duplicate SKU"]].copy()
    invalid_supplier["Source"] = "Supplier Update"
    invalid_supplier["SKU"] = invalid_supplier["Supplier SKU"]
    invalid_rows = pd.concat([invalid_current, invalid_supplier], ignore_index=True, sort=False)

    return MatchResult(
        matched=matched.reset_index(drop=True),
        missing_from_supplier=missing.reset_index(drop=True),
        new_supplier_products=new_products.reset_index(drop=True),
        invalid_rows=invalid_rows.reset_index(drop=True),
    )
