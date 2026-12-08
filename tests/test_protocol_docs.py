import re

from academy import consts
from academy.repo import ROOT

EVAL = (ROOT / "protocols" / "evaluation.md").read_text(encoding="utf-8")


def test_mock_dimension_table_matches_validator():
    rows = re.findall(r"^\| (coding|system-design|practical|pair|agentic|behavioral) \| (.+) \|$", EVAL, re.M)
    assert len(rows) == 6
    for fmt, dims in rows:
        listed = [d.strip().rstrip("\*").rstrip("*").strip("\\") for d in dims.split(",")]
        assert listed == consts.MOCK_DIMENSIONS[fmt], fmt
        key = [d for d in dims.split(",") if "*" in d]
        assert len(key) == 1 and key[0].strip().rstrip("\*").rstrip("*").strip("\\") == consts.KEY_DIMENSION[fmt]


def test_every_verdict_is_in_the_derivation_table():
    for v in consts.VERDICTS:
        assert f"`{v}`" in EVAL


def test_caps_documented_match_validator_messages():
    for phrase in ["level <= 3", "level <= 2", "hints` must be 0"]:
        assert phrase in EVAL


def test_every_activity_kind_has_five_anchors():
    kinds = ["Concept explanation", "Coding (Python, algorithms)", "SQL", "Design (system design and schema/API design)",
             "Debugging", "Code review", "Refactoring", "Performance investigation", "Incident investigation", "Behavioral"]
    for k in kinds:
        sec = EVAL.split(f"### {k}\n", 1)[1].split("\n### ", 1)[0].split("\n## ", 1)[0]
        assert [l[0] for l in sec.strip().splitlines() if l[:2] in ("1.", "2.", "3.", "4.", "5.")] == list("12345"), k
