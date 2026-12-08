"""Timer, session clock and the per-prompt `tick` line. State lives in progress/clock.yaml (CLI-owned)."""
from __future__ import annotations

from datetime import datetime

from . import store, timeutil
from .errors import AcademyError
from .repo import root as repo_root

FMT = timeutil.FMT


def _dt(s):
    return datetime.strptime(s, FMT)


def minutes_between(a: datetime, b: datetime) -> float:
    return (b - a).total_seconds() / 60.0


def timer_elapsed(t: dict, now: datetime) -> float:
    """Elapsed minutes, excluding paused time."""
    end = _dt(t["paused_at"]) if t.get("paused") and t.get("paused_at") else now
    return max(minutes_between(_dt(t["started"]), end) - float(t.get("paused_total_min", 0)), 0.0)


def timer_remaining(t: dict, now: datetime):
    return None if t.get("limit_min") is None else float(t["limit_min"]) - timer_elapsed(t, now)


# ---- timer
def timer_start(repo, minutes, label=None, now=None):
    repo = repo_root(repo)
    clock = store.load_clock(repo)
    if clock.get("timer"):
        raise AcademyError("a timer is already running; stop it first (`academy timer stop`)")
    n = timeutil.now(now)
    clock["timer"] = {"label": label or "timer", "started": n.strftime(FMT), "limit_min": minutes,
                      "paused": False, "paused_at": None, "paused_total_min": 0}
    store.save_clock(clock, repo)
    return clock["timer"]


def timer_status(repo, now=None):
    clock = store.load_clock(repo_root(repo))
    t = clock.get("timer")
    if not t:
        return None
    n = timeutil.now(now)
    return {**t, "elapsed_min": round(timer_elapsed(t, n), 1),
            "remaining_min": None if t.get("limit_min") is None else round(timer_remaining(t, n), 1)}


def timer_pause(repo, now=None):
    repo = repo_root(repo)
    clock = store.load_clock(repo)
    t = clock.get("timer")
    if not t:
        raise AcademyError("no timer is running")
    if t.get("paused"):
        raise AcademyError("the timer is already paused")
    t["paused"], t["paused_at"] = True, timeutil.now(now).strftime(FMT)
    store.save_clock(clock, repo)


def timer_resume(repo, now=None):
    repo = repo_root(repo)
    clock = store.load_clock(repo)
    t = clock.get("timer")
    if not t:
        raise AcademyError("no timer is running")
    if not t.get("paused"):
        raise AcademyError("the timer is not paused")
    n = timeutil.now(now)
    t["paused_total_min"] = float(t.get("paused_total_min", 0)) + minutes_between(_dt(t["paused_at"]), n)
    t["paused"], t["paused_at"] = False, None
    store.save_clock(clock, repo)


def timer_stop(repo, now=None):
    repo = repo_root(repo)
    clock = store.load_clock(repo)
    t = clock.get("timer")
    if not t:
        raise AcademyError("no timer is running")
    n = timeutil.now(now)
    elapsed = timer_elapsed(t, n)
    expired = t.get("limit_min") is not None and elapsed > float(t["limit_min"])
    result = {"label": t["label"], "elapsed_min": round(elapsed, 1), "limit_min": t.get("limit_min"), "expired": expired}
    clock["timer"] = None
    clock["last_timer"] = result
    store.save_clock(clock, repo)
    return result


# ---- session
def session_start(repo, budget_min=None, now=None):
    repo = repo_root(repo)
    from . import config as config_mod
    cfg = config_mod.load(repo)
    clock = store.load_clock(repo)
    budget = budget_min or cfg["cadence"]["daily_budget_minutes"]
    clock["session"] = {"started": timeutil.now(now).strftime(FMT), "budget_min": budget}
    store.save_clock(clock, repo)
    return clock["session"]


def session_end(repo, now=None):
    repo = repo_root(repo)
    clock = store.load_clock(repo)
    s = clock.get("session")
    if not s:
        raise AcademyError("no session is active")
    n = timeutil.now(now)
    result = {"minutes": round(minutes_between(_dt(s["started"]), n), 1), "budget_min": s.get("budget_min")}
    clock["session"] = None
    store.save_clock(clock, repo)
    return result


# ---- tick
def tick(repo, now=None) -> str:
    """One line while a timer or session is active; the empty string otherwise."""
    clock = store.load_clock(repo_root(repo))
    t, s = clock.get("timer"), clock.get("session")
    if not t and not s:
        return ""
    n = timeutil.now(now)
    parts = [f"now {n.strftime('%Y-%m-%d %H:%M')}"]
    if t:
        label = t.get("label", "timer")
        if t.get("paused"):
            parts.append(f"timer '{label}' PAUSED at {round(timer_elapsed(t, n))} min")
        elif t.get("limit_min") is None:
            parts.append(f"timer '{label}' {round(timer_elapsed(t, n))} min elapsed")
        else:
            rem = timer_remaining(t, n)
            if rem >= 0:
                parts.append(f"timer '{label}' {round(rem)} of {t['limit_min']} min left")
            else:
                parts.append(f"timer '{label}' EXPIRED {round(-rem)} min ago: end the attempt")
    if s:
        used = minutes_between(_dt(s["started"]), n)
        budget = s.get("budget_min")
        flag = " (budget reached: propose wrapping up)" if budget and used >= budget else ""
        parts.append(f"session {round(used)}/{budget} min{flag}")
    return "; ".join(parts)
