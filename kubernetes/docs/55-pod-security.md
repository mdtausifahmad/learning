# 55 · Pod security: constrain workload execution

**Problem → an execution contract → admission and runtime controls** · About 45 minutes

[Previous: RBAC](54-rbac.md) · [Learning journey](../README.md) · [Next: admission and policy](56-admission-policy.md)

Canvas frame **55 · Pod security — constrain workload execution**

## 1 · The problem: permission to create a workload can affect its host

A team is authorized to create a Deployment. Its template asks for a privileged container or host access that the platform does not support for ordinary `web` applications. RBAC has answered who may submit the request; it has not defined which execution privileges are acceptable.

Pod security combines a declared security context, admission constraints and the runtime's implementation. Kubernetes Pod Security Standards (PSS) define reusable profiles, and Pod Security Admission (PSA) can apply them at namespace scope. These mechanisms address specific risks; they do not establish complete application safety or tenant isolation. [S1–S3]

**Analogy:** A building permit lets someone request construction; the building code limits what can be built, and the actual building must still be inspected.

**Where it breaks:** Matching a field-level profile does not prove that an image is trustworthy, the kernel is invulnerable or the application's data access is appropriate.

**Web thread:** `web` should run with the privileges it needs. A monitoring agent with host requirements needs a separately justified execution contract, rather than silently broadening every application's permissions.

## The visual model

![Pod Security Standards describe profiles, namespace admission modes determine response, and kubelet/runtime implement the admitted security context.](../diagrams/markdown/55-pod-security.png)

[Full-size diagram](../diagrams/markdown/55-pod-security.png) · [Vector SVG](../diagrams/55-pod-security.svg) · [Editable frame](../diagrams/55-pod-security.excalidraw)

## 2 · Architecture fit: keep three jobs separate

| Layer | Job |
| --- | --- |
| Security context and related Pod fields | Declare process identity, privilege, capability and other supported execution settings |
| Pod Security Admission or other admission policy | Check proposed objects against the applicable rules before admitting them |
| Kubelet, container runtime and operating system | Implement supported runtime behavior for the admitted workload |

Kubernetes offers Pod-level and container-level security context fields; some settings are only valid at one level. Container-level settings take precedence for applicable overlapping fields. Know whether the configuration targets Linux or Windows and which runtime features exist. [S3]

Pod Security Standards define **Privileged**, **Baseline** and **Restricted** profiles. Privileged is broadly permissive, Baseline prevents known privilege escalations while supporting common workloads, and Restricted applies stronger hardening requirements. Check the exact policy version and OS-specific requirements rather than treating a profile name as an unchanging promise. [S1]

## 3 · Mechanism: choose profile, response and version

PSA namespace labels select a level independently for each mode:

| Mode | Effect for a matching violation |
| --- | --- |
| `enforce` | Rejects violating Pods |
| `warn` | Allows with a user-facing warning |
| `audit` | Allows with an audit annotation; retained evidence depends on audit configuration |

A namespace can use different levels in different modes, making staged adoption possible. Version labels such as `pod-security.kubernetes.io/enforce-version: v1.37` pin the policy version. The examples use the v1.37 documentation consulted on **28 November 2026**; deployments running another release need that release's rules. [S1, S2]

A subtle but operationally important boundary: **PSA enforce applies to Pod objects, not to their higher-level workload objects**. Audit and warn also examine workload templates. A Deployment may therefore be accepted while its ReplicaSet cannot create violating Pods. Diagnose the controller's creation failures instead of assuming accepted Deployment intent implies admitted execution. [S2]

Changing namespace policy does not rewrite an existing running process into conformance or automatically evict all existing violating Pods. Review existing workloads and replacements. Exemptions can skip checks and need explicit ownership; exempting broad controller identities can undermine the intended coverage. [S2, S4]

## 4 · Read a Linux execution example carefully

The [Pod example](../labs/53-58-security-extension/pod-security.example.yaml) declares:

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  seccompProfile:
    type: RuntimeDefault
```

Its container sets `allowPrivilegeEscalation: false`, drops all Linux capabilities and uses `readOnlyRootFilesystem: true`, with a writable `emptyDir` at `/tmp`.

These choices have different effects. Non-root execution and disabled privilege escalation limit particular process powers. Capability dropping removes selected kernel privileges. A seccomp profile constrains system calls according to its implementation. A read-only root filesystem limits writes there, while other mounted writable volumes remain writable. [S1, S3]

`readOnlyRootFilesystem` is additional hardening in this example, not a universal requirement of the Restricted profile. The example also does not reproduce every PSS check. Inspect all ordinary, init and ephemeral containers, host namespace/volume fields and the exact version's other rules.

An image may need writable paths or expect a different UID; those are compatibility questions to verify. The teaching image uses a synthetic digest at `registry.example.invalid`, so no runtime compatibility is claimed.

## 5 · Lab: find selected violations without claiming full conformance

```bash
python3 scripts/verify-security-lessons.py --section pod_security
```

The local checker inspects a **Linux field subset**: Pod non-root/seccomp settings and selected container privilege/capability fields. It accepts the teaching example, detects a privileged container, and detects missing hardening on an added init container.

It is intentionally not a complete PSS validator. It does not implement all inheritance, exemptions, OS differences, profile versions or admission semantics. A pass means those selected assertions held; it does not prove that PSA would accept the Pod or that a process ran safely.

Use the [review worksheet](../labs/53-58-security-extension/design-review.md) to record the platform's supported profile/version, justified exceptions, image requirements and runtime evidence. Connect it to [multi-tenancy](49-multi-tenancy.md) before claiming a boundary between untrusted tenants.

## 6 · Tradeoffs and staff-level decisions

| Choice | Cost or gap | Related mechanism |
| --- | --- | --- |
| Stronger execution constraints | Some images or agents need changes | Supported image contract and narrow owned exceptions |
| Pin policy versions | Stable behavior needs planned updates | Upgrade rehearsal and versioned policy review |
| Use only warn/audit | Observes violations while allowing them | Deliberate enforcement transition and coverage checks |
| Depend on field conformance | Does not cover network, identity or every exploit | RBAC, credential control, NetworkPolicy and runtime isolation appropriate to the trust model |
| Broad exemption | Can bypass intended protection | Minimal scope, accountable owner and periodic review |

At staff level, assign owners for policy changes, exception lifetimes, blocked rollout response and host/runtime patching. A centrally enforced profile without a support path can turn routine replacement into an outage.

## 7 · Predict before checking

1. Can PSA allow a Deployment object but reject its generated Pods?
2. Does warn mode enforce rejection?
3. Is a read-only root filesystem required by every Restricted profile?
4. Does a passing field subset prove full tenant isolation?

<details>
<summary>Check your reasoning</summary>

1. Yes. Enforce applies to the resulting Pod objects.
2. No. It emits warnings and allows the request on that basis.
3. No. It is extra hardening in this course example.
4. No. Profile checks and isolation guarantees require broader design and evidence.

</details>

## Evidence and limits

The selected field checks passed offline on **28 November 2026**. No namespace policy was applied, no real PSA decision was observed and no container/runtime behavior was tested. [Recorded checks](../labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) — profiles, exact controls, versions and OS considerations.
- **[S2]** [Pod Security Admission](https://kubernetes.io/docs/concepts/security/pod-security-admission/) — modes, templates and exemptions.
- **[S3]** [Configure a security context](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/) — process/runtime settings and their effects.
- **[S4]** [Enforce standards with namespace labels](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/) — label-based rollout and existing workload considerations.

**Next:** [Admission and policy](56-admission-policy.md) — generalize from Pod profiles to other supported constraints on API changes.
