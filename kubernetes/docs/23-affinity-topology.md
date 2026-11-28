# 23 · Affinity and topology spread: placement relationships

**Problem → relationship rules → failure-domain placement** · About 45 minutes

[Previous: scheduling](22-scheduling.md) · [Learning journey](../README.md) · [Next: taints and tolerations](24-taints-tolerations.md)

Canvas frame **23 · Affinity & spread — placement relationships**

**Analogy:** Affinity is like seating preferences and topology spread is like balancing groups across rooms.

**Where it breaks:** Labels and eligible domains determine the calculation, and a hard rule can leave work waiting.

**Web thread:** Spread `web` replicas across failure domains only when the required labels and capacity exist. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-04)

## 1 · The problem: three replicas can share one failure

The application has three replicas, but all run on one machine. A single machine failure removes them together. Another application needs a helper near an existing component, while a hardware-specific task needs a particular Node pool.

Replica count expresses how many Pods should exist. It does not fully express the placement relationships that make those replicas useful. **Node affinity**, **Pod affinity/anti-affinity**, and **topology spread constraints** supply different relationship rules to the scheduler. [S1, S2]

## The visual model

![Affinity and topology spread diagram: Node-label requirements, relationships with existing Pods, and distribution across labeled domains are separate placement tools. Example zone counts show a hard skew calculation.](../diagrams/23-affinity-topology.png)

[Full-size diagram](../diagrams/23-affinity-topology.png) · [Vector SVG](../diagrams/23-affinity-topology.svg) · [Editable frame](../diagrams/23-affinity-topology.excalidraw)

The three-zone drawing is an explanatory example. The local experiment has one hostname domain; it demonstrates blocking behavior, not multi-zone resilience.

## 2 · Choose the question before choosing the field

| Tool | Question | Typical use |
| --- | --- | --- |
| `nodeSelector` | Does this Node have all these exact labels? | Simple Node compatibility |
| Node affinity | Which Node-label expressions are required or preferred? | Hardware/pool constraints with richer matching |
| Pod affinity | Should this Pod be near selected existing Pods in a topology domain? | Deliberate co-location |
| Pod anti-affinity | Should it avoid domains containing selected Pods? | Separation by hostname or another supported domain |
| Topology spread | How uneven may matching Pod counts be across eligible domains? | Balance across machines/zones |

A **domain** is a value of a Node label named by `topologyKey`: for example, one hostname or one zone. The label is a platform contract. Missing, inconsistent, or incorrectly assigned labels can change the result. Pod affinity selects Pods; topology spread also uses a Pod selector to define what gets counted. They do not automatically mean “all replicas of my application.” [S1, S2]

### Hard requirements and preferences

`requiredDuringSchedulingIgnoredDuringExecution` affects whether placement is feasible. `preferredDuringSchedulingIgnoredDuringExecution` influences ranking among feasible Nodes. “Preferred” does not guarantee the outcome. “IgnoredDuringExecution” means a later label change does not itself evict an already running Pod under that affinity rule. [S1]

If both `nodeSelector` and Node affinity are set, both must be satisfied. Within Node affinity, alternative `nodeSelectorTerms` are ORed; expressions within a term are ANDed. Read the nesting rather than assuming every list means the same Boolean operation. [S1]

Both forms live under the Pod template's `spec.affinity`:

```yaml
affinity:
  nodeAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:  # hard: Node must match
      nodeSelectorTerms:
      - matchExpressions:
        - key: kubernetes.io/arch
          operator: In
          values: [amd64, arm64]
  podAntiAffinity:
    preferredDuringSchedulingIgnoredDuringExecution: # soft: avoid if possible
    - weight: 100
      podAffinityTerm:
        topologyKey: kubernetes.io/hostname
        labelSelector:
          matchLabels:
            app: web
```

Node affinity matches **Node labels**; Pod (anti-)affinity matches **Pod labels** inside a `topologyKey` domain. The lab below uses the hard (`required…`) anti-affinity form.

## 3 · Understand topology spread's count

A representative hard constraint is:

```yaml
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: topology.kubernetes.io/zone
    whenUnsatisfiable: DoNotSchedule
    labelSelector:
      matchLabels:
        app: web
```

