"""Offline tests against the mock Optergy devices. Run: python -m pytest -q"""

from __future__ import annotations

import json
import socket
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sims"))

import mock_optergy  # noqa: E402
from optergy_mcp import aurora, config, db, ddc_p864, ddc_studio, display, graphics, poller, safety, tagger  # noqa: E402
from optergy_mcp.p442 import P442Client  # noqa: E402
from optergy_mcp.p864 import P864Client  # noqa: E402

FIX = ROOT / "tests" / "fixtures"


def _port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


@pytest.fixture(scope="session")
def sims():
    ports = {m: _port() for m in ("head", "p864", "p442")}
    servers = [mock_optergy.start(p, m) for m, p in ports.items()]
    yield ports
    for s in servers:
        s.shutdown()


@pytest.fixture()
def cfg(sims, tmp_path, monkeypatch):
    for k, v in {"T_READ": "readpw", "T_WRITE": "writepw", "T_USER": "tech", "T_PASS": "techpw",
                 "T_CFID": "id", "T_CFSEC": "sec"}.items():
        monkeypatch.setenv(k, v)
    y = f"""
data_dir: {tmp_path / 'data'}
safety: {{min_priority: 8, confirm_ttl_s: 60}}
sites:
  ash:
    name: Test site
    tz: America/Winnipeg
    devices:
      proton:
        kind: proton
        base_url: http://127.0.0.1:{sims['head']}
        api: {{read_password_env: T_READ, write_password_env: T_WRITE}}
        cf_access: {{client_id_env: T_CFID, client_secret_env: T_CFSEC}}
      p864:
        kind: p864
        base_url: http://127.0.0.1:{sims['p864']}
        username_env: T_USER
        password_env: T_PASS
      p442:
        kind: p442
        base_url: http://127.0.0.1:{sims['p442']}
        username_env: T_USER
        password_env: T_PASS
        values: [AV-1, BV-1]
    write_allowlist:
      - {{point: p864:AV-90, min: 40, max: 80}}
      - p864:BV-10
      - {{point: p442:AV-1, min: 15, max: 26}}
"""
    p = tmp_path / "config.yaml"
    p.write_text(y)
    aurora._MODE.clear()
    return config.load(p)


