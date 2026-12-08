---
name: weekly-maintenance
description: "Plan and run retention work: a mixed-track weekly review in training mode, or the 2-3 hour maintenance plan after readiness."
---

# weekly-maintenance

Read `protocols/evaluation.md` sections 1-2 and 7, then run `pipenv run academy brief` and `pipenv run academy next --n 10` to see the mode.
Create a record: `pipenv run academy record new maintenance --skill weekly-maintenance`. Retention checks are `activity: retention-check` evidence with unseen or variant items;
a failed check caps the score (the CLI derives it) and schedules a 1-day review.

## Training mode (60-90 minutes)

1. Take the due reviews and stale competencies from `progress/review-queue.md` (up to the daily cap the brief states; a backlog flag shortens it), plus open weaknesses.
2. Mix tracks. Give each selected competency a one-line reason from `next`.
3. Run each as a short unseen item via `/practice` (evidence goes in this record). Evaluate; no hints during a check.
4. If a weekly assessment is due (`assess:weekly`), offer `/assess weekly` instead of part of the plan.

## Maintenance mode (after a passed final, 2-3 hours a week)

1. **Coverage:** plan the week so every readiness category gets touched over the period: coding/algorithms, SQL/data, backend and APIs, distributed systems and design,
   practical debugging, communication and behavioral, AI-assisted work. Choose competencies by review due date and staleness first.
2. **Monthly:** if `assess:monthly` is due, run `/assess monthly` (timed, weighted to stale and weak items).
3. **Format rotation:** keep one mock format fresh each month (`/mock-interview`), different from last time.
4. **Lapse:** if `brief` says readiness is LAPSED, the lapsed tracks come first. The status returns to ready only when the track passes its full gate again and a related mock passes after the lapse date.
5. **Reactivation:** after a long break, `next` shows a backlog; start with the highest-risk reviews, cap the session, never skip the checks.

## Close

Summary in the body, weaknesses updated, `status: completed`, `academy save --kind close`. State the readiness status as the CLI reports it; never describe partial readiness as ready.
