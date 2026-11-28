# Security and extension design review worksheet

[Lab index](README.md) · [Staff design worksheet](../45-52-staff/design-review.md) · [Recovery worksheet](../45-52-staff/recovery-plan.md)

Use one `web` operation or a real service. Record a decision, owner and evidence for every required boundary. Mark untested claims and unknowns explicitly. This worksheet does not install access controls or approve a production change.

## 1 · Workload identity and credentials

- Actor, namespace, ServiceAccount and reason for a distinct identity: **fill in**.
- Human versus workload identity sources and trusted authenticators: **fill in**.
- Credential producer, recipient/audience, expected lifetime and rotation/reload path: **fill in**.
- Whether automatic API credential mounting is required: **fill in**.
- Other explicit projections, external identity trust and credential sources: **fill in**.
- Evidence for authentication, expiry/rotation and relevant revocation behavior: **fill in**.

Keep credentials out of this worksheet. Record references and owners, not bearer tokens.

## 2 · Effective API permissions

| Subject | API group / resource / subresource | Verb / object name / target scope | Binding path | Owner / evidence |
| --- | --- | --- | --- | --- |
| Application | Fill in | Fill in | Fill in | Fill in |
| Delivery automation | Fill in | Fill in | Fill in | Fill in |
| Controller/operator | Fill in | Fill in | Fill in | Fill in |
| Human support | Fill in | Fill in | Fill in | Fill in |

Review every applicable grant, including group and cluster-wide bindings. Identify workload-creation, Secret access, `bind`, `escalate`, `impersonate` and similar indirect privilege paths. Explain which checks are authentication, authorization or admission; `auth can-i` is not a token test.

## 3 · Execution boundary

- Threat/failure model and trust between tenants: **fill in**.
- Supported PSS profile/version and OS/runtime: **fill in**.
- Workload/container security settings, writable paths and image/user compatibility: **fill in**.
- Coverage of ordinary, init and ephemeral containers and host-level fields: **fill in**.
- Policy modes, exemptions, owners and review date: **fill in**.
- Evidence from admission and actual runtime separately: **fill in**.
- Required network, data and stronger runtime isolation controls: **fill in**.

Predict a Deployment accepted while its Pods are rejected. Name the observation that exposes that failure and the team responsible for repair.

## 4 · Admission operating contract

| Rule | Scope / operations / versions | Definition and binding | Action | Evaluation/call error behavior | Owner / recovery |
| --- | --- | --- | --- | --- | --- |
| Fill in | Fill in | Fill in | Fill in | Fill in | Fill in |

State whether a built-in mechanism, schema, CEL policy or webhook is needed. Record latency budget, timeouts, dependencies, mutator idempotency and coverage under version changes. Explain false validation versus evaluation error. Test the recovery path for a broken webhook without assuming broad bypass is safe.

Existing objects, read requests, generated children and eventual runtime behavior may have different coverage. Document those limits.

## 5 · Custom API decision

- Why a renderer/template or existing resource is insufficient: **fill in**.
- Group/kind/resource, instance scope, names and resource identity: **fill in**.
- Required fields, types, bounds, defaults and unknown-field behavior: **fill in**.
- Spec/status separation, status writer grants and condition meanings: **fill in**.
- Served/storage versions, conversion and stored-data migration: **fill in**.
- Backup/restore, uninstall and CRD deletion consequences: **fill in**.
- API compatibility and support owner: **fill in**.

Define what accepted, observed generation, Ready, Failed and Unknown mean in this API. A schema needs both input and lifecycle semantics.

## 6 · Reconciliation and external effects

| Scenario | Expected action | Durable identity / ownership | Retry or repair path | Acceptance evidence |
| --- | --- | --- | --- | --- |
| Duplicate trigger | Fill in | Fill in | Fill in | Fill in |
| Crash before external call | Fill in | Fill in | Fill in | Fill in |
| External success, response lost | Fill in | Fill in | Fill in | Fill in |
| Stale cache / update conflict | Fill in | Fill in | Fill in | Fill in |
| Child drift / another writer | Fill in | Fill in | Fill in | Fill in |
| Parent deleted / cleanup failing | Fill in | Fill in | Fill in | Fill in |
| Controller unavailable during uninstall | Fill in | Fill in | Fill in | Fill in |

State which resources/fields the controller owns, how it detects foreign ownership, how partial progress is recorded and which external API actually supports the chosen idempotency/discovery strategy. Specify finalizer persistence before protected effects, cleanup success criteria and reviewed manual recovery responsibilities.

## 7 · Operator ownership and useful service

Name the primary responder, escalation path and acceptance check for API compatibility, blocked admission, reconciler failure, external orphan, data restore and failed user requests. Include the operator's own upgrade, least-privilege access, deployment availability, retry limits, metrics and SLOs.

A leader-election mechanism is not an exactly-once external transaction. A successful reconciliation is not automatically readiness or recoverability. List the application-specific invariants and real failure drills needed to support the claimed contract.

## Review result

Supported behavior and assumptions: **fill in**.

Verified evidence: **fill in**.

Unknowns / explicitly unrun checks: **fill in**.

Next concrete validation, responsible owner and environment: **fill in**.
