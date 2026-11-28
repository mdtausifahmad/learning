# 05 · Control plane components: shared state, separate decisions

**API server, etcd, scheduler, and controllers** · Foundations · About 30 minutes · No cluster required

[Previous: nodes and clusters](04-nodes-clusters.md) · [Learning journey](../README.md) · Canvas frame **05 · Control plane — shared state & independent loops**

**Analogy:** The control plane is like specialist desks sharing one authoritative work ledger.

**Where it breaks:** Controllers, scheduler, and API server run independent loops rather than one synchronous dispatcher.

**Web thread:** A `web` request becomes API state that different control-plane actors observe and act on. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: accepting intent is not the same as executing it

We want two replicas of our `web + sync` application. The cluster has machines that can run them. Who should record that request, create the Pod objects, choose their nodes, and react when one disappears?

A deployment script could issue a sequence of commands and wait for each result. But the cluster keeps changing after the script finishes. A node can fail, a process can restart, and a user can change the target replica count. The system needs both **a persistent record of intent** and **ongoing decisions that react to observed state**.

Kubernetes divides those responsibilities among control-plane components. They coordinate through the API server and API objects. Controllers use independent control loops rather than one monolithic workflow that must run every action in a fixed sequence. [S1, S2, S3]

The question for this lesson is: **which component owns each part of turning “run two replicas” into useful work, and what happens when one part cannot progress?**

## The visual model

![Excalidraw: the API server is the shared coordination point for controllers, scheduler, node agents, and an optional cloud controller; etcd persists API state, while kubelet and the runtime execute containers outside the control-plane boundary.](../diagrams/05-control-plane-components.png)

[Full-size diagram](../diagrams/05-control-plane-components.png) · [Vector SVG](../diagrams/05-control-plane-components.svg) · [Editable Excalidraw frame](../diagrams/05-control-plane-components.excalidraw)

First read the component map. Follow each component's connection back to the API, rather than tracing a controller-to-scheduler command chain. Then use the progression and failure panels below it. The blue boundary groups logical responsibilities; it does not specify one machine, one process, or a highly available deployment.

## 2 · API server: a shared interface and request boundary

**Problem it addresses.** Users, controllers, schedulers, and node agents all need to inspect or change cluster information. Giving every participant its own private representation or direct access to storage would leave coordination and access checks to each participant.

**How it helps.** `kube-apiserver` exposes the Kubernetes HTTP API. Clients use it to query and manipulate API objects. `kubectl` is one client; built-in components and other programs are clients too. The API server is the front end of the control plane. [S1, S2]

For our object-write example, distinguish the request checks:

| Check | Question it addresses |
| --- | --- |
| **Authentication** | Who is making this request? |
| **Authorization** | May that identity perform this action? |
| **Admission** | Should this covered operation be admitted, and should the object be modified or defaulted? |
| **API validation** | Does the object satisfy the applicable API rules? |

These checks can reject a request before the intended write is stored. Admission does not run for ordinary requests that merely read objects. We will study the security mechanisms separately; the point here is to locate this boundary. [S7]

An **admission controller** participates in request handling. A **Deployment controller** reconciles workload state over time. Despite the shared word “controller,” they are different responsibilities. An accepted Deployment write does not mean its workload controller has already created Pods. [S3, S7, S8]

**Limit:** the API server is a coordination dependency. Replicating it does not repair failed storage or make an impossible placement feasible.

## 3 · etcd: preserve API state beyond a component's memory

**Problem it addresses.** If intent and coordination information existed only in a process's memory, restarting that process would lose that information.

**How it helps.** In the standard architecture described here, Kubernetes serializes API object state into **etcd**, a consistent key-value store. The Deployment's declared target and the subsequently created resources are persisted through the API's storage path. Normal built-in coordination uses the Kubernetes API; controllers and the scheduler do not bypass it to manage workload records directly in etcd. Administrative etcd operations are a separate activity. [S1, S2, S3, S4, S6]

Stored API state describes intended and reported state; the application process itself runs on a worker node.

**Limit:** etcd needs reliable network and disk I/O, plus backup and recovery. An extra API-server instance does not replace a healthy state store. [S6]

An etcd snapshot does not contain external volume data, image-registry contents, or application memory. Those need separate recovery plans; see [the images lesson](02-containers-images-registries.md) and [the Pods lesson](03-pods.md).

## 4 · Controller manager: keep asking what work is missing

**Problem it addresses.** Persisting `replicas: 2` does not create two running application instances. Even after they exist, one can disappear. Something must keep comparing the managed workload with its desired state.

**How it helps.** `kube-controller-manager` runs built-in controllers. Each observes relevant API resources and makes changes toward its desired state. The controllers have distinct responsibilities, even though many run in the same process. [S1, S3]

For our example:

```text
Deployment controller: manage the Deployment's ReplicaSet(s)
ReplicaSet controller: maintain the requested population of Pod objects
```

The Deployment manages ReplicaSets; a ReplicaSet creates Pods and replaces deleted Pods to maintain its target. [S8]

