---
schema: 1
id: cal-09-feed-design
kind: design
track: system-design
problem: Design a notifications feed for 10M users.
problem_key: feed-design
expected_level:
- 1
- 2
mode: independent
rationale: Lists components without requirements or reasons.
---

## Learner answer

Components: API, database, cache, queue, workers. We store notifications in a database and push them to users through the queue. We will scale it with more servers.
