// Pure-model regressions; browser layout and input events require browser checks.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const html = fs.readFileSync(new URL('../books/fundamentals-of-software-architecture.html', import.meta.url), 'utf8');
const source = html.match(/<script>([\s\S]*?)<\/script>/)[1].replace(/\binitApp\(\);\s*$/, '');
const context = vm.createContext({
  console,
  matchMedia: () => ({matches:false}),
  document: {createElement: () => ({getContext: () => ({measureText:text => ({width:text.length*7})})})}
});
vm.runInContext(source, context);
const evaluate = expression => vm.runInContext(expression, context);
let checks = 0;
const check = (value, message) => { assert.ok(value, message); checks++; };
const state = (id, mode, sim) => {
  context.inputs = sim;
  return evaluate(`Object.assign(appState.sim, inputs); liveBookState(BOOK_LESSONS.find(c=>c.id==='${id}'),${mode})`);
};

const buffer = state('c3_11',0,{arrivalRate:8,processingRate:5,bufferTicks:4});
check(buffer.nodes[0][1]==='32 accepted' && buffer.nodes[1][1]==='12 pending' && buffer.nodes[2][1]==='20 completed','Backlog preserves the accepted/completed/pending balance');
check(state('c3_11',0,{arrivalRate:2,processingRate:5,bufferTicks:4}).nodes[1][1]==='0 pending','Excess capacity cannot create a negative backlog');
check(state('c6_14',1,{eventDedupe:false}).nodes[2][1]==='Balance = 0','Delivery alone does not commit an effect');
check(state('c6_14',4,{eventDedupe:false}).nodes[2][1]==='Balance = 200','Unprotected redelivery repeats the committed effect');
check(state('c6_14',4,{eventDedupe:true}).nodes[2][1].startsWith('Balance = 100'),'Durable deduplication preserves one effect');
check(state('c6_15',6,{spaceSafeOwnership:false}).takeaway.includes('Two reservations for one seat'),'Convergence must not conceal a violated invariant');
check(state('c6_15',5,{spaceWriterHealthy:false}).nodes[0][1].includes('not ready'),'A failed writer blocks cold-recovery admission');
check(state('c6_15',5,{spaceWriterHealthy:true}).nodes[0][1]==='Seats = 0; ready','Reconciled state can pass the illustrative readiness barrier');
check(state('c5_6',3,{pipelineRecord:'broken',pipelineSinkFailed:false}).nodes[3][1]==='No result stored','Invalid records do not reach a successful sink');
check(state('c5_6',3,{pipelineRecord:'uptime',pipelineSinkFailed:true}).nodes[3][1].startsWith('Write failed'),'A failed consumer is not reported as a successful write');
check(state('c6_21',2,{replyCorrelated:false,replyReversed:true}).nodes[0][1]==='Reply owner unknown','Arrival order cannot replace correlation');
check(state('c6_21',2,{replyCorrelated:true,replyReversed:true}).nodes[0][1]==='r7 reply matched','Correlation survives reverse delivery order');

const graph = evaluate(`appState.sim.ccBranches=0; complexityDiagram(BOOK_LESSONS.find(c=>c.id==='c3_10'))`);
check(graph.includes('data-cc="1"') && graph.includes('data-nodes="2"') && graph.includes('data-edges="1"'),'An unbranched connected control-flow graph has one independent path');
const pump = evaluate(`appState.sim.spaceWriterHealthy=true; bookDiagram(BOOK_LESSONS.find(c=>c.id==='c6_15'),2)`);
check((pump.match(/stroke-dasharray="6 5"/g)||[]).length===2,'Replication and the nonadjacent persistence path both retain asynchronous semantics');
const radarBefore = evaluate(`appState.sim.radarRing=0; radarDiagram(BOOK_LESSONS.find(c=>c.id==='c1_7'))`);
const radarAfter = evaluate(`appState.sim.radarRing=3; radarDiagram(BOOK_LESSONS.find(c=>c.id==='c1_7'))`);
check(radarBefore!==radarAfter && radarAfter.includes('Hosted queue → Hold'),'Changing radar posture moves the blip and its explanation');
evaluate(`restoreState({visitedIds:['c1_1'],understoodIds:['c1_1','unknown'],bookModes:{c6_14:999},sim:{spaceReplicas:-3}})`);
check(evaluate(`appState.understoodIds.join(',')==='c1_1' && appState.sim.spaceReplicas===2 && !appState.bookModes.c6_14`),'Saved state keeps valid progress and rejects invalid model inputs');

