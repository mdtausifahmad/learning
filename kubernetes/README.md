# Kubernetes: a visual course

[Open the course](index.html) · [Visual lab](visual-lab.html) · [Full guide](GUIDE.html) · [Reference sheets](reference/index.html) · [Return to the library](../index.html#quality-delivery-operations)

The complete 58-lesson Kubernetes journey, imported from the existing local guide and integrated into **Quality, delivery, and operations**. Every lesson includes the original explanation, examples, prediction exercises and citations plus a narrated four-step interactive diagram. Seventeen live browser models let you vary constraints and watch the resulting state.

Start with [what Kubernetes does](lessons/0001-what-kubernetes-does.html). Use the [learning contract](MISSION.md) for prerequisites and outcomes, [teaching notes](NOTES.md) for the authoring workflow, and [resources](RESOURCES.md) for source provenance and verification limits.

## Use the original labs

Every shell command in a lesson assumes the **course directory** is the current directory:

```bash
# From the learning checkout:
cd kubernetes
pwd
# This directory contains labs/, docs/, diagrams/ and scripts/.
```

Begin with [local cluster setup](lessons/0007-local-cluster-kubectl.html). It explains Podman, kind, the named context and kubeconfig, application setup, observation and cleanup. Each later lab has its own assumptions and alternatives:

- Lessons 8–12: application fixtures and [historical evidence](labs/08-12-application/verification.json); follow the individual lesson commands.
- Lessons 13–19: [connectivity and configuration](labs/13-19-connectivity/index.html).
- Lessons 20–29: [resources and persistence](labs/20-29-resources/index.html).
- Lessons 30–38: [operation and scaling](labs/30-38-operations/index.html).
- Lessons 39–44: [delivery](labs/39-44-delivery/index.html).
- Lessons 45–52: [staff engineering models](labs/45-52-staff/index.html).
- Lessons 53–58: [security and extension models](labs/53-58-security-extension/index.html).

Cluster commands explicitly target `kind-k8s-visual-lab` using `labs/07-local-cluster/.state/kubeconfig`. That private state, local binaries and images were not imported. Source-only manifests are labeled in their lessons; do not apply every fixture together. Check versions and installed components before drawing conclusions about HPA, VPA, Gateway API or a provider integration.

For independent synthesis, use the [capstone brief](capstone/README.md), [release worksheet](labs/39-44-delivery/release-plan.html), [platform design worksheet](labs/45-52-staff/design-review.html), [recovery worksheet](labs/45-52-staff/recovery-plan.html) and [security/extension worksheet](labs/53-58-security-extension/design-review.html).

## Preserve and maintain the material

Original diagrams, editable canvases, their generators, source checks and lab results are included. The [import manifest](provenance/import-manifest.json) identifies the copied content by SHA-256. The [original course README](provenance/original-readme.txt) is retained as a text provenance artifact; its old path links are not the new public navigation.

`docs/` is the authoring source. Public lesson pages and both guides are generated from it. Follow [NOTES.md](NOTES.md) to rebuild and validate; read the root [course-authoring workflow](../docs/course-authoring.md) before extending the curriculum.
