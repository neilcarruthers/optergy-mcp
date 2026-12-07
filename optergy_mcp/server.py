"""optergy-mcp: MCP server (stdio) for Optergy Proton / Enterprise / Axon, P864 and P442.

Nothing here may print to stdout: stdout is the MCP transport.
"""

from __future__ import annotations

import functools
import json
import sys
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from . import assets, bacnet, db, ddc_p864, ddc_studio, display, graphics, poller, safety, tagger
from .optanim import composer
from .aurora import AuroraClient
from .config import ConfigError, load
from .p442 import P442Client
from .p864 import TYPES, P864Client, priority_array
from .transport import OptergyError

try:
    CFG = load()
except ConfigError as exc:
    print(f"optergy-mcp: {exc}", file=sys.stderr)
    raise SystemExit(2) from None

OUT = CFG.data_dir / "out"
for _d in CFG.asset_dirs:  # extra sprite libraries: <asset_dir>/sprites/<category>/<item>.png + .json
    if (Path(_d) / "sprites").is_dir() and str(Path(_d) / "sprites") not in composer.SPRITE_DIRS:
        composer.SPRITE_DIRS.append(str(Path(_d) / "sprites"))
HELPERS = Path(composer.HERE) / "helpers"
READ = ToolAnnotations(read_only_hint=True, open_world_hint=True)
LOCAL = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)
EQUIPMENT_WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=True)

mcp = MCPServer(
    "optergy",
    instructions=(
        "Tools for Optergy building automation: Proton/Enterprise/Axon head-ends (Optergy API: users, groups, "
        "trendlog and energylog data), P864 and P442 controllers (REST APIs: config, I/O values, writes), BACnet/IP "
        "where the site LAN is reachable (priority arrays, releases, schedules), Programming Tool / Studio DDC "
        "files, and live-display graphics. Devices are named site/device (list_devices). "
        "Writes are two steps: prepare_write / prepare_release / prepare_schedule_edit return a preview and a "
        "token; show the user the preview, and call confirm only after they agree, never in the same turn. "
        "Overrides stay until released; remind the user of any still active (active_overrides). "
        "Generated DDC projects and display XML are UNTESTED on hardware until the user has imported and "
        "validated them; say so every time. Never invent point numbers."
    ),
)


def _conn():
    return db.connect(CFG.data_dir)


def tool(annotations):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            try:
                return fn(*a, **kw)
            except (OptergyError, ConfigError, ddc_p864.SpecError, display.DisplayError, composer.LayoutError) as exc:
                raise ToolError(str(exc)) from None
        return mcp.tool(annotations=annotations)(wrapper)
    return deco


def _out(name: str) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    p = (OUT / Path(name).name)
    return p


# ================================================================ inventory
@tool(READ)
def list_devices() -> dict:
    """Every configured site and device: kind, what it can be reached by (REST/API, BACnet), poll state, allowlist."""
    with closing(_conn()) as conn:
        hb = {r["device"]: dict(r) for r in conn.execute("SELECT * FROM heartbeat")}
    out = []
    for s in CFG.sites.values():
        for d in s.devices.values():
            out.append({"device": d.key, "site": s.title, "kind": d.kind, "rest": d.base_url,
                        "optergy_api": bool(d.api_read_env), "bacnet": d.bacnet_address,
                        "behind_cloudflare_access": bool(d.cf_client_id_env),
                        "last_poll": hb.get(d.key)})
        out.append({"site": s.name, "write_allowlist": sorted(s.write_allowlist)})
    return {"devices": out}


@tool(READ)
def device_info(device: str) -> dict:
    """Live identity of one device. P864: API version + device config. P442: config + DDC engine state.
    Head-end: Optergy API reachability (trendlog/energylog counts)."""
    dev = CFG.device(device)
    if dev.kind == "p864":
        c = P864Client(dev)
        return {"device": dev.key, "api_version": c.version(), "config": c.device_config()}
    if dev.kind == "p442":
        c = P442Client(dev)
        return {"device": dev.key, "config": c.config(), "ddc": c.ddc_status()}
    a = AuroraClient(dev)
    return {"device": dev.key, "kind": dev.kind, "trendlogs": len(a.trendlogs()), "energylogs": len(a.energylogs())}


