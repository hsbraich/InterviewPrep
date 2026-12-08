# Spec Delta

## Purpose

Defines the persistent, local, Markdown-based record of all learner activity and evidence, the rules that keep it valid and append-only, and the progress views derived from it.

## ADDED Requirements

### Requirement: Records are the single source of truth
The system SHALL store all learner activity as Markdown record files (sessions, assessments, mock interviews, maintenance sessions) whose structured data lives in YAML front matter. The learner profile and the recovery checkpoint are the only other hand-written state files. The profile SHALL hold only learner inputs. Values that can be computed from records (start date, mode, readiness status) SHALL be derived, not stored.

#### Scenario: Evidence recorded in a session record
- **WHEN** a skill evaluates a learner attempt
- **THEN** the evaluation is stored as an evidence entry in the front matter of the current record file, not in any aggregate progress file

#### Scenario: Derived status needs no save
- **GIVEN** a passed final assessment and a core competency whose review became overdue past its grace period yesterday
- **WHEN** the status is reported today, with no save since
- **THEN** the readiness status reads lapsed

### Requirement: Timestamps are written by the tool
Record IDs, record start and end times, and each evidence entry's timestamp SHALL be written by the helper CLI, never by Claude. Evidence ordering, distinct-day rules and date windows SHALL use the evidence timestamp. Committed timestamps SHALL NOT change.

#### Scenario: Evidence stamped on save
- **WHEN** a save runs and a record contains an evidence entry without a timestamp
- **THEN** the entry is stamped with the current time before validation, and the record's end time is stamped if its status has left in-progress

#### Scenario: Resumed record dates evidence correctly
- **GIVEN** a practice record opened on Monday and resumed on Thursday
- **WHEN** an item evaluated on Thursday is saved
- **THEN** that item's timestamp is Thursday, not Monday

#### Scenario: Timestamp rewrite blocked
- **WHEN** a committed evidence timestamp is changed and validation runs
- **THEN** validation fails and names the record and evidence ID

### Requirement: Unfinished items are kept in the record
When a record is closed as interrupted, its started but unevaluated items SHALL be listed in the record's pending items. Each pending item SHALL appear in the review queue until later evidence on the same exercise, or on the same competency when there is no exercise, exists. When the exercise can no longer be attempted (its sealed material is missing, or a later record lists it as abandoned), later evidence on the same competency SHALL clear the item.

#### Scenario: Pending item survives a new checkpoint
- **GIVEN** a record closed as interrupted with one pending exercise
- **WHEN** a later session overwrites the checkpoint
- **THEN** the pending exercise still appears in the review queue

#### Scenario: Abandoned exercise does not block the queue
- **GIVEN** a pending item on an exercise that a later record lists as abandoned
- **WHEN** later evidence on the same competency exists
- **THEN** the pending item no longer appears in the review queue

### Requirement: State files carry a schema version
Every record, the profile, the checkpoint and every exercise README SHALL declare a schema version. Validation SHALL check each file against the rules of its own version, and closed records SHALL never be migrated.

#### Scenario: Older version stays valid
- **GIVEN** a closed record at schema version 1 and a validator that also knows version 2
- **WHEN** validation runs
- **THEN** the record is checked against the version 1 rules and passes

#### Scenario: Missing version rejected
- **WHEN** a record has no schema version
- **THEN** validation fails and names the record

### Requirement: Evidence cannot be duplicated or overstated
Evidence on an exercise SHALL carry an attempt number. Among evidence that has not been superseded, an exercise, attempt and competency combination SHALL appear at most once. Evidence SHALL be marked unseen only on the first attempt of an exercise with no earlier evidence that has not been superseded. Evidence on a compromised exercise dated after it was marked compromised SHALL be a repeat. Exercise IDs and the compromise date SHALL be written by the helper CLI.

#### Scenario: Same attempt recorded twice
- **WHEN** two records each hold evidence for the same exercise, attempt and competency, and neither is superseded
- **THEN** validation fails and names both evidence IDs

