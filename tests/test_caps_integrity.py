import pytest

from helpers import ev, write_record, write_exercise
from academy import frontmatter, validate

R1, R2 = "2026-12-08-01", "2026-12-09-01"


def check(repo):
    return validate.validate(repo)


def has(res, *needles):
    return any(all(n in e for n in needles) for e in res.errors)


def one(repo, **kw):
    write_record(repo, evidence=[ev(R1, 1, **kw)])
    return check(repo)


# ---- D6 caps
def test_independent_requires_zero_hints(repo):
    assert has(one(repo, hints=1), "independent evidence must have hints == 0")


def test_guided_capped_at_3(repo):
    assert has(one(repo, mode="guided", hints=1, level=4), "guided evidence is capped at level 3")
    assert one(repo, mode="guided", hints=1, level=3).ok


def test_repeat_capped_at_3(repo):
    assert has(one(repo, novelty="repeat", level=4), "repeat")
    assert one(repo, novelty="repeat", level=3).ok


def test_ai_assisted_with_hints_capped_at_3(repo):
    assert has(one(repo, mode="ai-assisted", hints=2, level=4), "ai-assisted evidence with hints is capped")
    assert one(repo, mode="ai-assisted", hints=0, level=4).ok


def test_fail_capped_at_2(repo):
    assert has(one(repo, outcome="fail", level=3), "failed outcome is capped at level 2")
    assert one(repo, outcome="fail", level=2).ok


def test_partial_capped_at_3(repo):
    assert has(one(repo, outcome="partial", level=4), "partial outcome is capped at level 3")


def test_lesson_check_capped_at_2(repo):
    assert has(one(repo, activity="lesson-check", level=3), "lesson-check evidence is capped at level 2")
    assert one(repo, activity="lesson-check", level=2).ok


# ---- D3 integrity
def test_attempt_required_with_exercise(repo):
    xid = write_exercise(repo)
    write_record(repo, evidence=[ev(R1, 1, exercise=xid)])
    assert has(check(repo), "'attempt' is required")


def test_duplicate_attempt_across_records(repo):
    xid = write_exercise(repo)
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1)])
    write_record(repo, R2, evidence=[ev(R2, 1, exercise=xid, attempt=1, at="2026-12-09T10:00", novelty="repeat")])
    r = check(repo)
    assert has(r, R2 + ".e1", R1 + ".e1", "same exercise, attempt and competency")


def test_duplicate_attempt_allows_different_competency(repo):
    xid = write_exercise(repo)
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1),
                                     ev(R1, 2, exercise=xid, attempt=1, competency="py.extra")])
    assert check(repo).ok


def test_retry_claimed_unseen(repo):
    xid = write_exercise(repo)
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1, outcome="fail", level=2),
                                     ev(R1, 2, exercise=xid, attempt=2, at="2026-12-08T19:00")])
    assert has(check(repo), R1 + ".e2", "only on attempt 1")


def test_superseded_attempt_does_not_block_regrade_unseen(repo):
    xid = write_exercise(repo)
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1, outcome="fail", level=2)],
                 corrections=[{"supersedes": R1 + ".e1", "reason": "defective-exercise"}])
    write_record(repo, R2, evidence=[ev(R2, 1, exercise=xid, attempt=1, at="2026-12-09T10:00")])
    r = check(repo)
    assert r.ok, r.errors


def test_regrade_without_superseding_is_duplicate(repo):
    xid = write_exercise(repo)
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1, outcome="fail", level=2)])
    write_record(repo, R2, evidence=[ev(R2, 1, exercise=xid, attempt=1, at="2026-12-09T10:00")])
    assert has(check(repo), "same exercise, attempt and competency")


def test_evidence_after_compromise_must_be_repeat(repo):
    xid = write_exercise(repo, compromised=True, compromised_at="2026-12-08T12:00")
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1, at="2026-12-09T09:00")])
    assert has(check(repo), R1 + ".e1", "compromised")


def test_evidence_before_compromise_unaffected(repo):
    xid = write_exercise(repo, compromised=True, compromised_at="2026-12-08T12:00")
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1, at="2026-12-08T10:00")])
    assert check(repo).ok


def test_evidence_after_compromise_repeat_ok(repo):
    xid = write_exercise(repo, compromised=True, compromised_at="2026-12-08T12:00")
    write_record(repo, R1, evidence=[ev(R1, 1, exercise=xid, attempt=1, at="2026-12-09T09:00", novelty="repeat")])
    assert check(repo).ok


def test_unverified_exercise_rejected(repo):
    xid = write_exercise(repo, verified_at=None)
    write_record(repo, evidence=[ev(R1, 1, exercise=xid, attempt=1)])
    assert has(check(repo), "no 'verified_at'")


def test_ai_assisted_agentic_capped_at_level_1_without_transcript(repo):
    xid = write_exercise(repo, "ai-assisted-coding", kind="agentic")
    write_record(repo, evidence=[ev(R1, 1, exercise=xid, attempt=1, mode="ai-assisted", level=2, competency="ai.basics")])
    assert has(check(repo), "capped at level 1 without transcript.md")


def test_ai_assisted_agentic_level_1_ok_without_transcript(repo):
    xid = write_exercise(repo, "ai-assisted-coding", kind="agentic")
    write_record(repo, evidence=[ev(R1, 1, exercise=xid, attempt=1, mode="ai-assisted", level=1, competency="ai.basics")])
    assert check(repo).ok


def test_ai_assisted_agentic_high_level_with_transcript(repo):
    xid = write_exercise(repo, "ai-assisted-coding", kind="agentic")
    (repo / "exercises" / xid / "transcript.md").write_text("t")
    write_record(repo, evidence=[ev(R1, 1, exercise=xid, attempt=1, mode="ai-assisted", level=4, competency="ai.basics")])
    assert check(repo).ok
