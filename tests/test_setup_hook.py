import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import setup as academy_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True)


@pytest.fixture
def gitrepo(tmp_path):
    r = tmp_path / "wt"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    (r / "tools").mkdir()
    shutil.copy(ROOT / "tools" / "hook.py", r / "tools" / "hook.py")
    (r / "templates").mkdir()
    shutil.copy(ROOT / "templates" / "profile.md", r / "templates" / "profile.md")
    (r / "academy.yaml").write_text("workspaces_dir: %s\n" % (tmp_path / "ws").as_posix())
    return r


# ---- guard before setup
def run_hook(root, cmd):
    return subprocess.run([sys.executable, str(root / "tools" / "hook.py"), cmd], cwd=root, capture_output=True, text=True)


@pytest.mark.parametrize("cmd,code", [("brief", 0), ("tick", 0), ("validate", 1)])
def test_hook_before_setup_prints_one_line_and_creates_nothing(gitrepo, cmd, code):
    before = sorted(p.name for p in gitrepo.iterdir())
    p = run_hook(gitrepo, cmd)
    assert p.returncode == code
    assert len(p.stdout.strip().splitlines()) == 1 and "setup" in p.stdout
    assert sorted(p.name for p in gitrepo.iterdir()) == before          # nothing created, no .venv


def test_hook_with_missing_interpreter_behaves_like_before_setup(gitrepo):
    (gitrepo / ".academy-python").write_text(str(gitrepo / "nope" / "python.exe"))
    p = run_hook(gitrepo, "brief")
    assert p.returncode == 0 and "setup" in p.stdout


def test_hook_runs_environment_python_directly(gitrepo, monkeypatch):
    (gitrepo / ".academy-python").write_text(sys.executable)
    monkeypatch.setenv("PYTHONPATH", str(ROOT / "tools"))
    p = run_hook(gitrepo, "tick")
    assert p.returncode == 0                                             # tick is silent when nothing runs
    p = run_hook(gitrepo, "brief")
    assert p.returncode == 0 and p.stdout.startswith("Academy |")


def test_hook_rejects_unknown_command(gitrepo):
    assert run_hook(gitrepo, "pwn").returncode == 2


def test_hook_source_never_calls_pipenv():
    src = (ROOT / "tools" / "hook.py").read_text()
    code = "\n".join(l for l in src.splitlines() if not l.strip().startswith(("#", '"""')) and "pipenv run" not in l.split("#")[0][:0])
    assert "subprocess.call([str(py)" in src
    assert 'pipenv", "run"' not in src and "'pipenv'" not in src


# ---- setup pieces
def test_install_hook_is_idempotent(gitrepo):
    academy_setup.install_hook(gitrepo)
    academy_setup.install_hook(gitrepo)
    text = (gitrepo / ".git" / "hooks" / "pre-commit").read_text()
    assert text.count(academy_setup.MARK_BEGIN) == 1 and "tools/hook.py validate" in text
    assert text.startswith("#!/bin/sh")


def test_install_hook_keeps_existing_content(gitrepo):
    h = gitrepo / ".git" / "hooks"
    h.mkdir(exist_ok=True)
    (h / "pre-commit").write_text("#!/bin/sh\necho mine\n")
    academy_setup.install_hook(gitrepo)
    t = (h / "pre-commit").read_text()
    assert "echo mine" in t and academy_setup.MARK_BEGIN in t


def test_pre_commit_blocks_commit_before_setup_and_names_setup(gitrepo):
    academy_setup.install_hook(gitrepo)
    (gitrepo / "x.txt").write_text("x")
    git(gitrepo, "add", "x.txt")
    p = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "m"], cwd=gitrepo, capture_output=True, text=True)
    assert p.returncode != 0 and "setup" in (p.stdout + p.stderr)


def test_second_worktree_needs_its_own_setup_run(gitrepo, tmp_path, monkeypatch):
    """The hook runs from the committing worktree's root, so each worktree needs its own setup run."""
    (gitrepo / "a.txt").write_text("a")
    git(gitrepo, "add", "-A")
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"], cwd=gitrepo, check=True, capture_output=True)
    academy_setup.install_hook(gitrepo)
    wt2 = tmp_path / "wt2"
    git(gitrepo, "worktree", "add", "-q", "-b", "feature", str(wt2))
    (wt2 / "b.txt").write_text("b")
    git(wt2, "add", "b.txt")
    p = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "dev"], cwd=wt2, capture_output=True, text=True)
    assert p.returncode != 0 and "setup" in (p.stdout + p.stderr)       # the shared hook looked in wt2, which has no env yet
    (wt2 / ".academy-python").write_text(sys.executable)


