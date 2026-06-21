import pandas as pd

from src.cleaner import clean_current_catalog, normalize_sku


def test_normalize_sku_trims_spaces_and_uppercases():
    assert normalize_sku(" sku-1001 ") == "SKU-1001"
    assert normalize_sku("sku-1001") == "SKU-1001"
    assert normalize_sku(None) == ""


def test_clean_current_catalog_converts_numeric_and_warns():
    df = pd.DataFrame(
        [
            {
                "SKU": "SKU-1",
                "Product Name": "Item",
                "Category": "Office",
                "Current Cost": "bad",
                "Selling Price": "19.99",
                "Stock Quantity": "5",
                "Supplier": "Supplier A",
            }
        ]
    )

    cleaned = clean_current_catalog(df)

    assert pd.isna(cleaned.loc[0, "Current Cost"])
    assert "Invalid old cost" in cleaned.loc[0, "Validation Warnings"]
