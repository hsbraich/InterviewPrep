# Scenario: daily session

Manual acceptance script for `training-session`. Automated counterpart: `tests/test_scenarios_sim.py::test_daily_session_effects`.

| Step | Action | Expected effect |
|---|---|---|
| 1 | Start Claude Code in a repo with no baseline. `/training-session`. | Claude recommends `/assess baseline` first and creates no session record. |
| 2 | With a completed baseline and no checkpoint, `/training-session`. | Claude states 1-3 objectives, each justified by `academy next` reasons; a session record `in-progress`, `session start` in `clock.yaml`, checkpoint `active`. |
| 3 | Ask for a different topic. | Claude proceeds and the record's `objectives` notes the override. |
| 4 | Work through a taught chunk and one exercise via `/practice`. | The practice evidence lands in the **same** session record (the checkpoint names it). |
| 5 | Let the session pass the budget (`academy session start --budget 1` for a quick test). | The `tick` line shows `budget reached`; Claude proposes wrapping up and starts nothing substantial. |
| 6 | End the session. | Record `completed`; `progress/dashboard.md` shows the new evidence; checkpoint `idle` with a recommendation; a `close` commit exists. |
| 7 | Repeat step 6 with an invalid record. | Claude says progress is **not yet persisted**, fixes it and retries. |
