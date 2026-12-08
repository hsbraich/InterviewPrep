"""`academy final`: refusal, loop record, counting rules, bars, retakes, pause, closing (D11). Synthetic fixtures only."""
from datetime import date, timedelta

import pytest

import helpers
from helpers import good_ratings, mock, write_record
from academy import cli, derived, frontmatter, gates, state, validate
from academy.errors import AcademyError
from test_gates import TODAY, baseline, full_ready, item, ready_learner

LOOP = "2026-12-02-05"


def open_loop(repo, started="2026-12-02T09:00"):
    write_record(repo, LOOP, type="assessment", subtype="final", skill="assess", status="in-progress",
                 started=started, ended="__drop__", evidence=[], mocks=[], result=None)


def fm(repo, rid, fmt, day, rating=4, difficulty=None, loop=LOOP):
    verdict = {4: "hire", 3: "lean-hire", 2: "no-hire"}[rating]
    mock(repo, rid, fmt, good_ratings(fmt, rating), verdict, started=f"{day}T10:00", ended=f"{day}T11:00",
         difficulty=difficulty, final_loop=loop)


def pass_all(repo, hard_rating=4, skip=None):
    plan = [("coding", "coding-medium", "medium"), ("coding", "coding-hard", "hard"), ("system-design", None, None),
            ("practical", None, None), ("pair", None, None), ("agentic", None, None), ("behavioral", None, None)]
    for n, (fmt, slot, diff) in enumerate(plan):
        if skip and (slot or fmt) == skip:
            continue
        r = hard_rating if slot == "coding-hard" else 4
        fm(repo, f"2026-12-0{3 + n % 5}-{10 + n}", fmt, f"2026-12-0{3 + n % 5}", rating=r, difficulty=diff)


def status(repo, today=TODAY):
    return gates.final_status(state.build(repo, today))


def test_start_refused_names_every_unmet_criterion(tmp_path):
    repo = helpers.make_repo(tmp_path)
    with pytest.raises(AcademyError) as e:
        gates.start_final(repo, state.build(repo, TODAY))
    msg = str(e.value)
    assert "unmet criteria" in msg and "databases: core competencies" in msg and "communication:" in msg


def test_cli_start_refused_exit_code(tmp_path, capsys):
    repo = helpers.make_repo(tmp_path)
    assert cli.main(["--repo", str(repo), "final", "start", "--today", "2026-12-08"]) == 1
    assert "unmet criteria" in capsys.readouterr().err


def test_start_opens_in_progress_loop_with_mocks_list(tmp_path):
    repo = full_ready(tmp_path)
    p = gates.start_final(repo, state.build(repo, TODAY), now="2026-12-08T09:00")
    d, _ = frontmatter.load(p)
    assert d["type"] == "assessment" and d["subtype"] == "final" and d["status"] == "in-progress" and d["mocks"] == []
    with pytest.raises(AcademyError, match="already in progress"):
        gates.start_final(repo, state.build(repo, TODAY))


def test_earlier_mock_does_not_count(tmp_path):
    repo = full_ready(tmp_path)
    fm(repo, "2026-12-01-01", "behavioral", "2026-12-01")      # before the loop started
    open_loop(repo)
    fs = status(repo)
    assert fs["slots"]["behavioral"]["status"] == "missing"
    mock(repo, "2026-12-04-01", "behavioral", good_ratings("behavioral"), "hire", started="2026-12-04T10:00",
         ended="2026-12-04T11:00", final_loop=None)               # does not name the loop
    assert status(repo)["slots"]["behavioral"]["status"] == "missing"


