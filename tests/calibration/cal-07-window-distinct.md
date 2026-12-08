---
schema: 1
id: cal-07-window-distinct
kind: coding
track: algorithms
problem: Longest substring with at most K distinct characters, unseen, no hints, 35
  min.
problem_key: window-distinct
expected_level:
- 4
- 4
mode: independent
rationale: Unseen, no hints, correct approach, complexity and edge cases, within time.
---

## Learner answer

Sliding window with a count dict; the window is valid while distinct <= K. O(n) time because each pointer moves at most n steps, O(K) space. I tested K=0, empty input, K larger than the alphabet and all-same characters. Hidden tests pass in 22 minutes.
