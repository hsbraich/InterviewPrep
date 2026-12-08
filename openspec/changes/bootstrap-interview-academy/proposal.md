# Proposal

## Why

`idea-brief.md` (v0.3) describes a Backend Interview Academy that runs on Claude Code. It should take one learner to senior backend interview readiness, and keep them there, through adaptive, evidence-based training. The repository currently holds only the brief and an empty OpenSpec setup. The academy needs a foundation of state model, evaluation rules, skills and local tooling before any curriculum content is worth writing. That foundation must be designed as a whole now, because every skill reads and writes the same state.

## What Changes

- Turn this repository (`InterviewPrep`, at its root) into the academy described in brief §10, adjusted where the design says so.
- Add a **persistent learner-state model** in Markdown. Session, assessment and mock-interview records are append-only and carry structured evidence in YAML front matter. The skill matrix, review queue, weaknesses, learning history and dashboard are views generated from those records, and so are the start date, mode and readiness status. Every timestamp in a record is written by the CLI, because Claude has no clock.
- Add a **small local helper CLI** (the `tools/academy/` package, Python with minimal dependencies) that enforces data integrity rules deterministically. It creates and timestamps records and exercise IDs, validates state, derives scores, ranks next activities, reports readiness gates, verifies generated exercises against their sealed material before use, runs exercises, keeps a timer and auto-commits saves. It is not an application: it has no UI, no server and no database. **Pipenv** manages its environment (`Pipfile` and `Pipfile.lock`) and installs the CLI as a console script, so every command runs as `pipenv run academy <command>` from any folder in the repository.
- Add **shared protocols** that every skill follows: evaluation, persistence, instruction style and cognitive load, and source grounding.
- Add **nine Claude Code skills**: `training-session`, `practice`, `debug-session`, `mock-interview`, `assess`, `training-progress`, `behavioral-interview`, `weekly-maintenance`, `save-progress`. Add two helper subagents: `exercise-author` writes sealed exercises, and `exercise-grader` evaluates attempts against the sealed material, so hidden solutions never enter the main conversation. Both run on the session's own model (`model: inherit`).
- Add a **competency catalog** that covers all 12 tracks: the 10 in the brief, with pair programming and AI-assisted coding as their own tracks. The catalog lists competency IDs, core flags, roadmap phase and prerequisites. Full lesson content is **not** written in advance; it is added per track as training reaches it.
- Add **local setup**: one cross-platform setup command built on Pipenv, an optional Docker Compose stack for PostgreSQL, a SessionStart hook that surfaces the latest checkpoint, and a UserPromptSubmit hook that tells Claude the elapsed time. The hooks go through a small stdlib guard that calls the environment's Python directly, never `pipenv run`, so they are fast and create nothing before setup.
- Keep the **always-loaded context lean**. `CLAUDE.md` loads into every new session, so it has a hard budget (50 lines, 3 KB, no `@` imports) enforced by `academy check`. Procedures, rubrics and schemas live in skills and protocols that load on demand, and development guidance lives in `docs/development.md`.
- Deliver in **phases**. Phase 1 builds the state, evaluation, persistence and core session loop. Phase 2 adds exercises and the baseline assessment, which makes training usable from day 1. Later phases add retention, interview formats, readiness and maintenance, and curriculum content follows incrementally.

## Capabilities

### New Capabilities

- `learner-state`: The persistent, append-only record of learner activity and evidence, its validation rules, the generated progress views, and the auto-commit of saved state.
- `session-recovery`: Checkpointing at any point (`save-progress`), and restoring context when a new Claude Code session starts.
- `competency-evaluation`: The 0–5 scale, evidence records, separation of independent, guided and AI-assisted modes, rules for deriving scores, and regression.
- `adaptive-scheduling`: Choosing the next activity, spaced repetition, the review queue, revisiting failed work, and adapting the roadmap.
- `instruction-protocol`: Teaching style, cognitive-load limits, comprehension checks, hint policy, and grounding claims in verifiable sources.
- `curriculum`: The track and competency catalog, the provisional roadmap, the curriculum files for each track, and the `resources/` index.
- `training-sessions`: The `training-session` lifecycle: start, objectives, execution, end-of-session persistence.
- `exercise-execution`: Exercises for `practice` and `debug-session`, covering the exercise format, sealed hidden solutions and tests, local test runs, timed attempts, and PostgreSQL-backed exercises.
- `assessments`: Baseline, weekly, monthly and final assessments with fixed structures and diagnostic output.
- `mock-interviews`: Simulations of coding, system design, practical/debugging, pair-programming, agentic (AI-permitted) and behavioral interviews, plus `behavioral-interview` STAR coaching.
- `readiness-gates`: Readiness thresholds for each track, rules for repeated evidence, the final mock loop, gate reports, and lapse detection after readiness.
- `retention-maintenance`: `weekly-maintenance` during training and in the permanent maintenance mode after readiness.
- `progress-reporting`: `training-progress`, which reviews competencies, weaknesses, history, gate status and next steps.
- `local-environment`: Setup automation, optional services, the command surface, and behavior when services are stopped.

### Modified Capabilities

None. No specs exist yet.

## Impact

- **New files at the repository root:** `CLAUDE.md`, `README.md`, `academy.yaml`, `curriculum/`, `progress/`, `sessions/`, `assessments/`, `exercises/`, `knowledge/`, `resources/`, `templates/`, `protocols/`, `tools/`, `tests/`, `docs/`, `.claude/skills/`, `.claude/agents/`, `.claude/settings.json`, `docker-compose.yml`, `Pipfile`, `Pipfile.lock`, `tools/hook.py`, `pyproject.toml` (console script and pytest paths only), `.gitignore`, `.vscode/settings.json`. Setup also generates the gitignored `.claude/settings.local.json` and `.academy-python`.
- **Dependencies:** Python 3.12 and Pipenv (2023.11.15 is installed). Pipenv creates and manages the environment and installs, from the committed `Pipfile.lock`: `PyYAML` and `pytest` for the tooling, and a fixed exercise package set (`fastapi`, `httpx`, `pytest-asyncio`, and `psycopg[binary]` for SQL exercises). Exercises may not use anything else. No virtual environment is created by hand. Docker Desktop is optional and only needed for PostgreSQL.
- **Git:** saves create local commits automatically, only on `main`. Nothing is ever pushed automatically. Academy development happens on feature branches in a separate git worktree, which needs its own setup run.
- **Outside the repository:** agentic and pair interview workspaces live in `~/academy-workspaces/` (configurable), so the coding-agent session does not inherit the academy's `CLAUDE.md` or reach `.sealed/`.
- **No hosted services**, no paid infrastructure, and no custom application.
- `idea-brief.md` stays the product source of truth. Where the design deviates from it (the extra skill, tracks and subagents, generated views, the 21-day final loop window, `lean-hire` as the bar for the hard coding mock, an infrastructure track taught as theory only), the change is recorded in `design.md`.
