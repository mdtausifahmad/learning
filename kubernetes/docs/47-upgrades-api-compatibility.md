# 47 · Upgrades and API compatibility: manage change over time

**Problem → consumer compatibility → gated platform evolution** · About 45 minutes

[Previous: disaster recovery](46-backup-disaster-recovery.md) · [Learning journey](../README.md) · [Next: failure-domain design](48-failure-domain-design.md)

Canvas frame **47 · Upgrades and APIs — manage compatibility over time**

## 1 · The problem: healthy on the old version does not mean compatible with the target

A `web` chart still renders a removed API version, or an operator calls an endpoint the target API server no longer serves. Separately, a Node component is upgraded before every API server it can reach supports that version. Normal application health before the upgrade does not expose either problem.

Safe upgrades treat component-version support, API availability, resource semantics, stored representation and workload behavior as related but distinct compatibility questions. The solution is an inventory of consumers and dependencies, migration before removal, target-version rehearsal and a version-specific operating runbook. [S1–S4]

**Analogy:** Replace a transport system while vehicles and stations temporarily use different generations of signalling.

**Where it breaks:** A vehicle fitting the track does not prove it understands every signal or can still operate after a schema change.

**Web thread:** The consumer set now includes kubectl, CI renderers, GitOps, controllers/operators, add-ons, workload API objects and infrastructure integrations.

## The visual model

![Component version skew and API semantic compatibility form separate gates; consumer inventory, target rehearsal and progressive verification guide the upgrade.](../diagrams/markdown/47-upgrades-api-compatibility.png)

[Full-size diagram](../diagrams/markdown/47-upgrades-api-compatibility.png) · [Vector SVG](../diagrams/47-upgrades-api-compatibility.svg) · [Editable frame](../diagrams/47-upgrades-api-compatibility.excalidraw)

## 2 · Read version skew as an intersection of constraints

The official policy consulted on **28 November 2026** describes modern Kubernetes component rules, while deployment tools/providers can impose tighter restrictions. It is not permission to run every combination allowed by one table entry. [S1]

| Component | Selected rule from the consulted policy |
| --- | --- |
| HA kube-apiserver replicas | Newest/oldest supported minor versions differ by at most one |
| Modern kubelet | Must not be newer than kube-apiserver; may be up to three minors older |
| Scheduler/controller-manager | Must not be newer than API servers they reach; normally match, with up to one older minor for live upgrade |
| kubectl | Within one minor older or newer than kube-apiserver |

If a load balancer can route to API servers at **1.36 and 1.37**, a kubelet at **1.37** is too new for the 1.36 server. Applying the selected kubelet rule to *both* servers leaves 1.34–1.36. That does not imply each of those versions is recommended by your distribution, supported by every add-on, or an acceptable steady-state maintenance policy.

Kubeadm's documented sequence upgrades control-plane and Node components in stages, with its own prerequisites and restrictions; skipping minor versions is not supported by that kubeadm procedure. Follow the actual version/provider guide rather than extrapolating from this small example. [S4]

## 3 · API migration changes behavior, not only a string

A version can be deprecated while still served, then removed in a later release. Declared API version, served endpoint, stored representation and clients' request behavior are different facts. Review the target release's deprecation guide and any custom API's conversion/storage procedure. [S2, S3]

The historical PDB example is particularly instructive:

| Version | Empty `spec.selector: {}` behavior |
| --- | --- |
| policy/v1beta1 | Selects no Pods |
| policy/v1 | Selects all Pods in the namespace |

The beta PDB API stopped being served in **1.25**. Blindly replacing its version string can therefore change which workload a budget protects. The [reviewed example](../labs/45-52-staff/migrated-pdb.example.yaml) uses an explicit selector instead. [S2]

The `networking.k8s.io/v1beta1` Ingress endpoint stopped being served in **1.22**, and migration also changes resource structure and required fields. A scanner flag is a starting point for migration, not an automatic semantic conversion. [S2]

## 4 · Build an inventory that includes active consumers

Inspect source manifests **and rendered output**, especially charts with conditional version branches. Inventory operators, CNI/CSI, admission integrations, metrics providers, cluster add-ons and running API clients. Repository scanning alone cannot reveal every endpoint a long-running binary calls.

