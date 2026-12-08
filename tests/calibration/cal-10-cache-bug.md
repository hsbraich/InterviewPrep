---
schema: 1
id: cal-10-cache-bug
kind: debugging
track: practical-engineering
problem: A cache returns stale totals under concurrent updates; unseen, no hints.
problem_key: cache-bug
expected_level:
- 4
- 4
mode: independent
rationale: Hypotheses tested, root cause, fix, regression test, explanation.
---

## Learner answer

I reproduced it with two threads, logged the read-modify-write order, formed the hypothesis that the check-then-set is not atomic, confirmed it by adding a lock in a test, fixed the root cause with an atomic update, added a regression test that fails before the fix, and explained why it only appeared under load.
