# Benchmark data contracts

The M03 runtime adds a separate optional mapped `tax_basis` field, an explicit commercial declaration, run-scoped review actions and a revision-bound snapshot. The [M03 contracts and state transitions](M03_RECONCILIATION_AND_EXPORT.md) document exact signatures, evidence fields, disjoint row counts, finance eligibility, workbook sheet units and invalidation. Source row IDs keep the M02 format. Mapping schema version 2 includes tax basis.

M01 uses generated UTF-8 CSV with LF line endings. The app still consumes the legacy schema. Each split supplies one catalog, one supplier update and one run declaration. `HEADERS` in `src/demo_data.py` defines the two source schemas. A catalog record carries SKU, French product name, cost, selling price, currency, quote unit and optional model. A supplier record carries SKU, English description, cost, currency, quote unit and optional model. Preserve literal identifiers including `00123` and `NA`.

`manifest.json` binds the split, generator version, random seed, families, run declaration, source row counts and four file hashes. A pair label contains two row IDs, family, case, identity verdict, finance eligibility and reason. A row ID joins side, SHA-256 of the complete CSV, the literal `csv` and the one-based data record ordinal. Shuffling or editing a source invalidates its old coordinates. CSV readers must handle quoted records. A blank model means unknown.

Each split declares USD, tax-exclusive, per each, with comparable SKU namespaces. A pack in the product description is a packaged product variant. A quote prices one such item. The `basis_conflict` case has equivalent identity and a supplier EUR quote, so its finance verdict is false. Pair labels distinguish equivalent, non-equivalent and unresolvable. `row_labels.jsonl` separately identifies invalid rows and a supplier-only row. Ground truth enumerates known equivalents, selected hard negatives and ambiguous alternatives. The hard-negative counts cover the explicitly labeled near-pairs.

In both splits the catalog's `00123` is 1 TB, the same-SKU supplier record is 2 TB, and a different supplier ID describes the correct 1000 GB alternative. These are expected outcomes for later implementation. [Source and label review packet](../data/evaluation/LABEL_REVIEW.md)

## Conventions confirmed at independent review

In `m01-v1`, the generator assigns the two-character SKU `NA` explicitly in the declared shared namespace. Inspection of the original CSVs found it exactly once in each of the four files. The descriptions also corroborate the identity.

| Split | Catalog record | Supplier record |
|---|---|---|
| Development | #7, `NA`, Peinture 0.5 L | #25, `NA`, Paint 500 ml |
| Held-out | #19, `NA`, Encre 0.5 L | #26, `NA`, Ink 500 ml |

A blank identifier, or a token explicitly declared missing by a source, supplies no exact-identity evidence. The benchmark's literal-SKU declaration applies only to this dataset. This distinction matters when reading CSVs with libraries that infer missing values from strings.

For the benchmark's USD, tax-exclusive declaration, `each` prices one **complete catalogued product**. A quoted cost of 9.50 for a pack of four means USD 9.50 for the whole pack. A pack of eight is a different variant even when its quote unit also says `each`. Pack size participates in identity, and both quotes must use a compatible commercial basis for financial comparison.

## M02 import contract

The internal schema requires `product_name`, `old_cost` and `selling_price`. The supplier schema requires `product_name` and `new_cost`. Optional fields are listed in `src.config.OPTIONAL_FIELDS`. Unmapped or blank optional values yield `None`. Missing required mappings stop the import. Missing required values produce field-level errors on the source row. Text identifiers preserve their spelling, including leading zeros. A mapped numeric, Boolean or date Excel identifier requires a text replacement or an explicit decision to leave that field unmapped.

CSV defaults are UTF-8 with optional BOM, comma delimiter and dot-decimal text. Explicit options include Windows-1252, semicolon or tab delimiters and comma decimals. Grouping separators are unsupported. The same numeric text may have different meanings under different declared profiles. Native XLSX numbers retain their workbook value under either profile. Catalog/supplier rows carry the original headers and values through their parent table and raw-row reference.

Each input file is bounded to 10,000,000 bytes. XLSX allows at most 128 ZIP members and 50,000,000 total expanded bytes. Tables allow 50 columns, 4,096 characters per cell and 2,000 data rows. CSV coordinates count records after the header, including blank records when determining subsequent ordinals. A physically empty line yields no product. XLSX checks a physical window of 2,001 rows including the header, across all worksheets. Empty leading or intermediate worksheet rows consume that window and keep subsequent coordinates intact. Formatting far outside the table can therefore cause rejection. Selected worksheets must have text headers and consistent data width. A header-only table is valid.

## M04 candidate contract

RetrievalResult contains run_id, installed revision, mode, model_revision, eligible and blocked mappings, raw union evidence, ambiguity flags and degraded_reason. Candidate fields include both scores, hybrid rank, top-ten provenance, display rank, gate and parsed evidence. A top-two gap <= 0.05 is ambiguous. New source, sheet or mapping requires a new ledger and clears its vector cache. [Interfaces and failure contracts](M04_CANDIDATE_RETRIEVAL.md)

## M05 UI state contract

The app caches RetrievalResult by current ledger revision and a report tuple by approved snapshot digest. Action callbacks carry the run/revision displayed to the reviewer. Source identity comprises file SHA-256, sheet, mapping version and SKU namespace. Mapping confirmation is keyed by run ID. Pricing confirmation also includes currency and quote unit. [Lifecycle and invalidation](M05_REVIEW_WORKFLOW.md)

## M06 evidence contracts

config-freeze.json contains the pre-score configuration and source/model SHA-256 maps. held-out.json records immutable dataset identifiers, environment, exact coverage, candidate-level evidence, explicit denominators, added/lost pairs and a gate verdict. Partial pair labels produce null overall_precision with an explanatory reason. Demo trace.json labels actions as scripted and records the transformed XLSX coordinate, reviewed original label, snapshot/workbook hashes and serialized workbook rows. [Detailed contracts](M06_EVALUATION_AND_RELEASE.md)
