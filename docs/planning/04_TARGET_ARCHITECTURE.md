# Target architecture and component contracts

The application remains a local, single-process Streamlit app. Typed row IDs and ledger events are authoritative; pandas is only a table transport. `src/reconciliation.py` owns identity decisions and the immutable snapshot. **Every** report-producing path, including `app.py`, `src/sample_data_generator.py`, `prepare_report_data` and `generate_price_comparison_report` if their signatures remain, must call the same safe exact/review pipeline and consume a validated `ApprovedSnapshot`. There is no alternate DataFrame-only finance API. Legacy five-sheet behavior is a historical baseline at commit `8cdc6005`, not a supported unsafe adapter.

```mermaid
flowchart TB
 UI[Streamlit upload-map / review / results-export] --> S[Session controller]
 S --> I[Raw loader + mapper + canonical validator]
 I --> X[Exact matcher]
 I --> A[Attribute parser]
 X --> C[Lexical + embedding candidate service]
 A --> C
 C --> L[Reconciliation ledger + decision validator]
 L --> G[Revision-bound ApprovedSnapshot]
 G --> F[Finance eligibility + Decimal metrics]
 F --> R[Risk rules + fact snapshot]
 R --> N[Deterministic / optional LLM summary]
 R --> E[Single safe Excel writer]
 N --> E
 G --> E
```

```mermaid
flowchart LR
 Upload --> Map --> Validate --> Exact --> Retrieve --> Review --> Freeze[Revision-bound snapshot] --> Calculate --> Summarize --> Export
 Validate -->|bad rows| Issues
 Exact -->|duplicate/conflict| Issues
 Retrieve -->|model unavailable| Lexical[Lexical-only proposals] --> Review
```

```mermaid
flowchart TD
 Eligible --> UniqueSKU{Unique SKU in comparable namespace?}
 UniqueSKU -->|yes, compatible| AutoExact[Accepted identity; finance gated separately]
 UniqueSKU -->|no or pair conflict| Pool[Eligible unmatched pool]
 Pool --> Lex[Independent lexical top 10]
 Pool --> Sem[Independent cosine top 10]
 Lex --> Union[Union; score every pair]
 Sem --> Union
 Union --> Gate[Hard conflicts and one-to-one gate]
 Gate --> Proposal[Best 3 eligible proposals; blocked evidence separate]
```

```mermaid
flowchart TD
 Pending -->|accept pair with run ID and expected revision| Check{Current revision, compatible, free supplier?}
 Check -->|yes| Approved
 Check -->|no| Pending
 Pending -->|reject pair| Rejected
 Rejected -->|choose alternative| Pending
 Approved -->|undo target event, if no later conflict| Pending
```

```mermaid
flowchart LR
 Approved[Approved metrics] --> Facts[Allowlisted fact JSON + IDs]
 Facts --> Fallback[Deterministic bullets]
 Facts --> Optional[P1 optional LLM claim-type and fact-ID selection]
 Optional --> Schema[Validate IDs and claim types]
 Schema -->|pass| Render[Application renders facts deterministically] --> Display
 Schema -->|fail/timeout| Fallback
 Fallback --> Display
```

```mermaid
stateDiagram-v2
 [*] --> UploadMap
 UploadMap --> Review: valid mapping and run
 Review --> Results: current revision snapshot
 Results --> Review: decision or undo invalidates snapshot and bytes
 Results --> Results: threshold or basis edit recomputes snapshot, metrics and bytes
 Review --> UploadMap: source/sheet/mapping changes clear decisions and bytes
 Results --> UploadMap: source/sheet/mapping changes clear decisions and bytes
```

## Contracts

```python
load_raw(upload: BinaryIO, filename: str, sheet: str | None) -> RawTable
suggest_columns(raw: RawTable, side: Literal["internal", "supplier"]) -> list[MappingSuggestion]
apply_mapping(raw: RawTable, mapping: dict[str, str], schema: CanonicalSchema) -> CanonicalTable
extract_attributes(row: CanonicalProduct) -> ProductAttributes
reconcile_exact(internal: CanonicalTable, supplier: CanonicalTable) -> ReconciliationLedger
retrieve_candidates(ledger: ReconciliationLedger, config: MatchConfig, embedder: Embedder | None) -> RetrievalResult
apply_decision(ledger: ReconciliationLedger, action: ReviewAction) -> ReconciliationLedger
freeze_approved(ledger: ReconciliationLedger, declaration: RunDeclaration, thresholds: Thresholds) -> ApprovedSnapshot
calculate_metrics(snapshot: ApprovedSnapshot, config: FinancialConfig) -> MetricsResult
summarize(facts: SummaryFacts) -> DeterministicSummary
write_excel_report(snapshot: ApprovedSnapshot, metrics: MetricsResult, summary: DeterministicSummary, output: BinaryIO) -> None
```

