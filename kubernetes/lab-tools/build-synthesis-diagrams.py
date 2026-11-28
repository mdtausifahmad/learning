"""Build four illustrated synthesis views without changing existing lesson frames."""
import base64
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "diagrams"
INK = "#253347"
COLORS = {
    "api": ("#4263a8", "#eff6ff"),
    "node": ("#357a59", "#effbf3"),
    "pod": ("#7950a0", "#f3eaff"),
    "gold": ("#96721f", "#fff7d9"),
    "warn": ("#ad5146", "#fff1ed"),
    "plain": ("#657285", "#f6f7f9"),
}
master_path = OUT / "kubernetes-learning.excalidraw"
master = json.loads(master_path.read_text())
existing = [e for e in master["elements"] if not e["id"].startswith("synthesis-")
            and not (e.get("frameId") or "").startswith("synthesis-")]
original_frames = [e for e in existing if e["type"] == "frame"]
X = min(e["x"] for e in original_frames)
Y = max(e["y"]+e["height"] for e in original_frames)+140
scenes = []


class Drawing:
    def __init__(self, slug, width, height, title, subtitle, question):
        self.slug, self.w, self.h = slug, width, height
        self.fid = f"synthesis-{slug}"
        self.x, self.y = X, Y
        self.elements, self.files = [], {}
        self.add("frame", 0, 0, width, height, id=self.fid, frameId=None,
                 name=f"Synthesis {slug[:5]} · {title}")
        self.text(55, 30, title, 36, width=width-110)
        self.text(55, 88, subtitle, 22, width=width-110)
        self.rect(55, 140, width-110, 85, "warn")
        self.text(76, 157, question, 24, COLORS["warn"][0], width-152)

    def add(self, kind, x, y, w, h, **extra):
        n = len(self.elements)
        e = dict(id=f"synthesis-{self.slug}-{n:03}", type=kind,
                 x=self.x+x, y=self.y+y, width=w, height=h, angle=0,
                 strokeColor=INK, backgroundColor="transparent", fillStyle="solid",
                 strokeWidth=1.6, strokeStyle="solid", roughness=0, opacity=100,
                 groupIds=[], frameId=self.fid, roundness=None, seed=180000+n,
                 version=1, versionNonce=280000+n, isDeleted=False,
                 boundElements=None, updated=1795341600000, link=None, locked=False)
        e.update(extra)
        self.elements.append(e)
        return e

    def rect(self, x, y, w, h, role="plain"):
        color, fill = COLORS[role]
        return self.add("rectangle", x, y, w, h, strokeColor=color,
                        backgroundColor=fill, roundness={"type":3})

    def text(self, x, y, value, size=22, color=INK, width=500):
        return self.add("text", x, y, width, len(value.splitlines())*size*1.25,
                        text=value, originalText=value, fontSize=size, fontFamily=5,
                        textAlign="left", verticalAlign="top", containerId=None,
                        autoResize=False, lineHeight=1.25, strokeColor=color,
                        customData={"preserveLines":True})

    def icon(self, name, x, y, size=34):
        raw = (OUT/f"icons/{name}.svg").read_bytes()
        fid = hashlib.sha1(raw).hexdigest()
        self.files[fid] = dict(id=fid, mimeType="image/svg+xml", created=1795341600000,
                              dataURL="data:image/svg+xml;base64,"+base64.b64encode(raw).decode())
        self.add("image", x, y, size, size, fileId=fid, status="saved", scale=[1,1], crop=None)

    def card(self, x, y, w, h, title, body="", role="api", icon=None, ts=25, bs=20):
        self.rect(x, y, w, h, role)
        title_x = x+18
        if icon:
            self.icon(icon, x+17, y+18)
            title_x = x+63
        title_h = len(title.splitlines())*ts*1.25
        self.text(title_x, y+18, title, ts, COLORS[role][0], x+w-18-title_x)
        if body:
            body_y = y+18+max(34 if icon else 0, title_h)+10
            self.text(x+18, body_y, body, bs, width=w-36)

    def arrow(self, points, role="api", dashed=False, both=False):
        x,y = points[0]
        self.add("arrow", x, y, max(p[0] for p in points)-min(p[0] for p in points),
                 max(p[1] for p in points)-min(p[1] for p in points),
                 points=[[px-x,py-y] for px,py in points], startBinding=None, endBinding=None,
                 startArrowhead="arrow" if both else None, endArrowhead="arrow",
                 strokeColor=COLORS[role][0], strokeWidth=2.2,
                 strokeStyle="dashed" if dashed else "solid", elbowed=False)

    def note(self, x, y, w, h, value):
        self.rect(x,y,w,h,"gold")
        self.text(x+20,y+15,value,22,width=w-40)

    def finish(self):
        global Y
        assert len(self.elements) == len({e["id"] for e in self.elements})
        for e in self.elements:
            for px,py in e.get("points", [[0,0],[e["width"],e["height"]]]):
                assert self.x <= e["x"]+px <= self.x+self.w+0.01, e["id"]
                assert self.y <= e["y"]+py <= self.y+self.h+0.01, e["id"]
        result = dict(type="excalidraw",version=2,source="https://excalidraw.com",
                      elements=self.elements,appState={"viewBackgroundColor":"#ffffff","gridSize":20},files=self.files)
        path = OUT/f"{self.slug}.excalidraw"
        path.write_text(json.dumps(result,indent=2)+"\n")
        scenes.append((path,result))
        Y += self.h+140


