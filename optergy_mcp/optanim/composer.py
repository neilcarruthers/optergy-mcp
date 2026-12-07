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
function hx(c){c=c.replace('#','');return [0,2,4].map(function(i){return parseInt(c.substr(i,2),16);});}
function mix(t,v){var f=cl((v-t.lo)/((t.hi-t.lo)||1),0,1),cs=t.colors||['#38bdf8','#ef4444'],n=cs.length-1,i=Math.min(n-1,Math.floor(f*n)),
 g=f*n-i,a=hx(cs[i]),b=hx(cs[i+1]);return 'rgb('+a.map(function(x,k){return Math.round(x+(b[k]-x)*g);}).join(',')+')';}
function cl(v,a,b){return Math.max(a,Math.min(b,v));}
function pr(e,sec){var a=e.getAnimations?e.getAnimations()[0]:null;if(a)a.playbackRate=1/sec;else e.style.animationDuration=sec+'s';}
var A={};            /* id -> {k:kind, key, alt[], p:{...}} */
var V={},T={};       /* 'dev|obj|inst' -> value, last reply time */
function val(a){var v=V[a.key],t=T[a.key]||0;(a.alt||[]).forEach(function(k){var w=V[k];if(w!==undefined){v=(v===undefined?w:Math.max(v,w));t=Math.max(t,T[k]||0);}});
 if(a.sub!==undefined&&v!==undefined){var sv=typeof a.sub==='number'?a.sub:V[a.sub];if(sv===undefined)return {v:undefined,fresh:false};
  v=v-sv;if(typeof a.sub!=='number')t=Math.min(t,T[a.sub]||0);}
 var gate=a.gate===undefined?1:V[a.gate];return {v:v,fresh:Date.now()-t<STALE,gate:gate};}
function dark(e,k){if(k==='halo'){e.style.opacity=0;e.classList.remove('pulse');return;}
 if(k==='zone'){e.setAttribute('fill','#64748b');e.setAttribute('fill-opacity','.18');return;}
 if(k==='badge'||k==='gauge'){var t=$(e.id+'t');if(t)t.textContent='--';var r=$(e.id+'r');if(r)r.setAttribute('fill','#334155');var f=$(e.id+'f');if(f)f.setAttribute('width',0);return;}
 if(k==='led'){e.setAttribute('fill','#64748b');e.style.filter='none';}
 else if(k==='glow'){e.style.opacity=0;}else if(k==='level'){e.setAttribute('fill-opacity','.15');}
 else{e.style.opacity=0;e.style.animationPlayState='paused';e.__k=null;}}
function ap(id){var a=A[id],e=$(id);if(!e)return;var r=val(a);if(r.v===undefined)return;if(!r.fresh){dark(e,a.k);return;}
 if(a.k==='zone'){var b=a.p.bands,c=b[b.length-1][1];if(r.gate===0){e.setAttribute('fill','#64748b');e.setAttribute('fill-opacity','.25');return;}
  for(var i=0;i<b.length;i++){if(r.v<b[i][0]){c=b[i][1];break;}}e.setAttribute('fill',c);e.setAttribute('fill-opacity',a.p.op||'.38');return;}
 if(a.k==='badge'){var key=String(Math.round(r.v)),m=a.p.map||{},cs=a.p.colors||{};$(id+'t').textContent=m[key]!==undefined?m[key]:key;
  $(id+'r').setAttribute('fill',cs[key]||'#334155');return;}
 if(a.k==='gauge'){var fr=cl(r.v/(a.p.max||100),0,1);$(id+'f').setAttribute('width',(fr*a.p.w).toFixed(1));
  $(id+'t').textContent=Math.round(r.v)+(a.p.unit===undefined?'%':a.p.unit);if(a.p.tint)$(id+'f').setAttribute('fill',mix(a.p.tint,r.v));return;}
 var p=a.p,v=r.v;if(p.inv)v=v>0.5?0:1;var on=v>(p.thr===undefined?0.5:p.thr),k=a.k;
 if(k==='spin'||k==='smoke'||k==='vapor'||k==='flow'){var sec=(p.sec||(k==='flow'?1.6:1.2))*(p.pct?(100/Math.max(v,15)):1);
  var key=on+'|'+sec.toFixed(2);if(e.__k!==key){e.__k=key;pr(e,sec);e.style.animationPlayState=on?'running':'paused';e.style.opacity=on?1:0;}}
 else if(k==='glow'){var o=p.pct===false?(on?1:0):cl(v/(p.max||100),0,1);e.style.opacity=(o*(p.amax||0.85)).toFixed(2);}
 else if(k==='led'){e.setAttribute('fill',on?(p.alarm?'#ef4444':'#22c55e'):(p.alarm?'#14532d':'#475569'));
  e.style.filter=on?'drop-shadow(0 0 4px '+(p.alarm?'#ef4444':'#22c55e')+')':'none';}
 else if(k==='level'){var h=cl(v/(p.max||100),0,1)*p.h;e.setAttribute('fill-opacity','.45');e.setAttribute('y',(p.y+p.h-h).toFixed(1));e.setAttribute('height',h.toFixed(1));}
 else if(k==='halo'){e.style.opacity=on?1:0;if(on)e.classList.add('pulse');else e.classList.remove('pulse');}
 if(p.tint){var c=mix(p.tint,r.v);if(k==='flow')e.setAttribute('stroke',c);else if(k==='led'&&on){e.setAttribute('fill',c);}
  else if(k==='level')e.setAttribute('fill',c);else if(k==='glow'){var gr=$(id+'g');if(gr){gr.children[0].setAttribute('stop-color',c);gr.children[1].setAttribute('stop-color',c);}}}}
