# Kubernetes: the complete guide

The continuous reading edition of all 58 lessons. Generated from docs/ with authored trace snapshots; rebuild rather than editing this file.

[Course map](index.html) · [Interactive visual lab](visual-lab.html) · [Source and lab limits](RESOURCES.md)

Lab commands assume your working directory is kubernetes/. Historical observations retain their original dates; they were not rerun by migration.



<a id="lesson-1"></a>

# 01 · What Kubernetes does

**Desired state and reconciliation** · Foundations · About 20 minutes · No cluster required

[Learning journey](index.html) · Canvas frame **01 · What Kubernetes does — desired state & reconciliation** · [Editable frame](diagrams/01-what-kubernetes-does.excalidraw)

By the end, you should be able to trace a request for two application replicas from your intent to running containers, then explain what happens when one Pod is deleted.

**Web thread:** Start with the same `web` workload as a desired outcome; later lessons will add its implementation pieces one at a time. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-01)

## Start with the picture

![Excalidraw: desired state enters through the API, controllers reconcile, and workers run containers; deleting Pod B leads to a new Pod C.](diagrams/01-what-kubernetes-does.png)

[Open the full-size image](diagrams/01-what-kubernetes-does.png) · [Vector SVG](diagrams/01-what-kubernetes-does.svg) or [edit the frame in Excalidraw](diagrams/01-what-kubernetes-does.excalidraw). The image is an export of the editable Excalidraw frame, rather than a separate drawing.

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

Icons were reused from the Kubernetes collections you added to the Excalidraw library. They are visual aids, not sources for behavioral claims. [Icon asset notes](diagrams/icons/index.html).

**Next concept:** [containers, images, and registries](lessons/0002-containers-images-registries.html) — why packaging is needed, how artifacts reach nodes and become executions, and which problems remain for Pods, storage, and resource management.


### Mechanism snapshots

1. **API server — Record intent:** web.spec.replicas = 2. Accepting the Deployment records a target; it does not start containers.
2. **Deployment controller — Select a revision:** ReplicaSet web-a: desired = 2. The Deployment controller manages revision-specific ReplicaSets through the API.
3. **ReplicaSet controller — Replace missing work:** Pod B deleted → create Pod C. The ReplicaSet still targets two. C has a new UID and still needs scheduling.
4. **Kubelet/runtime — Run assigned work:** Pod A + Pod C become Ready. Given feasible placement and successful startup, execution catches up with intent. Recovery is not instantaneous.

[Open this lesson with interactive controls](lessons/0001-what-kubernetes-does.html).


<a id="lesson-2"></a>

# 02 · Containers, images, and registries

**Package → distribute → run** · Foundations · About 25 minutes · No cluster required

[Previous: what Kubernetes does](lessons/0001-what-kubernetes-does.html) · [Learning journey](index.html) · Canvas frame **02 · Containers, images & registries — package, distribute, run**

The question for this lesson is: **how do we move an application to another machine without rebuilding its runtime environment by hand?** We will follow the same `web` application from Lesson 01.

**Analogy:** A container image is like a reproducible meal kit: the recipe and ingredients travel together to different kitchens.

**Where it breaks:** A container still depends on its runtime, kernel, configuration, and external services.

**Web thread:** The `web` image is the packaged artifact; Kubernetes placement and runtime are separate from building and publishing it. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: the application is more than its code

Imagine our web application needs a particular language runtime and set of libraries. It works on your laptop, but fails on a server with a different runtime or a missing library.

Installing dependencies on every machine can work, but versions can drift and applications may need conflicting versions.

A virtual machine provides a separate guest OS; containers share the host OS and are comparatively lightweight. [S6]

Our goal: **package the application and its runtime dependencies so another compatible machine can execute the same artifact**. Containers improve consistency, but do not remove host compatibility, configuration, data, or operational concerns. [S1, S2]

## The visual model

![Excalidraw: environment mismatch leads to images for packaging, registries for distribution, and containers for execution; the node runtime pulls image data separately from the API specification path.](diagrams/02-containers-images-registries.png)

[Full-size diagram](diagrams/02-containers-images-registries.png) · [Vector SVG](diagrams/02-containers-images-registries.svg) · [Editable Excalidraw frame](diagrams/02-containers-images-registries.excalidraw)

Read the red problem strip, then the three concept cards. Follow the lower diagram to see where each part fits into Kubernetes. The image and registry are artifacts and infrastructure, not Kubernetes API resource kinds.

## 2 · Image: carry the application and its dependencies

**Why it exists.** Copying only the application leaves the receiving machine responsible for recreating its runtime environment.

**How it helps.** A container image is a ready-to-run software package containing application code, any required language runtime, application and system libraries, and default settings. The packaged runtime might be a JVM; it is different from the **container runtime** that starts containers on a node. [S1]

For our example, the image packages:

```text
web image
├── web application code
├── required language runtime
├── required libraries and supporting files
└── default startup configuration
```

An image is an **artifact**, not a running application. It can create many containers. To change packaged code or dependencies, build a new image and recreate containers from it. Editing a running container is not the release process. [S1, S2]

Image filesystem changes are stored in read-only layers that runtimes can cache and reuse.

### Build, publish, and run (optional)

Assume the project contains `app/main.py` and `requirements.txt`, and the app listens on `0.0.0.0:8080`:

```dockerfile
# Containerfile
FROM docker.io/library/python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ .
CMD ["python", "main.py"]
```

```bash
podman build -t web:v1 .
podman tag web:v1 registry.example/team/web:v1
podman login registry.example
podman push registry.example/team/web:v1
podman run --rm -p 8080:8080 web:v1
```

Replace `registry.example` with a registry you can access; publishing requires registry credentials. This packages an existing app—the Kubernetes node later pulls the published image.

**Tradeoff.** Someone must maintain dependencies and rebuild outdated images. Images also assume a compatible host platform; image indexes can reference platform-specific variants. [S1, S2]

## 3 · Registry: make the image available to the machines that need it

**Why it exists.** A package on your laptop does not help a worker node that cannot obtain it. Copying release files manually to each node brings back per-machine distribution work.

**How it helps.** The usual workflow is to create an image, push it to a registry, and refer to it in a Pod specification. Nodes obtain images using those references. A registry stores and serves images; it does not execute your application. [S2]

Consider this fictional reference:

```text
registry.example/team/web:v1
└───────┬──────┘ └──┬───┘ └┬┘
     registry    repository tag
```

The path identifies an image repository. `v1` is a tag that can move to different content; a digest identifies specific, immutable content. If no tag is given, Kubernetes assumes `latest`. [S2]

For example, these express different identity choices:

```text
registry.example/team/web:v1
registry.example/team/web@sha256:<64-hex-digit-content-digest>
```

Replace the digest placeholder with a real published digest before using it.

Private-registry credentials can be supplied through `imagePullSecrets` on the Pod (or its ServiceAccount); the referenced Secret must be in the same namespace. [S2]

**Tradeoff.** Image acquisition depends on registry access, network connectivity, and credentials. If a pull fails, the container may wait with `ImagePullBackOff` while Kubernetes retries with backoff. [S2]

### Pull policy is a real design choice

| Explicit policy | Behavior | Consequence to consider |
| --- | --- | --- |
| `IfNotPresent` | Use the local image if present; pull when absent | A changed tag can resolve differently across nodes with different cache histories |
| `Always` | On container launch, the kubelet asks the runtime to pull; the runtime resolves the reference through the registry and can reuse cached layers | Does not mean downloading every image byte every time; registry access still matters |
| `Never` | Do not fetch the image; it must already be present locally | A node missing the image cannot start that container |

If omitted, Kubernetes sets the policy when a Pod or workload Pod template is first created: `Always` for no tag or `:latest`; `IfNotPresent` for another tag or a digest. Changing the image reference later does not recalculate an already-set policy. [S2]

Pinning a digest controls **which content** is selected; pull policy controls **how it is obtained**. Neither moving a tag nor setting `Always` replaces already-running containers; policy applies when launching a container. [S2]

## 4 · Container: execute an instance from the image

**Why it exists.** A distributable artifact still needs to become an executing application, with an environment separated from neighboring applications.

**How it helps.** A container runtime creates and manages container execution from an image. Kubernetes uses a CRI-compatible runtime on each node; containerd and CRI-O are examples. The **Container Runtime Interface (CRI)** is the interface between kubelet and the runtime. [S1, S3]

On Linux, containers share the node's kernel; they do not boot a separate guest OS. An image may package a language runtime and system libraries, but not its own kernel. [S3, S6]

One image can supply our two application instances:

```text
                   same web image
                    /          \
             container A    container B
             execution A    execution B
```

Each container has its own writable layer. Writes there do not change the image or appear in another container, and are lost when that container instance is replaced. Use a volume for data that must survive. [S5]

Kubernetes resource requests and limits manage CPU and memory; volumes manage data lifetimes. [S5, S7]

## 5 · Fit it into the architecture: trace one startup

Compare the node-execution panel in Lesson 01 with the Pod containment view in Lesson 03. This lesson expands how the runtime obtains the image used by application containers.

1. **Build/publish:** a developer or build pipeline creates the image and publishes it to a registry. Kubernetes does not build application source as part of this execution flow. [S1, S2, S6]
2. **Declare:** a Pod specification refers to the image. In the earlier Deployment example, the image reference belongs in the Deployment's Pod template. [S2, S4]
3. **Place:** after a Pod is assigned to a node, that node's kubelet works to run it. Placement remains the scheduler's responsibility, as introduced in Lesson 01. [S3, S4]
4. **Obtain:** according to pull policy, the kubelet asks the node runtime to obtain the image. The runtime communicates with the registry when required and can reuse local image data. [S2, S3]
5. **Execute:** the runtime starts the application containers. The same image can supply multiple independent container executions. [S1, S4]

The **API path carries the desired specification**, including the image reference. The **image distribution path brings image data from the registry to the node runtime**. Keeping those paths separate explains how the API can be healthy while image acquisition blocks container startup. [S2, S3, S4]

The registry can be inside or outside the cluster, and a build pipeline can run as a Kubernetes workload. Building an image is separate from a node starting a Pod from an existing image. [S2, S6]

The following fragment locates the fields; it is not a complete Pod or Deployment manifest:

```yaml
spec:
  containers:
    - name: web
      image: registry.example/team/web:v1
      imagePullPolicy: IfNotPresent
```

In a Deployment, these fields sit under `spec.template.spec`.

### Optional checks

After building the image, inspect it locally:

```bash
podman images
podman history web:v1
```

If you have cluster access, `kubectl describe pod <pod-name>` shows Pod events, including image-pull failures.

## 6 · Tradeoffs: which problem comes next?

| Remaining problem | Related concept |
| --- | --- |
| Tag content can change, or a node cannot pull an image | **Digest, registry access, credentials, and pull policy** [S2] |
| Image targets a different platform | **Compatible image variants** [S2] |
| Containers share host resources and isolation boundaries | **Security design and resource requests/limits** [S3, S7] |
| Writes to a container's writable layer are lost when it is replaced | **Volumes and persistent storage where required** [S5] |

Use containers when packaging an application's runtime and dependencies is useful; install directly when consistency is managed another way, or use a VM when a separate guest OS is needed. [S1, S6]

## 7 · A prediction exercise

Trace each answer on the diagram before reading the explanation.

1. You build and publish `web:v1`. How many running application instances does that action alone create?
2. Two Pods use the same image digest. A file is written only into container A's writable filesystem. Should container B automatically see it? Has the image in the registry changed?
3. A node has cached yesterday's content for tag `v1`. The tag now points at different content. What can happen with `IfNotPresent`, and which reference choice removes that tag ambiguity?
4. With `Always`, every layer is already cached. Does the runtime necessarily download all layers again? Can registry access still matter?
5. The API accepts the Pod, but the node cannot authenticate to the private registry and has no usable cached image. Where is progress blocked?
6. The application must share networking and a working directory with a tightly coupled helper. Which concept should we investigate next?

<details>
<summary>Check your explanation</summary>

1. None. Build/publish creates and distributes an artifact; execution is separate.
2. No to both. The executions and their own writable filesystems are distinct. Shared storage must be arranged explicitly; a runtime write does not republish the image.
3. The node may use its existing local image while another node pulls different content for the same tag. Pinning a digest selects specific content.
4. No. Cached layers can be reused. `Always` still involves asking the runtime to pull and resolve the reference through the registry.
5. Image acquisition at the node, before the application container can run. Check the reference, credentials, reachability, and reported pull failure. This is another example of accepted intent differing from successful execution.
6. Pods: shared placement, networking, and configured volumes. We will also examine the cost of coupling container lifecycles and scaling decisions.

</details>

You are ready to continue when you can explain **what is packaged, where it is distributed, who obtains it, what executes, and which remaining problem requires a Pod**.

## Official sources

The scenario, layout, tradeoff questions, and exercises are original teaching material. Technical behavior is grounded in these official Kubernetes pages; version-specific optional features are outside this lesson.

| Source | Supports |
| --- | --- |
| [S1 · Containers](https://kubernetes.io/docs/concepts/containers/) | Packaging, included runtimes and dependencies, immutable release process, node runtimes |
| [S2 · Images](https://kubernetes.io/docs/concepts/containers/images/) | Publish/pull workflow, references, tags/digests, pull policy, caching, authentication, image-pull failure, platform variants |
| [S3 · Container Runtimes](https://kubernetes.io/docs/setup/production-environment/container-runtimes/) | Runtime on each node, CRI integration, runtime choices, Linux resource controls |
| [S4 · Pods](https://kubernetes.io/docs/concepts/workloads/pods/) | Image references in specifications, containers on nodes, Pod grouping, shared networking/storage, replication |
| [S5 · Volumes](https://kubernetes.io/docs/concepts/storage/volumes/) | Ephemeral container files, volumes across restarts, ephemeral versus persistent volume lifetimes |
| [S6 · Overview](https://kubernetes.io/docs/concepts/overview/) | Container versus VM deployment, shared OS, Kubernetes' role and build/CI/CD boundaries |
| [S7 · Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) | Requests, limits, scheduling input, and node resource enforcement |

Kubernetes icons are reused from your library, with the [same asset notes as Lesson 01](diagrams/icons/index.html). Image and registry boxes are generic drawings. The optional build example requires Podman, local application files, and registry credentials to publish.

**Next: [Pods](lessons/0003-pods.html).** We now have a way to package, distribute, and execute software. What should Kubernetes treat as one unit when containers must run together and share networking or volumes? That remaining problem introduces the next concept.


### Mechanism snapshots

1. **Build — Package once:** image digest = sha256:abc…. The build captures application files and dependencies; the digest identifies bytes.
2. **Registry — Publish artifact:** registry.example/web@sha256:abc…. A registry distributes the image. A mutable tag alone does not pin its contents.
3. **Node image store — Resolve and obtain:** Node has required image content. Pull policy, credentials, network access and local cache affect retrieval.
4. **Runtime — Create execution:** Two containers from one image. A container is a running instance with its own writable layer; changing that layer does not change the image.

[Open this lesson with interactive controls](lessons/0002-containers-images-registries.html).


<a id="lesson-3"></a>

# 03 · Pods: why some containers need a shared execution unit

**Shared placement, networking, and configured volumes** · Foundations · About 25 minutes · No cluster required

[Previous: containers, images, and registries](lessons/0002-containers-images-registries.html) · [Learning journey](index.html) · Canvas frame **03 · Pods — shared placement, networking & volumes**

**Analogy:** A Pod is like a shared workroom: its occupants share an address and local resources.

**Where it breaks:** Containers are processes with explicit lifecycle and security boundaries, not people sharing a room.

**Web thread:** Treat `web` as one execution unit before asking which controller creates or replaces it. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: two containers are useful only when placed together

Our `web` application now serves files maintained by a small content-sync helper. The helper periodically refreshes those files from an upstream source. The web server reads them from a local directory.

We deliberately choose a **local-file contract** for this example: each web instance needs its own helper working on the files that particular web instance serves. The official Pods documentation uses the same kind of web-server-and-file-updater example. The exact paths and names below are teaching choices. [S1]

Suppose we treat the two executions as unrelated work:

```text
Node A                          Node B
web reads /site                 sync writes /out
```

They both run, but their local directories are on different machines. Putting the same pathname in two container configurations does not make it the same storage. The web server cannot simply read the helper's local files.

We could arrange remote storage or turn the helper into a network service. Those may be good designs, but they change the local-file contract. We could also put both processes into one container, which makes us manage their combined execution inside that container. Our chosen design instead keeps separate container images and asks the platform to treat the cooperating containers as one placement unit.

The missing concept is: **these containers belong together on the same node, with an explicitly shared environment**.

## The visual model

![Excalidraw: independent placement breaks a web-and-sync local-file contract; a Pod co-locates the containers, shares network identity and an explicitly mounted emptyDir volume, while replicas and replacements remain separate Pods.](diagrams/03-pods.png)

[Full-size diagram](diagrams/03-pods.png) · [Vector SVG](diagrams/03-pods.svg) · [Editable Excalidraw frame](diagrams/03-pods.excalidraw)

Read the problem first. Then trace the purple Pod boundary inside the green worker-node boundary. The lower panels distinguish grouping, replication, and recovery before connecting the tradeoffs to later concepts.

## 2 · The solution: declare one Pod containing the cooperating containers

A **Pod** is Kubernetes' smallest deployable unit. It describes one or more containers that are co-located and co-scheduled, with shared networking and access to configured storage volumes. Kubernetes manages Pods rather than scheduling each container in a Pod independently. [S1]

For our example:

```text
One Pod
├── web container
├── sync helper container
├── shared network identity
└── content volume, mounted into both containers
```

The scheduler selects a node for the **whole Pod**. The kubelet on that node works with the container runtime to run its containers. The Pod specification records the intended containers and configuration; its reported status describes what the system has observed. [S1, S2]

An individual Pod also has a **UID**, the unique identity of that particular Pod object. Names are useful labels for humans, but a replacement with a new UID is a different Pod even if it has the same name. [S2]

The phrase “shared execution unit” means shared placement and context. A Pod is not itself a process, a virtual machine, or a promise that its containers always start, stop, or restart together. [S1, S2]

### A Pod does not require multiple containers

The most common pattern is **one application container per Pod**. That container still needs the Pod's placement and network identity. Multiple containers belong in one Pod when they form a tightly coupled unit, such as our local web-and-sync pair. You do not add a helper merely to justify using a Pod. [S1]

## 3 · How the shared environment solves the problem

### Shared placement: the pair stays on one node

The web and sync containers in Pod A are assigned to the same node. Kubernetes does not place the web half on Node A and the sync half on Node B. If you need another copy of the application unit, create another Pod. [S1]

The cost is deliberate coupling: both roles depend on the selected node. Sharing a Pod does not protect the pair from that node's failure. We address recovery and replica placement separately.

### Shared networking: localhost is local to the Pod

For the ordinary Pod networking used in this lesson, containers within a Pod share its network namespace, including IP addresses and port space. The diagram uses one illustrative IP address, `10.2.0.7`; a Pod receives an address for each address family it uses. [S1]

If web listens on port `8080`, the helper can reach it at `localhost:8080`. Both containers are using the same local network context. A container in a **different Pod** does not reach this web server by calling its own localhost. [S1]

Shared port space is also a constraint. The two containers must coordinate their listeners; they cannot both independently claim the same address, port, and protocol. Sharing the network is useful for cooperation, but it is not independent networking for each container. [S1]

### Explicit shared storage: one volume, two mount paths

Co-location alone does not merge the containers' filesystems. Define a volume, then mount that same volume into each container that needs it. The mount paths can differ. [S3]

In this example:

| Container | Mount path | Use of the same `content` volume |
| --- | --- | --- |
| `sync` | `/out` | Write refreshed files |
| `web` | `/site` | Read and serve those files |

The containers retain their own image-derived root filesystems. Only the mounted volume provides this shared file view. The application still needs an agreement about when a refreshed file is safe to read; a shared directory alone is not an application-level update protocol. [S3]

We use **`emptyDir`**, a volume tied to this Pod's lifetime. Its data survives an individual container crashing and restarting within the Pod. When the Pod is removed from the node, that `emptyDir` is deleted. A replacement Pod gets a new one. [S3]

That is suitable here because the helper can reconstruct the content from its upstream source. It would be the wrong durability assumption for the only copy of irreplaceable data.

## 4 · Read the specification behind the picture

This teaching specification shows the relationship between containers and mounts. The image names are fictional, and the course does not provide these images; do not apply this as a runnable lab.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: web-with-sync
spec:
  restartPolicy: Always
  containers:
    - name: web
      image: registry.example/course/web:demo
      volumeMounts:
        - name: content
          mountPath: /site
    - name: sync
      image: registry.example/course/content-sync:demo
      volumeMounts:
        - name: content
          mountPath: /out
  volumes:
    - name: content
      emptyDir: {}
```

Notice four things:

1. `kind: Pod` declares **one Pod**, even though `containers` has two entries.
2. Both `volumeMounts` refer to `content`; the names connect them to the single volume definition.
3. `/site` and `/out` are different paths into that shared volume, not evidence of two different volumes.
4. The image's application and its configuration determine what listens on port `8080`. A Pod declaration alone does not implement the web server or the file-sync behavior. [S1, S3]

This sample defines both roles as regular application containers. It does not establish startup ordering or ensure that the first content refresh is complete before web begins serving. Applications need to handle that condition, or the Pod design can introduce initialization and readiness behavior. [S4, S5]

### Init containers and sidecars address different timing needs

| Need | Related mechanism | Important limit |
| --- | --- | --- |
| Prepare initial files before application containers start | **Regular init container** | Runs to successful completion before the next initialization step; it does not keep refreshing files alongside the application. [S4] |
| Keep supporting the application while it runs | **Sidecar role; native sidecar lifecycle where appropriate** | Native sidecars are restartable init containers that remain running with the application. This adds lifecycle behavior; it does not make the helper a separately replicated workload. [S5, S1] |
| Decide whether the Pod can serve application traffic | **Readiness checks** | Being placed or having a running process does not establish application readiness. We will study probes separately. [S2] |

These are previews of related concepts, not requirements that every Pod use all three. The current drawing explains sharing; a production design must also decide when the unit is ready and how each container should recover.

## 5 · Grouping, replication, and recovery are different decisions

### More replicas means more Pods

Suppose one application instance consists of `web + sync`. Two instances are:

```text
Pod A: web + sync        Pod B: web + sync
```

That is two web containers and two helpers, grouped into **two Pods**. Each Pod has its own network identity and its own `emptyDir`. Putting two web containers into one Pod does not give you two independently placed Pod replicas. [S1, S3]

If you want five web instances but only one sync worker, reconsider the local-file contract and workload boundaries. A separately replicated helper accessed over a network is a different design, often with a Service and suitable shared data access. Another possibility is preparing content during the image-build process. Choose based on the actual data and update requirements, rather than forcing a fixed helper-to-web ratio.

### A container restart can leave the Pod intact

If the sync process crashes, the kubelet may restart **that container** according to restart policy. This does not necessarily create a new Pod or restart web. The Pod can retain its UID and `emptyDir` while the container is recreated. [S2, S3]

Our specification explicitly sets `restartPolicy: Always` for the ordinary application containers. Other restart policies and some specialized container lifecycle behaviors exist; they are outside this first explanation of Pods. [S2]

### A replacement Pod is a different unit

A Pod is scheduled only once in its lifetime. If its node fails, that Pod does not travel to another node. A workload controller can arrange a replacement Pod with a new UID, which may run on another node and may have a different IP address. Recovery takes time. [S1, S2]

A deleted **bare Pod**, created directly without a workload controller, does not recreate itself. In the earlier lessons, the Deployment and its ReplicaSet provide the desired-replica behavior. The Pod supplies the execution unit; those controllers supply workload management. [S1, S7]

### Running does not mean ready

`Running` is a broad Pod phase, not a complete health result. A Pod can be in that phase while a container is starting or restarting. Readiness is reported separately. Check the relevant container states, readiness, and conditions rather than treating one phase as proof that the application works. [S2]

## 6 · Tradeoffs: when is this the right boundary?

The table below is a design guide, not an availability guarantee.

| Benefit and cost | Question to ask | Related concept and remaining limit |
| --- | --- | --- |
| Co-location simplifies local cooperation but shares a node dependency | Should these roles become unavailable together if their node fails? | **Workload controllers and replica placement** support recovery and distribution; a Pod itself does not make its node reliable. [S1, S2, S7] |
| One replicated template keeps the cooperating roles together but fixes their horizontal ratio | Do both roles naturally need one more copy at the same time? | **Separate workloads** allow separate replica counts; **Services** provide network access between changing sets of Pods. The local-file contract must be redesigned. [S1, S6, S7] |
| Shared localhost is convenient but shares network identity and port space | Do these containers need this close a network relationship? | Separate Pods have separate network identities; use an appropriate **Service** where clients need a stable way to access changing backends. [S1, S6] |
| `emptyDir` simplifies file sharing but is tied to the Pod | Can the data be reconstructed after replacement? | **Persistent storage** addresses a different lifetime requirement; it still needs its own availability, backup, and recovery design. [S3] |
| One Pod description groups roles but does not define all application timing | What happens before the first content refresh, or when a helper restarts? | **Init containers, sidecar lifecycle, and readiness** handle different parts of sequencing and health. Applications still need a coherent cooperation protocol. [S2, S4, S5] |
| Pod identity is temporary | How do clients find the next replacement? | A **Service** decouples access from the specific set of backend Pods. It does not make unhealthy application code correct. [S6] |

Start with one main application container per Pod. Add another container when there is a clear reason for shared placement and context. “These applications call each other” is not, by itself, that reason: a web frontend and a database often need independent scaling, recovery, and data management. The right boundary follows those requirements. [S1]

## 7 · Fit it into the overall architecture

Connect this unit to the adjacent lesson diagrams:

- **Lesson 01:** controllers work toward desired state; kubelet and the runtime handle node execution.
- **Lesson 02:** the runtime obtains image data separately from the Pod specification path.
- **Lesson 03:** the Node contains the Pod, which groups cooperating containers and configured volumes.
- **Lesson 04:** a whole Pod must fit on one Node; cluster capacity is not one pooled machine.
- **Lesson 05:** controllers, scheduler and kubelet coordinate through the API.

Do not confuse **containment** with **ownership**. A node hosts the Pod's execution. A Deployment manages ReplicaSets that manage Pod objects. Neither relationship means the Pod is an extra machine running between the node and the containers. [S1, S2, S7]

## 8 · A prediction exercise

1. A Pod has one container. Is the Pod missing something?
2. Two containers in the same Pod use the directory name `/data`, but no shared volume is mounted. Have they automatically shared files?
3. Web listens on `localhost:8080`. Where must the helper run for its own `localhost:8080` to reach that web listener under this lesson's network model?
4. The helper crashes and restarts inside the same Pod. Must the Pod UID change? Must its `emptyDir` disappear?
5. The node fails and a controller creates a replacement elsewhere. Does the old Pod move? Can we rely on the same UID, IP, or `emptyDir` contents?
6. The desired replica count for the `web + sync` Pod template becomes three. How many web and helper containers does that target describe once achieved?
7. A component needs to scale independently from web and only talks to it over a network API. What should you question before putting both in one Pod?

<details>
<summary>Check your explanation</summary>

1. No. One main application container per Pod is the common pattern.
2. No. Each container has its own filesystem view. Both must mount an appropriate shared volume to share those files.
3. In the same Pod. A different Pod has a different network context; its localhost is not this Pod's localhost.
4. No to both. A container can be recreated while the Pod and its volume persist.
5. The old Pod does not move. A replacement is a new Pod with a new UID, its IP may differ, and its `emptyDir` starts anew. Data with another backing storage lifetime must be evaluated separately.
6. Three Pods, with three web containers and three helpers. This is the desired steady outcome; startup, termination, and failures can produce intermediate states.
7. Shared placement, failure exposure, and the fixed replica ratio. Separate workloads and a Service may better match independent operation.

</details>

You are ready to continue when you can explain **why the Pod boundary exists, what is shared, what remains separate, and what a replacement changes**.

## Official sources

Checked on **21 November 2026**. The scenario details, examples, diagram, questions, and design judgments are original teaching material grounded in these official Kubernetes sources. Networking examples use ordinary Pod networking; specialized host-network and platform configurations are outside this lesson.

| Source | Supports |
| --- | --- |
| [S1 · Pods](https://kubernetes.io/docs/concepts/workloads/pods/) | Smallest deployable unit, one or more containers, common single-container pattern, co-location, shared networking/storage, web-and-updater example, replication, spec/binding, controllers |
| [S2 · Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) | UID, scheduling once, container restarts, node failure, replacement, phase versus readiness |
| [S3 · Volumes](https://kubernetes.io/docs/concepts/storage/volumes/) | Independent mounts, filesystem views, `emptyDir`, data across container restarts, ephemeral versus persistent lifetimes |
| [S4 · Init Containers](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/) | Initialization sequencing and completion before application containers |
| [S5 · Sidecar Containers](https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/) | Supporting roles, native sidecar lifecycle, independent container restarts, regular multi-container alternatives |
| [S6 · Service](https://kubernetes.io/docs/concepts/services-networking/service/) | Decoupling clients from temporary backend Pod identities and changing endpoints |
| [S7 · Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | Desired workload replicas, ReplicaSets, Pod creation and rollout management |

Icons use the [existing library asset notes](diagrams/icons/index.html). The purple Pod shapes are conceptual containment boxes; the whole lesson is one native Excalidraw frame.

**Next: [nodes and clusters](lessons/0004-nodes-clusters.html).** The Pod gives us a placement unit. What provides the machine that hosts it, how do those machines form a cluster, and what changes when one of them becomes unavailable?


### Mechanism snapshots

1. **Pod specification — Declare a unit:** web + helper in Pod P. These containers deliberately share placement and selected resources.
2. **Scheduler — Assign together:** P.spec.nodeName = node-a. A Pod is scheduled as one unit; its containers are not independently spread across Nodes.
3. **Pod network — Share address space:** One Pod IP, one port namespace. Containers can use localhost but cannot both bind the same address and port.
4. **Container processes — Share only declared data:** Both mount volume shared at /data. Files in unrelated container writable layers are not automatically shared. A new Pod has a new identity.

[Open this lesson with interactive controls](lessons/0003-pods.html).


<a id="lesson-4"></a>

# 04 · Nodes and clusters: capacity, placement, and failure

**Where Pods run and how machines are coordinated** · Foundations · About 15 minutes · No cluster required

[Previous: Pods](lessons/0003-pods.html) · [Learning journey](index.html) · Canvas frame **04 · Nodes & clusters — capacity, placement & failure**

**Analogy:** A Node is like one workshop station with finite tools and capacity; a cluster is the set of stations available to the system.

**Where it breaks:** Placement and failure detection are asynchronous software processes, not a human foreman.

**Web thread:** The `web` Pods need a feasible Node; the cluster is not one giant machine. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · Why nodes matter

A Pod describes containers to run, but it does not provide the machine, CPU, or memory they need. Kubernetes coordinates machines so that Pods can be placed, started, and replaced when necessary.

![Excalidraw: a control plane coordinates two worker nodes, each running a web-and-sync Pod; losing contact with a node leads to detection, workload reconciliation, and conditional replacement placement, subject to per-node capacity.](diagrams/04-nodes-clusters.png)

[Full-size diagram](diagrams/04-nodes-clusters.png) · [Vector SVG](diagrams/04-nodes-clusters.svg) · [Editable Excalidraw frame](diagrams/04-nodes-clusters.excalidraw)

The arrows show control-plane coordination, not application traffic. The two-node layout is an example, not a placement guarantee.

## 2 · Node: machine plus Kubernetes record

A **node** is a physical or virtual machine that runs Pods. A **Node object** is the API record describing that machine. Creating the record alone does not provision a machine or make it able to run Pods; node software must register it with the cluster.

| Part | Role |
| --- | --- |
| **kubelet** | Starts assigned Pods and reports node and Pod status |
| **Container runtime** | Runs the containers, for example containerd |
| **OS and machine** | Supply the operating environment and finite resources |
| **Networking components** | Provide Pod networking; the cluster needs a configured network plugin |

### Check a node

```bash
kubectl get nodes -o wide
kubectl describe node <node-name>
kubectl top node                 # requires Metrics Server
```

In `describe`, look at **Conditions**, **Capacity**, **Allocatable**, **Taints**, and **Allocated resources**.

| Condition | What it signals |
| --- | --- |
| `Ready` | Whether the node is ready to accept Pods |
| `MemoryPressure`, `DiskPressure`, `PIDPressure` | The node is under the named resource pressure |
| `NetworkUnavailable` | Node networking is not correctly configured |

A new worker may show `NotReady` until its **Container Network Interface (CNI) plugin** is installed and working. The reason is visible in `kubectl describe node`.

## 3 · Cluster: coordinate placement

A Kubernetes cluster has a **control plane** and one or more nodes. In brief: controllers reconcile workload state, the scheduler chooses a suitable node for each unassigned Pod, and that node's kubelet starts it.

A one-machine cluster is useful for learning, but that machine is a single point of failure. Adding worker nodes gives more placement options; it does **not** make a single-machine control plane highly available.

### Basic placement rules

- **Labels select:** label a node, for example `disktype=ssd`, then use a Pod's `nodeSelector` to request a matching node.
- **Taints repel:** a taint keeps Pods away unless they have a matching toleration. Control-plane nodes are commonly tainted `NoSchedule`.

These are different tools: labels and selectors target nodes; taints and tolerations keep workloads off nodes unless allowed.

## 4 · Capacity belongs to each node

- **Capacity:** resources the node reports in total.
- **Allocatable:** resources available to Pods after node reservations.
- **Requests:** resources the scheduler uses when checking whether a Pod fits.
- **Usage:** what workloads are consuming at the moment; low usage does not override requests.

Assume two eligible nodes each have **4 CPU units allocatable**, and each `web + sync` Pod requests **2 CPU units**. Ignore memory and other constraints:

| Node | Allocatable | Existing Pod requests | CPU room under requests |
| --- | ---: | ---: | ---: |
| A | 4 | 2 | 2 |
| B | 4 | 2 | 2 |

If A fails, B has request room for one more 2-CPU Pod: `2 + 2 = 4`. This simplified example omits system and DaemonSet requests, memory, and other scheduling rules.

A Pod requesting **6 CPU units** cannot fit on either 4-CPU node, even though the cluster has 8 CPU units in total. Kubernetes places a Pod on one node; it does not split it across machines.

## 5 · When a node becomes unreachable

Nodes send heartbeats to the control plane. If contact is lost, the node may be reported `Unknown` or `NotReady`, and Kubernetes applies its configured failure-handling policies.

**Unreachable does not mean powered off.** A network partition can prevent the control plane from reaching a node while its processes continue running.

For a controller-managed workload such as a Deployment, Kubernetes can create a replacement Pod after failure handling removes the old Pod. The replacement is a **new Pod with a new UID**; it is not the old Pod moving to another node. During a partition, the old process may still be running, so replacement is not proof that the old one stopped. StatefulSets preserve stable Pod identities and have different replacement behavior; take care before force-deleting one.

```text
missed heartbeats
  → node failure handling
  → workload controller creates replacement work
  → scheduler finds a node with enough capacity
  → kubelet starts the Pod
  → application becomes ready
```

Each step can take time or be blocked: for example, no suitable node, an unavailable image, storage/network setup, or a startup failure.

## 6 · Planned maintenance: cordon, drain, uncordon

Use these commands when taking a node out of service:

```bash
kubectl cordon <node-name>
kubectl drain <node-name> --ignore-daemonsets
# Perform maintenance after drain completes
kubectl uncordon <node-name>
```

**Cordon** stops ordinary new scheduling there; it does not move existing Pods. **Drain** evicts eligible Pods so their controllers can recreate them elsewhere. DaemonSet Pods remain on the node. Drain can be blocked by a PodDisruptionBudget or by Pods that need special handling.

If Pods use `emptyDir`, drain refuses by default because their local data will be lost. Add `--delete-emptydir-data` only when that data is safe to discard. Drain also refuses unmanaged Pods unless you use `--force`; a forced removal does not recreate them elsewhere.

## 7 · How a machine joins: two examples

There is no single YAML file that turns an arbitrary computer into a node. First provide a machine, then install/configure its node software, then join it to the cluster.

### Local learning cluster with kind

[kind](https://kind.sigs.k8s.io/) creates Kubernetes nodes as containers on your computer. A small `kind-cluster.yaml` can define a control plane and workers:

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
  - role: worker
```

```bash
KIND_EXPERIMENTAL_PROVIDER=podman kind create cluster --name learning --config kind-cluster.yaml
kubectl get nodes
```

These are learning nodes inside containers, not separate VMs. In the default setup, ordinary Pods run on the workers rather than the tainted control-plane node.

### Real Linux worker with kubeadm

For a real VM or server, the usual steps are:

1. Prepare Linux networking (including IP forwarding) and disable swap unless the cluster is configured to allow it.
2. Install a supported container runtime, such as containerd.
3. Install compatible versions of `kubelet` and `kubeadm`; make sure the runtime and kubelet use compatible cgroup drivers.
4. On the control plane, generate a join command, then run the complete command it prints on the worker:

```bash
# On the control plane
kubeadm token create --print-join-command
```

`kubeadm join` writes kubelet settings and starts the kubelet. The kubelet authenticates to the API server and registers the Node object. With kubeadm, relevant files include:

| File | Purpose |
| --- | --- |
| `/etc/kubernetes/kubelet.conf` | Kubelet credentials and API server connection |
| `/var/lib/kubelet/config.yaml` | Generated `KubeletConfiguration` |
| `/var/lib/kubelet/kubeadm-flags.env` | Kubeadm-generated kubelet flags |
| `/etc/containerd/config.toml` | Containerd configuration, if using containerd |

The kubelet config is normally generated from cluster kubeadm configuration; do not treat the generated file as the source of truth. A real cluster also needs its network plugin installed. Confirm registration and readiness with `kubectl get nodes` and `kubectl describe node <node-name>`.

Managed services such as EKS, GKE, and AKS automate much of provisioning and joining through node groups or pools.

## 8 · Keep these distinctions clear

- More nodes provide more capacity options, not automatic high availability.
- More replicas do not guarantee placement on different machines.
- Cluster CPU is not pooled for an individual Pod; each Pod must fit a node.
- A Node object is not a machine, and a missing heartbeat does not prove a process has stopped.

### Predict, then check

1. If you create a Node object by hand, have you created a working machine?
2. Can a 6-CPU Pod fit across two idle 4-CPU nodes?
3. A node is unreachable. Can you conclude its Pods have stopped?
4. What is the difference between `cordon` and `drain`?
5. Do two replicas and three workers guarantee that the replicas use different workers?

<details>
<summary>Check your explanation</summary>

1. No. The record does not provision the machine or run a kubelet.
2. No. A Pod must fit on one node.
3. No. The node may be partitioned and still running.
4. Cordon blocks new scheduling; drain evicts eligible Pods for maintenance.
5. No. Placement constraints or topology policies are needed to require separation.

</details>

You are ready to continue when you can explain **what runs on a node, how Pods fit, and what happens when a node is unavailable**.

## Official sources

| Topic | Sources |
| --- | --- |
| Nodes, components, and reported conditions | [Nodes](https://kubernetes.io/docs/concepts/architecture/nodes/), [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/), [Node status](https://kubernetes.io/docs/reference/node/node-status/) |
| Scheduling and resource fit | [Kube-scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/), [Resource management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) |
| Failure handling, taints, and workload identity | [Taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/), [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/), [StatefulSets](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) |
| Maintenance and joining nodes | [kubectl drain](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_drain/), [Installing kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/), [kubeadm join](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-join/), [kubeadm kubelet integration](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/kubelet-integration/) |
| Learning clusters and production choices | [kind configuration](https://kind.sigs.k8s.io/docs/user/configuration/), [Production environment](https://kubernetes.io/docs/setup/production-environment/) |

The diagram, example CPU values, and exercises are teaching material. The capacity arithmetic deliberately omits memory and other placement constraints.

**Next: [control plane components](lessons/0005-control-plane-components.html).** We now know why nodes need coordination. How do the API server, etcd, scheduler, and controllers divide that work?


### Mechanism snapshots

1. **Node records — Report capacity:** A: 2 CPU; B: 2 CPU. A cluster has separate machines, not one continuous four-CPU execution space.
2. **Scheduler — Fit one Pod:** 3-CPU request → no feasible Node. Total cluster capacity does not imply that one Pod fits one Node.
3. **Kubelet — Report execution:** Node A renews its heartbeat. Kubelet reports local state; the API record is an observation, not the physical machine.
4. **Node controller — Lose contact:** A becomes unreachable. Failure detection, tolerations, controller policy, remaining capacity and storage affect recovery; isolation is not proof that old processes stopped.

[Open this lesson with interactive controls](lessons/0004-nodes-clusters.html).


<a id="lesson-5"></a>

# 05 · Control plane components: shared state, separate decisions

**API server, etcd, scheduler, and controllers** · Foundations · About 30 minutes · No cluster required

[Previous: nodes and clusters](lessons/0004-nodes-clusters.html) · [Learning journey](index.html) · Canvas frame **05 · Control plane — shared state & independent loops**

**Analogy:** The control plane is like specialist desks sharing one authoritative work ledger.

**Where it breaks:** Controllers, scheduler, and API server run independent loops rather than one synchronous dispatcher.

**Web thread:** A `web` request becomes API state that different control-plane actors observe and act on. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: accepting intent is not the same as executing it

We want two replicas of our `web + sync` application. The cluster has machines that can run them. Who should record that request, create the Pod objects, choose their nodes, and react when one disappears?

A deployment script could issue a sequence of commands and wait for each result. But the cluster keeps changing after the script finishes. A node can fail, a process can restart, and a user can change the target replica count. The system needs both **a persistent record of intent** and **ongoing decisions that react to observed state**.

Kubernetes divides those responsibilities among control-plane components. They coordinate through the API server and API objects. Controllers use independent control loops rather than one monolithic workflow that must run every action in a fixed sequence. [S1, S2, S3]

The question for this lesson is: **which component owns each part of turning “run two replicas” into useful work, and what happens when one part cannot progress?**

## The visual model

![Excalidraw: the API server is the shared coordination point for controllers, scheduler, node agents, and an optional cloud controller; etcd persists API state, while kubelet and the runtime execute containers outside the control-plane boundary.](diagrams/05-control-plane-components.png)

[Full-size diagram](diagrams/05-control-plane-components.png) · [Vector SVG](diagrams/05-control-plane-components.svg) · [Editable Excalidraw frame](diagrams/05-control-plane-components.excalidraw)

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

An etcd snapshot does not contain external volume data, image-registry contents, or application memory. Those need separate recovery plans; see [the images lesson](lessons/0002-containers-images-registries.html) and [the Pods lesson](lessons/0003-pods.html).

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

**Limit:** a running scheduler cannot make an infeasible Pod fit. Scheduler availability and suitable capacity are separate requirements. See the [previous lesson](lessons/0004-nodes-clusters.html) for node capacity and resource requests.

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

Icons reuse the [existing library assets](diagrams/icons/index.html), including the cloud-controller icon from your library. The diagram's control-plane outline is a conceptual group inside one native lesson frame.

**Next: [API objects, spec, and status](lessons/0006-api-objects-spec-status.html).** The components coordinate through object state. How do we express intent, identify a particular object, and distinguish the target from reported progress?


### Mechanism snapshots

1. **API server — Accept requests:** Authenticated and authorized API request. The server provides a shared request boundary and validates eligible writes.
2. **etcd — Persist API state:** Stored Deployment and Pod records. Ordinary clients coordinate through the API server rather than writing etcd directly.
3. **Controllers/scheduler — Make independent decisions:** Create Pods; bind eligible Pods. Controllers and scheduler observe shared state; no single synchronous script controls all progress.
4. **Kubelet/runtime — Execute on a Node:** Pull, mount, start, report. The kubelet and integrations implement local execution. Healthy API responses alone do not prove user requests succeed.

[Open this lesson with interactive controls](lessons/0005-control-plane-components.html).


<a id="lesson-6"></a>

# 06 · API objects, spec, and status: a shared record of intent and progress

**Objects, identity, desired state, and observations** · Foundations · About 30 minutes · No cluster required

[Previous: control plane components](lessons/0005-control-plane-components.html) · [Learning journey](index.html) · Canvas frame **06 · API objects — identity, spec & reported status**

**Analogy:** An API object is like a submitted order plus a delivery-status record: spec says what is requested, status says what has been observed.

**Where it breaks:** Reconciliation is continuous, and status is not a final receipt.

**Web thread:** Read `web` intent and observed progress separately. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: “request accepted” does not tell us what is running

Our `web + sync` application has two replicas. We ask Kubernetes for three. The command succeeds, but only two Pods are ready.

Has Kubernetes lost the request? Has a controller noticed it? Is the third Pod waiting for a node, unable to pull its image, or failing readiness checks?

A shell script can issue a command, but its request disappears when it exits unless the target is stored; independent actors also need shared state, and a successful command does not prove later work succeeded. We need a durable, inspectable record that separates **what we want** from **what has been observed**.

Kubernetes provides API objects for this coordination. Objects are persistent entities that represent the state of the cluster. For resources such as a Deployment, the object includes a desired specification and system-reported status. Controllers repeatedly work toward the desired state. An accepted write records intent; execution proceeds through the components we studied in [Lesson 05](lessons/0005-control-plane-components.html). [S1, S5, S8]

The question for this lesson is: **which object are we inspecting, what did we request, and what evidence shows progress toward that request?**

## The visual model

![Excalidraw lesson: a Deployment API object separates metadata, desired spec, and reported status; the API server coordinates controllers and node agents; four scale-up snapshots distinguish accepted intent, controller observation, and ready replicas.](diagrams/06-api-objects-spec-status.png)

[Full-size diagram](diagrams/06-api-objects-spec-status.png) · [Vector SVG](diagrams/06-api-objects-spec-status.svg) · [Editable Excalidraw frame](diagrams/06-api-objects-spec-status.excalidraw)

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

**Next:** [local cluster setup and kubectl](lessons/0007-local-cluster-kubectl.html) — inspect real objects, make a small change, and compare stored intent with reported progress.


### Mechanism snapshots

1. **Manifest — Author desired input:** Deployment web: replicas 2 → 3. YAML is a representation sent by a client, not a continuously running instruction file.
2. **API object — Store a new generation:** metadata.generation increases on spec change. UID distinguishes object lifetime; resourceVersion supports concurrency checks and is opaque.
3. **Controllers — Observe the change:** Controller works toward three replicas. Different observers can lag; accepted intent and observed completion are separate facts.
4. **Reported status — Read progress:** spec.replicas 3; status readyReplicas 2. Status reports observations. Where supported, observedGeneration helps relate status to a generation.

[Open this lesson with interactive controls](lessons/0006-api-objects-spec-status.html).


<a id="lesson-7"></a>

# 07 · Local cluster setup and kubectl: provision, target, observe

**Hands-on lab** · Local cluster · About 45 minutes

[Previous: API objects, spec, and status](lessons/0006-api-objects-spec-status.html) · [Learning journey](index.html) · Canvas frame **07 · Local cluster & kubectl — provision, target, observe**

After this lesson, use the [stage synthesis](reference/0001-01-07-synthesis.html) to trace an API request to a running Pod.

**Analogy:** Choosing a kubectl context is like selecting a destination before using a remote control.

**Where it breaks:** A context name is local configuration, not proof the destination is safe or reachable.

**Web thread:** The lab context targets the local cluster where the `web` examples run. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: diagrams need somewhere to test our predictions

What does a real API object look like, and who replaces a deleted replica? A container alone lacks Kubernetes' API server, scheduler, and controllers; a shared cluster adds other workloads and access policies. We use **kind** to create a local cluster and **kubectl** to read or change its objects. Installing kubectl alone does not create a cluster. [S1, S4]

Goal: **create a cluster, apply a Deployment, inspect it, verify HTTP, and predict how Kubernetes reacts.**

## The visual model

![Excalidraw: kubectl reads a dedicated kubeconfig and sends HTTPS requests to a local API server; kind provisions a node container inside Podman's Linux VM; control-plane and workload roles share that node; the lab proceeds through provision, target, declare, and observe.](diagrams/07-local-cluster-kubectl.png)

[Full-size diagram](diagrams/07-local-cluster-kubectl.png) · [Vector SVG](diagrams/07-local-cluster-kubectl.svg) · [Editable Excalidraw frame](diagrams/07-local-cluster-kubectl.excalidraw)

Follow the kubectl request and kind provision arrows, then the nested boxes: **Mac → Linux VM → kind node container → Kubernetes roles and workloads**. These are containment boundaries, not independent failure domains.

## 2 · Understand the local architecture

We use kind for a repeatable, disposable cluster. Multiple kind nodes can help practise placement, but they still share the laptop's hardware and failure domain. [S4, S5]

### Architecture on macOS

| Layer | Responsibility |
| --- | --- |
| macOS | Runs the terminal, kubectl, and kind clients |
| Podman Linux VM | Supplies the Linux kernel and outer container engine |
| kind node container | Acts as a Kubernetes node; contains the components for this lab |
| kubelet + **containerd** inside the node | Manage Kubernetes container execution |
| Deployment → ReplicaSet → Pods | Represent and manage the application workload |

## 3 · Prerequisites and lab files

Run commands from the repository root. You need:

- macOS with Podman installed and a running Podman machine.
- `kubectl` within one minor version of the cluster's Kubernetes version.
- kind v0.33.0 available at `./.local/bin/kind`.
- Internet access for the first node-image download.
- Enough local CPU and memory to run a single-node cluster.

The lab pins kind v0.33.0 and Kubernetes v1.37.0 in the node image (arm64 and amd64). Check your tools and Podman machine:

```bash
kubectl version --client
./.local/bin/kind version
podman machine list
podman info
```

If kind is not installed, use the expandable steps. The checksum below is for Apple Silicon; Intel Mac users should use the matching binary and checksum from the official instructions.

<details>
<summary>Install kind v0.33.0 for Apple Silicon</summary>

```bash
mkdir -p .local/bin
curl -L --fail https://kind.sigs.k8s.io/dl/v0.33.0/kind-darwin-arm64 \
  -o .local/bin/kind
printf '%s  %s\n' \
  '0c8c7dbe5e23594a198b786c4bc13dacc101fa6196b0cb0b23a1ca44e61f4b4f' \
  '.local/bin/kind' | shasum -a 256 -c -
chmod +x .local/bin/kind
```

For Intel Macs, get the matching binary and checksum from the [official kind installation instructions](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) and save it at `./.local/bin/kind`. For kubectl, follow the [macOS installation instructions](https://kubernetes.io/docs/tasks/tools/install-kubectl-macos/). Verify checksums before running binaries. [S3, S4, S13]

</details>

Start a stopped Podman machine with `podman machine start`. If none exists, run `podman machine init` and then start it. Rootless Podman has additional host requirements; see its documentation if kind cannot provision the node. [S4, S7, S14]

The lab files:

| File | Who consumes it? | Purpose |
| --- | --- | --- |
| [kind.yaml](labs/07-local-cluster/kind.yaml) | kind | Defines one control-plane node and a loopback API endpoint |
| [namespace.yaml](labs/07-local-cluster/namespace.yaml) | Kubernetes API | Creates the lab's `learn` namespace |
| [web.yaml](labs/07-local-cluster/web.yaml) | Kubernetes API | Declares two replicas of the example HTTP application |
| `labs/07-local-cluster/.state/kubeconfig` | kubectl | Generated local cluster access settings and credentials |

The first file is **kind tool configuration**, not a Kubernetes resource. Pass it to `kind create cluster --config`; do not submit it with `kubectl apply`. The other files are Kubernetes manifests. [S5]

Kubernetes supports kubectl within one minor version of the API server. [S6]

## 4 · Create and explicitly target the learning cluster

Define these shell variables and helper in each terminal used for the lab:

```bash
LAB_DIR="$PWD/labs/07-local-cluster"
LAB_KUBECONFIG="$LAB_DIR/.state/kubeconfig"
mkdir -p "$LAB_DIR/.state"

k() {
  kubectl --kubeconfig "$LAB_KUBECONFIG" \
    --context kind-k8s-visual-lab "$@"
}
```

`k` expands to kubectl with this kubeconfig and context, forwarding the remaining arguments unchanged.

Check whether the cluster already exists:

```bash
KIND_EXPERIMENTAL_PROVIDER=podman ./.local/bin/kind get clusters
```

If `k8s-visual-lab` is not listed, create it:

```bash
KIND_EXPERIMENTAL_PROVIDER=podman ./.local/bin/kind create cluster \
  --name k8s-visual-lab \
  --config "$LAB_DIR/kind.yaml" \
  --kubeconfig "$LAB_KUBECONFIG" \
  --wait 180s
```

If it already exists but the dedicated kubeconfig is missing, export it:

```bash
KIND_EXPERIMENTAL_PROVIDER=podman ./.local/bin/kind export kubeconfig \
  --name k8s-visual-lab \
  --kubeconfig "$LAB_KUBECONFIG"
```

The initial node-image download may take time. `--wait` covers cluster/control-plane readiness, not application health. [S4]

Inspect the target and its components:

```bash
k config current-context
k config get-contexts
k cluster-info
k version
k get nodes -o wide
k get pods -n kube-system
```

Look for context `kind-k8s-visual-lab` and node `k8s-visual-lab-control-plane`. A `Ready` node is evidence about node readiness. It does not prove our application has been created, can start, or serves correct responses.

### Why kubeconfig and context matter

A kubeconfig records cluster endpoints and authentication settings. A **context groups a cluster, a user, and a default namespace**; it selects settings but does not grant authorization. [S8]

By default, kubectl can use `$HOME/.kube/config`. Our flags select the dedicated file and context without changing your usual default. `-n learn` selects the namespace for namespaced resources. [S8]

Treat the kubeconfig as credentials. `.state/` and downloaded tools are ignored by Git; share the manifests, not the access file.

## 5 · Read kubectl as a sentence

```text
kubectl [target flags] VERB RESOURCE[/NAME] [operation flags]
```

| Command in this lab | Meaning |
| --- | --- |
| `k get nodes` | List cluster-scoped Nodes |
| `k -n learn get deployment/web -o yaml` | Read one Deployment as YAML |
| `k apply -f "$LAB_DIR/web.yaml"` | Create or update objects from the file |
| `k -n learn logs deployment/web` | Read logs from one selected Pod |

`get` reads API records, `apply` changes intent, and `logs` retrieves execution evidence. Logs do not aggregate every replica. [S1, S9, S15]

## 6 · Declare two replicas, then inspect the evidence

This excerpt from [kind.yaml](labs/07-local-cluster/kind.yaml) pins one control-plane node and its image:

```yaml
networking:
  apiServerAddress: "127.0.0.1"
nodes:
  - role: control-plane
    image: kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
```

Keep the API address on loopback; do not expose it on a shared network. Change the node image tag and digest together, using an image compatible with your kind version. Kind applies these settings when creating the cluster. [S5]

These key settings from [web.yaml](labs/07-local-cluster/web.yaml) are an excerpt, not a complete manifest:

```yaml
spec:
  replicas: 2
  template:
    spec:
      containers:
        - name: web
          image: registry.k8s.io/e2e-test-images/agnhost:2.53
          command: ["/agnhost"]
          args: ["netexec", "--http-port=8080"]
```

For this exercise, safely change the replica count. Change the image only if it supports the same command and HTTP endpoint; adjust the command, arguments, or port as needed for another application.

Apply the namespace first and then the application:

```bash
k apply -f "$LAB_DIR/namespace.yaml"
k apply -f "$LAB_DIR/web.yaml"
k -n learn rollout status deployment/web --timeout=180s
k -n learn get deployment,replicaset,pods -o wide
k -n learn get deployment/web -o yaml
```

The `agnhost netexec` HTTP server is from the official Hello Minikube tutorial. This lab calls it `web` and uses two single-container replicas. [S10]

Open [web.yaml](labs/07-local-cluster/web.yaml) beside the API output. Find:

- **Metadata:** the Deployment's namespace, name, UID, and generation.
- **Spec:** `replicas: 2`, the selector, and the Pod template.
- **Status:** observed generation, ready replicas, and conditions.
- **Related objects:** the Deployment's ReplicaSet and its Pods. [S9]

The labels and selector connect these objects. `containerPort: 8080` records a port; it does not publish it on your Mac.

Optionally inspect the fields from [Lesson 06](lessons/0006-api-objects-spec-status.html) in one line:

<details>
<summary>Show a compact JSONPath query</summary>

```bash
k -n learn get deployment/web -o jsonpath='generation={.metadata.generation}{"\n"}desired={.spec.replicas}{"\n"}observed={.status.observedGeneration}{"\n"}ready={.status.readyReplicas}{"\n"}'
```

You can also ask the API schema about a field:

```bash
k explain deployment.spec.replicas
```

</details>

Reported fields can lag or be absent after a change. Watch progress instead of assuming each command shows every intermediate state:

```bash
k -n learn get pods -w
```

Stop the watch with **Ctrl+C**. You stop that client process; the cluster and controllers continue running. [S1, S9]

## 7 · Verify a real request through a temporary tunnel

In one terminal, keep this command running:

```bash
k -n learn port-forward --address 127.0.0.1 deployment/web 18080:8080
```

In another terminal:

```bash
curl --fail http://127.0.0.1:18080/hostname
```

The response identifies the selected Pod's hostname. Port-forward selects one Pod, not every replica. Stop it with **Ctrl+C**; if the Pod terminates, run the command again. [S11]

Port-forward is temporary and does not create a Service or public access path. The test application is for learning only. [S10, S11]

The manifest intentionally has no application-specific readiness probe yet. A successful rollout is Kubernetes' reported workload progress under this configuration; the HTTP check adds a separate observation. Neither proves every possible user journey or dependency works.

## 8 · Predict, change, and compare

### Experiment A: imperative scale versus the file

Predict the values before each inspection:

```bash
k -n learn scale deployment/web --replicas=3
k -n learn rollout status deployment/web --timeout=180s
k -n learn get deployment/web

k apply -f "$LAB_DIR/web.yaml"
k -n learn rollout status deployment/web --timeout=180s
k -n learn get deployment/web
```

The scale command changes the live target to three, but the file still declares two. Reapplying it requests two again; an imperative change does not update the YAML. [S9]

Humans, autoscalers, and delivery tools need clear ownership when they control the same field. Server-side apply and GitOps help manage this but cannot reconcile incompatible intentions.

### Experiment B: delete one Pod, not the desired workload

Stop the tunnel first, then capture a managed Pod's identity and delete that Pod:

```bash
LAB_POD="$(k -n learn get pods -l app=web -o jsonpath='{.items[0].metadata.name}')"
k -n learn get pod "$LAB_POD" -o custom-columns=NAME:.metadata.name,UID:.metadata.uid
k -n learn delete pod "$LAB_POD"
k -n learn get pods -l app=web -w
```

Stop the watch once the replacement is ready. List names and UIDs again:

```bash
k -n learn get pods -l app=web -o custom-columns=NAME:.metadata.name,UID:.metadata.uid
```

The ReplicaSet reconciles the replica target by creating a replacement Pod. It has a new UID and usually a new generated name. The old Pod is not resurrected. This is a test of managed-Pod replacement, not a test of physical node-failure tolerance. [S9]

### Experiment C: stop the client

Close a `get pods -w` client or stop the port-forward process. In a new terminal, redefine the helper from section 4 and inspect the Deployment. Why are its replicas still there?

Desired state and controllers live in the cluster, so kubectl can exit while reconciliation continues. Port forwarding depends on its client process.

## 9 · Debug the boundary that failed

| Symptom | Next useful evidence | What it narrows down |
| --- | --- | --- |
| kind cannot provision | `podman machine list`, `podman info`, kind output | Podman VM, provider, or image setup. [S4, S7, S14] |
| kubectl cannot reach API | `k config current-context`, `k cluster-info`; check kubeconfig exists | Target, connectivity, or API availability. [S8] |
| TLS or auth error | Selected cluster/user settings and exact error | Access configuration or policy. Do not bypass certificate checks. [S8] |
| Pod stays `Pending` | `k -n learn describe pod POD_NAME`; inspect `PodScheduled` and events | `False`/`Unschedulable` means waiting for placement. If scheduled, inspect container state and image-pull events; image downloads can also leave it Pending. |
| `ErrImagePull` / `ImagePullBackOff` | Pod events, image name, node registry access | Image retrieval; an image in the host store may not be in the node runtime. [S4] |
| Container starts then fails | `k -n learn logs POD_NAME -c web`; add `--previous` if needed | Application process failure; inspect status and configuration. [S15] |
| Rollout succeeds but HTTP fails | Port-forward output, selected Pod, logs, response | Tunnel or application behavior beyond reported rollout progress. [S11] |

Use `k -n learn get events --sort-by=.metadata.creationTimestamp` as an additional view. Events are diagnostic observations, not a complete durable audit history.

## 10 · What this local cluster cannot prove

This lab demonstrates API behavior, reconciliation, and one HTTP request—not production capacity, cloud load balancers, storage durability, security policy, or independent failure-domain resilience. Those require representative infrastructure.

## 11 · Keep practising or remove this lab

You may leave the cluster and application running for the next lesson. Stop a port-forward with Ctrl+C when finished. Deleting the application and deleting the cluster have different scopes:

```bash
# Removes only the declared Deployment and its managed workload.
k delete -f "$LAB_DIR/web.yaml"

# Optional: removes the entire dedicated kind cluster and its local cluster data.
KIND_EXPERIMENTAL_PROVIDER=podman ./.local/bin/kind delete cluster \
  --name k8s-visual-lab \
  --kubeconfig "$LAB_KUBECONFIG"
```

These commands are optional. Do not delete the shared Podman VM to clean up one cluster. The manifests recreate the lab; future application data needs its own recovery plan. [S4]

## 12 · Explain it back

1. What does kind create that installing kubectl does not?
2. In this setup, which role belongs to Podman and which to containerd?
3. Which file and context will `k` use? What does `-n learn` change?
4. Why can `apply` return before an HTTP request succeeds?
5. After scaling to three, why does reapplying `web.yaml` return the target to two?
6. Why does deleting a managed Pod produce a replacement, while closing kubectl does not stop the workload?

<details>
<summary>Check your mental model</summary>

1. A cluster with node containers and Kubernetes components; kubectl is only an API client.
2. Podman supplies the outer node container; containerd inside it runs Kubernetes containers.
3. The dedicated lab kubeconfig and `kind-k8s-visual-lab` context; `-n learn` selects the namespace.
4. An accepted write records intent; reconciliation and application behavior still have to succeed.
5. Scaling changes live state, not the file, which still requests two replicas.
6. The ReplicaSet maintains its target independently of the kubectl process.

</details>

## Official sources

Kubernetes facts use the official Kubernetes documentation. kind and Podman implementation details use their projects' official documentation. The diagram, scenarios, and lab modifications are original teaching material. Sources consulted on 22 November 2026.

- **[S1]** [Kubernetes tools](https://kubernetes.io/docs/tasks/tools/) — kubectl and local cluster tools.
- **[S3]** [Install and set up kubectl on macOS](https://kubernetes.io/docs/tasks/tools/install-kubectl-macos/) — installation and verification.
- **[S4]** [kind quick start](https://kind.sigs.k8s.io/docs/user/quick-start/) — providers, cluster creation, dedicated kubeconfig, image handling, and deletion.
- **[S5]** [kind configuration](https://kind.sigs.k8s.io/docs/user/configuration/) — node roles, multi-node setups, and API endpoint configuration.
- **[S6]** [Version skew policy](https://kubernetes.io/releases/version-skew-policy/#kubectl) — supported kubectl/API server version difference.
- **[S7]** [Podman machine](https://docs.podman.io/en/latest/markdown/podman-machine.1.html) — Linux VM on macOS.
- **[S8]** [Organizing cluster access using kubeconfig files](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/) — contexts, defaults, flags, and file-selection rules.
- **[S9]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — managed replicas, scaling, manifests, and rollout progress.
- **[S10]** [Hello Minikube](https://kubernetes.io/docs/tutorials/hello-minikube/) — official `agnhost:2.53` example and HTTP server command.
- **[S11]** [Port forwarding](https://kubernetes.io/docs/tasks/access-application-cluster/port-forward-access-application-cluster/) and [kubectl port-forward reference](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/) — selected Pod, client lifetime, and local binding.
- **[S13]** [kind v0.33.0 release](https://github.com/kubernetes-sigs/kind/releases/tag/v0.33.0) — binary asset checksum, supported platforms, and pinned node image digest.
- **[S14]** [kind rootless providers](https://kind.sigs.k8s.io/docs/user/rootless/) — provider-specific requirements and troubleshooting.
- **[S15]** [kubectl logs reference](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/) — Pod selection, container selection, and previous-container logs.

**Next:** [namespaces](lessons/0008-namespaces.html) — how we scope names, organize workloads, and understand the limits of that boundary.


### Mechanism snapshots

1. **Podman — Provide local containers:** Podman machine running. On macOS, the container engine runs in a Linux VM. A Node container is not an application Pod.
2. **kind — Create the named cluster:** kind cluster k8s-visual-lab. kind runs Kubernetes Nodes as containers. The example is local and single-node.
3. **kubectl context — Select an explicit target:** kubeconfig + kind-k8s-visual-lab. Context chooses cluster, user and default namespace. Check it before every experiment.
4. **Course namespace — Declare and inspect:** visual-lab/web has two replicas. Inspect API objects, placement and readiness separately. Run commands from the kubernetes course directory.

[Open this lesson with interactive controls](lessons/0007-local-cluster-kubectl.html).


<a id="lesson-8"></a>

# 08 · Namespaces: scope names inside a shared cluster

**Problem → scope → policy boundaries** · About 25 minutes

[Previous: local cluster and kubectl](lessons/0007-local-cluster-kubectl.html) · [Learning journey](index.html) · [Next: labels and selectors](lessons/0009-labels-selectors.html)

Canvas frame **08 · Namespaces — scope names, share a cluster**

**Analogy:** A namespace is like a folder that permits the same filename in different places.

**Where it breaks:** Folders do not imply Kubernetes authorization, network isolation, or dedicated machines.

**Web thread:** The same `web` Deployment name can exist in the development and production-named learning namespaces. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: two teams both need `web`

Development and production each need a Deployment called `web`. A single global naming convention could produce `development-team-a-web` and `production-team-a-web`, but every client and operator must interpret that convention consistently. We also want to target access rules, resource budgets, and lists at the appropriate environment.

Kubernetes namespaces provide a **scope for names of namespaced resources**. `visual-dev/deployments/web` and `visual-prod/deployments/web` can coexist in the same cluster. They are different objects with different UIDs. A namespace is an API organization and policy attachment mechanism; the machines remain shared unless you deliberately design otherwise. [S1, S2]

## The visual model

![Namespaces diagram: a shared API server holds visual-dev and visual-prod objects with the same Deployment name; Pods from both logical scopes can execute on one shared node.](diagrams/08-namespaces.png)

[Full-size diagram](diagrams/08-namespaces.png) · [Vector SVG](diagrams/08-namespaces.svg) · [Editable frame](diagrams/08-namespaces.excalidraw)

Read the two blue namespace boxes as logical API scopes. The green Node below them is a separate placement boundary. Those boxes do not allocate a Node per namespace or demonstrate network isolation.

## 2 · What a namespace changes

Within one cluster, an API object's address uses its API group, resource type, namespace when applicable, and name. Names must be unique for the resource within its namespace. A namespaced object belongs to one namespace; namespaces do not nest. API versions are representations of the resource, as covered in [Lesson 06](lessons/0006-api-objects-spec-status.html). [S1]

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

Prerequisite: the local cluster from [Lesson 07](lessons/0007-local-cluster-kubectl.html). From the repository root, source the helper in each terminal; it supplies the lab's dedicated kubeconfig and context:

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

[Recorded lab checks](labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Namespaces](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) — scope, discovery, defaults, initial namespaces, and DNS.
- **[S2]** [Share a cluster with namespaces](https://kubernetes.io/docs/tasks/administer-cluster/namespaces/) — namespace lifecycle and organization.
- **[S3]** [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) and [kubeconfig](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/) — authorization and request context.
- **[S4]** [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) — traffic policy and enforcement requirements.
- **[S5]** [Resource quotas](https://kubernetes.io/docs/concepts/policy/resource-quotas/) — resource-policy scope and limits.
- **[S6]** [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) and [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) — references and qualified Service names.

**Next:** [labels and selectors](lessons/0009-labels-selectors.html) — find changing sets of objects without tracking their generated names.


### Mechanism snapshots

1. **Namespace dev — Create dev/web:** Namespace dev, name web. A namespace scopes many API resource names.
2. **Namespace prod — Create prod/web:** Namespace prod, name web. The same name can identify a different object in another namespace.
3. **API identity — Address precisely:** Deployment.apps/dev/web ≠ prod/web. Namespace is part of namespaced object identity, while some resources are cluster-scoped.
4. **Shared machines — Inspect the boundary:** Both may run on Node A. Namespace separation alone is neither a network firewall nor a dedicated machine boundary.

[Open this lesson with interactive controls](lessons/0008-namespaces.html).


<a id="lesson-9"></a>

# 09 · Labels and selectors: describe objects, choose a set

**Problem → grouping → selection effects** · About 30 minutes

[Previous: namespaces](lessons/0008-namespaces.html) · [Learning journey](index.html) · [Next: Deployments and ReplicaSets](lessons/0010-deployments-replicasets.html)

Canvas frame **09 · Labels & selectors — query sets, connect resources**

**Analogy:** Labels and selectors are like hashtags plus a saved search: metadata describes items, and a query picks the current matching set.

**Where it breaks:** Each Kubernetes consumer defines its own selector and effect.

**Web thread:** The `web` Pods keep stable application labels while generated Pod names and UIDs change. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: object names change, but the application remains

A ReplicaSet replaces `web-abc-123` with another Pod. A release introduces a new Pod-template hash. If a script or router stores a list of Pod names, somebody must keep repairing that list.

The application also has several overlapping dimensions: `app=web`, `environment=dev`, `tier=frontend`. One hierarchy of names or namespaces cannot express every useful grouping.

**Labels** attach identifying key/value metadata to objects. **Selectors** express requirements that choose matching objects. A consumer can reevaluate the rule as objects and labels change. The rule describes membership; the consumer determines what happens to the selected objects. [S1]

## The visual model

![Labels and selectors diagram: a query for selector-sample Pods in dev or staging matches sample-a and sample-b, excludes sample-c with a missing environment label, and distinguishes selection from owner references.](diagrams/09-labels-selectors.png)

[Full-size diagram](diagrams/09-labels-selectors.png) · [Vector SVG](diagrams/09-labels-selectors.svg) · [Editable frame](diagrams/09-labels-selectors.excalidraw)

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

[Recorded lab checks](labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Labels and selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) — syntax, query operators, missing keys, AND, selector forms, and overlap.
- **[S2]** [Annotations](https://kubernetes.io/docs/concepts/overview/working-with-objects/annotations/) — non-selecting metadata.
- **[S3]** [ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) — selectors, owner references, and adoption.
- **[S4]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — selector immutability, template labels, and rollout triggers.
- **[S5]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — selector-based backend discovery.

**Next:** [Deployments and ReplicaSets](lessons/0010-deployments-replicasets.html) — turn a selected set into a replicated workload that can change over time.


### Mechanism snapshots

1. **Pod labels — Label three Pods:** A app=web; B app=web; C app=worker. Labels attach queryable dimensions and can change independently of object names.
2. **Selector — Evaluate equality:** app=web matches A and B. A selector computes membership from matching labels; it does not compare name prefixes.
3. **Service — Change membership:** B app=worker → only A matches. A Service consumer updates its selected backend set asynchronously.
4. **Owner reference — Check ownership separately:** A ownerReference = ReplicaSet web-a. Selection and ownership answer different questions. Matching a Service selector does not make it a Pod owner.

[Open this lesson with interactive controls](lessons/0009-labels-selectors.html).


<a id="lesson-10"></a>

# 10 · Deployments and ReplicaSets: revisions and replica control

**Problem → ownership → controlled change** · About 35 minutes

[Previous: labels and selectors](lessons/0009-labels-selectors.html) · [Learning journey](index.html) · [Next: Pod lifecycle](lessons/0011-pod-lifecycle.html)

Canvas frame **10 · Deployments & ReplicaSets — revisions and replica control**

**Analogy:** A Deployment is like a manager setting a target while ReplicaSets act as shift supervisors maintaining their assigned teams.

**Where it breaks:** Controllers reconcile API objects asynchronously and do not guarantee application availability.

**Web thread:** The `web` Deployment owns template revisions; its ReplicaSet maintains the requested Pod count. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: replacement and change are different jobs

We want two instances of `web`. One Pod disappears. Something must create another. Then we change the Pod template. Something must decide how to replace the old instances while maintaining useful availability.

A list of manually created Pods leaves both responsibilities to us. A **ReplicaSet** maintains a set of replica Pods toward a desired count. A **Deployment** manages declarative updates for Pods and ReplicaSets, coordinating the transition between Pod templates. These are separate API objects reconciled by different controllers. [S1, S2]

## The visual model

![Deployment and ReplicaSet diagram: one Deployment coordinates old and new ReplicaSet targets during an illustrative transition; each ReplicaSet maintains its own Pods, and owner references link the resources.](diagrams/10-deployments-replicasets.png)

[Full-size diagram](diagrams/10-deployments-replicasets.png) · [Vector SVG](diagrams/10-deployments-replicasets.svg) · [Editable frame](diagrams/10-deployments-replicasets.excalidraw)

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

Deleting a managed Pod to observe replacement was already exercised in [Lesson 07](lessons/0007-local-cluster-kubectl.html). Here, use the ownership fields to explain precisely which actor replaces it: the **ReplicaSet controller**.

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

[Recorded lab checks](labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — template changes, scaling, rollout strategy, status, revision reuse/history, and stalled progress.
- **[S2]** [ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) — count maintenance, acquisition, ownership, templates, and alternatives.
- **[S3]** [Pods](https://kubernetes.io/docs/concepts/workloads/pods/) and [Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) — workload execution and reconciliation boundaries.
- **[S4]** [Deployment API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/deployment-v1/) — specification and status fields.

**Next:** [Pod lifecycle](lessons/0011-pod-lifecycle.html) — understand what happens inside the unit being replaced.


### Mechanism snapshots

1. **Deployment — Start revision A:** web template image = release-a. Deployment intent includes a Pod template and a replica target.
2. **ReplicaSet A — Maintain current count:** RS A desired=2, Pods A1/A2. The ReplicaSet controller maintains Pods for its template.
3. **ReplicaSet B — Change the template:** image release-b → RS B. A template change creates or selects a revision. Scaling alone does not create a template revision.
4. **Pods — Replace within budgets:** A decreases as B becomes available. The Deployment manages ReplicaSet targets; ReplicaSets create or delete Pods, with asynchronous startup and termination.

[Open this lesson with interactive controls](lessons/0010-deployments-replicasets.html).


<a id="lesson-11"></a>

# 11 · Pod lifecycle: identity, phases, container attempts, and termination

**Problem → separate state layers → diagnose the right boundary** · About 35 minutes

[Previous: Deployments and ReplicaSets](lessons/0010-deployments-replicasets.html) · [Learning journey](index.html) · [Next: probes and readiness](lessons/0012-probes-readiness.html)

Canvas frame **11 · Pod lifecycle — identity, phases & termination**

**Analogy:** A Pod is like a parcel with one tracking identity and replaceable delivery attempts.

**Where it breaks:** A container restart preserves the Pod object while replacement creates a new Pod UID.

**Web thread:** Compare the `web` Pod UID with its container restart count to tell replacement from restart. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: one status word hides several different events

An operator says “the Pod restarted.” They might mean the application process exited and kubelet started another container in the same Pod. They might mean the controller deleted one Pod and created a replacement. Those events have different identities, causes, and consequences.

Likewise, `Running`, `CrashLoopBackOff`, `Terminating`, and `Ready=False` describe different layers of evidence. Treating them as one state machine leads to wrong diagnoses.

Kubernetes exposes **Pod identity, a coarse phase, container states, and conditions**. Read them together to determine whether work is waiting for placement, failing execution, retrying, becoming ready, or shutting down. [S1, S2]

## The visual model

![Pod lifecycle diagram: common Pod phase transitions, separate container states, Unknown as an observation problem, and the difference between restarting a container and replacing a Pod identity.](diagrams/11-pod-lifecycle.png)

[Full-size diagram](diagrams/11-pod-lifecycle.png) · [Vector SVG](diagrams/11-pod-lifecycle.svg) · [Editable frame](diagrams/11-pod-lifecycle.excalidraw)

The phase graph shows common progressions, not every event or an obligation for a watch client to observe each step. `Unknown` represents unavailable state information; it is not a required stage between Running and completion.

## 2 · Start with identity and assignment

A Pod has a name and a server-assigned UID. The UID identifies its incarnation. A Pod is scheduled once in its lifetime; an existing Pod does not move between Nodes. A controller can arrange a **replacement Pod**, which has a new UID even if a familiar name is reused. [S1]

Kubelet can start replacement containers within the same Pod according to restart policy. The container ID and restart count can change while the Pod UID remains the same. Container restarts are not a mechanism for preserving application memory or guaranteeing recovery of local container data. [S1]

| Observation | What to compare |
| --- | --- |
| Is this the same Pod object? | `metadata.uid` |
| Has its container been restarted? | Container `restartCount`, `containerID`, `state`, and `lastState` |
| Where is this Pod assigned? | `spec.nodeName` |
| Why did its process exit? | Container termination reason, exit code, logs, and events |
| Can it serve traffic? | Readiness-related observations and application evidence |

## 3 · Pod phase is deliberately coarse

| `.status.phase` | Meaning |
| --- | --- |
| **Pending** | Accepted by the system, but one or more containers are not ready to run; this includes time waiting for scheduling and image preparation |
| **Running** | Bound to a Node; containers have been created, and at least one is running, starting, or restarting |
| **Succeeded** | All containers terminated successfully and will not restart |
| **Failed** | All containers have terminated, at least one failed (non-zero exit or terminated by the system), and none will be restarted |
| **Unknown** | Pod state could not be obtained, typically due to communication problems with its Node |

Phase is a summary, not a complete health verdict or a comprehensive state-machine trace. A Running Pod can be unready or have a repeatedly failing container. A Pending Pod may already be assigned to a Node and be waiting for an image or another setup step. [S1]

`kubectl get pods` displays a human-oriented **STATUS** column. It can show useful reasons such as `CrashLoopBackOff`, or deletion status such as `Terminating`. Those strings are not additional values of `.status.phase`. Fetch the API field when that distinction matters. [S1]

## 4 · Container states and restart policy explain attempts

Each container is **Waiting**, **Running**, or **Terminated**. Waiting includes reasons such as image retrieval or retry backoff. Terminated state records information such as reason and exit code. `lastState` helps explain the previous attempt after another one starts. [S1]

For the ordinary containers in our lab, with no per-container overrides:

| Pod-level `restartPolicy` | Exit 0 | Nonzero exit |
| --- | --- | --- |
| `Always` | Restart | Restart |
| `OnFailure` | Do not restart for this successful completion | Restart |
| `Never` | Do not restart | Do not restart |

The default is `Always`. Repeated failures introduce backoff; the actual backoff behavior can depend on kubelet configuration and feature gates. `CrashLoopBackOff` describes that retry situation. Restarting a container does not fix its bad configuration or guarantee a useful outcome. [S1]

<details>
<summary>Advanced: sidecars and container restart rules</summary>

Kubernetes-native sidecars and supported container-level restart policies/rules have additional semantics. This lesson's Pods use ordinary app containers without those overrides, so the simple table applies to the lab. Do not apply it to every init, sidecar, or restart-rule configuration. [S1]

</details>

## 5 · Conditions answer more specific questions

Pod conditions include observations such as `PodScheduled`, `Initialized`, `ContainersReady`, and `Ready`. Current Kubernetes also reports `PodReadyToStartContainers` for sandbox/network preparation. Each condition has its own contract; `Initialized=True` alone does not mean an application is serving requests. [S1, S2]

`Ready` combines container readiness and any configured readiness gates. Therefore, a running container and a Ready Pod are different milestones. The next lesson shows how probes contribute to these observations and what happens to ordinary Service backend eligibility.

## 6 · Graceful deletion has a deadline

For ordinary graceful Pod deletion, reason about several related actions:

1. The API records the deletion request and grace information.
2. Node-local termination and control-plane endpoint updates proceed through their respective actors; do not assume one synchronous global sequence.
3. Kubelet runs a configured `preStop` hook when applicable; the termination grace countdown includes that hook's time.
4. The runtime normally sends `SIGTERM` (or the configured stop signal) to the container's main process. Applications must handle that signal and finish useful shutdown work within the remaining budget.
5. Remaining processes can be forcibly killed with `SIGKILL` when the grace period expires. [S1]

The usual default Pod grace period is 30 seconds. There are documented details for hook extensions, sidecars, stop signals, and force deletion. Use the actual Pod/container configuration when diagnosing behavior.

Graceful shutdown also needs application behavior: stop accepting new work, drain where appropriate, finish or safely abandon work, and persist necessary state. Other systems may observe readiness and termination asynchronously; their network-discovery behavior is covered in the connectivity lessons. A grace period is not an exactly-once processing guarantee. Force deletion can remove the API record without proving that an unreachable process has stopped. [S1]

## 7 · Lab: terminal work versus retrying work

```bash
# Run from the repository root; source this helper in each terminal.
source labs/08-12-application/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/lifecycle.yaml"
k -n visual-dev get pods -l app=lifecycle-sample -w
```

Stop the watch with Ctrl+C after the short examples have run. The standalone Pods use a small BusyBox container and deliberately different process outcomes:

| Pod | Policy | Command outcome | Expected observation |
| --- | --- | --- | --- |
| success-demo | Never | Exit 0 | Pod phase Succeeded |
| failure-demo | Never | Exit 7 | Pod phase Failed; terminated container exit code 7 |
| restart-demo | Always | Repeated exit 7 | Container retries/backoff; Pod phase can remain Running |

Inspect the actual fields:

```bash
k -n visual-dev get pod success-demo failure-demo restart-demo -o custom-columns=NAME:.metadata.name,UID:.metadata.uid,PHASE:.status.phase
k -n visual-dev get pod restart-demo -o yaml
k -n visual-dev describe pod restart-demo
k -n visual-dev logs restart-demo -c task --previous
```

Look at `state.waiting.reason`, `restartCount`, `lastState.terminated.exitCode`, conditions, and events. A watch can miss short-lived attempts; the API fields and previous-container logs provide additional evidence. [S1]

The examples are standalone Pods. There is no ReplicaSet to replace a deleted one. Compare that with the managed `web` Pods from the previous lesson.

Remove the intentional crash-loop example when finished:

```bash
k -n visual-dev delete pod restart-demo --ignore-not-found
```

Reapplying `lifecycle.yaml` recreates the crash-loop example for another experiment. The completed success/failure examples remain inspectable. Use Jobs when you need managed finite-work completion and retries; these bare Pods isolate lifecycle behavior for teaching.

## 8 · Tradeoffs and the next mechanisms

| What lifecycle reporting provides | What remains difficult | Related concept |
| --- | --- | --- |
| A coarse phase | Determining why progress stopped | Container state, conditions, events, and logs |
| Automatic container restart | Distinguishing recovery from endless retries | Restart-rate alerts, previous logs, and root-cause fixes |
| A stable Pod identity across attempts | Replacing work after a Pod or Node failure | Controllers, new Pod UIDs, placement, and durable state |
| Graceful termination | Coordination with traffic, dependencies, and unfinished work | Probes, endpoint draining, disruption policy, idempotence, and fencing where needed |
| Finite successful/failed completion | Scheduling and retrying an actual batch workload | Jobs and CronJobs |

Define what “recovered” means for the user or work item. A new process, a Ready Pod, and completed business work are separate outcomes.

## 9 · Predict before checking

1. Can `CrashLoopBackOff` appear while `.status.phase` is `Running`?
2. Must a container restart change the Pod UID?
3. Does `Pending` prove the scheduler has not assigned a Node?
4. Does deleting an unmanaged bare Pod cause kubelet to create a replacement Pod object?
5. Is all of `terminationGracePeriodSeconds` available after a long `preStop` hook?

<details>
<summary>Check your reasoning</summary>

1. Yes. Container retry state and Pod phase describe different layers.
2. No. A replacement container can run in the same Pod incarnation.
3. No. Check `nodeName`, events, and container setup state.
4. No. A workload controller would need to create a replacement; kubelet does not invent that desired workload.
5. No. Hook execution uses the grace budget, subject to the documented termination details.

</details>

## Expected result

`success-demo` reaches Succeeded, `failure-demo` reaches Failed with exit code 7, and `restart-demo` shows container retries while its Pod phase can remain Running. See the [Lesson 12](lessons/0012-probes-readiness.html) lab for a container restart with an unchanged Pod UID.

[Recorded lab checks](labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) — identity, scheduling, phases, container states, restart behavior and overrides, conditions, termination, and force deletion.
- **[S2]** [Pod API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/) and [Pods](https://kubernetes.io/docs/concepts/workloads/pods/) — specification, status, and execution unit.
- **[S3]** [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) — endpoint readiness, serving, and termination conditions.

**Next:** [probes and readiness](lessons/0012-probes-readiness.html) — choose useful signals and attach the appropriate action to failure.


### Mechanism snapshots

1. **Pod object — Create an identity:** Pod UID p1; phase Pending. A Pod object can exist before it has a Node or any running container.
2. **Scheduler — Bind to one Node:** p1.spec.nodeName = node-a. Assignment is for this Pod lifetime; Pending can include work after assignment.
3. **Container attempt — Restart a container:** UID p1; restartCount 0 → 1. A new container attempt can occur inside the same Pod. Running does not imply Ready.
4. **Replacement Pod — Replace the Pod:** Delete p1 → create UID p2. A controller may create a new Pod. The old Pod does not move with its identity to another Node.

[Open this lesson with interactive controls](lessons/0011-pod-lifecycle.html).


<a id="lesson-12"></a>

# 12 · Probes and readiness: start, route, and restart

**Problem → choose a signal → choose its consequence** · About 40 minutes

[Previous: Pod lifecycle](lessons/0011-pod-lifecycle.html) · [Learning journey](index.html)

Canvas frame **12 · Probes & readiness — start, route, restart**

After this lesson, use the [stage synthesis](reference/0002-08-12-synthesis.html) to trace the managed `web` workload from namespace to Pod signals.

**Analogy:** A startup check is a loading gate, readiness is an open-for-work sign, and liveness is a request to recover a stuck process.

**Where it breaks:** Probe results are delayed observations, not proof of end-to-end user success.

**Web thread:** Use different probe questions for `web` startup, ability to serve, and recoverable failure. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-02)

## 1 · The problem: a process exists, but can we use it?

The process is running, yet it is still loading data. Later it cannot serve new requests because a dependency is unavailable. In a different failure, it is deadlocked and would recover if restarted.

A process-exists check cannot distinguish those situations. Restarting every unready instance can make an outage worse. Sending traffic to every running instance can expose users to predictable failures.

Kubernetes container probes address three questions with different consequences: **startup** asks whether initialization completed; **readiness** asks whether the instance can accept traffic; **liveness** asks whether the container should be terminated and recovered according to restart policy. The kubelet performs these configured checks. [S1, S2]

## The visual model

![Probes diagram: startup gates readiness and liveness; readiness reports whether the application can serve, while liveness can cause a container restart according to policy.](diagrams/12-probes-readiness.png)

[Full-size diagram](diagrams/12-probes-readiness.png) · [Vector SVG](diagrams/12-probes-readiness.svg) · [Editable frame](diagrams/12-probes-readiness.excalidraw)

Read the three questions before following their actions. This lesson focuses on probe and Pod signals; the later connectivity lessons explain how other systems consume readiness.

## 2 · Three probes, three contracts

| Probe | Question | What failure does |
| --- | --- | --- |
| **Startup** | Has this container completed startup? | Until success, configured liveness and readiness probes do not run. Reaching its failure threshold causes termination, followed by restart-policy handling. |
| **Readiness** | Can this container serve now? | Reports not ready after the configured failure threshold. This failure alone does not restart the container. |
| **Liveness** | Is this container in a state where termination/restart is the appropriate recovery? | Reaching its failure threshold causes termination, followed by restart-policy handling. |

Under our lab's ordinary `restartPolicy: Always`, liveness failure restarts the container. That is normally a new container attempt within the same Pod UID, not the creation of a replacement Pod object. [S1, S2]

Readiness can fail and recover repeatedly over the lifetime of the same Pod. Startup is a gate for each container startup; it is not a substitute for ongoing readiness or liveness checks. Without a configured readiness probe, Kubernetes cannot infer the application-specific readiness check you wished existed. [S1, S2]

### Probe methods measure different things

| Method | Success evidence | Limitation |
| --- | --- | --- |
| HTTP | Response status in the documented successful range, 200–399 | A shallow endpoint can return success while useful work fails |
| TCP | A connection can be established to the specified port | An accepting socket does not prove the application can complete requests |
| Exec | Command exits with code 0 | Starts a process for each check; implementation and overhead matter |
| gRPC | The supported health-check protocol reports healthy | Requires a compatible application endpoint and supported configuration |

Pick the method and semantics for the question. A successful TCP connection can be adequate for one startup boundary and insufficient for a business-critical readiness decision. [S1]

## 3 · Architecture fit: a readiness report must reach a consumer

1. The Pod spec contains probe configuration.
2. Kubelet evaluates container probes and reports container and Pod observations.
3. Pod readiness also considers other containers and any configured readiness gates. [S1, S2]

Readiness is an application-specific observation, not a universal guarantee that users can complete requests. How connectivity systems consume this signal is covered in Lesson 14.

## 4 · Configure timing around the workload

| Field | What it controls |
| --- | --- |
| `initialDelaySeconds` | Initial wait before that probe starts, subject to startup-probe gating |
| `periodSeconds` | Probe frequency configuration |
| `timeoutSeconds` | How long a check may take |
| `failureThreshold` | Consecutive failures needed before the probe's failure consequence |
| `successThreshold` | Consecutive successes needed to count recovery; must be 1 for startup and liveness |
| `terminationGracePeriodSeconds` | Grace for relevant probe-triggered termination, with documented Pod/probe-level rules |

The defaults are not a service-level objective. Choose thresholds from startup distributions, realistic load, tolerated delay, and the cost of false positives. A startup budget based on `failureThreshold × periodSeconds` is a useful sizing approximation, not a precise wall-clock restart guarantee. Probe duration, execution scheduling, and termination work affect observation and recovery. [S1, S6]

Key fields from the `web` container's probe configuration in the lab manifest:

```yaml
startupProbe:
  httpGet:
    path: /
    port: http
  periodSeconds: 2
  failureThreshold: 20
readinessProbe:
  exec:
    command: ["/bin/sh", "-c", "test -f /tmp/ready"]
  periodSeconds: 2
  failureThreshold: 1
livenessProbe:
  exec:
    command: ["/bin/sh", "-c", "test -f /tmp/live"]
  periodSeconds: 2
  failureThreshold: 3
```

## 5 · Lab: make readiness and liveness fail independently

The [probe manifest](labs/08-12-application/probes.yaml) defines a standalone Pod, a tiny HTTP server, and a Service. The Pod has no ReplicaSet, so a container restart here demonstrates kubelet behavior without controller-driven Pod replacement.

```bash
# Run from the repository root; source this helper in each terminal.
source labs/08-12-application/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/probes.yaml"
k -n visual-dev wait --for=condition=Ready pod/probe-demo --timeout=120s
```

The startup script waits five seconds before starting HTTP on port 8080. Its startup probe checks HTTP `/`, with a generous 20 failures at a two-second period. Once startup succeeds, readiness checks `/tmp/ready` and liveness checks `/tmp/live` using exec commands. These files are **teaching failure switches**, not a recommended production health design. A real application should report the appropriate application state.

Capture baseline identity and count:

```bash
k -n visual-dev get pod probe-demo -o yaml
```

Find `metadata.uid`, `status.phase`, container `started`, `ready`, and `restartCount`. Before failure, the probe container has completed startup and the Pod is ready.

### A · Fail readiness

```bash
k -n visual-dev exec probe-demo -c web -- rm /tmp/ready
k -n visual-dev wait --for=condition=Ready=false pod/probe-demo --timeout=30s
k -n visual-dev get pod probe-demo -o yaml
```

Expected: Pod phase remains `Running`; Pod readiness becomes false; the restart count is unchanged. Readiness failure did not request a container restart.

Restore the signal:

```bash
k -n visual-dev exec probe-demo -c web -- touch /tmp/ready
k -n visual-dev wait --for=condition=Ready pod/probe-demo --timeout=30s
```

Read the EndpointSlice again until its endpoint reports ready. The same Pod can recover ordinary eligibility.

### B · Fail liveness

```bash
k -n visual-dev exec probe-demo -c web -- rm /tmp/live
k -n visual-dev get pod probe-demo -w
```

Observe the restart count increase, then wait for readiness to return. Stop the watch with Ctrl+C and inspect:

```bash
k -n visual-dev wait --for=condition=Ready pod/probe-demo --timeout=60s
k -n visual-dev get pod probe-demo -o yaml
k -n visual-dev describe pod probe-demo
```

The container restarts under `Always`. The boot script recreates both files and starts HTTP again after its delay. The Pod UID stays the same; the container attempt and restart count change. Startup gating applies to that new attempt too. Inspect events for the failed probe and termination/restart evidence.

### C · Verify Service access after recovery

Once the endpoint is ready again:

```bash
k -n visual-dev exec probe-demo -c web -- wget -qO- http://probe-demo.visual-dev.svc
```

Expected response: `probe lab is serving`.

The namespace-qualified name avoids a lab naming trap: this Pod and Service share `probe-demo` as a name, and inside this Pod the short hostname can resolve to the Pod itself through local host entries. The Service listens on port 80 and targets the Pod's port 8080. Qualified Service DNS makes the intended target explicit. This check adds a real HTTP observation beyond reading readiness fields. [S5]

## 6 · Tradeoffs: a wrong probe can amplify failure

| Design choice | Failure mode | Better question or related mechanism |
| --- | --- | --- |
| Use one deep dependency check for all probe types | A shared database outage makes every instance restart, adding load without repairing the database | Should dependency failure make this instance unready, or would restarting actually help? Separate live/ready semantics. |
| Aggressive liveness timeout | Busy but recoverable instances are killed under load | Use load-aware evidence, sensible timeouts, startup protection, and restart metrics. |
| Readiness checks only that a process/socket exists | Traffic is admitted before useful requests can complete | Design an application readiness contract with clear costs and dependencies. |
| Readiness checks every downstream system deeply | A small failure can make the entire fleet unready | Consider degraded behavior, dependency importance, and failure propagation. |
| Assume readiness drains everything instantly | In-flight work fails during removal or termination | Graceful shutdown, traffic draining, client retries, idempotence, and observability. |
| Frequent exec probes at scale | Probe process creation consumes resources | Use a suitably cheap mechanism and account for its measurement cost. |

Use startup probes for startup protection when startup characteristics need a separate budget. Use readiness to control suitability for traffic. Add liveness when it detects a failure for which termination/restart is a useful recovery action. Adding all three automatically is not a substitute for defining those contracts. [S1]

Before adding a probe, ask: **What exact fault does the signal detect? What false positives occur under load? What action follows? Can that action worsen a shared outage? How do we observe the customer outcome?**

## 7 · Predict before checking

1. Readiness fails while liveness succeeds. Should the restart count rise because of readiness failure?
2. Startup has not succeeded. Should the configured liveness probe already be killing slow initialization?
3. Liveness fails under this lab's `Always` policy. Must the Pod UID change?
4. Can an unready Pod still answer a direct request to its process?
5. Does an EndpointSlice with `ready: true` prove the last customer transaction succeeded?

<details>
<summary>Check your reasoning</summary>

1. No. Readiness failure alone does not restart it.
2. No. A configured startup probe gates the other two until it succeeds.
3. No. Kubelet normally restarts the container within the same Pod.
4. Yes. Readiness reports suitability for ordinary consumers; it does not stop the process or block every path.
5. No. It is an eligibility observation with a defined contract. Verify the user-facing operation separately.

</details>

## Expected result

Readiness failure makes the endpoint ineligible without restarting the container. Liveness failure increases the restart count while preserving the Pod UID; startup and readiness recover, and the qualified Service request returns `probe lab is serving`.

The lab uses ordinary Service readiness behavior and a single-node local cluster. It does not validate every network implementation, connection-draining strategy, or production health contract.

[Recorded lab checks](labs/08-12-application/verification.json)

## Official sources

- **[S1]** [Configure liveness, readiness, and startup probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/) — probe methods, gating, timing, thresholds, and consequences.
- **[S2]** [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) — kubelet, restart policy, container state, conditions, and readiness gates.
- **[S3]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — selector-based access to changing Pods.
- **[S4]** [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) — readiness, serving, termination, and `publishNotReadyAddresses` behavior.
- **[S5]** [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) — qualified Service names and namespace context. The local-hostname collision was observed in this lab.
- **[S6]** [Probe concepts](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/) and [Pod API](https://kubernetes.io/docs/reference/kubernetes-api/workload-resources/pod-v1/) — probe contracts and configuration field rules.

**Next:** [Pod networking](lessons/0013-pod-networking.html) — understand Pod IPs, communication, and the network model; then [Services and EndpointSlices](lessons/0014-services-endpointslices.html) build the stable access path in detail.


### Mechanism snapshots

1. **Startup probe — Wait for startup:** startup not yet successful. When configured, startup probing gates the other probes until it succeeds; repeated failure can restart the container.
2. **Readiness probe — Fail readiness:** Ready True → False. A running process can become ineligible for ordinary Service traffic without being restarted.
3. **Endpoint consumer — Propagate eligibility:** Endpoint ready=false. Consumers learn asynchronously. Existing connections and special Service settings require separate reasoning.
4. **Liveness probe — Fail liveness:** Failure threshold reached → restart. Use a condition for which restart is useful. Restarting every instance for a shared dependency outage can amplify failure.

[Open this lesson with interactive controls](lessons/0012-probes-readiness.html).


<a id="lesson-13"></a>

# 13 · Pod networking: one Pod IP and shared network space

**Problem → address model → implementation boundaries** · About 30 minutes

[Previous: probes and readiness](lessons/0012-probes-readiness.html) · [Learning journey](index.html) · [Next: Services and EndpointSlices](lessons/0014-services-endpointslices.html)

Canvas frame **13 · Pod networking — one Pod IP, shared network**

**Analogy:** A Pod network is like a shared room with one address and one set of numbered doors.

**Where it breaks:** Real packet paths depend on the cluster network implementation and policy.

**Web thread:** The `web` Pod gets its own address; containers in it share localhost and port space. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: everyone wants port 8080

If every application shares a host's address and listening ports, teams must coordinate port assignments and track where each instance runs. Moving an instance can change how clients reach it. Two applications that both expect port 8080 become a placement problem.

For ordinary Pods, Kubernetes supplies a different model: **each Pod gets its own cluster-wide IP address and network namespace**. Containers in that Pod share its network namespace, including IP and port space, and can communicate through `localhost`. Separate Pods can use the same listening port on their separate addresses. [S1]

## The visual model

![Pod networking: containers in one ordinary Pod share localhost and port space; separate Pods have separate IPs, and the network implementation connects them across Nodes.](diagrams/13-pod-networking.png)

[Full-size diagram](diagrams/13-pod-networking.png) · [Vector SVG](diagrams/13-pod-networking.svg) · [Editable frame](diagrams/13-pod-networking.excalidraw)

The two-Node drawing explains the model. Its addresses are illustrative. Our current lab has one Node, so its checks establish local Pod-to-Pod connectivity, not cross-node routing or failure tolerance. The drawing uses IPv4; dual-stack clusters can assign a Pod both an IPv4 and an IPv6 address. [S1]

## 2 · Three communication boundaries

| Boundary | Destination | Consequence |
| --- | --- | --- |
| Between containers in one ordinary Pod | `localhost:port` | Shared port space: two processes cannot independently bind the same address/port combination |
| Between different Pods | Destination Pod IP and port | `localhost` in the client Pod does not mean another Pod |
| From outside the cluster | A deliberately reachable entry point | A Pod IP alone is not a public access contract |

The standard Pod network connects Pods on the same or different Nodes without requiring clients to use application-level proxies or Pod-to-Pod address translation, subject to intentional segmentation such as NetworkPolicy. A Pod with `hostNetwork: true` uses the Node's network namespace and IP, so its listening ports can conflict with other programs on that Node. The diagram covers ordinary Linux Pod networking. [S1]

An IP address establishes an addressing model. It does not authenticate a caller, allocate a Service, publish DNS externally, or guarantee a healthy listener.

## 3 · Architecture fit: setup and packets are separate

Kubernetes declares Pod intent through the API. Kubelet and the container runtime prepare execution on a Node. The runtime's networking integration sets up the Pod network namespace and connectivity; on Linux, runtimes commonly use **CNI**, the Container Network Interface, to interact with the network implementation. The CNI network plugin typically obtains a Pod IP through its IP address management (**IPAM**) component during setup. [S1, S2]

After setup, application packets follow the implemented network path. They do not travel through kube-apiserver merely because the Pods were created through Kubernetes. Routes, overlays, encapsulation, interfaces, and policy enforcement vary by implementation. CNI is an integration interface; it is not a promise that one particular daemon proxies every packet. [S1, S2]

Our local stack remains:

```text
Mac → Podman Linux VM → kind node container
                         ├─ kubelet + containerd
                         ├─ Pod network implementation
                         └─ ordinary Pods with their own IPs
```

Inspect the implementation before borrowing debugging commands from another cluster. A route/MTU issue, a failed application listener, and a NetworkPolicy drop require different evidence.

## 4 · Lab: address a backend Pod directly

Prerequisite: the local cluster from [Lesson 07](lessons/0007-local-cluster-kubectl.html). From the repository root, source the helper in each terminal; it supplies the lab's dedicated kubeconfig and context:

```bash
source labs/13-19-connectivity/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/web.yaml" -f "$COURSE_LAB/clients.yaml"
k -n connectivity-lab rollout status deployment/web --timeout=120s
k -n connectivity-lab wait --for=condition=Ready pod/client-allowed --timeout=120s
k -n connectivity-lab get pods -o wide
```

The `web` Deployment has two replicas. Its application listens on port 8080. The client is a separate Pod with a small command-line environment.

```bash
LAB_POD="$(course_ready_pod net-web)"
LAB_POD_IP="$(k -n connectivity-lab get pod "$LAB_POD" -o jsonpath='{.status.podIP}')"
k -n connectivity-lab exec client-allowed -- wget -qO- -T 3 "http://$LAB_POD_IP:8080/hostname"
```

This IPv4 lab request should return the selected backend Pod's hostname. It bypasses the Service VIP and cluster DNS. We isolate the Pod network plus the application's listener rather than combining every networking mechanism in the first check. IPv6 literal URLs need brackets around the address.

Inspect the Node column. Both backend replicas currently share the same Node. Their IPs are distinct. In a multi-node cluster, a suitable network implementation must also supply the cross-node path described in the model. [S1]

The manifest's `containerPort` documents the container's intended port. The application still has to bind a socket. That field alone does not publish the port on your Mac.

## 5 · Tradeoffs and what solves the next problem

| Benefit | Remaining difficulty | Related concept |
| --- | --- | --- |
| Each Pod can use familiar ports | Replaced Pods can have different addresses | **Services and EndpointSlices** maintain an access abstraction and backend discovery |
| Direct cluster connectivity | Reachability may be broader than intended | **NetworkPolicy**, with an enforcing implementation; application authentication remains separate |
| Implementation flexibility | MTU, routes, overlays, IPAM, and observability differ | Network implementation documentation and layer-specific diagnostics |
| Pod-local communication is simple | Containers share port conflicts and execution placement | Separate Pods and a network contract when independent lifecycles are needed |
| Private cluster addresses | Laptop/public reachability still needs an exposure design | Port forwarding for a local experiment; Services and edge routing for other access models |

Use direct Pod IPs when diagnosing a specific endpoint or implementing a system that deliberately manages endpoint discovery. Ordinary application clients usually benefit from a stable Service name. Hard-coding a discovered IP creates another lifecycle responsibility.

Ask which connectivity guarantees your implementation provides, which failure domains were tested, and which access controls apply. A successful same-node HTTP request is useful evidence with a narrow scope.

## 6 · Predict before checking

1. Can two separate Pods both listen on 8080?
2. Can two containers in one ordinary Pod both bind the same IP:8080?
3. Does a Pod-to-Pod request go through kube-apiserver?
4. Does a successful request to a Pod IP prove cluster DNS works?

<details>
<summary>Check your reasoning</summary>

1. Yes, on their separate addresses.
2. No, not as independent listeners. They share one network namespace and port space, so binding the same address and port normally conflicts.
3. No. API coordination and application packet transport are separate paths.
4. No. This test deliberately used an address directly.

</details>

## Expected result

The direct HTTP request returns the selected backend Pod's hostname. The Pods run on the single kind Node, so this does not verify cross-node networking or public Pod reachability. [Recorded checks](labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Services, load balancing, and networking](https://kubernetes.io/docs/concepts/services-networking/) — Pod network model, shared namespace, transport, service and implementation boundaries.
- **[S2]** [Cluster networking](https://kubernetes.io/docs/concepts/cluster-administration/networking/) — address ranges, runtime networking, CNI, and implementation choices.
- **[S3]** [Pods](https://kubernetes.io/docs/concepts/workloads/pods/) — shared execution and networking unit.

**Next:** [Services and EndpointSlices](lessons/0014-services-endpointslices.html) — keep an access point stable while backend Pod identities change.


### Mechanism snapshots

1. **Container A — Use localhost:** A → localhost:8080. Containers in one Pod share a network namespace and address/port space.
2. **Pod network — Assign a Pod address:** Pod P = 10.244.0.5. The address identifies this Pod network endpoint, not a permanent application identity.
3. **Node network — Cross a Node boundary:** Packet forwarding by network implementation. CNI-compatible setup and Node networking make communication possible; the API server is not on every application packet path.
4. **Remote Pod — Reach remote execution:** P → Q:8080. Reachability depends on routes, policy and listening processes. A replacement Pod can get a different IP.

[Open this lesson with interactive controls](lessons/0013-pod-networking.html).


<a id="lesson-14"></a>

# 14 · Services and EndpointSlices: stable entry, changing backends

**Problem → access contract → backend discovery and forwarding** · About 35 minutes

[Previous: Pod networking](lessons/0013-pod-networking.html) · [Learning journey](index.html) · [Next: DNS](lessons/0015-dns.html)

Canvas frame **14 · Services & EndpointSlices — stable entry, changing backends**

**Analogy:** A Service is like a reception number that stays useful while staff members change.

**Where it breaks:** Kubernetes forwarding and endpoint selection are implemented by cluster networking, not a receptionist answering each request.

**Web thread:** Keep one stable entry for the changing `web` Pod set. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: the address we discovered can disappear

Direct Pod requests work. Then a ReplicaSet replaces a Pod, and clients holding its old IP become stale. Maintaining a central list by hand moves workload lifecycle complexity into every client.

A **Service** declares an access abstraction for a workload. For an ordinary selector-based Service, controllers maintain **EndpointSlices** describing its backend endpoints. A service-proxy implementation watches the relevant API records and configures forwarding. A client can keep using the Service while backend membership changes. [S1, S2, S3]

## The visual model

![Service and EndpointSlice diagram: API records describe a virtual IP and discovered backends; a separate Node data plane forwards client traffic to eligible Pod endpoints.](diagrams/14-services-endpointslices.png)

[Full-size diagram](diagrams/14-services-endpointslices.png) · [Vector SVG](diagrams/14-services-endpointslices.svg) · [Editable frame](diagrams/14-services-endpointslices.excalidraw)

The top half describes control records and discovery. The bottom half describes application traffic. The Service object is not itself a running proxy process, and packets do not make a per-request trip through the API server.

## 2 · Read one Service as an access contract

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
  namespace: connectivity-lab
spec:
  selector:
    app: net-web
  ports:
    - name: http
      port: 80
      targetPort: http
```

`ClusterIP` is the default type. The API allocates the ordinary Service a virtual cluster address. Clients use **Service port 80**. `targetPort: http` resolves the named port on matching Pods; our template names its container port 8080 `http`. The ports do not need to be numerically equal. The server still must listen on the actual target port. [S1]

The selector matches Pods in the Service's namespace. It does not mean the Service owns those Pods. A selector-free Service is also possible, with endpoints supplied through other mechanisms; that is an explicit integration choice rather than automatic Pod selection. [S1]

The virtual address is stable for the Service object's lifetime. Deleting and recreating a Service is not a promise to retain the same address indefinitely. A meaningful DNS name is the next layer of the client contract.

## 3 · EndpointSlices describe the current backends

The EndpointSlice controller maintains slices for a selector-based Service. Slices carry addresses, ports, address-family information, and endpoint conditions. A Service can have multiple slices. Consumers must discover the relevant set rather than assuming that one slice contains every backend. [S2]

| Condition | Why it matters |
| --- | --- |
| `ready` | Ordinary eligibility signal for traffic consumers |
| `serving` | Readiness-related information that can remain useful during termination |
| `terminating` | Whether the endpoint is terminating |

Termination and `publishNotReadyAddresses` affect the exact rules. The ordinary path used here excludes unready backends. Readiness is an asynchronously propagated observation; existing connections and draining need their own handling. [S2]

EndpointSlices are the modern API for this purpose. The older Endpoints API is deprecated; avoid building a new mental model that assumes one legacy Endpoints object is the complete scalable source of backend state. [S1, S2]

## 4 · Architecture fit: who forwards?

Kubernetes supplies **kube-proxy** as one Service implementation. Some network implementations provide an alternative integrated data plane. The implementation watches Service and EndpointSlice information, then programs the operating system or other forwarding infrastructure. Its behavior and troubleshooting tools depend on the mode and implementation. [S3]

Do not infer that kube-proxy is a user-space HTTP reverse proxy handling every request, or that every cluster uses one specific iptables/eBPF mechanism. The portable contract is the Service behavior; the implementation explains how the cluster realizes it.

## 5 · Lab: replace one backend and keep the Service

Prepare the shared lab from [Lesson 13](lessons/0013-pod-networking.html), then inspect:

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k -n connectivity-lab rollout status deployment/web --timeout=120s
k -n connectivity-lab wait --for=condition=Ready pod/client-allowed --timeout=120s
k -n connectivity-lab get service web web-headless
k -n connectivity-lab get endpointslices -l kubernetes.io/service-name=web -o yaml
k -n connectivity-lab get pods -l app=net-web -o custom-columns=NAME:.metadata.name,UID:.metadata.uid,IP:.status.podIP
```

Request the virtual IP directly, without DNS:

```bash
LAB_SERVICE_IP="$(k -n connectivity-lab get service/web -o jsonpath='{.spec.clusterIP}')"
k -n connectivity-lab exec client-allowed -- wget -qO- -T 3 "http://$LAB_SERVICE_IP/hostname"
```

Capture one managed Pod name and replace it:

```bash
LAB_POD="$(course_ready_pod net-web)"
OLD_UID="$(k -n connectivity-lab get pod "$LAB_POD" -o jsonpath='{.metadata.uid}')"
printf 'Deleting %s (UID %s)\n' "$LAB_POD" "$OLD_UID"
k -n connectivity-lab delete pod "$LAB_POD"
k -n connectivity-lab rollout status deployment/web --timeout=120s
k -n connectivity-lab get pods -l app=net-web -o custom-columns=NAME:.metadata.name,UID:.metadata.uid,IP:.status.podIP
k -n connectivity-lab get endpointslices -l kubernetes.io/service-name=web -o yaml
```

Compare the post-replacement list with the initial list to identify the new Pod by name and check that its UID differs from the saved `OLD_UID`. Record its IP, then re-read the EndpointSlices until that IP appears with `ready: true`; rollout status does not wait for slice convergence. Do not rely on the IP changing, since an address can be reused. Repeat the HTTP request after the slice reflects the ready backend. A few repeated requests are not a statistical proof of fair load distribution; connection reuse, affinity, traffic policies, and implementation choices matter.

## 6 · Choose the access model

| Service form | What it provides | What remains |
| --- | --- | --- |
| ClusterIP | Internal virtual IP | Suitable cluster reachability and backend readiness |
| NodePort | A port exposed on Nodes in addition to ordinary Service behavior | Node reachability, firewalls, and exposure design |
| LoadBalancer | Requests an external load-balancer integration | A supporting implementation/environment, provisioning, cost, and policy |
| Headless, `clusterIP: None` | No ordinary Service VIP; discovery exposes endpoints | Client-side endpoint selection and lifecycle handling |
| ExternalName | DNS alias to another name | DNS/client semantics; it does not create a data-plane proxy |

`LoadBalancer` on a local cluster does not imply that a cloud provider will magically allocate a public address. Gateway API and Ingress provide richer external routing with their own implementation requirements. [S1]

## 7 · Tradeoffs and prediction

Stable access introduces another layer to diagnose. A correct Pod IP request but failing Service IP request narrows attention to Service selection, ports, readiness, and the Service implementation. A successful Service IP request but failing name lookup narrows a different boundary: DNS.

Ask whether an application needs ordinary connection distribution or explicit endpoint identity. Use a headless design when clients deliberately understand endpoint discovery; it transfers responsibility rather than eliminating it.

Predict:

1. Does Service port 80 force the container to bind port 80?
2. Does Service selection make it the Pod's owner?
3. Is an allocated ClusterIP proof that ready endpoints exist?
4. Does replacing a backend Pod require replacing the Service?

<details>
<summary>Check your reasoning</summary>

1. No. The target port maps to the backend's listener.
2. No.
3. No. Inspect EndpointSlices, readiness, and actual transport.
4. No. Updating backend discovery is the point of the abstraction.

</details>

## Expected result

The Service IP remains stable while the replacement Pod receives a new UID and the EndpointSlices converge to the ready backend set. [Recorded checks](labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — selectors, ports, Service forms, and legacy Endpoints deprecation.
- **[S2]** [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) — endpoint state, discovery, and conditions.
- **[S3]** [Virtual IPs and Service proxies](https://kubernetes.io/docs/reference/networking/virtual-ips/) and [networking model](https://kubernetes.io/docs/concepts/services-networking/) — implementation and forwarding boundary.

**Next:** [DNS](lessons/0015-dns.html) — resolve an application name, then establish the separate network connection.


### Mechanism snapshots

1. **Service selector — Select application Pods:** selector app=web. The selector connects a Service to matching Pods, independently of Deployment ownership.
2. **EndpointSlice — Publish endpoint conditions:** A ready; B not ready. EndpointSlices describe addresses and conditions; readiness is one input to backend eligibility.
3. **Service entry — Keep a stable entry:** web ClusterIP:80 → targetPort 8080. An installed forwarding implementation realizes Service behavior; the Service object itself is not a proxy process.
4. **Backend Pod — Replace a backend:** Delete A; add C with new IP. Discovery and forwarding converge asynchronously. A stable entry does not preserve an existing connection to a lost backend.

[Open this lesson with interactive controls](lessons/0014-services-endpointslices.html).


<a id="lesson-15"></a>

# 15 · DNS: names to network targets

**Problem → discovery → separate lookup from transport** · About 30 minutes

[Previous: Services and EndpointSlices](lessons/0014-services-endpointslices.html) · [Learning journey](index.html) · [Next: external traffic](lessons/0016-gateway-ingress.html)

Canvas frame **15 · DNS — names to network targets**

**Analogy:** DNS is like a phone book that resolves a name to an address.

**Where it breaks:** Looking up a number does not place or complete the call.

**Web thread:** Resolve `web` by name, then diagnose its network and application path separately. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: clients need a meaningful target

A Service gives `web` a stable virtual IP for its lifetime, but distributing that numeric address through every application's configuration is inconvenient. For headless workloads, the endpoint set itself changes.

Cluster DNS publishes records based on Kubernetes resources. A client can ask for a Service by name, receive the appropriate answer, and then connect using the network. **DNS resolution and application traffic are separate exchanges.** [S1, S2]

## The visual model

![DNS diagram: a Pod resolver queries cluster DNS, which observes resource records; the client then connects separately to the returned Service or endpoint addresses.](diagrams/15-dns.png)

[Full-size diagram](diagrams/15-dns.png) · [Vector SVG](diagrams/15-dns.svg) · [Editable frame](diagrams/15-dns.excalidraw)

The DNS server does not become the HTTP proxy after returning an address. A successful answer can coexist with an unreachable port or an unhealthy application.

## 2 · Name, scope, and record type

An ordinary Service name has the form:

```text
web.connectivity-lab.svc.<cluster-domain>
```

`cluster.local` is a common cluster domain and the one configured in this kind lab. The suffix is configuration, not a universal requirement. Pod resolver search rules allow shorter names; the caller's namespace affects how a short Service name is expanded. Use namespace-qualified names when referring to another namespace. [S1]

| Resource or question | Typical DNS answer |
| --- | --- |
| Ordinary Service A/AAAA | Its Service address for the relevant address family |
| Headless Service with selected Pods | Endpoint addresses, with documented readiness/publication behavior |
| Named Service port SRV | Port and target information for that named port/protocol |
| ExternalName Service | A CNAME alias to the configured external name |

Dual-stack configuration affects A and AAAA answers. `ExternalName` is DNS indirection; it does not create a proxy, and HTTP host headers or TLS names may still need deliberate configuration. [S1, S2]

For a headless Service, the client receives endpoint identity more directly and becomes responsible for using the returned set appropriately. Publishing unready addresses changes the ordinary readiness assumptions; inspect the Service contract rather than treating every record as a healthy endpoint guarantee.

## 3 · Architecture fit

Kubelet configures a Pod's DNS settings according to its DNS policy and cluster configuration. A common cluster DNS implementation is **CoreDNS**. It observes Kubernetes resource information and answers the relevant queries. Pod resolver behavior also depends on the application/runtime and its local resolver configuration. [S1, S3]

For ordinary `ClusterFirst` behavior, names outside the cluster domain can be forwarded through the DNS infrastructure according to configuration. Host-network Pods and custom DNS policies introduce additional cases. Inspect `/etc/resolv.conf` and the actual client, rather than assuming every lookup follows the same search sequence. [S1]

Distinguish DNS availability, answer freshness, address reachability, listener behavior, and application success. They have different owners and failure signals.

## 4 · Lab: normal Service versus headless answers

Use the prepared networking lab:

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k -n connectivity-lab exec client-allowed -- cat /etc/resolv.conf
k -n connectivity-lab get service web web-headless
k -n connectivity-lab get endpointslices -l kubernetes.io/service-name=web-headless -o yaml
```

Ask deterministic A-record questions using this lab's configured domain and a trailing dot:

```bash
k -n connectivity-lab exec client-allowed -- nslookup -type=A web.connectivity-lab.svc.cluster.local.
k -n connectivity-lab exec client-allowed -- nslookup -type=A web-headless.connectivity-lab.svc.cluster.local.
```

The first answer contains the ordinary Service IP. The second contains the ready backend Pod IPs. Those are different access models even though both resources are Services.

In `/etc/resolv.conf`, `search` lists suffixes the resolver may try for a relative name. With this lab's `ndots:5` setting, a name with fewer than five dots is tried with search suffixes before an absolute lookup; a trailing dot marks it absolute and skips those suffixes.

Now make an application request from another namespace:

```bash
k -n connectivity-peer wait --for=condition=Ready pod/client-peer --timeout=120s
k -n connectivity-peer exec client-peer -- wget -qO- -T 3 http://web.connectivity-lab.svc/hostname
```

The qualified name identifies the target namespace. This demonstrates discovery and HTTP reachability; it does not mean namespaces enforce authorization or traffic isolation.

<details>
<summary>Optional: BusyBox lookup output and exit status</summary>

Try the short query:

```bash
k -n connectivity-lab exec client-allowed -- nslookup -type=A web
```

In this BusyBox environment, the query prints the correct `web.connectivity-lab.svc.cluster.local` answer **and** NXDOMAIN responses for other search-suffix candidates, then returns exit status 1. This is client/tool behavior, not evidence that the correct Service record is missing. Compare the explicit fully qualified query and an actual request when diagnosing the result.

</details>

The earlier probe lab also showed that a Pod's own short hostname can be found through its local host entries before an identically named Service. Qualified names help make the intended target clear. [S1; observed lab behavior]

## 5 · Debug one layer at a time

| Observation | Next evidence |
| --- | --- |
| Fully qualified lookup fails | Pod DNS policy/configuration, DNS Service and endpoints, DNS Pods/logs, and relevant egress policy |
| Normal Service resolves to the expected VIP, but HTTP fails | Service ports, EndpointSlices, readiness, data plane, NetworkPolicy, and application listener |
| Direct Pod IP works but Service IP fails | Selection, backend port mapping, Service forwarding |
| Headless lookup returns an old set in a client | DNS TTL, client caching, readiness/publication state, and retry/re-resolution behavior |
| A public hostname fails from outside | External DNS and edge exposure; internal Service DNS does not publish a public record |

DNS egress policy must consider the actual resolver path, including UDP/TCP and any NodeLocal DNS design. Allowing arbitrary traffic to port 53 is not a complete universal policy template. [S3]

## 6 · Tradeoffs and prediction

DNS removes hard-coded addresses, while introducing caching and resolver dependencies. Ordinary Service DNS keeps the client behind a virtual access point; headless discovery asks the client to handle endpoint changes. Use the model that matches the client's capabilities.

Predict:

1. Does a successful lookup prove the destination application accepts HTTP?
2. Does headless Service DNS normally return an ordinary ClusterIP?
3. Will the short name `web` always select a Service in another namespace?
4. Does ExternalName allocate a forwarding proxy?

<details>
<summary>Check your reasoning</summary>

1. No. It proves an address-discovery observation.
2. No. It exposes endpoint addresses under its documented conditions.
3. No. Namespace and resolver context matter.
4. No. It supplies a DNS alias.

</details>

## Expected result

The normal Service's A answer contains its ClusterIP, the headless answer contains ready backend Pod addresses, and the qualified cross-namespace request reaches the application. [Recorded checks](labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) — name forms, search behavior, record types, policies, and configuration.
- **[S2]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — headless and ExternalName semantics.
- **[S3]** [Debugging DNS resolution](https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/) — resolver, DNS components, and diagnostic steps.

**Next:** [external traffic with Gateway API and Ingress](lessons/0016-gateway-ingress.html) — give external clients a reachable, controller-managed entry point.


### Mechanism snapshots

1. **Client resolver — Expand a short name:** web → web.apps.svc.cluster.local. Search configuration and the caller namespace influence short-name interpretation.
2. **Cluster DNS — Resolve a normal Service:** DNS returns Service ClusterIP. A normal Service name usually resolves to its stable entry, whereas a headless Service can return endpoint addresses.
3. **Resolved address — Cache an answer:** Client holds an answer until cache policy expires. DNS is name resolution; it does not measure application success or forward every request.
4. **Application path — Open a connection:** TCP to resolved IP and port. A successful lookup can coexist with a wrong targetPort, a blocked connection or a failing application.

[Open this lesson with interactive controls](lessons/0015-dns.html).


<a id="lesson-16"></a>

# 16 · External traffic with Gateway API and Ingress

**Problem → declarations → controller-managed traffic entry** · About 40 minutes

[Previous: DNS](lessons/0015-dns.html) · [Learning journey](index.html) · [Next: NetworkPolicy](lessons/0017-networkpolicy.html)

Canvas frame **16 · External traffic — Gateway API & Ingress**

**Analogy:** A Gateway is like a building entrance with a route plan interpreted by facilities staff.

**Where it breaks:** API declarations do not themselves create a listener or data plane.

**Web thread:** The `web` route needs both recorded intent and a working controller-managed entry point. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: internal discovery is not external access

Our clients inside Kubernetes can resolve and reach `web`. An outside browser still needs a reachable address, a listener, and a rule mapping its hostname/path to the application. HTTPS also needs an appropriate certificate and termination design.

Port forwarding is useful for a temporary experiment, but depends on the local client process. A Service of type LoadBalancer can request an implementation-provided external entry point. For richer routing, **Gateway API** and **Ingress** declare how an installed controller should configure traffic-handling infrastructure. [S1, S2]

The Kubernetes project recommends Gateway API for new routing designs. Ingress remains a stable API with stability guarantees, but its feature set is frozen. That does not make every Ingress installation stop working; it means new API capabilities develop elsewhere. [S1]

## The visual model

![External traffic diagram: GatewayClass, Gateway, and HTTPRoute references are compared with IngressClass and Ingress; a separate controller-managed proxy or load balancer carries actual traffic to backends.](diagrams/16-gateway-ingress.png)

[Full-size diagram](diagrams/16-gateway-ingress.png) · [Vector SVG](diagrams/16-gateway-ingress.svg) · [Editable frame](diagrams/16-gateway-ingress.excalidraw)

The upper arrows are object references. Requests do not traverse a GatewayClass object, then a Gateway object, then a Route object as if these were three network appliances. Controllers interpret those declarations and program a data plane.

## 2 · Three layers to keep separate

| Layer | Example | What it establishes |
| --- | --- | --- |
| API schema and declarations | Gateway API resource definitions; Gateway, HTTPRoute, Ingress | What can be requested and recorded |
| Controller | A compatible installed implementation | Reconciliation, status reporting, and infrastructure configuration |
| Data plane | Actual proxy, load balancer, listener, or provider infrastructure | Receives connections and forwards application traffic |

Installing resource definitions alone does not create a functioning Gateway data plane. An accepted Ingress object alone does not implement its routing rule. The environment must supply the appropriate controller and reachable infrastructure. [S1, S3, S4]

Ingress (`networking.k8s.io/v1`) is built into Kubernetes. Gateway API kinds are custom resources defined by CRDs that must be installed separately; a compatible controller and data plane are separate requirements. [S1, S2, S3]

## 3 · Gateway API separates responsibilities

| Resource | Scope | Responsibility |
| --- | --- | --- |
| **GatewayClass** | Cluster | Identifies a class of Gateways associated with an implementation/controller contract |
| **Gateway** | Namespaced | Requests listeners and traffic-handling infrastructure under a class; defines Route attachment constraints |
| **HTTPRoute** | Namespaced | Defines HTTP hostname/match/routing behavior and backend references |

These boundaries support infrastructure providers, cluster/platform operators, and application owners having different responsibilities. They do not by themselves configure your RBAC ownership model. [S3]

A Gateway listener and HTTPRoute connect the pieces. This listener excerpt matches the Route below; `example` is a placeholder, so do not apply it as-is:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: web-edge
  namespace: connectivity-lab
spec:
  gatewayClassName: example
  listeners:
    - name: http
      protocol: HTTP
      port: 80
      allowedRoutes:
        namespaces:
          from: Same
```

The HTTPRoute refers to this listener by `web-edge` and `sectionName: http`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: web
  namespace: connectivity-lab
spec:
  parentRefs:
    - name: web-edge
      sectionName: http
  hostnames: [web.example.test]
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /
      backendRefs:
        - name: web
          port: 80
```

The parent is a Gateway listener; `backendRefs.port` refers to the Service port. An implementation may forward to discovered backend endpoints without sending packets through a separate Service-IP hop. The portable intent is to route to that Service backend contract. [S3, S4]

### Attachment trust and backend trust are distinct

A listener's `allowedRoutes` controls which Routes can attach. Cross-namespace Route attachment requires the appropriate Gateway configuration. A covered cross-namespace backend reference uses a **ReferenceGrant** in the target namespace to authorize that reference. Configuring attachment does not automatically authorize a Route to reference every other namespace's backends. [S3, S5]

Keep routing permission separate from application authentication and NetworkPolicy. A permitted Route reference is not proof that a particular user's request is authorized or that the proxy-to-backend network path is allowed.

## 4 · Ingress expresses a related, older contract

An `Ingress` commonly specifies HTTP/HTTPS host and path rules pointing to Services. `ingressClassName` references an `IngressClass`, whose controller contract identifies an implementation. Implementations also use configuration and annotations that may not be portable. [S1]

```text
IngressClass → implementation
Ingress host/path/TLS intent → controller reconciliation
external client → real entry point → application backend
```

Ingress is not a universal arbitrary TCP/UDP routing API. Other Service exposure mechanisms and supported Gateway Route types address other requirements. Check the selected implementation and conformance/support level for the protocols and features you need. [S1, S3]

## 5 · Lab: check prerequisites, not external routing

This local lab checks API prerequisites and Ingress schema validation only; it does not test a working external route. It provides [Gateway templates](labs/13-19-connectivity/gateway-example.yaml) and an [Ingress example](labs/13-19-connectivity/ingress-example.yaml). Their `example` class/controller names are placeholders. A real platform should supply the appropriate class and implementation settings.

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k api-resources --api-group=gateway.networking.k8s.io
k get ingressclasses
k apply --dry-run=server -f "$COURSE_LAB/ingress-example.yaml"
```

In the checked local cluster, Gateway API resources were absent. The Ingress passed server-side dry-run validation, but that test did not install a controller, allocate an external address, configure DNS, or send a request. No external routing success is claimed.

### On a controller-equipped environment

Use the chosen implementation's official installation and compatibility guidance, starting from the [Gateway API getting-started guide](https://gateway-api.sigs.k8s.io/guides/getting-started/). Then:

1. Identify the provided GatewayClass and supported features; adapt the example to that class.
2. Create the intended Gateway/listener and attach the HTTPRoute under its allowed attachment rules.
3. Inspect resource status, observed generations, listener conditions, and Route parent conditions. `Accepted`, `Programmed`, and `ResolvedRefs` answer different questions where defined.
4. Verify the provisioned reachable address and the backend Service's ready EndpointSlices.
5. Send a request with the intended hostname/path. For HTTP testing against a known address, an example form is `curl -H 'Host: web.example.test' http://ADDRESS/hostname`.
6. For HTTPS, use the intended hostname, trust chain, TLS configuration, and client behavior; also establish the external DNS record or an explicit test-time name override. [S3, S4, S5]

This is a validation sequence, not a command that assumes an arbitrary laptop already has a provider load balancer. Existing HTTP readiness from inside the cluster remains useful backend evidence, but is not a complete external test.

## 6 · Tradeoffs and design choices

| Choice | Benefit | Cost or remaining problem |
| --- | --- | --- |
| Port forwarding | Fast local debugging | Temporary client process and selected endpoint |
| LoadBalancer Service | Simple transport exposure with an implementation | Provisioning, address allocation, provider behavior, cost |
| Ingress | Established HTTP routing ecosystem | Frozen API; implementation-specific extensions and operational lifecycle |
| Gateway API | Richer contracts, role separation, attachment model | Additional resource types, controller compatibility, feature support, and ownership decisions |
| Shared edge infrastructure | Central operational control and reuse | Blast radius, noisy neighbors, delegation, TLS ownership, and routing conflicts |

An edge entry point does not finish the security design. Consider external DNS, certificate issuance and renewal, network policy, source-address handling, authentication, authorization, rate control, and backend protocol expectations at their appropriate layers.

Evaluate both API portability and operational portability. A portable Route manifest can still rely on implementation-specific capacity, address, TLS, or observability behavior.

## 7 · Predict before checking

1. Does creating Gateway API resource definitions create a public listener?
2. Does a valid Ingress imply its controller is installed?
3. Does `allowedRoutes` automatically authorize every cross-namespace backend reference?
4. Does a successful internal Service request prove HTTPS works from an external client?

<details>
<summary>Check your reasoning</summary>

1. No. Definitions, controllers, and data planes are separate layers.
2. No.
3. No. Attachment and covered backend-reference trust use different mechanisms.
4. No. The entry point, routing, DNS, and TLS still need evidence.

</details>

## Expected result

Gateway API discovery shows whether its CRDs are installed; the Ingress example can be checked against the built-in schema with server-side dry run. Neither check demonstrates external routing. [Recorded checks](labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) and [Ingress controllers](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/) — routing, implementation requirements, and frozen API status.
- **[S2]** [Kubernetes Gateway API overview](https://kubernetes.io/docs/concepts/services-networking/gateway/) — API roles and traffic entry concepts.
- **[S3]** [Gateway API resource model](https://gateway-api.sigs.k8s.io/docs/concepts/api-overview/) — classes, Gateways, Routes, attachment, and roles.
- **[S4]** [HTTP routing](https://gateway-api.sigs.k8s.io/guides/http-routing/) and [cross-namespace routing](https://gateway-api.sigs.k8s.io/guides/multiple-ns/) — concrete object relationships and delegation.
- **[S5]** [Gateway API specification](https://gateway-api.sigs.k8s.io/references/spec/) — status conditions, ReferenceGrant, and resource field contracts.

**Next:** [NetworkPolicy](lessons/0017-networkpolicy.html) — control permitted Pod connections independently of whether a route has been declared.


### Mechanism snapshots

1. **Route intent — Declare an HTTP route:** Host shop.example; path /web. The API describes intended routing and references; this declaration alone opens no external port.
2. **Gateway controller — Reconcile implementation:** Controller accepts and programs route. The relevant CRDs, controller, permissions and attachment rules must exist.
3. **Data plane — Receive external traffic:** Listener forwards eligible requests. A reachable load balancer or proxy implements the data path; inspect addresses and conditions.
4. **Application Service — Reach the application:** Service web → ready backends. Gateway or Ingress routing still depends on backend discovery, policy and application readiness.

[Open this lesson with interactive controls](lessons/0016-gateway-ingress.html).


<a id="lesson-17"></a>

# 17 · NetworkPolicy: select, isolate, and allow

**Problem → directional isolation → allowed connections** · About 40 minutes

[Previous: external traffic](lessons/0016-gateway-ingress.html) · [Learning journey](index.html) · [Next: ConfigMaps](lessons/0018-configmaps.html)

Canvas frame **17 · NetworkPolicy — select, isolate, allow**

**Analogy:** NetworkPolicy is like a directional guest list at a venue.

**Where it breaks:** Policy only has effect when the network implementation enforces it, and selectors define the covered endpoints.

**Web thread:** Decide which clients may reach the `web` Pods; an allowed label match is not authentication. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: reachable does not mean intended

The application now has useful network access. That does not imply every Pod should connect to it. Namespace organization, DNS names, and Service selectors describe scope and discovery; they do not automatically enforce the intended traffic boundaries.

**NetworkPolicy** expresses IP/port-level traffic rules for selected Pods. An implementation that supports NetworkPolicy must enforce those rules. Merely storing the API object is not proof that filtering occurs. [S1, S2]

## The visual model

![NetworkPolicy: destination Pods are selected, one ingress rule requires a matching namespace and Pod label, and three example clients have different allowed outcomes.](diagrams/17-networkpolicy.png)

[Full-size diagram](diagrams/17-networkpolicy.png) · [Vector SVG](diagrams/17-networkpolicy.svg) · [Editable frame](diagrams/17-networkpolicy.excalidraw)

This is a rule-evaluation model. A connection does not travel through the NetworkPolicy API object. The network data plane implements the consequence.

## 2 · First select Pods and a direction

A policy is namespaced. Its top-level `podSelector` selects the Pods to which that policy applies in that namespace. `policyTypes` specifies **Ingress**, **Egress**, or both. These directions are evaluated independently. [S1]

For the standard model, a Pod starts non-isolated in a direction until a policy selects it for that direction. Once isolated, only the traffic allowed by the applicable rules is permitted, subject to documented exceptions such as node traffic.

For a new Pod-to-Pod connection, reason about both sides:

```text
source egress permits it
        AND
destination ingress permits it
```

If a side is non-isolated in that direction, NetworkPolicy does not restrict it there. Reply traffic for an allowed connection is implicitly allowed. [S1]

## 3 · Allow rules combine as a union

Policies are additive. Another selecting policy can add allowed traffic. There is no rule-order priority or ordinary native “this deny overrides every allow” action in this API. [S1]

Our [deny example](labs/13-19-connectivity/deny-web-ingress.yaml) selects `app=net-web` for ingress and gives it an empty allow list:

```yaml
spec:
  podSelector:
    matchLabels:
      app: net-web
  policyTypes: [Ingress]
  ingress: []
```

That isolates the selected backends for ingress. It does not isolate every Pod in the namespace, nor does it constrain their egress.

An empty list `ingress: []` is different from one empty rule `ingress: [{}]`. The latter allows all ingress under that rule. Read list structure carefully.

### AND inside a peer; OR between peer entries

The [allow example](labs/13-19-connectivity/allow-labeled-client.yaml) includes:

```yaml
ingress:
  - from:
      - namespaceSelector:
          matchLabels:
            kubernetes.io/metadata.name: connectivity-lab
        podSelector:
          matchLabels:
            access: allowed
    ports:
      - protocol: TCP
        port: 8080
```

One peer combines **namespace matches AND Pod label matches**. Two separate entries under `from` would describe alternatives. Within this rule, the peer requirement and port requirement must both match. A peer containing only `podSelector` selects Pods in the policy's namespace; `namespaceSelector` changes that selection scope. The built-in namespace-name label supplies a reliable name-based namespace selector. [S1]

## 4 · Lab: prove enforcement with fresh connections

Use the running network lab from [Lesson 13](lessons/0013-pod-networking.html):

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k -n connectivity-lab rollout status deployment/web --timeout=120s
k -n connectivity-lab wait --for=condition=Ready pod/client-allowed pod/client-other --timeout=120s
k -n connectivity-peer wait --for=condition=Ready pod/client-peer --timeout=120s
k delete -f "$COURSE_LAB/deny-web-ingress.yaml" \
  -f "$COURSE_LAB/allow-labeled-client.yaml" --ignore-not-found
LAB_BACKEND_POD="$(course_ready_pod net-web)"
LAB_BACKEND_IP="$(k -n connectivity-lab get pod "$LAB_BACKEND_POD" -o jsonpath='{.status.podIP}')"
k -n connectivity-lab exec client-other -- wget -qO- -T 3 "http://$LAB_BACKEND_IP:8080/hostname"
k apply -f "$COURSE_LAB/deny-web-ingress.yaml"
```

Before isolation, the request should succeed. After the implementation has processed the policy, a **new** request from `client-other` should fail on an enforcing cluster. Test direct backend IP:8080 to avoid mixing DNS resolution and Service forwarding into this first policy observation:

```bash
k -n connectivity-lab exec client-other -- wget -qO- -T 3 "http://$LAB_BACKEND_IP:8080/hostname"
```

That command is expected to fail after policy propagation on an enforcing implementation. If it succeeds, the traffic is not being denied as expected.

Add the allow rule, keeping the first policy:

```bash
k apply -f "$COURSE_LAB/allow-labeled-client.yaml"
k -n connectivity-lab exec client-allowed -- wget -qO- -T 3 "http://$LAB_BACKEND_IP:8080/hostname"
k -n connectivity-lab exec client-other -- wget -qO- -T 3 "http://$LAB_BACKEND_IP:8080/hostname"
k -n connectivity-peer exec client-peer -- wget -qO- -T 3 "http://$LAB_BACKEND_IP:8080/hostname"
```

Expected outcomes once enforced:

| Client | Namespace | Label | Result from these policies |
| --- | --- | --- | --- |
| client-allowed | connectivity-lab | access=allowed | Allowed to TCP 8080 |
| client-other | connectivity-lab | access=other | No matching allow |
| client-peer | connectivity-peer | access=allowed | No matching namespace requirement |

The first policy does not override the second policy's allow. Their permitted traffic combines.

Remove the experiment policies when finished:

```bash
k delete -f "$COURSE_LAB/deny-web-ingress.yaml" \
  -f "$COURSE_LAB/allow-labeled-client.yaml" --ignore-not-found
```

If a policy is accepted but a supposedly denied fresh connection still succeeds, investigate enforcement support, selected Pods, other allow policies, protocol/port, and propagation. Treat that as missing isolation evidence, not as success. [S1, S2]

## 5 · Architecture and operational limits

NetworkPolicy is generally implemented by the Pod network implementation. Some configurations expose the API without enforcing it. Names alone, including a familiar plugin product name, are weaker evidence than the actual installation/configuration and traffic test. [S1, S3]

Changes are not necessarily applied synchronously everywhere. There is no ordinary API condition saying exactly when every data-plane point has installed every rule. Existing connections, NAT order, host-network Pods, node traffic, and protocols outside the defined scope have documented implementation-dependent behavior or exceptions. Do not infer them from a single Pod-to-Pod test. [S1]

## 6 · Tradeoffs and alternatives

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Pod-level directional traffic boundaries | An allowed connection may carry unauthorized requests | Application authentication/authorization and, where appropriate, higher-layer policy |
| Label-based dynamic policy | Relabeling can alter who can connect | Stable metadata contracts, change review, and admission controls |
| Egress restriction | DNS, telemetry, control services, and dependencies can break | Explicit dependency design, including actual DNS resolver paths and UDP/TCP requirements |
| Standard API | Feature support, NAT interaction, host networking, and diagnostics vary | Implementation documentation and representative traffic tests |
| Network segmentation | It does not encrypt traffic or authenticate the application's user | TLS, workload identity, and application security |

Native NetworkPolicy is not a general HTTP path filter, domain-name allowlist, or substitute for RBAC. `ipBlock` expresses address ranges, not a dynamic DNS-name contract. Implementation extensions may add capabilities, but identify them as extensions rather than portable Kubernetes behavior. [S1]

Maintain a communication model, test both intended successes and intended failures, and include the dependencies that keep the platform observable during an incident.

## 7 · Predict before checking

1. Does one empty ingress allow list defeat another selecting policy's matching allow?
2. Does the combined namespace/Pod selector above mean either condition is enough?
3. Does an ingress-only policy automatically restrict DNS egress from the selected Pod?
4. Does API creation prove traffic is filtered?

<details>
<summary>Check your reasoning</summary>

1. No. Allows combine additively.
2. No. Both conditions belong to one peer and must match.
3. No. Directional isolation is separate.
4. No. Verify implementation and actual traffic.

</details>

## Expected result

On an enforcing implementation, the deny policy blocks `client-other`; the additional allow policy admits only the matching client for the selected destination and port. [Recorded checks](labs/13-19-connectivity/verification.json)

This does not certify every protocol, node path, NAT scenario, or future cluster configuration.

## Official sources

- **[S1]** [Network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) — directional isolation, additive semantics, selectors, exceptions, and implementation limits.
- **[S2]** [Declare NetworkPolicy](https://kubernetes.io/docs/tasks/administer-cluster/declare-network-policy/) — implementation prerequisite and traffic testing.
- **[S3]** [Kubernetes networking model](https://kubernetes.io/docs/concepts/services-networking/) — separation between APIs and network implementations.

**Next:** [ConfigMaps](lessons/0018-configmaps.html) — deliver environment-specific settings independently of the application image.


### Mechanism snapshots

1. **Selected destination — Select the web Pods:** An ingress policy selects app=web. Selected Pods become isolated for the specified direction; unselected Pods are a separate case.
2. **Destination ingress — Union allowed ingress:** Allow clients role=frontend on TCP 8080. Allow rules add together. A second empty policy does not cancel an existing allow.
3. **Source egress — Evaluate source egress:** Client also needs permitted outbound flow. Where both ends are isolated, the source egress and destination ingress must allow the connection.
4. **Network plugin — Enforce a new connection:** Plugin permits or drops traffic. NetworkPolicy needs an enforcing network implementation. Existing connections and nonstandard traffic need explicit tests.

[Open this lesson with interactive controls](lessons/0017-networkpolicy.html).


<a id="lesson-18"></a>

# 18 · ConfigMaps: separate configuration and plan its updates

**Problem → independent settings → delivery and adoption** · About 35 minutes

[Previous: NetworkPolicy](lessons/0017-networkpolicy.html) · [Learning journey](index.html) · [Next: Secrets](lessons/0019-secrets.html)

Canvas frame **18 · ConfigMaps — separate config, plan updates**

**Analogy:** A ConfigMap is like a shared settings board that an application may read at startup or watch for changes.

**Where it breaks:** Delivery updates do not make the application adopt new values automatically.

**Web thread:** Give `web` non-sensitive configuration separately from the image and verify how it reloads. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: one application, several environments

The same application image runs in development and production, but its database hostname, feature mode, and log settings differ. Baking those values into each image creates extra builds and makes the deployed artifact depend on its environment. Putting values directly into every workload definition duplicates configuration and couples edits to those definitions.

A **ConfigMap** stores small amounts of non-confidential configuration independently of the image and the Pods consuming it. A Pod can reference that configuration rather than embedding every value in its template. Changing configuration then becomes a separate operation, with an important consequence: **changing the stored configuration and making an application adopt it are separate events**. [S1]

## The visual model

![ConfigMap diagram: API configuration is delivered by kubelet as environment variables or projected files; file updates are eventual, existing environments remain old, and application reload is a separate responsibility.](diagrams/18-configmaps.png)

[Full-size diagram](diagrams/18-configmaps.png) · [Vector SVG](diagrams/18-configmaps.svg) · [Editable frame](diagrams/18-configmaps.excalidraw)

Follow the three boundaries: stored value → delivered value → value actually used by the application. An API update proves only the first boundary has changed.

## 2 · What the object contains

Unlike a Deployment, a ConfigMap does not organize its contents under `spec`. It has `data` for UTF-8 strings and `binaryData` for base64-encoded binary content. The keys in these two maps must not overlap. Its data cannot exceed **1 MiB**. It is not a general database, large file store, or secrecy mechanism. [S1]

Our [example](labs/13-19-connectivity/configmap.yaml) starts with:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-settings
  namespace: connectivity-lab
data:
  mode: blue
```

One key can hold a simple value; another could hold the text of a configuration file. Kubernetes delivers those bytes; the application defines their meaning and validates their syntax.

Ordinary Pod references require the ConfigMap and Pod to be in the **same namespace**. An application using the Kubernetes API directly can read another namespace if authorized, but that is a different integration with an explicit permission and availability dependency. [S1]

## 3 · Choose a consumption contract

| Method | How the application sees it | Update consequence |
| --- | --- | --- |
| `env[].valueFrom.configMapKeyRef` | A selected key becomes an environment variable | An existing process's environment does not refresh automatically |
| `envFrom[].configMapRef` | Keys populate environment variables | Same environment update limitation |
| Command/arguments | Can expand configured environment variables using Kubernetes argument expansion | Existing process arguments are not rewritten |
| ConfigMap volume | Keys appear as read-only files | Projected files eventually update; the application must reread/reload |
| Volume mounted with `subPath` | A selected path is mounted at another location | It does **not** receive ConfigMap updates |
| Application reads the API | Application fetches/watches objects | Application handles authorization, retries, updates, and adoption |

These mechanisms are documented in the ConfigMap overview and configuration task. [S1, S2]

Pod template excerpt (not a complete manifest):

```yaml
spec:
  containers:
    - name: reader
      env:
        - name: APP_MODE
          valueFrom:
            configMapKeyRef:
              name: app-settings
              key: mode
      volumeMounts:
        - name: config
          mountPath: /etc/course-config
          readOnly: true
  volumes:
    - name: config
      configMap:
        name: app-settings
```

With required references, a missing ConfigMap or key prevents the container from starting. A missing `configMapKeyRef` appears as `CreateContainerConfigError`; a missing ConfigMap volume or projected key appears as `FailedMount` in Pod events. Inspect them with `k -n connectivity-lab describe pod NAME`. [S1]

Our [reader Deployment](labs/13-19-connectivity/config-reader.yaml) deliberately consumes the same key in three ways:

```text
app-settings.data.mode
    ├─ APP_MODE                       environment snapshot
    ├─ /etc/course-config/mode        ordinary volume projection
    └─ /etc/pinned-mode               subPath mount
```

That makes update behavior visible without changing the application image.

## 4 · Architecture fit: kubelet delivers; application code adopts

The API server stores the ConfigMap through the cluster's storage path. The Pod template records references to its name and keys. Kubelet prepares those values for the Pod's containers. For mounted mutable ConfigMaps, kubelet periodically checks freshness using its configured watch/cache strategy, so projection updates are **eventual**, not synchronous with the API write. [S1]

The application does not have to call kube-apiserver to read a delivered file or environment variable. If it uses the API directly, it does need the corresponding API permissions and error handling.

Neither a ConfigMap edit nor a file refresh automatically teaches an application to reload. A program that reads its configuration only at startup can keep using the old setting even after the file changes. A program holding an already opened file also needs a correct reread strategy. Choose an explicit application reload contract or replace Pods deliberately.

A Deployment does not automatically roll out because a referenced ConfigMap changed: the reference in its Pod template is still the same. A rollout restart changes the template and creates replacement Pods through the Deployment/ReplicaSet machinery from Lesson 10. [S1, S2]

## 5 · Lab: change the source, then observe three consumers

Use the dedicated local cluster from [Lesson 07](lessons/0007-local-cluster-kubectl.html). These commands reset only this lesson's example to blue and replace its reader, so the starting environment is blue even if the recorded verification already ran.

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/configmap.yaml" -f "$COURSE_LAB/config-reader.yaml"
k -n connectivity-lab rollout restart deployment/config-reader
k -n connectivity-lab rollout status deployment/config-reader --timeout=120s
LAB_CONFIG_POD="$(course_ready_pod config-reader)"
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- printenv APP_MODE
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/course-config/mode
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/pinned-mode
```

Initially all three values should be blue. Record the Pod UID, then update only the ConfigMap:

```bash
k -n connectivity-lab get pod "$LAB_CONFIG_POD" -o jsonpath='{.metadata.uid}{"\n"}'
k -n connectivity-lab patch configmap/app-settings --type=merge -p '{"data":{"mode":"green"}}'
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/course-config/mode
```

Repeat the last read until projection catches up. An immediate old value is compatible with eventual propagation. If it remains old, inspect the reference, mount type, kubelet health, and propagation path.

Now compare:

```bash
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- printenv APP_MODE
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/pinned-mode
k -n connectivity-lab get pod "$LAB_CONFIG_POD" -o jsonpath='{.metadata.uid}{"\n"}'
```

The ordinary file becomes green; the existing environment and `subPath` file remain blue. The Pod UID stays the same. File refresh did not replace the Pod.

Explicitly replace the reader and inspect the new environment:

```bash
k -n connectivity-lab rollout restart deployment/config-reader
k -n connectivity-lab rollout status deployment/config-reader --timeout=120s
LAB_CONFIG_POD="$(course_ready_pod config-reader)"
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- printenv APP_MODE
```

The new reader loads green at startup. These are delivery checks using a sleeping reader, not evidence that a real application supports live configuration reload.

## 6 · Tradeoffs and the next mechanisms

| Benefit | Remaining problem | Related approach |
| --- | --- | --- |
| Same image across environments | Invalid settings can still break the program | Application validation and representative rollout checks |
| Shared mutable source | Readers may temporarily use different generations | Explicit rollout/reload policy; backward-compatible settings |
| File updates without Pod replacement | Application may keep cached old values | Application reload protocol, or controlled Pod replacement |
| Versioned configuration names | Old objects accumulate and references must change | Deployment history, retention, and cleanup policy |
| `immutable: true` prevents data edits | Contents and immutability cannot be changed in place | Create a new named ConfigMap, update the Pod template, and roll out |
| Simple configuration storage | Confidential values need different handling | **Secrets**, access control, and a credential lifecycle |

Immutability is a data-change constraint, not access control. A name such as `app-settings-v2` helps make rollout intent explicit, but naming alone does not make an object immutable. Conversely, changing a ConfigMap at the same name does not record a new application revision automatically. [S1]

Design configuration as part of the release contract: which code versions understand it, which consumers have adopted it, how mixed generations behave, and what rollback means. Rolling back a Deployment alone does not restore a mutable ConfigMap's old contents.

## 7 · Predict before checking

1. The API says green, but the mounted file still says blue. Is that necessarily a failure?
2. The file says green. Must the application's behavior already have changed?
3. Does editing a referenced ConfigMap automatically replace Deployment Pods?
4. Will a `subPath` mount eventually receive this update?
5. Can `immutable: true` be changed back to false to edit data?

<details>
<summary>Check your reasoning</summary>

1. No. Projection is eventual; persistent staleness needs diagnosis.
2. No. Delivery and application adoption are different steps.
3. No. Use an explicit template change/restart or another deliberate rollout mechanism.
4. No. That mount does not receive ConfigMap updates.
5. No. Use a replacement/new-name strategy and update consumers.

</details>

## Expected result

Changing blue to green eventually updates the ordinary projected file, while the existing environment and `subPath` file stay blue. An explicit Deployment rollout gives a new Pod the green environment value. [Recorded checks](labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) — motivation, object fields, size, consumption, namespace scope, propagation, `subPath`, and immutability.
- **[S2]** [Configure a Pod to use a ConfigMap](https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-configmap/) — environment, arguments, volumes, and update examples.

**Next:** [Secrets](lessons/0019-secrets.html) — sensitive configuration needs explicit access, delivery, and rotation boundaries.


### Mechanism snapshots

1. **ConfigMap — Change the source:** web-config color: blue → green. The API object stores non-sensitive data independently of the application image.
2. **Environment — Keep process environment:** Existing process still sees blue. Environment values are taken at container creation; editing the object does not rewrite process memory.
3. **Projected volume — Project file contents:** Mounted file eventually contains green. Updates are eventual; subPath mounts have different update behavior.
4. **Application — Adopt the new value:** Reload-aware app starts using green. File delivery and application adoption are different steps. A restart can be an explicit adoption strategy.

[Open this lesson with interactive controls](lessons/0018-configmaps.html).


<a id="lesson-19"></a>

# 19 · Secrets: sensitive data and explicit trust

**Problem → controlled delivery → access and rotation** · About 40 minutes

[Previous: ConfigMaps](lessons/0018-configmaps.html) · [Learning journey](index.html)

Canvas frame **19 · Secrets — sensitive data, explicit trust**

After this lesson, use the [stage synthesis](reference/0003-13-19-synthesis.html) to trace a request and separate the control and data paths.

**Analogy:** A Secret is like a sealed envelope placed only where authorized readers can reach it.

**Where it breaks:** Base64 encoding, storage, process memory, and access permissions are separate security concerns.

**Web thread:** Deliver only the credentials `web` needs, and plan how the application adopts rotation. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: configuration can grant access

A database password differs from a log level: anyone who obtains it may gain access to another system. Putting it in an image spreads it to image readers and caches. Copying it into every Pod definition spreads it through deployment workflows. A ConfigMap separates settings from code, but provides no secrecy mechanism.

A Kubernetes **Secret** is a dedicated API object for small amounts of sensitive data, with explicit references for workload delivery. It separates sensitive values from ordinary workload configuration and lets the platform apply specific handling and access controls. It does not, on its own, establish all the protections a credential needs. [S1, S2]

This lesson uses only a **public, synthetic token**. The example token does not authenticate to any service. No real credentials are needed or examined.

## The visual model

![Secrets diagram: sensitive values enter the API and storage boundary, kubelet delivers only referenced values to the intended containers, and authorization, encryption, application handling, and rotation remain explicit responsibilities.](diagrams/19-secrets.png)

[Full-size diagram](diagrams/19-secrets.png) · [Vector SVG](diagrams/19-secrets.svg) · [Editable frame](diagrams/19-secrets.excalidraw)

Read the trust boundaries before the arrows. Who may read the API object? Who controls storage? Who may create a workload referencing it? Which container receives it? What happens after the application reads it?

## 2 · Encoding is not encryption

Our [teaching fixture](labs/13-19-connectivity/secret.yaml) declares an arbitrary application value:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: demo-auth
  namespace: connectivity-lab
type: Opaque
stringData:
  token: demo-token-v1-NOT-A-REAL-CREDENTIAL
```

`stringData` accepts strings on write. Kubernetes merges them into `data`, whose API representation uses **base64**. If both fields supply the same key, `stringData` takes precedence. `stringData` is a write convenience and is not returned as a readable field. The official documentation cautions that it does not work well with server-side apply. Individual Secrets are limited to **1 MiB**. [S1, S4]

Base64 is reversible encoding. Anyone who can read a real Secret manifest's `data` can recover its contents. Encoding a credential does not make it suitable for an ordinary source repository. This course commits the fixture because it is deliberately public fake data. [S2]

Secret types express usage conventions and some validation: `Opaque` for arbitrary values, `kubernetes.io/tls` for a certificate/key pair, and image-registry credential types for image pulls. A type declaration alone does not configure external authentication, verify an application's authorization model, or create an HTTPS listener. [S1]

## 3 · Place it in the architecture

```text
operator / authorized delivery system
                 ↓ API authorization
           Secret API object → underlying storage
                 ↓ kubelet delivery for a referencing Pod
           intended container's file or environment
                 ↓ application reads and uses value
           authenticated operation against another system
```

The API/control path delivers the value. An application's subsequent database request does not pass through the Secret object as a network proxy.

Ordinary volume, environment, and image-pull references use Secrets from the Pod's namespace. Kubelet needs the referenced data to prepare the workload; an application reading a mounted file does not also need API `get secrets` permission. An application calling the API directly needs authorization for that API access. [S1]

A missing required Secret or required key can prevent startup. Inspect Pod events and references before treating the symptom as an application crash. Optional references have different behavior and should be a deliberate application contract. [S1]

### Four protections with different purposes

| Boundary | Protection / decision | What it does not establish |
| --- | --- | --- |
| API access | Least-privilege authorization, including RBAC | Does not encrypt stored values by itself |
| Underlying storage | Configure and verify encryption at rest and protect storage/backups/keys | Does not prevent an authorized API reader from obtaining plaintext |
| Workload creation and delivery | Restrict who can create workloads and which containers receive values | A namespace name alone does not prevent indirect access |
| Application use | Protect values after reading; avoid logs and unintended disclosure | A Secret object cannot fix application leakage or revoke credentials at the issuer |

By default, Kubernetes Secrets are stored unencrypted in the API server's underlying datastore. Encryption at rest is an actual cluster configuration to inspect and verify, not a property proved by `kind: Secret` or base64 readback. It was **not verified in this local lab**. [S1–S3]

`get`, `list`, and `watch` access can expose Secret contents. A person allowed to create Pods—or workloads that create Pods—in a namespace may obtain that namespace's Secrets by referencing them, even without direct Secret read permission. This is why workload creation and tenant boundaries belong in the security model. Privileged containers and node access introduce further trust boundaries. [S1, S2]

Mount or expose a Secret only to the containers that need it. The application must continue protecting the value after reading it from a file or environment variable. [S2]

## 4 · Delivery and update behavior

Secret consumers use the same delivery patterns as ConfigMaps. For example, a Pod template can read one key as an environment variable and mount Secret data as files:

```yaml
spec:
  containers:
    - name: reader
      env:
        - name: DEMO_TOKEN
          valueFrom:
            secretKeyRef:
              name: demo-auth
              key: token
      volumeMounts:
        - name: auth
          mountPath: /etc/course-auth
          readOnly: true
  volumes:
    - name: auth
      secret:
        secretName: demo-auth
```

This is a Pod template excerpt, not a complete manifest. Environment values remain snapshots, ordinary volume projections update eventually, and `subPath` mounts do not update automatically; see [Lesson 18](lessons/0018-configmaps.html) for the shared mechanics. A refreshed file does not prove that the application reloaded it, established new connections, or stopped using the old credential. Editing a Secret does not automatically trigger a Deployment rollout. [S1, S5]

Marking a Secret `immutable: true` prevents changes to its data and cannot be reverted. A new-name strategy with an explicit Pod-template update can tie credential adoption to a rollout. That still requires the issuer and consumer to agree on the credential's validity. [S1]

## 5 · Lab: inspect metadata and compare only fake values

The [reader Deployment](labs/13-19-connectivity/secret-reader.yaml) consumes the fixture as `DEMO_TOKEN`, an ordinary mounted file, and a `subPath` file. Start/reset the dedicated example:

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/secret.yaml" -f "$COURSE_LAB/secret-reader.yaml"
k -n connectivity-lab rollout restart deployment/secret-reader
k -n connectivity-lab rollout status deployment/secret-reader --timeout=120s
k -n connectivity-lab get secret demo-auth
k -n connectivity-lab describe secret demo-auth
```

`get` in its default table form and `describe` show metadata/type and data sizes without printing the bytes. Avoid broad Secret dumps while exploring a cluster.

Select the reader, then compare the known fixture inside it without printing the value:

```bash
LAB_SECRET_POD="$(course_ready_pod secret-reader)"
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$DEMO_TOKEN" = demo-token-v1-NOT-A-REAL-CREDENTIAL && echo "environment has public v1 fixture"'
k -n connectivity-lab patch secret/demo-auth --type=merge \
  -p '{"stringData":{"token":"demo-token-v2-NOT-A-REAL-CREDENTIAL"}}'
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$(cat /etc/course-auth/token)" = demo-token-v2-NOT-A-REAL-CREDENTIAL && echo "projected file has public v2 fixture"'
```

Repeat the final comparison until propagation completes. An early nonzero exit can simply mean the projection still has v1. Compare the other consumers:

```bash
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$DEMO_TOKEN" = demo-token-v1-NOT-A-REAL-CREDENTIAL && echo "environment still has public v1 fixture"'
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$(cat /etc/pinned-token)" = demo-token-v1-NOT-A-REAL-CREDENTIAL && echo "subPath still has public v1 fixture"'
k -n connectivity-lab rollout restart deployment/secret-reader
k -n connectivity-lab rollout status deployment/secret-reader --timeout=120s
LAB_SECRET_POD="$(course_ready_pod secret-reader)"
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$DEMO_TOKEN" = demo-token-v2-NOT-A-REAL-CREDENTIAL && echo "new environment has public v2 fixture"'
```

The commands contain only known fake values. The [verification script](lab-tools/verify-connectivity-lessons.py) also checked base64 API readback and the absence of `stringData` in the response, recording booleans rather than Secret contents.

## 6 · Rotation is a coordinated lifecycle

For a real credential, plan the issuer, stored value, consumer adoption, and retirement together. One possible overlap-based process is:

1. Issue a new credential while the previous credential remains temporarily valid, if the issuer supports overlap.
2. Deliver the replacement value through the chosen Secret/integration mechanism.
3. Reload or roll out consumers and verify authenticated operations using the new credential.
4. Retire the old credential at its issuer after verifying adoption and considering rollback.

This is a design pattern, not an automatic guarantee of a Secret update. Some issuers do not support overlap; those systems need another transition plan. A rollback can fail if the restored application depends on an already revoked credential.

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Dedicated sensitive-data API | Authorized or indirect readers can still retrieve values | RBAC, workload/admission controls, and tenant isolation |
| Central delivery | Long-lived credentials create exposure and rotation work | Short-lived identities/tokens where supported |
| Kubernetes-managed references | External issuer and revocation are separate | Credential issuer integration and explicit lifecycle ownership |
| Ordinary projected files | Delivery is eventual; application adoption varies | Reload contract or controlled rollout with adoption checks |
| External secret provider integration | Requires installation, identity, availability, and rotation design | External stores / Secrets Store CSI integrations, not an automatic Secret feature |

For Kubernetes API identity, the official documentation recommends short-lived tokens obtained through TokenRequest and projected ServiceAccount token volumes where appropriate, rather than manually managed long-lived ServiceAccount-token Secrets. That is a later identity lesson. External secret managers solve another part of the lifecycle; verify what the selected integration actually stores and refreshes. [S1, S2]

## 7 · Predict before checking

1. Is a base64-encoded database password safe to commit as ordinary YAML?
2. Does restricting direct Secret reads fully protect it from someone who can create Pods in its namespace?
3. Does a new mounted token guarantee existing database connections use it?
4. Does API readback prove encryption at rest is enabled?
5. Does changing a Kubernetes Secret revoke the previous credential at its issuer?

<details>
<summary>Check your reasoning</summary>

1. No. Base64 supplies no confidentiality.
2. No. Workload creation can provide indirect access.
3. No. Application adoption and connection behavior must be verified.
4. No. Verify storage encryption configuration and its effect separately.
5. No. Issuer-side validity and revocation are separate operations.

</details>

## Expected result

Using only the public dummy fixture, the ordinary projected file eventually reflects the update; the existing environment and `subPath` remain unchanged until replacement, and an explicit rollout loads the new environment. The record contains no Secret values. Encryption at rest and external credential authentication/rotation are not tested. [Recorded checks](labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Secrets](https://kubernetes.io/docs/concepts/configuration/secret/) — types, fields, constraints, namespace references, delivery, immutability, and trust boundaries.
- **[S2]** [Good practices for Kubernetes Secrets](https://kubernetes.io/docs/concepts/security/secrets-good-practices/) — encoding, access, workload creation, external stores, and application handling.
- **[S3]** [Encrypting confidential data at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) — actual encryption configuration and verification.
- **[S4]** [Secret API reference](https://kubernetes.io/docs/reference/kubernetes-api/config-and-storage-resources/secret-v1/) — write-only `stringData` and API fields.
- **[S5]** [Distribute credentials securely using Secrets](https://kubernetes.io/docs/tasks/inject-data-application/distribute-credentials-secure/) — environment consumers and restart requirements.

**Next:** [CPU/memory requests and limits](lessons/0020-requests-limits.html) — connect placement, contention, and termination to explicit resource budgets.


### Mechanism snapshots

1. **Secret value — Encode fake data:** base64(fake-password). Base64 is an encoding; decoding it recovers the original bytes without a key.
2. **Access boundary — Restrict exposure:** Only intended identities and workloads. RBAC, encryption at rest and runtime boundaries address different exposure paths.
3. **Delivery — Rotate the delivered value:** Secret source v1 → v2. Environment and volume consumption have different update behavior, just as with ConfigMaps.
4. **Credential consumer — Complete coordinated rotation:** App adopts v2; retire v1. A Secret update does not revoke the old credential at its issuer or prove the application changed its connection.

[Open this lesson with interactive controls](lessons/0019-secrets.html).


<a id="lesson-20"></a>

# 20 · CPU/memory requests and limits

**Problem → placement budget → runtime boundary** · About 40 minutes

[Previous: Secrets](lessons/0019-secrets.html) · [Learning journey](index.html) · [Next: QoS and eviction](lessons/0021-qos-eviction.html)

Canvas frame **20 · CPU & memory — requests and limits**

**Analogy:** A request is like reserving a seat; a limit is like a speed limiter once the trip begins.

**Where it breaks:** CPU and memory limits have different enforcement and failure behavior.

**Web thread:** Size `web` for placement and runtime separately. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: a shared machine has finite capacity

Several applications share a Node. One becomes CPU hungry; another allocates memory unexpectedly. How much work should the scheduler admit, and how should the machine constrain a container once it runs?

Looking at current usage alone is insufficient: an idle application can become busy a moment later. Giving every container an entire machine avoids some contention but wastes capacity. Kubernetes separates **requests**, used when accounting for placement, from **limits**, enforced during execution. These are two different questions. [S1]

## The visual model

![CPU and memory diagram: the scheduler compares requests with Node allocatable capacity; after feasible assignment, kubelet and the runtime configure kernel limits, with CPU throttling and reactive memory OOM enforcement.](diagrams/20-requests-limits.png)

[Full-size diagram](diagrams/20-requests-limits.png) · [Vector SVG](diagrams/20-requests-limits.svg) · [Editable frame](diagrams/20-requests-limits.excalidraw)

The numbers illustrate a scheduling decision. They are not a snapshot of every resource consumed by the local cluster.

## 2 · Read the resource contract

```yaml
resources:
  requests:
    cpu: 250m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 256Mi
```

| Field | Purpose | Common wrong inference |
| --- | --- | --- |
| CPU request | Placement accounting and CPU allocation under contention | A request is the maximum CPU the container can ever use |
| Memory request | Placement accounting and input to pressure handling | Kubernetes has already filled that much RAM with application data |
| CPU limit | Constrains CPU time; Linux normally enforces it through throttling | Exceeding the CPU allowance causes a memory OOM kill |
| Memory limit | Kernel memory boundary with reactive OOM enforcement | Crossing it produces a graceful application shutdown at an exact instant |

Use above a request is possible when resources are available, subject to limits and platform behavior. A request is not a runtime ceiling. CPU time can be delayed; reclaiming memory cannot generally be handled by simply pausing every allocation indefinitely. The enforcement behavior differs. [S1]

**Units matter:** `1000m` CPU equals one CPU unit; `500m` is half a CPU, not 500 cores. Memory `Mi` is binary mebibytes; `M` is decimal megabytes. `400m` memory means 0.4 bytes, not 400 MiB. [S1]

If a limit is supplied without a request and admission has not supplied another default, Kubernetes copies that limit into the request. A LimitRange or other admission mechanism can apply defaults or constraints. Inspect the **admitted object**, not just the YAML you submitted. [S1, S2]

## 3 · Architecture fit: count before binding, enforce after binding

The API records resource settings. The scheduler checks the Pod's effective requests against Node **allocatable** resources and already allocated requests. It does not simply ask whether the Node looks idle. Kubelet and the container runtime configure enforcement; on Linux the kernel uses cgroups. [S1]

For our ordinary single-container fixtures, the container request supplies the relevant compute budget. For general Pods, account for all application containers, init-container behavior, Pod overhead, and enabled Pod-level resource features. Blindly adding only the main container's settings understates the workload.

> **Optional advanced note:** Pod-level resources and Linux cgroup v2 MemoryQoS are version/feature-dependent. Do not claim Kubernetes can never provide memory protection; this lab uses container-level settings only. [S1, S3]

## 4 · Lab: admission to a Node versus bounded runtime failure

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/resources.yaml"
k -n resources-lab get pods -o wide
k -n resources-lab describe pod request-too-large
```

The intentionally oversized request asks for **1000 CPU units**, while the local Node has 2 allocatable CPU units. It cannot fit. That request does not allocate or burn 1000 CPUs; it keeps the Pod unscheduled.

`limited-reader` sleeps with a `100m` CPU limit and `32Mi` memory limit. On this Linux cgroup v2 lab:

```bash
k -n resources-lab wait --for=condition=Ready pod/limited-reader --timeout=60s
k -n resources-lab exec limited-reader -- cat /sys/fs/cgroup/cpu.max
k -n resources-lab exec limited-reader -- cat /sys/fs/cgroup/memory.max
k -n resources-lab wait pod/bounded-oom --timeout=60s \
  --for=jsonpath='{.status.containerStatuses[0].state.terminated.reason}'=OOMKilled
```

Expect a CPU quota/period of `10000 100000` (0.1 CPU) and a memory boundary of `33554432` bytes (32 MiB). These paths and formats are Linux cgroup v2 details, not a universal Kubernetes API.

`bounded-oom` writes into a memory-backed `emptyDir` while constrained by a 32 MiB container memory limit. The writer is the container's main process; it terminated as `OOMKilled`. The experiment deliberately stays small and does not induce Node-wide pressure. It uses `restartPolicy: Never`, so you can inspect the completed attempt.

## 5 · Tradeoffs and what solves the remaining problem

| Decision | Benefit / cost | Related mechanism |
| --- | --- | --- |
| Increase requests | More realistic capacity accounting; potentially fewer schedulable Pods | Measurement, capacity planning, and node autoscaling |
| Reduce requests aggressively | Higher apparent packing density; more contention and pressure risk | QoS/eviction analysis and realistic load tests |
| Set a tight CPU limit | Limits consumption; may increase latency through throttling | Workload-specific limit policy and performance evidence |
| Set a tight memory limit | Bounds exposure; can terminate useful work during peaks | Headroom, profiling, retries, and replica design |
| Leave settings unspecified | Fewer explicit assumptions; defaults and shared contention still apply | LimitRange, ResourceQuota, and admission policy |

Size from representative peaks, including sidecars. A quiet startup does not prove a safe production memory limit.

## 6 · Predict before checking

1. Requests fill a Node, but measured CPU usage is low. Must another Pod fit?
2. Is using more than a request always a violation?
3. Does exceeding CPU allowance mean an OOM kill?
4. Does a memory OOM prove kubelet evicted the entire Pod for Node pressure?

<details>
<summary>Check your reasoning</summary>

1. No. Placement accounts for requests and all other constraints.
2. No. Available resources may be used above the request within applicable boundaries.
3. No. CPU and memory enforcement differ.
4. No. Container OOM and Node-pressure Pod eviction are different paths.

</details>

## Expected result

`request-too-large` stays Pending with an `Insufficient cpu` scheduling event; `limited-reader` shows the cgroup boundaries above; `bounded-oom` ends `OOMKilled`. CPU throttling performance and Node-wide pressure are not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Resource management for Pods and containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) — requests, limits, units, enforcement, defaulting, and Pod resource accounting.
- **[S2]** [Limit ranges](https://kubernetes.io/docs/concepts/policy/limit-range/) — admission defaults and constraints.
- **[S3]** [Pod Quality of Service classes](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/) — current MemoryQoS feature/configuration distinctions.

**Next:** [QoS and eviction](lessons/0021-qos-eviction.html) — understand classification and the actors that interrupt work.


### Mechanism snapshots

1. **Pod request — Declare budgets:** request 500m CPU; limit 1 CPU. A request participates in placement accounting; a limit expresses a runtime boundary.
2. **Scheduler budget — Count committed requests:** Node allocatable 2 CPU; 1.7 CPU requested. A new 500m Pod does not fit by request accounting even if momentary CPU usage is low.
3. **CPU runtime — Enforce CPU limit:** Demand above 1 CPU → throttling. CPU is compressible; throttling reduces execution opportunity rather than proving an application error.
4. **Memory runtime — Exceed memory boundary:** Memory pressure may cause OOM kill. Memory enforcement and Node pressure are separate mechanisms. Requests and limits are not end-to-end performance guarantees.

[Open this lesson with interactive controls](lessons/0020-requests-limits.html).


<a id="lesson-21"></a>

# 21 · QoS and eviction: classify budgets, distinguish failure paths

**Problem → classification → pressure and termination** · About 40 minutes

[Previous: CPU/memory budgets](lessons/0020-requests-limits.html) · [Learning journey](index.html) · [Next: scheduling](lessons/0022-scheduling.html)

Canvas frame **21 · QoS & eviction — pressure and termination**

**Analogy:** QoS is like a priority category on a crowded flight, while eviction is the actual decision to remove someone.

**Where it breaks:** Kubernetes eviction ordering is not simply the three QoS classes in sequence.

**Web thread:** Trace whether a `web` interruption is container OOM, Node pressure, API eviction, or scheduling preemption. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: which work loses its place?

A Node has finite resources. Requests and limits describe workload budgets, but the Node can still face memory, disk, inode, or other pressure. The system may need to reclaim resources and interrupt work to remain functional.

Treating every interruption as “Kubernetes restarted it” hides the actor and the recovery contract. **QoS** classifies a Pod from admitted compute settings. **Eviction** terminates a Pod through a particular path. Classification, container OOM, Node-pressure eviction, scheduler preemption, and an API eviction are related but distinct. [S1–S4]

## The visual model

![QoS diagram: BestEffort, Burstable, and Guaranteed classification sits above three distinct termination paths—container OOM, kubelet Node-pressure eviction, and policy-controlled API eviction.](diagrams/21-qos-eviction.png)

[Full-size diagram](diagrams/21-qos-eviction.png) · [Vector SVG](diagrams/21-qos-eviction.svg) · [Editable frame](diagrams/21-qos-eviction.excalidraw)

## 2 · Derive QoS from the admitted resource settings

For ordinary container-level CPU/memory settings:

| Class | Classification |
| --- | --- |
| **Guaranteed** | Every container has positive CPU and memory requests and limits; each resource's request equals its limit |
| **Burstable** | Some CPU/memory request or limit exists, but the Pod does not meet Guaranteed criteria |
| **BestEffort** | No CPU/memory requests or limits are specified |

The class is reported as `status.qosClass`; it is not a label you set to buy a guarantee. One differently configured container can change the Pod's classification. Other resource types do not substitute for CPU/memory in these criteria. Current Pod-level resource features add documented classification rules; this lab uses the ordinary container-level case. [S1]

QoS is not application priority, and Guaranteed does not mean “cannot fail.” It does not exempt the container from its own memory limit or protect the Node from every system-level failure.

## 3 · Follow the actor before choosing a recovery action

| Event | Actor / unit affected | Important consequence |
| --- | --- | --- |
| Container memory OOM | Kernel enforcement; a container process terminates | Container restart policy governs another attempt; Pod UID may stay the same |
| Node-pressure eviction | Kubelet attempts reclamation, then can fail whole Pods | A workload controller may create a replacement; placement needs feasible capacity |
| API-initiated eviction | Eviction subresource applies policy-controlled termination | Respects configured PodDisruptionBudgets and termination grace contract |
| Scheduler preemption | Scheduling logic seeks room for higher-priority pending work | Different decision from kubelet pressure handling; QoS is not its priority ranking |

Node-pressure eviction does **not** honor a PodDisruptionBudget. Hard eviction thresholds can cause immediate termination; soft thresholds and grace settings have their own rules. A PDB protects a defined voluntary-disruption path, not every failure. [S2–S4]

### Why “BestEffort, then Burstable, then Guaranteed” is incomplete

The detailed Node-pressure documentation states that kubelet considers:

1. Whether resource use exceeds requests.
2. Pod Priority.
3. Resource use relative to requests.

It explicitly says kubelet does not use QoS class itself as the eviction ordering formula. QoS helps estimate likely behavior for resources such as memory, but disk pressure does not map onto CPU/memory QoS in the same way. Even Pods using below their requests can be selected when system daemons exceed reserved resources and the Node must preserve stability. [S2]

In an incident, read the actual signal, Pod priority, usage, and termination evidence; the three-class diagram alone cannot predict the victim.

## 4 · Lab: classify Pods, then perform an API eviction

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/qos.yaml"
k -n resources-lab get pods -o custom-columns=NAME:.metadata.name,QOS:.status.qosClass,PHASE:.status.phase
```

Compare [the fixtures](labs/20-29-resources/qos.yaml) to the classification table. Then wait for the standalone BestEffort Pod and request its eviction:

```bash
k -n resources-lab wait --for=condition=Ready pod/qos-besteffort --timeout=90s
k create --raw /api/v1/namespaces/resources-lab/pods/qos-besteffort/eviction \
  -f "$COURSE_LAB/eviction.json"
k -n resources-lab wait --for=delete pod/qos-besteffort --timeout=60s
k -n resources-lab get pods
```

Eviction is a **Pod subresource**, not a standalone resource to create through ordinary kind discovery. This named Pod has no PDB and no owning workload controller. It disappears; a Deployment is not present to replace it. Applying the fixture again creates another Pod object.

This verifies API-initiated eviction only. It does not simulate low memory or establish a pressure eviction order. The bounded OOM in Lesson 20 is a separate observation.

## 5 · Tradeoffs and remaining problems

| Mechanism | Useful protection | Remaining responsibility |
| --- | --- | --- |
| Realistic requests | Placement and pressure decisions reflect intended needs | Measure usage and maintain capacity |
| Guaranteed classification | Stronger resource discipline | Limits, Node failure, application correctness, and recovery still matter |
| Pod priority | Expresses relative importance | Avoid priority inflation and understand preemption effects |
| PDB | Constrains covered voluntary eviction | Plan for involuntary failures and sufficient replacement capacity |
| Workload replacement | Restores desired workload membership | Replacement may remain Pending or lose unpersisted work |

Decide the recovery unit—request retry, container restart, Pod replacement, data restore, or member failover. No single mechanism above establishes availability.

## 6 · Predict before checking

1. Does the word Guaranteed exempt a container from its memory limit?
2. Does a PDB prevent Node-pressure eviction?
3. Does an evicted standalone Pod automatically return?
4. Does this lab's successful API eviction prove which Pod would be evicted first under memory pressure?

<details>
<summary>Check your reasoning</summary>

1. No.
2. No. The API eviction and Node-pressure paths have different contracts.
3. No. A suitable controller must maintain replacement intent.
4. No. That would require pressure-specific evidence and the relevant ranking inputs.

</details>

## Expected result

The three fixtures report BestEffort, Burstable, and Guaranteed respectively; the standalone BestEffort Pod is deleted through the Eviction API and is not replaced. No Node-pressure experiment is performed. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Pod QoS classes](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/) — classification and scope.
- **[S2]** [Node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/) — signals, reclamation, ranking, and grace/PDB behavior.
- **[S3]** [API-initiated eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/) — subresource and policy checks.
- **[S4]** [Pod priority and preemption](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/) — scheduler priority and limits of preemption.

**Next:** [Scheduling](lessons/0022-scheduling.html) — choose a feasible Node for an unscheduled Pod.


### Mechanism snapshots

1. **Admitted resources — Inspect every container:** CPU/memory requests and limits. Classification follows admitted resource settings, not a human label on the workload.
2. **QoS class — Derive QoS:** Guaranteed / Burstable / BestEffort. The class is an input to some resource-management behavior, not an immunity certificate.
3. **Termination actor — Identify the mechanism:** Container OOM ≠ Node pressure ≠ API eviction. Different actors and policies explain each path. Do not use one remedy for every termination.
4. **Controller — Recover if owned:** A controller may create replacement work. Replacement still requires feasible capacity and startup. A PDB does not prevent every kind of failure or eviction.

[Open this lesson with interactive controls](lessons/0021-qos-eviction.html).


<a id="lesson-22"></a>

# 22 · Scheduling: filter, score, and bind

**Problem → feasible placement → execution handoff** · About 35 minutes

[Previous: QoS and eviction](lessons/0021-qos-eviction.html) · [Learning journey](index.html) · [Next: affinity and topology spread](lessons/0023-affinity-topology.html)

Canvas frame **22 · Scheduling — filter, score, bind**

**Analogy:** Scheduling is like checking requirements, ranking feasible stations, and assigning one before work starts.

**Where it breaks:** A bound Pod can still fail during image, storage, or application startup.

**Web thread:** The `web` Pod must fit a Node before its kubelet can run it. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: a Pod exists, but where can it run?

Controllers create Pods to satisfy workload intent. The cluster may have many Nodes with different free request capacity, labels, taints, and access to storage. Someone must choose a machine that satisfies the Pod's requirements.

Hard-coding machine names moves that responsibility into application configuration and makes replacement brittle. The **scheduler** watches unscheduled Pods and selects a feasible Node. It records assignment through the API; kubelet on that Node then handles execution. [S1]

## The visual model

![Scheduling diagram: unscheduled Pod enters filtering, feasible Nodes are scored, assignment is bound through the API, and the selected Node's kubelet starts execution. Infeasible Nodes are excluded before scoring.](diagrams/22-scheduling.png)

[Full-size diagram](diagrams/22-scheduling.png) · [Vector SVG](diagrams/22-scheduling.svg) · [Editable frame](diagrams/22-scheduling.excalidraw)

The pipeline is a simplified decision model. Its boxes are not packet-processing hops or separate appliances.

## 2 · Separate creation, assignment, and startup

| Step | Main actor | Evidence |
| --- | --- | --- |
| Create workload execution intent | Deployment/Job/other controller | Pod exists with owner references and a template-derived spec |
| Choose a feasible Node | Scheduler | Scheduling conditions/events and eventual assignment |
| Record assignment | Scheduler binding through API | Pod `spec.nodeName` |
| Prepare and run | Kubelet/runtime/storage/network integrations | Container state, events, phase, readiness |

Binding does not prove image pull, volume mount, process startup, or application readiness succeeded. A bound Pod can still be Pending. Conversely, a Pod without a Node assignment cannot start an ordinary container on a Node merely because its Deployment exists. [S1]

## 3 · Filter before scoring

**Filtering** removes infeasible Nodes. Resource requests, node selection, required affinity, taints, storage topology, and other configured checks can matter. The remaining Nodes are candidates, not guaranteed healthy future execution environments.

**Scoring** ranks feasible candidates using configured rules. Preferences can influence this ranking. A preferred Node does not become eligible if it fails a hard requirement. The scheduler binds the selected placement through the API. [S1, S2]

If no Node is feasible, the Pod can remain unscheduled and be retried as relevant state changes. “Lots of idle CPU” cannot fix a missing required label, an unavailable compatible volume, or an untolerated taint.

> **Optional advanced note:** the scheduling framework adds queueing, pre-filter, reserve/permit, and binding extension points implemented by plugins; scheduling and binding cycles can fail and retry. Filter → score → bind is the useful beginner abstraction. [S2]

Priority/preemption can sometimes make room by removing lower-priority work. It cannot invent a Node label or repair an incompatible storage topology. Preemption is not a universal escape hatch for an over-constrained design. [S3]

## 4 · Lab: distinguish a valid assignment from a selector mismatch

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/scheduling.yaml"
k -n resources-lab wait --for=condition=Ready pod/scheduler-ok --timeout=90s
k -n resources-lab get pods -o wide
k -n resources-lab describe pod selector-miss
```

`scheduler-ok` has small resource requests and no intentionally impossible placement requirement. `selector-miss` requires:

```yaml
nodeSelector:
  learning.example.com/pool: not-present
```

No local Node has that label. Inspect the specific condition and event rather than interpreting Pending alone:

```bash
k -n resources-lab get pod selector-miss -o jsonpath='{.spec.nodeName}{"\n"}{.status.conditions}{"\n"}'
k get nodes --show-labels
```

Expect a `FailedScheduling` event saying the Node did not match the Pod's affinity/selector and that preemption is not helpful. Removing other Pods would not satisfy the missing label.

The CPU-overrequest fixture in [Lesson 20](lessons/0020-requests-limits.html) demonstrates a different filter failure. Same broad symptom, different constraint.

## 5 · Tradeoffs and related concepts

| Approach | Benefit | Cost or gap |
| --- | --- | --- |
| Let the scheduler choose | Portable placement across feasible Nodes | Requires accurate budgets and constraints |
| Hard placement requirements | Enforces necessary compatibility or separation | Can leave work unscheduled when capacity/topology changes |
| Soft placement preferences | Allows graceful compromise | Does not guarantee the preferred placement |
| Direct `nodeName` | Explicit assignment for special cases | Bypasses scheduler checks; can interact badly with delayed storage binding |
| Add capacity | May provide more feasible space | Does not fix contradictory constraints automatically |

Ordinary scheduling assigns unscheduled Pods; it does not live-migrate running processes or continuously rebalance all existing Pods whenever a better Node appears. Controller-driven replacement, deliberate descheduling/rebalancing, and application recovery are separate mechanisms. [S1, S4]

Diagnose **feasible capacity for this workload**: a pool can have spare CPU yet zero Nodes satisfying a GPU, zone, taint, and affinity combination.

## 6 · Predict before checking

1. Can an assigned Pod still be Pending?
2. Can a preferred affinity rule rescue a Node that fails a required rule?
3. Can deleting lower-priority Pods fix a missing required Node label?
4. Does adding a better Node move every running Pod to it?

<details>
<summary>Check your reasoning</summary>

1. Yes. Startup work may still be incomplete.
2. No. Preferences rank feasible Nodes.
3. No. The label requirement remains unsatisfied.
4. No. Ordinary scheduling does not continuously migrate running Pods.

</details>

## Expected result

The small Pod is assigned to the local Node and becomes Ready; the selector-mismatch Pod stays Pending with an empty `spec.nodeName` and a `PodScheduled=False` / `Unschedulable` condition. Running-Pod migration and multi-node ranking are not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Kubernetes scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/) — assignment, feasibility, filtering, scoring, and binding.
- **[S2]** [Scheduling framework](https://kubernetes.io/docs/concepts/scheduling-eviction/scheduling-framework/) — plugins, cycles, and retries.
- **[S3]** [Pod priority and preemption](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/) — role and limits of preemption.
- **[S4]** [Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) — placement controls and execution-time scope.

**Next:** [Affinity and topology spread](lessons/0023-affinity-topology.html) — define which placement relationships matter.


### Mechanism snapshots

1. **Unscheduled Pod — Request placement:** web: 500m CPU, pool=general. The Pod exists without a Node assignment. Its requirements constrain feasible placement.
2. **Filter — Reject infeasible Nodes:** A lacks pool label; B has 250m free by requests. A hard mismatch cannot be repaired by a high preference score.
3. **Score and bind — Bind a feasible candidate:** C passes filters → spec.nodeName=C. Scoring ranks candidates. The API records the chosen assignment; no candidate means pending work.
4. **Kubelet — Start assigned work:** Pull image, mount storage, launch. Binding is not readiness. Startup can still fail after scheduling succeeded.

[Open this lesson with interactive controls](lessons/0022-scheduling.html).


<a id="lesson-23"></a>

# 23 · Affinity and topology spread: placement relationships

**Problem → relationship rules → failure-domain placement** · About 45 minutes

[Previous: scheduling](lessons/0022-scheduling.html) · [Learning journey](index.html) · [Next: taints and tolerations](lessons/0024-taints-tolerations.html)

Canvas frame **23 · Affinity & spread — placement relationships**

**Analogy:** Affinity is like seating preferences and topology spread is like balancing groups across rooms.

**Where it breaks:** Labels and eligible domains determine the calculation, and a hard rule can leave work waiting.

**Web thread:** Spread `web` replicas across failure domains only when the required labels and capacity exist. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: three replicas can share one failure

The application has three replicas, but all run on one machine. A single machine failure removes them together. Another application needs a helper near an existing component, while a hardware-specific task needs a particular Node pool.

Replica count expresses how many Pods should exist. It does not fully express the placement relationships that make those replicas useful. **Node affinity**, **Pod affinity/anti-affinity**, and **topology spread constraints** supply different relationship rules to the scheduler. [S1, S2]

## The visual model

![Affinity and topology spread diagram: Node-label requirements, relationships with existing Pods, and distribution across labeled domains are separate placement tools. Example zone counts show a hard skew calculation.](diagrams/23-affinity-topology.png)

[Full-size diagram](diagrams/23-affinity-topology.png) · [Vector SVG](diagrams/23-affinity-topology.svg) · [Editable frame](diagrams/23-affinity-topology.excalidraw)

The three-zone drawing is an explanatory example. The local experiment has one hostname domain; it demonstrates blocking behavior, not multi-zone resilience.

## 2 · Choose the question before choosing the field

| Tool | Question | Typical use |
| --- | --- | --- |
| `nodeSelector` | Does this Node have all these exact labels? | Simple Node compatibility |
| Node affinity | Which Node-label expressions are required or preferred? | Hardware/pool constraints with richer matching |
| Pod affinity | Should this Pod be near selected existing Pods in a topology domain? | Deliberate co-location |
| Pod anti-affinity | Should it avoid domains containing selected Pods? | Separation by hostname or another supported domain |
| Topology spread | How uneven may matching Pod counts be across eligible domains? | Balance across machines/zones |

A **domain** is a value of a Node label named by `topologyKey`: for example, one hostname or one zone. The label is a platform contract. Missing, inconsistent, or incorrectly assigned labels can change the result. Pod affinity selects Pods; topology spread also uses a Pod selector to define what gets counted. They do not automatically mean “all replicas of my application.” [S1, S2]

### Hard requirements and preferences

`requiredDuringSchedulingIgnoredDuringExecution` affects whether placement is feasible. `preferredDuringSchedulingIgnoredDuringExecution` influences ranking among feasible Nodes. “Preferred” does not guarantee the outcome. “IgnoredDuringExecution” means a later label change does not itself evict an already running Pod under that affinity rule. [S1]

If both `nodeSelector` and Node affinity are set, both must be satisfied. Within Node affinity, alternative `nodeSelectorTerms` are ORed; expressions within a term are ANDed. Read the nesting rather than assuming every list means the same Boolean operation. [S1]

Both forms live under the Pod template's `spec.affinity`:

```yaml
affinity:
  nodeAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:  # hard: Node must match
      nodeSelectorTerms:
      - matchExpressions:
        - key: kubernetes.io/arch
          operator: In
          values: [amd64, arm64]
  podAntiAffinity:
    preferredDuringSchedulingIgnoredDuringExecution: # soft: avoid if possible
    - weight: 100
      podAffinityTerm:
        topologyKey: kubernetes.io/hostname
        labelSelector:
          matchLabels:
            app: web
```

Node affinity matches **Node labels**; Pod (anti-)affinity matches **Pod labels** inside a `topologyKey` domain. The lab below uses the hard (`required…`) anti-affinity form.

## 3 · Understand topology spread's count

A representative hard constraint is:

```yaml
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: topology.kubernetes.io/zone
    whenUnsatisfiable: DoNotSchedule
    labelSelector:
      matchLabels:
        app: web
```

For `DoNotSchedule`, skew compares the matching Pod count in the target domain after placement with the **global minimum**, under the documented eligible-domain rules. With counts A=2, B=2, C=1 and `maxSkew: 1`, placing another matching Pod into A gives 3−1=2, exceeding the bound. Placing it into C gives 2−1=1, passing this constraint. Other scheduling requirements still apply. [S2]

`ScheduleAnyway` instead uses imbalance as a placement preference. `minDomains` can make the global minimum zero when fewer eligible domains exist than required for that calculation. It does not conjure new Nodes or simply mean “start nothing until there are N zones.” Node-affinity/taint inclusion policies and the selector affect the counted set. Multiple hard constraints must all pass. [S2]

## 4 · Lab: observe the cost of strict rules on one Node

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/affinity.yaml" -f "$COURSE_LAB/spread.yaml"
k -n resources-lab wait --for=condition=Ready pod/affinity-client --timeout=90s
k -n resources-lab get pods -o wide
```

The [affinity fixture](labs/20-29-resources/affinity.yaml) creates two `anti-demo` replicas with required anti-affinity against the same application label on `kubernetes.io/hostname`. Only one can run on the single eligible Node. The other stays unscheduled. `affinity-client` requires co-location with an `anti-demo` Pod and can join the Node containing the first replica.

The [spread fixture](labs/20-29-resources/spread.yaml) requests two replicas with `maxSkew: 1`, `minDomains: 2`, hostname topology, and `DoNotSchedule`. There is one eligible domain, so the global minimum for this calculation is zero. One matching Pod can run; placing the second would give skew 2 and is blocked.

```bash
k -n resources-lab describe deployment anti-demo
k -n resources-lab describe deployment spread-demo
k -n resources-lab get pods -o custom-columns=NAME:.metadata.name,NODE:.spec.nodeName,PHASE:.status.phase
```

Inspect the individual Pending Pod's events for the actual rejected constraint. Remove this placement experiment afterward:

```bash
k -n resources-lab delete deployment anti-demo spread-demo
k -n resources-lab delete pod affinity-client --ignore-not-found
```

The automated check already cleaned up these fixtures after recording the result. Reapply them to explore again.

## 5 · Tradeoffs and remaining problems

| Choice | Gain | Cost / next concern |
| --- | --- | --- |
| Hard separation | Enforces a failure-domain placement rule | Recovery can stall when a domain is lost or full |
| Preferred separation | Allows useful work during constrained capacity | Reduced separation may lower resilience |
| Co-location | Can support locality goals | Couples failure domains and may increase contention |
| Balanced Pod counts | Explicit distribution objective | Equal counts do not guarantee equal traffic or equal resource use |
| Rich Pod relationship rules | Expresses workload dependencies | Scheduling cost and metadata complexity increase at scale |

Test rules under **domain loss and rolling updates**, not only steady state: a hard rule that blocks a surge Pod can stall a rollout. Anti-affinity spreads Pods; it does not replicate data or implement quorum.

## 6 · Predict before checking

1. Two replicas have hard hostname anti-affinity and only one eligible hostname. Can both run?
2. Does a preferred rule guarantee separation?
3. Does an affinity rule marked IgnoredDuringExecution evict a running Pod when a label changes?
4. With fewer domains than `minDomains`, is the global minimum necessarily the smallest existing domain count?

<details>
<summary>Check your reasoning</summary>

1. No.
2. No. It affects scoring.
3. No. That rule's placement requirement is not continuous eviction enforcement.
4. No. Under the documented hard-spread calculation, the minimum becomes zero.

</details>

## Expected result

Hard anti-affinity allows one `anti-demo` replica and leaves one Pending; `affinity-client` co-locates and becomes Ready; the hard spread example also runs one replica and blocks one with only one eligible hostname domain. Multi-node distribution is not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) — Node/Pod affinity, hard/soft rules, matching, and scale considerations.
- **[S2]** [Pod topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) — skew, eligible domains, selectors, and `minDomains`.

**Next:** [Taints and tolerations](lessons/0024-taints-tolerations.html) — permit selected workloads onto otherwise repelling Nodes.


### Mechanism snapshots

1. **Pod requirement — State the objective:** Spread web across zones. First identify the correlated failure you want to survive.
2. **Topology labels — Describe the topology:** A/B labeled zone=east/west. Rules operate on labels and matching Pods, not on a physical-world guarantee from a zone string.
3. **Eligible domains — Count eligible placement:** Hard maxSkew rule with missing capacity. Strict constraints can leave Pods Pending. Soft preferences trade separation for availability of placement.
4. **Scheduler — Select a feasible Node:** Filters and scores reflect configured rules. Successful initial spreading does not guarantee surviving storage, downstream systems or enough capacity after failure.

[Open this lesson with interactive controls](lessons/0023-affinity-topology.html).


<a id="lesson-24"></a>

# 24 · Taints and tolerations: permission to place

**Problem → repel by default → tolerate a specific obstacle** · About 35 minutes

[Previous: affinity and spread](lessons/0023-affinity-topology.html) · [Learning journey](index.html) · [Next: persistent storage](lessons/0025-persistent-storage.html)

Canvas frame **24 · Taints & tolerations — permission to place**

**Analogy:** A taint is a staff-only sign and a toleration is a matching badge.

**Where it breaks:** A badge permits consideration; it does not assign the visitor to that room.

**Web thread:** A `web` Pod needs both permission to use a reserved Node and an explicit placement rule if it must go there. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: selection does not reserve a pool

A special Node pool is intended for approved workloads. Labeling it and giving those workloads Node affinity attracts the intended Pods. But other Pods without that affinity may still fit those Nodes.

**Taints** let a Node repel Pods. A **toleration** on a Pod matches a taint and removes that placement obstacle. This lets operators describe a pool that ordinary workloads should avoid. Tolerating a taint does not force placement and does not bypass capacity, affinity, or storage constraints. [S1]

## The visual model

![Taints diagram: a NoSchedule Node taint filters out an ordinary Pod; a matching toleration permits consideration of another Pod, which must still pass requests, affinity, and storage checks.](diagrams/24-taints-tolerations.png)

[Full-size diagram](diagrams/24-taints-tolerations.png) · [Vector SVG](diagrams/24-taints-tolerations.svg) · [Editable frame](diagrams/24-taints-tolerations.excalidraw)

## 2 · Match key, value, and effect

Our local teaching taint is:

```text
learning.example.com/resources=reserved:NoSchedule
```

The matching Pod field is:

```yaml
tolerations:
  - key: learning.example.com/resources
    operator: Equal
    value: reserved
    effect: NoSchedule
```

`Equal` matches the value as well as the key/effect; `Exists` matches the key without specifying a value. An empty effect can match multiple effects, and an empty key with `Exists` is especially broad. Those forms are useful in specific infrastructure cases, but read their scope deliberately. [S1]

The scheduler conceptually starts with the Node's taints and removes the ones the Pod tolerates. The remaining taints determine whether a hard exclusion, soft avoidance, or execution-time effect applies. One tolerated taint does not cancel unrelated unmatched taints.

## 3 · The effect changes the contract

| Effect | New placement | Already bound Pods |
| --- | --- | --- |
| **NoSchedule** | Blocks Pods without a matching toleration | Does not itself evict existing Pods |
| **PreferNoSchedule** | Soft avoidance of unmatched Pods | Does not itself evict existing Pods |
| **NoExecute** | Rejects unmatched placement | Also causes eviction of bound Pods without appropriate toleration |

For NoExecute, `tolerationSeconds` can limit how long a Pod stays bound after the matching taint applies. Without that time limit, a matching toleration can tolerate continued residence. Condition-related taints and automatically added tolerations introduce further documented behavior. [S1]

A NoSchedule taint is therefore different from a command to clear a Node. The word “No” does not mean every existing workload is terminated.

## 4 · Architecture fit and dedication

Node `spec.taints` and Pod `spec.tolerations` are API fields. The scheduler uses them while evaluating Node eligibility. NoExecute also participates in the bound-Pod eviction path; it is more than a scheduling preference. [S1]

For a dedicated pool, combine:

1. A Node taint that repels unapproved workloads.
2. A narrow toleration on approved workloads.
3. Node selection/affinity that directs those workloads to the intended pool.
4. Appropriate authorization/admission controls over who may declare those fields.

The first two steps permit use; the third expresses attraction or requirement. These metadata fields alone are not a security isolation boundary. A subject allowed to create broadly tolerated workloads may undermine the intended allocation policy. Application authorization and tenant security still need their own controls. [S1, S2]

Directly setting `nodeName` bypasses scheduler handling of NoSchedule. It is not a sound ordinary workaround for an unschedulable Pod; NoExecute and runtime constraints can still matter. [S1]

## 5 · Lab: test a temporary NoSchedule gate

The [fixture](labs/20-29-resources/taints.yaml) contains two small standalone Pods, one with the exact toleration and one without. Run the bounded experiment from the repository root:

```bash
source labs/20-29-resources/env.sh
python3 scripts/verify-resource-lessons.py --section taints
k -n resources-lab get pod taint-blocked taint-tolerated -o wide
k get node k8s-visual-lab-control-plane -o jsonpath='{.spec.taints}{"\n"}'
```

The script explicitly targets the named single-node local course cluster. It adds only the teaching **NoSchedule** taint, observes that the untolerated Pod is unschedulable while the tolerated Pod starts, then removes its own taint in `finally`. It verifies removal and waits for the previously blocked Pod to start. Existing unrelated taints are preserved.

Consequently, the final Pod table shows **both** running. The verification record captures the intermediate distinction; the final state alone cannot show that a Pod was previously blocked. This illustrates why incident evidence needs timing.

NoExecute and eviction timing were not exercised. If an interrupted process leaves the specifically named teaching taint behind, inspect it and remove only that key/effect:

```bash
k taint node k8s-visual-lab-control-plane learning.example.com/resources:NoSchedule-
```

This command removes the placement gate; it does not delete Node data or workloads.

## 6 · Tradeoffs and what comes next

| Benefit | Cost or gap | Related mechanism |
| --- | --- | --- |
| Repel ordinary workloads | Approved Pods might still choose other Nodes | Node selector/affinity |
| Mark unsuitable or dedicated Nodes | Broad tolerations can defeat intended allocation | Admission and metadata ownership |
| Control residence with NoExecute | Can interrupt useful work and data operations | Replica design, graceful shutdown, and recovery/fencing |
| Infrastructure tolerations support agents | Agent overhead still consumes capacity | DaemonSet budgeting and priority policy |

Make pool ownership explicit: who may taint Nodes and which workloads may tolerate them. Treat a NoExecute change as evicting running work, not just gating new Pods.

## 7 · Predict before checking

1. Does a toleration force the Pod onto this Node?
2. Does NoSchedule evict Pods already running there?
3. Does matching one taint tolerate every taint on that Node?
4. If approved workloads must stay in a pool, is a toleration alone sufficient?

<details>
<summary>Check your reasoning</summary>

1. No. Other feasible Nodes and scoring still matter.
2. No.
3. No. Evaluate the remaining unmatched taints.
4. No. Add the corresponding placement requirement and governance.

</details>

## Expected result

During the experiment, NoSchedule blocks the untolerated Pod while the matching Pod is assigned; after the script removes the teaching taint, both Pods are Running and the Node's taint list no longer contains `learning.example.com/resources`. NoExecute behavior is not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) — matching, effects, dedication, time limits, and Node assignment behavior.
- **[S2]** [Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) — selection, affinity, and trusted Node labels.

**Next:** [PV/PVC and StorageClasses](lessons/0025-persistent-storage.html) — connect a Pod's execution placement to its data's location and lifetime.


### Mechanism snapshots

1. **Node taint — Repel ordinary work:** Node taint dedicated=batch:NoSchedule. A matching untolerated taint blocks ordinary new scheduling.
2. **Pod toleration — Permit an exception:** Pod tolerates dedicated=batch. A toleration removes this barrier; it does not force the Pod to that Node.
3. **Placement rules — Require the intended pool:** Add a corresponding selector or affinity. Reservation and attraction are different responsibilities. Other scheduler filters still apply.
4. **Execution — Distinguish effect:** NoExecute can evict existing Pods. NoSchedule governs new placement; NoExecute can affect existing work, including tolerationSeconds delays.

[Open this lesson with interactive controls](lessons/0024-taints-tolerations.html).


<a id="lesson-25"></a>

# 25 · PV/PVC and StorageClasses: data beyond a Pod's lifetime

**Problem → volume lifetime → storage claim and provisioning** · About 50 minutes

[Previous: taints and tolerations](lessons/0024-taints-tolerations.html) · [Learning journey](index.html) · [Next: StatefulSets](lessons/0026-statefulsets.html)

Canvas frame **25 · PV / PVC / StorageClass — data lifetimes**

**Analogy:** A PVC is like a rental request, a PV like a provisioned locker, and a StorageClass like the locker service.

**Where it breaks:** Binding, mounting, reclaim, and backend durability have distinct contracts.

**Web thread:** Keep `web` stateless in this example; attach a claim only when its data needs a persistent lifecycle. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: the replacement Pod starts with an empty world

A process writes a file inside its container. After replacement, the application needs that file, but container execution is disposable. A replacement Pod can run elsewhere and has a new identity.

Pinning a workload to a machine path couples data location to execution placement. Kubernetes separates a workload's **request for storage** from the **storage resource supplied**. Before learning those objects, distinguish the lifetimes they are meant to solve. [S1, S2]

## The visual model

![Persistent storage diagram: a Pod references a namespaced PVC, which binds to a cluster-scoped PV representing actual backend storage; a StorageClass drives provisioning, and different volume forms have different lifetimes.](diagrams/25-persistent-storage.png)

[Full-size diagram](diagrams/25-persistent-storage.png) · [Vector SVG](diagrams/25-persistent-storage.svg) · [Editable frame](diagrams/25-persistent-storage.excalidraw)

The API relationship arrows explain references and provisioning. File reads do not stream through a PVC API object.

## 2 · First choose the lifetime

| Location | Lifetime / role | Suitable example |
| --- | --- | --- |
| Container writable layer | Tied to that container execution | Disposable generated files |
| `emptyDir` volume | Created for a Pod; survives container crashes within that Pod, removed when the Pod is removed | Shared scratch space or cache |
| Persistent volume through a claim | Lifecycle independent of a particular Pod | Data a replacement must reopen |

`emptyDir` can use Node storage or a memory-backed medium. Memory-backed writes count toward the memory of the container that wrote them; Lesson 20 used that behavior in its bounded OOM experiment. It is still Pod-scoped storage, not persistence across Pod replacement. [S1]

Persistence describes a lifecycle boundary. It does not by itself mean replication, snapshots, backup, encryption, or survival of every machine/datacenter loss.

## 3 · Three objects and the actual backend

| Object | Scope | Responsibility |
| --- | --- | --- |
| **PersistentVolumeClaim (PVC)** | Namespace | Requests capacity, access mode, class, and other storage requirements |
| **PersistentVolume (PV)** | Cluster | Represents supplied storage and its capabilities, topology, and reclamation policy |
| **StorageClass** | Cluster | Describes a provisioner and provisioning policy/parameters |
| **Storage backend** | Implementation-specific | Stores the bytes and determines actual availability/durability characteristics |

A PVC binds exclusively to a compatible PV. The Pod references the claim by name in its namespace. A bound claim can remain after its consuming Pod disappears. [S2]

**Static provisioning:** an administrator pre-creates appropriate PVs. **Dynamic provisioning:** a configured provisioner uses a StorageClass to supply storage for a claim. Merely creating a class name or a YAML PVC does not install a driver or manufacture a working storage backend. Kubernetes commonly uses CSI integrations; our already installed local class uses a local-path provisioner. [S2–S4]

An explicit `storageClassName` requests that class. An omitted field can use the default class; an explicitly empty class name has different semantics and can request storage without a class. Check the actual cluster defaults rather than assuming `standard` exists everywhere. [S2, S3]

The Pod never names the PV. It names the **claim**, then mounts the volume into a container:

```yaml
# PersistentVolumeClaim
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: standard
  resources:
    requests:
      storage: 128Mi
---
# Pod template (excerpt)
spec:
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: course-data   # PVC in the same namespace
  containers:
  - name: app
    volumeMounts:
    - name: data               # matches volumes[].name
      mountPath: /data
```

### Modes and capacity are contracts to inspect

- `ReadWriteOnce` (RWO): read-write access from one **Node**; multiple Pods on that Node may still use it.
- `ReadOnlyMany` (ROX): read-only mounting capability across Nodes.
- `ReadWriteMany` (RWX): read-write mounting capability across Nodes.
- `ReadWriteOncePod` (RWOP): single-Pod access constraint, requiring supported CSI storage and prerequisites.

Support depends on the storage integration. Ordinary access mode declarations are not a general application authorization or filesystem write-protection mechanism. In particular, RWO is not a distributed single-writer lock. [S2]

Likewise, requested capacity participates in matching/provisioning; do not infer a universally enforced per-directory filesystem quota from `requests.storage: 128Mi`. Verify the selected backend's actual behavior.

## 4 · Storage and scheduling must agree

A volume may be available only in a zone or on a particular Node. Binding/provisioning it immediately without knowing the Pod's placement requirements can leave compute and storage incompatible.

`volumeBindingMode: WaitForFirstConsumer` delays binding/provisioning until there is a consuming Pod and coordinates with scheduling constraints. Pending can be expected during this wait. Do not bypass the scheduler with `nodeName` in that flow; use scheduler-aware selection/affinity. [S3]

After binding and placement, kubelet and the storage integration prepare the mount. `Bound` does not prove attachment/mount success or application data correctness. Diagnose claim events, PV topology, Pod scheduling, mount events, and application reads separately.

## 5 · Lab: compare a PVC with emptyDir after replacement

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k get storageclass standard -o yaml
k apply -f "$COURSE_LAB/pvc.yaml"
k -n resources-lab get pvc course-data
k apply -f "$COURSE_LAB/volume-reader.yaml"
k -n resources-lab rollout status deployment/volume-reader --timeout=120s
```

The local `standard` class uses `WaitForFirstConsumer`. On a first run, expect the claim to be Pending before the consuming Pod exists, then Bound. On later runs it may already be Bound; reapplying a retained claim does not recreate that initial transition.

Write public teaching markers to both locations, then replace the managed reader Pod:

```bash
LAB_READER="$(course_resource_pod volume-reader)"
OLD_UID="$(k -n resources-lab get pod "$LAB_READER" -o jsonpath='{.metadata.uid}')"
k -n resources-lab exec "$LAB_READER" -- sh -c \
  'printf "persistent teaching marker\n" > /data/note; printf "temporary\n" > /scratch/note'
k -n resources-lab delete pod "$LAB_READER"
LAB_READER="$(course_replacement_pod volume-reader "$OLD_UID")"
k -n resources-lab exec "$LAB_READER" -- cat /data/note
k -n resources-lab exec "$LAB_READER" -- test ! -f /scratch/note
k -n resources-lab get pvc course-data -o wide
```

The PVC-backed marker remains; the `emptyDir` marker disappears. The reader's startup command does not recreate those files. This makes the observation a meaningful persistence check.

The Deployment uses Recreate for this single-consumer teaching example. That avoids deliberately overlapping its replacement Pods, but is not a general database fencing or high-availability design.

## 6 · Plan deletion and recovery before declaring durability

A released PV's reclaim policy can be **Retain** or **Delete**. Retain leaves manual reclamation/data handling responsibilities. Delete can remove both the PV and its backing storage asset, depending on the integration. Dynamically provisioned PVs inherit the StorageClass policy at creation; changing a class later does not retroactively rewrite every existing PV. [S2, S3]

Our local class has **Delete** reclaim policy. The lab retains its claims and teaching data; deleting a claim or its namespace is not the cleanup step demonstrated here.

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Data survives Pod replacement | Node-local backend can still be lost with its Node/cluster | Replicated storage, backup/restore, and failure tests |
| Application requests a class | Capacity, latency, access, and topology vary | Platform storage offerings and driver capabilities |
| Claims separate storage from Pods | Per-replica membership still needs identity | StatefulSets |
| A retained volume preserves bytes | It may preserve corruption or obsolete data too | Recovery points, restore validation, retention policy |

Surviving Pod replacement on one local Node proves one lifecycle boundary, not disaster recovery; define backup, restore, and deletion ownership separately.

## 7 · Predict before checking

1. Does `emptyDir` survive a container restart within the same Pod? What about Pod replacement?
2. Does RWO mean exactly one Pod can write?
3. Does a bound PVC prove data survives deleting the local cluster?
4. Can WaitForFirstConsumer legitimately leave a new unused claim Pending?

<details>
<summary>Check your reasoning</summary>

1. It survives the container restart, but not removal/replacement of the Pod.
2. No. RWO is a Node-level access mode.
3. No. Backend durability and failure recovery remain separate.
4. Yes. The first consumer supplies placement context.

</details>

## Expected result

The claim binds once its first consumer is scheduled; the PVC marker survives reader Pod replacement and the `emptyDir` marker is gone. The local backend is local-path with Delete reclaim policy. Node/cluster-loss recovery and quota enforcement are not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Volumes](https://kubernetes.io/docs/concepts/storage/volumes/) — container/Pod lifetimes and `emptyDir`.
- **[S2]** [Persistent volumes](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) — claims, binding, modes, lifecycle, topology, and reclamation.
- **[S3]** [StorageClasses](https://kubernetes.io/docs/concepts/storage/storage-classes/) — provisioners, defaults, reclaim policy, and delayed binding.
- **[S4]** [Dynamic volume provisioning](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/) — supplying storage on demand.

**Next:** [StatefulSets](lessons/0026-statefulsets.html) — give each logical replica a stable identity and its own claim.


### Mechanism snapshots

1. **Pod volume need — Choose a lifetime:** emptyDir belongs to Pod P. A container restart in P can retain emptyDir; replacing P removes that Pod-scoped data.
2. **PVC/StorageClass — Request durable storage:** PVC data; StorageClass fast. A claim asks for storage. Provisioning and binding depend on drivers, capacity, policy and topology.
3. **PV/backend — Bind actual storage:** PVC data ↔ PV pv-1 ↔ backend. The API objects describe and connect storage; they are not the application bytes themselves.
4. **Replacement Pod — Attach to replacement:** Pod Q mounts retained claim. Deletion/retention policy and access modes matter. Persistence across Pod replacement is not backup or automatic database recovery.

[Open this lesson with interactive controls](lessons/0025-persistent-storage.html).


<a id="lesson-26"></a>

# 26 · StatefulSets: stable identity and per-member storage

**Problem → logical membership → replaceable execution** · About 45 minutes

[Previous: persistent storage](lessons/0025-persistent-storage.html) · [Learning journey](index.html) · [Next: Jobs](lessons/0027-jobs.html)

Canvas frame **26 · StatefulSets — stable identity and claims**

**Analogy:** A StatefulSet is like numbered seats with a personal locker for each member.

**Where it breaks:** Stable identity and ordering do not create database quorum or safe failover by themselves.

**Web thread:** A stateful companion that stores data for `web` may need stable member identity; the frontend itself does not automatically need a StatefulSet. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: these replicas are not interchangeable

A database member may own a particular disk and participate under a stable member name. Replacing it with an arbitrary Pod and an arbitrary empty disk is not equivalent to adding another stateless HTTP replica.

A Deployment maintains interchangeable replicas. A **StatefulSet** maintains stable identities for logical members, with ordered management behavior and optional per-member persistent claims. Execution is still disposable: the replacement Pod is a new object. [S1]

## The visual model

![StatefulSet diagram: ledger-0 and ledger-1 each keep a stable logical name and a distinct PVC; replacing execution changes Pod UID/IP while the member reuses its claim. Headless Service supplies network identity.](diagrams/26-statefulsets.png)

[Full-size diagram](diagrams/26-statefulsets.png) · [Vector SVG](diagrams/26-statefulsets.svg) · [Editable frame](diagrams/26-statefulsets.excalidraw)

Our `ledger` fixture is an identity-file demonstration, not a database or replication system.

## 2 · Four identities to keep separate

| Identity | Example | Replacement behavior |
| --- | --- | --- |
| StatefulSet member name/ordinal | `ledger-0` | Reused for that logical member |
| Pod object UID | A unique API identifier | Changes when that Pod object is replaced |
| Network address | A Pod IP | Can change; stable name does not mean stable IP |
| Per-member claim | `data-ledger-0` | Existing claim can be reused by its replacement |

The StatefulSet's `serviceName` associates it with a **headless Service** that you create. A member's DNS identity can have the form `ledger-0.ledger.<namespace>.svc.<cluster-domain>`. DNS publication/readiness and caching still matter; stable identity does not promise immediate successful resolution under every transition. [S1, S2]

`volumeClaimTemplates` supplies a PVC template for each member. `data-ledger-0` and `data-ledger-1` are different claims. Creating them does not copy application bytes between members. [S1]

The essential wiring in the [fixture](labs/20-29-resources/statefulset.yaml):

```yaml
kind: StatefulSet
metadata:
  name: ledger
spec:
  serviceName: ledger          # headless Service (clusterIP: None) you create
  replicas: 2
  selector:
    matchLabels: {app: ledger}
  template:
    spec:
      containers:
      - name: app
        volumeMounts:
        - name: data           # matches the claim template name
          mountPath: /data
  volumeClaimTemplates:        # one PVC per member: data-ledger-0, data-ledger-1
  - metadata:
      name: data
    spec:
      accessModes: [ReadWriteOnce]
      storageClassName: standard
      resources:
        requests:
          storage: 128Mi
```

Claim names follow `<template>-<statefulset>-<ordinal>`. Unlike a Deployment, the Pod template does not list a `persistentVolumeClaim` volume; the controller adds it per member.

## 3 · Architecture fit and ordering

The StatefulSet controller reconciles logical members and associated claims through the API. The scheduler still places each Pod; kubelet/runtime/storage still prepare execution. A stable member can remain Pending if compatible storage or feasible compute is unavailable.

The default `podManagementPolicy: OrderedReady` creates lower ordinals first and waits for readiness before advancing. Scale-down ordinarily removes higher ordinals first. `Parallel` changes Pod management behavior. Management policy, update strategy, readiness, and claim-retention policy are separate controls. [S1]

A not-ready member can block ordered progress. Default rolling update behavior can need manual intervention after a bad update; reverting a template is not a universal promise that every blocked member repairs itself. Prefer a deliberate recovery procedure over assuming the controller understands database health. [S1]

### Storage retention is explicit

By default, associated claims are retained when scaling down or deleting the StatefulSet. Current Kubernetes also supports `persistentVolumeClaimRetentionPolicy` controls for `whenScaled` and `whenDeleted`. Our fixture explicitly sets both to Retain. [S1]

Claim retention and PV reclaim policy are different layers. A retained PVC prevents releasing its storage merely because a member is scaled down. If that claim is later deleted, the bound PV's reclaim behavior becomes relevant. Inspect both layers before cleanup.

## 4 · Lab: replace a member, then scale down and up

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/statefulset.yaml"
k -n resources-lab rollout status statefulset/ledger --timeout=150s
k -n resources-lab get pods -l app=ledger -o wide
k -n resources-lab get pvc data-ledger-0 data-ledger-1
```

The template writes its member name to `/data/identity` on first startup, then sleeps. The headless Service expresses network identity; this fixture does not implement a network database server on its illustrative port.

Write a separate marker that the startup command does not recreate:

```bash
k -n resources-lab exec ledger-0 -- sh -c \
  'printf "member-zero retained data\n" > /data/manual-marker'
OLD_UID="$(k -n resources-lab get pod ledger-0 -o jsonpath='{.metadata.uid}')"
k -n resources-lab get pvc data-ledger-0 -o jsonpath='{.metadata.uid}{"\n"}'
k -n resources-lab delete pod ledger-0
until NEW_UID="$(k -n resources-lab get pod ledger-0 -o jsonpath='{.metadata.uid}' 2>/dev/null)" &&
  [ -n "$NEW_UID" ] && [ "$NEW_UID" != "$OLD_UID" ]; do sleep 2; done
k -n resources-lab wait --for=condition=Ready pod/ledger-0 --timeout=150s
k -n resources-lab exec ledger-0 -- cat /data/manual-marker
echo "old=$OLD_UID new=$NEW_UID"
k -n resources-lab get pvc data-ledger-0 -o jsonpath='{.metadata.uid}{"\n"}'
```

Expect the name and claim to be reused, the Pod UID to change, and the independent marker to remain. Reading only a startup-generated member name would be a weaker data-retention test because a new empty disk could regenerate that same text.

Now observe claim retention:

```bash
k -n resources-lab scale statefulset/ledger --replicas=1
k -n resources-lab wait --for=delete pod/ledger-1 --timeout=90s
k -n resources-lab get pods -l app=ledger
k -n resources-lab get pvc data-ledger-1
k -n resources-lab scale statefulset/ledger --replicas=2
k -n resources-lab rollout status statefulset/ledger --timeout=150s
k -n resources-lab get pod ledger-1 -o jsonpath='{.spec.volumes[?(@.name=="data")].persistentVolumeClaim.claimName}{"\n"}'
```

`ledger-1` is gone while `data-ledger-1` stays Bound; the returning `ledger-1` mounts that same claim. The verifier also writes independent markers to both members and checks them across replacement and scale-down/up.

## 5 · What this solves, and what it leaves to the application

| Provided | Still needed | Related mechanism |
| --- | --- | --- |
| Stable logical member identity | Leader election, membership, replication, and quorum | Database protocol or an application-specific operator |
| Per-member storage association | Backend durability, topology, recovery, and backup | Storage design and restore tests |
| Ordered management | Meaningful readiness and safe membership transitions | Application health and change procedures |
| Replacement execution | Proof that an old member can no longer act | Fencing and failure recovery |

Be careful with force deletion and network partitions. Removing a Pod object from the API does not prove that its old process has stopped on an unreachable machine. A stateful system must avoid two processes acting as the same logical member or writer. StatefulSet identity is useful infrastructure; it is not a substitute for fencing. [S1]

Choose a Deployment when replicas are interchangeable and no stable per-replica identity is required. Choose a StatefulSet when those identities or ordering semantics are part of the application's contract. Choosing StatefulSet for every application with any persistent data adds complexity without automatically improving correctness.

## 6 · Predict before checking

1. Does the returning `ledger-0` have to retain its old Pod UID?
2. Does `volumeClaimTemplates` replicate member 0's bytes to member 1?
3. Does the fixture's scale-down delete member 1's PVC?
4. Does force-deleting an unreachable member prove it stopped executing?

<details>
<summary>Check your reasoning</summary>

1. No. Logical identity and API object identity differ.
2. No. Claims provision storage; replication belongs elsewhere.
3. No. The explicit retention policy keeps it.
4. No. Establish fencing/recovery evidence separately.

</details>

## Expected result

The replaced `ledger-0` has a new Pod UID but the same name, PVC UID, and manual marker; scale-down retains `data-ledger-1` and scale-up reuses it. Database replication, quorum, fencing, and storage failover are not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [StatefulSets](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) — identity, ordering, claims, retention, updates, and limitations.
- **[S2]** [Basic StatefulSet tutorial](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/) — observable member, network, and storage behavior.
- **[S3]** [Persistent volumes](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) — independent storage lifecycle and reclamation.

**Next:** [Jobs](lessons/0027-jobs.html) — reconcile finite work toward successful completion.


### Mechanism snapshots

1. **StatefulSet — Declare ordered members:** db replicas=2. A StatefulSet manages stable logical member identities and template-based work.
2. **Member identity — Keep ordinal identity:** db-0 and db-1. A replacement db-0 has a new Pod UID even though the logical name persists.
3. **PVC — Associate per-member storage:** data-db-0 retained for member 0. Claim naming and retention policy help preserve association; inspect policy before scale-down or deletion.
4. **Application protocol — Recover application membership:** Database replication and leader protocol. Stable names and volumes do not implement replication, consistency or quorum for the application.

[Open this lesson with interactive controls](lessons/0026-statefulsets.html).


<a id="lesson-27"></a>

# 27 · Jobs: completion, retries, and side effects

**Problem → finite work → bounded retry and completion** · About 40 minutes

[Previous: StatefulSets](lessons/0026-statefulsets.html) · [Learning journey](index.html) · [Next: CronJobs](lessons/0028-cronjobs.html)

Canvas frame **27 · Jobs — completion, retries and side effects**

**Analogy:** A Job is like a task card with a completion condition and bounded retries.

**Where it breaks:** Retrying a task can repeat an external side effect.

**Web thread:** A finite `web` maintenance or report task belongs in a Job, not in the long-running frontend Deployment. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: this program should finish

An import, report, or migration should execute to completion and stop. If its machine disappears, another attempt may be useful. But keeping a fixed number of service processes alive forever is the wrong target.

A standalone Pod has no workload controller tracking completion intent. A Deployment maintains running replicas and its normal restart behavior does not model a finished task. A **Job** reconciles finite work toward a required completion outcome, with configurable retry, parallelism, and termination controls. [S1]

## The visual model

![Job diagram: three logical task indexes progress through successful, failed/retried, and queued execution; completion count, intended parallelism, retry bounds, runtime deadline, and cleanup are separate concerns.](diagrams/markdown/27-jobs.png)

[Full-size diagram](diagrams/markdown/27-jobs.png) · [Vector SVG](diagrams/27-jobs.svg) · [Editable frame](diagrams/27-jobs.excalidraw)

The task index is logical work identity. A Pod is an attempt to execute work. Conflating them makes duplicate side effects easy to overlook.

## 2 · Read the controls as separate questions

| Field | Question answered |
| --- | --- |
| `completions` | How many successful completions are required? |
| `parallelism` | How much active execution is intended concurrently? |
| `completionMode` | Count unindexed successes or track indexed logical tasks? |
| Pod `restartPolicy` | Does this Pod restart its container after failure? |
| `backoffLimit` | How much failure retry is allowed under this Job's retry model? |
| `activeDeadlineSeconds` | How long may this Job remain active? |
| `ttlSecondsAfterFinished` | When may finished Job objects be cleaned up? |

Where each field sits (from the lab's [Indexed Job](labs/20-29-resources/jobs.yaml)):

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: batch-indexed
spec:                           # Job-level controls
  completionMode: Indexed
  completions: 3
  parallelism: 2
  backoffLimit: 1
  activeDeadlineSeconds: 90
  ttlSecondsAfterFinished: 86400
  template:
    spec:                       # Pod-level controls
      restartPolicy: Never
      containers:
      - name: app
        image: docker.io/library/busybox:1.37.0
        command: [sh, -c, 'printf "completed task index %s\n" "$JOB_COMPLETION_INDEX"']
```

For Job Pods, use `Never` or `OnFailure`, not `Always`. With Never, failed attempts remain separate Pods and are easier to inspect. OnFailure can retry the container within the same Pod; Job-level replacement is another layer. [S1]

`parallelism` is not a guarantee that exactly N processes run at every instant. Capacity, failure handling, terminating Pods, and controller behavior affect actual execution. Even a Job with one completion and parallelism one may start the same program more than once. [S1]

### Indexed work

An Indexed Job with three completions has logical indexes 0, 1, and 2. Workers can use `JOB_COMPLETION_INDEX` to select their partition. The controller tracks completed indexes. Duplicate attempts for an index are still possible; an index is not a universal exactly-once execution lock. The worker's partitioning and side-effect protocol must remain correct under retries. [S1]

## 3 · Architecture fit: execution evidence versus durable outcome

The Job controller creates Pods and observes completion/failure through the API. The scheduler places each unscheduled Pod. Kubelet starts its containers and reports their state. These loops remain separate from the task's database writes, messages, files, or external requests.

A worker can commit a business effect and then lose connectivity or crash before Kubernetes records successful termination. Retrying may repeat that effect. Exit success can also be misleading if the program returns zero before its intended durable effect actually completes.

Therefore, design retries around a durable task identity, idempotent operations, deduplication, or appropriate transactional coordination. The required mechanism depends on the business system. The Kubernetes Job API does not supply an atomic transaction across Pod completion and your external database. [S1]

## 4 · Lab: complete three indexes and stop a bounded failure

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/jobs.yaml"
k -n resources-lab wait --for=condition=Complete job/batch-indexed --timeout=120s
k -n resources-lab wait --for=condition=Failed job/batch-fail --timeout=120s
k -n resources-lab get jobs
k -n resources-lab get pods -l lesson=batch
```

The [Indexed Job](labs/20-29-resources/jobs.yaml) requests three completions and parallelism two. Each worker prints its index and exits successfully. Inspect the controller's completion evidence:

```bash
k -n resources-lab get job batch-indexed -o jsonpath='{.status.completedIndexes}{"\n"}{.status.succeeded}{"\n"}'
k -n resources-lab logs -l batch.kubernetes.io/job-name=batch-indexed --prefix
k -n resources-lab describe job batch-fail
```

`batch-fail` intentionally exits nonzero, uses Never and `backoffLimit: 1`, and also has an overall deadline. Expect two failed Pods (the first attempt plus one retry) and a `BackoffLimitExceeded` reason. This is a teaching outcome, not an unexpected broken application.

The successful Job should report completed indexes `0-2` and three successes. Neither fixture performs a real business side effect, so these results cannot verify an exactly-once payment/import protocol.

Reapplying an already completed Job does not mean “run it again.” For a new run, create a new Job identity, or use the verifier's explicit reset of these named teaching Jobs:

```bash
python3 scripts/verify-resource-lessons.py --section jobs
```

It deletes and recreates only `batch-indexed` and `batch-fail` in the course namespace. Completed fixtures have a one-day TTL so evidence is available for inspection without indefinite retention.

## 5 · Tradeoffs and related concepts

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Retry interrupted finite work | Attempts can repeat external effects | Durable task IDs and idempotency/deduplication |
| Parallel execution | Shared dependencies can overload before the cluster does | Requests, quotas, concurrency budgets, and rate control |
| Bounded retry/deadline | A failed Job still needs an owner and recovery decision | Alerts, diagnostic retention, and explicit replay procedures |
| Indexed partitions | Data partitioning and duplicate-index safety remain application concerns | Durable checkpoints and partition-aware workers |
| Automatic cleanup | Deleting evidence too early hinders diagnosis | Central logs and deliberate retention |

Advanced Job features include failure policies, per-index retry controls, suspension, and other versioned capabilities. Start with the business retry contract before adding control fields. More retry capacity does not repair a deterministic bad input or make a non-idempotent operation safe. [S1]

A Pod UID is attempt identity, not a business deduplication key; define a durable task ID that survives retries.

## 6 · Predict before checking

1. A worker commits a payment, then dies before reporting success. Can the Job retry it?
2. Does parallelism one guarantee exactly-once execution?
3. Does TTL limit how long the running task may execute?
4. Does applying an unchanged completed Job create a fresh execution?

<details>
<summary>Check your reasoning</summary>

1. Yes. The application must prevent duplicate business effects.
2. No.
3. No. TTL handles cleanup after finishing; activeDeadlineSeconds bounds active Job duration.
4. No. Use deliberate new-run identity or an explicit fixture reset.

</details>

## Expected result

`batch-indexed` is Complete with indexes 0–2 and three successes; `batch-fail` is Failed with `BackoffLimitExceeded` and two failed Pods. Exactly-once business effects are not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) — completions, parallelism, indexes, retry behavior, deadlines, cleanup, and duplicate-execution implications.

**Next:** [CronJobs](lessons/0028-cronjobs.html) — add a calendar trigger and reason about lateness and overlap.


### Mechanism snapshots

1. **Job — Declare finite work:** Job report: completions=1. The objective is successful completion, unlike a long-running Deployment.
2. **Pod attempt — Retry failed execution:** Attempt A fails; attempt B starts. Retries can duplicate work and sometimes overlap; execution identity is not a business transaction.
3. **Durable side effect — Protect the effect:** Unique report key prevents duplicate publication. Use application idempotency or durable transactional boundaries where repeating a side effect is unsafe.
4. **Completion — Report completion:** Job condition Complete. A successful process exit is execution evidence. Verify that the required business output exists and is correct.

[Open this lesson with interactive controls](lessons/0027-jobs.html).


<a id="lesson-28"></a>

# 28 · CronJobs: calendar intent, lateness, and overlap

**Problem → recurring trigger → Jobs with explicit timing policy** · About 40 minutes

[Previous: Jobs](lessons/0027-jobs.html) · [Learning journey](index.html) · [Next: DaemonSets](lessons/0029-daemonsets.html)

Canvas frame **28 · CronJobs — calendar triggers and missed runs**

**Analogy:** A CronJob is like an alarm clock that asks for a task to start at a scheduled time.

**Where it breaks:** Scheduling is approximate and does not guarantee exactly one successful business outcome.

**Web thread:** A scheduled task supporting `web` still needs an idempotent Job and a monitored result. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: who starts tomorrow's task?

A Job can run a report once. A daily report also needs a durable recurring trigger. A laptop cron process depends on that laptop, and manually creating each Job moves the schedule into someone's memory.

A **CronJob** stores a schedule and a Job template in Kubernetes. Its controller creates Jobs at approximately the intended times. Job execution, Pod placement, runtime, retries, and the durable business result remain separate responsibilities. [S1, S2]

## The visual model

![CronJob diagram: schedule and controller create a Job, whose Pods execute and produce an independently verified outcome. Late-start deadline, overlap policy, and Job runtime deadline are separate controls.](diagrams/markdown/28-cronjobs.png)

[Full-size diagram](diagrams/markdown/28-cronjobs.png) · [Vector SVG](diagrams/28-cronjobs.svg) · [Editable frame](diagrams/28-cronjobs.excalidraw)

A line on the calendar is neither an instantaneous process start nor proof that useful work finished.

## 2 · Five fields of time, then a Job template

```yaml
spec:
  schedule: "0 3 * * 1"
  timeZone: Etc/UTC
  concurrencyPolicy: Forbid
  startingDeadlineSeconds: 300
  jobTemplate:
    spec:
      activeDeadlineSeconds: 900
      template:
        spec:
          restartPolicy: Never
          # containers omitted here; see the complete lab manifest
```

The example schedule means Monday at 03:00 in the specified timezone. The five fields are minute, hour, day of month, month, and day of week. Use `spec.timeZone` rather than embedding `TZ` or `CRON_TZ` in the expression. Without an explicit zone, the controller manager's local timezone affects interpretation. [S1]

`jobTemplate` describes **future Jobs**. Changing it does not rewrite already created Jobs or their Pods. The Job controller still handles finite execution as in Lesson 27.

## 3 · Three timing policies that solve different problems

| Control | Meaning | Does not mean |
| --- | --- | --- |
| CronJob `startingDeadlineSeconds` | How late a missed scheduled occurrence may be started | Maximum runtime of an already started task |
| CronJob `concurrencyPolicy` | How this CronJob treats overlap with its own running Jobs | Global lock across every CronJob or external side effect |
| Job `activeDeadlineSeconds` | Limit on that Job's active duration | Deadline for catching up an old schedule |

Concurrency choices:

- **Allow**: permits concurrent Jobs; default.
- **Forbid**: does not start a new overlapping Job for this CronJob; occurrences can be skipped or affected by deadline handling.
- **Replace**: replaces its unfinished Job with a new occurrence.

Stopping old execution does not undo a committed database write. A concurrency setting cannot replace application idempotency or transactional coordination. [S1]

`suspend: true` stops future Job starts. It does **not** stop Jobs already created. Suspended occurrences count as missed schedules; resumption interacts with missed-run/deadline rules. Decide whether delayed work is still useful instead of assuming every old occurrence should be replayed. [S1]

## 4 · Architecture fit and delivery guarantees

The CronJob controller observes time and API state, creates a Job, and reports scheduling history. The Job controller then creates Pods; the scheduler assigns them; kubelet starts execution. Delays or failures can occur at every boundary.

Official documentation states that, in some circumstances, a CronJob can create two Jobs or no Job for an occurrence. Therefore, Jobs should be idempotent. A short starting deadline can also make occurrences miss the controller's checking cadence; the documentation specifically cautions about values below ten seconds. Missed-schedule limits and controller availability matter. [S1]

For current supported versions, the created Job can carry `batch.kubernetes.io/cronjob-scheduled-timestamp`, representing its intended schedule time. Compare that with actual creation/start/completion and the business effect. History limits and finished-Job TTL are retention controls; they do not prove successful task delivery. [S1, S2]

## 5 · Lab: template execution versus actual calendar execution

Our [fixture](labs/20-29-resources/cronjob.yaml) uses a one-minute UTC schedule, Forbid, a 30-second starting deadline, and starts **suspended**.

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/cronjob.yaml"
k -n resources-lab get cronjob heartbeat
```

A manual Job from the template tests its execution, without proving the schedule controller fired:

```bash
k -n resources-lab create job --from=cronjob/heartbeat heartbeat-exploration
k -n resources-lab wait --for=condition=Complete job/heartbeat-exploration --timeout=90s
k -n resources-lab logs job/heartbeat-exploration
```

Job names are unique, so rerunning that command fails with `AlreadyExists`. Delete the old exploration Job first (`k -n resources-lab delete job heartbeat-exploration`) or choose a new name such as `heartbeat-exploration-2`.

For the complete bounded observation, use:

```bash
python3 scripts/verify-resource-lessons.py --section cronjobs
k -n resources-lab get cronjob heartbeat -o jsonpath='{.spec.suspend}{"\n"}'
k -n resources-lab get jobs
```

The script checks a manual template Job, temporarily unsuspends this CronJob, waits for a **new Job owned by its controller**, suspends it again in `finally`, and waits for that Job's completion. It may take roughly a minute or longer depending on timing and reconciliation. It leaves no recurring active schedule.

Read the controller-created Job's intended time from its annotation:

```bash
k -n resources-lab get jobs -o custom-columns='NAME:.metadata.name,SCHEDULED:.metadata.annotations.batch\.kubernetes\.io/cronjob-scheduled-timestamp'
```

Expect a whole-minute UTC timestamp only on the scheduled Job, not on the manual one. The fixture uses UTC so the schedule does not depend on your local timezone.

## 6 · Tradeoffs and related concepts

| Decision | Gain | Remaining problem |
| --- | --- | --- |
| Forbid | Avoids this controller's intended overlap | Long tasks can suppress useful occurrences |
| Replace | Prioritizes a newer occurrence | Interrupted work may already have committed partial effects |
| Allow | Can keep up with independent occurrences | Concurrent load and duplicate-effect handling |
| Tight late-start deadline | Avoids stale work | Missed useful work needs an explicit recovery decision |
| Keep little history | Limits API object accumulation | Durable logs/outcome tracking must live elsewhere |

“A Job was created” is weaker than “today's report is durable by 04:00.” Monitor the last successful outcome, not just Job creation. For multi-step dependencies, prefer a workflow system over chained CronJobs.

## 7 · Predict before checking

1. Does suspending a CronJob stop its already running Job?
2. Does Forbid coordinate every independent CronJob writing to one table?
3. Is startingDeadlineSeconds the task runtime limit?
4. Does a successful manually created template Job prove the calendar trigger works?

<details>
<summary>Check your reasoning</summary>

1. No.
2. No. Its scope is Jobs created by that CronJob.
3. No. Distinguish start lateness from active Job duration.
4. No. Observe a controller-created scheduled Job separately.

</details>

## Expected result

The manual template Job and one controller-created scheduled Job both complete; only the scheduled Job carries the timestamp annotation; `heartbeat` ends with `suspend: true`. Overlap/missed-schedule cases and exactly-once business effects are not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) — schedules, timezones, deadlines, overlap, suspension, retention, and limitations.
- **[S2]** [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) — execution/retry/completion and finished-object lifecycle.

**Next:** [DaemonSets](lessons/0029-daemonsets.html) — reconcile a Node-local agent across eligible machines.


### Mechanism snapshots

1. **CronJob schedule — Set calendar intent:** 0 2 * * * with explicit time zone. A CronJob adds scheduled creation of Jobs; it is not a continuously running application timer.
2. **Job creation — Create an eligible Job:** Scheduled occurrence → Job object. Controller delay, suspension and starting deadline influence missed or late occurrences.
3. **Overlap policy — Handle overlap:** Forbid skips starting while prior Job runs. Allow, Forbid and Replace describe overlap policy, not exactly-once effects.
4. **Business outcome — Verify the outcome:** Report for business date exists once. Jobs still need idempotency, retries and outcome monitoring. Manually triggering a Job does not test the actual calendar path.

[Open this lesson with interactive controls](lessons/0028-cronjobs.html).


<a id="lesson-29"></a>

# 29 · DaemonSets: one agent per eligible Node

**Problem → Node coverage → controller-managed local agents** · About 35 minutes

[Previous: CronJobs](lessons/0028-cronjobs.html) · [Learning journey](index.html)

Canvas frame **29 · DaemonSets — one agent per eligible Node**

After this lesson, use the [stage synthesis](reference/0004-20-29-synthesis.html) to connect resource decisions to Node failure and replacement.

**Analogy:** A DaemonSet is like assigning one local facilities agent to every eligible building.

**Where it breaks:** Eligibility, capacity, and rollout behavior can change which Nodes actually run an agent.

**Web thread:** A node-level agent may support the `web` platform, but it is not another replica of the web application. · [stage map](diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: the right count is the number of machines

A log collector or Node monitoring agent should run beside workloads on each intended Node. As Nodes join or leave, the agent population should follow them. Setting a Deployment's replica count to today's Node count does not establish that placement relationship.

A **DaemonSet** reconciles Node coverage: it maintains a Pod on every eligible Node, or a selected subset. It is useful for Node-local facilities such as logging, monitoring, networking, or storage agents. The desired membership is tied to Nodes rather than interchangeable replica count or calendar occurrences. [S1]

## The visual model

![DaemonSet diagram: eligible Linux Nodes each receive an agent Pod while an excluded Node has no desired agent. The controller maintains Node membership and the default scheduler normally handles assignment.](diagrams/markdown/29-daemonsets.png)

[Full-size diagram](diagrams/markdown/29-daemonsets.png) · [Vector SVG](diagrams/29-daemonsets.svg) · [Editable frame](diagrams/29-daemonsets.excalidraw)

The three-Node fleet illustrates the contract. The local lab has one eligible Node.

## 2 · Distinguish workload objectives

| Workload | Desired result |
| --- | --- |
| Deployment | A chosen number of interchangeable replicas |
| StatefulSet | Stable logical members, with associated identity/storage behavior |
| Job | Finite work reaches a completion condition |
| CronJob | A recurring schedule creates Jobs |
| DaemonSet | Each eligible Node has the intended local agent |

A DaemonSet has no ordinary `replicas` field controlling this count. Node selectors and affinity define intended Nodes; taints, tolerations, resources, and startup conditions still affect execution. “Desired on every eligible Node” does not mean every Pod is instantly Running and Ready. [S1]

The lab's [fixture](labs/20-29-resources/daemonset.yaml), trimmed to the essentials:

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-observer
spec:                          # no replicas field
  selector:
    matchLabels: {app: node-observer}
  template:
    metadata:
      labels: {app: node-observer}
    spec:
      nodeSelector:
        kubernetes.io/os: linux  # defines which Nodes are eligible
      containers:
      - name: app
        image: docker.io/library/busybox:1.37.0
        command: [sh, -c, sleep 86400]
        env:
        - name: NODE_NAME
          valueFrom:
            fieldRef: {fieldPath: spec.nodeName}
```

## 3 · Architecture fit: controller membership, scheduler assignment

The DaemonSet controller evaluates eligible Nodes and creates targeted Pods. The default scheduler normally takes over to bind those Pods. The controller places Node-specific affinity on generated Pods, so do not assume the template is copied without placement adjustments. [S1]

The scheduler/kubelet path still matters. Insufficient resources, incompatible images, mount failures, or failed readiness can leave coverage below the desired state. Inspect the missing boundary rather than concluding that the controller ignored the Node.

DaemonSet Pods receive certain tolerations automatically to support infrastructure operation under documented Node conditions. That is not an automatic tolerance of every custom taint or every control-plane placement restriction. Add deliberate tolerations only where the agent belongs. [S1, S2]

One practical consequence: DaemonSet Pods tolerate `node.kubernetes.io/unschedulable:NoSchedule`, so **cordoning a Node does not stop its DaemonSet Pods** from being scheduled there. Draining usually needs `kubectl drain --ignore-daemonsets`. [S1]

## 4 · Lab: replace one agent and inspect coverage

The [fixture](labs/20-29-resources/daemonset.yaml) is an unprivileged BusyBox process that demonstrates Node coverage, not real log collection. It needs no host networking or filesystem mount.

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/daemonset.yaml"
k -n resources-lab rollout status daemonset/node-observer --timeout=120s
k -n resources-lab get daemonset node-observer
k -n resources-lab get pods -l app=node-observer -o wide
```

Inspect the coverage counters:

```bash
k -n resources-lab get daemonset node-observer -o jsonpath='{.status.desiredNumberScheduled}{" desired\n"}{.status.currentNumberScheduled}{" current\n"}{.status.numberReady}{" ready\n"}{.status.numberAvailable}{" available\n"}'
LAB_AGENT="$(course_resource_pod node-observer)"
k -n resources-lab exec "$LAB_AGENT" -- printenv NODE_NAME
OLD_UID="$(k -n resources-lab get pod "$LAB_AGENT" -o jsonpath='{.metadata.uid}')"
k -n resources-lab delete pod "$LAB_AGENT"
LAB_AGENT="$(course_replacement_pod node-observer "$OLD_UID")"
k -n resources-lab get pod "$LAB_AGENT" -o wide
echo "old=$OLD_UID new=$(k -n resources-lab get pod "$LAB_AGENT" -o jsonpath='{.metadata.uid}')"
```

The controller creates another Pod for that Node. The new UID distinguishes replacement from a container restart. The Pod name can change; this is not StatefulSet member identity. Adding/removing Nodes is not exercised here. In a suitable multi-node experiment, a newly eligible Node should cause desired coverage to expand; inspect resources and placement if actual readiness lags.

## 5 · Change, permissions, and operational cost

DaemonSet update strategies include RollingUpdate and OnDelete. RollingUpdate manages template changes according to its update settings; OnDelete leaves existing Pods until they are deleted. An infrastructure-agent rollout can affect observability, networking, or storage on many machines, so its disruption behavior belongs in the platform change plan. [S1]

Budget the fleet-wide cost. A 100m CPU request across 100 eligible Nodes accounts for 10 CPU units of agent requests before application workloads. Memory and other overhead multiply too. Several individually small agents can materially reduce allocatable application capacity.

Some real Node agents need powerful access, but those permissions follow from the specific function, not from the DaemonSet kind itself. Grant only required privileges and mounts. A sleeping teaching agent does not need the privilege model of a production network/storage plugin.

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Agent follows eligible Nodes | Agent on a failed host may stop reporting | External health detection and durable telemetry |
| Controller restores deleted Pod | Agent readiness can still fail | Resource budgeting, rollout checks, and diagnostics |
| Node-local observation | Application-level outcome remains unknown | Service-level logs, metrics, probes, and synthetic checks |
| Fleet-wide deployment | Bad rollout can affect many Nodes | Controlled updates, compatibility testing, and recovery |

Separate **coverage**, **readiness**, and **useful output**: a Ready collector may still fail to deliver logs, and a Node-local monitor cannot report its own host's disappearance.

## 6 · Predict before checking

1. Which controller expresses three HTTP replicas on one Node: Deployment or DaemonSet?
2. If a new Node becomes eligible, what should the DaemonSet controller do?
3. Does the DaemonSet kind imply privileged host access?
4. Does a Ready log agent prove logs reached the destination?

<details>
<summary>Check your reasoning</summary>

1. Deployment. DaemonSet follows eligible Nodes rather than an arbitrary replica count.
2. Create the intended local agent Pod, subject to actual scheduling/startup progress.
3. No. Permissions must follow the agent's needs.
4. No. Verify useful output across the collection pipeline.

</details>

## Expected result

`desiredNumberScheduled`, `numberReady`, and `numberAvailable` are all `1` on the single eligible Node; deleting the agent yields a Ready replacement with a different UID. No privileged access or host mounts are used. Node addition/removal and real telemetry collection are not tested. [Recorded checks](labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) — membership, placement, generated affinity/tolerations, status, and update strategies.
- **[S2]** [Taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/) — eligibility and residence effects.

**Next:** [Rolling updates](lessons/0030-rolling-updates.html) — revisit safe change with readiness, spare capacity, configuration compatibility, and recovery.


### Mechanism snapshots

1. **Node set — Identify eligible Nodes:** Nodes A and B match required placement. The intended count comes from eligible machines, not an arbitrary replica target.
2. **DaemonSet — Reconcile coverage:** Agent Pod A and agent Pod B. The controller manages per-Node work and responds when eligible Nodes appear or disappear.
3. **Scheduler — Assign each Pod:** Scheduler binds under the DaemonSet placement. Taints, tolerations, resource budgets and configured rules still matter.
4. **Node-local agent — Operate the fleet:** Two agents consume 2 × per-agent resources. Node-wide agents often have broad access. Budget their fleet overhead and rollout behavior deliberately.

[Open this lesson with interactive controls](lessons/0029-daemonsets.html).


<a id="lesson-30"></a>

# 30 · Rolling updates: availability through change

**Problem → bounded replacement → evidence of a safe release** · About 40 minutes

[Previous: DaemonSets](lessons/0029-daemonsets.html) · [Learning journey](index.html) · [Next: rollbacks](lessons/0031-rollbacks.html)

Canvas frame **30 · Rolling updates — availability through change**

## 1 · The problem: replacing every replica creates an outage window

`web` has healthy replicas and receives traffic. We need to release another version. Deleting everything first creates a period with no application capacity; changing running containers individually does not establish durable workload intent.

A Deployment's **rolling update** replaces execution gradually after its Pod template changes. The Deployment coordinates old and new ReplicaSet sizes using availability and surge settings. The scheduler, kubelet, readiness, networking, and application still have to make those replicas useful. [S1]

**Analogy:** Replace checkout counters a few at a time while other counters continue serving customers.

**Where it breaks:** An open counter may still reject a customer's payment. Kubernetes availability accounting cannot prove business correctness.

**Web thread:** `web` now serves overlapping release generations. Its Service selector continues to find eligible Pods; it does not choose a Deployment revision.

## The visual model

![Rolling update: two old replicas are progressively replaced with up to one surge replica; new replicas must become Available before more old replicas are removed under the selected policy.](diagrams/markdown/30-rolling-updates.png)

[Full-size diagram](diagrams/markdown/30-rolling-updates.png) · [Vector SVG](diagrams/30-rolling-updates.svg) · [Editable frame](diagrams/30-rolling-updates.excalidraw)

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

Run from the repository root. The [shared setup](labs/30-38-operations/index.html) publishes the public server code and starts only this batch's namespace:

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

The image is the same public Python image; an environment value in the template changes observable application behavior. The complete [fixtures](labs/30-38-operations/web-a.yaml) and [server](labs/30-38-operations/app.py) expose the mechanism without an image-build prerequisite. This is teaching material, not a production HTTP server or image-pinning policy.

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

On **22 November 2026**, the verifier sampled 90 HTTP responses across A and B with zero sampled failures. Observed Deployment availability never fell below two, and the original ready Pod UIDs were replaced. This finite observation does not prove zero downtime under every timing, load, network, or failure condition. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — template revisions, update settings, rounding, availability, progress deadlines, and terminating overhead.
- **[S2]** [Pod disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) — PDB scope versus controller rollouts.

**Next:** [Rollbacks](lessons/0031-rollbacks.html) — restore retained execution intent and verify the actual recovery boundary.


### Mechanism snapshots

1. **Deployment budget — Set change limits:** replicas=3, surge=1, unavailable=0. These bounds constrain a rollout; they are not an application availability proof.
2. **Old ReplicaSet — Retain three available:** Old A1/A2/A3 keep serving. New capacity requires headroom beyond normal steady state.
3. **New ReplicaSet — Start one candidate:** B1 created; not yet Ready. A broken readiness check can stall progress rather than authorize removal of available old capacity.
4. **Availability — Advance after availability:** B1 available → reduce old target. Controllers repeat the process asynchronously. Terminating Pods can temporarily complicate live process/resource counts.

[Open this lesson with interactive controls](lessons/0030-rolling-updates.html).


<a id="lesson-31"></a>

# 31 · Rollbacks: restore a template, verify recovery

**Problem → retained intent → a new reconciliation toward recovery** · About 35 minutes

[Previous: rolling updates](lessons/0030-rolling-updates.html) · [Learning journey](index.html) · [Next: graceful termination](lessons/0032-graceful-termination.html)

Canvas frame **31 · Rollbacks — restore a template, verify recovery**

## 1 · The problem: the new release is a worse operating state

A new `web` revision fails readiness or produces incorrect behavior. Changing individual Pods is temporary because the workload controller still wants the bad template. We need to restore the intended execution configuration at the controller's source of truth.

Deployment **rollback** selects a retained earlier Pod template and reconciles toward it again. It can recover that execution configuration; it does not rewind every dependent object or business effect. [S1]

**Analogy:** Reissue an earlier construction plan to the builders.

**Where it breaks:** Reissuing the plan does not undo changes already made to the surrounding city. External state needs its own recovery process.

**Web thread:** The Service can keep serving old ready replicas while a bad rollout stalls. Undo changes the requested Deployment template, rather than changing the Service selector to a historical revision.

## The visual model

![Rollback diagram: a retained template is selected explicitly after a bad revision; the controller reconciles another rollout, while mutable configuration, data changes, and external effects remain outside the restored boundary.](diagrams/markdown/31-rollbacks.png)

[Full-size diagram](diagrams/markdown/31-rollbacks.png) · [Vector SVG](diagrams/31-rollbacks.svg) · [Editable frame](diagrams/31-rollbacks.excalidraw)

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

Start with the [shared setup](labs/30-38-operations/index.html) from Lesson 30. Run from the repository root:

```bash
source labs/30-38-operations/env.sh
k -n operations-lab rollout status deployment/web --timeout=90s
GOOD_REVISION="$(k -n operations-lab get deployment web -o jsonpath='{.metadata.annotations.deployment\.kubernetes\.io/revision}')"
k -n operations-lab rollout history deployment/web
k apply -f "$COURSE_LAB/web-broken.yaml"
k -n operations-lab rollout status deployment/web --timeout=70s
```

The final command is expected to report failure after the fixture's short progress deadline. The [bad template](labs/30-38-operations/web-broken.yaml) runs the server but deliberately fails `/ready`. Startup/liveness remain separate. With maxUnavailable zero, the old two replicas remain available while the new revision fails to progress.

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

On **22 November 2026**, the bad revision reported ProgressDeadlineExceeded while two old replicas remained available. No automatic template rollback occurred. Explicit undo to revision 3 restored revision-B behavior and the Deployment recorded revision 5. Those numbers describe that run, not fixed lab constants. External data/configuration restoration was not tested. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — history, undo, revision retention, pause behavior, and progress reporting.
- **[S2]** [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) — independently referenced configuration and adoption behavior.
- **[S3]** [Secrets](https://kubernetes.io/docs/concepts/configuration/secret/) — independent sensitive-data objects and delivery.

**Next:** [Graceful termination](lessons/0032-graceful-termination.html) — coordinate traffic withdrawal, in-flight work, and bounded process exit.


### Mechanism snapshots

1. **Retained revision — Retain template history:** Revision A has known Pod template. Deployment history is bounded by retention; not every related object is a versioned snapshot.
2. **Bad release — Observe stalled progress:** Revision B cannot become available. A progress deadline reports failure. It does not automatically choose rollback.
3. **Recovery decision — Select old template:** Undo restores retained template A. This is another rollout. Mutable image tags and external configuration can change what those bytes mean.
4. **Application verification — Verify real recovery:** User request succeeds with compatible data. Undo does not reverse database migrations, emitted events or arbitrary external side effects.

[Open this lesson with interactive controls](lessons/0031-rollbacks.html).


<a id="lesson-32"></a>

# 32 · Graceful termination: withdraw, drain, stop

**Problem → coordinated withdrawal → bounded completion** · About 40 minutes

[Previous: rollbacks](lessons/0031-rollbacks.html) · [Learning journey](index.html) · [Next: disruption budgets](lessons/0033-disruption-budgets.html)

Canvas frame **32 · Graceful termination — withdraw, drain, stop**

## 1 · The problem: replacement can interrupt useful work

A `web` Pod receives a request that takes four seconds. A rollout, scale-down, or maintenance operation starts deleting the Pod before that request finishes. Abruptly killing the process can drop the response, while accepting fresh work forever prevents shutdown from completing.

Graceful termination gives the application a bounded opportunity to withdraw from service, finish work, and exit. Kubernetes coordinates lifecycle actions; the application must implement the protocol for its connections and side effects. [S1–S3]

**Analogy:** A shop closes its entrance while finishing purchases already at the counters.

**Where it breaks:** Every entrance does not receive the closure notice simultaneously. Existing connections and clients may keep sending work.

**Web thread:** The Deployment controls replacement; kubelet handles local shutdown; EndpointSlices and network implementations propagate backend changes. These are asynchronous paths.

## The visual model

![Graceful termination has a process lane for deletion, preStop, the stop signal and exit, alongside a separate asynchronous traffic-withdrawal lane.](diagrams/markdown/32-graceful-termination.png)

[Full-size diagram](diagrams/markdown/32-graceful-termination.png) · [Vector SVG](diagrams/32-graceful-termination.svg) · [Editable frame](diagrams/32-graceful-termination.excalidraw)

## 2 · Two lanes, one shutdown budget

When graceful deletion is accepted, the API records deletion intent and the grace period. The kubelet observes that intent and begins local termination. The normal grace period defaults to 30 seconds; this lab explicitly uses 15. [S1]

| Process lane | Traffic lane |
| --- | --- |
| Run an applicable `preStop` hook before requesting the container stop | EndpointSlice state reflects termination asynchronously |
| Send the configured stop signal, normally SIGTERM | Terminating endpoints have `ready: false`; `serving` can separately express drain-related readiness |
| Let the application finish bounded work and exit | Consumers propagate changes according to their implementation |
| Force termination if the process does not finish within the allowed shutdown procedure | Established connections still require protocol/application handling |

The **grace countdown includes the preStop hook**. A ten-second hook does not leave another full fifteen seconds for application shutdown. Kubernetes documents a small one-off extension for an over-running preStop hook; design to the configured budget instead of depending on that exception. [S1]

Lifecycle hook delivery is intended to be at least once, so make hook effects safe to repeat. A hook can fail. Hook completion is not proof that every proxy stopped routing to the Pod. The normal stop signal can be affected by image/runtime configuration and version-dependent Kubernetes signal settings; verify the actual signal your main process receives. [S1, S2]

Our application first marks itself unready but briefly continues bounded serving during propagation. On SIGTERM it stops accepting through the main loop and waits for active handlers. Other protocols may need connection draining, queue-consumer cancellation, lease release, or checkpointing. Arbitrary application containers should not assume a useful shutdown order; native sidecars have additional lifecycle ordering rules. [S1]

## 3 · Lab: finish a request while deleting its Pod

Run the [shared setup](labs/30-38-operations/index.html), then from the repository root:

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/drain-web.yaml"
k -n operations-lab rollout status deployment/drain-web --timeout=120s
DRAIN_POD="$(course_ops_pod drain-web)"
k -n operations-lab logs "$DRAIN_POD" -f --timestamps
```

Keep the log stream open. In another terminal, source the helper and resolve the same Pod before deletion:

```bash
source labs/30-38-operations/env.sh
DRAIN_POD="$(course_ops_pod drain-web)"
DRAIN_IP="$(k -n operations-lab get pod "$DRAIN_POD" -o jsonpath='{.status.podIP}')"
k -n operations-lab exec client -- wget -qO- -T 12 "http://$DRAIN_IP:8080/slow?seconds=4"
```

As soon as the log stream shows `slow_started`, delete that Pod from a third terminal with the helper sourced:

```bash
DRAIN_POD="$(course_ops_pod drain-web)"
k -n operations-lab delete pod "$DRAIN_POD"
k -n operations-lab rollout status deployment/drain-web --timeout=120s
```

A manual timing miss is possible. The verifier synchronizes on `slow_started` before deleting, and also polls EndpointSlices:

```bash
python3 scripts/verify-operation-lessons.py --section graceful_termination
```

Read [the application](labs/30-38-operations/app.py) alongside [the lifecycle configuration](labs/30-38-operations/drain-web.yaml). The hook calls `/drain` and waits two seconds; that wait illustrates a propagation allowance, **not proof of global routing convergence**. The direct Pod request tests an already admitted handler; it does not validate every load balancer's connection behavior.

## 4 · Tradeoffs and remaining problems

| Choice | Cost or limit | Related solution |
| --- | --- | --- |
| Longer grace | More terminating overlap and slower replacement | Capacity planning and bounded requests |
| Stop admitting fresh work | Clients may need retries during propagation | Retry budgets, backoff and idempotency |
| Finish an in-flight operation | A lost response can hide an already committed effect | Durable business state and deduplication |
| Use preStop | Hooks can fail or repeat | Repeat-safe hooks and application signal handling |
| Depend on graceful exit | Node loss or forced deletion can bypass the intended path | Replication, recovery and checkpointing |

At staff level, define budgets for traffic withdrawal, maximum request/work duration, application exit, and replacement readiness. Test connection reuse and interrupted side effects under realistic dependencies. “SIGTERM handled” alone does not establish an end-to-end availability guarantee.

## 5 · Predict before checking

1. Can a ten-second preStop plus eight-second shutdown reliably fit a fifteen-second grace period?
2. Does a terminating endpoint prove all existing connections disappeared?
3. Does the replacement Pod keep the deleted Pod's UID?
4. Does graceful termination guarantee exactly-once business effects?

<details>
<summary>Check your reasoning</summary>

1. No. Both consume the shutdown budget.
2. No. Endpoint observation, routing propagation and existing connections differ.
3. No. It is a new API object.
4. No. Handle retries and uncertain outcomes at the application boundary.

</details>

## Expected result and observed scope

On **22 November 2026**, the four-second in-flight request completed; logs showed `drain_requested`, then `stop_signal_received`, then `shutdown_complete`. A terminating endpoint was observed and the replacement had a new UID. The configured grace was 15 seconds. Node failure, forced deletion, external load balancers and duplicate business effects were not tested. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/) — grace, signals, forced termination and sidecar ordering.
- **[S2]** [Container lifecycle hooks](https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/) — preStop timing, failures and delivery semantics.
- **[S3]** [Pods and endpoint termination flow](https://kubernetes.io/docs/tutorials/services/pods-and-endpoint-termination-flow/) — terminating, ready and serving endpoint conditions.

**Next:** [Disruption budgets](lessons/0033-disruption-budgets.html) — decide whether a voluntary eviction may begin.


### Mechanism snapshots

1. **Deletion request — Begin termination:** Pod has deletionTimestamp. Deletion begins a protocol; it does not synchronously stop all packets.
2. **Traffic consumers — Withdraw serving eligibility:** Endpoint consumers learn termination. Network updates and process shutdown occur on concurrent paths; existing connections may still exist.
3. **Application process — Drain in-flight work:** preStop + stop signal handling. The application needs explicit signal and connection behavior. The grace period includes hook execution.
4. **Grace deadline — Reach the deadline:** Exit or forced termination. A finite grace budget limits waiting. Successful graceful exit still needs client/retry semantics and evidence.

[Open this lesson with interactive controls](lessons/0032-graceful-termination.html).


<a id="lesson-33"></a>

# 33 · Disruption budgets: admit voluntary eviction

**Problem → scoped admission rule → maintenance with a capacity floor** · About 35 minutes

[Previous: graceful termination](lessons/0032-graceful-termination.html) · [Learning journey](index.html) · [Next: logs](lessons/0034-logs.html)

Canvas frame **33 · Disruption budgets — admit voluntary eviction**

## 1 · The problem: individually reasonable maintenance can remove too much

Two `web` replicas are Ready. Maintenance wants to remove a Pod so its Node can be serviced. If several maintenance actors independently remove replicas, the application may lose more capacity than intended.

A **PodDisruptionBudget**, or PDB, declares how many selected Pods should remain healthy, or how many may be unavailable, during covered voluntary disruptions. The Eviction API checks the budget before admitting an eviction. This is a coordination contract with a specific enforcement path. [S1–S3]

**Analogy:** A staffing rule requires enough checkout counters to remain open before a manager releases someone for a break.

**Where it breaks:** The staffing rule cannot prevent a power failure, and an open counter is not proof that every payment works.

**Web thread:** Keep the Deployment's rollout budget separate from the PDB. Both relate to availability, but different actors and deletion paths consult them.

## The visual model

![A two-replica workload with minAvailable two blocks eviction; reducing minAvailable to one allows one covered eviction, followed by controller replacement.](diagrams/markdown/33-disruption-budgets.png)

[Full-size diagram](diagrams/markdown/33-disruption-budgets.png) · [Vector SVG](diagrams/33-disruption-budgets.svg) · [Editable frame](diagrams/33-disruption-budgets.excalidraw)

## 2 · Select Pods, then choose one budget form

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: budget-web
  namespace: operations-lab
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: budget-web
```

The fixture deliberately selects only `budget-web`, a separate two-replica Deployment. Use **either** `minAvailable` **or** `maxUnavailable`, not both. Healthy Pods are determined through their Ready condition; percentage calculations and maxUnavailable depend on workload ownership and expected replica count. Use supported controller relationships. [S2]

Inspect `currentHealthy`, `desiredHealthy`, and `disruptionsAllowed` in status. A controller computes status and the API evaluates eviction requests; merely creating the PDB does not prove an eviction will be accepted. [S1–S3]

Percentages have surprising small-fleet effects. PDB percentage values round **up**. With one expected replica, `maxUnavailable: "30%"` permits one unavailable Pod: potentially 100% of the workload. Deployment maxUnavailable has a different rounding rule. [S2]

A `policy/v1` empty selector `{}` selects all Pods in the namespace; a null selector selects none. Always review the concrete selector instead of assuming an omitted or empty selection is harmless. [S2]

## 3 · Architecture fit and the protection boundary

| Operation | What a PDB does |
| --- | --- |
| Covered Eviction API request | Can reject when the budget would be violated; callers may retry |
| Normal `kubectl drain` | Uses eviction when supported, so budgets can block progress |
| Direct Pod or Deployment deletion | Does not provide the same eviction admission protection |
| Deployment's own rolling update | Governed by the workload's update policy; PDB does not constrain that deletion path |
| Node failure or other involuntary disruption | Cannot prevent the failure; unavailability affects the remaining budget |

An admitted eviction starts graceful termination. A workload controller creates replacement work; the PDB does not create replicas, supply capacity, or guarantee that startup succeeds. A strict budget plus no spare placement capacity can stall maintenance. [S1–S4]

The `unhealthyPodEvictionPolicy` also matters for draining unhealthy Pods. The default `IfHealthyBudget` and the optional `AlwaysAllow` policy make different maintenance tradeoffs. Review the official guidance and application needs instead of bypassing a blocked drain without diagnosis. [S2]

## 4 · Lab: exercise eviction admission without draining the Node

After [shared setup](labs/30-38-operations/index.html):

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/budget-web.yaml" -f "$COURSE_LAB/budget.yaml"
k -n operations-lab rollout status deployment/budget-web --timeout=120s
k -n operations-lab get pdb budget-web -o yaml
```

Once currentHealthy is two, disruptionsAllowed should be zero. The reproducible verifier sends a `policy/v1` Eviction to the selected Pod's `/eviction` endpoint, verifies rejection, relaxes minAvailable to one, verifies admission and replacement, then restores minAvailable two:

```bash
python3 scripts/verify-operation-lessons.py --section disruption_budgets
```

Read [the exact eviction sequence](lab-tools/verify-operation-lessons.py) and [the payload shape](labs/30-38-operations/budget-eviction.json). The script fills in the actual Pod name; the JSON fixture contains a placeholder. A plain `kubectl delete pod` would test a different path.

## 5 · Tradeoffs and related solutions

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Block excessive covered evictions | Maintenance may wait indefinitely | Spare replicas/capacity and a documented maintenance plan |
| Count healthy replicas | Count may not represent quorum, throughput or business health | Application-specific redundancy and health signals |
| Select a workload set | Wrong selectors protect the wrong set | Labels, ownership review and status inspection |
| Coordinate planned disruption | Cannot stop Node or zone failure | Topology spread, replication and recovery |
| Admit one safe-looking removal | Replacement may remain Pending | Scheduling and node autoscaling |

At staff level, calculate budgets against the workload's actual redundancy model and each failure domain. Evaluate rollouts, concurrent maintenance, autoscaler consolidation and involuntary failures together. A PDB is a useful input to availability design, not the availability design itself.

## 6 · Predict before checking

1. Can two Ready replicas with minAvailable two admit a covered healthy-Pod eviction?
2. Does a PDB stop the Node from failing?
3. Does it make direct deletion equivalent to eviction?
4. With one replica, does maxUnavailable 30% prohibit eviction?

<details>
<summary>Check your reasoning</summary>

1. Normally no; the healthy count would fall below the budget.
2. No.
3. No; the API paths differ.
4. No. The percentage rounds up to one.

</details>

## Expected result and observed scope

On **22 November 2026**, minAvailable two blocked eviction; minAvailable one allowed it, and the controller restored two Ready replicas. The strict budget was restored. No Node drain or involuntary failure was performed. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Pod disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) — voluntary/involuntary scope and rollout limits.
- **[S2]** [Configure a PDB](https://kubernetes.io/docs/tasks/run-application/configure-pdb/) — selectors, rounding, status and unhealthy-Pod policy.
- **[S3]** [API-initiated eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/) — admission and graceful deletion.
- **[S4]** [Safely drain a Node](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/) — maintenance workflow and blocking conditions.

**Next:** [Logs](lessons/0034-logs.html) — preserve evidence across container attempts and replacements.


### Mechanism snapshots

1. **Selected healthy Pods — Select two healthy Pods:** app=web, healthy=2. A PDB evaluates its selected Pods and the configured health/budget policy.
2. **PDB budget — Require one available:** minAvailable=1 → one disruption allowed. This is an admission budget for covered voluntary eviction, not a physical spare reservation.
3. **Eviction API — Admit one eviction:** After loss of one healthy Pod, next may wait. Eviction requests are checked against the budget. Replacement and readiness take time.
4. **Uncovered failures — Keep the boundary explicit:** Direct deletion or Node failure can bypass coverage. Deployment rollouts use their own strategy limits; a PDB does not make application or infrastructure failures impossible.

[Open this lesson with interactive controls](lessons/0033-disruption-budgets.html).


<a id="lesson-34"></a>

# 34 · Logs: execution evidence and retention

**Problem → captured execution events → an explicit evidence lifetime** · About 30 minutes

[Previous: disruption budgets](lessons/0033-disruption-budgets.html) · [Learning journey](index.html) · [Next: metrics and alerts](lessons/0035-metrics-alerts.html)

Canvas frame **34 · Logs — execution evidence and retention**

## 1 · The problem: the execution that failed is already gone

A `web` container restarts. A shell in the current container cannot reconstruct everything the previous process observed. A replacement Pod may have the same workload labels but a different UID, Node and execution history.

Container logs capture application stdout and stderr so evidence can be retrieved without attaching to that particular process. Durable retention, cross-Node search and access controls require an additional logging architecture. [S1]

**Analogy:** Keep a timestamped flight recorder for each execution attempt.

**Where it breaks:** Local recordings rotate and can disappear with the machine. They are not automatically a central archive or a complete record of everything that happened.

**Web thread:** ReplicaSet/Deployment labels identify related replicas; Pod UID, container name and restart attempt identify the execution being investigated.

## The visual model

![Application stdout and stderr become runtime log files read through kubelet and kubectl logs; a separate optional Node agent ships logs to durable storage.](diagrams/markdown/34-logs.png)

[Full-size diagram](diagrams/markdown/34-logs.png) · [Vector SVG](diagrams/34-logs.svg) · [Editable frame](diagrams/34-logs.excalidraw)

## 2 · Follow the read path

The runtime captures stdout/stderr in the container logging format. Kubelet manages rotation and serves container log requests; `kubectl logs` requests the relevant Pod/container logs through the Kubernetes API. Logs are not ordinary Pod objects stored in etcd. [S1]

| Query | Interpretation |
| --- | --- |
| `logs POD -c CONTAINER` | Current attempt's available log output |
| `logs POD -c CONTAINER --previous` | Previous terminated container attempt in that same Pod |
| `logs POD -f --timestamps` | Follow output with timestamps while that execution remains accessible |
| `logs -l app=web --all-containers=true --prefix` | Query a selected set, keeping source prefixes useful |

`--previous` does **not** mean “the replica deleted by the previous Deployment rollout.” A new Pod's history does not include every earlier Pod with that label. `kubectl logs` also does not return every rotated file as an unlimited historical archive. [S1, S2]

Writing to a private file inside the container requires an explicit collection design: for example an agent or a sidecar that reads the file. The file's existence does not make it appear in stdout. A Node-level collector is commonly a DaemonSet, connecting back to Lesson 29. Kubernetes does not provide a native central log-storage system. [S1]

## 3 · Lab: compare two container attempts within one Pod

Run [shared setup](labs/30-38-operations/index.html), then:

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/log-demo.yaml"
k -n operations-lab get pod log-demo -w
```

Stop the watch once the Pod is Ready and RESTARTS is at least one. The first attempt intentionally exits after printing to both streams. An emptyDir marker lets the second attempt stay running:

```bash
k -n operations-lab get pod log-demo -o jsonpath='{.metadata.uid}{"\n"}{.status.containerStatuses}{"\n"}'
k -n operations-lab logs log-demo -c app --previous --timestamps
k -n operations-lab logs log-demo -c app --timestamps --tail=30
```

Look for `first_attempt_stdout` and `first_attempt_stderr` in the previous attempt; current output contains `second_attempt_stdout`, `second_attempt_stderr` and heartbeats. Wait briefly for the application messages if Ready is observed before both messages arrive.

For a repeatable fresh run:

```bash
python3 scripts/verify-operation-lessons.py --section logs
```

The verifier recreates **only the log-demo fixture**, waits for restart and actual current events, and checks the UID stayed the same across the container restart. [Application source](labs/30-38-operations/log.py)

## 4 · Make logs useful, affordable and safe

Use stable event names, timestamps, severity, workload identity, and a correlation identifier when useful. Record a failure's reason and the operation being attempted. Bound message size and rate, and avoid logging credentials or sensitive request bodies. These are course design recommendations, not a Kubernetes-enforced log schema.

| Benefit | Cost or gap | Related approach |
| --- | --- | --- |
| Detailed execution context | High volume and expensive search | Structured events, sampling and retention budgets |
| Node-local access | Rotation, Pod deletion and Node loss can remove evidence | Separate durable collection/storage |
| Collector Pod is Ready | Delivery can still be broken downstream | Known test event and end-to-end delivery/freshness checks |
| Several replica streams | No universal total ordering | Correlation IDs and explicit timing uncertainty |
| Searchable incident details | Access and sensitive-data exposure | Redaction and scoped read permissions |

At staff level, define the evidence contract: which events are essential, how long they survive, what delivery loss is acceptable, who can query them, and how to detect a running collector that stopped forwarding. Test the destination query with a known event; a collector health check alone cannot prove retention.

## 5 · Predict before checking

1. Does `--previous` query a deleted Deployment replica?
2. Does stdout automatically imply a central archive?
3. Does a container restart necessarily change Pod UID?
4. Does a Ready logging agent prove downstream ingestion?

<details>
<summary>Check your reasoning</summary>

1. No. It selects the preceding container attempt in this Pod.
2. No. Collection, storage and retention are separate capabilities.
3. No. Replacement and container restart have different identity boundaries.
4. No. Verify a known event reaches the queryable destination.

</details>

## Expected result and observed scope

On **22 November 2026**, log-demo had restart count one with the same Pod UID. Both current and previous attempt output included stdout and stderr. Central shipping, storage retention and Node-loss recovery were not tested. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Logging architecture](https://kubernetes.io/docs/concepts/cluster-administration/logging/) — runtime capture, kubelet rotation, retrieval and cluster-level collection patterns.
- **[S2]** [kubectl logs](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/) — container selection, previous attempts, time filters and streaming.
- **[S3]** [Observability](https://kubernetes.io/docs/concepts/cluster-administration/observability/) — relationships between logs, metrics and traces.

**Next:** [Metrics and alerts](lessons/0035-metrics-alerts.html) — measure trends, detect absence and route an operational response.


### Mechanism snapshots

1. **Application streams — Write structured evidence:** stdout: requestId=o17, status=500. Record enough context to explain execution while avoiding credentials and sensitive payloads.
2. **Node log files — Keep attempt-local logs:** Pod p1/container web, restart 1. Container attempts and Nodes have finite retention; old output can disappear.
3. **API log read — Read the correct attempt:** kubectl logs p1 -c web --previous. The API/kubelet path reads available container logs. A successful read is not durable collection.
4. **Durable log store — Collect for later diagnosis:** Agent → backend with retention policy. Central collection, access, indexing and cost require separately installed and operated components.

[Open this lesson with interactive controls](lessons/0034-logs.html).


<a id="lesson-35"></a>

# 35 · Metrics and alerts: samples to actionable signals

**Problem → measured outcomes → a verified response path** · About 40 minutes

[Previous: logs](lessons/0034-logs.html) · [Learning journey](index.html) · [Next: debugging](lessons/0036-debugging.html)

Canvas frame **35 · Metrics & alerts — samples to actionable signals**

## 1 · The problem: Running Pods can serve failing requests

All `web` Pods are Running, yet users report errors. Logs show individual events, but we also need to see rates, latency, saturation and stalled progress over time. An operator cannot continuously query every Pod manually.

**Metrics** summarize measured behavior as numeric samples. An **alerting pipeline** evaluates an operational policy over those samples and routes a useful notification. Instrumentation, collection, storage, rule evaluation and delivery are distinct capabilities. [S1–S3]

**Analogy:** Instruments measure a building's condition; an alarm system interprets readings and calls the right responder.

**Where it breaks:** A silent alarm may mean a quiet building, a broken sensor, a broken evaluator or a failed notification route.

**Web thread:** Kubernetes resource usage helps explain capacity. HTTP success, duration and useful progress help explain the application outcome. Neither substitutes for the other.

## The visual model

![Resource metrics flow through a provider and the Metrics API to kubectl top or autoscaling, while a separate monitoring pipeline collects application and component metrics, evaluates rules and sends notifications.](diagrams/markdown/35-metrics-alerts.png)

[Full-size diagram](diagrams/markdown/35-metrics-alerts.png) · [Vector SVG](diagrams/35-metrics-alerts.svg) · [Editable frame](diagrams/35-metrics-alerts.excalidraw)

## 2 · Separate the two pipelines

| Pipeline | Typical role | What its presence does not prove |
| --- | --- | --- |
| Kubelet resource measurements → Metrics Server or another provider → `metrics.k8s.io` | Recent CPU/memory usage for `kubectl top` and resource autoscaling | Long-term history, application SLOs, alert evaluation or notification |
| Application/component metric endpoints → collector → time-series storage → evaluator → notification route | Operational trends, application outcomes and alert policies | Correct measurement, complete collection or successful notification delivery |

Metrics Server is a separately deployed resource-metrics component, not a full monitoring system. Kubernetes components expose metrics, but installing Kubernetes does not choose and configure the entire application-monitoring stack. [S1–S3]

**Version note, checked 22 November 2026:** official documentation marks Metrics API v1 stable in Kubernetes v1.37; current kubectl can consume v1 and v1beta1. The HPA documentation still says its resource-metrics consumer needs `metrics.k8s.io/v1beta1`. A provider working for `top` is therefore not sufficient evidence of HPA API compatibility. Recheck the installed versions rather than copying that compatibility assumption indefinitely. [S3, S4]

## 3 · Choose a measurement that answers a question

The public [lab server](labs/30-38-operations/app.py) exposes original teaching instrumentation:

| Measurement | Type and interpretation | Limit |
| --- | --- | --- |
| `course_http_requests_total{route,code}` | Counter of completed application handlers | Resets per process; client receipt can differ from server completion |
| `course_request_duration_seconds_sum` / `_count` | Aggregate duration and completed handler count | A mean does not reveal a tail percentile |
| `course_inflight_requests` | Gauge of active handlers | A low number can reflect low traffic or broken admission |
| `course_last_success_timestamp_seconds` | Time of latest successful handler completion | Only meaningful with expected traffic and clock assumptions |

Routes use bounded names such as `root`, `slow` and `fail`; raw URLs or user identifiers would create unbounded label sets. Health and metrics endpoints are excluded from the business-request counter so probe traffic does not mask application inactivity. These are course instrumentation choices, not Kubernetes defaults.

For a steady observation window, a mean duration is `change in duration sum / change in count`, provided count increased. Handle process resets in the chosen monitoring system. Do not average per-Pod averages without weighting by count, and do not derive a p99 from these sum/count samples.

## 4 · Lab: prove exposition, then identify the missing consumers

Run [shared setup](labs/30-38-operations/index.html), then:

```bash
source labs/30-38-operations/env.sh
METRIC_POD="$(course_ops_pod web)"
METRIC_IP="$(k -n operations-lab get pod "$METRIC_POD" -o jsonpath='{.status.podIP}')"
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/metrics"
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/"
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/fail"
# /fail intentionally returns HTTP 500 and wget reports failure.
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/metrics"
k -n operations-lab top pods
k get apiservices
```

Using the same Pod IP avoids comparing counters from different replicas. `top` is expected to fail in the recorded environment because the resource-metrics provider is absent. Successful `/metrics` output does not install that provider or a scraper.

```bash
python3 scripts/verify-operation-lessons.py --section metrics_alerts
```

The verifier records a counter increase of six from five successful requests and one intentional failure. It also verifies duration/in-flight exposition and records provider discovery. It does not evaluate alert rules or send notifications.

## 5 · Turn signals into operational policies

The following are **illustrative course policies**, written as pseudocode requirements for a future monitoring stack. Thresholds are examples to calibrate against workload objectives; they are not Kubernetes built-in rules or tested notifications.

| Question | Example policy | Action and no-data handling |
| --- | --- | --- |
| Are users receiving failures? | Completed 5xx / completed requests > 5% over five minutes, with at least 100 requests | Investigate release/dependency changes; missing samples get a separate telemetry signal |
| Are requests slowing down? | Mean handler duration > 0.5 seconds over five minutes with sufficient traffic | Examine saturation and dependencies; add a histogram before making percentile claims |
| Is the serving path working end to end? | A synthetic request through the real entry point fails three consecutive checks | Trace DNS, routing and application outcome; alert on missing checker results too |
| Is expected work stalled? | No successful completion for two minutes while a known synthetic probe is scheduled every ten seconds | Check freshness and backlog; distinguish idle demand from missing collection |
| Is the evidence pipeline alive? | Expected target or collector sample absent for two minutes | Route to the monitoring owner; test the notification path independently |

Each actionable alert needs an owner, urgency, diagnostic context and a runbook. Test a known failure through **measurement → stored sample → evaluated rule → delivered notification → resolved state**. The fixture's `last_success` value can support a freshness experiment, but real client receipt and business completion need stronger signals.

## 6 · Tradeoffs and prediction

Sampling and evaluation windows introduce detection delay. High-cardinality labels increase cost. Low thresholds can create noisy alerts; long windows can miss short severe failures. Application outcomes, saturation and telemetry health give complementary evidence. [S1, S2]

At staff level, decide what warrants waking someone up, what can wait for a ticket, and what evidence proves the system is doing useful work. A dashboard full of healthy infrastructure counters can coexist with a stalled business workflow.

1. Does a working `kubectl top` prove alert notifications are configured?
2. Can zero observed errors mean the collector stopped?
3. Can sum/count metrics establish p99 latency?
4. Is a freshness threshold meaningful without an expected source of work?

<details>
<summary>Check your reasoning</summary>

1. No. They are different consumers and pipelines.
2. Yes. Missing data must have an explicit interpretation.
3. No. They support a mean, not the distribution needed for a percentile.
4. Usually not. Establish expected traffic or use a known synthetic operation.

</details>

## Expected result and observed scope

On **22 November 2026**, six requests increased the counter by six, including one intentional error. Duration and in-flight metrics were exposed. No Metrics API provider was registered and `kubectl top` failed. No scraper, long-term store, alert evaluator or notification route was installed or tested. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Observability](https://kubernetes.io/docs/concepts/cluster-administration/observability/) — metrics, logs, traces and monitoring roles.
- **[S2]** [System metrics](https://kubernetes.io/docs/concepts/cluster-administration/system-metrics/) — component metric endpoints and metric stability.
- **[S3]** [Resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) — measurements, provider and Metrics API versions.
- **[S4]** [Horizontal Pod autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) — current resource-metrics consumer compatibility.

**Next:** [Debugging](lessons/0036-debugging.html) — use the architecture to turn a symptom into a testable hypothesis.


### Mechanism snapshots

1. **Application metrics — Expose measurements:** http_requests_total and latency histogram. Exposition is a source of samples, not evidence that collection is working.
2. **Collector — Collect time series:** Scraper stores samples with labels. Collection intervals, availability and label cardinality affect evidence quality and cost.
3. **Rule evaluation — Evaluate a rule:** Sustained error ratio breaches policy. Thresholds, windows and missing-data behavior determine operational meaning.
4. **Notification — Deliver actionable notice:** Receiver routes to an owned response. A working /metrics endpoint does not prove alert evaluation or notification delivery. Test the entire pipeline.

[Open this lesson with interactive controls](lessons/0035-metrics-alerts.html).


<a id="lesson-36"></a>

# 36 · Debugging: evidence across the request path

**Problem → bounded hypotheses → verify the original symptom** · About 40 minutes

[Previous: metrics and alerts](lessons/0035-metrics-alerts.html) · [Learning journey](index.html) · [Next: Pod autoscaling](lessons/0037-pod-autoscaling.html)

Canvas frame **36 · Debugging — evidence across the request path**

## 1 · The problem: the same symptom has many possible causes

The `web` request fails. Restarting everything might remove evidence while leaving an incorrect Service port unchanged. A Running Pod, successful DNS response or populated EndpointSlice each proves only one part of the system.

Debugging is a method: scope the failing operation, form a hypothesis about one boundary, gather evidence, make a narrow repair, and repeat the original operation. Kubernetes exposes API state, conditions, events, logs and execution tools to support that method. [S1–S4]

**Analogy:** Trace a plumbing fault by testing pressure at successive accessible points.

**Where it breaks:** Distributed-system observations are asynchronous, and a diagnostic connection may use a different path or identity from the real client.

**Web thread:** Reconstruct the concepts already learned: client → name resolution → Service forwarding → eligible backend listener → application. EndpointSlices describe backend intent; they are not a server that every request passes through.

## The visual model

![Debugging tests separate name resolution, the Service backend port contract and the actual Pod listener, then repair targetPort and retest the original Service request.](diagrams/markdown/36-debugging.png)

[Full-size diagram](diagrams/markdown/36-debugging.png) · [Vector SVG](diagrams/36-debugging.svg) · [Editable frame](diagrams/36-debugging.excalidraw)

## 2 · Start with identity and a question

Record namespace, object UID, time, desired configuration and the exact failing client operation before intervening. Inspect the workload and Pod separately. A status label is a clue, not a complete cause. [S1, S2]

| Observation | Next useful question |
| --- | --- |
| Pod Pending, PodScheduled false | What requests or hard placement constraints prevent assignment? |
| Scheduled but container waiting | Is image access, configuration, volume mount or startup blocking it? |
| Repeated container restarts | What were exit reason/code, previous logs and probe results? |
| Running but not Ready | Which readiness condition fails, and does it reflect the intended traffic contract? |
| Ready but Service request fails | Do selector, endpoints, protocol, targetPort, policy and listener agree? |
| Kubernetes signals look healthy | Does the actual application/dependency operation work? |

Events can be useful and transient. Preserve their timestamps and messages; absence of an event is not proof that a failure never happened. Inspect current and previous container logs before a replacement erases local access to evidence. [S2, S3]

## 3 · Lab: DNS succeeds, but the Service targets the wrong port

Run [shared setup](labs/30-38-operations/index.html), then:

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/debug-service.yaml"
k -n operations-lab get pods -l app=web -o wide
k -n operations-lab describe service debug-web
k -n operations-lab get endpointslices -l kubernetes.io/service-name=debug-web -o yaml
k -n operations-lab exec client -- nslookup -type=A debug-web.operations-lab.svc.cluster.local.
k -n operations-lab exec client -- wget -qO- -T 3 http://debug-web.operations-lab.svc/
```

The name resolves, but the request fails. The fixture's Service selects the ready `web` Pods and sends traffic to **8081**, while the application listens on **8080**. Confirm the listener through a direct Pod request:

```bash
DEBUG_POD="$(course_ops_pod web)"
DEBUG_IP="$(k -n operations-lab get pod "$DEBUG_POD" -o jsonpath='{.status.podIP}')"
k -n operations-lab exec client -- wget -qO- -T 3 "http://$DEBUG_IP:8080/"
k -n operations-lab describe pod "$DEBUG_POD"
k -n operations-lab logs "$DEBUG_POD" -c web --tail=30 --timestamps
```

Direct success narrows the hypothesis. It does not by itself prove every Service, NetworkPolicy or external path works. Repair the observed contract and repeat the failing path:

```bash
k -n operations-lab patch service debug-web --type=json \
  -p='[{"op":"replace","path":"/spec/ports/0/targetPort","value":8080}]'
k -n operations-lab get endpointslices -l kubernetes.io/service-name=debug-web -o yaml
k -n operations-lab exec client -- wget -qO- -T 3 http://debug-web.operations-lab.svc/
```

Allow controller propagation before interpreting the final request. The verifier polls until that same Service request works:

```bash
python3 scripts/verify-operation-lessons.py --section debugging
```

The YAML deliberately retains the broken port so the exercise can be reset by reapplying it. The live narrow repair should become a reviewed source fix in a real release workflow; another reconciler could otherwise put the error back.

## 4 · Choose the diagnostic tool for the boundary

`kubectl exec` runs a command in an existing container and requires that executable to exist there. Minimal images may lack a shell or network tools. `kubectl debug` can add an ephemeral diagnostic container, create a debug copy or support Node debugging, subject to permissions and runtime capabilities. These are different interventions with different access and execution effects. [S3]

This lab uses the existing separate client Pod. It does not add ephemeral containers or run privileged Node diagnostics. A successful port-forward would also exercise a different path from the original Service client, so use it to narrow a problem and then validate the original route. [S3, S4]

## 5 · Tradeoffs and remaining problems

| Technique | Cost or limitation | Related approach |
| --- | --- | --- |
| Inspect API state | Reports may lag actual execution | Correlate with direct, time-scoped observations |
| Restart quickly | Can erase evidence and hide recurrence | Capture reason, logs and identity before repair |
| Test a direct Pod endpoint | Bypasses parts of the original route | Retest the original client path |
| Add powerful debug tooling | Extra access and cluster mutation | Scoped roles, controlled tools and a recorded hypothesis |
| Fix a live field | Desired-state automation may overwrite it | Review and reconcile the authoritative manifest |

At staff level, reduce investigation time with a maintained dependency map, known probes and runbooks that explain what each observation proves. Preserve uncertainty: a single successful request is evidence for that time, source and path, not proof of every route under load.

## 6 · Predict before checking

1. Does successful DNS resolution prove the application port is correct?
2. Does a Ready endpoint guarantee the Service's targetPort matches the listener?
3. Does direct Pod success verify the Service forwarding path?
4. What must the final retest exercise?

<details>
<summary>Check your reasoning</summary>

1. No. Lookup and connection are separate operations.
2. No. Readiness may check a different port/path.
3. No. It narrows the failure boundary.
4. The original failing operation through its original route and relevant client identity.

</details>

## Expected result and observed scope

On **22 November 2026**, DNS resolved, the wrong-port Service request failed, and Pod-IP port 8080 succeeded. EndpointSlices showed target port 8081 before repair. Changing targetPort to 8080 restored the original Service request. Ephemeral-container and Node-debug paths were not tested. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Debug applications](https://kubernetes.io/docs/tasks/debug/debug-application/) — investigation entry points.
- **[S2]** [Debug Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/) — state, events and execution failures.
- **[S3]** [Debug running Pods](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/) — exec, ephemeral containers, copied Pods and Node diagnostics.
- **[S4]** [Debug Services](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/) — DNS, Service settings, selectors and backend tests.

**Next:** [Pod autoscaling](lessons/0037-pod-autoscaling.html) — distinguish desired replica count from per-Pod resource size.


### Mechanism snapshots

1. **Original symptom — Name the failed outcome:** Client cannot GET web:80. Keep the request, caller, namespace and expected response concrete.
2. **DNS boundary — Test name resolution:** web resolves to ClusterIP. This narrows the hypothesis; it does not prove connection or application behavior.
3. **Service boundary — Inspect backend mapping:** Service targetPort=9999; app listens 8080. A valid Service object can still describe the wrong data path.
4. **Backend boundary — Repair and retest:** Set targetPort=8080; original GET succeeds. Verify the original symptom after the smallest supported repair. A green unrelated command is insufficient evidence.

[Open this lesson with interactive controls](lessons/0036-debugging.html).


<a id="lesson-37"></a>

# 37 · Pod autoscaling: replicas and resource size

**Problem → measured demand → coordinated count and size decisions** · About 45 minutes

[Previous: debugging](lessons/0036-debugging.html) · [Learning journey](index.html) · [Next: node autoscaling](lessons/0038-node-autoscaling.html)

Canvas frame **37 · Pod autoscaling — replicas and resource size**

## 1 · The problem: yesterday's capacity choice does not fit today's demand

The fixed `web` replica count and resource requests were chosen for an earlier load. More independent requests might benefit from more replicas; an individual replica with an insufficient memory budget might instead need more resources. Manually adjusting both after every demand change is slow and inconsistent.

**HorizontalPodAutoscaler (HPA)** changes the desired replica count of a scalable workload. **VerticalPodAutoscaler (VPA)** recommends or updates container resource settings through separately installed components. Both need measurements, policy and feasible capacity. [S1–S4]

**Analogy:** HPA adds checkout counters; VPA changes the equipment and workspace allocated to each counter.

**Where it breaks:** Counters share dependencies and space. Adding or enlarging them cannot fix every bottleneck, and the feedback loops can influence each other.

**Web thread:** HPA updates the Deployment's scale intent; the Deployment and ReplicaSet controllers still create Pods. Scheduling, startup and readiness remain necessary. VPA changes resource budgets, affecting the placement reasoning from Lesson 20.

## The visual model

![HPA changes replica intent through the scale subresource; VPA recommends or applies resource changes through its own components. Both depend on valid measurements and coordinated policy.](diagrams/markdown/37-pod-autoscaling.png)

[Full-size diagram](diagrams/markdown/37-pod-autoscaling.png) · [Vector SVG](diagrams/37-pod-autoscaling.svg) · [Editable frame](diagrams/37-pod-autoscaling.excalidraw)

## 2 · HPA: close a loop around replica count

HPA periodically reads configured metrics, computes a desired replica count and updates the target's scale subresource within configured bounds. It does not directly launch containers. The usual simplified model is: [S1]

```text
desiredReplicas = ceil(currentReplicas × currentMetric / targetMetric)
```

For two replicas averaging 90% CPU utilization against a 60% target, the simplified recommendation is three. Actual decisions also consider tolerance, missing measurements, readiness/startup handling, min/max replicas, stabilization and scaling-rate policies. This formula alone is not a complete implementation. [S1]

For CPU `averageUtilization`, the denominator is the CPU **request**, not the CPU limit or the Node's total cores. A container consuming 30m with a 50m request is at 60%; the same 30m with a 100m request is at 30%. If relevant requests are missing, the utilization calculation can be undefined and prevent action for that metric. [S1]

`autoscaling/v2` supports resource, container-resource, custom and external metric sources. CPU signals need a compatible resource-metrics provider; custom/external metrics need corresponding API adapters. With multiple metrics, HPA considers their replica recommendations and normally selects the largest; errors can inhibit a proposed scale-down. Inspect status rather than assuming a stored HPA is working. [S1]

**Version note, checked 22 November 2026:** although Metrics API v1 is stable in Kubernetes v1.37 and kubectl supports it, the current HPA documentation still requires `metrics.k8s.io/v1beta1` for resource metrics. Validate the actual provider and consumer versions. [S1, S5]

## 3 · VPA: recommend or apply resource settings

VPA is not built into the default Kubernetes installation. Its CRD and components include a recommender, updater and admission controller. Usage history informs recommendations; policy determines whether and how changes are applied. Limits can also be controlled depending on `controlledValues`. [S3, S4]

| `updateMode` | Intended behavior |
| --- | --- |
| `Off` | Produce recommendations; do not automatically change Pod resources |
| `Initial` | Assign resources at Pod creation; do not change them during that Pod's lifetime |
| `Recreate` | Assign at creation and update existing work by eviction/recreation when permitted |
| `InPlaceOrRecreate` | Attempt in-place changes; fall back to recreation if needed and supported |
| `InPlace` | Attempt only in-place changes, with required VPA/cluster support; no eviction fallback |

Support depends on installed VPA/Kubernetes versions, enabled features and workload resize constraints. **VPA does not always recreate Pods.** The current official VPA API lists `Recreate` as the default and deprecates the ambiguous `Auto` update mode. Specify the mode deliberately and check the installed API. This is separate from a container policy's similarly named `mode` field. [S4]

The [example VPA](labs/30-38-operations/vpa-example.yaml) uses updateMode Off, RequestsOnly and bounded recommendations. It is an explanatory manifest for a cluster with VPA installed; this course cluster lacks the VPA API.

## 4 · Lab: distinguish accepted intent from working actuation

After [shared setup](labs/30-38-operations/index.html):

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/autoscale-web.yaml"
k -n operations-lab rollout status deployment/autoscale-web --timeout=120s
k apply -f "$COURSE_LAB/hpa.yaml"
k -n operations-lab get hpa autoscale-web
k -n operations-lab describe hpa autoscale-web
k -n operations-lab get hpa autoscale-web -o jsonpath='{.status.conditions}{"\n"}'
k get apiservices
k api-resources --api-group=autoscaling.k8s.io
```

Allow a controller sync before reading conditions. The HPA bounds replicas to one through three and targets 60% CPU utilization. In the recorded environment it reports ScalingActive false, reason `FailedGetResourceMetric`, because the provider is absent. Do not create load and interpret the lack of scaling as proof that the application needs no capacity.

Remove HPA before a separate **manual request-change experiment**:

```bash
k -n operations-lab delete hpa autoscale-web
k apply -f "$COURSE_LAB/autoscale-request-b.yaml"
k -n operations-lab rollout status deployment/autoscale-web --timeout=120s
k -n operations-lab get deployment autoscale-web \
  -o jsonpath='{.spec.template.spec.containers[0].resources.requests.cpu}{"\n"}'
```

This explicitly changes the CPU request from 20m to 40m in the Deployment template. It is a manual rollout, **not a VPA recommendation, resize or actuation**. Use the 30m/50m/100m arithmetic example above to reason about denominator coupling; actual process CPU was not held constant in this lab.

```bash
python3 scripts/verify-operation-lessons.py --section pod_autoscaling
```

For a future fully instrumented experiment, use the [official HPA walkthrough](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/) after installing a compatible provider. Acceptance criteria should include fresh measurements, valid HPA conditions, changed replica intent, Ready added capacity and improved user outcomes. VPA needs its own installed components and separate recommendation/update evidence. [S2–S4]

## 5 · Tradeoffs and interacting loops

| Choice | Cost or failure mode | Related mitigation |
| --- | --- | --- |
| Add replicas | More dependency connections, no guaranteed linear throughput | Load tests and downstream capacity budgets |
| Increase requests | Larger Pods may no longer fit Nodes | Scheduling and node autoscaling |
| React quickly | Oscillation or transient overreaction | Stabilization, rate policies and suitable signals |
| Use CPU utilization | Request changes alter the signal even at constant usage | Coordinate VPA/HPA metrics and ownership |
| Run multiple configuration actors | Manifest application can reset replicas or resource fields | Explicit field ownership in delivery/GitOps |
| Depend on reactive scaling | Measurement, provisioning and warmup delays | Minimum capacity, headroom and admission/backpressure |

At staff level, write down **sensor → decision → actuator → delay → success signal** for every loop. Avoid independently tuning HPA and VPA against the same changing CPU denominator. A recommendation, an API update, a scheduled Pod and useful serving capacity are separate milestones.

## 6 · Predict before checking

1. Requests double while actual CPU remains constant. What happens to request-based utilization?
2. Does an accepted HPA object prove it can read metrics?
3. Does VPA Off resize Pods?
4. Does HPA create Nodes if new replicas remain Pending?

<details>
<summary>Check your reasoning</summary>

1. It halves for the corresponding request-based measurement.
2. No. Inspect conditions, measurements and changed scale intent.
3. No. It only recommends.
4. No. Node provisioning is a separate integration.

</details>

## Expected result and observed scope

On **22 November 2026**, HPA was accepted but ScalingActive was false with FailedGetResourceMetric. The provider and VPA API were absent. HPA was removed after observation. A manual template change set CPU requests to 40m. HPA replica scaling, VPA recommendations and VPA updates were not tested. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Horizontal Pod autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) — metrics, formula, conditions, stabilization and compatibility.
- **[S2]** [HPA walkthrough](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/) — provider prerequisites and a complete scaling experiment.
- **[S3]** [Vertical Pod autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/vertical-pod-autoscale/) — components and resource adjustment.
- **[S4]** [Official VPA API](https://github.com/kubernetes/autoscaler/blob/master/vertical-pod-autoscaler/docs/api.md) — modes, defaults, policies and feature requirements. This is the official Kubernetes autoscaler project; match its documentation to the installed release.
- **[S5]** [Resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) — Metrics API and consumers.

**Next:** [Node autoscaling](lessons/0038-node-autoscaling.html) — meet additional workload demand with feasible machine supply.


### Mechanism snapshots

1. **Metrics — Measure relative to requests:** 2 replicas at 90%, target 60%. For CPU utilization the denominator is requested CPU, not the CPU limit.
2. **HPA calculation — Compute simplified target:** ceil(2 × 90 / 60) = 3. Real HPA also accounts for missing samples, tolerance, readiness, stabilization and rate policy.
3. **Workload scale — Update scale intent:** Deployment replicas 2 → 3. HPA does not create containers or Nodes directly. VPA is a separate resource-sizing mechanism.
4. **Ready capacity — Wait for useful capacity:** Third Pod schedules and becomes Ready. Missing metrics, capacity or downstream headroom can block the intended outcome. API acceptance alone proves none of them.

[Open this lesson with interactive controls](lessons/0037-pod-autoscaling.html).


<a id="lesson-38"></a>

# 38 · Node autoscaling: feasible capacity and cost

**Problem → provider-backed machine supply → deliberate consolidation** · About 40 minutes

[Previous: Pod autoscaling](lessons/0037-pod-autoscaling.html) · [Learning journey](index.html)

Canvas frame **38 · Node autoscaling — feasible capacity and cost**

## 1 · The problem: more desired Pods do not create more machines

HPA requests more `web` replicas, but every current Node is full or too small. The scheduler cannot assign those Pods. Repeatedly asking the Deployment for more replicas only adds more unsatisfied demand.

**Node autoscaling** provisions or adjusts machine capacity through an installed implementation and provider integration. It can also consolidate capacity when workloads can be placed more efficiently. Workload demand and machine supply are separate control loops. [S1, S2]

**Analogy:** More staff shifts need suitable buildings and equipment, not only more names on the roster.

**Where it breaks:** Machines have startup delays, constrained offerings, quotas, topology and storage requirements. Supply cannot instantly satisfy every requested shape.

**Web thread:** HPA changes replica intent; workload controllers create Pods; the scheduler exposes placement failures; the node autoscaler reasons about feasible supply; the provider creates machines; Nodes join; the scheduler still makes the binding decision.

## The visual model

![Pending demand is evaluated against allowed Node offerings, provisioned through a provider, then scheduled after Nodes join. Consolidation separately evaluates relocation, disruption controls and recovery.](diagrams/markdown/38-node-autoscaling.png)

[Full-size diagram](diagrams/markdown/38-node-autoscaling.png) · [Vector SVG](diagrams/38-node-autoscaling.svg) · [Editable frame](diagrams/38-node-autoscaling.excalidraw)

## 2 · Provision a feasible Node, then make it useful

An ordinary reactive provisioning loop examines unschedulable Pod demand, resource requests and placement constraints against permitted Node configurations. Provider-specific implementations differ: some adjust preconfigured Node groups; others choose and provision suitable configurations dynamically. Kubernetes documentation describes implementations such as Cluster Autoscaler and Karpenter; neither is installed merely by creating an HPA. [S1]

| Handoff | What can block useful capacity? |
| --- | --- |
| Pending Pods → candidate Node shape | Requests, required labels/affinity, taints/tolerations, topology and volume constraints |
| Candidate → permitted provisioning | Node-pool bounds, policies, provider quota and allowed offerings |
| Provider request → backing machine | Provider availability, capacity and startup time |
| Machine → usable Kubernetes Node | Bootstrap, registration, networking, agents and usable allocatable resources |
| Node → useful application capacity | Scheduling, image pull, volume attach, startup and readiness |

Adding more copies of an incompatible shape cannot satisfy a Pod requiring a label or storage topology that those Nodes do not provide. Raw measured CPU utilization alone is not the ordinary input that determines whether a pending Pod can fit. Requests and scheduling constraints matter even when current measured utilization is low. [S1]

Remember Node overhead: system reservations, Pod overhead and DaemonSets consume capacity. A machine with four nominal CPUs does not necessarily expose all four as allocatable application capacity. Node growth also starts more eligible DaemonSet Pods. [S1]

## 3 · Consolidation is another operational change

Removing unused or underutilized capacity can reduce cost, but a nonempty Node's workloads may need relocation. Feasibility, PDBs, graceful termination, storage and application recovery all matter. Different implementations have different disruption policies and limitations; verify the chosen product's contract. [S1]

A PDB can block a covered eviction; it does not create the replacement capacity or prevent involuntary provider failure. A local volume can constrain relocation. A long application warmup can make frequent consolidation expensive even if the scheduler predicts a fit.

The staff-level decision is a balance between spare headroom, provisioning delay, disruption frequency, cost and failure-domain risk. Avoid assuming that the cheapest steady placement is the safest operating policy during bursts or maintenance.

## 4 · Lab: a deliberately impossible fit on the static local Node

Run [shared setup](labs/30-38-operations/index.html), then:

```bash
source labs/30-38-operations/env.sh
k get nodes -o custom-columns=NAME:.metadata.name,CPU:.status.allocatable.cpu,MEMORY:.status.allocatable.memory
k apply -f "$COURSE_LAB/capacity-waiter.yaml"
k -n operations-lab get pod capacity-waiter -o wide
k -n operations-lab describe pod capacity-waiter
k -n operations-lab get pod capacity-waiter -o jsonpath='{.status.conditions}{"\n"}'
```

The Pod requests three CPUs; the recorded single-node kind cluster has only two allocatable CPUs. It remains Pending with an Insufficient cpu scheduling reason. Neither low measured host CPU nor waiting longer changes that per-Node fit.

```bash
python3 scripts/verify-operation-lessons.py --section node_autoscaling
```

This is a **capacity-mismatch experiment**, not a cloud provisioning test. The static kind cluster has no provider-backed node autoscaling configured. A future complete experiment must install a suitable implementation, permit a feasible Node offering and show the whole path from unschedulable Pod to useful application capacity. [S1]

The fixture remains Pending as evidence. When you finish studying it, it can be removed explicitly:

```bash
k -n operations-lab delete pod capacity-waiter
```

That command removes only the teaching Pod and is not automatically run by the verifier.

## 5 · Tradeoffs and related concepts

| Benefit | Cost or remaining problem | Related mechanism |
| --- | --- | --- |
| Add supply for pending demand | Provider and readiness delay | Minimum headroom and suitable startup behavior |
| Choose a larger machine | Cost and a larger failure impact | Workload sizing and failure-domain design |
| Consolidate spare capacity | Relocation and warmup disruption | PDBs, graceful termination and controlled policy |
| Fit requests efficiently | Requests may misrepresent actual needs | Usage evidence and coordinated VPA policy |
| Scale for demand | A dependency or quota may remain the bottleneck | End-to-end capacity budgets and backpressure |
| Scale a Node pool | Impossible placement constraints remain impossible | Scheduling diagnostics and allowed-offering design |

Choose node autoscaling when infrastructure supply can change and a provider integration can satisfy the workload. Choose resource/request repair when demand was wrongly declared. Change placement constraints only when that change preserves the application's intended guarantees. Adding Nodes cannot repair every Pending Pod.

## 6 · Predict before checking

1. Will ten more two-CPU Nodes fit a single Pod requesting three CPUs?
2. Does creating more HPA replicas itself provision machines?
3. Can a label or volume-topology mismatch survive a successful Node addition?
4. Does a newly registered Node prove the original user operation recovered?

<details>
<summary>Check your reasoning</summary>

1. No. A Pod's placement must fit on one suitable Node; requests are not split across Nodes.
2. No. A separate autoscaler/provider integration is needed.
3. Yes. The new capacity must satisfy the actual constraints.
4. No. Verify Node usability, Pod placement, startup, readiness and the original operation.

</details>

## Expected result and observed scope

On **22 November 2026**, capacity-waiter remained Pending because its three-CPU request exceeded the static Node's two allocatable CPUs. The cluster still had one Node. Provider provisioning, Node-group changes, cloud quota behavior and consolidation were not tested. [Recorded checks](labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Node autoscaling](https://kubernetes.io/docs/concepts/cluster-administration/node-autoscaling/) — provisioning, consolidation, requests, constraints and implementation responsibilities.
- **[S2]** [Workload autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/) — horizontal/vertical demand adjustment versus infrastructure supply.
- **[S3]** [Horizontal Pod autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) — the replica-count loop.

**Next:** [Deployment strategy selection](lessons/0039-deployment-strategies.html) — choose rolling, canary or blue/green change based on compatibility, risk, capacity and promotion evidence.


### Mechanism snapshots

1. **Pending demand — Observe an unschedulable Pod:** Request 3 CPU; existing Node has 2. More replicas cannot fix an individual Pod that cannot fit.
2. **Node autoscaler — Simulate candidate capacity:** Choose a compatible 4-CPU Node type. Labels, taints, topology, limits and available provider inventory affect feasibility.
3. **Provider — Provision a machine:** Provider request → machine boot. A configured autoscaler and provider integration are required; quota and boot delays remain.
4. **New Node — Make capacity usable:** Node Ready → scheduler places Pod. Networking, agents, storage and application startup still matter. Consolidation is a separate potentially disruptive change.

[Open this lesson with interactive controls](lessons/0038-node-autoscaling.html).


<a id="lesson-39"></a>

# 39 · Deployment strategy selection: choose the change contract

**Problem → explicit constraints → controlled exposure and recovery** · About 35 minutes

[Previous: node autoscaling](lessons/0038-node-autoscaling.html) · [Learning journey](index.html) · [Next: canary release](lessons/0040-canary-release.html)

Canvas frame **39 · Deployment strategies — choose the change contract**

## 1 · The problem: “deploy the new version” leaves the risky decisions unspecified

`web` has healthy replicas and a new release is ready. Do we accept an interruption? Can both versions safely use the same database? Must we expose only a small cohort first? How much spare capacity can we afford? What would undo actually recover?

A **deployment strategy** is the plan for introducing changed execution and exposure under those constraints. The Kubernetes Deployment controller provides Pod replacement mechanisms; routing and delivery systems can compose those mechanisms into a broader release strategy. [S1, S2]

**Analogy:** Renovate a shop by closing it, replacing counters gradually, trialling one counter, or preparing another shop before moving customers.

**Where it breaks:** Both shops may share a stock system. Moving customers back cannot undo incompatible stock records or completed purchases.

**Web thread:** We now choose how the Deployment, readiness, Services, routing, capacity and rollback boundaries from earlier lessons work together.

## The visual model

![Four delivery choices: Recreate accepts a replacement gap, rolling replacement overlaps versions, a canary limits initial exposure, and blue/green prepares a separate target before cutover.](diagrams/markdown/39-deployment-strategies.png)

[Full-size diagram](diagrams/markdown/39-deployment-strategies.png) · [Vector SVG](diagrams/39-deployment-strategies.svg) · [Editable frame](diagrams/39-deployment-strategies.excalidraw)

## 2 · Separate three controls

| Control | Concrete question | Owner or mechanism |
| --- | --- | --- |
| **Execution replacement** | Which template and how many old/new Pods should exist? | Deployment and ReplicaSet controllers |
| **Exposure** | Which ready version receives this request or cohort? | Service selectors or an implemented routing policy |
| **Promotion decision** | Is there enough evidence to increase exposure? | A named human or delivery controller with a defined policy |

A successful rollout does not implement a statistical canary evaluation. A Helm chart does not automatically decide traffic weights. GitOps can reconcile the desired resources for any of these patterns; it still needs an explicit release policy. [S1–S3]

In the Kubernetes Deployment API, `spec.strategy.type` has **RollingUpdate** and **Recreate** values; RollingUpdate is the default. **Canary** and **blue/green** are composition patterns, not additional values for that field. Kubernetes documentation describes using multiple Deployments for canary releases. [S1]

## 3 · Compare options against the actual constraint

| Option | Useful starting condition | Main cost | Recovery question |
| --- | --- | --- | --- |
| Recreate | An interruption is acceptable and workload-version overlap should be avoided | A replacement gap; startup failures prolong it | Can the replacement start, and have external writers been coordinated? |
| RollingUpdate | Versions can coexist and gradual replacement is sufficient | Overlap capacity and compatibility during the rollout | Can a retained template safely run against current state? |
| Canary | Initial user impact must be bounded and there is meaningful comparison evidence | Routing, measurement, sample size and promotion logic | Can exposure be reduced, and what effects already escaped? |
| Blue/green | A separately prepared target should be validated before broad cutover | Parallel capacity and duplicated environment configuration | Is blue still compatible with the current data and connection state? |

This table is course design guidance grounded in the mechanisms, not a Kubernetes guarantee that one option is universally safer.

Recreate terminates the old workload Pods before creating the new generation during an upgrade. Its documented guarantee is scoped to upgrades: ordinary manual Pod deletion follows ReplicaSet replacement behavior. It is not a distributed lock that fences every external writer or proves exclusive database access. [S1]

Canary limits only what the selected exposure boundary controls. A candidate background consumer might process an entire queue even if its HTTP traffic is tiny. Blue/green separates application fleets, but a shared database, cache or external API can remain a shared failure domain. These are consequences to reason about in the application design.

## 4 · Work backward from a release contract

Before choosing a tool, write down:

1. **Compatibility:** can old and new versions share APIs, data formats, sessions, messages and configuration?
2. **Exposure:** requests, users, tenants, queue partitions or entire environments—which unit are we controlling?
3. **Capacity:** can both generations fit, including terminating overlap and dependency connections?
4. **Evidence:** which useful outcome, observation window and minimum sample justify promotion?
5. **Stop and recovery:** who acts, what stops, what is restored, and which effects are irreversible?

For a database change, a useful design exercise is to separate introducing a compatible schema, moving readers/writers, and removing the old contract only after the recovery window closes. This is application migration design; Kubernetes does not perform it merely because a Deployment strategy was selected.

## 5 · Exercise: choose and defend a strategy

Use the [release worksheet](labs/39-44-delivery/release-plan.html). These are original teaching scenarios:

- **Scenario A:** a small internal tool can accept two minutes of downtime, but both application versions must not operate simultaneously. Recreate may fit the workload replacement requirement; identify any external actors that still need coordination.
- **Scenario B:** stateless HTTP replicas are compatible, spare capacity is limited, and ordinary replacement is acceptable. Start with a rolling update; define readiness and outcome checks.
- **Scenario C:** a payment-path regression could be severe, and enough representative traffic exists to compare versions. Consider canary exposure with a meaningful abort policy. Explain how you contain side effects outside the router.
- **Scenario D:** a new fleet needs full pre-cutover validation and enough parallel capacity exists. Consider blue/green; define preview coverage, connection draining and the retirement window.

There is no single strategy-selection algorithm being tested. Your result is a justified operating contract. The shared verifier tests later lesson fixtures and decision examples, not these architectural judgments:

```bash
python3 scripts/verify-delivery-lessons.py
```

## 6 · Tradeoffs, related solutions and staff-level reasoning

More gates and environments cost time and capacity. Fewer gates increase reliance on compatibility and recovery. Better routing cannot compensate for missing observability; better observability cannot rewind an irreversible external effect.

Connect the remaining gaps to their owners: [canary release](lessons/0040-canary-release.html) controls partial exposure, [blue/green](lessons/0041-blue-green.html) separates preparation from cutover, [graceful termination](lessons/0032-graceful-termination.html) handles work in flight, and [rollbacks](lessons/0031-rollbacks.html) define the template recovery boundary.

At staff level, review the combined change across application, data, background work and operational ownership. “We use blue/green” is incomplete until the team can explain which boundary changes, which evidence is required, and what can block or invalidate recovery.

## 7 · Predict before checking

1. Is Canary a valid Deployment strategy type?
2. Does switching traffic back restore an old database schema?
3. Does readiness alone supply a canary promotion decision?
4. Can GitOps manage resources for a rolling or canary release?

<details>
<summary>Check your reasoning</summary>

1. No. It is a pattern built from workloads and exposure controls.
2. No. Data recovery has its own contract.
3. No. Define useful outcomes and a decision owner.
4. Yes. Desired-state reconciliation and exposure strategy answer different questions.

</details>

## Evidence and limits

Official sources were consulted on **28 November 2026**. The [offline checks](labs/39-44-delivery/verification.json) passed. The local course API refused connections; no cluster release strategy or production promotion was executed in this batch.

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — strategy values, replacement and multiple-Deployment canaries.
- **[S2]** [Services](https://kubernetes.io/docs/concepts/services-networking/service/) — stable entry and selected backends.
- **[S3]** [Gateway API traffic splitting](https://gateway-api.sigs.k8s.io/guides/user-guides/traffic-splitting/) — implemented route weights and backend selection.

**Next:** [Canary release](lessons/0040-canary-release.html) — distinguish candidate capacity from candidate exposure.


### Mechanism snapshots

1. **Release constraints — Define the change contract:** Allowed interruption, headroom, data compatibility. Choose a strategy from concrete constraints rather than its name.
2. **Capacity — Budget overlap:** Rolling uses bounded surge; blue/green duplicates fleet. Nominal replica counts omit startup, termination and dependency costs.
3. **Exposure control — Choose who sees change:** All-at-once or controlled subset. Pod rollout mechanics and user traffic exposure are separate controls.
4. **Recovery — Define recovery evidence:** Known artifact + compatible data + user check. A fast traffic reversal does not automatically reverse persistent side effects.

[Open this lesson with interactive controls](lessons/0039-deployment-strategies.html).


<a id="lesson-40"></a>

# 40 · Canary release: expose a subset, learn, decide

**Problem → limited exposure → evidence-based promotion** · About 40 minutes

[Previous: strategy selection](lessons/0039-deployment-strategies.html) · [Learning journey](index.html) · [Next: blue/green releases](lessons/0041-blue-green.html)

Canvas frame **40 · Canary release — expose a subset, learn, decide**

## 1 · The problem: a healthy process can still be a bad release

The new `web` version passes startup and readiness checks but may fail for real inputs. Replacing the entire fleet immediately increases the impact of an undiscovered regression. Testing only an isolated candidate may miss realistic dependencies and traffic.

A **canary release** keeps a stable version while exposing a candidate to a limited subset of relevant traffic or work. Observe both, then explicitly promote, hold or abort. Kubernetes supports independent versioned Deployments; exposure and analysis require additional choices. [S1, S2]

**Analogy:** Trial a new checkout process at a small number of counters while keeping the current process available.

**Where it breaks:** A counter's customers may not represent everyone. Both versions may also depend on the same payment system.

**Web thread:** The Deployment creates candidate capacity; selectors identify versions; the traffic implementation chooses exposure; the release owner decides whether observed behavior justifies expansion.

## The visual model

![An implemented router sends illustrative 95:5 traffic weights to stable and canary Services, each selecting its own Deployment, while promotion uses a separate observation loop.](diagrams/markdown/40-canary-release.png)

[Full-size diagram](diagrams/markdown/40-canary-release.png) · [Vector SVG](diagrams/40-canary-release.svg) · [Editable frame](diagrams/40-canary-release.excalidraw)

## 2 · Create candidate capacity without confusing its owner

The [fixture](labs/39-44-delivery/canary.yaml) contains separate `web-stable` and `web-canary` Deployments with non-overlapping version selectors. Both label Pods `app: web`, but use `release: stable` or `release: canary` to distinguish them.

Three Services make the selection choices visible:

| Service | Selector | Intended set |
| --- | --- | --- |
| web-stable | app=web, release=stable | Stable ready backends |
| web-canary | app=web, release=canary | Candidate ready backends |
| web-shared | app=web | Both versions' eligible backends |

Labels connect sets; ownership remains with the appropriate workload controllers. Keep Deployment selectors separate so controllers do not contend over the same intended set. [S1–S3]

A plain Service does not offer a per-version weight field. Using nine stable Pods and one candidate Pod behind a broad selector is a **coarse capacity-ratio approach**, not a promise of exactly 10% of user requests. Connections, affinity, topology, implementation and workload behavior affect observed distribution. [S2]

## 3 · An explicit router separates traffic share from replica share

An implemented Gateway API HTTPRoute can refer to separate Services with relative weights. In this example:

```yaml
backendRefs:
- name: web-stable
  port: 80
  weight: 95
- name: web-canary
  port: 80
  weight: 5
```

The candidate's configured share is `5 / (95 + 5)` for the matching weighted route. The numbers are proportional weights; they do not have to sum to 100. They do not guarantee that exactly five of every hundred observed requests, users or existing connections reach the candidate. [S4]

The [complete route example](labs/39-44-delivery/weighted-route.example.yaml) needs Gateway API CRDs, a supported implementation, a usable Gateway and the referenced Services. A YAML file alone does not enforce traffic. The diagram shows this implemented-router case; the optional local cluster exercise below tests selector membership instead.

Cohort matching can be useful when a particular representative group should see the candidate. Define the cohort and its limitations deliberately; a convenient internal test header is not automatically representative customer evidence. [S4]

## 4 · The missing part: a promotion contract

An illustrative course policy is:

1. Hold when either version has fewer than 100 samples or stale/missing evidence.
2. Abort when candidate error rate exceeds 2%, or exceeds stable by more than one percentage point.
3. Otherwise mark the candidate **eligible for review**, then consider latency, useful outcomes and other release constraints before promotion.

These thresholds are original teaching policy, not a Kubernetes default, statistical proof or an installed analysis controller. The [offline verifier](lab-tools/verify-delivery-lessons.py) exercises examples where evidence is insufficient, stale, regressed or within the policy.

Choose an observation window and comparable traffic. A candidate with zero failures among twenty requests can still conceal a rare defect. If both versions fail because a shared database is down, a simple candidate-versus-stable difference can hide severe absolute impact. Keep both absolute outcome and relative-regression checks in the operating design.

## 5 · Lab: inspect membership, then reason about exposure

The [shared lab](labs/39-44-delivery/index.html) explains prerequisites and the unavailable-API observation. These cluster commands are provided for when the dedicated course cluster is running; they were **not run in this batch**.

```bash
sh labs/39-44-delivery/prepare.sh
source labs/39-44-delivery/env.sh
k -n delivery-lab get deployments,pods,services
k -n delivery-lab get endpointslices -l kubernetes.io/service-name=web-shared -o yaml
k -n delivery-lab exec delivery-client -- wget -qO- http://web-stable.delivery-lab.svc/
k -n delivery-lab exec delivery-client -- wget -qO- http://web-canary.delivery-lab.svc/
k -n delivery-lab exec delivery-client -- sh -c \
  'for i in $(seq 12); do wget -qO- http://web-shared.delivery-lab.svc/; done'
```

The fixture has two stable replicas and one candidate. Inspect readiness and endpoint membership before interpreting responses. Twelve samples need not show both versions and cannot establish a precise traffic distribution.

To stop candidate eligibility at this coarse shared Service boundary, select stable explicitly:

```bash
k -n delivery-lab patch service web-shared --type=merge \
  -p='{"spec":{"selector":{"app":"web","release":"stable"}}}'
```

This is a selector change, not a weighted canary-controller abort. Direct candidate access and candidate background work are separate. Re-running prepare restores the fixture's broad shared selector.

The offline check runs without a cluster:

```bash
python3 scripts/verify-delivery-lessons.py
```

## 6 · Tradeoffs and related solutions

| Gap | Implication | Related approach |
| --- | --- | --- |
| Small or biased traffic sample | Passing evidence may not generalize | Longer/comparable observations and workload-specific tests |
| Candidate side effects escape the HTTP router | Low request share may still have broad impact | Idempotency, queue/work partitioning and dependency controls |
| More versions and routing states | More operating complexity | Explicit ownership, automation and a recorded release plan |
| Traffic routed back | Committed data or emitted messages remain | Compatibility and an application recovery plan |
| Missing telemetry | The gate cannot justify promotion | Monitoring-pipeline freshness and hold behavior |

At staff level, identify the unit whose impact you are limiting. A percentage on a dashboard is insufficient without a defined population, time window, shared-dependency analysis and decision owner.

## 7 · Predict before checking

1. Does one candidate among ten Pods guarantee 10% of requests?
2. Does creating the candidate Deployment automatically begin a weighted rollout?
3. Should missing metrics be treated as zero errors?
4. Does routing back undo candidate writes?

<details>
<summary>Check your reasoning</summary>

1. No. Replica share and measured request share differ.
2. No. Capacity, routing and promotion are separate controls.
3. No. Hold and diagnose missing evidence.
4. No. External effects have their own recovery contract.

</details>

## Evidence and limits

On **28 November 2026**, selector-membership and promotion-policy **models** passed offline. No requests, weighted Gateway implementation or live promotion were tested because the course API was unavailable. [Recorded checks](labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — separate versioned Deployments and controller selectors.
- **[S2]** [Services](https://kubernetes.io/docs/concepts/services-networking/service/) — selectors, backends and traffic behavior.
- **[S3]** [Labels and selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) — set membership and selection.
- **[S4]** [Gateway API traffic splitting](https://gateway-api.sigs.k8s.io/guides/user-guides/traffic-splitting/) — weights, backend references and matching examples.

**Next:** [Blue/green releases](lessons/0041-blue-green.html) — prepare a separate target before moving ordinary traffic.


### Mechanism snapshots

1. **Stable fleet — Keep stable serving:** stable has its own selector and identity. Do not accidentally overlap controller selectors or transfer ownership.
2. **Candidate fleet — Prepare candidate:** Candidate Ready, same request contract. Readiness is necessary evidence but does not prove equivalent user outcomes.
3. **Traffic router — Expose a subset:** Router assigns 10% new requests to candidate. Replica proportions alone do not guarantee traffic weights. Routing implementation and connection behavior matter.
4. **Promotion policy — Decide from evidence:** Enough fresh samples → hold, abort or promote. Compare user outcomes with a declared observation and recovery policy; a quiet small sample is weak evidence.

[Open this lesson with interactive controls](lessons/0040-canary-release.html).


<a id="lesson-41"></a>

# 41 · Blue/green releases: prepare, validate, switch

**Problem → separate preparation → deliberate entry cutover** · About 35 minutes

[Previous: canary release](lessons/0040-canary-release.html) · [Learning journey](index.html) · [Next: Helm charts](lessons/0042-helm-charts.html)

Canvas frame **41 · Blue/green releases — prepare, validate, switch**

## 1 · The problem: preparation should finish before broad exposure starts

`web` needs a new version with configuration and dependency changes. We want to start and inspect the target fleet before ordinary traffic uses it, then retain the old fleet briefly as a possible recovery target.

**Blue/green** uses two application environments: blue currently serves the active entry; green is prepared and tested separately. Promotion changes the entry's desired target. In this lesson, separate Deployments and Service selectors compose the pattern from Kubernetes primitives. There is no built-in blue/green Deployment strategy enum value. [S1–S3]

**Analogy:** Prepare and inspect a new shop before changing the sign that directs customers there.

**Where it breaks:** Customers already inside the old shop do not teleport. Both shops may also share a stock system that the move does not restore.

**Web thread:** Workload creation, readiness, preview routing, active routing, old connection draining and eventual retirement are separate milestones.

## The visual model

![The active Service selects blue before promotion and green afterward; a separate preview Service can reach green first. Old connections and shared data remain separate concerns.](diagrams/markdown/41-blue-green.png)

[Full-size diagram](diagrams/markdown/41-blue-green.png) · [Vector SVG](diagrams/41-blue-green.svg) · [Editable frame](diagrams/41-blue-green.excalidraw)

## 2 · Make each boundary visible

| Resource | Purpose | Important boundary |
| --- | --- | --- |
| Deployment web-blue | Keep old application capacity available | Its selector identifies blue Pods only |
| Deployment web-green | Prepare target capacity | It must become Ready and pass meaningful preview checks |
| Service web-active | Stable ordinary entry | Selector changes blue → green during promotion |
| Service web-preview | Reach green before promotion | Preview access does not verify the entire active entry path |

The [fixture](labs/39-44-delivery/blue-green.yaml) uses `app: bg-web` plus a `release` label, so it is separate from the canary fixture. Each environment has one replica for a small local exercise. Real capacity planning must account for enough green serving capacity, blue overlap, agent overhead and shared dependencies.

Services select Pods through labels and expose changing backends through EndpointSlices. Forwarding behavior is implemented by the cluster data plane. Changing a Service selector changes intended backend membership; it does not synchronously rewrite every connection across every component. [S2, S3]

## 3 · Promote in stages

1. **Prepare:** create green while blue serves; validate image identity, configuration adoption, dependency access and placement.
2. **Preview:** test useful operations through the preview path. Explain how preview differs from ordinary traffic, identity and load.
3. **Cut over:** change the active entry's selector or an appropriate router target, then observe propagation and test the active path.
4. **Retain and retire:** keep blue only while it is a valid recovery target. Drain old work before removing old capacity.

Readiness helps determine backend eligibility; it does not prove business correctness. Retaining old Pods also does not make them compatible with database changes made after promotion. [S1, S2]

For existing HTTP keep-alive sessions, WebSockets or long-running streams, define whether old connections drain, expire or reconnect. A selector patch alone is not a complete protocol-draining design. Connect this to [graceful termination](lessons/0032-graceful-termination.html).

## 4 · Lab: preview, patch and verify the original entry

These commands are a **runnable cluster exercise, unrun in this batch**. Start the dedicated local cluster as described in [Lesson 07](lessons/0007-local-cluster-kubectl.html), then use [shared setup](labs/39-44-delivery/index.html):

```bash
sh labs/39-44-delivery/prepare.sh
source labs/39-44-delivery/env.sh
k -n delivery-lab rollout status deployment/web-blue --timeout=120s
k -n delivery-lab rollout status deployment/web-green --timeout=120s
k -n delivery-lab exec delivery-client -- wget -qO- http://web-active.delivery-lab.svc/
k -n delivery-lab exec delivery-client -- wget -qO- http://web-preview.delivery-lab.svc/
```

Active should identify blue; preview should identify green. Inspect the exact selector and backend state:

```bash
k -n delivery-lab get service web-active -o yaml
k -n delivery-lab get endpointslices -l kubernetes.io/service-name=web-active -o yaml
k -n delivery-lab patch service web-active --type=merge \
  -p='{"spec":{"selector":{"app":"bg-web","release":"green"}}}'
k -n delivery-lab get endpointslices -l kubernetes.io/service-name=web-active -o yaml
k -n delivery-lab exec delivery-client -- wget -qO- http://web-active.delivery-lab.svc/
```

Allow propagation and repeat fresh requests; do not interpret one immediate stale observation as proof the update was rejected. Both Deployments remain running. The final request must use **web-active**, because preview success alone does not validate the changed active route.

For a route-back exercise while this stateless fixture remains compatible:

```bash
k -n delivery-lab patch service web-active --type=merge \
  -p='{"spec":{"selector":{"app":"bg-web","release":"blue"}}}'
```

After propagation, retest web-active. The optional verifier performs the blue → green test and restores the active selector to blue. It does not test existing connections or data recovery:

```bash
python3 scripts/verify-delivery-lessons.py --cluster
```

## 5 · Tradeoffs and related solutions

| Benefit | Cost or remaining problem | Related mechanism |
| --- | --- | --- |
| Validate green before exposure | Full duplicate fleet and dependency load | Capacity and cost planning |
| Keep a stable active name | Routing changes propagate asynchronously | Readiness, data-plane checks and connection draining |
| Retain old capacity | Old code may no longer understand current data | Compatible data transitions or forward repair |
| Switch broad exposure together | A regression can affect the full entry quickly | Canary exposure or staged environment promotion |
| Use a preview route | It may bypass production identity/routing/load conditions | Test the actual active path after cutover |

At staff level, define the environment boundary. Two Deployments sharing a database are two compute fleets, not two independent copies of the whole system. Retaining blue is valuable only if its code, configuration, credentials and dependency contracts still form a usable recovery state.

## 6 · Predict before checking

1. Does changing the active selector immediately move an established connection?
2. Does a green preview response prove the active path works?
3. Does a Service switch restore blue's historical database state?
4. Why keep blue for a defined window rather than forever?

<details>
<summary>Check your reasoning</summary>

1. No. Define the protocol and implementation's connection behavior separately.
2. No. Retest the original active route.
3. No. Data is outside the selector change.
4. It costs capacity and becomes a misleading recovery target once compatibility expires.

</details>

## Evidence and limits

The fixtures and selectors were parsed and reviewed offline on **28 November 2026**. The course API was unavailable, so live cutover, request behavior, connection draining and route-back were not executed. These are expected lab observations, not claimed results. [Verification record](labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — independent workloads and replacement strategies.
- **[S2]** [Services](https://kubernetes.io/docs/concepts/services-networking/service/) — selectors, EndpointSlices and forwarding responsibilities.
- **[S3]** [Labels and selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) — the selection mechanism used in the exercise.

**Next:** [Helm charts](lessons/0042-helm-charts.html) — package related resource intent without confusing packaging with traffic strategy.


### Mechanism snapshots

1. **Blue active — Keep blue live:** Active selector release=blue. The old fleet continues serving while replacement capacity is prepared.
2. **Green preview — Validate green separately:** Preview selector release=green. Test compatibility and dependency capacity before broad exposure.
3. **Active entry — Change the active entry:** Selector release blue → green. Endpoint and forwarding consumers converge asynchronously; existing connections may still use blue.
4. **Retirement — Retire after verification:** Drain blue after outcome checks. Retaining blue costs capacity, and reversing traffic does not undo data or external side effects.

[Open this lesson with interactive controls](lessons/0041-blue-green.html).


<a id="lesson-42"></a>

# 42 · Helm charts: package related Kubernetes intent

**Problem → reusable inputs → reviewable generated resources** · About 45 minutes

[Previous: blue/green releases](lessons/0041-blue-green.html) · [Learning journey](index.html) · [Next: CI/CD integration](lessons/0043-cicd-integration.html)

Canvas frame **42 · Helm charts — package related Kubernetes intent**

## 1 · The problem: copied resource bundles drift

`web` now needs a Deployment, Service and configuration in several environments. Copying entire YAML bundles makes it easy to fix one copy while another keeps an old port, selector or image. A giant shell substitution script merely moves the duplication into another language.

A **Helm chart** packages related Kubernetes resource templates, default values and optional supporting files such as an input schema and dependencies. Helm combines those inputs into manifests. Standalone Helm commands can also manage a named installation, called a **release**. [S1–S4]

**Analogy:** A building-plan package has reusable drawings and a controlled list of site-specific options.

**Where it breaks:** A rendered plan does not prove that construction was admitted, completed or useful. It also cannot restore the surrounding city's history.

**Web thread:** Helm generates the Deployment and Service intent. Kubernetes controllers still reconcile the resulting API objects, and the network implementation still forwards traffic.

## The visual model

![A chart and values are rendered into Kubernetes manifests, with separate lifecycle ownership for standalone Helm CLI releases and Argo CD using Helm as a renderer.](diagrams/markdown/42-helm-charts.png)

[Full-size diagram](diagrams/markdown/42-helm-charts.png) · [Vector SVG](diagrams/42-helm-charts.svg) · [Editable frame](diagrams/42-helm-charts.excalidraw)

## 2 · Understand the package before the commands

The [small course chart](labs/39-44-delivery/chart/Chart.yaml) contains:

| File or directory | Role |
| --- | --- |
| Chart.yaml | Chart metadata, including chart API and package version |
| values.yaml | Default configurable inputs |
| values.schema.json | Constraints on the values structure and allowed values |
| templates/ | Templates for ConfigMap, Deployment and Service |
| files/app.py | Public fixture source embedded in the ConfigMap |

Four identities deserve separate names:

- **Chart version**, here `0.1.0`, identifies the chart package version.
- **appVersion**, here `teaching-a`, is informative application metadata; it does not automatically choose the image in every template.
- **Release name**, for example `course`, identifies a named Helm installation in a namespace.
- **Image reference**, ideally a published digest for a controlled release, identifies the container artifact the generated workload should use. [S1, S6]

Our template explicitly reads `image.repository`, `image.tag` and `image.digest`. A nonempty digest takes precedence in that template because we wrote that behavior. Merely changing appVersion does not alter those fields.

Values can come from chart defaults, values files and command-line overrides. Later/more-specific overrides take precedence according to Helm's documented rules. Review the effective values and rendered manifests rather than assuming a filename describes the final result. [S2, S4]

## 3 · Architecture fit: rendering and lifecycle are different roles

`helm template` renders locally. It does not prove cluster API compatibility, admission, resource availability or application behavior. `helm lint` catches chart problems but is also not a serving test. [S3]

Standalone `helm install` and `helm upgrade` manage release resources and history. `helm rollback` selects an earlier release revision; it does not roll back a database or guarantee an older binary can use current external state. Release revisions and Deployment revisions are different histories. [S4, S5]

**Argo CD's Helm integration differs:** it uses Helm to render templates, while Argo CD manages the application lifecycle. Do not expect an Argo-managed chart to behave like an independently installed Helm CLI release in `helm list` or to share all hook lifecycle semantics. Choose and document the actual owner. [S7]

## 4 · Offline lab: render, inspect and reject invalid input

Run from the repository root. [Lab setup](labs/39-44-delivery/index.html) explains the `h` helper and pinned Helm version:

```bash
source labs/39-44-delivery/env.sh
h version --short
h lint "$COURSE_DELIVERY/chart" --strict
h template course "$COURSE_DELIVERY/chart" --namespace delivery-lab > /tmp/course-a.yaml
h template course "$COURSE_DELIVERY/chart" --namespace delivery-lab \
  -f "$COURSE_DELIVERY/values-green.yaml" > /tmp/course-b.yaml
diff -u /tmp/course-a.yaml /tmp/course-b.yaml
```

The override changes replicas from one to two and the visible RELEASE value from teaching-a to teaching-b. The Deployment selector and Service selector remain stable. A changing application version is not used as the immutable Deployment selector.

The ConfigMap contains fixture code, and the Pod-template checksum annotation changes if that code changes. This is an explicit chart convention that triggers replacement through template change; a mutable ConfigMap alone does not restart already running Python processes.

Try an input that violates the values schema:

```bash
h template course "$COURSE_DELIVERY/chart" \
  -f "$COURSE_DELIVERY/values-invalid.yaml"
# Expected rejection: replicaCount must be at least one.
python3 scripts/verify-delivery-lessons.py
```

The verifier also checks digest rendering with a **synthetic** SHA-256 value. That proves template construction, not that the digest exists in a registry. Never deploy that synthetic value as if it were a published image.

## 5 · Optional cluster continuation: a standalone Helm release

These commands were **not run in this batch**. Use them only with the dedicated course cluster running and the namespace prepared:

```bash
hc upgrade --install course "$COURSE_DELIVERY/chart" \
  --namespace delivery-lab --wait --timeout 120s
k -n delivery-lab rollout status deployment/course-web --timeout=120s
k -n delivery-lab exec delivery-client -- wget -qO- http://course-web.delivery-lab.svc/
hc upgrade course "$COURSE_DELIVERY/chart" --namespace delivery-lab \
  -f "$COURSE_DELIVERY/values-green.yaml" --wait --timeout 120s
hc history course --namespace delivery-lab
```

Read the actual history before choosing an earlier revision for rollback. After a rollback, repeat rollout and application checks. The chart contains no Helm test hook; invoking `helm test` would not supply a meaningful application test we never authored. [S8]

**Version note:** checks used **Helm 4.3.2** on 28 November 2026. Its CLI exposes `--rollback-on-failure` for upgrade recovery and an optional wait strategy; do not blindly copy Helm 3 `--atomic` examples. The consulted generated command pages were labelled 4.3.1, while the general charts guide carried a Helm-4-update warning. The basic chart features used here were therefore also checked by the actual 4.3.2 CLI. Waiting or rollback-on-failure still does not establish business correctness. [S1, S4]

## 6 · Tradeoffs and staff-level questions

| Benefit | Cost or remaining problem | Related solution |
| --- | --- | --- |
| Reusable templates | Indirection hides the final API intent | Render and review the actual manifests |
| Flexible values | Too many combinations become hard to support | Narrow platform interfaces and input schemas |
| Versioned package | Unpinned dependencies or mutable image tags can change inputs | Controlled artifacts and release identity |
| Release history | External data and side effects remain outside it | Compatibility and an application recovery plan |
| Many lifecycle integrations | Two owners can fight over the same fields | Explicit Helm/GitOps ownership |

A chart is useful when a reusable resource package has a coherent interface. Plain manifests can remain clearer for a small one-off workload; another abstraction is not automatically a better operating contract. At staff level, treat chart values as a supported API with compatibility, defaults, upgrade behavior and ownership.

## 7 · Predict before checking

1. Does changing appVersion necessarily change the rendered image?
2. Does successful template rendering prove admission or readiness?
3. Does Helm rollback restore a database snapshot?
4. Who manages an Argo CD application's lifecycle when its source is a Helm chart?

<details>
<summary>Check your reasoning</summary>

1. No. The template must explicitly use the relevant value.
2. No. Those require different checks.
3. No.
4. Argo CD; Helm is used for rendering in that integration.

</details>

## Evidence and limits

Helm 4.3.2 linting, override rendering, stable selectors, schema rejection and synthetic digest construction passed offline on **28 November 2026**. Installation, upgrade, rollback, admission and application behavior were not tested against a cluster. [Recorded checks](labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Charts](https://helm.sh/docs/topics/charts/) — package structure, metadata, versions and schemas; heed its Helm 4 update note.
- **[S2]** [Values files](https://helm.sh/docs/chart_template_guide/values_files/) — inputs and precedence.
- **[S3]** [helm template](https://helm.sh/docs/helm/helm_template/) — local rendering and validation limits.
- **[S4]** [helm upgrade](https://helm.sh/docs/helm/helm_upgrade/) — release updates, flags and waiting.
- **[S5]** [helm rollback](https://helm.sh/docs/helm/helm_rollback/) — release revision selection.
- **[S6]** [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/) — tags and content digests.
- **[S7]** [Official Argo CD Helm integration source](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/helm.md) — renderer versus lifecycle ownership.
- **[S8]** [helm test](https://helm.sh/docs/helm/helm_test/) — authored release test hooks.

**Next:** [CI/CD integration](lessons/0043-cicd-integration.html) — connect source, tested artifacts, promotion intent and observed deployment outcomes.


### Mechanism snapshots

1. **Chart — Package a resource set:** templates, Chart.yaml, default values. A chart packages related Kubernetes intent; it is not itself a running controller.
2. **Values — Choose explicit input:** replicaCount=2, image digest pinned. Schema validation and values policy can reject invalid combinations.
3. **Rendered manifests — Render concrete YAML:** Deployment + Service with matching selectors. Helm template is a local transformation, not evidence that the server accepts or executes it.
4. **Lifecycle owner — Assign one release owner:** Helm CLI or a GitOps reconciler. Rendering, applying and continuous reconciliation are distinct. Multiple competing owners can overwrite each other.

[Open this lesson with interactive controls](lessons/0042-helm-charts.html).


<a id="lesson-43"></a>

# 43 · CI/CD integration: promote evidence with an artifact

**Problem → repeatable handoffs → traceable release evidence** · About 40 minutes

[Previous: Helm charts](lessons/0042-helm-charts.html) · [Learning journey](index.html) · [Next: GitOps](lessons/0044-gitops.html)

Canvas frame **43 · CI/CD integration — promote evidence with an artifact**

## 1 · The problem: the deployed bytes can differ from the tested bytes

A developer tests `web`, someone rebuilds it later, and a deployment job applies a mutable tag after another build replaced that tag. A green build result no longer proves which code or dependencies the running containers received. Concurrent jobs may also overwrite each other's target state.

**CI/CD integration** connects automated checks and artifact creation to a controlled delivery process. A useful pipeline preserves the identity of what was tested, records the reviewed environment intent, delegates deployment to a clear owner, and verifies the outcome. GitHub Actions is one concrete workflow engine; the operating model applies more broadly. [S1–S4]

**Analogy:** A factory attaches inspection records to a particular shipment and checks that the destination received that shipment.

**Where it breaks:** A valid shipping label does not prove that the contents are trustworthy or that the recipient can use them successfully. Identity is necessary evidence, not complete provenance or correctness.

**Web thread:** The pipeline runs outside the application's ordinary request path. It changes Deployment or routing intent through an authorized delivery actor; Kubernetes then performs admission, reconciliation, scheduling and execution.

## The visual model

![A release identity chain connects source checks, image digest, reviewed promotion, one delivery owner, Kubernetes outcomes and recorded release evidence.](diagrams/markdown/43-cicd-integration.png)

[Full-size diagram](diagrams/markdown/43-cicd-integration.png) · [Vector SVG](diagrams/43-cicd-integration.svg) · [Editable frame](diagrams/43-cicd-integration.excalidraw)

## 2 · Give each handoff an output contract

| Stage | Concrete output | What remains unproven |
| --- | --- | --- |
| Source review and CI checks | Source revision, check results and controlled build inputs | That every relevant behavior was tested |
| Build and publish | Identified container artifact, normally a registry digest | That a digest alone establishes trustworthy provenance |
| Environment promotion | Reviewed desired-state revision referencing that artifact | That the target accepted or ran it |
| Delivery | Recorded request by the selected deployment owner | That admission and reconciliation succeeded |
| Verification | Rollout state, actual artifact evidence and useful operation checks | That all future timings and traffic will succeed |

Kubernetes supports digest-qualified image references so the requested image content is explicit. A tag can move. A source commit identifies source, while a built artifact can also depend on base images, dependencies, tooling and build inputs. Promote a known artifact instead of assuming a later rebuild is identical. [S3]

The release record should connect source revision, image digest, chart/configuration identity, environment-intent revision, check results and promotion/recovery decisions. These record fields are course design recommendations, not a built-in Kubernetes release object.

## 3 · Decide who deploys

Two common integration shapes are:

- **Direct delivery job:** an authorized job updates Kubernetes intent, waits for progress and runs outcome checks.
- **GitOps delivery:** CI builds and checks artifacts, then a reviewed change updates the desired-state repository. A GitOps agent pulls and applies that intent. CI does not also continuously write the same managed fields. [S1, S2, S5]

Manual approval can remain part of an automated delivery process. In GitHub Actions, environments and deployment protection rules can gate jobs; concurrency controls help coordinate deployments. Their availability and exact behavior depend on repository/platform configuration. A concurrency group is also not a universal ordering guarantee or a lock against a separate GitOps reconciler. [S2]

Choose the recovery owner as well. A direct job performing `kubectl rollout undo` can conflict with a reconciler whose approved source still requests the failing version. Coordinate the authoritative intent and verification sequence rather than adding more competing writers.

## 4 · Identity and permission are part of the delivery contract

Untrusted checks and trusted promotion have different needs. An ordinary pull-request test should not inherit broad production credentials merely because it runs in the same workflow system. Scope repository, registry and cluster access to each actor's job. [S2, S4]

GitHub Actions OIDC can supply a job identity that a configured external provider exchanges for short-lived credentials. The provider's trust policy and the workflow's permissions must be configured deliberately. OIDC does not automatically grant appropriate Kubernetes RBAC or prove that every workflow is authorized to deploy. [S4]

The [example workflow](labs/39-44-delivery/workflow.example.yaml) asks only for repository read access. It downloads a pinned Helm binary from the official release server, checks the published checksum, lints and renders the public chart. It contains **no deployment job, cloud identity, image push or production secret**. It is stored outside `.github/workflows`, so it is an inactive teaching example.

## 5 · Offline lab: reject an identity mismatch

```bash
python3 scripts/verify-delivery-lessons.py
```

The verifier creates synthetic source/artifact records and checks that the promoted digest equals the digest that passed its teaching gate. It accepts the unchanged record and rejects a changed digest. This is an equality-policy exercise, **not** a registry build, signature verification, provenance attestation or a hosted CI run.

Inspect [the workflow example](labs/39-44-delivery/workflow.example.yaml) and answer:

1. Which event starts the job, and which chart path is covered?
2. Which Helm version and runner architecture does the installation step assume?
3. What result does lint/render provide, and what does it leave untested?
4. Where would an image-build record and environment-promotion review belong?
5. Which single actor would change the target cluster's desired state?

The example uses an action version tag for readability. Before adopting it, review and pin the selected action revision according to your repository's workflow policy. The example's tool checksum verifies the downloaded archive against the vendor's published checksum; the equality exercise does not establish the trustworthiness of that vendor or your entire build chain.

## 6 · Verify each later milestone

A pipeline should not collapse all success signals into “deployment finished”:

```text
job accepted
→ intended artifact and manifest identified
→ API request accepted
→ controller observes the new intent
→ sufficient intended replicas are ready
→ original user-facing operation succeeds
→ release decision and evidence recorded
```

For canary delivery, the next action may be **hold**, not promote. For a rollback, the older artifact must remain compatible with current state. A Job that ran a database migration has side effects outside the Deployment's template history. Use the evidence and recovery boundaries from Lessons 30–41. [S3, S6]

## 7 · Tradeoffs and staff-level reasoning

| Benefit | Cost or gap | Related approach |
| --- | --- | --- |
| Repeatable checks | Slow/noisy gates can block useful changes | Risk-based, meaningful checks and clear ownership |
| Traceable digest | Identity does not establish provenance or behavior | Controlled builds, trusted attestations and outcome evidence |
| Deployment automation | Credentials and concurrency expand the operating surface | Scoped identities, protected environments and serialized ownership |
| Automatic recovery | External effects may be irreversible | Compatible transitions and an explicit recovery decision |
| Generic pipeline template | Different workloads have different safety needs | A small platform contract with documented escape paths |

At staff level, define the supported delivery interface and evidence contract. Teams should know which failures stop promotion, who can override a gate, how emergencies change the source of truth, and how a partial deployment is recognized and repaired.

## 8 · Predict before checking

1. Does a green build prove the intended digest runs in the target environment?
2. Is a source commit alone sufficient to identify all build outputs?
3. Can CI and GitOps safely overwrite the same fields without coordination?
4. Does OIDC remove the need to define trust and cluster permissions?

<details>
<summary>Check your reasoning</summary>

1. No. Verify the artifact, deployment and useful operation separately.
2. No. Preserve artifact identity and relevant build inputs/evidence.
3. No. Define a clear owner for each field and handoff.
4. No. It changes credential issuance, not the need for authorization design.

</details>

## Evidence and limits

Offline Helm checks and the **synthetic artifact-identity gate** passed on **28 November 2026**. No image was built or pushed, no hosted workflow was triggered, no credentials were configured, and no deployment pipeline was executed. [Recorded checks](labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Understand GitHub Actions](https://docs.github.com/en/actions/get-started/understand-github-actions) — events, jobs, runners and steps.
- **[S2]** [Control deployments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/control-deployments) — environments, approvals and deployment coordination.
- **[S3]** [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/) — mutable tags and content digests.
- **[S4]** [OpenID Connect in GitHub Actions](https://docs.github.com/en/actions/concepts/security/openid-connect) — job identity, provider trust and short-lived credentials.
- **[S5]** [Official Argo CD automated-sync source](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/auto_sync.md) — CI source updates and agent-driven deployment.
- **[S6]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — revision progress and recovery limits.

**Next:** [GitOps](lessons/0044-gitops.html) — keep reviewed intent and actual cluster state connected over time.


### Mechanism snapshots

1. **Source and tests — Test a known revision:** Commit c17 passes declared checks. Evidence is tied to source identity and the checks actually run.
2. **Image artifact — Build identified bytes:** Image digest sha256:abc…. An immutable artifact identifier makes promotion traceable; rebuilding can produce different bytes.
3. **Promotion record — Promote the same identity:** Commit and digest match tested record. CI permissions and deployment ownership must be explicit; an equality check alone is not full provenance.
4. **Runtime verification — Verify the deployed outcome:** Observed rollout + user request. Pipeline success does not prove later reconciliation, readiness or user behavior. Record the later evidence separately.

[Open this lesson with interactive controls](lessons/0043-cicd-integration.html).


<a id="lesson-44"></a>

# 44 · GitOps: version intent, pull, reconcile

**Problem → authoritative declarations → continuous attempts at convergence** · About 45 minutes

[Previous: CI/CD integration](lessons/0043-cicd-integration.html) · [Learning journey](index.html) · [Next: control plane and etcd resilience](lessons/0045-control-plane-resilience.html)

Canvas frame **44 · GitOps — version intent, pull, reconcile**

## 1 · The problem: the cluster can drift after a successful deployment

Yesterday's delivery job applied approved `web` manifests. Today someone changes the image directly, another tool resets replicas, or a managed resource disappears. The last job result still says success while the cluster no longer matches the reviewed environment intent.

**GitOps** applies a set of operating principles to desired state: make it declarative, versioned with immutable history, automatically pulled by agents, and continuously reconciled with actual state. Keeping YAML in Git is only part of that model. [S1]

**Analogy:** An approved building plan is continuously compared with the managed structure, and an authorized caretaker attempts agreed repairs.

**Where it breaks:** If the approved plan is wrong, faithful repair can repeatedly recreate the wrong building. A history of plans also does not preserve everything stored inside it.

**Web thread:** A GitOps agent reconciles Deployment/Service declarations at one level. Deployment, ReplicaSet, scheduler and kubelet loops still perform their Kubernetes roles below it. GitOps does not replace those controllers.

## The visual model

![Versioned desired state is pulled by a GitOps agent, compared with observed Kubernetes state, and applied according to explicit policy. Sync, resource health and user outcomes remain separate questions.](diagrams/markdown/44-gitops.png)

[Full-size diagram](diagrams/markdown/44-gitops.png) · [Vector SVG](diagrams/44-gitops.svg) · [Editable frame](diagrams/44-gitops.excalidraw)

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

The [Application template](labs/39-44-delivery/argocd-application.example.yaml) enables auto-sync and selfHeal, leaves pruning false, and uses an intentionally invalid repository URL until configured. It is not applied by the lab. Its namespace/project/access policy and repository path must be appropriate before use.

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

The dictionary drift model and example YAML parsing passed offline on **28 November 2026**. Argo CD was not installed or connected, and sync, self-heal, pruning, automatic pull and resource-health behavior were not executed. The course cluster API was unavailable. [Recorded checks](labs/39-44-delivery/verification.json)

## Official sources

The OpenGitOps/Argo CD documentation sites returned HTTP 403 to the research client. The materials below were read from the projects' **official source repositories** instead; they are primary documentation, not third-party summaries.

- **[S1]** [OpenGitOps principles](https://github.com/open-gitops/documents/blob/main/PRINCIPLES.md) — declarative, versioned/immutable, automatically pulled and continuously reconciled state.
- **[S2]** [Argo CD automated sync](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/auto_sync.md) — synchronization, self-healing, pruning, retries and rollback constraints.
- **[S3]** [Argo CD health assessment](https://github.com/argoproj/argo-cd/blob/stable/docs/operator-manual/health.md) — resource-specific health checks.
- **[S4]** [Argo CD Helm integration](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/helm.md) — rendering and lifecycle ownership.
- **[S5]** [Kubernetes declarative object management](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/) — desired manifests and apply behavior.
- **[S6]** [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/) — tags and digest references.

**Next:** [Control plane and etcd resilience](lessons/0045-control-plane-resilience.html) — preserve the coordination paths on which delivery depends. Security and extension follow in [lessons 53–58](lessons/0053-serviceaccounts-authentication.html).


### Mechanism snapshots

1. **Git intent — Version desired input:** Git commit c17 contains release A. A versioned source is useful only with a clear authoritative path and ownership.
2. **GitOps controller — Observe source and live state:** Desired A differs from manual B. Diffing reports a relationship; synchronization behavior depends on policy.
3. **Live API state — Reconcile permitted drift:** Controller applies A when configured. Self-heal, pruning and sync gates are implementation/policy choices. A controller cannot resolve every incompatibility.
4. **Application outcome — Check separate outcomes:** Synced, healthy and user-success are distinct. A manual hotfix may be reverted. Durable emergency changes need a deliberate path back to authoritative intent.

[Open this lesson with interactive controls](lessons/0044-gitops.html).


<a id="lesson-45"></a>

# 45 · Control plane and etcd resilience: preserve coordination

**Problem → independent availability paths → evidence of useful coordination** · About 45 minutes

[Previous: GitOps](lessons/0044-gitops.html) · [Learning journey](index.html) · [Next: backup and disaster recovery](lessons/0046-backup-disaster-recovery.html)

Canvas frame **45 · Control plane resilience — preserve coordination**

## 1 · The problem: “the cluster is up” hides several different capabilities

One control-plane host fails. Existing `web` requests still succeed, but new Pods cannot be assigned. Alternatively, the API endpoint accepts connections while writes stall. Counting surviving processes does not explain either incident.

Control-plane resilience preserves the coordination paths needed to store intent, schedule work and reconcile changes. That requires more than multiple API servers: the entry point, etcd consensus, active controller leadership, resource capacity and dependencies must work together. [S1–S4]

**Analogy:** Several reception desks can accept paperwork, but decisions still need a functioning records office and enough authorized decision-makers.

**Where it breaks:** Reception availability and decision availability can fail independently. A records replica can also reproduce a mistaken deletion perfectly.

**Web thread:** Distinguish the current request path to existing `web` Pods from the coordination path needed to replace, scale or change them.

## The visual model

![API reachability and etcd voting membership are separate concerns; three communicating voters can lose one member, while losing two prevents a majority from committing updates.](diagrams/markdown/45-control-plane-resilience.png)

[Full-size diagram](diagrams/markdown/45-control-plane-resilience.png) · [Vector SVG](diagrams/45-control-plane-resilience.svg) · [Editable frame](diagrams/45-control-plane-resilience.excalidraw)

The diagram groups API replicas above three etcd voters in separate failure domains. The arrows represent their dependency on the store, not three independent writable databases. etcd members communicate through their consensus protocol.

## 2 · Trace what each part makes available

| Capability | Required path | What success does not establish |
| --- | --- | --- |
| Reach the API | DNS/load balancer, network, usable API server, client access | Successful state updates or workload recovery |
| Commit desired-state changes | API processing plus a functioning etcd voting majority | Enough worker capacity to execute the intent |
| Schedule/reconcile | Usable API state, active scheduler/controller leadership, dependencies | Application startup or business correctness |
| Serve an existing application request | Its actual routing, Pod and dependency path | Continued ability to replace or change that workload |

API servers can be replicated; etcd stores API state. Scheduler and controller-manager availability includes leadership, not merely the count of running replicas. Existing application paths may continue through some control-plane failures, but application dependencies, networking changes or subsequent failures can still affect them. Do not translate that possibility into a universal data-plane survival guarantee. [S1–S3]

A successful cached observation is also not proof of a functioning write quorum. Diagnose the specific failed operation and its time boundary.

## 3 · Quorum counts configured voters

For **N voting members**, the majority needed for consensus is:

```text
quorum = floor(N / 2) + 1
```

| Configured voters | Majority | Member failures tolerated under the model |
| ---: | ---: | ---: |
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |

These counts assume the surviving majority can communicate and process durable consensus work. Four voters do not buy more failure tolerance than three. A five-member cluster split into communicating groups of three and two can progress on the majority side; a split into **two, two and one has no majority**, despite the odd member count. An odd number alone is not a connectivity guarantee. [S4]

An etcd leader coordinates log replication. API server replicas are not additional etcd votes, and nonvoting learners are not counted by this formula. Membership changes themselves need a correct version-specific procedure. Adding a voter can raise the required majority; treating “add another machine” as an emergency cure can worsen the situation. Use the documented membership/provider runbook rather than disabling quorum safeguards. [S4]

## 4 · Placement and latency are part of availability

Kubeadm documents **stacked etcd**, where control-plane roles and etcd members share hosts, and **external etcd**, where the store has separate hosts. Stacking simplifies the host layout but couples failures: losing one host removes both kinds of capacity. External etcd reduces that particular coupling while adding infrastructure and operating work. [S2]

Place voting members against the declared failure model. Three voters distributed two in zone A and one in zone B cannot preserve quorum after losing A. Three voters spread one per zone avoid that particular concentration, but a shared network, entry point, storage problem or regional failure can still defeat the design.

Cross-domain consensus also has latency and bandwidth costs. Slow durable writes, CPU starvation and network delays can impair leadership and progress. More members and wider geography are tradeoffs, not free availability. The official etcd hardware and FAQ guidance explains these dependencies. [S4, S5]

For managed control planes, identify the provider's actual topology, operational guarantees, visibility and recovery ownership. More worker Nodes do not change an opaque provider control-plane contract.

## 5 · Lab: reason about failed capabilities without causing an outage

```bash
python3 scripts/verify-staff-lessons.py --section quorum
```

The exercise checks voter arithmetic and the 3+2 versus 2+2+1 partition cases. It does not start etcd or simulate Raft timing, disk durability, leadership or a real network partition. [Lab guide](labs/45-52-staff/index.html)

Complete the [design review worksheet](labs/45-52-staff/design-review.html): draw the API entry, API replicas, etcd voters, controller leadership, worker placement and `web` request path. For host, zone and network-partition cases, state which operations remain possible and what evidence would verify the answer.

When the dedicated course API is available, optional read-only context gathering is:

```bash
source labs/45-52-staff/env.sh
k get nodes -o wide
k -n kube-system get pods -o wide
```

These inventory commands are not a quorum test. A managed service might not expose its control-plane processes at all. The course's single-node kind setup also cannot demonstrate a multi-host HA guarantee.

## 6 · Tradeoffs, remaining problems and ownership

Replication addresses some process/host failures, but repeats logical mistakes. A reachable API can lack useful control capacity; healthy coordination can lack worker placement; available application replicas can share a failing dependency. [Backup and recovery](lessons/0046-backup-disaster-recovery.html), [failure domains](lessons/0048-failure-domain-design.html) and [SLOs](lessons/0051-slos.html) address different gaps.

At staff level, specify separate API-change, workload-recovery and user-operation expectations. Name who operates the entry point, etcd lifecycle and restore process. Define evidence for an actual state update and a bounded reconciliation test, alongside application outcome measurements, rather than relying on process counts.

## 7 · Predict before checking

1. Do four voters tolerate two failed voters?
2. Does losing the API endpoint instantly terminate every existing Pod?
3. Can an odd-sized cluster be partitioned with no communicating majority?
4. Does copying bad state to more members replace a recoverable backup?

<details>
<summary>Check your reasoning</summary>

1. No. Three votes are required; only one voter failure is tolerated.
2. No. Existing execution may continue, with dependency-specific limits.
3. Yes; five split 2+2+1 is an example.
4. No. Replication and historical recovery address different failure modes.

</details>

## Evidence and limits

On **28 November 2026**, the offline quorum model passed. The course API refused connections. No membership change, leadership failure, network partition or HA recovery drill was executed. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/) — API, store, scheduler, controllers and Node roles.
- **[S2]** [Kubeadm HA topologies](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/ha-topology/) — stacked versus external etcd and coupled failures.
- **[S3]** [Highly available kubeadm clusters](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/) — API entry and HA setup responsibilities.
- **[S4]** [Official etcd 3.6 FAQ](https://etcd.io/docs/v3.6/faq/) — voters, quorum, partitions, membership and latency tradeoffs.
- **[S5]** [etcd 3.6 hardware guidance](https://etcd.io/docs/v3.6/op-guide/hardware/) — disk, CPU, network and sizing considerations.

**Next:** [Backup/restore and disaster recovery](lessons/0046-backup-disaster-recovery.html) — recover useful state and service when replication is insufficient.


### Mechanism snapshots

1. **Configured etcd voters — Count configured voters:** N=5; majority=floor(5/2)+1=3. The denominator is configured voting membership, not only the number you can currently contact.
2. **Network partition — Partition into 3 and 2:** Only the communicating group of 3 has majority. This arithmetic model assumes healthy voting members and network communication; it is not a Raft simulation.
3. **API coordination — Lose coordinated progress:** Without majority, writes cannot progress normally. API endpoints, quorum and controller access are separate availability dependencies.
4. **Running workloads — Inspect the execution boundary:** Existing local processes may keep serving. Continued execution does not imply healthy scheduling, updates, failover or control-plane recovery.

[Open this lesson with interactive controls](lessons/0045-control-plane-resilience.html).


<a id="lesson-46"></a>

# 46 · Backup/restore and disaster recovery: prove recoverability

**Problem → a complete recovery set → measured service recovery** · About 50 minutes

[Previous: control-plane resilience](lessons/0045-control-plane-resilience.html) · [Learning journey](index.html) · [Next: upgrades and API compatibility](lessons/0047-upgrades-api-compatibility.html)

Canvas frame **46 · Backup and disaster recovery — prove recoverability**

## 1 · The problem: replication can faithfully preserve the wrong state

An operator deletes important application records, or a control-plane data store is lost beyond ordinary member recovery. Replicas may all contain the deletion. A Git repository can reconstruct some declarations but does not contain the current database or every bootstrap dependency.

**Backup and disaster recovery** provide protected recoverable state and a rehearsed path back to a useful service. Snapshot creation, integrity checks, logical recovery, application correctness and completion within a target are different milestones. [S1–S4]

**Analogy:** Keep protected historical records and rehearse reopening a shop after losing both its stock records and its operating equipment.

**Where it breaks:** A readable archive may omit the key needed to decrypt it, or the inventory and payment records may come from incompatible points in time.

**Web thread:** Restoring `web`'s Deployment object is insufficient if its volume, database, image or dependency access cannot be recovered.

## The visual model

![A recovery set includes API state, application data and rebuild inputs; separate RPO and RTO examples show data-loss interval and elapsed useful-service recovery.](diagrams/markdown/46-backup-disaster-recovery.png)

[Full-size diagram](diagrams/markdown/46-backup-disaster-recovery.png) · [Vector SVG](diagrams/46-backup-disaster-recovery.svg) · [Editable frame](diagrams/46-backup-disaster-recovery.excalidraw)

## 2 · Inventory what each copy contains

| Recovery item | What it can recover | What it does not automatically recover |
| --- | --- | --- |
| etcd snapshot | Kubernetes API state held in that store at the snapshot point | PVC filesystem contents, external databases, all host/bootstrap files |
| Application/database backup | The contents covered by that engine's recovery contract | Other stores' matching state or all external side effects |
| Source, charts and image artifacts | Rebuild inputs and intended configuration | Current durable business data |
| Configuration and required keys | Ability to bootstrap/decrypt/use other recovered state | A correct, consistent application by themselves |
| DNS, networking, provider/account dependencies | Access and routing needed for useful service | A universal guarantee that a new environment is ready |

etcd stores API objects, including volume declarations; a PV or PVC object is not the data stored on the corresponding backend. Kubernetes' etcd operating guide and storage model must be combined with the selected database/storage provider's own backup contract. [S1]

If encryption at rest is configured, the recovery set must include the appropriate configuration and key/KMS dependency. Keeping encrypted records without a recoverable decryption path does not establish recovery. Key protection and KMS recovery need system-specific implementation; [identity](lessons/0053-serviceaccounts-authentication.html) and [RBAC](lessons/0054-rbac.html) explain related access boundaries. The dependency belongs in this inventory now. [S3]

Cross-store recovery requires an application consistency design. For example, restoring order records from one time and payment records from another may violate a business invariant. A storage snapshot's technical consistency is not automatically a distributed business transaction boundary.

## 3 · Separate RPO from RTO

**Recovery point objective (RPO)** expresses tolerated data loss measured in time. **Recovery time objective (RTO)** expresses the tolerated time to restore the required service. They are objectives; observed recovery may miss them. [S4]

In the synthetic example, failure occurs at 08:00 and the latest usable recovery point is 07:40. The potential loss interval is twenty minutes, which misses a fifteen-minute RPO. A job labelled “successful at 07:55” does not fix that if its actual recoverable data point is older.

The example recovery stages are deliberately assumed to be sequential:

| Stage | Assumed minutes |
| --- | ---: |
| Detect and initiate recovery | 5 |
| Provision required infrastructure | 10 |
| Restore covered state | 7 |
| Start the application/dependencies | 8 |
| Validate useful behavior and accept recovery | 12 |
| **Total** | **42** |

That misses a thirty-minute RTO even though the restore stage takes only seven minutes. A real runbook can perform some work in parallel; measure its actual critical path and agreed start/finish boundaries. These numbers are a planning model, not stopwatch measurements from this workspace.

## 4 · etcd recovery has consumer and membership semantics

The official etcd 3.6 recovery guide distinguishes taking a snapshot with `etcdctl` from restoring with `etcdutl`. It describes snapshot integrity, creating new data directories and a new logical cluster with new member/cluster identities. Match the procedure to the actual etcd release and distribution. [S2]

Restoring an older etcd revision also affects clients with watches and informer caches. The guide recommends revision-bump handling for Kubernetes and explains `--bump-revision` with `--mark-compacted` to invalidate watch/cache assumptions. Restoring the bytes alone without the consumer recovery procedure can leave controllers with inconsistent assumptions. [S2]

Do not improvise a restore into a running data directory. Design an isolated rehearsal with a known snapshot, correct membership/bootstrap configuration and a clear relationship to any old members. Managed control-plane restore procedures and ownership may differ from self-managed kubeadm.

## 5 · Lab: a deliberately small public-file recovery exercise

```bash
python3 scripts/verify-staff-lessons.py --section recovery
```

The script writes public synthetic order/payment JSON into a temporary recovery location, checks its SHA-256, parses it, verifies referential/amount invariants and detects an altered-byte mismatch. It then checks the twenty-minute loss interval and forty-two-minute sequential recovery model.

This is **not** an etcd snapshot, PV restore, database recovery or disaster-recovery rehearsal. A hash demonstrates integrity against the expected bytes; the small application invariants demonstrate only those selected relationships. Neither establishes the completeness of a real recovery set.

Use the [recovery worksheet](labs/45-52-staff/recovery-plan.html) to specify actual coverage, usable point, consistency requirements, keys/dependencies, location, owner, restore steps and acceptance evidence. The [lab guide](labs/45-52-staff/index.html) keeps the public-file exercise separate from dangerous cluster operations.

## 6 · Tradeoffs and the decision a staff engineer owns

| Choice | Cost or remaining problem | Related mitigation |
| --- | --- | --- |
| More frequent protected copies | Storage, bandwidth and operating overhead | Choose frequency from RPO and actual recovery lag |
| Replication for availability | Logical errors can propagate | Historical protected recovery points |
| Separate environments/locations | Bootstrap and dependency complexity | Rehearse the complete recovery set |
| Aggressive RTO | More warm capacity and automation work | Prioritize the critical user operation and recovery path |
| Automated rebuild from Git | Data and external dependencies remain outside Git | Independent backup/restore and application validation |

At staff level, define recovery by the operation users need, not by a component's healthy status. Assign authority to choose a recovery point, accept data loss, coordinate external systems and declare useful service restored. A restore runbook without these decisions can be technically correct and operationally unusable.

## 7 · Predict before checking

1. Does an etcd snapshot include PVC filesystem bytes?
2. Does a matching hash prove all recovery dependencies are present?
3. Is a seven-minute restore sufficient evidence of a seven-minute RTO?
4. Can independent stores' successful restores still leave invalid business state?

<details>
<summary>Check your reasoning</summary>

1. No. API metadata and backend data have separate recovery contracts.
2. No. It checks expected bytes, not complete recovery coverage.
3. No. Include the agreed end-to-end recovery path.
4. Yes. Validate a consistent recovery point and application invariants.

</details>

## Evidence and limits

On **28 November 2026**, the public JSON round trip, tamper detection, selected invariants and planning arithmetic passed. Both illustrative objectives were missed by their model inputs. No live store, snapshot, volume or application recovery was performed. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Operating etcd for Kubernetes](https://kubernetes.io/docs/tasks/administer-cluster/configure-upgrade-etcd/) — etcd backup/restore responsibilities and cluster integration.
- **[S2]** [Official etcd 3.6 disaster recovery](https://etcd.io/docs/v3.6/op-guide/recovery/) — snapshot tools, integrity, new membership and revision/watch recovery.
- **[S3]** [Kubernetes encryption at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) — encryption configuration and key/provider dependencies.
- **[S4]** [Google Cloud disaster-recovery planning guide](https://docs.cloud.google.com/architecture/dr-scenarios-planning-guide) — RPO, RTO and recovery planning. These are general definitions here, not a claim that this course uses that provider.

**Next:** [Upgrades and API compatibility](lessons/0047-upgrades-api-compatibility.html) — evolve the platform without breaking its consumers.


### Mechanism snapshots

1. **Recovery inventory — List the recovery set:** API objects + application data + keys + dependencies. An etcd copy does not contain every database, persistent volume or external dependency.
2. **Backup point — Compare loss window:** Backup 20 minutes old; RPO target 15. Recovery point objective concerns acceptable loss, independently of restore speed.
3. **Restore sequence — Time the recovery path:** Detect + provision + restore + validate. Recovery time includes more than transferring backup files.
4. **Useful-service check — Prove a usable service:** Orders match payments; original request works. Checksum verification and public-file round trips are useful bounded checks, not proof of a real etcd or database restore.

[Open this lesson with interactive controls](lessons/0046-backup-disaster-recovery.html).


<a id="lesson-47"></a>

# 47 · Upgrades and API compatibility: manage change over time

**Problem → consumer compatibility → gated platform evolution** · About 45 minutes

[Previous: disaster recovery](lessons/0046-backup-disaster-recovery.html) · [Learning journey](index.html) · [Next: failure-domain design](lessons/0048-failure-domain-design.html)

Canvas frame **47 · Upgrades and APIs — manage compatibility over time**

## 1 · The problem: healthy on the old version does not mean compatible with the target

A `web` chart still renders a removed API version, or an operator calls an endpoint the target API server no longer serves. Separately, a Node component is upgraded before every API server it can reach supports that version. Normal application health before the upgrade does not expose either problem.

Safe upgrades treat component-version support, API availability, resource semantics, stored representation and workload behavior as related but distinct compatibility questions. The solution is an inventory of consumers and dependencies, migration before removal, target-version rehearsal and a version-specific operating runbook. [S1–S4]

**Analogy:** Replace a transport system while vehicles and stations temporarily use different generations of signalling.

**Where it breaks:** A vehicle fitting the track does not prove it understands every signal or can still operate after a schema change.

**Web thread:** The consumer set now includes kubectl, CI renderers, GitOps, controllers/operators, add-ons, workload API objects and infrastructure integrations.

## The visual model

![Component version skew and API semantic compatibility form separate gates; consumer inventory, target rehearsal and progressive verification guide the upgrade.](diagrams/markdown/47-upgrades-api-compatibility.png)

[Full-size diagram](diagrams/markdown/47-upgrades-api-compatibility.png) · [Vector SVG](diagrams/47-upgrades-api-compatibility.svg) · [Editable frame](diagrams/47-upgrades-api-compatibility.excalidraw)

## 2 · Read version skew as an intersection of constraints

The official policy consulted on **28 November 2026** describes modern Kubernetes component rules, while deployment tools/providers can impose tighter restrictions. It is not permission to run every combination allowed by one table entry. [S1]

| Component | Selected rule from the consulted policy |
| --- | --- |
| HA kube-apiserver replicas | Newest/oldest supported minor versions differ by at most one |
| Modern kubelet | Must not be newer than kube-apiserver; may be up to three minors older |
| Scheduler/controller-manager | Must not be newer than API servers they reach; normally match, with up to one older minor for live upgrade |
| kubectl | Within one minor older or newer than kube-apiserver |

If a load balancer can route to API servers at **1.36 and 1.37**, a kubelet at **1.37** is too new for the 1.36 server. Applying the selected kubelet rule to *both* servers leaves 1.34–1.36. That does not imply each of those versions is recommended by your distribution, supported by every add-on, or an acceptable steady-state maintenance policy.

Kubeadm's documented sequence upgrades control-plane and Node components in stages, with its own prerequisites and restrictions; skipping minor versions is not supported by that kubeadm procedure. Follow the actual version/provider guide rather than extrapolating from this small example. [S4]

## 3 · API migration changes behavior, not only a string

A version can be deprecated while still served, then removed in a later release. Declared API version, served endpoint, stored representation and clients' request behavior are different facts. Review the target release's deprecation guide and any custom API's conversion/storage procedure. [S2, S3]

The historical PDB example is particularly instructive:

| Version | Empty `spec.selector: {}` behavior |
| --- | --- |
| policy/v1beta1 | Selects no Pods |
| policy/v1 | Selects all Pods in the namespace |

The beta PDB API stopped being served in **1.25**. Blindly replacing its version string can therefore change which workload a budget protects. The [reviewed example](labs/45-52-staff/migrated-pdb.example.yaml) uses an explicit selector instead. [S2]

The `networking.k8s.io/v1beta1` Ingress endpoint stopped being served in **1.22**, and migration also changes resource structure and required fields. A scanner flag is a starting point for migration, not an automatic semantic conversion. [S2]

## 4 · Build an inventory that includes active consumers

Inspect source manifests **and rendered output**, especially charts with conditional version branches. Inventory operators, CNI/CSI, admission integrations, metrics providers, cluster add-ons and running API clients. Repository scanning alone cannot reveal every endpoint a long-running binary calls.

Use available audit/usage evidence, release notes and supported matrices to connect those consumers to target APIs. Absence of a string in YAML does not establish absence of deprecated API calls. Custom resources also need a version/conversion/storage review; [lesson 57](lessons/0057-crds.html) develops that custom API lifecycle. [S1–S4]

A useful rehearsal includes:

1. Migrating known consumers before removal.
2. Validating target admission and semantic behavior with representative rendered resources.
3. Following the supported upgrade order and observing the temporary skew.
4. Checking scheduling, storage, networking, reconciliation and `web`'s real operation.
5. Demonstrating the applicable recovery path rather than assuming a binary downgrade reverses all state.

The distribution/provider controls whether downgrade or control-plane rollback is supported. API/data migration and external side effects can have separate recovery constraints.

## 5 · Lab: a small catalogue and a skew calculation

```bash
python3 scripts/verify-staff-lessons.py --section upgrades
```

The exercise reads two explicitly historical, nondeployable fixtures and flags their removed PDB and Ingress endpoints for a hypothetical 1.37 target. It checks the selected mixed-API-server kubelet calculation and requires an explicit modern PDB selector.

The catalogue contains only three known API/kind pairs. A clean result means **no finding in that catalogue**, not “all resources and active clients are compatible.” No target API server performs admission, and no kubeadm or managed-cluster upgrade runs.

Read [legacy input](labs/45-52-staff/legacy-apis.example.yaml) and [the modern PDB example](labs/45-52-staff/migrated-pdb.example.yaml). Explain why the old empty selector cannot be migrated mechanically. Then use the [design worksheet](labs/45-52-staff/design-review.html) to name additional consumers the offline catalogue cannot see.

## 6 · Tradeoffs and staff-level decisions

| Choice | Cost or gap | Related approach |
| --- | --- | --- |
| Delay upgrades | Accumulates migration work and support exposure | A maintained upgrade cadence and dependency inventory |
| Keep long mixed-version overlap | More compatibility combinations and operating ambiguity | Supported staged runbook and bounded transition |
| Scan manifests | Misses some active clients and behavioral changes | Runtime usage evidence and target rehearsal |
| Automate upgrades | Can repeatedly execute a flawed plan | Explicit gates and recovery acceptance criteria |
| Restore old platform state | May not reverse data/application changes | A tested recovery set and compatibility boundary |

At staff level, make compatibility an owned platform contract. Assign the platform/provider version sequence, application API migration, add-on support and evidence collection to named owners. A change window without these responsibilities can stall on a consumer nobody knew existed.

## 7 · Predict before checking

1. Can a kubelet at 1.37 safely reach a mixed 1.36/1.37 API pool under this policy?
2. Does replacing policy/v1beta1 with policy/v1 preserve an empty PDB selector's meaning?
3. Does a clean source scan prove all active clients are compatible?
4. Is restoring an older binary guaranteed to reverse a platform/data migration?

<details>
<summary>Check your reasoning</summary>

1. No; it would be newer than the 1.36 server.
2. No; review the semantic difference and use explicit intent.
3. No. Inventory and test active consumers too.
4. No. Follow the supported recovery contract for the actual distribution and state.

</details>

## Evidence and limits

The small catalogue found both historical inputs, and the selected skew/selector checks passed offline on **28 November 2026**. No live usage inventory, API conversion, target admission, component upgrade or recovery was tested. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Version skew policy](https://kubernetes.io/releases/version-skew-policy/) — component and mixed-API-server constraints; recheck for the target release.
- **[S2]** [Deprecated API migration guide](https://kubernetes.io/docs/reference/using-api/deprecation-guide/) — removed endpoints and semantic/structural changes.
- **[S3]** [API deprecation policy](https://kubernetes.io/docs/reference/deprecation-policy/) — version lifecycle and compatibility commitments.
- **[S4]** [Kubeadm upgrade](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/) — prerequisites, sequencing and supported operation.

**Next:** [Failure-domain design](lessons/0048-failure-domain-design.html) — make redundant copies survive the failures you actually intend to tolerate.


### Mechanism snapshots

1. **Consumer inventory — Find all consumers:** Manifests, clients, webhooks, controllers. A source grep does not discover every active API consumer or stored object.
2. **API semantics — Migrate behavior:** policy/v1 PDB selector semantics reviewed. Changing only an apiVersion string can preserve a semantic bug.
3. **Version skew — Intersect supported versions:** Every API server constrains kubelet compatibility. Mixed control-plane versions can narrow allowed component versions; verify the actual release policy.
4. **Upgrade rehearsal — Rehearse and observe:** Admission + runtime + rollback/roll-forward evidence. Offline parsing does not prove upgrade compatibility or successful application operation.

[Open this lesson with interactive controls](lessons/0047-upgrades-api-compatibility.html).


<a id="lesson-48"></a>

# 48 · Failure-domain design: separate correlated failures

**Problem → independent placement → useful surviving capacity** · About 40 minutes

[Previous: upgrades and API compatibility](lessons/0047-upgrades-api-compatibility.html) · [Learning journey](index.html) · [Next: multi-tenancy](lessons/0049-multi-tenancy.html)

Canvas frame **48 · Failure domains — separate correlated failures**

## 1 · The problem: three copies can fail together

`web` has three healthy replicas, but all run in one zone. A zone outage removes all three. Alternatively, the Pods span zones while every instance needs a database or volume available only in the lost zone. Replica count measures copies; it does not establish independence or useful service after a correlated failure. [S1]

Earlier lessons supplied topology labels, affinity and spread. Staff-level design starts a step earlier: **which event must this service survive, at what degraded capacity, and with what data guarantee?** Only then can you choose placement, reserve capacity and dependency topology.

**Analogy:** Keep emergency supplies in different buildings.

**Where it breaks:** Separate addresses help little if every building shares the same flooded road or power source. Kubernetes topology labels describe placement domains; they do not certify physical independence.

**Web thread:** Follow the entire operation: user → entry point → `web` → data service, with DNS, identity and platform coordination as dependencies where needed.

## The visual model

![Six web replicas across three zones; after losing one zone aggregate capacity survives, but hard spread and storage restrictions can still prevent replacement.](diagrams/markdown/48-failure-domain-design.png)

[Full-size diagram](diagrams/markdown/48-failure-domain-design.png) · [Vector SVG](diagrams/48-failure-domain-design.svg) · [Editable frame](diagrams/48-failure-domain-design.excalidraw)

## 2 · Architecture fit: overlay failure boundaries on the existing map

A failure domain is a set of resources that can become unavailable together under a chosen event. Host, rack, zone and region are useful candidates. A shared DNS service, network path, configuration error or deployment can create correlated failure beyond those physical boundaries.

Kubernetes uses labels such as `topology.kubernetes.io/zone` and `kubernetes.io/hostname` to express placement relationships. Scheduling constraints act on available, eligible topology; the cloud, network and storage implementations supply the real infrastructure behavior. [S1, S2]

| Layer | Question to answer |
| --- | --- |
| Control plane and etcd | Does a communicating voting majority survive, and can clients reach a healthy API endpoint? |
| Worker capacity | Can surviving Nodes host the required requests under all relevant constraints? |
| Application | Are replicas independent enough, and can they serve degraded demand? |
| Storage/data | Are the required data and consistency guarantees available in surviving domains? |
| Traffic/dependencies | Can users reach the application and can it reach each required dependency? |

This is the architecture from [45](lessons/0045-control-plane-resilience.html), now evaluated under an explicit event. A control plane spread across zones does not automatically spread application data.

## 3 · Mechanism: count eligible capacity, then test placement

The exercise has three zones, each with **four usable workload slots and two running `web` replicas**. Desired replicas are six. Losing zone A leaves four running replicas and eight total slots across B and C.

Eight slots can hold six replicas in aggregate. Replacement still depends on individual Node fit, labels, taints, placement policy, storage and any shared dependency. A slot here is a teaching simplification for an already compatible resource bundle, not a scheduler primitive.

Now choose this hard topology-spread policy: `maxSkew: 1`, `minDomains: 3`, `whenUnsatisfiable: DoNotSchedule`. Assume only B and C remain eligible domains and each has two matching Pods. With fewer eligible domains than `minDomains`, the global minimum used for skew becomes **zero**. Adding a Pod to B produces `3 - 0 = 3`, exceeding the permitted skew of one. Placement is blocked in this case despite spare aggregate capacity. [S2]

This is why “spread across three zones” needs an explicit degraded-mode decision. Prefer a soft rule when accepting skew is the intended failure behavior, or design a reviewed policy transition. Neither option guarantees placement: the remaining scheduler filters still apply. `minDomains` is used with `DoNotSchedule`; it is not an instruction to manufacture another zone.

## 4 · Data topology and maintenance policies have different jobs

A storage backend may restrict a volume to particular topology. `WaitForFirstConsumer` lets supported provisioning/binding account for Pod scheduling constraints, but it does not turn a zone-bound disk into cross-zone replicated data. Choose storage replication and recovery according to the application's consistency and recovery needs. [S3]

A PDB governs covered voluntary evictions; it cannot stop a zone outage. Likewise, a running replica outside the failed zone is useful only if it can obtain the data and dependencies needed for its operation. Revisit [storage](lessons/0025-persistent-storage.html), [disruption budgets](lessons/0033-disruption-budgets.html) and [disaster recovery](lessons/0046-backup-disaster-recovery.html) together.

## 5 · Lab: find the gap between arithmetic and recovery

```bash
python3 scripts/verify-staff-lessons.py --section failure_domains
```

Read the [spread fragment](labs/45-52-staff/spread.example.yaml). The model checks eight surviving slots against six desired replicas and reproduces the selected hard-spread skew calculation. It does not implement scheduler eligibility, evict Pods, attach volumes or induce a zone outage.

In the [design worksheet](labs/45-52-staff/design-review.html), draw one line around each shared dependency. For a declared zone failure, mark every lost capability before counting replacement Pods. Record both immediate surviving throughput and eventual recovery capacity; they can differ substantially.

## 6 · Tradeoffs and staff-level decisions

| Decision | Tradeoff | Related mitigation |
| --- | --- | --- |
| Hard cross-zone placement | Protects distribution but can block degraded replacement | Explicit degraded-mode policy and rehearsal |
| Soft spread | Allows more placement but weaker distribution | Verify actual placement and monitor concentration |
| Cross-zone data replication | Extra latency, traffic cost and consistency choices | Match the data system's guarantees to the operation |
| Reserve capacity | Recurring cost | Size against an explicit failure and change scenario |
| Multiple clusters/regions | More fleet and data coordination work | Use when the required boundary justifies the complexity |

At staff level, document the failure assumption, surviving user capacity, transition behavior and owner of any policy change. “Multi-zone” alone is too vague to review.

## 7 · Predict before checking

1. Do three replicas in one zone establish zone resilience?
2. Do eight surviving slots prove all six desired replicas can run?
3. In the selected two-eligible-domain example, what skew does the next placement produce?
4. Does topology-aware volume provisioning supply a data-replication protocol?

<details>
<summary>Check your reasoning</summary>

1. No; their placement shares that failure domain.
2. No; placement and dependency constraints can still block them.
3. Three: target count three minus global minimum zero.
4. No. Provisioning topology and replicated application data are separate mechanisms.

</details>

## Evidence and limits

The capacity and selected skew checks passed offline on **28 November 2026**. No actual zone failure, scheduler decision, storage attachment or useful-request recovery was tested. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Running in multiple zones](https://kubernetes.io/docs/setup/best-practices/multiple-zones/) — control plane, Nodes, networking and storage considerations.
- **[S2]** [Pod topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) — eligibility, skew, hard/soft behavior and `minDomains`.
- **[S3]** [StorageClasses](https://kubernetes.io/docs/concepts/storage/storage-classes/) — binding mode and allowed topology.

**Next:** [Multi-tenancy](lessons/0049-multi-tenancy.html) — decide which boundaries teams or customers need when infrastructure is shared.


### Mechanism snapshots

1. **Failure domains — Name correlated failures:** Zone east can fail as one event. Replicas count instances; domains identify shared failure boundaries.
2. **Placement — Inspect actual placement:** Two replicas east; one west. A spread intention needs labels, eligible capacity and observed placement.
3. **Surviving resources — Remove a whole domain:** Only one west replica survives. Check usable resource headroom and required rollout/recovery capacity in surviving domains.
4. **Dependencies — Follow the full dependency graph:** Database or storage may still be east-only. Application spread alone does not establish end-to-end resilience.

[Open this lesson with interactive controls](lessons/0048-failure-domain-design.html).


<a id="lesson-49"></a>

# 49 · Multi-tenancy: choose the sharing boundary

**Problem → explicit tenant contract → composed boundaries** · About 40 minutes

[Previous: failure-domain design](lessons/0048-failure-domain-design.html) · [Learning journey](index.html) · [Next: capacity and cost](lessons/0050-capacity-cost.html)

Canvas frame **49 · Multi-tenancy — choose the sharing boundary**

## 1 · The problem: sharing efficiency also shares failure paths

Several teams want to run `web` services on one platform. Sharing can improve utilization and reduce duplicated operations. But one team may exhaust resource budgets, flood the API, change cluster-wide behavior, or depend on an upgrade cadence that another team cannot accept. Different customers can also require different trust and recovery boundaries. [S1]

The existing namespace lesson gave names a scope. Multi-tenancy asks a broader question: **which capabilities, contention and failures are tenants allowed to share?** The answer determines the combination of resource scope, access controls, network/runtime isolation, budgets and infrastructure separation.

**Analogy:** Tenants share an apartment building but have separate apartments and usage agreements.

**Where it breaks:** An apartment number does not install locks, meter every shared utility or isolate the building's water supply. A namespace name likewise supplies neither a complete trust boundary nor guaranteed worker capacity.

**Web thread:** Compare tenant A's `web` with tenant B's workloads across the API, worker Nodes, networking, storage, telemetry and support path.

## The visual model

![Namespaces, virtual control planes and separate clusters offer different sharing boundaries; a CPU quota bounds admission accounting but does not reserve physical capacity.](diagrams/markdown/49-multi-tenancy.png)

[Full-size diagram](diagrams/markdown/49-multi-tenancy.png) · [Vector SVG](diagrams/49-multi-tenancy.svg) · [Editable frame](diagrams/49-multi-tenancy.excalidraw)

## 2 · Architecture fit: define a tenant before choosing an object

A tenant might be an internal team, a customer, an environment or a group of workloads with a common operating contract. Kubernetes does not supply a universal tenant object whose creation resolves every boundary. The official multi-tenancy guide discusses different sharing and isolation models. [S1]

Write down trust level, permitted API scope, data separation, contention tolerance, upgrade policy, recovery objectives and accountable owners. Two friendly teams sharing a release cadence present a different problem from mutually untrusted customers needing independent lifecycle control.

Continue with [ServiceAccounts/authentication](lessons/0053-serviceaccounts-authentication.html), [RBAC](lessons/0054-rbac.html), [Pod security](lessons/0055-pod-security.html) and [admission](lessons/0056-admission-policy.html) for the relevant mechanisms. Here they remain requirements of the chosen design. Naming a control does not establish that it has been implemented or verified.

## 3 · Mechanism: choose the boundary at each layer

| Approach | What it separates | What remains to review |
| --- | --- | --- |
| Namespaces in a shared cluster | Scope for namespaced objects and policy attachment | Cluster-scoped resources, API contention, worker/runtime and dependency sharing |
| Virtual control planes | Tenant-facing control-plane/API state to the extent the implementation supports | Host-cluster integration, shared workers, network/storage and runtime isolation |
| Separate clusters | Kubernetes control-plane and cluster lifecycle boundaries | Shared provider accounts, network/data services, fleet tooling and operational ownership |

A virtual control plane does not by itself isolate the underlying worker execution. Dedicated Nodes can reduce some workload contention but do not create an independent shared API server. Separate clusters reduce some shared failure paths while increasing fleet overhead; external dependencies can still correlate their failures. Review the actual implementation and threat/failure model. [S1]

For a shared cluster, assemble controls according to their jobs: resource scope, authorized actions, allowed traffic, execution isolation, quota admission and default budgets. A quota does not substitute for access or network policy, and an access rule does not reserve CPU.

## 4 · Quota is admission accounting, not a physical reservation

A ResourceQuota limits aggregate use of specified resources within a namespace. The [example](labs/45-52-staff/tenant-budget.example.yaml) includes CPU/memory request budgets, a Pod count and a PVC count. A LimitRange supplies container defaults in this example; it can also define constraints. Their effects apply at admission according to their configured rules. [S2, S3]

For the CPU-only exercise, tenant A has a **2000m request quota**, and each new Pod requests **400m**. Five admissions consume the entire CPU request budget. A sixth would exceed it in the model.

That budget does not make 2000m of otherwise occupied worker capacity available. A quota-compliant Pod can remain Pending. Runtime use can also differ from requests, and a CPU request quota does not cap every storage, network or provider cost. Other quota dimensions may reject a real request earlier than this simplified calculation. [S2]

Defaults matter: an omitted request may receive a LimitRange default before accounting. Review the final admitted resource requirements instead of assuming the source YAML is the complete budget.

## 5 · Lab: separate budget checks from isolation claims

```bash
python3 scripts/verify-staff-lessons.py --section tenancy
```

The script reads the quota/default fixture, then checks five accepted 400m accounting steps and a rejected sixth against 2000m. It does not run API admission, create tenant namespaces, install access rules or test tenant isolation.

Use the [design worksheet](labs/45-52-staff/design-review.html) to choose a tenant and one sharing model. Name an owner for every shared failure path, then ask which requirement forces stronger separation. Avoid starting with “one namespace per tenant” before defining what a tenant needs.

## 6 · Tradeoffs and staff-level decisions

| Choice | Cost or limitation | Related mitigation |
| --- | --- | --- |
| Share control plane and workers | Contention and larger shared failure scope | Budgets, isolation controls, measured saturation and stronger boundaries where needed |
| Tight quota | Can block legitimate recovery or rollout surge | Include change/failure headroom and a clear adjustment process |
| Dedicated Nodes | Extra idle cost; shared control plane remains | Separate control-plane lifecycle when that is the requirement |
| Separate clusters | Fleet operations, duplicated capacity and policy drift | Standardized lifecycle and explicitly owned shared services |
| Central platform operation | Shared failures need cross-team response | Primary responders and tested escalation paths |

The staff-level deliverable is an explicit contract with evidence. Include what tenants can change, the recovery blast radius, resource fairness, lifecycle ownership and which guarantees are outside the platform's control.

## 7 · Predict before checking

1. Does creating `tenant-a` establish complete isolation?
2. Can the sixth 400m request fit the example CPU quota?
3. If quota allows a Pod, is worker capacity guaranteed?
4. Do virtual control planes automatically isolate worker runtimes?

<details>
<summary>Check your reasoning</summary>

1. No. Scope, access, execution and dependency boundaries need separate controls.
2. No; the five earlier requests already account for 2000m.
3. No. Scheduling feasibility is a separate question.
4. No. Inspect their worker and host-cluster integration model.

</details>

## Evidence and limits

The CPU accounting and fixture checks passed offline on **28 November 2026**. No real quota admission, access policy, network/runtime isolation or hostile-tenant experiment was performed. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Multi-tenancy](https://kubernetes.io/docs/concepts/security/multi-tenancy/) — sharing models and control-plane/data-plane isolation considerations.
- **[S2]** [Resource quotas](https://kubernetes.io/docs/concepts/policy/resource-quotas/) — namespaced accounting, resource dimensions and limitations.
- **[S3]** [LimitRange](https://kubernetes.io/docs/concepts/policy/limit-range/) — defaults and resource constraints.

**Next:** [Capacity and cost](lessons/0050-capacity-cost.html) — price a feasible operating policy, including change and failure headroom.


### Mechanism snapshots

1. **Tenant contract — Define a tenant:** Team A and B have different trust requirements. Identity, data sensitivity and allowed execution determine the sharing model.
2. **Namespace API — Limit admission budgets:** Quota and LimitRange constrain requests. Quota is accounting at admission; it does not reserve physical Node resources.
3. **Runtime/network boundary — Choose isolation controls:** RBAC + policy + runtime/Node boundaries. No single Namespace, policy or quota object solves every isolation dimension.
4. **Shared control plane — Account for shared fate:** API limits and shared add-ons can still couple tenants. Stronger separation costs more capacity and operational ownership; separate clusters can be justified.

[Open this lesson with interactive controls](lessons/0049-multi-tenancy.html).


<a id="lesson-50"></a>

# 50 · Capacity and cost: budget useful headroom

**Problem → feasible placement → priced operating policy** · About 45 minutes

[Previous: multi-tenancy](lessons/0049-multi-tenancy.html) · [Learning journey](index.html) · [Next: SLOs](lessons/0051-slos.html)

Canvas frame **50 · Capacity and cost — budget useful headroom**

## 1 · The problem: cheap normal operation can make recovery impossible

Six `web` Pods fit on two Nodes, so the fleet looks efficient. A Node fails during a rollout. Replacement Pods remain Pending while new machine capacity is delayed or unavailable. The cheapest normal-state fleet did not include the failure and change behavior the service needed. [S1, S2]

Earlier lessons explained requests and autoscaling. Capacity planning combines them with measured demand, resource shape, placement, overhead and a declared failure scenario. Cost analysis then prices that operating policy and explains who receives its costs.

**Analogy:** Plan seats for a transport service, including maintenance and a vehicle breakdown.

**Where it breaks:** Kubernetes Pods need several resource dimensions at once, may require particular locations or storage, and are not freely divisible between Nodes. Total fleet CPU resembles total seats only as a rough lower bound.

**Web thread:** Start with required useful `web` throughput and latency, translate that into measured replica/resource demand, then test whether the platform can supply it under change and failure.

## The visual model

![Base, surge and failure capacity differ; per-Node fragmentation can exceed aggregate lower bounds, and synthetic asset costs differ from workload cost allocation.](diagrams/markdown/50-capacity-cost.png)

[Full-size diagram](diagrams/markdown/50-capacity-cost.png) · [Vector SVG](diagrams/50-capacity-cost.svg) · [Editable frame](diagrams/50-capacity-cost.excalidraw)

## 2 · Architecture fit: demand becomes constrained machine supply

The scheduler places Pods using declared requirements and constraints. Runtime usage is a different measurement. Node autoscaling can react to demand and consolidate supply, but depends on implementation, feasible machine types, quotas, availability and timing. It cannot promise instant recovery capacity. [S1, S2]

Use Node allocatable resources as a starting point, then account for already scheduled system workloads and agents without subtracting the same reservation twice. Include Pod/IP limits, devices, storage attachment limits and topology where relevant. API/control-plane capacity also matters at fleet scale: many tiny objects, clients and watches can create pressure that a CPU-only worker calculation misses. [S3]

## 3 · Mechanism: compute placement under several operating states

The deliberately small model gives each Node **3700m CPU and 7680 MiB** usable by this workload after a modeled agent allowance. Each Pod requests **1000m and 2048 MiB**. Three Pods fit a Node; a fourth exceeds the CPU budget.

| Scenario | Minimum Nodes under these assumptions |
| --- | ---: |
| Six ordinary Pods | 2 |
| Six Pods plus one surge Pod | 3 |
| Initial fleet that can lose one Node and still fit six Pods | 3 |
| Initial fleet that can lose one Node and still fit seven Pods | 4 |

These are packing results for identical usable Nodes and these resource requests. They do not establish useful throughput, topology resilience, time to reschedule or immediate availability while replacement starts. A real rollout may have additional terminating Pods consuming resources, and the actual failure policy may require more reserve.

Now change the shape: three Pods each need **1600m** and a Node has **3000m** usable CPU. Aggregate demand is 4800m, suggesting a lower bound of two Nodes. But two such Pods need 3200m, so each Node can hold only one. You need **three Nodes**. This fragmentation is why “free CPU across the cluster” is not a placement guarantee.

Requests should be informed by usage and service behavior. Inflated requests can waste placement capacity; underestimated requests can hide runtime contention. A lower declared request is not evidence that the application needs less CPU or memory. [S1]

## 4 · Cost: distinguish the invoice from its allocation

The official OpenCost specification separates asset costs, workload costs, and treatment of idle/shared costs. CPU/memory workload allocation accounting generally uses the greater of request and usage; it is not a universal rule that providers bill each Pod solely by its requests. Provider billing and a chosen internal allocation policy answer different questions. [S4]

This course uses an invented monthly example:

```text
3 Nodes × 0.25 currency units/hour × 730 hours = 547.50
Other/shared costs                              120.00
Illustrative total                              667.50
```

The hours and rates are assumptions, not a provider quote. Real analysis needs its pricing basis, period, discounts, storage, network, control-plane and other relevant charges. Define how shared overhead and intentional reserve are assigned to avoid misleading comparisons.

A useful decision metric can be cost per successful business operation, provided its numerator and denominator cover the same period and scope. Cost per requested CPU alone does not reveal the quality or useful output of the service.

## 5 · Lab: identify headroom and fragmentation

```bash
python3 scripts/verify-staff-lessons.py --section capacity_cost
```

The script exhaustively packs these tiny CPU/memory inputs and checks the synthetic cost calculation. It is not a scheduler simulator or billing integration. It excludes affinity, storage, time-varying workload behavior and provider provisioning delay.

In the [design worksheet](labs/45-52-staff/design-review.html), record normal, rollout, one-Node-loss and combined scenarios. Explain whether reserve must already exist or may be provisioned within the recovery objective. Then choose a cost denominator that represents useful service.

## 6 · Tradeoffs and staff-level decisions

| Approach | Tradeoff | Related mitigation |
| --- | --- | --- |
| Keep spare capacity | Recurring cost | Size it against explicit failure and startup objectives |
| Depend on autoscaling | Provisioning delay and supply constraints | Measured recovery path and minimum ready capacity |
| Consolidate aggressively | More disruption and concentrated risk | Respect workload constraints, SLOs and change budgets |
| Lower requests | Easier placement can conceal contention | Usage distributions and load/service verification |
| Attribute all idle as waste | Can misclassify deliberate reserve | Explain reserve ownership and allocation policy |

At staff level, present a priced guarantee: assumptions, feasible placement, required headroom, time to usable service, cost attribution and the evidence that supports each claim. Kubernetes maximum-scale guidance is context for design, not a performance promise for your particular workload. [S3]

## 7 · Predict before checking

1. Why do six model Pods fit two Nodes but seven need three?
2. How many initial Nodes support seven model Pods after losing one?
3. Can aggregate CPU suggest two Nodes while actual fit needs three?
4. Does a tenant CPU quota cap every provider charge?

<details>
<summary>Check your reasoning</summary>

1. Only three Pods fit each Node's usable CPU budget.
2. Four initial Nodes; three must remain available.
3. Yes: the 1600m-on-3000m fragmentation example does exactly that.
4. No. Quota admission and provider billing cover different dimensions.

</details>

## Evidence and limits

The small packing cases and 667.50 calculation passed offline on **28 November 2026**. No real usage, load capacity, provider bill, autoscaler timing or savings were measured. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Resource management for Pods and containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) — requests, limits and scheduling/runtime behavior.
- **[S2]** [Node autoscaling](https://kubernetes.io/docs/concepts/cluster-administration/node-autoscaling/) — supply, consolidation and constraints.
- **[S3]** [Considerations for large clusters](https://kubernetes.io/docs/setup/best-practices/cluster-large/) — worker/control-plane scale considerations.
- **[S4]** [OpenCost specification](https://opencost.io/docs/specification/) — the project's official cost model and allocation vocabulary.

**Next:** [SLOs](lessons/0051-slos.html) — state the useful outcome that capacity and release decisions should protect.


### Mechanism snapshots

1. **Demand and requests — Measure required service:** Four Pods, each requesting 600m. Useful capacity depends on requests, observed behavior and placement constraints.
2. **Feasible packing — Pack on machines:** 2-CPU Node fits three such Pods before other costs. Do not divide total CPU blindly; per-Node shape and system/DaemonSet budgets matter.
3. **Headroom — Reserve change and failure room:** Need spare capacity for surge or a lost Node. The cheapest normal-state arrangement may block recovery or safe upgrades.
4. **Cost allocation — Separate invoice from allocation:** Shared overhead assigned by declared policy. Allocated tenant cost is a model, while provider billing includes actual resource and pricing details.

[Open this lesson with interactive controls](lessons/0050-capacity-cost.html).


<a id="lesson-51"></a>

# 51 · SLOs: turn user outcomes into an operating budget

**Problem → measured user outcome → reliability decisions** · About 45 minutes

[Previous: capacity and cost](lessons/0050-capacity-cost.html) · [Learning journey](index.html) · [Next: platform interfaces and ownership](lessons/0052-platform-interfaces-ownership.html)

Canvas frame **51 · SLOs — turn user outcomes into an operating budget**

## 1 · The problem: healthy Pods can still disappoint users

All `web` replicas are Ready and CPU looks normal, yet customers cannot complete their operation. A dependency returns errors or responses miss the useful latency threshold. Infrastructure signals help diagnose this, but they do not directly define whether the service fulfilled the user's need.

A **service level indicator (SLI)** measures a chosen service outcome. A **service level objective (SLO)** sets a target over a defined window. Its **error budget** expresses the tolerated fraction or count of bad outcomes. These give teams a shared basis for release, capacity and recovery decisions. [S1]

**Analogy:** Judge a delivery service by orders delivered correctly and on time.

**Where it breaks:** The percentage means little until you define which orders count, what “on time” means and where the observation occurs. A Kubernetes readiness probe is not automatically the user's SLI.

**Web thread:** Pick one user operation, then measure at a boundary that can observe its success. Use internal metrics to explain failures and support early detection, while keeping the user objective explicit.

## The visual model

![One million eligible requests with a 99.9 percent target allow 1000 bad events; a healthy monthly ratio can coexist with high current error-budget burn.](diagrams/markdown/51-slos.png)

[Full-size diagram](diagrams/markdown/51-slos.png) · [Vector SVG](diagrams/51-slos.svg) · [Editable frame](diagrams/51-slos.excalidraw)

## 2 · Architecture fit: from an operation to a decision

Trace user → external entry → Service/backend → `web` → required data/dependencies. Place measurement where the chosen outcome is visible. A server-only counter can miss failures before the server; a synthetic probe samples only its chosen journeys. State those coverage limits. [S1]

Kubernetes does not install your organization's SLO policy by creating a Deployment. The telemetry, evaluation, notification and operating decision paths from [metrics and alerts](lessons/0035-metrics-alerts.html) need implementations and owners.

Define the SLI before selecting a target:

| Contract field | Example question |
| --- | --- |
| Operation and population | Which production `web` requests are eligible? |
| Good event | Must the request succeed, finish below a latency threshold, or satisfy both? |
| Measurement boundary | Does it observe what the user experienced? |
| Exclusions and retries | Which exclusions are justified, and do retries hide failed attempts? |
| Window and aggregation | Rolling 30 days? Per region or user cohort as well as globally? |
| Missing/low-volume data | What means unknown, and what independent signal detects telemetry loss? |
| Owner and action | Who responds, changes rollout policy and accepts an exception? |

For this lesson's arithmetic, eligible and bad counts are predefined synthetic inputs. They do not implement this measurement contract.

## 3 · Mechanism: compute budget in the SLI's own units

For a request-based success objective:

```text
SLI                 = good events / eligible events
allowed bad fraction = 1 - target
allowed bad events   = eligible events × allowed bad fraction
remaining budget     = allowed bad events - observed bad events
```

With **1,000,000 eligible requests**, **400 bad**, a **99.9% target** and a **30-day window**:

- Good events: 999,600; measured SLI: **99.96%**.
- Allowed bad events: **1000**.
- Remaining request error budget: **600**.

These are request counts. They cannot automatically be converted to downtime minutes: traffic varies, partial failures differ from total outages, and time-based SLIs use a different denominator. A rolling window also changes as older events leave it; its remaining budget is not a fixed prepaid balance. [S1]

Latency may require a separate SLI, for example the fraction of eligible operations below a chosen threshold. A success percentage alone does not establish acceptable latency or correctness.

## 4 · Detect rapid consumption before the whole window fails

Burn rate compares the current bad-event fraction with the fraction the objective allows:

```text
burn = observed bad fraction / allowed bad fraction
```

The current synthetic windows contain:

| Window | Bad / eligible | Bad fraction | Burn for a 99.9% target |
| --- | ---: | ---: | ---: |
| 1 hour | 200 / 10,000 | 2% | 20× |
| 5 minutes | 50 / 2,000 | 2.5% | 25× |

The five-minute events are a subset of the hour; that hour is a subset of the 30-day population. The monthly SLI can still be 99.96% while current burn is high.

The official SRE guidance uses multiple windows to balance detection, noise and reset behavior. This exercise chooses a **14.4× threshold in both the one-hour and five-minute windows**. Both values exceed it, so the model's gate fires. That is an illustrative policy informed by the official examples, not a universal default or an installed alert. [S2]

A burn value is a normalized error-rate comparison, not a forecast that traffic volume will remain constant. With no eligible events, this model returns **unknown** rather than 100% success. Real low-volume services may need additional strategies; telemetry absence needs a deliberate policy. [S2]

## 5 · Lab: predict the operating signal

```bash
python3 scripts/verify-staff-lessons.py --section slos
```

The script checks the SLI, request budget, both burn windows, the illustrative gate and the no-events result. It does not scrape a workload, evaluate production alert rules or deliver a page.

Use the [design worksheet](labs/45-52-staff/design-review.html) to define one `web` journey. Decide what happens at rapid burn: who investigates, whether promotion pauses, what recovery path is available and who can approve an exception. Explain which independent evidence verifies that a responder receives an actionable notification.

## 6 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related mitigation |
| --- | --- | --- |
| Higher reliability target | More engineering, capacity and operating cost | Choose from user needs and dependency capability |
| Global aggregate SLI | Can hide one region or cohort's failures | Relevant segmented indicators and explicit objectives |
| Very short alert window | Faster detection but more noise | Suitable long/short windows and low-traffic treatment |
| Exclude hard-to-measure failures | Makes the ratio look healthier | Document coverage and improve measurement |
| Configure a rule | Does not prove a responder can act | Test evaluation, routing, delivery and runbook usefulness |

An error-budget policy is a team agreement about decisions, not a Kubernetes control loop by itself. Tie it to delivery owners, incident response and platform investment. Review targets and exclusions when real user evidence changes. [S1, S2]

## 7 · Predict before checking

1. Can monthly SLI 99.96% coexist with a 20× current burn rate?
2. What remains from the example request budget?
3. Does no traffic establish perfect availability?
4. Does an evaluated alert prove notification reached a responder?

<details>
<summary>Check your reasoning</summary>

1. Yes. They describe different windows and ratios.
2. 600 bad requests under this population and target.
3. No. The request ratio is undefined without eligible events; this model returns unknown.
4. No. Notification delivery and action are separate boundaries to verify.

</details>

## Evidence and limits

All synthetic calculations passed offline on **28 November 2026**. No telemetry collection, production SLO, live rule evaluation, notification delivery or operating policy enforcement was tested. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Google SRE Workbook: Implementing SLOs](https://sre.google/workbook/implementing-slos/) — SLIs, objectives, budgets, user focus and policy.
- **[S2]** [Google SRE Workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) — burn rates, multiple windows, low traffic and alert tradeoffs.

These are the publisher's official SRE materials. The arithmetic and chosen course policy are teaching examples.

**Next:** [Platform interfaces and ownership](lessons/0052-platform-interfaces-ownership.html) — turn the supported capability and recovery responsibilities into an explicit contract.


### Mechanism snapshots

1. **User SLI — Choose the measured outcome:** Successful eligible requests / eligible requests. Define denominator, exclusions, source and window before computing a percentage.
2. **Target — Set the target:** 99.9% over 100,000 requests. The target leaves an allowed bad fraction of 0.1%.
3. **Error budget — Count consumption:** Budget=100 bad; observed=60; remaining=40. A request-based budget is counted in requests. It is not automatically a duration.
4. **Operating decision — Act on burn and evidence:** Fast consumption may pause risky change. Burn rate compares observed bad ratio with allowed bad ratio; missing data and window policy require deliberate handling.

[Open this lesson with interactive controls](lessons/0051-slos.html).


<a id="lesson-52"></a>

# 52 · Platform interfaces and ownership: expose a supportable contract

**Problem → supported intent → observable outcomes and accountable operation** · About 45 minutes

[Previous: SLOs](lessons/0051-slos.html) · [Learning journey](index.html) · [Next: ServiceAccounts and authentication](lessons/0053-serviceaccounts-authentication.html)

Canvas frame **52 · Platform interfaces — expose a supportable contract**

## 1 · The problem: every team learns every knob, while failures fall between teams

Each team copies a different `web` chart, chooses different defaults and must understand every Kubernetes detail. A failure crosses application, cluster and provider boundaries; everyone owns a fragment, while nobody owns restoring the user operation.

A platform can offer a smaller, supported interface for recurring team tasks. It translates useful intent into Kubernetes resources, makes constraints and outcomes visible, and assigns operational responsibility. The interface might be a template, library, CLI, portal or declarative API; a new custom resource is not a prerequisite. Kubernetes supplies APIs and automation mechanisms on which these choices can be built. [S1–S3]

**Analogy:** A delivery service accepts a destination and package requirements, then exposes tracking and a support path.

**Where it breaks:** Hiding the vehicle does not remove physical constraints. A platform abstraction still depends on Kubernetes, data systems and infrastructure, and must expose limits that affect its users.

**Web thread:** Let an application team express a supported service request, then follow it through validation, generated intent, controller progress, useful behavior and recovery ownership.

## The visual model

![A small service contract renders Deployment and Service intent; application, platform and provider responsibilities remain explicit, and rendered YAML alone does not prove service health.](diagrams/markdown/52-platform-interfaces-ownership.png)

[Full-size diagram](diagrams/markdown/52-platform-interfaces-ownership.png) · [Vector SVG](diagrams/52-platform-interfaces-ownership.svg) · [Editable frame](diagrams/52-platform-interfaces-ownership.excalidraw)

## 2 · Architecture fit: place an interface above existing control loops

The teaching path is:

```text
team intent → local validation/rendering → Deployment + Service
            → API acceptance → controller/runtime progress → useful service
```

Only the first rendering stage runs in this exercise. Real API acceptance, reconciliation and application behavior remain separate boundaries. Kubernetes API objects and their status expose parts of that progress; the platform still needs to connect them to a useful user-facing outcome. [S2]

A renderer produces declarations when invoked. A continuously running controller can instead watch input and attempt reconciliation. These have different lifecycle and failure behavior. Choose the simplest interface that supports the task and operating contract; continue with [CRDs](lessons/0057-crds.html) and [controllers/operators](lessons/0058-controllers-operators.html) for those mechanisms. [S3]

## 3 · Mechanism: narrow and version the supported input

The [course input](labs/45-52-staff/workload-contract.example.yaml) is plain YAML for a local function, **not a Kubernetes resource or installed CRD**. It carries a contract version, service/namespace, owner, image digest, replicas, CPU/memory requests and an SLO reference.

The local validator accepts exactly the supported fields. In version `v1`, replicas must be 2–6, CPU 100–2000m and memory 64–4096 MiB. Names follow the exercise's restricted syntax, and the image must have a SHA-256 digest reference. These are course design choices, not Kubernetes defaults or a recommended universal product interface.

The renderer emits a Deployment and Service with matching stable selectors. Owner is metadata rather than the Deployment's immutable selector: transferring support ownership should not redefine the workload's identity. The SLO reference becomes an annotation; this does not install measurement or enforce an SLO.

The digest is synthetic at `registry.example.invalid`; the image cannot be pulled. The output also omits production health, security and data policies. It illustrates interface behavior and is not a ready-to-run service or complete production template.

Version the input contract and its behavioral defaults. If a later platform release changes generated behavior, review existing inputs, migration, compatibility and rollback implications. A stable field name can still acquire incompatible semantics, just as [API migration](lessons/0047-upgrades-api-compatibility.html) taught.

## 4 · Expose outcomes that teams can act on

A useful platform distinguishes:

| State | What it establishes | What it does not establish |
| --- | --- | --- |
| Input validated | Fits supported local schema and rules | Artifact existence or API acceptance |
| YAML rendered | Resources were generated | Successful admission or controller action |
| API accepted | Server accepted the request under current rules | Ready capacity or useful application behavior |
| Workload ready | Chosen readiness conditions hold | Every business journey, data recovery or SLO |
| User journey verified | Chosen operation worked at a measured boundary | Every future request or failure scenario |

Expose the rejected field, applicable limit, next action and responsible support route. For accepted work, retain provenance and correlate team intent to resources and observations. Keep one authoritative writer per managed field; revisit [CI/CD](lessons/0043-cicd-integration.html) and [GitOps](lessons/0044-gitops.html) before letting manual edits and automation compete. Declarative field ownership and observed application health solve different problems. [S4]

An escape path should define what changes when a team leaves the supported path: who maintains custom behavior, how upgrades work and which guarantees remain. “Any Kubernetes option” is difficult to support as a small product contract.

## 5 · Ownership: define who restores the operation

The following is an **original course responsibility model** to adapt, not a Kubernetes-defined organization chart.

| Capability or incident | Primary responsibility in this example | Required handoff |
| --- | --- | --- |
| Business behavior, correctness and application data recovery | Application team | Platform helps identify infrastructure constraints |
| Supported interface, rendering/reconciliation and platform add-ons | Platform team | Application supplies workload evidence; provider handles contracted infrastructure faults |
| Managed infrastructure capability | Infrastructure provider within its agreement | Platform verifies impact, escalates and validates recovery |
| Cross-layer service incident | Named service incident lead | Coordinates application, platform and provider until the user journey recovers |

Assign a primary responder, escalation contact and recovery acceptance check before an incident. Provider responsibility for a component does not establish end-to-end service recovery. A successful restore command needs application validation and a declared owner, as [disaster recovery](lessons/0046-backup-disaster-recovery.html) showed.

Measure the platform as a product: task completion, lead time, adoption, support effort, reliability and cost. The best abstraction depends on team needs and evidence; reducing visible YAML alone does not prove a useful platform. User-centered objectives provide an outcome lens. [S5]

## 6 · Lab: inspect a small supported contract

```bash
python3 scripts/verify-staff-lessons.py --section platform
python3 scripts/verify-staff-lessons.py --render-contract
```

The first checks matching selectors and rejection of an unsupported version, unknown knob, mutable tag and CPU outside the teaching budget. The second prints generated YAML locally. Neither contacts a cluster.

Use the [design worksheet](labs/45-52-staff/design-review.html) to describe what happens after rendering fails, API admission rejects a request, or the application remains unhealthy. Give each case an actionable next step and accountable owner.

## 7 · Tradeoffs and remaining problems

| Choice | Tradeoff | Related approach |
| --- | --- | --- |
| Narrow supported contract | Some workloads do not fit | Explicit alternatives and owned escape path |
| Hide infrastructure detail | Can obscure diagnosis | Resource links, provenance and useful status |
| Expose every knob | Support/compatibility surface expands | Start with recurring tasks and measured needs |
| Centralize operation | Can create queues and unclear handoffs | Self-service within limits and named escalation |
| Add a custom controller | Continuous reconciliation adds lifecycle complexity | Begin with a renderer where sufficient; extension lessons later |

## 8 · Predict before checking

1. Does validated input prove the referenced image exists?
2. Does rendered YAML prove `web` is healthy or recoverable?
3. Should changing the support owner change the workload selector?
4. Does creating a CRD settle the platform's operating ownership?

<details>
<summary>Check your reasoning</summary>

1. No. This local contract only checks the supported reference format.
2. No. Admission, execution, user behavior and recovery need separate evidence.
3. No in this design; owner is metadata, separate from stable identity.
4. No. Implementation mechanism and operating responsibility are different decisions.

</details>

## Evidence and limits

Local rendering, selector checks and four rejection cases passed on **28 November 2026**. No custom API, controller, admission policy, deployable image, application readiness or recovery was tested. [Recorded checks](labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Kubernetes overview](https://kubernetes.io/docs/concepts/overview/) — platform capabilities and scope.
- **[S2]** [The Kubernetes API](https://kubernetes.io/docs/concepts/overview/kubernetes-api/) — declarative resources and API interaction.
- **[S3]** [Extending Kubernetes](https://kubernetes.io/docs/concepts/extend-kubernetes/) — extension mechanisms and integration choices.
- **[S4]** [Declarative object management](https://kubernetes.io/docs/tasks/manage-kubernetes-objects/declarative-config/) — configuration and managing declared intent.
- **[S5]** [Google SRE Workbook: Implementing SLOs](https://sre.google/workbook/implementing-slos/) — user outcomes, stakeholders and reliability policy.

The interface, validator limits and ownership model are course examples grounded in these mechanisms, not prescribed Kubernetes behavior.

**Next:** [ServiceAccounts and authentication](lessons/0053-serviceaccounts-authentication.html) — begin security and extension by identifying the caller whose permissions and behavior the platform must control.


### Mechanism snapshots

1. **Platform input — Expose supported intent:** WebApp: image digest, replicas, allowed resources. A narrow contract removes invalid combinations rather than exposing every infrastructure knob.
2. **Validation — Validate meaningful constraints:** Reject unsupported values with actionable errors. Schema checks are only one boundary; policy and implementation still need owners.
3. **Reconciliation status — Report observed progress:** Accepted ≠ Ready ≠ user-success. Status needs generation awareness and failure reasons so users can act.
4. **Ownership — Assign recovery responsibility:** Application, platform and provider owners named. A platform API is supportable only when failure handling, migration and recovery are explicit.

[Open this lesson with interactive controls](lessons/0052-platform-interfaces-ownership.html).


<a id="lesson-53"></a>

# 53 · ServiceAccounts and authentication: give workloads an identity

**Problem → bounded credentials → an authenticated caller** · About 40 minutes

[Previous: platform interfaces and ownership](lessons/0052-platform-interfaces-ownership.html) · [Learning journey](index.html) · [Next: RBAC](lessons/0054-rbac.html)

Canvas frame **53 · ServiceAccounts — give workloads an identity**

## 1 · The problem: whose identity should a process use?

`web` needs to read configuration through the Kubernetes API. Copying a developer's personal credentials into its container couples an automated process to a human's identity and permissions. Sharing one powerful credential across applications makes attribution and access changes difficult. Long-lived credentials also outlive many of the processes that needed them.

A ServiceAccount gives a non-human caller a Kubernetes identity. Credentials let it prove that identity to a configured authenticator. Authorization then decides which operations it may perform. These are separate steps: creating an identity does not grant every API action. [S1, S2]

**Analogy:** Give a worker an individual badge rather than lending them the building manager's badge.

**Where it breaks:** A Kubernetes ServiceAccount is an API identity, not a physical person. Multiple Pods can use it, and possessing a valid credential is distinct from permission to enter a particular room.

**Web thread:** Give API-reading `web` its own identity. If ordinary `web` serves HTTP without needing API credentials, avoid the automatic credential mount.

## The visual model

![A web Pod presents a projected credential; API authentication establishes its ServiceAccount identity before authorization and admission decisions.](diagrams/markdown/53-serviceaccounts-authentication.png)

[Full-size diagram](diagrams/markdown/53-serviceaccounts-authentication.png) · [Vector SVG](diagrams/53-serviceaccounts-authentication.svg) · [Editable frame](diagrams/53-serviceaccounts-authentication.excalidraw)

## 2 · Architecture fit: identity is an input to later decisions

The API server supports authentication mechanisms such as client certificates, bearer tokens and authentication integrations. Normal human users are generally represented by identities from outside the Kubernetes API; Kubernetes does not ordinarily provide a built-in User object to create for each person. ServiceAccounts, in contrast, are namespaced API objects. [S1, S2]

For a ServiceAccount named `web-reader` in `apps`, the authenticated username is:

```text
system:serviceaccount:apps:web-reader
```

The same name in another namespace is a different identity. Authentication also supplies group information relevant to authorization. Each namespace has a `default` ServiceAccount; a Pod without an explicit `serviceAccountName` is assigned that namespace's default. Under the default RBAC setup, that account has no extra permissions beyond the discovery permissions normally granted to authenticated principals. Actual bindings can change its effective access. [S1, S2]

The Pod does not send HTTP through its ServiceAccount object. Its client sends a request with a credential; the API server validates that credential and associates the request with an identity.

## 3 · Mechanism: projected, expiring credentials

For modern normal Pod credential projection, Kubernetes uses the TokenRequest mechanism and a projected volume. The kubelet obtains and rotates the projected token. The application/client must read refreshed credentials rather than keeping an expired value indefinitely. Token properties include audience and expiration; bound credentials also have a relationship to the bound object. [S1, S3]

| Concern | Question |
| --- | --- |
| Issuer/signature and configured authenticator | Is this credential trusted and valid? |
| Audience | Was it intended for this recipient? |
| Expiration | Is it still within its accepted lifetime? |
| Bound object, when applicable | Does the binding remain valid under the chosen validation mechanism? |
| Authorization | Does this identified caller have a grant for the requested action? |

Token validation details depend on how the recipient validates it. For example, an external service using offline JWT validation cannot automatically discover every bound-object deletion without an appropriate validation strategy. A TokenReview-based integration and a purely offline verifier have different dependencies and revocation behavior. [S1, S2]

The older pattern of a manually created long-lived ServiceAccount token Secret remains possible but lacks the automatic expiry/rotation properties of projected credentials. Use the supported short-lived approach when it fits. Audience selection is also not a permission grant: a token intended for one recipient does not create access to another API. [S1, S3]

## 4 · Avoid unnecessary credential delivery

Set `automountServiceAccountToken: false` on a ServiceAccount or Pod when the automatic API credential mount is unnecessary. If both specify the field, the Pod-level choice takes precedence. This controls automatic injection; it does not revoke an already copied token, prevent an explicitly configured projection or remove every other credential source. [S3]

The [identity fixture](labs/53-58-security-extension/identity.example.yaml) demonstrates explicit identity assignment and disabling automatic mounting. Its image reference is synthetic and cannot be pulled. The fixture does not create a token or contact an API.

Separate API identity from related concepts:

- A ServiceAccount can reference image pull Secrets, but its API bearer token is not a registry password.
- Cloud workload identity requires the external provider's configured trust and authorization; the Kubernetes object alone does not grant cloud permissions.
- API identity does not automatically isolate network traffic or constrain host privileges. Revisit [NetworkPolicy](lessons/0017-networkpolicy.html), then [Pod security](lessons/0055-pod-security.html).

## 5 · Lab: predict credential eligibility and mount precedence

```bash
python3 scripts/verify-security-lessons.py --section authentication
```

The exercise uses public synthetic metadata to model audience, expiration and a bound UID. It checks the Pod-level automount override. No JWT is created, decoded or cryptographically verified; the model does not reproduce the complete API authenticator or object lifecycle checks.

Before reading its [results](labs/53-58-security-extension/verification.json), predict whether a credential intended for `other-api`, an expired credential, or a mismatched bound UID passes the selected model. Then explain why a passing result still says nothing about Secret-reading permission.

## 6 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related mechanism |
| --- | --- | --- |
| One identity for many workloads | Simple but broad shared attribution and blast radius | Dedicated ServiceAccounts and minimal RBAC grants |
| Short-lived credentials | Rotation and client reload requirements | Supported clients and monitored authentication failures |
| Static long-lived credentials | Easier for some legacy clients, harder lifecycle control | TokenRequest/projection or an appropriate external identity integration |
| Disable automount | API clients may stop working if they expected it | Deliberately provide only required credentials |
| External token verification | Availability, trust and revocation choices | Explicit audience, issuer and verification contract |

At staff level, inventory credential producers, recipients, rotation behavior and owners. Keep application readiness failures distinct from authentication failures and from authorization denials. HTTP 401/403 can guide diagnosis, but proxies, anonymous configuration and admission errors mean a code alone is not a complete explanation.

## 7 · Predict before checking

1. Does a valid `web-reader` token automatically permit reading Secrets?
2. Are `apps/web-reader` and `payments/web-reader` the same identity?
3. If the ServiceAccount disables automount and the Pod enables it, which choice wins?
4. Does disabling automount revoke all credentials the workload could possess?

<details>
<summary>Check your reasoning</summary>

1. No. Authorization grants are separate.
2. No. ServiceAccount identity includes its namespace.
3. The Pod-level setting takes precedence.
4. No. It controls automatic mounting, not every credential source or revocation path.

</details>

## Evidence and limits

The selected metadata and mount-precedence checks passed offline on **28 November 2026**. No real token issuance, cryptographic verification, rotation or API authentication was exercised. [Lab guide](labs/53-58-security-extension/index.html)

## Official sources

- **[S1]** [ServiceAccounts](https://kubernetes.io/docs/concepts/security/service-accounts/) — identity, use cases, token methods and external use.
- **[S2]** [Authentication](https://kubernetes.io/docs/reference/access-authn-authz/authentication/) — authenticators, usernames/groups and ServiceAccount credential validation.
- **[S3]** [Configure ServiceAccounts for Pods](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) — assignment, automount precedence and token projection.

**Next:** [RBAC](lessons/0054-rbac.html) — grant the identified caller only the API work it needs.


### Mechanism snapshots

1. **ServiceAccount — Select workload identity:** apps/web-reader. A ServiceAccount identifies a workload principal; it is not a general user account.
2. **Projected token — Deliver a bounded credential:** Audience=course-api; expiry=200; bound UID=p1. Projected tokens can be audience/time/object-bound. This diagram uses public synthetic metadata only.
3. **API authentication — Evaluate credential eligibility:** At time 201 the synthetic token is expired. A metadata model does not issue or cryptographically verify a token; real authentication needs the server.
4. **Authorization — Proceed to access checks:** Authenticated identity still needs permissions. Authentication and authorization are different decisions. Disable automount when the workload does not need API credentials.

[Open this lesson with interactive controls](lessons/0053-serviceaccounts-authentication.html).


<a id="lesson-54"></a>

# 54 · RBAC: grant actions at an explicit scope

**Problem → named rules and bindings → effective API permissions** · About 45 minutes

[Previous: ServiceAccounts and authentication](lessons/0053-serviceaccounts-authentication.html) · [Learning journey](index.html) · [Next: Pod security](lessons/0055-pod-security.html)

Canvas frame **54 · RBAC — grant actions at an explicit scope**

## 1 · The problem: identity alone cannot decide which actions are acceptable

`web-reader` can authenticate, but should only read `apps/web-config`. It should not inherit permission to read every Secret, change every Deployment or inspect every namespace. Granting broad access to make one failing call work expands the consequences of a compromised or buggy client.

Role-based access control connects subjects to rules describing allowed API operations. A binding supplies the relationship and scope. Kubernetes RBAC permissions are **additive**: any matching grant can allow the action, and RBAC has no explicit deny rule to cancel another grant. [S1]

**Analogy:** A badge identifies a worker; an access list permits specific work in specific rooms.

**Where it breaks:** Rules combine across all applicable bindings. Adding an empty access list does not subtract an earlier permission, and a room's namespace does not make its worker machines physically separate.

**Web thread:** Give `apps/web-reader` only `get` on the named ConfigMap `web-config` for the selected example.

## The visual model

![A ServiceAccount subject connects through a namespaced RoleBinding to resource and verb rules; named reads can match while other names, resources and namespaces do not.](diagrams/markdown/54-rbac.png)

[Full-size diagram](diagrams/markdown/54-rbac.png) · [Vector SVG](diagrams/54-rbac.svg) · [Editable frame](diagrams/54-rbac.excalidraw)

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

The [fixture](labs/53-58-security-extension/rbac.example.yaml) defines a Role with:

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

Authorization answers whether the caller may attempt an action. An authorized write can still fail schema validation, quota or [admission policy](lessons/0056-admission-policy.html). API access also does not define runtime host privileges; that is the next lesson.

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

The selected rule/scope checks passed offline on **28 November 2026**. No roles or bindings were installed, and no live effective-access or impersonation request was tested. [Recorded checks](labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Using RBAC authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) — objects, matching, scope and escalation protections.
- **[S2]** [Authorization](https://kubernetes.io/docs/reference/access-authn-authz/authorization/) — request attributes and configured mechanisms.
- **[S3]** [RBAC good practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) — least privilege and indirect escalation paths.

**Next:** [Pod security](lessons/0055-pod-security.html) — control the execution characteristics of workloads an authorized caller can request.


### Mechanism snapshots

1. **ServiceAccount subject — Identify the caller:** system:serviceaccount:apps:web-reader. The subject namespace names identity, independently of the target namespace.
2. **RoleBinding scope — Apply the binding:** RoleBinding exists in apps. A RoleBinding grants applicable access in its own namespace even when it references a ClusterRole.
3. **Role rule — Match an additive grant:** get core/configmaps named web-config. The selected rule does not include list, other names or Secrets. Another binding can independently grant more.
4. **API request — Evaluate a request:** get apps/web-config matches. No match in this bounded rule model is not a complete audit of a server with other grants or authorizers.

[Open this lesson with interactive controls](lessons/0054-rbac.html).


<a id="lesson-55"></a>

# 55 · Pod security: constrain workload execution

**Problem → an execution contract → admission and runtime controls** · About 45 minutes

[Previous: RBAC](lessons/0054-rbac.html) · [Learning journey](index.html) · [Next: admission and policy](lessons/0056-admission-policy.html)

Canvas frame **55 · Pod security — constrain workload execution**

## 1 · The problem: permission to create a workload can affect its host

A team is authorized to create a Deployment. Its template asks for a privileged container or host access that the platform does not support for ordinary `web` applications. RBAC has answered who may submit the request; it has not defined which execution privileges are acceptable.

Pod security combines a declared security context, admission constraints and the runtime's implementation. Kubernetes Pod Security Standards (PSS) define reusable profiles, and Pod Security Admission (PSA) can apply them at namespace scope. These mechanisms address specific risks; they do not establish complete application safety or tenant isolation. [S1–S3]

**Analogy:** A building permit lets someone request construction; the building code limits what can be built, and the actual building must still be inspected.

**Where it breaks:** Matching a field-level profile does not prove that an image is trustworthy, the kernel is invulnerable or the application's data access is appropriate.

**Web thread:** `web` should run with the privileges it needs. A monitoring agent with host requirements needs a separately justified execution contract, rather than silently broadening every application's permissions.

## The visual model

![Pod Security Standards describe profiles, namespace admission modes determine response, and kubelet/runtime implement the admitted security context.](diagrams/markdown/55-pod-security.png)

[Full-size diagram](diagrams/markdown/55-pod-security.png) · [Vector SVG](diagrams/55-pod-security.svg) · [Editable frame](diagrams/55-pod-security.excalidraw)

## 2 · Architecture fit: keep three jobs separate

| Layer | Job |
| --- | --- |
| Security context and related Pod fields | Declare process identity, privilege, capability and other supported execution settings |
| Pod Security Admission or other admission policy | Check proposed objects against the applicable rules before admitting them |
| Kubelet, container runtime and operating system | Implement supported runtime behavior for the admitted workload |

Kubernetes offers Pod-level and container-level security context fields; some settings are only valid at one level. Container-level settings take precedence for applicable overlapping fields. Know whether the configuration targets Linux or Windows and which runtime features exist. [S3]

Pod Security Standards define **Privileged**, **Baseline** and **Restricted** profiles. Privileged is broadly permissive, Baseline prevents known privilege escalations while supporting common workloads, and Restricted applies stronger hardening requirements. Check the exact policy version and OS-specific requirements rather than treating a profile name as an unchanging promise. [S1]

## 3 · Mechanism: choose profile, response and version

PSA namespace labels select a level independently for each mode:

| Mode | Effect for a matching violation |
| --- | --- |
| `enforce` | Rejects violating Pods |
| `warn` | Allows with a user-facing warning |
| `audit` | Allows with an audit annotation; retained evidence depends on audit configuration |

A namespace can use different levels in different modes, making staged adoption possible. Version labels such as `pod-security.kubernetes.io/enforce-version: v1.37` pin the policy version. The examples use the v1.37 documentation consulted on **28 November 2026**; deployments running another release need that release's rules. [S1, S2]

A subtle but operationally important boundary: **PSA enforce applies to Pod objects, not to their higher-level workload objects**. Audit and warn also examine workload templates. A Deployment may therefore be accepted while its ReplicaSet cannot create violating Pods. Diagnose the controller's creation failures instead of assuming accepted Deployment intent implies admitted execution. [S2]

Changing namespace policy does not rewrite an existing running process into conformance or automatically evict all existing violating Pods. Review existing workloads and replacements. Exemptions can skip checks and need explicit ownership; exempting broad controller identities can undermine the intended coverage. [S2, S4]

## 4 · Read a Linux execution example carefully

The [Pod example](labs/53-58-security-extension/pod-security.example.yaml) declares:

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  seccompProfile:
    type: RuntimeDefault
```

Its container sets `allowPrivilegeEscalation: false`, drops all Linux capabilities and uses `readOnlyRootFilesystem: true`, with a writable `emptyDir` at `/tmp`.

These choices have different effects. Non-root execution and disabled privilege escalation limit particular process powers. Capability dropping removes selected kernel privileges. A seccomp profile constrains system calls according to its implementation. A read-only root filesystem limits writes there, while other mounted writable volumes remain writable. [S1, S3]

`readOnlyRootFilesystem` is additional hardening in this example, not a universal requirement of the Restricted profile. The example also does not reproduce every PSS check. Inspect all ordinary, init and ephemeral containers, host namespace/volume fields and the exact version's other rules.

An image may need writable paths or expect a different UID; those are compatibility questions to verify. The teaching image uses a synthetic digest at `registry.example.invalid`, so no runtime compatibility is claimed.

## 5 · Lab: find selected violations without claiming full conformance

```bash
python3 scripts/verify-security-lessons.py --section pod_security
```

The local checker inspects a **Linux field subset**: Pod non-root/seccomp settings and selected container privilege/capability fields. It accepts the teaching example, detects a privileged container, and detects missing hardening on an added init container.

It is intentionally not a complete PSS validator. It does not implement all inheritance, exemptions, OS differences, profile versions or admission semantics. A pass means those selected assertions held; it does not prove that PSA would accept the Pod or that a process ran safely.

Use the [review worksheet](labs/53-58-security-extension/design-review.html) to record the platform's supported profile/version, justified exceptions, image requirements and runtime evidence. Connect it to [multi-tenancy](lessons/0049-multi-tenancy.html) before claiming a boundary between untrusted tenants.

## 6 · Tradeoffs and staff-level decisions

| Choice | Cost or gap | Related mechanism |
| --- | --- | --- |
| Stronger execution constraints | Some images or agents need changes | Supported image contract and narrow owned exceptions |
| Pin policy versions | Stable behavior needs planned updates | Upgrade rehearsal and versioned policy review |
| Use only warn/audit | Observes violations while allowing them | Deliberate enforcement transition and coverage checks |
| Depend on field conformance | Does not cover network, identity or every exploit | RBAC, credential control, NetworkPolicy and runtime isolation appropriate to the trust model |
| Broad exemption | Can bypass intended protection | Minimal scope, accountable owner and periodic review |

At staff level, assign owners for policy changes, exception lifetimes, blocked rollout response and host/runtime patching. A centrally enforced profile without a support path can turn routine replacement into an outage.

## 7 · Predict before checking

1. Can PSA allow a Deployment object but reject its generated Pods?
2. Does warn mode enforce rejection?
3. Is a read-only root filesystem required by every Restricted profile?
4. Does a passing field subset prove full tenant isolation?

<details>
<summary>Check your reasoning</summary>

1. Yes. Enforce applies to the resulting Pod objects.
2. No. It emits warnings and allows the request on that basis.
3. No. It is extra hardening in this course example.
4. No. Profile checks and isolation guarantees require broader design and evidence.

</details>

## Evidence and limits

The selected field checks passed offline on **28 November 2026**. No namespace policy was applied, no real PSA decision was observed and no container/runtime behavior was tested. [Recorded checks](labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) — profiles, exact controls, versions and OS considerations.
- **[S2]** [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) — modes, templates and exemptions.
- **[S3]** [Configure a security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) — process/runtime settings and their effects.
- **[S4]** [Enforce standards with namespace labels](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/) — label-based rollout and existing workload considerations.

**Next:** [Admission and policy](lessons/0056-admission-policy.html) — generalize from Pod profiles to other supported constraints on API changes.


### Mechanism snapshots

1. **Authorized write — Accept caller eligibility:** Caller may request Pod creation. API permission does not determine whether the requested execution configuration is acceptable.
2. **Admission profile — Evaluate selected profile:** Restricted policy checks request settings. Profile version, enforce/warn/audit mode, namespace labels and exemptions matter.
3. **Container settings — Reduce runtime powers:** non-root, drop ALL, no privilege escalation. These settings address selected mechanisms; a single flag does not make a workload secure.
4. **Runtime — Verify actual isolation:** Runtime, kernel and host remain dependencies. Admission acceptance is not proof of runtime confinement, image safety or complete tenant isolation.

[Open this lesson with interactive controls](lessons/0055-pod-security.html).


<a id="lesson-56"></a>

# 56 · Admission and policy: guard API changes

**Problem → matching constraints → an owned admission path** · About 45 minutes

[Previous: Pod security](lessons/0055-pod-security.html) · [Learning journey](index.html) · [Next: CRDs](lessons/0057-crds.html)

Canvas frame **56 · Admission and policy — guard API changes**

## 1 · The problem: an authorized change can still violate the contract

A team may create Deployments but submits `web` with more replicas than the supported per-workload budget. RBAC cannot express every constraint on the contents of that object. Checking only in CI leaves other clients able to submit a different object.

Admission evaluates applicable API changes after authentication and authorization and before persistence. Mutating mechanisms can change an object; validating mechanisms can accept or reject it. This places supported rules on the server's request path. [S1]

**Analogy:** Someone is allowed to submit an application, but the application still needs to satisfy the rules before registration.

**Where it breaks:** Passing admission does not prove execution succeeds. Admission evaluates a request at a particular time; it does not continuously monitor or repair the application's behavior.

**Web thread:** Keep the author's permission to submit separate from a replica constraint, resource quota, Pod execution profile and eventual readiness.

## The visual model

![The API write path authenticates and authorizes, runs mutation then validation, and persists accepted intent before controllers act; webhooks add dependencies to this path.](diagrams/markdown/56-admission-policy.png)

[Full-size diagram](diagrams/markdown/56-admission-policy.png) · [Vector SVG](diagrams/56-admission-policy.svg) · [Editable frame](diagrams/56-admission-policy.excalidraw)

## 2 · Architecture fit: locate the synchronous decision

The simplified change path is:

```text
identify caller → authorize action → mutate → validate → persist → reconcile
```

The API also performs its own decoding, defaulting, schema and strategy checks; this is a mental model of the admission boundary, not a complete implementation trace. A rejection prevents that requested write from being persisted. Controllers act on accepted state afterwards. [S1]

Admission can apply to create, update, delete and supported connection operations, depending on the mechanism and matching rules. **Ordinary get/list/watch reads bypass admission.** Use authorization to control reading rather than expecting a validating webhook to redact API reads. [S1]

Existing built-in mechanisms solve different problems: Pod Security Admission checks supported Pod profiles, ResourceQuota accounts for namespaced budgets, and other plugins support features such as ServiceAccount handling. Custom policy should complement those jobs rather than duplicate them without a reason.

## 3 · Mechanism: definition, binding, match and action

A ValidatingAdmissionPolicy embeds CEL validation inside the API server without an external HTTP service. A binding activates a policy for the intended scope and chooses its validation actions. The official stable example API is `admissionregistration.k8s.io/v1`. [S2]

The [course fixture](labs/53-58-security-extension/admission.example.yaml) matches create/update of `apps/v1` Deployments and uses:

```text
object.spec.replicas <= 6
```

Its binding selects namespaces labeled `course.example/admission: enabled` and starts with **Warn and Audit** actions. It observes violations; it does not reject them through that binding. An explicitly reviewed `Deny` action would reject a false validation within the selected scope. A policy with no applicable binding does not enforce this constraint. [S2]

| Case in the teaching model | Outcome |
| --- | --- |
| Six replicas, matching binding with Deny | Allowed by this constraint |
| Seven replicas, matching binding with Deny | Rejected |
| Seven replicas, matching Warn/Audit binding | Warning and allowed by this constraint |
| No binding or no match | Not evaluated by this policy |

Other admission or API checks may still reject a request that this constraint allows. This per-object upper bound also does not replace aggregate quota, scheduling capacity or an autoscaling policy. The example deliberately has no lower-bound rule; the later WebApp schema is a separate interface contract.

## 4 · Choose implementation with the operating dependency in mind

| Mechanism | Useful fit | Operating considerations |
| --- | --- | --- |
| Built-in API/schema and admission features | Existing supported resource behavior | Understand enabled configuration and exact semantics |
| CEL admission policies | Supported in-process declarative checks or mutations | Version support, matching, expression errors and binding actions |
| Admission webhooks | Logic/integration that needs an external service | Network, TLS, availability, latency, version matching and recovery |
| Controller | Ongoing convergence after accepted intent | Asynchronous operation, retry, state and ownership |

The currently consulted documentation includes in-process mutation policy as well as validation; this lesson implements neither engine. Check the target release before selecting a feature. [S1, S2]

Webhook mutation should be idempotent and should not rely on a fragile global execution order. Mutations can lead to reinvocation and interact with other mutators; validating the eventual object is a separate job. Scope webhooks to what they need, use appropriate timeouts and avoid circular dependencies where recovery of the webhook requires the writes the broken webhook blocks. [S3, S4]

## 5 · Failure behavior is part of the policy

`failurePolicy: Fail` versus `Ignore` describes handling of relevant call/evaluation failures under the chosen mechanism. It is different from a validation that successfully evaluates to false. “Ignore errors” does not mean “ignore every denied result.” Read the exact policy/webhook semantics, including match-condition and parameter handling. [S2, S4]

Failing closed can block needed recovery changes when the dependency is unavailable. Failing open can admit changes that did not receive the intended check. Neither is universally correct: define the protected invariant, availability objective, scope and repair path.

Warn/Audit and server dry-run are useful rollout tools, but their coverage has limits. Audit annotations need an audit pipeline to be useful; a dry-run request does not prove the eventual controller or application works.

## 6 · Lab: compare scope and actions

```bash
python3 scripts/verify-security-lessons.py --section admission
```

The Python exercise checks the replica predicate for six/seven, missing/mismatched bindings, Warn versus Deny and the chosen error-behavior descriptions. It reads the policy fixture but **does not execute CEL**, compile/type-check the policy, call a webhook or run API admission.

Use the [review worksheet](labs/53-58-security-extension/design-review.html) to define matching, validation action, dependency failure behavior, latency budget, policy owner and tested recovery route. Predict which changes remain possible if a webhook is down.

## 7 · Tradeoffs and staff-level decisions

| Decision | Tradeoff | Related mitigation |
| --- | --- | --- |
| Enforce centrally | A policy mistake affects all matching clients | Narrow match, observation stage and controlled promotion |
| Use remote services | More expressive logic adds dependencies | In-process features where sufficient, resilient deployment and measured latency |
| Fail closed | Can block platform recovery | Explicit recovery procedure and scoped dependencies |
| Fail open | Can weaken the intended invariant during failure | Risk-based scope and detection of skipped checks |
| Check only at admission | Existing/runtime state can later diverge | Controllers and operational verification |

## 8 · Predict before checking

1. Does a policy without an applicable binding enforce its constraint?
2. Can ordinary admission block a `get` or `watch`?
3. Does Warn mean the invalid object is rejected?
4. Does `Ignore` turn every false validation result into success?

<details>
<summary>Check your reasoning</summary>

1. No for this ValidatingAdmissionPolicy design.
2. No. Reads bypass this admission layer.
3. No. Warn allows with a warning; other checks may still reject.
4. No. Error handling and evaluated validation results have different semantics.

</details>

## Evidence and limits

The bounded Python cases passed offline on **28 November 2026**. No policy/binding was installed; CEL, webhook availability and actual admission decisions remain untested. [Recorded checks](labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Admission controllers](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/) — phases, request scope and built-in mechanisms.
- **[S2]** [ValidatingAdmissionPolicy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) — CEL, bindings, actions, matching and errors.
- **[S3]** [Admission webhook good practices](https://kubernetes.io/docs/concepts/cluster-administration/admission-webhooks-good-practices/) — scope, latency, mutation and dependency design.
- **[S4]** [Dynamic admission control](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/) — webhook configuration and failure semantics.

**Next:** [CRDs](lessons/0057-crds.html) — define a typed API for platform intent, then decide what behavior must implement it.


### Mechanism snapshots

1. **Incoming request — Identify an API change:** Authorized create Pod request. Admission is a synchronous request-path decision for matching operations; it does not continuously rewrite all existing work.
2. **Policy match — Match explicit scope:** Binding selects namespace and resources. A policy that does not match the intended request cannot constrain it.
3. **Evaluation — Evaluate constraints:** Expression or webhook returns a result. Validation, mutation, failurePolicy and chosen response modes have different semantics and availability costs.
4. **Persist or reject — Enforce the configured outcome:** Reject matching invalid intent before persistence. A bounded offline model does not prove admission behavior, webhook availability or API server enforcement.

[Open this lesson with interactive controls](lessons/0056-admission-policy.html).


<a id="lesson-57"></a>

# 57 · CRDs: add a typed Kubernetes API

**Problem → resource schema → a versioned intent contract** · About 45 minutes

[Previous: admission and policy](lessons/0056-admission-policy.html) · [Learning journey](index.html) · [Next: controllers and operators](lessons/0058-controllers-operators.html)

Canvas frame **57 · CRDs — add a typed Kubernetes API**

## 1 · The problem: repeated low-level input has no purpose-built contract

In [52](lessons/0052-platform-interfaces-ownership.html), a local renderer accepted a small `web` service request. Suppose teams now need to discover those requests through the Kubernetes API, watch them, authorize access to them and observe lifecycle status. Encoding arbitrary input in ConfigMaps supplies storage, but not a new resource type with its own schema and API lifecycle.

A **CustomResourceDefinition (CRD)** registers a resource type with the API server. A **custom resource** is an instance of that type. Kubernetes can then expose API discovery, storage and configured schema behavior for it. A controller is separate code that supplies whatever domain behavior is required. [S1, S2]

**Analogy:** Define a new form with typed fields and validation, then submit completed forms.

**Where it breaks:** Registering a form does not hire the people who process it. Likewise, an accepted custom resource does not automatically create Deployments, attach data or verify a business outcome.

**Web thread:** Introduce an original course API, `course.example/v1`, kind `WebApp`. The API is a teaching design, not a built-in Kubernetes kind.

## The visual model

![A cluster-scoped CRD registers a namespaced WebApp type; instances have schema-backed spec and status, while a separate controller supplies behavior.](diagrams/markdown/57-crds.png)

[Full-size diagram](diagrams/markdown/57-crds.png) · [Vector SVG](diagrams/57-crds.svg) · [Editable frame](diagrams/57-crds.excalidraw)

## 2 · Architecture fit: extend the existing API machinery

| Item | Example | Meaning |
| --- | --- | --- |
| CRD object | `webapps.course.example` | Cluster-scoped registration of a new resource type |
| API group/version | `course.example/v1` | Versioned API vocabulary |
| Kind/resource | `WebApp` / `webapps` | Singular object kind and plural API resource |
| Instance scope | `Namespaced` | Each example instance belongs to a namespace |
| Instance | `apps/web` | One desired WebApp |
| Controller | Separate client code | Watches current state and attempts convergence |

The CRD's cluster scope does not make every instance cluster-scoped: `spec.scope` selects the instance scope. Once registered, ordinary API operations can be subject to authentication, RBAC and applicable admission. RBAC rules refer to the custom API group and resource, such as `course.example` and `webapps`. [S1, S2]

Kubernetes stores these objects; it does not infer an arbitrary implementation from a field named `replicas`. Built-in Deployment controllers watch Deployments, not every new kind that happens to contain the same field.

## 3 · Mechanism: design the schema and defaults

The [CRD fixture](labs/53-58-security-extension/webapp-crd.example.yaml) uses `apiextensions.k8s.io/v1`, a structural OpenAPI schema and one served/storage version. Its selected `spec` fields are:

| Field | Course rule |
| --- | --- |
| `image` | Required string matching the synthetic course image/digest pattern |
| `replicas` | Integer from 2 through 6, default 3 |

The [instance](labs/53-58-security-extension/webapp.example.yaml) requests three replicas. Its registry and digest are synthetic; schema acceptance does not prove the image exists or can run.

Structural schemas allow Kubernetes to reason about fields. Depending on the schema and preservation settings, unknown fields can be pruned. Client validation can also reject unknown input before it reaches the API. Do not promise that every unrecognized knob is stored, rejected or ignored without checking the actual schema and request mode. [S2]

Defaults and validation are interface behavior. A default replica count can affect cost and availability, and tightening a maximum can make previously valid updates fail. Choose defaults and compatibility policy deliberately; a schema should make supported intent clear rather than exposing every underlying Kubernetes option.

## 4 · Keep intent and observations separate

`spec` expresses desired state. `status` holds observations reported by the implementation. Enabling the `/status` subresource separates status updates from ordinary object updates under the API's subresource semantics, and permits separate RBAC grants such as `webapps/status`. It does not automatically decide which controller may write status or populate it. [S2]

A useful convention is `status.observedGeneration`: it identifies which desired generation the controller has processed. Conditions describe observations such as readiness, their reasons and when they changed. These are conventions your API/controller must implement, not a guarantee that Kubernetes fills arbitrary status fields. [S4]

For example, generation two with observed generation one means the recorded observation may refer to older intent. Even a current observed generation does not prove success: the condition could report an error or unknown readiness. [S4]

The fixture includes typed status fields and keyed conditions. The offline schema exercise only handles selected scalar **spec** fields; it does not validate the full object, conditions list semantics or Kubernetes structural-schema constraints.

## 5 · Versioning includes persisted data

A CRD can serve multiple versions, but one version is designated for storage. Conversion rules determine how clients and storage representations relate. A conversion webhook, if used, adds availability and compatibility dependencies to API operations. [S3]

Changing `storage: true` to a new version does **not** rewrite every existing record. Plan data migration, conversion and checks of `status.storedVersions` before removing an old stored version. Disabling an old served endpoint also affects clients still using it. [S3]

This is the same compatibility problem from [47](lessons/0047-upgrades-api-compatibility.html), now owned by the team that introduced the custom API. API users can outlive the first controller implementation.

Uninstall deserves the same care. Deleting a CRD removes its API endpoint and the stored custom resources for that type; recreating the definition is not a substitute for restoring their data. Review cleanup, backups, finalizers and controller availability before changing lifecycle tooling. No deletion procedure is executed in this lesson. [S2]

## 6 · Lab: validate a small interface, without registering it

```bash
python3 scripts/verify-security-lessons.py --section crds
```

The model reads the fixture's scalar rules, accepts the chosen spec, supplies the missing replica default, omits an unknown knob under its selected pruning behavior, and rejects a string replica count, seven replicas and a mutable image tag.

This Python function is **not an OpenAPI or Kubernetes CRD validator**. It handles only the fixture's chosen fields. No API endpoint, conversion, storage migration or controller is installed or exercised. A local pass does not establish that an API server accepts the CRD itself.

Use the [review worksheet](labs/53-58-security-extension/design-review.html) to justify why this service needs a CRD rather than the renderer from lesson 52, then assign schema, controller, conversion and uninstall owners.

## 7 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related approach |
| --- | --- | --- |
| Introduce a custom API | Durable compatibility and support surface | Template/renderer where API lifecycle is unnecessary |
| Strict supported schema | Less flexibility; migration work when needs change | Versioned contract and explicit escape path |
| Multiple served versions | More conversion and test combinations | Bounded deprecation and storage migration plan |
| Expose status | Requires honest observation and ownership | Defined conditions and separate writer permissions |
| Delete the type during uninstall | Can remove user intent/data | Explicit lifecycle contract and recoverable backups |

## 8 · Predict before checking

1. Does registering this CRD create a `web` Deployment?
2. Are its WebApp instances cluster-scoped because the CRD is?
3. Does switching the storage version migrate every old record immediately?
4. Does current `observedGeneration` mean the application is Ready?

<details>
<summary>Check your reasoning</summary>

1. No. Separate controller behavior is required.
2. No. The fixture declares namespaced instances.
3. No. Existing stored data needs a migration procedure.
4. No. Check the condition and the actual service outcome.

</details>

## Evidence and limits

Selected spec defaulting, pruning and validation cases passed offline on **28 November 2026**. No real schema admission, CRD registration, conversion or storage migration was tested. [Recorded checks](labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Custom resources](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) — resources, controllers and extension choices.
- **[S2]** [Extend the API with CRDs](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/) — schemas, defaulting, pruning, scope, status and deletion.
- **[S3]** [CRD versioning](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definition-versioning/) — served/storage versions, conversion and migration.
- **[S4]** [Kubernetes API conventions](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md) — the project's spec/status and condition conventions.

**Next:** [Custom controllers and operators](lessons/0058-controllers-operators.html) — implement the lifecycle behind stored intent, including retries and deletion.


### Mechanism snapshots

1. **CRD schema — Register a type:** WebApp API with structural schema. The CRD extends the API; definitions need explicit scope, versions and validation.
2. **Custom resource — Store custom intent:** web.example: replicas=2. The API can accept and persist a valid resource even without any implementation creating workloads.
3. **Status interface — Expose observations:** status conditions + observedGeneration. Reported progress must distinguish desired and observed generations.
4. **Controller — Supply behavior separately:** A controller watches WebApp resources. Schema/defaulting/status support does not run the domain. Conversion and storage version changes need migration design.

[Open this lesson with interactive controls](lessons/0057-crds.html).


<a id="lesson-58"></a>

# 58 · Custom controllers and operators: reconcile domain intent

**Problem → repeatable reconciliation → an owned application lifecycle** · About 55 minutes

[Previous: CRDs](lessons/0057-crds.html) · [Learning journey](index.html)

Canvas frame **58 · Controllers and operators — reconcile domain intent**

## 1 · The problem: accepted intent needs an implementation

A WebApp object is stored successfully, but no `web` workload appears. The new type's schema defines acceptable input; it has not supplied code that creates a Deployment, notices drift or handles deletion.

A custom controller repeatedly observes current state and acts to move it toward desired state. An operator applies domain-specific knowledge to application operation through this pattern, often using custom resources. Installing a generic loop does not automatically supply safe upgrades, backup consistency or failover logic. [S1, S2]

**Analogy:** A caretaker repeatedly checks the desired building state and performs the maintenance needed to approach it.

**Where it breaks:** A controller can crash between actions, observe stale data and race with other actors. It needs a recovery protocol, not an assumption that each instruction executes once.

**Web thread:** A course WebApp controller manages a Deployment and Service. A richer database operator might also manage data-safe backup, restore and upgrades; those require additional domain guarantees.

## The visual model

![A controller observes current WebApp and children, acts within ownership and reports observations; finalizers coordinate cleanup and operators add domain-specific lifecycle behavior.](diagrams/markdown/58-controllers-operators.png)

[Full-size diagram](diagrams/markdown/58-controllers-operators.png) · [Vector SVG](diagrams/58-controllers-operators.svg) · [Editable frame](diagrams/58-controllers-operators.excalidraw)

## 2 · Architecture fit: a controller is an API client

Controllers commonly watch relevant resources, enqueue keys and reconcile the current desired/observed state for each key. Watches and queues are triggers for work, not an exactly-once business command log. The official sample controller demonstrates Kubernetes client/informer/queue patterns; the course's smaller in-memory model does not implement that infrastructure. [S1, S5]

A controller can run as an ordinary Deployment on worker Nodes. Its ServiceAccount, RBAC, Pod security and admission dependencies all affect its ability to operate. Revisit [53](lessons/0053-serviceaccounts-authentication.html) through [56](lessons/0056-admission-policy.html): creating a CRD does not bypass those controls. [S2]

| Boundary | Question |
| --- | --- |
| Parent intent | Which resource and generation are being reconciled? |
| Owned children | Which fields/resources may this controller change? |
| External system | How can it discover or safely repeat a partially completed action? |
| Status | What was observed, for which desired generation, and with what confidence? |
| Deletion | Which cleanup must finish before the parent's final removal? |

## 3 · Mechanism: make convergence repeatable

A useful loop reads current state, handles deletion when applicable, ensures required managed resources, reports observations and retries when more work is needed. It must tolerate repeated invocation and partial completion. [S1, S5]

In a real API implementation, resource versions and optimistic concurrency require handling conflicts by re-reading current state. Informer caches may lag. A read followed by a write is not an atomic transaction across several Kubernetes objects or an external provider. Leader coordination can limit active actors in a deployment, but it does not by itself make every external effect exactly once.

The course model shows this sequence:

1. Add the controller's cleanup finalizer before ensuring an external allocation.
2. Use the parent's stable UID as the model provider's idempotency key.
3. Ensure one modeled Deployment and Service with the expected owner.
4. Reconcile child drift and later desired generations.
5. Report processed generation and **unknown** readiness while no runtime readiness has been observed.

A real implementation must persist its finalizer before beginning the protected external effect, and the external provider must support a suitable idempotency/discovery strategy. A Python set keyed by UID demonstrates that idea; it does not prove a real provider's guarantees.

## 4 · Ownership is a control boundary

Owner references relate dependent API objects to owners and support garbage collection. They do not grant API permission or make an arbitrary external resource recoverable. Namespaced owner/dependent scope rules also constrain valid relationships. [S4]

For an existing child with a different owner UID, the course loop reports a conflict rather than silently adopting it. In practice, define adoption, naming collisions and managed-field ownership explicitly. Changing a child that Helm, GitOps or another controller also owns can create an endless reconciliation fight. Revisit [44](lessons/0044-gitops.html) and [52](lessons/0052-platform-interfaces-ownership.html).

Our tiny loop can update one child before discovering a conflict on another. That is deliberate evidence of the missing multi-object transaction: error handling and subsequent reconciliation must account for partial progress. Production code needs explicit status/retry handling for each such boundary.

## 5 · Finalizers are a protocol, not executable code

A finalizer is a key on an object. When deletion is requested, the API server sets `deletionTimestamp` and retains the object while finalizers remain. The responsible controller performs its required cleanup and removes its own key after success. The key does not execute the cleanup itself. [S3]

If that controller is unavailable or cleanup keeps failing, deletion can remain blocked. Define how operators diagnose the failure, restore the responsible controller and assess the state before any manual finalizer removal. Removing a key without completing its cleanup can leave orphaned external resources or violate data-lifecycle expectations. [S3]

Owner-reference garbage collection and application-aware external cleanup are different mechanisms. An object disappearing from the API does not prove a database backup, cloud allocation or billing side effect was handled.

## 6 · An operator owns domain operation

The official operator pattern describes automating application-specific activities such as deployment, backup/restore, upgrades and related lifecycle tasks. Those decisions require the application's consistency rules, compatibility constraints and recovery acceptance checks. [S2]

For a data service, scaling replicas is not automatically safe membership change; a storage snapshot is not automatically a consistent backup; restarting an old image is not automatically a reversible schema migration. Connect operator design to [46 · recovery](lessons/0046-backup-disaster-recovery.html), [47 · upgrades](lessons/0047-upgrades-api-compatibility.html) and [51 · SLOs](lessons/0051-slos.html).

Operate the operator too: bounded retry/backoff, actionable status, metrics, least privilege, bounded watch scope, upgrade compatibility and recovery ownership. A highly available controller that repeatedly performs the wrong operation is still unsafe automation.

## 7 · Lab: interrupt and repeat the loop

```bash
python3 scripts/verify-security-lessons.py --section controllers
```

Read `reconcile()` in the [exercise source](lab-tools/verify-security-lessons.py). The exercise checks:

- A simulated exception after external ensure, followed by retry without a duplicate allocation.
- Stable repeated reconciliation and repair of an edited replica count.
- A new generation being reflected in status, without fabricating Ready=True.
- Detection of another owner's Service.
- Idempotent external cleanup and removal of this model's finalizer after deletion is requested.

The interruption is a Python exception, not a real process restart. State lives in dictionaries and a set. The model has no API concurrency, watches, real provider, workqueue/backoff, leader election or Kubernetes garbage collection. It does not remove the modeled children or parent as a garbage collector would; it only checks its selected controller actions.

Use the [design worksheet](labs/53-58-security-extension/design-review.html) to add the missing failure boundaries before proposing a deployed controller. The final useful-service check remains separate from “reconcile returned successfully.”

## 8 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related mitigation |
| --- | --- | --- |
| Continuous reconciliation | Adds another operating system component | Use a renderer when one-shot generation is enough |
| Own many resources/fields | More conflicts and privilege scope | Narrow managed contract and explicit ownership |
| Create external effects | Partial failure and duplicate/orphan risk | Stable identity, provider idempotency/discovery and recovery records |
| Require finalization | Can block deletion when owner fails | Monitored cleanup and a reviewed repair path |
| Automate domain operation | Can repeat a domain mistake at scale | Tested invariants, staged rollout and recovery evidence |

## 9 · Predict before checking

1. Should receiving the same trigger twice create two external allocations?
2. Can a finalizer key execute cleanup without a controller?
3. Does an owner reference grant the controller RBAC access?
4. Does observed generation two imply the application is Ready?
5. Does leader election guarantee exactly-once external side effects?

<details>
<summary>Check your reasoning</summary>

1. Not for this desired-state contract; ensure the same intended allocation safely.
2. No. It is a coordination key.
3. No. Permission is a separate API authorization decision.
4. No. Read the current condition and verify useful behavior.
5. No. External effects still need their own recovery/idempotency design.

</details>

## Evidence and limits

All selected in-memory controller checks passed offline on **28 November 2026**. No custom API, informer, controller Deployment, operator, real provider, leader election or application readiness was tested. [Recorded checks](labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) — control loops and desired/actual state.
- **[S2]** [Operator pattern](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) — domain operation and implementation/deployment choices.
- **[S3]** [Finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) — deletion protocol and cleanup ownership.
- **[S4]** [Owners and dependents](https://kubernetes.io/docs/concepts/overview/working-with-objects/owners-dependents/) — ownership and garbage collection relationships.
- **[S5]** [Official sample controller](https://github.com/kubernetes/sample-controller) — example informer, queue and reconciliation infrastructure.
- **[S6]** [Kubernetes API conventions](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md) — observation/status conventions.

**Course checkpoint:** Trace one `web` change through identity, authorization, admission, stored intent, reconciliation, runtime and user outcome. Then trace deletion and recovery through the same ownership boundaries.


### Mechanism snapshots

1. **Custom intent — Read desired and actual state:** WebApp web replicas=2; child has 1. Reconciliation may repeat after retries, restarts or duplicate notifications.
2. **Observe and compare — Compute the missing change:** Desired child Deployment replicas=2. Derive actions from observed state rather than assuming a one-time event sequence.
3. **Idempotent effects — Apply repeatably:** Second reconciliation makes no extra child. Use deterministic identity and ownership. External side effects need their own idempotency and recovery boundary.
4. **Deletion protocol — Finish deletion safely:** Cleanup succeeds → remove owned finalizer. A finalizer is a deletion protocol marker, not executing code. Failed cleanup can deliberately leave deletion pending.

[Open this lesson with interactive controls](lessons/0058-controllers-operators.html).
