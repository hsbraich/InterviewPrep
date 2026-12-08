---
schema: 1
track: system-design
tier: A
competencies:
  - {id: sd.requirements-estimation, title: "Requirements and capacity estimation", core: true, phase: 2, prereqs: []}
  - {id: sd.api-data-modeling, title: "API and data modeling", core: false, phase: 2, prereqs: [sd.requirements-estimation]}
  - {id: sd.high-level-architecture, title: "High-level architecture", core: true, phase: 2, prereqs: [sd.requirements-estimation]}
  - {id: sd.caching-messaging-patterns, title: "Caching and messaging patterns", core: false, phase: 2, prereqs: [sd.high-level-architecture]}
  - {id: sd.scaling-reliability, title: "Scaling, bottlenecks and reliability", core: true, phase: 3, prereqs: [sd.high-level-architecture]}
  - {id: sd.consistency-tradeoffs, title: "Consistency and operational trade-offs", core: false, phase: 3, prereqs: [sd.scaling-reliability]}
  - {id: sd.classic-systems, title: "Classic systems: rate limiter, job queue, notifications, cache", core: true, phase: 3, prereqs: [sd.scaling-reliability]}
  - {id: sd.defending-tradeoffs, title: "Defending a design under challenge", core: true, phase: 3, prereqs: [sd.classic-systems]}
---

# System design

Catalog only. The outline, common pitfalls, interview angles and verified resources are added
just before the roadmap reaches this track (design D20). Until then this track is assessed from the
catalog above and taught only from verified sources.
