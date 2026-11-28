# 34 · Logs: execution evidence and retention

**Problem → captured execution events → an explicit evidence lifetime** · About 30 minutes

[Previous: disruption budgets](33-disruption-budgets.md) · [Learning journey](../README.md) · [Next: metrics and alerts](35-metrics-alerts.md)

Canvas frame **34 · Logs — execution evidence and retention**

## 1 · The problem: the execution that failed is already gone

A `web` container restarts. A shell in the current container cannot reconstruct everything the previous process observed. A replacement Pod may have the same workload labels but a different UID, Node and execution history.

Container logs capture application stdout and stderr so evidence can be retrieved without attaching to that particular process. Durable retention, cross-Node search and access controls require an additional logging architecture. [S1]

**Analogy:** Keep a timestamped flight recorder for each execution attempt.

**Where it breaks:** Local recordings rotate and can disappear with the machine. They are not automatically a central archive or a complete record of everything that happened.

**Web thread:** ReplicaSet/Deployment labels identify related replicas; Pod UID, container name and restart attempt identify the execution being investigated.

## The visual model

![Application stdout and stderr become runtime log files read through kubelet and kubectl logs; a separate optional Node agent ships logs to durable storage.](../diagrams/markdown/34-logs.png)

[Full-size diagram](../diagrams/markdown/34-logs.png) · [Vector SVG](../diagrams/34-logs.svg) · [Editable frame](../diagrams/34-logs.excalidraw)

## 2 · Follow the read path

The runtime captures stdout/stderr in the container logging format. Kubelet manages rotation and serves container log requests; `kubectl logs` requests the relevant Pod/container logs through the Kubernetes API. Logs are not ordinary Pod objects stored in etcd. [S1]

| Query | Interpretation |
| --- | --- |
| `logs POD -c CONTAINER` | Current attempt's available log output |
| `logs POD -c CONTAINER --previous` | Previous terminated container attempt in that same Pod |
| `logs POD -f --timestamps` | Follow output with timestamps while that execution remains accessible |
| `logs -l app=web --all-containers=true --prefix` | Query a selected set, keeping source prefixes useful |

`--previous` does **not** mean “the replica deleted by the previous Deployment rollout.” A new Pod's history does not include every earlier Pod with that label. `kubectl logs` also does not return every rotated file as an unlimited historical archive. [S1, S2]

Writing to a private file inside the container requires an explicit collection design: for example an agent or a sidecar that reads the file. The file's existence does not make it appear in stdout. A Node-level collector is commonly a DaemonSet, connecting back to Lesson 29. Kubernetes does not provide a native central log-storage system. [S1]

## 3 · Lab: compare two container attempts within one Pod

Run [shared setup](../labs/30-38-operations/README.md), then:

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/log-demo.yaml"
k -n operations-lab get pod log-demo -w
```

Stop the watch once the Pod is Ready and RESTARTS is at least one. The first attempt intentionally exits after printing to both streams. An emptyDir marker lets the second attempt stay running:

```bash
k -n operations-lab get pod log-demo -o jsonpath='{.metadata.uid}{"\n"}{.status.containerStatuses}{"\n"}'
k -n operations-lab logs log-demo -c app --previous --timestamps
k -n operations-lab logs log-demo -c app --timestamps --tail=30
```

Look for `first_attempt_stdout` and `first_attempt_stderr` in the previous attempt; current output contains `second_attempt_stdout`, `second_attempt_stderr` and heartbeats. Wait briefly for the application messages if Ready is observed before both messages arrive.

For a repeatable fresh run:

```bash
python3 scripts/verify-operation-lessons.py --section logs
```

The verifier recreates **only the log-demo fixture**, waits for restart and actual current events, and checks the UID stayed the same across the container restart. [Application source](../labs/30-38-operations/log.py)

## 4 · Make logs useful, affordable and safe

Use stable event names, timestamps, severity, workload identity, and a correlation identifier when useful. Record a failure's reason and the operation being attempted. Bound message size and rate, and avoid logging credentials or sensitive request bodies. These are course design recommendations, not a Kubernetes-enforced log schema.

| Benefit | Cost or gap | Related approach |
| --- | --- | --- |
| Detailed execution context | High volume and expensive search | Structured events, sampling and retention budgets |
| Node-local access | Rotation, Pod deletion and Node loss can remove evidence | Separate durable collection/storage |
| Collector Pod is Ready | Delivery can still be broken downstream | Known test event and end-to-end delivery/freshness checks |
| Several replica streams | No universal total ordering | Correlation IDs and explicit timing uncertainty |
| Searchable incident details | Access and sensitive-data exposure | Redaction and scoped read permissions |

At staff level, define the evidence contract: which events are essential, how long they survive, what delivery loss is acceptable, who can query them, and how to detect a running collector that stopped forwarding. Test the destination query with a known event; a collector health check alone cannot prove retention.

## 5 · Predict before checking

1. Does `--previous` query a deleted Deployment replica?
2. Does stdout automatically imply a central archive?
3. Does a container restart necessarily change Pod UID?
4. Does a Ready logging agent prove downstream ingestion?

<details>
<summary>Check your reasoning</summary>

1. No. It selects the preceding container attempt in this Pod.
2. No. Collection, storage and retention are separate capabilities.
3. No. Replacement and container restart have different identity boundaries.
4. No. Verify a known event reaches the queryable destination.

</details>

## Expected result and observed scope

On **22 November 2026**, log-demo had restart count one with the same Pod UID. Both current and previous attempt output included stdout and stderr. Central shipping, storage retention and Node-loss recovery were not tested. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Logging architecture](https://kubernetes.io/docs/concepts/cluster-administration/logging/) — runtime capture, kubelet rotation, retrieval and cluster-level collection patterns.
- **[S2]** [kubectl logs](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/) — container selection, previous attempts, time filters and streaming.
- **[S3]** [Observability](https://kubernetes.io/docs/concepts/cluster-administration/observability/) — relationships between logs, metrics and traces.

**Next:** [Metrics and alerts](35-metrics-alerts.md) — measure trends, detect absence and route an operational response.
