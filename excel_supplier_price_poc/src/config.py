"""Configuration values for the supplier price comparison workflow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


LOW_MARGIN_THRESHOLD = 0.20
LARGE_COST_INCREASE_THRESHOLD = 0.15
LONG_LEAD_TIME_THRESHOLD = 14

OUTPUT_FILENAME = "price_comparison_report.xlsx"

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_INPUT_DIR = PROJECT_ROOT / "data" / "sample_inputs"
SAMPLE_OUTPUT_DIR = PROJECT_ROOT / "data" / "sample_outputs"

CURRENT_REQUIRED_COLUMNS = [
    "SKU",
    "Product Name",
    "Category",
    "Current Cost",
    "Selling Price",
    "Stock Quantity",
    "Supplier",
]

SUPPLIER_REQUIRED_COLUMNS = [
    "Supplier SKU",
    "Product Name",
    "New Cost",
    "Available Quantity",
    "Lead Time Days",
    "Supplier Status",
]


@dataclass(frozen=True)
class Thresholds:
    """Business thresholds used when flagging rows for review."""

    low_margin: float = LOW_MARGIN_THRESHOLD
    large_cost_increase: float = LARGE_COST_INCREASE_THRESHOLD
    long_lead_time: int = LONG_LEAD_TIME_THRESHOLD
