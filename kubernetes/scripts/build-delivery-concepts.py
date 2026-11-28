"""Build six delivery lesson drafts. Reviewed scenes are never overwritten."""
import base64,hashlib,json,textwrap
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'diagrams/drafts/39-44-delivery';OUT.mkdir(parents=True,exist_ok=True)
INK,BLUE,GREEN,PURPLE='#253347','#4263a8','#357a59','#7950a0'
PB,PG,PP,YELLOW,GRAY='#eff6ff','#effbf3','#f3eaff','#fff4cf','#f6f7f9'
previous=json.loads((ROOT/'diagrams/backups/live-before-concepts-39-44.excalidraw').read_text())
last=max((e for e in previous['elements'] if e['type']=='frame'),key=lambda e:e['y'])
X,Y=last['x'],last['y']+last['height']+100
combined=[];combined_files={}
def base(kind,x,y,w,h,**kw):
 n=len(elements);e=dict(id=f'delivery{number}-{n:03}',type=kind,x=X+x,y=Y+y,width=w,height=h,angle=0,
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

begin(39,'deployment-strategies','Deployment strategies — choose the change contract',
 'Choose version overlap, exposure, promotion evidence and recovery before choosing automation.',
 'A web release changes behavior. How much exposure and overlap can the system tolerate?',
 'Pod replacement, traffic selection and data compatibility solve different parts of the release problem.',
 'Delivery decision → workload templates + routing intent → controllers / data plane → user outcome')
text(55,402,'2 · FOUR OPTIONS   Canary and blue/green are patterns, not Deployment strategy enum values.',25,width=1530)
card(55,466,730,218,'Recreate · accept a replacement gap','Stop old workload Pods, then create new.\nUseful when overlap must be avoided.\nExternal writers still need coordination.',YELLOW,BLUE)
card(855,466,730,218,'RollingUpdate · bounded replacement','Gradually replace the Pod template.\nNeeds compatibility and spare capacity.\nReadiness is not a promotion analysis.',PB,BLUE)
card(55,730,730,218,'Canary · limit initial exposure','Keep stable and candidate versions.\nRoute a subset, observe, then decide.\nRequires meaningful comparison evidence.',PP,PURPLE)
card(855,730,730,218,'Blue/green · prepare then switch','Keep two environments; preview green.\nMove entry routing after validation.\nBudget overlap and old connections.',PG,GREEN)
text(55,984,'First ask: Can versions share data? Who controls exposure? What proves success? What does recovery restore?',22,width=1530)
finish([('State constraints','Name acceptable interruption, version/data compatibility, available capacity and the failure domain.'),('Choose the owner','Workload rollout and routing may have different owners. Helm and GitOps do not select a strategy for you.'),('Define gates and recovery','Name the signal, sample window, minimum evidence, stop rule and explicit recovery boundary.')],
 'Overlap costs capacity · Partial exposure needs routing · Old code may be incompatible with current data',
 'If old code cannot read the new schema, does switching traffic back guarantee recovery?',
 'CANARY RELEASE · Separate candidate capacity from candidate exposure.',
 'Kubernetes Deployments / Services; Gateway API traffic splitting. Decision criteria are course design guidance.')

begin(40,'canary-release','Canary release — expose a subset, learn, decide',
 'A second Deployment creates candidate capacity; a routing policy controls who sees it.',
 'Readiness passes, but real users may expose a regression. Can we limit initial impact?',
 'A full replacement exposes too much at once. A candidate needs a stable comparison and an explicit gate.',
 'Client → implemented routing policy → stable / canary Services → independent Deployments → Pods')
text(55,402,'2 · WEIGHTED ROUTE   Illustrative 95 : 5 weights; an implementation must enforce the HTTPRoute.',25,width=1530)
card(55,578,295,190,'Clients','Fresh requests\nChosen route',GRAY,BLUE,24)
card(440,552,370,242,'Router / gateway','Stable weight 95\nCanary weight 5\nSeparate from replicas',PB,BLUE,24)
arrow([(350,672),(430,672)])
arrow([(810,614),(890,614),(890,550),(1000,550)]);text(855,508,'95',22,BLUE,70)
arrow([(810,733),(890,733),(890,838),(1000,838)],PURPLE);text(855,805,'5',22,PURPLE,70)
card(1010,470,575,222,'web-stable Service','Deployment: stable\nReady backend Pods',PG,GREEN);icon('deploy',1480,550);icon('pod',1480,617)
card(1010,754,575,222,'web-canary Service','Deployment: candidate\nReady backend Pods',PP,PURPLE);icon('deploy',1480,834);icon('pod',1480,901)
text(55,835,'Observe both versions:\nerrors, latency and useful outcomes.\nPromote, hold or route back.',26,width=720)
text(55,984,'Replica ratios are a coarse alternative, not an exact request percentage. Connection reuse and cohorts matter.',22,width=1530)
finish([('Create isolated capacity','Use distinct selectors and workload ownership for stable and candidate. Check each version directly.'),('Control exposure','Use supported route weights or explicit cohort matching. A plain Service has no version-weight field.'),('Gate promotion','Compare useful outcomes over a defined window. Missing evidence means hold, then choose promotion or abort.')],
 'Small samples hide rare failures · Shared dependencies widen impact · Route-back cannot undo committed side effects',
 'Does one candidate Pod among ten guarantee exactly ten percent of user requests?',
 'BLUE/GREEN · Prepare a full target environment, then move the entry.',
 'Kubernetes Deployments / Services; Gateway API traffic splitting. Lab uses selector membership; weighted routing is unrun.')

begin(41,'blue-green','Blue/green releases — prepare, validate, switch',
 'Prepare a separate target before moving new traffic; retain an explicit recovery window.',
 'We want to validate the full new fleet before directing ordinary traffic to it.',
 'A second environment separates preparation from exposure. Routing propagation and shared data still matter.',
 'Entry Service selector → blue or green Ready backends; a preview Service reaches green before promotion')
text(55,402,'2 · SELECTOR CUTOVER   Solid blue = before; dashed green = intended new routing.',25,width=1530)
card(55,570,370,200,'web-active','Before: release=blue\nAfter: release=green',PB,BLUE,24)
arrow([(425,618),(670,618),(670,560),(955,560)],BLUE)
text(520,574,'before',23,BLUE,120)
arrow([(425,705),(670,705),(670,859),(955,859)],GREEN,True);text(700,818,'after',23,GREEN,120)
card(965,470,620,216,'Blue Deployment','Old version remains available\nfor the defined recovery window.',PB,BLUE);icon('deploy',1488,552)
card(965,754,620,216,'Green Deployment','New version and enough capacity\nPreview before active cutover.',PG,GREEN);icon('deploy',1488,836)
card(55,834,550,148,'web-preview → green','Independent pre-cutover test path',PG,GREEN,22)
text(55,984,'A selector update is not an atomic switch of every connection. Preview success does not prove active-path recovery.',22,width=1530)
finish([('Prepare green','Keep blue serving. Start enough green capacity and test configuration, dependencies and preview outcomes.'),('Change the entry','Update the active selector or supported router. Wait for propagation and test the real entry again.'),('Retire deliberately','Keep blue only as long as data compatibility and the recovery plan justify. Drain old work before removal.')],
 'Overlap increases cost · Existing connections can stay on blue · Shared databases are not versioned by a Service switch',
 'After a selector changes, must an already established connection immediately use green?',
 'HELM CHARTS · Package related resources without confusing packaging with traffic strategy.',
 'Kubernetes Services / labels / Deployments. Blue/green is a course composition of these mechanisms; cluster lab is unrun.')

begin(42,'helm-charts','Helm charts — package related Kubernetes intent',
 'Templates and values generate API objects; chart version, app version and image identity differ.',
 'The same web resources need repeatable names and environment-specific settings.',
 'Copied YAML drifts. A chart packages reusable templates, defaults, schema and optional dependencies.',
 'Chart + values → Helm rendering → manifests → Kubernetes API → workload controllers / Pods')
text(55,402,'2 · PACKAGE → RENDER → APPLY   The renderer is not the runtime controller.',25,width=1530)
card(55,477,420,275,'Chart source','Chart.yaml\nvalues.yaml\nvalues.schema.json\ntemplates/',YELLOW,BLUE,26)
card(610,477,420,275,'Helm + values','Render named resources\nValidate inputs\nReview generated intent',PB,BLUE,26)
card(1165,477,420,275,'Kubernetes API','Deployment + Service\nControllers reconcile\nPods execute',PG,GREEN,26);icon('api',1490,680)
arrow([(475,615),(600,615)]);arrow([(1030,615),(1155,615)])
card(55,820,730,188,'Standalone Helm CLI','install / upgrade create Helm release history.\nRollback restores release resources, not database time.',GRAY,BLUE,23)
card(855,820,730,188,'Argo CD using a Helm chart','Argo CD uses Helm to render templates.\nArgo CD owns the application lifecycle.',PP,PURPLE,23)
finish([('Make inputs explicit','Separate chart version, application label and image digest. Keep selectors stable and values bounded by schema.'),('Render and review','Lint and template with the pinned Helm version. Offline rendering is not cluster admission or serving proof.'),('Apply under one owner','Choose standalone Helm release management or a GitOps owner. Verify rollout and application outcome separately.')],
 'Template abstraction adds indirection · Rendered YAML needs review · Release rollback does not restore external state',
 'Does appVersion automatically change the image used by every chart template?',
 'CI/CD INTEGRATION · Build evidence and promote one identified artifact.',
 'Official Helm charts / values / template / upgrade / rollback; official Argo CD Helm integration. Helm 4.3.2 lab.')

begin(43,'cicd-integration','CI/CD integration — promote evidence with an artifact',
 'Automate repeatable checks and deployment handoffs while preserving artifact identity and ownership.',
 'Manual releases can deploy bytes that differ from the version that passed review and tests.',
 'A repeatable pipeline links source, artifact, reviewed deployment intent and observed outcomes.',
 'Source / CI runner → registry digest → reviewed environment intent → delivery owner → Kubernetes / user outcome')
text(55,402,'2 · A RELEASE IDENTITY CHAIN   Arrows are workflow handoffs, not Pod network packets.',25,width=1530)
for x,title,body in [(55,'Source commit','Review + automated checks'),(590,'Build artifact','Publish / identify image digest'),(1125,'Promote intent','Review environment change')]:
 card(x,480,460,185,title,body,PB,BLUE,22)
arrow([(515,575),(580,575)]);arrow([(1050,575),(1115,575)])
arrow([(1360,665),(1360,735),(285,735),(285,790)])
for x,title,body,fill,color in [(55,'Delivery owner','Direct deploy OR GitOps\nSerialize environment changes',YELLOW,BLUE),(590,'Kubernetes outcome','Admission → rollout → readiness\nThen verify the original operation',PG,GREEN),(1125,'Release evidence','Digest + source + intent revision\nResults + recovery decision',PP,PURPLE)]:
 card(x,805,460,190,title,body,fill,color,22)
arrow([(515,900),(580,900)]);arrow([(1050,900),(1115,900)])
finish([('Produce the artifact','Test and build controlled inputs. Preserve the image digest and source revision; promote those same bytes.'),('Gate and authorize','Separate untrusted checks from trusted deployment. Scope credentials and coordinate one writer per environment.'),('Verify and record','API acceptance and rollout success are intermediate evidence. Record smoke results, promotion and recovery intent.')],
 'More gates add delay · Long-lived credentials increase exposure · Concurrent jobs or reconcilers can fight over fields',
 'Does a green build job prove the intended artifact is running and serving correctly?',
 'GITOPS · Pull approved desired state and continuously attempt convergence.',
 'Official GitHub Actions workflows / deployment controls / OIDC; Kubernetes images / Deployments. Hosted CI is unrun.')

begin(44,'gitops','GitOps — version intent, pull, reconcile',
 'Approved declarations are pulled and compared with actual state by a software agent.',
 'One deployment command succeeds, but later drift silently separates the cluster from reviewed intent.',
 'Version history alone does not repair drift. Continuous reconciliation adds an explicit operating loop.',
 'Versioned desired-state source → GitOps agent → Kubernetes API → built-in workload loops → actual execution')
text(55,402,'2 · TWO LEVELS OF RECONCILIATION   GitOps owns declarations; workload controllers still own Pods.',25,width=1530)
card(55,490,420,255,'Versioned source','Declarative intent\nApproved commit / artifact\nHistory and review',PB,BLUE,25)
card(610,490,420,255,'GitOps agent','Pull + render desired state\nCompare managed fields\nApply under configured policy',PP,PURPLE,24)
card(1165,490,420,255,'Kubernetes','Stored API objects\nControllers + scheduler\nKubelet → Pods',PG,GREEN,24);icon('api',1490,680)
arrow([(475,600),(600,600)]);text(490,555,'pull',20,width=100)
arrow([(1030,600),(1155,600)]);text(1045,555,'apply',20,width=100)
arrow([(1365,745),(1365,800),(820,800),(820,745)],PURPLE);text(1060,766,'observe / compare',20,PURPLE,270)
card(55,860,730,150,'Argo CD policy is explicit','Auto-sync, self-heal and pruning are distinct settings.',GRAY,BLUE,22)
card(855,860,730,150,'Three separate success questions','Synced intent? Healthy resources? Useful user outcome?',YELLOW,BLUE,22)
finish([('Version desired state','Declare controlled inputs and owners. GitOps principles require versioned immutable history, automatic pull and continuous reconciliation.'),('Reconcile with policy','Configure drift repair and deletion deliberately. Avoid fighting an HPA or another resource owner.'),('Recover through intent','Change or revert the authoritative source. A live-only undo may be overwritten; verify sync, health and outcome.')],
 'Reconciliation can amplify a bad change · Pruning can remove resources · Git history does not back up application data',
 'If Git still requests the bad version, will a live-only rollback remain stable under self-heal?',
 'SERVICEACCOUNTS + RBAC · Define identity and permissions for these automation actors.',
 'OpenGitOps principles; official Argo CD auto-sync / health / Helm integration; Kubernetes declarative management.')

(OUT/'39-44-delivery-concepts.excalidraw').write_text(json.dumps(dict(type='excalidraw',version=2,source='https://excalidraw.com',elements=combined,appState=dict(viewBackgroundColor='#ffffff',gridSize=None),files=combined_files),indent=2)+'\n')
