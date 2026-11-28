# 27 · Jobs: completion, retries, and side effects

**Problem → finite work → bounded retry and completion** · About 40 minutes

[Previous: StatefulSets](26-statefulsets.md) · [Learning journey](../README.md) · [Next: CronJobs](28-cronjobs.md)

Canvas frame **27 · Jobs — completion, retries and side effects**

**Analogy:** A Job is like a task card with a completion condition and bounded retries.

**Where it breaks:** Retrying a task can repeat an external side effect.

**Web thread:** A finite `web` maintenance or report task belongs in a Job, not in the long-running frontend Deployment. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: this program should finish

An import, report, or migration should execute to completion and stop. If its machine disappears, another attempt may be useful. But keeping a fixed number of service processes alive forever is the wrong target.

A standalone Pod has no workload controller tracking completion intent. A Deployment maintains running replicas and its normal restart behavior does not model a finished task. A **Job** reconciles finite work toward a required completion outcome, with configurable retry, parallelism, and termination controls. [S1]

## The visual model

![Job diagram: three logical task indexes progress through successful, failed/retried, and queued execution; completion count, intended parallelism, retry bounds, runtime deadline, and cleanup are separate concerns.](../diagrams/markdown/27-jobs.png)

[Full-size diagram](../diagrams/markdown/27-jobs.png) · [Vector SVG](../diagrams/27-jobs.svg) · [Editable frame](../diagrams/27-jobs.excalidraw)

The task index is logical work identity. A Pod is an attempt to execute work. Conflating them makes duplicate side effects easy to overlook.

## 2 · Read the controls as separate questions

| Field | Question answered |
| --- | --- |
| `completions` | How many successful completions are required? |
| `parallelism` | How much active execution is intended concurrently? |
| `completionMode` | Count unindexed successes or track indexed logical tasks? |
| Pod `restartPolicy` | Does this Pod restart its container after failure? |
| `backoffLimit` | How much failure retry is allowed under this Job's retry model? |
| `activeDeadlineSeconds` | How long may this Job remain active? |
| `ttlSecondsAfterFinished` | When may finished Job objects be cleaned up? |

