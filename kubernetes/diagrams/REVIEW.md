# Original diagram refinement · 22 November 2026

The lesson diagrams now use the detailed style from the supplied [diagram_kubernetes.excalidraw](sources/diagram_kubernetes.excalidraw). This source copy is byte-for-byte identical to the file supplied from Documents. The earlier compact replacements are retained in a [backup](backups/compact-review.excalidraw).

All **29 original lesson frames, 1,911 elements, 1,190 text elements and 99 embedded icons** are preserved. The component roles, architecture boundaries, problem/solution sequence, examples, mechanism explanations, tradeoffs, exercises and source notes remain in the diagrams. Text content is unchanged apart from line breaks. Colors and arrowhead direction are preserved.

The refinements address specific spacing and text-fit problems. Supporting native text smaller than 18 px is now 18 px. A few captions were moved, text areas were widened or rewrapped, three card rows received more vertical space, and two local-cluster arrows were rerouted around labels. Frames retain their original 1640 px width and detailed vertical layout; the canvas follows the original single-column order with spacing between lessons. Frame names and IDs follow the repository's 01–29 lesson numbering. The two existing 00a/00b reference frames retain all 88 original elements unchanged.

Every lesson has a PNG at **3280 px wide**, a self-contained SVG with Excalifont and embedded icons, and an editable Excalidraw scene. The [saved learning canvas](kubernetes-learning.excalidraw) and the 08–12, 13–19 and 20–29 bundles contain the same lesson elements as the individual files. Historical live-canvas screenshots remain unchanged; the refined deliverables are the saved local scenes and exports.

## Review by lesson

Click a lesson to inspect its image. SVGs use the same basename; every Markdown lesson links to both its SVG and editable scene. Element counts include the native frame, text, shapes, arrows and icons.

