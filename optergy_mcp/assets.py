"""Graphics assets: a built-in set of original animated GIFs, plus any asset folders
the user points at (for example a purchased 3D equipment kit, which stays on their
machine and is never committed - asset_dirs in config.yaml).

Optergy displays animate with GIF images (Optergy's own sample packages ship GIF sets),
so every animation here is a GIF; static states are PNG.

    python -m optergy_mcp.assets build      # (re)draw assets/builtin
"""

from __future__ import annotations

import math
import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

IMG_EXT = {".png", ".gif", ".jpg", ".jpeg", ".svg"}
SS = 4  # supersampling factor for smooth edges

STEEL = (120, 132, 145)
DARK = (52, 60, 70)
LIGHT = (200, 208, 216)
GREEN = (46, 160, 90)
GREY = (150, 150, 150)
RED = (205, 60, 50)
BLUE = (50, 120, 200)
ORANGE = (240, 140, 40)
YELLOW = (255, 210, 60)


def _canvas(size):
    return Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))


def _down(img, size):
    return img.resize((size, size), Image.LANCZOS)


def _save_gif(frames, path: Path, ms=80):
    """GIF has 1-bit transparency and one palette: matte soft edges onto white, build one
    palette from all frames, and reserve index 255 for transparent pixels."""
    mattes = []
    for f in frames:
        bg = Image.new("RGBA", f.size, (255, 255, 255, 255))
        bg.alpha_composite(f)
        mattes.append(bg.convert("RGB"))
    strip = Image.new("RGB", (frames[0].width * len(frames), frames[0].height))
    for i, m in enumerate(mattes):
        strip.paste(m, (i * frames[0].width, 0))
    pal_img = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    palette = (pal_img.getpalette()[:765] + [0, 0, 0] * 85)[:765] + [255, 0, 255]
    pal_img.putpalette(palette)
    out = []
    for f, m in zip(frames, mattes):
        q = m.quantize(palette=pal_img, dither=Image.Dither.NONE)
        alpha = f.getchannel("A").point(lambda a: 255 if a < 128 else 0).convert("1")
        q.paste(255, mask=alpha)
        q.putpalette(palette)
        out.append(q)
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, disposal=2,
                transparency=255, optimize=False)


def fan(size=96, running=True, n=12):
    frames = []
    for k in range(n if running else 1):
        im = _canvas(size)
        d = ImageDraw.Draw(im)
        c = size * SS / 2
        r = c * 0.92
        d.ellipse([c - r, c - r, c + r, c + r], fill=DARK)
        d.ellipse([c - r * 0.86, c - r * 0.86, c + r * 0.86, c + r * 0.86], fill=LIGHT)
        a0 = (k / n) * (2 * math.pi / 3)
        col = GREEN if running else GREY
        for b in range(3):
            a = a0 + b * 2 * math.pi / 3
            pts = []
            for t in [i / 10 for i in range(11)]:
                ang = a + t * 0.9
                rr = r * (0.18 + 0.64 * t)
                pts.append((c + rr * math.cos(ang), c + rr * math.sin(ang)))
            for t in [i / 10 for i in range(10, -1, -1)]:
                ang = a + t * 0.9 + 0.55 * (1 - t * 0.6)
                rr = r * (0.18 + 0.64 * t)
                pts.append((c + rr * math.cos(ang), c + rr * math.sin(ang)))
            d.polygon(pts, fill=col, outline=DARK)
        d.ellipse([c - r * 0.2, c - r * 0.2, c + r * 0.2, c + r * 0.2], fill=DARK)
        frames.append(_down(im, size))
    return frames


