"""Spaced-repetition replay (design D8). Queue, caps and backlog are added with the full scheduler."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from . import scoring


@dataclass
class Review:
    idx: int
    last_review: date
    due: date

    def interval(self, ladder):
        return ladder[self.idx]


def classify(item, score_before: int) -> str:
    if item.outcome == "fail":
        return "fail"
    if item.outcome == "partial":
        return "weak"
    if item.outcome == "pass":
        if score_before == 0 or item.level >= score_before - 1:
            return "success"
        return "weak"
    return "weak"


def replay(items, cfg, first_due=None):
    """Replay one competency's gate-family evidence in `at` order. Returns a Review or None.

    Items are judged against the family score just before them; at most one ladder change per day,
    decided by that day's worst class; a success before the due date changes nothing.
    """
    ladder = cfg["scheduling"]["sr_ladder_days"]
    items = sorted((i for i in items if i.at), key=lambda i: i.order)
    if not items:
        return None
    classes = {}                       # day -> list of classes
    for n, it in enumerate(items):
        before = scoring.derive(items[:n], cfg).score
        classes.setdefault(it.day, []).append(classify(it, before))
    rev = None
    for day in sorted(classes):
        worst = "fail" if "fail" in classes[day] else "weak" if "weak" in classes[day] else "success"
        if rev is None:
            rev = Review(0, day, first_due or day + timedelta(days=ladder[0]))
            continue
        if worst == "fail":
            idx = 0
        elif worst == "weak":
            idx = max(rev.idx - 1, 0)
        else:
            if day < rev.due:
                continue
            idx = min(rev.idx + 1, len(ladder) - 1)
        rev = Review(idx, day, day + timedelta(days=ladder[idx]))
    return rev


def staleness(score: int, review, today: date, cfg) -> bool:
    if review is None or score < 3:
        return False
    return (today - review.due).days > cfg["scoring"]["stale_grace_days"]


# ---- retries and variants of failed exercises (D8)
def retries(items, cfg, exercise_meta=None, abandoned=()):
    """Derive pending retry/variant items from live evidence.

    A failed or partial latest attempt on an exercise schedules a retry (retry_days later) and a variant
    (variant_days later). The retry closes when a later attempt exists, when the learner forfeited it, or when the
    exercise was abandoned. The variant closes when an exercise with `variant_of` pointing at it has evidence.
    `exercise_meta` maps `<track>/<id>` to README front matter.
    """
    from datetime import date as _date
    meta = exercise_meta or {}
    by_ex = {}
    for i in sorted(items, key=lambda i: i.order):
        if i.exercise:
            by_ex.setdefault(i.exercise, []).append(i)
    evidenced = {ref for ref in by_ex}
    out = []
    for ref, evs in by_ex.items():
        if ref in abandoned:
            continue
        attempts = {}
        for e in evs:
            attempts.setdefault(e.attempt or 1, []).append(e)
        last_no = max(attempts)
        last = attempts[last_no]
        bad = [e for e in last if e.outcome in ("fail", "partial")]
        if not bad:
            continue
        e = bad[0]
        day = e.day
        xid = ref.split("/")[-1]
        m = meta.get(ref, {})
        forfeited = bool(m.get("forfeited_at"))
        out.append({"kind": "retry", "exercise": ref, "competency": e.competency, "attempt": last_no,
                    "due": day + timedelta(days=cfg["scheduling"]["retry_days"]), "cancelled": forfeited,
                    "evidence": e.id})
        variant_done = any(meta.get(o, {}).get("variant_of") == xid and o in evidenced for o in meta)
        if not variant_done:
            out.append({"kind": "variant", "exercise": ref, "competency": e.competency, "attempt": last_no,
                        "due": day + timedelta(days=cfg["scheduling"]["variant_days"]), "cancelled": False,
                        "evidence": e.id})
    return sorted(out, key=lambda r: (r["due"], r["kind"], r["exercise"]))


def pending_retries(items, cfg, exercise_meta=None, abandoned=()):
    return [r for r in retries(items, cfg, exercise_meta, abandoned) if not r["cancelled"]]


# ---- spread, load cap and backlog (D8)
def _hash(cid: str) -> str:
    import hashlib
    return hashlib.sha1(cid.encode("utf-8")).hexdigest()


def first_review_dates(cids, start, cfg):
    """Spread the first reviews after the baseline deterministically over `first_review_spread_days`.

    Competencies are ordered by a hash of their id and dealt into days, so no day gets more than ceil(n/days).
    """
    days = cfg["scheduling"]["first_review_spread_days"]
    ordered = sorted(cids, key=_hash)
    per_day = max(-(-len(ordered) // days), 1)
    return {cid: start + timedelta(days=1 + i // per_day) for i, cid in enumerate(ordered)}


def backlog_info(due_count: int, cfg):
    """(in_backlog, cap): more reviews due than the normal cap can clear within the stale grace period."""
    s = cfg["scheduling"]
    normal = s["max_reviews_per_day"]
    grace = cfg["scoring"]["stale_grace_days"]
    in_backlog = due_count > normal * grace
    return in_backlog, (s["max_reviews_per_day_backlog"] if in_backlog else normal)
