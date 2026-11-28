# 56 · Admission and policy: guard API changes

**Problem → matching constraints → an owned admission path** · About 45 minutes

[Previous: Pod security](55-pod-security.md) · [Learning journey](../README.md) · [Next: CRDs](57-crds.md)

Canvas frame **56 · Admission and policy — guard API changes**

## 1 · The problem: an authorized change can still violate the contract

A team may create Deployments but submits `web` with more replicas than the supported per-workload budget. RBAC cannot express every constraint on the contents of that object. Checking only in CI leaves other clients able to submit a different object.

Admission evaluates applicable API changes after authentication and authorization and before persistence. Mutating mechanisms can change an object; validating mechanisms can accept or reject it. This places supported rules on the server's request path. [S1]

**Analogy:** Someone is allowed to submit an application, but the application still needs to satisfy the rules before registration.

**Where it breaks:** Passing admission does not prove execution succeeds. Admission evaluates a request at a particular time; it does not continuously monitor or repair the application's behavior.

**Web thread:** Keep the author's permission to submit separate from a replica constraint, resource quota, Pod execution profile and eventual readiness.

## The visual model

![The API write path authenticates and authorizes, runs mutation then validation, and persists accepted intent before controllers act; webhooks add dependencies to this path.](../diagrams/markdown/56-admission-policy.png)

[Full-size diagram](../diagrams/markdown/56-admission-policy.png) · [Vector SVG](../diagrams/56-admission-policy.svg) · [Editable frame](../diagrams/56-admission-policy.excalidraw)

## 2 · Architecture fit: locate the synchronous decision

The simplified change path is:

```text
identify caller → authorize action → mutate → validate → persist → reconcile
```

The API also performs its own decoding, defaulting, schema and strategy checks; this is a mental model of the admission boundary, not a complete implementation trace. A rejection prevents that requested write from being persisted. Controllers act on accepted state afterwards. [S1]

Admission can apply to create, update, delete and supported connection operations, depending on the mechanism and matching rules. **Ordinary get/list/watch reads bypass admission.** Use authorization to control reading rather than expecting a validating webhook to redact API reads. [S1]

Existing built-in mechanisms solve different problems: Pod Security Admission checks supported Pod profiles, ResourceQuota accounts for namespaced budgets, and other plugins support features such as ServiceAccount handling. Custom policy should complement those jobs rather than duplicate them without a reason.

## 3 · Mechanism: definition, binding, match and action

A ValidatingAdmissionPolicy embeds CEL validation inside the API server without an external HTTP service. A binding activates a policy for the intended scope and chooses its validation actions. The official stable example API is `admissionregistration.k8s.io/v1`. [S2]

The [course fixture](../labs/53-58-security-extension/admission.example.yaml) matches create/update of `apps/v1` Deployments and uses:

```text
object.spec.replicas <= 6
```

Its binding selects namespaces labeled `course.example/admission: enabled` and starts with **Warn and Audit** actions. It observes violations; it does not reject them through that binding. An explicitly reviewed `Deny` action would reject a false validation within the selected scope. A policy with no applicable binding does not enforce this constraint. [S2]

| Case in the teaching model | Outcome |
| --- | --- |
| Six replicas, matching binding with Deny | Allowed by this constraint |
| Seven replicas, matching binding with Deny | Rejected |
| Seven replicas, matching Warn/Audit binding | Warning and allowed by this constraint |
| No binding or no match | Not evaluated by this policy |

Other admission or API checks may still reject a request that this constraint allows. This per-object upper bound also does not replace aggregate quota, scheduling capacity or an autoscaling policy. The example deliberately has no lower-bound rule; the later WebApp schema is a separate interface contract.

## 4 · Choose implementation with the operating dependency in mind

