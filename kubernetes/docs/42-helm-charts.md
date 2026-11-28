# 42 · Helm charts: package related Kubernetes intent

**Problem → reusable inputs → reviewable generated resources** · About 45 minutes

[Previous: blue/green releases](41-blue-green.md) · [Learning journey](../README.md) · [Next: CI/CD integration](43-cicd-integration.md)

Canvas frame **42 · Helm charts — package related Kubernetes intent**

## 1 · The problem: copied resource bundles drift

`web` now needs a Deployment, Service and configuration in several environments. Copying entire YAML bundles makes it easy to fix one copy while another keeps an old port, selector or image. A giant shell substitution script merely moves the duplication into another language.

A **Helm chart** packages related Kubernetes resource templates, default values and optional supporting files such as an input schema and dependencies. Helm combines those inputs into manifests. Standalone Helm commands can also manage a named installation, called a **release**. [S1–S4]

**Analogy:** A building-plan package has reusable drawings and a controlled list of site-specific options.

**Where it breaks:** A rendered plan does not prove that construction was admitted, completed or useful. It also cannot restore the surrounding city's history.

**Web thread:** Helm generates the Deployment and Service intent. Kubernetes controllers still reconcile the resulting API objects, and the network implementation still forwards traffic.

## The visual model

![A chart and values are rendered into Kubernetes manifests, with separate lifecycle ownership for standalone Helm CLI releases and Argo CD using Helm as a renderer.](../diagrams/markdown/42-helm-charts.png)

[Full-size diagram](../diagrams/markdown/42-helm-charts.png) · [Vector SVG](../diagrams/42-helm-charts.svg) · [Editable frame](../diagrams/42-helm-charts.excalidraw)

## 2 · Understand the package before the commands

The [small course chart](../labs/39-44-delivery/chart/Chart.yaml) contains:

| File or directory | Role |
| --- | --- |
| Chart.yaml | Chart metadata, including chart API and package version |
| values.yaml | Default configurable inputs |
| values.schema.json | Constraints on the values structure and allowed values |
| templates/ | Templates for ConfigMap, Deployment and Service |
| files/app.py | Public fixture source embedded in the ConfigMap |

Four identities deserve separate names:

- **Chart version**, here `0.1.0`, identifies the chart package version.
- **appVersion**, here `teaching-a`, is informative application metadata; it does not automatically choose the image in every template.
- **Release name**, for example `course`, identifies a named Helm installation in a namespace.
- **Image reference**, ideally a published digest for a controlled release, identifies the container artifact the generated workload should use. [S1, S6]

Our template explicitly reads `image.repository`, `image.tag` and `image.digest`. A nonempty digest takes precedence in that template because we wrote that behavior. Merely changing appVersion does not alter those fields.

Values can come from chart defaults, values files and command-line overrides. Later/more-specific overrides take precedence according to Helm's documented rules. Review the effective values and rendered manifests rather than assuming a filename describes the final result. [S2, S4]

## 3 · Architecture fit: rendering and lifecycle are different roles

`helm template` renders locally. It does not prove cluster API compatibility, admission, resource availability or application behavior. `helm lint` catches chart problems but is also not a serving test. [S3]

Standalone `helm install` and `helm upgrade` manage release resources and history. `helm rollback` selects an earlier release revision; it does not roll back a database or guarantee an older binary can use current external state. Release revisions and Deployment revisions are different histories. [S4, S5]

**Argo CD's Helm integration differs:** it uses Helm to render templates, while Argo CD manages the application lifecycle. Do not expect an Argo-managed chart to behave like an independently installed Helm CLI release in `helm list` or to share all hook lifecycle semantics. Choose and document the actual owner. [S7]

## 4 · Offline lab: render, inspect and reject invalid input

Run from the repository root. [Lab setup](../labs/39-44-delivery/README.md) explains the `h` helper and pinned Helm version:

```bash
source labs/39-44-delivery/env.sh
h version --short
h lint "$COURSE_DELIVERY/chart" --strict
h template course "$COURSE_DELIVERY/chart" --namespace delivery-lab > /tmp/course-a.yaml
h template course "$COURSE_DELIVERY/chart" --namespace delivery-lab \
  -f "$COURSE_DELIVERY/values-green.yaml" > /tmp/course-b.yaml
diff -u /tmp/course-a.yaml /tmp/course-b.yaml
```

The override changes replicas from one to two and the visible RELEASE value from teaching-a to teaching-b. The Deployment selector and Service selector remain stable. A changing application version is not used as the immutable Deployment selector.