function deps(a){var d=[a.key].concat(a.alt||[]);if(typeof a.sub==='string')d.push(a.sub);if(a.gate!==undefined)d.push(a.gate);return d;}
function rk(k){var s=k.split('|');rd(s[0],s[1],s[2],function(v){V[k]=v;T[k]=Date.now();for(var q in A){if(deps(A[q]).indexOf(k)>=0)ap(q);}});}
function poll(){if(document.hidden)return;var seen={};for(var id in A){deps(A[id]).forEach(function(k){if(seen[k])return;seen[k]=1;rk(k);});}}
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
.zone{transition:fill .8s,fill-opacity .8s}
.halo{opacity:0;transition:opacity .4s}
.halo.pulse{animation:hp 1.4s ease-in-out infinite}
@keyframes hp{0%,100%{opacity:.95}50%{opacity:.35}}
@media (prefers-reduced-motion:reduce){.spin,.flow,.smoke circle,.halo.pulse{animation:none!important}}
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


def halo_png_uri(png, size, colour="#ef4444", spread=0.035):
    """Red glow following the sprite's own outline (alpha dilated + blurred), as a data URI for the overlay."""
    import base64
    import io

    from PIL import Image, ImageFilter

    from PIL import ImageChops

    pad = int(size * 0.08)
    with Image.open(png) as im:
        src = im.convert("RGBA").getchannel("A").resize((size, size), Image.LANCZOS)
    a0 = Image.new("L", (size + 2 * pad, size + 2 * pad), 0)
    a0.paste(src, (pad, pad))                     # room for the glow outside the sprite tile
    solid = a0.point(lambda v: 255 if v > 150 else 0)   # solid body only, not the soft ground shadow
    k = max(3, int(size * spread) | 1)
    glow = solid.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(k / 2))
    ring = ImageChops.subtract(glow, solid)        # outline only: the equipment itself stays visible
    out = Image.new("RGBA", a0.size, (*_hex(colour), 0))
    out.putalpha(ring.point(lambda v: min(255, int(v * 1.1))))
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def halo(id_, png, x, y, s, p):
    pad = int(int(s) * 0.08)
    return (f'<image id="{id_}" class="halo" href="{halo_png_uri(png, int(s), p.get("color", "#ef4444"))}" '
            f'x="{x - pad:.1f}" y="{y - pad:.1f}" width="{int(s) + 2 * pad}" height="{int(s) + 2 * pad}"/>')


def badge(id_, at, W, p):
    x, y = at
    w, h = p.get("w", 64), p.get("h", 22)
    return (f'<g id="{id_}"><rect id="{id_}r" x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w}" height="{h}" rx="5" fill="#334155" '
            f'stroke="#0b1220" stroke-width="1"/><text id="{id_}t" x="{x:.1f}" y="{y + 4.5:.1f}" text-anchor="middle" '
            f'font-family="Arial" font-size="{p.get("size", 12)}" font-weight="700" fill="#f8fafc">--</text></g>')


