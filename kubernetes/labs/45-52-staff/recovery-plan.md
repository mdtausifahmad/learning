# Backup, restore and disaster recovery worksheet

[Lab index](README.md) · [Lesson 46](../../docs/46-backup-disaster-recovery.md) · [Design review](design-review.md)

This is a planning template, not a destructive restore procedure. Use the supported runbook for the actual distribution/provider, etcd version and data system in an isolated rehearsal environment.

## 1 · Define useful recovery

- Service operation and data invariants to restore: **fill in**.
- Incident start/failure reference and how it is detected: **fill in**.
- RPO (maximum acceptable data-loss interval) and owner: **fill in**.
- RTO (target time to useful recovered operation), its start/end definition and owner: **fill in**.
- Supported scenarios: accidental deletion, store loss, zone/region loss, corruption or another event: **fill in**.
- Incident lead, restore operator, data/application owner and provider escalation: **fill in**.

A snapshot file existing does not establish a recovery point that can actually be used. A process starting does not establish that the business operation is correct.

## 2 · Inventory the recovery set

| Item | Backup/source and consistency boundary | Retention / location / access owner | Restore dependency and validation |
| --- | --- | --- | --- |
| Kubernetes API state / etcd or provider equivalent | Fill in | Fill in | Fill in |
| Application DB and transaction/log position | Fill in | Fill in | Fill in |
| PV filesystem/block/object data | Fill in | Fill in | Fill in |
| Registry artifacts and referenced image digests | Fill in | Fill in | Fill in |
| Infrastructure/network/DNS/traffic configuration | Fill in | Fill in | Fill in |
| Bootstrap certificates, encryption keys and required external dependencies | Fill in | Fill in | Fill in |
| Configuration/delivery source and last known good versions | Fill in | Fill in | Fill in |

Record sensitive locations and access references in the appropriate protected system; do not put credentials in this worksheet. Avoid circular recovery dependencies: the restore tooling, credentials, keys or registry must be available when the original cluster is unavailable.

An etcd snapshot contains Kubernetes stored state, not every PVC's bytes or an external database. Git supplies versioned declarations, not a complete copy of live application state. Replication can also propagate deletion/corruption; it solves a different problem from retained recovery points.

## 3 · Prove the artifacts and consistency point

- Snapshot/data identity, version, timestamp and integrity metadata: **fill in**.
- Off-cluster retention and availability under the declared failure: **fill in**.
- Application-consistent point across stores, or documented reconciliation strategy: **fill in**.
- Required key/configuration versions available independently: **fill in**.
- Duplicate/replayed side-effect treatment and data invariants: **fill in**.

For etcd 3.6, distinguish snapshot capture with `etcdctl` from restore with `etcdutl`. Follow official version-specific guidance. The Kubernetes restore path must consider watch/informer revision assumptions; the official etcd recovery guidance describes revision bumping and marking compacted. Do not substitute this worksheet for its actual flags, sizing and operational sequence.

## 4 · Stage recovery and measure the critical path

| Stage | Prerequisites / owner | Planned duration | Observed start/end | Success check |
| --- | --- | --- | --- | --- |
| Detect and declare | Fill in | Fill in | Fill in | Fill in |
| Obtain usable target infrastructure | Fill in | Fill in | Fill in | Fill in |
| Restore control/data state in supported order | Fill in | Fill in | Fill in | Fill in |
| Start application and dependency integrations | Fill in | Fill in | Fill in | Fill in |
| Validate data and useful requests | Fill in | Fill in | Fill in | Fill in |
| Controlled traffic return and observation | Fill in | Fill in | Fill in | Fill in |

Some stages may overlap; measure the actual dependency path instead of blindly adding all activities. Include detection and validation in the chosen RTO definition. Do not overwrite or reconnect the original environment merely to shorten the worksheet's estimate.

## 5 · Interpret the course model

Failure reference 08:00 and latest usable recovery point 07:40 imply a **20-minute potential loss interval**. That misses the example 15-minute RPO. Actual lost records still depend on what happened during that interval and other recovery sources.

The synthetic sequential stages are detection 5 + provisioning 10 + restore 7 + application startup 8 + validation 12 = **42 minutes**. That misses a 30-minute RTO. These numbers are assumptions, not measured restore durations.

The verifier round-trips a public JSON order/payment fixture, checks a SHA-256 hash, detects a tampered payload and checks referential/amount invariants. This is a file-integrity and validation exercise. It does not test etcd, a database, a PV, an encryption-key recovery path or a production backup product.

## 6 · Acceptance record

- Recovered consistency point and measured potential loss: **fill in**.
- Actual elapsed time to useful service: **fill in**.
- Data invariants, user requests and dependency checks: **fill in**.
- Observed RPO/RTO result and evidence links: **fill in**.
- Roll-forward/rollback decision and traffic owner: **fill in**.
- Runbook gaps, next drill and accountable owner: **fill in**.

For the current course run, the real restore/drill fields remain **unrun**. Offline model success does not fill them.
