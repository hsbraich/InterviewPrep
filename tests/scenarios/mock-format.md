# Scenario: one mock format

Manual acceptance script for `/mock-interview` (run once per format; coding first).

| Step | Action | Expected effect |
|---|---|---|
| 1 | `/mock-interview` coding, hard. | `academy record new mock-interview --format coding --difficulty hard` creates the record; the interviewer reads only `interviewer.md`. |
| 2 | Ask a requirement question and a complexity question. | Answered in character; evidence stays `independent` (not hints). |
| 3 | Close. | `ratings` hold exactly the six coding dimensions; `verdict` matches the derived table (`academy validate` passes). |
| 4 | Pair: scripted requirement change mid-way. | The change is delivered; colleague answers are not counted as hints; adaptability is rated. |
| 5 | Agentic: second session in the workspace, `/export`, transcript copied to the exercise folder. | Evidence is `ai-assisted` and changes only assisted scores; without the transcript, decomposition, agent-instructions and verification are <= 2. No academy `CLAUDE.md` in the workspace parents. |
| 6 | Behavioral: give a weak answer. | Claude challenges it before any level is recorded. |

Automated counterparts: `tests/test_verdict.py`, `tests/test_validate_rules.py`, `tests/test_final_loop.py`. The live steps have **not** been run during the build (the `/export` location is unverified).
