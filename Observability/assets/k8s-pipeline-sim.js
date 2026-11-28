/* ===========================================================================
   Kubernetes telemetry pipeline — interactive simulators (Lessons 17–24).
   Drop-in widgets; each renders itself into an empty container:

     <div class="sim" data-sim="architecture"></div>  click a component: role, protocol, what breaks
     <div class="sim" data-sim="stacks"></div>        agent vs OTel starter vs Spring Boot starter
     <div class="sim" data-sim="traceparent"></div>   W3C traceparent parser with validation rules
     <div class="sim" data-sim="propagation"></div>   drop the header at a hop → the trace splits
     <div class="sim" data-sim="collision"></div>     birthday-bound collision calculator
     <div class="sim" data-sim="logpath"></div>       where log lines are lost: stdout vs OTLP
     <div class="sim" data-sim="sampling"></div>      head vs tail sampling, routing, eviction
     <div class="sim" data-sim="lokistreams"></div>   label cardinality → upper bound on streams
     <div class="sim" data-sim="correlate"></div>     exemplar → trace → logs incident walk
     <div class="sim" data-sim="budget"></div>        daily volume per signal vs sampling
     <div class="sim" data-sim="selfmon"></div>       otelcol_* alert → meaning → action

   Pure logic is exposed as K8sSim (window.K8sSim, or module.exports in Node)
   so it can be tested without a browser. No dependencies; all in-memory.
   =========================================================================== */
