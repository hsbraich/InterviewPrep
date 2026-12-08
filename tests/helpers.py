"""Synthetic fixtures only (clean-room rule: no real exercise content)."""
import copy
import shutil
from pathlib import Path

import yaml

from academy import consts, frontmatter
from academy.repo import ROOT

TIER_A = ["python", "algorithms", "databases", "backend", "distributed-systems", "system-design",
          "practical-engineering", "fintech"]


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copy(ROOT / "academy.yaml", repo / "academy.yaml")
    for d in ["sessions/2026", "assessments/weekly", "assessments/monthly", "assessments/final",
              "assessments/mock-interviews", "progress", "exercises", "resources", "curriculum"]:
        (repo / d).mkdir(parents=True)
    for track, prefix in consts.TRACK_PREFIX.items():
        comps = [{"id": f"{prefix}.basics", "title": "Basics", "core": True, "phase": 1, "prereqs": []},
                 {"id": f"{prefix}.extra", "title": "Extra", "core": False, "phase": 1, "prereqs": [f"{prefix}.basics"]}]
        if track == "python":
            comps += [{"id": "py.advanced", "title": "Advanced", "core": True, "phase": 2, "prereqs": ["py.basics"]},
                      {"id": "py.old", "title": "Old", "core": False, "phase": 1, "prereqs": [],
                       "retired": True, "replaced_by": "py.basics"}]
        write_catalog(repo, track, comps, tier="A" if track in TIER_A else "B")
    return repo


def write_catalog(repo, track, comps, tier=None):
    tier = tier or ("A" if track in TIER_A else "B")
    frontmatter.write(repo / "curriculum" / f"{track}.md", {"schema": 1, "track": track, "tier": tier, "competencies": comps}, "# outline\n")


def read_catalog(repo, track):
    return frontmatter.load(repo / "curriculum" / f"{track}.md")[0]


def ev(rid, n, **kw):
    e = {"id": f"{rid}.e{n}", "at": "2026-12-08T18:47", "competency": "py.basics", "activity": "exercise",
         "mode": "independent", "novelty": "unseen", "difficulty": "medium", "timed": False, "hints": 0,
         "outcome": "pass", "level": 3}
    e.update(kw)
    return {k: v for k, v in e.items() if v is not None or k in kw}


def write_record(repo, rid="2026-12-08-01", *, path=None, evidence=None, body="", **kw):
    d = {"schema": 1, "id": rid, "type": "session", "skill": "practice", "status": "completed",
         "started": "2026-12-08T18:02", "ended": "2026-12-08T19:31", "objectives": ["x"],
         "evidence": evidence if evidence is not None else [ev(rid, 1)]}
    d.update(kw)
    for k in [k for k, v in d.items() if v == "__drop__"]:
        del d[k]
    if path is None:
        t = d["type"]
        if t == "mock-interview":
            path = repo / "assessments" / "mock-interviews" / f"{rid}.md"
        elif t == "assessment":
            path = repo / "assessments" / (f"{d['subtype']}" if d.get("subtype") == "baseline" else f"{d.get('subtype','weekly')}/{rid}") 
            path = Path(str(path) + ".md")
            path.parent.mkdir(parents=True, exist_ok=True)
        else:
            path = repo / "sessions" / rid[:4] / f"{rid}.md"
    frontmatter.write(path, d, body)
    return path


def write_exercise(repo, track="python", xid="ex-2026-12-01-01", sealed=True, **kw):
    d = {"schema": 1, "id": xid, "track": track, "competencies": ["py.basics"], "kind": "coding",
         "difficulty": "medium", "time_limit_min": 35, "source": None, "variant_of": None, "requires": [],
         "created": "2026-12-01T10:00", "verified_at": "2026-12-01T10:05", "compromised": False}
    d.update(kw)
    folder = repo / "exercises" / track / xid
    folder.mkdir(parents=True, exist_ok=True)
    frontmatter.write(folder / "README.md", d, "# prompt\n")
    if sealed:
        (repo / ".sealed" / xid).mkdir(parents=True, exist_ok=True)
    return f"{track}/{xid}"


def mock(repo, rid, fmt, ratings, verdict, **kw):
    d = dict(type="mock-interview", skill="mock-interview", format=fmt, difficulty=None, ratings=ratings,
             verdict=verdict, final_loop=None, evidence=[])
    d.update(kw)
    return write_record(repo, rid, **d)


def good_ratings(fmt, v=4):
    return {k: v for k in consts.MOCK_DIMENSIONS[fmt]}
