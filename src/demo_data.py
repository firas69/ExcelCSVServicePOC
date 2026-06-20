"""Build synthetic, family-separated benchmark inputs and source-coordinate labels."""

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

SEED = 731942
VERSION = "m01-v1"
# Each line is family | catalog description | equivalent supplier description.
# Families belong to exactly one split. Neither source contains the family key.
DEV = """tape|Ruban de masquage|Masking tape
brush|Pinceau plat|Flat paintbrush
chisel|Ciseau à bois|Woodworking chisel
vise|Étau d'établi|Bench vise
pliers|Pince à bec long|Long nose pliers
saw|Scie à dos|Backsaw
clamp|Serre-joint rapide|Quick grip clamp
level|Niveau à bulle|Spirit level"""
HELD = """envelope|Enveloppe matelassée|Padded mailer
stapler|Agrafeuse de bureau|Desk stapler
divider|Intercalaires pour classeur|Binder index dividers
sharpener|Taille-crayon manuel|Manual pencil sharpener
eraser|Gomme blanche|White pencil eraser
badge|Porte-badge souple|Flexible ID card holder
scissors|Ciseaux pour papier|Paper scissors
punch|Perforatrice de bureau|Desktop hole punch
inkpad|Tampon encreur noir|Black stamp pad
staples|Agrafes galvanisées|Galvanized staples
clipboard|Planchette à pince|Writing clipboard
folder|Chemise à rabats|Flap folder
tray|Bac à courrier|Letter tray
notepad|Bloc de papier quadrillé|Squared paper pad
pins|Punaises à tête ronde|Round head thumbtacks
clip|Pince double clip|Foldback binder clip
flag|Onglets repositionnables|Removable index flags
pouch|Pochette à plastifier|Laminating pouch
chalk|Craie blanche|White chalk
marker|Feutre effaçable|Dry erase marker
rubberband|Élastique large|Wide rubber band
glue|Bâton de colle|Glue stick
label|Étiquette autocollante|Self adhesive label
ruler|Règle graduée|Graduated ruler
compass|Compas à mine|Drawing compass
protractor|Rapporteur transparent|Clear protractor
carbon|Papier carbone|Carbon transfer sheet
sleeve|Pochette perforée|Punched sheet protector
stamp|Dateur manuel|Handheld date stamp
bookend|Serre-livres en métal|Metal bookend
blotter|Buvard de bureau|Desk blotting paper
pinboard|Panneau en liège|Cork notice board"""
HEADERS = {
    "internal": ["Référence", "Désignation", "Coût actuel", "Prix de vente", "Devise", "Unité de prix", "Modèle"],
    "supplier": ["Item code", "Description", "Quoted cost", "Currency", "Quote unit", "Model"],
}


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.write_text("".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
                            for record in records), encoding="utf-8", newline="\n")


