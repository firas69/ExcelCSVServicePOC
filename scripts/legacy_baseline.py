"""Display the preserved M01 baseline after the historical report API migration."""

import json
from pathlib import Path


def duplicate_trace() -> dict:
    path = Path(__file__).resolve().parents[1] / "docs/evidence/M01/legacy-baseline.json"
    return json.loads(path.read_bytes())


if __name__ == "__main__":
    print(json.dumps({"source": "archived M01 measurement", "baseline": duplicate_trace()}, indent=2))
