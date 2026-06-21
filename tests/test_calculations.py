from decimal import Decimal
import pytest
from src.calculations import calculate_metrics
from src.config import RunDeclaration, Thresholds


def test_cost_difference_and_margin_calculations(make_run, freeze):
    m, = calculate_metrics(freeze(make_run())).values()
    assert (m.difference, m.change_ratio, m.old_margin, m.new_margin, m.deterioration_pp) == (
        2, Decimal(".2"), Decimal(".5"), Decimal(".4"), 10)


def test_zero_old_cost_and_zero_selling_price(make_run, freeze):
    m, = calculate_metrics(freeze(make_run([{"old_cost": 0}]))).values()
    assert m.change_ratio is None and "zero old cost" in m.note
    assert not calculate_metrics(freeze(make_run([{"selling_price": 0}])))


@pytest.mark.parametrize(("field", "value"), [("currency", "EUR"), ("price_unit", "pack_of_4"),
                                              ("tax_basis","inclusive"), ("price_unit","unknown")])
def test_equivalent_identity_unpriced_when_basis_differs(make_run, freeze, field, value):
    s = freeze(make_run(supplier=[{field:value}]))
    assert len(s.pairs) == 1 and s.pairs[0].finance_issues
    assert not calculate_metrics(s)


def test_invalid_declarations_and_thresholds():
    for args in [("ZZZ","exclusive","each"), ("USD","inclusive","each"), ("USD","exclusive","unknown")]:
        with pytest.raises(ValueError):
            RunDeclaration(*args)
    with pytest.raises(ValueError):
        Thresholds(low_margin=Decimal("NaN"))


def test_pricing_basis_change_reuses_identity_only(make_run, freeze):
    run = make_run(supplier=[{"currency":"EUR", "price_unit":"pack_of_4"}])
    a = freeze(run)
    b = freeze(run, "EUR", "pack_of_4")
    assert a.revision == b.revision and a.digest != b.digest and len(calculate_metrics(b)) == 1
    with pytest.raises(ValueError, match="current"):
        calculate_metrics(a)