| Lesson / image | Preserved structure and targeted repairs | Elements | Editable source |
| --- | --- | ---: | --- |
| [01-what-kubernetes-does](01-what-kubernetes-does.png) | Restored the complete component view and replacement snapshots; repositioned two connection labels. | 94 | [Edit](01-what-kubernetes-does.excalidraw) |
| [02-containers-images-registries](02-containers-images-registries.png) | Restored packaging, distribution, runtime and tradeoff views; added clearance around captions. | 88 | [Edit](02-containers-images-registries.excalidraw) |
| [03-pods](03-pods.png) | Restored control-plane context, Pod containment, volume sharing, replication and recovery panels. | 75 | [Edit](03-pods.excalidraw) |
| [04-nodes-clusters](04-nodes-clusters.png) | Restored Node roles, failure recovery, local capacity and tradeoffs; enlarged source text. | 75 | [Edit](04-nodes-clusters.excalidraw) |
| [05-control-plane-components](05-control-plane-components.png) | Restored the API hub, controllers, scheduler, etcd, cloud integration and failure panels; moved a caption. | 107 | [Edit](05-control-plane-components.excalidraw) |
| [06-api-objects-spec-status](06-api-objects-spec-status.png) | Restored the API object, reporting actors, four snapshots and identity fields; repaired spec-panel padding. | 106 | [Edit](06-api-objects-spec-status.excalidraw) |
| [07-local-cluster-kubectl](07-local-cluster-kubectl.png) | Restored the nested Mac/VM/kind architecture and command panels; repaired client-box padding and API arrows. | 106 | [Edit](07-local-cluster-kubectl.excalidraw) |
| [08-namespaces](08-namespaces.png) | Restored shared API and namespace/Node relationships; moved a placement label and expanded a tradeoff row. | 59 | [Edit](08-namespaces.excalidraw) |
| [09-labels-selectors](09-labels-selectors.png) | Restored selector examples and explanation panels; widened two text areas within their existing cards. | 58 | [Edit](09-labels-selectors.excalidraw) |
| [10-deployments-replicasets](10-deployments-replicasets.png) | Restored ownership, revision and rollout panels; widened one text area within its existing card. | 65 | [Edit](10-deployments-replicasets.excalidraw) |
| [11-pod-lifecycle](11-pod-lifecycle.png) | Restored phases, container state and lifecycle panels; wrapped long text and expanded the mechanism row. | 58 | [Edit](11-pod-lifecycle.excalidraw) |
| [12-probes-readiness](12-probes-readiness.png) | Restored the three probes, ordinary Service path and all explanation panels; enlarged small labels. | 68 | [Edit](12-probes-readiness.excalidraw) |
| [13-pod-networking](13-pod-networking.png) | Restored both Node/Pod views and tradeoffs; wrapped long text and expanded the mechanism row. | 55 | [Edit](13-pod-networking.excalidraw) |
| [14-services-endpointslices](14-services-endpointslices.png) | Restored the controller, API records, separate traffic path and tradeoffs; enlarged the watch caption. | 63 | [Edit](14-services-endpointslices.excalidraw) |
| [15-dns](15-dns.png) | Restored resolver/API relationships, separate connection flow, record types and tradeoffs. | 60 | [Edit](15-dns.excalidraw) |
| [16-gateway-ingress](16-gateway-ingress.png) | Restored both routing APIs and supporting panels; lifted two class captions clear of their borders. | 57 | [Edit](16-gateway-ingress.excalidraw) |
| [17-networkpolicy](17-networkpolicy.png) | Restored client cases, peer matching, selected backends, mechanisms and tradeoffs. | 53 | [Edit](17-networkpolicy.excalidraw) |
| [18-configmaps](18-configmaps.png) | Restored environment/projected-volume/subPath comparisons, reload rules and tradeoffs. | 52 | [Edit](18-configmaps.excalidraw) |
| [19-secrets](19-secrets.png) | Restored writer, storage, delivery and access boundaries, rotation and tradeoff explanations. | 61 | [Edit](19-secrets.excalidraw) |
| [20-requests-limits](20-requests-limits.png) | Restored placement arithmetic, runtime enforcement, units, defaults and tradeoff explanations. | 50 | [Edit](20-requests-limits.excalidraw) |
| [21-qos-eviction](21-qos-eviction.png) | Restored QoS classes, three interruption paths, pressure reasoning and tradeoffs. | 53 | [Edit](21-qos-eviction.excalidraw) |
| [22-scheduling](22-scheduling.png) | Restored scheduling stages, Node examples and preemption limits; wrapped one long stage label. | 63 | [Edit](22-scheduling.excalidraw) |
| [23-affinity-topology](23-affinity-topology.png) | Restored all three placement tools, the zone-skew example and the tradeoff panels. | 57 | [Edit](23-affinity-topology.excalidraw) |
| [24-taints-tolerations](24-taints-tolerations.png) | Restored taint eligibility, remaining checks, effects and dedication tradeoffs. | 53 | [Edit](24-taints-tolerations.excalidraw) |
| [25-persistent-storage](25-persistent-storage.png) | Restored Pod/PVC/PV/backend relationships, provisioning, lifetime/access-mode notes and tradeoffs. | 56 | [Edit](25-persistent-storage.excalidraw) |
| [26-statefulsets](26-statefulsets.png) | Restored both ordinal members, separate PVCs, DNS identity, ordering, retention and tradeoffs. | 51 | [Edit](26-statefulsets.excalidraw) |
| [27-jobs](markdown/27-jobs.png) | Restored indexed attempts, completion/retry controls and tradeoffs; widened a heading slightly. | 51 | [Edit](27-jobs.excalidraw) |
| [28-cronjobs](markdown/28-cronjobs.png) | Restored schedule-to-outcome stages, three controls, imperfect triggering and tradeoffs. | 61 | [Edit](28-cronjobs.excalidraw) |
| [29-daemonsets](markdown/29-daemonsets.png) | Restored eligible-Node coverage, scheduling/rollout details, cost and tradeoff panels. | 56 | [Edit](29-daemonsets.excalidraw) |

## Verified

