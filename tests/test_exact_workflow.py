from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from src.config import SAMPLE_INPUT_DIR


def test_app_mixed_upload_export_and_stale_bytes():
    app = Path(__file__).resolve().parents[1] / "app.py"
    at = AppTest.from_file(str(app), default_timeout=30).run()
    files = [("current_catalog.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
             ("supplier_price_update.csv","text/csv")]
    for widget, (name, mime) in zip(at.file_uploader, files):
        widget.set_value((name, (SAMPLE_INPUT_DIR/name).read_bytes(), mime))
    at.run()
    at.checkbox(key="common_namespace").check().run()
    next(w for w in at.checkbox if w.label == "I confirm both column mappings").check().run()
    at.checkbox(key="use_model").uncheck().run()
    next(w for w in at.checkbox if w.label.startswith("I confirm tax-exclusive")).check().run()
    at.button(key="start").click().run()
    at.radio(key="stage").set_value("Results and export").run()
    at.button(key="generate").click().run()
    assert not at.error and not at.exception
    assert [m.value for m in at.metric] == ["33", "33", "14"]
    assert len(at.get("download_button")) == 1
    digest, _, payload = at.session_state["report"]
    ledger = at.session_state["ledger"]
    book = load_workbook(BytesIO(payload))
    assert all(row[2] != "SKU-1020" for row in book["Approved Matches"].values)
    assert sum(row[3] == "SKU-1020" and row[5] == "invalid" for row in book["Open Items"].values) == 4
    at.slider[0].set_value(25).run()
    assert not at.get("download_button") and "report" not in at.session_state
    assert at.session_state["ledger"].run_id == ledger.run_id
    at.button(key="generate").click().run()
    assert at.session_state["report"][0] != digest
    at.checkbox(key="common_namespace").uncheck().run()
    assert at.session_state["ledger"].run_id != ledger.run_id
    assert not at.get("download_button")
    assert not at.exception
