# 09 · Labels and selectors: describe objects, choose a set

**Problem → grouping → selection effects** · About 30 minutes

[Previous: namespaces](08-namespaces.md) · [Learning journey](../README.md) · [Next: Deployments and ReplicaSets](10-deployments-replicasets.md)

Canvas frame **09 · Labels & selectors — query sets, connect resources**

**Analogy:** Labels and selectors are like hashtags plus a saved search: metadata describes items, and a query picks the current matching set.

**Where it breaks:** Each Kubernetes consumer defines its own selector and effect.

**Web thread:** The `web` Pods keep stable application labels while generated Pod names and UIDs change. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: object names change, but the application remains

A ReplicaSet replaces `web-abc-123` with another Pod. A release introduces a new Pod-template hash. If a script or router stores a list of Pod names, somebody must keep repairing that list.

The application also has several overlapping dimensions: `app=web`, `environment=dev`, `tier=frontend`. One hierarchy of names or namespaces cannot express every useful grouping.

**Labels** attach identifying key/value metadata to objects. **Selectors** express requirements that choose matching objects. A consumer can reevaluate the rule as objects and labels change. The rule describes membership; the consumer determines what happens to the selected objects. [S1]

## The visual model

![Labels and selectors diagram: a query for selector-sample Pods in dev or staging matches sample-a and sample-b, excludes sample-c with a missing environment label, and distinguishes selection from owner references.](../diagrams/09-labels-selectors.png)

[Full-size diagram](../diagrams/09-labels-selectors.png) · [Vector SVG](../diagrams/09-labels-selectors.svg) · [Editable frame](../diagrams/09-labels-selectors.excalidraw)

Follow the two selected arrows. Then change the operator mentally: a negative query has different behavior for missing labels.

## 2 · Labels are dimensions; selectors are predicates

```yaml
metadata:
  labels:
    app: web
    environment: dev
    tier: frontend
```

Label keys and values have documented syntax and length constraints. Automation should use a suitable DNS prefix for its own label keys. `kubernetes.io/` and `k8s.io/` prefixes are reserved for Kubernetes components. Labels are intended to identify and select objects; arbitrary descriptive metadata belongs in annotations. [S1, S2]

| Selector | Meaning |
| --- | --- |
| `app=web` | Key `app` has value `web` |
| `app=web,tier=frontend` | Both requirements must match |
| `environment in (dev,staging)` | That key has one of those values |
| `environment!=dev` | Value differs from `dev`, **or the key is absent** |
| `environment notin (dev)` | Also includes objects missing that key |
| `environment` | The key exists, regardless of value |
| `!environment` | The key does not exist |

Comma-separated requirements are **AND**. `in (dev,staging)` offers alternatives for one key. It does not provide an arbitrary OR between different requirements. Empty-selector behavior is defined by the API that consumes it; do not assume it universally means “none” or universally means “all.” [S1]

### Every consumer has a contract

| Consumer | Selection scope and effect |
| --- | --- |
| `kubectl get pods -l ...` | Filters the Pod list within the query's namespace scope |
| ReplicaSet `.spec.selector` | Identifies Pods it can manage/acquire within its namespace, alongside ownership rules |
| Pod `nodeSelector` | Constrains eligible Nodes using Node labels, a different placement use case |

Selectors appear in different API shapes. A ReplicaSet supports `matchLabels` and set-based `matchExpressions`. Do not paste the full CLI selector string into any field named `selector` and expect it to work. [S1, S3]

The same labels can be reused by other consumers, each with its own effect. We will meet the network-discovery consumer after the Pod network model.

For example, a ReplicaSet can select Pods labeled `app=web` in either environment:

```yaml
selector:
  matchLabels:
    app: web
  matchExpressions:
    - key: environment
      operator: In
      values: [dev, staging]
```

## 3 · Architecture fit: selection is not ownership

ReplicaSets use selectors to find candidate Pods. Pod `metadata.ownerReferences` records the ownership relationship, including the owner's UID. A matching Pod with no controlling owner can be acquired by a ReplicaSet. Overlapping workload-controller selectors can therefore create conflicts or surprising adoption. [S3]

A Service selecting a Pod does not become that Pod's owner. A `kubectl get` query selecting it does not manage it. Matching is only the first part of the consumer's behavior.

Deployment files also contain several metadata locations:

```yaml
metadata:
  labels:                  # Labels on the Deployment object
    app: web
spec:
  selector:
    matchLabels:           # Stable requirements for its managed set
      app: web
  template:
    metadata:
      labels:              # Labels placed on newly created Pods
        app: web
        environment: dev
```

