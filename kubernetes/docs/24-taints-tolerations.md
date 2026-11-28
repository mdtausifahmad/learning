# 24 · Taints and tolerations: permission to place

**Problem → repel by default → tolerate a specific obstacle** · About 35 minutes

[Previous: affinity and spread](23-affinity-topology.md) · [Learning journey](../README.md) · [Next: persistent storage](25-persistent-storage.md)

Canvas frame **24 · Taints & tolerations — permission to place**

**Analogy:** A taint is a staff-only sign and a toleration is a matching badge.

**Where it breaks:** A badge permits consideration; it does not assign the visitor to that room.

**Web thread:** A `web` Pod needs both permission to use a reserved Node and an explicit placement rule if it must go there. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: selection does not reserve a pool

A special Node pool is intended for approved workloads. Labeling it and giving those workloads Node affinity attracts the intended Pods. But other Pods without that affinity may still fit those Nodes.

**Taints** let a Node repel Pods. A **toleration** on a Pod matches a taint and removes that placement obstacle. This lets operators describe a pool that ordinary workloads should avoid. Tolerating a taint does not force placement and does not bypass capacity, affinity, or storage constraints. [S1]

## The visual model

![Taints diagram: a NoSchedule Node taint filters out an ordinary Pod; a matching toleration permits consideration of another Pod, which must still pass requests, affinity, and storage checks.](../diagrams/24-taints-tolerations.png)

[Full-size diagram](../diagrams/24-taints-tolerations.png) · [Vector SVG](../diagrams/24-taints-tolerations.svg) · [Editable frame](../diagrams/24-taints-tolerations.excalidraw)

## 2 · Match key, value, and effect

Our local teaching taint is:

```text
learning.example.com/resources=reserved:NoSchedule
```

The matching Pod field is:

```yaml
tolerations:
  - key: learning.example.com/resources
    operator: Equal
    value: reserved
    effect: NoSchedule
```

`Equal` matches the value as well as the key/effect; `Exists` matches the key without specifying a value. An empty effect can match multiple effects, and an empty key with `Exists` is especially broad. Those forms are useful in specific infrastructure cases, but read their scope deliberately. [S1]

The scheduler conceptually starts with the Node's taints and removes the ones the Pod tolerates. The remaining taints determine whether a hard exclusion, soft avoidance, or execution-time effect applies. One tolerated taint does not cancel unrelated unmatched taints.

## 3 · The effect changes the contract

| Effect | New placement | Already bound Pods |
| --- | --- | --- |
| **NoSchedule** | Blocks Pods without a matching toleration | Does not itself evict existing Pods |
| **PreferNoSchedule** | Soft avoidance of unmatched Pods | Does not itself evict existing Pods |
| **NoExecute** | Rejects unmatched placement | Also causes eviction of bound Pods without appropriate toleration |

For NoExecute, `tolerationSeconds` can limit how long a Pod stays bound after the matching taint applies. Without that time limit, a matching toleration can tolerate continued residence. Condition-related taints and automatically added tolerations introduce further documented behavior. [S1]

A NoSchedule taint is therefore different from a command to clear a Node. The word “No” does not mean every existing workload is terminated.

## 4 · Architecture fit and dedication

Node `spec.taints` and Pod `spec.tolerations` are API fields. The scheduler uses them while evaluating Node eligibility. NoExecute also participates in the bound-Pod eviction path; it is more than a scheduling preference. [S1]

For a dedicated pool, combine:

1. A Node taint that repels unapproved workloads.
2. A narrow toleration on approved workloads.
3. Node selection/affinity that directs those workloads to the intended pool.
4. Appropriate authorization/admission controls over who may declare those fields.

The first two steps permit use; the third expresses attraction or requirement. These metadata fields alone are not a security isolation boundary. A subject allowed to create broadly tolerated workloads may undermine the intended allocation policy. Application authorization and tenant security still need their own controls. [S1, S2]

Directly setting `nodeName` bypasses scheduler handling of NoSchedule. It is not a sound ordinary workaround for an unschedulable Pod; NoExecute and runtime constraints can still matter. [S1]

## 5 · Lab: test a temporary NoSchedule gate

The [fixture](../labs/20-29-resources/taints.yaml) contains two small standalone Pods, one with the exact toleration and one without. Run the bounded experiment from the repository root:

```bash
source labs/20-29-resources/env.sh
python3 scripts/verify-resource-lessons.py --section taints
k -n resources-lab get pod taint-blocked taint-tolerated -o wide
k get node k8s-visual-lab-control-plane -o jsonpath='{.spec.taints}{"\n"}'
```

The script explicitly targets the named single-node local course cluster. It adds only the teaching **NoSchedule** taint, observes that the untolerated Pod is unschedulable while the tolerated Pod starts, then removes its own taint in `finally`. It verifies removal and waits for the previously blocked Pod to start. Existing unrelated taints are preserved.

Consequently, the final Pod table shows **both** running. The verification record captures the intermediate distinction; the final state alone cannot show that a Pod was previously blocked. This illustrates why incident evidence needs timing.

NoExecute and eviction timing were not exercised. If an interrupted process leaves the specifically named teaching taint behind, inspect it and remove only that key/effect:

```bash
k taint node k8s-visual-lab-control-plane learning.example.com/resources:NoSchedule-
```

This command removes the placement gate; it does not delete Node data or workloads.

## 6 · Tradeoffs and what comes next

| Benefit | Cost or gap | Related mechanism |
| --- | --- | --- |
| Repel ordinary workloads | Approved Pods might still choose other Nodes | Node selector/affinity |
| Mark unsuitable or dedicated Nodes | Broad tolerations can defeat intended allocation | Admission and metadata ownership |
| Control residence with NoExecute | Can interrupt useful work and data operations | Replica design, graceful shutdown, and recovery/fencing |
| Infrastructure tolerations support agents | Agent overhead still consumes capacity | DaemonSet budgeting and priority policy |

Make pool ownership explicit: who may taint Nodes and which workloads may tolerate them. Treat a NoExecute change as evicting running work, not just gating new Pods.

## 7 · Predict before checking

1. Does a toleration force the Pod onto this Node?
2. Does NoSchedule evict Pods already running there?
3. Does matching one taint tolerate every taint on that Node?
4. If approved workloads must stay in a pool, is a toleration alone sufficient?

<details>
<summary>Check your reasoning</summary>

1. No. Other feasible Nodes and scoring still matter.
2. No.
3. No. Evaluate the remaining unmatched taints.
4. No. Add the corresponding placement requirement and governance.

</details>

## Expected result

During the experiment, NoSchedule blocks the untolerated Pod while the matching Pod is assigned; after the script removes the teaching taint, both Pods are Running and the Node's taint list no longer contains `learning.example.com/resources`. NoExecute behavior is not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) — matching, effects, dedication, time limits, and Node assignment behavior.
- **[S2]** [Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) — selection, affinity, and trusted Node labels.

**Next:** [PV/PVC and StorageClasses](25-persistent-storage.md) — connect a Pod's execution placement to its data's location and lifetime.
