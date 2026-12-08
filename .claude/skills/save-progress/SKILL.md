---
name: save-progress
description: "Save the current training state at any moment, mid-exercise or mid-assessment, as evidence, a recovery checkpoint and a validated local commit."
---

# save-progress

Run at any point, during any activity. Prioritise persistence over narrative: no long summaries.
Read `protocols/persistence.md` (record, checkpoint, write order) and, for evidence rules, `protocols/evaluation.md` sections 1-2.

## Steps

1. **Find the open record**: `session` in `progress/checkpoint.md`, else the newest `in-progress` record. If none, `pipenv run academy record new session --skill <skill>`.
2. **Write evidence only for work that was evaluated.** Append entries without `at`; never write any timestamp (`started`, `ended`, `at`): the CLI stamps them on save.
3. **Never score unfinished work.** An attempt that was not submitted and evaluated has no evidence entry and is not "completed". List it in the checkpoint `pending` (exercise id, attempt, elapsed minutes from `academy timer status`, hints given, where the learner's code is).
4. **Keep partial answers and observations** (checkpoint `partial`, or the record body for assessments, per section). Record weaknesses with the evidence id that shows them. Change no competency level by hand; scores are derived.
5. **Write the checkpoint** (`progress/checkpoint.md`, `state: active`): `session`, `skill`, `activity`, `exercise`, `attempt`, `completed`, `pending`, `partial`, and `resume` (an explicit next step the next session can follow without asking). Do not put timer state here; it lives in `clock.yaml`.
6. **Save**: `pipenv run academy save --kind checkpoint "<one line>"`.
7. **Verify.** Read the command output. If it printed `committed <sha>`, report the sha. If validation failed, say the save FAILED, show the errors, fix the record and retry. Never say "saved" before a commit exists. `nothing to commit` is success only when nothing changed.

## Declined resume

If the learner declines to resume an old checkpoint: set the old record `status: interrupted`, copy its started-but-unevaluated items into its `pending` list (`{competency, kind, exercise?, note}`), set the checkpoint `state: idle`, and save with `--kind close`. **Exception:** an unfinished baseline stays `in-progress` so `/assess baseline` can resume it. Do not edit a record that is already `completed` or `interrupted`.

## Rules

Never treat unfinished work as completed. Never award points without evidence. Never overwrite history: closed records change only by `corrections`.
