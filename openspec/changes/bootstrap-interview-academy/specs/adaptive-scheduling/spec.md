# Spec Delta

## Purpose

Chooses the highest-value next activity from evidence. It schedules spaced repetition, revisits failures, and adapts the roadmap so weaknesses are never skipped to follow a calendar.

## ADDED Requirements

### Requirement: Ranked activity recommendations
The system SHALL produce a ranked list of candidate activities. Each candidate names its competency, activity type (teach, verify, practice, review, assess), and the reasons for its rank. Ranking SHALL prioritize due reviews, open weaknesses, failed-exercise retries, due assessments, unassessed core competencies in open roadmap phases, and current-phase competencies below target.

#### Scenario: Overdue review outranks new material
- **GIVEN** an overdue review on a weak competency and an unstarted current-phase topic
- **WHEN** recommendations are produced
- **THEN** the overdue review ranks higher, and its reason states that it is overdue

#### Scenario: Deterministic ranking
- **WHEN** recommendations are produced twice from the same state on the same date
- **THEN** the order is identical

### Requirement: Claude justifies its choice
At session start, Claude SHALL pick an activity from the top recommendations and state why. A learner override SHALL be honored and recorded in the session objectives.

#### Scenario: Learner override
- **WHEN** the learner chooses a different activity than recommended
- **THEN** Claude proceeds, and the session record notes the override

### Requirement: Spaced repetition schedule
Each assessed competency SHALL have a review due date from an expanding interval ladder, kept in the mode family its track's gate uses (ai-assisted for AI-assisted coding, independent for every other track). Any evaluated evidence in that family SHALL count as a review, and evidence in the other family SHALL NOT.

#### Scenario: Other family does not refresh the schedule
- **GIVEN** a Python competency with an independent review due today
- **WHEN** an ai-assisted item on it passes
- **THEN** the independent review is still due

### Requirement: Review outcomes move the interval
Each review SHALL be judged against the family score just before it, by replaying evidence in timestamp order. A pass at or above one below that score is a success, a partial or a pass below that level is weak, and a failure is a fail. A failure SHALL reset the interval, a weak result SHALL step it back by one rung, and a success SHALL advance it.

#### Scenario: Failure resets interval
- **GIVEN** a competency on a 30-day interval
- **WHEN** a review fails
- **THEN** its next review is due in 1 day

#### Scenario: Weak pass steps back
- **GIVEN** a competency at score 4 on a 30-day interval
- **WHEN** a review passes at level 2
- **THEN** the interval steps back one rung, to 14 days

### Requirement: One interval change per day
The interval SHALL change at most once per competency per day, decided by the worst result of that day. A success SHALL advance it only when the day is on or after the review's due date. A success before the due date SHALL change neither the interval nor the due date.

#### Scenario: Same-day practice does not advance the ladder
- **GIVEN** a competency on a 3-day interval whose review is due in 2 days
- **WHEN** the learner passes three exercises on it today
- **THEN** the interval stays at 3 days and the review is still due in 2 days

#### Scenario: Due-day success advances once
- **GIVEN** a competency whose review is due today on a 7-day interval
- **WHEN** two passing reviews of it happen today
- **THEN** the interval advances one rung, to 14 days

### Requirement: Review load fits the daily budget
The system SHALL recommend at most a configured number of reviews per day (default 3), ordering overflow by how overdue each review is. Retention checks within a weekly maintenance session SHALL NOT count against this cap. It SHALL spread the first reviews after the baseline over 14 days. When more reviews are due than the normal cap can clear within the staleness grace period, it SHALL raise the cap to a configured backlog limit (default 6) and report the backlog at session start.

#### Scenario: Review flood after the baseline
- **GIVEN** a completed baseline with 40 competencies scored 1 or above
- **WHEN** recommendations are produced on each of the next 14 days
- **THEN** no day recommends more than 3 reviews, and every one of those competencies has its first review scheduled within the 14 days

#### Scenario: Backlog raises the cap
- **GIVEN** more due and overdue reviews than 3 a day can clear within the grace period
- **WHEN** recommendations are produced
- **THEN** up to 6 reviews are recommended that day, and the session-start status reports the backlog

### Requirement: Failed exercises are revisited
A failed exercise SHALL schedule a retry of the same exercise and, later, an unseen variant on the same competency.

#### Scenario: Retry and variant scheduled
- **WHEN** an exercise attempt fails
- **THEN** the review queue contains a retry due in 2 days and a variant due in 7 days

### Requirement: Evidence-driven roadmap progression
Roadmap phases SHALL open by evidence (a configured share of the previous phase's core competencies at score 3 or above), not by elapsed days. Before new teaching, a competency SHALL also have its prerequisites at score 3 or above. Every score in these rules SHALL be the competency's gate-family score: assisted for AI-assisted coding, independent for every other track. The program SHALL extend beyond 90 days when gates are unmet.

#### Scenario: AI-assisted competencies count with their assisted score
- **GIVEN** a phase whose AI-assisted coding core competencies have assisted score 3 and independent score 0
- **WHEN** phase opening is evaluated
- **THEN** those competencies count toward the share needed to open the next phase

#### Scenario: Prerequisites block advancement
- **GIVEN** day 35 and a prerequisite competency at score 2
- **WHEN** recommendations are produced
- **THEN** dependent phase-2 competencies are not recommended for new teaching

#### Scenario: Later-phase tracks are not pulled forward
- **GIVEN** a completed baseline, with only roadmap phase 1 open
- **WHEN** recommendations are produced
- **THEN** no unassessed fintech or leadership competency is recommended for teaching

### Requirement: Baseline estimates steer toward verification
When the baseline estimates a competency above its derived score, the system SHALL recommend verification exercises rather than re-teaching it.

#### Scenario: Known material verified, not taught
- **GIVEN** a baseline estimate of 4 and a derived score of 2
- **WHEN** that competency is recommended
- **THEN** its activity type is verify

### Requirement: Difficulty and time limits follow evidence
Each recommended exercise SHALL carry a difficulty and a time limit derived from evidence: easy at gate-family score 2 or below, medium at 3, and at 4 or above medium rising to hard once the last two medium attempts passed hint-free. Verification candidates SHALL use the baseline estimate in place of the score. Difficulty SHALL step down one level after a failed latest attempt. Attempts SHALL be timed from score 3 upward, with configured limits per difficulty, and untimed below 3.

#### Scenario: Difficulty rises with evidence
- **GIVEN** a competency at score 4 whose last two medium attempts passed without hints
- **WHEN** an exercise is recommended for it
- **THEN** its difficulty is hard, and it carries the configured hard time limit

#### Scenario: Failure steps difficulty down
- **GIVEN** a competency at score 3 whose latest medium attempt failed
- **WHEN** an exercise is recommended for it
- **THEN** its difficulty is easy

#### Scenario: Early learning is untimed
- **WHEN** an exercise is recommended for a competency at score 2
- **THEN** it has no time limit

### Requirement: Degrade when services are unavailable
When an activity needs a stopped optional service, the system SHALL mark it unavailable and recommend an alternative. Service availability SHALL affect only live recommendations, never the generated progress views.

#### Scenario: Database stopped
- **WHEN** PostgreSQL is not running
- **THEN** SQL-execution activities are excluded or flagged, and non-execution alternatives are offered
