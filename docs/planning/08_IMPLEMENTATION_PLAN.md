# File-by-file plan and implementation roadmap

Work inside `ExcelCSVServicePOC/ (repository root)`. The four P0 slices below end in observable, tested states. Start the dataset manifest and technical documentation in Slice 1. The planning files are present in this workspace under `docs/planning/` but are currently untracked; a later session must use these workspace files or an explicitly staged copy, not assume they exist in a remote checkout. No application source is changed by this planning iteration. Estimates are developer days with substantial uncertainty from local model setup and Streamlit interaction testing.

## Target file inventory

| Path | Action, responsibility, integration and acceptance |
| --- | --- |
| `app.py` | **Modify** existing Streamlit entry into three stages: upload/map, review, results/export. Build/download only from current snapshot digest; test actual reruns and browser download. |
| `requirements.txt` | **Modify** existing core dependencies with tested compatible bounds; add RapidFuzz and NumPy only if not transitive. Document Python version and verify fresh install. |
| `requirements-ai.txt` | **Create P0** local Sentence Transformers dependency; pin tested model artifact revision after the Slice 1 CPU trial. Missing optional weights trigger visible lexical fallback, not a false hybrid label. |
| `requirements-llm.txt` | **Create P1** provider client and Pydantic only when narrative feature is implemented. No default external call. |
| `src/__init__.py` | **Retain** package marker. |
| `src/config.py` | **Modify** `Thresholds`; add validated `MatchConfig`, `FinancialConfig`, file limits and canonical schema constants. Test rejected config and defaults. |
| `src/loader.py` | **Modify** `load_table` to route through safe `load_raw` or retire its direct callers in the same slice. Read headers before deduplication; CSV record ordinals and XLSX worksheet rows, literal IDs, archive/shape/formula limits. Test every input boundary. |
| `src/column_mapper.py` | **Create** alias normalization, fuzzy suggestions, injective mapping validation, manual override. Input `RawTable`, output `CanonicalTable`; test French aliases, ambiguity, duplicates, required fields and types. |
| `src/models.py` | **Create** a small set of dataclasses for raw/canonical row, attribute evidence, issue, candidate, retrieval result, event, ledger and snapshot. Avoid a generic domain framework. Test stable IDs, snapshot digest and per-side dispositions. |
| `src/cleaner.py` | **Modify** existing normalization/numeric helpers; keep legacy functions where tests need them, add ID-preserving canonical validation. Test unknown/negative/nonfinite values. |
| `src/attributes.py` | **Create** deterministic brand/model/capacity/dimension/pack extraction and conflict comparison. Test 1 TB/1000 GB, 500 ml/0.5 L, 1 TB/2 TB, model/pack collisions and unknowns. |
| `src/matcher.py` | **Modify** exact matching: quarantine every duplicate key, respect declared SKU namespace and the identity matrix. Retain only a safe exact baseline adapter if needed. Test duplicate both sides and equal-SKU wrong capacity. |
| `src/candidate_retrieval.py` | **Create** independent token-sort and cosine top-10 retrieval, union/rerank, best-three eligible proposals, blocked evidence, run-wide fallback and provenance. Test fake vectors, ties, hard-conflict decoys, model failure and cap. |
| `src/reconciliation.py` | **Create** exact decisions, revision-bound `apply_decision`/`freeze_approved`, rejected-pair set, one-to-one checks, derived dispositions and append-only audit. Test stale/idempotent writes, undo after alternative, identity versus finance eligibility. |
| `src/calculations.py` | **Modify** formulas to accept only `ApprovedSnapshot`, use Decimal and the independent finance eligibility gate. No public arbitrary-frame path. Test zero/repeating ratios, threshold equality and basis changes. |
| `src/validator.py` | **Modify** existing thresholds/risk grouping to use row IDs and separate match status from business status. Test warning precedence, disjoint counts and ranked risks. |
| `src/summary.py` | **Create** deterministic fact extraction and bullet summary, with `fact_id` references. Test numerical and count consistency. |
| `src/llm_summary.py` | **Create only if P1 hosted experiment proceeds**: provider selects allowed claim types/fact IDs; application renders values, with timeout/fallback. Fake-client tests reject unsupported IDs/types and injected text. |
| `src/report_generator.py` | **Modify** all entry points to require/build the same validated snapshot; migrate `app.py` and sample generator in Slice 2. Write four P0 sheets with typed numeric cells and safe text; reopen and inspect. Historical five-sheet test becomes a documented intentional migration test. |
| `src/sample_data_generator.py` | **Modify** its report call to use the safe exact-only snapshot in Slice 2; retain input fixture generation. Never overwrite tracked sample workbooks in tests. |
| `src/demo_data.py` | **Create** two different-header synthetic files, expected pair labels, capacity near-match, ambiguous pair and invalid records. Deterministic seed; test labels and no real data. |
| `src/utils.py` | **Retain/modify** warning, timestamp and formatting utilities; add export-cell escape helper with tests. |
| `tests/test_cleaner.py`, `test_matcher.py`, `test_calculations.py`, `test_validator.py`, `test_report_generation.py` | **Retain/modify** existing regression tests only for documented safety changes; expand assertions to row-level gates. |
| `tests/test_loader.py`, `test_column_mapper.py`, `test_attributes.py`, `test_candidate_retrieval.py`, `test_reconciliation.py`, `test_summary.py`, `test_security.py`, `test_workflow.py` | **Create** focused unit/integration/adversarial tests per [evaluation plan](09_TESTING_AND_EVALUATION_PLAN.md), including Streamlit `AppTest` upload/decision/undo/threshold reruns and final browser download smoke. Mock inference in ordinary unit tests. |
| `tests/test_llm_summary.py` | **Create P1** fake provider contract and fallback tests. |
| `data/evaluation/dev/`, `data/evaluation/held_out/` | **Create in Slice 1** synthetic inputs and identity/finance ground truth; seal product-family-disjoint held-out manifest before tuning. Version hashes and seed. |
| `scripts/evaluate.py` | **Create** CLI to run exact, lexical and hybrid systems on labels, output metrics/latency/config JSON. Must not count human corrections as model accuracy. |
| `README.md` | **Modify during implementation** to reflect actual commands, demo, measured evaluation, screenshots and limits. |
| `docs/ARCHITECTURE.md`, `TECHNOLOGY_GUIDE.md`, `CODE_WALKTHROUGH.md`, `AI_SYSTEM.md`, `DATA_CONTRACTS.md`, `TESTING_AND_EVALUATION.md`, `DEVELOPER_GUIDE.md`, `TECHNICAL_DEFENSE.md` | **Create and complete in P0** alongside corresponding slices, as specified in [11_DOCUMENTATION_PLAN.md](11_DOCUMENTATION_PLAN.md). Verify actual symbols, worked traces, concepts, setup and evaluation. |
| `docs/adr/0001-local-hybrid-matching.md`, `0002-human-approval.md`, `0003-optional-llm-summary.md` | **Create** concise decision records; update if implementation differs. |
| `data/sample_inputs/*`, `data/sample_outputs/*` | **Retain** tracked legacy demo artifacts for compatibility; new generated artifacts should be deliberately managed and documented. |

