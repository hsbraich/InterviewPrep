"""Record creation and CLI-owned timestamps (design D3)."""
from __future__ import annotations

import re
from pathlib import Path

from . import consts, frontmatter, store, timeutil
from .errors import AcademyError
from .repo import root as repo_root

ID_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(\d{2,})$")


def next_id(repo: Path, day: str) -> str:
    """Next free sequence number for `day` across every record in the repository."""
    used = []
    for f in store.record_files(repo):
        try:
            d, _ = frontmatter.load(f)
        except Exception:
            continue
        m = ID_RE.match(str(d.get("id", "")))
        if m and m.group(1) == day:
            used.append(int(m.group(2)))
    return f"{day}-{(max(used) + 1 if used else 1):02d}"


def record_path(repo: Path, rtype: str, rid: str, subtype=None) -> Path:
    if rtype in ("session", "maintenance"):
        return repo / "sessions" / rid[:4] / f"{rid}.md"
    if rtype == "mock-interview":
        return repo / "assessments" / "mock-interviews" / f"{rid}.md"
    if rtype == "assessment":
        if subtype == "baseline":
            return repo / "assessments" / "baseline.md"
        if subtype in ("weekly", "monthly", "final"):
            return repo / "assessments" / subtype / f"{rid}.md"
        raise AcademyError(f"assessment needs --subtype {consts.ASSESSMENT_SUBTYPES}")
    raise AcademyError(f"unknown record type '{rtype}'; use one of {consts.RECORD_TYPES}")


def new_record(repo, rtype, skill=None, subtype=None, fmt=None, model=None, now=None, final_loop=None, difficulty=None) -> Path:
    repo = repo_root(repo)
    if rtype not in consts.RECORD_TYPES:
        raise AcademyError(f"unknown record type '{rtype}'; use one of {consts.RECORD_TYPES}")
    if rtype == "mock-interview":
        if fmt not in consts.MOCK_FORMATS:
            raise AcademyError(f"mock-interview needs --format {consts.MOCK_FORMATS}")
    stamp = timeutil.now_str(now)
    rid = next_id(repo, stamp[:10])
    path = record_path(repo, rtype, rid, subtype)
    if path.exists():
        raise AcademyError(f"{path.relative_to(repo).as_posix()} already exists (a baseline is created once; use --redo logic in the skill)")
    default_skill = {"session": "training-session", "maintenance": "weekly-maintenance",
                     "assessment": "assess", "mock-interview": "mock-interview"}[rtype]
    data = {"schema": 1, "id": rid, "type": rtype, "skill": skill or default_skill, "model": model,
            "subtype": subtype, "status": "in-progress", "started": stamp, "objectives": [],
            "evidence": [], "weaknesses": [], "pending": [], "abandoned": [], "corrections": [], "next": None}
    if rtype == "mock-interview":
        data.update({"format": fmt, "difficulty": difficulty, "exercise": None, "ratings": None, "verdict": None, "final_loop": final_loop})
    if rtype == "assessment" and subtype == "final":
        data.update({"result": None, "mocks": []})
    path.parent.mkdir(parents=True, exist_ok=True)
    frontmatter.write(path, data, "\n## Narrative\n\n")
    return path


def stamp_all(repo, now=None) -> list[str]:
    """Stamp unstamped evidence `at` and a missing `ended` on records that left in-progress.

    Returns the list of changed relative paths.
    """
    repo = repo_root(repo)
    stamp = timeutil.now_str(now)
    changed = []
    for f in store.record_files(repo):
        data, body = frontmatter.load(f)
        dirty = False
        for ev in data.get("evidence") or []:
            if isinstance(ev, dict) and not ev.get("at"):
                ev["at"] = stamp
                dirty = True
        if data.get("status") in consts.CLOSED_STATUSES and not data.get("ended"):
            data["ended"] = stamp
            dirty = True
        if dirty:
            frontmatter.write(f, data, body)
            changed.append(f.relative_to(repo).as_posix())
    return changed
