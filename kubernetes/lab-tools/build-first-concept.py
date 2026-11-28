"""Build lesson 1 without changing the two supplied Excalidraw frames.

Icons are SVG previews exported from the user's Excalidraw library through
the visible library UI. No external image dependencies remain in the scene.
"""

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
original = json.loads((ROOT / "diagrams/00-existing-frames.backup.excalidraw").read_text())
elements = []
files = {}
FRAME = "k8s-concept-01-reconciliation"
X = original["elements"][0]["x"]
Y = max(e["y"] + e["height"] for e in original["elements"] if e["type"] == "frame") + 100
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PALE_BLUE, PALE_GREEN, PALE_PURPLE, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"


def base(kind, x, y, w, h, **extra):
    n = len(elements)
    e = dict(id=f"k8s01-{n:03}", type=kind, x=X+x, y=Y+y, width=w, height=h,
             angle=0, strokeColor=INK, backgroundColor="transparent", fillStyle="solid",
             strokeWidth=1.6, strokeStyle="solid", roughness=0, opacity=100,
             groupIds=[], frameId=FRAME, roundness=None, seed=42000+n,
             version=1, versionNonce=81000+n, isDeleted=False, boundElements=None,
             updated=1795255200000, link=None, locked=False)
    e.update(extra)
    elements.append(e)
    return e


def box(x, y, w, h, fill="transparent", color=INK, **kw):
    return base("rectangle", x, y, w, h, backgroundColor=fill, strokeColor=color,
                roundness={"type": 3}, **kw)


def text(x, y, value, size=24, color=INK, width=500, **kw):
    return base("text", x, y, width, len(value.splitlines())*size*1.25,
                text=value, originalText=value, fontSize=size, fontFamily=5,
                textAlign="left", verticalAlign="top", containerId=None,
                autoResize=False, lineHeight=1.25, strokeColor=color, **kw)


def arrow(points, color=BLUE, both=False, dashed=False):
    x, y = points[0]
    return base("arrow", x, y,
                max(p[0] for p in points)-min(p[0] for p in points),
                max(p[1] for p in points)-min(p[1] for p in points),
                points=[[a-x, b-y] for a,b in points],
                startBinding=None, endBinding=None,
                startArrowhead="arrow" if both else None, endArrowhead="arrow",
                strokeColor=color, strokeWidth=2,
                strokeStyle="dashed" if dashed else "solid", elbowed=False)


def icon(name, x, y, size=68):
    data = (ROOT / f"diagrams/icons/{name}.svg").read_bytes()
    fid = hashlib.sha1(data).hexdigest()
    files[fid] = dict(id=fid, mimeType="image/svg+xml", created=1795255200000,
                      dataURL="data:image/svg+xml;base64,"+base64.b64encode(data).decode())
    return base("image", x, y, size, size, fileId=fid, status="saved", scale=[1,1], crop=None)


frame = base("frame", 0, 0, 1640, 1440, name="01 · What Kubernetes does — desired state & reconciliation", frameId=None)
frame["id"] = FRAME
text(55, 32, "What Kubernetes does", 43, width=1500)
text(55, 91, "Declare the outcome. Kubernetes keeps working toward it.", 25, width=1510)
box(55, 149, 1530, 65, "#f6f7f9", "#d7dce3")
text(78, 167, "ARCHITECTURE LOCATOR   Cluster → control plane ↔ worker nodes → Pods → containers", 22, width=1480)

# Column boundaries indicate placement, never a sequence of direct RPC calls.
box(55, 252, 355, 650, "#f6f7f9", "#8d99a8")
box(460, 252, 600, 650, PALE_BLUE, BLUE)
box(1110, 252, 475, 650, PALE_GREEN, GREEN)
text(78, 273, "1 · DECLARE", 26, "#253347", 310)
text(485, 273, "2 · RECONCILE / control plane", 26, BLUE, 555)
text(1135, 273, "3 · RUN / worker node", 26, GREEN, 425)

icon("deploy", 80, 340, 85)
text(180, 346, "Deployment", 28, width=215)
text(180, 385, "web", 23, width=215)
text(82, 464, "replicas: 2", 32, width=310)
text(82, 513, "Pod template:\nour web application", 24, width=310)
icon("rs", 83, 622, 68)
text(168, 626, "ReplicaSet", 25, width=215)
text(168, 662, "maintains Pod count", 19, width=224)
text(82, 748, "Ownership:\nDeployment → ReplicaSet\nReplicaSet → Pods", 22, width=310)
text(82, 848, "These are API objects.", 20, "#253347", 310)
arrow([(414, 386), (495, 386)])
text(419, 345, "apply", 19, BLUE, 80)

box(500, 335, 520, 103, "#dceafe", BLUE)
icon("api", 515, 350)
text(603, 351, "API server", 28, BLUE, 390)
text(603, 392, "the shared cluster API", 21, width=390)
box(850, 485, 170, 78, "#dceafe", BLUE)
icon("etcd", 860, 496, 52)
text(920, 506, "etcd", 25, width=95)
arrow([(935, 440), (935, 481)], both=True)
text(822, 452, "persist", 18, BLUE, 100)