// Step & Play walkthrough regressions across all 60 interactive diagrams
const lessonWalkTypes = evaluate('Object.keys(LESSON_WALKS)');
const schematicWalkIds = evaluate('diagramLibrary.schematicWalkIds()');
const bookWalkIds = evaluate('BOOK_LESSONS.filter(bookLessonHasWalk).map(c => c.id)');
check(lessonWalkTypes.length === 22, `Expected 22 Core/Extra LESSON_WALKS, got ${lessonWalkTypes.length}`);
check(schematicWalkIds.length === 16, `Expected 16 Supplied SCHEMATIC_WALKS, got ${schematicWalkIds.length}`);
check(bookWalkIds.length === 22, `Expected 22 BOOK_LESSONS walks (21 multi-step + c3_11 buffer), got ${bookWalkIds.length}`);
check(lessonWalkTypes.length + schematicWalkIds.length + bookWalkIds.length === 60, 'Total Step+Play diagrams equals 60');

// Verify every LESSON_WALKS diagram steps through all states cleanly and Tier 2 traces never clobber appState.sim
for (const type of lessonWalkTypes) {
  const isPersistent = evaluate(`!!LESSON_WALKS['${type}'].persistent`);
  const beforeSim = evaluate('JSON.stringify(appState.sim)');
  const info = evaluate(`stepPlayer.getWalkInfo('l2-fig-interactive', 'lesson', '${type}')`);
  check(info && info.total >= 2, `LESSON_WALKS['${type}'] has at least 2 steps`);
  for (let i = 0; i < info.total; i++) {
    evaluate(`LESSON_WALKS['${type}'].set(${i})`);
    const cur = evaluate(`LESSON_WALKS['${type}'].get()`);
    check(cur === i, `LESSON_WALKS['${type}'] step ${i} round-trips (got ${cur})`);
    const stepMeta = evaluate(`LESSON_WALKS['${type}'].steps()[${i}]`);
    check(stepMeta && stepMeta.title && stepMeta.desc, `LESSON_WALKS['${type}'] step ${i} has title and description`);
    const rendered = evaluate(`teachingDiagram('${type}')`);
    if (['topicQueue','fitnessSim','quantumSim'].includes(type)) {
      check(typeof rendered === 'string', `Inline SVG lesson '${type}' skips teachingDiagram cleanly`);
    } else if (type === 'sagaLab' && i === 0) {
      check(rendered.includes('<svg') && rendered.includes('Not started'), `sagaLab step 0 renders initial unstarted state`);
    } else {
      check(rendered.includes('<svg') && rendered.includes('step-node-active'), `LESSON_WALKS['${type}'] step ${i} highlights active SVG node`);
    }
  }
  if (!isPersistent) {
    const afterSim = evaluate('JSON.stringify(appState.sim)');
    check(beforeSim === afterSim, `Tier 2 trace '${type}' does not mutate persistent appState.sim`);
  }
}

// Verify mode-adaptive LESSON_WALKS switch step sets cleanly
evaluate(`appState.sim.sagaFail = false;`);
check(evaluate(`stepPlayer.getWalkInfo('l2-fig-interactive','lesson','sagaLab').total === 4`), 'sagaLab has 4 steps on success path');
evaluate(`appState.sim.sagaFail = true;`);
check(evaluate(`stepPlayer.getWalkInfo('l2-fig-interactive','lesson','sagaLab').total === 6`), 'sagaLab has 6 steps on failure path');
evaluate(`appState.sim.sidecarEnabled = false;`);
check(evaluate(`stepPlayer.getWalkInfo('l2-fig-interactive','lesson','sidecarLab').total === 3`), 'sidecarLab has 3 steps without sidecars');
evaluate(`appState.sim.sidecarEnabled = true;`);
check(evaluate(`stepPlayer.getWalkInfo('l2-fig-interactive','lesson','sidecarLab').total === 5`), 'sidecarLab has 5 steps with sidecars');
evaluate(`appState.sim.pipeFilterAdded = true;`);
check(evaluate(`stepPlayer.getWalkInfo('l2-fig-interactive','lesson','pipelineSim').total === 5`), 'pipelineSim adapts to 5 steps when DB-wait filter is added');
evaluate(`appState.sim.pipeFilterAdded = false;`);

// Verify every BOOK_LESSONS walk (including c3_11 buffer 0..10 and c7_9 risk)
for (const id of bookWalkIds) {
  const info = evaluate(`stepPlayer.getWalkInfo('l2-fig-interactive', 'book', '${id}')`);
  check(info && info.total >= 3, `BOOK_LESSONS['${id}'] walk has >= 3 steps`);
  for (let i = 0; i < info.total; i++) {
    const svg = evaluate(`(() => { const l = BOOK_LESSONS.find(c => c.id === '${id}'); const m = getBookWalkMeta(l, false); m.set(${i}, 'l2-fig-interactive'); return bookDiagram(l, l.live === 'buffer' ? 0 : ${i}, false); })()`);
    check(svg.includes('<svg'), `BOOK_LESSONS['${id}'] step ${i} renders SVG`);
  }
}
check(evaluate(`(() => { const l = BOOK_LESSONS.find(c => c.id === 'c7_9'); return bookDiagram(l, 2, false).includes('step-node-active'); })()`), 'c7_9 riskDiagram includes active step highlight');

