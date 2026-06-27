"""Three-stage SupplierIQ review with session-owned state and current exports."""
from dataclasses import asdict
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pandas as pd
import streamlit as st
from openpyxl import load_workbook

from src.candidate_retrieval import LocalEmbedder, VectorCache, retrieve_candidates
from src.column_mapper import apply_mapping, suggest_columns
from src.config import ImportProfile, OPTIONAL_FIELDS, REQUIRED_FIELDS, RunDeclaration, Thresholds
from src.loader import load_raw
from src.reconciliation import ReviewAction, apply_decision, freeze_approved, reconcile_exact
from src.report_generator import RATIOS, generate_price_comparison_report

STAGES = ("Upload and map", "Review", "Results and export")
CONFLICT_MESSAGES = {
    "conflicting_capacity": "The catalog and supplier list different capacities.",
    "conflicting_pack_quantity": "The packs contain different quantities.",
    "conflicting_brand": "The brands differ.",
    "conflicting_model": "The model numbers differ.",
    "conflicting_manufacturer_ref": "The manufacturer references differ.",
}


def _reset_run():
    ledger = st.session_state.pop("ledger", None)
    if ledger is not None:
        ledger.close()
    for key in ("identity_key", "report", "retrieval", "vectors", "started", "decision_error"):
        st.session_state.pop(key, None)


def _mapped(upload, side):
    with st.expander(f"{side.title()} import and mapping"):
        if upload.name.lower().endswith(".xlsx"):
            sheet = st.text_input("Worksheet name (blank selects first)", key=f"{side}-sheet") or None
        else:
            sheet = None
        decimal = st.selectbox("Decimal profile", ("dot_decimal", "comma_decimal"), key=f"{side}-decimal")
        delimiter = st.selectbox("CSV delimiter", (",", ";", "\t"), key=f"{side}-delimiter")
        encoding = st.selectbox("CSV encoding", ("utf-8-sig", "utf-8", "cp1252"), key=f"{side}-encoding")
        raw = load_raw(upload, upload.name, sheet, profile=ImportProfile(decimal, delimiter, encoding))
        st.caption(f"{len(raw.rows)} source rows · {len(raw.headers)} columns")
        options = ("(ignore)",) + REQUIRED_FIELDS[side] + OPTIONAL_FIELDS[side]
        mapping = {}
        for number, suggestion in enumerate(suggest_columns(raw, side)):
            target = suggestion.target_field or "(ignore)"
            choice = st.selectbox(suggestion.source_header, options, index=options.index(target),
                                  key=f"{side}-{raw.sha256}-{raw.sheet}-{decimal}-{delimiter}-{encoding}-{number}",
                                  help=f"{suggestion.method} suggestion · {suggestion.status}")
            if choice != "(ignore)":
                mapping[suggestion.source_header] = choice
        return apply_mapping(raw, mapping, side)


def _start():
    st.session_state.started = True
    st.session_state.stage = "Review"


def _decide(request):
    """Use the revision rendered with the button, before Streamlit reruns the script."""
    st.session_state.pop("report", None)
    try:
        apply_decision(st.session_state.ledger, request)
    except ValueError as error:
        message = str(error)
        if message == "Run or ledger revision is stale.":
            message = "This choice is stale. Review the current suggestions and try again."
        st.session_state.decision_error = " ".join(
            CONFLICT_MESSAGES.get(part, part) for part in message.split(", ")
        ) if message.startswith("conflicting_") else message
    st.session_state.pop("retrieval", None)


def _product_evidence(product, side):
    st.text(f"{side} row {product.row.source.position} · SKU {product.row.fields.get('sku') or '(missing)'}")
    st.text(str(product.row.fields["product_name"]))
    with st.expander("Technical details"):
        st.json(dict(product.row.fields))
        table = next(t for t in st.session_state.ledger.tables if t.side == side.lower())
        st.dataframe([{"Source column": header, "Original value": str(cell.value), "Cell type": cell.kind}
                      for header, cell in zip(table.raw.headers, product.row.source.cells)], hide_index=True)
        st.dataframe([asdict(e) for e in product.attributes.evidence], hide_index=True)
        st.caption(f"Inferred family · {product.attributes.family or '(unknown)'}")


