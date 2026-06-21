import csv
import json
from collections import Counter
from pathlib import Path

import pytest

from scripts.label_review import review_packet
from src.demo_data import build_split, file_hash

ROOT = Path(__file__).resolve().parents[1] / "data" / "evaluation"


def records(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("split", ["dev", "held_out"])
def test_rebuild_and_provenance(tmp_path, split):
    manifest = build_split(tmp_path, split)
    original = ROOT / split
    for name in (*manifest["sha256"], "manifest.json"):
        assert (tmp_path / split / name).read_bytes() == (original / name).read_bytes()
    with pytest.raises(FileExistsError):
        build_split(tmp_path, split)
    source = {}
    for side in ("internal", "supplier"):
        name = f"{side}.csv"
        digest = file_hash(original / name)
        assert digest == manifest["sha256"][name]
        with (original / name).open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))[1:]
        assert len(rows) == manifest["rows"][side]
        for ordinal, fields in enumerate(rows, 1):
            source[f"{side}:{digest}:csv:{ordinal}"] = fields
    labels = records(original / "ground_truth.jsonl")
    row_labels = records(original / "row_labels.jsonl")
    seen = set()
    positives = []
    for entry in labels:
        a, b = entry["internal_id"], entry["supplier_id"]
        assert a.startswith("internal:") and b.startswith("supplier:")
        assert (a, b) not in seen and entry["reason"]
        seen.add((a, b))
        left, right = source[a], source[b]
        if entry["case"] == "cross_id":
            assert left[0] != right[0] and entry["finance_eligible"]
        if entry["identity_label"] == "equivalent":
            positives.append((a, b))
            assert entry["finance_eligible"] == (left[4:6] == right[3:5])
        else:
            assert not entry["finance_eligible"]
    assert all(len(set(column)) == len(positives) for column in zip(*positives))
    used = {key for pair in seen for key in pair}
    assert used.isdisjoint(row["row_id"] for row in row_labels)
    assert set(source) == used | {row["row_id"] for row in row_labels}
    counts = Counter(entry["case"] for entry in labels)
    assert set(counts) == {"cross_id", "hard_negative", "exact", "ambiguous", "basis_conflict"}
    if split == "held_out":
        assert counts["cross_id"] >= 30 and counts["hard_negative"] >= 30


def test_family_separation_and_review_packet():
    dev, held = (json.loads((ROOT / split / "manifest.json").read_bytes()) for split in ("dev", "held_out"))
    assert set(dev["families"]).isdisjoint(held["families"])
    assert review_packet(ROOT) == (ROOT / "LABEL_REVIEW.md").read_text(encoding="utf-8")


def test_reviewed_manifests_and_payloads_match_seal():
    seal = json.loads((ROOT / "SEAL.json").read_bytes())
    assert set(seal["manifest_sha256"]) == {"dev", "held_out"}
    for split, expected in seal["manifest_sha256"].items():
        directory = ROOT / split
        manifest_path = directory / "manifest.json"
        assert file_hash(manifest_path) == expected, f"Reviewed manifest changed: {split}"
        manifest = json.loads(manifest_path.read_bytes())
        assert manifest["version"] == seal["version"] and manifest["seed"] == seal["seed"]
        for name, digest in manifest["sha256"].items():
            assert file_hash(directory / name) == digest, f"Reviewed file changed: {split}/{name}"
