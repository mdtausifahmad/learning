# 48 · Failure-domain design: separate correlated failures

**Problem → independent placement → useful surviving capacity** · About 40 minutes

[Previous: upgrades and API compatibility](47-upgrades-api-compatibility.md) · [Learning journey](../README.md) · [Next: multi-tenancy](49-multi-tenancy.md)

Canvas frame **48 · Failure domains — separate correlated failures**

## 1 · The problem: three copies can fail together

`web` has three healthy replicas, but all run in one zone. A zone outage removes all three. Alternatively, the Pods span zones while every instance needs a database or volume available only in the lost zone. Replica count measures copies; it does not establish independence or useful service after a correlated failure. [S1]

Earlier lessons supplied topology labels, affinity and spread. Staff-level design starts a step earlier: **which event must this service survive, at what degraded capacity, and with what data guarantee?** Only then can you choose placement, reserve capacity and dependency topology.

**Analogy:** Keep emergency supplies in different buildings.

**Where it breaks:** Separate addresses help little if every building shares the same flooded road or power source. Kubernetes topology labels describe placement domains; they do not certify physical independence.

**Web thread:** Follow the entire operation: user → entry point → `web` → data service, with DNS, identity and platform coordination as dependencies where needed.

## The visual model

![Six web replicas across three zones; after losing one zone aggregate capacity survives, but hard spread and storage restrictions can still prevent replacement.](../diagrams/markdown/48-failure-domain-design.png)

[Full-size diagram](../diagrams/markdown/48-failure-domain-design.png) · [Vector SVG](../diagrams/48-failure-domain-design.svg) · [Editable frame](../diagrams/48-failure-domain-design.excalidraw)

## 2 · Architecture fit: overlay failure boundaries on the existing map

A failure domain is a set of resources that can become unavailable together under a chosen event. Host, rack, zone and region are useful candidates. A shared DNS service, network path, configuration error or deployment can create correlated failure beyond those physical boundaries.

Kubernetes uses labels such as `topology.kubernetes.io/zone` and `kubernetes.io/hostname` to express placement relationships. Scheduling constraints act on available, eligible topology; the cloud, network and storage implementations supply the real infrastructure behavior. [S1, S2]

| Layer | Question to answer |
| --- | --- |
| Control plane and etcd | Does a communicating voting majority survive, and can clients reach a healthy API endpoint? |
| Worker capacity | Can surviving Nodes host the required requests under all relevant constraints? |
| Application | Are replicas independent enough, and can they serve degraded demand? |
| Storage/data | Are the required data and consistency guarantees available in surviving domains? |
| Traffic/dependencies | Can users reach the application and can it reach each required dependency? |

This is the architecture from [45](45-control-plane-resilience.md), now evaluated under an explicit event. A control plane spread across zones does not automatically spread application data.

## 3 · Mechanism: count eligible capacity, then test placement

The exercise has three zones, each with **four usable workload slots and two running `web` replicas**. Desired replicas are six. Losing zone A leaves four running replicas and eight total slots across B and C.

Eight slots can hold six replicas in aggregate. Replacement still depends on individual Node fit, labels, taints, placement policy, storage and any shared dependency. A slot here is a teaching simplification for an already compatible resource bundle, not a scheduler primitive.

Now choose this hard topology-spread policy: `maxSkew: 1`, `minDomains: 3`, `whenUnsatisfiable: DoNotSchedule`. Assume only B and C remain eligible domains and each has two matching Pods. With fewer eligible domains than `minDomains`, the global minimum used for skew becomes **zero**. Adding a Pod to B produces `3 - 0 = 3`, exceeding the permitted skew of one. Placement is blocked in this case despite spare aggregate capacity. [S2]

This is why “spread across three zones” needs an explicit degraded-mode decision. Prefer a soft rule when accepting skew is the intended failure behavior, or design a reviewed policy transition. Neither option guarantees placement: the remaining scheduler filters still apply. `minDomains` is used with `DoNotSchedule`; it is not an instruction to manufacture another zone.

## 4 · Data topology and maintenance policies have different jobs

A storage backend may restrict a volume to particular topology. `WaitForFirstConsumer` lets supported provisioning/binding account for Pod scheduling constraints, but it does not turn a zone-bound disk into cross-zone replicated data. Choose storage replication and recovery according to the application's consistency and recovery needs. [S3]

A PDB governs covered voluntary evictions; it cannot stop a zone outage. Likewise, a running replica outside the failed zone is useful only if it can obtain the data and dependencies needed for its operation. Revisit [storage](25-persistent-storage.md), [disruption budgets](33-disruption-budgets.md) and [disaster recovery](46-backup-disaster-recovery.md) together.

## 5 · Lab: find the gap between arithmetic and recovery

```bash
python3 scripts/verify-staff-lessons.py --section failure_domains
```

Read the [spread fragment](../labs/45-52-staff/spread.example.yaml). The model checks eight surviving slots against six desired replicas and reproduces the selected hard-spread skew calculation. It does not implement scheduler eligibility, evict Pods, attach volumes or induce a zone outage.

In the [design worksheet](../labs/45-52-staff/design-review.md), draw one line around each shared dependency. For a declared zone failure, mark every lost capability before counting replacement Pods. Record both immediate surviving throughput and eventual recovery capacity; they can differ substantially.

## 6 · Tradeoffs and staff-level decisions

| Decision | Tradeoff | Related mitigation |
| --- | --- | --- |
| Hard cross-zone placement | Protects distribution but can block degraded replacement | Explicit degraded-mode policy and rehearsal |
| Soft spread | Allows more placement but weaker distribution | Verify actual placement and monitor concentration |
| Cross-zone data replication | Extra latency, traffic cost and consistency choices | Match the data system's guarantees to the operation |
| Reserve capacity | Recurring cost | Size against an explicit failure and change scenario |
| Multiple clusters/regions | More fleet and data coordination work | Use when the required boundary justifies the complexity |

At staff level, document the failure assumption, surviving user capacity, transition behavior and owner of any policy change. “Multi-zone” alone is too vague to review.

## 7 · Predict before checking

1. Do three replicas in one zone establish zone resilience?
2. Do eight surviving slots prove all six desired replicas can run?
3. In the selected two-eligible-domain example, what skew does the next placement produce?
4. Does topology-aware volume provisioning supply a data-replication protocol?

<details>
<summary>Check your reasoning</summary>

1. No; their placement shares that failure domain.
2. No; placement and dependency constraints can still block them.
3. Three: target count three minus global minimum zero.
4. No. Provisioning topology and replicated application data are separate mechanisms.

</details>

## Evidence and limits

The capacity and selected skew checks passed offline on **28 November 2026**. No actual zone failure, scheduler decision, storage attachment or useful-request recovery was tested. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Running in multiple zones](https://kubernetes.io/docs/setup/best-practices/multiple-zones/) — control plane, Nodes, networking and storage considerations.
- **[S2]** [Pod topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) — eligibility, skew, hard/soft behavior and `minDomains`.
- **[S3]** [StorageClasses](https://kubernetes.io/docs/concepts/storage/storage-classes/) — binding mode and allowed topology.

**Next:** [Multi-tenancy](49-multi-tenancy.md) — decide which boundaries teams or customers need when infrastructure is shared.
