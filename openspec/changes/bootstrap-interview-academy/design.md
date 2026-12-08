# Design

## Context

The repository is greenfield. It contains `idea-brief.md` (the product source of truth), `prompt.txt`, and an initialized OpenSpec project (`spec-driven`, no specs). The available tooling is Windows 11, Python 3.12, Node, Docker Desktop with Compose v2, Git and OpenSpec 2.3. Pipenv 2023.11.15 is installed and is the environment manager; `uv` is not installed. Claude Code is the only interface.

Decisions confirmed by the user before this design:

| Topic | Decision |
|---|---|
| Location | The academy is built at the root of this repository. The brief's `backend-interview-academy/` name is not used. |
| Hidden content | Exercises are written just in time by a subagent. Solutions and hidden tests go into a gitignored `.sealed/` directory, on the honor system. External problem sets are allowed for algorithms. |
| Git | Every save makes a local commit. Nothing is pushed automatically. |
| Readiness | Tiered thresholds (see D11), editable in config. |
| Environment | Pipenv manages the Python environment (D21). No virtual environment is created by hand. |
| Context budget | `CLAUDE.md` must stay lean, because it loads into every new Claude Code session (D22). |

The learner is also the builder, which leads to three constraints. No exercise content is written while the system is being built. Hidden material is never printed in a visible reply. Scores must be derived by rules rather than by impression.

## Goals / Non-Goals

**Goals:**
- One state model that every skill reads and writes, with integrity enforced by code rather than by prompt discipline.
- An evaluation process that a fresh Claude session reproduces: rubric anchors set the level of each piece of evidence, and a deterministic computation turns evidence into scores.
- Recovery from interruption at any point within one save.
- A foundation that can be used early (Phases 1–2), with content and interview formats added later without changing the data model.

**Non-Goals:**
- A pre-generated curriculum, lesson library or exercise bank.
- Any UI, web server, database or hosted execution for the academy itself. PostgreSQL exists only as an exercise target.
- Multiple users, authentication, CI services, or remote sync beyond whatever the user does with git themselves.
- Automatic model or effort switching (brief, "Model Selection").

## Requirement Analysis: Ambiguities and Conflicts Resolved

