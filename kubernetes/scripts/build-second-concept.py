"""Build the containers lesson; never overwrite the shared live-scene backup.

Run from any directory. Import only the new frame into Excalidraw, verify its
rendering, then save the full live scene separately to retain user edits.
"""

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
previous = json.loads((ROOT / "diagrams/backups/before-concept-02.excalidraw").read_text())
frames = sorted((e for e in previous["elements"] if e["type"] == "frame"), key=lambda e: e["y"])
X, Y = frames[-1]["x"], frames[-1]["y"] + frames[-1]["height"] + 100
FRAME = "k8s-concept-02-containers-images-registries"
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind, x, y, w, h, **extra):
    n = len(elements)
    e = dict(id=f"k8s02-{n:03}", type=kind, x=X+x, y=Y+y, width=w, height=h,
             angle=0, strokeColor=INK, backgroundColor="transparent", fillStyle="solid",
             strokeWidth=1.6, strokeStyle="solid", roughness=0, opacity=100,
             groupIds=[], frameId=FRAME, roundness=None, seed=52000+n,
             version=1, versionNonce=91000+n, isDeleted=False, boundElements=None,
             updated=1795262400000, link=None, locked=False)
    e.update(extra)
    elements.append(e)
    return e


def box(x, y, w, h, fill="transparent", color=INK, **kw):
    return base("rectangle", x, y, w, h, backgroundColor=fill, strokeColor=color,
                roundness={"type": 3}, **kw)


def text(x, y, value, size=24, color=INK, width=500):
    return base("text", x, y, width, len(value.splitlines())*size*1.25,
                text=value, originalText=value, fontSize=size, fontFamily=5,
                textAlign="left", verticalAlign="top", containerId=None,
                autoResize=False, lineHeight=1.25, strokeColor=color)


def arrow(points, color=BLUE, dashed=False):
    x, y = points[0]
    return base("arrow", x, y,
                max(p[0] for p in points)-min(p[0] for p in points),
                max(p[1] for p in points)-min(p[1] for p in points),
                points=[[a-x,b-y] for a,b in points], startBinding=None, endBinding=None,
                startArrowhead=None, endArrowhead="arrow", strokeColor=color,
                strokeWidth=2, strokeStyle="dashed" if dashed else "solid", elbowed=False)


def icon(name, x, y, size=56):
    data = (ROOT / f"diagrams/icons/{name}.svg").read_bytes()
    fid = hashlib.sha1(data).hexdigest()
    files[fid] = dict(id=fid, mimeType="image/svg+xml", created=1795262400000,
                      dataURL="data:image/svg+xml;base64,"+base64.b64encode(data).decode())
    return base("image", x, y, size, size, fileId=fid, status="saved", scale=[1,1], crop=None)


f = base("frame", 0, 0, 1640, 1700,
         name="02 · Containers, images & registries — package, distribute, run", frameId=None)
f["id"] = FRAME
text(55, 30, "Containers, images & registries", 42, width=1530)
text(55, 88, "Why does the same application work on my laptop, but fail on the server?", 25, width=1530)

# Begin with the problem, before introducing the proposed abstractions.
box(55, 151, 1530, 166, "#f6f7f9", "#8d99a8")
text(78, 168, "1 · THE PROBLEM   Copying the app leaves its environment behind.", 27, "#253347", 1480)
box(80, 222, 440, 68, "#ffffff", "#b4bac3")
text(100, 242, "Laptop: app + runtime A → works", 23, width=407)
box(600, 222, 440, 68, "#ffffff", "#8d99a8")
text(620, 242, "Server: app + runtime B → fails", 23, "#253347", 407)
text(1100, 226, "Manual installation can drift.\nGoal: carry the dependencies.", 21, width=450)
arrow([(526, 256), (590, 256)], color="#657285")

# These are explanatory artifact roles, not Kubernetes API resource kinds.
for x, fill, color in [(55,PB,BLUE),(590,"#f6f7f9","#657285"),(1125,YELLOW,"#b78a25")]:
    box(x, 365, 460, 290, fill, color)
text(78, 385, "2 · IMAGE / package", 28, BLUE, 420)
for dy, fill, title in [(0,"#dceafe","App code"),(34,"#e8f0fc","Runtime + libraries")]:
    box(82, 441+dy, 400, 31, fill, BLUE)
    text(100, 445+dy, title, 19, BLUE, 370)
text(82, 527, "Ready-to-run artifact.\nSame image → many containers.", 23, width=405)
text(82, 610, "Limit: an image is not execution.", 20, "#657285", 415)

text(613, 385, "3 · REGISTRY / distribute", 28, "#516071", 420)
box(620, 440, 400, 73, "#ffffff", "#657285")
text(641, 462, "registry.example/team/web:v1", 22, width=370)
text(617, 540, "Publish; nodes pull images.\nStores artifacts, not processes.", 22, width=416)
text(617, 610, "Cost: network + access + availability.", 19, "#516071", 420)
arrow([(520, 477), (584, 477)])
text(521, 439, "push", 18, "#657285", 68)

text(1148, 385, "4 · CONTAINER / execute", 28, "#8a6913", 420)
box(1154, 440, 400, 73, "#ffffff", "#b78a25")
text(1175, 462, "An isolated execution of the app", 23, width=370)
text(1152, 540, "Runtime creates from an image.\nContainers share a Linux kernel.", 22, width=416)
text(1152, 610, "Limit: local writes are ephemeral.", 20, "#657285", 416)

