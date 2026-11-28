# 29 · DaemonSets: one agent per eligible Node

**Problem → Node coverage → controller-managed local agents** · About 35 minutes

[Previous: CronJobs](28-cronjobs.md) · [Learning journey](../README.md)

Canvas frame **29 · DaemonSets — one agent per eligible Node**

After this lesson, use the [stage synthesis](20-29-synthesis.md) to connect resource decisions to Node failure and replacement.

**Analogy:** A DaemonSet is like assigning one local facilities agent to every eligible building.

**Where it breaks:** Eligibility, capacity, and rollout behavior can change which Nodes actually run an agent.

**Web thread:** A node-level agent may support the `web` platform, but it is not another replica of the web application. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: the right count is the number of machines

A log collector or Node monitoring agent should run beside workloads on each intended Node. As Nodes join or leave, the agent population should follow them. Setting a Deployment's replica count to today's Node count does not establish that placement relationship.

A **DaemonSet** reconciles Node coverage: it maintains a Pod on every eligible Node, or a selected subset. It is useful for Node-local facilities such as logging, monitoring, networking, or storage agents. The desired membership is tied to Nodes rather than interchangeable replica count or calendar occurrences. [S1]

## The visual model

![DaemonSet diagram: eligible Linux Nodes each receive an agent Pod while an excluded Node has no desired agent. The controller maintains Node membership and the default scheduler normally handles assignment.](../diagrams/markdown/29-daemonsets.png)

[Full-size diagram](../diagrams/markdown/29-daemonsets.png) · [Vector SVG](../diagrams/29-daemonsets.svg) · [Editable frame](../diagrams/29-daemonsets.excalidraw)

The three-Node fleet illustrates the contract. The local lab has one eligible Node.

## 2 · Distinguish workload objectives

| Workload | Desired result |
| --- | --- |
| Deployment | A chosen number of interchangeable replicas |
| StatefulSet | Stable logical members, with associated identity/storage behavior |
| Job | Finite work reaches a completion condition |
| CronJob | A recurring schedule creates Jobs |
| DaemonSet | Each eligible Node has the intended local agent |

A DaemonSet has no ordinary `replicas` field controlling this count. Node selectors and affinity define intended Nodes; taints, tolerations, resources, and startup conditions still affect execution. “Desired on every eligible Node” does not mean every Pod is instantly Running and Ready. [S1]

The lab's [fixture](../labs/20-29-resources/daemonset.yaml), trimmed to the essentials:

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-observer
spec:                          # no replicas field
  selector:
    matchLabels: {app: node-observer}
  template:
    metadata:
      labels: {app: node-observer}
    spec:
      nodeSelector:
        kubernetes.io/os: linux  # defines which Nodes are eligible
      containers:
      - name: app
        image: docker.io/library/busybox:1.37.0
        command: [sh, -c, sleep 86400]
        env:
        - name: NODE_NAME
          valueFrom:
            fieldRef: {fieldPath: spec.nodeName}
```

## 3 · Architecture fit: controller membership, scheduler assignment

The DaemonSet controller evaluates eligible Nodes and creates targeted Pods. The default scheduler normally takes over to bind those Pods. The controller places Node-specific affinity on generated Pods, so do not assume the template is copied without placement adjustments. [S1]

The scheduler/kubelet path still matters. Insufficient resources, incompatible images, mount failures, or failed readiness can leave coverage below the desired state. Inspect the missing boundary rather than concluding that the controller ignored the Node.

DaemonSet Pods receive certain tolerations automatically to support infrastructure operation under documented Node conditions. That is not an automatic tolerance of every custom taint or every control-plane placement restriction. Add deliberate tolerations only where the agent belongs. [S1, S2]

One practical consequence: DaemonSet Pods tolerate `node.kubernetes.io/unschedulable:NoSchedule`, so **cordoning a Node does not stop its DaemonSet Pods** from being scheduled there. Draining usually needs `kubectl drain --ignore-daemonsets`. [S1]

## 4 · Lab: replace one agent and inspect coverage

The [fixture](../labs/20-29-resources/daemonset.yaml) is an unprivileged BusyBox process that demonstrates Node coverage, not real log collection. It needs no host networking or filesystem mount.

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/daemonset.yaml"
k -n resources-lab rollout status daemonset/node-observer --timeout=120s
k -n resources-lab get daemonset node-observer
k -n resources-lab get pods -l app=node-observer -o wide
```

