"""Equipment-page layouts on top of display.py.

Turns a short description (title, equipment symbols, points grouped into panels) into a
display spec with a standard header, a nav bar and side panels - the usual
Home -> Plant -> Equipment structure. The output is a spec, so it can be adjusted
before display.build() turns it into XML.
"""

from __future__ import annotations

from . import display

PANEL_ORDER = ["Status", "Temperatures", "Setpoints", "Pumps & Fans", "Tuning"]
DEFAULT_LEVELS = {"Status": (2, None), "Temperatures": (2, None), "Setpoints": (2, 4),
                  "Pumps & Fans": (2, 6), "Tuning": (8, 8)}
SYMBOLS = {  # symbol -> (running/animated image, stopped image) in the builtin pack
    "fan": ("anim/fan_running.gif", "static/fan_off.png"),
    "pump": ("anim/pump_running.gif", "static/pump_off.png"),
    "burner": ("anim/flame_firing.gif", "static/burner_off.png"),
    "damper": ("anim/damper_modulating.gif", None),
    "valve": ("static/valve_modulating.png", "static/valve_closed.png"),
    "pipe_h": ("anim/flow_h.gif", "static/pipe_h.png"),
    "pipe_v": ("anim/flow_v.gif", "static/pipe_v.png"),
}


def equipment_page(spec: dict) -> dict:
    """spec = {
        name, title, device, image_root ("TEMPLATE"), background,
        symbols: [{symbol | image, x, y, w, h, state_point?, link?}],
        points:  [{label, point, panel, dec?, units?, write_level?}],
        nav: [{text, link}]   # default Home / Back
    }"""
    root = spec.get("image_root", "TEMPLATE").rstrip("/")
    widgets: list[dict] = []
    W = int(spec.get("width", 1600))
    widgets.append({"type": "label", "text": spec.get("title", spec["name"]), "x": 20, "y": 14, "w": 900, "h": 40,
                    "size": 28, "bold": True, "colour": spec.get("title_colour", "#1F3A4D")})
    nav = spec.get("nav") or [{"text": "Home", "link": "{MainPage}"}, {"text": "Back", "link": "{Back}"}]
    for i, n in enumerate(nav):
        widgets.append({"type": "button", "text": n["text"], "link": n["link"],
                        "x": W - 130 * (len(nav) - i) - 10, "y": 14, "w": 120, "h": 36, "size": 14})
    for s in spec.get("symbols") or []:
        img = s.get("image")
        if not img:
            run, _off = SYMBOLS[s["symbol"]]
            img = f"{root}/{run.split('/')[-1]}"
        widgets.append({"type": "image", "image": img, "x": s["x"], "y": s["y"], "w": s.get("w", 96),
                        "h": s.get("h", 96), "link": s.get("link", "none"), "state_point": s.get("state_point")})
    # panels down the right-hand side
    panels: dict[str, list[dict]] = {}
    for p in spec.get("points") or []:
        panels.setdefault(p.get("panel", "Status"), []).append(p)
    order = [k for k in PANEL_ORDER if k in panels] + [k for k in panels if k not in PANEL_ORDER]
    px, py, pw = W - 420, 80, 400
    for name in order:
        rows = panels[name]
        h = 40 + 28 * len(rows)
        widgets.append({"type": "group", "text": name, "x": px, "y": py, "w": pw, "h": h, "size": 15, "bold": True})
        read, write = DEFAULT_LEVELS.get(name, (2, None))
        for j, r in enumerate(rows):
            y = py + 32 + 28 * j
            widgets.append({"type": "label", "text": r["label"], "x": px + 14, "y": y, "w": 230, "h": 22, "size": 13})
            binary = r["point"].upper()[:2] in ("BI", "BO", "BV")
            wl = r.get("write_level", write)
            if binary and wl is None:
                widgets.append({"type": "boolean", "point": r["point"], "x": px + 322, "y": y + 5, "w": 18, "h": 12,
                                "alarm": r.get("alarm", False), "read": read, "title": r["label"]})
            elif binary:
                widgets.append({"type": "checkbox", "point": r["point"], "x": px + 250, "y": y - 3, "w": 130, "h": 28,
                                "text": r.get("on_text", "On"), "size": 13, "read": read, "write": wl,
                                "colour": "#20456B", "title": r["label"]})
            else:
                widgets.append({"type": "value", "point": r["point"], "x": px + 250, "y": y, "w": 90, "h": 22,
                                "dec": r.get("dec", 1), "size": 13, "bold": True, "align": "Right", "read": read,
                                "write": wl, "colour": "#20456B", "title": r["label"]})
            if r.get("units"):
                widgets.append({"type": "label", "text": r["units"], "x": px + 346, "y": y, "w": 46, "h": 22,
                                "size": 12, "colour": "#55606B"})
        py += h + 14
    return {"name": spec["name"], "device": spec.get("device", -1), "background": spec.get("background", ""),
            "widgets": widgets}


