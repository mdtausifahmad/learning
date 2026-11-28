# Kubernetes guide glossary

Use this as a retrieval aid, not as a substitute for the lesson that explains each mechanism.

| Term | Working meaning | First lesson |
| --- | --- | --- |
| API object | A versioned record with identity, desired spec, and reported status | [06](06-api-objects-spec-status.md) |
| Reconciliation | Repeatedly compare observed state with declared intent and act toward the target | [01](01-what-kubernetes-does.md) |
| Container image | Packaged filesystem and metadata used to create a container | [02](02-containers-images-registries.md) |
| Pod | Smallest ordinary scheduling unit; containers in it share selected resources | [03](03-pods.md) |
| Node | A machine registered to a cluster and able to run Pods | [04](04-nodes-clusters.md) |
| Control plane | API and control components that record and act on cluster state | [05](05-control-plane-components.md) |
| Namespace | Scope for namespaced API objects and a policy attachment point | [08](08-namespaces.md) |
| Label | Key/value metadata used to identify objects | [09](09-labels-selectors.md) |
| Selector | A rule a consumer evaluates to choose matching objects | [09](09-labels-selectors.md) |
| Owner reference | UID-based relationship recording an object's controller/owner | [10](10-deployments-replicasets.md) |
| Deployment | Controller-managed declarative application updates using ReplicaSets | [10](10-deployments-replicasets.md) |
| ReplicaSet | Controller that maintains a target number of matching Pods | [10](10-deployments-replicasets.md) |
| Pod UID | Identity of one Pod incarnation | [11](11-pod-lifecycle.md) |
| Readiness | Observation that a container/Pod is currently eligible for use under configured rules | [12](12-probes-readiness.md) |
| CNI | Interface used by runtimes to integrate container networking | [13](13-pod-networking.md) |
| Service | Stable access abstraction for a backend set or other configured target | [14](14-services-endpointslices.md) |
| EndpointSlice | API representation of a subset of Service endpoints and their conditions | [14](14-services-endpointslices.md) |
| Cluster DNS | Name-resolution service for cluster resource records | [15](15-dns.md) |
| Gateway API | Routing API with resources interpreted by an installed controller | [16](16-gateway-ingress.md) |
| Ingress | Stable API for HTTP(S) routing intent; an implementation is required | [16](16-gateway-ingress.md) |
| NetworkPolicy | API rules selecting Pods and describing allowed traffic directions | [17](17-networkpolicy.md) |
| ConfigMap | API object for non-confidential configuration data | [18](18-configmaps.md) |
| Secret | API object for sensitive configuration data; access and storage protections are separate | [19](19-secrets.md) |
| Request | Resource budget used in scheduling/accounting and other decisions | [20](20-requests-limits.md) |
| Limit | Runtime resource boundary with resource-specific enforcement behavior | [20](20-requests-limits.md) |
| QoS class | Classification derived from admitted CPU/memory settings | [21](21-qos-eviction.md) |
| Eviction | Termination through a specific kubelet or API policy path | [21](21-qos-eviction.md) |
| Scheduler | Component that selects a Node for an unscheduled Pod | [22](22-scheduling.md) |
| Affinity | Hard or preferred placement relationship | [23](23-affinity-topology.md) |
| Taint / toleration | Node repulsion rule and Pod-side matching permission | [24](24-taints-tolerations.md) |
| PersistentVolumeClaim (PVC) | Namespaced request for storage | [25](25-persistent-storage.md) |
| PersistentVolume (PV) | Cluster storage resource bound to a claim | [25](25-persistent-storage.md) |
| StatefulSet | Controller for Pods needing stable identity and ordered semantics | [26](26-statefulsets.md) |
| Job | Controller that tracks finite work toward completion | [27](27-jobs.md) |
| CronJob | Schedule that creates Jobs approximately at configured times | [28](28-cronjobs.md) |
| DaemonSet | Controller that runs a Pod on each eligible Node | [29](29-daemonsets.md) |

[Back to the learning journey](../README.md)