Use available audit/usage evidence, release notes and supported matrices to connect those consumers to target APIs. Absence of a string in YAML does not establish absence of deprecated API calls. Custom resources also need a version/conversion/storage review; [lesson 57](57-crds.md) develops that custom API lifecycle. [S1–S4]

A useful rehearsal includes:

1. Migrating known consumers before removal.
2. Validating target admission and semantic behavior with representative rendered resources.
3. Following the supported upgrade order and observing the temporary skew.
4. Checking scheduling, storage, networking, reconciliation and `web`'s real operation.
5. Demonstrating the applicable recovery path rather than assuming a binary downgrade reverses all state.

The distribution/provider controls whether downgrade or control-plane rollback is supported. API/data migration and external side effects can have separate recovery constraints.

## 5 · Lab: a small catalogue and a skew calculation

```bash
python3 scripts/verify-staff-lessons.py --section upgrades
```

The exercise reads two explicitly historical, nondeployable fixtures and flags their removed PDB and Ingress endpoints for a hypothetical 1.37 target. It checks the selected mixed-API-server kubelet calculation and requires an explicit modern PDB selector.

The catalogue contains only three known API/kind pairs. A clean result means **no finding in that catalogue**, not “all resources and active clients are compatible.” No target API server performs admission, and no kubeadm or managed-cluster upgrade runs.

Read [legacy input](../labs/45-52-staff/legacy-apis.example.yaml) and [the modern PDB example](../labs/45-52-staff/migrated-pdb.example.yaml). Explain why the old empty selector cannot be migrated mechanically. Then use the [design worksheet](../labs/45-52-staff/design-review.md) to name additional consumers the offline catalogue cannot see.

## 6 · Tradeoffs and staff-level decisions

| Choice | Cost or gap | Related approach |
| --- | --- | --- |
| Delay upgrades | Accumulates migration work and support exposure | A maintained upgrade cadence and dependency inventory |
| Keep long mixed-version overlap | More compatibility combinations and operating ambiguity | Supported staged runbook and bounded transition |
| Scan manifests | Misses some active clients and behavioral changes | Runtime usage evidence and target rehearsal |
| Automate upgrades | Can repeatedly execute a flawed plan | Explicit gates and recovery acceptance criteria |
| Restore old platform state | May not reverse data/application changes | A tested recovery set and compatibility boundary |

At staff level, make compatibility an owned platform contract. Assign the platform/provider version sequence, application API migration, add-on support and evidence collection to named owners. A change window without these responsibilities can stall on a consumer nobody knew existed.

## 7 · Predict before checking

1. Can a kubelet at 1.37 safely reach a mixed 1.36/1.37 API pool under this policy?
2. Does replacing policy/v1beta1 with policy/v1 preserve an empty PDB selector's meaning?
3. Does a clean source scan prove all active clients are compatible?
4. Is restoring an older binary guaranteed to reverse a platform/data migration?

<details>
<summary>Check your reasoning</summary>

1. No; it would be newer than the 1.36 server.
2. No; review the semantic difference and use explicit intent.
3. No. Inventory and test active consumers too.
4. No. Follow the supported recovery contract for the actual distribution and state.

</details>

## Evidence and limits

The small catalogue found both historical inputs, and the selected skew/selector checks passed offline on **28 November 2026**. No live usage inventory, API conversion, target admission, component upgrade or recovery was tested. [Recorded checks](../labs/45-52-staff/verification.json)

## Official sources

- **[S1]** [Version skew policy](https://kubernetes.io/releases/version-skew-policy/) — component and mixed-API-server constraints; recheck for the target release.
- **[S2]** [Deprecated API migration guide](https://kubernetes.io/docs/reference/using-api/deprecation-guide/) — removed endpoints and semantic/structural changes.
- **[S3]** [API deprecation policy](https://kubernetes.io/docs/reference/deprecation-policy/) — version lifecycle and compatibility commitments.
- **[S4]** [Kubeadm upgrade](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/) — prerequisites, sequencing and supported operation.

**Next:** [Failure-domain design](48-failure-domain-design.md) — make redundant copies survive the failures you actually intend to tolerate.
