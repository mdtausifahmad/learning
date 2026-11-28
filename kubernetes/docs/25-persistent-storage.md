# 25 · PV/PVC and StorageClasses: data beyond a Pod's lifetime

**Problem → volume lifetime → storage claim and provisioning** · About 50 minutes

[Previous: taints and tolerations](24-taints-tolerations.md) · [Learning journey](../README.md) · [Next: StatefulSets](26-statefulsets.md)

Canvas frame **25 · PV / PVC / StorageClass — data lifetimes**

**Analogy:** A PVC is like a rental request, a PV like a provisioned locker, and a StorageClass like the locker service.

**Where it breaks:** Binding, mounting, reclaim, and backend durability have distinct contracts.

**Web thread:** Keep `web` stateless in this example; attach a claim only when its data needs a persistent lifecycle. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: the replacement Pod starts with an empty world

A process writes a file inside its container. After replacement, the application needs that file, but container execution is disposable. A replacement Pod can run elsewhere and has a new identity.

Pinning a workload to a machine path couples data location to execution placement. Kubernetes separates a workload's **request for storage** from the **storage resource supplied**. Before learning those objects, distinguish the lifetimes they are meant to solve. [S1, S2]

## The visual model

![Persistent storage diagram: a Pod references a namespaced PVC, which binds to a cluster-scoped PV representing actual backend storage; a StorageClass drives provisioning, and different volume forms have different lifetimes.](../diagrams/25-persistent-storage.png)

[Full-size diagram](../diagrams/25-persistent-storage.png) · [Vector SVG](../diagrams/25-persistent-storage.svg) · [Editable frame](../diagrams/25-persistent-storage.excalidraw)

The API relationship arrows explain references and provisioning. File reads do not stream through a PVC API object.

## 2 · First choose the lifetime

| Location | Lifetime / role | Suitable example |
| --- | --- | --- |
| Container writable layer | Tied to that container execution | Disposable generated files |
| `emptyDir` volume | Created for a Pod; survives container crashes within that Pod, removed when the Pod is removed | Shared scratch space or cache |
| Persistent volume through a claim | Lifecycle independent of a particular Pod | Data a replacement must reopen |

`emptyDir` can use Node storage or a memory-backed medium. Memory-backed writes count toward the memory of the container that wrote them; Lesson 20 used that behavior in its bounded OOM experiment. It is still Pod-scoped storage, not persistence across Pod replacement. [S1]

Persistence describes a lifecycle boundary. It does not by itself mean replication, snapshots, backup, encryption, or survival of every machine/datacenter loss.

## 3 · Three objects and the actual backend

| Object | Scope | Responsibility |
| --- | --- | --- |
| **PersistentVolumeClaim (PVC)** | Namespace | Requests capacity, access mode, class, and other storage requirements |
| **PersistentVolume (PV)** | Cluster | Represents supplied storage and its capabilities, topology, and reclamation policy |
| **StorageClass** | Cluster | Describes a provisioner and provisioning policy/parameters |
| **Storage backend** | Implementation-specific | Stores the bytes and determines actual availability/durability characteristics |

A PVC binds exclusively to a compatible PV. The Pod references the claim by name in its namespace. A bound claim can remain after its consuming Pod disappears. [S2]

**Static provisioning:** an administrator pre-creates appropriate PVs. **Dynamic provisioning:** a configured provisioner uses a StorageClass to supply storage for a claim. Merely creating a class name or a YAML PVC does not install a driver or manufacture a working storage backend. Kubernetes commonly uses CSI integrations; our already installed local class uses a local-path provisioner. [S2–S4]

An explicit `storageClassName` requests that class. An omitted field can use the default class; an explicitly empty class name has different semantics and can request storage without a class. Check the actual cluster defaults rather than assuming `standard` exists everywhere. [S2, S3]

The Pod never names the PV. It names the **claim**, then mounts the volume into a container:

```yaml
# PersistentVolumeClaim
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: standard
  resources:
    requests:
      storage: 128Mi
---
# Pod template (excerpt)
spec:
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: course-data   # PVC in the same namespace
  containers:
  - name: app
    volumeMounts:
    - name: data               # matches volumes[].name
      mountPath: /data
```

### Modes and capacity are contracts to inspect

- `ReadWriteOnce` (RWO): read-write access from one **Node**; multiple Pods on that Node may still use it.
- `ReadOnlyMany` (ROX): read-only mounting capability across Nodes.
- `ReadWriteMany` (RWX): read-write mounting capability across Nodes.
- `ReadWriteOncePod` (RWOP): single-Pod access constraint, requiring supported CSI storage and prerequisites.

Support depends on the storage integration. Ordinary access mode declarations are not a general application authorization or filesystem write-protection mechanism. In particular, RWO is not a distributed single-writer lock. [S2]

Likewise, requested capacity participates in matching/provisioning; do not infer a universally enforced per-directory filesystem quota from `requests.storage: 128Mi`. Verify the selected backend's actual behavior.