# ================================================================ points
@tool(READ)
def read_points(device: str, object_type: str | None = None) -> dict:
    """Live values from a controller's REST API. P864: ai/ao/av/bi/bo/bv (one type or all).
    P442: inputs (AI, BIs read as 0/1) and AO/BO outputs; AV/BV listed in config 'values'."""
    dev = CFG.device(device)
    if dev.kind == "p864":
        c = P864Client(dev)
        types = [object_type.lower()] if object_type else list(TYPES)
        return {"device": dev.key, "objects": {t: c.objects(t) for t in types}}
    if dev.kind == "p442":
        c = P442Client(dev)
        res = {"ai": c.inputs(), "ao": c.outputs("ao"), "bo": c.outputs("bo")}
        res["values"] = [{**c.value(r.split("-")[0], int(r.split("-")[1])), "ref": r} for r in dev.raw.get("values") or []]
        return {"device": dev.key, "objects": res}
    raise ToolError("head-ends have no point API; use bacnet_read, or the poller's stored values (get_points)")


@tool(READ)
def read_point(device: str, obj: str) -> dict:
    """One object with its priority array (P864 REST, or BACnet when configured)."""
    dev = CFG.device(device)
    t, _, i = obj.upper().partition("-")
    if dev.kind == "p864" and dev.base_url:
        o = P864Client(dev).object(t, int(i))
        return {"device": dev.key, "obj": obj.upper(), "object": o, "priority_array": priority_array(o)}
    if dev.bacnet_address:
        st = safety.read_state(dev, t, int(i), "bacnet")
        return {"device": dev.key, "obj": obj.upper(), **st}
    if dev.kind == "p442" and t in ("AV", "BV"):
        return {"device": dev.key, "obj": obj.upper(), "object": P442Client(dev).value(t, int(i))}
    raise ToolError(f"no read path for {obj} on {dev.key}")


@tool(READ)
def get_points(device: str | None = None, search: str | None = None, limit: int = 200) -> dict:
    """Stored point snapshot from the poller, with tags. Filter by device and/or text in name/description."""
    q = "SELECT device,obj,name,description,units,value,text_value,updated,tags FROM points WHERE 1=1"
    args: list[Any] = []
    if device:
        q += " AND device=?"
        args.append(CFG.device(device).key)
    if search:
        q += " AND (name LIKE ? OR description LIKE ? OR obj LIKE ?)"
        args += [f"%{search}%"] * 3
    q += " ORDER BY device,obj LIMIT ?"
    args.append(int(limit))
    with closing(_conn()) as conn:
        pts = db.rows(conn.execute(q, args))
    for p in pts:
        p["tags"] = json.loads(p["tags"] or "{}")
        if p["updated"]:
            p["updated"] = datetime.fromtimestamp(p["updated"]).isoformat(timespec="seconds")
    return {"points": pts, "count": len(pts)}


@tool(LOCAL)
def poll_now() -> dict:
    """Run one poller pass now (all devices) and retag points."""
    return poller.once(CFG)


@tool(READ)
def bacnet_read(device: str, obj: str, prop: str = "present-value", index: int | None = None) -> dict:
    """Read any BACnet property (site LAN/VPN only - BACnet does not cross an HTTP tunnel)."""
    dev = CFG.device(device)
    if not dev.bacnet_address:
        raise ToolError(f"{dev.key} has no bacnet.address")
    return {"device": dev.key, "obj": obj.upper(), "property": prop,
            "value": bacnet.read(dev.bacnet_address, obj, prop, index)}


@tool(READ)
def bacnet_who_is(device: str | None = None, low: int | None = None, high: int | None = None) -> dict:
    """Who-Is, directed at a device's address or broadcast on the local network."""
    addr = CFG.device(device).bacnet_address if device else None
    return {"i_am": bacnet.who_is(addr, low, high)}


# ================================================================ head-end Optergy API
@tool(READ)
def list_trendlogs(device: str) -> dict:
    """Trendlogs on a Proton/Enterprise/Axon (Optergy API): host, instance, description, logged point."""
    return {"trendlogs": AuroraClient(CFG.device(device)).trendlogs()}


@tool(READ)
def trend_data(device: str, host: int, instance: int, hours: float = 24, start: str | None = None,
               end: str | None = None) -> dict:
    """Records of one trendlog. Give hours back from now, or start/end as 'YYYY-MM-DD HH:MM' (server local time)."""
    e = datetime.fromisoformat(end) if end else datetime.now()
    s = datetime.fromisoformat(start) if start else e - timedelta(hours=hours)
    recs = AuroraClient(CFG.device(device)).trendlog_data(host, instance, s, e)
    return {"host": host, "instance": instance, "count": len(recs), "records": recs}


