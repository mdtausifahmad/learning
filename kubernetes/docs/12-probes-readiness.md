# 12 · Probes and readiness: start, route, and restart

**Problem → choose a signal → choose its consequence** · About 40 minutes

[Previous: Pod lifecycle](11-pod-lifecycle.md) · [Learning journey](../README.md)

Canvas frame **12 · Probes & readiness — start, route, restart**

After this lesson, use the [stage synthesis](08-12-synthesis.md) to trace the managed `web` workload from namespace to Pod signals.

**Analogy:** A startup check is a loading gate, readiness is an open-for-work sign, and liveness is a request to recover a stuck process.

**Where it breaks:** Probe results are delayed observations, not proof of end-to-end user success.

**Web thread:** Use different probe questions for `web` startup, ability to serve, and recoverable failure. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: a process exists, but can we use it?

The process is running, yet it is still loading data. Later it cannot serve new requests because a dependency is unavailable. In a different failure, it is deadlocked and would recover if restarted.

A process-exists check cannot distinguish those situations. Restarting every unready instance can make an outage worse. Sending traffic to every running instance can expose users to predictable failures.

Kubernetes container probes address three questions with different consequences: **startup** asks whether initialization completed; **readiness** asks whether the instance can accept traffic; **liveness** asks whether the container should be terminated and recovered according to restart policy. The kubelet performs these configured checks. [S1, S2]

## The visual model

![Probes diagram: startup gates readiness and liveness; readiness reports whether the application can serve, while liveness can cause a container restart according to policy.](../diagrams/12-probes-readiness.png)

[Full-size diagram](../diagrams/12-probes-readiness.png) · [Vector SVG](../diagrams/12-probes-readiness.svg) · [Editable frame](../diagrams/12-probes-readiness.excalidraw)

Read the three questions before following their actions. This lesson focuses on probe and Pod signals; the later connectivity lessons explain how other systems consume readiness.

## 2 · Three probes, three contracts

| Probe | Question | What failure does |
| --- | --- | --- |
| **Startup** | Has this container completed startup? | Until success, configured liveness and readiness probes do not run. Reaching its failure threshold causes termination, followed by restart-policy handling. |
| **Readiness** | Can this container serve now? | Reports not ready after the configured failure threshold. This failure alone does not restart the container. |
| **Liveness** | Is this container in a state where termination/restart is the appropriate recovery? | Reaching its failure threshold causes termination, followed by restart-policy handling. |

Under our lab's ordinary `restartPolicy: Always`, liveness failure restarts the container. That is normally a new container attempt within the same Pod UID, not the creation of a replacement Pod object. [S1, S2]

Readiness can fail and recover repeatedly over the lifetime of the same Pod. Startup is a gate for each container startup; it is not a substitute for ongoing readiness or liveness checks. Without a configured readiness probe, Kubernetes cannot infer the application-specific readiness check you wished existed. [S1, S2]

### Probe methods measure different things

| Method | Success evidence | Limitation |
| --- | --- | --- |
| HTTP | Response status in the documented successful range, 200–399 | A shallow endpoint can return success while useful work fails |
| TCP | A connection can be established to the specified port | An accepting socket does not prove the application can complete requests |
| Exec | Command exits with code 0 | Starts a process for each check; implementation and overhead matter |
| gRPC | The supported health-check protocol reports healthy | Requires a compatible application endpoint and supported configuration |

Pick the method and semantics for the question. A successful TCP connection can be adequate for one startup boundary and insufficient for a business-critical readiness decision. [S1]

## 3 · Architecture fit: a readiness report must reach a consumer

1. The Pod spec contains probe configuration.
2. Kubelet evaluates container probes and reports container and Pod observations.
3. Pod readiness also considers other containers and any configured readiness gates. [S1, S2]

Readiness is an application-specific observation, not a universal guarantee that users can complete requests. How connectivity systems consume this signal is covered in Lesson 14.

## 4 · Configure timing around the workload

