"""Render synthetic labels beside the original source evidence for independent review."""

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "evaluation"


def review_packet(root: Path) -> str:
    lines = ["# M01 label review", "",
             "Check each identity and pricing decision against the two source records. Both runs declare USD, tax-exclusive quotes per each and a shared SKU namespace. Report corrections by split and record ordinals, or confirm both manifest hashes with a review date. A matching hash identifies the exact bytes inspected.", ""]
    for split in ("dev", "held_out"):
        folder = root / split
        manifest = folder / "manifest.json"
        info = json.loads(manifest.read_bytes())
        lines += [f"## {split}", "", f"Manifest SHA-256 `{hashlib.sha256(manifest.read_bytes()).hexdigest()}`", ""]
        sources = {}
        for filename, digest in info["sha256"].items():
            if hashlib.sha256((folder / filename).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Changed benchmark file: {split}/{filename}")
        for side in ("internal", "supplier"):
            filename = f"{side}.csv"
            with (folder / filename).open(encoding="utf-8", newline="") as stream:
                for ordinal, fields in enumerate(list(csv.reader(stream))[1:], 1):
                    key = f"{side}:{info['sha256'][filename]}:csv:{ordinal}"
                    sources[key] = f"#{ordinal} " + " · ".join(field for field in fields if field)
        lines += ["Prices follow the product name. Catalog rows show cost then selling price. Supplier rows show quoted cost. The final fields give currency, quote unit and optional model.", "",
                  "| Catalog record | Supplier record | Identity | Price eligible | Evidence |",
                  "|---|---|---|---|---|"]
        for line in (folder / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines():
            pair = json.loads(line)
            lines.append(f"| {sources[pair['internal_id']]} | {sources[pair['supplier_id']]} | "
                         f"{pair['identity_label']} | {pair['finance_eligible']} | {pair['reason']} |")
        lines += ["", "| Side | Source record | Row label | Reason |", "|---|---|---|---|"]
        for line in (folder / "row_labels.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            key = row["row_id"]
            lines.append(f"| {key.split(':')[0]} | {sources[key]} | {row['row_label']} | {row['reason']} |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "LABEL_REVIEW.md").write_text(review_packet(ROOT), encoding="utf-8", newline="\n")
