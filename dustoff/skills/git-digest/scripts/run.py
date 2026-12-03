#!/usr/bin/env python3
"""Summarize recent git history for a repository."""

import argparse
import subprocess
import sys
from collections import Counter


def git(repo: str, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", repo, *args], capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"error: git failed: {proc.stderr.strip()}", file=sys.stderr)
        raise SystemExit(1)
    return proc.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--max", type=int, default=10, dest="max_commits")
    args = parser.parse_args()

    log = git(args.repo, "log", f"--max-count={args.max_commits}",
              "--format=%h%x09%an%x09%ad%x09%s", "--date=short")
    commits = [line.split("\t") for line in log.splitlines() if line]
    if not commits:
        print("no commits found")
        return 0

    print(f"== Recent commits (last {len(commits)}) ==")
    for sha, author, date, subject in commits:
        print(f"{sha}  {date}  {subject[:60]}  ({author})")

    authors = Counter(c[1] for c in commits)
    print("\n== Top authors ==")
    for author, count in authors.most_common(5):
        print(f"{count:>4}  {author}")

    files = Counter()
    for sha, *_ in commits:
        names = git(args.repo, "diff-tree", "--no-commit-id",
                    "--name-only", "-r", sha)
        files.update(n for n in names.splitlines() if n)
    print("\n== Changed-file hotspots ==")
    for path, count in files.most_common(8):
        print(f"{count:>4}  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
