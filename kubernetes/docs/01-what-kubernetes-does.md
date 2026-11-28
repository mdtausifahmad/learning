# 01 · What Kubernetes does

**Desired state and reconciliation** · Foundations · About 20 minutes · No cluster required

[Learning journey](../README.md) · Canvas frame **01 · What Kubernetes does — desired state & reconciliation** · [Editable frame](../diagrams/01-what-kubernetes-does.excalidraw)

By the end, you should be able to trace a request for two application replicas from your intent to running containers, then explain what happens when one Pod is deleted.

**Web thread:** Start with the same `web` workload as a desired outcome; later lessons will add its implementation pieces one at a time. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-01)

## Start with the picture

![Excalidraw: desired state enters through the API, controllers reconcile, and workers run containers; deleting Pod B leads to a new Pod C.](../diagrams/01-what-kubernetes-does.png)

[Open the full-size image](../diagrams/01-what-kubernetes-does.png) · [Vector SVG](../diagrams/01-what-kubernetes-does.svg) or [edit the frame in Excalidraw](../diagrams/01-what-kubernetes-does.excalidraw). The image is an export of the editable Excalidraw frame, rather than a separate drawing.

Read left to right: **declare → reconcile → run**. Then read the three snapshots at the bottom. These are teaching stages; they do not mean Kubernetes is one centralized script executing all work in a fixed sequence.

## The problem before the vocabulary

Imagine you have a small web application. Packaging it as a container makes it possible to distribute and run the application. But a running service raises more questions: which machine should run it, what happens when an instance disappears, and how do you keep the requested number of instances running?

Kubernetes is an open source platform for managing containerized workloads and services using declarative configuration and automation. Its building blocks support placement, scaling, service discovery, storage orchestration, and recovery. It does not build your application from source or prescribe your CI/CD, logging, and monitoring systems. [S1]

For this lesson, focus on one responsibility: **keep working toward the outcome you declared**.

## 1 · Declare the outcome

Suppose our desired outcome is:

> Run two replicas of the web application described by this Pod template.

In Kubernetes, we can record that intent using a **Deployment**. Here is only the relevant fragment, not a complete manifest to apply:

```yaml
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  # A complete Deployment also needs a selector and a Pod template.
```

`spec.replicas: 2` describes what we want. It is not a report that two instances are already running. Many Kubernetes objects have a `spec` for desired state and a `status` for the state reported by system components. [S3]

You can submit an object through the Kubernetes API. `kubectl` is one client that makes API calls for you. YAML is a convenient way to author a manifest; the server stores API objects, not your local YAML file. The API server exposes the cluster API, with API data persisted in etcd. [S2, S3]

**Point at the diagram:** the declaration panel represents your intent. The Deployment icon represents an API object; it is not a process that runs your web code.

## 2 · Reconcile: observe, compare, act, repeat

The official controller documentation uses a thermostat as an analogy: you set a desired temperature, the thermostat observes the current temperature, and it acts to reduce the difference. [S4]

Our application's simplified comparison is:

```text
Desired: 2 application replicas
Observed: 1 relevant Pod remains after a deletion
Action: request another Pod
Observe again as scheduling and startup proceed
```

The work is divided among components. For this Deployment example:

1. **The API server accepts and records a valid request.** The desired Deployment becomes shared cluster state.
2. **The Deployment controller manages a ReplicaSet.** A Deployment manages ReplicaSets, which manage the Pods for its revisions. [S5]
3. **The ReplicaSet controller creates the needed Pod objects through the API.** A Pod object describes work to run; creating it does not itself execute a container. [S4, S5]
4. **The scheduler selects nodes for unassigned Pods.** It records placement through the API. [S2, S6]
5. **The kubelet on each selected node works to run its assigned Pods.** It uses a container runtime to run the containers, and reports Pod status to the API server. [S2, S6]

The components continue reacting as state changes. The arrows around the API server show this shared coordination surface. They do not mean that controllers or the scheduler call etcd directly, or that the scheduler starts containers.

For now, treat a **Pod** as the unit that contains one or more containers and is assigned to a node. Our example uses one web container in each Pod. We will study containers, Pods, and each controller separately in later lessons. [S6]

## 3 · Run: connect the concept to the architecture

Go back to **01 · Kubernetes cluster architecture** and locate the same parts. Then use **02 · Kubernetes component hierarchy** to find Pods and containers.

| Place in the architecture | Responsibility in this example |
| --- | --- |
| Outside the cluster: you and an API client | Submit or change the desired Deployment |
| Control plane: API server and etcd | Expose the API and persist cluster API data |
| Control plane: controller manager | Run built-in controllers, including Deployment and ReplicaSet controllers |
| Control plane: scheduler | Select a suitable node for each unscheduled Pod |
| Worker node: kubelet | Reconcile the node's assigned Pod specifications with local execution |
| Worker node: container runtime | Run the application containers |
| Pod on that node | Group the container or containers that run the application instance |

