"""
programs.py - the G36 sequence programs, written against g36lib (offline; emits specs only).

Every program uses ONLY block types in the plugin generator's catalogue (types seen in Optergy's own
sample projects). Conventions: see ../CONVENTIONS.md. All numeric defaults are PLACEHOLDERS that are typical of
published G36 defaults; they are NOT authoritative - size them per job against the licensed standard.

PID idiom used throughout: the Optergy PID is E = FB - SP, Out = 50 + Kp*E + I (0-100). To get a
"positive-error = open more" loop WITHOUT negative gains we swap the pins: SP <- measured value,
FB <- required value (so E = required - measured). Output 50..100 is then mapped to 0..100 % by a
Two-Point LC and clamped. Ki is gated to 0 by a Switch when the loop is disabled (Optergy sample pattern);
per the Help Guide a zero Ki also parks the integral at STUP.
"""
from g36lib import Registry, Prog

C = "C"  # unit shorthand


# ------------------------------------------------------------------------------------------------
# Generic Trim & Respond macro (G36 "Trim & Respond" logic)
# ------------------------------------------------------------------------------------------------
def trim_respond(p, ns, *, fan_on, R, out_key, out_name, unit, share_out=None, sp0, spmin, spmax,
                 trim, res, resmax, direction, td=600, t=120, ign=2):
    """Add T&R blocks to Prog p. sp0/spmin/spmax/trim/res/resmax/direction/td/t/ign: either a number
    (-> creates a parameter AV with that default) or an existing point string (e.g. 'AV-12')."""
    def P(key, name, u, v):
        if isinstance(v, str) and ("-" in v and v.split("-")[0] in ("AV", "BV", "AI", "BI")):
            return v
        return p.par(f"{ns}{key}", f"{name} [{ns.rstrip('_')}]" if ns else name, u, v)
    sp0 = P("sp0", "SP0 initial setpoint", unit, sp0)
    spmin = P("spmin", "SPmin", unit, spmin)
    spmax = P("spmax", "SPmax", unit, spmax)
    trim = P("trim", "SPtrim (signed, per step with R<=I)", unit, trim)
    res = P("res", "SPres (magnitude per excess request)", unit, res)
    resmax = P("resmax", "SPres-max (magnitude cap per step)", unit, resmax)
    d = P("dir", "Dir (+1 respond raises SP, -1 lowers)", "", direction)
    td_ = P("td", "Td initial hold after fan on", "s", td)
    t_ = P("t", "T time step", "s", t)
    ign_ = P("ign", "I requests ignored", "", ign)
    out = p.out(out_key, out_name, unit, share=share_out, default=None)
    # initial value = SP0 (sim/PT AV default)
    active = p.dom(td_, fan_on, label=f"{ns}T&R active (fan on > Td)")
    pulse = p._pt("scr", f"{ns}pulse", f"{ns}T&R step pulse (1 scan every T)", "", 0, "BV")
    gate = p.and_("!" + pulse, active, label="timer run gate")
    p.dom(t_, gate, out=pulse, label="T&R step timer -> pulse")
    rnet = p.sub(R, ign_, label="R - I")
    flag = p.cmp(rnet, "0.5", label="R > I (requests exceed ignore)")
    raw = p.mul(rnet, res, label="(R-I) x SPres")
    cap = p.hll(resmax, raw, "0", label="cap at SPres-max, floor 0")
    rs = p.mul(cap, d, label="signed respond amount")
    step = p.sw(flag, rs, trim, label="step = respond if R>I else trim")
    stepg = p.mul(step, pulse, label="step x pulse")
    sm = p.add(out, stepg, label="SP + step (self feedback)")
    lim = p.hll(spmax, sm, spmin, label="clamp SPmin..SPmax")
    p.sw(active, lim, sp0, out=out, label="SP = limited if active else SP0")
    return out, active


def prog_trim_respond_generic(reg):
    p = Prog(reg, "g36_trim_respond", "G36 generic Trim and Respond", "generic T&R template")
    fan = p.inp("fan_on", "Device proven on (fan/pump)", "", "BV", 0)
    R = p.inp("R", "Requests R (sum)", "#", "AV", 0)
    trim_respond(p, "", fan_on=fan, R=R, out_key="sp", out_name="T&R setpoint output", unit="",
                 sp0=100, spmin=0, spmax=1000, trim=-10, res=15, resmax=30, direction=1)
    return p


