# Kubernetes, one visual concept at a time

A diagram-led journey from first principles to the design and operational decisions expected of a staff engineer. Learn one concept, explain it back, and then move on.

**Start here:** [01 · What Kubernetes does](docs/01-what-kubernetes-does.md).

**Continue:** [02 · Containers, images, and registries](docs/02-containers-images-registries.md).

**Then:** [03 · Pods](docs/03-pods.md) — why cooperating containers need a shared execution unit.

**Then:** [04 · Nodes and clusters](docs/04-nodes-clusters.md) — capacity, placement, heartbeats, and the limits of recovery.

**Then:** [05 · Control plane components](docs/05-control-plane-components.md) — shared API state, separate decisions, and blocked coordination.

**Then:** [06 · API objects, spec, and status](docs/06-api-objects-spec-status.md) — object identity, stored intent, and reported progress.

**Then:** [07 · Local cluster setup and kubectl](docs/07-local-cluster-kubectl.md) — a working local cluster, explicit targets, and experiments with real API objects.

**Continue through the application model:**

- [08 · Namespaces](docs/08-namespaces.md) — scope names and understand shared boundaries.
- [09 · Labels and selectors](docs/09-labels-selectors.md) — query changing sets and distinguish selection from ownership.
- [10 · Deployments and ReplicaSets](docs/10-deployments-replicasets.md) — manage replica counts and Pod-template transitions.
- [11 · Pod lifecycle](docs/11-pod-lifecycle.md) — separate identity, phase, container attempts, and termination.
- [12 · Probes and readiness](docs/12-probes-readiness.md) — decide when to wait, admit traffic, or restart.

**Continue through connectivity and configuration:**

- [13 · Pod networking](docs/13-pod-networking.md) — separate shared Pod-local networking from communication between Pods.
- [14 · Services and EndpointSlices](docs/14-services-endpointslices.md) — keep a stable entry while backend identities change.
- [15 · DNS](docs/15-dns.md) — resolve names, then diagnose the separate connection path.
- [16 · Gateway API and Ingress](docs/16-gateway-ingress.md) — connect routing declarations to a controller and a real entry point.
- [17 · NetworkPolicy](docs/17-networkpolicy.md) — select Pods, isolate directions, and verify allowed traffic.
- [18 · ConfigMaps](docs/18-configmaps.md) — separate configuration delivery from application adoption.
- [19 · Secrets](docs/19-secrets.md) — handle sensitive data with explicit access and rotation boundaries.

[Editable seven-frame bundle](diagrams/13-19-connectivity-concepts.excalidraw) · [Local lab and recorded checks](labs/13-19-connectivity/README.md)

**Continue through resources and persistence:**

- [20 · CPU/memory requests and limits](docs/20-requests-limits.md) — separate placement budgets from runtime boundaries.
- [21 · QoS and eviction](docs/21-qos-eviction.md) — classify budgets and distinguish termination paths.
- [22 · Scheduling](docs/22-scheduling.md) — filter, score, bind, then hand execution to kubelet.
- [23 · Affinity and topology spread](docs/23-affinity-topology.md) — express locality and failure-domain relationships.
- [24 · Taints and tolerations](docs/24-taints-tolerations.md) — permit placement without forcing it.
- [25 · PV/PVC and StorageClasses](docs/25-persistent-storage.md) — start with volume lifetimes, then claims, provisioning, and recovery limits.
- [26 · StatefulSets](docs/26-statefulsets.md) — preserve logical member identity and per-member storage.
- [27 · Jobs](docs/27-jobs.md) — complete finite work with bounded retries and explicit side-effect handling.
- [28 · CronJobs](docs/28-cronjobs.md) — add calendar intent, lateness, and overlap policy.
- [29 · DaemonSets](docs/29-daemonsets.md) — reconcile one local agent per eligible Node.

[Editable ten-frame bundle](diagrams/20-29-resource-concepts.excalidraw) · [Local lab and recorded checks](labs/20-29-resources/README.md)

**Continue through safe change and operation:**

