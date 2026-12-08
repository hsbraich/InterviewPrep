"""Auto-commit of saved state (design D19). Local commits only; nothing is ever pushed."""
from __future__ import annotations

import subprocess
from pathlib import Path

from . import records, store, validate as validate_mod, views, state as state_mod, timeutil
from .errors import AcademyError
from .repo import STATE_PATHS, VIEW_FILES, root as repo_root


def git(repo, *args, check=False):
    p = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8")
    if check and p.returncode != 0:
        raise AcademyError(f"git {' '.join(args)} failed: {(p.stderr or p.stdout).strip()}")
    return p


def current_branch(repo) -> str:
    p = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if p.returncode != 0:
        p = git(repo, "symbolic-ref", "--short", "HEAD")   # a repository with no commits yet
    return p.stdout.strip()


def in_state(path: str) -> bool:
    return any(path == s or path.startswith(s + "/") for s in STATE_PATHS)


def live_state_paths(repo) -> list[str]:
    """State folders that git knows about or could add (empty folders make pathspecs fail)."""
    out = []
    for s in STATE_PATHS:
        if (repo / s).exists() and git(repo, "ls-files", "--cached", "--others", "--exclude-standard", "--", s).stdout.strip():
            out.append(s)
    return out


def staged_paths(repo) -> list[str]:
    return [p for p in git(repo, "diff", "--cached", "--name-only", "-z").stdout.split("\0") if p]


def changed_state_paths(repo) -> list[str]:
    out = git(repo, "status", "--porcelain=v1", "-z", "-uall", "--", *STATE_PATHS).stdout
    paths, parts = [], [p for p in out.split("\0") if p]
    i = 0
    while i < len(parts):
        entry = parts[i]
        status, path = entry[:2], entry[3:]
        if status[0] in "RC":
            i += 1
        paths.append(path)
        i += 1
    return paths


def default_record(repo) -> str | None:
    """The record a save is about: the changed record (preferring the checkpoint's), else the open one."""
    from . import frontmatter
    changed_ids = []
    for rel in changed_state_paths(repo):
        if rel.startswith(("sessions/", "assessments/")) and rel.endswith(".md"):
            try:
                data, _ = frontmatter.load(repo / rel)
            except Exception:
                continue
            if data.get("id"):
                changed_ids.append(str(data["id"]))
    cp = store.load_checkpoint(repo)
    cp_id = str(cp.data["session"]) if cp and cp.data.get("session") else None
    if cp_id and (cp_id in changed_ids or not changed_ids):
        return cp_id
    if changed_ids:
        return sorted(changed_ids)[-1]
    open_docs = [d for d in store.load_records(repo) if d.data.get("status") == "in-progress"]
    if open_docs:
        return str(sorted(open_docs, key=lambda d: str(d.data.get("started")))[-1].data.get("id"))
    return None


def save(repo, message, kind="checkpoint", record=None, now=None, today=None, out=print) -> int:
    """Stamp, validate, rebuild, commit. Returns a process exit code. Never pushes."""
    repo = repo_root(repo)
    from . import config as config_mod
    cfg = config_mod.load(repo)
    if git(repo, "rev-parse", "--git-dir").returncode != 0:
        out("save: refused: this folder is not a git repository")
        return 1
    branch = current_branch(repo)
    if branch != cfg["state_branch"]:
        out(f"save: refused: saves run only on the state branch '{cfg['state_branch']}', but this is '{branch}'. "
            f"Switch to '{cfg['state_branch']}' to save training progress.")
        return 1
    outside = [p for p in staged_paths(repo) if not in_state(p)]
    if outside:
        out("save: refused: files outside academy state are staged: " + ", ".join(outside)
            + ". Unstage them (git restore --staged <path>) and retry.")
        return 1
    stamped = records.stamp_all(repo, now)
    res = validate_mod.validate(repo, cfg)
    for w in res.warnings:
        out(f"warning: {w}")
    if not res.ok:
        for e in res.errors:
            out(f"error: {e}")
        out(f"save: FAILED validation ({len(res.errors)} error(s)); nothing was committed. Fix the records and retry.")
        return 1
    st = state_mod.build(repo, timeutil.today(today), cfg)
    views.rebuild(st)
    views_set = {f"progress/{n}" for n in VIEW_FILES}
    changed = changed_state_paths(repo)
    if not [p for p in changed if p not in views_set]:
        out("save: nothing to commit (no record, checkpoint, profile or clock changes); generated views were refreshed "
            "and will be included in the next save.")
        return 0
    rid = record or default_record(repo) or "state"
    msg = message if message.startswith("progress(") else f"progress({rid}): {kind} — {message}"
    paths = live_state_paths(repo)
    git(repo, "add", "--", *paths, check=True)
    p = git(repo, "commit", "-m", msg, "--", *paths)
    if p.returncode != 0:
        out(f"save: FAILED: git commit failed: {(p.stderr or p.stdout).strip()}")
        return 1
    sha = git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
    out(f"save: committed {sha}: {msg}")
    return 0
