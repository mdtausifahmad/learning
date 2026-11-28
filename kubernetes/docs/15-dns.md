# 15 · DNS: names to network targets

**Problem → discovery → separate lookup from transport** · About 30 minutes

[Previous: Services and EndpointSlices](14-services-endpointslices.md) · [Learning journey](../README.md) · [Next: external traffic](16-gateway-ingress.md)

Canvas frame **15 · DNS — names to network targets**

**Analogy:** DNS is like a phone book that resolves a name to an address.

**Where it breaks:** Looking up a number does not place or complete the call.

**Web thread:** Resolve `web` by name, then diagnose its network and application path separately. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: clients need a meaningful target

A Service gives `web` a stable virtual IP for its lifetime, but distributing that numeric address through every application's configuration is inconvenient. For headless workloads, the endpoint set itself changes.

Cluster DNS publishes records based on Kubernetes resources. A client can ask for a Service by name, receive the appropriate answer, and then connect using the network. **DNS resolution and application traffic are separate exchanges.** [S1, S2]

## The visual model

![DNS diagram: a Pod resolver queries cluster DNS, which observes resource records; the client then connects separately to the returned Service or endpoint addresses.](../diagrams/15-dns.png)

[Full-size diagram](../diagrams/15-dns.png) · [Vector SVG](../diagrams/15-dns.svg) · [Editable frame](../diagrams/15-dns.excalidraw)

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

The normal Service's A answer contains its ClusterIP, the headless answer contains ready backend Pod addresses, and the qualified cross-namespace request reaches the application. [Recorded checks](../labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/) — name forms, search behavior, record types, policies, and configuration.
- **[S2]** [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — headless and ExternalName semantics.
- **[S3]** [Debugging DNS resolution](https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/) — resolver, DNS components, and diagnostic steps.

**Next:** [external traffic with Gateway API and Ingress](16-gateway-ingress.md) — give external clients a reachable, controller-managed entry point.
