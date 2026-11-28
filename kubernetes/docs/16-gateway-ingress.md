# 16 · External traffic with Gateway API and Ingress

**Problem → declarations → controller-managed traffic entry** · About 40 minutes

[Previous: DNS](15-dns.md) · [Learning journey](../README.md) · [Next: NetworkPolicy](17-networkpolicy.md)

Canvas frame **16 · External traffic — Gateway API & Ingress**

**Analogy:** A Gateway is like a building entrance with a route plan interpreted by facilities staff.

**Where it breaks:** API declarations do not themselves create a listener or data plane.

**Web thread:** The `web` route needs both recorded intent and a working controller-managed entry point. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: internal discovery is not external access

Our clients inside Kubernetes can resolve and reach `web`. An outside browser still needs a reachable address, a listener, and a rule mapping its hostname/path to the application. HTTPS also needs an appropriate certificate and termination design.

Port forwarding is useful for a temporary experiment, but depends on the local client process. A Service of type LoadBalancer can request an implementation-provided external entry point. For richer routing, **Gateway API** and **Ingress** declare how an installed controller should configure traffic-handling infrastructure. [S1, S2]

The Kubernetes project recommends Gateway API for new routing designs. Ingress remains a stable API with stability guarantees, but its feature set is frozen. That does not make every Ingress installation stop working; it means new API capabilities develop elsewhere. [S1]

## The visual model

![External traffic diagram: GatewayClass, Gateway, and HTTPRoute references are compared with IngressClass and Ingress; a separate controller-managed proxy or load balancer carries actual traffic to backends.](../diagrams/16-gateway-ingress.png)

[Full-size diagram](../diagrams/16-gateway-ingress.png) · [Vector SVG](../diagrams/16-gateway-ingress.svg) · [Editable frame](../diagrams/16-gateway-ingress.excalidraw)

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

This local lab checks API prerequisites and Ingress schema validation only; it does not test a working external route. It provides [Gateway templates](../labs/13-19-connectivity/gateway-example.yaml) and an [Ingress example](../labs/13-19-connectivity/ingress-example.yaml). Their `example` class/controller names are placeholders. A real platform should supply the appropriate class and implementation settings.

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

Gateway API discovery shows whether its CRDs are installed; the Ingress example can be checked against the built-in schema with server-side dry run. Neither check demonstrates external routing. [Recorded checks](../labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) and [Ingress controllers](https://kubernetes.io/docs/concepts/services-networking/ingress-controllers/) — routing, implementation requirements, and frozen API status.
- **[S2]** [Kubernetes Gateway API overview](https://kubernetes.io/docs/concepts/services-networking/gateway/) — API roles and traffic entry concepts.
- **[S3]** [Gateway API resource model](https://gateway-api.sigs.k8s.io/docs/concepts/api-overview/) — classes, Gateways, Routes, attachment, and roles.
- **[S4]** [HTTP routing](https://gateway-api.sigs.k8s.io/guides/http-routing/) and [cross-namespace routing](https://gateway-api.sigs.k8s.io/guides/multiple-ns/) — concrete object relationships and delegation.
- **[S5]** [Gateway API specification](https://gateway-api.sigs.k8s.io/references/spec/) — status conditions, ReferenceGrant, and resource field contracts.

**Next:** [NetworkPolicy](17-networkpolicy.md) — control permitted Pod connections independently of whether a route has been declared.
