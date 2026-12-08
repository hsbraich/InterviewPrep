import pytest

from helpers import ev, write_record
from academy import frontmatter, records, validate
from academy.errors import AcademyError

NOW = "2026-12-08T18:02"


def test_new_session_record_and_sequence(repo):
    p1 = records.new_record(repo, "session", skill="practice", now=NOW)
    p2 = records.new_record(repo, "session", skill="practice", now=NOW)
    assert p1.name == "2026-12-08-01.md" and p2.name == "2026-12-08-02.md"
    d, _ = frontmatter.load(p1)
    assert d["started"] == NOW and d["status"] == "in-progress" and d["schema"] == 1 and d["skill"] == "practice"
    assert validate.validate(repo).ok


def test_sequence_counts_every_record_type_that_day(repo):
    records.new_record(repo, "session", now=NOW)
    m = records.new_record(repo, "mock-interview", fmt="pair", now=NOW)
    assert m.name == "2026-12-08-02.md" and m.parent.name == "mock-interviews"
    a = records.new_record(repo, "assessment", subtype="weekly", now="2026-12-09T10:00")
    assert a.name == "2026-12-09-01.md" and a.parent.name == "weekly"


def test_baseline_path_and_single(repo):
    p = records.new_record(repo, "assessment", subtype="baseline", now=NOW)
    assert p.name == "baseline.md"
    with pytest.raises(AcademyError):
        records.new_record(repo, "assessment", subtype="baseline", now=NOW)


def test_bad_args(repo):
    with pytest.raises(AcademyError):
        records.new_record(repo, "nonsense")
    with pytest.raises(AcademyError):
        records.new_record(repo, "mock-interview")
    with pytest.raises(AcademyError):
        records.new_record(repo, "assessment")


def test_stamping_only_unstamped_entries(repo):
    e1 = ev("2026-12-08-01", 1, at="2026-12-08T18:47")
    e2 = ev("2026-12-08-01", 2)
    del e2["at"]
    write_record(repo, status="in-progress", ended="__drop__", evidence=[e1, e2])
    changed = records.stamp_all(repo, now="2026-12-10T09:30")
    assert changed == ["sessions/2026/2026-12-08-01.md"]
    d, _ = frontmatter.load(repo / changed[0])
    assert d["evidence"][0]["at"] == "2026-12-08T18:47"
    assert d["evidence"][1]["at"] == "2026-12-10T09:30"
    assert "ended" not in d or d["ended"] is None


def test_ended_stamped_only_when_status_leaves_in_progress(repo):
    p = write_record(repo, status="in-progress", ended="__drop__")
    assert records.stamp_all(repo, now="2026-12-10T09:30") == []
    d, b = frontmatter.load(p)
    d["status"] = "completed"
    frontmatter.write(p, d, b)
    assert records.stamp_all(repo, now="2026-12-10T09:30") == ["sessions/2026/2026-12-08-01.md"]
    assert frontmatter.load(p)[0]["ended"] == "2026-12-10T09:30"
    assert records.stamp_all(repo, now="2026-12-11T09:30") == []   # idempotent


def test_resumed_record_dates_evidence_on_thursday(repo):
    """specs/learner-state: opened Monday, resumed Thursday; the item evaluated Thursday is dated Thursday."""
    p = records.new_record(repo, "session", skill="practice", now="2026-12-07T18:00")
    d, b = frontmatter.load(p)
    e = ev(d["id"], 1)
    del e["at"]
    d["evidence"].append(e)
    frontmatter.write(p, d, b)
    records.stamp_all(repo, now="2026-12-10T19:15")
    d, _ = frontmatter.load(p)
    assert d["started"] == "2026-12-07T18:00" and d["evidence"][0]["at"] == "2026-12-10T19:15"


def test_cli_record_new_and_validate(repo, capsys):
    from academy import cli
    assert cli.main(["--repo", str(repo), "record", "new", "session", "--skill", "practice", "--now", NOW]) == 0
    assert capsys.readouterr().out.strip() == "sessions/2026/2026-12-08-01.md"
    assert cli.main(["--repo", str(repo), "validate"]) == 0
