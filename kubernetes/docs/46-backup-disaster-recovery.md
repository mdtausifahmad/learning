# 46 · Backup/restore and disaster recovery: prove recoverability

**Problem → a complete recovery set → measured service recovery** · About 50 minutes

[Previous: control-plane resilience](45-control-plane-resilience.md) · [Learning journey](../README.md) · [Next: upgrades and API compatibility](47-upgrades-api-compatibility.md)

Canvas frame **46 · Backup and disaster recovery — prove recoverability**

## 1 · The problem: replication can faithfully preserve the wrong state

An operator deletes important application records, or a control-plane data store is lost beyond ordinary member recovery. Replicas may all contain the deletion. A Git repository can reconstruct some declarations but does not contain the current database or every bootstrap dependency.

**Backup and disaster recovery** provide protected recoverable state and a rehearsed path back to a useful service. Snapshot creation, integrity checks, logical recovery, application correctness and completion within a target are different milestones. [S1–S4]

**Analogy:** Keep protected historical records and rehearse reopening a shop after losing both its stock records and its operating equipment.

**Where it breaks:** A readable archive may omit the key needed to decrypt it, or the inventory and payment records may come from incompatible points in time.

**Web thread:** Restoring `web`'s Deployment object is insufficient if its volume, database, image or dependency access cannot be recovered.

## The visual model

![A recovery set includes API state, application data and rebuild inputs; separate RPO and RTO examples show data-loss interval and elapsed useful-service recovery.](../diagrams/markdown/46-backup-disaster-recovery.png)

[Full-size diagram](../diagrams/markdown/46-backup-disaster-recovery.png) · [Vector SVG](../diagrams/46-backup-disaster-recovery.svg) · [Editable frame](../diagrams/46-backup-disaster-recovery.excalidraw)

## 2 · Inventory what each copy contains

| Recovery item | What it can recover | What it does not automatically recover |
| --- | --- | --- |
| etcd snapshot | Kubernetes API state held in that store at the snapshot point | PVC filesystem contents, external databases, all host/bootstrap files |
| Application/database backup | The contents covered by that engine's recovery contract | Other stores' matching state or all external side effects |
| Source, charts and image artifacts | Rebuild inputs and intended configuration | Current durable business data |
| Configuration and required keys | Ability to bootstrap/decrypt/use other recovered state | A correct, consistent application by themselves |
| DNS, networking, provider/account dependencies | Access and routing needed for useful service | A universal guarantee that a new environment is ready |

etcd stores API objects, including volume declarations; a PV or PVC object is not the data stored on the corresponding backend. Kubernetes' etcd operating guide and storage model must be combined with the selected database/storage provider's own backup contract. [S1]

If encryption at rest is configured, the recovery set must include the appropriate configuration and key/KMS dependency. Keeping encrypted records without a recoverable decryption path does not establish recovery. Key protection and KMS recovery need system-specific implementation; [identity](53-serviceaccounts-authentication.md) and [RBAC](54-rbac.md) explain related access boundaries. The dependency belongs in this inventory now. [S3]

Cross-store recovery requires an application consistency design. For example, restoring order records from one time and payment records from another may violate a business invariant. A storage snapshot's technical consistency is not automatically a distributed business transaction boundary.

## 3 · Separate RPO from RTO

**Recovery point objective (RPO)** expresses tolerated data loss measured in time. **Recovery time objective (RTO)** expresses the tolerated time to restore the required service. They are objectives; observed recovery may miss them. [S4]

In the synthetic example, failure occurs at 08:00 and the latest usable recovery point is 07:40. The potential loss interval is twenty minutes, which misses a fifteen-minute RPO. A job labelled “successful at 07:55” does not fix that if its actual recoverable data point is older.

The example recovery stages are deliberately assumed to be sequential:

| Stage | Assumed minutes |
| --- | ---: |
| Detect and initiate recovery | 5 |
| Provision required infrastructure | 10 |
| Restore covered state | 7 |
| Start the application/dependencies | 8 |
| Validate useful behavior and accept recovery | 12 |
| **Total** | **42** |

That misses a thirty-minute RTO even though the restore stage takes only seven minutes. A real runbook can perform some work in parallel; measure its actual critical path and agreed start/finish boundaries. These numbers are a planning model, not stopwatch measurements from this workspace.

