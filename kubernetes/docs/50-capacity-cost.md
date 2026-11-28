# 50 · Capacity and cost: budget useful headroom

**Problem → feasible placement → priced operating policy** · About 45 minutes

[Previous: multi-tenancy](49-multi-tenancy.md) · [Learning journey](../README.md) · [Next: SLOs](51-slos.md)

Canvas frame **50 · Capacity and cost — budget useful headroom**

## 1 · The problem: cheap normal operation can make recovery impossible

Six `web` Pods fit on two Nodes, so the fleet looks efficient. A Node fails during a rollout. Replacement Pods remain Pending while new machine capacity is delayed or unavailable. The cheapest normal-state fleet did not include the failure and change behavior the service needed. [S1, S2]

Earlier lessons explained requests and autoscaling. Capacity planning combines them with measured demand, resource shape, placement, overhead and a declared failure scenario. Cost analysis then prices that operating policy and explains who receives its costs.

**Analogy:** Plan seats for a transport service, including maintenance and a vehicle breakdown.

**Where it breaks:** Kubernetes Pods need several resource dimensions at once, may require particular locations or storage, and are not freely divisible between Nodes. Total fleet CPU resembles total seats only as a rough lower bound.

**Web thread:** Start with required useful `web` throughput and latency, translate that into measured replica/resource demand, then test whether the platform can supply it under change and failure.

## The visual model

![Base, surge and failure capacity differ; per-Node fragmentation can exceed aggregate lower bounds, and synthetic asset costs differ from workload cost allocation.](../diagrams/markdown/50-capacity-cost.png)

[Full-size diagram](../diagrams/markdown/50-capacity-cost.png) · [Vector SVG](../diagrams/50-capacity-cost.svg) · [Editable frame](../diagrams/50-capacity-cost.excalidraw)

## 2 · Architecture fit: demand becomes constrained machine supply

The scheduler places Pods using declared requirements and constraints. Runtime usage is a different measurement. Node autoscaling can react to demand and consolidate supply, but depends on implementation, feasible machine types, quotas, availability and timing. It cannot promise instant recovery capacity. [S1, S2]

Use Node allocatable resources as a starting point, then account for already scheduled system workloads and agents without subtracting the same reservation twice. Include Pod/IP limits, devices, storage attachment limits and topology where relevant. API/control-plane capacity also matters at fleet scale: many tiny objects, clients and watches can create pressure that a CPU-only worker calculation misses. [S3]

## 3 · Mechanism: compute placement under several operating states

The deliberately small model gives each Node **3700m CPU and 7680 MiB** usable by this workload after a modeled agent allowance. Each Pod requests **1000m and 2048 MiB**. Three Pods fit a Node; a fourth exceeds the CPU budget.

| Scenario | Minimum Nodes under these assumptions |
| --- | ---: |
| Six ordinary Pods | 2 |
| Six Pods plus one surge Pod | 3 |
| Initial fleet that can lose one Node and still fit six Pods | 3 |
| Initial fleet that can lose one Node and still fit seven Pods | 4 |

These are packing results for identical usable Nodes and these resource requests. They do not establish useful throughput, topology resilience, time to reschedule or immediate availability while replacement starts. A real rollout may have additional terminating Pods consuming resources, and the actual failure policy may require more reserve.

Now change the shape: three Pods each need **1600m** and a Node has **3000m** usable CPU. Aggregate demand is 4800m, suggesting a lower bound of two Nodes. But two such Pods need 3200m, so each Node can hold only one. You need **three Nodes**. This fragmentation is why “free CPU across the cluster” is not a placement guarantee.

Requests should be informed by usage and service behavior. Inflated requests can waste placement capacity; underestimated requests can hide runtime contention. A lower declared request is not evidence that the application needs less CPU or memory. [S1]

## 4 · Cost: distinguish the invoice from its allocation

The official OpenCost specification separates asset costs, workload costs, and treatment of idle/shared costs. CPU/memory workload allocation accounting generally uses the greater of request and usage; it is not a universal rule that providers bill each Pod solely by its requests. Provider billing and a chosen internal allocation policy answer different questions. [S4]

This course uses an invented monthly example:

```text
3 Nodes × 0.25 currency units/hour × 730 hours = 547.50
Other/shared costs                              120.00
Illustrative total                              667.50
```

The hours and rates are assumptions, not a provider quote. Real analysis needs its pricing basis, period, discounts, storage, network, control-plane and other relevant charges. Define how shared overhead and intentional reserve are assigned to avoid misleading comparisons.

A useful decision metric can be cost per successful business operation, provided its numerator and denominator cover the same period and scope. Cost per requested CPU alone does not reveal the quality or useful output of the service.

## 5 · Lab: identify headroom and fragmentation

```bash
python3 scripts/verify-staff-lessons.py --section capacity_cost
```

The script exhaustively packs these tiny CPU/memory inputs and checks the synthetic cost calculation. It is not a scheduler simulator or billing integration. It excludes affinity, storage, time-varying workload behavior and provider provisioning delay.

In the [design worksheet](../labs/45-52-staff/design-review.md), record normal, rollout, one-Node-loss and combined scenarios. Explain whether reserve must already exist or may be provisioned within the recovery objective. Then choose a cost denominator that represents useful service.

## 6 · Tradeoffs and staff-level decisions

| Approach | Tradeoff | Related mitigation |
| --- | --- | --- |
| Keep spare capacity | Recurring cost | Size it against explicit failure and startup objectives |
| Depend on autoscaling | Provisioning delay and supply constraints | Measured recovery path and minimum ready capacity |
| Consolidate aggressively | More disruption and concentrated risk | Respect workload constraints, SLOs and change budgets |
| Lower requests | Easier placement can conceal contention | Usage distributions and load/service verification |
| Attribute all idle as waste | Can misclassify deliberate reserve | Explain reserve ownership and allocation policy |

At staff level, present a priced guarantee: assumptions, feasible placement, required headroom, time to usable service, cost attribution and the evidence that supports each claim. Kubernetes maximum-scale guidance is context for design, not a performance promise for your particular workload. [S3]

## 7 · Predict before checking

1. Why do six model Pods fit two Nodes but seven need three?
2. How many initial Nodes support seven model Pods after losing one?
3. Can aggregate CPU suggest two Nodes while actual fit needs three?
4. Does a tenant CPU quota cap every provider charge?

<details>
<summary>Check your reasoning</summary>

1. Only three Pods fit each Node's usable CPU budget.
2. Four initial Nodes; three must remain available.
3. Yes: the 1600m-on-3000m fragmentation example does exactly that.
4. No. Quota admission and provider billing cover different dimensions.

</details>

## Evidence and limits

The small packing cases and 667.50 calculation passed offline on **28 November 2026**. No real usage, load capacity, provider bill, autoscaler timing or savings were measured. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Resource management for Pods and containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) — requests, limits and scheduling/runtime behavior.
- **[S2]** [Node autoscaling](https://kubernetes.io/docs/concepts/cluster-administration/node-autoscaling/) — supply, consolidation and constraints.
- **[S3]** [Considerations for large clusters](https://kubernetes.io/docs/setup/best-practices/cluster-large/) — worker/control-plane scale considerations.
- **[S4]** [OpenCost specification](https://opencost.io/docs/specification/) — the project's official cost model and allocation vocabulary.

**Next:** [SLOs](51-slos.md) — state the useful outcome that capacity and release decisions should protect.
