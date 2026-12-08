import pytest

import helpers
from helpers import write_exercise
from academy import cli, exercises, frontmatter, validate
from academy.errors import AcademyError

NOW = "2026-12-08T10:00"


def has(res, *needles):
    return any(all(n in e for n in needles) for e in res.errors)


def test_new_exercise_creates_both_folders_with_cli_id_and_created(repo):
    ref = exercises.new_exercise(repo, "algorithms", now=NOW)
    assert ref == "algorithms/ex-2026-12-08-01"
    d, _ = frontmatter.load(repo / "exercises" / "algorithms" / "ex-2026-12-08-01" / "README.md")
    assert d["created"] == NOW and d["schema"] == 1 and d["verified_at"] is None and d["compromised"] is False
    assert (repo / ".sealed" / "ex-2026-12-08-01").is_dir()
    assert exercises.new_exercise(repo, "python", now=NOW) == "python/ex-2026-12-08-02"      # sequence across tracks


def test_new_exercise_variant_of(repo):
    a = exercises.new_exercise(repo, "algorithms", now=NOW)
    b = exercises.new_exercise(repo, "algorithms", variant_of=a, now=NOW)
    d, _ = frontmatter.load(repo / "exercises" / b / "README.md")
    assert d["variant_of"] == "ex-2026-12-08-01"
    with pytest.raises(AcademyError):
        exercises.new_exercise(repo, "algorithms", variant_of="algorithms/ex-1999-01-01-01", now=NOW)


def test_new_exercise_unknown_track(repo):
    with pytest.raises(AcademyError):
        exercises.new_exercise(repo, "cooking", now=NOW)


def test_unauthored_exercise_validates_with_warning(repo):
    exercises.new_exercise(repo, "algorithms", now=NOW)
    r = validate.validate(repo)
    assert r.ok and any("not been authored" in w for w in r.warnings)


def test_compromise_stamps_time_and_blocks_unseen(repo):
    ref = write_exercise(repo)
    exercises.compromise(repo, ref, "saw the reference in a diff", now="2026-12-09T09:00")
    d, _ = frontmatter.load(repo / "exercises" / ref / "README.md")
    assert d["compromised"] is True and d["compromised_at"] == "2026-12-09T09:00"
    assert validate.validate(repo).ok
    exercises.compromise(repo, "ex-2026-12-01-01", "again", now="2026-12-09T10:00")        # bare id works too


def test_compromise_unknown_exercise(repo):
    with pytest.raises(AcademyError):
        exercises.compromise(repo, "python/ex-2000-01-01-01", "x")


def test_compromised_needs_timestamp(repo):
    write_exercise(repo, compromised=True)
    assert has(validate.validate(repo), "compromised_at")


# ---- README rules
def test_requires_limited_to_exercise_package_set(repo):
    write_exercise(repo, requires=["httpx", "numpy"])
    assert has(validate.validate(repo), "ex-2026-12-01-01", "numpy")


def test_requires_allows_the_set_and_extras_syntax(repo):
    write_exercise(repo, requires=["fastapi", "httpx>=0.27", "psycopg[binary]", "pytest-asyncio"])
    assert validate.validate(repo).ok


@pytest.mark.parametrize("field,value,needle", [
    ("kind", "origami", "kind must be one of"),
    ("difficulty", "brutal", "difficulty must be one of"),
    ("competencies", [], "at least one competency"),
    ("competencies", ["py.ghost"], "unknown competency"),
    ("time_limit_min", -5, "positive integer"),
    ("variant_of", "ex-1999-01-01-01", "variant_of"),
    ("created", None, "'created'"),
])
def test_readme_field_rules(repo, field, value, needle):
    write_exercise(repo, **{field: value})
    assert has(validate.validate(repo), needle)


def test_id_must_match_folder(repo):
    write_exercise(repo, id="ex-2026-12-01-09")
    assert has(validate.validate(repo), "does not match its folder")


def test_track_must_match_folder(repo):
    write_exercise(repo, track="databases") if False else None
    ref = write_exercise(repo)
    p = repo / "exercises" / ref / "README.md"
    d, b = frontmatter.load(p)
    d["track"] = "algorithms"
    frontmatter.write(p, d, b)
    assert has(validate.validate(repo), "does not match its folder")


def test_calibration_exclusion_rejected_by_source_or_title(repo):
    import re
    cfg = re.sub(r"^calibration_exclusions:.*$", 'calibration_exclusions: ["two-sum", "https://example.org/problems/merge"]',
                 (repo / "academy.yaml").read_text(), flags=re.M)
    (repo / "academy.yaml").write_text(cfg)
    write_exercise(repo, xid="ex-2026-12-01-01", title="Two-Sum variant")
    write_exercise(repo, xid="ex-2026-12-01-02", source="https://example.org/problems/merge")
    write_exercise(repo, xid="ex-2026-12-01-03", title="Different thing")
    r = validate.validate(repo)
    assert has(r, "ex-2026-12-01-01", "calibration exclusion") and has(r, "ex-2026-12-01-02", "calibration exclusion")
    assert not has(r, "ex-2026-12-01-03")


def test_cli_exercise_new_and_compromise(repo, capsys):
    base = ["--repo", str(repo)]
    assert cli.main(base + ["exercise", "new", "python", "--now", NOW]) == 0
    ref = capsys.readouterr().out.strip()
    assert ref == "python/ex-2026-12-08-01"
    assert cli.main(base + ["exercise", "compromise", ref, "--reason", "peeked", "--now", "2026-12-08T11:00"]) == 0
    assert "compromised at 2026-12-08T11:00" in capsys.readouterr().out


def test_exercise_template_is_valid_front_matter():
    from academy.repo import ROOT
    d, _ = frontmatter.load(ROOT / "templates" / "exercise.md")
    assert d["schema"] == 1 and d["verified_at"] is None and "ex-" in d["id"]
