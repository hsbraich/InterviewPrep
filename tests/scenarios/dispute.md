# Scenario: disputed hidden test

Manual acceptance script for the dispute flow (`/practice`, `/debug-session`).

| Step | Action | Expected effect |
|---|---|---|
| 1 | Plant a defective hidden test in a throwaway exercise in a temporary clone (it contradicts the README). Attempt it correctly. | The attempt fails on that test only; evidence `outcome: fail`. |
| 2 | Dispute the test by name. | `exercise-grader` returns `defective` with a non-revealing reason; no test source is shown. |
| 3 | Claude adds a correction `{supersedes, reason: defective-exercise}`, has `exercise-author` fix and re-verify, and grades the saved submission again. | The failing evidence no longer counts; the retry and unseal lock disappear; the new evidence is the **same attempt** with the original novelty; the body notes the dispute. |
| 4 | Dispute a correct test. | `valid`; nothing changes; nothing is shown. |
| 5 | Make the material unfixable. | The exercise is listed under `abandoned` and its competency is rescheduled. |

Automated counterparts: `tests/test_caps_integrity.py`, `tests/test_scheduling.py`. The live steps have **not** been run during the build.
