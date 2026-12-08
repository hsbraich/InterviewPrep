"""`academy check`: repository health beyond state validation (design D22)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from . import config as config_mod
from . import frontmatter, validate as validate_mod
from .errors import ParseError
from .repo import root as repo_root

IMPORT_RE = re.compile(r"(^\s*@\S+)|(\s@[\w.~-]*[/.][\w./~-]+)")


def claude_md_problems(repo, cfg) -> list[str]:
    p = repo / "CLAUDE.md"
    if not p.exists():
        return ["CLAUDE.md is missing"]
    text = p.read_text(encoding="utf-8")
    budget = cfg["claude_md_budget"]
    out = []
    n = len(text.splitlines())
    if n > budget["max_lines"]:
        out.append(f"CLAUDE.md has {n} lines; the budget is {budget['max_lines']}")
    size = len(text.encode("utf-8"))
    if size > budget["max_bytes"]:
        out.append(f"CLAUDE.md is {size} bytes; the budget is {budget['max_bytes']}")
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = re.sub(r"`[^`]*`", "", line)
        if IMPORT_RE.search(stripped):
            out.append(f"CLAUDE.md line {lineno}: '@' imports are not allowed (they inline whole files into every session)")
    nested = [x for x in repo.rglob("CLAUDE.md") if x != p and ".git" not in x.parts and ".sealed" not in x.parts
              and "tests" not in x.relative_to(repo).parts and "node_modules" not in x.parts]
    for x in nested:
        out.append(f"nested CLAUDE.md found at {x.relative_to(repo).as_posix()} (not allowed, D22)")
    return out


def skill_problems(repo, cfg) -> list[str]:
    limit = cfg["skill_description_max_chars"]
    out = []
    for f in sorted((repo / ".claude" / "skills").glob("*/SKILL.md")):
        try:
            data, _ = frontmatter.load(f)
        except ParseError as e:
            out.append(str(e))
            continue
        name = f.parent.name
        desc = data.get("description")
        if not desc:
            out.append(f"skill {name}: missing description")
        else:
            desc = " ".join(str(desc).split())
            if len(desc) > limit:
                out.append(f"skill {name}: description is {len(desc)} characters; the limit is {limit}")
            if desc.count(". ") >= 1 and not desc.endswith("."):
                out.append(f"skill {name}: description should be one sentence")
    return out


def run_pytest(repo) -> int:
    """pytest over tests/ only; exercise starter tests under exercises/ must never be collected."""
    p = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"], cwd=repo)
    return p.returncode


def check(repo=None, skip_pytest=False, out=print) -> int:
    repo = repo_root(repo)
    cfg = config_mod.load(repo)
    failed = 0
    if not skip_pytest:
        rc = run_pytest(repo)
        out(f"pytest: {'OK' if rc == 0 else 'FAILED'}")
        failed += rc != 0
    res = validate_mod.validate(repo, cfg)
    for w in res.warnings:
        out(f"warning: {w}")
    for e in res.errors:
        out(f"error: {e}")
    out(f"validate: {'OK' if res.ok else 'FAILED'}")
    failed += not res.ok
    for label, probs in (("CLAUDE.md budget", claude_md_problems(repo, cfg)), ("skills", skill_problems(repo, cfg))):
        for pr in probs:
            out(f"error: {pr}")
        out(f"{label}: {'OK' if not probs else 'FAILED'}")
        failed += bool(probs)
    return 1 if failed else 0
