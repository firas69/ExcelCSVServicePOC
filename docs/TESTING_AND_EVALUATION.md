# M01 measurements and benchmark status

Measured on 9 December 2026, Windows x64, CPython 3.13.7 in a fresh project virtual environment. See [resolved packages](evidence/M01/environment.txt) and [reproduction commands](DEVELOPER_GUIDE.md).

| Executed check | Observed result |
|---|---|
| Legacy `python -B -m pytest -q -p no:cacheprovider` before adding fixture tests | 8 passed in 3.79 s. This reproduces the independent review's pass count on the available Python 3.13 interpreter. |
| Same command after adding M01 fixture tests | 11 passed in 2.00 s. The added parametrized checks rebuild both splits, verify provenance, eligibility and one-to-one positives, verify family separation and reproduce the review packet. |
| Regression before independent review, with AI dependencies installed | 11 passed in 2.83 s. Local links in the M01 guides resolved and both original evidence JSON files parsed. |
| Closing regression including `test_reviewed_manifests_and_payloads_match_seal` | 12 passed in 1.71 s using `python -B -m pytest -q -p no:cacheprovider`. The additional test checks the two manifests against the detached seal and all eight manifest file entries. |
| `python -m pip check` with core and AI dependencies | No broken requirements found. |
| `python -B -m scripts.legacy_baseline` | Generated and reopened five sheets from two 43-row files. 37 matches include duplicate SKU-1020 with a 54.6% displayed new margin in K19. [Workbook probe JSON](evidence/M01/legacy-baseline.json) |
| `python scripts/model_trial.py fetch .venv/model-e8f8c21` | Verified 484,798,061 payload bytes at the pinned revision. |
| `python scripts/model_trial.py trial .venv/model-e8f8c21` | Offline import/load 43.65 s. Three short texts took 0.181 s on the first encode and 0.018 s repeated. CPU trial at 500 × 500 took 3.44 s, peak working set 792,117,248 bytes. Missing weights raised OSError and the probe returned lexical scores. [CPU evidence](evidence/M01/cpu-trial.json) |
| Offline CPU rerun at milestone closure | Import/load 10.43 s, first encode 0.212 s, repeated encode 0.020 s. The 500 × 500 trial took 3.42 s, peak working set 790,982,656 bytes. Cosines reproduced and the empty-cache probe returned lexical scores. [Rerun JSON](evidence/M01/cpu-trial-rerun.json) |

The cold measurement starts at dependency import in a fresh Python process with weights already on disk. OS disk caches were uncontrolled. The capped trial timed encoding 1,000 short strings and multiplying normalized vectors, with four Torch threads and batch size 32. These timings exclude upload parsing, long descriptions, UI and Excel export. The three-text test produced cosine 0.7632 for the English/French bicycle-bell pair and 0.1876 for the unrelated jacket. They are a feasibility check on disposable phrases.

## Sealed benchmark m01-v1

The owner authorized sealing after independent review on 9 December 2026. PowerShell recomputed each SHA-256 from the original manifest bytes. Both values matched the identifiers supplied by the reviewer. A separate Python check verified all eight referenced files. The detached [seal](../data/evaluation/SEAL.json) records the reviewer, outcome, version, seed, hashes and permitted held-out use. The reviewed dataset needed zero corrections.

| Split | Catalog / supplier | Price-eligible cross-ID true pairs | Labeled hard negatives | Exact / unresolved pairs / equivalent but unpriced |
|---|---:|---:|---:|---:|
| Development | 16 / 26 | 10 | 9 | 1 / 2 / 1 |
| Held-out | 40 / 74 | 34 | 33 | 1 / 2 / 1 |

Each split also labels five invalid source rows and one supplier-only row. For identity retrieval, count every equivalent cross-ID pair on valid unmatched rows, including the EUR quote. This gives 11 development and 35 held-out true identities. The finance-eligible subset has 10 and 34 respectively. The exact pair contributes to exact-stage coverage. Rebuilding reproduces both manifests byte-for-byte. The reviewer accepted identity, pricing eligibility and row-level invalidation in the [review packet](../data/evaluation/LABEL_REVIEW.md) on 9 December 2026. The [data contracts](DATA_CONTRACTS.md) record the literal SKU and packaged-product conventions.

**Held-out use.** Use only development records or separately created examples to develop matching rules, select models and tune thresholds. At M06, record the chosen model revision, rules, thresholds and configuration hash before running the held-out comparison. Earlier held-out access is limited to review, provenance and integrity checks. If a subsequent design change is informed by held-out results, disclose that exposure and use a new independently reviewed held-out version for a fresh evaluation.

The two splits have disjoint product families but share a generator, bilingual naming patterns, pack/model decoys and pricing templates. Report all resulting metrics as **controlled synthetic benchmark results**. Accuracy on commercial supplier files remains unknown.

At M06 compare eligible cross-ID recall at three proposals under equal preprocessing and gates for exact, lexical and hybrid. Report the true-pair denominator, added and lost hits, hard negatives, abstentions, proposal workload and zero-conflict pricing check. Only the disposable CPU inputs were scored in M01.

