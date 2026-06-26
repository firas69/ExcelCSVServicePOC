# SupplierIQ implementation progress

Updated 11 December 2026. Mode is HUMAN_APPROVAL_REQUIRED. M01–M06 and P0 are complete within the documented controlled synthetic scope. P1 requires separate explicit authorization.

| Milestone | Status | Exit evidence or next action |
|---|---|---|
| M01 Baseline, model feasibility and frozen evaluation data | **Complete, T01 and T02 accepted** | Eight legacy tests reproduced, two offline CPU trials completed, both reviewed splits sealed. Closing regression passed all 12 tests. |
| M02 Source integrity and column mapping | **Complete, T03** | Both development schemas mapped, full-size parser trials passed, 46 regression tests passed. |
| M03 Exact reconciliation through financial export | **Complete, T04–T05** | All 80 tests passed. The app, sample generator and report API exclude all four SKU-1020 records from finance. |
| M04 Candidate retrieval | **Complete, T06** | 93 tests passed. Development recall@3 lexical 8/11, hybrid 11/11. Three added, zero lost. |
| M05 Human review and Streamlit UI | **Complete, T07** | 96 tests passed. Native Edge download reopened and verified. Threshold change removed the stale download. |
| M06 Evaluation and demo | **Complete, T08** | 99 tests passed in existing and fresh environments. Held-out hybrid 29/35 versus lexical 21/35, eight added and zero lost. AI-value gate passed. |

## M01 closeout and handoff

On 9 December 2026, the owner supplied the independent AI-assisted ChatGPT review, accepting identity, finance eligibility and invalidation under the documented conventions. The [detached seal](../data/evaluation/SEAL.json) binds the accepted manifest bytes. The [executed checks](TESTING_AND_EVALUATION.md) record the repeat CPU trial, regression and benchmark protocol. Use development records or independently authored fixtures to design rules, select models and tune thresholds. Held-out scoring belongs to M06 after configuration freeze.

At closure the new files are `data/evaluation/SEAL.json` and `docs/evidence/M01/cpu-trial-rerun.json`. The fixture tests now compare manifest and payload bytes with the seal. Updated the data contracts, evaluation record, developer guide, technical defense and this progress log. The seal is separate from the reviewed manifests, source records and labels so their hashes stay reproducible.

## M02 closeout

The bounded raw import path is now used by the existing app's `load_table` caller. Explicit mapping is available at the Python service boundary. Different-header development records carry source coordinates, typed values and row issues. Identifiers and optional nulls survive, incompatible mappings fail before conversion, and workbook limits and formula checks apply across sheets. All T03 acceptance checks passed. [Executed checks and limitations](TESTING_AND_EVALUATION.md#m02-verification)

