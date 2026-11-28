# 10 · Deployments and ReplicaSets: revisions and replica control

**Problem → ownership → controlled change** · About 35 minutes

[Previous: labels and selectors](09-labels-selectors.md) · [Learning journey](../README.md) · [Next: Pod lifecycle](11-pod-lifecycle.md)

Canvas frame **10 · Deployments & ReplicaSets — revisions and replica control**

**Analogy:** A Deployment is like a manager setting a target while ReplicaSets act as shift supervisors maintaining their assigned teams.

**Where it breaks:** Controllers reconcile API objects asynchronously and do not guarantee application availability.

**Web thread:** The `web` Deployment owns template revisions; its ReplicaSet maintains the requested Pod count. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: replacement and change are different jobs

We want two instances of `web`. One Pod disappears. Something must create another. Then we change the Pod template. Something must decide how to replace the old instances while maintaining useful availability.

A list of manually created Pods leaves both responsibilities to us. A **ReplicaSet** maintains a set of replica Pods toward a desired count. A **Deployment** manages declarative updates for Pods and ReplicaSets, coordinating the transition between Pod templates. These are separate API objects reconciled by different controllers. [S1, S2]

## The visual model

![Deployment and ReplicaSet diagram: one Deployment coordinates old and new ReplicaSet targets during an illustrative transition; each ReplicaSet maintains its own Pods, and owner references link the resources.](../diagrams/10-deployments-replicasets.png)

[Full-size diagram](../diagrams/10-deployments-replicasets.png) · [Vector SVG](../diagrams/10-deployments-replicasets.svg) · [Editable frame](../diagrams/10-deployments-replicasets.excalidraw)

The intermediate counts are a teaching snapshot. During a real rollout, counts depend on strategy, availability, capacity, termination, and progress. The diagram does not promise that replicas always sum to exactly the Deployment's requested count at every instant.

## 2 · Separate the two loops

| Resource and actor | Question | Typical action |
| --- | --- | --- |
| Deployment / Deployment controller | Which Pod template should this workload move toward, and how should its ReplicaSets be scaled? | Find or create the appropriate ReplicaSet; adjust old and new targets |
| ReplicaSet / ReplicaSet controller | How many Pods should this set maintain? | Create missing Pods from its template or delete excess managed Pods |
| Scheduler | Where can an unassigned Pod run? | Select a feasible Node and record assignment |
| Kubelet + runtime | How do the assigned Pod's containers execute? | Start, monitor, and restart containers according to configuration |

Controllers coordinate through the API; this is not one controller calling the scheduler and waiting synchronously for the entire application to complete. A Deployment write can succeed before a ReplicaSet, placement, image pull, or application startup succeeds. [S1, S2, S3]

### Desired count is not observed availability

`Deployment.spec.replicas` expresses the target. Its status describes reported observations such as observed generation, updated replicas, ready replicas, available replicas, and conditions. Readiness and availability have specific definitions; a Pod can be ready before it has met `minReadySeconds` for availability. [S1, S4]

The existence of two Pod objects is weaker evidence than two ready application instances. The next two lessons unpack the lifecycle and probe signals behind those summaries.

## 3 · Ownership, selectors, and templates

The managed hierarchy is:

```text
Deployment UID D
  └─ ReplicaSet UID R, ownerReferences → Deployment D
       └─ Pod UID P, ownerReferences → ReplicaSet R
```

Selectors identify eligible Pods; owner references record the relationship. A ReplicaSet can acquire a matching Pod that has no controlling owner under the documented rules. Avoid overlapping selectors between independently managed workloads. [S1, S2]

The Deployment controller adds `pod-template-hash` to separate child ReplicaSet sets. Do not manually change that label or directly manage the ReplicaSets owned by a Deployment. Make intended workload changes at the Deployment layer. [S1]

A ReplicaSet's template supplies **new** Pods. Editing a ReplicaSet template does not implement a controlled update of its existing Pods. That is why Deployments add value beyond a replica counter. [S2]

A Deployment's Pod template must use `restartPolicy: Always`; `OnFailure` and `Never` are not supported.

## 4 · What triggers a rollout?

| Change | Effect |
| --- | --- |
| Change the Deployment's Pod template, including its image or a template annotation | Triggers a Deployment rollout; the controller finds or creates the matching ReplicaSet |
| Change only `spec.replicas` | Changes the target count; does not create a new template revision |
| Change only top-level Deployment labels | Does not change the Pod template |
| Delete one managed Pod | The replica target remains; a replacement Pod has a new UID |
| Stop kubectl | The controllers keep reconciling the stored target |

An existing matching ReplicaSet can be reused when returning to an earlier template. Therefore, “template changed” does not mean “a brand-new ReplicaSet UID must appear every time.” Revision history retention and available old ReplicaSets also matter. [S1]

### How a transition is constrained

