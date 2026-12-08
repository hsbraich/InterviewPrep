# Spec Delta

## Purpose

Gives the learner an honest, evidence-backed view of competencies, weaknesses, history, readiness, and next steps through `training-progress` and the generated dashboard.

## ADDED Requirements

### Requirement: Progress review on demand
`training-progress` SHALL report independent and assisted scores per track and per competency, unassessed and stale competencies, open weaknesses, recent history, readiness gate status, and the top recommended next activities. It SHALL do this without modifying any record.

#### Scenario: Progress review
- **WHEN** the learner runs training-progress
- **THEN** the report shows track summaries (minimum and mean of core competency scores, unassessed count), open weaknesses with ages, gate status, and the next 3 recommendations

#### Scenario: Gate status not yet available
- **WHEN** the installed version does not yet compute readiness gates
- **THEN** the report says gate status is not available, and does not imply that any gate is met

#### Scenario: Read-only
- **WHEN** training-progress completes
- **THEN** no record file has changed

### Requirement: Scores shown with evidence
Reported scores SHALL be traceable to supporting evidence, and assisted performance SHALL always be shown separately from independent performance.

#### Scenario: Drill-down
- **WHEN** the learner asks about a specific competency
- **THEN** the report lists its evidence entries, with dates, modes, outcomes, and levels

### Requirement: Dashboard summarizes current state
The generated dashboard SHALL show mode, readiness status, days since start, recent session count, scores per track, due reviews, open weaknesses, the active checkpoint, and the next recommendation. It SHALL stay short enough to read at session start.

#### Scenario: Dashboard after save
- **WHEN** a save completes
- **THEN** the dashboard reflects that save's evidence and next recommendation

### Requirement: Honest reporting
Reports SHALL NOT round up scores, SHALL NOT describe partial gate passes as readiness, and SHALL state plainly where evidence is missing.

#### Scenario: Missing evidence stated
- **WHEN** a track has no assessed core competencies
- **THEN** the report says the track is not assessed, rather than giving it a score
