# Staff engineering design review worksheet

[Lab index](README.md) · [Recovery plan](recovery-plan.md) · [Learning journey](../../README.md)

Use the recurring `web` service or replace it with a real service. The examples below are prompts, not claims about an existing platform. Each answer needs an owner and evidence, or an explicit unknown.

## 1 · The user outcome and failure model

- Service, user journey and accountable service owner: **fill in**.
- SLI population, good-event rule, observation boundary, exclusions and window: **fill in**.
- Target, rationale, low-traffic/missing-data policy and segmented views: **fill in**.
- Declared event to survive: **fill in** (for example, one Node or one zone loss).
- Immediate degraded capacity and maximum time to useful recovery: **fill in**.
- Events outside this promise and their recovery path: **fill in**.

Draw the request/dependency path. Mark Node, zone and region boundaries, plus shared DNS, data, credentials, entry points and delivery systems. Do not count a copy as independent until its required dependencies survive the declared event.

## 2 · Control plane and shared state

| Review item | Decision / owner / evidence |
| --- | --- |
| API endpoint availability and routing | Fill in |
| etcd configured voting members and majority | Fill in |
| Voter placement under the declared failure | Fill in |
| Disk/network latency and store-capacity monitoring | Fill in |
| Behavior while coordination is unavailable | Fill in |
| Recovery trigger, authorized operator and tested runbook | Fill in |

For a five-voter topology, draw a 3+2 split and a 2+2+1 split. Identify which communicating group, if any, has the majority. Explain why a successful cached read does not by itself demonstrate write availability.

## 3 · Change and API compatibility

Inventory Kubernetes components, clients, add-ons, CNI/CSI, operators, admission integrations, charts/renderers and active API consumers. For each, record current version, supported target, owner, removed APIs and semantic migrations.

- Supported distribution/provider upgrade sequence and temporary skew: **fill in**.
- Target rehearsal includes networking, storage, scheduling, reconciliation and useful requests: **fill in**.
- PDB empty-selector behavior and other non-string migrations reviewed: **fill in**.
- Rollback/recovery boundary for platform, application and data: **fill in**.
- Evidence not covered by a repository scan: **fill in**.

## 4 · Placement, capacity and price

| Scenario | Usable resource shapes / placement | Data and dependencies | Time to useful capacity | Owner / evidence |
| --- | --- | --- | --- | --- |
| Ordinary demand | Fill in | Fill in | Fill in | Fill in |
| Rollout surge and termination overlap | Fill in | Fill in | Fill in | Fill in |
| Declared failure | Fill in | Fill in | Fill in | Fill in |
| Failure during change | Fill in | Fill in | Fill in | Fill in |

Check hard/soft spread, eligible domains, affinities, taints, per-Node resource fit, Pod/IP limits and storage topology. Distinguish theoretical aggregate capacity from a feasible placement and measured service throughput. State whether reserve is already ready or depends on provisioning delay/supply.

Record pricing period, rates, asset charges, storage/network, shared overhead, intentional reserve, allocation policy and useful-output denominator. Label modeled values and actual invoice/usage evidence separately.

## 5 · Tenant and platform contract

- Tenant definition, trust level and allowed API scope: **fill in**.
- Namespaced/virtual-control-plane/separate-cluster choice and why: **fill in**.
- Required access, network, runtime and data isolation; enforcement evidence or unknown: **fill in**.
- Request/object quotas, defaults and rollout/recovery headroom: **fill in**.
- Shared control-plane, worker, extension, telemetry and provider failure paths: **fill in**.
- Supported interface version, defaults, limits, rejection behavior and escape path: **fill in**.
- Authoritative owner of each managed field and drift policy: **fill in**.
- How users distinguish accepted intent, controller progress and useful operation: **fill in**.

Security mechanism implementation is deferred in the course. Record required controls without implying they exist.

## 6 · Ownership and operating decisions

| Failure or decision | Primary responder | Escalation / handoff | Acceptance evidence |
| --- | --- | --- | --- |
| Input rejected / render failed | Fill in | Fill in | Fill in |
| Admission accepted but Pods Pending | Fill in | Fill in | Fill in |
| Ready Pods but failing user operation | Fill in | Fill in | Fill in |
| API unavailable / quorum lost | Fill in | Fill in | Fill in |
| Restore completed but data invariants fail | Fill in | Fill in | Fill in |
| Fast SLO budget burn / release hold | Fill in | Fill in | Fill in |
| Provider fault crossing service boundaries | Fill in | Fill in | Fill in |

Name the incident lead for cross-layer recovery. Test alert evaluation, delivery and responder action independently. Record who can accept a policy exception and when it expires.

## Review decision

Supported guarantee: **fill in**.

Evidence that supports it: **fill in**.

Unknowns / unmet prerequisites / explicit limits: **fill in**.

Next drill, owner, environment and acceptance check: **fill in**.

Keep the guarantee conditional on the assumptions actually verified. An unfilled worksheet is not an approved architecture.
