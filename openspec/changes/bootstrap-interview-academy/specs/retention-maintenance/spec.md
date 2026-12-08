# Spec Delta

## Purpose

Keeps skills retained over the long term through `weekly-maintenance`. It runs as a weekly mixed review during training and as a permanent, ongoing interview-readiness routine after readiness.

## ADDED Requirements

### Requirement: Weekly mixed review during training
In training mode, `weekly-maintenance` SHALL run a 60–90 minute mixed review of previously learned material. It SHALL select topics by due date, difficulty, age of knowledge, prior failures, and retention evidence, and SHALL record each item as a retention check.

#### Scenario: Selection favors due and failed items
- **WHEN** a weekly review is planned
- **THEN** its items come from overdue reviews and previously failed or weak competencies before newly strong ones, and Claude states the reason for each selection

#### Scenario: Mixed format
- **WHEN** a weekly review runs
- **THEN** it includes items from at least three different tracks, including an unseen algorithm problem when algorithms has assessed competencies

### Requirement: Retention results update state
Retention checks SHALL update the spaced-repetition intervals and SHALL lower scores through the regression rules when performance deteriorates.

#### Scenario: Deteriorated retention
- **WHEN** a retention check on a competency at score 4 fails at level 2
- **THEN** its score is capped at 3 and its next review is due within 1 day

### Requirement: Maintenance mode after readiness
After readiness, `weekly-maintenance` SHALL plan 2–3 hours per week. The plan SHALL include medium and hard algorithm practice, Python and SQL refreshers, backend and debugging exercises, system design and distributed systems, occasional pair-programming and agentic simulations, periodic behavioral practice, and a monthly reassessment.

#### Scenario: Weekly maintenance plan
- **WHEN** maintenance mode is active and a week begins
- **THEN** Claude produces a plan of sessions totaling 2–3 hours that covers the required categories over each month

#### Scenario: Monthly reassessment due
- **WHEN** 30 days have passed since the last monthly reassessment in maintenance mode
- **THEN** the monthly reassessment is recommended as top priority

### Requirement: Regression reactivates training
When a competency regresses in maintenance mode, it SHALL be reactivated for targeted training until it meets its threshold again.

#### Scenario: Reactivation
- **WHEN** a gate competency regresses below threshold
- **THEN** maintenance sessions include targeted training for it until it is re-demonstrated