def pump(size=96, running=True, n=12):
    frames = []
    for k in range(n if running else 1):
        im = _canvas(size)
        d = ImageDraw.Draw(im)
        s = size * SS
        c = s / 2
        r = s * 0.34
        d.rectangle([0, c - s * 0.09, s * 0.25, c + s * 0.09], fill=STEEL, outline=DARK, width=SS * 2)   # inlet
        d.rectangle([c - s * 0.09, 0, c + s * 0.09, s * 0.25], fill=STEEL, outline=DARK, width=SS * 2)   # discharge
        d.ellipse([c - r, c - r, c + r, c + r], fill=STEEL, outline=DARK, width=SS * 3)
        col = BLUE if running else GREY
        ri = r * 0.78
        d.ellipse([c - ri, c - ri, c + ri, c + ri], fill=LIGHT)
        a0 = (k / n) * (2 * math.pi / 6)
        for b in range(6):
            a = a0 + b * math.pi / 3
            d.line([(c + ri * 0.2 * math.cos(a), c + ri * 0.2 * math.sin(a)),
                    (c + ri * 0.95 * math.cos(a + 0.4), c + ri * 0.95 * math.sin(a + 0.4))], fill=col, width=SS * 4)
        d.ellipse([c - r * 0.16, c - r * 0.16, c + r * 0.16, c + r * 0.16], fill=DARK)
        d.rectangle([c - s * 0.3, s * 0.86, c + s * 0.3, s * 0.94], fill=DARK)  # base
        frames.append(_down(im, size))
    return frames


def flame(size=96, firing=True, n=8):
    frames = []
    for k in range(n if firing else 1):
        im = _canvas(size)
        d = ImageDraw.Draw(im)
        s = size * SS
        d.rectangle([s * 0.15, s * 0.82, s * 0.85, s * 0.92], fill=DARK)  # burner
        if firing:
            for layer, (col, scale) in enumerate([(RED, 1.0), (ORANGE, 0.72), (YELLOW, 0.42)]):
                pts = []
                for i in range(21):
                    t = i / 20
                    x = s * (0.5 + (t - 0.5) * 0.62 * scale)
                    wob = math.sin(t * math.pi * 3 + k * 0.8 + layer) * s * 0.05 * scale
                    h = math.sin(t * math.pi) ** 0.7 * s * 0.66 * scale
                    pts.append((x, s * 0.82 - h + wob * 0.6))
                pts += [(s * (0.5 + 0.31 * scale), s * 0.82), (s * (0.5 - 0.31 * scale), s * 0.82)]
                d.polygon(pts, fill=col)
        else:
            for i in range(5):
                x = s * (0.25 + i * 0.125)
                d.ellipse([x - SS * 3, s * 0.79 - SS * 3, x + SS * 3, s * 0.79 + SS * 3], fill=BLUE)
        frames.append(_down(im, size))
    return frames


def flow(size=96, horizontal=True, running=True, n=8):
    frames = []
    for k in range(n if running else 1):
        im = _canvas(size)
        d = ImageDraw.Draw(im)
        s = size * SS
        w = s * 0.22
        if horizontal:
            d.rectangle([0, s / 2 - w / 2, s, s / 2 + w / 2], fill=STEEL)
        else:
            d.rectangle([s / 2 - w / 2, 0, s / 2 + w / 2, s], fill=STEEL)
        if running:
            step = s / 4
            off = (k / n) * step
            for i in range(-1, 5):
                p = i * step + off
                if horizontal:
                    d.polygon([(p, s / 2 - w * 0.28), (p + step * 0.4, s / 2), (p, s / 2 + w * 0.28)], fill=BLUE)
                else:
                    d.polygon([(s / 2 - w * 0.28, p), (s / 2, p + step * 0.4), (s / 2 + w * 0.28, p)], fill=BLUE)
        frames.append(_down(im, size))
    return frames


def damper(size=96, n=10):
    frames = []
    seq = [i / (n - 1) for i in range(n)] + [1 - i / (n - 1) for i in range(1, n - 1)]
    for t in seq:
        im = _canvas(size)
        d = ImageDraw.Draw(im)
        s = size * SS
        d.rectangle([s * 0.08, s * 0.08, s * 0.92, s * 0.92], outline=DARK, width=SS * 4)
        ang = t * math.pi / 2
        for j in range(3):
            cy = s * (0.25 + j * 0.25)
            dx, dy = s * 0.36 * math.cos(ang), s * 0.36 * math.sin(ang) * 0.35
            d.line([(s / 2 - dx, cy - dy), (s / 2 + dx, cy + dy)], fill=STEEL, width=SS * 6)
            d.ellipse([s / 2 - SS * 4, cy - SS * 4, s / 2 + SS * 4, cy + SS * 4], fill=DARK)
        frames.append(_down(im, size))
    return frames


