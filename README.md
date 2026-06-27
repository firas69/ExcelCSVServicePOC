# SupplierIQ

SupplierIQ compares an internal catalog with a supplier quote in a local Streamlit app. A supplier can reuse a product code for a different drive capacity while the correct replacement arrives under a different code. SupplierIQ blocks recognized conflicts, proposes candidates for review and exports prices and gross margins for approved, financially comparable pairs.

This is a local POC with session-only decisions and controlled synthetic evidence.

| Included POC | Purpose and entry point |
| --- | --- |
| Exact reconciliation and finance | Import CSV/XLSX, quarantine invalid rows, reconcile shared SKUs and export through app.py. scripts.verify_exact_export checks the report API. |
| Assisted matching | Independent lexical and multilingual semantic retrieval, source evidence, human acceptance/rejection and undo in the Review stage. |
| Evaluation and demonstration | scripts.evaluate reproduces the sealed benchmark. scripts.demo traces an incremental letter-tray match. |

## Setup and run

The tested platform is Windows x64, CPython 3.13.7 and PowerShell. Start in the repository root, beside app.py. Core dependencies include pytest. AI packages enable local semantic retrieval.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -m scripts.model_trial fetch .venv/model-e8f8c21
.\.venv\Scripts\python.exe -B -m streamlit run app.py
~~~

Open the localhost address printed by Streamlit. The first fetch requires network access and verifies pinned model files. The app expects sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 at revision e8f8c211226b894fcb81acc59f3b34ba3efd5f42 in .venv/model-e8f8c21. Inference uses CPU. Unavailable weights or AI libraries produce a visible lexical fallback.

No API keys or credentials are required. After installation and download, these optional environment variables explicitly select offline operation.

~~~powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
~~~

## Walk through the interactive demo

Use docs/evidence/M06/demo/catalog.xlsx as Current catalog and docs/evidence/M06/demo/supplier.csv as Supplier update. These synthetic files contain 40 catalog products and 74 supplier rows, with French and English headings.

1. Upload both files. Inspect Internal import and mapping and Supplier import and mapping. Confirm the product name, identifiers, current cost, new cost and selling price fields.
2. Enable Both files use the same SKU namespace and confirm both mappings. Leave Use local semantic model enabled. Declare USD, each and tax-exclusive pricing. Here each means one complete catalogued product unit, including its stated pack quantity.
3. Run reconciliation and check the Hybrid retrieval status. Open Review and select catalog worksheet row 13, the pack-of-four letter tray.
4. Inspect supplier record 52, Pack of 4 Letter tray. The controlled benchmark confirms this candidate appears within the hybrid review depth and outside the lexical top ten. Review both pack quantities and source evidence.
5. Inspect a blocked alternative and its conflict reason. Return to the compatible tray, enter a reason and Accept. Proposals require an explicit decision before they enter finance.
6. Open Results and export, generate the report and download it. The exact-match pair plus the accepted tray produce two approved/priced pairs. For the tray, cost changes from 8 to 9.5 at a selling price of 15. New gross margin is displayed as 36.7%, down ten percentage points.
7. Undo the acceptance or change a pricing threshold. The previous download becomes unavailable until a current report is generated.

The [demonstration guide](docs/DEMONSTRATION.md) explains the source-to-cell trace and claim boundaries.

| Workbook sheet | Contents |
| --- | --- |
| Summary | Source/configuration metadata, counts and evidence-linked statements |
| Approved Matches | Approved identities, pricing eligibility, numeric financial values, flags and evidence |
| Open Items | Pending/invalid records with source coordinates and issues |
| Audit Trail | Exact/reviewer events, revisions, reasons and undo targets |

A changed decision, declaration, mapping or relevant threshold invalidates the previous download. Regenerate the report after changes.

## Checks and other demos

The following commands use the installed environment and pinned local model. Choose fresh output directories for reproductions.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m scripts.verify_exact_export
.\.venv\Scripts\python.exe -B -m scripts.model_trial trial .venv/model-e8f8c21
.\.venv\Scripts\python.exe -B -m scripts.evaluate score --model-path .venv/model-e8f8c21 --freeze docs/evidence/M06/config-freeze.json --output .venv/reproduced/held-out.json
.\.venv\Scripts\python.exe -B -m scripts.demo --model-path .venv/model-e8f8c21 --output-dir .venv/reproduced/demo
~~~

Pytest covers imports, identity decisions, Decimal finance, retrieval, safe workbook serialization and Streamlit reruns. The release suite contains 99 tests. The exact-export command exercises the migrated report path. The CPU trial reports offline encoding, timing, memory and missing-model behavior.

The frozen evaluator verifies application/scorer/configuration/model bytes before scoring. Preserve the original freeze and results. Investigate a mismatch against the frozen revision. Development and tuning use development data. The held-out benchmark has already been scored and shares synthetic generation patterns with development data.