def test_profile_created_once_and_never_overwritten(gitrepo):
    assert "created" in academy_setup.ensure_profile(gitrepo)
    p = gitrepo / "progress" / "profile.md"
    p.write_text("---\nschema: 1\nmine: true\n---\n")
    assert "unchanged" in academy_setup.ensure_profile(gitrepo)
    assert "mine: true" in p.read_text()


def test_local_settings_merge_without_duplicates(gitrepo, tmp_path):
    ws = tmp_path / "ws"
    p = gitrepo / ".claude" / "settings.local.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"permissions": {"allow": ["Bash(ls)"], "additionalDirectories": ["/other"]}, "x": 1}))
    academy_setup.write_local_settings(gitrepo, ws)
    academy_setup.write_local_settings(gitrepo, ws)
    d = json.loads(p.read_text())
    assert d["permissions"]["additionalDirectories"] == ["/other", str(ws)]
    assert d["permissions"]["allow"] == ["Bash(ls)"] and d["x"] == 1 and ws.is_dir()


def test_check_pipenv_message(capsys):
    assert academy_setup.check_pipenv(which=lambda n: None) is False
    assert "pip install" in capsys.readouterr().out


def test_settings_json_hooks_and_permissions():
    s = json.loads((ROOT / ".claude" / "settings.json").read_text())
    cmds = [h["command"] for ev in s["hooks"].values() for g in ev for h in g["hooks"]]
    assert all(c.startswith('cd "$CLAUDE_PROJECT_DIR" && python tools/hook.py ') for c in cmds) and len(cmds) == 2
    assert not any("pipenv run" in c for c in cmds)
    assert s["env"]["PIPENV_VERBOSITY"] == "-1" and s["env"]["PIPENV_MAX_DEPTH"] == "6"
    allow = s["permissions"]["allow"]
    assert "Bash(pipenv run academy:*)" in allow and all(f"{t}(.sealed/**)" in allow for t in ("Read", "Write", "Edit"))


def test_hooks_work_from_an_exercise_folder_and_show_the_timer(gitrepo, tmp_path, monkeypatch):
    """The configured hook command cd's to the project root first, so the tick line survives a shell cd."""
    import shutil as sh
    from academy import clock
    (gitrepo / ".academy-python").write_text(sys.executable)
    ex = gitrepo / "exercises" / "python" / "ex-1"
    ex.mkdir(parents=True)
    clock.timer_start(gitrepo, 35, "attempt", "2026-12-08T10:00")
    monkeypatch.setenv("PYTHONPATH", str(ROOT / "tools"))
    monkeypatch.setenv("ACADEMY_REPO", str(gitrepo))
    monkeypatch.setenv("ACADEMY_NOW", "2026-12-08T10:12")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", gitrepo.as_posix())
    bash = sh.which("bash")
    if not bash:
        pytest.skip("bash not available")
    cmd = 'cd "$CLAUDE_PROJECT_DIR" && python tools/hook.py tick'
    p = subprocess.run([bash, "-c", cmd], cwd=ex, capture_output=True, text=True)
    assert p.returncode == 0 and "timer 'attempt' 23 of 35 min left" in p.stdout, (p.stdout, p.stderr)


def test_pipenv_reports_no_environment_before_setup(gitrepo):
    """Before setup, running the hook must not make Pipenv create a virtualenv for the folder."""
    (gitrepo / "Pipfile").write_text('[[source]]\nurl = "https://pypi.org/simple"\nverify_ssl = true\nname = "pypi"\n[packages]\n[requires]\npython_version = "3.12"\n')
    run_hook(gitrepo, "brief")
    run_hook(gitrepo, "tick")
    p = subprocess.run(["pipenv", "--venv"], cwd=gitrepo, capture_output=True, text=True, env={**os.environ, "PIPENV_VERBOSITY": "-1"})
    assert p.returncode != 0 and "No virtualenv" in (p.stdout + p.stderr)
