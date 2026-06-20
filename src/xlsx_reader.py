"""Bound and inspect OOXML before reading a selected worksheet."""

from decimal import Decimal
from io import BytesIO
from math import isfinite
from zipfile import ZipFile

from defusedxml import ElementTree as xml
from openpyxl import load_workbook
from openpyxl.utils.cell import coordinate_to_tuple, range_boundaries
from openpyxl.xml.constants import SHEET_MAIN_NS

from . import config
from .models import InputError, RawCell, RawRow

NS = "{" + SHEET_MAIN_NS + "}"
WORKBOOK = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
SHEET = "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
STRINGS = "application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"


def _shape(row: int, column: int) -> None:
    if not (1 <= row <= config.MAX_DATA_ROWS + 1 and 1 <= column <= config.MAX_COLUMNS):
        raise InputError("shape_limit", "Worksheet exceeds the supported row or column range.")


def _parts(archive: ZipFile) -> dict[str, str]:
    entries = archive.infolist()
    if len(entries) > config.MAX_ARCHIVE_ENTRIES or sum(e.file_size for e in entries) > config.MAX_EXPANDED_BYTES:
        raise InputError("archive_limit", "Workbook exceeds the ZIP member or expanded-byte limit.")
    if len({e.filename for e in entries}) != len(entries) or any(e.flag_bits & 1 for e in entries):
        raise InputError("invalid_archive", "Encrypted workbooks and duplicate archive members are unsupported.")
    with archive.open("[Content_Types].xml") as stream:
        manifest = xml.parse(stream, forbid_dtd=True).getroot()
    types = {item.get("PartName", "").lstrip("/"): item.get("ContentType", "") for item in manifest}
    if WORKBOOK not in types.values() or any(
        "macro" in item.get("ContentType", "").lower() or "vba" in item.get("ContentType", "").lower()
        for item in manifest
    ) or any(e.filename.lower().endswith("vbaproject.bin") for e in entries):
        raise InputError("unsupported_workbook", "Supply a standard macro-free XLSX workbook.")
    return types


def _scan_part(archive: ZipFile, path: str, *, keep_numbers: bool = False) -> dict:
    """Check physical coordinates and formulas; keep exact numeric tokens for the selected sheet."""
    numbers = {}
    row = column = 0
    with archive.open(path) as stream:
        for event, node in xml.iterparse(stream, events=("start", "end"), forbid_dtd=True):
            tag = node.tag
            if event == "start":
                if tag == NS + "dimension":
                    left, top, right, bottom = range_boundaries(node.attrib["ref"])
                    _shape(top, left)
                    _shape(bottom, right)
                elif tag == NS + "row":
                    next_row = int(node.get("r", row + 1))
                    _shape(next_row, 1)
                    if next_row <= row:
                        raise InputError("invalid_coordinates", "Worksheet row coordinates must increase.")
                    row, column = next_row, 0
                elif tag == NS + "c":
                    pos = node.get("r")
                    actual_row, next_col = coordinate_to_tuple(pos) if pos else (row, column + 1)
                    _shape(actual_row, next_col)
                    if actual_row != row or next_col <= column:
                        raise InputError("invalid_coordinates", "Worksheet cell coordinates are inconsistent.")
                    column = next_col
                elif tag == NS + "f":
                    raise InputError("formula", "Remove formula cells from every worksheet before import.")
            elif tag in (NS + "c", NS + "si"):
                if sum(len(t.text or "") for t in node.iter() if t.tag in (NS + "t", NS + "v")) > config.MAX_CELL_CHARS:
                    raise InputError("cell_limit", "Workbook cell exceeds the character limit.")
                if keep_numbers and tag == NS + "c" and node.get("t", "n") == "n":
                    token = node.findtext(NS + "v")
                    if token:
                        numbers[row, column] = token
                node.clear()
            elif tag == NS + "row":
                node.clear()
    return numbers


def read_sheet(data: bytes, selected: str | None) -> tuple[str, tuple[str, ...], list[RawRow]]:
    """Return physical rows of the selected sheet after validating the workbook."""
    try:
        with ZipFile(BytesIO(data)) as archive:
            parts = _parts(archive)
            for path, content_type in parts.items():
                if content_type == STRINGS:
                    _scan_part(archive, path)
            workbook = load_workbook(BytesIO(data), read_only=True, data_only=False, keep_links=False)
            try:
                names = tuple(ws.title for ws in workbook.worksheets)
                if not names or (selected is not None and selected not in names):
                    raise InputError("sheet", "Choose an existing data worksheet.")
                sheet = workbook[selected if selected is not None else names[0]]
                # openpyxl's read-only worksheet exposes the resolved OOXML part here.
                selected_path = sheet._worksheet_path
                paths = {path for path, content_type in parts.items() if content_type == SHEET}
                if any(ws._worksheet_path not in paths for ws in workbook.worksheets):
                    raise InputError("invalid_workbook", "Missing worksheet content type declaration.")
                for path in sorted(paths - {selected_path}):
                    _scan_part(archive, path)
                numbers = _scan_part(archive, selected_path, keep_numbers=True)
                sheet.reset_dimensions()  # Physical cells can extend past an inaccurate dimension hint.
                rows = []
                for position, cells in enumerate(sheet.iter_rows(), 1):
                    values = []
                    for col, cell in enumerate(cells, 1):
                        value = cell.value
                        if cell.data_type == "f":
                            raise InputError("formula", "Remove formula cells before import.")
                        if cell.data_type == "n" and (position, col) in numbers:
                            value = Decimal(numbers[position, col])
                            # XLSX finite numbers fit a binary64 exponent. Reject
                            # malformed magnitudes before a quantity becomes an int.
                            if not value.is_finite() or not isfinite(cell.value) or (value and value.adjusted() < -324):
                                raise InputError("invalid_number", "Workbook contains an unsupported numeric magnitude.")
                        values.append(RawCell(value, cell.data_type if value is not None else "blank"))
                    while values and values[-1].value is None:
                        values.pop()
                    rows.append(RawRow(position, tuple(values)))
                return sheet.title, names, rows
            finally:
                workbook.close()
    except InputError:
        raise
    except Exception as exc:
        # Parser exceptions may include XML fragments, filenames or source values.
        raise InputError("invalid_workbook", "Workbook is malformed or contains unsupported XML or cell data.") from exc
