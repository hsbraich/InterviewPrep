# Spec Delta

## Purpose

Defines how learner performance becomes evidence and how evidence becomes competency scores. The rules are consistent across every skill, separate independent from AI-assisted work, and reflect demonstrated ability only.

## ADDED Requirements

### Requirement: Competency scale
Each competency SHALL have an independent score and an assisted score on the 0–5 scale: 0 not assessed, 1 basic familiarity, 2 can explain, 3 can complete guided exercises, 4 can independently apply, 5 advanced mastery and engineering judgment.

#### Scenario: No evidence
- **WHEN** a competency has no evidence
- **THEN** both of its scores are 0 and it is reported as not assessed

### Requirement: Evidence carries mode and rubric level
Every evaluated attempt SHALL produce an evidence entry. The entry records the competency, activity, mode (`independent`, `guided`, or `ai-assisted`), novelty, difficulty, timing, hint count, outcome, a demonstrated level assigned with the shared rubric anchors, and ratings for concept, application, correctness, efficiency, communication, and judgment where applicable.

#### Scenario: Hint changes mode
- **WHEN** the learner receives any hint or mid-attempt teaching during an attempt
- **THEN** the evidence mode is `guided`, and its level is at most 3

#### Scenario: AI used
- **WHEN** an attempt is made under AI-permitted rules
- **THEN** the evidence mode is `ai-assisted`, and it affects only the assisted score

#### Scenario: Interviewer dialogue is not a hint
- **WHEN** during a mock the interviewer answers a requirement question or asks a probing follow-up that does not suggest an approach
- **THEN** no hint is recorded, and the evidence mode is unchanged

### Requirement: Level caps prevent inflation
Evidence levels SHALL obey these caps: failed outcomes ≤ 2, partial ≤ 3, guided ≤ 3, ai-assisted with hints ≤ 3, repeated (seen) problems ≤ 3, lesson checks ≤ 2. Reading, lesson completion, or self-report SHALL NOT produce evidence above level 1.

#### Scenario: Repeat problem cannot prove independence
- **WHEN** a learner passes a problem they have seen before
- **THEN** the evidence level is at most 3

### Requirement: Scores are derived deterministically from evidence
Scores SHALL be computed by a deterministic rule over recent evidence, ordered by evidence timestamp. Level 4 or above requires at least three qualifying hint-free items of the score's mode family (independent for the independent score, ai-assisted for the assisted score) whose timestamps fall on at least two distinct days, including an unseen item. Level 5 additionally requires assessment or mock evidence. Claude SHALL NOT set scores directly.

#### Scenario: Single success is insufficient
- **WHEN** a learner has one unseen independent level-4 pass on a competency and no other evidence
- **THEN** the independent score is at most 2 (one item at ≥2), not 4

#### Scenario: Repeated demonstration
- **WHEN** three independent level-4 items, one unseen, exist on two distinct days within the window
- **THEN** the independent score is 4

#### Scenario: Assisted score can reach 4
- **WHEN** three hint-free ai-assisted level-4 items, one unseen, exist on two distinct days within the window
- **THEN** the assisted score is 4, and the independent score is unchanged

#### Scenario: Score explanation
- **WHEN** the learner asks why a competency has its score
- **THEN** the system lists the evidence IDs that support and limit it

### Requirement: Regression lowers scores
Scores SHALL fall when recent evidence no longer supports them. Evidence older than the window SHALL drop out of the calculation. A capped pass (a passing lesson check, repeat item, or guided item) SHALL NOT push other evidence out of the window. It may only add support at the levels its cap allows, so only fails and partials can lower a score.

#### Scenario: Capped passes do not displace evidence
- **GIVEN** a competency at independent score 4 from three unseen level-4 items on two days
- **WHEN** six passing lesson checks at level 2 are recorded on it
- **THEN** the independent score is still 4

#### Scenario: Failures still regress
- **GIVEN** a competency at independent score 4
- **WHEN** enough failed items are recorded to leave fewer than three level-4 items in the window
- **THEN** the independent score drops below 4

### Requirement: Staleness follows the review schedule
A competency at 3 or above (in the family its track's gate uses) whose spaced-repetition review is overdue beyond a grace period SHALL be flagged stale. Staleness SHALL NOT change the score, and SHALL depend on the review schedule rather than on the age of the evidence.

#### Scenario: Long interval is not stale
- **GIVEN** a competency at score 4 on a 120-day review interval, last reviewed 90 days ago
- **WHEN** staleness is evaluated
- **THEN** the competency is not stale

### Requirement: Retention cap
The latest retention check or post-baseline assessment item in a mode family, at level `r`, SHALL cap that family's score at the greater of `r + 1` and the score derived from that family's later evidence alone. The cap SHALL apply only to the family of the item that set it. Baseline items SHALL NOT trigger this cap.

#### Scenario: Failed retention check
- **GIVEN** a competency at score 4
- **WHEN** a retention check is recorded at level 2
- **THEN** the score becomes at most 3 and the competency enters the review queue

#### Scenario: Recovery lifts the cap
- **GIVEN** a competency capped at 3 by a level-2 retention check
- **WHEN** three later hint-free independent level-4 items, one unseen, exist on two distinct days
- **THEN** the independent score is 4, without another retention check

#### Scenario: Earlier successes do not lift the cap
- **GIVEN** a competency capped at 3 by a level-2 retention check, with three level-4 items before the check still in the window
- **WHEN** scores are derived
- **THEN** the independent score is at most 3

#### Scenario: Cap stays in its family
- **WHEN** an ai-assisted retention check is recorded at level 1
- **THEN** the independent score is unchanged

#### Scenario: Baseline does not cap later progress
- **GIVEN** a baseline item at level 1 on a competency
- **WHEN** three later hint-free independent level-4 items, one unseen, exist on two distinct days
- **THEN** the independent score is 4

### Requirement: Consistent evaluation rules across skills
All skills SHALL evaluate with the same rubric anchors, caps, and evidence schema. Evaluation SHALL challenge weak reasoning and record specific gaps as weaknesses with supporting evidence.

#### Scenario: Weakness recorded with evidence
- **WHEN** an attempt reveals a specific gap
- **THEN** a weakness is opened or reinforced and references the evidence ID that shows it

#### Scenario: Weakness resolution requires evidence
- **WHEN** a weakness is marked resolved
- **THEN** the resolution references an independent passing evidence item later than the weakness's latest reinforcement
