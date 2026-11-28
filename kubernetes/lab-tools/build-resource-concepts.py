"""Build Concepts 20-29 as separate native frames; never replace the live canvas."""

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


previous = json.loads((ROOT / "diagrams/backups/before-concepts-20-29.excalidraw").read_text())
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
    box(55, 1320, 1530, 54, '#f6f7f9', '#d7dce3')
    text(78, 1336, 'Tradeoffs and related concepts are explained in the corresponding lesson.', 21, '#253347', 1480)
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
    (ROOT/f'diagrams/{NUMBER:02}-{SLUG}.excalidraw').write_text(json.dumps(scene,indent=2))
    combined.extend(elements); combined_files.update(files)
    print(f'{NUMBER:02} {SLUG}: {len(elements)} elements')
    Y += 1900


# Each panel is an explanatory model; addresses, counts, and capacities are illustrative.
begin(20,'requests-limits','20 · CPU & memory — requests and limits',
      'CPU and memory: placement budgets and runtime boundaries',
      'A request informs placement; a limit constrains runtime use. CPU and memory have different failure behavior.',
      'How do shared machines admit work without letting one container consume everything?',
      'Observed idle capacity is not a reservation. Declare needs before placement; enforce limits during execution.',
      'Pod resource fields → scheduler fits requests to Node allocatable → kubelet / runtime / kernel enforce limits')
text(55,390,'2 · ONE CONTAINER, TWO DIFFERENT QUESTIONS',25,INK,1530)
box(55,455,650,420,PB,BLUE);icon('sched',78,477,50)
text(147,484,'SCHEDULING · will it fit?',29,BLUE,530)
text(82,565,'Node allocatable: 2 CPU\nExisting requests: 1.5 CPU\nNew request: 0.25 CPU',29,width=600)
box(82,730,595,100,'#f6f7f9','#8d99a8')
text(105,748,'1.5 + 0.25 ≤ 2 → fits\nEven when current CPU usage looks low.',24,'#253347',545)
box(885,455,700,420,PG,GREEN);icon('kubelet',906,477,50)
text(975,484,'RUNTIME · how much can it use?',28,GREEN,580)
text(915,558,'cpu: request 250m / limit 500m\nmemory: request 128Mi / limit 256Mi',25,width=630)
text(915,664,'CPU limit → throttling\nMemory limit → reactive OOM enforcement',25,GREEN,630)
text(915,765,'Use above the request may be possible.\nRequest is not the runtime ceiling.',24,width=630)
arrow([(718,655),(868,655)],BLUE)
text(729,600,'bind only\nif feasible',19,BLUE,135)
box(55,930,1530,85,'#f6f7f9','#8d99a8')
text(78,947,'Units: 1000m CPU = 1 CPU; Mi and M differ. 400m memory means 0.4 bytes, not 400 MiB.\nThis frame uses container-level budgets; Pod-level resources and MemoryQoS are version/configuration dependent.',21,width=1480)
finish([
 ('Size the whole Pod','Count application containers, init behavior and overhead. Inspect admitted values, not only source YAML.'),
 ('Observe actual enforcement','Limits reach kernel cgroups on Linux. A memory OOM is different from a Node-pressure Pod eviction.'),
 ('Defaulting matters','A limit without a request can become the request. LimitRange / admission may change the stored values.'),
],[
 ('Too high / too low requests','→ measurements + capacity planning\nHigh wastes fit; low increases contention and pressure risk.'),
 ('Limits trade safety for headroom','→ load tests + right sizing\nCPU throttling can hurt latency; memory kills interrupt work.'),
 ('Budget ≠ availability','→ QoS / eviction + replicas\nMemoryQoS features require actual configuration checks.'),
], 'If usage is low but requests fill a Node, can another Pod fit? Does exceeding a CPU limit mean an OOM kill?',
 'QOS & EVICTION · Distinguish classification, container OOM, Node pressure, and API eviction.',
 'Resource Management for Pods and Containers · Limit Ranges. Lab: a bounded 32Mi container OOM, not Node pressure.')

begin(21,'qos-eviction','21 · QoS & eviction — pressure and termination',
      'QoS and eviction: classify budgets, distinguish failure paths',
      'A QoS class is derived from resource settings. It is not an uptime promise or the complete eviction algorithm.',
      'When a shared Node runs short, which work can be interrupted, and by which actor?',
      'A container limit failure, Node-pressure eviction and a voluntary API eviction have different contracts.',
      'Admitted resource settings → Pod QoS; Node pressure → kubelet reclaim / eviction; API Eviction → policy checks')
