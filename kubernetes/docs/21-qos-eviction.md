# 21 · QoS and eviction: classify budgets, distinguish failure paths

**Problem → classification → pressure and termination** · About 40 minutes

[Previous: CPU/memory budgets](20-requests-limits.md) · [Learning journey](../README.md) · [Next: scheduling](22-scheduling.md)

Canvas frame **21 · QoS & eviction — pressure and termination**

**Analogy:** QoS is like a priority category on a crowded flight, while eviction is the actual decision to remove someone.

**Where it breaks:** Kubernetes eviction ordering is not simply the three QoS classes in sequence.

**Web thread:** Trace whether a `web` interruption is container OOM, Node pressure, API eviction, or scheduling preemption. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: which work loses its place?

A Node has finite resources. Requests and limits describe workload budgets, but the Node can still face memory, disk, inode, or other pressure. The system may need to reclaim resources and interrupt work to remain functional.

Treating every interruption as “Kubernetes restarted it” hides the actor and the recovery contract. **QoS** classifies a Pod from admitted compute settings. **Eviction** terminates a Pod through a particular path. Classification, container OOM, Node-pressure eviction, scheduler preemption, and an API eviction are related but distinct. [S1–S4]

## The visual model

![QoS diagram: BestEffort, Burstable, and Guaranteed classification sits above three distinct termination paths—container OOM, kubelet Node-pressure eviction, and policy-controlled API eviction.](../diagrams/21-qos-eviction.png)

[Full-size diagram](../diagrams/21-qos-eviction.png) · [Vector SVG](../diagrams/21-qos-eviction.svg) · [Editable frame](../diagrams/21-qos-eviction.excalidraw)

## 2 · Derive QoS from the admitted resource settings

For ordinary container-level CPU/memory settings:

| Class | Classification |
| --- | --- |
| **Guaranteed** | Every container has positive CPU and memory requests and limits; each resource's request equals its limit |
| **Burstable** | Some CPU/memory request or limit exists, but the Pod does not meet Guaranteed criteria |
| **BestEffort** | No CPU/memory requests or limits are specified |

The class is reported as `status.qosClass`; it is not a label you set to buy a guarantee. One differently configured container can change the Pod's classification. Other resource types do not substitute for CPU/memory in these criteria. Current Pod-level resource features add documented classification rules; this lab uses the ordinary container-level case. [S1]

QoS is not application priority, and Guaranteed does not mean “cannot fail.” It does not exempt the container from its own memory limit or protect the Node from every system-level failure.

## 3 · Follow the actor before choosing a recovery action

| Event | Actor / unit affected | Important consequence |
| --- | --- | --- |
| Container memory OOM | Kernel enforcement; a container process terminates | Container restart policy governs another attempt; Pod UID may stay the same |
| Node-pressure eviction | Kubelet attempts reclamation, then can fail whole Pods | A workload controller may create a replacement; placement needs feasible capacity |
| API-initiated eviction | Eviction subresource applies policy-controlled termination | Respects configured PodDisruptionBudgets and termination grace contract |
| Scheduler preemption | Scheduling logic seeks room for higher-priority pending work | Different decision from kubelet pressure handling; QoS is not its priority ranking |

Node-pressure eviction does **not** honor a PodDisruptionBudget. Hard eviction thresholds can cause immediate termination; soft thresholds and grace settings have their own rules. A PDB protects a defined voluntary-disruption path, not every failure. [S2–S4]

### Why “BestEffort, then Burstable, then Guaranteed” is incomplete

The detailed Node-pressure documentation states that kubelet considers:

1. Whether resource use exceeds requests.
2. Pod Priority.
3. Resource use relative to requests.

It explicitly says kubelet does not use QoS class itself as the eviction ordering formula. QoS helps estimate likely behavior for resources such as memory, but disk pressure does not map onto CPU/memory QoS in the same way. Even Pods using below their requests can be selected when system daemons exceed reserved resources and the Node must preserve stability. [S2]

In an incident, read the actual signal, Pod priority, usage, and termination evidence; the three-class diagram alone cannot predict the victim.

## 4 · Lab: classify Pods, then perform an API eviction

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/qos.yaml"
k -n resources-lab get pods -o custom-columns=NAME:.metadata.name,QOS:.status.qosClass,PHASE:.status.phase
```

Compare [the fixtures](../labs/20-29-resources/qos.yaml) to the classification table. Then wait for the standalone BestEffort Pod and request its eviction:

```bash
k -n resources-lab wait --for=condition=Ready pod/qos-besteffort --timeout=90s
k create --raw /api/v1/namespaces/resources-lab/pods/qos-besteffort/eviction \
  -f "$COURSE_LAB/eviction.json"
k -n resources-lab wait --for=delete pod/qos-besteffort --timeout=60s
k -n resources-lab get pods
```

Eviction is a **Pod subresource**, not a standalone resource to create through ordinary kind discovery. This named Pod has no PDB and no owning workload controller. It disappears; a Deployment is not present to replace it. Applying the fixture again creates another Pod object.

This verifies API-initiated eviction only. It does not simulate low memory or establish a pressure eviction order. The bounded OOM in Lesson 20 is a separate observation.

## 5 · Tradeoffs and remaining problems

| Mechanism | Useful protection | Remaining responsibility |
| --- | --- | --- |
| Realistic requests | Placement and pressure decisions reflect intended needs | Measure usage and maintain capacity |
| Guaranteed classification | Stronger resource discipline | Limits, Node failure, application correctness, and recovery still matter |
| Pod priority | Expresses relative importance | Avoid priority inflation and understand preemption effects |
| PDB | Constrains covered voluntary eviction | Plan for involuntary failures and sufficient replacement capacity |
| Workload replacement | Restores desired workload membership | Replacement may remain Pending or lose unpersisted work |

Decide the recovery unit—request retry, container restart, Pod replacement, data restore, or member failover. No single mechanism above establishes availability.

## 6 · Predict before checking

1. Does the word Guaranteed exempt a container from its memory limit?
2. Does a PDB prevent Node-pressure eviction?
3. Does an evicted standalone Pod automatically return?
4. Does this lab's successful API eviction prove which Pod would be evicted first under memory pressure?

<details>
<summary>Check your reasoning</summary>

1. No.
2. No. The API eviction and Node-pressure paths have different contracts.
3. No. A suitable controller must maintain replacement intent.
4. No. That would require pressure-specific evidence and the relevant ranking inputs.

</details>

## Expected result

The three fixtures report BestEffort, Burstable, and Guaranteed respectively; the standalone BestEffort Pod is deleted through the Eviction API and is not replaced. No Node-pressure experiment is performed. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Pod QoS classes](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/) — classification and scope.
- **[S2]** [Node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/) — signals, reclamation, ranking, and grace/PDB behavior.
- **[S3]** [API-initiated eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/) — subresource and policy checks.
- **[S4]** [Pod priority and preemption](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/) — scheduler priority and limits of preemption.

**Next:** [Scheduling](22-scheduling.md) — choose a feasible Node for an unscheduled Pod.