| # | Issue in brief | Resolution |
|---|---|---|
| A1 | §5 lists 8 skills; the brief also requires `save-progress` | 9 skills. `save-progress` is a first-class skill. |
| A2 | §10 has 10 curriculum files, but §3.11 and §3.12 are separate tracks, and §9 gates them separately | 12 tracks. Adds `pair-programming.md` and `ai-assisted-coding.md`. Leadership covers behavioral. |
| A3 | "Weekly assessments" (§6) and weekly retention review (§8) overlap | `assess weekly` (30–45 min) checks material that is new this week. `weekly-maintenance` (60–90 min) reviews older material. Both are due weekly, and the scheduler may place them on different days. |
| A4 | The baseline is 3 h, but the daily budget is 1–2 h | Baseline day is an explicit exception. It may be split across a save and resume without losing items. |
| A5 | The baseline is a single sample, and the scoring rules need repeated evidence | Baseline evidence counts normally, so most scores after the baseline will be ≤3. Each item also records a diagnostic `estimate`, which the scheduler uses to skip teaching and move straight to verification. Scores are not inflated, and time is not wasted on material the learner knows. |
| A6 | "Track assisted and unassisted separately" without a definition | There are three modes: `independent`, `guided` (any hint or teaching during the attempt) and `ai-assisted`. Independent scores use independent and guided evidence, with guided capped at level 3. Assisted scores use only ai-assisted evidence. |
| A7 | "Thresholds across all major tracks" without numbers | D11. Numbers are defaults in `academy.yaml`. |
| A8 | "Never reveal the injected bug", but Claude writes the bug | D13. A sealed subagent writes it, and the honor system covers the rest. |
| A9 | Markdown is the source of truth, but integrity validation needs structure | D3. YAML front matter in Markdown records, checked by a validator. |
| A10 | `progress/*.md` are listed as files Claude updates, but hand-maintained aggregates drift and duplicate | D2. They are generated views. Only records and the checkpoint are hand-written. |
| A11 | Timed practice and date-based scoring rules, but Claude has no clock | D14. `academy timer` keeps wall-clock time in a CLI-owned `progress/clock.yaml`. Every timestamp in a record (record IDs, `started`, `ended`, each evidence item's `at`) is written by the CLI, never by Claude (D3). |
| A12 | AI-permitted interviews inside Claude Code, where Claude is also the interviewer | D16. A separate workspace and a separate Claude Code session act as the coding agent. |
| A13 | The model-selection section covers development work, not training | Recorded in `docs/development.md`, not in `CLAUDE.md` (D22). It never triggers automatic switching. |
| A14 | Pair and design interviews involve interviewer dialogue, but any hint makes evidence guided | D6 lists the interviewer interactions that are not hints. |
| A15 | The repository is both the academy and its own source code | D22: a lean, role-neutral `CLAUDE.md`, with development guidance in `docs/development.md`. D19: development happens in a separate worktree. |

## Decisions

### D1. Repository structure

```text
InterviewPrep/
├── README.md                 # clone → setup → train
├── CLAUDE.md                 # lean and role-neutral: ≤ 50 lines, no @ imports (D22)
├── academy.yaml              # tunables: scoring, SR intervals, gates, cadence
├── Pipfile, Pipfile.lock      # Pipenv: tooling + the fixed exercise package set (D21)
├── .academy-python           # gitignored, written by setup: path of the env's Python (D21)
├── pyproject.toml            # minimal: `academy` console script, pytest testpaths (D21)
├── docker-compose.yml        # optional: postgres
├── docs/roadmap.md           # build phases, timeline, how to build and how to study
├── docs/development.md       # build workflow, clean-room rule, model-selection note
├── protocols/                # shared rules every skill follows
│   ├── evaluation.md         # modes, rubric anchors, level caps, verdict scales
│   ├── persistence.md        # record formats, write order, save, corrections
│   ├── teaching.md           # cognitive load, comprehension checks, hint ladder
│   └── sources.md            # source hierarchy, citation & verification rules
├── curriculum/
│   ├── roadmap.md            # provisional phases (guidance, not a calendar)
│   └── <track>.md ×12        # front matter: competency catalog; body: outline + resources
├── progress/
│   ├── profile.md            # learner inputs only: availability, targets (D3)
│   ├── checkpoint.md         # current recovery checkpoint (written by skills)
│   ├── clock.yaml            # CLI-owned: active session start, timers (D12); never edited by Claude
│   ├── dashboard.md          # GENERATED
│   ├── skill-matrix.md       # GENERATED
│   ├── learning-history.md   # GENERATED
│   ├── weaknesses.md         # GENERATED
│   └── review-queue.md       # GENERATED
├── sessions/YYYY/            # append-only session and maintenance records
├── assessments/{baseline.md, weekly/, monthly/, final/, mock-interviews/}
├── exercises/<track>/<id>/   # learner-visible exercise material (created on demand)
├── .sealed/<id>/             # gitignored hidden solutions/tests/rubrics/bug notes
├── knowledge/                # learner's distilled notes; behavioral story bank
├── resources/{index.md, <track>.md}
├── templates/                # record and exercise templates used by skills
├── tools/
│   ├── setup.py              # bootstrap (D21)
│   ├── hook.py               # stdlib-only guard that hooks call (D21)
│   └── academy/              # helper CLI package (D4): cli, records, validate, scoring,
│                             #   schedule, gates, views, gitops, clock, exercises, db
├── tests/                    # pytest + fixtures + scenarios + calibration
└── .claude/
    ├── settings.json         # hooks, env, academy and .sealed/ permissions (committed)
    ├── settings.local.json   # generated by setup: additionalDirectories (gitignored)
    ├── skills/<9 skills>/SKILL.md
    └── agents/{exercise-author,exercise-grader}.md   # model: inherit (D13)
```

`.vscode/settings.json` hides `.sealed/` from the explorer and from search.

Pair and agentic workspaces live **outside** the repository, under `workspaces_dir` in `academy.yaml` (default `~/academy-workspaces/<id>/`). Claude Code loads every `CLAUDE.md` in a session's parent folders. A workspace inside the repo would therefore give the academy's rules, and a short path to `.sealed/`, to the coding-agent session. `doctor` warns if any parent folder of `workspaces_dir` contains a `CLAUDE.md`. Setup expands `workspaces_dir` to an absolute path and writes it to `additionalDirectories` in the gitignored `.claude/settings.local.json`, so `academy.yaml` stays the only place it is configured.

*Alternative rejected:* a `backend-interview-academy/` subfolder (the user chose the root).

### D2. Append-only records plus generated views

The only hand-written state is the **records** (sessions, assessments, mock interviews), `progress/profile.md` and `progress/checkpoint.md`. The CLI owns `progress/clock.yaml`. All five aggregate files in `progress/` are regenerated from the records by `academy rebuild`, and each carries a `GENERATED — do not edit` banner. The rebuild is deterministic and idempotent.

Anything that can be computed from records is computed, never stored: scores, the review queue, `start_date` (the completion date of the baseline), `mode` (`maintenance` once a passed final assessment exists, otherwise `training`) and `readiness_status` (`not-ready | ready | lapsed`, evaluated as of the given date; see D11). `brief`, `next`, `gates` and `rebuild` therefore all see a lapse the day it happens, without waiting for a save.

*Why:* duplicates and drift become structurally impossible, "never overwrite history" is enforced by the file layout, and the brief's file list is preserved. *Alternative rejected:* Claude edits the aggregate files directly. That is error-prone, hard to validate, and breaks idempotent saves.

### D3. Record format: Markdown with YAML front matter

Every record is a Markdown file. Its machine-readable part is YAML front matter, and its narrative (summary, observations, transcript highlights) is the Markdown body.

**Schema version.** Every record, the profile, the checkpoint and every exercise README carry `schema: 1` in their front matter from Phase 1 on. `validate` checks each file against the rules of its own version. Closed records are never migrated, so a later schema change adds version 2 rules and keeps version 1 valid.

**Timestamps come from the CLI.** `academy record new <type> [--skill S] [--subtype T]` creates each record with its ID (date plus the next free sequence number) and `started`. Claude writes evidence entries without `at`. `save` stamps every new evidence entry that lacks `at` with the current time, and stamps `ended` when a record's status leaves `in-progress`. Skills therefore save at least at each checkpoint and at close, so an item is dated to the session in which it was evaluated, not to the day its record was opened. `validate` rejects committed evidence without `at`, and any `at`, `started` or `ended` that differs from the value already committed.

Session record (`sessions/2026/2026-12-08-01.md`):

```yaml
---
schema: 1
id: 2026-12-08-01
type: session              # session | assessment | mock-interview | maintenance
skill: practice
model: claude-sonnet-5-5   # model that evaluated this record (for calibration audits)
subtype: null              # assessment: baseline|weekly|monthly|final; mock: coding|system-design|practical|pair|agentic|behavioral
status: completed          # in-progress | interrupted | completed
started: 2026-12-08T18:02  # set by `record new`
ended: 2026-12-08T19:31    # set by `save` on close
objectives: ["Sliding window: variable-size windows"]
evidence:
  - id: 2026-12-08-01.e1
    at: 2026-12-08T18:47   # set by `save`; orders the window and dates the item
    competency: algo.sliding-window
    activity: exercise     # lesson-check | explanation | exercise | assessment-item | mock | retention-check
    exercise: algorithms/ex-2026-12-08-01  # optional; ID from `academy exercise new`
    attempt: 1             # required with `exercise`; 1 for the first attempt
    mode: independent      # independent | guided | ai-assisted
    novelty: unseen        # unseen | variant | repeat
    difficulty: medium     # easy | medium | hard | n/a
    timed: true
    hints: 0
    outcome: pass          # pass | partial | fail
    level: 4               # demonstrated level 1–5 per rubric anchors
    estimate: null         # baseline only: diagnostic ceiling estimate
    dimensions: {concept: 4, application: 4, correctness: 5, efficiency: 4, communication: 3, judgment: null}
    note: "O(n) window found; empty input missed until tests ran."
weaknesses:
  - id: 2026-12-08-01.w1   # or an existing id when reinforcing/resolving
    action: opened         # opened | reinforced | resolved
    competency: algo.sliding-window
    description: "Doesn't enumerate edge cases before coding."
    evidence: [2026-12-08-01.e1]
pending: []                # unfinished items: {competency, kind, exercise?, note}
abandoned: []              # {exercise, reason}: exercises dropped for good (clears pending items, D3)
corrections: []            # {supersedes: <evidence-id>, reason: ...}
next: "Variant of a failed shrink-condition problem; then heaps intro."
---
```

`pending` holds items that were started but not evaluated. It is filled when a record is closed as `interrupted`. Each pending item stays in the review queue until a later evidence item on the same exercise (or, without an exercise, the same competency) exists. If its exercise can no longer be attempted, because its sealed material is missing (D13) or a later record lists it under `abandoned`, later evidence on the same competency clears it instead, so no pending item can be stuck forever. The checkpoint is overwritten by later sessions, so the record is where unfinished work is kept.

**Evidence integrity rules** (enforced by `validate`):
- Evidence that names an `exercise` must carry `attempt`. Among evidence that has not been superseded, each `(exercise, attempt, competency)` appears at most once, so the same attempt can't be recorded twice.
- `novelty: unseen` is allowed only on attempt 1 of an exercise that has no earlier non-superseded evidence. Later attempts are `repeat`. A variant is a separate exercise with `variant_of`, recorded as `variant`. Superseded evidence does not count as earlier evidence, so a re-grade after a corrected exercise (D13) keeps the attempt's original novelty.
- Evidence on a compromised exercise dated after its `compromised_at` must be `repeat` (D13).
- Evidence that names an exercise requires the exercise README to carry `verified_at` (D13).
- `ai-assisted` evidence on an exercise of kind `agentic` above level 1, and an agentic mock rating above 2 for decomposition, agent instructions or verification, require the exercise folder to contain `transcript.md` (D16).

Assessment and mock-interview records use the same schema. Mock interviews add `format`, `difficulty` (required for the coding format: `medium` or `hard`; `null` for other formats), `ratings` (one 1–5 rating for each dimension of the format, D11), `verdict`, and `final_loop` (the ID of the final-assessment record the mock belongs to, or `null`).

Profile front matter holds only learner inputs: `availability` and `targets`. `start_date`, `mode` and `readiness_status` are derived (D2). The 90-day clock starts at the baseline's completion, so build time does not count against it. Catalog front matter in `curriculum/<track>.md`:

```yaml
track: algorithms
tier: A
competencies:
  - {id: algo.sliding-window, title: Sliding window, core: true, phase: 1, prereqs: [algo.arrays-strings]}
```

*Alternatives rejected:* pure Markdown tables (fragile to parse, with no nesting) and separate JSON/YAML data files (they break the brief's "Markdown is the source of truth" principle and split narrative from evidence).

### D4. A helper CLI, deliberately small

`tools/academy/` is a plain Python package built on stdlib, PyYAML and pytest, with no framework. It is split from the start into small modules (cli, records, validate, scoring, schedule, gates, views, gitops, clock, exercises, db), so no single file grows large. It is installed into the Pipenv environment as an editable path dependency with an `academy` console script, and runs as `pipenv run academy <command>` (D21). Every date-dependent command accepts `--today` and `--now` (or the `ACADEMY_TODAY`/`ACADEMY_NOW` variables), so tests are deterministic. Its commands:

| Command | Purpose |
|---|---|
| `doctor` | Checks Python, the Pipenv environment, git, docker (optional), and the repo layout |
| `validate` | Checks schemas, references, mode/level caps, unique IDs, timestamps, and history immutability. A missing `.sealed/<id>/` is a warning, never an error (D13) |
| `rebuild` | Regenerates the five progress views |
| `record new <type>` | Creates a record with its ID and `started` timestamp, and prints its path (D3) |
| `save "<msg>"` | Stamps timestamps (D3), runs validate, then rebuild, then a scoped `git add` and a path-limited `git commit`, on the state branch only (D19). A no-op when nothing outside the generated views changed |
| `brief` | Compact status for the SessionStart hook (≤ 15 lines): mode, active checkpoint, due items, top recommendation |
| `tick` | One line for the UserPromptSubmit hook: current time, timer remaining, and session time against the budget. Silent when nothing is running |
| `next [--n 5]` | Ranked candidate activities, each with its reasons |
| `gates` | Readiness gate report, per track and per criterion |
| `scores [--competency X]` | Derived scores with the supporting evidence IDs (an explanation trail) |
| `test <exercise> [--hidden]` | Runs visible tests, or visible plus sealed tests in a temporary copy, and prints only pass/fail and failing test names |
| `exercise new <track> [--variant-of ID]` | Creates the exercise ID (date plus sequence number), its `exercises/<track>/<id>/` and `.sealed/<id>/` folders, and the README front matter with `created`, then prints the ID (D13) |
| `exercise verify <id>` | Checks the exercise against its own sealed material (D13) and, on success, stamps `verified_at` in the README. Prints only pass/fail per check, never test source or expected values |
| `exercise compromise <id> --reason "<text>"` | Stamps `compromised: true` and `compromised_at` in the exercise README |
| `unseal <exercise>` | Copies the reference solution and notes into `exercises/.../review/` once unsealing is allowed (D13). Refuses while an attempt is open or a retry is pending. `--forfeit` unseals early and cancels the pending retry |
| `timer start\|status\|stop\|pause\|resume` | Wall-clock timer stored in `progress/clock.yaml` |
| `session start\|end` | Records the active session's start time in `progress/clock.yaml`, for the budget shown by `tick` |
| `db up\|down\|status\|reset [<exercise>]\|psql` | Wraps Docker Compose for PostgreSQL. `reset <exercise>` rebuilds only that exercise's schema (D15) |
| `check` | Runs pytest and `validate` (system health) |

Expected size: about 2,500–3,500 lines across the modules, plus tests. That is the honest cost of this command set, not a target to exceed. *Why:* the rules for deriving scores, validating, scheduling and gating must be deterministic and testable, and left to an LLM they would drift between sessions. *Alternative rejected:* doing everything in prompts (inconsistent, untestable), or a full app with a database (violates the constraints).

### D5. Competency model

There are two levels: **12 tracks → competencies**, with roughly 6–12 per track and about 100 in total. IDs are `<prefix>.<slug>` with prefixes `py`, `algo`, `db`, `be`, `ds`, `sd`, `prac`, `fin`, `infra`, `lead`, `pair` and `ai`. `core: true` marks the competencies that gate readiness. Core counts are kept small so that the gates stay reachable in 90 days and maintainable afterwards: at most 5 core competencies per Tier A track and 3 per Tier B track, about 50 in total. `validate` checks these limits, which are set in `academy.yaml`. It also checks that every roadmap phase has at least one core competency, and that no prerequisite belongs to a later phase than the competency that needs it. A phase-1 competency that waited on a phase-2 prerequisite would never unlock, because phase 2 opens only after phase 1 is mostly done. Technical communication is not a competency: it is a rated **dimension** on all evidence, and its gate uses that dimension (D11). Phase 1 writes the catalog for all 12 tracks (IDs and titles only), because the baseline, scheduler and gates need all of it.

**Changing the catalog after evidence exists.** Closed records can't be edited (D12), so a competency ID that any record references is never deleted or renamed in place. It is **retired** instead: the entry stays in the catalog with `retired: true` and an optional `replaced_by: <id>`. The rules:
- `validate` accepts retired IDs in closed records, and rejects them in new evidence and in in-progress records. Deleting a referenced ID fails validation with a message that says to retire it.
- Scoring, scheduling and gates read evidence on a retired ID as evidence on its `replaced_by` target. `replaced_by` chains are followed, and `validate` rejects a cycle or a chain that ends in a retired ID. Evidence on a retired ID without `replaced_by` stays in history and counts for nothing.
- A retired competency is never core, never scheduled and never gated. When one competency is split in two, `replaced_by` names the closer successor, and the other one starts unassessed.
- Unreferenced IDs (most of the catalog before its track is taught) can still be edited or removed freely.

This keeps catalog revisions from the content batches (D20) and the recalibration (Open Questions) from making history invalid, which would otherwise block every save.

### D6. Evidence modes and level caps (enforced by `validate`)

- `independent` requires `hints == 0`. Any hint or mid-attempt teaching makes the item `guided`.
- `guided` → `level ≤ 3`. `outcome: fail` → `level ≤ 2`. `outcome: partial` → `level ≤ 3`.
- `novelty: repeat` (a seen problem or answer) → `level ≤ 3`. Levels 4 and above need `unseen` or `variant`. An external problem counts as `unseen` only when the learner declares they have not seen it, and the evidence `note` records that declaration.
- `ai-assisted` with `hints > 0` → `level ≤ 3`. This is the guided cap, applied within the assisted family.
- **Interviewer interaction is not a hint.** These do not count as hints:
  - Answering the learner's requirement or clarification questions.
  - Probing follow-ups that do not suggest an approach ("What is the complexity?", "What if the input is empty?").
  - Scripted requirement changes.
  - In the pair format, the collaborator answering questions about the codebase or an external API as a real colleague would.

  Anything that suggests an approach, points at a bug's location, or corrects an error is a hint. Each format's rubric lists its allowed interactions.
- `level` is assigned with the rubric anchors in `protocols/evaluation.md`. They define levels 1–5 for each activity kind (concept explanation, coding, SQL, design, debugging, code review, refactoring, performance investigation, incident investigation, behavioral), and each anchor names observable evidence. For example, coding level 4 is: unseen, solved without hints, correct complexity stated, edge cases tested, hidden tests pass, within the time limit if timed.
- Reading, lesson completion or self-report never produce evidence above level 1. `lesson-check` items are capped at 2.

### D7. Score derivation (deterministic)

For each competency and each mode family (independent = `independent` + `guided`; assisted = `ai-assisted`), excluding superseded items:

1. Take the **window**, with items ordered by `at` and then by position in the record. A **capped pass** is an item with `outcome: pass` whose level is capped by its kind: a `lesson-check`, a `novelty: repeat` item, or a `guided` item. The window is the most recent `W` items (default 6) that are not capped passes, plus every capped pass more recent than the oldest of them (all capped passes, if there are fewer than `W` other items). A capped pass can therefore add support at the levels it is allowed to reach, but it never pushes stronger evidence out. Re-teaching a subtopic or retrying an old exercise can't lower a score. Fails and partials still enter the window normally, and they remain the mechanism for regression.
2. `score` = the highest `L` for which at least `k(L)` window items have `level ≥ L` (defaults: `k = {1:1, 2:1, 3:2, 4:3, 5:3}`), subject to qualifiers:
   - L ≥ 4: the qualifying items carry no hints (`independent` in the independent family, `ai-assisted` with `hints == 0` in the assisted family), at least one is `unseen`, and their `at` dates fall on at least 2 distinct days.
   - L = 5: additionally at least one qualifying item is from an assessment or mock, and it was `timed` where the format allows.
3. **Retention cap (per family):** let `c` be the latest *capping item* in this family: a `retention-check` item, or a weekly, monthly or final assessment item. If `c` has level `r`, the score is limited to `max(r + 1, s')`, where `s'` is the score computed by steps 1–2 from the items after `c` only. A failed retention check therefore can't be outweighed by successes from before it, but new evidence of recovery lifts the cap without waiting for another retention check. Baseline items never cap. They are a first diagnostic sample, not a retention measurement, and would otherwise hold a score down until the competency happened to be reassessed. An item caps only its own family: an ai-assisted retention check never caps the independent score.
4. **Staleness:** a competency whose gate-family score is ≥ 3 is `stale` when its spaced-repetition review (D8) is overdue by more than `stale_grace_days` (default 14). Staleness follows the review schedule, not a fixed age, so a well-retained competency on a 120-day interval is not stale at day 61. The score is unchanged, the overdue review ranks high in `next`, and the gates count the competency as unmet.
5. No evidence → 0 ("not assessed").

Track summary: `min` and `mean` over core competencies, and the count unassessed. *Why the window:* one failure among several successes does not erase a skill, but a run of failures pushes the successes out, which gives regression without a manual decision. *Alternatives rejected:* Claude setting the matrix by judgment (inflation risk), and Elo/IRT-style models (opaque, and excessive for one learner).

### D8. Spaced repetition

Each competency with a score ≥ 1 in its **gate family** has an interval ladder `[1, 3, 7, 14, 30, 60, 120]` days, indexed by consecutive successful reviews. The gate family is the assisted family for the AI-assisted coding track, and the independent family for every other track (D11). Only evidence in that family is a **review**: any evaluated item on the competency counts (practice, retention check, assessment item or mock), so ordinary practice counts, but AI-assisted practice never keeps an independent schedule fresh.

Review outcomes are judged against the family score **just before** the review. The schedule is computed by replaying evidence in `at` order, so it is deterministic. Each item is classified first:

| Review | Class |
|---|---|
| `pass` and `level ≥ score_before − 1` (any `pass` when `score_before` is 0) | success |
| `pass` below that level, or `partial` | weak |
| `fail` | fail |

**At most one ladder change per competency per day.** The day's outcome is the worst class among that day's reviews of the competency:
- fail: reset to 0 (due in 1 day);
- weak: step back by 1 (not below 0);
- success: +1, but **only if the day is on or after the current due date**. A success before the review is due changes nothing: not the index and not the due date. Practising several times in one session therefore cannot push the next review weeks out, and practising every day cannot keep postponing it either.

A day that changes the index sets `last_review` to that day. `due = last_review + interval`. A failed exercise schedules a **retry** after 2 days and a **variant** after 7. The review queue view lists due and overdue items with reasons, plus pending items from interrupted records (D3). All the numbers are in `academy.yaml`.

**Load cap:** at most `max_reviews_per_day` (default 3) review activities are recommended per day, using up to 40% of the daily budget. Overflow is ordered by how overdue each item is relative to its interval. Retention checks inside a `weekly-maintenance` session are planned separately and do not count against the daily cap. After the baseline, first review dates are spread deterministically over 14 days (ordered by a hash of the competency ID), so dozens of competencies do not fall due together. At steady state, about 100 competencies on 30–120-day intervals need roughly 5–8 reviews a week, which fits the maintenance budget.

**Backlog:** while competencies are being learned on short intervals, more than 3 reviews a day can fall due, and anything the cap defers can become stale (D7). The scheduler therefore raises the daily cap to `max_reviews_per_day_backlog` (default 6) whenever the due-and-overdue count is more than the normal cap can clear within `stale_grace_days`. `brief` shows a one-line backlog warning, and the gate report marks a competency `stale (backlog)` when it went stale during a backlog. The gate still counts it as unmet. The marker explains the cause; it does not excuse it.

*Alternative rejected:* SM-2 ease factors, which add tuning burden for no clear gain at this scale.

### D9. Choosing the next activity

`academy next` ranks candidates by a transparent weighted sum. The terms are: overdue reviews (scaled by days overdue relative to the interval), open weaknesses (reinforced ones weigh more), failed-exercise retries that are due, assessments that are due (weekly, monthly), core competencies that are unassessed and belong to an open roadmap phase, and current-phase competencies below target whose prerequisites are ≥ 3. A small balance term covers tracks not touched recently. A per-phase track weight from `academy.yaml` raises leadership/behavioral and the interview-format tracks in roadmap phase 3. Candidates whose competency has a baseline `estimate ≥ 3` and a score below it get the activity type `verify` (an exercise) rather than `teach`. Claude picks from the top 5 and states why. If the learner overrides the choice, the override is recorded in the session's `objectives`. **Roadmap phases open by evidence, not dates.** Phase 1 is open from the start. Phase n+1 opens when at least `phase_advance_ratio` (default 0.8) of phase n's core competencies have a score ≥ 3 in their gate family (assisted for the AI-assisted coding track, independent for every other track, D8), and phase n's remaining competencies stay in the ranking. Day ranges appear only as a pace indicator (ahead or behind). Before new teaching, each competency also needs its prerequisites at ≥ 3, each judged in its own gate family.

**Difficulty and time limits follow evidence.** Every exercise candidate from `next` carries a difficulty and a time limit, which the skill passes to `exercise-author`. Difficulty comes from the gate-family score, or from the baseline `estimate` for `verify` candidates:
- easy at score ≤ 2;
- medium at 3;
- at 4 or above, medium, rising to hard once the last two medium attempts on the competency passed hint-free.

Difficulty steps down one level after a failed latest attempt on the competency. Attempts are timed from score 3 upward, using the limits per difficulty in `academy.yaml` (defaults: easy 20, medium 35, hard 50 minutes). Below 3 they are untimed. Assessments and mocks set their own limits. A weak area therefore cannot be skipped to keep to the calendar. Tracks the baseline does not cover (fintech, infrastructure, pair programming, AI-assisted coding, leadership) are not pulled into the first month, although `behavioral-interview` stays available on demand. Database availability affects only this live output, never the generated views.

### D10. Shared protocols plus thin skills

Each `SKILL.md` contains a short procedure: its trigger, the files it reads, its steps, the evidence it records and its persistence steps. It references the `protocols/*.md` documents rather than restating them. CLAUDE.md stays short and is always loaded: roles, session-start read order, about ten non-negotiable rules, and commands.

| Skill | Responsibility | Writes |
|---|---|---|
| `training-session` | The daily entry point. Restores context, runs `next`, sets objectives, teaches or delegates to other skills, closes the session | session record, checkpoint |
| `practice` | One targeted exercise at a time (coding, SQL, conceptual, design, refactoring). Also runs AI-permitted practice and pair-style practice in an outside workspace (D16) | exercise (via subagent), evidence |
| `debug-session` | Practical-engineering exercises with hidden material: debugging (investigation, fix, root cause), code review, performance investigation, incident investigation (D14) | exercise (via subagent), evidence |
| `mock-interview` | Formats: coding, system-design, practical, pair, agentic, behavioral. Timed, with interviewer persona, verdict and debrief | mock record |
| `assess` | `baseline`, `weekly`, `monthly`, `final` with fixed structures | assessment record |
| `training-progress` | Read-only review: scores with evidence trails, weaknesses, gates, history, next steps | nothing (or `rebuild`) |
| `behavioral-interview` | STAR story bank coaching, leadership scenarios, practice answers | `knowledge/behavioral/`, evidence |
| `weekly-maintenance` | Mixed retention review. Training mode: 60–90 min. Maintenance mode: plans the 2–3 h/week | maintenance record |
| `save-progress` | Checkpoint at any moment. Validates, rebuilds and commits | record (in-progress), checkpoint, commit |

**Record ownership.** Every evaluation is written to exactly one record:
- If the checkpoint names an open record, the skill appends to it.
- Otherwise `practice`, `debug-session`, `behavioral-interview` and `training-session` create a `type: session` record, and `weekly-maintenance` creates a `type: maintenance` record. Both go in `sessions/YYYY/`.
- `assess` writes to `assessments/baseline.md` or `assessments/<subtype>/`.
- `mock-interview` writes to `assessments/mock-interviews/`.

*Alternative rejected:* one mega-skill with modes (a large context load every time, and hard to evolve).

### D11. Readiness gates (defaults in `academy.yaml`)

- **Tier A** (python, algorithms, databases, backend, distributed-systems, system-design, practical-engineering, fintech): every core competency has independent score ≥ 4 and is not stale.
- **Tier B** (infrastructure, pair-programming, ai-assisted, leadership): every core competency ≥ 3, with a displayed target of 4. For ai-assisted, the assisted score is used. Pair, agentic and behavioral formats must also pass in the final mock loop.
- **Repetition (to attain readiness):** each track has at least 3 qualifying items at threshold, spanning at least 14 days, all within the last 60 days. Items qualify in the mode family the track's gate uses: the assisted family for AI-assisted coding, and the hint-free independent family for every other track.
- **Algorithms:** among the last 10 unseen, independent, timed medium attempts, at least 7 pass. At least 3 hard attempts at level ≥ 3 fall within the last 60 days.
- **Communication:** the mean `communication` dimension over the last 15 rated items with `mode: independent` is ≥ 4.0. Guided items are excluded, because help received during the attempt makes the rating unreliable.
- **Final mock loop**, within a rolling `final_window_days` (default 21): 2 coding interviews (medium and hard), system design, practical/debugging, pair, agentic and behavioral. Each must have a verdict ≥ `hire` on the scale `strong-no-hire | no-hire | lean-hire | hire | strong-hire`, except the **hard coding mock (the coding mock with `difficulty: hard`, D3), which passes at `lean-hire` or better**. The medium coding mock is the one with `difficulty: medium`. That matches the brief's bar of "meaningful Hard-level problem-solving ability" and the algorithms gate's hard criterion (level ≥ 3), rather than requiring a near-complete hard solution. Both bars are in `academy.yaml`. `assess final` refuses to start until every other criterion passes, and names what is missing.
  - **Records.** `assess final` opens one loop record, `assessments/final/<id>.md` (`type: assessment`, `subtype: final`). It stays `in-progress` while the loop runs and lists the IDs of its mocks. Each final mock is an ordinary mock-interview record with `final_loop: <loop id>`. Only mocks that name the loop and started after the loop record count, so mocks taken earlier through `mock-interview` do not. `assess final` closes the loop record with `result: passed`, or with `result: abandoned` if the learner stops the loop. `validate` rejects `result: passed` unless the linked mocks meet the loop rule as of the record's `ended`. The derived `mode` becomes `maintenance` at that `ended` time (D2).
  - A failed format returns to training and can be retaken after at least `final_retake_gap_days` (default 3).
  - Earlier passes keep counting while all required passes still fit inside one window. When one falls outside the window, that format must be passed again.
  - If a non-mock criterion fails during the loop, the loop pauses (no new mocks) until it passes again. Passes already earned keep their dates.
  - *Why 21 days rather than 14:* it leaves room to retrain and retake one format without redoing the others.
- **Mock dimensions.** Each format has a fixed set of dimensions, listed in `protocols/evaluation.md`, and a mock record's `ratings` must contain exactly that set. The key dimension of each format is marked with \*:

  | Format | Dimensions |
  |---|---|
  | coding | problem solving, correctness\*, efficiency, code quality, testing, communication |
  | system-design | requirements, architecture, data model, scaling and reliability, judgment\*, communication |
  | practical | investigation, correctness\*, testing, code quality, communication |
  | pair | collaboration, correctness\*, incremental delivery, adaptability, communication |
  | agentic | decomposition, agent instructions, verification, judgment\*, correctness, communication |
  | behavioral | STAR structure, ownership, impact, judgment\*, communication |

- **Verdicts are derived, not judged.** Each format's rubric rates its dimensions from 1 to 5, and the verdict follows from those ratings. The rules are checked **in this order**, and the first that matches wins:

  | Order | Verdict | Rule |
  |---|---|---|
  | 1 | `strong-no-hire` | Any dimension at 1 |
  | 2 | `strong-hire` | Mean ≥ 4.5 and no dimension below 4 |
  | 3 | `hire` | Mean ≥ 3.5, no dimension below 3, and the format's key dimension ≥ 4 (correctness for coding, practical and pair; judgment for system design, agentic and behavioral) |
  | 4 | `lean-hire` | Mean ≥ 3.0 and at most one dimension at 2 |
  | 5 | `no-hire` | Everything else |

  `validate` rejects a verdict that does not match its ratings. The thresholds are in `academy.yaml`.
- Readiness is declared **only** by a passed `assess final`. From that record on, the derived `mode` is `maintenance` and the derived `readiness_status` is `ready` (D2). A partial pass is reported per track and never as readiness.
- **Lapse (to keep readiness):** in maintenance mode, `readiness_status` is evaluated against a *retention* form of the gates, as of the given date: every core competency is at threshold and not stale (D7). The 60-day repetition criterion and the final loop are not required again. Readiness therefore does not lapse just because evidence ages. It lapses on negative evidence (a retention check or reassessment that lowers a score) or on a review overdue past its grace period. Because the status is derived, a lapse shows at the next `brief`, even after weeks without a save. A lapsed track goes to the top of the training queue. The status returns to `ready` once, after the lapse date, that track passes its full gate again and one mock in a related format passes.

### D12. Session recovery

`progress/checkpoint.md` (front matter) holds `session`, `skill`, `activity`, `state`, the active exercise and attempt, `completed` and `pending` steps, partial answers and observations, and `resume` instructions. Skills write the checkpoint; the CLI never does. Timer and session-start state lives in `progress/clock.yaml`, which only the CLI writes, so the two writers never touch the same file. `save` commits both. The session record is written with `status: in-progress` and updated in place until it is closed. The validator allows edits only to records whose committed status was `in-progress`. `completed` and `interrupted` records are both closed and may only gain `corrections`. Declining a resume closes the record as `interrupted` and copies its unevaluated items into the record's `pending` list (D3). The one exception is an unfinished baseline: it stays `in-progress`, and `assess baseline` resumes it later. A second baseline is refused only once one has completed, and an explicit `--redo` is still allowed.

A **SessionStart hook** runs `python tools/hook.py brief` (D21), so every new Claude Code session begins with checkpoint awareness. Before setup, or when Pipenv's environment is missing, the hook prints one line telling the learner to run setup, creates nothing, and does not fail. Hooks run in whatever folder the session is in, so every hook command first changes to `"$CLAUDE_PROJECT_DIR"`.

Claude has no clock of its own. A **UserPromptSubmit hook** therefore runs `python tools/hook.py tick`, which reads `progress/clock.yaml` and adds one line to each prompt (current time, timer remaining, session time against the budget) only while a timer or session is active. This is how Claude announces time expiry and proposes wrapping up when the budget is reached. `training-session` (and any skill, if invoked directly) checks for an active checkpoint first and offers to resume before starting new work. When a record is resumed, the timer continues from stored timestamps, and paused time is excluded for assessments that permit breaks.

### D13. Sealed exercises and the `exercise-author` subagent

When an exercise is needed, the calling skill asks the `exercise-author` subagent for one. The request gives competency, difficulty, kind, novelty requirements and the IDs of exercises already used. The subagent writes the learner-visible files to `exercises/<track>/<id>/` (README prompt, starter code, visible tests) and the hidden files to `.sealed/<id>/` (reference solution, hidden tests, rubric, and for debugging, `bug-notes.md`). It returns only the exercise ID and a one-line, non-revealing description.

**Exercise IDs and dates come from the CLI.** `exercise-author` gets its ID from `academy exercise new` (D4), which also creates both folders and stamps `created`. It never invents a dated ID. When the learner reports seeing hidden material, the skill runs `academy exercise compromise`, which stamps `compromised_at`.

**Every exercise is verified before it is presented.** A wrong hidden test or a bug that does not reproduce would produce fail evidence the learner cannot see or challenge, and that evidence would lower scores, schedule retries and keep the reference sealed. `exercise-author` therefore runs `academy exercise verify <id>` before it returns, fixes its own material and re-runs until verification passes, and returns failure instead of an ID if it cannot. Verification runs the sealed material in a temporary copy and checks, by kind:
- `coding` and SQL: the reference passes every visible and hidden test, and the starter fails at least one.
- `debugging`: the unfixed project shows the stated symptom (the named test fails, or the stated error occurs), and the reference fix passes every test.
- `refactoring`: both the starter and the reference pass every test.
- `performance`: the starter fails the sealed benchmark, and the reference passes it and every functional test.
- `code-review`, `incident`, `conceptual`, `design` and `agentic`: the required sealed files exist and the rubric is not empty (planted issues for code review, trap notes for agentic tasks).

On success it stamps `verified_at` in the README, and `validate` rejects evidence on an exercise without it (D3). SQL exercises need the database to verify, so they are unavailable while it is down, as D15 already requires.

**Disputing a grade.** If the learner believes a hidden test or a rubric point is wrong, the skill sends the disputed test name or point to `exercise-grader`. The grader checks it against the README's stated requirements and the reference, and returns only `valid` or `defective` with a non-revealing reason. When it is defective:
- The original evidence is superseded through `corrections` (reason `defective-exercise`), so the failure and the retry and unseal lock it caused disappear from the derived views.
- `exercise-author` fixes the sealed material and re-runs `exercise verify`. The learner's saved submission is then graded again and recorded as new evidence for the same attempt, with its original novelty (D3).
- If the material cannot be fixed, the exercise is listed under `abandoned` and its competency is rescheduled.

A dispute the grader judges `valid` changes nothing. Disputes are recorded in the record's narrative body.

**Sealed material has two parts.** In `.sealed/<id>/`:
- `interviewer.md` exists only for mock items. It holds the problem's intended clarifications, the scripted requirement change, the planned follow-up questions and the format's rubric dimensions. It must not contain the solution, the hidden tests or any trap. The main session **may** read it during a mock, because a realistic interviewer has to answer clarifying questions and change requirements on cue.
- Everything else is **grader-only**: the reference solution, hidden tests, rubric details, `bug-notes.md` and agentic trap notes.

The main session never reads grader-only material while an attempt is open. Evaluation and hints go through the **`exercise-grader` subagent**. During a mock, the interviewer judges the learner's approach live by reasoning and from `interviewer.md`, and the grader produces the end-of-mock ratings. It reads the sealed material, the learner's submission and the test results, and returns one of two things:
- A proposed outcome, level and dimension ratings, with the specific gaps described in non-revealing wording.
- When a hint is requested, the text for exactly the requested rung.

The main session reviews the result and writes the evidence, and the validator's caps still apply. This keeps solution text out of the main session's context, and so out of its replies and later hints.

**When the reference is unsealed.** After a passing attempt closes, `unseal` makes the reference available for the debrief. After a **failed or partial** attempt, the reference stays sealed until the scheduled retry (D8) closes, whatever its outcome. Until then the debrief uses the grader's non-revealing gaps, so the retry still tests understanding rather than memory. The learner may run `unseal --forfeit` to see it early. That cancels the retry, and the variant stays scheduled.

What the UI shows is a separate question. Claude Code can display a subagent's own tool calls, including the content of the files it writes, in an expandable view. The honor system covers that view: the learner does not expand subagent activity during an open attempt. The task 8.1 dry run records exactly what is visible, and `protocols/evaluation.md` states the rule.

Permission prompts are the other exposure. A prompt to approve a write shows the file's content. `.claude/settings.json` therefore allows `Read`, `Write` and `Edit` on `.sealed/**` (and `academy test --hidden`) without prompting, so creating and grading an exercise never opens an approval dialog.

Both subagents declare `model: inherit`. They run on whatever model the learner chose for the session, because the brief forbids switching models without the user (brief, "Model Selection").

`.sealed/` is gitignored, so it does not survive a fresh clone, a move to another machine, or a separate git worktree. If `.sealed/<id>/` is missing, `doctor` and `validate` report the exercise as `unusable` as a **warning**, not an error, so commits in a development worktree are not blocked. On the state branch, the training skills close any open attempt on it without evidence, list the exercise under the current record's `abandoned` (which clears its pending items, D3), and reschedule its competency.

Generating a 200–800-line debugging project for every exercise is costly under Claude Pro limits. `exercise-author` may therefore reuse a small rotated set of sealed base projects in `.sealed/_scaffolds/`, and the injected bug is always new. `academy test --hidden` prints only failing test **names**. Clean-room rule: during **implementation** of the academy, no real exercise content is generated. Tests use synthetic fixtures. If a leak happens, `academy exercise compromise` marks the exercise, and evidence dated after `compromised_at` must be `novelty: repeat` (enforced by `validate`, D3).

For algorithms, exercises may instead reference external problems by URL. These count as `unseen` only on the learner's declaration (D6). Claude evaluates the learner's solution and runs it against the examples plus its own sealed edge-case tests.

*Alternative rejected:* a pre-authored bank (the user would see it being built).

### D14. Exercise execution

Exercises run locally with pytest in the project's Pipenv environment. Exercises may use only the standard library and the fixed **exercise package set** in the `Pipfile`: `fastapi`, `httpx`, `pytest-asyncio` and `psycopg[binary]`. That covers HTTP services and clients, asyncio tests, and SQL. Fake external APIs for pair exercises use `httpx.MockTransport` or a small FastAPI app inside the exercise. Each exercise's front matter lists what it `requires`, and `validate` rejects a package outside the set. Adding a package is a deliberate change to the `Pipfile` and its lock file, never something the exercise author does on its own. Debugging exercises are small multi-file projects (roughly 200–800 lines) with a symptom: a failing test, a bug report or a stack trace. Timed attempts use `academy timer`. When time runs out, the attempt ends: work submitted after that point is recorded with `timed: false` and cannot qualify for timed criteria. Repository-level pytest (`academy check`) collects only `tests/`, configured by `testpaths` in `pyproject.toml`. The visible starter tests in `exercises/`, which fail by design, never run there. `academy test <id>` always passes the exercise's path explicitly. System-design and conceptual exercises have no code. They are evaluated against the sealed rubric, and the learner's design is saved in the exercise folder.

**Practical-engineering kinds.** Besides debugging, the exercise kinds include:
- `code-review`: a diff or small pull request with planted issues. It is graded on the issues found, how their severity is judged, and false positives.
- `refactoring`: a working but messy module with passing tests. The tests must still pass afterwards, and the structure is graded against the rubric.
- `performance`: slow code with a symptom. The learner profiles it and fixes it, and a sealed benchmark test sets the required speed-up.
- `incident`: a bundle of logs, metrics and a timeline. The learner writes up the root cause, mitigation and follow-ups, graded against the sealed rubric.

Each kind has its own rubric anchors (D6). The baseline's debugging and code-review section uses the `debugging` and `code-review` kinds.

**The infrastructure track is theory and learning, not hands-on.** Its exercises are `conceptual` and `design` items only. Examples: choosing between SQS, SNS and Kafka for a scenario; designing IAM boundaries; picking a deployment strategy; explaining what a supplied Terraform plan, Kubernetes manifest or CI pipeline does and where it would fail; reasoning through an incident timeline. Any artifact is supplied as text. No AWS account, Terraform, Kubernetes cluster or extra local tooling is required, and nothing is executed. The concept and design rubric anchors cover levels 1–5, so the track's tier-B gate is reachable with hint-free conceptual evidence. Hands-on Docker and Compose experience comes only incidentally, from the academy's own optional PostgreSQL service.

### D15. PostgreSQL is optional

`docker-compose.yml` defines `postgres:16` on host port `54329`, with a named volume. Each SQL exercise gets its own schema (`ex_<id>`), built from the exercise's `setup.sql`. `academy db reset <exercise>` drops and rebuilds that schema, and `academy db reset` with no argument recreates the whole volume. Compose init scripts run only when a volume is first created, so they cannot reset individual exercises. SQL exercises connect through `psycopg` in pytest, or through `academy db psql`. If Docker or the DB is unavailable, `doctor` and `next` mark DB-execution activities as unavailable. The scheduler then substitutes non-execution activities (query reasoning, EXPLAIN plan reading from a supplied plan, schema design) or other tracks. Nothing else depends on Docker.

### D16. AI-permitted (agentic) mode

`mock-interview agentic` and AI-permitted practice create `<workspaces_dir>/<id>/`, outside the repository (D1). It is a small repo with its own `CLAUDE.md` that tells an agent it is a coding assistant. The task is seeded with verification traps, such as an under-specified requirement, a plausible but wrong API assumption, or a flaky test. The learner opens a **second** Claude Code session in that workspace to act as the agent. The main session stays the interviewer and evaluates task decomposition, agent instructions, verification, detection of hallucinated or incorrect output, delegation decisions and final correctness. It does this from the agent session's transcript, the workspace's git history and the test results. All of that evidence is `mode: ai-assisted`.

**The agent transcript is required evidence.** Decomposition, agent instructions and verification happen in the second session, which the main session cannot see. Judged from the learner's narration alone, they would be self-report, which D6 caps at level 1. Before the debrief, the learner therefore exports the agent session's conversation into the workspace with Claude Code's `/export` command. The skill copies it to `exercises/ai-assisted/<id>/transcript.md`, where it is committed with the exercise, and `exercise-grader` reads it with the sealed trap notes. The exercise kind is `agentic`. Without the transcript, evidence from the task is capped at level 1, and an agentic mock's decomposition, agent instructions and verification ratings are capped at 2, so its verdict is at best `no-hire`. `validate` enforces both caps (D3). The narration remains useful context but is never the basis for a rating above that cap. Task 13.3 confirms the export format, and the subagent-as-agent fallback (Risks) needs no export, because its prompts are already in the main session. `exercise-author` writes the workspace task and its traps, and the trap notes go into `.sealed/<id>/`. The main session reads the workspace's git history through the `additionalDirectories` entry that setup writes to `.claude/settings.local.json` (D1). Pair-format workspaces use the same location.

**Practice outside mocks.** The AI-assisted coding and pair-programming gates need repeated evidence across 14 days, so full mocks can't be the only source. `practice` therefore has two extra modes that use the same workspace machinery:
- `practice --ai-permitted <competency>`: a 30–45-minute task with one seeded trap, done through a second Claude Code session. The evidence is `ai-assisted`.
- `practice --pair <competency>`: a small unfamiliar repository with a collaborator persona and one requirement change. Colleague-style answers are not hints (D6), and the evidence stays `independent`.

Both are shorter than a mock and produce no verdict.

### D17. Instruction protocol (cognitive load)

`protocols/teaching.md` sets these rules:
- Teach one concept chunk at a time, around 250 words or fewer, before a comprehension check or exercise.
- Give one exercise at a time.
- After two failed checks, switch to an alternative explanation with a smaller step.
- Expand only on struggle or request.
- Use tables and diagrams only when they reduce load.

Hint ladder for evaluated attempts: nudge question (a question that directs attention) → concept pointer → approach sketch → solution, and the solution comes only once unsealing is allowed (D13). Each rung is recorded, and any rung changes the mode to `guided`. Interviewer persona during mocks: realistic follow-ups, no unprompted help. D6 lists the interviewer interactions that are not hints.

### D18. Source grounding

`protocols/sources.md` ranks sources: official documentation and specifications, papers, textbooks, reputable engineering publications, then talks and courses. Rules:
- Cite only URLs that are in `resources/` or that were fetched and verified in the current session. A verified URL is added to `resources/<track>.md` with its type, version and verified date.
- Label version-sensitive claims, mark opinions and trade-offs, and state uncertainty explicitly.
- Each technical lesson cites 1–3 sources.

`resources/` is seeded per track as content phases reach it, not all at once.

### D19. Auto-commit

`academy save` stages only the academy's state paths (`sessions/`, `assessments/`, `progress/`, `exercises/`, `knowledge/`, `resources/`, `curriculum/`). It commits with the message `progress(<record-id>): <checkpoint|close|...> — <summary>` and never pushes. The commit is path-limited (`git commit -- <state paths>`), and `save` refuses if any other path is staged, so unfinished development work is never swept into a progress commit.

**When a save is a no-op:** if nothing changed in the state paths apart from the five generated views, `save` makes no commit and reports success. The views depend on the date, so a rebuild on a new day changes them even when no record did. Those view-only changes are committed with the next real save instead of producing a commit of their own.

Saves run only on the state branch (`state_branch` in `academy.yaml`, default `main`). On any other branch, `save` refuses and explains why. Academy development happens on feature branches in a separate git worktree (for example `../InterviewPrep-dev`), so unfinished development never blocks training on `main`. Two consequences of the worktree:
- Pipenv keys its environment to the project folder, so the dev worktree needs its own `python tools/setup.py` run.
- All worktrees share one set of git hooks, so dev commits are validated too. The dev worktree has no `.sealed/`, so missing sealed folders are warnings (D13).

Setup installs a git pre-commit hook that runs `python tools/hook.py validate` from the committing worktree's root (`git rev-parse --show-toplevel`), so manual commits are checked too. If the environment is missing, the hook fails and tells the learner to run setup, so unvalidated state is never committed. Validation failure aborts the save with actionable errors, and the skill fixes the record and retries.

### D20. Curriculum content is incremental

Phase 1 delivers the catalog and roadmap only. Track bodies (an outline of concepts in teaching order, common pitfalls, and interview angles) and resources are written in batches just before the roadmap needs them. Batch 1 is python, algorithms, databases and backend (Days 1–30). Lessons are generated live from the outline plus sources, and are not stored as prose.

### D21. Commands and launchers

The `Pipfile` pins `python_version = "3.12"`. It lists PyYAML, pytest, the exercise package set (D14), and the repository itself as an editable path dependency (`academy = {path = ".", editable = true}`). A minimal `pyproject.toml` (name, version, one console script `academy = "academy.cli:main"` with the package under `tools/`, and pytest's `testpaths = ["tests"]`) makes `academy` an executable inside Pipenv's environment. `pipenv run academy <command>` therefore works identically in Git Bash and PowerShell, and from any subfolder Pipenv can locate the `Pipfile` from. `.claude/settings.json` sets `PIPENV_MAX_DEPTH=6` so that holds for exercise folders. The CLI finds the repository root from its own location, never from the current folder. No launcher scripts are needed.

Setup is `python tools/setup.py [--with-db]`, run with any Python 3.12 that has Pipenv. It:
1. Checks that Pipenv is available, and prints install instructions if it is not.
2. Runs `pipenv sync`, which creates Pipenv's environment if needed and installs exactly what `Pipfile.lock` pins.
3. Writes the environment's Python path, as reported by `pipenv --py`, to the gitignored `.academy-python`, and installs the pre-commit hook.
4. Initializes `progress/profile.md` from its template if it is missing.
5. Writes `.claude/settings.local.json` with the absolute `workspaces_dir` in `additionalDirectories`, merging with any existing content.
6. Runs `doctor`, and with `--with-db` starts Postgres.

**Hooks never call `pipenv run`.** In a folder with a `Pipfile` and no environment, `pipenv run` silently creates an empty virtualenv. This was observed with Pipenv 2023.11.15: about 4 s, followed by "`academy` is not recognized". Hooks run before setup and on every prompt, so they call the stdlib-only guard `python tools/hook.py <brief|tick|validate>` instead. It finds its worktree root from its own location. It reads `.academy-python` and, if that path exists, runs `<env python> -m academy.cli <command>`. If the file or the interpreter is missing, it prints one line telling the learner to run setup and creates nothing. For `brief` and `tick` it then exits 0. For `validate`, the pre-commit hook, it exits 1. Each worktree has its own `.academy-python` from its own setup run. Calling the environment's Python directly also removes Pipenv's startup cost from every prompt. Skills and the learner still use `pipenv run academy` after setup.

Setup never creates a virtual environment by hand. `.claude/settings.json` sets `PIPENV_VERBOSITY=-1`, so Pipenv's own notices do not reach Claude's context. *Alternatives rejected:* a hand-made `.venv` plus shell launchers (two launchers to maintain, no lock file), and a `[scripts] academy = "python tools/academy.py"` entry (its relative path breaks whenever the command runs outside the repository root). All training happens through slash commands such as `/training-session`, `/assess baseline`, `/practice algo.heaps`, `/save-progress` and `/training-progress`.

### D22. Lean always-loaded context

`CLAUDE.md`, the SessionStart output, the per-prompt `tick` line and every skill's `description` load into **every** new Claude Code session. They hold only what every session needs, and everything else loads on demand.

- **`CLAUDE.md` budget:** at most 50 lines and 3 KB, enforced by `academy check`. It contains only:
  - One paragraph on what the repository is.
  - One pointer per role: for training, start with `/training-session`; for development, read `docs/development.md`.
  - About eight non-negotiable rules: never inflate scores or set them directly; record the evidence mode honestly; never read or quote `.sealed/` during an open attempt; no unsolicited solutions; cite only verified sources; save before ending; never switch model or effort level; never generate exercise content while building the academy.
  - The five most-used commands.
- **What stays out of `CLAUDE.md`:**
  - Session read order and procedures, which belong in the skills.
  - Rubric anchors and caps (`protocols/evaluation.md`).
  - Teaching rules (`protocols/teaching.md`) and source rules (`protocols/sources.md`).
  - Record schemas (`protocols/persistence.md`).
  - Development workflow and the model-selection note (`docs/development.md`).
- **No `@` imports in `CLAUDE.md`.** An import inlines the whole file into every session and defeats the budget. Files are named by path, and skills read them when needed.
- **Skills load protocols selectively.** Each `SKILL.md` names the protocol sections it needs, rather than reading all four documents.
- **Skill descriptions** are one sentence of at most 200 characters, because they are always in context.
- **Hook output:** `brief` stays at 15 lines or fewer and `tick` at one line, and neither reports anything that is not actionable.
- **No nested `CLAUDE.md`** elsewhere in the repository. Workspaces live outside it (D1).

*Why:* every always-loaded line costs tokens in every session under Claude Pro limits, and long instruction files dilute the rules that matter. *Alternative rejected:* a comprehensive `CLAUDE.md` with schemas and procedures. It is simple to write, but costly in every session and hard to keep consistent with the skills.

## Testing Strategy

- **Unit (pytest, Phase 1 onward):** date-dependent tests inject `--today` and `--now`. They cover parsing, every validation rule (one test each), timestamp stamping and immutability, the D7 score derivation tables (window order by `at`, capped passes that never displace other items, caps, qualifiers, the per-family retention cap and its lifting by post-cap evidence, staleness), D8 scheduling (gate family, replayed score, the outcome table, one change per day, early successes that change nothing, backlog cap), difficulty and time-limit selection, evidence integrity rules (attempt uniqueness, unseen only on first attempt, compromised dating, `verified_at` required, the agentic transcript caps), catalog retirement (retired IDs accepted in closed records and rejected in new evidence, `replaced_by` mapping in scoring, cycle and dead-end chains rejected), `exercise verify` per kind against synthetic good and broken fixtures (a wrong hidden test, a bug that does not reproduce), the coding-mock `difficulty` field, schema versions, the hook guard before setup, `next` ranking determinism, D11 gates (ready, not-ready and lapsed fixtures, derived status without a save), verdict precedence, rebuild idempotency, history immutability for completed and interrupted records against a temporary git repo, the save no-op (including view-only changes) and commit path, save refusals (wrong branch, unrelated staged paths), timer and `tick` math, the assisted-family qualifiers, and the `CLAUDE.md` budget check.
- **Fixtures:** `tests/fixtures/learners/<scenario>/` mini-repos with synthetic records.
- **Scenario acceptance (manual, in Claude Code):** `tests/scenarios/*.md` scripts with expected file effects. Examples: fresh start, then baseline interrupted mid-section, then a new session resumes at the right item. Also: a hint during a practice attempt produces guided evidence. After each scenario, `academy validate` passes and `git log` shows the expected commits.
- **Evaluation calibration (Phase 2):** `tests/calibration/` holds about 10 synthetic answer samples across kinds, with expected level ranges. A scenario re-grades them with the protocol to detect rubric drift. The learner can see these samples, so their problems must never be used for training: `academy.yaml` lists them under `calibration_exclusions`, `exercise-author` receives that list with every request, and `validate` rejects an exercise whose `source` or title matches an entry.
- **Single check command:** `academy check` runs pytest and `validate`.

## Implementation Phases

| Phase | Delivers | Depends on | Exit criterion |
|---|---|---|---|
| 1 Foundation | scaffold, setup, CLAUDE.md, protocols, catalog (12 tracks), academy CLI core (record/validate/rebuild/save/brief/scores/next-basic/timer/session/tick), hooks, `docs/development.md`, `save-progress`, `training-session`, `training-progress` | — | A conceptual session can be run, saved mid-way, resumed in a new Claude session, and its derived scores are correct |
| 2 Exercises + baseline | exercise format, `exercise-author`, `exercise-grader`, sealed flow, `test`/`unseal`, Postgres + `db`, `practice`, `debug-session`, `assess baseline`, calibration set, content batch 1 | 1 | **Training can begin (Day 1)** |
| 3 Retention + cadence | full SR + review queue, `weekly-maintenance` (training mode), `assess weekly/monthly` | 2 | The weekly cycle runs and regression is visible |
| 4 Interview formats | `mock-interview` (all six formats, workspaces, `interviewer.md`), `practice --ai-permitted` and `--pair`, `behavioral-interview` + story bank | 2 (parallel with 3) | Every format can be practiced |
| 5 Readiness + maintenance | `gates`, `assess final`, maintenance mode, lapse handling | 3, 4 | The gate blocks premature readiness, and the transition to maintenance works |
| 6 Content batches 2–3 | track outlines and resources for Days 31–90 tracks | 2 | Done just ahead of need |

Phase 3 should land by the end of training week 1, because the first weekly assessment is due then. Phase 4 should land by about week 3, so mock coding interviews can start early. The views are derived from records, so a late Phase 3 or 4 loses no data: spaced repetition and the review queue are computed retroactively once they exist.

The 90-day clock starts when the baseline completes (`start_date`), so building Phases 1–2 does not count against it. Phases 3–6 are built during training, so development sessions should stay small and separate from the 1–2 h daily training budget.

## Risks / Trade-offs

- [LLM grading inconsistency] → Rubric anchors, level caps enforced by code, multi-item derivation, and calibration samples.
- [Hidden-content leakage (the learner is also the builder; tool output is visible)] → Subagent authoring and grading, pre-approved `.sealed/` permissions so no approval dialog shows content, a gitignored and explorer-hidden `.sealed/`, name-only test output, the honor system for expandable subagent activity, and a `compromised` flag that downgrades novelty.
- [Review backlog during the learning ramp makes competencies stale] → The backlog cap (D8), a backlog warning in `brief`, and `stale (backlog)` markers in the gate report.
- [Malformed front matter written by Claude] → `validate` on every save and in the pre-commit hook. Saves fail closed with precise errors.
- [Overly conservative scores slow progress] → Baseline `estimate` steers toward verification rather than re-teaching, and `k(L)` and `W` are tunable.
- [Context and usage cost] → The D22 budget for always-loaded context, a compact `brief`, a one-line `tick`, generated views sized for reading, and skills that load only the protocol sections they need.
- [Pipenv startup latency on every prompt (`tick`), and `pipenv run` creating an empty environment before setup] → Hooks never use `pipenv run`. They go through `tools/hook.py`, which calls the environment's Python, resolved once at setup (D21).
- [Interviewer realism versus sealing] → Mock-only `interviewer.md` is readable by the main session. The solution and traps stay grader-only (D13).
- [Exercise authoring cost under Claude Pro limits] → One exercise at a time, and reusable sealed scaffolds for debugging projects.
- [Defective generated exercises produce false failures the learner can't see] → `exercise verify` before any exercise is presented, `verified_at` required for evidence, and a grader-adjudicated dispute path that supersedes the evidence and re-grades the saved submission (D13).
- [Agentic skills judged from self-report] → The agent session's exported transcript is required evidence, and ratings without it are capped (D16).
- [Catalog revisions invalidate immutable history] → Referenced competency IDs are retired with `replaced_by`, never deleted (D5).
- [Personal data in the behavioral story bank] → The README recommends keeping any remote private.
- [Windows shell differences] → Python-only tooling run through `pipenv run`, which behaves the same in both shells.
- [Docker unavailable] → The scheduler degrades gracefully, and no core function depends on it.
- [The CLI grows into an "app"] → Its command set is fixed by this design, and anything new needs a spec change. It is a package of small modules from the start, with an honest size estimate (D4).
- [Two-session agentic mode is clunky] → Accepted for realism. A subagent-as-agent fallback is allowed but is recorded as lower realism.

## Migration Plan

Greenfield, so there is nothing to migrate. Each phase lands as its own commits. Rollback is `git revert`, and learner records are never rewritten by tool changes. Every file with front matter carries `schema: 1` from Phase 1 (D3). A later schema change adds rules for a new version and keeps the old version's rules. Closed records are never rewritten. Only in-progress records, the profile, the checkpoint and exercise READMEs may be moved to the new version.

## Open Questions

These can be decided later without changing the specs or the task breakdown:
- The exact competency list per track. It is drafted in Phase 1, and the user reviews it before the baseline. Later revisions retire referenced IDs rather than deleting them (D5).
- Calibrating the D11 numbers (communication 4.0, algorithms 7/10, the verdict thresholds, the 21-day final window) after 4–6 weeks of evidence.
- Whether to add an offline link checker for `resources/` later.
