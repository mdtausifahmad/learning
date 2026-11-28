# 06 · API objects, spec, and status: a shared record of intent and progress

**Objects, identity, desired state, and observations** · Foundations · About 30 minutes · No cluster required

[Previous: control plane components](05-control-plane-components.md) · [Learning journey](../README.md) · Canvas frame **06 · API objects — identity, spec & reported status**

**Analogy:** An API object is like a submitted order plus a delivery-status record: spec says what is requested, status says what has been observed.

**Where it breaks:** Reconciliation is continuous, and status is not a final receipt.

**Web thread:** Read `web` intent and observed progress separately. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: “request accepted” does not tell us what is running

Our `web + sync` application has two replicas. We ask Kubernetes for three. The command succeeds, but only two Pods are ready.

Has Kubernetes lost the request? Has a controller noticed it? Is the third Pod waiting for a node, unable to pull its image, or failing readiness checks?

A shell script can issue a command, but its request disappears when it exits unless the target is stored; independent actors also need shared state, and a successful command does not prove later work succeeded. We need a durable, inspectable record that separates **what we want** from **what has been observed**.

Kubernetes provides API objects for this coordination. Objects are persistent entities that represent the state of the cluster. For resources such as a Deployment, the object includes a desired specification and system-reported status. Controllers repeatedly work toward the desired state. An accepted write records intent; execution proceeds through the components we studied in [Lesson 05](05-control-plane-components.md). [S1, S5, S8]

The question for this lesson is: **which object are we inspecting, what did we request, and what evidence shows progress toward that request?**

## The visual model

![Excalidraw lesson: a Deployment API object separates metadata, desired spec, and reported status; the API server coordinates controllers and node agents; four scale-up snapshots distinguish accepted intent, controller observation, and ready replicas.](../diagrams/06-api-objects-spec-status.png)

[Full-size diagram](../diagrams/06-api-objects-spec-status.png) · [Vector SVG](../diagrams/06-api-objects-spec-status.svg) · [Editable Excalidraw frame](../diagrams/06-api-objects-spec-status.excalidraw)

Read the object, follow the actors, then compare the four snapshots. Green status text means “reported observation,” not necessarily “healthy.”

## 2 · Manifest, API object, and running application

These are three related things with different roles:

| Thing | What it is | In our example |
| --- | --- | --- |
| **Manifest** | Authored YAML or JSON describing an API request's object data | A Deployment definition with `spec.replicas: 3` |
| **API object** | The cluster's stored representation, accessed through the Kubernetes API | The `web` Deployment, including server metadata and reported status |
| **Physical execution** | Processes and supporting resources on actual infrastructure | Containers executing inside Pods on nodes |

YAML is a convenient input and output format. It is not the running workload itself. An object retrieved from the API can contain defaulted fields, server-assigned metadata, and status that were absent from the authored manifest. [S1, S5]

The recurring `web + sync` example uses a Deployment that manages replicas of a Pod template. The Deployment object is distinct from its ReplicaSet and Pod objects. Each has its own identity and resource-specific fields. The Deployment controller and ReplicaSet controller coordinate through those resources; the scheduler assigns Pods, and kubelets and runtimes execute them. [S8, S9]

## 3 · Read one object before memorizing commands

Here is a **fictional, selected-field snapshot**, not a complete runnable Deployment manifest. We omit the required selector and Pod template so the object contract is easier to see. The short UID placeholder is explanatory text rather than an actual cluster UID.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  namespace: learn
  uid: <deployment-incarnation-A>
  generation: 8
  resourceVersion: "1042"
spec:
  replicas: 3
status:
  observedGeneration: 8
  readyReplicas: 2
```

| Field | What it tells you | Example |
| --- | --- | --- |
| `apiVersion` | API group and representation version | `apps/v1` |
| `kind` | Object kind | `Deployment` |
| `metadata` | Name, namespace, UID and bookkeeping | `learn/web`, one object incarnation |
| `generation` | Desired-state revision | `8` |
| `resourceVersion` | Stored-object revision for concurrency and change observation | `"1042"` |
| `spec` | Requested outcome | Three replicas |
| `status` | Component-reported observation | Generation 8 observed; two replicas ready |
| `status.observedGeneration` | Generation observed by a controller, when defined for the resource | `8` |

Fields vary by resource; consult the API reference for the kind and version you use. [S1, S5, S6]

### `spec`: intent that authorized clients can change

For a Deployment, `.spec.replicas` requests a Pod count; the spec also holds the Pod template and rollout strategy. Users, automation, and autoscalers can update desired state, subject to authorization and validation. [S1, S6, S9]

The declaration is a target, not a reservation of sufficient capacity or proof that an image can start. A controller must act, and downstream placement and execution must succeed.

### `status`: a reported observation with resource-specific meaning

For this Deployment:

- `.status.observedGeneration` is the generation observed by the Deployment controller.
- `.status.readyReplicas` counts targeted non-terminating Pods with the Ready condition.
- `.status.conditions` carries the latest available observations about the Deployment's state. [S6]

Status is persisted information reported by components and can lag real events. Writing a status value by hand does not start a container. [S1, S8]

## 4 · Object identity: which “web” do you mean?

**Problem.** A name is readable, but many kinds and namespaces can contain something named `web`. A deleted object can also be replaced by a new object using the same name.

Within one cluster, an object's address is determined by **API group + resource type + namespace, when namespaced + name**. A resource type is the API collection such as `deployments`; a kind such as `Deployment` describes the object representation. [S2, S5]

For our example:

```text
API group: apps
resource: deployments
namespace: learn
name: web