def gauge(id_, at, W, p):
    x, y = at
    w = p.get("w", 70)
    return (f'<g id="{id_}"><rect x="{x - w / 2:.1f}" y="{y:.1f}" width="{w}" height="8" rx="4" fill="#0f172a" stroke="#334155"/>'
            f'<rect id="{id_}f" x="{x - w / 2:.1f}" y="{y:.1f}" width="0" height="8" rx="4" fill="{p.get("color", "#38bdf8")}"/>'
            f'<text id="{id_}t" x="{x:.1f}" y="{y - 4:.1f}" text-anchor="middle" font-family="Arial" font-size="12" font-weight="600" '
            f'fill="#e2e8f0">--</text></g>')


def zone_shape(id_, z, mask_uri=None, box=None):
    """A zone's fill: a polygon, or a region of a colour-coded mask (SVG mask with the zone's own PNG)."""
    if mask_uri:
        x, y, w, h = box
        return (f'<mask id="{id_}m" maskUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w}" height="{h}">'
                f'<image href="{mask_uri}" x="{x}" y="{y}" width="{w}" height="{h}"/></mask>'
                f'<rect id="{id_}" class="zone" x="{x}" y="{y}" width="{w}" height="{h}" fill="#64748b" fill-opacity=".18" mask="url(#{id_}m)"/>')
    pts = " ".join(f"{px_:.1f},{py_:.1f}" for px_, py_ in z)
    return f'<polygon id="{id_}" class="zone" points="{pts}" fill="#64748b" fill-opacity=".18" stroke="#0b1220" stroke-opacity=".35"/>'


ANIMS = {"spin": spin, "flow": flow, "glow": glow, "led": led, "smoke": smoke, "vapor": vapor, "level": level}
JSKEYS = ("thr", "pct", "sec", "max", "amax", "alarm", "h", "y", "inv", "tint", "map", "colors", "w", "unit", "bands", "op")
# zone colour by deviation from setpoint (K): [upper bound, colour] ascending; last entry catches the rest
ZONE_BANDS = [[-2, "#2563eb"], [-1, "#60a5fa"], [1, "#22c55e"], [2, "#facc15"], [1e9, "#ef4444"]]
ZONE_LEGEND = [("< -2", "#2563eb"), ("-2 to -1", "#60a5fa"), ("within 1", "#22c55e"), ("+1 to +2", "#facc15"),
               ("> +2", "#ef4444"), ("unoccupied / no data", "#64748b")]
HOA = {"map": {"1": "AUTO", "2": "HAND", "3": "OFF"}, "colors": {"1": "#166534", "2": "#b45309", "3": "#475569"}}  # parameters the runtime reads


def is_port_anchor(name):
    return name.startswith("port_")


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
                    pf = os.path.join(cd, sid + ".ports.json")
                    item["ports"] = {}
                    if os.path.exists(pf):
                        with open(pf) as fh:
                            item["ports"] = json.load(fh)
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
    return (hit["png"], hit["anchors"], hit["anims"], hit["ports"]) if with_meta else (hit["png"], hit["anchors"])


def mirror_anchors(anchors: dict) -> dict:
    """Anchors of a horizontally mirrored sprite (x -> 1 - x; disc axes mirrored, so spin follows the mirror)."""
    out = {}
    for name, an in anchors.items():
        if "pt" in an:
            out[name] = {"pt": [1 - an["pt"][0], an["pt"][1]]}
        elif "seg" in an:
            out[name] = {"seg": [[1 - a, b] for a, b in an["seg"]]}
        elif "disc" in an:
            c, u, v = an["disc"]
            out[name] = {"disc": [[1 - c[0], c[1]], [-u[0], u[1]], [-v[0], v[1]]]}
        else:
            out[name] = an
    return out