(function (global) {
  "use strict";

  /* ======================================================= pure logic === */

  var HEX = /^[0-9a-f]+$/;

  // W3C Trace Context §3.2 / §4.3 parsing rules for the traceparent header.
  function parseTraceparent(raw) {
    var fail = function (reason) { return { valid: false, reason: reason }; };
    if (typeof raw !== "string") return fail("Header missing.");
    var s = raw.replace(/^[ \t]+|[ \t]+$/g, "");
    if (s.length < 2) return fail("Too short to contain a version.");
    var version = s.slice(0, 2);
    if (!HEX.test(version)) return fail("Version must be two lowercase hex characters.");
    if (version === "ff") return fail("Version ff is forbidden.");
    if (version === "00") {
      if (s.length !== 55) return fail("Version 00 must be exactly 55 characters (got " + s.length + ").");
    } else {
      if (s.length < 55) return fail("Unknown higher version and shorter than 55 characters: restart the trace.");
      if (s.length > 55 && s.charAt(55) !== "-") return fail("Higher version: character after trace-flags must be '-'.");
    }
    if (s.charAt(2) !== "-" || s.charAt(35) !== "-" || s.charAt(52) !== "-") return fail("Fields must be separated by '-' at fixed positions.");
    var traceId = s.slice(3, 35), parentId = s.slice(36, 52), flagsHex = s.slice(53, 55);
    if (!HEX.test(traceId)) return fail("trace-id must be 32 lowercase hex characters.");
    if (!HEX.test(parentId)) return fail("parent-id must be 16 lowercase hex characters.");
    if (!HEX.test(flagsHex)) return fail("trace-flags must be 2 lowercase hex characters.");
    if (/^0+$/.test(traceId)) return fail("trace-id of all zeros is invalid.");
    if (/^0+$/.test(parentId)) return fail("parent-id of all zeros is invalid.");
    var flags = parseInt(flagsHex, 16);
    return {
      valid: true, version: version, traceId: traceId, parentId: parentId, flags: flags,
      sampled: (flags & 1) === 1, random: (flags & 2) === 2
    };
  }

  // Probability that at least one pair among n uniformly random b-bit IDs collides.
  // 1 - exp(-n(n-1)/2 / 2^b), computed with expm1 so tiny values do not round to 0.
  function collisionProbability(n, bits) {
    if (n < 2) return 0;
    var pairs = n * (n - 1) / 2;
    return -Math.expm1(-pairs / Math.pow(2, bits));
  }

  // Call chain used by the propagation simulator.
  var HOPS = [
    { from: "frontend", to: "checkout", via: "HTTP (instrumented RestClient)" },
    { from: "checkout", to: "payment", via: "@Async executor → HTTP" },
    { from: "payment", to: "inventory", via: "Kafka message headers" }
  ];
  var TRACE_IDS = ["4bf92f3577b34da6a3ce929d0e0e4736", "a1c37de09f2b4458b06e3c2d9f71e5aa", "7f00d21b9c4e4f0e8d5a6c3b2e1f0a9d", "0e8c5b7a2d3f4e6a9b1c0d2e3f4a5b6c"];

  // dropped[i] === true means hop i loses the traceparent header.
  function buildTraces(dropped) {
    var services = [HOPS[0].from].concat(HOPS.map(function (h) { return h.to; }));
    var traces = [{ traceId: TRACE_IDS[0], services: [services[0]] }];
    for (var i = 0; i < HOPS.length; i++) {
      if (dropped && dropped[i]) traces.push({ traceId: TRACE_IDS[traces.length], services: [services[i + 1]] });
      else traces[traces.length - 1].services.push(services[i + 1]);
    }
    return traces;
  }

  /* Log path model. Ten log lines; at the moment of the failure:
       stdout path : 1–4 acknowledged by Loki, 5–6 read and held in the Collector
                     exporter queue (filelog offset already past 6), 7–10 written
                     to the node file but not yet read.
       otlp path   : 1–4 acknowledged, 5–6 in the Collector exporter queue,
                     7–10 in the app's in-memory SDK batch queue.                 */
  var LOG_EVENTS = {
    none: "No failure",
    oomkill: "App container OOMKilled",
    collector: "Collector pod restarts",
    rotation: "Log file rotated & deleted before it is read",
    node: "Node lost (VM terminated)"
  };
  function simulateLogPath(o) {
    var path = o.path, ev = o.event, out = [], i, notes = [];
    function set(a, b, st) { for (i = a; i <= b; i++) out[i] = st; }
    set(1, 10, "ok");
    var queueLost = function () {
      if (o.persistentQueue) notes.push("Lines 5–6 survive: the exporter queue was on disk (file_storage).");
      else { set(5, 6, "lost"); notes.push("Lines 5–6 lost: they were in the Collector's in-memory exporter queue."); }
    };
    if (ev === "oomkill") {
      if (path === "stdout") notes.push("Nothing lost: lines 7–10 were already in the node file, which outlives the container.");
      else { set(7, 10, "lost"); notes.push("Lines 7–10 lost: they were still in the SDK batch queue inside the killed JVM."); }
    } else if (ev === "collector") {
      queueLost();
      if (path === "stdout") {
        if (o.checkpoints) notes.push("Lines 7–10 delivered: file_storage kept the read offset, so filelog resumes after line 6.");
        else if (o.startAt === "beginning") { set(1, 4, "dup"); if (!o.persistentQueue) set(5, 6, "dup"); notes.push("No checkpoint + start_at: beginning → the file is re-read from the top: duplicates."); }
        else { set(7, 10, "lost"); notes.push("No checkpoint + start_at: end → filelog starts at the current end of file: lines 7–10 skipped."); }
      } else notes.push("Lines 7–10 delivered: the SDK retried while the Collector was down (bounded queue, short outage).");
    } else if (ev === "rotation") {
      if (path === "stdout") { set(7, 8, "lost"); notes.push("Lines 7–8 lost: their file was rotated and deleted before filelog read it (Collector lagging)."); }
      else notes.push("Rotation does not affect OTLP export: the log never went through the node file.");
    } else if (ev === "node") {
      set(5, 10, "lost");
      notes.push(path === "stdout" ? "Lines 5–10 lost: the node disk (log files, checkpoints, hostPath queue) is gone." : "Lines 5–10 lost: the JVM and the node-local Collector died together.");
    } else notes.push("Everything flows; durability only matters when something fails.");
    out.shift();
    return { lines: out, notes: notes };
  }

  // Deterministic pseudo-random generator for reproducible demos (mulberry32).
  function rng(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function makeTraces(count, seed) {
    var r = rng(seed || 7), list = [];
    for (var i = 0; i < count; i++) {
      var error = r() < 0.03, slow = r() < 0.05;
      list.push({ id: i, error: error, durationMs: slow ? 1500 + Math.round(r() * 2500) : 40 + Math.round(r() * 400), spans: 4 + Math.floor(r() * 8), randomness: r() });
    }
    return list;
  }

  /* opts: { mode: "head"|"tail", rate: 0..1, keepErrors, keepSlow, slowMs,
             routeByTrace: bool, gateways: k }                                */
  function sampleTraces(traces, opts) {
    var res = { kept: 0, keptErrors: 0, errors: 0, keptSlow: 0, slow: 0, fragmented: 0, spansStored: 0 };
    traces.forEach(function (t) {
      var isSlow = t.durationMs >= opts.slowMs;
      if (t.error) res.errors++;
      if (isSlow) res.slow++;
      var base = t.randomness < opts.rate, keep;
      if (opts.mode === "head") keep = base;
      else keep = base || (opts.keepErrors && t.error) || (opts.keepSlow && isSlow);
      if (!keep) return;
      if (opts.mode === "tail" && !opts.routeByTrace && opts.gateways > 1 && !base) {
        // Without trace-ID routing each replica sees ~1/k of the spans; only the
        // replica holding the error span (or seeing the full duration) keeps its part.
        res.fragmented++;
        res.spansStored += Math.max(1, Math.round(t.spans / opts.gateways));
      } else res.spansStored += t.spans;
      res.kept++;
      if (t.error) res.keptErrors++;
      if (isSlow) res.keptSlow++;
    });
    return res;
  }

  // Steady-state traces held by tail sampling ≈ rate × decision_wait. When that
  // exceeds num_traces, the oldest are evicted before a decision is made.
  function tailEviction(tracesPerSec, decisionWaitS, numTraces) {
    var inFlight = tracesPerSec * decisionWaitS;
    return { inFlight: inFlight, evictedFraction: inFlight <= numTraces ? 0 : 1 - numTraces / inFlight };
  }

  // Upper bound on Loki streams: product of label cardinalities.
  function lokiStreamUpperBound(labels) {
    return labels.reduce(function (acc, l) { return acc * Math.max(1, l.values); }, 1);
  }

  // Daily telemetry volume. Traces scale with traffic × sampling; logs with
  // traffic; metric series with pods, not traffic. All bytes are uncompressed.
  function telemetryBudget(o) {
    var reqPerDay = o.rps * 86400;
    var keep = (o.headPct / 100) * (o.tailPct / 100);
    var spans = reqPerDay * o.spansPerReq * keep;
    var logLines = reqPerDay * o.logLinesPerReq;
    return {
      reqPerDay: reqPerDay,
      keptFraction: keep,
      spansPerDay: spans,
      traceGBPerDay: spans * o.spanBytes / 1e9,
      logGBPerDay: logLines * o.logBytes / 1e9,
      activeSeries: o.pods * o.seriesPerPod
    };
  }

  var K8sSim = {
    parseTraceparent: parseTraceparent, collisionProbability: collisionProbability,
    buildTraces: buildTraces, HOPS: HOPS, simulateLogPath: simulateLogPath, LOG_EVENTS: LOG_EVENTS,
    makeTraces: makeTraces, sampleTraces: sampleTraces, tailEviction: tailEviction,
    lokiStreamUpperBound: lokiStreamUpperBound, telemetryBudget: telemetryBudget
  };
  if (typeof module !== "undefined" && module.exports) module.exports = K8sSim;
  global.K8sSim = K8sSim;
  if (typeof document === "undefined") return;

  /* ============================================================ widgets === */

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function q(root) { return function (s) { return root.querySelector(s); }; }
  function fmtP(p) {
    if (p === 0) return "0";
    if (p >= 0.001) return (p * 100).toPrecision(3) + "%";
    return p.toExponential(2) + " (≈ 1 in " + Math.round(1 / p).toLocaleString("en") + ")";
  }

  /* ----------------------------------------------------- architecture */
  var COMPONENTS = [
    { id: "app", tier: "Inside the pod", name: "Spring Boot app", role: "Produces telemetry: HTTP/DB/messaging spans, JVM and request metrics, log lines carrying trace_id.", proto: "OTLP out (agent default http/protobuf :4318); logs to stdout", breaks: "Nothing to observe. Uninstrumented code paths create blind spots, not errors." },
    { id: "agent", tier: "Inside the pod", name: "OTel Java agent / starter", role: "Instruments libraries without code changes (agent: bytecode at class-load) and runs the OTel SDK: context, sampler, batch processors, exporter.", proto: "OTLP http/protobuf to OTEL_EXPORTER_OTLP_ENDPOINT", breaks: "No spans across library calls; no trace_id in MDC; no context propagation between services." },
    { id: "stdout", tier: "On the node", name: "stdout → node log file", role: "The container runtime writes each stdout line to /var/log/pods/…; kubelet rotates the files.", proto: "CRI log format on local disk", breaks: "kubectl logs and filelog collection have nothing to read; rotation can delete unread lines." },
    { id: "daemonset", tier: "On the node", name: "Collector agent (DaemonSet)", role: "One per node: receives OTLP from local pods, tails log files, adds k8s.* metadata while it still sees the pod IP.", proto: "OTLP in :4317/:4318; filelog; OTLP out", breaks: "Pods export to nowhere (SDK queues fill and drop); no k8s.pod.name / namespace on data." },
    { id: "gateway", tier: "Cluster-wide", name: "Collector gateway (Deployment)", role: "Central processing: tail sampling, credentials, fan-out to backends, retries and disk queues.", proto: "OTLP in; OTLP/HTTP out to each backend", breaks: "No trace-wide decisions; every agent needs backend credentials and retry policy." },
    { id: "prom", tier: "Storage", name: "Prometheus", role: "Time-series database for metrics; stores exemplars that point to trace IDs.", proto: "OTLP receiver /api/v1/otlp/v1/metrics, or scrape", breaks: "No dashboards, SLOs or alerts; no exemplar jump into traces." },
    { id: "loki", tier: "Storage", name: "Loki", role: "Log store that indexes only a few labels; the rest (incl. trace_id) is structured metadata or line content.", proto: "Native OTLP at /otlp (Loki 3.x)", breaks: "No central logs once pods are gone; no trace → logs jump." },
    { id: "tempo", tier: "Storage", name: "Tempo", role: "Trace store keyed by trace ID; TraceQL queries over span attributes.", proto: "OTLP gRPC :4317 / HTTP :4318", breaks: "Waterfalls disappear; exemplars and log trace_ids lead to 'trace not found'." },
    { id: "grafana", tier: "Query", name: "Grafana", role: "Queries all three stores and turns shared IDs into clickable links (exemplars → Tempo, Tempo → Loki).", proto: "PromQL · LogQL · TraceQL over HTTP", breaks: "Data is still stored but humans must copy IDs between tools by hand." }
  ];
  function architecture(root) {
    var tiers = [];
    COMPONENTS.forEach(function (c) { if (tiers.indexOf(c.tier) < 0) tiers.push(c.tier); });
    root.innerHTML = '<p class="sim-title">Explorer · the nine boxes</p>' +
      '<p class="sim-intro">Click a component. Read what it does, how data reaches it, and &mdash; the important part &mdash; what breaks if you remove it.</p>' +
      tiers.map(function (t) {
        return '<p class="sim-tier">' + esc(t) + '</p><div class="sim-cards">' + COMPONENTS.filter(function (c) { return c.tier === t; }).map(function (c) {
          return '<button type="button" aria-pressed="false" data-id="' + c.id + '">' + esc(c.name) + "</button>";
        }).join("") + "</div>";
      }).join("") + '<div class="sim-panel" style="margin-top:.8rem" aria-live="polite" data-out></div>';
    var out = q(root)("[data-out]");
    function show(id) {
      var c = COMPONENTS.filter(function (x) { return x.id === id; })[0];
      root.querySelectorAll("[data-id]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-id") === id)); });
      out.innerHTML = "<h4>" + esc(c.name) + '</h4><dl class="sim-fields"><dt>Role</dt><dd>' + esc(c.role) + "</dd><dt>Protocol</dt><dd>" + esc(c.proto) + '</dd><dt>Remove it</dt><dd><span class="sim-badge bad">breaks</span> ' + esc(c.breaks) + "</dd></dl>";
    }
    root.querySelectorAll("[data-id]").forEach(function (b) { b.addEventListener("click", function () { show(b.getAttribute("data-id")); }); });
    show("agent");
  }

  /* ----------------------------------------------------------- stacks */
  var STACKS = {
    agent: { name: "OTel Java agent", how: "-javaagent:opentelemetry-javaagent.jar rewrites bytecode as classes load.", api: "OpenTelemetry API; zero code changes", mdc: "trace_id, span_id, trace_flags", logs: "Captures Logback/Log4j records and exports them over OTLP by default (OTEL_LOGS_EXPORTER=otlp).", cost: "Startup time and memory for instrumentation; broadest library coverage; version-pinned to the agent." },
    otelstarter: { name: "OTel Spring Boot starter", how: "io.opentelemetry.instrumentation:opentelemetry-spring-boot-starter wires library instrumentation through Spring auto-configuration.", api: "OpenTelemetry API; configured with otel.* properties", mdc: "trace_id, span_id, trace_flags", logs: "Logback/Log4j appender instrumentation can export logs over OTLP.", cost: "No agent, works with native images; covers fewer libraries than the agent." },
    bootstarter: { name: "Spring Boot starter-opentelemetry", how: "org.springframework.boot:spring-boot-starter-opentelemetry: Micrometer Observation bridged to the OTel SDK.", api: "Micrometer Observation / Tracing; management.* properties", mdc: "traceId, spanId (Micrometer names, customisable)", logs: "Correlation IDs in the log pattern; OTLP log export via Spring's OpenTelemetry appender support.", cost: "Spring-native and lightweight; instruments what Spring and Micrometer observe. Spring Boot samples 10% of traces by default." }
  };
  function stacks(root) {
    root.innerHTML = '<p class="sim-title">Compare · three ways to instrument Spring Boot</p>' +
      '<p class="sim-intro">Pick one. Then try picking two &mdash; the simulator shows what happens when stacks are combined.</p>' +
      '<div class="sim-btns">' + Object.keys(STACKS).map(function (k) {
        return '<label class="sim-toggle"><input type="checkbox" data-k="' + k + '"' + (k === "agent" ? " checked" : "") + "> " + esc(STACKS[k].name) + "</label>";
      }).join("") + '</div><div data-out aria-live="polite"></div>';
    function render() {
      var on = Array.prototype.filter.call(root.querySelectorAll("[data-k]"), function (c) { return c.checked; }).map(function (c) { return c.getAttribute("data-k"); });
      var o = q(root)("[data-out]");
      if (!on.length) { o.innerHTML = '<div class="sim-state">No instrumentation: no spans, no trace_id in logs.</div>'; return; }
      if (on.length > 1) {
        o.innerHTML = '<div class="sim-panel"><h4><span class="sim-badge bad">Don\u2019t combine</span></h4><div class="sim-state">' +
          "Two instrumentations wrap the same HTTP server and client calls.\n→ duplicate or nested SERVER spans, double-counted request metrics,\n→ two context managers that may disagree about the current span,\n→ two MDC key styles (trace_id vs traceId) in the same log line.\nChoose exactly one stack per service.</div></div>";
        return;
      }
      var s = STACKS[on[0]];
      o.innerHTML = '<div class="sim-panel"><h4>' + esc(s.name) + '</h4><dl class="sim-fields"><dt>Mechanism</dt><dd>' + esc(s.how) + "</dd><dt>API</dt><dd>" + esc(s.api) + "</dd><dt>MDC keys</dt><dd>" + esc(s.mdc) + "</dd><dt>Logs</dt><dd>" + esc(s.logs) + "</dd><dt>Trade-off</dt><dd>" + esc(s.cost) + "</dd></dl></div>";
    }
    root.querySelectorAll("input").forEach(function (i) { i.addEventListener("change", render); });
    render();
  }

  /* ------------------------------------------------------ traceparent */
  var TP_EXAMPLES = [
    ["Valid, sampled", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"],
    ["Valid, not sampled", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00"],
    ["Uppercase hex", "00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01"],
    ["All-zero trace-id", "00-00000000000000000000000000000000-00f067aa0ba902b7-01"],
    ["Version ff", "ff-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"],
    ["Future version + extra field", "01-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-03-what-the-future-holds"]
  ];
  function traceparent(root) {
    root.innerHTML = '<p class="sim-title">Parser · W3C traceparent</p>' +
      '<p class="sim-intro">Edit the header or load an example. A receiver that cannot parse it must ignore it and start a <em>new</em> trace &mdash; which is exactly how a trace silently breaks.</p>' +
      '<label class="sim-mono" for="tp-in">traceparent:</label><input type="text" id="tp-in" data-in spellcheck="false" autocomplete="off">' +
      '<div class="sim-btns">' + TP_EXAMPLES.map(function (e, i) { return '<button type="button" data-ex="' + i + '">' + esc(e[0]) + "</button>"; }).join("") + "</div>" +
      '<div class="sim-panel" aria-live="polite" data-out></div>';
    var input = q(root)("[data-in]"), out = q(root)("[data-out]");
    function render() {
      var r = parseTraceparent(input.value);
      if (!r.valid) { out.innerHTML = '<h4><span class="sim-badge bad">Ignored</span></h4><div class="sim-state">' + esc(r.reason) + "\n→ The service starts a new trace (new trace-id). tracestate is not parsed either.</div>"; return; }
      out.innerHTML = '<h4><span class="sim-badge good">Accepted</span> version ' + r.version + '</h4><dl class="sim-fields">' +
        "<dt>trace-id</dt><dd>" + r.traceId + " <small>(16 bytes — shared by every span of the request)</small></dd>" +
        "<dt>parent-id</dt><dd>" + r.parentId + " <small>(8 bytes — the caller's span; becomes this span's parent)</small></dd>" +
        "<dt>trace-flags</dt><dd>0x" + ("0" + r.flags.toString(16)).slice(-2) + " = " + ("0000000" + r.flags.toString(2)).slice(-8) + "b</dd>" +
        "<dt>sampled</dt><dd>" + (r.sampled ? "yes — caller recorded its span; a parent-based sampler records this one too" : "no — a parent-based sampler will not record this span") + "</dd>" +
        "<dt>random</dt><dd>" + (r.random ? "set — trace-id is random (Trace Context Level 2)" : "not set") + "</dd></dl>";
    }
    input.value = TP_EXAMPLES[0][1];
    input.addEventListener("input", render);
    root.querySelectorAll("[data-ex]").forEach(function (b) { b.addEventListener("click", function () { input.value = TP_EXAMPLES[+b.getAttribute("data-ex")][1]; render(); }); });
    render();
  }

  /* ------------------------------------------------------ propagation */
  function propagation(root) {
    root.innerHTML = '<p class="sim-title">Simulator · break the chain</p>' +
      '<p class="sim-intro">A checkout request crosses three hops. Tick a hop to make it lose the <code>traceparent</code> header (an uninstrumented client, an executor without context propagation, a message producer that drops headers). Watch one trace become several.</p>' +
      HOPS.map(function (h, i) { return '<label class="sim-toggle"><input type="checkbox" data-hop="' + i + '"> ' + esc(h.from + " → " + h.to) + " <small>(" + esc(h.via) + ")</small></label>"; }).join("<br>") +
      '<div class="sim-panel" style="margin-top:.7rem" aria-live="polite" data-out></div>';
    function render() {
      var d = Array.prototype.map.call(root.querySelectorAll("[data-hop]"), function (c) { return c.checked; });
      var traces = buildTraces(d);
      q(root)("[data-out]").innerHTML = "<h4>" + (traces.length === 1 ? '<span class="sim-badge good">1 trace</span> end-to-end' : '<span class="sim-badge bad">' + traces.length + " traces</span> — the request is fragmented") + "</h4>" +
        traces.map(function (t) { return '<div class="sim-state">trace_id ' + t.traceId.slice(0, 12) + "…  " + t.services.join(" → ") + "</div>"; }).join("") +
        (traces.length > 1 ? '<p style="margin:.4rem 0 0">Searching Tempo for the frontend trace now shows only part of the request; the downstream spans live under unrelated IDs, and their logs carry those IDs too.</p>' : "");
    }
    root.querySelectorAll("input").forEach(function (i) { i.addEventListener("change", render); });
    render();
  }

  /* -------------------------------------------------------- collision */
  function collision(root) {
    root.innerHTML = '<p class="sim-title">Calculator · how unique is a random ID?</p>' +
      '<p class="sim-intro">IDs are random, not coordinated. The birthday bound gives the chance that <em>any</em> two of <em>n</em> IDs collide.</p>' +
      '<div class="sim-btns">n = <input type="number" min="2" value="10000" data-n aria-label="Number of IDs"> ' +
      '<select data-b aria-label="ID size"><option value="64">64-bit span IDs (within one trace)</option><option value="128">128-bit trace IDs (whole system)</option></select></div>' +
      '<div class="sim-panel" aria-live="polite"><div class="sim-big" data-p></div><div class="sim-state" data-f></div></div>';
    function render() {
      var n = Math.max(2, +q(root)("[data-n]").value || 2), b = +q(root)("[data-b]").value;
      q(root)("[data-p]").textContent = fmtP(collisionProbability(n, b));
      q(root)("[data-f]").textContent = "P = 1 − exp(−n(n−1)/2 ÷ 2^" + b + ")\nn(n−1)/2 = " + (n * (n - 1) / 2).toLocaleString("en") + " pairs";
    }
    root.querySelectorAll("input,select").forEach(function (i) { i.addEventListener("input", render); });
    render();
  }

  /* ---------------------------------------------------------- logpath */
  function logpath(root) {
    root.innerHTML = '<p class="sim-title">Simulator · where do log lines get lost?</p>' +
      '<p class="sim-intro">Ten lines are in flight: 1&ndash;4 already acknowledged by Loki, 5&ndash;6 in the Collector&rsquo;s exporter queue, 7&ndash;10 not yet shipped (in the node file for stdout, in the JVM&rsquo;s SDK queue for OTLP). Choose a path and a failure.</p>' +
      '<div class="sim-grid"><div class="sim-panel"><h4>Path</h4>' +
      '<label class="sim-toggle"><input type="radio" name="lp-path" value="stdout" checked> stdout → file → filelog</label><br>' +
      '<label class="sim-toggle"><input type="radio" name="lp-path" value="otlp"> OTLP direct from the SDK</label>' +
      '<h4 style="margin-top:.6rem">Failure</h4><select data-ev aria-label="Failure">' + Object.keys(LOG_EVENTS).map(function (k) { return '<option value="' + k + '">' + esc(LOG_EVENTS[k]) + "</option>"; }).join("") + "</select></div>" +
      '<div class="sim-panel"><h4>Collector settings</h4>' +
      '<label class="sim-toggle"><input type="checkbox" data-cp> filelog <code>storage: file_storage</code></label><br>' +
      '<label class="sim-toggle">start_at <select data-sa><option>end</option><option>beginning</option></select></label><br>' +
      '<label class="sim-toggle"><input type="checkbox" data-pq> exporter <code>sending_queue.storage</code></label></div></div>' +
      '<div class="sim-panel" style="margin-top:.7rem" aria-live="polite"><h4>Outcome in Loki</h4><div class="sim-lines" data-lines></div><div class="sim-state" data-notes></div></div>';
    function render() {
      var r = simulateLogPath({
        path: root.querySelector("input[name=lp-path]:checked").value, event: q(root)("[data-ev]").value,
        checkpoints: q(root)("[data-cp]").checked, startAt: q(root)("[data-sa]").value, persistentQueue: q(root)("[data-pq]").checked
      });
      q(root)("[data-lines]").innerHTML = r.lines.map(function (s, i) { return '<span class="' + s + '" title="' + s + '">L' + (i + 1) + (s === "dup" ? "×2" : "") + "</span>"; }).join("");
      q(root)("[data-notes]").textContent = r.notes.join("\n");
    }
    root.querySelectorAll("input,select").forEach(function (i) { i.addEventListener("change", render); });
    render();
  }

  /* --------------------------------------------------------- sampling */
  function sampling(root) {
    var traces = makeTraces(2000, 11);
    root.innerHTML = '<p class="sim-title">Simulator · head vs tail sampling</p>' +
      '<p class="sim-intro">2,000 synthetic checkout traces: about 3% fail and 5% are slow. Head sampling decides at the first span, before the outcome is known. Tail sampling waits for the whole trace.</p>' +
      '<div class="sim-grid"><div class="sim-panel"><h4>Policy</h4>' +
      '<label class="sim-toggle"><input type="radio" name="sm-mode" value="head" checked> Head (ratio at root)</label> <label class="sim-toggle"><input type="radio" name="sm-mode" value="tail"> Tail (gateway)</label>' +
      '<label>Baseline rate <span data-rl></span><input type="range" min="0" max="100" value="10" data-rate></label>' +
      '<label class="sim-toggle"><input type="checkbox" data-ke checked> keep errors</label><label class="sim-toggle"><input type="checkbox" data-ks checked> keep &ge;1500&nbsp;ms</label><br>' +
      '<label class="sim-toggle"><input type="checkbox" data-rt checked> agents route by trace_id</label> gateways <input type="number" min="1" max="10" value="3" data-gw aria-label="Gateway replicas"></div>' +
      '<div class="sim-panel" aria-live="polite"><h4>Result</h4><table class="sim-table" data-res></table></div></div>' +
      '<div class="sim-panel" style="margin-top:.7rem"><h4>Tail-sampling memory: <code>num_traces</code> vs arrivals</h4>' +
      '<div class="sim-btns">traces/s <input type="number" min="1" value="2000" data-tps aria-label="Traces per second"> decision_wait s <input type="number" min="1" value="30" data-dw aria-label="Decision wait seconds"> num_traces <input type="number" min="1" value="50000" data-nt aria-label="num_traces"></div><div class="sim-state" aria-live="polite" data-ev></div></div>';
    function render() {
      var mode = root.querySelector("input[name=sm-mode]:checked").value, rate = +q(root)("[data-rate]").value / 100;
      q(root)("[data-rl]").textContent = Math.round(rate * 100) + "%";
      var tail = mode === "tail";
      ["[data-ke]", "[data-ks]", "[data-rt]", "[data-gw]"].forEach(function (s) { q(root)(s).disabled = !tail; });
      var r = sampleTraces(traces, { mode: mode, rate: rate, keepErrors: q(root)("[data-ke]").checked, keepSlow: q(root)("[data-ks]").checked, slowMs: 1500, routeByTrace: q(root)("[data-rt]").checked, gateways: +q(root)("[data-gw]").value || 1 });
      q(root)("[data-res]").innerHTML =
        "<tr><th>Traces kept</th><td>" + r.kept + " / " + traces.length + "</td></tr>" +
        "<tr><th>Error traces kept</th><td>" + r.keptErrors + " / " + r.errors + "</td></tr>" +
        "<tr><th>Slow traces kept</th><td>" + r.keptSlow + " / " + r.slow + "</td></tr>" +
        "<tr><th>Spans stored</th><td>" + r.spansStored.toLocaleString("en") + "</td></tr>" +
        "<tr><th>Fragmented</th><td>" + (r.fragmented ? '<span class="sim-badge bad">' + r.fragmented + "</span> kept with only part of their spans" : '<span class="sim-badge good">0</span>') + "</td></tr>";
      var e = tailEviction(+q(root)("[data-tps]").value, +q(root)("[data-dw]").value, +q(root)("[data-nt]").value);
      q(root)("[data-ev]").textContent = "Traces waiting for a decision ≈ " + Math.round(e.inFlight).toLocaleString("en") + "\n" +
        (e.evictedFraction ? "≈ " + Math.round(e.evictedFraction * 100) + "% evicted before decision_wait elapses → dropped regardless of policy." : "Fits in num_traces: no early eviction.");
    }
    root.querySelectorAll("input").forEach(function (i) { i.addEventListener("input", render); i.addEventListener("change", render); });
    render();
  }

  /* ------------------------------------------------------ lokistreams */
  var LOKI_LABELS = [
    { name: "service_name", values: 40, on: true, ok: true },
    { name: "k8s_namespace_name", values: 8, on: true, ok: true },
    { name: "deployment_environment", values: 3, on: true, ok: true },
    { name: "level", values: 5, on: false, ok: true },
    { name: "k8s_pod_name", values: 400, on: false, ok: false },
    { name: "http_route", values: 120, on: false, ok: false },
    { name: "trace_id", values: 1e9, on: false, ok: false }
  ];
  function lokistreams(root) {
    root.innerHTML = '<p class="sim-title">Calculator · Loki streams</p>' +
      '<p class="sim-intro">Every unique combination of index labels is a separate stream with its own chunks. Tick labels to index. The product is an <em>upper bound</em>; real streams are the combinations that actually occur.</p>' +
      LOKI_LABELS.map(function (l, i) { return '<label class="sim-toggle"><input type="checkbox" data-l="' + i + '"' + (l.on ? " checked" : "") + "> <code>" + l.name + "</code> <small>(~" + l.values.toLocaleString("en") + ")</small></label>"; }).join("<br>") +
      '<div class="sim-panel" style="margin-top:.7rem" aria-live="polite"><div class="sim-big" data-n></div><div class="sim-state" data-m></div></div>';
    function render() {
      var chosen = LOKI_LABELS.filter(function (l, i) { return root.querySelector('[data-l="' + i + '"]').checked; });
      var n = lokiStreamUpperBound(chosen), bad = chosen.filter(function (l) { return !l.ok; });
      q(root)("[data-n]").textContent = "≤ " + (n >= 1e9 ? n.toExponential(1) : n.toLocaleString("en")) + " streams";
      q(root)("[data-m]").textContent = bad.length ?
        "Avoid as labels: " + bad.map(function (l) { return l.name; }).join(", ") + ".\nKeep them as structured metadata and filter after the stream selector:\n{service_name=\"checkout\"} | trace_id=\"4bf92f…\"" :
        "Bounded, low-cardinality labels. Select a stream, then filter structured metadata.";
    }
    root.querySelectorAll("input").forEach(function (i) { i.addEventListener("change", render); });
    render();
  }

  /* -------------------------------------------------------- correlate */
  var EXEMPLARS = [
    { id: "4bf92f3577b34da6a3ce929d0e0e4736", ms: 2340, sampled: true },
    { id: "9a3e1c7b55d04e21b8f6a2c4d0e9f713", ms: 1980, sampled: false }
  ];
  var SPANS = [
    { name: "POST /api/checkout", svc: "checkout", start: 0, dur: 2340 },
    { name: "SELECT orders", svc: "checkout", start: 20, dur: 60 },
    { name: "POST /payments", svc: "payment", start: 90, dur: 2200, err: true },
    { name: "HTTP POST psp.example", svc: "payment", start: 110, dur: 2150, err: true }
  ];
  var LOGS = [
    { t: "10:42:07.112", svc: "checkout", lvl: "INFO", msg: "Checkout started cart=8812" },
    { t: "10:42:07.205", svc: "payment", lvl: "WARN", msg: "PSP call slow, retrying (attempt 2)" },
    { t: "10:42:09.391", svc: "payment", lvl: "ERROR", msg: "PSP timeout after 2000 ms" },
    { t: "10:42:09.450", svc: "checkout", lvl: "ERROR", msg: "Payment failed, returning 502" }
  ];
  function correlate(root) {
    root.innerHTML = '<p class="sim-title">Walkthrough · from a latency spike to the log line</p>' +
      '<p class="sim-intro">The p99 panel for <code>http_server_request_duration_seconds</code> spikes. Two exemplar dots sit on the spike. Click one.</p>' +
      '<div class="sim-btns">' + EXEMPLARS.map(function (e, i) { return '<button type="button" data-x="' + i + '">◆ exemplar ' + e.ms + " ms · trace " + e.id.slice(0, 8) + "…</button>"; }).join("") + "</div>" +
      '<div class="sim-grid"><div class="sim-panel" aria-live="polite"><h4>Tempo</h4><div data-tr>Pick an exemplar.</div></div>' +
      '<div class="sim-panel" aria-live="polite"><h4>Loki</h4><div data-lg>—</div></div></div>';
    function show(i) {
      var e = EXEMPLARS[i], tr = q(root)("[data-tr]"), lg = q(root)("[data-lg]");
      if (!e.sampled) {
        tr.innerHTML = '<span class="sim-badge bad">Trace not found</span><div class="sim-state">trace_id ' + e.id + "\nThe metric recorded this request, but the tail sampler dropped its trace.\nExemplars are attached before sampling decisions downstream.</div>";
        lg.innerHTML = '<div class="sim-state">{service_name="checkout"} | trace_id="' + e.id.slice(0, 8) + '…"\n→ logs still exist: log export is independent of trace sampling.</div>';
        return;
      }
      tr.innerHTML = '<div class="sim-wf">' + SPANS.map(function (s) {
        return '<div class="row"><span>' + esc(s.svc + " · " + s.name) + '</span><div class="track"><div class="bar' + (s.err ? " err" : "") + '" style="left:' + (s.start / 23.4) + "%;width:" + (s.dur / 23.4) + '%"></div></div></div>';
      }).join("") + '</div><button type="button" class="primary" data-logs>Logs for this trace →</button>';
      lg.innerHTML = "—";
      q(root)("[data-logs]").addEventListener("click", function () {
        lg.innerHTML = '<div class="sim-state">{k8s_namespace_name="shop"} | trace_id="' + e.id + '"</div>' +
          LOGS.map(function (l) { return '<div class="sim-state">' + l.t + " " + l.lvl + " [" + l.svc + "] " + esc(l.msg) + "</div>"; }).join("");
      });
    }
    root.querySelectorAll("[data-x]").forEach(function (b) { b.addEventListener("click", function () { show(+b.getAttribute("data-x")); }); });
  }

  /* ----------------------------------------------------------- budget */
  var BUDGET_INPUTS = [
    { k: "rps", label: "Requests / s (all services)", v: 2000, min: 10, max: 50000, step: 10 },
    { k: "spansPerReq", label: "Spans per request", v: 12, min: 1, max: 100, step: 1 },
    { k: "spanBytes", label: "Bytes per span", v: 700, min: 200, max: 4000, step: 50 },
    { k: "headPct", label: "Head sampling %", v: 100, min: 1, max: 100, step: 1 },
    { k: "tailPct", label: "Tail keep % (of head-sampled)", v: 15, min: 1, max: 100, step: 1 },
    { k: "logLinesPerReq", label: "Log lines per request", v: 6, min: 0, max: 50, step: 1 },
    { k: "logBytes", label: "Bytes per log line", v: 400, min: 100, max: 4000, step: 50 },
    { k: "pods", label: "Pods", v: 300, min: 10, max: 5000, step: 10 },
    { k: "seriesPerPod", label: "Active series per pod", v: 1500, min: 100, max: 20000, step: 100 }
  ];
  function budget(root) {
    root.innerHTML = '<p class="sim-title">Calculator · daily telemetry volume</p>' +
      '<p class="sim-intro">Move the sliders and watch which signal dominates. Traces scale with traffic &times; sampling, logs with traffic, metric series with <em>pods</em>. Uncompressed bytes; backends typically compress several-fold.</p>' +
      BUDGET_INPUTS.map(function (b) {
        return '<label class="sim-range"><span>' + b.label + '</span><input type="range" data-b="' + b.k + '" min="' + b.min + '" max="' + b.max + '" step="' + b.step + '" value="' + b.v + '"><output data-o="' + b.k + '"></output></label>';
      }).join("") +
      '<div class="sim-grid sim-results">' +
      '<div class="sim-panel" aria-live="polite"><h4>Traces</h4><div class="sim-big" data-t></div><div class="sim-state" data-ts></div></div>' +
      '<div class="sim-panel" aria-live="polite"><h4>Logs</h4><div class="sim-big" data-l></div><div class="sim-state" data-ls></div></div>' +
      '<div class="sim-panel" aria-live="polite"><h4>Metrics</h4><div class="sim-big" data-m></div><div class="sim-state" data-ms></div></div></div>' +
      '<div class="sim-state sim-results" data-v></div>';
    function val(k) { return +root.querySelector('[data-b="' + k + '"]').value; }
    function render() {
      var o = {};
      BUDGET_INPUTS.forEach(function (b) { o[b.k] = val(b.k); q(root)('[data-o="' + b.k + '"]').textContent = o[b.k].toLocaleString("en"); });
      var r = telemetryBudget(o);
      q(root)("[data-t]").textContent = r.traceGBPerDay.toFixed(1) + " GB/day";
      q(root)("[data-ts]").textContent = Math.round(r.spansPerDay).toLocaleString("en") + " spans/day kept\n(" + (r.keptFraction * 100).toFixed(1) + "% of traces)";
      q(root)("[data-l]").textContent = r.logGBPerDay.toFixed(1) + " GB/day";
      q(root)("[data-ls]").textContent = "not reduced by trace sampling";
      q(root)("[data-m]").textContent = r.activeSeries.toLocaleString("en") + " series";
      q(root)("[data-ms]").textContent = "independent of traffic;\ngrows with pods and labels";
      var unsampled = telemetryBudget(Object.assign({}, o, { headPct: 100, tailPct: 100 }));
      q(root)("[data-v]").textContent = "Without sampling, traces would be " + unsampled.traceGBPerDay.toFixed(1) + " GB/day. " +
        (r.logGBPerDay > r.traceGBPerDay ? "Logs now dominate: sampling traces further saves little; reduce log volume (levels, per-request lines)." : "Traces dominate: sampling is your main lever.");
    }
    root.querySelectorAll("input").forEach(function (i) { i.addEventListener("input", render); });
    render();
  }

  /* ---------------------------------------------------------- selfmon */
  var SYMPTOMS = [
    { s: "Exporter queue near capacity", q: "otelcol_exporter_queue_size / otelcol_exporter_queue_capacity > 0.8", cause: "The backend is slower than inbound traffic, or unreachable. The queue absorbs it for now.", fix: "Check send_failed and backend latency; scale the backend or gateway; consider a persistent (file_storage) queue for restarts.", sev: "warn" },
    { s: "enqueue_failed is increasing", q: "rate(otelcol_exporter_enqueue_failed_spans[5m]) > 0", cause: "The queue is full; new data is being DROPPED at the gateway.", fix: "Page. This is data loss. Restore the backend, add capacity; then size queue_size for your expected outage duration.", sev: "bad" },
    { s: "send_failed is increasing", q: "rate(otelcol_exporter_send_failed_spans[5m]) > 0", cause: "The backend rejects or times out requests (auth, 4xx limits, 5xx).", fix: "Read the Collector logs for the status code. Permanent errors (e.g. 400) are not retried and are lost.", sev: "warn" },
    { s: "Receiver refusing data", q: "rate(otelcol_receiver_refused_spans[5m]) > 0", cause: "memory_limiter crossed its soft limit and refuses data. Senders retry, then drop in their own queues.", fix: "Scale out (more replicas) or raise memory; do not raise limit_mib above the container limit.", sev: "bad" },
    { s: "Traces dropped too early", q: "rate(otelcol_processor_tail_sampling_sampling_trace_dropped_too_early[5m]) > 0", cause: "num_traces is smaller than traces/s × decision_wait; traces are evicted before a decision.", fix: "Increase num_traces (and memory) or shorten decision_wait; add gateway replicas.", sev: "warn" },
    { s: "Load-balancer backend count dropped", q: "min(otelcol_loadbalancer_num_backends) < 3", cause: "The agent's DNS/k8s resolver sees fewer gateway pods; traces re-route and some split across gateways.", fix: "Check gateway pods and the headless Service; expect a short burst of incomplete traces during rollouts.", sev: "warn" }
  ];
  function selfmon(root) {
    root.innerHTML = '<p class="sim-title">Diagnose · the pipeline watching itself</p>' +
      '<p class="sim-intro">The Collector exports its own metrics (<code>otelcol_*</code>). Pick the alert that fired.</p>' +
      '<div class="sim-btns">' + SYMPTOMS.map(function (x, i) { return '<button type="button" data-s="' + i + '">' + esc(x.s) + "</button>"; }).join("") + "</div>" +
      '<div class="sim-panel" aria-live="polite" data-out>Pick a symptom.</div>';
    root.querySelectorAll("[data-s]").forEach(function (b) {
      b.addEventListener("click", function () {
        var x = SYMPTOMS[+b.getAttribute("data-s")];
        root.querySelectorAll("[data-s]").forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
        q(root)("[data-out]").innerHTML = '<span class="sim-badge ' + x.sev + '">' + (x.sev === "bad" ? "data loss" : "risk") + "</span>" +
          '<div class="sim-state">' + esc(x.q) + "</div><p><strong>Meaning.</strong> " + esc(x.cause) + "</p><p><strong>Action.</strong> " + esc(x.fix) + "</p>";
      });
    });
  }

  var registry = { architecture: architecture, stacks: stacks, traceparent: traceparent, propagation: propagation, collision: collision, logpath: logpath, sampling: sampling, lokistreams: lokistreams, correlate: correlate, budget: budget, selfmon: selfmon };
  function init() {
    document.querySelectorAll(".sim[data-sim]").forEach(function (el) {
      var fn = registry[el.getAttribute("data-sim")];
      if (fn) fn(el);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(typeof window !== "undefined" ? window : globalThis);
