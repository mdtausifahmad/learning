"""Build Concepts 13-19 as separate native frames; never replace the live canvas."""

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


previous = json.loads((ROOT / "diagrams/backups/before-concepts-13-19.excalidraw").read_text())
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
        assert e['x']+e['width']<=X+1640,e['id']
        assert e['y']+e['height']<=Y+1800,e['id']
    (ROOT/f'diagrams/{NUMBER:02}-{SLUG}.excalidraw').write_text(json.dumps(scene,indent=2))
    combined.extend(elements); combined_files.update(files)
    print(f'{NUMBER:02} {SLUG}: {len(elements)} elements')
    Y += 1900


begin(13,'pod-networking','13 · Pod networking — one Pod IP, shared network',
      'Pod networking: one address and a shared network space',
      'Separate in-Pod localhost communication from communication between Pod IPs.',
      'Many applications want port 8080. How can they share machines and still connect?',
      'Host-port bookkeeping couples applications to placement. Ordinary Pods get separate network namespaces and addresses.',
      'API Pod spec → kubelet / runtime / CNI setup; established application traffic follows the Pod network')
text(55,387,'2 · ORDINARY POD NETWORKING · illustrative IPv4 addresses; hostNetwork is a separate case',25,INK,1530)
for x,node,ip in [(55,'Node A','10.244.1.7'),(885,'Node B','10.244.2.9')]:
    box(x,450,700,450,PG,GREEN);icon('node',x+20,468,47)
    text(x+85,474,node+' · runtime + CNI',28,GREEN,590)
    box(x+25,550,650,245,PP,PURPLE);icon('pod',x+43,570,48)
    text(x+110,572,'Pod IP: '+ip,29,PURPLE,510)
    if x==55:
        text(x+48,642,'web listens on :8080\nsync can call localhost:8080',25,width=600)
        text(x+48,748,'Containers share IP + port space.',21,PURPLE,600)
    else:
        text(x+48,642,'Another Pod can also bind :8080.\nUse the destination Pod IP to reach it.',24,width=600)
        text(x+48,748,'A different network namespace.',21,PURPLE,600)
    text(x+25,838,'Implementation supplies interfaces and connectivity.',21,GREEN,650)
arrow([(761,675),(879,675)],GREEN,both=True)
box(55,940,1530,70,'#f6f7f9','#8d99a8')
text(78,958,'Pod-to-Pod traffic does not pass through the API server. Cross-node routing / overlay details depend on the implementation.',22,width=1480)
finish([
    ('Inside one Pod','localhost reaches the shared network space.\nContainers must coordinate listening ports.'),
    ('Between Pods','Address the other Pod IP and port.\nRoutes / overlays implement the model.'),
    ('Outside the cluster','Pod reachability from a laptop is separate.\nA Pod IP is not a public exposure contract.'),
],[
    ('Pod identities change','→ Services + EndpointSlices\nAvoid keeping a manual list of Pod IPs.'),
    ('Connectivity ≠ authorization','→ NetworkPolicy with enforcement\n→ application identity and access control'),
    ('Implementation matters','→ CNI / MTU / route diagnostics\nCross-node paths need another lab.'),
], 'Can two Pods use :8080? Can two containers in one ordinary Pod bind the same IP:port? Does the API proxy this traffic?',
'SERVICES & ENDPOINTSLICES · Keep a stable access point while backend Pods change.',
'Services, Load Balancing and Networking · Cluster Networking · Pods. IP addresses above are teaching examples.')

begin(14,'services-endpointslices','14 · Services & EndpointSlices — stable entry, changing backends',
      'Services & EndpointSlices: stable entry, changing Pods',
      'Service intent and backend observations configure the data plane; they are not application proxy processes.',
      'A replacement Pod gets another address. How can clients keep reaching web?',
      'A hard-coded Pod IP becomes stale. A Service defines access; EndpointSlices describe discovered endpoints.',
      'Service + EndpointSlices in API → service implementation on Nodes → eligible Pod endpoints')