text(55,390,'2 · CLASSIFICATION · container-level examples, all containers considered',25,INK,1530)
for x,title,body,fill in [
 (55,'BestEffort','No CPU or memory\nrequests / limits.', '#f6f7f9'),
 (590,'Burstable','Some CPU / memory budget;\nnot Guaranteed.','#f6f7f9'),
 (1125,'Guaranteed','Every container: CPU and memory\nrequest = limit, all positive.','#f6f7f9')]:
 box(x,450,460,180,fill,'#8d99a8');text(x+20,472,title,29,INK,420);text(x+20,535,body,22,width=420)
text(55,674,'SEPARATE THREE EVENTS · same symptom of lost work, different mechanism',25,INK,1530)
for x,title,body in [
 (55,'Container OOM','Kernel memory enforcement.\nA container terminates; restart\npolicy governs the next attempt.'),
 (590,'Node-pressure eviction','Kubelet reclaims, then may fail\nthe whole Pod. Requests, priority\nand relative usage influence order.'),
 (1125,'API-initiated eviction','A policy-controlled termination.\nEviction API checks PDBs and\nuses the termination grace contract.')]:
 box(x,730,460,240,'#f6f7f9','#8d99a8');text(x+20,752,title,27,INK,420);text(x+20,820,body,23,width=420)
finish([
 ('Inspect admitted QoS','Read status.qosClass. Admission defaults and Pod-level resource features can affect classification.'),
 ('Reason about the pressure','Kubelet ranks usage above request, priority and relative usage. QoS alone is not the ordering formula.'),
 ('Identify the termination path','Node-pressure eviction does not honor PDBs. API Eviction and scheduler preemption are separate paths.'),
],[
 ('Guaranteed still has limits','→ right sizing + failure recovery\nSystem pressure and a container limit can still interrupt work.'),
 ('PDB is a scoped protection','→ capacity + replica placement\nDo not assume it prevents involuntary failure or OOM.'),
 ('Replacement needs capacity','→ scheduling + controllers\nA standalone evicted Pod has no automatic workload replacement.'),
], 'Does Guaranteed mean never interrupted? Does a successful API eviction test prove Node-pressure behavior?',
 'SCHEDULING · Decide which Node is feasible before kubelet can run a Pod.',
 'Pod QoS · Node-Pressure Eviction · API-Initiated Eviction. Lab: classes and API eviction; no Node pressure induced.')

begin(22,'scheduling','22 · Scheduling — filter, score, bind',
      'Scheduling: choose a feasible Node, then let kubelet execute',
      'The scheduler assigns unscheduled Pods. Controllers create them; kubelet starts containers after assignment.',
      'A new Pod exists. Which machine can satisfy all its requirements at the same time?',
      'Manual Node assignment couples workloads to machines. The default scheduler evaluates feasible placement.',
      'Controller creates Pod → API → scheduler queue / filter / score / bind → kubelet on selected Node')
text(55,390,'2 · A PLACEMENT DECISION · conceptual pipeline, not a network packet path',25,INK,1530)
for x,w,title,body in [
 (55,300,'Unscheduled Pod','No spec.nodeName\nWaiting for a placement'),
 (435,300,'Filter Nodes','Requests + constraints\nStorage + taints + more'),
 (815,300,'Score feasible Nodes','Configured preferences\nRank surviving candidates'),
 (1195,390,'Bind via the API','Record Node assignment\nKubelet can now act')]:
 box(x,465,w,190,PB,BLUE);text(x+18,486,title,25,BLUE,w-36);text(x+18,551,body,22,width=w-36)
for a,b in [(365,425),(745,805),(1125,1185)]:arrow([(a,560),(b,560)])
for x,title,body,fill,color in [
 (55,'Node A · excluded','Insufficient requested capacity.','#f6f7f9','#8d99a8'),
 (590,'Node B · feasible','All hard requirements pass.',PG,GREEN),
 (1125,'Node C · excluded','Required label / storage mismatch.','#f6f7f9','#8d99a8')]:
 box(x,745,460,150,fill,color);icon('node',x+18,765,45);text(x+78,768,title,24,color,360);text(x+18,835,body,21,width=420)
