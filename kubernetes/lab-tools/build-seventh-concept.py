"""Build only the local-cluster lesson; import, inspect and save the live scene separately."""

import base64
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
previous = json.loads((ROOT / "diagrams/backups/before-concept-07.excalidraw").read_text())
last = max((e for e in previous["elements"] if e["type"] == "frame"), key=lambda e: e["y"])
X, Y = last["x"], last["y"] + last["height"] + 100
FRAME = "k8s-concept-07-local-cluster"
INK, BLUE, GREEN, PURPLE = "#253347", "#4263a8", "#357a59", "#7950a0"
PB, PG, PP, YELLOW = "#eff6ff", "#effbf3", "#f3eaff", "#fff4cf"
elements, files = [], {}


def base(kind, x, y, w, h, **extra):
    n = len(elements)
    e = dict(id=f"k8s07-{n:03}", type=kind, x=X+x, y=Y+y, width=w, height=h,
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


f = base("frame", 0, 0, 1640, 2080,
         name="07 · Local cluster & kubectl — provision, target, observe", frameId=None)
f["id"] = FRAME
text(55, 30, "Local cluster + kubectl: turn the model into evidence", 39, width=1530)
text(55, 89, "One laptop, real Kubernetes APIs, a small application — and a repeatable learning loop.", 25, width=1530)

box(55, 145, 1530, 120, "#f6f7f9", "#8d99a8")
text(78, 162, "1 · PROBLEM   We can name the components. How do we practise and test our predictions?", 27, "#253347", 1480)
text(78, 213, "Running a container alone gives us no Kubernetes API or workload controllers. A local cluster supplies those roles.", 23, width=1480)
box(55, 295, 1530, 55, "#f6f7f9", "#d7dce3")
text(78, 311, "LOCATOR   kubectl → API server → stored intent → controllers / scheduler → kubelet + runtime → Pods", 23, width=1480)

box(55, 395, 1530, 660, "#fcfcfd", "#8d99a8")
text(78, 414, "2 · YOUR MAC   Client tools outside the cluster; Kubernetes runs inside Linux.", 27, width=1480)
box(95, 520, 340, 80, "#f6f7f9", "#657285")
text(115, 536, "kubectl", 29, width=300)
text(115, 576, "client · sends API requests", 19, width=300)
box(95, 665, 340, 130, "#f6f7f9", "#8d99a8")
text(115, 681, "Dedicated kubeconfig", 25, "#253347", 300)
text(115, 727, "context → cluster + user\n+ namespace default", 21, width=300)
arrow([(265, 659), (265, 606)], "#657285", dashed=True)
text(287, 620, "read", 18, "#657285", 100)
box(95, 855, 340, 75, "#f6f7f9", "#8d99a8")
text(115, 869, "kind", 28, "#253347", 300)
text(115, 908, "tool · provisions the cluster", 18, width=300)

box(600, 460, 950, 550, "#f6f7f9", "#8d99a8")
text(625, 478, "LINUX VM / PODMAN ENGINE", 26, "#253347", 890)
text(625, 517, "Outer provider creates a node container; this is not the Pod runtime.", 19, width=890)
box(625, 550, 900, 420, "#f6f9fc", "#657285")
icon("node", 640, 564, 39)
text(693, 568, "ONE KIND NODE CONTAINER · control plane + workload roles", 23, width=805)

box(650, 610, 450, 300, PB, BLUE)
text(672, 626, "CONTROL PLANE", 22, BLUE, 405)
box(670, 670, 185, 75, "#dceafe", BLUE)
icon("api", 681, 686, 40)
text(731, 686, "API server", 23, BLUE, 116)
box(895, 670, 175, 75, "#dceafe", BLUE)
icon("etcd", 905, 686, 40)
text(952, 690, "etcd", 25, BLUE, 106)
arrow([(861, 707), (889, 707)], both=True)
box(670, 800, 400, 80, "#dceafe", BLUE)
icon("c-m", 683, 816, 43)
text(739, 812, "Controllers + scheduler", 23, BLUE, 315)
text(739, 852, "reconcile / place via API", 18, width=315)
arrow([(762, 751), (762, 794)], both=True)

box(1140, 610, 360, 300, PG, GREEN)
text(1160, 626, "WORKLOAD EXECUTION", 22, GREEN, 320)
box(1160, 670, 320, 60, "#d8f5e2", GREEN)
icon("kubelet", 1170, 681, 37)
text(1220, 685, "kubelet", 24, GREEN, 245)
box(1160, 766, 320, 55, YELLOW, "#b78a25")
text(1180, 779, "containerd runtime", 23, "#8a6913", 280)
arrow([(1320, 736), (1320, 760)], GREEN)
box(1160, 853, 320, 45, PP, PURPLE)
icon("pod", 1171, 857, 35)
text(1220, 861, "Pods → containers", 22, PURPLE, 245)
arrow([(1320, 827), (1320, 847)], GREEN)
arrow([(840, 664), (840, 653), (1118, 653), (1118, 695), (1154, 695)], GREEN, both=True)
text(870, 620, "Pod spec / status", 17, GREEN, 260)

arrow([(442, 560), (560, 560), (560, 708), (664, 708)])
text(452, 607, "HTTPS\nAPI requests", 19, BLUE, 140)
arrow([(442, 890), (565, 890), (565, 945), (619, 945)], "#657285", dashed=True)
text(442, 910, "creates node", 16, "#657285", 150)
text(651, 930, "Logical roles share one node and one laptop failure domain.", 21, "#617080", 850)
text(78, 1022, "kind provisions. kubectl requests. Controllers keep reconciling after the kubectl process exits.", 22, width=1480)

text(55, 1100, "3 · PRACTISE THE LOOP   Commands below are abbreviated; the lesson supplies the explicit target flags.", 25, width=1530)
for x, title, command, body, fill, color in [
    (55, "PROVISION", "kind create cluster", "Creates the API + node.\nWait, then inspect Nodes.", "#f6f7f9", "#8d99a8"),
    (450, "TARGET + INSPECT", "kubectl get nodes", "Kubeconfig + context\nselect where requests go.", "#f6f7f9", "#8d99a8"),
    (845, "DECLARE", "kubectl apply -f web.yaml", "Deployment spec:\nreplicas: 2", "#f6f7f9", "#8d99a8"),
    (1240, "OBSERVE", "kubectl rollout status", "Inspect status + Pods;\nthen verify HTTP response.", "#f6f7f9", "#8d99a8"),
]:
    box(x, 1150, 345, 185, fill, color)
    text(x+17, 1168, title, 23, "#253347", 315)
    text(x+17, 1215, command, 20, "#253347", 315)
    text(x+17, 1265, body, 21, width=315)
for x in (410, 805, 1200):
    arrow([(x, 1240), (x+30, 1240)])

text(55, 1378, "4 · PREDICT, CHANGE, CHECK   Observe recovery and configuration drift on your dedicated learning cluster.", 25, width=1530)
for x, title, body in [
    (55, "Scale 2 → 3", "Live spec changes; status catches up.\nReapply replicas: 2 → target returns to 2."),
    (590, "Delete one managed Pod", "A replacement Pod gets a new UID.\nIt is created to meet the replica target."),
    (1125, "Stop kubectl / the tunnel", "Controllers keep working.\nA temporary port-forward stops with it."),
]:
    box(x, 1430, 460, 130, "#f6f7f9", "#8d99a8")
    text(x+20, 1447, title, 25, "#253347", 420)
    text(x+20, 1498, body, 20, width=420)

box(55, 1605, 1530, 95, "#f6f7f9", "#8d99a8")
text(78, 1621, "TARGET EACH REQUEST   kubeconfig → context (cluster, user, namespace default)", 25, "#253347", 1480)
text(78, 1665, "This lab uses its own file + explicit context. A context selects access settings; it does not grant permissions.", 22, width=1480)

text(55, 1742, "5 · TRADEOFF → RELATED CONCEPT   A useful learning environment has deliberate limits.", 25, width=1530)
for x, title, body, fill, color in [
    (55, "One laptop, one failure domain", "→ multi-node placement next\n→ real hosts for resilience validation", "#f6f7f9", "#8d99a8"),
    (590, "Nested runtimes + images", "→ registry access / image loading\n→ resource budgets and diagnostics", "#f6f7f9", "#8d99a8"),
    (1125, "Temporary local access", "→ port-forward for this experiment\n→ Services / Gateway for durable access", "#f6f7f9", "#8d99a8"),
]:
    box(x, 1790, 460, 135, fill, color)
    text(x+20, 1807, title, 24, "#253347", 420)
    text(x+20, 1857, body, 20, width=420)
text(55, 1970, "NEXT: NAMESPACES   How do we scope names, organize workloads, and understand the limits of that boundary?", 23, "#253347", 1530)
text(55, 2020, "Official: Kubernetes Tools · kubeconfig · Version Skew · Hello Minikube · Deployments · Port Forwarding · kind Quick Start / Configuration · Podman Machine.", 16, "#617080", 1530)

lesson = dict(type="excalidraw", version=2, source="https://excalidraw.com", elements=elements,
              appState=dict(viewBackgroundColor="#ffffff", gridSize=None), files=files)
assert len({e["id"] for e in elements}) == len(elements)
assert all(e["fontFamily"] == 5 for e in elements if e["type"] == "text")
for e in elements[1:]:
    assert e["frameId"] == FRAME
    assert X <= e["x"] and Y <= e["y"]
    assert e["x"]+e["width"] <= X+1640, e["id"]
    assert e["y"]+e["height"] <= Y+2080, e["id"]
(ROOT / "diagrams/07-local-cluster-kubectl.excalidraw").write_text(json.dumps(lesson, indent=2))
print(f"Created local-cluster lesson: {len(elements)} elements; {len(files)} embedded icons; shared scene unchanged.")