| Mechanism | Useful fit | Operating considerations |
| --- | --- | --- |
| Built-in API/schema and admission features | Existing supported resource behavior | Understand enabled configuration and exact semantics |
| CEL admission policies | Supported in-process declarative checks or mutations | Version support, matching, expression errors and binding actions |
| Admission webhooks | Logic/integration that needs an external service | Network, TLS, availability, latency, version matching and recovery |
| Controller | Ongoing convergence after accepted intent | Asynchronous operation, retry, state and ownership |

The currently consulted documentation includes in-process mutation policy as well as validation; this lesson implements neither engine. Check the target release before selecting a feature. [S1, S2]

Webhook mutation should be idempotent and should not rely on a fragile global execution order. Mutations can lead to reinvocation and interact with other mutators; validating the eventual object is a separate job. Scope webhooks to what they need, use appropriate timeouts and avoid circular dependencies where recovery of the webhook requires the writes the broken webhook blocks. [S3, S4]

## 5 · Failure behavior is part of the policy

`failurePolicy: Fail` versus `Ignore` describes handling of relevant call/evaluation failures under the chosen mechanism. It is different from a validation that successfully evaluates to false. “Ignore errors” does not mean “ignore every denied result.” Read the exact policy/webhook semantics, including match-condition and parameter handling. [S2, S4]

Failing closed can block needed recovery changes when the dependency is unavailable. Failing open can admit changes that did not receive the intended check. Neither is universally correct: define the protected invariant, availability objective, scope and repair path.

Warn/Audit and server dry-run are useful rollout tools, but their coverage has limits. Audit annotations need an audit pipeline to be useful; a dry-run request does not prove the eventual controller or application works.

## 6 · Lab: compare scope and actions

```bash
python3 scripts/verify-security-lessons.py --section admission
```

The Python exercise checks the replica predicate for six/seven, missing/mismatched bindings, Warn versus Deny and the chosen error-behavior descriptions. It reads the policy fixture but **does not execute CEL**, compile/type-check the policy, call a webhook or run API admission.

Use the [review worksheet](../labs/53-58-security-extension/design-review.md) to define matching, validation action, dependency failure behavior, latency budget, policy owner and tested recovery route. Predict which changes remain possible if a webhook is down.

## 7 · Tradeoffs and staff-level decisions

| Decision | Tradeoff | Related mitigation |
| --- | --- | --- |
| Enforce centrally | A policy mistake affects all matching clients | Narrow match, observation stage and controlled promotion |
| Use remote services | More expressive logic adds dependencies | In-process features where sufficient, resilient deployment and measured latency |
| Fail closed | Can block platform recovery | Explicit recovery procedure and scoped dependencies |
| Fail open | Can weaken the intended invariant during failure | Risk-based scope and detection of skipped checks |
| Check only at admission | Existing/runtime state can later diverge | Controllers and operational verification |

## 8 · Predict before checking

1. Does a policy without an applicable binding enforce its constraint?
2. Can ordinary admission block a `get` or `watch`?
3. Does Warn mean the invalid object is rejected?
4. Does `Ignore` turn every false validation result into success?

<details>
<summary>Check your reasoning</summary>

1. No for this ValidatingAdmissionPolicy design.
2. No. Reads bypass this admission layer.
3. No. Warn allows with a warning; other checks may still reject.
4. No. Error handling and evaluated validation results have different semantics.

</details>

## Evidence and limits

The bounded Python cases passed offline on **28 November 2026**. No policy/binding was installed; CEL, webhook availability and actual admission decisions remain untested. [Recorded checks](../labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Admission controllers](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/) — phases, request scope and built-in mechanisms.
- **[S2]** [ValidatingAdmissionPolicy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) — CEL, bindings, actions, matching and errors.
- **[S3]** [Admission webhook good practices](https://kubernetes.io/docs/concepts/cluster-administration/admission-webhooks-good-practices/) — scope, latency, mutation and dependency design.
- **[S4]** [Dynamic admission control](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/) — webhook configuration and failure semantics.

**Next:** [CRDs](57-crds.md) — define a typed API for platform intent, then decide what behavior must implement it.
