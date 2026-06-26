# Streamlit user experience

Use a restrained business style with text status labels and accessible contrast. P0 has three stages rather than seven screens: upload/map, review, results/export. The underlying domain transitions remain explicit. P1 may add a focused risk chart only when it answers a business question.

| Screen | Content and interaction | Empty/loading/error state |
| --- | --- | --- |
| 1 Upload/map | Two files, CSV/XLSX and sheet/import profile, original headers and mapping controls, source counts, run currency/tax/price unit and SKU-namespace declaration. Confirm both mappings then Run. | Missing/ambiguous required mapping blocks Run; parser/formula/size errors show safe detail. |
| 2 Review | Exact accepted, proposed pair and invalid-row counts with units; mode badge (hybrid or lexical fallback); one internal row with three eligible alternatives, two blocked near-matches, evidence/provenance, accept/reject/undo and history. | Model spinner; fallback banner; empty state explains no eligible proposals. A hard-conflict candidate has no Accept control. |
| 3 Results/export | Current snapshot ID/revision, per-side disposition counts, financially eligible pair count, deterministic summary, compact approved/risk/open-items tables, four-sheet download. | No eligible finance pairs shows reason. Decision or threshold change immediately disables stale download until regeneration. |

Accessibility: keyboard-operable controls, visible focus, readable labels, status text alongside color, data tables for any P1 chart and meaningful errors. Label `cosine similarity`, never likelihood. Session state stores run ID, source/sheet/mapping fingerprint, ledger revision and current report digest. Decisions/undo invalidate metrics and bytes; threshold or basis edits preserve identity decisions but regenerate finance and export. Browser refresh loses P0 decisions, disclosed on screen. `st.testing.v1.AppTest` must cover upload, decision, undo and threshold reruns; a browser smoke check validates download bytes and disappearance/regeneration where AppTest cannot inspect the browser transfer. See [12_DEMONSTRATION_PLAN.md](12_DEMONSTRATION_PLAN.md).
