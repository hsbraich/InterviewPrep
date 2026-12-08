import subprocess

import pytest

from helpers import ev, write_record
from academy import frontmatter, validate

RID = "2026-12-08-01"


def git(repo, *a):
    subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True,
                   env={**__import__("os").environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


def commit(repo):
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "c")


@pytest.fixture
def grepo(repo):
    git(repo, "init", "-q", "-b", "main")
    return repo


def mutate(path, fn):
    d, b = frontmatter.load(path)
    fn(d)
    frontmatter.write(path, d, b)


def errs(repo):
    return validate.validate(repo).errors


def test_completed_record_evidence_edit_blocked(grepo):
    p = write_record(grepo)
    commit(grepo)
    mutate(p, lambda d: d["evidence"][0].update(level=4))
    e = errs(grepo)
    assert any(RID in x and f"{RID}.e1" in x and "may only gain corrections" in x for x in e), e


def test_completed_record_can_gain_corrections(grepo):
    p = write_record(grepo)
    commit(grepo)
    mutate(p, lambda d: d.update(corrections=[{"supersedes": f"{RID}.e1", "reason": "r"}]))
    assert validate.validate(grepo).ok


def test_corrections_cannot_be_edited(grepo):
    p = write_record(grepo, corrections=[{"supersedes": f"{RID}.e1", "reason": "r"}])
    commit(grepo)
    mutate(p, lambda d: d["corrections"][0].update(reason="other"))
    assert any("corrections may not be edited" in x for x in errs(grepo))


def test_interrupted_pending_edit_blocked(grepo):
    p = write_record(grepo, status="interrupted", pending=[{"competency": "py.basics", "kind": "exercise"}])
    commit(grepo)
    mutate(p, lambda d: d.update(pending=[]))
    e = errs(grepo)
    assert any(RID in x and "interrupted" in x for x in e), e


def test_closed_narrative_edit_blocked(grepo):
    p = write_record(grepo)
    commit(grepo)
    d, b = frontmatter.load(p)
    frontmatter.write(p, d, b + "more\n")
    assert any("narrative may not change" in x for x in errs(grepo))


def test_in_progress_may_change(grepo):
    p = write_record(grepo, status="in-progress", ended="__drop__")
    commit(grepo)
    mutate(p, lambda d: d.update(objectives=["new"], next="n"))
    assert validate.validate(grepo).ok


def test_in_progress_may_close(grepo):
    p = write_record(grepo, status="in-progress", ended="__drop__")
    commit(grepo)
    mutate(p, lambda d: d.update(status="completed", ended="2026-12-08T19:00"))
    assert validate.validate(grepo).ok


def test_committed_evidence_timestamp_cannot_change(grepo):
    p = write_record(grepo, status="in-progress", ended="__drop__")
    commit(grepo)
    mutate(p, lambda d: d["evidence"][0].update(at="2026-12-09T09:00"))
    e = errs(grepo)
    assert any(RID in x and f"{RID}.e1" in x and "timestamp" in x for x in e), e


def test_committed_started_cannot_change(grepo):
    p = write_record(grepo, status="in-progress", ended="__drop__")
    commit(grepo)
    mutate(p, lambda d: d.update(started="2026-12-08T17:00"))
    assert any("'started'" in x for x in errs(grepo))


def test_committed_ended_cannot_change_after_stamp(grepo):
    p = write_record(grepo, status="in-progress", ended="2026-12-08T19:00")
    commit(grepo)
    mutate(p, lambda d: d.update(ended="2026-12-08T19:30"))
    assert any("'ended'" in x for x in errs(grepo))


def test_in_progress_new_evidence_allowed(grepo):
    p = write_record(grepo, status="in-progress", ended="__drop__")
    commit(grepo)
    mutate(p, lambda d: d["evidence"].append(ev(RID, 2, at="2026-12-09T09:00")))
    assert validate.validate(grepo).ok


def test_deleting_committed_record_blocked(grepo):
    p = write_record(grepo)
    commit(grepo)
    p.unlink()
    assert any("deleted" in x for x in errs(grepo))


def test_new_uncommitted_record_free(grepo):
    write_record(grepo, "2026-12-07-01")
    commit(grepo)
    write_record(grepo, "2026-12-08-01")
    assert validate.validate(grepo).ok


def test_no_git_repo_skips_history(repo):
    write_record(repo)
    assert validate.validate(repo).ok
