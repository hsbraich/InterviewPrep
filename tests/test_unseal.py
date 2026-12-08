import pytest

import helpers
from helpers import ev, write_exercise, write_record
from academy import cli, exercises, frontmatter, schedule, state, unseal, views
from academy.errors import AcademyError
from datetime import date


def setup_ex(repo):
    ref = write_exercise(repo)
    sealed = repo / ".sealed" / "ex-2026-12-01-01"
    (sealed / "reference").mkdir(parents=True, exist_ok=True)
    (sealed / "reference" / "solution.py").write_text("REFERENCE")
    (sealed / "notes.md").write_text("debrief notes")
    (sealed / "interviewer.md").write_text("never copied")
    (sealed / "tests").mkdir(exist_ok=True)
    (sealed / "tests" / "test_hidden.py").write_text("HIDDEN")
    return ref


def attempt(repo, ref, rid, n, outcome="pass", level=3, day="2026-12-08", **kw):
    write_record(repo, rid, evidence=[ev(rid, 1, exercise=ref, attempt=n, outcome=outcome, level=level,
                                         at=f"{day}T10:00", novelty="unseen" if n == 1 else "repeat", **kw)])


def cp(repo, **kw):
    frontmatter.write(repo / "progress" / "checkpoint.md", {"schema": 1, "state": "active", "session": "2026-12-08-01",
                      "skill": "practice", "resume": "r", **kw})


def run(repo, ref, forfeit=False):
    return unseal.unseal(repo, ref, forfeit, now="2026-12-09T10:00")


def test_refused_while_attempt_open(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1)
    cp(repo, exercise=ref, attempt=2)
    with pytest.raises(AcademyError, match="open"):
        run(repo, ref)


def test_refused_with_no_evaluated_attempt(repo):
    ref = setup_ex(repo)
    with pytest.raises(AcademyError, match="no attempt"):
        run(repo, ref)


def test_after_pass_copies_reference_and_notes_not_hidden_tests(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1)
    run(repo, ref)
    review = repo / "exercises" / ref / "review"
    assert (review / "reference" / "solution.py").read_text() == "REFERENCE" and (review / "notes.md").exists()
    assert not (review / "interviewer.md").exists() and not list(review.rglob("test_hidden.py"))


def test_refused_after_failure_while_retry_pending(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="fail", level=2)
    with pytest.raises(AcademyError, match="stays sealed until the scheduled retry"):
        run(repo, ref)
    assert not (repo / "exercises" / ref / "review").exists()


def test_refused_after_partial_too(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="partial", level=2)
    with pytest.raises(AcademyError):
        run(repo, ref)


def test_allowed_once_retry_has_closed(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="fail", level=2)
    attempt(repo, ref, "2026-12-10-01", 2, outcome="pass", day="2026-12-10")
    run(repo, ref)
    assert (repo / "exercises" / ref / "review" / "reference" / "solution.py").exists()


def test_allowed_after_retry_that_failed_again_closes_retry(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="fail", level=2)
    attempt(repo, ref, "2026-12-10-01", 2, outcome="fail", level=2, day="2026-12-10")
    with pytest.raises(AcademyError):          # the new failure schedules the next retry: still sealed
        run(repo, ref)


def test_forfeit_unseals_cancels_retry_keeps_variant(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="fail", level=2)
    st = state.build(repo, date(2026, 12, 9))
    before = schedule.pending_retries(st.items, st.cfg, unseal.exercise_meta(repo))
    assert {r["kind"] for r in before} == {"retry", "variant"}
    run(repo, ref, forfeit=True)
    assert (repo / "exercises" / ref / "review" / "reference" / "solution.py").exists()
    st = state.build(repo, date(2026, 12, 9))
    after = schedule.pending_retries(st.items, st.cfg, unseal.exercise_meta(repo))
    assert {r["kind"] for r in after} == {"variant"}
    d, _ = frontmatter.load(repo / "exercises" / ref / "README.md")
    assert d["forfeited_at"] == "2026-12-09T10:00"
    run(repo, ref)                                # no --forfeit needed again


def test_review_queue_view_lists_retry_and_variant_then_drops_retry(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="fail", level=2)
    cli.main(["--repo", str(repo), "rebuild", "--today", "2026-12-10"])
    q = (repo / "progress" / "review-queue.md").read_text()
    assert "retry of python/ex-2026-12-01-01" in q and "due 2026-12-10" in q and "variant of" in q and "scheduled 2026-12-15" in q
    run(repo, ref, forfeit=True)
    cli.main(["--repo", str(repo), "rebuild", "--today", "2026-12-10"])
    q = (repo / "progress" / "review-queue.md").read_text()
    assert "retry of" not in q and "variant of" in q


def test_defective_exercise_correction_removes_retry_and_lock(repo):
    ref = setup_ex(repo)
    write_record(repo, "2026-12-08-01", evidence=[ev("2026-12-08-01", 1, exercise=ref, attempt=1, outcome="fail", level=2)],
                 corrections=[{"supersedes": "2026-12-08-01.e1", "reason": "defective-exercise"}])
    st = state.build(repo, date(2026, 12, 9))
    assert schedule.pending_retries(st.items, st.cfg, unseal.exercise_meta(repo)) == []


def test_variant_done_when_variant_exercise_has_evidence(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="fail", level=2)
    v = write_exercise(repo, xid="ex-2026-12-02-01", variant_of="ex-2026-12-01-01")
    write_record(repo, "2026-12-12-01", evidence=[ev("2026-12-12-01", 1, exercise=v, attempt=1, novelty="variant", at="2026-12-12T10:00")])
    st = state.build(repo, date(2026, 12, 13))
    kinds = {r["kind"] for r in schedule.pending_retries(st.items, st.cfg, unseal.exercise_meta(repo))}
    assert "variant" not in kinds


def test_missing_sealed_folder_refuses(repo):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1)
    import shutil
    shutil.rmtree(repo / ".sealed" / "ex-2026-12-01-01")
    with pytest.raises(AcademyError, match="missing"):
        run(repo, ref)


def test_cli(repo, capsys):
    ref = setup_ex(repo)
    attempt(repo, ref, "2026-12-08-01", 1, outcome="fail", level=2)
    assert cli.main(["--repo", str(repo), "unseal", ref]) == 1
    assert "unseal refused" in capsys.readouterr().err
    assert cli.main(["--repo", str(repo), "unseal", ref, "--forfeit", "--now", "2026-12-09T10:00"]) == 0
