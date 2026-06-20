"""Generate realistic sample inputs and a demo output report."""

from __future__ import annotations

import pandas as pd
from pathlib import Path

from .config import (CURRENT_REQUIRED_COLUMNS, OUTPUT_FILENAME, PROJECT_ROOT, SUPPLIER_REQUIRED_COLUMNS,
                     RunDeclaration, Thresholds)
from .column_mapper import apply_mapping
from .loader import load_raw
from .reconciliation import freeze_approved, reconcile_exact
from .report_generator import generate_price_comparison_report
from .utils import ensure_directory


def create_current_catalog() -> pd.DataFrame:
    """Create a realistic current product catalog with controlled imperfections."""

    rows = [
        ("SKU-1001", "Wireless Mouse", "Electronics", 12.50, 24.99, 120, "Supplier A"),
        ("SKU-1002", "USB-C Hub", "Electronics", 18.00, 39.99, 80, "Supplier A"),
        ("SKU-1003", "Office Chair", "Furniture", 74.00, 129.99, 25, "Supplier B"),
        ("SKU-1004", "Standing Desk Mat", "Office Supplies", 22.75, 49.99, 45, "Supplier C"),
        (" SKU-1005 ", "Noise Cancelling Headset", "Electronics", 42.00, 89.99, 32, "Supplier A"),
        ("sku-1006", "Laptop Stand", "Accessories", 16.25, 34.99, 70, "Supplier D"),
        ("SKU-1007", "Desk Lamp", "Home Goods", 11.00, 20.00, 54, "Supplier C"),
        ("SKU-1008", "Mesh File Organizer", "Office Supplies", 6.20, 14.99, 0, "Supplier E"),
        ("SKU-1009", "Bluetooth Keyboard", "Electronics", 21.80, 49.99, 65, "Supplier A"),
        ("SKU-1010", "Ergonomic Footrest", "Furniture", 19.50, 44.99, 38, "Supplier B"),
        ("SKU-1011", "Cable Management Kit", "Accessories", 4.75, 12.99, 150, "Supplier D"),
        ("SKU-1012", "Monitor Arm", "Furniture", 39.00, 79.99, 28, "Supplier B"),
        ("SKU-1013", "Storage Bin Set", "Storage", 13.40, 29.99, 83, "Supplier E"),
        ("SKU-1014", "Wi-Fi Range Extender", "Networking", 26.50, 59.99, 40, "Supplier F"),
        ("SKU-1015", "Label Maker", "Office Supplies", 31.00, 69.99, 21, "Supplier E"),
        ("SKU-1016", "Webcam 1080p", "Electronics", 24.25, 54.99, 55, "Supplier A"),
        ("SKU-1017", "Under Desk Drawer", "Furniture", 17.80, 39.99, 19, "Supplier B"),
        ("SKU-1018", "Reusable Cable Ties", "Accessories", 2.10, 7.99, 300, "Supplier D"),
        ("SKU-1019", "Thermal Shipping Labels", "Office Supplies", 8.75, 19.99, 110, "Supplier E"),
        ("SKU-1020", "Desktop Calculator", "Office Supplies", 5.60, 12.99, 75, "Supplier E"),
        ("SKU-1020", "Desktop Calculator - Duplicate", "Office Supplies", 5.60, 12.99, 75, "Supplier E"),
        ("SKU-1021", "Surge Protector", "Electronics", 14.25, 32.99, 90, "Supplier A"),
        ("SKU-1022", "Folding Storage Cube", "Storage", 9.50, 21.99, 60, "Supplier E"),
        ("SKU-1023", "Conference Speakerphone", "Electronics", 58.00, 119.99, 16, "Supplier A"),
        ("SKU-1024", "Whiteboard Markers Pack", "Office Supplies", 3.90, 9.99, 200, "Supplier E"),
        ("SKU-1025", "Keyboard Wrist Rest", "Accessories", 6.80, 15.99, 84, "Supplier D"),
        ("SKU-1026", "Mobile Pedestal Cabinet", "Furniture", 68.00, 139.99, 12, "Supplier B"),
        ("SKU-1027", "Smart Plug Twin Pack", "Home Goods", 15.90, 34.99, 42, "Supplier C"),
        ("SKU-1028", "Ethernet Cable 10ft", "Networking", 3.20, 8.99, 260, "Supplier F"),
        ("SKU-1029", "Document Scanner", "Electronics", 110.00, 219.99, 9, "Supplier A"),
        ("SKU-1030", "Desk Drawer Organizer", "Office Supplies", 7.40, 16.99, 95, "Supplier E"),
        ("SKU-1031", "Air Purifier Filter", "Home Goods", 18.60, 39.99, 34, "Supplier C"),
        ("SKU-1032", "Network Switch 8-Port", "Networking", 28.00, 64.99, 37, "Supplier F"),
        ("SKU-1033", "Premium Notebook Pack", "Office Supplies", 4.50, 10.99, 180, "Supplier E"),
        ("SKU-1034", "LED Monitor 24 Inch", "Electronics", 86.00, 169.99, 22, "Supplier A"),
        ("SKU-1035", "Bookend Pair", "Home Goods", 5.30, 12.99, 100, ""),
        ("SKU-1036", "Archive Box Pack", "Storage", 10.75, 24.99, 48, "Supplier E"),
        ("SKU-1037", "USB Flash Drive 64GB", "Electronics", 5.90, 13.99, 140, "Supplier A"),
        ("SKU-1038", "Anti-Fatigue Mat", "Home Goods", 24.00, 52.99, 18, "Supplier C"),
        ("SKU-1039", "Wireless Presenter", "Accessories", "TBD", 29.99, 31, "Supplier D"),
        ("SKU-1040", "Replacement Chair Wheels", "Furniture", 9.80, 22.99, 56, "Supplier B"),
        ("SKU-1041", "HDMI Cable 6ft", "Electronics", 2.85, 0, 210, "Supplier A"),
        ("", "Uncoded Sample Item", "Office Supplies", 4.00, 9.99, 8, "Supplier E"),
    ]
    return pd.DataFrame(
        rows,
        columns=["SKU", "Product Name", "Category", "Current Cost", "Selling Price", "Stock Quantity", "Supplier"],
    )