d = Drawing("01-07-synthesis",1440,1140,"From an API request to a running Pod",
            "Lessons 01–07 / API intent, placement, execution and reported observations",
            "The API accepted the request. Has the Pod actually been placed and started?")
d.text(55,259,"A bare Pod request / asynchronous API handoffs, not one synchronous call chain",21,COLORS["plain"][0],1330)
d.rect(350,330,1035,320,"api")
d.text(374,348,"CONTROL PLANE / shared API, independent actors",25,COLORS["api"][0],980)
d.card(55,410,230,140,"Operator","Pod manifest\nkubectl request","plain",ts=25,bs=21)
d.card(390,407,300,125,"API server","Validate and record\nthe Pod specification.","api","api",bs=20)
d.card(950,407,390,125,"Scheduler","Find a feasible Node;\nrecord binding through the API.","api","sched",bs=20)
d.card(435,558,220,66,"etcd",role="api",icon="etcd",ts=24)
d.arrow([(291,470),(384,470)])
d.arrow([(696,466),(944,466)],both=True)
d.text(714,421,"watch / bind via API",18,COLORS["api"][0],225)
d.arrow([(540,538),(540,552)],both=True)
d.text(395,650,"Persistent API state",19,COLORS["api"][0],320)
d.rect(350,710,1035,230,"node")
d.text(374,728,"SELECTED NODE / kubelet + container runtime",25,COLORS["node"][0],980)
d.card(390,775,300,125,"kubelet","Observe assignment;\nmanage Pod execution.","node","kubelet",bs=20)
d.card(790,775,250,125,"Runtime","Obtain image;\nstart containers.","gold",ts=25,bs=20)
d.card(1140,775,205,125,"Pod","web container\nstate + conditions","pod","pod",ts=25,bs=18)
d.arrow([(690,515),(800,515),(800,680),(320,680),(320,835),(384,835)],dashed=True,both=True)
d.text(820,585,"Assigned spec / reported status",19,COLORS["api"][0],480)
d.arrow([(696,837),(784,837)],"node")
d.text(716,795,"CRI",18,COLORS["node"][0],70)
d.arrow([(1046,837),(1134,837)],"node")
d.text(1057,795,"runs",18,COLORS["node"][0],70)
d.note(55,985,1330,88,"No Node fits? The Pod stays unscheduled. Bound but not running? Inspect image pulls,\nvolumes, network setup and container state. Status is evidence of progress, not a promise.")
d.text(55,1095,"Kubelet reports status through the API. A deleted bare Pod has no workload controller to recreate it.",19,COLORS["plain"][0],1330)
d.finish()

d = Drawing("08-12-synthesis",1440,1240,"Keep the web workload understandable",
            "Lessons 08–12 / names, selectors, ownership, container attempts and Pod signals",
            "Which controller owns this Pod, and did a container restart or a whole Pod change?")
d.text(55,260,"BOXES / logical API scope above; a possible shared execution host below",21,COLORS["plain"][0],1330)
for x,namespace in [(55,"visual-dev"),(765,"visual-prod")]:
    d.rect(x,320,620,385,"api")
    d.text(x+22,339,"Namespace / "+namespace,27,COLORS["api"][0],575)
    d.card(x+25,400,240,100,"Deployment/web","Pod template + count","api","deploy",ts=20,bs=18)
    d.card(x+345,400,240,100,"ReplicaSet","selects Pod labels","api","rs",ts=22,bs=18)
    d.arrow([(x+271,451),(x+339,451)])
    d.text(x+275,411,"owns",18,COLORS["api"][0],65)
    d.card(x+185,575,290,100,"Pod / web-…","UID + label app=web","pod","pod",ts=24,bs=19)
    d.arrow([(x+465,506),(x+465,540),(x+330,540),(x+330,569)],"api")
    d.text(x+26,523,"maintains Pod count",18,COLORS["api"][0],290)
    d.arrow([(x+330,681),(x+330,774)],"plain",dashed=True)
