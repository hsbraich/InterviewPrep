"""Collect normalized, non-superseded evidence from records (retired ids mapped to their successors)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

from . import consts, frontmatter, store
from .repo import root as repo_root

FAR_FUTURE = "9999-12-31T23:59"


@dataclass
class Item:
    id: str
    competency: str
    family: str                 # independent | assisted
    at: str | None
    order: tuple
    level: int
    outcome: str
    mode: str
    novelty: str
    hints: int
    timed: bool
    activity: str
    difficulty: str
    exercise: str | None
    attempt: int | None
    estimate: int | None
    record_id: str
    record_type: str
    record_subtype: str | None
    record_status: str
    dims: dict = field(default_factory=dict)
    note: str = ""

    @property
    def day(self) -> date:
        return datetime.fromisoformat(self.at or FAR_FUTURE).date() if self.at else date.max

    @property
    def sort_key(self):
        return self.order


def family_of(mode: str) -> str:
    return "assisted" if mode == "ai-assisted" else "independent"


def gate_family(track: str) -> str:
    return "assisted" if track == "ai-assisted-coding" else "independent"


def _ts(v):
    from .validate import ts
    return ts(v)


def collect(repo=None, cat=None, docs=None) -> list[Item]:
    repo = repo_root(repo)
    cat = cat or store.load_catalog(repo)
    docs = docs if docs is not None else store.load_records(repo)
    superseded = set()
    for d in docs:
        for c in d.data.get("corrections") or []:
            if isinstance(c, dict) and c.get("supersedes"):
                superseded.add(c["supersedes"])
    items = []
    for d in sorted(docs, key=lambda x: str(x.data.get("id"))):
        rid = d.data.get("id")
        for idx, e in enumerate(d.data.get("evidence") or []):
            if not isinstance(e, dict) or e.get("id") in superseded:
                continue
            cid = cat.resolve(e.get("competency"))
            if cid is None or not isinstance(e.get("level"), int):
                continue
            at = _ts(e.get("at"))
            items.append(Item(
                id=e["id"], competency=cid, family=family_of(e.get("mode")), at=at,
                order=(at or FAR_FUTURE, str(rid), idx), level=e["level"], outcome=e.get("outcome"),
                mode=e.get("mode"), novelty=e.get("novelty"), hints=e.get("hints", 0) or 0,
                timed=bool(e.get("timed")), activity=e.get("activity"), difficulty=e.get("difficulty"),
                exercise=e.get("exercise"), attempt=e.get("attempt"), estimate=e.get("estimate"),
                record_id=str(rid), record_type=d.data.get("type"), record_subtype=d.data.get("subtype"),
                record_status=d.data.get("status"), dims=e.get("dimensions") or {}, note=e.get("note") or ""))
    items.sort(key=lambda i: i.order)
    return items


def by_competency(items, family=None):
    out = {}
    for i in items:
        if family and i.family != family:
            continue
        out.setdefault(i.competency, []).append(i)
    return out
