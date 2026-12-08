# Spec Delta

## Purpose

Defines the structured assessments (baseline, weekly, monthly, final) that diagnose ability, measure progress and retention, and feed the readiness gates.

## ADDED Requirements

### Requirement: Baseline assessment
`assess baseline` SHALL run once, on the first training day, with the brief's structure: orientation 15, Python and algorithms 35, SQL 30, break 10, backend 30, distributed systems and design 30, break 10, debugging and code review 15, wrap-up 5 (minutes). Technical communication SHALL be rated throughout.

#### Scenario: Baseline output
- **WHEN** the baseline completes
- **THEN** its record contains evidence across all assessed areas, a diagnostic estimate for each assessed competency, identified weaknesses, and recommended priorities; it is presented as diagnostic, not pass/fail; and the derived program start date becomes the completion date

#### Scenario: Baseline split across sessions
- **WHEN** the baseline is saved after the SQL section and resumed later
- **THEN** it resumes at the backend section and does not repeat earlier sections

#### Scenario: Second baseline refused
- **WHEN** a completed baseline already exists and a new one is requested without an explicit redo
- **THEN** the request is refused, with an explanation

#### Scenario: Unfinished baseline stays resumable
- **WHEN** the learner declines to resume an unfinished baseline and later requests `assess baseline`
- **THEN** the unfinished baseline resumes at its next section and is not refused

### Requirement: Weekly assessment
`assess weekly` SHALL check the material introduced in the past week using unseen items and independent explanations, in about 30–45 minutes.

#### Scenario: Weekly due
- **WHEN** seven or more days have passed since the last weekly assessment (or, before the first one, since the baseline) during training mode
- **THEN** the weekly assessment appears as due in the recommendations

### Requirement: Monthly cumulative assessment
`assess monthly` SHALL sample all tracks studied so far, weighted toward weaknesses and stale competencies, with timed items, and SHALL report the change since the previous monthly.

#### Scenario: Monthly reports deltas
- **WHEN** a monthly assessment completes
- **THEN** the record lists the score changes for each track since the previous monthly assessment

### Requirement: Assessment integrity
Assessments SHALL use unseen items and edge cases, apply time limits progressively, give no hints unless requested (hints are recorded as guided), and not reveal solutions until the item closes.

#### Scenario: Seen item excluded
- **WHEN** assessment items are selected
- **THEN** no item the learner has previously attempted is used as an unseen item

### Requirement: Final readiness assessment
`assess final` SHALL run only when all non-mock readiness criteria pass. It SHALL consist of the final mock loop defined by the readiness gates.

#### Scenario: Final blocked
- **WHEN** `assess final` is requested while a gate criterion fails
- **THEN** it refuses and lists each unmet criterion
