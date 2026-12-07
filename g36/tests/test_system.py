"""
System-level (integration) tests for the assembled Guideline 36 library.  Run:  python3 tests/test_system.py
(plain asserts; also pytest-compatible).  Offline only: ddcsim is a model of the documented block semantics, not the
Optergy engine.

What is checked (these are INTEGRATION properties; the clause-level behaviour of each area is in tests/test_<area>.py):
  - the interface checker (tools/check_interfaces.py) finds 0 errors on the generated system and DOES find injected faults;
  - global numbering invariants for several job shapes (8 reheat zones, mixed boxes, several zones per device, 1 zone);
  - every generated program passes the generator validator and round-trips (manifest);
  - one Trim & Respond implementation, one SystemOK chain, single sources for the duplicated functions;
  - closed-loop co-simulation of all devices (per-device ddcsim + the hand-step mirrors): mode propagation, request chains
    (zone -> AHU, zone/AHU -> plant), the OA-100 % flag, the supply-fan VFD binding, and the TAV damper hand-off.
"""
import collections
import copy
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import build_system as B               # noqa: E402
import check_interfaces as C           # noqa: E402
from test_vav import VSim              # noqa: E402

SYS_DIR = os.path.join(ROOT, "importable", "system")
_cache = {}


def sysmap(d=SYS_DIR):
    if d not in _cache:
        _cache[d] = json.load(open(os.path.join(d, "system_map.json")))
    return _cache[d]


def pid(canon, d=SYS_DIR):
    for p in sysmap(d)["points"]:
        if p["canon"] == canon:
            return p["id"]
    raise KeyError(canon)


# =================================================================================================
# 1. interface checker
# =================================================================================================
def test_interface_check_clean():
    r = C.run(SYS_DIR)
    assert r["errors"] == [], r["errors"][:5]
    assert r["programs"] == len(sysmap()["programs"])
    assert r["produced"] > 400 and r["external"] > 100


def _mutated_copy(mut):
    tmp = tempfile.mkdtemp(prefix="sysmut_")
    dst = os.path.join(tmp, "system")
    shutil.copytree(SYS_DIR, dst)
    mut(dst)
    return dst


def _edit_spec(d, prog, fn):
    m = sysmap()
    dev = next(p["device"] for p in m["programs"] if p["name"] == prog)
    path = os.path.join(d, dev, prog + ".spec.json")
    sp = json.load(open(path))
    fn(sp)
    json.dump(sp, open(path, "w"))


def test_checker_detects_injected_faults():
    m = sysmap()
    # (R4) a second program writes an output that already has a producer
    def second_writer(d):
        def f(sp):
            blk = next(b for pg in sp["pages"] for b in pg["blocks"] if b["type"] not in ("Input", "Output", "Comment"))
            blk["outputs"] = {k: pid("ahu.system_ok") for k in blk["outputs"]}
        _edit_spec(d, "g36_z01_zone_alarm", f)
    errs = C.run(_mutated_copy(second_writer))["errors"]
    assert any(e.startswith("R4") and "ahu.system_ok" in e for e in errs), errs[:3]

    # (R3) a block writes an AI
    def write_ai(d):
        def f(sp):
            blk = next(b for pg in sp["pages"] for b in pg["blocks"] if b["type"] not in ("Input", "Output", "Comment"))
            blk["outputs"] = {k: "AI-5" for k in blk["outputs"]}
        _edit_spec(d, "g36_ahu_mode_fan", f)
    errs = C.run(_mutated_copy(write_ai))["errors"]
    assert any(e.startswith("R3") and "AI" in e for e in errs), errs[:3]

    # (R3) a block writes a point the program declares only as an Input
    def write_input(d):
        tgt = pid("ahu.sf_run")                           # in g36_ahu_sp_reset this is an input tag
        def f(sp):
            blk = [b for pg in sp["pages"] for b in pg["blocks"] if b["type"] not in ("Input", "Output", "Comment")][0]
            blk["outputs"] = {k: tgt for k in blk["outputs"]}
        _edit_spec(d, "g36_ahu_sp_reset", f)
    errs = C.run(_mutated_copy(write_input))["errors"]
    assert any(e.startswith("R3") for e in errs), errs[:3]

    # (R2) two different points on one device share an instance number
    def dup_id(d):
        dev = "Z01"
        for pr in m["programs"]:
            if pr["device"] == dev and pr["name"] == "g36_z01_zone_loops":
                path = os.path.join(d, dev, pr["name"] + ".points.json")
                pts = json.load(open(path))
                other = next(q for q in pts if q["kind"] == "AV" and q["role"] == "scr")
                pts[0]["id"] = other["id"] if pts[0]["id"] != other["id"] else pts[0]["id"]
                json.dump(pts, open(path, "w"))
    errs = C.run(_mutated_copy(dup_id))["errors"]
    assert any(e.startswith("R2") for e in errs), errs[:3]

    # (R1) an input loses its producer (output removed from the producing block) and is not external
    def drop_producer(d):
        tgt = pid("ahu.f_occ")
        def f(sp):
            for pg in sp["pages"]:
                for b in pg["blocks"]:
                    if b["type"] not in ("Input", "Output", "Comment"):
                        b["outputs"] = {k: (v if v.lstrip("!") != tgt else "BV-1999") for k, v in b["outputs"].items()}
        _edit_spec(d, "g36_ahu_mode_fan", f)
    errs = C.run(_mutated_copy(drop_producer))["errors"]
    assert any(e.startswith("R1") and "ahu.f_occ" in e for e in errs), errs[:3]


