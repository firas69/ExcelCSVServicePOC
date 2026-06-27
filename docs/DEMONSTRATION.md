# SupplierIQ demonstration

Use only the supplied synthetic files. The P0 deliverable is the reproducible workflow, assets and scripted trace below.

## Preparation

Install the core/AI requirements and verified local model as described in README. Run scripts.demo with --model-path .venv/model-e8f8c21 to regenerate assets. Start Streamlit. Upload examples/demo/letter-tray/catalog.xlsx and supplier.csv. They contain 40 catalog and 74 supplier rows, transformed from the sealed held-out sources after evaluation. XLSX provenance uses worksheet rows. The benchmark CSV record 12 becomes worksheet row 13.

Inspect the French/English mappings. Declare shared SKU namespace, confirm mappings and tax-exclusive USD/each pricing. Here each denotes one complete catalogued product unit, including its pack. The exact stage accepts one identity. Prewarm by opening Review once. Cold inference timing is recorded separately in the release report.

## Interactive walkthrough

| Step | Action | Observable evidence |
| --- | --- | --- |
| 1 | Show two formats and mappings. Explain that source coordinates and identifiers are preserved. | 40 catalog and 74 supplier source rows |
| 2 | Run reconciliation and check that suggestions use wording and the local language model. State the held-out comparison separately from this demo. | One exact identity, held-out recall 21/35 lexical and 29/35 hybrid |
| 3 | Select catalog worksheet row 13, Bac à courrier, 4 units. Inspect supplier record 52, Pack of 4 Letter tray. | Hybrid rank 2, semantic top-ten true, lexical top-ten false |
| 4 | Open a blocked near-match and show the conflict reason. Return to the letter tray, inspect both pack quantities and enter an acceptance reason. | Blocked evidence has no Accept action. The compatible option requires a reason |
| 5 | Accept the tray, open Results and export, generate the workbook. | Two approved/priced pairs and deterministic finance statements |
| 6 | Download the four-sheet workbook, then undo the acceptance or change a threshold. | Audit reason, source evidence and stale-download removal |

The label for the tray pair was accepted in the independent AI-assisted review on 9 December 2026. The source descriptions both describe a letter tray packed in four units. The held-out result independently establishes its incremental retrieval provenance after scorer freeze. Six of the eight added held-out hits came from outside lexical top ten. Two were reranked lexical hits.

The demo script verifies the same tray remains incremental after CSV-to-XLSX transformation. It uses the full pool and unchanged scorer. It probes a blocked acceptance through the real API, applies an explicitly scripted acceptance based on the reviewed label, exports and reopens the workbook, then undoes acceptance and checks that the previous snapshot fails.

## Source-to-cell trace

Open demo/trace.json beside the workbook. It records input counts, the new XLSX source ID, supplier CSV ID, both score/provenance fields, reviewed label, blocked candidate, snapshot digest, workbook hash and every approved row by column name.

The tray catalog costs 8, the supplier quotes 9.5 and the selling price is 15. Decimal arithmetic yields cost difference 1.5, cost increase 18.75%, old margin 46.666…%, new margin 36.666…% and deterioration 10 percentage points. In Approved Matches row 2, K2 stores 8, L2 stores 9.5, M2 stores 15 and N2 stores 1.5. Percentage serialization rounds O2 to 0.188 and Q2 to 0.367, displayed as 18.8% and 36.7%. The workbook identifies the USD currency and tax-exclusive each basis. The cost increase exceeds the default 15% threshold.

The two scripted approvals consist of one system exact decision and one scripted tray acceptance. The evidence workbook records the pre-undo state. The trace separately confirms invalidation after undo. These actions illustrate the application contract and do not represent a human workload study.

## Claim boundaries

Use “controlled synthetic benchmark” whenever stating the measured improvement. The splits share generation patterns. Six true pairs were absent from hybrid's displayed top three, eight labeled negatives were displayed, and most proposed pairs lack full pair labels. Overall proposal precision is unavailable. The parser can miss model conflicts across translated families. Human judgment and source evidence remain central.
