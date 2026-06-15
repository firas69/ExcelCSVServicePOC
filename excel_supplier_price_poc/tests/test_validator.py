import pandas as pd

from src.config import Thresholds
from src.validator import apply_business_rules


def test_business_rule_warnings_for_low_margin_large_increase_and_long_lead_time():
    matched = pd.DataFrame(
        [
            {
                "Validation Warnings": "",
                "Old Cost": 10.0,
                "New Cost": 18.0,
                "Selling Price": 20.0,
                "New Margin %": 0.1,
                "Cost Change %": 0.8,
                "Cost Difference": 8.0,
                "Lead Time Days": 21,
                "Supplier Status": "Active",
            }
        ]
    )

    reviewed = apply_business_rules(matched, Thresholds(low_margin=0.2, large_cost_increase=0.15, long_lead_time=14))

    warnings = reviewed.loc[0, "Warnings"]
    assert "Margin below threshold" in warnings
    assert "Cost increased above threshold" in warnings
    assert "Long supplier lead time" in warnings
    assert reviewed.loc[0, "Status"] == "Low Margin"


def test_invalid_price_handling_sets_invalid_status():
    matched = pd.DataFrame(
        [
            {
                "Validation Warnings": "",
                "Old Cost": 10.0,
                "New Cost": None,
                "Selling Price": 0.0,
                "New Margin %": None,
                "Cost Change %": None,
                "Cost Difference": None,
                "Lead Time Days": 5,
                "Supplier Status": "Active",
            }
        ]
    )

    reviewed = apply_business_rules(matched, Thresholds())

    assert "Invalid new cost" in reviewed.loc[0, "Warnings"]
    assert "Zero selling price" in reviewed.loc[0, "Warnings"]
    assert reviewed.loc[0, "Status"] == "Invalid Data"
