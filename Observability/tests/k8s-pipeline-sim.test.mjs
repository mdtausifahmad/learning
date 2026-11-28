// Tests the pure logic behind the Lessons 17–24 simulators.
// Run: node --test Observability/tests/k8s-pipeline-sim.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const K = require("../assets/k8s-pipeline-sim.js");

const VALID = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01";

test("parseTraceparent accepts a W3C example and decodes flags", () => {
  const r = K.parseTraceparent(VALID);
  assert.equal(r.valid, true);
  assert.equal(r.traceId, "4bf92f3577b34da6a3ce929d0e0e4736");
  assert.equal(r.parentId, "00f067aa0ba902b7");
  assert.equal(r.sampled, true);
  assert.equal(K.parseTraceparent(VALID.slice(0, -2) + "02").sampled, false);
});

test("parseTraceparent rejects invalid headers", () => {
  for (const bad of [
    VALID.toUpperCase(),
    "ff" + VALID.slice(2),
    "00-00000000000000000000000000000000-00f067aa0ba902b7-01",
    "00-4bf92f3577b34da6a3ce929d0e0e4736-0000000000000000-01",
    VALID + "-extra",
    undefined,
  ]) assert.equal(K.parseTraceparent(bad).valid, false, String(bad));
  // A higher version may append fields after a '-'.
  assert.equal(K.parseTraceparent("01" + VALID.slice(2) + "-future").valid, true);
});

test("collisionProbability matches the birthday bound", () => {
  assert.equal(K.collisionProbability(1, 64), 0);
  assert.ok(Math.abs(K.collisionProbability(2 ** 32, 64) - (1 - Math.exp(-0.5))) < 1e-3);
  assert.ok(K.collisionProbability(1e9, 128) > 0);
});

test("buildTraces splits a trace at each dropped hop", () => {
  assert.equal(K.buildTraces([false, false, false]).length, 1);
  const split = K.buildTraces([false, true, false]);
  assert.deepEqual(split.map((t) => t.services), [["frontend", "checkout"], ["payment", "inventory"]]);
});

test("simulateLogPath: stdout survives an OOMKill, OTLP loses the SDK queue", () => {
  const out = K.simulateLogPath({ path: "stdout", event: "oomkill" }).lines;
  assert.ok(out.every((s) => s === "ok"));
  const otlp = K.simulateLogPath({ path: "otlp", event: "oomkill" }).lines;
  assert.deepEqual(otlp.slice(6), ["lost", "lost", "lost", "lost"]);
});

test("simulateLogPath: Collector restart depends on checkpoints and queue storage", () => {
  const safe = K.simulateLogPath({ path: "stdout", event: "collector", checkpoints: true, persistentQueue: true }).lines;
  assert.ok(safe.every((s) => s === "ok"));
  const replay = K.simulateLogPath({ path: "stdout", event: "collector", checkpoints: false, startAt: "beginning", persistentQueue: false }).lines;
  assert.deepEqual(replay.slice(0, 6), ["dup", "dup", "dup", "dup", "dup", "dup"]);
  const skip = K.simulateLogPath({ path: "stdout", event: "collector", checkpoints: false, startAt: "end", persistentQueue: false }).lines;
  assert.deepEqual(skip.slice(4), ["lost", "lost", "lost", "lost", "lost", "lost"]);
});

test("tail sampling keeps every error; head sampling does not", () => {
  const traces = K.makeTraces(5000, 7);
  const tail = K.sampleTraces(traces, { mode: "tail", rate: 0.1, keepErrors: true, keepSlow: true, slowMs: 1500, routeByTrace: true, gateways: 3 });
  assert.ok(tail.errors > 0);
  assert.equal(tail.keptErrors, tail.errors);
  assert.equal(tail.keptSlow, tail.slow);
  assert.equal(tail.fragmented, 0);
  const head = K.sampleTraces(traces, { mode: "head", rate: 0.1, slowMs: 1500 });
  assert.ok(head.keptErrors < head.errors);
});

test("tail sampling without trace-ID routing fragments kept traces", () => {
  const traces = K.makeTraces(5000, 7);
  const r = K.sampleTraces(traces, { mode: "tail", rate: 0.1, keepErrors: true, keepSlow: true, slowMs: 1500, routeByTrace: false, gateways: 3 });
  assert.ok(r.fragmented > 0);
});

test("tailEviction evicts only when in-flight traces exceed num_traces", () => {
  assert.equal(K.tailEviction(1000, 10, 50000).evictedFraction, 0);
  assert.equal(K.tailEviction(10000, 10, 50000).evictedFraction, 0.5);
});

test("lokiStreamUpperBound multiplies label cardinalities", () => {
  assert.equal(K.lokiStreamUpperBound([{ values: 3 }, { values: 4 }, { values: 0 }]), 12);
});

test("telemetryBudget scales traces with sampling and series with pods", () => {
  const base = { rps: 100, spansPerReq: 10, spanBytes: 1000, logLinesPerReq: 2, logBytes: 500, pods: 10, seriesPerPod: 1000 };
  const all = K.telemetryBudget({ ...base, headPct: 100, tailPct: 100 });
  assert.equal(all.reqPerDay, 8_640_000);
  assert.equal(all.traceGBPerDay, 86.4);
  assert.equal(all.logGBPerDay, 8.64);
  assert.equal(all.activeSeries, 10_000);
  const tenth = K.telemetryBudget({ ...base, headPct: 100, tailPct: 10 });
  assert.ok(Math.abs(tenth.traceGBPerDay - 8.64) < 1e-9);
  assert.equal(tenth.logGBPerDay, all.logGBPerDay);
  assert.equal(tenth.activeSeries, all.activeSeries);
});