# =================================================================================================
# 2. numbering invariants for several job shapes
# =================================================================================================
def _invariants(j):
    per_dev = collections.defaultdict(dict)
    for c, p in j.pts.items():
        assert p.inst_no is not None and 1 <= p.inst_no <= B.MAX_INST, (c, p.inst_no)
        assert p.inst_no >= 100, c
        for d in p.devices:
            key = (p.kind, p.inst_no)
            assert key not in per_dev[d], (d, key, c, per_dev[d].get(key))
            per_dev[d][key] = c
    # one canonical point <-> one instance number everywhere (by construction); two zones never share a private number
    for inst in j.insts:
        ids = [q["id"] for q in inst.prog.points]
        by = collections.defaultdict(set)
        for q in inst.prog.points:
            by[q["id"]].add(q["canon"])
        assert all(len(v) == 1 for v in by.values()), inst.name
    return per_dev


def test_job_shapes():
    for boxes, zd in ((["rh"] * 8, None),
                      (["co", "rh", "co"], None),
                      (["rh"], None),
                      (["co"] * 6, {1: "Z01", 2: "Z01", 3: "Z01", 4: "Z02", 5: "Z02", 6: "Z02"}),
                      (["rh"] * 6, {1: "Z01", 2: "Z01", 3: "Z01", 4: "Z02", 5: "Z02", 6: "Z02"})):
        j = B.build_job(boxes, zone_device=zd)
        _invariants(j)
        names = [i.name for i in j.insts]
        assert len(names) == len(set(names))
        # zone k's per-zone points are distinct from zone j's even on the same device
        z1 = {c for c in j.pts if c.startswith("z01.")}
        z2 = {c for c in j.pts if c.startswith("z02.")}
        if z2:
            assert not (z1 & z2)
            assert {j.pts[c].inst_no for c in z1 if len(j.pts[c].devices) == 1 and j.pts[c].kind == "AV"} .isdisjoint(
                {j.pts[c].inst_no for c in z2 if len(j.pts[c].devices) == 1 and j.pts[c].kind == "AV"}) or not zd


def test_other_job_shapes_pass_the_interface_check():
    """Fewer zones (unused slots), mixed boxes, several zones per device: written to a temp folder and re-checked from the files."""
    for argv in (["--boxes", "co,rh,co"], ["--boxes", "rh"], ["--boxes", "co,co,co,co,co,co,co,co"],
                 ["--boxes", "rh,rh,rh,rh,rh,rh", "--zone-devices", "1:Z01,2:Z01,3:Z01,4:Z02,5:Z02,6:Z02"]):
        tmp = tempfile.mkdtemp(prefix="sysshape_")
        B.main(argv + ["--out", os.path.join(tmp, "system")])
        r = C.run(os.path.join(tmp, "system"))
        assert r["errors"] == [], (argv, r["errors"][:3])
        shutil.rmtree(tmp, ignore_errors=True)