text(55,387,'2 · CONTROL RECORDS ABOVE; APPLICATION TRAFFIC BELOW · illustrative addresses',25,INK,1530)
box(485,435,670,120,PB,BLUE)
text(508,451,'Service / web · ClusterIP 10.96.12.34',29,BLUE,625)
text(508,508,'port 80 → targetPort 8080 · selector app=net-web',23,width=625)
box(95,630,520,110,PB,BLUE);icon('c-m',112,647,44)
text(175,648,'EndpointSlice controller',27,BLUE,420)
text(115,704,'Match Pods; report addresses + readiness.',21,width=470)
box(1005,615,550,145,PB,BLUE)
text(1028,632,'EndpointSlice records',28,BLUE,505)
text(1028,687,'10.244.1.7:8080 · ready\n10.244.2.9:8080 · ready',23,width=505)
arrow([(620,685),(999,685)],BLUE,dashed=True)
text(675,648,'publish endpoint state',18,BLUE,290)
arrow([(610,561),(610,600),(355,600),(355,624)],BLUE,dashed=True)
box(55,860,300,100,'#f6f7f9','#657285');text(80,883,'Client → VIP:80',27,width=250)
box(505,840,400,135,PG,GREEN)
text(525,857,'Node Service data plane',25,GREEN,360)
text(525,907,'Match virtual IP; select an\neligible backend endpoint.',22,width=360)
for y,label in [(810,'Pod A :8080'),(925,'Pod B :8080')]:
    box(1175,y,380,80,PP,PURPLE);icon('pod',1188,y+15,44)
    text(1245,y+22,label,26,PURPLE,290)
arrow([(361,910),(499,910)],GREEN)
arrow([(911,900),(1045,900),(1045,850),(1169,850)],GREEN)
arrow([(1045,900),(1045,965),(1169,965)],GREEN)
arrow([(1050,766),(1050,790),(705,790),(705,834)],BLUE,dashed=True)
text(780,800,'API watches configure forwarding',17,BLUE,390)
finish([
    ('Service defines access','Stable virtual IP for this object lifetime.\nClusterIP is the default Service type.'),
    ('Slices describe backends','Addresses, ports, ready / serving /\nterminating conditions; many slices possible.'),
    ('Implementation forwards','kube-proxy or another implementation.\nNo per-request trip through kube-apiserver.'),
],[
    ('Discovery propagates','→ readiness + graceful draining\nExisting connections need separate care.'),
    ('Virtual IP ≠ public endpoint','→ NodePort / LoadBalancer / edge routing\nThe environment must implement exposure.'),
    ('Clients also need names','→ DNS; headless returns endpoint IPs\nA name does not guarantee reachability.'),
], 'Replace one backend Pod: which addresses change? Does Service port 80 require the container to listen on 80?',
'DNS · Resolve a meaningful name to the appropriate Service or endpoint addresses.',
'Service · EndpointSlices · Virtual IPs and Service Proxies. Readiness overrides are explained in the lesson.')

begin(15,'dns','15 · DNS — names to network targets',
      'DNS: discover an address, then use the network path',
      'Name resolution and application transport are separate exchanges with different failure modes.',
      'Clients should ask for web, rather than distribute a changing numeric address.',
      'Host files do not track cluster resources well. Cluster DNS publishes records based on the API.',
      'Pod resolver configuration → cluster DNS → Service / endpoint records; client then connects separately')
text(55,387,'2 · LOOKUP FIRST; REQUEST SECOND · DNS is not an HTTP proxy',26,INK,1530)
for x,title,body in [(55,'Client Pod resolver','Search namespace + cluster suffix.\nQualify names across namespaces.'),(620,'Cluster DNS','Common implementation: CoreDNS.\nWatches cluster resource records.'),(1185,'API resource records','Service and EndpointSlice state\nshape the records clients receive.')]:
    box(x,465,400,185,PB,BLUE);text(x+20,483,title,25,BLUE,360);text(x+20,548,body,20,width=360)
arrow([(461,520),(614,520)],BLUE);text(470,480,'1 · query',19,BLUE,140)
arrow([(614,598),(461,598)],BLUE);text(470,611,'answer',18,BLUE,140)
arrow([(1179,555),(1026,555)],BLUE,dashed=True)
for x,title,color,fill in [(55,'Client uses answer','#657285','#f6f7f9'),(620,'Service VIP / endpoint',GREEN,PG),(1185,'Application Pod',PURPLE,PP)]:
    box(x,760,400,100,fill,color);text(x+20,794,title,25,color,360)
