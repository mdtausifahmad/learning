# Resources and persistence lab · Lessons 20–29

Use the local cluster from [Lesson 07](../../docs/07-local-cluster-kubectl.md). Every helper and verifier request supplies the dedicated kubeconfig and `kind-k8s-visual-lab` context. These examples use the namespace `resources-lab` and public teaching data.

Read the individual lesson, predict the outcome, then run its experiment. Basic volume lifetimes are introduced inside Lesson 25 before PV/PVC and StorageClass mechanics.

## Prepare and inspect

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k get nodes -o wide
k get storageclasses
```

`env.sh` defines three helpers:

- `k` — `kubectl` pinned to the course kubeconfig and context.
- `course_resource_pod APP` — prints the **name** (not IP) of one ready, non-terminating Pod labelled `app=APP`; it fails rather than waits if none is ready.
- `course_replacement_pod APP OLD_UID` — waits up to 120 seconds for a ready Pod whose UID differs from `OLD_UID`, then prints its name. Use it after deleting a managed Pod; rollout status alone can report stale readiness.

The recorded installation has one Kubernetes v1.37.0 Linux Node, 2 allocatable CPUs, and a `standard` StorageClass using local-path provisioning with WaitForFirstConsumer and Delete reclaim policy. These are observed local settings, not requirements of every Kubernetes cluster. The storage manifests explicitly request this installed class.

| Lesson | Fixtures / observation |
| --- | --- |
| [20 · Requests and limits](../../docs/20-requests-limits.md) | `resources.yaml`: oversized request, readable cgroup limits, bounded container OOM |
| [21 · QoS and eviction](../../docs/21-qos-eviction.md) | `qos.yaml`, `eviction.json`: classification and explicit Eviction subresource |
| [22 · Scheduling](../../docs/22-scheduling.md) | `scheduling.yaml`: valid assignment and impossible selector |
| [23 · Affinity and spread](../../docs/23-affinity-topology.md) | `affinity.yaml`, `spread.yaml`: one-domain constraints and co-location |
| [24 · Taints and tolerations](../../docs/24-taints-tolerations.md) | `taints.yaml`: bounded temporary NoSchedule experiment |
| [25 · Persistent storage](../../docs/25-persistent-storage.md) | `pvc.yaml`, `volume-reader.yaml`: PVC versus emptyDir across replacement |
| [26 · StatefulSets](../../docs/26-statefulsets.md) | `statefulset.yaml`: member identity, distinct claims, retention and reuse |
| [27 · Jobs](../../docs/27-jobs.md) | `jobs.yaml`: indexed successes and intentional bounded failure |
| [28 · CronJobs](../../docs/28-cronjobs.md) | `cronjob.yaml`: starts suspended; actual scheduled Job verified separately |
| [29 · DaemonSets](../../docs/29-daemonsets.md) | `daemonset.yaml`: eligible Node coverage and agent replacement |

Do not apply the whole directory indiscriminately. Eviction is a subresource operation, some Pods deliberately remain Pending or terminate unsuccessfully, and each experiment has its own reset/cleanup behavior.

## Automated observations

```bash
python3 scripts/verify-resource-lessons.py
```

Or repeat one section:

```bash
python3 scripts/verify-resource-lessons.py --section storage
```

Supported sections: `resources`, `qos`, `scheduling`, `placement`, `taints`, `storage`, `statefulsets`, `jobs`, `cronjobs`, `daemonsets`.

The verifier uses Python's standard library and the existing kubectl. It checks that its target is the named single-node course cluster. It:

- Resets only named resource/QoS/scheduling teaching Pods and named teaching Jobs when their sections run.
- Constrains the OOM writer to a **32 MiB container memory limit**; it does not induce Node-wide pressure.
- Adds only the owned teaching **NoSchedule** taint, removes it in `finally`, and verifies its removal. It never applies NoExecute.
- Cleans up the affinity/spread demonstration after recording its expected ready/Pending split.
- Writes public marker files to PVCs and compares them after Pod replacement. StatefulSet markers are independent of its startup-generated identity file.
- Temporarily unsuspends `heartbeat`, observes a new controller-owned scheduled Job, then suspends it in `finally` and verifies completion.
- Checks that prior course `web` Deployments retain their ready replicas.

Results are in [verification.json](verification.json). The record contains observations and explicit limits, not Secret contents. The complete set of sections passed on **22 November 2026**; StatefulSet marker checks were then strengthened and that section passed again.

## Expected final state

`request-too-large` and `selector-miss` can remain Pending intentionally. `bounded-oom` is terminated, the failure Job is Failed, and the Indexed Job is Complete. These outcomes demonstrate different contracts. The BestEffort fixture is absent after API eviction because it is a standalone Pod.

The teaching taint is removed; both taint fixtures can then run. `heartbeat` is suspended. PVCs, the storage reader, the two StatefulSet members, and the DaemonSet agent remain for inspection. Finished Job fixtures have a one-day TTL. Other sections can be reset explicitly by their verifier section.

The class uses **Delete** PV reclaim policy. This lab intentionally retains PVCs and their data. Deleting `resources-lab`, `course-data`, or the StatefulSet's retained claims is not the cleanup demonstrated here; it can release/delete the backing teaching volumes. Removing a reader Pod does not delete its claim.

## What these checks do and do not establish

| Tested | Not tested |
| --- | --- |
| Oversized request blocked and container OOM observed | Node-pressure eviction order or CPU throttling performance |
| QoS classes and API eviction | PDB interaction under induced failures |
| One-domain affinity/spread and temporary taint filtering | Multi-node ranking, zone failure, NoExecute timing |
| PVC marker survives Pod replacement; emptyDir marker disappears | Node/cluster loss, replicated storage, backup/restore, filesystem quota enforcement |
| StatefulSet UID replacement and claim/data reuse | Database consensus, replication, fencing, or failover |
| Job indexes and retry exhaustion | Exactly-once business effects |
| Actual CronJob controller creates a scheduled Job | Overlap and missed-schedule failure scenarios |
| One eligible DaemonSet agent and replacement | Node addition/removal or real telemetry delivery |

Each lesson links the official Kubernetes sources for its documented behavior. An observed local path is not promoted to a universal implementation guarantee.
