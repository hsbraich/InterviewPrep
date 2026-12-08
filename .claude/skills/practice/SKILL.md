---
name: practice
description: "Run one evaluated exercise at a time (coding, SQL, design, conceptual, refactoring), with hint ladder, timer, sealed grading, debrief and retry."
---

# practice

Read `protocols/evaluation.md` (all) and `protocols/teaching.md` sections 3 and 5. Modes: `--ai-permitted`, `--pair` (below).

## Setup

1. **Record.** If the checkpoint names an open record, use it. Otherwise `pipenv run academy record new session --skill practice` and write the checkpoint.
2. **Target.** Use the competency, difficulty and time limit from `pipenv run academy next` (or the learner's choice, noted in `objectives`).
   Difficulty and time limits follow evidence; do not invent them. Check `progress/review-queue.md` for pending retries and variants first.
3. **Get the exercise** from the `exercise-author` subagent (competency, track, kind, difficulty, time limit, novelty, used ids, `calibration_exclusions`).
   It returns `<track>/<id>` and a non-revealing line, or failure: then say so and pick another target. Never read `.sealed/` yourself.
   Algorithms may use an external problem: store its URL in `source`; it is `unseen` only if the learner declares they have not seen it (record that in `note`).
4. Present only `exercises/<track>/<id>/README.md` and the starter files. One exercise at a time.

## Attempt

1. If timed: `pipenv run academy timer start --minutes <limit>`. The `tick` line carries the remaining time. At expiry say so; later work is `timed: false`.
2. The learner works in the exercise folder. Run visible tests with `pipenv run academy test <ref>`. Give nothing unprompted.
3. **Hints** only when asked: request exactly the next rung from `exercise-grader` (rungs in `protocols/teaching.md` section 3). Count each; any hint makes the
   evidence `guided` (level <= 3, `hints` = rungs given). Never give a hint during a mock or an assessment unless the learner asks, and record it.
4. To submit: `pipenv run academy timer stop`, then send `exercise-grader` the id, submission location and test results. Take its outcome, level, ratings and gaps.
   Challenge weak reasoning before finalising (`protocols/evaluation.md` section 8): ask the learner to explain the approach, the complexity, a counterexample.

## Evidence and debrief

1. Append the evidence entry (no `at`): `exercise: <track>/<id>`, `attempt: n`, true `mode`, `hints`, `timed`, `novelty`, `difficulty`, caps applied. Open or reinforce weaknesses.
2. **Passed:** `pipenv run academy unseal <id>`, then debrief from `exercises/<track>/<id>/review/`.
   **Failed or partial:** stay sealed. Debrief with the grader's non-revealing gaps. A retry (+2 days) and a variant (+7 days) are scheduled automatically.
   If the learner wants it now: `academy unseal <id> --forfeit` (cancels the retry, keeps the variant).
3. **Seen hidden material?** `pipenv run academy exercise compromise <id> --reason "<text>"`; later evidence on it must be `repeat`.
4. `/save-progress` after each exercise.

## Disputes

If the learner says a hidden test or rubric point is wrong, send only that test name or point to `exercise-grader`. `valid`: nothing changes, show nothing.
`defective`: add a correction `{supersedes: <evidence-id>, reason: defective-exercise}` to the record, have `exercise-author` fix and re-verify the material,
grade the saved submission again as the **same attempt** (original novelty), and note the dispute in the body. If it cannot be fixed, list the exercise under `abandoned`.

## Modes

- `--ai-permitted` (ai-assisted-coding competencies, 30-45 min): `exercise-author` builds a short workspace task with one seeded trap in
  `<workspaces_dir>/<id>/` (outside the repository; `workspaces_dir` in `academy.yaml`) with an agent `CLAUDE.md`. The learner works with a coding agent
  in a **second** Claude Code session opened in that folder. Afterwards they run `/export` there; copy the file to
  `exercises/ai-assisted-coding/<id>/transcript.md` (confirm the export location with the learner; it is not hard-coded). Evidence is `ai-assisted`; without the
  transcript it is level <= 1. No verdict.
- `--pair` (pair-programming): a small unfamiliar repository in `<workspaces_dir>/<id>/`, you as collaborator (answer questions about the codebase like a colleague;
  that is not a hint), one scripted requirement change mid-way. Evidence is `independent`. No verdict.