# ---------------------------------------------------------------- config
def test_config_rejects_priority_above_8(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("safety: {min_priority: 5}\nsites: {a: {devices: {x: {kind: p864, base_url: http://x}}}}")
    with pytest.raises(config.ConfigError, match="below 8"):
        config.load(p)


def test_config_bad_allowlist(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("sites: {a: {devices: {x: {kind: p864, base_url: http://x}}, write_allowlist: [x:AI-1]}}")
    with pytest.raises(config.ConfigError, match="write_allowlist"):
        config.load(p)


# ---------------------------------------------------------------- Optergy API
def test_aurora_reads(cfg):
    a = aurora.AuroraClient(cfg.device("proton"))
    tls = a.trendlogs()
    assert [t["instance"] for t in tls] == ["1", "2"]
    from datetime import datetime
    recs = a.trendlog_data(1001, 1, datetime(2026, 12, 5, 0, 0), datetime(2026, 12, 6, 0, 0))
    assert recs[0] == {"time": "2026-12-05 00:00", "value": 60.0}
    assert a.energylogs()[0]["utilityTypeName"] == "Electricity"
    users = a.users()
    assert users[1]["group"] == ["View Only"]


def test_aurora_bad_password(cfg, monkeypatch):
    monkeypatch.setenv("T_READ", "wrong")
    with pytest.raises(Exception, match="Invalid MD5"):
        aurora.AuroraClient(cfg.device("proton")).trendlogs()


def test_cloudflare_access_hint(cfg):
    dev = cfg.device("proton")
    dev.cf_client_id_env = dev.cf_client_secret_env = None
    with pytest.raises(Exception, match="Cloudflare Access"):
        aurora.AuroraClient(dev).trendlogs()


def test_aurora_date_format():
    from datetime import datetime
    assert aurora.req_date(datetime(2026, 1, 2, 3, 4)) == ("02/01/2026", "03:04")


# ---------------------------------------------------------------- P864 / P442
def test_p864(cfg):
    c = P864Client(cfg.device("p864"))
    assert c.version() == "1.1.7"
    assert c.device_config()["deviceInstance"] == 8641
    ai = c.objects("ai")
    assert ai[0]["presentValue"] == 61.5


def test_p442(cfg):
    c = P442Client(cfg.device("p442"))
    assert c.ddc_status()["stateName"] == "run"
    assert c.inputs()[0]["description"] == "Zone Temp"
    assert c.value("av", 1)["priority"] == 16


# ---------------------------------------------------------------- safety
def test_write_needs_allowlist(cfg):
    conn = db.connect(cfg.data_dir)
    with pytest.raises(safety.SafetyError, match="write_allowlist"):
        safety.prepare_write(conn, cfg, cfg.device("p864"), "AO-1", 50)


def test_write_priority_limit(cfg):
    conn = db.connect(cfg.data_dir)
    with pytest.raises(safety.SafetyError, match="8..16"):
        safety.prepare_write(conn, cfg, cfg.device("p864"), "AV-90", 55, priority=5)


def test_analog_limits(cfg):
    conn = db.connect(cfg.data_dir)
    with pytest.raises(safety.SafetyError, match="outside the allowed range"):
        safety.prepare_write(conn, cfg, cfg.device("p864"), "AV-90", 95)
    with pytest.raises(safety.SafetyError, match="binary"):
        safety.prepare_write(conn, cfg, cfg.device("p864"), "BV-10", 7)


def test_analog_allowlist_needs_limits(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("sites: {a: {devices: {x: {kind: p864, base_url: http://x}}, write_allowlist: [x:AV-1]}}")
    with pytest.raises(config.ConfigError, match="min and max"):
        config.load(p)


def test_inputs_never_written(cfg):
    conn = db.connect(cfg.data_dir)
    with pytest.raises(safety.SafetyError, match="input"):
        safety.prepare_write(conn, cfg, cfg.device("p864"), "AI-1", 5)


def test_two_step_write_p864(cfg):
    conn = db.connect(cfg.data_dir)
    prev = safety.prepare_write(conn, cfg, cfg.device("p864"), "AV-90", 55, priority=8)
    assert "priority 8" in prev["summary"]
    assert mock_optergy.STATE.p864[("av", 90)]["presentValue"] == "60.0"  # nothing written yet
    done = safety.confirm(conn, cfg, prev["token"])
    assert done["after"]["priority_array"][7] == "55"
    assert len(safety.active(conn)) == 1
    with pytest.raises(safety.SafetyError, match="already-used"):
        safety.confirm(conn, cfg, prev["token"])
    # release over REST is refused until proven on a bench unit
    with pytest.raises(safety.SafetyError, match="documents no relinquish"):
        safety.prepare_release(conn, cfg, cfg.device("p864"), "AV-90")
    cfg.p864_rest_release = True
    rel = safety.prepare_release(conn, cfg, cfg.device("p864"), "AV-90")
    safety.confirm(conn, cfg, rel["token"])
    assert mock_optergy.STATE.p864[("av", 90)]["priorityArray"][7] is None
    assert safety.active(conn) == []
    assert conn.execute("SELECT COUNT(*) FROM changes").fetchone()[0] == 2


def test_p442_write_is_priority_16(cfg):
    conn = db.connect(cfg.data_dir)
    prev = safety.prepare_write(conn, cfg, cfg.device("p442"), "AV-1", 22.0, priority=8)
    assert "priority 16" in prev["summary"] and "inferred" in prev["note"]
    safety.confirm(conn, cfg, prev["token"])
    assert mock_optergy.STATE.p442_av[1]["value"] == 22.0


def test_expired_token(cfg):
    conn = db.connect(cfg.data_dir)
    cfg.confirm_ttl_s = -1
    prev = safety.prepare_write(conn, cfg, cfg.device("p864"), "BV-10", "Active")
    with pytest.raises(safety.SafetyError):
        safety.confirm(conn, cfg, prev["token"])


# ---------------------------------------------------------------- poller + tags
def test_poller(cfg):
    res = poller.once(cfg)
    assert res["ash/p864"] == 8 and res["ash/p442"] == 6 and res["ash/proton"] == 6
    conn = db.connect(cfg.data_dir)
    row = conn.execute("SELECT tags FROM points WHERE device='ash/p864' AND obj='AI-1'").fetchone()
    assert json.loads(row["tags"])["brick"] == "brick:Hot_Water_Supply_Temperature_Sensor"


def test_tagger():
    assert tagger.tag("BO-2", "HW Pump S/S")["brick"] == "brick:Pump_Command"
    assert tagger.tag("AV-3", "Zone Temp Setpoint")["brick"] == "brick:Zone_Air_Temperature_Setpoint"
    assert tagger.tag("AV-9", "xyzzy")["brick"] is None


# ---------------------------------------------------------------- DDC
def test_ddc_generator_selftest():
    assert ddc_p864.selftest() == 0


def test_ddc_read_studio(tmp_path):
    import msgpack
    blocks = json.loads((FIX / "fcu_a001_setup_ddc.json").read_text())["blocks"]
    raw = {"n": "x.ddc", "v": {"ddcV": "2.2.0", "dt": "P442"}, "p": [{"n": "setup", "d": [3996, 3996], "b": blocks}], "b": []}
    f = tmp_path / "x.ddc"
    f.write_bytes(msgpack.packb(raw))
    prog = ddc_studio.read(f)
    seq = {b["seq"]: b for b in prog["pages"][0]["blocks"] if b.get("seq")}
    assert seq[40]["type"] == "Comparator" and seq[40]["inputs"]["Plus Input"] == "AV-1"
    assert seq[90]["outputs"]["Output"] == "BV-5"
    pts = ddc_studio.points_used(prog)
    assert any(w["type"] == "AndGate" for w in pts["BV-5"]["written_by"])


def test_ddc_build_and_decode(tmp_path):
    spec = ddc_p864.load_spec(str(FIX / "fcu_a001_spec.json"))
    out = tmp_path / "p.zip"
    ddc_p864.build_zip(spec, str(out), seed=3)
    names = zipfile.ZipFile(out).namelist()
    assert "project.json" in names and "setup.json" in names
    back = ddc_p864.decode_zip(str(out))
    assert [p["name"] for p in back["pages"]] == [p["name"] for p in spec["pages"]]


# ---------------------------------------------------------------- graphics
def test_display_roundtrip():
    spec = {"name": "boiler", "background": "TEMPLATE/bg.png", "device": 8641, "widgets": [
        {"type": "label", "text": "Boiler & Pumps", "x": 10, "y": 10, "w": 300, "h": 30, "size": 24, "bold": True},
        {"type": "image", "image": "TEMPLATE/flame_firing.gif", "x": 100, "y": 100, "state_point": "BI-1"},
        {"type": "value", "point": "AI-1", "x": 300, "y": 120, "dec": 1},
        {"type": "value", "point": "AV-90", "x": 300, "y": 150, "write": 4},
        {"type": "value", "point": "TBC", "x": 0, "y": 0},
        {"type": "button", "text": "Home", "link": "{MainPage}", "x": 900, "y": 10},
        {"type": "group", "text": "Temps", "x": 280, "y": 90, "w": 200, "h": 120},
    ]}
    xml, notes = display.build(spec)
    assert xml.startswith("<page><doc><title>boiler</title><appVersion>3.0.4</appVersion>")
    assert "Boiler &amp; Pumps" in xml
    back = display.read(xml)
    assert back["points"] == ["AI-1", "AV-90"]
    assert back["counts"] == {"XMLLabel": 1, "XMLImage": 1, "XMLText": 2, "XMLButton": 1, "XMLGroupBox": 1}
    assert any("TBC" in n for n in notes) and any("BI-1" in n for n in notes)
    assert '<point type="XMLText"><display>' in xml and "</specific><permissions>" in xml  # 3.0.4 element order


def test_display_rejects_bad_name_and_point():
    with pytest.raises(display.DisplayError):
        display.build({"name": "bad name", "widgets": []})
    with pytest.raises(display.DisplayError):
        display.build({"name": "x", "widgets": [{"type": "value", "point": "AV90", "x": 0, "y": 0}]})


def test_snippet():
    snip = {"lamp": '<point type="XMLBoolean"><field><device>{device}</device><object>{object}</object>'
                     '<instance>{instance}</instance><arrayIndex>-1</arrayIndex><property>85</property></field>'
                     '<display><x>{x}</x><y>{y}</y></display></point>'}
    xml, _ = display.build({"name": "s", "device": 5, "widgets": [
        {"type": "snippet", "snippet": "lamp", "point": "BO-2", "x": 1, "y": 2}]}, snip)
    assert display.read(xml)["widgets"][0]["binding"] == {"device": 5, "point": "BO-2", "property": 85, "arrayIndex": -1}


def test_equipment_page():
    xml, notes, page = graphics.build_page({
        "name": "boiler_plant", "title": "Demo - Boiler Plant", "device": 8641,
        "symbols": [{"symbol": "burner", "x": 200, "y": 300}, {"symbol": "pump", "x": 450, "y": 320}],
        "points": [{"label": "HWS Temp", "point": "AI-1", "panel": "Temperatures", "units": "°C"},
                   {"label": "HWS Setpoint", "point": "AV-90", "panel": "Setpoints", "units": "°C"},
                   {"label": "Boiler Status", "point": "BI-1", "panel": "Status", "dec": 0}]})
    r = display.read(xml)
    assert set(r["points"]) == {"AI-1", "AV-90", "BI-1"}
    assert "TEMPLATE/flame_firing.gif" in xml
    sp = [w for w in r["widgets"] if w.get("binding", {}).get("point") == "AV-90"][0]
    assert {"level": "4", "read": "false", "write": "true"} in sp["permissions"]
    lamp = [w for w in r["widgets"] if w.get("binding", {}).get("point") == "BI-1"][0]
    assert lamp["type"] == "XMLBoolean"


def test_checkbox_priority_and_html():
    xml, _ = display.build({"name": "c", "device": 864001, "widgets": [
        {"type": "checkbox", "point": "BV-24", "text": "Enabled", "x": 1, "y": 2, "write": 6},
        {"type": "html", "url": "/images/demo/anim_c.svg", "x": 0, "y": 0, "w": 1600, "h": 900}]})
    r = display.read(xml)
    assert r["widgets"][0]["commandPriority"] == "8" and r["widgets"][1]["url"] == "/images/demo/anim_c.svg"
    with pytest.raises(display.DisplayError, match="8..16"):
        display.build({"name": "c", "widgets": [{"type": "checkbox", "point": "BV-1", "x": 0, "y": 0, "priority": 3}]})


def _plant_layout():
    return {"name": "plant", "canvas": [800, 450], "device": 8641, "folder": "demo",
            "sprites": [
                {"item": "boiler_condensing", "x": 40, "y": 60, "size": 300, "label": "B-1",
                 "anim": {"burner": {"point": "BV-114"}, "led": {"point": [5, 114]}}},
                {"item": "pump_base", "x": 400, "y": 120, "size": 260,
                 "anim": {"wheel": {"point": "BO-9", "any_of": ["BO-10"]}}}],
            "pipes": [{"points": [[190, 330], [190, 400], [480, 400]], "flow": {"point": "BO-9"}}],
            "panels": [{"x": 560, "y": 20, "w": 220, "h": 120, "title": "Plant"}],
            "values": [{"point": [0, 1], "x": 580, "y": 60, "title": "HWS"},
                       {"point": "AV-101", "x": 580, "y": 96, "w": 100, "write": 6, "title": "Reset SP"}],
            "widgets": [{"type": "boolean", "point": "BV-116", "x": 700, "y": 66, "w": 18, "h": 12, "alarm": True,
                         "unmapped": True, "title": "B-1 lockout"}],
            "links": [{"to": "demo/home", "x": 20, "y": 10, "w": 120, "h": 30, "title": "Home"}],
            "comms": [{"x": 600, "y": 420}]}


def test_optanim_composer(tmp_path):
    from optergy_mcp.optanim import composer
    rep = composer.compose(_plant_layout(), tmp_path)
    t = rep["table"]
    kinds = {a["k"] for a in t.values()}
    assert kinds == {"glow", "led", "spin", "flow"}
    glow = next(a for a in t.values() if a["k"] == "glow")
    assert glow["p"]["pct"] is False                     # binary object drives the glow on/off
    spin = next(a for a in t.values() if a["k"] == "spin")
    assert spin["alt"] == ["8641|4|10"]                  # any-of binding
    xml = (tmp_path / "plant.xml").read_text()
    r = display.read(xml)
    assert r["counts"]["XMLHtml"] == 3 and r["counts"]["XMLBoolean"] == 1
    assert f"demo\\{rep['background']}" in xml and rep["background"].endswith(".jpg")
    assert "<overrideSpinner>true</overrideSpinner>" in xml and "(mirror - unmapped)" in xml
    svg = (tmp_path / rep["overlay"]).read_text()
    assert "XMLRequestListener" in svg and "visibilitychange" in svg and "prefers-reduced-motion" in svg
    assert any("125 px" in w for w in rep["warnings"])   # writable box too narrow
    with pytest.raises(composer.LayoutError):
        composer.compose({**_plant_layout(), "sprites": [{"item": "nope", "x": 0, "y": 0, "size": 10}]}, tmp_path)
    with pytest.raises(composer.LayoutError, match="bad point"):
        composer.compose({**_plant_layout(), "pipes": [{"points": [[0, 0], [1, 1]], "flow": {"point": "XX-1"}}]}, tmp_path)


def test_optanim_versioned_names(tmp_path):
    from optergy_mcp.optanim import composer
    a = composer.compose(_plant_layout(), tmp_path / "a")
    b = composer.compose(_plant_layout(), tmp_path / "b")
    assert a["background"] == b["background"] and a["overlay"] == b["overlay"]   # same input, same names
    lay = _plant_layout()
    lay["sprites"][1]["x"] = 410
    c = composer.compose(lay, tmp_path / "c")
    assert c["background"] != a["background"] and c["overlay"] != a["overlay"]   # changed -> new names


def test_builtin_assets_are_animated():
    from optergy_mcp import assets
    items = assets.index([ROOT / "assets" / "builtin"])
    anim = {Path(i["path"]).name for i in items if i["animated"]}
    assert {"fan_running.gif", "pump_running.gif", "flame_firing.gif"} <= anim


def test_preview_flags_clipped_text(tmp_path):
    xml, _ = display.build({"name": "p", "widgets": [
        {"type": "label", "text": "A very long label that will not fit", "x": 10, "y": 10, "w": 60, "h": 20}]})
    res = graphics.preview_png(xml, tmp_path / "p.png", [ROOT / "assets" / "builtin"])
    assert (tmp_path / "p.png").exists() and res["warnings"]


def test_pipe_router_orthogonal_and_straight_into_nozzles():
    from optergy_mcp.optanim.composer import _orthogonal
    path = _orthogonal([[0, 0], [100, 200]], start=("v", 1), end=("h", 1))
    assert path[0] == [0, 0] and path[1] == [0, 28]          # leaves straight down
    assert path[-2] == [128, 200] and path[-1] == [100, 200]  # enters from the right, along its axis
    for a, b in zip(path, path[1:]):
        assert a[0] == b[0] or a[1] == b[1]                   # every run horizontal or vertical


def test_nozzle_tip_found_on_sprite():
    from optergy_mcp.optanim import composer
    png, anchors = composer.load_item("air_separator")
    a, b = composer.px(anchors["in"], 0, 0, 512)
    far = max((a, b), key=lambda q: (q[0] - 256) ** 2 + (q[1] - 256) ** 2)
    near = b if far is a else a
    tip = composer._tip(png, far, near, 0, 0, 512)
    from PIL import Image
    alpha = Image.open(png).convert("RGBA").getchannel("A")
    assert alpha.getpixel((int(tip[0]), int(tip[1]))) > 160   # lands on the drawn nozzle


def test_pipes_snap_to_anchor_names(tmp_path):
    from optergy_mcp.optanim import composer
    lay = _plant_layout()
    lay["sprites"][0]["id"], lay["sprites"][1]["id"] = "B1", "P1"
    lay["pipes"] = [{"points": ["B1.supply", "P1.in"], "flow": {"point": "BO-9"}}]
    rep = composer.compose(lay, tmp_path)
    assert rep["animations"] == 4
    with pytest.raises(composer.LayoutError, match="known: "):
        composer.compose({**lay, "pipes": [{"points": ["B1.nope", "P1.in"]}]}, tmp_path)


def test_full_sprite_library_and_bind():
    from optergy_mcp.optanim import composer
    items = composer.list_items()
    assert len(items) >= 102 and {"air", "plant", "component", "electrical"} <= {v["category"] for v in items.values()}
    assert {"radiant_manifold", "zone_valve", "steam_boiler", "condensate_pump", "snow_melt", "lighting_panel",
            "dhw_recirc_pump", "prv_station", "mixing_valve", "occupancy_lighting"} <= set(items)
    for sid, v in items.items():  # every listed animation names a real anchor
        for a in v["anims"]:
            assert a.split(":")[1] in v["anchors"], (sid, a)


def test_bind_wires_all_default_anims(tmp_path):
    from optergy_mcp.optanim import composer
    lay = {"name": "b", "canvas": [600, 400], "device": 1, "sprites": [
        {"item": "pump_base", "x": 100, "y": 50, "size": 300, "bind": "BO-9", "anim": {"motor": {"point": "BI-9", "kind": "led"}}}]}
    rep = composer.compose(lay, tmp_path)
    keys = {a["key"] for a in rep["table"].values()}
    assert "1|4|9" in keys and "1|3|9" in keys and rep["animations"] >= 3


def test_g36_build_small_job_and_deploy_check(tmp_path):
    import os
    import subprocess
    import sys as _s
    g36 = ROOT / "g36"
    out = tmp_path / "g36"
    r = subprocess.run([_s.executable, str(g36 / "tools" / "build_system.py"), "--zones", "2", "--boxes", "rh,co", "--out", str(out)],
                       capture_output=True, text=True, cwd=g36, env=dict(os.environ, G36_P864="0"), timeout=300)
    assert r.returncode == 0, r.stderr
    assert "validator errors: 0" in r.stdout
    _s.path.insert(0, str(g36 / "tools"))
    import deploy_check
    rep = deploy_check.check(str(out), "proton")
    assert rep["project_flags"] == {0: rep["programs"]}
    assert not [f for f in rep["findings"] if f["level"] == "error"]
    wrong = deploy_check.check(str(out), "p864")          # Proton-hosted zips flagged for a P864 target
    assert any(f["level"] == "error" for f in wrong["findings"])


def test_chart_clock_ticker_widgets(tmp_path):
    from optergy_mcp.optanim import composer
    lay = {"name": "lobby", "canvas": [1200, 700], "device": 8641, "folder": "demo",
           "charts": [{"point": "AI-1", "unit": "°C", "x": 20, "y": 20, "minutes": 60}],
           "clocks": [{"x": 800, "y": 20}],
           "tickers": [{"x": 20, "y": 560, "messages": [["Welcome", "Building comfort data is live"]]}]}
    composer.compose(lay, tmp_path)
    r = display.read((tmp_path / "lobby.xml").read_text())
    urls = [w["url"] for w in r["widgets"] if w["type"] == "XMLHtml"]
    assert any("chart.svg?p=8641%7C0%7C1%7C85%7C-1" in u and "m=60" in u for u in urls)
    assert any("clock.svg?l=en-CA" in u for u in urls) and any("ticker.svg?m=Welcome" in u for u in urls)


def test_flip_mirrors_image_and_anchors(tmp_path):
    from optergy_mcp.optanim import composer
    _, an = composer.load_item("pump_base")
    m = composer.mirror_anchors(an)
    assert m["motor"]["pt"][0] == 1 - an["motor"]["pt"][0]
    assert m["wheel"]["disc"][1][0] == -an["wheel"]["disc"][1][0]
    back = composer.mirror_anchors(m)
    assert back["motor"]["pt"] == pytest.approx(an["motor"]["pt"])          # mirroring twice is the identity
    assert back["wheel"]["disc"][1] == pytest.approx(an["wheel"]["disc"][1])
    lay = {"name": "f", "canvas": [800, 500], "device": 1, "sprites": [
        {"id": "P1", "item": "pump_base", "x": 100, "y": 100, "size": 300, "flip": True, "bind": "BO-1"},
        {"id": "AS1", "item": "air_separator", "x": 500, "y": 120, "size": 240}],
        "pipes": [{"points": ["P1.in", "AS1.in"]}]}
    rep = composer.compose(lay, tmp_path)
    assert rep["animations"] >= 3 and (tmp_path / "_cache" / "pump_base_mirror.png").exists()


def test_ports_cover_every_flow_anchor():
    from optergy_mcp.optanim import composer
    from optergy_mcp.optanim.ports import mirror_ports
    items = composer.list_items()
    for sid, v in items.items():
        segs = {k for k, a in v["anchors"].items() if "seg" in a}
        assert segs == set(v["ports"]), sid
    assert items["pump_base"]["ports"]["in"]["visible"] and items["valve_3way"]["ports"]["ab"]["visible"]
    assert items["chiller_air"]["ports"]["chw_out"]["visible"]          # fixed in the builder (was behind the casing)
    assert not items["prv_station"]["ports"]["bypass"]["visible"]       # an in-line flow, not a nozzle
    m = mirror_ports(items["pump_base"]["ports"])
    assert m["in"]["dir"][0] == -items["pump_base"]["ports"]["in"]["dir"][0]


def test_pipe_to_casing_warns(tmp_path):
    from optergy_mcp.optanim import composer
    lay = {"name": "w", "canvas": [900, 500], "device": 1, "sprites": [
        {"id": "PRV", "item": "prv_station", "x": 50, "y": 50, "size": 320},
        {"id": "P", "item": "pump_base", "x": 500, "y": 120, "size": 260}],
        "pipes": [{"points": ["PRV.bypass", "P.in"]}]}
    rep = composer.compose(lay, tmp_path)
    assert any("ends on the casing" in w for w in rep["warnings"])


def test_router_never_doubles_back():
    from optergy_mcp.optanim.composer import _orthogonal
    for path in (_orthogonal([[100, 100], [300, 200]], start=("v", -1)),               # leaves upward, target below
                 _orthogonal([[100, 100], [300, 200]], start=("v", -1), end=("h", -1))):  # ...and enters from the left
      for a, b, c in zip(path, path[1:], path[2:]):
        if a[0] == b[0] == c[0]:
            assert (b[1] - a[1]) * (c[1] - b[1]) >= 0, path            # no up-then-down on one vertical line
        if a[1] == b[1] == c[1]:
            assert (b[0] - a[0]) * (c[0] - b[0]) >= 0, path


def test_states_halo_badge_gauge_tint(tmp_path):
    from optergy_mcp.optanim import composer
    lay = {"name": "s", "canvas": [900, 500], "device": 5, "sprites": [
        {"item": "ahu", "x": 40, "y": 40, "size": 360, "alarm": "BV-20", "hoa": "MV-3",
         "anim": {"sa_out": {"point": "AI-1", "kind": "flow", "tint": {"lo": 12, "hi": 30}}}},
        {"item": "valve_2way", "x": 500, "y": 120, "size": 240, "position": {"point": "AO-2", "anchor": "body"}}]}
    rep = composer.compose(lay, tmp_path)
    kinds = {a["k"] for a in rep["table"].values()}
    assert {"halo", "badge", "gauge", "flow"} <= kinds
    badge = next(a for a in rep["table"].values() if a["k"] == "badge")
    assert badge["p"]["map"]["2"] == "HAND" and badge["o"] == 19
    svg = (tmp_path / rep["overlay"]).read_text()
    assert "data:image/png;base64," in svg and "function mix(" in svg
    with pytest.raises(composer.LayoutError, match="pt anchor"):
        composer.compose({**lay, "sprites": [{"item": "valve_2way", "x": 0, "y": 0, "size": 100,
                                              "position": {"point": "AO-2", "anchor": "in"}}]}, tmp_path)


def test_floorplan_zones_mask_polygon_and_runtime_deps(tmp_path):
    from optergy_mcp.optanim import composer
    ex = ROOT / "examples"
    lay = json.loads((ex / "floorplan_layout.json").read_text())
    lay["floorplan"]["image"] = str(ex / "floorplan_demo.png")
    lay["floorplan"]["mask"] = str(ex / "floorplan_demo_mask.png")
    rep = composer.compose(lay, tmp_path)
    zones = [a for a in rep["table"].values() if a["k"] == "zone"]
    assert len(zones) == 5
    assert any(isinstance(z.get("sub"), float) for z in zones) and any(isinstance(z.get("sub"), str) for z in zones)
    assert sum(1 for z in zones if "gate" in z) == 4
    svg = (tmp_path / rep["overlay"]).read_text()
    assert svg.count("<mask ") == 4 and "function deps(" in svg       # setpoint/occupancy points are polled too
    r = display.read((tmp_path / "level1_plan.xml").read_text())
    assert {"AV-101", "AV-105"} <= set(r["points"])
    assert not [w for w in rep["warnings"] if "overlap" in w]
    with pytest.raises(composer.LayoutError, match="not found in the mask"):
        composer.compose({**lay, "zones": [{"name": "x", "mask_colour": "#123456", "temp": "AV-1"}]}, tmp_path)


def test_phone_layout(tmp_path):
    from optergy_mcp.optanim import phone
    lay = _plant_layout()
    lay["charts"] = [{"point": "AI-1", "unit": "C", "x": 560, "y": 300, "w": 200, "h": 100, "title": "HWS trend"}]
    r = phone.compose_phone(lay, str(tmp_path), crop=[0, 0, 560], links=[{"label": "Plant", "to": "demo/plant_m"}])
    assert r["size"][0] == 860 and r["rows"] >= 3
    xml = (tmp_path / "plant_m.xml").read_text()
    rd = display.read(xml)
    assert any("navm.svg?w=860" in (w.get("url") or "") for w in rd["widgets"])
    assert {"AI-1", "AV-101", "BV-116"} <= set(rd["points"])
    svg = (tmp_path / r["overlay"]).read_text()
    assert 'width="860" height="460" viewBox="0 0 560 299.5"' in svg   # overlay cropped to the hero box
