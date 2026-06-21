"""Build and execute a scripted synthetic demo after the frozen evaluation."""
import argparse
import csv
from dataclasses import asdict
from io import BytesIO
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook

from scripts.evaluate import ROOT, MAPPINGS, digest, snapshot, verified_split
from src.calculations import calculate_metrics
from src.candidate_retrieval import LocalEmbedder, retrieve_candidates
from src.column_mapper import apply_mapping
from src.loader import load_raw
from src.reconciliation import ConflictError, ReviewAction, SnapshotMismatch, apply_decision, reconcile_exact
from src.report_generator import generate_price_comparison_report


def demonstrate(model_path, output):
    evidence = json.loads((ROOT / "docs/evidence/M06/held-out.json").read_text(encoding="utf-8"))
    if not evidence["ai_value_gate_passed"]:
        raise ValueError("The incremental AI demonstration requires the held-out gate.")
    directory, _ = verified_split("held_out")
    output.mkdir(parents=True, exist_ok=True)
    with (directory / "internal.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    book = Workbook()
    sheet = book.active
    sheet.title = "Catalog"
    for row in rows:
        sheet.append(row)
    book.save(output / "catalog.xlsx")
    book.close()
    (output / "supplier.csv").write_bytes((directory / "supplier.csv").read_bytes())
    internal = apply_mapping(load_raw(BytesIO((output / "catalog.xlsx").read_bytes()), "catalog.xlsx"),
                             MAPPINGS["internal"], "internal")
    supplier = apply_mapping(load_raw(BytesIO((output / "supplier.csv").read_bytes()), "supplier.csv"),
                             MAPPINGS["supplier"], "supplier")
    ledger = reconcile_exact(internal, supplier, sku_namespace="shared")
    lexical = retrieve_candidates(ledger)
    hybrid = retrieve_candidates(ledger, embedder=LocalEmbedder(model_path))
    if hybrid.mode != "hybrid":
        raise ValueError(hybrid.degraded_reason)
    example = evidence["incremental_examples"][0]
    position = int(example["internal_id"].rsplit(":", 1)[1]) + 1
    iid = next(key for key, p in ledger.internal.items() if p.row.source.position == position)
    sid = example["supplier_id"]
    assert sid not in [c.supplier_id for c in lexical.candidates_by_internal_id[iid]]
    selected = next(c for c in hybrid.candidates_by_internal_id[iid] if c.supplier_id == sid)
    blocked = next(c for group in hybrid.blocked_evidence_by_internal_id.values() for c in group)
    try:
        apply_decision(ledger, ReviewAction(ledger.run_id, ledger.revision, "blocked-demo", "accept",
                                           blocked.internal_id, blocked.supplier_id, "Scripted negative probe"))
    except ConflictError:
        pass
    else:
        raise AssertionError("Blocked demo pair accepted.")
    request = ReviewAction(ledger.run_id, ledger.revision, "demo-accept", "accept", iid, sid,
                           "Scripted demo action based on independently reviewed synthetic equivalent label and pack of 4.")
    event = apply_decision(ledger, request)
    approved = snapshot(ledger)
    generate_price_comparison_report(approved, output / "reviewed-demo.xlsx")
    apply_decision(ledger, ReviewAction(ledger.run_id, ledger.revision, "demo-undo", "undo", iid, sid,
                                       "Scripted undo demonstration", event.request.event_id))
    try:
        calculate_metrics(approved)
    except SnapshotMismatch:
        stale_blocked = True
    else:
        raise AssertionError("Stale snapshot remained usable.")
    check = load_workbook(output / "reviewed-demo.xlsx", data_only=False)
    try:
        assert check.sheetnames == ["Summary", "Approved Matches", "Open Items", "Audit Trail"]
        assert check["Approved Matches"].max_row == 3
        assert all(c.data_type != "f" and c.hyperlink is None for s in check for row in s for c in row)
        trace = {"kind": "scripted fixture demonstration; actions do not measure human accuracy or workload",
                 "source_counts": {"internal": len(internal.rows), "supplier": len(supplier.rows)},
                 "catalog_worksheet_row": position, "supplier_csv_record": int(sid.rsplit(":", 1)[1]),
                 "candidate": asdict(selected), "independently_reviewed_label": example["reviewed_label"],
                 "blocked_candidate": asdict(blocked), "approved_pairs": len(approved.pairs),
                 "priced_pairs": len(approved.financially_eligible_pairs), "stale_snapshot_rejected": stale_blocked,
                 "snapshot_digest": approved.digest, "workbook_sha256": digest(output / "reviewed-demo.xlsx"),
                 "workbook_pair_trace": [dict(zip(next(check["Approved Matches"].values), row))
                                         for row in list(check["Approved Matches"].values)[1:]]}
    finally:
        check.close()
    (output / "trace.json").write_text(json.dumps(trace, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: trace[k] for k in ("source_counts", "catalog_worksheet_row", "supplier_csv_record",
                                          "approved_pairs", "priced_pairs", "stale_snapshot_rejected")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs/evidence/M06/demo")
    args = parser.parse_args()
    demonstrate(args.model_path, args.output_dir)
