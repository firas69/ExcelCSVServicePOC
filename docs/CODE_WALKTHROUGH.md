# Code walkthrough

For the current exact-to-export path, start with the [M03 source and cell trace](M03_RECONCILIATION_AND_EXPORT.md).

## M01 feasibility and fixture tools

| Entry point | Inputs, returns and side effects |
|---|---|
| `scripts.legacy_baseline.duplicate_trace() -> dict` | Displays the archived M01 measurement. The original M01 probe generated a workbook from the tracked CSVs and reopened it to inspect the duplicate's cell. M03 introduced `scripts.verify_exact_export.trace()` for live verification. |
| `src.demo_data.build_split(root: Path, split: str) -> dict` | Accepts `dev` or `held_out`, creates a new split directory, and returns its manifest. A local PRNG seeded with split and seed chooses identifiers and shuffles each source independently. In-memory keys identify records while shuffling. After CSV serialization the function replaces those keys with hash-bound coordinates and writes labels. Unknown splits raise `ValueError` and existing destinations raise `FileExistsError`. |
| `file_hash(path: Path) -> str`, `write_jsonl(path: Path, records: list[dict]) -> None` | Hashes literal bytes with SHA-256. Writes one sorted-key Unicode JSON object per LF-terminated line. These details determine reproducibility on Windows and Linux. |
| `scripts.label_review.review_packet(root: Path) -> str` | Recomputes file digests, indexes both CSVs by stable ID and returns Markdown joining each label to its source records. A changed file raises `ValueError`, a dangling coordinate fails lookup. The CLI writes the review packet. |
| `scripts.model_trial.fetch(directory: Path) -> dict` | Reads a commit-specific Hub tree, selects the CPU tokenizer, metadata, pooling configuration and safetensors weights. Checks size and Git blob SHA-1 or LFS SHA-256. Writes verified files via a temporary sibling and returns fetched payload and total artifact bytes. Re-running skips verified files. An interrupted partial file is replaced on retry. |
| `scripts.model_trial.trial(directory: Path) -> dict` | Sets offline mode, loads a local encoder on CPU, times first and repeated encoding, validates vector shape, normalization and determinism, and exercises a synthetic 500-by-500 score matrix. Opens an empty cache to observe missing weights and invokes token-sort scoring in the probe. Returns versions, cosine scores, timings and peak process memory. A load or validation failure makes the command fail. |

**Historical price trace.** In M01, the former matcher kept the first duplicate on each side for SKU-1020. The historical workbook stored 0.5458044649730561 in `Matched Products!K19` and displayed 54.6%. M03's sample trace verifies all four source records in Open Items.

**Benchmark trace.** A call to the generator's local `pair` helper records identity and pricing judgments using pre-shuffle keys. For the synthetic 2 L EUR quote the equivalent verdict survives serialization alongside `finance_eligible=false`. Open either split's review packet and find “EUR quote” to trace both original IDs, record ordinals, quantities and currencies.

## M02 import and mapping