arrow([(461,810),(614,810)],GREEN);text(466,774,'2 · connect',18,GREEN,150)
arrow([(1026,810),(1179,810)],GREEN)
box(55,915,1530,95,'#f6f7f9','#8d99a8')
text(78,930,'Normal Service: A/AAAA → virtual IP · Headless: endpoint addresses · ExternalName: DNS CNAME',24,BLUE,1480)
text(78,974,'web.<namespace>.svc.<cluster-domain> · the DNS suffix is cluster configuration, not a universal constant.',20,width=1480)
finish([
    ('Scope the name','Short names use resolver search rules.\nNamespace-qualified names clarify intent.'),
    ('Inspect the record type','A/AAAA addresses; SRV for named ports.\nHeadless clients choose endpoints.'),
    ('Test layers separately','Lookup success ≠ successful TCP/HTTP.\nCheck listener, routing, policy and app.'),
],[
    ('Caching + stale answers','→ TTL-aware clients and retries\nHeadless discovery needs lifecycle care.'),
    ('Resolver dependencies','→ DNS availability + egress policy\nPod hostname / local hosts can also matter.'),
    ('Naming ≠ public publishing','→ external DNS + edge provisioning\nExternalName does not create a proxy.'),
], 'DNS resolves web successfully but HTTP times out. Which layers remain? Why might a headless answer contain several IPs?',
'EXTERNAL TRAFFIC · Connect an external address and hostname to a controller-managed entry point.',
'DNS for Services and Pods · DNS Debugging · Service. Example suffix is parameterized on purpose.')

begin(16,'gateway-ingress','16 · External traffic — Gateway API & Ingress',
      'External traffic: declare routing, provision an entry point',
      'Separate API objects, the controller implementing them, and the proxy / load balancer carrying requests.',
      'An internal Service exists. How do outside clients reach the right HTTP backend?',
      'Port forwarding is temporary. Edge APIs describe listeners and routing; an installed implementation must realize them.',
      'External client → edge data plane → Service backend / endpoint → Pod; controller watches routing objects')
text(55,387,'2 · DECLARATIONS · arrows below mean references, not the packet path',25,INK,1530)
for x,title in [(55,'Gateway API · recommended direction'),(850,'Ingress · stable, frozen API')]:
    box(x,440,735,395,PB,BLUE);text(x+20,457,title,26,BLUE,695)
for x,title,detail in [(80,'GatewayClass','Cluster scope · selects an implementation'),(875,'IngressClass','Cluster scope · identifies an implementation')]:
    box(x,510,685,75,'#dceafe',BLUE);text(x+17,522,title,26,BLUE,650);text(x+17,561,detail,18,width=650)
box(80,630,685,75,'#dceafe',BLUE);text(97,643,'Gateway · listener / TLS / allowed Routes',25,BLUE,650)
box(80,750,685,60,'#dceafe',BLUE);text(97,766,'HTTPRoute · hostname / match / backendRef',24,BLUE,650)
arrow([(420,624),(420,591)],BLUE);arrow([(420,744),(420,711)],BLUE)
box(875,630,685,180,'#dceafe',BLUE)
text(895,648,'Ingress · host + path → Service',27,BLUE,640)
text(895,704,'ingressClassName selects its class.\nTLS and annotations have implementation details.',22,width=640)
arrow([(1215,624),(1215,591)],BLUE)
box(55,885,1530,125,PG,GREEN)
text(78,901,'DATA PLANE · client → actual edge proxy / LB → backend endpoint → application',27,GREEN,1480)
text(78,953,'Install a compatible controller; verify status, reachable address, DNS, TLS and an actual request. YAML acceptance is only one step.',21,width=1480)
finish([
    ('Delegate responsibilities','Class / Gateway / Route separate concerns.\nRoute attachment has explicit rules.'),
    ('Check controller evidence','Inspect Accepted / Programmed and\nRoute parent conditions where defined.'),
    ('Check real traffic','Host header + path + TLS + backend.\nThe API object is not the serving process.'),
],[
    ('Implementation dependency','→ controller compatibility / conformance\nGateway CRDs alone do not serve traffic.'),
    ('Cross-namespace trust','→ allowedRoutes for attachment\n→ ReferenceGrant for covered backend refs'),
    ('More external dependencies','→ address, external DNS, TLS, capacity\n→ NetworkPolicy + app authorization'),
], 'No controller is installed. Does accepted YAML create a public endpoint? Who must serve traffic?',
'NETWORKPOLICY · Decide which Pod connections should be allowed by an enforcing implementation.',
'Gateway API Overview · HTTP Routing · Cross-Namespace Routing · Kubernetes Ingress. Local edge end-to-end traffic is not claimed.')

