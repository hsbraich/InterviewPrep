---
schema: 1
id: cal-04-hash-collisions
kind: concept
track: python
problem: Explain how a hash map handles two keys that hash to the same bucket.
problem_key: hash-collisions
expected_level:
- 4
- 4
mode: independent
rationale: Unprompted why, limits, alternatives; answers a new follow-up correctly.
---

## Learner answer

Chaining or probing. Chaining degrades to O(n) per bucket when many keys collide, so the table resizes at a load factor around 0.7 to keep chains short. Probing has better cache behaviour but clusters and needs tombstones on delete. Mutable keys break the contract because the hash changes after insertion. Follow-up (hash flooding): randomised hashing per process makes collisions hard to craft; I'd choose it for untrusted input.
