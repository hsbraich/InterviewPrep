import textwrap

import pytest

from helpers import write_exercise
from academy import cli, runner

SECRET = "987654321"


def build(repo, visible=None, hidden=None, files=None):
    ref = write_exercise(repo)
    folder = repo / "exercises" / ref
    (folder / "solution.py").write_text(files or "def add(a, b):\n    return a - b\n")
    (folder / "tests").mkdir()
    (folder / "tests" / "test_visible.py").write_text(textwrap.dedent(visible or """
        from solution import add
        def test_basic():
            assert add(1, 2) == 3
        def test_zero():
            assert add(0, 0) == 0
    """))
    sealed = repo / ".sealed" / "ex-2026-12-01-01" / "tests"
    sealed.mkdir(parents=True)
    (sealed / "test_hidden.py").write_text(textwrap.dedent(hidden or f"""
        from solution import add
        def test_hidden_large():
            assert add(500000000, 487654321) == {SECRET}
        def test_hidden_negative():
            assert add(-1, -2) == -3
    """))
    return ref


def run(repo, ref, hidden=False):
    return runner.run_exercise_tests(repo, ref, hidden=hidden)


def test_visible_tests_report_counts_and_names(repo):
    ref = build(repo)
    r = run(repo, ref)
    assert (r.passed, r.failed) == (1, 1) and r.failing == ["test_visible::test_basic" if False else r.failing[0]]
    assert "test_basic" in r.failing[0]


def test_hidden_run_merges_sealed_tests_in_a_copy(repo):
    ref = build(repo)
    before = sorted(p.name for p in (repo / "exercises" / ref).rglob("*") if p.is_file())
    r = run(repo, ref, hidden=True)
    assert r.collected == 4
    assert sorted(p.name for p in (repo / "exercises" / ref).rglob("*") if p.is_file()) == before     # nothing copied in
    assert not (repo / "exercises" / ref / "tests_hidden").exists()


def test_hidden_source_and_expected_values_never_appear_in_output(repo, capsys):
    ref = build(repo)
    assert cli.main(["--repo", str(repo), "test", ref, "--hidden"]) == 1
    out = capsys.readouterr().out
    assert SECRET not in out and "assert" not in out and "487654321" not in out and "500000000" not in out
    assert "failing:" in out and "test_hidden_large" in out and "passed" in out


def test_passing_solution_exits_zero(repo, capsys):
    ref = build(repo, files="def add(a, b):\n    return a + b\n")
    assert cli.main(["--repo", str(repo), "test", ref, "--hidden"]) == 0
    assert "4 passed, 0 failed" in capsys.readouterr().out


def test_missing_sealed_tests_is_an_error_not_a_crash(repo, capsys):
    ref = write_exercise(repo)
    (repo / "exercises" / ref / "tests").mkdir()
    (repo / "exercises" / ref / "tests" / "test_x.py").write_text("def test_x():\n    assert True\n")
    import shutil
    shutil.rmtree(repo / ".sealed" / "ex-2026-12-01-01")
    assert cli.main(["--repo", str(repo), "test", ref, "--hidden"]) == 1
    assert "unusable" in capsys.readouterr().err


def test_infinite_loop_times_out(repo):
    ref = build(repo, files="def add(a, b):\n    while True:\n        pass\n")
    import academy.runner as r
    res = r.run_exercise_tests(repo, ref, hidden=False, timeout=3)
    assert res.timed_out and not res.ok


def test_collection_error_does_not_leak_traceback(repo, capsys):
    ref = build(repo, files="def add(a, b:\n    return 1\n")      # syntax error
    assert cli.main(["--repo", str(repo), "test", ref]) == 1
    out = capsys.readouterr().out
    assert "SyntaxError" not in out and "Traceback" not in out


def test_review_folder_is_not_run(repo):
    ref = build(repo, files="def add(a, b):\n    return a + b\n")
    review = repo / "exercises" / ref / "review"
    review.mkdir()
    (review / "test_ref.py").write_text("def test_never():\n    assert False\n")
    assert run(repo, ref).ok
