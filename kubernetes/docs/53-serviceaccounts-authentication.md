# 53 · ServiceAccounts and authentication: give workloads an identity

**Problem → bounded credentials → an authenticated caller** · About 40 minutes

[Previous: platform interfaces and ownership](52-platform-interfaces-ownership.md) · [Learning journey](../README.md) · [Next: RBAC](54-rbac.md)

Canvas frame **53 · ServiceAccounts — give workloads an identity**

## 1 · The problem: whose identity should a process use?

`web` needs to read configuration through the Kubernetes API. Copying a developer's personal credentials into its container couples an automated process to a human's identity and permissions. Sharing one powerful credential across applications makes attribution and access changes difficult. Long-lived credentials also outlive many of the processes that needed them.

A ServiceAccount gives a non-human caller a Kubernetes identity. Credentials let it prove that identity to a configured authenticator. Authorization then decides which operations it may perform. These are separate steps: creating an identity does not grant every API action. [S1, S2]

**Analogy:** Give a worker an individual badge rather than lending them the building manager's badge.

**Where it breaks:** A Kubernetes ServiceAccount is an API identity, not a physical person. Multiple Pods can use it, and possessing a valid credential is distinct from permission to enter a particular room.

**Web thread:** Give API-reading `web` its own identity. If ordinary `web` serves HTTP without needing API credentials, avoid the automatic credential mount.

## The visual model

![A web Pod presents a projected credential; API authentication establishes its ServiceAccount identity before authorization and admission decisions.](../diagrams/markdown/53-serviceaccounts-authentication.png)

[Full-size diagram](../diagrams/markdown/53-serviceaccounts-authentication.png) · [Vector SVG](../diagrams/53-serviceaccounts-authentication.svg) · [Editable frame](../diagrams/53-serviceaccounts-authentication.excalidraw)

## 2 · Architecture fit: identity is an input to later decisions

The API server supports authentication mechanisms such as client certificates, bearer tokens and authentication integrations. Normal human users are generally represented by identities from outside the Kubernetes API; Kubernetes does not ordinarily provide a built-in User object to create for each person. ServiceAccounts, in contrast, are namespaced API objects. [S1, S2]

For a ServiceAccount named `web-reader` in `apps`, the authenticated username is:

```text
system:serviceaccount:apps:web-reader
```

The same name in another namespace is a different identity. Authentication also supplies group information relevant to authorization. Each namespace has a `default` ServiceAccount; a Pod without an explicit `serviceAccountName` is assigned that namespace's default. Under the default RBAC setup, that account has no extra permissions beyond the discovery permissions normally granted to authenticated principals. Actual bindings can change its effective access. [S1, S2]

The Pod does not send HTTP through its ServiceAccount object. Its client sends a request with a credential; the API server validates that credential and associates the request with an identity.

## 3 · Mechanism: projected, expiring credentials

For modern normal Pod credential projection, Kubernetes uses the TokenRequest mechanism and a projected volume. The kubelet obtains and rotates the projected token. The application/client must read refreshed credentials rather than keeping an expired value indefinitely. Token properties include audience and expiration; bound credentials also have a relationship to the bound object. [S1, S3]

| Concern | Question |
| --- | --- |
| Issuer/signature and configured authenticator | Is this credential trusted and valid? |
| Audience | Was it intended for this recipient? |
| Expiration | Is it still within its accepted lifetime? |
| Bound object, when applicable | Does the binding remain valid under the chosen validation mechanism? |
| Authorization | Does this identified caller have a grant for the requested action? |

Token validation details depend on how the recipient validates it. For example, an external service using offline JWT validation cannot automatically discover every bound-object deletion without an appropriate validation strategy. A TokenReview-based integration and a purely offline verifier have different dependencies and revocation behavior. [S1, S2]

