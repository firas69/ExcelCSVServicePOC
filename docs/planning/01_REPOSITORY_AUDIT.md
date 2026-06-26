# Repository audit and current architecture

Inspected tracked source, README, requirements, five tests, sample generator and sample input/output locations in `excel_supplier_price_poc/`. The Git working tree was clean before planning. The repository has no `AGENTS.md` or existing `docs/` directory. Generated `.pyc` files and sample workbooks are tracked. Source-specific statements below are verified by inspection; operational claims are distinguished from tests.

The checked-in sample CSVs each contain 43 data rows. Their headers exactly match the strict schemas documented in the README; they do not exercise heterogeneous mapping. The generator includes duplicate and invalid records, but no labeled cross-identifier semantic ground truth. The independent review also reproduced a report where duplicated `SKU-1020` has a computed margin, leading-zero CSV IDs lose zeros, and the Streamlit download disappears on a threshold rerun. Its separate Python 3.12 suite reported 8 passed. These runtime results were **not** rerun in this workspace: its Python 3.13 lacks pandas and pytest. Source inspection confirms the paths that can produce these effects.

```mermaid
flowchart LR
  U[Streamlit app.py] --> L[src/loader.py<br/>read CSV/XLSX; exact headers]
  L --> R[src/report_generator.py<br/>prepare_report_data]
  R --> C[src/cleaner.py]
  C --> M[src/matcher.py<br/>normalized SKU inner merge]
  M --> F[src/calculations.py]
  F --> V[src/validator.py]
  V --> W[src/report_generator.py<br/>pandas ExcelWriter + openpyxl]
  W --> U
  G[src/sample_data_generator.py] --> R
```

| File | Verified responsibility and interface | Reuse and changes required |
| --- | --- | --- |
| `README.md` | Usage, strict schemas, current limitations, five sheets | Retain; later update against actual implementation. |
| `requirements.txt` | Lower bounds for pandas, openpyxl, Streamlit, pytest; no lock or model deps | Add only selected dependencies and tested constraints in implementation. |
| `app.py` | `main()` uploads two files, sets `Thresholds`, invokes report once, previews data, downloads bytes; all intermediate state is local to a rerun | Retain Streamlit; add explicit staged state and review actions. |
| `src/config.py` | Required-column lists, output/sample paths, frozen `Thresholds` | Retain defaults; define canonical required/optional fields and validated matching config. |
| `src/loader.py` | `load_table` reads CSV or Excel, trims/collapses header whitespace, enforces exact required names; reads first worksheet by default. Direct calls accept `.xlsm`, `.xltx`, `.xltm`, while UI limits selection to CSV/XLSX. | Split raw load from mapping validation; narrow extensions, inspect formula/type and preserve CSV record ordinal or actual worksheet row. |
| `src/cleaner.py` | `normalize_sku` uppercases/strips whitespace; cleaners coerce numbers and append warnings | Reuse string/numeric utilities; add IDs, attribute extraction and hard invalid-state rules. |
| `src/matcher.py` | `match_products` marks duplicate keys, then `drop_duplicates(keep="first")`, inner merges on normalized SKU, returns `MatchResult` frames | Preserve exact-normalization behavior as baseline; replace first-row selection with duplicate quarantine and ledger. |
| `src/calculations.py` | `calculate_matched_metrics` derives differences and old/new margin; division by zero yields missing | Reuse formulas after an approved-pairs gate; validate negative/zero/nonfinite inputs. |
| `src/validator.py` | Business warnings/status; shapes missing/new/review frames; review deduplicates by source/SKU/warnings | Reuse threshold ideas; use row IDs and separate match state from business status. |
| `src/report_generator.py` | `prepare_report_data` orchestrates all steps; `write_excel_report` emits Summary, Matched Products, Missing From Supplier, New Supplier Products, Review Required; `_format_workbook` applies color/number formats | Preserve formatting helpers; consume a reconciled snapshot, add provenance and safe cell export. |
| `src/sample_data_generator.py` | Creates fixed synthetic CSV/XLSX and sample report, including duplicates, invalid costs, missing SKUs | Keep legacy fixtures; add separate labeled AI demonstration/evaluation fixtures. |
| `src/utils.py` | Warning combination, timestamp, directory creation, column widths | Reuse small helpers; avoid semicolon warnings as sole machine-readable state. |
| `tests/` | Five modules test cleaning, exact grouping, basic formulas, validator flags, sheet names | Keep as regression tests, adjust only for intentional safety changes, expand at service boundaries. |

## Specific findings

1. **Duplicate contamination, confirmed in code.** `_mark_duplicates` marks all repeated nonempty normalized SKUs, yet `current_first` and `supplier_first` keep one of each. If a duplicate key occurs on both sides, one arbitrary pair enters `matched` and financial calculations. If only one side has duplicates, the first may still enter whenever the opposite key exists. The duplicate rows also appear in `invalid_rows` and sometimes missing/new groups, so counts and review display can overlap. The current matcher test only covers duplicate keys absent from the opposite file.
2. **Identifier assumption.** Exact matching requires equal normalized SKUs; `normalize_sku` only removes whitespace and changes case. It neither bridges supplier identifiers nor checks names, units, models or packaging. A shared but misassigned SKU can still be matched.
3. **Unmatched reintroduction.** Missing/new rows are derived from SKU-set differences and flattened into display tables. There is no stable pair ledger or input-row ID. A semantic match cannot safely remove and reclassify those rows without redesign.
4. **Row identity.** Cleaning copies the DataFrame but retains its incidental pandas index. Merges and result `reset_index` discard input position; duplicate review rows can collapse in `build_review_required` because it deduplicates by `Source`, `SKU`, `Warnings`.
5. **Financial validity.** A row with `NaN` cost may remain in Matched Products with Invalid Data status. Zero selling price is flagged; negative costs/prices/quantities, infinities, mixed currencies, and unit pack mismatch have no explicit validation. `Cost Change %` is missing for zero old cost. No tax or currency contract is stated. Workbook formatting hardcodes `$`.
6. **Reporting.** `ReportResult` has no match method, candidate evidence, decision actor/time, or pending/rejected set. Summary counts are row/display based and can overlap. `write_excel_report` writes string data through pandas/openpyxl without explicit formula neutralization.
7. **UI and failures.** The button triggers processing in one rerun; there is no `st.session_state` workflow. A blanket `except Exception` displays the raw exception text. Loader has no explicit size, sheet, encoding, or duplicate-header policy.
8. **Tests.** No loader, review-state, conflicting-attribute, export-safety or end-to-end state tests. Attempted `python -m pytest -q` here; it did not execute because `pytest` is absent from Python 3.13. The independent review reports 8 passing legacy tests under Python 3.12, pandas 2.2.3 and 3.1.2, but model inference and proposed workflow remain unmeasured. T01 must reproduce baseline and measure local CPU feasibility.

Current report data can show warnings while still exposing unsafe matched rows. The implementation must make `approved_pairs` the only financial input and establish disjoint, row-ID-based reconciliation categories. No application source was changed during this planning phase.
