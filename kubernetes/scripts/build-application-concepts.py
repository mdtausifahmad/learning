"""Build Concepts 08-12 as separate native frames; never replace the live canvas."""

import base64
import hashlib
import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind, x, y, w, h, **extra):
    n = len(elements)
    e = dict(id=f"k8s{NUMBER:02}-{n:03}", type=kind, x=X+x, y=Y+y, width=w, height=h,
             angle=0, strokeColor=INK, backgroundColor="transparent", fillStyle="solid",
             strokeWidth=1.6, strokeStyle="solid", roughness=0, opacity=100,
             groupIds=[], frameId=FRAME, roundness=None, seed=93000+n,
             version=1, versionNonce=132000+n, isDeleted=False, boundElements=None,
             updated=1795273200000, link=None, locked=False)
    e.update(extra)
    elements.append(e)
    return e


def box(x, y, w, h, fill="transparent", color=INK):
    return base("rectangle", x, y, w, h, backgroundColor=fill,
                strokeColor=color, roundness={"type": 3})


def text(x, y, value, size=24, color=INK, width=500):
    return base("text", x, y, width, len(value.splitlines())*size*1.25,
                text=value, originalText=value, fontSize=size, fontFamily=5,
                textAlign="left", verticalAlign="top", containerId=None,
                autoResize=False, lineHeight=1.25, strokeColor=color)


def arrow(points, color=BLUE, both=False, dashed=False):
    x, y = points[0]
    return base("arrow", x, y, max(a for a, b in points)-min(a for a, b in points),
                max(b for a, b in points)-min(b for a, b in points),
                points=[[a-x, b-y] for a, b in points], startBinding=None, endBinding=None,
                startArrowhead="arrow" if both else None, endArrowhead="arrow",
                strokeColor=color, strokeWidth=2,
                strokeStyle="dashed" if dashed else "solid", elbowed=False)


def icon(name, x, y, size=52):
    data = (ROOT / f"diagrams/icons/{name}.svg").read_bytes()
    fid = hashlib.sha1(data).hexdigest()
    files[fid] = dict(id=fid, mimeType="image/svg+xml", created=1795273200000,
                      dataURL="data:image/svg+xml;base64,"+base64.b64encode(data).decode())
    return base("image", x, y, size, size, fileId=fid, status="saved", scale=[1, 1], crop=None)


previous = json.loads((ROOT / "diagrams/backups/before-concepts-08-12.excalidraw").read_text())
last = max((e for e in previous['elements'] if e['type'] == 'frame'), key=lambda e: e['y'])
X, Y = last['x'], last['y'] + last['height'] + 100
combined, combined_files = [], {}


def begin(number, slug, name, title, subtitle, problem, context, locator):
    global NUMBER, FRAME, elements, files, SLUG
    NUMBER, SLUG = number, slug
    FRAME = f"k8s-concept-{number:02}-{slug}"
    elements, files = [], {}
    f = base('frame', 0, 0, 1640, 1800, name=name, frameId=None)
    f['id'] = FRAME
    text(55, 30, title, 39, width=1530)
    text(55, 88, subtitle, 24, width=1530)
    box(55, 143, 1530, 124, '#f6f7f9', '#8d99a8')
    text(78, 160, '1 · PROBLEM   '+problem, 27, '#253347', 1480)
    text(78, 211, context, 22, width=1480)
    box(55, 296, 1530, 55, '#f6f7f9', '#d7dce3')
    text(78, 312, 'LOCATOR   '+locator, 22, width=1480)


