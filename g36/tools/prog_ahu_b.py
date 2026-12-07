"""
prog_ahu_b.py - ASHRAE Guideline 36-2021, 5.16 Multiple-Zone VAV AHU, SECOND HALF (area `ahu_b`).

Clauses covered (printed page numbers of the standard): 5.16.2.1 + 5.16.2.3 (SAT loop and damper/coil mapping, p.110-114),
5.16.3 (outdoor air setpoints, p.115-116), 5.16.4-5.16.6 (minimum OA control, p.117-125), 5.16.8-5.16.11 (relief / return fan,
p.126-130), 5.16.12 (freeze protection, p.130-132), 5.16.13 (alarms, p.132), 5.16.14 (AFDD, p.132-143), 5.16.15-5.16.16
(commissioning overrides, plant requests, p.143-144), with 5.1.5, 5.1.12, 5.1.14.2, 5.1.15.3, 5.1.17, 5.1.19 and Section 3
(3.1.4, 3.2.1) values they depend on.

Written against tools/g36lib.py (ONLY block types in the plugin generator catalogue). Nothing here talks to a controller.
Programs (execution order recommended, see interfaces/ahu_b.md):
  g36_ahub_vent    5.16.3 / 5.16.4.1-2 / 5.16.5.1-2 / 5.16.6.1-2  outdoor air setpoints, zone aggregation
  g36_ahub_econ    5.1.17 economizer high limit (+ 5.1.5.1 OAT validity)
  g36_ahub_freeze  5.16.12 three-stage freeze protection
  g36_ahub_minoa   5.16.4.3-4, 5.16.5.3-4, 5.16.6.3 minimum OA control
  g36_ahub_map     5.16.2.1, 5.16.2.3, 5.16.15 SAT loop, coil/damper mapping, arbitration
  g36_ahub_bp      5.16.8-5.16.11 building pressure / relief / return fan
  g36_ahub_req     5.16.16 plant requests, 5.1.14.2 multiplier + request-hours
  g36_ahub_alarm   5.16.13 alarms, 5.1.12 alarm machinery, 5.1.19 hierarchical suppression, SystemOK
  g36_ahub_afdd    5.16.14 automatic fault detection and diagnostics
"""
import os
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from g36lib import Registry, Prog  # noqa: E402
from prog_ahu_a import IFACE as IFA, seed as seed_a, I as IA, P as PA  # noqa: E402  (fixed shared points owned by ahu_a)

C = "C"


class BigReg(Registry):
    """Registry without the 1999 clamp (the clamp is reported by usage_report instead)."""

    def alloc(self, kind):
        n = self.next[kind]
        self.next[kind] += 1
        return n


class PB(Prog):
    """Prog with one change: cmp() with no hysteresis (TDB = RDB = 0) is a STATELESS strict 'plus > minus' built from a
    Within block (x <= y, inclusive) and a negated Transfer, so the result never depends on the Comparator's unconfirmed
    behaviour at exact equality (boundary: 'hold' vs 'off'). cmp() with a non-zero deadband is the real Comparator."""

    def cmp(self, plus, minus, tdb="0", rdb="0", **k):
        if str(tdb) == "0" and str(rdb) == "0":
            le_ = self.blk("Within", {"High Limit": str(minus), "Input": str(plus), "Low Limit": "-99999"}, kind="BV",
                           label=(k.get("label") or "x > y") + " (<=)")
            return self.blk("TransferData", ["!" + le_], out=k.get("out"), label=k.get("label"), kind="BV")
        return super().cmp(plus, minus, tdb, rdb, **k)


# ---------------------------------------------------------------------------------------------------------
# helpers (additive, local to this module)
# ---------------------------------------------------------------------------------------------------------
def eq(p, idx, k, label=None):
    """1 when integer-valued point idx == k (Within with High = Low = k)."""
    return p.blk("Within", {"High Limit": str(k), "Input": idx, "Low Limit": str(k)}, label=label or f"== {k}")


def lookup(p, idx, table, label="lookup"):
    """sum(eq(idx,k) * v) over {k: v}."""
    terms = []
    for k, v in table.items():
        if v == 0:
            continue
        terms.append(p.mul(eq(p, idx, k), str(v), label=f"{label} {k}"))
    return p.add(*terms, label=label) if len(terms) > 1 else terms[0]


def any_of(p, idx, ks, label="in set"):
    """1 when idx is any of ks."""
    terms = [eq(p, idx, k, label=f"{label} == {k}") for k in ks]
    return p.or_(*terms, label=label) if len(terms) > 1 else terms[0]


def ge(p, x, y, label=None):
    """x >= y (Within is inclusive)."""
    return p.blk("Within", {"High Limit": "99999", "Input": x, "Low Limit": y}, label=label or "x >= y")


def le(p, x, y, label=None):
    """x <= y (Within is inclusive)."""
    return p.blk("Within", {"High Limit": y, "Input": x, "Low Limit": "-99999"}, label=label or "x <= y")


def pulse(p, period_s, key, label):
    """Self-resetting one-scan pulse every period_s (DOM on its own inverse; one-scan lag is intended)."""
    pv = p._pt("scr", key, label, "", 0, "BV")
    p.dom(period_s, "!" + pv, out=pv, label=label)
    return pv


def pmax(p, *xs, label="max"):
    m = xs[0]
    for x in xs[1:]:
        m = p.mx(m, x, label=label)
    return m


def pmin(p, *xs, label="min"):
    m = xs[0]
    for x in xs[1:]:
        m = p.mn(m, x, label=label)
    return m


