# 40 · Canary release: expose a subset, learn, decide

**Problem → limited exposure → evidence-based promotion** · About 40 minutes

[Previous: strategy selection](39-deployment-strategies.md) · [Learning journey](../README.md) · [Next: blue/green releases](41-blue-green.md)

Canvas frame **40 · Canary release — expose a subset, learn, decide**

## 1 · The problem: a healthy process can still be a bad release

The new `web` version passes startup and readiness checks but may fail for real inputs. Replacing the entire fleet immediately increases the impact of an undiscovered regression. Testing only an isolated candidate may miss realistic dependencies and traffic.

A **canary release** keeps a stable version while exposing a candidate to a limited subset of relevant traffic or work. Observe both, then explicitly promote, hold or abort. Kubernetes supports independent versioned Deployments; exposure and analysis require additional choices. [S1, S2]

**Analogy:** Trial a new checkout process at a small number of counters while keeping the current process available.

**Where it breaks:** A counter's customers may not represent everyone. Both versions may also depend on the same payment system.

**Web thread:** The Deployment creates candidate capacity; selectors identify versions; the traffic implementation chooses exposure; the release owner decides whether observed behavior justifies expansion.

## The visual model

![An implemented router sends illustrative 95:5 traffic weights to stable and canary Services, each selecting its own Deployment, while promotion uses a separate observation loop.](../diagrams/markdown/40-canary-release.png)

[Full-size diagram](../diagrams/markdown/40-canary-release.png) · [Vector SVG](../diagrams/40-canary-release.svg) · [Editable frame](../diagrams/40-canary-release.excalidraw)

## 2 · Create candidate capacity without confusing its owner

The [fixture](../labs/39-44-delivery/canary.yaml) contains separate `web-stable` and `web-canary` Deployments with non-overlapping version selectors. Both label Pods `app: web`, but use `release: stable` or `release: canary` to distinguish them.

Three Services make the selection choices visible:

| Service | Selector | Intended set |
| --- | --- | --- |
| web-stable | app=web, release=stable | Stable ready backends |
| web-canary | app=web, release=canary | Candidate ready backends |
| web-shared | app=web | Both versions' eligible backends |

Labels connect sets; ownership remains with the appropriate workload controllers. Keep Deployment selectors separate so controllers do not contend over the same intended set. [S1–S3]

A plain Service does not offer a per-version weight field. Using nine stable Pods and one candidate Pod behind a broad selector is a **coarse capacity-ratio approach**, not a promise of exactly 10% of user requests. Connections, affinity, topology, implementation and workload behavior affect observed distribution. [S2]

## 3 · An explicit router separates traffic share from replica share

An implemented Gateway API HTTPRoute can refer to separate Services with relative weights. In this example:

```yaml
backendRefs:
- name: web-stable
  port: 80
  weight: 95
- name: web-canary
  port: 80
  weight: 5
```

The candidate's configured share is `5 / (95 + 5)` for the matching weighted route. The numbers are proportional weights; they do not have to sum to 100. They do not guarantee that exactly five of every hundred observed requests, users or existing connections reach the candidate. [S4]

The [complete route example](../labs/39-44-delivery/weighted-route.example.yaml) needs Gateway API CRDs, a supported implementation, a usable Gateway and the referenced Services. A YAML file alone does not enforce traffic. The diagram shows this implemented-router case; the optional local cluster exercise below tests selector membership instead.

Cohort matching can be useful when a particular representative group should see the candidate. Define the cohort and its limitations deliberately; a convenient internal test header is not automatically representative customer evidence. [S4]

## 4 · The missing part: a promotion contract

An illustrative course policy is:

1. Hold when either version has fewer than 100 samples or stale/missing evidence.
2. Abort when candidate error rate exceeds 2%, or exceeds stable by more than one percentage point.
3. Otherwise mark the candidate **eligible for review**, then consider latency, useful outcomes and other release constraints before promotion.

