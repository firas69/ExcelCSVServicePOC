# M05 review workflow

Implemented 10 December 2026 under the owner's NEXT authorization. The Streamlit application now provides Upload and map, Review, and Results and export. Sources, mappings and finance settings remain in the sidebar across stages so widget state remains available on every rerun.

## Files and responsibilities

| Component | Behavior |
| --- | --- |
| app.py, main | Render stages, validate sources/configuration, create and invalidate the session run |
| _mapped(upload, side) | Parse CSV/XLSX under explicit import settings, suggest column mappings, apply selected mappings |
| _start() | Mark reconciliation started and navigate to Review |
| _review(ledger) | Retrieve candidates when the ledger revision changes, render evidence and decision controls |
| _product_evidence(product, side) | Show row coordinate, SKU, name, original source cells, canonical fields and extracted attributes |
| _decide(request) | Apply a revision-bound action in a Streamlit callback and invalidate report/candidate caches |
| _dispositions(ledger) | Show each source row's current disposition and validation issues |
| _results(snapshot) | Generate, preview and download the four-sheet workbook from the current snapshot |
| _reset_run() | Close the old ledger and clear identity-dependent session state |
| ReconciliationLedger.review_state() | Return revision, dispositions, history and active undo targets under one lock |
| tests/test_workflow.py | Exercise review, alternative selection, reject/refill, undo, source/config changes and stale actions |
| tests/test_exact_workflow.py | Preserve mixed XLSX/CSV exact-export behavior through the new navigation |

## Session state and callbacks

Streamlit reruns the Python script after widget changes. The ledger, encoder, vectors, retrieval result and generated report live in session_state. Source identity consists of file hashes, worksheet choices, mapping versions and SKU namespace. A change closes the old ledger and clears proposals, vectors, report bytes and the started flag. The loaded encoder can survive because its model weights contain no source text.

Mapping confirmation uses the run ID in its widget key. Source or mapping changes therefore require fresh confirmation. Pricing confirmation uses run ID, currency and quote unit. A basis change preserves identity decisions while invalidating finance. Withdrawing confirmation removes access to report generation.

Candidate buttons capture the displayed run ID and ledger revision in a ReviewAction. The callback executes before the next normal script pass. This preserves stale-action detection even if a concurrent decision changes the ledger before the click arrives. The callback clears generated report bytes, applies the action, and removes the retrieval result. The next Review pass retrieves from the updated pool and fills vacant proposal slots.

Each action requires a nonblank reason. The UI disables empty-reason buttons and the ledger independently validates every request. Blocked candidates expose evidence without an acceptance control. An alternative is accepted through its own candidate button. Undo targets an active accept, auto_exact or reject event. The ledger rejects undo when later ownership makes it unsafe. History preserves prior events and reasons.

## Review and result behavior

Review shows retrieval mode, approval/proposal/invalid counts, one catalog product selector, up to three eligible alternatives and two blocked near-matches. It shows lexical score, cosine similarity, rank, top-ten provenance and close-score ambiguity. Source values and parser evidence are available in expanders. The existing translated-family limitation is stated beside the review controls.

The default uses the local M01 model directory .venv/model-e8f8c21. Model/vector failures display lexical fallback with its reason. The user can explicitly deselect semantic retrieval. Retrieval occurs inside a spinner and reuses the session's vectors. The 500-per-side cap raises a visible error. Source validation can still be inspected through the sidebar.

Results include per-side row dispositions, approved and financially eligible counts, risk counts, deterministic summary, approved/open-item tables and workbook download. The cache contains snapshot digest, report data and bytes. Every rerun compares the current digest before exposing a download. Decisions clear it in the callback. Retrieval can increment the ledger revision after the initial finance snapshot, so Review also checks revision before retaining cached bytes.

Financial calculations, identity conflicts, one-to-one ownership and safe workbook serialization reuse the existing services. A zero-eligible-finance state explains that identities and pricing basis require review.

## Technologies and choices

Streamlit supplies accessible standard form controls, containers, tables and session state. Radio navigation implements the three stages without introducing another UI framework. The sidebar retains input widgets while navigating so Streamlit widget cleanup cannot erase source configuration. pandas formats workbook preview tables. openpyxl reads the generated bytes for the preview. Decimal continues through the domain financial pipeline.

The read-only review_state method keeps app.py out of the ledger's private collections. It returns immutable disposition views and event tuples under the lock. It lists active undo targets, while the action service remains the authority on whether undo is currently permitted.

Widget keys include run/revision/pair identity. After a decision, reasons and selected-product state may reset with the new revision. This prevents a reason drafted for a stale proposal from being silently reused. Decisions remain ephemeral and the app discloses browser-session lifetime. Persisted multi-user history remains outside P0.

## Verification and manual procedure

Run from ExcelCSVServicePOC.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
~~~

Upload examples/demo/exact/current_catalog.xlsx and supplier_price_update.csv. Inspect both mapping expanders and declare the shared SKU namespace. Confirm mappings and tax-exclusive USD/each pricing. Run reconciliation. Inspect retrieval mode, row counts and blocked evidence. On a cross-ID example, enter a reason, reject one option, choose another and inspect history. Undo the acceptance and verify the row returns to review.

Generate a report in Results and export. Download and reopen the workbook. Check the four sheets, numeric finance cells and invalid SKU-1020 rows. Change a threshold and verify the download disappears. Regenerate, then change the source mapping and verify that a new run requires confirmation.

Automated tests use disposable fixtures. The SSD trace has an internal 1 TB product, a blocked same-SKU 2 TB supplier and four 1 TB alternatives. Rejecting the first option refills three choices. Accepting the second remaining choice creates one approved workbook row. Undo removes approval and clears cached bytes. A concurrent rejection injected between render and click makes the old Accept action fail as stale.

The exact-export AppTest uploads mixed formats, verifies 33 approved/priced identities and 14 flagged pairs, excludes duplicated SKU-1020 records, changes thresholds, regenerates and changes namespace. Additional tests cover currency confirmation, mapping changes, source reupload, cache clearing and confirmation withdrawal. The executed outcome and browser record are in TESTING_AND_EVALUATION.md.

## Limits and remaining milestone

The translated-family parser limitation from M04 remains visible. Similarity scores support review and do not establish product identity. Cold model loading can take several seconds. Input parsing currently runs on each widget rerun, bounded by P0 input limits. Large histories may make the review page longer. The local model directory is trusted as the M01 verified artifact.

M06 owns held-out evaluation, the AI-value verdict, final demonstration assets and documentation verification. M05 introduces no benchmark scoring changes.
