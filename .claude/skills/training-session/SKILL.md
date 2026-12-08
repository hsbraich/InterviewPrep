---
name: training-session
description: "The daily 1-2 hour entry point: restore the checkpoint, choose objectives from ranked recommendations, teach and evaluate, then close and save."
---

# training-session

Read `protocols/teaching.md` and `protocols/evaluation.md` sections 1-2 and 7. Other protocols only when needed.

## Start

1. Read: `progress/checkpoint.md`, `progress/dashboard.md`, `progress/skill-matrix.md`, `progress/review-queue.md`, the last entries of `progress/learning-history.md`, and the catalog and outline of the candidate competencies in `curriculum/<track>.md`.
2. **Active checkpoint?** Report what it holds and offer to resume it first. Resume = continue the same record, exercise and attempt, with the timer continuing from `clock.yaml`. If declined, follow "Declined resume" in the `save-progress` skill.
3. **No baseline?** (`brief` says so) recommend `/assess baseline` before any other training.
4. Run `pipenv run academy next`. Pick one to three objectives that fit the budget from the top five, and say why using their reasons. If the learner prefers something else, do it and note the override in `objectives`.
5. `pipenv run academy record new session --skill training-session` (prints the path), then `pipenv run academy session start`. Write the checkpoint `state: active` naming the record.

## During

- Teach by `protocols/teaching.md`: one chunk, one check, one exercise at a time. A passing lesson check is level <= 2.
- For exercises, assessments, mocks and behavioral work use `/practice`, `/debug-session`, `/assess`, `/mock-interview`, `/behavioral-interview`. While this record is open (the checkpoint names it) their evidence goes into **this** record. Practice invoked alone creates its own session record.
- Evaluate with `protocols/evaluation.md`. Challenge weak reasoning. Open weaknesses with evidence ids. Never set scores.
- The `tick` line on each prompt gives current time and session time. At the budget, propose wrapping up; do not start new substantial material.
- Save a checkpoint with `/save-progress` whenever the learner pauses or something worth keeping happens.

## Close

1. Write a short summary in the record body, set `next`, and `status: completed`.
2. `pipenv run academy session end`. Set the checkpoint `state: idle` with the recommended next activity in `resume`.
3. `pipenv run academy save --kind close "<summary>"`. Read the result. If it did not commit, say plainly that progress is **not yet persisted**, fix the errors and retry.
4. Tell the learner the top recommendation for next time.
