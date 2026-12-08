---
schema: 1
track: fintech
tier: A
competencies:
  - {id: fin.payment-lifecycle, title: "Payment lifecycle: authorization, capture, refunds", core: true, phase: 3, prereqs: []}
  - {id: fin.ledgers-double-entry, title: "Ledgers and double-entry accounting", core: true, phase: 3, prereqs: []}
  - {id: fin.money-precision-currency, title: "Money precision and currencies", core: true, phase: 3, prereqs: []}
  - {id: fin.idempotency-duplicate-prevention, title: "Idempotency and duplicate prevention", core: true, phase: 3, prereqs: []}
  - {id: fin.reconciliation-event-processing, title: "Reconciliation and event processing", core: true, phase: 3, prereqs: [fin.ledgers-double-entry]}
  - {id: fin.reversals-failure-recovery, title: "Reversals and failure recovery", core: false, phase: 3, prereqs: [fin.payment-lifecycle]}
  - {id: fin.auditability-fraud, title: "Auditability and fraud considerations", core: false, phase: 3, prereqs: [fin.ledgers-double-entry]}
---

# Fintech engineering

Catalog only. The outline, common pitfalls, interview angles and verified resources are added
just before the roadmap reaches this track (design D20). Until then this track is assessed from the
catalog above and taught only from verified sources.