# ------------------------------------------------------------------------------------------------
# Optimal start (warm-up / cool-down) - simplified, no learning
# ------------------------------------------------------------------------------------------------
def prog_opt_start(reg):
    p = Prog(reg, "g36_opt_start", "G36 optimal start warm-up / cool-down (simplified)")
    tz = p.inp("tz", "Zone group temperature (avg or worst)", C, share="zone.Tz", default=21)
    oat = p.inp("oat", "Outdoor air temperature", C, share="site.oat", default=10)
    occ = p.inp("occ", "Occupancy schedule (1 = occupied)", "", "BV", share="zone.occ")
    tmin = p.inp("t_next", "Minutes to next scheduled occupancy", "min", default=9999,
                 note="from Schedule block 'Time to Next Start' (units GAP) or external; 9999 = none")
    htg = p.par("occ_htg", "Occupied heating SP (target)", C, 21.1, share="zone.occ_htg")
    clg = p.par("occ_clg", "Occupied cooling SP (target)", C, 23.9, share="zone.occ_clg")
    maxw = p.par("max_wu", "Max warm-up lead", "min", 180)
    maxc = p.par("max_cd", "Max cool-down lead", "min", 180)
    rw_c = p.par("rw_cold", "Warm-up rate at cold OAT", "K/h", 2.0, note="placeholder; no learning (GAP)")
    ow_c = p.par("ow_cold", "OAT for cold rate", C, -20)
    rw_m = p.par("rw_mild", "Warm-up rate at mild OAT", "K/h", 5.0)
    ow_m = p.par("ow_mild", "OAT for mild rate", C, 10)
    rc_h = p.par("rc_hot", "Cool-down rate at hot OAT", "K/h", 2.0)
    oc_h = p.par("oc_hot", "OAT for hot rate", C, 35)
    rc_m = p.par("rc_mild", "Cool-down rate at mild OAT", "K/h", 4.0)
    oc_m = p.par("oc_mild", "OAT for mild rate", C, 20)
    rmin = p.par("rate_min", "Minimum rate (guard divide by zero)", "K/h", 0.5)
    db = p.par("db", "Start deadband (dT below which no pre-condition)", "K", 0.3)
    # warm-up
    p.new_page("warmup")
    dtw = p.sub(htg, tz, label="warm-up dT = occ htg SP - Tz")
    rw = p.lc2(oat, rw_c, ow_c, rw_m, ow_m, label="warm-up rate vs OAT")
    rw = p.mx(rw, rmin, label="rate >= min")
    lw = p.mul(p.div(dtw, rw, label="dT / rate (h)"), "60", label="lead minutes")
    lw = p.hll(maxw, lw, "0", label="lead 0..max")
    need_w = p.cmp(dtw, db, label="dT > db")
    due_w = p.cmp(lw, tmin, label="lead > minutes to occupancy")
    setw = p.and_(need_w, due_w, "!" + occ, label="warm-up start condition")
    wu = p.out("wu_req", "Warm-up request (to zone group)", "", "BV", share="zone.wu_req")
    p.latch(setw, occ, out=wu, label="warm-up latch (reset when occupied)")
    # cool-down
    p.new_page("cooldown")
    dtc = p.sub(tz, clg, label="cool-down dT = Tz - occ clg SP")
    rc = p.lc2(oat, rc_m, oc_m, rc_h, oc_h, label="cool-down rate vs OAT")
    rc = p.mx(rc, rmin, label="rate >= min")
    lc = p.mul(p.div(dtc, rc, label="dT / rate (h)"), "60", label="lead minutes")
    lc = p.hll(maxc, lc, "0", label="lead 0..max")
    need_c = p.cmp(dtc, db, label="dT > db")
    due_c = p.cmp(lc, tmin, label="lead > minutes to occupancy")
    setc = p.and_(need_c, due_c, "!" + occ, label="cool-down start condition")
    cd = p.out("cd_req", "Cool-down request (to zone group)", "", "BV", share="zone.cd_req")
    p.latch(setc, occ, out=cd, label="cool-down latch (reset when occupied)")
    return p


# ------------------------------------------------------------------------------------------------
# Zone setpoints and occupancy modes
# ------------------------------------------------------------------------------------------------
def prog_zone_sp(reg):
    p = Prog(reg, "g36_zone_sp", "G36 zone setpoints and occupancy modes")
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=21)
    occ = p.inp("occ", "Occupancy schedule/override (1 = occupied)", "", "BV", share="zone.occ")
    wur = p.inp("wu_req", "Warm-up request", "", "BV", share="zone.wu_req")
    cdr = p.inp("cd_req", "Cool-down request", "", "BV", share="zone.cd_req")
    adj = p.inp("adj", "Occupant setpoint adjustment (+/-)", "K", default=0, note="wall-module offset")
    oc = p.par("occ_clg", "Occupied cooling SP", C, 23.9, share="zone.occ_clg")
    oh = p.par("occ_htg", "Occupied heating SP", C, 21.1, share="zone.occ_htg")
    uc = p.par("un_clg", "Unoccupied cooling SP", C, 29.4)
    uh = p.par("un_htg", "Unoccupied heating SP", C, 15.6)
    am = p.par("adj_max", "Max occupant adjustment", "K", 1.5)
    dbm = p.par("db_min", "Min cooling-heating SP separation", "K", 0.5)
    hy = p.par("hyst", "Setback/setup hysteresis", "K", 0.5)
    # mode flags (precedence: Occupied > Warm-up > Cool-down > Setback > Setup > Unoccupied)
    wu = p.and_(wur, "!" + occ, label="warm-up eff")
    cd = p.and_(cdr, "!" + occ, "!" + wu, label="cool-down eff")
    sbr = p.cmp(uh, tz, "0", hy, label="Tz < unocc htg SP (hyst)")
    sb = p.and_(sbr, "!" + occ, "!" + wu, "!" + cd, label="setback")
    sur = p.cmp(tz, uc, "0", hy, label="Tz > unocc clg SP (hyst)")
    su = p.and_(sur, "!" + occ, "!" + wu, "!" + cd, "!" + sb, label="setup")
    un = p.and_("!" + occ, "!" + wu, "!" + cd, "!" + sb, "!" + su, label="unoccupied")
    m5 = p.sw(su, "5", "6")
    m4 = p.sw(sb, "4", m5)
    m3 = p.sw(cd, "3", m4)
    m2 = p.sw(wu, "2", m3)
    mode = p.out("mode", "Zone mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc)", "enum", share="zone.mode")
    p.sw(occ, "1", m2, out=mode, label="zone mode")
    for key, nm, pt in (("f_occ", "Mode flag Occupied", occ), ("f_wu", "Mode flag Warm-up", wu),
                        ("f_cd", "Mode flag Cool-down", cd), ("f_sb", "Mode flag Setback", sb),
                        ("f_su", "Mode flag Setup", su), ("f_un", "Mode flag Unoccupied", un)):
        o = p.out(key, nm, "", "BV", share=f"zone.{key}")
        p.xfer(pt, out=o, label=nm)
    # setpoints
    nadj = p.mul(am, "-1", label="-adj_max")
    al = p.hll(am, adj, nadj, label="limit adjustment")
    ae = p.sw(occ, al, "0", label="adjustment only when occupied")
    hh = p.sw(p.or_(occ, wu), oh, uh, label="heating base (occ/warm-up -> occ SP)")
    cc = p.sw(p.or_(occ, cd), oc, uc, label="cooling base (occ/cool-down -> occ SP)")
    th = p.out("thtg", "Zone heating setpoint", C, share="zone.Thtg")
    p.add(hh, ae, out=th, label="Thtg = base + adj")
    craw = p.add(cc, ae, label="Tclg raw = base + adj")
    cmin = p.add(th, dbm, label="Thtg + min separation")
    tc = p.out("tclg", "Zone cooling setpoint", C, share="zone.Tclg")
    p.mx(craw, cmin, out=tc, label="Tclg = max(raw, Thtg + sep)")
    return p


