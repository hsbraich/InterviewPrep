"""Deterministic score derivation (design D7)."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import evidence as ev_mod

CAPPING_SUBTYPES = {"weekly", "monthly", "final"}


def is_capped_pass(i) -> bool:
    if i.outcome != "pass":
        return False
    if i.activity == "lesson-check" or i.novelty == "repeat" or i.mode == "guided":
        return True
    return i.mode == "ai-assisted" and i.hints > 0


def is_hint_free(i) -> bool:
    return i.hints == 0 and i.mode in ("independent", "ai-assisted")


def is_cap_setter(i) -> bool:
    """A retention-check item, or an item of a weekly/monthly/final assessment. Baseline never caps."""
    if i.activity == "retention-check":
        return True
    return i.record_type == "assessment" and i.record_subtype in CAPPING_SUBTYPES


def is_assessment_or_mock(i) -> bool:
    return i.activity in ("assessment-item", "mock") or i.record_type in ("assessment", "mock-interview")


@dataclass
class Score:
    score: int = 0
    window: list = field(default_factory=list)       # ids in the window
    supporting: list = field(default_factory=list)   # ids that carry the score
    limiting: list = field(default_factory=list)     # ids/notes that explain why it is not higher
    cap_item: str | None = None
    cap_limit: int | None = None
    uncapped: int = 0


def window_of(items, cfg):
    w = cfg["scoring"]["window"]
    non_capped = [i for i in items if not is_capped_pass(i)]
    capped = [i for i in items if is_capped_pass(i)]
    chosen = non_capped[-w:]
    if len(non_capped) < w or not chosen:
        extra = capped
    else:
        oldest = chosen[0].order
        extra = [i for i in capped if i.order > oldest]
    return sorted(chosen + extra, key=lambda i: i.order)


def raw_score(items, cfg):
    """Return (score, supporting ids, limiting notes) for items already ordered by time."""
    k = cfg["scoring"]["k"]
    need_days = cfg["scoring"].get("distinct_days_for_l4", 2)
    win = window_of(items, cfg)
    limiting = []
    for lvl in (5, 4, 3, 2, 1):
        cand = [i for i in win if i.level >= lvl]
        if lvl >= 4:
            cand = [i for i in cand if is_hint_free(i)]
        if len(cand) < k[lvl]:
            if lvl >= 3 and win:
                limiting.append(f"level {lvl}: {len(cand)} of {k[lvl]} qualifying items")
            continue
        if lvl >= 4:
            if not any(i.novelty == "unseen" for i in cand):
                limiting.append(f"level {lvl}: no unseen qualifying item")
                continue
            if len({i.day for i in cand if i.at}) < need_days:
                limiting.append(f"level {lvl}: qualifying items fall on fewer than {need_days} distinct days")
                continue
        if lvl == 5 and not any(is_assessment_or_mock(i) and i.timed for i in cand):
            limiting.append("level 5: needs a timed assessment or mock item among the qualifying items")
            continue
        return lvl, [i.id for i in cand], limiting
    return 0, [], limiting


def derive(items, cfg) -> Score:
    """Score for one competency in one mode family. `items` must be that family's evidence in order."""
    items = sorted(items, key=lambda i: i.order)
    if not items:
        return Score()
    s, support, limiting = raw_score(items, cfg)
    out = Score(score=s, window=[i.id for i in window_of(items, cfg)], supporting=support, limiting=limiting, uncapped=s)
    setters = [i for i in items if is_cap_setter(i)]
    if setters:
        c = setters[-1]
        after = [i for i in items if i.order > c.order]
        s_after = raw_score(after, cfg)[0] if after else 0
        limit = max(c.level + 1, s_after)
        out.cap_item, out.cap_limit = c.id, limit
        if s > limit:
            out.score = limit
            out.limiting.append(f"retention cap {limit} set by {c.id} (level {c.level})")
    return out


def compute_all(items, cat, cfg) -> dict:
    """{competency: {'independent': Score, 'assisted': Score}} for every non-retired catalog competency."""
    grouped = {}
    for i in items:
        grouped.setdefault((i.competency, i.family), []).append(i)
    out = {}
    for cid, e in cat.competencies.items():
        if e.get("retired"):
            continue
        out[cid] = {f: derive(grouped.get((cid, f), []), cfg) for f in ("independent", "assisted")}
    return out


def gate_score(scores, cat, cid) -> int:
    fam = ev_mod.gate_family(cat.competencies[cid]["track"])
    return scores[cid][fam].score


def track_summary(scores, cat) -> dict:
    out = {}
    for track in cat.tracks:
        fam = ev_mod.gate_family(track)
        core = [cid for cid, e in cat.competencies.items()
                if e["track"] == track and e.get("core") and not e.get("retired")]
        vals = [scores[c][fam].score for c in core]
        out[track] = {"family": fam, "core": len(core),
                      "min": min(vals) if vals else 0,
                      "mean": round(sum(vals) / len(vals), 2) if vals else 0.0,
                      "unassessed": sum(1 for v in vals if v == 0)}
    return out
