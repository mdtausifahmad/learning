# 35 · Metrics and alerts: samples to actionable signals

**Problem → measured outcomes → a verified response path** · About 40 minutes

[Previous: logs](34-logs.md) · [Learning journey](../README.md) · [Next: debugging](36-debugging.md)

Canvas frame **35 · Metrics & alerts — samples to actionable signals**

## 1 · The problem: Running Pods can serve failing requests

All `web` Pods are Running, yet users report errors. Logs show individual events, but we also need to see rates, latency, saturation and stalled progress over time. An operator cannot continuously query every Pod manually.

**Metrics** summarize measured behavior as numeric samples. An **alerting pipeline** evaluates an operational policy over those samples and routes a useful notification. Instrumentation, collection, storage, rule evaluation and delivery are distinct capabilities. [S1–S3]

**Analogy:** Instruments measure a building's condition; an alarm system interprets readings and calls the right responder.

**Where it breaks:** A silent alarm may mean a quiet building, a broken sensor, a broken evaluator or a failed notification route.

**Web thread:** Kubernetes resource usage helps explain capacity. HTTP success, duration and useful progress help explain the application outcome. Neither substitutes for the other.

## The visual model

![Resource metrics flow through a provider and the Metrics API to kubectl top or autoscaling, while a separate monitoring pipeline collects application and component metrics, evaluates rules and sends notifications.](../diagrams/markdown/35-metrics-alerts.png)

[Full-size diagram](../diagrams/markdown/35-metrics-alerts.png) · [Vector SVG](../diagrams/35-metrics-alerts.svg) · [Editable frame](../diagrams/35-metrics-alerts.excalidraw)

## 2 · Separate the two pipelines

| Pipeline | Typical role | What its presence does not prove |
| --- | --- | --- |
| Kubelet resource measurements → Metrics Server or another provider → `metrics.k8s.io` | Recent CPU/memory usage for `kubectl top` and resource autoscaling | Long-term history, application SLOs, alert evaluation or notification |
| Application/component metric endpoints → collector → time-series storage → evaluator → notification route | Operational trends, application outcomes and alert policies | Correct measurement, complete collection or successful notification delivery |

Metrics Server is a separately deployed resource-metrics component, not a full monitoring system. Kubernetes components expose metrics, but installing Kubernetes does not choose and configure the entire application-monitoring stack. [S1–S3]

**Version note, checked 22 November 2026:** official documentation marks Metrics API v1 stable in Kubernetes v1.37; current kubectl can consume v1 and v1beta1. The HPA documentation still says its resource-metrics consumer needs `metrics.k8s.io/v1beta1`. A provider working for `top` is therefore not sufficient evidence of HPA API compatibility. Recheck the installed versions rather than copying that compatibility assumption indefinitely. [S3, S4]

## 3 · Choose a measurement that answers a question

The public [lab server](../labs/30-38-operations/app.py) exposes original teaching instrumentation:

| Measurement | Type and interpretation | Limit |
| --- | --- | --- |
| `course_http_requests_total{route,code}` | Counter of completed application handlers | Resets per process; client receipt can differ from server completion |
| `course_request_duration_seconds_sum` / `_count` | Aggregate duration and completed handler count | A mean does not reveal a tail percentile |
| `course_inflight_requests` | Gauge of active handlers | A low number can reflect low traffic or broken admission |
| `course_last_success_timestamp_seconds` | Time of latest successful handler completion | Only meaningful with expected traffic and clock assumptions |

Routes use bounded names such as `root`, `slow` and `fail`; raw URLs or user identifiers would create unbounded label sets. Health and metrics endpoints are excluded from the business-request counter so probe traffic does not mask application inactivity. These are course instrumentation choices, not Kubernetes defaults.

For a steady observation window, a mean duration is `change in duration sum / change in count`, provided count increased. Handle process resets in the chosen monitoring system. Do not average per-Pod averages without weighting by count, and do not derive a p99 from these sum/count samples.

## 4 · Lab: prove exposition, then identify the missing consumers

Run [shared setup](../labs/30-38-operations/README.md), then:

```bash
source labs/30-38-operations/env.sh
METRIC_POD="$(course_ops_pod web)"
METRIC_IP="$(k -n operations-lab get pod "$METRIC_POD" -o jsonpath='{.status.podIP}')"
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/metrics"
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/"
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/fail"
# /fail intentionally returns HTTP 500 and wget reports failure.
k -n operations-lab exec client -- wget -qO- "http://$METRIC_IP:8080/metrics"
k -n operations-lab top pods
k get apiservices
```

Using the same Pod IP avoids comparing counters from different replicas. `top` is expected to fail in the recorded environment because the resource-metrics provider is absent. Successful `/metrics` output does not install that provider or a scraper.

```bash
python3 scripts/verify-operation-lessons.py --section metrics_alerts
```

The verifier records a counter increase of six from five successful requests and one intentional failure. It also verifies duration/in-flight exposition and records provider discovery. It does not evaluate alert rules or send notifications.

## 5 · Turn signals into operational policies

The following are **illustrative course policies**, written as pseudocode requirements for a future monitoring stack. Thresholds are examples to calibrate against workload objectives; they are not Kubernetes built-in rules or tested notifications.

| Question | Example policy | Action and no-data handling |
| --- | --- | --- |
| Are users receiving failures? | Completed 5xx / completed requests > 5% over five minutes, with at least 100 requests | Investigate release/dependency changes; missing samples get a separate telemetry signal |
| Are requests slowing down? | Mean handler duration > 0.5 seconds over five minutes with sufficient traffic | Examine saturation and dependencies; add a histogram before making percentile claims |
| Is the serving path working end to end? | A synthetic request through the real entry point fails three consecutive checks | Trace DNS, routing and application outcome; alert on missing checker results too |
| Is expected work stalled? | No successful completion for two minutes while a known synthetic probe is scheduled every ten seconds | Check freshness and backlog; distinguish idle demand from missing collection |
| Is the evidence pipeline alive? | Expected target or collector sample absent for two minutes | Route to the monitoring owner; test the notification path independently |

Each actionable alert needs an owner, urgency, diagnostic context and a runbook. Test a known failure through **measurement → stored sample → evaluated rule → delivered notification → resolved state**. The fixture's `last_success` value can support a freshness experiment, but real client receipt and business completion need stronger signals.

## 6 · Tradeoffs and prediction

Sampling and evaluation windows introduce detection delay. High-cardinality labels increase cost. Low thresholds can create noisy alerts; long windows can miss short severe failures. Application outcomes, saturation and telemetry health give complementary evidence. [S1, S2]

At staff level, decide what warrants waking someone up, what can wait for a ticket, and what evidence proves the system is doing useful work. A dashboard full of healthy infrastructure counters can coexist with a stalled business workflow.

1. Does a working `kubectl top` prove alert notifications are configured?
2. Can zero observed errors mean the collector stopped?
3. Can sum/count metrics establish p99 latency?
4. Is a freshness threshold meaningful without an expected source of work?

<details>
<summary>Check your reasoning</summary>

1. No. They are different consumers and pipelines.
2. Yes. Missing data must have an explicit interpretation.
3. No. They support a mean, not the distribution needed for a percentile.
4. Usually not. Establish expected traffic or use a known synthetic operation.

</details>

## Expected result and observed scope

On **22 November 2026**, six requests increased the counter by six, including one intentional error. Duration and in-flight metrics were exposed. No Metrics API provider was registered and `kubectl top` failed. No scraper, long-term store, alert evaluator or notification route was installed or tested. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Observability](https://kubernetes.io/docs/concepts/cluster-administration/observability/) — metrics, logs, traces and monitoring roles.
- **[S2]** [System metrics](https://kubernetes.io/docs/concepts/cluster-administration/system-metrics/) — component metric endpoints and metric stability.
- **[S3]** [Resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) — measurements, provider and Metrics API versions.
- **[S4]** [Horizontal Pod autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) — current resource-metrics consumer compatibility.

**Next:** [Debugging](36-debugging.md) — use the architecture to turn a symptom into a testable hypothesis.
