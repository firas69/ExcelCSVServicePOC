"""Conservative product evidence used by every identity decision."""

import re
from dataclasses import dataclass
from decimal import Decimal, localcontext

from .models import CanonicalProduct


@dataclass(frozen=True)
class Evidence:
    attribute: str
    value: str
    unit: str
    source: str
    rule: str


@dataclass(frozen=True)
class ProductAttributes:
    evidence: tuple[Evidence, ...]
    contradictions: tuple[str, ...]
    family: str

    def values(self, key):
        return {e.value for e in self.evidence if e.attribute == key}


SIZE = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(TB|GB|ml|L)\b", re.I)
PACK = re.compile(r"\b(?:pack\s+of|lot\s+de)\s+(\d+)\b|\b(\d+)[ -]*(?:units?|unités?|packs?)\b", re.I)
MODEL = re.compile(r"\b(?:model|modèle)\b\s*[:#-]?\s*([A-Z0-9]+(?:[-.][A-Z0-9]+)*(?:\s+(?:pro|plus|max|ultra))?)\b", re.I)
SSD_MODEL = re.compile(r"\b(\d{3,4}\s*(?:PRO|EVO)(?:\s+PLUS)?)\b", re.I)
MFR_REF = re.compile(r"\b(?:mpn|manufacturer\s+ref(?:erence)?|référence fabricant)(?:\s*[:#]\s*|\s+)([a-z0-9][a-z0-9._/-]*)\b", re.I)
BRANDS = {"hp": r"\b(?:hp|hewlett[ -]packard)\b", "samsung": r"\bsamsung\b", "kingston": r"\bkingston\b"}
FAMILIES = {"ssd": r"\bssd\b|\b\d{3,4}\s*(?:pro|evo)\b",
            "paint": r"\b(?:paint|peinture)\b", "ink": r"\b(?:ink|encre)\b"}


def extract_attributes(row: CanonicalProduct) -> ProductAttributes:
    fields = row.fields
    description = str(fields.get("product_name") or "")
    evidence = []

    def record(key, value, unit, source, rule):
        evidence.append(Evidence(key, str(value), unit, source, rule))

    for field, text in (("capacity", fields.get("capacity")), ("product_name", description)):
        for match in SIZE.finditer(str(text or "")):
            amount = Decimal(match[1].replace(",", "."))
            unit = match[2].lower()
            with localcontext() as context:
                context.prec = len(match[1]) + 4
                if unit in {"tb", "l"}:
                    amount *= 1000
                value = format(amount.normalize(), "f")
            base = "GB" if unit in {"tb", "gb"} else "ml"
            record("capacity", value + " " + base, base, f"{field}[{match.start()}:{match.end()}]", "decimal_units")

    for field in ("pack_quantity", "manufacturer_ref", "manufacturer_ref_namespace", "model", "brand"):
        raw = fields.get(field)
        if raw is None:
            continue
        value = " ".join(str(raw).casefold().split())
        if field == "brand":
            value = next((b for b, pat in BRANDS.items() if re.fullmatch(pat, value, re.I)), value)
        record(field, value, "items" if field == "pack_quantity" else "", field, "mapped")
    for match in PACK.finditer(description):
        record("pack_quantity", int(match[1] or match[2]), "items",
               f"product_name[{match.start()}:{match.end()}]", "contextual_pack")
    patterns = [MODEL, SSD_MODEL]
    mapped_model = fields.get("model")
    if mapped_model:
        prefix = re.match(r"[a-z]+(?=[- ]?\d)", str(mapped_model), re.I)
        if prefix:
            patterns.append(re.compile(r"\b(" + re.escape(prefix[0]) + r"[- ]?\d+[a-z0-9-]*(?:\s+(?:pro|plus|max|ultra))?)\b", re.I))
    family_text = description.casefold()
    for pattern in patterns:
        for match in pattern.finditer(description):
            record("model", " ".join(match[1].casefold().split()), "",
                   f"product_name[{match.start(1)}:{match.end(1)}]", "named_model")
            family_text = family_text.replace(match[0].casefold(), " ")
    for brand, pattern in BRANDS.items():
        match = re.search(pattern, description, re.I)
        if match:
            record("brand", brand, "", f"product_name[{match.start()}:{match.end()}]", "brand_alias")
    for match in MFR_REF.finditer(description):
        record("manufacturer_ref", match[1].casefold(), "",
               f"product_name[{match.start(1)}:{match.end(1)}]", "explicit_manufacturer_ref")
    found = {}
    for item in evidence:
        found.setdefault(item.attribute, set()).add(item.value)
    issues = tuple(f"contradictory_{key}" for key, values in found.items() if len(values) > 1)
    family = next((key for key, pat in FAMILIES.items() if re.search(pat, description, re.I)), "")
    if not family:
        family = str(fields.get("category") or "").strip().casefold()
    if not family:
        family = " ".join(PACK.sub("", SIZE.sub("", family_text)).split())
    return ProductAttributes(tuple(evidence), issues, family)


def pair_conflicts(left: ProductAttributes, right: ProductAttributes) -> tuple[str, ...]:
    keys = ["capacity", "pack_quantity", "brand"]
    if left.family and left.family == right.family:
        keys.append("model")
    namespace = left.values("manufacturer_ref_namespace")
    if namespace and namespace == right.values("manufacturer_ref_namespace"):
        keys.append("manufacturer_ref")
    return tuple(f"conflicting_{key}" for key in keys
                 if left.values(key) and right.values(key) and left.values(key) != right.values(key))
