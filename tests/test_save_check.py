import os
import subprocess
from pathlib import Path

import pytest

import helpers
from helpers import ev, write_record
from academy import checks, config, frontmatter, gitops, records

ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


@pytest.fixture(autouse=True)
def git_identity(monkeypatch):
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)


def git(repo, *a):
    p = subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout


@pytest.fixture
def grepo(repo):
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "init")
    return repo


def commits(repo):
    return int(git(repo, "rev-list", "--count", "HEAD").strip())


def do_save(repo, msg="note", **kw):
    lines = []
    rc = gitops.save(repo, msg, out=lines.append, now=kw.pop("now", "2026-12-08T19:00"), today=kw.pop("today", "2026-12-08"), **kw)
    return rc, lines


def test_one_commit_per_save_with_record_and_kind(grepo):
    p = records.new_record(grepo, "session", skill="practice", now="2026-12-08T18:00")
    before = commits(grepo)
    rc, lines = do_save(grepo, "first checkpoint")
    assert rc == 0 and commits(grepo) == before + 1
    msg = git(grepo, "log", "-1", "--format=%s").strip()
    assert msg.startswith("progress(2026-12-08-01): checkpoint") and "first checkpoint" in msg
    assert git(grepo, "status", "--porcelain").strip() == ""


def test_save_stamps_evidence_before_validating(grepo):
    p = records.new_record(grepo, "session", skill="practice", now="2026-12-08T18:00")
    d, b = frontmatter.load(p)
    e = ev(d["id"], 1)
    del e["at"]
    d["evidence"] = [e]
    frontmatter.write(p, d, b)
    assert do_save(grepo)[0] == 0
    assert frontmatter.load(p)[0]["evidence"][0]["at"] == "2026-12-08T19:00"


def test_invalid_state_blocks_commit(grepo):
    write_record(grepo, evidence=[ev("2026-12-08-01", 1, competency="py.nope")])
    before = commits(grepo)
    rc, lines = do_save(grepo)
    assert rc == 1 and commits(grepo) == before and any("unknown competency" in l for l in lines)


def test_no_changes_means_no_commit(grepo):
    write_record(grepo)
    assert do_save(grepo)[0] == 0
    before = commits(grepo)
    rc, lines = do_save(grepo)
    assert rc == 0 and commits(grepo) == before and any("nothing to commit" in l for l in lines)


def test_view_only_change_is_not_committed_alone_but_rides_the_next_save(grepo):
    write_record(grepo, "2026-12-01-01", type="assessment", subtype="baseline", skill="assess",
                 started="2026-12-01T09:00", ended="2026-12-01T12:00",
                 evidence=[ev("2026-12-01-01", 1, activity="assessment-item")])
    assert do_save(grepo, today="2026-12-08")[0] == 0
    before = commits(grepo)
    rc, lines = do_save(grepo, today="2026-12-09")          # a new day changes the dashboard only
    assert rc == 0 and commits(grepo) == before
    assert "progress/dashboard.md" in git(grepo, "status", "--porcelain")
    write_record(grepo, "2026-12-09-01")
    assert do_save(grepo, today="2026-12-09")[0] == 0 and commits(grepo) == before + 1
    assert git(grepo, "status", "--porcelain").strip() == ""     # the view change went with it


def test_wrong_branch_refused(grepo):
    git(grepo, "checkout", "-q", "-b", "feature")
    write_record(grepo)
    before = commits(grepo)
    rc, lines = do_save(grepo)
    assert rc == 1 and commits(grepo) == before and any("state branch 'main'" in l for l in lines)


def test_unrelated_staged_path_refused_and_named(grepo):
    write_record(grepo)
    (grepo / "stray.txt").write_text("x")
    git(grepo, "add", "stray.txt")
    before = commits(grepo)
    rc, lines = do_save(grepo)
    assert rc == 1 and commits(grepo) == before and any("stray.txt" in l for l in lines)


def test_commit_contains_only_state_paths(grepo):
    write_record(grepo)
    (grepo / "scratch.txt").write_text("unstaged development work")
    assert do_save(grepo)[0] == 0
    files = git(grepo, "show", "--name-only", "--format=").split()
    assert "scratch.txt" not in files and "sessions/2026/2026-12-08-01.md" in files
    assert "scratch.txt" in git(grepo, "status", "--porcelain")


def test_save_never_pushes(grepo, monkeypatch):
    calls = []
    real = gitops.git

    def spy(repo, *args, **kw):
        calls.append(args[0])
        return real(repo, *args, **kw)

    monkeypatch.setattr(gitops, "git", spy)
    write_record(grepo)
    do_save(grepo)
    assert "push" not in calls and "fetch" not in calls


def test_manual_commit_with_invalid_state_rejected_by_hook_command(grepo):
    """The pre-commit hook runs `validate`; here we check the command it relies on exits non-zero."""
    from academy import cli
    write_record(grepo, evidence=[ev("2026-12-08-01", 1, competency="py.nope")])
    assert cli.main(["--repo", str(grepo), "validate"]) == 1


# ---- check
def test_pytest_collects_tests_dir_only(tmp_path):
    r = tmp_path / "r"
    (r / "tests").mkdir(parents=True)
    (r / "exercises" / "x").mkdir(parents=True)
    (r / "pyproject.toml").write_text('[tool.pytest.ini_options]\ntestpaths = ["tests"]\n')
    (r / "tests" / "test_ok.py").write_text("def test_ok():\n    assert True\n")
    (r / "exercises" / "x" / "test_starter.py").write_text("def test_fails_by_design():\n    assert False\n")
    assert checks.run_pytest(r) == 0


def make_claude(repo, text):
    (repo / "CLAUDE.md").write_text(text, encoding="utf-8")


def test_claude_md_budget(repo):
    cfg = config.load(repo)
    make_claude(repo, "line\n" * 10)
    assert checks.claude_md_problems(repo, cfg) == []
    make_claude(repo, "line\n" * 51)
    assert any("51 lines" in p for p in checks.claude_md_problems(repo, cfg))
    make_claude(repo, "x" * 3100)
    assert any("bytes" in p for p in checks.claude_md_problems(repo, cfg))


def test_claude_md_rejects_at_imports(repo):
    cfg = config.load(repo)
    make_claude(repo, "Intro\n@docs/development.md\n")
    assert any("'@' imports" in p for p in checks.claude_md_problems(repo, cfg))
    make_claude(repo, "See `@docs/x.md` for nothing, and email a@b.c is not an import\n")
    assert checks.claude_md_problems(repo, cfg) == []


def test_no_nested_claude_md(repo):
    cfg = config.load(repo)
    make_claude(repo, "ok\n")
    (repo / "exercises" / "python").mkdir(parents=True, exist_ok=True)
    (repo / "exercises" / "python" / "CLAUDE.md").write_text("nested")
    assert any("nested CLAUDE.md" in p for p in checks.claude_md_problems(repo, cfg))


def test_skill_description_length(repo):
    cfg = config.load(repo)
    d = repo / ".claude" / "skills" / "demo"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: demo\ndescription: " + "x" * 201 + "\n---\nbody\n")
    assert any("201 characters" in p for p in checks.skill_problems(repo, cfg))
    (d / "SKILL.md").write_text("---\nname: demo\ndescription: Short one.\n---\nbody\n")
    assert checks.skill_problems(repo, cfg) == []


def test_check_command_reports_each_part(repo):
    make_claude(repo, "ok\n")
    lines = []
    assert checks.check(repo, skip_pytest=True, out=lines.append) == 0
    assert "validate: OK" in lines
