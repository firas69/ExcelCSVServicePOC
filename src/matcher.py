"""Index source identities without collapsing repeated SKUs."""

from collections import Counter
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .attributes import ProductAttributes, extract_attributes, pair_conflicts
from .cleaner import normalize_sku
from .models import CanonicalProduct, CanonicalTable


@dataclass(frozen=True)
class IndexedProduct:
    row: CanonicalProduct
    sku_key: str
    attributes: ProductAttributes
    issues: tuple[str, ...]


def duplicate_keys(table: CanonicalTable) -> set[str]:
    counts = Counter(normalize_sku(row.fields.get("sku")) for row in table.rows)
    return {key for key, count in counts.items() if key and count > 1}


def index_products(table: CanonicalTable, quarantined: set[str]) -> Mapping[str, IndexedProduct]:
    result = {}
    for row in table.rows:
        key = normalize_sku(row.fields.get("sku"))
        if row.row_id in result:
            raise ValueError("Duplicate source row ID.")
        attributes = extract_attributes(row)
        issues = [f"{issue.field}.{issue.code}" for issue in row.issues if issue.severity == "error"
                  and issue.field not in {"currency", "price_unit", "tax_basis"}]
        if key in quarantined:
            issues.append("duplicate_sku")
        issues.extend(attributes.contradictions)
        result[row.row_id] = IndexedProduct(row, key, attributes, tuple(issues))
    return MappingProxyType(result)


def conflicts(left: IndexedProduct, right: IndexedProduct) -> tuple[str, ...]:
    return pair_conflicts(left.attributes, right.attributes)
