"""Reproduce M03 evidence from the tracked synthetic CSV inputs, in memory."""

import json
import argparse
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from src.config import SAMPLE_INPUT_DIR
from src.sample_data_generator import sample_snapshot
from src.report_generator import generate_price_comparison_report


def trace(workbook_path: Path | None = None):
    snapshot = sample_snapshot(SAMPLE_INPUT_DIR / "current_catalog.csv", SAMPLE_INPUT_DIR / "supplier_price_update.csv")
    output = workbook_path if workbook_path is not None else BytesIO()
    data = generate_price_comparison_report(snapshot, output)
    book = load_workbook(output, data_only=False)
    try:
        approved = list(book["Approved Matches"].values)
        opened = list(book["Open Items"].values)
        duplicate = [{"side": r[0], "position": r[2], "disposition": r[5], "issue": r[6]}
                     for r in opened[1:] if r[3] == "SKU-1020"]
        duplicate_priced = sum(r[2] == "SKU-1020" or r[3] == "SKU-1020" for r in approved[1:])
        if duplicate_priced or len(duplicate) != 4 or not all(r["disposition"] == "invalid" for r in duplicate):
            raise ValueError("Duplicate quarantine regression")
        return {
            "run_id": snapshot.run_id, "digest": snapshot.digest, "revision": snapshot.revision,
            "facts": {f.fact_id: f.value for f in data.facts},
            "sheets": {s.title: s.max_row - 1 for s in book},
            "duplicate_priced": duplicate_priced, "duplicate_rows": duplicate,
            "first_pair": approved[1][:5], "first_pair_cells": {
                c.coordinate: {"value": c.value, "type": c.data_type, "format": c.number_format}
                for c in book["Approved Matches"][2][9:18]},
        }
    finally:
        book.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, help="Keep the verified workbook at this path")
    print(json.dumps(trace(parser.parse_args().workbook), indent=2))
