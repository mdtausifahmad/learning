# Lessons 39–44 · Delivery

Six diagram-led lessons connect release strategy, traffic exposure, resource packaging, pipeline handoffs and desired-state reconciliation.

| Lesson | Exercise | Verification in this batch |
| --- | --- | --- |
| [39 · Strategy selection](../../docs/39-deployment-strategies.md) | [Release contract worksheet](release-plan.md) | Reasoning exercise; no automatic strategy-selection claim |
| [40 · Canary release](../../docs/40-canary-release.md) | Separate stable/candidate selectors; optional weighted route; promotion examples | Selector and original promotion-policy models checked offline |
| [41 · Blue/green](../../docs/41-blue-green.md) | Preview green, switch active Service, restore blue | YAML parsed/reviewed; live cutover unrun |
| [42 · Helm charts](../../docs/42-helm-charts.md) | Lint, render overrides, reject bad input | Real Helm 4.3.2 CLI checks passed offline |
| [43 · CI/CD](../../docs/43-cicd-integration.md) | Reject synthetic artifact-identity mismatch; inspect workflow | Local identity gate checked; hosted workflow unrun |
| [44 · GitOps](../../docs/44-gitops.md) | Model drift; optional manual apply; inspect Argo CD template | In-memory model checked; agent/controller behavior unrun |

## Current evidence: 28 November 2026

The dedicated course kubeconfig/context was checked. Its API endpoint refused the connection, so the existing course cluster was stopped/unavailable. No cluster resources were changed in this batch. The previous lessons' cluster results remain historical observations, not evidence that the new delivery exercises ran.

Offline checks used **Helm v4.3.2+g8346aaa** and Python with PyYAML 6.0.1. The Helm binary was downloaded from the official release server, verified against its published SHA-256 checksum, and placed only in ignored `.local/bin/helm`. [Tool provenance](helm-provenance.json) records its version, source and archive checksum. Reproduce with that release from the [official Helm project](https://github.com/helm/helm/releases/tag/v4.3.2), or deliberately validate a different installed version.

```bash
python3 scripts/verify-delivery-lessons.py
```

Requires Python 3 with PyYAML and Helm on PATH or in `.local/bin/helm`. The verifier runs local lint/rendering and models only. It does not contact Kubernetes unless `--cluster` is explicitly supplied. It overwrites this batch's [verification.json](verification.json) with the new run's results.

Verified offline:

- Chart lint passes and default/override values render into the expected Deployment and Service.
- Changing replica count and RELEASE preserves workload/Service selector agreement.
- Negative replicas are rejected by values.schema.json.
- The digest branch renders a digest-qualified reference. Its digest is synthetic: no registry existence or provenance claim follows.
- The broad canary selector includes stable and candidate, while the narrow selector includes only candidate in the model.
- Original canary policy examples return hold for insufficient/stale evidence, abort for regression, and eligible-for-review for an in-policy example.
- A synthetic artifact record with a different digest fails an equality gate.
- A dictionary drift example identifies image/replica differences and illustrates applying desired values. This is not a real GitOps agent.
- Ten top-level example/fixture YAML files parse. This is not Kubernetes admission or hosted workflow validation.

**Unrun:** application requests, cluster cutover, existing connections, weighted Gateway forwarding, Helm release install/upgrade/rollback, image build/push, hosted CI, OIDC/provider credentials, Argo CD sync/health/self-heal/pruning.

## Helpers and explicit targets

Run from the repository root:

```bash
source labs/39-44-delivery/env.sh
h version --short
h lint "$COURSE_DELIVERY/chart" --strict
h template course "$COURSE_DELIVERY/chart" --namespace delivery-lab
```

- `h` uses the workspace Helm binary if available, otherwise Helm on PATH. It supports offline commands.
- `k` always names the earlier course kubeconfig and `kind-k8s-visual-lab` context.
- `hc` passes that same explicit kubeconfig/context to Helm for optional cluster operations.

The Helm command documentation consulted was labelled 4.3.1, while release metadata provided 4.3.2. Actual offline checks and CLI help were checked with 4.3.2. The general official chart guide carried a Helm 4 update warning; these lessons verify the subset used instead of assuming every older Helm 3 example still applies.

## Optional cluster setup and experiments

Start the dedicated cluster following [Lesson 07](../../docs/07-local-cluster-kubectl.md), then:

```bash
sh labs/39-44-delivery/prepare.sh
source labs/39-44-delivery/env.sh
k -n delivery-lab get deployments,pods,services
python3 scripts/verify-delivery-lessons.py --cluster
```

The optional verifier checks the exact named single-node course cluster before applying fixtures. Setup changes only `delivery-lab`: it publishes the public Python code, applies the canary and blue/green workloads plus client, restarts those four Deployments to adopt the source, and waits for them. It resets the shared selector to include stable/candidate and the active selector to blue. It does not reset resources in prior teaching namespaces.

The optional verifier tests stable/candidate direct paths and shared-Service request eligibility, changes the active selector blue→green, then restores the selector to blue. It does not establish statistical traffic weighting, connection draining, database recovery, production availability or controller-based canary analysis. A preparation failure stops the run; inspect the cluster before retrying.

Standalone Helm continuation is in Lesson 42; Helm release mutation is not performed by this verifier. The manual declarative drift exercise is in Lesson 44; no Argo CD agent is installed by setup. No cleanup or namespace deletion runs automatically.

## Files that are deliberately examples

Do not apply the directory as a whole:

- [weighted-route.example.yaml](weighted-route.example.yaml) requires Gateway API CRDs and a real implemented Gateway. Its 95:5 weights are proportional route intent; they do not exist in an ordinary Service.
- [argocd-application.example.yaml](argocd-application.example.yaml) requires Argo CD and a reviewed accessible repository/path. The example.invalid URL prevents accidental use as a real source. Auto-sync/selfHeal are enabled in the template; pruning is false. No permissions or credentials are configured here.
- [workflow.example.yaml](workflow.example.yaml) is outside `.github/workflows`, so it is inactive. It is a render-only GitHub Actions skeleton targeting a Linux amd64 runner; it downloads/checksums a fixed Helm version. Review action revisions, runner assumptions and workflow policy before adapting it. It neither builds/pushes images nor deploys.
- [values-invalid.yaml](values-invalid.yaml) intentionally violates the schema and is a negative check.

The public server is a minimal standard-library teaching fixture, not a production server. The default public Python/BusyBox image tags simplify optional setup; they are not the digest-pinning policy recommended for a controlled production release. Configuration code and its checksum are explicit so the learning example does not pretend a ConfigMap update restarts a Python process automatically.

## Official materials

[official-sources.json](official-sources.json) records the official URLs, resolved URLs, statuses and content hashes consulted on 28 November 2026. Kubernetes and Helm documentation supplied the primitive/API/tool facts; the Gateway API project supplied routing weights; GitHub supplied workflow and identity facts; OpenGitOps and Argo CD supplied reconciliation principles and product behavior. Documentation-site 403 responses were handled by reading the projects' official source repositories.

Decision matrices, numerical promotion thresholds, scenarios, source code and worksheets are original course teaching material. Models and unrun templates are labelled separately from measured tool behavior.
