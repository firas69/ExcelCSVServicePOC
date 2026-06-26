# M04 candidate retrieval

Implemented 10 December 2026 under the owner's NEXT authorization. T06 adds a callable retrieval service and a reproducible development command. M05 owns the Streamlit review interface. M06 owns held-out scoring and the AI-value release verdict.

## Responsibilities and interfaces

| File or symbol | Inputs and output | Responsibility |
| --- | --- | --- |
| src/candidate_retrieval.py, normalized_text | IndexedProduct to str | Canonical identity tokens followed by description and category |
| MatchConfig | Fixed P0 defaults | Search 10, display 3, blocked evidence 2, ambiguity gap 0.05, maximum pool 500 |
| LocalEmbedder | Verified local M01 model directory | Lazy CPU encoder, 32-text batches, 128 tokens, 384 dimensions |
| VectorCache.encode | Texts, encoder, ledger run ID to normalized matrix | Validate complete coverage, reuse vectors inside the session |
| retrieve_candidates | Ledger, optional config, encoder and cache to RetrievalResult | Snapshot, retrieve, gate and atomically install proposals |
| ReconciliationLedger.retrieval_pool | No arguments | Capture run/revision, available products and rejected pairs under lock |
| ReconciliationLedger.set_proposals | Pairs, run ID, expected revision to installed revision | Validate identity, ownership and rejection state before replacement |
| scripts/dev_retrieval.py | Local model path and output path | Measure the fixed development split and save candidate evidence |
| tests/test_candidate_retrieval.py | Disposable products and deterministic encoders | Verify ranking, provenance, failure and state transitions |

A caller creates the ledger through reconcile_exact, owns one VectorCache and LocalEmbedder in its session, then calls retrieve_candidates. RetrievalResult carries the installed revision required by the subsequent ReviewAction. A changed ledger makes an in-flight retrieval fail with ConflictError. Loading and encoding happen outside the ledger lock. Pair installation happens inside the lock after rechecking the captured revision. An unchanged proposal set preserves the revision.

The result contains immutable mappings of eligible candidates, blocked evidence, the complete retrieved union and per-internal ambiguity flags. Every candidate preserves source row IDs, lexical and cosine scores, hybrid rank, independent top-ten provenance, display rank, identity gate and both products' extracted attribute evidence. Union candidates have no display rank.

## Normalization and scoring

The normalizer uses Unicode NFKC, case folding and whitespace collapse. It puts extracted brand, model, manufacturer reference, canonical capacity and pack count before description/category. Parsed capacity and contextual pack spans are removed from the description because their canonical values already appear in the prefix. Thus the fixture descriptions SSD 1 TB and SSD 1000 GB both produce "1000 gb ssd". Source SKU, financial fields, stock and supplier status are excluded. The normalizer version is identity-text-v1.

RapidFuzz token_sort_ratio sorts tokens and computes normalized string similarity. Dividing by 100 produces the lexical score L. The same text enters the multilingual MiniLM encoder. Sentence Transformers performs tokenization, transformer inference and mean pooling from the pinned local artifact. NumPy normalizes each vector to unit length and computes a matrix product. The resulting cosine C is clamped to [-1, 1].

For each internal row, both methods independently search available suppliers after pair rejections. Each retains ten rows without a cutoff. Their union contains at most twenty. Every union member has both scores in hybrid mode. The ranking formula is 0.5 L + 0.5 ((C + 1) / 2). Exact ties sort by ascending supplier source row ID. Lexical fallback ranks by L alone.

Existing attribute conflict rules partition the ranked union. The service returns up to three eligible options and up to two blocked evidence rows. Blocked pairs consume their own evidence slots. A top-two eligible score gap less than or equal to 0.05 sets ambiguity true. A single available candidate has ambiguity false. Similarity expresses a ranking score. Human acceptance with a reason remains necessary for every cross-ID proposal.

## State, failures and resource limits

Exact-approved, invalid and supplier-owned rows leave the pool. Rejected pairs leave both searches, enabling the next retrieval to refill displayed options. Undo restores eligibility subject to the existing ownership rules. No candidate action creates an approval event.