Inspect the coverage counters:

```bash
k -n resources-lab get daemonset node-observer -o jsonpath='{.status.desiredNumberScheduled}{" desired\n"}{.status.currentNumberScheduled}{" current\n"}{.status.numberReady}{" ready\n"}{.status.numberAvailable}{" available\n"}'
LAB_AGENT="$(course_resource_pod node-observer)"
k -n resources-lab exec "$LAB_AGENT" -- printenv NODE_NAME
OLD_UID="$(k -n resources-lab get pod "$LAB_AGENT" -o jsonpath='{.metadata.uid}')"
k -n resources-lab delete pod "$LAB_AGENT"
LAB_AGENT="$(course_replacement_pod node-observer "$OLD_UID")"
k -n resources-lab get pod "$LAB_AGENT" -o wide
echo "old=$OLD_UID new=$(k -n resources-lab get pod "$LAB_AGENT" -o jsonpath='{.metadata.uid}')"
```

The controller creates another Pod for that Node. The new UID distinguishes replacement from a container restart. The Pod name can change; this is not StatefulSet member identity. Adding/removing Nodes is not exercised here. In a suitable multi-node experiment, a newly eligible Node should cause desired coverage to expand; inspect resources and placement if actual readiness lags.

## 5 · Change, permissions, and operational cost

DaemonSet update strategies include RollingUpdate and OnDelete. RollingUpdate manages template changes according to its update settings; OnDelete leaves existing Pods until they are deleted. An infrastructure-agent rollout can affect observability, networking, or storage on many machines, so its disruption behavior belongs in the platform change plan. [S1]

Budget the fleet-wide cost. A 100m CPU request across 100 eligible Nodes accounts for 10 CPU units of agent requests before application workloads. Memory and other overhead multiply too. Several individually small agents can materially reduce allocatable application capacity.

Some real Node agents need powerful access, but those permissions follow from the specific function, not from the DaemonSet kind itself. Grant only required privileges and mounts. A sleeping teaching agent does not need the privilege model of a production network/storage plugin.

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Agent follows eligible Nodes | Agent on a failed host may stop reporting | External health detection and durable telemetry |
| Controller restores deleted Pod | Agent readiness can still fail | Resource budgeting, rollout checks, and diagnostics |
| Node-local observation | Application-level outcome remains unknown | Service-level logs, metrics, probes, and synthetic checks |
| Fleet-wide deployment | Bad rollout can affect many Nodes | Controlled updates, compatibility testing, and recovery |

Separate **coverage**, **readiness**, and **useful output**: a Ready collector may still fail to deliver logs, and a Node-local monitor cannot report its own host's disappearance.

## 6 · Predict before checking

1. Which controller expresses three HTTP replicas on one Node: Deployment or DaemonSet?
2. If a new Node becomes eligible, what should the DaemonSet controller do?
3. Does the DaemonSet kind imply privileged host access?
4. Does a Ready log agent prove logs reached the destination?

<details>
<summary>Check your reasoning</summary>

1. Deployment. DaemonSet follows eligible Nodes rather than an arbitrary replica count.
2. Create the intended local agent Pod, subject to actual scheduling/startup progress.
3. No. Permissions must follow the agent's needs.
4. No. Verify useful output across the collection pipeline.

</details>

## Expected result

`desiredNumberScheduled`, `numberReady`, and `numberAvailable` are all `1` on the single eligible Node; deleting the agent yields a Ready replacement with a different UID. No privileged access or host mounts are used. Node addition/removal and real telemetry collection are not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) — membership, placement, generated affinity/tolerations, status, and update strategies.
- **[S2]** [Taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) — eligibility and residence effects.

**Next:** [Rolling updates](30-rolling-updates.md) — revisit safe change with readiness, spare capacity, configuration compatibility, and recovery.