begin(17,'networkpolicy','17 · NetworkPolicy — select, isolate, allow',
      'NetworkPolicy: select the destination, isolate, allow',
      'A policy specification needs a network implementation that enforces it.',
      'Connectivity works. Should every Pod be able to connect to the web backend?',
      'Namespace names alone do not filter traffic. NetworkPolicy expresses selected Pod ingress and egress rules.',
      'NetworkPolicy in API → enforcing network data plane → permitted Pod connections')
text(55,387,'2 · ONE INGRESS EXAMPLE · policy evaluation model, not intermediate packet hops',25,INK,1530)
for x,title,body,yes in [(55,'Client A','namespace: connectivity-lab\naccess: allowed',True),(590,'Client B','namespace: connectivity-lab\naccess: other',False),(1125,'Client C','namespace: connectivity-peer\naccess: allowed',False)]:
    fill,color='#f6f7f9','#8d99a8'
    box(x,455,460,175,fill,color);text(x+20,473,title,27,color,420);text(x+20,523,body,22,width=420)
    text(x+20,593,'ALLOW in this example' if yes else 'NO ALLOW from this rule',20,color,420)
box(55,690,1530,120,PB,BLUE)
text(78,707,'Destination selector: app=net-web · direction: Ingress · port: TCP 8080',27,BLUE,1480)
text(78,760,'One peer combines namespaceSelector=connectivity-lab AND podSelector access=allowed. Separate peer entries are OR.',22,width=1480)
box(590,875,460,115,PP,PURPLE);icon('pod',610,894,46)
text(675,894,'Selected backend Pods',27,PURPLE,350)
text(610,952,'Other allow policies can widen this set.',20,width=420)
finish([
    ('Select + isolate a direction','A selecting policy isolates that direction.\nNo matching allow means deny there.'),
    ('Combine allowed traffic','Allowed rules/policies form a union.\nSource egress + destination ingress matter.'),
    ('Verify actual enforcement','Create fresh test connections.\nAPI acceptance does not prove filtering.'),
],[
    ('L3/L4 scope','→ application auth / TLS / L7 policy\nPort rules do not authenticate a user.'),
    ('Egress can break DNS','→ explicit resolver-aware egress design\nNodeLocal / DNS topology can matter.'),
    ('Plugin / NAT differences','→ implementation docs + traffic tests\nExisting connection behavior can vary.'),
], 'Does deny policy override another matching allow? Does the peer with a namespace selector and Pod selector mean AND or OR?',
'CONFIGMAPS · Supply environment-specific application configuration independently of the image.',
'Network Policies · Declare Network Policy. The lesson records whether the local tested deny flow was actually blocked.')

begin(18,'configmaps','18 · ConfigMaps — separate config, plan updates',
      'ConfigMaps: separate configuration from the image',
      'One API update can have different effects depending on how a container consumes the value.',
      'The same application image needs different settings, without rebuilding for every environment.',
      'Baking environment details into images couples packaging and configuration. ConfigMaps hold non-confidential settings.',
      'ConfigMap in API → kubelet consumption → container environment or projected files → application reads / reloads')
text(55,387,'2 · ONE CHANGE, THREE CONSUMPTION PATHS · existing containers shown',25,INK,1530)
box(535,440,570,135,PB,BLUE);text(558,457,'ConfigMap / app-settings',30,BLUE,520)
text(558,516,'data.mode: blue → green',28,BLUE,520)
for x,title,body,note,color,fill in [
    (55,'Environment variable','APP_MODE stays blue\nfor the existing process.','New Pod / process setup\nloads the configured new value.',BLUE,PB),
    (590,'Projected volume','Mounted file eventually\nchanges to green.','Application must reread / reload.\nProjection is not app reconfiguration.',GREEN,PG),
    (1125,'subPath mount','Existing subPath file\nstays blue.','This path does not receive\nautomatic ConfigMap updates.',INK,'#f6f7f9'),
]:
    box(x,710,460,285,fill,color);text(x+20,730,title,28,color,420);text(x+20,795,body,26,color,420);text(x+20,910,note,21,width=420)