box(55,940,1530,70,'#f6f7f9','#8d99a8');text(78,959,'No feasible Node → Pod remains unscheduled and can be retried when relevant state changes. Binding does not mean Running or Ready.',22,width=1480)
finish([
 ('Observe scheduling evidence','Check spec.nodeName, PodScheduled and events. Pending alone also covers other startup work.'),
 ('Extend with care','Framework plugins implement queue, filter, score and binding stages. This pipeline is a simplified view.'),
 ('Separate placement from runtime','Image pull, volume mount and container startup can fail after a successful binding decision.'),
],[
 ('Fit is not automatic rebalance','→ replacement / descheduling policy\nOrdinary scheduling does not live-migrate running Pods.'),
 ('Hard constraints can block','→ affinity / topology design\nAn idle Node can still be ineligible.'),
 ('Preemption has limits','→ priority + capacity planning\nRemoving lower-priority work cannot fix every constraint.'),
], 'Can an assigned Pod still be Pending? Can preemption fix a missing required Node label?',
 'AFFINITY & TOPOLOGY SPREAD · Express relationships and failure-domain placement deliberately.',
 'Kubernetes Scheduler · Scheduling Framework · Pod Priority and Preemption. Lab: assigned Pod and selector mismatch.')

begin(23,'affinity-topology','23 · Affinity & spread — placement relationships',
      'Affinity and spread: express which placement relationships matter',
      'Hard rules change feasibility; preferences change scoring. Topology labels define the domains being compared.',
      'Three healthy replicas share one failure domain. How can placement reflect the availability goal?',
      'Replica count alone does not provide fault separation. Relationships and distribution must be declared.',
      'Pod affinity / anti-affinity / spread fields + Node and Pod labels → scheduler filter / scoring')
text(55,390,'2 · RELATED TOOLS, DIFFERENT QUESTIONS',25,INK,1530)
for x,title,body in [
 (55,'Node affinity','Which Node labels fit?\nExample: hardware or pool.\nrequired = gate; preferred = score.'),
 (590,'Pod affinity / anti-affinity','Near / away from selected Pods\nin a topology domain.\nExample key: hostname.'),
 (1125,'Topology spread','How uneven may counts be\nacross eligible domains?\nSelector defines counted Pods.')]:
 box(x,450,460,240,PB,BLUE);text(x+18,475,title,25,BLUE,424);text(x+18,540,body,23,width=424)
text(55,740,'EXAMPLE · hard spread, maxSkew 1 · three eligible zones',25,BLUE,1530)
for x,title,count in [(55,'Zone A',2),(590,'Zone B',2),(1125,'Zone C',1)]:
 box(x,795,460,145,PG,GREEN);text(x+20,813,title+' · '+str(count)+' matching Pods',25,GREEN,420)
 for i in range(count):icon('pod',x+30+i*75,870,43)
box(55,970,1530,55,'#f6f7f9','#8d99a8');text(78,985,'Next into A: 3 − minimum 1 = 2 → blocked. Into C: 2 − minimum 1 = 1 → allowed by this constraint.',22,width=1480)
finish([
 ('Read hard versus soft','required gates; preferred scores. IgnoredDuringExecution does not evict a running Pod on relabeling.'),
 ('Define eligible domains','Spread uses a key, selector and skew policy. minDomains changes how the global minimum is calculated.'),
 ('Combine constraints','Multiple hard constraints must all pass. DoNotSchedule can block; ScheduleAnyway expresses a preference.'),
],[
 ('Availability versus utilization','→ capacity in every eligible domain\nStrict separation may leave replicas Pending.'),
 ('Labels become a contract','→ reviewed metadata + ownership\nWrong / missing topology labels alter placement.'),
 ('Placement is not replication','→ app quorum + storage topology\nThe scheduler cannot make data copies or database consensus.'),
], 'One eligible hostname, two replicas, hard anti-affinity: can both run? Does a preference guarantee separation?',
 'TAINTS & TOLERATIONS · Control which Pods may use a Node before choosing among allowed Nodes.',
 'Assigning Pods to Nodes · Pod Topology Spread Constraints. Lab: one-domain blocking, not multi-zone resilience.')

begin(24,'taints-tolerations','24 · Taints & tolerations — permission to place',
      'Taints and tolerations: allow placement without forcing it',
      'A Node taint repels Pods. A matching Pod toleration removes that obstacle; other scheduling checks remain.',
      'A special Node pool should reject ordinary workloads. How do approved workloads become eligible?',
      'Node labels attract or select Pods, but do not by themselves repel every other workload.',
      'Node spec.taints + Pod spec.tolerations → scheduler eligibility; NoExecute also affects bound Pods')
