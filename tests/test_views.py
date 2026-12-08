import helpers
from helpers import ev, write_record
from academy import cli
from academy.repo import VIEW_FILES


def setup_repo(repo):
    rid = "2026-12-01-01"
    write_record(repo, rid, type="assessment", subtype="baseline", skill="assess", started="2026-12-01T09:00",
                 ended="2026-12-01T12:00", evidence=[ev(rid, 1, activity="assessment-item", level=3)])
    return repo


def rebuild(repo, today="2026-12-20"):
    return cli.main(["--repo", str(repo), "rebuild", "--today", today])


def read_views(repo):
    return {n: (repo / "progress" / n).read_text(encoding="utf-8") for n in VIEW_FILES}


def test_writes_five_views_with_banner(repo):
    setup_repo(repo)
    rebuild(repo)
    v = read_views(repo)
    assert set(v) == set(VIEW_FILES) and all("GENERATED" in t for t in v.values())


def test_rebuild_is_idempotent_byte_identical(repo):
    setup_repo(repo)
    rebuild(repo)
    a = {n: (repo / "progress" / n).read_bytes() for n in VIEW_FILES}
    rebuild(repo)
    assert a == {n: (repo / "progress" / n).read_bytes() for n in VIEW_FILES}


def test_manual_edits_are_overwritten(repo):
    setup_repo(repo)
    rebuild(repo)
    p = repo / "progress" / "dashboard.md"
    p.write_text("I edited this by hand\n")
    rebuild(repo)
    assert "I edited this by hand" not in p.read_text()


def test_derived_values_in_dashboard(repo):
    setup_repo(repo)
    rebuild(repo)
    d = read_views(repo)["dashboard.md"]
    assert "Mode: **training**" in d and "Readiness: **not-ready**" in d and "Start date: 2026-12-01 (day 20)" in d


def test_database_status_does_not_affect_views(repo, monkeypatch):
    setup_repo(repo)
    rebuild(repo)
    a = read_views(repo)
    monkeypatch.setenv("ACADEMY_DB_STATUS", "down")
    rebuild(repo)
    assert a == read_views(repo)


def test_views_change_with_date_only_where_dated(repo):
    setup_repo(repo)
    rebuild(repo, "2026-12-20")
    a = read_views(repo)
    rebuild(repo, "2026-12-21")
    b = read_views(repo)
    assert a["skill-matrix.md"] == b["skill-matrix.md"] and a["dashboard.md"] != b["dashboard.md"]


def test_skill_matrix_reports_not_assessed_not_zero(repo):
    setup_repo(repo)
    rebuild(repo)
    m = read_views(repo)["skill-matrix.md"]
    assert "not assessed" in m and "| py.basics | yes | 1 | 2 |" in m


def test_correction_hides_evidence_from_scores_and_shows_in_history(repo):
    rid = "2026-12-05-01"
    write_record(repo, rid, evidence=[ev(rid, 1, level=3), ev(rid, 2, level=3, at="2026-12-05T11:00")],
                 corrections=[{"supersedes": f"{rid}.e2", "reason": "defective-exercise"}])
    rebuild(repo)
    v = read_views(repo)
    assert f"{rid}.e2" in v["learning-history.md"] and "SUPERSEDED" in v["learning-history.md"]
    assert "| py.basics | yes | 1 | 2 |" in v["skill-matrix.md"]


def interrupted(repo, rid="2026-12-05-01", **pend):
    item = {"competency": "py.basics", "kind": "exercise", "note": "half done"}
    item.update(pend)
    write_record(repo, rid, status="interrupted", evidence=[], pending=[item], ended="2026-12-05T10:00")


def queue(repo, today="2026-12-20"):
    rebuild(repo, today)
    return read_views(repo)["review-queue.md"]


def test_pending_item_in_queue_until_covered(repo):
    interrupted(repo)
    assert "py.basics (exercise" in queue(repo)


def test_pending_item_survives_a_new_checkpoint(repo):
    interrupted(repo)
    helpers.frontmatter.write(repo / "progress" / "checkpoint.md", {"schema": 1, "state": "idle"})
    assert "py.basics (exercise" in queue(repo)


def test_pending_cleared_by_later_evidence_on_competency(repo):
    interrupted(repo)
    write_record(repo, "2026-12-06-01", evidence=[ev("2026-12-06-01", 1, at="2026-12-06T10:00")])
    assert "py.basics (exercise" not in queue(repo)


def test_pending_with_exercise_needs_evidence_on_that_exercise(repo):
    xid = helpers.write_exercise(repo)
    interrupted(repo, exercise=xid)
    write_record(repo, "2026-12-06-01", evidence=[ev("2026-12-06-01", 1, at="2026-12-06T10:00")])
    assert xid in queue(repo)
    write_record(repo, "2026-12-07-01", evidence=[ev("2026-12-07-01", 1, at="2026-12-07T10:00", exercise=xid, attempt=1)])
    assert xid not in queue(repo)


def test_abandoned_exercise_cleared_by_competency_evidence(repo):
    xid = helpers.write_exercise(repo)
    interrupted(repo, exercise=xid)
    write_record(repo, "2026-12-06-01", evidence=[], abandoned=[{"exercise": xid, "reason": "sealed material missing"}])
    assert xid in queue(repo)
    write_record(repo, "2026-12-07-01", evidence=[ev("2026-12-07-01", 1, at="2026-12-07T10:00")])
    assert xid not in queue(repo)


def test_weaknesses_view_lists_open_and_resolved(repo):
    rid = "2026-12-05-01"
    e1 = ev(rid, 1, outcome="fail", level=2)
    write_record(repo, rid, evidence=[e1], weaknesses=[{"id": f"{rid}.w1", "action": "opened", "competency": "py.basics",
                 "description": "misses empty input", "evidence": [e1["id"]]}])
    rebuild(repo)
    w = read_views(repo)["weaknesses.md"]
    assert "misses empty input" in w and f"{rid}.w1" in w
