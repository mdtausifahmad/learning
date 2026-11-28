# Sources, provenance and verification limits

The course was imported on **28 November 2026** from `/Users/taahmad/customsTech/kubernetes`. All 58 lesson sources, four synthesis sources, glossary/defaults, labs, source verification scripts and diagram material were copied. Git metadata, local binaries, `.state` directories and kubeconfigs were excluded. The source folder was left unchanged.

The [import manifest](provenance/import-manifest.json) records each copied path, byte count and SHA-256. `provenance/original-readme.txt` preserves the original entry-point text. The authoritative lesson sources live in `docs/`; their generated interactive pages and the full guide retain the substantive material and citations. Original paths are transformed into relative public course links during generation. The import audit checks preservation and internal links.

## Inherited evidence

Each lesson has its original **Official sources** section. The dated source-review statements and lab observations in those chapters were inherited from the source checkout; they are not claims that the migration reran the original experiments or independently reviewed every external reference.

Machine-readable official-source records are retained in the labs for operations, delivery, staff engineering and security/extension. Their `retrieved_on`, response metadata and hashes belong to those original reviews. Original lab `verification.json` files are historical evidence about those particular runs. Do not infer the current state of a cluster from them.

Some original material targets Kubernetes **v1.37**, kind **v0.33.0** and corresponding tool/API behavior. These are the source course's stated versions. Before running the lab, independently verify release availability, image digests, installed APIs and component compatibility; this import does not upgrade or certify that environment.

## New browser teaching models

The new traces and models are authored explanations of mechanisms in the imported chapters. Their selected primary references include:

- [Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) and [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) for intent, replacement and execution identity.
- [Scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/) and [resource management](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) for feasible placement and requests/limits.
- [Services](https://kubernetes.io/docs/concepts/services-networking/service/) and [EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/) for selectors and backend discovery.
- [Probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/), [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) and [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) for independent execution, network and adoption boundaries.
- [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/), [disruption budgets](https://kubernetes.io/docs/tasks/run-application/configure-pdb/) and [HPA](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) for bounded change and separate scaling loops.
- [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/), [custom resources](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) and [finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/) for scope and extension contracts.
- [etcd FAQ](https://etcd.io/docs/v3.6/faq/) for majority-based coordination. The voter board is only arithmetic, not a consensus implementation.

The live canary decision rule is an **original example policy**, not a Kubernetes guarantee or statistical test. The SLO window and failure-domain models use explicitly stated teaching assumptions. Every live model states material omissions beside its result. Walkthrough snapshots show an explanatory order; they do not promise a total order among concurrent real components.

Eight primary-source excerpts were retrieved and reviewed during migration (controllers, scheduler, Services, NetworkPolicy, Deployments, HPA, RBAC and etcd). A renewed probe-page request failed DNS resolution; the probe explanation retains its inherited lesson citations and was not independently revalidated in that final retrieval.

The current source-retrieval attempt is recorded in [interactive-sources.json](provenance/interactive-sources.json). References without a successful reviewed entry in that record were carried forward from the imported material and were not independently revalidated during migration.

## What verification can establish

Pure-model tests establish selected arithmetic, boundary and transition behavior. Structural checks establish generated coverage, imported-source integrity, link/anchor existence and navigation consistency. Browser checks establish observed control behavior and rendering in the tested browser/viewport. None of these establish that a Kubernetes cluster executed the modeled behavior.

No real cluster lab, provider provisioning, etcd/database restore, live security policy, hosted delivery or external notification is run as part of the migration. Learner understanding is assessed separately through independent explanations, the original prediction exercises and the [capstone](capstone/README.md).

## Diagram provenance

Original Excalidraw sources, PNG/SVG exports, backups and review notes are preserved. See [icon notes](diagrams/icons/index.html) and the included `diagrams/fonts/OFL.txt`. Those notes accurately retain the source icon library's unknown package/license attribution rather than inferring one. Original review notes describe their historical review coverage; preservation alone is not a new visual audit of every legacy drawing.