The ConfigMap contains fixture code, and the Pod-template checksum annotation changes if that code changes. This is an explicit chart convention that triggers replacement through template change; a mutable ConfigMap alone does not restart already running Python processes.

Try an input that violates the values schema:

```bash
h template course "$COURSE_DELIVERY/chart" \
  -f "$COURSE_DELIVERY/values-invalid.yaml"
# Expected rejection: replicaCount must be at least one.
python3 scripts/verify-delivery-lessons.py
```

The verifier also checks digest rendering with a **synthetic** SHA-256 value. That proves template construction, not that the digest exists in a registry. Never deploy that synthetic value as if it were a published image.

## 5 · Optional cluster continuation: a standalone Helm release

These commands were **not run in this batch**. Use them only with the dedicated course cluster running and the namespace prepared:

```bash
hc upgrade --install course "$COURSE_DELIVERY/chart" \
  --namespace delivery-lab --wait --timeout 120s
k -n delivery-lab rollout status deployment/course-web --timeout=120s
k -n delivery-lab exec delivery-client -- wget -qO- http://course-web.delivery-lab.svc/
hc upgrade course "$COURSE_DELIVERY/chart" --namespace delivery-lab \
  -f "$COURSE_DELIVERY/values-green.yaml" --wait --timeout 120s
hc history course --namespace delivery-lab
```

Read the actual history before choosing an earlier revision for rollback. After a rollback, repeat rollout and application checks. The chart contains no Helm test hook; invoking `helm test` would not supply a meaningful application test we never authored. [S8]

**Version note:** checks used **Helm 4.3.2** on 28 November 2026. Its CLI exposes `--rollback-on-failure` for upgrade recovery and an optional wait strategy; do not blindly copy Helm 3 `--atomic` examples. The consulted generated command pages were labelled 4.3.1, while the general charts guide carried a Helm-4-update warning. The basic chart features used here were therefore also checked by the actual 4.3.2 CLI. Waiting or rollback-on-failure still does not establish business correctness. [S1, S4]

## 6 · Tradeoffs and staff-level questions

| Benefit | Cost or remaining problem | Related solution |
| --- | --- | --- |
| Reusable templates | Indirection hides the final API intent | Render and review the actual manifests |
| Flexible values | Too many combinations become hard to support | Narrow platform interfaces and input schemas |
| Versioned package | Unpinned dependencies or mutable image tags can change inputs | Controlled artifacts and release identity |
| Release history | External data and side effects remain outside it | Compatibility and an application recovery plan |
| Many lifecycle integrations | Two owners can fight over the same fields | Explicit Helm/GitOps ownership |

A chart is useful when a reusable resource package has a coherent interface. Plain manifests can remain clearer for a small one-off workload; another abstraction is not automatically a better operating contract. At staff level, treat chart values as a supported API with compatibility, defaults, upgrade behavior and ownership.

## 7 · Predict before checking

1. Does changing appVersion necessarily change the rendered image?
2. Does successful template rendering prove admission or readiness?
3. Does Helm rollback restore a database snapshot?
4. Who manages an Argo CD application's lifecycle when its source is a Helm chart?

<details>
<summary>Check your reasoning</summary>

1. No. The template must explicitly use the relevant value.
2. No. Those require different checks.
3. No.
4. Argo CD; Helm is used for rendering in that integration.

</details>

## Evidence and limits

Helm 4.3.2 linting, override rendering, stable selectors, schema rejection and synthetic digest construction passed offline on **28 November 2026**. Installation, upgrade, rollback, admission and application behavior were not tested against a cluster. [Recorded checks](../labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Charts](https://helm.sh/docs/topics/charts/) — package structure, metadata, versions and schemas; heed its Helm 4 update note.
- **[S2]** [Values files](https://helm.sh/docs/chart_template_guide/values_files/) — inputs and precedence.
- **[S3]** [helm template](https://helm.sh/docs/helm/helm_template/) — local rendering and validation limits.
- **[S4]** [helm upgrade](https://helm.sh/docs/helm/helm_upgrade/) — release updates, flags and waiting.
- **[S5]** [helm rollback](https://helm.sh/docs/helm/helm_rollback/) — release revision selection.
- **[S6]** [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/) — tags and content digests.
- **[S7]** [Official Argo CD Helm integration source](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/helm.md) — renderer versus lifecycle ownership.
- **[S8]** [helm test](https://helm.sh/docs/helm/helm_test/) — authored release test hooks.

**Next:** [CI/CD integration](43-cicd-integration.md) — connect source, tested artifacts, promotion intent and observed deployment outcomes.
