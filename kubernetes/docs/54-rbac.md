# 54 · RBAC: grant actions at an explicit scope

**Problem → named rules and bindings → effective API permissions** · About 45 minutes

[Previous: ServiceAccounts and authentication](53-serviceaccounts-authentication.md) · [Learning journey](../README.md) · [Next: Pod security](55-pod-security.md)

Canvas frame **54 · RBAC — grant actions at an explicit scope**

## 1 · The problem: identity alone cannot decide which actions are acceptable

`web-reader` can authenticate, but should only read `apps/web-config`. It should not inherit permission to read every Secret, change every Deployment or inspect every namespace. Granting broad access to make one failing call work expands the consequences of a compromised or buggy client.

Role-based access control connects subjects to rules describing allowed API operations. A binding supplies the relationship and scope. Kubernetes RBAC permissions are **additive**: any matching grant can allow the action, and RBAC has no explicit deny rule to cancel another grant. [S1]

**Analogy:** A badge identifies a worker; an access list permits specific work in specific rooms.

**Where it breaks:** Rules combine across all applicable bindings. Adding an empty access list does not subtract an earlier permission, and a room's namespace does not make its worker machines physically separate.

**Web thread:** Give `apps/web-reader` only `get` on the named ConfigMap `web-config` for the selected example.

## The visual model

![A ServiceAccount subject connects through a namespaced RoleBinding to resource and verb rules; named reads can match while other names, resources and namespaces do not.](../diagrams/markdown/54-rbac.png)

[Full-size diagram](../diagrams/markdown/54-rbac.png) · [Vector SVG](../diagrams/54-rbac.svg) · [Editable frame](../diagrams/54-rbac.excalidraw)

## 2 · Architecture fit: authorization evaluates an API request

Authentication supplies a username and groups. Authorization evaluates attributes including verb, API group, resource/subresource, namespace and possibly object name. RBAC is one Kubernetes authorization mechanism; the actual API server can use a configured authorizer chain. “No matching rule in this lab” is therefore a deliberately narrower statement than a complete audit of a real server. [S1, S2]

| Object | Scope and role |
| --- | --- |
| Role | Namespaced rule set |
| ClusterRole | Cluster-scoped rule definition, including reusable rules for namespaced resources |
| RoleBinding | Grants a Role or ClusterRole's applicable permissions within the binding's namespace |
| ClusterRoleBinding | Grants a ClusterRole's permissions across the relevant cluster scope |

A RoleBinding in `apps` can reference a ClusterRole without making the grant cluster-wide. It can also name a ServiceAccount from another namespace: the subject's home namespace and the grant's target namespace are different fields with different jobs. [S1]

## 3 · Mechanism: match the exact operation

The [fixture](../labs/53-58-security-extension/rbac.example.yaml) defines a Role with:

```yaml
apiGroups: [""]
resources: [configmaps]
resourceNames: [web-config]
verbs: [get]
```

The empty API group string means the core group. The associated RoleBinding names `apps/web-reader` and exists in `apps`.

| Request by that subject | Result from this selected grant |
| --- | --- |
| `get` ConfigMap `apps/web-config` | Matches |
| `get` ConfigMap `apps/other` | Does not match name |
| `get` ConfigMap `other/web-config` | Does not match grant namespace |
| `list` ConfigMaps in `apps` | Does not match verb |
| `get` Secret `apps/web-config` | Does not match resource |

These outcomes assume no other applicable grant. Read all bindings when assessing effective access. `get`, `list` and `watch` are distinct verbs; logs use a subresource such as `pods/log`. A broad Pod read rule does not automatically state every subresource operation. [S1]

`resourceNames` has limits. It cannot restrict top-level create requests by the eventual object name, and name-limited list/watch use requires the matching name field selector. Do not generalize this named `get` example into arbitrary field-level policy. [S1]

## 4 · Inspect indirect permission paths

Minimal RBAC requires more than avoiding `*`. The official good-practices guide identifies paths such as creating workloads, reading Secrets, using privileged identities, impersonating subjects and controlling role grants. For example, permission to create workloads can enable access to credentials available to those workloads within that namespace. [S3]

Special authorization checks around `bind` and `escalate` constrain delegating permissions, while `impersonate` controls acting as another identity. Review them deliberately rather than granting administrative access to bypass a denial. A user-editable workload's selected ServiceAccount is also a policy concern; ordinary RBAC does not provide arbitrary field-value validation for the Pod spec. Admission can add that kind of constraint. [S1, S3]

Authorization answers whether the caller may attempt an action. An authorized write can still fail schema validation, quota or [admission policy](56-admission-policy.md). API access also does not define runtime host privileges; that is the next lesson.

## 5 · Lab: evaluate scope and additive grants

```bash
python3 scripts/verify-security-lessons.py --section rbac
```

The local evaluator checks the five selected requests, confirms that another empty Role does not remove an existing grant, and confirms that reusing a ClusterRole through a RoleBinding remains namespaced.

It covers exact core-resource rules and ServiceAccount subjects only. It does not implement groups, wildcards, every subresource, every RBAC feature, privilege escalation protections or another authorizer. The example grants are not installed.

When a course cluster is available, an administrator with the required impersonation permission could separately inspect an effective decision with:

```bash
kubectl --kubeconfig labs/07-local-cluster/.state/kubeconfig \
  --context kind-k8s-visual-lab auth can-i get configmap/web-config \
  --namespace apps --as=system:serviceaccount:apps:web-reader
```

This command is unrun for this stage. It checks an authorization decision under the server's configuration, not token authentication as that ServiceAccount, successful application behavior or whether every later admission check passes.

## 6 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related mitigation |
| --- | --- | --- |
| Detailed rules | More maintenance as client behavior evolves | Observe required calls and review API changes |
| Wildcard resources/verbs | Can include future capabilities | Explicit supported actions and periodic grant review |
| Shared broad ClusterRoleBinding | Large affected scope | Namespaced bindings where sufficient |
| Read-only permissions | Can still expose sensitive data | Resource-sensitive access design and data classification |
| Workload creation | Indirect credential/runtime powers | Namespace boundaries, admission and Pod security |

At staff level, define the owner of permission changes and how revoked access is verified. Review the subject-to-binding-to-rule graph alongside the resources a subject can cause controllers to create. A short Role file alone is not a complete security review.

## 7 · Predict before checking

1. Does a ClusterRole referenced by a RoleBinding automatically grant access in every namespace?
2. Can an empty Role cancel a broad grant from another binding?
3. Does the example named `get` grant permit listing ConfigMaps?
4. Does `auth can-i` prove the application can authenticate with a projected token?

<details>
<summary>Check your reasoning</summary>

1. No. The RoleBinding grants applicable access within its namespace.
2. No. RBAC grants are additive.
3. No. `list` is a separate verb.
4. No. It evaluates authorization, not the workload's actual credential path.

</details>

## Evidence and limits

The selected rule/scope checks passed offline on **28 November 2026**. No roles or bindings were installed, and no live effective-access or impersonation request was tested. [Recorded checks](../labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Using RBAC authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) — objects, matching, scope and escalation protections.
- **[S2]** [Authorization](https://kubernetes.io/docs/reference/access-authn-authz/authorization/) — request attributes and configured mechanisms.
- **[S3]** [RBAC good practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) — least privilege and indirect escalation paths.

**Next:** [Pod security](55-pod-security.md) — control the execution characteristics of workloads an authorized caller can request.
