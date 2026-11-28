"""Build eight staff-engineering lesson drafts. Reviewed scenes are never overwritten."""
import base64,hashlib,json,textwrap
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'diagrams/drafts/45-52-staff';OUT.mkdir(parents=True,exist_ok=True)
INK,BLUE,GREEN,PURPLE='#253347','#4263a8','#357a59','#7950a0'
PB,PG,PP,YELLOW,GRAY='#eff6ff','#effbf3','#f3eaff','#fff4cf','#f6f7f9'
previous=json.loads((ROOT/'diagrams/backups/live-before-concepts-45-52.excalidraw').read_text())
last=max((e for e in previous['elements'] if e['type']=='frame'),key=lambda e:e['y'])
X,Y=last['x'],last['y']+last['height']+100
combined=[];combined_files={}
def base(kind,x,y,w,h,**kw):
 n=len(elements);e=dict(id=f'staff{number}-{n:03}',type=kind,x=X+x,y=Y+y,width=w,height=h,angle=0,
 strokeColor=INK,backgroundColor='transparent',fillStyle='solid',strokeWidth=1.6,strokeStyle='solid',roughness=0,opacity=100,
 groupIds=[],frameId=frame,roundness=None,seed=194000+n,version=1,versionNonce=204000+n,isDeleted=False,boundElements=None,
 updated=1795863600000,link=None,locked=False);e.update(kw);elements.append(e);return e

def text(x,y,s,size=24,color=INK,width=500):
 return base('text',x,y,width,len(s.splitlines())*size*1.25,text=s,originalText=s,fontSize=size,fontFamily=5,
 customData={'preserveLines':True},textAlign='left',verticalAlign='top',containerId=None,autoResize=False,lineHeight=1.25,strokeColor=color)
def box(x,y,w,h,fill=GRAY,color='#8d99a8'):return base('rectangle',x,y,w,h,backgroundColor=fill,strokeColor=color,roundness={'type':3})
def arrow(points,color=BLUE,dashed=False):
 x,y=points[0];return base('arrow',x,y,max(a for a,b in points)-min(a for a,b in points),max(b for a,b in points)-min(b for a,b in points),
 points=[[a-x,b-y] for a,b in points],startBinding=None,endBinding=None,startArrowhead=None,endArrowhead='arrow',strokeColor=color,strokeWidth=2,strokeStyle='dashed' if dashed else 'solid',elbowed=False)
def icon(name,x,y,size=48):
 raw=(ROOT/f'diagrams/icons/{name}.svg').read_bytes();fid=hashlib.sha256(raw).hexdigest()[:40]
 files[fid]=dict(id=fid,mimeType='image/svg+xml',created=1795863600000,dataURL='data:image/svg+xml;base64,'+base64.b64encode(raw).decode())
 return base('image',x,y,size,size,fileId=fid,status='saved',scale=[1,1],crop=None)
def card(x,y,w,h,title,body,fill=PB,color=BLUE,size=25):
 box(x,y,w,h,fill,color);text(x+22,y+20,title,28,color,w-44);text(x+22,y+77,body,size,INK,w-44)
def begin(n,sl,title,sub,problem,context,locator):
 global number,slug,frame,elements,files
 number,slug=n,sl;frame=f'k8s-concept-{n}-{sl}';elements=[];files={}
 e=base('frame',0,0,1640,1800,name=f'{n} · {title}',frameId=None);e['id']=frame
 text(55,30,title,38,width=1530);text(55,90,sub,24,width=1530)
 box(55,145,1530,125);text(78,162,'1 · PROBLEM   '+problem,26,width=1480);text(78,216,context,22,width=1480)
 box(55,298,1530,65,GRAY,'#d7dce3');text(78,319,'LOCATOR   '+locator,21,width=1480)
