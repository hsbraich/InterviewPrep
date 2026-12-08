"""Derived learner state: evidence -> scores -> review schedule -> staleness. Everything is computed, never stored."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from . import config as config_mod
from . import evidence, schedule, scoring, store, timeutil
from .repo import root as repo_root


@dataclass
class State:
    repo: object
    cfg: dict
    cat: store.Catalog
    docs: list
    items: list
    scores: dict
    reviews: dict = field(default_factory=dict)
    stale: dict = field(default_factory=dict)
    today: date = None
    first_due: dict = field(default_factory=dict)
    backlog: bool = False
    review_cap: int = 3
    due_count: int = 0

    def gate_family(self, cid):
        return evidence.gate_family(self.cat.competencies[cid]["track"])

    def gate_score(self, cid):
        return self.scores[cid][self.gate_family(cid)].score

    def gate_items(self, cid):
        fam = self.gate_family(cid)
        return [i for i in self.items if i.competency == cid and i.family == fam]


def _compute(st: State):
    """Scores, schedule and staleness for `st.items` as of `st.today`."""
    cfg, cat = st.cfg, st.cat
    from . import derived
    st.scores = scoring.compute_all(st.items, cat, cfg)
    st.reviews, st.stale, st.first_due = {}, {}, {}
    start = derived.start_date(st)
    if start is not None:
        base = [c for c in st.scores
                if (gi := st.gate_items(c)) and min(gi, key=lambda i: i.order).record_subtype == "baseline"
                and min(gi, key=lambda i: i.order).record_type == "assessment" and st.gate_score(c) >= 1]
        st.first_due = schedule.first_review_dates(base, start, cfg)
    for cid in st.scores:
        gi = st.gate_items(cid)
        rev = schedule.replay(gi, cfg, st.first_due.get(cid)) if gi else None
        if rev:
            st.reviews[cid] = rev
    st.due_count = sum(1 for cid, r in st.reviews.items() if st.gate_score(cid) >= 1 and r.due <= st.today)
    st.backlog, st.review_cap = schedule.backlog_info(st.due_count, cfg)
    for cid in st.scores:
        st.stale[cid] = schedule.staleness(st.gate_score(cid), st.reviews.get(cid), st.today, cfg)
    return st


def build(repo=None, today=None, cfg=None) -> State:
    repo = repo_root(repo)
    cfg = cfg or config_mod.load(repo)
    cat = store.load_catalog(repo)
    docs = store.load_records(repo)
    items = evidence.collect(repo, cat, docs)
    st = State(repo, cfg, cat, docs, items, {}, today=today or timeutil.today())
    return _compute(st)


def as_of(st: State, day: date) -> State:
    """A copy of `st` that only knows evidence up to the end of `day`, evaluated on `day` (for lapse history)."""
    import copy
    cut = day.isoformat() + "T23:59"
    sub = State(st.repo, st.cfg, st.cat, st.docs, [i for i in st.items if (i.at or "9999") <= cut], {}, today=day)
    return _compute(sub)
