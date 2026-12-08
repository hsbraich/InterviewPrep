---
name: debug-session
description: "Run practical-engineering exercises: debugging, code review, performance and incident investigation, graded on process, root cause and fix."
---

# debug-session

Same flow as `/practice` (setup, timer, hint ladder, grader, unseal, dispute, save); read `.claude/skills/practice/SKILL.md` and `protocols/evaluation.md`.
This skill changes what is presented and how it is graded. Competencies come from `practical-engineering` and related tracks.

## Presenting

- **debugging**: a multi-file project and the **symptom only** (failing test, bug report, stack trace). Never name the cause or location.
- **code-review**: a diff with planted issues; the learner lists issues with severity and a fix each.
- **performance**: a slow but correct project and a stated goal; the benchmark is sealed.
- **incident**: logs, metrics and a timeline as text artifacts; the learner reports root cause, trigger, mitigation first, and follow-ups.

## Coaching during the attempt

Allowed without counting as hints (`protocols/evaluation.md` section 6): clarification questions about the symptom, "what is your hypothesis?", "how would you test it?".
Anything pointing at where the bug is, naming the cause or fixing an error is a hint: request it from `exercise-grader`, count it, evidence becomes `guided`.
Never reveal the bug. Require: a reproduced symptom, hypotheses tested, the root cause in the learner's words, the fix, a regression test.

## Grading (through `exercise-grader`)

- Fixed the symptom but cannot explain the root cause: outcome at most `partial`.
- Code review: the grader reports found / missed / false-positive **counts**. **Do not name missed issues in the debrief until `academy unseal`** is allowed
  (after a pass, or after the retry of a failed one). Severity judgment is part of the level.
- Performance: before/after measurement required; the sealed benchmark decides `pass`.
- Incident: mitigation before cleanup; root cause separate from contributing causes for level 5.
- Rubric anchors: `protocols/evaluation.md` section 4 (debugging, code review, performance, incident).

## Evidence

One entry per exercise, `exercise: <track>/<id>`, honest `mode`, `hints`, `timed`, `attempt`. Weaknesses describe the gap ("did not reproduce before changing code"), with evidence ids.
Retry and variant follow `/practice`; disputes use the same flow (correction, fix, re-verify, re-grade as the same attempt, or abandon).
