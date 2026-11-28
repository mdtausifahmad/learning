# Kubernetes observability pipeline — runnable example

A complete, working version of the pipeline taught in the
[Observability course](../../index.html): a Spring Boot service pair
instrumented by the OpenTelemetry Java agent, an OpenTelemetry Collector,
and Prometheus, Loki, Tempo and Grafana wired together so you can go from a
latency spike to the exact trace and its log lines in three clicks.

It runs two ways:

| Where                    | Directory   | What it demonstrates                                                                                                    |
| ------------------------ | ----------- | ----------------------------------------------------------------------------------------------------------------------- |
| Your laptop (Podman)     | `compose/`  | The whole signal path end to end: agent → OTLP → Collector → backends → Grafana correlations. Verified on every change. |
| A Kubernetes cluster     | `k8s/`      | The production shape: agent DaemonSet + gateway Deployment, filelog, `k8sattributes`, trace-ID load balancing, RBAC.  |

[Return to the Observability course](../../index.html)

## Contents

```text
k8s-observability/
├── app/                         Spring Boot 4.0 app: one jar, two services
│   ├── Containerfile            JRE 25 + pinned OTel Java agent (checksum-verified)
│   ├── pom.xml
│   ├── scripts/load.sh          curl load generator
│   └── src/main/java/dev/learning/shop/
│       ├── checkout/            POST /api/checkout → RestClient → payment; @Async audit; @WithSpan
│       └── payment/             POST /api/payments with injected failures and slow responses
├── compose/                     Local stack (podman compose)
│   ├── compose.yaml
│   ├── otel-collector.yaml      Single-tier Collector (gateway config minus K8s parts)
│   ├── prometheus.yaml          OTLP receiver settings, exemplars, out-of-order window
│   ├── rules/                   SLO recording rules + burn-rate alert; tests/ for promtool
│   ├── loki.yaml                Single binary, structured metadata on
│   ├── tempo.yaml               Monolithic, local disk, service-graph generator
│   └── grafana/                 Provisioned data sources (fixed UIDs) + RED dashboard
└── k8s/                         kubectl apply -k k8s/
    ├── kustomization.yaml
    ├── namespaces.yaml          shop, observability
    ├── shop/                    checkout + payment Deployments/Services, Downward API env
    ├── observability/
    │   ├── rbac.yaml            exactly what k8sattributes + load_balancing need
    │   ├── agent-daemonset.yaml Collector agent: hostPort OTLP, /var/log/pods, node-local state
    │   ├── gateway.yaml         2 replicas, headless + ClusterIP Services, PDB
    │   └── config/              copies of ../../assets/k8s/collector-{agent,gateway}.yaml
    └── backends/                Helm values for Prometheus, Loki, Tempo, Grafana
```

## Pinned versions

| Component                       | Version                                                          |
| ------------------------------- | ---------------------------------------------------------------- |
| Spring Boot                     | 4.0.10 (Java 21 bytecode; runs on the Temurin 25 JRE)            |
| OpenTelemetry Java agent        | 2.34.0 (`opentelemetry-instrumentation-annotations` 2.34.0)      |
| Base image                      | `docker.io/library/eclipse-temurin:25-jre-alpine`                |
| OpenTelemetry Collector contrib | `docker.io/otel/opentelemetry-collector-contrib:0.166.0`         |
| Prometheus                      | `docker.io/prom/prometheus:v3.16.0`                              |
| Loki                            | `docker.io/grafana/loki:3.7.11`                                  |
| Tempo                           | `docker.io/grafana/tempo:2.10.10`                                |
| Grafana                         | `docker.io/grafana/grafana:13.3.2`                               |

When you bump the agent, change `OTEL_AGENT_VERSION` **and** the `--checksum`
in `app/Containerfile`, and `otel-instrumentation.version` in `app/pom.xml`.

## Architecture

