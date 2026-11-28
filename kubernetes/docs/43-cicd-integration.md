# 43 · CI/CD integration: promote evidence with an artifact

**Problem → repeatable handoffs → traceable release evidence** · About 40 minutes

[Previous: Helm charts](42-helm-charts.md) · [Learning journey](../README.md) · [Next: GitOps](44-gitops.md)

Canvas frame **43 · CI/CD integration — promote evidence with an artifact**

## 1 · The problem: the deployed bytes can differ from the tested bytes

A developer tests `web`, someone rebuilds it later, and a deployment job applies a mutable tag after another build replaced that tag. A green build result no longer proves which code or dependencies the running containers received. Concurrent jobs may also overwrite each other's target state.

**CI/CD integration** connects automated checks and artifact creation to a controlled delivery process. A useful pipeline preserves the identity of what was tested, records the reviewed environment intent, delegates deployment to a clear owner, and verifies the outcome. GitHub Actions is one concrete workflow engine; the operating model applies more broadly. [S1–S4]

**Analogy:** A factory attaches inspection records to a particular shipment and checks that the destination received that shipment.

**Where it breaks:** A valid shipping label does not prove that the contents are trustworthy or that the recipient can use them successfully. Identity is necessary evidence, not complete provenance or correctness.

**Web thread:** The pipeline runs outside the application's ordinary request path. It changes Deployment or routing intent through an authorized delivery actor; Kubernetes then performs admission, reconciliation, scheduling and execution.

## The visual model

![A release identity chain connects source checks, image digest, reviewed promotion, one delivery owner, Kubernetes outcomes and recorded release evidence.](../diagrams/markdown/43-cicd-integration.png)

[Full-size diagram](../diagrams/markdown/43-cicd-integration.png) · [Vector SVG](../diagrams/43-cicd-integration.svg) · [Editable frame](../diagrams/43-cicd-integration.excalidraw)

## 2 · Give each handoff an output contract

| Stage | Concrete output | What remains unproven |
| --- | --- | --- |
| Source review and CI checks | Source revision, check results and controlled build inputs | That every relevant behavior was tested |
| Build and publish | Identified container artifact, normally a registry digest | That a digest alone establishes trustworthy provenance |
| Environment promotion | Reviewed desired-state revision referencing that artifact | That the target accepted or ran it |
| Delivery | Recorded request by the selected deployment owner | That admission and reconciliation succeeded |
| Verification | Rollout state, actual artifact evidence and useful operation checks | That all future timings and traffic will succeed |

Kubernetes supports digest-qualified image references so the requested image content is explicit. A tag can move. A source commit identifies source, while a built artifact can also depend on base images, dependencies, tooling and build inputs. Promote a known artifact instead of assuming a later rebuild is identical. [S3]

The release record should connect source revision, image digest, chart/configuration identity, environment-intent revision, check results and promotion/recovery decisions. These record fields are course design recommendations, not a built-in Kubernetes release object.

## 3 · Decide who deploys

Two common integration shapes are:

- **Direct delivery job:** an authorized job updates Kubernetes intent, waits for progress and runs outcome checks.
- **GitOps delivery:** CI builds and checks artifacts, then a reviewed change updates the desired-state repository. A GitOps agent pulls and applies that intent. CI does not also continuously write the same managed fields. [S1, S2, S5]

Manual approval can remain part of an automated delivery process. In GitHub Actions, environments and deployment protection rules can gate jobs; concurrency controls help coordinate deployments. Their availability and exact behavior depend on repository/platform configuration. A concurrency group is also not a universal ordering guarantee or a lock against a separate GitOps reconciler. [S2]

Choose the recovery owner as well. A direct job performing `kubectl rollout undo` can conflict with a reconciler whose approved source still requests the failing version. Coordinate the authoritative intent and verification sequence rather than adding more competing writers.

## 4 · Identity and permission are part of the delivery contract

Untrusted checks and trusted promotion have different needs. An ordinary pull-request test should not inherit broad production credentials merely because it runs in the same workflow system. Scope repository, registry and cluster access to each actor's job. [S2, S4]

GitHub Actions OIDC can supply a job identity that a configured external provider exchanges for short-lived credentials. The provider's trust policy and the workflow's permissions must be configured deliberately. OIDC does not automatically grant appropriate Kubernetes RBAC or prove that every workflow is authorized to deploy. [S4]

