# 57 · CRDs: add a typed Kubernetes API

**Problem → resource schema → a versioned intent contract** · About 45 minutes

[Previous: admission and policy](56-admission-policy.md) · [Learning journey](../README.md) · [Next: controllers and operators](58-controllers-operators.md)

Canvas frame **57 · CRDs — add a typed Kubernetes API**

## 1 · The problem: repeated low-level input has no purpose-built contract

In [52](52-platform-interfaces-ownership.md), a local renderer accepted a small `web` service request. Suppose teams now need to discover those requests through the Kubernetes API, watch them, authorize access to them and observe lifecycle status. Encoding arbitrary input in ConfigMaps supplies storage, but not a new resource type with its own schema and API lifecycle.

A **CustomResourceDefinition (CRD)** registers a resource type with the API server. A **custom resource** is an instance of that type. Kubernetes can then expose API discovery, storage and configured schema behavior for it. A controller is separate code that supplies whatever domain behavior is required. [S1, S2]

**Analogy:** Define a new form with typed fields and validation, then submit completed forms.

**Where it breaks:** Registering a form does not hire the people who process it. Likewise, an accepted custom resource does not automatically create Deployments, attach data or verify a business outcome.

**Web thread:** Introduce an original course API, `course.example/v1`, kind `WebApp`. The API is a teaching design, not a built-in Kubernetes kind.

## The visual model

![A cluster-scoped CRD registers a namespaced WebApp type; instances have schema-backed spec and status, while a separate controller supplies behavior.](../diagrams/markdown/57-crds.png)

[Full-size diagram](../diagrams/markdown/57-crds.png) · [Vector SVG](../diagrams/57-crds.svg) · [Editable frame](../diagrams/57-crds.excalidraw)

## 2 · Architecture fit: extend the existing API machinery

| Item | Example | Meaning |
| --- | --- | --- |
| CRD object | `webapps.course.example` | Cluster-scoped registration of a new resource type |
| API group/version | `course.example/v1` | Versioned API vocabulary |
| Kind/resource | `WebApp` / `webapps` | Singular object kind and plural API resource |
| Instance scope | `Namespaced` | Each example instance belongs to a namespace |
| Instance | `apps/web` | One desired WebApp |
| Controller | Separate client code | Watches current state and attempts convergence |

The CRD's cluster scope does not make every instance cluster-scoped: `spec.scope` selects the instance scope. Once registered, ordinary API operations can be subject to authentication, RBAC and applicable admission. RBAC rules refer to the custom API group and resource, such as `course.example` and `webapps`. [S1, S2]

Kubernetes stores these objects; it does not infer an arbitrary implementation from a field named `replicas`. Built-in Deployment controllers watch Deployments, not every new kind that happens to contain the same field.

## 3 · Mechanism: design the schema and defaults

The [CRD fixture](../labs/53-58-security-extension/webapp-crd.example.yaml) uses `apiextensions.k8s.io/v1`, a structural OpenAPI schema and one served/storage version. Its selected `spec` fields are:

| Field | Course rule |
| --- | --- |
| `image` | Required string matching the synthetic course image/digest pattern |
| `replicas` | Integer from 2 through 6, default 3 |

The [instance](../labs/53-58-security-extension/webapp.example.yaml) requests three replicas. Its registry and digest are synthetic; schema acceptance does not prove the image exists or can run.

Structural schemas allow Kubernetes to reason about fields. Depending on the schema and preservation settings, unknown fields can be pruned. Client validation can also reject unknown input before it reaches the API. Do not promise that every unrecognized knob is stored, rejected or ignored without checking the actual schema and request mode. [S2]

Defaults and validation are interface behavior. A default replica count can affect cost and availability, and tightening a maximum can make previously valid updates fail. Choose defaults and compatibility policy deliberately; a schema should make supported intent clear rather than exposing every underlying Kubernetes option.

## 4 · Keep intent and observations separate

`spec` expresses desired state. `status` holds observations reported by the implementation. Enabling the `/status` subresource separates status updates from ordinary object updates under the API's subresource semantics, and permits separate RBAC grants such as `webapps/status`. It does not automatically decide which controller may write status or populate it. [S2]

