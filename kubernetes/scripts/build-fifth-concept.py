"""Build the control-plane frame without replacing the shared live scene.

The diagram separates API interactions from the illustrative progression of a
workload. Import only this new frame, inspect it, then save the full live scene.
"""

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
previous = json.loads((ROOT / "diagrams/backups/before-concept-05.excalidraw").read_text())
last = max((e for e in previous["elements"] if e["type"] == "frame"), key=lambda e:e["y"])
X, Y = last["x"], last["y"] + last["height"] + 100
FRAME = "k8s-concept-05-control-plane"
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind,x,y,w,h,**extra):
    n=len(elements)
    e=dict(id=f"k8s05-{n:03}",type=kind,x=X+x,y=Y+y,width=w,height=h,
           angle=0,strokeColor=INK,backgroundColor="transparent",fillStyle="solid",
           strokeWidth=1.6,strokeStyle="solid",roughness=0,opacity=100,
           groupIds=[],frameId=FRAME,roundness=None,seed=82000+n,
           version=1,versionNonce=121000+n,isDeleted=False,boundElements=None,
           updated=1795273200000,link=None,locked=False)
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
    files[fid]=dict(id=fid,mimeType="image/svg+xml",created=1795273200000,
                    dataURL="data:image/svg+xml;base64,"+base64.b64encode(data).decode())
    return base("image",x,y,size,size,fileId=fid,status="saved",scale=[1,1],crop=None)


f=base("frame",0,0,1640,1920,name="05 · Control plane — shared state & independent loops",frameId=None)
f["id"]=FRAME
text(55,30,"Control plane: shared state, separate decisions",40,width=1530)
text(55,89,"How does 'run two replicas' become running containers — and keep working after change?",24,width=1530)

box(55,151,1530,134,"#f6f7f9","#8d99a8")
text(78,168,"1 · PROBLEM   Many actors must coordinate intent, placement, and recovery.",27,"#253347",1480)
box(80,220,425,44,"#ffffff","#b5bdc7")
text(96,231,"Deployment web · replicas: 2",23,width=395)
text(550,219,"The request can finish before any Pod is running.\nState and ongoing decisions must survive component failures.",22,width=990)

box(55,315,1530,56,"#f6f7f9","#d7dce3")
text(78,331,"LOCATOR   Cluster → control plane ↔ worker nodes → Pods → containers",23,width=1480)

# The blue boundary groups logical control-plane roles; it is not a single machine.
box(335,405,875,745,PB,BLUE)
text(365,425,"2 · CONTROL PLANE / API coordination",28,BLUE,805)

box(55,675,220,110,"#f6f7f9","#657285")
text(76,697,"You / kubectl",25,width=185)
text(76,742,"replicas: 2",21,width=185)
arrow([(280,705),(655,705)])
text(290,669,"submit API request",19,BLUE,300)

box(365,485,500,115,"#dceafe",BLUE)
icon("c-m",380,499,55)
text(450,500,"kube-controller-manager",25,BLUE,390)
text(450,540,"Deployment + ReplicaSet loops",21,width=390)
text(384,574,"create/update owned API objects",18,BLUE,465)

box(660,650,300,160,"#cfe2ff",BLUE)
icon("api",678,667,53)
text(744,680,"API server",28,BLUE,205)
text(680,739,"read / watch / write",23,BLUE,270)
text(680,779,"access + write checks",18,width=270)
arrow([(700,605),(700,645)],both=True)
text(717,615,"watch / write",17,BLUE,170)

box(915,485,260,115,"#dceafe",BLUE)
icon("etcd",931,500,53)
text(1000,507,"etcd",29,BLUE,160)
text(935,569,"Persistent API state",19,width=225)
arrow([(900,645),(900,625),(1185,625),(1185,540),(1180,540)],both=True)
text(990,634,"persist / read",18,BLUE,200)

box(365,855,500,115,"#dceafe",BLUE)
icon("sched",380,870,55)
text(450,871,"kube-scheduler",27,BLUE,390)
text(450,914,"chooses a feasible node",22,width=390)
text(385,945,"records binding through the API",18,BLUE,460)
arrow([(700,815),(700,850)],both=True)
text(717,822,"watch / bind",17,BLUE,170)

box(365,1015,500,105,"#e8effa",BLUE)
icon("c-cm",380,1031,55)
text(450,1033,"cloud-controller-manager",24,BLUE,390)
text(450,1077,"optional · cloud-specific loops",21,width=390)
arrow([(655,770),(350,770),(350,1067),(360,1067)],both=True,dashed=True)
text(367,981,"watch / write",17,BLUE,180)

