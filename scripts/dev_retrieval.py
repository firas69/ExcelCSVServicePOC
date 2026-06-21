"""Reproduce development-only retrieval measurements with a local M01 model."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import time
from importlib.metadata import version

from src.candidate_retrieval import LocalEmbedder, MatchConfig, VectorCache, retrieve_candidates
from src.column_mapper import apply_mapping
from src.config import RunDeclaration, Thresholds
from src.loader import load_raw
from src.reconciliation import reconcile_exact, freeze_approved

ROOT = Path(__file__).resolve().parents[1]


def run_trial(model_path):
    directory = ROOT / "data/evaluation/dev"
    mappings = {
        "internal": dict(zip(["Référence", "Désignation", "Coût actuel", "Prix de vente", "Devise", "Unité de prix", "Modèle"],
                             ["sku", "product_name", "old_cost", "selling_price", "currency", "price_unit", "model"])),
        "supplier": dict(zip(["Item code", "Description", "Quoted cost", "Currency", "Quote unit", "Model"],
                             ["sku", "product_name", "new_cost", "currency", "price_unit", "model"])),
    }
    tables = [apply_mapping(load_raw(BytesIO((directory / f"{side}.csv").read_bytes()), f"{side}.csv"),
                            mappings[side], side) for side in mappings]
    labels = [json.loads(line) for line in (directory / "ground_truth.jsonl").read_text().splitlines()]
    truth = {(r["internal_id"], r["supplier_id"]) for r in labels
             if r["case"] != "exact" and r["identity_label"] == "equivalent"}
    negatives = {(r["internal_id"], r["supplier_id"]) for r in labels if r["identity_label"] == "non_equivalent"}
    ledger = reconcile_exact(*tables, sku_namespace="shared")
    snapshot = freeze_approved(ledger, RunDeclaration("USD", "exclusive", "each"), Thresholds())
    output = {"date_utc": datetime.now(timezone.utc).isoformat(), "platform": platform.platform(),
              "python": platform.python_version(), "benchmark": "controlled synthetic development",
              "config": asdict(MatchConfig()), "exact_accepted": len(snapshot.pairs),
              "eligible_cross_id_denominator": len(truth), "source_hashes": [t.raw.sha256 for t in tables],
              "manifest_sha256": sha256((directory / "manifest.json").read_bytes()).hexdigest(),
              "labels_sha256": sha256((directory / "ground_truth.jsonl").read_bytes()).hexdigest()}
    encoder, cache = LocalEmbedder(model_path), VectorCache()
    hits = {}
    for name, model in (("lexical", None), ("hybrid_cold", encoder), ("hybrid_warm", encoder)):
        start = time.perf_counter()
        result = retrieve_candidates(ledger, embedder=model, cache=cache)
        elapsed = time.perf_counter() - start
        shown = {(c.internal_id, c.supplier_id) for group in result.candidates_by_internal_id.values() for c in group}
        union = [c for group in result.union_by_internal_id.values() for c in group]
        hits[name] = shown & truth
        output[name] = {"seconds": elapsed, "mode": result.mode, "degraded_reason": result.degraded_reason,
                        "model_revision": result.model_revision, "true_hits": len(hits[name]),
                        "recall_at_3": len(hits[name]) / len(truth), "proposals": len(shown),
                        "labeled_hard_negatives_proposed": len(shown & negatives),
                        "hard_negatives_blocked_in_union": sum((c.internal_id, c.supplier_id) in negatives and bool(c.conflicts) for c in union),
                        "lexical_top10_true_hits": sum((c.internal_id, c.supplier_id) in truth and c.lexical_top10 for c in union),
                        "semantic_top10_true_hits": sum((c.internal_id, c.supplier_id) in truth and c.semantic_top10 for c in union),
                        "candidates": [asdict(c) for group in result.candidates_by_internal_id.values() for c in group]}
    output["hybrid_added"] = sorted(hits["hybrid_cold"] - hits["lexical"])
    output["hybrid_lost"] = sorted(hits["lexical"] - hits["hybrid_cold"])
    output["packages"] = {name: version(name) for name in ("numpy", "RapidFuzz", "sentence-transformers", "torch")}
    import psutil
    memory = psutil.Process().memory_info()
    output["peak_process_rss_bytes"] = getattr(memory, "peak_wset", memory.rss)
    assert len(freeze_approved(ledger, RunDeclaration("USD", "exclusive", "each"), Thresholds()).pairs) == len(snapshot.pairs)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_trial(args.model_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in {"lexical", "hybrid_cold", "hybrid_warm"}}, indent=2))
    for name in ("lexical", "hybrid_cold", "hybrid_warm"):
        print(name, {k: v for k, v in result[name].items() if k != "candidates"})