# ------------------------------------------------------------------------------------------------
# VAV box (shared parts)
# ------------------------------------------------------------------------------------------------
def _vav(reg, reheat):
    ns = "vr" if reheat else "vc"
    name = "g36_vav_reheat" if reheat else "g36_vav_cooling_only"
    p = Prog(reg, name, "G36 VAV terminal unit " + ("with reheat" if reheat else "cooling only"))
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=21)
    tc = p.inp("tclg", "Zone cooling setpoint", C, share="zone.Tclg", default=23.9)
    th = p.inp("thtg", "Zone heating setpoint", C, share="zone.Thtg", default=21.1)
    f = {k: p.inp(k, f"Zone mode flag {k}", "", "BV", share=f"zone.{k}") for k in ("f_occ", "f_cd", "f_un")}
    va = p.inp("vact", "Measured box airflow", "L/s", default=0, share=f"{ns}.vact", note="airflow input (AI-97/99 style)")
    if reheat:
        dat = p.inp("dat", "Discharge air temperature", C, default=18)
        sat = p.inp("sat", "AHU supply air temperature (lower bound for DAT SP)", C, share="ahu.sat", default=13)
    kpc = p.par("kp_c", "Cooling loop Kp", "units/K", 25)
    kic = p.par("ki_c", "Cooling loop Ki", "units/min/K", 2)
    vcm = p.par("vc_max", "Vcool-max", "L/s", 300)
    vcn = p.par("vc_min", "Vcool-min", "L/s", 60)
    vmin = p.par("v_min", "Vmin (occupied minimum, ventilation)", "L/s", 60)
    thr = p.par("loop_thr", "Loop threshold for active state", "%", 0.5)
    kpd = p.par("kp_d", "Damper airflow loop Kp", "units/%", 0.5)
    kid = p.par("ki_d", "Damper airflow loop Ki", "units/min/%", 2)
    if reheat:
        kph = p.par("kp_h", "Heating loop Kp", "units/K", 25)
        kih = p.par("ki_h", "Heating loop Ki", "units/min/K", 2)
        vhm = p.par("vh_max", "Vheat-max", "L/s", 150)
        vhn = p.par("vh_min", "Vheat-min", "L/s", 60)
        dmx = p.par("dat_max", "Max DAT", C, 35)
        kpv = p.par("kp_v", "Reheat valve Kp", "units/K", 5)
        kiv = p.par("ki_v", "Reheat valve Ki", "units/min/K", 3)
    # loop enable
    en = "!" + f["f_un"]
    # cooling loop
    p.new_page("loops")
    kic_g = p.sw(en, kic, "0", label="Ki gated by loop enable")
    # E = FB - SP : cooling wants positive when Tz above Tclg  -> FB = Tz, SP = Tclg
    pc = p.pid(kpc, kic_g, tc, tz, label="cooling PID (E = Tz - Tclg)")
    lcm = p.lc2(pc, "0", "50", "100", "100", label="PID 50..100 -> 0..100 %")
    lcl = p.hll("100", lcm, "0", label="clamp")
    loop_c = p.out("loop_c", "Cooling loop", "%", share=f"{ns}.loop_c")
    p.sw(en, lcl, "0", out=loop_c, label="cooling loop (0 when unoccupied)")
    clg_st = p.out("clg_st", "Cooling state flag", "", "BV", share=f"{ns}.clg_st")
    p.cmp(loop_c, thr, out=clg_st, label="cooling state: loop > thr")
    if reheat:
        kih_g = p.sw(en, kih, "0", label="Ki gated")
        ph = p.pid(kph, kih_g, tz, th, label="heating PID (E = Thtg - Tz)")
        lhm = p.lc2(ph, "0", "50", "100", "100", label="PID 50..100 -> 0..100 %")
        lhl = p.hll("100", lhm, "0", label="clamp")
        loop_h = p.out("loop_h", "Heating loop", "%", share=f"{ns}.loop_h")
        p.sw(en, lhl, "0", out=loop_h, label="heating loop")
        htg_st = p.out("htg_st", "Heating state flag", "", "BV", share=f"{ns}.htg_st")
        p.cmp(loop_h, thr, out=htg_st, label="heating state: loop > thr")
    state = p.out("state", "Zone state (1 Heating, 2 Deadband, 3 Cooling)", "enum", share=f"{ns}.state")
    if reheat:
        p.sw(clg_st, "3", p.sw(htg_st, "1", "2"), out=state, label="zone state machine")
    else:
        p.sw(clg_st, "3", "2", out=state, label="zone state machine")
    # airflow setpoint (dual maximum)
    p.new_page("airflow")
    vclg = p.lc2(loop_c, vcn, "0", vcm, "100", label="cooling flow: Vcmin..Vcmax over loop 0..100")
    if reheat:
        vh_raw = p.lc2(loop_h, vhn, "50", vhm, "100", label="heating flow: Vhmin..Vhmax over loop 50..100")
        vhtg = p.hll(vhm, vh_raw, vhn, label="clamp (loop<50 -> Vhmin)")
        vocc = p.sw(clg_st, vclg, p.sw(htg_st, vhtg, vmin), label="occupied flow: clg/htg/deadband(Vmin)")
        vnomin = p.sw(clg_st, vclg, p.sw(htg_st, vhtg, "0"), label="loop flow, no minimum (WU/SB/SU)")
        vtop = p.mx(vcm, vhm, label="max flow limit")
    else:
        vocc = p.sw(clg_st, vclg, vmin, label="occupied flow: clg / deadband(Vmin)")
        vnomin = p.sw(clg_st, vclg, "0", label="loop flow, no minimum")
        vtop = p.add(vcm, "0", label="max flow limit")
    vun = p.sw(f["f_un"], "0", vnomin, label="unoccupied -> 0")
    vcd = p.sw(f["f_cd"], vcm, vun, label="cool-down -> Vcool-max")
    vsp_pre = p.sw(f["f_occ"], vocc, vcd, label="by mode")
    vsp = p.out("vsp", "Airflow setpoint", "L/s", share=f"{ns}.vsp")
    p.hll(vtop, vsp_pre, "0", out=vsp, label="Vsp clamp")
    # damper loop
    p.new_page("damper")
    den = p.mx(vtop, "1", label="normalising flow")
    vsp_p = p.mul(p.div(vsp, den), "100", label="Vsp %")
    vac_p = p.mul(p.div(va, den), "100", label="Vact %")
    dmp_en = p.cmp(vsp, "0.5", label="airflow SP > 0.5 L/s")
    kid_g = p.sw(dmp_en, kid, "0", label="Ki gated")
    pd = p.pid(kpd, kid_g, vac_p, vsp_p, label="damper PID (E = Vsp% - Vact%)")
    dm = p.hll("100", p.lc2(pd, "0", "50", "100", "100"), "0", label="damper % clamp")
    dcmd = p.out("damper", "Damper command", "%", share=f"{ns}.damper")
    p.sw(dmp_en, dm, "0", out=dcmd, label="damper cmd (0 when no flow SP)")
    if reheat:
        p.new_page("reheat")
        dsp_raw = p.lc2(loop_h, sat, "0", dmx, "50", label="DAT SP: SAT..DATmax over loop 0..50")
        dsp = p.out("dat_sp", "Discharge air temp setpoint", C, share=f"{ns}.dat_sp")
        p.hll(dmx, dsp_raw, sat, out=dsp, label="DAT SP clamp")
        kiv_g = p.sw(htg_st, kiv, "0", label="Ki gated by heating state")
        pv = p.pid(kpv, kiv_g, dat, dsp, label="valve PID (E = DATsp - DAT)")
        vm = p.hll("100", p.lc2(pv, "0", "50", "100", "100"), "0", label="valve % clamp")
        vcmd = p.out("valve", "Reheat valve command", "%", share=f"{ns}.valve")
        p.sw(htg_st, vm, "0", out=vcmd, label="valve cmd (0 unless heating state)")
    return p