The [example workflow](../labs/39-44-delivery/workflow.example.yaml) asks only for repository read access. It downloads a pinned Helm binary from the official release server, checks the published checksum, lints and renders the public chart. It contains **no deployment job, cloud identity, image push or production secret**. It is stored outside `.github/workflows`, so it is an inactive teaching example.

## 5 · Offline lab: reject an identity mismatch

```bash
python3 scripts/verify-delivery-lessons.py
```

The verifier creates synthetic source/artifact records and checks that the promoted digest equals the digest that passed its teaching gate. It accepts the unchanged record and rejects a changed digest. This is an equality-policy exercise, **not** a registry build, signature verification, provenance attestation or a hosted CI run.

Inspect [the workflow example](../labs/39-44-delivery/workflow.example.yaml) and answer:

1. Which event starts the job, and which chart path is covered?
2. Which Helm version and runner architecture does the installation step assume?
3. What result does lint/render provide, and what does it leave untested?
4. Where would an image-build record and environment-promotion review belong?
5. Which single actor would change the target cluster's desired state?

The example uses an action version tag for readability. Before adopting it, review and pin the selected action revision according to your repository's workflow policy. The example's tool checksum verifies the downloaded archive against the vendor's published checksum; the equality exercise does not establish the trustworthiness of that vendor or your entire build chain.

## 6 · Verify each later milestone

A pipeline should not collapse all success signals into “deployment finished”:

```text
job accepted
→ intended artifact and manifest identified
→ API request accepted
→ controller observes the new intent
→ sufficient intended replicas are ready
→ original user-facing operation succeeds
→ release decision and evidence recorded
```

For canary delivery, the next action may be **hold**, not promote. For a rollback, the older artifact must remain compatible with current state. A Job that ran a database migration has side effects outside the Deployment's template history. Use the evidence and recovery boundaries from Lessons 30–41. [S3, S6]

## 7 · Tradeoffs and staff-level reasoning

| Benefit | Cost or gap | Related approach |
| --- | --- | --- |
| Repeatable checks | Slow/noisy gates can block useful changes | Risk-based, meaningful checks and clear ownership |
| Traceable digest | Identity does not establish provenance or behavior | Controlled builds, trusted attestations and outcome evidence |
| Deployment automation | Credentials and concurrency expand the operating surface | Scoped identities, protected environments and serialized ownership |
| Automatic recovery | External effects may be irreversible | Compatible transitions and an explicit recovery decision |
| Generic pipeline template | Different workloads have different safety needs | A small platform contract with documented escape paths |

At staff level, define the supported delivery interface and evidence contract. Teams should know which failures stop promotion, who can override a gate, how emergencies change the source of truth, and how a partial deployment is recognized and repaired.

## 8 · Predict before checking

1. Does a green build prove the intended digest runs in the target environment?
2. Is a source commit alone sufficient to identify all build outputs?
3. Can CI and GitOps safely overwrite the same fields without coordination?
4. Does OIDC remove the need to define trust and cluster permissions?

<details>
<summary>Check your reasoning</summary>

1. No. Verify the artifact, deployment and useful operation separately.
2. No. Preserve artifact identity and relevant build inputs/evidence.
3. No. Define a clear owner for each field and handoff.
4. No. It changes credential issuance, not the need for authorization design.

</details>

## Evidence and limits

Offline Helm checks and the **synthetic artifact-identity gate** passed on **28 November 2026**. No image was built or pushed, no hosted workflow was triggered, no credentials were configured, and no deployment pipeline was executed. [Recorded checks](../labs/39-44-delivery/verification.json)

## Official sources

- **[S1]** [Understand GitHub Actions](https://docs.github.com/en/actions/get-started/understand-github-actions) — events, jobs, runners and steps.
- **[S2]** [Control deployments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/control-deployments) — environments, approvals and deployment coordination.
- **[S3]** [Kubernetes images](https://kubernetes.io/docs/concepts/containers/images/) — mutable tags and content digests.
- **[S4]** [OpenID Connect in GitHub Actions](https://docs.github.com/en/actions/concepts/security/openid-connect) — job identity, provider trust and short-lived credentials.
- **[S5]** [Official Argo CD automated-sync source](https://github.com/argoproj/argo-cd/blob/stable/docs/user-guide/auto_sync.md) — CI source updates and agent-driven deployment.
- **[S6]** [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) — revision progress and recovery limits.

**Next:** [GitOps](44-gitops.md) — keep reviewed intent and actual cluster state connected over time.
