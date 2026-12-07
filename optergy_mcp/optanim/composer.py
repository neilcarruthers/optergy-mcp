#!/usr/bin/env python3
"""Optergy animation library + layout composer (Neil Carruthers' optergy-library, MIT).

    python -m optergy_mcp.optanim.composer layout.json [outdir]

A layout places 3D-rendered equipment sprites on a canvas, draws pipes, panels and text
into the background, and binds animation anchors to live BACnet points. It writes:

    <name>_bg_<v>.jpg     background (gradient + pipes + sprites + panels + text)  -> Images/<folder>
    anim_<name>_<v>.svg   live animation overlay (read-only, polls the Proton)     -> Images/<folder>
    <name>.xml            Proton 3.0.4 display: overlay + labels/values/lamps/...  -> Displays/<folder>
    preview.html          offline preview with simulated values

<v> is a short content hash: the Proton silently refuses to replace an image that already
exists under the same name, so every changed image gets a new name and the XML points at it.

Animation kinds: spin, flow, glow, led, smoke, vapor, level. Default kind per anchor:
disc -> spin, seg -> flow, pt -> by name (led/panel/status -> led, stack -> smoke,
plume -> vapor, tank* -> level, else glow). Binary objects (BI/BO/BV) drive glows on/off,
analog objects drive them in proportion.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "sprites")
SPRITE_DIRS = [LIB]  # extra sprite libraries can be appended (each holds <category>/<item>.png + .json)
BINARY = {3, 4, 5}
OBJ = {"AI": 0, "AO": 1, "AV": 2, "BI": 3, "BO": 4, "BV": 5, "MI": 13, "MO": 14, "MV": 19}


class LayoutError(Exception):
    pass


# ---------------------------------------------------------------- runtime (shared JS)
# Reads each bound point through the Proton's own display endpoint; never writes.
# - per-point staleness: an animation whose point has not answered for STALE ms goes dark (grey LED)
# - polling pauses while the browser tab is hidden, and resumes at once when it is shown
# - any-of bindings (alt keys): the animation follows the highest of several points
# - inv: invert a binary (e.g. a normally-closed contact)
RUNTIME = r"""
var STALE=15000,POLL=__POLL__;
function rd(d,o,i,cb){var x=new XMLHttpRequest();x.open('POST','/compiler/XMLRequestListener.html');
x.setRequestHeader('Content-Type','application/x-www-form-urlencoded');x.timeout=8000;x.ontimeout=x.onerror=function(){};
x.onload=function(){try{var j=JSON.parse(x.responseText);if(j.response==='success'&&j.point){var v=j.point.value;
if(v===undefined||v===null||v==='')v=j.point.text;var s=String(v).toLowerCase();var n=parseFloat(s);
if(isNaN(n))n=(s==='active'||s==='on'||s==='true')?1:0;cb(n);}}catch(e){}};
x.send('doipar='+d+'|'+o+'|'+i+'|85|-1&o=false&useText=false&isWeatherAI=false');}
function $(i){return document.getElementById(i);}
function cl(v,a,b){return Math.max(a,Math.min(b,v));}
function pr(e,sec){var a=e.getAnimations?e.getAnimations()[0]:null;if(a)a.playbackRate=1/sec;else e.style.animationDuration=sec+'s';}
var A={};            /* id -> {k:kind, key, alt[], p:{...}} */
var V={},T={};       /* 'dev|obj|inst' -> value, last reply time */
function val(a){var v=V[a.key],t=T[a.key]||0;(a.alt||[]).forEach(function(k){var w=V[k];if(w!==undefined){v=(v===undefined?w:Math.max(v,w));t=Math.max(t,T[k]||0);}});
 return {v:v,fresh:Date.now()-t<STALE};}
function dark(e,k){if(k==='led'){e.setAttribute('fill','#64748b');e.style.filter='none';}
 else if(k==='glow'){e.style.opacity=0;}else if(k==='level'){e.setAttribute('fill-opacity','.15');}
 else{e.style.opacity=0;e.style.animationPlayState='paused';e.__k=null;}}