def prog_vav_cooling(reg): return _vav(reg, False)
def prog_vav_reheat(reg):  return _vav(reg, True)


# ------------------------------------------------------------------------------------------------
# Zone requests (zone -> AHU / plant)
# ------------------------------------------------------------------------------------------------
def prog_zone_requests(reg, reheat):
    ns = "vr" if reheat else "vc"
    p = Prog(reg, "g36_zone_requests_" + ("reheat" if reheat else "cooling_only"),
             "G36 zone request counting (" + ("reheat" if reheat else "cooling only") + ")")
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz")
    tc = p.inp("tclg", "Zone cooling setpoint", C, share="zone.Tclg")
    fu = p.inp("f_un", "Zone unoccupied flag", "", "BV", share="zone.f_un")
    lc = p.inp("loop_c", "Cooling loop", "%", share=f"{ns}.loop_c")
    dm = p.inp("damper", "Damper command", "%", share=f"{ns}.damper")
    vsp = p.inp("vsp", "Airflow setpoint", "L/s", share=f"{ns}.vsp")
    va = p.inp("vact", "Measured airflow", "L/s", share=f"{ns}.vact")
    t_hi = p.par("t_hi", "Cooling req2: Tz above Tclg by", "K", 3)
    t_lo = p.par("t_lo", "Cooling req1: Tz above Tclg by", "K", 2)
    t_d = p.par("t_delay", "Temperature request delay", "s", 120)
    hy = p.par("t_hys", "Temperature compare hysteresis (library addition)", "K", 0.3)
    lmid = p.par("l_mid", "Loop/damper/valve request mid-band", "%", 90, note="95 on / 85 off = mid 90, band 5")
    lband = p.par("l_band", "Loop/damper/valve request half-band", "%", 5)
    l_d = p.par("l_delay", "Cooling-loop request delay", "s", 0, note="GAP: verify whether G36 applies a delay")
    r_d = p.par("r_delay", "Airflow-ratio request delay", "s", 60)
    en = "!" + fu
    # SAT requests
    p.new_page("sat_requests")
    dT = p.sub(tz, tc, label="Tz - Tclg")
    c2 = p.dom(t_d, p.cmp(dT, t_hi, "0", hy), label=">3K for 2 min")
    c1 = p.dom(t_d, p.cmp(dT, t_lo, "0", hy), label=">2K for 2 min")
    cl = p.dom(l_d, p.cmp(lc, lmid, lband, lband), label="cooling loop >95 on / <85 off")
    r = p.mx(p.mx(p.mul(c2, "2"), c1), cl, label="max(2*c2, c1, cl)")
    rs = p.out("r_sat", "Cooling SAT requests", "#", share=f"{ns}.r_sat")
    p.mul(r, en, out=rs, label="zero when unoccupied")
    # static pressure requests
    p.new_page("pressure_requests")
    dflag = p.cmp(dm, lmid, lband, lband, label="damper >95 on / <85 off")
    ratio = p.div(va, p.mx(vsp, "1"), label="Vact / Vsp")
    lt50 = p.cmp("0.5", ratio, "0", "0.02", label="ratio < 0.5")
    lt70 = p.cmp("0.7", ratio, "0", "0.02", label="ratio < 0.7")
    a3 = p.dom(r_d, p.and_(dflag, lt50), label="ratio<50% & damper>95 for 1 min")
    a2 = p.dom(r_d, p.and_(dflag, lt70), label="ratio<70% & damper>95 for 1 min")
    a1 = p.dom(r_d, dflag, label="damper>95 for 1 min")
    r = p.mx(p.mx(p.mul(a3, "3"), p.mul(a2, "2")), a1, label="max(3*a3, 2*a2, a1)")
    rp = p.out("r_p", "Static pressure requests", "#", share=f"{ns}.r_p")
    p.mul(r, en, out=rp, label="zero when unoccupied")
    if reheat:
        p.new_page("hw_requests")
        dsp = p.inp("dat_sp", "DAT setpoint", C, share=f"{ns}.dat_sp")
        dat = p.inp("dat", "Discharge air temperature", C)
        vv = p.inp("valve", "Reheat valve command", "%", share=f"{ns}.valve")
        h_hi = p.par("h_hi", "HW req3: DAT below SP by", "K", 17)
        h_lo = p.par("h_lo", "HW req2: DAT below SP by", "K", 8)
        h_d = p.par("h_delay", "HW temp request delay", "s", 300)
        dd = p.sub(dsp, dat, label="DATsp - DAT")
        h3 = p.dom(h_d, p.cmp(dd, h_hi, "0", hy), label="DAT 17K low for 5 min")
        h2 = p.dom(h_d, p.cmp(dd, h_lo, "0", hy), label="DAT 8K low for 5 min")
        h1 = p.cmp(vv, lmid, lband, lband, label="valve >95 on / <85 off")
        r = p.mx(p.mx(p.mul(h3, "3"), p.mul(h2, "2")), h1, label="max(3*h3, 2*h2, h1)")
        rh = p.out("r_hw", "Hot-water requests", "#", share=f"{ns}.r_hw")
        p.mul(r, en, out=rh, label="zero when unoccupied")
    return p


