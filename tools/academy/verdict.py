"""Mock verdict derivation (D11) and the final-loop rule."""
from __future__ import annotations

from . import consts

ORDER = {v: i for i, v in enumerate(consts.VERDICTS)}


def derive(fmt: str, ratings: dict, cfg: dict) -> str:
    """Return the verdict implied by the ratings. Rules are checked in order; first match wins."""
    vals = list(ratings.values())
    mean = sum(vals) / len(vals)
    v = cfg["verdicts"]
    if min(vals) == 1:
        return "strong-no-hire"
    if mean >= v["strong_hire"]["min_mean"] and min(vals) >= v["strong_hire"]["min_dimension"]:
        return "strong-hire"
    key = ratings[consts.KEY_DIMENSION[fmt]]
    h = v["hire"]
    if mean >= h["min_mean"] and min(vals) >= h["min_dimension"] and key >= h["key_dimension_min"]:
        return "hire"
    lh = v["lean_hire"]
    if mean >= lh["min_mean"] and sum(1 for x in vals if x == 2) <= lh["max_twos"]:
        return "lean-hire"
    return "no-hire"


def meets(verdict: str, bar: str) -> bool:
    return ORDER.get(verdict, -1) >= ORDER[bar]


def slot_of(mock: dict):
    """The final-loop slot a mock fills: coding is split by difficulty."""
    fmt = mock.get("format")
    if fmt == "coding":
        return f"coding-{mock.get('difficulty')}"
    return fmt


REQUIRED_SLOTS = ["coding-medium", "coding-hard", "system-design", "practical", "pair", "agentic", "behavioral"]


def slot_bar(slot: str, cfg: dict) -> str:
    g = cfg["gates"]
    return g["final_loop_hard_coding_bar"] if slot == "coding-hard" else g["final_loop_pass_bar"]


def loop_problems(loop_id: str, loop_started: str, mocks: list[dict], cfg: dict) -> list[str]:
    """Why `mocks` do not satisfy the final-loop rule (empty list = satisfied).

    Only mocks naming the loop and started after the loop record count. The passing mocks for all
    required slots must fall inside one rolling window of `final_window_days`.
    """
    from datetime import datetime
    problems = []
    best = {}
    for m in mocks:
        if m.get("final_loop") != loop_id or str(m.get("started")) <= str(loop_started):
            continue
        slot = slot_of(m)
        if slot in REQUIRED_SLOTS and meets(m.get("verdict"), slot_bar(slot, cfg)):
            prev = best.get(slot)
            if prev is None or str(m["started"]) > str(prev["started"]):
                best[slot] = m
    for slot in REQUIRED_SLOTS:
        if slot not in best:
            problems.append(f"no passing mock for '{slot}' (needs {slot_bar(slot, cfg)} or better)")
    if not problems:
        ts = sorted(datetime.fromisoformat(str(m["started"])) for m in best.values())
        span = (ts[-1] - ts[0]).days
        if span > cfg["gates"]["final_window_days"]:
            problems.append(f"passing mocks span {span} days, over the {cfg['gates']['final_window_days']}-day window")
    return problems
