# Capstone: explain, change and recover web

This is an independent exercise, not a pre-completed reference solution. Use the same small `web` application throughout. Complete the browser/worksheet track without a cluster; the optional local track adds execution evidence. State which track and components you actually tested.

## 1. Reconstruct the mechanism

Draw your own path from a Deployment change to a useful response: API intent, Deployment/ReplicaSet ownership, Pod creation, scheduling, startup, readiness, discovery and forwarding. Label a concrete object/field or runtime observation at every handoff.

Acceptance: explain one failure at each boundary, distinguish a container restart from a new Pod UID, and show why an accepted Deployment cannot prove user success. Then reconstruct the model without the course open.

## 2. Find an unfamiliar routing failure

In the browser Service model, accidentally include a worker in the selector, then make one selected web Pod unready. Before changing the input, predict selected and serving sets. Explain how an actual wrong targetPort would differ from this selector failure.

Optional local track: follow Lesson 36's intentionally wrong targetPort experiment in the named course cluster. Capture the failing original request, DNS result, Service port mapping, backend listener, smallest repair and the same request succeeding. Follow its cleanup instructions.

Acceptance: produce evidence for the suspected boundary and an observation that would falsify your first hypothesis. Do not treat DNS success as connectivity proof.

## 3. Release without violating the budget

Use the rollout simulator with three replicas, surge one and zero unavailable. Complete a transition from A to B, recording every create/available/retire action. In a second run, assume B never becomes available. Define when you hold and when you choose recovery.

Acceptance: never go below three available or above four modeled Pod slots; explain why actual terminating processes can complicate these counts. Describe data compatibility, image identity and configuration assumptions before proposing rollback. Complete the existing delivery release worksheet with your own policy.

## 4. Change the constraints

The service now requires two surviving replicas after either east or west zone fails, and must admit one extra replica during change. Use the failure-domain board and the scheduling/capacity lessons to propose placement and request budgets. Then double per-Pod CPU request while CPU usage stays fixed.

Acceptance: compute surviving capacity in both failures, name storage and downstream dependencies, explain the changed HPA denominator, and identify when larger machines or different constraints are required. Do not infer resilience from replica count alone.

## 5. Own recovery, security and extension

Complete the recovery, platform and security worksheets. Include a recovery set beyond etcd, RPO/RTO targets and a useful-service check. Give `apps/web-reader` only the API operations it needs; separately identify admission/runtime controls. If introducing a WebApp CRD, describe repeated reconciliation, durable external-operation identity and finalizer failure handling.

Acceptance: defend a case where a simpler Deployment or separate cluster is preferable; name responsible owners and the evidence needed before claiming recovery or isolation works. Compare the decision with at least one alternative.

## Evidence record

For each milestone record: date, assumptions, prediction, changed input, observed result, evidence path, untested boundary and next question. Passing a browser exercise is evidence about that model; a local lab is evidence about that environment. Neither alone establishes production readiness or mastery of the whole course.
