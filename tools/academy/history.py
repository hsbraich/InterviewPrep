"""History immutability against git HEAD (design D3, D12, D19)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from . import consts, frontmatter, store
from .errors import ParseError


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8")


def has_head(repo) -> bool:
    return git(repo, "rev-parse", "--verify", "-q", "HEAD").returncode == 0


def committed_text(repo, relpath):
    p = git(repo, "show", f"HEAD:{relpath}")
    return p.stdout if p.returncode == 0 else None


def ts(v):
    from .validate import ts as _ts
    return _ts(v)


def check(repo, res):
    """Compare every committed record with the working tree. Adds errors to `res`."""
    repo = Path(repo)
    if not (repo / ".git").exists() or not has_head(repo):
        return
    tracked = git(repo, "ls-tree", "-r", "--name-only", "HEAD", "--", "sessions", "assessments").stdout.split()
    for relpath in tracked:
        if not relpath.endswith(".md"):
            continue
        old_text = committed_text(repo, relpath)
        try:
            old, old_body, _ = frontmatter.split(old_text, relpath)
        except ParseError:
            continue
        cur_path = repo / relpath
        if not cur_path.exists():
            res.err(relpath, "committed record was deleted; history is append-only")
            continue
        try:
            new, new_body = frontmatter.load(cur_path)
        except ParseError:
            continue  # reported by the schema check
        rid = old.get("id")
        status = old.get("status")
        if status in consts.CLOSED_STATUSES:
            check_closed(res, relpath, rid, status, old, old_body, new, new_body)
        elif status == "in-progress":
            check_in_progress(res, relpath, rid, old, new)


def check_closed(res, relpath, rid, status, old, old_body, new, new_body):
    o = {k: v for k, v in old.items() if k != "corrections"}
    n = {k: v for k, v in new.items() if k != "corrections"}
    if o != n:
        changed = sorted(k for k in set(o) | set(n) if o.get(k) != n.get(k))
        detail = ""
        if "evidence" in changed:
            oe = {e.get("id"): e for e in old.get("evidence") or []}
            ne = {e.get("id"): e for e in new.get("evidence") or []}
            ids = sorted(i for i in set(oe) | set(ne) if oe.get(i) != ne.get(i))
            detail = f" (evidence {', '.join(str(i) for i in ids)})"
        res.err(relpath, f"record '{rid}' is {status} and may only gain corrections; changed: "
                         f"{', '.join(changed)}{detail}")
    oc, nc = old.get("corrections") or [], new.get("corrections") or []
    if nc[:len(oc)] != oc:
        res.err(relpath, f"record '{rid}': committed corrections may not be edited or removed")
    if old_body != new_body:
        res.err(relpath, f"record '{rid}' is {status}; its narrative may not change")


def check_in_progress(res, relpath, rid, old, new):
    if ts(old.get("started")) != ts(new.get("started")):
        res.err(relpath, f"record '{rid}': committed 'started' timestamp may not change")
    if old.get("ended") and ts(old.get("ended")) != ts(new.get("ended")):
        res.err(relpath, f"record '{rid}': committed 'ended' timestamp may not change")
    new_ev = {e.get("id"): e for e in new.get("evidence") or []}
    for e in old.get("evidence") or []:
        eid = e.get("id")
        if e.get("at") and eid in new_ev and ts(new_ev[eid].get("at")) != ts(e.get("at")):
            res.err(relpath, f"record '{rid}': committed timestamp of evidence {eid} may not change")
