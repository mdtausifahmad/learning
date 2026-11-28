# 20 · CPU/memory requests and limits

**Problem → placement budget → runtime boundary** · About 40 minutes

[Previous: Secrets](19-secrets.md) · [Learning journey](../README.md) · [Next: QoS and eviction](21-qos-eviction.md)

Canvas frame **20 · CPU & memory — requests and limits**

**Analogy:** A request is like reserving a seat; a limit is like a speed limiter once the trip begins.

**Where it breaks:** CPU and memory limits have different enforcement and failure behavior.

**Web thread:** Size `web` for placement and runtime separately. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: a shared machine has finite capacity

Several applications share a Node. One becomes CPU hungry; another allocates memory unexpectedly. How much work should the scheduler admit, and how should the machine constrain a container once it runs?

Looking at current usage alone is insufficient: an idle application can become busy a moment later. Giving every container an entire machine avoids some contention but wastes capacity. Kubernetes separates **requests**, used when accounting for placement, from **limits**, enforced during execution. These are two different questions. [S1]

## The visual model

![CPU and memory diagram: the scheduler compares requests with Node allocatable capacity; after feasible assignment, kubelet and the runtime configure kernel limits, with CPU throttling and reactive memory OOM enforcement.](../diagrams/20-requests-limits.png)

[Full-size diagram](../diagrams/20-requests-limits.png) · [Vector SVG](../diagrams/20-requests-limits.svg) · [Editable frame](../diagrams/20-requests-limits.excalidraw)

The numbers illustrate a scheduling decision. They are not a snapshot of every resource consumed by the local cluster.

## 2 · Read the resource contract

```yaml
resources:
  requests:
    cpu: 250m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 256Mi
```

| Field | Purpose | Common wrong inference |
| --- | --- | --- |
| CPU request | Placement accounting and CPU allocation under contention | A request is the maximum CPU the container can ever use |
| Memory request | Placement accounting and input to pressure handling | Kubernetes has already filled that much RAM with application data |
| CPU limit | Constrains CPU time; Linux normally enforces it through throttling | Exceeding the CPU allowance causes a memory OOM kill |
| Memory limit | Kernel memory boundary with reactive OOM enforcement | Crossing it produces a graceful application shutdown at an exact instant |

Use above a request is possible when resources are available, subject to limits and platform behavior. A request is not a runtime ceiling. CPU time can be delayed; reclaiming memory cannot generally be handled by simply pausing every allocation indefinitely. The enforcement behavior differs. [S1]

**Units matter:** `1000m` CPU equals one CPU unit; `500m` is half a CPU, not 500 cores. Memory `Mi` is binary mebibytes; `M` is decimal megabytes. `400m` memory means 0.4 bytes, not 400 MiB. [S1]

If a limit is supplied without a request and admission has not supplied another default, Kubernetes copies that limit into the request. A LimitRange or other admission mechanism can apply defaults or constraints. Inspect the **admitted object**, not just the YAML you submitted. [S1, S2]

## 3 · Architecture fit: count before binding, enforce after binding

The API records resource settings. The scheduler checks the Pod's effective requests against Node **allocatable** resources and already allocated requests. It does not simply ask whether the Node looks idle. Kubelet and the container runtime configure enforcement; on Linux the kernel uses cgroups. [S1]

For our ordinary single-container fixtures, the container request supplies the relevant compute budget. For general Pods, account for all application containers, init-container behavior, Pod overhead, and enabled Pod-level resource features. Blindly adding only the main container's settings understates the workload.

> **Optional advanced note:** Pod-level resources and Linux cgroup v2 MemoryQoS are version/feature-dependent. Do not claim Kubernetes can never provide memory protection; this lab uses container-level settings only. [S1, S3]

## 4 · Lab: admission to a Node versus bounded runtime failure

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/resources.yaml"
k -n resources-lab get pods -o wide
k -n resources-lab describe pod request-too-large
```

The intentionally oversized request asks for **1000 CPU units**, while the local Node has 2 allocatable CPU units. It cannot fit. That request does not allocate or burn 1000 CPUs; it keeps the Pod unscheduled.

`limited-reader` sleeps with a `100m` CPU limit and `32Mi` memory limit. On this Linux cgroup v2 lab:

```bash
k -n resources-lab wait --for=condition=Ready pod/limited-reader --timeout=60s
k -n resources-lab exec limited-reader -- cat /sys/fs/cgroup/cpu.max
k -n resources-lab exec limited-reader -- cat /sys/fs/cgroup/memory.max
k -n resources-lab wait pod/bounded-oom --timeout=60s \
  --for=jsonpath='{.status.containerStatuses[0].state.terminated.reason}'=OOMKilled
```

Expect a CPU quota/period of `10000 100000` (0.1 CPU) and a memory boundary of `33554432` bytes (32 MiB). These paths and formats are Linux cgroup v2 details, not a universal Kubernetes API.

`bounded-oom` writes into a memory-backed `emptyDir` while constrained by a 32 MiB container memory limit. The writer is the container's main process; it terminated as `OOMKilled`. The experiment deliberately stays small and does not induce Node-wide pressure. It uses `restartPolicy: Never`, so you can inspect the completed attempt.

## 5 · Tradeoffs and what solves the remaining problem

| Decision | Benefit / cost | Related mechanism |
| --- | --- | --- |
| Increase requests | More realistic capacity accounting; potentially fewer schedulable Pods | Measurement, capacity planning, and node autoscaling |
| Reduce requests aggressively | Higher apparent packing density; more contention and pressure risk | QoS/eviction analysis and realistic load tests |
| Set a tight CPU limit | Limits consumption; may increase latency through throttling | Workload-specific limit policy and performance evidence |
| Set a tight memory limit | Bounds exposure; can terminate useful work during peaks | Headroom, profiling, retries, and replica design |
| Leave settings unspecified | Fewer explicit assumptions; defaults and shared contention still apply | LimitRange, ResourceQuota, and admission policy |

Size from representative peaks, including sidecars. A quiet startup does not prove a safe production memory limit.

## 6 · Predict before checking

1. Requests fill a Node, but measured CPU usage is low. Must another Pod fit?
2. Is using more than a request always a violation?
3. Does exceeding CPU allowance mean an OOM kill?
4. Does a memory OOM prove kubelet evicted the entire Pod for Node pressure?

<details>
<summary>Check your reasoning</summary>

1. No. Placement accounts for requests and all other constraints.
2. No. Available resources may be used above the request within applicable boundaries.
3. No. CPU and memory enforcement differ.
4. No. Container OOM and Node-pressure Pod eviction are different paths.

</details>

## Expected result

`request-too-large` stays Pending with an `Insufficient cpu` scheduling event; `limited-reader` shows the cgroup boundaries above; `bounded-oom` ends `OOMKilled`. CPU throttling performance and Node-wide pressure are not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Resource management for Pods and containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) — requests, limits, units, enforcement, defaulting, and Pod resource accounting.
- **[S2]** [Limit ranges](https://kubernetes.io/docs/concepts/policy/limit-range/) — admission defaults and constraints.
- **[S3]** [Pod Quality of Service classes](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/) — current MemoryQoS feature/configuration distinctions.

**Next:** [QoS and eviction](21-qos-eviction.md) — understand classification and the actors that interrupt work.
