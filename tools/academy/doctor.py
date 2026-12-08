"""`academy doctor`: environment and repository health."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from . import config as config_mod
from . import consts, store
from .errors import ParseError
from .repo import root as repo_root

REQUIRED_DIRS = ["curriculum", "progress", "sessions", "assessments", "exercises", "knowledge", "resources",
                 "templates", "protocols", "tools/academy", "tests", ".claude"]
REQUIRED_FILES = ["academy.yaml", "Pipfile", "Pipfile.lock", "pyproject.toml", "CLAUDE.md"]


def _run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return p.returncode, (p.stdout or p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def run(repo=None, which=shutil.which, runner=_run):
    """Return a list of (level, name, message). Levels: ok, warn, fail, optional."""
    repo = repo_root(repo)
    out = []

    def add(level, name, msg):
        out.append((level, name, msg))

    v = sys.version_info
    add("ok" if v[:2] == (3, 12) else "warn", "python", f"{v.major}.{v.minor}.{v.micro}" + ("" if v[:2] == (3, 12) else " (the Pipfile pins 3.12)"))
    add("ok" if which("pipenv") else "fail", "pipenv", "found" if which("pipenv") else "not found: install it with `pip install pipenv`")
    ap = repo / ".academy-python"
    if not ap.exists():
        add("fail", "environment", "no .academy-python: run `python tools/setup.py`")
    else:
        py = Path(ap.read_text(encoding="utf-8").strip())
        add("ok" if py.exists() else "fail", "environment", f"{py}" if py.exists() else f"{py} is missing: re-run `python tools/setup.py`")
    rc, msg = runner(["git", "--version"])
    add("ok" if rc == 0 else "fail", "git", msg if rc == 0 else "git not found")
    if rc == 0:
        rc2, branch = runner(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"])
        add("ok" if rc2 == 0 else "warn", "repository", f"branch {branch}" if rc2 == 0 else "not a git repository yet (saves need one)")
    if which("docker"):
        rc3, msg3 = runner(["docker", "info", "--format", "{{.ServerVersion}}"])
        add("optional", "docker", f"engine {msg3}" if rc3 == 0 and msg3 else "installed but not running (PostgreSQL exercises unavailable)")
    else:
        add("optional", "docker", "not installed (only PostgreSQL exercises need it)")
    for d in REQUIRED_DIRS:
        if not (repo / d).is_dir():
            add("fail", "layout", f"missing folder {d}/")
    for f in REQUIRED_FILES:
        if not (repo / f).is_file():
            add("fail", "layout", f"missing file {f}")
    if not any(x[1] == "layout" for x in out):
        add("ok", "layout", "repository layout complete")
    try:
        cfg = config_mod.load(repo)
    except ParseError as e:
        add("fail", "config", str(e))
        return out
    ws = Path(str(cfg["workspaces_dir"])).expanduser()
    try:
        ws = ws.resolve()
    except OSError:
        pass
    shadows = [p / "CLAUDE.md" for p in [ws, *ws.parents] if (p / "CLAUDE.md").exists()]
    if shadows:
        add("warn", "workspaces", "a CLAUDE.md in the parents of workspaces_dir would load into coding-agent sessions: "
            + ", ".join(str(s) for s in shadows))
    else:
        add("ok", "workspaces", f"{ws} has no CLAUDE.md in its parent folders")
    missing = [d.path.parent.name for d in store.load_exercises(repo).values()
               if not (repo / ".sealed" / str(d.data.get("id", d.path.parent.name))).exists()]
    if missing:
        add("warn", "sealed", f"{len(missing)} exercise(s) are unusable (missing .sealed/ folder): " + ", ".join(missing[:5]))
    return out


def format_report(items) -> tuple[list[str], int]:
    tags = {"ok": "OK      ", "warn": "WARN    ", "fail": "FAIL    ", "optional": "OPTIONAL"}
    lines = [f"[{tags[l]}] {n}: {m}" for l, n, m in items]
    return lines, (1 if any(l == "fail" for l, _, _ in items) else 0)