def prog_ahu_request_sum(reg, nz=8):
    p = Prog(reg, "g36_ahu_request_sum", f"G36 AHU request summation ({nz} zone slots)")
    sums = {}
    for key, nm in (("r_sat", "SAT"), ("r_p", "Static pressure"), ("r_hw", "Hot water")):
        zs = [p.inp(f"{key}_z{i}", f"Zone {i} {nm} requests", "#", default=0,
                    note="local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV") for i in range(1, nz + 1)]
        tot = p.out(f"R_{key}", f"AHU total {nm} requests", "#", share=f"ahu.R_{key}")
        p.add(*zs, out=tot, label=f"sum {nm} requests")
        sums[key] = tot
    return p


# ------------------------------------------------------------------------------------------------
# AHU static pressure reset + fan speed
# ------------------------------------------------------------------------------------------------
def prog_ahu_sp(reg):
    p = Prog(reg, "g36_ahu_static_reset", "G36 AHU supply fan static pressure reset (T&R) + fan loop")
    run = p.inp("sf_run", "Supply fan proven", "", "BV", share="ahu.sf_run")
    R = p.inp("R", "Static pressure requests", "#", share="ahu.R_r_p")
    dsp = p.inp("dsp", "Duct static pressure", "Pa", default=0)
    sp, active = trim_respond(p, "sp_", fan_on=run, R=R, out_key="sp", out_name="Duct static pressure setpoint",
                              unit="Pa", share_out="ahu.dsp_sp", sp0=120, spmin=25, spmax=250, trim=-12, res=15,
                              resmax=32, direction=1, td=600, t=120, ign=2)
    p.new_page("fan_loop")
    kp = p.par("kp", "Fan speed loop Kp", "units/Pa", 0.2)
    ki = p.par("ki", "Fan speed loop Ki", "units/min/Pa", 1.0)
    mn = p.par("min_spd", "Minimum fan speed", "%", 20)
    kig = p.sw(run, ki, "0", label="Ki gated by fan run")
    pd = p.pid(kp, kig, dsp, sp, label="fan PID (E = SPdsp - DSP)")
    sp_ = p.hll("100", p.lc2(pd, "0", "50", "100", "100"), mn, label="speed clamp mn..100")
    spd = p.out("sf_speed", "Supply fan speed command", "%", share="ahu.sf_speed")
    p.sw(run, sp_, "0", out=spd, label="speed 0 when fan off")
    return p


def prog_ahu_sat(reg):
    p = Prog(reg, "g36_ahu_sat_reset", "G36 AHU supply air temperature reset (OAT limits + T&R)")
    run = p.inp("sf_run", "Supply fan proven", "", "BV", share="ahu.sf_run")
    R = p.inp("R", "Cooling SAT requests", "#", share="ahu.R_r_sat")
    oat = p.inp("oat", "Outdoor air temperature", C, share="site.oat")
    omin = p.par("oat_min", "OATmin", C, 15.6)
    omax = p.par("oat_max", "OATmax", C, 21.1)
    smin = p.par("sat_min", "SATmin", C, 12.8)
    smax = p.par("sat_max", "SATmax (at OAT <= OATmin)", C, 18.3)
    raw = p.lc2(oat, smax, omin, smin, omax, label="SATmax vs OAT")
    hi = p.out("sat_hi", "SAT upper limit from OAT", C, share="ahu.sat_hi")
    p.hll(smax, raw, smin, out=hi, label="clamp SATmin..SATmax")
    trim_respond(p, "st_", fan_on=run, R=R, out_key="sat_sp", out_name="Supply air temperature setpoint", unit=C,
                 share_out="ahu.sat_sp", sp0=hi, spmin=smin, spmax=hi, trim=0.2, res=0.3, resmax=0.5, direction=-1,
                 td=600, t=120, ign=2)
    return p


# ------------------------------------------------------------------------------------------------
# Min OA, freeze protection, economizer + OA damper arbitration
# ------------------------------------------------------------------------------------------------
def prog_min_oa(reg):
    p = Prog(reg, "g36_min_oa", "G36 minimum outdoor air / ventilation (position or airflow)")
    run = p.inp("sf_run", "Supply fan proven", "", "BV", share="ahu.sf_run")
    spd = p.inp("sf_speed", "Supply fan speed", "%", share="ahu.sf_speed")
    oaf = p.inp("oa_flow", "Measured OA airflow", "L/s", default=0)
    vot = p.inp("vot", "System minimum OA flow setpoint Vot", "L/s", default=0,
                note="from zone ventilation calc (G36 5.x ventilation) - computed outside this program (GAP)")
    meth = p.par("method", "Method (0 = fan-speed position, 1 = OA airflow PID)", "", 0, "BV")
    slo = p.par("spd_lo", "Fan speed low point", "%", 30)
    shi = p.par("spd_hi", "Fan speed high point", "%", 100)
    plo = p.par("pos_lo", "Min OA damper pos at low speed", "%", 20)
    phi = p.par("pos_hi", "Min OA damper pos at high speed", "%", 12)
    kp = p.par("kp", "OA flow loop Kp", "units/%", 0.5)
    ki = p.par("ki", "OA flow loop Ki", "units/min/%", 2)
    pa = p.lc2(spd, plo, slo, phi, shi, label="min pos by fan speed")
    pa = p.hll(p.mx(plo, phi), pa, p.mn(plo, phi), label="clamp between pos_lo/pos_hi")
    p.new_page("airflow_method")
    vden = p.mx(vot, "1", label="Vot guard")
    meas = p.mul(p.div(oaf, vden), "100", label="OA flow % of Vot")
    kig = p.sw(p.and_(run, meth), ki, "0", label="Ki gated by fan & method")
    pb = p.pid(kp, kig, meas, "100", label="OA flow PID (E = 100 - meas%)")
    pb = p.hll("100", p.lc2(pb, "0", "50", "100", "100"), "0", label="clamp")
    mp = p.out("min_pos", "Minimum OA damper position", "%", share="ahu.min_pos")
    p.sw(meth, pb, pa, out=mp, label="select method")
    return p


