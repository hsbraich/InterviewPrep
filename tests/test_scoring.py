from datetime import date

import pytest

import helpers
from helpers import ev, write_record
from academy import config, evidence, schedule, scoring, store
from academy.evidence import Item

CFG = config.load()
_n = [0]


def it(level=3, day="2026-12-01", hour=10, outcome="pass", mode="independent", novelty="unseen", hints=0,
       activity="exercise", timed=False, family=None, subtype=None, rtype="session", comp="py.basics"):
    _n[0] += 1
    at = f"{day}T{hour:02d}:00"
    return Item(id=f"i{_n[0]}", competency=comp, family=family or evidence.family_of(mode), at=at,
                order=(at, "r", _n[0]), level=level, outcome=outcome, mode=mode, novelty=novelty, hints=hints,
                timed=timed, activity=activity, difficulty="medium", exercise=None, attempt=None, estimate=None,
                record_id="r", record_type=rtype, record_subtype=subtype, record_status="completed")


def score(items):
    return scoring.derive(items, CFG).score


def four_trio(mode="independent"):
    return [it(4, "2026-12-01", 9, mode=mode), it(4, "2026-12-01", 11, mode=mode, novelty="variant"),
            it(4, "2026-12-02", 9, mode=mode, novelty="variant")]


# ---- scale and k(L)
def test_no_evidence_is_zero():
    assert score([]) == 0


@pytest.mark.parametrize("levels,expected", [
    ([1], 1), ([2], 2), ([3], 2), ([3, 3], 3), ([5], 2), ([3, 2], 2), ([1, 1, 1], 1),
])
def test_k_table_below_four(levels, expected):
    assert score([it(l, hour=9 + n) for n, l in enumerate(levels)]) == expected


def test_single_level_4_is_at_most_2():
    assert score([it(4)]) == 2


def test_repeated_demonstration_reaches_4():
    assert score(four_trio()) == 4


def test_level_4_needs_two_distinct_days():
    same_day = [it(4, "2026-12-01", h, novelty="unseen") for h in (9, 10, 11)]
    assert score(same_day) == 3


def test_level_4_needs_an_unseen_item():
    trio = [it(4, "2026-12-01", 9, novelty="variant"), it(4, "2026-12-02", 9, novelty="variant"),
            it(4, "2026-12-03", 9, novelty="variant")]
    assert score(trio) == 3


def test_level_4_needs_hint_free_items():
    items = [it(4, "2026-12-01", 9), it(4, "2026-12-02", 9, mode="guided", hints=1, novelty="variant"),
             it(4, "2026-12-03", 9, mode="guided", hints=1, novelty="variant")]
    assert score(items) < 4


def test_level_5_needs_assessment_or_mock_and_timed():
    base = four_trio()
    base = [Item(**{**i.__dict__, "level": 5}) for i in base]
    assert score(base) == 4
    ok = list(base)
    ok[0] = Item(**{**ok[0].__dict__, "activity": "mock", "timed": True})
    assert score(ok) == 5
    untimed = list(base)
    untimed[0] = Item(**{**untimed[0].__dict__, "activity": "mock", "timed": False})
    assert score(untimed) == 4


def test_assisted_score_can_reach_4_independent_unchanged():
    items = four_trio(mode="ai-assisted")
    s = scoring.compute_all(items, store.Catalog(competencies={"py.basics": {"track": "python"}}), CFG)
    assert s["py.basics"]["assisted"].score == 4 and s["py.basics"]["independent"].score == 0


def test_score_has_explanation_trail():
    r = scoring.derive(four_trio(), CFG)
    assert len(r.supporting) == 3 and set(r.supporting) <= set(r.window)


# ---- window and regression
def test_window_keeps_last_six_non_capped_items():
    items = [it(4, f"2026-12-{d:02d}") for d in range(1, 4)] + [it(1, f"2026-12-{d:02d}", outcome="fail") for d in range(4, 10)]
    assert score(items) <= 2  # six fails pushed the level-4 successes out


def test_capped_passes_do_not_displace_evidence():
    items = four_trio() + [it(2, f"2026-12-{d:02d}", activity="lesson-check") for d in range(3, 9)]
    assert score(items) == 4


def test_repeat_and_guided_passes_are_capped_passes_too():
    noise = [it(3, "2026-12-05", h, novelty="repeat") for h in range(8, 12)] + \
            [it(3, "2026-12-06", h, mode="guided", hints=1) for h in range(8, 12)]
    assert score(four_trio() + noise) == 4