text(55,390,'2 · NoSchedule EXAMPLE · this is eligibility, not application authorization',25,INK,1530)
box(590,450,460,170,PG,GREEN);icon('node',610,474,48)
text(674,475,'Node pool',30,GREEN,345);text(610,543,'resources=reserved:NoSchedule',23,GREEN,420)
for x,title,body,fill,color in [
 (55,'Ordinary Pod','No matching toleration.\nThis Node is filtered out.','#f6f7f9','#8d99a8'),
 (1125,'Approved Pod','Matching key / value / effect.\nThis taint is tolerated.',PP,PURPLE)]:
 box(x,700,460,180,fill,color);icon('pod',x+18,720,45);text(x+78,725,title,27,color,360);text(x+18,797,body,23,width=420)
arrow([(280,694),(700,625)],'#8d99a8',dashed=True);arrow([(1350,694),(945,625)],'#8d99a8')
box(590,720,460,195,PB,BLUE);text(610,741,'Still check...',27,BLUE,420);text(610,805,'requests + affinity + storage\nToleration does not force this Node.',23,width=420)
box(55,955,1530,70,'#f6f7f9','#8d99a8');text(78,974,'For dedication, combine Node taints with the approved workload\'s Node selection/affinity and appropriate access controls.',22,width=1480)
finish([
 ('Read the effect','NoSchedule gates placement; PreferNoSchedule is soft. NoExecute also affects already bound Pods.'),
 ('Match every remaining taint','Equal matches value; Exists ignores value. Unmatched effects are processed together, not as one allow rule.'),
 ('Time bound NoExecute','tolerationSeconds can limit tolerated residence for NoExecute. NoSchedule does not evict existing Pods.'),
],[
 ('Toleration ≠ attraction','→ nodeSelector / node affinity\nAn approved Pod may fit other Nodes too.'),
 ('Broad tolerations weaken intent','→ narrow keys + admission policy\nTolerations are not a security isolation boundary.'),
 ('Eviction can interrupt work','→ replicas + graceful recovery\nNoExecute is different from a temporary placement gate.'),
], 'Does a toleration force placement? Does adding NoSchedule evict Pods already running on the Node?',
 'PV / PVC / STORAGECLASS · Combine execution placement with the location and lifetime of data.',
 'Taints and Tolerations · Assigning Pods to Nodes. Lab: temporary NoSchedule only; original taints preserved.')

begin(25,'persistent-storage','25 · PV / PVC / StorageClass — data lifetimes',
      'Persistent storage: separate a Pod from the lifetime of its data',
      'A PVC requests storage; a PV represents supplied storage; a StorageClass describes a provisioning policy.',
      'The Pod is replaced. Which files should disappear, and which must remain for its replacement?',
      'Container files and Pod-scoped emptyDir have shorter lifetimes. A persistent claim provides a separate boundary.',
      'Pod → PVC ↔ PV → backend; class → provisioner; scheduler coordinates location; kubelet mounts storage')
text(55,390,'2 · API RELATIONSHIPS AND A SEPARATE DATA PATH',25,INK,1530)
for x,w,title,body,fill,color in [
 (55,300,'Pod','References claimName\nMount path: /data',PP,PURPLE),
 (435,300,'PVC · namespace','Capacity + mode + class\nRequests storage',PB,BLUE),
 (815,300,'PV · cluster','Bound storage\nModes + location\nReclaim policy',PB,BLUE),
 (1195,390,'Actual storage','Provisioned or pre-created\nDurability depends on backend',PG,GREEN)]:
 box(x,455,w,190,fill,color);text(x+18,477,title,25,color,w-36);text(x+18,547,body,21,width=w-36)
