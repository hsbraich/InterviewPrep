---
schema: 1
track: backend
tier: A
competencies:
  - {id: be.http-fundamentals, title: "HTTP fundamentals", core: true, phase: 1, prereqs: []}
  - {id: be.rest-api-design, title: "REST API design and contracts", core: true, phase: 1, prereqs: [be.http-fundamentals]}
  - {id: be.validation-errors, title: "Validation and error handling", core: false, phase: 1, prereqs: [be.rest-api-design]}
  - {id: be.authn-authz, title: "Authentication and authorization", core: true, phase: 2, prereqs: [be.http-fundamentals]}
  - {id: be.idempotency-pagination-versioning, title: "Idempotency, pagination and versioning", core: true, phase: 2, prereqs: [be.rest-api-design]}
  - {id: be.service-testing, title: "Testing services", core: false, phase: 2, prereqs: [be.validation-errors]}
  - {id: be.rate-limiting-security, title: "Rate limiting and security basics", core: false, phase: 2, prereqs: [be.authn-authz]}
  - {id: be.observability-configuration, title: "Observability and configuration", core: false, phase: 2, prereqs: [be.validation-errors]}
  - {id: be.service-implementation, title: "Building a reliable service end to end", core: true, phase: 2, prereqs: [be.validation-errors, be.idempotency-pagination-versioning]}
---

# Backend and API engineering

Catalog only. The outline, common pitfalls, interview angles and verified resources are added
just before the roadmap reaches this track (design D20). Until then this track is assessed from the
catalog above and taught only from verified sources.
