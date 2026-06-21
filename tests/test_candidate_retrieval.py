from uuid import uuid4

import numpy as np
import pytest

from src.candidate_retrieval import REVISION, VectorCache, normalized_text, retrieve_candidates
from src.reconciliation import ConflictError, ReviewAction, apply_decision


class Encoder:
    revision = REVISION

    def __init__(self, transform=None):
        self.calls = 0
        self.transform = transform

    def encode(self, texts):
        self.calls += 1
        vectors = np.zeros((len(texts), 384))
        vectors[:, 0] = 1
        return self.transform(texts, vectors) if self.transform else vectors


def decide(run, candidate, kind, target=None):
    return apply_decision(run, ReviewAction(run.run_id, run.revision, uuid4().hex, kind,
                          candidate.internal_id, candidate.supplier_id, "Checked evidence", target))


def test_gates_ownership_and_revision(make_run, freeze):
    run = make_run([{"product_name": "SSD 1 TB"}],
                   [{"product_name": "SSD 2 TB"}, {"sku": "B", "product_name": "SSD 1000 GB"}])
    result = retrieve_candidates(run, embedder=Encoder())
    iid = next(iter(run.internal))
    good, = result.candidates_by_internal_id[iid]
    bad, = result.blocked_evidence_by_internal_id[iid]
    assert bad.conflicts == ("conflicting_capacity",)
    assert len(freeze(run).pairs) == 0
    with pytest.raises(ConflictError):
        decide(run, bad, "accept")
    decide(run, good, "accept")
    assert len(freeze(run).pairs) == 1
    assert not retrieve_candidates(run).candidates_by_internal_id


def test_reject_refill_undo_and_ties(make_run):
    run = make_run(supplier=[{"sku": str(n)} for n in range(5)])
    iid = next(iter(run.internal))
    first = retrieve_candidates(run)
    choices = first.candidates_by_internal_id[iid]
    assert [c.supplier_id for c in choices] == sorted(run.supplier)[:3]
    assert first.ambiguous_by_internal_id[iid]
    event = decide(run, choices[0], "reject")
    second = retrieve_candidates(run)
    assert len(second.candidates_by_internal_id[iid]) == 3
    assert choices[0].supplier_id not in [c.supplier_id for c in second.candidates_by_internal_id[iid]]
    decide(run, choices[0], "undo", event.request.event_id)
    assert retrieve_candidates(run).candidates_by_internal_id[iid] == choices


@pytest.mark.parametrize("failure", ["zero", "nan", "shape", "exception"])
def test_whole_run_fallback(make_run, failure):
    def transform(texts, vectors):
        if failure == "exception":
            raise RuntimeError("private text")
        if failure == "shape":
            return vectors[:, :2]
        vectors[-1] = 0 if failure == "zero" else np.nan
        return vectors
    run = make_run(supplier=[{"sku": "B"}, {"sku": "C"}])
    result = retrieve_candidates(run, embedder=Encoder(transform))
    assert result.mode == "lexical_fallback"
    assert "private" not in result.degraded_reason
    assert all(c.cosine_score is None and not c.semantic_top10
               for group in result.union_by_internal_id.values() for c in group)


def test_independent_semantic_retrieval(make_run):
    def transform(texts, vectors):
        for index, text in enumerate(texts):
            if "distant" not in text and index:
                vectors[index, 0] = -1
        return vectors
    run = make_run([{"product_name": "widget"}],
                   [{"sku": str(n), "product_name": "widget accessory"} for n in range(11)]
                   + [{"sku": "Z", "product_name": "distant"}])
    result = retrieve_candidates(run, embedder=Encoder(transform))
    iid = next(iter(run.internal))
    hit = next(c for c in result.candidates_by_internal_id[iid]
               if run.supplier[c.supplier_id].row.fields["sku"] == "Z")
    assert hit.semantic_top10 and not hit.lexical_top10
    assert hit.cosine_score == 1


def test_cache_and_source_invalidation(make_run):
    cache, encoder = VectorCache(), Encoder()
    run = make_run(supplier=[{"sku": "B"}])
    retrieve_candidates(run, embedder=encoder, cache=cache)
    retrieve_candidates(run, embedder=encoder, cache=cache)
    assert encoder.calls == 1
    second_run = make_run(supplier=[{"sku": "C"}])
    retrieve_candidates(second_run, embedder=encoder, cache=cache)
    assert encoder.calls == 2
    key = next(iter(cache.vectors))
    cache.vectors[key] = np.zeros(384)
    assert retrieve_candidates(second_run, embedder=encoder, cache=cache).mode == "lexical_fallback"
    assert retrieve_candidates(make_run(supplier=[{"sku": "D"}]), embedder=encoder, cache=cache).mode == "hybrid"


def test_stale_inference(make_run):
    run = make_run(supplier=[{"sku": "B"}])
    def transform(texts, vectors):
        run.close()
        return vectors
    with pytest.raises(ConflictError):
        retrieve_candidates(run, embedder=Encoder(transform))


def test_pool_cap_empty_and_invalid(make_run):
    run = make_run(supplier=[{"sku": str(n)} for n in range(501)])
    with pytest.raises(ValueError, match="500"):
        retrieve_candidates(run)
    assert not retrieve_candidates(make_run()).candidates_by_internal_id
    run = make_run(supplier=[{"sku": "B"}, {"sku": "B"}])
    assert all(not group for group in retrieve_candidates(run).candidates_by_internal_id.values())


def test_normalized_units_exclude_finance(make_run):
    run = make_run([{"sku": "SECRET", "product_name": "SSD 1 TB", "stock_quantity": "9723"}],
                   [{"sku": "B", "product_name": "SSD 1000 GB"}])
    left = normalized_text(next(iter(run.internal.values())))
    right = normalized_text(next(iter(run.supplier.values())))
    assert left == right
    assert "secret" not in left and "9723" not in left
