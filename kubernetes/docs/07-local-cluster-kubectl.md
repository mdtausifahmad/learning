# 07 · Local cluster setup and kubectl: provision, target, observe

**Hands-on lab** · Local cluster · About 45 minutes

[Previous: API objects, spec, and status](06-api-objects-spec-status.md) · [Learning journey](../README.md) · Canvas frame **07 · Local cluster & kubectl — provision, target, observe**

After this lesson, use the [stage synthesis](01-07-synthesis.md) to trace an API request to a running Pod.

**Analogy:** Choosing a kubectl context is like selecting a destination before using a remote control.

**Where it breaks:** A context name is local configuration, not proof the destination is safe or reachable.

**Web thread:** The lab context targets the local cluster where the `web` examples run. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · The problem: diagrams need somewhere to test our predictions

What does a real API object look like, and who replaces a deleted replica? A container alone lacks Kubernetes' API server, scheduler, and controllers; a shared cluster adds other workloads and access policies. We use **kind** to create a local cluster and **kubectl** to read or change its objects. Installing kubectl alone does not create a cluster. [S1, S4]

Goal: **create a cluster, apply a Deployment, inspect it, verify HTTP, and predict how Kubernetes reacts.**

## The visual model

![Excalidraw: kubectl reads a dedicated kubeconfig and sends HTTPS requests to a local API server; kind provisions a node container inside Podman's Linux VM; control-plane and workload roles share that node; the lab proceeds through provision, target, declare, and observe.](../diagrams/07-local-cluster-kubectl.png)

[Full-size diagram](../diagrams/07-local-cluster-kubectl.png) · [Vector SVG](../diagrams/07-local-cluster-kubectl.svg) · [Editable Excalidraw frame](../diagrams/07-local-cluster-kubectl.excalidraw)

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
| [kind.yaml](../labs/07-local-cluster/kind.yaml) | kind | Defines one control-plane node and a loopback API endpoint |
| [namespace.yaml](../labs/07-local-cluster/namespace.yaml) | Kubernetes API | Creates the lab's `learn` namespace |
| [web.yaml](../labs/07-local-cluster/web.yaml) | Kubernetes API | Declares two replicas of the example HTTP application |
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

This excerpt from [kind.yaml](../labs/07-local-cluster/kind.yaml) pins one control-plane node and its image:

```yaml
networking:
  apiServerAddress: "127.0.0.1"
nodes:
  - role: control-plane
    image: kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5
```

Keep the API address on loopback; do not expose it on a shared network. Change the node image tag and digest together, using an image compatible with your kind version. Kind applies these settings when creating the cluster. [S5]

These key settings from [web.yaml](../labs/07-local-cluster/web.yaml) are an excerpt, not a complete manifest:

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

Open [web.yaml](../labs/07-local-cluster/web.yaml) beside the API output. Find:

- **Metadata:** the Deployment's namespace, name, UID, and generation.
- **Spec:** `replicas: 2`, the selector, and the Pod template.
- **Status:** observed generation, ready replicas, and conditions.
- **Related objects:** the Deployment's ReplicaSet and its Pods. [S9]

The labels and selector connect these objects. `containerPort: 8080` records a port; it does not publish it on your Mac.

Optionally inspect the fields from [Lesson 06](06-api-objects-spec-status.md) in one line:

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

**Next:** [namespaces](08-namespaces.md) — how we scope names, organize workloads, and understand the limits of that boundary.
