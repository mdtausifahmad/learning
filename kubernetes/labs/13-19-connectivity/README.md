# Connectivity and configuration lab · Lessons 13–19

Use the dedicated local cluster from [Lesson 07](../../docs/07-local-cluster-kubectl.md). Read the individual lesson before its experiment. All Kubernetes commands use the course kubeconfig and `kind-k8s-visual-lab` context explicitly.

The lab uses namespaces `connectivity-lab` and `connectivity-peer`. The Secret fixture is a **public fake token**, not a credential for any service.

## Prepare and explore

```bash
# Run from the repository root; source this helper in each terminal.
source labs/13-19-connectivity/env.sh
k apply -f "$COURSE_LAB/namespaces.yaml"
k apply -f "$COURSE_LAB/web.yaml" -f "$COURSE_LAB/clients.yaml"
k -n connectivity-lab rollout status deployment/web --timeout=120s
k -n connectivity-lab wait --for=condition=Ready pod/client-allowed pod/client-other --timeout=120s
k -n connectivity-peer wait --for=condition=Ready pod/client-peer --timeout=120s
```

Follow the lessons in order:

| Lesson | Experiment |
| --- | --- |
| [13 · Pod networking](../../docs/13-pod-networking.md) | Call a Pod IP directly |
| [14 · Services and EndpointSlices](../../docs/14-services-endpointslices.md) | Replace a backend while retaining the Service |
| [15 · DNS](../../docs/15-dns.md) | Compare ordinary and headless answers |
| [16 · Gateway API and Ingress](../../docs/16-gateway-ingress.md) | Inspect prerequisites; server dry-run the placeholder Ingress |
| [17 · NetworkPolicy](../../docs/17-networkpolicy.md) | Test an isolated destination and an additive allow; remove experimental policies |
| [18 · ConfigMaps](../../docs/18-configmaps.md) | Compare environment, projected volume, and `subPath` adoption |
| [19 · Secrets](../../docs/19-secrets.md) | Compare the same delivery paths using only the public fixture |

Do not apply every YAML file in this directory indiscriminately. The Gateway example uses placeholder implementation names, and the policy examples intentionally restrict the selected lab backend. Each lesson identifies what to apply and remove.

`course_ready_pod APP_LABEL` selects a ready, non-terminating Pod after rollout. It avoids accidentally inspecting an older Pod that is still shutting down.

## Automated verification

```bash
python3 scripts/verify-connectivity-lessons.py
```

This full run prepares the networking fixtures, replaces one managed backend Pod, tests the two experimental policies, resets the dedicated ConfigMap/fake Secret, patches them, and restarts their reader Deployments. It writes [verification.json](verification.json). It removes its experimental policies after the policy test. It leaves the lab running with ConfigMap mode green and the public v2 Secret fixture.

`--resume` reuses the recorded Pod/Service observations and repeats the later checks; the network fixtures and recorded Service must still exist. Prefer a full run for a new verification. Public dummy values are compared internally; the record contains no Secret contents.

The original behavior checks passed on **22 November 2026**. Subsequent script improvements reset the fixtures for repeatability and compare backend **UID** removal instead of assuming IP addresses cannot be reused. Those maintenance edits received syntax/static review; the full cluster experiment was not repeated after them.

## Evidence and limits

| Scope | Recorded outcome |
| --- | --- |
| Pod HTTP | Passed on the single local Node; cross-node path not tested |
| Service replacement | Service IP retained; ready endpoint set converged |
| DNS | Ordinary VIP and headless Pod answers verified; qualified cross-namespace HTTP passed |
| External routing | Ingress server dry-run accepted; Gateway CRDs absent; external controller/data plane not tested |
| NetworkPolicy | Deny blocked a fresh connection; matching client allowed; other two clients denied |
| ConfigMap | Ordinary file updated; existing environment/`subPath` stayed old; rollout loaded new environment |
| Secret | Same delivery checks passed using the public fixture; base64/write-only field behavior verified |
| Secret storage | Encryption at rest not verified |
| Previous lessons | Both previous `web` Deployments retained two ready replicas |

Official factual references are linked in each lesson. The examples and verification are teaching material, not production deployment templates.