def finish(steps,trades,prediction,next_text,sources):
 global Y
 text(55,1055,'3 · MECHANISM MAP   Read left to right; numbered arrows explain the sequence.',25,width=1530)
 for i,(x,(title,body)) in enumerate(zip((55,590,1125),steps),1):
  box(x,1100,460,205);head='\n'.join(textwrap.wrap(f'{i} · {title}',32));text(x+20,1118,head,22,width=420)
  body='\n'.join(textwrap.wrap(body,36));text(x+20,1124+len(head.splitlines())*27.5,body,20,width=420)
 for i,(a,b) in enumerate(((515,585),(1050,1120)),1):arrow([(a,1200),(b,1200)],'#657285');text(a+15,1165,str(i),18,width=35)
 box(55,1330,1530,75,GRAY,'#d7dce3');text(78,1342,'\n'.join(textwrap.wrap('Tradeoffs: '+trades,123)),19,width=1480)
 box(55,1430,1530,115);text(78,1447,'4 · PREDICT BEFORE YOU RUN THE LAB',25,width=1480)
 text(78,1494,prediction,22,width=1480)
 text(55,1600,'NEXT: '+next_text,23,width=1530)
 text(55,1664,'\n'.join(textwrap.wrap('Official: '+sources,145)),18,'#617080',1530)
 scene=dict(type='excalidraw',version=2,source='https://excalidraw.com',elements=elements,appState=dict(viewBackgroundColor='#ffffff',gridSize=None),files=files)
 (OUT/f'{number}-{slug}.excalidraw').write_text(json.dumps(scene,indent=2)+'\n')
 combined.extend(elements);combined_files.update(files);print(number,slug,len(elements));Y+=1900

begin(45,'control-plane-resilience','Control plane resilience — preserve coordination',
 'Separate API reachability, controller leadership, etcd quorum and existing workload execution.',
 'One control-plane machine fails. Which decisions stop, and which requests can still work?',
 'More API servers do not repair a lost etcd majority. Failure placement and dependencies matter.',
 'Clients → healthy API entry → API servers → etcd voting majority; controllers / scheduler use the API')
text(55,402,'2 · THREE VOTERS, THREE DOMAINS   Illustrative placement; all members must still communicate.',25,width=1530)
card(55,468,1530,125,'API entry + API server replicas','Reachability and usable API capacity are separate from consensus membership.',PB,BLUE,23)
for x,title,body in [(55,'Zone A · voter 1','etcd vote + durable log'),(590,'Zone B · voter 2','etcd vote + durable log'),(1125,'Zone C · voter 3','etcd vote + durable log')]:
 card(x,670,460,190,title,body,PG,GREEN,22);icon('etcd',x+350,784)
for x in (285,820,1355):arrow([(x,593),(x,660)])
card(55,900,730,115,'One voter lost: 2 of 3 may progress','Requires a communicating healthy majority.',PG,GREEN,21)
card(855,900,730,115,'Two voters lost: 1 of 3 cannot commit','Existing application paths may still serve.',YELLOW,BLUE,21)
finish([('Map dependency paths','Draw API entry, API servers, etcd voters, controller leadership and worker paths. Name the failed capability.'),('Protect a real majority','Quorum counts configured voters, not Pods or API replicas. Separate failure domains and budget disk/network latency.'),('Verify useful recovery','Check API operations, scheduling/reconciliation and user traffic independently. Managed services have their own owner contract.')],
 'More voters add coordination cost · Stacked roles share failure fate · Replication does not replace a recoverable backup',
 'Do four voters tolerate more failed voters than three? Does API loss instantly kill all existing Pods?',
 'BACKUP / RESTORE + DR · Recover from lost or corrupted state, not just failed processes.',
 'Kubernetes components / kubeadm HA topologies; etcd 3.6 FAQ / hardware. Quorum models are offline, not Raft fault tests.')

begin(46,'backup-disaster-recovery','Backup and disaster recovery — prove recoverability',
 'Recover the service and its consistent data, not only an API endpoint or a snapshot file.',
 'Replication kept a mistaken deletion consistent. What recoverable state and procedure remain?',
 'Availability handles some failures; backups and rehearsed recovery address different loss scenarios.',
 'Recovery inventory → protected copies + keys / config → isolated restore → application validation → service recovery')
