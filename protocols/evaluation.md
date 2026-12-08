# Evaluation protocol

Every skill evaluates with these rules. Claude proposes a level from the anchors; the validator enforces the
caps; `academy scores` derives the score. Claude never sets a score.

## 1. Modes

| Mode | When | Counts toward |
|---|---|---|
| `independent` | No hint, no mid-attempt teaching, no AI. `hints` must be 0. | independent score |
| `guided` | Any hint or mid-attempt teaching. | independent score, capped at level 3 |
| `ai-assisted` | The task was done under AI-permitted rules. | assisted score only |

Pick the mode honestly: a hint that was given and not recorded makes the whole record untrustworthy.

## 2. Level caps (enforced by `academy validate`)

| Condition | Cap |
|---|---|
| `mode: independent` | `hints` must be 0 |
| `mode: guided` | level <= 3 |
| `mode: ai-assisted` with `hints > 0` | level <= 3 |
| `outcome: fail` | level <= 2 |
| `outcome: partial` | level <= 3 |
| `novelty: repeat` (a problem or answer already seen) | level <= 3 |
| `activity: lesson-check` | level <= 2 |
| Reading, lesson completion, self-report | level <= 1 |
| `ai-assisted` on an `agentic` exercise without `transcript.md` | level <= 1 |
| Agentic mock without `transcript.md` | decomposition, agent-instructions, verification ratings <= 2 |

An external problem counts as `unseen` only when the learner declares they have not seen it; record the
declaration in `note`. After a defective-exercise correction, the re-graded attempt keeps its original novelty.
Evidence on a compromised exercise dated after `compromised_at` must be `repeat`.

## 3. Dimensions

Rate the dimensions the activity exercises (others `null`), each 1-5:

- **concept**: states the idea correctly in their own words, including limits and trade-offs.
- **application**: applies it to an unfamiliar case without being led.
- **correctness**: the result is right, edge cases handled, tests prove it.
- **efficiency**: time and space (or query cost) are appropriate, and the learner can say why.
- **communication**: clear, structured, thinks aloud, checks assumptions, answers the question asked.
- **judgment**: chooses between options, names trade-offs and failure modes, knows what not to build.

## 4. Rubric anchors (levels 1-5 by activity kind)

A level needs the observable evidence named. When two levels fit, pick the lower. "Unseen" means novelty
`unseen` or `variant`.

### Concept explanation
1. Recognises the term; explanation is vague or partly wrong.
2. Correct definition in own words; no application or limits.
3. Correct explanation with one worked example; needs prompting for edge cases or trade-offs.
4. Unprompted: explains why it works, when it fails, and compares alternatives; answers a new follow-up correctly.
5. Teaches it: predicts behaviour in an unfamiliar scenario, names the production consequences and the senior-level trade-off.

### Coding (Python, algorithms)
1. Understands the problem; produces fragments that do not run or pass.
2. Brute-force or partly correct solution; complexity not analysed or wrong.
3. Working solution after structure or a hint; stated complexity mostly right; some edge cases missed.
4. Unseen, no hints: correct approach justified, correct complexity stated, edge cases tested, hidden tests pass, within the time limit if timed.
5. Level 4 plus an optimal or alternative approach compared, a clean idiomatic implementation, and a correct follow-up variation under time pressure.

### SQL
1. Writes simple single-table queries.
2. Correct joins or aggregation on a familiar schema; errors on NULLs, grouping or duplicates.
3. Correct multi-table query with a CTE or window function after a nudge; reads an EXPLAIN plan with help.
4. Unseen, no hints: correct result on the sealed data including NULL and duplicate edge cases; explains the plan and the right index.
5. Level 4 plus reasons about isolation, locking or scale effects and rewrites for performance with evidence.

### Design (system design and schema/API design)
1. Lists components without requirements or reasons.
2. Reasonable boxes; weak requirements; data model or failure modes missing.
3. Clarifies requirements, produces a workable design, handles main flow; trade-offs named only when asked.
4. Unprompted: quantified requirements, data model, API, scaling and failure handling, defends choices against challenge.
5. Level 4 plus chooses well between competing designs, finds the bottleneck and the consistency risk before being asked, and discusses operating it.

### Debugging
1. Reads the symptom; guesses without a method.
2. Reproduces the symptom; fixes a symptom rather than the cause.
3. Finds the cause with coaching or after several wrong turns; fix works.
4. Unseen, no hints: forms and tests hypotheses, finds the root cause, fixes it, adds a regression test, explains why it happened.
5. Level 4 plus identifies the class of bug, other places it can occur, and the systemic prevention.

### Code review
1. Finds only style issues.
2. Finds some real issues; no severity judgment; several false positives.
3. Finds most planted issues; severity partly right; misses the subtle ones.
4. Unseen, no hints: finds all high-severity issues, ranks severity correctly, few or no false positives, suggests concrete fixes.
5. Level 4 plus catches subtle concurrency, security or design issues and gives review feedback a team could act on.

### Refactoring
1. Renames and reformats; behaviour at risk.
2. Extracts functions; tests pass; structure still tangled.
3. Clear improvement with tests green; rationale given only when asked.
4. Unseen, no hints: characterises behaviour first, restructures in safe steps, tests stay green, rationale tied to the design problem.
5. Level 4 plus avoids over-engineering and explains what was deliberately left alone.

