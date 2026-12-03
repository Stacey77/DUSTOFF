#!/usr/bin/env python3
"""Profile a CSV file: rows, columns, inferred types, per-column stats."""

import argparse
import csv
import re
import sys
from collections import Counter

_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?)?$")


def infer(values: list[str]) -> str:
    nonempty = [v for v in values if v.strip()]
    if not nonempty:
        return "empty"
    if all(re.fullmatch(r"-?\d+", v.strip()) for v in nonempty):
        return "integer"
    try:
        for v in nonempty:
            float(v)
        return "number"
    except ValueError:
        pass
    if all(_DATE_RE.match(v.strip()) for v in nonempty):
        return "date"
    return "text"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path")
    parser.add_argument("--sample", type=int, default=1000)
    args = parser.parse_args()

    try:
        fh = open(args.csv_path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    with fh:
        reader = csv.reader(fh)
        try:
            header = next(reader)
        except StopIteration:
            print("error: empty file", file=sys.stderr)
            return 1
        columns: list[list[str]] = [[] for _ in header]
        rows = 0
        for row in reader:
            rows += 1
            if rows <= args.sample:
                for i, value in enumerate(row):
                    if i < len(columns):
                        columns[i].append(value)

    print(f"file: {args.csv_path}")
    print(f"rows: {rows}  columns: {len(header)}"
          f"  (profiled from first {min(rows, args.sample)} rows)")
    print()
    for name, values in zip(header, columns):
        kind = infer(values)
        nonempty = sum(1 for v in values if v.strip())
        extra = ""
        if kind in ("integer", "number") and nonempty:
            nums = [float(v) for v in values if v.strip()]
            extra = f"  min={min(nums):g} max={max(nums):g}"
        elif kind == "text" and values:
            common = Counter(v for v in values if v.strip()).most_common(1)
            if common:
                extra = f"  top={common[0][0]!r} x{common[0][1]}"
        print(f"{name:<24} {kind:<8} non-empty={nonempty}{extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
