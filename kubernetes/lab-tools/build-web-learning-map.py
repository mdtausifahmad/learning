"""Build stage-gated Excalidraw and SVG maps for the recurring web workload."""

import html
import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRAME_W, FRAME_H = 1640, 980
INK = "#253347"
BLUE, GREEN, YELLOW, PURPLE = "#4263a8", "#357a59", "#f2c94c", "#7950a0"
NEUTRAL, NEUTRAL_FILL = "#657285", "#f6f7f9"

elements = []
svg = []


def element(kind, x, y, width, height, frame_id, **extra):
    n = len(elements)
    item = {
        "id": f"webmap-{n:03}",
        "type": kind,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "angle": 0,
        "strokeColor": INK,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 1.5,
        "strokeStyle": "solid",
        "roughness": 0,
        "opacity": 100,
        "groupIds": [],
        "frameId": frame_id,
        "roundness": {"type": 3} if kind == "rectangle" else None,
        "seed": 75000 + n,
        "version": 1,
        "versionNonce": 175000 + n,
        "isDeleted": False,
        "boundElements": None,
        "updated": 1795352400000,
        "link": None,
        "locked": False,
    }
    item.update(extra)
    elements.append(item)
    return item


def rect(frame_id, x, y, width, height, label, fill=NEUTRAL_FILL, stroke=NEUTRAL, size=23):
    element("rectangle", x, y, width, height, frame_id, backgroundColor=fill, strokeColor=stroke)
    text(frame_id, x + 14, y + 13, label, size, INK, width - 28)
    svg.append(
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="14" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    )
    svg_text(x + 14, y + 13, label, size, INK, width - 28)


def text(frame_id, x, y, value, size=22, color=INK, width=500):
    lines = value.splitlines()
    height = size * 1.25 * len(lines)
    element(
        "text", x, y, width, height, frame_id,
        text=value, originalText=value, fontSize=size, fontFamily=5,
        textAlign="left", verticalAlign="top", containerId=None,
        autoResize=False, lineHeight=1.25, strokeColor=color,
    )
    svg_text(x, y, value, size, color, width)


def svg_text(x, y, value, size, color, width):
    columns = max(1, int(width / (size * 0.55)))
    lines = []
    for paragraph in value.splitlines() or [""]:
        lines.extend(
            textwrap.wrap(paragraph, columns, break_long_words=True, break_on_hyphens=False)
            or [""]
        )
    for index, line in enumerate(lines):
        svg.append(
            f'<text x="{x}" y="{y + size + index * size * 1.25}" fill="{color}" '
            f'font-family="Arial, sans-serif" font-size="{size}">{html.escape(line)}</text>'
        )


def arrow(frame_id, x1, y1, x2, y2, label="", dashed=False, color=NEUTRAL):
    element(
        "arrow", x1, y1, max(abs(x2 - x1), 1), max(abs(y2 - y1), 1), frame_id,
        points=[[0, 0], [x2 - x1, y2 - y1]], startBinding=None, endBinding=None,
        startArrowhead=None, endArrowhead="arrow", strokeColor=color,
        strokeStyle="dashed" if dashed else "solid",
    )
    dash = ' stroke-dasharray="8 7"' if dashed else ""
    svg.append(
        f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" stroke="{color}" '
        f'stroke-width="3" marker-end="url(#arrow)"{dash}/>'
    )
    if label:
        tx, ty = (x1 + x2) / 2, (y1 + y2) / 2 - 9
        text(frame_id, tx - 30, ty, label, 16, INK, 100)


def frame(frame_id, x, y, title, locator):
    element(
        "frame", x, y, FRAME_W, FRAME_H, None,
        frameId=None, name=title,
    )
    elements[-1]["id"] = frame_id
    svg.append(
        f'<g id="{frame_id}" transform="translate({x} {y})"><rect x="0" y="0" width="{FRAME_W}" '
        f'height="{FRAME_H}" rx="18" fill="#ffffff" stroke="#cbd5e1" stroke-width="2"/>'
    )
    # Children use absolute canvas coordinates in Excalidraw and local coordinates in SVG.
    text(frame_id, x + 35, y + 24, title, 30, INK, FRAME_W - 70)
    text(frame_id, x + 35, y + 73, locator, 18, NEUTRAL, FRAME_W - 70)
    svg.append("</g>")


stages = [
    ("webmap-stage-01", 0, 0, "Stage 1 · What runs, and who acts?",
     "Lessons 01–07 · API intent becomes a running Pod"),
    ("webmap-stage-02", 1740, 0, "Stage 2 · Keep the application under control",
     "Lessons 08–12 · Names, selection, ownership, and Pod signals"),
    ("webmap-stage-03", 0, 1040, "Stage 3 · Connect clients to changing Pods",
     "Lessons 13–19 · Name lookup, endpoint discovery, policy, and configuration"),
    ("webmap-stage-04", 1740, 1040, "Stage 4 · Place, protect, and extend the workload",
     "Lessons 20–29 · Capacity, constraints, state, finite work, and node agents"),
]

# Stage 1: the only workload resource shown is a Pod.
fid, fx, fy, *_ = stages[0]
frame(fid, fx, fy, stages[0][3], stages[0][4])
for x, label, fill, stroke in [
    (fx+45, "Operator\nPod intent", NEUTRAL_FILL, NEUTRAL),
    (fx+360, "API server\nrecords object", "#eff6ff", BLUE),
    (fx+675, "Scheduler\nselects Node", "#eff6ff", BLUE),
    (fx+990, "Node + kubelet\nprepare runtime", "#effbf3", GREEN),
    (fx+1305, "Pod\nweb container", "#f3eaff", PURPLE),
]:
    rect(fid, x, fy+300, 250, 145, label, fill, stroke)
