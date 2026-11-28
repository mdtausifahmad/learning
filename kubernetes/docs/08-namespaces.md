# 08 · Namespaces: scope names inside a shared cluster

**Problem → scope → policy boundaries** · About 25 minutes

[Previous: local cluster and kubectl](07-local-cluster-kubectl.md) · [Learning journey](../README.md) · [Next: labels and selectors](09-labels-selectors.md)

Canvas frame **08 · Namespaces — scope names, share a cluster**

**Analogy:** A namespace is like a folder that permits the same filename in different places.

**Where it breaks:** Folders do not imply Kubernetes authorization, network isolation, or dedicated machines.

**Web thread:** The same `web` Deployment name can exist in the development and production-named learning namespaces. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: two teams both need `web`

Development and production each need a Deployment called `web`. A single global naming convention could produce `development-team-a-web` and `production-team-a-web`, but every client and operator must interpret that convention consistently. We also want to target access rules, resource budgets, and lists at the appropriate environment.

Kubernetes namespaces provide a **scope for names of namespaced resources**. `visual-dev/deployments/web` and `visual-prod/deployments/web` can coexist in the same cluster. They are different objects with different UIDs. A namespace is an API organization and policy attachment mechanism; the machines remain shared unless you deliberately design otherwise. [S1, S2]

## The visual model

![Namespaces diagram: a shared API server holds visual-dev and visual-prod objects with the same Deployment name; Pods from both logical scopes can execute on one shared node.](../diagrams/08-namespaces.png)

[Full-size diagram](../diagrams/08-namespaces.png) · [Vector SVG](../diagrams/08-namespaces.svg) · [Editable frame](../diagrams/08-namespaces.excalidraw)

Read the two blue namespace boxes as logical API scopes. The green Node below them is a separate placement boundary. Those boxes do not allocate a Node per namespace or demonstrate network isolation.

## 2 · What a namespace changes

Within one cluster, an API object's address uses its API group, resource type, namespace when applicable, and name. Names must be unique for the resource within its namespace. A namespaced object belongs to one namespace; namespaces do not nest. API versions are representations of the resource, as covered in [Lesson 06](06-api-objects-spec-status.md). [S1]

| Object | Scope | Example |
| --- | --- | --- |
| Deployment, Pod, Service, ConfigMap | Namespaced | `visual-dev/web` and `visual-prod/web` can coexist for the same kind |
| Node, PersistentVolume, Namespace | Cluster | A Node is not owned by a workload's namespace |

