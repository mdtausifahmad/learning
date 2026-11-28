# 30 · Rolling updates: availability through change

**Problem → bounded replacement → evidence of a safe release** · About 40 minutes

[Previous: DaemonSets](29-daemonsets.md) · [Learning journey](../README.md) · [Next: rollbacks](31-rollbacks.md)

Canvas frame **30 · Rolling updates — availability through change**

## 1 · The problem: replacing every replica creates an outage window

`web` has healthy replicas and receives traffic. We need to release another version. Deleting everything first creates a period with no application capacity; changing running containers individually does not establish durable workload intent.

A Deployment's **rolling update** replaces execution gradually after its Pod template changes. The Deployment coordinates old and new ReplicaSet sizes using availability and surge settings. The scheduler, kubelet, readiness, networking, and application still have to make those replicas useful. [S1]

**Analogy:** Replace checkout counters a few at a time while other counters continue serving customers.

**Where it breaks:** An open counter may still reject a customer's payment. Kubernetes availability accounting cannot prove business correctness.

**Web thread:** `web` now serves overlapping release generations. Its Service selector continues to find eligible Pods; it does not choose a Deployment revision.

## The visual model

![Rolling update: two old replicas are progressively replaced with up to one surge replica; new replicas must become Available before more old replicas are removed under the selected policy.](../diagrams/markdown/30-rolling-updates.png)

[Full-size diagram](../diagrams/markdown/30-rolling-updates.png) · [Vector SVG](../diagrams/30-rolling-updates.svg) · [Editable frame](../diagrams/30-rolling-updates.excalidraw)

The states explain the controller's policy, not a guarantee about every intermediate observation. Terminating processes can remain alive during overlap.

## 2 · Read the change budget

Our two-replica fixture uses:

```yaml
spec:
  replicas: 2
  minReadySeconds: 2
  progressDeadlineSeconds: 30
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
```

| Control | Meaning | Remaining responsibility |
| --- | --- | --- |
| `maxSurge` | Additional replicas permitted during replacement | Feasible CPU/memory, storage, and application capacity |
| `maxUnavailable` | How much desired availability may be missing during replacement | Suitable readiness and meaningful replica capacity |
| `minReadySeconds` | How long a new Pod must be Ready without a container crash to count as Available | Does not implement a production traffic-analysis gate |
| `progressDeadlineSeconds` | How long lack of progress is tolerated before failure is reported | An operator or delivery controller must decide the recovery action |

For percentage values, Deployment maxUnavailable rounds **down** and maxSurge rounds **up**. The default values are 25% each; both cannot be zero. Small replica counts therefore behave differently from large fleets. These rounding rules differ from the PDB rule in Lesson 33. [S1]

The desired ceiling is not a universal process/memory ceiling. Terminating Pods can continue consuming resources, so plan for shutdown overlap as well as surge. Current versions can expose terminating replica accounting when the relevant feature is enabled. [S1]

## 3 · Architecture fit: several loops make progress

A change to `spec.template` creates a new Deployment revision. The Deployment controller creates or reuses the corresponding ReplicaSet, then changes replica counts. ReplicaSet control creates/deletes Pods. The scheduler assigns new Pods, kubelet starts them, and readiness observations propagate to traffic consumers. [S1]

Scaling a Deployment by itself does not create a new Pod-template revision. `kubectl rollout restart` triggers replacement by changing the template; it does not patch a process in place.

With maxUnavailable zero, a new Pod that cannot schedule or become Available can stall the release while old replicas remain. `ProgressDeadlineExceeded` reports a stalled Deployment; Kubernetes does **not** automatically restore an earlier template merely because this deadline elapsed. The controller can continue retrying. [S1]

A PodDisruptionBudget does not govern a Deployment's own rolling-update deletion path. Use rollout settings for that path, and PDBs for covered Eviction API operations. [S2]

## 4 · Lab: observe two versions and retained serving capacity

Run from the repository root. The [shared setup](../labs/30-38-operations/README.md) publishes the public server code and starts only this batch's namespace:

```bash
sh labs/30-38-operations/prepare.sh
source labs/30-38-operations/env.sh
k -n operations-lab get deployment web
k -n operations-lab exec client -- wget -qO- http://web.operations-lab.svc/
```

The response identifies revision A and its Pod. In another terminal with the same helper sourced, watch Pods and ReplicaSets:

```bash
k -n operations-lab get pods -l app=web -w
# Stop the watch with Ctrl+C when finished.
```

Apply only the revision-B Deployment:

```bash
k apply -f "$COURSE_LAB/web-b.yaml"
k -n operations-lab rollout status deployment/web --timeout=90s
k -n operations-lab get replicasets -l app=web
k -n operations-lab get deployment web -o jsonpath='{.status.conditions}{"\n"}'
k -n operations-lab exec client -- wget -qO- http://web.operations-lab.svc/
```

The image is the same public Python image; an environment value in the template changes observable application behavior. The complete [fixtures](../labs/30-38-operations/web-a.yaml) and [server](../labs/30-38-operations/app.py) expose the mechanism without an image-build prerequisite. This is teaching material, not a production HTTP server or image-pinning policy.

For the recorded sampling experiment:

```bash
python3 scripts/verify-operation-lessons.py --section rolling_updates
```

It resets `web` to A, samples Service requests through the transition, observes availability, and verifies that old ready Pod UIDs are replaced. Re-running shared setup later also resets `web` to A; it is an explicit lab reset.

## 5 · Tradeoffs and remaining problems

| Benefit | Cost or gap | Related mechanism |
| --- | --- | --- |
| Keep old capacity during change | Two application versions coexist | Backward-compatible protocols and data changes |
| Wait for readiness/availability | A weak readiness contract can admit broken behavior | Outcome metrics, synthetic checks, or controlled promotion |
| Surge before removal | Requires spare placement/dependency capacity | Resource planning and node autoscaling |
| Bound unavailable replicas | Existing requests can still be interrupted during exit | Graceful termination and client retry design |
| Report stalled progress | Does not select a recovery action | Explicit rollback or a delivery controller |

At staff level, review compatibility in both directions: new and old versions may share traffic, sessions, databases, and queues during the transition. Define how to stop promotion, what evidence justifies rollback, and which data changes are irreversible. A rolling update is one release mechanism, not an automatic zero-downtime guarantee.

## 6 · Predict before checking

1. New Pods cannot become Ready. What should this fixture keep serving?
2. Does a progress deadline automatically undo the template?
3. Does maxSurge one guarantee that no terminating process consumes extra resources?
4. Does a successful rollout prove every user operation succeeded?

<details>
<summary>Check your reasoning</summary>

1. The old available replicas, while the release cannot make further progress under this policy.
2. No. It reports failure to progress.
3. No. Include terminating overlap in resource planning.
4. No. Verify the user-facing outcome separately.

</details>

## Expected result and observed scope

On **22 November 2026**, the verifier sampled 90 HTTP responses across A and B with zero sampled failures. Observed Deployment availability never fell below two, and the original ready Pod UIDs were replaced. This finite observation does not prove zero downtime under every timing, load, network, or failure condition. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — template revisions, update settings, rounding, availability, progress deadlines, and terminating overhead.
- **[S2]** [Pod disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) — PDB scope versus controller rollouts.

**Next:** [Rollbacks](31-rollbacks.md) — restore retained execution intent and verify the actual recovery boundary.