## 4 · etcd recovery has consumer and membership semantics

The official etcd 3.6 recovery guide distinguishes taking a snapshot with `etcdctl` from restoring with `etcdutl`. It describes snapshot integrity, creating new data directories and a new logical cluster with new member/cluster identities. Match the procedure to the actual etcd release and distribution. [S2]

Restoring an older etcd revision also affects clients with watches and informer caches. The guide recommends revision-bump handling for Kubernetes and explains `--bump-revision` with `--mark-compacted` to invalidate watch/cache assumptions. Restoring the bytes alone without the consumer recovery procedure can leave controllers with inconsistent assumptions. [S2]

Do not improvise a restore into a running data directory. Design an isolated rehearsal with a known snapshot, correct membership/bootstrap configuration and a clear relationship to any old members. Managed control-plane restore procedures and ownership may differ from self-managed kubeadm.

## 5 · Lab: a deliberately small public-file recovery exercise

```bash
python3 scripts/verify-staff-lessons.py --section recovery
```

The script writes public synthetic order/payment JSON into a temporary recovery location, checks its SHA-256, parses it, verifies referential/amount invariants and detects an altered-byte mismatch. It then checks the twenty-minute loss interval and forty-two-minute sequential recovery model.

This is **not** an etcd snapshot, PV restore, database recovery or disaster-recovery rehearsal. A hash demonstrates integrity against the expected bytes; the small application invariants demonstrate only those selected relationships. Neither establishes the completeness of a real recovery set.

Use the [recovery worksheet](../labs/45-52-staff/recovery-plan.md) to specify actual coverage, usable point, consistency requirements, keys/dependencies, location, owner, restore steps and acceptance evidence. The [lab guide](../labs/45-52-staff/README.md) keeps the public-file exercise separate from dangerous cluster operations.

## 6 · Tradeoffs and the decision a staff engineer owns

| Choice | Cost or remaining problem | Related mitigation |
| --- | --- | --- |
| More frequent protected copies | Storage, bandwidth and operating overhead | Choose frequency from RPO and actual recovery lag |
| Replication for availability | Logical errors can propagate | Historical protected recovery points |
| Separate environments/locations | Bootstrap and dependency complexity | Rehearse the complete recovery set |
| Aggressive RTO | More warm capacity and automation work | Prioritize the critical user operation and recovery path |
| Automated rebuild from Git | Data and external dependencies remain outside Git | Independent backup/restore and application validation |

At staff level, define recovery by the operation users need, not by a component's healthy status. Assign authority to choose a recovery point, accept data loss, coordinate external systems and declare useful service restored. A restore runbook without these decisions can be technically correct and operationally unusable.

## 7 · Predict before checking

1. Does an etcd snapshot include PVC filesystem bytes?
2. Does a matching hash prove all recovery dependencies are present?
3. Is a seven-minute restore sufficient evidence of a seven-minute RTO?
4. Can independent stores' successful restores still leave invalid business state?

<details>
<summary>Check your reasoning</summary>

1. No. API metadata and backend data have separate recovery contracts.
2. No. It checks expected bytes, not complete recovery coverage.
3. No. Include the agreed end-to-end recovery path.
4. Yes. Validate a consistent recovery point and application invariants.

</details>

## Evidence and limits

On **28 November 2026**, the public JSON round trip, tamper detection, selected invariants and planning arithmetic passed. Both illustrative objectives were missed by their model inputs. No live store, snapshot, volume or application recovery was performed. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Operating etcd for Kubernetes](https://kubernetes.io/docs/tasks/administer-cluster/configure-upgrade-etcd/) — etcd backup/restore responsibilities and cluster integration.
- **[S2]** [Official etcd 3.6 disaster recovery](https://etcd.io/docs/v3.6/op-guide/recovery/) — snapshot tools, integrity, new membership and revision/watch recovery.
- **[S3]** [Kubernetes encryption at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) — encryption configuration and key/provider dependencies.
- **[S4]** [Google Cloud disaster-recovery planning guide](https://docs.cloud.google.com/architecture/dr-scenarios-planning-guide) — RPO, RTO and recovery planning. These are general definitions here, not a claim that this course uses that provider.

**Next:** [Upgrades and API compatibility](47-upgrades-api-compatibility.md) — evolve the platform without breaking its consumers.
