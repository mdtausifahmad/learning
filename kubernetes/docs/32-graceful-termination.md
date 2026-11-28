# 32 · Graceful termination: withdraw, drain, stop

**Problem → coordinated withdrawal → bounded completion** · About 40 minutes

[Previous: rollbacks](31-rollbacks.md) · [Learning journey](../README.md) · [Next: disruption budgets](33-disruption-budgets.md)

Canvas frame **32 · Graceful termination — withdraw, drain, stop**

## 1 · The problem: replacement can interrupt useful work

A `web` Pod receives a request that takes four seconds. A rollout, scale-down, or maintenance operation starts deleting the Pod before that request finishes. Abruptly killing the process can drop the response, while accepting fresh work forever prevents shutdown from completing.

Graceful termination gives the application a bounded opportunity to withdraw from service, finish work, and exit. Kubernetes coordinates lifecycle actions; the application must implement the protocol for its connections and side effects. [S1–S3]

**Analogy:** A shop closes its entrance while finishing purchases already at the counters.

**Where it breaks:** Every entrance does not receive the closure notice simultaneously. Existing connections and clients may keep sending work.

**Web thread:** The Deployment controls replacement; kubelet handles local shutdown; EndpointSlices and network implementations propagate backend changes. These are asynchronous paths.

## The visual model

![Graceful termination has a process lane for deletion, preStop, the stop signal and exit, alongside a separate asynchronous traffic-withdrawal lane.](../diagrams/markdown/32-graceful-termination.png)

[Full-size diagram](../diagrams/markdown/32-graceful-termination.png) · [Vector SVG](../diagrams/32-graceful-termination.svg) · [Editable frame](../diagrams/32-graceful-termination.excalidraw)

## 2 · Two lanes, one shutdown budget

When graceful deletion is accepted, the API records deletion intent and the grace period. The kubelet observes that intent and begins local termination. The normal grace period defaults to 30 seconds; this lab explicitly uses 15. [S1]

| Process lane | Traffic lane |
| --- | --- |
| Run an applicable `preStop` hook before requesting the container stop | EndpointSlice state reflects termination asynchronously |
| Send the configured stop signal, normally SIGTERM | Terminating endpoints have `ready: false`; `serving` can separately express drain-related readiness |
| Let the application finish bounded work and exit | Consumers propagate changes according to their implementation |
| Force termination if the process does not finish within the allowed shutdown procedure | Established connections still require protocol/application handling |

The **grace countdown includes the preStop hook**. A ten-second hook does not leave another full fifteen seconds for application shutdown. Kubernetes documents a small one-off extension for an over-running preStop hook; design to the configured budget instead of depending on that exception. [S1]

Lifecycle hook delivery is intended to be at least once, so make hook effects safe to repeat. A hook can fail. Hook completion is not proof that every proxy stopped routing to the Pod. The normal stop signal can be affected by image/runtime configuration and version-dependent Kubernetes signal settings; verify the actual signal your main process receives. [S1, S2]

Our application first marks itself unready but briefly continues bounded serving during propagation. On SIGTERM it stops accepting through the main loop and waits for active handlers. Other protocols may need connection draining, queue-consumer cancellation, lease release, or checkpointing. Arbitrary application containers should not assume a useful shutdown order; native sidecars have additional lifecycle ordering rules. [S1]

## 3 · Lab: finish a request while deleting its Pod

Run the [shared setup](../labs/30-38-operations/README.md), then from the repository root:

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/drain-web.yaml"
k -n operations-lab rollout status deployment/drain-web --timeout=120s
DRAIN_POD="$(course_ops_pod drain-web)"
k -n operations-lab logs "$DRAIN_POD" -f --timestamps
```

Keep the log stream open. In another terminal, source the helper and resolve the same Pod before deletion:

```bash
source labs/30-38-operations/env.sh
DRAIN_POD="$(course_ops_pod drain-web)"
DRAIN_IP="$(k -n operations-lab get pod "$DRAIN_POD" -o jsonpath='{.status.podIP}')"
k -n operations-lab exec client -- wget -qO- -T 12 "http://$DRAIN_IP:8080/slow?seconds=4"
```

As soon as the log stream shows `slow_started`, delete that Pod from a third terminal with the helper sourced:

```bash
DRAIN_POD="$(course_ops_pod drain-web)"
k -n operations-lab delete pod "$DRAIN_POD"
k -n operations-lab rollout status deployment/drain-web --timeout=120s
```

A manual timing miss is possible. The verifier synchronizes on `slow_started` before deleting, and also polls EndpointSlices:

```bash
python3 scripts/verify-operation-lessons.py --section graceful_termination
```

Read [the application](../labs/30-38-operations/app.py) alongside [the lifecycle configuration](../labs/30-38-operations/drain-web.yaml). The hook calls `/drain` and waits two seconds; that wait illustrates a propagation allowance, **not proof of global routing convergence**. The direct Pod request tests an already admitted handler; it does not validate every load balancer's connection behavior.

## 4 · Tradeoffs and remaining problems

| Choice | Cost or limit | Related solution |
| --- | --- | --- |
| Longer grace | More terminating overlap and slower replacement | Capacity planning and bounded requests |
| Stop admitting fresh work | Clients may need retries during propagation | Retry budgets, backoff and idempotency |
| Finish an in-flight operation | A lost response can hide an already committed effect | Durable business state and deduplication |
| Use preStop | Hooks can fail or repeat | Repeat-safe hooks and application signal handling |
| Depend on graceful exit | Node loss or forced deletion can bypass the intended path | Replication, recovery and checkpointing |

At staff level, define budgets for traffic withdrawal, maximum request/work duration, application exit, and replacement readiness. Test connection reuse and interrupted side effects under realistic dependencies. “SIGTERM handled” alone does not establish an end-to-end availability guarantee.

## 5 · Predict before checking

1. Can a ten-second preStop plus eight-second shutdown reliably fit a fifteen-second grace period?
2. Does a terminating endpoint prove all existing connections disappeared?
3. Does the replacement Pod keep the deleted Pod's UID?
4. Does graceful termination guarantee exactly-once business effects?

<details>
<summary>Check your reasoning</summary>

1. No. Both consume the shutdown budget.
2. No. Endpoint observation, routing propagation and existing connections differ.
3. No. It is a new API object.
4. No. Handle retries and uncertain outcomes at the application boundary.

</details>

## Expected result and observed scope

On **22 November 2026**, the four-second in-flight request completed; logs showed `drain_requested`, then `stop_signal_received`, then `shutdown_complete`. A terminating endpoint was observed and the replacement had a new UID. The configured grace was 15 seconds. Node failure, forced deletion, external load balancers and duplicate business effects were not tested. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/) — grace, signals, forced termination and sidecar ordering.
- **[S2]** [Container lifecycle hooks](https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/) — preStop timing, failures and delivery semantics.
- **[S3]** [Pods and endpoint termination flow](https://kubernetes.io/docs/tutorials/services/pods-and-endpoint-termination-flow/) — terminating, ready and serving endpoint conditions.

**Next:** [Disruption budgets](33-disruption-budgets.md) — decide whether a voluntary eviction may begin.
