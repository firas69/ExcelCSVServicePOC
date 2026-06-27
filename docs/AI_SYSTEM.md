# CPU model feasibility

The M01 CLI loads `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` at revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`. Its pinned pooling configuration specifies 384 dimensions and mean pooling. Its sequence configuration limits inputs to 128 tokens. On fetch, the program validates artifact sizes and Git/LFS object hashes. The first successful download transferred **484,798,061 bytes of artifact payload** across eleven files. Protocol overhead and Python wheels are excluded. [Pinned model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/blob/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/README.md)

The offline trial uses “Bicycle bell”, “Sonnette de vélo” and “Rain jacket”. It computes normalized vectors twice, compares repeated outputs, and measures CPU encoding plus cosine scoring at 500 rows per side with short synthetic descriptions. The missing-weights branch uses an empty cache and runs lexical scoring on the same trial phrases. Catching a load failure here exercises the feasibility probe. Application-wide fallback and model scoring on product fixtures belong to M04 and M06.

Cosine measures directional similarity. Two product names can be near each other even when capacity or model differs. The future reviewer must see the underlying attribute evidence. The benchmark remains unscored during M01. See the [testing and evaluation record](TESTING_AND_EVALUATION.md) for outcomes and limits.

## M04 implemented retrieval

For a candidate in the hybrid pool, the score is `0.5*lexical + 0.25*(cosine+1)`. Lexical similarity spans 0 to 1. Cosine similarity spans −1 to 1, so the addition and scaling give each method a maximum contribution of 0.5. Holding the other input fixed, a 0.10 increase in lexical adds 0.05 to the score. A 0.10 increase in raw cosine adds 0.025. Equal numerical changes in lexical therefore move the score twice as much as equal changes in raw cosine. The score orders suggestions. A capacity conflict still blocks the pair.

The service now performs independent top-ten lexical/cosine retrieval, fixed hybrid reranking, three eligible proposals, two blocked evidence rows and run-wide fallback. Vectors are session-local and revision-bound proposal installation protects concurrent decisions. The CPU encoder operates offline from the verified M01 directory. Read the [M04 guide](M04_CANDIDATE_RETRIEVAL.md) for interfaces, normalization, mathematics, failure behavior and development evidence.

## M05 review integration

The application now invokes candidate retrieval in the Review stage using a session-owned encoder and vector cache. It shows hybrid or lexical fallback, similarity/provenance and attribute evidence. Human actions trigger retrieval refresh under current ownership/rejection state. The local model defaults to the M01 verified .venv/model-e8f8c21 directory. [Review behavior](M05_REVIEW_WORKFLOW.md)

## M06 held-out outcome

The frozen local scorer recovered 29/35 cross-ID true pairs at depth three versus lexical 21/35, adding eight and losing zero. Six additions were outside lexical top ten. Hybrid displayed eight labeled negatives and missed six true pairs. The synthetic splits share generation patterns, and partial pair labels prevent overall proposal precision. The model card bundled with the pinned artifact declares apache-2.0. [Full measurements and limitations](M06_EVALUATION_AND_RELEASE.md)
