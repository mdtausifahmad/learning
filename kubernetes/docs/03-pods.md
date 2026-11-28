# 03 · Pods: why some containers need a shared execution unit

**Shared placement, networking, and configured volumes** · Foundations · About 25 minutes · No cluster required

[Previous: containers, images, and registries](02-containers-images-registries.md) · [Learning journey](../README.md) · Canvas frame **03 · Pods — shared placement, networking & volumes**

**Analogy:** A Pod is like a shared workroom: its occupants share an address and local resources.

**Where it breaks:** Containers are processes with explicit lifecycle and security boundaries, not people sharing a room.

**Web thread:** Treat `web` as one execution unit before asking which controller creates or replaces it. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-01)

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

![Excalidraw: independent placement breaks a web-and-sync local-file contract; a Pod co-locates the containers, shares network identity and an explicitly mounted emptyDir volume, while replicas and replacements remain separate Pods.](../diagrams/03-pods.png)

[Full-size diagram](../diagrams/03-pods.png) · [Vector SVG](../diagrams/03-pods.svg) · [Editable Excalidraw frame](../diagrams/03-pods.excalidraw)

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

Icons use the [existing library asset notes](../diagrams/icons/README.md). The purple Pod shapes are conceptual containment boxes; the whole lesson is one native Excalidraw frame.

**Next: [nodes and clusters](04-nodes-clusters.md).** The Pod gives us a placement unit. What provides the machine that hosts it, how do those machines form a cluster, and what changes when one of them becomes unavailable?