The older pattern of a manually created long-lived ServiceAccount token Secret remains possible but lacks the automatic expiry/rotation properties of projected credentials. Use the supported short-lived approach when it fits. Audience selection is also not a permission grant: a token intended for one recipient does not create access to another API. [S1, S3]

## 4 · Avoid unnecessary credential delivery

Set `automountServiceAccountToken: false` on a ServiceAccount or Pod when the automatic API credential mount is unnecessary. If both specify the field, the Pod-level choice takes precedence. This controls automatic injection; it does not revoke an already copied token, prevent an explicitly configured projection or remove every other credential source. [S3]

The [identity fixture](../labs/53-58-security-extension/identity.example.yaml) demonstrates explicit identity assignment and disabling automatic mounting. Its image reference is synthetic and cannot be pulled. The fixture does not create a token or contact an API.

Separate API identity from related concepts:

- A ServiceAccount can reference image pull Secrets, but its API bearer token is not a registry password.
- Cloud workload identity requires the external provider's configured trust and authorization; the Kubernetes object alone does not grant cloud permissions.
- API identity does not automatically isolate network traffic or constrain host privileges. Revisit [NetworkPolicy](17-networkpolicy.md), then [Pod security](55-pod-security.md).

## 5 · Lab: predict credential eligibility and mount precedence

```bash
python3 scripts/verify-security-lessons.py --section authentication
```

The exercise uses public synthetic metadata to model audience, expiration and a bound UID. It checks the Pod-level automount override. No JWT is created, decoded or cryptographically verified; the model does not reproduce the complete API authenticator or object lifecycle checks.

Before reading its [results](../labs/53-58-security-extension/verification.json), predict whether a credential intended for `other-api`, an expired credential, or a mismatched bound UID passes the selected model. Then explain why a passing result still says nothing about Secret-reading permission.

## 6 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related mechanism |
| --- | --- | --- |
| One identity for many workloads | Simple but broad shared attribution and blast radius | Dedicated ServiceAccounts and minimal RBAC grants |
| Short-lived credentials | Rotation and client reload requirements | Supported clients and monitored authentication failures |
| Static long-lived credentials | Easier for some legacy clients, harder lifecycle control | TokenRequest/projection or an appropriate external identity integration |
| Disable automount | API clients may stop working if they expected it | Deliberately provide only required credentials |
| External token verification | Availability, trust and revocation choices | Explicit audience, issuer and verification contract |

At staff level, inventory credential producers, recipients, rotation behavior and owners. Keep application readiness failures distinct from authentication failures and from authorization denials. HTTP 401/403 can guide diagnosis, but proxies, anonymous configuration and admission errors mean a code alone is not a complete explanation.

## 7 · Predict before checking

1. Does a valid `web-reader` token automatically permit reading Secrets?
2. Are `apps/web-reader` and `payments/web-reader` the same identity?
3. If the ServiceAccount disables automount and the Pod enables it, which choice wins?
4. Does disabling automount revoke all credentials the workload could possess?

<details>
<summary>Check your reasoning</summary>

1. No. Authorization grants are separate.
2. No. ServiceAccount identity includes its namespace.
3. The Pod-level setting takes precedence.
4. No. It controls automatic mounting, not every credential source or revocation path.

</details>

## Evidence and limits

The selected metadata and mount-precedence checks passed offline on **28 November 2026**. No real token issuance, cryptographic verification, rotation or API authentication was exercised. [Lab guide](../labs/53-58-security-extension/README.md)

## Official sources

- **[S1]** [ServiceAccounts](https://kubernetes.io/docs/concepts/security/service-accounts/) — identity, use cases, token methods and external use.
- **[S2]** [Authentication](https://kubernetes.io/docs/reference/access-authn-authz/authentication/) — authenticators, usernames/groups and ServiceAccount credential validation.
- **[S3]** [Configure ServiceAccounts for Pods](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) — assignment, automount precedence and token projection.

**Next:** [RBAC](54-rbac.md) — grant the identified caller only the API work it needs.
