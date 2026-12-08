# Spec Delta

## Purpose

Lets the learner save training state at any moment, during any activity, and resume exactly where they stopped in a later, separate Claude Code session without repeating or losing work.

## ADDED Requirements

### Requirement: Save progress at any time
The `save-progress` skill SHALL be invocable during any activity, including exercises, assessments, and mock interviews. It SHALL record the current topic, activity, state, completed and unfinished items, the learner's partial answers, observations, weaknesses, and justified evidence. It SHALL then write a checkpoint and perform a save.

#### Scenario: Save mid-assessment
- **WHEN** the learner invokes save-progress during the baseline's SQL section
- **THEN** the assessment record keeps `status: in-progress` with the orientation and Python-and-algorithms sections evaluated and the SQL section's partial answers stored, the checkpoint names the SQL section as the resume point, and a commit exists

#### Scenario: Save mid-exercise
- **WHEN** save-progress runs while a timed exercise is in progress
- **THEN** the checkpoint stores the exercise ID, attempt number, elapsed time, hints given, and learner code location, and the attempt is not marked passed or failed

### Requirement: Unfinished work is never completed or scored
A save SHALL NOT mark unfinished exercises, assessment sections, or interviews as completed. It SHALL NOT record evidence for an attempt that has not been evaluated.

#### Scenario: Unevaluated attempt
- **WHEN** a save occurs before the learner submits an answer
- **THEN** no evidence entry exists for that attempt, and the checkpoint lists it under pending

### Requirement: Checkpoint is concise and actionable
The checkpoint SHALL include the active record, skill, activity, completed steps, pending steps, and explicit next-step instructions. Timer and session-start state SHALL be kept in a separate file written only by the helper CLI, and saved with the checkpoint, so that skill edits and timer updates never overwrite each other. Saving SHALL prioritize persistence over narrative and SHALL NOT produce lengthy summaries.

#### Scenario: Checkpoint content
- **WHEN** any save completes
- **THEN** `progress/checkpoint.md` contains the resume target and at least one recommended next step

### Requirement: New sessions detect and restore checkpoints
At the start of every Claude Code session, the system SHALL surface the active checkpoint. Before starting new work, any training skill SHALL offer to resume it, restore context from the checkpoint and the relevant records, and continue without repeating completed items.

#### Scenario: Resume after restart
- **GIVEN** an in-progress checkpoint for a practice exercise
- **WHEN** the learner opens a new Claude Code session and starts training
- **THEN** Claude reports the saved state and resumes the same exercise and attempt, with the timer continuing from the stored elapsed time

#### Scenario: Learner declines resume
- **WHEN** the learner declines to resume
- **THEN** the prior record is closed with `status: interrupted`, its unevaluated items stay unscored, and they are listed in the record's pending items, which feed the review queue. An unfinished baseline is the exception: it stays in progress so it can be resumed later

### Requirement: Save verification
`save-progress` SHALL confirm that the commit succeeded and report its result to the learner. A failed save SHALL be reported as failed, never as saved.

#### Scenario: Failed save reported
- **WHEN** validation fails during save-progress
- **THEN** Claude reports the failure and the errors, fixes the record, and retries before declaring the state saved