@tool(READ)
def list_energylogs(device: str) -> dict:
    """Energylogs (meters) on a head-end, with utility type and parameter names."""
    return {"energylogs": AuroraClient(CFG.device(device)).energylogs()}


@tool(READ)
def energy_data(device: str, host: int, instance: int, parameter: int = 0, hours: float = 168) -> dict:
    """Energylog records (parameter 0 = Active Energy; see list_energylogs)."""
    e = datetime.now()
    recs = AuroraClient(CFG.device(device)).energylog_data(host, instance, parameter, e - timedelta(hours=hours), e)
    return {"count": len(recs), "records": recs}


@tool(READ)
def list_users(device: str) -> dict:
    """Users and groups on a head-end (Optergy API, read password). Passwords are never returned."""
    a = AuroraClient(CFG.device(device))
    return {"users": a.users(), **a.groups()}


@tool(READ)
def p442_modbus_map(device: str) -> dict:
    """The P442's Modbus register map (max 50 mappings)."""
    return {"map": P442Client(CFG.device(device)).modbus_map()}


# ================================================================ writes (two-step)
@tool(EQUIPMENT_WRITE)
def prepare_write(device: str, obj: str, value: str, priority: int = 8) -> dict:
    """Preview a write to an allowlisted AO/AV/BO/BV at priority 8..16 and get a token. Writes nothing.
    P442 AV/BV always land at 16 (the API has no priority field)."""
    with closing(_conn()) as conn:
        return safety.prepare_write(conn, CFG, CFG.device(device), obj, _coerce(value), priority)


@tool(EQUIPMENT_WRITE)
def prepare_release(device: str, obj: str, priority: int = 8) -> dict:
    """Preview releasing (writing NULL at) one priority on an allowlisted object. Writes nothing."""
    with closing(_conn()) as conn:
        return safety.prepare_release(conn, CFG, CFG.device(device), obj, priority)


@tool(READ)
def read_schedule(device: str, schedule: str) -> dict:
    """A BACnet schedule's weekly program (e.g. SCH-1). Needs bacnet.address."""
    dev = CFG.device(device)
    if not dev.bacnet_address:
        raise ToolError("Optergy's REST APIs have no schedule endpoints; configure bacnet.address")
    return bacnet.read_schedule(dev.bacnet_address, schedule)


@tool(EQUIPMENT_WRITE)
def prepare_schedule_edit(device: str, schedule: str, weekly: dict, binary: bool = True) -> dict:
    """Preview replacing some days of an allowlisted schedule. weekly = {"monday": [{"time": "07:00", "value": "on"},
    {"time": "18:00", "value": "off"}], ...}; days not given stay as they are. Writes nothing."""
    with closing(_conn()) as conn:
        return safety.prepare_schedule(conn, CFG, CFG.device(device), schedule, weekly, binary)


@tool(EQUIPMENT_WRITE)
def confirm(token: str) -> dict:
    """Carry out a prepared write, release or schedule edit. Only after the user has agreed to the preview."""
    with closing(_conn()) as conn:
        return safety.confirm(conn, CFG, token)


@tool(READ)
def active_overrides() -> dict:
    """Overrides this server has placed that have not been released."""
    with closing(_conn()) as conn:
        return {"active": safety.active(conn)}


@tool(READ)
def change_log(limit: int = 50) -> dict:
    """Recent writes, releases and schedule edits."""
    with closing(_conn()) as conn:
        return {"changes": db.rows(conn.execute("SELECT * FROM changes ORDER BY id DESC LIMIT ?", (int(limit),)))}


def _coerce(v: str):
    s = str(v).strip()
    low = s.lower()
    if low in ("on", "active", "true"):
        return "Active"
    if low in ("off", "inactive", "false"):
        return "Inactive"
    try:
        return float(s) if "." in s else int(s)
    except ValueError:
        return s


# ================================================================ DDC programming
@tool(READ)
def ddc_blocks() -> dict:
    """The DDC block catalogue: stored type names, ports in order, .ddc type ids. Only these can be generated."""
    return {"blocks": {k: {kk: vv for kk, vv in v.items() if kk != "tag"} for k, v in ddc_p864.CATALOGUE.items()},
            "not_generated": ddc_p864.NOT_IN_SAMPLES}


