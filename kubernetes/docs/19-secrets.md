# 19 · Secrets: sensitive data and explicit trust

**Problem → controlled delivery → access and rotation** · About 40 minutes

[Previous: ConfigMaps](18-configmaps.md) · [Learning journey](../README.md)

Canvas frame **19 · Secrets — sensitive data, explicit trust**

After this lesson, use the [stage synthesis](13-19-synthesis.md) to trace a request and separate the control and data paths.

**Analogy:** A Secret is like a sealed envelope placed only where authorized readers can reach it.

**Where it breaks:** Base64 encoding, storage, process memory, and access permissions are separate security concerns.

**Web thread:** Deliver only the credentials `web` needs, and plan how the application adopts rotation. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: configuration can grant access

A database password differs from a log level: anyone who obtains it may gain access to another system. Putting it in an image spreads it to image readers and caches. Copying it into every Pod definition spreads it through deployment workflows. A ConfigMap separates settings from code, but provides no secrecy mechanism.

A Kubernetes **Secret** is a dedicated API object for small amounts of sensitive data, with explicit references for workload delivery. It separates sensitive values from ordinary workload configuration and lets the platform apply specific handling and access controls. It does not, on its own, establish all the protections a credential needs. [S1, S2]

This lesson uses only a **public, synthetic token**. The example token does not authenticate to any service. No real credentials are needed or examined.

## The visual model

![Secrets diagram: sensitive values enter the API and storage boundary, kubelet delivers only referenced values to the intended containers, and authorization, encryption, application handling, and rotation remain explicit responsibilities.](../diagrams/19-secrets.png)

[Full-size diagram](../diagrams/19-secrets.png) · [Vector SVG](../diagrams/19-secrets.svg) · [Editable frame](../diagrams/19-secrets.excalidraw)

Read the trust boundaries before the arrows. Who may read the API object? Who controls storage? Who may create a workload referencing it? Which container receives it? What happens after the application reads it?

## 2 · Encoding is not encryption

Our [teaching fixture](../labs/13-19-connectivity/secret.yaml) declares an arbitrary application value:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: demo-auth
  namespace: connectivity-lab
type: Opaque
stringData:
  token: demo-token-v1-NOT-A-REAL-CREDENTIAL
```

`stringData` accepts strings on write. Kubernetes merges them into `data`, whose API representation uses **base64**. If both fields supply the same key, `stringData` takes precedence. `stringData` is a write convenience and is not returned as a readable field. The official documentation cautions that it does not work well with server-side apply. Individual Secrets are limited to **1 MiB**. [S1, S4]

Base64 is reversible encoding. Anyone who can read a real Secret manifest's `data` can recover its contents. Encoding a credential does not make it suitable for an ordinary source repository. This course commits the fixture because it is deliberately public fake data. [S2]

Secret types express usage conventions and some validation: `Opaque` for arbitrary values, `kubernetes.io/tls` for a certificate/key pair, and image-registry credential types for image pulls. A type declaration alone does not configure external authentication, verify an application's authorization model, or create an HTTPS listener. [S1]

## 3 · Place it in the architecture

```text
operator / authorized delivery system
                 ↓ API authorization
           Secret API object → underlying storage
                 ↓ kubelet delivery for a referencing Pod
           intended container's file or environment
                 ↓ application reads and uses value
           authenticated operation against another system