| Field | What it controls |
| --- | --- |
| `initialDelaySeconds` | Initial wait before that probe starts, subject to startup-probe gating |
| `periodSeconds` | Probe frequency configuration |
| `timeoutSeconds` | How long a check may take |
| `failureThreshold` | Consecutive failures needed before the probe's failure consequence |
| `successThreshold` | Consecutive successes needed to count recovery; must be 1 for startup and liveness |
| `terminationGracePeriodSeconds` | Grace for relevant probe-triggered termination, with documented Pod/probe-level rules |

The defaults are not a service-level objective. Choose thresholds from startup distributions, realistic load, tolerated delay, and the cost of false positives. A startup budget based on `failureThreshold × periodSeconds` is a useful sizing approximation, not a precise wall-clock restart guarantee. Probe duration, execution scheduling, and termination work affect observation and recovery. [S1, S6]

Key fields from the `web` container's probe configuration in the lab manifest:

```yaml
startupProbe:
  httpGet:
    path: /
    port: http
  periodSeconds: 2
  failureThreshold: 20
readinessProbe:
  exec:
    command: ["/bin/sh", "-c", "test -f /tmp/ready"]
  periodSeconds: 2
  failureThreshold: 1
livenessProbe:
  exec:
    command: ["/bin/sh", "-c", "test -f /tmp/live"]
  periodSeconds: 2
  failureThreshold: 3
```

## 5 · Lab: make readiness and liveness fail independently

The [probe manifest](../labs/08-12-application/probes.yaml) defines a standalone Pod, a tiny HTTP server, and a Service. The Pod has no ReplicaSet, so a container restart here demonstrates kubelet behavior without controller-driven Pod replacement.

```bash
# Run from the repository root; source this helper in each terminal.
source labs/08-12-application/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/probes.yaml"
k -n visual-dev wait --for=condition=Ready pod/probe-demo --timeout=120s
```

The startup script waits five seconds before starting HTTP on port 8080. Its startup probe checks HTTP `/`, with a generous 20 failures at a two-second period. Once startup succeeds, readiness checks `/tmp/ready` and liveness checks `/tmp/live` using exec commands. These files are **teaching failure switches**, not a recommended production health design. A real application should report the appropriate application state.

Capture baseline identity and count:

```bash
k -n visual-dev get pod probe-demo -o yaml
```

Find `metadata.uid`, `status.phase`, container `started`, `ready`, and `restartCount`. Before failure, the probe container has completed startup and the Pod is ready.

### A · Fail readiness

```bash
k -n visual-dev exec probe-demo -c web -- rm /tmp/ready
k -n visual-dev wait --for=condition=Ready=false pod/probe-demo --timeout=30s
k -n visual-dev get pod probe-demo -o yaml
```

Expected: Pod phase remains `Running`; Pod readiness becomes false; the restart count is unchanged. Readiness failure did not request a container restart.

Restore the signal:

```bash
k -n visual-dev exec probe-demo -c web -- touch /tmp/ready
k -n visual-dev wait --for=condition=Ready pod/probe-demo --timeout=30s
```

Read the EndpointSlice again until its endpoint reports ready. The same Pod can recover ordinary eligibility.

### B · Fail liveness

```bash
k -n visual-dev exec probe-demo -c web -- rm /tmp/live
k -n visual-dev get pod probe-demo -w
```

Observe the restart count increase, then wait for readiness to return. Stop the watch with Ctrl+C and inspect:

```bash
k -n visual-dev wait --for=condition=Ready pod/probe-demo --timeout=60s
k -n visual-dev get pod probe-demo -o yaml
k -n visual-dev describe pod probe-demo
```

The container restarts under `Always`. The boot script recreates both files and starts HTTP again after its delay. The Pod UID stays the same; the container attempt and restart count change. Startup gating applies to that new attempt too. Inspect events for the failed probe and termination/restart evidence.

### C · Verify Service access after recovery

Once the endpoint is ready again:

