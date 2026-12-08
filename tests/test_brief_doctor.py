import helpers
from helpers import ev, write_record
from academy import brief, cli, doctor, frontmatter, state
from datetime import date

TODAY = date(2026, 12, 20)


def text(repo):
    return brief.brief(repo, TODAY)


def baseline_done(repo):
    rid = "2026-12-01-01"
    write_record(repo, rid, type="assessment", subtype="baseline", skill="assess", started="2026-12-01T09:00",
                 ended="2026-12-01T12:00", evidence=[ev(rid, 1, activity="assessment-item", level=2)])


def test_brief_missing_profile_and_baseline(repo):
    out = text(repo)
    assert "Profile missing" in out and "run /assess baseline" in out
    assert len(out.splitlines()) <= 15


def test_brief_idle_state(repo):
    frontmatter.write(repo / "progress" / "profile.md", {"schema": 1, "availability": {}, "targets": {}})
    baseline_done(repo)
    out = text(repo)
    assert "mode: training" in out and "Checkpoint: none" in out and "Top recommendation:" in out
    assert "Profile missing" not in out and "day 20" in out


def test_brief_in_progress_checkpoint(repo):
    frontmatter.write(repo / "progress" / "profile.md", {"schema": 1, "availability": {}, "targets": {}})
    baseline_done(repo)
    write_record(repo, "2026-12-19-01", status="in-progress", ended="__drop__")
    frontmatter.write(repo / "progress" / "checkpoint.md", {"schema": 1, "state": "active", "session": "2026-12-19-01",
                      "skill": "practice", "resume": "Continue exercise ex-1, attempt 1"})
    out = text(repo)
    assert "Checkpoint ACTIVE: practice (2026-12-19-01) -> Continue exercise ex-1" in out
    assert "Offer to resume" in out


def test_brief_never_exceeds_15_lines(repo):
    baseline_done(repo)
    for i in range(30):
        write_record(repo, f"2026-12-{(i % 9) + 10:02d}-{i + 1:02d}", status="interrupted", evidence=[],
                     pending=[{"competency": "py.basics", "kind": "exercise"}], ended="2026-12-10T10:00")
    assert len(text(repo).splitlines()) <= 15


def test_brief_counts_pending(repo):
    baseline_done(repo)
    write_record(repo, "2026-12-10-01", status="interrupted", evidence=[], ended="2026-12-10T10:00",
                 pending=[{"competency": "algo.basics", "kind": "exercise"}])
    assert "1 pending items" in text(repo)


def test_cli_brief(repo, capsys):
    assert cli.main(["--repo", str(repo), "brief", "--today", "2026-12-20"]) == 0
    assert "Academy |" in capsys.readouterr().out


def test_doctor_missing_environment_is_a_failure(repo):
    items = doctor.run(repo, which=lambda n: None, runner=lambda c: (1, "x"))
    levels = {(l, n) for l, n, _ in items}
    assert ("fail", "pipenv") in levels and ("fail", "environment") in levels and ("optional", "docker") in levels


def test_doctor_docker_absent_is_optional_only(repo):
    (repo / ".academy-python").write_text(__import__("sys").executable)
    items = doctor.run(repo, which=lambda n: "x" if n == "pipenv" else None, runner=lambda c: (0, "git 2.x" if "--version" in c else "main"))
    docker = [i for i in items if i[1] == "docker"][0]
    assert docker[0] == "optional" and "not installed" in docker[2]
    assert not [i for i in items if i[0] == "fail" and i[1] in ("pipenv", "environment", "git")]


def test_doctor_warns_on_claude_md_in_workspace_parents(repo, tmp_path):
    ws = tmp_path / "parent" / "ws"
    ws.mkdir(parents=True)
    (tmp_path / "parent" / "CLAUDE.md").write_text("rules")
    import re
    cfg = re.sub(r"^workspaces_dir:.*$", f"workspaces_dir: {ws.as_posix()}", (repo / "academy.yaml").read_text(), flags=re.M)
    (repo / "academy.yaml").write_text(cfg)
    items = doctor.run(repo, which=lambda n: None, runner=lambda c: (1, ""))
    w = [i for i in items if i[1] == "workspaces"][0]
    assert w[0] == "warn" and "CLAUDE.md" in w[2]


def test_doctor_reports_missing_sealed_as_warning(repo):
    helpers.write_exercise(repo, sealed=False)
    items = doctor.run(repo, which=lambda n: None, runner=lambda c: (1, ""))
    s = [i for i in items if i[1] == "sealed"][0]
    assert s[0] == "warn"
    lines, rc = doctor.format_report([s])
    assert rc == 0
