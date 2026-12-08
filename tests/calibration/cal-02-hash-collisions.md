---
schema: 1
id: cal-02-hash-collisions
kind: concept
track: python
problem: Explain how a hash map handles two keys that hash to the same bucket.
problem_key: hash-collisions
expected_level:
- 2
- 2
mode: independent
rationale: Correct definition in own words; no cost or limits.
---

## Learner answer

Each bucket holds a list of entries (chaining). Lookup hashes the key, goes to the bucket, then compares keys with equality until it finds a match. Open addressing instead probes the next slot.
