"""`academy exercise verify`: check an exercise against its own sealed material before it is presented (D13).

Prints only PASS/FAIL per check, never test source, expected values or assertion text.
"""
from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import exercises, runner, timeutil, validate as validate_mod
from .errors import AcademyError
from .repo import root as repo_root

EXECUTABLE = {"coding", "sql", "debugging", "refactoring", "performance"}
SEALED_FILES = {"code-review": ["rubric.md", "planted-issues.md"], "agentic": ["rubric.md", "trap-notes.md"]}


@dataclass
class Check:
    name: str
    ok: bool


@dataclass
class Report:
    checks: list = field(default_factory=list)

    def add(self, name, ok):
        self.checks.append(Check(name, bool(ok)))

    @property
    def ok(self):
        return bool(self.checks) and all(c.ok for c in self.checks)

    def lines(self):
        return [f"{'PASS' if c.ok else 'FAIL'}  {c.name}" for c in self.checks]


def _overlay(src: Path, dst: Path):
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=runner._ignore)


def _prepare(repo, folder, tmp, reference: bool, hidden: bool, benchmark: bool = False):
    work = runner.make_copy(folder, Path(tmp))
    sealed = repo / ".sealed" / folder.name
    if reference:
        _overlay(sealed / "reference", work)
    targets = ["tests"] if (work / "tests").is_dir() else []
    if hidden and (sealed / "tests").is_dir():
        _overlay(sealed / "tests", work / "tests_hidden")
        targets.append("tests_hidden")
    if benchmark and (sealed / "benchmark").is_dir():
        _overlay(sealed / "benchmark", work / "tests_benchmark")
        targets.append("tests_benchmark")
    return work, targets


def _run(repo, folder, reference, hidden=True, benchmark=False, only=None):
    extra = runner._db_env(folder, f"{folder.parent.name}/{folder.name}")
    with tempfile.TemporaryDirectory(prefix="academy-verify-") as tmp:
        work, targets = _prepare(repo, folder, tmp, reference, hidden, benchmark)
        if only:
            targets = only(work, targets)
        if not targets:
            return runner.Result()
        return runner.run_pytest(work, targets, extra_env=extra)


def db_available() -> bool:
    try:
        from . import db
    except ImportError:
        return False
    return db.is_up()


def verify(repo, ref, now=None, out=None) -> Report:
    repo = repo_root(repo)
    folder = exercises.find(repo, ref)
    xid = folder.name
    doc_data, _ = __import__("academy.frontmatter", fromlist=["load"]).load(folder / "README.md")
    kind = doc_data.get("kind")
    rep = Report()
    if kind is None:
        raise AcademyError(f"{ref} has no 'kind' yet: the README front matter must be authored before verification")
    sealed = repo / ".sealed" / xid
    rep.add("sealed folder exists", sealed.is_dir())
    if not sealed.is_dir():
        return _finish(repo, folder, rep, now)
    # README front matter must be valid (package set, calibration exclusions, competencies...)
    res = validate_mod.validate(repo)
    mine = [e for e in res.errors if xid in e and "evidence" not in e]
    rep.add("README front matter is valid", not mine)
    if kind in EXECUTABLE:
        if kind == "sql" and not db_available():
            raise AcademyError("SQL exercises need the PostgreSQL service to verify: run `academy db up` first")
        _verify_executable(repo, folder, sealed, kind, rep)
    else:
        files = SEALED_FILES.get(kind, ["rubric.md"])
        for f in files:
            p = sealed / f
            rep.add(f"sealed {f} exists and is not empty", p.is_file() and p.read_text(encoding="utf-8").strip() != "")
    return _finish(repo, folder, rep, now)


def _verify_executable(repo, folder, sealed, kind, rep):
    ref_res = _run(repo, folder, reference=True)
    if kind == "performance":
        bench = _run(repo, folder, reference=True, hidden=False, benchmark=True,
                     only=lambda w, t: ["tests_benchmark"] if "tests_benchmark" in t else [])
        rep.add("reference passes every functional test", ref_res.ok)
        rep.add("reference passes the sealed benchmark", bench.ok)
        starter = _run(repo, folder, reference=False, hidden=False, benchmark=True,
                       only=lambda w, t: ["tests_benchmark"] if "tests_benchmark" in t else [])
        rep.add("starter fails the sealed benchmark", starter.failed > 0 and starter.errors == 0 and not starter.timed_out)
        return
    rep.add("reference passes every visible and hidden test", ref_res.ok)
    starter = _run(repo, folder, reference=False)
    if kind in ("coding", "sql"):
        rep.add("starter fails at least one test", starter.failed > 0 and starter.errors == 0 and not starter.timed_out)
    elif kind == "refactoring":
        rep.add("starter passes every test (behaviour is already correct)", starter.ok)
    elif kind == "debugging":
        sym = _read_symptom(sealed)
        if sym is None:
            rep.add("a symptom is declared (sealed verify.yaml)", False)
        else:
            rep.add("starter shows the stated symptom", any(sym in n for n in starter.failing) and not starter.timed_out)


def _read_symptom(sealed: Path):
    p = sealed / "verify.yaml"
    if not p.is_file():
        return None
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    s = data.get("symptom_test")
    return str(s) if s else None


def _finish(repo, folder, rep: Report, now):
    stamp = timeutil.now_str(now)
    if rep.ok:
        exercises.update_readme(folder, verified_at=stamp)
    else:
        exercises.update_readme(folder, verified_at=None)
    return rep
