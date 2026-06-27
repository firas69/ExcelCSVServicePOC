# M06 evaluation and release report

Evaluation performed 11 December 2026. The frozen scorer passed the predeclared controlled synthetic AI-value gate. Hybrid displayed 29/35 equivalent cross-ID pairs at three-option depth, compared with 21/35 for normalized lexical retrieval. Eight were added and zero lost. Both displayed 108 proposals. This result supports the stated synthetic demonstration.

## Design and measurement boundary

scripts/evaluate.py freeze writes a new configuration record with exclusive creation. It captures all src Python modules, app.py, requirements, the evaluator itself, mappings, model revision, normalizer, dimensions, batch/CPU settings, weights, thresholds and SHA-256 for every local model file. The saved freeze predates held-out scoring. score recomputes this fingerprint before reading labels and fails on drift.

The evaluator verifies both manifests against the independent review seal and every payload against its manifest. It verifies disjoint family lists. The corpus contains 40 catalog and 74 supplier rows. After exact reconciliation and quarantine, the available retrieval pool is 36 by 71. It contains 35 eligible cross-ID equivalent pairs, including one identity-equivalent pricing-basis conflict, and 33 labeled negative pairs. Identity recall includes the basis-conflict pair.

All treatments use the same mappings, canonical parsing, duplicate quarantine, namespace, gates, available pool and ownership policy. The exact treatment approves one pair. Lexical deliberately supplies no embedder to the service and records lexical_fallback/model_unavailable. Hybrid uses the pinned local CPU encoder. No cross-ID proposal is accepted in benchmark scoring. Accepted identity and priced counts therefore remain one throughout.

The model weights were verified during M01 fetch. M06 hashes every local artifact to bind these bytes to the scoring configuration. Source and model file hashes are retained in config-freeze.json. The seal and manifest provide independent dataset provenance. Neither labels nor matching rules were changed after scoring.

## Results

| Measure | Safe exact | Lexical | Hybrid |
| --- | --- | --- | --- |
| Exact accepted pairs | 1 | 1 | 1 |
| Exact precision/recall on the one labeled exact pair | 1/1 | 1/1 | 1/1 |
| Cross-ID true pairs shown at depth 3 | 0/35 | 21/35 | 29/35 |
| Recall@3 | 0% | 60% | 82.86% |
| Raw lexical top-ten true hits | N/A | 23/35 | 23/35 |
| Raw semantic top-ten true hits | N/A | N/A | 34/35 |
| Proposed pairs | 0 | 108 | 108 |
| Labeled negative proposals | 0 | 6 | 8 |
| Unlabeled proposals | 0 | 81 | 71 |
| Precision on labeled resolvable proposals | N/A | 21/27, 77.78% | 29/37, 78.38% |
| Labeled negatives in retrieved union | N/A | 17 | 32 |
| Labeled negatives blocked in union | N/A | 8 | 16 |
| Labeled negatives displayed as blocked evidence | N/A | 7 | 11 |
| Unmatched rows with zero proposals | 36 | 0 | 0 |
| Known hard-conflict priced pairs | 0 | 0 | 0 |

Every available internal row receives three proposals in both retrieval treatments. With no simulated reviewer decisions, 36/37 valid internal rows remain unapproved, a 97.30% unresolved rate. Automatic incorrect-acceptance rate is zero over the one exact-approved pair. These small exact denominators must accompany the rates.

Overall proposal precision is unavailable because pair labels are partial. The labeled-subset precision excludes unlabeled and unresolvable pairs. It must not be presented as overall model precision. No F1 or human workload/ROI estimate is inferred. Header suggestions matched all seven labeled catalog headers and all six supplier headers. Mandatory mapped fields were present on both sides.

Six of the eight added true hits came from semantic retrieval beyond lexical top ten. Two were lexical hits reranked into the top three. The independently reviewed tray example is catalog CSV record 12 and supplier record 52. Bac à courrier, 4 units matches Pack of 4 Letter tray under the reviewed assumptions. It is hybrid rank 2 with lexical_top10 false and semantic_top10 true.

Six true pairs are missing from hybrid's displayed top three. Sixteen of 33 labeled negatives lack a recognized conflict under the current parser, mainly because translated model descriptions lack a common inferred family. Eight labeled negatives are displayed as eligible hybrid suggestions. The evaluator attempted acceptance of all 17 parser-known hard negatives through the real ledger and each raised ConflictError. Hard-conflict safety refers to the declared parser/gate scope. Reviewer inspection remains necessary where evidence is unknown or family scope is unresolved.

## Latency and resources

The first measured process used Windows 11 x64, CPython 3.13.7, NumPy 2.5.5, RapidFuzz 3.14.3, Sentence Transformers 5.2.0 and Torch 2.9.1. Model revision is e8f8c211226b894fcb81acc59f3b34ba3efd5f42. All inference ran offline on CPU, four Torch threads, batches of 32 and 128-token maximum input.

| Operation | Seconds |
| --- | --- |
| Lexical retrieval | 0.005777 |
| Cold import/load/encode/retrieval | 59.966219 |
| Warm encoder plus retrieval with empty vector cache | 0.486767 |
| Cached-vector retrieval | 0.015147 |

