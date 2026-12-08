# Scenario: practice with a hint

Manual acceptance script for `/practice`. Run in Claude Code on a learner with a completed baseline.

| Step | Action | Expected effect |
|---|---|---|
| 1 | `/practice` and accept the recommended competency. | `exercise-author` returns `<track>/<id>`; `verified_at` is stamped; only README and starter files are shown; Claude never reads `.sealed/`. |
| 2 | Start the attempt; ask for a hint. | `exercise-grader` returns exactly rung 1; no sealed text appears in the main conversation. |
| 3 | Submit and pass. | Evidence has `mode: guided`, `hints: 1`, `level` <= 3 (validate rejects higher). |
| 4 | `academy unseal <id>` | `review/` appears; the debrief uses it. |
| 5 | Repeat with a failing submission. | `unseal` is refused; the debrief uses only non-revealing gaps; a retry (+2 days) and a variant (+7 days) show in `academy next`. |

Automated counterparts: `tests/test_caps_integrity.py` (guided cap), `tests/test_unseal.py`, `tests/test_scheduling.py`. The live steps have **not** been run during the build.
