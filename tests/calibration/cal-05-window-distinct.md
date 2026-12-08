---
schema: 1
id: cal-05-window-distinct
kind: coding
track: algorithms
problem: Longest substring with at most K distinct characters, unseen, no hints, 35
  min.
problem_key: window-distinct
expected_level:
- 2
- 2
mode: independent
rationale: Brute force, complexity not analysed.
---

## Learner answer

I wrote a nested loop over all substrings and counted distinct characters with a set. It passes the visible tests but times out on long inputs. I did not state the complexity.
