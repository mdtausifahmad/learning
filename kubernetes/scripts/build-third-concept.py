"""Build the Pods lesson as a new frame without changing the shared scene.

After importing, verify native frame membership, export the rendered frame,
and save the live scene separately to preserve all existing user edits.
"""

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
previous = json.loads((ROOT / "diagrams/backups/before-concept-03.excalidraw").read_text())
last = max((e for e in previous["elements"] if e["type"] == "frame"), key=lambda e:e["y"])
X, Y = last["x"], last["y"] + last["height"] + 100
FRAME = "k8s-concept-03-pods"
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind, x, y, w, h, **extra):
    n = len(elements)
    e = dict(id=f"k8s03-{n:03}", type=kind, x=X+x, y=Y+y, width=w, height=h,
             angle=0, strokeColor=INK, backgroundColor="transparent", fillStyle="solid",
             strokeWidth=1.6, strokeStyle="solid", roughness=0, opacity=100,
             groupIds=[], frameId=FRAME, roundness=None, seed=62000+n,
             version=1, versionNonce=101000+n, isDeleted=False, boundElements=None,
             updated=1795266000000, link=None, locked=False)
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
    files[fid]=dict(id=fid,mimeType="image/svg+xml",created=1795266000000,
                    dataURL="data:image/svg+xml;base64,"+base64.b64encode(data).decode())
    return base("image",x,y,size,size,fileId=fid,status="saved",scale=[1,1],crop=None)


f=base("frame",0,0,1640,1740,name="03 · Pods — shared placement, networking & volumes",frameId=None)
f["id"]=FRAME
text(55,30,"Pods: one shared execution unit",42,width=1530)
text(55,89,"Which containers must run together — and which should remain independent?",25,width=1530)

box(55,151,1530,194,"#f6f7f9","#8d99a8")
text(78,168,"1 · PROBLEM   The web server needs files maintained by its local sync helper.",26,"#253347",1480)
for x,title,body in [(80,"Node A · web task","serves /site on :8080"),(640,"Node B · sync task","updates its local /out")]:
    box(x,228,440,84,"#ffffff","#b5bdc7")
    text(x+20,240,title,24,width=400)
    text(x+20,278,body,20,width=400)
arrow([(526,272),(634,272)],color="#657285",dashed=True)
text(1100,224,"Separate placement breaks\nthe local-file contract.\nNeed one co-located unit.",22,width=450)

box(55,374,1530,58,"#f6f7f9","#d7dce3")
text(78,391,"LOCATOR   Cluster → worker node → Pod → one or more containers",23,width=1480)
text(55,457,"2 · SOLUTION   Schedule the cooperating containers as one Pod.",29,PURPLE,1510)

box(55,520,360,535,PB,BLUE)
icon("api",80,546,58)
text(153,556,"CONTROL PLANE",25,BLUE,245)
text(80,648,"One Pod spec:\n• containers: web + sync\n• volume: content",23,width=315)
text(80,791,"Scheduler selects\none node for the Pod.",25,BLUE,315)
text(80,920,"Pod is the smallest\ndeployable unit.\nOne container is common.",22,width=315)
arrow([(420,717),(489,717)])
text(424,652,"via\nAPI",18,BLUE,65)

box(495,520,1090,535,PG,GREEN)
text(520,535,"WORKER NODE · the whole Pod is placed here",25,GREEN,1035)
box(530,584,1020,65,YELLOW,"#b78a25")
text(553,603,"kubelet + container runtime run the Pod's containers on this node",23,width=970)