def build_page(spec: dict, snippets=None) -> tuple[str, list[str], dict]:
    page = equipment_page(spec)
    xml, notes = display.build(page, snippets)
    return xml, notes, page


def preview_png(xml: str, out_path, asset_dirs, size=(1600, 900), sample_values: dict | None = None):
    """Rough layout preview of a display (not Optergy's renderer): boxes, text, images, value placeholders.
    Use it to catch overlaps and clipping before importing."""
    from pathlib import Path

    from PIL import Image, ImageDraw, ImageFont

    from . import assets as _assets

    imgs = {Path(i["path"]).name: i["file"] for i in _assets.index(asset_dirs)}
    page = display.read(xml)
    canvas = Image.new("RGB", size, (236, 240, 244))
    d = ImageDraw.Draw(canvas)

    def font(px, bold=False):
        for name in (["DejaVuSans-Bold.ttf"] if bold else []) + ["DejaVuSans.ttf"]:
            try:
                return ImageFont.truetype(name, px)
            except OSError:
                continue
        return ImageFont.load_default()

    root = display.ET.fromstring(xml.split("?>", 1)[1] if xml.lstrip().startswith("<?xml") else xml)
    pts = sorted(root.findall("point"), key=lambda p: int(p.findtext("display/layer", "0")))
    overlaps = []
    for p in pts:
        t = p.get("type")
        x, y = int(p.findtext("display/x")), int(p.findtext("display/y"))
        w, h = int(p.findtext("display/width")), int(p.findtext("display/height"))
        s = p.find("specific")
        px = int((s.findtext("fontSize") or "14px").rstrip("px")) if s is not None else 14
        bold = (s.findtext("fontWeight") if s is not None else "") == "bold"
        if t == "XMLGroupBox":
            d.rectangle([x, y, x + w, y + h], outline=(160, 170, 180), width=2, fill=(250, 251, 252))
            d.text((x + 10, y + 6), s.findtext("labelText"), fill=(30, 50, 70), font=font(px, bold))
        elif t == "XMLImage":
            fn = Path(s.findtext("image")).name
            if fn in imgs:
                im = Image.open(imgs[fn]).convert("RGBA").resize((w, h))
                canvas.paste(im, (x, y), im)
            else:
                d.rectangle([x, y, x + w, y + h], outline=(200, 0, 0))
                d.text((x + 2, y + 2), f"missing {fn}", fill=(200, 0, 0), font=font(11))
        elif t == "XMLButton":
            d.rounded_rectangle([x, y, x + w, y + h], 6, fill=(31, 58, 77))
            f = font(px)
            tw = d.textlength(s.findtext("buttonText"), font=f)
            d.text((x + (w - tw) / 2, y + (h - px) / 2), s.findtext("buttonText"), fill="white", font=f)
        elif t == "XMLBoolean":
            ref = page["widgets"][list(root).index(p) - 1]["binding"]["point"]
            on = str((sample_values or {}).get(ref, "")).lower() in ("1", "on", "active", "true")
            d.rounded_rectangle([x, y, x + w, y + h], 3, fill=s.findtext("activeColour") if on else s.findtext("inactiveColour"))
        elif t == "XMLCheckBox":
            d.rectangle([x, y + (h - 16) // 2, x + 16, y + (h + 16) // 2], outline="#cbd5e1", width=2)
            d.text((x + 22, y + (h - px) / 2), s.findtext("labelText") or "", fill=s.findtext("foregroundColour") or "#000",
                   font=font(px))
        elif t == "XMLHtml":
            d.rectangle([x, y, x + w, y + h], outline=(45, 212, 191), width=1)
        elif t in ("XMLLabel", "XMLText"):
            txt = s.findtext("text")
            if t == "XMLText":
                ref = page["widgets"][list(root).index(p) - 1]["binding"]["point"]
                txt = str((sample_values or {}).get(ref, ref))
            f = font(px, bold)
            tw = d.textlength(txt, font=f)
            if tw > w:
                overlaps.append(f"text '{txt}' is {int(tw)} px wide in a {w} px box at ({x},{y})")
            tx = x + w - tw if (s.findtext("hAlignment") or "Left") == "Right" else x
            col = s.findtext("foregroundColour") or "#000000"
            d.text((tx, y), txt, fill=col if col.startswith("#") else "#000000", font=f)
    canvas.save(out_path)
    return {"preview": str(out_path), "warnings": overlaps}
