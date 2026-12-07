"""
prog_zones.py - Guideline 36-2021 sections 5.2 (generic ventilation zones) and 5.3 (generic thermal zones)
for the Optergy Proton, written against g36lib (offline; emits specs only).  Conformance rewrite (v2).

Programs (one instance per zone, i.e. per VAV box; execution order = ORDER):
  g36_zone_sp     5.3.2 setpoints, adjustments, demand limit, window, occupancy sensor; 5.3.3 local override
  g36_zone_loops  5.3.4 heating / cooling loops; 5.3.5 zone state  (+5.1.2/.3/.9 loop rules)
  g36_zone_alarm  5.3.6 zone temperature alarms (two tiers) + 5.3.2.8 window alarm
                  + 5.1.20 time-based suppression flags (also exported for the request counters)
                  + 5.1.12.3/.5, 5.1.19.5 alarm exit hysteresis / post-exit suppression / hierarchical suppression
  g36_zone_vent   5.2.1 zone minimum outdoor air and minimum airflow (62.1 and Title 24 switchable), CO2 DCV,
                  5.2.2.3 CO2 alarms
  g36_zone_tav    5.2.2.1-.2 time-averaged ventilation (PWM of the airflow setpoint)

Defaults come from the standard where it gives one (cited in the comments and the matrix); designer-supplied
quantities (Vbz-A, Vbz-P, Vcool-max, Vm ...) carry labelled placeholder defaults.
Shared-point keys (share="zone.xxx") are the cross-agent contract: see interfaces/zones.md.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from g36lib import Registry, Prog  # noqa: E402
import prog_general as _PG  # noqa: E402

C = "C"
MODE_ENUM = "Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc)"


# --------------------------------------------------------------------------------------------------
# helpers (additive, local to this module)
# --------------------------------------------------------------------------------------------------
def _scr(p, key, name, unit="", kind="AV", default=0):
    return p._pt("scr", key, name, unit, default, kind)


def _post(p, src, dst):
    if not hasattr(p, "_post_list"):
        p._post_list = []
    p._post_list.append((src, dst))


def _flush_post(p):
    """Previous-value transfers go LAST in the scan (intentional one-scan lag, CONVENTIONS 5)."""
    for src, dst in getattr(p, "_post_list", []):
        p.xfer(src, out=dst, label="prev-value copy")


def _abs(p, x, **k):
    return p.mx(x, p.mul(x, "-1"), **k)             # max(x, -x)


def _within(p, lo, x, hi, **k):
    return p.blk("Within", [hi, x, lo], **k)         # High, Input, Low  (inclusive)


def _eq_zero(p, x, **k):
    return _within(p, "0", x, "0", **k)


def alarm_chain(p, tag, name, cond, entry_s, exit_s, post_s, supp, out_key, share=None, level=""):
    """5.1.12 alarm machinery shared by every alarm in this module.
    cond    : raw alarm condition (BV)         entry_s : entry delay in s (point/const; None = no delay)
    exit_s  : 5.1.12.3.a exit time hysteresis  post_s  : 5.1.12.5 post-exit suppression, s
    supp    : BV, TRUE = announcement suppressed (5.1.19 / 5.1.20 / 5.3.6.1.c)  (alarm state still tracked, 5.1.19.5)
    Returns the output BV (announced alarm)."""
    timed = cond if entry_s is None else p.dom(entry_s, cond, label=f"{tag} entry delay")
    state = p.dob(exit_s, timed, label=f"{tag} exit hysteresis (5.1.12.3.a)")
    was = _scr(p, f"{tag}_was", f"{name} previous state", "", "BV")
    _post(p, state, was)
    fall = p.and_("!" + state, was, label=f"{tag} alarm exit pulse")
    ps = _scr(p, f"{tag}_ps", f"{name} post-exit suppression active", "", "BV")
    ps_done = p.dom(post_s, p.and_(ps, "!" + fall, label=f"{tag} ps timer gate"), label=f"{tag} post-exit timer (5.1.12.5)")
    p.latch(fall, ps_done, out=ps, label=f"{tag} post-exit suppression latch")
    out = p.out(out_key, f"{name} (Level {level})" if level else name, "", "BV", share=share)
    p.and_(state, "!" + ps, "!" + supp, out=out, label=f"{name} output")
    return out


def sp_change(p, tag, sp, tz, ready, tol):
    """5.1.20.1: detect a setpoint change and sample the controlled variable at that instant.
    Returns (changed pulse BV, tz-at-change hold AV, |tz_at_change - new sp| AV)."""
    prev = _scr(p, f"{tag}_prev", f"{tag} previous setpoint", C)
    _post(p, sp, prev)
    d = p.sub(sp, prev, label=f"{tag} sp - previous")
    same = _within(p, p.mul(tol, "-1"), d, tol, label=f"{tag} sp unchanged")
    changed = p.and_("!" + same, ready, label=f"{tag} setpoint changed (pulse)")
    hold = _scr(p, f"{tag}_hold", f"{tag} zone temp at change", C)
    p.sw(changed, tz, hold, out=hold, label=f"{tag} sample zone temp at change")
    diff = _abs(p, p.sub(hold, sp), label=f"{tag} |Tz@change - new sp|")
    return changed, diff


def sp_suppress(p, tag, changed, diff, rate_min_per_k, cap_min):
    """5.1.20.1 time-based suppression: delay = rate * diff, no longer than cap; restarts on every new change."""
    dmin = p.hll(cap_min, p.mul(diff, rate_min_per_k), "0", label=f"{tag} suppression minutes")
    dsec = p.mul(dmin, "60", label=f"{tag} suppression seconds")
    sup = _scr(p, f"{tag}_sup", f"{tag} suppression active", "", "BV")
    done = p.dom(dsec, p.and_(sup, "!" + changed), label=f"{tag} suppression timer")
    p.latch(changed, done, out=sup, label=f"{tag} suppression latch")
    return sup


# --------------------------------------------------------------------------------------------------
# 5.3.2 / 5.3.3  setpoints, local adjustment, demand limit, window, occupancy sensor, local override
# --------------------------------------------------------------------------------------------------
def prog_zone_sp(reg):
    p = Prog(reg, "g36_zone_sp", "G36 5.3.2-5.3.3 zone setpoints, adjustments and local override")
    mode = p.inp("mode", MODE_ENUM, "enum", share="zone.mode", default=1,
                 note="from the zone-group mode logic (5.4.6); same value for every zone of the group")
    dl = p.inp("dl_level", "Zone group demand-limit level (0 none, 1, 2, 3)", "", share="zone.dl_level", default=0)
    adjc = p.inp("adj_clg", "Local cooling setpoint adjustment offset", "K", default=0, note="persistent software point (5.3.2.5.a)")
    adjh = p.inp("adj_htg", "Local heating setpoint adjustment offset", "K", default=0)
    adjs = p.inp("adj_sgl", "Local single-knob setpoint adjustment offset", "K", default=0)
    win = p.inp("win_open", "Window switch open (1 = open)", "", "BV", share="zone.win_open", default=0)
    pop = p.inp("populated", "Occupancy sensor populated (1 = people present)", "", "BV", share="zone.populated", default=1)
    btn = p.inp("ovr_btn", "Thermostat override button pressed", "", "BV", default=0)
    # Table 3.1.1.1, VAV row (SI values printed in the table, p.4)
    oh = p.par("occ_htg", "Occupied heating setpoint", C, 21)
    oc = p.par("occ_clg", "Occupied cooling setpoint", C, 24)
    uh = p.par("un_htg", "Unoccupied heating setpoint", C, 16, share="zone.un_htg")
    uc = p.par("un_clg", "Unoccupied cooling setpoint", C, 32, share="zone.un_clg")
    sep = p.par("sep", "Minimum heating/cooling setpoint separation (5.3.2.4.a)", "K", 0.5)
    hasadj = p.par("has_adj", "Zone has local setpoint adjustment (1 = yes, limits apply)", "", 1, "BV")
    single = p.par("single_adj", "Thermostat has a single setpoint adjustment (1 = yes)", "", 0, "BV")
    lcl = p.par("lim_clg_lo", "Occupied cooling setpoint limit low (5.3.2.5.b.1)", C, 22)
    lch = p.par("lim_clg_hi", "Occupied cooling setpoint limit high (5.3.2.5.b.1)", C, 27)
    lhl = p.par("lim_htg_lo", "Occupied heating setpoint limit low (5.3.2.5.b.2)", C, 18)
    lhh = p.par("lim_htg_hi", "Occupied heating setpoint limit high (5.3.2.5.b.2)", C, 22)
    exm = p.par("dl_exempt", "Zone exempt from demand-limit adjustment (1 = exempt)", "", 0, "BV")
    dc1 = p.par("dlc_1", "Demand limit L1 cooling setpoint increase", "K", 0.5)
    dc2 = p.par("dlc_2", "Demand limit L2 cooling setpoint increase", "K", 1)
    dc3 = p.par("dlc_3", "Demand limit L3 cooling setpoint increase", "K", 2)
    dh1 = p.par("dlh_1", "Demand limit L1 heating setpoint decrease", "K", 0.5)
    dh2 = p.par("dlh_2", "Demand limit L2 heating setpoint decrease", "K", 1)
    dh3 = p.par("dlh_3", "Demand limit L3 heating setpoint decrease", "K", 2)
    wh = p.par("win_htg", "Window open heating setpoint", C, 4)
    wc = p.par("win_clg", "Window open cooling setpoint", C, 49)
    hasocc = p.par("has_occsens", "Zone has occupancy sensor (1 = yes)", "", 0, "BV", share="zone.has_occsens")
    osu = p.par("os_unpop_s", "Occupancy sensor unpopulated time before setback", "s", 300)
    osp = p.par("os_pop_s", "Occupancy sensor populated time before restore", "s", 60)
    oso = p.par("os_offset", "Occupancy sensor setback/setup offset", "K", 0.5)
    ovt = p.par("ovr_min", "Local override duration", "min", 60)

    p.new_page("base")
    occset = _within(p, "1", mode, "3", label="occupied setpoints active (Occ/WarmUp/CoolDown) 5.3.2.3.a")
    occmode = _within(p, "1", mode, "1", label="Occupied Mode")
    un_h = p.mn(uh, oh, label="unocc htg <= occ htg (5.3.2.4.b)")
    un_c = p.mx(uc, oc, label="unocc clg >= occ clg (5.3.2.4.c)")

    p.new_page("adjust")
    hraw = p.sw(single, adjs, adjh, label="heating adj source (5.3.2.5.c)")
    craw = p.sw(single, adjs, adjc, label="cooling adj source (5.3.2.5.c)")
    dlon = p.and_(p.cmp(dl, "0.5", label="demand limit level > 0"), "!" + exm, label="demand limit in effect for this zone")
    hold_h = _scr(p, "hold_h", "Local heating adjustment (frozen at demand-limit onset)", "K")
    hold_c = _scr(p, "hold_c", "Local cooling adjustment (frozen at demand-limit onset)", "K")
    p.sw(dlon, hold_h, hraw, out=hold_h, label="freeze heating adj during demand limit (5.3.2.5.e)")
    p.sw(dlon, hold_c, craw, out=hold_c, label="freeze cooling adj during demand limit (5.3.2.5.e)")
    oha = p.hll(lhh, p.add(oh, hold_h, label="occ htg + adj"), lhl, label="limit occupied heating (5.3.2.5.b.2)")
    oca = p.hll(lch, p.add(oc, hold_c, label="occ clg + adj"), lcl, label="limit occupied cooling (5.3.2.5.b.1)")
    ohact = p.out("occ_htg_act", "Occupied heating setpoint incl. local adjustment", C, share="zone.occ_htg_act", default=21)
    ocact = p.out("occ_clg_act", "Occupied cooling setpoint incl. local adjustment", C, share="zone.occ_clg_act", default=24)
    p.sw(hasadj, oha, oh, out=ohact, label="occupied heating active")
    p.sw(hasadj, oca, oc, out=ocact, label="occupied cooling active")
    h1 = p.sw(occset, ohact, un_h, label="scheduled heating by mode (5.3.2.3)")
    c1 = p.sw(occset, ocact, un_c, label="scheduled cooling by mode (5.3.2.3)")

    p.new_page("demand_limit")
    dcl = p.sw(p.cmp(dl, "2.5"), dc3, p.sw(p.cmp(dl, "1.5"), dc2, dc1), label="cooling increase for level (5.3.2.6, not cumulative)")
    dhl = p.sw(p.cmp(dl, "2.5"), dh3, p.sw(p.cmp(dl, "1.5"), dh2, dh1), label="heating decrease for level (5.3.2.7, not cumulative)")
    dlc = p.sw(dlon, dcl, "0", label="cooling demand-limit offset")
    dlh = p.sw(dlon, dhl, "0", label="heating demand-limit offset")

    p.new_page("occupancy_sensor")
    unpop = p.and_(hasocc, "!" + pop, label="unpopulated")
    t_unp = p.dom(osu, p.and_(unpop, occmode, label="unpopulated in Occupied Mode"), label="unpopulated 5 min (5.3.2.9.a)")
    t_pop = p.dom(osp, pop, label="populated 1 min (5.3.2.9.b)")
    os_on = p.latch(t_unp, p.or_(t_pop, "!" + occmode, label="restore or leave Occupied Mode"), label="occupancy setback active")
    osoff = p.sw(os_on, oso, "0", label="occupancy offset")

    p.new_page("final")
    h2 = p.sub(p.sub(h1, dlh, label="minus demand limit"), osoff, label="minus occupancy offset (added to demand limit, 5.3.2.10.d.1)")
    c2 = p.add(c1, dlc, osoff, label="plus demand limit and occupancy offset")
    h3 = p.sw(win, wh, h2, label="window open heating setpoint (5.3.2.8)")
    tc = p.out("tclg", "Zone cooling setpoint", C, share="zone.Tclg", default=24)
    p.sw(win, wc, c2, out=tc, label="Tclg: window open cooling setpoint (5.3.2.8)")
    th = p.out("thtg", "Zone heating setpoint", C, share="zone.Thtg", default=21)
    p.mn(h3, p.sub(tc, sep, label="Tclg - separation"), out=th, label="Thtg limited to Tclg - 0.5 K (5.3.2.4.a, highest priority)")

    p.new_page("override")
    pulse = p.blk("SingleShot", [btn], label="override button pressed")
    ovr = p.out("ovr_active", "Local override active (call for Occupied Mode to zone group)", "", "BV", share="zone.ovr_active")
    done = p.dom(p.mul(ovt, "60", label="override seconds"), p.and_(ovr, "!" + pulse, label="override run gate"),
                 label="override timer 60 min (5.3.3)")
    p.latch(pulse, done, out=ovr, label="override latch")
    _flush_post(p)
    return p


# --------------------------------------------------------------------------------------------------
# 5.3.4 / 5.3.5  control loops and zone state
# --------------------------------------------------------------------------------------------------
def prog_zone_loops(reg):
    p = Prog(reg, "g36_zone_loops", "G36 5.3.4-5.3.5 zone cooling/heating loops and zone state")
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=22)
    tc = p.inp("tclg", "Zone cooling setpoint", C, share="zone.Tclg", default=24)
    th = p.inp("thtg", "Zone heating setpoint", C, share="zone.Thtg", default=21)
    kpc = p.par("kp_c", "Cooling loop Kp (PID units per K; loop % = 2x)", "units/K", 25, note="tuning placeholder; G36 gives no value")
    kic = p.par("ki_c", "Cooling loop Ki (small vs Kp, 5.3.4.4)", "units/min/K", 2, note="tuning placeholder")
    kph = p.par("kp_h", "Heating loop Kp (PID units per K; loop % = 2x)", "units/K", 25, note="tuning placeholder")
    kih = p.par("ki_h", "Heating loop Ki (small vs Kp, 5.3.4.4)", "units/min/K", 2, note="tuning placeholder")
    rate = p.par("rate", "Loop output max rate of change (5.1.9)", "%/min", 25)
    tick = p.par("tick_s", "Rate limiter update interval", "s", 5)
    off_s = p.par("off_s", "Loop disable delay at zero output (5.3.4.1)", "s", 30)

    p.new_page("tick")
    pulse = _scr(p, "pulse", "Rate limiter step pulse", "", "BV")
    gate = p.and_("!" + pulse, "1", label="tick timer gate")
    p.dom(tick, gate, out=pulse, label="tick timer -> pulse")
    step = p.div(p.mul(rate, tick, label="rate x interval"), "60", label="max step per update (%)")
    nstep = p.mul(step, "-1", label="-step")

    def loop(page, tag, name, sp, fb, above, kp, ki, key, share):
        p.new_page(page)
        out = p.out(key, name, "%", share=share)
        zero = _eq_zero(p, out, label=f"{tag} loop output is zero")
        hold = p.dom(off_s, p.and_("!" + above, zero, label=f"{tag} below setpoint and zero"),
                     label=f"{tag} zero for 30 s (5.3.4.1)")
        en = p.latch(above, hold, label=f"{tag} loop enabled (5.3.4.1)")
        kig = p.sw(en, ki, "0", label=f"{tag} Ki gated; parks integral at neutral (5.1.3)")
        pid = p.pid(kp, kig, sp, fb, label=f"{tag} PID (PI only, Kd = 0; 5.3.4.4, 5.1.8.2)")
        raw = p.hll("100", p.lc2(pid, "0", "50", "100", "100", label=f"{tag} PID 50..100 -> 0..100 %"), "0",
                    label=f"{tag} loop demand 0..100 %")
        d = p.sub(raw, out, label=f"{tag} demand - output")
        upd = p.add(out, p.hll(step, d, nstep, label=f"{tag} limited change"), label=f"{tag} rate-limited value")
        sel = p.sw(pulse, upd, out, label=f"{tag} update on tick (5.1.9)")
        p.sw(en, sel, "0", out=out, label=f"{tag} loop output (0 when disabled)")
        return out, zero

    # E = FB - SP; cooling: positive when Tz above Tclg  -> SP = Tclg, FB = Tz
    above_c = p.cmp(tz, tc, label="Tz above Tclg")
    lc, zc = loop("cooling", "clg", "Cooling loop output", tc, tz, above_c, kpc, kic, "loop_c", "zone.loop_c")
    # heating: positive when Tz below Thtg -> SP = Tz, FB = Thtg ; 'below' = Thtg above Tz
    below_h = p.cmp(th, tz, label="Tz below Thtg")
    lh, zh = loop("heating", "htg", "Heating loop output", tz, th, below_h, kph, kih, "loop_h", "zone.loop_h")

    p.new_page("state")
    st_c = p.out("st_clg", "Zone state cooling flag", "", "BV", share="zone.st_clg")
    p.and_("!" + zc, zh, out=st_c, label="Cooling: clg loop nonzero, htg loop zero (5.3.5.2)")
    st_h = p.out("st_htg", "Zone state heating flag", "", "BV", share="zone.st_htg")
    p.and_("!" + zh, zc, out=st_h, label="Heating: htg loop nonzero, clg loop zero (5.3.5.1)")
    st = p.out("state", "Zone state (1 Heating, 2 Deadband, 3 Cooling)", "enum", share="zone.state", default=2)
    p.sw(st_c, "3", p.sw(st_h, "1", "2", label="heating or deadband"), out=st, label="Deadband otherwise (5.3.5.3)")
    _flush_post(p)
    return p


# --------------------------------------------------------------------------------------------------
# 5.3.6 zone alarms (+ 5.1.20 suppression, 5.3.2.8 window alarm)
# --------------------------------------------------------------------------------------------------
def prog_zone_alarm(reg):
    p = Prog(reg, "g36_zone_alarm", "G36 5.3.6 zone temperature alarms, 5.1.20 time-based suppression")
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=22)
    tc = p.inp("tclg", "Zone cooling setpoint", C, share="zone.Tclg", default=24)
    th = p.inp("thtg", "Zone heating setpoint", C, share="zone.Thtg", default=21)
    mode = p.inp("mode", MODE_ENUM, "enum", share="zone.mode", default=1)
    win = p.inp("win_open", "Window switch open (1 = open)", "", "BV", share="zone.win_open", default=0)
    ahu_ok = p.inp("ahu_ok", "Air-side SystemOK (AHU serving this zone)", "", "BV", share="ahu.system_ok", default=1)
    chw_ok = p.inp("chw_ok", "Cooling-water SystemOK", "", "BV", share="chw.system_ok", default=1)
    hw_ok = p.inp("hw_ok", "Heating-water SystemOK", "", "BV", share="hw.system_ok", default=1)
    box_ok = p.inp("box_ok", "Terminal unit (VAV box) SystemOK (5.1.19)", "", "BV", share="zone.system_ok", default=1,
                   note="source of this room in the 5.1.19.1 hierarchy; produced by the VAV area (SystemOK of the box)")
    box_alm = p.inp("box_alarm", "VAV box in alarm (suppresses all alarms of this zone only, 5.1.19.6 example)", "", "BV",
                    share="zone.box_in_alarm", default=0, note="produced by the VAV area (in_alarm)")
    maint = p.inp("maint", "Zone terminal unit in maintenance mode (1 = yes)", "", "BV", share="zone.maint", default=0)
    dly = p.par("delay_s", "Zone temperature alarm delay (5.3.6.1)", "s", 600)
    o4 = p.par("off_l4", "Level 4 deviation from setpoint", "K", 2)
    o3 = p.par("off_l3", "Level 3 deviation from setpoint", "K", 3)
    exs = p.par("exit_s", "Alarm exit time hysteresis (5.1.12.3.a)", "s", 5)
    exp_ = p.par("exit_pct", "Analog alarm exit hysteresis, percent of deviation (5.1.12.3.b)", "%", 0)
    ps3 = p.par("post_l3_min", "Level 3 post-exit suppression (5.1.12.5.c)", "min", 1440)
    ps4 = p.par("post_l4_min", "Level 4 post-exit suppression (5.1.12.5.d)", "min", 10080)
    ra = p.par("rate_alm", "Alarm suppression after setpoint change (5.1.20.1.a)", "min/K", 18)
    ca = p.par("cap_alm", "Alarm suppression cap (5.1.20.1.a)", "min", 120)
    rr = p.par("rate_req", "Request suppression after setpoint change (5.1.20.1.b,c)", "min/K", 9)
    cr = p.par("cap_req", "Request suppression cap (5.1.20.1.b,c)", "min", 30)
    tol = p.par("chg_tol", "Setpoint change detection threshold", "K", 0.01)

    p.new_page("suppression")
    ready = p.dom("5", "1", label="startup guard: ignore power-up as a setpoint change")
    chc, dfc = sp_change(p, "clg", tc, tz, ready, tol)
    chh, dfh = sp_change(p, "htg", th, tz, ready, tol)
    sac = sp_suppress(p, "alm_clg", chc, dfc, ra, ca)
    sah = sp_suppress(p, "alm_htg", chh, dfh, ra, ca)
    src_ = sp_suppress(p, "req_clg", chc, dfc, rr, cr)
    srh = sp_suppress(p, "req_htg", chh, dfh, rr, cr)
    for key, nm, pt in (("sup_req_clg", "Cooling request suppression active (5.1.20.1.b)", src_),
                        ("sup_req_htg", "Heating request suppression active (5.1.20.1.c)", srh),
                        ("sup_alm_clg", "Cooling-setpoint alarm suppression active (5.1.20.1.a)", sac),
                        ("sup_alm_htg", "Heating-setpoint alarm suppression active (5.1.20.1.a)", sah)):
        o = p.out(key, nm, "", "BV", share=f"zone.{key}")
        p.xfer(pt, out=o, label=nm)
    wucd = _within(p, "2", mode, "3", label="Zone Group in Warm-up or Cool-down (5.3.6.1.c.2)")
    # single SystemOK chain (INTEGRATION.md D5): the cascade of 5.1.19.5/.6 is the general area's macro
    box_good = p.and_(box_ok, "!" + box_alm, label="terminal unit OK and not in alarm")
    s_all, s_hi, s_lo = _PG.hier_suppress(p, "hs_", ahu_ok=ahu_ok, box_ok=box_good, hw_ok=hw_ok, chw_ok=chw_ok)
    sac_any = p.or_(sac, sah, label="any setpoint change (cooling or heating) delays zone temperature alarms (5.3.6.1.c.1, 5.1.20.1)")
    sup_hi = p.or_(sac_any, wucd, maint, s_hi, label="suppress high-temp alarms (5.3.6.1.c, 5.1.19.5.a/c, 5.1.12.2)")
    sup_lo = p.or_(sac_any, wucd, maint, s_lo, label="suppress low-temp alarms (5.3.6.1.c, 5.1.19.5.b/c, 5.1.12.2)")
    sup_w = p.or_(maint, s_all, label="suppress window alarm (5.1.19.5.c, 5.1.12.2)")
    s3 = p.mul(ps3, "60", label="L3 post-exit s")
    s4 = p.mul(ps4, "60", label="L4 post-exit s")

    p.new_page("temperature_alarms")
    pc = "0.01"  # percent -> fraction (unit conversion)
    for tag, nm, off, post, lvl in (("hi4", "Zone high temperature alarm", o4, s4, "4"), ("hi3", "Zone high temperature alarm", o3, s3, "3")):
        thr = p.add(tc, off, label=f"{tag} threshold Tclg + dev")
        rdb = p.mul(p.mul(off, exp_), pc, label=f"{tag} exit hysteresis K")
        cond = p.cmp(tz, thr, "0", rdb, label=f"{tag} Tz above threshold")
        alarm_chain(p, tag, f"{nm} L{lvl}", cond, dly, exs, post, sup_hi, f"alm_{tag}", f"zone.alm_{tag}", lvl)
    for tag, nm, off, post, lvl in (("lo4", "Zone low temperature alarm", o4, s4, "4"), ("lo3", "Zone low temperature alarm", o3, s3, "3")):
        thr = p.sub(th, off, label=f"{tag} threshold Thtg - dev")
        rdb = p.mul(p.mul(off, exp_), pc, label=f"{tag} exit hysteresis K")
        cond = p.cmp(thr, tz, "0", rdb, label=f"{tag} Tz below threshold")
        alarm_chain(p, tag, f"{nm} L{lvl}", cond, dly, exs, post, sup_lo, f"alm_{tag}", f"zone.alm_{tag}", lvl)

    p.new_page("window_alarm")
    wcond = p.and_(win, "!" + _within(p, "1", mode, "1", label="Occupied Mode"), label="window open outside Occupied Mode (5.3.2.8)")
    alarm_chain(p, "win", "Window open outside occupied mode", wcond, None, exs, s4, sup_w, "alm_win", "zone.alm_win", "4")
    _flush_post(p)
    return p


# --------------------------------------------------------------------------------------------------
# 5.2.1 zone minimum outdoor air and minimum airflow; 5.2.2.3 CO2 alarms
# --------------------------------------------------------------------------------------------------
def prog_zone_vent(reg):
    p = Prog(reg, "g36_zone_vent", "G36 5.2.1 zone minimum outdoor air / Vmin*, CO2 DCV, CO2 alarms")
    mode = p.inp("mode", MODE_ENUM, "enum", share="zone.mode", default=1)
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=22)
    dat = p.inp("dat", "Terminal unit discharge air temperature (cooling-only box: AHU supply air temp)", C, share="zone.dat", default=13)
    win = p.inp("win_open", "Window switch open (1 = open)", "", "BV", share="zone.win_open", default=0)
    pop = p.inp("populated", "Occupancy sensor populated (1 = people present)", "", "BV", share="zone.populated", default=1)
    co2 = p.inp("co2", "Zone CO2", "ppm", share="zone.co2", default=600)
    oa100 = p.inp("oa100", "AHU supplying 100 % outdoor air now (OA damper fully open, RA damper fully closed)", "", "BV",
                  share="ahu.oa100", default=0)
    vcm = p.inp("vcool_max", "Zone maximum cooling airflow Vcool-max", "L/s", share="zone.vcool_max", default=300,
                note="terminal-unit design value, owned by the VAV program")
    ahu_ok = p.inp("ahu_ok", "Air-side SystemOK (AHU serving this zone)", "", "BV", share="ahu.system_ok", default=1)
    maint = p.inp("maint", "Zone terminal unit in maintenance mode (1 = yes)", "", "BV", share="zone.maint", default=0)
    box_ok = p.inp("box_ok", "Terminal unit (VAV box) SystemOK (5.1.19)", "", "BV", share="zone.system_ok", default=1,
                   note="source of this room in the 5.1.19.1 hierarchy; produced by the VAV area (SystemOK of the box)")
    box_alm = p.inp("box_alarm", "VAV box in alarm (suppresses all alarms of this zone only, 5.1.19.6 example)", "", "BV",
                    share="zone.box_in_alarm", default=0, note="produced by the VAV area (in_alarm)")
    t24 = p.par("vent_t24", "Ventilation logic (0 = ASHRAE 62.1 5.2.1.3, 1 = Title 24 5.2.1.4)", "", 0, "BV")
    vba = p.par("vbz_a", "Vbz-A area component (Az x Ra)", "L/s", 20, note="DESIGNER VALUE - placeholder", share="zone.vbza_nom")
    vbp = p.par("vbz_p", "Vbz-P population component (Pz x Rp)", "L/s", 40, note="DESIGNER VALUE - placeholder")
    ezc = p.par("ezc", "Zone air distribution effectiveness EzC (cooling)", "", 1.0)
    ezh = p.par("ezh", "Zone air distribution effectiveness EzH (heating)", "", 0.8)
    sbo = p.par("standby_ok", "Occupied-standby permitted for this zone (1 = yes)", "", 0, "BV")
    hasocc = p.par("has_occsens", "Zone has occupancy sensor (1 = yes)", "", 0, "BV", share="zone.has_occsens")
    hasco2 = p.par("has_co2", "Zone has CO2 sensor (1 = yes)", "", 0, "BV")
    vauto = p.par("vmin_auto", "Vmin = AUTO (1) or scheduled value (0)", "", 1, "BV")
    vsch = p.par("vmin_sched", "Scheduled Vmin (used when not AUTO)", "L/s", 60, note="DESIGNER VALUE - placeholder")
    vmult = p.par("auto_mult", "AUTO Vmin multiplier when AHU not on 100 % OA (5.2.1.3.d.2)", "", 1.5)
    t100 = p.par("oa100_s", "AHU on 100 % OA time before Vmin = Voz (5.2.1.3.d.1)", "s", 600)
    varea = p.par("varea_min", "Varea-min (Title 24 area-based minimum OA)", "L/s", 20, note="DESIGNER VALUE - placeholder", share="zone.varea_min")
    vocc = p.par("vocc_min", "Vocc-min (Title 24 occupant-based minimum OA)", "L/s", 40, note="DESIGNER VALUE - placeholder")
    csp1 = p.par("co2_sp_621", "CO2 setpoint, Standard 62.1 (Informative Table 3.1.1.3, e.g. office space 894)", "ppm", 894)
    csp2 = p.par("co2_sp_t24", "CO2 setpoint, Title 24 (3.1.1.3: 600 ppm above 400 ambient)", "ppm", 1000)
    cband = p.par("co2_band", "CO2 loop proportional band (0 % at setpoint minus this)", "ppm", 200)
    clow = p.par("co2_low", "CO2 sensor low-limit alarm (5.2.2.3.a)", "ppm", 300)
    chi = p.par("co2_unocc_hi", "CO2 high alarm when unoccupied (5.2.2.3.a)", "ppm", 600)
    cuh = p.par("co2_unocc_min", "Unoccupied time before that alarm (5.2.2.3.a)", "min", 120)
    cpc = p.par("co2_hi_pct", "CO2 high alarm margin over setpoint (5.2.2.3.b)", "%", 10)
    cdm = p.par("co2_hi_min", "CO2 high alarm delay (5.2.2.3.b)", "min", 10)
    exs = p.par("exit_s", "Alarm exit time hysteresis (5.1.12.3.a)", "s", 5)
    ps3 = p.par("post_l3_min", "Level 3 post-exit suppression (5.1.12.5.c)", "min", 1440)

    p.new_page("conditions")
    occ = _within(p, "1", mode, "1", label="Occupied Mode")
    unpop = p.and_(hasocc, "!" + pop, label="occupancy sensor present and unpopulated")
    z12 = p.or_("!" + occ, win, label="5.2.1.3.f.1 not Occupied Mode or window open")
    z2 = p.and_(unpop, sbo, label="5.2.1.3.f.2 unpopulated and standby permitted")
    zero_all = p.or_(z12, z2, label="Vbz-P*=Vbz-A*=Vmin*=0")
    z3 = p.and_(unpop, "!" + sbo, label="5.2.1.3.f.3 unpopulated, standby not permitted")

    p.new_page("co2_loop")
    csp = p.sw(t24, csp2, csp1, label="CO2 setpoint by option")
    lo = p.sub(csp, cband, label="setpoint - band")
    graw = p.hll("100", p.lc2(co2, "0", lo, "100", csp, label="P-only reset 0 % at SP-200, 100 % at SP (5.2.1.3.f.4.ii)"), "0",
                 label="CO2 loop 0..100 %")
    loop = p.out("co2_loop", "Zone CO2 control loop output", "%", share="zone.co2_loop")
    p.mul(p.mul(graw, occ, label="0 when not Occupied Mode (5.2.1.3.f.4.iii)"), hasco2, out=loop, label="CO2 loop")

    p.new_page("ashrae_62_1")
    vbza = p.out("vbza_star", "Vbz-A* adjusted area component", "L/s", share="zone.vbza_star", default=0)
    vbzp = p.out("vbzp_star", "Vbz-P* adjusted population component", "L/s", share="zone.vbzp_star", default=0)
    pnorm = p.sw(hasco2, p.mul(vbp, p.div(loop, "100"), label="Vbz-P x loop"), vbp, label="Vbz-P* CO2 reset (5.2.1.3.f.4.iv.a)")
    p.sw(zero_all, "0", p.sw(z3, "0", pnorm, label="f.3 else f.4/normal"), out=vbzp, label="Vbz-P*")
    p.sw(zero_all, "0", vba, out=vbza, label="Vbz-A*")
    ez_le = _within(p, "-9999", p.sub(dat, tz, label="DAT - Tz"), "0", label="DAT <= zone temperature")
    ez = p.out("ez", "Zone air distribution effectiveness Ez", "", share="zone.ez", default=1)
    p.sw(ez_le, ezc, ezh, out=ez, label="Ez (5.2.1.3.b)")
    voz = p.out("voz", "Zone outdoor airflow Voz", "L/s", share="zone.voz", default=0)
    p.div(p.add(vbza, vbzp, label="Vbz-A* + Vbz-P*"), p.mx(ez, "0.01", label="Ez guard"), out=voz, label="Voz = (Vbz-A*+Vbz-P*)/Ez (5.2.1.3.f)")
    o100 = p.dom(t100, oa100, label="AHU on 100 % OA for 10 min (5.2.1.3.d.1)")
    vauto_v = p.sw(o100, voz, p.sw(oa100, vsch, p.mul(voz, vmult, label="1.5 x Voz"), label="d.2 not on 100 % OA, else d.3 scheduled Vmin"),
                   label="AUTO Vmin (5.2.1.3.d.1/.2/.3)")
    vmin62 = p.sw(vauto, vauto_v, vsch, label="Vmin (5.2.1.3.d)")
    vtop = p.mx(vcm, vmin62, label="CO2 reset upper end (>= Vmin)")
    vco2 = p.lc2(loop, vmin62, "0", vtop, "100", label="Vmin* CO2 reset Vmin..Vcool-max (5.2.1.3.f.4.iv.a)")
    v62 = p.sw(zero_all, "0", p.sw(z3, vmin62, p.sw(hasco2, vco2, vmin62)), label="Vmin* 62.1")

    p.new_page("title_24")
    zdes = p.sw(win, "0", p.sw(z2, "0", p.mx(varea, vocc, label="max(Varea-min, Vocc-min)")), label="Zone-Des-OA-min (5.2.1.4.b.2)")
    zabs = p.sw(win, "0", p.sw(z2, "0", p.sw(hasco2, varea, zdes)), label="Zone-Abs-OA-min (5.2.1.4.b.1)")
    zdo = p.out("des_oa_min", "Zone-Des-OA-min", "L/s", share="zone.des_oa_min", default=0)
    p.xfer(zdes, out=zdo, label="Zone-Des-OA-min out")
    zao = p.out("abs_oa_min", "Zone-Abs-OA-min", "L/s", share="zone.abs_oa_min", default=0)
    p.xfer(zabs, out=zao, label="Zone-Abs-OA-min out")
    vmin24 = p.sw(vauto, zao, vsch, label="Vmin (5.2.1.4.c)")
    vtop24 = p.mx(vcm, vmin24, label="CO2 reset upper end")
    v24c = p.hll(vtop24, p.lc2(loop, vmin24, "0", vtop24, "50", label="Vmin* CO2 reset Vmin..Vcool-max over 0..50 % (5.2.1.4.d.3.iv.a)"),
                 vmin24, label="Vmin* limited")
    v24 = p.sw(z2, "0", p.sw(win, "0", p.sw(hasco2, v24c, vmin24)), label="Vmin* Title 24 (5.2.1.4.d)")
    # standby only when occ sensor present AND unpopulated: z2 already includes that
    vm = p.out("vmin", "Vmin (AUTO or scheduled)", "L/s", share="zone.vmin", default=0)
    p.sw(t24, vmin24, vmin62, out=vm, label="Vmin by option")
    vs = p.out("vmin_star", "Occupied minimum airflow setpoint Vmin*", "L/s", share="zone.vmin_star", default=0)
    p.sw(t24, v24, v62, out=vs, label="Vmin* by option")

    p.new_page("co2_alarms")
    s3 = p.mul(ps3, "60", label="L3 post-exit s")
    box_good = p.and_(box_ok, "!" + box_alm, label="terminal unit OK and not in alarm")
    s_all, _s_hi, _s_lo = _PG.hier_suppress(p, "hs_", ahu_ok=ahu_ok, box_ok=box_good)
    sup = p.or_(maint, s_all, label="suppress (5.1.12.2, 5.1.19.5.c, 5.1.19.6: AHU/box SystemOK false or box in alarm)")
    unocc = _within(p, "6", mode, "6", label="Unoccupied Mode")
    unh = p.dom(p.mul(cuh, "60", label="unocc s"), unocc, label="Unoccupied > 2 h (5.2.2.3.a)")
    c_a = p.and_(hasco2, p.or_(p.cmp(clow, co2, label="CO2 < 300 ppm"), p.and_(unh, p.cmp(co2, chi, label="CO2 > 600 ppm")), label="5.2.2.3.a condition"),
                 label="CO2 calibration condition")
    alarm_chain(p, "cal", "CO2 sensor may be out of calibration", c_a, None, exs, s3, sup, "alm_co2_cal", "zone.alm_co2_cal", "3")
    thr = p.mul(csp, p.add("1", p.div(cpc, "100"), label="1 + margin"), label="setpoint + 10 %")
    c_b = p.and_(hasco2, p.cmp(co2, thr, label="CO2 above setpoint + 10 %"), label="CO2 high condition")
    alarm_chain(p, "hi", "CO2 above setpoint plus 10 percent", c_b, p.mul(cdm, "60", label="delay s"), exs, s3, sup, "alm_co2_hi", "zone.alm_co2_hi", "3")
    _flush_post(p)
    return p


# --------------------------------------------------------------------------------------------------
# 5.2.2.1-.2 time-averaged ventilation
# --------------------------------------------------------------------------------------------------
def prog_zone_tav(reg):
    p = Prog(reg, "g36_zone_tav", "G36 5.2.2 time-averaged ventilation (PWM of airflow setpoint)")
    vspt = p.inp("vspt", "Active airflow setpoint Vspt (from the VAV program)", "L/s", share="zone.vspt", default=0)
    dcmd = p.inp("damper", "Damper command (from the VAV program)", "%", share="zone.damper", default=0)
    vm = p.par("vm", "Lowest possible airflow setpoint allowed by the controls Vm", "L/s", 20, note="DESIGNER VALUE - placeholder (box minimum controllable flow)")
    tct = p.par("tct_min", "Total cycle time TCT (5.2.2.1.b)", "min", 15)
    opm = p.par("op_min", "Minimum open period (5.2.2.1.d)", "min", 1.5)
    rndm = p.par("rndm", "RNDM initial open fraction 0..1 (fixed per terminal unit, 5.2.2.1.h)", "", 0.5)
    en = p.par("tav_enable", "Time-averaged ventilation enabled (1 = yes)", "", 1, "BV")
    p.new_page("tav")
    gt0 = p.and_("!" + _within(p, "-9999", vspt, "0", label="Vspt <= 0"), "1", label="Vspt nonzero (exact, no comparator hold)")
    ltm = p.and_("!" + _within(p, vm, vspt, "9999", label="Vspt >= Vm"), "1", label="Vspt < Vm (exact)")
    tav = p.out("tav_active", "TAV mode active (Vspt nonzero and below Vm)", "", "BV", share="zone.tav_active")
    p.and_(gt0, ltm, en, out=tav, label="TAV mode (5.2.2.1)")
    ratio = p.div(vspt, p.mx(vm, "0.001", label="Vm guard"), label="TAVratio = Vspt/Vm (5.2.2.1.a)")
    tct_s = p.mul(tct, "60", label="TCT s")
    op = p.mx(p.mul(opm, "60", label="min open s"), p.mul(tct_s, ratio, label="TCT x ratio"), label="OP = max(1.5 min, TCT x ratio) (5.2.2.1.c-e)")
    cp = p.mx(p.sub(tct_s, op, label="TCT - OP"), "0", label="CP = TCT - OP (5.2.2.1.f)")
    first = _scr(p, "first", "First open period after entering TAV", "", "BV")
    openph = _scr(p, "open", "TAV open period active", "", "BV")
    open_len = p.sw(first, p.mul(rndm, op, label="RNDM x OP"), op, label="open length (5.2.2.1.h)")
    od = p.dom(open_len, p.and_(tav, openph, label="open timer gate"), label="open period timer")
    cd = p.dom(cp, p.and_(tav, "!" + openph, label="closed timer gate"), label="closed period timer")
    enter = p.blk("SingleShot", [tav], label="entering TAV mode")
    p.latch(enter, od, out=first, label="first-cycle flag")
    p.latch(p.or_(enter, cd, label="start open period"), p.or_(od, "!" + tav, label="end open or leave TAV"), out=openph,
            label="open/closed alternation (5.2.2.1.g)")
    vst = p.out("vspt_star", "TAV airflow setpoint Vspt* (use instead of Vspt)", "L/s", share="zone.vspt_star")
    p.sw(tav, p.sw(openph, vm, "0", label="Vm in open, 0 in closed"), vspt, out=vst, label="Vspt overridden in TAV mode (5.2.2.2)")
    closed = p.out("tav_closed", "TAV closed period (disable damper loop, output 0)", "", "BV", share="zone.tav_closed")
    p.and_(tav, "!" + openph, out=closed, label="closed period (5.2.2.1.f)")
    last = p.out("tav_last_pos", "Damper position held from the previous open period", "%", share="zone.tav_last_pos")
    # The position is tracked only from the SECOND scan of an open period: in the first scan the damper still carries the
    # closed-period command (0), and overwriting the held value there would lose it whatever the scan order of the VAV and
    # TAV programs is (found by the system co-simulation, tests/test_system.py; INTEGRATION.md D6).
    prev_open = _scr(p, "open_prev", "TAV open period active in the previous scan", "", "BV")
    _post(p, openph, prev_open)
    p.sw(p.and_(tav, openph, prev_open, label="open period in TAV, not its first scan"), dcmd, last, out=last,
         label="track damper in open period, hold in closed and in the first open scan (5.2.2.1.f)")
    _flush_post(p)
    return p


ORDER = [("sp", prog_zone_sp), ("loops", prog_zone_loops), ("alarm", prog_zone_alarm), ("vent", prog_zone_vent), ("tav", prog_zone_tav)]


def build_all(av_base=100, bv_base=100):
    reg = Registry(av_base, bv_base)
    progs = {}
    for k, fn in ORDER:
        progs[k] = fn(reg)
    return reg, progs


if __name__ == "__main__":
    reg, progs = build_all()
    out = os.path.join(os.path.dirname(HERE), "importable", "zones")
    for k, p in progs.items():
        errs, warns = p.build_zip(out)
        nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
        print(f"{p.name:18s} blocks {nb:3d} errors {len(errs)} warnings {len(warns)}")
        for w in warns:
            print("   warn:", w)
