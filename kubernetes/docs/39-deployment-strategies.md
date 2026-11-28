# 39 · Deployment strategy selection: choose the change contract

**Problem → explicit constraints → controlled exposure and recovery** · About 35 minutes

[Previous: node autoscaling](38-node-autoscaling.md) · [Learning journey](../README.md) · [Next: canary release](40-canary-release.md)

Canvas frame **39 · Deployment strategies — choose the change contract**

## 1 · The problem: “deploy the new version” leaves the risky decisions unspecified

`web` has healthy replicas and a new release is ready. Do we accept an interruption? Can both versions safely use the same database? Must we expose only a small cohort first? How much spare capacity can we afford? What would undo actually recover?

A **deployment strategy** is the plan for introducing changed execution and exposure under those constraints. The Kubernetes Deployment controller provides Pod replacement mechanisms; routing and delivery systems can compose those mechanisms into a broader release strategy. [S1, S2]

**Analogy:** Renovate a shop by closing it, replacing counters gradually, trialling one counter, or preparing another shop before moving customers.

**Where it breaks:** Both shops may share a stock system. Moving customers back cannot undo incompatible stock records or completed purchases.

**Web thread:** We now choose how the Deployment, readiness, Services, routing, capacity and rollback boundaries from earlier lessons work together.

## The visual model

![Four delivery choices: Recreate accepts a replacement gap, rolling replacement overlaps versions, a canary limits initial exposure, and blue/green prepares a separate target before cutover.](../diagrams/markdown/39-deployment-strategies.png)

[Full-size diagram](../diagrams/markdown/39-deployment-strategies.png) · [Vector SVG](../diagrams/39-deployment-strategies.svg) · [Editable frame](../diagrams/39-deployment-strategies.excalidraw)

## 2 · Separate three controls

| Control | Concrete question | Owner or mechanism |
| --- | --- | --- |
| **Execution replacement** | Which template and how many old/new Pods should exist? | Deployment and ReplicaSet controllers |
| **Exposure** | Which ready version receives this request or cohort? | Service selectors or an implemented routing policy |
| **Promotion decision** | Is there enough evidence to increase exposure? | A named human or delivery controller with a defined policy |

A successful rollout does not implement a statistical canary evaluation. A Helm chart does not automatically decide traffic weights. GitOps can reconcile the desired resources for any of these patterns; it still needs an explicit release policy. [S1–S3]

In the Kubernetes Deployment API, `spec.strategy.type` has **RollingUpdate** and **Recreate** values; RollingUpdate is the default. **Canary** and **blue/green** are composition patterns, not additional values for that field. Kubernetes documentation describes using multiple Deployments for canary releases. [S1]

## 3 · Compare options against the actual constraint

| Option | Useful starting condition | Main cost | Recovery question |
| --- | --- | --- | --- |
| Recreate | An interruption is acceptable and workload-version overlap should be avoided | A replacement gap; startup failures prolong it | Can the replacement start, and have external writers been coordinated? |
| RollingUpdate | Versions can coexist and gradual replacement is sufficient | Overlap capacity and compatibility during the rollout | Can a retained template safely run against current state? |
| Canary | Initial user impact must be bounded and there is meaningful comparison evidence | Routing, measurement, sample size and promotion logic | Can exposure be reduced, and what effects already escaped? |
| Blue/green | A separately prepared target should be validated before broad cutover | Parallel capacity and duplicated environment configuration | Is blue still compatible with the current data and connection state? |

This table is course design guidance grounded in the mechanisms, not a Kubernetes guarantee that one option is universally safer.

Recreate terminates the old workload Pods before creating the new generation during an upgrade. Its documented guarantee is scoped to upgrades: ordinary manual Pod deletion follows ReplicaSet replacement behavior. It is not a distributed lock that fences every external writer or proves exclusive database access. [S1]

