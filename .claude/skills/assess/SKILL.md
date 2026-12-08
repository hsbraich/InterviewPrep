---
name: assess
description: "Run diagnostic and checkpoint assessments: baseline, weekly, monthly and the final readiness loop, with unseen items and derived results."
---

# assess

Usage: `/assess baseline | weekly | monthly | final`. Read `protocols/evaluation.md` and `protocols/persistence.md`.
Assessments use unseen items and edge cases, tighten time limits progressively, give no hint unless asked (a hint makes the item `guided`), and show no solution
until the item closes. Items come from `exercise-author`; grading from `exercise-grader` (see `/practice` for the sealed workflow). Never select an item the learner has attempted
as `unseen`.

## baseline (once, first training day, 180 min)

Diagnostic, **not pass/fail**. Timing: orientation 15; Python and algorithms 35; SQL 30; break 10; backend 30; distributed systems and design 30; break 10; debugging
and code review 15; wrap-up 5. Rate `communication` throughout.

- **Refusal:** if `academy` shows a completed baseline, refuse and explain, unless the learner explicitly asks to redo it.
- **Resume:** an `in-progress` baseline record (even after a declined resume, which keeps it `in-progress`) resumes at its first section without evidence. Read the record body for finished sections; never repeat them.
- Start: `pipenv run academy record new assessment --subtype baseline --skill assess` (only if none exists), `pipenv run academy session start --budget 180`, checkpoint `active`.
- Each assessed item: evidence with `activity: assessment-item`, an `estimate` 1-5 (diagnostic ceiling), honest mode. Save (`/save-progress`) at every section boundary and note the finished section in the body.
- Close: record weaknesses and recommended priorities in the body, set `status: completed`, `academy save --kind close`. The start date is derived from the completion date.

## weekly (30-45 min, every 7 days)

Cover material introduced in the past week with unseen items and independent explanations. `pipenv run academy record new assessment --subtype weekly`. Items are `assessment-item`
evidence (they can set a retention cap). Due when `academy next` shows `assess:weekly`.

## monthly (cumulative, timed)

Sample all tracks studied so far, weighted toward open weaknesses and stale competencies. `--subtype monthly`. In the body list, per track, the score change since the previous monthly
(run `pipenv run academy deltas`; it compares against just before the previous monthly).

## final (readiness loop)

1. `pipenv run academy final start`. It **refuses** and lists every unmet non-mock criterion; relay the list and stop. Otherwise it opens the in-progress loop record.
2. Each mock: `pipenv run academy record new mock-interview --format <f> [--difficulty medium|hard] --final-loop <loop-id>`, then run `/mock-interview`. The command refuses while
   the loop is paused (a non-mock criterion failed), for a format already passed inside the window, and before the retake gap after a failure.
3. `pipenv run academy final status` shows each required format. A failed format returns to training. Passes older than the window must be redone.
4. `pipenv run academy final close` closes it as passed once every required mock passed (`hire`, or `lean-hire` for the hard coding mock) inside the 21-day window.
   `--abandon` closes it as abandoned. Then `academy save --kind close`. Readiness is declared only by a passed record; never say "ready" otherwise.
