#!/usr/bin/env python3
"""Count lines, words, characters, and estimate tokens for text files."""

import argparse
import sys

CHARS_PER_TOKEN = 4


def stats(path: str) -> tuple[int, int, int]:
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
    return lines, len(text.split()), len(text)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    totals = [0, 0, 0]
    rc = 0
    print(f"{'file':<40} {'lines':>8} {'words':>8} {'chars':>10} {'~tokens':>8}")
    for path in args.files:
        try:
            lines, words, chars = stats(path)
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            rc = 1
            continue
        print(f"{path:<40} {lines:>8} {words:>8} {chars:>10} "
              f"{chars // CHARS_PER_TOKEN:>8}")
        totals[0] += lines
        totals[1] += words
        totals[2] += chars
    if len(args.files) > 1:
        print(f"{'TOTAL':<40} {totals[0]:>8} {totals[1]:>8} "
              f"{totals[2]:>10} {totals[2] // CHARS_PER_TOKEN:>8}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