A controller creates or updates **API objects**; it does not run application containers. Other components observe the resulting state and act on their own responsibilities. [S3]

**Limit:** progress depends on the relevant controller observing and acting. If a managed resource is missing or stalled, identify which controller owns it.

Custom controllers can run in or outside the cluster; the reconciliation pattern is the same. We will revisit operators later. [S3]

## 5 · Scheduler: choose placement for already-created, unassigned Pods

**Problem it addresses.** A Pod object describes work to execute, but its requirements must be matched to one suitable node. Different Pods have different resource and placement constraints.

**How it helps.** `kube-scheduler` observes Pods without assigned nodes. It filters candidate nodes, scores feasible choices, and records a placement through the API server in a process called **binding**. If no node is suitable, the Pod remains unscheduled. [S4]

That is different from creating the Pod object. In our example, the ReplicaSet controller creates the Pod, the scheduler chooses its node, and the node's kubelet and runtime execute it. The scheduler does not create containers or make a 4-CPU node fit a 6-CPU Pod.

**Limit:** a running scheduler cannot make an infeasible Pod fit. Scheduler availability and suitable capacity are separate requirements. See the [previous lesson](04-nodes-clusters.md) for node capacity and resource requests.

## 6 · Optional cloud controller: connect cluster intent to provider APIs

**Problem it addresses.** Some cluster behavior needs cloud-specific information or changes outside Kubernetes: for example, cloud node metadata, routes, or provider load balancers. Hard-coding every provider's behavior into the core responsibilities would tightly couple their evolution.

**How it helps.** `cloud-controller-manager` groups provider-specific controllers and integrates Kubernetes with the cloud provider's API. Its documented responsibilities include cloud node information, routes where appropriate, and provider infrastructure for Services that require it. The separation lets provider integration evolve independently of core Kubernetes behavior. [S1, S5]

The diagram shows both interactions: it observes or changes relevant Kubernetes API state, and it makes provider-specific calls outside that API boundary. It is optional and its deployment can vary.

**Limit:** provider APIs, permissions, and configuration can block external work even when the Kubernetes API is healthy. [S5]

Do not equate the cloud controller with every form of cloud automation. Provisioning more worker machines, as discussed under node autoscaling in the previous lesson, is a separate responsibility from the provider-controller roles listed here.

## 7 · Trace one request: from two replicas to execution

Assume a valid Deployment with a Pod template for `web + sync`, working relevant controllers, and a cluster that can place and start the workload. Only our application's resources are considered below. Policies, defaults, and other workloads can affect a real request.

| Observation or action | Responsible component | What has actually happened |
| --- | --- | --- |
| Submit the Deployment | You or a client such as kubectl | A request has reached the API boundary |
| Check and store an accepted write | API server and its storage path into etcd | The Deployment's intent is persisted; containers need not exist yet |
| Manage the Deployment's ReplicaSet | Deployment controller | The relevant ReplicaSet state is created or adjusted through the API |
| Create the missing Pod objects | ReplicaSet controller | Pod A and Pod B exist as API resources; they may be unassigned |
| Choose nodes and record bindings | Scheduler | Placements are recorded through the API |
| Run the assigned containers and report status | Node kubelet and runtime | Images are obtained as needed and container execution progresses |
| Observe and report the workload's progress | Relevant node components and controllers | Reported status changes as the system observes execution |

This walkthrough follows the standard Deployment/ReplicaSet/Pod relationship and component responsibilities. [S1, S3, S4, S8]

The rows are **a possible progression**, not a synchronous call stack. Components independently observe API state and make changes; their work can interleave.

Creating a Deployment does not atomically create and start Pods or make the application ready. Check the intermediate resources and rollout status.

### Inspect the result (optional)

With a cluster and a Deployment named `web`, these commands show the workload progression. Replace `web` and the example Pod name with your own:

```bash
kubectl get deployments,replicasets,pods -o wide
kubectl rollout status deployment/web
kubectl describe pod/web-abc123
```

### If Pod A is deleted later

The declared count still requires two. The ReplicaSet can create replacement Pod C; the scheduler considers its placement and a kubelet works to execute it. This is reconciliation continuing after the original request. [S3, S8]

## 8 · Failure boundaries: what is missing tells you where to look

The following is a diagnostic starting point, not a guarantee of one root cause per symptom.

| Observation | Boundary to investigate | Important qualification |
| --- | --- | --- |
| Deployment write is rejected | Request contents and API access/admission/validation policy | A policy rejection is not evidence that a workload controller is broken. |
| Normal API changes cannot be persisted | API/storage path and etcd health | Adding workers does not repair failed coordination storage. |
| Deployment exists, but the expected ReplicaSet or Pods do not appear | Relevant controller, resource relationships, and reported errors | The existence of intent does not establish reconciliation progress. |
| Pod exists but has no node assignment | Scheduler and feasible-node constraints | An operational scheduler may correctly find no suitable node. |
| Pod is bound but the application is unavailable | Node execution, image access, configuration, dependencies, and readiness | Successful placement is one stage of the outcome. |
| A provider-managed resource does not appear | Cloud-controller behavior, configuration, permissions, and provider API | Kubernetes API acceptance does not establish external provider completion. |

