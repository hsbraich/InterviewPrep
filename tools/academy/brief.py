"""`academy brief`: compact status for the SessionStart hook (<= 15 lines)."""
from __future__ import annotations

from . import derived, rank, state as state_mod, store, views

MAX_LINES = 15


def build_brief(st) -> list[str]:
    lines = []
    sd = derived.start_date(st)
    day = derived.day_number(st)
    lines.append(f"Academy | mode: {derived.mode(st)} | readiness: {derived.readiness_status(st)}"
                 + (f" | day {day}" if day else ""))
    if store.load_profile(st.repo) is None:
        lines.append("Profile missing: run `python tools/setup.py` (it creates progress/profile.md).")
    b = derived.baseline_status(st)
    if b != "completed":
        lines.append("Baseline: " + ("not started: run /assess baseline first" if b == "missing"
                                     else "in progress: resume with /assess baseline"))
    cp = store.load_checkpoint(st.repo)
    if cp is not None and cp.data.get("state") == "active":
        lines.append(f"Checkpoint ACTIVE: {cp.data.get('skill')} ({cp.data.get('session')}) -> {cp.data.get('resume')}")
        lines.append("  Offer to resume it before starting anything new.")
    else:
        lines.append("Checkpoint: none")
    rows = views.review_rows(st)
    due = [r for r in rows if r["due"] <= st.today]
    over = [r for r in due if r["overdue"] > 0]
    pend = views.pending_items(st)
    stale = [c for c, v in st.stale.items() if v]
    lines.append(f"Due: {len(due)} reviews ({len(over)} overdue), {len(pend)} pending items, {len(stale)} stale")
    if st.backlog:
        lines.append(f"Review BACKLOG: {st.due_count} reviews due; up to {st.review_cap} a day are recommended until it clears")
    if derived.mode(st) == "maintenance" and derived.readiness_status(st) == "lapsed":
        from . import gates
        lines.append("READINESS LAPSED on: " + ", ".join(sorted(gates.lapse_info(st)["lapsed"])))
    weak = derived.open_weaknesses(st)
    if weak:
        lines.append(f"Open weaknesses: {len(weak)}")
    recs = rank.recommend(st, 1)
    if recs:
        r = recs[0]
        target = f" {r.competency}" if r.competency else ""
        lines.append(f"Top recommendation: {r.activity}{target}: {r.reasons[0]}")
    return lines[:MAX_LINES]


def brief(repo=None, today=None) -> str:
    st = state_mod.build(repo, today)
    return "\n".join(build_brief(st))
