"""Connection points ("ports") for sprites, derived once from each sprite's flow anchors and its alpha mask.

    python -m optergy_mcp.optanim.ports          # (re)write sprites/<cat>/<id>.ports.json for every sprite
    python -m optergy_mcp.optanim.ports --sheet  # also write docs/ports_check.jpg (ports drawn on every sprite)

A builder can declare a port explicitly as a `port_<anchor>` point (used where the flow line crosses another part
of the drawing in 2D, e.g. a base plinth). Otherwise it is derived. A port is where a pipe or duct meets the drawn equipment:
    {"pt": [x, y], "dir": [dx, dy], "axis": "h"|"v", "visible": true|false}
in 0-1 sprite coordinates. `pt` is the first opaque pixel walking in from the outer end of the anchor's flow
segment (the visible nozzle tip); `dir` points away from the equipment; `visible` is false when no opaque
pixel lies on the segment (no drawn nozzle there, e.g. a discharge plume or a flow line drawn over the body),
in which case `pt` is the segment's inner end. Re-run after a Blender re-render.
"""

from __future__ import annotations

import json
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "sprites")
ALPHA_ON = 160


def ports_for(png: str, anchors: dict) -> dict:
    with Image.open(png) as im:
        a = im.convert("RGBA").getchannel("A")
    W, H = a.size
    out = {}
    for name, an in anchors.items():
        if "seg" not in an:
            continue
        explicit = anchors.get(f"port_{name}")
        (x1, y1), (x2, y2) = an["seg"]
        d1 = (x1 - 0.5) ** 2 + (y1 - 0.5) ** 2
        d2 = (x2 - 0.5) ** 2 + (y2 - 0.5) ** 2
        far, near = ((x1, y1), (x2, y2)) if d1 >= d2 else ((x2, y2), (x1, y1))
        dx, dy = far[0] - near[0], far[1] - near[1]
        n = math.hypot(dx, dy) or 1.0
        ux, uy = dx / n, dy / n

        def opaque(qx, qy):
            u, v = int(qx * W), int(qy * H)
            return 0 <= u < W and 0 <= v < H and a.getpixel((u, v)) > ALPHA_ON

        tip, visible, note = list(near), False, "no drawn nozzle on the flow line"
        # walk in from the outer end, and up to 0.12 past the inner end (some segments stop short of the stub)
        steps = 160
        reach = 1 + 0.12 / n
        samples = []
        for k in range(steps + 1):
            t = reach * k / steps
            qx, qy = far[0] - dx * t, far[1] - dy * t
            samples.append((qx, qy, opaque(qx, qy)))
        # the nozzle tip is the first place the walk goes from clear to solid
        edge = next((k for k in range(1, len(samples)) if samples[k][2] and not samples[k - 1][2]), None)
        if edge is not None:
            tip, visible, note = [round(samples[edge][0], 4), round(samples[edge][1], 4)], True, ""
        elif samples[0][2]:
            # solid all the way from the outer end: how far inside the outline is that end?
            depth = 0.0
            while depth < 0.3 and opaque(far[0] + ux * (depth + 0.005), far[1] + uy * (depth + 0.005)):
                depth += 0.005
            if depth <= 0.06:
                tip, visible, note = [round(far[0] + ux * depth, 4), round(far[1] + uy * depth, 4)], True, ""
            else:
                tip = [round(far[0], 4), round(far[1], 4)]
                note = f"flow line drawn over the equipment body ({depth:.2f} inside the outline), no nozzle"
        if explicit and "pt" in explicit:   # declared by the Blender builder: the true stub end, trust it
            tip, visible, note = [round(explicit["pt"][0], 4), round(explicit["pt"][1], 4)], True, ""
        out[name] = {"pt": tip, "dir": [round(ux, 4), round(uy, 4)],
                     "axis": "h" if abs(dx) >= abs(dy) else "v", "visible": visible}
        if note:
            out[name]["note"] = note
    return out


def mirror_ports(ports: dict) -> dict:
    return {k: {**p, "pt": [round(1 - p["pt"][0], 4), p["pt"][1]], "dir": [-p["dir"][0], p["dir"][1]]} for k, p in ports.items()}


def build_all(lib: str = LIB) -> list[dict]:
    report = []
    for cat in sorted(os.listdir(lib)):
        cd = os.path.join(lib, cat)
        if not os.path.isdir(cd):
            continue
        for f in sorted(os.listdir(cd)):
            if not f.endswith(".json") or f.endswith((".meta.json", ".ports.json")):
                continue
            sid = f[:-5]
            png = os.path.join(cd, sid + ".png")
            if not os.path.exists(png):
                continue
            with open(os.path.join(cd, f)) as fh:
                anchors = json.load(fh)
            ports = ports_for(png, anchors)
            with open(os.path.join(cd, sid + ".ports.json"), "w") as fh:
                json.dump(ports, fh, indent=1)
            for k, p in ports.items():
                report.append({"sprite": f"{cat}/{sid}", "port": k, **p})
    return report


def contact_sheet(lib: str, out_path: str, only=None, cols=8, tile=200):
    from PIL import ImageDraw

    items = []
    for cat in sorted(os.listdir(lib)):
        cd = os.path.join(lib, cat)
        if os.path.isdir(cd):
            for f in sorted(os.listdir(cd)):
                if f.endswith(".ports.json"):
                    with open(os.path.join(cd, f)) as fh:
                        ports = json.load(fh)
                    if ports and (only is None or f[:-11] in only):
                        items.append((os.path.join(cd, f[:-11] + ".png"), f[:-11], ports))
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile, rows * (tile + 16)), (16, 26, 44))
    d = ImageDraw.Draw(sheet)
    for i, (png, sid, ports) in enumerate(items):
        ox, oy = (i % cols) * tile, (i // cols) * (tile + 16)
        with Image.open(png) as im:
            sp = im.convert("RGBA").resize((tile, tile))
        sheet.paste(sp, (ox, oy), sp)
        for p in ports.values():
            x, y = ox + p["pt"][0] * tile, oy + p["pt"][1] * tile
            col = (34, 197, 94) if p["visible"] else (239, 68, 68)
            d.line([x, y, x + p["dir"][0] * 22, y + p["dir"][1] * 22], fill=col, width=3)
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col)
        d.text((ox + 4, oy + tile), sid, fill=(200, 210, 225))
    sheet.save(out_path, quality=85)


if __name__ == "__main__":
    rep = build_all()
    hidden = [r for r in rep if not r["visible"]]
    print(f"{len(rep)} ports on {len({r['sprite'] for r in rep})} sprites; {len(hidden)} without a drawn nozzle:")
    for r in hidden:
        print(f"  {r['sprite']}.{r['port']}: {r.get('note', '')}")
    if "--sheet" in sys.argv:
        out = os.path.join(HERE, "..", "..", "docs", "ports_check.jpg")
        contact_sheet(LIB, out)
        print("sheet:", os.path.abspath(out))