```bash
k -n visual-dev exec probe-demo -c web -- wget -qO- http://probe-demo.visual-dev.svc
```

Expected response: `probe lab is serving`.

The namespace-qualified name avoids a lab naming trap: this Pod and Service share `probe-demo` as a name, and inside this Pod the short hostname can resolve to the Pod itself through local host entries. The Service listens on port 80 and targets the Pod's port 8080. Qualified Service DNS makes the intended target explicit. This check adds a real HTTP observation beyond reading readiness fields. [S5]

## 6 · Tradeoffs: a wrong probe can amplify failure

| Design choice | Failure mode | Better question or related mechanism |
| --- | --- | --- |
| Use one deep dependency check for all probe types | A shared database outage makes every instance restart, adding load without repairing the database | Should dependency failure make this instance unready, or would restarting actually help? Separate live/ready semantics. |
| Aggressive liveness timeout | Busy but recoverable instances are killed under load | Use load-aware evidence, sensible timeouts, startup protection, and restart metrics. |
| Readiness checks only that a process/socket exists | Traffic is admitted before useful requests can complete | Design an application readiness contract with clear costs and dependencies. |
| Readiness checks every downstream system deeply | A small failure can make the entire fleet unready | Consider degraded behavior, dependency importance, and failure propagation. |
| Assume readiness drains everything instantly | In-flight work fails during removal or termination | Graceful shutdown, traffic draining, client retries, idempotence, and observability. |
| Frequent exec probes at scale | Probe process creation consumes resources | Use a suitably cheap mechanism and account for its measurement cost. |

Use startup probes for startup protection when startup characteristics need a separate budget. Use readiness to control suitability for traffic. Add liveness when it detects a failure for which termination/restart is a useful recovery action. Adding all three automatically is not a substitute for defining those contracts. [S1]

Before adding a probe, ask: **What exact fault does the signal detect? What false positives occur under load? What action follows? Can that action worsen a shared outage? How do we observe the customer outcome?**

## 7 · Predict before checking

1. Readiness fails while liveness succeeds. Should the restart count rise because of readiness failure?
2. Startup has not succeeded. Should the configured liveness probe already be killing slow initialization?
3. Liveness fails under this lab's `Always` policy. Must the Pod UID change?
4. Can an unready Pod still answer a direct request to its process?
5. Does an EndpointSlice with `ready: true` prove the last customer transaction succeeded?

<details>
<summary>Check your reasoning</summary>

1. No. Readiness failure alone does not restart it.
2. No. A configured startup probe gates the other two until it succeeds.
3. No. Kubelet normally restarts the container within the same Pod.
4. Yes. Readiness reports suitability for ordinary consumers; it does not stop the process or block every path.
5. No. It is an eligibility observation with a defined contract. Verify the user-facing operation separately.

</details>

## Expected result

Readiness failure makes the endpoint ineligible without restarting the container. Liveness failure increases the restart count while preserving the Pod UID; startup and readiness recover, and the qualified Service request returns `probe lab is serving`.

The lab uses ordinary Service readiness behavior and a single-node local cluster. It does not validate every network implementation, connection-draining strategy, or production health contract.

[Recorded lab checks](../labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Configure liveness, readiness, and startup probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) — probe methods, gating, timing, thresholds, and consequences.
- **[S2]** [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) — kubelet, restart policy, container state, conditions, and readiness gates.
- **[S3]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — selector-based access to changing Pods.
- **[S4]** [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) — readiness, serving, termination, and `publishNotReadyAddresses` behavior.
- **[S5]** [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) — qualified Service names and namespace context. The local-hostname collision was observed in this lab.
- **[S6]** [Probe concepts](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/) and [Pod API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/) — probe contracts and configuration field rules.

**Next:** [Pod networking](13-pod-networking.md) — understand Pod IPs, communication, and the network model; then [Services and EndpointSlices](14-services-endpointslices.md) build the stable access path in detail.