Created `src/models.py`, `src/column_mapper.py`, `src/xlsx_reader.py`, `scripts/import_trial.py`, `tests/test_loader.py`, `tests/test_column_mapper.py` and the [M02 evidence record](evidence/M02/import-verification.json). Modified `src/loader.py`, `src/config.py`, `src/cleaner.py`, core requirements, README, progress log, architecture, data contracts, walkthrough, technology, developer, defense and evaluation guides. Read the [walkthrough](CODE_WALKTHROUGH.md#m02-import-and-mapping), [contracts](DATA_CONTRACTS.md#m02-import-contract) and [manual procedure](DEVELOPER_GUIDE.md#m02-import) in that order.

Implementation decisions beyond the provisional file list were a dedicated XLSX reader, a pinned defusedxml dependency for XML preflight, and a reproducible parser-cap trial. Column suggestions use lexical aliases and a documented ambiguity window. Development data and disposable inputs were used for mapping work. The held-out split remained reserved for integrity checks. The GUI currently uses its legacy fixed-header interface and can price duplicate SKUs. Changes to the UI entry point and finance/report callers are scheduled for M03.

## Historical M03 briefing

**M03 — Exact reconciliation through financial export (T04–T05).** Prerequisites are complete. Estimated effort is 4–6 developer days. Make every financial figure traceable to a unique accepted identity and compatible pricing basis. Group the identity ledger and migration of every finance/report caller into one milestone to close the duplicate-pricing defect across the app.

Create `src/attributes.py`, `src/reconciliation.py` and `src/summary.py`. Extend models and configuration, replace unsafe paths in `matcher.py`, `calculations.py`, `validator.py` and `report_generator.py`, migrate `app.py` and `src/sample_data_generator.py`, and update tests and technical guides. Use deterministic attribute evidence, the shared-namespace exact-match rule, one-to-one ownership, revision-checked events, immutable snapshots and Decimal arithmetic. The UI and sample generator must export through the same current snapshot.

Acceptance requires quarantine of duplicates and internal contradictions, blocking hard-conflict pairs while keeping valid alternatives, separate identity and pricing eligibility, agreed currency/tax/unit declarations, correct Decimal threshold edges, count reconciliation and a safe four-sheet workbook. Test both-sided duplicates through every caller, stale/idempotent writes and undo, exact-SKU conflicts, zero-cost and rounding cases, literal text and numeric workbook cell types by reopening actual output. Re-run the suite and verify the previously priced `SKU-1020` is excluded. Main risks are ambiguous product attributes, stale data reaching export and an overlooked legacy caller. Wait for `NEXT` before implementation.

## M03 closeout

Added `src/attributes.py`, `src/reconciliation.py` and `src/summary.py`. Reworked `src/matcher.py`, `src/calculations.py`, `src/validator.py` and `src/report_generator.py`. Migrated `app.py`, `src/sample_data_generator.py` and the historical probe. Updated `src/config.py`, `src/column_mapper.py` and core requirements. Added `scripts/verify_exact_export.py`, shared test fixtures, decision/concurrency and Streamlit integration tests. Migrated the matcher, finance, validator, loader/report integration and workbook tests.

Read the [M03 walkthrough](M03_RECONCILIATION_AND_EXPORT.md), [manual verification procedure](DEVELOPER_GUIDE.md#m03-manual-verification), [executed checks](TESTING_AND_EVALUATION.md#m03-verification) and [decision record](adr/0002-human-approval.md). The README, architecture, data contracts, technology guide, walkthrough and technical defense reflect the snapshot boundary. The [example workbook](evidence/M03/price_comparison_report.xlsx) and [JSON trace](evidence/M03/exact-export.json) came from the same synthetic run.

Implementation decisions included a pinned local ISO currency list, explicit tax-basis mapping, a new generated-demo directory to preserve historical artifacts, and a minimal mapping/declaration interface needed to migrate the real app. Finance and report entry points intentionally require a snapshot. The historical M01 command now displays its archived measurement. The app uses exact reconciliation. Review actions are available through the ledger service. Unknown product evidence and ephemeral session state remain limitations.

## Proposed M04 briefing

**M04 — AI semantic matching engine (T06).** Estimate 2–3 developer days. M01's pinned offline encoder and split seal, M02's canonical inputs and M03's identity gates and ownership are ready. Recover plausible cross-ID alternatives for review. Retrieval proposes pairs and records its evidence. The ledger retains approval authority.

Create `src/candidate_retrieval.py` and focused retrieval tests. Extend matching configuration, result types and ledger integration as needed. Update the AI guide, contracts, walkthrough, evaluation notes and progress log. Use normalized RapidFuzz token-sort and normalized multilingual MiniLM vectors with NumPy cosine on CPU. Search the same eligible pool independently at top 10 per method. Recompute scores for their union, rank with fixed 0.5/0.5 weights, and return the best three eligible candidates plus up to two blocked near-matches with provenance. Cap the unmatched pool at 500 per side. Cache vectors by text digest, normalization version and model revision. One model or invalid-vector failure switches the whole run to lexical fallback.

Verify ties, independent retrieval provenance, blocked decoys, available ownership, cache invalidation, zero/nonfinite vectors, run-wide fallback and the cap using deterministic fake vectors. Run local model checks and measure development-only ranking and latency. Run full regressions. Truncation, weak incremental recovery and CPU latency are the main uncertainties. M06 owns held-out scoring and the AI-value verdict. Wait for the owner's explicit `NEXT` before implementation.

## Historical M01 implementation record

Fixture preparation overlapped the dependency installation and CPU trial within M01. The model trial used its own disposable phrases. No benchmark labels were exposed to scoring or tuning.

Added `src/demo_data.py`, three scripts (`legacy_baseline.py`, `model_trial.py`, `label_review.py`), the two benchmark split directories and their review packet, fixture tests, AI requirements, M01 evidence, guides and the first architecture decision record. Modified core requirements and README. Reading order is [evaluation](TESTING_AND_EVALUATION.md), [walkthrough](CODE_WALKTHROUGH.md), [data contracts](DATA_CONTRACTS.md), [architecture](ARCHITECTURE.md), [AI](AI_SYSTEM.md), [technology](TECHNOLOGY_GUIDE.md), [developer guide](DEVELOPER_GUIDE.md), then [technical defense](TECHNICAL_DEFENSE.md).

The environment uses the available CPython 3.13.7. The historical review used 3.12.16. The model runs on CPU from a local, verified directory. The generated review material uses two literal CSV schemas so stable source coordinates can be audited before XLSX ingestion is implemented. The legacy application and tracked samples retain their previous behavior, including duplicate pricing. No commit, publication or benchmark accuracy claim was made.

## M04 closeout

Authorized by the owner's NEXT and follow-up Continue on M04. T06 is complete. Added src/candidate_retrieval.py, scripts/dev_retrieval.py, tests/test_candidate_retrieval.py, tests/test_retrieval_boundaries.py, docs/M04_CANDIDATE_RETRIEVAL.md and docs/evidence/M04/dev-retrieval.json. Modified src/reconciliation.py and requirements.txt. Updated README and the architecture, AI, contracts, walkthrough, technology, developer, defense, evaluation and progress guides.

The service independently retrieves lexical and cosine top ten over the same available pool, reranks their union, exposes three eligible and two blocked candidates, preserves provenance, and installs only eligible proposals under a revision check. Rejection memory, ownership, stale inference, empty pools and caps are covered. A model/vector failure produces one lexical fallback result. The session cache clears on a new ledger. No retrieval action approves a cross-ID pair.

All 93 tests passed in 22.61 seconds. The real offline development comparison recovered 8/11 true identity pairs lexically and 11/11 with hybrid, adding three and losing zero at equal display depth. Both showed 36 proposals. Cold hybrid took 18.478 seconds and cached hybrid 0.003428 seconds. Peak process working set was about 756 MiB. Existing exact approval stayed at one pair. The saved measurement includes the currency-conflicting equivalent pair in its identity denominator.

The principal limitation is model-family inference across translations. Four labeled model-variant negatives remain eligible and appear among hybrid suggestions. Human review must inspect their evidence. This is documented in the evaluation record and technical defense. The benchmark gain is a development reranking observation. M06 determines the held-out release verdict.

Implementation choices include an inclusive ambiguity boundary, colocated retrieval dataclasses, raw union evidence, a development measurement CLI, explicit NumPy dependency and operator trust in the previously verified local model directory. The walkthrough documents these choices and the source-to-proposal traces. Read the M04 guide, evaluation record and JSON evidence in that order. No change to milestone ordering was needed.

## Proposed M05 briefing

**M05 — Human review and three-stage Streamlit UI, T07.** Estimated effort is 2–3 developer days. Prerequisites M01–M04 are complete. Give the user a usable upload/map, reconcile/review and analyze/export flow while preserving source evidence and current snapshot ownership.

Modify app.py and supporting session/ledger integration where necessary. Add tests/test_workflow.py and update the UI walkthrough, developer guide, architecture, evidence and progress documents. Use existing Streamlit widgets/session state, retrieval service, revision-checked decisions and snapshot exporter. Keep the current report-byte invalidation boundary.

Expected behavior includes explicit mapping confirmation, visible retrieval/fallback mode, three options plus blocked evidence, scores and attribute differences, accept/reject/alternative/undo with reasons, current ownership/dispositions, finance declarations and thresholds, and a current downloadable workbook. Cache model/vectors per session and recreate the ledger on source/sheet/mapping change.

Execute Streamlit AppTest workflows for upload, mapping, review, reject/refill, accept, alternative and undo, stale actions, source/config changes and thresholds. Run the complete regression suite and a browser smoke check that downloads and reopens the workbook. Acceptance requires working three-stage navigation, enforced hard gates and one-to-one ownership, visible fallback, preserved evidence, correct count reconciliation and removal of stale download bytes after changes.

Risks include widget rerun state, CPU cold-start latency and incomplete attribute-family coverage. Display the evidence needed for reviewer judgment and keep the documented limitation visible. M06 remains responsible for held-out scoring and demonstration readiness.

Stop here under the owner's milestone approval rule. NEXT authorizes M05 directly.

## M05 closeout

Authorized by NEXT, with CONTINUE on 11 December 2026 retaining the same milestone scope. T07 is complete. Modified app.py, src/reconciliation.py and tests/test_exact_workflow.py. Added tests/test_workflow.py, scripts/verify_browser_workbook.py, docs/M05_REVIEW_WORKFLOW.md and the M05 evidence directory. Updated README, architecture, contracts, AI, walkthrough, technology, developer, defense, evaluation and progress guides.

The app provides three stages with sidebar source/mapping/pricing controls. Review shows candidates, blocked evidence, original/canonical values, scores, provenance and history. Accept, reject, alternative selection and undo require reasons and the rendered ledger revision. Source changes create a new ledger and clear vectors. Decision/configuration changes invalidate report bytes. Results show row dispositions, financial counts, deterministic facts, preview tables and the current workbook.

All 96 regression tests passed in 21.62 seconds. Four AppTest workflow cases passed in 6.62 seconds. The native Edge smoke used the pinned local model, downloaded the workbook and observed stale-download removal after changing the margin threshold. Reopened download assertions verified 33 approvals, four invalid duplicate rows, numeric finance cells and no formula/hyperlink cells. Browser regeneration was covered by AppTest after the browser session closed. The evidence JSON distinguishes these checks.

Implementation choices include persistent sidebar controls across stages, per-session model/vector ownership, revision-keyed candidate inputs and a public read-only ledger review_state view. The Computer Use skill supplied native browser access after the browser connector failed. The previous M04 parser limitation remains visible in review. Input parsing repeats on widget reruns, model cold loading adds latency, and browser-session decisions remain ephemeral.

Read M05_REVIEW_WORKFLOW.md, TESTING_AND_EVALUATION.md and evidence/M05/verification.json in that order. M01–M05 are complete. M06 remains the final P0 milestone and requires the owner's NEXT.

## Proposed M06 briefing

**M06 — Evaluation and demonstration readiness, T08.** Estimated effort is 3–5 developer days. Prerequisites M01–M05 are complete. Establish the P0 release verdict using reproducible measurements, a usable demonstration and verified technical documentation.

Create scripts/evaluate.py, focused evaluation tests, configuration/source fingerprints, evaluation JSON and demonstration instructions/assets. Update README, all technical guides, relevant decision records, acceptance checklist and progress report. Use the existing safe exact, equally normalized lexical and hybrid services, sealed manifests, local CPU model and four-sheet exporter.

Freeze and record the current development configuration before reading held-out labels for scoring. Verify source/manifest hashes. Compare all three treatments on the same eligible pool at three-option depth. Report exact-stage coverage, cross-ID recall, raw retrieval hits, labeled negatives, blocked evidence, proposals, added/lost hits, abstentions, latency and resources with explicit denominators. Preserve separate identity and pricing eligibility. Do not infer real-world accuracy or simulate human effort.

Run the complete regression suite, evaluation reproducibility checks and the demonstration workflow. Reopen final workbooks and verify documentation commands/links and source-to-result traces. Acceptance requires complete deliverables and an explicit verdict against every P0 gate. The AI-value gate requires at least one hybrid-only true cross-ID hit, positive net recovery and zero known hard-conflict pairs entering pricing.

The principal risks are synthetic generation overlap, incomplete family parsing and insufficient incremental recovery. Report any missed AI-value gate faithfully, preserve held-out isolation from further tuning and document any follow-up benchmark version requirements. No P1 work follows without separate authorization.

Stop under the owner's milestone approval rule. NEXT directly authorizes M06.

## M06 closeout and P0 handoff

Authorized by the owner's NEXT. Completed 11 December 2026. T08 and all six P0 milestones are complete within the documented synthetic and conservative-parser scope. The [release report](M06_EVALUATION_AND_RELEASE.md) and [ten-gate acceptance checklist](P0_ACCEPTANCE.md) contain the verdict.

Added scripts/evaluate.py, scripts/demo.py, tests/test_evaluation.py, docs/M06_EVALUATION_AND_RELEASE.md, docs/DEMONSTRATION.md, docs/P0_ACCEPTANCE.md, docs/adr/0003-frozen-evaluation.md and the M06 evidence directory. Updated README, the eight technical guides and this progress log. Application/scorer sources were hashed before held-out scoring and remained unchanged during evaluation. All original dataset seals and payload hashes verified.

Held-out recall@3 was lexical 21/35 and hybrid 29/35 with eight added and zero lost pairs. Both displayed 108 proposals. Seventeen parser-known hard-negative acceptance attempts failed and zero known hard-conflict pair entered pricing. Sixteen labeled negatives lacked a recognized conflict and eight appeared as hybrid proposals. Overall precision is unavailable with partial pair labeling. The controlled synthetic AI-value gate passed.

The existing environment passed 99 tests in 25.80 seconds. A newly installed isolated environment passed pip check, all 99 tests in 34.62 seconds and the unchanged frozen evaluation, reproducing hit sets and verdict. Fresh cold time was 12.73 seconds, warm encoder/retrieval 0.48 seconds and cached retrieval 0.014 seconds. The model stayed local and offline. Network access was approved solely for installing the pinned project dependencies in the new environment.

The mixed-format demonstration uses the independently reviewed pack-of-four tray pair at catalog worksheet row 13 and supplier CSV record 52. It verifies semantic-only top-ten provenance, scripted approval, conflict rejection, two-pair export/reopen and undo invalidation. Demo actions are explicitly scripted and excluded from model accuracy.

Read the release report, acceptance checklist, demonstration procedure, then the detailed M03–M05 guides and technical defense. Source/config/model hashes, both evaluation runs, full resolved dependency versions, test output, workbooks and row traces are saved under docs/evidence/M06. Documentation links and diff whitespace checks pass.

Implementation choices included a strict configuration freeze, null overall precision for incomplete pair labels, labeled-subset metrics, mixed-format transformed demo assets and a fresh installation repeat. Remaining limitations are synthetic shared patterns, six missed true top-three pairs, displayed negatives, incomplete family inference, 128-token truncation, 500-row retrieval caps and ephemeral session history. No P1 or hosted-provider work is authorized by this closeout.

## Optional P1 briefing

**P1 — Measured mapping/risk UI polish, T09.** Estimated effort is 2–4 developer days. Prerequisites are the completed P0 gates, a functional demo and the owner's explicit P1 authorization. Improve clarity using measured UI/mapping errors.

Expected files include app.py, focused mapping/workflow tests, demonstration assets and relevant guides/progress records. Use existing Streamlit controls, the current fact/risk data. Add a risk visualization only when it answers a concrete user question. Keep identity, pricing and snapshot contracts intact.

Verify selected improvements through targeted AppTest and regression checks, browser download behavior. Acceptance requires measured clarity improvements, reproducible assets and preserved safety contracts. Risks include UI scope expansion and selecting rules from already-scored held-out examples. Further matching-rule development must use development data with an explicitly versioned evaluation strategy.

P0 ends here. P1 requires explicit authorization. Hosted fact selection is a separate optional T10 decision requiring an approved data policy.

## Repository root relocation

At the owner's request, project contents moved from the nested excel_supplier_price_poc directory directly into ExcelCSVServicePOC. Source, tests, documentation, data, local model and both virtual environments moved together. Active setup instructions and planning handoff paths now identify the repository root. Historical review links retain their original commit paths.

Both virtual environments had activation paths and console launchers repaired. pip and Streamlit launchers work from the new root. Frozen application/model/configuration hashes and both sealed dataset payloads still match. Run all commands from ExcelCSVServicePOC.
Post-relocation verification passed all 99 tests in 95.28 seconds. All 161 local documentation links resolve, and git diff --check passed.
