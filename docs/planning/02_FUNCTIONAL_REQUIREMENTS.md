# Functional requirements and business rules

## Workflow and invariants

P0 has three UI stages: **upload/map**, **review**, and **results/export**. Reconciliation runs after valid mapping; results are derived from a current revision-bound snapshot. A source, sheet or mapping change clears downstream decisions, metrics and report bytes. A decision/undo clears snapshot, metrics and report bytes. A threshold or finance declaration change keeps identity decisions but creates a new finance snapshot and report. Label source rows, accepted pairs, proposals, risk rows and audit events in their own units.

**Invariants:** raw source data is immutable per session; every row has a stable ID; each supplier row has at most one approved internal partner; duplicated identifiers are quarantined, never selected by order; known hard identity conflicts cannot be accepted even manually; identity approval does not imply pricing eligibility; pending/rejected pairs never enter finance; report bytes match the current snapshot digest; a summary cites only validated facts; output text cannot become a formula.

## FR-01 Ingestion and mapping (P0)

Accept literal `.csv` and `.xlsx` with explicit sheet and decimal-profile selection. Enforce archive, row/column and cell limits; reject formula-bearing XLSX. Read raw headers before deduplication and retain CSV record ordinals or worksheet row numbers. Preserve literal text identifiers, including `00123` and `NA`; numeric Excel identifier cells are not interpreted from display formats. Suggest exact normalized aliases; P0 includes manual correction and a lightweight RapidFuzz fallback only for unresolved headers. Require confirmation of ambiguous mappings; injective required mappings gate processing. Required fields are internal name/old cost/sell price and supplier name/new cost. SKU and all other columns are nullable optionals. Run-level currency, tax-exclusive basis and price unit are explicit. Canonical parsing and issue severity follow [05_DATA_CONTRACTS.md](05_DATA_CONTRACTS.md). Semantic/LLM header mapping is deferred unless measured errors justify it.

## FR-02 Reconciliation (P0)

Quarantine duplicate identifiers and individually invalid rows. Auto-accept a unique equal SKU only in a declared common namespace with no known identity conflict; unknown optional attributes do not block that exact identity. A known critical conflict blocks that **pair**, including manual acceptance, but leaves otherwise valid rows available for alternative candidates. For unmatched rows, run independent lexical and local multilingual retrieval, rank their union, show three eligible alternatives and separate blocked evidence. All cross-ID pairs require human acceptance. Unknown evidence remains unknown and may require a recorded reviewer reason. One-to-one ownership and rejected-pair memory are enforced by the ledger. `unpaired_in_run` is not a verified absence. The identity matrix and scorer order in [06_AI_MATCHING_DESIGN.md](06_AI_MATCHING_DESIGN.md) are authoritative.

## FR-03 Review (P0)

Show original identifiers, source coordinates, parsed evidence, lexical/cosine scores as similarities, retrieval provenance, run mode, three alternatives and blocked evidence. Provide accept, reject and undo controls; choosing an alternative means accepting that candidate, while leaving a row untouched keeps it pending. Every write includes run ID, expected ledger revision and idempotent event ID; recheck both row endpoints, hard conflicts, one-to-one ownership and source/mapping fingerprint. Rejection excludes that pair for the session; undo is append-only and cannot silently steal a later assignment. The audit records `local_user` or `system`, no authenticated identity. Export may include pending rows only in Open Items, never in approved finance.

## FR-04 Financial analysis (P0)

Compute only from the snapshot's **financially eligible** accepted pairs. The run declaration states ISO currency, tax-exclusive basis and quote unit; conflicting row data or unresolved pack basis excludes that pair's metrics and creates an issue. Use Decimal formulas and explicit threshold operators/rounding from [05_DATA_CONTRACTS.md](05_DATA_CONTRACTS.md), then serialize finite numeric XLSX cells with currency labels. Show identity-approved-but-unpriced counts separately. P0 covers cost change, old/new gross margin, deterioration, negative margin, large increase and lead time; no sales-volume impact. Target/preserve-margin selling prices and category analysis are P1 only after core validation.

## FR-05 Narrative and report

P0 renders deterministic, fact-linked executive bullets. The single P0 Excel writer produces `Summary`, `Approved Matches`, `Open Items`, and `Audit Trail`; approved rows carry match method, financial eligibility and risk flags, while pending/unpaired/invalid rows are clearly labeled in Open Items. P1 may split sheets if useful. Optional hosted narrative selects only claim types and fact IDs; application code renders all values and names. AI never changes ledger or finance. See [05_DATA_CONTRACTS.md](05_DATA_CONTRACTS.md).

## P1 and P2 boundaries

P1 adds measured mapping refinements, a focused risk view, more fixtures, optional hosted claim selection. **Complete technical documentation is P0**, not postponed. P2 covers multiple suppliers, durable history/review-bundle import, broad dictionaries, catalog-scale retrieval, additional models, PDF and packaging. The demo uses two different-format files (one catalog and one supplier update). No AI uplift is claimed unless the held-out gate passes.
