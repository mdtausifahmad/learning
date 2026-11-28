# 44 · GitOps: version intent, pull, reconcile

**Problem → authoritative declarations → continuous attempts at convergence** · About 45 minutes

[Previous: CI/CD integration](43-cicd-integration.md) · [Learning journey](../README.md) · [Next: control plane and etcd resilience](45-control-plane-resilience.md)

Canvas frame **44 · GitOps — version intent, pull, reconcile**

## 1 · The problem: the cluster can drift after a successful deployment

Yesterday's delivery job applied approved `web` manifests. Today someone changes the image directly, another tool resets replicas, or a managed resource disappears. The last job result still says success while the cluster no longer matches the reviewed environment intent.

**GitOps** applies a set of operating principles to desired state: make it declarative, versioned with immutable history, automatically pulled by agents, and continuously reconciled with actual state. Keeping YAML in Git is only part of that model. [S1]

**Analogy:** An approved building plan is continuously compared with the managed structure, and an authorized caretaker attempts agreed repairs.

**Where it breaks:** If the approved plan is wrong, faithful repair can repeatedly recreate the wrong building. A history of plans also does not preserve everything stored inside it.

**Web thread:** A GitOps agent reconciles Deployment/Service declarations at one level. Deployment, ReplicaSet, scheduler and kubelet loops still perform their Kubernetes roles below it. GitOps does not replace those controllers.

## The visual model

![Versioned desired state is pulled by a GitOps agent, compared with observed Kubernetes state, and applied according to explicit policy. Sync, resource health and user outcomes remain separate questions.](../diagrams/markdown/44-gitops.png)

[Full-size diagram](../diagrams/markdown/44-gitops.png) · [Vector SVG](../diagrams/44-gitops.svg) · [Editable frame](../diagrams/44-gitops.excalidraw)

## 2 · Follow the two reconciliation levels

| Level | Desired state | Observation and action |
| --- | --- | --- |
| GitOps management | Approved resource declarations plus rendering inputs | Agent pulls, renders, compares managed state and attempts configured changes |
| Kubernetes workloads | API objects stored in the cluster | Built-in controllers maintain workloads; scheduler assigns Pods; kubelet runs and reports them |

A Deployment can replace a missing Pod even while the GitOps agent is unavailable, provided the existing Kubernetes control loops and capacity remain available. Adopting new repository intent is a different dependency path. Do not equate GitOps-agent availability with the immediate availability of every already running application. [S1, S5]

Version control needs an operating policy. A Git commit can identify an immutable snapshot, while mutable branch tips, force pushes, unpinned chart dependencies and moving image tags can undermine an assumed review/history contract. Choose controlled inputs and the source-history policy that the platform intends to enforce. [S1, S6]

## 3 · Concrete implementation: Argo CD policy

Argo CD is one implementation used here to make the model concrete; GitOps is broader than that product. Its automated-sync settings distinguish several actions: [S2]

| Setting | Meaning in the consulted Argo CD documentation |
| --- | --- |
| `automated.enabled: true` | Enable automatic synchronization when the relevant application is out of sync |
| `selfHeal: true` | Enable reapplication for live-state drift under the documented sync behavior |
| `prune: true` | Permit automatic deletion of resources removed from desired state |
| `allowEmpty: true` | Relax the safety behavior that otherwise protects against an empty target set with automatic pruning |

These settings are not all enabled merely by saying “we use GitOps.” Automated pruning and live-drift self-healing are separate choices; the official documentation describes defaults, retry semantics and multi-source caveats. Continuous reconciliation means repeated observation and **attempts**, not a guarantee that every failure is retried forever or that convergence always succeeds. [S2]

The [Application template](../labs/39-44-delivery/argocd-application.example.yaml) enables auto-sync and selfHeal, leaves pruning false, and uses an intentionally invalid repository URL until configured. It is not applied by the lab. Its namespace/project/access policy and repository path must be appropriate before use.

When an Argo CD Application uses a Helm chart, Argo CD uses Helm to render manifests and owns the lifecycle. Independent Helm CLI upgrades of those same resources create competing ownership. [S4]

## 4 · Three different success questions

1. **Synced?** Does managed live resource intent match the rendered source according to the tool's comparison rules?
2. **Healthy?** Do resource-specific health checks indicate the intended controllers/resources progressed?
3. **Useful?** Does the original application operation actually succeed under the required conditions?

An intentionally bad image can be the exact requested image: desired state may match while workload health is degraded. A resource can also look healthy while the application returns incorrect business results. Argo CD's documented resource-health assessments do not replace application SLOs or release analysis. [S2, S3]

Likewise, a manual change may have temporarily restored service while leaving the authoritative source wrong. With self-healing, live-only `kubectl rollout undo` or image edits can be reverted toward that source. Recovery should update or revert the authoritative declaration, then verify sync, health and useful outcomes. Argo CD also documents restrictions on its own rollback operation while automated sync is enabled. [S2]

## 5 · Offline exercise: identify drift and the effect of a writer

```bash
python3 scripts/verify-delivery-lessons.py
```

The verifier compares simple dictionaries:

```text
desired: image=approved-a, replicas=1
live:    image=manual-b,   replicas=3
```

It identifies both differences. Leaving the live dictionary alone preserves drift; applying the teaching model's desired values restores equality. This is an **in-memory model**, not an installed GitOps agent, API apply operation, automatic pull, health test or deletion-policy test.

Use it to predict: if a human changes the live image but the agent still manages that image from unchanged desired state, which writer wins on the next successful configured self-heal? What happens if the desired image itself is bad?

## 6 · Optional cluster exercise: manual reconciliation before installing an agent

These commands were **not run in this batch**. When the dedicated cluster is running, prepare the fixtures, then:

```bash
source labs/39-44-delivery/env.sh
k apply -f "$COURSE_DELIVERY/gitops-desired.yaml"
k -n delivery-lab rollout status deployment/gitops-web --timeout=120s
k -n delivery-lab set env deployment/gitops-web RELEASE=manual-b
k -n delivery-lab scale deployment/gitops-web --replicas=3
k -n delivery-lab get deployment gitops-web -o yaml
k apply -f "$COURSE_DELIVERY/gitops-desired.yaml"
k -n delivery-lab rollout status deployment/gitops-web --timeout=120s
```

Inspect the desired YAML, replicas and template environment after reapplying. This manually illustrates declarative reconciliation of fields present in the source. It is **not GitOps** by itself: no agent is automatically pulling or continuously reconciling the source. [S5]

A real continuation would install and scope an agent, point it to an accessible reviewed source, observe the resolved revision and resource tree, introduce controlled drift, then verify actual self-healing and application behavior. Agent installation and access grants are separate platform setup; the current exercise creates neither. Use the [official getting-started source](https://github.com/argoproj/argo-cd/blob/stable/docs/getting_started.md) when that dedicated continuation is desired.

## 7 · Tradeoffs and related concepts

| Benefit | Cost or risk | Related solution |
| --- | --- | --- |
| Reviewable environment history | Correctly applies a bad reviewed change too | Promotion gates, policy and outcome checks |
| Automatic drift repair | Emergency live changes may be overwritten | A defined emergency ownership/source-update procedure |
| Declarative resource lifecycle | Pruning can delete important resources | Deliberate deletion policy and data-recovery design |
| Repeatable chart rendering | Uncontrolled dependencies or generated values can create drift | Controlled rendering inputs and deterministic templates |
| One desired-state source | HPA or another owner may legitimately manage some fields | Explicit field ownership and comparison/apply policy |
| Git stores intent | It does not back up database or volume contents | Independent backup/restore and recovery testing |

For HPA-managed replicas, decide how chart rendering, comparison and apply behavior delegate that field. An ignored diff alone should not be assumed to change every apply behavior. The simple course chart always renders replicas; it is not a complete HPA/GitOps ownership solution.

At staff level, define the unit of ownership, source availability dependencies, review/promotion policy, convergence visibility, emergency control and disaster-recovery boundary. GitOps strengthens an intent-to-operation loop; it does not remove the need to design the intent or prove the outcome.

## 8 · Predict before checking

1. Does a repository of YAML alone satisfy all four OpenGitOps principles?
2. Does enabling auto-sync automatically enable pruning and self-heal?
3. Can an Application be Synced while a requested image is unusable?
4. Is a live-only rollback durable if the managed source still requests the bad template?

<details>
<summary>Check your reasoning</summary>

1. No. Automatic pull and continuous reconciliation are also required.
2. No. The implementation's policy settings are distinct.
3. Yes. Matching intent and successful operation are different signals.
4. Not reliably. A successful configured self-heal can restore the source's intent.

</details>

## Evidence and limits

The dictionary drift model and example YAML parsing passed offline on **28 November 2026**. Argo CD was not installed or connected, and sync, self-heal, pruning, automatic pull and resource-health behavior were not executed. The course cluster API was unavailable. [Recorded checks](../labs/39-44-delivery/verification.json)

## Official sources

The OpenGitOps/Argo CD documentation sites returned HTTP 403 to the research client. The materials below were read from the projects' **official source repositories** instead; they are primary documentation, not third-party summaries.

- **[S1]** [OpenGitOps principles](https://github.com/open-gitops/documents/blob/main/PRINCIPLES.md) — declarative, versioned/immutable, automatically pulled and continuously reconciled state.
- **[S2]** [Argo CD automated sync](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/auto_sync.md) — synchronization, self-healing, pruning, retries and rollback constraints.
- **[S3]** [Argo CD health assessment](https://github.com/argoproj/argo-cd/blob/stable/docs/operator-manual/health.md) — resource-specific health checks.
- **[S4]** [Argo CD Helm integration](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/helm.md) — rendering and lifecycle ownership.
- **[S5]** [Kubernetes declarative object management](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/) — desired manifests and apply behavior.
- **[S6]** [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/) — tags and digest references.

**Next:** [Control plane and etcd resilience](45-control-plane-resilience.md) — preserve the coordination paths on which delivery depends. Security and extension follow in [lessons 53–58](53-serviceaccounts-authentication.md).