- [30 · Rolling updates](docs/30-rolling-updates.md) — replace execution within availability and surge budgets.
- [31 · Rollbacks](docs/31-rollbacks.md) — restore retained Pod-template intent and define the recovery boundary.
- [32 · Graceful termination](docs/32-graceful-termination.md) — coordinate withdrawal, in-flight work and bounded exit.
- [33 · Disruption budgets](docs/33-disruption-budgets.md) — govern covered voluntary evictions.
- [34 · Logs](docs/34-logs.md) — identify execution attempts and choose an evidence lifetime.
- [35 · Metrics and alerts](docs/35-metrics-alerts.md) — separate measurements, collection, evaluation and delivery.
- [36 · Debugging](docs/36-debugging.md) — test one architectural boundary and verify the original symptom.
- [37 · Horizontal/vertical Pod autoscaling](docs/37-pod-autoscaling.md) — coordinate replica count, resource size and feedback signals.
- [38 · Node autoscaling](docs/38-node-autoscaling.md) — connect pending demand to feasible machine supply and consolidation.

[Editable nine-frame bundle](diagrams/30-38-operation-concepts.excalidraw) · [Local lab and recorded checks](labs/30-38-operations/README.md)

**Continue through delivery:**

- [39 · Deployment strategy selection](docs/39-deployment-strategies.md) — choose overlap, exposure, evidence and recovery boundaries.
- [40 · Canary release](docs/40-canary-release.md) — separate candidate capacity from controlled exposure and promotion.
- [41 · Blue/green releases](docs/41-blue-green.md) — prepare, preview, change the entry and retire deliberately.
- [42 · Helm charts](docs/42-helm-charts.md) — package and render resource intent under an explicit lifecycle owner.
- [43 · CI/CD integration](docs/43-cicd-integration.md) — promote a known artifact with evidence and coordinated ownership.
- [44 · GitOps](docs/44-gitops.md) — version declarations, pull them and attempt continuous reconciliation.

[Editable six-frame bundle](diagrams/39-44-delivery-concepts.excalidraw) · [Delivery labs and recorded checks](labs/39-44-delivery/README.md)

**Continue through staff engineering:**

- [45 · Control plane and etcd resilience](docs/45-control-plane-resilience.md) — preserve API coordination and a communicating voting majority.
- [46 · Backup/restore and disaster recovery](docs/46-backup-disaster-recovery.md) — define the recovery set, consistency point and useful-service acceptance.
- [47 · Upgrades and API compatibility](docs/47-upgrades-api-compatibility.md) — inventory consumers, semantics and supported component skew.
- [48 · Failure-domain design](docs/48-failure-domain-design.md) — connect placement, dependencies and surviving capacity.
- [49 · Multi-tenancy](docs/49-multi-tenancy.md) — choose sharing boundaries and separate admission budgets from isolation.
- [50 · Capacity and cost](docs/50-capacity-cost.md) — price feasible service capacity with change and failure headroom.
- [51 · SLOs](docs/51-slos.md) — define user outcomes, error budgets and operating decisions.
- [52 · Platform interfaces and ownership](docs/52-platform-interfaces-ownership.md) — expose supported intent, actionable progress and recovery responsibilities.

[Editable eight-frame bundle](diagrams/45-52-staff-concepts.excalidraw) · [Staff labs and recorded checks](labs/45-52-staff/README.md) · [Design worksheet](labs/45-52-staff/design-review.md) · [Recovery worksheet](labs/45-52-staff/recovery-plan.md)

Security and extension now continue in lessons 53–58 below, following the staff engineering stage.

**Continue through security and extension:**

- [53 · ServiceAccounts and authentication](docs/53-serviceaccounts-authentication.md) — identify workload callers and manage credential delivery and lifetime.
- [54 · RBAC](docs/54-rbac.md) — connect subjects to additive API grants at an explicit scope.
- [55 · Pod security](docs/55-pod-security.md) — separate execution settings, admission profiles and runtime guarantees.
- [56 · Admission and policy](docs/56-admission-policy.md) — constrain matching API changes and own the failure behavior.
- [57 · CRDs](docs/57-crds.md) — design typed custom intent with schema, status and versioning.
- [58 · Custom controllers and operators](docs/58-controllers-operators.md) — reconcile repeatably and own drift, external effects, status and cleanup.

[Editable six-frame bundle](diagrams/53-58-security-extension-concepts.excalidraw) · [Labs and recorded checks](labs/53-58-security-extension/README.md) · [Security/extension design worksheet](labs/53-58-security-extension/design-review.md)

## Follow the same `web` workload

[Open the four-stage visual map](diagrams/web-app-learning-map.svg) · [Edit its Excalidraw source](diagrams/web-app-learning-map.excalidraw). Each frame contains only the concepts introduced by that stage, so the model grows without previewing later mechanisms. The same application is a teaching thread, not a claim that every lab uses one manifest or that every workload needs every Kubernetes resource.

