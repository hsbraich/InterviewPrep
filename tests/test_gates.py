"""Readiness gates (D11): met/unmet per criterion, burst-only evidence, lapse and restoration. Synthetic fixtures only."""
import copy
from datetime import date, timedelta

import pytest

import helpers
from helpers import ev, good_ratings, mock, write_record
from academy import brief, cli, config, consts, derived, gates, rank, state

TODAY = date(2026, 12, 8)
CORE = {"python": ["py.basics", "py.advanced"], **{t: [f"{p}.basics"] for t, p in consts.TRACK_PREFIX.items() if t != "python"}}
ALL_CORE = [c for v in CORE.values() for c in v]


def sub(tmp_path, name):
    d = tmp_path / name
    d.mkdir()
    return d


def track_of(cid):
    return next(t for t, v in CORE.items() if cid in v)


def item(rid, n, cid, day, level=4, **kw):
    mode = "ai-assisted" if track_of(cid) == "ai-assisted-coding" else "independent"
    d = dict(competency=cid, level=level, at=f"{day.isoformat()}T10:00", activity="exercise", mode=mode,
             dimensions={"communication": 4})
    d.update(kw)
    return ev(rid, n, **d)


def day_record(repo, day, comps, level=4, rid=None, **kw):
    rid = rid or f"{day.isoformat()}-01"
    evs = [item(rid, i + 1, c, day, level=(level.get(c, 4) if isinstance(level, dict) else level)) for i, c in enumerate(comps)]
    write_record(repo, rid, started=f"{day.isoformat()}T09:00", ended=f"{day.isoformat()}T11:00", evidence=evs, **kw)


def baseline(repo):
    write_record(repo, "2026-10-01-01", type="assessment", subtype="baseline", skill="assess",
                 started="2026-10-01T09:00", ended="2026-10-01T12:00", evidence=[])


def ready_learner(tmp_path, offsets=(-30, -16, -2), comps=None):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for n, off in enumerate(offsets):
        day_record(repo, TODAY + timedelta(days=off), comps or ALL_CORE)
    return repo


def algo_attempts(repo, passes, total=10, hard=3, start=-40):
    for k in range(total):
        day = TODAY + timedelta(days=start + k)
        rid = f"{day.isoformat()}-02"
        out = "pass" if k >= total - passes else "fail"
        # the last `passes` attempts pass; level is capped at 2 on fail
        write_record(repo, rid, started=f"{day.isoformat()}T12:00", ended=f"{day.isoformat()}T13:00",
                     evidence=[item(rid, 1, "algo.basics", day, level=4 if out == "pass" else 2, outcome=out, timed=True)])
    for k in range(hard):
        day = TODAY + timedelta(days=-10 + k)
        rid = f"{day.isoformat()}-03"
        write_record(repo, rid, started=f"{day.isoformat()}T12:00", ended=f"{day.isoformat()}T13:00",
                     evidence=[item(rid, 1, "algo.basics", day, level=3, difficulty="hard")])


def full_ready(tmp_path):
    repo = ready_learner(tmp_path)
    algo_attempts(repo, 8)
    return repo


def crit(rep, track, name):
    t = next(t for t in rep.tracks if t.track == track)
    return next(c for c in t.criteria if c.name == name)


def report(repo, today=TODAY):
    return gates.evaluate(state.build(repo, today))


def test_fresh_learner_is_not_ready(tmp_path):
    rep = report(helpers.make_repo(tmp_path))
    assert rep.status == "not-ready"
    assert len(rep.tracks) == 12 and not any(t.met for t in rep.tracks)
    assert "NOT READY" in gates.render(rep, TODAY)


def test_all_non_mock_criteria_met_still_not_ready_without_final(tmp_path):
    rep = report(full_ready(tmp_path))
    assert all(t.met for t in rep.tracks), [(t.track, [c.detail for c in t.criteria if not c.met]) for t in rep.tracks if not t.met]
    assert rep.communication.met and rep.non_mock_met
    assert rep.status == "not-ready" and not rep.final.met


