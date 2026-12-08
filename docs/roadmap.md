# Roadmap

How the academy gets built, when you can start studying, and what happens after. The detailed plan is in `openspec/changes/bootstrap-interview-academy/` (`design.md` for the why, `tasks.md` for the steps).

## The short version

1. **Build Phases 1–2 in one push.** That gives you state tracking, saving, exercises and the baseline assessment.
2. **Start training.** Take the baseline, then do daily sessions.
3. **Build Phases 3–6 alongside training**, in short sessions kept separate from your study time.
4. **Pass the final assessment** to be declared ready, then switch to maintenance.

The 90-day clock starts when you complete the baseline, so build time doesn't count against it.

## Phases

| Phase | Delivers | Tasks | Needs | You can then |
|---|---|---|---|---|
| 1. Foundation | Repo scaffold, setup command, `academy` CLI (records, validation, scoring, save, timer), protocols, competency catalog, `CLAUDE.md`, hooks, the `save-progress`, `training-session` and `training-progress` skills | groups 1–6 | none | Run a conceptual session, save it, resume it in a new Claude session |
| 2. Exercises and baseline | Exercise format, `exercise-author` and `exercise-grader` subagents, sealed solutions, `test`, `unseal`, `exercise verify`, PostgreSQL, `practice`, `debug-session`, `assess baseline`, calibration set, content for Python, algorithms, databases and backend | groups 7–11 | 1 | **Start training (Day 1)** |
| 3. Retention and cadence | Full spaced repetition, review queue, `weekly-maintenance` (training mode), weekly and monthly assessments | group 12 | 2 | Run the weekly cycle and see regressions |
| 4. Interview formats | `mock-interview` (coding, system design, practical, pair, agentic, behavioral), AI-permitted and pair practice, `behavioral-interview` | group 13 | 2 (parallel with 3) | Practice every interview format |
| 5. Readiness and maintenance | Readiness gates, `assess final`, maintenance mode, lapse detection | group 14 | 3 and 4 | Be declared ready, then maintain |
| 6. Remaining content | Outlines and verified sources for the other eight tracks | group 15 | 2 | Study those tracks, written just before you need them |

## Timeline

Dates are targets, not deadlines. The plan adapts to what the baseline and your evidence show.

| When | What |
|---|---|
| Before Day 1 | Build Phases 1–2. Review the competency catalog when task 4.4 asks you to. |
| Day 1 | Baseline assessment, about 3 hours, with breaks. Split it with `/save-progress` if needed. |
| Week 1 | Daily sessions. Phase 3 lands by the end of the week, because the first weekly assessment is due then. |
| About week 3 | Phase 4 lands, so mock coding interviews can start. |
| Days 1–30 | Python, algorithms, SQL fundamentals, HTTP and API fundamentals. |
| Days 31–60 | Advanced algorithms, PostgreSQL, backend, concurrency, distributed systems, debugging. Content batch 2 lands before this. |
| Days 61–90 | System design, fintech, practical interviews, pair programming, agentic coding, behavioral, mocks. Content batch 3 lands before this. |
| When the gates are met | Phase 5 must be done. Take `assess final`. |
| After readiness | Maintenance mode, 2–3 hours a week. |

Roadmap phases open by evidence, not by date. If you are behind, the program extends past 90 days. It never skips a weakness to keep the calendar.

## Building a phase

Work through `tasks.md` one group at a time.

1. Work in a separate git worktree on a feature branch, for example `../InterviewPrep-dev`. Run `python tools/setup.py` there once.
2. Run `/openspec-apply-change`, one task group at a time. Commit after each group.
3. Run `pipenv run academy check` before merging.
4. Merge into `main` between study sessions, never during one.
5. Never generate real exercise content while building. Tests use synthetic fixtures.

Keep build sessions short and separate from your daily 1–2 hours of study.

## Studying

A normal day:

1. Open Claude Code in the repo. The session-start hook shows your checkpoint and top recommendation.
2. Run `/training-session`. It resumes unfinished work, or picks objectives from the ranked recommendations.
3. Study, practice and get evaluated. Hints are allowed, but any hint makes the attempt count as guided.
4. Close the session. It saves and commits locally. Nothing is pushed.

Other skills, as you need them:

| Skill | Use it to |
|---|---|
| `/practice <competency>` | Do one targeted exercise |
| `/debug-session` | Debug, review, optimize or investigate hidden-bug projects |
| `/assess weekly\|monthly` | Check recent or cumulative progress |
| `/weekly-maintenance` | Review older material |
| `/mock-interview <format>` | Run a timed mock interview |
| `/behavioral-interview` | Build and rehearse STAR stories |
| `/training-progress` | See scores, weaknesses and gate status |
| `/save-progress` | Save at any moment before stopping |

## Scores and readiness

- Scores come from evidence, by fixed rules. Neither you nor Claude sets them.
- Independent and AI-assisted performance are scored separately.
- Reading a lesson never raises a score above level 1.
- Readiness is declared only by a passed `assess final`: every core competency at threshold across the tracks, plus a final loop of mock interviews within 21 days.
- After that, maintenance mode watches for regression. If a competency drops, the status becomes lapsed and that track returns to training.

## Decision points

Moments where your input is needed:

- **Task 4.4:** review the competency list per track before the baseline.
- **Task 8.1:** a dry run shows what the Claude Code UI exposes of subagent activity. This decides the honor-system rule for sealed material.
- **Task 13.3:** confirm what `/export` produces, for agentic evidence.
- **After 4–6 weeks of evidence:** recalibrate the readiness numbers (communication 4.0, algorithms 7 of 10, verdict thresholds, the 21-day window) as a separate change.

## Models

Sonnet is the default for implementation, since the architecture is settled. Consider Opus when a task exposes a design flaw or an unclear requirement. You choose the model. Claude only suggests a switch and never makes one.
