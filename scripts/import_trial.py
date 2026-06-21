"""Exercise the P0 import shape on disposable CSV and XLSX inputs."""

import csv
import json
from io import BytesIO, StringIO
from time import perf_counter

from openpyxl import Workbook

from src import config
from src.column_mapper import apply_mapping
from src.loader import load_raw


def run_trial() -> list[dict]:
    """Return successful parse/map measurements at the configured row and column limits."""
    headers = ["Item", "Cost", *(f"Extra {i}" for i in range(2, config.MAX_COLUMNS))]
    csv_text = StringIO(newline="")
    writer = csv.writer(csv_text)
    book = Workbook(write_only=True)
    sheet = book.create_sheet("Quotes")
    writer.writerow(headers)
    sheet.append(headers)
    for number in range(config.MAX_DATA_ROWS):
        row = [f"Item {number}", "1.25", *(["x"] * (config.MAX_COLUMNS - 2))]
        writer.writerow(row)
        sheet.append(row)
    xlsx = BytesIO()
    book.save(xlsx)
    results = []
    for extension, data in (("csv", csv_text.getvalue().encode()), ("xlsx", xlsx.getvalue())):
        start = perf_counter()
        raw = load_raw(BytesIO(data), f"trial.{extension}")
        table = apply_mapping(raw, {"Item": "product_name", "Cost": "new_cost"}, "supplier")
        elapsed = perf_counter() - start
        if (len(raw.headers) != config.MAX_COLUMNS or len(table.rows) != config.MAX_DATA_ROWS
                or any(record.issues for record in table.rows)):
            raise ValueError("Shape trial returned incomplete or invalid records.")
        results.append({"format": extension, "input_bytes": len(data), "rows": len(table.rows),
                        "columns": len(raw.headers), "last_position": table.rows[-1].source.position,
                        "load_and_map_seconds": round(elapsed, 3)})
    return results


if __name__ == "__main__":
    print(json.dumps(run_trial(), indent=2))
