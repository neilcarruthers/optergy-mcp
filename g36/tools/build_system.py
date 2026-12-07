#!/usr/bin/env python3
"""build_system.py - system-level assembly of the Guideline 36 library (offline only).

Builds the programs of every area ONCE as templates (each area keeps its own registry and tests), then assembles a
JOB (one AHU + N zones + one hot-water plant [+ the site/zone-group supervisor]) with ONE global key map:

  * every shared key (zone.*, vc.*/vr.*, ahu.*, hw.*, chw.*, site.*, zg.*, alarm.*, ...) has exactly one canonical
    point (a key that crosses controllers gets ONE instance number system-wide: the "interface bank");
  * the area-private scratch points of each logical device are numbered in the device's local bank;
  * zone programs are templates stamped per zone (`stamp_zone`): zone k's per-zone keys are `zKK.<key>`;
  * the area programs are re-written with the global instance numbers (spec/points/zip) under importable/system/.

Usage:  python3 tools/build_system.py [--zones N] [--boxes rh,rh,co,...] [--out DIR] [--check-only]
Defaults: 8 reheat zones, output importable/system/.  Nothing here talks to a controller.
"""
import argparse
import collections
import copy
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import g36lib                                   # noqa: E402

# --- additive instrumentation: remember the `share=` key of every point (g36lib.py itself is not modified) ------------
_orig_pt = g36lib.Prog._pt


def _pt(self, role, key, name, unit="", default=None, kind="AV", share=None, note=""):
    r = _orig_pt(self, role, key, name, unit, default, kind, share, note)
    self.points[-1]["share"] = share
    return r


g36lib.Prog._pt = _pt

import prog_general as PG                       # noqa: E402
import prog_zones as PZ                         # noqa: E402
import prog_vav as PV                           # noqa: E402
import prog_ahu_a as PA                         # noqa: E402
import prog_ahu_b as PB                         # noqa: E402
import prog_hwplant as PH                       # noqa: E402

gen = g36lib.gen
MAX_INST = 1999            # Proton "Add" dialog clamp for AV (CONVENTIONS 1); applied to BV as well
IF_START = 100             # interface bank starts here (1-99 reserved)
NZ_MAX = 8                 # zone slots built into ahu_a / ahu_b / g36_zone_group

# ===================================================================================================================
# 1. KEY SCOPES AND ALIASES
# ===================================================================================================================
ZONE_NS = ("zone", "vc", "vr")                       # per-zone namespaces
GROUP_KEYS = {"zone.mode", "zone.dl_level"}          # zone-namespace keys that are zone-GROUP level (one per job)

# One concept, one key.  (area key) -> canonical key.  See INTEGRATION.md section 3.
ALIAS = {
    "ahu.oat": "site.oat",             # general econ_high_limit / ahu_b use ahu.oat, ahu_a/hwplant use site.oat
    "zone.mode1": "zone.mode",         # AHU zone-group slot 1 = the (single) zone group of the job
}
# zone-slot inputs of the AHU programs -> the zone's own point (kind, suffix)
SLOT_RE = re.compile(r"^zone\.(r_p|r_sat|vact)(\d)$")
SLOT_MAP = {"r_p": "r_p", "r_sat": "r_sat", "vact": "vact"}


def is_zone_scoped(key):
    return key.split(".")[0] in ZONE_NS and key not in GROUP_KEYS


# ===================================================================================================================
# 2. TEMPLATES (built once, offline)
# ===================================================================================================================
class Templates:
    def __init__(self, n_zones, oat_sensors=2):
        self.n_zones = n_zones
        self.general = PG.build_general(n_zones=NZ_MAX, oat_sensors=oat_sensors)[1]
        self.zones = PZ.build_all()[1]
        # integration decisions (INTEGRATION.md): single source for duplicated functions, set for the system build only
        saved = dict(PV.SWITCH_DEFAULTS), PA.LOCAL_RH
        PV.SWITCH_DEFAULTS.update(ext_loops=1, ext_sup=1, vmin_ext=1)    # D1 loops, D2 suppression, Vmin from 5.2
        PA.LOCAL_RH = False                                               # D3 multiplier/request-hours live in the VAV box
        try:
            self.vav = {b: PV.build(b)[1] for b in ("co", "rh")}
            self.ahu_a = PA.build()[1]
        finally:
            PV.SWITCH_DEFAULTS.clear()
            PV.SWITCH_DEFAULTS.update(saved[0])
            PA.LOCAL_RH = saved[1]
        self.ahu_b = PB.build(nz=NZ_MAX)[1]
        self.hw = PH.build_all()[1]


