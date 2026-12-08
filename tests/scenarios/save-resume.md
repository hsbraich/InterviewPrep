# Scenario: save mid-way, close, reopen, resume

Manual acceptance script for `save-progress` and the resume path of `training-session` (run in Claude Code).
Automated CLI-side counterpart: `tests/test_scenarios_sim.py::test_save_close_reopen_resume`.

**Setup:** a repository with setup run, a completed baseline (or `ACADEMY` fixture), `main` checked out, no checkpoint.

| Step | Action | Expected effect |
|---|---|---|
| 1 | `/training-session`; accept the first objective (a conceptual one). | `sessions/YYYY/<id>.md` exists with `status: in-progress` and the objective; checkpoint `state: active`; `clock.yaml` has a session. |
| 2 | Answer the first comprehension check; Claude evaluates it (a `lesson-check`, level <= 2). | One evidence entry with no `at` yet. |
| 3 | `/save-progress` before answering the second question. | Evidence for question 1 only; question 2 is in checkpoint `pending`, not in evidence; entry now has `at`; `git log` shows `progress(<id>): checkpoint ...`; Claude reports the commit sha. |
| 4 | Close Claude Code. Open a new session in the repo. | The SessionStart brief shows `Checkpoint ACTIVE: training-session (<id>) -> <resume text>`. |
| 5 | `/training-session`. | Claude reports the saved state, offers to resume, and resumes at question 2 without repeating question 1. |
| 6 | Answer question 2; end the session. | Record `status: completed`, `ended` stamped, `next` set; checkpoint `state: idle` with a recommendation; `git log` shows a `close` commit. |
| 7 | `pipenv run academy check` | passes. `pipenv run academy scores` matches a hand computation from the two evidence entries. |

**Decline variant:** at step 5 decline. Expect the old record `status: interrupted`, its unevaluated item in
`pending`, checkpoint `idle`, the item in `progress/review-queue.md`, and no evidence invented for it.
**Failure variant:** corrupt a competency id before step 3. Expect Claude to say the save FAILED with the error,
fix it, retry, and only then report the commit.
