"""Readiness gates (design D11): per-track criteria, communication, final loop, lapse and restoration."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from . import consts, derived, evidence, schedule, scoring, verdict

DEFAULT_RELATED = {
    "python": ["coding", "practical"], "algorithms": ["coding"], "databases": ["practical", "system-design"],
    "backend": ["practical", "system-design"], "distributed-systems": ["system-design"],
    "system-design": ["system-design"], "practical-engineering": ["practical"], "fintech": ["practical", "system-design"],
    "infrastructure": ["system-design"], "pair-programming": ["pair"], "ai-assisted-coding": ["agentic"],
    "leadership": ["behavioral"],
}


@dataclass
class Criterion:
    name: str
    met: bool
    detail: str
    evidence: list = field(default_factory=list)


@dataclass
class TrackGate:
    track: str
    tier: str
    threshold: int
    target: int
    family: str
    criteria: list = field(default_factory=list)

    @property
    def met(self) -> bool:
        return all(c.met for c in self.criteria)


def tier_of(cfg, track) -> str:
    return "A" if track in cfg["catalog"]["tier_a"] else "B"


def threshold_of(cfg, track) -> int:
    g = cfg["gates"]
    return g["tier_a_threshold"] if tier_of(cfg, track) == "A" else g["tier_b_threshold"]


def core_of(st, track):
    return sorted(cid for cid, e in st.cat.competencies.items()
                  if e["track"] == track and e.get("core") and not e.get("retired"))


def _stale_label(st) -> str:
    return "stale (backlog)" if st.backlog else "stale"


def core_criterion(st, track) -> Criterion:
    thr, fam = threshold_of(st.cfg, track), evidence.gate_family(track)
    bad, ok = [], []
    for cid in core_of(st, track):
        sc = st.scores[cid][fam]
        if sc.score < thr:
            bad.append(f"{cid} at {sc.score} (needs {thr})")
        elif st.stale.get(cid):
            bad.append(f"{cid} {_stale_label(st)}")
        else:
            ok.append(cid)
    ev = [i for cid in core_of(st, track) for i in st.scores[cid][fam].supporting]
    if bad:
        return Criterion("core competencies", False, "; ".join(bad), ev)
    return Criterion("core competencies", True, f"{len(ok)} core competencies at {thr}+ and fresh", ev)


def qualifying_items(st, track):
    """Hint-free, passing, non-capped items at threshold in the track's gate family, within the repetition window."""
    cfg = st.cfg["gates"]
    thr, fam = threshold_of(st.cfg, track), evidence.gate_family(track)
    core = set(core_of(st, track))
    out = []
    for i in st.items:
        if i.competency not in core or i.family != fam or not i.at:
            continue
        if i.outcome != "pass" or i.level < thr or not scoring.is_hint_free(i) or scoring.is_capped_pass(i):
            continue
        if 0 <= (st.today - i.day).days <= cfg["repetition"]["within_days"]:
            out.append(i)
    return out


def repetition_criterion(st, track) -> Criterion:
    rep = st.cfg["gates"]["repetition"]
    q = qualifying_items(st, track)
    span = (max(i.day for i in q) - min(i.day for i in q)).days if q else 0
    fam = "ai-assisted" if evidence.gate_family(track) == "assisted" else "hint-free independent"
    detail = (f"{len(q)} qualifying {fam} items (needs {rep['items']}), spanning {span} days "
              f"(needs {rep['span_days']}), within the last {rep['within_days']} days")
    met = len(q) >= rep["items"] and span >= rep["span_days"]
    if len(q) >= rep["items"] and span < rep["span_days"]:
        detail += ": time-span criterion unmet"
    return Criterion("repetition", met, detail, [i.id for i in q])


def algorithms_criteria(st) -> list[Criterion]:
    a = st.cfg["gates"]["algorithms"]
    alg = [i for i in st.items if st.cat.competencies[i.competency]["track"] == "algorithms" and i.family == "independent"]
    med = [i for i in alg if i.difficulty == "medium" and i.novelty == "unseen" and i.timed and i.mode == "independent"]
    last = med[-a["recent_attempts"]:]
    passes = sum(1 for i in last if i.outcome == "pass")
    c1 = Criterion("medium pass rate", passes >= a["min_pass"] and len(last) >= a["recent_attempts"],
                   f"{passes}/{len(last)} against the required {a['min_pass']}/{a['recent_attempts']} "
                   "(unseen, independent, timed medium attempts)", [i.id for i in last])
    hard = [i for i in alg if i.difficulty == "hard" and i.level >= a["hard_min_level"] and i.at
            and 0 <= (st.today - i.day).days <= a["hard_within_days"]]
    c2 = Criterion("hard attempts", len(hard) >= a["hard_attempts"],
                   f"{len(hard)} hard attempts at level {a['hard_min_level']}+ in the last {a['hard_within_days']} days "
                   f"(needs {a['hard_attempts']})", [i.id for i in hard])
    return [c1, c2]