```mermaid
flowchart LR
  subgraph app["Application pods (namespace shop)"]
    C["checkout<br/>Spring Boot + OTel Java agent"]
    P["payment<br/>Spring Boot + OTel Java agent"]
    C -- "HTTP + traceparent" --> P
  end

  subgraph node["Every node"]
    LOGS[("/var/log/pods<br/>stdout as ECS JSON<br/>with trace_id")]
    A["Collector agent (DaemonSet)<br/>otlp + filelog<br/>memory_limiter → k8sattributes"]
  end

  subgraph gw["Gateway (Deployment, 2 replicas)"]
    G["Collector gateway<br/>memory_limiter → tail_sampling<br/>persistent sending_queue"]
  end

  C & P -- "OTLP traces + metrics<br/>http://NODE_IP:4318" --> A
  C & P -. "stdout" .-> LOGS
  LOGS -- "filelog" --> A
  A -- "traces: load_balancing<br/>routing_key traceID<br/>(headless Service)" --> G
  A -- "metrics + logs<br/>(ClusterIP Service)" --> G

  G -- "OTLP gRPC" --> T[("Tempo")]
  G -- "OTLP HTTP /otlp" --> L[("Loki")]
  G -- "OTLP HTTP /api/v1/otlp" --> M[("Prometheus")]
  T -- "service graph<br/>remote_write" --> M

  GF["Grafana"]
  M -- "exemplar trace_id → trace" --> GF
  T -- "trace → logs by trace_id" --> GF
  L -- "derived field trace_id → trace" --> GF
```

In the **Compose** stack the two Collector tiers collapse into one
`otel-collector` container, and logs travel over OTLP from the Java agent
instead of being tailed from files (there are no node log files to tail).

## The application

One jar, two services, selected by `SPRING_PROFILES_ACTIVE`:

| Service    | Endpoint              | Teaching points                                                                                                                                                                                                                    |
| ---------- | --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `checkout` | `POST /api/checkout`  | Calls payment through a `RestClient` built from the injected `RestClient.Builder` (CLIENT span + `traceparent` header injected by the agent). `@WithSpan` creates `checkout.price-cart` with `@SpanAttribute`. Adds `order.id` to the SERVER span. `@Async` audit log keeps the request's `trace_id`. Custom OTel API counter `shop.orders`. |
| `payment`  | `POST /api/payments`  | `PAYMENT_FAILURE_RATE` (default 0.05) returns HTTP 500 → ERROR span; `PAYMENT_SLOW_RATE` (default 0.05) sleeps `PAYMENT_SLOW_DELAY` (2s) → >1.5 s trace. Both are what the tail-sampling policies keep.                                                       |

The code depends only on the OpenTelemetry **API**. The agent, attached with
`-javaagent` in the `Containerfile`, supplies the SDK, auto-instrumentation,
exporters and the `trace_id`/`span_id`/`trace_flags` MDC keys that Spring
Boot's ECS structured logging writes into every JSON log line.

## Run it locally with Podman

Prerequisites: Java 21+, Maven 3.9+, Podman with `podman compose`. The stack
needs about 2 GiB of memory in the Podman machine.

```sh
cd Observability/examples/k8s-observability

mvn -f app/pom.xml package                 # builds app/target/shop.jar (runs 2 unit tests)
cd compose
podman compose up -d --build               # builds localhost/shop:1.0.0, starts 7 containers
../app/scripts/load.sh http://localhost:8080 120 4   # 2 minutes, 4 workers
```

| UI / API   | URL                     |
| ---------- | ----------------------- |
| Grafana    | <http://localhost:3000> (anonymous Admin) |
| Prometheus | <http://localhost:9090> |
| Tempo API  | <http://localhost:3200> |
| Loki API   | <http://localhost:3100> |
| checkout   | <http://localhost:8080/api/checkout> |

Stop and delete all data with `podman compose down -v`.

### Walk the correlation path in Grafana

1. Open **Dashboards → Shop → Shop — RED metrics, exemplars and logs**.
2. On **p99 latency**, the small diamonds are **exemplars**: individual
   requests that landed in a histogram bucket, each carrying a `trace_id`.
   Hover a high one (≈2 s, an injected slow payment) and click
   **Query with Tempo**.
3. The trace opens in a split view: `checkout` SERVER → `checkout.price-cart`
   (from `@WithSpan`) → CLIENT `POST` → `payment` SERVER, i.e. two services in
   one trace. Click the `payment` SERVER span to see the 2 s gap.
4. On any span, click **Logs for this span**. Grafana runs
   `{service_name="checkout"} | trace_id="<id>"` against Loki: the
   `checkout started`, `checkout completed` and `audit recorded` lines (the
   last from the `@Async` thread) all share the trace ID.
5. Go the other way: in the dashboard's **Logs** panel, expand an `error`
   line (`card processor rejected …`). Under *Fields*, the `trace_id` field has
   an **Open trace in Tempo** link (Loki derived field).
6. In **Explore → Tempo → Service Graph**, the `checkout → payment` edge is
   built by Tempo's metrics-generator and stored in Prometheus.

Useful queries in **Explore**:

```promql
# Rate, errors, duration — the metric names after Prometheus' OTLP translation
sum by (job) (rate(http_server_request_duration_seconds_count{http_route=~"/api/.*"}[1m]))
histogram_quantile(0.99, sum by (le, job) (rate(http_server_request_duration_seconds_bucket{http_route=~"/api/.*"}[1m])))
sum by (outcome) (rate(shop_orders_total[1m]))
```

```traceql
{ resource.service.name = "payment" && status = error }
{ duration > 1.5s }
{ span.order.id = "<order id from a log line>" }
```

```logql
{service_name="payment"} | detected_level="error"
{service_name=~"checkout|payment"} | trace_id="<trace id>"
```

### Alert on the checkout SLO

`compose/rules/shop-slo.rules.yaml` records the 5xx ratio of `/api/*` requests over
5m, 30m, 1h and 6h windows and fires `CheckoutErrorBudgetFastBurn` (`severity: page`) on the SRE
Workbook's multiwindow burn rates for a 99.9 % SLO. Prometheus loads it through
`rule_files` in `prometheus.yaml`. There is no Alertmanager, so the alert is visible in
Prometheus but not routed to a pager. Course lesson 23 explains the rules.

- Payment fails 5 % of requests by default, so checkout returns about 5 % 502s
  (50× burn). During `load.sh` the alert appears at
  <http://localhost:9090/alerts> within a few minutes.
- Set `PAYMENT_FAILURE_RATE` to `"0.0005"` in `compose.yaml` and run
  `podman compose up -d payment` to stay within budget.
- Unit-test the rules:

  ```sh
  cd compose/rules
  podman run --rm --entrypoint promtool -v "$PWD:/rules:ro,Z" \
    docker.io/prom/prometheus:v3.16.0 test rules /rules/tests/shop-slo.rules.test.yaml
  ```

The Kubernetes manifests do not install these rules; with the Helm chart, add
them under `serverFiles` in `values-prometheus.yaml`.

## Deploy to a Kubernetes cluster

The manifests target any conformant cluster (kind, k3d, EKS, GKE, AKS) with a
CNI that supports `hostPort` (kind and k3d do by default).

```sh
cd Observability/examples/k8s-observability

# 1. Image: build, then make it pullable by the cluster.
mvn -f app/pom.xml package
podman build -t localhost/shop:1.0.0 app/
#   kind:   podman save -o shop.tar localhost/shop:1.0.0 \
#             && kind load image-archive shop.tar && rm shop.tar
#   k3d:    k3d image import localhost/shop:1.0.0
#   EKS etc.: push to your registry, then
#           (cd k8s && kustomize edit set image localhost/shop=<registry>/shop:1.0.0)

# 2. Backends: see k8s/backends/README.md (four helm installs).

# 3. Collector tiers and the application.
kubectl apply -k k8s/
kubectl -n observability rollout status ds/otel-agent
kubectl -n observability rollout status deploy/otel-gateway
kubectl -n shop rollout status deploy/checkout deploy/payment

# 4. Load and Grafana.
kubectl -n shop port-forward svc/checkout 8080:8080 &
app/scripts/load.sh http://localhost:8080 120 4
kubectl -n observability port-forward svc/grafana 3000:80
#    Log in as admin; the chart generates the password:
kubectl -n observability get secret grafana \
  -o jsonpath='{.data.admin-password}' | base64 -d
```

### What the Kubernetes version adds

| Piece                                | File                                       | Demonstrates                                                                                                                                                                 |
| ------------------------------------ | ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Downward API env                     | `shop/*.yaml`                              | `k8s.pod.ip/name/uid`, `k8s.namespace.name` in `OTEL_RESOURCE_ATTRIBUTES`; `NODE_IP` for the endpoint. `$(VAR)` expansion requires the referenced vars to be declared first. |
| Node-local OTLP via `hostPort`       | `shop/*.yaml`, `agent-daemonset.yaml`      | Trade-off against a Service with `internalTrafficPolicy: Local` is written in the manifest.                                                                                 |
| Logs from stdout, not OTLP           | `shop/kustomization.yaml`                  | `OTEL_LOGS_EXPORTER=none`; the agent's `filelog` + `container` + `json_parser` + `trace_parser` operators turn ECS JSON lines into log records with real trace context.     |
| `k8sattributes`                      | `config/collector-agent.yaml`, `rbac.yaml` | ClusterRole limited to pods/namespaces/nodes and apps/replicasets (get, list, watch).                                                                                        |
| Trace-ID load balancing              | `gateway.yaml`, `rbac.yaml`                | Headless Service + namespaced Role on `discovery.k8s.io/endpointslices` for the `k8s` resolver.                                                                              |
| Tail sampling on the gateway         | `config/collector-gateway.yaml`            | errors, latency ≥ 1500 ms, 10 % baseline; possible only because every span of a trace reaches the same replica.                                                              |
| Persistent exporter queue            | `gateway.yaml`                             | `emptyDir` vs PVC/StatefulSet trade-off is written in the manifest.                                                                                                         |
| Memory safety                        | both Collector manifests                   | `limits.memory` + `memory_limiter` (percentages of that limit) + `GOMEMLIMIT` ≈ 80 %.                                                                                         |