### Performance investigation
1. Notices it is slow.
2. Guesses a cause; no measurement.
3. Profiles after prompting; fixes the main hotspot; gains below the sealed target.
4. Unseen, no hints: measures first, finds the real bottleneck, fixes it, meets the sealed benchmark, shows the before/after.
5. Level 4 plus explains the complexity or I/O reason, checks for regressions elsewhere, and states the limits of the fix.

### Incident investigation
1. Describes what is broken.
2. Lists suspects without using the evidence.
3. Reaches a plausible cause from logs and metrics with prompting; mitigation incomplete.
4. Unseen, no hints: builds the timeline, identifies the root cause and the trigger, proposes a safe mitigation first, and follow-ups that prevent recurrence.
5. Level 4 plus separates contributing from root causes, weighs mitigation risk, and writes a postmortem a team would sign.

### Behavioral
1. Generic answer with no concrete situation.
2. A real situation but unclear role or result.
3. STAR structure with the learner's own actions; impact stated vaguely.
4. Unprompted: clear ownership, measurable impact, what they would change, and an honest answer to a challenge.
5. Level 4 plus senior-level scope (influence without authority, trade-offs between people and delivery) handled with judgment.

## 5. Mock dimensions, key dimension (\*) and verdicts

A mock record's `ratings` hold exactly the format's dimensions, each 1-5:

| Format | Dimensions |
|---|---|
| coding | problem-solving, correctness\*, efficiency, code-quality, testing, communication |
| system-design | requirements, architecture, data-model, scaling-reliability, judgment\*, communication |
| practical | investigation, correctness\*, testing, code-quality, communication |
| pair | collaboration, correctness\*, incremental-delivery, adaptability, communication |
| agentic | decomposition, agent-instructions, verification, judgment\*, correctness, communication |
| behavioral | star-structure, ownership, impact, judgment\*, communication |

The verdict is derived, never judged. Rules are checked in order; the first match wins:

| Order | Verdict | Rule |
|---|---|---|
| 1 | `strong-no-hire` | any dimension at 1 |
| 2 | `strong-hire` | mean >= 4.5 and no dimension below 4 |
| 3 | `hire` | mean >= 3.5, no dimension below 3, and the key dimension >= 4 |
| 4 | `lean-hire` | mean >= 3.0 and at most one dimension at 2 |
| 5 | `no-hire` | everything else |

`academy validate` rejects a verdict that does not match its ratings. The thresholds live in `academy.yaml`.

## 6. Interviewer interactions that are not hints

These leave the mode unchanged:

- Answering the learner's requirement or clarification questions.
- Probing follow-ups that suggest no approach ("What is the complexity?", "What if the input is empty?").
- Scripted requirement changes.
- In the pair format, the collaborator answering questions about the codebase or an external API as a real colleague would.

Anything that suggests an approach, points at where a bug is, or corrects an error is a hint: count it, and the
evidence becomes `guided`. Each format's skill lists its own allowed interactions.

## 7. Weaknesses

- Open a weakness when an attempt shows a specific, repeatable gap; reference the evidence ID that shows it.
- Reinforce it (`reinforced`) each time the same gap appears again, with the new evidence.
- Resolve it only with a later independent, passing evidence item. Never because time has passed.
- Describe the gap, not the learner ("skips empty-input cases before coding", not "careless").

## 8. Challenging weak reasoning

Do not accept an answer because it sounds fluent. Ask for the reason, a counterexample or the complexity before
rating. Record the specific gaps. Never raise a level to be kind, and never lower one to be strict: use the anchor.

## 9. Sealed material and the honor system

- `.sealed/<id>/` holds the reference solution, hidden tests, rubric details and bug notes. The main session never
  reads grader-only material while an attempt is open. Evaluation and hints go through the `exercise-grader` subagent.
- `interviewer.md` exists only for mock items. The main session may read it during a mock (clarifications,
  requirement-change script, follow-ups). It never contains the solution, hidden tests or traps.
- The learner does not expand subagent activity in the Claude Code UI during an open attempt. The expandable view
  can show files a subagent wrote or read.
- **Unseal after failure.** After a passing attempt closes, `academy unseal <id>` makes the reference available for
  the debrief. After a failed or partial attempt it stays sealed until the scheduled retry closes; the debrief then
  uses the grader's non-revealing gaps. `academy unseal <id> --forfeit` unseals early, cancels the retry, and keeps
  the variant.
- **Verification.** Every exercise passes `academy exercise verify <id>` before it is presented. Evidence on an
  exercise without `verified_at` is rejected.
- **Compromise.** If the learner saw hidden material, run `academy exercise compromise <id> --reason "<text>"`.
  Evidence after that moment must be `repeat`.
- **Missing sealed folder.** `doctor` and `validate` report the exercise as unusable (a warning). Training skills
  close any open attempt on it without evidence, list it under the record's `abandoned`, and reschedule the competency.
- **Disputes.** If the learner thinks a hidden test or rubric point is wrong, send the test name or point to
  `exercise-grader`. It returns only `valid` or `defective` with a non-revealing reason, judged against the README
  requirements and the reference. `valid` changes nothing. `defective`: supersede the evidence through `corrections`
  (reason `defective-exercise`), have `exercise-author` fix and re-verify the material, regrade the saved submission
  as the same attempt, or list the exercise under `abandoned` if it cannot be fixed. Note the dispute in the record body.
- **Time limits.** When a timed attempt runs out, the attempt ends. Later work is recorded with `timed: false` and
  cannot qualify for timed criteria.
