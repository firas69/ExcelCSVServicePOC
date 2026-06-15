import pandas as pd

from src.cleaner import clean_current_catalog, clean_supplier_update
from src.matcher import match_products


def _current():
    return clean_current_catalog(
        pd.DataFrame(
            [
                ["SKU-1", "Item 1", "Office", 10, 20, 5, "Supplier A"],
                ["SKU-2", "Item 2", "Office", 8, 18, 4, "Supplier A"],
                ["SKU-2", "Item 2 Duplicate", "Office", 8, 18, 4, "Supplier A"],
            ],
            columns=["SKU", "Product Name", "Category", "Current Cost", "Selling Price", "Stock Quantity", "Supplier"],
        )
    )


def _supplier():
    return clean_supplier_update(
        pd.DataFrame(
            [
                ["sku-1", "Item 1", 11, 10, 5, "Active"],
                ["SKU-3", "New Item", 7, 20, 4, "Active"],
            ],
            columns=["Supplier SKU", "Product Name", "New Cost", "Available Quantity", "Lead Time Days", "Supplier Status"],
        )
    )


def test_matching_detects_matched_missing_new_and_duplicates():
    result = match_products(_current(), _supplier())

    assert len(result.matched) == 1
    assert result.matched.loc[0, "Normalized SKU"] == "SKU-1"
    assert set(result.missing_from_supplier["Normalized SKU"]) == {"SKU-2"}
    assert set(result.new_supplier_products["Normalized SKU"]) == {"SKU-3"}
    assert "Duplicate SKU found" in "; ".join(result.invalid_rows["Validation Warnings"].dropna())
