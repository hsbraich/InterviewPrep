# Spec Delta

## Purpose

Defines the daily training loop run by the `training-session` skill: restoring context, choosing objectives, teaching and practicing, evaluating, and persisting the result.

## ADDED Requirements

### Requirement: Session start reads repository state
At session start, `training-session` SHALL load the project instructions, the active checkpoint, the dashboard, the skill matrix, the review queue, recent learning history, and the curriculum for the candidate competencies. It SHALL then choose objectives that fit a one-to-two-hour session.

#### Scenario: Fresh start with no active checkpoint
- **WHEN** the learner starts a session with no active checkpoint
- **THEN** Claude states one to three objectives, with reasons drawn from the ranked recommendations, and creates an in-progress session record

#### Scenario: Baseline not yet done
- **WHEN** no baseline assessment exists
- **THEN** the session recommends running the baseline before any other training

### Requirement: Session execution delegates to specialized skills
The session SHALL teach using the instruction protocol, and it SHALL use the practice, debugging, assessment, mock, or behavioral skills for those activities. All evidence goes to the same session record or to that skill's own linked record.

#### Scenario: Exercise inside a session
- **WHEN** the session assigns an exercise
- **THEN** the practice flow runs, and its evidence is recorded in the session record

### Requirement: Session end persists outcomes
At session end, the skill SHALL record the session summary, all evidence, weakness changes, and the recommended next activity. It SHALL close the record as completed, clear the checkpoint to idle with the next recommendation, and save.

#### Scenario: Normal close
- **WHEN** the learner ends the session
- **THEN** the record has `status: completed`, the generated views reflect the new evidence, the checkpoint shows idle with a recommendation, and a commit exists

#### Scenario: Nothing persisted without save
- **WHEN** the session ends without a successful save
- **THEN** Claude reports that progress is not yet persisted

### Requirement: Session time budget
Sessions SHALL target the learner's configured daily budget (default 1–2 hours). Elapsed session time SHALL be supplied to Claude with each learner message. As the budget is reached, Claude SHALL propose wrapping up and SHALL NOT start new substantial material.

#### Scenario: Budget reached
- **WHEN** elapsed session time reaches the upper budget
- **THEN** Claude proposes closing, or saving a checkpoint, instead of starting a new topic