def test_too_many_zones_per_device_is_refused():
    try:
        B.build_job(["rh"] * 8, zone_device={k: "Z01" for k in range(1, 9)})
    except SystemExit as e:
        assert "1999" in str(e)
        return
    raise AssertionError("8 reheat zones on one device must exceed AV 1999")


def test_more_than_slot_count_refused():
    try:
        B.build_job(["rh"] * 9)
    except SystemExit:
        return
    raise AssertionError("9 zones exceed the 8 zone slots of the AHU/zone-group programs")


def test_manifest_and_validator():
    man = json.load(open(os.path.join(SYS_DIR, "manifest.json")))
    assert man["totals"]["programs"] == len(man["programs"]) >= 90
    for r in man["programs"]:
        assert r["validator_errors"] == 0 and r["roundtrip_errors"] == 0, r["name"]
        assert os.path.exists(os.path.join(SYS_DIR, r["file"])), r["file"]
    for d, v in man["devices"].items():
        assert v["AV_top"] <= 1999 and v["BV_top"] <= 1999, (d, v)


# =================================================================================================
# 3. single sources
# =================================================================================================
def _blocks(prog):
    m = sysmap()
    dev = next(p["device"] for p in m["programs"] if p["name"] == prog)
    sp = json.load(open(os.path.join(SYS_DIR, dev, prog + ".spec.json")))
    return [b for pg in sp["pages"] for b in pg["blocks"]]


def test_single_trim_respond_implementation():
    old = ("SP = reset if active else SP0", "SP = limited if active else SP0", "step: respond if R>I else trim", "step: trim if R<=I else respond")
    new = "SP = reset value if device ON else SP0"
    count = collections.Counter()
    for pr in sysmap()["programs"]:
        for b in _blocks(pr["name"]):
            n = b.get("name") or ""
            assert not any(o in n for o in old), (pr["name"], n)
            if new in n:
                count[pr["name"]] += 1
    # ahu_a: static pressure + T-max; hot water plant: HWST reset + primary-pump speed reset
    assert count["g36_ahu_sp_reset"] == 1 and count["g36_ahu_sat_reset"] == 1, count
    assert count["g36hw_enable"] == 1 and count["g36hw_pumps"] == 1, count
    assert sum(count.values()) == 4, count


def test_duplicates_resolved_by_wiring():
    m = {p["canon"]: p for p in sysmap()["points"]}
    # 5.3.4 loops: zones area is the source; the VAV box takes them (ext_loops = 1)
    for k in range(1, 9):
        assert m[f"z{k:02d}.vr.ext_loops"]["default"] in (1, 1.0)
        assert any(c[0].endswith("zone_loops") for c in m[f"z{k:02d}.zone.loop_c"]["producers"])
        assert any("vav_rh_loops" in c[0] for c in m[f"z{k:02d}.zone.loop_c"]["consumers"])
        assert any(c[0].endswith("zone_alarm") for c in m[f"z{k:02d}.zone.sup_req_clg"]["producers"])
        assert any("vav_rh_" in c[0] for c in m[f"z{k:02d}.zone.sup_req_clg"]["consumers"])
        assert m[f"z{k:02d}.vr.vmin_ext"]["default"] in (1, 1.0)
        # the zone-level SystemOK of the room alarms is the box's SystemOK
        assert any("vav_rh_alarms" in c[0] for c in m[f"z{k:02d}.vr.systemok"]["producers"])
        assert any(c[0].endswith("zone_alarm") for c in m[f"z{k:02d}.vr.systemok"]["consumers"])
        # AHU slots are the box's own (already multiplied) request points, one instance each
        assert any("ahu_sp_reset" in c[0] for c in m[f"z{k:02d}.vr.r_p"]["consumers"])
        assert any("ahu_sat_reset" in c[0] for c in m[f"z{k:02d}.vr.r_sat"]["consumers"])
        assert any("g36hw_requests" in c[0] for c in m[f"z{k:02d}.vr.r_hw"]["consumers"])
    # no per-slot multiplier/accumulator in the AHU, no AHU request-hours alarm
    assert "ahu.mult_p1" not in m and "ahu.alm_rh_sp" not in m
    # SystemOK chain: one producer each
    for key in ("ahu.system_ok", "hw.system_ok"):
        assert len(m[key]["producers"]) == 1, key
    assert m["chw.system_ok"]["external"] == "out of scope"
    # un_htg/un_clg: the zones area owns them, the zone-group member reads them
    for k in range(1, 9):
        assert m[f"z{k:02d}.zone.un_htg"]["owners"] and any("zone_group_member" in c[0] for c in m[f"z{k:02d}.zone.un_htg"]["consumers"])
    # the supply fan VFD is bound to the limited speed
    assert any("sys_ahu_glue" in c[0] for c in m["ahu.sf_speed_lim"]["consumers"])
    assert m["ahu.sf_vfd"]["producers"][0][0] == "g36_sys_ahu_glue"


