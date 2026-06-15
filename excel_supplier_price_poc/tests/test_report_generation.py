from pathlib import Path

from openpyxl import load_workbook

from src.config import Thresholds
from src.report_generator import generate_price_comparison_report
from src.sample_data_generator import create_current_catalog, create_supplier_update


def test_report_generation_creates_expected_sheets(tmp_path: Path):
    output_path = tmp_path / "report.xlsx"

    result = generate_price_comparison_report(
        create_current_catalog(),
        create_supplier_update(),
        output_path,
        Thresholds(),
    )

    workbook = load_workbook(output_path)
    assert workbook.sheetnames == [
        "Summary",
        "Matched Products",
        "Missing From Supplier",
        "New Supplier Products",
        "Review Required",
    ]
    assert result.summary["Matched products"] > 0
    assert result.summary["Review required"] > 0
