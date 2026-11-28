# Kubernetes learning contract

This course is for a software engineer who can use a shell, recognize basic YAML and describe a simple HTTP application, but need not already understand containers or Kubernetes. It starts with desired state and derives the mechanisms before asking for production decisions. The existing 58-lesson journey is preserved, from foundations through platform judgment, security and extension.

By completing the practice with independent evidence, the learner should be able to:

- Trace stored intent through controllers, scheduling, Node execution and reported progress; distinguish API acceptance from useful service.
- Implement and diagnose a small application using namespaces, selectors, Deployments, probes, discovery, configuration and explicit policies.
- Explain request accounting, runtime boundaries, feasible placement, volume lifetimes and finite/repeated execution; defend the application guarantees Kubernetes cannot provide.
- Operate safe changes and interpret evidence about rollouts, shutdown, disruption, logs, metrics and scaling.
- Compare exposure strategies and delivery ownership; promote an identified artifact with explicit success and recovery criteria.
- Reason about control-plane coordination, data recovery, compatibility, failure domains, tenancy, cost, user SLOs and platform ownership.
- Separate authentication, authorization, admission and runtime security; design a typed custom API and repeatable reconciliation, including external effects and deletion.

## Scope and practical stack

The teaching thread is the `web` HTTP application. Browser walkthroughs and 17 bounded live models need only a modern browser, use local assets and never access a cluster. Static lessons and full reading editions are available offline. Original diagrams and editable Excalidraw canvases remain available.

The imported cluster labs use Podman, kind, kubectl, Python 3 and, for selected delivery exercises, Helm. Their manifests and recorded source evidence target the versions stated in the original material, including Kubernetes v1.37; version support must be checked for the environment actually used. Labs run from this course directory, `kubernetes/`, rather than the learning repository root. Always select the named course kubeconfig and context. No tools, images, credentials or running cluster are included.

A single-node local lab cannot establish multi-zone resilience, provider autoscaling, real disaster recovery or full production security. Several later labs deliberately use offline arithmetic, schema or policy models. Each source chapter names what was and was not checked. This course teaches decision boundaries, not universal production manifests or certification coverage.

## Pace and evidence

Use one 30–60 minute study block per lesson for reading, prediction and recall; labs and independent variations need additional blocks. Work through eight stages in order, or use the course map to retrieve a known topic. Estimates are study guidance, not evidence of competence.

At each stage, reconstruct the state changes without the page, reproduce a relevant bounded experiment, then vary one assumption. Record the actor, evidence, expected outcome, observation and remaining uncertainty. The capstone combines a rollout, routing diagnosis, capacity analysis and a recovery/security design review. Its acceptance criteria describe independent work; importing this course records delivery only, not learner mastery.
