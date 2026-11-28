# 26 · StatefulSets: stable identity and per-member storage

**Problem → logical membership → replaceable execution** · About 45 minutes

[Previous: persistent storage](25-persistent-storage.md) · [Learning journey](../README.md) · [Next: Jobs](27-jobs.md)

Canvas frame **26 · StatefulSets — stable identity and claims**

**Analogy:** A StatefulSet is like numbered seats with a personal locker for each member.

**Where it breaks:** Stable identity and ordering do not create database quorum or safe failover by themselves.

**Web thread:** A stateful companion that stores data for `web` may need stable member identity; the frontend itself does not automatically need a StatefulSet. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: these replicas are not interchangeable

A database member may own a particular disk and participate under a stable member name. Replacing it with an arbitrary Pod and an arbitrary empty disk is not equivalent to adding another stateless HTTP replica.

A Deployment maintains interchangeable replicas. A **StatefulSet** maintains stable identities for logical members, with ordered management behavior and optional per-member persistent claims. Execution is still disposable: the replacement Pod is a new object. [S1]

## The visual model

![StatefulSet diagram: ledger-0 and ledger-1 each keep a stable logical name and a distinct PVC; replacing execution changes Pod UID/IP while the member reuses its claim. Headless Service supplies network identity.](../diagrams/26-statefulsets.png)

[Full-size diagram](../diagrams/26-statefulsets.png) · [Vector SVG](../diagrams/26-statefulsets.svg) · [Editable frame](../diagrams/26-statefulsets.excalidraw)

Our `ledger` fixture is an identity-file demonstration, not a database or replication system.

## 2 · Four identities to keep separate

| Identity | Example | Replacement behavior |
| --- | --- | --- |
| StatefulSet member name/ordinal | `ledger-0` | Reused for that logical member |
| Pod object UID | A unique API identifier | Changes when that Pod object is replaced |
| Network address | A Pod IP | Can change; stable name does not mean stable IP |
| Per-member claim | `data-ledger-0` | Existing claim can be reused by its replacement |

The StatefulSet's `serviceName` associates it with a **headless Service** that you create. A member's DNS identity can have the form `ledger-0.ledger.<namespace>.svc.<cluster-domain>`. DNS publication/readiness and caching still matter; stable identity does not promise immediate successful resolution under every transition. [S1, S2]

`volumeClaimTemplates` supplies a PVC template for each member. `data-ledger-0` and `data-ledger-1` are different claims. Creating them does not copy application bytes between members. [S1]

The essential wiring in the [fixture](../labs/20-29-resources/statefulset.yaml):

```yaml
kind: StatefulSet
metadata:
  name: ledger
spec:
  serviceName: ledger          # headless Service (clusterIP: None) you create
  replicas: 2
  selector:
    matchLabels: {app: ledger}
  template:
    spec:
      containers:
      - name: app
        volumeMounts:
        - name: data           # matches the claim template name
          mountPath: /data
  volumeClaimTemplates:        # one PVC per member: data-ledger-0, data-ledger-1
  - metadata:
      name: data
    spec:
      accessModes: [ReadWriteOnce]
      storageClassName: standard
      resources:
        requests:
          storage: 128Mi
```

Claim names follow `<template>-<statefulset>-<ordinal>`. Unlike a Deployment, the Pod template does not list a `persistentVolumeClaim` volume; the controller adds it per member.

## 3 · Architecture fit and ordering

The StatefulSet controller reconciles logical members and associated claims through the API. The scheduler still places each Pod; kubelet/runtime/storage still prepare execution. A stable member can remain Pending if compatible storage or feasible compute is unavailable.

The default `podManagementPolicy: OrderedReady` creates lower ordinals first and waits for readiness before advancing. Scale-down ordinarily removes higher ordinals first. `Parallel` changes Pod management behavior. Management policy, update strategy, readiness, and claim-retention policy are separate controls. [S1]

A not-ready member can block ordered progress. Default rolling update behavior can need manual intervention after a bad update; reverting a template is not a universal promise that every blocked member repairs itself. Prefer a deliberate recovery procedure over assuming the controller understands database health. [S1]

### Storage retention is explicit

By default, associated claims are retained when scaling down or deleting the StatefulSet. Current Kubernetes also supports `persistentVolumeClaimRetentionPolicy` controls for `whenScaled` and `whenDeleted`. Our fixture explicitly sets both to Retain. [S1]

Claim retention and PV reclaim policy are different layers. A retained PVC prevents releasing its storage merely because a member is scaled down. If that claim is later deleted, the bound PV's reclaim behavior becomes relevant. Inspect both layers before cleanup.

