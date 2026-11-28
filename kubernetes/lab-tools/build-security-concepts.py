"""Build six security and extension lesson drafts. Reviewed scenes are never overwritten."""
import base64,hashlib,json,textwrap
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'diagrams/drafts/53-58-security-extension';OUT.mkdir(parents=True,exist_ok=True)
INK,BLUE,GREEN,PURPLE='#253347','#4263a8','#357a59','#7950a0'
PB,PG,PP,YELLOW,GRAY='#eff6ff','#effbf3','#f3eaff','#fff4cf','#f6f7f9'
previous=json.loads((ROOT/'diagrams/backups/live-before-concepts-53-58.excalidraw').read_text())
last=max((e for e in previous['elements'] if e['type']=='frame'),key=lambda e:e['y'])
X,Y=last['x'],last['y']+last['height']+100
combined=[];combined_files={}
def base(kind,x,y,w,h,**kw):
 n=len(elements);e=dict(id=f'security{number}-{n:03}',type=kind,x=X+x,y=Y+y,width=w,height=h,angle=0,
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

begin(53,'serviceaccounts-authentication','ServiceAccounts — give workloads an identity',
 'Identify the API caller before deciding what it may do or which object changes are acceptable.',
 'A web Pod needs API access. Whose credentials should it use, and how long should they live?',
 'Workload identity, credential validity and granted permissions are separate concerns.',
 'Pod → projected credential → API authentication → caller identity → authorization → admission on writes')
text(55,402,'2 · FOLLOW THE CREDENTIAL   Normal modern Pod projection; no real token is printed or created here.',25,width=1530)
card(55,470,460,235,'web Pod · namespace apps','serviceAccountName: web-reader\nProjected token when enabled\nClient must handle token rotation',PP,PURPLE,22);icon('pod',433,637)
card(590,470,460,235,'API authentication','Validate token / audience / time\nCheck applicable bound identity\nEstablish caller + groups',PB,BLUE,22);icon('api',967,637)
card(1125,470,460,235,'Identity, then permission','system:serviceaccount:\napps:web-reader\nRBAC grants are separate',PG,GREEN,22)
arrow([(515,585),(580,585)]);arrow([(1050,585),(1115,585)])
card(55,805,730,195,'No API credential needed?','automountServiceAccountToken: false\nAvoid the automatic credential mount.\nThis does not remove all identity or access.',YELLOW,BLUE,23)
card(855,805,730,195,'Different trust destinations','A token audience is not an RBAC rule.\nCloud identity needs a configured trust.\nServiceAccount is not a registry password.',GRAY,BLUE,23)
finish([('Choose a workload identity','Use a dedicated namespaced ServiceAccount when the workload needs a distinct identity. Human identities usually come from external authentication.'),('Use bounded credentials','Prefer short-lived TokenRequest / projected credentials. Kubelet rotates projected tokens; the client must reload them. Avoid static long-lived tokens.'),('Trace the next decision','Authentication establishes identity. Authorization grants actions. Admission checks matching writes. Test each boundary independently.')],
 'Shared identities widen blast radius · Rotation needs client support · A valid identity does not guarantee permission',
 'Does a valid ServiceAccount token grant Secret access? Does disabling automount revoke every possible credential?',
 'RBAC · Grant the minimum API actions at the intended scope.',
 'Kubernetes ServiceAccounts / authentication / configure ServiceAccount. Token checks in the lab are metadata models, not cryptographic verification.')

begin(54,'rbac','RBAC — grant actions at an explicit scope',
 'Connect a subject to allowed API operations; namespace, resource and verb all matter.',
 'web-reader must read one ConfigMap, but must not gain every workload permission.',
 'Authentication answers who. RBAC answers whether that subject has a matching grant.',
 'Authenticated subject → RoleBinding / ClusterRoleBinding → Role / ClusterRole rules → API authorization')
text(55,402,'2 · ONE NAMESPACED GRANT   RoleBinding in apps connects an identity to reusable rules.',25,width=1530)
card(55,470,460,235,'Subject','ServiceAccount web-reader\nIdentity namespace: apps\nCaller of the API request',PP,PURPLE,23)
card(590,470,460,235,'RoleBinding · apps','Selects the subject\nReferences a Role or ClusterRole\nGrant applies within apps',PB,BLUE,22)
card(1125,470,460,235,'Role · config-reader','apiGroups: [" "] → core: ""\nresources: [configmaps]\nget only; name: web-config',PG,GREEN,22)
# Keep the exact core group visible without misleading whitespace.
elements[-1]['text']=elements[-1]['originalText']='apiGroups: [""]  (core group)\nresources: [configmaps]\nget only; name: web-config'
arrow([(515,585),(580,585)]);arrow([(1050,585),(1115,585)])
card(55,805,730,195,'Selected request results','get apps/web-config → granted\nget apps/other-config → no matching grant\nlist configmaps / read Secrets → no grant',YELLOW,BLUE,22)
card(855,805,730,195,'Grants are additive','An empty Role cannot cancel another grant.\nClusterRole via RoleBinding stays scoped.\nReview all bindings and escalation paths.',GRAY,BLUE,23)
finish([('Describe exact API work','Name the subject, namespace, API group, resource, subresource and verb. get, list and watch are different grants; pods/log is a separate resource path.'),('Bind rules at the right scope','Role is namespaced; ClusterRole is cluster-scoped. A RoleBinding can reuse ClusterRole rules within its namespace. Avoid wildcard grants.'),('Check effective access','Combine applicable grants. Review bind, escalate, impersonate and workload-creation paths. Admission can still reject an authorized write.')],
 'Fine grants need maintenance · Wildcards include future scope · RBAC has no explicit deny rule to override broad access',
 'Does binding a ClusterRole through a RoleBinding grant cluster-wide access? Can an empty Role subtract permission?',
 'POD SECURITY · Constrain what an admitted workload may do on its host.',
 'Kubernetes RBAC reference / good practices / authorization. Local evaluator covers selected resource rules only, not the full authorizer chain.')

begin(55,'pod-security','Pod security — constrain workload execution',
 'API permissions do not define the host privileges or runtime isolation of the resulting process.',
 'An authorized Deployment requests a privileged container. Who protects the worker host?',
 'Security context declares execution settings; admission constrains input; runtime support still matters.',
 'Deployment template → Pod Security Admission → stored Pod → kubelet / container runtime → host execution')
text(55,402,'2 · THREE DIFFERENT JOBS   Policy level and operating-system/runtime behavior must agree.',25,width=1530)
card(55,470,460,235,'Pod Security Standards','Privileged: broad allowance\nBaseline: common protections\nRestricted: stronger requirements',PB,BLUE,22)
card(590,470,460,235,'Namespace policy modes','enforce → reject violating Pods\nwarn → user-facing warning\naudit → audit annotation',YELLOW,BLUE,23)
card(1125,470,460,235,'Linux security context','runAsNonRoot: true\nallowPrivilegeEscalation: false\nDrop ALL; seccomp RuntimeDefault',PG,GREEN,22);icon('node',1507,637)
arrow([(515,585),(580,585)]);arrow([(1050,585),(1115,585)])
card(55,805,730,195,'Deployment acceptance is not Pod success','PSA enforce applies to resulting Pods.\nWorkload templates receive warn/audit.\nA controller can fail to create its Pods.',PP,PURPLE,23)
card(855,805,730,195,'Know the boundary','Pin policy version; review all containers.\nA restricted Pod is not a complete sandbox.\nNetwork, credentials and data need controls.',GRAY,BLUE,23)
finish([('Choose supported execution','Start from application needs, trust and host impact. Use Linux-specific settings deliberately; rules can depend on OS and Kubernetes policy version.'),('Roll out a policy deliberately','Use warnings/audit, fix templates, then enforce. Review exemptions and pin policy versions.'),('Verify actual behavior','Check Pod admission, image/user compatibility and runtime behavior. PSS field conformance alone does not prove business safety or full tenant isolation.')],
 'Stronger defaults may break images · Exemptions weaken coverage · Hardening needs network, identity and data boundaries too',
 'Can a Deployment be accepted while its Pods are rejected by PSA? Does a Restricted profile prove complete isolation?',
 'ADMISSION + POLICY · Validate the final object before persistence, with an explicit failure contract.',
 'Kubernetes Pod Security Standards / Admission / security context. Lab checks a Linux field subset; it is not the full Restricted standard.')

begin(56,'admission-policy','Admission and policy — guard API changes',
 'An authorized caller may still propose an object that violates the platform contract.',
 'A team can create Deployments, but a request exceeds the supported replica budget.',
 'Admission evaluates matching changes before persistence; it does not continuously repair runtime drift.',
 'Request → authentication → authorization → mutating admission → validating admission → persisted intent')
text(55,402,'2 · WRITE PATH   Simplified ordering; reads bypass admission and schemas have their own checks.',25,width=1530)
card(55,470,460,235,'Identify + authorize','Who is the caller?\nIs this API action allowed?\nPermission does not imply valid intent.',PB,BLUE,22)
card(590,470,460,235,'Mutate, then validate','Apply matching defaults/mutations\nValidate the resulting object\nRejection prevents this write',PP,PURPLE,22)
card(1125,470,460,235,'Persist, then reconcile','Store accepted intent\nControllers attempt useful state\nAdmission success is not readiness',PG,GREEN,22);icon('api',1507,637)
arrow([(515,585),(580,585)]);arrow([(1050,585),(1115,585)])
card(55,805,730,195,'In-process validation example','ValidatingAdmissionPolicy + binding\nCEL: object.spec.replicas <= 6\nMatch scope and action determine effect.',YELLOW,BLUE,23)
card(855,805,730,195,'Remote webhook dependency','Adds HTTP / TLS / timeout dependencies.\nFail versus Ignore changes failure behavior.\nScope, monitor and rehearse recovery.',GRAY,BLUE,23)
finish([('Define scope and semantics','Choose matching operations/resources, the constraint and action. A validating policy needs a binding to activate it; Warn/Audit do not enforce rejection.'),('Choose the implementation','Use schemas or built-in controls where sufficient, CEL policies for supported in-process rules, and webhooks when needed. Mutation must be idempotent.'),('Operate the admission path','Budget latency and review failurePolicy, timeouts, selectors and dependencies. Read requests bypass admission; ongoing state repair belongs to controllers.')],
 'Fail closed can block recovery · Fail open can admit unwanted changes · Broad matching increases blast radius and API latency',
 'Does a policy definition without its binding enforce? Can admission block get/list/watch? Does accepted mean healthy?',
 'CRDS · Extend the API vocabulary while keeping schema and behavior separate.',
 'Kubernetes admission controllers / ValidatingAdmissionPolicy / webhook good practices. Python lab models a predicate, not a live CEL engine.')

begin(57,'crds','CRDs — add a typed Kubernetes API',
 'Give platform intent a discoverable, validated API representation without inventing a separate storage service.',
 'Teams repeat manifests; web intent needs a typed API contract.',
 'A CustomResourceDefinition registers a resource type. A custom resource is one instance. Neither supplies its controller.',
 'CRD registration → API discovery / schema / storage → WebApp custom resource → controller only if one is installed')
text(55,402,'2 · TYPE, INSTANCE, BEHAVIOR   The teaching API is course.example/v1, kind WebApp.',25,width=1530)
card(55,470,460,235,'CRD · cluster-scoped','webapps.course.example\nNamespaced instances\nStructural schema + served version',PB,BLUE,22);icon('api',433,637)
card(590,470,460,235,'WebApp · apps/web','spec.replicas: 3\nspec.image: synthetic digest\nstatus subresource enabled',PP,PURPLE,23)
card(1125,470,460,235,'Controller · separate code','Watches WebApp and dependents\nCreates/updates owned resources\nReports observations in status',PG,GREEN,22);icon('c-m',1507,637)
arrow([(515,585),(580,585)]);arrow([(1050,585),(1115,585)],dashed=True)
card(55,805,730,195,'Schema is an interface contract','Validate bounds and types; plan defaults.\nUnknown fields may be pruned by schema.\nA valid instance does not create a Pod.',YELLOW,BLUE,23)
card(855,805,730,195,'Versioning persists beyond clients','One storage version; served may be many.\nChanging storage flag does not rewrite all.\nConversion and migration need ownership.',GRAY,BLUE,23)
finish([('Decide if an API is needed','A template or renderer may suffice. Add a CRD when declarative lifecycle, discovery and API integration justify its compatibility surface.'),('Design the type contract','Choose group/kind/scope, structural validation, defaults and status. Define intent versus observations; restrict writes to status separately.'),('Own lifecycle and migration','Plan served/storage versions, conversion, stored data migration and uninstall. Deleting a CRD removes its stored custom resources; treat it as consequential.')],
 'More APIs add compatibility and support cost · Schemas do not implement behavior · Conversion services add dependencies',
 'Does installing a CRD create a web Deployment? Does changing the storage version automatically migrate every record?',
 'CONTROLLERS + OPERATORS · Reconcile stored intent into owned, observable lifecycle behavior.',
 'Kubernetes custom resources / CRD task / CRD versioning. Local JSON Schema check is a subset, not API-server CRD validation.')

begin(58,'controllers-operators','Controllers and operators — reconcile domain intent',
 'Stored intent becomes useful only when code repeatedly observes reality and acts within an owned lifecycle.',
 'A WebApp object is accepted, but no workload appears. Who turns that intent into execution?',
 'A controller implements a reconciliation loop. An operator applies domain knowledge to ongoing application operation.',
 'Watch / queue → reconcile current API state → owned children + external effects → observations / status → retry')
text(55,402,'2 · ONE RECONCILE   Read current state; events are triggers, not exactly-once business commands.',25,width=1530)
card(55,470,460,235,'Observe WebApp + children','Read latest desired generation\nInspect actual owned resources\nHandle deletionTimestamp first',PP,PURPLE,22)
card(590,470,460,235,'Act within ownership','Ensure Deployment + Service\nRepeat safely after retry/crash\nDetect another owner; do not steal',PG,GREEN,22);icon('c-m',967,637)
card(1125,470,460,235,'Report observations','observedGeneration + conditions\nSeparate accepted from ready\nRequeue / watch for later changes',PB,BLUE,22)
arrow([(515,585),(580,585)]);arrow([(1050,585),(1115,585)])
card(55,805,730,195,'Cleanup protocol','Finalizer key delays final deletion.\nController performs required cleanup.\nRemove its key only after success.',YELLOW,BLUE,23)
card(855,805,730,195,'Operators add domain operation','Backups, restore, upgrades, safe failover\nNeed application-specific guarantees.\nA reconcile loop alone proves none.',GRAY,BLUE,23)
finish([('Build a repeatable loop','Compute from current desired/observed state. Bound retries, handle conflicts and recover after restart. Owner references are not permission grants.'),('Make effects recoverable','Use stable identity / idempotency for external effects. Finalizers need an available owner and a repair path. Garbage collection does not undo external effects.'),('Operate the operator','Use least-privilege identity, bounded scope, leader coordination where needed and actionable status/metrics. Test drift, retries, deletion and recovery.')],
 'Controllers add failure modes · Stuck finalizers can block deletion · External effects need their own idempotency and recovery',
 'If an event repeats, should another external resource be created? Can a finalizer execute cleanup code by itself?',
 'COURSE CHECKPOINT · Trace one API request, one reconciliation and one recovery boundary end to end.',
 'Kubernetes controllers / operator pattern / finalizers / owners; API conventions. In-memory lab is not a deployed informer/leader-election system.')

(OUT/'53-58-security-extension-concepts.excalidraw').write_text(json.dumps(dict(type='excalidraw',version=2,source='https://excalidraw.com',elements=combined,appState={'viewBackgroundColor':'#ffffff','gridSize':None},files=combined_files),indent=2)+'\n')
