# Spec Delta

## Purpose

Prevents premature declarations of interview readiness. Readiness requires repeated, recent, independent evidence across every track and a passed final mock loop, and the system detects when readiness lapses.

## ADDED Requirements

### Requirement: Configurable tiered thresholds
Readiness thresholds SHALL be configurable, with these defaults. Tier A tracks need every core competency at independent score 4 or above and not stale. Tier B tracks need every core competency at 3 or above, and AI-assisted coding uses its assisted score.

#### Scenario: Tier A competency below threshold
- **WHEN** a core databases competency has independent score 3
- **THEN** the databases gate fails and names that competency

#### Scenario: Stale during a review backlog
- **WHEN** a core competency went stale while the review backlog was active
- **THEN** the gate counts it as unmet and the report marks it as stale because of the backlog

### Requirement: Repeated, recent independent evidence
Each track gate SHALL require at least three qualifying items at threshold, spanning at least 14 days, all within the last 60 days. Items qualify in the mode family the track's gate uses: ai-assisted for AI-assisted coding, and hint-free independent for every other track. Isolated successes SHALL NOT pass a gate.

#### Scenario: Successes in one burst
- **WHEN** a track's three qualifying items all fall within the same 3 days
- **THEN** that track's gate fails on the time-span criterion

#### Scenario: AI-assisted track uses assisted evidence
- **WHEN** the AI-assisted coding track has three qualifying ai-assisted items at threshold, spanning 14 days, within the last 60 days
- **THEN** its repetition criterion is met

### Requirement: Algorithm-specific criteria
The algorithms gate SHALL additionally require at least 7 passes among the last 10 unseen, independent, timed medium attempts, and at least 3 hard attempts at level 3 or above within the last 60 days.

#### Scenario: Medium pass rate too low
- **WHEN** 6 of the last 10 qualifying medium attempts passed
- **THEN** the algorithms gate fails and reports 6/10 against the required 7/10

### Requirement: Communication criterion
Readiness SHALL require a mean communication rating of at least 4.0 over the last 15 rated items whose mode is `independent`. Guided items SHALL NOT count.

#### Scenario: Communication below threshold
- **WHEN** the mean communication rating is 3.6
- **THEN** the gate report lists communication as unmet

### Requirement: Final mock loop
The final readiness assessment SHALL require, within one rolling window (default 21 days, configurable), two coding mocks (medium and hard), a system design mock, a practical/debugging mock, a pair-programming mock, an agentic mock, and a behavioral mock. Each SHALL have a verdict of `hire` or better, except the hard coding mock, which SHALL pass at `lean-hire` or better (both bars configurable). Each coding mock SHALL be identified as medium or hard by its record's difficulty, not inferred.

#### Scenario: One mock below bar
- **WHEN** all final mocks pass except system design at `lean-hire`
- **THEN** readiness is not declared, and system design returns to training

#### Scenario: Hard coding mock at lean-hire
- **WHEN** every other final mock passes at `hire` and the hard coding mock is `lean-hire`
- **THEN** the hard coding requirement is met

### Requirement: Final loop record
The final loop SHALL be one final-assessment record that stays in progress while the loop runs and lists its mocks. Only mocks that name that loop and started after it SHALL count. The record SHALL be closed as passed only when its linked mocks meet the loop rule, and validation SHALL reject a passed result that they do not support.

#### Scenario: Earlier mock does not count
- **GIVEN** a behavioral mock passed at `hire` before the final loop started
- **WHEN** the loop's status is evaluated
- **THEN** the behavioral format is still required within the loop

#### Scenario: Unsupported pass rejected
- **WHEN** a final-assessment record is closed as passed while its linked mocks lack a passing agentic mock
- **THEN** validation fails and names the missing format

### Requirement: Final loop retakes and pauses
A failed format SHALL return to training and MAY be retaken after a configured minimum gap. Earlier passes SHALL count while all required passes fit inside one window. If a non-mock criterion fails during the loop, the loop SHALL pause until it passes again.

#### Scenario: Criterion lapses mid-loop
- **WHEN** a non-mock criterion fails after three final mocks have passed
- **THEN** no further final mock starts until the criterion passes again, and the three passes keep their dates

#### Scenario: Retake one format
- **GIVEN** six formats passed and system design at `lean-hire`
- **WHEN** system design is retaken after the minimum gap and passes at `hire`, and all seven passes fall within 21 days
- **THEN** the final assessment passes without the other formats being repeated

### Requirement: Readiness declaration is explicit and complete
Only a passed final assessment SHALL make the derived readiness status ready and the derived mode maintenance. Gate reports SHALL show status per track, and partial readiness SHALL NOT be described as readiness.

#### Scenario: Gate report
- **WHEN** the learner requests the readiness status
- **THEN** each track and criterion is shown as met or unmet with its evidence, and the overall status reads "not ready" unless the final assessment has passed

### Requirement: Readiness lapse detection
In maintenance mode, the readiness status SHALL be derived against a retention form of the gates whenever status is computed (session start, recommendations, gate report, rebuild), not only on save: every core competency at threshold and not stale. Aging of evidence alone (the 60-day repetition criterion) SHALL NOT cause a lapse. If a track falls below threshold, the status SHALL be lapsed and that track SHALL return to active training.

#### Scenario: Regression after readiness
- **GIVEN** readiness status ready
- **WHEN** a retention check drops a tier A core competency to 3
- **THEN** the status becomes lapsed, and the competency appears at the top of the recommendations

#### Scenario: Aging evidence does not lapse
- **GIVEN** readiness status ready and a track whose qualifying items are now older than 60 days
- **WHEN** its core competencies are at threshold and none has a review overdue past the grace period
- **THEN** the status stays ready

### Requirement: Readiness restoration
After a lapse, readiness SHALL be restored only when, after the lapse date, the lapsed track passes its full gate again and one mock in a related format passes.

#### Scenario: Gate pass alone does not restore
- **GIVEN** a lapsed databases track
- **WHEN** the databases gate passes again but no related mock has passed since the lapse
- **THEN** the status stays lapsed
