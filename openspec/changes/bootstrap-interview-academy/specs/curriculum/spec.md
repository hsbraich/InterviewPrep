# Spec Delta

## Purpose

Defines the training tracks, the competency catalog that every score, schedule, and gate refers to, the provisional roadmap, and the external resource index.

## ADDED Requirements

### Requirement: Twelve tracks with a competency catalog
The curriculum SHALL define these tracks: Python, algorithms, databases, backend, distributed systems, system design, practical engineering, fintech, infrastructure, leadership/behavioral, pair programming, and AI-assisted coding. Each track SHALL have a catalog of competencies with a unique ID, title, core flag, roadmap phase, and prerequisites.

#### Scenario: Catalog covers every track
- **WHEN** the catalog is validated
- **THEN** all twelve tracks exist, each with at least one core competency, and every prerequisite references an existing ID

#### Scenario: Cyclic prerequisites rejected
- **WHEN** competency prerequisites form a cycle
- **THEN** validation fails and names the cycle

#### Scenario: Prerequisite from a later phase rejected
- **WHEN** a phase-1 competency lists a phase-2 competency as a prerequisite
- **THEN** validation fails and names both competencies

#### Scenario: Phase without core competencies rejected
- **WHEN** a roadmap phase has no core competency
- **THEN** validation fails and names the phase

### Requirement: Catalog changes preserve history
A competency ID referenced by any record SHALL NOT be deleted or renamed. It SHALL be retired instead, optionally naming a replacement. Closed records SHALL stay valid when they reference a retired ID. New evidence SHALL NOT use a retired ID. Scoring, scheduling and gates SHALL count evidence on a retired ID toward its replacement, following replacement chains, and SHALL never treat a retired competency as core, due or gated.

#### Scenario: Renamed competency keeps its evidence
- **GIVEN** closed records with evidence on `db.indexing`
- **WHEN** `db.indexing` is retired with replacement `db.indexes-and-plans`
- **THEN** validation passes, and the evidence counts toward the score of `db.indexes-and-plans`

#### Scenario: Retired without replacement
- **WHEN** a referenced competency is retired with no replacement
- **THEN** its evidence stays in history and counts toward no score

#### Scenario: Deleting a referenced ID rejected
- **WHEN** a competency ID referenced by a record is removed from the catalog
- **THEN** validation fails, names the ID and the referencing records, and says to retire it instead

#### Scenario: New evidence on a retired ID rejected
- **WHEN** an in-progress record holds evidence on a retired competency
- **THEN** validation fails and names the replacement, if there is one

#### Scenario: Replacement cycle rejected
- **WHEN** retirement replacements form a cycle or end at a retired ID
- **THEN** validation fails and names the chain

### Requirement: Track tiers reflect depth targets
Each track SHALL declare a tier. Core backend disciplines are tier A (lead-engineer depth). Infrastructure, pair programming, AI-assisted coding, and leadership are tier B (senior working fluency), so the infrastructure track stays proportionate.

#### Scenario: Infrastructure tier
- **WHEN** the infrastructure track is read
- **THEN** its tier is B

### Requirement: Infrastructure is taught and assessed as theory
The infrastructure track SHALL be taught and evaluated through conceptual and design work only: scenario questions, design choices, and explanation of supplied artifacts such as Terraform plans, Kubernetes manifests, pipelines or incident timelines, given as text. It SHALL NOT require a cloud account, Terraform, a Kubernetes cluster, or any local tooling beyond the academy's own. Its rubric anchors SHALL allow every level, so the track's gate is reachable without hands-on execution.

#### Scenario: Infrastructure exercise without tooling
- **WHEN** an infrastructure exercise is generated
- **THEN** its kind is conceptual or design, it runs no command, and it needs no cloud account or cluster

### Requirement: Provisional, adaptive roadmap
The roadmap SHALL describe three provisional phases matching the brief's day ranges as guidance only. Algorithms, practical engineering, and retention SHALL continue throughout, infrastructure SHALL be introduced progressively, and behavioral preparation SHALL become structured in the final phase.

#### Scenario: Behavioral emphasis in final phase
- **WHEN** the learner is in roadmap phase 3
- **THEN** behavioral activities receive higher recommendation weight than in phases 1–2

### Requirement: Incremental curriculum content
Track content (outline, pitfalls, interview angles, resources) SHALL be addable one track at a time without changing the catalog schema or any skill. A track without detailed content SHALL still be assessable from its catalog.

#### Scenario: Teaching a track without full content
- **WHEN** a competency's track file has only catalog data
- **THEN** Claude can still assess it, and it teaches only from verified sources

### Requirement: Resource index
`resources/` SHALL hold an index and per-track resource files. Each entry records title, URL, source type, version or date where relevant, and last verification date, and source types SHALL follow the priority order from the brief.

#### Scenario: Malformed resource entry
- **WHEN** a resource entry lacks a URL, source type, or verification date
- **THEN** validation reports it