def test_failures_still_regress():
    items = four_trio() + [it(2, f"2026-12-{d:02d}", outcome="fail") for d in range(3, 7)]
    assert score(items) < 4


def test_capped_pass_gives_support_at_its_level_only():
    assert score([it(2, activity="lesson-check")]) == 2
    assert score([it(3, novelty="repeat"), it(3, novelty="repeat", hour=11)]) == 3


# ---- retention cap
def test_failed_retention_check_caps_score():
    items = four_trio() + [it(2, "2026-12-10", activity="retention-check", outcome="fail")]
    assert score(items) == 3


def test_recovery_lifts_cap_without_another_check():
    items = four_trio() + [it(2, "2026-12-10", activity="retention-check", outcome="fail")]
    items += [it(4, "2026-12-11", 9), it(4, "2026-12-11", 11, novelty="variant"), it(4, "2026-12-12", 9, novelty="variant")]
    assert score(items) == 4


def test_earlier_successes_do_not_lift_cap():
    items = four_trio() + [it(2, "2026-12-10", activity="retention-check", outcome="fail")]
    assert score(items) <= 3


def test_cap_stays_in_its_family():
    items = four_trio() + [it(1, "2026-12-10", mode="ai-assisted", activity="retention-check", outcome="fail")]
    ind = [i for i in items if i.family == "independent"]
    ass = [i for i in items if i.family == "assisted"]
    assert score(ind) == 4 and score(ass) == 1


def test_baseline_does_not_cap_later_progress():
    base = it(1, "2026-11-01", activity="assessment-item", rtype="assessment", subtype="baseline", outcome="fail")
    assert score([base] + four_trio()) == 4


def test_weekly_assessment_item_caps():
    wk = it(2, "2026-12-10", activity="assessment-item", rtype="assessment", subtype="weekly", outcome="fail")
    assert score(four_trio() + [wk]) == 3


def test_cap_uses_latest_setter():
    first = it(1, "2026-12-08", activity="retention-check", outcome="fail")
    second = it(4, "2026-12-09", activity="retention-check")
    assert score(four_trio() + [first, second]) == 4  # the later, stronger check replaces the cap


# ---- D8 replay and staleness
def sched(items):
    return schedule.replay(sorted(items, key=lambda i: i.order), CFG)


def test_failure_resets_interval_to_one_day():
    items = [it(3, "2026-10-01"), it(3, "2026-10-02"), it(4, "2026-10-09"), it(4, "2026-10-23"), it(4, "2026-11-22"),
             it(2, "2027-01-21", outcome="fail")]
    r = sched(items)
    assert r.idx == 0 and r.due == date(2027, 1, 22)


def test_weak_pass_steps_back_one_rung():
    items = [it(3, "2026-10-01"), it(3, "2026-10-02"), it(4, "2026-10-09"), it(4, "2026-10-23"), it(4, "2026-11-22"),
             it(4, "2026-12-22")]
    r = sched(items)
    assert r.idx >= 4
    before = r.idx
    r2 = sched(items + [it(2, r.due.isoformat())])   # weak: below score_before - 1
    assert r2.idx == before - 1


def test_same_day_practice_does_not_advance():
    seed = [it(3, "2026-12-01")]       # idx 0, due 12-02
    seed += [it(3, "2026-12-02")]      # due-day success: idx 1 (3 days), due 12-05
    r = sched(seed)
    assert r.idx == 1 and r.due == date(2026, 12, 5)
    more = seed + [it(3, "2026-12-03", h) for h in (9, 10, 11)]   # three passes, two days before due
    r2 = sched(more)
    assert r2.idx == 1 and r2.due == date(2026, 12, 5) and r2.last_review == date(2026, 12, 2)


def test_due_day_success_advances_once():
    seed = [it(3, "2026-12-01"), it(3, "2026-12-02"), it(3, "2026-12-05")]   # idx2: 7 days, due 12-12
    r = sched(seed)
    assert r.idx == 2 and r.due == date(2026, 12, 12)
    two = seed + [it(3, "2026-12-12", 9), it(3, "2026-12-12", 10)]
    r2 = sched(two)
    assert r2.idx == 3 and CFG["scheduling"]["sr_ladder_days"][r2.idx] == 14 and r2.due == date(2026, 12, 26)


def test_worst_class_of_the_day_wins():
    seed = [it(3, "2026-12-01"), it(3, "2026-12-02"), it(3, "2026-12-05")]
    r = sched(seed + [it(3, "2026-12-12", 9), it(2, "2026-12-12", 10, outcome="fail")])
    assert r.idx == 0


