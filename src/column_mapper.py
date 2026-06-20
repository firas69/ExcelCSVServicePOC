"""Side-specific header suggestions and explicit source-to-canonical mappings."""

import json
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
from types import MappingProxyType
from typing import Mapping

from rapidfuzz.fuzz import ratio

from .cleaner import canonical_value, normalize_header
from .config import OPTIONAL_FIELDS, REQUIRED_FIELDS
from .models import CanonicalProduct, CanonicalTable, MappingError, MappingSuggestion, RawTable

ALIASES = {
    "sku": ("référence", "réf article", "item code", "supplier sku", "code article"),
    "product_name": ("désignation", "description", "nom du produit", "libellé", "item name"),
    "old_cost": ("current cost", "coût actuel", "prix d'achat", "cost", "price", "prix"),
    "selling_price": ("prix de vente", "sale price", "price", "prix"),
    "new_cost": ("quoted cost", "supplier price", "nouveau coût", "prix fournisseur", "cost", "price", "prix"),
    "manufacturer_ref": ("manufacturer reference", "référence fabricant", "mpn"),
    "manufacturer_ref_namespace": ("reference namespace", "espace référence fabricant"),
    "brand": ("marque",), "model": ("modèle",), "category": ("catégorie",),
    "capacity": ("capacité",), "pack_quantity": ("pack size", "quantité par lot"),
    "price_unit": ("quote unit", "unité de prix"), "currency": ("devise",),
    "tax_basis": ("tax basis", "base de taxe"),
    "stock_quantity": ("stock", "quantité en stock"),
    "available_quantity": ("quantité disponible",), "lead_time_days": ("délai en jours",),
    "supplier_status": ("statut fournisseur",),
}
FUZZY_MIN = 80
FUZZY_GAP = 5
MAPPING_SCHEMA_VERSION = 2


def _fields(side: str) -> tuple[str, ...]:
    if side not in REQUIRED_FIELDS:
        raise MappingError("side", "Choose the internal or supplier schema.")
    return REQUIRED_FIELDS[side] + OPTIONAL_FIELDS[side]


def suggest_columns(raw: RawTable, side: str) -> tuple[MappingSuggestion, ...]:
    """Suggest aliases before fuzzy candidates. Every result is advisory."""
    aliases = {field: sorted({normalize_header(alias) for alias in (field, *ALIASES[field])})
               for field in _fields(side)}
    suggestions = []
    for header in raw.headers:
        key = normalize_header(header)
        exact = tuple(field for field, names in aliases.items() if key in names)
        if exact:
            choices, score, method, evidence = exact, 1.0, "alias", key
        else:
            ranked = sorted(
                (ratio(key, name), field, name)
                for field, names in aliases.items() for name in names
            )
            best, _, evidence = ranked[-1]
            choices = tuple(sorted({field for score, field, _ in ranked
                                    if score >= FUZZY_MIN and best - score <= FUZZY_GAP}))
            score, method = best / 100, "fuzzy"
        target = choices[0] if len(choices) == 1 else None
        status = "suggested" if target else ("ambiguous" if choices else "unmapped")
        suggestions.append(MappingSuggestion(header, target, method, score, evidence, choices, status))
    counts = Counter(s.target_field for s in suggestions if s.target_field)
    exact_counts = Counter(s.target_field for s in suggestions if s.target_field and s.method == "alias")
    return tuple(
        replace(s, target_field=None, status="ambiguous")
        if counts[s.target_field] > 1 and not (s.method == "alias" and exact_counts[s.target_field] == 1)
        else s for s in suggestions
    )


def apply_mapping(raw: RawTable, mapping: Mapping[str, str], side: str) -> CanonicalTable:
    """Apply a caller-confirmed mapping of original header to canonical field."""
    fields = _fields(side)
    confirmed = dict(mapping)
    targets = set(confirmed.values())
    if not confirmed.keys() <= set(raw.headers) or not targets <= set(fields):
        raise MappingError("unknown_field", "Use original source headers and fields from the selected schema.")
    if len(confirmed) != len(targets):
        raise MappingError("duplicate_target", "Map each canonical field to at most one source column.")
    missing = set(REQUIRED_FIELDS[side]) - targets
    if missing:
        raise MappingError("missing_mapping", "Confirm a source column for " + ", ".join(sorted(missing)) + ".")
    version = {"schema": MAPPING_SCHEMA_VERSION, "side": side, "profile": asdict(raw.profile), "mapping": confirmed}
    digest = sha256(json.dumps(version, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    columns = [(index, confirmed[header]) for index, header in enumerate(raw.headers) if header in confirmed]
    rows = []
    for row in raw.rows:
        values = dict.fromkeys(fields)
        issues = []
        for index, field in columns:
            try:
                value, issue = canonical_value(field, row.cells[index], raw.profile.decimal,
                                               field in REQUIRED_FIELDS[side])
            except MappingError as exc:
                raise MappingError(exc.code, f"Source row {row.position}. {exc}") from exc
            values[field] = value
            if issue:
                issues.append(issue)
        row_id = f"{side}:{raw.sha256}:{raw.sheet or 'csv'}:{row.position}"
        rows.append(CanonicalProduct(row_id, row, MappingProxyType(values), tuple(issues)))
    return CanonicalTable(side, raw, MappingProxyType(confirmed), digest, tuple(rows))
