# 11 · Pod lifecycle: identity, phases, container attempts, and termination

**Problem → separate state layers → diagnose the right boundary** · About 35 minutes

[Previous: Deployments and ReplicaSets](10-deployments-replicasets.md) · [Learning journey](../README.md) · [Next: probes and readiness](12-probes-readiness.md)

Canvas frame **11 · Pod lifecycle — identity, phases & termination**

**Analogy:** A Pod is like a parcel with one tracking identity and replaceable delivery attempts.

**Where it breaks:** A container restart preserves the Pod object while replacement creates a new Pod UID.

**Web thread:** Compare the `web` Pod UID with its container restart count to tell replacement from restart. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: one status word hides several different events

An operator says “the Pod restarted.” They might mean the application process exited and kubelet started another container in the same Pod. They might mean the controller deleted one Pod and created a replacement. Those events have different identities, causes, and consequences.

Likewise, `Running`, `CrashLoopBackOff`, `Terminating`, and `Ready=False` describe different layers of evidence. Treating them as one state machine leads to wrong diagnoses.

Kubernetes exposes **Pod identity, a coarse phase, container states, and conditions**. Read them together to determine whether work is waiting for placement, failing execution, retrying, becoming ready, or shutting down. [S1, S2]

## The visual model

![Pod lifecycle diagram: common Pod phase transitions, separate container states, Unknown as an observation problem, and the difference between restarting a container and replacing a Pod identity.](../diagrams/11-pod-lifecycle.png)

[Full-size diagram](../diagrams/11-pod-lifecycle.png) · [Vector SVG](../diagrams/11-pod-lifecycle.svg) · [Editable frame](../diagrams/11-pod-lifecycle.excalidraw)

The phase graph shows common progressions, not every event or an obligation for a watch client to observe each step. `Unknown` represents unavailable state information; it is not a required stage between Running and completion.

## 2 · Start with identity and assignment

A Pod has a name and a server-assigned UID. The UID identifies its incarnation. A Pod is scheduled once in its lifetime; an existing Pod does not move between Nodes. A controller can arrange a **replacement Pod**, which has a new UID even if a familiar name is reused. [S1]

Kubelet can start replacement containers within the same Pod according to restart policy. The container ID and restart count can change while the Pod UID remains the same. Container restarts are not a mechanism for preserving application memory or guaranteeing recovery of local container data. [S1]

| Observation | What to compare |
| --- | --- |
| Is this the same Pod object? | `metadata.uid` |
| Has its container been restarted? | Container `restartCount`, `containerID`, `state`, and `lastState` |
| Where is this Pod assigned? | `spec.nodeName` |
| Why did its process exit? | Container termination reason, exit code, logs, and events |
| Can it serve traffic? | Readiness-related observations and application evidence |

## 3 · Pod phase is deliberately coarse

| `.status.phase` | Meaning |
| --- | --- |
| **Pending** | Accepted by the system, but one or more containers are not ready to run; this includes time waiting for scheduling and image preparation |
| **Running** | Bound to a Node; containers have been created, and at least one is running, starting, or restarting |
| **Succeeded** | All containers terminated successfully and will not restart |
| **Failed** | All containers have terminated, at least one failed (non-zero exit or terminated by the system), and none will be restarted |
| **Unknown** | Pod state could not be obtained, typically due to communication problems with its Node |

Phase is a summary, not a complete health verdict or a comprehensive state-machine trace. A Running Pod can be unready or have a repeatedly failing container. A Pending Pod may already be assigned to a Node and be waiting for an image or another setup step. [S1]

`kubectl get pods` displays a human-oriented **STATUS** column. It can show useful reasons such as `CrashLoopBackOff`, or deletion status such as `Terminating`. Those strings are not additional values of `.status.phase`. Fetch the API field when that distinction matters. [S1]

## 4 · Container states and restart policy explain attempts

Each container is **Waiting**, **Running**, or **Terminated**. Waiting includes reasons such as image retrieval or retry backoff. Terminated state records information such as reason and exit code. `lastState` helps explain the previous attempt after another one starts. [S1]

For the ordinary containers in our lab, with no per-container overrides:

| Pod-level `restartPolicy` | Exit 0 | Nonzero exit |
| --- | --- | --- |
| `Always` | Restart | Restart |
| `OnFailure` | Do not restart for this successful completion | Restart |
| `Never` | Do not restart | Do not restart |

The default is `Always`. Repeated failures introduce backoff; the actual backoff behavior can depend on kubelet configuration and feature gates. `CrashLoopBackOff` describes that retry situation. Restarting a container does not fix its bad configuration or guarantee a useful outcome. [S1]

<details>
<summary>Advanced: sidecars and container restart rules</summary>

Kubernetes-native sidecars and supported container-level restart policies/rules have additional semantics. This lesson's Pods use ordinary app containers without those overrides, so the simple table applies to the lab. Do not apply it to every init, sidecar, or restart-rule configuration. [S1]

</details>

## 5 · Conditions answer more specific questions

Pod conditions include observations such as `PodScheduled`, `Initialized`, `ContainersReady`, and `Ready`. Current Kubernetes also reports `PodReadyToStartContainers` for sandbox/network preparation. Each condition has its own contract; `Initialized=True` alone does not mean an application is serving requests. [S1, S2]

`Ready` combines container readiness and any configured readiness gates. Therefore, a running container and a Ready Pod are different milestones. The next lesson shows how probes contribute to these observations and what happens to ordinary Service backend eligibility.