def prog_freeze(reg):
    p = Prog(reg, "g36_freeze_protect", "G36 mixed-air low limit / freeze protection (simplified)")
    run = p.inp("sf_run", "Supply fan proven", "", "BV", share="ahu.sf_run")
    mat = p.inp("mat", "Mixed air temperature", C, default=15)
    fs = p.inp("freezestat", "Hardware freezestat tripped (1 = trip)", "", "BV", default=0)
    rst = p.inp("reset", "Operator reset (1 = reset)", "", "BV", default=0)
    t1 = p.par("t1", "Level 1 MAT limit", C, 4.4, note="placeholder; G36 uses staged limits (GAP)")
    t2 = p.par("t2", "Level 2 trip MAT limit", C, 2.0)
    d1 = p.par("d1", "Level 1 delay", "s", 300)
    d2 = p.par("d2", "Level 2 delay", "s", 900)
    hy = p.par("hys", "Hysteresis", "K", 1)
    l1c = p.cmp(t1, mat, "0", hy, label="MAT below T1")
    l2c = p.cmp(t2, mat, "0", hy, label="MAT below T2")
    l1 = p.out("l1", "Freeze level 1 active (block econ, open HW valve)", "", "BV", share="ahu.frz_l1")
    p.dom(d1, p.and_(run, l1c), out=l1, label="L1 after delay")
    l2 = p.dom(d2, p.and_(run, l2c), label="L2 after delay")
    trip = p.out("trip", "Freeze trip (latched: fan off, OA damper closed)", "", "BV", share="ahu.frz_trip")
    p.latch(p.or_(l2, fs), rst, out=trip, label="trip latch (reset wins)")
    hw = p.out("hw_open", "Open HW coil to 100 % request", "", "BV", share="ahu.frz_hw")
    p.or_(l1, trip, out=hw, label="HW open request")
    return p


def prog_econ(reg):
    p = Prog(reg, "g36_economizer", "G36 economizer (modulating, high-limit lockout) + OA damper arbitration")
    run = p.inp("sf_run", "Supply fan proven", "", "BV", share="ahu.sf_run")
    wu = p.inp("warmup", "AHU warm-up mode", "", "BV", default=0)
    oat = p.inp("oat", "Outdoor air temperature", C, share="site.oat")
    rat = p.inp("rat", "Return air temperature", C, default=23)
    sat = p.inp("sat", "Supply air temperature", C, share="ahu.sat", default=13)
    ssp = p.inp("sat_sp", "SAT setpoint", C, share="ahu.sat_sp")
    oah = p.inp("oa_h", "OA enthalpy (compute with PT Enthalpy block)", "kJ/kg", default=0)
    rah = p.inp("ra_h", "RA enthalpy (compute with PT Enthalpy block)", "kJ/kg", default=0)
    mpos = p.inp("min_pos", "Minimum OA damper position", "%", share="ahu.min_pos")
    l1 = p.inp("frz_l1", "Freeze level 1", "", "BV", share="ahu.frz_l1")
    trip = p.inp("frz_trip", "Freeze trip", "", "BV", share="ahu.frz_trip")
    hl = p.par("hl", "Fixed dry-bulb high limit", C, 24, note="climate-zone dependent")
    hys = p.par("hys", "Lockout hysteresis", "K", 1)
    use_d = p.par("use_diff", "Use differential dry-bulb (1/0)", "", 1, "BV")
    doff = p.par("diff_off", "Differential offset (RAT - OAT must exceed)", "K", 0)
    use_e = p.par("use_enth", "Use differential enthalpy (1/0)", "", 0, "BV")
    eoff = p.par("enth_off", "Enthalpy offset", "kJ/kg", 0)
    dly = p.par("en_delay", "Enable delay", "s", 600)
    kp = p.par("kp", "Cooling loop Kp", "units/K", 25)
    ki = p.par("ki", "Cooling loop Ki", "units/min/K", 2)
    full = p.par("full_at", "Loop % at which econ is fully open", "%", 50, note="typical sequencing; verify")
    db_ok = p.cmp(hl, oat, hys, "0", label="OAT below high limit (hyst)")
    dif = p.sub(rat, oat, label="RAT - OAT")
    d_ok = p.cmp(dif, doff, hys, "0", label="RAT-OAT above offset (hyst)")
    dh = p.sub(rah, oah, label="RAh - OAh")
    e_ok = p.cmp(dh, eoff, "0", "0", label="RAh-OAh above offset")
    d_pass = p.or_("!" + use_d, d_ok, label="diff DB passes or unused")
    e_pass = p.or_("!" + use_e, e_ok, label="enthalpy passes or unused")
    raw = p.and_(run, "!" + wu, "!" + l1, db_ok, d_pass, e_pass, label="economizer conditions")
    en = p.out("econ_en", "Economizer enabled", "", "BV", share="ahu.econ_en")
    p.dom(dly, raw, out=en, label="enable after delay, disable immediately")
    p.new_page("loop")
    kig = p.sw(run, ki, "0", label="Ki gated by fan run")
    pc = p.pid(kp, kig, ssp, sat, label="cooling PID (E = SAT - SATsp)")
    lp = p.hll("100", p.lc2(pc, "0", "50", "100", "100"), "0", label="clamp")
    lo = p.out("clg_loop", "AHU cooling demand loop", "%", share="ahu.clg_loop")
    p.sw(run, lp, "0", out=lo, label="cooling loop (0 when off)")
    p.new_page("damper")
    epos = p.lc2(lo, mpos, "0", "100", full, label="econ damper: min..100 over loop 0..full")
    epos = p.hll("100", epos, mpos, label="clamp")
    pre = p.sw(en, epos, mpos, label="econ pos if enabled else min pos")
    run_ = p.sw(run, pre, "0", label="closed when fan off")
    oa = p.out("oa_damper", "OA damper command", "%", share="ahu.oa_damper")
    p.sw(trip, "0", run_, out=oa, label="freeze trip closes OA damper (LAST)")
    ra = p.out("ra_damper", "Return damper command (complement)", "%", share="ahu.ra_damper")
    p.sub("100", oa, out=ra, label="RA = 100 - OA")
    return p


