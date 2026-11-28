# 58 · Custom controllers and operators: reconcile domain intent

**Problem → repeatable reconciliation → an owned application lifecycle** · About 55 minutes

[Previous: CRDs](57-crds.md) · [Learning journey](../README.md)

Canvas frame **58 · Controllers and operators — reconcile domain intent**

## 1 · The problem: accepted intent needs an implementation

A WebApp object is stored successfully, but no `web` workload appears. The new type's schema defines acceptable input; it has not supplied code that creates a Deployment, notices drift or handles deletion.

A custom controller repeatedly observes current state and acts to move it toward desired state. An operator applies domain-specific knowledge to application operation through this pattern, often using custom resources. Installing a generic loop does not automatically supply safe upgrades, backup consistency or failover logic. [S1, S2]

**Analogy:** A caretaker repeatedly checks the desired building state and performs the maintenance needed to approach it.

**Where it breaks:** A controller can crash between actions, observe stale data and race with other actors. It needs a recovery protocol, not an assumption that each instruction executes once.

**Web thread:** A course WebApp controller manages a Deployment and Service. A richer database operator might also manage data-safe backup, restore and upgrades; those require additional domain guarantees.

## The visual model

![A controller observes current WebApp and children, acts within ownership and reports observations; finalizers coordinate cleanup and operators add domain-specific lifecycle behavior.](../diagrams/markdown/58-controllers-operators.png)

[Full-size diagram](../diagrams/markdown/58-controllers-operators.png) · [Vector SVG](../diagrams/58-controllers-operators.svg) · [Editable frame](../diagrams/58-controllers-operators.excalidraw)

## 2 · Architecture fit: a controller is an API client

Controllers commonly watch relevant resources, enqueue keys and reconcile the current desired/observed state for each key. Watches and queues are triggers for work, not an exactly-once business command log. The official sample controller demonstrates Kubernetes client/informer/queue patterns; the course's smaller in-memory model does not implement that infrastructure. [S1, S5]

A controller can run as an ordinary Deployment on worker Nodes. Its ServiceAccount, RBAC, Pod security and admission dependencies all affect its ability to operate. Revisit [53](53-serviceaccounts-authentication.md) through [56](56-admission-policy.md): creating a CRD does not bypass those controls. [S2]

| Boundary | Question |
| --- | --- |
| Parent intent | Which resource and generation are being reconciled? |
| Owned children | Which fields/resources may this controller change? |
| External system | How can it discover or safely repeat a partially completed action? |
| Status | What was observed, for which desired generation, and with what confidence? |
| Deletion | Which cleanup must finish before the parent's final removal? |

## 3 · Mechanism: make convergence repeatable

A useful loop reads current state, handles deletion when applicable, ensures required managed resources, reports observations and retries when more work is needed. It must tolerate repeated invocation and partial completion. [S1, S5]

In a real API implementation, resource versions and optimistic concurrency require handling conflicts by re-reading current state. Informer caches may lag. A read followed by a write is not an atomic transaction across several Kubernetes objects or an external provider. Leader coordination can limit active actors in a deployment, but it does not by itself make every external effect exactly once.

The course model shows this sequence:

1. Add the controller's cleanup finalizer before ensuring an external allocation.
2. Use the parent's stable UID as the model provider's idempotency key.
3. Ensure one modeled Deployment and Service with the expected owner.
4. Reconcile child drift and later desired generations.
5. Report processed generation and **unknown** readiness while no runtime readiness has been observed.

A real implementation must persist its finalizer before beginning the protected external effect, and the external provider must support a suitable idempotency/discovery strategy. A Python set keyed by UID demonstrates that idea; it does not prove a real provider's guarantees.

## 4 · Ownership is a control boundary

Owner references relate dependent API objects to owners and support garbage collection. They do not grant API permission or make an arbitrary external resource recoverable. Namespaced owner/dependent scope rules also constrain valid relationships. [S4]

For an existing child with a different owner UID, the course loop reports a conflict rather than silently adopting it. In practice, define adoption, naming collisions and managed-field ownership explicitly. Changing a child that Helm, GitOps or another controller also owns can create an endless reconciliation fight. Revisit [44](44-gitops.md) and [52](52-platform-interfaces-ownership.md).

Our tiny loop can update one child before discovering a conflict on another. That is deliberate evidence of the missing multi-object transaction: error handling and subsequent reconciliation must account for partial progress. Production code needs explicit status/retry handling for each such boundary.

## 5 · Finalizers are a protocol, not executable code