def prog_ahu_glue():
    """Integration glue for the AHU device (the only logic this module adds; everything else is the areas' own).
    ahu.oa100 (read by every zone's g36_zone_vent, 5.2.1.3.f): the AHU is supplying 100 % outdoor air = the OA (economizer)
    damper is commanded fully open and the return damper fully closed (the zones area's own definition)."""
    reg = g36lib.Registry(100, 100)
    p = g36lib.Prog(reg, "g36_sys_ahu_glue", "System glue: AHU 100 % outdoor air flag for the zone ventilation programs")
    eco = p.inp("eco", "Economizer OA damper position (commanded)", "%", share="ahu.eco_damper", default=0)
    ret = p.inp("ret", "Return air damper position (commanded)", "%", share="ahu.ret_damper", default=0)
    tol = p.par("tol", "Damper 'fully' open/closed tolerance", "%", 1)
    o = p.out("oa100", "AHU supplying 100 % outdoor air now (OA damper fully open, RA damper fully closed)", "", "BV",
              share="ahu.oa100")
    lo = p.sub("100", tol, label="100 - tolerance")
    op = p.blk("Within", {"High Limit": "1000", "Input": eco, "Low Limit": lo}, label="OA damper >= 100 - tol")
    cl = p.blk("Within", {"High Limit": tol, "Input": ret, "Low Limit": "-1000"}, label="return damper <= tol")
    p.and_(op, cl, out=o, label="ahu.oa100 = OA fully open AND RA fully closed")
    # Supply-fan VFD: ahu_b's 5.16.11.4 limit (ahu.sf_speed_lim = MIN(speed command, airflow-tracking maximum)) is the
    # value that must reach the drive when bp_method = 4. With any other method the maximum is 100 %, so the limited value
    # equals the command: the AO is therefore bound to this single point for every bp_method.
    sfl = p.inp("sfl", "Supply fan speed command after airflow-tracking limit", "%", share="ahu.sf_speed_lim", default=0)
    vfd = p.out("sf_vfd", "Supply fan VFD speed command (bind to the drive AO)", "%", share="ahu.sf_vfd")
    p.xfer(sfl, out=vfd, label="VFD output = ahu.sf_speed_lim (5.16.11.4; equals ahu.sf_speed when bp_method <> 4)")
    return p


class Inst:
    """A program instance in the job: template Prog + where it runs."""

    def __init__(self, tmpl, area, device, zone=None, box=None, name=None, order=0):
        self.tmpl, self.area, self.device, self.zone, self.box = tmpl, area, device, zone, box
        self.name = name or tmpl.name
        self.order = order
        self.canon = {}            # old point id -> canonical id string
        self.prog = None           # re-numbered clone

    def __repr__(self):
        return f"<{self.name}@{self.device}>"


def zname(k, name):
    """Stamped program name: g36_zone_sp -> g36_z01_zone_sp (PT file names: lower case, underscores)."""
    return re.sub(r"^g36(hw)?_", lambda m: f"g36_z{k:02d}_", name, count=1)


# ===================================================================================================================
# 3. ASSEMBLY
# ===================================================================================================================
def stamp_zone(T, k, box, device):
    """Stamp the per-zone template programs for zone k (1-based) with box type 'co' or 'rh' on `device`.
    Zone k's per-zone keys become `zKK.<key>`; instance numbers are assigned later from the device banks / the
    zone's interface block, so two zones never share a number even when they sit on the same device."""
    out = []
    for key, p in T.zones.items():
        out.append(Inst(p, "zones", device, k, box, zname(k, p.name)))
    for key in ("loops", "alarms", "requests"):
        p = T.vav[box][key]
        out.append(Inst(p, "vav", device, k, box, zname(k, p.name)))
    out.append(Inst(T.general["zone_group_member"], "general", device, k, box, zname(k, "g36_zone_group_member")))
    return out


def assemble(T, boxes, zone_device=None):
    insts = []
    n = len(boxes)
    zone_device = zone_device or {k: f"Z{k:02d}" for k in range(1, n + 1)}
    insts.append(Inst(T.general["oat_global"], "general", "SYS"))
    insts.append(Inst(T.general["zone_group"], "general", "SYS"))
    for p in T.ahu_a.values():
        insts.append(Inst(p, "ahu_a", "AHU1"))
    for p in T.ahu_b.values():
        insts.append(Inst(p, "ahu_b", "AHU1"))
    insts.append(Inst(prog_ahu_glue(), "system", "AHU1"))
    for p in T.hw.values():
        insts.append(Inst(p, "hwplant", "HWP1"))
    for k, b in enumerate(boxes, 1):
        insts.extend(stamp_zone(T, k, b, zone_device[k]))
    for i, x in enumerate(insts):
        x.order = i
    return insts


# ===================================================================================================================
# 4. CANONICAL KEYS
# ===================================================================================================================
def zkey(k, key):
    return f"z{k:02d}.{key}"