def track_gate(st, track) -> TrackGate:
    cfg = st.cfg
    g = TrackGate(track, tier_of(cfg, track), threshold_of(cfg, track), cfg["gates"]["tier_b_target"] if tier_of(cfg, track) == "B" else threshold_of(cfg, track),
                  evidence.gate_family(track))
    g.criteria = [core_criterion(st, track), repetition_criterion(st, track)]
    if track == "algorithms":
        g.criteria += algorithms_criteria(st)
    return g


def communication_criterion(st) -> Criterion:
    c = st.cfg["gates"]["communication"]
    rated = [i for i in st.items if i.mode == "independent" and isinstance(i.dims.get("communication"), (int, float))]
    last = rated[-c["recent_items"]:]
    mean = sum(i.dims["communication"] for i in last) / len(last) if last else 0.0
    met = len(last) >= c["recent_items"] and mean >= c["min_mean"]
    detail = f"mean {mean:.2f} over {len(last)}/{c['recent_items']} rated independent items (needs {c['min_mean']:.1f})"
    return Criterion("communication", met, detail, [i.id for i in last])


def mocks_of(st):
    return [d.data for d in st.docs if d.data.get("type") == "mock-interview"]


def final_loops(st):
    return sorted((d.data for d in st.docs if d.data.get("type") == "assessment" and d.data.get("subtype") == "final"),
                  key=lambda d: str(d.get("started")))


def final_loop_status(st) -> Criterion:
    passed = derived.passed_final(st)
    if passed is not None:
        return Criterion("final mock loop", True, f"passed in {passed.data['id']}", [])
    loops = [d for d in final_loops(st) if d.get("status") == "in-progress"]
    if not loops:
        return Criterion("final mock loop", False, "not started", [])
    loop = loops[-1]
    probs = verdict.loop_problems(loop["id"], loop["started"], mocks_of(st), st.cfg)
    return Criterion("final mock loop", not probs, f"{loop['id']}: " + ("; ".join(probs) if probs else "all required mocks passed"), [])


@dataclass
class Report:
    status: str
    tracks: list
    communication: Criterion
    final: Criterion
    lapsed: dict = field(default_factory=dict)
    backlog: bool = False

    @property
    def non_mock_met(self) -> bool:
        return self.communication.met and all(t.met for t in self.tracks)


def evaluate(st) -> Report:
    tracks = [track_gate(st, t) for t in consts.TRACKS]
    comm = communication_criterion(st)
    final = final_loop_status(st)
    lapse = lapse_info(st)
    status = lapse["status"] if derived.mode(st) == "maintenance" else "not-ready"
    return Report(status, tracks, comm, final, lapse.get("lapsed", {}), st.backlog)


# ---- retention form, lapse and restoration
def retention_failures(st) -> dict:
    """{track: [reasons]} for tracks where a core competency is below threshold or stale."""
    out = {}
    for track in consts.TRACKS:
        c = core_criterion(st, track)
        if not c.met:
            out[track] = c.detail
    return out


def related_mock_passed(st, track, since: date) -> bool:
    related = st.cfg["gates"].get("related_formats", DEFAULT_RELATED).get(track, DEFAULT_RELATED.get(track, []))
    for m in mocks_of(st):
        if m.get("status") != "completed" or m.get("format") not in related:
            continue
        if datetime.fromisoformat(str(m["started"])).date() < since:
            continue
        slot = verdict.slot_of(m)
        if verdict.meets(m.get("verdict"), verdict.slot_bar(slot, st.cfg)):
            return True
    return False


def _day_state(st, base, day):
    """`base` evaluated on `day` without recomputing scores (no new evidence that day)."""
    s = dataclasses.replace(base, today=day)
    s.stale = {cid: schedule.staleness(s.gate_score(cid), s.reviews.get(cid), day, s.cfg) for cid in s.scores}
    return s


def lapse_info(st) -> dict:
    """Walk from the passed final to today: {'status': ready|lapsed|not-ready, 'lapsed': {track: since-date}}."""
    cached = st.__dict__.get("_lapse")
    if cached is not None:
        return cached
    from . import state as state_mod
    final = derived.passed_final(st)
    if final is None:
        res = {"status": "not-ready", "lapsed": {}}
    else:
        t0 = datetime.fromisoformat(str(final.data["ended"])).date()
        ev_days = {i.day for i in st.items if i.at and i.day >= t0}
        ev_days |= {datetime.fromisoformat(str(m["started"])).date() for m in mocks_of(st)}
        lapsed: dict = {}
        base, day = None, t0
        while day <= st.today:
            if base is None or day in ev_days:
                base = state_mod.as_of(st, day)
                s, new_ev = base, True
            else:
                s, new_ev = _day_state(st, base, day), False
            fails = retention_failures(s)
            for t in fails:
                lapsed.setdefault(t, day)
            if new_ev:
                for t in list(lapsed):
                    if t not in fails and track_gate(s, t).met and related_mock_passed(s, t, lapsed[t]):
                        del lapsed[t]
            day += timedelta(days=1)
        res = {"status": "lapsed" if lapsed else "ready", "lapsed": lapsed}
    st.__dict__["_lapse"] = res
    return res