def _spec_from(spec: dict | str):
    if isinstance(spec, str):
        return ddc_p864.load_spec(spec)
    path = _out("_spec.json")
    path.write_text(json.dumps(spec), encoding="utf-8")
    return ddc_p864.load_spec(str(path))


@tool(LOCAL)
def ddc_validate(spec: dict) -> dict:
    """Check a DDC program spec (project + pages + blocks) without building it."""
    s = _spec_from(spec)
    errs, warns = ddc_p864.validate(s)
    return {"errors": errs, "warnings": warns, "ok": not errs}


@tool(LOCAL)
def ddc_build_p864(spec: dict, out_name: str, project_template: str | None = None) -> dict:
    """Build an importable Programming Tool (P864) project .zip from a spec. Pass project_template = path to an
    export of the target controller's project so its 864 IO configuration is kept. UNTESTED on hardware:
    import, open every page and Validate before any Publish/Send."""
    s = _spec_from(spec)
    errs, warns = ddc_p864.validate(s)
    if errs:
        return {"built": False, "errors": errs, "warnings": warns}
    out = _out(out_name if out_name.endswith(".zip") else out_name + ".zip")
    tpl = ddc_p864.load_template(project_template) if project_template else None
    ddc_p864.build_zip(s, str(out), tpl)
    return {"built": True, "path": str(out), "warnings": warns,
            "io_config": "kept from template" if tpl else "DEFAULT (input type 0 everywhere) - check 864 Configuration",
            "status": "UNTESTED-ON-HARDWARE"}


@tool(READ)
def ddc_read(path: str) -> dict:
    """Decode a DDC program: P864 project .zip -> spec; Studio/P442 .ddc -> pages and blocks. Includes a
    point cross-reference (which blocks read and write each object)."""
    p = Path(path)
    if p.suffix.lower() == ".zip":
        spec = ddc_p864.spec_to_json(ddc_p864.decode_zip(str(p)))
        flat = {"pages": [{"name": pg["name"], "blocks": [
            {"type": b.get("type"), "label": b.get("name"), "seq": b.get("seq"),
             "inputs": b.get("inputs", {}), "outputs": b.get("outputs", {})} for b in pg["blocks"]]}
            for pg in spec["pages"]]}
        return {"format": "p864-zip", "spec": spec, "points": ddc_studio.points_used(flat)}
    if p.suffix.lower() == ".ddc":
        prog = ddc_studio.read(p)
        return {"format": "studio-ddc", "program": prog, "points": ddc_studio.points_used(prog)}
    raise ToolError("expects a Programming Tool .zip or a Studio .ddc")


# ================================================================ ASHRAE Guideline 36 programs
G36 = Path(__file__).resolve().parent.parent / "g36"


@tool(LOCAL)
def g36_build(zones: int = 8, boxes: str | None = None, zone_devices: str | None = None, target: str = "proton") -> dict:
    """Generate a Guideline 36-2021 program set (multiple-zone VAV AHU, VAV boxes, hot-water plant) for one job shape:
    zones (<= 8 per AHU), boxes = comma list of rh/co per zone, zone_devices = '1:Z01,2:Z01,3:Z02', target proton (Proton-
    hosted, "864":0) or p864. Writes importable zips, POINTS.csv and a pre-deployment report. Offline-verified only:
    nothing in this library has run correctly on an Optergy engine yet; see g36/bench/LIVE_TEST_RESULTS.md."""
    import subprocess

    if target not in ("proton", "p864"):
        raise ToolError("target is proton or p864")
    shape = f"z{zones}" + (f"_{boxes.replace(',', '')}" if boxes else "") + f"_{target}"
    out = OUT / f"g36_{shape}"
    cmd = [sys.executable, str(G36 / "tools" / "build_system.py"), "--zones", str(int(zones)), "--out", str(out)]
    if boxes:
        cmd += ["--boxes", boxes]
    if zone_devices:
        cmd += ["--zone-devices", zone_devices]
    env = dict(__import__("os").environ, G36_P864="1" if target == "p864" else "0")
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=G36, timeout=600)
    if r.returncode != 0:
        raise ToolError(f"build failed: {(r.stderr or r.stdout)[-800:]}")
    sys.path.insert(0, str(G36 / "tools"))
    import deploy_check

    rep = deploy_check.check(str(out), target)
    return {"summary": r.stdout.strip().splitlines()[-1], "folder": str(out), "devices": rep["devices"],
            "findings": rep["findings"], "publish_order_first": rep["publish_order"][:5],
            "after_each_publish": rep["after_each_publish"],
            "status": "offline-verified; import one program at a time with Programming Tool > Import Project"}


