import pytest


@pytest.mark.parametrize("left_count,right_count", [(2, 1), (1, 2), (2, 2)])
def test_duplicate_keys_quarantine_every_affected_row(make_run, freeze, left_count, right_count):
    run = make_run([{"sku": " a "}] * left_count, [{"sku": "A"}] * right_count)
    snapshot = freeze(run)
    assert not snapshot.pairs
    assert set(snapshot.dispositions.values()) == {"invalid"}
    assert all("duplicate_sku" in p.issues for p in (*run.internal.values(), *run.supplier.values()))


def test_unique_shared_sku_missing_optional_evidence(make_run, freeze):
    run = make_run([{"sku": " a "}], [{"sku": "A"}])
    snapshot = freeze(run)
    assert len(snapshot.pairs) == 1 and snapshot.pairs[0].decision.actor == "system"
    assert not freeze(make_run(namespace="not_comparable")).pairs
    assert not freeze(make_run([{"sku": ""}], [{"sku": ""}])).pairs


@pytest.mark.parametrize(("a","b","code"), [
    ({"product_name":"Samsung 990 PRO 1TB"}, {"product_name":"Samsung 990 PRO 2TB"}, "conflicting_capacity"),
    ({"product_name":"Drill model AX7"}, {"product_name":"Drill model AX8"}, "conflicting_model"),
    ({"product_name":"SSD 990 PRO"}, {"product_name":"SSD 980 PRO"}, "conflicting_model"),
    ({"product_name":"Pack of 4 clips"}, {"product_name":"8 units clips"}, "conflicting_pack_quantity"),
    ({"brand":"HP"}, {"brand":"Kingston"}, "conflicting_brand"),
    ({"manufacturer_ref":"X", "manufacturer_ref_namespace":"M"},
     {"manufacturer_ref":"Y", "manufacturer_ref_namespace":"M"}, "conflicting_manufacturer_ref"),
])
def test_hard_pair_conflicts_keep_valid_rows_available(make_run, freeze, a, b, code):
    run = make_run([a], [b])
    assert next(iter(run.blocked_exact.values())) == (code,)
    assert set(freeze(run).dispositions.values()) == {"unpaired_in_run"}


@pytest.mark.parametrize("bad", [
    {"product_name":"SSD 1 TB", "capacity":"2 TB"},
    {"product_name":"HP printer", "brand":"Samsung"},
    {"product_name":"Towels pack of 4", "pack_quantity":8},
    {"product_name":"Drill model AX7", "model":"AX9"},
    {"product_name":"Drill MPN:AX7", "manufacturer_ref":"AX9"},
])
def test_intra_row_contradiction_is_quarantined(make_run, freeze, bad):
    run = make_run([bad])
    assert freeze(run).dispositions[next(iter(run.internal))] == "invalid"


@pytest.mark.parametrize(("a","b"), [
    ({"product_name":"SSD 1 TB"}, {"product_name":"SSD 1000 GB"}),
    ({"product_name":"Paint 0.5 L"}, {"product_name":"Paint 500 ml"}),
    ({"brand":"Hewlett-Packard"}, {"brand":"HP"}),
    ({"category":"ink", "model":"X1"}, {"product_name":"SSD", "model":"X2"}),
    ({"manufacturer_ref":"A", "manufacturer_ref_namespace":"alpha"},
     {"manufacturer_ref":"B", "manufacturer_ref_namespace":"beta"}),
])
def test_comparability_rules(make_run, freeze, a, b):
    assert len(freeze(make_run([a], [b])).pairs) == 1