The default strategy is `RollingUpdate`. `maxSurge` constrains extra replicas during a rollout; `maxUnavailable` constrains allowed unavailability. Those budgets constrain the controller's actions. They do not make Nodes larger, make an unavailable registry respond, or guarantee that new application code is compatible with old code and data. Terminating Pods can also temporarily increase real resource use. [S1]

`Recreate` is another strategy, trading overlap for a different availability profile. We will study rolling updates, rollbacks, and deployment patterns in depth later. Here, focus on **who maintains count** versus **who coordinates template change**.

## 5 · Lab: prove that scale and template changes differ

```bash
# Run from the repository root; source this helper in each terminal.
source labs/08-12-application/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/web-dev.yaml"
k -n visual-dev rollout status deployment/web --timeout=120s
k -n visual-dev get replicasets -l app=web -o wide
```

The base file declares two replicas and template annotation `learning.example.com/template-revision: A`. Inspect ownership:

```bash
k -n visual-dev get replicasets -l app=web -o yaml
k -n visual-dev get pods -l app=web -o yaml
```

Find the Pod's ReplicaSet owner and that ReplicaSet's Deployment owner. Compare owner UIDs, not only readable names.

Now scale without changing the template:

```bash
k -n visual-dev scale deployment/web --replicas=3
k -n visual-dev rollout status deployment/web --timeout=120s
k -n visual-dev get replicasets -l app=web -o wide
```

The active template set grows. Scaling alone does not add a new template revision.

Apply revision B:

```bash
k apply -f "$COURSE_LAB/web-dev-revision-b.yaml"
k -n visual-dev rollout status deployment/web --timeout=120s
k -n visual-dev get replicasets -l app=web -o wide
k -n visual-dev get pods -l app=web --show-labels
k -n visual-dev rollout history deployment/web
```

Revision B changes a **template annotation**, while keeping the application image unchanged. It demonstrates that a Pod-template change can trigger a rollout without claiming we deployed different application code. The file also requests two replicas again. The old ReplicaSet ends at zero; the B set ends at two. If you repeat the lab, an existing matching ReplicaSet can be reused.

Deleting a managed Pod to observe replacement was already exercised in [Lesson 07](07-local-cluster-kubectl.md). Here, use the ownership fields to explain precisely which actor replaces it: the **ReplicaSet controller**.

## 6 · Failure and tradeoffs

| Mechanism | Remaining failure mode | Related concept |
| --- | --- | --- |
| Replica count reconciliation | Replacement Pods can remain pending, unstartable, or unready | Scheduling, image access, resources, configuration, and probes |
| Controlled template transition | The transition may need extra capacity or tolerate some unavailability | Rollout budgets, capacity planning, and SLOs |
| Revision history | A retained template is not a database backup or a compatible data migration | Rollbacks, schema compatibility, and data recovery |
| Replicated application instances | Identity, ordering, and durable per-instance state may matter | StatefulSets and storage design |
| Long-running replica management | A finite task needs completion and retry semantics | Jobs and CronJobs |

A Deployment is a good default for interchangeable, long-running application instances. Kubernetes documentation recommends Deployments over directly managing ReplicaSets for ordinary application updates. StatefulSets and Jobs solve different requirements, not “more advanced versions” of a Deployment. [S1, S2, S3]

If a Deployment reports `Progressing=False` with reason `ProgressDeadlineExceeded`, it reports stalled progress. Kubernetes does not automatically roll back merely because that condition appears. Decide who observes that signal and owns recovery. [S1]

## 7 · Predict before checking

1. A managed Pod is deleted. Does the Deployment create the replacement Pod directly?
2. Does setting replicas from two to three necessarily create another ReplicaSet?
3. Can changing a Pod-template annotation initiate a rollout with the same image?
4. Does returning to template A guarantee a new ReplicaSet UID?
5. Can all API writes succeed while the workload stays unavailable?

<details>
<summary>Check your reasoning</summary>

1. The ReplicaSet controller maintains the Pod count. The Deployment coordinates ReplicaSets.
2. No. Scaling does not change the Pod template.
3. Yes.
4. No. A suitable retained ReplicaSet may be reused.
5. Yes. Placement, startup, readiness, and application dependencies can still fail.

</details>

## Expected result

Scaling changes the active ReplicaSet's replica count without changing its UID. Switching the template annotation from A to B activates the B ReplicaSet; the Pod owner references lead back through the ReplicaSet to the Deployment.

[Recorded lab checks](../labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — template changes, scaling, rollout strategy, status, revision reuse/history, and stalled progress.
- **[S2]** [ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) — count maintenance, acquisition, ownership, templates, and alternatives.
- **[S3]** [Pods](https://kubernetes.io/docs/concepts/workloads/pods/) and [Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) — workload execution and reconciliation boundaries.
- **[S4]** [Deployment API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/deployment-v1/) — specification and status fields.

**Next:** [Pod lifecycle](11-pod-lifecycle.md) — understand what happens inside the unit being replaced.