def _review(ledger):
    result = st.session_state.get("retrieval")
    if result is None or result.revision != ledger.revision:
        with st.spinner("Finding candidate products…"):
            try:
                encoder = None
                if st.session_state.use_model:
                    if "encoder" not in st.session_state:
                        st.session_state.encoder = LocalEmbedder(Path(__file__).parent / ".venv/model-e8f8c21")
                    encoder = st.session_state.encoder
                if "vectors" not in st.session_state:
                    st.session_state.vectors = VectorCache()
                result = retrieve_candidates(ledger, embedder=encoder, cache=st.session_state.vectors)
                st.session_state.retrieval = result
            except ValueError as error:
                st.error(str(error))
                return
    if result.mode == "hybrid":
        st.success("Suggestions use wording and the local language model.")
    else:
        st.warning("Suggestions use wording only. The local language model is off or unavailable.")
    st.caption("Scores rank suggestions. Inspect source evidence and model, capacity and pack differences before accepting.")
    st.caption("Translated descriptions can have different inferred families. Model differences may require your judgment.")
    revision, dispositions, history, active = ledger.review_state()
    cols = st.columns(3)
    cols[0].metric("Approved matches", sum(dispositions[k] == "approved_identity" for k in ledger.internal))
    cols[1].metric("Proposed pairs", sum(len(group) for group in result.candidates_by_internal_id.values()))
    cols[2].metric("Invalid source rows", sum(v == "invalid" for v in dispositions.values()))
    ids = list(result.candidates_by_internal_id)
    if ids:
        iid = st.selectbox("Catalog product to review", ids,
                          format_func=lambda key: f"Row {ledger.internal[key].row.source.position} · {ledger.internal[key].row.fields['product_name']}",
                          key=f"review-product-{ledger.run_id}-{revision}")
        _product_evidence(ledger.internal[iid], "Internal")
        if result.ambiguous_by_internal_id[iid]:
            st.info("Close scores between the leading alternatives.")
        choices = result.candidates_by_internal_id[iid]
        if not choices:
            st.info("No eligible alternatives for this product.")
        for candidate in choices:
            sid = candidate.supplier_id
            with st.container(border=True):
                _product_evidence(ledger.supplier[sid], "Supplier")
                cosine = "unavailable" if candidate.cosine_score is None else f"{candidate.cosine_score:.3f}"
                st.text(f"Rank {candidate.shown_rank} · score {candidate.rank_score:.3f} · lexical {candidate.lexical_score:.3f} · cosine similarity {cosine}")
                st.caption(f"Lexical top ten {candidate.lexical_top10} · semantic top ten {candidate.semantic_top10}")
                key = f"{ledger.run_id}-{revision}-{iid}-{sid}"
                reason = st.text_input("Decision reason", key=f"reason-{key}", max_chars=4096)
                for column, action in zip(st.columns(2), ("accept", "reject")):
                    request = ReviewAction(ledger.run_id, revision, uuid4().hex, action, iid, sid, reason)
                    column.button(action.title(), key=f"{action}-{key}", disabled=not reason.strip(),
                                  on_click=_decide, args=(request,))
        for candidate in result.blocked_evidence_by_internal_id[iid]:
            with st.expander(f"Blocked supplier row {ledger.supplier[candidate.supplier_id].row.source.position}"):
                st.error(" ".join(CONFLICT_MESSAGES[code] for code in candidate.conflicts))
                st.caption(f"Catalog product: {ledger.internal[iid].row.fields['product_name']}")
                _product_evidence(ledger.supplier[candidate.supplier_id], "Supplier")
                st.text(f"Rank score {candidate.rank_score:.3f} · lexical {candidate.lexical_score:.3f}")
    else:
        st.info("No unmatched catalog products remain available for retrieval.")
    with st.expander("Decision history and undo"):
        st.dataframe([{"Action": e.request.action, "Internal row": ledger.internal[e.request.internal_id].row.source.position,
                       "Supplier row": ledger.supplier[e.request.supplier_id].row.source.position,
                       "Reason": e.request.reason, "Change number": e.new_revision, "Time UTC": e.timestamp_utc}
                      for e in history], hide_index=True)
        if active:
            event_id = st.selectbox("Decision to undo", [e.request.event_id for e in active],
                                    format_func=lambda key: next(f"{e.request.action} · catalog row {ledger.internal[e.request.internal_id].row.source.position} · change {e.new_revision}" for e in active if e.request.event_id == key),
                                    key=f"undo-event-{ledger.run_id}-{revision}")
            target = next(e for e in active if e.request.event_id == event_id)
            reason = st.text_input("Undo reason", key=f"undo-reason-{ledger.run_id}-{revision}", max_chars=4096)
            request = ReviewAction(ledger.run_id, revision, uuid4().hex, "undo", target.request.internal_id,
                                   target.request.supplier_id, reason, event_id)
            st.button("Undo decision", disabled=not reason.strip(), on_click=_decide, args=(request,))
    _dispositions(ledger)