arrow([(363,550),(424,550)]);arrow([(743,550),(805,550)],both=True);arrow([(1123,550),(1185,550)],GREEN)
box(435,715,680,125,PB,BLUE);text(455,734,'StorageClass → provisioner → PV / backend',26,BLUE,640);text(455,793,'WaitForFirstConsumer coordinates storage with placement.',21,width=640)
arrow([(970,707),(970,655)],dashed=True)
box(55,890,1530,125,'#f6f7f9','#8d99a8')
text(78,910,'Container writable layer: container lifetime · emptyDir: Pod lifetime · PVC/PV: separate storage lifecycle',23,width=1480)
text(78,963,'RWO means one Node, not necessarily one Pod. RWOP is a single-Pod constraint requiring supported CSI storage.',22,width=1480)
finish([
 ('Bind before using','PVC / PV are API objects; file reads use the mounted backend. Bound does not prove correct app behavior.'),
 ('Respect topology','WaitForFirstConsumer delays binding / provisioning. Avoid nodeName bypass; use scheduler-aware constraints.'),
 ('Plan release and recovery','Reclaim policy Retain versus Delete affects released storage. A PVC is not a backup or replication policy.'),
],[
 ('Persistence ≠ disaster recovery','→ backup + restore tests\nNode-local storage does not survive every Node or cluster loss.'),
 ('Capacity / modes depend on driver','→ backend capabilities + quotas\nA requested size is not a universal filesystem quota.'),
 ('Stable bytes need stable identity','→ StatefulSets\nPer-replica identity and claims are a workload concern.'),
], 'A Pod is replaced: does emptyDir survive? Does a bound PVC prove data survives deleting the whole local cluster?',
 'STATEFULSETS · Give each replica a stable identity and its own persistent claim.',
 'Volumes · Persistent Volumes · Storage Classes · Dynamic Provisioning. Lab: local-path backend; no storage failover test.')

begin(26,'statefulsets','26 · StatefulSets — stable identity and claims',
      'StatefulSets: stable replica identity across Pod replacement',
      'The logical member identity persists; the replacement Pod still has a new UID and can have another IP.',
      'Members need stable identities and the right disks across Pod replacement.',
      'A Deployment replaces interchangeable Pods. Stateful workloads may need stable names, claims and ordering.',
      'StatefulSet controller → ordinal Pods + per-ordinal PVCs; headless Service → network identity; scheduler / storage still apply')
text(55,390,'2 · ONE LOGICAL MEMBER, REPLACED EXECUTION',25,INK,1530)
for x,name in [(55,'ledger-0'),(885,'ledger-1')]:
 box(x,455,700,390,PP,PURPLE);icon('pod',x+20,478,48);text(x+90,483,name,32,PURPLE,570)
 text(x+25,555,'Stable name / ordinal\nPod UID and IP may change.',26,width=650)
 box(x+25,665,650,145,PG,GREEN);text(x+45,686,'PVC: data-'+name,27,GREEN,610);text(x+45,754,'Existing claim reused by the replacement member.',22,width=610)
text(55,891,'Headless Service: ledger · identity: ledger-0.ledger.<namespace>.svc.<cluster-domain>',24,BLUE,1530)
box(55,945,1530,80,'#f6f7f9','#8d99a8');text(78,963,'Default OrderedReady creates lower ordinals first and waits for readiness. Parallel changes management behavior.\nDefault claim retention preserves data on scale-down / deletion; an explicit retention policy can change this.',21,width=1480)
finish([
 ('Keep the identities separate','Name / ordinal and claim are stable contracts. Pod UID is object identity. Headless DNS does not pin an IP.'),
 ('Ordering has consequences','A member that never becomes Ready can block progress. Ordered Pod management is not an application quorum protocol.'),
 ('Inspect retention settings','Check claim retention and PV reclaim policy. Scaling down does not imply that data may be erased.'),
],[
 ('No automatic database replication','→ application / operator protocol\nStatefulSet does not supply consensus, backups or leader election.'),
 ('Stable disk can constrain placement','→ storage topology + recovery plan\nA replacement still needs a usable compatible volume.'),
 ('Force deletion needs fencing','→ fencing + member recovery\nA missing API object does not prove the old process stopped.'),
], 'ledger-0 returns with the same name: must it have the same UID or IP? Does StatefulSet copy its database to ledger-1?',
 'JOBS · Run finite work to completion rather than maintaining continuously running replicas.',
 'StatefulSets · Basic StatefulSet Tutorial · Persistent Volumes. Lab uses identity files, not a replicated database.')

begin(27,'jobs','27 · Jobs — completion, retries and side effects',
      'Jobs: reconcile finite work toward completion',
      'A Job tracks successful completion. Retry and replacement can repeat application work.',
      'A task should finish and retry bounded failures, instead of running forever.',
      'Standalone Pods lack a completion controller. A Deployment restarts service replicas instead of finishing a task.',
      'Job controller → task Pods → exit status → completion / retry decisions; scheduler and kubelet execute each attempt')
