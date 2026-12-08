"""Run exercise tests locally and report only counts and failing test names (design D13, D14)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from . import exercises, frontmatter
from .errors import AcademyError
from .repo import root as repo_root

DEFAULT_TIMEOUT = 120


@dataclass
class Result:
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    failing: list = field(default_factory=list)
    timed_out: bool = False
    collected: int = 0

    @property
    def ok(self):
        return not self.timed_out and self.failed == 0 and self.errors == 0 and self.collected > 0

    def summary(self):
        if self.timed_out:
            return "timed out (possible infinite loop)"
        return f"{self.passed} passed, {self.failed} failed" + (f", {self.errors} errors" if self.errors else "")


def _ignore(_dir, names):
    return [n for n in names if n in ("__pycache__", ".pytest_cache", "review", ".git")]


def make_copy(folder: Path, dest: Path) -> Path:
    target = dest / "work"
    shutil.copytree(folder, target, ignore=_ignore)
    return target


def run_pytest(workdir: Path, targets: list[str], timeout=DEFAULT_TIMEOUT, extra_env=None, pytest_args=None) -> Result:
    """Run pytest on `targets` (relative to workdir). Parses the JUnit XML only; never prints test output."""
    xml_path = workdir.parent / "junit.xml"
    cmd = [sys.executable, "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider", "--import-mode=importlib",
           f"--junit-xml={xml_path}", f"--rootdir={workdir}", "-o", "junit_family=xunit2", *(pytest_args or [])]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(workdir), os.environ.get("PYTHONPATH", "")]),
               PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTEST_ADDOPTS", None)
    env.update(extra_env or {})
    res = Result()
    try:
        subprocess.run(cmd, cwd=workdir, env=env, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        res.timed_out = True
        return res
    if not xml_path.exists():
        res.errors = 1
        res.failing.append("<collection error: the tests could not be run>")
        return res
    root = ET.parse(xml_path).getroot()
    for case in root.iter("testcase"):
        res.collected += 1
        name = f"{(case.get('classname') or '').split('.')[-1]}::{case.get('name')}" if case.get("classname") else case.get("name")
        if case.find("failure") is not None:
            res.failed += 1
            res.failing.append(name)
        elif case.find("error") is not None:
            res.errors += 1
            res.failing.append(name)
        elif case.find("skipped") is not None:
            res.skipped += 1
        else:
            res.passed += 1
    return res


def visible_dir(folder: Path):
    return "tests" if (folder / "tests").is_dir() else None


def run_exercise_tests(repo, ref, hidden=False, timeout=DEFAULT_TIMEOUT) -> Result:
    repo = repo_root(repo)
    folder = exercises.find(repo, ref)
    xid = folder.name
    if visible_dir(folder) is None and not hidden:
        raise AcademyError(f"{ref} has no tests/ folder")
    with tempfile.TemporaryDirectory(prefix="academy-") as tmp:
        work = make_copy(folder, Path(tmp))
        targets = ["tests"] if visible_dir(folder) else []
        if hidden:
            sealed = repo / ".sealed" / xid / "tests"
            if not sealed.is_dir():
                raise AcademyError(f"sealed tests for {ref} are missing (the exercise is unusable here)")
            shutil.copytree(sealed, work / "tests_hidden", ignore=_ignore)
            targets.append("tests_hidden")
        return run_pytest(work, targets, timeout, extra_env=_db_env(folder, ref))


def _db_env(folder, ref):
    try:
        kind = frontmatter.load(folder / "README.md")[0].get("kind")
    except Exception:
        return None
    if kind != "sql":
        return None
    from . import db
    if not db.is_up():
        raise AcademyError("SQL exercises need PostgreSQL: run `academy db up` (it is optional and needs Docker)")
    db.build_schema(ref)
    return db.env_for(ref)


def format_result(label: str, res: Result) -> list[str]:
    lines = [f"{label}: {res.summary()}"]
    for n in res.failing:
        lines.append(f"  failing: {n}")
    return lines
