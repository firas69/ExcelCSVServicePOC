# Bind identity approval and finance to one session ledger

A product suggestion can affect both source-row ownership and financial decisions. The session ledger records the two endpoints, run, expected revision, event ID, actor, time and reason. A unique equal SKU in a declared common namespace can create a system event after deterministic gates pass. Human decisions must pass the same conflict and ownership checks. A retry can return its original event. Undo appends a compensating event.

Separate approval from financial eligibility. An equivalent product quoted in EUR can be unpriced in a USD run. One current snapshot binds accepted identities, independent pricing decisions, thresholds and source fingerprints. Both report callers take that snapshot. A DataFrame adapter would lose the conditions of approval and permit stale calculations.

The per-run lock serializes mutations and export. Local session state is sufficient for this POC. Multi-session ownership or durable audit recovery would require a persistent transactional store. The scoped attribute rules are a residual limitation, especially with sparse descriptions. [Domain tests and implementation trace](../M03_RECONCILIATION_AND_EXPORT.md)