At three-option depth, the saved controlled synthetic benchmark recovered 21/35 eligible true cross-ID pairs lexically and 29/35 with hybrid retrieval, adding eight and losing zero. Both modes displayed 108 suggestions. Eight labeled negatives appeared among hybrid suggestions. The parser recognized conflicts in 17 of 33 labeled negatives and rejected all 17 attempted acceptances. The remaining 16 expose attribute extraction limits. General real-world accuracy and overall proposal precision are unmeasured. [Evaluation and limitations](docs/M06_EVALUATION_AND_RELEASE.md)

scripts.demo produces the 40-catalog/74-supplier letter-tray demo derived from reviewed benchmark inputs. Upload its catalog.xlsx and supplier.csv. The incremental example is catalog worksheet row 13 and supplier CSV record 52. The scripted trace has two approved/priced pairs and verifies stale snapshot rejection after undo. [Detailed demonstration](docs/DEMONSTRATION.md)

The original data/sample_inputs/current_catalog.* and supplier_price_update.* examples remain for exact matching. data/sample_outputs preserves the historical legacy report for comparison. Current exports use the four-sheet writer.

## Architecture and code map

app.py owns session state. Bounded loaders and explicit mappings produce source-preserving records and attribute evidence. Exact reconciliation creates the identity ledger. Retrieval proposes candidates for unmatched valid rows. Revision-checked review actions update the ledger. A current ApprovedSnapshot binds approved pairs to pricing declarations and thresholds. Decimal calculations feed one workbook writer and deterministic evidence-linked statements.

| Location | What to review |
| --- | --- |
| app.py | Upload/mapping, model status, review actions, report invalidation and download |
| src/loader.py, src/xlsx_reader.py | CSV profiles, archive limits, formulas, physical coordinates and numeric identifier rejection |
| src/column_mapper.py, src/models.py | Field contracts, mapping aliases and source records |
| src/attributes.py, src/matcher.py | Evidence, contradictions and hard pair conflicts |
| src/reconciliation.py | Exact identity, row dispositions, supplier ownership, revision checks, reject/undo and snapshots |
| src/candidate_retrieval.py | Independent top-ten searches, weighted union ranking, vector cache and fallback |
| src/calculations.py, src/report_generator.py, src/summary.py | Decimal finance, safe XLSX serialization and deterministic facts |
| tests/ | Regression and UI checks |
| data/evaluation/ | Reviewed labels, manifests, payloads and seal |
| docs/evidence/M01–M06/ | CPU/import/export/browser evidence, frozen configuration and scored results |
| docs/planning/, docs/review/, docs/adr/ | Historical specification, finding dispositions and design decisions |

Inputs are capped at 2,000 rows and retrieval pools at 500 per side. Formula-bearing workbooks and numeric XLSX identifiers are rejected. Literal CSV IDs such as 00123 and NA survive import. Duplicate keys and contradictory rows are quarantined. Declare shared SKUs only when identifiers belong to a common namespace. Known capacity/model/contextual-pack/comparable-reference conflicts block acceptance.

Scores rank suggestions and are not probabilities. Every cross-ID acceptance requires a reason. A supplier row has one accepted owner. Stale/repeated actions fail or are handled idempotently. Identity approval and financial eligibility are separate. Unresolved currency, tax or quote-unit conventions prevent financial metrics. The writer neutralizes untrusted text and verifies formula/hyperlink safety.

The POC has no durable history, concurrent-user service, authentication or multi-supplier workflow. Attribute extraction can miss conflicts across translated product families. Descriptions require human review. Gross margin uses declared unit costs and selling prices without freight, demand or inventory optimization.

## Troubleshooting and detailed documentation

For lexical fallback, read the visible reason, check AI requirements and pinned weights, then restart. For CPU trial failures, check Python architecture and pip check. For import failures, inspect worksheet, encoding, delimiter, decimal profile and required mappings. Use text identifiers and values-only, macro-free workbooks. Inspect Open Items for quarantined records.

For a missing download, finish the review, confirm pricing and regenerate.

Read the [architecture](docs/ARCHITECTURE.md), [code walkthrough](docs/CODE_WALKTHROUGH.md), [AI design](docs/AI_SYSTEM.md), [data contracts](docs/DATA_CONTRACTS.md), [technology guide](docs/TECHNOLOGY_GUIDE.md), [developer guide](docs/DEVELOPER_GUIDE.md), [testing record](docs/TESTING_AND_EVALUATION.md) and [technical defense](docs/TECHNICAL_DEFENSE.md) for detail. The [progress log](docs/IMPLEMENTATION_PROGRESS.md) records milestone work. Planning/review statements about missing dependencies or unsafe legacy paths describe the earlier baseline. [P0 acceptance](docs/P0_ACCEPTANCE.md) states the implemented scope.