More than 500 valid unmatched rows on either side raises ValueError before inference. A closed/stale ledger raises ConflictError. An empty pool returns lexical_fallback with empty_pool when an encoder was supplied. No encoder returns model_unavailable. A model load/encode error or malformed, missing, zero, nonfinite or wrong-dimensional vector changes the entire result to lexical_fallback. Error metadata contains the exception class only. It excludes exception messages that could include source data.

VectorCache keys contain normalizer version, model revision and normalized-text SHA-256. New ledger IDs clear its vectors, including source, worksheet and mapping changes represented by a new ledger. All vectors in a returned matrix are revalidated. Fresh vectors are committed only after complete-batch validation. The cache and encoder belong to one session and must not be shared between concurrently executing sessions.

The model directory is an operator-supplied, trusted artifact previously verified by scripts/model_trial.py fetch. LocalEmbedder resolves it to an absolute path and sets Hugging Face and Transformers offline flags before lazy import. It uses local_files_only=True. The revision attribute identifies the configured artifact. This service does not independently hash every model file on each inference. Arbitrary replacement of that directory can invalidate model provenance.

NumPy is a direct pinned core dependency because lexical and hybrid share one service implementation. Optional AI libraries import only when LocalEmbedder runs. Fixed configuration rejects deviations from P0 defaults. Future tuning requires a versioned development change. The cap keeps exhaustive CPU matrix search bounded. Long descriptions can still lose evidence after the 128-token limit. Unknown attributes and a limited product-family parser remain sources of weak suggestions.

## Reproduction and evidence

Run from ExcelCSVServicePOC in the existing environment.

~~~powershell
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m scripts.dev_retrieval --model-path .venv/model-e8f8c21 --output docs/evidence/M04/dev-retrieval.json
~~~

The first command covers source ingestion, mapping, identity, finance, export and retrieval. Focused fixtures test independent semantic recovery beyond lexical top ten, a high-cosine capacity decoy with a compatible alternative, ties, rejection refill/undo, cache reuse, new-run invalidation, vector failures, the cap and stale inference.

The second command uses explicit mappings for the sealed development CSV schemas. Both treatments share a ledger, parsing and available pool. It records source, manifest and label hashes, package versions, exact coverage, cross-ID hits, raw top-ten hits, hard negatives, proposal counts, added/lost pairs, all displayed candidate evidence, timings and Windows peak working set. The warm measurement includes cache reuse and ranking. The cold measurement includes import/loading and inference. These timings describe this process and small sample.

The denominator includes identity-equivalent cross-ID pairs even when a separate currency conflict excludes pricing. Label coverage is partial, so the command reports labeled negative proposals rather than interpreting all unlabeled pairs as false. It never simulates reviewer approval. The exact-approved count is asserted unchanged after all retrieval runs.

The synthetic splits share generation patterns. Measurements describe a controlled synthetic development benchmark. The held-out release gate is evaluated in M06 after configuration freeze.

## Manual service trace

The gate test constructs an internal SSD 1 TB and two supplier records, SSD 2 TB under the same SKU and SSD 1000 GB under another SKU. Exact reconciliation records the capacity conflict. Retrieval displays the compatible alternative and returns the conflicting supplier as blocked evidence. Freezing before human action yields zero approved pairs. Attempting to accept the blocked pair raises ConflictError. Accepting the eligible pair with the current revision creates one approval event and allows a subsequent finance snapshot.

In the fallback trace, one zero vector causes all displayed cosine values to become null and all semantic provenance flags to become false. Ranking uses lexical scores throughout the result. In the stale trace, closing the run inside the test encoder prevents proposal installation.

## Scope and decisions

M04 adds a CLI entry point for reproducible measurements and keeps the review widgets in M05. MatchConfig and result dataclasses live beside the service to keep the fixed retrieval contract together. The ambiguity boundary is inclusive. Raw union evidence is retained for auditing retrieval provenance. These are implementation choices within T06. The detailed development outcome is recorded in TESTING_AND_EVALUATION.md and the JSON evidence.
