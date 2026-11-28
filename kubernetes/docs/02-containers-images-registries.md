# 02 · Containers, images, and registries

**Package → distribute → run** · Foundations · About 25 minutes · No cluster required

[Previous: what Kubernetes does](01-what-kubernetes-does.md) · [Learning journey](../README.md) · Canvas frame **02 · Containers, images & registries — package, distribute, run**

The question for this lesson is: **how do we move an application to another machine without rebuilding its runtime environment by hand?** We will follow the same `web` application from Lesson 01.

**Analogy:** A container image is like a reproducible meal kit: the recipe and ingredients travel together to different kitchens.

**Where it breaks:** A container still depends on its runtime, kernel, configuration, and external services.

**Web thread:** The `web` image is the packaged artifact; Kubernetes placement and runtime are separate from building and publishing it. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: the application is more than its code

Imagine our web application needs a particular language runtime and set of libraries. It works on your laptop, but fails on a server with a different runtime or a missing library.

Installing dependencies on every machine can work, but versions can drift and applications may need conflicting versions.

A virtual machine provides a separate guest OS; containers share the host OS and are comparatively lightweight. [S6]

Our goal: **package the application and its runtime dependencies so another compatible machine can execute the same artifact**. Containers improve consistency, but do not remove host compatibility, configuration, data, or operational concerns. [S1, S2]

## The visual model

![Excalidraw: environment mismatch leads to images for packaging, registries for distribution, and containers for execution; the node runtime pulls image data separately from the API specification path.](../diagrams/02-containers-images-registries.png)

[Full-size diagram](../diagrams/02-containers-images-registries.png) · [Vector SVG](../diagrams/02-containers-images-registries.svg) · [Editable Excalidraw frame](../diagrams/02-containers-images-registries.excalidraw)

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

Kubernetes icons are reused from your library, with the [same asset notes as Lesson 01](../diagrams/icons/README.md). Image and registry boxes are generic drawings. The optional build example requires Podman, local application files, and registry credentials to publish.

**Next: [Pods](03-pods.md).** We now have a way to package, distribute, and execute software. What should Kubernetes treat as one unit when containers must run together and share networking or volumes? That remaining problem introduces the next concept.
