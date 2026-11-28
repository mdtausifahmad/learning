# 37 · Pod autoscaling: replicas and resource size

**Problem → measured demand → coordinated count and size decisions** · About 45 minutes

[Previous: debugging](36-debugging.md) · [Learning journey](../README.md) · [Next: node autoscaling](38-node-autoscaling.md)

Canvas frame **37 · Pod autoscaling — replicas and resource size**

## 1 · The problem: yesterday's capacity choice does not fit today's demand

The fixed `web` replica count and resource requests were chosen for an earlier load. More independent requests might benefit from more replicas; an individual replica with an insufficient memory budget might instead need more resources. Manually adjusting both after every demand change is slow and inconsistent.

**HorizontalPodAutoscaler (HPA)** changes the desired replica count of a scalable workload. **VerticalPodAutoscaler (VPA)** recommends or updates container resource settings through separately installed components. Both need measurements, policy and feasible capacity. [S1–S4]

**Analogy:** HPA adds checkout counters; VPA changes the equipment and workspace allocated to each counter.

**Where it breaks:** Counters share dependencies and space. Adding or enlarging them cannot fix every bottleneck, and the feedback loops can influence each other.

**Web thread:** HPA updates the Deployment's scale intent; the Deployment and ReplicaSet controllers still create Pods. Scheduling, startup and readiness remain necessary. VPA changes resource budgets, affecting the placement reasoning from Lesson 20.

## The visual model

![HPA changes replica intent through the scale subresource; VPA recommends or applies resource changes through its own components. Both depend on valid measurements and coordinated policy.](../diagrams/markdown/37-pod-autoscaling.png)

[Full-size diagram](../diagrams/markdown/37-pod-autoscaling.png) · [Vector SVG](../diagrams/37-pod-autoscaling.svg) · [Editable frame](../diagrams/37-pod-autoscaling.excalidraw)

## 2 · HPA: close a loop around replica count

HPA periodically reads configured metrics, computes a desired replica count and updates the target's scale subresource within configured bounds. It does not directly launch containers. The usual simplified model is: [S1]

```text
desiredReplicas = ceil(currentReplicas × currentMetric / targetMetric)
```

For two replicas averaging 90% CPU utilization against a 60% target, the simplified recommendation is three. Actual decisions also consider tolerance, missing measurements, readiness/startup handling, min/max replicas, stabilization and scaling-rate policies. This formula alone is not a complete implementation. [S1]

For CPU `averageUtilization`, the denominator is the CPU **request**, not the CPU limit or the Node's total cores. A container consuming 30m with a 50m request is at 60%; the same 30m with a 100m request is at 30%. If relevant requests are missing, the utilization calculation can be undefined and prevent action for that metric. [S1]

`autoscaling/v2` supports resource, container-resource, custom and external metric sources. CPU signals need a compatible resource-metrics provider; custom/external metrics need corresponding API adapters. With multiple metrics, HPA considers their replica recommendations and normally selects the largest; errors can inhibit a proposed scale-down. Inspect status rather than assuming a stored HPA is working. [S1]

**Version note, checked 22 November 2026:** although Metrics API v1 is stable in Kubernetes v1.37 and kubectl supports it, the current HPA documentation still requires `metrics.k8s.io/v1beta1` for resource metrics. Validate the actual provider and consumer versions. [S1, S5]

## 3 · VPA: recommend or apply resource settings

VPA is not built into the default Kubernetes installation. Its CRD and components include a recommender, updater and admission controller. Usage history informs recommendations; policy determines whether and how changes are applied. Limits can also be controlled depending on `controlledValues`. [S3, S4]

| `updateMode` | Intended behavior |
| --- | --- |
| `Off` | Produce recommendations; do not automatically change Pod resources |
| `Initial` | Assign resources at Pod creation; do not change them during that Pod's lifetime |
| `Recreate` | Assign at creation and update existing work by eviction/recreation when permitted |
| `InPlaceOrRecreate` | Attempt in-place changes; fall back to recreation if needed and supported |
| `InPlace` | Attempt only in-place changes, with required VPA/cluster support; no eviction fallback |

Support depends on installed VPA/Kubernetes versions, enabled features and workload resize constraints. **VPA does not always recreate Pods.** The current official VPA API lists `Recreate` as the default and deprecates the ambiguous `Auto` update mode. Specify the mode deliberately and check the installed API. This is separate from a container policy's similarly named `mode` field. [S4]

The [example VPA](../labs/30-38-operations/vpa-example.yaml) uses updateMode Off, RequestsOnly and bounded recommendations. It is an explanatory manifest for a cluster with VPA installed; this course cluster lacks the VPA API.

