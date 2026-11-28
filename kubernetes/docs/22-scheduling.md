# 22 · Scheduling: filter, score, and bind

**Problem → feasible placement → execution handoff** · About 35 minutes

[Previous: QoS and eviction](21-qos-eviction.md) · [Learning journey](../README.md) · [Next: affinity and topology spread](23-affinity-topology.md)

Canvas frame **22 · Scheduling — filter, score, bind**

**Analogy:** Scheduling is like checking requirements, ranking feasible stations, and assigning one before work starts.

**Where it breaks:** A bound Pod can still fail during image, storage, or application startup.

**Web thread:** The `web` Pod must fit a Node before its kubelet can run it. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: a Pod exists, but where can it run?

Controllers create Pods to satisfy workload intent. The cluster may have many Nodes with different free request capacity, labels, taints, and access to storage. Someone must choose a machine that satisfies the Pod's requirements.

Hard-coding machine names moves that responsibility into application configuration and makes replacement brittle. The **scheduler** watches unscheduled Pods and selects a feasible Node. It records assignment through the API; kubelet on that Node then handles execution. [S1]

## The visual model

![Scheduling diagram: unscheduled Pod enters filtering, feasible Nodes are scored, assignment is bound through the API, and the selected Node's kubelet starts execution. Infeasible Nodes are excluded before scoring.](../diagrams/22-scheduling.png)

[Full-size diagram](../diagrams/22-scheduling.png) · [Vector SVG](../diagrams/22-scheduling.svg) · [Editable frame](../diagrams/22-scheduling.excalidraw)

The pipeline is a simplified decision model. Its boxes are not packet-processing hops or separate appliances.

## 2 · Separate creation, assignment, and startup

| Step | Main actor | Evidence |
| --- | --- | --- |
| Create workload execution intent | Deployment/Job/other controller | Pod exists with owner references and a template-derived spec |
| Choose a feasible Node | Scheduler | Scheduling conditions/events and eventual assignment |
| Record assignment | Scheduler binding through API | Pod `spec.nodeName` |
| Prepare and run | Kubelet/runtime/storage/network integrations | Container state, events, phase, readiness |

Binding does not prove image pull, volume mount, process startup, or application readiness succeeded. A bound Pod can still be Pending. Conversely, a Pod without a Node assignment cannot start an ordinary container on a Node merely because its Deployment exists. [S1]

## 3 · Filter before scoring

**Filtering** removes infeasible Nodes. Resource requests, node selection, required affinity, taints, storage topology, and other configured checks can matter. The remaining Nodes are candidates, not guaranteed healthy future execution environments.

**Scoring** ranks feasible candidates using configured rules. Preferences can influence this ranking. A preferred Node does not become eligible if it fails a hard requirement. The scheduler binds the selected placement through the API. [S1, S2]

If no Node is feasible, the Pod can remain unscheduled and be retried as relevant state changes. “Lots of idle CPU” cannot fix a missing required label, an unavailable compatible volume, or an untolerated taint.

> **Optional advanced note:** the scheduling framework adds queueing, pre-filter, reserve/permit, and binding extension points implemented by plugins; scheduling and binding cycles can fail and retry. Filter → score → bind is the useful beginner abstraction. [S2]

Priority/preemption can sometimes make room by removing lower-priority work. It cannot invent a Node label or repair an incompatible storage topology. Preemption is not a universal escape hatch for an over-constrained design. [S3]

## 4 · Lab: distinguish a valid assignment from a selector mismatch

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/scheduling.yaml"
k -n resources-lab wait --for=condition=Ready pod/scheduler-ok --timeout=90s
k -n resources-lab get pods -o wide
k -n resources-lab describe pod selector-miss
```

`scheduler-ok` has small resource requests and no intentionally impossible placement requirement. `selector-miss` requires:

```yaml
nodeSelector:
  learning.example.com/pool: not-present
```

No local Node has that label. Inspect the specific condition and event rather than interpreting Pending alone:

```bash
k -n resources-lab get pod selector-miss -o jsonpath='{.spec.nodeName}{"\n"}{.status.conditions}{"\n"}'
k get nodes --show-labels
```

Expect a `FailedScheduling` event saying the Node did not match the Pod's affinity/selector and that preemption is not helpful. Removing other Pods would not satisfy the missing label.

The CPU-overrequest fixture in [Lesson 20](20-requests-limits.md) demonstrates a different filter failure. Same broad symptom, different constraint.

## 5 · Tradeoffs and related concepts

| Approach | Benefit | Cost or gap |
| --- | --- | --- |
| Let the scheduler choose | Portable placement across feasible Nodes | Requires accurate budgets and constraints |
| Hard placement requirements | Enforces necessary compatibility or separation | Can leave work unscheduled when capacity/topology changes |
| Soft placement preferences | Allows graceful compromise | Does not guarantee the preferred placement |
| Direct `nodeName` | Explicit assignment for special cases | Bypasses scheduler checks; can interact badly with delayed storage binding |
| Add capacity | May provide more feasible space | Does not fix contradictory constraints automatically |

Ordinary scheduling assigns unscheduled Pods; it does not live-migrate running processes or continuously rebalance all existing Pods whenever a better Node appears. Controller-driven replacement, deliberate descheduling/rebalancing, and application recovery are separate mechanisms. [S1, S4]

Diagnose **feasible capacity for this workload**: a pool can have spare CPU yet zero Nodes satisfying a GPU, zone, taint, and affinity combination.

## 6 · Predict before checking

1. Can an assigned Pod still be Pending?
2. Can a preferred affinity rule rescue a Node that fails a required rule?
3. Can deleting lower-priority Pods fix a missing required Node label?
4. Does adding a better Node move every running Pod to it?

<details>
<summary>Check your reasoning</summary>

1. Yes. Startup work may still be incomplete.
2. No. Preferences rank feasible Nodes.
3. No. The label requirement remains unsatisfied.
4. No. Ordinary scheduling does not continuously migrate running Pods.

</details>

## Expected result

The small Pod is assigned to the local Node and becomes Ready; the selector-mismatch Pod stays Pending with an empty `spec.nodeName` and a `PodScheduled=False` / `Unschedulable` condition. Running-Pod migration and multi-node ranking are not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Kubernetes scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/) — assignment, feasibility, filtering, scoring, and binding.
- **[S2]** [Scheduling framework](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/) — plugins, cycles, and retries.
- **[S3]** [Pod priority and preemption](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/) — role and limits of preemption.
- **[S4]** [Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) — placement controls and execution-time scope.

**Next:** [Affinity and topology spread](23-affinity-topology.md) — define which placement relationships matter.