- Visually reviewed all 29 final exports and inspected the Pods lesson at 940 px reading width.
- Chromium measured every rendered text line with the embedded font: no text overflow, clipping, overlapping text, box-edge crossings, or arrows crossing labels.
- Compared original and refined elements: no lesson elements or icons were removed, and all text content, colors and arrowhead directions were preserved. Only whitespace wrapping and layout/font-size corrections changed.
- Verified unique IDs, frame membership, native text font family 5, minimum native font size 18 px, embedded icon assets and PNG dimensions.
- Compared individual lesson elements with the master and all three bundles: exact matches.
- Checked that all 88 reference elements, existing icon files, historical live-canvas screenshots and the earlier lesson-builder scripts remain unchanged.
- The source file supplied in Documents is unchanged. Its repository copy has the same SHA-256 hash, recorded with the counts in [layout-checks.json](layout-checks.json).

This is a visual refinement of the existing teaching material. The recorded cluster experiments were not rerun.

## Edit and regenerate

Drag [kubernetes-learning.excalidraw](kubernetes-learning.excalidraw), or an individual lesson scene, into [Excalidraw](https://excalidraw.com/) to edit it.

The unchanged input is [sources/diagram_kubernetes.excalidraw](sources/diagram_kubernetes.excalidraw). Individual corrections are recorded by original element ID in [layout-adjustments.json](layout-adjustments.json); coordinates `dx` and `dy` are offsets relative to that source. After changing a correction, run from the repository root:

```bash
python3 scripts/build-reviewed-diagrams.py
node scripts/render-diagram-pngs.mjs
```

The Node command needs Playwright and Chromium installed. If Playwright is outside the repository, set `NODE_PATH` to its `node_modules` directory. The renderer also refreshes the PNG path actually embedded by each lesson. Lessons 27–29 use fresh assets in `diagrams/markdown/` so previews do not reuse their earlier image URLs. `--measure-only` runs layout checks without writing PNGs; `--only=03,07` restricts a run to selected lesson numbers. Set `DIAGRAM_QA_REPORT` to save findings as JSON and `DIAGRAM_METRICS` to save the measured text bounds. Neither command contacts a Kubernetes cluster.

The builder preserves original text and elements, applies the explicit layout corrections, keeps inter-frame spacing, updates the individual scenes, master and bundles, and exports SVGs through [render-excalidraw-svg.py](../scripts/render-excalidraw-svg.py). The older lesson builders are retained; run the reviewed builder last if they are used.

Excalifont is bundled from the [official Excalidraw source](https://github.com/excalidraw/excalidraw/tree/master/packages/excalidraw/fonts/Excalifont) under the [SIL Open Font License](fonts/OFL.txt). Icon provenance remains documented in [icons/README.md](icons/README.md).

## Synthesis diagrams

The four synthesis pages now embed Excalidraw illustrations in place of their Mermaid blocks. Their surrounding explanations and prediction exercises are retained. The new views use the existing icon assets, Excalifont and the lesson color palette.

| Page | Visual focus | Native elements | Editable source |
| --- | --- | ---: | --- |
| [01–07](../docs/01-07-synthesis.md) | API state, scheduler binding, Node execution and status; a bare Pod has no replacement controller. | 49 | [Edit](01-07-synthesis.excalidraw) |
| [08–12](../docs/08-12-synthesis.md) | Separate namespace ownership chains, shared host placement and kubelet probe observations. | 65 | [Edit](08-12-synthesis.excalidraw) |
| [13–19](../docs/13-19-synthesis.md) | Separate DNS, API watches and application traffic, plus external routing, configuration and policy. | 59 | [Edit](13-19-synthesis.excalidraw) |
| [20–29](../docs/20-29-synthesis.md) | Resource intent, placement and conditional Node-failure recovery for a Deployment-managed Pod. | 58 | [Edit](20-29-synthesis.excalidraw) |

Total: **4 frames and 231 editable elements**. The [synthesis bundle](synthesis-overviews.excalidraw) contains all four. The same frames are appended after the lessons in the saved master canvas. All 1,999 previously existing elements remain unchanged.

Build these views with `python3 scripts/build-synthesis-diagrams.py`, then export and measure only these four with `node scripts/render-diagram-pngs.mjs --synthesis`. The reviewed lesson builder also regenerates them automatically so a later lesson rebuild retains the synthesis views. PNGs, self-contained SVGs and editable sources share each synthesis page's basename. Layout and preservation results are recorded in [synthesis-checks.json](synthesis-checks.json).


## Delivery lessons 39–44 · 28 November 2026

Six new native frames contain **298 editable elements**, all new text in Excalifont (family 5). Each lesson has an embedded native Excalidraw 1640 × 1800 PNG, matching editable scene and self-contained SVG. Each actual frame was visually inspected before export; browser reload preserved the full live scene. [Six-frame bundle](39-44-delivery-concepts.excalidraw) · [Integrity report](39-44-delivery-integrity.json).

| Lesson | Elements | Editable source |
| --- | ---: | --- |
| 39 · Strategy selection | 43 | [Edit](39-deployment-strategies.excalidraw) |
| 40 · Canary release | 53 | [Edit](40-canary-release.excalidraw) |
| 41 · Blue/green releases | 49 | [Edit](41-blue-green.excalidraw) |
| 42 · Helm charts | 48 | [Edit](42-helm-charts.excalidraw) |
| 43 · CI/CD integration | 53 | [Edit](43-cicd-integration.excalidraw) |
| 44 · GitOps | 52 | [Edit](44-gitops.excalidraw) |

Both earlier layouts were preserved independently. The canonical master extends 2,686 elements to 2,984 and 50 frames; the historical live canvas extends 2,455 to 2,753 and 46 frames. Canonical new frames are translated into its reading column; their relative layout and content match the browser exports. Existing elements and image assets remain unchanged. The PNGs retain the native embedded scene at its live coordinates; the standalone editable files use canonical coordinates.

`scripts/build-delivery-concepts.py` writes drafts under `diagrams/drafts/39-44-delivery/` and does not overwrite reviewed native exports. Export only a selected lesson's SVG with `python3 scripts/render-excalidraw-svg.py diagrams/39-deployment-strategies.excalidraw`. The older reviewed builder targets the original 29-lesson source; do not use it to regenerate this expanded master. The [delivery lab record](../labs/39-44-delivery/verification.json) separates offline evidence from unrun cluster/controller experiments.

## Staff engineering lessons 45–52 · 28 November 2026

Eight new native frames contain **383 editable elements** with all text in Excalifont (family 5) and seven embedded Kubernetes icons. Each frame has a native **1640 × 1800 PNG**, a Markdown image copy, a self-contained SVG and an individual editable scene. All eight were visually inspected in Excalidraw, exported and preserved after browser reload. [Eight-frame bundle](45-52-staff-concepts.excalidraw) · [Integrity report](45-52-staff-integrity.json) · [Layout report](45-52-staff-layout.json) · [Artifact checks](45-52-staff-artifact-checks.json).

| Lesson | Elements | Editable source |
| --- | ---: | --- |
| 45 · Control plane and etcd resilience | 54 | [Edit](45-control-plane-resilience.excalidraw) |
| 46 · Backup/restore and disaster recovery | 48 | [Edit](46-backup-disaster-recovery.excalidraw) |
| 47 · Upgrades and API compatibility | 47 | [Edit](47-upgrades-api-compatibility.excalidraw) |
| 48 · Failure-domain design | 48 | [Edit](48-failure-domain-design.excalidraw) |
| 49 · Multi-tenancy | 45 | [Edit](49-multi-tenancy.excalidraw) |
| 50 · Capacity and cost | 45 | [Edit](50-capacity-cost.excalidraw) |
| 51 · SLOs | 45 | [Edit](51-slos.excalidraw) |
| 52 · Platform interfaces and ownership | 51 | [Edit](52-platform-interfaces-ownership.excalidraw) |

The canonical master extends **2,984 → 3,367 elements / 58 frames**; the live scene extends **2,753 → 3,136 / 54**. Both retain their own earlier layouts. Earlier elements and embedded assets are unchanged. Canonical new frames are translated into its reading column with 1900-unit frame spacing; their relative content matches the live exports. PNGs retain their native embedded scenes at live coordinates. Individual editable files and the bundle use canonical coordinates.

Chromium measured all **391 rendered text lines** across the eight final SVGs and found no layout issues. Validation also checks IDs, frame membership, font family, asset availability, individual/bundle/master agreement, PNG signatures and dimensions, SVG XML, and Markdown targets.

The new builder `scripts/build-staff-concepts.py` writes drafts to `diagrams/drafts/45-52-staff/`. Do not run old builders against the expanded master: they target earlier course baselines. To regenerate a selected SVG, use `python3 scripts/render-excalidraw-svg.py diagrams/45-control-plane-resilience.excalidraw`. To measure only this stage, use `node scripts/render-diagram-pngs.mjs --only=45,46,47,48,49,50,51,52 --measure-only` with the dependency path described above.

[Staff verification](../labs/45-52-staff/verification.json) records eight passing offline models/public-file checks. These are not live HA, etcd restore, upgrade, zone-loss, tenant isolation, cloud billing or alert-delivery tests. Security and extension remain deferred as requested.

## Security and extension lessons 53–58 · 28 November 2026

Six new native frames contain **289 editable elements**, including seven embedded Kubernetes icons; all new text uses Excalifont (family 5). Every frame was visually inspected in Excalidraw, exported as a native **1640 × 1800 PNG** with an embedded scene, and retained after reload. The individual editable sources and six-frame bundle use canonical coordinates; the PNGs retain the corresponding live coordinates. [Bundle](53-58-security-extension-concepts.excalidraw) · [Integrity](53-58-security-extension-integrity.json) · [Layout](53-58-security-extension-layout.json) · [Artifact checks](53-58-security-extension-artifact-checks.json).

| Lesson | Elements | Editable source |
| --- | ---: | --- |
| 53 · ServiceAccounts and authentication | 49 | [Edit](53-serviceaccounts-authentication.excalidraw) |
| 54 · RBAC | 47 | [Edit](54-rbac.excalidraw) |
| 55 · Pod security | 48 | [Edit](55-pod-security.excalidraw) |
| 56 · Admission and policy | 48 | [Edit](56-admission-policy.excalidraw) |
| 57 · CRDs | 49 | [Edit](57-crds.excalidraw) |
| 58 · Custom controllers and operators | 48 | [Edit](58-controllers-operators.excalidraw) |

The canonical master extends **3,367 → 3,656 elements / 64 frames** and live extends **3,136 → 3,425 / 60**. Earlier element properties and embedded assets remain unchanged in each separate layout. New canonical frames retain their native relative geometry and 1900-unit frame spacing. The browser scene was copied again after reload and matched all pre-reload elements.

Chromium measured **322 rendered text lines** in the final six SVGs and reported zero layout findings. Final artifact checks cover IDs, memberships, fonts, bounds, icon data, native-to-canonical translation, individual/bundle/master agreement, image signatures/dimensions, SVG XML and local Markdown targets.

`scripts/build-security-concepts.py` writes drafts under `diagrams/drafts/53-58-security-extension/`; it does not overwrite reviewed exports. Regenerate a selected SVG with `python3 scripts/render-excalidraw-svg.py diagrams/53-serviceaccounts-authentication.excalidraw`. Measure only this stage with `node scripts/render-diagram-pngs.mjs --only=53,54,55,56,57,58 --measure-only`, using the dependency path described above. Do not run the old baseline builders against the expanded master.

The [lab record](../labs/53-58-security-extension/verification.json) contains six passing bounded offline exercises. No token issuance, installed RBAC grant, complete PSS/admission enforcement, CRD registration or deployed controller/operator behavior was tested. The dedicated course API refused connection during this stage's read-only check. Earlier notes that security and extension were deferred describe the preceding stage; lessons 53–58 are now delivered.
