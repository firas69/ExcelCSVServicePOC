import pandas as pd

from src.calculations import calculate_matched_metrics


def test_cost_difference_and_margin_calculations():
    matched = pd.DataFrame(
        [
            {
                "Current Cost": 10.0,
                "New Cost": 12.0,
                "Selling Price": 20.0,
            }
        ]
    )

    calculated = calculate_matched_metrics(matched)

    assert calculated.loc[0, "Cost Difference"] == 2.0
    assert calculated.loc[0, "Cost Change %"] == 0.2
    assert calculated.loc[0, "Old Margin %"] == 0.5
    assert calculated.loc[0, "New Margin %"] == 0.4


def test_zero_selling_price_does_not_crash():
    matched = pd.DataFrame([{"Current Cost": 10.0, "New Cost": 12.0, "Selling Price": 0.0}])

    calculated = calculate_matched_metrics(matched)

    assert pd.isna(calculated.loc[0, "Old Margin %"])
    assert pd.isna(calculated.loc[0, "New Margin %"])
