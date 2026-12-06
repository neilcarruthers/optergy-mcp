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
    assert xml.startswith('<?xml version="1.0" standalone="yes"?>\n<page><doc>')
    assert "Boiler &amp; Pumps" in xml
    back = display.read(xml)
    assert back["points"] == ["AI-1", "AV-90"]
    assert back["counts"] == {"XMLLabel": 1, "XMLImage": 1, "XMLText": 2, "XMLButton": 1, "XMLGroupBox": 1}
    assert any("TBC" in n for n in notes) and any("override" in n for n in notes) and any("BI-1" in n for n in notes)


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
