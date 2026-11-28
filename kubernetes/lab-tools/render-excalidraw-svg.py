"""Export an individual lesson Excalidraw frame to a dependency-free SVG."""

import base64
import html
import json
import sys
import textwrap
from pathlib import Path


def escape(value):
    return html.escape(str(value), quote=True)


def wrap(value, width, font_size):
    columns = max(1, int(width / (font_size * 0.55)))
    lines = []
    for paragraph in value.splitlines() or [""]:
        lines.extend(
            textwrap.wrap(paragraph, columns, break_long_words=True, break_on_hyphens=False)
            or [""]
        )
    return lines


def render(source):
    data = json.loads(source.read_text())
    frames = [element for element in data["elements"] if element.get("type") == "frame"]
    if len(frames) != 1:
        raise ValueError(f"{source}: expected one frame, found {len(frames)}")
    frame = frames[0]
    children = [
        element for element in data["elements"]
        if element.get("frameId") == frame["id"] and not element.get("isDeleted")
    ]
    width, height = frame["width"], frame["height"]
    fx, fy = frame["x"], frame["y"]
    colors = {e.get("strokeColor", "#253347") for e in children if e["type"] == "arrow"}
    markers = {color: f"arrow-{i}" for i,color in enumerate(sorted(colors))}
    defs = '<defs>' + ''.join(
        f'<marker id="{identifier}" markerWidth="9" markerHeight="8" refX="8" refY="4" '
        f'orient="auto-start-reverse" markerUnits="userSpaceOnUse">'
        f'<path d="M0,0 L0,8 L9,4 z" fill="{escape(color)}"/></marker>'
        for color,identifier in markers.items()
    ) + '</defs>'
    font_path = Path(__file__).resolve().parents[1]/"diagrams/fonts/Excalifont-Regular.woff2"
    font_style = ""
    if font_path.exists():
        encoded = base64.b64encode(font_path.read_bytes()).decode()
        font_style = f'<style>@font-face{{font-family:Excalifont;src:url(data:font/woff2;base64,{encoded}) format("woff2");}}</style>'
    output = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">{defs}{font_style}'
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>'
    ]

    for element in children:
        kind = element["type"]
        x, y = element["x"] - fx, element["y"] - fy
        w, h = element["width"], element["height"]
        stroke = escape(element.get("strokeColor", "#253347"))
        fill = escape(element.get("backgroundColor", "transparent"))
        stroke_width = element.get("strokeWidth", 1.5)
        if kind == "rectangle":
            radius = 12 if element.get("roundness") else 0
            output.append(
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
            )
        elif kind == "ellipse":
            output.append(
                f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
            )
        elif kind in ("arrow", "line"):
            points = element.get("points", [[0, 0], [w, h]])
            path = " ".join(
                f'{"M" if index == 0 else "L"} {x + point[0]} {y + point[1]}'
                for index, point in enumerate(points)
            )
            dash = ' stroke-dasharray="8 7"' if element.get("strokeStyle") == "dashed" else ""
            marker = ""
            if kind == "arrow":
                marker_id = markers[element.get("strokeColor", "#253347")]
                if element.get("endArrowhead"):
                    marker += f' marker-end="url(#{marker_id})"'
                if element.get("startArrowhead"):
                    marker += f' marker-start="url(#{marker_id})"'
            output.append(
                f'<path d="{path}" fill="none" stroke="{stroke}" '
                f'stroke-width="{stroke_width}"{dash}{marker}/>'
            )
        elif kind == "text":
            value = element.get("text", "")
            font_size = element.get("fontSize", 20)
            align = element.get("textAlign", "left")
            anchor = {"left": "start", "center": "middle", "right": "end"}.get(align, "start")
            tx = x if anchor == "start" else x + w / 2 if anchor == "middle" else x + w
            lines = value.splitlines() if element.get("customData", {}).get("preserveLines") else wrap(value, w, font_size)
            family = "Excalifont, Arial, sans-serif" if element.get("fontFamily") == 5 else "Arial, sans-serif"
            for index, line in enumerate(lines):
                if not line:
                    continue
                baseline = y + font_size + index * font_size * element.get("lineHeight", 1.25)
                output.append(
                    f'<text x="{tx}" y="{baseline}" fill="{stroke}" '
                    f'data-element-id="{escape(element["id"])}" '
                    f'font-family="{family}" font-size="{font_size}" '
                    f'text-anchor="{anchor}">{escape(line)}</text>'
                )
        elif kind == "image":
            file_record = data.get("files", {}).get(element.get("fileId"), {})
            data_url = file_record.get("dataURL")
            if not data_url:
                raise ValueError(f"{source}: image {element.get('id')} has no embedded file")
            output.append(
                f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
                f'href="{escape(data_url)}" preserveAspectRatio="xMidYMid meet"/>'
            )

    output.append("</svg>")
    return "\n".join(output)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 scripts/render-excalidraw-svg.py diagrams/NN-lesson.excalidraw")
    source = Path(sys.argv[1])
    target = source.with_suffix(".svg")
    target.write_text(render(source))
    print(target)


if __name__ == "__main__":
    main()
