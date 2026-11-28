# 31 · Rollbacks: restore a template, verify recovery

**Problem → retained intent → a new reconciliation toward recovery** · About 35 minutes

[Previous: rolling updates](30-rolling-updates.md) · [Learning journey](../README.md) · [Next: graceful termination](32-graceful-termination.md)

Canvas frame **31 · Rollbacks — restore a template, verify recovery**

## 1 · The problem: the new release is a worse operating state

A new `web` revision fails readiness or produces incorrect behavior. Changing individual Pods is temporary because the workload controller still wants the bad template. We need to restore the intended execution configuration at the controller's source of truth.

Deployment **rollback** selects a retained earlier Pod template and reconciles toward it again. It can recover that execution configuration; it does not rewind every dependent object or business effect. [S1]

**Analogy:** Reissue an earlier construction plan to the builders.

**Where it breaks:** Reissuing the plan does not undo changes already made to the surrounding city. External state needs its own recovery process.

**Web thread:** The Service can keep serving old ready replicas while a bad rollout stalls. Undo changes the requested Deployment template, rather than changing the Service selector to a historical revision.

## The visual model

![Rollback diagram: a retained template is selected explicitly after a bad revision; the controller reconciles another rollout, while mutable configuration, data changes, and external effects remain outside the restored boundary.](../diagrams/markdown/31-rollbacks.png)

[Full-size diagram](../diagrams/markdown/31-rollbacks.png) · [Vector SVG](../diagrams/31-rollbacks.svg) · [Editable frame](../diagrams/31-rollbacks.excalidraw)

Revision numbers in the diagram are illustrative. A rollback is another change, not a time-machine reset of the revision counter.

## 2 · What history actually retains

Deployment revisions correspond to Pod-template changes. Their configurations are retained in ReplicaSets. `revisionHistoryLimit` controls old ReplicaSet retention; the default is ten. Removing an old ReplicaSet removes that revision as an ordinary Deployment rollback target. Scaling alone is not a new template revision. [S1]

Useful commands are:

```bash
k -n operations-lab rollout history deployment/web
k -n operations-lab rollout history deployment/web --revision=REVISION_NUMBER
k -n operations-lab rollout undo deployment/web --to-revision=REVISION_NUMBER
```

Replace the placeholder with a revision actually present in this Deployment's history. Naming the target explicitly avoids relying on an ambiguous idea of “the previous good version” during an incident.

A successful undo request is not proof that the new desired state became Ready or that users recovered. Inspect rollout progress, the restored template, endpoints, and the original symptom. A paused Deployment cannot be rolled back until resumed. [S1]

## 3 · Define the recovery boundary

| Part | Effect of Deployment template rollback |
| --- | --- |
| Image **reference** in the template | Restored to the selected template's reference |
| Template environment values, probes, mounts, resource settings | Restored with the selected template |
| A ConfigMap/Secret referenced by name | Its independent object contents are not restored by this operation |
| Mutable image tag's registry contents | A restored reference does not prove the tag still resolves to the same bytes |
| Database migrations, messages, external calls | Not undone by Deployment rollback |

This follows from what the Deployment history stores: a Pod template. ConfigMaps and Secrets are independently managed API objects; their delivery/update behavior remains the contract from Lessons 18–19. [S1–S3]

The practical design implication is compatibility. An old binary may no longer understand a new schema or event format. Plan forward/backward-compatible transitions or an explicit recovery procedure before treating rollback as the default remedy. These are application design responsibilities, not extra guarantees of `kubectl rollout undo`.

## 4 · Lab: a reported deadline does not choose the recovery action

Start with the [shared setup](../labs/30-38-operations/README.md) from Lesson 30. Run from the repository root:

```bash
source labs/30-38-operations/env.sh
k -n operations-lab rollout status deployment/web --timeout=90s
GOOD_REVISION="$(k -n operations-lab get deployment web -o jsonpath='{.metadata.annotations.deployment\.kubernetes\.io/revision}')"
k -n operations-lab rollout history deployment/web
k apply -f "$COURSE_LAB/web-broken.yaml"
k -n operations-lab rollout status deployment/web --timeout=70s
```

The final command is expected to report failure after the fixture's short progress deadline. The [bad template](../labs/30-38-operations/web-broken.yaml) runs the server but deliberately fails `/ready`. Startup/liveness remain separate. With maxUnavailable zero, the old two replicas remain available while the new revision fails to progress.

Inspect instead of assuming that a rollback happened:

```bash
k -n operations-lab get deployment web -o jsonpath='{.status.conditions}{"\n"}'
k -n operations-lab get pods -l app=web
k -n operations-lab exec client -- wget -qO- http://web.operations-lab.svc/
```

The requested template still says `broken-readiness`; old ready backends can still answer. Restore the captured template:

```bash
k -n operations-lab rollout undo deployment/web --to-revision="$GOOD_REVISION"
k -n operations-lab rollout status deployment/web --timeout=120s
k -n operations-lab exec client -- wget -qO- http://web.operations-lab.svc/
k -n operations-lab rollout history deployment/web
```

The verifier performs this bounded failure/recovery sequence and restores the good revision in `finally` if its observation fails. It does not modify real data or credentials. A standalone section starts by resetting the shared `web` fixture, so its captured good revision may differ from a prior full run.

## 5 · Tradeoffs and related concepts

| Benefit | Cost or remaining problem | Related approach |
| --- | --- | --- |
| Reuse known prior execution intent | History can be garbage-collected | Retention and reproducible release artifacts |
| Restore an image reference | Mutable references may not identify immutable bytes | Digest-pinned release inputs |
| Replace the failing template | Replacement still needs capacity, readiness, and safe exit | Rolling-update and graceful-termination policy |
| Recover application behavior | External state may be incompatible with the older version | Compatibility design, restore, or forward repair |
| Quick operator action | Concurrent release actors can change the target | Clear release ownership and generation/revision evidence |

At staff level, define a rollback decision as a hypothesis: “restoring this template will recover this user operation under the current data/configuration state.” Preserve evidence, validate that hypothesis, and stop if recovery is moving the system into another incompatible state. An older release is not automatically a safer release in today's environment.

## 6 · Predict before checking

1. Does ProgressDeadlineExceeded mean Kubernetes restored an older template?
2. Does undo restore the old contents of a same-named mutable ConfigMap?
3. Is rollback available for a revision whose ReplicaSet history has been deleted?
4. Can the rollback itself stall on capacity or readiness?

<details>
<summary>Check your reasoning</summary>

1. No. The deadline reports lack of progress.
2. No. It restores the reference in the template, not independent object history.
3. Not through that ordinary retained Deployment revision.
4. Yes. It is another reconciliation and replacement operation.

</details>

## Expected result and observed scope

On **22 November 2026**, the bad revision reported ProgressDeadlineExceeded while two old replicas remained available. No automatic template rollback occurred. Explicit undo to revision 3 restored revision-B behavior and the Deployment recorded revision 5. Those numbers describe that run, not fixed lab constants. External data/configuration restoration was not tested. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — history, undo, revision retention, pause behavior, and progress reporting.
- **[S2]** [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) — independently referenced configuration and adoption behavior.
- **[S3]** [Secrets](https://kubernetes.io/docs/concepts/configuration/secret/) — independent sensitive-data objects and delivery.

**Next:** [Graceful termination](32-graceful-termination.md) — coordinate traffic withdrawal, in-flight work, and bounded process exit.
