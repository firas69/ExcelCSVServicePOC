"""Business rule validation and review-row preparation."""

from __future__ import annotations

import pandas as pd

from .config import Thresholds
from .utils import add_warning, combine_warnings, has_any_warning


def _is_blank(value: object) -> bool:
    return value is None or pd.isna(value) or str(value).strip() == ""


def apply_business_rules(matched: pd.DataFrame, thresholds: Thresholds) -> pd.DataFrame:
    """Apply margin, cost, and supplier-status rules to matched products."""

    reviewed = matched.copy()
    if reviewed.empty:
        reviewed["Warnings"] = pd.Series(dtype="object")
        reviewed["Status"] = pd.Series(dtype="object")
        return reviewed

    warnings: list[str] = []
    statuses: list[str] = []

    for _, row in reviewed.iterrows():
        row_warnings = combine_warnings(row.get("Validation Warnings", ""))

        old_cost = row.get("Old Cost")
        new_cost = row.get("New Cost")
        selling_price = row.get("Selling Price")
        new_margin = row.get("New Margin %")
        cost_change = row.get("Cost Change %")
        lead_time = row.get("Lead Time Days")

        if pd.isna(old_cost):
            row_warnings = add_warning(row_warnings, "Invalid old cost")
        if pd.isna(new_cost):
            row_warnings = add_warning(row_warnings, "Invalid new cost")
        if pd.isna(selling_price):
            row_warnings = add_warning(row_warnings, "Missing selling price")
        elif selling_price == 0:
            row_warnings = add_warning(row_warnings, "Zero selling price")

        if pd.notna(new_margin):
            if new_margin < 0:
                row_warnings = add_warning(row_warnings, "Negative margin")
            if new_margin < thresholds.low_margin:
                row_warnings = add_warning(row_warnings, "Margin below threshold")

        if pd.notna(cost_change) and cost_change > thresholds.large_cost_increase:
            row_warnings = add_warning(row_warnings, "Cost increased above threshold")

        if pd.notna(lead_time) and lead_time > thresholds.long_lead_time:
            row_warnings = add_warning(row_warnings, "Long supplier lead time")

        if _is_blank(row.get("Supplier Status")):
            row_warnings = add_warning(row_warnings, "Missing supplier status")

        status = "OK"
        if has_any_warning(row_warnings, ["invalid", "missing sku", "missing selling price", "zero selling price"]):
            status = "Invalid Data"
        elif has_any_warning(row_warnings, ["duplicate sku"]):
            status = "Duplicate SKU"
        elif has_any_warning(row_warnings, ["margin below threshold", "negative margin"]):
            status = "Low Margin"
        elif has_any_warning(row_warnings, ["cost increased above threshold"]):
            status = "Large Cost Increase"
        elif pd.notna(row.get("Cost Difference")) and row.get("Cost Difference") > 0:
            status = "Cost Increased"
        elif pd.notna(row.get("Cost Difference")) and row.get("Cost Difference") < 0:
            status = "Cost Decreased"
        elif row_warnings:
            status = "Review Required"

        warnings.append(row_warnings)
        statuses.append(status)

    reviewed["Warnings"] = warnings
    reviewed["Status"] = statuses
    return reviewed


def prepare_missing_from_supplier(missing: pd.DataFrame) -> pd.DataFrame:
    """Return a report-ready missing-products table."""

    if missing.empty:
        return pd.DataFrame(
            columns=["SKU", "Product Name", "Category", "Current Cost", "Selling Price", "Stock Quantity", "Supplier", "Warning"]
        )
    return missing[
        ["SKU", "Product Name", "Category", "Current Cost", "Selling Price", "Stock Quantity", "Supplier", "Warning"]
    ].copy()


def prepare_new_supplier_products(new_products: pd.DataFrame, thresholds: Thresholds) -> pd.DataFrame:
    """Return a report-ready new-products table with recommendations."""

    if new_products.empty:
        return pd.DataFrame(
            columns=[
                "Supplier SKU",
                "Product Name",
                "New Cost",
                "Available Quantity",
                "Lead Time Days",
                "Supplier Status",
                "Recommendation",
                "Warnings",
            ]
        )

    prepared = new_products.copy()
    recommendations: list[str] = []
    warnings: list[str] = []
    for _, row in prepared.iterrows():
        row_warnings = combine_warnings(row.get("Warnings", ""))
        if pd.isna(row.get("New Cost")):
            row_warnings = add_warning(row_warnings, "Invalid new cost")
        if pd.notna(row.get("Lead Time Days")) and row.get("Lead Time Days") > thresholds.long_lead_time:
            row_warnings = add_warning(row_warnings, "Long supplier lead time")
        if _is_blank(row.get("Supplier Status")):
            row_warnings = add_warning(row_warnings, "Missing supplier status")

        if has_any_warning(row_warnings, ["invalid", "missing"]):
            recommendation = "Check manually"
        elif str(row.get("Supplier Status", "")).strip().lower() not in {"active", "available", "in stock"}:
            recommendation = "Ignore until supplier confirms availability"
        else:
            recommendation = "Review for catalog addition"

        recommendations.append(recommendation)
        warnings.append(row_warnings)

    prepared["Recommendation"] = recommendations
    prepared["Warnings"] = warnings
    return prepared[
        [
            "Supplier SKU",
            "Product Name",
            "New Cost",
            "Available Quantity",
            "Lead Time Days",
            "Supplier Status",
            "Recommendation",
            "Warnings",
        ]
    ].copy()


