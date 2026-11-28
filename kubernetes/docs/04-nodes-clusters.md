# 04 · Nodes and clusters: capacity, placement, and failure

**Where Pods run and how machines are coordinated** · Foundations · About 15 minutes · No cluster required

[Previous: Pods](03-pods.md) · [Learning journey](../README.md) · Canvas frame **04 · Nodes & clusters — capacity, placement & failure**

**Analogy:** A Node is like one workshop station with finite tools and capacity; a cluster is the set of stations available to the system.

**Where it breaks:** Placement and failure detection are asynchronous software processes, not a human foreman.

**Web thread:** The `web` Pods need a feasible Node; the cluster is not one giant machine. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-01)

## 1 · Why nodes matter

A Pod describes containers to run, but it does not provide the machine, CPU, or memory they need. Kubernetes coordinates machines so that Pods can be placed, started, and replaced when necessary.

![Excalidraw: a control plane coordinates two worker nodes, each running a web-and-sync Pod; losing contact with a node leads to detection, workload reconciliation, and conditional replacement placement, subject to per-node capacity.](../diagrams/04-nodes-clusters.png)

[Full-size diagram](../diagrams/04-nodes-clusters.png) · [Vector SVG](../diagrams/04-nodes-clusters.svg) · [Editable Excalidraw frame](../diagrams/04-nodes-clusters.excalidraw)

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

**Next: [control plane components](05-control-plane-components.md).** We now know why nodes need coordination. How do the API server, etcd, scheduler, and controllers divide that work?
