# DUSTOFF

**Skills-first, CLI-first tooling for AI agents.** DUSTOFF packages reusable
capabilities as small, machine-readable *skills* that agents discover, load,
and execute on demand — no MCP server, no SDK, no protocol layer.

Zero dependencies. Python 3.10+ standard library only.

## Why

The industry default has been to connect agents to tools through MCP
servers. That carries real costs for many use cases: a persistent server
process, a protocol handshake, and — most expensive of all — every tool
schema loaded into the model's context window up front, whether it is used
or not.

DUSTOFF is built on the shift toward lighter execution methods:

1. **Skills-first.** A capability is a directory with a `SKILL.md` —
   machine-readable metadata plus plain-language instructions. It embeds in
   any agent that can run shell commands. No server, no schema negotiation.
2. **CLI-first.** Agents already know how to run CLIs. Teach them through
   prompts and `--help` output instead of wiring up protocol connections.
3. **Progressive disclosure.** Agents load only what they need, when they
   need it:
   - **Level 1 — metadata** (`dustoff list`): name + one-line description,
     a few dozen bytes per skill. Cheap enough to always load.
   - **Level 2 — instructions** (`dustoff show <skill>`): the full body,
     loaded only when the agent decides the skill is relevant.
   - **Level 3 — execution** (`dustoff run <skill>`): scripts run on
     demand; only the *result* enters the context, never the raw data.
4. **Code execution over data shuttling.** Skills process data in a
   subprocess and return a digest, so raw CSVs/logs/dumps never pass
   through the context window. Run `dustoff stats` to see the savings
   measured against your own skill library (bundled skills save ~90%).

MCP still has its place — enterprise governance, centralized auth, audit
trails, multi-agent orchestration. DUSTOFF is for the long tail of tasks
where that machinery is overhead: a skill is a folder you can read, diff,
and version.

## Install

From this directory:

```bash
pip install -e .        # provides the `dustoff` command
```

Or run without installing:

```bash
python -m dustoff ...   # from the dustoff/ directory
```

## Usage

```bash
dustoff list                     # level 1: what skills exist (cheap)
dustoff search csv               # find a skill by keyword
dustoff show csv-inspect         # level 2: read full instructions
dustoff run csv-inspect -- data.csv          # level 3: execute
dustoff run text-stats -- README.md src/     # multiple files
dustoff run git-digest -- /path/to/repo --max 20
dustoff catalog                  # JSON catalog (machine-readable)
dustoff stats                    # progressive-disclosure savings report
dustoff new my-skill --dir ./skills         # scaffold a new skill
```

### Adding your own skills

A skill is a directory containing `SKILL.md`:

```markdown
---
name: my-skill
description: One line an agent reads to decide whether to use this skill.
entrypoint: scripts/run.py    # optional
---

# my-skill

Full instructions, loaded only via `dustoff show my-skill`.
```

DUSTOFF discovers skills in:

1. Every directory in the `DUSTOFF_SKILLS_PATH` environment variable
   (`:`-separated),
2. every `--skills-dir DIR` argument (repeatable),
3. the bundled `skills/` directory.

Earlier sources win on name conflicts, so your skills override the bundled
defaults. Entry points can be Python (`.py`), shell (`.sh`), or any
executable file.

## Bundled example skills

| Skill | What it does |
| --- | --- |
| `git-digest` | Recent commits, top authors, changed-file hotspots for a repo |
| `csv-inspect` | Row/column profile with inferred types — without loading the data into context |
| `text-stats` | Lines/words/chars and token estimates, for context-budget decisions |

## Using DUSTOFF from an agent

Drop this into a system prompt:

> You have a `dustoff` CLI. Run `dustoff list` to see available skills.
> When one looks relevant, run `dustoff show <name>` for instructions,
> then `dustoff run <name> -- <args>` to execute it. Prefer running a
> skill over pasting raw data into the conversation.

The agent self-serves from there; discovery and usage both happen through
plain text on stdout.

## Development

```bash
python -m unittest discover -s tests -v   # end-to-end CLI tests
```

## Layout

```
dustoff/          the CLI package (discovery, loading, execution)
skills/           bundled example skills (SKILL.md + scripts/)
tests/            end-to-end tests driving the CLI via subprocess
```
