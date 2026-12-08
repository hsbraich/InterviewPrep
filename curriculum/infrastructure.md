---
schema: 1
track: infrastructure
tier: B
competencies:
  - {id: infra.containers-docker, title: "Containers and Docker", core: false, phase: 2, prereqs: []}
  - {id: infra.aws-core-services, title: "AWS core services (compute, storage, data)", core: true, phase: 2, prereqs: []}
  - {id: infra.messaging-iam-aws, title: "SQS, SNS, Lambda and IAM boundaries", core: false, phase: 3, prereqs: [infra.aws-core-services]}
  - {id: infra.kubernetes-fundamentals, title: "Kubernetes fundamentals", core: false, phase: 3, prereqs: [infra.containers-docker]}
  - {id: infra.iac-terraform-concepts, title: "Infrastructure as code concepts", core: false, phase: 3, prereqs: [infra.aws-core-services]}
  - {id: infra.cicd-deployment-strategies, title: "CI/CD and deployment strategies", core: true, phase: 3, prereqs: [infra.containers-docker]}
  - {id: infra.observability-operations, title: "Logs, metrics, traces and alerts", core: true, phase: 3, prereqs: []}
  - {id: infra.incident-response, title: "Production operations and incident response", core: false, phase: 3, prereqs: [infra.observability-operations]}
---

# Infrastructure and cloud (theory)

Catalog only. The outline, common pitfalls, interview angles and verified resources are added
just before the roadmap reaches this track (design D20). Until then this track is assessed from the
catalog above and taught only from verified sources.