Example API path:
/apis/apps/v1/namespaces/learn/deployments/web
```

The path includes a served API version to select a representation. **API version is not part of object identity.** If a resource is served in multiple versions, using another supported representation does not give you an independent object at the same address. API group and resource type still matter. [S2, S5]

Namespaces scope names for namespaced resources such as Deployments and Pods. Nodes are cluster-scoped. A namespace is useful context; it is not, by itself, a complete security boundary. We will study namespaces and access controls separately. [S3]

The server-assigned **UID** distinguishes object incarnations across the lifetime of the cluster:

```text
Deployment learn/web, UID A
        ↓ deleted, then a new Deployment is created
Deployment learn/web, UID B
```

The address was reused; the object identity across time changed. Scaling the existing Deployment keeps its UID. Deleting and recreating it produces a new UID. This distinction becomes essential when we study owner references and garbage collection: relationships must distinguish the original owner from a later object that happens to have the same name. [S2, S7]

Operationally, also establish **which cluster/context** you are querying. The same object address can exist independently in many clusters.

## 5 · A scale-up in four snapshots

All numbers below are illustrative. These are selected snapshots from one possible progression, not a guarantee that a client will observe every intermediate state. The Deployment keeps the same UID throughout.

| Snapshot | `metadata.generation` | `spec.replicas` | `status.observedGeneration` | `status.readyReplicas` | Interpretation |
| --- | ---: | ---: | ---: | ---: | --- |
| A · Initially converged | 7 | 2 | 7 | 2 | The controller has observed this desired revision and reports two ready Pods |
| B · Scale write accepted | 8 | 3 | 7 | 2 | New intent is stored; the controller has not yet reported observing it |
| C · Change observed | 8 | 3 | 8 | 2 | The controller has observed the revision; the desired count is still not ready |
| D · If startup succeeds | 8 | 3 | 8 | 3 | Three targeted Pods are reported ready |

Changing `.spec.replicas` in this example advances the Deployment's generation. Do not turn that example into a universal rule that every metadata change, every status change, or every resource kind follows identical generation behavior. `generation` represents a desired-state generation; interpret its behavior using the resource's contract. [S6, S7]

**B answers “was the new intent recorded?” C answers “has the controller reported seeing that revision?” D adds evidence about replica readiness.** None of these numbers alone proves that real customer requests succeed.

For example, C can persist because the new Pod cannot pull an image, cannot be scheduled, or fails its readiness checks. Compare the current generation with observed generation, then read conditions and investigate the relevant child objects and events. A Deployment's `Available=True` condition also does not necessarily mean all desired replicas are ready; its semantics include minimum availability under the rollout configuration. [S6, S9]

Conditions are typed observations, not a universal success field. For a stalled Deployment, a condition can report:

```yaml
type: Progressing
status: "False"
reason: ProgressDeadlineExceeded
```

`True` means only that this condition holds; it does not mean the whole rollout is healthy. Kubernetes does not automatically roll back just because this condition appears. [S9]

## 6 · Architecture recap: separate objects, separate reports

A client writes the Deployment through the API server. Controllers create and manage ReplicaSets and Pods, the scheduler assigns Pods, and kubelets report Pod observations. The Deployment controller summarizes those observations in Deployment status; a kubelet does not directly update `readyReplicas`. Each step is asynchronous, so an accepted write can coexist with a stalled application. [S1, S3, S4, S8, S9]

## 7 · `resourceVersion`: protect updates when multiple actors write

**Problem.** Two clients read the same object. One changes it. The other writes a replacement based on its older copy and could overwrite the first client's change.

For a replacement update (`PUT`), include the `metadata.resourceVersion` from the object you read. If it is stale, the server returns **`409 Conflict`**. Reread the object, recompute the intended change, and retry. Conditional patches can also protect against lost updates. [S4]

Do not replay an old replacement body with a fresh version token; recompute it against the current object.

<details>
<summary>Advanced note: resource versions and watches</summary>

Treat `resourceVersion` as an opaque string; do not compare values unless the API documentation explicitly permits it. Watches also use resource versions. If requested history has expired, the API can return `410 Gone`; relist and restart the watch. [S4]

</details>

## 8 · Tradeoffs and when to use this model

| What the object model gives us | Cost or remaining problem | Related concept and its limit |
| --- | --- | --- |
| Durable, inspectable intent | Accepted intent may remain unfulfilled | **Reconciliation and diagnostics** locate blocked work; they cannot create capacity or fix application bugs. |
| Separate desired and observed state | Observations can lag, and no field proves the whole service works | **Generation, conditions, probes, events, and application signals** provide different evidence. |
| Shared objects for many clients | Writes can conflict, and teams can disagree about field ownership | **Conditional updates and server-side apply** help manage conflicts; teams still decide who owns fields such as replica count. |
| Names, namespaces, and versioned schemas | Names can be reused; fields differ by resource and API version | **UID, kubeconfig context, API discovery, and compatibility planning** clarify identity and the API contract. |

Use durable API objects and reconciliation when desired outcomes must outlive the initiating client and independent components need to keep working toward them. A script or imperative command can suit a bounded task, but success at command completion does not provide recovery from later failures. Both declarative files and imperative `kubectl` commands need a way to observe the result.

## 9 · Prediction exercises

Try these before expanding the answers. No cluster is needed.

1. The Deployment has `generation: 8`, `observedGeneration: 7`, and two ready replicas. Can you conclude the new three-replica target has been processed?
2. Now `observedGeneration` is 8, but only two replicas are ready. Is the controller necessarily broken?
3. `learn/web` is deleted and a new Deployment is created with the same name. Which field distinguishes it from the old one?
4. Two clients read resource version `"1042"`. One updates the object; the other sends a replacement with `"1042"`. What response should the stale client handle?
5. You write `readyReplicas: 3` into reported status with appropriate access. Have you started another replica?
6. Three replicas are ready. Have you proved that checkout requests succeed against a healthy database?

<details>
<summary>Check your reasoning</summary>

1. **No.** The reported observation is behind the current desired generation. It provides no evidence that the controller has processed generation 8.
2. **No.** It may have processed the request correctly while placement, image startup, or readiness is blocked. Inspect conditions, Pods, and events.
3. **UID.** The address is reused, but the new object has a different incarnation.
4. **`409 Conflict`.** Reread, recompute the intended change, and retry appropriately.
5. **No.** A reported value does not execute a process. Diagnose and change the underlying system or desired state through the responsible mechanisms.
6. **No.** Readiness is useful evidence with configured semantics. Verify the user-facing outcome and relevant dependencies as well.

</details>

When we have a local cluster in the next lesson, these read-only commands will expose the same model. They assume namespace `learn` and Deployment `web` exist; this lesson has not created them:

```bash
kubectl get deployment web -n learn -o yaml
kubectl describe deployment web -n learn
kubectl explain deployment.spec.replicas
kubectl explain deployment.status
```

Look for metadata, desired spec, reported status, and events. Do not copy server-generated fields or observed status wholesale into an authored configuration just because `get -o yaml` prints them. [S1, S7]

## Official sources

All Kubernetes behavior in this lesson is grounded in the official Kubernetes documentation. Snapshots, numbers, scenarios, and exercises are original teaching examples. Sources consulted on 21 November 2026; your cluster's supported API versions and fields remain relevant.

- **[S1]** [Kubernetes Objects](https://kubernetes.io/docs/concepts/overview/working-with-objects/) — persistent objects, spec/status, manifests, object management.
- **[S2]** [Object Names and IDs](https://kubernetes.io/docs/concepts/overview/working-with-objects/names/) — address uniqueness, API-version independence, names, and UID.
- **[S3]** [Namespaces](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) — namespaced and cluster-scoped resources and namespace use.
- **[S4]** [Kubernetes API Concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/) — subresources, conditional updates, conflict handling, watches, and resource-version semantics.
- **[S5]** [The Kubernetes API](https://kubernetes.io/docs/concepts/overview/kubernetes-api/) — HTTP API, resource types, discovery, groups, and versions.
- **[S6]** [Deployment v1 API reference](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/deployment-v1/) — Deployment spec/status fields and status subresource.
- **[S7]** [ObjectMeta reference](https://kubernetes.io/docs/reference/kubernetes-api/common-definitions/object-meta/) — generation, UID, resourceVersion, and owner references.
- **[S8]** [Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) — independent loops, desired state, and reported state.
- **[S9]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — Deployment/ReplicaSet relationships, progress, availability, and stalled-rollout behavior.

**Next:** [local cluster setup and kubectl](07-local-cluster-kubectl.md) — inspect real objects, make a small change, and compare stored intent with reported progress.
