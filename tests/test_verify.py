import textwrap

import pytest

import helpers
from academy import cli, exercises, frontmatter, verify
from academy.errors import AcademyError

SECRET = "424242424242"
NOW = "2026-12-08T11:00"


def make(repo, kind="coding", *, starter, reference, visible, hidden=None, bench=None, verify_yaml=None, requires=None):
    ref = exercises.new_exercise(repo, "python", now="2026-12-08T10:00")
    folder = repo / "exercises" / ref
    xid = folder.name
    d, b = frontmatter.load(folder / "README.md")
    d.update(kind=kind, difficulty="medium", competencies=["py.basics"], title="Synthetic", time_limit_min=None, requires=requires or [])
    frontmatter.write(folder / "README.md", d, b)
    sealed = repo / ".sealed" / xid
    (folder / "solution.py").write_text(textwrap.dedent(starter))
    (folder / "tests").mkdir()
    (folder / "tests" / "test_visible.py").write_text(textwrap.dedent(visible))
    (sealed / "reference").mkdir()
    (sealed / "reference" / "solution.py").write_text(textwrap.dedent(reference))
    if hidden:
        (sealed / "tests").mkdir()
        (sealed / "tests" / "test_hidden.py").write_text(textwrap.dedent(hidden))
    if bench:
        (sealed / "benchmark").mkdir()
        (sealed / "benchmark" / "test_bench.py").write_text(textwrap.dedent(bench))
    if verify_yaml:
        (sealed / "verify.yaml").write_text(verify_yaml)
    return ref, folder, sealed


GOOD = "def add(a, b):\n    return a + b\n"
BAD = "def add(a, b):\n    return a - b\n"
VIS = "from solution import add\ndef test_one():\n    assert add(1, 2) == 3\n"
HID = f"from solution import add\ndef test_big():\n    assert add(400000000000, 24242424242) == {SECRET}\n"


def verified(folder):
    return frontmatter.load(folder / "README.md")[0]["verified_at"]


def run(repo, ref):
    return verify.verify(repo, ref, now=NOW)


def test_good_coding_exercise_is_verified_and_stamped(repo):
    ref, folder, _ = make(repo, starter=BAD, reference=GOOD, visible=VIS, hidden=HID)
    rep = run(repo, ref)
    assert rep.ok and verified(folder) == NOW


def test_wrong_hidden_test_is_caught(repo):
    wrong = "from solution import add\ndef test_big():\n    assert add(1, 1) == 3\n"
    ref, folder, _ = make(repo, starter=BAD, reference=GOOD, visible=VIS, hidden=wrong)
    rep = run(repo, ref)
    assert not rep.ok and verified(folder) is None
    assert any("reference passes" in c.name and not c.ok for c in rep.checks)


def test_starter_that_already_passes_is_caught(repo):
    ref, folder, _ = make(repo, starter=GOOD, reference=GOOD, visible=VIS, hidden=HID)
    rep = run(repo, ref)
    assert not rep.ok and verified(folder) is None
    assert any(c.name == "starter fails at least one test" and not c.ok for c in rep.checks)


def test_starter_with_syntax_error_is_not_a_failing_test(repo):
    ref, _, _ = make(repo, starter="def add(a, b:\n", reference=GOOD, visible=VIS)
    rep = run(repo, ref)
    assert not rep.ok and any(c.name == "starter fails at least one test" and not c.ok for c in rep.checks)


def test_output_never_contains_test_source_or_expected_values(repo, capsys):
    ref, _, _ = make(repo, starter=BAD, reference=GOOD, visible=VIS, hidden=HID)
    assert cli.main(["--repo", str(repo), "exercise", "verify", ref, "--now", NOW]) == 0
    out = capsys.readouterr().out
    assert SECRET not in out and "assert" not in out and "400000000000" not in out
    assert "PASS" in out and "verified" in out


def test_failing_run_output_also_hides_content(repo, capsys):
    wrong = f"from solution import add\ndef test_big():\n    assert add(1, 1) == {SECRET}\n"
    ref, _, _ = make(repo, starter=BAD, reference=GOOD, visible=VIS, hidden=wrong)
    assert cli.main(["--repo", str(repo), "exercise", "verify", ref, "--now", NOW]) == 1
    out = capsys.readouterr().out
    assert SECRET not in out and "FAIL" in out and "NOT verified" in out


