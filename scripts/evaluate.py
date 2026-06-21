"""Freeze configuration, then measure the sealed synthetic held-out benchmark."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import platform
import time

from src.candidate_retrieval import LocalEmbedder, MatchConfig, MODEL, NORMALIZER_VERSION, REVISION, VectorCache, retrieve_candidates
from src.column_mapper import apply_mapping, suggest_columns
from src.config import RunDeclaration, Thresholds
from src.loader import load_raw
from src.matcher import conflicts
from src.reconciliation import ConflictError, ReviewAction, apply_decision, freeze_approved, reconcile_exact
from src.report_generator import generate_price_comparison_report

ROOT = Path(__file__).resolve().parents[1]
MAPPINGS = {
    "internal": dict(zip(["Référence", "Désignation", "Coût actuel", "Prix de vente", "Devise", "Unité de prix", "Modèle"],
                         ["sku", "product_name", "old_cost", "selling_price", "currency", "price_unit", "model"])),
    "supplier": dict(zip(["Item code", "Description", "Quoted cost", "Currency", "Quote unit", "Model"],
                         ["sku", "product_name", "new_cost", "currency", "price_unit", "model"])),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def configuration(model_path):
    sources = [*sorted((ROOT / "src").glob("*.py")), ROOT / "app.py",
               ROOT / "requirements.txt", ROOT / "requirements-ai.txt", Path(__file__)]
    return {"model": MODEL, "revision": REVISION, "normalizer": NORMALIZER_VERSION,
            "match": asdict(MatchConfig()), "rank_weights": [0.5, 0.5], "batch_size": 32,
            "cpu_threads": 4, "max_tokens": 128, "dimensions": 384,
            "mappings": MAPPINGS, "namespace": "shared",
            "declaration": asdict(RunDeclaration("USD", "exclusive", "each")),
            "thresholds": asdict(Thresholds()),
            "source_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): digest(p) for p in sources},
            "model_file_sha256": {str(p.relative_to(model_path)).replace("\\", "/"): digest(p)
                                  for p in sorted(model_path.rglob("*")) if p.is_file()}}


def freeze(path, model_path):
    record = {"frozen_at_utc": datetime.now(timezone.utc).isoformat(),
              "purpose": "Configuration frozen before held-out scoring",
              "configuration": configuration(model_path)}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, default=str)
    return record


def verified_split(split):
    directory = ROOT / "data/evaluation" / split
    seal = json.loads((directory.parent / "SEAL.json").read_text(encoding="utf-8"))
    if digest(directory / "manifest.json") != seal["manifest_sha256"][split]:
        raise ValueError("Manifest differs from the independent review seal.")
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["sha256"].items():
        if digest(directory / name) != expected:
            raise ValueError("Dataset payload differs from its sealed manifest.")
    return directory, manifest


def load_tables(directory):
    return [apply_mapping(load_raw(BytesIO((directory / f"{side}.csv").read_bytes()), f"{side}.csv"),
                          mapping, side) for side, mapping in MAPPINGS.items()]


def snapshot(ledger):
    return freeze_approved(ledger, RunDeclaration("USD", "exclusive", "each"), Thresholds())


def pair_set(result):
    return {(c.internal_id, c.supplier_id) for group in result.candidates_by_internal_id.values() for c in group}


def candidate_measures(result, truth, negatives, unresolved):
    shown = pair_set(result)
    union = [c for group in result.union_by_internal_id.values() for c in group]
    blocked = {(c.internal_id, c.supplier_id) for c in union if c.conflicts}
    display_blocked = {(c.internal_id, c.supplier_id)
                       for group in result.blocked_evidence_by_internal_id.values() for c in group}
    true_hits = shown & truth
    false_hits = shown & negatives
    labeled_resolvable = len(true_hits) + len(false_hits)
    unlabeled = shown - truth - negatives - unresolved
    counts = {iid: len(group) for iid, group in result.candidates_by_internal_id.items()}
    return {"mode": result.mode, "degraded_reason": result.degraded_reason,
            "true_hits": len(true_hits), "cross_id_denominator": len(truth),
            "recall_at_3": len(true_hits) / len(truth) if truth else None,
            "raw_lexical_top10_true_hits": sum((c.internal_id, c.supplier_id) in truth and c.lexical_top10 for c in union),
            "raw_semantic_top10_true_hits": sum((c.internal_id, c.supplier_id) in truth and c.semantic_top10 for c in union),
            "proposals": len(shown), "proposals_per_internal": counts,
            "zero_proposal_internal_rows": sum(n == 0 for n in counts.values()),
            "labeled_negative_proposals": len(false_hits), "unresolvable_proposals": len(shown & unresolved),
            "unlabeled_proposals": len(unlabeled),
            "precision_on_labeled_resolvable_pairs": len(true_hits) / labeled_resolvable if labeled_resolvable else None,
            "overall_precision": None,
            "overall_precision_reason": "Pair labels are partial. Unlabeled proposals have unknown correctness.",
            "hard_negatives_in_union": sum((c.internal_id, c.supplier_id) in negatives for c in union),
            "hard_negatives_blocked_in_union": len(blocked & negatives),
            "hard_negatives_displayed_blocked": len(display_blocked & negatives),
            "hits": sorted(true_hits),
            "candidates": [asdict(c) for group in result.candidates_by_internal_id.values() for c in group],
            "blocked_evidence": [asdict(c) for group in result.blocked_evidence_by_internal_id.values() for c in group]}


def evaluate(freeze_path, model_path, output):
    frozen = json.loads(freeze_path.read_text(encoding="utf-8"))
    current = json.loads(json.dumps(configuration(model_path), default=str))
    if current != frozen["configuration"]:
        raise ValueError("Configuration changed after freeze. Preserve the original evaluation boundary.")
    directory, manifest = verified_split("held_out")
    dev_directory, dev_manifest = verified_split("dev")
    if set(manifest["families"]) & set(dev_manifest["families"]):
        raise ValueError("Product family overlap.")
    tables = load_tables(directory)
    labels = [json.loads(line) for line in (directory / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()]
    equivalents = {(r["internal_id"], r["supplier_id"]) for r in labels if r["identity_label"] == "equivalent"}
    negatives = {(r["internal_id"], r["supplier_id"]) for r in labels if r["identity_label"] == "non_equivalent"}
    unresolved = {(r["internal_id"], r["supplier_id"]) for r in labels if r["identity_label"] == "unresolvable"}
    ledger = reconcile_exact(*tables, sku_namespace="shared")
    exact = snapshot(ledger)
    accepted = {(p.internal.row.row_id, p.supplier.row.row_id) for p in exact.pairs}
    _, _, left_pool, right_pool, _ = ledger.retrieval_pool()
    truth = {(iid, sid) for iid, sid in equivalents if iid in left_pool and sid in right_pool
             and ledger.internal[iid].sku_key != ledger.supplier[sid].sku_key}
    expected_exact = {(r["internal_id"], r["supplier_id"]) for r in labels if r["case"] == "exact"}
    if len(truth) < 30 or len(negatives) < 30:
        raise ValueError("Benchmark does not meet the declared size.")
    data = {"evaluated_at_utc": datetime.now(timezone.utc).isoformat(), "scope": "controlled synthetic held-out benchmark",
            "freeze_sha256": digest(freeze_path), "manifest_sha256": digest(directory / "manifest.json"),
            "payload_sha256": manifest["sha256"], "pool_sizes": [len(left_pool), len(right_pool)],
            "cross_id_denominator": len(truth), "hard_negative_denominator": len(negatives),
            "environment": {"python": platform.python_version(), "platform": platform.platform(),
                            "packages": {p: version(p) for p in ("numpy", "RapidFuzz", "sentence-transformers", "torch", "streamlit")}},
            "exact": {"accepted": len(accepted), "expected_exact": len(expected_exact),
                      "precision": len(accepted & equivalents) / len(accepted) if accepted else None,
                      "recall": len(accepted & expected_exact) / len(expected_exact) if expected_exact else None,
                      "incorrect_accepted_rate": len(accepted - equivalents) / len(accepted) if accepted else None,
                      "cross_id_proposals": 0, "cross_id_recall_at_3": 0,
                      "financially_eligible": len(exact.financially_eligible_pairs)}}
    mapping_results = {}
    for table in tables:
        suggestions = suggest_columns(table.raw, table.side)
        mapping_results[table.side] = {"correct_suggestions": sum(s.target_field == MAPPINGS[table.side][s.source_header] for s in suggestions),
                                      "labeled_headers": len(suggestions),
                                      "confirmed_mapping": dict(table.mapping)}
    data["mapping"] = mapping_results
    encoder, cache = LocalEmbedder(model_path), VectorCache()
    results = {}
    for name, embedder in (("lexical", None), ("hybrid_cold", encoder), ("hybrid_cached", encoder)):
        start = time.perf_counter()
        result = retrieve_candidates(ledger, embedder=embedder, cache=cache)
        elapsed = time.perf_counter() - start
        results[name] = result
        data[name] = candidate_measures(result, truth, negatives, unresolved)
        data[name]["seconds"] = elapsed
        approved = snapshot(ledger)
        assert {(p.internal.row.row_id, p.supplier.row.row_id) for p in approved.pairs} == accepted
        data[name]["hard_conflict_priced_pairs"] = sum(bool(conflicts(p.internal, p.supplier))
                                                     for p in approved.financially_eligible_pairs)
        data[name]["unresolved_valid_internal"] = len(left_pool)
        data[name]["valid_internal_denominator"] = sum(not p.issues for p in ledger.internal.values())
    # Warm encoder measurement with an empty vector cache, distinct from cached retrieval.
    start = time.perf_counter()
    warm = retrieve_candidates(ledger, embedder=encoder, cache=VectorCache())
    data["warm_encoder_and_retrieval_seconds"] = time.perf_counter() - start
    data["repeat_ranking_equal"] = pair_set(warm) == pair_set(results["hybrid_cold"]) == pair_set(results["hybrid_cached"])
    added = pair_set(results["hybrid_cold"]) & truth - pair_set(results["lexical"])
    lost = pair_set(results["lexical"]) & truth - pair_set(results["hybrid_cold"])
    data["added_true_pairs"], data["lost_true_pairs"] = sorted(added), sorted(lost)
    data["incremental_examples"] = []
    for iid, sid in sorted(added):
        candidate = next(c for c in results["hybrid_cold"].candidates_by_internal_id[iid] if c.supplier_id == sid)
        label = next(r for r in labels if (r["internal_id"], r["supplier_id"]) == (iid, sid))
        data["incremental_examples"].append({"internal_id": iid, "supplier_id": sid,
                                            "internal_name": ledger.internal[iid].row.fields["product_name"],
                                            "supplier_name": ledger.supplier[sid].row.fields["product_name"],
                                            "lexical_top10": candidate.lexical_top10, "semantic_top10": candidate.semantic_top10,
                                            "hybrid_rank": candidate.shown_rank, "reviewed_label": label})
    # Probe all parser-known hard negatives through the real decision entry point.
    blocked_attempts = 0
    for iid, sid in sorted(negatives):
        if conflicts(ledger.internal[iid], ledger.supplier[sid]):
            try:
                apply_decision(ledger, ReviewAction(ledger.run_id, ledger.revision, f"probe-{blocked_attempts}",
                                                   "accept", iid, sid, "Negative acceptance regression probe"))
            except ConflictError:
                blocked_attempts += 1
            else:
                raise AssertionError("Hard-conflict acceptance succeeded.")
    data["hard_conflict_acceptance_attempts_rejected"] = blocked_attempts
    data["unrecognized_labeled_negatives"] = sorted((iid, sid) for iid, sid in negatives
                                                    if not conflicts(ledger.internal[iid], ledger.supplier[sid]))
    import psutil
    memory = psutil.Process().memory_info()
    data["peak_process_rss_bytes"] = getattr(memory, "peak_wset", memory.rss)
    data["ai_value_gate_passed"] = bool(added) and len(added) > len(lost) and results["hybrid_cold"].mode == "hybrid" and all(
        data[n]["hard_conflict_priced_pairs"] == 0 for n in results)
    output.parent.mkdir(parents=True, exist_ok=True)
    generate_price_comparison_report(snapshot(ledger), output.parent / "evaluation-exact-approved.xlsx")
    output.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["freeze", "score"])
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.operation == "freeze":
        freeze(args.freeze, args.model_path)
        print("Recorded configuration freeze.")
    else:
        if args.output is None:
            parser.error("score requires --output")
        report = evaluate(args.freeze, args.model_path, args.output)
        print(json.dumps({k: report[k] for k in ("cross_id_denominator", "hard_negative_denominator",
              "pool_sizes", "added_true_pairs", "lost_true_pairs", "ai_value_gate_passed",
              "hard_conflict_acceptance_attempts_rejected", "peak_process_rss_bytes")}, indent=2))
        for mode in ("lexical", "hybrid_cold", "hybrid_cached"):
            print(mode, {k: report[mode][k] for k in ("true_hits", "proposals", "labeled_negative_proposals", "seconds")})