`RawTable` contains immutable bytes hash, raw headers/cell types, selected sheet, worksheet row or CSV record ordinal. `CanonicalTable` has stable IDs and structured row issues. The ledger has accepted identity pairs, pair rejections and append-only events; row dispositions are derived. `RetrievalResult` carries the run-wide mode and candidate provenance. `ApprovedSnapshot` binds source/sheet/mapping, ledger revision, run declaration and thresholds; it separately lists accepted identities and financially eligible pairs. `InputError`, `MappingError`, `ConflictError` and `ExportError` carry safe error codes. A typed `SnapshotMismatch` prevents stale metrics/export. Model availability errors return one lexical fallback result, never silent partial hybrid ranking.

| Interface | Preconditions and validation | Postconditions / expected failure |
| --- | --- | --- |
| `load_raw` | `.csv`/`.xlsx`, archive/shape/formula limits, selected valid worksheet, decodable content; raw file is rewound/read once | Immutable source hash, original headers, CSV record ordinals or worksheet row numbers; `InputError` on parser, formula or limit violation. |
| `suggest_columns` / `apply_mapping` | Raw table; side-specific schema; mapping is injective and required targets are present | Suggestions include method/evidence; canonical table retains source provenance; `MappingError` for ambiguity, missing target or duplicate assignment. |
| `extract_attributes` | Canonical product with original and mapped text | Parsed values plus evidence/unknowns; malformed units produce issues, never invented values. |
| `reconcile_exact` | Two canonical tables with unique row IDs and completed validation | Ledger partitions every row; duplicates and known critical conflicts cannot be accepted; `ConflictError` on inconsistent IDs. |
| `retrieve_candidates` | Eligible unmatched rows within retrieval caps, fixed search/display depths, pinned model revision | `RetrievalResult` with ranked eligible/blocked evidence, provenance and mode; model failure does not create accepted pairs. |
| `apply_decision` / `freeze_approved` | Current run ID and expected ledger revision; valid pair; free supplier; no hard conflict; confirmed run declaration | New revision/event or immutable snapshot; `ConflictError` on stale, repeated, double-owned or incompatible write. |
| `calculate_metrics` | Snapshot digest valid; financially eligible pairs only | Decimal metrics and issue list; `SnapshotMismatch`/domain error on breach, never partial totals. |
| `summarize` | Validated bounded facts from same snapshot | Deterministic evidence-linked bullets; no provider dependency in P0. |
| `write_excel_report` | Current snapshot and same-digest metrics/summary | Four-sheet reopenable, formula-safe workbook; `SnapshotMismatch`/`ExportError` on mismatch, no ledger mutation. |

Example: `apply_decision(ledger, ReviewAction(run_id="r42", expected_ledger_revision=2, event_id="e3", action="accept", internal_id="i:...:4", supplier_id="s:...:7", reason="model and capacity corroborated"))` yields revision 3 and an audit event, or `ConflictError` if the supplier row is owned. `freeze_approved` records revision 3 and the finance declaration; a later undo makes its report bytes stale. Further detail: [05_DATA_CONTRACTS.md](05_DATA_CONTRACTS.md).

Streamlit `st.session_state` holds one local controller, never credentials. Model weights may be resource cached; derived vectors are keyed by normalized text digest, normalization version and model revision and cleared on source/mapping change. Report bytes are keyed by snapshot digest and invalidated on any decision, mapping, declaration or threshold change. Browser refresh loses P0 decisions. Review-bundle import is P2, not a P0/P1 dependency. Log IDs/timings/counts only. Unit tests cover each boundary; `st.testing.v1.AppTest` covers upload, decision, undo and threshold reruns, and a browser smoke check covers final download behavior.
