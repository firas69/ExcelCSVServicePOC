"""Own a run's exact decisions, human actions and current finance snapshot."""

from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import json
from threading import RLock
from types import MappingProxyType
from typing import Mapping
from uuid import uuid4

from .config import RunDeclaration, Thresholds
from .matcher import IndexedProduct, conflicts, duplicate_keys, index_products
from .models import CanonicalTable


class ConflictError(ValueError):
    """Decision cannot be applied to the requested run and revision."""


class SnapshotMismatch(ValueError):
    """Snapshot has been superseded, altered or detached from its run."""


@dataclass(frozen=True)
class ReviewAction:
    run_id: str
    expected_revision: int
    event_id: str
    action: str
    internal_id: str
    supplier_id: str
    reason: str
    target_event_id: str | None = None


@dataclass(frozen=True)
class Event:
    request: ReviewAction
    new_revision: int
    actor: str
    timestamp_utc: str


@dataclass(frozen=True)
class ApprovedPair:
    internal: IndexedProduct
    supplier: IndexedProduct
    decision: Event
    finance_issues: tuple[str, ...]


@dataclass(frozen=True)
class ApprovedSnapshot:
    run_id: str
    revision: int
    config_version: int
    digest: str
    declaration: RunDeclaration
    thresholds: Thresholds
    pairs: tuple[ApprovedPair, ...]
    dispositions: Mapping[str, str]
    events: tuple[Event, ...]
    owner: "ReconciliationLedger" = field(repr=False, compare=False)

    @property
    def financially_eligible_pairs(self):
        return tuple(p for p in self.pairs if not p.finance_issues)


@contextmanager
def current_snapshot(snapshot: ApprovedSnapshot):
    if not isinstance(snapshot, ApprovedSnapshot):
        raise TypeError("A current ApprovedSnapshot is required.")
    with snapshot.owner._lock:
        if snapshot.owner._current is not snapshot:
            raise SnapshotMismatch("Regenerate from the current run, revision and finance configuration.")
        yield snapshot


class ReconciliationLedger:
    def __init__(self, internal: CanonicalTable, supplier: CanonicalTable, sku_namespace: str):
        if internal.side != "internal" or supplier.side != "supplier" or not sku_namespace.strip():
            raise ValueError("Supply internal and supplier tables and a declared SKU namespace.")
        self.run_id = uuid4().hex
        self.sku_namespace = sku_namespace
        self.tables = (internal, supplier)
        quarantined = duplicate_keys(internal) | duplicate_keys(supplier)
        self.internal = index_products(internal, quarantined)
        self.supplier = index_products(supplier, quarantined)
        self._lock = RLock()
        self._revision = 0
        self._config_version = 0
        self._config = None
        self._current = None
        self._closed = False
        self._events = {}
        self._accepted = {}
        self._owners = {}
        self._rejected = {}
        self._offered = frozenset()
        self._undone = set()
        blocked = {}
        by_sku = {p.sku_key: p for p in self.supplier.values() if p.sku_key and not p.issues}
        if sku_namespace != "not_comparable":
            for iid, left in self.internal.items():
                right = by_sku.get(left.sku_key)
                if left.issues or right is None:
                    continue
                sid = right.row.row_id
                problems = conflicts(left, right)
                if problems:
                    blocked[iid, sid] = problems
                    continue
                request = ReviewAction(self.run_id, self.revision, uuid4().hex, "auto_exact", iid, sid,
                                       "Unique shared SKU and no known identity conflict")
                event = self._record(request, "system")
                self._accepted[iid] = event
                self._owners[sid] = iid
        self.blocked_exact = MappingProxyType(blocked)

    @property
    def revision(self):
        return self._revision

    def close(self):
        with self._lock:
            self._closed = True
            self._current = None

    def invalidate_finance(self):
        """Withdraw a declaration while preserving the identity history."""
        with self._lock:
            self._config = None
            self._current = None

    def _check(self, run_id, revision):
        if self._closed or run_id != self.run_id or revision != self.revision:
            raise ConflictError("Run or ledger revision is stale.")

    def _record(self, request, actor):
        self._revision += 1
        event = Event(request, self.revision, actor, datetime.now(timezone.utc).isoformat())
        self._events[request.event_id] = event
        self._current = None
        return event

    def _eligible(self, iid, sid):
        left = self.internal.get(iid)
        right = self.supplier.get(sid)
        if not left or not right or left.issues or right.issues:
            raise ConflictError("Unknown or quarantined row.")
        reasons = conflicts(left, right)
        if reasons:
            raise ConflictError(", ".join(reasons))

    def set_proposals(self, pairs, *, run_id: str, expected_revision: int):
        """Atomically install displayed eligible pairs and return their revision."""
        with self._lock:
            self._check(run_id, expected_revision)
            offered = frozenset(pairs)
            for iid, sid in offered:
                self._eligible(iid, sid)
                if iid in self._accepted or sid in self._owners or (iid, sid) in self._rejected:
                    raise ConflictError("Proposal is already owned or rejected.")
            if offered != self._offered:
                self._offered = offered
                self._revision += 1
                self._current = None
            return self.revision

    def retrieval_pool(self):
        """Capture immutable products and decision exclusions under the run lock."""
        with self._lock:
            self._check(self.run_id, self.revision)
            internal = {k: p for k, p in self.internal.items() if not p.issues and k not in self._accepted}
            supplier = {k: p for k, p in self.supplier.items() if not p.issues and k not in self._owners}
            return self.run_id, self.revision, internal, supplier, frozenset(self._rejected)

    def review_state(self):
        """Return revision, dispositions, history and active undo targets atomically."""
        with self._lock:
            self._check(self.run_id, self.revision)
            active = tuple(event for event in self._events.values()
                           if event.request.event_id not in self._undone
                           and event.request.action in {"auto_exact", "accept", "reject"})
            return self.revision, self._dispositions(), tuple(self._events.values()), active

    def _decision(self, request: ReviewAction):
        with self._lock:
            previous = self._events.get(request.event_id)
            if not self._closed and previous and previous.actor == "local_user" and previous.request == request:
                return previous
            self._check(request.run_id, request.expected_revision)
            if (previous or not request.event_id.strip() or len(request.event_id) > 256
                    or not request.reason.strip() or len(request.reason) > 4096):
                raise ConflictError("Provide a unique event ID (up to 256 characters) and a reason (up to 4096).")
            iid, sid = request.internal_id, request.supplier_id
            pair = (iid, sid)
            if request.action == "undo":
                target = self._events.get(request.target_event_id)
                if (not target or target.request.event_id in self._undone
                        or (target.request.internal_id, target.request.supplier_id) != pair):
                    raise ConflictError("Undo requires an active event on this pair.")
                if target.request.action in {"accept", "auto_exact"} and self._accepted.get(iid) == target:
                    del self._accepted[iid]
                    del self._owners[sid]
                elif (target.request.action == "reject" and self._rejected.get(pair) == target
                      and iid not in self._accepted and sid not in self._owners):
                    del self._rejected[pair]
                else:
                    raise ConflictError("Undo later assignments first.")
                self._undone.add(target.request.event_id)
            else:
                self._eligible(iid, sid)
                if (request.action not in {"accept", "reject"} or request.target_event_id is not None
                        or pair not in self._offered or pair in self._rejected
                        or iid in self._accepted or sid in self._owners):
                    raise ConflictError("This proposal is unavailable or already decided.")
            event = self._record(request, "local_user")
            if request.action == "accept":
                self._accepted[iid] = event
                self._owners[sid] = iid
            elif request.action == "reject":
                self._rejected[pair] = event
            return event

    def _dispositions(self):
        result = {key: "invalid" if p.issues else "unpaired_in_run"
                  for index in (self.internal, self.supplier) for key, p in index.items()}
        for iid, sid in self._offered:
            if (iid, sid) not in self._rejected and iid not in self._accepted and sid not in self._owners:
                result[iid] = result[sid] = "pending_review"
        for sid, iid in self._owners.items():
            result[iid] = result[sid] = "approved_identity"
        return MappingProxyType(result)