No existing source file is proposed for removal in P0/P1. Remove tracked `__pycache__`/`.pyc` only as a separate housekeeping change after checking repository policy; they are unrelated to this planning phase.

## Dependency graph

```mermaid
flowchart LR
 T01[01 Baseline + CPU trial] --> T02[02 Freeze fixtures/labels]
 T02 --> T03[03 Safe raw/mapping]
 T03 --> T04[04 Identity ledger]
 T04 --> T05[05 Snapshot finance/export; migrate callers]
 T05 --> T06[06 Independent lexical + semantic retrieval]
 T06 --> T07[07 Real Streamlit review]
 T07 --> T08[08 Held-out evidence + demo + full docs]
 T08 --> T09[09 P1 risk/mapping polish]
 T08 --> T10[10 P1 optional hosted claims]
```

## Sequential tasks

| ID / scope / effort | Objective and prerequisites | Files, instructions, tests, completion and risk |
| --- | --- | --- |
| T01 P0 1–2d, Slice 1 | Baseline and CPU feasibility; none. | Fresh venv; record Python/packages, run legacy 8-test suite and inspect generated sample. Install candidate encoder, pin downloaded revision, reload offline, run small bilingual trial and measure download size, cold/warm latency/peak RAM/fallback. Files: requirements/config/evaluation notes. Gate: reproducible baseline and measured model decision. Risks: wheels, network, memory. |
| T02 P0 1–2d, Slice 1 | Freeze labeled fixtures; T01. | `src/demo_data.py`, `data/evaluation/{dev,held_out}`, manifest and first documentation skeletons. Separate product families; label identity and finance eligibility, hard negatives, row provenance. Gate: immutable hashes/seed before scorer tuning. Risk: synthetic leakage. |
| T03 P0 2–3d, Slice 2 | Safe raw ingest and mapping; T02. | `loader.py`, `column_mapper.py`, `models.py`, `cleaner.py`, config/tests. Header-first CSV/XLSX, formula/archive limits, literal IDs, mapping gate, optional nulls. Gate: different-header files map and unsafe inputs fail. Risk: Excel representation and locale. |
| T04 P0 2–3d, Slice 2 | Attributes and identity ledger; T03. | `attributes.py`, `matcher.py`, `reconciliation.py`, tests. Evidence extraction, matrix, duplicate quarantine, exact acceptance, pair decisions/derived dispositions. Gate: equal-SKU 2 TB conflict and duplicates never accepted; alternatives remain. Risk: sparse descriptions. |
| T05 P0 2–3d, Slice 2 | Safe exact-to-export vertical slice; T04. | `calculations.py`, `validator.py`, `summary.py`, `report_generator.py`, `app.py`, `sample_data_generator.py`, tests/docs. Snapshot-only Decimal finance, declaration/basis gate, four-sheet sanitized workbook. Migrate **all** legacy callers in this task. Gate: sample report no longer prices duplicates/invalid rows; current snapshot required in every entry point. Risk: intentional five-sheet regression update. |
| T06 P0 2–3d, Slice 3 | Measurable candidates; T05. | `candidate_retrieval.py`, AI requirements, tests and AI guide. Independent top-10 token-sort/cosine, union/rerank, three eligible proposals, blocked evidence, run-wide fallback and cache key. Gate: fake-model tests plus dev-set ranking/latency; risk model truncation. |
| T07 P0 2–3d, Slice 3 | Real review UI; T06. | `app.py`, `reconciliation.py`, `tests/test_workflow.py`, docs. Three stages, accept/reject/undo, alternative selection, revision checks and download invalidation. Gate: AppTest reruns and browser download smoke; risk widget state. |
| T08 P0 3–5d, Slice 4 | Evidence, demo and full documentation; T07. | `scripts/evaluate.py`, fixtures, tests, README, all eight technical docs and ADRs. Run fair exact/lexical/hybrid held-out evaluation, inspect workbook, record measured result and worked traces. Gate: [13](13_ACCEPTANCE_CRITERIA.md) including AI-value claim gate; risk insufficient incremental recovery. |
| T09 P1 2–4d | Mapping/risk polish; T08. | Refine suggestions from measured errors, add risk visualization and fixture coverage. Tests: mapping/UI/export regression. Gate: improved clarity without changed safety contracts. Risk UX scope creep. |
| T10 P1 3–6d | Optional hosted fact selection; T08, owner data policy. | `llm_summary.py`, optional requirements, tests/docs. Model selects claim type/fact IDs; code renders values, with timeout/fallback. Gate: unsupported claims cannot display. Risk provider cost/privacy. |

T01–T08 total **15–24 developer days**; T09–T10 add **5–10 days** if both are chosen. P2 remains a separately scoped 8–20+ day range. Slice 1 exits with baseline/model feasibility and sealed labels; Slice 2 with safe exact-to-export for every caller; Slice 3 with actual semantic proposals and UI review; Slice 4 with held-out evidence, complete docs and reproducible demo. If the AI-value gate fails, the safe lexical workflow can be delivered as a functional fallback, but the AI demonstration is not accepted until a measured improvement is shown or the portfolio claim is revised with owner approval.