class KeyMap:
    def __init__(self, insts, boxes):
        self.insts, self.boxes = insts, boxes
        self.by_name = {i.name: i for i in insts}

    def box_ns(self, k):
        return "vr" if self.boxes[k - 1] == "rh" else "vc"

    # -- shared keys ----------------------------------------------------------------------------------------------
    def resolve_share(self, share, inst):
        key = ALIAS.get(share, share)
        if key == "site.oat":
            # 5.1.5: the AHU programs use the equipment OAT (designated sensor, else global); the plant uses the global OAT
            return "site.oat_global" if inst.area == "hwplant" else "g36_oat_global:oat_equip"
        if key == "zone.system_ok" and inst.zone is not None:
            return zkey(inst.zone, f"{self.box_ns(inst.zone)}.systemok")    # SystemOK of the zone's terminal unit (VAV area)
        if key == "zone.box_in_alarm" and inst.zone is not None:
            return zkey(inst.zone, f"{self.box_ns(inst.zone)}.in_alarm")
        if key == "zone.dat" and inst.zone is not None and self.boxes[inst.zone - 1] == "co":
            return "ahu.sat"                           # cooling-only box has no DAT sensor: DAT = AHU supply air temperature
        m = SLOT_RE.match(key)
        if m:                                          # AHU slot N of the zone data
            what, n = m.group(1), int(m.group(2))
            if n > len(self.boxes):
                return f"unused_slot.{key}"
            return zkey(n, f"{self.box_ns(n)}.{SLOT_MAP[what]}")
        m = re.match(r"^zone\.mode([2-4])$", key)
        if m:
            return f"unused_slot.{key}"                # zone-group slots 2..4: no further zone groups in the job
        if is_zone_scoped(key) and inst.zone is not None:
            return zkey(inst.zone, key)
        if is_zone_scoped(key):
            return f"unscoped.{key}"                   # a non-zone program referencing a per-zone key: wire it!
        return key

    # -- private slot inputs wired to other programs' points -------------------------------------------------------
    def wire(self, inst, pt):
        n, key = inst.tmpl.name, pt["key"]
        if n == "g36_ahub_vent":
            m = re.match(r"^z(\d)_(occ|vbza_n|vbza|vbzp|voz|vpz|abs|des|varea)$", key)
            if m:
                z, f = int(m.group(1)), m.group(2)
                if z > len(self.boxes):
                    return f"unused_slot.{n}:{key}"
                return {"occ": "zg.f_occ", "vbza_n": zkey(z, "zone.vbza_nom"), "vbza": zkey(z, "zone.vbza_star"),
                        "vbzp": zkey(z, "zone.vbzp_star"), "voz": zkey(z, "zone.voz"), "vpz": zkey(z, f"{self.box_ns(z)}.vact"),
                        "abs": zkey(z, "zone.abs_oa_min"), "des": zkey(z, "zone.des_oa_min"),
                        "varea": zkey(z, "zone.varea_min")}[f]
        if n == "g36_ahub_vent":
            m = re.match(r"^z(\d)_co2$", key)
            if m:
                return zkey(int(m.group(1)), "zone.co2_loop") if int(m.group(1)) <= len(self.boxes) else f"unused_slot.{n}:{key}"
        if n == "g36_oat_global":
            m = re.match(r"^oat_(fan|occ)(\d)$", key)
            if m and m.group(2) == "1":
                return "ahu.sf_run" if m.group(1) == "fan" else "ahu.f_occ"
        if n == "g36_zone_group":
            m = re.match(r"^(en|below|sbclr|fzb|fzclr|suab|suclr|suval|tz_en|uh_en|tz_su|uc_su|ovr|wu|cd)(\d)$", key)
            if m and int(m.group(2)) <= len(self.boxes):
                f, z = m.group(1), int(m.group(2))
                src = {"en": "en", "wu": "wu_min", "cd": "cd_min"}.get(f, "c_" + f)
                return f"z{z:02d}.g36_zone_group_member:{src}"
            if m:
                return f"unused_slot.{n}:{key}"
        if n == "g36hw_requests" or pt.get("share", "") and pt["share"].startswith("hw.rq_"):
            m = re.match(r"^hw\.rq_(reset|plant)(\d+)$", pt.get("share") or "")
            if m:
                typ, i = m.group(1), int(m.group(2))
                if i == 1:
                    return "ahu.r_hw" if typ == "reset" else "ahu.r_hw_plant"
                z = i - 1
                if 1 <= z <= len(self.boxes):
                    if self.boxes[z - 1] == "rh":
                        return zkey(z, "vr.r_hw" if typ == "reset" else "vr.r_hwp")
                return f"unused_slot.hw.rq_{typ}{i}"
        return None

    def canon_of(self, inst, pt):
        """returns (canonical key, is_private)"""
        w = self.wire(inst, pt)
        if w:
            return w, False
        if pt.get("share"):
            return self.resolve_share(pt["share"], inst), False
        if inst.zone is not None:                      # private point of a stamped zone program: keep the zone prefix
            return f"z{inst.zone:02d}.{inst.tmpl.name}:{pt['key']}", True
        return f"{inst.name}:{pt['key']}", True

    def build(self):
        for inst in self.insts:
            priv = {}
            for pt in inst.tmpl.points:
                c, is_priv = self.canon_of(inst, pt)
                pid = pt["id"]
                old = inst.canon.get(pid)
                if old and old != c:
                    # the same old id reached under two entries: a shared/wired key beats the private one
                    if priv[pid]:
                        inst.canon[pid], priv[pid] = c, is_priv
                    elif is_priv:
                        pass
                    else:
                        raise RuntimeError(f"{inst.name}: point {pid} has two canonical keys {old} / {c}")
                else:
                    inst.canon[pid], priv[pid] = c, is_priv


# ===================================================================================================================
# 5. POINT TABLE AND NUMBERING
# ===================================================================================================================
class SysPoint:
    def __init__(self, canon, kind):
        self.canon, self.kind = canon, kind
        self.devices, self.producers, self.consumers, self.owners = set(), [], [], []
        self.name = self.unit = ""
        self.default = None
        self.note = ""
        self.inst_no = None
        self.zone = None


def collect_points(km):
    pts = {}
    for inst in km.insts:
        for pt in inst.tmpl.points:
            c = inst.canon[pt["id"]]
            kind = pt["id"].split("-")[0]
            sp = pts.get(c)
            if sp is None:
                sp = pts[c] = SysPoint(c, kind)
                m = re.match(r"^z(\d\d)\.", c)
                if m:
                    sp.zone = int(m.group(1))
            elif sp.kind != kind:
                raise RuntimeError(f"{c}: kind clash {sp.kind} vs {kind} ({inst.name})")
            sp.devices.add(inst.device)
            role = pt["role"].rstrip("*")
            rec = (inst.name, pt["key"])
            if role == "out":
                sp.producers.append(rec)
            elif role == "par":
                sp.owners.append(rec)
            elif role == "in":
                sp.consumers.append(rec)
            # best descriptive metadata: producer > par owner > consumer
            rank = {"out": 3, "par": 2, "in": 1, "scr": 0}[role]
            if rank > getattr(sp, "_rank", -1):
                sp._rank = rank
                sp.name, sp.unit, sp.default, sp.note = pt["name"], pt["unit"], pt["default"], pt.get("note", "")
    return pts


