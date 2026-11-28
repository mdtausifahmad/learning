# 13 · Pod networking: one Pod IP and shared network space

**Problem → address model → implementation boundaries** · About 30 minutes

[Previous: probes and readiness](12-probes-readiness.md) · [Learning journey](../README.md) · [Next: Services and EndpointSlices](14-services-endpointslices.md)

Canvas frame **13 · Pod networking — one Pod IP, shared network**

**Analogy:** A Pod network is like a shared room with one address and one set of numbered doors.

**Where it breaks:** Real packet paths depend on the cluster network implementation and policy.

**Web thread:** The `web` Pod gets its own address; containers in it share localhost and port space. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: everyone wants port 8080

If every application shares a host's address and listening ports, teams must coordinate port assignments and track where each instance runs. Moving an instance can change how clients reach it. Two applications that both expect port 8080 become a placement problem.

For ordinary Pods, Kubernetes supplies a different model: **each Pod gets its own cluster-wide IP address and network namespace**. Containers in that Pod share its network namespace, including IP and port space, and can communicate through `localhost`. Separate Pods can use the same listening port on their separate addresses. [S1]

## The visual model

![Pod networking: containers in one ordinary Pod share localhost and port space; separate Pods have separate IPs, and the network implementation connects them across Nodes.](../diagrams/13-pod-networking.png)

[Full-size diagram](../diagrams/13-pod-networking.png) · [Vector SVG](../diagrams/13-pod-networking.svg) · [Editable frame](../diagrams/13-pod-networking.excalidraw)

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

Prerequisite: the local cluster from [Lesson 07](07-local-cluster-kubectl.md). From the repository root, source the helper in each terminal; it supplies the lab's dedicated kubeconfig and context:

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

The direct HTTP request returns the selected backend Pod's hostname. The Pods run on the single kind Node, so this does not verify cross-node networking or public Pod reachability. [Recorded checks](../labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Services, load balancing, and networking](https://kubernetes.io/docs/concepts/services-networking/) — Pod network model, shared namespace, transport, service and implementation boundaries.
- **[S2]** [Cluster networking](https://kubernetes.io/docs/concepts/cluster-administration/networking/) — address ranges, runtime networking, CNI, and implementation choices.
- **[S3]** [Pods](https://kubernetes.io/docs/concepts/workloads/pods/) — shared execution and networking unit.

**Next:** [Services and EndpointSlices](14-services-endpointslices.md) — keep an access point stable while backend Pod identities change.
