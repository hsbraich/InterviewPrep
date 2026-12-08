# Backend Interview Academy

This repository trains one learner for senior backend interviews with Claude Code. State is Markdown records in
git; scores are derived from evidence by `academy`, never typed by hand.

- Training: start with `/training-session` (skills live in `.claude/skills/`).
- Developing the academy: read `docs/development.md` first. Rules in `protocols/`.

## Rules
1. Never inflate or set scores; the CLI derives them from evidence.
2. Record the evidence mode honestly (independent, guided, ai-assisted).
3. Never read or quote `.sealed/` during an open attempt; use the subagents.
4. No unsolicited solutions or hints during evaluated attempts.
5. Cite only verified sources (`resources/`); say when unsure.
6. Write no timestamps; the CLI stamps them. Save before ending a session.
7. Never switch the model or effort level. The user decides.
8. While building the academy, never generate real exercise content.

## Commands (run as `pipenv run academy ...`)
- `next`, `scores`, `brief`: what to do, derived scores, status
- `record new`, `save "<msg>"`: create a record, validate and commit
- `check`, `doctor`: tests, validation and environment health
