# Development guide

How to build and change the academy itself. For the phases, the timeline and how to study, read
[`roadmap.md`](roadmap.md); this file only adds what the roadmap does not cover.

## Setup and branches

- Build on a feature branch in a separate worktree, for example `git worktree add ../InterviewPrep-dev -b feature/<name>`.
- Run `python tools/setup.py` in that worktree once. Pipenv keys its environment to the folder, so each worktree needs its own run.
- All worktrees share one git `pre-commit` hook. It runs `python tools/hook.py validate` from the committing worktree's root, so a worktree that has not been set up cannot commit. A development worktree has no `.sealed/`, so missing sealed folders are warnings only.
- Training saves run only on the state branch (`main`). Development never happens there.

## Rules while building

- **Clean room.** Never generate real exercise content while building. All tests use synthetic fixtures under `tests/`.
- **OpenSpec flow.** The plan is `openspec/changes/bootstrap-interview-academy/`. Work one task group at a time with `/openspec-apply-change`; tick a task only when its specified behaviour is complete and verified. If a task needs more than the spec says, stop and update the spec first. Archive the change with the OpenSpec archive workflow after review.
- **Tests.** `pipenv run academy check` runs pytest over `tests/` (never `exercises/`), then `validate`, the `CLAUDE.md` budget and the skill-description check. Keep it green before merging.
- **`CLAUDE.md` is a budget** (50 lines, 3 KB, no `@` imports) because it loads into every session. Put procedures in skills and protocols, not there.
- **Keep `roadmap.md` in step** with the phase table in `design.md` whenever either changes.

## Merging development work back to `main`

Training records live on `main`; development lives on feature branches. They touch different files, so merging is safe if you follow this order:

1. Finish or save any open training session first (`/save-progress`). Merge only while the checkpoint is idle (`pipenv run academy brief` shows `Checkpoint: none`).
2. In the dev worktree: `git rebase main` (or `git merge main`) so records saved since the branch started come in, then `pipenv run academy check`.
3. In the main worktree: `git merge --no-ff feature/<name>`. Never use a squash or rebase that rewrites commits already on `main`.
4. Run `pipenv run pytest -q` and `pipenv run academy validate` on `main`. If a schema changed, closed records still validate because each file is checked against its own version.
5. Never edit records, `progress/` or `.sealed/` from a feature branch. The curriculum catalog may change there, but retire referenced IDs (`retired: true`, `replaced_by`) instead of deleting them.
6. Do not push from tooling. Push yourself, and keep any remote private: the story bank holds personal information.

If a merge conflicts in `curriculum/` or `resources/` (both branches edited them), keep both sets of entries and re-run `validate`.

## Model selection (a note, never automatic)

Sonnet is the default for implementation once the design is settled. Opus is worth considering for architecture, shared data models, evaluation design and hard debugging. Do not switch models or effort levels mid-task, and the assistant never switches on its own: the user decides. If you switch, hand off with the current task, relevant files, decisions made, open issues and next steps.
