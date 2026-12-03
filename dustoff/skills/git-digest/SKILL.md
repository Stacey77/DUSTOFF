---
name: git-digest
description: Summarize recent git history — commits, authors, and changed-file hotspots — for any repository.
entrypoint: scripts/run.py
---

# git-digest

Produce a compact digest of recent git activity. Use this when an agent
needs to orient itself in an unfamiliar repository before editing.

## Usage

```
dustoff run git-digest -- [repo-path] [--max N]
```

- `repo-path` defaults to the current directory.
- `--max N` limits the number of commits shown (default 10).

## Output

Plain text, three sections: recent commits, top authors, and the most
frequently changed files across those commits. Keep output under ~40 lines
so it is cheap to include in an agent's context.

## Notes for agents

- Run this before opening files in a new repo; it identifies hotspots.
- If `git` is unavailable or the path is not a repo, the script exits
  non-zero with a message on stderr — report that instead of guessing.
