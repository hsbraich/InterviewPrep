"""The synthetic calibration set is well formed and excluded from training (D13)."""
import yaml

from academy import frontmatter
from academy.repo import ROOT

DIR = ROOT / "tests" / "calibration"
FILES = sorted(DIR.glob("cal-*.md"))


def load(f):
    return frontmatter.load(f)


def test_about_ten_samples_covering_levels_and_kinds():
    assert 9 <= len(FILES) <= 12
    ds = [load(f)[0] for f in FILES]
    levels = {l for d in ds for l in range(d["expected_level"][0], d["expected_level"][1] + 1)}
    assert {1, 2, 3, 4} <= levels
    assert len({d["kind"] for d in ds}) >= 5


def test_ranges_and_answers_are_valid():
    for f in FILES:
        d, body = load(f)
        lo, hi = d["expected_level"]
        assert 1 <= lo <= hi <= 5, f.name
        assert d["mode"] in ("independent", "guided", "ai-assisted")
        if d["mode"] == "guided":
            assert hi <= 3, f"{f.name}: guided evidence is capped at level 3"
        assert "## Learner answer" in body and len(body.split()) > 15


def test_every_problem_is_excluded_from_training():
    cfg = yaml.safe_load((ROOT / "academy.yaml").read_text(encoding="utf-8"))
    excl = set(cfg["calibration_exclusions"])
    assert {load(f)[0]["problem_key"] for f in FILES} <= excl