# =================================================================================================
# 4. co-simulation
# =================================================================================================
class SystemSim:
    """One ddcsim per logical device, executed in the order SYS, zones, AHU, plant; interface points are mirrored from the
    device that produces (or owns) them to the other devices after every scan (this models the hand step of POINTS_MAP.md)."""

    def __init__(self, d=SYS_DIR, devices=None):
        m = sysmap(d)
        self.map = m
        self.progdev = {p["name"]: p["device"] for p in m["programs"]}
        by = collections.defaultdict(list)
        for p in m["programs"]:
            by[p["device"]].append(p)
        self.sims = {}
        for dev, ps in by.items():
            if devices and dev not in devices:
                continue
            ps = sorted(ps, key=lambda p: p["order"])
            self.sims[dev] = VSim([f"{d}/{dev}/{p['name']}.spec.json" for p in ps], [f"{d}/{dev}/{p['name']}.points.json" for p in ps], 1.0)
        self.order = [x for x in (["SYS"] + sorted(k for k in self.sims if k.startswith("Z")) + ["AHU1", "HWP1"]) if x in self.sims]
        self.mir = []
        for pt in m["points"]:
            if pt["scope"] != "interface":
                continue
            if pt["producers"]:
                src = self.progdev[pt["producers"][0][0]]
            elif len(pt["owners"]) == 1:
                src = self.progdev[pt["owners"][0][0]]
            else:
                continue
            for dv in pt["devices"]:
                if dv != src and dv in self.sims and src in self.sims:
                    self.mir.append((src, dv, pt["id"]))
        self.forced = {}

    def force(self, dev, canon, val):
        if dev not in self.sims:
            return
        self.forced[(dev, pid(canon))] = val
        self.sims[dev].v[pid(canon)] = float(val)

    def get(self, dev, canon):
        return self.sims[dev].get(pid(canon))

    def step(self, n=1):
        for _ in range(n):
            for dev in self.order:
                for (d, p), v in self.forced.items():
                    if d == dev:
                        self.sims[dev].v[p] = float(v)
                self.sims[dev].scan()
                for (d, p), v in self.forced.items():          # a forced output (operator override model) wins over the program
                    if d == dev:
                        self.sims[dev].v[p] = float(v)
            for s, d, p in self.mir:
                self.sims[d].v[p] = self.sims[s].v.get(p, 0.0)
            for (d, p), v in self.forced.items():
                self.sims[d].v[p] = float(v)


def test_smoke_all_devices_run():
    ss = SystemSim()
    ss.step(60)
    for dev, sim in ss.sims.items():
        for k, v in sim.v.items():
            assert v == v and abs(v) < 1e9, (dev, k, v)


def _occupy(ss):
    ss.force("SYS", "zg.sched_occ", 1)
    ss.force("AHU1", "ahu.sf_status", 1)
    ss.force("AHU1", "ahu.dsp", 100)
    ss.force("AHU1", "ahu.sat", 14)
    for k in range(1, 9):
        ss.force(f"Z{k:02d}", f"z{k:02d}.zone.Tz", 23)
        ss.force(f"Z{k:02d}", f"z{k:02d}.zone.dat", 14)