text(55,390,'2 · COMPLETIONS ARE THE TARGET; ATTEMPTS ARE EXECUTION',25,INK,1530)
box(435,445,680,135,PB,BLUE);text(455,468,'Indexed Job · completions 3 · parallelism 2',28,BLUE,640);text(455,527,'Indexes 0, 1, 2; intended parallelism: two tasks.',22,width=640)
for x,index,body,fill,color in [
 (55,0,'Attempt → Succeeded\nIndex 0 completed.',PG,GREEN),
 (590,1,'Failed attempt → retry\nIndex 1 can run again.','#f6f7f9','#8d99a8'),
 (1125,2,'Queued / then executed\nWait for available parallelism.',PP,PURPLE)]:
 box(x,660,460,210,fill,color);icon('pod',x+20,679,45);text(x+85,685,'Task index '+str(index),28,color,350);text(x+20,765,body,24,width=420)
box(55,925,1530,90,'#f6f7f9','#8d99a8');text(78,943,'backoffLimit limits failure retries · activeDeadlineSeconds bounds Job duration · TTL can clean finished objects.\nA successful Pod exit is execution evidence; verify the intended durable business effect separately.',22,width=1480)
finish([
 ('Choose completion semantics','NonIndexed counts successes; Indexed tracks task indexes. Parallelism is a target, not an exactly-once guarantee.'),
 ('Separate restart from replacement','restartPolicy Never / OnFailure changes container retry behavior. Job control also creates replacement Pods.'),
 ('Bound failure and retain evidence','Retry limits, deadlines and cleanup serve different purposes. Retain logs and outcomes for diagnosis.'),
],[
 ('Retries can repeat side effects','→ idempotency + durable deduplication\nEven one completion / one parallelism can execute work more than once.'),
 ('More parallelism adds pressure','→ requests / quotas + dependency limits\nDatabase capacity may bottleneck before Node capacity.'),
 ('Completion needs a trigger','→ CronJob for calendar schedules\nA Job itself does not define a repeating schedule.'),
], 'A worker commits a payment then dies before reporting success. Can the Job retry? Who must prevent a duplicate effect?',
 'CRONJOBS · Add a calendar trigger, then reason about missed and overlapping executions.',
 'Jobs · Resource Management. Lab: three completed indexes and a bounded intentional failure; no exactly-once claim.')

begin(28,'cronjobs','28 · CronJobs — calendar triggers and missed runs',
      'CronJobs: turn calendar intent into Jobs',
      'A schedule is an approximate trigger. Job creation, Pod placement, execution and business completion are separate.',
      'Who starts tomorrow\'s task, handles lateness, and decides whether runs overlap?',
      'A laptop cron process depends on that machine. A CronJob stores the schedule and Job template in the cluster.',
      'Clock + CronJob controller → Job → Job controller → Pods; scheduler / kubelet execute work')
text(55,390,'2 · A SCHEDULED TIME IS NOT THE ACTUAL START OR FINISH',25,INK,1530)
for x,w,title,body in [
 (55,300,'CronJob','schedule + timeZone\nJob template + policy'),
 (435,300,'Job created','May be late or missed\nRetries + completion'),
 (815,300,'Pod execution','Scheduling + startup\nActual application work'),
 (1195,390,'Durable outcome','Verify the intended effect\nHandle duplicates explicitly')]:
 box(x,465,w,195,PB,BLUE);text(x+18,486,title,27,BLUE,w-36);text(x+18,555,body,22,width=w-36)
for a,b in [(365,425),(745,805),(1125,1185)]:arrow([(a,565),(b,565)])
text(55,715,'THREE INDEPENDENT CONTROLS',25,BLUE,1530)
for x,title,body in [
 (55,'startingDeadlineSeconds','How late may a missed\noccurrence start?'),
 (590,'concurrencyPolicy','Allow / Forbid / Replace\nScope: this CronJob\'s Jobs.'),
 (1125,'Job activeDeadlineSeconds','How long may the Job run?\nNot a schedule-start deadline.')]:
 box(x,775,460,175,PG,GREEN);text(x+18,797,title,25,GREEN,424);text(x+18,861,body,23,width=424)
