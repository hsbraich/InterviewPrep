"""Bootstrap the academy: python tools/setup.py [--with-db]. Safe to run again.

Needs any Python 3.12 with Pipenv available. Creates no virtual environment by hand: Pipenv owns it.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK_BEGIN, MARK_END = "# >>> academy pre-commit >>>", "# <<< academy pre-commit <<<"
HOOK_BLOCK = f"""{MARK_BEGIN}
root="$(git rev-parse --show-toplevel)"
cd "$root" && python tools/hook.py validate || exit 1
{MARK_END}
"""


def say(msg):
    print(msg, flush=True)


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=kw.pop("cwd", ROOT), **kw)


def check_pipenv(which=shutil.which) -> bool:
    if which("pipenv"):
        return True
    say("Pipenv was not found. Install it with:\n    python -m pip install --user pipenv\nthen run this again.")
    return False


def env_python(root=ROOT) -> Path:
    p = run(["pipenv", "--py"], cwd=root, capture_output=True, text=True)
    if p.returncode != 0 or not p.stdout.strip():
        raise SystemExit("could not find the Pipenv environment (`pipenv --py` failed). Run `pipenv sync` and retry.")
    return Path(p.stdout.strip().splitlines()[-1])


def git_hooks_dir(root=ROOT) -> Path | None:
    p = run(["git", "rev-parse", "--git-common-dir"], cwd=root, capture_output=True, text=True)
    if p.returncode != 0:
        return None
    d = Path(p.stdout.strip())
    return (d if d.is_absolute() else root / d) / "hooks"


def install_hook(root=ROOT) -> str:
    """Install (or refresh) the pre-commit hook in the shared hooks folder. Idempotent."""
    hooks = git_hooks_dir(root)
    if hooks is None:
        return "not a git repository: pre-commit hook skipped (run `git init`, then setup again)"
    hooks.mkdir(parents=True, exist_ok=True)
    path = hooks / "pre-commit"
    text = path.read_text(encoding="utf-8") if path.exists() else "#!/bin/sh\n"
    if MARK_BEGIN in text:
        before, rest = text.split(MARK_BEGIN, 1)
        after = rest.split(MARK_END, 1)[1] if MARK_END in rest else ""
        text = before + HOOK_BLOCK + after.lstrip("\n")
    else:
        text = text.rstrip("\n") + "\n\n" + HOOK_BLOCK
    path.write_text(text, encoding="utf-8", newline="\n")
    try:
        path.chmod(0o755)
    except OSError:
        pass
    return f"pre-commit hook installed at {path}"


def ensure_profile(root=ROOT) -> str:
    target = root / "progress" / "profile.md"
    if target.exists():
        return "progress/profile.md already exists: left unchanged"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "templates" / "profile.md", target)
    return "progress/profile.md created from the template"


def workspaces_dir(root=ROOT) -> Path:
    """Read workspaces_dir with the stdlib only: setup runs before PyYAML is available to this interpreter."""
    import re
    text = (root / "academy.yaml").read_text(encoding="utf-8")
    m = re.search(r"^workspaces_dir:[ \t]*['\"]?([^'\"#\r\n]+?)['\"]?[ \t]*(?:#.*)?$", text, re.M)
    if not m:
        raise SystemExit("academy.yaml has no workspaces_dir")
    return Path(m.group(1).strip()).expanduser().resolve()


def write_local_settings(root=ROOT, ws: Path | None = None) -> str:
    """Merge the absolute workspaces_dir into permissions.additionalDirectories (gitignored file)."""
    ws = ws or workspaces_dir(root)
    ws.mkdir(parents=True, exist_ok=True)
    path = root / ".claude" / "settings.local.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() and path.read_text(encoding="utf-8").strip() else {}
    perms = data.setdefault("permissions", {})
    dirs = perms.setdefault("additionalDirectories", [])
    if str(ws) not in dirs:
        dirs.append(str(ws))
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return f"workspaces folder {ws} registered in .claude/settings.local.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Set up the academy in this folder.")
    ap.add_argument("--with-db", action="store_true", help="also start the optional PostgreSQL service")
    args = ap.parse_args(argv)
    if sys.version_info[:2] != (3, 12):
        say(f"warning: running under Python {sys.version_info.major}.{sys.version_info.minor}; the Pipfile pins 3.12 (Pipenv will look for it)")
    if not check_pipenv():
        return 1
    say("1/6 Installing the pinned environment with Pipenv (pipenv sync)...")
    if run(["pipenv", "sync"]).returncode != 0:
        say("pipenv sync failed; see the output above.")
        return 1
    say("2/6 Recording the environment's Python...")
    py = env_python()
    (ROOT / ".academy-python").write_text(str(py), encoding="utf-8")
    say(f"      {py}")
    say("3/6 " + install_hook())
    say("4/6 " + ensure_profile())
    say("5/6 " + write_local_settings())
    say("6/6 Health check:")
    rc = run([str(py), "-m", "academy.cli", "doctor"]).returncode
    if args.with_db:
        run([str(py), "-m", "academy.cli", "db", "up"])
    say("Setup complete." if rc == 0 else "Setup finished, but the health check reported failures (see above).")
    say("Next: open Claude Code in this folder and run /training-session.")
    return rc


if __name__ == "__main__":
    sys.exit(main())
