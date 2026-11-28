/* ===========================================================================
   Pipeline explorer — the whole Kubernetes telemetry pipeline on one canvas.
   <div class="px" data-px data-step="1"></div>
     data-step   : initial walkthrough step (1–8, one per lesson 17–24)
     data-links  : "off" to hide lesson deep links (e.g. outside lessons/)
   Signal filter (all / metrics / logs / traces), Prev/Next walkthrough,
   clickable components with an inspector, and animated flow along edges
   (disabled under prefers-reduced-motion). No dependencies.
   =========================================================================== */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var SIG = { metrics: "Metrics", logs: "Logs", traces: "Traces" };

  var NODES = {
    app: { x: 28, y: 58, w: 160, h: 70, label: "Spring Boot pod", sub: "app + OTel Java agent", group: "Kubernetes node · workload", sig: ["metrics", "logs", "traces"], lesson: "0018-instrumenting-spring-boot-otel.html",
      role: "Business code runs; the agent (or a starter) creates spans around HTTP, JDBC and messaging calls, records RED and JVM metrics, and puts trace_id/span_id into the logging MDC.",
      proto: "OTLP http/protobuf to :4318 (agent 2.x default) for traces and metrics; JSON log lines to stdout.",
      k8s: "Downward API injects k8s.pod.ip / pod name into OTEL_RESOURCE_ATTRIBUTES; OTLP endpoint is the node-local Collector (hostPort or internalTrafficPolicy: Local).",
      fail: "OOMKill loses whatever is still in the SDK batch queues; an unpropagated hop splits one request into several traces.",
      snipLabel: "One JSON log line, already correlated", snipFmt: "JSON (stdout)",
      snip: '{"@timestamp":"2026-11-28T11:19:02.118Z","log.level":"INFO",\n "service.name":"checkout","message":"Order persisted",\n "trace_id":"4bf92f3577b34da6a3ce929d0e0e4736",\n "span_id":"00f067aa0ba902b7","order.id":"A-1042"}' },
    file: { x: 28, y: 248, w: 160, h: 62, label: "Node log file", sub: "/var/log/pods/…", group: "Kubernetes node · disk", sig: ["logs"], lesson: "0020-how-logs-leave-the-pod.html",
      role: "The container runtime appends every stdout/stderr line to a file on the node, prefixed with time, stream and a partial-line flag. kubectl logs reads the same file.",
      proto: "CRI log format on local disk; kubelet rotates by size (containerLogMaxSize, default 10Mi) and keeps a few files.",
      k8s: "Survives container restarts, not node loss. Fast-logging pods can rotate files away before a lagging collector reads them.",
      fail: "Rotation + collector lag deletes unread lines; node termination loses everything not yet shipped.",
      snipLabel: "Raw CRI line on disk", snipFmt: "CRI",
      snip: '2026-11-28T11:19:02.118934Z stdout F {"@timestamp":"2026-11-28T11:19:02.118Z",\n  "log.level":"INFO","message":"Order persisted","trace_id":"4bf92f35…"}' },
    agent: { x: 236, y: 150, w: 150, h: 76, label: "Collector agent", sub: "DaemonSet · 1 per node", group: "Kubernetes node · platform", sig: ["metrics", "logs", "traces"], lesson: "0021-otel-collector-pipeline.html",
      role: "Receives OTLP from local pods, tails node log files (filelog), and adds k8s.* metadata while it can still match the pod by IP. Routes spans by trace_id.",
      proto: "OTLP in :4317/:4318 · filelog in · OTLP out (load_balancing for traces).",
      k8s: "Needs hostPath mounts (/var/log/pods read-only, /var/lib/otelcol for checkpoints) and RBAC get/list/watch on pods, namespaces, replicasets.",
      fail: "Down → pods' SDK queues fill and drop; restart without file_storage → filelog resumes at end of file and skips lines.",
      snipLabel: "Processor order that matters", snipFmt: "Collector YAML",
      snip: "processors: [memory_limiter, k8sattributes]   # limiter first\nexporters:\n  load_balancing:\n    routing_key: traceID\n    resolver: { k8s: { service: otel-gateway-headless.observability } }\n    protocol: { otlp: { sending_queue: { batch: {} } } }" },
    gateway: { x: 426, y: 150, w: 150, h: 76, label: "Collector gateway", sub: "Deployment · N replicas", group: "Cluster · platform", sig: ["metrics", "logs", "traces"], lesson: "0021-otel-collector-pipeline.html",
      role: "Trace-wide decisions (tail sampling), credentials, retries, disk-backed queues and fan-out to one backend per signal.",
      proto: "OTLP in; OTLP/HTTP out to Prometheus, Loki and Tempo.",
      k8s: "Headless Service lets agents hash trace IDs onto stable replicas; HPA/rollouts reshuffle ~1/N of routes.",
      fail: "Spans of one trace on different replicas → fragmented tail decisions; num_traces too small → traces evicted before decision_wait.",
      snipLabel: "Tail sampling policies", snipFmt: "Collector YAML",
      snip: "tail_sampling:\n  decision_wait: 10s\n  num_traces: 100000\n  policies:\n    - { name: errors, type: status_code, status_code: { status_codes: [ERROR] } }\n    - { name: slow,   type: latency, latency: { threshold_ms: 1500 } }\n    - { name: base,   type: probabilistic, probabilistic: { sampling_percentage: 10 } }" },
    prom: { x: 616, y: 34, w: 140, h: 62, label: "Prometheus", sub: "metrics TSDB", group: "Storage", sig: ["metrics"], lesson: "0022-store-by-signal-shape.html",
      role: "Stores numeric time series; each unique label set is a series. Keeps a small ring buffer of exemplars that point at trace IDs.",
      proto: "OTLP receiver /api/v1/otlp/v1/metrics (--web.enable-otlp-receiver) or scrape.",
      k8s: "Promote only bounded resource attributes to labels; the rest land in target_info.",
      fail: "High-cardinality labels (user_id, pod per request) explode series count and memory.",
      snipLabel: "p99 with exemplars", snipFmt: "PromQL",
      snip: 'histogram_quantile(0.99, sum by (le, service_name) (\n  rate(http_server_request_duration_seconds_bucket{service_name="checkout"}[5m])))\n# exemplar: {trace_id="4bf92f3577b34da6a3ce929d0e0e4736"} 2.34' },
    loki: { x: 616, y: 157, w: 140, h: 62, label: "Loki", sub: "logs store", group: "Storage", sig: ["logs"], lesson: "0022-store-by-signal-shape.html",
      role: "Indexes a handful of labels (streams) and compresses the lines; trace_id is kept as structured metadata, not a label.",
      proto: "Native OTLP at /otlp (Loki 3.x, structured metadata enabled).",
      k8s: "service_name, k8s_namespace_name… become labels; k8s_pod_name is no longer recommended as a label.",
      fail: "trace_id or pod name as labels → millions of tiny streams; queries and ingestion slow down.",
      snipLabel: "Logs for one trace", snipFmt: "LogQL",
      snip: '{service_name="checkout"} | trace_id="4bf92f3577b34da6a3ce929d0e0e4736"' },
    tempo: { x: 616, y: 280, w: 140, h: 62, label: "Tempo", sub: "trace store", group: "Storage", sig: ["traces"], lesson: "0022-store-by-signal-shape.html",
      role: "Stores spans in object storage keyed by trace ID; TraceQL searches span and resource attributes.",
      proto: "OTLP gRPC :4317 / HTTP :4318.",
      k8s: "Usually behind the gateway's sampler: only kept traces arrive.",
      fail: "A trace dropped by sampling → exemplar and log links lead to “trace not found”.",
      snipLabel: "Find failing checkout spans", snipFmt: "TraceQL",
      snip: '{ resource.service.name = "checkout" && status = error } | select(span.http.route)' },
    grafana: { x: 790, y: 150, w: 128, h: 76, label: "Grafana", sub: "query & correlate", group: "Query", sig: ["metrics", "logs", "traces"], lesson: "0023-correlate-visualize-grafana.html",
      role: "Queries each store in its own language and turns shared IDs into links: exemplar → trace, span → logs, log → trace.",
      proto: "PromQL · LogQL · TraceQL over HTTP to each datasource.",
      k8s: "Correlation is datasource configuration (exemplarTraceIdDestinations, tracesToLogsV2, derivedFields).",
      fail: "Without the links the data exists but people copy IDs between tabs mid-incident.",
      snipLabel: "Incident path", snipFmt: "Workflow",
      snip: "1. p99 panel spikes → click exemplar ◆\n2. Tempo waterfall: payment → PSP span 2.1 s, status=ERROR\n3. “Logs for this span” → Loki filtered by trace_id\n4. ERROR PSP timeout after 2000 ms" }
  };

  // Edges: id, from-point, to-point (cubic), signals carried.
  var EDGES = [
    { id: "app-agent", d: "M188,93 C215,93 205,170 236,170", sig: ["metrics", "traces"], pill: "OTLP :4318", px: 206, py: 120 },
    { id: "app-file", d: "M108,128 L108,248", sig: ["logs"], pill: "stdout", px: 108, py: 190 },
    { id: "file-agent", d: "M188,279 C215,279 205,206 236,206", sig: ["logs"], pill: "filelog", px: 210, py: 255 },
    { id: "agent-gw", d: "M386,188 L426,188", sig: ["metrics", "logs", "traces"], pill: "OTLP", px: 406, py: 176 },
    { id: "gw-prom", d: "M576,170 C600,170 592,65 616,65", sig: ["metrics"] },
    { id: "gw-loki", d: "M576,188 L616,188", sig: ["logs"] },
    { id: "gw-tempo", d: "M576,206 C600,206 592,311 616,311", sig: ["traces"] },
    { id: "prom-graf", d: "M756,65 C780,65 766,170 790,170", sig: ["metrics"], pill: "PromQL", px: 773, py: 95 },
    { id: "loki-graf", d: "M756,188 L790,188", sig: ["logs"], pill: "LogQL", px: 773, py: 178 },
    { id: "tempo-graf", d: "M756,311 C780,311 766,206 790,206", sig: ["traces"], pill: "TraceQL", px: 773, py: 285 }
  ];
  var BOUNDS = [
    { x: 14, y: 22, w: 386, h: 334, label: "Kubernetes node" },
    { x: 412, y: 22, w: 178, h: 334, label: "Cluster services" },
    { x: 602, y: 10, w: 168, h: 346, label: "Storage backends" }
  ];
  var STEPS = [
    { t: "17 · The map: four stages", d: "Instrument → Collect & enrich → Store by signal shape → Correlate & visualize. Nine boxes, three signals, one shared trace_id.", nodes: Object.keys(NODES), node: "app", lesson: "0017-k8s-telemetry-pipeline-mental-model.html" },
    { t: "Stage 1 · Instrument (inside the pod) — 18", d: "The agent turns library calls into spans and metrics and stamps trace_id into every log line, without business-code changes.", nodes: ["app"], edges: ["app-agent", "app-file"], node: "app" },
    { t: "Stage 1 · Instrument: propagate — 19", d: "Between services, context travels in the W3C traceparent header. One dropped header and the request becomes two unrelated traces.", nodes: ["app"], edges: ["app-agent"], node: "app", lesson: "0019-context-propagation-traceparent.html" },
    { t: "Stage 1 · Instrument: logs leave the pod — 20", d: "stdout → node file → filelog, or OTLP straight from the SDK. Each path loses different lines under different failures.", nodes: ["app", "file", "agent"], edges: ["app-file", "file-agent"], node: "file" },
    { t: "Stage 2 · Collect & enrich (Collector) — 21", d: "Agent enriches with k8s metadata and routes by trace_id; the gateway tail-samples, queues to disk and fans out.", nodes: ["agent", "gateway"], edges: ["app-agent", "file-agent", "agent-gw", "gw-prom", "gw-loki", "gw-tempo"], node: "agent" },
    { t: "Stage 3 · Store by signal shape — 22", d: "Prometheus indexes every label, Loki only stream labels, Tempo only trace IDs. What becomes an index decides cost and queries.", nodes: ["gateway", "prom", "loki", "tempo"], edges: ["gw-prom", "gw-loki", "gw-tempo"], node: "prom" },
    { t: "Stage 4 · Correlate & visualize (Grafana) — 23", d: "Grafana queries all three stores and links them: exemplar → trace → logs, plus dashboards and alerts on the same data.", nodes: ["prom", "loki", "tempo", "grafana"], edges: ["prom-graf", "loki-graf", "tempo-graf"], node: "grafana" },
    { t: "Beyond the stages · Operate at scale — 24", d: "The pipeline is a production system: it has SLOs, a cost model, failure domains and owners.", nodes: Object.keys(NODES), node: "gateway", lesson: "0024-staff-observability-platform.html" }
  ];

  function el(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(e);
    return e;
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  var uid = 0;

  function build(root) {
    var id = "px" + (++uid);
    var links = root.getAttribute("data-links") !== "off";
    var state = { sig: "all", step: Math.min(STEPS.length, Math.max(1, +root.getAttribute("data-step") || 1)), node: null };
    state.node = STEPS[state.step - 1].node;

    root.innerHTML =
      '<div class="px-bar"><div class="px-sigs" role="radiogroup" aria-label="Signal filter">' +
      ["all", "metrics", "logs", "traces"].map(function (s) { return '<button type="button" role="radio" data-sig="' + s + '" class="px-sig px-sig--' + s + '">' + (s === "all" ? "All signals" : SIG[s]) + "</button>"; }).join("") +
      '</div><div class="px-step"><button type="button" data-prev aria-label="Previous step">‹ Prev</button><span data-count aria-live="polite"></span><button type="button" data-next aria-label="Next step">Next ›</button></div></div>' +
      '<div class="px-banner" aria-live="polite"><strong data-st></strong><span data-sd></span></div>' +
      '<div class="px-stage"></div>' +
      '<div class="px-insp" aria-live="polite"><p class="px-group" data-ig></p><h3 data-it></h3><div class="px-tags" data-is></div>' +
      '<dl><dt>Role</dt><dd data-ir></dd><dt>Protocol &amp; ingestion</dt><dd data-ip></dd><dt>Kubernetes details</dt><dd data-ik></dd><dt>When it fails</dt><dd data-if></dd></dl>' +
      '<div class="px-snip"><div class="px-snip-h"><span data-sl></span><span class="px-fmt" data-sf></span></div><pre><code data-sc></code></pre></div><p class="px-more" data-im></p></div>';

    var svg = el("svg", { viewBox: "0 0 932 360", role: "group", "aria-label": "Kubernetes telemetry pipeline: Spring Boot pod, node log file, Collector agent and gateway, Prometheus, Loki, Tempo and Grafana" }, root.querySelector(".px-stage"));
    var defs = el("defs", {}, svg);
    ["metrics", "logs", "traces"].forEach(function (s) {
      var m = el("marker", { id: id + "-a-" + s, markerWidth: 8, markerHeight: 8, refX: 6, refY: 3, orient: "auto" }, defs);
      el("path", { d: "M0,0 L6,3 L0,6 Z", "class": "px-arrow px-arrow--" + s }, m);
    });
    BOUNDS.forEach(function (b) {
      el("rect", { x: b.x, y: b.y, width: b.w, height: b.h, rx: 12, "class": "px-bound" }, svg);
      var t = el("text", { x: b.x + 10, y: b.y + 14, "class": "px-bound-l" }, svg); t.textContent = b.label;
    });

    var edgeEls = [], dots = [];
    EDGES.forEach(function (e) {
      e.sig.forEach(function (s, i) {
        var off = (i - (e.sig.length - 1) / 2) * 3;
        var p = el("path", { d: e.d, "class": "px-edge px-edge--" + s, transform: "translate(0," + off + ")", "marker-end": "url(#" + id + "-a-" + s + ")", "data-edge": e.id, "data-s": s }, svg);
        edgeEls.push(p);
        var dot = el("circle", { r: 3.6, "class": "px-dot px-dot--" + s, opacity: 0 }, svg);
        dots.push({ dot: dot, path: p, edge: e.id, s: s, phase: Math.random(), off: off });
      });
      if (e.pill) {
        var g = el("g", { "class": "px-pill", "data-edge": e.id }, svg);
        var w = e.pill.length * 5.6 + 12;
        el("rect", { x: e.px - w / 2, y: e.py - 8, width: w, height: 15, rx: 7.5 }, g);
        var tt = el("text", { x: e.px, y: e.py + 3, "text-anchor": "middle" }, g); tt.textContent = e.pill;
      }
    });

    var nodeEls = {};
    Object.keys(NODES).forEach(function (k) {
      var n = NODES[k];
      var g = el("g", { "class": "px-node", tabindex: 0, role: "button", "aria-label": n.label + " — " + n.sub, "data-node": k }, svg);
      el("rect", { x: n.x, y: n.y, width: n.w, height: n.h, rx: 10 }, g);
      var t1 = el("text", { x: n.x + n.w / 2, y: n.y + n.h / 2 - 4, "text-anchor": "middle", "class": "px-n-t" }, g); t1.textContent = n.label;
      var t2 = el("text", { x: n.x + n.w / 2, y: n.y + n.h / 2 + 12, "text-anchor": "middle", "class": "px-n-s" }, g); t2.textContent = n.sub;
      n.sig.forEach(function (s, i) { el("circle", { cx: n.x + 12 + i * 10, cy: n.y + 11, r: 3.5, "class": "px-dot--" + s }, g); });
      var pick = function () { state.node = k; render(); };
      g.addEventListener("click", pick);
      g.addEventListener("keydown", function (ev) { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); pick(); } });
      nodeEls[k] = g;
    });

    var $ = function (s) { return root.querySelector(s); };
    var sigBtns = Array.prototype.slice.call(root.querySelectorAll("[data-sig]"));
    sigBtns.forEach(function (b, i) {
      b.addEventListener("click", function () {
        state.sig = b.getAttribute("data-sig");
        var cur = NODES[state.node];
        if (state.sig !== "all" && cur.sig.indexOf(state.sig) < 0) state.node = { metrics: "prom", logs: "loki", traces: "tempo" }[state.sig];
        render();
      });
      b.addEventListener("keydown", function (ev) {
        var dir = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[ev.key];
        if (!dir) return;
        ev.preventDefault();
        var nx = sigBtns[(i + dir + sigBtns.length) % sigBtns.length]; nx.focus(); nx.click();
      });
    });
    function go(d) { state.step = (state.step - 1 + d + STEPS.length) % STEPS.length + 1; state.node = STEPS[state.step - 1].node; render(); }
    $("[data-prev]").addEventListener("click", function () { go(-1); });
    $("[data-next]").addEventListener("click", function () { go(1); });

    function sigOn(list) { return state.sig === "all" || list.indexOf(state.sig) >= 0; }
    function render() {
      var st = STEPS[state.step - 1];
      sigBtns.forEach(function (b) { var on = b.getAttribute("data-sig") === state.sig; b.setAttribute("aria-checked", String(on)); b.tabIndex = on ? 0 : -1; });
      $("[data-count]").textContent = state.step + " / " + STEPS.length;
      $("[data-st]").textContent = st.t;
      $("[data-sd]").textContent = st.d;
      Object.keys(nodeEls).forEach(function (k) {
        var g = nodeEls[k];
        g.classList.toggle("is-dim", !sigOn(NODES[k].sig) || st.nodes.indexOf(k) < 0);
        g.classList.toggle("is-sel", k === state.node);
        g.setAttribute("aria-pressed", String(k === state.node));
      });
      edgeEls.forEach(function (p) {
        var focus = !st.edges || st.edges.indexOf(p.getAttribute("data-edge")) >= 0;
        p.classList.toggle("is-dim", !sigOn([p.getAttribute("data-s")]) || !focus);
      });
      root.querySelectorAll(".px-pill").forEach(function (g) { g.classList.toggle("is-dim", !!st.edges && st.edges.indexOf(g.getAttribute("data-edge")) < 0); });
      var n = NODES[state.node];
      $("[data-ig]").textContent = n.group;
      $("[data-it]").textContent = n.label;
      $("[data-is]").innerHTML = n.sig.map(function (s) { return '<span class="px-tag px-tag--' + s + '">' + SIG[s] + "</span>"; }).join("");
      $("[data-ir]").textContent = n.role; $("[data-ip]").textContent = n.proto; $("[data-ik]").textContent = n.k8s; $("[data-if]").textContent = n.fail;
      $("[data-sl]").textContent = n.snipLabel; $("[data-sf]").textContent = n.snipFmt; $("[data-sc]").textContent = n.snip;
      var target = st.lesson && state.node === st.node ? st.lesson : n.lesson;
      $("[data-im]").innerHTML = links ? '<a href="' + esc(target) + '">Deep dive →</a>' : "";
    }
    render();

    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce || !edgeEls[0].getTotalLength) return;
    var last = performance.now();
    (function tick(now) {
      var dt = Math.min(0.05, (now - last) / 1000); last = now;
      dots.forEach(function (d) {
        if (d.path.classList.contains("is-dim")) { d.dot.setAttribute("opacity", 0); return; }
        d.phase = (d.phase + dt * 0.5) % 1;
        var len = d.path.getTotalLength(), pt = d.path.getPointAtLength(d.phase * len);
        d.dot.setAttribute("cx", pt.x.toFixed(1)); d.dot.setAttribute("cy", (pt.y + d.off).toFixed(1)); d.dot.setAttribute("opacity", 0.95);
      });
      requestAnimationFrame(tick);
    })(last);
  }

  function init() { document.querySelectorAll("[data-px]").forEach(build); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
