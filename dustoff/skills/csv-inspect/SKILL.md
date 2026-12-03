---
name: csv-inspect
description: Profile a CSV file — row count, columns, inferred types, and per-column stats — without loading the whole file into context.
entrypoint: scripts/run.py
---

# csv-inspect

Profile a CSV file using only the Python standard library. Use this when an
agent needs to understand tabular data without pasting raw rows into its
context window (which is exactly the token waste DUSTOFF exists to avoid).

## Usage

```
dustoff run csv-inspect -- path/to/data.csv [--sample N]
```

- `--sample N` rows are used for type inference and stats (default 1000).

## Output

One line per column: name, inferred type (integer / number / date / text),
non-empty count, and min/max for numeric columns. Plus a header with total
row count and column count.

## Notes for agents

- Never `cat` a large CSV into context; run this skill first, then read
  only the rows you actually need.
- Dates are detected as ISO-8601 (`YYYY-MM-DD[THH:MM:SS]`).