```

The API/control path delivers the value. An application's subsequent database request does not pass through the Secret object as a network proxy.

Ordinary volume, environment, and image-pull references use Secrets from the Pod's namespace. Kubelet needs the referenced data to prepare the workload; an application reading a mounted file does not also need API `get secrets` permission. An application calling the API directly needs authorization for that API access. [S1]

A missing required Secret or required key can prevent startup. Inspect Pod events and references before treating the symptom as an application crash. Optional references have different behavior and should be a deliberate application contract. [S1]

### Four protections with different purposes

| Boundary | Protection / decision | What it does not establish |
| --- | --- | --- |
| API access | Least-privilege authorization, including RBAC | Does not encrypt stored values by itself |
| Underlying storage | Configure and verify encryption at rest and protect storage/backups/keys | Does not prevent an authorized API reader from obtaining plaintext |
| Workload creation and delivery | Restrict who can create workloads and which containers receive values | A namespace name alone does not prevent indirect access |
| Application use | Protect values after reading; avoid logs and unintended disclosure | A Secret object cannot fix application leakage or revoke credentials at the issuer |

By default, Kubernetes Secrets are stored unencrypted in the API server's underlying datastore. Encryption at rest is an actual cluster configuration to inspect and verify, not a property proved by `kind: Secret` or base64 readback. It was **not verified in this local lab**. [S1–S3]

`get`, `list`, and `watch` access can expose Secret contents. A person allowed to create Pods—or workloads that create Pods—in a namespace may obtain that namespace's Secrets by referencing them, even without direct Secret read permission. This is why workload creation and tenant boundaries belong in the security model. Privileged containers and node access introduce further trust boundaries. [S1, S2]

Mount or expose a Secret only to the containers that need it. The application must continue protecting the value after reading it from a file or environment variable. [S2]

## 4 · Delivery and update behavior

Secret consumers use the same delivery patterns as ConfigMaps. For example, a Pod template can read one key as an environment variable and mount Secret data as files:

```yaml
spec:
  containers:
    - name: reader
      env:
        - name: DEMO_TOKEN
          valueFrom:
            secretKeyRef:
              name: demo-auth
              key: token
      volumeMounts:
        - name: auth
          mountPath: /etc/course-auth
          readOnly: true
  volumes:
    - name: auth
      secret:
        secretName: demo-auth
```

This is a Pod template excerpt, not a complete manifest. Environment values remain snapshots, ordinary volume projections update eventually, and `subPath` mounts do not update automatically; see [Lesson 18](18-configmaps.md) for the shared mechanics. A refreshed file does not prove that the application reloaded it, established new connections, or stopped using the old credential. Editing a Secret does not automatically trigger a Deployment rollout. [S1, S5]

Marking a Secret `immutable: true` prevents changes to its data and cannot be reverted. A new-name strategy with an explicit Pod-template update can tie credential adoption to a rollout. That still requires the issuer and consumer to agree on the credential's validity. [S1]

## 5 · Lab: inspect metadata and compare only fake values

The [reader Deployment](../labs/13-19-connectivity/secret-reader.yaml) consumes the fixture as `DEMO_TOKEN`, an ordinary mounted file, and a `subPath` file. Start/reset the dedicated example:

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/secret.yaml" -f "$COURSE_LAB/secret-reader.yaml"
k -n connectivity-lab rollout restart deployment/secret-reader
k -n connectivity-lab rollout status deployment/secret-reader --timeout=120s
k -n connectivity-lab get secret demo-auth
k -n connectivity-lab describe secret demo-auth
```

`get` in its default table form and `describe` show metadata/type and data sizes without printing the bytes. Avoid broad Secret dumps while exploring a cluster.

Select the reader, then compare the known fixture inside it without printing the value:

```bash
LAB_SECRET_POD="$(course_ready_pod secret-reader)"
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$DEMO_TOKEN" = demo-token-v1-NOT-A-REAL-CREDENTIAL && echo "environment has public v1 fixture"'
k -n connectivity-lab patch secret/demo-auth --type=merge \
  -p '{"stringData":{"token":"demo-token-v2-NOT-A-REAL-CREDENTIAL"}}'
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$(cat /etc/course-auth/token)" = demo-token-v2-NOT-A-REAL-CREDENTIAL && echo "projected file has public v2 fixture"'
```

Repeat the final comparison until propagation completes. An early nonzero exit can simply mean the projection still has v1. Compare the other consumers:

```bash
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$DEMO_TOKEN" = demo-token-v1-NOT-A-REAL-CREDENTIAL && echo "environment still has public v1 fixture"'
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$(cat /etc/pinned-token)" = demo-token-v1-NOT-A-REAL-CREDENTIAL && echo "subPath still has public v1 fixture"'
k -n connectivity-lab rollout restart deployment/secret-reader
k -n connectivity-lab rollout status deployment/secret-reader --timeout=120s
LAB_SECRET_POD="$(course_ready_pod secret-reader)"
k -n connectivity-lab exec "$LAB_SECRET_POD" -- sh -c \
  'test "$DEMO_TOKEN" = demo-token-v2-NOT-A-REAL-CREDENTIAL && echo "new environment has public v2 fixture"'
```