def _dispositions(ledger):
    _, dispositions, _, _ = ledger.review_state()
    labels = {"approved_identity": "Approved match", "pending_review": "Awaiting review",
              "unpaired_in_run": "No match", "invalid": "Needs correction"}
    with st.expander("Status of each source row"):
        for side, products in (("Internal", ledger.internal), ("Supplier", ledger.supplier)):
            st.text(f"{side} · {len(products)} source rows")
            st.dataframe([{"Row": p.row.source.position, "Product": p.row.fields["product_name"],
                           "Status": labels[dispositions[key]], "Issues": ", ".join(p.issues).replace("_", " ")}
                          for key, p in products.items()], hide_index=True)


def _results(snapshot):
    cached = st.session_state.get("report")
    if st.button("Generate report", type="primary", key="generate"):
        output = BytesIO()
        result = generate_price_comparison_report(snapshot, output)
        cached = (snapshot.digest, result, output.getvalue())
        st.session_state.report = cached
    _dispositions(snapshot.owner)
    if not snapshot.financially_eligible_pairs:
        st.info("No approved matches have comparable prices yet. Check the matches, currency and price unit.")
    if cached is None:
        st.info("Generate a workbook from the current approvals and pricing settings.")
        return
    _, report, payload = cached
    counts = {f.fact_id: f.value for f in report.facts}
    for col, label, key in zip(st.columns(3), ("Approved matches", "Comparable prices", "Flagged pairs"),
                               ("identity.approved", "finance.priced", "risk.flagged")):
        col.metric(label, counts[key])
    st.caption(f"Report version {snapshot.revision} · {snapshot.declaration.currency}, {snapshot.declaration.price_unit}, tax-exclusive")
    for statement in report.statements:
        st.text(statement.text)
    book = load_workbook(BytesIO(payload), read_only=True, data_only=True)
    try:
        for name in ("Approved Matches", "Open Items"):
            st.subheader(name)
            records = iter(book[name].values)
            frame = pd.DataFrame(records, columns=next(records))
            for col in RATIOS & set(frame.columns):
                frame[col] = frame[col].map(lambda v: f"{v:.1%}" if pd.notna(v) else "")
            st.dataframe(frame, hide_index=True)
    finally:
        book.close()
    st.download_button("Download current workbook", payload, "price_comparison_report.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def main():
    st.set_page_config(page_title="SupplierIQ", layout="wide")
    st.title("SupplierIQ")
    st.caption("Review supplier products and export approved price comparisons. Decisions last for this browser session.")
    stage = st.radio("Workflow", STAGES, horizontal=True, key="stage")
    with st.sidebar:
        st.subheader("Sources and settings")
        internal_file = st.file_uploader("Current catalog", type=["csv", "xlsx"])
        supplier_file = st.file_uploader("Supplier update", type=["csv", "xlsx"])
        if internal_file is None or supplier_file is None:
            _reset_run()
            st.info("Upload a catalog and a supplier update.")
            return
        try:
            internal = _mapped(internal_file, "internal")
            supplier = _mapped(supplier_file, "supplier")
            common = st.checkbox("Both files use the same SKU namespace", key="common_namespace")
            namespace = "shared" if common else "not_comparable"
            key = tuple((t.raw.sha256, t.raw.sheet, t.mapping_version) for t in (internal, supplier)) + (namespace,)
            if st.session_state.get("identity_key") != key:
                _reset_run()
                st.session_state.ledger = reconcile_exact(internal, supplier, sku_namespace=namespace)
                st.session_state.identity_key = key
        except (ValueError, OSError) as error:
            _reset_run()
            st.error(str(error))
            return
        ledger = st.session_state.ledger
        confirmed = st.checkbox("I confirm both column mappings", key=f"mapping-confirmed-{ledger.run_id}")
        use_model = st.checkbox("Use local semantic model", value=True, key="use_model")
        if st.session_state.get("last_model_mode") != use_model:
            st.session_state.pop("retrieval", None)
            st.session_state.pop("report", None)
            st.session_state.last_model_mode = use_model
        currency = st.text_input("Run currency (ISO code)", value="USD", key="currency").strip().upper()
        unit = st.text_input("Quote unit (each or pack_of_N)", value="each", key="unit").strip().lower()
        finance_confirmed = st.checkbox("I confirm tax-exclusive prices on the declared quote unit",
                                       key=f"finance-confirmed-{ledger.run_id}-{currency}-{unit}")
        low = st.slider("Low margin threshold (%)", 0, 100, 20)
        high = st.slider("Large cost increase threshold (%)", 0, 100, 15)
        days = st.number_input("Long lead time threshold (days)", min_value=0, value=14)
    if not confirmed:
        st.session_state.pop("report", None)
        st.session_state.pop("started", None)
        ledger.invalidate_finance()
        st.info("Confirm both column mappings to start review.")
        return
    snapshot = None
    if finance_confirmed:
        try:
            snapshot = freeze_approved(ledger, RunDeclaration(currency, "exclusive", unit),
                                       Thresholds(Decimal(low) / 100, Decimal(high) / 100, int(days)))
        except ValueError as error:
            st.error(str(error))
    if snapshot is None:
        ledger.invalidate_finance()
        st.session_state.pop("report", None)
    elif st.session_state.get("report", (None,))[0] != snapshot.digest:
        st.session_state.pop("report", None)
    if "decision_error" in st.session_state:
        st.error(st.session_state.pop("decision_error"))
    if stage == STAGES[0] or not st.session_state.get("started"):
        st.subheader("Confirm sources")
        st.text(f"Catalog · {len(internal.rows)} rows\nSupplier update · {len(supplier.rows)} rows")
        st.button("Run reconciliation", type="primary", on_click=_start, key="start")
    elif stage == STAGES[1]:
        _review(ledger)
        # Retrieval can change revision after the finance snapshot above.
        cached = st.session_state.get("report")
        if cached is not None and ledger.revision != snapshot.revision:
            st.session_state.pop("report", None)
    elif snapshot is None:
        st.info("Confirm a valid currency and tax-exclusive quote unit to generate results.")
    else:
        try:
            _results(snapshot)
        except (ValueError, OSError) as error:
            st.session_state.pop("report", None)
            st.error(str(error))


if __name__ == "__main__":
    main()
