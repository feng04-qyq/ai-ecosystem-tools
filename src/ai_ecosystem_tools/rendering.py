from __future__ import annotations

import csv
import json
import sys
from collections.abc import Iterable
from typing import Any


def print_json(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def print_csv(rows: Iterable[dict[str, Any]]) -> None:
    materialized = list(rows)
    if not materialized:
        return
    writer = csv.DictWriter(sys.stdout, fieldnames=list(materialized[0].keys()))
    writer.writeheader()
    writer.writerows(materialized)


def print_table(headers: list[str], rows: list[list[Any]]) -> None:
    widths = [len(header) for header in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(str(cell)))
    line = "  ".join(header.ljust(widths[idx]) for idx, header in enumerate(headers))
    print(line)
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(str(cell).ljust(widths[idx]) for idx, cell in enumerate(row)))