def sumn(p, xs, label="sum"):
    """Addition of any number of terms (blocks take 2..16 inputs)."""
    xs = list(xs)
    if len(xs) == 1:
        return xs[0]
    while len(xs) > 16:
        n = -(-len(xs) // 16)                      # number of groups
        size = -(-len(xs) // n)                    # even groups of <=16
        xs = [p.add(*g, label=f"{label} part") if len(g) > 1 else g[0]
              for g in (xs[i:i + size] for i in range(0, len(xs), size))]
    return p.add(*xs, label=label)


def window_avg(p, x, n, pulse_pt, reset, key, label):
    """Sliding-window average: n samples taken on pulse_pt (shift register of Switch blocks), all samples
    pre-loaded with x while reset is true. Stage k holds sample k; stage 1 is the newest. Returns the average."""
    stages = []
    for k in range(n, 0, -1):          # oldest first so each stage reads its neighbour's OLD value
        pt = p._pt("scr", f"{key}_s{k}", f"{label} sample {k}", "", 0, "AV")
        stages.append((k, pt))
    prev = {k: pt for k, pt in stages}
    for k, pt in stages:
        src = x if k == 1 else prev[k - 1]
        hold = p.sw(pulse_pt, src, pt, label=f"{label} shift {k}")
        p.sw(reset, x, hold, out=pt, label=f"{label} preload {k}")
    tot = sumn(p, [prev[k] for k in range(1, n + 1)], label=f"{label} sum")
    return p.div(tot, str(n), label=f"{label} average")


def loop(p, key, *, en, pv, sp, direct, kp, ki, init, label):
    """Optergy PID idiom (CONVENTIONS 6): direct -> output rises when pv > sp. Output 0..100; equals `init`
    (neutral, 5.1.3/5.1.4) when disabled, and the integral is parked so the loop starts from `init` on enable."""
    kig = p.sw(en, ki, "0", label=f"{label} Ki gated")
    try:
        stup = repr(float(init) - 50.0)                       # constant init: no block needed
    except (TypeError, ValueError):
        stup = p.sub(init, "50", label=f"{label} STUP = init-50")
    if direct:
        raw = p.pid(kp, kig, sp, pv, stup=stup, label=f"{label} PID (E = pv - sp)")
    else:
        raw = p.pid(kp, kig, pv, sp, stup=stup, label=f"{label} PID (E = sp - pv)")
    return p.sw(en, raw, init, label=f"{label} output (init when disabled)")


def p_only(p, pv, sp, kp, bias, direct, label):
    """P-only loop, output clamped 0..100: bias + kp*(pv-sp) (direct) or bias + kp*(sp-pv) (reverse)."""
    e = p.sub(pv, sp, label=f"{label} error") if direct else p.sub(sp, pv, label=f"{label} error")
    return p.hll("100", p.add(bias, p.mul(kp, e, label=f"{label} Kp*e"), label=f"{label} bias+Kp*e"), "0",
                 label=f"{label} 0..100")


def cond_alarm(p, key, name, cond, *, level, entry_s, ack, maint, hier_supp="0", never_supp=False,
               exit_s=None, post_s=None, latching=None, entry_pt=None):
    """5.1.12 alarm machinery for one alarm. Returns the ANNOUNCED alarm BV (OUT `key`); the unsuppressed alarm is also
    exported as `<key>_log` (5.1.19: suppressed alarms 'may still be logged').
    entry delay (DOM) -> exit hysteresis (DOB, default 5 s: 5.1.12.3.a) -> post-exit suppression (5.1.12.5: L1 0 min, L2 5 min,
    L3 24 h, L4 7 d) -> maintenance-mode gate (5.1.12.2.a, not L1) and hierarchical gate (5.1.19.5, not for L1 or failure to
    start/stop: 5.1.19.7) -> latching for L1/L2 (5.1.12.4)."""
    post_default = {1: 0, 2: 300, 3: 86400, 4: 604800}[level]
    lat_default = level in (1, 2)
    exit_s = p.par(f"{key}_exit", f"{name} exit hysteresis", "s", 5 if exit_s is None else exit_s)
    post_s = p.par(f"{key}_post", f"{name} post-exit suppression", "s", post_default if post_s is None else post_s)
    entry = entry_pt or p.par(f"{key}_entry", f"{name} entry delay", "s", entry_s)
    sup_pt = p._pt("scr", f"{key}_sup", f"{name} post-exit suppression active", "", 0, "BV")
    armed = p.and_(cond, "!" + sup_pt, label=f"{name} condition armed")
    held = p.dom(entry, armed, label=f"{name} entry delay")
    act = p.dob(exit_s, held, label=f"{name} exit hysteresis")
    tail = p.dob(post_s, act, label=f"{name} post-exit timer")
    p.and_(tail, "!" + act, out=sup_pt, label=f"{name} suppressed after exit")
    log = p.out(f"{key}_log", f"{name} (Level {level}, logged, unsuppressed)", "", "BV", share=f"alarm.ahu_{key}_log")
    p.xfer(act, out=log, label=f"{name} logged")
    gates = []
    if level != 1:
        gates.append("!" + maint)            # 5.1.12.2.a
    if not never_supp and hier_supp != "0":
        gates.append("!" + hier_supp)        # 5.1.19.5
    ann = p.and_(act, *gates, label=f"{name} announced") if gates else act
    lat = p.par(f"{key}_lat", f"{name} latching (1/0)", "", 1 if (lat_default if latching is None else latching) else 0, "BV")
    clr = p.and_(ack, "!" + ann, label=f"{name} acknowledged and cleared")
    latched = p.latch(ann, clr, label=f"{name} latch")
    out = p.out(key, f"{name} (Level {level})", "", "BV", share=f"alarm.ahu_{key}")
    p.sw(lat, latched, ann, out=out, label=f"{name} output (latching switch)")
    return out


def usage_report(reg):
    return {"AV_next": reg.next["AV"], "BV_next": reg.next["BV"]}


# =========================================================================================================
# 1. g36_ahub_vent - outdoor air setpoints (5.16.3) and DP setpoints (5.16.4.1/.2)
# =========================================================================================================
def prog_vent(reg, nz=8):
    p = PB(reg, "g36_ahub_vent", f"G36 5.16.3 minimum outdoor air setpoints (62.1 / Title 24), {nz} zone slots")
    # ---- design inputs (Section 3.1.4.2, 3.2.1.3: no defaults in the standard -> placeholders) --------------
    t24 = p.par("vent_t24", "Ventilation basis (0 = ASHRAE 62.1, 1 = California Title 24)", "", 0, "BV",
                share="ahu.vent_t24", note="3.1.4.2 / 5.16.3 selection (engineer)")
    oactl = p.par("oa_ctl", "Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS)", "", 2,
                  share="ahu.oa_ctl", note="5.16.3 selection; 3.2.1.3")
    desvou = p.par("desvou", "DesVou design uncorrected OA rate", "L/s", 600, note="3.1.4.2.a.1 design value - PLACEHOLDER")
    desvot = p.par("desvot", "DesVot design total OA rate", "L/s", 800, share="ahu.desvot", note="3.1.4.2.a.2 - PLACEHOLDER")
    absoa = p.par("absminoa", "AbsMinOA absolute minimum OA (Title 24)", "L/s", 100, note="3.1.4.2.b.1 - PLACEHOLDER")
    desoa = p.par("desminoa", "DesMinOA design minimum OA (Title 24)", "L/s", 700, note="3.1.4.2.b.2 - PLACEHOLDER")
    desdp = p.par("desmindp", "DesMinDP design min OA damper DP", "Pa", 40, note="3.2.1.3 (TAB) - PLACEHOLDER")
    absdp = p.par("absmindp", "AbsMinDP absolute min OA damper DP (Title 24)", "Pa", 5, note="3.2.1.3.b.1 (TAB) - PLACEHOLDER")
    floor_f = p.par("guard_flow", "Division guard for flows (implementation)", "L/s", 0.1, note="not in standard")
    floor_ev = p.par("guard_ev", "Division guard for Ev (implementation)", "", 0.05, note="not in standard")
    # ---- zone slots ------------------------------------------------------------------------------------------
    S = []
    for i in range(1, nz + 1):
        S.append(dict(
            occ=p.inp(f"z{i}_occ", f"Zone {i} in Occupied Mode (Zone Group occupied)", "", "BV", 0,
                      note="local mirror; re-point to zone program"),
            vbza_n=p.inp(f"z{i}_vbza_n", f"Zone {i} Vbz-A nominal", "L/s", default=0),
            vbza=p.inp(f"z{i}_vbza", f"Zone {i} Vbz-A*", "L/s", default=0),
            vbzp=p.inp(f"z{i}_vbzp", f"Zone {i} Vbz-P*", "L/s", default=0),
            voz=p.inp(f"z{i}_voz", f"Zone {i} Voz", "L/s", default=0),
            vpz=p.inp(f"z{i}_vpz", f"Zone {i} primary airflow Vpz", "L/s", default=0),
            absz=p.inp(f"z{i}_abs", f"Zone {i} Zone-Abs-OA-min", "L/s", default=0),
            desz=p.inp(f"z{i}_des", f"Zone {i} Zone-Des-OA-min", "L/s", default=0),
            varea=p.inp(f"z{i}_varea", f"Zone {i} Varea-min", "L/s", default=0),
            co2=p.inp(f"z{i}_co2", f"Zone {i} CO2 control loop signal", "%", default=0),
        ))
    # ---- 5.16.3.1.c-h (ASHRAE 62.1) -------------------------------------------------------------------------
    p.new_page("std62_1")
    t = [p.mul(p.add(s["vbza"], s["vbzp"], label="Vbz-A*+Vbz-P*"), s["occ"], label="x occupied") for s in S]
    vou_raw = sumn(p, t, "sum(Vbz-A*+Vbz-P*) occupied")                                   # 5.16.3.1.c.1
    vou = p.mn(vou_raw, desvou, label="Vou = MIN(DesVou, sum)")
    vps = sumn(p, [p.mul(s["vpz"], s["occ"], label="Vpz x occ") for s in S], "Vps")          # 5.16.3.1.d
    zpz = [p.mul(s["occ"], p.div(s["voz"], p.mx(s["vpz"], floor_f, label="Vpz guard"), label="Voz/Vpz"),
                 label="Zpz (occupied)") for s in S]                                       # 5.16.3.1.e
    zp = pmax(p, *zpz, label="Zp = max(Zpz)")                                              # 5.16.3.1.f
    ev = p.sub(p.add("1", p.div(vou, p.mx(vps, floor_f, label="Vps guard"), label="Vou/Vps"), label="1+Vou/Vps"), zp,
               label="Ev = 1 + Vou/Vps - Zp")                                              # 5.16.3.1.g
    vsp62 = p.mn(p.div(vou, p.mx(ev, floor_ev, label="Ev guard"), label="Vou/Ev"), desvot,
                 label="MinOAsp(62.1) = MIN(Vou/Ev, DesVot)")                              # 5.16.3.1.h
    ev_o = p.out("ev", "System ventilation efficiency Ev", "", share="ahu.ev")
    p.xfer(ev, out=ev_o, label="export Ev")
    vps_o = p.out("vps_occ", "Vps: primary airflow total of Occupied-Mode zones (5.16.3.1.d)", "L/s", share="ahu.vps_occ")
    p.xfer(vps, out=vps_o, label="export Vps")
    # ---- 5.16.3.2 (Title 24) -----------------------------------------------------------------------------------
    p.new_page("title24")
    absz = p.mn(sumn(p, [p.mul(s["absz"], s["occ"], label="Abs x occ") for s in S], "sum Zone-Abs-OA-min occupied"),
                absoa, label="AbsMinOA* = MIN(AbsMinOA, sum)")                             # 5.16.3.2.c.1
    desz = p.mn(sumn(p, [p.mul(s["desz"], s["occ"], label="Des x occ") for s in S], "sum Zone-Des-OA-min occupied"),
                desoa, label="DesMinOA* = MIN(DesMinOA, sum)")                             # 5.16.3.2.c.2
    co2 = pmax(p, *[s["co2"] for s in S], label="highest zone CO2 loop signal")
    co2c = p.hll("100", co2, "50", label="CO2 signal clamp 50..100")
    vsp24 = p.lc2(co2c, absz, "50", desz, "100", label="MinOAsp(T24): AbsMinOA* @50% .. DesMinOA* @100%")  # 5.16.5.2.c
    ratio_a = p.div(absz, p.mx(absoa, floor_f, label="AbsMinOA guard"), label="AbsMinOA*/AbsMinOA")
    ratio_d = p.div(desz, p.mx(desoa, floor_f, label="DesMinOA guard"), label="DesMinOA*/DesMinOA")
    absdpst = p.mul(absdp, p.mul(ratio_a, ratio_a, label="ratio^2"), label="AbsDPsp* = AbsMinDP*(.)^2")  # 5.16.4.2.d
    desdpst = p.mul(desdp, p.mul(ratio_d, ratio_d, label="ratio^2"), label="DesDPsp* = DesMinDP*(.)^2")
    dp24 = p.lc2(co2c, absdpst, "50", desdpst, "100", label="MinDPsp(T24): AbsDPsp* @50% .. DesDPsp* @100%")  # 5.16.4.2.e
    # ---- selection and DP setpoint (5.16.4.1.c) ---------------------------------------------------------------
    p.new_page("select")
    sp = p.out("minoa_sp", "Minimum outdoor airflow setpoint MinOAsp", "L/s", share="ahu.minoa_sp")
    p.sw(t24, vsp24, vsp62, out=sp, label="MinOAsp: Title 24 or 62.1")
    ratio62 = p.div(sp, p.mx(desvot, floor_f, label="DesVot guard"), label="MinOAsp/DesVot")
    dp62 = p.mul(desdp, p.mul(ratio62, ratio62, label="ratio^2"), label="MinDPsp(62.1) = DesMinDP*(MinOAsp/DesVot)^2")
    dsp = p.out("mindp_sp", "Minimum OA damper DP setpoint MinDPsp", "Pa", share="ahu.mindp_sp")
    p.sw(t24, dp24, dp62, out=dsp, label="MinDPsp: Title 24 or 62.1")
    # ---- fractions for return-fan airflow tracking S-R-DIFF* (5.16.11.2) --------------------------------------
    p.new_page("srdiff_fractions")
    na = sumn(p, [p.mul(s["vbza_n"], s["occ"], label="Vbz-A x occ") for s in S], "sum Vbz-A occupied")
    da = sumn(p, [s["vbza_n"] for s in S], "sum Vbz-A all zones")
    fa = p.out("frac_a", "Occupied fraction of area-component OA (62.1)", "", share="ahu.frac_a")
    p.div(na, p.mx(da, floor_f, label="guard"), out=fa, label="sum occupied Vbz-A / sum all Vbz-A")
    nv = sumn(p, [p.mul(s["varea"], s["occ"], label="Varea x occ") for s in S], "sum Varea-min occupied")
    dv = sumn(p, [s["varea"] for s in S], "sum Varea-min all zones")
    fv = p.out("frac_v", "Occupied fraction of Varea-min (Title 24)", "", share="ahu.frac_v")
    p.div(nv, p.mx(dv, floor_f, label="guard"), out=fv, label="sum occupied Varea-min / sum all")
    co2o = p.out("co2_max", "Highest zone CO2 loop signal", "%", share="ahu.co2_max")
    p.xfer(co2, out=co2o, label="export highest CO2 loop")
    return p


# =========================================================================================================
# 2. g36_ahub_econ - economizer high limit (5.1.17), device selection 3.1.4.3, OAT validity 5.1.5.1
# =========================================================================================================
# ASHRAE climate zone codes used by the `cz` parameter: 11=1a 12=1b 21=2a 22=2b 31=3a 32=3b 33=3c 41=4a 42=4b 43=4c
# 51=5a 52=5b 53=5c 61=6a 62=6b 70=7 80=8 ; California climate zones: 1..16
ASH_CZ = {"1a": 11, "1b": 12, "2a": 21, "2b": 22, "3a": 31, "3b": 32, "3c": 33, "4a": 41, "4b": 42, "4c": 43,
          "5a": 51, "5b": 52, "5c": 53, "6a": 61, "6b": 62, "7": 70, "8": 80}
# Table 5.1.17.2 (p.53), SI values as printed
ASH_FIXED_24 = ["1b", "2b", "3b", "3c", "4b", "4c", "5b", "5c", "6b", "7", "8"]
ASH_FIXED_21 = ["5a", "6a"]
ASH_FIXED_18 = ["1a", "2a", "3a", "4a"]
ASH_DIFF_ALLOWED = ["1b", "2b", "3b", "3c", "4b", "4c", "5a", "5b", "5c", "6a", "6b", "7", "8"]
# Table 5.1.17.3 (p.53)
T24_FIXED = {24: [1, 3, 5, 11, 12, 13, 14, 15, 16], 23: [2, 4, 10], 22: [6, 8, 9], 21: [7]}
T24_DIFF_OFFSET = {0: [1, 3, 5, 11, 12, 13, 14, 15, 16], 1: [2, 4, 10], 2: [6, 8, 9], 3: [7]}
# device type codes (3.1.4.3): 1 fixed DB, 2 differential DB, 3 fixed + differential DB, 4 fixed enthalpy + fixed DB,
# 5 differential enthalpy + fixed DB (ASHRAE 90.1 only)


def prog_econ_limit(reg):
    p = PB(reg, "g36_ahub_econ", "G36 5.1.17 economizer high limits (ASHRAE 90.1-2019 / Title 24-2019)")
    sf = IA(p, "ahu.sf_run")
    mode = IA(p, "ahu.mode")
    oat = IA(p, "site.oat")
    rat = p.inp("rat", "Return air temperature", C, "AV", 23, share="ahu.rat")
    oah = p.inp("oa_h", "Outdoor air enthalpy (external Enthalpy block)", "kJ/kg", "AV", 0, share="site.oa_h",
                note="enthalpy block not in catalogue: compute outside (PT Enthalpy) - UNCONFIRMED units")
    rah = p.inp("ra_h", "Return air enthalpy (external Enthalpy block)", "kJ/kg", "AV", 0, share="ahu.ra_h")
    basis = p.par("basis", "Economizer code basis (1 = ASHRAE 90.1-2019, 2 = Title 24-2019)", "", 1, share="ahu.econ_basis",
                  note="3.1.4.3 (engineer)")
    cz = p.par("cz", "Climate zone code (ASHRAE: 11=1a 12=1b ... 70=7 80=8; Title 24: 1..16)", "", 52,
               note="3.1.4.3.a.1 / b.1")
    dev = p.par("dev", "High-limit device (1 fixed DB, 2 diff DB, 3 fixed+diff DB, 4 fixed enth+DB, 5 diff enth+DB)", "", 1,
                share="ahu.econ_dev", note="3.1.4.3.a.2 / b.2")
    rdb = p.par("rdb", "High-limit exit deadband (0 = none, as standard)", "K", 0,
                note="5.1.17 gives no hysteresis; default 0 = literal")
    # --- tables -------------------------------------------------------------------------------------------
    is90 = eq(p, basis, 1, label="basis is 90.1")
    is24 = eq(p, basis, 2, label="basis is Title 24")
    fx90 = sumn(p, [p.mul(eq(p, cz, ASH_CZ[z]), str(v), label=f"CZ {z}") for lst, v in
                   ((ASH_FIXED_24, 24), (ASH_FIXED_21, 21), (ASH_FIXED_18, 18)) for z in lst], label="90.1 fixed DB limit")
    fx24 = sumn(p, [p.mul(eq(p, cz, z), str(v), label=f"CA CZ {z}") for v, lst in T24_FIXED.items() for z in lst],
                 label="Title 24 fixed DB limit")
    fixed_lim = p.sw(is24, fx24, fx90, label="fixed dry-bulb limit by code and zone")
    off24 = sumn(p, [p.mul(eq(p, cz, z), str(v), label=f"CA CZ {z} offset") for v, lst in T24_DIFF_OFFSET.items() if v
                    for z in lst], label="Title 24 differential offset")
    dif_off = p.mul(off24, is24, label="differential offset (0 for 90.1)")
    diff_ok90 = any_of(p, cz, [ASH_CZ[z] for z in ASH_DIFF_ALLOWED], label="90.1 diff allowed zone")
    # --- device use flags -----------------------------------------------------------------------------------
    d1, d2, d3, d4, d5 = (eq(p, dev, k, label=f"device {k}") for k in (1, 2, 3, 4, 5))
    use_fixed_db = p.or_(d1, d3, label="zone-table fixed DB part used (types 1,3)")
    use_24 = p.or_(d4, d5, label="24 C fixed DB part of the enthalpy types (4,5)")
    use_diff_db = p.or_(d2, d3, label="differential DB used (types 2,3)")
    # configuration validity ("Allowed only in these climate zones", 5.1.17.2) - implementation flag
    bad90 = p.and_(is90, p.or_(p.and_(use_diff_db, "!" + diff_ok90, label="diff DB in a disallowed zone"), "!" + any_of(p, dev, [1, 2, 3, 4, 5]),
                               label="90.1 invalid"), label="90.1 config invalid")
    bad24 = p.and_(is24, p.or_(d5, "!" + any_of(p, dev, [1, 2, 3, 4, 5]), label="T24 invalid"), label="Title 24 config invalid")
    bad_basis = p.and_("!" + is90, "!" + is24, label="code basis not selected")
    err = p.out("cfg_err", "Economizer high-limit configuration invalid (economizer locked out)", "", "BV", share="ahu.econ_cfg_err")
    p.or_(bad90, bad24, bad_basis, out=err, label="configuration error")
    # --- the conditions: economizer OFF when ... ----------------------------------------------------------------
    p.new_page("conditions")
    c_fixed = p.cmp(oat, fixed_lim, "0", rdb, label="TOA > fixed limit")
    c_diff = p.cmp(oat, p.sub(rat, dif_off, label="TRA - offset"), "0", rdb, label="TOA > TRA - offset")
    c_hfix = p.cmp(oah, "66", "0", "0", label="hOA > 66 kJ/kg (28 Btu/lb)")
    c_hdif = p.cmp(oah, rah, "0", "0", label="hOA > hRA")
    c_24 = p.cmp(oat, "24", "0", rdb, label="TOA > 24 C (75 F)")
    exceeded = p.or_(p.and_(use_fixed_db, c_fixed, label="fixed DB exceeded"),
                     p.and_(use_24, c_24, label="24 C exceeded (enthalpy types)"),
                     p.and_(use_diff_db, c_diff, label="diff DB exceeded"),
                     p.and_(d4, c_hfix, label="fixed enthalpy exceeded"),
                     p.and_(d5, c_hdif, label="diff enthalpy exceeded"), label="any high-limit condition")
    hl = p.out("hl", "Economizer high-limit conditions exceeded (5.1.17)", "", "BV", share="ahu.econ_hl")
    p.or_(exceeded, err, out=hl, label="exceeded or invalid configuration (fail safe)")
    # --- 5.1.5.1 OAT validity ----------------------------------------------------------------------------------
    p.new_page("oat_valid")
    en_mode = any_of(p, mode, [1, 3, 5], label="mode with economizer enabled (Occ/Cooldown/Setup)")
    ov = p.out("oat_valid", "AHU OAT sensor valid (5.1.5.1)", "", "BV", share="ahu.oat_valid")
    p.and_(sf, en_mode, out=ov, label="valid: fan proven ON and Occ or economizer mode")
    return p


# =========================================================================================================
# 3. g36_ahub_freeze - 5.16.12 freeze protection (three stages)
# =========================================================================================================
def prog_freeze(reg):
    p = PB(reg, "g36_ahub_freeze", "G36 5.16.12 freeze protection (stages 1-3)")
    sf = IA(p, "ahu.sf_run")
    sat = IA(p, "ahu.sat")
    mat = p.inp("mat", "Mixed air temperature", C, "AV", 15, share="ahu.mat")
    fz = p.inp("fz_stat", "Freeze-stat tripped (1 = tripped; physical-reset type)", "", "BV", 0, share="ahu.fz_stat",
               note="5.16.12.3 'if installed'")
    rst = p.inp("fz_reset", "Freeze protection software reset (operator workstation)", "", "BV", 0, share="ahu.fz_reset",
                note="5.16.12.3.a")
    has_htg = PA(p, "ahu.has_htg")
    # ---- parameters = standard defaults (SI as printed) ----------------------------------------------------
    t1on = p.par("t1_on", "Stage 1 enter: SAT below", C, 4.4, note="5.16.12.1 (p.131) 4.4 C (40 F)")
    d1on = p.par("t1_on_s", "Stage 1 enter delay", "s", 300, note="5.16.12.1: 5 min")
    t1sp = p.par("t1_sp", "Stage 1 coil holds SAT at least", C, 6, note="5.16.12.1: 6 C (42 F)")
    t1off = p.par("t1_off", "Stage 1 exit: SAT above", C, 7, note="5.16.12.1: 7 C (45 F)")
    d1off = p.par("t1_off_s", "Stage 1 exit delay", "s", 300, note="5.16.12.1: 5 min")
    t2 = p.par("t2_on", "Stage 2 enter: SAT below", C, 3.3, note="5.16.12.2 3.3 C (38 F)")
    d2 = p.par("t2_on_s", "Stage 2 enter delay", "s", 300, note="5.16.12.2: 5 min")
    d2h = p.par("t2_hold_s", "Stage 2 hold time", "s", 3600, note="5.16.12.2: 1 hour")
    t3a = p.par("t3a_on", "Stage 3 enter (a): SAT below", C, 3.3, note="5.16.12.3 3.3 C (38 F)")
    d3a = p.par("t3a_on_s", "Stage 3 enter (a) delay", "s", 900, note="5.16.12.3: 15 min")
    t3b = p.par("t3b_on", "Stage 3 enter (b): SAT below", C, 1, note="5.16.12.3 1 C (34 F)")
    d3b = p.par("t3b_on_s", "Stage 3 enter (b) delay", "s", 300, note="5.16.12.3: 5 min")
    t3sp = p.par("t3_sp", "Stage 3 coil holds higher of SAT/MAT at", C, 27, note="5.16.12.3: 27 C (80 F)")
    nreq = p.par("hw_req", "Hot-water plant requests sent in stage 1 and 3", "#", 2, note="5.16.12.1/.3: two (or more)")
    gate = p.par("gate_fan", "Evaluate stages 1-2 and stage 3 temperature triggers only while fan proven ON (1/0)", "", 0, "BV",
                 note="standard silent: 0 = literal; 1 avoids nuisance trips with the fan off")
    kp1 = p.par("kp1", "Stage 1 coil loop Kp", "%/K", 20, note="tuning placeholder (no value in standard)")
    ki1 = p.par("ki1", "Stage 1 coil loop Ki", "%/min/K", 10, note="tuning placeholder")
    kp3 = p.par("kp3", "Stage 3 coil loop Kp", "%/K", 20, note="tuning placeholder")
    ki3 = p.par("ki3", "Stage 3 coil loop Ki", "%/min/K", 10, note="tuning placeholder")
    ok = p.or_("!" + gate, sf, label="evaluation permitted (gate_fan)")
    # ---- stage 3 (computed first: it holds the others off) -------------------------------------------------
    s3 = p._pt("scr", "s3_any", "Stage 3 active (temperature latch or freeze-stat)", "", 0, "BV")
    p.new_page("stage3")
    cond_a = p.and_(p.cmp(t3a, sat, label="SAT < 3.3 C"), ok, "!" + s3, label="5.16.12.3 SAT < 3.3 C (timer holds while tripped)")
    cond_b = p.and_(p.cmp(t3b, sat, label="SAT < 1 C"), ok, "!" + s3, label="5.16.12.3 SAT < 1 C")
    trip_t = p.or_(p.dom(d3a, cond_a, label="5.16.12.3 SAT < 3.3 C for 15 min"),
                   p.dom(d3b, cond_b, label="5.16.12.3 SAT < 1 C for 5 min"), label="temperature trip")
    s3_lat = p.latch(trip_t, rst, label="5.16.12.3.a temperature trip latch (software reset)")
    s3_o = p.out("frz3", "Freeze stage 3 active (unit shut down)", "", "BV", share="ahu.frz3")
    p.or_(s3_lat, fz, out=s3, label="5.16.12.3 stage 3 = latch or freeze-stat (no software reset for freeze-stat)")
    p.xfer(s3, out=s3_o, label="export stage 3")
    lock = p.out("sf_lockout", "Supply fan forced off by protection", "", "BV", share="ahu.sf_lockout")
    p.xfer(s3, out=lock, label="5.16.12.3 shut down supply and return/relief fans")
    pump = p.out("chw_pump", "Freeze: energize CHW pump system and open cooling valve", "", "BV", share="ahu.frz_chw")
    p.xfer(s3, out=pump, label="5.16.12.3 energize CHW pump system (valve 100 % in map program)")
    # ---- stage 2 ---------------------------------------------------------------------------------------------
    p.new_page("stage2")
    s2 = p._pt("scr", "s2", "Stage 2 active (1 h)", "", 0, "BV")
    c2 = p.and_(p.cmp(t2, sat, label="SAT < 3.3 C"), ok, "!" + s2, label="5.16.12.2 SAT < 3.3 C (timer holds in stage 2)")
    trig2 = p.dom(d2, c2, label="5.16.12.2 SAT < 3.3 C for 5 min")
    p.dob(d2h, trig2, out=s2, label="5.16.12.2 hold OA closed for 1 hour")
    s2_o = p.out("frz2", "Freeze stage 2 active (OA dampers closed 1 h)", "", "BV", share="ahu.frz2")
    p.xfer(s2, out=s2_o, label="export stage 2")
    # ---- stage 1 ---------------------------------------------------------------------------------------------
    p.new_page("stage1")
    c1 = p.and_(p.cmp(t1on, sat, label="SAT < 4.4 C"), ok, label="5.16.12.1 SAT < 4.4 C")
    on1 = p.dom(d1on, c1, label="5.16.12.1 SAT < 4.4 C for 5 min")
    off1 = p.dom(d1off, p.cmp(sat, t1off, label="SAT > 7 C"), label="5.16.12.1 SAT > 7 C for 5 min")
    s1 = p.latch(on1, off1, label="5.16.12.1 stage 1 (exit when SAT > 7 C for 5 min)")
    s1_o = p.out("frz1", "Freeze stage 1 active (economizer locked out, coil holds SAT)", "", "BV", share="ahu.frz1")
    p.xfer(s1, out=s1_o, label="export stage 1")
    en1 = p.and_(s1, "!" + s3, has_htg, label="stage 1 coil loop enabled")
    l1 = loop(p, "l1", en=en1, pv=sat, sp=t1sp, direct=False, kp=kp1, ki=ki1, init="0", label="5.16.12.1 coil loop SAT >= 6 C")
    en3 = p.and_(s3, has_htg, label="stage 3 coil loop enabled")
    pv3 = p.mx(sat, mat, label="higher of SAT and MAT")
    l3 = loop(p, "l3", en=en3, pv=pv3, sp=t3sp, direct=False, kp=kp3, ki=ki3, init="0", label="5.16.12.3 coil loop max(SAT,MAT) = 27 C")
    hwc = p.out("frz_hw_cmd", "Freeze protection heating coil command", "%", share="ahu.frz_hw_cmd")
    p.mx(l1, l3, out=hwc, label="5.16.12.1/.3 heating coil command = larger of stage loops")
    rq = p.out("frz_hw_req", "Freeze protection hot-water plant requests", "#", share="ahu.frz_hw_req")
    p.mul(nreq, p.or_(s1, s3, label="stage 1 or 3"), out=rq, label="5.16.12.1/.3 two or more HW plant requests")
    return p


# =========================================================================================================
# 4. g36_ahub_minoa - minimum outdoor air control (5.16.4.3-4, 5.16.5.3-4, 5.16.6.3)
# =========================================================================================================
def prog_minoa(reg):
    p = PB(reg, "g36_ahub_minoa", "G36 5.16.4-5.16.6 minimum outdoor air control (DP / AFMS / common damper)")
    occ = IA(p, "ahu.f_occ")
    sf = IA(p, "ahu.sf_run")
    spd = IA(p, "ahu.sf_speed")
    smin = IA(p, "ahu.min_fan_spd")
    oactl = p.par("oa_ctl", "Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS)", "", 2, share="ahu.oa_ctl")
    bpm = p.par("bp_method", "Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking)",
                "", 1, share="ahu.bp_method")
    msp = p.inp("minoa_sp", "Minimum outdoor airflow setpoint MinOAsp", "L/s", "AV", 0, share="ahu.minoa_sp")
    dsp = p.inp("mindp_sp", "Minimum OA damper DP setpoint MinDPsp", "Pa", "AV", 0, share="ahu.mindp_sp")
    oaf = p.inp("oa_flow", "Outdoor airflow measurement (AFMS)", "L/s", "AV", 0, share="ahu.oa_flow")
    oadp = p.inp("oa_dp", "DP across minimum OA damper", "Pa", "AV", 0, share="ahu.oa_dp")
    hl = p.inp("hl", "Economizer high-limit conditions exceeded (5.1.17)", "", "BV", 0, share="ahu.econ_hl")
    ret = p.inp("ret_pos", "Return air damper position (commanded)", "%", "AV", 100, share="ahu.ret_damper")
    eco = p.inp("eco_pos", "Economizer OA damper position (commanded)", "%", "AV", 0, share="ahu.eco_damper")
    t10 = p.par("t10", "Enable/disable persistence", "s", 600, note="5.16.4.4.a.2/.4 etc.: 10 minutes")
    t15 = p.par("t15", "Wait before closing economizer damper", "s", 15, note="5.16.4.4.a.3.ii: 15 s")
    t180 = p.par("t180", "Wait before releasing return damper", "s", 180, note="5.16.4.4.a.3.iii: 3 minutes")
    mra_hi = p.par("mra_hi", "MRA-P at 100 % fan speed", "%", 95, note="5.16.4.4.a.1: 95 %")
    mra_lo = p.par("mra_lo", "MRA-P at minimum fan speed", "%", 20, note="5.16.4.4.a.1: 20 %")
    moa_hi = p.par("moa_hi", "MOA-P at 100 % fan speed", "%", 5, note="5.16.4.4.b.1: 5 %")
    moa_lo = p.par("moa_lo", "MOA-P at minimum fan speed", "%", 80, note="5.16.4.4.b.1: 80 %")
    mrgn = p.par("mra_margin", "Return damper margin below MRA-P for disable", "%", 10, note="5.16.4.4.a.4.ii: 10 %")
    kp = p.par("kp", "Min OA loop Kp (MaxRA-P)", "%/unit", 2.0, note="tuning placeholder (units: L/s or Pa)")
    ki = p.par("ki", "Min OA loop Ki (MaxRA-P)", "%/min/unit", 2.0, note="tuning placeholder")
    kp6 = p.par("kp6", "Common-damper loop Kp", "%/L/s", 0.5, note="tuning placeholder")
    ki6 = p.par("ki6", "Common-damper loop Ki", "%/min/L/s", 0.5, note="tuning placeholder")
    g = p.par("guard", "Min speed guard (speed < 100)", "%", 99, note="implementation: keeps the scaling line defined")
    sep = any_of(p, oactl, [1, 2], label="separate min OA damper (5.16.4/5.16.5)")
    com = eq(p, oactl, 3, label="single common damper (5.16.6)")
    is_dp = eq(p, oactl, 1, label="DP control (5.16.4)")
    rf = any_of(p, bpm, [3, 4], label="unit has return fan")
    sp_sel = p.sw(is_dp, dsp, msp, label="controlled setpoint: MinDPsp or MinOAsp")
    pv_sel = p.sw(is_dp, oadp, oaf, label="measurement: DP or airflow")
    # ---- open command / calculation enable (5.16.4.3, 5.16.5.3; 5.16.4.4.a.1) ----------------------------------
    p.new_page("open")
    base = p.and_(occ, sf, label="Occupied and supply fan proven ON")
    calc = p.and_(base, p.cmp(sp_sel, "0", label="setpoint > 0"), sep, label="5.16.4.3/5.16.5.3 calculate / open")
    ok_ = p.out("minoa_open", "Minimum OA damper open command", "", "BV", share="ahu.minoa_open")
    p.or_(calc, p.and_(base, com, p.cmp(msp, "0", label="MinOAsp > 0"), label="common damper at/above min"), out=ok_,
          label="5.16.4.3/5.16.5.3 min OA open (separate damper) / common damper in minimum OA service")
    spdc = p.hll("100", spd, p.mn(smin, g, label="min speed guard"), label="fan speed clamped min..100")
    mlo = p.mn(smin, g, label="min speed (guarded)")
    mra = p.out("mra_p", "MRA-P return damper threshold", "%", share="ahu.mra_p")
    p.sw(calc, p.lc2(spdc, mra_hi, "100", mra_lo, mlo, label="MRA-P scale 95 % @100 % speed .. 20 % @min"), "100", out=mra,
         label="5.16.4.4.a.1/b.2 MRA-P (100 % when not calculated)")
    moa = p.out("moa_p", "MOA-P economizer damper threshold", "%", share="ahu.moa_p")
    p.sw(calc, p.lc2(spdc, moa_hi, "100", moa_lo, mlo, label="MOA-P scale 5 % @100 % speed .. 80 % @min"), "0", out=moa,
         label="5.16.4.4.b.1 MOA-P (0 % when not calculated)")
    # ---- enable / disable (5.16.4.4.a.2, .4 ; b.3, .5) -----------------------------------------------------------
    p.new_page("enable")
    ci = p.dom(t10, p.and_(occ, hl, sep, label="Occupied, high limit exceeded"), label="5.16.4.4.a.2.i high limit exceeded 10 min")
    ret_hi = p.cmp(ret, mra, label="return damper > MRA-P")
    eco_lo = p.cmp(moa, eco, label="economizer damper < MOA-P")
    cii0 = p.sw(rf, ret_hi, eco_lo, kind="BV", label="condition ii: return > MRA-P (return fan) / economizer < MOA-P (relief)")
    cii = p.dom(t10, p.and_(occ, ok_, cii0, sep, label="Occupied, min OA open, condition ii"), label="5.16.4.4.a.2.ii / b.3.ii for 10 min")
    en_set = p.or_(ci, cii, label="enable condition")
    ret_low = p.cmp(p.sub(mra, mrgn, label="MRA-P - margin"), ret, label="return damper 10 % below MRA-P")
    dis_c = p.and_(sep, "!" + hl, p.or_("!" + ok_, ret_low, label="min damper closed or return 10 % below MRA-P"),
                   label="disable conditions i and ii")
    dis10 = p.dom(t10, dis_c, label="5.16.4.4.a.4 / b.5 disable conditions for 10 min")
    mc = p.out("mc_en", "Minimum OA control enabled (5.16.4.4 / 5.16.5.4)", "", "BV", share="ahu.mc_en")
    p.latch(p.and_(en_set, occ, label="enable and Occupied"), p.or_("!" + occ, dis10, label="not Occupied or disable 10 min"), out=mc,
            label="5.16.4.4.a.2/.4 minimum outdoor air control enabled (disable wins)")
    # ---- sequence 15 s / 3 min (5.16.4.4.a.3 / b.4) ------------------------------------------------------------
    p.new_page("sequence")
    te = p.dom(t15, mc, label="5.16.4.4.a.3.ii wait 15 s")
    tr = p.dom(t180, te, label="5.16.4.4.a.3.iii wait 3 minutes")
    eco_cl = p.out("mc_eco_close", "Min OA control: close economizer damper", "", "BV", share="ahu.mc_eco_close")
    p.and_(te, mc, out=eco_cl, label="5.16.4.4.a.3.ii economizer damper closed (stays closed while enabled)")
    ret_op = p.and_(mc, "!" + tr, label="5.16.4.4.a.3.i return damper fully open until released")
    rel_a = p.and_(mc, tr, label="released: MaxRA-P loop runs")
    mloop = loop(p, "mra", en=rel_a, pv=pv_sel, sp=sp_sel, direct=True, kp=kp, ki=ki, init="100",
                 label="5.16.4.4.a.3.iv MaxRA-P loop 100 -> 0 %")
    # ---- 5.16.6.3 common damper -------------------------------------------------------------------------------
    p.new_page("common_damper")
    en6 = p.and_(occ, sf, com, label="5.16.6.3.a loop enabled: fan proven ON, Occupied")
    l6rf = loop(p, "l6rf", en=en6, pv=oaf, sp=msp, direct=True, kp=kp6, ki=ki6, init="100",
                label="5.16.6.3.b.1 direct-acting loop -> MaxRA-P")
    l6rl = loop(p, "l6rl", en=en6, pv=oaf, sp=msp, direct=False, kp=kp6, ki=ki6, init="0",
                label="5.16.6.3.c.1 reverse-acting loop -> MinOA-P / MaxRA-P (Figure 5.16.6.3)")
    h10 = p.dom(t10, p.and_(occ, hl, com, label="Occupied, high limit exceeded, common damper"), label="5.16.6.3.b.2/c.2 exceeded 10 min")
    c10 = p.dom(t10, p.and_("!" + hl, com, label="not exceeded, common damper"), label="5.16.6.3.b.3/c.3 not exceeded 10 min")
    dc = p.latch(h10, p.or_(c10, "!" + occ, label="not exceeded 10 min or not Occupied"), label="direct damper control active (5.16.6.3)")
    t15c = p.dom(t15, p.and_(dc, "!" + rf, label="relief, direct control"), label="5.16.6.3.c.2.ii wait 15 s")
    t3c = p.dom(t180, t15c, label="5.16.6.3.c.2.iii wait 3 minutes")
    minoa_rl = p.hll("100", p.lc2(l6rl, "0", "0", "100", "50", label="MinOA-P: 0 % @0 .. 100 % @50 % output"), "0",
                     label="Figure 5.16.6.3 MinOA-P")
    maxra_rl = p.hll("100", p.lc2(l6rl, "100", "50", "0", "100", label="MaxRA-P: 100 % @50 .. 0 % @100 % output"), "0",
                     label="Figure 5.16.6.3 MaxRA-P")
    # ---- outputs ------------------------------------------------------------------------------------------------
    p.new_page("outputs")
    maxra = p.out("maxra_p", "Return air damper maximum position MaxRA-P", "%", share="ahu.maxra_p")
    rf6 = p.sw(rf, l6rf, maxra_rl, label="common damper: MaxRA-P by unit type")
    p.sw(sep, p.sw(rel_a, mloop, "100", label="separate damper: loop or 100 %"), p.sw(en6, rf6, "100", label="common damper disabled: 100 %"),
         out=maxra, label="MaxRA-P (5.16.2.3 / 5.16.4-6)")
    minp = p.out("minoa_p", "Economizer damper minimum position MinOA-P", "%", share="ahu.minoa_p")
    p.sw(sep, "0", p.sw(rf, "0", p.mul(minoa_rl, en6, label="MinOA-P loop value when enabled"), label="return fan: 0"), out=minp,
         label="MinOA-P: 0 % for separate damper (5.16.2.3.b.2)")
    maxo = p.out("maxoa_p", "Economizer damper maximum position MaxOA-P", "%", share="ahu.maxoa_p")
    p.sw(sep, "100", p.sw(rf, "100", p.sw(p.and_(dc, t15c, label="relief: 15 s elapsed"), minp, "100",
                                                                     label="5.16.6.3.c.2.ii MaxOA-P = MinOA-P"),
                          label="return fan common damper: economizer stays open"), out=maxo, label="MaxOA-P (5.16.6.3)")
    rop = p.out("mc_ret_open", "Return damper forced fully open (min OA control sequence)", "", "BV", share="ahu.mc_ret_open")
    p.sw(sep, ret_op, p.and_(dc, "!" + rf, "!" + t3c, label="5.16.6.3.c.2.i/iii return fully open until 3 min"), out=rop,
         label="return damper forced open")
    rdi = p.out("mc_ret_direct", "Return damper directly controlled to MaxRA-P", "", "BV", share="ahu.mc_ret_direct")
    p.sw(sep, "0", p.sw(rf, dc, p.and_(dc, t3c, label="relief: after 3 min"), kind="BV", label="direct control by unit type"), out=rdi, kind="BV",
         label="5.16.6.3.b.2 / c.2.iii return damper = MaxRA-P")
    return p


# =========================================================================================================
# 5. g36_ahub_map - damper legs of Figure 5.16.2.3, final damper / coil-valve arbitration, 5.16.15 overrides
# =========================================================================================================
def prog_map(reg):
    p = PB(reg, "g36_ahub_map", "G36 5.16.2.3 damper legs, 5.16.12/5.16.15 overrides, final damper and valve commands")
    sf = IA(p, "ahu.sf_run")
    sig = IA(p, "ahu.sat_loop")
    x1 = IA(p, "ahu.sat_x1")
    x2 = IA(p, "ahu.sat_x2")
    hcl = IA(p, "ahu.htg_coil_loop")
    ccl = IA(p, "ahu.clg_coil_loop")
    has_htg = PA(p, "ahu.has_htg")
    bpm = p.par("bp_method", "Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking)",
                "", 1, share="ahu.bp_method")
    oactl = p.par("oa_ctl", "Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS)", "", 2, share="ahu.oa_ctl")
    has_clg = p.par("has_clg", "AHU has a chilled-water cooling coil (1 yes)", "", 1, "BV", share="ahu.has_clg")
    ef_rel = p.par("eco_end_frac", "Relief units: economizer leg ends at X1 + frac x (X2-X1)", "", 0.68,
                   note="5.16.2.3.c representative; 0.68 read from Figure 5.16.2.3-1 geometry")
    rs_rel = p.par("ret_start_rel", "Relief units: return-damper leg starts at X1 + frac x (X2-X1)", "", 0.5,
                   note="5.16.2.3.c representative; Figure 5.16.2.3-1 (return falls over the second half)")
    rs_rf = p.par("ret_start_rf", "Return-fan units: return-damper leg starts at X1 + frac x (X2-X1)", "", 0.0,
                  note="5.16.2.3.c representative; Figures 5.16.2.3-2/-3 (falls across X1..X2)")
    hl = p.inp("hl", "Economizer high-limit conditions exceeded (5.1.17)", "", "BV", 0, share="ahu.econ_hl")
    ov = p.inp("oat_valid", "AHU OAT sensor valid (5.1.5.1)", "", "BV", 0, share="ahu.oat_valid")
    f1 = p.inp("frz1", "Freeze stage 1 active", "", "BV", 0, share="ahu.frz1")
    f2 = p.inp("frz2", "Freeze stage 2 active", "", "BV", 0, share="ahu.frz2")
    f3 = p.inp("frz3", "Freeze stage 3 active", "", "BV", 0, share="ahu.frz3")
    fhw = p.inp("frz_hw_cmd", "Freeze protection heating coil command", "%", "AV", 0, share="ahu.frz_hw_cmd")
    mce = p.inp("mc_eco_close", "Min OA control: close economizer damper", "", "BV", 0, share="ahu.mc_eco_close")
    mro = p.inp("mc_ret_open", "Return damper forced fully open", "", "BV", 0, share="ahu.mc_ret_open")
    mrd = p.inp("mc_ret_direct", "Return damper directly controlled to MaxRA-P", "", "BV", 0, share="ahu.mc_ret_direct")
    maxra = p.inp("maxra_p", "Return air damper maximum position MaxRA-P", "%", "AV", 100, share="ahu.maxra_p")
    minp = p.inp("minoa_p", "Economizer damper minimum position MinOA-P", "%", "AV", 0, share="ahu.minoa_p")
    maxo = p.inp("maxoa_p", "Economizer damper maximum position MaxOA-P", "%", "AV", 100, share="ahu.maxoa_p")
    mopen = p.inp("minoa_open", "Minimum OA damper open command", "", "BV", 0, share="ahu.minoa_open")
    c_ho = p.inp("cx_hw_open", "Commissioning: force HW valve full open", "", "BV", 0, share="ahu.cx_hw_open", note="5.16.15.a")
    c_hc = p.inp("cx_hw_closed", "Commissioning: force HW valve full closed", "", "BV", 0, share="ahu.cx_hw_closed", note="5.16.15.b")
    c_co = p.inp("cx_chw_open", "Commissioning: force CHW valve full open", "", "BV", 0, share="ahu.cx_chw_open", note="5.16.15.c")
    c_cc = p.inp("cx_chw_closed", "Commissioning: force CHW valve full closed", "", "BV", 0, share="ahu.cx_chw_closed", note="5.16.15.d")
    guard = p.par("guard", "Division guard", "", 1, note="implementation: span >= 1 %")
    rf = any_of(p, bpm, [3, 4], label="unit has return fan (5.16.2.3.a)")
    # ---- damper legs ------------------------------------------------------------------------------------------
    p.new_page("damper_legs")
    span = p.mx(p.sub(x2, x1, label="X2 - X1"), guard, label="span guard")
    x_e = p.mx(p.add(x1, p.mul(ef_rel, span, label="frac x span"), label="economizer leg end (relief)"), p.add(x1, "0.01", label="X1 + 0.01"),
               label="economizer leg end guard (> X1)")
    x_r = p.mn(p.add(x1, p.mul(p.sw(rf, rs_rf, rs_rel, label="return leg start fraction"), span, label="frac x span"), label="return leg start"),
               p.sub(x2, "0.01", label="X2 - 0.01"), label="return leg start guard (< X2)")
    eco_rel = p.hll(maxo, p.lc2(sig, minp, x1, maxo, x_e, label="economizer leg MinOA-P @X1 .. MaxOA-P @end"), minp,
                    label="5.16.2.3.b economizer damper (relief units)")
    eco_rf = p.mul(sf, "100", label="5.16.2.3.a economizer open fully whenever AHU on (return-fan units)")
    eco_map = p.sw(rf, eco_rf, eco_rel, label="economizer damper by unit type")
    ret_map = p.hll(maxra, p.lc2(sig, maxra, x_r, "0", x2, label="return leg MaxRA-P .. 0 % @X2"), "0",
                    label="return damper leg limited by MaxRA-P")
    # economizer disabled (5.1.17.1, 5.16.12.1): economizer leg held at its minimum, return damper at MaxRA-P
    econ_off = p.or_(hl, "!" + ov, f1, label="economizer disabled: high limit, OAT invalid, freeze stage 1")
    # return-fan units: high limit / invalid OAT keep the 5.16.2.3.a open-when-on leg; freeze stage 1 overrides to minimum (5.16.12.1)
    eco_dis = p.sw(p.and_(rf, "!" + f1, label="return-fan unit, not freeze stage 1"), eco_rf, minp,
                   label="disabled: minimum (return-fan units keep 5.16.2.3.a leg unless freeze stage 1 overrides to minimum)")
    eco_a = p.sw(econ_off, eco_dis, eco_map, label="economizer gate")
    ret_a = p.sw(econ_off, maxra, ret_map, label="return damper gate")
    # ---- min OA control overrides (5.16.4.4.a.3, 5.16.5.4, 5.16.6.3) ------------------------------------------------
    eco_b = p.sw(mce, "0", eco_a, label="5.16.4.4.a.3.ii economizer damper closed by min OA control")
    ret_b = p.sw(mro, "100", p.sw(mrd, maxra, ret_a, label="return = MaxRA-P when directly controlled"),
                 label="5.16.4.4.a.3.i return damper fully open")
    # ---- outputs: safety (freeze) last ------------------------------------------------------------------------------
    p.new_page("outputs")
    close_oa = p.or_(f2, f3, label="freeze stage 2 or 3: close OA dampers")
    eco = p.out("eco_damper", "Economizer OA damper command", "%", share="ahu.eco_damper")
    p.sw(close_oa, "0", eco_b, out=eco, label="5.16.12.2/.3 economizer damper closed (LAST)")
    mdp = p.out("minoa_damper", "Minimum OA damper command", "%", share="ahu.minoa_damper")
    p.sw(close_oa, "0", p.mul(p.and_(mopen, any_of(p, oactl, [1, 2], label="separate damper"), label="open when separate damper"),
                              "100", label="open = 100 %"), out=mdp, label="5.16.4.3/5.16.5.3 + 5.16.12.2/.3 min OA damper (LAST)")
    rd = p.out("ret_damper", "Return air damper command", "%", share="ahu.ret_damper")
    p.xfer(ret_b, out=rd, label="return air damper command")
    # heating coil: SAT loop leg, 5.16.15.a/b forcing, freeze protection adds heat last (5.16.12.1/.3)
    hw_f = p.sw(c_hc, "0", p.sw(c_ho, "100", hcl, label="force HW full open"), label="force HW full closed")
    hw = p.out("hw_valve", "Heating coil (HW) valve command", "%", share="ahu.hw_valve")
    p.mul(p.mx(p.mul(hw_f, has_htg, label="forced/loop x coil present"), fhw, label="freeze heating adds"), has_htg, out=hw,
          label="5.16.15.a/b + 5.16.12.1/.3 HW valve")
    cw = p.out("chw_valve", "Cooling coil (CHW) valve command", "%", share="ahu.chw_valve")
    cw_f = p.sw(c_cc, "0", p.sw(c_co, "100", ccl, label="force CHW full open"), label="force CHW full closed")
    p.mul(p.sw(f3, "100", cw_f, label="stage 3: open cooling-coil valve 100 %"), has_clg, out=cw, label="5.16.15.c/d + 5.16.12.3 CHW valve (LAST)")
    return p


# =========================================================================================================
# 6. g36_ahub_bp - building pressure, relief damper / relief fans / return fan (5.16.8-5.16.11)
# =========================================================================================================
def prog_bp(reg, nsens=2, nrlf=2):
    assert nrlf == 2, "relief-fan staging with lead/lag rotation is generated for exactly 2 fans"
    p = PB(reg, "g36_ahub_bp", "G36 5.16.8-5.16.11 building pressure: relief damper / relief fans / return fan")
    sf = IA(p, "ahu.sf_run")
    vps = IA(p, "ahu.vps")
    bpm = p.par("bp_method", "Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking)",
                "", 1, share="ahu.bp_method")
    t24 = p.par("vent_t24", "Ventilation basis (0 = ASHRAE 62.1, 1 = California Title 24)", "", 0, "BV", share="ahu.vent_t24")
    bps = [p.inp(f"bp{i}", f"Building static pressure sensor {i}", "Pa", "AV", 12, share=f"ahu.bldg_dp{i}") for i in (1, 2)]
    use2 = p.par("use_bp2", "Second building pressure sensor installed (1 yes)", "", 0, "BV", note="5.16.9.5.a / 5.16.10.4.a")
    rfst = p.inp("rf_status", "Return fan status (proven ON)", "", "BV", 0, share="ahu.rf_status")
    mopen = p.inp("minoa_open", "Minimum OA damper open command", "", "BV", 0, share="ahu.minoa_open")
    ret = p.inp("ret_pos", "Return air damper position (commanded)", "%", "AV", 100, share="ahu.ret_damper")
    rff = p.inp("rf_flow", "Return airflow", "L/s", "AV", 0, share="ahu.rf_flow", note="AFMS or estimated from fan speed")
    rfd = p.inp("rf_dsp", "Return-fan discharge static pressure", "Pa", "AV", 0, share="ahu.rf_dsp")
    fa = p.inp("frac_a", "Occupied fraction of area-component OA (62.1)", "", "AV", 1, share="ahu.frac_a")
    fv = p.inp("frac_v", "Occupied fraction of Varea-min (Title 24)", "", "AV", 1, share="ahu.frac_v")
    rst = [p.inp(f"rlf_status{i}", f"Relief fan {i} status", "", "BV", 0, share=f"ahu.rlf_status{i}") for i in (1, 2)]
    ral = [p.inp(f"rlf_alarm{i}", f"Relief fan {i} Level 2 fan alarm", "", "BV", 0, share=f"ahu.rlf_alarm{i}") for i in (1, 2)]
    rstat_reset = p.inp("rlf_rt_reset", "Relief fan Staging Runtime reset (operator)", "", "BV", 0, share="ahu.rlf_rt_reset")
    # parameters
    sp = p.par("bldg_sp", "Building static pressure setpoint", "Pa", 12, note="5.16.8.2 / 5.16.9.6 / 5.16.10.5: 12 Pa (0.05 in. wc)")
    kpb = p.par("kp_b", "Building pressure P-only loop gain", "%/Pa", 5, note="tuning placeholder; 5.16.10.4 note: loop 1/5 as fast as RF loop")
    bias = p.par("bias_b", "Building pressure P-only loop bias (output at setpoint)", "%", 0, note="not in standard: P-only needs a bias")
    rmin = p.par("rfdsp_min", "RFDSPmin return-fan discharge SP at 50 % loop output", "Pa", 50, note="3.2.1.4.a (TAB); must be >= 2.4 Pa; PLACEHOLDER")
    rmax = p.par("rfdsp_max", "RFDSPmax return-fan discharge SP at 100 % loop output", "Pa", 250, note="3.2.1.4.b (TAB) PLACEHOLDER")
    kpr = p.par("kp_rf", "Return fan loop Kp", "%/Pa", 0.5, note="tuning placeholder")
    kir = p.par("ki_rf", "Return fan loop Ki", "%/min/Pa", 1.0, note="tuning placeholder")
    kpt = p.par("kp_trk", "Return fan tracking loop Kp", "%/(L/s)", 0.05, note="tuning placeholder")
    kit = p.par("ki_trk", "Return fan tracking loop Ki", "%/min/(L/s)", 0.1, note="tuning placeholder")
    rmn = p.par("rf_min_spd", "Return fan minimum speed", "%", 10, note="3.2.1.2.a.2 TAB; 10 % (6 Hz) starting value")
    srd = p.par("s_r_diff", "S-R-DIFF supply-return airflow differential", "L/s", 100, note="3.2.1.5.a (TAB) PLACEHOLDER")
    vrf = p.par("vrf_max", "Vrf-max maximum return fan airflow", "L/s", 1000, note="3.2.1.5.b PLACEHOLDER")
    kps = p.par("kp_smax", "Supply fan max-speed P-only loop gain", "%/(L/s)", 0.1, note="5.16.11.4 tuning placeholder")
    rlmin = p.par("rlf_min", "Relief fan minimum speed", "%", 20, note="3.2.1.2.a.3 TAB; PLACEHOLDER (10 % starting value in TAB example)")
    shared = p.par("shared_plenum", "Relief fans share a common inlet plenum (1/0)", "", 1, "BV", note="5.16.9.7.b.1/.2")
    t_up = p.par("t_up", "Stage-up timer", "s", 420, note="5.16.9.7.b: 7 minutes")
    t_dn = p.par("t_dn", "Stage-down timer", "s", 300, note="5.16.9.7.c: 5 minutes")
    t_s0 = p.par("t_s0", "Stage 0 damper close delay at 0 % output", "s", 300, note="5.16.9.7.a: 5 minutes")
    up_off = p.par("up_margin", "Stage-up threshold above minimum speed", "%", 15, note="5.16.9.7.b: minimum speed plus 15 %")
    s0_on = p.par("s0_open_at", "Stage 0: open dampers above loop output", "%", 5, note="5.16.9.7.a: 5 %")
    guard = p.par("guard", "Division guard", "", 1)
    # ---- building pressure time average (5.16.9.5, 5.16.10.4) --------------------------------------------------
    p.new_page("pressure_average")
    pl = pulse(p, 15, "p15", "15 s sampling pulse")
    pre = p.xfer("!" + sf, label="preload window while supply fan off", kind="BV")
    avg1 = window_avg(p, bps[0], 20, pl, pre, "w1", "bldg sensor 1")
    s2 = p.sw(use2, bps[1], bps[0], label="sensor 2 (or copy of sensor 1)")
    avg2 = window_avg(p, s2, 20, pl, pre, "w2", "bldg sensor 2")
    bp = p.out("bldg_dp", "Building static pressure (5-min average, highest sensor)", "Pa", share="ahu.bldg_dp")
    p.mx(avg1, avg2, out=bp, label="5.16.9.5.a / 5.16.10.4.a highest of averaged sensors")
    # ---- the P-only building pressure loop -------------------------------------------------------------------------
    p.new_page("pressure_loop")
    m1, m2, m3, m4 = (eq(p, bpm, k, label=f"method {k}") for k in (1, 2, 3, 4))
    en_loop = p.and_(sf, p.or_(m1, m2, p.and_(m3, rfst, mopen, label="5.16.10.5 RF, supply fan proven and min OA damper open"),
                               label="method enable"), label="5.16.8.1 / 5.16.9.6 / 5.16.10.5 loop enabled")
    raw = p_only(p, bp, sp, kpb, bias, True, "building pressure loop")
    loop_o = p.out("bp_loop", "Building pressure loop output", "%", share="ahu.bp_loop")
    p.sw(en_loop, raw, "0", out=loop_o, label="loop output (0 when disabled)")
    # ---- 5.16.8 relief damper without fan ---------------------------------------------------------------------------
    p.new_page("relief_damper")
    ex_m1 = p.mul(m1, loop_o, label="5.16.8.2 relief damper = loop output (closed when disabled)")
    # ---- 5.16.10 return fan, direct building pressure -----------------------------------------------------------------
    p.new_page("rf_building_pressure")
    ex_m3 = p.hll("100", p.lc2(loop_o, "0", "0", "100", "50", label="0..50 % -> 0..100 % open"), "0", label="5.16.10.5.a exhaust damper")
    ex_m3 = p.mul(ex_m3, p.mul(m3, en_loop, label="m3 and enabled"), label="exhaust closed when disabled (5.16.10.5)")
    sp_hi = p.hll("100", loop_o, "50", label="loop 50..100")
    rfsp = p.out("rfdsp_sp", "Return-fan discharge static pressure setpoint", "Pa", share="ahu.rfdsp_sp")
    rmin_eff = p.mx(rmin, "2.4", label="3.2.1.4.a RFDSPmin >= 2.4 Pa (0.01 in. wc)")
    p.lc2(sp_hi, rmin_eff, "50", rmax, "100", label="5.16.10.5.b RFDSPmin @50 % .. RFDSPmax @100 %", out=rfsp)
    en_rf = sf   # 5.16.10.2 / 5.16.11.1 return fan runs whenever the supply fan is proven ON
    rf3 = loop(p, "rf3", en=p.and_(en_rf, m3, label="RF DSP loop enabled"), pv=rfd, sp=rfsp, direct=False, kp=kpr, ki=kir, init=rmn,
               label="5.16.10.3 return fan speed holds discharge SP")
    # ---- 5.16.11 return fan, airflow tracking ---------------------------------------------------------------------------
    p.new_page("rf_airflow_tracking")
    srdx = p.mul(srd, p.sw(t24, fv, fa, label="occupied fraction: Title 24 or 62.1"), label="5.16.11.2 S-R-DIFF* = S-R-DIFF x fraction")
    srd_o = p.out("srdiff_star", "Active differential airflow S-R-DIFF*", "L/s", share="ahu.srdiff_star")
    p.xfer(srdx, out=srd_o, label="export S-R-DIFF*")
    tgt = p.mx(p.sub(vps, srdx, label="supply - S-R-DIFF*"), "0", label="5.16.11.3 return airflow target")
    rf4 = loop(p, "rf4", en=p.and_(en_rf, m4, label="tracking loop enabled"), pv=rff, sp=tgt, direct=False, kp=kpt, ki=kit, init=rmn,
               label="5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF*")
    smax = p.out("sf_speed_max", "Supply fan maximum speed (airflow tracking limit)", "%", share="ahu.sf_speed_max")
    lim = p_only(p, vps, p.add(vrf, srdx, label="Vrf-max + S-R-DIFF*"), kps, "100", False, "supply airflow limit")
    p.sw(p.and_(en_rf, m4, label="tracking active"), lim, "100", out=smax, label="5.16.11.4 reverse-acting P-only supply fan max speed")
    sfs = IA(p, "ahu.sf_speed")
    sfl = p.out("sf_speed_lim", "Supply fan speed command after airflow-tracking limit", "%", share="ahu.sf_speed_lim")
    p.mn(sfs, smax, out=sfl, label="5.16.11.4 supply fan speed = MIN(speed command, maximum speed): bind the VFD AO to this point")
    ex_m4 = p.mul(p.and_(sf, rfst, m4, label="supply and return fans proven (5.16.11.5)"), p.sub("100", ret, label="100 - return damper"),
                  label="5.16.11.5 exhaust = inverse of return damper")
    # return fan outputs
    rfc = p.out("rf_cmd", "Return fan start command", "", "BV", share="ahu.rf_cmd")
    p.and_(en_rf, p.or_(m3, m4, label="return-fan method"), out=rfc, label="5.16.10.2 / 5.16.11.1 return fan runs when supply fan proven ON")
    rfs = p.out("rf_speed", "Return fan speed command", "%", share="ahu.rf_speed")
    p.mul(p.hll("100", p.sw(m3, rf3, rf4, label="RF speed by method"), rmn, label="min speed floor"), rfc, out=rfs,
          label="return fan speed (0 when off)")
    # ---- 5.16.9 relief fans ----------------------------------------------------------------------------------------------------
    p.new_page("relief_fans")
    en9 = p.and_(sf, m2, label="5.16.9.4 relief fans enabled with supply fan proven ON")
    spd9 = p.mul(p.mx(loop_o, rlmin, label="5.16.9.7 signal >= minimum speed"), en9, label="relief fan speed signal")
    thr_up = p.add(rlmin, up_off, label="minimum speed + 15 %")
    stage = p._pt("scr", "rlf_stage", "Relief fan stage (0..2)", "", 0, "AV")
    up_pt = p._pt("scr", "up_p", "stage-up pulse", "", 0, "BV")
    dn_pt = p._pt("scr", "dn_p", "stage-down pulse", "", 0, "BV")
    up_c = p.and_(en9, p.cmp(loop_o, thr_up, label="loop > min + 15 %"), p.cmp("2", stage, label="stage < 2"), "!" + up_pt, label="5.16.9.7.b stage-up timer runs")
    p.dom(t_up, up_c, out=up_pt, label="5.16.9.7.b each 7 min start next relief fan")
    dn_c = p.and_(en9, p.cmp(rlmin, loop_o, label="loop < minimum speed"), p.cmp(stage, "0", label="stage > 0"), "!" + dn_pt, label="5.16.9.7.c stage-down timer runs")
    p.dom(t_dn, dn_c, out=dn_pt, label="5.16.9.7.c each 5 min shut off lag fan")
    nxt = p.hll("2", p.add(stage, p.sub(up_pt, dn_pt, label="up - down"), label="stage + up - down"), "0", label="stage clamp 0..2")
    p.sw(en9, nxt, "0", out=stage, label="stage (0 when relief system disabled)")
    # staging order (lead/lag by Staging Runtime, 5.16.9.2 / 5.1.15.3)
    cmdA = p._pt("scr", "cmdA", "relief fan 1 command", "", 0, "BV")
    cmdB = p._pt("scr", "cmdB", "relief fan 2 command", "", 0, "BV")
    rtA, rtB = p.blk("Runtime", [cmdA], label="relief fan 1 runtime (h)"), p.blk("Runtime", [cmdB], label="relief fan 2 runtime (h)")
    baseA = p._pt("scr", "baseA", "fan 1 runtime at last reset", "", 0, "AV")
    baseB = p._pt("scr", "baseB", "fan 2 runtime at last reset", "", 0, "AV")
    p.sw(rstat_reset, rtA, baseA, out=baseA, label="Staging Runtime baseline 1")
    p.sw(rstat_reset, rtB, baseB, out=baseB, label="Staging Runtime baseline 2")
    hA = p.sub(rtA, baseA, label="fan 1 Staging Runtime")
    hB = p.sub(rtB, baseB, label="fan 2 Staging Runtime")
    same = p.xor(cmdA, cmdB, label="exactly one on")
    both = p.xfer("!" + same, label="both on or both off (5.1.15.3)", kind="BV")
    lead_b = p.latch(p.and_(both, p.cmp(hA, hB, label="fan 1 hours > fan 2"), label="fan 2 becomes lead"),
                     p.and_(both, p.cmp(hB, hA, label="fan 2 hours > fan 1"), label="fan 1 becomes lead"),
                     label="5.16.9.2 / 5.1.15.3 lead/lag order (1 = fan 2 is lead)")
    posA = p.add("1", lead_b, label="fan 1 position in staging order")
    posB = p.sub("2", lead_b, label="fan 2 position in staging order")
    p.and_(en9, p.cmp(stage, p.sub(posA, "0.5", label="posA - 0.5"), label="stage >= fan 1 position"), out=cmdA, label="fan 1 command")
    p.and_(en9, p.cmp(stage, p.sub(posB, "0.5", label="posB - 0.5"), label="stage >= fan 2 position"), out=cmdB, label="fan 2 command")
    s0_lat = p.latch(p.and_(en9, p.cmp(loop_o, s0_on, label="loop > 5 %"), label="stage 0 open condition"),
                     p.dom(t_s0, p.cmp("0.001", loop_o, label="loop = 0 %"), label="loop at 0 % for 5 min"), label="5.16.9.7.a stage 0 dampers open")
    stg0 = p.and_(en9, "!" + p.cmp(stage, "0.5", label="stage >= 1"), s0_lat, label="stage 0 with dampers open")
    outs = {}
    for i, (cmd, st, al) in enumerate(((cmdA, rst[0], ral[0]), (cmdB, rst[1], ral[1])), start=1):
        c_o = p.out(f"rlf_cmd{i}", f"Relief fan {i} start command", "", "BV", share=f"ahu.rlf_cmd{i}")
        p.xfer(cmd, out=c_o, label=f"relief fan {i} command out")
        base = p.or_(stg0, cmd, p.and_(en9, "!" + shared, p.cmp(stage, "0.5", label="stage >= 1"), label="5.16.9.7.b.2 dampers stay open (no common plenum)"),
                     label=f"relief fan {i} damper open request")
        d_o = p.out(f"rlf_damper{i}", f"Relief fan {i} discharge damper command", "", "BV", share=f"ahu.rlf_damper{i}")
        p.and_(base, "!" + p.and_(al, "!" + st, p.cmp(stage, "0.5", label="stage >= 1"), label="5.16.9.8 L2 alarm and status OFF above stage 0"), en9,
               out=d_o, label=f"5.16.9.7 / 5.16.9.8 relief fan {i} discharge damper")
    sp_o = p.out("rlf_speed", "Relief fan speed signal (all operating fans)", "%", share="ahu.rlf_speed")
    p.sw(p.or_(cmdA, cmdB, label="any relief fan on"), spd9, "0", out=sp_o, label="5.16.9.3 / 5.16.9.7 same speed signal to all operating fans")
    st_o = p.out("rlf_stage_o", "Relief fan stage", "", share="ahu.rlf_stage")
    p.xfer(stage, out=st_o, label="export stage")
    # ---- exhaust / relief damper output ---------------------------------------------------------------------------------------------
    p.new_page("exhaust_output")
    ex = p.out("exh_damper", "Relief / exhaust damper command", "%", share="ahu.exh_damper")
    p.add(ex_m1, ex_m3, ex_m4, out=ex, label="relief/exhaust damper (method selects one term)")
    return p


# =========================================================================================================
# 7. g36_ahub_req - plant requests (5.16.16) with Importance-Multiplier and Request-Hours (5.1.14.2)
# =========================================================================================================
def prog_requests(reg):
    p = PB(reg, "g36_ahub_req", "G36 5.16.16 chilled-water / hot-water requests, 5.1.14.2 request-hours")
    sf = IA(p, "ahu.sf_run")
    sat = IA(p, "ahu.sat")
    ssp = IA(p, "ahu.sat_sp")
    f_un = IA(p, "ahu.f_un")
    rh_rst = IA(p, "ahu.rh_reset")
    sok = IA(p, "ahu.system_ok")
    has_htg = PA(p, "ahu.has_htg")
    cwv = p.inp("chw_valve", "Cooling coil (CHW) valve position", "%", "AV", 0, share="ahu.chw_valve")
    hwv = p.inp("hw_valve", "Heating coil (HW) valve position", "%", "AV", 0, share="ahu.hw_valve")
    fq = p.inp("frz_hw_req", "Freeze protection hot-water plant requests", "#", "AV", 0, share="ahu.frz_hw_req")
    frz1 = p.inp("frz1", "Freeze stage 1 active", "", "BV", 0, share="ahu.frz1")
    frz3 = p.inp("frz3", "Freeze stage 3 active (incl. freeze-stat trip)", "", "BV", 0, share="ahu.frz3")
    gate = p.par("gate_fan", "Generate requests only while supply fan proven ON (1/0)", "", 0, "BV",
                 note="standard silent: 0 = literal reading (default); 1 stops requests from an idle unit's SAT")
    m_c = p.par("mult_chw", "Importance-Multiplier, CHW reset requests", "x", 1, note="5.1.14.2.a.1 default 1")
    m_h = p.par("mult_hw", "Importance-Multiplier, HW reset requests", "x", 1, note="5.1.14.2.a.1 default 1")
    c3 = p.par("c3_k", "CHW 3 requests: SAT above setpoint by", "K", 3, note="5.16.16.1.a: 3 C (5 F)")
    c2 = p.par("c2_k", "CHW 2 requests: SAT above setpoint by", "K", 2, note="5.16.16.1.b: 2 C (3 F)")
    cd = p.par("c_s", "CHW SAT request delay", "s", 120, note="5.16.16.1.a/b: 2 minutes")
    h3 = p.par("h3_k", "HW 3 requests: SAT below setpoint by", "K", 17, note="5.16.16.3.a: 17 C (30 F)")
    h2 = p.par("h2_k", "HW 2 requests: SAT below setpoint by", "K", 8, note="5.16.16.3.b: 8 C (15 F)")
    hd = p.par("h_s", "HW SAT request delay", "s", 300, note="5.16.16.3.a/b: 5 minutes")
    v_on = p.par("v_on", "Valve request on above", "%", 95, note="5.16.16.1.c / 5.16.16.3.c / 5.16.16.2.a / 5.16.16.4.a")
    v_off = p.par("v_off", "Valve request off below (reset requests)", "%", 85, note="5.16.16.1.c / .3.c: 85 %")
    vp_off = p.par("vp_off", "Valve request off below (plant requests)", "%", 10, note="5.16.16.2.a / .4.a: 10 %")
    ok = p.or_("!" + gate, sf, label="requests permitted (gate_fan)")
    # ---- 5.16.16.1 CHW reset requests -----------------------------------------------------------------------------
    p.new_page("chw")
    e = p.sub(sat, ssp, label="SAT - SATsp")
    t3 = p.dom(cd, p.and_(p.cmp(e, c3, label="SAT exceeds SP by 3 K"), ok, label="gate"), label="5.16.16.1.a 3 K for 2 min")
    t2 = p.dom(cd, p.and_(p.cmp(e, c2, label="SAT exceeds SP by 2 K"), ok, label="gate"), label="5.16.16.1.b 2 K for 2 min")
    mid = p.sub(v_on, p.mul(p.sub(v_on, v_off, label="95-85"), "0.5", label="half band"), label="band centre")
    half = p.mul(p.sub(v_on, v_off, label="95-85"), "0.5", label="half band")
    v1 = p.cmp(cwv, mid, half, half, label="5.16.16.1.c CHW valve > 95 % until < 85 %")
    n_c = p.mx(p.mx(p.mul(t3, "3", label="3 requests"), p.mul(t2, "2", label="2 requests"), label="max(3,2)"), p.mul(v1, ok, label="valve request"),
               label="5.16.16.1 requests (else-if chain)")
    raw_c = p.out("raw_chw", "AHU CHW reset requests before multiplier", "#", share="ahu.raw_r_chw")
    p.xfer(n_c, out=raw_c, label="requests before multiplier")
    rc = p.out("r_chw", "AHU CHW reset requests (after Importance-Multiplier)", "#", share="ahu.r_chw")
    p.mul(raw_c, m_c, out=rc, label="5.1.14.2.c requests x Importance-Multiplier")
    midp = p.add(vp_off, p.mul(p.sub(v_on, vp_off, label="95-10"), "0.5", label="half"), label="plant band centre")
    halfp = p.mul(p.sub(v_on, vp_off, label="95-10"), "0.5", label="plant half band")
    rcp = p.out("r_chw_plant", "Chiller plant request", "#", share="ahu.r_chw_plant")
    p.cmp(cwv, midp, halfp, halfp, out=rcp, kind="AV", label="5.16.16.2 CHW valve > 95 % until < 10 % (chiller plant request)")
    # ---- 5.16.16.3 HW reset requests -------------------------------------------------------------------------------
    p.new_page("hw")
    eh = p.sub(ssp, sat, label="SATsp - SAT")
    u3 = p.dom(hd, p.and_(p.cmp(eh, h3, label="SAT below SP by 17 K"), ok, has_htg, label="gate"), label="5.16.16.3.a 17 K for 5 min")
    u2 = p.dom(hd, p.and_(p.cmp(eh, h2, label="SAT below SP by 8 K"), ok, has_htg, label="gate"), label="5.16.16.3.b 8 K for 5 min")
    w1 = p.cmp(hwv, mid, half, half, label="5.16.16.3.c HW valve > 95 % until < 85 %")
    n_h = p.mx(p.mx(p.mul(u3, "3", label="3 requests"), p.mul(u2, "2", label="2 requests"), label="max(3,2)"), p.mul(p.mul(w1, ok, label="g"), has_htg, label="valve request"),
               label="5.16.16.3 requests (else-if chain)")
    raw_h = p.out("raw_hw", "AHU HW reset requests before multiplier", "#", share="ahu.raw_r_hw")
    p.xfer(n_h, out=raw_h, label="requests before multiplier")
    rh = p.out("r_hw", "AHU HW reset requests (after multiplier, with freeze protection requests)", "#", share="ahu.r_hw")
    p.mx(p.mul(raw_h, m_h, label="5.1.14.2.c requests x Importance-Multiplier"), fq, out=rh,
         label="5.1.14.2.c + 5.16.12.1/.3 HW reset requests (freeze adds two or more)")
    rhp = p.out("r_hw_plant", "Heating hot-water plant request", "#", share="ahu.r_hw_plant")
    p.mx(p.cmp(hwv, midp, halfp, halfp, label="5.16.16.4 HW valve > 95 % until < 10 %"), p.mul(p.or_(frz1, frz3, label="freeze stage 1 or 3 (5.16.12.1/.3)"), "1", label="freeze"), out=rhp,
         label="5.16.16.4 heating plant request (and freeze protection: plant active)")
    # ---- 5.1.14.2.a request-hours for the two reset-request types --------------------------------------------------
    p.new_page("request_hours")
    xmin = p.par("rh_x", "Request-Hours accumulator step x", "min", 5, note="5.1.14.2.a.2 default 5 min")
    rmax = p.par("rh_reset_h", "Automatic reset when run-hours exceed", "h", 400, note="5.1.14.2.a.5.i")
    cth = p.par("rh_cum", "Level 4 alarm Cum%-Request-Hours above", "%", 70, note="5.1.14.2.a.6")
    hth = p.par("rh_hours", "Level 4 alarm run-hours above", "h", 40, note="5.1.14.2.a.6")
    sec = p.mul(xmin, "60", label="x in seconds")
    tick = p._pt("scr", "rh_tick", "x-minute tick pulse", "", 0, "BV")
    p.dom(sec, "!" + tick, out=tick, label="x-minute tick pulse")
    nz = p.xfer("!" + f_un, label="mode other than Unoccupied", kind="BV")
    rt = p.blk("Runtime", [nz], label="system run-hours since commissioning (h)")
    base = p._pt("scr", "rh_base", "run-hours at last reset", "", 0, "AV")
    run_h = p.sub(rt, base, label="5.1.14.2.a.3 System Run-Hours Total")
    reset_c = p.or_(p.cmp(run_h, rmax, label="run-hours > 400"), rh_rst, label="5.1.14.2.a.5 automatic or operator reset")
    p.sw(reset_c, rt, base, out=base, label="run-hours baseline (reset)")
    for tag, raw, mult, name in (("chw", raw_c, m_c, "CHW"), ("hw", raw_h, m_h, "HW")):
        acc = p.out(f"rh_{tag}", f"Request-Hours {name} reset requests", "h", share=f"ahu.rh_{tag}")
        step = p.mul(p.mul(raw, p.and_(tick, sok, label="tick while SystemOK"), label="requests x tick"), p.div(xmin, "60", label="x/60 h"),
                     label="requests x x/60")
        p.sw(reset_c, "0", p.add(acc, step, label="accumulator + step"), out=acc, label=f"5.1.14.2.a.2/.5 {name} Request-Hours accumulator")
        cum = p.out(f"cum_{tag}", f"Cumulative %-Request-Hours {name}", "%", share=f"ahu.cum_{tag}")
        p.div(p.mul(acc, "100", label="x 100"), p.mx(run_h, "0.001", label="run-hours guard"), out=cum, label=f"5.1.14.2.a.4 {name} Cum%-Request-Hours")
        al = p.out(f"rh_cond_{tag}", f"{name} request-hours Level 4 alarm condition", "", "BV", share=f"ahu.rh_cond_{tag}")
        p.and_(p.cmp(mult, "0", label="multiplier > 0"), p.cmp(cum, cth, label="Cum% > 70"), p.cmp(run_h, hth, label="run-hours > 40"),
               out=al, label=f"5.1.14.2.a.6 {name} alarm condition")
    return p


# =========================================================================================================
# 8. g36_ahub_alarm - 5.16.13 alarms, 5.1.12 machinery, 5.1.19 hierarchical suppression and SystemOK
# =========================================================================================================
def powk14_hinges(p, x, lo=0.2, hi=1.2, step=0.05):
    """x**1.4 as a piecewise-linear function (no power block in the catalogue). Exact at the breakpoints."""
    pts = []
    v = lo
    while v < hi + 1e-9:
        pts.append(round(v, 6))
        v += step
    f = [q ** 1.4 for q in pts]
    xc = p.hll(str(hi), x, str(lo), label="x clamped to 0.2..1.2")
    slopes = [(f[i + 1] - f[i]) / (pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]
    terms = [p.mx(p.sub(xc, str(b), label=f"x - {b}"), "0", label=f"hinge {b}") for b in pts[:-1]]
    parts = [str(round(f[0], 9))]
    prev = 0.0
    for t, sl in zip(terms, slopes):
        parts.append(p.mul(t, str(round(sl - prev, 9)), label="slope increment"))
        prev = sl
    return sumn(p, parts, label="x^1.4 (piecewise-linear)")


def prog_alarms(reg):
    p = PB(reg, "g36_ahub_alarm", "G36 5.16.13 AHU alarms, 5.1.12 alarm rules, 5.1.19 suppression, SystemOK")
    sf = IA(p, "ahu.sf_run")
    cmd = IA(p, "ahu.sf_cmd")
    stat = IA(p, "ahu.sf_status")
    sat = IA(p, "ahu.sat")
    ssp = IA(p, "ahu.sat_sp")
    dsp = IA(p, "ahu.dsp")
    dspsp = IA(p, "ahu.dsp_sp")
    spd = IA(p, "ahu.sf_speed")
    vps = IA(p, "ahu.vps")
    bpm = p.par("bp_method", "Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking)",
                "", 1, share="ahu.bp_method")
    bp = p.inp("bldg_dp", "Building static pressure (5-min average)", "Pa", "AV", 12, share="ahu.bldg_dp")
    fdp = p.inp("filter_dp", "Filter differential pressure", "Pa", "AV", 0, share="ahu.filter_dp")
    f2 = p.inp("frz2", "Freeze stage 2 active", "", "BV", 0, share="ahu.frz2")
    f3 = p.inp("frz3", "Freeze stage 3 active", "", "BV", 0, share="ahu.frz3")
    rfc = p.inp("rf_cmd", "Return fan start command", "", "BV", 0, share="ahu.rf_cmd")
    rfs = p.inp("rf_status", "Return fan status", "", "BV", 0, share="ahu.rf_status")
    rl_c = [p.inp(f"rlf_cmd{i}", f"Relief fan {i} start command", "", "BV", 0, share=f"ahu.rlf_cmd{i}") for i in (1, 2)]
    rl_s = [p.inp(f"rlf_status{i}", f"Relief fan {i} status", "", "BV", 0, share=f"ahu.rlf_status{i}") for i in (1, 2)]
    rhc = [p.inp(f"rh_cond_{t}", f"{t.upper()} request-hours Level 4 condition", "", "BV", 0, share=f"ahu.rh_cond_{t}") for t in ("chw", "hw")]
    fdd = p.inp("fdd_any", "Any AFDD fault alarm active", "", "BV", 0, share="ahu.fdd_any")
    ack = p.inp("ack", "Operator alarm acknowledge", "", "BV", 0, share="ahu.alm_ack")
    maint = p.inp("maint", "AHU in maintenance mode", "", "BV", 0, share="ahu.maint", note="5.1.12.2")
    daily = p.inp("maint_daily", "Daily maintenance-mode reminder trigger (Schedule block pulse)", "", "BV", 0, share="ahu.maint_daily",
                  note="5.1.12.2.b scheduled time: from a Schedule block, not in the catalogue")
    chw_ok = p.inp("chw_ok", "CHW plant system SystemOK", "", "BV", 1, share="chw.system_ok")
    hw_ok = p.inp("hw_ok", "HW plant system SystemOK", "", "BV", 1, share="hw.system_ok")
    # ---- parameters ----------------------------------------------------------------------------------------------------
    mi = p.par("maint_h", "Maintenance interval", "h", 1500, note="5.16.13.1: 1500 hours")
    fan_d = p.par("fan_s", "Fan alarm delay", "s", 15, note="5.16.13.2: 15 s")
    dp100 = p.par("dp100", "DP100 filter high-limit DP at design airflow", "Pa", 250, note="3.1.4.4 (filter manufacturer) PLACEHOLDER")
    dpmin = p.par("filt_min", "Filter DP constant threshold (transducer accuracy)", "Pa", 12.5, note="5.16.13.3: 12.5 Pa (0.05 in.) or transducer accuracy")
    desq = p.par("des_flow", "Design supply airflow", "L/s", 1000, note="design value for % airflow; PLACEHOLDER")
    use_spd = p.par("use_speed", "Use fan speed as airflow indicator (1 = total airflow not known)", "", 0, "BV", note="5.16.13.3")
    fthr = p.par("filt_flow", "Filter alarm only above airflow fraction", "", 0.2, note="5.16.13.3: 20 %")
    fdel = p.par("filt_s", "Filter alarm delay", "s", 600, note="5.16.13.3: 10 minutes")
    hi_p = p.par("bp_hi", "High building pressure alarm limit", "Pa", 25, note="5.16.13.4: 25 Pa (0.10 in.)")
    lo_p = p.par("bp_lo", "Low building pressure alarm limit", "Pa", 0, note="5.16.13.5: 0 Pa")
    bpd = p.par("bp_s", "Building pressure alarm delay", "s", 300, note="5.16.13.4/.5: 5 minutes")
    esat = p.par("eps_sat", "SystemOK: SAT tolerance", "K", 1, note="5.1.19.3.b: threshold not defined; Table 5.16.14.7 eps_SAT")
    edsp = p.par("eps_dsp", "SystemOK: duct static pressure tolerance", "Pa", 25, note="5.1.19.3.b: Table 5.16.14.7 eps_DSP")
    sok_d = p.par("sok_s", "SystemOK: achieving setpoint for at least", "s", 300, note="5.1.19.3.b: 5 minutes")
    # ---- 5.16.13.1 maintenance interval -------------------------------------------------------------------------------------
    p.new_page("maintenance_interval")
    rt = p.blk("Runtime", [sf], label="supply fan runtime (h)")
    base = p._pt("scr", "mi_base", "runtime at last acknowledge", "", 0, "AV")
    hrs = p.sub(rt, base, label="hours since interval reset")
    a1 = cond_alarm(p, "a_maint", "AHU fan maintenance interval", p.cmp(hrs, mi, label="hours > 1500"), level=4, entry_s=0, ack=ack, maint=maint)
    p.sw(p.and_(ack, a1, label="acknowledged while alarm active"), rt, base, out=base, label="5.16.13.1 reset interval count when alarm acknowledged")
    # ---- 5.16.13.2 fan alarm ---------------------------------------------------------------------------------------------------
    p.new_page("fan_alarms")
    a2 = cond_alarm(p, "a_fan_start", "AHU fan commanded on, status off", p.and_(cmd, "!" + stat, label="cmd on, status off"), level=2, entry_s=15,
                    ack=ack, maint=maint, never_supp=True)
    a3 = cond_alarm(p, "a_fan_stop", "AHU fan commanded off, status on", p.and_("!" + cmd, stat, label="cmd off, status on"), level=4, entry_s=15,
                    ack=ack, maint=maint, never_supp=True)
    # the standard's fan-alarm rule applied to return and relief fans (5.16.9.8 uses a Level 2 relief fan alarm)
    a_rf = cond_alarm(p, "a_rf_start", "Return fan commanded on, status off", p.and_(rfc, "!" + rfs, label="RF cmd on, status off"), level=2, entry_s=15,
                      ack=ack, maint=maint, never_supp=True)
    rla = []
    for i in (1, 2):
        rla.append(cond_alarm(p, f"a_rlf{i}_start", f"Relief fan {i} commanded on, status off", p.and_(rl_c[i - 1], "!" + rl_s[i - 1], label=f"RLF{i} cmd on, status off"),
                              level=2, entry_s=15, ack=ack, maint=maint, never_supp=True))
        o = p.out(f"rlf_alarm{i}", f"Relief fan {i} Level 2 fan alarm (to relief staging)", "", "BV", share=f"ahu.rlf_alarm{i}")
        p.xfer(rla[-1], out=o, label=f"export relief fan {i} alarm")
    # ---- 5.16.13.3 filter -------------------------------------------------------------------------------------------------------
    p.new_page("filter")
    frac = p.sw(use_spd, p.div(spd, "100", label="speed fraction"), p.div(vps, p.mx(desq, "1", label="guard"), label="airflow fraction"),
                label="airflow fraction x")
    xk = powk14_hinges(p, frac)
    limo = p.out("filter_lim", "Filter DP alarm limit (larger of DP100*x^1.4 and 12.5 Pa)", "Pa", share="ahu.filter_lim")
    lim = p.mx(p.mul(dp100, xk, label="DPx = DP100 * x^1.4"), dpmin, out=limo, label="larger of alarm limit and 12.5 Pa")
    fc = p.and_(p.cmp(fdp, lim, label="filter DP > limit"), p.cmp(frac, fthr, label="airflow > 20 %"), sf, label="filter condition")
    a4 = cond_alarm(p, "a_filter", "Filter pressure drop high", fc, level=4, entry_s=600, ack=ack, maint=maint, hier_supp="0")
    # ---- 5.16.13.4/.5 building pressure ----------------------------------------------------------------------------------------
    p.new_page("building_pressure")
    has_s = any_of(p, bpm, [1, 2, 3], label="building pressure sensor required (5.16.7 options)")
    a5 = cond_alarm(p, "a_bp_hi", "High building pressure", p.and_(p.cmp(bp, hi_p, label="Pb > 25 Pa"), has_s, sf, label="high"), level=3, entry_s=300, ack=ack, maint=maint)
    a6 = cond_alarm(p, "a_bp_lo", "Low building pressure", p.and_(p.cmp(lo_p, bp, label="Pb < 0 Pa"), has_s, sf, label="low"), level=4, entry_s=300, ack=ack, maint=maint)
    # ---- freeze alarms (5.16.12.2 / 5.16.12.3) ---------------------------------------------------------------------------------------
    p.new_page("freeze_alarms")
    a7 = cond_alarm(p, "a_frz2", "Freeze stage 2: minimum ventilation interrupted", f2, level=3, entry_s=0, ack=ack, maint=maint)
    a8 = cond_alarm(p, "a_frz3", "Freeze stage 3: unit shut down by freeze protection", f3, level=2, entry_s=0, ack=ack, maint=maint)
    # ---- request-hours alarms (5.1.14.2.a.6) ----------------------------------------------------------------------------------------
    p.new_page("request_hours_alarms")
    a9 = cond_alarm(p, "a_rh_chw", "CHW reset requests driven by this AHU (Cum%-Request-Hours)", rhc[0], level=4, entry_s=0, ack=ack, maint=maint)
    a10 = cond_alarm(p, "a_rh_hw", "HW reset requests driven by this AHU (Cum%-Request-Hours)", rhc[1], level=4, entry_s=0, ack=ack, maint=maint)
    # ---- maintenance-mode daily reminder (5.1.12.2.b) -------------------------------------------------------------------------------
    p.new_page("maintenance_mode")
    md = p.out("a_maint_daily", "Device still in maintenance mode (daily, Level 3)", "", "BV", share="alarm.ahu_a_maint_daily")
    p.and_(maint, daily, out=md, label="5.1.12.2.b daily Level 3 reminder at the scheduled time")
    # ---- SystemOK (5.1.19.2-.4) ----------------------------------------------------------------------------------------------------
    p.new_page("system_ok")
    ok_sat = p.and_(p.cmp(p.add(ssp, esat, label="SATsp + tol"), sat, label="SAT below SP + tol"), p.cmp(sat, p.sub(ssp, esat, label="SATsp - tol"), label="SAT above SP - tol"),
                    label="SAT within tolerance")
    ok_dsp = p.and_(p.cmp(p.add(dspsp, edsp, label="DSPsp + tol"), dsp, label="DSP below SP + tol"), p.cmp(dsp, p.sub(dspsp, edsp, label="DSPsp - tol"), label="DSP above SP - tol"),
                    label="DSP within tolerance")
    ach = p.dom(sok_d, p.and_(sf, ok_sat, ok_dsp, label="proven ON and at setpoints"), label="5.1.19.3.a/b achieving setpoints for 5 min")
    inh = []
    for key, nm, a, lvl in (("fan_start", "supply fan failure to start", a2, 2), ("rf", "return fan failure", a_rf, 2), ("rlf1", "relief fan 1 failure", rla[0], 2),
                            ("rlf2", "relief fan 2 failure", rla[1], 2), ("frz2", "freeze stage 2", a7, 3), ("frz3", "freeze stage 3", a8, 2),
                            ("bp_hi", "high building pressure", a5, 3), ("fdd", "AFDD fault", fdd, 3), ("fan_stop", "supply fan failure to stop", a3, 4),
                            ("maint", "fan maintenance interval", a1, 4), ("filter", "filter", a4, 4), ("bp_lo", "low building pressure", a6, 4)):
        use = p.par(f"inh_{key}", f"Alarm inhibits SystemOK: {nm} (1/0)", "", 1 if lvl <= 3 else 0, "BV", note="5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice")
        inh.append(p.and_(a, use, label=f"{nm} inhibits SystemOK"))
    sk = p.out("system_ok", "AHU SystemOK (5.1.19)", "", "BV", share="ahu.system_ok")
    p.and_(ach, "!" + p.or_(*inh, label="any inhibiting alarm"), out=sk, label="5.1.19.3 SystemOK: proven ON, at setpoints 5 min, ready to serve")
    return p


# =========================================================================================================
# 9. g36_ahub_afdd - 5.16.14 automatic fault detection and diagnostics
# =========================================================================================================
def sqrt_nr(p, a, iters=6, label="sqrt"):
    """Square root by Newton iteration (no sqrt block in the catalogue): y <- (y + a/y)/2, start (a+1)/2, a > 0."""
    a = p.mx(a, "0.0001", label=f"{label} arg guard")
    y = p.mul(p.add(a, "1", label=f"{label} a+1"), "0.5", label=f"{label} start")
    for i in range(iters):
        y = p.mul(p.add(y, p.div(a, p.mx(y, "0.0001", label="guard"), label=f"{label} a/y"), label=f"{label} y+a/y"), "0.5", label=f"{label} iteration {i + 1}")
    return y


FC_DEF = OrderedDict([
    (1, ("DSP too low with fan at full speed", "all", None)),
    (2, ("MAT too low; should be between RAT and OAT", "all", "mat")),
    (3, ("MAT too high; should be between RAT and OAT", "all", "mat")),
    (4, ("Too many changes in operating state", "all", None)),
    (5, ("SAT too low; should be higher than MAT", (1,), "mat")),
    (6, ("OA fraction too low or too high; should equal %OAmin", (1, 4), None)),
    (7, ("SAT too low in full heating", (1,), "htg")),
    (8, ("SAT and MAT should be approximately equal", (2,), "mat")),
    (9, ("OAT too high for free cooling without mechanical cooling", (2,), None)),
    (10, ("OAT and MAT should be approximately equal", (3,), "mat")),
    (11, ("OAT too low for mechanical cooling", (3,), None)),
    (12, ("SAT too high; should be less than MAT", (2, 3, 4), "mat")),
    (13, ("SAT too high in full cooling", (3, 4), None)),
    (14, ("Temperature drop across inactive cooling coil", (1, 2), None)),
    (15, ("Temperature rise across inactive heating coil", (2, 3, 4), None)),
])
FC_LOWT = (5, 7)        # low-temperature alarms (5.1.19.5.b: suppressed when the heating-water system is not OK) - interpretation
FC_HIGHT = (12, 13)     # high-temperature alarms (5.1.19.5.a: suppressed when the cooling-water system is not OK) - interpretation


def prog_afdd(reg):
    p = PB(reg, "g36_ahub_afdd", "G36 5.16.14 AHU automatic fault detection and diagnostics (FC#1-FC#15)")
    sf = IA(p, "ahu.sf_run")
    sat = IA(p, "ahu.sat")
    ssp = IA(p, "ahu.sat_sp")
    dsp = IA(p, "ahu.dsp")
    dspsp = IA(p, "ahu.dsp_sp")
    spd = IA(p, "ahu.sf_speed")
    vps = IA(p, "ahu.vps")
    oat = IA(p, "site.oat")
    has_htg = PA(p, "ahu.has_htg")
    zm = [IA(p, f"zone.mode{i}") for i in (1, 2, 3, 4)]
    mat = p.inp("mat", "Mixed air temperature (averaging sensor)", C, "AV", 15, share="ahu.mat")
    rat = p.inp("rat", "Return air temperature", C, "AV", 23, share="ahu.rat")
    hc = p.inp("hw_valve", "Heating coil valve command HC", "%", "AV", 0, share="ahu.hw_valve")
    cc = p.inp("chw_valve", "Cooling coil valve command CC", "%", "AV", 0, share="ahu.chw_valve")
    ret = p.inp("ret_pos", "Return air damper command", "%", "AV", 100, share="ahu.ret_damper")
    eco = p.inp("eco_pos", "Economizer OA damper command", "%", "AV", 0, share="ahu.eco_damper")
    maxra = p.inp("maxra_p", "MaxRA-P", "%", "AV", 100, share="ahu.maxra_p")
    minp = p.inp("minoa_p", "MinOA-P", "%", "AV", 0, share="ahu.minoa_p")
    msp = p.inp("minoa_sp", "Active minimum OA setpoint MinOAsp", "L/s", "AV", 0, share="ahu.minoa_sp")
    oaf = p.inp("oa_flow", "Outdoor airflow measurement (AFMS)", "L/s", "AV", 0, share="ahu.oa_flow")
    ccet_i = p.inp("ccet", "Cooling coil entering temperature (dedicated sensor)", C, "AV", 15, share="ahu.ccet")
    cclt_i = p.inp("cclt", "Cooling coil leaving temperature (dedicated sensor)", C, "AV", 13, share="ahu.cclt")
    hcet_i = p.inp("hcet", "Heating coil entering temperature (dedicated sensor)", C, "AV", 15, share="ahu.hcet")
    hclt_i = p.inp("hclt", "Heating coil leaving temperature (dedicated sensor)", C, "AV", 13, share="ahu.hclt")
    bpm = p.par("bp_method", "Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking)",
                "", 1, share="ahu.bp_method")
    oactl = p.par("oa_ctl", "Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS)", "", 2, share="ahu.oa_ctl")
    has_mat = p.par("has_mat", "MAT sensor installed (1 yes)", "", 1, "BV", share="ahu.has_mat", note="FC#2,3,5,8,10,12 omitted if no MAT sensor")
    sep_s = p.par("sep_sensors", "Dedicated coil entering/leaving sensors installed (1 yes)", "", 0, "BV", note="5.16.14.5.k-n: else MAT/SAT")
    use_oaf = p.par("use_afms", "Use outdoor-air AFMS for %OA (1) instead of (MAT-RAT)/(OAT-RAT) (0)", "", 0, "BV", note="5.16.14.6.b")
    ack = p.inp("ack", "Operator alarm acknowledge", "", "BV", 0, share="ahu.alm_ack")
    maint = p.inp("maint", "AHU in maintenance mode", "", "BV", 0, share="ahu.maint")
    chw_ok = p.inp("chw_ok", "CHW plant system SystemOK", "", "BV", 1, share="chw.system_ok")
    hw_ok = p.inp("hw_ok", "HW plant system SystemOK", "", "BV", 1, share="hw.system_ok")
    test_cmd = p.inp("fdd_test", "AFDD test mode command (operator)", "", "BV", 0, share="ahu.fdd_test", note="5.16.14.14")
    # Table 5.16.14.7 internal variables (SI as printed, p.137-138)
    tsf = p.par("tsf", "TSF temperature rise across supply fan", "K", 1, note="Table 5.16.14.7: 1 C (2 F)")
    tmin = p.par("tmin", "TMIN min |OAT-RAT| to evaluate FC#6", "K", 6, note="Table 5.16.14.7: 6 C (10 F)")
    e_sat = p.par("e_sat", "eps_SAT SAT sensor error", "K", 1, note="Table 5.16.14.7: 1 C (2 F)")
    e_rat = p.par("e_rat", "eps_RAT RAT sensor error", "K", 1, note="Table 5.16.14.7: 1 C (2 F)")
    e_mat = p.par("e_mat", "eps_MAT MAT sensor error", "K", 3, note="Table 5.16.14.7: 3 C (5 F)")
    e_oat = p.par("e_oat", "eps_OAT OAT sensor error", "K", 1, note="Table 5.16.14.7: 1 C local sensor, 3 C if global sensor")
    e_ccet = p.par("e_ccet", "eps_CCET cooling coil entering sensor error", "K", 3, note="Table 5.16.14.7: equals eps_MAT (3 C) or dedicated sensor error")
    e_cclt = p.par("e_cclt", "eps_CCLT cooling coil leaving sensor error", "K", 1, note="Table 5.16.14.7: equals eps_SAT (1 C) or dedicated sensor error")
    e_hcet = p.par("e_hcet", "eps_HCET heating coil entering sensor error", "K", 3, note="Table 5.16.14.7: equals eps_MAT (3 C) or dedicated sensor error")
    e_hclt = p.par("e_hclt", "eps_HCLT heating coil leaving sensor error", "K", 1, note="Table 5.16.14.7: equals eps_SAT (1 C) or dedicated sensor error")
    e_f = p.par("e_f", "eps_F airflow error threshold", "%", 30, note="Table 5.16.14.7: 30 %")
    e_v = p.par("e_vfd", "eps_VFDSPD VFD speed error", "%", 5, note="Table 5.16.14.7: 5 %")
    e_d = p.par("e_dsp", "eps_DSP duct static pressure error", "Pa", 25, note="Table 5.16.14.7: 25 Pa (0.1 in.)")
    osmax = p.par("os_max", "OSMAX max operating-state changes in 60 min", "#", 7, note="Table 5.16.14.7: 7")
    moded = p.par("mode_delay", "ModeDelay", "min", 30, note="Table 5.16.14.7: 30 minutes")
    alarmd = p.par("alarm_delay", "AlarmDelay", "min", 30, note="Table 5.16.14.7: 30 minutes")
    testd = p.par("test_delay", "TestModeDelay", "min", 120, note="Table 5.16.14.7: 120 minutes")
    osd = p.par("os_tol", "Damper/valve position equality tolerance (operating state)", "%", 0.1, note="implementation: '=' on commanded positions")
    sp_per = [p.par(f"per_{k}", f"Averaging sample period {k}", "s", 60, note="5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window")
              for k in ("sat", "mat", "rat", "oat", "dsp", "ccet", "cclt", "hcet", "hclt")]
    fh_c = p.par("fan_heat_cc", "FC#14 includes fan heat factor TSF (1/0)", "", 1, "BV", note="Table 5.16.14.8 footnote")
    fh_h = p.par("fan_heat_hc", "FC#15 includes fan heat factor TSF (1/0)", "", 1, "BV", note="Table 5.16.14.8 footnote")
    # ---- 5.16.14.6.a rolling averages --------------------------------------------------------------------------------
    p.new_page("averages")
    off = p.xfer("!" + sf, label="preload averages while AHU off", kind="BV")
    ccet_v = p.sw(sep_s, ccet_i, mat, label="CCET: dedicated sensor or MAT")
    cclt_v = p.sw(sep_s, cclt_i, sat, label="CCLT: dedicated sensor or SAT")
    hcet_v = p.sw(sep_s, hcet_i, mat, label="HCET: dedicated sensor or MAT")
    hclt_v = p.sw(sep_s, hclt_i, sat, label="HCLT: dedicated sensor or SAT")
    A = {}
    for (k, x), per in zip((("sat", sat), ("mat", mat), ("rat", rat), ("oat", oat), ("dsp", dsp), ("ccet", ccet_v), ("cclt", cclt_v),
                            ("hcet", hcet_v), ("hclt", hclt_v)), sp_per):
        pl = p._pt("scr", f"pl_{k}", f"{k} sampling pulse", "", 0, "BV")
        p.dom(per, "!" + pl, out=pl, label=f"{k} sampling pulse")
        A[k] = window_avg(p, x, 5, pl, off, f"av_{k}", f"{k.upper()}avg")
    # ---- 5.16.14.6.b/.c %OA, %OAmin -------------------------------------------------------------------------------------
    p.new_page("oa_fraction")
    den = p.sub(A["oat"], A["rat"], label="OATavg - RATavg")
    den_g = p.sw(p.cmp(p.mx(den, p.mul(den, "-1", label="-x"), label="|x|"), "0.01", label="|den| > 0.01"), den, "0.01", label="denominator guard")
    pct_t = p.mul(p.div(p.sub(A["mat"], A["rat"], label="MATavg - RATavg"), den_g, label="(MAT-RAT)/(OAT-RAT)"), "100", label="%OA from temperatures")
    pct_f = p.mul(p.div(oaf, p.mx(vps, "1", label="airflow guard"), label="OA flow / total"), "100", label="%OA from AFMS")
    pct_oa = p.sw(use_oaf, pct_f, pct_t, label="5.16.14.6.b %OA")
    pct_min = p.mul(p.div(msp, p.mx(vps, "1", label="airflow guard"), label="MinOAsp / total airflow"), "100", label="5.16.14.6.c %OAmin")
    pa_o = p.out("pct_oa", "Actual outdoor air fraction %OA", "%", share="ahu.pct_oa")
    p.xfer(pct_oa, out=pa_o, label="export %OA")
    pm_o = p.out("pct_oamin", "Active minimum outdoor air fraction %OAmin", "%", share="ahu.pct_oamin")
    p.xfer(pct_min, out=pm_o, label="export %OAmin")
    # ---- operating state (5.16.14.2-.4) --------------------------------------------------------------------------------
    p.new_page("operating_state")
    rf = any_of(p, bpm, [3, 4], label="return-fan unit (5.16.14.2)")
    com = eq(p, oactl, 3, label="common damper (5.16.14.4)")
    q = p.sw(rf, ret, eco, label="position used for the operating state")
    hi_b = p.sw(rf, maxra, "100", label="upper bound: MaxRA-P (return fan) or 100 %")
    lo_b = p.sw(p.and_("!" + rf, com, label="relief, common damper"), minp, "0", label="lower bound: MinOA-P (common) or 0 %")
    def near(x, b, label):
        return p.blk("Within", {"High Limit": p.add(b, osd, label="b + tol"), "Input": x, "Low Limit": p.sub(b, osd, label="b - tol")}, label=label)
    at_lo = near(q, lo_b, "position at lower bound")
    at_hi = near(q, hi_b, "position at upper bound")
    minoa_end = p.sw(rf, at_hi, at_lo, kind="BV", label="minimum-OA end (return damper at MaxRA-P / economizer at minimum)")
    full_end = p.sw(rf, at_lo, at_hi, kind="BV", label="full-economizer end (return damper at 0 / economizer at 100 %)")
    mid = p.and_(p.cmp(q, p.add(lo_b, osd, label="lower + tol"), label="position above the lower bound"),
                 p.cmp(p.sub(hi_b, osd, label="upper - tol"), q, label="position below the upper bound"), label="strictly between the bounds")
    hc_p = p.cmp(hc, "0", label="HC > 0")
    cc_p = p.cmp(cc, "0", label="CC > 0")
    os1 = p.and_(hc_p, "!" + cc_p, minoa_end, label="OS#1 heating")
    os2 = p.and_("!" + hc_p, "!" + cc_p, mid, label="OS#2 free cooling, modulating OA")
    os3 = p.and_("!" + hc_p, cc_p, full_end, label="OS#3 mechanical + economizer cooling")
    os4 = p.and_("!" + hc_p, cc_p, minoa_end, label="OS#4 mechanical cooling, minimum OA")
    osn = p.sw(os1, "1", p.sw(os2, "2", p.sw(os3, "3", p.sw(os4, "4", "5", label="OS#5"), label="OS#3?"), label="OS#2?"), label="operating state number")
    os_o = p.out("os", "AHU operating state (1-5)", "", share="ahu.os")
    p.xfer(osn, out=os_o, label="export operating state")
    # ---- 5.16.14.6.d changes in OS during the previous 60 minutes ------------------------------------------------------------
    p.new_page("os_changes")
    prev = p._pt("scr", "os_prev", "previous operating state", "", 0, "AV")
    chg = p.xfer("!" + p.blk("Within", {"High Limit": prev, "Input": osn, "Low Limit": prev}, label="OS unchanged", kind="BV"),
                 label="operating state changed this scan", kind="BV")
    mpl = pulse(p, 60, "min_pulse", "1-minute pulse")
    bins = []
    for k in range(59, 0, -1):
        bins.append((k, p._pt("scr", f"os_bin{k}", f"OS changes in minute -{k}", "", 0, "AV")))
    cur = p._pt("scr", "os_cur", "OS changes in the current minute", "", 0, "AV")
    bmap = dict(bins)
    for k, pt in bins:
        src = cur if k == 1 else bmap[k - 1]
        p.sw(mpl, src, pt, out=pt, label=f"OS change history minute -{k}")
    p.sw(mpl, chg, p.add(cur, chg, label="current + event"), out=cur, label="OS changes, current minute")
    osc = p.out("os_changes", "Number of operating-state changes in the previous 60 minutes", "#", share="ahu.os_changes")
    p.xfer(sumn(p, [cur] + [bmap[k] for k in range(1, 60)], label="5.16.14.6.d sum over 60 minutes"), out=osc, label="export OS changes")
    p.xfer(osn, out=prev, label="store previous operating state (LAST)")
    # ---- suspension (5.16.14.11) and test mode (5.16.14.14) ------------------------------------------------------------------
    p.new_page("suspend")
    modes_changed = []
    prevm = []
    for i, z in enumerate(zm, start=1):
        pm = p._pt("scr", f"zm_prev{i}", f"zone group {i} previous mode", "", 6, "AV")
        prevm.append((z, pm))
        modes_changed.append(p.xfer("!" + p.blk("Within", {"High Limit": pm, "Input": z, "Low Limit": pm}, label=f"zone group {i} mode unchanged", kind="BV"),
                                    label=f"zone group {i} mode changed", kind="BV"))
    anychg = p.or_(*modes_changed, label="mode of any Zone Group changed")
    tst = p.dob(p.mul(testd, "60", label="TestModeDelay s"), p.blk("SingleShot", [test_cmd], label="test mode command edge", kind="BV"), label="5.16.14.14 test mode active")
    md_s = p.sw(tst, "0", p.mul(moded, "60", label="ModeDelay s"), label="ModeDelay (0 in test mode)")
    ad_s = p.sw(tst, "0", p.mul(alarmd, "60", label="AlarmDelay s"), label="AlarmDelay (0 in test mode)")
    hold = p.dob(md_s, anychg, label="5.16.14.11.b ModeDelay after a mode change")
    susp = p.or_("!" + sf, hold, label="5.16.14.11 evaluation suspended: AHU not operating or ModeDelay")
    # ---- fault conditions (Table 5.16.14.8) ----------------------------------------------------------------------------------
    p.new_page("fault_conditions")
    sat_a, mat_a, rat_a, oat_a, dsp_a = A["sat"], A["mat"], A["rat"], A["oat"], A["dsp"]
    tsf_c = p.mul(tsf, fh_c, label="TSF* (cooling coil)")
    tsf_h = p.mul(tsf, fh_h, label="TSF* (heating coil)")
    sq_8 = sqrt_nr(p, p.add(p.mul(e_sat, e_sat, label="eps_SAT^2"), p.mul(e_mat, e_mat, label="eps_MAT^2"), label="eps_SAT^2+eps_MAT^2"), label="sqrt FC#8")
    sq_10 = sqrt_nr(p, p.add(p.mul(e_mat, e_mat, label="eps_MAT^2"), p.mul(e_oat, e_oat, label="eps_OAT^2"), label="eps_MAT^2+eps_OAT^2"), label="sqrt FC#10")
    sq_14 = sqrt_nr(p, p.add(p.mul(e_ccet, e_ccet, label="eps_CCET^2"), p.mul(e_cclt, e_cclt, label="eps_CCLT^2"), label="eps_CCET^2+eps_CCLT^2"), label="sqrt FC#14")
    sq_15 = sqrt_nr(p, p.add(p.mul(e_hcet, e_hcet, label="eps_HCET^2"), p.mul(e_hclt, e_hclt, label="eps_HCLT^2"), label="eps_HCET^2+eps_HCLT^2"), label="sqrt FC#15")
    def absx(x, label):
        return p.mx(x, p.mul(x, "-1", label="-x"), label=label)
    c = {}
    c[1] = p.and_(p.cmp(p.sub(dspsp, e_d, label="DSPSP - eps"), dsp_a, label="DSPavg < DSPSP - eps_DSP"),
                  ge(p, spd, p.sub("99", e_v, label="99 - eps_VFDSPD"), label="VFDSPD >= 99 % - eps_VFDSPD"), label="FC#1")
    c[2] = p.cmp(p.sub(p.mn(p.sub(rat_a, e_rat, label="RATavg - eps"), p.sub(oat_a, e_oat, label="OATavg - eps"), label="min"), e_mat, label="min - eps_MAT"),
                 mat_a, label="FC#2 MATavg + eps_MAT < min(...)")
    c[3] = p.cmp(p.sub(mat_a, e_mat, label="MATavg - eps_MAT"), p.mx(p.add(rat_a, e_rat, label="RAT+eps"), p.add(oat_a, e_oat, label="OAT+eps"), label="max"),
                 label="FC#3 MATavg - eps_MAT > max(...)")
    c[4] = p.cmp(osc, osmax, label="FC#4 OS > OSMAX")
    c[5] = le(p, p.add(sat_a, e_sat, label="SAT + eps_SAT"), p.add(p.sub(mat_a, e_mat, label="MAT - eps_MAT"), tsf, label="+ TSF"),
              label="FC#5 SATavg + eps_SAT <= MATavg - eps_MAT + TSF")
    c[6] = p.and_(ge(p, absx(p.sub(rat_a, oat_a, label="RAT-OAT"), "|RAT-OAT|"), tmin, label="|RATavg - OATavg| >= TMIN"),
                  p.cmp(absx(p.sub(pct_oa, pct_min, label="%OA - %OAmin"), "|%OA-%OAmin|"), e_f, label="|%OA - %OAmin| > eps_F"), label="FC#6")
    c[7] = p.and_(p.cmp(p.sub(ssp, e_sat, label="SATSP - eps"), sat_a, label="SATavg < SATSP - eps_SAT"), ge(p, hc, "99", label="HC >= 99 %"), label="FC#7")
    c[8] = p.cmp(absx(p.sub(p.sub(sat_a, tsf, label="SAT - TSF"), mat_a, label="SAT - TSF - MAT"), "|SAT-TSF-MAT|"), sq_8, label="FC#8")
    c[9] = p.cmp(p.sub(oat_a, e_oat, label="OATavg - eps_OAT"), p.add(p.sub(ssp, tsf, label="SATSP - TSF"), e_sat, label="+ eps_SAT"), label="FC#9")
    c[10] = p.cmp(absx(p.sub(mat_a, oat_a, label="MAT-OAT"), "|MAT-OAT|"), sq_10, label="FC#10")
    c[11] = p.cmp(p.sub(p.sub(ssp, tsf, label="SATSP - TSF"), e_sat, label="- eps_SAT"), p.add(oat_a, e_oat, label="OATavg + eps_OAT"), label="FC#11")
    c[12] = ge(p, p.sub(p.sub(sat_a, e_sat, label="SAT - eps"), tsf, label="- TSF"), p.add(mat_a, e_mat, label="MAT + eps"),
               label="FC#12 SATavg - eps_SAT - TSF >= MATavg + eps_MAT")
    c[13] = p.and_(p.cmp(sat_a, p.add(ssp, e_sat, label="SATSP + eps"), label="SATavg > SATSP + eps_SAT"), ge(p, cc, "99", label="CC >= 99 %"), label="FC#13")
    c[14] = ge(p, p.sub(A["ccet"], A["cclt"], label="CCETavg - CCLTavg"), p.add(sq_14, tsf_c, label="sqrt + TSF*"), label="FC#14")
    c[15] = ge(p, p.sub(A["hclt"], A["hcet"], label="HCLTavg - HCETavg"), p.add(sq_15, tsf_h, label="sqrt + TSF*"), label="FC#15")
    # ---- applicability, omissions, delay, alarms ---------------------------------------------------------------------------------
    p.new_page("fdd_alarms")
    fdd_out = []
    for fc, (desc, os_set, need) in FC_DEF.items():
        app = None if os_set == "all" else any_of(p, osn, list(os_set), label=f"FC#{fc} applies in OS")
        gates = [c[fc], "!" + susp]
        if app is not None:
            gates.append(app)
        if need == "mat":
            gates.append(has_mat)
        elif need == "htg":
            gates.append(has_htg)
        cond = p.and_(*gates, label=f"FC#{fc} condition (applicable OS, not suspended)")
        opsup = p.par(f"sup_fc{fc}", f"Operator suppresses FC#{fc} alarm (1 = suppress)", "", 0, "BV", note="5.16.14.10")
        hs = [opsup]
        if fc in FC_LOWT:
            hs.append("!" + hw_ok)
        if fc in FC_HIGHT:
            hs.append("!" + chw_ok)
        hsup = p.or_(*hs, label=f"FC#{fc} suppressed (operator / hierarchical)") if len(hs) > 1 else hs[0]
        a = cond_alarm(p, f"fc{fc:02d}", f"FC#{fc} {desc}", cond, level=3, entry_s=1800, ack=ack, maint=maint, hier_supp=hsup, entry_pt=ad_s)
        fdd_out.append(a)
    anyf = p.out("fdd_any", "Any AFDD fault alarm active", "", "BV", share="ahu.fdd_any")
    p.or_(*fdd_out, out=anyf, label="any AFDD fault alarm")
    for z, pm in prevm:
        p.xfer(z, out=pm, label="store previous zone group mode (LAST)")
    return p


# =========================================================================================================
# build
# =========================================================================================================
ROOT = os.path.dirname(HERE)
AV_BASE, BV_BASE = 2000, 2000      # AV/BV 2000.. : inside the P864 DDC range AV 1-5000, clear of ahu_a (400-487, 500-999) and the demo ids

ORDER = [("vent", prog_vent), ("econ", prog_econ_limit), ("freeze", prog_freeze), ("minoa", prog_minoa), ("map", prog_map),
         ("bp", prog_bp), ("req", prog_requests), ("alarm", prog_alarms), ("afdd", prog_afdd)]


def build(av_base=AV_BASE, bv_base=BV_BASE, nz=8, only=None):
    """Build the ahu_b programs into one registry (shared keys share instance numbers; ahu_a's interface is pre-seeded).
    `only` (iterable of keys) builds a subset - used by the tests; instance numbers then differ from the full build."""
    reg = BigReg(av_base, bv_base)
    seed_a(reg)
    progs = OrderedDict()
    for key, fn in ORDER:
        if only is not None and key not in only:
            continue
        progs[key] = fn(reg, nz) if key == "vent" else fn(reg)
    return reg, progs


def write_all(outdir=None):
    outdir = outdir or os.path.join(ROOT, "importable", "ahu_b")
    reg, progs = build()
    res = {}
    for k, p in progs.items():
        errs, warns = p.build_zip(outdir)
        res[k] = (errs, warns)
    return reg, progs, res


if __name__ == "__main__":
    reg, progs, res = write_all()
    tot = 0
    for k, p in progs.items():
        nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output", "Comment"))
        tot += nb
        lag = sum(1 for w in res[k][1] if "one-scan lag" in w)
        oth = [w for w in res[k][1] if "one-scan lag" not in w]
        print(f"{p.name:20s} blocks {nb:4d} errors {len(res[k][0])} warnings {len(oth)} (+{lag} intentional one-scan-lag)")
    print("total blocks", tot, "| next AV", reg.next["AV"], "next BV", reg.next["BV"])
