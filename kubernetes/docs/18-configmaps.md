# 18 · ConfigMaps: separate configuration and plan its updates

**Problem → independent settings → delivery and adoption** · About 35 minutes

[Previous: NetworkPolicy](17-networkpolicy.md) · [Learning journey](../README.md) · [Next: Secrets](19-secrets.md)

Canvas frame **18 · ConfigMaps — separate config, plan updates**

**Analogy:** A ConfigMap is like a shared settings board that an application may read at startup or watch for changes.

**Where it breaks:** Delivery updates do not make the application adopt new values automatically.

**Web thread:** Give `web` non-sensitive configuration separately from the image and verify how it reloads. · [stage map](../diagrams/web-app-learning-map.svg#webmap-stage-03)

## 1 · The problem: one application, several environments

The same application image runs in development and production, but its database hostname, feature mode, and log settings differ. Baking those values into each image creates extra builds and makes the deployed artifact depend on its environment. Putting values directly into every workload definition duplicates configuration and couples edits to those definitions.

A **ConfigMap** stores small amounts of non-confidential configuration independently of the image and the Pods consuming it. A Pod can reference that configuration rather than embedding every value in its template. Changing configuration then becomes a separate operation, with an important consequence: **changing the stored configuration and making an application adopt it are separate events**. [S1]

## The visual model

![ConfigMap diagram: API configuration is delivered by kubelet as environment variables or projected files; file updates are eventual, existing environments remain old, and application reload is a separate responsibility.](../diagrams/18-configmaps.png)

[Full-size diagram](../diagrams/18-configmaps.png) · [Vector SVG](../diagrams/18-configmaps.svg) · [Editable frame](../diagrams/18-configmaps.excalidraw)

Follow the three boundaries: stored value → delivered value → value actually used by the application. An API update proves only the first boundary has changed.

## 2 · What the object contains

Unlike a Deployment, a ConfigMap does not organize its contents under `spec`. It has `data` for UTF-8 strings and `binaryData` for base64-encoded binary content. The keys in these two maps must not overlap. Its data cannot exceed **1 MiB**. It is not a general database, large file store, or secrecy mechanism. [S1]

Our [example](../labs/13-19-connectivity/configmap.yaml) starts with:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-settings
  namespace: connectivity-lab
data:
  mode: blue
```

One key can hold a simple value; another could hold the text of a configuration file. Kubernetes delivers those bytes; the application defines their meaning and validates their syntax.

Ordinary Pod references require the ConfigMap and Pod to be in the **same namespace**. An application using the Kubernetes API directly can read another namespace if authorized, but that is a different integration with an explicit permission and availability dependency. [S1]

## 3 · Choose a consumption contract

| Method | How the application sees it | Update consequence |
| --- | --- | --- |
| `env[].valueFrom.configMapKeyRef` | A selected key becomes an environment variable | An existing process's environment does not refresh automatically |
| `envFrom[].configMapRef` | Keys populate environment variables | Same environment update limitation |
| Command/arguments | Can expand configured environment variables using Kubernetes argument expansion | Existing process arguments are not rewritten |
| ConfigMap volume | Keys appear as read-only files | Projected files eventually update; the application must reread/reload |
| Volume mounted with `subPath` | A selected path is mounted at another location | It does **not** receive ConfigMap updates |
| Application reads the API | Application fetches/watches objects | Application handles authorization, retries, updates, and adoption |

These mechanisms are documented in the ConfigMap overview and configuration task. [S1, S2]

Pod template excerpt (not a complete manifest):

```yaml
spec:
  containers:
    - name: reader
      env:
        - name: APP_MODE
          valueFrom:
            configMapKeyRef:
              name: app-settings
              key: mode
      volumeMounts:
        - name: config
          mountPath: /etc/course-config
          readOnly: true
  volumes:
    - name: config
      configMap:
        name: app-settings
```

With required references, a missing ConfigMap or key prevents the container from starting. A missing `configMapKeyRef` appears as `CreateContainerConfigError`; a missing ConfigMap volume or projected key appears as `FailedMount` in Pod events. Inspect them with `k -n connectivity-lab describe pod NAME`. [S1]

Our [reader Deployment](../labs/13-19-connectivity/config-reader.yaml) deliberately consumes the same key in three ways:

```text
app-settings.data.mode
    ├─ APP_MODE                       environment snapshot
    ├─ /etc/course-config/mode        ordinary volume projection
    └─ /etc/pinned-mode               subPath mount
```

That makes update behavior visible without changing the application image.

## 4 · Architecture fit: kubelet delivers; application code adopts

The API server stores the ConfigMap through the cluster's storage path. The Pod template records references to its name and keys. Kubelet prepares those values for the Pod's containers. For mounted mutable ConfigMaps, kubelet periodically checks freshness using its configured watch/cache strategy, so projection updates are **eventual**, not synchronous with the API write. [S1]

The application does not have to call kube-apiserver to read a delivered file or environment variable. If it uses the API directly, it does need the corresponding API permissions and error handling.

Neither a ConfigMap edit nor a file refresh automatically teaches an application to reload. A program that reads its configuration only at startup can keep using the old setting even after the file changes. A program holding an already opened file also needs a correct reread strategy. Choose an explicit application reload contract or replace Pods deliberately.

A Deployment does not automatically roll out because a referenced ConfigMap changed: the reference in its Pod template is still the same. A rollout restart changes the template and creates replacement Pods through the Deployment/ReplicaSet machinery from Lesson 10. [S1, S2]

## 5 · Lab: change the source, then observe three consumers

Use the dedicated local cluster from [Lesson 07](07-local-cluster-kubectl.md). These commands reset only this lesson's example to blue and replace its reader, so the starting environment is blue even if the recorded verification already ran.

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/configmap.yaml" -f "$COURSE_LAB/config-reader.yaml"
k -n connectivity-lab rollout restart deployment/config-reader
k -n connectivity-lab rollout status deployment/config-reader --timeout=120s
LAB_CONFIG_POD="$(course_ready_pod config-reader)"
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- printenv APP_MODE
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/course-config/mode
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/pinned-mode
```

Initially all three values should be blue. Record the Pod UID, then update only the ConfigMap:

```bash
k -n connectivity-lab get pod "$LAB_CONFIG_POD" -o jsonpath='{.metadata.uid}{"\n"}'
k -n connectivity-lab patch configmap/app-settings --type=merge -p '{"data":{"mode":"green"}}'
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/course-config/mode
```

Repeat the last read until projection catches up. An immediate old value is compatible with eventual propagation. If it remains old, inspect the reference, mount type, kubelet health, and propagation path.

Now compare:

```bash
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- printenv APP_MODE
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- cat /etc/pinned-mode
k -n connectivity-lab get pod "$LAB_CONFIG_POD" -o jsonpath='{.metadata.uid}{"\n"}'
```

The ordinary file becomes green; the existing environment and `subPath` file remain blue. The Pod UID stays the same. File refresh did not replace the Pod.

Explicitly replace the reader and inspect the new environment:

```bash
k -n connectivity-lab rollout restart deployment/config-reader
k -n connectivity-lab rollout status deployment/config-reader --timeout=120s
LAB_CONFIG_POD="$(course_ready_pod config-reader)"
k -n connectivity-lab exec "$LAB_CONFIG_POD" -- printenv APP_MODE
```

The new reader loads green at startup. These are delivery checks using a sleeping reader, not evidence that a real application supports live configuration reload.

## 6 · Tradeoffs and the next mechanisms

| Benefit | Remaining problem | Related approach |
| --- | --- | --- |
| Same image across environments | Invalid settings can still break the program | Application validation and representative rollout checks |
| Shared mutable source | Readers may temporarily use different generations | Explicit rollout/reload policy; backward-compatible settings |
| File updates without Pod replacement | Application may keep cached old values | Application reload protocol, or controlled Pod replacement |
| Versioned configuration names | Old objects accumulate and references must change | Deployment history, retention, and cleanup policy |
| `immutable: true` prevents data edits | Contents and immutability cannot be changed in place | Create a new named ConfigMap, update the Pod template, and roll out |
| Simple configuration storage | Confidential values need different handling | **Secrets**, access control, and a credential lifecycle |

Immutability is a data-change constraint, not access control. A name such as `app-settings-v2` helps make rollout intent explicit, but naming alone does not make an object immutable. Conversely, changing a ConfigMap at the same name does not record a new application revision automatically. [S1]

Design configuration as part of the release contract: which code versions understand it, which consumers have adopted it, how mixed generations behave, and what rollback means. Rolling back a Deployment alone does not restore a mutable ConfigMap's old contents.

## 7 · Predict before checking

1. The API says green, but the mounted file still says blue. Is that necessarily a failure?
2. The file says green. Must the application's behavior already have changed?
3. Does editing a referenced ConfigMap automatically replace Deployment Pods?
4. Will a `subPath` mount eventually receive this update?
5. Can `immutable: true` be changed back to false to edit data?

<details>
<summary>Check your reasoning</summary>

1. No. Projection is eventual; persistent staleness needs diagnosis.
2. No. Delivery and application adoption are different steps.
3. No. Use an explicit template change/restart or another deliberate rollout mechanism.
4. No. That mount does not receive ConfigMap updates.
5. No. Use a replacement/new-name strategy and update consumers.

</details>

## Expected result

Changing blue to green eventually updates the ordinary projected file, while the existing environment and `subPath` file stay blue. An explicit Deployment rollout gives a new Pod the green environment value. [Recorded checks](../labs/13-19-connectivity/verification.json)

## Official sources

- **[S1]** [ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/) — motivation, object fields, size, consumption, namespace scope, propagation, `subPath`, and immutability.
- **[S2]** [Configure a Pod to use a ConfigMap](https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-configmap/) — environment, arguments, volumes, and update examples.

**Next:** [Secrets](19-secrets.md) — sensitive configuration needs explicit access, delivery, and rotation boundaries.
