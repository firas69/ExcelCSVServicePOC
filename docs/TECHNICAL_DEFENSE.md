# SupplierIQ technical defense

**How is a stale or duplicated purchase price kept out of the workbook?** The ledger quarantines duplicate identifiers before constructing any pair, checks ownership on each write, and issues one current snapshot. A change to the declaration or a decision revokes that snapshot for every finance and export entry. Exact identity still needs compatible commercial terms for pricing. The generated sample places all four SKU-1020 rows in Open Items. [Executed evidence](evidence/M03/exact-export.json)

**How can a passing test suite still produce a misleading margin?** The legacy tests cover exact grouping and basic arithmetic. They do not cover a duplicated key that also appears on the other side of the join. Both first rows survive and a plausible price is calculated. The in-memory workbook probe makes that behavior observable at a named cell.

**Why use a distinct CPU trial?** Installing inference packages and verifying a pinned model can run offline are hardware and integration questions. Product retrieval quality needs a separate experiment with reviewed labels, equal review depth and identical eligibility rules.

**Why keep identity and finance labels separate?** The EUR example is the same product as the USD catalog row. It still cannot yield a meaningful cost change under the USD-only declaration. The label review packet shows both verdicts and their source evidence.

**What does the seal establish?** The reviewer accepted the packet and the independently recomputed hashes identify the corresponding manifest bytes. Tests resolve the hashes down to the original CSVs and labels. Held-out performance can support a controlled synthetic benchmark claim once the development configuration is frozen. Both splits share generation patterns. Performance on real supplier files requires separate evaluation. [Review seal](../data/evaluation/SEAL.json)

**Why reject an Excel SKU displayed as 00123?** Excel can store the number 123 and apply a five-digit display mask. A different source might treat 123 and 00123 as distinct identifiers. The importer retains the native cell type and requires a text identifier for a mapped SKU. A real CSV or Excel text value of 00123 survives.

**Why stop on competing header mappings?** A wrong choice between current cost and selling price changes financial meaning. The mapping service exposes the competing candidates, accepts an explicit selection, and rejects two source columns mapped to one field. A row with a malformed cost retains its source value and a coded error for investigation.

## M04 interpretation limits

Development comparisons use identical normalized text, pools and gates. The observed development extra top-three true hits were already in lexical top ten, so that result demonstrates semantic reranking. Four translated model variants can remain eligible because the existing parser lacks a common family scope. Human review must inspect their model evidence. The synthetic generation patterns and partial pair labeling limit interpretation. M06 records the held-out result below. [Detailed design and limits](M04_CANDIDATE_RETRIEVAL.md)

## M05 safety across reruns

The renderer captures each button's expected revision. The ledger rejects stale actions and conflicting ownership independently of widget state. A changed snapshot digest removes report bytes before a download can render. Automated tests cover decision and configuration transitions, and the native Edge smoke confirmed removal after a 20-to-46 percent margin-threshold change. [Executed evidence](evidence/M05/verification.json)

## M06 measured claim

The held-out AI-value gate passed with eight added true top-three pairs and zero lost. Exact scoring approved one pair, and cross-ID scoring made no approval decisions. Seventeen parser-known hard-negative acceptance attempts failed. Sixteen labeled negatives lack a parser-recognized conflict, and eight appeared as eligible hybrid suggestions. Human review remains essential. Labeled-subset precision is 29/37, while overall precision is unavailable because 71 of 108 hybrid proposals are unlabeled. The [release report](M06_EVALUATION_AND_RELEASE.md) explains these denominators and the synthetic claim boundary.
