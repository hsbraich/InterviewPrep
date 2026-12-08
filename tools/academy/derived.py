"""Values derived from records (design D2): baseline status, start date, mode, readiness, open weaknesses."""
from __future__ import annotations

from datetime import date, datetime

from . import consts


def _records(st):
    return sorted(st.docs, key=lambda d: (str(d.data.get("started")), str(d.data.get("id"))))


def baseline(st):
    """The baseline record's doc, or None."""
    for d in st.docs:
        if d.data.get("type") == "assessment" and d.data.get("subtype") == "baseline":
            return d
    return None


def baseline_status(st) -> str:
    """missing | in-progress | completed. An interrupted baseline counts as unfinished."""
    d = baseline(st)
    if d is None:
        return "missing"
    return "completed" if d.data.get("status") == "completed" else "in-progress"


def start_date(st):
    d = baseline(st)
    if d is not None and d.data.get("status") == "completed" and d.data.get("ended"):
        return datetime.fromisoformat(str(d.data["ended"])).date()
    return None


def passed_final(st):
    """The latest passed final-assessment record, or None."""
    done = [d for d in _records(st) if d.data.get("type") == "assessment" and d.data.get("subtype") == "final"
            and d.data.get("status") == "completed" and d.data.get("result") == "passed"]
    return done[-1] if done else None


def mode(st) -> str:
    return "maintenance" if passed_final(st) is not None else "training"


def readiness_status(st) -> str:
    """not-ready | ready | lapsed, derived as of `st.today` (D11): ready only after a passed final, lapsed on regression."""
    if passed_final(st) is None:
        return "not-ready"
    from . import gates
    return gates.lapse_info(st)["status"]


def open_weaknesses(st) -> list[dict]:
    """Weaknesses opened and not resolved, with how often each was reinforced."""
    state = {}
    for d in _records(st):
        for w in d.data.get("weaknesses") or []:
            wid, act = w.get("id"), w.get("action")
            if act == "opened":
                state[wid] = {"id": wid, "competency": w.get("competency"), "description": w.get("description"),
                              "reinforced": 0, "evidence": list(w.get("evidence") or []), "open": True,
                              "record": d.data.get("id")}
            elif wid in state:
                if act == "reinforced":
                    state[wid]["reinforced"] += 1
                    state[wid]["evidence"] += list(w.get("evidence") or [])
                elif act == "resolved":
                    state[wid]["open"] = False
    return [w for w in state.values() if w["open"]]


def day_number(st):
    sd = start_date(st)
    return (st.today - sd).days + 1 if sd else None
