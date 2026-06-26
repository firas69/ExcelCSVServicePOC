# M03 reconciliation, finance and export

## From source row to workbook cell

The sample catalog and supplier CSVs each contain 43 records. In both, ordinal 1 carries SKU-1001, Wireless Mouse. The bounded loader hashes the original bytes. Mapping parses old cost 12.50, quoted cost 13.25 and selling price 24.99 as Decimal values. The two side-qualified row IDs survive the entire operation. The exact index finds one row per side under the synthetic shared namespace. Neither row is invalid and the known attributes agree, so the ledger records an `auto_exact` event.

The synthetic declaration is USD, tax-exclusive, per each. The snapshot prices this identity. Cost difference is 0.75, cost change is 0.75 / 12.50 = 6%, and new gross margin is (24.99 − 13.25) / 24.99. The released workbook stores numeric 13.25 at `Approved Matches!L2`, numeric 0.06 at O2 and numeric 0.47 at Q2 with a 47.0% display. The summary and workbook include the run digest. The source hashes, row IDs, cell types, exact coordinates and formats from an executed run are in the [trace](evidence/M03/exact-export.json).

In contrast, catalog records 20 and 21 and supplier records 18 and 19 all carry SKU-1020. Counts are taken before indexing unique keys. Each source record gets `duplicate_sku` and an individual Open Items row. The historical M01 workbook displayed 54.6% for one arbitrary combination. The M03 trace finds zero approved rows for this SKU.

## Identity evidence and decisions

| Module and interface | Parameters, result and logic |
|---|---|
| `attributes.extract_attributes(row) -> ProductAttributes` | Accepts one canonical product. Returns a tuple of `Evidence(attribute, value, unit, source, rule)`, contradiction codes and a family comparison key. Mapped field names or description spans identify the origin. Decimal units convert TB to GB and L to ml using a factor of 1,000. Contextual pack phrases carry quantity. Bare numbers are excluded from the pack rule. |
| `attributes.pair_conflicts(left, right)` | Compares known capacity, brand and pack values, models in a common family, and manufacturer references in a common named namespace. Returns stable reason codes. Missing optional values remain unknown. Simple family hints cover the small demo vocabulary, mapped categories and residual product descriptions. |
| `matcher.duplicate_keys(table)`, `index_products(table, quarantined)` | Count each side's normalized, nonblank SKUs. The union of duplicate keys quarantines every matching record, including a singleton opposite a duplicate. Keep a separate entry per original row ID. Intra-row contradictions and canonical input errors also quarantine a row. Currency, tax or quote-unit issues pass to the separate pricing check. |
| `reconcile_exact(internal, supplier, *, sku_namespace) -> ReconciliationLedger` | Checks source roles, builds immutable indexes and a new run ID. Only a declared common namespace permits auto-exact events. A conflicting equal-SKU pair is recorded as blocked while its valid endpoints remain available for alternatives. |
| `ledger.set_proposals(pairs, *, run_id, expected_revision)` | Accepts eligible endpoint-ID tuples from an upstream caller. Checks row validity and conflicts, replaces the proposal set and advances revision if it changed. M03 tests provide small explicit sets. Score generation belongs to M04. |
| `apply_decision(ledger, ReviewAction) -> Event` | A request supplies run ID, expected revision, unique event ID, action, endpoint IDs, reason and optional targeted event ID. The ledger rechecks availability and both endpoints while holding its lock. Accept reserves both rows. Reject suppresses that pair. Undo appends a compensating event and releases or restores state only when later ownership permits. |
| `freeze_approved(ledger, declaration, thresholds) -> ApprovedSnapshot` | Rechecks accepted endpoints. Records accepted identities, individual finance exclusions, per-side dispositions, audit events, config version and digest. Reuses the current snapshot for identical state. `current_snapshot(snapshot)` permits finance and publication only for the live object issued by its owner. |
| `ledger.invalidate_finance()` and `ledger.close()` | Withdraw a declaration or retire a run. Either immediately invalidates the previously issued snapshot. A closed ledger rejects further work. |

**Example decision trace.** With catalog SSD 1 TB, an equal-SKU supplier SSD 2 TB and a cross-ID SSD 1000 GB, the first pair has `conflicting_capacity`. Neither endpoint is invalid. Offering the compatible alternative makes its endpoints pending. Acceptance with a reason creates the sole approved pair. An identical retry returns the original event. A stale or conflicting write fails with `ConflictError`. Tests also exercise two concurrent attempts to reserve one supplier and a rejected candidate followed by acceptance of an alternative. Undoing the rejection first would conflict with that assignment and fails without changing the ledger. [Decision tests](../tests/test_reconciliation.py)

