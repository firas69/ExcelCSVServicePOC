"""Price and margin calculations for matched products."""

from __future__ import annotations

import pandas as pd


def _safe_percentage(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    denominator = denominator.where(denominator.ne(0))
    return numerator / denominator


def calculate_matched_metrics(matched: pd.DataFrame) -> pd.DataFrame:
    """Calculate cost and margin changes for matched products."""

    calculated = matched.copy()
    if calculated.empty:
        for column in ["Cost Difference", "Cost Change %", "Old Margin %", "New Margin %"]:
            calculated[column] = pd.Series(dtype="float64")
        return calculated

    calculated["Old Cost"] = calculated["Current Cost"]
    calculated["New Cost"] = calculated["New Cost"]
    calculated["Cost Difference"] = calculated["New Cost"] - calculated["Old Cost"]
    calculated["Cost Change %"] = _safe_percentage(calculated["Cost Difference"], calculated["Old Cost"])
    calculated["Old Margin %"] = _safe_percentage(
        calculated["Selling Price"] - calculated["Old Cost"],
        calculated["Selling Price"],
    )
    calculated["New Margin %"] = _safe_percentage(
        calculated["Selling Price"] - calculated["New Cost"],
        calculated["Selling Price"],
    )
    return calculated
