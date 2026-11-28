# 36 · Debugging: evidence across the request path

**Problem → bounded hypotheses → verify the original symptom** · About 40 minutes

[Previous: metrics and alerts](35-metrics-alerts.md) · [Learning journey](../README.md) · [Next: Pod autoscaling](37-pod-autoscaling.md)

Canvas frame **36 · Debugging — evidence across the request path**

## 1 · The problem: the same symptom has many possible causes

The `web` request fails. Restarting everything might remove evidence while leaving an incorrect Service port unchanged. A Running Pod, successful DNS response or populated EndpointSlice each proves only one part of the system.

Debugging is a method: scope the failing operation, form a hypothesis about one boundary, gather evidence, make a narrow repair, and repeat the original operation. Kubernetes exposes API state, conditions, events, logs and execution tools to support that method. [S1–S4]

**Analogy:** Trace a plumbing fault by testing pressure at successive accessible points.

**Where it breaks:** Distributed-system observations are asynchronous, and a diagnostic connection may use a different path or identity from the real client.

**Web thread:** Reconstruct the concepts already learned: client → name resolution → Service forwarding → eligible backend listener → application. EndpointSlices describe backend intent; they are not a server that every request passes through.

## The visual model

![Debugging tests separate name resolution, the Service backend port contract and the actual Pod listener, then repair targetPort and retest the original Service request.](../diagrams/markdown/36-debugging.png)

[Full-size diagram](../diagrams/markdown/36-debugging.png) · [Vector SVG](../diagrams/36-debugging.svg) · [Editable frame](../diagrams/36-debugging.excalidraw)

## 2 · Start with identity and a question

Record namespace, object UID, time, desired configuration and the exact failing client operation before intervening. Inspect the workload and Pod separately. A status label is a clue, not a complete cause. [S1, S2]

| Observation | Next useful question |
| --- | --- |
| Pod Pending, PodScheduled false | What requests or hard placement constraints prevent assignment? |
| Scheduled but container waiting | Is image access, configuration, volume mount or startup blocking it? |
| Repeated container restarts | What were exit reason/code, previous logs and probe results? |
| Running but not Ready | Which readiness condition fails, and does it reflect the intended traffic contract? |
| Ready but Service request fails | Do selector, endpoints, protocol, targetPort, policy and listener agree? |
| Kubernetes signals look healthy | Does the actual application/dependency operation work? |

Events can be useful and transient. Preserve their timestamps and messages; absence of an event is not proof that a failure never happened. Inspect current and previous container logs before a replacement erases local access to evidence. [S2, S3]

## 3 · Lab: DNS succeeds, but the Service targets the wrong port

Run [shared setup](../labs/30-38-operations/README.md), then:

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/debug-service.yaml"
k -n operations-lab get pods -l app=web -o wide
k -n operations-lab describe service debug-web
k -n operations-lab get endpointslices -l kubernetes.io/service-name=debug-web -o yaml
k -n operations-lab exec client -- nslookup -type=A debug-web.operations-lab.svc.cluster.local.
k -n operations-lab exec client -- wget -qO- -T 3 http://debug-web.operations-lab.svc/
```

The name resolves, but the request fails. The fixture's Service selects the ready `web` Pods and sends traffic to **8081**, while the application listens on **8080**. Confirm the listener through a direct Pod request:

```bash
DEBUG_POD="$(course_ops_pod web)"
DEBUG_IP="$(k -n operations-lab get pod "$DEBUG_POD" -o jsonpath='{.status.podIP}')"
k -n operations-lab exec client -- wget -qO- -T 3 "http://$DEBUG_IP:8080/"
k -n operations-lab describe pod "$DEBUG_POD"
k -n operations-lab logs "$DEBUG_POD" -c web --tail=30 --timestamps
```

Direct success narrows the hypothesis. It does not by itself prove every Service, NetworkPolicy or external path works. Repair the observed contract and repeat the failing path:

```bash
k -n operations-lab patch service debug-web --type=json \
  -p='[{"op":"replace","path":"/spec/ports/0/targetPort","value":8080}]'
k -n operations-lab get endpointslices -l kubernetes.io/service-name=debug-web -o yaml
k -n operations-lab exec client -- wget -qO- -T 3 http://debug-web.operations-lab.svc/
```

Allow controller propagation before interpreting the final request. The verifier polls until that same Service request works:

```bash
python3 scripts/verify-operation-lessons.py --section debugging
```

The YAML deliberately retains the broken port so the exercise can be reset by reapplying it. The live narrow repair should become a reviewed source fix in a real release workflow; another reconciler could otherwise put the error back.

## 4 · Choose the diagnostic tool for the boundary

`kubectl exec` runs a command in an existing container and requires that executable to exist there. Minimal images may lack a shell or network tools. `kubectl debug` can add an ephemeral diagnostic container, create a debug copy or support Node debugging, subject to permissions and runtime capabilities. These are different interventions with different access and execution effects. [S3]

This lab uses the existing separate client Pod. It does not add ephemeral containers or run privileged Node diagnostics. A successful port-forward would also exercise a different path from the original Service client, so use it to narrow a problem and then validate the original route. [S3, S4]

## 5 · Tradeoffs and remaining problems

| Technique | Cost or limitation | Related approach |
| --- | --- | --- |
| Inspect API state | Reports may lag actual execution | Correlate with direct, time-scoped observations |
| Restart quickly | Can erase evidence and hide recurrence | Capture reason, logs and identity before repair |
| Test a direct Pod endpoint | Bypasses parts of the original route | Retest the original client path |
| Add powerful debug tooling | Extra access and cluster mutation | Scoped roles, controlled tools and a recorded hypothesis |
| Fix a live field | Desired-state automation may overwrite it | Review and reconcile the authoritative manifest |

At staff level, reduce investigation time with a maintained dependency map, known probes and runbooks that explain what each observation proves. Preserve uncertainty: a single successful request is evidence for that time, source and path, not proof of every route under load.

## 6 · Predict before checking

1. Does successful DNS resolution prove the application port is correct?
2. Does a Ready endpoint guarantee the Service's targetPort matches the listener?
3. Does direct Pod success verify the Service forwarding path?
4. What must the final retest exercise?

<details>
<summary>Check your reasoning</summary>

1. No. Lookup and connection are separate operations.
2. No. Readiness may check a different port/path.
3. No. It narrows the failure boundary.
4. The original failing operation through its original route and relevant client identity.

</details>

## Expected result and observed scope

On **22 November 2026**, DNS resolved, the wrong-port Service request failed, and Pod-IP port 8080 succeeded. EndpointSlices showed target port 8081 before repair. Changing targetPort to 8080 restored the original Service request. Ephemeral-container and Node-debug paths were not tested. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Debug applications](https://kubernetes.io/docs/tasks/debug/debug-application/) — investigation entry points.
- **[S2]** [Debug Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/) — state, events and execution failures.
- **[S3]** [Debug running Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/) — exec, ephemeral containers, copied Pods and Node diagnostics.
- **[S4]** [Debug Services](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/) — DNS, Service settings, selectors and backend tests.

**Next:** [Pod autoscaling](37-pod-autoscaling.md) — distinguish desired replica count from per-Pod resource size.