| Source and entry point | Inputs, result and implementation |
|---|---|
| `src/config.py`, `ImportProfile(decimal, delimiter, encoding)` | A frozen configuration validates the decimal separator convention, CSV delimiter and decoding. Module constants hold the byte, shape and cell bounds, required fields and nullable fields for each side. |
| `src/loader.py`, `load_raw(upload, filename=None, sheet=None, *, profile=ImportProfile()) -> RawTable` | Accepts a trusted local path or a seekable binary upload. Rewinds uploads, reads at most the limit plus one byte, hashes the original bytes and dispatches on the supplied suffix. An uploaded filename is a display label. The first data worksheet is the default. Validates original headers before creating any DataFrame. |
| `_csv_rows(data, profile)` | Streams decoded physical lines into Python's strict CSV reader. A quoted multiline field belongs to one data record. A logical-record character budget accounts for doubled quote characters, and cell, column and record limits are enforced as the reader yields records. |
| `src/xlsx_reader.py`, `read_sheet(data, selected) -> (title, names, rows)` | `_parts` checks ZIP metadata and the package type. `_scan_part` streams worksheet XML, checks declared and physical dimensions, increasing cell coordinates, text lengths and formulas, including on hidden sheets. Shared strings are length-checked. The selected sheet uses openpyxl's read-only cell types. Numeric XML tokens are retained for Decimal conversion. Parser failures become coded `InputError` exceptions with safe messages. |
| `src/models.py` | `RawCell` holds value and source type. `RawRow` holds source position and ordered cells. `RawTable` binds them to headers, filename, sheet, hash and profile. `MappingSuggestion` carries similarity, alias evidence, alternatives and status. `CanonicalProduct` links typed fields and `RowIssue` records to the original row. `CanonicalTable` retains source, mapping, digest and rows. Returned mappings are read-only. |
| `src/column_mapper.py`, `suggest_columns(raw, side)` | Case-folds headers, removes combining accents and normalizes separators. Checks aliases in the requested side's schema first. For unresolved headers, RapidFuzz compares against canonical names and aliases. Candidates scoring at least 80/100 and within five points of the best are retained. Multiple eligible fields, or two headers suggesting the same target, require a choice. Returned scores use 0–1. |
| `apply_mapping(raw, mapping, side) -> CanonicalTable` | Caller supplies the confirmed original-header-to-target dictionary. Validates field names, required coverage and unique targets before processing rows. Hashes a sorted JSON representation of the schema version, side, profile and confirmed pairs. Source IDs use the file digest and physical coordinate. A bad mapped identifier type raises `MappingError` with its position. |
| `src/cleaner.py`, `canonical_value(field, cell, profile, required)` | Returns a typed value and an optional issue. Uses the chosen decimal grammar for text and exact Decimal tokens for native Excel numbers. Nonnegative costs, positive selling prices, integral quantities and positive pack sizes are checked at this boundary. Bad values produce a null canonical field and a coded row error. Raw evidence remains available for correction. |
| `src/loader.py`, `load_table(file, required_columns, filename=None)` | Compatibility table loader. Uses `load_raw`, rejects nontext Excel SKUs, standardizes headers and checks the caller's fixed column list. The M03 report accepts snapshots only. |
| `scripts/import_trial.py`, `run_trial() -> list[dict]` | Constructs disposable CSV and XLSX inputs at the configured shape, measures load plus explicit mapping, and checks dimensions and row issues. Returns one measurement per format. |

**Executed trace.** Development catalog data record 7 has raw `Référence` = `NA` and `Coût actuel` = `8.00`. The explicitly selected aliases produce `sku="NA"` and `old_cost=Decimal("8.00")`. Its ID is `internal:8bd149359c65a0f917c38654adddacf374b75614dbe959233a96dd0969873087:csv:7`. With all seven development headers mapped, the mapping digest is `4ac7660238fb4d1e003d06cced10fb8d66c39c7a1dec6cbe0876b7f501f8a7ee`. At record 15 the original cost `TBD` produces `old_cost=None` and issue code `invalid_number`.

## M04 candidate execution

Follow normalized_text, VectorCache.encode, retrieve_candidates and ReconciliationLedger.set_proposals in that order. The development CLI demonstrates the full import-to-proposal path. The compatible SSD alternative, blocked capacity decoy and zero-vector fallback traces are documented in the [M04 walkthrough](M04_CANDIDATE_RETRIEVAL.md).

## M05 application flow

Read app.py main, _mapped, _review, _decide and _results in that order. ReconciliationLedger.review_state supplies a locked read-only view of decisions and dispositions. The walkthrough documents function inputs, outputs, widget keys and concrete AppTest traces. [M05 source guide](M05_REVIEW_WORKFLOW.md)

## M06 evaluation and demonstration

Follow scripts/evaluate.py configuration, freeze, verified_split, load_tables, candidate_measures and evaluate. The first fingerprint check precedes held-out label reads. Then follow scripts/demo.py demonstrate for format conversion, measured incremental selection, rejected conflict attempt, scripted acceptance, workbook export and stale-snapshot rejection. The [release guide](M06_EVALUATION_AND_RELEASE.md) documents parameters and metric denominators. The [demonstration](DEMONSTRATION.md) traces the selected source pair to workbook values.
