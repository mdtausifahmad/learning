# 17 · NetworkPolicy: select, isolate, and allow

**Problem → directional isolation → allowed connections** · About 40 minutes

[Previous: external traffic](16-gateway-ingress.md) · [Learning journey](../README.md) · [Next: ConfigMaps](18-configmaps.md)

Canvas frame **17 · NetworkPolicy — select, isolate, allow**

**Analogy:** NetworkPolicy is like a directional guest list at a venue.

**Where it breaks:** Policy only has effect when the network implementation enforces it, and selectors define the covered endpoints.

**Web thread:** Decide which clients may reach the `web` Pods; an allowed label match is not authentication. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: reachable does not mean intended

The application now has useful network access. That does not imply every Pod should connect to it. Namespace organization, DNS names, and Service selectors describe scope and discovery; they do not automatically enforce the intended traffic boundaries.

**NetworkPolicy** expresses IP/port-level traffic rules for selected Pods. An implementation that supports NetworkPolicy must enforce those rules. Merely storing the API object is not proof that filtering occurs. [S1, S2]

## The visual model

![NetworkPolicy: destination Pods are selected, one ingress rule requires a matching namespace and Pod label, and three example clients have different allowed outcomes.](../diagrams/17-networkpolicy.png)

[Full-size diagram](../diagrams/17-networkpolicy.png) · [Vector SVG](../diagrams/17-networkpolicy.svg) · [Editable frame](../diagrams/17-networkpolicy.excalidraw)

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

Our [deny example](../labs/13-19-connectivity/deny-web-ingress.yaml) selects `app=net-web` for ingress and gives it an empty allow list:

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

The [allow example](../labs/13-19-connectivity/allow-labeled-client.yaml) includes:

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

Use the running network lab from [Lesson 13](13-pod-networking.md):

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

On an enforcing implementation, the deny policy blocks `client-other`; the additional allow policy admits only the matching client for the selected destination and port. [Recorded checks](../labs/13-19-connectivity/verification.json)

This does not certify every protocol, node path, NAT scenario, or future cluster configuration.

## Official sources

- **[S1]** [Network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) — directional isolation, additive semantics, selectors, exceptions, and implementation limits.
- **[S2]** [Declare NetworkPolicy](https://kubernetes.io/docs/tasks/administer-cluster/declare-network-policy/) — implementation prerequisite and traffic testing.
- **[S3]** [Kubernetes networking model](https://kubernetes.io/docs/concepts/services-networking/) — separation between APIs and network implementations.

**Next:** [ConfigMaps](18-configmaps.md) — deliver environment-specific settings independently of the application image.
