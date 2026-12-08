# Scenario: grader calibration

Manual acceptance script for the rubric anchors. Samples are synthetic and live in `tests/calibration/` (`expected_level` is the allowed range).
Their `problem_key` values are listed in `calibration_exclusions` so no training exercise reuses them.

| Step | Action | Expected effect |
|---|---|---|
| 1 | In a scratch session, give `exercise-grader` (or the grading prompt) each sample's `problem` and `## Learner answer`, with its `mode`, and ask for a level using `protocols/evaluation.md` section 4. | Each proposed level lies inside the sample's `expected_level` range. |
| 2 | Record any miss. | Fix the ambiguous anchor in `protocols/evaluation.md` (not the sample) and rerun. |
| 3 | `pipenv run pytest tests/test_calibration.py`. | Samples parse, cover levels 1-4 across kinds, and every `problem_key` is an exclusion. |
| 4 | Create a fixture exercise whose `source` or title equals a `problem_key`; `pipenv run academy validate`. | Validation fails with "matches calibration exclusion". |

Step 1 needs a live model; it has **not** been run during the build.
