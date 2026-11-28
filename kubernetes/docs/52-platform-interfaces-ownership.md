# 52 · Platform interfaces and ownership: expose a supportable contract

**Problem → supported intent → observable outcomes and accountable operation** · About 45 minutes

[Previous: SLOs](51-slos.md) · [Learning journey](../README.md) · [Next: ServiceAccounts and authentication](53-serviceaccounts-authentication.md)

Canvas frame **52 · Platform interfaces — expose a supportable contract**

## 1 · The problem: every team learns every knob, while failures fall between teams

Each team copies a different `web` chart, chooses different defaults and must understand every Kubernetes detail. A failure crosses application, cluster and provider boundaries; everyone owns a fragment, while nobody owns restoring the user operation.

A platform can offer a smaller, supported interface for recurring team tasks. It translates useful intent into Kubernetes resources, makes constraints and outcomes visible, and assigns operational responsibility. The interface might be a template, library, CLI, portal or declarative API; a new custom resource is not a prerequisite. Kubernetes supplies APIs and automation mechanisms on which these choices can be built. [S1–S3]

**Analogy:** A delivery service accepts a destination and package requirements, then exposes tracking and a support path.

**Where it breaks:** Hiding the vehicle does not remove physical constraints. A platform abstraction still depends on Kubernetes, data systems and infrastructure, and must expose limits that affect its users.

**Web thread:** Let an application team express a supported service request, then follow it through validation, generated intent, controller progress, useful behavior and recovery ownership.

## The visual model

![A small service contract renders Deployment and Service intent; application, platform and provider responsibilities remain explicit, and rendered YAML alone does not prove service health.](../diagrams/markdown/52-platform-interfaces-ownership.png)

[Full-size diagram](../diagrams/markdown/52-platform-interfaces-ownership.png) · [Vector SVG](../diagrams/52-platform-interfaces-ownership.svg) · [Editable frame](../diagrams/52-platform-interfaces-ownership.excalidraw)

## 2 · Architecture fit: place an interface above existing control loops

The teaching path is:

```text
team intent → local validation/rendering → Deployment + Service
            → API acceptance → controller/runtime progress → useful service
```

Only the first rendering stage runs in this exercise. Real API acceptance, reconciliation and application behavior remain separate boundaries. Kubernetes API objects and their status expose parts of that progress; the platform still needs to connect them to a useful user-facing outcome. [S2]

A renderer produces declarations when invoked. A continuously running controller can instead watch input and attempt reconciliation. These have different lifecycle and failure behavior. Choose the simplest interface that supports the task and operating contract; continue with [CRDs](57-crds.md) and [controllers/operators](58-controllers-operators.md) for those mechanisms. [S3]

## 3 · Mechanism: narrow and version the supported input

The [course input](../labs/45-52-staff/workload-contract.example.yaml) is plain YAML for a local function, **not a Kubernetes resource or installed CRD**. It carries a contract version, service/namespace, owner, image digest, replicas, CPU/memory requests and an SLO reference.

The local validator accepts exactly the supported fields. In version `v1`, replicas must be 2–6, CPU 100–2000m and memory 64–4096 MiB. Names follow the exercise's restricted syntax, and the image must have a SHA-256 digest reference. These are course design choices, not Kubernetes defaults or a recommended universal product interface.

The renderer emits a Deployment and Service with matching stable selectors. Owner is metadata rather than the Deployment's immutable selector: transferring support ownership should not redefine the workload's identity. The SLO reference becomes an annotation; this does not install measurement or enforce an SLO.

The digest is synthetic at `registry.example.invalid`; the image cannot be pulled. The output also omits production health, security and data policies. It illustrates interface behavior and is not a ready-to-run service or complete production template.

Version the input contract and its behavioral defaults. If a later platform release changes generated behavior, review existing inputs, migration, compatibility and rollback implications. A stable field name can still acquire incompatible semantics, just as [API migration](47-upgrades-api-compatibility.md) taught.

## 4 · Expose outcomes that teams can act on

A useful platform distinguishes:

| State | What it establishes | What it does not establish |
| --- | --- | --- |
| Input validated | Fits supported local schema and rules | Artifact existence or API acceptance |
| YAML rendered | Resources were generated | Successful admission or controller action |
| API accepted | Server accepted the request under current rules | Ready capacity or useful application behavior |
| Workload ready | Chosen readiness conditions hold | Every business journey, data recovery or SLO |
| User journey verified | Chosen operation worked at a measured boundary | Every future request or failure scenario |

