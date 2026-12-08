"""Optional PostgreSQL service for SQL exercises (design D15). Nothing else in the academy depends on it."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from . import exercises
from .errors import AcademyError
from .repo import root as repo_root

DEFAULT_URL = "postgresql://academy:academy@127.0.0.1:54329/academy"


def url() -> str:
    return os.environ.get("ACADEMY_DB_URL", DEFAULT_URL)


def schema_name(ref: str) -> str:
    """`python/ex-2026-12-08-01` or `ex-2026-12-08-01` -> `ex_2026_12_08_01`."""
    return re.sub(r"[^a-z0-9]", "_", exercises.bare_id(ref).lower())


def _connect(timeout=3):
    import psycopg
    return psycopg.connect(url(), connect_timeout=timeout, autocommit=True)


def is_up(connect=None) -> bool:
    """True when PostgreSQL accepts connections. `ACADEMY_DB_STATUS=down|up` forces the answer (tests)."""
    forced = os.environ.get("ACADEMY_DB_STATUS")
    if forced in ("up", "down"):
        return forced == "up"
    try:
        with (connect or _connect)() as c:
            c.execute("select 1")
        return True
    except Exception:
        return False


def compose(repo, *args, runner=subprocess.run, **kw):
    if not shutil.which("docker"):
        raise AcademyError("Docker is not installed. PostgreSQL exercises are optional; everything else works without it.")
    return runner(["docker", "compose", "-f", str(repo_root(repo) / "docker-compose.yml"), *args],
                  capture_output=kw.pop("capture", False), text=True, **kw)


def up(repo, timeout=60, runner=subprocess.run, connect=None, sleep=time.sleep):
    p = compose(repo, "up", "-d", runner=runner)
    if p.returncode != 0:
        raise AcademyError("`docker compose up` failed. Is Docker Desktop running?")
    waited = 0
    while waited < timeout:
        if is_up(connect):
            return "PostgreSQL is up on 127.0.0.1:54329"
        sleep(1)
        waited += 1
    raise AcademyError("PostgreSQL did not become ready in time; check `docker compose logs postgres`")


def down(repo, runner=subprocess.run):
    p = compose(repo, "down", runner=runner)
    if p.returncode != 0:
        raise AcademyError("`docker compose down` failed")
    return "PostgreSQL stopped (data kept in the named volume)"


def status(connect=None) -> str:
    return "up" if is_up(connect) else "down"


def build_schema(ref, repo=None, connect=None) -> str:
    """Drop and rebuild the exercise's schema from its setup.sql. Other schemas are untouched."""
    folder = exercises.find(repo_root(repo), ref)
    setup = folder / "setup.sql"
    if not setup.is_file():
        raise AcademyError(f"{ref} has no setup.sql")
    schema = schema_name(ref)
    with (connect or _connect)() as conn:
        conn.execute(f'drop schema if exists "{schema}" cascade')
        conn.execute(f'create schema "{schema}"')
        conn.execute(f'set search_path to "{schema}"')
        conn.execute(setup.read_text(encoding="utf-8"))
    return schema


def reset(repo, ref=None, runner=subprocess.run, connect=None, sleep=time.sleep):
    if not is_up(connect):
        raise AcademyError("PostgreSQL is not running: `academy db up` first (optional service; needs Docker)")
    if ref:
        return f"schema {build_schema(ref, repo, connect)} restored from setup.sql"
    p = compose(repo, "down", "-v", runner=runner)
    if p.returncode != 0:
        raise AcademyError("could not remove the database volume")
    return "volume removed; " + up(repo, runner=runner, connect=connect, sleep=sleep)


def psql(repo, ref=None, runner=subprocess.call):
    args = ["exec", "postgres", "psql", "-U", "academy", "-d", "academy"]
    if ref:
        args += ["-c", f'set search_path to "{schema_name(ref)}"', "-c", "\\conninfo"]
    if not shutil.which("docker"):
        raise AcademyError("Docker is not installed")
    return runner(["docker", "compose", "-f", str(repo_root(repo) / "docker-compose.yml"), *args])


def env_for(ref) -> dict:
    """Environment a SQL exercise's pytest run receives."""
    return {"ACADEMY_DB_URL": url(), "ACADEMY_DB_SCHEMA": schema_name(ref)}
