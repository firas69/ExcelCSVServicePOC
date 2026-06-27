# P0 acceptance checklist

This checklist applies the ten gates in the original acceptance plan (available at tag eval-baseline) to the implemented P0 scope. All ten pass within the documented conservative parser and controlled synthetic evaluation scope. Historical planning statements about unavailable dependencies describe the pre-implementation baseline.

| Gate | Verification and scope |
| --- | --- |
| 1 Foundation and CPU feasibility | M01 reproduced eight legacy tests in a fresh environment. Pinned model bytes, offline trial, 500-by-500 CPU feasibility, download payload, timings and peak RAM are recorded. The bundled model card declares Apache-2.0. M06 records a separate clean installation and final rerun. |
| 2 Reviewed sealed benchmark | Both manifest hashes match the independent review seal. All payloads verify. Product families are disjoint. Held-out contains 35 eligible cross-ID identity pairs and 33 labeled negatives. Review accepted identity, finance and row labels on 9 December 2026. |
| 3 Import and mapping | Regression tests cover schemas, aliases/manual mapping, mandatory collisions, identifiers, coordinates, formula rejection and bounded CSV/XLSX ingestion. Held-out header suggestions matched 7/7 catalog and 6/6 supplier fields. |
| 4 Identity safety | Duplicate/invalid/contradictory rows are quarantined through all entry points. Ownership and known conflicts are enforced. Seventeen parser-known held-out hard-negative acceptance attempts were rejected. Model comparison is scoped to a common inferred family, leaving 16 labeled negatives without a recognized conflict. |
| 5 Financial eligibility | Decimal edge tests, pricing-basis gates and current-snapshot enforcement pass. Identity-equivalent currency conflicts remain separate from identity recall. No demand-impact estimate is made. |
| 6 Candidate retrieval | Independent top-ten lexical and semantic search, union/rank, three eligible plus two blocked evidence, provenance, vector validation, cap and lexical fallback pass tests. The UI labels cosine similarity and requires cross-ID review. |
| 7 Review and state | AppTest exercises upload, reject/refill, alternative selection, accept, undo, stale actions and threshold/source invalidation. M05 native Edge download and stale-button removal passed. Source dispositions reconcile per side. |
| 8 Workbook | Four sheets reopen safely. Numeric finance cells, literal user-origin text, zero formulas/hyperlinks, duplicate exclusion and digest-bound exports are tested. M05 actual browser bytes and M06 scripted demo workbook were reopened. |
| 9 Held-out AI value | Pass. Hybrid 29/35 versus lexical 21/35, eight added, zero lost, zero parser-known hard-conflict priced pairs. Both displayed 108 proposals. Hybrid showed eight labeled negatives. Overall precision is unavailable with partial pair labels. |
| 10 Documentation and demo | README, eight technical guides, ADRs, detailed module guides, release report, tested scripts, source-to-cell trace and mixed-format demo assets are present. Local documentation links are checked. Hosted inference is unnecessary for these commands. |

Gate 4 describes the declared conservative parser contract and its tested known-conflict boundary. It does not establish that every semantically incorrect pair can be automatically recognized. The release claim remains controlled synthetic candidate retrieval followed by human review.

The final test totals and fresh-environment result are recorded in TESTING_AND_EVALUATION.md. The evidence directory preserves configuration freeze, first score, repeat score, installed package versions, exact-approved workbook, scripted demo assets and trace.

P1 is a separate approval boundary. Its planned additions are measured mapping/risk polish. Hosted fact selection additionally requires an explicit data-policy decision. P0 completion grants no P1 authorization.
