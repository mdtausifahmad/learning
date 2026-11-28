# 28 · CronJobs: calendar intent, lateness, and overlap

**Problem → recurring trigger → Jobs with explicit timing policy** · About 40 minutes

[Previous: Jobs](27-jobs.md) · [Learning journey](../README.md) · [Next: DaemonSets](29-daemonsets.md)

Canvas frame **28 · CronJobs — calendar triggers and missed runs**

**Analogy:** A CronJob is like an alarm clock that asks for a task to start at a scheduled time.

**Where it breaks:** Scheduling is approximate and does not guarantee exactly one successful business outcome.

**Web thread:** A scheduled task supporting `web` still needs an idempotent Job and a monitored result. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: who starts tomorrow's task?

A Job can run a report once. A daily report also needs a durable recurring trigger. A laptop cron process depends on that laptop, and manually creating each Job moves the schedule into someone's memory.

A **CronJob** stores a schedule and a Job template in Kubernetes. Its controller creates Jobs at approximately the intended times. Job execution, Pod placement, runtime, retries, and the durable business result remain separate responsibilities. [S1, S2]

## The visual model

![CronJob diagram: schedule and controller create a Job, whose Pods execute and produce an independently verified outcome. Late-start deadline, overlap policy, and Job runtime deadline are separate controls.](../diagrams/markdown/28-cronjobs.png)

[Full-size diagram](../diagrams/markdown/28-cronjobs.png) · [Vector SVG](../diagrams/28-cronjobs.svg) · [Editable frame](../diagrams/28-cronjobs.excalidraw)

A line on the calendar is neither an instantaneous process start nor proof that useful work finished.

## 2 · Five fields of time, then a Job template

```yaml
spec:
  schedule: "0 3 * * 1"
  timeZone: Etc/UTC
  concurrencyPolicy: Forbid
  startingDeadlineSeconds: 300
  jobTemplate:
    spec:
      activeDeadlineSeconds: 900
      template:
        spec:
          restartPolicy: Never
          # containers omitted here; see the complete lab manifest
```

The example schedule means Monday at 03:00 in the specified timezone. The five fields are minute, hour, day of month, month, and day of week. Use `spec.timeZone` rather than embedding `TZ` or `CRON_TZ` in the expression. Without an explicit zone, the controller manager's local timezone affects interpretation. [S1]

`jobTemplate` describes **future Jobs**. Changing it does not rewrite already created Jobs or their Pods. The Job controller still handles finite execution as in Lesson 27.

## 3 · Three timing policies that solve different problems

| Control | Meaning | Does not mean |
| --- | --- | --- |
| CronJob `startingDeadlineSeconds` | How late a missed scheduled occurrence may be started | Maximum runtime of an already started task |
| CronJob `concurrencyPolicy` | How this CronJob treats overlap with its own running Jobs | Global lock across every CronJob or external side effect |
| Job `activeDeadlineSeconds` | Limit on that Job's active duration | Deadline for catching up an old schedule |

Concurrency choices:

- **Allow**: permits concurrent Jobs; default.
- **Forbid**: does not start a new overlapping Job for this CronJob; occurrences can be skipped or affected by deadline handling.
- **Replace**: replaces its unfinished Job with a new occurrence.

Stopping old execution does not undo a committed database write. A concurrency setting cannot replace application idempotency or transactional coordination. [S1]

`suspend: true` stops future Job starts. It does **not** stop Jobs already created. Suspended occurrences count as missed schedules; resumption interacts with missed-run/deadline rules. Decide whether delayed work is still useful instead of assuming every old occurrence should be replayed. [S1]

## 4 · Architecture fit and delivery guarantees

The CronJob controller observes time and API state, creates a Job, and reports scheduling history. The Job controller then creates Pods; the scheduler assigns them; kubelet starts execution. Delays or failures can occur at every boundary.