## 4 · Lab: replace a member, then scale down and up

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/statefulset.yaml"
k -n resources-lab rollout status statefulset/ledger --timeout=150s
k -n resources-lab get pods -l app=ledger -o wide
k -n resources-lab get pvc data-ledger-0 data-ledger-1
```

The template writes its member name to `/data/identity` on first startup, then sleeps. The headless Service expresses network identity; this fixture does not implement a network database server on its illustrative port.

Write a separate marker that the startup command does not recreate:

```bash
k -n resources-lab exec ledger-0 -- sh -c \
  'printf "member-zero retained data\n" > /data/manual-marker'
OLD_UID="$(k -n resources-lab get pod ledger-0 -o jsonpath='{.metadata.uid}')"
k -n resources-lab get pvc data-ledger-0 -o jsonpath='{.metadata.uid}{"\n"}'
k -n resources-lab delete pod ledger-0
until NEW_UID="$(k -n resources-lab get pod ledger-0 -o jsonpath='{.metadata.uid}' 2>/dev/null)" &&
  [ -n "$NEW_UID" ] && [ "$NEW_UID" != "$OLD_UID" ]; do sleep 2; done
k -n resources-lab wait --for=condition=Ready pod/ledger-0 --timeout=150s
k -n resources-lab exec ledger-0 -- cat /data/manual-marker
echo "old=$OLD_UID new=$NEW_UID"
k -n resources-lab get pvc data-ledger-0 -o jsonpath='{.metadata.uid}{"\n"}'
```

Expect the name and claim to be reused, the Pod UID to change, and the independent marker to remain. Reading only a startup-generated member name would be a weaker data-retention test because a new empty disk could regenerate that same text.

Now observe claim retention:

```bash
k -n resources-lab scale statefulset/ledger --replicas=1
k -n resources-lab wait --for=delete pod/ledger-1 --timeout=90s
k -n resources-lab get pods -l app=ledger
k -n resources-lab get pvc data-ledger-1
k -n resources-lab scale statefulset/ledger --replicas=2
k -n resources-lab rollout status statefulset/ledger --timeout=150s
k -n resources-lab get pod ledger-1 -o jsonpath='{.spec.volumes[?(@.name=="data")].persistentVolumeClaim.claimName}{"\n"}'
```

`ledger-1` is gone while `data-ledger-1` stays Bound; the returning `ledger-1` mounts that same claim. The verifier also writes independent markers to both members and checks them across replacement and scale-down/up.

## 5 · What this solves, and what it leaves to the application

| Provided | Still needed | Related mechanism |
| --- | --- | --- |
| Stable logical member identity | Leader election, membership, replication, and quorum | Database protocol or an application-specific operator |
| Per-member storage association | Backend durability, topology, recovery, and backup | Storage design and restore tests |
| Ordered management | Meaningful readiness and safe membership transitions | Application health and change procedures |
| Replacement execution | Proof that an old member can no longer act | Fencing and failure recovery |

Be careful with force deletion and network partitions. Removing a Pod object from the API does not prove that its old process has stopped on an unreachable machine. A stateful system must avoid two processes acting as the same logical member or writer. StatefulSet identity is useful infrastructure; it is not a substitute for fencing. [S1]

Choose a Deployment when replicas are interchangeable and no stable per-replica identity is required. Choose a StatefulSet when those identities or ordering semantics are part of the application's contract. Choosing StatefulSet for every application with any persistent data adds complexity without automatically improving correctness.

## 6 · Predict before checking

1. Does the returning `ledger-0` have to retain its old Pod UID?
2. Does `volumeClaimTemplates` replicate member 0's bytes to member 1?
3. Does the fixture's scale-down delete member 1's PVC?
4. Does force-deleting an unreachable member prove it stopped executing?

<details>
<summary>Check your reasoning</summary>

1. No. Logical identity and API object identity differ.
2. No. Claims provision storage; replication belongs elsewhere.
3. No. The explicit retention policy keeps it.
4. No. Establish fencing/recovery evidence separately.

</details>

## Expected result

The replaced `ledger-0` has a new Pod UID but the same name, PVC UID, and manual marker; scale-down retains `data-ledger-1` and scale-up reuses it. Database replication, quorum, fencing, and storage failover are not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [StatefulSets](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) — identity, ordering, claims, retention, updates, and limitations.
- **[S2]** [Basic StatefulSet tutorial](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/) — observable member, network, and storage behavior.
- **[S3]** [Persistent volumes](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) — independent storage lifecycle and reclamation.

**Next:** [Jobs](27-jobs.md) — reconcile finite work toward successful completion.