def finish(mechanisms, trades, prediction, next_text, source_text):
    global Y
    text(55, 1055, '3 · HOW IT WORKS   Separate the record, the actor, and the effect.', 25, width=1530)
    for x, (title, body) in zip((55,590,1125), mechanisms):
        box(x, 1100, 460, 150, '#f6f7f9', '#8d99a8')
        heading = '\n'.join(textwrap.wrap(title, 36))
        text(x+20, 1117, heading, 22, '#253347', 420)
        heading_lines = len(heading.splitlines())
        wrapped = '\n'.join(
            line for paragraph in body.splitlines()
            for line in (textwrap.wrap(paragraph, 42) or [''])
        )
        text(x+20, 1117 + heading_lines * 27.5 + 6, wrapped, 18, width=420)
    text(55, 1270, '4 · TRADEOFF → RELATED CONCEPT   What does this leave unsolved?', 25, width=1530)
    for x, (title, body) in zip((55,590,1125), trades):
        box(x, 1315, 460, 150, '#f6f7f9', '#8d99a8')
        heading = '\n'.join(textwrap.wrap(title, 36))
        text(x+20, 1332, heading, 21, '#253347', 420)
        heading_lines = len(heading.splitlines())
        wrapped = '\n'.join(
            line for paragraph in body.splitlines()
            for line in (textwrap.wrap(paragraph, 42) or [''])
        )
        text(x+20, 1332 + heading_lines * 26.25 + 6, wrapped, 18, width=420)
    box(55, 1500, 1530, 110, '#f6f7f9', '#8d99a8')
    text(78, 1517, '5 · PREDICT BEFORE YOU RUN THE LAB', 25, width=1480)
    text(78, 1565, prediction, 22, width=1480)
    text(55, 1665, 'NEXT: '+next_text, 23, '#253347', 1530)
    text(55, 1730, 'Official: '+source_text, 16, '#617080', 1530)
    scene = dict(type='excalidraw', version=2, source='https://excalidraw.com', elements=elements,
                 appState=dict(viewBackgroundColor='#ffffff', gridSize=None), files=files)
    assert len({e['id'] for e in elements}) == len(elements)
    assert all(e['fontFamily'] == 5 for e in elements if e['type']=='text')
    for e in elements[1:]:
        assert e['frameId']==FRAME
        assert X<=e['x'] and Y<=e['y'],e['id']
        assert e['x']+e['width']<=X+1640,e['id']
        assert e['y']+e['height']<=Y+1800,e['id']
    (ROOT/f'diagrams/{NUMBER:02}-{SLUG}.excalidraw').write_text(json.dumps(scene,indent=2))
    combined.extend(elements); combined_files.update(files)
    print(f'{NUMBER:02} {SLUG}: {len(elements)} elements')
    Y += 1900


begin(8, 'namespaces', '08 · Namespaces — scope names, share a cluster',
      'Namespaces: separate names inside a shared cluster',
      'A logical scope for API objects and policy attachment — with shared infrastructure underneath.',
      'Development and production both need an object named web.',
      'Name prefixes require conventions. Namespaces give namespaced resources an explicit, API-enforced scope.',
      'Cluster → API resources → namespace / resource / name; Pods still execute on Nodes')
text(55, 387, '2 · LOGICAL SCOPE AND PHYSICAL PLACEMENT ARE DIFFERENT', 26, BLUE, 1530)
box(660, 438, 320, 75, PB, BLUE); icon('api',675,453,43)
text(732,455,'Shared API server',25,BLUE,230)
for x, ns, podname in [(75,'visual-dev','web-dev-…'),(995,'visual-prod','web-prod-…')]:
    box(x,560,570,225,PB,BLUE)
    text(x+22,577,'Namespace: '+ns,28,BLUE,525)
    icon('deploy',x+24,636,47)
    text(x+90,638,'Deployment / web',28,BLUE,445)
    text(x+24,704,'Pod object: '+podname,23,PURPLE,520)
    text(x+24,750,'Same kind + name, different namespace.',20,width=520)
arrow([(655,476),(360,476),(360,554)],both=True)
arrow([(985,476),(1280,476),(1280,554)],both=True)
box(465,855,710,130,PG,GREEN);icon('node',485,874,48)
text(548,871,'Shared Node / kubelet / runtime',27,GREEN,600)
text(490,930,'Pods from both namespaces can run on this Node.',22,width=655)
arrow([(360,791),(360,921),(459,921)],GREEN,dashed=True)
arrow([(1280,791),(1280,921),(1181,921)],GREEN,dashed=True)
text(75,819,'possible placement',18,GREEN,330)
text(1240,819,'possible placement',18,GREEN,330)
finish([
    ('Namespaced address','visual-dev / deployments / web\nvisual-prod / deployments / web'),
    ('Scope has limits','Nodes, PVs and Namespaces themselves\nare cluster-scoped resources.'),
    ('Choose the request target','Context supplies a namespace default.\nAn explicit -n selects this operation.'),
], [
    ('Organization ≠ isolation','→ RBAC for authorization\n→ NetworkPolicy for allowed traffic'),
    ('Shared capacity + failures','→ quotas / limits for resource policy\n→ separate clusters for stronger boundaries'),
    ('Coarse grouping','→ labels for overlapping dimensions\nOne object belongs to one namespace.'),
], 'Can visual-dev/web and visual-prod/web coexist? Does that stop their Pods sharing a Node or communicating?',
'LABELS & SELECTORS · Query overlapping groups inside the scope.',
'Namespaces · Share a Cluster with Namespaces · RBAC · NetworkPolicy · Resource Quotas.')

