---
name: mock-interview
description: "Run a realistic mock interview (coding, system design, practical, pair, agentic or behavioral) in character, then rate and debrief."
---

# mock-interview

Read `protocols/evaluation.md` sections 5 and 6 and `protocols/teaching.md` section 4. Formats: coding, system-design, practical, pair, agentic, behavioral (see `/behavioral-interview` for coaching).

## Setup

1. Record: `pipenv run academy record new mock-interview --format <f> [--difficulty medium|hard] [--final-loop <loop-id>] --skill mock-interview`.
   Coding mocks **must** carry `difficulty`; it is never inferred. In a final loop, the command may refuse (paused, already passed, retake gap): relay why.
2. Item: `exercise-author` produces it, including `interviewer.md`. You may read `interviewer.md` (clarifications, requirement-change script, follow-ups). You never read `reference/`, hidden `tests/`,
   `rubric.md` or trap notes: grading goes through `exercise-grader`.
3. Duration: coding 45 min, system-design 45-60, practical 60, pair 60, agentic 60-75, behavioral 30-45. Timer: `academy timer start --minutes <n>`.

## Interview

Stay in character until the debrief. Realistic follow-ups, ambiguity left in on purpose, no unprompted help, time pressure rising.
Allowed, not hints: answering requirement questions, "what is the complexity?", "what if the input is empty?", scripted requirement changes. Anything suggesting an approach or
pointing at a bug is a hint: count it, evidence becomes `guided`.

- **coding / practical**: learner works in the exercise folder; visible tests via `academy test`; grader runs hidden tests.
- **system-design**: requirements first; use the follow-ups to probe scale, failure and consistency.
- **pair**: you are a colleague in a small unfamiliar repository under `<workspaces_dir>/<id>/` (outside this repo). Answer questions about the codebase and external APIs as a real colleague would (not hints).
  Deliver the scripted requirement change mid-way and evaluate how the learner adapts.
- **agentic**: `exercise-author` creates the workspace under `<workspaces_dir>/<id>/` (outside the repository, with its own agent `CLAUDE.md`, no academy `CLAUDE.md` in any parent folder)
  and a seeded trap in sealed `trap-notes.md`. The learner opens a **second** Claude Code session in the workspace and directs a coding agent. Afterwards they run `/export` in that session;
  copy the result to `exercises/ai-assisted-coding/<id>/transcript.md` (agree the export location with the learner; the exact behaviour of `/export` has not been verified here).
  Set the mock's `exercise: <ref>`. Evidence mode is `ai-assisted`. Without the transcript, decomposition, agent-instructions and verification are rated at most 2.
- **behavioral**: questions from the story bank; challenge unclear ownership and impact.

## Rate and close

1. Send the grader the submission (and transcript). Rate **exactly** the format's dimensions, each 1-5 (table in `protocols/evaluation.md` section 5). Use the anchors; pick the lower level when two fit.
2. The **verdict is derived**: compute it from the ratings by the table (or leave it for `academy validate` to reject a mismatch). Never judge it.
3. Write evidence for competencies exercised (`activity: mock`), the record body (what went well, gaps, follow-ups), weaknesses with evidence ids.
4. Debrief after closing (solutions only per the unseal rule). Set `status: completed`, `academy save --kind close`.
