# Backend Interview Academy

An adaptive, evidence-based interview academy that runs inside [Claude Code](https://claude.com/claude-code).
It takes one learner to senior backend interview readiness and keeps them there. State lives in Markdown records
in this git repository; scores are derived from evidence by a small local tool, never typed by hand.

## Prerequisites

- Python 3.12 and [Pipenv](https://pipenv.pypa.io/) (`python -m pip install --user pipenv`)
- Git
- Claude Code
- Optional: Docker Desktop, only for PostgreSQL exercises

## Quick start

```bash
git clone <this repository>
cd InterviewPrep
python tools/setup.py          # Pipenv environment, git hook, profile, health check
```

Open Claude Code in the folder and run `/training-session`. On a new clone the first thing it will ask for is the
baseline assessment (`/assess baseline`). Everything else happens through slash commands. The `academy` helper runs
as `pipenv run academy <command>` from any folder in the repo (Git Bash or PowerShell); `pipenv run academy check`
runs the tests and validates your state.

**Privacy:** the story bank under `knowledge/behavioral/` holds personal information. If you add a git remote,
keep it private. The tool itself never pushes.

## How it works

- **Day 1 is the baseline.** `/assess baseline` takes about three hours with breaks. You can stop part-way with
  `/save-progress` and resume later. It gives a first competency matrix, weaknesses and priorities. It is
  diagnostic, not pass/fail, and it starts the 90-day clock.
- **The daily loop.** `/training-session` (1-2 hours): it restores your checkpoint, picks objectives from the
  ranked recommendations (`academy next`), teaches in small chunks, evaluates what you do, and ends with a save.
- **Scores come from evidence.** Each evaluated attempt becomes an evidence entry (independent, guided or
  AI-assisted). Rules turn evidence into scores, and scores fall when recent evidence stops supporting them.
- **Skills** (the phase that adds each is in [docs/roadmap.md](docs/roadmap.md)):

| Skill | Use it to | Phase |
|---|---|---|
| `/training-session` | Run the daily session | 1 |
| `/save-progress` | Checkpoint at any moment | 1 |
| `/training-progress` | See scores, weaknesses, gates and next steps | 1 |
| `/practice` | One targeted exercise at a time (also AI-permitted and pair practice) | 2 (extras in 4) |
| `/debug-session` | Debugging, code review, performance and incident exercises | 2 |
| `/assess` | `baseline` (2), `weekly` and `monthly` (3), `final` (5) | 2-5 |
| `/weekly-maintenance` | Mixed review of older material; later the 2-3 h/week maintenance plan | 3 (maintenance in 5) |
| `/mock-interview` | Coding, system design, practical, pair, agentic and behavioral mocks | 4 |
| `/behavioral-interview` | STAR stories and leadership scenarios | 4 |

- **Readiness is never self-declared.** It means a passed final assessment: repeated independent evidence across
  every track, then a loop of timed mock interviews. Until then the academy reports exactly what is missing. After a
  pass it moves to maintenance mode (2-3 hours a week) and flags any competency that slips.
- `pipenv run academy gates` prints the readiness report (per track and criterion, with evidence);
  `academy final status|start|close` drives the final mock loop. `academy brief` and `academy next` show a lapse
  the day it happens, with no save needed.
- Hidden solutions and tests are written by a subagent into a gitignored `.sealed/` folder. Please don't open it
  while an attempt is open.

## More

- [docs/roadmap.md](docs/roadmap.md): the build phases, the timeline and how to study
- [docs/development.md](docs/development.md): building and extending the academy, merging back to `main`
- `openspec/changes/bootstrap-interview-academy/`: the design and task list