def test_other_family_does_not_refresh_schedule():
    ind = [it(3, "2026-12-01")]
    ass = [it(3, "2026-12-01", mode="ai-assisted")]
    assert sched(ind).due == date(2026, 12, 2)
    # an assisted pass later never enters the independent replay
    r = sched([i for i in (ind + [it(3, "2026-12-02", mode="ai-assisted")]) if i.family == "independent"])
    assert r.last_review == date(2026, 12, 1)


def test_long_interval_is_not_stale():
    r = schedule.Review(idx=6, last_review=date(2026, 9, 1), due=date(2026, 12, 30))
    assert not schedule.staleness(4, r, date(2026, 12, 1), CFG)   # 90 days after review on a 120-day interval


def test_overdue_beyond_grace_is_stale_and_score_unchanged():
    r = schedule.Review(idx=1, last_review=date(2026, 9, 1), due=date(2026, 9, 4))
    assert schedule.staleness(3, r, date(2026, 12, 1), CFG)
    assert not schedule.staleness(2, r, date(2026, 12, 1), CFG)           # only >= 3
    assert not schedule.staleness(3, r, date(2026, 9, 10), CFG)           # within grace


# ---- retired ids count toward their replacement (curriculum scenario)
def test_renamed_competency_keeps_its_evidence(repo):
    c = helpers.read_catalog(repo, "databases")["competencies"]
    c.append({"id": "db.indexing", "title": "Indexing", "core": False, "phase": 1, "prereqs": [], "retired": True,
              "replaced_by": "db.extra"})
    helpers.write_catalog(repo, "databases", c)
    rid = "2026-12-01-01"
    write_record(repo, rid, evidence=[ev(rid, 1, competency="db.indexing", level=3, at="2026-12-01T09:00"),
                                      ev(rid, 2, competency="db.indexing", level=3, at="2026-12-01T10:00")])
    from academy import validate
    assert validate.validate(repo).ok
    cat = store.load_catalog(repo)
    items = evidence.collect(repo, cat)
    scores = scoring.compute_all(items, cat, CFG)
    assert scores["db.extra"]["independent"].score == 3 and "db.indexing" not in scores


def test_retired_without_replacement_counts_nowhere(repo):
    c = helpers.read_catalog(repo, "databases")["competencies"]
    c.append({"id": "db.gone", "title": "Gone", "core": False, "phase": 1, "prereqs": [], "retired": True})
    helpers.write_catalog(repo, "databases", c)
    rid = "2026-12-01-01"
    write_record(repo, rid, evidence=[ev(rid, 1, competency="db.gone")])
    cat = store.load_catalog(repo)
    assert evidence.collect(repo, cat) == []


def test_superseded_evidence_is_ignored(repo):
    rid = "2026-12-01-01"
    write_record(repo, rid, evidence=[ev(rid, 1, level=3), ev(rid, 2, level=3, at="2026-12-01T11:00")],
                 corrections=[{"supersedes": f"{rid}.e2", "reason": "defective-exercise"}])
    cat = store.load_catalog(repo)
    ids = [i.id for i in evidence.collect(repo, cat)]
    assert ids == [f"{rid}.e1"]


# ---- track summary
def test_track_summary_min_mean_unassessed(repo):
    cat = store.load_catalog(repo)
    rid = "2026-12-01-01"
    write_record(repo, rid, evidence=[ev(rid, 1, level=2)])
    scores = scoring.compute_all(evidence.collect(repo, cat), cat, CFG)
    s = scoring.track_summary(scores, cat)["python"]
    assert s["core"] == 2 and s["min"] == 0 and s["mean"] == 1.0 and s["unassessed"] == 1


def test_scores_command_prints_trail(repo, capsys):
    from academy import cli
    rid = "2026-12-01-01"
    write_record(repo, rid, evidence=[ev(rid, 1, level=3), ev(rid, 2, level=3, at="2026-12-01T11:00")])
    assert cli.main(["--repo", str(repo), "scores", "--competency", "py.basics", "--today", "2026-12-05"]) == 0
    out = capsys.readouterr().out
    assert "independent: score 3" in out and f"{rid}.e1" in out and "review: due" in out
    assert cli.main(["--repo", str(repo), "scores", "--today", "2026-12-05"]) == 0
    assert "1 assessed" in capsys.readouterr().out