begin(9, 'labels-selectors', '09 · Labels & selectors — query sets, connect resources',
      'Labels & selectors: describe objects, choose a set',
      'Names identify individual objects; label queries follow a changing collection.',
      'Pod names change. How do we keep finding the right application instances?',
      'A maintained list of names becomes stale. Labels attach dimensions; selectors describe membership rules.',
      'API object metadata.labels ← selector query; controllers interpret selected sets')
text(55,387,'2 · ONE NAMESPACE, THREE PODS, ONE QUERY',26,INK,1530)
box(210,440,1220,85,PB,BLUE)
text(235,458,'app=selector-sample, environment in (dev,staging)',28,BLUE,1170)
text(235,497,'Comma means AND; values inside in (...) offer alternatives for that key.',18,width=1170)
for x,name,env,tier,yes in [(55,'sample-a','dev','frontend',True),(590,'sample-b','staging','backend',True),(1125,'sample-c','<missing>','frontend',False)]:
    fill,color=('#f6f7f9','#657285')
    box(x,635,460,235,fill,color);icon('pod',x+20,653,47)
    text(x+85,655,name,29,color,350)
    text(x+20,714,'app: selector-sample\nenvironment: '+env+'\ntier: '+tier,23,width=420)
    text(x+20,828,'MATCH' if yes else 'NO MATCH · key is missing',24,color,420)
arrow([(610,531),(285,531),(285,629)],'#657285')
arrow([(820,531),(820,629)],'#657285')
text(1165,562,'environment in (...)\nrequires a matching value',20,'#253347',380)
box(55,915,1530,90,'#f6f7f9','#8d99a8')
text(78,930,'Selection ≠ ownership. ownerReferences records the managing relationship.',25,BLUE,1480)
text(78,973,'Deployment metadata.labels and Pod-template labels are different locations; change the intended object.',20,width=1480)
finish([
    ('Labels describe','metadata.labels: key/value dimensions\nOne object can match several queries.'),
    ('Selectors choose','AND requirements; resource-specific syntax.\n!= and notin can match absent keys.'),
    ('Consumers decide the effect','kubectl filters; ReplicaSets reconcile;\nworkload controllers maintain owned Pods.'),
], [
    ('Mutable membership','→ stable selector keys + validation\nA relabel can change control or routing.'),
    ('Broad / overlapping selection','→ precise selectors + owner references\nAvoid competing workload controllers.'),
    ('Not every field is a label','→ annotations for non-selecting metadata\n→ namespaces / policy for other boundaries'),
], 'Which Pods match environment!=dev? What if a Pod has no environment label? Does matching imply ownership?',
'DEPLOYMENTS & REPLICASETS · Turn selected membership into controlled replica and revision management.',
'Labels and Selectors · Annotations · ReplicaSet · Deployments.')

begin(10, 'deployments-replicasets', '10 · Deployments & ReplicaSets — revisions and replica control',
      'Deployments & ReplicaSets: change a replicated workload',
      'Two control loops solve different problems: how many Pods, and which Pod template.',
      'A deleted Pod needs replacing; a template change needs a controlled transition.',
      'Bare Pods need an external owner. A ReplicaSet maintains a set; a Deployment coordinates template revisions.',
      'Deployment controller → ReplicaSets; ReplicaSet controller → Pods; scheduler + kubelet execute')
text(55,387,'2 · AN ILLUSTRATIVE ROLLOUT SNAPSHOT · counts vary with strategy and progress',26,INK,1530)
box(535,440,570,125,PB,BLUE);icon('deploy',555,460,51)
text(625,457,'Deployment / web',29,BLUE,450)
text(558,516,'desired replicas: 3 · template revision B',23,width=520)
for x,title,detail in [(150,'ReplicaSet A','old template · target: 1'),(945,'ReplicaSet B','new template · target: 2')]:
    box(x,665,540,110,PB,BLUE);icon('rs',x+18,681,49)
    text(x+85,682,title,28,BLUE,430)
    text(x+20,734,detail,23,width=495)
