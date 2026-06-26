# SupplierIQ planning package

Status: final implementation specification, 9 December 2026. The upgrade is not implemented. This package incorporates the [independent review and dispositions](../review/FINDING_RESOLUTION.md). Start with [the audit](01_REPOSITORY_AUDIT.md); execute [the handoff](15_CODEX_IMPLEMENTATION_HANDOFF.md) after owner approval.

## Decision

Keep the local Streamlit/pandas/openpyxl application. P0 uses three UI stages and four export sheets. Add stable row IDs, safe mapping, a revision-bound ledger/snapshot, deterministic attribute checks, a token-sort lexical baseline and one local multilingual encoder. Unique equal SKUs in a declared common namespace can auto-accept identity if no known conflict; **all cross-ID proposals require a human decision** and hard-conflict pairs cannot be accepted. A separate currency/tax/price-unit gate decides whether an approved identity may be priced. Every report path uses the current snapshot. P0 summary is deterministic; hosted narrative is optional P1. No database, vector store, agent framework or frontend rewrite.

The current app already loads CSV/XLSX, cleans required columns, matches normalized SKUs, computes margins, flags rules, and exports five formatted sheets. The central safety defect is that duplicate SKUs are warned about but the first duplicate can still be matched and priced. The upgrade must first isolate *all* duplicate keys and preserve original row identity. The present interface has one Generate Report action and no durable review state.

## Delivery scope

| Level | Outcome | Incremental effort* |
| --- | --- | ---: |
| P0 | Safe literal CSV/XLSX ingestion and mapping; frozen labels and early CPU model trial; duplicate/attribute gates; exact + lexical/semantic proposals; revision-bound review; identity versus finance eligibility; four-sheet export; fair held-out comparison; **complete technical documentation** and reproducible demo | 15–24 developer days |
| P1 | Measured mapping/risk UX polish; optional hosted fact selection only under an approved data policy | 5–10 additional days if both workstreams are chosen |
| P2 | Multiple suppliers, persistent history/review import, larger-scale retrieval, broad dictionaries, extra models, PDF or packaging | 8–20+ days, separate estimate |

*Single developer familiar with Python; includes tests, full docs and focused UI verification. Model install, hardware and fixture quality drive uncertainty. A demo containing hosted AI narration needs P1; P0 demonstrates AI-assisted matching with a deterministic management summary. The AI-value gate requires held-out incremental recovery over an equally normalized lexical baseline; a failed gate is reported, not relabeled as success.

## Evidence and gates

The five existing test modules and all report callers were inspected. This workspace's Python 3.13 has neither pandas nor pytest, so no test pass is claimed here. The independent review reports eight legacy tests passing in its Python 3.12 environment and confirms a duplicate row with computed margin; T01 must reproduce that result locally. Acceptance is in [13_ACCEPTANCE_CRITERIA.md](13_ACCEPTANCE_CRITERIA.md), evaluation in [09_TESTING_AND_EVALUATION_PLAN.md](09_TESTING_AND_EVALUATION_PLAN.md). No real-model accuracy, CPU latency or memory result exists yet.

## Owner decisions before a real-data rollout

The synthetic demo uses an explicit run declaration: USD, tax-exclusive values, `each` quote unit and comparable SKU namespace when appropriate. Known row-level contradictions block pricing. Confirm these assumptions for real commercial use; external-provider transfer requires separate authorization. Neither blocks synthetic local P0. See [14_RISKS_AND_DECISIONS.md](14_RISKS_AND_DECISIONS.md).
