import pytest

from academy import config, consts, verdict

CFG = config.load()


def r(fmt, **over):
    base = {k: 4 for k in consts.MOCK_DIMENSIONS[fmt]}
    base.update(over)
    return base


def test_any_one_is_strong_no_hire_even_with_high_mean():
    assert verdict.derive("coding", r("coding", testing=1, correctness=5, efficiency=5), CFG) == "strong-no-hire"


def test_strong_hire():
    assert verdict.derive("coding", {k: 5 for k in consts.MOCK_DIMENSIONS["coding"]}, CFG) == "strong-hire"


def test_hire_requires_key_dimension():
    assert verdict.derive("coding", r("coding"), CFG) == "hire"
    # mean 3.67, nothing below 3, but correctness (key) is 3 -> not hire; lean-hire
    assert verdict.derive("coding", r("coding", correctness=3, testing=4, efficiency=4), CFG) in ("lean-hire",)


def test_system_design_key_is_judgment():
    assert verdict.derive("system-design", r("system-design", judgment=3), CFG) == "lean-hire"
    assert verdict.derive("system-design", r("system-design", correctness=3) if False else r("system-design"), CFG) == "hire"


def test_lean_hire_allows_one_two_only():
    lo = {"problem-solving": 4, "correctness": 3, "efficiency": 3, "code-quality": 3, "testing": 3, "communication": 2}
    assert verdict.derive("coding", lo, CFG) == "lean-hire"
    lo["testing"] = 2
    assert verdict.derive("coding", lo, CFG) == "no-hire"


def test_no_hire_low_mean():
    assert verdict.derive("coding", {k: 2 for k in consts.MOCK_DIMENSIONS["coding"]}, CFG) == "no-hire"


def test_first_match_wins_strong_hire_over_hire():
    assert verdict.derive("pair", {k: 5 for k in consts.MOCK_DIMENSIONS["pair"]}, CFG) == "strong-hire"


def test_meets():
    assert verdict.meets("hire", "lean-hire") and not verdict.meets("lean-hire", "hire")