Official documentation states that, in some circumstances, a CronJob can create two Jobs or no Job for an occurrence. Therefore, Jobs should be idempotent. A short starting deadline can also make occurrences miss the controller's checking cadence; the documentation specifically cautions about values below ten seconds. Missed-schedule limits and controller availability matter. [S1]

For current supported versions, the created Job can carry `batch.kubernetes.io/cronjob-scheduled-timestamp`, representing its intended schedule time. Compare that with actual creation/start/completion and the business effect. History limits and finished-Job TTL are retention controls; they do not prove successful task delivery. [S1, S2]

## 5 · Lab: template execution versus actual calendar execution

Our [fixture](../labs/20-29-resources/cronjob.yaml) uses a one-minute UTC schedule, Forbid, a 30-second starting deadline, and starts **suspended**.

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/cronjob.yaml"
k -n resources-lab get cronjob heartbeat
```

A manual Job from the template tests its execution, without proving the schedule controller fired:

```bash
k -n resources-lab create job --from=cronjob/heartbeat heartbeat-exploration
k -n resources-lab wait --for=condition=Complete job/heartbeat-exploration --timeout=90s
k -n resources-lab logs job/heartbeat-exploration
```

Job names are unique, so rerunning that command fails with `AlreadyExists`. Delete the old exploration Job first (`k -n resources-lab delete job heartbeat-exploration`) or choose a new name such as `heartbeat-exploration-2`.

For the complete bounded observation, use:

```bash
python3 scripts/verify-resource-lessons.py --section cronjobs
k -n resources-lab get cronjob heartbeat -o jsonpath='{.spec.suspend}{"\n"}'
k -n resources-lab get jobs
```

The script checks a manual template Job, temporarily unsuspends this CronJob, waits for a **new Job owned by its controller**, suspends it again in `finally`, and waits for that Job's completion. It may take roughly a minute or longer depending on timing and reconciliation. It leaves no recurring active schedule.

Read the controller-created Job's intended time from its annotation:

```bash
k -n resources-lab get jobs -o custom-columns='NAME:.metadata.name,SCHEDULED:.metadata.annotations.batch\.kubernetes\.io/cronjob-scheduled-timestamp'
```

Expect a whole-minute UTC timestamp only on the scheduled Job, not on the manual one. The fixture uses UTC so the schedule does not depend on your local timezone.

## 6 · Tradeoffs and related concepts

| Decision | Gain | Remaining problem |
| --- | --- | --- |
| Forbid | Avoids this controller's intended overlap | Long tasks can suppress useful occurrences |
| Replace | Prioritizes a newer occurrence | Interrupted work may already have committed partial effects |
| Allow | Can keep up with independent occurrences | Concurrent load and duplicate-effect handling |
| Tight late-start deadline | Avoids stale work | Missed useful work needs an explicit recovery decision |
| Keep little history | Limits API object accumulation | Durable logs/outcome tracking must live elsewhere |

“A Job was created” is weaker than “today's report is durable by 04:00.” Monitor the last successful outcome, not just Job creation. For multi-step dependencies, prefer a workflow system over chained CronJobs.

## 7 · Predict before checking

1. Does suspending a CronJob stop its already running Job?
2. Does Forbid coordinate every independent CronJob writing to one table?
3. Is startingDeadlineSeconds the task runtime limit?
4. Does a successful manually created template Job prove the calendar trigger works?

<details>
<summary>Check your reasoning</summary>

1. No.
2. No. Its scope is Jobs created by that CronJob.
3. No. Distinguish start lateness from active Job duration.
4. No. Observe a controller-created scheduled Job separately.

</details>

## Expected result

The manual template Job and one controller-created scheduled Job both complete; only the scheduled Job carries the timestamp annotation; `heartbeat` ends with `suspend: true`. Overlap/missed-schedule cases and exactly-once business effects are not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) — schedules, timezones, deadlines, overlap, suspension, retention, and limitations.
- **[S2]** [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) — execution/retry/completion and finished-object lifecycle.

**Next:** [DaemonSets](29-daemonsets.md) — reconcile a Node-local agent across eligible machines.