box(55,980,1530,45,'#f6f7f9','#8d99a8');text(78,991,'suspend: true stops future starts; it does not stop Jobs already running. Template edits affect future Jobs.',21,width=1480)
finish([
 ('Make time explicit','Use spec.timeZone, e.g. Etc/UTC, and a five-field cron schedule. Controller availability matters.'),
 ('Expect imperfect triggering','Jobs may be duplicated or missed. Build idempotent work and an explicit missed-run recovery plan.'),
 ('Observe end to end','Track schedule, actual start, finish and business effect. History limits and TTL control retention.'),
],[
 ('Forbid can skip useful work','→ duration budgets + recovery policy\nIt is not a global distributed lock across all jobs or effects.'),
 ('Replace interrupts old execution','→ idempotent cancellation / retries\nStopping a Pod does not undo an already committed effect.'),
 ('Clock intent is not an SLA','→ alerts + durable task tracking\nA more capable workflow system may fit complex dependencies.'),
], 'Does suspend stop an already running Job? Is startingDeadlineSeconds the maximum runtime of the task?',
 'DAEMONSETS · Run an agent per eligible Node instead of per replica count or calendar occurrence.',
 'CronJob · Jobs. Lab: actual controller-created scheduled Job, then CronJob suspended again.')

begin(29,'daemonsets','29 · DaemonSets — one agent per eligible Node',
      'DaemonSets: reconcile Node coverage rather than replica count',
      'A Node-local agent should follow eligible Nodes as they appear and disappear.',
      'Every eligible Node needs an agent. How should its count follow the fleet?',
      'A Deployment manages interchangeable replicas. It does not express one agent for each eligible Node.',
      'DaemonSet controller → one Pod per eligible Node → scheduler assignment → kubelet runs the local agent')
text(55,390,'2 · DESIRED COVERAGE = ELIGIBLE NODES · illustrative three-Node fleet',25,INK,1530)
for x,title,body,eligible in [
 (55,'Node A · Linux','Eligible → one agent Pod',True),
 (590,'Node B · Linux','Eligible → one agent Pod',True),
 (1125,'Node C · other pool','Selector excludes this Node',False)]:
 box(x,455,460,340,PG if eligible else '#f6f7f9',GREEN if eligible else '#8d99a8');icon('node',x+18,478,48);text(x+85,483,title,27,GREEN if eligible else INK,350)
 text(x+18,565,body,23,width=424)
 if eligible:
  box(x+25,632,410,120,PP,PURPLE);icon('pod',x+45,656,43);text(x+107,663,'node-agent',27,PURPLE,300)
 else:text(x+25,668,'No desired Pod here.',25,width=410)
box(55,855,1530,160,PB,BLUE);text(78,878,'DaemonSet controller maintains membership; default scheduler still handles placement.',27,BLUE,1480)
text(78,942,'Node selection / affinity and taints still matter. Some infrastructure tolerations are added automatically.\nA desired Pod can still fail scheduling or startup; inspect desired, current, ready and available counts.',22,width=1480)
finish([
 ('Choose by Node eligibility','Use selectors / affinity for intended Nodes. No ordinary replicas setting defines this workload model.'),
 ('Observe replacement and rollout','Controller replaces a missing agent Pod. RollingUpdate / OnDelete govern template changes and disruption.'),
 ('Budget fleet-wide cost','Multiply each agent\'s CPU / memory requests by eligible Nodes. Agent overhead reduces application capacity.'),
],[
 ('Coverage is not application HA','→ Deployment / StatefulSet\nNode agents and application replicas solve different placement goals.'),
 ('Agents may need powerful access','→ least privilege + narrow mounts\nThis lab needs no privilege or host filesystem mounts.'),
 ('Node failure removes its agent','→ external telemetry + health checks\nA local observer cannot report reliably after its host disappears.'),
], 'Three replicas on one Node: Deployment or DaemonSet? If a new Node matches eligibility, what should the controller create?',
 'SAFE CHANGE & OPERATION · Revisit rollouts, disruption, observability, autoscaling and recovery.',
 'DaemonSet · Taints and Tolerations. Lab: one eligible Node and agent replacement; Node-add/remove behavior not exercised.')

(ROOT/'diagrams/20-29-resource-concepts.excalidraw').write_text(json.dumps(dict(
    type='excalidraw',version=2,source='https://excalidraw.com',elements=combined,
    appState=dict(viewBackgroundColor='#ffffff',gridSize=None),files=combined_files),indent=2))
