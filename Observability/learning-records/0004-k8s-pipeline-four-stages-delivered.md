# Kubernetes telemetry pipeline delivered — four stages, Instrument to Grafana

Delivered on request (from the learner's "Observability V3.md"): Part VII, lessons 17–24, structured by
that document's four stages — Instrument (inside the pod), Collect & enrich (OTel Collector), Store by
signal shape, and Correlate & visualize (Grafana) — plus a Staff lesson on running the pipeline as a
platform. Each lesson has an interactive pipeline explorer, step animations and simulators, and is
backed by reference sheets 18–25, GUIDE Part VIII and the runnable `examples/k8s-observability/`.

This records **delivery, not mastery**. No quiz results, lab runs or explanations from the learner have
been observed for lessons 17–24 yet.

Evidence to look for next:

- He runs the example and walks alert → exemplar → trace → logs himself, and can explain why some
  exemplars return "trace not found" (tail sampling).
- Given a missing signal (no pod name, split trace, no exemplar), he names the stage and the cause.
- He applies the four stages to a service he owns: which stage his team controls, and what it costs.