The official etcd failure example is especially useful for the mental model: already scheduled Pods **might continue running** while the cluster cannot make state changes or schedule new Pods. Application execution and control-plane coordination are related health dimensions, not the same signal. [S6]

Conversely, a responding API does not prove that controllers are keeping up, the scheduler can place work, or applications are available. Measure the progress and outcomes that matter at the relevant boundaries. [S3, S4, S8]

## 9 · Why keep these responsibilities separate?

The API gives components a shared contract, etcd preserves state, and independent loops handle reconciliation, placement, and provider-specific work. This separation makes responsibilities easier to evolve and diagnose, but creates multiple asynchronous dependencies and no single global completion signal. Managed services change who operates these components, not the responsibilities themselves. [S1, S2, S3, S4, S5]

A useful staff-level review question is:

> Where is intent persisted, which loop owns the next decision, what evidence shows progress, and which dependency can block that decision?

## 10 · A prediction exercise

1. An authorized Deployment request passes admission and is stored. Does that establish two available application replicas?
2. You find two Pod objects with no node assignment. Which component normally chooses placement? Does it start containers?
3. A Pod is deleted from a Deployment-managed ReplicaSet. Must the user resubmit the Deployment or create a new ReplicaSet for every replacement?
4. An admission controller rejects an object. Is that the same event as a ReplicaSet controller failing to create a Pod later?
5. You add API-server instances, but the etcd cluster cannot make the required state changes. Has the underlying persistence problem been solved?
6. A native cloud-controller integration is waiting on a provider operation. Does a successful Kubernetes API response establish provider completion?
7. Why can a cluster have application processes still running while it cannot schedule new work?

<details>
<summary>Check your explanation</summary>

1. No. Persisted intent is followed by separate reconciliation, placement, execution, and readiness work.
2. The scheduler chooses and records a feasible placement. The kubelet and runtime execute containers on the selected node.
3. No. The existing managing ReplicaSet can create a replacement; continuing reconciliation is its responsibility.
4. No. Admission is part of request handling. Workload reconciliation acts on API state over time and has its own possible errors.
5. No. More front ends do not repair a state store that cannot perform the required work.
6. No. Provider integration is a separate asynchronous boundary to inspect.
7. Existing node execution is distinct from the control plane's ability to change coordinated state. The etcd failure example explicitly permits that situation; it is not a guarantee that the application remains healthy.

</details>

You are ready to continue when you can point to **who accepts requests, who persists API state, who creates missing work, who chooses placement, and who executes it**.

## Official sources

Checked on **21 November 2026**. The scenario, diagrams, diagnostic guide, and exercises are teaching material grounded in these official Kubernetes pages. The architecture is the standard built-in flow described here; specialized backends, custom schedulers, API extensions, and version-specific implementation details are outside this lesson.

| Source | Supports |
| --- | --- |
| [S1 · Cluster Architecture](https://kubernetes.io/docs/concepts/architecture/) | Component responsibilities, logical controllers versus shared process, API-server replication, optional provider logic, node execution |
| [S2 · The Kubernetes API](https://kubernetes.io/docs/concepts/overview/kubernetes-api/) | API clients, common coordination interface, object state, serialized persistence in etcd |
| [S3 · Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) | Independent control loops, state observation and API changes, separation from execution, extension with custom controllers |
| [S4 · Kubernetes Scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/) | Unassigned Pods, filtering/scoring, feasible nodes, binding through the API |
| [S5 · Cloud Controller Manager](https://kubernetes.io/docs/concepts/architecture/cloud-controller/) | Provider decoupling, optional deployment choices, node/routes/Service integration, Kubernetes and provider API access |
| [S6 · Operating etcd Clusters for Kubernetes](https://kubernetes.io/docs/tasks/administer-cluster/configure-upgrade-etcd/) | Durable backing store, network/disk dependencies, backups and recovery, majority-failure consequences |
| [S7 · Controlling Access to the Kubernetes API](https://kubernetes.io/docs/concepts/security/controlling-access/) | Authentication, authorization, admission, validation, rejection before storage, admission versus ordinary reads |
| [S8 · Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | Deployment/ReplicaSet/Pod management, background creation, replacement, rollout status and failure conditions |
| [S9 · Control Plane to Node Communication](https://kubernetes.io/docs/concepts/architecture/control-plane-node-communication/) | API hub-and-spoke pattern, node API usage, component communication boundaries |

Icons reuse the [existing library assets](../diagrams/icons/README.md), including the cloud-controller icon from your library. The diagram's control-plane outline is a conceptual group inside one native lesson frame.

**Next: [API objects, spec, and status](06-api-objects-spec-status.md).** The components coordinate through object state. How do we express intent, identify a particular object, and distinguish the target from reported progress?
