from decimal import Decimal

from src.calculations import calculate_metrics
from src.config import Thresholds


def test_strict_threshold_equality_and_unrounded_alerts(make_run, freeze):
    limits = Thresholds(low_margin=Decimal(".4"), large_cost_increase=Decimal(".2"), long_lead_time=14)
    m, = calculate_metrics(freeze(make_run(supplier=[{"lead_time_days":14}]), thresholds=limits)).values()
    assert m.risk_flags == ()
    m, = calculate_metrics(freeze(make_run(supplier=[{"new_cost":"12.000001", "lead_time_days":15}]),
                                  thresholds=limits)).values()
    assert m.risk_flags == ("low_margin", "large_cost_increase", "long_lead_time")


def test_negative_margin_repeating_ratio(make_run, freeze):
    m, = calculate_metrics(freeze(make_run([{"selling_price":3}], [{"new_cost":4}]))).values()
    assert m.risk_flags[0] == "negative_margin" and m.new_margin < Decimal("-.3333333333")
