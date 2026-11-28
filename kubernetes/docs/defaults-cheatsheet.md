# Kubernetes defaults cheat sheet

These are upstream defaults described by the guide, not guaranteed effective values for every cluster. Kubernetes minor version, feature gates, admission policy, and component configuration can change behavior. Verify the admitted object and the cluster's version when a default matters operationally.

| Area | Default or rule of thumb stated in the guide | Lesson |
| --- | --- | --- |
| Namespace selection | A namespaced request without an explicit namespace normally uses `default` in the active context | [08](08-namespaces.md) |
| Deployment rolling update | `maxSurge: 25%`; `maxUnavailable: 25%` | [10](10-deployments-replicasets.md) |
| Deployment history | `revisionHistoryLimit: 10` | [10](10-deployments-replicasets.md) |
| Deployment progress deadline | `progressDeadlineSeconds: 600` | [10](10-deployments-replicasets.md) |
| Probe timing | `initialDelaySeconds: 0`, `periodSeconds: 10`, `timeoutSeconds: 1`, `failureThreshold: 3` | [12](12-probes-readiness.md) |
| Pod restart policy | `Always` when omitted for ordinary Pods | [11](11-pod-lifecycle.md) |
| Job retry bound | `backoffLimit: 6` when not specified | [27](27-jobs.md) |
| CronJob overlap | `concurrencyPolicy: Allow` when omitted | [28](28-cronjobs.md) |
| CronJob missed schedules | More than 100 missed schedules can prevent catch-up; `startingDeadlineSeconds` narrows the interval considered | [28](28-cronjobs.md) |
| Unreachable Node | Common automatically-added tolerations allow 300 seconds before eviction handling; verify the Pod's admitted tolerations and controller configuration | [04](04-nodes-clusters.md), [24](24-taints-tolerations.md) |

**How to use this page:** cover the middle column, recall the value and what it affects, then check the linked lesson. A default is not an SLO, a safety guarantee, or proof that your cluster has no admission overrides.

[Back to the learning journey](../README.md)
