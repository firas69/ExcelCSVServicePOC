from decimal import Decimal
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import Workbook

from src.column_mapper import apply_mapping, suggest_columns
from src.config import ImportProfile
from src.loader import load_raw
from src.models import MappingError

DEV = Path(__file__).resolve().parents[1] / "data" / "evaluation" / "dev"


@pytest.mark.parametrize(("side", "expected_rows", "position"), [("internal", 16, 7), ("supplier", 26, 25)])
def test_dev_files_map_end_to_end(side, expected_rows, position):
    raw = load_raw(DEV / f"{side}.csv")
    suggestions = suggest_columns(raw, side)
    assert all(s.method == "alias" and s.status == "suggested" for s in suggestions)
    confirmed = {s.source_header: s.target_field for s in suggestions}
    table = apply_mapping(raw, confirmed, side)
    assert len(table.rows) == expected_rows
    row = table.rows[position - 1]
    assert row.row_id == f"{side}:{raw.sha256}:csv:{position}"
    assert row.source is raw.rows[position - 1]
    assert row.fields["sku"] == "NA" and row.fields["brand"] is None
    assert row.fields["old_cost" if side == "internal" else "new_cost"] == Decimal("8.00")
    assert not row.issues
    if side == "internal":
        invalid = [r for r in table.rows if r.issues]
        assert len(invalid) == 1 and invalid[0].issues[0].field == "old_cost"
    assert table.mapping_version == apply_mapping(raw, dict(reversed(confirmed.items())), side).mapping_version
    assert any(r.fields["sku"] == "00123" for r in table.rows)


def test_ambiguity_manual_override_fuzzy_and_collision():
    raw = load_raw(BytesIO(b"Description,Price,Sale Price,Brnad,ZZZZZ\nX,2,3,Y,Z"), "f.csv")
    suggestions = {s.source_header: s for s in suggest_columns(raw, "internal")}
    assert suggestions["Price"].status == "ambiguous"
    assert set(suggestions["Price"].alternatives) == {"selling_price", "old_cost"}
    assert suggestions["Brnad"].target_field == "brand" and suggestions["Brnad"].method == "fuzzy"
    assert suggestions["ZZZZZ"].status == "unmapped"
    table = apply_mapping(raw, {"Description": "product_name", "Price": "old_cost", "Sale Price": "selling_price"},
                          "internal")
    assert table.rows[0].fields["old_cost"] == Decimal("2")
    raw = load_raw(BytesIO(b"Product Name,Description,New Cost\n"), "f.csv")
    first, second, _ = suggest_columns(raw, "supplier")
    assert first.status == second.status == "ambiguous" and first.target_field is second.target_field is None


@pytest.mark.parametrize(("mapping", "code"), [
    ({"Name": "product_name"}, "missing_mapping"),
    ({"Other": "new_cost", "Name": "product_name"}, "unknown_field"),
    ({"Price": "selling_price", "Name": "product_name"}, "unknown_field"),
    ({"Name": "product_name", "Title": "product_name", "Price": "new_cost"}, "duplicate_target"),
])
def test_mapping_blockers(mapping, code):
    raw = load_raw(BytesIO(b"Name,Title,Price\n"), "f.csv")
    with pytest.raises(MappingError) as caught:
        apply_mapping(raw, mapping, "supplier")
    assert caught.value.code == code


def test_profile_and_source_evidence():
    data = "Name;Cost;Stock;Pack\nA;1,25;3;1\nB;1.234,56;-2;0\n;NaN;2,5;\n"
    raw = load_raw(BytesIO(data.encode()), "f.csv", profile=ImportProfile("comma_decimal", ";"))
    mapping = {"Name": "product_name", "Cost": "new_cost", "Stock": "available_quantity", "Pack": "pack_quantity"}
    table = apply_mapping(raw, mapping, "supplier")
    a, b, c = table.rows
    assert a.fields["new_cost"] == Decimal("1.25") and a.fields["available_quantity"] == 3
    assert a.fields["sku"] is None
    assert b.fields["new_cost"] is None and b.source.cells[1].value == "1.234,56"
    assert {i.field for i in b.issues} == {"new_cost", "available_quantity", "pack_quantity"}
    assert {i.code for i in c.issues} == {"missing_required", "invalid_number", "invalid_quantity"}
    assert all(i.severity == "error" for i in c.issues)
    other = load_raw(BytesIO(data.encode()), "f.csv", profile=ImportProfile("dot_decimal", ";"))
    remapped = apply_mapping(other, mapping, "supplier")
    assert remapped.mapping_version != table.mapping_version
    assert remapped.rows[0].row_id == a.row_id
    with pytest.raises(TypeError):
        a.fields["sku"] = "changed"


def test_invalid_money_and_missing_optional_values_are_diagnostic():
    raw = load_raw(BytesIO(b"Name,Cost,Price\nA,-1,0\nB,Infinity,2\nC,,2\nD,0,0.005\n"), "f.csv")
    table = apply_mapping(raw, {"Name": "product_name", "Cost": "old_cost", "Price": "selling_price"}, "internal")
    assert [[issue.code for issue in row.issues] for row in table.rows] == [
        ["out_of_range", "out_of_range"], ["invalid_number"], ["missing_required"], []]
    assert table.rows[-1].fields["selling_price"] == Decimal("0.005")
    assert table.rows[-1].fields["old_cost"] == 0


@pytest.mark.parametrize("field", ["sku", "manufacturer_ref", "model"])
def test_numeric_excel_identifier_can_be_left_unmapped(field):
    book = Workbook()
    sheet = book.active
    sheet.append(["ID", "Name", "Cost"])
    sheet.append([123, "Item", 1.25])
    sheet["A2"].number_format = "00000"
    buffer = BytesIO()
    book.save(buffer)
    raw = load_raw(buffer, "f.xlsx", profile=ImportProfile("comma_decimal"))
    mapping = {"Name": "product_name", "Cost": "new_cost"}
    with pytest.raises(MappingError, match="Source row 2") as caught:
        apply_mapping(raw, {**mapping, "ID": field}, "supplier")
    assert caught.value.code == "identifier_type"
    row = apply_mapping(raw, mapping, "supplier").rows[0]
    assert row.fields[field] is None and row.fields["new_cost"] == Decimal("1.25")
    assert row.row_id == f"supplier:{raw.sha256}:Sheet:2"
