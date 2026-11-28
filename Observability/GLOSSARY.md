# Reliability, Observability & SRE — Glossary

The canonical language for this workspace. Every lesson adheres to these terms. The glossary grows
as you *demonstrate* understanding — it is a record of compressed knowledge, not a dictionary to
pre-read. (The terms below are the bedrock nouns Lesson 01 defines precisely.)

## Terms

**Reliability**:
Whether a service does what its users need, *often enough*, measured from the user's point of view —
not whether the servers are "up". Managed as an explicit, quantified target, never as an aspiration.
_Avoid_: Uptime, availability (uptime is one narrow proxy; availability is one *kind* of SLI)

**SLI (Service Level Indicator)**:
A carefully defined quantitative measure of one aspect of the service as users experience it —
e.g. the proportion of requests that succeed under 300 ms. Usually a *good-events ÷ valid-events* ratio.
_Avoid_: Metric (an SLI is a *user-facing* metric chosen to proxy happiness, not any raw number)

**SLO (Service Level Objective)**:
A target value or range for an SLI over a window — e.g. "99.9% of checkout requests succeed over 30
days". The internal goal the team engineers toward and defends.
_Avoid_: SLA, uptime target (an SLO has no external penalty; see SLA)

**SLA (Service Level Agreement)**:
An explicit contract with users that attaches a *consequence* (a refund, a penalty) to meeting or
missing an SLO. The five-second test: *"what happens if it's missed?"* — no consequence ⇒ it's an SLO.
_Avoid_: SLO (the SLA is the *promise with teeth*; the SLO is the internal target beneath it)

**Error budget**:
The allowed unreliability implied by an SLO: `1 − SLO`. A 99.9% SLO grants a 0.1% budget of failed
work per window — a currency you *spend* on releases, risk, and change.
_Avoid_: Downtime allowance (it covers any failed work, not only time down)

**Nines**:
Shorthand for an availability SLO by its leading digits — "three nines" = 99.9%, "four nines" =
99.99%. Each extra nine is ~10× less allowed failure, at steeply rising cost.
_Avoid_: Percent uptime (say the nines; tie them to budget minutes, not vague "high availability")

**Valid events**:
The events an SLI holds the service accountable for — real user attempts — forming the SLI
denominator. Excludes what you don't own: malformed requests, health checks, synthetic probes, and
(by default) client-side 4xx.
_Avoid_: Total requests (only the events you're accountable for count)

**Good events**:
The valid events that met the bar — succeeded (2xx/3xx) or were fast enough. The SLI numerator.
_Avoid_: Successful requests ("good" also covers latency and other SLIs, not just success)

### Kubernetes telemetry pipeline (Lessons 17–24)

**Telemetry pipeline (four stages)**:
The path telemetry takes from code to a responder: **Instrument** (inside the pod) → **Collect & enrich** (OTel Collector) → **Store by signal shape** (Prometheus, Loki, Tempo) → **Correlate & visualize** (Grafana). Each stage can drop, duplicate or mislabel data.
_Avoid_: "The monitoring stack" (it hides which stage failed)

**OTLP**:
The OpenTelemetry Protocol: one wire format for traces, metrics and logs, over gRPC (:4317) or HTTP/protobuf (:4318).
_Avoid_: Treating it as a storage format (backends translate it on ingest)

**traceparent**:
The W3C Trace Context header `00-<trace-id>-<parent-span-id>-<flags>` that carries trace identity across process boundaries.
_Avoid_: Calling any request ID a trace ID (only this header joins spans into one trace)

**Collector agent / gateway**:
The agent is a per-node DaemonSet that reads pod log files and adds Kubernetes metadata. The gateway is a replicated Deployment that receives whole traces (routed by trace ID) to tail-sample and export them.
_Avoid_: One Collector tier doing both (it cannot see pod IPs and whole traces at once)

**k8sattributes**:
The Collector processor that maps the sender's pod IP or UID to namespace, pod, deployment and node names using the Kubernetes API.
_Avoid_: Setting these names by hand in every app

**Tail sampling**:
Deciding whether to keep a trace after its spans have arrived, for example keeping all errors, all slow traces and 10% of the rest.
_Avoid_: Head sampling (decided at the first span, before you know whether the trace is interesting)

**Exemplar**:
A sample trace ID attached to one histogram bucket observation, so a metric point links to a concrete trace.
_Avoid_: A trace ID label (that creates a series per request)

**Structured metadata (Loki)**:
Per-line key–values stored next to a log line but not indexed as stream labels; where Loki keeps `trace_id`.
_Avoid_: Stream labels for unbounded IDs

**Signal shape**:
What a backend indexes and therefore what is cheap to ask: Prometheus indexes every label pair, Loki only stream labels, Tempo trace IDs and columnar attributes.
_Avoid_: "One database for everything"

**Correlation link**:
Grafana data-source configuration that turns a shared field (`trace_id`, `service.name`) into a click from one signal to another: exemplar → trace, trace → logs, log → trace, trace → metrics.
_Avoid_: Assuming correlation happens automatically