def lapsed_competencies(st) -> list[str]:
    if derived.mode(st) != "maintenance":
        return []
    out = []
    for t in lapse_info(st)["lapsed"]:
        out += core_of(st, t)
    return out


# ---- rendering
def render(rep: Report, today) -> str:
    out = [f"Readiness: {'READY' if rep.status == 'ready' else rep.status.upper().replace('-', ' ')}"
           + ("" if rep.status != "not-ready" else " (a passed final assessment is required; partial readiness is not readiness)")]
    if rep.backlog:
        out.append("Review backlog is active: stale competencies are marked stale (backlog).")
    for t in rep.tracks:
        tgt = f", target {t.target}" if t.tier == "B" else ""
        since = f" LAPSED since {rep.lapsed[t.track]}" if t.track in rep.lapsed else ""
        out.append(f"\n{t.track} (tier {t.tier}, threshold {t.threshold}{tgt}, {t.family}): {'met' if t.met else 'UNMET'}{since}")
        for c in t.criteria:
            out.append(f"  [{'x' if c.met else ' '}] {c.name}: {c.detail}")
    out.append(f"\nCommunication: {'met' if rep.communication.met else 'UNMET'}: {rep.communication.detail}")
    out.append(f"Final mock loop: {'met' if rep.final.met else 'UNMET'}: {rep.final.detail}")
    return "\n".join(out)


def to_json(rep: Report) -> dict:
    def c(x):
        return dataclasses.asdict(x)
    return {"status": rep.status, "backlog": rep.backlog,
            "tracks": {t.track: {"tier": t.tier, "met": t.met, "criteria": [c(x) for x in t.criteria]} for t in rep.tracks},
            "communication": c(rep.communication), "final": c(rep.final),
            "lapsed": {k: v.isoformat() for k, v in rep.lapsed.items()}}


# ---- final mock loop (`assess final`)
def open_loop(st):
    loops = [d for d in final_loops(st) if d.get("status") == "in-progress"]
    return loops[-1] if loops else None


def unmet_non_mock(st) -> list[str]:
    """Every unmet non-mock criterion, worded for the refusal message."""
    out = []
    for t in (track_gate(st, tr) for tr in consts.TRACKS):
        out += [f"{t.track}: {c.name}: {c.detail}" for c in t.criteria if not c.met]
    c = communication_criterion(st)
    if not c.met:
        out.append(f"communication: {c.detail}")
    return out


def _mock_day(m) -> date:
    return datetime.fromisoformat(str(m["started"])).date()


def final_status(st) -> dict:
    """State of the loop: per-slot status, pause on a failing non-mock criterion, whether it can close."""
    g = st.cfg["gates"]
    loop = open_loop(st)
    passed = derived.passed_final(st)
    out = {"state": "passed" if passed else ("in-progress" if loop else "none"),
           "loop": (loop or {}).get("id"), "slots": {}, "paused": False, "unmet": [], "can_close": False,
           "window_days": g["final_window_days"]}
    if passed:
        out["loop"] = passed.data["id"]
        return out
    if not loop:
        return out
    counted = sorted((m for m in mocks_of(st) if m.get("final_loop") == loop["id"] and m.get("status") == "completed"
                      and str(m.get("started")) > str(loop["started"])), key=lambda m: str(m["started"]))
    for slot in verdict.REQUIRED_SLOTS:
        bar = verdict.slot_bar(slot, st.cfg)
        mine = [m for m in counted if verdict.slot_of(m) == slot]
        wins = [m for m in mine if verdict.meets(m.get("verdict"), bar)]
        info = {"status": "missing", "bar": bar, "mock": None, "verdict": None, "date": None, "retake_on": None}
        if wins:
            m = wins[-1]
            age = (st.today - _mock_day(m)).days
            info.update(status="passed" if age <= g["final_window_days"] else "expired", mock=m["id"],
                        verdict=m["verdict"], date=_mock_day(m).isoformat())
        elif mine:
            m = mine[-1]
            info.update(status="failed", mock=m["id"], verdict=m["verdict"], date=_mock_day(m).isoformat(),
                        retake_on=(_mock_day(m) + timedelta(days=g["final_retake_gap_days"])).isoformat())
        out["slots"][slot] = info
    out["unmet"] = unmet_non_mock(st)
    out["paused"] = bool(out["unmet"])
    out["can_close"] = not out["paused"] and not verdict.loop_problems(loop["id"], loop["started"], mocks_of(st), st.cfg)
    out["counted"] = [m["id"] for m in counted]
    return out


