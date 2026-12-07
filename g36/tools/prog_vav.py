"""
prog_vav.py - ASHRAE Guideline 36-2021 VAV terminal units (5.5 cooling only, 5.6 with reheat) as Optergy PT programs.

Written FROM THE STANDARD (clauses are cited in every block note). Offline only; nothing here talks to a controller.
Three programs per box type (split so each stays well under the PT 500-block page limit):

    loops     5.3.4 loops, 5.3.5 zone state, Table 5.5.4 / 5.6.4 endpoints, 5.5.5 / 5.6.5 airflow, DAT, coil, damper,
              5.5.7 / 5.6.7 overrides
    alarms    5.5.6 / 5.6.6 alarms (+ 5.1.12 entry/exit/suppression defaults, 5.1.19 hierarchical suppression), box SystemOK
    requests  5.5.8 / 5.6.8 requests, 5.1.20 setpoint-change suppression, 5.1.14.2 importance multiplier + request-hours

Build order matters (producer before consumer): loops -> alarms -> requests.  `build("co"|"rh")` returns (registry, programs).
Interfaces: ../interfaces/vav.md.  Idioms (PID pin swap, HLL max/min, Restrictor rate limit): ../CONVENTIONS.md.

Design rule from 5.1.10: no fixed engineering scalars inside the blocks; every threshold, delay, gain and deadband is an
AV/BV parameter whose default is the standard's value.  Only structural constants (0, 1, 100, 50 PID mid-point, 60 s/min,
request counts 3/2/1, enumeration codes) are embedded.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from g36lib import Registry, Prog  # noqa: E402

C = "C"
MODE_ENUM = "Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc)"
CFM50 = 23.6   # 50 cfm in L/s (50 x 0.4719 = 23.6), 5.5.6.2 / 5.5.6.3


class VProg(Prog):
    """Prog whose blocks default their Notes column to the current clause."""
    clause = ""

    def at(self, clause, page=None):
        self.clause = clause
        if page:
            self.new_page(page)

    def blk(self, btype, ins, out=None, label=None, note="", **k):
        return super().blk(btype, ins, out=out, label=label, note=note or self.clause, **k)

    # helpers ---------------------------------------------------------------------------------
    def eq(self, x, k, label=None):
        """x == k (Within with High = Low = k)."""
        return self.blk("Within", {"High Limit": str(k), "Input": x, "Low Limit": str(k)}, label=label)

    def rate(self, x, reset, up, dn, out=None, label=None):
        """5.1.9 output rate limiter (Restrictor: output is zero while Reset is FALSE)."""
        return self.blk("RestrictorBlock", [x, reset, up, dn], out=out, label=label)

    def not_(self, x, label=None):
        return self.blk("OrGate", ["!" + x, "0"], label=label)

    def gt(self, a, b, label=None):
        """a > b, strictly and stateless (Within is inclusive, so NOT Within(High = b) is exact; no Comparator boundary hold)."""
        w = self.blk("Within", {"High Limit": str(b), "Input": a, "Low Limit": "-99999"}, label=(label or "a > b") + " (inclusive test)")
        return self.not_(w, label=label)

    def scratch(self, key, name, unit="", kind="AV"):
        return self._pt("scr", key, name, unit, 0, kind)


# ================================================================================================
# 1. LOOPS / ENDPOINTS / AIRFLOW / DAMPER / DAT / COIL / OVERRIDES
# ================================================================================================
# Integration switches (defaults of the BV parameters of the same name). tools/build_system.py sets ext_loops, ext_sup and
# vmin_ext to 1 for the system build: the zones area is the single source of the 5.3.4 loops, the 5.1.20.1.b request
# suppression and Vmin/Vmin* (see INTEGRATION.md). The standalone defaults (0) are what tests/test_vav.py exercises.
SWITCH_DEFAULTS = {"ext_loops": 0, "ext_sup": 0, "vmin_ext": 0}


def prog_loops(reg, reheat):
    ns = "vr" if reheat else "vc"
    nm = "rh" if reheat else "co"
    sec = "5.6" if reheat else "5.5"
    p = VProg(reg, f"g36_vav_{nm}_loops", "G36 VAV terminal unit " + ("with reheat" if reheat else "cooling only") +
              " - loops, endpoints, airflow, damper" + (", DAT, coil" if reheat else ""))
    post = []   # deferred "previous value" transfers (intentional one-scan lag, placed last)

    # ---- points ----------------------------------------------------------------------------
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=21)
    tc = p.inp("tclg", "Zone cooling setpoint (active)", C, share="zone.Tclg", default=24)
    th = p.inp("thtg", "Zone heating setpoint (active)", C, share="zone.Thtg", default=21)
    mode = p.inp("mode", MODE_ENUM, "enum", share="zone.mode", default=1, note="from the zones area / zone group logic (5.4.6)")
    vact = p.inp("vact", "Discharge airflow (measured)", "L/s", share=f"{ns}.vact", default=0, note="4.1/4.2 hardwired AI (DP transducer)")
    sat = p.inp("sat", "AHU supply air temperature (measured)", C, share="ahu.sat", default=13)
    sf = p.inp("sf_run", "AHU supply fan proven ON", "", "BV", share="ahu.sf_run", default=1)
    vmin_in = p.inp("vmin_in", "Zone minimum airflow Vmin (from 5.2 ventilation)", "L/s", share="zone.vmin", default=0)
    vstar_in = p.inp("vmin_star_in", "Occupied minimum airflow Vmin* (from 5.2 ventilation)", "L/s", share="zone.vmin_star", default=0)
    tav_on = p.inp("tav_on", "Time-averaged ventilation (PWM) active, 5.2.2", "", "BV", share="zone.tav_active", default=0)
    tav_sp = p.inp("tav_star", "TAV airflow setpoint Vspt* (5.2.2.2)", "L/s", share="zone.vspt_star", default=0)
    tav_cl = p.inp("tav_closed", "TAV closed period active (5.2.2.1.f)", "", "BV", share="zone.tav_closed", default=0)
    tav_last = p.inp("tav_last", "Damper position of the previous TAV open period (5.2.2.1.f)", "%", share="zone.tav_last_pos", default=0)
    zl_c = p.inp("zone_loop_c", "Cooling loop output from the zones area (used when ext_loops = 1)", "%", share="zone.loop_c", default=0)
    zl_h = p.inp("zone_loop_h", "Heating loop output from the zones area (used when ext_loops = 1)", "%", share="zone.loop_h", default=0)
    if reheat:
        dat = p.inp("dat", "Discharge air temperature", C, share="zone.dat", default=18, note="4.2 hardwired AI (duct sensor)")
        sat_sp = p.inp("sat_sp", "AHU supply air temperature setpoint (current)", C, share="ahu.sat_sp", default=13)

    kp_c = p.par("kp_c", "Cooling loop Kp", "%/K", 25, note="tuning; 5.3.4.4 requires adjustable P and I (no value given)")
    ki_c = p.par("ki_c", "Cooling loop Ki", "%/min/K", 2, note="small relative to Kp (5.3.4.4)")
    kp_h = p.par("kp_h", "Heating loop Kp", "%/K", 25)
    ki_h = p.par("ki_h", "Heating loop Ki", "%/min/K", 2)
    rate = p.par("rate", "Loop output max rate of change", "%/min", 25, share=f"{ns}.rate", note="5.1.9 default 25 %/min (all loops)")
    en_dly = p.par("en_dly", "Loop disable delay (zero output, wrong side of setpoint)", "s", 30, note="5.3.4.1")
    vcm = p.par("vc_max", "Vcool-max (designer)", "L/s", 300, share="zone.vcool_max", note="3.1.2 designer value; PLACEHOLDER")
    vhm = p.par("vh_max", "Vheat-max (designer)", "L/s", 150, share=f"{ns}.vhm", note="3.1.2 designer value; PLACEHOLDER")
    vmin = p.par("vmin", "Vmin scheduled (designer; used when ventilation inputs are not wired)", "L/s", 60, share=f"{ns}.vmin",
                 note="3.1.2 designer value (or AUTO via 5.2); PLACEHOLDER")
    vext = p.par("vmin_ext", "Use Vmin/Vmin* inputs from 5.2 ventilation (1) or the scheduled Vmin (0)", "", SWITCH_DEFAULTS["vmin_ext"], "BV", share=f"{ns}.vmin_ext",
                 note="1 = AUTO per 3.1.2.1.c / 5.2")
    sat_dt = p.par("sat_dt", "Heating SAT / DAT margin above room temperature", "K", 3, share=f"{ns}.sat_dt", note="5.5.5.3.a, 5.6.5.3.b, 5.6.6.5: 3 C (5 F)")
    kp_d = p.par("kp_d", "Damper airflow loop Kp", "%/%", 0.5, note="5.5.5.4 / 5.6.5.5 loop; tuning (no value given)")
    ki_d = p.par("ki_d", "Damper airflow loop Ki", "%/min/%", 2)
    tav_rate = p.par("tav_rate", "Damper rate limit while TAV (PWM) is active", "%/min", 100000,
                     note="5.2.2.1.f: damper returns to the last open position at once; no limit in TAV")
    ext = p.par("ext_loops", "Take cooling/heating loops from the zones area (1) or use this program's own loops (0)", "", SWITCH_DEFAULTS["ext_loops"], "BV", share=f"{ns}.ext_loops",
                note="the zones area also implements 5.3.4; choose ONE source")
    if not reheat:
        vsch = p.par("vh_sched", "Vheat-max is scheduled (1) / not scheduled so Vheat-max = Vcool-max (0)", "", 0, "BV", note="3.1.2.1.b")
    else:
        vhmin = p.par("vh_min", "Vheat-min (designer)", "L/s", 0, share=f"{ns}.vhmin", note="3.1.2.2.e: zero for HW coils; PLACEHOLDER")
        maxT = p.par("maxT", "MaxT: max DAT rise above heating setpoint", "K", 11, note="3.1.2.2.d designer; <=11 K per 90.1; PLACEHOLDER")
        dat_min = p.par("dat_min", "Minimum DAT in Occupied Mode", C, 10, note="5.6.5.4: 10 C (50 F)")
        kp_v = p.par("kp_v", "Reheat coil loop Kp", "%/K", 5, note="5.6.5.3.c; tuning (no value given)")
        ki_v = p.par("ki_v", "Reheat coil loop Ki", "%/min/K", 3)

    loop_c = p.out("loop_c", "Cooling loop output", "%", share=f"{ns}.loop_c")
    loop_h = p.out("loop_h", "Heating loop output", "%", share=f"{ns}.loop_h")
    s_clg = p.out("s_clg", "Zone State is cooling", "", "BV", share=f"{ns}.s_clg")
    s_htg = p.out("s_htg", "Zone State is heating", "", "BV", share=f"{ns}.s_htg")
    state = p.out("state", "Zone State (1 Heating, 2 Deadband, 3 Cooling)", "enum", share=f"{ns}.state")
    ep_cmax = p.out("ep_cmax", "Endpoint: cooling maximum", "L/s", share=f"{ns}.ep_cmax")
    ep_min = p.out("ep_min", "Endpoint: minimum", "L/s", share=f"{ns}.ep_min")
    ep_hmax = p.out("ep_hmax", "Endpoint: heating maximum", "L/s", share=f"{ns}.ep_hmax")
    if reheat:
        ep_hmin = p.out("ep_hmin", "Endpoint: heating minimum", "L/s", share=f"{ns}.ep_hmin")
    vspt = p.out("vspt", "Active airflow setpoint", "L/s", share=f"{ns}.vspt")
    damper = p.out("damper", "VAV damper position command", "%", share="zone.damper", note="4.1/4.2 hardwired AO (modulating actuator)")
    if reheat:
        dat_sp = p.out("dat_sp", "Discharge air temperature setpoint", C, share=f"{ns}.dat_sp")
        valve_en = p.out("valve_en", "Heating coil control enabled", "", "BV", share=f"{ns}.valve_en")
        valve = p.out("valve", "Heating signal (coil/valve command)", "%", share=f"{ns}.valve", note="4.2 hardwired AO (valve or electric coil)")

    # ---- 5.3.4.1 / 5.3.4.2 / 5.3.4.3: cooling and heating loops -------------------------------------
    p.at("5.4.6 (zone group mode -> mode flags)", "modes")
    fl = {k: p.eq(mode, n, label=f"mode = {nme}") for k, n, nme in (("f_occ", 1, "Occupied"), ("f_wu", 2, "Warmup"), ("f_cd", 3, "Cooldown"),
                                                                 ("f_sb", 4, "Setback"), ("f_su", 5, "Setup"), ("f_un", 6, "Unoccupied"))}
    own_c = p.scratch("own_loop_c", "Cooling loop output (own PI)", "%")
    own_h = p.scratch("own_loop_h", "Heating loop output (own PI)", "%")
    p.at("5.3.4.1-5.3.4.4, 5.1.3, 5.1.9", "loops")
    rps = p.div(rate, "60", label="rate limit per second (min -> s conversion)")

    # cooling loop: enabled when Tz > Tclg; disabled when Tz < Tclg and loop output zero for en_dly (5.3.4.1.b)
    over = p.gt(tz, tc, label="Tz above cooling setpoint")
    below = p.gt(tc, tz, label="Tz below cooling setpoint")
    nz = p.gt(own_c, "0", label="cooling loop output nonzero (prev scan)")
    dis = p.dom(en_dly, p.and_(below, "!" + nz, label="below setpoint and loop zero"), label="cooling loop disable timer")
    en_c = p.latch(over, dis, label="cooling loop enabled")
    kig = p.sw(en_c, ki_c, "0", label="Ki gated by enable (zero Ki parks integral at STUP = neutral, 5.1.3)")
    pid = p.pid(kp_c, kig, tc, tz, label="cooling PI (E = Tz - Tclg)")
    raw = p.sw(en_c, p.hll("100", p.lc2(pid, "0", "50", "100", "100", label="PID 50..100 -> 0..100 %"), "0", label="clamp 0..100"),
               "0", label="cooling loop (0 when disabled)")
    p.rate(raw, "1", rps, rps, out=own_c, label="cooling loop rate limit")

    # heating loop (5.3.4.1.a)
    over = p.gt(th, tz, label="Tz below heating setpoint")
    below = p.gt(tz, th, label="Tz above heating setpoint")
    nz = p.gt(own_h, "0", label="heating loop output nonzero (prev scan)")
    dis = p.dom(en_dly, p.and_(below, "!" + nz, label="above setpoint and loop zero"), label="heating loop disable timer")
    en_h = p.latch(over, dis, label="heating loop enabled")
    kig = p.sw(en_h, ki_h, "0", label="Ki gated by enable")
    pid = p.pid(kp_h, kig, tz, th, label="heating PI (E = Thtg - Tz)")
    raw = p.sw(en_h, p.hll("100", p.lc2(pid, "0", "50", "100", "100", label="PID 50..100 -> 0..100 %"), "0", label="clamp 0..100"),
               "0", label="heating loop (0 when disabled)")
    p.rate(raw, "1", rps, rps, out=own_h, label="heating loop rate limit")
    p.sw(ext, zl_c, own_c, out=loop_c, label="cooling loop (own, or zones-area loop when ext_loops = 1)")
    p.sw(ext, zl_h, own_h, out=loop_h, label="heating loop (own, or zones-area loop when ext_loops = 1)")

    # ---- 5.3.5 zone state --------------------------------------------------------------------------
    p.at("5.3.5.1-5.3.5.3", "zone_state")
    nzc = p.gt(loop_c, "0", label="cooling loop nonzero")
    nzh = p.gt(loop_h, "0", label="heating loop nonzero")
    p.and_(nzc, "!" + nzh, out=s_clg, label="Zone State cooling (5.3.5.2)")
    p.and_(nzh, "!" + nzc, out=s_htg, label="Zone State heating (5.3.5.1)")
    p.sw(s_clg, "3", p.sw(s_htg, "1", "2", label="heating / deadband"), out=state, label="Zone State (5.3.5.3 deadband otherwise)")

    # ---- Table 5.5.4 / 5.6.4 endpoints ----------------------------------------------------------------
    p.at(f"Table {sec}.4", "endpoints")
    vmin_eff = p.sw(vext, vmin_in, vmin, label="Vmin (3.1.2 / 5.2.1.3.d)")
    vstar = p.sw(vext, vstar_in, vmin, label="Vmin* (5.2.1.3.e/f)")
    occ_cd_su = p.or_(fl["f_occ"], fl["f_cd"], fl["f_su"], label="Occupied/Cooldown/Setup")
    wu_sb = p.or_(fl["f_wu"], fl["f_sb"], label="Warmup/Setback")
    p.sw(occ_cd_su, vcm, "0", out=ep_cmax, label="Cooling maximum: Vcool-max (Occ,Cooldown,Setup) else 0")
    p.sw(fl["f_occ"], vstar, "0", out=ep_min, label="Minimum: Vmin* (Occ) else 0")
    if not reheat:
        vhm_eff = p.sw(vsch, vhm, vcm, label="Vheat-max (3.1.2.1.b: = Vcool-max if not scheduled)")
        p.sw(fl["f_occ"], vhm_eff, p.sw(wu_sb, vcm, "0", label="Vcool-max in Warmup/Setback"), out=ep_hmax,
             label="Heating maximum: Vheat-max (Occ), Vcool-max (Warmup,Setback), 0 else")
    else:
        vhm_eff = vhm
        p.sw(fl["f_occ"], p.mx(vhm, vstar, label="Max(Vheat-max, Vmin*)"),
             p.sw(fl["f_cd"], vhm, p.sw(wu_sb, vcm, "0", label="Vcool-max in Warmup/Setback"), label="Cooldown: Vheat-max"),
             out=ep_hmax, label="Heating maximum")
        p.sw(fl["f_occ"], p.mx(vhmin, vstar, label="Max(Vheat-min, Vmin*)"),
             p.sw(fl["f_cd"], vhmin, p.sw(wu_sb, vhm, "0", label="Vheat-max in Warmup/Setback"), label="Cooldown: Vheat-min"),
             out=ep_hmin, label="Heating minimum")

    # ---- airflow setpoint -------------------------------------------------------------------------------
    p.at(f"{sec}.5", "airflow")
    cl = p.lc2(loop_c, ep_min, "0", ep_cmax, "100", label=f"cooling loop -> minimum..cooling maximum ({sec}.5.1)")
    cl = p.sw(p.gt(sat, tz, label="AHU SAT > room temperature"), p.mn(cl, ep_min, label="no higher than minimum endpoint"), cl,
              label=f"cooling cap ({sec}.5.1.a)")
    if not reheat:
        hl = p.lc2(loop_h, ep_min, "0", ep_hmax, "100", label="heating loop -> minimum..heating maximum (5.5.5.3)")
        hl = p.sw(p.gt(p.add(tz, sat_dt, label="Tz + 3 K"), sat, label="AHU SAT < room temperature + 3 K"),
                  p.mn(hl, ep_min, label="no higher than minimum endpoint"), hl, label="heating cap (5.5.5.3.a)")
        pre = p.sw(s_clg, cl, p.sw(s_htg, hl, ep_min, label="deadband = minimum (5.5.5.2)"), label="airflow by Zone State")
    else:
        lp = p.hll("100", loop_h, "50", label="heating loop 50..100 (0-50 % holds heating minimum)")
        hl = p.lc2(lp, ep_hmin, "50", ep_hmax, "100", label="heating loop 50..100 -> heating min..max (5.6.5.3.b)")
        hot = p.gt(dat, p.add(tz, sat_dt, label="Tz + 3 K"), label="DAT > room temperature + 3 K")
        hl = p.sw(hot, hl, ep_hmin, label="airflow reset only if DAT above room + 3 K (5.6.5.3.b); else heating minimum (5.6.5.3.a)")
        pre = p.sw(s_clg, cl, p.sw(s_htg, hl, ep_min, label="deadband = minimum (5.6.5.2)"), label="airflow by Zone State")
    # Vspt before TAV goes to the zones-area TAV program (zone.vspt); Vspt* returns (5.2.2.2); then 5.5.7 / 5.6.7 overrides
    vpre = p.out("vspt_pre", "Active airflow setpoint before TAV (to zones area TAV program)", "L/s", share="zone.vspt")
    p.xfer(pre, out=vpre, label="Vspt before TAV / overrides")
    pre = p.sw(tav_on, tav_sp, pre, label="TAV overrides Vspt (5.2.2.2)")
    p.at(f"{sec}.7.a-d", "overrides")

    def ovr(key, name, grp_key, grp_name, binary=False):
        z = p.out(key, name, "" if binary else "enum", kind="BV" if binary else "AV", default=0)
        g = p.inp("g_" + key, grp_name, "" if binary else "enum", kind="BV" if binary else "AV", share=grp_key, default=0)
        prev = p.scratch("prev_" + key, "previous " + grp_name, "", "BV" if binary else "AV")
        if binary:
            chg = p.xor(g, prev, label=f"zone group switch changed ({key})")
        else:
            chg = p.not_(p.blk("Within", {"High Limit": "0.5", "Input": p.sub(g, prev, label="group - previous"), "Low Limit": "-0.5"},
                               label="unchanged"), label=f"zone group switch changed ({key})")
        p.sw(chg, g, z, out=z, label=f"zone-level switch <- group value when group changes (5.4.5) ({key})")
        post.append((g, prev))
        return z
    o_flow = ovr("ovr_flow", "Override: airflow setpoint (0 none, 1 zero, 2 Vcool-max, 3 Vmin" + (", 4 Vheat-max)" if reheat else ")"),
                 "zg.ovr_flow", "Zone Group override: airflow setpoint")
    o_dmp = ovr("ovr_damper", "Override: damper (0 none, 1 closed, 2 open)", "zg.ovr_damper", "Zone Group override: damper")
    if reheat:
        o_hoff = ovr("ovr_htg_off", "Override: force heating OFF/closed", "zg.ovr_htg_off", "Zone Group override: heating off", binary=True)
    sp_o = p.sw(p.eq(o_flow, 1, label="override: zero"), "0",
                p.sw(p.eq(o_flow, 2, label="override: Vcool-max"), vcm,
                     p.sw(p.eq(o_flow, 3, label="override: Vmin"), vmin_eff,
                          (p.sw(p.eq(o_flow, 4, label="override: Vheat-max"), vhm, pre, label="override 4") if reheat else pre),
                          label="override 3"), label="override 2"), label="override 1")
    p.hll("99999", sp_o, "0", out=vspt, label=f"active airflow setpoint Vspt ({sec}.5, non-negative)")

    # ---- damper loop (5.5.5.4 / 5.6.5.5) -----------------------------------------------------------------
    p.at(f"{sec}.5.{'5' if reheat else '4'}", "damper")
    den = p.mx(vcm, "1", label="normalising flow (guard)")
    vsp_p = p.mul(p.div(vspt, den, label="Vspt / Vcool-max"), "100", label="Vspt %")
    vac_p = p.mul(p.div(vact, den, label="Vact / Vcool-max"), "100", label="Vact %")
    d_en = p.and_(p.gt(vspt, "0", label="airflow setpoint > 0"), "!" + tav_cl, sf,
                  label="damper loop enabled: setpoint > 0, not in a TAV closed period (5.2.2.1.f) and AHU supply fan proven ON (5.1.2, no windup)")
    kig = p.sw(d_en, ki_d, "0", label="Ki gated by setpoint > 0")
    stup = p.sw(tav_on, p.div(tav_last, "2", label="last open position -> integral start"), "0",
                label="PID start value: last open-period position in TAV (5.2.2.1.f), else neutral (5.1.3)")
    pd = p.pid(kp_d, kig, vac_p, vsp_p, stup=stup, label="damper PI (E = Vspt - Vact)")
    dm = p.sw(d_en, p.hll("100", p.lc2(pd, "0", "50", "100", "100"), "0", label="clamp"), "0", label="damper loop (0 when setpoint 0)")
    rps_d = p.sw(tav_on, p.div(tav_rate, "60", label="TAV rate per second"), rps, label="damper rate: unlimited while TAV (5.2.2.1.f)")
    dm = p.rate(dm, d_en, rps_d, rps_d, label="damper rate limit (5.1.9; output 0 immediately when disabled)")
    p.at(f"{sec}.7.e" if reheat else f"{sec}.7.d")
    p.sw(p.eq(o_dmp, 1, label="override: closed"), "0", p.sw(p.eq(o_dmp, 2, label="override: open"), "100", dm, label="override open"),
         out=damper, label="damper command")

    # ---- reheat: DAT setpoint and coil (5.6.5.3, 5.6.5.4) -------------------------------------------------
    if reheat:
        p.at("5.6.5.3.a, 5.6.5.4", "reheat")
        datmax = p.add(th, maxT, label="maximum DAT = heating setpoint + MaxT")
        sat_lo = p.mn(sat_sp, datmax, label="AHU SAT setpoint, capped at max DAT (keeps High >= Low when SAT setpoint > Thtg + MaxT)")
        lcd = p.lc2(loop_h, sat_lo, "0", datmax, "50", label="heating loop 0..50 % -> AHU SAT setpoint .. max DAT (5.6.5.3.a)")
        dsp_h = p.hll(datmax, lcd, sat_lo, label="DAT setpoint 0..50 %, flat above 50 %")
        spa = p.sw(s_htg, dsp_h, dat_min, label="heating: reset DAT SP; otherwise minimum DAT SP")
        p.sw(fl["f_occ"], p.mx(spa, dat_min, label="Occupied: DAT SP no lower than minimum (5.6.5.4)"), spa, out=dat_sp, label="DAT setpoint")
        p.at("5.6.5.1, 5.6.5.2, 5.6.5.3.c, 5.6.5.3.c.1, 5.6.7.f")
        en_v = p.and_(p.or_(s_htg, fl["f_occ"], label="heating state or Occupied"), "!" + o_hoff, "!" + tav_cl, sf, out=valve_en,
                      label="coil control enabled (disabled in cool/deadband unless Occupied low-DAT guard; off when forced, TAV closed or AHU fan not proven ON, 5.1.2)")
        kig = p.sw(valve_en, ki_v, "0", label="Ki gated by coil enable")
        pv = p.pid(kp_v, kig, dat, dat_sp, label="coil PI (E = DAT setpoint - DAT)")
        vv = p.sw(valve_en, p.hll("100", p.lc2(pv, "0", "50", "100", "100"), "0", label="clamp"), "0", label="coil loop (0 when disabled)")
        p.rate(vv, valve_en, rps, rps, out=valve, label="coil rate limit (5.1.9; output 0 immediately when disabled)")

    # ---- deferred previous-value transfers (intentional one-scan lag, placed last) -------------------------
    p.at("5.4.5")
    for g, prev in post:
        p.xfer(g, out=prev, label="previous zone group value")
    return p


# ================================================================================================
# 2. ALARMS + box SystemOK
# ================================================================================================
def alarm(p, key, name, level, cond, delay, suppress, ex_s, post_s, clause):
    """5.1.12-style alarm: entry delay, exit hysteresis (5.1.12.3), post-exit suppression (5.1.12.5), non-latching (5.1.12.4)."""
    p.clause = clause
    alm = p.out(key, name, "", "BV", share=f"{p.ns}.{key}")
    psup = p.scratch(f"psup_{key}", f"post-exit suppression active ({key})", "", "BV")
    ok = p.or_(alm, "!" + psup, label=f"{key}: allowed (active or not in post-exit suppression)")
    trig = p.and_(p.dom(delay, cond, label=f"{key}: entry delay"), "!" + suppress, ok, label=f"{key}: trigger")
    p.dob(ex_s, trig, out=alm, label=f"{key}: exit hysteresis (5.1.12.3)")
    p.dob(post_s, alm, out=psup, label=f"{key}: post-exit suppression timer (5.1.12.5)")
    return alm


def prog_alarms(reg, reheat):
    ns = "vr" if reheat else "vc"
    nm = "rh" if reheat else "co"
    sec = "5.6" if reheat else "5.5"
    p = VProg(reg, f"g36_vav_{nm}_alarms", "G36 VAV terminal unit " + ("with reheat" if reheat else "cooling only") + " - alarms and SystemOK")
    p.ns = ns
    vact = p.inp("vact", "Discharge airflow (measured)", "L/s", share=f"{ns}.vact")
    vspt = p.inp("vspt", "Active airflow setpoint", "L/s", share=f"{ns}.vspt")
    dmp = p.inp("damper", "VAV damper position command", "%", share="zone.damper")
    vcm = p.par("vc_max", "Vcool-max (designer)", "L/s", 300, share="zone.vcool_max")
    sf = p.inp("sf_run", "AHU supply fan proven ON", "", "BV", share="ahu.sf_run", default=1)
    a_ok = p.inp("ahu_ok", "AHU SystemOK (5.1.19)", "", "BV", share="ahu.system_ok", default=1)
    mult_p = p.par("mult_p", "Importance-Multiplier: static pressure reset requests", "", 1, share=f"{ns}.mult_p", note="5.1.14.2.a.1")
    maint = p.inp("maint", "Terminal unit in maintenance mode (suppresses all alarms of this box)", "", "BV", share="zone.maint", default=0, note="5.1.12.2.a")
    ex_s = p.par("exit_s", "Alarm exit hysteresis time", "s", 5, share="alarm.exit_s", note="5.1.12.3.a")
    post3 = p.par("post3_s", "Level 3 post-exit suppression period", "s", 86400, share="alarm.post3_s", note="5.1.12.5.c: 24 h")
    post4 = p.par("post4_s", "Level 4 post-exit suppression period", "s", 604800, share="alarm.post4_s", note="5.1.12.5.d: 7 days")
    f70 = p.par("f70", "Low airflow Level 4 threshold (fraction of setpoint)", "", 0.7, share=f"{ns}.f70", note=f"{sec}.6.1.a")
    f50 = p.par("f50", "Low airflow Level 3 threshold (fraction of setpoint)", "", 0.5, share=f"{ns}.f50", note=f"{sec}.6.1.b")
    d_lf = p.par("lf_delay", "Low airflow alarm delay", "s", 600, note=f"{sec}.6.1.a/b: 10 min")
    f10 = p.par("cal_frac", "Sensor calibration / leaking damper threshold (fraction of Vcool-max)", "", 0.1, note=f"{sec}.6.{'3' if reheat else '2'}")
    cfm = p.par("cal_min", "Sensor calibration / leaking damper threshold (absolute)", "L/s", CFM50, note="50 cfm = 23.6 L/s")
    d_cal = p.par("cal_delay", "Airflow sensor calibration alarm delay", "s", 1800, note=f"{sec}.6.{'3' if reheat else '2'}: 30 min")
    d_lk = p.par("leak_delay", "Leaking damper alarm delay", "s", 600, note=f"{sec}.6.{'4' if reheat else '3'}: 10 min")
    sok_d = p.par("sok_delay", "Box SystemOK: time achieving setpoints", "s", 300, note="5.1.19.3.b: 5 min")
    if reheat:
        dat = p.inp("dat", "Discharge air temperature", C, share="zone.dat")
        dsp = p.inp("dat_sp", "Discharge air temperature setpoint", C, share=f"{ns}.dat_sp")
        vlv = p.inp("valve", "Heating signal (coil/valve command)", "%", share=f"{ns}.valve")
        v_en = p.inp("valve_en", "Heating coil control enabled", "", "BV", share=f"{ns}.valve_en")
        sat = p.inp("sat", "AHU supply air temperature (measured)", C, share="ahu.sat", default=13)
        sat_dt = p.par("sat_dt", "Heating SAT / DAT margin above room temperature", "K", 3, share=f"{ns}.sat_dt")
        h_ok = p.inp("hw_ok", "Heating hot-water SystemOK (5.1.19)", "", "BV", share="hw.system_ok", default=1)
        h_on = p.inp("hw_on", "Heating hot-water plant proven ON", "", "BV", share="hw.plant_on", default=0)
        mult_h = p.par("mult_hw", "Importance-Multiplier: hot-water reset requests", "", 1, share=f"{ns}.mult_hw", note="5.1.14.2.a.1")
        t4 = p.par("dat4", "Low DAT Level 4: DAT below setpoint by", "K", 8.3, note="5.6.6.2.a: 8.3 C (15 F)")
        t3 = p.par("dat3", "Low DAT Level 3: DAT below setpoint by", "K", 17, note="5.6.6.2.b: 17 C (30 F)")
        d_ld = p.par("lowdat_delay", "Low DAT alarm delay", "s", 600, note="5.6.6.2.a/b: 10 min")
        d_lv = p.par("leakv_delay", "Leaking valve alarm delay", "s", 900, note="5.6.6.5: 15 min")

    p.at("5.1.19.5, 5.1.12.2", "alarms")
    sup_all = p.or_("!" + a_ok, maint, label="suppress all (air-side SystemOK false 5.1.19.5.c / maintenance 5.1.12.2)")
    lf_sup = p.or_(sup_all, "!" + p.gt(mult_p, "0", label="static pressure multiplier > 0"), label=f"suppress low airflow ({sec}.6.1.c)")
    vpos = p.gt(vspt, "0", label="setpoint greater than zero")
    thr = p.mx(p.mul(vcm, f10, label="10 % of Vcool-max"), cfm, label="larger of 10 % Vcool-max or 50 cfm")
    a4 = alarm(p, "alm_lowflow4", "Low airflow alarm (Level 4)", 4,
               p.and_(vpos, p.gt(p.mul(vspt, f70), vact, label="Vact < 70 % Vspt"), label="airflow < 70 % while Vspt > 0"),
               d_lf, lf_sup, ex_s, post4, f"{sec}.6.1.a, 5.1.12")
    a3 = alarm(p, "alm_lowflow3", "Low airflow alarm (Level 3)", 3,
               p.and_(vpos, p.gt(p.mul(vspt, f50), vact, label="Vact < 50 % Vspt"), label="airflow < 50 % while Vspt > 0"),
               d_lf, lf_sup, ex_s, post3, f"{sec}.6.1.b, 5.1.12")
    c3 = alarm(p, "alm_flowcal", "Airflow sensor calibration alarm (Level 3)", 3,
               p.and_("!" + sf, p.gt(vact, thr, label="Vact > threshold"), label="fan OFF and airflow above threshold"),
               d_cal, sup_all, ex_s, post3, f"{sec}.6.{'3' if reheat else '2'}, 5.1.12")
    lk = alarm(p, "alm_leakdmp", "Leaking damper alarm (Level 4)", 4,
               p.and_("!" + p.gt(dmp, "0", label="damper position nonzero"), p.gt(vact, thr), sf, label="damper 0 %, airflow above threshold, fan ON"),
               d_lk, sup_all, ex_s, post4, f"{sec}.6.{'4' if reheat else '3'}, 5.1.12")
    l3s, alls = [a3, c3], [a4, a3, c3, lk]
    if reheat:
        sup_t = p.or_(sup_all, "!" + h_ok, "!" + p.gt(mult_h, "0", label="hot-water multiplier > 0"),
                      label="suppress low-temperature alarms (HW SystemOK false 5.1.19.5.b / multiplier 0 5.6.6.2.c)")
        short = p.sub(dsp, dat, label="DAT setpoint - DAT")
        base = p.and_(h_on, v_en, label="HW plant proven ON and coil control enabled")
        d4 = alarm(p, "alm_lowdat4", "Low discharge air temperature alarm (Level 4)", 4,
                   p.and_(base, p.gt(short, t4), label="DAT 8.3 K below setpoint"), d_ld, sup_t, ex_s, post4, "5.6.6.2.a, 5.1.12")
        d3 = alarm(p, "alm_lowdat3", "Low discharge air temperature alarm (Level 3)", 3,
                   p.and_(base, p.gt(short, t3), label="DAT 17 K below setpoint"), d_ld, sup_t, ex_s, post3, "5.6.6.2.b, 5.1.12")
        lv = alarm(p, "alm_leakvlv", "Leaking valve alarm (Level 4)", 4,
                   p.and_("!" + p.gt(vlv, "0", label="valve position nonzero"), p.gt(dat, p.add(sat, sat_dt, label="AHU SAT + 3 K")), sf,
                          label="valve 0 %, DAT above AHU SAT + 3 K, fan ON"), d_lv, sup_all, ex_s, post4, "5.6.6.5, 5.1.12")
        l3s.append(d3)
        alls += [d4, d3, lv]
    p.at("5.1.19.3, 5.1.19.4.a, 5.1.19.5", "systemok")
    anyl3 = p.or_(*l3s, label="any Level 3 alarm of this box")
    sok = p.out("systemok", "VAV box SystemOK", "", "BV", share=f"{ns}.systemok")
    p.and_(sf, p.dom(sok_d, "!" + anyl3, label="no Level 1-3 alarm for the SystemOK time"), out=sok, label="box SystemOK (fan proven and no Level 3 alarm for 5 min)")
    p.at("5.1.19.5 (last bullet)")
    ina = p.out("in_alarm", "VAV box in alarm (suppresses zone alarms for this zone only)", "", "BV", share=f"{ns}.in_alarm")
    p.or_(*alls, out=ina, label="any box alarm")
    return p


# ================================================================================================
# 3. REQUESTS
# ================================================================================================
def prog_requests(reg, reheat):
    ns = "vr" if reheat else "vc"
    nm = "rh" if reheat else "co"
    sec = "5.6" if reheat else "5.5"
    p = VProg(reg, f"g36_vav_{nm}_requests", "G36 VAV terminal unit " + ("with reheat" if reheat else "cooling only") + " - system requests")
    p.ns = ns
    post = []
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz")
    tc = p.inp("tclg", "Zone cooling setpoint (active)", C, share="zone.Tclg")
    mode = p.inp("mode", MODE_ENUM, "enum", share="zone.mode", default=1)
    loop_c = p.inp("loop_c", "Cooling loop output", "%", share=f"{ns}.loop_c")
    dmp = p.inp("damper", "VAV damper position command", "%", share="zone.damper")
    vspt = p.inp("vspt", "Active airflow setpoint", "L/s", share=f"{ns}.vspt")
    vact = p.inp("vact", "Discharge airflow (measured)", "L/s", share=f"{ns}.vact")
    sok = p.inp("systemok", "VAV box SystemOK", "", "BV", share=f"{ns}.systemok")
    f50 = p.par("f50", "Static pressure request: airflow fraction for 3 requests", "", 0.5, share=f"{ns}.f50")
    f70 = p.par("f70", "Static pressure request: airflow fraction for 2 requests", "", 0.7, share=f"{ns}.f70")
    mult_s = p.par("mult_sat", "Importance-Multiplier: cooling SAT reset requests", "", 1, share=f"{ns}.mult_sat", note="5.1.14.2.a.1")
    mult_p = p.par("mult_p", "Importance-Multiplier: static pressure reset requests", "", 1, share=f"{ns}.mult_p")
    t3 = p.par("t_hi", "Cooling SAT request: Tz above Tclg by (3 requests)", "K", 3, note=f"{sec}.8.1.a: 3 C (5 F)")
    t2 = p.par("t_lo", "Cooling SAT request: Tz above Tclg by (2 requests)", "K", 2, note=f"{sec}.8.1.b: 2 C (3 F)")
    t_d = p.par("t_delay", "Cooling SAT request time delay", "s", 120, note=f"{sec}.8.1.a/b: 2 min")
    up = p.par("up95", "Request on above (loop / damper / valve)", "%", 95, note="8.1.c, 8.2.c, 8.3.c, 8.4.a")
    dn = p.par("dn85", "Request off below (loop / damper / valve)", "%", 85, note="8.1.c, 8.2.c, 8.3.c")
    p_d = p.par("p_delay", "Static pressure request time delay", "s", 60, note=f"{sec}.8.2.a/b: 1 min")
    sp_k = p.par("sup_per_k", "Setpoint-change suppression per K of difference", "min/K", 9, note="5.1.20.1.b: 9 min per C (5 min per F)")
    sp_m = p.par("sup_max", "Setpoint-change suppression maximum", "min", 30, note="5.1.20.1.b: 30 min")
    sp_e = p.par("sp_eps", "Setpoint change detection threshold", "K", 0.01, note="'any change' (5.1.20.1); small threshold to ignore AI noise")
    rh_x = p.par("rh_x", "Request-hours accumulation interval x", "min", 5, share="alarm.rh_x", note="5.1.14.2.a.2: 5 min")
    rh_max = p.par("rh_reset_h", "Run-hours at which accumulators auto-reset", "h", 400, share="alarm.rh_reset_h", note="5.1.14.2.a.5.i")
    rh_alm_h = p.par("rh_alm_h", "Request-hours alarm: run-hours above", "h", 40, share="alarm.rh_alm_h", note="5.1.14.2.a.6")
    rh_alm_p = p.par("rh_alm_pct", "Request-hours alarm: cumulative % above", "%", 70, share="alarm.rh_alm_pct", note="5.1.14.2.a.6")
    ex_s = p.par("exit_s", "Alarm exit hysteresis time", "s", 5, share="alarm.exit_s")
    post4 = p.par("post4_s", "Level 4 post-exit suppression period", "s", 604800, share="alarm.post4_s")
    maint = p.inp("maint", "Terminal unit in maintenance mode", "", "BV", share="zone.maint", default=0, note="5.1.12.2.a")
    ext_sup = p.par("ext_sup", "Take setpoint-change suppression from the zones area (1) or this program (0)", "", SWITCH_DEFAULTS["ext_sup"], "BV",
                    note="zone.sup_req_clg (zones area 5.1.20.1.b) vs. own timer")
    z_sup = p.inp("zone_sup", "Cooling request suppression from the zones area (used when ext_sup = 1)", "", "BV", share="zone.sup_req_clg", default=0)
    if reheat:
        dsp = p.inp("dat_sp", "Discharge air temperature setpoint", C, share=f"{ns}.dat_sp")
        dat = p.inp("dat", "Discharge air temperature", C, share="zone.dat")
        vlv = p.inp("valve", "Heating signal (coil/valve command)", "%", share=f"{ns}.valve")
        v_en = p.inp("valve_en", "Heating coil control enabled", "", "BV", share=f"{ns}.valve_en")
        mult_h = p.par("mult_hw", "Importance-Multiplier: hot-water reset requests", "", 1, share=f"{ns}.mult_hw")
        h3 = p.par("h_hi", "HW request: DAT below setpoint by (3 requests)", "K", 17, note="5.6.8.3.a: 17 C (30 F)")
        h2 = p.par("h_lo", "HW request: DAT below setpoint by (2 requests)", "K", 8, note="5.6.8.3.b: 8 C printed (15 F = 8.3 K)")
        h_d = p.par("h_delay", "HW request time delay", "s", 300, note="5.6.8.3.a/b: 5 min")
        pl_dn = p.par("pl_dn", "HW plant request off below (valve)", "%", 10, note="5.6.8.4.a: 10 %")

    r_sat_raw = p.out("r_sat_raw", "Cooling SAT requests before multiplier", "#", share=f"{ns}.r_sat_raw")
    r_sat = p.out("r_sat", "Cooling SAT reset requests (to AHU)", "#", share=f"{ns}.r_sat")
    r_p_raw = p.out("r_p_raw", "Static pressure requests before multiplier", "#", share=f"{ns}.r_p_raw")
    r_p = p.out("r_p", "Static pressure reset requests (to AHU)", "#", share=f"{ns}.r_p")
    if reheat:
        r_hw_raw = p.out("r_hw_raw", "Hot-water reset requests before multiplier", "#", share=f"{ns}.r_hw_raw")
        r_hw = p.out("r_hw", "Hot-water reset requests (to HW plant)", "#", share=f"{ns}.r_hw")
        r_hwp = p.out("r_hwp", "Heating hot-water plant requests", "#", share=f"{ns}.r_hwp")
    sup = p.out("sup_sp", "Setpoint-change suppression active", "", "BV", share=f"{ns}.sup_sp")
    own_sup = p.scratch("own_sup", "Setpoint-change suppression (own timer)", "", "BV")
    p.at("5.4.6", "modes")
    f_un = p.eq(mode, 6, label="mode = Unoccupied")

    # ---- 5.1.20.1.b suppression after cooling setpoint change ------------------------------------------
    p.at("5.1.20.1.b", "suppression")
    prev = p.scratch("prev_tclg", "previous cooling setpoint", C)
    d = p.sub(tc, prev, label="setpoint change")
    neg = p.mul(sp_e, "-1", label="-threshold")
    chg = p.not_(p.blk("Within", {"High Limit": sp_e, "Input": d, "Low Limit": neg}, label="no change"), label="setpoint changed")
    gap = p.sub(tz, tc, label="Tz - new setpoint")
    ab = p.hll("99999", gap, p.mul(gap, "-1", label="-(Tz - setpoint)"), label="|Tz - new setpoint| (K)")
    dly = p.hll(p.mul(sp_m, "60", label="maximum, s"), p.mul(ab, p.mul(sp_k, "60", label="s per K"), label="s of suppression"), "0",
                label="suppression time (<= maximum)")
    hold = p.scratch("sup_hold", "suppression time held", "s")
    p.sw(chg, dly, hold, out=hold, label="capture suppression time at change")
    p.dob(hold, chg, out=own_sup, label="suppression period after change")
    p.sw(ext_sup, z_sup, own_sup, out=sup, label="suppression (own, or zones-area flag when ext_sup = 1)")
    post.append((tc, prev))

    # ---- cooling SAT requests (5.5.8.1 / 5.6.8.1) ------------------------------------------------------------
    p.at(f"{sec}.8.1", "sat_requests")
    dT = p.sub(tz, tc, label="Tz - Tclg")
    a = p.and_(p.dom(t_d, p.gt(dT, t3), label="Tz > Tclg + 3 K for 2 min"), "!" + sup, label="(a) after suppression")
    b = p.and_(p.dom(t_d, p.gt(dT, t2), label="Tz > Tclg + 2 K for 2 min"), "!" + sup, label="(b) after suppression")
    rdb = p.sub(up, dn, label="release deadband 95 - 85")
    lat = p.cmp(loop_c, up, "0", rdb, label="(c) cooling loop > 95 % until < 85 %")
    p.sw(a, "3", p.sw(b, "2", p.sw(lat, "1", "0", label="(c)/(d)"), label="(b)"), out=r_sat_raw, label="cooling SAT requests 3/2/1/0")
    p.at("5.1.14.2.c")
    p.mul(r_sat_raw, mult_s, out=r_sat, label="requests x Importance-Multiplier")

    # ---- static pressure requests (5.5.8.2 / 5.6.8.2) ----------------------------------------------------------
    p.at(f"{sec}.8.2", "pressure_requests")
    hi = p.gt(dmp, up, label="damper > 95 %")
    lat = p.cmp(dmp, up, "0", rdb, label="(c) damper > 95 % until < 85 %")
    vpos = p.gt(vspt, "0", label="setpoint > 0")
    q3 = p.dom(p_d, p.and_(vpos, p.gt(p.mul(vspt, f50), vact, label="Vact < 50 % Vspt"), hi, label="(a) condition"), label="(a) for 1 min")
    q2 = p.dom(p_d, p.and_(vpos, p.gt(p.mul(vspt, f70), vact, label="Vact < 70 % Vspt"), hi, label="(b) condition"), label="(b) for 1 min")
    p.sw(q3, "3", p.sw(q2, "2", p.sw(lat, "1", "0", label="(c)/(d)"), label="(b)"), out=r_p_raw, label="static pressure requests 3/2/1/0")
    p.at("5.1.14.2.c")
    p.mul(r_p_raw, mult_p, out=r_p, label="requests x Importance-Multiplier")

    if reheat:
        p.at("5.6.8.3", "hw_requests")
        short = p.sub(dsp, dat, label="DAT setpoint - DAT")
        w3 = p.dom(h_d, p.and_(v_en, p.gt(short, h3), label="coil control on and DAT 17 K low"), label="DAT 17 K below setpoint for 5 min")
        w2 = p.dom(h_d, p.and_(v_en, p.gt(short, h2), label="coil control on and DAT 8 K low"), label="DAT 8 K below setpoint for 5 min")
        vl = p.cmp(vlv, up, "0", rdb, label="(c) HW valve > 95 % until < 85 %")
        p.sw(w3, "3", p.sw(w2, "2", p.sw(vl, "1", "0", label="(c)/(d)"), label="(b)"), out=r_hw_raw, label="HW reset requests 3/2/1/0")
        p.at("5.1.14.2.c")
        p.mul(r_hw_raw, mult_h, out=r_hw, label="requests x Importance-Multiplier")
        p.at("5.6.8.4")
        pl = p.cmp(vlv, up, "0", p.sub(up, pl_dn, label="release deadband 95 - 10"), label="HW valve > 95 % until < 10 %")
        p.sw(pl, "1", "0", out=r_hwp, label="heating hot-water plant requests 1/0")

    # ---- 5.1.14.2.a request-hours accumulators, run hours, cumulative %, alarm -----------------------------------
    p.at("5.1.14.2.a.2-a.6", "request_hours")
    step_s = p.mul(rh_x, "60", label="accumulation interval, s")
    step_h = p.div(rh_x, "60", label="accumulation interval, h (x/60)")
    pulse = p.scratch("rh_pulse", "request-hours step pulse", "", "BV")
    p.dom(step_s, p.and_("!" + pulse, "1", label="timer run gate"), out=pulse, label="x-minute step timer")
    kinds = [("sat", "cooling SAT", r_sat_raw, mult_s), ("p", "static pressure", r_p_raw, mult_p)]
    if reheat:
        kinds.append(("hw", "hot-water", r_hw_raw, mult_h))
    for k, nmx, raw, mult in kinds:
        rst = p.par(f"rh_reset_{k}", f"Reset request-hours accumulator: {nmx} (momentary)", "", 0, "BV", share=f"{ns}.rh_reset_{k}",
                    note=f"{sec}.7.{'g' if reheat else 'e'}")
        grs = p.inp(f"g_rh_reset_{k}", f"Zone Group / global request-hours reset: {nmx}", "", "BV", share=f"zg.rh_reset_{k}", default=0)
        acc = p.out(f"rh_{k}", f"Request-hours accumulator: {nmx}", "h", share=f"{ns}.rh_{k}")
        run = p.out(f"run_{k}", f"System run-hours total ({nmx} accumulator)", "h", share=f"{ns}.run_{k}")
        cum = p.out(f"cum_{k}", f"Cumulative % request-hours: {nmx}", "%", share=f"{ns}.cum_{k}")
        auto = p.gt(run, rh_max, label=f"{k}: run-hours > 400 (auto reset, 5.1.14.2.a.5.i)")
        ss1 = p.blk("SingleShot", [rst], label=f"{k}: manual reset edge")
        ss2 = p.blk("SingleShot", [grs], label=f"{k}: global reset edge (5.1.14.2.a.5.ii)")
        rall = p.or_(auto, ss1, ss2, label=f"{k}: reset accumulators")
        inc = p.mul(p.mul(raw, sok, label="requests while SystemOK"), step_h, label="request-hours increment")
        p.sw(rall, "0", p.add(acc, p.mul(inc, pulse, label="increment on step")), out=acc, label=f"{k}: Request-Hours accumulator (5.1.14.2.a.2)")
        runinc = p.mul(p.mul("!" + f_un, "1", label="hours not in Unoccupied"), step_h)
        p.sw(rall, "0", p.add(run, p.mul(runinc, pulse, label="run-hour step")), out=run, label=f"{k}: System Run-Hours (5.1.14.2.a.3)")
        p.mul(p.div(acc, p.mx(run, "0.001", label="run-hours (guard)"), label="request-hours / run-hours"), "100", out=cum,
              label=f"{k}: Cumulative % (5.1.14.2.a.4)")
        alarm(p, f"alm_rh_{k}", f"Request-hours alarm {nmx} (Level 4)", 4,
              p.and_(p.gt(mult, "0", label="multiplier > 0"), p.gt(cum, rh_alm_p, label="cumulative % > 70"),
                     p.gt(run, rh_alm_h, label="run-hours > 40"), label=f"{k}: alarm condition"),
              "0", maint, ex_s, post4, "5.1.14.2.a.6, 5.1.12")
    p.at("5.1.20.1.b")
    for src, prv in post:
        p.xfer(src, out=prv, label="previous value")
    return p


# ================================================================================================
def build(box, av_base=100, bv_base=100):
    """box = 'co' (cooling only, 5.5) or 'rh' (reheat, 5.6).  Returns (registry, {name: Prog})."""
    reheat = box == "rh"
    reg = Registry(av_base, bv_base)
    progs = {}
    progs["loops"] = prog_loops(reg, reheat)
    progs["alarms"] = prog_alarms(reg, reheat)
    progs["requests"] = prog_requests(reg, reheat)
    return reg, progs


def build_files(outdir, box, av_base=100, bv_base=100):
    reg, progs = build(box, av_base, bv_base)
    info = {}
    for k, p in progs.items():
        errs, warns = p.build_zip(outdir)
        info[k] = (p, errs, warns)
    return reg, info


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(HERE), "importable", "vav")
    for box in ("co", "rh"):
        reg, info = build_files(os.path.join(out, box), box)
        for k, (p, errs, warns) in info.items():
            nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
            print(f"{p.name:28s} blocks {nb:4d} points {len(p.points):4d} errors {len(errs)} warnings {len(warns)}")