def number_points(pts, boxes):
    """Interface bank (keys on >1 device) first, then each device's local bank. Returns bank description."""
    info = {}
    for kind in ("AV", "BV"):
        iface = [p for p in pts.values() if p.kind == kind and len(p.devices) > 1]
        glob = sorted([p for p in iface if p.zone is None], key=lambda p: p.canon)
        zone_iface = [p for p in iface if p.zone is not None]
        slot_of = lambda c: re.sub(r"^z\d\d\.(?:(?:zone|vc|vr)\.)?", "", c)
        slot_names = sorted({slot_of(p.canon) for p in zone_iface})
        slot_idx = {s: i for i, s in enumerate(slot_names)}
        stride = len(slot_names)
        n = IF_START
        for p in glob:
            p.inst_no = n
            n += 1
        zbase = (n + 9) // 10 * 10
        for p in zone_iface:
            s = slot_of(p.canon)
            p.inst_no = zbase + (p.zone - 1) * stride + slot_idx[s]
        # collisions inside a zone slot (zone.x vs vr.x with the same suffix) -> resolve by a second pass
        seen = {}
        for p in sorted(zone_iface, key=lambda p: (p.zone, p.canon)):
            while p.inst_no in seen:
                p.inst_no += 1
            seen[p.inst_no] = p
        top = max([p.inst_no for p in iface], default=IF_START - 1)
        info[kind] = dict(global_start=IF_START, global_end=IF_START + len(glob) - 1, zone_start=zbase, zone_stride=stride,
                          n_global=len(glob), n_zone_iface=len(zone_iface), top=top)
    local_start = {k: (info[k]["top"] + 50) // 50 * 50 for k in info}
    used = {}
    for kind in ("AV", "BV"):
        by_dev = collections.defaultdict(list)
        for p in pts.values():
            if p.kind == kind and len(p.devices) == 1:
                by_dev[next(iter(p.devices))].append(p)
        for dev, lst in by_dev.items():
            n = local_start[kind]
            for p in sorted(lst, key=lambda p: p.canon):
                p.inst_no = n
                n += 1
            used[(dev, kind)] = n - 1
        info[kind]["local_start"] = local_start[kind]
    for (dev, kind), top in used.items():
        if top > MAX_INST:
            raise SystemExit(f"device {dev}: {kind} instance {top} > {MAX_INST} (Proton Add-dialog limit). Split the job over more "
                             f"devices (e.g. fewer zones per device: --zone-devices) - see POINTS_MAP.md")
    info["local_top"] = {f"{d}:{k}": v for (d, k), v in used.items()}
    return info


# ===================================================================================================================
# 6. RE-WRITE THE PROGRAMS
# ===================================================================================================================
REF_RE = re.compile(r"^(!?)((?:AV|BV)-\d+)$")


def rewrite(inst, pts):
    p = copy.copy(inst.tmpl)
    mp = {old: f"{old.split('-')[0]}-{pts[c].inst_no}" for old, c in inst.canon.items()}

    def m(v):
        mm = REF_RE.match(str(v))
        return (mm.group(1) + mp[mm.group(2)]) if mm else v

    blocks = []
    for pg, b in inst.tmpl.blocks:
        nb = dict(b)
        if "point" in nb:
            nb["point"] = m(nb["point"])
        if "inputs" in nb:
            nb["inputs"] = {k: m(v) for k, v in nb["inputs"].items()}
        if "outputs" in nb:
            nb["outputs"] = {k: m(v) for k, v in nb["outputs"].items()}
        blocks.append((pg, nb))
    seen, points = set(), []
    for pt in inst.tmpl.points:
        q = dict(pt)
        q["id"] = mp[pt["id"]]
        q["canon"] = inst.canon[pt["id"]]
        points.append(q)
    p.blocks, p.points = blocks, points
    p.name = inst.name
    p.local = {k: (mp.get(v, v) if isinstance(v, str) else v) for k, v in inst.tmpl.local.items()}
    inst.prog = p
    return p


# ===================================================================================================================
# 7. EXTERNAL (non-program) SOURCES  -  declared, never silently defaulted
# ===================================================================================================================
# (regex on the canonical key, class, description).  A shared IN with no producing program must match one of these,
# otherwise tools/check_interfaces.py reports it as an unproduced input.
EXTERNAL = [
    # ---- zone (one set per zone) ----
    (r"^z\d\d\.zone\.(Tz|dat|co2)$", "physical AI", "zone temperature / box discharge air temperature / zone CO2 sensor"),
    (r"^z\d\d\.(zone\.(win_open|populated)|zone\.maint)$", "physical BI", "window switch / occupancy sensor / maintenance switch (hardwired DI or BAS point)"),
    (r"^z\d\d\.v[cr]\.vact$", "physical AI", "VAV box discharge airflow (velocity-pressure transducer, AI)"),
    (r"^z\d\d\.g36_zone_sp:(adj_clg|adj_htg|adj_sgl)$", "physical AI", "thermostat local setpoint adjustment (offset, K)"),
    (r"^z\d\d\.g36_zone_sp:ovr_btn$", "physical BI", "thermostat override button"),
    # ---- zone group / site ----
    (r"^zg\.(t_next|sched_occ)$", "schedule", "Optergy schedule (Time to Next Start / occupied) - units of Time-to-Next-Start UNCONFIRMED"),
    (r"^zg\.occ_override$", "operator", "occupant override system request"),
    (r"^g36_zone_group:fz_ack$", "operator", "alarm acknowledge"),
    (r"^g36_oat_global:oat_t\d$", "physical AI", "outdoor air temperature sensor"),
    (r"^g36_oat_global:oat_ok\d$", "physical BI", "OAT sensor health (sensor fault status, default healthy)"),
    (r"^g36_oat_global:oat_(fan|occ|eco)\d$", "optional", "only used when a sensor is flagged as an AHU intake sensor (oat_intake = 1, default 0); wire to that AHU"),
    (r"^site\.oa_h$", "physical AI", "outdoor air enthalpy (Enthalpy block / humidity+temperature sensor pair; block units UNCONFIRMED)"),
    (r"^unused_slot\.", "unused slot", "slot of a fixed-size interface with no source in this job; keeps its default (zone-group modes 2-4: 6 = Unoccupied; hot-water request slots: 0)"),
    # ---- AHU (physical field points of the 4.6 point list and the options of 5.16) ----
    (r"^ahu\.(sat|dsp|mat|rat|ccet|cclt|hcet|hclt|filter_dp|oa_flow|oa_dp|rf_flow|rf_dsp|sf_flow_afms|bldg_dp1|bldg_dp2)$", "physical AI", "AHU analog field input (Section 4.6 / 4.x point list)"),
    (r"^ahu\.ra_h$", "physical AI", "return air enthalpy (Enthalpy block; units UNCONFIRMED)"),
    (r"^ahu\.(sf_status|rf_status|rlf_status1|rlf_status2|fz_stat)$", "physical BI", "AHU fan status / freezestat"),
    (r"^ahu\.(alm_ack|fz_reset|rlf_rt_reset|rh_reset|fdd_test|maint|maint_daily|cx_hw_open|cx_hw_closed|cx_chw_open|cx_chw_closed)$",
     "operator", "operator command / commissioning override / Schedule pulse"),
    (r"^chw\.system_ok$", "out of scope", "no chilled-water plant in scope: wire to the CHW plant's SystemOK if one exists (initial value TRUE)"),
    # ---- hot-water plant physical points (Section 4.11) ----
    (r"^hw\.(bflow\d|bret\d|bt\d|dp\d|dp_r\d|dp_local|flow_p|flow_s|gas_rate|gauge|hwrt|hwst|shwrt|shwst|t_ent|t_nc_up|t_sec_dec|dec_flow|byp_fb)$", "physical AI", "hot-water plant analog field input (Section 4.11)"),
    (r"^hw\.(b_alm\d|bp_st\d|bv_clsd\d|bv_open\d|pp_st\d|sp_st\d|ma_lo_\w+)$", "physical BI", "hot-water plant status / alarm / end-switch / AI-diagnostic input"),
    (r"^hw\.(flt_reset|mnt_ack|stat_reset|stat_year_roll|afdd_test|afdd_maint)$", "operator", "operator command"),
]


def external_class(canon):
    for rx, cls, desc in EXTERNAL:
        if re.search(rx, canon):
            return cls, desc
    return None


# ===================================================================================================================
# 8. JOB
# ===================================================================================================================
class Job:
    pass


def build_job(boxes=None, zones=8, zone_device=None, oat_sensors=2):
    boxes = boxes or ["rh"] * zones
    if len(boxes) > NZ_MAX:
        raise SystemExit(f"{len(boxes)} zones > {NZ_MAX} zone slots built into ahu_a/ahu_b/zone_group (see INTEGRATION.md)")
    j = Job()
    j.boxes = boxes
    j.T = Templates(len(boxes), oat_sensors)
    j.insts = assemble(j.T, boxes, zone_device)
    j.km = KeyMap(j.insts, boxes)
    j.km.build()
    j.pts = collect_points(j.km)
    j.bank = number_points(j.pts, boxes)
    for inst in j.insts:
        rewrite(inst, j.pts)
    return j


def device_usage(j):
    use = collections.defaultdict(lambda: collections.Counter())
    for p in j.pts.values():
        for d in p.devices:
            use[d][p.kind] += 1
    return use


def write_job(j, out):
    os.makedirs(out, exist_ok=True)
    prog_rows = []
    for inst in j.insts:
        d = os.path.join(out, inst.device)
        errs, warns = inst.prog.build_zip(d)
        nb = sum(1 for _, b in inst.prog.blocks if b["type"] not in ("Input", "Output", "Comment"))
        dec = gen.decode_zip(os.path.join(d, inst.name + ".zip"))
        derr, _ = gen.validate(dec)
        prog_rows.append(dict(name=inst.name, template=inst.tmpl.name, area=inst.area, device=inst.device, zone=inst.zone,
                              box=inst.box, order=inst.order, blocks=nb, points=len(inst.prog.points),
                              validator_errors=len(errs), roundtrip_errors=len(derr), warnings=len(warns),
                              lag_warnings=sum(1 for w in warns if "one-scan lag" in w),
                              file=f"{inst.device}/{inst.name}.zip"))
    pts = []
    for c, p in sorted(j.pts.items(), key=lambda kv: (kv[1].kind, kv[1].inst_no or 0)):
        ext = external_class(c)
        pts.append(dict(canon=c, id=f"{p.kind}-{p.inst_no}", kind=p.kind, devices=sorted(p.devices), name=p.name, unit=p.unit,
                        default=p.default, producers=p.producers, owners=p.owners, consumers=p.consumers,
                        external=ext[0] if ext else None, external_note=ext[1] if ext else None, zone=p.zone,
                        scope="interface" if len(p.devices) > 1 else "local"))
    json.dump(dict(boxes=j.boxes, banks=j.bank, programs=prog_rows, points=pts, external_rules=[list(e) for e in EXTERNAL]),
              open(os.path.join(out, "system_map.json"), "w"), indent=1, default=str)
    return prog_rows, pts


def device_of(j):
    return {i.name: i.device for i in j.insts}


def point_rows(j):
    """One row per (device, object): what must exist on each logical device."""
    dev = device_of(j)
    rows = []
    for c, p in sorted(j.pts.items(), key=lambda kv: (kv[1].kind, kv[1].inst_no)):
        pdev = {dev[n] for n, _ in p.producers} | {dev[n] for n, _ in p.owners}
        ext = external_class(c)
        for d in sorted(p.devices):
            if pdev:
                role = ("owner/producer" if d in pdev else "mirror of the producer's value (hand step: remote read/Transfer)")
            elif ext:
                role = f"external: {ext[0]}"
            else:
                role = "scratch/private" if len(p.devices) == 1 else "shared"
            rows.append(dict(device=d, point=f"{p.kind}-{p.inst_no}", scope="interface" if len(p.devices) > 1 else "local",
                             key=c, name=p.name, unit=p.unit, default="" if p.default is None else p.default, role=role,
                             producers=";".join(sorted({n for n, _ in p.producers} | {n for n, _ in p.owners})),
                             n_consumers=len({n for n, _ in p.consumers})))
    return rows


def write_points_csv(j, path):
    rows = point_rows(j)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Device", "Point", "Scope", "Key", "Name", "Units", "Default", "Role on this device", "Producer / owner program(s)",
                    "Consumer programs"])
        for r in sorted(rows, key=lambda r: (r["device"], r["point"][:2], int(r["point"][3:]))):
            w.writerow([r["device"], r["point"], r["scope"], r["key"], r["name"], r["unit"], r["default"], r["role"], r["producers"],
                        r["n_consumers"]])
    return rows


