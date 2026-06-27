"""Configuration values for the supplier price comparison workflow."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import re
from pathlib import Path

from iso4217 import Currency


LOW_MARGIN_THRESHOLD = 0.20
LARGE_COST_INCREASE_THRESHOLD = 0.15
LONG_LEAD_TIME_THRESHOLD = 14

OUTPUT_FILENAME = "price_comparison_report.xlsx"

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_INPUT_DIR = PROJECT_ROOT / "examples" / "demo" / "exact"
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

    low_margin: Decimal = Decimal("0.20")
    large_cost_increase: Decimal = Decimal("0.15")
    long_lead_time: int = LONG_LEAD_TIME_THRESHOLD

    def __post_init__(self):
        for field in ("low_margin", "large_cost_increase"):
            value = Decimal(str(getattr(self, field)))
            if not value.is_finite() or value < 0 or (field == "low_margin" and value > 1):
                raise ValueError("Invalid margin or cost increase threshold.")
            object.__setattr__(self, field, value)
        if type(self.long_lead_time) is not int or self.long_lead_time < 0:
            raise ValueError("Lead time threshold must be a nonnegative integer.")


@dataclass(frozen=True)
class RunDeclaration:
    currency: str
    tax_basis: str
    price_unit: str

    def __post_init__(self):
        if self.currency not in Currency.__members__ or self.currency in {"XXX", "XTS"}:
            raise ValueError("Declare an ISO currency for the run.")
        if self.tax_basis != "exclusive":
            raise ValueError("P0 requires tax-exclusive pricing.")
        if not re.fullmatch(r"each|pack_of_[1-9][0-9]*", self.price_unit):
            raise ValueError("Declare each or pack_of_N as the quote unit.")


# Byte limits use decimal MB. The XLSX coordinate window includes one header row.
MAX_UPLOAD_BYTES = 10_000_000
MAX_ARCHIVE_ENTRIES = 128
MAX_EXPANDED_BYTES = 50_000_000
MAX_DATA_ROWS = 2_000
MAX_COLUMNS = 50
MAX_CELL_CHARS = 4_096

REQUIRED_FIELDS = {
    "internal": ("product_name", "old_cost", "selling_price"),
    "supplier": ("product_name", "new_cost"),
}
COMMON_OPTIONAL = (
    "sku", "manufacturer_ref", "manufacturer_ref_namespace", "brand", "model",
    "category", "capacity", "pack_quantity", "price_unit", "currency", "tax_basis",
)
OPTIONAL_FIELDS = {
    "internal": COMMON_OPTIONAL + ("stock_quantity",),
    "supplier": COMMON_OPTIONAL + ("available_quantity", "lead_time_days", "supplier_status"),
}


@dataclass(frozen=True)
class ImportProfile:
    decimal: str = "dot_decimal"
    delimiter: str = ","
    encoding: str = "utf-8-sig"

    def __post_init__(self) -> None:
        if self.decimal not in {"dot_decimal", "comma_decimal"}:
            raise ValueError("Choose dot_decimal or comma_decimal.")
        if self.delimiter not in {",", ";", "\t"}:
            raise ValueError("Choose a comma, semicolon or tab delimiter.")
        if self.encoding not in {"utf-8", "utf-8-sig", "cp1252"}:
            raise ValueError("Choose UTF-8, UTF-8 with BOM support, or Windows-1252.")