def create_supplier_update() -> pd.DataFrame:
    """Create a supplier update containing matches, new products, and warning cases."""

    rows = [
        ("SKU-1001", "Wireless Mouse", 13.25, 100, 7, "Active"),
        ("SKU-1002", "USB-C Hub", 16.50, 75, 5, "Active"),
        ("SKU-1003", "Office Chair", 82.00, 20, 18, "Active"),
        ("SKU-1004", "Standing Desk Mat", 24.00, 42, 10, "Active"),
        ("sku-1005", "Noise Cancelling Headset", 49.50, 28, 21, "Active"),
        ("SKU-1006", "Laptop Stand", 15.00, 88, 6, "Active"),
        ("SKU-1007", "Desk Lamp", 18.75, 45, 9, "Active"),
        ("SKU-1009", "Bluetooth Keyboard", 20.80, 60, 6, "Active"),
        ("SKU-1010", "Ergonomic Footrest", 22.90, 34, 8, "Active"),
        ("SKU-1011", "Cable Management Kit", 4.25, 160, 4, "Active"),
        ("SKU-1012", "Monitor Arm", 46.50, 25, 15, "Active"),
        ("SKU-1013", "Storage Bin Set", 12.90, 77, 7, "Active"),
        ("SKU-1014", "Wi-Fi Range Extender", 30.75, 34, 12, "Active"),
        ("SKU-1015", "Label Maker", 29.00, 18, 5, "Active"),
        ("SKU-1016", "Webcam 1080p", 31.25, 40, 16, "Active"),
        ("SKU-1018", "Reusable Cable Ties", 2.00, 310, 3, "Active"),
        ("SKU-1019", "Thermal Shipping Labels", 11.50, 80, 20, "Active"),
        ("SKU-1020", "Desktop Calculator", 5.90, 70, 8, "Active"),
        ("SKU-1020", "Desktop Calculator Duplicate Supplier", 6.10, 70, 8, "Active"),
        ("SKU-1021", "Surge Protector", 13.75, 95, 6, "Active"),
        ("SKU-1022", "Folding Storage Cube", 10.75, 55, 9, "Active"),
        ("SKU-1023", "Conference Speakerphone", 62.00, 14, 13, ""),
        ("SKU-1024", "Whiteboard Markers Pack", 3.70, 210, 4, "Active"),
        ("SKU-1026", "Mobile Pedestal Cabinet", 77.00, 9, 17, "Active"),
        ("SKU-1027", "Smart Plug Twin Pack", 18.25, 36, 22, "Active"),
        ("SKU-1028", "Ethernet Cable 10ft", 3.05, 280, 5, "Active"),
        ("SKU-1029", "Document Scanner", 130.00, 6, 19, "Backordered"),
        ("SKU-1030", "Desk Drawer Organizer", 7.10, 100, 4, "Active"),
        ("SKU-1031", "Air Purifier Filter", 19.25, 30, 11, "Active"),
        ("SKU-1032", "Network Switch 8-Port", 25.75, 39, 8, "Active"),
        ("SKU-1033", "Premium Notebook Pack", 4.75, 165, 6, "Active"),
        ("SKU-1034", "LED Monitor 24 Inch", 98.50, 15, 18, "Active"),
        ("SKU-1035", "Bookend Pair", 5.10, 92, 7, "Active"),
        ("SKU-1037", "USB Flash Drive 64GB", 6.80, 115, 6, "Active"),
        ("SKU-1038", "Anti-Fatigue Mat", 27.50, 14, 30, "Active"),
        ("SKU-1039", "Wireless Presenter", 13.25, 26, 6, "Active"),
        ("SKU-1040", "Replacement Chair Wheels", "pending", 50, 8, "Active"),
        ("SKU-1041", "HDMI Cable 6ft", 2.95, 200, 5, "Active"),
        ("SKU-1042", "Portable Monitor 15 Inch", 92.00, 12, 14, "Active"),
        ("SKU-1043", "Desktop Privacy Screen", 18.50, 33, 9, "Active"),
        ("SKU-1044", "Wi-Fi 6 Router", 74.00, 10, 24, "Backordered"),
        ("SKU-1045", "Standing Desk Cable Tray", 14.25, 44, 11, "Active"),
        ("", "Supplier Row Missing SKU", 9.99, 18, 6, "Active"),
    ]
    return pd.DataFrame(
        rows,
        columns=["Supplier SKU", "Product Name", "New Cost", "Available Quantity", "Lead Time Days", "Supplier Status"],
    )