# ------------------------------------------------------------------------------------------------
# Return fan / relief
# ------------------------------------------------------------------------------------------------
def prog_return_fan(reg):
    p = Prog(reg, "g36_return_fan_relief", "G36 return fan and relief damper (airflow tracking / building pressure)")
    run = p.inp("sf_run", "Supply fan proven", "", "BV", share="ahu.sf_run")
    sf = p.inp("sf_flow", "Supply airflow", "L/s", default=0)
    rf = p.inp("rf_flow", "Return airflow", "L/s", default=0)
    bp = p.inp("bldg_dp", "Building static pressure (+ = positive)", "Pa", default=0)
    oa = p.inp("oa_damper", "OA damper command", "%", share="ahu.oa_damper")
    meth = p.par("method", "Method (0 = airflow tracking, 1 = building pressure)", "", 0, "BV")
    off = p.par("offset", "Tracking offset (supply - return)", "L/s", 500)
    des = p.par("design", "Design supply flow (normalising)", "L/s", 5000)
    mn = p.par("min_spd", "Return fan min speed", "%", 20)
    kpa = p.par("kp_a", "Tracking loop Kp", "units/%", 0.5)
    kia = p.par("ki_a", "Tracking loop Ki", "units/min/%", 2)
    bsp = p.par("bsp", "Building pressure SP", "Pa", 12)
    kpb = p.par("kp_b", "Bldg pressure loop Kp", "units/Pa", 1)
    kib = p.par("ki_b", "Bldg pressure loop Ki", "units/min/Pa", 1)
    tgt = p.mx(p.sub(sf, off), "0", label="return flow target = supply - offset")
    dn = p.mx(des, "1")
    tgt_p = p.mul(p.div(tgt, dn), "100", label="target %")
    rf_p = p.mul(p.div(rf, dn), "100", label="return flow %")
    ka = p.sw(p.and_(run, "!" + meth), kia, "0", label="Ki gated (tracking)")
    pa = p.pid(kpa, ka, rf_p, tgt_p, label="tracking PID (E = target% - return%)")
    pa = p.lc2(pa, "0", "50", "100", "100")
    kb = p.sw(p.and_(run, meth), kib, "0", label="Ki gated (bldg pressure)")
    pb = p.pid(kpb, kb, bsp, bp, label="bldg pressure PID (E = Pb - SP)")
    pb = p.lc2(pb, "0", "50", "100", "100")
    sel = p.hll("100", p.sw(meth, pb, pa), mn, label="speed mn..100")
    sp = p.out("rf_speed", "Return fan speed command", "%", share="ahu.rf_speed")
    p.sw(run, sel, "0", out=sp, label="0 when supply fan off")
    cmd = p.out("rf_cmd", "Return fan start command", "", "BV", share="ahu.rf_cmd")
    p.xfer(run, out=cmd, label="return fan runs with supply fan")
    oa_open = p.cmp(oa, "5", "0", "2", label="OA damper > 5 %")
    rd = p.out("relief", "Relief damper command", "%", share="ahu.relief")
    p.sw(p.and_(cmd, oa_open), "100", "0", out=rd, label="relief open when fan on & OA open")
    return p


# ------------------------------------------------------------------------------------------------
# Plants
# ------------------------------------------------------------------------------------------------
def prog_plant_reset(reg, kind):
    chw = kind == "chw"
    ns = kind
    p = Prog(reg, f"g36_{kind}_plant_reset", f"G36 {'CHW' if chw else 'HW'} plant reset (pump DP + supply temp), simplified")
    run = p.inp("pump_run", "Lead pump proven", "", "BV", share=f"{ns}.pump_run")
    Rdp = p.inp("R_dp", "Valve/DP requests from AHUs", "#", default=0)
    Rst = p.inp("R_st", "Supply temp requests from AHUs", "#", default=0)
    dp = p.inp("dp", "Loop differential pressure", "kPa", default=0)
    trim_respond(p, "dp_", fan_on=run, R=Rdp, out_key="dp_sp", out_name="Loop DP setpoint", unit="kPa",
                 share_out=f"{ns}.dp_sp", sp0=80, spmin=30, spmax=150, trim=-2, res=3, resmax=6, direction=1,
                 td=900, t=300, ign=2)
    p.new_page("pump_loop")
    kp = p.par("kp", "Pump speed Kp", "units/kPa", 0.5)
    ki = p.par("ki", "Pump speed Ki", "units/min/kPa", 1)
    mn = p.par("min_spd", "Pump min speed", "%", 30)
    kig = p.sw(run, ki, "0")
    pd = p.pid(kp, kig, dp, p.local["dp_sp"], label="pump PID (E = DPsp - DP)")
    sp_ = p.hll("100", p.lc2(pd, "0", "50", "100", "100"), mn)
    spd = p.out("pump_speed", "Pump speed command", "%", share=f"{ns}.pump_speed")
    p.sw(run, sp_, "0", out=spd, label="0 when pump off")
    p.new_page("temp_reset")
    if chw:
        trim_respond(p, "st_", fan_on=run, R=Rst, out_key="st_sp", out_name="CHW supply temp setpoint", unit=C,
                     share_out="chw.st_sp", sp0=6.5, spmin=5.5, spmax=9, trim=0.1, res=0.2, resmax=0.4, direction=-1,
                     td=900, t=300, ign=2)
    else:
        trim_respond(p, "st_", fan_on=run, R=Rst, out_key="st_sp", out_name="HW supply temp setpoint", unit=C,
                     share_out="hw.st_sp", sp0=82, spmin=50, spmax=82, trim=-0.5, res=1.0, resmax=2.0, direction=1,
                     td=900, t=300, ign=2)
    return p


