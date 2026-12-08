"""Ranked next-activity recommendations (design D9)."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import derived

DIFF_ORDER = ["easy", "medium", "hard"]


@dataclass
class Candidate:
    competency: str | None
    activity: str                    # teach | verify | practice | review | assess
    score: float
    reasons: list = field(default_factory=list)
    difficulty: str | None = None
    time_limit_min: int | None = None
    available: bool = True
    note: str | None = None
    track: str | None = None

    def key(self):
        return (-round(self.score, 6), self.competency or "", self.activity)


def open_phases(st) -> set[int]:
    """Phase 1 is open; phase n+1 opens when enough of phase n's core competencies reach the advance score."""
    ratio = st.cfg["ranking"]["phase_advance_ratio"]
    need = st.cfg["ranking"]["prereq_min_score"]
    cat = st.cat.competencies
    phases = sorted({e["phase"] for e in cat.values() if not e.get("retired") and isinstance(e.get("phase"), int)})
    opened = {phases[0]} if phases else set()
    for ph in phases:
        if ph not in opened:
            break
        core = [c for c, e in cat.items() if e.get("core") and not e.get("retired") and e["phase"] == ph]
        if not core:
            nxt = ph + 1
        else:
            ok = sum(1 for c in core if st.gate_score(c) >= need)
            nxt = ph + 1 if ok / len(core) >= ratio else None
        if nxt is None:
            break
        if nxt in phases:
            opened.add(nxt)
    return opened


def current_phase(st) -> int:
    ph = open_phases(st)
    return max(ph) if ph else 1


def target_score(st, cid) -> int:
    g = st.cfg["gates"]
    return g["tier_a_threshold"] if st.cat.competencies[cid].get("tier") == "A" else g["tier_b_threshold"]


def latest_estimate(st, cid):
    est = None
    for i in st.items:
        if i.competency == cid and i.estimate is not None:
            est = i.estimate
    return est


def prereqs_met(st, cid) -> bool:
    need = st.cfg["ranking"]["prereq_min_score"]
    for p in st.cat.competencies[cid].get("prereqs") or []:
        r = st.cat.resolve(p)
        if r is not None and st.gate_score(r) < need:
            return False
    return True


def difficulty_for(st, cid, basis_score: int):
    """(difficulty, time_limit_min) from evidence (D9). `basis_score` is the gate score or the baseline estimate."""
    rk = st.cfg["ranking"]
    if basis_score <= 2:
        diff = "easy"
    elif basis_score == 3:
        diff = "medium"
    else:
        diff = "medium"
        meds = [i for i in st.gate_items(cid) if i.activity == "exercise" and i.difficulty == "medium"]
        last2 = meds[-2:]
        if len(last2) == 2 and all(i.outcome == "pass" and i.hints == 0 and i.mode in ("independent", "ai-assisted") for i in last2):
            diff = "hard"
    attempts = [i for i in st.gate_items(cid) if i.activity == "exercise"]
    if attempts and attempts[-1].outcome == "fail":
        diff = DIFF_ORDER[max(DIFF_ORDER.index(diff) - 1, 0)]
    limit = rk["difficulty_time_limits_min"][diff] if basis_score >= rk["timed_from_score"] else None
    return diff, limit


def _review_terms(st, add, cands, weekly):
    """Due and overdue reviews, ordered by how overdue they are relative to their interval, capped per day.

    Retention checks planned inside a weekly-maintenance session pass `weekly=True` and are not capped.
    """
    from . import views
    w = st.cfg["ranking"]["weights"]["overdue_review"]
    rows = [r for r in views.review_rows(st) if r["due"] <= st.today]
    rows.sort(key=lambda r: (-(r["overdue"] / max(r["interval"], 1)), r["competency"]))
    if not weekly:
        rows = rows[:st.review_cap]
    for r in rows:
        ratio = max(r["overdue"], 0) / max(r["interval"], 1)
        when = "due today" if r["overdue"] == 0 else f"overdue by {r['overdue']} day(s) on a {r['interval']}-day interval"
        add(r["competency"], "review", w * (1 + ratio), f"review {when}")


def _retry_and_assessment_terms(st, add):
    from . import schedule, unseal
    w = st.cfg["ranking"]["weights"]
    meta = unseal.exercise_meta(st.repo)
    for r in schedule.pending_retries(st.items, st.cfg, meta, unseal.abandoned_exercises(st)):
        if r["due"] <= st.today:
            what = "retry the failed exercise" if r["kind"] == "retry" else "an unseen variant after a failed exercise"
            add(r["competency"], "practice", w["retry_due"], f"{what} {r['exercise']} (due {r['due']})")
    cad = st.cfg["cadence"]
    start = derived.start_date(st)
    if start is None:
        return
    for sub, days, label in (("weekly", cad["weekly_assessment_days"], "weekly assessment"),
                             ("monthly", cad["monthly_assessment_days"], "monthly assessment")):
        last = [d.data.get("ended") or d.data.get("started") for d in st.docs
                if d.data.get("type") == "assessment" and d.data.get("subtype") == sub and d.data.get("status") == "completed"]
        ref = max(str(x)[:10] for x in last) if last else start.isoformat()
        age = (st.today - __import__("datetime").date.fromisoformat(ref)).days
        if age >= days:
            add_assess(st, add, w["assessment_due"], sub, f"{label} due ({age} days since {'the last one' if last else 'the baseline'})")


