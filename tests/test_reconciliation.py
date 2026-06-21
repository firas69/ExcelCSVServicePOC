from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from uuid import uuid4

import pytest

from src.calculations import calculate_metrics
from src.reconciliation import ConflictError, ReviewAction, SnapshotMismatch, apply_decision


def action(run, pair, kind, *, target=None, reason="Reviewer checked product evidence"):
    return ReviewAction(run.run_id, run.revision, uuid4().hex, kind, *pair, reason, target)


def test_conflict_decoy_and_reviewable_alternative(make_run, freeze):
    run = make_run([{"product_name":"SSD 1 TB"}], [{"product_name":"SSD 2 TB"},
                   {"sku":"B","product_name":"SSD 1000 GB"}])
    iid, = run.internal
    bad, good = run.supplier
    with pytest.raises(ConflictError, match="capacity"):
        apply_decision(run, action(run, (iid,bad), "accept"))
    run.set_proposals([(iid,good)], run_id=run.run_id, expected_revision=run.revision)
    before = freeze(run)
    assert before.dispositions[iid] == before.dispositions[good] == "pending_review"
    request = action(run, (iid,good), "accept")
    with pytest.raises(ConflictError):
        apply_decision(run, replace(request, reason=""))
    event = apply_decision(run, request)
    assert apply_decision(run, request) == event
    with pytest.raises(ConflictError):
        apply_decision(run, replace(request, reason="different"))
    with pytest.raises(SnapshotMismatch):
        calculate_metrics(before)
    after = freeze(run)
    assert len(after.pairs) == 1 and len(after.events) == 1
    assert after.pairs[0].decision.actor == "local_user"


def test_reject_alternative_undo_and_ownership(make_run, freeze):
    run = make_run(supplier=[{"sku":"B"},{"sku":"C"}])
    iid, = run.internal
    b, c = [(iid, sid) for sid in run.supplier]
    run.set_proposals([b,c], run_id=run.run_id, expected_revision=0)
    rejected = apply_decision(run, action(run, b, "reject"))
    with pytest.raises(ConflictError):
        apply_decision(run, action(run, b, "accept"))
    accepted = apply_decision(run, action(run, c, "accept"))
    with pytest.raises(ConflictError):
        apply_decision(run, action(run, b, "undo", target=rejected.request.event_id))
    apply_decision(run, action(run, c, "undo", target=accepted.request.event_id))
    apply_decision(run, action(run, b, "undo", target=rejected.request.event_id))
    s = freeze(run)
    assert len(s.events) == 4 and set(s.dispositions.values()) == {"pending_review"}
    with pytest.raises(ConflictError):
        apply_decision(run, action(run, b, "undo", target=rejected.request.event_id))


def test_concurrent_decisions_one_supplier_and_stale_writes(make_run, freeze):
    run = make_run([{"sku":"A"},{"sku":"B"}], [{"sku":"C"}])
    sid, = run.supplier
    pairs = [(iid,sid) for iid in run.internal]
    run.set_proposals(pairs, run_id=run.run_id, expected_revision=0)
    requests = [action(run, p, "accept") for p in pairs]
    def try_apply(request):
        try:
            return apply_decision(run, request)
        except ConflictError:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(e is not None for e in pool.map(try_apply, requests)) == 1
    s = freeze(run)
    assert len(s.pairs) == 1 and list(s.dispositions.values()).count("unpaired_in_run") == 1
    losing = next(p for p in pairs if p[0] != s.pairs[0].internal.row.row_id)
    with pytest.raises(ConflictError):
        apply_decision(run, action(run, losing, "accept"))
    with pytest.raises(ConflictError):
        apply_decision(run, replace(action(run, losing, "reject"), run_id="wrong"))
    run.close()
    with pytest.raises(SnapshotMismatch):
        calculate_metrics(s)
    with pytest.raises(ConflictError):
        freeze(run)


def test_snapshot_cannot_be_copied_or_used_after_declaration_withdrawal(make_run, freeze):
    run = make_run()
    s = freeze(run)
    assert freeze(run) is s
    with pytest.raises(SnapshotMismatch):
        calculate_metrics(replace(s, pairs=()))
    run.invalidate_finance()
    with pytest.raises(SnapshotMismatch):
        calculate_metrics(s)
    assert freeze(run).digest != s.digest
