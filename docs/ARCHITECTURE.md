# SupplierIQ architecture

One local Streamlit session owns the active run. Input bytes are read and bounded by the M02 loader. The app and synthetic sample generator both produce canonical tables and cross the same reconciliation, snapshot, finance and workbook boundaries.

```mermaid
flowchart LR
    App[Streamlit uploads and declarations] --> Map[load_raw and apply_mapping]
    Sample[Synthetic sample schemas] --> Map
    Map --> Index[Duplicate quarantine and attribute evidence]
    Index --> Ledger[ReconciliationLedger]
    Ledger --> Retrieval[Available pool and independent lexical / semantic retrieval]
    Retrieval --> Proposals[Ranked eligible proposals and blocked evidence]
    Proposals --> Decision
    Decision[Revision-checked accept / reject / undo] --> Ledger
    Ledger --> Snapshot[freeze_approved]
    Basis[Currency / tax / quote unit / thresholds] --> Snapshot
    Snapshot --> Metrics[Eligible Decimal metrics]
    Metrics --> Facts[Risk ranking and fact-linked summary]
    Facts --> Writer[Four-sheet writer]
    Writer --> Check[Reopen and verify cells]
    Check --> Download[Snapshot-bound download or atomic file]
```

`ReconciliationLedger` owns immutable source indexes, mutable ownership and rejection maps, append-only events, and the current snapshot reference. A per-run reentrant lock serializes decisions, freezing and publication. A changed source, sheet, mapping or SKU namespace creates a fresh ledger and closes the old one. A changed financial declaration or threshold produces a new snapshot while retaining identity history. Session report bytes are keyed by snapshot digest.

The ledger accepts eligible proposal IDs from candidate retrieval. The app generates exact decisions and exposes revision-checked human review for cross-ID proposals. The frozen evaluation uses the same services and keeps scripted demo actions separate from benchmark scoring. See the [identity and finance walkthrough](M03_RECONCILIATION_AND_EXPORT.md), [retrieval](M04_CANDIDATE_RETRIEVAL.md) and [review workflow](M05_REVIEW_WORKFLOW.md).

## M04 service boundary

The retrieval service captures a ledger pool under lock, performs CPU retrieval outside the lock, then installs eligible displayed pairs with the captured run and revision. A stale computation fails atomically. Finance continues through the approved snapshot boundary. UI integration is M05. [Detailed flow](M04_CANDIDATE_RETRIEVAL.md)

## M05 session orchestration

Streamlit session state owns the ledger, encoder, vectors, current retrieval and digest-bound workbook. Source/sheet/mapping/namespace changes close the run and clear identity-dependent state. Decision callbacks use the rendered revision before the next script rerun. Finance settings preserve identity decisions and invalidate report bytes. [Session lifecycle](M05_REVIEW_WORKFLOW.md)

## M06 evaluation boundary

The evaluator freezes source/config/model hashes, verifies both dataset seals, and invokes the same import, ledger and retrieval services used by the app. Scoring preserves exact-only approvals. The separate demo script converts the catalog to XLSX and exercises scripted acceptance/export/undo. [Release flow and measurements](M06_EVALUATION_AND_RELEASE.md)