def test_mode_propagates_group_to_ahu_to_zones():
    ss = SystemSim()
    _occupy(ss)
    ss.step(30)
    assert ss.get("SYS", "zone.mode") == 1                      # group mode: Occupied
    assert ss.get("AHU1", "zone.mode") == 1 and ss.get("Z03", "zone.mode") == 1
    assert ss.get("AHU1", "ahu.f_occ") == 1 and ss.get("AHU1", "ahu.mode") == 1
    assert ss.get("AHU1", "ahu.sf_cmd") == 1 and ss.get("AHU1", "ahu.sf_run") == 1
    assert ss.get("Z05", "ahu.sf_run") == 1                      # the zones see the fan proven ON
    assert ss.get("AHU1", "zg.f_occ") == 1                      # zone-group occupied flag reaches the ventilation slots
    assert ss.get("AHU1", "ahu.sf_vfd") == ss.get("AHU1", "ahu.sf_speed_lim")


def test_request_chains_have_one_application_of_the_multiplier():
    ss = SystemSim()
    _occupy(ss)
    ss.step(10)
    # zone 3 sends 2 static-pressure requests and 3 + 1 hot-water requests (already multiplied in the box)
    ss.force("Z03", "z03.vr.r_p", 2)
    ss.force("Z05", "z05.vr.r_p", 1)
    ss.force("Z03", "z03.vr.r_sat", 3)
    ss.force("Z03", "z03.vr.r_hw", 3)
    ss.force("Z03", "z03.vr.r_hwp", 1)
    ss.step(3)
    assert ss.get("AHU1", "ahu.R_sp") == 3                      # 2 + 1, no second multiplier in the AHU
    assert ss.get("AHU1", "ahu.R_sat") == 3
    r_reset = pid("hw.R_reset")
    r_plant = pid("hw.R_plant")
    assert ss.sims["HWP1"].get(r_reset) >= 3
    assert ss.sims["HWP1"].get(r_plant) >= 1


def test_oa100_flag_from_damper_positions():
    """The glue program alone (the producers of the two damper commands would overwrite forced values in a full scan)."""
    n = "g36_sys_ahu_glue"
    sim = VSim([f"{SYS_DIR}/AHU1/{n}.spec.json"], [f"{SYS_DIR}/AHU1/{n}.points.json"], 1.0)
    eco, ret, o = pid("ahu.eco_damper"), pid("ahu.ret_damper"), pid("ahu.oa100")
    for e, r, want in ((100, 0, 1), (99.5, 0.5, 1), (100, 20, 0), (60, 0, 0), (0, 100, 0), (98, 0, 0)):
        sim.v[eco], sim.v[ret] = e, r
        sim.scan()
        assert sim.get(o) == want, (e, r, sim.get(o))


def test_vfd_binding_follows_airflow_tracking_limit():
    n = "g36_sys_ahu_glue"
    sim = VSim([f"{SYS_DIR}/AHU1/{n}.spec.json"], [f"{SYS_DIR}/AHU1/{n}.points.json"], 1.0)
    for v in (0.0, 37.0, 100.0):
        sim.v[pid("ahu.sf_speed_lim")] = v
        sim.scan()
        assert sim.get(pid("ahu.sf_vfd")) == v
    # and in the full AHU device the limited value is min(command, maximum): ahu_b's own relation
    ss = SystemSim(devices={"AHU1"})
    _occupy(ss)
    ss.force("AHU1", "zone.mode", 1)
    ss.step(30)
    assert ss.get("AHU1", "ahu.sf_run") == 1
    assert ss.get("AHU1", "ahu.sf_vfd") == ss.get("AHU1", "ahu.sf_speed_lim") == min(ss.get("AHU1", "ahu.sf_speed"), ss.get("AHU1", "ahu.sf_speed_max"))


def _zone_alarm_run(tz, scans=800, **forced):
    ss = SystemSim(devices={"Z01"})
    base = {"zone.mode": 1, "ahu.sf_run": 1, "ahu.system_ok": 1, "hw.system_ok": 1, "chw.system_ok": 1, "ahu.sat": 14}
    base.update({k: v for k, v in forced.items() if "." in k and not k.startswith("z01.")})
    for c, v in base.items():
        ss.force("Z01", c, v)
    zone = {"z01.zone.Tz": tz, "z01.vr.systemok": 1, "z01.vr.in_alarm": 0, "z01.zone.dat": 20}
    zone.update({k: v for k, v in forced.items() if k.startswith("z01.")})
    for c, v in zone.items():
        ss.force("Z01", c, v)
    ss.step(scans)
    return {k: ss.get("Z01", f"z01.zone.{k}") for k in ("alm_hi4", "alm_hi3", "alm_lo4", "alm_lo3")}


