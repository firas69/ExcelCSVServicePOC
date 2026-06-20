"""Render and verify one four-sheet workbook exclusively from a current snapshot."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext
from io import BytesIO
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from types import MappingProxyType
from typing import Mapping
import unicodedata

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from .calculations import calculate_metrics
from .reconciliation import ApprovedSnapshot, current_snapshot
from .summary import Fact, Statement, _facts, render_summary
from .utils import adjust_column_widths


class ExportError(ValueError):
    """Output cannot faithfully represent or verify this snapshot."""


HEADERS = {
    "Summary": ("Fact ID", "Description", "Value", "Unit"),
    "Approved Matches": ("Catalog row ID", "Supplier row ID", "Catalog SKU", "Supplier SKU", "Catalog product",
                         "Supplier product", "Method", "Finance eligible", "Basis issues", "Currency",
                         "Old cost", "New cost", "Selling price", "Cost difference", "Cost change %",
                         "Old margin %", "New margin %", "Deterioration pp", "Lead days", "Risk flags", "Note",
                         "Decision event", "Catalog evidence", "Supplier evidence", "Supplier status",
                         "Stock quantity", "Available quantity", "Risk rank"),
    "Open Items": ("Side", "Source row ID", "Source position", "SKU", "Product", "Disposition", "Issues",
                   "Blocked exact pair evidence"),
    "Audit Trail": ("Event ID", "Run ID", "Expected revision", "New revision", "Action", "Catalog row ID",
                   "Supplier row ID", "Target event ID", "Actor", "UTC timestamp", "Reason"),
}
MONEY = {"Old cost", "New cost", "Selling price", "Cost difference"}
RATIOS = {"Cost change %", "Old margin %", "New margin %"}


@dataclass(frozen=True)
class ReportData:
    digest: str
    facts: tuple[Fact, ...]
    statements: tuple[Statement, ...]
    sheets: Mapping[str, tuple[tuple, ...]]


def _evidence(product):
    entries = [f"{e.attribute}={e.value} ({e.source}, {e.rule})" for e in product.attributes.evidence]
    unknown = [key for key in ("brand", "model", "capacity", "pack_quantity", "manufacturer_ref",
                               "manufacturer_ref_namespace") if not product.attributes.values(key)]
    if unknown:
        entries.append("Unknown: " + ", ".join(unknown))
    return " | ".join(entries)


def prepare_report_data(snapshot: ApprovedSnapshot) -> ReportData:
    with current_snapshot(snapshot):
        metrics = calculate_metrics(snapshot)
        facts = _facts(snapshot, metrics)
        owner = snapshot.owner
        summary = [(f.fact_id, f.text, f.value, f.unit) for f in facts]
        statements = render_summary(facts)
        summary.extend((", ".join(s.fact_ids), s.text, None, "management summary") for s in statements)
        metadata = {"snapshot.digest": snapshot.digest, "run.id": snapshot.run_id,
                    "ledger.revision": snapshot.revision, "finance.version": snapshot.config_version,
                    "run.sku_namespace": owner.sku_namespace, "finance.currency": snapshot.declaration.currency,
                    "finance.tax_basis": snapshot.declaration.tax_basis, "finance.price_unit": snapshot.declaration.price_unit,
                    "threshold.low_margin_ratio": str(snapshot.thresholds.low_margin),
                    "threshold.cost_increase_ratio": str(snapshot.thresholds.large_cost_increase),
                    "threshold.lead_days": snapshot.thresholds.long_lead_time}
        for table in owner.tables:
            metadata.update({f"{table.side}.sha256": table.raw.sha256, f"{table.side}.sheet": table.raw.sheet or "csv",
                             f"{table.side}.mapping": table.mapping_version, f"{table.side}.filename": table.raw.filename})
        summary.extend((key, "Run configuration", value, None) for key, value in metadata.items())
        flagged = sorted((key for key, value in metrics.items() if value.risk_flags))
        flagged.sort(key=lambda key: (metrics[key].deterioration_pp, metrics[key].difference,
                                      owner.supplier[key[1]].row.fields["lead_time_days"] or 0), reverse=True)
        ranks = {key: rank for rank, key in enumerate(flagged, 1)}
        approved = []
        for pair in snapshot.pairs:
            left, right = pair.internal.row, pair.supplier.row
            a, b = left.fields, right.fields
            m = metrics.get((left.row_id, right.row_id))
            financial = (m.old, m.new, m.selling, m.difference, m.change_ratio, m.old_margin, m.new_margin,
                         m.deterioration_pp) if m else (None,) * 8
            approved.append((left.row_id, right.row_id, a["sku"], b["sku"], a["product_name"], b["product_name"],
                             pair.decision.request.action, bool(m), ", ".join(pair.finance_issues),
                             snapshot.declaration.currency, *financial, b["lead_time_days"],
                             ", ".join(m.risk_flags) if m else None, m.note if m else None,
                             pair.decision.request.event_id, _evidence(pair.internal), _evidence(pair.supplier),
                             b["supplier_status"], a["stock_quantity"], b["available_quantity"],
                             ranks.get((left.row_id, right.row_id))))
        blocked = {}
        for (iid, sid), reasons in owner.blocked_exact.items():
            blocked[iid] = f"{sid}: {', '.join(reasons)}"
            blocked[sid] = f"{iid}: {', '.join(reasons)}"
        open_items = []
        for side, index in (("internal", owner.internal), ("supplier", owner.supplier)):
            for key, product in index.items():
                state = snapshot.dispositions[key]
                if state != "approved_identity":
                    row = product.row
                    open_items.append((side, key, row.source.position, row.fields["sku"], row.fields["product_name"],
                                       state, ", ".join(product.issues), blocked.get(key)))
        audit = []
        for event in snapshot.events:
            r = event.request
            audit.append((r.event_id, r.run_id, r.expected_revision, event.new_revision, r.action, r.internal_id,
                          r.supplier_id, r.target_event_id, event.actor, event.timestamp_utc, r.reason))
        sheets = {"Summary": tuple(summary), "Approved Matches": tuple(approved),
                  "Open Items": tuple(open_items), "Audit Trail": tuple(audit)}
        return ReportData(snapshot.digest, facts, statements, MappingProxyType(sheets))


def _literal(text):
    leading = next((c for c in text if not c.isspace() and not unicodedata.category(c).startswith("C")), "")
    safe = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", lambda m: f"\\u{ord(m[0]):04x}", text)
    if leading in ("=", "+", "-", "@"):
        safe = "'" + safe
    if len(safe) > 32767:
        raise ExportError("Text exceeds Excel's cell limit.")
    return safe


def _excel_value(value, column):
    if isinstance(value, str):
        return _literal(value) or None
    if type(value) is int and abs(value) > 999_999_999_999_999:
        raise ExportError("Integer exceeds Excel's reliable precision.")
    if not isinstance(value, Decimal):
        return value
    step = Decimal("0.001") if column in RATIOS else Decimal("0.1") if column == "Deterioration pp" else Decimal("0.01")
    with localcontext() as ctx:
        ctx.prec = max(34, value.adjusted() + 8)
        rounded = value.quantize(step, rounding=ROUND_HALF_UP)
    number = float(rounded)
    significant = format(rounded.copy_abs(), "f").replace(".", "").lstrip("0").rstrip("0")
    if not math.isfinite(number) or len(significant) > 15 or Decimal(str(number)) != rounded:
        raise ExportError("Rounded amount exceeds Excel's reliable numeric precision.")
    return number


def _render_verified_report(snapshot):
    data = prepare_report_data(snapshot)
    book = Workbook()
    book.remove(book.active)
    expected = {}
    for name, headers in HEADERS.items():
        sheet = book.create_sheet(name)
        sheet.freeze_panes = "A2"
        sheet.append(headers)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="23495B")
        expected[name] = [headers]
        for index, row in enumerate(data.sheets[name], 2):
            values = tuple(_excel_value(value, col) for col, value in zip(headers, row, strict=True))
            expected[name].append(values)
            sheet.append(values)
            for column_number, col in enumerate(headers, 1):
                cell = sheet.cell(index, column_number)
                if isinstance(cell.value, str):
                    cell.data_type = "s"
                if col in MONEY:
                    cell.number_format = f'"{snapshot.declaration.currency}" #,##0.00'
                elif col in RATIOS:
                    cell.number_format = "0.0%"
                elif col == "Deterioration pp":
                    cell.number_format = '0.0" pp"'
        sheet.auto_filter.ref = sheet.dimensions
        adjust_column_widths(sheet)
    output = BytesIO()
    book.save(output)
    book.close()
    checked = load_workbook(output, data_only=False)
    try:
        if checked.sheetnames != list(HEADERS):
            raise ExportError("Workbook sheet verification failed.")
        for sheet in checked:
            rows = expected[sheet.title]
            if sheet.max_row != len(rows) or sheet.max_column != len(rows[0]):
                raise ExportError("Workbook dimensions disagree with the snapshot.")
            for cells, values in zip(sheet.rows, rows, strict=True):
                for cell, value in zip(cells, values, strict=True):
                    if cell.data_type == "f" or cell.hyperlink or cell.value != value:
                        raise ExportError("Workbook cell verification failed.")
                    if type(value) in (int, float) and cell.data_type != "n":
                        raise ExportError("Workbook numeric type verification failed.")
    finally:
        checked.close()
    with current_snapshot(snapshot):
        return data, output.getvalue()


def generate_price_comparison_report(snapshot: ApprovedSnapshot, output_path) -> ReportData:
    """Validate before publishing. Path destinations are replaced atomically."""
    with current_snapshot(snapshot):
        data, payload = _render_verified_report(snapshot)
        if isinstance(output_path, (str, Path)):
            path = Path(output_path)
            with NamedTemporaryFile(dir=path.parent, delete=False) as file:
                temp = Path(file.name)
            try:
                temp.write_bytes(payload)
                os.replace(temp, path)
            finally:
                temp.unlink(missing_ok=True)
        else:
            output_path.seek(0)
            output_path.write(payload)
            output_path.truncate()
            output_path.seek(0)
        return data


write_excel_report = generate_price_comparison_report
