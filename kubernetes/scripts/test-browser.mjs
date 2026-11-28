/** Real Chromium checks. Set NODE_PATH to a directory containing playwright. */
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
const require=createRequire(import.meta.url);
let playwrightPath;try{playwrightPath=require.resolve('playwright');}catch{playwrightPath=require.resolve('playwright',{paths:(process.env.NODE_PATH||'').split(path.delimiter).filter(Boolean)});}
const {chromium}=require(playwrightPath);
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const output=process.env.K8S_QA_OUTPUT||'/private/tmp/kubernetes-course-qa';fs.mkdirSync(output,{recursive:true});
const mime={'.html':'text/html','.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.woff2':'font/woff2'};
const server=http.createServer((req,res)=>{const u=new URL(req.url,'http://local');if(!u.pathname.startsWith('/learning/')){res.writeHead(404);return res.end();}let p=path.resolve(root,decodeURIComponent(u.pathname.slice(10)));if(p!==root&&!p.startsWith(root+path.sep)){res.writeHead(403);return res.end();}if(fs.existsSync(p)&&fs.statSync(p).isDirectory())p=path.join(p,'index.html');if(!fs.existsSync(p)){res.writeHead(404);return res.end();}res.setHeader('Content-Type',mime[path.extname(p)]||'text/plain');fs.createReadStream(p).pipe(res);});
await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin=`http://127.0.0.1:${server.address().port}`,base=origin+'/learning/';
const browser=await chromium.launch({headless:true});const page=await browser.newPage({viewport:{width:1365,height:1000},reducedMotion:'reduce'});
const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)errors.push(`${r.status()} ${r.url()}`);});
await page.route('**/*',route=>{if(route.request().url().startsWith(origin)||route.request().url().startsWith('file:'))return route.continue();return route.abort();});
const go=async p=>{await page.goto(base+p,{waitUntil:'load'});};
const result=k=>page.locator(`[data-sim="${k}"] .sim-result`);
const rootSim=k=>page.locator(`[data-sim="${k}"]`);
const number=async(k,f,v)=>{const x=rootSim(k).locator(`[data-field="${f}"]`);await x.fill(String(v));await x.dispatchEvent('change');};
const select=(k,f,v)=>rootSim(k).locator(`[data-field="${f}"]`).selectOption(v);
const tick=(k,f,v)=>rootSim(k).locator(`[data-field="${f}"]`).setChecked(v);
const action=(k,a)=>rootSim(k).locator(`[data-action="${a}"]`).click();
const includes=async(k,t)=>assert.ok((await result(k).innerText()).includes(t),`${k}: expected ${t}`);
let lessonChecks=0,pageChecks=0;
try{
 await go('index.html');await page.locator('a[href="kubernetes/index.html"]').first().click();assert.ok(page.url().endsWith('/kubernetes/index.html'));
 const search=page.locator('[data-lesson-search]');await search.fill('RBAC');assert.equal(await page.locator('[data-lesson-row]:visible').count(),1);await search.fill('zz-no-such-concept');assert.equal(await page.locator('[data-lesson-row]:visible').count(),0);await search.fill('');assert.equal(await page.locator('[data-lesson-row]:visible').count(),58);
 await page.screenshot({path:path.join(output,'course-map-desktop.png'),fullPage:false});
 const map=JSON.parse(fs.readFileSync(path.join(root,'kubernetes/content/course-map.json')));
 for(const l of map.lessons){await go('kubernetes/'+l.url);const trace=page.locator('[data-trace]');assert.equal(await trace.count(),1);assert.equal(await trace.locator('.trace-actor.active').count(),1);for(let i=1;i<4;i++){await trace.getByRole('button',{name:'Next step',exact:true}).click();assert.equal(await trace.locator('.trace-counter').innerText(),`Step ${i+1} of 4`);}assert.equal(await trace.getByRole('button',{name:'Next step',exact:true}).isDisabled(),true);await trace.getByRole('button',{name:'Reset walkthrough'}).click();assert.equal(await trace.locator('.trace-counter').innerText(),'Step 1 of 4');await trace.getByRole('button',{name:'Next step',exact:true}).focus();await page.keyboard.press('ArrowRight');assert.equal(await trace.locator('.trace-counter').innerText(),'Step 2 of 4');lessonChecks++;}
 await go('kubernetes/visual-lab.html');assert.equal(await page.locator('[data-sim]').count(),17);const initial={};for(const k of Object.keys(map.simulators))initial[k]=await result(k).innerText();
 await action('reconcile','lose');await includes('reconcile','1 Ready Pods');await action('reconcile','tick');await includes('reconcile','2 Ready Pods');await number('reconcile','desired',6);await number('reconcile','capacity',2);await includes('reconcile','4 Pending');
 await number('schedule','request',1500);await includes('schedule','0 feasible Nodes');await tick('schedule','tolerate',true);await includes('schedule','1 feasible Nodes');await select('schedule','pool','general');await includes('schedule','0 feasible Nodes');
 await tick('service','bReady',false);await includes('service','selected, excluded from serving');await tick('service','includeWorker',true);await includes('service','Eligible backends: Pod A, Pod C');
 await tick('probes','ready',false);await includes('probes','No liveness restart');await tick('probes','started',false);await tick('probes','live',false);await includes('probes','No liveness restart');
 await includes('policy','Connection blocked');await tick('policy','allowEgress',true);await includes('policy','Connection permitted');await tick('policy','enforced',false);await includes('policy','no protection established');
 await tick('config','projected',true);await includes('config','green');await tick('config','reloaded',true);assert.equal(await result('config').locator('.sim-box').last().innerText(),'Application uses\ngreen');await select('config','mode','environment');assert.equal(await result('config').locator('.sim-box').last().innerText(),'Application uses\nblue');
 await number('resources','request',2000);await includes('resources','Invalid: request exceeds limit');await number('resources','limit',2500);await includes('resources','Insufficient request budget');
 await select('storage','event','pod-replacement');await includes('storage','Lost with old emptyDir');await select('storage','kind','pvc');await includes('storage','Retained under these assumptions');await includes('storage','New Pod UID p2');
 for(let i=0;i<3;i++){await action('rollout','create');await action('rollout','retire');assert.ok(!(await result('rollout').innerText()).includes('2 / 3 minimum'));await action('rollout','ready');await action('rollout','retire');}await includes('rollout','Revision B complete');
 await action('pdb','evict');await includes('pdb','Denied / must wait');const pdbText=await result('pdb').innerText();await action('pdb','evict');assert.equal(await result('pdb').innerText(),pdbText);
 await includes('hpa','3 within [1,6]');await number('hpa','request',200);await includes('hpa','2 within [1,6]');await tick('hpa','metrics',false);await includes('hpa','Blocked; keep 2');
 await number('canary','samples',0);await includes('canary','Hold:');await number('canary','samples',100);await number('canary','errors',3);await includes('canary','Abort:');await number('canary','errors',2);await includes('canary','Eligible for review');await tick('canary','fresh',false);await includes('canary','Hold:');
 await number('quorum','reachable',2);await includes('quorum','No majority');await number('quorum','voters',3);await includes('quorum','Majority available');
 await select('rbac','verb','list');await includes('rbac','No grant matches');await tick('rbac','extraGrant',true);await includes('rbac','Grant matches');
 await includes('slo','40.00');await number('slo','bad',101);await includes('slo','-1.00');
 await select('domains','failed','east');await includes('domains','1; requirement ≥ 2');await select('domains','failed','west');await includes('domains','2; requirement ≥ 2');
 await action('controller','tick');await includes('controller','No child update needed');await action('controller','drift');assert.ok(!(await result('controller').innerText()).includes('No child update needed'));
 for(const k of Object.keys(map.simulators)){await action(k,'reset');assert.equal(await result(k).innerText(),initial[k],`Reset failed: ${k}`);}
 // Invalid numeric input gets a finite bounded result and normalizes on change.
 await number('hpa','request','');assert.equal(await rootSim('hpa').locator('[data-field="request"]').inputValue(),'10');assert.ok(!(await result('hpa').innerText()).includes('NaN'));await action('hpa','reset');
 await page.locator('#rollout').scrollIntoViewIfNeeded();await page.screenshot({path:path.join(output,'rollout-desktop.png'),fullPage:false});
 // Check every public course page for viewport overflow, duplicate IDs and failed resources.
 const files=[];function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,e.name);if(e.isDirectory()&&!['node_modules'].includes(e.name))walk(p);else if(e.isFile()&&e.name.endsWith('.html'))files.push(p);}}walk(path.join(root,'kubernetes'));
 for(const width of [1365,390]){await page.setViewportSize({width,height:900});for(const p of files){await go(path.relative(root,p).split(path.sep).join('/'));const dims=await page.evaluate(()=>({viewport:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,ids:[...document.querySelectorAll('[id]')].map(e=>e.id)}));assert.ok(dims.scroll<=dims.viewport+2,`Horizontal overflow ${p} at ${width}: ${dims.scroll}`);assert.equal(new Set(dims.ids).size,dims.ids.length,`Duplicate ID: ${p}`);pageChecks++;}}
 await go('kubernetes/lessons/0022-scheduling.html');await page.locator('[data-sim]').scrollIntoViewIfNeeded();await page.screenshot({path:path.join(output,'scheduling-mobile.png'),fullPage:false});
 await page.setViewportSize({width:1365,height:1000});await go('kubernetes/lessons/0001-what-kubernetes-does.html');await page.screenshot({path:path.join(output,'lesson-desktop.png'),fullPage:false});
 // Actual keyboard path: skip link is first and targets the focusable reading landmark.
 await page.keyboard.press('Tab');assert.equal(await page.locator(':focus').getAttribute('class'),'skip-link');await page.keyboard.press('Enter');assert.equal(await page.locator(':focus').getAttribute('id'),'main');
 // Direct local-file reading and scripts must work with no server or network.
 await page.goto(pathToFileURL(path.join(root,'kubernetes/visual-lab.html')).href,{waitUntil:'load'});assert.equal(await page.locator('[data-sim] .sim-result').count(),17);await number('hpa','request',200);await includes('hpa','2 within [1,6]');
 const nojs=await browser.newContext({javaScriptEnabled:false,viewport:{width:390,height:900}});const staticPage=await nojs.newPage();await staticPage.goto(base+'kubernetes/lessons/0001-what-kubernetes-does.html');assert.equal(await staticPage.locator('.trace-actor').count(),4);await staticPage.getByText('Read all snapshots as text',{exact:true}).click();assert.ok(await staticPage.getByText('ReplicaSet still targets two',{exact:false}).count());await nojs.close();
 assert.deepEqual(errors,[]);const report={checked_on:'2026-11-28',browser:'Chromium headless',lessonWalkthroughs:lessonChecks,uniqueLiveModels:17,allModelInteractionsAndResets:true,renderedPageViewportChecks:pageChecks,viewports:[1365,390],httpProjectSubpath:true,directFileReading:true,javascriptDisabledText:true,keyboardSkipAndTrace:true,consoleAndResourceErrors:errors,screenshots:fs.readdirSync(output).filter(f=>f.endsWith('.png'))};fs.writeFileSync(path.join(output,'browser-report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
}finally{await browser.close();await new Promise(r=>server.close(r));}