## M02 verification

On 9 December 2026 the pre-change suite passed 12 tests. The closing run of `python -B -m pytest -q -p no:cacheprovider` passed **46 tests in 2.32 s**. The focused run with `tests/test_loader.py tests/test_column_mapper.py` passed **34 tests in 1.91 s**. `python -m pip check` reported no broken requirements. The existing M01 integrity checks also passed. [Measurement record](evidence/M02/import-verification.json)

Loader tests exercise literal IDs, multiline CSV ordinals, UTF-8 BOM and Windows-1252, original sheet coordinates, blank gaps, malformed input, template rejection, hidden-sheet formulas, numeric Excel IDs, individual limits and the legacy report through both formats. Mapper tests exercise the development files, competing sources and targets, fuzzy suggestions, manual override, locale parsing, invalid required values, independent row evidence and read-only outputs. Small ordinary files and reduced limits exercise oversize rejection without large fixtures.

`python -B -m scripts.import_trial` loaded a 2,000-row, 50-column table in each format and mapped two required supplier fields. CSV took 0.063 s and XLSX took 2.054 s. Input generation was outside the measured interval. These are single runs on short synthetic fields. The trial exercises shape ceilings, while unit tests independently check rejection at byte, ZIP and cell limits.

Streamlit AppTest uploaded the tracked XLSX catalog and CSV supplier update, clicked **Generate Report** and observed 37 matches, 49 review-required rows, one low-margin product, five invalid rows and one download control. There were zero app exceptions or error messages. Streamlit emitted its existing `use_container_width` deprecation warnings. The legacy baseline probe still produced 54.6% in `Matched Products!K19` for duplicated `SKU-1020`. M03 owns this correction.

## M03 verification

On 10 December 2026 the pre-change suite passed 46 tests in 8.43 s. After migration, `python -B -m pytest -q -p no:cacheprovider` passed **80 tests in 5.05 s**. `python -m pip check` reported no broken requirements. Windows x64 CPython 3.13.7 used the M02 environment plus `iso4217==1.16.20260101`.

| Gate | Executed evidence |
|---|---|
| Identity | Duplicates on either or both sides, equal-SKU conflicts, source contradictions, unit equivalence, brand aliases, comparable references and family-scoped models. The 1 TB / 2 TB decoy remains blocked while the 1000 GB alternative can be accepted. |
| Ledger | Pending and unpaired dispositions, accept/reject/undo, one-to-one ownership during concurrent requests, repeated and stale writes, undo after an alternative, closed runs and invalidated snapshots. |
| Finance | Decimal difference, margins, deterioration, zero denominator, repeating ratio, strict threshold equality and near-equality, risk ranking, currency/tax/unit conflict and repricing after a declaration change. |
| Workbook | All four sheet names, literal text on every sheet, finite typed numeric cells, correct rounding, no formulas or hyperlinks, digest checks and preservation of an existing file on failed generation. |
| Callers | Tested the direct report API, the sample generator in a temporary directory, both original input formats, and actual Streamlit reruns via AppTest using an XLSX catalog and CSV supplier upload. A threshold change withdrew the download and preserved identity. A namespace change replaced the run. The bytes offered by the app were reopened. Browser transfer smoke remains in M05. |

An initial app test showed zero matches because the older mapping logic marked both the literal SKU column and a weaker fuzzy suggestion from “Supplier” as ambiguous. The unique exact alias now takes precedence. Competing exact aliases still require a choice. The mixed-upload regression confirms the corrected workflow.

The five-sheet expectation and arbitrary-frame arithmetic tests were migrated intentionally to the snapshot contract. The historical 37-match report included four pairs excluded by the new gates. The same sample now yields 33 priced pairs, 14 flagged pairs, 20 open rows and 33 system events. The M03 generator command also succeeded with `--output-dir .venv/m03-demo`. See the [verified sample workbook](evidence/M03/price_comparison_report.xlsx) and [cell-level trace](evidence/M03/exact-export.json). The sealed held-out split was used only by existing integrity tests.

## M04 verification

Executed 10 December 2026 on Windows 11 and CPython 3.13.7. The full command in the M04 guide passed **93 tests in 22.61 seconds**. The suite includes a 500-by-500 service run, ownership enforcement, stale inference, vector validation, missing local model and all prior regressions. git diff --check passed with only existing Windows line-ending notices.

The development command completed with the pinned offline model. It evaluated 11 equivalent cross-ID identity pairs, including one separately finance-ineligible currency conflict, and one exact-approved pair. Source/manifest/label hashes and full candidate traces are in [the JSON evidence](evidence/M04/dev-retrieval.json).

