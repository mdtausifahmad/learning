# Lessons 30–38 · Safe change and operation

Public, bounded teaching fixtures for the dedicated **single-node local kind cluster** from [Lesson 07](../../docs/07-local-cluster-kubectl.md). They continue the recurring `web` workload in a separate namespace, `operations-lab`.

## Setup and explicit target

Run commands from the repository root. The earlier local cluster and its dedicated kubeconfig must already exist. The helpers always specify both kubeconfig and context; they do not depend on the shell's current kubectl context.

```bash
sh labs/30-38-operations/prepare.sh
source labs/30-38-operations/env.sh
k get nodes
k -n operations-lab get deployments,pods,services
```

`prepare.sh` creates the namespace, publishes the public Python source as `operations-code`, applies web revision A and the client Pod, and explicitly restarts web to adopt the source. **Every setup run resets web to A.** It does not reset every optional fixture from later lessons. The verifier runs setup before every invocation, even when selecting one section.

The server uses Python's standard library in the public `python:3.12-alpine` image. Its environment value changes visible revision behavior without requiring an image build. These mutable-tag learning fixtures are not production image-pinning or HTTP-server recommendations.

Do not apply the entire directory indiscriminately: web-a, web-b and web-broken are alternative templates for the same Deployment; the VPA manifest requires an API that is absent here.

## Experiments and fixtures

| Lesson | Fixtures / experiment | Observable result |
| --- | --- | --- |
| [30 · Rolling updates](../../docs/30-rolling-updates.md) | web-a → web-b; maxSurge 1, maxUnavailable 0 | New ready UIDs replace old while samples show A and B |
| [31 · Rollbacks](../../docs/31-rollbacks.md) | web-broken; explicit undo to captured good revision | Progress deadline reports failure; explicit undo restores template behavior |
| [32 · Graceful termination](../../docs/32-graceful-termination.md) | drain-web; bounded slow request during deletion | preStop precedes stop signal; admitted work completes |
| [33 · Disruption budgets](../../docs/33-disruption-budgets.md) | budget-web + budget; Eviction API | Strict budget blocks; relaxed budget admits and replacement becomes Ready |
| [34 · Logs](../../docs/34-logs.md) | log-demo; first attempt intentionally exits | Current/previous container logs, same Pod UID |
| [35 · Metrics and alerts](../../docs/35-metrics-alerts.md) | web `/metrics`, successful and failed requests | Counter changes; missing Metrics API provider identified |
| [36 · Debugging](../../docs/36-debugging.md) | debug-service with wrong targetPort | DNS works, Service fails, Pod listener works; narrow port repair restores Service |
| [37 · Pod autoscaling](../../docs/37-pod-autoscaling.md) | autoscale-web + hpa; manual request change | Missing metrics condition; manual 20m→40m change, clearly separate from VPA |
| [38 · Node autoscaling](../../docs/38-node-autoscaling.md) | capacity-waiter asks for 3 CPUs | Pending because the static local Node exposes 2 allocatable CPUs |

## Reproduce recorded checks

```bash
python3 scripts/verify-operation-lessons.py
```

The verifier checks the exact named single-node local cluster before setup. It changes only these teaching fixtures; it does not drain or taint a Node, install a telemetry stack, provision cloud capacity, or send notifications. It also records Ready replica counts of the earlier course web workloads.

For a selected experiment:

```bash
python3 scripts/verify-operation-lessons.py --section graceful_termination
python3 scripts/verify-operation-lessons.py --from-section logs
```

Section names are `rolling_updates`, `rollbacks`, `graceful_termination`, `disruption_budgets`, `logs`, `metrics_alerts`, `debugging`, `pod_autoscaling`, and `node_autoscaling`. The script records completed sections in [verification.json](verification.json), preserving earlier records for sections not selected. A single selected section still resets shared web through setup; revision numbers can therefore differ across runs.

The recorded batch was verified on **22 November 2026**, Kubernetes v1.37.0. The first four sections passed; after fixing a race that read logs before the second attempt printed both events, the run resumed from logs and all remaining sections passed. The record combines those successful section runs.

## What was observed and what remains untested

- **Rollout:** 90 sampled HTTP responses, zero sampled failures, observed availability floor two, and old ready Pod UIDs replaced. This is finite sampling, not universal zero-downtime proof.
- **Rollback:** ProgressDeadlineExceeded without automatic undo; explicit target revision restored known behavior. External data/configuration recovery was not exercised.
- **Shutdown:** Four-second in-flight request completed; hook, signal and completed-exit ordering recorded; terminating endpoint and replacement identity observed. Force deletion and Node failure were not exercised.
- **PDB:** Eviction admission was tested directly. No Node drain, involuntary failure prevention or workload-rollout protection is claimed.
- **Logs:** Both streams from current and previous attempts were retrieved. No central shipping, storage or retention system was tested.
- **Metrics:** Five successes and one deliberate error increased the counter by six; duration/in-flight exposition worked. The Metrics API provider was absent, and `kubectl top` failed. No scraper, alert evaluator or notification delivery was tested.
- **Debugging:** The original Service path was retested after repairing targetPort 8081→8080. Ephemeral-container and Node-debug paths were not exercised.
- **Pod autoscaling:** HPA was accepted but reported FailedGetResourceMetric; it was removed after observation. The VPA API was absent. Manual request modification is not VPA actuation. No automatic replica/resource scaling was demonstrated.
- **Node autoscaling:** A real unschedulable capacity mismatch was observed. No cloud autoscaler, provider provisioning or consolidation was tested.

[VPA example](vpa-example.yaml) is explanatory only: it uses updateMode Off and RequestsOnly for an environment where VPA is deliberately installed. [Source index](official-sources.json) records the official documentation consulted; the lessons link claims to those sources.

## Application endpoints

| Endpoint | Purpose |
| --- | --- |
| `/` | Return revision and Pod name; count a completed request |
| `/ready` | Fail when deliberately configured unready or draining |
| `/live` | Process liveness |
| `/drain` | Mark unready and log drain intent for preStop |
| `/slow?seconds=4` | Bounded admitted work; clamped to at most eight seconds |
| `/fail` | Deliberate HTTP 500 for metric/debug exercises |
| `/metrics` | Per-process counters, duration sum/count, in-flight and last-success gauges |

Health and metrics requests are excluded from the business-request counter. Counts reset on process replacement. Logs and metrics contain public fixture identifiers; no real credentials or business data are used.

## State left for inspection

After the recorded runs, shared web is reset to A, debug-service is repaired, budget-web has strict minAvailable two, log-demo has restarted once, autoscale-web requests 40m CPU, and capacity-waiter is intentionally Pending. HPA is absent. Earlier web Ready counts remained learn 2, visual-dev 2, visual-prod 1 and connectivity-lab 2.

These are observations from the record, not an assertion that the cluster can never change afterward. Reapplying debug-service reintroduces its deliberate error. Re-running the log verifier recreates log-demo. Re-running setup starts a new shared web rollout. To remove the intentionally Pending teaching Pod after study:

```bash
source labs/30-38-operations/env.sh
k -n operations-lab delete pod capacity-waiter
```

Leave the namespace available while working through the lessons; no cleanup is performed automatically.
