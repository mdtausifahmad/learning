# Staff engineering labs · Lessons 45–52

These exercises connect platform guarantees to assumptions, failure paths and owners. Run from the repository root. They need Python 3 with PyYAML; the verifier uses no cluster or network commands.

```bash
python3 scripts/verify-staff-lessons.py
```

[Recorded results](verification.json) · [Design review worksheet](design-review.md) · [Recovery plan worksheet](recovery-plan.md) · [Official source index](official-sources.json) · [Learning journey](../../README.md)

## Work through one boundary at a time

| Lesson | Command suffix | Exercise and its practical limit |
| --- | --- | --- |
| [45 · Control plane resilience](../../docs/45-control-plane-resilience.md) | `--section quorum` | Voting-majority arithmetic, including 2+2+1 partition; no consensus protocol or actual failure |
| [46 · Disaster recovery](../../docs/46-backup-disaster-recovery.md) | `--section recovery` | Public JSON file round-trip/invariants and modeled RPO/RTO; no etcd/database/PV restore |
| [47 · Upgrades and APIs](../../docs/47-upgrades-api-compatibility.md) | `--section upgrades` | Tiny removed-API catalogue, PDB semantics and selected skew intersection; no target admission or upgrade |
| [48 · Failure domains](../../docs/48-failure-domain-design.md) | `--section failure_domains` | Surviving slots and one specified spread calculation; no scheduler or zone failure |
| [49 · Multi-tenancy](../../docs/49-multi-tenancy.md) | `--section tenancy` | CPU quota accounting and fixture checks; no real admission or isolation enforcement |
| [50 · Capacity and cost](../../docs/50-capacity-cost.md) | `--section capacity_cost` | Tiny CPU/memory packing and invented price calculation; no provider bill or service load test |
| [51 · SLOs](../../docs/51-slos.md) | `--section slos` | Synthetic request ratios, budget and burn gate; no telemetry or notification delivery |
| [52 · Platform interfaces](../../docs/52-platform-interfaces-ownership.md) | `--section platform` | Local input validation and Deployment/Service generation; no installed API/controller or running application |

Append a suffix to `python3 scripts/verify-staff-lessons.py`. Full runs update `verification.json`; section runs write `verification-SECTION.json` without replacing the full result. `--render-contract` prints the example resources and does not save/apply them.

Before each run, predict the result from the lesson diagram. Afterwards explain which assumption would make the model's conclusion invalid in a real platform. A passing arithmetic check is useful evidence about the model, not proof of the corresponding distributed-system guarantee.

## Files to inspect

- [Historical API examples](legacy-apis.example.yaml) deliberately contain removed endpoints. They are input for a small scanner, not deployment instructions.
- [Migrated PDB](migrated-pdb.example.yaml) uses an explicit selector to avoid an empty-selector semantic change.
- [Spread example](spread.example.yaml) is a Pod-spec fragment for reasoning, not a complete object.
- [Quota and defaults](tenant-budget.example.yaml) are example objects for a namespace that this exercise does not create. The model checks selected CPU accounting only.
- [Workload contract](workload-contract.example.yaml) is plain course input, not a CRD. Its digest and registry are synthetic. Generated resources omit production health/security/data policies and are not a deployable application.
- [env.sh](env.sh) optionally defines a `k` helper for read-only inspection targeting the course kubeconfig/context. Sourcing it does not start a cluster.

## Verification on 28 November 2026

All eight offline exercises passed. “Passed” means the stated assertions matched their deliberately bounded models. Some results demonstrate failed objectives: the recovery model misses RPO/RTO and the selected spread model blocks replacement.

The course API was checked read-only using explicit kubeconfig `labs/07-local-cluster/.state/kubeconfig` and context `kind-k8s-visual-lab`; the localhost endpoint refused connection. No cluster mutations were performed. HA, etcd restore, upgrade, zone-loss, tenant-enforcement, live billing and alert-delivery drills remain unrun.

The [source index](official-sources.json) records 29 official pages fetched successfully on the lesson date, with resolved URLs and content hashes. Kubernetes and etcd facts use their own official documentation; cost allocation uses OpenCost, SLOs use the official Google SRE Workbook, and recovery planning also cites the official Google Cloud architecture guide. Examples, equations, interface and ownership tables are original course teaching material.

## Staff-level review output

Complete the two worksheets for one actual service before claiming a platform guarantee. Name the failure assumption, expected user outcome, owned dependency set, required capacity, change constraints and recovery acceptance evidence. Mark unknowns explicitly. Security and extension implementation remains deferred; required boundaries must still be identified in the design.
