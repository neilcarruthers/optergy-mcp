"""Optergy live-display XML: read it, and generate it from a simple spec.

Optergy publishes no schema. What is generated here follows the structure seen in
Optergy's own display template pack:

  <page><doc>...</doc><point type="XMLText|XMLBoolean|XMLCheckBox|XMLHtml|XMLLabel|...">
     <display/><field/><specific/><permissions/></point>...</page>

Built natively: Image, Label, Live Value (XMLText, writable through the Proton override
dialog), Boolean lamp, Check Box (explicit commandPriority), HTML (animation overlays and
helpers), Button, Group Box - in the element set and order Proton 3.0.4 saves. Other tools
(Range, Spectrum Overlay, Live Trends, Dial ...) are handled by *captured snippets*: build one in the Display
Tool, save, copy its <point> element into a file under a snippets folder with
{placeholders}, and the generator reuses it. See README "Graphics".

All output is UNTESTED until imported on a real Proton/Enterprise - say so.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

OBJ = {"AI": 0, "AO": 1, "AV": 2, "BI": 3, "BO": 4, "BV": 5, "MI": 13, "MO": 14, "MV": 19}
OBJ_REV = {v: k for k, v in OBJ.items()}
LAYERS = {"image": 10, "group": 5, "label": 30, "value": 30, "button": 40, "snippet": 30}
NAME_BAD = re.compile(r"[ ?\\*'/\"<>|]")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


class DisplayError(Exception):
    pass


# ------------------------------------------------------------------ building blocks
# Element set and order follow displays saved by Proton 3.0.4 (live-verified on a bench Proton):
# <point type=...><display/><field/><specific/><permissions/></point>
def _perms(read: int = 0, write: int | None = None) -> str:
    s = f'<security level="{int(read)}" read="true" write="false"/>'
    if write is not None:
        s += f'<security level="{int(write)}" read="false" write="true"/>'
    return f"<permissions>{s}</permissions>"


def _disp(w: dict, layer: int, upd: int, highlight: bool = False) -> str:
    title = f"<title>{escape(str(w['title']))}</title>" if w.get("title") else ""
    link = w.get("link")
    hl = f"<hyperlinkOnClick>{escape(link)}</hyperlinkOnClick>" if link and link != "none" else ""
    return (f"<display><x>{int(w['x'])}</x><y>{int(w['y'])}</y><width>{int(w.get('w', 80))}</width>"
            f"<height>{int(w.get('h', 24))}</height><layer>{int(w.get('layer', layer))}</layer>{hl}"
            f"<openNewWindow>False</openNewWindow><highlightCommandable>{'True' if highlight else 'False'}</highlightCommandable>"
            f"<UnlockedPoint>True</UnlockedPoint><updateSpeed>{int(upd)}</updateSpeed>"
            f"<borderWidth>{int(w.get('border', 0))}</borderWidth><borderStyle>Solid</borderStyle>"
            f"<borderColour>{w.get('border_colour', '#000000')}</borderColour>{title}"
            "<displayOnHover>False</displayOnHover><locked>false</locked></display>")


def parse_point(ref: str) -> tuple[int, int]:
    m = re.match(r"^(AI|AO|AV|BI|BO|BV|MI|MO|MV)-(\d+)$", str(ref).upper())
    if not m:
        raise DisplayError(f"bad point {ref!r} - use AI-4, BV-12 ... (never invent numbers; TBC points are skipped)")
    return OBJ[m.group(1)], int(m.group(2))


def _field(dev: int | None = None, point: str | None = None, prop: int = 85, index: int = -1) -> str:
    if point is None:  # static tools carry a field with no object (as Proton 3.0.4 saves them)
        return "<field><device>-1</device><arrayIndex>-1</arrayIndex><property>85</property></field>"
    o, i = parse_point(point)
    return (f"<field><device>{int(dev)}</device><object>{o}</object><instance>{i}</instance>"
            f"<arrayIndex>{int(index)}</arrayIndex><property>{int(prop)}</property></field>")


def _font(w: dict, default_size: int, decoration: bool = True) -> str:
    out = (f"<fontName>{escape(w.get('font', 'Arial'))}</fontName><fontSize>{int(w.get('size', default_size))}px</fontSize>"
           f"<fontWeight>{'bold' if w.get('bold') is True else w.get('bold') or 'normal'}</fontWeight>"
           f"<fontStyle>{'italic' if w.get('italic') else 'normal'}</fontStyle>")
    return out + ("<textDecoration>normal</textDecoration>" if decoration else "")


def image(w: dict, **_) -> str:
    return ('<point type="XMLImage">' + _disp(w, LAYERS["image"], -1) + _field() +
            f"<specific><image>{escape(w['image'])}</image></specific>" + _perms(w.get("read", 0)) + "</point>")


def label(w: dict, **_) -> str:
    return ('<point type="XMLLabel">' + _disp(w, LAYERS["label"], -1) + _field() +
            f"<specific><backgroundColour>{w.get('bg', 'transparent')}</backgroundColour>"
            f"<foregroundColour>{w.get('colour', '#000000')}</foregroundColour><text>{escape(str(w['text']))}</text>"
            + _font(w, 14) +
            f"<hAlignment>{w.get('align', 'Left')}</hAlignment><vAlignment>{w.get('valign', 'Middle')}</vAlignment>"
            "</specific>" + _perms(w.get("read", 0)) + "</point>")


def value(w: dict, device: int = -1, **_) -> str:
    """Live Value. Writable when a write level is given: the Proton opens its override dialog."""
    dev = w.get("device", device)
    writable = w.get("write") is not None
    if writable and w.get("unmapped"):
        raise DisplayError(f"{w['point']}: an unmapped mirror can't be writable")
    w = _unmapped(w)
    override = "<overrideSpinner>true</overrideSpinner><overrideButton>true</overrideButton>" if writable else ""
    return ('<point type="XMLText">' + _disp(w, LAYERS["value"], w.get("update", 10), writable) +
            _field(dev, w["point"], w.get("property", 85), w.get("index", -1)) +
            f"<specific><backgroundColour>{w.get('bg', '#0f2744' if writable else 'transparent')}</backgroundColour>"
            f"<foregroundColour>{w.get('colour', '#000000')}</foregroundColour>"
            f"<text>{escape(w.get('text', '{value}'))}</text><inactiveText>{escape(w.get('inactive', 'Inactive'))}</inactiveText>"
            + _font(w, 12) +
            f"<valueFormat>{int(w.get('dec', 1))}</valueFormat><displayUnits>{w.get('units', 'none')}</displayUnits>"
            f"<hAlignment>{w.get('align', 'Left')}</hAlignment><vAlignment>{w.get('valign', 'Middle')}</vAlignment>"
            f"<scaleFactor>{w.get('scale', 1)}</scaleFactor><spinnerIncrement>{w.get('step', 1)}</spinnerIncrement>"
            + override + "</specific>" + _perms(w.get("read", 2), w.get("write")) + "</point>")


def _unmapped(w: dict) -> dict:
    """A mirror point not mapped yet (e.g. waiting on a gateway object list): draw it grey and say so on hover."""
    if not w.get("unmapped"):
        return w
    return {**w, "colour": "#64748b", "on": "#475569", "off": "#475569",
            "title": f"{w.get('title') or w.get('point')} (mirror - unmapped)"}


def boolean(w: dict, device: int = -1, **_) -> str:
    """Status lamp (Boolean tool): one colour active, one inactive. Read-only."""
    dev = w.get("device", device)
    alarm = w.get("alarm", False)
    w = _unmapped(w)
    return ('<point type="XMLBoolean">' + _disp(w, LAYERS["value"] - 10, w.get("update", 10)) +
            _field(dev, w["point"]) +
            f"<specific><activeColour>{w.get('on', '#ef4444' if alarm else '#22c55e')}</activeColour>"
            f"<inactiveColour>{w.get('off', '#475569')}</inactiveColour></specific>"
            + _perms(w.get("read", 2)) + "</point>")


def checkbox(w: dict, device: int = -1, **_) -> str:
    """Writable binary (Check Box tool) at an explicit command priority (8..16)."""
    pri = int(w.get("priority", 8))
    if not 8 <= pri <= 16:
        raise DisplayError("check box commandPriority must be 8..16")
    dev = w.get("device", device)
    return ('<point type="XMLCheckBox">' + _disp(w, LAYERS["button"], w.get("update", 10), True) +
            _field(dev, w["point"]) +
            f"<specific><backgroundColour>transparent</backgroundColour><foregroundColour>{w.get('colour', '#000000')}</foregroundColour>"
            f"<labelText>{escape(w.get('text', ''))}</labelText><labelPosition>{w.get('label_position', 'right')}</labelPosition>"
            + _font(w, 14) + "<hideOverrideDialog>False</hideOverrideDialog>"
            f"<commandPriority>{pri}</commandPriority></specific>"
            + _perms(w.get("read", 2), w.get("write", 6)) + "</point>")


def html(w: dict, **_) -> str:
    """HTML tool (iframe): animation overlays (anim_*.svg) and helpers (link.svg, comms.svg)."""
    return ('<point type="XMLHtml">' + _disp(w, w.get("layer", 5), -1) + _field() +
            f"<specific><url>{escape(w['url'])}</url><scroll>no</scroll></specific>" + _perms(w.get("read", 0)) + "</point>")


def button(w: dict, **_) -> str:
    # Only buttonText and fontSize have been seen inside <specific>; prefer a link.svg hot-spot (html) for navigation.
    return ('<point type="XMLButton">' + _disp(w, LAYERS["button"], -1) + _field() +
            f"<specific><buttonText>{escape(w['text'])}</buttonText><fontSize>{int(w.get('size', 14))}px</fontSize>"
            "</specific>" + _perms(w.get("read", 2), w.get("write")) + "</point>")


def group(w: dict, **_) -> str:
    return ('<point type="XMLGroupBox">' + _disp({**w, "border_colour": w.get("border_colour", "#FFFFFF")}, LAYERS["group"], -1)
            + _field() +
            f"<specific><backgroundColour>transparent</backgroundColour>"
            f"<boxBackgroundColour>{w.get('box_bg', 'transparent')}</boxBackgroundColour>"
            f"<foregroundColour>{w.get('colour', '#000000')}</foregroundColour><labelText>{escape(w['text'])}</labelText>"
            + _font(w, 14) + "</specific>" + _perms(w.get("read", 0)) + "</point>")


def snippet(w: dict, device: int = -1, snippets: dict[str, str] | None = None, **_) -> str:
    """A <point> captured from a Display Tool save, with {placeholders} filled from the widget."""
    name = w["snippet"]
    tpl = (snippets or {}).get(name)
    if tpl is None:
        raise DisplayError(f"no snippet named {name!r}; known: {sorted(snippets or {})}")
    vals = {"device": w.get("device", device), "x": w["x"], "y": w["y"], "w": w.get("w", 80), "h": w.get("h", 24),
            "layer": w.get("layer", LAYERS["snippet"]), "read": w.get("read", 2), "write": w.get("write", 6),
            "link": escape(w.get("link", "none")), "text": escape(str(w.get("text", ""))), **w.get("params", {})}
    if "point" in w:
        vals["object"], vals["instance"] = parse_point(w["point"])
    missing = sorted({m for m in PLACEHOLDER.findall(tpl)} - set(vals))
    if missing:
        raise DisplayError(f"snippet {name!r} needs {missing}")
    return PLACEHOLDER.sub(lambda m: str(vals[m.group(1)]), tpl)


BUILDERS = {"image": image, "label": label, "value": value, "boolean": boolean, "checkbox": checkbox, "html": html,
            "button": button, "group": group, "snippet": snippet}


def load_snippets(dirs: list[Path]) -> dict[str, str]:
    out = {}
    for d in dirs:
        sd = Path(d) / "snippets"
        if sd.is_dir():
            for f in sorted(sd.glob("*.xml")):
                out[f.stem] = f.read_text(encoding="utf-8").strip()
    return out


def build(spec: dict, snippets: dict[str, str] | None = None) -> tuple[str, list[str]]:
    """spec -> (xml text, notes). Notes list anything left for the Display Tool."""
    name = spec.get("name", "display")
    if NAME_BAD.search(name):
        raise DisplayError("display names may not contain spaces or ? \\ * ' / \" < > |")
    dev = spec.get("device", -1)
    notes, pts = [], []
    for i, w in enumerate(spec.get("widgets") or []):
        t = w.get("type")
        if t not in BUILDERS:
            raise DisplayError(f"widget {i}: type must be one of {sorted(BUILDERS)}")
        if str(w.get("point", "")).upper() == "TBC":
            notes.append(f"widget {i} ({w.get('text') or t}): point TBC - skipped")
            continue
        for k in ("x", "y"):
            if k not in w:
                raise DisplayError(f"widget {i}: needs x and y")
        pts.append(BUILDERS[t](w, device=dev, snippets=snippets))
        if t == "image" and str(w["image"]).lower().endswith(".gif") and w.get("state_point"):
            notes.append(f"{w['image']}: always animates; for state-driven animation on {w['state_point']} use "
                         "compose_animated_display (live SVG overlay)")
    bg = spec.get("background", "")
    dp = spec.get("default_permissions", {})
    xml = ("<page><doc>"
           f"<title>{escape(spec.get('title', name))}</title><appVersion>{spec.get('app_version', '3.0.4')}</appVersion>"
           f"<backgroundImage>{escape(bg)}</backgroundImage>"
           f"<backgroundImageRepeat>{spec.get('background_repeat', 'no-repeat')}</backgroundImageRepeat>"
           f"<backgroundColour>{spec.get('background_colour', '#0b1220')}</backgroundColour>"
           f"<disableScrollbars>{'true' if spec.get('disable_scrollbars') else 'false'}</disableScrollbars>"
           "<confirmLeave>false</confirmLeave>"
           f"<defaultPermissions><viewLevel>{dp.get('view', 2)}</viewLevel><writeLevelOther>{dp.get('write', 6)}</writeLevelOther>"
           f"<writeLevelAnalog>{dp.get('write', 6)}</writeLevelAnalog><writeLevelBinary>{dp.get('write', 6)}</writeLevelBinary>"
           "</defaultPermissions><gridSize>20</gridSize><gridToggle>true</gridToggle><strickSnap>true</strickSnap></doc>"
           + "".join(pts) + "</page>")
    ET.fromstring(xml)  # well-formed or raise
    return xml, notes


# ------------------------------------------------------------------ reading
def read(text: str) -> dict:
    """Display XML -> doc settings and a widget list with bindings (for audits and the point graph)."""
    root = ET.fromstring(text.split("?>", 1)[1] if text.lstrip().startswith("<?xml") else text)
    if root.tag != "page":
        raise DisplayError("not an Optergy display (root is not <page>)")
    d = root.find("doc")
    doc = {c.tag: (c.text or "") for c in (list(d) if d is not None else [])}
    widgets = []
    for p in root.findall("point"):
        w = {"type": p.get("type")}
        f = p.find("field")
        if f is not None and f.find("object") is not None:
            o = int(f.findtext("object", "-1"))
            w["binding"] = {"device": int(f.findtext("device", "-1")),
                            "point": f"{OBJ_REV.get(o, f'T{o}')}-{f.findtext('instance')}",
                            "property": int(f.findtext("property", "85")),
                            "arrayIndex": int(f.findtext("arrayIndex", "-1"))}
        d = p.find("display")
        if d is not None:
            w.update({k: d.findtext(k) for k in ("x", "y", "width", "height", "layer", "hyperlinkOnClick", "title")
                      if d.find(k) is not None})
        s = p.find("specific")
        if s is not None:
            for k in ("text", "buttonText", "labelText", "image", "url", "commandPriority", "title"):
                if s.find(k) is not None:
                    w[k] = s.findtext(k)
        w["permissions"] = [dict(e.attrib) for e in p.iter("security")]
        widgets.append(w)
    types = {}
    for w in widgets:
        types[w["type"]] = types.get(w["type"], 0) + 1
    return {"doc": doc, "widgets": widgets, "counts": types,
            "points": sorted({w["binding"]["point"] for w in widgets if "binding" in w})}