text(55,402,'2 · A RECOVERY SET HAS SEVERAL PLANES   etcd state is not application-volume content.',25,width=1530)
for x,title,body,fill,col in [(55,'API / control plane','etcd snapshot\nCluster config + required keys',PB,BLUE),(590,'Application data','Database / volume backups\nObject stores and dependencies',PG,GREEN),(1125,'Rebuild inputs','Images + source / charts\nDNS / network / access setup',PP,PURPLE)]:
 card(x,470,460,240,title,body,fill,col,23)
for x in (285,820,1355):arrow([(x,710),(x,770)])
card(55,790,730,206,'RPO · recoverable point','Failure 08:00; usable point 07:40\nPotential loss interval = 20 minutes\nA 15-minute target is missed.',YELLOW,BLUE,23)
card(855,790,730,206,'RTO · restore useful service','Detect + provision + restore + validate\nExample sequential total = 42 minutes\nA 30-minute target is missed.',PG,GREEN,23)
finish([('Inventory the recovery set','Identify every durable store, rebuild input, key and external dependency. Define consistency and recovery ownership.'),('Restore in isolation','Validate the copy and the version-specific restore procedure. etcd recovery also has membership and watch-revision concerns.'),('Measure the useful outcome','Time the whole recovery path and verify application invariants. A successful backup job or file hash is incomplete evidence.')],
 'Fresh copies cost resources · Consistent cuts can complicate recovery · A logically correct restore may still miss RTO',
 'Does an etcd snapshot contain PVC filesystem bytes? Does a valid file hash prove the application is recovered?',
 'UPGRADES + API COMPATIBILITY · Change platform versions without breaking their consumers.',
 'Kubernetes operating etcd / encryption; etcd 3.6 recovery; Google Cloud DR planning. Lab restores public JSON only.')

begin(47,'upgrades-api-compatibility','Upgrades and APIs — manage compatibility over time',
 'A healthy old cluster is not evidence that clients and persisted workloads will survive an upgrade.',
 'The target API server stops serving a version still used by a chart or an operator.',
 'Changing binary versions, accepted APIs and client assumptions are related but separate migrations.',
 'Source / rendered manifests + clients → target served APIs → storage / conversion → controllers → workload behavior')
text(55,402,'2 · TWO GATES   Version skew is necessary evidence; API and behavioral compatibility need their own checks.',25,width=1530)
card(55,470,730,230,'Component compatibility','Example API servers: 1.36 and 1.37\nA kubelet at 1.37 is too new for 1.36.\nUse the intersection of skew constraints.',PB,BLUE,24)
card(855,470,730,230,'API / semantic compatibility','policy/v1beta1 PDB removed in 1.25\nUse policy/v1; review selector behavior.\nA string replacement is not a full migration.',YELLOW,BLUE,24)
card(55,785,460,210,'Discover consumers','Source + rendered charts\nLive clients / audit evidence\nAdd-ons and operators',PP,PURPLE,23)
card(590,785,460,210,'Rehearse target','Admission / conversion\nUpgrade order + drain\nWorkload / restore checks',PG,GREEN,23)
card(1125,785,460,210,'Progress with gates','Observe old/new overlap\nPause on evidence gaps\nOwn the recovery path',PB,BLUE,23)
arrow([(515,887),(580,887)]);arrow([(1050,887),(1115,887)])
finish([('Build the compatibility map','Inventory the platform, clients, plugins and rendered resources. Check their specific supported versions and API usage.'),('Migrate and rehearse','Update consumers before removal, then test target semantics and recovery. A manifest scanner covers only what it knows.'),('Upgrade under a runbook','Follow the distribution/provider sequence. Verify skew during the transition and useful outcomes after each stage.')],
 'Long overlap adds combinations · Unsupported APIs block changes · Downgrade and data rollback cannot be assumed',
 'If a YAML scanner finds no removed APIs, does that prove every running client and add-on is compatible?',
 'FAILURE DOMAINS · Place redundancy so one event does not remove all copies.',
 'Kubernetes version-skew policy / API deprecation guide / policy / kubeadm upgrade. Examples are checked against consulted policy.')

