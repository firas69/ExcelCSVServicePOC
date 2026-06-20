"""Decimal finance on current, eligible approved identities."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext
from types import MappingProxyType
from typing import Mapping

from .reconciliation import ApprovedSnapshot, current_snapshot
from .validator import _risk_flags


@dataclass(frozen=True)
class Metrics:
    old: Decimal
    new: Decimal
    selling: Decimal
    difference: Decimal
    change_ratio: Decimal | None
    old_margin: Decimal
    new_margin: Decimal
    deterioration_pp: Decimal
    risk_flags: tuple[str, ...]
    note: str


def calculate_metrics(snapshot: ApprovedSnapshot) -> Mapping[tuple[str, str], Metrics]:
    with current_snapshot(snapshot):
        results = {}
        for pair in snapshot.financially_eligible_pairs:
            left, right = pair.internal.row, pair.supplier.row
            old, new = left.fields["old_cost"], right.fields["new_cost"]
            sell = left.fields["selling_price"]
            limits = snapshot.thresholds
            with localcontext() as ctx:
                # Cover exact finite sums/products, plus guard digits for ratios.
                operands = (old, new, sell, limits.low_margin, limits.large_cost_increase)
                ctx.prec = 34 + sum(len(v.as_tuple().digits) + abs(v.as_tuple().exponent) for v in operands)
                ctx.rounding = ROUND_HALF_UP
                delta = new - old
                results[left.row_id, right.row_id] = Metrics(
                    old, new, sell, delta, delta / old if old else None,
                    (sell - old) / sell, (sell - new) / sell, 100 * delta / sell,
                    _risk_flags(old, new, sell, right.fields["lead_time_days"], limits),
                    "" if old else "Cost change ratio undefined: zero old cost",
                )
        return MappingProxyType(results)