for a, b, label in [(fx+295,fx+355,"1"),(fx+610,fx+670,"2"),(fx+925,fx+985,"3"),(fx+1240,fx+1300,"4")]:
    arrow(fid, a, fy+370, b, fy+370, label)
rect(fid, fx+430, fy+575, 800, 92,
     "Control loops observe API state asynchronously; accepted is not the same as running.",
     NEUTRAL_FILL, NEUTRAL, 20)

# Stage 2: the same web app gains namespaces, labels, a Deployment, and probes.
fid, fx, fy, *_ = stages[1]
frame(fid, fx, fy, stages[1][3], stages[1][4])
rect(fid, fx+65, fy+300, 300, 150, "Namespace\nvisual-dev", "#eff6ff", BLUE)
rect(fid, fx+440, fy+300, 300, 150, "Deployment\nweb", "#eff6ff", BLUE)
rect(fid, fx+815, fy+300, 300, 150, "ReplicaSet\nmaintains count", "#eff6ff", BLUE)
rect(fid, fx+1190, fy+300, 350, 150, "Pod\napp=web · probes", "#f3eaff", PURPLE)
for a,b,label in [(fx+365,fx+435,"1"),(fx+740,fx+810,"2"),(fx+1115,fx+1185,"3")]:
    arrow(fid,a,fy+375,b,fy+375,label)
rect(fid, fx+485, fy+575, 670, 90,
     "Pod names and UIDs change; stable labels and controller intent connect the workload.",
     NEUTRAL_FILL, NEUTRAL, 20)

# Stage 3: add the separately configured access and data paths.
fid, fx, fy, *_ = stages[2]
frame(fid, fx, fy, stages[2][3], stages[2][4])
rect(fid, fx+35, fy+300, 250, 135, "Client\nlookup + request", NEUTRAL_FILL, NEUTRAL)
rect(fid, fx+345, fy+185, 250, 105, "Cluster DNS\nname → address", "#eff6ff", BLUE)
rect(fid, fx+345, fy+360, 250, 135, "Service\nstable entry", "#eff6ff", BLUE)
rect(fid, fx+655, fy+360, 250, 135, "Data plane\nselect endpoint", "#effbf3", GREEN)
rect(fid, fx+1275, fy+360, 300, 135, "Ready Pod\nweb :8080", "#f3eaff", PURPLE)
arrow(fid, fx+285, fy+335, fx+390, fy+290, "1")
for a,b,label in [(fx+285,fx+340,"2"),(fx+595,fx+650,"3"),(fx+905,fx+1270,"4")]:
    arrow(fid,a,fy+428,b,fy+428,label)
text(fid,fx+35,fy+510,"Resolve the Service name first; the client then sends its request to the Service.",18,INK,1000)
rect(fid, fx+260, fy+555, 500, 105, "Service + EndpointSlice state\nconfigure backend discovery", "#eff6ff", BLUE, 20)
rect(fid, fx+880, fy+555, 550, 105, "NetworkPolicy may constrain the path;\nConfigMap / Secret configure the app", NEUTRAL_FILL, NEUTRAL, 19)
arrow(fid,fx+760,fy+605,fx+960,fy+435,"API state",True,BLUE)
arrow(fid,fx+1155,fy+610,fx+1420,fy+435,"policy / config",True,NEUTRAL)

# Stage 4: resource decisions and supporting workloads surround the same web app.
fid, fx, fy, *_ = stages[3]
frame(fid, fx, fy, stages[3][3], stages[3][4])
rect(fid,fx+55,fy+285,330,145,"web Pod\nrequests + constraints",NEUTRAL_FILL,NEUTRAL)
rect(fid,fx+465,fy+285,330,145,"Scheduler\nfeasible Node", "#eff6ff",BLUE)
rect(fid,fx+875,fy+285,330,145,"Node + kubelet\nweb runs", "#effbf3",GREEN)
rect(fid,fx+1285,fy+285,300,145,"Pod\nweb :8080","#f3eaff",PURPLE)
for a,b,label in [(fx+385,fx+460,"1"),(fx+795,fx+870,"2"),(fx+1205,fx+1280,"3")]:
    arrow(fid,a,fy+355,b,fy+355,label)
rect(fid,fx+70,fy+565,430,115,"Stateful companion\nclaim + stable identity",NEUTRAL_FILL,NEUTRAL,20)
rect(fid,fx+605,fy+565,430,115,"Job / CronJob\nfinite supporting work",NEUTRAL_FILL,NEUTRAL,20)
rect(fid,fx+1140,fy+565,430,115,"DaemonSet\nnode-level platform agent",NEUTRAL_FILL,NEUTRAL,20)
text(fid,fx+250,fy+740,"These are distinct workload contracts, not extra replicas of the web frontend.",20,INK,1150)

svg_parts = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="3380" height="2020" viewBox="0 0 3380 2020">',
    '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L9,3 z" fill="#657285"/></marker></defs>',
    '<rect x="0" y="0" width="3380" height="2020" fill="#f8fafc"/>',
]
# svg items were appended in absolute coordinates; group transforms are deliberately omitted
# from individual elements so the paired source remains easy to inspect and export.
svg_parts.extend(svg)
svg_parts.append("</svg>")

scene = {
    "type": "excalidraw",
    "version": 2,
    "source": "https://excalidraw.com",
    "elements": elements,
    "appState": {"viewBackgroundColor": "#f8fafc", "gridSize": None},
    "files": {},
}
(ROOT / "diagrams/web-app-learning-map.excalidraw").write_text(json.dumps(scene, indent=2))
(ROOT / "diagrams/web-app-learning-map.svg").write_text("\n".join(svg_parts))
print(f"Wrote {len(elements)} Excalidraw elements across four stage-gated frames.")
