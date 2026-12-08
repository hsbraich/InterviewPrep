"""Stdlib-only guard that Claude Code hooks and the git pre-commit hook call (design D21).

Usage: python tools/hook.py <brief|tick|validate>

It finds its own worktree root, reads .academy-python (written by setup) and runs
`<env python> -m academy.cli <command>`. It never runs `pipenv run`, which would silently create an empty
virtualenv before setup. If setup has not run, it prints one line, creates nothing, and exits 0 for
brief/tick and 1 for validate.
"""
import os
import subprocess
import sys
from pathlib import Path

COMMANDS = {"brief", "tick", "validate"}


def main(argv):
    if len(argv) != 2 or argv[1] not in COMMANDS:
        print("usage: python tools/hook.py <brief|tick|validate>")
        return 2
    cmd = argv[1]
    root = Path(__file__).resolve().parents[1]
    marker = root / ".academy-python"
    py = None
    if marker.is_file():
        candidate = Path(marker.read_text(encoding="utf-8").strip())
        if candidate.is_file():
            py = candidate
    if py is None:
        print("Academy is not set up in this folder: run `python tools/setup.py` (needs Python 3.12 and Pipenv).")
        return 1 if cmd == "validate" else 0
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.call([str(py), "-m", "academy.cli", cmd], cwd=str(root), env=env)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