d.text(400,727,"Namespace is logical; placement is separate.",20,COLORS["plain"][0],620)
d.rect(55,780,1330,275,"node")
d.text(78,802,"ONE POSSIBLE SHARED NODE / namespace does not force a separate host",24,COLORS["node"][0],1280)
d.card(85,865,330,125,"kubelet","Run configured probes;\nreport Pod conditions.","node","kubelet",bs=20)
d.card(545,865,345,125,"web / visual-dev","startup / readiness /\nliveness are different checks.","pod","pod",ts=23,bs=20)
d.card(990,865,345,125,"web / visual-prod","startup / readiness /\nliveness are different checks.","pod","pod",ts=23,bs=20)
d.arrow([(421,925),(539,925)],"node",both=True)
d.text(438,884,"probes",18,COLORS["node"][0],95)
d.arrow([(421,960),(475,960),(475,1010),(1162,1010),(1162,996)],"node",both=True)
d.note(55,1095,1330,90,"A container restart can keep the Pod UID. A controller-created replacement has a new UID.\nReady is a Pod observation; it does not prove an end-to-end user request succeeds.")
d.text(55,1200,"Ownership arrows connect API objects. The ReplicaSet controller creates replacement Pods.",19,COLORS["plain"][0],1330)
d.finish()

d = Drawing("13-19-synthesis",1600,1290,"Trace one request to web",
            "Lessons 13–19 / name lookup, API discovery, forwarding, configuration and policy",
            "DNS returned an address. Can this client actually reach a ready application endpoint?")
d.text(55,259,"BLUE SOLID / DNS exchange     BLUE DASHED / API, configuration or policy     GREEN / application traffic",20,COLORS["plain"][0],1490)
d.rect(55,315,1490,220,"api")
d.text(78,332,"CONTROL RECORDS AND THEIR CONSUMERS",24,COLORS["api"][0],1410)
d.card(85,380,400,125,"Service + EndpointSlices","Virtual IP, ports, backend addresses\nand endpoint readiness.","api","api",ts=24,bs=20)
d.card(650,380,300,125,"Cluster DNS","Publishes records from\ncluster API state.","api",ts=25,bs=20)
d.card(1110,380,400,125,"Service implementation","Watch records; program\nNode forwarding behavior.","api","node",ts=23,bs=20)
d.arrow([(491,435),(644,435)],dashed=True)
d.text(525,445,"watch",18,COLORS["api"][0],110)
d.arrow([(491,410),(560,410),(560,372),(1050,372),(1050,410),(1104,410)],dashed=True)
d.arrow([(1300,511),(1300,590),(825,590),(825,694)],dashed=True)
d.text(850,610,"configure forwarding",18,COLORS["api"][0],390)
d.card(85,700,310,115,"Client Pod","Resolve web.<ns>.svc;\nthen connect to VIP:80.","pod","pod",ts=25,bs=20)
d.card(650,700,350,115,"Service data plane","Match VIP:80; choose an\neligible endpoint.","node","node",ts=24,bs=20)
d.card(1200,700,310,115,"Ready web Pod","Application listens\non target port :8080.","pod","pod",ts=24,bs=20)
d.arrow([(240,694),(240,550),(800,550),(800,511)],both=True)
d.text(350,566,"1 / DNS lookup and virtual IP answer",20,COLORS["api"][0],600)
d.text(380,625,"2 / APPLICATION REQUEST",24,COLORS["node"][0],400)
d.arrow([(401,757),(644,757)],"node")
d.text(458,710,"request",20,COLORS["node"][0],170)
d.arrow([(1006,757),(1194,757)],"node")
d.text(1040,710,"forward",20,COLORS["node"][0],150)
d.card(55,940,360,145,"Gateway / Ingress","Requires controller + proxy.\nExternal route, if installed.","node",ts=25,bs=20)
d.card(540,940,465,145,"ConfigMap / Secret","Referenced values via kubelet.\nApplication reload is separate.","api","api",ts=25,bs=20)
d.card(1120,940,425,145,"NetworkPolicy","Selected ingress / egress;\nnetwork plugin must enforce.","api",ts=25,bs=20)
d.arrow([(421,1012),(470,1012),(470,870),(575,870),(575,790),(644,790)],"node")
d.arrow([(1011,1012),(1050,1012),(1050,860),(1260,860),(1260,821)],dashed=True)
d.text(1058,872,"delivery / adoption",18,COLORS["api"][0],310)
d.arrow([(1330,934),(1330,905),(1450,905),(1450,821)],dashed=True)
d.note(55,1160,1490,90,"DNS is discovery. The data plane carries packets. Configuration and policy changes propagate.\nA successful lookup alone does not prove end-to-end service health.")
d.finish()