function ap(id){var a=A[id],e=$(id);if(!e)return;var r=val(a);if(r.v===undefined)return;if(!r.fresh){dark(e,a.k);return;}
 var p=a.p,v=r.v;if(p.inv)v=v>0.5?0:1;var on=v>(p.thr===undefined?0.5:p.thr),k=a.k;
 if(k==='spin'||k==='smoke'||k==='vapor'||k==='flow'){var sec=(p.sec||(k==='flow'?1.6:1.2))*(p.pct?(100/Math.max(v,15)):1);
  var key=on+'|'+sec.toFixed(2);if(e.__k!==key){e.__k=key;pr(e,sec);e.style.animationPlayState=on?'running':'paused';e.style.opacity=on?1:0;}}
 else if(k==='glow'){var o=p.pct===false?(on?1:0):cl(v/(p.max||100),0,1);e.style.opacity=(o*(p.amax||0.85)).toFixed(2);}
 else if(k==='led'){e.setAttribute('fill',on?(p.alarm?'#ef4444':'#22c55e'):(p.alarm?'#14532d':'#475569'));
  e.style.filter=on?'drop-shadow(0 0 4px '+(p.alarm?'#ef4444':'#22c55e')+')':'none';}
 else if(k==='level'){var h=cl(v/(p.max||100),0,1)*p.h;e.setAttribute('fill-opacity','.45');e.setAttribute('y',(p.y+p.h-h).toFixed(1));e.setAttribute('height',h.toFixed(1));}}
function rk(k){var s=k.split('|');rd(s[0],s[1],s[2],function(v){V[k]=v;T[k]=Date.now();for(var q in A){var b=A[q];if(b.key===k||(b.alt&&b.alt.indexOf(k)>=0))ap(q);}});}
function poll(){if(document.hidden)return;var seen={};for(var id in A){var a=A[id];[a.key].concat(a.alt||[]).forEach(function(k){if(seen[k])return;seen[k]=1;rk(k);});}}
document.addEventListener('visibilitychange',function(){if(!document.hidden)poll();});
setInterval(function(){for(var id in A)ap(id);},5000);
"""

CSS = """svg{pointer-events:none}
.spin{animation:sp 1s linear infinite;animation-play-state:paused;opacity:0;transition:opacity .4s}
@keyframes sp{to{transform:rotate(360deg)}}
.flow{animation:fl 1s linear infinite;animation-play-state:paused;opacity:0;transition:opacity .6s;fill:none;stroke-linecap:round;stroke-linejoin:round}
@keyframes fl{to{stroke-dashoffset:-48}}
.glow{transition:opacity .8s;mix-blend-mode:screen}
.smoke circle{animation:sm 3s ease-out infinite;transform-box:fill-box;transform-origin:center}
.smoke{opacity:0;transition:opacity .8s}
.smoke circle:nth-child(2){animation-delay:-1s}.smoke circle:nth-child(3){animation-delay:-2s}
@keyframes sm{0%{transform:translate(0,0) scale(.5);opacity:.7}100%{transform:translate(var(--dx,6px),var(--dy,-70px)) scale(2.4);opacity:0}}
.led{transition:fill .4s}
@media (prefers-reduced-motion:reduce){.spin,.flow,.smoke circle{animation:none!important}}
"""


# ---------------------------------------------------------------- fragment builders (one per kind)
def spin(id_, an, W, p):
    """an: disc anchor mapped to canvas px: (c, u, v). Blades drawn in unit-circle space, then affine-mapped,
    so the rotation follows the equipment's perspective exactly."""
    c, u, v = an
    n = p.get("blades", 5)
    blades = "".join(f'<path d="M0 0 L.12 -.08 L.95 -.12 L.98 .06 L.16 .1Z" transform="rotate({i * 360 / n:.1f})"/>' for i in range(n))
    m = f"matrix({u[0]:.2f} {u[1]:.2f} {v[0]:.2f} {v[1]:.2f} {c[0]:.2f} {c[1]:.2f})"
    return (f'<g transform="{m}"><g id="{id_}" class="spin" style="transform-origin:0 0;transform-box:view-box" '
            f'fill="{p.get("color", "#cfe6ff")}" fill-opacity="{p.get("alpha", 0.55)}" stroke="#0b1220" stroke-width=".02">{blades}</g></g>')


def flow(id_, an, W, p):
    """an: a segment [[x1,y1],[x2,y2]] or a polyline [[x,y], ...] (pipe runs with bends)."""
    pts = an
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    col = p.get("color", "#cfe6ff")
    return (f'<path id="{id_}" class="flow" d="{d}" stroke="{col}" stroke-width="{p.get("w", 5)}" '
            f'stroke-dasharray="16 32" opacity=".0"/>')


def glow(id_, an, W, p):
    x, y = an
    r = p.get("r", 0.06) * W
    gid = id_ + "g"
    return (f'<defs><radialGradient id="{gid}"><stop offset="0" stop-color="{p.get("color", "#ff7a1a")}" stop-opacity="1"/>'
            f'<stop offset="1" stop-color="{p.get("color", "#ff7a1a")}" stop-opacity="0"/></radialGradient></defs>'
            f'<ellipse id="{id_}" class="glow" cx="{x:.1f}" cy="{y:.1f}" rx="{r:.1f}" ry="{r * p.get("squash", 0.8):.1f}" fill="url(#{gid})" opacity="0"/>')


