"""Exercise format: IDs, folders, README front matter, compromise marking (design D13, D14)."""
from __future__ import annotations

import re
from pathlib import Path

from . import consts, frontmatter, store, timeutil
from .errors import AcademyError
from .repo import root as repo_root

ID_RE = re.compile(r"^ex-(\d{4}-\d{2}-\d{2})-(\d{2,})$")


def all_ids(repo: Path) -> list[str]:
    ids = []
    for base in (repo / "exercises", repo / ".sealed"):
        if base.exists():
            for p in base.glob("*/ex-*"):
                if p.is_dir():
                    ids.append(p.name)
            for p in base.glob("ex-*"):
                if p.is_dir():
                    ids.append(p.name)
    return ids


def next_id(repo: Path, day: str) -> str:
    n = 0
    for i in all_ids(repo):
        m = ID_RE.match(i)
        if m and m.group(1) == day:
            n = max(n, int(m.group(2)))
    return f"ex-{day}-{n + 1:02d}"


def find(repo, ref: str) -> Path:
    """Folder of an exercise from `<track>/<id>` or a bare `<id>`."""
    repo = repo_root(repo)
    if "/" in ref:
        p = repo / "exercises" / ref
        if p.is_dir():
            return p
    else:
        hits = [p for p in (repo / "exercises").glob(f"*/{ref}") if p.is_dir()]
        if len(hits) == 1:
            return hits[0]
    raise AcademyError(f"unknown exercise '{ref}'")


def bare_id(ref: str) -> str:
    return ref.split("/")[-1]


def new_exercise(repo, track, variant_of=None, now=None) -> str:
    """Create `exercises/<track>/<id>/` and `.sealed/<id>/`, and the README front matter. Returns `<track>/<id>`."""
    repo = repo_root(repo)
    if track not in consts.TRACK_PREFIX:
        raise AcademyError(f"unknown track '{track}'; use one of {', '.join(consts.TRACKS)}")
    if variant_of:
        find(repo, variant_of)
    stamp = timeutil.now_str(now)
    xid = next_id(repo, stamp[:10])
    folder = repo / "exercises" / track / xid
    folder.mkdir(parents=True)
    (repo / ".sealed" / xid).mkdir(parents=True, exist_ok=True)
    data = {"schema": 1, "id": xid, "title": None, "track": track, "competencies": [], "kind": None,
            "difficulty": None, "time_limit_min": None, "source": None,
            "variant_of": bare_id(variant_of) if variant_of else None,
            "requires": [], "created": stamp, "verified_at": None, "compromised": False, "compromised_at": None}
    frontmatter.write(folder / "README.md", data, "# (title)\n\n(prompt)\n")
    return f"{track}/{xid}"


def update_readme(folder: Path, **changes):
    data, body = frontmatter.load(folder / "README.md")
    data.update(changes)
    frontmatter.write(folder / "README.md", data, body)
    return data


def compromise(repo, ref, reason, now=None) -> str:
    repo = repo_root(repo)
    folder = find(repo, ref)
    stamp = timeutil.now_str(now)
    update_readme(folder, compromised=True, compromised_at=stamp, compromise_reason=reason)
    return stamp


def title_of(doc) -> str:
    t = doc.data.get("title")
    if t:
        return str(t)
    m = re.search(r"^#\s+(.+)$", doc.body, re.M)
    return m.group(1).strip() if m else ""


def check_readme(repo, cfg, cat, res, ref, doc):
    """README front matter rules. Called from validate for every exercise folder."""
    from .validate import rel, ts
    d, where = doc.data, rel(repo, doc.path)
    xid = d.get("id")
    folder = doc.path.parent
    if not xid or not ID_RE.match(str(xid)):
        res.err(where, f"exercise id '{xid}' must look like ex-YYYY-MM-DD-NN")
    elif xid != folder.name:
        res.err(where, f"exercise id '{xid}' does not match its folder '{folder.name}'")
    if d.get("track") != folder.parent.name:
        res.err(where, f"exercise track '{d.get('track')}' does not match its folder '{folder.parent.name}'")
    elif d.get("track") not in consts.TRACK_PREFIX:
        res.err(where, f"unknown track '{d.get('track')}'")
    created = ts(d.get("created"))
    if not created or not consts.RE_TIMESTAMP.match(created):
        res.err(where, "'created' must be a CLI-written timestamp (YYYY-MM-DDTHH:MM)")
    verified = d.get("verified_at")
    if verified:
        v = ts(verified)
        if not consts.RE_TIMESTAMP.match(v or ""):
            res.err(where, "'verified_at' must be a CLI-written timestamp")
    authored = bool(verified) or d.get("kind") is not None
    if authored:
        if d.get("kind") not in consts.EXERCISE_KINDS:
            res.err(where, f"kind must be one of {consts.EXERCISE_KINDS}")
        if d.get("difficulty") not in consts.DIFFICULTIES:
            res.err(where, f"difficulty must be one of {consts.DIFFICULTIES}")
        comps = d.get("competencies")
        if not isinstance(comps, list) or not comps:
            res.err(where, "'competencies' must list at least one competency id")
        for c in comps or []:
            if c not in cat.competencies:
                res.err(where, f"unknown competency '{c}'")
        tl = d.get("time_limit_min")
        if tl is not None and (not isinstance(tl, int) or isinstance(tl, bool) or tl <= 0):
            res.err(where, "time_limit_min must be a positive integer or null")
    else:
        res.warn(where, "exercise has not been authored yet (no kind, not verified)")
    for pkg in d.get("requires") or []:
        name = re.split(r"[<>=!~\[ ]", str(pkg), maxsplit=1)[0].lower().replace("_", "-")
        if name not in consts.EXERCISE_PACKAGES:
            res.err(where, f"exercise '{xid}' requires package '{pkg}', which is not in the exercise package set "
                           f"{sorted(consts.EXERCISE_PACKAGES)}")
    fa = d.get("forfeited_at")
    if fa and not consts.RE_TIMESTAMP.match(ts(fa) or ""):
        res.err(where, "'forfeited_at' must be a CLI-written timestamp")
    vo = d.get("variant_of")
    if vo and not list((repo / "exercises").glob(f"*/{vo}")):
        res.err(where, f"variant_of '{vo}' is not an existing exercise")
    if d.get("compromised"):
        if not ts(d.get("compromised_at")):
            res.err(where, "compromised exercise needs 'compromised_at' (use `academy exercise compromise`)")
    if "compromised" in d and not isinstance(d["compromised"], bool):
        res.err(where, "'compromised' must be true or false")
    for excl in cfg.get("calibration_exclusions") or []:
        e = str(excl).strip().lower()
        if not e:
            continue
        hay = [str(d.get("source") or "").lower(), title_of(doc).lower()]
        if any(e == h or (e in h and h) for h in hay):
            res.err(where, f"exercise '{xid}' matches calibration exclusion '{excl}': calibration problems are never used for training")
