"""Refine the user's preferred teaching diagrams while preserving their content.

The unchanged input is diagrams/sources/diagram_kubernetes.excalidraw.
Targeted layout corrections live in diagrams/layout-adjustments.json.
Run render-diagram-pngs.mjs afterwards for font-aware validation and PNG export.
"""
import copy
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "diagrams"
SOURCE = OUT / "sources/diagram_kubernetes.excalidraw"


def load(path):
    return json.loads(path.read_text())


def scene(elements, files):
    used = {e.get("fileId") for e in elements if e["type"] == "image"}
    return dict(type="excalidraw", version=2, source="https://excalidraw.com",
                elements=elements, appState={"viewBackgroundColor":"#ffffff", "gridSize":20},
                files={key:value for key,value in files.items() if key in used})


def main():
    original = load(SOURCE)
    old_master = load(OUT/"kubernetes-learning.excalidraw")
    adjustments = load(OUT/"layout-adjustments.json")
    sources = [e for e in original["elements"] if not e.get("isDeleted")]
    by_id = {e["id"]:e for e in sources}
    frames = [e for e in sources if e["type"] == "frame"]
    assert len(frames) == 31
    references = {e["id"] for e in old_master["elements"]
                  if e["type"] == "frame" and e.get("name", "").startswith("00")}
    master_elements = [copy.deepcopy(e) for e in old_master["elements"]
                       if e["id"] in references or e.get("frameId") in references]
    files = {**old_master.get("files", {}), **original.get("files", {})}
    lessons = []
    next_y = max(e["y"]+e["height"] for e in master_elements if e["type"] == "frame")+100
    for number, source_frame in enumerate(frames[2:], 1):
        docs = [p for p in (ROOT/"docs").glob(f"{number:02}-*.md") if not p.stem.endswith("synthesis")]
        assert len(docs) == 1, docs
        path = OUT/f"{docs[0].stem}.excalidraw"
        target_frame = next(e for e in load(path)["elements"] if e["type"] == "frame")
        elements = copy.deepcopy([e for e in sources if e["id"] == source_frame["id"]
                                  or e.get("frameId") == source_frame["id"]])
        id_map = {source_frame["id"]:target_frame["id"]}
        for e in elements:
            if e["type"] == "frame":
                e["id"] = target_frame["id"]
                e["name"] = target_frame["name"]
            else:
                e["frameId"] = target_frame["id"]
            if e.get("containerId") in id_map:
                e["containerId"] = id_map[e["containerId"]]
            for binding in ("startBinding", "endBinding"):
                if e.get(binding) and e[binding].get("elementId") in id_map:
                    e[binding]["elementId"] = id_map[e[binding]["elementId"]]
            if e["type"] == "text":
                e.setdefault("customData", {})["preserveLines"] = True
                assert e["fontFamily"] == 5
            change = adjustments.get(e["id"], {})
            # Frames are addressed by their source ID in the correction map.
            if e["type"] == "frame":
                change = adjustments.get(source_frame["id"], {})
            for field,value in change.items():
                if field in ("dx", "dy"):
                    e[field[1:]] += value
                else:
                    e[field] = value
            if change:
                e["version"] = e.get("version", 1)+1
            if e["type"] == "text":
                assert re.sub(r"\s+", "", e["text"]) == re.sub(r"\s+", "", by_id[e["id"]]["text"]), e["id"]
        assert len(elements) == len({e["id"] for e in elements})
        frame = next(e for e in elements if e["type"] == "frame")
        # Give footnotes breathing room and keep the original single-column
        # lesson order when a repaired panel needs a little more vertical space.
        content_bottom = max(e["y"]+e["height"] for e in elements if e["type"] not in ("frame", "arrow"))
        frame["height"] = max(frame["height"], content_bottom-frame["y"]+24)
        dy = next_y-frame["y"]
        for e in elements:
            e["y"] += dy
        next_y += frame["height"]+100
        data = scene(elements, files)
        path.write_text(json.dumps(data, indent=2)+"\n")
        lessons.append((path, data))
        master_elements.extend(elements)
    assert len(master_elements) == len({e["id"] for e in master_elements})
    (OUT/"kubernetes-learning.excalidraw").write_text(json.dumps(scene(master_elements, files), indent=2)+"\n")
    for name,start,end in [("08-12-application-concepts",8,12),
                           ("13-19-connectivity-concepts",13,19),
                           ("20-29-resource-concepts",20,29)]:
        elements = [e for _,s in lessons[start-1:end] for e in s["elements"]]
        (OUT/f"{name}.excalidraw").write_text(json.dumps(scene(elements, files), indent=2)+"\n")
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("svg_export", ROOT/"scripts/render-excalidraw-svg.py")
    exporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exporter)
    for path, data in lessons:
        path.with_suffix(".svg").write_text(exporter.render(path))
    synthesis_builder = ROOT/"scripts/build-synthesis-diagrams.py"
    if synthesis_builder.exists():
        subprocess.run([sys.executable, str(synthesis_builder)], check=True)
    print(f"Restored {len(lessons)} original lesson diagrams; {len(adjustments)} targeted element corrections.")


if __name__ == "__main__":
    main()