## 6 · Graceful deletion has a deadline

For ordinary graceful Pod deletion, reason about several related actions:

1. The API records the deletion request and grace information.
2. Node-local termination and control-plane endpoint updates proceed through their respective actors; do not assume one synchronous global sequence.
3. Kubelet runs a configured `preStop` hook when applicable; the termination grace countdown includes that hook's time.
4. The runtime normally sends `SIGTERM` (or the configured stop signal) to the container's main process. Applications must handle that signal and finish useful shutdown work within the remaining budget.
5. Remaining processes can be forcibly killed with `SIGKILL` when the grace period expires. [S1]

The usual default Pod grace period is 30 seconds. There are documented details for hook extensions, sidecars, stop signals, and force deletion. Use the actual Pod/container configuration when diagnosing behavior.

Graceful shutdown also needs application behavior: stop accepting new work, drain where appropriate, finish or safely abandon work, and persist necessary state. Other systems may observe readiness and termination asynchronously; their network-discovery behavior is covered in the connectivity lessons. A grace period is not an exactly-once processing guarantee. Force deletion can remove the API record without proving that an unreachable process has stopped. [S1]

## 7 · Lab: terminal work versus retrying work

```bash
# Run from the repository root; source this helper in each terminal.
source labs/08-12-application/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/lifecycle.yaml"
k -n visual-dev get pods -l app=lifecycle-sample -w
```

Stop the watch with Ctrl+C after the short examples have run. The standalone Pods use a small BusyBox container and deliberately different process outcomes:

| Pod | Policy | Command outcome | Expected observation |
| --- | --- | --- | --- |
| success-demo | Never | Exit 0 | Pod phase Succeeded |
| failure-demo | Never | Exit 7 | Pod phase Failed; terminated container exit code 7 |
| restart-demo | Always | Repeated exit 7 | Container retries/backoff; Pod phase can remain Running |

Inspect the actual fields:

```bash
k -n visual-dev get pod success-demo failure-demo restart-demo -o custom-columns=NAME:.metadata.name,UID:.metadata.uid,PHASE:.status.phase
k -n visual-dev get pod restart-demo -o yaml
k -n visual-dev describe pod restart-demo
k -n visual-dev logs restart-demo -c task --previous
```

Look at `state.waiting.reason`, `restartCount`, `lastState.terminated.exitCode`, conditions, and events. A watch can miss short-lived attempts; the API fields and previous-container logs provide additional evidence. [S1]

The examples are standalone Pods. There is no ReplicaSet to replace a deleted one. Compare that with the managed `web` Pods from the previous lesson.

Remove the intentional crash-loop example when finished:

```bash
k -n visual-dev delete pod restart-demo --ignore-not-found
```

Reapplying `lifecycle.yaml` recreates the crash-loop example for another experiment. The completed success/failure examples remain inspectable. Use Jobs when you need managed finite-work completion and retries; these bare Pods isolate lifecycle behavior for teaching.

## 8 · Tradeoffs and the next mechanisms

| What lifecycle reporting provides | What remains difficult | Related concept |
| --- | --- | --- |
| A coarse phase | Determining why progress stopped | Container state, conditions, events, and logs |
| Automatic container restart | Distinguishing recovery from endless retries | Restart-rate alerts, previous logs, and root-cause fixes |
| A stable Pod identity across attempts | Replacing work after a Pod or Node failure | Controllers, new Pod UIDs, placement, and durable state |
| Graceful termination | Coordination with traffic, dependencies, and unfinished work | Probes, endpoint draining, disruption policy, idempotence, and fencing where needed |
| Finite successful/failed completion | Scheduling and retrying an actual batch workload | Jobs and CronJobs |

Define what “recovered” means for the user or work item. A new process, a Ready Pod, and completed business work are separate outcomes.

## 9 · Predict before checking

1. Can `CrashLoopBackOff` appear while `.status.phase` is `Running`?
2. Must a container restart change the Pod UID?
3. Does `Pending` prove the scheduler has not assigned a Node?
4. Does deleting an unmanaged bare Pod cause kubelet to create a replacement Pod object?
5. Is all of `terminationGracePeriodSeconds` available after a long `preStop` hook?

<details>
<summary>Check your reasoning</summary>

1. Yes. Container retry state and Pod phase describe different layers.
2. No. A replacement container can run in the same Pod incarnation.
3. No. Check `nodeName`, events, and container setup state.
4. No. A workload controller would need to create a replacement; kubelet does not invent that desired workload.
5. No. Hook execution uses the grace budget, subject to the documented termination details.

</details>

## Expected result

`success-demo` reaches Succeeded, `failure-demo` reaches Failed with exit code 7, and `restart-demo` shows container retries while its Pod phase can remain Running. See the [Lesson 12](12-probes-readiness.md) lab for a container restart with an unchanged Pod UID.

[Recorded lab checks](../labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) — identity, scheduling, phases, container states, restart behavior and overrides, conditions, termination, and force deletion.
- **[S2]** [Pod API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/) and [Pods](https://kubernetes.io/docs/concepts/workloads/pods/) — specification, status, and execution unit.
- **[S3]** [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) — endpoint readiness, serving, and termination conditions.

**Next:** [probes and readiness](12-probes-readiness.md) — choose useful signals and attach the appropriate action to failure.