Changing the Deployment's top-level labels does not automatically relabel its Pods. Changing its Pod template can initiate a rollout. In `apps/v1`, a Deployment's selector is immutable after creation, and its template labels must satisfy the selector. Plan stable selector keys; a mutable release label is usually a poor identifier for the entire Deployment's managed set. [S4]

## 4 · Lab: predict membership, then query

Use the local cluster and namespaces from the preceding lessons:

```bash
# Run from the repository root; source this helper in each terminal.
source labs/08-12-application/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/selector-samples.yaml"
k -n visual-dev get pods -l app=selector-sample --show-labels
```

The sample Pods use `app=selector-sample`, so they do not match the `web` ReplicaSet selector. They are standalone query examples; deleting one does not cause a Deployment to recreate it.

| Pod | `environment` | `tier` |
| --- | --- | --- |
| sample-a | dev | frontend |
| sample-b | staging | backend |
| sample-c | absent | frontend |

Predict each result, then run:

```bash
k -n visual-dev get pods -l 'app=selector-sample,environment in (dev,staging)'
k -n visual-dev get pods -l 'app=selector-sample,environment!=dev'
k -n visual-dev get pods -l 'app=selector-sample,environment,environment!=dev'
```

Expected sets are `{sample-a, sample-b}`, `{sample-b, sample-c}`, and `{sample-b}`. Requiring existence explicitly removes the missing-key case.

Inspect the separate metadata locations:

```bash
k -n visual-dev get deployment/web -o yaml
k -n visual-dev get pods -l app=web --show-labels
k -n visual-dev get replicasets -l app=web
k -n visual-dev label deployment/web learning.example.com/reviewed=true --overwrite
k -n visual-dev get replicasets -l app=web
```

That final label is on the Deployment object. It does not change the Pod template or create a template revision. Avoid experimenting by removing a controller's selector labels from its managed Pods: membership changes can trigger actual reconciliation or alter traffic.

## 5 · Tradeoffs and design choices

| Benefit | Cost or failure mode | Related concept |
| --- | --- | --- |
| Dynamic set membership | A relabel can unexpectedly change routing, adoption, or policy membership | Stable conventions, admission validation, and explicit field ownership |
| Flexible overlapping dimensions | Broad selectors can choose more than intended | Narrow requirements, negative-query tests, and namespace scope |
| Reusable API mechanism | Consumers support different selector forms and empty-selector semantics | Resource-specific API contracts and discovery |
| Small searchable metadata | Excessive or high-cardinality dimensions complicate tools and downstream metrics | Deliberate metadata design; annotations for non-selecting information |
| Grouping without a new namespace | Matching labels do not enforce authorization or network isolation by themselves | RBAC, NetworkPolicy, and appropriate namespace boundaries |

Use labels when another actor needs to select or organize resources by that dimension. Use annotations for descriptions, tool metadata, or payloads that should not serve as selectors. Use names/UIDs for specific identity, and namespaces for the resource's logical scope. [S1, S2]

Treat selector keys as a contract shared by deployment tools, controllers, routing, policy, and observability. Review a label migration with all those consumers in mind.

## 6 · Predict before checking

1. Does `environment!=prod` mean that every result has an `environment` label?
2. Can one Pod match both an application's query and an owner's query?
3. Does a Service selecting a Pod own it?
4. Does changing `Deployment.metadata.labels` change `Deployment.spec.template.metadata.labels`?
5. Can the ReplicaSet controller acquire a matching standalone Pod?

<details>
<summary>Check your reasoning</summary>

1. No. Require key existence if that is part of the intent.
2. Yes. A Pod can carry several labels and match several selectors.
3. No. Selection and ownership are distinct.
4. No. They are separate fields on different object/template layers.
5. Yes, when the Pod satisfies the documented ownership and selector rules. Keep experimental standalone Pods outside workload selectors.

</details>

## Expected result

The three queries return the sets above. Adding the top-level Deployment label leaves its Pod template and ReplicaSet UID set unchanged.

[Recorded lab checks](../labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Labels and selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) — syntax, query operators, missing keys, AND, selector forms, and overlap.
- **[S2]** [Annotations](https://kubernetes.io/docs/concepts/overview/working-with-objects/annotations/) — non-selecting metadata.
- **[S3]** [ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) — selectors, owner references, and adoption.
- **[S4]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — selector immutability, template labels, and rollout triggers.
- **[S5]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — selector-based backend discovery.

**Next:** [Deployments and ReplicaSets](10-deployments-replicasets.md) — turn a selected set into a replicated workload that can change over time.
