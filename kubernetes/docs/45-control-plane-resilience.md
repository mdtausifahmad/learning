# 45 · Control plane and etcd resilience: preserve coordination

**Problem → independent availability paths → evidence of useful coordination** · About 45 minutes

[Previous: GitOps](44-gitops.md) · [Learning journey](../README.md) · [Next: backup and disaster recovery](46-backup-disaster-recovery.md)

Canvas frame **45 · Control plane resilience — preserve coordination**

## 1 · The problem: “the cluster is up” hides several different capabilities

One control-plane host fails. Existing `web` requests still succeed, but new Pods cannot be assigned. Alternatively, the API endpoint accepts connections while writes stall. Counting surviving processes does not explain either incident.

Control-plane resilience preserves the coordination paths needed to store intent, schedule work and reconcile changes. That requires more than multiple API servers: the entry point, etcd consensus, active controller leadership, resource capacity and dependencies must work together. [S1–S4]

**Analogy:** Several reception desks can accept paperwork, but decisions still need a functioning records office and enough authorized decision-makers.

**Where it breaks:** Reception availability and decision availability can fail independently. A records replica can also reproduce a mistaken deletion perfectly.

**Web thread:** Distinguish the current request path to existing `web` Pods from the coordination path needed to replace, scale or change them.

## The visual model

![API reachability and etcd voting membership are separate concerns; three communicating voters can lose one member, while losing two prevents a majority from committing updates.](../diagrams/markdown/45-control-plane-resilience.png)

[Full-size diagram](../diagrams/markdown/45-control-plane-resilience.png) · [Vector SVG](../diagrams/45-control-plane-resilience.svg) · [Editable frame](../diagrams/45-control-plane-resilience.excalidraw)

The diagram groups API replicas above three etcd voters in separate failure domains. The arrows represent their dependency on the store, not three independent writable databases. etcd members communicate through their consensus protocol.

## 2 · Trace what each part makes available

| Capability | Required path | What success does not establish |
| --- | --- | --- |
| Reach the API | DNS/load balancer, network, usable API server, client access | Successful state updates or workload recovery |
| Commit desired-state changes | API processing plus a functioning etcd voting majority | Enough worker capacity to execute the intent |
| Schedule/reconcile | Usable API state, active scheduler/controller leadership, dependencies | Application startup or business correctness |
| Serve an existing application request | Its actual routing, Pod and dependency path | Continued ability to replace or change that workload |

API servers can be replicated; etcd stores API state. Scheduler and controller-manager availability includes leadership, not merely the count of running replicas. Existing application paths may continue through some control-plane failures, but application dependencies, networking changes or subsequent failures can still affect them. Do not translate that possibility into a universal data-plane survival guarantee. [S1–S3]

A successful cached observation is also not proof of a functioning write quorum. Diagnose the specific failed operation and its time boundary.

## 3 · Quorum counts configured voters

For **N voting members**, the majority needed for consensus is:

```text
quorum = floor(N / 2) + 1
```

| Configured voters | Majority | Member failures tolerated under the model |
| ---: | ---: | ---: |
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |

These counts assume the surviving majority can communicate and process durable consensus work. Four voters do not buy more failure tolerance than three. A five-member cluster split into communicating groups of three and two can progress on the majority side; a split into **two, two and one has no majority**, despite the odd member count. An odd number alone is not a connectivity guarantee. [S4]

An etcd leader coordinates log replication. API server replicas are not additional etcd votes, and nonvoting learners are not counted by this formula. Membership changes themselves need a correct version-specific procedure. Adding a voter can raise the required majority; treating “add another machine” as an emergency cure can worsen the situation. Use the documented membership/provider runbook rather than disabling quorum safeguards. [S4]

## 4 · Placement and latency are part of availability

Kubeadm documents **stacked etcd**, where control-plane roles and etcd members share hosts, and **external etcd**, where the store has separate hosts. Stacking simplifies the host layout but couples failures: losing one host removes both kinds of capacity. External etcd reduces that particular coupling while adding infrastructure and operating work. [S2]

Place voting members against the declared failure model. Three voters distributed two in zone A and one in zone B cannot preserve quorum after losing A. Three voters spread one per zone avoid that particular concentration, but a shared network, entry point, storage problem or regional failure can still defeat the design.

Cross-domain consensus also has latency and bandwidth costs. Slow durable writes, CPU starvation and network delays can impair leadership and progress. More members and wider geography are tradeoffs, not free availability. The official etcd hardware and FAQ guidance explains these dependencies. [S4, S5]

For managed control planes, identify the provider's actual topology, operational guarantees, visibility and recovery ownership. More worker Nodes do not change an opaque provider control-plane contract.

## 5 · Lab: reason about failed capabilities without causing an outage

```bash
python3 scripts/verify-staff-lessons.py --section quorum
```

The exercise checks voter arithmetic and the 3+2 versus 2+2+1 partition cases. It does not start etcd or simulate Raft timing, disk durability, leadership or a real network partition. [Lab guide](../labs/45-52-staff/README.md)

Complete the [design review worksheet](../labs/45-52-staff/design-review.md): draw the API entry, API replicas, etcd voters, controller leadership, worker placement and `web` request path. For host, zone and network-partition cases, state which operations remain possible and what evidence would verify the answer.

When the dedicated course API is available, optional read-only context gathering is:

```bash
source labs/45-52-staff/env.sh
k get nodes -o wide
k -n kube-system get pods -o wide
```

These inventory commands are not a quorum test. A managed service might not expose its control-plane processes at all. The course's single-node kind setup also cannot demonstrate a multi-host HA guarantee.

## 6 · Tradeoffs, remaining problems and ownership

Replication addresses some process/host failures, but repeats logical mistakes. A reachable API can lack useful control capacity; healthy coordination can lack worker placement; available application replicas can share a failing dependency. [Backup and recovery](46-backup-disaster-recovery.md), [failure domains](48-failure-domain-design.md) and [SLOs](51-slos.md) address different gaps.

At staff level, specify separate API-change, workload-recovery and user-operation expectations. Name who operates the entry point, etcd lifecycle and restore process. Define evidence for an actual state update and a bounded reconciliation test, alongside application outcome measurements, rather than relying on process counts.

## 7 · Predict before checking

1. Do four voters tolerate two failed voters?
2. Does losing the API endpoint instantly terminate every existing Pod?
3. Can an odd-sized cluster be partitioned with no communicating majority?
4. Does copying bad state to more members replace a recoverable backup?

<details>
<summary>Check your reasoning</summary>

1. No. Three votes are required; only one voter failure is tolerated.
2. No. Existing execution may continue, with dependency-specific limits.
3. Yes; five split 2+2+1 is an example.
4. No. Replication and historical recovery address different failure modes.

</details>

## Evidence and limits

On **28 November 2026**, the offline quorum model passed. The course API refused connections. No membership change, leadership failure, network partition or HA recovery drill was executed. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/) — API, store, scheduler, controllers and Node roles.
- **[S2]** [Kubeadm HA topologies](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/ha-topology/) — stacked versus external etcd and coupled failures.
- **[S3]** [Highly available kubeadm clusters](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/) — API entry and HA setup responsibilities.
- **[S4]** [Official etcd 3.6 FAQ](https://etcd.io/docs/v3.6/faq/) — voters, quorum, partitions, membership and latency tradeoffs.
- **[S5]** [etcd 3.6 hardware guidance](https://etcd.io/docs/v3.6/op-guide/hardware/) — disk, CPU, network and sizing considerations.

**Next:** [Backup/restore and disaster recovery](46-backup-disaster-recovery.md) — recover useful state and service when replication is insufficient.