arrow([(670,581),(670,640),(285,640),(285,704)],BLUE,dashed=True)
arrow([(820,581),(820,704)],GREEN,dashed=True)
arrow([(970,581),(970,640),(1355,640),(1355,704)],'#8d99a8',dashed=True)
finish([
    ('Reference by name + key','Namespaced object; ordinary Pod refs\nuse configuration in the same namespace.'),
    ('Delivery has semantics','Env snapshot, eventual file projection,\nor explicit API access by the application.'),
    ('Rollout is a separate decision','Data edit does not automatically roll Pods.\nChoose reload or replacement deliberately.'),
],[
    ('Not confidential storage','→ Secrets + least privilege\nConfigMaps add no secrecy mechanism.'),
    ('Mixed values during change','→ compatible reload / versioned names\n→ deliberate rollout and validation'),
    ('Mutable shared dependency','→ immutable ConfigMaps where useful\nImmutable is not access control.'),
], 'ConfigMap changes: why can the file say green while APP_MODE still says blue? Does the application automatically reread either?',
'SECRETS · Handle sensitive configuration with explicit access and rotation boundaries.',
'ConfigMaps · Configure a Pod to Use a ConfigMap. Size limit: 1 MiB; update propagation is eventual.')

begin(19,'secrets','19 · Secrets — sensitive data, explicit trust',
      'Secrets: sensitive configuration with explicit trust',
      'Separate secret references from images, then control access, storage protection, delivery and rotation.',
      'Applications need credentials without embedding them in an image or ordinary ConfigMap.',
      'A Secret provides a dedicated API resource and delivery mechanism. Its type does not create encryption or rotation by itself.',
      'Authorized writer → API Secret / storage → kubelet delivery to referenced container → application use')
text(55,387,'2 · EVERY DELIVERY PATH HAS A TRUST BOUNDARY · this lab uses only public dummy values',25,INK,1530)
box(55,460,340,110,'#f6f7f9','#657285');text(78,480,'Authorized writer',27,width=295);text(78,529,'Create / update Secret',21,width=295)
box(600,440,440,145,PB,BLUE);icon('api',620,459,46)
text(685,462,'Secret API object',28,BLUE,330)
text(623,521,'data: base64 representation\nstringData: write convenience',22,width=390)
box(1220,460,340,110,PB,BLUE);icon('etcd',1237,477,44)
text(1295,483,'API storage',27,BLUE,245)
text(1238,535,'Configure encryption at rest.',19,width=305)
arrow([(401,515),(594,515)],BLUE);arrow([(1046,515),(1214,515)],BLUE)
box(600,735,440,190,PG,GREEN);icon('kubelet',620,751,44)
text(680,754,'Kubelet → container',26,GREEN,340)
text(623,817,'Only referenced delivery paths.\nConsumer receives usable data.\nApp reload / rotation is separate.',21,width=395)
arrow([(820,591),(820,729)],GREEN)
text(845,647,'reference + delivery',18,GREEN,300)
box(55,735,340,190,'#f6f7f9','#8d99a8')
text(78,752,'Access boundary',26,INK,295)
text(78,809,'RBAC + workload creation\npermissions both matter.\nMount only where needed.',21,width=295)
box(1220,735,340,190,'#f6f7f9','#8d99a8')
text(1240,752,'Runtime boundary',26,INK,300)
text(1240,809,'Files / env / app memory\ncan expose the value.\nBase64 is not encryption.',21,width=300)
box(55,965,1530,55,'#f6f7f9','#8d99a8')
text(78,981,'Secret values can be read by identities with sufficient access. Encryption, redaction, external stores and rotation solve different problems.',21,width=1480)
finish([
    ('Dedicated representation','Opaque / TLS / registry and other types.\nDo not commit real values as base64.'),
    ('Delivery still has update rules','Env snapshot; projected files eventual;\nsubPath does not automatically update.'),
    ('Rotate the whole credential','Update issuer + stored value + consumers.\nVerify adoption and retire old access.'),
],[
    ('API / storage exposure','→ least privilege + encryption at rest\nBase64 is just a reversible encoding.'),
    ('Workload access can imply access','→ constrain Pod creation + containers\n→ short-lived identity where applicable'),
    ('Changed object ≠ adopted secret','→ reload / rollout + rotation design\n→ external secret integrations if needed'),
], 'Is a base64 Secret safe to commit? Why can a mounted token change while an existing environment variable remains old?',
'CPU / MEMORY REQUESTS & LIMITS · Connect application placement, contention, and termination to resource budgets.',
'Secrets · Good Practices for Kubernetes Secrets · Encrypting Confidential Data at Rest. Local encryption-at-rest configuration was not verified.')

(ROOT/'diagrams/13-19-connectivity-concepts.excalidraw').write_text(json.dumps(dict(
    type='excalidraw',version=2,source='https://excalidraw.com',elements=combined,
    appState=dict(viewBackgroundColor='#ffffff',gridSize=None),files=combined_files),indent=2))