Canary limits only what the selected exposure boundary controls. A candidate background consumer might process an entire queue even if its HTTP traffic is tiny. Blue/green separates application fleets, but a shared database, cache or external API can remain a shared failure domain. These are consequences to reason about in the application design.

## 4 · Work backward from a release contract

Before choosing a tool, write down:

1. **Compatibility:** can old and new versions share APIs, data formats, sessions, messages and configuration?
2. **Exposure:** requests, users, tenants, queue partitions or entire environments—which unit are we controlling?
3. **Capacity:** can both generations fit, including terminating overlap and dependency connections?
4. **Evidence:** which useful outcome, observation window and minimum sample justify promotion?
5. **Stop and recovery:** who acts, what stops, what is restored, and which effects are irreversible?

For a database change, a useful design exercise is to separate introducing a compatible schema, moving readers/writers, and removing the old contract only after the recovery window closes. This is application migration design; Kubernetes does not perform it merely because a Deployment strategy was selected.

## 5 · Exercise: choose and defend a strategy

Use the [release worksheet](../labs/39-44-delivery/release-plan.md). These are original teaching scenarios:

- **Scenario A:** a small internal tool can accept two minutes of downtime, but both application versions must not operate simultaneously. Recreate may fit the workload replacement requirement; identify any external actors that still need coordination.
- **Scenario B:** stateless HTTP replicas are compatible, spare capacity is limited, and ordinary replacement is acceptable. Start with a rolling update; define readiness and outcome checks.
- **Scenario C:** a payment-path regression could be severe, and enough representative traffic exists to compare versions. Consider canary exposure with a meaningful abort policy. Explain how you contain side effects outside the router.
- **Scenario D:** a new fleet needs full pre-cutover validation and enough parallel capacity exists. Consider blue/green; define preview coverage, connection draining and the retirement window.

There is no single strategy-selection algorithm being tested. Your result is a justified operating contract. The shared verifier tests later lesson fixtures and decision examples, not these architectural judgments:

```bash
python3 scripts/verify-delivery-lessons.py
```

## 6 · Tradeoffs, related solutions and staff-level reasoning

More gates and environments cost time and capacity. Fewer gates increase reliance on compatibility and recovery. Better routing cannot compensate for missing observability; better observability cannot rewind an irreversible external effect.

Connect the remaining gaps to their owners: [canary release](40-canary-release.md) controls partial exposure, [blue/green](41-blue-green.md) separates preparation from cutover, [graceful termination](32-graceful-termination.md) handles work in flight, and [rollbacks](31-rollbacks.md) define the template recovery boundary.

At staff level, review the combined change across application, data, background work and operational ownership. “We use blue/green” is incomplete until the team can explain which boundary changes, which evidence is required, and what can block or invalidate recovery.

## 7 · Predict before checking

1. Is Canary a valid Deployment strategy type?
2. Does switching traffic back restore an old database schema?
3. Does readiness alone supply a canary promotion decision?
4. Can GitOps manage resources for a rolling or canary release?

<details>
<summary>Check your reasoning</summary>

1. No. It is a pattern built from workloads and exposure controls.
2. No. Data recovery has its own contract.
3. No. Define useful outcomes and a decision owner.
4. Yes. Desired-state reconciliation and exposure strategy answer different questions.

</details>

## Evidence and limits

Official sources were consulted on **28 November 2026**. The [offline checks](../labs/39-44-delivery/verification.json) passed. The local course API refused connections; no cluster release strategy or production promotion was executed in this batch.

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — strategy values, replacement and multiple-Deployment canaries.
- **[S2]** [Services](https://kubernetes.io/docs/concepts/services-networking/service/) — stable entry and selected backends.
- **[S3]** [Gateway API traffic splitting](https://gateway-api.sigs.k8s.io/guides/user-guides/traffic-splitting/) — implemented route weights and backend selection.

**Next:** [Canary release](40-canary-release.md) — distinguish candidate capacity from candidate exposure.
