# Risks, assumptions and open decisions

| ID | Status | Decision / risk and response |
| --- | --- | --- |
| D01 | Proposed for P0 | One catalog and one supplier update per run. The “two incompatible spreadsheets” demo means two file roles with different structures; simultaneous supplier comparison is P2. |
| D02 | Final for synthetic P0; owner confirmation for real data | Run declaration explicitly states ISO currency (USD for sample), tax-exclusive values, price unit and comparable SKU namespace. Contradictory row currency/unit or unresolved pack basis blocks **that pair's finance**, even if identity is approved. No conversion or demand forecast. |
| D03 | Proposed | Decimal `1 TB = 1000 GB` and `1 L = 1000 ml` matching convention. Surface when source uses binary TiB or unclear marketing units; do not infer. |
| D04 | Final | Unique equal SKUs in a declared common namespace auto-accept identity when no known hard conflict; missing optional evidence alone does not block. Cross-ID requires human approval; hard-conflict pairs cannot be approved manually. Duplicates and intra-row contradictions require source correction. |
| D05 | Final stack, feasibility pending | RapidFuzz `token_sort_ratio` and one local multilingual MiniLM encoder with 10-search/3-display depths, fixed 0.5/0.5 hybrid rank and visible lexical fallback. T01 pins artifact revision and measures CPU/resource feasibility; T08 measures incremental value. |
| D06 | Open P1 | Hosted narrative provider/model, pricing, retention/data-use terms and external-sharing authorization. P0 runs without it. No real commercial data is sent until owner explicitly approves provider and data policy. |
| D07 | Final | Streamlit session state is ephemeral. A refresh loses review decisions; review bundle import is P2. Revision and finance-config changes invalidate report bytes. |
| D08 | Final | P0 limits: 10 MB file, 128 ZIP entries/50 MB expanded XLSX, 2,000 rows and 50 columns per side, 4,096 characters/cell, 500 eligible unmatched rows per side for exhaustive retrieval. Verify on target CPU before release; limits are not performance claims. |
| D09 | Final | P0 uses three UI stages and four workbook sheets; full technical documentation is P0. P1 can add dedicated risk visuals/sheets and optional hosted fact selection. |
| R01 | High | Wrong pair causes misleading margins. Mitigate with duplicate quarantine, attribute gate, human review, one-to-one ledger, approved-only finance and adversarial tests; residual human error remains. |
| R02 | Medium | Sparse descriptions yield weak embeddings or missing attributes. Show alternatives/unknowns; measure unresolved and recall on held-out cases; never fabricate attributes. |
| R03 | Medium | Local model setup may be slow or fail offline. Prewarm and record cold/warm timing; lexical-only fallback remains functional. |
| R04 | Medium | Synthetic evaluation may overstate generalization. Split by product family, include hard negatives, report dataset composition and avoid real-world accuracy claims. |
| R05 | Medium | Spreadsheet input/LLM text may inject formulas or instructions. Sanitize export, allowlist narrative facts, validate output and test adversarial payloads. |
| R06 | Medium | This workspace's Python 3.13 lacks pandas/pytest. Independent reviewer reports 8 passing tests under Python 3.12; T01 reproduces baseline in a project venv before changing source. |
| R07 | High until measured | An AI uplift claim may fail against a strong lexical baseline. Freeze labels early; apply equal preprocessing/review depth; require held-out positive net recovery and at least one incremental true hit. If missed, ship safe lexical functionality but do not claim AI-value P0. |

Owner confirmation is needed for real commercial currency/tax/quote-unit/SKU-namespace semantics or external data transfer. Neither blocks synthetic local P0. The implementer may adjust conservative resource caps based on T01/T03 measurements, documenting the result before release. A failed AI-value gate is a real P0 claim blocker, not a reason to invent uplift; a revised portfolio claim needs owner approval.
