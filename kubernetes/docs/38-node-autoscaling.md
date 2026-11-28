# 38 · Node autoscaling: feasible capacity and cost

**Problem → provider-backed machine supply → deliberate consolidation** · About 40 minutes

[Previous: Pod autoscaling](37-pod-autoscaling.md) · [Learning journey](../README.md)

Canvas frame **38 · Node autoscaling — feasible capacity and cost**

## 1 · The problem: more desired Pods do not create more machines

HPA requests more `web` replicas, but every current Node is full or too small. The scheduler cannot assign those Pods. Repeatedly asking the Deployment for more replicas only adds more unsatisfied demand.

**Node autoscaling** provisions or adjusts machine capacity through an installed implementation and provider integration. It can also consolidate capacity when workloads can be placed more efficiently. Workload demand and machine supply are separate control loops. [S1, S2]

**Analogy:** More staff shifts need suitable buildings and equipment, not only more names on the roster.

**Where it breaks:** Machines have startup delays, constrained offerings, quotas, topology and storage requirements. Supply cannot instantly satisfy every requested shape.

**Web thread:** HPA changes replica intent; workload controllers create Pods; the scheduler exposes placement failures; the node autoscaler reasons about feasible supply; the provider creates machines; Nodes join; the scheduler still makes the binding decision.

## The visual model

![Pending demand is evaluated against allowed Node offerings, provisioned through a provider, then scheduled after Nodes join. Consolidation separately evaluates relocation, disruption controls and recovery.](../diagrams/markdown/38-node-autoscaling.png)

[Full-size diagram](../diagrams/markdown/38-node-autoscaling.png) · [Vector SVG](../diagrams/38-node-autoscaling.svg) · [Editable frame](../diagrams/38-node-autoscaling.excalidraw)

## 2 · Provision a feasible Node, then make it useful

An ordinary reactive provisioning loop examines unschedulable Pod demand, resource requests and placement constraints against permitted Node configurations. Provider-specific implementations differ: some adjust preconfigured Node groups; others choose and provision suitable configurations dynamically. Kubernetes documentation describes implementations such as Cluster Autoscaler and Karpenter; neither is installed merely by creating an HPA. [S1]

| Handoff | What can block useful capacity? |
| --- | --- |
| Pending Pods → candidate Node shape | Requests, required labels/affinity, taints/tolerations, topology and volume constraints |
| Candidate → permitted provisioning | Node-pool bounds, policies, provider quota and allowed offerings |
| Provider request → backing machine | Provider availability, capacity and startup time |
| Machine → usable Kubernetes Node | Bootstrap, registration, networking, agents and usable allocatable resources |
| Node → useful application capacity | Scheduling, image pull, volume attach, startup and readiness |

Adding more copies of an incompatible shape cannot satisfy a Pod requiring a label or storage topology that those Nodes do not provide. Raw measured CPU utilization alone is not the ordinary input that determines whether a pending Pod can fit. Requests and scheduling constraints matter even when current measured utilization is low. [S1]

Remember Node overhead: system reservations, Pod overhead and DaemonSets consume capacity. A machine with four nominal CPUs does not necessarily expose all four as allocatable application capacity. Node growth also starts more eligible DaemonSet Pods. [S1]

## 3 · Consolidation is another operational change

Removing unused or underutilized capacity can reduce cost, but a nonempty Node's workloads may need relocation. Feasibility, PDBs, graceful termination, storage and application recovery all matter. Different implementations have different disruption policies and limitations; verify the chosen product's contract. [S1]

A PDB can block a covered eviction; it does not create the replacement capacity or prevent involuntary provider failure. A local volume can constrain relocation. A long application warmup can make frequent consolidation expensive even if the scheduler predicts a fit.

The staff-level decision is a balance between spare headroom, provisioning delay, disruption frequency, cost and failure-domain risk. Avoid assuming that the cheapest steady placement is the safest operating policy during bursts or maintenance.