text(55, 720, "5 · FIT IN THE ARCHITECTURE   Build/publish outside the Kubernetes execution flow.", 25, width=1510)
text(55, 761, "The registry is drawn outside the cluster; this is a deployment choice.", 20, "#617080", 1450)

# Keep the API reference path separate from the registry image-data path.
box(55, 835, 450, 380, PB, BLUE)
icon("api", 79, 859, 65)
text(160, 868, "CONTROL PLANE", 27, BLUE, 325)
text(82, 952, "Pod spec → image reference", 24, BLUE, 401)
text(82, 1004, "image: registry.example/\n       team/web:v1", 24, width=399)
text(82, 1112, "API traffic carries the spec.\nRegistry traffic carries image data.", 21, BLUE, 410)
box(590, 785, 995, 430, PG, GREEN)
text(615, 802, "WORKER NODE", 25, GREEN, 340)
text(1110, 802, "Cluster → node → Pod → container", 20, GREEN, 445)
box(620, 858, 220, 89, "#d8f5e2", GREEN)
icon("kubelet", 632, 876, 49)
text(694, 884, "kubelet", 26, GREEN, 135)
arrow([(510, 904), (614, 904)])
text(522, 864, "spec", 18, "#657285", 85)
box(920, 858, 625, 89, YELLOW, "#b78a25")
text(944, 871, "Container runtime · e.g. containerd", 26, "#8a6913", 580)
text(944, 911, "obtains the image and starts containers", 21, width=580)
arrow([(845, 904), (914, 904)], color=GREEN)
text(853, 865, "CRI", 18, "#657285", 65)

# Runtime pulls from the registry. Arrow direction represents artifact data.
arrow([(820, 660), (820, 697), (1612, 697), (1612, 903), (1550, 903)], color=GREEN, dashed=True)
text(1110, 663, "Image data (pull when required)", 19, "#657285", 460)
box(620, 1015, 320, 171, "#ffffff", "#9ca9b7")
text(643, 1035, "Local image cache", 25, width=278)
text(643, 1084, "One reusable image;\nnot the running process.", 21, width=278)
arrow([(957, 950), (957, 1100), (944, 1100)], color="#657285")

for px, label in [(1065,"Pod A"),(1330,"Pod B")]:
    box(px, 1015, 215, 171, PP, PURPLE)
    icon("pod", px+12, 1029, 52)
    text(px+78, 1040, label, 25, PURPLE, 125)
    box(px+13, 1113, 189, 50, "#ffffff", PURPLE)
    text(px+26, 1127, "web container", 21, PURPLE, 173)
arrow([(1172, 951), (1172, 1010)], color=GREEN)
arrow([(1438, 951), (1438, 1010)], color=GREEN)
text(1055, 1226, "Same image. Two separate executions.", 22, GREEN, 530)

box(55, 1282, 1530, 73, "#f6f7f9", "#d7dce3")
text(78, 1295, "IDENTITY   :v1 is a movable tag.  @sha256:<digest> pins content.", 25, width=1485)
text(78, 1330, "A digest identifies content; it does not repair vulnerable content or guarantee host compatibility.", 19, "#617080", 1485)

text(55, 1394, "6 · TRADEOFF → NEXT CONCEPT   Each improvement leaves another problem to handle.", 26, width=1530)
for x, title, body, fill, color in [
    (55,"Shared kernel / shared capacity","→ security hardening + isolation choice\n→ CPU/memory requests and limits","#f6f7f9","#8d99a8"),
    (590,"Distribution can block startup","→ pull policy + cache + credentials\nRegistry reliability still matters.","#f6f7f9","#657285"),
    (1125,"Data and lifecycle remain","→ volumes for data lifetime\n→ controllers for desired replicas","#f6f7f9","#8d99a8"),
]:
    box(x, 1450, 460, 143, fill, color)
    text(x+20, 1467, title, 24, "#253347", 425)
    text(x+20, 1518, body, 20, width=425)

text(55, 1620, "NEXT: PODS   What if containers must share a node, networking, and volumes as one unit?", 25, "#253347", 1530)
text(55, 1665, "Official Kubernetes sources: Containers · Images · Container Runtimes · Overview · Pods · Volumes · Resource Management. Links in lesson.", 16, "#617080", 1530)

lesson = dict(type="excalidraw", version=2, source="https://excalidraw.com", elements=elements,
              appState=dict(viewBackgroundColor="#ffffff", gridSize=None), files=files)
assert len({e["id"] for e in elements}) == len(elements)
assert all(e.get("fontFamily")==5 for e in elements if e["type"]=="text")
for e in elements[1:]:
    assert e["frameId"] == FRAME
    assert X <= e["x"] and Y <= e["y"]
    assert e["x"]+e["width"] <= X+1640, e["id"]
    assert e["y"]+e["height"] <= Y+1700, e["id"]
(ROOT / "diagrams/02-containers-images-registries.excalidraw").write_text(json.dumps(lesson,indent=2))
print(f"Created lesson 02: {len(elements)} elements, {len(files)} embedded library icons. Existing canvas files unchanged.")
