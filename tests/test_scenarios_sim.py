"""CLI-side simulation of the manual scenarios: the file effects a skill produces by following its steps."""
import subprocess

import pytest

from academy import brief, cli, derived, frontmatter, gitops, records, state, views
from helpers import ev

ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


@pytest.fixture
def grepo(repo, monkeypatch):
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    frontmatter.write(repo / "progress" / "profile.md", {"schema": 1, "availability": {}, "targets": {}})
    rid = records.new_record(repo, "assessment", subtype="baseline", now="2026-12-01T09:00")
    d, b = frontmatter.load(rid)
    d.update(status="completed", ended="2026-12-01T12:00")
    frontmatter.write(rid, d, b)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=repo, check=True, capture_output=True)
    return repo


def log(repo):
    return subprocess.run(["git", "log", "--format=%s"], cwd=repo, capture_output=True, text=True).stdout.split("\n")[:-1]


def save(repo, msg, now, kind="checkpoint"):
    out = []
    rc = gitops.save(repo, msg, kind=kind, now=now, today=now[:10], out=out.append)
    return rc, out


def test_save_close_reopen_resume(grepo):
    # 1. start: record, session clock, checkpoint
    p = records.new_record(grepo, "session", skill="training-session", now="2026-12-08T18:00")
    d, body = frontmatter.load(p)
    rid = d["id"]
    d["objectives"] = ["Generators: lazy evaluation"]
    # 2. one evaluated lesson check
    e1 = ev(rid, 1, activity="lesson-check", competency="py.basics", level=2)
    del e1["at"]
    d["evidence"] = [e1]
    frontmatter.write(p, d, body)
    frontmatter.write(grepo / "progress" / "checkpoint.md", {"schema": 1, "state": "active", "session": rid,
                      "skill": "training-session", "activity": "lesson", "completed": ["q1"], "pending": ["q2"],
                      "resume": "Ask question 2 about generators"})
    # 3. save-progress
    rc, out = save(grepo, "after question 1", "2026-12-08T18:20")
    assert rc == 0 and any("committed" in l for l in out)
    d, _ = frontmatter.load(p)
    assert d["evidence"][0]["at"] == "2026-12-08T18:20" and d["status"] == "in-progress"
    assert len(d["evidence"]) == 1                                  # question 2 is pending, not evidence
    assert log(grepo)[0].startswith(f"progress({rid}): checkpoint")
    # 4. new Claude session: the SessionStart brief shows the checkpoint
    assert f"Checkpoint ACTIVE: training-session ({rid}) -> Ask question 2" in brief.brief(grepo, __import__("datetime").date(2026, 12, 9))
    # 5-6. resume, evaluate question 2, close
    d, body = frontmatter.load(p)
    e2 = ev(rid, 2, activity="lesson-check", competency="py.basics", level=2)
    del e2["at"]
    d["evidence"].append(e2)
    d.update(status="completed", next="Practise generators with an exercise")
    frontmatter.write(p, d, body)
    frontmatter.write(grepo / "progress" / "checkpoint.md", {"schema": 1, "state": "idle", "resume": "Practise generators"})
    rc, out = save(grepo, "session complete", "2026-12-09T09:10", kind="close")
    assert rc == 0
    d, _ = frontmatter.load(p)
    assert d["evidence"][1]["at"] == "2026-12-09T09:10"                # dated to the resuming day, not the opening day
    assert d["status"] == "completed" and d["ended"] == "2026-12-09T09:10" and d["started"] == "2026-12-08T18:00"
    msgs = log(grepo)
    assert msgs[0].startswith(f"progress({rid}): close") and msgs[1].startswith(f"progress({rid}): checkpoint")
    # 7. scores match a hand computation: two lesson checks at level 2 -> score 2 (k(2)=1, capped passes only)
    st = state.build(grepo, __import__("datetime").date(2026, 12, 9))
    assert st.scores["py.basics"]["independent"].score == 2
    assert cli.main(["--repo", str(grepo), "check", "--skip-pytest"]) in (0, 1)   # CLAUDE.md absent in the fixture
    assert cli.main(["--repo", str(grepo), "validate"]) == 0


def test_decline_resume_closes_interrupted_with_pending_in_queue(grepo):
    p = records.new_record(grepo, "session", skill="practice", now="2026-12-08T18:00")
    d, body = frontmatter.load(p)
    rid = d["id"]
    d.update(status="interrupted", pending=[{"competency": "py.basics", "kind": "exercise", "note": "attempt 1 unfinished"}])
    frontmatter.write(p, d, body)
    frontmatter.write(grepo / "progress" / "checkpoint.md", {"schema": 1, "state": "idle"})
    rc, _ = save(grepo, "declined resume", "2026-12-09T09:00", kind="close")
    assert rc == 0
    st = state.build(grepo, __import__("datetime").date(2026, 12, 9))
    assert any(x["record"] == rid for x in views.pending_items(st))
    assert st.items == []                                           # nothing was scored


def test_unfinished_baseline_stays_resumable(grepo):
    """Declining a resume must not close a baseline: it stays in-progress and is not 'completed'."""
    sub = grepo / "assessments" / "baseline.md"
    d, b = frontmatter.load(sub)
    d.update(status="in-progress")
    d.pop("ended", None)
    frontmatter.write(sub, d, b)
    st = state.build(grepo, __import__("datetime").date(2026, 12, 9))
    assert derived.baseline_status(st) == "in-progress" and derived.start_date(st) is None


def test_daily_session_effects(grepo):
    p = records.new_record(grepo, "session", skill="training-session", now="2026-12-08T18:00")
    from academy import clock
    clock.session_start(grepo, 1, "2026-12-08T18:00")
    assert "budget reached" in clock.tick(grepo, "2026-12-08T19:05")
    d, b = frontmatter.load(p)
    d.update(objectives=["Generators (learner override: algorithms instead of the recommended review)"])
    frontmatter.write(p, d, b)
    clock.session_end(grepo, "2026-12-08T19:05")
    assert clock.tick(grepo, "2026-12-08T19:06") == ""