def job_counts(j, prog_rows=None):
    use = device_usage(j)
    devs = {}
    for inst in j.insts:
        d = devs.setdefault(inst.device, dict(programs=0, blocks=0))
        d["programs"] += 1
        d["blocks"] += sum(1 for _, b in inst.prog.blocks if b["type"] not in ("Input", "Output", "Comment"))
    for d, v in devs.items():
        v["AV"], v["BV"] = use[d]["AV"], use[d]["BV"]
        v["AV_top"] = j.bank["local_top"].get(f"{d}:AV", 0)
        v["BV_top"] = j.bank["local_top"].get(f"{d}:BV", 0)
    tot = dict(programs=len(j.insts), blocks=sum(v["blocks"] for v in devs.values()),
               objects_AV=sum(v["AV"] for v in devs.values()), objects_BV=sum(v["BV"] for v in devs.values()),
               distinct_points=len(j.pts), interface_points=sum(1 for p in j.pts.values() if len(p.devices) > 1))
    return devs, tot


def write_manifest(j, out, prog_rows):
    devs, tot = job_counts(j)
    json.dump(dict(generated_by="tools/build_system.py", note="offline; nothing here was imported on a controller",
                   boxes=j.boxes, banks=j.bank, devices=devs, totals=tot, programs=prog_rows),
              open(os.path.join(out, "manifest.json"), "w"), indent=1, default=str)
    return devs, tot