## 4 · Lab: a deliberately impossible fit on the static local Node

Run [shared setup](../labs/30-38-operations/README.md), then:

```bash
source labs/30-38-operations/env.sh
k get nodes -o custom-columns=NAME:.metadata.name,CPU:.status.allocatable.cpu,MEMORY:.status.allocatable.memory
k apply -f "$COURSE_LAB/capacity-waiter.yaml"
k -n operations-lab get pod capacity-waiter -o wide
k -n operations-lab describe pod capacity-waiter
k -n operations-lab get pod capacity-waiter -o jsonpath='{.status.conditions}{"\n"}'
```

The Pod requests three CPUs; the recorded single-node kind cluster has only two allocatable CPUs. It remains Pending with an Insufficient cpu scheduling reason. Neither low measured host CPU nor waiting longer changes that per-Node fit.

```bash
python3 scripts/verify-operation-lessons.py --section node_autoscaling
```

This is a **capacity-mismatch experiment**, not a cloud provisioning test. The static kind cluster has no provider-backed node autoscaling configured. A future complete experiment must install a suitable implementation, permit a feasible Node offering and show the whole path from unschedulable Pod to useful application capacity. [S1]

The fixture remains Pending as evidence. When you finish studying it, it can be removed explicitly:

```bash
k -n operations-lab delete pod capacity-waiter
```

That command removes only the teaching Pod and is not automatically run by the verifier.

## 5 · Tradeoffs and related concepts

| Benefit | Cost or remaining problem | Related mechanism |
| --- | --- | --- |
| Add supply for pending demand | Provider and readiness delay | Minimum headroom and suitable startup behavior |
| Choose a larger machine | Cost and a larger failure impact | Workload sizing and failure-domain design |
| Consolidate spare capacity | Relocation and warmup disruption | PDBs, graceful termination and controlled policy |
| Fit requests efficiently | Requests may misrepresent actual needs | Usage evidence and coordinated VPA policy |
| Scale for demand | A dependency or quota may remain the bottleneck | End-to-end capacity budgets and backpressure |
| Scale a Node pool | Impossible placement constraints remain impossible | Scheduling diagnostics and allowed-offering design |

Choose node autoscaling when infrastructure supply can change and a provider integration can satisfy the workload. Choose resource/request repair when demand was wrongly declared. Change placement constraints only when that change preserves the application's intended guarantees. Adding Nodes cannot repair every Pending Pod.

## 6 · Predict before checking

1. Will ten more two-CPU Nodes fit a single Pod requesting three CPUs?
2. Does creating more HPA replicas itself provision machines?
3. Can a label or volume-topology mismatch survive a successful Node addition?
4. Does a newly registered Node prove the original user operation recovered?

<details>
<summary>Check your reasoning</summary>

1. No. A Pod's placement must fit on one suitable Node; requests are not split across Nodes.
2. No. A separate autoscaler/provider integration is needed.
3. Yes. The new capacity must satisfy the actual constraints.
4. No. Verify Node usability, Pod placement, startup, readiness and the original operation.

</details>

## Expected result and observed scope

On **22 November 2026**, capacity-waiter remained Pending because its three-CPU request exceeded the static Node's two allocatable CPUs. The cluster still had one Node. Provider provisioning, Node-group changes, cloud quota behavior and consolidation were not tested. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Node autoscaling](https://kubernetes.io/docs/concepts/cluster-administration/node-autoscaling/) — provisioning, consolidation, requests, constraints and implementation responsibilities.
- **[S2]** [Workload autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/) — horizontal/vertical demand adjustment versus infrastructure supply.
- **[S3]** [Horizontal Pod autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) — the replica-count loop.

**Next:** [Deployment strategy selection](39-deployment-strategies.md) — choose rolling, canary or blue/green change based on compatibility, risk, capacity and promotion evidence.