def test_debugging_needs_reproducing_symptom(repo):
    sym_ok, folder, _ = make(repo, "debugging", starter=BAD, reference=GOOD, visible=VIS,
                             verify_yaml="symptom_test: test_one\n")
    assert run(repo, sym_ok).ok
    ref2, f2, _ = make(repo, "debugging", starter=GOOD, reference=GOOD, visible=VIS, verify_yaml="symptom_test: test_one\n")
    rep = run(repo, ref2)
    assert not rep.ok and any(c.name == "starter shows the stated symptom" and not c.ok for c in rep.checks)


def test_debugging_without_declared_symptom_fails(repo):
    ref, _, _ = make(repo, "debugging", starter=BAD, reference=GOOD, visible=VIS)
    assert not run(repo, ref).ok


def test_refactoring_starter_and_reference_both_pass(repo):
    ref, folder, _ = make(repo, "refactoring", starter=GOOD, reference=GOOD, visible=VIS)
    assert run(repo, ref).ok
    ref2, _, _ = make(repo, "refactoring", starter=BAD, reference=GOOD, visible=VIS)
    assert not run(repo, ref2).ok


def test_performance_starter_fails_benchmark_reference_passes(repo):
    slow = "import time\ndef add(a, b):\n    time.sleep(0.3)\n    return a + b\n"
    bench = "import time\nfrom solution import add\ndef test_speed():\n    t = time.perf_counter()\n    add(1, 2)\n    assert time.perf_counter() - t < 0.1\n"
    ref, folder, _ = make(repo, "performance", starter=slow, reference=GOOD, visible=VIS, bench=bench)
    assert run(repo, ref).ok
    ref2, folder2, _ = make(repo, "performance", starter=GOOD, reference=GOOD, visible=VIS, bench=bench)
    rep = run(repo, ref2)
    assert not rep.ok and verified(folder2) is None


def test_non_executable_kinds_need_sealed_files(repo):
    for kind, files in (("code-review", ["rubric.md", "planted-issues.md"]), ("agentic", ["rubric.md", "trap-notes.md"]),
                        ("conceptual", ["rubric.md"]), ("design", ["rubric.md"]), ("incident", ["rubric.md"])):
        ref = exercises.new_exercise(repo, "python", now="2026-12-08T10:00")
        folder = repo / "exercises" / ref
        d, b = frontmatter.load(folder / "README.md")
        d.update(kind=kind, difficulty="medium", competencies=["py.basics"], title="x")
        frontmatter.write(folder / "README.md", d, b)
        assert not run(repo, ref).ok                       # nothing sealed yet
        for f in files:
            (repo / ".sealed" / folder.name / f).write_text("rubric text")
        assert run(repo, ref).ok and verified(folder)
        (repo / ".sealed" / folder.name / files[-1]).write_text("   \n")
        assert not run(repo, ref).ok and verified(folder) is None     # empty rubric clears the stamp


def test_unauthored_exercise_refused(repo):
    ref = exercises.new_exercise(repo, "python", now=NOW)
    with pytest.raises(AcademyError):
        run(repo, ref)


def test_package_outside_set_fails_readme_check(repo):
    ref, folder, _ = make(repo, starter=BAD, reference=GOOD, visible=VIS, requires=["numpy"])
    rep = run(repo, ref)
    assert not rep.ok and any(c.name == "README front matter is valid" and not c.ok for c in rep.checks)


def test_sql_needs_database(repo):
    ref, _, _ = make(repo, "sql", starter=BAD, reference=GOOD, visible=VIS)
    with pytest.raises(AcademyError, match="PostgreSQL"):
        run(repo, ref)


def test_evidence_requires_verified_at_end_to_end(repo):
    """Before verification evidence is rejected; after it, accepted."""
    from academy import validate
    from helpers import ev, write_record
    ref, folder, _ = make(repo, starter=BAD, reference=GOOD, visible=VIS, hidden=HID)
    write_record(repo, evidence=[ev("2026-12-08-01", 1, exercise=ref, attempt=1)])
    assert any("verified_at" in e for e in validate.validate(repo).errors)
    assert run(repo, ref).ok
    assert validate.validate(repo).ok
