# Spec Delta

## Purpose

Makes the academy run entirely on the learner's machine with one setup command, simple commands, and optional services. The path is: clone, set up, open Claude Code, and train.

## ADDED Requirements

### Requirement: One-command setup
A single cross-platform setup command SHALL create the Python environment with Pipenv from the committed lock file, install dependencies, install the pre-commit validation hook, initialize the learner profile if it is missing, and report environment health. Running it again SHALL be safe.

#### Scenario: Fresh clone setup
- **WHEN** the learner runs setup on a fresh clone with Python 3.12, Pipenv and git installed
- **THEN** setup completes, the health check passes for all required components, and optional components are reported as optional

#### Scenario: Re-running setup
- **WHEN** setup runs a second time
- **THEN** it completes without duplicating hooks or overwriting the existing learner profile

### Requirement: Local-only operation
Core operation SHALL require no hosted application, backend server, cloud infrastructure, external database, or paid service. Persistence SHALL be local files in git.

#### Scenario: Offline core operation
- **WHEN** network access to everything except Claude Code's own service is unavailable
- **THEN** sessions, saves, scoring, scheduling, and local exercise runs still work, and only source verification is limited

### Requirement: Optional services
PostgreSQL SHALL be provided through Docker Compose as an optional service, with start, stop, status, reset, and shell commands. The framework SHALL remain usable when it is stopped or Docker is absent.

#### Scenario: Docker absent
- **WHEN** Docker is not installed
- **THEN** setup succeeds with a warning, and all non-database activities work

### Requirement: Simple command surface
The academy SHALL expose these through slash-command skills and one helper command, run through Pipenv, that works identically in Git Bash and PowerShell: training, assessments, progress review, saving, maintenance, environment health, validation, and tests. The helper command SHALL work from any folder inside the repository, including exercise folders, and SHALL locate the repository root itself.

#### Scenario: Start training
- **WHEN** the learner opens Claude Code in the repository and invokes the training session command
- **THEN** a session starts from the repository state, with no other manual steps

#### Scenario: Command from an exercise folder
- **WHEN** the helper command runs with an exercise folder as the current directory
- **THEN** it behaves exactly as it does from the repository root

### Requirement: Development worktree
Academy development SHALL happen in a separate git worktree on a feature branch. Setup SHALL work there too, and validation there SHALL NOT fail because sealed material is absent.

#### Scenario: Commit in the development worktree
- **GIVEN** a development worktree with setup run and no sealed folder
- **WHEN** a valid development change is committed
- **THEN** the pre-commit validation passes, reporting missing sealed material only as warnings

### Requirement: Session-start context hook
Each new Claude Code session in the repository SHALL automatically receive a compact status: mode, active checkpoint, due items, and top recommendation. Hooks SHALL run from the project root regardless of the session's current folder.

#### Scenario: New Claude Code session
- **WHEN** Claude Code starts in the repository
- **THEN** the compact status is available to Claude before the learner's first message is handled

#### Scenario: Prompt hook after a directory change
- **GIVEN** Claude's shell has changed into an exercise folder during a timed attempt
- **WHEN** the learner sends a message
- **THEN** the time line is still supplied

#### Scenario: Before setup
- **WHEN** Claude Code starts in the repository before setup has run
- **THEN** the hook prints one line telling the learner to run setup, no Python environment is created, and the session continues

#### Scenario: Hooks bypass the environment manager
- **WHEN** any hook (session start, prompt, or pre-commit) runs after setup
- **THEN** it runs the academy command with the environment's Python directly, as recorded by setup, without invoking Pipenv

### Requirement: Lean always-loaded context
The project instructions file that loads into every session SHALL stay within a configured budget (default 50 lines and 3 KB). It SHALL NOT import other files inline, and SHALL point to skills, protocols and development documentation rather than restate them. The check command SHALL fail when the budget is exceeded. Hook output added to every session or prompt SHALL be brief, and skill descriptions SHALL be one short sentence.

#### Scenario: Budget exceeded
- **WHEN** `CLAUDE.md` grows past 50 lines
- **THEN** the check command fails and reports the line count against the budget

#### Scenario: Inline import rejected
- **WHEN** `CLAUDE.md` contains an `@` file import
- **THEN** the check command fails and names the import

### Requirement: System validation
A single check command SHALL run the automated test suite and state validation. The repository SHALL include scripted acceptance scenarios for skills, persistence, and session recovery.

#### Scenario: Health check
- **WHEN** the check command runs on a healthy repository
- **THEN** all tests pass and validation reports no errors