These thresholds are original teaching policy, not a Kubernetes default, statistical proof or an installed analysis controller. The [offline verifier](../scripts/verify-delivery-lessons.py) exercises examples where evidence is insufficient, stale, regressed or within the policy.

Choose an observation window and comparable traffic. A candidate with zero failures among twenty requests can still conceal a rare defect. If both versions fail because a shared database is down, a simple candidate-versus-stable difference can hide severe absolute impact. Keep both absolute outcome and relative-regression checks in the operating design.

## 5 · Lab: inspect membership, then reason about exposure

The [shared lab](../labs/39-44-delivery/README.md) explains prerequisites and the unavailable-API observation. These cluster commands are provided for when the dedicated course cluster is running; they were **not run in this batch**.

```bash
sh labs/39-44-delivery/prepare.sh
source labs/39-44-delivery/env.sh
k -n delivery-lab get deployments,pods,services
k -n delivery-lab get endpointslices -l kubernetes.io/service-name=web-shared -o yaml
k -n delivery-lab exec delivery-client -- wget -qO- http://web-stable.delivery-lab.svc/
k -n delivery-lab exec delivery-client -- wget -qO- http://web-canary.delivery-lab.svc/
k -n delivery-lab exec delivery-client -- sh -c \
  'for i in $(seq 12); do wget -qO- http://web-shared.delivery-lab.svc/; done'
```

The fixture has two stable replicas and one candidate. Inspect readiness and endpoint membership before interpreting responses. Twelve samples need not show both versions and cannot establish a precise traffic distribution.

To stop candidate eligibility at this coarse shared Service boundary, select stable explicitly:

```bash
k -n delivery-lab patch service web-shared --type=merge \
  -p='{"spec":{"selector":{"app":"web","release":"stable"}}}'
```

This is a selector change, not a weighted canary-controller abort. Direct candidate access and candidate background work are separate. Re-running prepare restores the fixture's broad shared selector.

The offline check runs without a cluster:

```bash
python3 scripts/verify-delivery-lessons.py
```

## 6 · Tradeoffs and related solutions

| Gap | Implication | Related approach |
| --- | --- | --- |
| Small or biased traffic sample | Passing evidence may not generalize | Longer/comparable observations and workload-specific tests |
| Candidate side effects escape the HTTP router | Low request share may still have broad impact | Idempotency, queue/work partitioning and dependency controls |
| More versions and routing states | More operating complexity | Explicit ownership, automation and a recorded release plan |
| Traffic routed back | Committed data or emitted messages remain | Compatibility and an application recovery plan |
| Missing telemetry | The gate cannot justify promotion | Monitoring-pipeline freshness and hold behavior |

At staff level, identify the unit whose impact you are limiting. A percentage on a dashboard is insufficient without a defined population, time window, shared-dependency analysis and decision owner.

## 7 · Predict before checking

1. Does one candidate among ten Pods guarantee 10% of requests?
2. Does creating the candidate Deployment automatically begin a weighted rollout?
3. Should missing metrics be treated as zero errors?
4. Does routing back undo candidate writes?

<details>
<summary>Check your reasoning</summary>

1. No. Replica share and measured request share differ.
2. No. Capacity, routing and promotion are separate controls.
3. No. Hold and diagnose missing evidence.
4. No. External effects have their own recovery contract.

</details>

## Evidence and limits

On **28 November 2026**, selector-membership and promotion-policy **models** passed offline. No requests, weighted Gateway implementation or live promotion were tested because the course API was unavailable. [Recorded checks](../labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — separate versioned Deployments and controller selectors.
- **[S2]** [Services](https://kubernetes.io/docs/concepts/services-networking/service/) — selectors, backends and traffic behavior.
- **[S3]** [Labels and selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) — set membership and selection.
- **[S4]** [Gateway API traffic splitting](https://gateway-api.sigs.k8s.io/guides/user-guides/traffic-splitting/) — weights, backend references and matching examples.

**Next:** [Blue/green releases](41-blue-green.md) — prepare a separate target before moving ordinary traffic.