def write_points_map(j, path, prog_rows):
    devs, tot = job_counts(j)
    dev = device_of(j)
    bank = j.bank
    L = []
    w = L.append
    w("# POINTS_MAP - global point numbering of the Guideline 36 system build")
    w("")
    w("Generated by `tools/build_system.py` (do not edit; re-run it). Authoritative lists: `POINTS.csv` (every object to create, per device), "
      "`importable/system/system_map.json` (key map, producers, consumers, external classes) and `importable/system/manifest.json` (programs). "
      "**Nothing here has been imported into or created on a controller.**")
    w("")
    w("## 1. Scheme")
    w("")
    w("* The system is split into **logical devices** (Optergy controllers, or banks on one controller): `SYS` (site / zone-group supervisor), `AHU1`, `HWP1` "
      "(hot-water plant) and one `Znn` per zone (default). Every device is its own AV/BV number space, **AV and BV instances 1-1999** (the Proton Add-dialog "
      "limit of CONVENTIONS.md section 1). 1-99 are left free.")
    w("* **Interface bank** = every key that exists on more than one device (producer plus mirrors). It has **one instance number system-wide**, the same on every "
      "device that holds it. Layout (identical for AV and BV): global keys from 100, then one block per zone.")
    w("* **Local bank** = everything else (scratch, parameters and shared keys that only one device uses). It starts above the interface bank "
      f"(**AV {bank['AV']['local_start']}, BV {bank['BV']['local_start']}**) on every device and is allocated in order of the canonical key, so a re-build gives the "
      "same numbers.")
    w("* A key is **global** (one point for the job) unless it belongs to a zone (`zone.*`, `vc.*`, `vr.*` and the private points of the stamped zone "
      "programs); zone k's points are called `zKK.<key>`. `zone.mode`, `zone.dl_level` and everything under `ahu.* hw.* chw.* site.* zg.* alarm.* tr.* rc.*` are global.")
    w("* Several shared keys of the areas are the **same concept under two names**; the build maps them to one point (INTEGRATION.md section 3): "
      "`ahu.oat` = `site.oat` = the equipment OAT of `g36_oat_global` (AHU) / `site.oat_global` (plant); `zone.modeN`(group slot 1) = `zone.mode`; "
      "`zone.r_pN`, `zone.r_satN`, `zone.vactN` (AHU zone slots) = zone N's `vr.r_p`, `vr.r_sat`, `vr.vact`; `hw.rq_reset/rq_plantN` = the AHU or the reheat "
      "boxes' `r_hw`, `r_hwp`; `zone.system_ok` = the box's `systemok`; `zone.box_in_alarm` = `in_alarm`.")
    w("* Cross-controller reads are **mirrors** (CONVENTIONS section 3: the generator has no verified encoding for `<dev>:AV-n`): the mirror point exists on the "
      "consuming device with the producer's number; the hand step is to re-point it (remote read / Transfer Data) in PT. `tests/test_system.py` models this with a "
      "copy after every scan.")
    w("")
    w("## 2. Size of the reference job (1 AHU, 8 reheat zones, 1 hot-water plant)")
    w("")
    w(f"**{tot['programs']} programs** ({sum(1 for r in prog_rows if r['area']=='general')} general-area, "
      f"{sum(1 for r in prog_rows if r['area']=='zones')} zone, {sum(1 for r in prog_rows if r['area']=='vav')} VAV, "
      f"{sum(1 for r in prog_rows if r['area']=='ahu_a')} ahu_a, {sum(1 for r in prog_rows if r['area']=='ahu_b')} ahu_b, "
      f"{sum(1 for r in prog_rows if r['area']=='hwplant')} hot-water plant, {sum(1 for r in prog_rows if r['area']=='system')} integration glue) on "
      f"{len(devs)} logical devices, **{tot['blocks']:,} logic blocks**, **{tot['distinct_points']:,} distinct points** "
      f"({tot['interface_points']} of them cross-device interface points); counted as objects to create on the devices (mirrors counted once per device): "
      f"**{tot['objects_AV']:,} AV + {tot['objects_BV']:,} BV**.")
    w("")
    w("| Device | Programs | Logic blocks | AV objects | BV objects | highest AV | highest BV |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for d, v in sorted(devs.items(), key=lambda kv: (kv[0][0] != "S", kv[0][:2] != "AH", kv[0][:2] != "HW", kv[0])):
        w(f"| {d} | {v['programs']} | {v['blocks']:,} | {v['AV']:,} | {v['BV']:,} | {v['AV_top']} | {v['BV_top']} |")
    w("")
    z1 = devs.get("Z01", {})
    w(f"Per zone: {z1.get('programs', 0)} programs (5 zone + 3 VAV + 1 zone-group member), {z1.get('blocks', 0)} logic blocks, {z1.get('AV', 0)} AV + {z1.get('BV', 0)} BV objects "
      "on its device (reheat box shown; a cooling-only box is smaller, `--boxes co,...`). The AHU device carries 13 programs (ahu_a 3, ahu_b 9, glue 1), the plant 11, the supervisor 2.")
    w("")
    ext = collections.Counter()
    for c, p in j.pts.items():
        e = external_class(c)
        if e and (p.consumers and not p.producers and not p.owners):
            ext[e[0]] += 1
    w("External sources the commissioning technician has to provide (none is produced by a program): " +
      ", ".join(f"{n} x {k}" for k, n in ext.most_common()) + ". They are listed per device in `POINTS.csv` (Role = `external: ...`).")
    w("")
    w("## 3. Interface bank")
    w("")
    for kind in ("AV", "BV"):
        b = bank[kind]
        w(f"**{kind}**: global keys {b['global_start']}-{b['global_end']} ({b['n_global']}); zone blocks start at {b['zone_start']}, stride {b['zone_stride']} "
          f"(zone k, slot s: `{kind}-{{{b['zone_start']} + (k-1) x {b['zone_stride']} + s}}`); top of the bank {b['top']}; local bank from {b['local_start']}.")
        w("")
    w("### 3.1 Global interface points")
    w("")
    w("| Point | Key | Name | Unit | Produced by | On devices |")
    w("|---|---|---|---|---|---|")
    for c, p in sorted(j.pts.items(), key=lambda kv: (kv[1].kind, kv[1].inst_no)):
        if len(p.devices) > 1 and p.zone is None:
            pr = sorted({n for n, _ in p.producers} | {n for n, _ in p.owners})
            prod = (", ".join(pr) if len(pr) <= 2 else f"{len(pr)} programs (parameter: set the same value on every device)") or (external_class(c) or ("?",))[0]
            devs_ = sorted(p.devices)
            w(f"| {p.kind}-{p.inst_no} | `{c}` | {p.name} | {p.unit} | {prod} | {', '.join(devs_) if len(devs_) <= 4 else str(len(devs_)) + ' devices'} |")
    w("")
    w("### 3.2 Zone interface slots (zone 1 shown; zone k adds (k-1) x stride)")
    w("")
    w("| Point (zone 1) | Key | Name | Unit | Produced by |")
    w("|---|---|---|---|---|")
    for c, p in sorted(j.pts.items(), key=lambda kv: (kv[1].kind, kv[1].inst_no)):
        if len(p.devices) > 1 and p.zone == 1:
            prod = ", ".join(sorted({n for n, _ in p.producers} | {n for n, _ in p.owners})) or (external_class(c) or ("?",))[0]
            w(f"| {p.kind}-{p.inst_no} | `{c}` | {p.name} | {p.unit} | {prod} |")
    w("")
    w("## 4. Stamping zones")
    w("")
    w("`python3 tools/build_system.py --zones N [--boxes rh,co,...] [--zone-devices 1:Z01,2:Z01,3:Z02] [--oat-sensors 2]`")
    w("")
    w("* `stamp_zone(templates, k, box, device)` (in `tools/build_system.py`) copies the nine per-zone programs for zone k: the program names become `g36_zKK_<name>`, the "
      "zone's keys `zKK.<key>`, and the numbers come from the zone's block of the interface bank and from the device's local bank, so **two zones never share a "
      "number even on the same device**.")
    w("* One zone per device is the default. Zones can share a device with `--zone-devices`; the build stops with an error when a device would pass AV/BV 1999. "
      "A reheat zone needs about 465 AV / 330 BV local numbers: **3 reheat zones (or 4 cooling-only zones) per device**.")
    w("* The AHU programs, the zone-group program and the plant request slots are built with **8 zone slots** (ahu_a `NZ`, `g36_zone_group` slots, `g36_ahub_vent` slots, "
      "16 plant request slots): more than 8 zones per AHU is refused. Fewer zones leave the unused slots at their declared defaults (`unused_slot.*` externals).")
    w("* Cooling-only boxes use the `vc.*` programs; their unused hot-water request slots stay 0 and their DAT is the AHU supply-air temperature.")
    w("")
    w("## 5. Demo controller caution")
    w("")
    w("The Add dialog of the demo (zzd_energy) accepts AV up to 1999 and that device already uses AV 1000-1046 and 1501-1543 (CONVENTIONS section 1). This scheme "
      "uses 100-1999 and therefore **needs a clean device**; it cannot share the demo's Local Device. On a P864 the DDC-use range is AV 1-5000 and AV/BV 5000-5087 is "
      "reserved for the VAV app; confirm the firmware before keeping the 100 band (CONVENTIONS section 3).")
    open(path, "w").write("\n".join(L) + "\n")


def write_glue_spec(path):
    p = prog_ahu_glue()
    L = ["# Program spec: g36_sys_ahu_glue (system integration glue, AHU device)", "",
         "Added by the integration step (INTEGRATION.md D10, D11); not a clause of Guideline 36 by itself. **Offline only, never imported.**", "",
         "## Purpose", "",
         "1. `ahu.oa100` (read by every zone's `g36_zone_vent`, 5.2.1.3.f): the AHU supplies 100 % outdoor air = OA (economizer) damper commanded >= 100 - tol and return damper <= tol "
         "(tol = 1 %, a parameter).",
         "2. `ahu.sf_vfd`: the value to bind to the supply-fan VFD analog output. It copies `ahu.sf_speed_lim` = MIN(speed command, maximum speed) of 5.16.11.4. With any "
         "`bp_method` other than 4 the maximum speed is 100 %, so the value equals `ahu.sf_speed`; binding the AO to this one point is correct for every method.", "",
         "## Point schedule (instance numbers are those of the standalone template; the system build re-numbers them)", "", p.point_table(), "",
         "## Block table", "", p.block_table(), ""]
    open(path, "w").write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--zones", type=int, default=8)
    ap.add_argument("--boxes", default=None, help="comma list of rh/co per zone (default all rh)")
    ap.add_argument("--out", default=os.path.join(ROOT, "importable", "system"))
    ap.add_argument("--zone-devices", default=None, help='zone->device map, e.g. "1:Z01,2:Z01,3:Z02" (default: one device per zone)')
    ap.add_argument("--oat-sensors", type=int, default=2)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    boxes = a.boxes.split(",") if a.boxes else None
    zd = None
    if a.zone_devices:
        zd = {int(k): v for k, v in (kv.split(":") for kv in a.zone_devices.split(","))}
    j = build_job(boxes, a.zones, zd, a.oat_sensors)
    if not a.no_write:
        prog_rows, _ = write_job(j, a.out)
        devs, tot = write_manifest(j, a.out, prog_rows)
        if os.path.abspath(a.out) == os.path.join(ROOT, "importable", "system"):      # the top-level documents describe the default job only
            write_points_csv(j, os.path.join(ROOT, "POINTS.csv"))
            write_points_map(j, os.path.join(ROOT, "POINTS_MAP.md"), prog_rows)
            write_glue_spec(os.path.join(ROOT, "specs", "system_glue.md"))
        else:
            write_points_csv(j, os.path.join(a.out, "POINTS.csv"))
            write_points_map(j, os.path.join(a.out, "POINTS_MAP.md"), prog_rows)
        bad = [r for r in prog_rows if r["validator_errors"] or r["roundtrip_errors"]]
        print(f"{tot['programs']} programs on {len(devs)} devices, {tot['blocks']} logic blocks, {tot['objects_AV']} AV + "
              f"{tot['objects_BV']} BV objects ({tot['distinct_points']} distinct points, {tot['interface_points']} cross-device); "
              f"validator errors: {sum(r['validator_errors'] for r in prog_rows)}, round-trip errors: {sum(r['roundtrip_errors'] for r in prog_rows)}")
        if bad:
            raise SystemExit("validator errors in: " + ", ".join(r["name"] for r in bad))
    return j


if __name__ == "__main__":
    main()
