"""DUSTOFF command-line interface.

Agents (and humans) drive DUSTOFF entirely through this CLI:

    dustoff list                 # level 1: names + descriptions (cheap)
    dustoff show <skill>         # level 2: full instructions (on demand)
    dustoff run <skill> -- args  # level 3: execute a skill's script
    dustoff search <query>       # find skills by keyword
    dustoff new <name>           # scaffold a new skill
    dustoff stats                # progressive-disclosure savings report
    dustoff catalog              # machine-readable JSON of level-1 metadata

Output is plain text (or JSON with --json / `catalog`) so an LLM agent can
parse it without any SDK or protocol layer.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, skills as sk


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--skills-dir", action="append", default=[], metavar="DIR",
        help="extra skills directory (repeatable; "
             "DUSTOFF_SKILLS_PATH is also honored)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dustoff",
        description="Skills-first, CLI-first agent tooling. "
                    "Discover, load, and run reusable skills on demand.")
    parser.add_argument("--version", action="version",
                        version=f"dustoff {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="level 1: list skill names + descriptions")
    p.add_argument("--json", action="store_true", help="emit JSON")
    _add_common(p)

    p = sub.add_parser("catalog",
                       help="machine-readable JSON catalog of all skills")
    _add_common(p)

    p = sub.add_parser("show", help="level 2: full instructions for a skill")
    p.add_argument("name")
    _add_common(p)

    p = sub.add_parser("run", help="level 3: execute a skill's entrypoint")
    p.add_argument("name")
    p.add_argument("args", nargs=argparse.REMAINDER,
                   help="arguments passed to the skill (use -- to separate)")
    _add_common(p)

    p = sub.add_parser("search", help="search skills by keyword")
    p.add_argument("query")
    _add_common(p)

    p = sub.add_parser("new", help="scaffold a new skill")
    p.add_argument("name")
    p.add_argument("--dir", default=".", metavar="DIR",
                   help="parent directory for the new skill (default: cwd)")

    p = sub.add_parser("stats",
                       help="show progressive-disclosure token savings")
    _add_common(p)

    return parser


def cmd_list(args: argparse.Namespace) -> int:
    found = sk.discover(args.skills_dir)
    if args.json:
        print(json.dumps(
            [{"name": s.name, "description": s.description,
              "path": str(s.path), "entrypoint": s.entrypoint}
             for s in found], indent=2))
        return 0
    if not found:
        print("no skills found")
        return 0
    width = max(len(s.name) for s in found)
    for s in found:
        runnable = "▸" if s.script and s.script.is_file() else " "
        print(f"{runnable} {s.name:<{width}}  {s.description}")
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    found = sk.discover(args.skills_dir)
    print(json.dumps({
        "version": __version__,
        "skills": [{
            "name": s.name,
            "description": s.description,
            "entrypoint": s.entrypoint,
            "runnable": bool(s.script and s.script.is_file()),
            "metadata_bytes": s.metadata_bytes(),
        } for s in found],
    }, indent=2))
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    skill = sk.find(args.name, args.skills_dir)
    if skill is None:
        print(f"error: unknown skill '{args.name}' "
              f"(try `dustoff list`)", file=sys.stderr)
        return 2
    print(skill.body)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    skill = sk.find(args.name, args.skills_dir)
    if skill is None:
        print(f"error: unknown skill '{args.name}' "
              f"(try `dustoff list`)", file=sys.stderr)
        return 2
    run_args = list(args.args)
    if run_args and run_args[0] == "--":
        run_args = run_args[1:]
    return sk.run_skill(skill, run_args)


def cmd_search(args: argparse.Namespace) -> int:
    found = sk.search(args.query, args.skills_dir)
    if not found:
        print(f"no skills match '{args.query}'")
        return 1
    width = max(len(s.name) for s in found)
    for s in found:
        print(f"{s.name:<{width}}  {s.description}")
    return 0


def cmd_new(args: argparse.Namespace) -> int:
    try:
        target = sk.scaffold(args.name, Path(args.dir))
    except (ValueError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"created {target}")
    print(f"next: edit {target / sk.SKILL_FILE}, then "
          f"`dustoff run {args.name} --skills-dir {Path(args.dir).resolve()}`")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    found = sk.discover(args.skills_dir)
    if not found:
        print("no skills found")
        return 0
    meta_total = sum(s.metadata_bytes() for s in found)
    full_total = sum(s.full_bytes() for s in found)
    savings = (1 - meta_total / full_total) * 100 if full_total else 0.0
    print(f"skills discovered:        {len(found)}")
    print(f"level-1 metadata bytes:   {meta_total:>8}  (always loaded)")
    print(f"full skill bodies bytes:  {full_total:>8}  (loaded on demand)")
    print(f"context saved by progressive disclosure: {savings:.1f}%")
    print("(rough proxy: ~4 bytes/token; agents load only what they use)")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handler = {
        "list": cmd_list,
        "catalog": cmd_catalog,
        "show": cmd_show,
        "run": cmd_run,
        "search": cmd_search,
        "new": cmd_new,
        "stats": cmd_stats,
    }[args.command]
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