def sample_snapshot(catalog_path, supplier_path):
    """Apply the known synthetic file schemas and declared commercial basis."""
    catalog_raw, supplier_raw = load_raw(catalog_path), load_raw(supplier_path)
    if set(catalog_raw.headers) != set(CURRENT_REQUIRED_COLUMNS) or set(supplier_raw.headers) != set(SUPPLIER_REQUIRED_COLUMNS):
        raise ValueError("The sample declaration applies only to the fixed synthetic schemas.")
    internal = apply_mapping(catalog_raw, {
        "SKU": "sku", "Product Name": "product_name", "Current Cost": "old_cost",
        "Selling Price": "selling_price", "Category": "category", "Stock Quantity": "stock_quantity",
    }, "internal")
    supplier = apply_mapping(supplier_raw, {
        "Supplier SKU": "sku", "Product Name": "product_name", "New Cost": "new_cost",
        "Lead Time Days": "lead_time_days", "Supplier Status": "supplier_status",
        "Available Quantity": "available_quantity",
    }, "supplier")
    ledger = reconcile_exact(internal, supplier, sku_namespace="synthetic_sample")
    return freeze_approved(ledger, RunDeclaration("USD", "exclusive", "each"), Thresholds())


def generate_sample_files(directory: Path = PROJECT_ROOT / "data" / "generated_demo") -> Path:
    """Generate synthetic inputs and the current report away from historical fixtures."""
    directory = Path(directory)
    ensure_directory(directory)

    current_catalog = create_current_catalog()
    supplier_update = create_supplier_update()

    current_catalog.to_excel(directory / "current_catalog.xlsx", index=False)
    supplier_update.to_excel(directory / "supplier_price_update.xlsx", index=False)
    catalog_path = directory / "current_catalog.csv"
    supplier_path = directory / "supplier_price_update.csv"
    current_catalog.to_csv(catalog_path, index=False)
    supplier_update.to_csv(supplier_path, index=False)
    output = directory / OUTPUT_FILENAME
    generate_price_comparison_report(sample_snapshot(catalog_path, supplier_path), output)
    return output


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate synthetic files and a snapshot-verified workbook")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "data" / "generated_demo")
    print(generate_sample_files(parser.parse_args().output_dir))