The commands contain only known fake values. The [verification script](../scripts/verify-connectivity-lessons.py) also checked base64 API readback and the absence of `stringData` in the response, recording booleans rather than Secret contents.

## 6 · Rotation is a coordinated lifecycle

For a real credential, plan the issuer, stored value, consumer adoption, and retirement together. One possible overlap-based process is:

1. Issue a new credential while the previous credential remains temporarily valid, if the issuer supports overlap.
2. Deliver the replacement value through the chosen Secret/integration mechanism.
3. Reload or roll out consumers and verify authenticated operations using the new credential.
4. Retire the old credential at its issuer after verifying adoption and considering rollback.

This is a design pattern, not an automatic guarantee of a Secret update. Some issuers do not support overlap; those systems need another transition plan. A rollback can fail if the restored application depends on an already revoked credential.

| Benefit | Remaining problem | Related mechanism |
| --- | --- | --- |
| Dedicated sensitive-data API | Authorized or indirect readers can still retrieve values | RBAC, workload/admission controls, and tenant isolation |
| Central delivery | Long-lived credentials create exposure and rotation work | Short-lived identities/tokens where supported |
| Kubernetes-managed references | External issuer and revocation are separate | Credential issuer integration and explicit lifecycle ownership |
| Ordinary projected files | Delivery is eventual; application adoption varies | Reload contract or controlled rollout with adoption checks |
| External secret provider integration | Requires installation, identity, availability, and rotation design | External stores / Secrets Store CSI integrations, not an automatic Secret feature |

For Kubernetes API identity, the official documentation recommends short-lived tokens obtained through TokenRequest and projected ServiceAccount token volumes where appropriate, rather than manually managed long-lived ServiceAccount-token Secrets. That is a later identity lesson. External secret managers solve another part of the lifecycle; verify what the selected integration actually stores and refreshes. [S1, S2]

## 7 · Predict before checking

1. Is a base64-encoded database password safe to commit as ordinary YAML?
2. Does restricting direct Secret reads fully protect it from someone who can create Pods in its namespace?
3. Does a new mounted token guarantee existing database connections use it?
4. Does API readback prove encryption at rest is enabled?
5. Does changing a Kubernetes Secret revoke the previous credential at its issuer?

<details>
<summary>Check your reasoning</summary>

1. No. Base64 supplies no confidentiality.
2. No. Workload creation can provide indirect access.
3. No. Application adoption and connection behavior must be verified.
4. No. Verify storage encryption configuration and its effect separately.
5. No. Issuer-side validity and revocation are separate operations.

</details>

## Expected result

Using only the public dummy fixture, the ordinary projected file eventually reflects the update; the existing environment and `subPath` remain unchanged until replacement, and an explicit rollout loads the new environment. The record contains no Secret values. Encryption at rest and external credential authentication/rotation are not tested. [Recorded checks](../labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [Secrets](https://kubernetes.io/docs/concepts/configuration/secret/) — types, fields, constraints, namespace references, delivery, immutability, and trust boundaries.
- **[S2]** [Good practices for Kubernetes Secrets](https://kubernetes.io/docs/concepts/security/secrets-good-practices/) — encoding, access, workload creation, external stores, and application handling.
- **[S3]** [Encrypting confidential data at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) — actual encryption configuration and verification.
- **[S4]** [Secret API reference](https://kubernetes.io/docs/reference/kubernetes-api/config-and-storage-resources/secret-v1/) — write-only `stringData` and API fields.
- **[S5]** [Distribute credentials securely using Secrets](https://kubernetes.io/docs/tasks/inject-data-application/distribute-credentials-secure/) — environment consumers and restart requirements.

**Next:** [CPU/memory requests and limits](20-requests-limits.md) — connect placement, contention, and termination to explicit resource budgets.
