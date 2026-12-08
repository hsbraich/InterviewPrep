---
schema: 1
id: cal-08-late-orders-sql
kind: sql
track: databases
problem: Orders per customer for the last 30 days, including customers with none,
  unseen, no hints.
problem_key: late-orders-sql
expected_level:
- 2
- 2
mode: independent
rationale: Correct join and grouping on a familiar schema; wrong on NULL/zero rows.
---

## Learner answer

I used an inner join between customers and orders with a WHERE on the date and GROUP BY customer. It returns only customers who ordered. I think that is what was asked.