Create a namespace by applying a manifest:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: visual-dev
```

Apply it with `kubectl apply -f namespace.yaml`. The Namespace resource itself is cluster-scoped; a `-n` flag does not turn a cluster-scoped resource into a namespaced one. Inspect API discovery rather than guessing. From the repository root, after sourcing the lab helper:

```bash
k api-resources --namespaced=true
k api-resources --namespaced=false
```

[S1]

### Defaults are client convenience

A kubeconfig context groups a cluster, user, and namespace default. An explicit `-n visual-dev` selects that operation's namespace. If no namespace is selected, ordinary namespaced operations normally use `default`. Choosing a namespace does not grant access to it. Authorization still evaluates the request. [S1, S3]

Kubernetes starts with `default`, `kube-system`, `kube-public`, and `kube-node-lease`. These have different purposes. Avoid using the `kube-` prefix for your own namespaces. The name `kube-public` is not a general instruction to publish application data; inspect access policy and the documented system conventions. [S1]

### Scope affects object references

A Pod's ordinary ConfigMap reference refers to a ConfigMap in its own namespace. This lesson uses namespace scope to distinguish API objects; workload discovery and network access have separate mechanisms covered later. [S1]

## 3 · Architecture fit: share the API and the machines

A namespaced API path looks like:

```text
/apis/apps/v1/namespaces/visual-dev/deployments/web
/apis/apps/v1/namespaces/visual-prod/deployments/web
```

Both requests go to the cluster's API server. Controllers observe the appropriate resources, and the scheduler can place Pods from either namespace on a suitable Node. The Namespace object does not create a separate API server, scheduler, network stack, or physical capacity pool. [S1, S2]

Keep separate a scope where policies can be attached and the policies and infrastructure that enforce isolation.

## 4 · Lab: same resource name, distinct objects

Prerequisite: the local cluster from [Lesson 07](07-local-cluster-kubectl.md). From the repository root, source the helper in each terminal; it supplies the lab's dedicated kubeconfig and context:

```bash
source labs/08-12-application/env.sh
k config current-context
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/web-dev.yaml" -f "$COURSE_LAB/web-prod.yaml"
k -n visual-dev rollout status deployment/web --timeout=120s
k -n visual-prod rollout status deployment/web --timeout=120s
```

The files declare two `web` Deployments: two replicas in development and one in the production-named **learning namespace**. This is still a local lab, not a real production environment.

```bash
k -n visual-dev get deployment/web -o custom-columns=NAME:.metadata.name,UID:.metadata.uid
k -n visual-prod get deployment/web -o custom-columns=NAME:.metadata.name,UID:.metadata.uid
k get deployments -A
k -n visual-dev get pods -o wide
k -n visual-prod get pods -o wide
k api-resources --namespaced=false
k get pods -A -l app=web
```

Predict the Node column. Our single-node cluster places both environments' Pods on the same Node. The namespaced object identity is separate even though execution shares a machine.

`-A` lists across namespaces when permitted. It is a query scope, not a bypass for authorization. A command without `-n` does not automatically search every namespace for a matching name.

The manifests are safe to reapply for this lab. Later lessons change the development Pod template; reapplying `web-dev.yaml` requests template A again and can initiate a rollout back to that template.

## 5 · Tradeoffs and the mechanisms that address them

| What namespaces solve | What remains | Related mechanism and limit |
| --- | --- | --- |
| Name collisions and coarse organization | Users may still have broad access | **RBAC** controls authorization; namespace creation alone does not create suitable RoleBindings. [S3] |
| A scope for traffic policy | Pods can normally communicate across namespace boundaries when networking permits | **NetworkPolicy**, with an enforcing network plugin, expresses allowed traffic. Namespace names do not establish those rules. [S4] |
| A scope for budgets | Workloads still compete for shared hardware | **ResourceQuota, LimitRange, requests/limits, and placement policy** address different controls; a quota is not dedicated physical capacity. [S5] |
| One simple partitioning dimension | Objects need overlapping groupings such as app, tier, owner, release | **Labels and selectors** provide additional dimensions. [S1] |
| Separation within one cluster | Control-plane, node, and platform failures can cross that logical boundary | **Separate clusters and failure-domain design** can provide stronger separation, with higher operational cost. |

Use a namespace for a meaningful management or policy scope: a team, environment, or tenant boundary with explicit rules. Use labels for dimensions that should overlap. Creating a namespace for every application version usually adds management work where a label would suffice. [S1]

### Deletion is a lifecycle operation

Deleting a namespace requests deletion of its namespaced contents. It is asynchronous; finalization or remaining resources can keep it `Terminating`. This affects all the resources you placed there. Keep `visual-dev` and `visual-prod` for the next lessons. Do not use namespace deletion to remove one accidental Pod. [S2]

## 6 · Predict before checking

1. Can a Node named `worker-1` exist independently in each namespace?
2. Does `visual-dev` prevent its Pods from reaching `visual-prod`?
3. If you move a command's `-n` from development to production, have you moved the existing Deployment?
4. How would you find all `web` applications across environments without creating another namespace?

<details>
<summary>Check your reasoning</summary>

1. No. Nodes are cluster-scoped.
2. Namespace creation alone does not provide that network isolation; policy and enforcement matter.
3. No. You changed the request scope. Existing objects retain their identity and namespace.
4. Label the relevant resources consistently and query the appropriate resource type across namespaces, with suitable permissions.

</details>

## Expected result

The two `web` Deployments have distinct UIDs, while their Pods can share a Node. This demonstrates name scoping, not security or resource isolation.

[Recorded lab checks](../labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Namespaces](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) — scope, discovery, defaults, initial namespaces, and DNS.
- **[S2]** [Share a cluster with namespaces](https://kubernetes.io/docs/tasks/administer-cluster/namespaces/) — namespace lifecycle and organization.
- **[S3]** [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) and [kubeconfig](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/) — authorization and request context.
- **[S4]** [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) — traffic policy and enforcement requirements.
- **[S5]** [Resource quotas](https://kubernetes.io/docs/concepts/policy/resource-quotas/) — resource-policy scope and limits.
- **[S6]** [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) and [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) — references and qualified Service names.

**Next:** [labels and selectors](09-labels-selectors.md) — find changing sets of objects without tracking their generated names.
