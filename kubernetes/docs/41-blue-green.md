# 41 · Blue/green releases: prepare, validate, switch

**Problem → separate preparation → deliberate entry cutover** · About 35 minutes

[Previous: canary release](40-canary-release.md) · [Learning journey](../README.md) · [Next: Helm charts](42-helm-charts.md)

Canvas frame **41 · Blue/green releases — prepare, validate, switch**

## 1 · The problem: preparation should finish before broad exposure starts

`web` needs a new version with configuration and dependency changes. We want to start and inspect the target fleet before ordinary traffic uses it, then retain the old fleet briefly as a possible recovery target.

**Blue/green** uses two application environments: blue currently serves the active entry; green is prepared and tested separately. Promotion changes the entry's desired target. In this lesson, separate Deployments and Service selectors compose the pattern from Kubernetes primitives. There is no built-in blue/green Deployment strategy enum value. [S1–S3]

**Analogy:** Prepare and inspect a new shop before changing the sign that directs customers there.

**Where it breaks:** Customers already inside the old shop do not teleport. Both shops may also share a stock system that the move does not restore.

**Web thread:** Workload creation, readiness, preview routing, active routing, old connection draining and eventual retirement are separate milestones.

## The visual model

![The active Service selects blue before promotion and green afterward; a separate preview Service can reach green first. Old connections and shared data remain separate concerns.](../diagrams/markdown/41-blue-green.png)

[Full-size diagram](../diagrams/markdown/41-blue-green.png) · [Vector SVG](../diagrams/41-blue-green.svg) · [Editable frame](../diagrams/41-blue-green.excalidraw)

## 2 · Make each boundary visible

| Resource | Purpose | Important boundary |
| --- | --- | --- |
| Deployment web-blue | Keep old application capacity available | Its selector identifies blue Pods only |
| Deployment web-green | Prepare target capacity | It must become Ready and pass meaningful preview checks |
| Service web-active | Stable ordinary entry | Selector changes blue → green during promotion |
| Service web-preview | Reach green before promotion | Preview access does not verify the entire active entry path |

The [fixture](../labs/39-44-delivery/blue-green.yaml) uses `app: bg-web` plus a `release` label, so it is separate from the canary fixture. Each environment has one replica for a small local exercise. Real capacity planning must account for enough green serving capacity, blue overlap, agent overhead and shared dependencies.

Services select Pods through labels and expose changing backends through EndpointSlices. Forwarding behavior is implemented by the cluster data plane. Changing a Service selector changes intended backend membership; it does not synchronously rewrite every connection across every component. [S2, S3]

## 3 · Promote in stages

1. **Prepare:** create green while blue serves; validate image identity, configuration adoption, dependency access and placement.
2. **Preview:** test useful operations through the preview path. Explain how preview differs from ordinary traffic, identity and load.
3. **Cut over:** change the active entry's selector or an appropriate router target, then observe propagation and test the active path.
4. **Retain and retire:** keep blue only while it is a valid recovery target. Drain old work before removing old capacity.

Readiness helps determine backend eligibility; it does not prove business correctness. Retaining old Pods also does not make them compatible with database changes made after promotion. [S1, S2]

For existing HTTP keep-alive sessions, WebSockets or long-running streams, define whether old connections drain, expire or reconnect. A selector patch alone is not a complete protocol-draining design. Connect this to [graceful termination](32-graceful-termination.md).

## 4 · Lab: preview, patch and verify the original entry

These commands are a **runnable cluster exercise, unrun in this batch**. Start the dedicated local cluster as described in [Lesson 07](07-local-cluster-kubectl.md), then use [shared setup](../labs/39-44-delivery/README.md):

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

The fixtures and selectors were parsed and reviewed offline on **28 November 2026**. The course API was unavailable, so live cutover, request behavior, connection draining and route-back were not executed. These are expected lab observations, not claimed results. [Verification record](../labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — independent workloads and replacement strategies.
- **[S2]** [Services](https://kubernetes.io/docs/concepts/services-networking/service/) — selectors, EndpointSlices and forwarding responsibilities.
- **[S3]** [Labels and selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) — the selection mechanism used in the exercise.

**Next:** [Helm charts](42-helm-charts.md) — package related resource intent without confusing packaging with traffic strategy.
