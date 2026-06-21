"""Verify the workbook downloaded during the M05 browser smoke check."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from openpyxl import load_workbook


def verify(path):
    book = load_workbook(path, data_only=False)
    try:
        assert book.sheetnames == ["Summary", "Approved Matches", "Open Items", "Audit Trail"]
        assert all(cell.data_type != "f" and cell.hyperlink is None
                   for sheet in book for row in sheet for cell in row)
        approved = list(book["Approved Matches"].values)
        opened = list(book["Open Items"].values)
        assert len(approved) - 1 == 33
        headers = approved[0]
        for name in ("Old cost", "New cost", "Selling price", "Cost difference", "New margin %"):
            column = headers.index(name) + 1
            assert all(book["Approved Matches"].cell(row, column).data_type == "n"
                       for row in range(2, book["Approved Matches"].max_row + 1))
        assert all(row[2] != "SKU-1020" for row in approved[1:])
        invalid_duplicates = sum(row[3] == "SKU-1020" and row[5] == "invalid" for row in opened[1:])
        assert invalid_duplicates == 4
        return {"download_sha256": sha256(path.read_bytes()).hexdigest(),
                "sheets": book.sheetnames, "approved_pairs": 33,
                "invalid_duplicate_rows": invalid_duplicates,
                "numeric_finance_cells_verified": True,
                "formula_cells": 0, "hyperlink_cells": 0,
                "source": "M05 native Edge browser download"}
    finally:
        book.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.workbook), indent=2))
