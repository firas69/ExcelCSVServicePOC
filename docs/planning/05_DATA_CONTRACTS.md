# Data contracts and financial formulas

## Source and canonical records

P0 accepts one internal catalog and one supplier update per run, literal `.csv` or `.xlsx` only. Read raw headers before pandas-style deduplication. CSV provenance is a **1-based data-record ordinal** (a multiline quoted record still counts once), with optional start-line evidence; XLSX provenance is the **actual worksheet row number**. A row ID is `side:file_sha256:sheet_or_csv:record_ordinal_or_worksheet_row`. It never derives from a SKU, cleaned value, DataFrame index or sort order. Store the original header/value and cell type as evidence. Duplicate normalized headers block mapping. Literal CSV strings such as `00123` and `NA` remain literal identifiers. Numeric XLSX SKU/reference cells are not accepted as identifiers, even if a number format displays leading zeros; the user must supply text cells or leave the optional ID unmapped. Formula cells anywhere in an XLSX input are rejected, including cached-price formulas. P0 import profiles are explicit `dot_decimal` and `comma_decimal`, with no ambiguous thousands separator; mixed/ambiguous formats become row issues.

Canonical internal required fields: `product_name: nonblank str`, `old_cost: Decimal >= 0`, `selling_price: Decimal > 0`; canonical supplier required: `product_name: nonblank str`, `new_cost: Decimal >= 0`. Optional both sides: `sku`, `manufacturer_ref`, `manufacturer_ref_namespace`, `brand`, `model`, `category`, `capacity`, `pack_quantity`, `price_unit`, `currency`; side-specific `stock_quantity`, `available_quantity`, `lead_time_days`, `supplier_status`. Missing optional fields are `null`, never invented. A run declaration contains `currency` (ISO code), `tax_basis=exclusive`, `price_unit=each|pack_of_N`, `sku_namespace` or `not_comparable`, import profile and finance thresholds. If mapped currency/price-unit fields disagree with the run declaration, the affected row is financially ineligible; no conversion is inferred. Duplicate nonblank normalized SKUs on either side quarantine every row sharing that key from exact acceptance. Nonfinite, negative or unparseable money and noninteger/negative quantities are row issues; issue severity determines identity and finance eligibility. Legacy cleaners that require currently optional columns become compatibility helpers, not the canonical ingestion contract.

```json
{
  "row_id": "internal:sha256...:Sheet1:4",
  "source": {"filename": "catalog.xlsx", "sheet": "Sheet1", "worksheet_row": 4},
  "fields": {"sku": "SSD-990P-1T", "product_name": "Samsung SSD 990 PRO 1TB", "old_cost": "89.00", "selling_price": "129.00", "currency": "USD", "price_unit": "each"},
  "attributes": {"brand": "samsung", "model": "990 pro", "capacity_gb": "1000", "pack_quantity": 1},
  "issues": []
}
```

Column suggestion: `{source_header, target_field, method: alias|fuzzy|manual, score, evidence, alternatives, status: suggested|confirmed|ambiguous|invalid}`. `score` is similarity, not confidence. Confirmed mappings are injective in both directions and cover all required fields. A manual correction is saved with mapping version; no raw header is overwritten.

`RetrievalResult` is `{run_id, mode: hybrid|lexical_fallback, model_revision|null, candidates_by_internal_id, blocked_evidence_by_internal_id, degraded_reason|null}`. Candidate is `{internal_id, supplier_id, lexical_score, cosine_score|null, rank_score, lexical_top10, semantic_top10, shown_rank, identity_gate, attribute_evidence, conflicts}`. A proposal is a pair-level view, never a row disposition. An audit event is `{event_id, run_id, expected_ledger_revision, new_ledger_revision, action: accept|reject|undo|auto_exact, internal_id, supplier_id, target_event_id|null, actor: local_user|system, timestamp_utc, reason}`. No authentication is implied. A decision write requires current `run_id` **and** `expected_ledger_revision`; retries with the same event ID are idempotent, stale or conflicting writes fail. Undo restores the state before the target event only when doing so cannot violate a later assignment; otherwise the user first undoes that assignment.

Each **source row** has one primary disposition: `invalid`, `approved_identity`, `pending_review`, or `unpaired_in_run`; the last is not a verified supplier absence. Derive dispositions from current accepted pairs and eligible candidates after every event. Rejected pairs are excluded from proposals for the session. A row whose alternatives are all rejected becomes `unpaired_in_run`; a row left untouched with alternatives remains `pending_review`; a proposal whose supplier becomes owned is removed and the internal row remains pending if alternatives exist, otherwise unpaired. Risk flags, data-quality issues and audit events are secondary views and may overlap approved rows. Count internal rows, supplier rows, accepted **pairs**, shown proposals and audit **events** in separate units. Per-side disposition counts must sum to each side's source-row count. `ApprovedSnapshot` contains source/mapping hashes, run ID, ledger revision, accepted identity pairs, independently checked `financially_eligible_pairs`, run declaration, threshold/config version and snapshot digest. No raw DataFrame can substitute for this snapshot at any report-producing entry point.

