# Spec Delta

## Purpose

Simulates every interview format in the brief realistically: coding, system design, practical/debugging, pair programming, agentic (AI-permitted), and behavioral. Each simulation produces a verdict and evidence, and on-demand behavioral coaching is included.

## ADDED Requirements

### Requirement: Supported interview formats
`mock-interview` SHALL support the coding, system-design, practical, pair, agentic, and behavioral formats. Each format SHALL have a defined duration, an interviewer persona, a rubric, and a debrief.

#### Scenario: Format selection
- **WHEN** the learner starts a mock interview with a format
- **THEN** Claude states the duration and rules, starts the timer, and acts as interviewer for that format

### Requirement: Interviewer script
Each mock item SHALL have interviewer notes, readable by the interviewer during the mock. They hold the intended clarifications, the scripted requirement change where the format has one, and planned follow-up questions. They SHALL NOT contain the solution, hidden tests, or seeded traps, which only the grading step reads.

#### Scenario: Clarifying question answered from the script
- **WHEN** the learner asks a clarifying question during a mock
- **THEN** the interviewer answers it consistently with the item's interviewer notes, without reading the reference solution

### Requirement: Interview realism
Mocks SHALL progressively introduce time limits, ambiguous requirements that need clarification, changing constraints, and follow-up questions. The interviewer SHALL NOT offer unprompted help. These SHALL NOT count as hints: answers to the learner's clarifying questions, probing follow-ups that do not suggest an approach, scripted requirement changes, and, in pair mocks, colleague-style answers about the codebase or an external API.

#### Scenario: Requirement change mid-interview
- **WHEN** a pair-programming mock reaches its midpoint
- **THEN** the interviewer introduces a changed or new requirement and evaluates how the learner adapts

#### Scenario: Pair collaboration is not guidance
- **WHEN** in a pair mock the learner asks what an internal helper returns and the interviewer answers
- **THEN** no hint is recorded, and the evidence stays independent

### Requirement: Verdict and evidence
Each mock SHALL produce a verdict (`strong-no-hire`, `no-hire`, `lean-hire`, `hire`, or `strong-hire`), a 1–5 rating for every dimension of its format, competency evidence, and specific improvement actions. All of this SHALL be recorded in a mock-interview record. Each format SHALL have a fixed dimension set that includes communication and one key dimension: correctness for coding, practical and pair, and judgment for system design, agentic and behavioral.

#### Scenario: Missing dimension rejected
- **WHEN** a coding mock record has no rating for testing
- **THEN** validation fails and names the record and the missing dimension

#### Scenario: Coding mock difficulty required
- **WHEN** a coding mock record does not state whether it is medium or hard
- **THEN** validation fails and names the record

#### Scenario: Debrief after mock
- **WHEN** a mock ends
- **THEN** the learner receives the verdict, the top strengths and gaps with evidence, and the weaknesses are recorded

### Requirement: Verdicts are derived from ratings
The verdict SHALL be derived from the dimension ratings by configured thresholds, checked in a fixed order (strong-no-hire, strong-hire, hire, lean-hire, no-hire) with the first match winning. Validation SHALL reject a verdict that does not match its ratings.

#### Scenario: Inconsistent verdict rejected
- **WHEN** a mock record states `hire` while one dimension is rated 2
- **THEN** validation fails and names the record and the rule

#### Scenario: Any 1 rating wins
- **WHEN** a mock's ratings average 3.4 with one dimension at 1
- **THEN** the only valid verdict is `strong-no-hire`, not `lean-hire`

### Requirement: AI-prohibited and AI-permitted modes
Coding and practical mocks SHALL run AI-prohibited, with independent evidence. Agentic mocks SHALL run AI-permitted in a separate workspace outside the academy repository, where the learner directs a coding agent. Evaluation SHALL cover decomposition, agent instructions, verification, detection of incorrect generated code, delegation judgment, and final correctness, all recorded as ai-assisted evidence.

#### Scenario: Agentic mock with a seeded trap
- **WHEN** an agentic mock task contains a plausible but incorrect assumption
- **THEN** the evaluation records whether the learner detected and corrected it

#### Scenario: Learner accountable for generated code
- **WHEN** the learner cannot explain part of the agent-generated code during follow-ups
- **THEN** the judgment and verification ratings reflect it

#### Scenario: Agent session isolated
- **WHEN** an agentic workspace is created
- **THEN** it lies outside the academy repository, no academy `CLAUDE.md` is in its parent folders, and its agent instructions do not mention the interview or its traps

### Requirement: Agent transcript is the evidence
The agent session's transcript, exported by the learner and saved with the exercise, SHALL be the evidence for decomposition, agent instructions and verification. Without it, those ratings SHALL be at most 2 and the evidence at most level 1, because the learner's narration alone is self-report.

#### Scenario: Missing transcript caps the rating
- **WHEN** an agentic mock is rated without the agent session's transcript
- **THEN** decomposition, agent instructions and verification are rated at most 2, validation rejects any higher rating, and the verdict is at best `no-hire`

### Requirement: Behavioral coaching skill
`behavioral-interview` SHALL coach STAR answers and senior leadership scenarios on demand. It SHALL maintain the learner's story bank in the repository and record behavioral evidence.

#### Scenario: Story bank grows
- **WHEN** the learner develops a new STAR story
- **THEN** it is saved to the story bank, tagged with the leadership competencies it demonstrates

#### Scenario: Weak answer challenged
- **WHEN** an answer lacks a measurable result or personal ownership
- **THEN** Claude identifies the gap and asks for a revision before recording a passing outcome