def build_split(root: Path, split: str) -> dict:
    """Write one split into a new directory and return its deterministic manifest."""
    if split not in ("dev", "held_out"):
        raise ValueError("Unknown split")
    directory = root / split
    directory.mkdir(parents=True, exist_ok=False)
    rng = random.Random(f"{SEED}-{split}")
    rows = {"internal": [], "supplier": []}
    used = set()
    pairs, issues = [], []
    families = set()

    def row(side, family, name, *, sku=None, cost="8.00", currency="USD", unit="each", model=""):
        families.add(family)
        if sku is None:
            sku = str(rng.randrange(100000, 999999))
            while sku in used:
                sku = str(rng.randrange(100000, 999999))
        used.add(sku)
        fields = [sku, name, cost]
        if side == "internal":
            fields.append("15.00")
        fields.extend([currency, unit, model])
        key = (side, len(rows[side]))
        rows[side].append((key, fields))
        return key

    def pair(family, internal, supplier, case, label, priced, reason):
        pairs.append(dict(family=family, internal=internal, supplier=supplier, case=case,
                          identity_label=label, finance_eligible=priced, reason=reason))

    products = DEV if split == "dev" else HELD
    for index, line in enumerate(products.splitlines()):
        family, french, english = line.split("|")
        # Alternate contextual quantity and family-scoped model conflicts.
        if index % 2 == 0:
            qty = (4, 8, 12)[index % 3]
            a = row("internal", family, f"{french}, {qty} units")
            b = row("supplier", family, f"Pack of {qty} {english}", cost="9.50")
            decoy = row("supplier", family, f"Pack of {qty * 2} {english}")
            compatible, conflict = f"Equivalent product, pack of {qty}", f"Pack {qty} vs {qty * 2}"
        else:
            model = ("A7", "C2", "M4")[index % 3]
            a = row("internal", family, french, model=model)
            b = row("supplier", family, english, model=model, cost="9.50")
            decoy = row("supplier", family, english, model=model + "X")
            compatible, conflict = f"Equivalent product and model {model}", f"Model {model} vs {model}X"
        pair(family, a, b, "cross_id", "equivalent", True, compatible)
        pair(family, a, decoy, "hard_negative", "non_equivalent", False, conflict)

    # Additional domain-specific controls include one-sided rows and ambiguous alternatives.
    storage, liquid, accessory = (("sd_card", "paint", "roller") if split == "dev"
                                  else ("portable_ssd", "ink", "pen"))
    store_fr, store_en = ("Carte SD", "SD card") if split == "dev" else ("SSD portable", "Portable SSD")
    fluid_fr, fluid_en = ("Peinture", "Paint") if split == "dev" else ("Encre", "Ink")
    small_fr, small_en = ("Rouleau", "Paint roller") if split == "dev" else ("Stylo", "Pen")
    a = row("internal", storage, f"{store_fr} 1 TB", sku="00123")
    b = row("supplier", storage, f"{store_en} 2 TB", sku="00123")
    c = row("supplier", storage, f"1000 GB {store_en}")
    pair(storage, a, b, "hard_negative", "non_equivalent", False, "Same SKU but 1 TB vs 2 TB")
    pair(storage, a, c, "cross_id", "equivalent", True, "Decimal capacity equivalence")
    a = row("internal", liquid, f"{fluid_fr} 0.5 L", sku="NA")
    b = row("supplier", liquid, f"{fluid_en} 500 ml", sku="NA")
    pair(liquid, a, b, "exact", "equivalent", True, "Common text SKU and equivalent volume")
    a = row("internal", liquid, f"{fluid_fr} 2 L")
    b = row("supplier", liquid, f"2 L {fluid_en}", currency="EUR")
    pair(liquid, a, b, "basis_conflict", "equivalent", False, "Equivalent volume, EUR quote vs USD declaration")
    a = row("internal", accessory, small_fr)
    for colour in ("red", "blue"):
        b = row("supplier", accessory, f"{colour} {small_en}")
        pair(accessory, a, b, "ambiguous", "unresolvable", False, "Catalog omits variant colour")
    for side in rows:
        for variant in ("basic", "mini"):
            key = row(side, accessory, f"{small_en} {variant}", sku="DUP")
            issues.append(dict(key=key, family=accessory, row_label="invalid", reason="duplicate_sku"))
    bad = row("internal", accessory, small_fr + " XL", cost="TBD")
    issues.append(dict(key=bad, family=accessory, row_label="invalid", reason="unparseable_cost"))
    new_family, new_name = ("trowel", "Garden trowel") if split == "dev" else ("paperweight", "Glass paperweight")
    new = row("supplier", new_family, new_name)
    issues.append(dict(key=new, family=new_family, row_label="supplier_only", reason="no_catalog_equivalent"))
    variation = "cordless_drill" if split == "dev" else "dictation_recorder"
    abbr, expanded = (("Perceuse électr. sans fil", "Cordless electric drill") if split == "dev"
                      else ("Enreg. vocla numérique", "Digital voice recorder"))
    a = row("internal", variation, abbr)
    b = row("supplier", variation, expanded)
    pair(variation, a, b, "cross_id", "equivalent", True, "Translation with abbreviation or typo, single variant")

    coordinates = {}
    hashes = {}
    for side, entries in rows.items():
        rng.shuffle(entries)
        path = directory / f"{side}.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(HEADERS[side])
            writer.writerows(fields for _, fields in entries)
        hashes[path.name] = file_hash(path)
        for ordinal, (key, _) in enumerate(entries, 1):
            coordinates[key] = f"{side}:{hashes[path.name]}:csv:{ordinal}"
    for record in pairs:
        for side in rows:
            record[side + "_id"] = coordinates[record.pop(side)]
    for record in issues:
        record["row_id"] = coordinates[record.pop("key")]
    for filename, records in (("ground_truth.jsonl", pairs), ("row_labels.jsonl", issues)):
        write_jsonl(directory / filename, records)
        hashes[filename] = file_hash(directory / filename)
    manifest = dict(version=VERSION, split=split, seed=SEED, families=sorted(families), sha256=hashes,
                    rows={side: len(entries) for side, entries in rows.items()},
                    declaration=dict(currency="USD", tax_basis="exclusive", price_unit="each",
                                     sku_namespace="shared", import_profile="dot_decimal"))
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination with no existing dev or held_out split")
    root = parser.parse_args().output
    if any((root / split).exists() for split in ("dev", "held_out")):
        parser.error("Choose a new destination to preserve the existing benchmark")
    for split in ("dev", "held_out"):
        print(build_split(root, split)["sha256"])