def led(id_, an, W, p):
    x, y = an
    return f'<circle id="{id_}" class="led" cx="{x:.1f}" cy="{y:.1f}" r="{p.get("r", 0.012) * W:.1f}" fill="#475569"/>'


def smoke(id_, an, W, p, col="#9aa7b8"):
    x, y = an
    r = p.get("r", 0.02) * W
    return (f'<g id="{id_}" class="smoke" style="--dy:{-p.get("rise", 0.12) * W:.0f}px;--dx:{p.get("drift", 0.01) * W:.0f}px">'
            + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{p.get("color", col)}"/>' for _ in range(3)) + "</g>")


def vapor(id_, an, W, p):
    p = dict(p)
    p.setdefault("r", 0.035)
    p.setdefault("rise", 0.16)
    p.setdefault("color", "#e8f1fb")
    return smoke(id_, an, W, p)


def level(id_, an, W, p):
    x, y = an
    w, h = p.get("w", 0.08) * W, p.get("h", 0.2) * W
    return (f'<rect id="{id_}" x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="0" rx="4" fill="{p.get("color", "#38bdf8")}" '
            f'fill-opacity=".45"/>')


ANIMS = {"spin": spin, "flow": flow, "glow": glow, "led": led, "smoke": smoke, "vapor": vapor, "level": level}
JSKEYS = ("thr", "pct", "sec", "max", "amax", "alarm", "h", "y", "inv")  # parameters the runtime reads


def default_kind(name, an):
    if "disc" in an:
        return "spin"
    if "seg" in an:
        return "flow"
    n = name.lower()
    if n.startswith("led") or n in ("panel", "status"):
        return "led"
    if n == "stack":
        return "smoke"
    if n == "plume":
        return "vapor"
    if n.startswith("tank"):
        return "level"
    return "glow"


GLOW_COLORS = {"coil_h": "#ff7a1a", "coil_c": "#4aa8ff", "evap": "#4aa8ff", "burner": "#ff6a00", "core": "#ffd24a",
               "media": "#b78a4a", "body": "#4aa8ff", "tank": "#ff7a1a"}


# ---------------------------------------------------------------- sprites
def list_items():
    out = {}
    for lib in SPRITE_DIRS:
        if not os.path.isdir(lib):
            continue
        for cat in sorted(os.listdir(lib)):
            cd = os.path.join(lib, cat)
            if not os.path.isdir(cd):
                continue
            for f in sorted(os.listdir(cd)):
                if f.endswith(".json") and not f.endswith(".meta.json") and os.path.exists(os.path.join(cd, f[:-5] + ".png")):
                    sid = f[:-5]
                    with open(os.path.join(cd, f)) as fh:
                        item = {"category": cat, "anchors": json.load(fh), "png": os.path.join(cd, sid + ".png"),
                                "title": sid.replace("_", " "), "anims": []}
                    meta = os.path.join(cd, sid + ".meta.json")
                    if os.path.exists(meta):
                        with open(meta) as fh:
                            m = json.load(fh)
                        item["title"], item["anims"] = m.get("title", item["title"]), m.get("anims", [])
                    out.setdefault(sid, item)
    return out


def load_item(item, with_meta=False):
    hit = list_items().get(item)
    if not hit:
        raise LayoutError(f"unknown sprite {item!r}; known: {', '.join(sorted(list_items()))}")
    return (hit["png"], hit["anchors"], hit["anims"]) if with_meta else (hit["png"], hit["anchors"])


def px(an, x, y, s):
    if "pt" in an:
        return [x + an["pt"][0] * s, y + an["pt"][1] * s]
    if "seg" in an:
        return [[x + a * s, y + b * s] for a, b in an["seg"]]
    c, u, v = an["disc"]
    return ([x + c[0] * s, y + c[1] * s], [u[0] * s, u[1] * s], [v[0] * s, v[1] * s])


def _ref(pt, what):
    """[objType, instance] or "AV-12" -> (objType, instance)."""
    if isinstance(pt, str):
        t, _, i = pt.upper().partition("-")
        if t not in OBJ or not i.isdigit():
            raise LayoutError(f"{what}: bad point {pt!r} (use 'BV-8' or [5, 8])")
        return OBJ[t], int(i)
    try:
        o, i = int(pt[0]), int(pt[1])
    except (TypeError, ValueError, IndexError):
        raise LayoutError(f"{what}: bad point {pt!r} (use 'BV-8' or [5, 8])") from None
    if o not in OBJ.values():
        raise LayoutError(f"{what}: object type {o} is not AI/AO/AV/BI/BO/BV/MI/MO/MV")
    return o, i


_ALPHA = {}


def _tip(png, far, near, x, y, s, steps=60):
    """First opaque sprite pixel walking from the far end of an anchor segment toward the near end."""
    from PIL import Image

    if png not in _ALPHA:
        with Image.open(png) as im:
            _ALPHA[png] = im.convert("RGBA").getchannel("A")
    a = _ALPHA[png]
    for k in range(steps + 1):
        t = k / steps
        qx, qy = far[0] + (near[0] - far[0]) * t, far[1] + (near[1] - far[1]) * t
        u, v = int((qx - x) / s * a.width), int((qy - y) / s * a.height)
        if 0 <= u < a.width and 0 <= v < a.height and a.getpixel((u, v)) > 160:
            return [qx, qy]
    return list(near)


def _orthogonal(pts, start=None, end=None, stub=28):
    """Insert elbows so every run is horizontal or vertical, like piping on a schematic.
    - a pipe leaves a nozzle straight out along its axis (stub) and enters the last nozzle straight in;
    - between points it keeps going in its current direction until it lines up, then turns;
    - the run into the final stub turns early so the pipe arrives along the nozzle's axis.
    start/end: (axis "h"|"v", outward sign +1|-1) of the nozzles, or None for free points."""
    pts = [list(p) for p in pts]
    if start:
        s0 = pts[0]
        pts.insert(1, [s0[0] + stub * start[1], s0[1]] if start[0] == "h" else [s0[0], s0[1] + stub * start[1]])
    if end:
        e = pts[-1]
        pts.insert(len(pts) - 1, [e[0] + stub * end[1], e[1]] if end[0] == "h" else [e[0], e[1] + stub * end[1]])
    out = [pts[0]]
    for idx in range(1, len(pts)):
        p, q = out[-1], pts[idx]
        if abs(p[0] - q[0]) > 0.5 and abs(p[1] - q[1]) > 0.5:
            if end and idx == len(pts) - 2:          # q is the final stub: arrive along the end axis
                out.append([q[0], p[1]] if end[0] == "v" else [p[0], q[1]])
            else:                                    # keep going the way we were going
                cur = "h"
                if len(out) >= 2:
                    cur = "h" if abs(out[-1][1] - out[-2][1]) < 0.5 else "v"
                out.append([p[0], q[1]] if cur == "v" else [q[0], p[1]])
        out.append(q)
    return [q for k, q in enumerate(out) if k == 0 or abs(q[0] - out[k - 1][0]) + abs(q[1] - out[k - 1][1]) > 0.5]


# ---------------------------------------------------------------- background
def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _font(size, bold=False):
    from PIL import ImageFont
    names = (["DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"] if bold else []) + ["DejaVuSans.ttf", "arial.ttf", "Arial.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_background(layout, placements, out_path, ss=2):
    """Gradient, pipes (behind equipment), sprites, panels, then text - drawn at ss x and downsampled for smooth edges."""
    from PIL import Image, ImageDraw

    W, H = layout["canvas"]
    t, b = _hex(layout.get("bg_top", "#16294a")), _hex(layout.get("bg_bottom", "#0a1424"))
    grad = Image.new("RGB", (1, H * ss))
    for yy in range(H * ss):
        f = yy / max(H * ss - 1, 1)
        grad.putpixel((0, yy), tuple(round(t[k] + (b[k] - t[k]) * f) for k in range(3)))
    bg = grad.resize((W * ss, H * ss)).convert("RGBA")
    d = ImageDraw.Draw(bg)
    for pipe in layout.get("pipes", []):
        pts = [(x * ss, y * ss) for x, y in pipe["points"]]
        w = int(pipe.get("width", 14) * ss)
        d.line(pts, fill=pipe.get("color", "#5b6b80"), width=w, joint="curve")
        for x, y in pts:  # round ends and joints
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=pipe.get("color", "#5b6b80"))
        hi = max(1, w // 4)
        d.line([(x, y - w * 0.18) for x, y in pts], fill=pipe.get("highlight", "#8597ad"), width=hi)
    for png, x, y, s in placements:
        with Image.open(png) as im:
            sp = im.convert("RGBA")
            k = s * ss / max(sp.size)  # fit inside s x s, up or down (as ImageMagick -resize SxS)
            sp = sp.resize((max(1, round(sp.width * k)), max(1, round(sp.height * k))), Image.LANCZOS)
            bg.alpha_composite(sp, (int(x * ss), int(y * ss)))
    for pnl in layout.get("panels", []):
        x, y, w, h = (v * ss for v in (pnl["x"], pnl["y"], pnl["w"], pnl["h"]))
        over = Image.new("RGBA", bg.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(over)
        alpha = int(255 * pnl.get("opacity", 0.92))
        od.rounded_rectangle([x, y, x + w, y + h], 8 * ss, fill=(*_hex(pnl.get("fill", "#111c30")), alpha),
                             outline=pnl.get("stroke", "#2b3f5e"), width=int(1.5 * ss))
        if pnl.get("title"):
            od.rounded_rectangle([x, y, x + w, y + 26 * ss], 8 * ss, fill=pnl.get("bar", "#1a2a44"),
                                 outline=pnl.get("stroke", "#2b3f5e"), width=int(1.5 * ss))
            od.text((x + 12 * ss, y + 5 * ss), pnl["title"], fill=pnl.get("title_colour", "#e2e8f0"), font=_font(13 * ss, True))
        bg = Image.alpha_composite(bg, over)
        d = ImageDraw.Draw(bg)
    for lab in layout.get("texts", []):
        f = _font(int(lab.get("size", 14) * ss), lab.get("bold", False))
        tx, ty = lab["x"] * ss, lab["y"] * ss
        if lab.get("anchor") == "middle":
            tx -= d.textlength(lab["text"], font=f) / 2
        d.text((tx, ty), lab["text"], fill=lab.get("colour", "#cfe0f5"), font=f)
    img = bg.resize((W, H), Image.LANCZOS).convert("RGB")
    if out_path.lower().endswith((".jpg", ".jpeg")):
        img.save(out_path, quality=int(layout.get("jpg_quality", 88)), optimize=True, progressive=True)
    else:
        img.save(out_path, optimize=True)


# ---------------------------------------------------------------- composer
def compose(layout, outdir):
    """Build background, overlay, display XML and an offline preview. Returns a report dict."""
    from .. import display  # display XML builders (Proton 3.0.4 element set)

    W, H = layout["canvas"]
    name = layout["name"]
    folder = layout.get("folder", "optergy_mcp")
    dev = layout.get("device")
    poll_s = max(2, int(layout.get("poll_s", 3)))
    os.makedirs(outdir, exist_ok=True)
    frags, table, placements, warnings, sim = [], {}, [], [], {}
    n = 0

    def bind(id_, kind, ref, spec, what):
        d = spec.pop("device", dev)
        if d is None:
            raise LayoutError(f"{what}: no device - give the layout a 'device' or the anim a 'device'")
        o, i = _ref(ref, what)
        alt = [_ref(a, what) for a in spec.pop("any_of", [])]
        p = dict(spec)
        if kind == "glow" and o in BINARY:
            p.setdefault("pct", False)  # a binary object can't drive a proportional glow (1/100 = invisible)
        if p.get("pct") and o in BINARY:
            warnings.append(f"{what}: 'pct' on a binary object - speed will not vary")
        entry = {"k": kind, "d": d, "o": o, "i": i, "key": f"{d}|{o}|{i}", "p": {k: v for k, v in p.items() if k in JSKEYS}}
        if alt:
            entry["alt"] = [f"{d}|{ao}|{ai}" for ao, ai in alt]
        table[id_] = entry
        sim.setdefault(entry["key"], 70 if o not in BINARY else 1)
        return p

    nozzles = {}  # "<sprite id>.<anchor>" -> canvas point, for pipes to snap to
    for sp in layout.get("sprites", []):
        png, anchors, default_anims = load_item(sp["item"], with_meta=True)
        x, y, s = sp["x"], sp["y"], sp["size"]
        sid = sp.get("id") or sp.get("label") or sp["item"]
        if sp.get("bind") is not None:  # one point drives every animation the sprite lists (e.g. pump status)
            sp = {**sp, "anim": {**{a.split(":")[1]: {"kind": a.split(":")[0], "point": sp["bind"]}
                                    for a in default_anims}, **(sp.get("anim") or {})}}
        for aname, an in anchors.items():
            cx, cy = x + s / 2, y + s / 2
            if "seg" in an:  # connection = the visible nozzle tip: walk in along the seg until the sprite is opaque
                a_, b_ = px(an, x, y, s)
                far = max((a_, b_), key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
                near = b_ if far is a_ else a_
                ox, oy = far[0] - near[0], far[1] - near[1]
                axis = ("h", 1 if ox > 0 else -1) if abs(ox) >= abs(oy) else ("v", 1 if oy > 0 else -1)
                nozzles[f"{sid}.{aname}"] = (_tip(png, far, near, x, y, s), axis)
            elif "pt" in an:
                nozzles[f"{sid}.{aname}"] = (px(an, x, y, s), None)
        if x < 0 or y < 0 or x + s > W or y + s > H:
            warnings.append(f"sprite {sp['item']} at ({x},{y}) size {s} runs off the {W}x{H} canvas")
        placements.append((png, x, y, s))
        if sp.get("label"):
            layout.setdefault("texts", []).append({"text": sp["label"], "x": x + s * 0.5, "y": y + s * 0.93,
                                                   "anchor": "middle", "size": 15, "bold": True})
        for aname, spec in (sp.get("anim") or {}).items():
            an = anchors.get(aname)
            if an is None:
                raise LayoutError(f"{sp['item']} has no anchor {aname!r}; has {sorted(anchors)}")
            n += 1
            id_ = f"a{n}"
            spec = dict(spec)
            kind = spec.pop("kind", None) or default_kind(aname, an)
            if kind not in ANIMS:
                raise LayoutError(f"{sp['item']}.{aname}: kind must be one of {sorted(ANIMS)}")
            if "point" not in spec:
                raise LayoutError(f"{sp['item']}.{aname}: needs a 'point'")
            p = bind(id_, kind, spec.pop("point"), spec, f"{sp['item']}.{aname}")
            if kind == "glow":
                p.setdefault("color", GLOW_COLORS.get(aname, "#ff7a1a"))
            frags.append(ANIMS[kind](id_, px(an, x, y, s), s, p))
            if kind == "level":
                table[id_]["p"].update(h=p.get("h", 0.2) * s, y=px(an, x, y, s)[1] - p.get("h", 0.2) * s / 2)

    for k, pipe in enumerate(layout.get("pipes", [])):
        if len(pipe.get("points", [])) < 2:
            raise LayoutError(f"pipe {k}: needs at least two points")
        pts, axes = [], []
        for q in pipe["points"]:
            ax = None
            if isinstance(q, str):
                if q not in nozzles:
                    raise LayoutError(f"pipe {k}: no anchor {q!r}; known: {', '.join(sorted(nozzles))}")
                q, ax = nozzles[q]
            pts.append([float(q[0]), float(q[1])])
            axes.append(ax)
        pipe["points"] = _orthogonal(pts, axes[0], axes[-1]) if pipe.get("route", "orthogonal") == "orthogonal" else pts
        if pipe.get("flow"):
            n += 1
            id_ = f"a{n}"
            spec = dict(pipe["flow"])
            p = bind(id_, "flow", spec.pop("point"), spec, f"pipe {k}")
            p.setdefault("w", max(3, pipe.get("width", 14) * 0.35))
            frags.append(flow(id_, pipe["points"], W, p))

    # versioned file names: the Proton will not replace an existing image of the same name
    svg_body = "".join(frags) + json.dumps(table, sort_keys=True)
    bg_ext = layout.get("bg_format", "jpg")
    bg_seed = json.dumps({k: layout.get(k) for k in ("canvas", "bg_top", "bg_bottom", "pipes", "panels", "texts")}, sort_keys=True)
    bg_seed += "".join(f"{os.path.basename(p)}{os.path.getsize(p)}{x}{y}{s}" for p, x, y, s in placements)
    bg_v = hashlib.sha1(bg_seed.encode()).hexdigest()[:6]
    an_v = hashlib.sha1(svg_body.encode()).hexdigest()[:6]
    bg_file = f"{name}_bg_{bg_v}.{bg_ext}"
    an_file = f"anim_{name}_{an_v}.svg"
    render_background(layout, placements, os.path.join(outdir, bg_file))

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><defs><style><![CDATA[{CSS}]]></style></defs>'
           + "".join(frags) + '<script type="text/javascript"><![CDATA[' + RUNTIME.replace("__POLL__", str(poll_s * 1000))
           + f"\nA={json.dumps(table)};poll();setInterval(poll,POLL);]]></script></svg>")
    with open(os.path.join(outdir, an_file), "w", encoding="utf-8") as f:
        f.write(svg)
    sim.update({k: v for k, v in (layout.get("preview_values") or {}).items()})
    pv = svg.replace("\nA={", "\nvar SIM=" + json.dumps(sim) + ";rd=function(d,o,i,cb){var v=SIM[d+'|'+o+'|'+i];cb(v===undefined?0:v)};A={", 1)
    with open(os.path.join(outdir, f"anim_{name}.preview.svg"), "w", encoding="utf-8") as f:
        f.write(pv)
    # display XML: overlay first, then live widgets (display.py widget specs)
    widgets = [{"type": "html", "url": f"/images/{folder}/{an_file}", "x": 0, "y": 0, "w": W, "h": H, "layer": 5,
                "title": "Animation overlay"}] if frags else []
    for v in layout.get("values", []):  # original composer shorthand: point [objType, instance]
        o, i = _ref(v["point"], "value")
        typ = next(k for k, val in OBJ.items() if val == o)
        widgets.append({"type": "value", "point": f"{typ}-{i}", "x": v["x"], "y": v["y"], "w": v.get("w", 110),
                        "h": v.get("h", 34), "title": v.get("title", ""), "size": v.get("size", 18), "bold": "600",
                        "colour": v.get("colour", "#f8fafc"), "dec": v.get("dec", 1), "units": v.get("units", "none"),
                        "device": v.get("device", dev), "write": v.get("write"), "step": v.get("step", 1)})
    for lk in layout.get("links", []):
        widgets.append({"type": "html", "url": f"/images/{folder}/link.svg?to={lk['to']}", "x": lk["x"], "y": lk["y"],
                        "w": lk["w"], "h": lk["h"], "layer": 45, "title": "Link: " + lk.get("title", lk["to"])})
    for cm in layout.get("comms", []):
        q = f"d={cm.get('device', dev)}&o={cm.get('o', 2)}&i={cm.get('i', 12)}&n={cm.get('label', 'P864')}"
        widgets.append({"type": "html", "url": f"/images/{folder}/comms.svg?{q}", "x": cm["x"], "y": cm["y"],
                        "w": cm.get("w", 150), "h": cm.get("h", 20), "layer": 40, "title": "Comms"})
    for ch in layout.get("charts", []):  # live mini trend (chart.svg); history kept per browser
        o, i = _ref(ch["point"], "chart")
        q = f"p={ch.get('device', dev)}%7C{o}%7C{i}%7C85%7C-1&u={quote(ch.get('unit', ''))}&m={int(ch.get('minutes', 120))}"
        widgets.append({"type": "html", "url": f"/images/{folder}/chart.svg?{q}", "x": ch["x"], "y": ch["y"],
                        "w": ch.get("w", 360), "h": ch.get("h", 160), "layer": 35, "title": ch.get("title", "Trend")})
    for ck in layout.get("clocks", []):
        widgets.append({"type": "html", "url": f"/images/{folder}/clock.svg?l={ck.get('locale', 'en-CA')}", "x": ck["x"],
                        "y": ck["y"], "w": ck.get("w", 320), "h": ck.get("h", 90), "layer": 35, "title": "Clock"})
    for tk in layout.get("tickers", []):
        msgs = ";;".join(f"{a}|{b}" for a, b in tk.get("messages", []))
        widgets.append({"type": "html", "url": f"/images/{folder}/ticker.svg?m={quote(msgs)}", "x": tk["x"], "y": tk["y"],
                        "w": tk.get("w", 600), "h": tk.get("h", 110), "layer": 35, "title": "Notices"})
    for w in layout.get("widgets", []):
        widgets.append({"device": dev, **w})
    spec = {"name": name, "title": layout.get("title", name), "device": dev if dev is not None else -1,
            "background": f"{folder}\\{bg_file}", "background_colour": layout.get("bg_bottom", "#0b1220"),
            "widgets": widgets}
    xml, notes = display.build(spec, layout.get("_snippets"))
    with open(os.path.join(outdir, "preview.html"), "w", encoding="utf-8") as f:
        f.write(preview_html(W, H, bg_file, pv if frags else None, widgets, sim, dev))
    with open(os.path.join(outdir, name + ".xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    warnings += notes + qa(layout, widgets, os.path.join(outdir, bg_file))
    return {"name": name, "folder": folder, "background": bg_file, "overlay": an_file if frags else None,
            "display": name + ".xml", "animations": len(table),
            "live_widgets": sum(1 for w in widgets if w.get("point")),
            "bg_kb": round(os.path.getsize(os.path.join(outdir, bg_file)) / 1024), "warnings": warnings, "table": table}


def preview_html(W, H, bg_file, overlay, widgets, sim, dev):
    """Offline approximation of the Proton page: background, animated overlay with simulated values,
    and the live widgets drawn as boxes with simulated values. Not the Proton's renderer."""
    def simv(w):
        p = str(w.get("point", ""))
        t, _, i = p.partition("-")
        key = f"{w.get('device', dev)}|{OBJ.get(t, -1)}|{i}"
        return sim.get(key, (0 if w.get("alarm") else 1) if t in ("BI", "BO", "BV") else 21.5)

    from html import escape as h
    els = []
    for w in widgets:
        x, y, ww, hh = w["x"], w["y"], w.get("w", 80), w.get("h", 24)
        box = f"position:absolute;left:{x}px;top:{y}px;width:{ww}px;height:{hh}px;"
        t = w["type"]
        if t == "value":
            v = simv(w)
            txt = f"{float(v):.{int(w.get('dec', 1))}f}" if isinstance(v, (int, float)) else h(str(v))
            wr = w.get("write") is not None
            els.append(f'<div title="{h(str(w.get("title", "")))}" style="{box}display:flex;align-items:center;'
                       f'font:{w.get("bold", "600")} {w.get("size", 16)}px Arial;color:{w.get("colour", "#f8fafc")};'
                       f'{"background:#0f2744;outline:1px solid #2dd4bf;" if wr else ""}padding-left:4px;box-sizing:border-box">{txt}</div>')
        elif t == "boolean":
            on = float(simv(w)) > 0.5
            col = w.get("on", "#ef4444" if w.get("alarm") else "#22c55e") if on else w.get("off", "#475569")
            if w.get("unmapped"):
                col = "#475569"
            els.append(f'<div title="{h(str(w.get("title", "")))}" style="{box}background:{col};border-radius:3px"></div>')
        elif t == "checkbox":
            els.append(f'<div style="{box}font:15px Arial;color:#f1f5f9;display:flex;align-items:center;gap:6px">'
                       f'<span style="width:14px;height:14px;border:2px solid #cbd5e1;display:inline-block"></span>{h(w.get("text", ""))}</div>')
        elif t == "label":
            els.append(f'<div style="{box}font:{w.get("size", 14)}px Arial;color:{w.get("colour", "#cfe0f5")}">{h(str(w["text"]))}</div>')
        elif t == "html" and "link.svg" in w.get("url", ""):
            els.append(f'<div title="{h(w.get("title", ""))}" style="{box}border:1.5px dashed #2dd4bf55;border-radius:8px"></div>')
        elif t == "html" and "comms.svg" in w.get("url", ""):
            els.append(f'<div style="{box}font:600 12px Arial;color:#cfe0f5;display:flex;gap:6px;align-items:center">'
                       '<span style="width:18px;height:12px;border-radius:3px;background:#22c55e"></span>comms OK</div>')
    ov = ""
    if overlay:  # inline, so the overlay's script runs even from a file:// preview
        ov = (f'<div style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">{overlay}</div>')
    return (f'<!doctype html><body style="margin:0;background:#000"><div style="position:relative;width:{W}px;height:{H}px">'
            f'<img src="{bg_file}" style="position:absolute;left:0;top:0">{ov}{"".join(els)}</div></body>')


def qa(layout, widgets, bg_path):
    """Checks an operator would trip over: off-canvas or overlapping controls, cramped writable boxes, heavy images."""
    W, H = layout["canvas"]
    out = []
    boxes = []
    for w in widgets:
        if w["type"] == "html" and w.get("layer") == 5:
            continue
        x, y, ww, hh = w["x"], w["y"], w.get("w", 80), w.get("h", 24)
        if x < 0 or y < 0 or x + ww > W or y + hh > H:
            out.append(f"{w['type']} {w.get('point') or w.get('title') or ''} runs off the canvas")
        if w["type"] == "value" and w.get("write") is not None and ww < 125:
            out.append(f"writable value {w['point']} is {ww} px wide; the Proton override spinner needs >= 125 px")
        if w["type"] in ("value", "checkbox", "boolean") or (w["type"] == "html" and "link.svg" in w.get("url", "")):
            boxes.append((x, y, x + ww, y + hh, w.get("point") or w.get("title")))
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            A, B = boxes[a], boxes[b]
            if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                out.append(f"controls overlap: {A[4]} and {B[4]}")
    kb = os.path.getsize(bg_path) / 1024
    if kb > 600:
        out.append(f"background is {kb:.0f} KB; keep under ~600 KB so the page loads quickly on site links")
    return out


# kept for scripts written against the original library
def display_xml(layout, folder, labels, W, H):  # pragma: no cover
    raise LayoutError("display_xml() was replaced by compose(), which builds the XML with optergy_mcp.display")


if __name__ == "__main__":
    lay = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.getcwd(), "out", lay["name"])
    rep = compose(lay, out)
    print(f"{lay['name']}: {rep['animations']} animations, bg {rep['bg_kb']} KB -> {out}")
    for w in rep["warnings"]:
        print("  warning:", w)