For `DoNotSchedule`, skew compares the matching Pod count in the target domain after placement with the **global minimum**, under the documented eligible-domain rules. With counts A=2, B=2, C=1 and `maxSkew: 1`, placing another matching Pod into A gives 3−1=2, exceeding the bound. Placing it into C gives 2−1=1, passing this constraint. Other scheduling requirements still apply. [S2]

`ScheduleAnyway` instead uses imbalance as a placement preference. `minDomains` can make the global minimum zero when fewer eligible domains exist than required for that calculation. It does not conjure new Nodes or simply mean “start nothing until there are N zones.” Node-affinity/taint inclusion policies and the selector affect the counted set. Multiple hard constraints must all pass. [S2]

## 4 · Lab: observe the cost of strict rules on one Node

Run from the repository root.

```bash
source labs/20-29-resources/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k apply -f "$COURSE_LAB/affinity.yaml" -f "$COURSE_LAB/spread.yaml"
k -n resources-lab wait --for=condition=Ready pod/affinity-client --timeout=90s
k -n resources-lab get pods -o wide
```

The [affinity fixture](../labs/20-29-resources/affinity.yaml) creates two `anti-demo` replicas with required anti-affinity against the same application label on `kubernetes.io/hostname`. Only one can run on the single eligible Node. The other stays unscheduled. `affinity-client` requires co-location with an `anti-demo` Pod and can join the Node containing the first replica.

The [spread fixture](../labs/20-29-resources/spread.yaml) requests two replicas with `maxSkew: 1`, `minDomains: 2`, hostname topology, and `DoNotSchedule`. There is one eligible domain, so the global minimum for this calculation is zero. One matching Pod can run; placing the second would give skew 2 and is blocked.

```bash
k -n resources-lab describe deployment anti-demo
k -n resources-lab describe deployment spread-demo
k -n resources-lab get pods -o custom-columns=NAME:.metadata.name,NODE:.spec.nodeName,PHASE:.status.phase
```

Inspect the individual Pending Pod's events for the actual rejected constraint. Remove this placement experiment afterward:

```bash
k -n resources-lab delete deployment anti-demo spread-demo
k -n resources-lab delete pod affinity-client --ignore-not-found
```

The automated check already cleaned up these fixtures after recording the result. Reapply them to explore again.

## 5 · Tradeoffs and remaining problems

| Choice | Gain | Cost / next concern |
| --- | --- | --- |
| Hard separation | Enforces a failure-domain placement rule | Recovery can stall when a domain is lost or full |
| Preferred separation | Allows useful work during constrained capacity | Reduced separation may lower resilience |
| Co-location | Can support locality goals | Couples failure domains and may increase contention |
| Balanced Pod counts | Explicit distribution objective | Equal counts do not guarantee equal traffic or equal resource use |
| Rich Pod relationship rules | Expresses workload dependencies | Scheduling cost and metadata complexity increase at scale |

Test rules under **domain loss and rolling updates**, not only steady state: a hard rule that blocks a surge Pod can stall a rollout. Anti-affinity spreads Pods; it does not replicate data or implement quorum.

## 6 · Predict before checking

1. Two replicas have hard hostname anti-affinity and only one eligible hostname. Can both run?
2. Does a preferred rule guarantee separation?
3. Does an affinity rule marked IgnoredDuringExecution evict a running Pod when a label changes?
4. With fewer domains than `minDomains`, is the global minimum necessarily the smallest existing domain count?

<details>
<summary>Check your reasoning</summary>

1. No.
2. No. It affects scoring.
3. No. That rule's placement requirement is not continuous eviction enforcement.
4. No. Under the documented hard-spread calculation, the minimum becomes zero.

</details>

## Expected result

Hard anti-affinity allows one `anti-demo` replica and leaves one Pending; `affinity-client` co-locates and becomes Ready; the hard spread example also runs one replica and blocks one with only one eligible hostname domain. Multi-node distribution is not tested. [Recorded checks](../labs/20-29-resources/verification.json)

## Official sources

- **[S1]** [Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/) — Node/Pod affinity, hard/soft rules, matching, and scale considerations.
- **[S2]** [Pod topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/) — skew, eligible domains, selectors, and `minDomains`.

**Next:** [Taints and tolerations](24-taints-tolerations.md) — permit selected workloads onto otherwise repelling Nodes.
