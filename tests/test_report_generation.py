from dataclasses import replace
from decimal import Decimal
from io import BytesIO

import pandas as pd
import pytest
from openpyxl import load_workbook

from src.calculations import calculate_metrics
from src.config import SAMPLE_INPUT_DIR
from src.reconciliation import ReviewAction, apply_decision
from src.report_generator import (HEADERS, ExportError, generate_price_comparison_report,
                                  prepare_report_data, write_excel_report)
from src.sample_data_generator import generate_sample_files, sample_snapshot


def records(sheet):
    header, *rows = sheet.values
    return [dict(zip(header, values, strict=True)) for values in rows]


def assert_sample(book):
    assert book.sheetnames == list(HEADERS)
    approved = records(book["Approved Matches"])
    assert len(approved) == 33 and all(r["Catalog SKU"] != "SKU-1020" for r in approved)
    opened = records(book["Open Items"])
    affected = [r for r in opened if r["SKU"] == "SKU-1020"]
    assert len(affected) == 4 and all(r["Disposition"] == "invalid" for r in affected)
    assert {r["Source position"] for r in affected} == {18, 19, 20, 21}
    assert len(opened) == 20 and len(records(book["Audit Trail"])) == 33
    assert len([p for p in approved if p["Risk rank"]]) == 14


def test_report_and_sample_generator_share_safe_export(tmp_path):
    s = sample_snapshot(SAMPLE_INPUT_DIR/"current_catalog.csv", SAMPLE_INPUT_DIR/"supplier_price_update.csv")
    target = BytesIO()
    data = generate_price_comparison_report(s, target)
    assert data.digest == s.digest
    assert_sample(load_workbook(target))
    path = generate_sample_files(tmp_path)
    assert_sample(load_workbook(path))


def test_current_snapshot_only_and_atomic_failure(make_run, freeze, tmp_path):
    snapshot = freeze(make_run())
    target = tmp_path / "report.xlsx"
    write_excel_report(snapshot, target)
    original = target.read_bytes()
    for bad in (pd.DataFrame(), replace(snapshot, digest="wrong")):
        for entry, args in [(calculate_metrics, (bad,)), (prepare_report_data,(bad,)),
                            (write_excel_report,(bad,target)), (generate_price_comparison_report,(bad,target))]:
            with pytest.raises((ValueError,TypeError)):
                entry(*args)
    huge = freeze(make_run([{"old_cost":"1000000000000001.01"}]))
    with pytest.raises(ExportError):
        generate_price_comparison_report(huge, target)
    assert target.read_bytes() == original


def test_all_sheets_literal_text_and_typed_numbers(make_run, freeze):
    run = make_run([{"product_name":"  =literal", "old_cost":"1.005", "sku":"A"}, {"sku":"@open"}],
                   [{"sku":"B","product_name":"+name", "new_cost":"2.345"}], namespace="@namespace")
    iid, _ = run.internal
    sid, = run.supplier
    run.set_proposals([(iid,sid)],run_id=run.run_id,expected_revision=0)
    apply_decision(run,ReviewAction(run.run_id,run.revision,"e1","accept",iid,sid,"\t-example reason"))
    out = BytesIO()
    result = write_excel_report(freeze(run),out)
    book = load_workbook(out, data_only=False)
    for sheet in book:
        assert any(c.data_type == "s" and str(c.value).startswith("'") for row in sheet for c in row)
        assert all(c.data_type != "f" and not c.hyperlink for row in sheet for c in row)
    r, = records(book["Approved Matches"])
    assert r["Old cost"] == 1.01 and r["New cost"] == 2.35 and r["Cost difference"] == 1.34
    assert r["Currency"] == "USD" and 'USD' in book["Approved Matches"]["K2"].number_format
    ids = {f.fact_id for f in result.facts}
    assert all(set(s.fact_ids) <= ids for s in result.statements)


def test_unpriced_approved_pair_has_blank_metrics_and_no_risk_rank(make_run, freeze):
    s = freeze(make_run(supplier=[{"currency":"EUR"}]))
    out = BytesIO()
    write_excel_report(s,out)
    r, = records(load_workbook(out)["Approved Matches"])
    assert r["Finance eligible"] is False and "currency" in r["Basis issues"]
    assert all(r[key] is None for key in ("Old cost","New cost","Old margin %","Cost difference","Risk rank"))


def test_report_rank_is_deterministic(make_run, freeze):
    s = freeze(make_run([{"sku":"A"},{"sku":"B"}],[{"new_cost":"19"},{"sku":"B","new_cost":"21"}]))
    data = prepare_report_data(s)
    rows = [dict(zip(HEADERS["Approved Matches"],r)) for r in data.sheets["Approved Matches"]]
    assert {r["Catalog SKU"]:r["Risk rank"] for r in rows} == {"A":2,"B":1}
