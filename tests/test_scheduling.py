from collections import Counter
from datetime import date, timedelta

import pytest

import helpers
from helpers import ev, write_record
from academy import brief, cli, rank, schedule, state, unseal, views

START = date(2026, 12, 1)


def many_competencies(repo, n):
    c = helpers.read_catalog(repo, "python")["competencies"]
    c += [{"id": f"py.c{i:02d}", "title": f"C{i}", "core": False, "phase": 1, "prereqs": []} for i in range(n)]
    helpers.write_catalog(repo, "python", c)
    return [f"py.c{i:02d}" for i in range(n)]


def baseline_with(repo, comps, level=2):
    rid = "2026-12-01-01"
    evs = [ev(rid, i + 1, activity="assessment-item", competency=c, level=level, at="2026-12-01T10:00") for i, c in enumerate(comps)]
    write_record(repo, rid, type="assessment", subtype="baseline", skill="assess", started="2026-12-01T09:00",
                 ended="2026-12-01T12:00", evidence=evs)


def build(repo, today):
    return state.build(repo, today)


def reviews_only(cands):
    return [c for c in cands if c.activity == "review"]


def test_overdue_review_outranks_new_material(repo):
    baseline_with(repo, ["py.basics"])
    st = build(repo, START + timedelta(days=20))
    cands = rank.recommend(st, 10)
    assert cands[0].activity == "review" and cands[0].competency == "py.basics"
    assert "overdue" in cands[0].reasons[0]
    teach = [i for i, c in enumerate(cands) if c.activity == "teach"]
    assert not teach or teach[0] > 0


def test_review_flood_after_baseline_is_spread_and_capped(repo):
    comps = many_competencies(repo, 40)
    baseline_with(repo, comps)
    st = build(repo, START + timedelta(days=1))
    dues = {c: st.reviews[c].due for c in comps}
    assert all(START < d <= START + timedelta(days=14) for d in dues.values())
    assert max(Counter(dues.values()).values()) <= 3
    for day in range(1, 15):
        today = START + timedelta(days=day)
        n = len(reviews_only(rank.recommend(build(repo, today), 50)))
        assert n <= 3, (today, n)
    assert {c: st.reviews[c].due for c in comps} == dues                 # deterministic


def test_first_review_dates_are_deterministic_and_hash_ordered():
    cfg = __import__("academy.config", fromlist=["load"]).load()
    a = schedule.first_review_dates([f"x.{i}" for i in range(40)], START, cfg)
    b = schedule.first_review_dates([f"x.{i}" for i in reversed(range(40))], START, cfg)
    assert a == b and len(set(a.values())) == 14


def test_backlog_raises_the_cap_and_brief_reports_it(repo):
    comps = many_competencies(repo, 60)
    baseline_with(repo, comps)
    frontmatter_profile = repo / "progress" / "profile.md"
    helpers.frontmatter.write(frontmatter_profile, {"schema": 1, "availability": {}, "targets": {}})
    st = build(repo, START + timedelta(days=60))                          # everything long overdue: 61 due > 3 * 14
    assert st.backlog and st.review_cap == 6 and st.due_count > 42
    assert len(reviews_only(rank.recommend(st, 50))) == 6
    assert "BACKLOG" in brief.brief(repo, START + timedelta(days=60))
    st2 = build(repo, START + timedelta(days=3))
    assert not st2.backlog and len(reviews_only(rank.recommend(st2, 50))) <= 3
    assert "BACKLOG" not in brief.brief(repo, START + timedelta(days=3))


def test_overflow_is_ordered_by_how_overdue_relative_to_interval(repo):
    comps = many_competencies(repo, 6)
    baseline_with(repo, comps)
    st = build(repo, START + timedelta(days=40))
    got = reviews_only(rank.recommend(st, 50))
    ratios = [(st.today - st.reviews[c.competency].due).days / 1 for c in got]
    assert ratios == sorted(ratios, reverse=True) and len(got) == 3


def test_weekly_maintenance_retention_checks_are_not_capped(repo):
    comps = many_competencies(repo, 10)
    baseline_with(repo, comps)
    st = build(repo, START + timedelta(days=20))
    assert len(reviews_only(rank.recommend(st, 50))) == 3
    assert len(reviews_only(rank.recommend(st, 50, weekly=True))) >= 10


def test_other_family_does_not_refresh_independent_schedule(repo):
    baseline_with(repo, ["py.basics"])
    write_record(repo, "2026-12-10-01", evidence=[ev("2026-12-10-01", 1, mode="ai-assisted", at="2026-12-10T10:00", level=3)])
    st = build(repo, date(2026, 12, 12))
    due = st.reviews["py.basics"].due
    assert due <= date(2026, 12, 15) and st.reviews["py.basics"].last_review == START
    assert st.scores["py.basics"]["assisted"].score >= 1


def test_ai_track_schedule_uses_the_assisted_family(repo):
    rid = "2026-12-05-01"
    write_record(repo, rid, evidence=[ev(rid, 1, competency="ai.basics", mode="ai-assisted", level=3, at="2026-12-05T10:00")])
    st = build(repo, date(2026, 12, 10))
    assert "ai.basics" in st.reviews and st.reviews["ai.basics"].last_review == date(2026, 12, 5)


def test_failed_exercise_schedules_retry_in_2_days_and_variant_in_7(repo):
    ref = helpers.write_exercise(repo)
    write_record(repo, "2026-12-08-01", evidence=[ev("2026-12-08-01", 1, exercise=ref, attempt=1, outcome="fail", level=2)])
    st = build(repo, date(2026, 12, 8))
    r = {x["kind"]: x["due"] for x in schedule.pending_retries(st.items, st.cfg, unseal.exercise_meta(repo))}
    assert r == {"retry": date(2026, 12, 10), "variant": date(2026, 12, 15)}
    cli.main(["--repo", str(repo), "rebuild", "--today", "2026-12-08"])
    q = (repo / "progress" / "review-queue.md").read_text()
    assert "retry of" in q and "variant of" in q


def test_due_retry_is_recommended(repo):
    baseline_with(repo, ["algo.basics"])
    ref = helpers.write_exercise(repo)
    write_record(repo, "2026-12-08-01", evidence=[ev("2026-12-08-01", 1, exercise=ref, attempt=1, outcome="fail", level=2)])
    early = rank.recommend(build(repo, date(2026, 12, 9)), 30)
    late = rank.recommend(build(repo, date(2026, 12, 10)), 30)
    assert not any("retry the failed exercise" in r for c in early for r in c.reasons)
    assert any("retry the failed exercise" in r for c in late for r in c.reasons)


# ---- weekly / monthly assessment due (12.3 relies on this)
def test_weekly_assessment_due_after_seven_days(repo):
    baseline_with(repo, ["py.basics"])
    names = lambda day: [(c.activity, c.note) for c in rank.recommend(build(repo, day), 30) if c.activity == "assess"]
    assert names(START + timedelta(days=6)) == []
    assert names(START + timedelta(days=7)) == [("assess", "/assess weekly")]
    write_record(repo, "2026-12-08-01", type="assessment", subtype="weekly", skill="assess", started="2026-12-08T10:00",
                 ended="2026-12-08T10:40", evidence=[])
    assert names(START + timedelta(days=9)) == []
    assert names(START + timedelta(days=15)) == [("assess", "/assess weekly")]


def test_monthly_assessment_due_after_thirty_days(repo):
    baseline_with(repo, ["py.basics"])
    notes = [c.note for c in rank.recommend(build(repo, START + timedelta(days=31)), 30) if c.activity == "assess"]
    assert "/assess monthly" in notes