d = Drawing("20-29-synthesis",1600,1190,"Resource decisions and Node failure",
            "Lessons 20–29 / illustrative Deployment-managed web Pod; policy and capacity govern recovery",
            "A lost heartbeat starts observation and policy work. Recovery is a sequence, not a live move.")
d.text(55,265,"1 / PLACE AND RUN",25,COLORS["api"][0],1000)
cards=[(55,"web Pod intent","CPU / memory requests\naffinity + tolerations\nstorage / topology","pod","pod"),
       (455,"Scheduler","Filter feasible Nodes;\nscore and bind via API.","api","sched"),
       (855,"Node / kubelet","Start containers;\nenforce runtime limits.","node","kubelet"),
       (1255,"Node status","Heartbeats + conditions\nwritten through the API.","api","node")]
for x,title,body,role,icon in cards:d.card(x,330,290,185,title,body,role,icon,ts=24,bs=20)
for a,b in [(351,449),(751,849),(1151,1249)]:d.arrow([(a,422),(b,422)],dashed=True)
d.text(369,379,"filter",18,COLORS["api"][0],70)
d.text(777,379,"bind",18,COLORS["api"][0],65)
d.text(1160,379,"report",18,COLORS["api"][0],80)
d.text(400,585,"2 / AFTER NODE CONTACT IS LOST",25,COLORS["warn"][0],1100)
recovery=[(55,"Detect lost\nNode contact","Ready can be Unknown.\nDetection takes time.\nHost may still run.","warn"),
          (365,"Taints meet\nPod tolerations","NoExecute handling.\nExisting tolerations\nmay delay removal.","gold"),
          (675,"Eviction /\nPod deletion","Policy / controller\nprogress may lag.\nNo live Pod move.","gold"),
          (985,"Workload\nreconciliation","ReplicaSet creates\nanother web Pod;\nnew UID.","api"),
          (1295,"Placement /\nstartup retry","New Pod must fit.\nIt can stay Pending;\nstartup can fail too.","pod")]
for x,title,body,role in recovery:d.card(x,650,250,235,title,body,role,ts=23,bs=19)
for a,b in [(311,359),(621,669),(931,979),(1241,1289)]:d.arrow([(a,765),(b,765)],"plain")
d.arrow([(1400,521),(1400,550),(180,550),(180,644)],"warn",dashed=True)
d.card(55,960,460,160,"Timing is policy","300 seconds is a common default\nfor some NoExecute tolerations;\nit is not a recovery deadline.","gold",ts=25,bs=20)
d.card(570,960,460,160,"State needs extra care","Pod replacement does not copy data.\nRespect PVC / PV topology and\nat-most-one / fencing requirements.","pod",ts=25,bs=20)
d.card(1085,960,460,160,"Controller intent matters","Deployment: replica count.\nJobs / CronJobs: finite executions.\nDaemonSets: eligible Node coverage.","api",ts=25,bs=20)
d.finish()

sys.dont_write_bytecode = True
spec=importlib.util.spec_from_file_location("svg_export", ROOT/"scripts/render-excalidraw-svg.py")
exporter=importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)
bundle_elements, bundle_files = [], {}
for path,data in scenes:
    path.with_suffix(".svg").write_text(exporter.render(path))
    bundle_elements.extend(data["elements"])
    bundle_files.update(data["files"])
    print(f"{path.stem}: {len(data['elements'])} editable elements")
bundle=dict(type="excalidraw",version=2,source="https://excalidraw.com",elements=bundle_elements,
            appState={"viewBackgroundColor":"#ffffff","gridSize":20},files=bundle_files)
(OUT/"synthesis-overviews.excalidraw").write_text(json.dumps(bundle,indent=2)+"\n")
master["elements"] = existing+bundle_elements
master.setdefault("files",{}).update(bundle_files)
assert len(master["elements"]) == len({e["id"] for e in master["elements"]})
master_path.write_text(json.dumps(master,indent=2)+"\n")
