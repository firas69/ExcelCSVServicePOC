from decimal import Decimal
from hashlib import sha256
from io import BytesIO

import pytest
from openpyxl import Workbook

from src import config
from src.config import CURRENT_REQUIRED_COLUMNS, SAMPLE_INPUT_DIR, SUPPLIER_REQUIRED_COLUMNS, ImportProfile
from src.loader import load_raw, load_table
from src.models import InputError


def workbook_bytes(book):
    buffer = BytesIO()
    book.save(buffer)
    buffer.seek(0)
    return buffer


def test_csv_provenance_and_original_text():
    data = b'\xef\xbb\xbfSKU,Description\r\n00123,"two\r\nlines"\r\n\r\nNA,Example\r\n'
    upload = BytesIO(data)
    upload.seek(9)
    raw = load_raw(upload, "source.csv")
    assert raw.sha256 == sha256(data).hexdigest()
    assert raw.sheet is None
    assert [(row.position, [c.value for c in row.cells]) for row in raw.rows] == [
        (1, ["00123", "two\r\nlines"]), (3, ["NA", "Example"])
    ]
    assert load_table(upload, ["SKU"], "source.csv").SKU.tolist() == ["00123", "NA"]


@pytest.mark.parametrize(("data", "code"), [
    (b"", "invalid_header"), (b"name,\n", "invalid_header"),
    ("Coût actuel,COUT_ACTUEL\n".encode(), "duplicate_header"),
    (b"A,B\nx\n", "row_width"), (b"A\nx,y\n", "row_width"),
    (b'A\n"unfinished', "invalid_csv"), (b'A\n\xff', "invalid_csv"),
])
def test_csv_input_errors(data, code):
    with pytest.raises(InputError) as caught:
        load_raw(BytesIO(data), "sample.csv")
    assert caught.value.code == code


def test_csv_profiles_and_limits(monkeypatch):
    data = "Nom;Prix\nCafé;1,5\n".encode("cp1252")
    raw = load_raw(BytesIO(data), "f.csv", profile=ImportProfile("comma_decimal", ";", "cp1252"))
    assert raw.rows[0].cells[0].value == "Café"
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", len(data) - 1)
    with pytest.raises(InputError, match="size"):
        load_raw(BytesIO(data), "f.csv")
    with pytest.raises(ValueError):
        ImportProfile("automatic")


@pytest.mark.parametrize(("limit", "size", "data", "code"), [
    ("MAX_COLUMNS", 1, b"A,B\n", "shape_limit"), ("MAX_DATA_ROWS", 1, b"A\na\nb", "shape_limit"),
    ("MAX_CELL_CHARS", 2, b"A\nabc", "cell_limit"),
])
def test_csv_bounds(monkeypatch, limit, size, data, code):
    monkeypatch.setattr(config, limit, size)
    with pytest.raises(InputError) as caught:
        load_raw(BytesIO(data), "f.csv")
    assert caught.value.code == code


def test_selected_sheet_and_real_coordinates():
    book = Workbook()
    book.active.title = "Cover"
    sheet = book.create_sheet("Tarifs")
    sheet.append([])
    sheet.append([" SKU ", "Price", "Note"])
    sheet.append([])
    sheet.append(["00123", 12.75])
    raw = load_raw(workbook_bytes(book), "f.XLSX", sheet="Tarifs")
    assert raw.headers == (" SKU ", "Price", "Note")
    assert raw.sheet_names == ("Cover", "Tarifs")
    assert len(raw.rows) == 1 and raw.rows[0].position == 4
    assert [(c.value, c.kind) for c in raw.rows[0].cells] == [
        ("00123", "s"), (Decimal("12.75"), "n"), (None, "blank")]
    with pytest.raises(InputError, match="existing"):
        load_raw(workbook_bytes(book), "f.xlsx", sheet="missing")


def test_formula_in_unselected_hidden_sheet_blocks_both_paths():
    book = Workbook()
    book.active.append(["SKU"])
    other = book.create_sheet("Totals")
    other.sheet_state = "hidden"
    other.append(["=SUM(1,2)"])
    upload = workbook_bytes(book)
    with pytest.raises(InputError, match="formula"):
        load_raw(upload, "f.xlsx")
    with pytest.raises(InputError, match="formula"):
        load_table(upload, ["SKU"], "f.xlsx")


@pytest.mark.parametrize(("limit", "size", "code"), [
    ("MAX_ARCHIVE_ENTRIES", 2, "archive_limit"), ("MAX_EXPANDED_BYTES", 256, "archive_limit"),
    ("MAX_DATA_ROWS", 1, "shape_limit"), ("MAX_COLUMNS", 1, "shape_limit"),
    ("MAX_CELL_CHARS", 3, "cell_limit"),
])
def test_workbook_boundary_with_ordinary_workbook(monkeypatch, limit, size, code):
    book = Workbook()
    for row in (["Name", "SKU"], ["one", "001"], ["two", "002"]):
        book.active.append(row)
    monkeypatch.setattr(config, limit, size)
    with pytest.raises(InputError) as caught:
        load_raw(workbook_bytes(book), "f.xlsx")
    assert caught.value.code == code


def test_reject_malformed_and_unsupported_formats():
    with pytest.raises(InputError, match="malformed"):
        load_raw(BytesIO(b"abc"), "f.xlsx")
    with pytest.raises(InputError, match="csv or .xlsx"):
        load_raw(BytesIO(b""), "f.xlsm")
    book = Workbook()
    book.template = True
    with pytest.raises(InputError, match="standard macro-free"):
        load_raw(workbook_bytes(book), "renamed.xlsx")
    with pytest.raises(InputError, match="Sheet selection"):
        load_raw(BytesIO(b"SKU\n"), "f.csv", sheet="Sheet1")


def test_numeric_excel_sku_blocked_by_legacy_loader():
    book = Workbook()
    sheet = book.active
    sheet.append(["SKU"])
    sheet.append([123])
    sheet["A2"].number_format = "00000"
    with pytest.raises(InputError, match="as text"):
        load_table(workbook_bytes(book), ["SKU"], "f.xlsx")


def test_sample_csv_and_xlsx_report_callers_agree():
    from src.report_generator import generate_price_comparison_report
    from src.sample_data_generator import sample_snapshot

    summaries = []
    for extension in ("csv", "xlsx"):
        snapshot = sample_snapshot(SAMPLE_INPUT_DIR / f"current_catalog.{extension}",
                                   SAMPLE_INPUT_DIR / f"supplier_price_update.{extension}")
        report = generate_price_comparison_report(snapshot, BytesIO())
        summaries.append({f.fact_id:f.value for f in report.facts})
    assert summaries[0] == summaries[1]
    assert summaries[0]["finance.priced"] == 33
