import pytest

from academy import config, frontmatter
from academy.errors import ParseError
from academy.repo import ROOT

GOOD = "---\nschema: 1\nid: a\n---\nbody text\n"


def test_load_valid(tmp_path):
    p = tmp_path / "r.md"
    p.write_text(GOOD)
    data, body = frontmatter.load(p)
    assert data == {"schema": 1, "id": "a"} and body == "body text\n"


def test_missing_front_matter(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("no front matter\n")
    with pytest.raises(ParseError) as e:
        frontmatter.load(p)
    assert str(p) in str(e.value) and ":1:" in str(e.value)


def test_unclosed(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("---\nschema: 1\n")
    with pytest.raises(ParseError, match="not closed"):
        frontmatter.load(p)


def test_malformed_yaml_reports_line(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("---\nschema: 1\nbad: [unclosed\nnext: 2\n---\n")
    with pytest.raises(ParseError) as e:
        frontmatter.load(p)
    assert e.value.line is not None and str(p) in str(e.value)


def test_non_mapping(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("---\n- a\n- b\n---\n")
    with pytest.raises(ParseError, match="mapping"):
        frontmatter.load(p)


def test_roundtrip():
    text = frontmatter.dump({"schema": 1, "xs": [1, 2]}, "hi\n")
    data, body, _ = frontmatter.split(text)
    assert data == {"schema": 1, "xs": [1, 2]} and body == "hi\n"


def test_missing_file(tmp_path):
    with pytest.raises(ParseError, match="not found"):
        frontmatter.load(tmp_path / "nope.md")


def test_repo_root_found_from_package_location(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # a different folder must not matter
    assert (ROOT / "academy.yaml").exists()


def test_academy_yaml_loads():
    cfg = config.load()
    assert cfg["scoring"]["window"] == 6
    assert cfg["scoring"]["k"][4] == 3
    assert cfg["scheduling"]["sr_ladder_days"][-1] == 120
    assert cfg["ranking"]["difficulty_time_limits_min"] == {"easy": 20, "medium": 35, "hard": 50}
    for key in ["state_branch", "workspaces_dir", "claude_md_budget", "calibration_exclusions"]:
        assert key in cfg


def test_config_missing_section(tmp_path):
    (tmp_path / "academy.yaml").write_text("schema: 1\n")
    with pytest.raises(ParseError, match="missing section"):
        config.load(tmp_path)


def test_catalog_and_exercise_loaders(tmp_path):
    (tmp_path / "curriculum").mkdir()
    (tmp_path / "curriculum" / "python.md").write_text(
        "---\ntrack: python\ntier: A\ncompetencies:\n  - {id: py.a, title: A, core: true, phase: 1, prereqs: []}\n---\n")
    (tmp_path / "curriculum" / "roadmap.md").write_text("# roadmap\n")
    (tmp_path / "exercises" / "python" / "ex1").mkdir(parents=True)
    (tmp_path / "exercises" / "python" / "ex1" / "README.md").write_text("---\nschema: 1\nid: ex1\n---\n")
    from academy import store
    cat = store.load_catalog(tmp_path)
    assert cat.competencies["py.a"]["track"] == "python"
    assert "python/ex1" in store.load_exercises(tmp_path)
    assert store.load_records(tmp_path) == [] and store.load_profile(tmp_path) is None
    assert store.load_clock(tmp_path) == {}
