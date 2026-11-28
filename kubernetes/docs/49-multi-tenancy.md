# 49 · Multi-tenancy: choose the sharing boundary

**Problem → explicit tenant contract → composed boundaries** · About 40 minutes

[Previous: failure-domain design](48-failure-domain-design.md) · [Learning journey](../README.md) · [Next: capacity and cost](50-capacity-cost.md)

Canvas frame **49 · Multi-tenancy — choose the sharing boundary**

## 1 · The problem: sharing efficiency also shares failure paths

Several teams want to run `web` services on one platform. Sharing can improve utilization and reduce duplicated operations. But one team may exhaust resource budgets, flood the API, change cluster-wide behavior, or depend on an upgrade cadence that another team cannot accept. Different customers can also require different trust and recovery boundaries. [S1]

The existing namespace lesson gave names a scope. Multi-tenancy asks a broader question: **which capabilities, contention and failures are tenants allowed to share?** The answer determines the combination of resource scope, access controls, network/runtime isolation, budgets and infrastructure separation.

**Analogy:** Tenants share an apartment building but have separate apartments and usage agreements.

**Where it breaks:** An apartment number does not install locks, meter every shared utility or isolate the building's water supply. A namespace name likewise supplies neither a complete trust boundary nor guaranteed worker capacity.

**Web thread:** Compare tenant A's `web` with tenant B's workloads across the API, worker Nodes, networking, storage, telemetry and support path.

## The visual model

![Namespaces, virtual control planes and separate clusters offer different sharing boundaries; a CPU quota bounds admission accounting but does not reserve physical capacity.](../diagrams/markdown/49-multi-tenancy.png)

[Full-size diagram](../diagrams/markdown/49-multi-tenancy.png) · [Vector SVG](../diagrams/49-multi-tenancy.svg) · [Editable frame](../diagrams/49-multi-tenancy.excalidraw)

## 2 · Architecture fit: define a tenant before choosing an object

A tenant might be an internal team, a customer, an environment or a group of workloads with a common operating contract. Kubernetes does not supply a universal tenant object whose creation resolves every boundary. The official multi-tenancy guide discusses different sharing and isolation models. [S1]

Write down trust level, permitted API scope, data separation, contention tolerance, upgrade policy, recovery objectives and accountable owners. Two friendly teams sharing a release cadence present a different problem from mutually untrusted customers needing independent lifecycle control.

Continue with [ServiceAccounts/authentication](53-serviceaccounts-authentication.md), [RBAC](54-rbac.md), [Pod security](55-pod-security.md) and [admission](56-admission-policy.md) for the relevant mechanisms. Here they remain requirements of the chosen design. Naming a control does not establish that it has been implemented or verified.

## 3 · Mechanism: choose the boundary at each layer

| Approach | What it separates | What remains to review |
| --- | --- | --- |
| Namespaces in a shared cluster | Scope for namespaced objects and policy attachment | Cluster-scoped resources, API contention, worker/runtime and dependency sharing |
| Virtual control planes | Tenant-facing control-plane/API state to the extent the implementation supports | Host-cluster integration, shared workers, network/storage and runtime isolation |
| Separate clusters | Kubernetes control-plane and cluster lifecycle boundaries | Shared provider accounts, network/data services, fleet tooling and operational ownership |

A virtual control plane does not by itself isolate the underlying worker execution. Dedicated Nodes can reduce some workload contention but do not create an independent shared API server. Separate clusters reduce some shared failure paths while increasing fleet overhead; external dependencies can still correlate their failures. Review the actual implementation and threat/failure model. [S1]

For a shared cluster, assemble controls according to their jobs: resource scope, authorized actions, allowed traffic, execution isolation, quota admission and default budgets. A quota does not substitute for access or network policy, and an access rule does not reserve CPU.

## 4 · Quota is admission accounting, not a physical reservation

A ResourceQuota limits aggregate use of specified resources within a namespace. The [example](../labs/45-52-staff/tenant-budget.example.yaml) includes CPU/memory request budgets, a Pod count and a PVC count. A LimitRange supplies container defaults in this example; it can also define constraints. Their effects apply at admission according to their configured rules. [S2, S3]

For the CPU-only exercise, tenant A has a **2000m request quota**, and each new Pod requests **400m**. Five admissions consume the entire CPU request budget. A sixth would exceed it in the model.

That budget does not make 2000m of otherwise occupied worker capacity available. A quota-compliant Pod can remain Pending. Runtime use can also differ from requests, and a CPU request quota does not cap every storage, network or provider cost. Other quota dimensions may reject a real request earlier than this simplified calculation. [S2]

Defaults matter: an omitted request may receive a LimitRange default before accounting. Review the final admitted resource requirements instead of assuming the source YAML is the complete budget.

## 5 · Lab: separate budget checks from isolation claims

```bash
python3 scripts/verify-staff-lessons.py --section tenancy
```

The script reads the quota/default fixture, then checks five accepted 400m accounting steps and a rejected sixth against 2000m. It does not run API admission, create tenant namespaces, install access rules or test tenant isolation.

Use the [design worksheet](../labs/45-52-staff/design-review.md) to choose a tenant and one sharing model. Name an owner for every shared failure path, then ask which requirement forces stronger separation. Avoid starting with “one namespace per tenant” before defining what a tenant needs.

## 6 · Tradeoffs and staff-level decisions

| Choice | Cost or limitation | Related mitigation |
| --- | --- | --- |
| Share control plane and workers | Contention and larger shared failure scope | Budgets, isolation controls, measured saturation and stronger boundaries where needed |
| Tight quota | Can block legitimate recovery or rollout surge | Include change/failure headroom and a clear adjustment process |
| Dedicated Nodes | Extra idle cost; shared control plane remains | Separate control-plane lifecycle when that is the requirement |
| Separate clusters | Fleet operations, duplicated capacity and policy drift | Standardized lifecycle and explicitly owned shared services |
| Central platform operation | Shared failures need cross-team response | Primary responders and tested escalation paths |

The staff-level deliverable is an explicit contract with evidence. Include what tenants can change, the recovery blast radius, resource fairness, lifecycle ownership and which guarantees are outside the platform's control.

## 7 · Predict before checking

1. Does creating `tenant-a` establish complete isolation?
2. Can the sixth 400m request fit the example CPU quota?
3. If quota allows a Pod, is worker capacity guaranteed?
4. Do virtual control planes automatically isolate worker runtimes?

<details>
<summary>Check your reasoning</summary>

1. No. Scope, access, execution and dependency boundaries need separate controls.
2. No; the five earlier requests already account for 2000m.
3. No. Scheduling feasibility is a separate question.
4. No. Inspect their worker and host-cluster integration model.

</details>

## Evidence and limits

The CPU accounting and fixture checks passed offline on **28 November 2026**. No real quota admission, access policy, network/runtime isolation or hostile-tenant experiment was performed. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Multi-tenancy](https://kubernetes.io/docs/concepts/security/multi-tenancy/) — sharing models and control-plane/data-plane isolation considerations.
- **[S2]** [Resource quotas](https://kubernetes.io/docs/concepts/policy/resource-quotas/) — namespaced accounting, resource dimensions and limitations.
- **[S3]** [LimitRange](https://kubernetes.io/docs/concepts/policy/limit-range/) — defaults and resource constraints.

**Next:** [Capacity and cost](50-capacity-cost.md) — price a feasible operating policy, including change and failure headroom.
