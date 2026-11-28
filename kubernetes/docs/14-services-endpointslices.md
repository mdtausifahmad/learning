# 14 · Services and EndpointSlices: stable entry, changing backends

**Problem → access contract → backend discovery and forwarding** · About 35 minutes

[Previous: Pod networking](13-pod-networking.md) · [Learning journey](../README.md) · [Next: DNS](15-dns.md)

Canvas frame **14 · Services & EndpointSlices — stable entry, changing backends**

**Analogy:** A Service is like a reception number that stays useful while staff members change.

**Where it breaks:** Kubernetes forwarding and endpoint selection are implemented by cluster networking, not a receptionist answering each request.

**Web thread:** Keep one stable entry for the changing `web` Pod set. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: the address we discovered can disappear

Direct Pod requests work. Then a ReplicaSet replaces a Pod, and clients holding its old IP become stale. Maintaining a central list by hand moves workload lifecycle complexity into every client.

A **Service** declares an access abstraction for a workload. For an ordinary selector-based Service, controllers maintain **EndpointSlices** describing its backend endpoints. A service-proxy implementation watches the relevant API records and configures forwarding. A client can keep using the Service while backend membership changes. [S1, S2, S3]

## The visual model

![Service and EndpointSlice diagram: API records describe a virtual IP and discovered backends; a separate Node data plane forwards client traffic to eligible Pod endpoints.](../diagrams/14-services-endpointslices.png)

[Full-size diagram](../diagrams/14-services-endpointslices.png) · [Vector SVG](../diagrams/14-services-endpointslices.svg) · [Editable frame](../diagrams/14-services-endpointslices.excalidraw)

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

Prepare the shared lab from [Lesson 13](13-pod-networking.md), then inspect:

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

The Service IP remains stable while the replacement Pod receives a new UID and the EndpointSlices converge to the ready backend set. [Recorded checks](../labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — selectors, ports, Service forms, and legacy Endpoints deprecation.
- **[S2]** [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) — endpoint state, discovery, and conditions.
- **[S3]** [Virtual IPs and Service proxies](https://kubernetes.io/docs/reference/networking/virtual-ips/) and [networking model](https://kubernetes.io/docs/concepts/services-networking/) — implementation and forwarding boundary.

**Next:** [DNS](15-dns.md) — resolve an application name, then establish the separate network connection.
