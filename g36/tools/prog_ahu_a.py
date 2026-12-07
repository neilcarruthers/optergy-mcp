"""
prog_ahu_a.py - ASHRAE Guideline 36-2021 conformance rewrite, area `ahu_a`.

Sections: 5.15 (AHU system modes), 5.16.1 (supply fan start/stop, Vps, static pressure reset + control),
5.16.2.1 / 5.16.2.2 (SAT loop enable, SAT setpoint reset with T-max T&R), the SAT control loop itself and the
heating/cooling-coil legs of the loop map (5.16.2.3 Figure legs), plus the generic T&R logic (5.1.14.2-.4) used by both resets.
The damper legs of Figure 5.16.2.3 (economizer / return / relief) belong to `ahu_b`.

Programs (execution order = list order in build()):
    g36_ahu_mode_fan     5.15.1, 5.16.1.1   modes, supply fan command/proven, Vps
    g36_ahu_sp_reset     5.16.1.2, 5.16.1.3 zone SP requests (x Importance-Multiplier), request-hours, T&R, fan speed loop
    g36_ahu_sat_reset    5.16.2.1-5.16.2.3  zone SAT requests, T-max T&R, SAT setpoint, SAT loop, coil legs

Shared points have FIXED instance numbers (IFACE table below, documented in interfaces/ahu_a.md): AV/BV 400..487 are
reserved for the interface; local points/scratch are allocated from AV 500 / BV 420 upward.

OFFLINE ONLY. Nothing here talks to a controller.  Run `python3 tools/prog_ahu_a.py` to write importable files + docs.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from g36lib import Registry, Prog  # noqa: E402
import prog_general as _G  # noqa: E402

ROOT = os.path.dirname(HERE)
NZG = 4      # zone-group mode slots
NZ = 8       # zone slots for flow totalisation / requests

# zone-group / AHU mode enum (same as zone.mode in CONVENTIONS.md)
M_OCC, M_WU, M_CD, M_SB, M_SU, M_UN = 1, 2, 3, 4, 5, 6

# ------------------------------------------------------------------------------------------------
# Interface table: key -> (kind, instance, name, unit, default, owner, role)
# role: OUT produced by owner, IN consumed (owner = who must produce / operator / field), PAR parameter
# ------------------------------------------------------------------------------------------------
M, S, T = "g36_ahu_mode_fan", "g36_ahu_sp_reset", "g36_ahu_sat_reset"
IFACE = {}


def _if(key, kind, inst, name, unit, default, owner, role, note=""):
    IFACE[key] = dict(kind=kind, inst=inst, name=name, unit=unit, default=default, owner=owner, role=role, note=note)


for i, (k, n) in enumerate((("f_occ", "Occupied"), ("f_cd", "Cooldown"), ("f_su", "Setup"), ("f_wu", "Warmup"),
                            ("f_sb", "Setback"), ("f_un", "Unoccupied"))):
    _if(f"ahu.{k}", "BV", 400 + i, f"AHU mode flag {n} (exclusive, 5.15.1 hierarchy)", "", 0, M, "OUT")
_if("ahu.sf_cmd", "BV", 406, "Supply fan start/stop command", "", 0, M, "OUT", "4.6 DO: supply fan start/stop")
_if("ahu.sf_run", "BV", 407, "Supply fan proven ON", "", 0, M, "OUT", "5.1.6: status matches command")
_if("ahu.sf_lockout", "BV", 408, "Supply fan forced off by protection (freeze stage 3, high static etc.)", "", 0,
    "ahu_b", "IN", "from ahu_b freeze protection (5.16.12.3) / other safeties")
_if("ahu.system_ok", "BV", 409, "SystemOK (5.1.19) for request-hours accumulators", "", 1, "operator/alarm program", "IN",
    "default TRUE; 5.1.19 hierarchical alarm suppression is not implemented in ahu_a")
_if("ahu.sf_status", "BV", 410, "Supply fan status (DI, VFD status)", "", 0, "field DI", "IN", "4.6 DI: supply fan status")
_if("ahu.rh_reset", "BV", 411, "Request-hours global reset command (5.1.14.2.a.5.ii)", "", 0, "operator", "IN")
_if("ahu.alm_rh_sp", "BV", 412, "Level 4 alarm: a zone drives static pressure requests (Cum%RH > 70)", "", 0, S, "OUT")
_if("ahu.alm_rh_sat", "BV", 413, "Level 4 alarm: a zone drives cooling SAT requests (Cum%RH > 70)", "", 0, T, "OUT")
_if("ahu.perim_reheat", "BV", 414, "VAV-reheat boxes on perimeter zones (1 yes)", "", 1, M, "PAR",
    "5.16.1.1.b: fan also runs in Setback/Warmup when 1")
_if("ahu.has_sf_status", "BV", 415, "Supply fan status DI installed (1 yes, 0 = proven follows command)", "", 1, M, "PAR")
_if("ahu.use_afms", "BV", 416, "Use supply AFMS for Vps instead of VAV box totalisation", "", 0, M, "PAR",
    "5.16.1.1.c may be deleted when a supply AFMS exists")
_if("ahu.sat_wusb35", "BV", 417, "Warmup/Setback SAT setpoint = 35 C (1 yes; 0 for DFDD / fan-powered-box AHU off in warmup)", "", 1, T, "PAR",
    "5.16.2.2.d editor note")
_if("ahu.has_htg", "BV", 418, "AHU has a heating coil (1 yes)", "", 1, T, "PAR", "5.16.2.3 'heating coil (if applicable)'")

_if("ahu.mode", "AV", 400, "AHU mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc)", "enum", M_UN, M, "OUT")
_if("ahu.vps", "AV", 401, "Supply airflow Vps (sum of VAV box airflow or AFMS)", "L/s", 0, M, "OUT", "5.16.1.1.c")
_if("ahu.dsp", "AV", 402, "Duct static pressure (DSP)", "Pa", 0, "field AI", "IN", "4.6 AI: duct static pressure")
_if("ahu.dsp_sp", "AV", 403, "Duct static pressure setpoint", "Pa", 120, S, "OUT", "T&R output, Table 5.16.1.2")
_if("ahu.sf_speed", "AV", 404, "Supply fan speed command", "%", 0, S, "OUT", "4.6 AO: supply fan speed")
_if("ahu.sat", "AV", 405, "Supply air temperature", "C", 13, "field AI", "IN", "4.6 AI: supply air temperature")
_if("site.oat", "AV", 406, "Outdoor air temperature", "C", 10, "field AI / site", "IN", "4.6 AI: outdoor air temperature")
_if("ahu.R_sp", "AV", 407, "AHU total static pressure reset requests R (after multipliers)", "#", 0, S, "OUT")
_if("ahu.R_sat", "AV", 408, "AHU total cooling SAT reset requests R (after multipliers)", "#", 0, T, "OUT",
    "also what ahu_b sends upstream as AHU system requests is NOT this value (see 5.16.16)")
_if("ahu.sat_sp", "AV", 409, "Supply air temperature setpoint", "C", 18, T, "OUT", "5.16.2.2")
_if("ahu.tmax", "AV", 410, "T-max (T&R output between Min_ClgSAT and Max_ClgSAT)", "C", 18, T, "OUT", "5.16.2.2.b.1")
_if("ahu.sat_loop", "AV", 411, "SAT control loop signal 0-100 (Figure 5.16.2.3 x-axis; deadband = X1)", "%", 30, T, "OUT")
_if("ahu.htg_coil_loop", "AV", 412, "Heating coil command from SAT loop (before freeze override)", "%", 0, T, "OUT")
_if("ahu.clg_coil_loop", "AV", 413, "Cooling coil command from SAT loop (before freeze override)", "%", 0, T, "OUT")
_if("ahu.sat_x1", "AV", 414, "SAT loop signal X1: heating coil reaches 0 % (= deadband, economizer at minimum)", "%", 30, T, "PAR",
    "5.16.2.3.c: representative, contractor adjusts; ahu_b starts the economizer leg here")
_if("ahu.sat_x2", "AV", 415, "SAT loop signal X2: cooling coil starts opening (economizer/return legs finished)", "%", 60, T, "PAR",
    "5.16.2.3.c: representative, contractor adjusts; ahu_b must finish its damper legs by here")
_if("ahu.min_clg_sat", "AV", 416, "Min_ClgSAT lowest cooling SAT setpoint", "C", 12, T, "PAR", "3.1.4.1.a design input; default = Figure 5.16.2.2 example (p.111)")
_if("ahu.max_clg_sat", "AV", 417, "Max_ClgSAT highest cooling SAT setpoint", "C", 18, T, "PAR", "3.1.4.1.b; default = Figure 5.16.2.2 example")
_if("ahu.oat_min", "AV", 418, "OAT_Min lower end of OAT reset range", "C", 16, T, "PAR", "3.1.4.1.c; 16 C (60 F) typical")
_if("ahu.oat_max", "AV", 419, "OAT_Max upper end of OAT reset range", "C", 21, T, "PAR", "3.1.4.1.d; 21 C (70 F) typical")
_if("ahu.max_dsp", "AV", 420, "Max_DSP duct design maximum static pressure", "Pa", 250, S, "PAR",
    "3.2.1.1 design input; 250 Pa is a PLACEHOLDER, set per project")
_if("ahu.min_fan_spd", "AV", 421, "Supply fan minimum speed (TAB)", "%", 10, S, "PAR",
    "3.2.1.2 TAB value; 10 % (6 Hz) is the standard's TAB-procedure starting value")
_if("ahu.sf_flow_afms", "AV", 422, "Supply AFMS airflow (optional)", "L/s", 0, "field AI", "IN")
_if("ahu.sat_wusb_sp", "AV", 423, "Warmup/Setback SAT setpoint", "C", 35, T, "PAR", "5.16.2.2.d: 35 C (95 F)")
for i in range(1, NZG + 1):
    _if(f"zone.mode{i}", "AV", 429 + i, f"Zone group {i} mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc)", "enum", M_UN,
        "zone agent", "IN", "unused slots stay at 6 (Unoccupied)")
for i in range(1, NZ + 1):
    _if(f"zone.vact{i}", "AV", 439 + i, f"Zone {i} measured box airflow", "L/s", 0, "zone agent", "IN", "re-point to remote <dev>:AV-n")
    _if(f"zone.r_p{i}", "AV", 449 + i, f"Zone {i} static pressure reset requests", "#", 0, "zone agent", "IN", "5.14.x / 5.6 request output")
    _if(f"zone.r_sat{i}", "AV", 459 + i, f"Zone {i} cooling SAT reset requests", "#", 0, "zone agent", "IN")
    _if(f"ahu.mult_p{i}", "AV", 469 + i, f"Importance-Multiplier zone {i} static pressure requests", "x", 1, S, "PAR", "5.1.14.2.a.1")
    _if(f"ahu.mult_sat{i}", "AV", 479 + i, f"Importance-Multiplier zone {i} cooling SAT requests", "x", 1, T, "PAR", "5.1.14.2.a.1")


def seed(reg):
    for key, m in IFACE.items():
        reg.shared[key] = dict(id=f"{m['kind']}-{m['inst']}", role="out", key=key, name=m["name"], unit=m["unit"],
                               default=m["default"], kind=m["kind"], note=m["note"], program=m["owner"])


def _lk(key):
    return key.replace(".", "_")


def I(p, key):
    m = IFACE[key]
    return p.inp(_lk(key), m["name"], m["unit"], m["kind"], m["default"], share=key, note=m["note"])


def O(p, key):
    m = IFACE[key]
    return p.out(_lk(key), m["name"], m["unit"], m["kind"], share=key, note=m["note"], default=m["default"])


def P(p, key):
    m = IFACE[key]
    pid = p._pt("par", _lk(key), m["name"], m["unit"], m["default"], m["kind"], share=key, note=m["note"])
    p._tag("Input", m["name"], pid)
    return pid


# ------------------------------------------------------------------------------------------------
# Generic Trim & Respond, 5.1.14.3 / 5.1.14.4 (signed SPtrim / SPres / SPres-max as printed in the tables)
# ------------------------------------------------------------------------------------------------
def tr_block(p, ns, *, cmd, proven, R, out, sp0, spmin, spmax, trim, res, resmax, td, t, ign, clause="5.1.14.4"):
    """Integration decision (INTEGRATION.md D4): the single T&R implementation of the library is the general area's macro
    `prog_general.trim_respond` (5.1.14.4, signed SPtrim / SPres / SPres-max as printed in Table 5.1.14.3); this is a thin adapter.
    All params are point ids; `out` is the already declared setpoint OUT. cmd = device start command, proven = device status.
    Returns the 'T&R active' point."""
    return _G.trim_respond(p, ns, R=R, out=out, out_key=None, out_name=None, unit="", dev_cmd=cmd, dev_sts=proven,
                           sp0=sp0, spmin=spmin, spmax=spmax, trim=trim, res=res, resmax=resmax, td=td, t=t, ign=ign)[1]


def tr_pars(p, ns, unit, sp0, spmin, spmax, trim, res, resmax, td_s, t_s, ign):
    """Create T&R parameters; sp0/spmin/spmax may be existing point ids (str 'AV-n')."""
    def mk(k, nm, u, v):
        if isinstance(v, str):
            return v
        return p.par(f"{ns}{k}", f"{nm} [{ns.rstrip('_')}]", u, v)
    return dict(sp0=mk("sp0", "SP0", unit, sp0), spmin=mk("spmin", "SPmin", unit, spmin), spmax=mk("spmax", "SPmax", unit, spmax),
                trim=mk("trim", "SPtrim", unit, trim), res=mk("res", "SPres", unit, res), resmax=mk("resmax", "SPres-max", unit, resmax),
                td=mk("td", "Td", "s", td_s), t=mk("t", "T", "s", t_s), ign=mk("ign", "I (ignored requests)", "#", ign))


# ------------------------------------------------------------------------------------------------
# Requests: R = sum(zone requests x Importance-Multiplier) + Request-Hours accumulators (5.1.14.2)
# ------------------------------------------------------------------------------------------------
def gt(p, x, thr, label):
    """Strict x > thr without relying on Comparator boundary behaviour: NOT Within(Low=-1 .. High=thr) (inclusive). x >= 0 assumed."""
    w = p.blk("Within", {"High Limit": thr, "Input": x, "Low Limit": "-1"}, label=label)
    return "!" + w


def rh_core(p, notun):
    """Request-hours timing core (per program): pulse every x min, run-hours total, reset condition."""
    x = p.par("rh_x", "Request-hours update interval x", "min", 5)
    lim = p.par("rh_limit", "Request-hours auto reset at run-hours", "h", 400)
    cth = p.par("rh_cum_thr", "Cumulative %-Request-Hours alarm threshold", "%", 70)
    rth = p.par("rh_run_thr", "Run-hours threshold for alarm", "h", 40)
    reset = I(p, "ahu.rh_reset")
    sysok = I(p, "ahu.system_ok")
    xs = p.mul(x, "60", label="5.1.14.2.a.2 x in s")
    pulse = p._pt("scr", "rh_pulse", "5.1.14.2.a.2 update pulse", "", 0, "BV")
    p.dom(xs, "!" + pulse, out=pulse, label="5.1.14.2.a.2 x-minute timer -> pulse")
    inc = p.div(x, "60", label="x/60 (hours per update)")
    incp = p.mul(inc, pulse, label="hours increment on pulse")
    incq = p.mul(incp, sysok, label="5.1.14.2.a.2 increment only if SystemOK")
    runinc = p.mul(incp, notun, label="5.1.14.2.a.3 run-hours step (mode not Unoccupied)")
    run = p._pt("scr", "run_hours", "5.1.14.2.a.3 System run-hours total", "h", 0, "AV")
    over = gt(p, run, lim, "5.1.14.2.a.5.i run-hours > limit")
    rc = p.or_(over, reset, label="5.1.14.2.a.5 reset condition (auto or manual)")
    p.sw(rc, "0", p.add(run, runinc, label="run-hours + step"), out=run, label="5.1.14.2.a.3/.5 run-hours with reset")
    return dict(incq=incq, run=run, rc=rc, cth=cth, rth=rth)


# Integration switch (tools/build_system.py sets it to False): 5.1.14.2.a/.c place the Importance-Multiplier, the
# Request-Hours accumulators and the rogue-zone alarm on the zone that GENERATES the requests, which is the VAV box
# (prog_vav). With LOCAL_RH = False the AHU only sums the already multiplied zone requests (R = sum), and builds no
# per-slot multiplier / accumulator / alarm, so there is exactly one implementation system-wide. Standalone default True.
LOCAL_RH = True


def request_set(p, kind, tag, core, n=NZ):
    """R total (shared output) + per-zone request-hours, Cum%, Level-4 alarm."""
    Rk = "ahu.R_sp" if kind == "p" else "ahu.R_sat"
    alm = "ahu.alm_rh_sp" if kind == "p" else "ahu.alm_rh_sat"
    reqs = [I(p, f"zone.r_{kind}{i}") for i in range(1, n + 1)]
    if not LOCAL_RH:
        R = O(p, Rk)
        p.add(*reqs, out=R, label="5.1.14.2.c R = sum of the zones' already multiplied requests (multiplier + request-hours live in the VAV box)")
        return R
    mults = [P(p, f"ahu.mult_{kind}{i}") for i in range(1, n + 1)]
    weighted = [p.mul(reqs[i], mults[i], label=f"5.1.14.2.c zone {i+1} requests x multiplier") for i in range(n)]
    R = O(p, Rk)
    p.add(*weighted, out=R, label=f"5.1.14.2.c R = sum of weighted {tag} requests")
    alarms = []
    for i in range(n):
        z = i + 1
        acc = p.out(f"rh_{kind}{z}", f"Request-Hours zone {z} {tag}", "h", default=0)
        add = p.add(acc, p.mul(reqs[i], core["incq"], label=f"5.1.14.2.a.2 zone {z} requests x x/60"),
                    label=f"zone {z} accumulator + step")
        p.sw(core["rc"], "0", add, out=acc, label=f"5.1.14.2.a.2/.5 zone {z} {tag} request-hours")
        cum = p.div(p.mul(acc, "100", label=f"zone {z} RH x 100"), p.mx(core["run"], "0.001", label="run-hours guard"),
                    label=f"5.1.14.2.a.4 zone {z} Cum%-Request-Hours")
        cumo = p.out(f"cum_{kind}{z}", f"Cumulative %-Request-Hours zone {z} {tag}", "%", default=0)
        p.xfer(cum, out=cumo, label=f"zone {z} Cum% out")
        a = p.and_(gt(p, mults[i], "0", f"zone {z} multiplier > 0"),
                   gt(p, cum, core["cth"], f"zone {z} Cum% > threshold"),
                   gt(p, core["run"], core["rth"], "run-hours > threshold"),
                   label=f"5.1.14.2.a.6 zone {z} {tag} Level 4 alarm")
        alarms.append(a)
    p.or_(*alarms, out=O(p, alm), label="5.1.14.2.a.6 any zone Level 4 alarm")
    return R


# ------------------------------------------------------------------------------------------------
# Program 1: AHU modes + supply fan start/stop + Vps
# ------------------------------------------------------------------------------------------------
def prog_mode_fan(reg):
    p = Prog(reg, M, "G36 AHU system modes (5.15) and supply fan start/stop (5.16.1.1)",
             av_base=500, bv_base=420)
    zm = [I(p, f"zone.mode{i}") for i in range(1, NZG + 1)]
    perim = P(p, "ahu.perim_reheat")
    hs = P(p, "ahu.has_sf_status")
    lock = I(p, "ahu.sf_lockout")
    stat = I(p, "ahu.sf_status")

    def anyof(code, nm):
        w = [p.blk("Within", {"High Limit": str(code), "Input": z, "Low Limit": str(code)}, label=f"5.15.1 zone group {i+1} in {nm}")
             for i, z in enumerate(zm)]
        return p.or_(*w, label=f"5.15.1 any zone group in {nm}")

    a_occ, a_cd, a_su = anyof(M_OCC, "Occupied"), anyof(M_CD, "Cooldown"), anyof(M_SU, "Setup")
    a_wu, a_sb = anyof(M_WU, "Warmup"), anyof(M_SB, "Setback")
    f_occ = O(p, "ahu.f_occ")
    p.xfer(a_occ, out=f_occ, label="5.15.1.a Occupied (highest)")
    f_cd = O(p, "ahu.f_cd")
    p.and_(a_cd, "!" + f_occ, out=f_cd, label="5.15.1.b Cooldown")
    f_su = O(p, "ahu.f_su")
    p.and_(a_su, "!" + f_occ, "!" + f_cd, out=f_su, label="5.15.1.c Setup")
    f_wu = O(p, "ahu.f_wu")
    p.and_(a_wu, "!" + f_occ, "!" + f_cd, "!" + f_su, out=f_wu, label="5.15.1.d Warmup")
    f_sb = O(p, "ahu.f_sb")
    p.and_(a_sb, "!" + f_occ, "!" + f_cd, "!" + f_su, "!" + f_wu, out=f_sb, label="5.15.1.e Setback")
    f_un = O(p, "ahu.f_un")
    p.and_("!" + f_occ, "!" + f_cd, "!" + f_su, "!" + f_wu, "!" + f_sb, out=f_un, label="5.15.1.f Unoccupied")
    m5 = p.sw(f_sb, str(M_SB), str(M_UN), label="mode: Setback else Unocc")
    m4 = p.sw(f_wu, str(M_WU), m5, label="mode: Warmup")
    m3 = p.sw(f_su, str(M_SU), m4, label="mode: Setup")
    m2 = p.sw(f_cd, str(M_CD), m3, label="mode: Cooldown")
    p.sw(f_occ, str(M_OCC), m2, out=O(p, "ahu.mode"), label="5.15.1 AHU mode enum")

    p.new_page("supply_fan")
    a = p.or_(f_occ, f_cd, f_su, label="5.16.1.1.a run in Occupied/Cooldown/Setup")
    b = p.and_(perim, p.or_(f_wu, f_sb, label="Warmup or Setback"), label="5.16.1.1.b perimeter reheat: also Setback/Warmup")
    req = p.or_(a, b, label="5.16.1.1 supply fan run request")
    cmd = O(p, "ahu.sf_cmd")
    p.and_(req, "!" + lock, out=cmd, label="5.16.1.1 command = request and no protection lockout")
    ok = p.or_(stat, "!" + hs, label="5.1.6 status OK (or no status DI)")
    p.and_(cmd, ok, out=O(p, "ahu.sf_run"), label="5.1.6 supply fan proven ON")

    p.new_page("vps")
    zf = [I(p, f"zone.vact{i}") for i in range(1, NZ + 1)]
    tot = p.add(*zf, label="5.16.1.1.c sum of VAV box airflow")
    afms = I(p, "ahu.sf_flow_afms")
    ua = P(p, "ahu.use_afms")
    p.sw(ua, afms, tot, out=O(p, "ahu.vps"), label="5.16.1.1.c Vps (box sum, or AFMS if selected)")
    return p


# ------------------------------------------------------------------------------------------------
# Program 2: static pressure reset (T&R) + control
# ------------------------------------------------------------------------------------------------
def prog_sp_reset(reg):
    p = Prog(reg, S, "G36 AHU duct static pressure reset (5.16.1.2) and supply fan speed control (5.16.1.3)")
    cmd, run = I(p, "ahu.sf_cmd"), I(p, "ahu.sf_run")
    f_un = I(p, "ahu.f_un")
    p.new_page("requests")
    core = rh_core(p, notun=p.xfer("!" + f_un, label="mode not Unoccupied")) if LOCAL_RH else None
    R = request_set(p, "p", "static pressure", core)
    p.new_page("reset")
    maxd = P(p, "ahu.max_dsp")
    sp0 = p.par("sp_sp0", "SP0 [sp]", "Pa", 120)                              # Table 5.16.1.2 (p.110): 120 Pa
    tp = tr_pars(p, "sp_", "Pa", sp0, 25, maxd, -12, 15, 32, 600, 120, 2)   # Table 5.16.1.2 (p.110)
    ph = p.out("max_dsp_placeholder", "Commissioning flag: Max_DSP still equals the 250 Pa library placeholder", "", "BV", default=0)
    p.blk("Within", {"High Limit": "250", "Input": maxd, "Low Limit": "250"}, out=ph, label="3.2.1.1 flag: Max_DSP not yet set for this project")
    out = O(p, "ahu.dsp_sp")
    tr_block(p, "sp_", cmd=cmd, proven=run, R=R, out=out, clause="5.16.1.2", **tp)
    p.new_page("fan_loop")
    dsp = I(p, "ahu.dsp")
    vps = I(p, "ahu.vps")
    mn = P(p, "ahu.min_fan_spd")
    gs = p.par("gain_sched", "Use second gain set at low load (1 = yes)", "", 0, "BV",
               note="5.16.1.3.a: multiple gain sets as a function of a load indicator (here Vps)")
    thr = p.par("gs_thr", "Load indicator threshold (Vps)", "L/s", 1000)
    hys = p.par("gs_hys", "Load indicator hysteresis", "L/s", 100)
    kp1 = p.par("kp1", "Fan loop Kp gain set 1 (normal load)", "%/Pa", 0.2, note="tuning placeholder, not in the standard")
    ki1 = p.par("ki1", "Fan loop Ki gain set 1 (normal load)", "%/min/Pa", 1.0, note="tuning placeholder")
    kp2 = p.par("kp2", "Fan loop Kp gain set 2 (low load)", "%/Pa", 0.1, note="tuning placeholder")
    ki2 = p.par("ki2", "Fan loop Ki gain set 2 (low load)", "%/min/Pa", 0.5, note="tuning placeholder")
    hi = p.cmp(vps, thr, hys, hys, label="5.16.1.3.a load above threshold (hysteresis)")
    low = p.and_(gs, "!" + hi, label="5.16.1.3.a low-load gain set selected")
    kp = p.sw(low, kp2, kp1, label="5.16.1.3.a Kp by load")
    ki = p.sw(low, ki2, ki1, label="5.16.1.3.a Ki by load")
    kig = p.sw(run, ki, "0", label="5.1.2/5.1.3 loop enabled when fan proven (Ki=0 parks I at neutral)")
    # PID out = 50 + Kp*E + I, |I| <= 50. Map the WHOLE 0..100 range to min..100 % and start I at -50 (out 0 = minimum speed =
    # neutral, 5.1.4), so the integral cannot wind below the minimum-speed point (review ahu_a #5).
    pd = p.pid(kp, kig, dsp, out, stup="-50", label="5.16.1.3.a fan PID (E = DSPsp - DSP), neutral I = -50")
    spd = p.hll("100", p.lc2(pd, mn, "0", "100", "100", label="PID 0..100 -> min..100 %"), mn, label="5.1.4 neutral = minimum speed")
    # Start-up: the standard says speed is controlled once the fan is proven ON, but a VFD status DI that only asserts with a
    # non-zero reference would never prove (deadlock). Hold minimum speed while commanded and not yet proven (review #4).
    p.sw(cmd, p.sw(run, spd, mn, label="proven: PID, else minimum speed (start-up)"), "0", out=O(p, "ahu.sf_speed"),
         label="5.16.1.3.a speed: 0 when not commanded, minimum speed until proven, PID when proven")
    return p


# ------------------------------------------------------------------------------------------------
# Program 3: SAT setpoint reset + SAT loop + coil legs
# ------------------------------------------------------------------------------------------------
def prog_sat_reset(reg):
    p = Prog(reg, T, "G36 AHU supply air temperature control (5.16.2.1-5.16.2.3 coil legs)")
    cmd, run = I(p, "ahu.sf_cmd"), I(p, "ahu.sf_run")
    f_un, f_cd, f_wu, f_sb = I(p, "ahu.f_un"), I(p, "ahu.f_cd"), I(p, "ahu.f_wu"), I(p, "ahu.f_sb")
    p.new_page("requests")
    core = rh_core(p, notun=p.xfer("!" + f_un, label="mode not Unoccupied")) if LOCAL_RH else None
    R = request_set(p, "sat", "cooling SAT", core)
    p.new_page("tmax")
    mnc, mxc = P(p, "ahu.min_clg_sat"), P(p, "ahu.max_clg_sat")
    tp = tr_pars(p, "tm_", "C", mxc, mnc, mxc, 0.1, -0.2, -0.6, 600, 120, 2)   # Table 5.16.2.2 (p.111)
    tmax = O(p, "ahu.tmax")
    tr_block(p, "tm_", cmd=cmd, proven=run, R=R, out=tmax, clause="5.16.2.2.b.1", **tp)
    p.new_page("setpoint")
    oat = I(p, "site.oat")
    omin, omax = P(p, "ahu.oat_min"), P(p, "ahu.oat_max")
    omax_g = p.mx(omax, p.add(omin, "0.1", label="OAT_Min + 0.1 K"), label="guard: OAT_Max >= OAT_Min + 0.1 (no divide by zero)")
    raw = p.lc2(oat, tmax, omin, mnc, omax_g, label="5.16.2.2.b OAT reset line (T-max at OAT_Min, Min_ClgSAT at OAT_Max)")
    occ_sp = p.hll(tmax, raw, mnc, label="5.16.2.2.b clamp Min_ClgSAT..T-max")
    wsp = P(p, "ahu.sat_wusb_sp")
    use35 = P(p, "ahu.sat_wusb35")
    wusb = p.and_(p.or_(f_wu, f_sb, label="Warmup or Setback"), use35, label="5.16.2.2.d Warmup/Setback active")
    s1 = p.sw(f_cd, mnc, occ_sp, label="5.16.2.2.c Cooldown = Min_ClgSAT else Occupied/Setup reset")
    p.sw(wusb, wsp, s1, out=O(p, "ahu.sat_sp"), label="5.16.2.2.d Warmup/Setback = 35 C")
    p.new_page("sat_loop")
    sat = I(p, "ahu.sat")
    satsp = p.local["ahu_sat_sp"]
    x1, x2 = P(p, "ahu.sat_x1"), P(p, "ahu.sat_x2")
    gains = {}
    for sec, kp, ki in (("htg", 8, 4), ("eco", 5, 3), ("clg", 8, 4)):
        gains[sec] = (p.par(f"kp_{sec}", f"SAT loop Kp, {sec} section", "%/K", kp, note="tuning placeholder (5.16.2.3.c: separate gains per section)"),
                      p.par(f"ki_{sec}", f"SAT loop Ki, {sec} section", "%/min/K", ki, note="tuning placeholder"))
    sig = O(p, "ahu.sat_loop")
    in_h = p.cmp(x1, sig, label="5.16.2.3.c previous signal in heating section")
    in_c = p.cmp(sig, x2, label="5.16.2.3.c previous signal in cooling section")
    kp = p.sw(in_h, gains["htg"][0], p.sw(in_c, gains["clg"][0], gains["eco"][0], label="Kp clg/eco"), label="5.16.2.3.c Kp by section")
    ki = p.sw(in_h, gains["htg"][1], p.sw(in_c, gains["clg"][1], gains["eco"][1], label="Ki clg/eco"), label="5.16.2.3.c Ki by section")
    kig = p.sw(run, ki, "0", label="5.16.2.1 loop enabled when supply fan proven ON (Ki=0 parks I)")
    stup = p.sub(x1, "50", label="5.1.3 neutral start: PID 50 + I = X1 (deadband)")
    pd = p.pid(kp, kig, satsp, sat, stup=stup, label="5.16.2.3 SAT PID (E = SAT - SATsp)")
    p.sw(run, pd, x1, out=sig, label="5.16.2.1 disabled: output = deadband X1 (no heating, minimum economizer)")
    has = P(p, "ahu.has_htg")
    h = p.hll("100", p.lc2(sig, "100", "0", "0", x1, label="heating leg 100 % at 0 -> 0 % at X1"), "0", label="heating leg clamp")
    p.mul(h, has, out=O(p, "ahu.htg_coil_loop"), label="5.16.2.3 heating coil (if applicable)")
    p.hll("100", p.lc2(sig, "0", x2, "100", "100", label="cooling leg 0 % at X2 -> 100 % at 100"), "0", out=O(p, "ahu.clg_coil_loop"),
          label="5.16.2.3 cooling coil")
    return p


ORDER = [("mode_fan", prog_mode_fan), ("sp_reset", prog_sp_reset), ("sat_reset", prog_sat_reset)]


def build():
    reg = Registry(500, 420)
    seed(reg)
    progs = {}
    for k, fn in ORDER:
        progs[k] = fn(reg)
    assert reg.next["AV"] <= 1000, f"ahu_a AV band overflow: {reg.next['AV']}"
    assert reg.next["BV"] <= 1000, f"ahu_a BV band overflow: {reg.next['BV']}"
    return reg, progs


def write_all(outdir=None):
    outdir = outdir or os.path.join(ROOT, "importable", "ahu_a")
    reg, progs = build()
    res = {}
    for k, p in progs.items():
        errs, warns = p.build_zip(outdir)
        res[k] = (errs, warns)
    return reg, progs, res


if __name__ == "__main__":
    reg, progs, res = write_all()
    for k, p in progs.items():
        nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
        print(f"{p.name:24s} blocks {nb:4d} errors {len(res[k][0])} warnings {len(res[k][1])}")
    print("next AV", reg.next["AV"], "next BV", reg.next["BV"])
