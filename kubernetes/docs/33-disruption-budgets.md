# 33 · Disruption budgets: admit voluntary eviction

**Problem → scoped admission rule → maintenance with a capacity floor** · About 35 minutes

[Previous: graceful termination](32-graceful-termination.md) · [Learning journey](../README.md) · [Next: logs](34-logs.md)

Canvas frame **33 · Disruption budgets — admit voluntary eviction**

## 1 · The problem: individually reasonable maintenance can remove too much

Two `web` replicas are Ready. Maintenance wants to remove a Pod so its Node can be serviced. If several maintenance actors independently remove replicas, the application may lose more capacity than intended.

A **PodDisruptionBudget**, or PDB, declares how many selected Pods should remain healthy, or how many may be unavailable, during covered voluntary disruptions. The Eviction API checks the budget before admitting an eviction. This is a coordination contract with a specific enforcement path. [S1–S3]

**Analogy:** A staffing rule requires enough checkout counters to remain open before a manager releases someone for a break.

**Where it breaks:** The staffing rule cannot prevent a power failure, and an open counter is not proof that every payment works.

**Web thread:** Keep the Deployment's rollout budget separate from the PDB. Both relate to availability, but different actors and deletion paths consult them.

## The visual model

![A two-replica workload with minAvailable two blocks eviction; reducing minAvailable to one allows one covered eviction, followed by controller replacement.](../diagrams/markdown/33-disruption-budgets.png)

[Full-size diagram](../diagrams/markdown/33-disruption-budgets.png) · [Vector SVG](../diagrams/33-disruption-budgets.svg) · [Editable frame](../diagrams/33-disruption-budgets.excalidraw)

## 2 · Select Pods, then choose one budget form

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: budget-web
  namespace: operations-lab
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: budget-web
```

The fixture deliberately selects only `budget-web`, a separate two-replica Deployment. Use **either** `minAvailable` **or** `maxUnavailable`, not both. Healthy Pods are determined through their Ready condition; percentage calculations and maxUnavailable depend on workload ownership and expected replica count. Use supported controller relationships. [S2]

Inspect `currentHealthy`, `desiredHealthy`, and `disruptionsAllowed` in status. A controller computes status and the API evaluates eviction requests; merely creating the PDB does not prove an eviction will be accepted. [S1–S3]

Percentages have surprising small-fleet effects. PDB percentage values round **up**. With one expected replica, `maxUnavailable: "30%"` permits one unavailable Pod: potentially 100% of the workload. Deployment maxUnavailable has a different rounding rule. [S2]

A `policy/v1` empty selector `{}` selects all Pods in the namespace; a null selector selects none. Always review the concrete selector instead of assuming an omitted or empty selection is harmless. [S2]

## 3 · Architecture fit and the protection boundary

| Operation | What a PDB does |
| --- | --- |
| Covered Eviction API request | Can reject when the budget would be violated; callers may retry |
| Normal `kubectl drain` | Uses eviction when supported, so budgets can block progress |
| Direct Pod or Deployment deletion | Does not provide the same eviction admission protection |
| Deployment's own rolling update | Governed by the workload's update policy; PDB does not constrain that deletion path |
| Node failure or other involuntary disruption | Cannot prevent the failure; unavailability affects the remaining budget |

An admitted eviction starts graceful termination. A workload controller creates replacement work; the PDB does not create replicas, supply capacity, or guarantee that startup succeeds. A strict budget plus no spare placement capacity can stall maintenance. [S1–S4]

The `unhealthyPodEvictionPolicy` also matters for draining unhealthy Pods. The default `IfHealthyBudget` and the optional `AlwaysAllow` policy make different maintenance tradeoffs. Review the official guidance and application needs instead of bypassing a blocked drain without diagnosis. [S2]

## 4 · Lab: exercise eviction admission without draining the Node

After [shared setup](../labs/30-38-operations/README.md):

```bash
source labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/budget-web.yaml" -f "$COURSE_LAB/budget.yaml"
k -n operations-lab rollout status deployment/budget-web --timeout=120s
k -n operations-lab get pdb budget-web -o yaml
```

Once currentHealthy is two, disruptionsAllowed should be zero. The reproducible verifier sends a `policy/v1` Eviction to the selected Pod's `/eviction` endpoint, verifies rejection, relaxes minAvailable to one, verifies admission and replacement, then restores minAvailable two:

```bash
python3 scripts/verify-operation-lessons.py --section disruption_budgets
```

Read [the exact eviction sequence](../scripts/verify-operation-lessons.py) and [the payload shape](../labs/30-38-operations/budget-eviction.json). The script fills in the actual Pod name; the JSON fixture contains a placeholder. A plain `kubectl delete pod` would test a different path.

## 5 · Tradeoffs and related solutions

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Block excessive covered evictions | Maintenance may wait indefinitely | Spare replicas/capacity and a documented maintenance plan |
| Count healthy replicas | Count may not represent quorum, throughput or business health | Application-specific redundancy and health signals |
| Select a workload set | Wrong selectors protect the wrong set | Labels, ownership review and status inspection |
| Coordinate planned disruption | Cannot stop Node or zone failure | Topology spread, replication and recovery |
| Admit one safe-looking removal | Replacement may remain Pending | Scheduling and node autoscaling |

At staff level, calculate budgets against the workload's actual redundancy model and each failure domain. Evaluate rollouts, concurrent maintenance, autoscaler consolidation and involuntary failures together. A PDB is a useful input to availability design, not the availability design itself.

## 6 · Predict before checking

1. Can two Ready replicas with minAvailable two admit a covered healthy-Pod eviction?
2. Does a PDB stop the Node from failing?
3. Does it make direct deletion equivalent to eviction?
4. With one replica, does maxUnavailable 30% prohibit eviction?

<details>
<summary>Check your reasoning</summary>

1. Normally no; the healthy count would fall below the budget.
2. No.
3. No; the API paths differ.
4. No. The percentage rounds up to one.

</details>

## Expected result and observed scope

On **22 November 2026**, minAvailable two blocked eviction; minAvailable one allowed it, and the controller restored two Ready replicas. The strict budget was restored. No Node drain or involuntary failure was performed. [Recorded checks](../labs/30-38-operations/verification.json)

## Official sources

- **[S1]** [Pod disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) — voluntary/involuntary scope and rollout limits.
- **[S2]** [Configure a PDB](https://kubernetes.io/docs/tasks/run-application/configure-pdb/) — selectors, rounding, status and unhealthy-Pod policy.
- **[S3]** [API-initiated eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/api-eviction/) — admission and graceful deletion.
- **[S4]** [Safely drain a Node](https://kubernetes.io/docs/tasks/administer-cluster/safely-drain-node/) — maintenance workflow and blocking conditions.

**Next:** [Logs](34-logs.md) — preserve evidence across container attempts and replacements.