def reconcile_exact(internal: CanonicalTable, supplier: CanonicalTable, *, sku_namespace: str) -> ReconciliationLedger:
    return ReconciliationLedger(internal, supplier, sku_namespace)


def apply_decision(ledger: ReconciliationLedger, action: ReviewAction) -> Event:
    return ledger._decision(action)


def _basis_issues(product, side, declaration):
    reasons = []
    for field_name, expected in asdict(declaration).items():
        value = product.row.fields.get(field_name)
        bad = any(i.field == field_name for i in product.row.issues)
        if bad or (value is not None and str(value).strip().casefold() != expected.casefold()):
            reasons.append(f"{side}.{field_name}_unresolved_or_conflicting")
    return reasons


def freeze_approved(ledger: ReconciliationLedger, declaration: RunDeclaration, thresholds: Thresholds) -> ApprovedSnapshot:
    if not isinstance(declaration, RunDeclaration) or not isinstance(thresholds, Thresholds):
        raise TypeError("An explicit run declaration and validated thresholds are required.")
    with ledger._lock:
        ledger._check(ledger.run_id, ledger.revision)
        config = (declaration, thresholds)
        if ledger._current is not None and ledger._config == config:
            return ledger._current
        if ledger._config != config:
            ledger._config_version += 1
            ledger._config = config
        pairs = []
        for iid, event in sorted(ledger._accepted.items()):
            sid = event.request.supplier_id
            ledger._eligible(iid, sid)
            left, right = ledger.internal[iid], ledger.supplier[sid]
            issues = _basis_issues(left, "internal", declaration) + _basis_issues(right, "supplier", declaration)
            pairs.append(ApprovedPair(left, right, event, tuple(issues)))
        payload = {
            "source": [(t.side, t.raw.sha256, t.raw.sheet, t.mapping_version) for t in ledger.tables],
            "run": ledger.run_id, "revision": ledger.revision, "config_version": ledger._config_version,
            "namespace": ledger.sku_namespace, "declaration": asdict(declaration), "thresholds": asdict(thresholds),
            "pairs": [(p.internal.row.row_id, p.supplier.row.row_id) for p in pairs],
        }
        digest = sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
        ledger._current = ApprovedSnapshot(ledger.run_id, ledger.revision, ledger._config_version, digest,
                                           declaration, thresholds, tuple(pairs), ledger._dispositions(),
                                           tuple(ledger._events.values()), ledger)
        return ledger._current
