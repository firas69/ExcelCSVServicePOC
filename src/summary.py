"""Deterministic, unit-labelled management facts for a current snapshot."""

from collections import Counter
from dataclasses import dataclass

from .reconciliation import ApprovedSnapshot, current_snapshot


@dataclass(frozen=True)
class Fact:
    fact_id: str
    value: int
    unit: str
    text: str


@dataclass(frozen=True)
class Statement:
    text: str
    fact_ids: tuple[str, ...]


def render_summary(facts: tuple[Fact, ...]) -> tuple[Statement, ...]:
    values = {fact.fact_id: fact.value for fact in facts}
    return (
        Statement(f"{values['finance.priced']} of {values['identity.approved']} approved pairs have comparable prices.",
                  ("finance.priced", "identity.approved")),
        Statement(f"{values['risk.flagged']} priced pairs carry at least one risk flag.", ("risk.flagged",)),
        Statement(f"{values['internal.invalid']} catalog rows and {values['supplier.invalid']} supplier rows require correction.",
                  ("internal.invalid", "supplier.invalid")),
    )


def _facts(snapshot: ApprovedSnapshot, metrics) -> tuple[Fact, ...]:
    with current_snapshot(snapshot):
        facts = []
        for side, index in (("internal", snapshot.owner.internal), ("supplier", snapshot.owner.supplier)):
            counts = Counter(snapshot.dispositions[key] for key in index)
            facts.append(Fact(f"{side}.total", len(index), f"{side} rows", f"Source {side} rows"))
            for state in ("approved_identity", "invalid", "pending_review", "unpaired_in_run"):
                facts.append(Fact(f"{side}.{state}", counts[state], f"{side} rows",
                                  f"{side.title()} rows with status {state}"))
        facts.extend((
            Fact("identity.approved", len(snapshot.pairs), "pairs", "Approved product identities"),
            Fact("finance.priced", len(metrics), "pairs", "Approved pairs with comparable prices"),
            Fact("finance.unpriced", len(snapshot.pairs) - len(metrics), "pairs", "Approved pairs awaiting pricing basis"),
            Fact("risk.flagged", sum(bool(m.risk_flags) for m in metrics.values()), "pairs", "Priced pairs with risk flags"),
            Fact("audit.events", len(snapshot.events), "events", "Recorded identity events"),
        ))
        return tuple(facts)