def prog_staging(reg, kind):
    boiler = kind == "hw"
    p = Prog(reg, "g36_boiler_staging" if boiler else "g36_chiller_staging",
             "G36-style 2-stage " + ("boiler" if boiler else "chiller") + " staging (simplified)")
    en = p.inp("enable", "Plant enable (schedule/OAT lockout)", "", "BV", default=0)
    R = p.inp("R", "Plant requests", "#", default=0)
    ts = p.inp("tsup", "Plant supply temperature", C, default=20)
    sp = p.inp("tsp", "Plant supply temp setpoint", C, share=f"{kind}.st_sp", default=60)
    dev = p.par("dev", "Stage-up temperature deviation", "K", 3)
    rec = p.par("rec", "Stage-down recovery band", "K", 1)
    d_on1 = p.par("on1", "Stage 1 enable delay", "s", 300)
    d_off1 = p.par("off1", "Stage 1 disable delay", "s", 300)
    d_on2 = p.par("on2", "Stage 2 on delay", "s", 600)
    d_off2 = p.par("off2", "Stage 2 off delay", "s", 600)
    mon = p.par("min_on", "Min on time (ASC, units UNCONFIRMED: seconds assumed)", "s", 300)
    mof = p.par("min_off", "Min off time (ASC)", "s", 300)
    ign = p.par("ign", "Requests ignored", "#", 0)
    call = p.cmp(p.sub(R, ign), "0.5", label="requests > I")
    want = p.and_(en, call, label="plant wanted")
    hold = p.dob(d_off1, p.dom(d_on1, want), label="enable delay / disable delay")
    s1 = p.out("s1", "Stage 1 command", "", "BV", share=f"{kind}.s1")
    p.blk("AntiShortCycle", {"On": mon, "In": hold, "Off": mof}, out=s1, label="stage 1 min on/off")
    if boiler:
        short = p.cmp(sp, ts, dev, rec, label="Tsup below SP by dev (on) / above SP+rec (off)")
    else:
        short = p.cmp(ts, sp, dev, rec, label="Tsup above SP by dev (on) / below SP-rec (off)")
    s2req = p.dob(d_off2, p.dom(d_on2, p.and_(s1, short)), label="stage 2 on/off delays")
    s2 = p.out("s2", "Stage 2 command", "", "BV", share=f"{kind}.s2")
    p.blk("AntiShortCycle", {"On": mon, "In": s2req, "Off": mof}, out=s2, label="stage 2 min on/off")
    return p


# ------------------------------------------------------------------------------------------------
# Alarm suppression / time delay
# ------------------------------------------------------------------------------------------------
def prog_alarms(reg):
    p = Prog(reg, "g36_alarm_suppress", "G36 zone temperature alarms with delay and suppression")
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz")
    tc = p.inp("tclg", "Zone cooling setpoint", C, share="zone.Tclg")
    th = p.inp("thtg", "Zone heating setpoint", C, share="zone.Thtg")
    md = p.inp("mode", "Zone mode", "enum", share="zone.mode")
    fu = p.inp("f_un", "Zone unoccupied flag", "", "BV", share="zone.f_un")
    en = p.inp("enable", "Alarm enable (e.g. AHU running)", "", "BV", default=1)
    dev = p.par("dev", "Alarm deviation from setpoint", "K", 3)
    dly = p.par("delay", "Alarm delay", "s", 600)
    sup = p.par("sup", "Suppress time after SP/mode change", "s", 1800)
    thr = p.par("chg_thr", "Change detect threshold", "K / mode step", 0.1)
    hy = p.par("hys", "Alarm clear hysteresis", "K", 0.5)
    p.new_page("suppress")
    prevs = []
    flags = []
    for key, nm, cur in (("tclg", "Tclg", tc), ("thtg", "Thtg", th), ("mode", "mode", md)):
        prev = p._pt("scr", f"prev_{key}", f"previous {nm}", "", 0, "AV")
        d = p.sub(cur, prev, label=f"{nm} - previous")
        a = p.mx(d, p.mul(d, "-1"), label=f"|{nm} change|")
        flags.append(p.cmp(a, thr, label=f"{nm} changed"))
        prevs.append((cur, prev))
    chg = p.or_(*flags, label="any setpoint/mode change")
    sp = p.out("suppressed", "Alarms suppressed", "", "BV", share="alarm.suppressed")
    p.dob(sup, chg, out=sp, label="suppress for T after change")
    p.new_page("alarms")
    ok = p.and_(en, "!" + sp, "!" + fu, label="alarm armed")
    hi_t = p.add(tc, dev)
    hi = p.cmp(tz, hi_t, "0", hy, label="Tz > Tclg + dev")
    ah = p.out("a_high", "Zone high temperature alarm", "", "BV", share="alarm.a_high")
    p.dom(dly, p.and_(hi, ok), out=ah, label="high alarm after delay")
    lo_t = p.sub(th, dev)
    lo = p.cmp(lo_t, tz, "0", hy, label="Tz < Thtg - dev")
    al = p.out("a_low", "Zone low temperature alarm", "", "BV", share="alarm.a_low")
    p.dom(dly, p.and_(lo, ok), out=al, label="low alarm after delay")
    p.new_page("history")   # previous-value updates LAST in sequence (read-before-write is intended)
    for cur, prev in prevs:
        p.xfer(cur, out=prev, label="store previous")
    return p


ORDER = [
    ("trim_respond", prog_trim_respond_generic),
    ("opt_start", prog_opt_start),
    ("zone_sp", prog_zone_sp),
    ("vav_cooling_only", prog_vav_cooling),
    ("vav_reheat", prog_vav_reheat),
    ("zone_req_cooling", lambda r: prog_zone_requests(r, False)),
    ("zone_req_reheat", lambda r: prog_zone_requests(r, True)),
    ("ahu_request_sum", prog_ahu_request_sum),
    ("ahu_static_reset", prog_ahu_sp),
    ("ahu_sat_reset", prog_ahu_sat),
    ("min_oa", prog_min_oa),
    ("freeze", prog_freeze),
    ("economizer", prog_econ),
    ("return_fan", prog_return_fan),
    ("chw_plant", lambda r: prog_plant_reset(r, "chw")),
    ("hw_plant", lambda r: prog_plant_reset(r, "hw")),
    ("boiler_staging", lambda r: prog_staging(r, "hw")),
    ("chiller_staging", lambda r: prog_staging(r, "chw")),
    ("alarms", prog_alarms),
]


def build_all(av_base=100, bv_base=100):
    reg = Registry(av_base, bv_base)
    out = {}
    for key, fn in ORDER:
        out[key] = fn(reg)
    return reg, out