def test_all_pass_can_close_and_ready_derives(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    pass_all(repo)
    fs = status(repo)
    assert fs["can_close"] and all(s["status"] == "passed" for s in fs["slots"].values())
    gates.close_final(repo, state.build(repo, TODAY))
    d, _ = frontmatter.load(repo / "assessments" / "final" / f"{LOOP}.md")
    assert d["result"] == "passed" and d["status"] == "completed" and len(d["mocks"]) == 7
    from academy import records
    records.stamp_all(repo, now="2026-12-08T12:00")
    st = state.build(repo, TODAY)
    assert derived.mode(st) == "maintenance" and derived.readiness_status(st) == "ready"
    assert str(derived.passed_final(st).data["ended"]).startswith("2026-12-08")


def test_hard_coding_at_lean_hire_meets_requirement(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    pass_all(repo, hard_rating=3)
    fs = status(repo)
    assert fs["slots"]["coding-hard"]["status"] == "passed" and fs["slots"]["coding-hard"]["verdict"] == "lean-hire"
    assert fs["can_close"]


def test_one_mock_below_bar_blocks_close_and_names_the_format(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    pass_all(repo, skip="system-design")
    fm(repo, "2026-12-05-30", "system-design", "2026-12-05", rating=3)       # lean-hire is below the bar
    fs = status(repo)
    assert fs["slots"]["system-design"]["status"] == "failed" and not fs["can_close"]
    with pytest.raises(AcademyError, match="system-design"):
        gates.close_final(repo, state.build(repo, TODAY))


def test_retake_after_gap_passes_without_repeating_others(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    pass_all(repo, skip="system-design")
    fm(repo, "2026-12-05-30", "system-design", "2026-12-05", rating=3)
    loop = gates.open_loop(state.build(repo, date(2026, 12, 6)))["id"]
    with pytest.raises(AcademyError, match="retake allowed from 2026-12-08"):
        gates.check_can_start_mock(state.build(repo, date(2026, 12, 6)), loop, "system-design", None)
    gates.check_can_start_mock(state.build(repo, date(2026, 12, 8)), loop, "system-design", None)
    fm(repo, "2026-12-08-31", "system-design", "2026-12-08", rating=4)
    fs = status(repo)
    assert fs["slots"]["system-design"]["status"] == "passed" and fs["can_close"]


def test_passed_format_cannot_be_retaken_inside_window(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    pass_all(repo)
    with pytest.raises(AcademyError, match="already passed"):
        gates.check_can_start_mock(state.build(repo, TODAY), LOOP, "pair", None)


def test_coding_mock_needs_difficulty(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    with pytest.raises(AcademyError, match="--difficulty"):
        gates.check_can_start_mock(state.build(repo, TODAY), LOOP, "coding", None)


def test_pass_outside_window_expires_and_must_be_retaken(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo, started="2026-11-01T09:00")
    fm(repo, "2026-11-02-01", "behavioral", "2026-11-02")
    pass_all(repo, skip="behavioral")
    fs = status(repo)
    assert fs["slots"]["behavioral"]["status"] == "expired" and not fs["can_close"]


def test_non_mock_failure_pauses_loop_and_keeps_pass_dates(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    for n, (fmt, d) in enumerate([("system-design", None), ("practical", None), ("pair", None)]):
        fm(repo, f"2026-12-03-0{n + 1}", fmt, "2026-12-03")
    # a retention check lowers a databases core competency during the loop
    write_record(repo, "2026-12-07-01", started="2026-12-07T09:00", ended="2026-12-07T10:00",
                 evidence=[item("2026-12-07-01", 1, "db.basics", date(2026, 12, 7), level=2, activity="retention-check")])
    fs = status(repo)
    assert fs["paused"] and any("db.basics" in u for u in fs["unmet"])
    with pytest.raises(AcademyError, match="paused"):
        gates.check_can_start_mock(state.build(repo, TODAY), LOOP, "agentic", None)
    assert fs["slots"]["pair"]["status"] == "passed" and fs["slots"]["pair"]["date"] == "2026-12-03"
    assert not fs["can_close"]


def test_abandon_closes_without_readiness(tmp_path):
    repo = full_ready(tmp_path)
    open_loop(repo)
    gates.close_final(repo, state.build(repo, TODAY), abandon=True)
    d, _ = frontmatter.load(repo / "assessments" / "final" / f"{LOOP}.md")
    assert d["result"] == "abandoned"
    assert derived.mode(state.build(repo, TODAY)) == "training"


def test_unsupported_pass_rejected_by_validation(tmp_path):
    repo = full_ready(tmp_path)
    write_record(repo, LOOP, type="assessment", subtype="final", skill="assess", status="completed", result="passed",
                 started="2026-12-02T09:00", ended="2026-12-08T09:00", evidence=[], mocks=[])
    for n, (fmt, diff) in enumerate([("coding", "medium"), ("coding", "hard"), ("system-design", None), ("practical", None),
                                     ("pair", None), ("behavioral", None)]):          # no agentic
        fm(repo, f"2026-12-0{3 + n % 4}-{10 + n}", fmt, f"2026-12-0{3 + n % 4}", difficulty=diff)
    res = validate.validate(repo)
    assert any("agentic" in m for m in [str(e) for e in res.errors])


def test_cli_record_new_mock_enforces_loop_rules(tmp_path, capsys):
    repo = full_ready(tmp_path)
    open_loop(repo)
    base = ["--repo", str(repo), "record", "new", "mock-interview", "--final-loop", LOOP, "--today", "2026-12-08",
            "--now", "2026-12-08T10:00"]
    assert cli.main(base + ["--format", "coding"]) == 1
    assert "--difficulty" in capsys.readouterr().err
    assert cli.main(base + ["--format", "coding", "--difficulty", "hard"]) == 0
    d, _ = frontmatter.load(next((repo / "assessments" / "mock-interviews").glob("2026-12-08-*.md")))
    assert d["final_loop"] == LOOP and d["difficulty"] == "hard"


def test_final_status_cli_text(tmp_path, capsys):
    repo = full_ready(tmp_path)
    open_loop(repo)
    assert cli.main(["--repo", str(repo), "final", "--today", "2026-12-08"]) == 0
    out = capsys.readouterr().out
    assert "in progress" in out and "system-design: missing" in out
