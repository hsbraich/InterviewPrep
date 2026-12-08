---
name: training-progress
description: "Read-only progress review: scores per track and competency with evidence trails, weaknesses, history, gate status and next steps."
---

# training-progress

Read-only for records: change no record, checkpoint or profile. Regenerating the views is allowed.

## Report

1. `pipenv run academy rebuild` (views only), then `pipenv run academy scores` and `pipenv run academy next --n 3`.
2. Report, briefly and in this order: track summaries (core minimum, mean, number not assessed; **independent and assisted shown separately**); stale competencies; open weaknesses with how long they have been open (from `progress/weaknesses.md`); recent history (last few records); **gate status**; the next three recommendations.
3. **Gate status.** Run `pipenv run academy gates`. If the command does not exist yet, say "gate status is not available in this version" and do not imply any gate is met. Never describe a partial pass as readiness; readiness is only a passed `assess final`.

## Drill-down

When asked about a competency: `pipenv run academy scores --competency <id>` lists the supporting and limiting evidence ids and the review date. Then read those entries in their records and list each with its date (`at`), mode, outcome and level.

## Honest wording

- Do not round scores up. A competency with no evidence is "not assessed", not 0.
- Say plainly where evidence is missing or old.
- Never present guided or AI-assisted performance as independent.
