# 51 · SLOs: turn user outcomes into an operating budget

**Problem → measured user outcome → reliability decisions** · About 45 minutes

[Previous: capacity and cost](50-capacity-cost.md) · [Learning journey](../README.md) · [Next: platform interfaces and ownership](52-platform-interfaces-ownership.md)

Canvas frame **51 · SLOs — turn user outcomes into an operating budget**

## 1 · The problem: healthy Pods can still disappoint users

All `web` replicas are Ready and CPU looks normal, yet customers cannot complete their operation. A dependency returns errors or responses miss the useful latency threshold. Infrastructure signals help diagnose this, but they do not directly define whether the service fulfilled the user's need.

A **service level indicator (SLI)** measures a chosen service outcome. A **service level objective (SLO)** sets a target over a defined window. Its **error budget** expresses the tolerated fraction or count of bad outcomes. These give teams a shared basis for release, capacity and recovery decisions. [S1]

**Analogy:** Judge a delivery service by orders delivered correctly and on time.

**Where it breaks:** The percentage means little until you define which orders count, what “on time” means and where the observation occurs. A Kubernetes readiness probe is not automatically the user's SLI.

**Web thread:** Pick one user operation, then measure at a boundary that can observe its success. Use internal metrics to explain failures and support early detection, while keeping the user objective explicit.

## The visual model

![One million eligible requests with a 99.9 percent target allow 1000 bad events; a healthy monthly ratio can coexist with high current error-budget burn.](../diagrams/markdown/51-slos.png)

[Full-size diagram](../diagrams/markdown/51-slos.png) · [Vector SVG](../diagrams/51-slos.svg) · [Editable frame](../diagrams/51-slos.excalidraw)

## 2 · Architecture fit: from an operation to a decision

Trace user → external entry → Service/backend → `web` → required data/dependencies. Place measurement where the chosen outcome is visible. A server-only counter can miss failures before the server; a synthetic probe samples only its chosen journeys. State those coverage limits. [S1]

Kubernetes does not install your organization's SLO policy by creating a Deployment. The telemetry, evaluation, notification and operating decision paths from [metrics and alerts](35-metrics-alerts.md) need implementations and owners.

Define the SLI before selecting a target:

| Contract field | Example question |
| --- | --- |
| Operation and population | Which production `web` requests are eligible? |
| Good event | Must the request succeed, finish below a latency threshold, or satisfy both? |
| Measurement boundary | Does it observe what the user experienced? |
| Exclusions and retries | Which exclusions are justified, and do retries hide failed attempts? |
| Window and aggregation | Rolling 30 days? Per region or user cohort as well as globally? |
| Missing/low-volume data | What means unknown, and what independent signal detects telemetry loss? |
| Owner and action | Who responds, changes rollout policy and accepts an exception? |

For this lesson's arithmetic, eligible and bad counts are predefined synthetic inputs. They do not implement this measurement contract.

## 3 · Mechanism: compute budget in the SLI's own units

For a request-based success objective:

```text
SLI                 = good events / eligible events
allowed bad fraction = 1 - target
allowed bad events   = eligible events × allowed bad fraction
remaining budget     = allowed bad events - observed bad events
```

With **1,000,000 eligible requests**, **400 bad**, a **99.9% target** and a **30-day window**:

- Good events: 999,600; measured SLI: **99.96%**.
- Allowed bad events: **1000**.
- Remaining request error budget: **600**.

These are request counts. They cannot automatically be converted to downtime minutes: traffic varies, partial failures differ from total outages, and time-based SLIs use a different denominator. A rolling window also changes as older events leave it; its remaining budget is not a fixed prepaid balance. [S1]

Latency may require a separate SLI, for example the fraction of eligible operations below a chosen threshold. A success percentage alone does not establish acceptable latency or correctness.

## 4 · Detect rapid consumption before the whole window fails

Burn rate compares the current bad-event fraction with the fraction the objective allows:

```text
burn = observed bad fraction / allowed bad fraction
```

The current synthetic windows contain:

| Window | Bad / eligible | Bad fraction | Burn for a 99.9% target |
| --- | ---: | ---: | ---: |
| 1 hour | 200 / 10,000 | 2% | 20× |
| 5 minutes | 50 / 2,000 | 2.5% | 25× |

The five-minute events are a subset of the hour; that hour is a subset of the 30-day population. The monthly SLI can still be 99.96% while current burn is high.

The official SRE guidance uses multiple windows to balance detection, noise and reset behavior. This exercise chooses a **14.4× threshold in both the one-hour and five-minute windows**. Both values exceed it, so the model's gate fires. That is an illustrative policy informed by the official examples, not a universal default or an installed alert. [S2]

A burn value is a normalized error-rate comparison, not a forecast that traffic volume will remain constant. With no eligible events, this model returns **unknown** rather than 100% success. Real low-volume services may need additional strategies; telemetry absence needs a deliberate policy. [S2]

## 5 · Lab: predict the operating signal

```bash
python3 scripts/verify-staff-lessons.py --section slos
```

The script checks the SLI, request budget, both burn windows, the illustrative gate and the no-events result. It does not scrape a workload, evaluate production alert rules or deliver a page.

Use the [design worksheet](../labs/45-52-staff/design-review.md) to define one `web` journey. Decide what happens at rapid burn: who investigates, whether promotion pauses, what recovery path is available and who can approve an exception. Explain which independent evidence verifies that a responder receives an actionable notification.

## 6 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related mitigation |
| --- | --- | --- |
| Higher reliability target | More engineering, capacity and operating cost | Choose from user needs and dependency capability |
| Global aggregate SLI | Can hide one region or cohort's failures | Relevant segmented indicators and explicit objectives |
| Very short alert window | Faster detection but more noise | Suitable long/short windows and low-traffic treatment |
| Exclude hard-to-measure failures | Makes the ratio look healthier | Document coverage and improve measurement |
| Configure a rule | Does not prove a responder can act | Test evaluation, routing, delivery and runbook usefulness |

An error-budget policy is a team agreement about decisions, not a Kubernetes control loop by itself. Tie it to delivery owners, incident response and platform investment. Review targets and exclusions when real user evidence changes. [S1, S2]

## 7 · Predict before checking

1. Can monthly SLI 99.96% coexist with a 20× current burn rate?
2. What remains from the example request budget?
3. Does no traffic establish perfect availability?
4. Does an evaluated alert prove notification reached a responder?

<details>
<summary>Check your reasoning</summary>

1. Yes. They describe different windows and ratios.
2. 600 bad requests under this population and target.
3. No. The request ratio is undefined without eligible events; this model returns unknown.
4. No. Notification delivery and action are separate boundaries to verify.

</details>

## Evidence and limits

All synthetic calculations passed offline on **28 November 2026**. No telemetry collection, production SLO, live rule evaluation, notification delivery or operating policy enforcement was tested. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Google SRE Workbook: Implementing SLOs](https://sre.google/workbook/implementing-slos/) — SLIs, objectives, budgets, user focus and policy.
- **[S2]** [Google SRE Workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) — burn rates, multiple windows, low traffic and alert tradeoffs.

These are the publisher's official SRE materials. The arithmetic and chosen course policy are teaching examples.

**Next:** [Platform interfaces and ownership](52-platform-interfaces-ownership.md) — turn the supported capability and recovery responsibilities into an explicit contract.
