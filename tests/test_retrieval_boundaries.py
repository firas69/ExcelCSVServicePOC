import pytest

from src.candidate_retrieval import LocalEmbedder, retrieve_candidates
from src.reconciliation import ConflictError
from test_candidate_retrieval import Encoder, decide


def test_full_pool_and_double_assignment(make_run):
    run = make_run([{"sku": str(n)} for n in range(500)],
                   [{"sku": "S" + str(n)} for n in range(500)])
    result = retrieve_candidates(run, embedder=Encoder())
    assert len(result.candidates_by_internal_id) == 500
    groups = list(result.candidates_by_internal_id.values())
    assert all(len(group) == 3 for group in groups)
    decide(run, groups[0][0], "accept")
    with pytest.raises(ConflictError):
        decide(run, groups[1][0], "accept")
    refreshed = retrieve_candidates(run)
    assert all(c.supplier_id != groups[0][0].supplier_id
               for group in refreshed.candidates_by_internal_id.values() for c in group)


def test_missing_local_model(make_run, tmp_path):
    pytest.importorskip("sentence_transformers")
    result = retrieve_candidates(make_run(supplier=[{"sku": "B"}]), embedder=LocalEmbedder(tmp_path))
    assert result.mode == "lexical_fallback"
    assert result.degraded_reason.startswith("semantic_failure_")
