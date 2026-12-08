"""`academy unseal`: copy the reference and notes into review/ once unsealing is allowed (design D13)."""
from __future__ import annotations

import shutil
from pathlib import Path

from . import exercises, frontmatter, schedule, state as state_mod, store, timeutil
from .errors import AcademyError
from .repo import root as repo_root


def exercise_meta(repo) -> dict:
    return {ref: doc.data for ref, doc in store.load_exercises(repo).items()}


def abandoned_exercises(st) -> set:
    out = set()
    for d in st.docs:
        for a in d.data.get("abandoned") or []:
            if isinstance(a, dict) and a.get("exercise"):
                out.add(a["exercise"])
    return out


def state_of(st, ref):
    """(live evidence on the exercise, latest attempt number, latest attempt's outcome)."""
    evs = sorted((i for i in st.items if i.exercise == ref), key=lambda i: i.order)
    if not evs:
        return evs, None, None
    last_no = max((e.attempt or 1) for e in evs)
    last = [e for e in evs if (e.attempt or 1) == last_no]
    outcome = "pass" if all(e.outcome == "pass" for e in last) else ("fail" if any(e.outcome == "fail" for e in last) else "partial")
    return evs, last_no, outcome


def can_unseal(repo, ref, forfeit=False, now=None):
    """Return (allowed, reason)."""
    repo = repo_root(repo)
    st = state_mod.build(repo, timeutil.today(now[:10] if now else None))
    folder = exercises.find(repo, ref)
    meta = exercise_meta(repo)
    full = f"{folder.parent.name}/{folder.name}"
    cp = store.load_checkpoint(repo)
    if cp and cp.data.get("state") == "active" and cp.data.get("exercise") in (full, folder.name):
        return False, "an attempt on this exercise is open (the checkpoint names it): finish or save it first"
    evs, last_no, outcome = state_of(st, full)
    if not evs:
        return False, "no attempt has been evaluated yet: nothing to debrief"
    if outcome == "pass":
        return True, "passing attempt closed"
    if meta.get(full, {}).get("forfeited_at") or full in abandoned_exercises(st):
        return True, "retry was forfeited or the exercise abandoned"
    if forfeit:
        return True, "forfeit"
    return False, (f"the latest attempt ({last_no}) was {outcome}; the reference stays sealed until the scheduled "
                   f"retry closes. Use `academy unseal {folder.name} --forfeit` to unseal now (this cancels the retry; "
                   f"the variant stays scheduled)")


def unseal(repo, ref, forfeit=False, now=None) -> str:
    repo = repo_root(repo)
    ok, reason = can_unseal(repo, ref, forfeit, now)
    if not ok:
        raise AcademyError(f"unseal refused: {reason}")
    folder = exercises.find(repo, ref)
    sealed = repo / ".sealed" / folder.name
    if not sealed.is_dir():
        raise AcademyError(f"unseal refused: .sealed/{folder.name}/ is missing (the exercise is unusable here)")
    review = folder / "review"
    review.mkdir(exist_ok=True)
    if (sealed / "reference").is_dir():
        shutil.copytree(sealed / "reference", review / "reference", dirs_exist_ok=True)
    for f in sealed.glob("*.md"):
        if f.name != "interviewer.md":
            shutil.copy(f, review / f.name)
    if forfeit and reason == "forfeit":
        exercises.update_readme(folder, forfeited_at=timeutil.now_str(now))
    return f"unsealed into {review.relative_to(repo).as_posix()}"
