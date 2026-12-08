---
schema: 1
track: distributed-systems
tier: A
competencies:
  - {id: ds.networking-latency, title: "Networking, latency and throughput", core: false, phase: 2, prereqs: []}
  - {id: ds.consistency-cap, title: "Consistency, availability and CAP", core: true, phase: 2, prereqs: [ds.networking-latency]}
  - {id: ds.replication-sharding, title: "Replication, sharding and partitioning", core: true, phase: 2, prereqs: [ds.consistency-cap]}
  - {id: ds.caching, title: "Caching strategies", core: false, phase: 2, prereqs: [ds.consistency-cap]}
  - {id: ds.queues-delivery-semantics, title: "Queues, Kafka and delivery semantics", core: true, phase: 2, prereqs: [ds.networking-latency]}
  - {id: ds.idempotent-consumers-retries, title: "Idempotent consumers and retries", core: false, phase: 3, prereqs: [ds.queues-delivery-semantics]}
  - {id: ds.distributed-transactions-sagas, title: "Distributed transactions and sagas", core: true, phase: 3, prereqs: [ds.replication-sharding, ds.queues-delivery-semantics]}
  - {id: ds.resilience-patterns, title: "Timeouts, circuit breakers and recovery", core: true, phase: 3, prereqs: [ds.idempotent-consumers-retries]}
  - {id: ds.coordination-locks, title: "Distributed locks and coordination", core: false, phase: 3, prereqs: [ds.consistency-cap]}
---

# Distributed systems

Catalog only. The outline, common pitfalls, interview angles and verified resources are added
just before the roadmap reaches this track (design D20). Until then this track is assessed from the
catalog above and taught only from verified sources.