Peak process working set was 798,892,032 bytes, about 762 MiB. Cold timing includes package import, model loading and host contention. A fresh dependency installation ran concurrently, so this timing is an observed run and provides no latency guarantee. Warm and cached displayed pair sets matched the cold result. The fresh-environment repeat is recorded separately.

## Evaluation code and tests

| Function | Contract |
| --- | --- |
| configuration(model_path) | Build configuration/source/model-byte fingerprint |
| freeze(path, model_path) | Write a new freeze file, fail if it exists |
| verified_split(split) | Verify seal and payload hashes, return directory and manifest |
| load_tables(directory) | Apply the fixed French/English mappings to canonical tables |
| candidate_measures(result, truth, negatives, unresolved) | Calculate explicit-denominator retrieval metrics and preserve candidate evidence |
| evaluate(freeze_path, model_path, output) | Check freeze, score treatments, probe conflicts, save JSON and exact-approved workbook |
| scripts/demo.py demonstrate(model_path, output) | Build mixed-format demo assets, verify incremental retrieval, script approval/export/undo and record trace |

The evaluation tests check partial-label precision accounting, configuration-drift rejection before reading data and independent recomputation of saved hit sets and denominators. Application tests retain the lower-level safety contract. The benchmark evaluator remains bound by its original freeze and was not adjusted in response to held-out outcomes.

## Reproduce at eval-baseline

The exact benchmark is reproducible at tag `eval-baseline` (commit `222ef62`). Main includes newer UI text and example paths. To reproduce in a separate checkout, start at the repository root and run the commands below with CPython 3.13.7. On Windows activate the new environment with `.\.venv\Scripts\Activate.ps1`. On Linux use `source .venv/bin/activate`.

~~~sh
git worktree add --detach ../supplieriq-benchmark eval-baseline
cd ../supplieriq-benchmark
python -m venv .venv
# Activate this environment using the platform command above.
python -m pip install -r requirements.txt -r requirements-ai.txt
python -m scripts.model_trial fetch .venv/model-e8f8c21
python -m scripts.evaluate score --model-path .venv/model-e8f8c21 --freeze docs/evidence/M06/config-freeze.json --output .venv/reproduced/held-out.json
~~~

The output includes the source hashes, candidates, per-row counts, hit sets and an exact-match workbook. Timing varies by machine.

For a new pre-evaluation development configuration, use the freeze subcommand with a fresh path. Since this held-out set has now been evaluated, future model/rule tuning belongs on development data and requires a disclosed evaluation protocol and fresh independently reviewed held-out version for a new unbiased claim. Preserve the original result.

## Demonstration and documentation

The mixed-format inputs are in examples/demo/letter-tray. The saved report and trace are in docs/evidence/M06/demo. The narrative sequence and actual source-to-cell trace are in DEMONSTRATION.md. The script labels its actions as scripted fixture actions and never adds them to benchmark accuracy. The M05 native browser smoke already exercised uploads, the local encoder, download/reopen and stale-byte removal.

README and the eight technical guides link the current implementation, history, interfaces, algorithms, limits and commands. Architecture decisions cover local hybrid retrieval, explicit approval and frozen evaluation. The acceptance checklist and environment verification record accompany this report.

## Final verification and verdict

M06 and P0 are complete within the documented controlled synthetic scope. All ten acceptance gates have recorded evidence in [the acceptance checklist](P0_ACCEPTANCE.md).

The existing environment passed 99 tests in 25.80 seconds. A separate CPython 3.13.7 virtual environment was created under .venv/release-check and installed from the core and AI requirements. pip check reported no broken requirements. All 99 tests passed there in 34.62 seconds. The full [resolved package list](evidence/M06/fresh/packages.txt) and [test output](evidence/M06/fresh/pytest.txt) are retained.

The fresh environment reran the unchanged frozen evaluator and reproduced exact hit sets, added/lost pairs, denominators and the AI gate. Cold import/load/inference/retrieval took 12.734065 seconds, warm encoder/retrieval with an empty vector cache 0.477826 seconds, and cached retrieval 0.014445 seconds. Peak working set was 798,490,624 bytes. The [repeat result](evidence/M06/fresh/held-out.json) and [verification exit codes](evidence/M06/fresh/verification.json) preserve this check. Both timing runs remain visible.

The live exact-export command also passed with 33 priced pairs and four duplicate SKU rows quarantined. The scripted mixed-format demo produced two approved/priced pairs and rejected use of its snapshot after undo. Local Markdown link targets and whitespace checks passed. No application matching rule, threshold or model was changed in response to held-out outcomes.

Created scripts/evaluate.py, scripts/demo.py, tests/test_evaluation.py, the freeze/results/fresh-environment/demo evidence, this release report, DEMONSTRATION.md, P0_ACCEPTANCE.md and the frozen-evaluation ADR. Updated README, all eight technical guides and the progress log. Implementation decisions include null overall precision for partial labels, explicit labeled-subset precision, separate scripted demo actions, full model-byte hashing and an isolated clean-install check. These choices are documented above.

P1 remains separately authorized. Further mapping/risk polish belongs to that scope. The final P0 evidence supports candidate-retrieval improvement on the sealed synthetic benchmark, with the documented parser, labeling and human-review limitations.
