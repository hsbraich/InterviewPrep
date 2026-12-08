"""Loaders for every state file type (records, profile, checkpoint, clock, catalog, exercises)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import frontmatter
from .errors import ParseError
from .repo import root as repo_root


@dataclass
class Doc:
    path: Path
    data: dict
    body: str = ""
    kind: str = ""

    @property
    def id(self):
        return self.data.get("id")


def record_files(repo: Path):
    files = sorted((repo / "sessions").rglob("*.md"))
    base = repo / "assessments"
    if (base / "baseline.md").exists():
        files.append(base / "baseline.md")
    for sub in ["weekly", "monthly", "final", "mock-interviews"]:
        files += sorted((base / sub).glob("*.md"))
    return files


def load_records(repo=None) -> list[Doc]:
    repo = repo_root(repo)
    out = []
    for f in record_files(repo):
        data, body = frontmatter.load(f)
        out.append(Doc(f, data, body, "record"))
    return out


def load_profile(repo=None):
    p = repo_root(repo) / "progress" / "profile.md"
    if not p.exists():
        return None
    data, body = frontmatter.load(p)
    return Doc(p, data, body, "profile")


def load_checkpoint(repo=None):
    p = repo_root(repo) / "progress" / "checkpoint.md"
    if not p.exists():
        return None
    data, body = frontmatter.load(p)
    return Doc(p, data, body, "checkpoint")


def load_clock(repo=None) -> dict:
    p = repo_root(repo) / "progress" / "clock.yaml"
    if not p.exists():
        return {}
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        raise ParseError(p, f"invalid YAML: {getattr(e, 'problem', e)}", mark.line + 1 if mark else None) from None


def save_clock(clock: dict, repo=None):
    p = repo_root(repo) / "progress" / "clock.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(clock, sort_keys=True), encoding="utf-8", newline="\n")


@dataclass
class Catalog:
    tracks: dict = field(default_factory=dict)          # track -> front matter
    competencies: dict = field(default_factory=dict)    # id -> entry (with 'track' and 'tier')
    paths: dict = field(default_factory=dict)

    def resolve(self, cid, limit=50):
        """Follow replaced_by chains. Returns the live id, or None if retired with no successor."""
        seen = set()
        while cid in self.competencies and self.competencies[cid].get("retired"):
            if cid in seen or len(seen) > limit:
                return None
            seen.add(cid)
            cid = self.competencies[cid].get("replaced_by")
            if cid is None:
                return None
        return cid if cid in self.competencies else None


def load_catalog(repo=None) -> Catalog:
    repo = repo_root(repo)
    cat = Catalog()
    for f in sorted((repo / "curriculum").glob("*.md")):
        if f.name == "roadmap.md":
            continue
        data, _ = frontmatter.load(f)
        track = data.get("track")
        if not track:
            raise ParseError(f, "catalog front matter needs 'track'", 2)
        cat.tracks[track] = data
        cat.paths[track] = f
        for entry in data.get("competencies") or []:
            e = dict(entry)
            e["track"] = track
            e["tier"] = data.get("tier")
            cid = e.get("id")
            if cid in cat.competencies:
                raise ParseError(f, f"duplicate competency id '{cid}'")
            cat.competencies[cid] = e
    return cat


def load_exercises(repo=None) -> dict[str, Doc]:
    repo = repo_root(repo)
    out = {}
    for f in sorted((repo / "exercises").glob("*/*/README.md")):
        data, body = frontmatter.load(f)
        out[f"{f.parent.parent.name}/{data.get('id', f.parent.name)}"] = Doc(f, data, body, "exercise")
    return out