## How it was verified

On Podman 6 (2 CPUs, 3.7 GiB VM) with the versions above:

- `mvn -f app/pom.xml package`: build and unit tests pass.
- `podman build` of `app/Containerfile`, including the agent checksum.
- All Collector configs: `otelcol-contrib validate` exit 0.
- `podman compose up -d`, 60 s of `load.sh`, then via HTTP APIs:
  Prometheus returned `http_server_request_duration_seconds_*` for `job`
  `checkout` and `payment` and exemplars for both from
  `/api/v1/query_exemplars`; an exemplar's `trace_id` fetched from Tempo
  contained `checkout` SERVER/INTERNAL/CLIENT spans and the `payment` SERVER
  span; Loki `{service_name=~"checkout|payment"} | trace_id="…"` returned the
  log lines of both services for that trace; Grafana `/api/health` was ok and
  `/api/datasources` listed the three data sources, each passing its health
  check.
- `kubectl kustomize k8s/` + `kubeconform -strict`: all resources valid.
- `helm template` + `kubeconform -strict` for every values file in
  `k8s/backends/`.
- Live on a single-node kind v0.33.0 cluster (Podman provider): the four
  Helm charts with these values (requests lowered to fit the VM), then
  `kubectl apply -k` with one replica per app. After 60 s of load:
  Prometheus series carried `k8s_namespace_name`/`k8s_pod_name` and
  exemplars for both services; a Tempo trace held `checkout` and `payment`
  spans with `k8s.pod.name`, `k8s.node.name` and `k8s.deployment.name`
  added by `k8sattributes`; Loki (labels `service_name`,
  `k8s_namespace_name`, `k8s_pod_name`, `k8s_container_name`,
  `k8s_deployment_name`) returned the filelog lines of both services with
  that trace's `trace_id`/`span_id` as structured metadata, including the
  `@Async` audit line; both gateway replicas reported tail-sampling
  decisions, so trace-ID load balancing spread the load; all three Grafana
  data sources passed their health checks.

## Known limitations

- **Compose does not exercise the Kubernetes-only parts**: no `k8sattributes`,
  no `filelog`, no agent/gateway split and no `load_balancing` exporter. Logs
  reach Loki via OTLP from the Java agent there. Use a kind/k3d cluster with
  `k8s/` to see those.
- **Exemplars can point at sampled-out traces.** The app records an exemplar
  before the Collector decides to keep the trace, so with tail sampling some
  exemplars open as "trace not found". In one verification run, 29 of 48
  checkout exemplars resolved — more than the 25 % baseline, because
  exemplars on the slow buckets are kept by the latency policy.
- **The service graph and anything Tempo derives are post-sampling** and
  under-count traffic; use `http_server_*` metrics for rates.
- **Health-probe traces**: Compose drops `/actuator/*` traces with a `filter`
  processor. The Kubernetes configs (the course's reference assets) do not,
  so readiness/liveness probes produce one-span traces that the 10 % baseline
  occasionally keeps.
- **Log `service_name` on Kubernetes**: filelog records have no
  `service.name` resource attribute. Loki derives `service_name` from other
  resource attributes such as the container name, which is why the containers
  are named `checkout` and `payment` (verified with Loki 3.7). The Grafana
  values for K8s link traces to logs by namespace + `trace_id` so they do not
  depend on it.
- **`trace_parser` errors from other pods' logs**: the agent tails every
  pod, and some components (etcd on kind, for example) write JSON with a
  non-hex `trace_id` field. The agent logs `Error decoding traces for logs`
  and still forwards the line without trace context (`on_error: send`).
  Exclude such namespaces in `include`/`exclude`, or guard the operator
  with an `if:` expression, if the noise matters.
- **Local-only security**: anonymous Grafana Admin, no TLS between
  components, Tempo running as root in Compose to write its volume.
- Single-replica, filesystem-backed backends; see `k8s/backends/README.md`
  for production notes.