box(500, 505, 300, 148, "#dceafe", BLUE)
icon("c-m", 514, 518, 61)
text(592, 521, "Controllers", 25, BLUE, 200)
text(520, 587, "observe → compare → act", 20, width=265)
arrow([(650, 442), (650, 501)], both=True)
text(506, 457, "watch / write", 18, BLUE, 145)
text(824, 591, "Create API objects.\nContainers run\non the node.", 21, width=205)

box(500, 735, 520, 103, "#dceafe", BLUE)
icon("sched", 515, 751)
text(603, 750, "Scheduler", 28, BLUE, 390)
text(603, 791, "assigns new Pods to nodes", 21, width=390)
arrow([(500, 386), (479, 386), (479, 786), (496, 786)], both=True, dashed=True)
text(517, 858, "Coordination goes through the API.", 21, BLUE, 515)

box(1140, 335, 415, 103, "#d8f5e2", GREEN)
icon("kubelet", 1155, 350)
text(1243, 350, "kubelet", 28, GREEN, 300)
text(1243, 391, "manages assigned Pods", 21, width=300)
arrow([(1024, 386), (1135, 386)], color=GREEN, both=True)
text(1067, 324, "specs /\nstatus", 17, GREEN, 87)
box(1140, 509, 415, 95, YELLOW, "#b78a25")
text(1172, 522, "Container runtime", 28, width=365)
text(1190, 565, "starts the containers", 21, width=355)
arrow([(1347, 443), (1347, 504)], color=GREEN)
text(1367, 464, "asks", 19, GREEN, 100)
for px, label in [(1140, "Pod A"), (1365, "Pod B")]:
    box(px, 690, 190, 148, PALE_PURPLE, PURPLE)
    icon("pod", px+12, 702, 61)
    text(px+83, 714, label, 24, PURPLE, 103)
    box(px+14, 782, 162, 39, "#ffffff", PURPLE)
    text(px+24, 791, "web container", 18, PURPLE, 150)
arrow([(1300, 608), (1300, 646), (1235, 646), (1235, 686)], color=GREEN)
arrow([(1395, 608), (1395, 646), (1460, 646), (1460, 686)], color=GREEN)
text(1140, 858, "Two Pods shown on one example node.", 20, GREEN, 420)

text(55, 950, "If one Pod is deleted, the desired state stays 2.", 30, width=1510)
for x, title, fill, color in [(55,"BEFORE · two Pods",PALE_PURPLE,PURPLE),
                              (590,"GAP · one Pod remains","#f6f7f9","#8d99a8"),
                              (1125,"AFTER · replacement runs","#f6f7f9","#8d99a8")]:
    box(x, 1025, 460, 192, fill, color)
    text(x+23, 1044, title, 24, "#253347" if title.startswith("AFTER") else color, 420)
    icon("pod", x+30, 1105, 62)
    text(x+111, 1122, "A", 26, width=42)
icon("pod", 281, 1105, 62)
text(361, 1122, "B", 26, width=65)
text(791, 1119, "B deleted", 25, "#657285", 230)
icon("pod", 1351, 1105, 62)
text(1431, 1115, "C · new", 24, "#253347", 145)
text(1177, 1180, "Eventually, if recovery can progress", 18, "#657285", 395)
arrow([(520, 1126), (584, 1126)], color="#657285")
arrow([(1055, 1126), (1119, 1126)], color="#657285")
text(55, 1240, "Pod C is a new identity. Recovery takes time; placement and startup can be blocked.", 24, width=1530)
box(55, 1301, 1530, 68, "#f6f7f9", "#8d99a8")
text(78, 1322, "STAFF LENS   API accepted ≠ application available. Check desired state, status, and blockers.", 23, width=1490)
text(55, 1390, "Official sources: Overview · Components · Objects · Controllers · Deployments · Pod lifecycle. Links in the lesson.", 17, "#617080", 1530)

lesson = dict(type="excalidraw", version=2, source="https://excalidraw.com", elements=elements,
              appState=dict(viewBackgroundColor="#ffffff", gridSize=None), files=files)
combined = dict(lesson, elements=original["elements"]+elements, files={**original.get("files", {}), **files})
(ROOT / "diagrams/01-what-kubernetes-does.excalidraw").write_text(json.dumps(lesson, indent=2))
(ROOT / "diagrams/kubernetes-learning.excalidraw").write_text(json.dumps(combined, indent=2))
assert len({e["id"] for e in combined["elements"]}) == len(combined["elements"])
assert all(e.get("fontFamily") == 5 for e in elements if e["type"] == "text")
assert all(e["frameId"] == FRAME for e in elements[1:])
for e in elements[1:]:
    assert X <= e["x"] and Y <= e["y"]
    assert e["x"]+e["width"] <= X+1640, e["id"]
    assert e["y"]+e["height"] <= Y+1440, e["id"]
print(f"Created one frame, {len(elements)} elements, {len(files)} embedded library icons; preserved {len(original['elements'])} original elements.")