def mock_slot(fmt, difficulty):
    return f"coding-{difficulty}" if fmt == "coding" else fmt


def check_can_start_mock(st, loop_id, fmt, difficulty):
    """Raise AcademyError unless a final-loop mock of this format may start now."""
    from .errors import AcademyError
    loop = open_loop(st)
    if loop is None or loop["id"] != loop_id:
        raise AcademyError(f"'{loop_id}' is not the in-progress final loop")
    if fmt == "coding" and difficulty not in ("medium", "hard"):
        raise AcademyError("a final coding mock needs --difficulty medium or hard")
    fs = final_status(st)
    if fs["paused"]:
        raise AcademyError("the final loop is paused: fix these criteria first:\n  " + "\n  ".join(fs["unmet"]))
    slot = mock_slot(fmt, difficulty)
    info = fs["slots"][slot]
    if info["status"] == "passed":
        raise AcademyError(f"'{slot}' already passed ({info['mock']}, {info['verdict']}) and is still inside the window")
    if info["status"] == "failed" and st.today.isoformat() < info["retake_on"]:
        raise AcademyError(f"'{slot}' failed on {info['date']}: retake allowed from {info['retake_on']}; return to training first")


def render_final(fs: dict) -> str:
    if fs["state"] == "none":
        return "No final loop. Start one with `academy final start` once every non-mock criterion is met."
    if fs["state"] == "passed":
        return f"Final loop {fs['loop']} passed: readiness declared."
    out = [f"Final loop {fs['loop']} in progress (window {fs['window_days']} days)"
           + (" - PAUSED until the criteria below pass again" if fs["paused"] else "")]
    for slot, i in fs["slots"].items():
        extra = f" ({i['mock']}: {i['verdict']}, {i['date']})" if i["mock"] else ""
        if i["status"] == "failed":
            extra += f"; retake from {i['retake_on']}"
        out.append(f"  {slot}: {i['status']} (bar {i['bar']}){extra}")
    out += [f"  unmet: {u}" for u in fs["unmet"]]
    out.append("Can close as passed." if fs["can_close"] else "Cannot close as passed yet.")
    return "\n".join(out)


def start_final(repo, st, now=None):
    from . import records
    from .errors import AcademyError
    if derived.passed_final(st) is not None:
        raise AcademyError("a final assessment has already passed; readiness after a lapse is restored through the lapsed track's gate and a related mock")
    loop = open_loop(st)
    if loop is not None:
        raise AcademyError(f"final loop {loop['id']} is already in progress: resume it")
    unmet = unmet_non_mock(st)
    if unmet:
        raise AcademyError("the final assessment cannot start; unmet criteria:\n  " + "\n  ".join(unmet))
    return records.new_record(repo, "assessment", subtype="final", now=now)


def close_final(repo, st, abandon=False):
    from . import frontmatter, store
    from .errors import AcademyError
    loop = open_loop(st)
    if loop is None:
        raise AcademyError("no final loop is in progress")
    fs = final_status(st)
    if not abandon and not fs["can_close"]:
        why = fs["unmet"] or verdict.loop_problems(loop["id"], loop["started"], mocks_of(st), st.cfg)
        raise AcademyError("the loop cannot close as passed:\n  " + "\n  ".join(why))
    doc = next(d for d in st.docs if d.data.get("id") == loop["id"])
    data, body = frontmatter.load(doc.path)
    data["status"] = "completed"
    data["result"] = "abandoned" if abandon else "passed"
    data["mocks"] = fs.get("counted", [])
    frontmatter.write(doc.path, data, body)
    return doc.path


# ---- score deltas for the monthly assessment
def track_deltas(st, since: date | None = None) -> dict:
    """Per-track gate-family mean and min now versus as of `since` (default: the latest completed monthly's start)."""
    from . import state as state_mod
    if since is None:
        months = [d for d in st.docs if d.data.get("type") == "assessment" and d.data.get("subtype") == "monthly"
                  and d.data.get("status") == "completed"]
        if not months:
            return {"since": None, "tracks": {}}
        since = max(datetime.fromisoformat(str(d.data["started"])).date() for d in months)
        since -= timedelta(days=1)          # the monthly's own items are part of "now", so compare to just before it
    before = scoring.track_summary(state_mod.as_of(st, since).scores, st.cat)
    now = scoring.track_summary(st.scores, st.cat)
    return {"since": since.isoformat(),
            "tracks": {t: {"mean_before": before[t]["mean"], "mean_now": now[t]["mean"],
                           "delta": round(now[t]["mean"] - before[t]["mean"], 2)} for t in now}}