def build_review_required(
    matched: pd.DataFrame,
    missing: pd.DataFrame,
    new_products: pd.DataFrame,
    invalid_rows: pd.DataFrame,
) -> pd.DataFrame:
    """Combine all rows that need manual business review."""

    review_tables: list[pd.DataFrame] = []

    if not matched.empty:
        review_mask = matched["Status"].ne("OK") | matched["Warnings"].ne("")
        matched_review = matched.loc[review_mask].copy()
        if not matched_review.empty:
            matched_review["Source"] = "Matched Product"
            matched_review["SKU"] = matched_review["SKU"]
            review_tables.append(
                matched_review[
                    [
                        "Source",
                        "SKU",
                        "Product Name",
                        "Category",
                        "Supplier",
                        "Old Cost",
                        "New Cost",
                        "Selling Price",
                        "New Margin %",
                        "Lead Time Days",
                        "Status",
                        "Warnings",
                    ]
                ]
            )

    if not missing.empty:
        missing_review = missing.copy()
        missing_review["Source"] = "Missing From Supplier"
        missing_review["New Cost"] = pd.NA
        missing_review["New Margin %"] = pd.NA
        missing_review["Lead Time Days"] = pd.NA
        missing_review["Status"] = "Missing From Supplier"
        missing_review["Warnings"] = missing_review["Warning"]
        review_tables.append(
            missing_review[
                [
                    "Source",
                    "SKU",
                    "Product Name",
                    "Category",
                    "Supplier",
                    "Current Cost",
                    "New Cost",
                    "Selling Price",
                    "New Margin %",
                    "Lead Time Days",
                    "Status",
                    "Warnings",
                ]
            ].rename(columns={"Current Cost": "Old Cost"})
        )

    if not new_products.empty:
        flagged_new = new_products.copy()
        flagged_new["Source"] = "New Supplier Product"
        flagged_new["SKU"] = flagged_new["Supplier SKU"]
        flagged_new["Category"] = ""
        flagged_new["Supplier"] = ""
        flagged_new["Old Cost"] = pd.NA
        flagged_new["Selling Price"] = pd.NA
        flagged_new["New Margin %"] = pd.NA
        flagged_new["Status"] = "New Supplier Product"
        review_tables.append(
            flagged_new[
                [
                    "Source",
                    "SKU",
                    "Product Name",
                    "Category",
                    "Supplier",
                    "Old Cost",
                    "New Cost",
                    "Selling Price",
                    "New Margin %",
                    "Lead Time Days",
                    "Status",
                    "Warnings",
                ]
            ]
        )

    if not invalid_rows.empty:
        invalid = invalid_rows.copy()
        invalid["Product Name"] = invalid.get("Product Name", "")
        invalid["Category"] = invalid.get("Category", "")
        invalid["Supplier"] = invalid.get("Supplier", "")
        invalid["Old Cost"] = invalid.get("Current Cost", pd.NA)
        invalid["New Cost"] = invalid.get("New Cost", pd.NA)
        invalid["Selling Price"] = invalid.get("Selling Price", pd.NA)
        invalid["New Margin %"] = pd.NA
        invalid["Lead Time Days"] = invalid.get("Lead Time Days", pd.NA)
        invalid["Status"] = invalid["Validation Warnings"].map(
            lambda warnings: "Duplicate SKU" if "Duplicate SKU" in str(warnings) else "Invalid Data"
        )
        invalid["Warnings"] = invalid["Validation Warnings"]
        review_tables.append(
            invalid[
                [
                    "Source",
                    "SKU",
                    "Product Name",
                    "Category",
                    "Supplier",
                    "Old Cost",
                    "New Cost",
                    "Selling Price",
                    "New Margin %",
                    "Lead Time Days",
                    "Status",
                    "Warnings",
                ]
            ]
        )

    if not review_tables:
        return pd.DataFrame(
            columns=[
                "Source",
                "SKU",
                "Product Name",
                "Category",
                "Supplier",
                "Old Cost",
                "New Cost",
                "Selling Price",
                "New Margin %",
                "Lead Time Days",
                "Status",
                "Warnings",
            ]
        )

    review = pd.concat(review_tables, ignore_index=True, sort=False)
    return review.drop_duplicates(subset=["Source", "SKU", "Warnings"], keep="first").reset_index(drop=True)