## 4 · Lab: distinguish accepted intent from working actuation

After [shared setup](../labs/30-38-operations/README.md):

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/autoscale-web.yaml"
k -n operations-lab rollout status deployment/autoscale-web --timeout=120s
k apply -f "$COURSE_LAB/hpa.yaml"
k -n operations-lab get hpa autoscale-web
k -n operations-lab describe hpa autoscale-web
k -n operations-lab get hpa autoscale-web -o jsonpath='{.status.conditions}{"\n"}'
k get apiservices
k api-resources --api-group=autoscaling.k8s.io
```

Allow a controller sync before reading conditions. The HPA bounds replicas to one through three and targets 60% CPU utilization. In the recorded environment it reports ScalingActive false, reason `FailedGetResourceMetric`, because the provider is absent. Do not create load and interpret the lack of scaling as proof that the application needs no capacity.

Remove HPA before a separate **manual request-change experiment**:

```bash
k -n operations-lab delete hpa autoscale-web
k apply -f "$COURSE_LAB/autoscale-request-b.yaml"
k -n operations-lab rollout status deployment/autoscale-web --timeout=120s
k -n operations-lab get deployment autoscale-web \
  -o jsonpath='{.spec.template.spec.containers[0].resources.requests.cpu}{"\n"}'
```

This explicitly changes the CPU request from 20m to 40m in the Deployment template. It is a manual rollout, **not a VPA recommendation, resize or actuation**. Use the 30m/50m/100m arithmetic example above to reason about denominator coupling; actual process CPU was not held constant in this lab.

```bash
python3 scripts/verify-operation-lessons.py --section pod_autoscaling
```

For a future fully instrumented experiment, use the [official HPA walkthrough](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/) after installing a compatible provider. Acceptance criteria should include fresh measurements, valid HPA conditions, changed replica intent, Ready added capacity and improved user outcomes. VPA needs its own installed components and separate recommendation/update evidence. [S2–S4]

## 5 · Tradeoffs and interacting loops

| Choice | Cost or failure mode | Related mitigation |
| --- | --- | --- |
| Add replicas | More dependency connections, no guaranteed linear throughput | Load tests and downstream capacity budgets |
| Increase requests | Larger Pods may no longer fit Nodes | Scheduling and node autoscaling |
| React quickly | Oscillation or transient overreaction | Stabilization, rate policies and suitable signals |
| Use CPU utilization | Request changes alter the signal even at constant usage | Coordinate VPA/HPA metrics and ownership |
| Run multiple configuration actors | Manifest application can reset replicas or resource fields | Explicit field ownership in delivery/GitOps |
| Depend on reactive scaling | Measurement, provisioning and warmup delays | Minimum capacity, headroom and admission/backpressure |

At staff level, write down **sensor → decision → actuator → delay → success signal** for every loop. Avoid independently tuning HPA and VPA against the same changing CPU denominator. A recommendation, an API update, a scheduled Pod and useful serving capacity are separate milestones.

## 6 · Predict before checking

1. Requests double while actual CPU remains constant. What happens to request-based utilization?
2. Does an accepted HPA object prove it can read metrics?
3. Does VPA Off resize Pods?
4. Does HPA create Nodes if new replicas remain Pending?

<details>
<summary>Check your reasoning</summary>

1. It halves for the corresponding request-based measurement.
2. No. Inspect conditions, measurements and changed scale intent.
3. No. It only recommends.
4. No. Node provisioning is a separate integration.

</details>

## Expected result and observed scope

On **22 November 2026**, HPA was accepted but ScalingActive was false with FailedGetResourceMetric. The provider and VPA API were absent. HPA was removed after observation. A manual template change set CPU requests to 40m. HPA replica scaling, VPA recommendations and VPA updates were not tested. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Horizontal Pod autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) — metrics, formula, conditions, stabilization and compatibility.
- **[S2]** [HPA walkthrough](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/) — provider prerequisites and a complete scaling experiment.
- **[S3]** [Vertical Pod autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/vertical-pod-autoscale/) — components and resource adjustment.
- **[S4]** [Official VPA API](https://github.com/kubernetes/autoscaler/blob/master/vertical-pod-autoscaler/docs/api.md) — modes, defaults, policies and feature requirements. This is the official Kubernetes autoscaler project; match its documentation to the installed release.
- **[S5]** [Resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) — Metrics API and consumers.

**Next:** [Node autoscaling](38-node-autoscaling.md) — meet additional workload demand with feasible machine supply.
