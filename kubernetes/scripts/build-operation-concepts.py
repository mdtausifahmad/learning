"""Regenerate draft Concepts 30-38 without overwriting reviewed native exports.

Writes only diagrams/drafts/30-38-operations/. Import and review deliberately.
"""

import base64
import hashlib
import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "diagrams/drafts/30-38-operations"
OUTPUT.mkdir(parents=True, exist_ok=True)
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind, x, y, w, h, **extra):
    n = len(elements)
    e = dict(id=f"ops{NUMBER:02}-{n:03}", type=kind, x=X+x, y=Y+y, width=w, height=h,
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
                text=value, originalText=value, fontSize=size, fontFamily=5, customData={'preserveLines':True},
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


previous = json.loads((ROOT / "diagrams/backups/live-before-concepts-30-38.excalidraw").read_text())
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
    text(55, 1055, '3 · MECHANISM MAP   Read left to right; numbered arrows show the explanation sequence.', 25, width=1530)
    positions = (55, 590, 1125)
    for step, (x, (title, body)) in enumerate(zip(positions, mechanisms), 1):
        box(x, 1100, 460, 195, '#f6f7f9', '#8d99a8')
        heading = '\n'.join(textwrap.wrap(f'{step} · {title}', 34))
        text(x+20, 1117, heading, 22, '#253347', 420)
        heading_lines = len(heading.splitlines())
        wrapped = '\n'.join(
            line for paragraph in body.splitlines()
            for line in (textwrap.wrap(paragraph, 38) or [''])
        )
        text(x+20, 1117 + heading_lines * 27.5 + 6, wrapped, 20, width=420)
    for step, (start, end) in enumerate(((515, 585), (1050, 1120)), 1):
        arrow([(start,1200),(end,1200)], '#657285')
        text(start+12,1167,str(step),18,'#253347',40)
    box(55, 1320, 1530, 70, '#f6f7f9', '#d7dce3')
    trade_line='Tradeoffs: '+' · '.join(title+' → '+body for title,body in trades)
    text(78, 1331, '\n'.join(textwrap.wrap(trade_line,130)), 19, '#253347', 1480)
    box(55, 1410, 1530, 110, '#f6f7f9', '#8d99a8')
    text(78, 1427, '4 · PREDICT BEFORE YOU RUN THE LAB', 25, width=1480)
    text(78, 1475, prediction, 22, width=1480)
    text(55, 1595, 'NEXT: '+next_text, 23, '#253347', 1530)
    text(55, 1660, 'Official: '+source_text, 16, '#617080', 1530)
    scene = dict(type='excalidraw', version=2, source='https://excalidraw.com', elements=elements,
                 appState=dict(viewBackgroundColor='#ffffff', gridSize=None), files=files)
    assert len({e['id'] for e in elements}) == len(elements)
    assert all(e['fontFamily'] == 5 for e in elements if e['type']=='text')
    for e in elements[1:]:
        assert e['frameId']==FRAME
        assert X<=e['x'] and Y<=e['y'],e['id']
        if e['type']=='arrow':
            assert all(X<=e['x']+px<=X+1640 and Y<=e['y']+py<=Y+1800 for px,py in e['points']),e['id']
        else:
            assert e['x']+e['width']<=X+1640,e['id']
            assert e['y']+e['height']<=Y+1800,e['id']
    (OUTPUT/f'{NUMBER:02}-{SLUG}.excalidraw').write_text(json.dumps(scene,indent=2))
    combined.extend(elements); combined_files.update(files)
    print(f'{NUMBER:02} {SLUG}: {len(elements)} elements')
    Y += 1900


begin(30,'rolling-updates','30 · Rolling updates — availability through change',
 'Rolling updates: replace execution in bounded steps',
 'A changed Pod template creates a revision; the Deployment controls old and new ReplicaSet sizes.',
 'How can web adopt a new version while enough old replicas keep serving?',
 'Replacing everything together creates an outage window. Gradual replacement needs readiness and spare capacity.',
 'Deployment template → ReplicaSets → Pods; readiness + minReadySeconds guide availability accounting')
text(55,390,'2 · TWO REPLICAS · maxSurge 1 · maxUnavailable 0 · illustrative controller states',25,width=1530)
states=[('Start',2,0),('Surge',2,1),('Progress',1,2),('Finish',0,2)]
for x,(title,a,b) in zip((55,455,855,1255),states):
 box(x,480,330,315,PB,BLUE);text(x+18,500,title,28,BLUE,294)
 text(x+18,562,f'Old A: {a}\nNew B: {b}',26,width=294)
 for i,version in enumerate(['A']*a+['B']*b):
  fill='#f6f7f9' if version=='A' else PP
  box(x+18+i*94,685,78,70,fill,PURPLE);text(x+41+i*94,700,version,27,PURPLE,45)
for x in (390,790,1190):arrow([(x,620),(x+55,620)],'#657285')
box(55,850,1530,160,PG,GREEN)
text(78,873,'New B must become Available before more A can be removed under this policy.',27,GREEN,1480)
text(78,937,'Available includes minReadySeconds. Readiness does not prove user success.\nTerminating Pods can still consume resources beyond the simple replicas + surge calculation.',22,width=1480)
finish([
 ('Declare a new template','The Deployment controller creates or reuses the matching ReplicaSet. Scaling alone does not create a template revision.'),
 ('Gate replacement','Control maxSurge and maxUnavailable. New Pods still need feasible capacity, startup and readiness.'),
 ('Observe the outcome','Check generation, rollout conditions and actual requests. A progress deadline reports a stall; it does not undo it.'),
],[('Mixed versions','compatible releases'),('Surge','capacity budget'),('Readiness','verify user outcome')],
 'If the new Pods cannot become Ready, what should this policy keep? Does a progress deadline automatically roll back?',
 'ROLLBACKS · Restore a retained Pod template and verify the recovery boundary.',
 'Deployments · Pod lifecycle. Percentage rounding and terminating-Pod overhead are detailed in the lesson.')

begin(31,'rollbacks','31 · Rollbacks — restore a template, verify recovery',
 'Rollbacks: select prior execution intent, then reconcile again',
 'Undo restores a retained Deployment Pod template. External state has its own recovery contract.',
 'A new revision fails. Which earlier behavior can we restore, and what remains changed?',
 'Editing individual Pods is temporary. Retained ReplicaSet history gives the controller a reproducible template target.',
 'Operator / delivery system → Deployment revision history → selected template → ReplicaSet / Pod reconciliation')
text(55,390,'2 · ROLLBACK IS ANOTHER CHANGE · illustrative revision numbers',25,width=1530)
for x,w,title,body,fill in [
 (55,300,'History: A · rev 7','Retained Pod template\nKnown previous intent',PB),
 (435,300,'Current: B · rev 8','Readiness fails\nProgress deadline reports',YELLOW),
 (815,300,'Explicit undo to 7','Select retained history\nObserve reconciliation',PB),
 (1195,390,'A is used again','A new rollout / revision\nVerify actual recovery',PG)]:
 box(x,470,w,200,fill,BLUE);text(x+18,493,title,25,BLUE,w-36);text(x+18,561,body,22,width=w-36)
for a,b in [(365,425),(745,805),(1125,1185)]:arrow([(a,575),(b,575)],'#657285')
box(55,765,700,240,PG,GREEN);text(78,789,'Restored boundary',29,GREEN,650)
text(78,862,'Pod template: image reference, env,\nprobes, mounts and other template fields.',25,width=650)
box(885,765,700,240,'#f6f7f9','#8d99a8');text(908,789,'Separate state',29,INK,650)
text(908,862,'Mutable ConfigMaps / Secrets, database\nchanges, external effects and image-tag bytes.',24,width=650)
finish([
 ('Record the good revision','History is stored in retained ReplicaSets. The revision number is not a backup of every dependency.'),
 ('Diagnose the failed change','A stalled revision remains the requested template until an authorized actor changes it. Preserve the evidence.'),
 ('Undo and validate','Choose --to-revision when needed, wait for rollout progress, then verify the user-facing operation.'),
],[('History retention','available recovery targets'),('Mutable tags','pin image content'),('Data changes','compatibility / recovery')],
 'The old template references the same ConfigMap name. Does undo restore that ConfigMap\'s old contents?',
 'GRACEFUL TERMINATION · Make each replacement stop predictably within its shutdown budget.',
 'Deployments · ConfigMaps · Secrets. The lab verifies template rollback; it does not restore external data.')

begin(32,'graceful-termination','32 · Graceful termination — withdraw, drain, stop',
 'Graceful termination: coordinate traffic withdrawal and process exit',
 'API deletion starts a bounded shutdown. Endpoint updates and local process shutdown progress asynchronously.',
 'A Pod is being replaced while a request is in flight. How can useful work finish?',
 'Abrupt exit can cut work short. The application needs a bounded drain protocol and a correctly sized grace period.',
 'Pod deletion → kubelet preStop / stop signal / deadline; EndpointSlice and data-plane updates proceed separately')
text(55,390,'2 · PROCESS LANE · the grace clock includes the preStop hook',25,width=1530)
for x,w,title,body,fill in [
 (55,300,'Deletion recorded','Grace countdown starts\nKubelet observes intent',PB),
 (435,300,'preStop hook','Runs before stop signal\nUses the same time budget',PG),
 (815,300,'Stop signal','Normally SIGTERM\nApplication drains work',YELLOW),
 (1195,390,'Exit or deadline','Finish bounded work\nRemaining processes may be killed',PG)]:
 box(x,460,w,200,fill,BLUE);text(x+18,484,title,25,BLUE,w-36);text(x+18,550,body,21,width=w-36)
for a,b in [(365,425),(745,805),(1125,1185)]:arrow([(a,565),(b,565)],'#657285')
text(55,720,'TRAFFIC LANE · not a global synchronous barrier',25,width=1530)
box(55,780,700,150,PB,BLUE);text(78,802,'EndpointSlice reports termination / readiness',26,BLUE,650)
text(78,865,'Consumers update backend eligibility asynchronously.',22,width=650)
box(885,780,700,150,PG,GREEN);text(908,802,'Data plane + application connections',26,GREEN,650)
text(908,865,'Existing connections and protocol draining still matter.',22,width=650)
arrow([(765,855),(875,855)],'#657285');arrow([(200,670),(200,770)],'#657285',dashed=True)
text(55,970,'A fixed sleep is not proof of routing convergence. Node loss and force deletion require different recovery reasoning.',22,width=1530)
finish([
 ('Withdraw and quiesce','Define readiness withdrawal and connection / request admission for your protocol. Account for propagation time.'),
 ('Finish within the budget','preStop and application shutdown share terminationGracePeriodSeconds. Handle the actual stop signal in the main process.'),
 ('Verify recovery','Observe completed work and replacement readiness. Hooks / graceful exit do not guarantee exactly-once side effects.'),
],[('Long grace','extra overlap capacity'),('Interrupted work','safe retries'),('Node failure','replicas / recovery')],
 'With a 15-second grace period, can a 10-second preStop leave 8 more seconds for application shutdown?',
 'DISRUPTION BUDGETS · Decide when a voluntary eviction should be admitted.',
 'Pod Termination · Container Lifecycle Hooks · Pods and Endpoint Termination Flow. Lab: bounded in-flight HTTP completion.')

begin(33,'disruption-budgets','33 · Disruption budgets — admit voluntary eviction',
 'Disruption budgets: protect a scoped maintenance contract',
 'A PodDisruptionBudget influences Eviction API admission for selected Pods; it is not universal outage prevention.',
 'Maintenance wants a Pod removed. How much healthy capacity must remain?',
 'Deleting arbitrary Pods skips the intended maintenance coordination. A budget lets the Eviction API check current health.',
 'PDB selector + desired / healthy state → Eviction API admission → graceful termination → controller replacement')
text(55,390,'2 · TWO READY REPLICAS · the selector covers only budget-web in this namespace',25,width=1530)
for x,title,minimum,result,fill,color in [
 (55,'Strict budget',2,'Eviction request blocked',YELLOW,'#8a6913'),
 (885,'One interruption allowed',1,'Eviction may be admitted',PG,GREEN)]:
 box(x,460,700,420,fill,color);text(x+25,486,title,29,color,650)
 text(x+25,558,f'minAvailable: {minimum}\ncurrentHealthy: 2',27,width=650)
 for i in range(2):icon('pod',x+28+i*100,675,52)
 text(x+25,778,result,28,color,650)
arrow([(768,675),(871,675)],'#657285')
box(55,935,1530,85,'#f6f7f9','#8d99a8')
text(78,952,'PDB is checked by the Eviction API. Direct Pod deletion, controller rollouts and involuntary failure are separate.\nHealthy count depends on readiness; it does not prove application quorum or spare replacement capacity.',21,width=1480)
finish([
 ('Select and size the budget','Use the intended Pod selector and either minAvailable or maxUnavailable. Percentage rounding has important small-N effects.'),
 ('Inspect admission evidence','Read currentHealthy, desiredHealthy and disruptionsAllowed. A strict budget can block maintenance.'),
 ('Replenish capacity','A workload controller replaces evicted work. Placement, startup and readiness must still succeed.'),
],[('Strict protection','maintenance can stall'),('Readiness count','verify app health'),('Replacement','feasible capacity')],
 'For one replica, does PDB maxUnavailable: "30%" prohibit eviction? Does a PDB stop a Node from failing?',
 'LOGS · Preserve execution evidence across restarts, replacements and Node loss.',
 'Pod Disruptions · Configure a PDB · API-Initiated Eviction. Lab tests Eviction admission; no Node drain is performed.')

begin(34,'logs','34 · Logs — execution evidence and retention',
 'Logs: capture execution evidence and choose its lifetime',
 'Container output can be queried through kubelet; durable collection and retention require a separate pipeline.',
 'A container restarted. Where can we find the evidence from its previous attempt?',
 'An interactive shell sees only the current execution. stdout / stderr capture and stable identifiers make investigation possible.',
 'Application stdout / stderr → runtime CRI logs → kubelet / API log endpoint; an optional agent ships to durable storage')
text(55,390,'2 · TWO READ PATHS · the shipping pipeline is an additional capability',25,width=1530)
for x,w,title,body in [
 (55,300,'Application','stdout + stderr\nStructured event fields'),
 (435,300,'Node log files','Runtime CRI format\nKubelet rotation'),
 (815,300,'Kubelet / API','Read current log file\nContainer attempt selection'),
 (1195,390,'kubectl logs','Name Pod + container\n--previous for prior attempt')]:
 box(x,455,w,200,PB,BLUE);text(x+18,479,title,25,BLUE,w-36);text(x+18,545,body,21,width=w-36)
for a,b in [(365,425),(745,805),(1125,1185)]:arrow([(a,560),(b,560)],'#657285')
box(435,780,300,150,PG,GREEN);text(453,803,'Node agent / collector',23,GREEN,264);text(453,865,'Tails / forwards logs',22,width=264)
box(885,780,700,150,PG,GREEN);text(908,803,'Durable backend and query system',27,GREEN,650);text(908,865,'Explicit access, retention, redaction and delivery checks.',22,width=650)
arrow([(585,665),(585,770)],'#657285',dashed=True);arrow([(745,855),(875,855)],'#657285')
text(55,976,'Pod UID, container name, attempt and timestamps identify evidence. A Deployment name alone is not an execution history.',22,width=1530)
finish([
 ('Capture useful events','Write structured output with bounded volume and safe fields. Logging to a private file needs an explicit collection path.'),
 ('Query the right execution','Choose namespace, Pod and container. --previous refers to the previous container attempt in that Pod, not an old replica.'),
 ('Preserve and verify delivery','Node-local logs rotate and can disappear. A separate backend needs its own retention and end-to-end delivery evidence.'),
],[('Rotation','durable retention'),('Volume','resource budgets'),('Sensitive fields','redaction / access')],
 'Does --previous show logs from a deleted Deployment replica? Does stdout automatically imply a central log archive?',
 'METRICS & ALERTS · Measure trends, detect absence, and route actionable signals.',
 'Logging Architecture · kubectl logs · Observability. Lab: current and previous attempt logs; central shipping not tested.')

begin(35,'metrics-alerts','35 · Metrics & alerts — samples to actionable signals',
 'Metrics and alerts: turn sampled evidence into an operational response',
 'Resource metrics, full monitoring, alert evaluation and notification delivery are separate capabilities.',
 'The Pods are Running, but users see errors. Which measurements and alerts reveal the problem?',
 'Pod counts and isolated logs cannot show every trend or stalled workflow. Measure outcomes and verify the signal pipeline.',
 'Instrumented components / apps → collection + storage → rule evaluation → routed notification + runbook')
text(55,390,'2 · RELATED PIPELINES, DIFFERENT PURPOSES',25,width=1530)
box(55,450,700,410,PB,BLUE);text(78,475,'Resource metrics pipeline',29,BLUE,650)
text(78,552,'Kubelet resource measurements\n↓ Metrics Server or another provider\n↓ metrics.k8s.io API\n↓ kubectl top / autoscaling consumers',27,width=650)
text(78,796,'Provider installation and API compatibility matter.',22,width=650)
box(885,450,700,410,PG,GREEN);text(908,475,'Monitoring and alert delivery',29,GREEN,650)
text(908,552,'App / component metric endpoints\n↓ scraper + time-series storage\n↓ rules over windows / missing data\n↓ notification route + human action',27,width=650)
text(908,796,'A metric endpoint alone does not send an alert.',22,width=650)
box(55,920,1530,95,'#f6f7f9','#8d99a8');text(78,938,'Combine saturation, workload state and user/business outcomes. Running or Ready is not a complete service-health signal.\nAlert rules in this course are authored policies, not built-in Kubernetes resources or verified notifications.',21,width=1480)
finish([
 ('Define the measurement','Use counters, gauges and durations with units and bounded labels. Distinguish per-process resets from real recovery.'),
 ('Evaluate time and absence','Choose windows, thresholds, minimum traffic and no-data behavior. A quiet or missing signal needs interpretation.'),
 ('Make the alert actionable','Route by ownership and urgency, include a runbook, and test notification delivery separately from metric exposition.'),
],[('Sampling','detection delay'),('Labels','cardinality budgets'),('Alert exists','verify delivery')],
 'If kubectl top works, must alerts be installed? Can zero error samples mean the metrics pipeline stopped?',
 'DEBUGGING · Narrow a symptom with small tests across the actual architecture.',
 'Observability · System Metrics · Resource Metrics Pipeline. Lab exposes counters; no monitoring/notification stack is installed.')

begin(36,'debugging','36 · Debugging — evidence across the request path',
 'Debugging: narrow the failing boundary before changing the system',
 'A symptom is the start of an investigation. API state and actual network/application behavior supply different evidence.',
 'DNS resolves and Pods are Ready, yet the Service request fails. What should we test next?',
 'A restart may erase evidence without changing the wrong configuration. Test one hypothesis at a time.',
 'Inspect client / DNS / Service contract / EndpointSlices / Pod listener; then validate the repaired path')
text(55,390,'2 · HYPOTHESIS TESTS · not a diagram of packets passing through API objects',25,width=1530)
for x,title,body,fill,color in [
 (55,'1 · Name lookup','FQDN resolves to the Service VIP.\nEvidence: this lookup succeeded.',PB,BLUE),
 (590,'2 · Backend contract','Ready endpoint exists, but its\ntarget port is 8081.',YELLOW,'#8a6913'),
 (1125,'3 · Actual listener','Direct Pod IP:8080 succeeds.\nThe app listens on 8080.',PG,GREEN)]:
 box(x,470,460,260,fill,color);text(x+20,495,title,27,color,420);text(x+20,565,body,23,width=420)
for a,b in [(525,580),(1060,1115)]:arrow([(a,600),(b,600)],'#657285')
box(55,805,1530,205,PG,GREEN);text(78,830,'Repair the tested mismatch: Service targetPort 8081 → 8080',29,GREEN,1480)
text(78,900,'Retest the original Service request. A successful Pod request alone does not verify Service forwarding.\nReadiness, endpoint membership and port correctness are separate observations.',23,width=1480)
finish([
 ('Scope the observation','Record namespace, identity, desired state, conditions and events before intervention. Pending is not one root cause.'),
 ('Test the smallest boundary','Compare DNS, Service VIP, endpoint port and direct listener. Use logs / resources to explain execution failures.'),
 ('Verify the original symptom','Apply the narrow repair, repeat the failing path, and preserve useful evidence for recurrence and prevention.'),
],[('Missing tools','ephemeral debug container'),('Transient evidence','durable logs'),('Many layers','controlled tests')],
 'A direct Pod request works. Does that prove the Service target port is right? What must the final retest exercise?',
 'HORIZONTAL / VERTICAL AUTOSCALING · Separate replica count from resource size and verify the feedback signals.',
 'Debug Applications · Debug Pods / Running Pods · Debug Services. Lab: wrong Service port diagnosed and repaired.')

begin(37,'pod-autoscaling','37 · Pod autoscaling — replicas and resource size',
 'Pod autoscaling: adjust count or size using an explicit feedback loop',
 'HPA changes desired replica count; VPA recommends or updates resource budgets through separately installed components.',
 'Demand changes over time. Should we add Pods, give each Pod more resources, or both?',
 'A fixed count and fixed budget miss changing needs. Each autoscaler still needs signals, policy and feasible capacity.',
 'Metrics → autoscaler recommendation → scale subresource or resource-budget update → workload / scheduling / runtime')
text(55,390,'2 · DIFFERENT ACTUATORS · coupled feedback signals still need coordination',25,width=1530)
box(55,450,700,425,PB,BLUE);text(78,475,'HorizontalPodAutoscaler · HPA',29,BLUE,650)
text(78,550,'Metric → replica recommendation\n↓ target scale subresource\n↓ Deployment / ReplicaSet\n↓ more or fewer Pod replicas',27,width=650)
text(78,805,'CPU utilization uses requests as its denominator.',22,width=650)
box(885,450,700,425,PG,GREEN);text(908,475,'VerticalPodAutoscaler · VPA',29,GREEN,650)
text(908,550,'Usage history → resource recommendation\n↓ policy / admission / updater\n↓ CPU / memory requests (and limits\nwhere configured) per Pod / container',26,width=650)
text(908,805,'CRD + components installed separately; Off only recommends.',21,width=650)
box(55,932,1530,85,'#f6f7f9','#8d99a8');text(78,950,'HPA: bounded replicas and stable signals. VPA: controlled resource changes; resize versus recreation depends on support.\nChanging CPU requests can change the HPA utilization signal even if actual CPU use stays the same.',21,width=1480)
finish([
 ('Validate prerequisites','CPU HPA needs a compatible resource metrics API and requests. VPA needs its own installed components and metrics.'),
 ('Coordinate policy and ownership','Set bounds, stabilization and field ownership. Replica and size controllers can interact through utilization.'),
 ('Observe successful actuation','A stored HPA is not proof of scaling. Verify conditions, changed intent, Ready capacity and user outcomes.'),
],[('Missing metrics','inspect conditions'),('Larger Pods','scheduling fit'),('More replicas','Node capacity')],
 'If CPU requests double while actual CPU use stays constant, what happens to request-based CPU utilization?',
 'NODE AUTOSCALING · Supply feasible machines for additional workload demand.',
 'Horizontal Pod Autoscaling · Vertical Pod Autoscaling · Official VPA API. Lab: missing metrics and manual request change only.')

begin(38,'node-autoscaling','38 · Node autoscaling — feasible capacity and cost',
 'Node autoscaling: provision feasible capacity, consolidate deliberately',
 'An installed autoscaler integrates with a provider. A Pending Pod or busy Node does not create machines by itself.',
 'New replicas exist, but every current Node is too small or full. Who supplies suitable machines?',
 'Pod autoscaling changes workload demand. Node autoscaling addresses machine supply under configured offerings and limits.',
 'Pending Pod constraints + allowed offerings → node autoscaler / provider → Node joins → scheduler places work')
text(55,390,'2 · PROVISIONING PATH · each handoff can delay or block useful capacity',25,width=1530)
for x,title,body in [
 (55,'Pending demand','Requests / placement\nNo feasible current Node'),
 (370,'Autoscaler','Predict a feasible fit\nApply configured bounds'),
 (685,'Provider','Create backing machine\nCapacity / quota / time'),
 (1000,'Node joins','Bootstrap + agents\nReady usable resources'),
 (1315,'Scheduler','Assign pending work\nThen startup / readiness')]:
 box(x,465,270,220,PB,BLUE);text(x+16,489,title,25,BLUE,238);text(x+16,565,body,20,width=238)
for a in (335,650,965,1280):arrow([(a,575),(a+25,575)],'#657285')
text(55,740,'CONSOLIDATION · removing capacity is an operational change',25,width=1530)
for x,title,body in [
 (55,'Evaluate relocation','Requests and constraints\ninclude storage and agents.'),
 (590,'Respect disruption controls','Budgets, readiness and\nreplacement feasibility matter.'),
 (1125,'Remove / replace capacity','Provider-specific policy; verify\nactual workload recovery.')]:
 box(x,805,460,195,PG,GREEN);text(x+18,829,title,25,GREEN,424);text(x+18,902,body,23,width=424)
finish([
 ('Separate demand and supply','HPA can create more pending demand. Node provisioning is a separate controller / provider integration.'),
 ('Require a feasible offering','Requests, labels, topology, volumes and pool limits must fit an allowed Node offering. More incompatible Nodes do not help.'),
 ('Verify the complete path','Track unschedulable reason, provider action, Node readiness, Pod placement and user capacity; include consolidation recovery.'),
],[('Provisioning delay','spare headroom'),('Provider bounds','pending demand'),('Consolidation','disruption / storage')],
 'Will adding more copies of an incompatible Node solve a label or volume-topology constraint?',
 'DELIVERY STRATEGIES · Compare release patterns, packaging and controlled promotion.',
 'Node Autoscaling · Horizontal / Vertical Pod Autoscaling. Lab: static kind capacity mismatch; provider actions not tested.')

(OUTPUT/'30-38-operation-concepts.excalidraw').write_text(json.dumps(dict(
 type='excalidraw',version=2,source='https://excalidraw.com',elements=combined,
 appState=dict(viewBackgroundColor='#ffffff',gridSize=None),files=combined_files),indent=2))
