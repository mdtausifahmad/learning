# Security and extension labs · Lessons 53–58

Run these six bounded exercises from the repository root with Python 3 and PyYAML:

```bash
python3 scripts/verify-security-lessons.py
```

[Recorded checks](verification.json) · [Design review worksheet](design-review.md) · [Official source index](official-sources.json) · [Learning journey](../../README.md)

The verifier makes no Kubernetes API/network calls, issues no credentials and changes no permissions. The images and registry in the examples are synthetic and cannot run. Files are teaching fixtures, not a manifest bundle to apply together.

## Predict, run and explain the boundary

Append the indicated suffix to `python3 scripts/verify-security-lessons.py`:

| Lesson | Suffix | Exercise | What remains untested |
| --- | --- | --- | --- |
| [53 · ServiceAccounts/authentication](../../docs/53-serviceaccounts-authentication.md) | `--section authentication` | Public metadata cases for audience, expiration, bound UID; automount precedence | Token issuance/signature, full authentication and real rotation |
| [54 · RBAC](../../docs/54-rbac.md) | `--section rbac` | Exact named core-resource grant, namespace scope, additive permissions | Full RBAC/authorizer behavior and installed grants |
| [55 · Pod security](../../docs/55-pod-security.md) | `--section pod_security` | Selected Linux fields and an unconfigured init container | Complete PSS rules, PSA decisions and runtime enforcement |
| [56 · Admission](../../docs/56-admission-policy.md) | `--section admission` | Replica predicate, binding scope and Warn/Deny choices | CEL compilation/evaluation, real policy/webhook and server matching |
| [57 · CRDs](../../docs/57-crds.md) | `--section crds` | Selected scalar spec validation/default/pruning | Structural-schema validity, registration, conversion and persisted migration |
| [58 · Controllers/operators](../../docs/58-controllers-operators.md) | `--section controllers` | In-memory retry, drift, ownership, status and cleanup | API concurrency, real watches/queues, leader election, provider effects and garbage collection |

Full runs update `verification.json`; section runs write `verification-SECTION.json` without replacing the full record. Before running, predict the accepted/rejected cases from the diagram. A passing exercise means its selected assertions held, not that a real cluster enforces the corresponding guarantee.

## Inspect the examples

- [identity.example.yaml](identity.example.yaml): ServiceAccount and Pod with automatic credential mounting disabled. No token is produced.
- [rbac.example.yaml](rbac.example.yaml): one named ConfigMap `get` permission. It is an access-design example, not an installed grant.
- [pod-security.example.yaml](pod-security.example.yaml): namespace PSA labels pinned to v1.37 and a Linux Pod. The local checker covers only a subset of these controls and does not claim full Restricted conformance.
- [admission.example.yaml](admission.example.yaml): ValidatingAdmissionPolicy plus an observation-first Warn/Audit binding. This binding does not reject violations on its own; the Deny cases exist only in the Python model.
- [webapp-crd.example.yaml](webapp-crd.example.yaml): original course API design with schema and status subresource.
- [webapp.example.yaml](webapp.example.yaml): one namespaced synthetic instance; no controller is created by declaring it.
- [Verifier source](../../scripts/verify-security-lessons.py): includes the small in-memory `reconcile()` function for lesson 58. It is not a Kubernetes API client or production controller.

## Observe the simulated interruption carefully

The controller exercise adds a finalizer, ensures an external allocation keyed by parent UID, then raises an exception. Retry ensures the same set entry rather than adding another allocation. It repairs a changed child, handles a new generation, reports Unknown readiness and detects another owner's Service. On modeled deletion it removes the external entry before its own finalizer key.

These actions have no API transactions, network, actual process crash or provider. The dictionaries/set are retained by the exercise. The status timestamp is fixed synthetic data, not a clock measurement. Children and parent are not garbage-collected by this model. Production code needs durable sequencing, appropriate retries, concurrency handling, provider guarantees and lifecycle tests.

## Evidence on 28 November 2026

All six offline sections passed. The dedicated course cluster was checked read-only with explicit kubeconfig `labs/07-local-cluster/.state/kubeconfig` and context `kind-k8s-visual-lab`; the localhost endpoint refused connection. No cluster state was changed. No security enforcement, CRD registration or deployed controller behavior is claimed.

The [source index](official-sources.json) records 23 successfully fetched official Kubernetes documentation/community/sample-controller pages with resolved URLs and content hashes. API designs, scalar checker, local access evaluator and operating worksheets are original teaching material grounded in those sources.

Use the [review worksheet](design-review.md) to state the missing evidence for a real environment. Start with the intended operation and failure model, then trace identity → authorization → admission → stored intent → reconciliation → runtime → useful outcome and recovery ownership.