def valve(size=96, state="open"):
    im = _canvas(size)
    d = ImageDraw.Draw(im)
    s = size * SS
    col = {"open": GREEN, "closed": GREY, "modulating": ORANGE}[state]
    d.polygon([(s * 0.1, s * 0.3), (s * 0.5, s * 0.55), (s * 0.1, s * 0.8)], fill=col, outline=DARK)
    d.polygon([(s * 0.9, s * 0.3), (s * 0.5, s * 0.55), (s * 0.9, s * 0.8)], fill=col, outline=DARK)
    d.line([(s * 0.5, s * 0.55), (s * 0.5, s * 0.2)], fill=DARK, width=SS * 5)
    d.rectangle([s * 0.32, s * 0.08, s * 0.68, s * 0.22], fill=DARK)
    return _down(im, size)


def build_builtin(out: Path) -> list[str]:
    (out / "anim").mkdir(parents=True, exist_ok=True)
    (out / "static").mkdir(parents=True, exist_ok=True)
    made = []
    for name, frames, ms in [
        ("fan_running", fan(), 60), ("pump_running", pump(), 60), ("flame_firing", flame(), 90),
        ("flow_h", flow(horizontal=True), 90), ("flow_v", flow(horizontal=False), 90), ("damper_modulating", damper(), 120),
    ]:
        p = out / "anim" / f"{name}.gif"
        _save_gif(frames, p, ms)
        made.append(str(p.relative_to(out)))
    for name, img in [("fan_off", fan(running=False)[0]), ("pump_off", pump(running=False)[0]),
                      ("burner_off", flame(firing=False)[0]), ("pipe_h", flow(running=False)[0]),
                      ("pipe_v", flow(horizontal=False, running=False)[0]),
                      ("valve_open", valve(state="open")), ("valve_closed", valve(state="closed")),
                      ("valve_modulating", valve(state="modulating"))]:
        p = out / "static" / f"{name}.png"
        img.save(p)
        made.append(str(p.relative_to(out)))
    return made


def index(dirs: list[Path]) -> list[dict]:
    """Every image in every asset folder (recursive), with the pack it came from."""
    out = []
    for d in dirs:
        d = Path(d)
        if not d.is_dir():
            continue
        for f in sorted(d.rglob("*")):
            if f.suffix.lower() in IMG_EXT and "snippets" not in f.parts:
                item = {"pack": d.name, "path": str(f.relative_to(d)).replace("\\", "/"), "file": str(f),
                        "animated": False}
                if f.suffix.lower() == ".gif":
                    try:
                        with Image.open(f) as im:
                            item["animated"] = getattr(im, "n_frames", 1) > 1
                            item["size"] = im.size
                    except OSError:
                        pass
                elif f.suffix.lower() != ".svg":
                    try:
                        with Image.open(f) as im:
                            item["size"] = im.size
                    except OSError:
                        pass
                out.append(item)
    return out


def bundle(xml_by_name: dict[str, str], images: list[Path], out_zip: Path, server_folder: str = "TEMPLATE") -> Path:
    """Zip displays + images in the pack layout Optergy's own template pack uses:
    <project>/<display>.xml and images/ to copy into the server's image folder."""
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for name, xml in xml_by_name.items():
            z.writestr(f"Displays/{name}.xml", xml)
        for img in images:
            z.write(img, f"images/{server_folder}/{Path(img).name}")
        z.writestr("README.txt",
                   "UNTESTED Optergy display bundle generated by optergy-mcp.\n"
                   "1. Back up the server (Maintenance > System Backup with Display Files + Images).\n"
                   f"2. Copy images/{server_folder}/ to the server image folder so paths read {server_folder}/<file>.\n"
                   "3. Display Editor > Add (name without .xml) > paste, or copy the .xml into the Displays share and\n"
                   "   run Display Manager > Scan (leave 'remove non-existent displays' unticked).\n"
                   "4. Open /page?d=<display> and the Display Tool, and check it renders before going further.\n")
    return out_zip


def copy_assets(paths: list[Path], dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for p in paths:
        q = dest / Path(p).name
        shutil.copy2(p, q)
        out.append(q)
    return out


if __name__ == "__main__":
    import sys

    root = Path(__file__).resolve().parent.parent / "assets" / "builtin"
    if len(sys.argv) > 1 and sys.argv[1] == "build":
        for m in build_builtin(root):
            print(m)