Expose the rejected field, applicable limit, next action and responsible support route. For accepted work, retain provenance and correlate team intent to resources and observations. Keep one authoritative writer per managed field; revisit [CI/CD](43-cicd-integration.md) and [GitOps](44-gitops.md) before letting manual edits and automation compete. Declarative field ownership and observed application health solve different problems. [S4]

An escape path should define what changes when a team leaves the supported path: who maintains custom behavior, how upgrades work and which guarantees remain. “Any Kubernetes option” is difficult to support as a small product contract.

## 5 · Ownership: define who restores the operation

The following is an **original course responsibility model** to adapt, not a Kubernetes-defined organization chart.

| Capability or incident | Primary responsibility in this example | Required handoff |
| --- | --- | --- |
| Business behavior, correctness and application data recovery | Application team | Platform helps identify infrastructure constraints |
| Supported interface, rendering/reconciliation and platform add-ons | Platform team | Application supplies workload evidence; provider handles contracted infrastructure faults |
| Managed infrastructure capability | Infrastructure provider within its agreement | Platform verifies impact, escalates and validates recovery |
| Cross-layer service incident | Named service incident lead | Coordinates application, platform and provider until the user journey recovers |

Assign a primary responder, escalation contact and recovery acceptance check before an incident. Provider responsibility for a component does not establish end-to-end service recovery. A successful restore command needs application validation and a declared owner, as [disaster recovery](46-backup-disaster-recovery.md) showed.

Measure the platform as a product: task completion, lead time, adoption, support effort, reliability and cost. The best abstraction depends on team needs and evidence; reducing visible YAML alone does not prove a useful platform. User-centered objectives provide an outcome lens. [S5]

## 6 · Lab: inspect a small supported contract

```bash
python3 scripts/verify-staff-lessons.py --section platform
python3 scripts/verify-staff-lessons.py --render-contract
```

The first checks matching selectors and rejection of an unsupported version, unknown knob, mutable tag and CPU outside the teaching budget. The second prints generated YAML locally. Neither contacts a cluster.

Use the [design worksheet](../labs/45-52-staff/design-review.md) to describe what happens after rendering fails, API admission rejects a request, or the application remains unhealthy. Give each case an actionable next step and accountable owner.

## 7 · Tradeoffs and remaining problems

| Choice | Tradeoff | Related approach |
| --- | --- | --- |
| Narrow supported contract | Some workloads do not fit | Explicit alternatives and owned escape path |
| Hide infrastructure detail | Can obscure diagnosis | Resource links, provenance and useful status |
| Expose every knob | Support/compatibility surface expands | Start with recurring tasks and measured needs |
| Centralize operation | Can create queues and unclear handoffs | Self-service within limits and named escalation |
| Add a custom controller | Continuous reconciliation adds lifecycle complexity | Begin with a renderer where sufficient; extension lessons later |

## 8 · Predict before checking

1. Does validated input prove the referenced image exists?
2. Does rendered YAML prove `web` is healthy or recoverable?
3. Should changing the support owner change the workload selector?
4. Does creating a CRD settle the platform's operating ownership?

<details>
<summary>Check your reasoning</summary>

1. No. This local contract only checks the supported reference format.
2. No. Admission, execution, user behavior and recovery need separate evidence.
3. No in this design; owner is metadata, separate from stable identity.
4. No. Implementation mechanism and operating responsibility are different decisions.

</details>

## Evidence and limits

Local rendering, selector checks and four rejection cases passed on **28 November 2026**. No custom API, controller, admission policy, deployable image, application readiness or recovery was tested. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Kubernetes overview](https://kubernetes.io/docs/concepts/overview/) — platform capabilities and scope.
- **[S2]** [The Kubernetes API](https://kubernetes.io/docs/concepts/overview/kubernetes-api/) — declarative resources and API interaction.
- **[S3]** [Extending Kubernetes](https://kubernetes.io/docs/concepts/extend-kubernetes/) — extension mechanisms and integration choices.
- **[S4]** [Declarative object management](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/) — configuration and managing declared intent.
- **[S5]** [Google SRE Workbook: Implementing SLOs](https://sre.google/workbook/implementing-slos/) — user outcomes, stakeholders and reliability policy.

The interface, validator limits and ownership model are course examples grounded in these mechanisms, not prescribed Kubernetes behavior.

**Next:** [ServiceAccounts and authentication](53-serviceaccounts-authentication.md) — begin security and extension by identifying the caller whose permissions and behavior the platform must control.
