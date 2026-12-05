// Run with Playwright available, or PLAYWRIGHT_MODULE pointing to its installed entry.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFile, mkdir } from "node:fs/promises";
import { resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const root=resolve(dirname(fileURLToPath(import.meta.url)),"..");
const file=pathToFileURL(resolve(root,"books/database-internals.html")).href;
const out=process.env.BOOK_TEST_OUTPUT;
if(out)await mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true});
const errors=[],requests=[],bounds=[];
let states=0,controls=0,playbackFrames=0,comparisons=0;
try {
  const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:"reduce"});
  await context.route("**/*",route=>{
    if(route.request().url().startsWith("file:"))route.continue();
    else {requests.push(route.request().url());route.abort();}
  });
  const page=await context.newPage();
  page.setDefaultTimeout(10000);
  page.on("pageerror",e=>errors.push(e.message));
  await page.goto(file);
  const inventory=await page.evaluate(()=>DBI.inventory);
  assert.equal(inventory.lessons.length,44);
  assert.equal(inventory.diagrams.length,81);
  const raw=await readFile(resolve(root,"books/sources/database-internals/figures.html.txt"),"utf8");
  const sourceRenderers=[...raw.matchAll(/renderer: '([^']+)'/g)].map(m=>m[1]);
  assert.equal(sourceRenderers.length,37);
  assert.deepEqual(inventory.diagrams.filter(d=>d.kind==="gallery").map(d=>d.model),sourceRenderers);
  assert.deepEqual(inventory.interactions.map(i=>i.id).sort(),inventory.diagrams.map(i=>i.id).sort(),"Exact interaction inventory");
  async function route(hash) {
    await page.evaluate(hash=>{if(location.hash===`#${hash}`)DBI.test.route();else location.hash=hash;},hash);
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  }
  async function checkDOM(label,target=page) {
    const found=await target.evaluate(()=>{
      const ids=[...document.querySelectorAll("[id]")].map(e=>e.id);
      const duplicates=ids.filter((id,i)=>ids.indexOf(id)!==i);
      const broken=[...document.querySelectorAll("[for],[aria-controls],[aria-labelledby]")].flatMap(el=>["for","aria-controls","aria-labelledby"].flatMap(a=>(el.getAttribute(a)||"").split(" ").filter(Boolean).filter(id=>!document.getElementById(id)).map(id=>`${a}:${id}`)));
      const clipped=[];
      for(const svg of document.querySelectorAll(".model-surface svg")) {
        if(!svg.getClientRects().length)continue;
        const vb=svg.viewBox.baseVal;
        for(const t of svg.querySelectorAll("text")) {
          const b=t.getBBox();
          if(b.x<vb.x-2||b.y<vb.y-2||b.x+b.width>vb.x+vb.width+2||b.y+b.height>vb.y+vb.height+2)clipped.push(t.textContent.trim().slice(0,110));
        }
      }
      return {duplicates,broken,clipped};
    });
    assert.deepEqual(found.duplicates,[],`${label}: duplicate IDs`);
    assert.deepEqual(found.broken,[],`${label}: broken control references`);
    if(found.clipped.length)bounds.push({label,texts:found.clipped});
  }
  async function exerciseHost(label) {
    const host=page.locator(".model-host").last();
    await checkDOM(`${label}: default`);
    async function ranges() {
      const count=await host.locator('input[type="range"]').count();
      for(let i=0;i<count;i++)for(const endpoint of ["min","max","min"]) {
        const result=await host.locator('input[type="range"]').nth(i).evaluate((el,end)=>{
          el.focus();const host=el.closest(".model-host");host._activeInput=el;
          el.value=el.getAttribute(end);el.dispatchEvent(new Event("input",{bubbles:true}));
          return {same:document.activeElement===el&&host.contains(el),value:el.value,expected:el.getAttribute(end)};
        },endpoint);
        assert.equal(result.same,true,`${label}: range focus/identity`);
        assert.equal(result.value,result.expected,`${label}: range endpoint`);
        controls++;await checkDOM(`${label}: range ${i} ${endpoint}`);
      }
    }
    await ranges();
    // Walk each mode, then all controls exposed in that mode. This is a bounded
    // control-coverage pass, not the Cartesian product of independent inputs.
    const modes=await host.locator("button,g[onclick]").evaluateAll(els=>els.map(e=>({text:e.textContent.trim(),handler:e.getAttribute("onclick")})));
    for(const mode of modes) {
      const before=await host.innerHTML();
      const clicked=await host.evaluate((h,m)=>{
        const candidates=[...h.querySelectorAll("button,g[onclick]")];
        const el=candidates.find(e=>e.textContent.trim()===m.text&&e.getAttribute("onclick")===m.handler);
        if(!el||el.disabled)return false;el.dispatchEvent(new MouseEvent("click",{bubbles:true}));return true;
      },mode);
      if(!clicked)continue;controls++;
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(r)));
      if(await host.innerHTML()!==before)states++;
      await checkDOM(`${label}: ${mode.text.slice(0,45)}`);
      await ranges();
      // Visit later walkthrough states and repeated inserts, including limits.
      for(let n=0;n<6;n++) {
        const advanced=await host.evaluate(h=>{
          const b=[...h.querySelectorAll("button")].find(b=>!b.disabled&&/^(Next state|Next Step|Step Messenger|Step Raft|Advance (Token|Round)|Step Merge|Switch & Flush|CAS Append|\+ (Insert|Prepend))/.test(b.textContent.trim()));
          if(!b)return false;b.click();return true;
        });
        if(!advanced)break;controls++;await checkDOM(`${label}: repeated step ${n}`);
      }
    }
  }
  for(const lesson of inventory.lessons) {
    await route(`lesson/${lesson.id}`);
    assert.equal(await page.locator("#lesson h2").textContent(),lesson.title);
    await page.locator("#lesson .explanation-details > summary").click();
    assert.ok((await page.locator("#lesson .prose").innerText()).length>180,`${lesson.id}: teaching prose`);
    await page.locator("#lesson .explanation-details > summary").click();
    assert.ok(await page.locator("#lesson .quiz details").count()>=2);
    await page.getByText("Check your understanding",{exact:true}).click();
    await page.locator("#lesson .quiz summary").first().click();
    assert.equal(await page.locator("#lesson .quiz details").first().getAttribute("open"),"");
    await exerciseHost(`lesson ${lesson.id}`);
  }
  assert.ok(states>70,"Models must change observable states");
  await route("diagrams");
  assert.equal(await page.locator("#diagram-list details").count(),81);
  for(const diagram of inventory.diagrams) {
    const card=page.locator(`[id="${diagram.id}"]`);
    await card.evaluate(el=>{el.open=true;});
    await page.waitForFunction(id=>document.getElementById(id).querySelector(".model-host"),diagram.id);
    await exerciseHost(diagram.id);
    await card.evaluate(el=>{el.open=false;});
  }
  // Every process/trace must show the same states through direct stepping,
  // random access and timed playback. Use a separate virtual-clock page.
  // Playwright clocks are context-wide; native dialog tests need the real clock.
  const timedContext=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:"reduce"});
  await timedContext.route("**/*",route=>{
    if(route.request().url().startsWith("file:"))route.continue();
    else {requests.push(route.request().url());route.abort();}
  });
  const timed=await timedContext.newPage();
  timed.setDefaultTimeout(10000);
  timed.on("pageerror",e=>errors.push(e.message));
  await timed.clock.install({time:new Date("2026-01-01T00:00:00Z")});
  await timed.goto(file+"#diagrams");
  await timed.clock.pauseAt(new Date("2026-01-01T00:00:02Z"));
  const semantic=await timed.evaluate(()=>{
    window.diagramSignature=id=>{
      const card=document.getElementById(id),surface=card.querySelector(".model-surface"),clone=surface.cloneNode(true);
      for(const el of clone.querySelectorAll("button,input,select,label,.playback-controls,.flow-note,.figure-inspector,.viz-caption"))el.remove();
      const geometry=[...clone.querySelectorAll("path,line,polyline,polygon")].map(el=>["d","x1","x2","y1","y2","points"].map(key=>el.getAttribute(key)||"").join(",")).join("|");
      return clone.textContent.replace(/\s+/g," ").trim()+"|"+geometry;
    };
    return true;
  });
  assert.equal(semantic,true);
  for(const diagram of inventory.diagrams) {
    await timed.evaluate(id=>{document.getElementById(id).open=true;},diagram.id);
    await timed.clock.runFor(40);
    const type=inventory.interactions.find(i=>i.id===diagram.id).type;
    const initial=await timed.evaluate(id=>window.diagramSignature(id),diagram.id);
    if(type==="comparison") {
      const ranges=await timed.evaluate(id=>[...document.getElementById(id).querySelectorAll('input[type="range"]')].length,diagram.id);
      let changed=false;
      for(let i=0;i<ranges&&!changed;i++) {
        for(const end of ["min","max"])await timed.evaluate(({id,i,end})=>{
          const el=document.getElementById(id).querySelectorAll('input[type="range"]')[i];
          el.value=el.getAttribute(end);el.dispatchEvent(new Event("input",{bubbles:true}));
        },{id:diagram.id,i,end});
        changed=(await timed.evaluate(id=>window.diagramSignature(id),diagram.id))!==initial;
      }
      if(!changed) {
        const candidates=await timed.evaluate(id=>[...document.getElementById(id).querySelectorAll(".model-host button")].map(b=>b.textContent.trim()),diagram.id);
        for(const text of candidates) {
          await timed.evaluate(({id,text})=>[...document.getElementById(id).querySelectorAll(".model-host button")].find(b=>b.textContent.trim()===text)?.click(),{id:diagram.id,text});
          if((await timed.evaluate(id=>window.diagramSignature(id),diagram.id))!==initial){changed=true;break;}
        }
      }
      assert.equal(changed,true,`${diagram.id}: input must change an outcome, not just color`);
      comparisons++;
    } else {
      const snapshot=await timed.evaluate(id=>DBI.test.models.get(document.getElementById(id).querySelector(".model-host")).player.snapshot,diagram.id);
      assert.ok(snapshot.frames.length>=2,`${diagram.id}: meaningful finite frames`);
      assert.ok(snapshot.frames.every(f=>f.note.split(/\s+/).length<=45),`${diagram.id}: concise step explanations`);
      const manual=[initial];
      for(let i=1;i<snapshot.frames.length;i++) {
        await timed.evaluate(id=>document.getElementById(id).querySelector('[data-playback="next"]').click(),diagram.id);
        await checkDOM(`${diagram.id}: playback frame ${i}`,timed);
        const value=await timed.evaluate(id=>window.diagramSignature(id),diagram.id);
        assert.notEqual(value,manual.at(-1),`${diagram.id}: frame ${i} must have an observable consequence`);
        manual.push(value);playbackFrames++;
      }
      assert.equal(await timed.evaluate(id=>document.getElementById(id).querySelector('[data-playback="next"]').disabled,diagram.id),true,"End guard");
      // Random access must reproduce the same canonical state.
      for(let i=snapshot.frames.length-1;i>=0;i--) {
        await timed.evaluate(({id,i})=>DBI.test.models.get(document.getElementById(id).querySelector(".model-host")).player.jump(i),{id:diagram.id,i});
        assert.equal(await timed.evaluate(id=>window.diagramSignature(id),diagram.id),manual[i],`${diagram.id}: reversible access`);
      }
      // Legacy p1's real controls are a separate route from rebuild/replay.
      if(diagram.source==="p1"&&await timed.evaluate(id=>DBI.interactions.definition(DBI.test.diagrams.find(d=>d.id===id)).legacy===true,diagram.id)) {
        for(let i=0;i<snapshot.frames.length;i++) {
          await timed.evaluate(({id,i})=>{
            const host=document.getElementById(id).querySelector(".model-host");
            const frames=DBI.interactions.definition(DBI.test.diagrams.find(d=>d.id===id)).configure({});
            for(const action of frames[i].actions)if(action.click)host.querySelector(action.click).click();
          },{id:diagram.id,i});
          assert.equal(await timed.evaluate(id=>window.diagramSignature(id),diagram.id),manual[i],`${diagram.id}: true sequential legacy state`);
        }
      }
      await timed.evaluate(id=>document.getElementById(id).querySelector('[data-playback="reset"]').click(),diagram.id);
      assert.equal(await timed.evaluate(id=>window.diagramSignature(id),diagram.id),manual[0],`${diagram.id}: reset stops and restores initial state`);
      await timed.evaluate(id=>{
        const card=document.getElementById(id),speed=card.querySelector("[data-speed]");speed.value="500";speed.dispatchEvent(new Event("change",{bubbles:true}));
        const play=card.querySelector('[data-playback="play"]');play.focus();play.click();
      },diagram.id);
      for(let i=1;i<snapshot.frames.length;i++) {
        await timed.clock.runFor(500);
        assert.equal(await timed.evaluate(()=>document.activeElement?.dataset.playback),"play","Playback must retain button focus");
        assert.equal(await timed.evaluate(id=>window.diagramSignature(id),diagram.id),manual[i],`${diagram.id}: timed playback`);
      }
      assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),0,"Playback stops at the final frame");
      await timed.evaluate(id=>document.getElementById(id).querySelector('[data-playback="play"]').click(),diagram.id);
      await timed.clock.runFor(snapshot.frames.length>2?500:250);
      assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),1,"Pause is tested before the terminal frame");
      await timed.evaluate(id=>document.getElementById(id).querySelector('[data-playback="play"]').click(),diagram.id);
      const paused=await timed.evaluate(id=>window.diagramSignature(id),diagram.id);
      await timed.clock.runFor(1800);
      assert.equal(await timed.evaluate(id=>window.diagramSignature(id),diagram.id),paused,`${diagram.id}: pause freezes state`);
      assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),0);
    }
    await timed.evaluate(id=>{document.getElementById(id).open=false;},diagram.id);
    await timed.clock.runFor(20);
    assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),0,"Collapsing a diagram clears playback");
  }
  assert.equal(comparisons,24);
  // Navigation during playback disposes the active model.
  await timed.evaluate(()=>{
    const c=document.getElementById("model-x4");c.open=true;
  });
  await timed.clock.runFor(20);
  await timed.evaluate(()=>{
    const c=document.getElementById("model-x4");c.querySelector('[data-playback="reset"]').click();c.querySelector('[data-playback="play"]').click();
  });
  await timed.clock.runFor(500);
  assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),1,"Navigation is tested during active playback");
  await timed.evaluate(()=>{location.hash="glossary";DBI.test.route();});
  await timed.clock.runFor(1800);
  assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),0,"Navigation disposes active playback");
  await timed.evaluate(()=>{location.hash="diagrams";DBI.test.route();});
  await timed.clock.runFor(20);
  const scenarios=[
    ["model-t2c1","mode",["merge"]],
    ["model-4.1","linkMode",["fair","stubborn","fifo"]],
    ["model-4.2","genMode",["flp"]],
    ["model-4.5","bullyMode",["failover"]],
    ["model-4.6","ringMode",["invite"]],
    ["model-5.5","merkleTab",["bvv"]],
    ["model-5.6","gossipMode",["plumtree"]],
    ["model-6.1","tpcScenario",["coord_crash","cohort_crash","tpc3_split"]],
    ["model-6.2","calvinTab",["spanner"]],
    ["model-6.3","hashTab",["perc"]],
    ["model-6.5","paxosVariant",["multi","fast","epaxos","flex"]],
    ["model-6.6","raftMode",["pbft"]],
    ["model-x2","mode",[1,2]],
    ["model-x5","mode",[1,2]],
    ["gallery-fig1_5","f15_mode",["nonclustered"]],
    ["gallery-fig1_6","f16_mode",["b"]],
    ["gallery-fig2_6","f26_paged",[false]],
    ["gallery-fig5_4","f54_mode",["skew"]],
    ["gallery-fig9_1","f91_fault",["crash"]],
    ["gallery-fig12_1","f121_mode",["a","b"]],
    ["gallery-fig13_1","f131_out",["abort"]],
    ["gallery-fig14_1","f141_multi",[false]]
  ];
  for(const [id,key,values] of scenarios)for(const value of values) {
    await timed.evaluate(({id,key,value})=>{
      const card=document.getElementById(id);card.open=true;
      const host=card.querySelector(".model-host");
      if(host){const model=DBI.test.models.get(host);model.player.pause();model.adapter.state[key]=value;model.player.refresh();}
    },{id,key,value});
    await timed.clock.runFor(20);
    await timed.evaluate(({id,key,value})=>{
      const model=DBI.test.models.get(document.getElementById(id).querySelector(".model-host"));model.adapter.state[key]=value;model.player.refresh();model.player.jump(0);
    },{id,key,value});
    const length=await timed.evaluate(id=>DBI.test.models.get(document.getElementById(id).querySelector(".model-host")).player.snapshot.frames.length,id);
    assert.ok(length>=2,`${id} ${key}=${value}: playable scenario`);
    const signatures=[];
    for(let i=0;i<length;i++) {
      await timed.evaluate(({id,i})=>DBI.test.models.get(document.getElementById(id).querySelector(".model-host")).player.jump(i),{id,i});
      await checkDOM(`${id} ${key}=${value} state ${i}`,timed);
      signatures.push(await timed.evaluate(id=>window.diagramSignature(id),id));
    }
    for(let i=length-1;i>=0;i--) {
      await timed.evaluate(({id,i})=>DBI.test.models.get(document.getElementById(id).querySelector(".model-host")).player.jump(i),{id,i});
      assert.equal(await timed.evaluate(id=>window.diagramSignature(id),id),signatures[i],`${id}: alternate scenario rewind`);
    }
    await timed.evaluate(id=>{document.getElementById(id).open=false;},id);
  }
  // Two independent timers; pausing one must not affect the other.
  await timed.evaluate(()=>{
    for(const id of ["model-x4","model-x11"])document.getElementById(id).open=true;
  });
  await timed.clock.runFor(20);
  await timed.evaluate(()=>{
    for(const id of ["model-x4","model-x11"]){const card=document.getElementById(id);card.querySelector('[data-playback="reset"]').click();card.querySelector('[data-playback="play"]').click();}
  });
  assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),2);
  await timed.clock.runFor(1100);
  await timed.evaluate(()=>document.getElementById("model-x4").querySelector('[data-playback="play"]').click());
  await timed.clock.runFor(1100);
  assert.deepEqual(await timed.evaluate(()=>["model-x4","model-x11"].map(id=>DBI.test.models.get(document.getElementById(id).querySelector(".model-host")).player.snapshot.index)),[1,2]);
  assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),0);
  await timed.evaluate(()=>{
    const card=document.getElementById("model-x4");card.querySelector('[data-playback="play"]').click();
    const speed=card.querySelector("[data-speed]");speed.value="500";speed.dispatchEvent(new Event("change",{bubbles:true}));
  });
  assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),1,"Changing speed must not create a second timer");
  await timed.clock.runFor(500);
  assert.equal(await timed.evaluate(()=>DBI.test.models.get(document.getElementById("model-x4").querySelector(".model-host")).player.snapshot.index),2);
  await timed.clock.runFor(2000);
  assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),0);
  await timed.evaluate(()=>{
    document.getElementById("model-x11").querySelector('[data-playback="play"]').click();
    Object.defineProperty(document,"hidden",{configurable:true,value:true});
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await timed.clock.runFor(2000);
  assert.equal(await timed.evaluate(()=>DBI.interactions.playing.size),0,"Hidden documents stop playback");
  await timed.evaluate(()=>{delete document.hidden;});
  await timed.close();
  await timedContext.close();
  await page.bringToFront();
  // Model-specific properties over varied, deterministic inputs.
  const properties=await page.evaluate(()=>{
    const M=DBI.interactiveModels;let checks=0;
    const expect=(condition,message)=>{if(!condition)throw new Error(message);checks++;};
    for(const bits of [8,16,24,32,48,64])for(const hashes of [2,3,4]) {
      const model=M.makeStorage("bloom_rum");model.state.bits=bits;model.state.hashes=hashes;
      for(let i=0;i<30;i++)model.action("bloomAdd",[`key:${i}`]);
      for(const key of model.state.keys){model.state.query=key;expect(M.bloom(model.state).mayContain,"Bloom false negative");}
    }
    const collision=M.makeStorage("bloom_rum");collision.state.bits=8;collision.action("bloomCollision",[]);
    expect(M.bloom(collision.state).mayContain&&!M.bloom(collision.state).present,"Actual false positive required");
    for(const mode of ["split","merge"])for(let step=0;step<(mode==="split"?4:3);step++) {
      const tree=M.btree({mode,step});
      const keys=[...tree.left,...(tree.right??[]),...(mode==="merge"?tree.parent:[])];
      const unique=[...new Set(keys)].sort((a,b)=>a-b);
      expect(JSON.stringify(unique)===JSON.stringify(mode==="merge"?[12,25,40,55]:step===0?[10,22,35]:[10,22,35,48]),"B-tree key conservation");
      expect(tree.left.every((k,i)=>!i||tree.left[i-1]<k),"Sorted left keys");
      if(tree.right)expect(tree.right.every((k,i)=>!i||tree.right[i-1]<k),"Sorted right keys");
    }
    let seed=71;const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed;};
    const bw=M.makeStorage("bw_tree"),log=M.makeStorage("unordered_lsm");let expectedVersion=1;
    for(let i=0;i<200;i++) {
      const choice=random()%3,before=M.bw(bw.state).visible;
      bw.action(choice===0?"bwPrepend":choice===1?"bwRace":"bwConsolidate",[]);
      const after=M.bw(bw.state);
      if(choice===1){expect(after.visible.includes("k15"),"CAS winner");expect(!after.visible.includes("k99"),"CAS loser must not be installed");}
      if(choice===2)expect(JSON.stringify(after.visible)===JSON.stringify(before),"Consolidation must preserve keys");
      if(random()%3===0){log.action("logCollect",[]);expect(M.logView(log.state).obsolete.length===0,"GC keeps only live records");}
      else {log.action("logUpdate",[]);expectedVersion++;}
      const view=M.logView(log.state);
      expect(view.index.get("k1").version===expectedVersion,"GC must retain latest k1");
      expect(view.index.get("k2").version===1,"GC must retain untouched k2");
      expect(new Set(log.state.records.map(r=>r.offset)).size===log.state.records.length,"Unique relocated offsets");
      expect([...view.index.values()].every(r=>log.state.records.some(v=>v.offset===r.offset&&v.key===r.key&&v.version===r.version)),"Indexes resolve after relocation");
    }
    for(let position=30;position<=70;position++)for(const count of [16,32,64]) {
      const r=M.ring({ringPosition:position,ringKeys:count});
      for(let i=0;i<count;i++)expect((r.old[i]!==r.new[i])===(r.keys[i].point>25&&r.keys[i].point<=position),"Exact moved-key interval");
    }
    for(let bucket=0;bucket<4;bucket++)for(let value=0;value<10;value++) {
      const a=[1,2,3,4],b=[...a];b[bucket]=value;
      const before=M.merkle(b);b[bucket]=a[bucket];const after=M.merkle(b),reference=M.merkle(a);
      expect(after.root===reference.root,"Merkle repair equality");
      for(let i=0;i<4;i++)if(i!==bucket)expect(before.leaf[i]===after.leaf[i],"Repair touches only the differing bucket");
    }
    return checks;
  });
  assert.ok(properties>5000);
  await route("lesson/t3c2");
  await page.locator("[data-bloom-key]").fill("W".repeat(40));
  await page.getByRole("button",{name:"Insert key",exact:true}).click();
  await checkDOM("Long inserted Bloom key");
  await route("lesson/6.2");
  await page.getByRole("button",{name:"Spanner (TrueTime)",exact:true}).click();
  for(let eps=1;eps<=10;eps++) {
    await page.locator('input[id$="-live-trueTimeEps"]').evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event("input",{bubbles:true}));},eps);
    await page.locator('input[id$="-live-trueTimeNow"]').evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event("input",{bubbles:true}));},100+2*eps);
    assert.match(await page.locator(".model-host").innerText(),/WAIT; retain locks/,"TrueTime equality must wait");
    await page.locator('input[id$="-live-trueTimeNow"]').evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event("input",{bubbles:true}));},101+2*eps);
    assert.match(await page.locator(".model-host").innerText(),/TIME GATE PASSED/,"TrueTime strict greater-than passes time gate");
  }
  await route("lesson/t3c4");
  await page.locator('[data-act="flush"]').click();
  assert.match(await page.locator(".model-host").innerText(),/WAL record first/);
  assert.match(await page.locator("[data-frame]").innerText(),/Custom input/,"Blocked manual operations must not claim a successful guided phase");
  await route("diagrams");
  await page.locator("#diagram-reset").click();
  await page.locator("#gallery-fig14_3").evaluate(el=>{el.open=true;});
  await page.waitForFunction(()=>document.querySelector("#gallery-fig14_3 .model-host"));
  const pbft=page.locator("#gallery-fig14_3 .model-host");
  await pbft.getByRole("button",{name:"Commit",exact:true}).click();
  await pbft.locator('input[id$="-matching"]').evaluate(el=>{el.value="3";el.dispatchEvent(new Event("input",{bubbles:true}));});
  assert.match(await pbft.innerText(),/Not prepared/);
  assert.match(await pbft.innerText(),/Do not execute/,"Commit counts without preparation must not execute");
  await pbft.getByRole("button",{name:"Prepare",exact:true}).click();
  await pbft.getByRole("button",{name:"Commit",exact:true}).click();
  assert.match(await pbft.innerText(),/Execute x=9/,"Preparation plus enough commits permits the modeled execution");
  // Show two independent copies: IDs and mutable state must not collide.
  await page.evaluate(()=>{
    document.querySelector("#gallery-fig11_6").open=true;
    document.querySelector("#model-5\\.3").open=true;
  });
  await checkDOM("multiple mounted models");
  await page.locator("#diagram-search").fill("no-such-diagram-zzzz");
  assert.match(await page.locator("#diagram-results").textContent(),/^0 \//);
  await page.locator("#diagram-reset").click();
  await page.locator("#diagram-chapter").selectOption("ch14");
  await page.locator("#diagram-kind").selectOption("added");
  assert.equal(await page.locator("#diagram-list details").count(),2);
  await page.locator("#diagram-reset").click();
  await route("lesson/x4");
  assert.equal(await page.getByRole("button",{name:"Next state",exact:true}).count(),0,"Do not expose duplicate legacy step controls");
  assert.equal(await page.locator('[data-playback="next"]').isVisible(),true);
  assert.equal(await page.locator("[data-reset]").isVisible(),false,"Use one visible reset control for a walkthrough");
  const original=await page.locator(".model-host").evaluate(el=>{window.originalHost=el;return el.innerHTML;});
  await page.locator("[data-enlarge]").click();
  assert.equal(await page.locator("#diagram-dialog").evaluate(el=>el.open),true);
  await page.keyboard.press("Escape");
  assert.equal(await page.locator(".model-host").evaluate(el=>el===window.originalHost),true);
  assert.equal(await page.locator(".model-host").innerHTML(),original);
  // Native dialog events use the real browser clock, not the mocked timer clock.
  await page.locator('[data-playback="play"]').click();
  await page.waitForFunction(()=>DBI.test.models.get(document.querySelector("#lesson .model-host")).player.snapshot.index===1);
  await page.locator("[data-enlarge]").click();
  assert.equal(await page.evaluate(()=>DBI.interactions.playing.size),0);
  assert.equal(await page.locator('#diagram-dialog [data-playback="next"]').count(),1);
  await page.locator('#diagram-dialog [data-playback="play"]').click();
  await page.waitForFunction(()=>DBI.test.models.get(document.querySelector("#diagram-dialog .model-host")).player.snapshot.index===2);
  const dialogState=await page.locator("#diagram-dialog .model-host").innerHTML();
  await page.keyboard.press("Escape");
  await page.waitForFunction(()=>!document.getElementById("diagram-dialog").open&&document.querySelector("#lesson .model-host"));
  assert.equal(await page.locator(".model-host").evaluate(el=>el===window.originalHost),true);
  assert.equal(await page.locator(".model-host").innerHTML(),dialogState);
  assert.equal(await page.evaluate(()=>DBI.interactions.playing.size),0);
  const visits=await page.evaluate(()=>DBI.test.getRecord().visited.length);
  await route("map");
  await page.locator("#map-expand").click();
  assert.equal(await page.locator("#map-world [data-node]").count(),185);
  assert.equal(await page.locator("#map-world [data-expand]").count(),53);
  assert.equal(await page.locator("#map-world [hidden]").count(),0);
  await checkDOM("expanded map");
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const overlaps=await page.evaluate(()=>{
    const nodes=[...document.querySelectorAll("#map-world .map-node")].filter(e=>e.getClientRects().length).map(e=>({id:e.dataset.mapId,r:e.getBoundingClientRect()}));
    const overlaps=[];
    for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
      const a=nodes[i],b=nodes[j];
      if(a.r.left<b.r.right-1&&a.r.right>b.r.left+1&&a.r.top<b.r.bottom-1&&a.r.bottom>b.r.top+1)overlaps.push([a.id,b.id]);
    }
    return overlaps;
  });
  assert.deepEqual(overlaps,[],"Mind-map nodes must not overlap");
  await page.locator("#zoom-out").click();await page.locator("#zoom-in").click();await page.locator("#zoom-reset").click();
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  assert.equal(await page.locator("#zoom-label").textContent(),"100%");
  await page.locator("#zoom-fit").click();
  await page.locator("#map-fullscreen").click();await page.keyboard.press("Escape");
  assert.equal(await page.locator("body").evaluate(el=>el.classList.contains("map-fullwindow")),false);
  await page.locator("#map-collapse").click();
  assert.equal(await page.locator("#map-world [data-expand]").first().getAttribute("aria-expanded"),"false");
  await page.locator('#map-world [data-expand="root"]').focus();await page.keyboard.press("ArrowRight");
  assert.equal(await page.locator('#map-world [data-expand="root"]').getAttribute("aria-expanded"),"true");
  await page.keyboard.press("ArrowRight");
  assert.equal(await page.evaluate(()=>document.activeElement.dataset.expand),"part1");
  await page.keyboard.press("ArrowLeft");
  assert.equal(await page.evaluate(()=>document.activeElement.dataset.expand),"root");
  const saved=await page.evaluate(()=>DBI.test.getRecord().expanded);
  await page.reload();
  assert.deepEqual(await page.evaluate(()=>DBI.test.getRecord().expanded),saved);
  assert.equal(await page.evaluate(()=>DBI.test.getRecord().visited.length),visits,"Map exploration must not mark visits");
  await page.locator("#map-overview").click();
  await page.locator('#map-world [data-expand="concept-x4"]').click();
  await page.locator("#map-experiment").click();
  assert.match(await page.locator("#map-inspector .model-host").innerText(),/Durable WAL/);
  await page.locator('#map-inspector [data-playback="next"]').click();
  assert.match(await page.locator("#map-inspector .model-readout").textContent(),/Analysis/);
  await page.locator('#map-inspector [data-playback="play"]').click();
  await page.waitForFunction(()=>DBI.test.models.get(document.querySelector("#map-inspector .model-host")).player.snapshot.index===2);
  assert.equal(await page.locator("#map-inspector").getAttribute("aria-live"),"off","Automatic playback must not announce every map mutation");
  await page.locator('#map-inspector [data-playback="play"]').click();
  assert.equal(await page.locator("#map-inspector").getAttribute("aria-live"),"polite");
  assert.equal(await page.evaluate(()=>DBI.test.getRecord().visited.length),visits,"Map experiments must not mark lesson visits");
  await page.locator("#zoom-reset").click();
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  const viewport=page.locator("#map-viewport");
  await viewport.scrollIntoViewIfNeeded();
  await viewport.evaluate(el=>el.scrollTo(150,150));
  const beforePan=await viewport.evaluate(el=>({x:el.scrollLeft,y:el.scrollTop}));
  const rect=await viewport.boundingBox();
  await page.mouse.move(rect.x+rect.width-20,rect.y+rect.height-20);
  await page.mouse.down();await page.mouse.move(rect.x+rect.width-80,rect.y+rect.height-80);await page.mouse.up();
  const afterPan=await viewport.evaluate(el=>({x:el.scrollLeft,y:el.scrollTop}));
  assert.ok(afterPan.x>beforePan.x||afterPan.y>beforePan.y,"Dragging the map pans the viewport");
  await route("glossary");
  await page.locator("#glossary-search").fill("tombstone");
  assert.match(await page.locator("#glossary-list").innerText(),/older.*snapshots|snapshots.*replica/i);
  // Exact introduced behavior, not just a count of controls.
  await route("lesson/x9");
  await page.locator(".model-host").getByRole("button",{name:"Live G-counter",exact:true}).click();
  await page.locator(".model-host").getByRole("button",{name:"Increment A",exact:true}).click();
  await page.locator(".model-host").getByRole("button",{name:"Increment B",exact:true}).click();
  await page.locator(".model-host").getByRole("button",{name:"Merge both replicas",exact:true}).click();
  const merged=await page.locator(".model-host").innerText();
  await page.locator(".model-host").getByRole("button",{name:"Merge both replicas",exact:true}).click();
  assert.equal(await page.locator(".model-host").innerText(),merged);
  assert.match(merged,/Components \[1,1\]/);
  await route("lesson/x7");
  for(const name of ["All older versions included: no","Old snapshot active: yes","Replicas repaired: no","Grace elapsed: no"])await page.locator(".model-host").getByRole("button",{name,exact:true}).click();
  assert.match(await page.locator(".model-readout").textContent(),/purge ALLOWED/);
  await route("lesson/x1");
  assert.match(await page.locator(".model-readout").textContent(),/Capacity assumes/);
  assert.match(await page.locator(".model-host").innerText(),/F=168/);
  const phi=await page.evaluate(()=>[DBI.math.phi(100,100,25),DBI.math.phi(200,100,25)]);
  assert.ok(Math.abs(phi[0]-Math.log10(2))<1e-6);
  assert.ok(phi[1]>4&&phi[1]<5);
  // All layout widths are checked in one pass; screenshots are batched below.
  for(const width of [320,390,768,1440]) {
    await page.setViewportSize({width,height:1000});
    for(const hash of ["read","lesson/x1","lesson/5.3","map","diagrams","coverage"]) {
      await route(hash);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${hash}: page overflow at ${width}`);
    }
  }
  if(out) {
    for(const [name,width,hash] of [["desktop",1440,"lesson/x4"],["mobile",390,"lesson/x4"],["map",1440,"map"]]) {
      await page.setViewportSize({width,height:1000});await route(hash);
      if(hash==="map")await page.locator("#map-themes").click();
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      await page.screenshot({path:resolve(out,`${name}.png`),fullPage:false});
    }
  }
  const blocked=await browser.newContext();
  await blocked.addInitScript(()=>{
    Object.defineProperty(window,"localStorage",{get(){throw new DOMException("Storage disabled","SecurityError");}});
  });
  const bp=await blocked.newPage();await bp.goto(file);
  assert.equal(await bp.locator("#storage-notice").isVisible(),true);
  assert.match(await bp.locator("#storage-notice").textContent(),/export/i);
  await bp.evaluate(()=>{location.hash="lesson/x12";DBI.test.route();});
  assert.match(await bp.locator("#lesson h2").textContent(),/Raft/);
  await blocked.close();
  assert.deepEqual(errors,[],"Unresolved browser runtime errors");
  assert.deepEqual(requests,[],"Unexpected runtime network dependency");
  console.log(JSON.stringify({lessons:44,diagrams:81,playableModels:57,inputComparisons:comparisons,playbackFrames,propertyChecks:properties,observableStateChanges:states,controlsExercised:controls,svgBoundsFindings:bounds},null,2));
  if(bounds.length)process.exitCode=1;
} finally {await browser.close();}