def mirror_png(png: str, cache_dir: str) -> str:
    """Horizontally mirrored copy of a sprite image (cached next to the output)."""
    from PIL import Image, ImageOps

    os.makedirs(cache_dir, exist_ok=True)
    out = os.path.join(cache_dir, os.path.basename(png)[:-4] + "_mirror.png")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(png):
        with Image.open(png) as im:
            ImageOps.mirror(im.convert("RGBA")).save(out)
    return out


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
                cur, sign = None, 0
                if len(out) >= 2:
                    cur = "h" if abs(out[-1][1] - out[-2][1]) < 0.5 else "v"
                    sign = (out[-1][0] - out[-2][0]) if cur == "h" else (out[-1][1] - out[-2][1])
                if end[0] == "h":                    # last run horizontal: normally vertical first
                    if cur == "v" and sign * (q[1] - p[1]) < 0:      # that would double back: Z-route instead
                        mx = (p[0] + q[0]) / 2
                        out += [[mx, p[1]], [mx, q[1]]]
                    else:
                        out.append([p[0], q[1]])
                else:                                # last run vertical: normally horizontal first
                    if cur == "h" and sign * (q[0] - p[0]) < 0:
                        my = (p[1] + q[1]) / 2
                        out += [[p[0], my], [q[0], my]]
                    else:
                        out.append([q[0], p[1]])
            else:                                    # keep going the way we were going, unless that means doubling back
                cur, sign = "h", 0
                if len(out) >= 2:
                    cur = "h" if abs(out[-1][1] - out[-2][1]) < 0.5 else "v"
                    sign = (out[-1][0] - out[-2][0]) if cur == "h" else (out[-1][1] - out[-2][1])
                ahead = (q[0] - p[0]) if cur == "h" else (q[1] - p[1])
                if sign and ahead * sign < 0:        # continuing would reverse along the same line: turn first
                    cur = "v" if cur == "h" else "h"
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
    fp = layout.get("floorplan")
    if fp and fp.get("image"):  # floor plan drawing, fitted into its box
        with Image.open(fp["image"]) as im:
            plan = im.convert("RGBA")
        bx, by, bw, bh = fp["_box"]
        plan = plan.resize((int(bw * ss), int(bh * ss)), Image.LANCZOS)
        if fp.get("opacity", 1) < 1:
            plan.putalpha(plan.getchannel("A").point(lambda v: int(v * fp["opacity"])))
        bg.alpha_composite(plan, (int(bx * ss), int(by * ss)))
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


# ---------------------------------------------------------------- floor plans
def _fit_box(img_path, box):
    """Fit an image into box [x, y, w, h] keeping its aspect ratio; returns the box actually used and the scale."""
    from PIL import Image

    with Image.open(img_path) as im:
        iw, ih = im.size
    x, y, w, h = box
    k = min(w / iw, h / ih)
    return [x + (w - iw * k) / 2, y + (h - ih * k) / 2, iw * k, ih * k], k


def _mask_regions(mask_path, colours, box, scale, tol=12):
    """For each '#rrggbb' in colours: (data URI of that region as a white-on-black PNG, its bbox on the canvas)."""
    import base64
    import io

    from PIL import Image

    with Image.open(mask_path) as im:
        rgb = im.convert("RGB")
    out = {}
    from PIL import ImageChops

    for c in colours:
        diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, _hex(c)))
        chans = [ch.point(lambda v: 255 if v <= tol else 0) for ch in diff.split()]
        sel = ImageChops.multiply(ImageChops.multiply(chans[0], chans[1]), chans[2])
        bb = sel.getbbox()
        if not bb:
            out[c] = None
            continue
        crop = sel.crop(bb)
        buf = io.BytesIO()
        crop.save(buf, "PNG", optimize=True)
        x0, y0 = box[0] + bb[0] * scale, box[1] + bb[1] * scale
        out[c] = ("data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(),
                  [round(x0, 1), round(y0, 1), round((bb[2] - bb[0]) * scale, 1), round((bb[3] - bb[1]) * scale, 1)])
    return out


def _bind_zone(id_, z, dev, table, sim, warnings):
    d = z.get("device", dev)
    if d is None:
        raise LayoutError(f"zone {z.get('name')}: no device")
    o, i = _ref(z["temp"], f"zone {z.get('name')} temp")
    entry = {"k": "zone", "d": d, "o": o, "i": i, "key": f"{d}|{o}|{i}",
             "p": {"bands": z.get("bands", ZONE_BANDS), "op": z.get("opacity", ".38")}}
    if "sp" in z:
        if isinstance(z["sp"], (int, float)):
            entry["sub"] = float(z["sp"])
        else:
            so, si = _ref(z["sp"], f"zone {z.get('name')} setpoint")
            entry["sub"] = f"{d}|{so}|{si}"
            sim.setdefault(entry["sub"], 22)
    else:
        warnings.append(f"zone {z.get('name')}: no setpoint - colours compare the temperature with 0")
    if "occ" in z:
        go, gi = _ref(z["occ"], f"zone {z.get('name')} occupancy")
        entry["gate"] = f"{d}|{go}|{gi}"
        sim.setdefault(entry["gate"], 1)
    sim.setdefault(entry["key"], 22.4)
    table[id_] = entry


