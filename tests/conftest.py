import csv
from io import BytesIO, StringIO

import pytest

from src.column_mapper import apply_mapping
from src.config import RunDeclaration, Thresholds
from src.loader import load_raw
from src.reconciliation import freeze_approved, reconcile_exact


@pytest.fixture
def make_run():
    def table(rows, side):
        defaults = {"sku": "A", "product_name": "Widget"}
        defaults.update({"old_cost": "10", "selling_price": "20"} if side == "internal" else {"new_cost": "12"})
        records = [defaults | r for r in rows]
        headers = list(dict.fromkeys([*defaults, *(key for r in records for key in r)]))
        stream = StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=headers)
        writer.writeheader()
        writer.writerows(records)
        raw = load_raw(BytesIO(stream.getvalue().encode()), f"{side}.csv")
        return apply_mapping(raw, {h: h for h in headers}, side)

    def make(internal=None, supplier=None, namespace="shared"):
        return reconcile_exact(table([{}] if internal is None else internal, "internal"),
                               table([{}] if supplier is None else supplier, "supplier"), sku_namespace=namespace)
    return make


@pytest.fixture
def freeze():
    def build(run, currency="USD", unit="each", thresholds=None):
        return freeze_approved(run, RunDeclaration(currency, "exclusive", unit), thresholds or Thresholds())
    return build
