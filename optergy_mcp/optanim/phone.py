"""Phone (portrait) version of a composed display, after the zz_3d_test phone set.

compose_phone(layout, outdir) composes the desktop page first, then writes <name>_m:
  - an 860 px-wide canvas (a 430 px layout at 2x); navm.svg sets the page viewport to 860 so phones scale it natively
  - a hero area: a crop of the desktop background, with the live overlay cropped to the same box (SVG viewBox)
  - every live widget of the desktop page (values, lamps, check boxes) stacked in cards with its title as the label
"""

from __future__ import annotations

import json
import os
import re
from urllib.parse import quote

from . import composer

W, NAVH, GAP = 860, 92, 16


def compose_phone(layout: dict, outdir: str, crop: list | None = None, links: list | None = None,
                  current: str | None = None, hero_h: int = 460) -> dict:
    from PIL import Image, ImageDraw

    from .. import display

    desk = composer.compose(dict(layout), outdir)
    name, folder = layout["name"], layout.get("folder", "optergy_mcp")
    dev = layout.get("device")
    cw0, ch0 = layout["canvas"]
    cx, cy, cw = crop or [0, 0, cw0]
    ch = cw * hero_h / W                                   # crop height that fills the hero box
    if cy + ch > ch0:
        cy = max(0, ch0 - ch)
    rows = [w for w in desk["widgets"] if w["type"] in ("value", "boolean", "checkbox") or
            (w["type"] == "html" and "chart.svg" in w.get("url", ""))]
    row_h, chart_h = 64, 260
    body_h = sum(chart_h + GAP if w["type"] == "html" else row_h for w in rows)
    H = NAVH + GAP + hero_h + GAP + 70 + body_h + 40

    # background: gradient, hero crop, card with row labels
    top, bot = composer._hex(layout.get("bg_top", "#16294a")), composer._hex(layout.get("bg_bottom", "#0a1424"))
    bg = Image.new("RGB", (W, H))
    dr = ImageDraw.Draw(bg)
    for yy in range(H):
        f = yy / (H - 1)
        dr.line([(0, yy), (W, yy)], fill=tuple(round(top[k] + (bot[k] - top[k]) * f) for k in range(3)))
    with Image.open(os.path.join(outdir, desk["background"])) as im:
        hero = im.convert("RGB").crop((int(cx), int(cy), int(cx + cw), int(cy + ch))).resize((W, hero_h), Image.LANCZOS)
    hy = NAVH + GAP
    bg.paste(hero, (0, hy))
    y0 = hy + hero_h + GAP
    dr.rounded_rectangle([16, y0, W - 16, H - 24], 22, fill=(17, 28, 48), outline=(43, 63, 94), width=2)
    dr.text((40, y0 + 20), layout.get("title", name), fill=(226, 232, 240), font=composer._font(30, True))
    widgets = []
    y = y0 + 70
    for w in rows:
        if w["type"] == "html":   # live chart: full card width
            widgets.append({**w, "x": 32, "y": y, "w": W - 64, "h": chart_h})
            y += chart_h + GAP
            continue
        dr.line([(40, y + row_h - 1), (W - 40, y + row_h - 1)], fill=(30, 45, 70), width=1)
        dr.text((40, y + 18), str(w.get("title") or w.get("point")), fill=(203, 213, 225), font=composer._font(26))
        if w["type"] == "value":
            ww = 300 if w.get("write") is not None else 220
            widgets.append({**w, "x": W - 40 - ww, "y": y + 10, "w": ww, "h": 44, "size": 28, "align": "Right"})
        elif w["type"] == "boolean":
            widgets.append({**w, "x": W - 40 - 60, "y": y + 20, "w": 60, "h": 24})
        else:  # checkbox
            widgets.append({**w, "x": W - 40 - 220, "y": y + 10, "w": 220, "h": 44, "size": 26})
        y += row_h
    bg_file = f"{name}_m_bg_{desk['background'].rsplit('_', 1)[-1].split('.')[0]}.jpg"
    bg.save(os.path.join(outdir, bg_file), quality=86, optimize=True, progressive=True)

    # overlay cropped to the hero box
    xml_widgets = []
    if desk["overlay"]:
        svg = open(os.path.join(outdir, desk["overlay"]), encoding="utf-8").read()
        svg, nsub = re.subn(r'<svg ([^>]*?)width="\d+" height="\d+" viewBox="[^"]*"',
                            rf'<svg \1width="{W}" height="{hero_h}" viewBox="{cx} {cy} {cw} {ch:.1f}"', svg, count=1)
        if not nsub:
            raise composer.LayoutError("could not crop the overlay")
        an_file = desk["overlay"].replace(f"anim_{name}_", f"anim_{name}_m_")
        with open(os.path.join(outdir, an_file), "w", encoding="utf-8") as f:
            f.write(svg)
        xml_widgets.append({"type": "html", "url": f"/images/{folder}/{an_file}", "x": 0, "y": hy, "w": W, "h": hero_h,
                            "layer": 5, "title": "Animation overlay"})
    else:
        an_file = None
    links = links or [{"label": "Home", "to": f"{folder}/{name}_m"}]
    lq = ";;".join(f"{lk['label']}|{lk['to']}|{lk.get('key', lk['to'])}" for lk in links)
    xml_widgets.append({"type": "html", "url": f"/images/{folder}/navm.svg?w={W}&cur={quote(current or f'{folder}/{name}_m')}&l={quote(lq)}",
                        "x": 0, "y": 0, "w": W, "h": NAVH, "layer": 50, "title": "Navigation"})
    xml_widgets += widgets
    spec = {"name": f"{name}_m", "title": layout.get("title", name), "device": dev if dev is not None else -1,
            "background": f"{folder}\\{bg_file}", "background_colour": layout.get("bg_bottom", "#0b1220"),
            "widgets": xml_widgets}
    xml, notes = display.build(spec, layout.get("_snippets"))
    with open(os.path.join(outdir, f"{name}_m.xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    # offline preview: hero overlay uses the desktop preview overlay, cropped
    pv = open(os.path.join(outdir, f"anim_{name}.preview.svg"), encoding="utf-8").read() if an_file else ""
    if pv:
        pv = re.sub(r'<svg ([^>]*?)width="\d+" height="\d+" viewBox="[^"]*"',
                    rf'<svg \1width="{W}" height="{hero_h}" viewBox="{cx} {cy} {cw} {ch:.1f}"', pv, count=1)
    sim = desk["table"] and {}
    html = composer.preview_html(W, H, bg_file, None, xml_widgets[1:] if an_file else xml_widgets, sim or {}, dev)
    if pv:
        html = html.replace(f'<img src="{bg_file}" style="position:absolute;left:0;top:0">',
                            f'<img src="{bg_file}" style="position:absolute;left:0;top:0"><div style="position:absolute;left:0;'
                            f'top:{hy}px;width:{W}px;height:{hero_h}px">{pv}</div>')
    with open(os.path.join(outdir, "preview_m.html"), "w", encoding="utf-8") as f:
        f.write(html)
    return {"name": f"{name}_m", "background": bg_file, "overlay": an_file, "display": f"{name}_m.xml",
            "size": [W, H], "rows": len(rows), "notes": notes, "desktop": {k: v for k, v in desk.items() if k not in ("table", "widgets")}}


if __name__ == "__main__":
    import sys

    lay = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.getcwd(), "out", lay["name"])
    crop = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    print(compose_phone(lay, out, crop))