## 4 · Storage and scheduling must agree

A volume may be available only in a zone or on a particular Node. Binding/provisioning it immediately without knowing the Pod's placement requirements can leave compute and storage incompatible.

`volumeBindingMode: WaitForFirstConsumer` delays binding/provisioning until there is a consuming Pod and coordinates with scheduling constraints. Pending can be expected during this wait. Do not bypass the scheduler with `nodeName` in that flow; use scheduler-aware selection/affinity. [S3]

After binding and placement, kubelet and the storage integration prepare the mount. `Bound` does not prove attachment/mount success or application data correctness. Diagnose claim events, PV topology, Pod scheduling, mount events, and application reads separately.

## 5 · Lab: compare a PVC with emptyDir after replacement

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k get storageclass standard -o yaml
k apply -f "$COURSE_LAB/pvc.yaml"
k -n resources-lab get pvc course-data
k apply -f "$COURSE_LAB/volume-reader.yaml"
k -n resources-lab rollout status deployment/volume-reader --timeout=120s
```

The local `standard` class uses `WaitForFirstConsumer`. On a first run, expect the claim to be Pending before the consuming Pod exists, then Bound. On later runs it may already be Bound; reapplying a retained claim does not recreate that initial transition.

Write public teaching markers to both locations, then replace the managed reader Pod:

```bash
LAB_READER="$(course_resource_pod volume-reader)"
OLD_UID="$(k -n resources-lab get pod "$LAB_READER" -o jsonpath='{.metadata.uid}')"
k -n resources-lab exec "$LAB_READER" -- sh -c \
  'printf "persistent teaching marker\n" > /data/note; printf "temporary\n" > /scratch/note'
k -n resources-lab delete pod "$LAB_READER"
LAB_READER="$(course_replacement_pod volume-reader "$OLD_UID")"
k -n resources-lab exec "$LAB_READER" -- cat /data/note
k -n resources-lab exec "$LAB_READER" -- test ! -f /scratch/note
k -n resources-lab get pvc course-data -o wide
```

The PVC-backed marker remains; the `emptyDir` marker disappears. The reader's startup command does not recreate those files. This makes the observation a meaningful persistence check.

The Deployment uses Recreate for this single-consumer teaching example. That avoids deliberately overlapping its replacement Pods, but is not a general database fencing or high-availability design.

## 6 · Plan deletion and recovery before declaring durability

A released PV's reclaim policy can be **Retain** or **Delete**. Retain leaves manual reclamation/data handling responsibilities. Delete can remove both the PV and its backing storage asset, depending on the integration. Dynamically provisioned PVs inherit the StorageClass policy at creation; changing a class later does not retroactively rewrite every existing PV. [S2, S3]

Our local class has **Delete** reclaim policy. The lab retains its claims and teaching data; deleting a claim or its namespace is not the cleanup step demonstrated here.

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Data survives Pod replacement | Node-local backend can still be lost with its Node/cluster | Replicated storage, backup/restore, and failure tests |
| Application requests a class | Capacity, latency, access, and topology vary | Platform storage offerings and driver capabilities |
| Claims separate storage from Pods | Per-replica membership still needs identity | StatefulSets |
| A retained volume preserves bytes | It may preserve corruption or obsolete data too | Recovery points, restore validation, retention policy |

Surviving Pod replacement on one local Node proves one lifecycle boundary, not disaster recovery; define backup, restore, and deletion ownership separately.

## 7 · Predict before checking

1. Does `emptyDir` survive a container restart within the same Pod? What about Pod replacement?
2. Does RWO mean exactly one Pod can write?
3. Does a bound PVC prove data survives deleting the local cluster?
4. Can WaitForFirstConsumer legitimately leave a new unused claim Pending?

<details>
<summary>Check your reasoning</summary>

1. It survives the container restart, but not removal/replacement of the Pod.
2. No. RWO is a Node-level access mode.
3. No. Backend durability and failure recovery remain separate.
4. Yes. The first consumer supplies placement context.

</details>

## Expected result

The claim binds once its first consumer is scheduled; the PVC marker survives reader Pod replacement and the `emptyDir` marker is gone. The local backend is local-path with Delete reclaim policy. Node/cluster-loss recovery and quota enforcement are not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Volumes](https://kubernetes.io/docs/concepts/storage/volumes/) — container/Pod lifetimes and `emptyDir`.
- **[S2]** [Persistent volumes](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) — claims, binding, modes, lifecycle, topology, and reclamation.
- **[S3]** [StorageClasses](https://kubernetes.io/docs/concepts/storage/storage-classes/) — provisioners, defaults, reclaim policy, and delayed binding.
- **[S4]** [Dynamic volume provisioning](https://kubernetes.io/docs/concepts/storage/dynamic-provisioning/) — supplying storage on demand.

**Next:** [StatefulSets](26-statefulsets.md) — give each logical replica a stable identity and its own claim.
