import os
import shutil
import subprocess

import pytest

import helpers
from helpers import write_exercise
from academy import cli, db, exercises
from academy.errors import AcademyError


class FakeConn:
    def __init__(self, log):
        self.log = log

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, *a):
        self.log.append(sql.strip())


def test_compose_file_matches_design():
    import yaml
    from academy.repo import ROOT
    c = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
    svc = c["services"]["postgres"]
    assert svc["image"] == "postgres:16" and any("54329:5432" in p for p in svc["ports"])
    assert "academy-pgdata" in c["volumes"] and any("academy-pgdata" in v for v in svc["volumes"])


def test_schema_name_is_per_exercise():
    assert db.schema_name("databases/ex-2026-12-08-01") == "ex_2026_12_08_01"
    assert db.schema_name("ex-2026-12-08-02") == "ex_2026_12_08_02"


def test_status_down_when_unreachable(monkeypatch):
    monkeypatch.delenv("ACADEMY_DB_STATUS", raising=False)
    monkeypatch.setenv("ACADEMY_DB_URL", "postgresql://academy:academy@127.0.0.1:1/academy")
    assert db.status() == "down"


def test_status_override_for_tests(monkeypatch):
    monkeypatch.setenv("ACADEMY_DB_STATUS", "up")
    assert db.is_up() is True
    monkeypatch.setenv("ACADEMY_DB_STATUS", "down")
    assert db.is_up() is False


def sql_exercise(repo, xid="ex-2026-12-08-01", body="create table t(a int);\ninsert into t values (1);"):
    ref = write_exercise(repo, "databases", xid=xid, kind="sql", competencies=["db.basics"])
    (repo / "exercises" / ref / "setup.sql").write_text(body)
    return ref


def test_reset_one_exercise_touches_only_its_schema(repo, monkeypatch):
    monkeypatch.setenv("ACADEMY_DB_STATUS", "up")
    a, b = sql_exercise(repo), sql_exercise(repo, "ex-2026-12-08-02")
    log = []
    msg = db.reset(repo, a, connect=lambda: FakeConn(log))
    joined = " | ".join(log)
    assert 'drop schema if exists "ex_2026_12_08_01" cascade' in joined and 'create schema "ex_2026_12_08_01"' in joined
    assert "create table t" in joined and "ex_2026_12_08_02" not in joined and "restored" in msg


def test_reset_requires_db_up_and_setup_sql(repo, monkeypatch):
    monkeypatch.setenv("ACADEMY_DB_STATUS", "down")
    ref = sql_exercise(repo)
    with pytest.raises(AcademyError, match="not running"):
        db.reset(repo, ref)
    monkeypatch.setenv("ACADEMY_DB_STATUS", "up")
    (repo / "exercises" / ref / "setup.sql").unlink()
    with pytest.raises(AcademyError, match="setup.sql"):
        db.reset(repo, ref, connect=lambda: FakeConn([]))


def test_up_waits_for_readiness_and_down_keeps_volume(repo, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda n: "docker")
    calls = []

    class P:
        returncode = 0

    def runner(cmd, **kw):
        calls.append(cmd)
        return P()

    states = iter([False, False, True])
    monkeypatch.setattr(db, "is_up", lambda connect=None: next(states))
    assert "up on" in db.up(repo, runner=runner, sleep=lambda s: None)
    assert calls[0][-3:] == ["up", "-d"][-3:] or calls[0][-2:] == ["up", "-d"]
    db.down(repo, runner=runner)
    assert calls[1][-1] == "down" and "-v" not in calls[1]


def test_full_reset_removes_the_volume(repo, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda n: "docker")
    monkeypatch.setenv("ACADEMY_DB_STATUS", "up")
    calls = []

    class P:
        returncode = 0

    db.reset(repo, None, runner=lambda c, **k: (calls.append(c), P())[1], sleep=lambda s: None)
    assert calls[0][-2:] == ["down", "-v"]


def test_docker_absent_is_a_clear_optional_message(repo, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda n: None)
    with pytest.raises(AcademyError, match="optional"):
        db.up(repo)


def test_cli_status_exit_zero_even_when_down(repo, monkeypatch, capsys):
    monkeypatch.setenv("ACADEMY_DB_STATUS", "down")
    assert cli.main(["--repo", str(repo), "db", "status"]) == 0
    assert "optional service" in capsys.readouterr().out


def test_sql_exercise_tests_refuse_while_db_is_down(repo, monkeypatch):
    from academy import runner
    monkeypatch.setenv("ACADEMY_DB_STATUS", "down")
    ref = sql_exercise(repo)
    (repo / "exercises" / ref / "tests").mkdir()
    (repo / "exercises" / ref / "tests" / "test_x.py").write_text("def test_x():\n    assert True\n")
    with pytest.raises(AcademyError, match="PostgreSQL"):
        runner.run_exercise_tests(repo, ref)


@pytest.mark.skipif(not (shutil.which("docker") and subprocess.run(["docker", "info"], capture_output=True).returncode == 0),
                    reason="Docker is not running")
def test_live_up_status_reset_down(repo):
    shutil.copy(__import__("academy.repo", fromlist=["ROOT"]).ROOT / "docker-compose.yml", repo / "docker-compose.yml")
    ref = sql_exercise(repo)
    db.up(repo)
    assert db.status() == "up"
    db.reset(repo, ref)
    db.down(repo)
    assert db.status() == "down"