begin(48,'failure-domain-design','Failure domains — separate correlated failures',
 'Replica count matters only alongside placement, dependency topology and surviving usable capacity.',
 'Three replicas share one zone. A zone event removes all useful application capacity.',
 'A replica is not an independent failure domain; data and control-plane dependencies also have placement.',
 'Failure model → topology labels / placement constraints → compute + storage + dependencies → surviving user capacity')
text(55,402,'2 · THREE-ZONE MODEL   Six web slots, two per zone; each zone has four usable slots.',25,width=1530)
for x,title,body,fill,col in [(55,'Zone A · lost','2 running copies lost\n0 usable slots remain',YELLOW,BLUE),(590,'Zone B · survives','2 copies already running\n4 total usable slots',PG,GREEN),(1125,'Zone C · survives','2 copies already running\n4 total usable slots',PG,GREEN)]:
 card(x,470,460,245,title,body,fill,col,24);icon('node',x+340,638)
card(55,810,730,192,'Aggregate recovery capacity','8 surviving slots ≥ 6 desired copies.\nReplacement still needs per-Node fit,\nplacement rules and dependency access.',PB,BLUE,23)
card(855,810,730,192,'Hard policy can still block','Requiring three eligible domains\nmay prevent placement with only two.\nStorage topology may narrow choices too.',PP,PURPLE,23)
finish([('Name correlated events','Model host, rack, zone, region and shared services. Check control plane, data and traffic paths, not only app replicas.'),('Place and reserve capacity','Choose labels, spread/affinity and storage topology. Evaluate both normal cost and the capacity after a declared loss.'),('Exercise the full dependency set','Validate degraded placement and useful requests. Zone labels and PDBs alone do not prove zone-outage recovery.')],
 'Hard spread can block recovery · Cross-domain traffic costs latency/money · Shared data or DNS can dominate the outcome',
 'If enough CPU survives but the volume is restricted to the failed zone, is recovery capacity actually usable?',
 'MULTI-TENANCY · Choose the boundaries that different teams or customers really need.',
 'Kubernetes multiple zones / topology spread / StorageClasses. Capacity arithmetic is a model; no zone outage is induced.')

begin(49,'multi-tenancy','Multi-tenancy — choose the sharing boundary',
 'Names, authorization, runtime isolation, fair access and recovery ownership are separate dimensions.',
 'Teams want shared efficiency without one tenant exhausting or changing everyone else’s environment.',
 'A namespace scopes resources; it does not by itself isolate every API, Node, network path or dependency.',
 'Tenant identity / policy → namespace or virtual API boundary → shared or separate execution / infrastructure')
text(55,402,'2 · SHARING CHOICES   Stronger separation costs resources and operations; inspect every layer.',25,width=1530)
card(55,470,460,235,'Namespaces','Separate resource scope\nPolicy + quotas still needed\nCluster-scoped APIs shared',PB,BLUE,23)
card(590,470,460,235,'Virtual control planes','Separate tenant API surfaces\nHost worker isolation remains\nExtra control-plane overhead',PP,PURPLE,23)
card(1125,470,460,235,'Separate clusters','Separate cluster control loops\nHigher fleet / capacity cost\nExternal services may be shared',PG,GREEN,23)
card(55,805,730,195,'Quota admission example','CPU request quota = 2000m\nFive requests of 400m use the quota.\nThe sixth exceeds this teaching budget.',YELLOW,BLUE,23)
card(855,805,730,195,'Quota is not a reservation','It bounds admitted resource accounting.\nIt does not create worker capacity,\nprove isolation or cap every provider bill.',GRAY,BLUE,23)
finish([('Define the tenant contract','State trust, allowed scope, noisy-neighbor tolerance and ownership. Choose boundaries from those requirements.'),('Compose the controls','Names, access, network/runtime policy and quota solve distinct problems. Security mechanism details are deferred.'),('Verify shared failure paths','Include cluster-wide extensions, API pressure, worker contention, telemetry and data. Document who owns cross-tenant recovery.')],
 'Sharing improves utilization · Quotas may block admission · Dedicated Nodes do not isolate a shared control plane',
 'Does a namespace CPU quota guarantee that amount of physical capacity or complete tenant isolation?',
 'CAPACITY + COST · Budget useful service capacity rather than CPU totals alone.',
 'Kubernetes multi-tenancy / ResourceQuota / LimitRange. No access policy or tenant separation is installed by this lab.')

