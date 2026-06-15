"""Generate the formatted multi-sheet Excel price comparison report."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pandas as pd
from openpyxl import load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .calculations import calculate_matched_metrics
from .cleaner import clean_current_catalog, clean_supplier_update
from .config import Thresholds
from .matcher import match_products
from .utils import adjust_column_widths, current_timestamp
from .validator import (
    apply_business_rules,
    build_review_required,
    prepare_missing_from_supplier,
    prepare_new_supplier_products,
)


@dataclass
class ReportResult:
    """Processed report tables and summary metrics."""

    summary: dict[str, int]
    matched_products: pd.DataFrame
    missing_from_supplier: pd.DataFrame
    new_supplier_products: pd.DataFrame
    review_required: pd.DataFrame


def prepare_report_data(
    current_catalog: pd.DataFrame,
    supplier_update: pd.DataFrame,
    thresholds: Thresholds | None = None,
) -> ReportResult:
    """Clean, match, calculate, validate, and shape report tables."""

    thresholds = thresholds or Thresholds()
    current_clean = clean_current_catalog(current_catalog)
    supplier_clean = clean_supplier_update(supplier_update)
    matches = match_products(current_clean, supplier_clean)

    calculated = calculate_matched_metrics(matches.matched)
    validated = apply_business_rules(calculated, thresholds)

    if validated.empty:
        matched_report = pd.DataFrame(
            columns=[
                "SKU",
                "Product Name",
                "Category",
                "Supplier",
                "Old Cost",
                "New Cost",
                "Cost Difference",
                "Cost Change %",
                "Selling Price",
                "Old Margin %",
                "New Margin %",
                "Stock Quantity",
                "Supplier Available Quantity",
                "Lead Time Days",
                "Supplier Status",
                "Status",
                "Warnings",
            ]
        )
    else:
        matched_report = validated.rename(
            columns={
                "Product Name_current": "Product Name",
                "Supplier": "Supplier",
                "Available Quantity": "Supplier Available Quantity",
            }
        )
        matched_report = matched_report[
            [
                "SKU",
                "Product Name",
                "Category",
                "Supplier",
                "Old Cost",
                "New Cost",
                "Cost Difference",
                "Cost Change %",
                "Selling Price",
                "Old Margin %",
                "New Margin %",
                "Stock Quantity",
                "Supplier Available Quantity",
                "Lead Time Days",
                "Supplier Status",
                "Status",
                "Warnings",
            ]
        ].copy()

    missing_report = prepare_missing_from_supplier(matches.missing_from_supplier)
    new_report = prepare_new_supplier_products(matches.new_supplier_products, thresholds)
    review_report = build_review_required(matched_report, missing_report, new_report, matches.invalid_rows)

    summary = {
        "Total current catalog products": len(current_catalog),
        "Total supplier rows": len(supplier_update),
        "Matched products": len(matched_report),
        "Missing from supplier": len(missing_report),
        "New supplier products": len(new_report),
        "Cost increased": int((matched_report["Cost Difference"] > 0).sum()) if not matched_report.empty else 0,
        "Cost decreased": int((matched_report["Cost Difference"] < 0).sum()) if not matched_report.empty else 0,
        "Low margin products": int(matched_report["Warnings"].str.contains("Margin below threshold|Negative margin", case=False, na=False).sum())
        if not matched_report.empty
        else 0,
        "Large cost increase products": int(matched_report["Warnings"].str.contains("Cost increased above threshold", case=False, na=False).sum())
        if not matched_report.empty
        else 0,
        "Long lead time products": int(
            pd.concat(
                [
                    matched_report.get("Warnings", pd.Series(dtype="object")),
                    new_report.get("Warnings", pd.Series(dtype="object")),
                ],
                ignore_index=True,
            )
            .str.contains("Long supplier lead time", case=False, na=False)
            .sum()
        ),
        "Invalid rows": int(review_report["Warnings"].str.contains("Invalid|Missing SKU|Missing selling price|Zero selling price", case=False, na=False).sum())
        if not review_report.empty
        else 0,
        "Review required": len(review_report),
    }

    return ReportResult(
        summary=summary,
        matched_products=matched_report,
        missing_from_supplier=missing_report,
        new_supplier_products=new_report,
        review_required=review_report,
    )


def generate_price_comparison_report(
    current_catalog: pd.DataFrame,
    supplier_update: pd.DataFrame,
    output_path: str | Path | BinaryIO,
    thresholds: Thresholds | None = None,
) -> ReportResult:
    """Create a formatted Excel report and return the processed result."""

    result = prepare_report_data(current_catalog, supplier_update, thresholds)
    write_excel_report(result, output_path)
    return result


def write_excel_report(result: ReportResult, output_path: str | Path | BinaryIO) -> None:
    """Write report tables to an Excel workbook and apply formatting."""

    summary_df = pd.DataFrame(result.summary.items(), columns=["Metric", "Value"])

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Summary", index=False, startrow=3)
        result.matched_products.to_excel(writer, sheet_name="Matched Products", index=False)
        result.missing_from_supplier.to_excel(writer, sheet_name="Missing From Supplier", index=False)
        result.new_supplier_products.to_excel(writer, sheet_name="New Supplier Products", index=False)
        result.review_required.to_excel(writer, sheet_name="Review Required", index=False)

    _format_workbook(output_path)


def _format_workbook(output_path: str | Path | BinaryIO) -> None:
    workbook = load_workbook(output_path)
    _format_summary(workbook["Summary"])
    for sheet_name in ["Matched Products", "Missing From Supplier", "New Supplier Products", "Review Required"]:
        _format_table_sheet(workbook[sheet_name])
    workbook.save(output_path)


def _format_summary(ws) -> None:
    title_fill = PatternFill("solid", fgColor="1F4E78")
    header_fill = PatternFill("solid", fgColor="D9EAF7")
    thin_border = Border(bottom=Side(style="thin", color="B7B7B7"))

    ws["A1"] = "Excel Supplier Price Comparison & Margin Report"
    ws["A1"].font = Font(size=18, bold=True, color="FFFFFF")
    ws["A1"].fill = title_fill
    ws.merge_cells("A1:B1")
    ws["A2"] = f"Generated: {current_timestamp()}"
    ws["A2"].font = Font(italic=True, color="666666")

    for cell in ws[4]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.border = thin_border

    for row in ws.iter_rows(min_row=5, max_row=ws.max_row, max_col=2):
        row[0].font = Font(bold=True)
        row[0].border = thin_border
        row[1].border = thin_border

    ws.freeze_panes = "A5"
    adjust_column_widths(ws, min_width=18, max_width=54)


def _format_table_sheet(ws) -> None:
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(bold=True, color="FFFFFF")
    ok_fill = PatternFill("solid", fgColor="E2F0D9")
    warning_fill = PatternFill("solid", fgColor="FFF2CC")
    review_fill = PatternFill("solid", fgColor="F8CBAD")
    low_margin_fill = PatternFill("solid", fgColor="F4CCCC")
    border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = border

    headers = {cell.value: cell.column for cell in ws[1]}
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    currency_columns = {"Old Cost", "New Cost", "Cost Difference", "Selling Price", "Current Cost"}
    percentage_columns = {"Cost Change %", "Old Margin %", "New Margin %"}
    centered_columns = {"Status", "Supplier Status", "Lead Time Days"}

    for header, column_index in headers.items():
        for cell in ws.iter_cols(min_col=column_index, max_col=column_index, min_row=2, max_row=ws.max_row).__next__():
            if header in currency_columns:
                cell.number_format = '$#,##0.00;[Red]-$#,##0.00'
            elif header in percentage_columns:
                cell.number_format = '0.0%'
            elif header in centered_columns:
                cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)

    status_col = headers.get("Status")
    if status_col and ws.max_row > 1:
        start = 2
        end = ws.max_row
        data_range = f"A{start}:{ws.cell(row=end, column=ws.max_column).coordinate}"
        status_letter = ws.cell(row=1, column=status_col).column_letter
        ws.conditional_formatting.add(data_range, FormulaRule(formula=[f'${status_letter}{start}="OK"'], fill=ok_fill))
        ws.conditional_formatting.add(
            data_range,
            FormulaRule(formula=[f'OR(${status_letter}{start}="Cost Increased",${status_letter}{start}="Cost Decreased")'], fill=warning_fill),
        )
        ws.conditional_formatting.add(
            data_range,
            FormulaRule(
                formula=[
                    f'OR(${status_letter}{start}="Low Margin",${status_letter}{start}="Large Cost Increase",${status_letter}{start}="Review Required")'
                ],
                fill=low_margin_fill,
            ),
        )
        ws.conditional_formatting.add(
            data_range,
            FormulaRule(
                formula=[
                    f'OR(${status_letter}{start}="Invalid Data",${status_letter}{start}="Duplicate SKU",${status_letter}{start}="Missing From Supplier",${status_letter}{start}="New Supplier Product")'
                ],
                fill=review_fill,
            ),
        )

    adjust_column_widths(ws)