# The purple shape is containment within this native teaching frame, not another frame.
box(530,688,1020,317,PP,PURPLE)
icon("pod",551,703,60)
text(630,709,"Pod A · one UID · one node",29,PURPLE,880)
text(630,753,"Shared IP + port space (example: 10.2.0.7) · localhost between containers",20,PURPLE,885)
box(565,811,380,92,"#ffffff",PURPLE)
text(585,823,"web container",26,PURPLE,340)
text(585,867,"reads /site; listens on :8080",20,width=340)
box(1110,811,405,92,"#ffffff",PURPLE)
text(1130,823,"sync helper container",26,PURPLE,365)
text(1130,867,"writes /out; can call web :8080",19,width=365)
arrow([(1105,860),(950,860)],color=PURPLE)
text(967,820,"localhost",19,PURPLE,135)
box(610,950,850,40,"#e6d7f4",PURPLE)
text(628,960,"content = emptyDir · explicitly mounted into both containers",21,PURPLE,820)
arrow([(1310,907),(1310,946)],color=PURPLE)
text(1332,916,"writes",18,PURPLE,100)
arrow([(755,946),(755,907)],color=PURPLE)
text(778,916,"reads",18,PURPLE,100)
text(530,1020,"Only the mounted volume is shared; container root filesystems stay separate.",20,GREEN,1030)

text(55,1110,"3 · KEEP THESE DISTINCTIONS   Grouping, replication, and recovery are different.",27,width=1530)
box(55,1166,730,234,"#f8f5fd",PURPLE)
text(78,1183,"Scale out = more Pods",28,PURPLE,685)
for x,title in [(80,"Pod A"),(435,"Pod B")]:
    box(x,1240,325,83,PP,PURPLE)
    icon("pod",x+12,1254,47)
    text(x+79,1251,title,24,PURPLE,230)
    text(x+79,1287,"web + sync",20,width=230)
text(80,1342,"2 Pods → 2 web + 2 helpers.\nEach Pod has its own IP and its own emptyDir.",21,width=680)

box(835,1166,750,234,"#f6f7f9","#657285")
text(860,1183,"Restart ≠ replacement",28,width=700)
text(860,1240,"Container crash → may restart just that container.\nPod lost → controller creates new Pod / new UID.\nNew Pod gets new emptyDir; IP may change.",22,width=700)
text(860,1360,"A deleted bare Pod does not recreate itself.",20,"#617080",700)

text(55,1440,"4 · TRADEOFF → RELATED CONCEPT   Shared placement brings deliberate coupling.",26,width=1530)
for x,title,body,fill,color in [
    (55,"One placement / shared loss","Node loss affects both roles.\n→ controllers + replica placement",PB,BLUE),
    (590,"One replication unit","Need 5 web but 1 sync? Reconsider.\n→ separate workloads + Service","#f6f7f9","#657285"),
    (1125,"Temporary identity and files","Replacement changes the unit.\n→ Service + persistent storage",PP,PURPLE),
]:
    box(x,1495,460,145,fill,color)
    text(x+20,1512,title,25,color,420)
    text(x+20,1566,body,20,width=425)

text(55,1668,"NEXT: NODES & CLUSTERS   Where does a Pod live, and what changes when its node fails?",24,GREEN,1530)
text(55,1710,"Official sources: Pods · Pod Lifecycle · Volumes · Init Containers · Sidecar Containers · Deployments · Service. Links in lesson.",16,"#617080",1530)

lesson=dict(type="excalidraw",version=2,source="https://excalidraw.com",elements=elements,
            appState=dict(viewBackgroundColor="#ffffff",gridSize=None),files=files)
assert len({e['id'] for e in elements})==len(elements)
assert all(e['fontFamily']==5 for e in elements if e['type']=='text')
for e in elements[1:]:
    assert e['frameId']==FRAME
    assert X<=e['x'] and Y<=e['y']
    assert e['x']+e['width']<=X+1640,e['id']
    assert e['y']+e['height']<=Y+1740,e['id']
(ROOT/'diagrams/03-pods.excalidraw').write_text(json.dumps(lesson,indent=2))
print(f"Created Pods lesson: {len(elements)} elements and {len(files)} embedded library icons; shared scene unchanged.")