arrow([(670,571),(670,615),(420,615),(420,659)])
arrow([(970,571),(970,615),(1215,615),(1215,659)])
text(570,630,'Deployment controller adjusts RS targets',18,BLUE,570)
for x,name,rev in [(215,'Pod A1','A'),(880,'Pod B1','B'),(1230,'Pod B2','B')]:
    box(x,865,290,105,PP,PURPLE);icon('pod',x+16,881,43)
    text(x+75,881,name,25,PURPLE,200)
    text(x+20,933,'template '+rev,20,width=250)
arrow([(420,781),(420,815),(360,815),(360,859)])
arrow([(1215,781),(1215,820),(1025,820),(1025,859)])
arrow([(1215,820),(1375,820),(1375,859)])
text(55,1000,'Owner references link these objects. Selectors + pod-template-hash separate the managed Pod sets.',21,'#617080',1530)
finish([
    ('ReplicaSet loop','Create / delete owned Pods toward target.\nReplacement Pod gets a new UID.'),
    ('Deployment loop','Coordinate old/new ReplicaSet targets.\nA template change triggers a rollout.'),
    ('Scaling ≠ template change','Changing replicas changes the target.\nIt does not create a template revision.'),
], [
    ('Progress can stall','→ conditions, Pod events and probes\nAn accepted update is not availability.'),
    ('Transition needs capacity','→ surge / unavailability budgets\n→ resource and disruption planning'),
    ('Pod replicas do not define data','→ StatefulSets / Jobs where appropriate\n→ external state and compatibility design'),
], 'Delete one Pod: which controller replaces it? Change a template annotation: why can a new ReplicaSet appear?',
'POD LIFECYCLE · Separate object identity, process restarts, phase, and termination.',
'Deployments · ReplicaSet · Deployment API · Pods. Rollout snapshot is a teaching example.')

begin(11, 'pod-lifecycle', '11 · Pod lifecycle — identity, phases & termination',
      'Pod lifecycle: an object outlives some container attempts',
      'Read identity, phase, container state and conditions as separate evidence.',
      'kubectl shows Running, CrashLoopBackOff, or Terminating. What actually changed?',
      'A single status word hides scheduling, execution, retries, and deletion. Inspect the right layer of state.',
      'Pod object in API ↔ scheduler / node binding ↔ kubelet + runtime ↔ container attempts')
text(55,387,'2 · POD PHASE IS A COARSE SUMMARY · one Pod UID; common transitions below',26,INK,1530)
for x,y,w,title,body,fill,color in [
    (55,485,360,'Pending','Accepted; setup / scheduling /\nimage preparation may be pending.',PB,BLUE),
    (565,485,360,'Running','Bound; a container runs,\nstarts, or restarts.',PG,GREEN),
    (1165,430,420,'Succeeded','All containers completed successfully;\nwill not restart.',PG,GREEN),
    (1165,665,420,'Failed','Terminal failure summary.\nInspect reason and exit details.','#f6f7f9','#8d99a8'),
    (55,740,440,'Unknown','State could not be obtained;\noften a node communication problem.','#f6f7f9','#657285'),
]:
    box(x,y,w,125,fill,color);text(x+20,y+15,title,28,color,w-40);text(x+20,y+64,body,20,width=w-40)
arrow([(421,548),(559,548)])
arrow([(931,548),(1030,548),(1030,492),(1159,492)],GREEN)
arrow([(1030,548),(1030,727),(1159,727)],'#8d99a8')
text(565,687,'Exit + restart policy influence the outcome.\nNot a promise to observe every transition.',21,width=545)
box(565,797,1020,105,PP,PURPLE)
text(588,813,'Container states: Waiting / Running / Terminated',27,PURPLE,970)
text(588,862,'CrashLoopBackOff is a retry/backoff reason, not a Pod phase.',22,width=970)
box(55,940,1530,70,'#f6f7f9','#8d99a8')
text(78,957,'Restart container → same Pod UID. Replace or reschedule workload → a new Pod UID; existing Pod does not move.',23,width=1480)
finish([
    ('Identity + assignment','Name + UID identify the incarnation.\nA Pod is scheduled once in its lifetime.'),
    ('Execution + readiness','Container state + exit code explain attempts.\nPod conditions report distinct observations.'),
    ('Graceful deletion','Grace budget includes preStop; signal app,\nthen force termination if time expires.'),
], [
    ('Phase is coarse','→ container state, conditions, events, logs\nRunning alone does not prove readiness.'),
    ('Retries can hide a fault','→ restart metrics + previous logs\n→ fix the app / config; tune probes'),
    ('Termination has a deadline','→ graceful shutdown + traffic draining\n→ idempotence and durable state'),
], 'A container restarts: must the Pod UID change? Can a Running Pod be unready or repeatedly crashing?',
'PROBES & READINESS · Decide when to wait, when to serve, and when to restart.',
'Pod Lifecycle · Pods · Pod API. Lab uses ordinary containers without per-container restart overrides.')

