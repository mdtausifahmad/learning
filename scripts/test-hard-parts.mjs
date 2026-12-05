// PLAYWRIGHT_MODULE may point to a session-local Playwright installation.
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {readFile, mkdir} from "node:fs/promises";
import {resolve, dirname} from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";

const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const root=resolve(dirname(fileURLToPath(import.meta.url)),"..");
const file=pathToFileURL(resolve(root,process.env.BOOK_GUIDE || "books/software-architecture-the-hard-parts.html")).href;
const output=process.env.BOOK_TEST_OUTPUT;
if (output) await mkdir(output,{recursive:true});
const browser=await chromium.launch({headless:true});
const errors=[];
let states=0,inputs=0;
try {
  const context=await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:"reduce"});
  const requests=[];
  await context.route("**/*",route=>{
    if (route.request().url().startsWith("file:")) route.continue();
    else {requests.push(route.request().url());route.abort();}
  });
  const page=await context.newPage();
  page.on("pageerror",error=>errors.push(error.message));
  await page.goto(file);
  await page.waitForFunction(()=>window.guideReady);
  const inventory=await page.evaluate(()=>({
    chapters:BookStudy.chapters.map(c=>({num:c.num,lesson:c.lesson,topics:c.topics.map(t=>t.title)})),
    models:BookStudy.models.map(m=>({id:m.id,frames:m.frames?.length || 0,ranges:Object.keys(m.ranges || {})})),
    lessons:CONCEPTS.map(c=>c.id),
    gallery:Atlas.FIGURES.map(f=>f.id),
    ideas:[...Guide.nodes.values()].filter(n=>n.kind==="idea").length
  }));
  await page.getByRole("button",{name:"Book coverage",exact:true}).click();
  assert.equal(await page.locator("#book-chapter-coverage").evaluate(el=>el.open),true);
  assert.deepEqual(await page.evaluate(()=>appState.visited),[],"coverage browsing is not lesson progress");
  assert.deepEqual(inventory.chapters.map(c=>c.num),Array.from({length:15},(_,i)=>i+1),"all source chapters");
  assert.equal(new Set(inventory.lessons).size,inventory.lessons.length);
  assert.equal(new Set(inventory.gallery).size,inventory.gallery.length);
  const boundaries=await page.evaluate(()=>[
    BookStudy.quantumFrame({database:0,synchronous:0,release:0}).title,
    BookStudy.quantumFrame({database:1,synchronous:0,release:0}).title,
    BookStudy.quantumFrame({database:0,synchronous:1,release:0}).title
  ]);
  assert.deepEqual(boundaries,["3 independent boundary candidates","1 independent boundary candidate","2 independent boundary candidates"]);
  assert.equal(await page.evaluate(()=>BookStudy.replicaFrame({lag:5}).results[0][1]),2,"replica receives update exactly at read time");
  assert.equal(await page.evaluate(()=>BookStudy.replicaFrame({lag:6}).results[0][1]),1,"one second beyond deadline is stale");
  assert.equal(await page.evaluate(()=>BookStudy.payloadFrame({fields:1}).results[1][1]),"no","shrinking below required fields breaks the contract");
  assert.equal(await page.evaluate(()=>BookStudy.payloadFrame({fields:2}).results[2][1]),"0%","minimal complete payload has no unused fields");
  const originalSource=process.env.BOOK_ORIGINAL;
  if (originalSource) {
    const original=await readFile(originalSource,"utf8");
    const oldIds=[...original.matchAll(/id: `((?:c\d+_\d+)|(?:fig-\d+-\d+))`/g)].map(m=>m[1]);
    for (const id of oldIds) assert.ok([...inventory.lessons,...inventory.gallery].includes(id),`preserve ${id}`);
  }
  async function checkDOM(label) {
    const result=await page.evaluate(()=>{
      const ids=[...document.querySelectorAll("[id]")].map(el=>el.id);
      const duplicate=ids.filter((id,i)=>ids.indexOf(id)!==i);
      const broken=[...document.querySelectorAll("[for],[aria-controls],[aria-labelledby]")].flatMap(el=>["for","aria-controls","aria-labelledby"].flatMap(attr=>(el.getAttribute(attr)||"").split(/\s+/).filter(Boolean).filter(id=>!document.getElementById(id)).map(id=>`${attr}:${id}`)));
      const clipped=[];
      for (const svg of document.querySelectorAll(".source-model svg")) {
        if (!svg.getClientRects().length) continue;
        const vb=svg.viewBox.baseVal;
        for (const text of svg.querySelectorAll("text")) {
          const b=text.getBBox();
          if (b.x<vb.x-2 || b.y<vb.y-2 || b.x+b.width>vb.x+vb.width+2 || b.y+b.height>vb.y+vb.height+2) clipped.push(text.textContent);
        }
      }
      return {duplicate,broken,clipped};
    });
    assert.deepEqual(result.duplicate,[],`${label}: duplicate IDs`);
    assert.deepEqual(result.broken,[],`${label}: invalid control references`);
    assert.deepEqual(result.clipped,[],`${label}: clipped SVG labels`);
  }
  // Opening all destinations also catches new lessons missing map/search metadata.
  for (const id of inventory.lessons) {
    await page.evaluate(id=>Guide.lesson(id),id);
    assert.ok(await page.locator("#main-stage h2").textContent());
    assert.ok(await page.locator("#diagram-mount svg, #diagram-mount input, #diagram-mount button").count(),`${id}: interactive learning destination`);
    await checkDOM(id);
  }
  await page.evaluate(()=>{appState.visited=[];appState.quizAnswers={};persistState();Guide.show("atlas");Atlas.reset();});
  const legacy=await page.evaluate(()=>Atlas.controls);
  for (const [id,[,setter,values]] of Object.entries(legacy)) {
    await page.evaluate(id=>Atlas.open(id),id);
    for (const value of values) {
      await page.evaluate(([setter,value])=>Atlas[setter](value),[setter,value]);
      assert.ok((await page.locator("#atlas-detail-model").textContent()).trim(),`${id}: preserved model content`);
      await checkDOM(`${id}: ${value}`);
    }
    await page.evaluate(()=>Atlas.open("fig-12-8"));
    const sagaRows=await page.locator("#atlas-detail-model tbody tr").evaluateAll(rows=>rows.map(row=>[...row.querySelectorAll("td")].slice(3).map(td=>td.textContent.trim())));
    assert.deepEqual(sagaRows,[
      ["Very high","Low","Low","Very low"],["High","High","Low","Low"],
      ["High","Very low","Medium","High"],["Medium","Low","Medium","High"],
      ["High","High","Low","Low"],["Medium","Very high","Low","Medium"],
      ["Low","Low","High","High"],["Very low","High","High","Very high"]
    ],"source saga ratings, not merely a qualitative disclaimer over incorrect values");
    await page.evaluate(()=>Atlas.close());
    await page.waitForFunction(()=>!document.getElementById("atlas-detail-content").childNodes.length);
    await page.evaluate(()=>Atlas.close());
    await page.waitForFunction(()=>!document.getElementById("atlas-detail-content").childNodes.length);
  }
  for (const item of inventory.models) {
    await page.evaluate(id=>Atlas.open(`book-${id}`),item.id);
    const host=page.locator("#atlas-detail-content .source-model");
    for (let i=0;i<item.frames;i++) {
      const previous=await host.locator(".book-model-output").innerHTML();
      await host.locator(".model-choices button").nth(i).click();
      assert.equal(await host.locator(".model-choices button").nth(i).getAttribute("aria-pressed"),"true");
      if (i>0) assert.notEqual(await host.locator(".book-model-output").innerHTML(),previous,`${item.id}: actual state/relationship changes`);
      await checkDOM(`${item.id} state ${i}`);states++;
    }
    for (const key of item.ranges) for (const end of ["min","max","min"]) {
      const result=await host.locator(`input[id$="-${key}"]`).evaluate((el,end)=>{
        el.focus();el.value=el.getAttribute(end);el.dispatchEvent(new Event("input",{bubbles:true}));
        return {retained:el===document.activeElement&&el.isConnected,value:el.value,expected:el.getAttribute(end)};
      },end);
      assert.equal(result.retained,true,`${item.id}: preserve active range input`);
      assert.equal(result.value,result.expected);
      inputs++;await checkDOM(`${item.id} ${key} ${end}`);
    }
    await host.getByRole("button",{name:"Reset model",exact:true}).click();
    assert.equal(await page.evaluate(id=>BookStudy.settings(BookStudy.models.find(m=>m.id===id)).step,item.id),0);
    await page.evaluate(()=>Atlas.close());
    await page.waitForFunction(()=>!document.getElementById("atlas-detail-content").childNodes.length);
  }
  assert.deepEqual(await page.evaluate(()=>appState.visited),[],"atlas exploration is not lesson progress");
  await page.locator("#atlas-search").fill("no-such-architectural-model");
  await page.locator("#atlas-search").dispatchEvent("input");
  assert.equal(await page.locator(".atlas-empty").count(),1);
  await page.getByRole("button",{name:"Reset all filters",exact:true}).click();
  assert.equal(await page.locator(".atlas-card").count(),inventory.gallery.length);
  for (const ch of inventory.chapters) {
    await page.selectOption("#atlas-chapter",String(ch.num));
    assert.ok(await page.locator(".atlas-card").count(),`chapter ${ch.num} gallery`);
    assert.ok(await page.locator(".atlas-card").evaluateAll((els,num)=>els.every(e=>e.querySelector(".atlas-chapter").textContent.startsWith(`Chapter ${num} ·`)),ch.num));
  }
  await page.evaluate(()=>Atlas.reset(12));
  const enlarge=page.locator('[data-source-id="book-forward-recovery"] .atlas-card-head button');
  await enlarge.click();
  assert.equal(await page.locator("#atlas-detail").evaluate(el=>el.open),true);
  await page.keyboard.press("Escape");
  await page.waitForFunction(()=>!document.getElementById("atlas-detail-content").childNodes.length);
  assert.equal(await enlarge.evaluate(el=>el===document.activeElement),true,"detail restores initiating control focus");
  await page.evaluate(()=>{Atlas.reset();Guide.show("map");Guide.mapExpansion("all");});
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  for (const id of inventory.lessons) assert.ok(await page.locator(`#map-button-${id}`).count(),`${id}: mind-map destination`);
  assert.equal(await page.locator("#map-world .map-node").count(),1+6+inventory.lessons.length+inventory.ideas,"complete hierarchy");
  assert.deepEqual(await page.evaluate(()=>appState.visited),[],"map exploration is not lesson progress");
  await page.evaluate(()=>Guide.mapRepresentation("outline"));
  for (const ch of inventory.chapters) assert.ok((await page.locator("#map-outline").textContent()).includes(ch.topics[0]));
  await page.evaluate(()=>{Guide.mapRepresentation("visual");Guide.zoomTo(.75);Guide.fit();Guide.fullwindow();});
  await page.keyboard.press("Escape");
  assert.equal(await page.locator("#map-shell").evaluate(el=>el.classList.contains("is-fullwindow")),false);
  await page.evaluate(()=>{Guide.mapExpansion("all");Guide.zoomTo(1);});
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
  await page.locator("#map-viewport").scrollIntoViewIfNeeded();
  const point=await page.evaluate(()=>{
    const v=document.getElementById("map-viewport");v.scrollLeft=100;v.scrollTop=100;
    const b=v.getBoundingClientRect();
    for (const y of [25,75,125,175]) for (const x of [25,75,125,175]) {
      const px=b.right-x,py=b.top+y,el=document.elementFromPoint(px,py);
      if (el&&v.contains(el)&&!el.closest("button,a,input,select")) return {x:px,y:py,left:v.scrollLeft,top:v.scrollTop};
    }
    throw new Error("No blank panning area");
  });
  await page.mouse.move(point.x,point.y);await page.mouse.down();
  await page.mouse.move(point.x-40,point.y-40);await page.mouse.up();
  assert.ok(await page.locator("#map-viewport").evaluate((el,p)=>el.scrollLeft>p.left||el.scrollTop>p.top,point),"pointer panning changes actual scroll position");
  await page.evaluate(()=>Guide.mapExpansion("none"));
  await page.locator("#map-button-book").focus();await page.keyboard.press("ArrowRight");
  assert.ok(await page.evaluate(()=>Guide.expanded.has("book")),"keyboard expands a branch");
  const newLesson=inventory.chapters[0].lesson;
  await page.evaluate(id=>{Guide.lesson(id);answerQuiz(id,0,0);},newLesson);
  assert.ok(await page.locator(".quiz-feedback").count());
  const beforeReload=await page.evaluate(()=>({visited:appState.visited,answers:appState.quizAnswers,expanded:[...Guide.expanded]}));
  const modelBefore=await page.evaluate(id=>{
    BookStudy.change(id,"step",1);
    return appState.diagramState.bookModels[id];
  },inventory.models.find(m=>m.frames>1).id);
  await page.reload();await page.waitForFunction(()=>window.guideReady);
  assert.deepEqual(await page.evaluate(()=>({visited:appState.visited,answers:appState.quizAnswers,expanded:[...Guide.expanded]})),beforeReload,"saved lessons/quizzes/map restore");
  assert.deepEqual(await page.evaluate(id=>appState.diagramState.bookModels[id],inventory.models.find(m=>m.frames>1).id),modelBefore,"new source model restores");
  assert.ok(await page.evaluate(()=>{
    try {BookStudy.validateModels({unknown:{step:0}});return false;} catch {return true;}
  }),"reject unknown source-model backup");
  // Old backups omit bookModels; preserve their existing lesson/quiz/map records.
  await page.evaluate(()=>{
    const saved=JSON.parse(localStorage.getItem(Guide.keys.lesson));
    delete saved.diagramState.bookModels;
    localStorage.setItem(Guide.keys.lesson,JSON.stringify(saved));
  });
  await page.reload();await page.waitForFunction(()=>window.guideReady);
  assert.deepEqual(await page.evaluate(()=>appState.visited),beforeReload.visited,"pre-enhancement progress remains compatible");
  await page.evaluate(id=>BookStudy.change(id,"step",1),inventory.models.find(m=>m.frames>1).id);
  const downloadPromise=page.waitForEvent("download");
  await page.evaluate(()=>Guide.exportProgress());
  const backup=JSON.parse(await readFile(await (await downloadPromise).path(),"utf8"));
  assert.ok(backup.lessons.diagramState.bookModels,"export contains new model state");
  const invalid=structuredClone(backup);
  invalid.lessons.diagramState.bookModels.unknown={step:0};
  await page.locator("#progress-import").setInputFiles({name:"invalid.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(invalid))});
  await page.waitForFunction(()=>document.getElementById("backup-status").textContent.startsWith("Nothing imported:"));
  assert.deepEqual(await page.evaluate(()=>appState.visited),backup.lessons.visited,"invalid import is atomic");
  await page.locator("#progress-import").setInputFiles({name:"progress.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(backup))});
  await page.waitForFunction(()=>document.getElementById("backup-status").textContent.startsWith("Progress imported."));
  assert.deepEqual(await page.evaluate(()=>appState.diagramState.bookModels),backup.lessons.diagramState.bookModels,"export/import round trip");
  await page.evaluate(()=>openGlossaryModal());
  await page.fill("#glossary-search","stamp");
  assert.equal(await page.locator(".glossary-item").count(),1);
  await page.keyboard.press("Escape");
  await page.evaluate(()=>Guide.toggleTheme());
  assert.equal(await page.locator("html").getAttribute("data-theme"),"dark");
  await page.evaluate(()=>Guide.toggleTheme());
  for (const width of [320,390,768,1440]) {
    await page.setViewportSize({width,height:1000});
    await page.evaluate(id=>Guide.lesson(id),inventory.chapters[5].lesson);
    await checkDOM(`width ${width}`);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`page overflow at ${width}`);
    if (output && [390,1440].includes(width)) await page.screenshot({path:resolve(output,`hard-parts-${width}.png`),fullPage:true});
    for (const view of ["atlas","map"]) {
      await page.evaluate(view=>Guide.show(view),view);
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${view} page overflow at ${width}`);
    }
  }
  const denied=await browser.newContext();
  await denied.addInitScript(()=>Object.defineProperty(window,"localStorage",{get(){throw new DOMException("Blocked","SecurityError");}}));
  const restricted=await denied.newPage();
  restricted.on("pageerror",error=>errors.push(error.message));
  await restricted.goto(file);await restricted.waitForFunction(()=>window.guideReady);
  assert.ok(await restricted.locator("#storage-warning").isVisible(),"storage failure is visible");
  await restricted.evaluate(id=>Guide.lesson(id),newLesson);
  assert.ok(await restricted.locator("#diagram-mount svg").count(),"works without storage");
  await denied.close();
  const libraryPage=await context.newPage();
  libraryPage.on("pageerror",error=>errors.push(error.message));
  await libraryPage.goto(pathToFileURL(resolve(root,"books/software-architecture-the-hard-parts.html")).href);
  await libraryPage.waitForFunction(()=>window.guideReady);
  assert.equal(await libraryPage.locator(".page-navigation").count(),2,"companion has top/bottom shared navigation");
  assert.equal(await libraryPage.locator("#page-top").count(),1);
  assert.equal(await libraryPage.locator("main").count(),1);
  assert.equal(await libraryPage.locator(".skip-link").getAttribute("href"),"#main-stage");
  const localLinks=await libraryPage.locator(".page-navigation a").evaluateAll(links=>links.map(a=>a.href));
  for (const href of localLinks) {
    const url=new URL(href),fragment=decodeURIComponent(url.hash.slice(1));url.hash="";
    assert.equal(url.protocol,"file:","shared navigation stays local");
    const destination=await readFile(fileURLToPath(url),"utf8");
    if (fragment) assert.ok(destination.includes(`id="${fragment}"`)||destination.includes(`id='${fragment}'`),`navigation anchor ${fragment}`);
  }
  assert.deepEqual(requests,[],"standalone guide makes no external requests");
  assert.deepEqual(errors,[],"no browser runtime errors");
  console.log(JSON.stringify({chapters:inventory.chapters.length,lessons:inventory.lessons.length,models:inventory.gallery.length,sourceModelStates:states,rangeInputs:inputs,ideas:inventory.ideas,offline:true,storageFailureHandled:true,companionNavigation:true}));
} finally {
  await browser.close();
}
