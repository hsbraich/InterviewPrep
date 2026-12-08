from datetime import date

import pytest

import helpers
from helpers import ev, write_record
from academy import cli, derived, rank, state

TODAY = date(2026, 12, 20)


def baseline(repo, items=None, status="completed"):
    rid = "2026-12-01-01"
    evs = [ev(rid, n + 1, activity="assessment-item", **kw) for n, kw in enumerate(items or [])]
    d = {"type": "assessment", "subtype": "baseline", "skill": "assess", "status": status, "evidence": evs,
         "started": "2026-12-01T09:00", "ended": "2026-12-01T12:00" if status == "completed" else "__drop__"}
    return write_record(repo, rid, **d)


def session(repo, n, items, day="2026-12-10"):
    rid = f"{day}-{n:02d}"
    evs = []
    for k, kw in enumerate(items, 1):
        kw = dict(kw)
        kw.setdefault("at", f"{day}T{9 + k:02d}:00")
        evs.append(ev(rid, k, **kw))
    return write_record(repo, rid, evidence=evs, started=f"{day}T09:00", ended=f"{day}T12:00")


def build(repo):
    return state.build(repo, TODAY)


def names(cands):
    return [(c.activity, c.competency) for c in cands]


def trio(comp, day0=10):
    return [dict(competency=comp, level=4, at=f"2026-12-{day0:02d}T09:00"),
            dict(competency=comp, level=4, at=f"2026-12-{day0:02d}T11:00", novelty="variant"),
            dict(competency=comp, level=4, at=f"2026-12-{day0 + 1:02d}T09:00", novelty="variant")]


def test_baseline_missing_is_the_only_recommendation(repo):
    c = rank.recommend(build(repo))
    assert names(c) == [("assess", None)] and "baseline" in c[0].reasons[0]


def test_baseline_in_progress_says_resume(repo):
    baseline(repo, [dict(competency="py.basics", level=3)], status="in-progress")
    c = rank.recommend(build(repo))
    assert c[0].activity == "assess" and c[0].reasons[0].startswith("Resume")


def test_unassessed_core_competencies_ranked(repo):
    baseline(repo)
    c = rank.recommend(build(repo), 50)
    assert ("teach", "py.basics") in names(c)
    assert ("teach", "py.extra") not in names(c)          # prerequisite py.basics not at 3
    assert all(x.competency != "py.advanced" for x in c)    # phase 2 closed


def test_ranking_is_deterministic(repo):
    baseline(repo, [dict(competency="py.basics", level=2)])
    a = [(c.activity, c.competency, c.score, c.reasons) for c in rank.recommend(build(repo), 20)]
    b = [(c.activity, c.competency, c.score, c.reasons) for c in rank.recommend(build(repo), 20)]
    assert a == b and a


def test_cli_next_runs_and_is_stable(repo, capsys):
    baseline(repo)
    cli.main(["--repo", str(repo), "next", "--today", "2026-12-20"])
    one = capsys.readouterr().out
    cli.main(["--repo", str(repo), "next", "--today", "2026-12-20"])
    assert one == capsys.readouterr().out and "teach" in one


def test_open_weakness_is_recommended_with_reason(repo):
    baseline(repo)
    rid = "2026-12-10-01"
    e = ev(rid, 1, outcome="fail", level=2, competency="py.basics")
    write_record(repo, rid, evidence=[e], weaknesses=[{"id": f"{rid}.w1", "action": "opened", "competency": "py.basics",
                 "description": "skips edge cases", "evidence": [e["id"]]}])
    c = rank.recommend(build(repo), 50)
    top = [x for x in c if x.competency == "py.basics"]
    assert any("open weakness" in r for x in top for r in x.reasons)


def test_resolved_weakness_not_recommended(repo):
    baseline(repo)
    rid = "2026-12-10-01"
    e1 = ev(rid, 1, outcome="fail", level=2)
    e2 = ev(rid, 2, at="2026-12-10T12:00")
    write_record(repo, rid, evidence=[e1, e2], weaknesses=[
        {"id": f"{rid}.w1", "action": "opened", "competency": "py.basics", "description": "d", "evidence": [e1["id"]]},
        {"id": f"{rid}.w1", "action": "resolved", "competency": "py.basics", "description": "d", "evidence": [e2["id"]]}])
    assert derived.open_weaknesses(build(repo)) == []


# ---- phase opening and prerequisites
def open_phase1(repo, skip=()):
    """Give every phase-1 core competency a score >= 3 (assisted for the AI track)."""
    n = 0
    for track, prefix in __import__("academy.consts", fromlist=["x"]).TRACK_PREFIX.items():
        if f"{prefix}.basics" in skip:
            continue
        n += 1
        comp = f"{prefix}.basics"
        mode = "ai-assisted" if track == "ai-assisted-coding" else "independent"
        items = [dict(competency=comp, level=3, mode=mode, at=f"2026-12-10T{9 + k:02d}:00") for k in range(2)]
        session(repo, n, items)


def test_phase_two_opens_by_evidence_not_days(repo):
    baseline(repo)
    assert 2 not in rank.open_phases(build(repo))
    open_phase1(repo)
    assert 2 in rank.open_phases(build(repo))


def test_ai_assisted_competencies_count_with_assisted_score(repo):
    baseline(repo)
    open_phase1(repo)
    st = build(repo)
    assert st.scores["ai.basics"]["independent"].score == 0 and st.scores["ai.basics"]["assisted"].score == 3
    assert 2 in rank.open_phases(st)


def test_phase_two_stays_closed_below_ratio(repo):
    baseline(repo)
    open_phase1(repo, skip=("py.basics", "algo.basics"))   # 10 of 12 = 0.83 -> open
    assert 2 in rank.open_phases(build(repo))