begin(12, 'probes-readiness', '12 · Probes & readiness — start, route, restart',
      'Probes & readiness: three questions, different actions',
      'The kubelet evaluates container probes and reports container and Pod observations.',
      'The process exists, but is it still starting, able to serve, or stuck?',
      'Process checks alone cannot decide traffic or recovery. Configure a signal whose failure has the right consequence.',
      'Pod spec probes → kubelet → container and Pod status')
text(55,387,'2 · STARTUP GATES THE OTHER PROBES · until it succeeds, readiness/liveness do not run',25,INK,1530)
for x,title,question,success,failure,fill,color in [
    (55,'STARTUP','Has initialization completed?', 'PASS → enable other probes', 'Threshold failure → terminate;\nrestart according to policy.','#f6f7f9','#657285'),
    (590,'READINESS','Can this instance serve now?', 'PASS → contributes to Ready', 'FAIL → report unready;\nno restart just for this failure.','#f6f7f9','#657285'),
    (1125,'LIVENESS','Would restarting help recovery?', 'PASS → keep running', 'Threshold failure → terminate;\nrestart according to policy.','#f6f7f9','#657285'),
]:
    box(x,450,460,300,fill,color)
    icon('kubelet',x+20,469,43);text(x+80,473,title,28,color,355)
    text(x+20,537,question,23,color,420)
    text(x+20,596,success,22,color,420)
    text(x+20,660,failure,22,width=420)
box(55,805,1530,195,'#f6f7f9','#8d99a8')
text(78,822,'POD SIGNAL PATH · probe result, observation, and consequence',24,'#253347',1480)
box(85,900,270,65,'#ffffff','#8d99a8');text(105,917,'Probe result',24,'#253347',230)
box(455,900,270,65,PG,GREEN);text(475,917,'Node kubelet',24,GREEN,230)
box(825,900,290,65,PB,BLUE);text(845,917,'Pod condition',24,BLUE,250)
box(1215,900,330,65,'#f6f7f9','#8d99a8');text(1235,917,'Container action',24,'#253347',290)
arrow([(361,933),(449,933)],'#657285')
arrow([(731,933),(819,933)],'#657285')
arrow([(1121,933),(1209,933)],'#657285')
text(1235,967,'Only startup/liveness failure requests termination.',16,'#253347',320)
finish([
    ('Startup is a gate','Choose enough budget for slow startup.\nIt is not the ongoing traffic signal.'),
    ('Readiness is reversible','Failure reports the Pod unready.\nRecovery can make the same Pod ready.'),
    ('Liveness is disruptive','Restart the container under lab policy.\nThe Pod UID normally stays the same.'),
], [
    ('False failures cause harm','→ realistic budgets + observability\nAvoid restart storms under load.'),
    ('Dependency outages spread','→ separate live/ready semantics\nShared DB failure need not mean restart.'),
    ('Signals propagate over time','→ graceful shutdown + draining\nExisting connections need their own care.'),
], 'Readiness fails: does the restart count rise? Liveness fails under Always: new Pod UID or a new container attempt?',
'POD NETWORKING · Follow Pod IPs and communication between separate Pods.',
'Configure Probes · Pod Lifecycle · Pod API.')

(ROOT/'diagrams/08-12-application-concepts.excalidraw').write_text(json.dumps(dict(
    type='excalidraw',version=2,source='https://excalidraw.com',elements=combined,
    appState=dict(viewBackgroundColor='#ffffff',gridSize=None),files=combined_files),indent=2))


