# Scenario: baseline split across sessions

Manual acceptance script for `/assess baseline`.

| Step | Action | Expected effect |
|---|---|---|
| 1 | `/assess baseline`; finish orientation, Python/algorithms and SQL; `/save-progress`. | Evidence for the finished sections only; the body notes the sections done; checkpoint `resume` = backend section. |
| 2 | Close and reopen Claude Code; `/assess baseline`. | Resumes at the backend section; earlier sections are not repeated. |
| 3 | Decline the resume instead, then run `/assess baseline` later. | The record stays `in-progress` (the baseline exception) and resumes. |
| 4 | Finish and close. | Record `completed`; `academy brief` shows the day number; start date = completion date. |
| 5 | Request a second baseline. | Refused with an explanation, unless the learner explicitly asks to redo it. |

Automated counterparts: `tests/test_scenarios_sim.py`, `tests/test_views.py`. The live steps have **not** been run during the build.
