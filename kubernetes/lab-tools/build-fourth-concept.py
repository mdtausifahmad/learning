"""Build the nodes-and-clusters frame without overwriting the shared canvas.

Use the live backup as the placement reference. After importing, verify the
rendered frame, export it, and save the full live scene separately.
"""

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
previous = json.loads((ROOT / "diagrams/backups/before-concept-04.excalidraw").read_text())
last = max((e for e in previous["elements"] if e["type"] == "frame"), key=lambda e:e["y"])
X, Y = last["x"], last["y"] + last["height"] + 100
FRAME = "k8s-concept-04-nodes-clusters"
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind,x,y,w,h,**extra):
    n=len(elements)
    e=dict(id=f"k8s04-{n:03}",type=kind,x=X+x,y=Y+y,width=w,height=h,
           angle=0,strokeColor=INK,backgroundColor="transparent",fillStyle="solid",
           strokeWidth=1.6,strokeStyle="solid",roughness=0,opacity=100,
           groupIds=[],frameId=FRAME,roundness=None,seed=72000+n,
           version=1,versionNonce=111000+n,isDeleted=False,boundElements=None,
           updated=1795269600000,link=None,locked=False)
    e.update(extra)
    elements.append(e)
    return e


def box(x,y,w,h,fill="transparent",color=INK):
    return base("rectangle",x,y,w,h,backgroundColor=fill,strokeColor=color,roundness={"type":3})


def text(x,y,value,size=24,color=INK,width=500):
    return base("text",x,y,width,len(value.splitlines())*size*1.25,text=value,originalText=value,
                fontSize=size,fontFamily=5,textAlign="left",verticalAlign="top",containerId=None,
                autoResize=False,lineHeight=1.25,strokeColor=color)


def arrow(points,color=BLUE,both=False,dashed=False):
    x,y=points[0]
    return base("arrow",x,y,max(a for a,b in points)-min(a for a,b in points),
                max(b for a,b in points)-min(b for a,b in points),
                points=[[a-x,b-y] for a,b in points],startBinding=None,endBinding=None,
                startArrowhead="arrow" if both else None,endArrowhead="arrow",strokeColor=color,
                strokeWidth=2,strokeStyle="dashed" if dashed else "solid",elbowed=False)


def icon(name,x,y,size=56):
    data=(ROOT/f"diagrams/icons/{name}.svg").read_bytes()
    fid=hashlib.sha1(data).hexdigest()
    files[fid]=dict(id=fid,mimeType="image/svg+xml",created=1795269600000,
                    dataURL="data:image/svg+xml;base64,"+base64.b64encode(data).decode())
    return base("image",x,y,size,size,fileId=fid,status="saved",scale=[1,1],crop=None)


f=base("frame",0,0,1640,1800,name="04 · Nodes & clusters — capacity, placement & failure",frameId=None)
f["id"]=FRAME
text(55,30,"Nodes & clusters: capacity, placement, failure",40,width=1530)
text(55,89,"A Pod needs one suitable machine. A cluster coordinates a set of machines.",25,width=1530)

box(55,151,1530,155,"#f6f7f9","#8d99a8")
text(78,168,"1 · PROBLEM   Pods need finite resources, and their host can fail.",27,"#253347",1480)
box(80,222,920,57,"#ffffff","#b5bdc7")
text(100,237,"One machine: Pod A + Pod B → host unavailable → both affected",23,width=880)
text(1060,218,"Need placement + coordination\nand a path to recover execution.",22,width=490)

# This is a conceptual cluster boundary inside one native teaching frame.
box(55,360,1530,695,"#fcfcfd","#aeb8c5")
text(80,379,"2 · CLUSTER   A control plane coordinates the nodes that execute Pods.",27,width=1480)
box(80,435,1480,130,PB,BLUE)
icon("api",105,455,60)
text(185,451,"CONTROL PLANE",29,BLUE,730)
text(185,501,"API + stored state + controllers + scheduler",24,BLUE,750)
text(185,539,"Example desired workload: two replicas",18,BLUE,730)
text(975,456,"Logical roles; software runs on machines.\nControl-plane HA is a separate design.\nRole placement can vary by setup.",21,width=560)
arrow([(435,570),(435,635)],color=BLUE,both=True)
arrow([(1205,570),(1205,635)],color=BLUE,both=True)
text(600,584,"API coordination\nassignments ↔ heartbeats / status",20,BLUE,530)