#### Scenario: Retry claimed as unseen
- **WHEN** evidence for attempt 2 of an exercise is marked unseen
- **THEN** validation fails and names the evidence ID

#### Scenario: Evidence after compromise
- **GIVEN** an exercise marked compromised on Tuesday
- **WHEN** evidence on it dated Wednesday is marked unseen
- **THEN** validation fails; evidence on it dated Monday is unaffected

### Requirement: Every evaluation has one owning record
Each evaluation SHALL be written to exactly one record: the open record named by the checkpoint, or otherwise a new record of the invoking skill's type.

#### Scenario: Practice invoked directly
- **WHEN** the learner runs practice with no open record
- **THEN** a new session record with `skill: practice` is created and holds the evidence

### Requirement: Progress views are generated
The system SHALL generate `progress/dashboard.md`, `skill-matrix.md`, `learning-history.md`, `weaknesses.md`, and `review-queue.md` from records, deterministically. Each generated file SHALL be marked as generated and MUST NOT be the source of any data. Generated views SHALL depend only on records, configuration and the date, never on the availability of optional services.

#### Scenario: Rebuild is idempotent
- **WHEN** the rebuild command runs twice on the same date with no record changes
- **THEN** the generated files are byte-identical after both runs

#### Scenario: Manual edits are discarded
- **WHEN** a generated view has been edited by hand and a rebuild runs
- **THEN** the view is regenerated from records and the manual edit is gone

### Requirement: Records are validated before persistence
The system SHALL validate all records against the schema, including required fields, enumerated values, referenced competency and exercise IDs, and evidence mode and level caps. Invalid state MUST NOT be committed.

#### Scenario: Unknown competency rejected
- **WHEN** a record references a competency ID absent from the curriculum catalog
- **THEN** validation fails and names the file, the entry, and the unknown ID

#### Scenario: Duplicate evidence rejected
- **WHEN** two evidence entries anywhere in the repository share an ID
- **THEN** validation fails and reports both locations

### Requirement: History is append-only
The system SHALL reject any change to a committed record whose committed status was `completed` or `interrupted`, other than adding entries to `corrections`. Only records committed as `in-progress` MAY change. Corrections SHALL supersede earlier evidence by reference rather than by editing or deleting it.

#### Scenario: Editing closed history blocked
- **WHEN** a committed completed session's evidence entry is modified and validation runs
- **THEN** validation fails, identifying the record and the changed evidence ID

#### Scenario: Interrupted record is closed
- **WHEN** a committed interrupted record's pending list is edited and validation runs
- **THEN** validation fails, identifying the record

#### Scenario: Correction supersedes evidence
- **WHEN** a correction referencing evidence `X` is added
- **THEN** score derivation ignores `X` and the correction appears in learning history

### Requirement: Saves are committed locally
A save SHALL validate the records, rebuild the views, and create one local git commit containing only academy state paths. Saves SHALL never push. Saves SHALL run only on the configured state branch, and SHALL refuse when paths outside academy state are staged. When nothing has changed apart from the generated views, a save SHALL produce no commit and report success.

#### Scenario: Successful save
- **WHEN** a save runs with valid changes
- **THEN** exactly one new local commit exists whose message names the record ID and the save kind

#### Scenario: View-only change is not committed alone
- **WHEN** a save runs on a new day with no record, checkpoint, profile or clock changes, and the rebuild changes only date-dependent views
- **THEN** no commit is created, and the view changes are included in the next save that commits

#### Scenario: Validation failure blocks commit
- **WHEN** a save runs with an invalid record
- **THEN** no commit is created, and actionable errors are reported

#### Scenario: Wrong branch
- **WHEN** a save runs on a branch other than the state branch
- **THEN** no commit is created, and the learner is told to switch to the state branch

#### Scenario: Unrelated staged changes
- **WHEN** a save runs while a file outside academy state is staged
- **THEN** no commit is created, and the staged path is named

#### Scenario: Manual commits validated
- **WHEN** the learner commits manually with invalid academy state
- **THEN** the pre-commit check rejects the commit
