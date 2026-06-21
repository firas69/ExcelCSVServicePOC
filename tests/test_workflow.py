from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def checkbox(at, label):
    return next(w for w in at.checkbox if w.label.startswith(label))


def start():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    catalog = b"SKU,Product Name,Current Cost,Selling Price\nA,SSD 1 TB,10,20\n"
    supplier = b"Supplier SKU,Product Name,New Cost\nA,SSD 2 TB,12\nB,SSD 1000 GB,11\nC,SSD 1 TB,13\nD,SSD 1 TB,14\nE,SSD 1 TB,15\n"
    for widget, name, content in zip(at.file_uploader, ("catalog.csv", "supplier.csv"), (catalog, supplier)):
        widget.set_value((name, content, "text/csv"))
    at.run()
    at.checkbox(key="common_namespace").check().run()
    checkbox(at, "I confirm both").check().run()
    at.checkbox(key="use_model").uncheck().run()
    checkbox(at, "I confirm tax-exclusive").check().run()
    at.button(key="start").click().run()
    assert not at.exception
    return at


def act(at, kind, index=0):
    reasons = [w for w in at.text_input if w.label == "Decision reason"]
    reasons[index].set_value("Checked model and capacity").run()
    next(w for i, w in enumerate([w for w in at.button if w.label == kind]) if i == index).click().run()
    assert not at.exception


def generate(at):
    at.radio(key="stage").set_value("Results and export").run()
    at.button(key="generate").click().run()
    assert not at.exception
    return at.session_state["report"][2]


def test_review_reject_refill_alternative_undo_and_download():
    at = start()
    assert any("Lexical fallback" in w.value for w in at.warning)
    assert len([w for w in at.button if w.label == "Accept"]) == 3
    assert all(w.disabled for w in at.button if w.label == "Accept")
    first = at.session_state["retrieval"]
    iid = next(iter(first.candidates_by_internal_id))
    rejected = first.candidates_by_internal_id[iid][0].supplier_id
    assert first.blocked_evidence_by_internal_id[iid][0].conflicts == ("conflicting_capacity",)
    act(at, "Reject")
    choices = at.session_state["retrieval"].candidates_by_internal_id[iid]
    assert len(choices) == 3 and rejected not in [c.supplier_id for c in choices]
    chosen = choices[1].supplier_id
    act(at, "Accept", 1)
    assert at.session_state["ledger"].review_state()[1][chosen] == "approved_identity"
    payload = generate(at)
    book = load_workbook(BytesIO(payload))
    assert book.sheetnames == ["Summary", "Approved Matches", "Open Items", "Audit Trail"]
    assert book["Approved Matches"].max_row == 2
    assert all(c.data_type != "f" and c.hyperlink is None for sheet in book for row in sheet for c in row)
    book.close()
    at.radio(key="stage").set_value("Review").run()
    undo = next(w for w in at.selectbox if w.label == "Decision to undo")
    # Active history contains reject then accept. Undo the accept first.
    undo.select_index(1).run()
    next(w for w in at.text_input if w.label == "Undo reason").set_value("Reconsider alternative").run()
    next(w for w in at.button if w.label == "Undo decision").click().run()
    assert "report" not in at.session_state
    assert at.session_state["ledger"].review_state()[1][chosen] != "approved_identity"
    assert not at.exception


def test_mapping_source_and_finance_invalidation():
    at = start()
    act(at, "Accept")
    generate(at)
    run_id = at.session_state["ledger"].run_id
    at.text_input(key="currency").set_value("EUR").run()
    assert "report" not in at.session_state and not at.get("download_button")
    assert at.session_state["ledger"].run_id == run_id
    checkbox(at, "I confirm tax-exclusive").check().run()
    generate(at)
    assert at.metric[1].value == "1"
    # A source mapping change creates a new run and requires confirmation again.
    name_mapping = next(w for w in at.selectbox if w.label == "Supplier SKU")
    name_mapping.set_value("(ignore)").run()
    assert at.session_state["ledger"].run_id != run_id
    assert "report" not in at.session_state and "vectors" not in at.session_state
    assert not checkbox(at, "I confirm both").value
    old_id = at.session_state["ledger"].run_id
    at.file_uploader[1].set_value(("updated.csv", b"Supplier SKU,Product Name,New Cost\nZ,SSD 1 TB,16\n", "text/csv")).run()
    assert at.session_state["ledger"].run_id != old_id
    assert not at.exception


def test_confirmation_withdrawal_and_stale_action():
    at = start()
    old = at.session_state["retrieval"]
    ledger = at.session_state["ledger"]
    # Simulate a concurrent decision after the buttons were rendered.
    from src.reconciliation import ReviewAction, apply_decision
    c = next(iter(old.candidates_by_internal_id.values()))[0]
    reason = next(w for w in at.text_input if w.label == "Decision reason")
    reason.set_value("Review").run()
    apply_decision(ledger, ReviewAction(ledger.run_id, ledger.revision, "external", "reject",
                                       c.internal_id, c.supplier_id, "Concurrent reviewer"))
    next(w for w in at.button if w.label == "Accept").click().run()
    assert any("stale" in w.value.lower() for w in at.error)
    assert not any(v == "approved_identity" for v in ledger.review_state()[1].values())
    checkbox(at, "I confirm both").uncheck().run()
    assert "started" not in at.session_state and "report" not in at.session_state
    assert not at.exception
