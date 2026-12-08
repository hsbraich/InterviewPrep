# Spec Delta

## Purpose

Generates, runs, and evaluates exercises locally: coding, SQL, conceptual, design, and hidden-bug debugging. Solutions and hidden tests stay out of the learner's view until the attempt ends.

## ADDED Requirements

### Requirement: Exercises generated just in time
`practice` and `debug-session` SHALL obtain each exercise when it is needed, targeted at a competency, difficulty, kind, and novelty. They SHALL NOT reuse exercises the learner has already seen when unseen work is required. Each exercise's ID and creation time SHALL come from the helper CLI.

#### Scenario: Targeted exercise
- **WHEN** practice is requested for a competency at medium difficulty
- **THEN** one new exercise for that competency and difficulty exists in the exercises folder with a prompt, starter files, and visible tests where applicable

#### Scenario: External problem allowed for algorithms
- **WHEN** an algorithms exercise references an external problem
- **THEN** the exercise records its URL, it counts as unseen only if the learner declares they have not seen it, and evaluation still runs sealed edge-case tests on the learner's code

### Requirement: Exercises are verified before use
Before an exercise is presented, the helper CLI SHALL check it against its own sealed material, using the checks for its kind: the reference passes every test, and the starter behaves as the exercise states (it fails, shows its symptom, or misses its benchmark). Verification output SHALL show only which checks passed. A verified exercise SHALL carry a CLI-written verification time, and evidence SHALL NOT name an exercise that lacks one.

#### Scenario: Broken hidden test caught before use
- **WHEN** an authored exercise's reference solution fails one of its hidden tests
- **THEN** verification fails, the exercise is not presented, and the author fixes it or reports failure

#### Scenario: Non-reproducing bug caught
- **WHEN** a debugging project does not show its stated symptom
- **THEN** verification fails and the exercise is not presented

#### Scenario: Evidence on an unverified exercise rejected
- **WHEN** a record holds evidence on an exercise without a verification time
- **THEN** validation fails and names the exercise and the evidence ID

### Requirement: Graded results can be disputed
The learner SHALL be able to dispute a hidden test or rubric point. The grading step SHALL judge it against the exercise's stated requirements and the reference, and return only whether it is valid or defective, with a non-revealing reason. A defective result SHALL be superseded by a correction, and the saved submission graded again, as the same attempt with its original novelty, once the material is fixed and re-verified.

#### Scenario: Defective hidden test
- **GIVEN** a failed attempt whose only failing hidden test contradicts the exercise's stated requirements
- **WHEN** the learner disputes that test
- **THEN** the failing evidence is superseded, its retry and unseal lock disappear, and the re-graded submission is recorded as the same attempt

#### Scenario: Defect cannot be fixed
- **WHEN** a defective exercise's sealed material cannot be fixed and re-verified
- **THEN** the exercise is listed as abandoned, and its competency is rescheduled

#### Scenario: Valid test upheld
- **WHEN** a disputed test is judged valid
- **THEN** the evidence is unchanged, and no sealed content is shown

### Requirement: Hidden material stays sealed
Reference solutions, hidden tests, rubrics, injected-bug notes and trap notes SHALL be stored outside version control and hidden from the editor. They SHALL NOT be displayed or quoted before unsealing is allowed. The authoring step SHALL return only a non-revealing description. The main conversation SHALL NOT read this grader-only material while an attempt is open. Evaluation and hints SHALL go through a separate grading step that returns only non-revealing results.

#### Scenario: Debugging bug not revealed
- **WHEN** a debugging exercise is created and presented
- **THEN** the learner sees only the codebase and the symptom, and no visible output names the bug or its location

#### Scenario: Grading without exposure
- **WHEN** an open attempt is evaluated, or a hint is requested
- **THEN** the grading step reads the sealed material and returns an outcome, level, ratings and non-revealing gaps, or exactly the requested hint rung, and no sealed file content appears in the main conversation

#### Scenario: Sealed material missing
- **WHEN** an exercise's sealed folder is absent
- **THEN** the exercise is reported unusable as a warning that does not fail validation, and on the state branch any open attempt on it is closed without evidence, the exercise is listed as abandoned, and its competency is rescheduled

#### Scenario: Unseal after a pass
- **WHEN** a passing attempt is closed
- **THEN** the reference material can be copied into the exercise's review folder for debrief

#### Scenario: Failed attempt stays sealed until the retry
- **GIVEN** a failed attempt with a retry scheduled
- **WHEN** unsealing is requested before the retry closes
- **THEN** it is refused, the debrief uses only non-revealing gaps, and an explicit forfeit unseals it and cancels the retry while keeping the variant scheduled

#### Scenario: Compromised exercise
- **WHEN** the learner reports having seen hidden material
- **THEN** the helper CLI marks the exercise compromised with the current time, and evidence on it dated after that time must be a repeat

