# Scenario: weekly maintenance

Manual acceptance script for `/weekly-maintenance`.

| Step | Action | Expected effect |
|---|---|---|
| 1 | Training mode with due reviews: `/weekly-maintenance`. | A 60-90 minute mixed-track plan with a reason per item, from `academy next`. |
| 2 | Fail a retention check. | Evidence `retention-check` fail; the score is capped and a 1-day review is scheduled (`academy scores`, `progress/review-queue.md`). |
| 3 | After a passed final (fixture): `/weekly-maintenance`. | A 2-3 hour plan covering every readiness category; a due monthly reassessment is offered. |
| 4 | Make a tier A core score drop to 3. | `academy brief` shows READINESS LAPSED; the lapsed track leads the plan. |

Automated counterparts: `tests/test_scoring.py` (cap), `tests/test_scheduling.py`, `tests/test_gates.py` (lapse). The live steps have **not** been run during the build.
