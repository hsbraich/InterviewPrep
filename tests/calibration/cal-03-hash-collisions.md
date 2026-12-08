---
schema: 1
id: cal-03-hash-collisions
kind: concept
track: python
problem: Explain how a hash map handles two keys that hash to the same bucket.
problem_key: hash-collisions
expected_level:
- 3
- 3
mode: independent
rationale: Correct with one worked example; trade-offs only when prompted.
---

## Learner answer

Chaining: a bucket holds several entries and lookup compares keys with equality. Example: keys 'a' and 'q' land in bucket 3, both stored there. Average lookup is O(1) while the load factor stays low. When prompted: resizing rehashes everything, and I did not think about adversarial keys.