begin(50,'capacity-cost','Capacity and cost — budget useful headroom',
 'Requests, runtime usage, placement, failure reserve and financial allocation answer different questions.',
 'Normal load fits cheaply, but a surge or Node loss leaves desired replicas Pending.',
 'Autoscaling has delay and constraints. Cost optimization must retain the service’s failure and change budget.',
 'Demand / requests → feasible Node packing + overhead / reserve → provider assets → workload / shared / idle cost')
text(55,402,'2 · SYNTHETIC MODEL   Each Node: 3700m CPU and 7680 MiB after the model’s agent allowance.',25,width=1530)
card(55,470,460,240,'Base demand','6 Pods × (1000m, 2048 MiB)\n3 Pods fit per Node.\n2 Nodes fit ordinary demand.',PB,BLUE,22)
card(590,470,460,240,'Failure reserve','3 Nodes → lose 1 → 2 remain.\nBase demand can still fit.\nA simultaneous surge needs more.',PG,GREEN,22)
card(1125,470,460,240,'Placement fragmentation','3 Pods × 1600m on 3000m Nodes\nAggregate CPU suggests 2 Nodes;\nper-Node fit requires 3.',YELLOW,BLUE,22)
card(55,805,730,195,'Illustrative monthly cost','3 × 0.25 units/hour × 730 h = 547.50\nOther / shared costs = 120.00\nTotal = 667.50 currency units',PP,PURPLE,23)
card(855,805,730,195,'Different accounting views','Provider cost, workload allocation,\nshared overhead and idle are distinct.\nSynthetic rates are not a price quote.',GRAY,BLUE,23)
finish([('Measure and model demand','Use resource requests and actual usage. Include agents, storage, topology, per-Node fit, rollout and a declared failure.'),('Price the operating policy','Separate asset charges, allocation and shared/idle policy. Model the time window and useful-unit denominator explicitly.'),('Optimize under a guarantee','Right-size or consolidate only within the required recovery and SLO budget. Verify end-to-end outcomes, not savings alone.')],
 'Spare capacity costs money · Low requests can hide pressure · Idle accounting is not proof that capacity is safe to remove',
 'Can a fleet fit by aggregate CPU yet fail per-Node placement? Is quota the same thing as a provider spending cap?',
 'SLOS · Define the useful outcome that capacity and delivery decisions must protect.',
 'Kubernetes resources / Node autoscaling / large clusters; official OpenCost specification. All example prices are invented.')

begin(51,'slos','SLOs — turn user outcomes into an operating budget',
 'Define the measured population and good event before choosing targets, alerts or release policy.',
 'Pods look healthy, but users see failures. Which reliability promise should guide our decisions?',
 'An SLI measures an outcome; an SLO sets a target over a window; an error budget limits tolerated bad events.',
 'User operation → trustworthy measurement → good / eligible events → SLO budget → alert / release / recovery decisions')