![Four-stage Kubernetes mental model](diagrams/web-app-learning-map.png)

| After lessons | Reconstruct the model |
| --- | --- |
| 01–07 | [From an API request to a running Pod](docs/01-07-synthesis.md) |
| 08–12 | [Keep the `web` workload understandable](docs/08-12-synthesis.md) |
| 13–19 | [Trace one request to `web`](docs/13-19-synthesis.md) |
| 20–29 | [Resource decisions and Node failure](docs/20-29-synthesis.md) |

[Editable synthesis diagrams · all four views](diagrams/synthesis-overviews.excalidraw). Each synthesis page embeds its Excalidraw illustration and links to the full-size PNG, vector SVG and editable scene.

[Glossary](docs/glossary.md) · [Defaults cheat sheet](docs/defaults-cheatsheet.md)

The first idea is **desired state and reconciliation**: you describe an outcome, and Kubernetes keeps working toward it. Containers come next. This gives the component names in the existing architecture frames a purpose before we study their details.

## The shared canvas

Open [kubernetes-learning.excalidraw](diagrams/kubernetes-learning.excalidraw) in [Excalidraw](https://excalidraw.com/) to edit the saved learning canvas. The detailed lesson frames follow the original single-column reading order. It contains:

| Canvas frame | Purpose |
| --- | --- |
| 00a · Kubernetes cluster architecture | Your existing map of component placement |
| 00b · Kubernetes component hierarchy | Your existing map of the parts |
| 01 · What Kubernetes does — desired state & reconciliation | **Concept 01**, the first lesson |
| 02 · Containers, images & registries — package, distribute, run | **Concept 02**, packaging, distribution, execution, and their tradeoffs |
| 03 · Pods — shared placement, networking & volumes | **Concept 03**, the grouping boundary, its costs, and its limits |
| 04 · Nodes & clusters — capacity, placement & failure | **Concept 04**, machine capacity, coordination, and failure handling |
| 05 · Control plane — shared state & independent loops | **Concept 05**, the API server, etcd, scheduler, controllers, and optional cloud integration |
| 06 · API objects — identity, spec & reported status | **Concept 06**, object identity, desired state, observations, and concurrent updates |
| 07 · Local cluster & kubectl — provision, target, observe | **Concept 07**, local setup, kubeconfig/context, and a verified application lab |
| 08 · Namespaces — scope names, share a cluster | **Concept 08**, logical scope and its isolation limits |
| 09 · Labels & selectors — query sets, connect resources | **Concept 09**, matching rules, metadata layers, and ownership |
| 10 · Deployments & ReplicaSets — revisions and replica control | **Concept 10**, replica maintenance and controlled template change |
| 11 · Pod lifecycle — identity, phases & termination | **Concept 11**, object identity, container attempts, conditions, and shutdown |
| 12 · Probes & readiness — start, route, restart | **Concept 12**, startup gating, readiness, liveness, and backend eligibility |
| 13 · Pod networking — one Pod IP, shared network | **Concept 13**, addressing, shared port space, and network implementation boundaries |
| 14 · Services & EndpointSlices — stable entry, changing backends | **Concept 14**, virtual access, endpoint discovery, and forwarding |
| 15 · DNS — names to network targets | **Concept 15**, resource records, resolver scope, and separate network paths |
| 16 · External traffic — Gateway API & Ingress | **Concept 16**, routing APIs, controller responsibilities, and external data planes |
| 17 · NetworkPolicy — select, isolate, allow | **Concept 17**, directional isolation, additive rules, and actual enforcement |
| 18 · ConfigMaps — separate config, plan updates | **Concept 18**, configuration delivery, eventual projection, and explicit adoption |
| 19 · Secrets — sensitive data, explicit trust | **Concept 19**, sensitive values, access, storage protections, and rotation |
| 20 · CPU & memory — requests and limits | **Concept 20**, placement accounting and runtime enforcement |
| 21 · QoS & eviction — pressure and termination | **Concept 21**, classification, container OOM, Node pressure, and API eviction |
| 22 · Scheduling — filter, score, bind | **Concept 22**, feasible placement and the execution handoff |
| 23 · Affinity & spread — placement relationships | **Concept 23**, hard/soft relationships and labeled topology domains |
| 24 · Taints & tolerations — permission to place | **Concept 24**, repelling Nodes, matching tolerations, and effect scope |
| 25 · PV / PVC / StorageClass — data lifetimes | **Concept 25**, Pod-scoped volumes, claims, provisioning, and reclamation |
| 26 · StatefulSets — stable identity and claims | **Concept 26**, ordinal members, per-member storage, ordering, and retention |
| 27 · Jobs — completion, retries and side effects | **Concept 27**, finite work, retries, indexes, and business-effect boundaries |
| 28 · CronJobs — calendar triggers and missed runs | **Concept 28**, schedule intent, lateness, overlap, and actual execution |
| 29 · DaemonSets — one agent per eligible Node | **Concept 29**, Node coverage, replacement, and fleet overhead |
| 30 · Rolling updates — availability through change | **Concept 30**, bounded replacement and actual release evidence |
| 31 · Rollbacks — restore a template, verify recovery | **Concept 31**, retained template history and recovery limits |
| 32 · Graceful termination — withdraw, drain, stop | **Concept 32**, traffic withdrawal and bounded application exit |
| 33 · Disruption budgets — admit voluntary eviction | **Concept 33**, Eviction API admission and maintenance constraints |
| 34 · Logs — execution evidence and retention | **Concept 34**, container attempts and durable evidence boundaries |
| 35 · Metrics & alerts — samples to actionable signals | **Concept 35**, measurement and notification pipelines |
| 36 · Debugging — evidence across the request path | **Concept 36**, hypothesis-driven investigation across the request path |
| 37 · Pod autoscaling — replicas and resource size | **Concept 37**, replica-count and resource-size feedback loops |
| 38 · Node autoscaling — feasible capacity and cost | **Concept 38**, provider-backed capacity and disruptive consolidation |
| 39 · Deployment strategies — choose the change contract | **Concept 39**, release constraints, exposure, capacity and recovery |
| 40 · Canary release — expose a subset, learn, decide | **Concept 40**, candidate workloads, traffic control and promotion evidence |
| 41 · Blue/green releases — prepare, validate, switch | **Concept 41**, parallel fleets, preview and asynchronous cutover |
| 42 · Helm charts — package related Kubernetes intent | **Concept 42**, chart inputs, rendering and lifecycle ownership |
| 43 · CI/CD integration — promote evidence with an artifact | **Concept 43**, artifact identity, workflow gates and delivery handoffs |
| 44 · GitOps — version intent, pull, reconcile | **Concept 44**, authoritative intent, drift and explicit reconciliation policy |
| 45 · Control plane resilience — preserve coordination | **Concept 45**, API reachability, voting quorum and coordination dependencies |
| 46 · Backup and disaster recovery — prove recoverability | **Concept 46**, Complete recovery sets, RPO/RTO and useful-service validation |
| 47 · Upgrades and APIs — manage compatibility over time | **Concept 47**, Consumer inventory, version skew and semantic migration |
| 48 · Failure domains — separate correlated failures | **Concept 48**, Correlated failures, placement rules and surviving usable capacity |
| 49 · Multi-tenancy — choose the sharing boundary | **Concept 49**, Sharing models, isolation requirements and quota accounting |
| 50 · Capacity and cost — budget useful headroom | **Concept 50**, Resource packing, headroom and explicit cost allocation |
| 51 · SLOs — turn user outcomes into an operating budget | **Concept 51**, User-centered SLIs, request budgets and burn-rate decisions |
| 52 · Platform interfaces — expose a supportable contract | **Concept 52**, Supported contracts, observed outcomes and recovery ownership |
| 53 · ServiceAccounts — give workloads an identity | **Concept 53**, Workload identity, projected credentials and authentication boundaries |
| 54 · RBAC — grant actions at an explicit scope | **Concept 54**, Additive API grants, named resources and binding scope |
| 55 · Pod security — constrain workload execution | **Concept 55**, Execution constraints, policy profiles and runtime boundaries |
| 56 · Admission and policy — guard API changes | **Concept 56**, Matching API changes, CEL/bindings and webhook failure contracts |
| 57 · CRDs — add a typed Kubernetes API | **Concept 57**, Custom resource types, schema, status and versioned storage |
| 58 · Controllers and operators — reconcile domain intent | **Concept 58**, Repeatable reconciliation, domain lifecycle, ownership and finalizers |
| Synthesis 01-07 · From an API request to a running Pod | API coordination and Node execution |
| Synthesis 08-12 · Keep the web workload understandable | Namespaces, ownership and Pod observations |
| Synthesis 13-19 · Trace one request to web | Discovery, data path, configuration and policy |
| Synthesis 20-29 · Resource decisions and Node failure | Placement, failure observation and conditional recovery |

Lesson frames now use lesson numbers 01–58. The two reference frames are named 00a and 00b; their original source is also saved in [a backup](diagrams/00-existing-frames.backup.excalidraw). They are reference material, not newly fact-checked lessons.

The revised saved master and the open browser canvas had different earlier layouts when Lessons 30–38 were added. Both were preserved: the saved master retains all 2,230 earlier elements and its four synthesis frames; [the historical live-canvas export](diagrams/kubernetes-learning-live.excalidraw) retains all 1,999 earlier live elements and its older numbering. The same nine new lessons were appended to each. Use the saved master for canonical lesson numbering 01–58; the browser still contains the preserved historical layout plus Lessons 30–58.

Each new concept gets **one native Excalidraw frame and one Markdown lesson**, with an embedded export of that frame. The editable diagram accompanies the image. Boxes show containment or placement; labeled arrows show interactions. Every frame includes an architecture locator so a close-up stays connected to the whole system.

The diagrams preserve the original icons, architecture boundaries, problem/solution sequence, mechanism explanations, tradeoffs and exercises. Blue identifies control-plane actors and API records, green identifies Node execution, yellow highlights image/runtime concepts, and purple identifies Pods. Text and local labels explain colors and arrows; red is used for problems or warnings.

The first 29 lesson images are based on the [preferred original scene](diagrams/sources/diagram_kubernetes.excalidraw), with targeted spacing and text-fit repairs. Each has a matching editable source, a self-contained SVG with Excalifont, and a high-resolution PNG export. [Review notes, per-diagram element counts, and export commands](diagrams/REVIEW.md).

Lessons 30–38 also have native browser PNG exports, self-contained SVGs and editable frames. Their [verification record](labs/30-38-operations/verification.json) distinguishes observed local behavior from uninstalled monitoring, VPA and provider autoscaling capabilities.

Lessons 39–44 add six native frames to both preserved canvases: the canonical saved master reached 2,984 elements / 50 frames, and the historical live layout reached 2,753 / 46. All earlier elements and embedded assets were preserved. [Delivery diagram checks](diagrams/39-44-delivery-integrity.json). The delivery lab verifies Helm 4.3.2 and models offline; cluster routing, hosted CI and GitOps controller exercises are explicitly unrun because the local API was unavailable.

Lessons 45–52 add **8 native frames / 383 editable elements**. At the end of that stage, the canonical saved master contained **3,367 elements / 58 frames**, and the live canvas contained **3,136 / 54**. All 2,984 earlier canonical elements and 2,753 earlier live elements, with their embedded assets, remain unchanged. Native PNGs, self-contained SVGs and individual editable scenes accompany every lesson. [Staff diagram checks](diagrams/45-52-staff-integrity.json) · [Layout checks](diagrams/45-52-staff-layout.json) · [Artifact checks](diagrams/45-52-staff-artifact-checks.json).

All eight staff exercises passed offline. They check bounded models and a public-file round-trip; HA, etcd/database/PV restore, cluster upgrades, zone failure, tenant enforcement, billing and alert delivery were not exercised. The course API refused connection during the read-only check on 28 November 2026. See the lab record for scope and limits.

Lessons 53–58 add **6 native frames / 289 editable elements**, each with a native PNG, self-contained SVG and editable scene. The canonical master now contains **3,656 elements / 64 frames** and the reloaded live canvas **3,425 / 60**. All 3,367 earlier canonical elements and 3,136 earlier live elements, with their embedded assets, are preserved. [Integrity checks](diagrams/53-58-security-extension-integrity.json) · [Layout checks](diagrams/53-58-security-extension-layout.json) · [Artifact checks](diagrams/53-58-security-extension-artifact-checks.json).

The six security/extension exercises passed offline: public credential metadata, selected RBAC grants, a Linux security-field subset, an admission predicate, selected CRD spec rules and an in-memory reconciler. They do not establish live authentication, policy/runtime enforcement or deployed operator behavior. No credentials were issued or access grants installed; the course API remained unavailable.

## Proposed journey

This sequence is a teaching plan, not a claim that later lessons are complete. Concepts 01–58 are delivered so far. We can adjust the pace as we go.

| Stage | Concepts, each to become its own frame and lesson | Architectural question |
| --- | --- | --- |
| 1 · Foundations | **01 What Kubernetes does**; **02 Containers, images and registries**; **03 Pods**; **04 Nodes and clusters**; **05 Control plane components**; **06 API objects, spec and status** | What runs where, and how does intent become execution? |
| 2 · A local application | **07 Local cluster setup and kubectl**; **08 Namespaces**; **09 Labels and selectors**; **10 Deployments and ReplicaSets**; **11 Pod lifecycle**; **12 Probes and readiness** | How do I run an application and tell whether it works? |
| 3 · Connectivity and configuration | **13 Pod networking**; **14 Services and EndpointSlices**; **15 DNS**; **16 External traffic with Gateway API and Ingress**; **17 NetworkPolicy**; **18 ConfigMaps**; **19 Secrets** | How do applications communicate and get configuration? |
| 4 · Resources and persistence | **20 CPU/memory requests and limits**; **21 QoS and eviction**; **22 Scheduling**; **23 Affinity and topology spread**; **24 Taints and tolerations**; **25 Volumes, PV/PVC and StorageClasses**; **26 StatefulSets**; **27 Jobs**; **28 CronJobs**; **29 DaemonSets** | How do placement, capacity and data affect correctness? |
| 5 · Safe change and operation | **30 Rolling updates**; **31 Rollbacks**; **32 Graceful termination**; **33 Disruption budgets**; **34 Logs**; **35 Metrics and alerts**; **36 Debugging**; **37 Horizontal/vertical Pod autoscaling**; **38 Node autoscaling** | How do we change and operate the system safely? |
| 6 · Delivery | **39 Deployment strategy selection**; **40 Canary release**; **41 Blue/green releases**; **42 Helm charts**; **43 CI/CD integration**; **44 GitOps** | How does a reviewed change become a controlled rollout? |
| 7 · Staff engineering | **45 Control plane and etcd resilience**; **46 Backup/restore and disaster recovery**; **47 Upgrades and API compatibility**; **48 Failure-domain design**; **49 Multi-tenancy**; **50 Capacity and cost**; **51 SLOs**; **52 Platform interfaces and ownership** | Which guarantees can the platform provide, what can block them, and who owns recovery? |
| 8 · Security and extension | **53 ServiceAccounts and authentication**; **54 RBAC**; **55 Pod security**; **56 Admission and policy**; **57 CRDs**; **58 Custom controllers and operators** | Who can do what, and how can we safely extend the platform? |

Security is introduced alongside connectivity and configuration, then revisited in depth. Rollouts, rollbacks and canaries are separate concepts within a broader delivery journey. Advanced lessons will revisit earlier diagrams under failure and scale instead of becoming a disconnected glossary.

## How to use a lesson

Starting with Concept 02, every lesson follows the problem-first structure agreed for this course:

1. **Problem:** begin with a concrete scenario before introducing vocabulary.
2. **Existing approach:** explain what we could do already and where it becomes difficult.
3. **Concept and mechanism:** show how the new idea addresses that difficulty, step by step.
4. **Architecture fit:** locate it in the whole system and trace its interactions.
5. **Tradeoffs:** identify costs, limitations, and failure modes.
6. **Remaining problem:** connect each gap to a concept that solves or mitigates it; distinguish mitigation from a guarantee.
7. **Choice:** explain when this approach or an alternative makes sense.
8. **Prediction exercise:** use the diagram to reason about success and failure, then check the explanation.

The diagram tells this same story. Use the recurring `web` application to connect lessons. Each lesson includes a short analogy and a note on where it stops being accurate. Continue when you can explain why the concept exists, who acts, what can block progress, and which problem remains.

The Kubernetes facts come from [the official Kubernetes documentation](https://kubernetes.io/docs/concepts/overview/). Each completed lesson links its specific sources. Examples and learning exercises are original teaching material grounded in those sources. For later ecosystem tools such as Helm and GitOps implementations, we will use the respective project's official documentation and identify which behavior belongs to the tool.

Continue after the staff stage with [53 · ServiceAccounts and authentication](docs/53-serviceaccounts-authentication.md). Lessons 53–58 complete this security and extension stage. The final checkpoint traces an API change, reconciliation and recovery through the whole architecture.