# Worker execution is outside the control-plane boundary.
box(1260,580,325,435,PG,GREEN)
text(1280,600,"WORKER NODE",26,GREEN,285)
box(1280,650,285,80,"#d8f5e2",GREEN)
icon("kubelet",1292,665,45)
text(1350,677,"kubelet",25,GREEN,205)
arrow([(965,705),(1275,705)],color=GREEN,both=True)
text(1030,674,"specs / status",19,GREEN,205)
box(1280,780,285,65,YELLOW,"#b78a25")
text(1300,799,"container runtime",23,"#8a6913",245)
arrow([(1422,735),(1422,775)],color=GREEN)
box(1280,900,285,85,PP,PURPLE)
icon("pod",1292,915,47)
text(1350,916,"Pods A + B",24,PURPLE,205)
text(1350,952,"web + sync",18,PURPLE,205)
arrow([(1422,850),(1422,895)],color=GREEN)

box(1260,1025,325,95,"#f6f7f9","#657285")
text(1280,1043,"Cloud provider API",24,width=285)
text(1280,1084,"e.g. load balancer / routes",18,width=285)
arrow([(870,1067),(1255,1067)],color="#657285",dashed=True)
text(975,1030,"provider calls",18,"#657285",250)
text(55,1168,"Arrows show API interactions and execution boundaries; controllers and scheduler do not call each other as one script.",20,"#617080",1530)

text(55,1210,"3 · ONE POSSIBLE PROGRESSION   Separate API changes, not one all-or-nothing deployment transaction.",24,width=1530)
for x,title,body,fill,color in [
    (55,"Persist intent","Deployment web saved.\nExecution can still be pending.",PB,BLUE),
    (450,"Create API objects","Deployment → ReplicaSet\nReplicaSet → Pods",PB,BLUE),
    (845,"Bind unassigned Pods","Scheduler selects a node;\nrecords through the API.",PB,BLUE),
    (1240,"Execute and report","Kubelet + runtime run\ncontainers; report status.",PG,GREEN),
]:
    width=350 if x<1240 else 345
    box(x,1260,width,140,fill,color)
    text(x+17,1278,title,24,color,width-32)
    text(x+17,1326,body,20,width=width-32)
for a,b in [(410,444),(805,839),(1200,1234)]:arrow([(a,1330),(b,1330)],color=BLUE)

text(55,1440,"4 · FIND THE BLOCKED BOUNDARY   A successful request does not prove a successful rollout.",25,width=1530)
for x,title,body in [
    (55,"Intent rejected / not stored","→ request policy + API / etcd health"),
    (590,"No Pods / no assignment","→ relevant controller / scheduler"),
    (1125,"Bound but not available","→ node execution + dependencies"),
]:
    box(x,1485,460,120,"#f6f7f9","#8d99a8")
    text(x+20,1503,title,24,"#253347",420)
    text(x+20,1552,body,20,width=425)

text(55,1645,"5 · TRADEOFF → RELATED CONCEPT   Separation helps evolution, but adds coordination work.",25,width=1530)
for x,title,body,fill,color in [
    (55,"Shared API dependency","→ API availability + access controls\nLoops still need useful shared state.","#f6f7f9","#8d99a8"),
    (590,"Durable coordination state","→ etcd reliability + backups\nApplication data needs its own recovery.","#f6f7f9","#8d99a8"),
    (1125,"Independent control loops","→ status / conditions + observability\nAccepted intent can still be stalled.","#f6f7f9","#8d99a8"),
]:
    box(x,1690,460,110,fill,color)
    text(x+20,1703,title,24,"#253347",420)
    text(x+20,1746,body,19,width=425)

text(55,1841,"NEXT: API OBJECTS, SPEC & STATUS   How do we express intent, identify objects, and inspect reported progress?",23,BLUE,1530)
text(55,1885,"Official: Cluster Architecture · Kubernetes API · Controllers · Scheduler · Cloud Controller · Operating etcd · API Access · Deployments · Node Communication.",16,"#617080",1530)

lesson=dict(type="excalidraw",version=2,source="https://excalidraw.com",elements=elements,
            appState=dict(viewBackgroundColor="#ffffff",gridSize=None),files=files)
assert len({e['id'] for e in elements})==len(elements)
assert all(e['fontFamily']==5 for e in elements if e['type']=='text')
for e in elements[1:]:
    assert e['frameId']==FRAME
    assert X<=e['x'] and Y<=e['y']
    assert e['x']+e['width']<=X+1640,e['id']
    assert e['y']+e['height']<=Y+1920,e['id']
(ROOT/'diagrams/05-control-plane-components.excalidraw').write_text(json.dumps(lesson,indent=2))
print(f"Created control-plane lesson: {len(elements)} elements, {len(files)} embedded library icons; shared scene unchanged.")
