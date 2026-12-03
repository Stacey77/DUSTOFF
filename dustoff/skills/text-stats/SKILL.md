---
name: text-stats
description: Count lines, words, characters, and estimate token cost of text files — useful for context-budget decisions.
entrypoint: scripts/run.py
---

# text-stats

Report size statistics for one or more text files, including a rough token
estimate (~4 characters per token). Use this when deciding whether a file
is cheap enough to load into an agent's context, or whether the agent
should read a slice instead.

## Usage

```
dustoff run text-stats -- file1 [file2 ...]
```

## Output

One line per file: lines, words, characters, estimated tokens. A TOTAL row
is appended when multiple files are given. Exits 1 if any file is missing.

## Notes for agents

- Rule of thumb: files over ~4,000 estimated tokens should be read in
  slices rather than loaded whole.
