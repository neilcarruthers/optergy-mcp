# optanim — 3D sprites and live animation overlays for Optergy displays

Neil Carruthers' optergy-library, packaged for optergy-mcp. A layout places 3D-rendered equipment on a canvas,
draws piping, panels and text into the background, and binds animation anchors to live BACnet points. The
result is three files for the Proton: a background image, a read-only SVG overlay that animates from live
values, and the display XML that stacks them with live values, lamps and controls.

Use it through the MCP tool `compose_animated_display`, or directly:

```
python -m optergy_mcp.optanim.composer layout.json out/
```

## Layout

```json
{
  "name": "plant", "title": "Heating plant", "canvas": [1600, 900],
  "device": 864001, "folder": "site_bas", "poll_s": 3,
  "sprites": [
    {"id": "B1", "item": "boiler_condensing", "x": 120, "y": 160, "size": 420, "label": "B-1",
     "anim": {"burner": {"point": "AV-102", "pct": true}, "led": {"point": "BV-114"}}},
    {"id": "P1", "item": "pump_base", "x": 600, "y": 420, "size": 300, "label": "P-1",
     "anim": {"wheel": {"point": "BO-9", "any_of": ["BO-10"]}, "motor": {"point": "BI-9", "kind": "led"}}}
  ],
  "pipes": [
    {"points": ["B1.supply", [331, 760], [950, 760], "P1.in"], "color": "#8a3b2f",
     "flow": {"point": "BO-9", "color": "#ffb4a2"}}
  ],
  "panels": [{"x": 1290, "y": 60, "w": 290, "h": 200, "title": "Heating plant"}],
  "texts":  [{"text": "Heating plant", "x": 30, "y": 22, "size": 26, "bold": true}],
  "values": [{"point": "AI-1", "x": 1440, "y": 100, "w": 120, "title": "HWS temp"},
             {"point": "AV-101", "x": 1430, "y": 140, "w": 130, "write": 6, "step": 0.5, "title": "Reset setpoint"}],
  "widgets": [{"type": "boolean", "point": "BV-120", "x": 1440, "y": 191, "w": 30, "h": 14, "alarm": true}],
  "links":  [{"to": "site_bas/home", "x": 20, "y": 10, "w": 120, "h": 30, "title": "Home"}],
  "comms":  [{"x": 1440, "y": 24, "device": 864001}],
  "preview_values": {"864001|2|102": 65}
}
```

- **Points** are `"BV-114"` or `[5, 114]`. `device` on the layout applies to everything that does not name its own.
- **Anchors** come from each sprite's JSON: `disc` (spins in the sprite's perspective), `seg` (flow), `pt` (glow, led, smoke, vapor, level by name). `list_sprites` shows them.
- **Anim options:** `kind`, `pct` (speed or intensity follows a 0–100 % value), `inv` (invert a binary), `thr`, `sec`, `max`, `alarm` (red LED), `color`, `any_of` (follow the highest of several points, e.g. a condensing-unit fan on either compressor relay).
- **Pipes** accept free points and sprite connections (`"<sprite id>.<anchor>"`). A connection snaps to the visible nozzle tip, found from the sprite's alpha mask. Pipes route orthogonally, leave and enter nozzles straight along their axis, and are drawn behind the equipment. A `flow` makes the pipe animate from a point.
- **Widgets** are any `optergy_mcp.display` widget (value, boolean, checkbox, label, html, snippet ...).

## What it writes

| File | Goes to | Notes |
|---|---|---|
| `<name>_bg_<hash>.jpg` | Images/`<folder>` | gradient, pipes, sprites, panels, text; drawn at 2x and downsampled |
| `anim_<name>_<hash>.svg` | Images/`<folder>` | read-only overlay; polls `/compiler/XMLRequestListener.html` |
| `<name>.xml` | Displays/`<folder>` | Proton 3.0.4 element set; overlay on layer 5 |
| `preview.html` | — | offline page with simulated values (not the Proton's renderer) |

File names carry a short content hash because the Proton silently refuses to replace an existing image with the same name. A changed layout gets new names, and the XML points at them.

## Changes from the original library

- **Glows on binary points.** The original drove every glow in proportion (value / 100), so a burner bound to a BV glowed at 1 %, which looks off. Binary objects now drive glows on/off automatically.
- **Per-point staleness.** The original darkened all animations only when every point stopped answering. Now each animation goes dark (grey LED) when its own point has not answered for 15 s, so a single failed point no longer shows a stale "running" state.
- **Background tabs.** Polling pauses while the browser tab is hidden and resumes at once when it is shown. This cuts load on the head-end from screens left open.
- **Reduced motion.** Animations stop for operators whose system asks for reduced motion.
- **New options:** `any_of` (previously only in the CPIC scene code), `inv`, and a configurable `poll_s`.
- **Pipes, panels and text** are baked into the background, with nozzle snapping and orthogonal routing; flow follows bends.
- **No ImageMagick.** The background is built with Pillow, so it runs on Windows without extra installs. It is JPG by default (smaller than PNG; the background has no transparency).
- **Display XML** is built by `optergy_mcp.display`, so composed pages and hand-built pages share one tested emitter. Writable values get the Proton override spinner and button, and unmapped mirror points draw grey with "(mirror - unmapped)".
- **QA** on every compose: off-canvas items, overlapping controls, writable boxes under 125 px (too narrow for the override spinner), and backgrounds over ~600 KB.
- **Errors** are raised as `LayoutError` with the list of valid names, instead of exiting.
- **Helpers** are site-neutral: `link.svg?to=<folder>/<display>` and `comms.svg?d=<device>&o=&i=&n=`.

## Sprites

`sprites/<category>/<item>.png` (512 px, transparent) plus `<item>.json` (anchors in 0–1 sprite coordinates). Included: `air/ahu` (with heating coil), `air/ahu_no_heat`, `air/split_outdoor`, `plant/boiler_condensing`, `plant/pump_base`, `plant/air_separator`, `plant/expansion_tank`. Add more by dropping PNG + JSON pairs in a `sprites/` folder inside one of the config's `asset_dirs`.