def test_hierarchical_alarm_suppression_chain_5_1_19():
    """Zone temperature alarms in the assembled zone device: Level 4 at 2 K / Level 3 at 3 K beyond the setpoint after the delay,
    suppressed by the SystemOK flags of their sources (AHU / terminal unit: all; chilled water: high only; hot water: low only)
    and by the terminal unit being in alarm (5.1.19.5, 5.1.19.6 example)."""
    hot = _zone_alarm_run(30.0)
    assert hot["alm_hi4"] == 1 and hot["alm_hi3"] == 1 and hot["alm_lo4"] == 0, hot
    assert _zone_alarm_run(30.0, **{"ahu.system_ok": 0})["alm_hi4"] == 0                 # air-side not OK: all alarms
    assert _zone_alarm_run(30.0, **{"z01.vr.systemok": 0})["alm_hi4"] == 0                # terminal unit not OK: all alarms of the zone
    assert _zone_alarm_run(30.0, **{"z01.vr.in_alarm": 1})["alm_hi4"] == 0                # box in alarm: its zone only
    assert _zone_alarm_run(30.0, **{"chw.system_ok": 0})["alm_hi4"] == 0                  # cooling water not OK: high-temperature alarms
    assert _zone_alarm_run(30.0, **{"hw.system_ok": 0})["alm_hi4"] == 1                   # ... but a heating-water fault leaves them
    cold = _zone_alarm_run(12.0)
    assert cold["alm_lo4"] == 1 and cold["alm_lo3"] == 1 and cold["alm_hi4"] == 0, cold
    assert _zone_alarm_run(12.0, **{"hw.system_ok": 0})["alm_lo4"] == 0                   # heating water not OK: low-temperature alarms
    assert _zone_alarm_run(12.0, **{"chw.system_ok": 0})["alm_lo4"] == 1


def test_zone_group_switch_reaches_every_box():
    """5.4.5: a change of a zone-group commissioning switch is copied into the zone-level switch of every VAV box."""
    ss = SystemSim(devices={"SYS", "Z01", "Z02", "Z08"})
    ss.step(5)
    ss.sims["SYS"].v[pid("zg.ovr_flow")] = 2.0              # operator sets the group switch (an AV owned by g36_zone_group)
    ss.sims["SYS"].v[pid("zg.ovr_htg_off")] = 1.0
    ss.sims["SYS"].v[pid("zg.ovr_damper")] = 1.0
    ss.step(5)
    for k in (1, 2, 8):
        assert ss.get(f"Z{k:02d}", f"z{k:02d}.g36_vav_rh_loops:ovr_damper") == 1.0, k
        assert ss.get(f"Z{k:02d}", f"z{k:02d}.g36_vav_rh_loops:ovr_flow") == 2.0, k
        assert ss.get(f"Z{k:02d}", f"z{k:02d}.g36_vav_rh_loops:ovr_htg_off") == 1.0, k
    ss.sims["SYS"].v[pid("zg.ovr_flow")] = 0.0
    ss.step(5)
    assert ss.get("Z08", "z08.g36_vav_rh_loops:ovr_flow") == 0.0


def test_vmin_comes_from_the_zone_ventilation_program():
    ss = SystemSim()
    _occupy(ss)
    ss.step(40)
    for k in (1, 4):
        z = f"z{k:02d}"
        dev = f"Z{k:02d}"
        assert ss.get(dev, f"{z}.vr.vmin_ext") == 1
        assert abs(ss.get(dev, f"{z}.vr.ep_min") - ss.get(dev, f"{z}.zone.vmin_star")) < 1e-9          # Occupied: endpoint = Vmin* of 5.2
        assert ss.get(dev, f"{z}.vr.ep_min") != ss.get(dev, f"{z}.vr.vmin")                          # not the scheduled Vmin


