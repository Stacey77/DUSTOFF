"""Skill discovery and progressive loading.

A skill is a directory containing a SKILL.md file with YAML-ish frontmatter:

    ---
    name: my-skill
    description: One line an agent reads to decide whether to use this.
    entrypoint: scripts/run.py   # optional, executed by `dustoff run`
    ---

    # Full instructions (loaded only on demand)

Progressive disclosure levels:
  1. metadata   - name + description only (cheap, always loadable)
  2. body       - the full SKILL.md instructions (loaded via `show`)
  3. resources  - scripts/files executed on demand (via `run`)

Frontmatter parsing is intentionally dependency-free: simple `key: value`
pairs only. That keeps DUSTOFF runnable on a bare Python install.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

SKILL_FILE = "SKILL.md"
ENV_PATHS = "DUSTOFF_SKILLS_PATH"

_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.DOTALL)


@dataclass
class Skill:
    name: str
    description: str
    path: Path
    entrypoint: str | None = None
    meta: dict = field(default_factory=dict)
    _body: str | None = field(default=None, repr=False)

    @property
    def body(self) -> str:
        """Level-2 load: read the full instructions only when asked."""
        if self._body is None:
            text = (self.path / SKILL_FILE).read_text(encoding="utf-8")
            m = _FRONTMATTER_RE.match(text)
            self._body = m.group(2).strip() if m else text.strip()
        return self._body

    @property
    def script(self) -> Path | None:
        if not self.entrypoint:
            return None
        return self.path / self.entrypoint

    def metadata_bytes(self) -> int:
        return len(self.name) + len(self.description)

    def full_bytes(self) -> int:
        return (self.path / SKILL_FILE).stat().st_size


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text.strip()
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, m.group(2).strip()


def default_skills_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "skills"


def skill_dirs(extra: list[str] | None = None) -> list[Path]:
    dirs: list[Path] = []
    env = os.environ.get(ENV_PATHS, "")
    for raw in env.split(os.pathsep):
        if raw.strip():
            dirs.append(Path(raw).expanduser())
    if extra:
        dirs.extend(Path(p).expanduser() for p in extra)
    dirs.append(default_skills_dir())
    # De-duplicate while preserving order.
    seen: set[Path] = set()
    out: list[Path] = []
    for d in dirs:
        r = d.resolve()
        if r not in seen:
            seen.add(r)
            out.append(d)
    return out


def discover(extra: list[str] | None = None) -> list[Skill]:
    """Level-1 load: parse only frontmatter metadata for every skill."""
    skills: dict[str, Skill] = {}
    for base in skill_dirs(extra):
        if not base.is_dir():
            continue
        for skill_md in sorted(base.glob(f"*/{SKILL_FILE}")):
            meta, _ = _parse_frontmatter(
                skill_md.read_text(encoding="utf-8")
            )
            name = meta.get("name", skill_md.parent.name)
            if name in skills:  # earlier dirs win
                continue
            skills[name] = Skill(
                name=name,
                description=meta.get("description", "(no description)"),
                path=skill_md.parent,
                entrypoint=meta.get("entrypoint") or None,
                meta={k: v for k, v in meta.items()
                      if k not in ("name", "description", "entrypoint")},
            )
    return list(skills.values())


def find(name: str, extra: list[str] | None = None) -> Skill | None:
    for skill in discover(extra):
        if skill.name == name:
            return skill
    return None


def search(query: str, extra: list[str] | None = None) -> list[Skill]:
    q = query.lower()
    return [
        s for s in discover(extra)
        if q in s.name.lower() or q in s.description.lower()
    ]


def run_skill(skill: Skill, args: list[str]) -> int:
    """Level-3 load: execute the skill's entrypoint script on demand."""
    script = skill.script
    if script is None:
        print(f"error: skill '{skill.name}' declares no entrypoint",
              file=sys.stderr)
        return 2
    if not script.is_file():
        print(f"error: entrypoint not found: {script}", file=sys.stderr)
        return 2
    if script.suffix == ".py":
        cmd = [sys.executable, str(script), *args]
    elif script.suffix in (".sh", ".bash"):
        cmd = ["bash", str(script), *args]
    else:
        cmd = [str(script), *args]
    # Run in the caller's cwd so relative path arguments behave as expected;
    # scripts can locate their own resources via DUSTOFF_SKILL_DIR.
    env = {**os.environ, "DUSTOFF_SKILL_DIR": str(skill.path)}
    proc = subprocess.run(cmd, env=env)
    return proc.returncode


def scaffold(name: str, base: Path) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError(
            "skill names must be lowercase letters, digits, and hyphens")
    target = base / name
    if target.exists():
        raise FileExistsError(f"already exists: {target}")
    (target / "scripts").mkdir(parents=True)
    (target / SKILL_FILE).write_text(
        f"""---
name: {name}
description: TODO - one line an agent reads to decide whether to use this skill.
entrypoint: scripts/run.py
---

# {name}

Write the full instructions here. This body is loaded only when an agent
runs `dustoff show {name}` - keep level-1 metadata short and put detail here.

## Usage

```
dustoff run {name} -- [args]
```
""",
        encoding="utf-8",
    )
    (target / "scripts" / "run.py").write_text(
        """#!/usr/bin/env python3
\"\"\"Entrypoint for the {name} skill. Replace with real logic.\"\"\"

import sys


def main() -> int:
    print("{name}: hello from a DUSTOFF skill", sys.argv[1:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
""".replace("{name}", name),
        encoding="utf-8",
    )
    return target
