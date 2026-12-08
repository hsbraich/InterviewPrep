---
schema: 1
id: cal-06-window-distinct
kind: coding
track: algorithms
problem: Longest substring with at most K distinct characters, unseen, hint given.
problem_key: window-distinct
expected_level:
- 3
- 3
mode: guided
rationale: 'Working after structure hint; edge cases missed. (Hint taken: guided.)'
---

## Learner answer

After a nudge about moving pointers I used a sliding window with a dict of counts, shrinking from the left while distinct > K. O(n) time, O(K) space. I forgot K=0 and the empty string until the tests failed.