| Action/change | Ledger effect | Snapshot/report effect |
| --- | --- | --- |
| Accept eligible pair | Append event, reserve both rows, increment revision | Invalidate metrics and bytes; recompute finance gate. |
| Reject pair | Append pair rejection, increment revision, show next eligible alternative | Invalidate snapshot and bytes; rejected pair cannot reappear in this run. |
| Undo event | Append compensating event if later assignments permit, increment revision | Invalidate snapshot/bytes and recompute dispositions. |
| Source, sheet or mapping change | New run ID; clear decisions, rejections and candidates | Clear all snapshots/bytes. |
| Currency, quote unit, tax or threshold change | Preserve identity ledger; increment finance-config version | Recompute finance eligibility, metrics, summary and bytes. |

Compute snapshot digest from canonical serialized source hashes, selected sheets, mapping/normalization version, run ID, ledger revision, accepted pair IDs, run declaration and thresholds. A report request compares this digest with the current controller state before and after generation; stale bytes are never offered for download. The `Open Items` sheet is a row view (not a pair partition) and can list pending alternatives with pair IDs. The `Approved Matches` sheet is a pair view; risk flags may appear on the same approved pair without creating another counted pair.

## Financial contract

Identity approval and pricing eligibility are independent. The user confirms a run-level currency, tax-exclusive cost/sell basis and price unit before calculation. An explicit supplier `pack_of_N` must equal the catalog basis or be converted only by a separately documented, validated rule (no conversion in P0). A known mismatch, unknown basis that cannot be resolved by the run declaration, or contradictory row currency blocks that pair's financial metrics even if identity is approved. No automatic currency conversion. Use `Decimal` from input parse through comparisons; configure one precision/`ROUND_HALF_UP` context. Compare unrounded ratios with `>` for large-cost/long-lead alerts and `<` for low-margin alert; equality does not trigger. Round only displayed money to 2 places and percentages to 1 decimal percentage point. For XLSX, convert quantized monetary `Decimal` to a finite numeric cell deliberately and apply an ISO-currency display format; reopen to verify the cell is numeric, not text. This serialization boundary does not change calculations. If `old_cost=0`, cost-change ratio is undefined and blank with reason. A nonpositive sell price is invalid for finance. For a financially eligible pair:

```text
cost_difference = new_cost - old_cost
cost_change_ratio = cost_difference / old_cost          (old_cost > 0)
old_margin_ratio = (selling_price - old_cost) / selling_price
new_margin_ratio = (selling_price - new_cost) / selling_price
margin_deterioration_pp = 100 * (old_margin_ratio - new_margin_ratio)
target_price = new_cost / (1 - target_margin_ratio)     (0 <= target < 1; P1)
preserve_old_margin_price = new_cost / (1 - old_margin_ratio) (denominator > 0; P1)
```

Example: old cost 10, new cost 12, sell price 20 ⇒ cost difference 2, cost change 20%, old margin 50%, new margin 40%, deterioration 10 percentage points. Negative margin occurs if new cost > sell price. Risk rank may sort by margin deterioration, then absolute cost increase and lead time, but must show its rule and never imply revenue impact. Category totals may sum costs only when unit counts have a justified interpretation; P0 uses counts and per-product averages.

## Narrative and export schemas

P0 `SummaryFacts` is an allowlisted, bounded list of fact IDs, pair IDs, metric names, values, units and issue codes generated only from the current snapshot. P0 renders deterministic bullets. P1 may let a provider select `{claim_type, fact_ids}` from a fixed vocabulary, after which application code renders product names, values, directions and units from facts. Free-form generated financial sentences are disallowed. Send only necessary fields under an approved data policy. The P0 workbook has four sheets: `Summary`, `Approved Matches` (risk flags here), `Open Items` (pending/unpaired/invalid with clear row side and status), and `Audit Trail`. It shows financially ineligible approved identities without metrics. Only a final writer consumes the current snapshot and neutralizes user-origin text beginning, after whitespace/control characters, with `=`, `+`, `-`, or `@`; numeric fields remain numeric. Report byte cache key includes run/source hashes, sheet/mapping version, ledger revision, finance declaration and threshold version. Any decision/config change invalidates the download. Reopen the finished workbook and assert cell types, sheet counts and no formula/hyperlink cells.