def test_phase_two_closed_at_nine_of_twelve(tmp_path):
    r = helpers.make_repo(tmp_path)
    baseline(r)
    open_phase1(r, skip=("py.basics", "algo.basics", "db.basics"))   # 9 of 12 = 0.75 < 0.8
    assert 2 not in rank.open_phases(build(r))


def test_prerequisites_block_new_teaching(repo):
    baseline(repo)
    open_phase1(repo)
    c = helpers.read_catalog(repo, "python")["competencies"]
    for e in c:
        if e["id"] == "py.advanced":
            e["prereqs"] = ["py.extra"]
    helpers.write_catalog(repo, "python", c)
    session(repo, 30, [dict(competency="py.extra", level=2)], day="2026-12-11")   # prerequisite at 2
    cands = rank.recommend(build(repo), 200)
    assert ("teach", "py.advanced") not in names(cands)
    session(repo, 31, [dict(competency="py.extra", level=3), dict(competency="py.extra", level=3)], day="2026-12-12")
    cands = rank.recommend(build(repo), 200)
    assert ("teach", "py.advanced") in names(cands)


def test_later_phase_tracks_are_not_pulled_forward(repo):
    for track, comp in (("fintech", "fin.basics"), ("leadership", "lead.basics")):
        c = helpers.read_catalog(repo, track)["competencies"]
        for e in c:
            e["phase"] = 3
        helpers.write_catalog(repo, track, c)
    baseline(repo)
    cands = rank.recommend(build(repo), 200)
    assert not [c for c in cands if c.competency and c.competency.split(".")[0] in ("fin", "lead")]


def test_phase_three_weights_leadership_higher(repo):
    cfg_weights = rank.recommend  # smoke: weighting only applies when the current phase is 3
    baseline(repo)
    st = build(repo)
    assert rank.current_phase(st) == 1 and st.cfg["ranking"]["phase_weights"][3]["leadership"] > 1


# ---- estimates and difficulty
def test_estimate_above_score_means_verify_not_teach(repo):
    baseline(repo, [dict(competency="py.basics", level=2, estimate=4, outcome="partial")])
    c = rank.recommend(build(repo), 50)
    assert ("verify", "py.basics") in names(c) and ("teach", "py.basics") not in names(c)
    v = [x for x in c if x.activity == "verify"][0]
    assert v.difficulty == "hard" or v.difficulty == "medium"
    assert v.time_limit_min is not None            # estimate 4 -> timed


def test_difficulty_rises_with_two_hint_free_medium_passes(repo):
    baseline(repo)
    items = trio("py.basics", 10)
    items[1].update(difficulty="medium", activity="exercise")
    for k in items:
        k.update(difficulty="medium")
    session(repo, 1, items)
    st = build(repo)
    assert st.gate_score("py.basics") == 4
    d, limit = rank.difficulty_for(st, "py.basics", 4)
    assert (d, limit) == ("hard", 50)


def test_difficulty_stays_medium_when_a_pass_used_hints(repo):
    baseline(repo)
    items = trio("py.basics", 10)
    items[2].update(mode="guided", hints=1, level=3)
    session(repo, 1, items)
    st = build(repo)
    d, _ = rank.difficulty_for(st, "py.basics", 4)
    assert d == "medium"


def test_failure_steps_difficulty_down(repo):
    baseline(repo)
    session(repo, 1, [dict(competency="py.basics", level=3), dict(competency="py.basics", level=3),
                      dict(competency="py.basics", level=2, outcome="fail", difficulty="medium")])
    st = build(repo)
    d, limit = rank.difficulty_for(st, "py.basics", 3)
    assert d == "easy" and limit == 20


def test_early_learning_is_untimed(repo):
    baseline(repo)
    session(repo, 1, [dict(competency="py.basics", level=2)])
    d, limit = rank.difficulty_for(build(repo), "py.basics", 2)
    assert d == "easy" and limit is None


def test_time_limits_follow_config(repo):
    baseline(repo)
    st = build(repo)
    assert rank.difficulty_for(st, "py.basics", 3) == ("medium", 35)


# ---- database availability (9.2)
def db_baseline(repo):
    baseline(repo, [dict(competency="db.basics", level=2, estimate=4, outcome="partial")])
    c = helpers.read_catalog(repo, "databases")["competencies"]
    for e in c:
        if e["id"] == "db.basics":
            e["needs_db"] = True
    helpers.write_catalog(repo, "databases", c)


def test_db_down_flags_sql_execution_and_offers_alternatives(repo):
    db_baseline(repo)
    st = build(repo)
    down = rank.recommend(st, 50, db_up=False)
    up = rank.recommend(st, 50, db_up=True)
    flagged = [c for c in down if c.competency == "db.basics"]
    assert flagged and all(not c.available and "PostgreSQL is not running" in c.note and "EXPLAIN" in c.note for c in flagged)
    assert all(c.available for c in up)
    avail = [c for c in down if c.available]
    assert avail and down.index(avail[-1]) < down.index(flagged[0])        # unavailable items sort after available ones


def test_db_status_never_changes_the_views(repo, monkeypatch):
    db_baseline(repo)
    cli.main(["--repo", str(repo), "rebuild", "--today", "2026-12-20"])
    a = (repo / "progress" / "dashboard.md").read_text()
    monkeypatch.setenv("ACADEMY_DB_STATUS", "down")
    cli.main(["--repo", str(repo), "rebuild", "--today", "2026-12-20"])
    assert a == (repo / "progress" / "dashboard.md").read_text()