### Requirement: Interviewer notes are readable during mocks
A mock item's interviewer notes (intended clarifications, scripted requirement changes and planned follow-ups, never the solution, hidden tests or traps) SHALL be kept apart from grader-only material, and the main conversation MAY read them during the mock.

#### Scenario: Interviewer notes during a mock
- **WHEN** a mock is running
- **THEN** the interviewer may read the item's interviewer notes, and the reference solution, hidden tests and trap notes are read only by the grading step

### Requirement: Sealed workflow runs without prompts on the session's model
Writing, reading and testing sealed material SHALL never require an interactive approval, because an approval dialog would display the content. The authoring and grading steps SHALL run on the session's current model, never on one they select themselves.

#### Scenario: No approval dialog exposes content
- **WHEN** an exercise is authored, or an attempt is graded
- **THEN** no permission prompt is shown for any file under the sealed folder

#### Scenario: No model switch
- **WHEN** the authoring or grading step runs during a session on a given model
- **THEN** it runs on that same model

### Requirement: Local test execution
Coding and SQL exercises SHALL run locally. Hidden-test runs SHALL report only pass/fail counts and failing test names, without test source or expected values. Exercises SHALL use only the standard library and the fixed exercise package set in the locked environment, and each exercise SHALL declare the packages it requires. Exercise tests SHALL NOT run as part of the repository's own test suite.

#### Scenario: Hidden tests run
- **WHEN** hidden tests are run on a submission
- **THEN** the output lists passed and failed counts and failing test names only

#### Scenario: Package outside the set rejected
- **WHEN** an exercise declares a package that is not in the exercise package set
- **THEN** validation fails and names the exercise and the package

#### Scenario: Starter tests excluded from the health check
- **WHEN** the check command runs while an exercise's visible tests are failing
- **THEN** those tests are not collected, and the check result is unaffected

### Requirement: Timed attempts
Exercises with a time limit SHALL track wall-clock time that persists across saves. While a timer runs, the remaining time SHALL be supplied to Claude with every learner message. Work submitted after expiry SHALL be recorded as untimed.

#### Scenario: Time expires
- **WHEN** a 35-minute limit elapses before submission
- **THEN** Claude announces expiry, and evidence from that attempt has `timed: false`

#### Scenario: Time awareness
- **WHEN** the learner sends a message during a timed attempt
- **THEN** Claude's context includes the remaining time for that attempt

### Requirement: Debugging exercises are realistic
Debugging exercises SHALL be small, multi-file projects with a symptom (failing test, bug report, or stack trace). Evaluation SHALL cover the investigation process, the root-cause explanation, the fix, and the regression tests, not only the fix.

#### Scenario: Correct fix without root cause
- **WHEN** the learner fixes the symptom but cannot explain the root cause
- **THEN** the outcome is at most partial

### Requirement: Practical-engineering exercise kinds
Besides debugging, the system SHALL support code-review, refactoring, performance-investigation and incident-investigation exercises, each with its own rubric anchors. Code review SHALL be graded on issues found, severity judgment and false positives. Refactoring SHALL keep the existing tests passing. Performance work SHALL meet a sealed benchmark. Incident work SHALL produce a root cause, mitigation and follow-ups.

#### Scenario: Code-review exercise
- **WHEN** a code-review exercise is presented
- **THEN** the learner sees a diff with planted issues, and the grading step reports how many planted issues were found and how many false positives were raised, without naming the missed issues

#### Scenario: Refactoring breaks behavior
- **WHEN** a refactoring submission makes an existing test fail
- **THEN** the outcome is at most partial

### Requirement: AI-permitted and pair practice outside mocks
`practice` SHALL offer an AI-permitted mode and a pair mode that use a workspace outside the academy repository. AI-permitted practice SHALL be a short task with one seeded trap, done through a separate coding-agent session, and SHALL produce ai-assisted evidence. Pair practice SHALL use a small unfamiliar repository, a collaborator persona and one requirement change, and SHALL produce independent evidence. Neither SHALL produce a verdict.

#### Scenario: AI-permitted practice
- **WHEN** the learner runs AI-permitted practice on an AI-assisted coding competency
- **THEN** a workspace outside the repository is created, the evidence is ai-assisted, and only the assisted score can change

#### Scenario: Agent transcript required
- **WHEN** AI-permitted practice is evaluated without the agent session's exported transcript in the exercise folder
- **THEN** its evidence is at most level 1, because decomposition, instructions and verification would rest on self-report

### Requirement: PostgreSQL exercises
SQL and database exercises SHALL run against a local PostgreSQL instance, each in its own schema built from the exercise's setup script. They SHALL be resettable to a clean state.

#### Scenario: Reset between attempts
- **WHEN** a database exercise is reset
- **THEN** its schema and data return to the exercise's initial state, and other exercises' schemas are unaffected
