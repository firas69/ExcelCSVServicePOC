# SupplierIQ setup and reproduction

Run from `ExcelCSVServicePOC/` in PowerShell. The tested interpreter is Windows x64 CPython 3.13.7. The first installation and pinned model fetch require network access. The offline trial uses local files. Keep the venv and weights outside source control.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m scripts.legacy_baseline
.\.venv\Scripts\python.exe scripts/model_trial.py fetch .venv/model-e8f8c21
.\.venv\Scripts\python.exe scripts/model_trial.py trial .venv/model-e8f8c21
```

The legacy probe displays the archived M01 JSON. For a current workbook trace run `python -B -m scripts.verify_exact_export`. To compare fixture bytes in a new location, run `python -B -m src.demo_data .venv/fixture-check`. Choose a fresh destination on repeat runs. Pytest already performs this comparison in a temporary directory. A changed source digest requires new labels, coordinates and a new review. Regenerate the readable join with `python -B -m scripts.label_review`.

If dependency resolution fails, confirm Python architecture and check the installer's first error. If a download stops, re-run the pinned fetch against the same directory. If an offline trial fails to load, check that the fetch completed, verify the environment with pip check and rerun the probe. Record any failure alongside successful measurements. Both the model and trial inputs are local during encoding.

For a read-only check of the sealed benchmark, run the commands below. Compare the two printed digests with the [review seal](../data/evaluation/SEAL.json). The test also checks the eight underlying files against the reviewed manifest entries.

```powershell
Get-FileHash -Algorithm SHA256 data/evaluation/dev/manifest.json,data/evaluation/held_out/manifest.json | Format-List Path,Hash
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider tests/test_demo_data.py::test_reviewed_manifests_and_payloads_match_seal
```

Use `data/evaluation/dev/` or separately authored fixtures for model selection, threshold tuning and matching-rule development. The generated review packet includes both splits and serves review and integrity checks only. Keep the selected configuration fixed for held-out evaluation. See the [evaluation protocol](TESTING_AND_EVALUATION.md).

## M02 import

Install the updated core requirements in the project venv. From the project directory, start its Python interpreter and run this example. The explicit mapping represents the columns selected for this development file.

```python
from src.loader import load_raw
from src.column_mapper import apply_mapping, suggest_columns

raw = load_raw("data/evaluation/dev/internal.csv")
suggestions = suggest_columns(raw, "internal")
print([(s.source_header, s.target_field, s.status) for s in suggestions])
mapping = {"Référence": "sku", "Désignation": "product_name", "Coût actuel": "old_cost",
           "Prix de vente": "selling_price", "Devise": "currency", "Unité de prix": "price_unit",
           "Modèle": "model"}
table = apply_mapping(raw, mapping, "internal")
print(table.rows[6].fields["sku"], table.rows[6].fields["old_cost"])
# NA 8.00
```

For XLSX, pass `sheet="Tarifs"` when that is the target worksheet. For a semicolon CSV with comma decimals, pass `profile=ImportProfile(decimal="comma_decimal", delimiter=";")` from `src.config`. Keep the original source header as the key when correcting a suggestion. Unmapped optional columns may be omitted. For a new supplier header, extend its aliases in `src.column_mapper.ALIASES` and add a dedicated mapping test using development or independently authored examples.

Run `python -B -m scripts.import_trial` in the project venv for the 2,000-row shape trial.

## M03 manual verification

1. Install the updated core requirements, including the pinned ISO 4217 list. Start `python -m streamlit run app.py`. Upload the tracked XLSX catalog and CSV supplier update.
2. Inspect the suggested fields, confirm shared SKUs for these synthetic inputs, and confirm USD, tax-exclusive, per each. Generate the report. Expect 33 approved identities, 33 priced pairs and 14 flagged pairs.
3. Download and reopen the workbook. Inspect SKU-1001 at Approved Matches row 2. Its new cost is USD 13.25 and its displayed new margin is 47.0%. Filter Open Items for SKU-1020 to see four quarantined source records.
4. Change the margin threshold. The old download disappears. Generate again and compare the digest, run ID and revision in Summary. The run and identity revision stay fixed. Changing the namespace starts a fresh run and requires confirmation.
5. Run `python -B -m src.sample_data_generator --output-dir .venv/m03-demo` to exercise the independent file producer and inspect its output. `python -B -m scripts.verify_exact_export` uses the tracked CSVs in memory. Tests for rejected proposals, concurrent ownership and undo are in `tests/test_reconciliation.py`.

## M04 manual verification

Run the two PowerShell commands in the [M04 reproduction procedure](M04_CANDIDATE_RETRIEVAL.md#reproduction-and-evidence). Inspect dev-retrieval.json for mode, hashes, per-candidate scores, added/lost pairs and separate timing measurements. Supply the M01 verified local model directory. Use retrieve_candidates with embedder=None to exercise lexical fallback. Every accepted candidate requires the current result revision and a reason.

## M05 manual workflow

Follow the [M05 manual procedure](M05_REVIEW_WORKFLOW.md#verification-and-manual-procedure) to upload mixed formats, confirm mappings, review candidates, undo and download. Run `python -B -m scripts.verify_browser_workbook docs/evidence/M05/browser-report.xlsx` in the project virtual environment to reopen the saved browser download and assert sheet structure, duplicate exclusion, numeric finance cells and safe cell types.

## M06 frozen reproduction

Use the tagged-checkout command in [the release report](M06_EVALUATION_AND_RELEASE.md#reproduce-at-eval-baseline) with the saved freeze and a fresh output directory. Any application/scorer/model-byte drift fails before scoring. Keep the original evidence. To reproduce installation, create a separate environment, install both requirements files, run pip check and the complete pytest command, then rerun the frozen evaluator with the existing verified local model.

The benchmark has now been scored. Use development data for subsequent rule/model changes and disclose a new independently reviewed held-out benchmark for a fresh unbiased claim. The scripts.demo command produces catalog.xlsx, supplier.csv, reviewed-demo.xlsx and trace.json. [Demonstration procedure](DEMONSTRATION.md)

The release check creates its disposable environment under .venv/release-check to keep packages outside source control. Network approval was required because the sandbox blocked pip. Inference continues from local model files. The requirements pin direct dependencies and the evidence records all resolved transitive versions.