@tool(READ)
def g36_conformance() -> dict:
    """Clause-by-clause conformance counts of the Guideline 36 library per area (FULL / PARTIAL / NOT-IN-PT / N/A)."""
    text = (G36 / "conformance" / "SUMMARY.md").read_text(encoding="utf-8")
    rows = []
    for line in text.splitlines():
        cells = [c.strip(" *") for c in line.strip().strip("|").split("|")]
        if len(cells) == 7 and cells[1].isdigit():
            rows.append(dict(zip(["area", "rows", "full", "partial", "not_in_pt", "n_a", "full_pct"], cells)))
    return {"areas": rows, "source": "g36/conformance/SUMMARY.md",
            "caveat": "implemented in the block graph and checked by offline reference tests and a block simulator; "
                      "not verified on an Optergy engine"}


# ================================================================ graphics
@tool(READ)
def list_assets(animated_only: bool = False) -> dict:
    """Images available for graphics: the built-in animated set plus any asset_dirs (e.g. a 3D equipment kit)."""
    items = assets.index(CFG.asset_dirs)
    if animated_only:
        items = [i for i in items if i["animated"]]
    return {"assets": items, "snippets": sorted(display.load_snippets(CFG.asset_dirs))}


@tool(LOCAL)
def build_display(spec: dict, image_root: str = "TEMPLATE") -> dict:
    """Display spec -> Optergy display XML (plus a bundle zip with the images it uses). Widget types: image,
    label, value, button, group, snippet. UNTESTED until imported on the head-end."""
    xml, notes = display.build(spec, display.load_snippets(CFG.asset_dirs))
    return _bundle(spec["name"], xml, notes, spec, image_root)


@tool(LOCAL)
def build_equipment_page(spec: dict) -> dict:
    """Equipment page from a short description: title, symbols (fan, pump, burner, valve, damper, pipe_h, pipe_v or
    any asset image), points grouped into panels (Status, Temperatures, Setpoints, Pumps & Fans, Tuning).
    Adds header, Home/Back nav and permission levels. UNTESTED until imported."""
    xml, notes, page = graphics.build_page(spec, display.load_snippets(CFG.asset_dirs))
    return _bundle(spec["name"], xml, notes, page, spec.get("image_root", "TEMPLATE"))


def _bundle(name: str, xml: str, notes: list[str], spec: dict, image_root: str) -> dict:
    xml_path = _out(f"{name}.xml")
    xml_path.write_text(xml, encoding="utf-8")
    known = {Path(i["path"]).name: Path(i["file"]) for i in assets.index(CFG.asset_dirs)}
    used, missing = [], []
    for w in spec.get("widgets") or []:
        if w.get("type") == "image":
            fn = Path(w["image"]).name
            (used if fn in known else missing).append(fn)
    imgs = [known[f] for f in dict.fromkeys(used)]
    zip_path = assets.bundle({name: xml}, imgs, _out(f"{name}.zip"), image_root)
    return {"xml": str(xml_path), "bundle": str(zip_path), "images": sorted(set(used)),
            "missing_images": sorted(set(missing)), "notes": notes, "status": "UNTESTED"}


@tool(READ)
def list_sprites(category: str | None = None) -> dict:
    """3D equipment sprites (91: air, plant, component, electrical) with titles, their default animations and
    anchors (disc = spin, seg = flow, pt = glow/led/smoke/vapor/level by name). Optional category filter."""
    items = composer.list_items()
    if category:
        items = {k: v for k, v in items.items() if v["category"] == category}
    return {"count": len(items),
            "sprites": {k: {"title": v["title"], "category": v["category"], "anims": v["anims"],
                            "anchors": {a: next(iter(b)) for a, b in v["anchors"].items() if not a.startswith("port_")},
                            "ports": {a: p["visible"] for a, p in v.get("ports", {}).items()}} for k, v in items.items()},
            "kinds": sorted(composer.ANIMS),
            "hint": "'bind': '<point>' on a sprite wires all its listed anims to one point; 'anim' entries override"}


