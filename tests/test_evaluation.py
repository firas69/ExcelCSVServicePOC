from types import SimpleNamespace

import pytest

from scripts.evaluate import candidate_measures, evaluate
from src.candidate_retrieval import Candidate


def candidate(sid, blocked=False):
    return Candidate("i", sid, 0.6, 0.7, 0.725, True, True, 1, "blocked" if blocked else "eligible",
                     (), ("conflicting_capacity",) if blocked else ())


def test_partial_labels_do_not_become_false_positives():
    candidates = [candidate(s) for s in ("true", "false", "unknown")]
    blocked = candidate("bad", True)
    result = SimpleNamespace(mode="hybrid", degraded_reason=None,
                             candidates_by_internal_id={"i": candidates, "empty": ()},
                             union_by_internal_id={"i": candidates + [blocked]},
                             blocked_evidence_by_internal_id={"i": [blocked]})
    metrics = candidate_measures(result, {("i", "true"), ("j", "missed")},
                                {("i", "false"), ("i", "bad")}, set())
    assert metrics["recall_at_3"] == 0.5
    assert metrics["precision_on_labeled_resolvable_pairs"] == 0.5
    assert metrics["overall_precision"] is None
    assert metrics["unlabeled_proposals"] == 1
    assert metrics["hard_negatives_blocked_in_union"] == 1
    assert metrics["zero_proposal_internal_rows"] == 1


def test_freeze_drift_fails_before_dataset_read(tmp_path, monkeypatch):
    import scripts.evaluate as module
    record = tmp_path / "freeze.json"
    record.write_text('{"configuration": {"version": 1}}')
    monkeypatch.setattr(module, "configuration", lambda _: {"version": 2})
    monkeypatch.setattr(module, "verified_split", lambda _: pytest.fail("Read labels after configuration drift"))
    with pytest.raises(ValueError, match="Configuration changed"):
        evaluate(record, tmp_path, tmp_path / "result.json")


def test_saved_gate_and_denominators_are_recomputable():
    import json
    from scripts.evaluate import ROOT
    data = json.loads((ROOT / "docs/evidence/M06/held-out.json").read_text())
    lexical = set(map(tuple, data["lexical"]["hits"]))
    hybrid = set(map(tuple, data["hybrid_cold"]["hits"]))
    assert set(map(tuple, data["added_true_pairs"])) == hybrid - lexical
    assert set(map(tuple, data["lost_true_pairs"])) == lexical - hybrid
    for mode in ("lexical", "hybrid_cold"):
        measure = data[mode]
        assert measure["true_hits"] == len(measure["hits"])
        assert measure["recall_at_3"] == len(measure["hits"]) / data["cross_id_denominator"]
        assert measure["proposals"] == sum(measure["proposals_per_internal"].values())
    assert data["ai_value_gate_passed"] == (
        bool(hybrid - lexical) and len(hybrid - lexical) > len(lexical - hybrid)
        and data["hybrid_cold"]["mode"] == "hybrid"
        and all(data[m]["hard_conflict_priced_pairs"] == 0 for m in ("lexical", "hybrid_cold", "hybrid_cached")))
