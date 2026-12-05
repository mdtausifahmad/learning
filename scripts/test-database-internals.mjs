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
let states=0,controls=0;
try {
  const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:"reduce"});
  await context.route("**/*",route=>{
    if(route.request().url().startsWith("file:"))route.continue();
    else {requests.push(route.request().url());route.abort();}
  });
  const page=await context.newPage();
  page.on("pageerror",e=>errors.push(e.message));
  await page.goto(file);
  const inventory=await page.evaluate(()=>DBI.inventory);
  assert.equal(inventory.lessons.length,44);
  assert.equal(inventory.diagrams.length,81);
  const raw=await readFile(resolve(root,"books/sources/database-internals/figures.html.txt"),"utf8");
  const sourceRenderers=[...raw.matchAll(/renderer: '([^']+)'/g)].map(m=>m[1]);
  assert.equal(sourceRenderers.length,37);
  assert.deepEqual(inventory.diagrams.filter(d=>d.kind==="gallery").map(d=>d.model),sourceRenderers);
  async function route(hash) {
    await page.evaluate(hash=>{if(location.hash===`#${hash}`)DBI.test.route();else location.hash=hash;},hash);
    await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  }
  async function checkDOM(label) {
    const found=await page.evaluate(()=>{
      const ids=[...document.querySelectorAll("[id]")].map(e=>e.id);
      const duplicates=ids.filter((id,i)=>ids.indexOf(id)!==i);
      const broken=[...document.querySelectorAll("[for],[aria-controls],[aria-labelledby]")].flatMap(el=>["for","aria-controls","aria-labelledby"].flatMap(a=>(el.getAttribute(a)||"").split(" ").filter(Boolean).filter(id=>!document.getElementById(id)).map(id=>`${a}:${id}`)));
      const clipped=[];
      for(const svg of document.querySelectorAll(".model-host svg")) {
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
  const original=await page.locator(".model-host").evaluate(el=>{window.originalHost=el;return el.innerHTML;});
  await page.locator("[data-enlarge]").click();
  assert.equal(await page.locator("#diagram-dialog").evaluate(el=>el.open),true);
  await page.keyboard.press("Escape");
  assert.equal(await page.locator(".model-host").evaluate(el=>el===window.originalHost),true);
  assert.equal(await page.locator(".model-host").innerHTML(),original);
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
  await page.locator("#map-inspector .model-host").getByRole("button",{name:"Next state",exact:true}).click();
  assert.match(await page.locator("#map-inspector .model-readout").textContent(),/Analysis/);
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
  console.log(JSON.stringify({lessons:44,diagrams:81,observableStateChanges:states,controlsExercised:controls,svgBoundsFindings:bounds},null,2));
  if(bounds.length)process.exitCode=1;
} finally {await browser.close();}