@tool(LOCAL)
def compose_animated_display(layout: dict, phone: bool = False, phone_crop: list | None = None,
                             phone_links: list | None = None) -> dict:
    """3D animated display: sprites on a gradient canvas, each anchor bound to a live point, e.g.
    {"name": "plant", "title": "Heating plant", "canvas": [1600, 900], "device": 864001, "folder": "site_bas",
     "sprites": [{"item": "pump_base", "x": 600, "y": 380, "size": 300, "label": "P-1",
                  "anim": {"wheel": {"point": [5, 2]}, "motor": {"point": [5, 2], "kind": "led"}}}],
     "values": [{"point": [0, 1], "x": 200, "y": 660, "title": "HWS temp"}]}
    point = [objectType, instance] (0 AI, 1 AO, 2 AV, 3 BI, 4 BO, 5 BV). Writes <name>_bg.png, anim_<name>.svg
    (read-only overlay polling the Proton), <name>.xml, and a deploy zip (Images/<folder>, Displays/<folder>).
    Also: "flip": true on a sprite; "alarm"/"hoa"/"position" on a sprite (halo, hand-off-auto badge, gauge);
    "tint" on an anim; "floorplan" + "zones" (colour by deviation from setpoint); "charts"/"clocks"/"tickers".
    phone=true also writes <name>_m (portrait 860 px: phone_crop [x, y, w] of the desktop canvas as the hero,
    phone_links [{"label", "to": "folder/display"}] for the nav bar).
    UNTESTED until uploaded: back up first, upload with Remote File Manager, then Display Manager > Scan (answer No)."""
    name = layout["name"]
    if display.NAME_BAD.search(name):
        raise ToolError("display names may not contain spaces or ? \\ * ' / \" < > |")
    out = OUT / name
    lay = dict(layout, _snippets=display.load_snippets(CFG.asset_dirs))
    if phone:  # also a portrait <name>_m page: hero crop [x, y, w] of the desktop canvas + stacked cards
        from .optanim import phone as phone_mod
        ph = phone_mod.compose_phone(lay, str(out), phone_crop, phone_links)
        rep = {**ph["desktop"], "phone": {k: v for k, v in ph.items() if k != "desktop"}}
        rep["table"] = {}
    else:
        rep = composer.compose(lay, str(out))
    folder = rep["folder"]
    zp = _out(f"{name}_deploy.zip")
    import zipfile
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(out / rep["display"], f"Displays/{folder}/{rep['display']}")
        z.write(out / rep["background"], f"Images/{folder}/{rep['background']}")
        if rep["overlay"]:
            z.write(out / rep["overlay"], f"Images/{folder}/{rep['overlay']}")
        for h in HELPERS.glob("*.svg"):
            z.write(h, f"Images/{folder}/{h.name}")
        if rep.get("phone"):
            ph = rep["phone"]
            z.write(out / ph["display"], f"Displays/{folder}/{ph['display']}")
            z.write(out / ph["background"], f"Images/{folder}/{ph['background']}")
            if ph["overlay"]:
                z.write(out / ph["overlay"], f"Images/{folder}/{ph['overlay']}")
    rep.pop("table", None)
    rep.pop("widgets", None)
    return {**rep, "deploy_zip": str(zp), "offline_preview": str(out / "preview.html"), "status": "UNTESTED"}


@tool(LOCAL)
def preview_display(path: str, sample_values: dict | None = None) -> dict:
    """Rough PNG layout preview of a display XML (boxes, text, images) to catch overlaps and clipped text
    before importing. Not Optergy's renderer. sample_values = {"AI-1": "61.5", ...} fills the live values."""
    xml = Path(path).read_text(encoding="utf-8")
    return graphics.preview_png(xml, _out(Path(path).stem + "_preview.png"), CFG.asset_dirs,
                                sample_values=sample_values)


@tool(READ)
def read_display(path: str) -> dict:
    """Read an Optergy display XML: widgets, bindings, permissions, and the points it shows."""
    return display.read(Path(path).read_text(encoding="utf-8"))


# ================================================================ tagging
@tool(READ)
def tag_coverage(device: str | None = None) -> dict:
    """How many stored points carry a Brick class / Haystack markers, and which don't."""
    with closing(_conn()) as conn:
        q, args = "SELECT device,obj,name,tags FROM points", []
        if device:
            q += " WHERE device=?"
            args.append(CFG.device(device).key)
        pts = []
        for r in conn.execute(q, args):
            t = json.loads(r["tags"] or "{}")
            pts.append({"device": r["device"], "obj": r["obj"], "name": r["name"], "brick": t.get("brick")})
    return tagger.coverage(pts)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
