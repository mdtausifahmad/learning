"""Build only the API-object lesson; import, inspect and save the live scene separately."""

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
previous = json.loads((ROOT / "diagrams/backups/before-concept-06.excalidraw").read_text())
last = max((e for e in previous["elements"] if e["type"] == "frame"), key=lambda e: e["y"])
X, Y = last["x"], last["y"] + last["height"] + 100
FRAME = "k8s-concept-06-api-objects"
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind, x, y, w, h, **extra):
    n = len(elements)
    e = dict(id=f"k8s06-{n:03}", type=kind, x=X+x, y=Y+y, width=w, height=h,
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


f = base("frame", 0, 0, 1640, 1980,
         name="06 · API objects — identity, spec & reported status", frameId=None)
f["id"] = FRAME
text(55, 30, "API objects: intent, identity & reported progress", 40, width=1530)
text(55, 88, "A shared record lets independent actors coordinate — while execution catches up.", 25, width=1530)

box(55, 145, 1530, 120, "#f6f7f9", "#8d99a8")
text(78, 162, "1 · PROBLEM   'Scale web from 2 to 3' succeeds. Are three replicas ready?", 28, "#253347", 1480)
text(78, 211, "A command's success cannot describe ongoing work. We need durable intent, a stable identity, and reported observations.", 23, width=1480)
box(55, 295, 1530, 55, "#f6f7f9", "#d7dce3")
text(78, 311, "LOCATOR   Cluster → control plane → API objects in etcd ↔ controllers / node agents → running Pods", 23, width=1480)

text(55, 382, "2 · ONE DEPLOYMENT OBJECT", 27, BLUE, 725)
icon("deploy", 710, 375, 48)
text(55, 424, "Selected fields · fictional observed snapshot", 20, "#617080", 725)
box(55, 464, 705, 78, "#f6f7f9", "#8d99a8")
text(78, 480, "apiVersion: apps/v1       kind: Deployment", 24, width=660)
text(78, 516, "API representation + resource kind", 18, "#617080", 660)

box(55, 554, 705, 124, "#f6f7f9", "#8d99a8")
text(78, 569, "metadata:   name: web   namespace: learn", 24, width=660)
text(78, 610, "uid: <same incarnation>     generation: 8", 23, width=660)
text(78, 650, "Address locates it; UID distinguishes deletion / recreation.", 19, "#617080", 660)

box(55, 690, 705, 85, PB, BLUE)
text(78, 706, "spec:   replicas: 3", 28, BLUE, 660)
text(78, 749, "Requested outcome · written by authorized users / automation", 19, BLUE, 660)
box(55, 787, 705, 126, PG, GREEN)
text(78, 804, "status:   observedGeneration: 8", 26, GREEN, 660)
text(78, 845, "readyReplicas: 2", 26, GREEN, 660)
text(78, 880, "Reported by the controller; may lag physical execution.", 18, GREEN, 660)
text(55, 918, "Manifest ≠ stored object ≠ running processes.\nThis shape is common; fields vary by resource schema.", 21, "#617080", 720)

text(815, 382, "3 · WHERE THE RECORD FITS", 27, BLUE, 770)
box(815, 422, 260, 84, "#f6f7f9", "#657285")
text(833, 438, "You / automation", 24, width=225)
text(833, 477, "submit desired state", 18, width=225)
box(1220, 422, 340, 84, PB, BLUE)
icon("api", 1233, 438, 49)
text(1296, 443, "API server", 28, BLUE, 245)
arrow([(1082, 464), (1214, 464)])
text(1090, 427, "write intent", 18, BLUE, 130)

box(1310, 552, 250, 75, PB, BLUE)
icon("etcd", 1322, 565, 48)
text(1382, 568, "etcd", 26, BLUE, 160)
text(1382, 601, "persists API state", 17, BLUE, 168)
arrow([(1435, 512), (1435, 546)], both=True)

box(815, 700, 335, 95, PB, BLUE)
icon("c-m", 829, 719, 48)
text(891, 713, "Controllers", 26, BLUE, 235)
text(891, 755, "reconcile + report", 20, BLUE, 235)
arrow([(1000, 694), (1000, 570), (1250, 570), (1250, 512)], both=True)
text(820, 587, "watch; write\nobjects / status", 21, BLUE, 350)

box(1220, 700, 340, 95, PG, GREEN)
icon("kubelet", 1234, 719, 48)
text(1296, 713, "Node / kubelet", 25, GREEN, 245)
text(1296, 755, "Pod spec + status", 20, GREEN, 245)
arrow([(1285, 694), (1285, 512)], GREEN, both=True)
text(1310, 649, "watch / report", 19, GREEN, 245)

box(1220, 850, 340, 69, PP, PURPLE)
icon("pod", 1234, 860, 46)
text(1296, 867, "Pods: web + sync", 24, PURPLE, 245)
arrow([(1390, 801), (1390, 844)], GREEN)
text(815, 833, "Deployment → ReplicaSet → Pods\nare separate API objects.\nDeployment status\naggregates progress.", 21, width=380)
text(815, 942, "Arrows show API interactions; the runtime executes containers.", 18, "#617080", 770)

text(55, 1007, "4 · READ THE GAP   Same Deployment UID throughout; illustrative scale-up snapshots, not a timing promise.", 25, width=1530)
cards = [
    (55, "A · CONVERGED", "generation: 7\nspec.replicas: 2", "observedGeneration: 7\nreadyReplicas: 2", "#f6f7f9", "#8d99a8"),
    (450, "B · WRITE ACCEPTED", "generation: 8\nspec.replicas: 3", "observedGeneration: 7\nreadyReplicas: 2", "#f6f7f9", "#8d99a8"),
    (845, "C · CHANGE OBSERVED", "generation: 8\nspec.replicas: 3", "observedGeneration: 8\nreadyReplicas: 2", "#f6f7f9", "#8d99a8"),
    (1240, "D · READY, IF SUCCESS", "generation: 8\nspec.replicas: 3", "observedGeneration: 8\nreadyReplicas: 3", "#f6f7f9", "#8d99a8"),
]
for x, title, desired, observed, fill, color in cards:
    box(x, 1060, 345, 235, fill, color)
    text(x+17, 1078, title, 22, color, 315)
    text(x+17, 1128, desired, 23, "#253347", 315)
    text(x+17, 1210, observed, 21, "#253347", 315)
for x in (410, 805, 1200):
    arrow([(x, 1170), (x+30, 1170)])
text(55, 1317, "Accepted ≠ observed ≠ ready.   C may remain blocked: inspect conditions, Pod state and events.", 25, "#657285", 1530)

text(55, 1380, "5 · FOUR DIFFERENT QUESTIONS   Names and version-like fields are not interchangeable.", 25, width=1530)
for x, title, body in [
    (55, "apiVersion", "Which API representation?\napps/v1 ≠ application version"),
    (450, "UID", "Which object incarnation?\nRecreated name → new UID"),
    (845, "generation", "Which desired-state revision?\nInterpret for this resource kind"),
    (1240, "resourceVersion", "Which stored-object revision?\nConcurrency + watch token"),
]:
    box(x, 1427, 345, 130, "#f6f7f9", "#8d99a8")
    text(x+17, 1443, title, 26, BLUE, 315)
    text(x+17, 1493, body, 20, width=315)
text(55, 1580, "Object address: API group + resource type + namespace (if scoped) + name. API version is not part of identity.", 22, "#617080", 1530)

text(55, 1632, "6 · TRADEOFF → RELATED CONCEPT   Shared records coordinate work; they do not guarantee the outcome.", 25, width=1530)
for x, title, body, fill, color in [
    (55, "Observation lag", "→ generation freshness + conditions\n→ probes, events and diagnostics", PG, GREEN),
    (590, "Concurrent writers", "→ conditional writes + conflict retries\n→ field ownership / server-side apply", PB, BLUE),
    (1125, "Names can be reused", "→ UID + owner references\n→ lifecycle and deletion semantics", PP, PURPLE),
]:
    box(x, 1680, 460, 133, fill, color)
    text(x+20, 1696, title, 26, color, 420)
    text(x+20, 1747, body, 21, width=420)

text(55, 1852, "PREDICT: Does observedGeneration = generation prove readiness? What changes if web is deleted and recreated?", 23, width=1530)
text(55, 1900, "NEXT: LOCAL CLUSTER + KUBECTL   Inspect real API objects and compare desired state with reported progress.", 23, BLUE, 1530)
text(55, 1944, "Official sources: Kubernetes Objects · Object Names and IDs · Namespaces · Kubernetes API · API Concepts · Deployment API · Controllers.", 16, "#617080", 1530)

lesson = dict(type="excalidraw", version=2, source="https://excalidraw.com", elements=elements,
              appState=dict(viewBackgroundColor="#ffffff", gridSize=None), files=files)
assert len({e["id"] for e in elements}) == len(elements)
assert all(e["fontFamily"] == 5 for e in elements if e["type"] == "text")
for e in elements[1:]:
    assert e["frameId"] == FRAME
    assert X <= e["x"] and Y <= e["y"]
    assert e["x"]+e["width"] <= X+1640, e["id"]
    assert e["y"]+e["height"] <= Y+1980, e["id"]
(ROOT / "diagrams/06-api-objects-spec-status.excalidraw").write_text(json.dumps(lesson, indent=2))
print(f"Created API-object lesson: {len(elements)} elements; {len(files)} embedded icons; shared scene unchanged.")