def test_tier_a_competency_below_threshold_names_it(tmp_path):
    repo2 = helpers.make_repo(tmp_path)
    baseline(repo2)
    for off in (-30, -16, -2):
        day_record(repo2, TODAY + timedelta(days=off), ALL_CORE, level={"db.basics": 3})
    rep = report(repo2)
    c = crit(rep, "databases", "core competencies")
    assert not c.met and "db.basics at 3" in c.detail


def test_tier_b_uses_threshold_three_with_target_four(tmp_path):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for off in (-30, -16, -2):
        day_record(repo, TODAY + timedelta(days=off), ALL_CORE, level=3)
    rep = report(repo)
    t = next(t for t in rep.tracks if t.track == "leadership")
    assert t.threshold == 3 and t.target == 4 and t.met
    assert "target 4" in gates.render(rep, TODAY)


def test_burst_of_successes_fails_time_span(tmp_path):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for off in (-3, -2, -1):
        day_record(repo, TODAY + timedelta(days=off), ALL_CORE)
    c = crit(report(repo), "databases", "repetition")
    assert not c.met and "time-span" in c.detail


def test_items_older_than_sixty_days_do_not_count_for_repetition(tmp_path):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for off in (-100, -90, -80):
        day_record(repo, TODAY + timedelta(days=off), ALL_CORE)
    c = crit(report(repo), "databases", "repetition")
    assert not c.met and "0 qualifying" in c.detail


def test_guided_and_hinted_items_do_not_qualify(tmp_path):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for n, off in enumerate((-30, -16, -2)):
        day = TODAY + timedelta(days=off)
        rid = f"{day.isoformat()}-01"
        write_record(repo, rid, started=f"{day.isoformat()}T09:00", ended=f"{day.isoformat()}T11:00",
                     evidence=[item(rid, 1, "db.basics", day, level=3, mode="guided", hints=1)])
    assert crit(report(repo), "databases", "repetition").evidence == []


def test_ai_track_uses_assisted_evidence(tmp_path):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for off in (-30, -16, -2):
        day_record(repo, TODAY + timedelta(days=off), ["ai.basics"], level=3)
    rep = report(repo)
    c = crit(rep, "ai-assisted-coding", "repetition")
    assert c.met and len(c.evidence) == 3
    # independent evidence on the same track does not count
    repo2 = helpers.make_repo(sub(tmp_path, "y"))
    baseline(repo2)
    for off in (-30, -16, -2):
        day = TODAY + timedelta(days=off)
        rid = f"{day.isoformat()}-01"
        write_record(repo2, rid, started=f"{day.isoformat()}T09:00", ended=f"{day.isoformat()}T11:00",
                     evidence=[item(rid, 1, "ai.basics", day, level=3, mode="independent")])
    assert not crit(report(repo2), "ai-assisted-coding", "repetition").met


def test_algorithms_medium_pass_rate_reports_ratio(tmp_path):
    repo = ready_learner(tmp_path)
    algo_attempts(repo, 6)
    rep = report(repo)
    c = crit(rep, "algorithms", "medium pass rate")
    assert not c.met and "6/10 against the required 7/10" in c.detail
    assert not next(t for t in rep.tracks if t.track == "algorithms").met


def test_algorithms_needs_three_recent_hard_attempts(tmp_path):
    repo = ready_learner(tmp_path)
    algo_attempts(repo, 8, hard=2)
    c = crit(report(repo), "algorithms", "hard attempts")
    assert not c.met and c.detail.startswith("2 hard")


def test_communication_below_threshold(tmp_path):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for k in range(15):
        day = TODAY + timedelta(days=-30 + k)
        rid = f"{day.isoformat()}-01"
        write_record(repo, rid, started=f"{day.isoformat()}T09:00", ended=f"{day.isoformat()}T11:00",
                     evidence=[item(rid, 1, "py.basics", day, dimensions={"communication": 4 if k % 5 else 3})])
    rep = report(repo)
    assert rep.communication.met is False and "3.80" in rep.communication.detail
    repo2 = helpers.make_repo(sub(tmp_path, "z"))
    baseline(repo2)
    for k in range(15):
        day = TODAY + timedelta(days=-30 + k)
        rid = f"{day.isoformat()}-01"
        write_record(repo2, rid, started=f"{day.isoformat()}T09:00", ended=f"{day.isoformat()}T11:00",
                     evidence=[item(rid, 1, "py.basics", day, dimensions={"communication": 4})])
    assert report(repo2).communication.met


