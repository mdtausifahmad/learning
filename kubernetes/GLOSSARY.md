# Kubernetes guide glossary

Use this as a retrieval aid, not as a substitute for the lesson that explains each mechanism.

| Term | Working meaning | First lesson |
| --- | --- | --- |
| API object | A versioned record with identity, desired spec, and reported status | [06](lessons/0006-api-objects-spec-status.html) |
| Reconciliation | Repeatedly compare observed state with declared intent and act toward the target | [01](lessons/0001-what-kubernetes-does.html) |
| Container image | Packaged filesystem and metadata used to create a container | [02](lessons/0002-containers-images-registries.html) |
| Pod | Smallest ordinary scheduling unit; containers in it share selected resources | [03](lessons/0003-pods.html) |
| Node | A machine registered to a cluster and able to run Pods | [04](lessons/0004-nodes-clusters.html) |
| Control plane | API and control components that record and act on cluster state | [05](lessons/0005-control-plane-components.html) |
| Namespace | Scope for namespaced API objects and a policy attachment point | [08](lessons/0008-namespaces.html) |
| Label | Key/value metadata used to identify objects | [09](lessons/0009-labels-selectors.html) |
| Selector | A rule a consumer evaluates to choose matching objects | [09](lessons/0009-labels-selectors.html) |
| Owner reference | UID-based relationship recording an object's controller/owner | [10](lessons/0010-deployments-replicasets.html) |
| Deployment | Controller-managed declarative application updates using ReplicaSets | [10](lessons/0010-deployments-replicasets.html) |
| ReplicaSet | Controller that maintains a target number of matching Pods | [10](lessons/0010-deployments-replicasets.html) |
| Pod UID | Identity of one Pod incarnation | [11](lessons/0011-pod-lifecycle.html) |
| Readiness | Observation that a container/Pod is currently eligible for use under configured rules | [12](lessons/0012-probes-readiness.html) |
| CNI | Interface used by runtimes to integrate container networking | [13](lessons/0013-pod-networking.html) |
| Service | Stable access abstraction for a backend set or other configured target | [14](lessons/0014-services-endpointslices.html) |
| EndpointSlice | API representation of a subset of Service endpoints and their conditions | [14](lessons/0014-services-endpointslices.html) |
| Cluster DNS | Name-resolution service for cluster resource records | [15](lessons/0015-dns.html) |
| Gateway API | Routing API with resources interpreted by an installed controller | [16](lessons/0016-gateway-ingress.html) |
| Ingress | Stable API for HTTP(S) routing intent; an implementation is required | [16](lessons/0016-gateway-ingress.html) |
| NetworkPolicy | API rules selecting Pods and describing allowed traffic directions | [17](lessons/0017-networkpolicy.html) |
| ConfigMap | API object for non-confidential configuration data | [18](lessons/0018-configmaps.html) |
| Secret | API object for sensitive configuration data; access and storage protections are separate | [19](lessons/0019-secrets.html) |
| Request | Resource budget used in scheduling/accounting and other decisions | [20](lessons/0020-requests-limits.html) |
| Limit | Runtime resource boundary with resource-specific enforcement behavior | [20](lessons/0020-requests-limits.html) |
| QoS class | Classification derived from admitted CPU/memory settings | [21](lessons/0021-qos-eviction.html) |
| Eviction | Termination through a specific kubelet or API policy path | [21](lessons/0021-qos-eviction.html) |
| Scheduler | Component that selects a Node for an unscheduled Pod | [22](lessons/0022-scheduling.html) |
| Affinity | Hard or preferred placement relationship | [23](lessons/0023-affinity-topology.html) |
| Taint / toleration | Node repulsion rule and Pod-side matching permission | [24](lessons/0024-taints-tolerations.html) |
| PersistentVolumeClaim (PVC) | Namespaced request for storage | [25](lessons/0025-persistent-storage.html) |
| PersistentVolume (PV) | Cluster storage resource bound to a claim | [25](lessons/0025-persistent-storage.html) |
| StatefulSet | Controller for Pods needing stable identity and ordered semantics | [26](lessons/0026-statefulsets.html) |
| Job | Controller that tracks finite work toward completion | [27](lessons/0027-jobs.html) |
| CronJob | Schedule that creates Jobs approximately at configured times | [28](lessons/0028-cronjobs.html) |
| DaemonSet | Controller that runs a Pod on each eligible Node | [29](lessons/0029-daemonsets.html) |

[Back to the learning journey](index.html)


[Course map](index.html) · [Interactive reference](reference/0006-glossary.html)