Where each field sits (from the lab's [Indexed Job](../labs/20-29-resources/jobs.yaml)):

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: batch-indexed
spec:                           # Job-level controls
  completionMode: Indexed
  completions: 3
  parallelism: 2
  backoffLimit: 1
  activeDeadlineSeconds: 90
  ttlSecondsAfterFinished: 86400
  template:
    spec:                       # Pod-level controls
      restartPolicy: Never
      containers:
      - name: app
        image: docker.io/library/busybox:1.37.0
        command: [sh, -c, 'printf "completed task index %s\n" "$JOB_COMPLETION_INDEX"']
```

For Job Pods, use `Never` or `OnFailure`, not `Always`. With Never, failed attempts remain separate Pods and are easier to inspect. OnFailure can retry the container within the same Pod; Job-level replacement is another layer. [S1]

`parallelism` is not a guarantee that exactly N processes run at every instant. Capacity, failure handling, terminating Pods, and controller behavior affect actual execution. Even a Job with one completion and parallelism one may start the same program more than once. [S1]

### Indexed work

An Indexed Job with three completions has logical indexes 0, 1, and 2. Workers can use `JOB_COMPLETION_INDEX` to select their partition. The controller tracks completed indexes. Duplicate attempts for an index are still possible; an index is not a universal exactly-once execution lock. The worker's partitioning and side-effect protocol must remain correct under retries. [S1]

## 3 · Architecture fit: execution evidence versus durable outcome

The Job controller creates Pods and observes completion/failure through the API. The scheduler places each unscheduled Pod. Kubelet starts its containers and reports their state. These loops remain separate from the task's database writes, messages, files, or external requests.

A worker can commit a business effect and then lose connectivity or crash before Kubernetes records successful termination. Retrying may repeat that effect. Exit success can also be misleading if the program returns zero before its intended durable effect actually completes.

Therefore, design retries around a durable task identity, idempotent operations, deduplication, or appropriate transactional coordination. The required mechanism depends on the business system. The Kubernetes Job API does not supply an atomic transaction across Pod completion and your external database. [S1]

## 4 · Lab: complete three indexes and stop a bounded failure

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/jobs.yaml"
k -n resources-lab wait --for=condition=Complete job/batch-indexed --timeout=120s
k -n resources-lab wait --for=condition=Failed job/batch-fail --timeout=120s
k -n resources-lab get jobs
k -n resources-lab get pods -l lesson=batch
```

The [Indexed Job](../labs/20-29-resources/jobs.yaml) requests three completions and parallelism two. Each worker prints its index and exits successfully. Inspect the controller's completion evidence:

```bash
k -n resources-lab get job batch-indexed -o jsonpath='{.status.completedIndexes}{"\n"}{.status.succeeded}{"\n"}'
k -n resources-lab logs -l batch.kubernetes.io/job-name=batch-indexed --prefix
k -n resources-lab describe job batch-fail
```

`batch-fail` intentionally exits nonzero, uses Never and `backoffLimit: 1`, and also has an overall deadline. Expect two failed Pods (the first attempt plus one retry) and a `BackoffLimitExceeded` reason. This is a teaching outcome, not an unexpected broken application.

The successful Job should report completed indexes `0-2` and three successes. Neither fixture performs a real business side effect, so these results cannot verify an exactly-once payment/import protocol.

Reapplying an already completed Job does not mean “run it again.” For a new run, create a new Job identity, or use the verifier's explicit reset of these named teaching Jobs:

```bash
python3 scripts/verify-resource-lessons.py --section jobs
```

It deletes and recreates only `batch-indexed` and `batch-fail` in the course namespace. Completed fixtures have a one-day TTL so evidence is available for inspection without indefinite retention.

## 5 · Tradeoffs and related concepts

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Retry interrupted finite work | Attempts can repeat external effects | Durable task IDs and idempotency/deduplication |
| Parallel execution | Shared dependencies can overload before the cluster does | Requests, quotas, concurrency budgets, and rate control |
| Bounded retry/deadline | A failed Job still needs an owner and recovery decision | Alerts, diagnostic retention, and explicit replay procedures |
| Indexed partitions | Data partitioning and duplicate-index safety remain application concerns | Durable checkpoints and partition-aware workers |
| Automatic cleanup | Deleting evidence too early hinders diagnosis | Central logs and deliberate retention |

Advanced Job features include failure policies, per-index retry controls, suspension, and other versioned capabilities. Start with the business retry contract before adding control fields. More retry capacity does not repair a deterministic bad input or make a non-idempotent operation safe. [S1]

A Pod UID is attempt identity, not a business deduplication key; define a durable task ID that survives retries.

## 6 · Predict before checking

1. A worker commits a payment, then dies before reporting success. Can the Job retry it?
2. Does parallelism one guarantee exactly-once execution?
3. Does TTL limit how long the running task may execute?
4. Does applying an unchanged completed Job create a fresh execution?

<details>
<summary>Check your reasoning</summary>

1. Yes. The application must prevent duplicate business effects.
2. No.
3. No. TTL handles cleanup after finishing; activeDeadlineSeconds bounds active Job duration.
4. No. Use deliberate new-run identity or an explicit fixture reset.

</details>

## Expected result

`batch-indexed` is Complete with indexes 0–2 and three successes; `batch-fail` is Failed with `BackoffLimitExceeded` and two failed Pods. Exactly-once business effects are not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) — completions, parallelism, indexes, retry behavior, deadlines, cleanup, and duplicate-execution implications.

**Next:** [CronJobs](28-cronjobs.md) — add a calendar trigger and reason about lateness and overlap.
