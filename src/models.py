"""Immutable source and mapping records shared by the import stages."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Mapping

from .config import ImportProfile


class InputError(ValueError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


class MappingError(InputError):
    """A confirmed mapping or the type of a mapped identifier is unusable."""


@dataclass(frozen=True, slots=True)
class RawCell:
    value: object
    kind: str


@dataclass(frozen=True)
class RawRow:
    position: int
    cells: tuple[RawCell, ...]


@dataclass(frozen=True)
class RawTable:
    filename: str
    sha256: str
    sheet: str | None
    sheet_names: tuple[str, ...]
    profile: ImportProfile
    headers: tuple[str, ...]
    rows: tuple[RawRow, ...]


@dataclass(frozen=True)
class MappingSuggestion:
    source_header: str
    target_field: str | None
    method: str
    score: float
    evidence: str
    alternatives: tuple[str, ...]
    status: str


@dataclass(frozen=True)
class RowIssue:
    field: str
    code: str
    severity: str = "error"


@dataclass(frozen=True)
class CanonicalProduct:
    row_id: str
    source: RawRow
    fields: Mapping[str, str | Decimal | int | None]
    issues: tuple[RowIssue, ...]


@dataclass(frozen=True)
class CanonicalTable:
    side: str
    raw: RawTable
    mapping: Mapping[str, str]
    mapping_version: str
    rows: tuple[CanonicalProduct, ...]