text(55,402,'2 · REQUEST-BASED EXAMPLE   30-day window; one million eligible requests; target 99.9%.',25,width=1530)
card(55,470,460,235,'Measured SLI','400 bad; 999600 good\nSLI = 99.96%\nGood / eligible is explicit.',PG,GREEN,25)
card(590,470,460,235,'Budget','Allowed bad = 1000\nConsumed = 400\nRemaining = 600 requests',PB,BLUE,25)
card(1125,470,460,235,'Current burn','1h: 200 / 10000 bad → 20×\n5m: 50 / 2000 bad → 25×\nBoth exceed a 14.4× gate.',YELLOW,BLUE,24)
card(55,805,730,195,'Averages can hide urgent risk','A healthy monthly ratio can coexist\nwith rapid current budget consumption.\nUse suitable long and short windows.',PP,PURPLE,23)
card(855,805,730,195,'Missing data needs its own meaning','No samples is not automatically success.\nInstrument at the relevant boundary;\ntest alert evaluation and delivery.',GRAY,BLUE,23)
finish([('Define eligibility and good','Name the user journey, measurement boundary, exclusions, latency/success rule and window. Agree on the target and owner.'),('Calculate and detect risk','Compute budget and burn from valid samples. Use chosen multi-window policies and handle low traffic or absent telemetry.'),('Make a decision','Define who holds promotion, restores service or accepts risk. Test notification delivery and revisit the target with evidence.')],
 'Higher targets cost resources · Poor denominators mislead · A configured rule does not prove an alert reaches a responder',
 'Can a 99.96% monthly SLI and a high current burn rate both be true? Is request error budget always downtime minutes?',
 'PLATFORM INTERFACES + OWNERSHIP · Make the supported contract and recovery responsibility explicit.',
 'Official Google SRE Workbook: Implementing SLOs / Alerting on SLOs; Kubernetes metrics. Arithmetic is synthetic, not live telemetry.')

begin(52,'platform-interfaces-ownership','Platform interfaces — expose a supportable contract',
 'Make useful intent easy to express and failure ownership easy to identify.',
 'Every team must understand every Kubernetes knob, yet nobody owns failures between the layers.',
 'A platform contract narrows supported choices, states guarantees and limits, and assigns operational responsibility.',
 'Team intent → supported interface / validation → rendered or reconciled API objects → observed service + support owner')
text(55,402,'2 · SMALL TEACHING INTERFACE   Plain course input → local renderer; no new Kubernetes API is installed.',25,width=1530)
card(55,470,420,235,'Team request','service + owner\nimage digest + replicas\nresource budget + SLO ref',PB,BLUE,24)
card(610,470,420,235,'Platform contract','Validate supported inputs\nStable naming / defaults\nExpose outcome and limits',PP,PURPLE,24)
card(1165,470,420,235,'Kubernetes intent','Deployment + Service\nBuilt-in control loops\nUseful behavior still verified',PG,GREEN,24);icon('api',1490,638)
arrow([(475,588),(600,588)]);arrow([(1030,588),(1155,588)])
card(55,805,460,195,'Application team','Business behavior + data\nWorkload-specific readiness\nApplication recovery decisions',PB,BLUE,23)
card(590,805,460,195,'Platform team','Supported interface + add-ons\nReconciliation / observability\nEscalation across boundaries',PP,PURPLE,23)
card(1125,805,460,195,'Infrastructure provider','Promised managed capabilities\nProvider recovery boundaries\nPlatform verifies its dependency',PG,GREEN,23)
finish([('Design a narrow interface','Start with team tasks and supported guarantees. Version the input contract and name defaults, rejection and escape paths.'),('Expose actionable outcomes','Distinguish accepted input, generated intent, controller progress and useful service. Keep one owner for each managed field.'),('Operate as a product','Assign primary responders, escalation and recovery duties. Measure adoption, lead time, reliability, cost and toil together.')],
 'Abstraction hides detail · Too many knobs destroy the contract · Shared responsibility needs explicit handoffs, not vague ownership',
 'If input validates and YAML renders, has the platform proved the user’s service is healthy and recoverable?',
 'SECURITY + EXTENSION LATER · Return to ServiceAccounts, RBAC, admission and custom controllers when requested.',
 'Kubernetes overview / API / extension mechanisms; Google SRE SLO guidance. Interface and ownership matrix are course designs.')

(OUT/'45-52-staff-concepts.excalidraw').write_text(json.dumps(dict(type='excalidraw',version=2,source='https://excalidraw.com',elements=combined,appState=dict(viewBackgroundColor='#ffffff',gridSize=None),files=combined_files),indent=2)+'\n')