def _tav_run(order, scans=2400):
    """Generated zone-1 programs `g36_z01_vav_rh_loops` and `g36_z01_zone_tav`, executed in the given order each scan.
    Box model: measured flow = 0.5 x Vcool-max x (previous damper command / 100) (so the damper settles at 13.3 % for Vspt* = 20 L/s)."""
    d = SYS_DIR
    sim = VSim([f"{d}/Z01/{n}.spec.json" for n in order], [f"{d}/Z01/{n}.points.json" for n in order], 1.0)
    P = pid
    for c, v in (("zone.mode", 1), ("ahu.sf_run", 1), ("ahu.sat", 14), ("z01.zone.Tz", 22.5), ("z01.zone.Tclg", 24),
                 ("z01.zone.Thtg", 21), ("z01.zone.dat", 20), ("z01.vr.vmin_ext", 0), ("z01.vr.vmin", 10.0),
                 ("z01.vr.ext_loops", 1), ("z01.zone.loop_c", 0), ("z01.zone.loop_h", 0), ("z01.zone.vcool_max", 300)):
        sim.v[P(c)] = float(v)
    dmp, cl, last = P("z01.zone.damper"), P("z01.zone.tav_closed"), P("z01.zone.tav_last_pos")
    vst, act, vact, vsp = P("z01.zone.vspt_star"), P("z01.zone.tav_active"), P("z01.vr.vact"), P("z01.zone.vspt")
    log = []
    for t in range(scans):
        sim.v[vact] = sim.get(dmp) / 100.0 * 300.0 * 0.5
        sim.scan()
        log.append(dict(t=t, act=sim.get(act), closed=sim.get(cl), damper=sim.get(dmp), last=sim.get(last), vst=sim.get(vst)))
    return log


def _check_tav(log):
    assert any(r["act"] == 1 for r in log), "TAV mode never became active (Vspt 10 < Vm 20 expected)"
    assert any(r["closed"] == 1 for r in log)
    # (1) closed period: damper loop disabled, output 0 (from the 2nd scan: the program order gives a one-scan lag, 200 ms)
    for i, r in enumerate(log):
        if r["closed"] == 1 and i >= 2 and log[i - 1]["closed"] == 1:
            assert r["damper"] == 0.0, r
    # (2) the position held from the previous open period survives into the first scan of the next one ...
    n = 0
    for i in range(1, len(log)):
        if log[i - 1]["closed"] == 1 and log[i]["closed"] == 0 and log[i]["act"] == 1:
            held = log[i - 1]["last"]
            assert held > 10.0, ("no position learned during the open period", log[i - 1])
            assert abs(log[i]["last"] - held) < 1e-9, ("tav_last_pos overwritten in the first open scan", log[i])
            # ... and is re-commanded: damper = held + proportional action on the flow error (flow is 0 after a closed period)
            first_on = next(r for r in log[i:i + 4] if r["damper"] > 0)
            expect = held + first_on["vst"] / 300.0 * 100.0 * 0.5 * 2.0      # integral start + Kp(0.5) x error%, PID 50..100 -> 0..100 % (+ at most one scan of integral action, 0.44 %)
            assert abs(first_on["damper"] - expect) < 0.6, ("damper not re-commanded from the held position", first_on, held, expect)
            n += 1
    assert n >= 2, n


def test_tav_damper_handoff_vav_before_tav():
    """Zone TAV (zones area) + VAV damper loop (VAV area) of the generated/remapped programs. Closed period: damper loop
    disabled, output 0. Re-opening: the damper restarts at the previous open-period position (zone.tav_last_pos)."""
    _check_tav(_tav_run(["g36_z01_vav_rh_loops", "g36_z01_zone_tav"]))


def test_tav_damper_handoff_tav_before_vav():
    """Same, with the opposite program order: the hand-off must not depend on the (unconfirmed) cross-program order."""
    _check_tav(_tav_run(["g36_z01_zone_tav", "g36_z01_vav_rh_loops"]))


def run_all():
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        fn()
        print("PASS", name)
    print(f"{len(tests)} tests passed")


if __name__ == "__main__":
    run_all()