def add_assess(st, add, weight, sub, reason):
    add(f"assess:{sub}", "assess", weight, reason)


def recommend(st, n=5, extra_terms=None, db_up=None, weekly=False) -> list[Candidate]:
    cfg = st.cfg
    w = cfg["ranking"]["weights"]
    cat = st.cat.competencies
    bstat = derived.baseline_status(st)
    if bstat != "completed":
        verb = "Resume" if bstat == "in-progress" else "Start"
        return [Candidate(None, "assess", 100.0, [f"{verb} the baseline assessment (/assess baseline); nothing else is ranked until it is done"])]

    phases = open_phases(st)
    cur = max(phases) if phases else 1
    pw = cfg["ranking"].get("phase_weights", {}).get(cur, {}) or {}
    weaknesses = {}
    for wk in derived.open_weaknesses(st):
        weaknesses.setdefault(wk["competency"], []).append(wk)

    cands = {}

    def add(cid, activity, score, reason):
        key = (cid, activity)
        c = cands.get(key)
        if c is None:
            pseudo = cid.startswith("assess:")
            c = cands[key] = Candidate(None if pseudo else cid, activity, 0.0, [], track=None if pseudo else cat[cid]["track"])
            if pseudo:
                c.note = f"/assess {cid.split(':')[1]}"
        c.score += score
        c.reasons.append(reason)

    for cid, e in sorted(cat.items()):
        if e.get("retired"):
            continue
        in_open = e.get("phase") in phases
        g = st.gate_score(cid)
        est = latest_estimate(st, cid)
        verify = est is not None and est >= 3 and g < est
        has_ev = any(i.competency == cid for i in st.items if i.family == st.gate_family(cid))
        unlocked = prereqs_met(st, cid)
        for wk in weaknesses.get(cid, []):
            add(cid, "practice", w["open_weakness"] + w["reinforced_weakness_bonus"] * wk["reinforced"],
                f"open weakness {wk['id']}: {wk['description']}" + (f" (reinforced {wk['reinforced']}x)" if wk["reinforced"] else ""))
        if not in_open:
            continue
        if e.get("core") and g == 0 and not has_ev:
            if verify:
                add(cid, "verify", w["unassessed_core"], f"unassessed core competency; baseline estimate {est}")
            elif unlocked:
                add(cid, "teach", w["unassessed_core"], "unassessed core competency in an open phase")
        elif g < target_score(st, cid) and (unlocked or verify):
            if verify:
                add(cid, "verify", w["below_target"], f"score {g} is below the baseline estimate {est}")
            elif g >= 1:
                add(cid, "practice" if g >= 2 else "teach", w["below_target"],
                    f"score {g} is below the target {target_score(st, cid)}; prerequisites at {cfg['ranking']['prereq_min_score']}+")
    _review_terms(st, add, cands, weekly)
    if derived.mode(st) == "maintenance":
        from . import gates
        lapsed = gates.lapse_info(st)["lapsed"]
        for track, since in sorted(lapsed.items()):
            for cid in gates.core_of(st, track):
                thr = gates.threshold_of(cfg, track)
                if st.gate_score(cid) < thr or st.stale.get(cid):
                    add(cid, "practice", w.get("lapsed", 20), f"readiness lapsed on {track} since {since}: restore {cid}")
    _retry_and_assessment_terms(st, add)
    if extra_terms:
        extra_terms(st, add)

    out = []
    for (cid, act), c in cands.items():
        c.score *= pw.get(c.track, 1.0) if c.track else 1.0
        if pw.get(c.track):
            c.reasons.append(f"phase {cur} weighting x{pw[c.track]}")
        if cid and not cid.startswith("assess:") and act in ("verify", "practice", "review"):
            basis = latest_estimate(st, cid) if act == "verify" else st.gate_score(cid)
            c.difficulty, c.time_limit_min = difficulty_for(st, cid, basis or 0)
        out.append(c)
    # small balance term: tracks not touched recently
    last = {}
    for i in st.items:
        t = cat[i.competency]["track"]
        last[t] = max(last.get(t, ""), i.at or "")
    for c in out:
        t = last.get(c.track)
        days = 30 if not t else min((st.today - __import__("datetime").date.fromisoformat(t[:10])).days, 30)
        c.score += w["track_balance"] * days / 30.0
    if db_up is None:
        if any(c.competency and cat[c.competency].get("needs_db") for c in out):
            from . import db
            db_up = db.is_up()
        else:
            db_up = True       # nothing needs the database, so skip the connection attempt
    if not db_up:
        for c in out:
            if c.competency and cat[c.competency].get("needs_db") and c.activity in ("verify", "practice", "review"):
                c.available = False
                c.note = ("PostgreSQL is not running (`academy db up`, needs Docker). Alternatives that need no database: "
                          "query reasoning, reading an EXPLAIN plan from a supplied plan, or schema design.")
    out.sort(key=lambda c: (not c.available, *c.key()))
    return out[:n]
