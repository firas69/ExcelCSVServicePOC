# Technologies exercised in M01

M03 adds the pinned `iso4217==1.16.20260101` code enumeration to validate run declarations locally. Standard-library Decimal supports base-ten financial calculations with explicit precision and half-up display rounding. A per-run reentrant lock allows nested finance and export checks while serializing decisions with publication. Openpyxl now owns all four worksheet writes and the independent reopen check. See the [rules, rounding example and publication trade-offs](M03_RECONCILIATION_AND_EXPORT.md).

| Technology | Mechanism, choice and limit |
|---|---|
| Python, pandas and Streamlit | The current app passes in-memory pandas frames between cleaning, matching and pricing. This supports a small local workflow. Reading identifiers with inferred types and joining duplicate SKUs can corrupt identity. Streamlit is installed for compatibility with the current UI. M01 verifies the report service independently of the UI. |
| openpyxl and pytest | openpyxl reopens the actual workbook to inspect values, formats and coordinates. pytest executes the five legacy test modules plus fixture checks with temporary output directories. Eight passing legacy tests coexist with the duplicate-pricing defect. |
| CSV, JSON and SHA-256 | The standard library writes source rows, serializes ground truth and hashes literal bytes. This keeps benchmark generation independent of pandas inference and the encoder. A content hash detects change. Independent label review determines whether the answer is correct. |
| Sentence Transformers and PyTorch | The checkpoint tokenizes text and computes contextual vectors on CPU. Masked mean pooling averages the non-padding token vectors into one 384-component sentence vector. Normalization makes a vector's self-dot-product approximately one. At a maximum sequence length of 128 tokens, late identifiers can be truncated. |
| NumPy | Normalized vector dot products give cosine similarity. For vectors (1, 0) and (0.6, 0.8), the dot product is 0.6. A matrix of 500 catalog vectors times 500 transposed supplier vectors gives 250,000 scores. Batching the encodings limits intermediate memory while retaining every comparison. |
| RapidFuzz | The missing-weights probe compares lowercased trial strings using `token_sort_ratio`. Sorting tokens discounts word order, but different-language words may have little overlap. The probe reports the library's 0–100 scale. The planned retrieval service will normalize this to 0–1. |
| psutil and performance counters | The trial uses elapsed wall time and process peak resident memory, which includes native tensor allocations. Timings depend on CPU threads, model cache, OS file cache, input length and competing processes. |

The installed package metadata reports BSD-3-Clause for pandas, PyTorch and psutil, MIT for openpyxl, RapidFuzz and pytest, and Apache-2.0 for Streamlit, Sentence Transformers and Transformers. The NumPy wheel declares BSD-3-Clause, 0BSD, MIT, Zlib and CC0-1.0. The pinned model card declares Apache-2.0. The exact installed dependency versions are in the [environment record](evidence/M01/environment.txt). The [checkpoint and architecture](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42) identify the published artifacts.

## M02 parser and mapping choices

Python's `csv.reader` handles quoting and embedded newlines with a strict dialect. The importer reads before pandas can infer integer identifiers or convert `NA` to a null. `zipfile` exposes XLSX member counts and expanded sizes before workbook loading. The additional dependency `defusedxml==0.7.1` streams package XML with DTDs disabled during preflight. This permits inspecting formula tags and checking cell coordinates directly. openpyxl 3.1.5 provides sheet resolution, Excel cell types and date handling. Its read-only worksheet part path is used to associate native numeric XML tokens with the chosen worksheet. Recheck this integration when upgrading openpyxl.

The XLSX reader traverses worksheet XML to verify the full workbook, then decodes the selected worksheet. This costs extra I/O and permits catching an invalid cell on an unselected sheet before returning a table. Reading the original numeric token into Decimal avoids introducing binary float rounding into mapped prices. Money parsing and quantity validation occur before later finance logic.

RapidFuzz's normalized Indel similarity (`fuzz.ratio`) compares unresolved column labels with a small curated alias set. Its score indicates string similarity. Fixed screening defaults of 80/100 and a five-point ambiguity window keep close competing names visible. Generic internal “Price”, for example, requires a choice between cost and selling price. Exact aliases avoid fuzzy work for known headers. Header counts are bounded to 50. No model weights are involved in column suggestions.

## M04 retrieval technologies

RapidFuzz token-sort supplies normalized lexical similarity. Sentence Transformers runs pinned multilingual MiniLM locally on CPU. NumPy validates and normalizes 384-dimensional vectors and computes exhaustive cosine scores over the capped pool. NumPy 2.5.5 is now an explicit core dependency. AI extras load lazily. [Algorithms and selection trade-offs](M04_CANDIDATE_RETRIEVAL.md)

## M05 Streamlit execution

Streamlit callbacks apply revision-bound actions before the normal script rerun. Sidebar widgets remain rendered across stages to preserve their values. Standard radio navigation, inputs and tables provide the three-stage flow. pandas formats report previews and openpyxl reads the same generated bytes supplied to download. [Implementation choices](M05_REVIEW_WORKFLOW.md)

## M06 reproducibility tools

SHA-256 binds configuration, code, dataset and model bytes. JSON evidence retains per-candidate provenance and reproducible denominators. time.perf_counter measures elapsed stages and psutil records Windows peak working set including native tensor allocations. openpyxl creates the mixed-format demo catalog and reopens the final workbook. pytest verifies metric accounting and freeze enforcement. [Measurement methodology](M06_EVALUATION_AND_RELEASE.md)