| Measurement | Lexical | Hybrid |
| --- | --- | --- |
| True pairs shown at depth 3 | 8/11 | 11/11 |
| Recall@3 | 72.73% | 100% |
| Raw lexical top-ten true hits | 11 | 11 |
| Raw semantic top-ten true hits | unavailable | 11 |
| Proposals shown | 36 | 36 |
| Labeled hard negatives proposed | 1 | 4 |
| Labeled hard negatives blocked in retrieved union | 4 | 5 |
| End-to-end cold seconds | 0.001916 | 18.478373 |
| Cached warm seconds | unmeasured | 0.003428 |

Hybrid added three true top-three pairs and lost zero. The added source coordinates are internal 2/supplier 7, internal 9/supplier 10 and internal 10/supplier 13. All were already lexical top-ten hits, making the observed gain a reranking effect. Peak process working set was 792,600,576 bytes, approximately 756 MiB. The two commands ran concurrently, so timings include possible resource contention.

Four model-variant negatives remain eligible under the current parser because the French/English descriptions lack a common inferred family. All five retrieved capacity/pack negatives are blocked in hybrid. This exposes a parser coverage limitation to address in a future development change. Proposed negatives received no acceptance or financial metrics during the experiment. Partial pair labeling prevents computing overall proposal precision by treating every unlabeled pair as false.

The first real-model attempt was interrupted after a prolonged wait. The adapter now resolves the local path and sets both offline flags before import. The completed measurement above used that corrected adapter. A first measurement excluded the basis-conflict identity pair through an overly narrow case filter. The saved measurement includes it in the 11-pair denominator.

These are controlled synthetic development results. The splits share generation patterns. Human workload was not measured. Held-out scoring and the release AI-value decision remain M06 work. [Implementation, test methodology and manual traces](M04_CANDIDATE_RETRIEVAL.md)

## M05 verification

Checks executed 10 December 2026, documentation completed 11 December 2026. The full regression command passed **96 tests in 21.62 seconds**. Four Streamlit workflow tests passed independently in 6.62 seconds. The initial historical AppTest expected metrics on the old single-screen flow. It was migrated to navigate the three stages and then passed with its original 33 approved/priced and 14 flagged expectations.

Tests cover mixed XLSX/CSV uploads, explicit mapping confirmation, lexical fallback display, disabled empty-reason actions, a blocked capacity decoy, reject/refill, acceptance of a second alternative, undo, stale callbacks, source and mapping changes, currency confirmation, thresholds, report digest changes and download invalidation. Export bytes were reopened during the tests.

Native Edge verification uploaded the tracked sample XLSX catalog and CSV supplier file to localhost. The Review stage displayed Hybrid retrieval and 33 approved identities. Results showed 33 financially eligible identities and 14 flagged pairs. The browser downloaded price_comparison_report.xlsx. Reopening the actual downloaded bytes verified all four sheets, 33 approved rows, all four invalid SKU-1020 rows, numeric finance cells, zero formula cells and zero hyperlinks.

Changing the low-margin threshold from 20 to 46 removed the download and displayed the regeneration prompt. Regeneration was verified by AppTest. The browser session was closed before an additional browser regeneration check. The smoke requirement of downloading/reopening bytes and observing stale-download removal was completed.

The browser connector initially reported an unavailable host and then an expired continuation. The Computer Use skill's native Windows API recovered access. No benchmark scoring occurred during this milestone. The [saved browser workbook](evidence/M05/browser-report.xlsx), [verification record](evidence/M05/verification.json) and [manual procedure](M05_REVIEW_WORKFLOW.md) preserve the results.

## M06 final verification

Executed 11 December 2026. The existing environment passed **99 tests in 25.80 seconds**. A fresh environment installed both requirements files, passed pip check and passed **99 tests in 34.62 seconds**. The evaluation tests cover partial-label accounting, freeze enforcement before label access and recomputation of recorded hit sets/denominators.

The frozen held-out comparison used 35 eligible cross-ID true pairs and 33 labeled negatives. Lexical recovered 21/35 and hybrid 29/35, adding eight and losing zero at equal three-option display depth. Both showed 108 proposals. Seventeen parser-known hard-negative acceptance probes were rejected. Sixteen labeled negatives lacked a recognized conflict and eight were proposed by hybrid. Overall precision is unavailable because many proposed pairs are unlabeled.

The fresh environment reproduced the same hit sets and AI-value verdict using the unchanged freeze. Its cold run took 12.734065 seconds, warm encoding/retrieval 0.477826 seconds and cached retrieval 0.014445 seconds. The first process recorded 59.966219 seconds cold while dependency installation was active. Both are retained. Peak fresh-process working set was 798,490,624 bytes.

The real model demo retained the incremental tray pair after XLSX conversion, produced a safe two-pair workbook and rejected its old snapshot after scripted undo. The current exact-export verification also passed. Git diff --check passed with Windows line-ending notices. Local documentation targets resolve.

[First result](evidence/M06/held-out.json), [fresh repeat](evidence/M06/fresh/held-out.json), [package versions](evidence/M06/fresh/packages.txt), [fresh pytest output](evidence/M06/fresh/pytest.txt), [demo trace](evidence/M06/demo/trace.json) and [release interpretation](M06_EVALUATION_AND_RELEASE.md) provide the complete evidence.