A source row has one primary disposition. Quarantined rows are invalid. Accepted endpoints are approved identities. Free endpoints with an available proposal are pending. Other valid rows are unpaired in this run. Audit events, risk flags and candidate pairs have separate counting units. An exact-stage miss alone cannot establish a supplier absence.

## Financial calculations and management facts

`RunDeclaration(currency, tax_basis, price_unit)` validates a code against the pinned ISO 4217 enumeration, requires `exclusive`, and accepts `each` or `pack_of_N` with a positive N. The explicit run declaration supplies the common basis when a source omits an optional field. A conflicting or unresolved mapped value on either row leaves the approved identity unpriced. P0 performs no currency, tax or quote-unit conversion. Each quoted pack is a complete catalogued product when the agreed unit is each.

`calculate_metrics(snapshot)` returns a read-only map keyed by both row IDs, with one Metrics record per financially eligible pair. All calculations use a local Decimal context with half-up rounding and precision derived from the source magnitudes plus guard digits for division. For old cost O, new cost N and selling price S:

| Metric | Formula and boundary |
|---|---|
| Cost difference and change | N − O and (N − O) / O. Zero O gives a blank ratio plus a reason. |
| Gross margins | (S − O) / S and (S − N) / S. Nonpositive S is invalid at canonical input. |
| Deterioration | 100 × (N − O) / S, measured in percentage points. |
| Risk flags | Negative if N > S. Low margin if S − N < threshold × S. Large increase if O > 0 and N − O > threshold × O. Long lead if declared days exceed the threshold. Equality generates no alert. |

`validator._risk_flags` uses exact products for threshold comparisons before display rounding. Flags can coexist. Approved Matches ranks flagged pairs by descending deterioration, signed cost increase and lead days, then source IDs. Risk rank is blank for other pairs. Unit counts support no demand forecast.

`summary._facts(snapshot, metrics)` counts each side's source dispositions and separates approved, priced and flagged pairs. `render_summary(facts)` produces three deterministic statements carrying the contributing fact IDs. The Summary sheet also records the run, config, source hashes, sheets, mapping digests and thresholds. No external inference is involved.

## Workbook and state boundary

`prepare_report_data(snapshot) -> ReportData` assembles immutable sheet rows and statements from the same snapshot. `generate_price_comparison_report(snapshot, output_path) -> ReportData` and its `write_excel_report` alias require a current snapshot. The writer computes its own report data, preventing caller-supplied metrics or summaries from being mixed across runs. The native DataFrame finance API and five-sheet report signatures were retired.

The central cell conversion writes text explicitly, prefixes dangerous leading formula characters even after spacing or controls, and escapes characters forbidden in worksheet XML. Numeric columns use finite Excel numbers with ISO currency formats, two monetary decimals and one displayed decimal percentage point. An approved unpriced pair carries the reason and blank metrics. Every finished workbook is reopened and compared against the prepared row counts, values and numeric cell types. Formula and hyperlink cells fail verification. Values outside reliable Excel precision and oversized text produce an export error. A local path is replaced atomically after validation. Binary streams must support seek, write and truncate.

The lock covers snapshot validation through workbook publication. This serializes work within a run and costs time for larger exports. SHA-256 of a canonical JSON payload binds both sources, selected sheets, mappings, namespace, run, revision, accepted IDs, config version, commercial declaration and thresholds. The Streamlit download uses this digest. Changing a threshold withdraws the bytes, preserves the ledger and allows regeneration. A mapping or namespace change creates a different run. A withdrawn declaration also invalidates finance. The preview reads values back from the verified workbook.

## Limits and extension points

Identifiers and product descriptions remain supplier assertions. The attribute parser covers explicit text rules, a small brand alias list and demo families. Sparse or unfamiliar descriptions can conceal a conflict. Equal SKU approval depends on a truthful namespace declaration. Extend attribute rules in `src/attributes.py` with development examples and test both intra-row contradictions and permitted alternatives. The current exact UI has no semantic proposals or interactive decision controls. The decision API is exercised directly until M04 and M05. Ledger state is local and ephemeral.

The sample generator uses explicit fixed synthetic schemas and rejects extra columns under the sample declaration. It writes into a separate generated directory. `scripts.legacy_baseline` displays archived evidence. Run `python -B -m scripts.verify_exact_export` for a fresh M03 trace. [Installation and manual check](DEVELOPER_GUIDE.md)
