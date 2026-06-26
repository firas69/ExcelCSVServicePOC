# SupplierIQ — Independent technical review

## 1. Executive assessment

**Verdict: revise before authorizing the full implementation.** The proposed architecture fits the repository and the portfolio goal. Keep Streamlit, a single in-memory session, deterministic financial calculations, and a server-side approval boundary. Local embeddings have a credible job: recover equivalent products with different identifiers or vocabulary. The plan has yet to show that embeddings find viable matches a competent lexical baseline misses. A similarity score, an eye-catching demo pair, and an LLM-written summary each measure something different from that incremental value.

The highest risks are incompatible units entering finance, legacy entry points bypassing the approval gate, and stale review decisions reaching a download. The plan also postpones the held-out split and real-model feasibility checks until after retrieval and UI work. Fix the operating rules first and test the model early. The seven-step UI, eight workbook layouts, and optional narrative can absorb time before the core claim is demonstrated.

**Verification scope.** I read all 16 supplied plans (00–15). The review uses the supplied plans and independently verified repository evidence. I inspected source, tests, the README, dependency declarations, and both tracked CSV inputs at commit 8cdc6005a45ca12746665c37fb1b98e9aeb2a25e. The existing suite returned **8 passed** on Python 3.12.16 with openpyxl 3.1.5 and pytest 9.2.0, both on pandas 2.2.3 (one concatenation warning) and pandas 3.1.2. The legacy sample report generated from the two 43-row CSVs included duplicate SKU-1020 with a computed margin. Rows with invalid cost or zero selling price also appeared in Matched Products. A separate CSV probe confirmed leading-zero loss. A legacy Streamlit 1.68.0 smoke test uploaded both CSVs, generated the report, and observed that the download disappeared on a threshold rerun. The test exercised the download control in the app, with workbook generation checked separately in memory. Real-model inference, target-laptop resources, and proposed workflow behavior remain unmeasured. The tracked binary workbooks and commercial-data behavior were outside verification. [Repository snapshot](https://github.com/firas69/ExcelCSVServicePOC/tree/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc)

## 2. Actionable findings

### R01 — Critical · Blocks finance and export integration

**Affected** — 01, Specific findings | 04, opening and Contracts | 08, file inventory | 15, execution instructions.

**Evidence and problem.** The matcher retains the first duplicate. The legacy report calculates before attaching business warnings. Both the Streamlit entry point and sample generator call the legacy report function, and a regression test expects its five-sheet output. The plan leaves an adapter “until callers migrate” and permits a “validated pair frame” for finance. An adapter that preserves the old processing path, or a frame whose approval is inferred from its shape, can preserve the defect behind a new UI. [Matcher](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/matcher.py#L22-L53) · [Report orchestration](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/report_generator.py#L38-L51) · [Sample generator](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/sample_data_generator.py#L120-L144)

**Correction.** Define one validated snapshot as the input to every report-producing path. Migrate the UI, sample generator, and any retained wrapper in the same slice. A wrapper may preserve a documented signature or presentation while using safe exact decisions. Verify duplicate quarantine on both sides, invalid amounts, and pending decisions through the report entry points. Keep the historical baseline as a commit reference.

### R02 — High · Blocks exact matching and approval rules

**Affected** — 02 FR-02/03 | 04 exact decision diagram | 06 Stages and Attribute parsing | 12 demo | 13 gates 3–4 | 14 D04.

**Evidence and problem.** FR-02 permits a unique SKU with no known critical conflict. 06 can require corroboration for missing evidence, then widens hard conflicts to brand and manufacturer reference. Gate 4 accepts a flagged decoy that is never auto-accepted, leaving a weak reading under which a human can accept it. The scope also leaves reference namespaces and structured-versus-description contradictions undefined. Supplier-specific codes, model suffixes, and incidental numbers cannot share one equality rule.

**Correction.** Specify a small decision matrix for the demo domains covering compatible evidence, unknown or internally inconsistent evidence, and known conflict. Define when same-SKU evidence is enough, what a reviewer may corroborate, and what always blocks pricing even on manual acceptance. Limit reference comparisons to comparable namespaces, retain evidence for each parsed value, and reserve rows with disputed equal SKUs for review until the dispute is resolved or excluded. An incompatible candidate pair must leave legitimate alternatives available. Test equal SKU/wrong capacity, compatible units, missing fields, structured-versus-text disagreement, and a hard-conflict decoy alongside a valid candidate.

### R03 — High · Blocks approved pricing

**Affected** — 02 FR-04 | 05 Source and canonical records and Financial contract | 04 calculation contract | 10 residual limits | 13 gate 6 | 14 D02.

**Evidence and problem.** The canonical schema omits a currency field declaration while its example includes one. The documents alternate among displaying an assumption, reviewing unknown pack basis, and stopping or partitioning. Approval of product identity cannot establish whether the quote is per unit or per carton. The legacy report hardcodes dollars and the current calculation/validator contract uses pandas ratios with float thresholds. In a pandas 2.2.3/openpyxl 3.1.5 probe, exporting a Decimal amount directly through the existing style of writer produced an XLSX text cell. [Workbook formatting](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/report_generator.py#L238-L251) · [Financial formulas](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/calculations.py#L8-L34)

**Correction.** Require a run-level currency, tax and price-unit declaration for the synthetic POC. Define what evidence can establish a shared unit and block pricing when a known mismatch or unresolved basis survives that declaration. Reject contradictory currency data with a clear issue. Keep one Decimal context, explicit comparison operators, and a deliberate XLSX numeric/display conversion with labels for currency and percentage points. Cover old cost zero, repeating ratios, equality at thresholds, and a price-basis change after a report was generated. Treat pack-basis eligibility as independent of identity approval.

### R04 — High · Blocks ledger and Streamlit wiring

**Affected** — 02 Workflow and FR-03 | 04 Contracts and state diagrams | 05 Candidate/dispositions | 07 Review/Freeze/Export | 13 gates 5 and 7.

**Evidence and problem.** The six concepts of row disposition, pair proposal, decision, commercial risk, issue, and audit event overlap in the planned counts. The contract mentions revisions and fingerprints, yet the accept example carries only candidate version. The state diagram omits returning from export or insights to a changed ledger. Competing proposals and rejections are pair-level, while “unresolved” and “new” refer to rows. A count over eight sheets will double-count valid rows that legitimately appear in both Approved and Risks.

**Correction.** Define one primary disposition per source row and derive review, risk, and audit views separately. Define a deterministic disposition when a row’s alternatives are rejected, deferred, or now owned by another pair. Distinguish “unpaired in this run” from a verified absence. Check both endpoints of a pair and reject stale or repeated writes using run ID and expected ledger revision. Define reject and undo effects, including undo after an alternative is taken. Key report bytes to the current source/mapping, ledger, and finance configuration. Disable stale download after decision or configuration changes. Reconcile source counts separately by side and label pair/event counts. Exercise the real Streamlit submit/rerun/download boundary before release.

### R05 — High · Blocks finalizing ingestion contract

**Affected** — 02 FR-01 | 04 raw contract | 05 Source and canonical records | 08 T02–T03 | 13 gate 2.

**Evidence and problem.** “Physical row number” and “data row number excluding header” conflict. Skipped lines and multiline CSV records make them different coordinates. The audited loader uses inferred pandas types, and the audit understates its suffix surface. Direct calls accept .xlsm, .xltx and .xltm even though the UI restricts uploads. The existing cleaners depend on columns that become optional. The legacy CSV probe changed 00123 and 00456 into 123 and 456. Excel numeric cells formatted with leading zeros present a separate representation issue. [Loader](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/loader.py#L28-L43) · [Cleaners](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/cleaner.py#L41-L90)

**Correction.** Read raw headers before parser deduplication. Use actual worksheet rows and explicitly labeled CSV record ordinals, with an optional source line reference. Preserve text and literal identifier values, define a policy for numeric Excel identifiers, and narrow supported decimal separators to documented import profiles. Keep required finance fields strict and nullable optional fields explicit, with issue severity governing eligibility. Test absent optional columns, literal NA-like IDs, duplicate headers, and provenance across sorting.

### R06 — High · Blocks retrieval implementation choices

**Affected** — 03 model and lexical rows | 04 Retrieve diagram and Contracts | 05 Candidate | 06 Stages/Configuration | 09 Attributes/candidates | 12 hybrid demo.

**Evidence and problem.** 06 describes independent lexical and cosine top three. 04 draws them in sequence and returns a list even though callers need a degraded-mode flag. The union can contain six pairs, while the UI presents three. An unspecified cutoff and conflict/trim order can hide the only viable fourth-ranked result. A standalone semantic method label also obscures whether embeddings added a candidate or merely rescored a lexical hit.

**Correction.** Specify the retrieval universe, scorer and normalization, search depth versus shown depth, cutoff placement, deterministic ties, and treatment of missing or zero vectors. Use independent retrieval over the same pool, rerank the union with both scores for each pair, then select the best eligible proposals and display a small amount of blocked evidence separately. Consider token-sort scoring because token-set scoring can award a perfect match when extra variant tokens occur only on one side. Apply one documented run-level lexical fallback and expose it via the retrieval result contract. Record retrieval provenance separately from human approval. Start with one fixed merge/ranking rule and tune only on development examples. Put short identity tokens ahead of long descriptions to limit truncation. [RapidFuzz scoring](https://rapidfuzz.github.io/RapidFuzz/Usage/fuzz.html#token-set-ratio) · [Model architecture and input length](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2#full-model-architecture)

### R07 — High · Blocks an AI-value claim and the AI demo release

**Affected** — 06 Configuration and evaluation | 08 T05/T08 | 09 Synthetic labels, Measures and baselines | 12 success criteria | 13 gate 8.

**Evidence and problem.** A safety-gated exact baseline measures the gap created by unequal IDs. It does not isolate embeddings. 09 leaves exact conflict policy unspecified for the baseline and T08 freezes fixtures after T05 already tunes retrieval. “Identical human approval policy” supplies no reproducible reviewer. A mixed denominator can hide the performance of cross-ID matching. The scripted demo uses a unit-normalization example that lexical retrieval may already recover.

**Correction.** Freeze product-family-separated, reviewable labels before tuning. Define identity truth and financial eligibility independently. Give exact, lexical, and hybrid runs the same preprocessing and gates. Compare exact plus a credible lexical scorer with exact plus hybrid at the same review depth on eligible cross-ID rows, while reporting exact-stage coverage separately. Give the lexical baseline the same normalized unit and identifier evidence. Report counts for hits and top-three recall, added and lost true hits, hard negatives surfaced or blocked, abstention, proposals per row, and cold/warm timings. Count reviewer actions only if someone performs a defined review protocol. Predeclare the proposed P0 demonstration bar: at least one held-out true pair recovered by hybrid alone within the same review budget, positive net recovery, and all hard-conflict pricing checks passing. On a miss, ship a functional lexical reconciliation POC and report the AI result plainly. Pick a confirmed incremental example for the interactive demo and label demo counts separately from benchmark counts.

### R08 — High · Blocks committing to the model and supported input scale

**Affected** — 03 operational checks | 06 Retrieve | 08 T01/T05 | 10 limits | 14 D05/R03.

**Evidence and problem.** MiniLM is a plausible multilingual encoder candidate. Its model card lists Apache-2.0, 384-dimensional embeddings and a 128-token Sentence Transformers limit. This says little about supplier-product discrimination or setup on the demo machine. If a pair of inputs each reaches the proposed 20,000-row ingest cap and all rows are eligible for retrieval, exhaustive search compares 400 million pairs. A full float32 score matrix alone is about 1.6 GB. Batching caps intermediate memory while the comparisons still grow quadratically as both pools grow. A cache keyed only by file digest and model can also reuse embeddings for a different worksheet or mapping. [Model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) · [Hub revision pinning](https://huggingface.co/docs/huggingface_hub/en/guides/download#from-specific-version)

**Correction.** Move a CPU install, pinned-revision download, local-only reload, and small bilingual retrieval trial alongside T01. Record actual Python and package versions, weight artifact and license, download size, startup time, peak memory, and fallback behavior when the optional package or weights are missing. Use a measured demo-sized eligible pool, with the retrieval cap separate from the ingest cap. Keep derived vectors in session state keyed by worksheet, mapping/text normalization version, and model revision, or by normalized text digest plus revision. Use one encoder and one CPU backend first.

### R09 — High · Blocks accepting arbitrary workbook uploads and releasing XLSX export

**Affected** — 05 Narrative and export | 08 T02/T07 | 10 ingestion/export | 13 gates 2 and 7.

**Evidence and problem.** 10 acknowledges expansion without specifying where resource checks run. A compressed byte cap alone leaves parsing work unbounded. “Without executing formulas” leaves the status of cached formula results unresolved, including prices originating from prior recalculation. The current writer forwards frames into pandas/openpyxl. The new rule needs to hold across the final workbook, including audit text and any retained compatibility export. [Legacy writer](https://github.com/firas69/ExcelCSVServicePOC/blob/8cdc6005a45ca12746665c37fb1b98e9aeb2a25e/excel_supplier_price_poc/src/report_generator.py#L162-L182) · [openpyxl loading options](https://openpyxl.readthedocs.io/en/stable/tutorial.html#loading-from-a-file)

**Correction.** For supported workbook inputs, bound archive entry counts and total expanded size before workbook parsing, and bound iteration by rows, columns and cell length. Reject unsupported or malformed workbook content and detect formula cells in mapped inputs, requiring literal identifiers and prices. The same final writer should enforce literal text for untrusted fields and preserve typed numeric cells. Reopen the finished workbook to assert cell types, formulas/hyperlinks policy, and units. Cover these checks with small synthetic cases.

### R10 — Medium · Blocks hosted narrative only

**Affected** — 05 Narrative and export | 10 narrative controls | 13 P1 | 14 D06.

**Evidence and problem.** Validating a cited ID and finding a number somewhere in the fact set cannot prove that a free-form sentence attributes the correct number, direction, or unit to the correct product. The planned payload includes SKU and name despite its bounded shape.

**Correction.** Keep deterministic facts and summary in P0. If hosted narrative earns a place in P1, constrain output to fact IDs and supported claim types, then render values deterministically. Send only fields needed for that function under the approved data policy, with timeout, safe logging and fallback. Document exactly what the model contributes and what the application verifies.

### R11 — Medium · Blocks final handoff approval

**Affected** — 00 Delivery scope | 08 dependency graph, T06–T10 | 11 Documentation acceptance | 13 gates 5/9 | 15 task order.

**Evidence and problem.** The committed tree has no docs/planning directory, which the handoff treats as the entry point. T10 is linked to P1, although P0 acceptance requires technical documentation. T06 calls for service tests while acceptance requires actual Streamlit reruns. A service-only pass cannot establish correct widget wiring or download invalidation.

**Correction.** Refer to the attached or deliberately staged planning package. Reorder work around a small exact-to-export slice, then add retrieval and real UI review. Start fixtures and documentation during baseline work. Add a focused Streamlit integration check alongside domain tests. Exercise upload, decision, undo and threshold rerun, and confirm that the displayed export reflects the current revision. The tested Streamlit version supports file uploads in AppTest. Record a browser check for any download behavior the test helper cannot exercise. Make a runnable P0 technical explanation part of its release gate. Keep P1 narrative off its critical path. [Streamlit session-state behavior](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state#caveats-and-limitations)

## 3. Cross-document inconsistencies

| Planning references | Contract to settle |
| --- | --- |
| 02 FR-02, 04 Exact, 06 Exact/Gate, 13 gates 3–4 | One authority for unknown evidence, corroboration, hard-conflict rejection, and allowed manual actions. |
| 04 retrieval interface, 05 Candidate, 06 Retrieve, 07 Review | Output carries mode and candidate provenance. Define retrieval depth, visible depth, blocked evidence, and score/tie handling. |
| 02 FR-03/04, 04 state diagram, 05 dispositions, 13 gate 7 | Define revision-bound approval/export and count source rows, approved pairs, suggested pairs, and audit events separately. |
| 05 finance, 07 Upload, 14 D02 | Specify what confirms currency and price basis, including when an identity match is ineligible for approved pricing. |
| 09 split, 08 T05/T08, 12 live demo, 13 gate 8 | Seal before tuning, measure before claiming uplift, and use a proven example in the independently scripted demo. |
| 08 T06/T10, 11 acceptance, 13 gates 5/9, 15 | Test actual UI transitions and put usable P0 docs and accessible planning inputs in the handoff. |

## 4. Optimized implementation scope

| Priority | Keep and change |
| --- | --- |
| **P0 — Minimum convincing AI demo** | Two synthetic files with different headings. Use alias presets and manual mapping. Support CSV and literal XLSX data with a documented narrow format. Keep exact duplicate quarantine, critical attribute checks in the fixture domains, and stable IDs. Add one lexical scorer and one local encoder with visible alternatives and explicit approve/reject/undo. Candidate selection handles alternatives and leaving a row pending covers defer. Use three UI stages covering upload/map, review, and results/export. Build one report from the current validated revision with a small set of sheets covering summary, approved results with risk flags, unresolved/unpaired rows and issues, and decision audit. Keep a deterministic summary, fair held-out evaluation, and reproducible technical docs. |
| **P1 — Portfolio improvements** | Refine mapping suggestions after measuring mapping errors. Add a focused commercial-risk view, more fixture coverage backed by observed results. Restore dedicated report sheets when they improve use. Treat optional hosted narration as an experiment with an independent acceptance gate. |
| **P2 — Defer** | Persistent history and review bundle import, multiple suppliers, catalog-scale search, broad product dictionaries, more models/backends, sales-weighted analysis, PDF and packaging. |

Use the original sample to demonstrate compatibility and a targeted synthetic fixture to show incremental AI value. Display the runtime mode and the incremental evaluation result separately.

## 5. Documentation assessment

11 already specifies strong content. Its main weaknesses are scope staging and acceptance based on document inventory. Put the core explanation in the README and a compact technical guide, with a reproducible evaluation record. Split documents further when it improves navigation. Keep the code, contract tables and executable test/evaluation commands as the checkable sources.

- Include an annotated, worked trace from source worksheet or CSV record to mapped fields, parsed attributes, lexical and cosine ranking, approval event, margin calculation and workbook cell. Add one blocked case and one degraded run. Show actual source symbols, inputs and outputs, state ownership and exceptions at each boundary.
- Teach the encoder’s tokenizer, pooling, truncation limits, embedding normalization and cosine, alongside the lexical scorer, candidate ranking and rule order. Explain why a close vector can represent an incompatible product. Link the model artifact and revision, resolved library versions, and measured CPU setup with troubleshooting for missing weights.
- Include a state/action and invalidation table, workbook column semantics and count units, decimal/rounding examples, and a short design rationale with alternatives and conditions for reconsidering them. Document how to add one alias or attribute rule and which tests to rerun.
- Publish reproducible baseline, test, demo and evaluation commands with environment, dataset/config revisions, denominators, observed misses and known limits. Make release acceptance include following setup and tracing a bad proposal through rejection to its exclusion from finances. Use the resulting evidence to answer technical-defense questions.

## 6. Codex revision instructions

1. **Verify before editing.** Independently reproduce or falsify every finding against the chosen commit, current plan sections and relevant upstream docs. Record the evidence and disposition for each ID, with a reason for any disagreement. Re-run the unmodified suite and compare the legacy sample output. Identify the current callers and supported setup. Use the existing plans as the change surface.
2. **Resolve correctness first.** In 04–06, fix the approval/snapshot contract, product identity and pricing eligibility matrix, raw input provenance, pair actions/row dispositions and revision invalidation. Make 02, 07, 10 and 13 reference those rules and assert the end-to-end exclusion outcomes. Update 01 where verification changes the audit.
3. **Measure feasibility before building the full workflow.** Update 03, 06, 08, 09 and 13 with the CPU trial, frozen development/held-out manifests, baseline controls, score/provenance contract and incremental-value gate. Base supported file and retrieval limits on measurements. Revise 12 after evaluation and use an actual incremental example if the gate passes.
4. **Reduce and synchronize delivery scope.** Propagate P0/P1/P2 through 00, 02, 07, 08, 11–15. Reorder into four slices covering baseline and a small runtime trial, safe exact-to-export, candidates plus review, and measured release. Give each slice an observable exit criterion. Move essential documentation and UI verification into P0. End with a cross-reference pass for conflicting requirements and stale paths.

## 7. Final implementation readiness

**Baseline reproduction, fixture design, and a CPU model trial can begin. The full feature build should wait for Codex to verify this review and revise the decision contracts.** Start the exact-to-export slice once the legacy caller migration, input schema and provenance, identity and financial rules, and revision-bound snapshot are settled. Start hybrid tuning with a frozen split and a working local model. Release the AI-assisted portfolio demo after the safety tests, actual Streamlit workflow, workbook checks, and held-out comparison pass the revised gates. Provider selection and commercial data decisions can stay deferred for the synthetic local POC.
