---
schema: 1
track: databases
tier: A
competencies:
  - {id: db.sql-fundamentals-joins, title: "SQL fundamentals and joins", core: true, phase: 1, needs_db: true, prereqs: []}
  - {id: db.aggregation-cte-window, title: "Aggregation, CTEs and window functions", core: true, phase: 1, needs_db: true, prereqs: [db.sql-fundamentals-joins]}
  - {id: db.relational-modeling, title: "Relational modeling and normalization", core: false, phase: 1, prereqs: [db.sql-fundamentals-joins]}
  - {id: db.schema-design, title: "Schema design for a real domain", core: true, phase: 2, prereqs: [db.relational-modeling]}
  - {id: db.indexes-query-plans, title: "Indexes and query plans", core: true, phase: 2, needs_db: true, prereqs: [db.aggregation-cte-window]}
  - {id: db.transactions-isolation-mvcc, title: "Transactions, isolation and MVCC", core: true, phase: 2, needs_db: true, prereqs: [db.sql-fundamentals-joins]}
  - {id: db.locking-deadlocks, title: "Locking and deadlocks", core: false, phase: 2, needs_db: true, prereqs: [db.transactions-isolation-mvcc]}
  - {id: db.replication-partitioning-pooling, title: "Replication, partitioning and connection pooling", core: false, phase: 3, prereqs: [db.indexes-query-plans, db.transactions-isolation-mvcc]}
---

# SQL and database engineering

Catalog only. The outline, common pitfalls, interview angles and verified resources are added
just before the roadmap reaches this track (design D20). Until then this track is assessed from the
catalog above and taught only from verified sources.
