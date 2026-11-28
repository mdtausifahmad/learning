# Synthesis · Keep the `web` workload understandable

Use this trace after Lessons 08–12. The two namespaces are logical scopes; they do not imply separate Nodes. The connectivity path is intentionally left for the next stage.

![Excalidraw: visual-dev and visual-prod have separate Deployment to ReplicaSet to Pod ownership chains; Pods from both namespaces can share a Node, where kubelet runs different startup, readiness and liveness checks.](../diagrams/08-12-synthesis.png)

[Full-size diagram](../diagrams/08-12-synthesis.png) · [Vector SVG](../diagrams/08-12-synthesis.svg) · [Editable Excalidraw](../diagrams/08-12-synthesis.excalidraw)

Names identify objects; UIDs identify incarnations. A container restart can preserve the Pod UID, while a controller-created replacement Pod has a new UID. A Ready condition is an observation about the Pod, not proof of end-to-end user success.

**Prediction:** If a Pod disappears, which actor creates a replacement? If the same Pod remains but its container restart count increases, what changed?

[Back to the learning journey](../README.md) · [Lesson 12](12-probes-readiness.md)