A finalizer is a key on an object. When deletion is requested, the API server sets `deletionTimestamp` and retains the object while finalizers remain. The responsible controller performs its required cleanup and removes its own key after success. The key does not execute the cleanup itself. [S3]

If that controller is unavailable or cleanup keeps failing, deletion can remain blocked. Define how operators diagnose the failure, restore the responsible controller and assess the state before any manual finalizer removal. Removing a key without completing its cleanup can leave orphaned external resources or violate data-lifecycle expectations. [S3]

Owner-reference garbage collection and application-aware external cleanup are different mechanisms. An object disappearing from the API does not prove a database backup, cloud allocation or billing side effect was handled.

## 6 · An operator owns domain operation

The official operator pattern describes automating application-specific activities such as deployment, backup/restore, upgrades and related lifecycle tasks. Those decisions require the application's consistency rules, compatibility constraints and recovery acceptance checks. [S2]

For a data service, scaling replicas is not automatically safe membership change; a storage snapshot is not automatically a consistent backup; restarting an old image is not automatically a reversible schema migration. Connect operator design to [46 · recovery](46-backup-disaster-recovery.md), [47 · upgrades](47-upgrades-api-compatibility.md) and [51 · SLOs](51-slos.md).

Operate the operator too: bounded retry/backoff, actionable status, metrics, least privilege, bounded watch scope, upgrade compatibility and recovery ownership. A highly available controller that repeatedly performs the wrong operation is still unsafe automation.

## 7 · Lab: interrupt and repeat the loop

```bash
python3 scripts/verify-security-lessons.py --section controllers
```

Read `reconcile()` in the [exercise source](../scripts/verify-security-lessons.py). The exercise checks:

- A simulated exception after external ensure, followed by retry without a duplicate allocation.
- Stable repeated reconciliation and repair of an edited replica count.
- A new generation being reflected in status, without fabricating Ready=True.
- Detection of another owner's Service.
- Idempotent external cleanup and removal of this model's finalizer after deletion is requested.

The interruption is a Python exception, not a real process restart. State lives in dictionaries and a set. The model has no API concurrency, watches, real provider, workqueue/backoff, leader election or Kubernetes garbage collection. It does not remove the modeled children or parent as a garbage collector would; it only checks its selected controller actions.

Use the [design worksheet](../labs/53-58-security-extension/design-review.md) to add the missing failure boundaries before proposing a deployed controller. The final useful-service check remains separate from “reconcile returned successfully.”

## 8 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related mitigation |
| --- | --- | --- |
| Continuous reconciliation | Adds another operating system component | Use a renderer when one-shot generation is enough |
| Own many resources/fields | More conflicts and privilege scope | Narrow managed contract and explicit ownership |
| Create external effects | Partial failure and duplicate/orphan risk | Stable identity, provider idempotency/discovery and recovery records |
| Require finalization | Can block deletion when owner fails | Monitored cleanup and a reviewed repair path |
| Automate domain operation | Can repeat a domain mistake at scale | Tested invariants, staged rollout and recovery evidence |

## 9 · Predict before checking

1. Should receiving the same trigger twice create two external allocations?
2. Can a finalizer key execute cleanup without a controller?
3. Does an owner reference grant the controller RBAC access?
4. Does observed generation two imply the application is Ready?
5. Does leader election guarantee exactly-once external side effects?

<details>
<summary>Check your reasoning</summary>

1. Not for this desired-state contract; ensure the same intended allocation safely.
2. No. It is a coordination key.
3. No. Permission is a separate API authorization decision.
4. No. Read the current condition and verify useful behavior.
5. No. External effects still need their own recovery/idempotency design.

</details>

## Evidence and limits

All selected in-memory controller checks passed offline on **28 November 2026**. No custom API, informer, controller Deployment, operator, real provider, leader election or application readiness was tested. [Recorded checks](../labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) — control loops and desired/actual state.
- **[S2]** [Operator pattern](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) — domain operation and implementation/deployment choices.
- **[S3]** [Finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) — deletion protocol and cleanup ownership.
- **[S4]** [Owners and dependents](https://kubernetes.io/docs/concepts/overview/working-with-objects/owners-dependents/) — ownership and garbage collection relationships.
- **[S5]** [Official sample controller](https://github.com/kubernetes/sample-controller) — example informer, queue and reconciliation infrastructure.
- **[S6]** [Kubernetes API conventions](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md) — observation/status conventions.

**Course checkpoint:** Trace one `web` change through identity, authorization, admission, stored intent, reconciliation, runtime and user outcome. Then trace deletion and recovery through the same ownership boundaries.