These responsibilities follow the official component and controller documentation. [S2, S4, S6] The drawing uses one worker node to keep the example readable. Asking for two replicas does not, by itself, express a requirement to spread them across two nodes.

There are two different relationships here. **Ownership** is Deployment → ReplicaSet → Pods. **Placement** is a Pod assigned to a node, with containers inside that Pod. A Deployment is not a physical box containing worker nodes.

## Trace a Pod deletion

Assume both Pods are healthy, the controllers are running, and the cluster has enough resources to recover. Read the bottom strip of the diagram as three selected snapshots:

| Snapshot | Desired replicas | What is happening |
| --- | --- | --- |
| Before | 2 | Pod A and Pod B run the application |
| Gap | 2 | Pod B is deleted; Pod A remains |
| After recovery | 2 | A replacement Pod C is created, scheduled, and starts successfully |

The ReplicaSet requests a replacement because the declared count still requires it. You do not need to apply the same Deployment again. Pod C is a **new Pod with a new UID**; Pod B does not move to another node or come back with the same identity. Kubernetes does not guarantee that the replacement will use the old Pod's node. [S5, S6]

The snapshots omit intermediate states. Pod C must still be scheduled and started, and a terminating Pod can overlap with its replacement. `replicas: 2` is a target, not a promise that exactly two live processes exist at every instant. [S5]

Also distinguish **a container restart** from **a Pod replacement**. A kubelet can restart a failed container within its existing Pod according to restart policy. Our diagram specifically shows deletion of a controller-managed Pod and creation of a new one. A failed application process does not necessarily cause a new Pod. [S6]

## What the picture does not guarantee

**API accepted does not mean application available.** The API request can succeed while later work is blocked. The Deployment documentation lists failure causes such as insufficient quota, image pull errors, readiness probe failures, and application configuration errors. A Pod can also wait for suitable placement. [S2, S5, S6]

Kubernetes keeps trying within the behavior of its components, but the declared state alone cannot create missing capacity or repair an invalid image reference. Read reported status and conditions to see where progress stopped. Status is reported information, not an instantaneous view of all physical execution. [S3, S4, S5]

Two Pods also do not establish an end-to-end availability guarantee. We have not yet designed routing, readiness checks, failure-domain spread, storage behavior, or the application's own handling of failures. Those are later lessons, connected back to this same loop.

This is the first staff engineering question to keep asking:

> What observes the gap, what can act on it, what can block progress, and how will we know?

## A five-minute prediction exercise

Use the diagram as your answer sheet. No commands or cluster access are needed.

1. Pod B is deleted. Does the desired replica count change from two to one?
2. A valid request for two replicas is accepted, but the new Pod cannot obtain suitable placement. Has the desired outcome been achieved? Which component selects placement?
3. A web container crashes and the kubelet restarts it in the same Pod. Is that necessarily a replacement Pod?
4. You deliberately change the Deployment's desired replicas from two to one. Should the controller keep restoring two?
5. Why can the API be responding successfully while users still cannot use the application?

<details>
<summary>Check your explanation</summary>

1. No. The Deployment still declares two. The managing ReplicaSet requests a replacement Pod.
2. No. Accepted intent is not successful execution. The scheduler selects placement; a Pod can remain waiting when suitable placement is unavailable.
3. No. A container can restart within its existing Pod. A replacement Pod has a new UID.
4. No. Reconciliation follows the new desired state. Scaling down deliberately changes the target; failure of an instance does not.
5. The API, controllers, placement, container startup, readiness, and application request handling are separate parts of the system. Progress or health in one part does not prove success in the others.

</details>

You are ready to continue when you can point to **who records intent, who creates Pod objects, who chooses nodes, and who runs containers**, without treating them as the same component.

## Official sources

Read and checked on **21 November 2026**. The examples, exercises, and diagram layout are teaching material. The Kubernetes behavior comes from these official sources:

| Source | What it supports |
| --- | --- |
| [S1 · Overview](https://kubernetes.io/docs/concepts/overview/) | Kubernetes' purpose, capabilities, and boundaries |
| [S2 · Kubernetes Components](https://kubernetes.io/docs/concepts/overview/components/) | API server, etcd, controllers, scheduler, kubelet, and runtime responsibilities |
| [S3 · Objects in Kubernetes](https://kubernetes.io/docs/concepts/overview/working-with-objects/) | Persistent API objects, manifests, desired `spec`, reported `status`, and kubectl as a client |
| [S4 · Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) | Control loops, observation and action through the API, and the thermostat analogy |
| [S5 · Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | Deployment/ReplicaSet/Pod management, replacement on deletion, rollout status, and failure conditions |
| [S6 · Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) | Pod scheduling, kubelet behavior, container restarts, Pod replacement, UID, and node lifetime |

Icons were reused from the Kubernetes collections you added to the Excalidraw library. They are visual aids, not sources for behavioral claims. [Icon asset notes](../diagrams/icons/README.md).

**Next concept:** [containers, images, and registries](02-containers-images-registries.md) — why packaging is needed, how artifacts reach nodes and become executions, and which problems remain for Pods, storage, and resource management.