// Verify every SCHEMATIC_WALKS step targets a valid mode and a rendered data-comp in that mode
for (const id of schematicWalkIds) {
  const info = evaluate(`diagramLibrary.getWalkInfo('library-figure', '${id}')`);
  check(info && info.total >= 3, `SCHEMATIC_WALKS['${id}'] has >= 3 steps`);
  for (let i = 0; i < info.total; i++) {
    const okComp = evaluate(`(() => {
      const s = diagramLibrary.getWalkInfo('library-figure', '${id}').steps[${i}];
      const entry = diagramLibrary.search('').find(e => e.diagram.id === '${id}');
      const d = entry.diagram;
      const mode = s.mode || d.modes?.[0]?.id;
      if (s.mode && !d.modes?.some(m => m.id === s.mode)) return 'bad-mode:' + s.mode;
      if (!d.components.some(c => c.id === s.comp)) return 'bad-comp-meta:' + s.comp;
      const svg = '${id}' === 'ch10-layered' ? layerDiagram(mode === 'open', true, ${i}, true) : d.render(mode);
      if (!svg.includes('data-comp="' + s.comp + '"')) return 'missing-svg-comp:' + s.comp + '@' + mode;
      return 'ok';
    })()`);
    check(okComp === 'ok', `SCHEMATIC_WALKS['${id}'] step ${i} component/mode match (${okComp})`);
  }
}

// Verify stepPlayer playback bar HTML has zero inline onclick and complete ARIA attributes
const sampleBar = evaluate(`stepPlayer.renderBarHtml({ hostId: 'library-figure', kind: 'schematic', key: 'ch15-eda', steps: diagramLibrary.getWalkInfo('library-figure', 'ch15-eda').steps, current: 0 })`);
check(!sampleBar.includes('onclick='), 'Step player bar uses delegated data-step-action (survives schematic onclick stripping)');
check(sampleBar.includes('aria-live="polite"') && sampleBar.includes('aria-pressed="false"') && sampleBar.includes('aria-current="step"'), 'Step player bar exposes accessible live narration and state attributes');

// Verify timer lifecycle: play, advance, auto-stop at end, restart from 0, speed cycle, and manual stop
const timers = new Map();
let nextTimerId = 1;
const timerContext = vm.createContext({
  console,
  matchMedia: () => ({ matches: false }),
  localStorage: { getItem: () => null, setItem: () => {} },
  setInterval: (fn, ms) => { const tid = nextTimerId++; timers.set(tid, { fn, ms }); return tid; },
  clearInterval: tid => { timers.delete(tid); },
  document: {
    activeElement: null,
    getElementById: () => null,
    createElement: () => ({ getContext: () => ({ measureText: text => ({ width: text.length * 7 }) }) })
  }
});
vm.runInContext(source, timerContext);
const evalTimer = expr => vm.runInContext(expr, timerContext);
evalTimer(`appState.sim.edaStep = 1; stepPlayer.play('l2-fig-interactive', 'lesson', 'edaSim')`);
check(timers.size === 1 && evalTimer(`stepPlayer.isPlaying('l2-fig-interactive', 'edaSim')`), 'play() starts one active interval');
// Tick 1 -> edaStep 2
[...timers.values()][0].fn();
check(evalTimer('appState.sim.edaStep === 2'), 'First timer tick advances edaSim to step 2');
// Cycle speed while playing
const oldMs = [...timers.values()][0].ms;
evalTimer(`stepPlayer.cycleSpeed('l2-fig-interactive', 'lesson', 'edaSim')`);
check(timers.size === 1 && [...timers.values()][0].ms !== oldMs, 'cycleSpeed() updates interval pacing without leaking timers');
// Tick 2 -> edaStep 3
[...timers.values()][0].fn();
check(evalTimer('appState.sim.edaStep === 3'), 'Second timer tick advances edaSim to step 3');
// Tick 3 -> at end, auto-stops cleanly
[...timers.values()][0].fn();
check(timers.size === 0 && !evalTimer(`stepPlayer.isPlaying('l2-fig-interactive', 'lesson', 'edaSim')`), 'Playback auto-stops cleanly at the final step');
// Play again from final step -> restarts at step 1
evalTimer(`stepPlayer.play('l2-fig-interactive', 'lesson', 'edaSim')`);
check(evalTimer('appState.sim.edaStep === 1') && timers.size === 1, 'Pressing Play on the final step restarts from step 1');
// Manual setSim stops active playback and clears transient Tier 2 trace
evalTimer(`traceSteps.quantumSim = 2; appState.currentConceptId = 'c3_4'; setSim('quantumMode', 'async')`);
check(timers.size === 0 && evalTimer(`!('quantumSim' in traceSteps)`), 'Manual setSim stops active playback and clears transient trace step');

console.log(`Software architecture model regressions passed: ${checks} checks.`);