def test_communication_ignores_guided_items(tmp_path):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for k in range(15):
        day = TODAY + timedelta(days=-30 + k)
        rid = f"{day.isoformat()}-01"
        write_record(repo, rid, started=f"{day.isoformat()}T09:00", ended=f"{day.isoformat()}T11:00",
                     evidence=[item(rid, 1, "py.basics", day, mode="guided", hints=1, dimensions={"communication": 5})])
    assert report(repo).communication.evidence == []


def test_stale_during_backlog_is_marked(tmp_path):
    st = state.build(full_ready(tmp_path), TODAY)
    st.stale["db.basics"] = True
    st.backlog = True
    c = gates.core_criterion(st, "databases")
    assert not c.met and "db.basics stale (backlog)" in c.detail
    st.backlog = False
    assert "db.basics stale" in gates.core_criterion(st, "databases").detail
    assert "(backlog)" not in gates.core_criterion(st, "databases").detail


def test_in_progress_final_loop_reports_missing_formats(tmp_path):
    repo = full_ready(tmp_path)
    write_record(repo, "2026-12-05-01", type="assessment", subtype="final", skill="assess", status="in-progress",
                 started="2026-12-05T09:00", ended="__drop__", evidence=[], mocks=[])
    c = report(repo).final
    assert not c.met and "no passing mock for 'system-design'" in c.detail


def make_final(repo, ended="2026-12-01T18:00"):
    fid = "2026-11-20-05"
    write_record(repo, fid, type="assessment", subtype="final", skill="assess", started="2026-11-20T09:00",
                 ended=ended, result="passed", evidence=[], mocks=[])
    return fid


def ready_after_final(tmp_path):
    repo = ready_learner(tmp_path, offsets=(-40, -26, -12))
    algo_attempts(repo, 8, start=-50)
    make_final(repo)
    return repo


def test_passed_final_makes_ready_and_maintenance(tmp_path):
    repo = ready_after_final(tmp_path)
    st = state.build(repo, TODAY)
    assert derived.mode(st) == "maintenance"
    assert derived.readiness_status(st) == "ready"
    assert gates.evaluate(st).final.met


def test_regression_after_readiness_lapses_and_tops_recommendations(tmp_path):
    repo = ready_after_final(tmp_path)
    rid = "2026-12-03-01"
    write_record(repo, rid, started="2026-12-03T09:00", ended="2026-12-03T10:00",
                 evidence=[item(rid, 1, "db.basics", date(2026, 12, 3), level=2, activity="retention-check")])
    st = state.build(repo, TODAY)
    assert st.gate_score("db.basics") == 3
    assert derived.readiness_status(st) == "lapsed"
    assert "databases" in gates.lapse_info(st)["lapsed"]
    top = rank.recommend(st, 1)[0]
    assert top.competency == "db.basics"
    assert any("lapsed" in r for r in top.reasons)
    assert "READINESS LAPSED" in brief.brief(repo, TODAY)


def test_lapse_visible_without_a_save(tmp_path):
    """An overdue review beyond the grace period lapses readiness with no new evidence at all."""
    repo = ready_after_final(tmp_path)
    assert derived.readiness_status(state.build(repo, TODAY)) in ("ready", "lapsed")
    late = state.build(repo, TODAY + timedelta(days=200))
    assert derived.readiness_status(late) == "lapsed"


