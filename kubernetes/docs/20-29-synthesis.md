# Synthesis · Resource decisions and node failure

Use this trace after Lessons 20–29. It connects resource intent to placement, then follows one illustrative Node failure for a Deployment-managed `web` Pod. Recovery is asynchronous and depends on configured policy and available capacity.

![Excalidraw: Pod resource and placement requirements lead to scheduling, Node execution and status reporting. Lost Node contact can lead through taints, tolerations and Pod deletion to ReplicaSet replacement and another placement attempt; policy, capacity and storage can delay recovery.](../diagrams/20-29-synthesis.png)

[Full-size diagram](../diagrams/20-29-synthesis.png) · [Vector SVG](../diagrams/20-29-synthesis.svg) · [Editable Excalidraw](../diagrams/20-29-synthesis.excalidraw)

The common 300-second toleration is a default, not an immediate-failure timer or a guarantee of replacement. Stateful workloads have additional at-most-one and storage considerations; a replacement may remain pending until its requirements are satisfiable. See [Lesson 24](24-taints-tolerations.md), [Lesson 26](26-statefulsets.md), and the [defaults sheet](defaults-cheatsheet.md).

**Prediction:** Which stages can delay replacement after a Node stops reporting? What evidence would show the replacement is blocked by capacity rather than still waiting for the toleration?

[Back to the learning journey](../README.md) · [Lesson 29](29-daemonsets.md)
