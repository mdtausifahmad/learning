# Synthesis · From an API request to a running Pod

Use this trace after Lessons 01–07. It stays at the level of API objects, control-plane actors, Nodes, and Pods; workload controllers are introduced in the next stage.

![Excalidraw: kubectl submits a bare Pod specification to the API server; etcd persists API state, the scheduler records a feasible Node assignment, and kubelet with the runtime starts containers and reports status through the API.](../diagrams/01-07-synthesis.png)

[Full-size diagram](../diagrams/01-07-synthesis.png) · [Vector SVG](../diagrams/01-07-synthesis.svg) · [Editable Excalidraw](../diagrams/01-07-synthesis.excalidraw)

The arrows describe asynchronous handoffs, not one synchronous function call. An accepted API request does not prove that the Pod was scheduled, started, or became useful.

**Prediction:** If the API server stores the request but no Node has enough requested capacity, which step remains incomplete? What evidence distinguishes that from an image-pull failure?

[Back to the learning journey](../README.md) · [Lesson 07](07-local-cluster-kubectl.md)