def test_aging_evidence_alone_does_not_lapse(tmp_path):
    repo = ready_after_final(tmp_path)
    cfg = config.load(repo)
    cfg["scheduling"]["sr_ladder_days"] = [400] * 7
    st = state.build(repo, TODAY + timedelta(days=100), cfg=cfg)
    assert not gates.qualifying_items(st, "databases")      # evidence now older than 60 days
    assert derived.readiness_status(st) == "ready"


def lapse_db(repo):
    rid = "2026-12-03-01"
    write_record(repo, rid, started="2026-12-03T09:00", ended="2026-12-03T10:00",
                 evidence=[item(rid, 1, "db.basics", date(2026, 12, 3), level=2, activity="retention-check")])


def recover_db(repo):
    for d in (4, 5, 6):
        day = date(2026, 12, d)
        rid = f"{day.isoformat()}-02"
        write_record(repo, rid, started=f"{day.isoformat()}T09:00", ended=f"{day.isoformat()}T10:00",
                     evidence=[item(rid, 1, "db.basics", day, level=4)])


def test_gate_pass_alone_does_not_restore(tmp_path):
    repo = ready_after_final(tmp_path)
    lapse_db(repo)
    recover_db(repo)
    st = state.build(repo, TODAY)
    assert gates.track_gate(st, "databases").met
    assert derived.readiness_status(st) == "lapsed"


def test_gate_pass_plus_related_mock_restores(tmp_path):
    repo = ready_after_final(tmp_path)
    lapse_db(repo)
    recover_db(repo)
    mock(repo, "2026-12-07-01", "practical", good_ratings("practical"), "hire", started="2026-12-07T10:00",
         ended="2026-12-07T11:00")
    assert derived.readiness_status(state.build(repo, TODAY)) == "ready"


def test_mock_before_the_lapse_does_not_restore(tmp_path):
    repo = ready_after_final(tmp_path)
    mock(repo, "2026-12-02-01", "practical", good_ratings("practical"), "hire", started="2026-12-02T10:00",
         ended="2026-12-02T11:00")
    lapse_db(repo)
    recover_db(repo)
    assert derived.readiness_status(state.build(repo, TODAY)) == "lapsed"


def test_gates_cli_text_and_json(tmp_path, capsys):
    repo = full_ready(tmp_path)
    assert cli.main(["--repo", str(repo), "gates", "--today", "2026-12-08"]) == 0
    assert "Readiness: NOT READY" in capsys.readouterr().out
    assert cli.main(["--repo", str(repo), "gates", "--json", "--today", "2026-12-08"]) == 0
    import json
    data = json.loads(capsys.readouterr().out)
    assert data["status"] == "not-ready" and data["tracks"]["databases"]["met"] is True


def test_dashboard_shows_lapsed_tracks(tmp_path):
    from academy import views
    repo = ready_after_final(tmp_path)
    lapse_db(repo)
    assert "Lapsed tracks: databases" in views.dashboard(state.build(repo, TODAY))


def test_track_deltas_for_monthly(tmp_path, capsys):
    repo = helpers.make_repo(tmp_path)
    baseline(repo)
    for off in (-30, -16):
        day_record(repo, TODAY + timedelta(days=off), ["db.basics"], level=2)
    write_record(repo, "2026-12-01-09", type="assessment", subtype="monthly", skill="assess", started="2026-12-01T09:00",
                 ended="2026-12-01T10:00", evidence=[item("2026-12-01-09", 1, "db.basics", date(2026, 12, 1), level=2)])
    day_record(repo, date(2026, 12, 5), ["db.basics"], level=4)
    day_record(repo, date(2026, 12, 6), ["db.basics"], level=4)
    d = gates.track_deltas(state.build(repo, TODAY))
    assert d["since"] == "2026-11-30" and d["tracks"]["databases"]["delta"] > 0
    assert cli.main(["--repo", str(repo), "deltas", "--today", "2026-12-08"]) == 0
    assert "databases:" in capsys.readouterr().out


def test_no_monthly_no_deltas(tmp_path, capsys):
    repo = helpers.make_repo(tmp_path)
    assert cli.main(["--repo", str(repo), "deltas"]) == 0
    assert "no completed monthly" in capsys.readouterr().out