A useful convention is `status.observedGeneration`: it identifies which desired generation the controller has processed. Conditions describe observations such as readiness, their reasons and when they changed. These are conventions your API/controller must implement, not a guarantee that Kubernetes fills arbitrary status fields. [S4]

For example, generation two with observed generation one means the recorded observation may refer to older intent. Even a current observed generation does not prove success: the condition could report an error or unknown readiness. [S4]

The fixture includes typed status fields and keyed conditions. The offline schema exercise only handles selected scalar **spec** fields; it does not validate the full object, conditions list semantics or Kubernetes structural-schema constraints.

## 5 · Versioning includes persisted data

A CRD can serve multiple versions, but one version is designated for storage. Conversion rules determine how clients and storage representations relate. A conversion webhook, if used, adds availability and compatibility dependencies to API operations. [S3]

Changing `storage: true` to a new version does **not** rewrite every existing record. Plan data migration, conversion and checks of `status.storedVersions` before removing an old stored version. Disabling an old served endpoint also affects clients still using it. [S3]

This is the same compatibility problem from [47](47-upgrades-api-compatibility.md), now owned by the team that introduced the custom API. API users can outlive the first controller implementation.

Uninstall deserves the same care. Deleting a CRD removes its API endpoint and the stored custom resources for that type; recreating the definition is not a substitute for restoring their data. Review cleanup, backups, finalizers and controller availability before changing lifecycle tooling. No deletion procedure is executed in this lesson. [S2]

## 6 · Lab: validate a small interface, without registering it

```bash
python3 scripts/verify-security-lessons.py --section crds
```

The model reads the fixture's scalar rules, accepts the chosen spec, supplies the missing replica default, omits an unknown knob under its selected pruning behavior, and rejects a string replica count, seven replicas and a mutable image tag.

This Python function is **not an OpenAPI or Kubernetes CRD validator**. It handles only the fixture's chosen fields. No API endpoint, conversion, storage migration or controller is installed or exercised. A local pass does not establish that an API server accepts the CRD itself.

Use the [review worksheet](../labs/53-58-security-extension/design-review.md) to justify why this service needs a CRD rather than the renderer from lesson 52, then assign schema, controller, conversion and uninstall owners.

## 7 · Tradeoffs and staff-level decisions

| Choice | Tradeoff | Related approach |
| --- | --- | --- |
| Introduce a custom API | Durable compatibility and support surface | Template/renderer where API lifecycle is unnecessary |
| Strict supported schema | Less flexibility; migration work when needs change | Versioned contract and explicit escape path |
| Multiple served versions | More conversion and test combinations | Bounded deprecation and storage migration plan |
| Expose status | Requires honest observation and ownership | Defined conditions and separate writer permissions |
| Delete the type during uninstall | Can remove user intent/data | Explicit lifecycle contract and recoverable backups |

## 8 · Predict before checking

1. Does registering this CRD create a `web` Deployment?
2. Are its WebApp instances cluster-scoped because the CRD is?
3. Does switching the storage version migrate every old record immediately?
4. Does current `observedGeneration` mean the application is Ready?

<details>
<summary>Check your reasoning</summary>

1. No. Separate controller behavior is required.
2. No. The fixture declares namespaced instances.
3. No. Existing stored data needs a migration procedure.
4. No. Check the condition and the actual service outcome.

</details>

## Evidence and limits

Selected spec defaulting, pruning and validation cases passed offline on **28 November 2026**. No real schema admission, CRD registration, conversion or storage migration was tested. [Recorded checks](../labs/53-58-security-extension/verification.json)

## Official sources

- **[S1]** [Custom resources](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) — resources, controllers and extension choices.
- **[S2]** [Extend the API with CRDs](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/) — schemas, defaulting, pruning, scope, status and deletion.
- **[S3]** [CRD versioning](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definition-versioning/) — served/storage versions, conversion and migration.
- **[S4]** [Kubernetes API conventions](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md) — the project's spec/status and condition conventions.

**Next:** [Custom controllers and operators](58-controllers-operators.md) — implement the lifecycle behind stored intent, including retries and deletion.