def _zones(layout, dev, frags, table, bind_zone, warnings):
    """Floor plan zones: shapes in the overlay, live temperature values, links and a legend in the background."""
    fp = layout.get("floorplan") or {}
    zones = layout.get("zones") or []
    if not zones and not fp:
        return []
    W, H = layout["canvas"]
    box, scale = [0, 0, W, H], 1.0
    if fp.get("image"):
        box, scale = _fit_box(fp["image"], fp.get("box", [0, 0, W, H]))
        fp["_box"] = box
    masks = {}
    need = [z["mask_colour"] for z in zones if z.get("mask_colour")]
    if need:
        if not fp.get("mask"):
            raise LayoutError("zones use mask_colour but the floorplan has no 'mask' image")
        masks = _mask_regions(fp["mask"], need, box, scale)

    def to_canvas(q):  # zone coordinates are in floor-plan image pixels when a plan image is given
        return [box[0] + q[0] * scale, box[1] + q[1] * scale] if fp.get("image") and fp.get("units", "image") == "image" else q

    widgets, n0 = [], len(table)
    for k, z in enumerate(zones):
        id_ = f"z{k + 1}"
        if z.get("mask_colour"):
            hit = masks.get(z["mask_colour"])
            if not hit:
                raise LayoutError(f"zone {z.get('name')}: colour {z['mask_colour']} not found in the mask")
            uri, bbox = hit
            frags.insert(0, zone_shape(id_, None, uri, bbox))
            cx, cy = bbox[0] + bbox[2] / 2, bbox[1] + bbox[3] / 2
            hot = bbox
        else:
            if "rect" in z:
                rx, ry, rw, rh = z["rect"]
                poly = [[rx, ry], [rx + rw, ry], [rx + rw, ry + rh], [rx, ry + rh]]
            elif "polygon" in z:
                poly = z["polygon"]
            else:
                raise LayoutError(f"zone {z.get('name')}: give rect, polygon or mask_colour")
            poly = [to_canvas(q) for q in poly]
            frags.insert(0, zone_shape(id_, poly))
            xs, ys = [q[0] for q in poly], [q[1] for q in poly]
            cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
            hot = [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]
        bind_zone(id_, z)
        if z.get("name"):
            layout.setdefault("texts", []).append({"text": z["name"], "x": cx, "y": cy - 26, "anchor": "middle",
                                                   "size": z.get("label_size", 13), "bold": True,
                                                   "colour": z.get("label_colour", "#0f172a" if fp.get("image") else "#e2e8f0")})
        o, i = _ref(z["temp"], "zone")
        typ = next(t for t, val in OBJ.items() if val == o)
        widgets.append({"type": "value", "point": f"{typ}-{i}", "device": z.get("device", dev), "x": cx - 40, "y": cy - 10,
                        "w": 80, "h": 22, "size": 15, "bold": "600", "align": "Center", "dec": 1,
                        "colour": z.get("value_colour", "#0f172a" if fp.get("image") else "#f8fafc"),
                        "title": f"{z.get('name', id_)} temperature"})
        if z.get("link"):
            folder = layout.get("folder", "optergy_mcp")
            widgets.append({"type": "html", "url": f"/images/{folder}/link.svg?to={z['link']}", "x": hot[0], "y": hot[1],
                            "w": hot[2], "h": hot[3], "layer": 44, "title": f"Open {z.get('name', z['link'])}"})
    if layout.get("legend", bool(zones)):
        lx, ly = layout.get("legend_at", [W - 230, H - 30 - 22 * len(ZONE_LEGEND)])
        layout.setdefault("panels", []).append({"x": lx - 12, "y": ly - 34, "w": 230, "h": 40 + 22 * len(ZONE_LEGEND),
                                                "title": "Zone vs setpoint (K)"})
        for j, (txt, col) in enumerate(ZONE_LEGEND):
            layout["texts"].append({"text": "\u25a0", "x": lx, "y": ly + j * 22, "size": 16, "colour": col})
            layout["texts"].append({"text": txt, "x": lx + 24, "y": ly + j * 22 + 2, "size": 13, "colour": "#cbd5e1"})
    if len(table) == n0 and zones:
        warnings.append("zones defined but none bound")
    return widgets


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
    nozzle_notes = {}
    for sp in layout.get("sprites", []):
        png, anchors, default_anims, ports = load_item(sp["item"], with_meta=True)
        if sp.get("flip"):  # mirror left-right, e.g. to put a pump's connections on the other side
            from .ports import mirror_ports
            png, anchors, ports = mirror_png(png, os.path.join(outdir, "_cache")), mirror_anchors(anchors), mirror_ports(ports)
        x, y, s = sp["x"], sp["y"], sp["size"]
        sid = sp.get("id") or sp.get("label") or sp["item"]
        if sp.get("bind") is not None:  # one point drives every animation the sprite lists (e.g. pump status)
            sp = {**sp, "anim": {**{a.split(":")[1]: {"kind": a.split(":")[0], "point": sp["bind"]}
                                    for a in default_anims}, **(sp.get("anim") or {})}}
        for aname, an in anchors.items():
            cx, cy = x + s / 2, y + s / 2
            pt_ = ports.get(aname)
            if pt_:  # stored connection point (optanim/ports.py): visible nozzle tip + outward direction
                axis = (pt_["axis"], 1 if (pt_["dir"][0] if pt_["axis"] == "h" else pt_["dir"][1]) > 0 else -1)
                nozzles[f"{sid}.{aname}"] = ([x + pt_["pt"][0] * s, y + pt_["pt"][1] * s], axis)
                if not pt_.get("visible", True):
                    nozzle_notes[f"{sid}.{aname}"] = pt_.get("note", "no drawn nozzle")
            elif "seg" in an:  # connection = the visible nozzle tip: walk in along the seg until the sprite is opaque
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

        # sprite-level states: alarm halo, status badge (hand/off/auto), position gauge
        if sp.get("alarm"):
            n += 1
            id_ = f"a{n}"
            spec = sp["alarm"] if isinstance(sp["alarm"], dict) else {"point": sp["alarm"]}
            spec = dict(spec)
            p = bind(id_, "halo", spec.pop("point"), spec, f"{sp['item']} alarm")
            frags.insert(0, halo(id_, png, x, y, s, p))
        for key, kind, builder, default_at in (("hoa", "badge", badge, (0.82, 0.12)), ("badge", "badge", badge, (0.82, 0.12)),
                                                ("position", "gauge", gauge, (0.5, 0.97))):
            if not sp.get(key):
                continue
            n += 1
            id_ = f"a{n}"
            spec = sp[key] if isinstance(sp[key], dict) else {"point": sp[key]}
            spec = {**(HOA if key == "hoa" else {}), **spec}
            at = spec.pop("anchor", None)
            if at:
                if at not in anchors or "pt" not in anchors[at]:
                    raise LayoutError(f"{sp['item']}: {key} anchor {at!r} must be a pt anchor; has {sorted(anchors)}")
                pos = px(anchors[at], x, y, s)
                pos = [pos[0] + spec.pop("dx", 0), pos[1] + spec.pop("dy", -28)]
            else:
                rel = spec.pop("at", default_at)
                pos = [x + rel[0] * s, y + rel[1] * s]
            p = bind(id_, kind, spec.pop("point"), spec, f"{sp['item']} {key}")
            if kind == "gauge":
                p.setdefault("w", 70)
                table[id_]["p"]["w"] = p["w"]
            frags.append(builder(id_, pos, s, p))

    zone_widgets = _zones(layout, dev, frags, table, bind_zone=lambda id_, z: _bind_zone(id_, z, dev, table, sim, warnings),
                          warnings=warnings)

    for k, pipe in enumerate(layout.get("pipes", [])):
        if len(pipe.get("points", [])) < 2:
            raise LayoutError(f"pipe {k}: needs at least two points")
        pts, axes = [], []
        for q in pipe["points"]:
            ax = None
            if isinstance(q, str):
                if q not in nozzles:
                    raise LayoutError(f"pipe {k}: no anchor {q!r}; known: {', '.join(sorted(nozzles))}")
                if q in nozzle_notes:
                    warnings.append(f"pipe {k}: {q} - {nozzle_notes[q]}; the pipe ends on the casing")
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
    bg_seed = json.dumps({k: layout.get(k) for k in ("canvas", "bg_top", "bg_bottom", "pipes", "panels", "texts", "floorplan")},
                         sort_keys=True, default=str)
    if (layout.get("floorplan") or {}).get("image"):
        bg_seed += str(os.path.getmtime(layout["floorplan"]["image"]))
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
    widgets += zone_widgets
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
    return {"name": name, "folder": folder, "background": bg_file, "overlay": an_file if frags else None, "widgets": widgets,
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
            jc = {"Center": "center", "Right": "flex-end"}.get(w.get("align", "Left"), "flex-start")
            els.append(f'<div title="{h(str(w.get("title", "")))}" style="{box}display:flex;align-items:center;justify-content:{jc};'
                       f'font:{w.get("bold", "600")} {w.get("size", 16)}px Arial;color:{w.get("colour", "#f8fafc")};'
                       f'{"background:#0f2744;outline:1px solid #2dd4bf;" if wr else ""}padding:0 4px;box-sizing:border-box">{txt}</div>')
        elif t == "boolean":
            on = float(simv(w)) > 0.5
            col = w.get("on", "#ef4444" if w.get("alarm") else "#22c55e") if on else w.get("off", "#475569")
            if w.get("unmapped"):
                col = "#475569"
            els.append(f'<div title="{h(str(w.get("title", "")))}" style="{box}background:{col};border-radius:3px"></div>')
        elif t == "checkbox":
            fs = w.get("size", 15)
            els.append(f'<div style="{box}font:{fs}px Arial;color:#f1f5f9;display:flex;align-items:center;gap:8px">'
                       f'<span style="width:{fs - 1}px;height:{fs - 1}px;border:2px solid #cbd5e1;display:inline-block"></span>'
                       f'{h(w.get("text", ""))}</div>')
        elif t == "label":
            els.append(f'<div style="{box}font:{w.get("size", 14)}px Arial;color:{w.get("colour", "#cfe0f5")}">{h(str(w["text"]))}</div>')
        elif t == "html" and "link.svg" in w.get("url", ""):
            els.append(f'<div title="{h(w.get("title", ""))}" style="{box}border:1.5px dashed #2dd4bf55;border-radius:8px"></div>')
        elif t == "html" and "chart.svg" in w.get("url", ""):
            pts = " ".join(f"{i * ww / 23:.0f},{hh * (0.55 - 0.25 * __import__('math').sin(i / 3.5)):.0f}" for i in range(24))
            els.append(f'<svg style="{box}background:#0e1a30;border-radius:6px" viewBox="0 0 {ww} {hh}">'
                       f'<polyline points="{pts}" fill="none" stroke="#2dd4bf" stroke-width="3"/>'
                       f'<text x="{ww - 10}" y="22" text-anchor="end" fill="#94a3b8" font-family="Arial" font-size="14">live trend (preview)</text></svg>')
        elif t == "html" and "navm.svg" in w.get("url", ""):
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(w["url"]).query)
            cur = q.get("cur", [""])[0]
            tabs = "".join(f'<span style="padding:12px 18px;border-radius:12px;background:{"#2dd4bf;color:#06201c" if (p.split("|") + [""])[2] == cur or p.split("|")[1] == cur else "#13233b;color:#cbd5e1"}">{h(p.split("|")[0])}</span>'
                           for p in q.get("l", [""])[0].split(";;") if p)
            els.append(f'<div style="{box}background:#0b1626;display:flex;align-items:center;gap:8px;padding:0 14px;'
                       f'box-sizing:border-box;font:600 26px Arial">{tabs}</div>')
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
            is_link = w["type"] == "html"
            writable = w["type"] == "checkbox" or (w["type"] == "value" and w.get("write") is not None)
            boxes.append((x, y, x + ww, y + hh, w.get("point") or w.get("title"), is_link, writable))
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            A, B = boxes[a], boxes[b]
            if not (A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]):
                continue
            if A[5] != B[5] and not (A[6] or B[6]):   # a read-only value inside a click area (zone link) is intended
                continue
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