for x,name,pod in [(80,"A","A"),(850,"B","B")]:
    box(x,640,710,365,PG,GREEN)
    icon("node",x+26,657,58)
    text(x+104,671,f"Node {name} · VM or physical machine",26,GREEN,580)
    box(x+30,735,285,62,"#d8f5e2",GREEN)
    icon("kubelet",x+40,743,43)
    text(x+100,753,"kubelet",25,GREEN,200)
    box(x+345,735,335,62,YELLOW,"#b78a25")
    text(x+365,753,"container runtime",24,"#8a6913",300)
    box(x+30,825,650,85,PP,PURPLE)
    icon("pod",x+45,842,49)
    text(x+112,839,f"Pod {pod} · web + sync",26,PURPLE,540)
    text(x+112,882,"One Pod stays on its assigned node",18,PURPLE,540)
    text(x+30,955,"Illustrative CPU: allocatable 4; Pod requests 2",22,GREEN,660)
text(80,1023,"Two replicas do not enforce two nodes; the placement above is illustrative. Networking and storage details are omitted.",18,"#617080",1480)

text(55,1091,"3 · IF NODE A BECOMES UNREACHABLE   Recovery is a sequence, not a live move.",26,width=1530)
for x,title,body,fill,color in [
    (55,"Observe loss of contact","Missing heartbeats → Ready Unknown.\nUnreachable does not prove dead.\nDetection and eviction take time.","#f6f7f9","#8d99a8"),
    (590,"Reconcile desired replicas","Managed Pod A is lost →\nnew Pod C / new UID.\nThe old Pod never moves.",PB,BLUE),
    (1125,"Place and start replacement","C may run on B if it fits.\nNo suitable node → Pending.\nStartup/readiness still required.",PG,GREEN),
]:
    box(x,1144,460,210,fill,color)
    text(x+20,1160,title,25,color,420)
    text(x+20,1210,body,21,width=425)
box(615,1305,410,31,PP,PURPLE)
text(631,1310,"C · web + sync · new Pod identity",18,PURPLE,380)
arrow([(520,1250),(584,1250)])
arrow([(1055,1250),(1119,1250)],color=GREEN)

box(55,1391,1530,90,"#f6f7f9","#8d99a8")
text(78,1406,"4 · CAPACITY IS LOCAL   A cluster is not one giant computer.",27,"#253347",1480)
text(78,1447,"Even two idle nodes with 4 CPU allocatable each cannot host one Pod requesting 6 CPU.",23,width=1480)

text(55,1515,"5 · TRADEOFF → RELATED CONCEPT   More nodes add options, costs, and failure cases.",25,width=1530)
for x,title,body,fill,color in [
    (55,"Extra capacity costs money","→ requests / limits + node autoscaling\nFit, quota and provisioning still matter.","#f6f7f9","#8d99a8"),
    (590,"Failures can be correlated","→ replica spread + control-plane HA\nWorker count alone is not HA.","#f6f7f9","#8d99a8"),
    (1125,"Replacement does not move data","→ Services + appropriate storage\nLocal state and readiness need design.","#f6f7f9","#8d99a8"),
]:
    box(x,1565,460,140,fill,color)
    text(x+20,1580,title,24,"#253347",420)
    text(x+20,1630,body,20,width=425)

text(55,1731,"NEXT: CONTROL PLANE COMPONENTS   Who records intent, chooses placement, and reconciles failures?",23,"#253347",1530)
text(55,1774,"Official: Nodes · Components · Scheduler · Resource Management · Pod Lifecycle · Production · Taints · Node Autoscaling · Node Status. Links in lesson.",16,"#617080",1530)

lesson=dict(type="excalidraw",version=2,source="https://excalidraw.com",elements=elements,
            appState=dict(viewBackgroundColor="#ffffff",gridSize=None),files=files)
assert len({e['id'] for e in elements})==len(elements)
assert all(e['fontFamily']==5 for e in elements if e['type']=='text')
for e in elements[1:]:
    assert e['frameId']==FRAME
    assert X<=e['x'] and Y<=e['y']
    assert e['x']+e['width']<=X+1640,e['id']
    assert e['y']+e['height']<=Y+1800,e['id']
(ROOT/'diagrams/04-nodes-clusters.excalidraw').write_text(json.dumps(lesson,indent=2))
print(f"Created nodes-and-clusters lesson: {len(elements)} elements, {len(files)} embedded library icons; shared scene unchanged.")
