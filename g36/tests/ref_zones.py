"""
ref_zones.py - plain-Python reference model of ASHRAE Guideline 36-2021 clauses 5.2 and 5.3 (+3.1.1, 5.1.12, 5.1.19,
5.1.20 as they apply), written directly from the printed text and independent of the block graph.
All quantities SI.  Clause numbers in the comments.
"""
import math


# ---------------------------------------------------------------------------------------------------------------
# 3.1.1 informative CO2 setpoint formula (not implemented in the controller; designer calculation)
# ---------------------------------------------------------------------------------------------------------------
def co2_setpoint_621(c_oa, ez, m, rp, ra, az_per_pz):
    """3.1.1.3: 0.9*(C_OA + 8400*Ez*m/(Rp + Ra*Az/Pz)); Rp in cfm/person, Ra in cfm/ft2, Az/Pz in ft2/person."""
    return 0.9 * (c_oa + 8400.0 * ez * m / (rp + ra * az_per_pz))


# ---------------------------------------------------------------------------------------------------------------
# 5.3.2 setpoints
# ---------------------------------------------------------------------------------------------------------------
class RefZoneSP:
    P = dict(occ_htg=21.0, occ_clg=24.0, un_htg=16.0, un_clg=32.0, sep=0.5, has_adj=1, single=0,
             lim_clg=(22.0, 27.0), lim_htg=(18.0, 22.0), exempt=0, dl_c=(0.5, 1.0, 2.0), dl_h=(0.5, 1.0, 2.0),
             win_h=4.0, win_c=49.0, has_occsens=0, os_unpop=300.0, os_pop=60.0, os_off=0.5, ovr_min=60.0)

    def __init__(self, **kw):
        self.p = dict(self.P)
        self.p.update(kw)
        self.fz_h = 0.0
        self.fz_c = 0.0
        self.unpop_t = 0.0
        self.pop_t = 0.0
        self.os_on = False
        self.ovr_left = 0.0
        self.btn_prev = False

    def step(self, dt, mode, dl=0, adj_c=0.0, adj_h=0.0, adj_s=0.0, win=0, populated=1, btn=0):
        p = self.p
        occ_sp_mode = mode in (1, 2, 3)                      # 5.3.2.3.a/b
        sch_oh, sch_oc = p["occ_htg"], p["occ_clg"]
        un_h = min(p["un_htg"], sch_oh)                      # 5.3.2.4.b
        un_c = max(p["un_clg"], sch_oc)                      # 5.3.2.4.c
        dl_on = dl > 0 and not p["exempt"]
        in_h = adj_s if p["single"] else adj_h               # 5.3.2.5.c
        in_c = adj_s if p["single"] else adj_c
        if not dl_on:                                        # 5.3.2.5.e freeze during demand limit
            self.fz_h, self.fz_c = in_h, in_c
        if p["has_adj"]:
            lo, hi = p["lim_htg"]
            occ_h = min(max(sch_oh + self.fz_h, lo), hi)     # 5.3.2.5.b.2
            lo, hi = p["lim_clg"]
            occ_c = min(max(sch_oc + self.fz_c, lo), hi)     # 5.3.2.5.b.1
        else:
            occ_h, occ_c = sch_oh, sch_oc
        h = occ_h if occ_sp_mode else un_h                   # 5.3.2.5.d: adjustment only in Occ/WU/CD
        c = occ_c if occ_sp_mode else un_c
        # occupancy sensor 5.3.2.9
        unpop = bool(p["has_occsens"]) and not populated
        occupied = (mode == 1)
        self.unpop_t = self.unpop_t + dt if (unpop and occupied) else 0.0
        self.pop_t = self.pop_t + dt if populated else 0.0
        if self.pop_t >= p["os_pop"] or not occupied:
            self.os_on = False
        elif self.unpop_t >= p["os_unpop"]:
            self.os_on = True
        os_off = p["os_off"] if self.os_on else 0.0
        # demand limit 5.3.2.6/.7 (non cumulative)
        dlc = dlh = 0.0
        if dl_on:
            k = min(3, max(1, int(round(dl)))) - 1
            dlc, dlh = p["dl_c"][k], p["dl_h"][k]
        h = h - dlh - os_off
        c = c + dlc + os_off
        if win:                                              # 5.3.2.8
            h, c = p["win_h"], p["win_c"]
        h = min(h, c - p["sep"])                             # 5.3.2.4.a (highest priority, 5.3.2.10.a)
        # local override 5.3.3
        press = bool(btn) and not self.btn_prev
        self.btn_prev = bool(btn)
        if press:
            self.ovr_left = p["ovr_min"] * 60.0
        elif self.ovr_left > 0:
            self.ovr_left = max(0.0, self.ovr_left - dt)
        return dict(thtg=h, tclg=c, occ_htg_act=occ_h, occ_clg_act=occ_c, ovr=self.ovr_left > 0)


# ---------------------------------------------------------------------------------------------------------------
# 5.3.5 zone state
# ---------------------------------------------------------------------------------------------------------------
def zone_state(heating_loop, cooling_loop):
    """1 Heating, 2 Deadband, 3 Cooling (5.3.5.1-.3)."""
    if heating_loop != 0 and cooling_loop == 0:
        return 1
    if cooling_loop != 0 and heating_loop == 0:
        return 3
    return 2


# ---------------------------------------------------------------------------------------------------------------
# 5.1.20 / 5.3.6 alarms
# ---------------------------------------------------------------------------------------------------------------
def suppression_minutes(tz_at_change, new_sp, per_k, cap):
    return min(cap, abs(tz_at_change - new_sp) * per_k)


class RefAlarm:
    """One alarm: entry delay, exit time hysteresis (5.1.12.3.a), post-exit suppression (5.1.12.5)."""

    def __init__(self, delay, exit_s=5.0, post_s=0.0):
        self.delay, self.exit_s, self.post_s = delay, exit_s, post_s
        self.t_on = 0.0
        self.t_off = 1e9
        self.active = False
        self.post_left = 0.0

    def step(self, dt, cond, suppressed):
        self.t_on = self.t_on + dt if cond else 0.0
        met = cond and self.t_on >= self.delay
        was = self.active
        if met:
            self.active, self.t_off = True, 0.0
        elif self.active:
            self.t_off += dt
            if self.t_off >= self.exit_s:
                self.active = False
        if was and not self.active:
            self.post_left = self.post_s
        elif self.post_left > 0:
            self.post_left = max(0.0, self.post_left - dt)
        return self.active and self.post_left <= 0 and not suppressed


class RefZoneAlarms:
    def __init__(self, delay=600.0, post3=86400.0, post4=604800.0):
        self.hi4, self.hi3 = RefAlarm(delay, post_s=post4), RefAlarm(delay, post_s=post3)
        self.lo4, self.lo3 = RefAlarm(delay, post_s=post4), RefAlarm(delay, post_s=post3)

    def step(self, dt, tz, tclg, thtg, mode, sup_c, sup_h, ahu_ok=1, chw_ok=1, hw_ok=1, maint=0):
        wucd = mode in (2, 3)                                # 5.3.6.1.c.2 (setup/setback/unocc NOT suppressed)
        s_hi = sup_c or wucd or maint or not ahu_ok or not chw_ok
        s_lo = sup_h or wucd or maint or not ahu_ok or not hw_ok
        return dict(hi4=self.hi4.step(dt, tz > tclg + 2.0, s_hi), hi3=self.hi3.step(dt, tz > tclg + 3.0, s_hi),
                    lo4=self.lo4.step(dt, tz < thtg - 2.0, s_lo), lo3=self.lo3.step(dt, tz < thtg - 3.0, s_lo))


# ---------------------------------------------------------------------------------------------------------------
# 5.2.1 ventilation
# ---------------------------------------------------------------------------------------------------------------
def co2_loop(co2, sp, occupied, band=200.0):
    """5.2.1.3.f.4.ii/iii: P-only, 0 % at sp-200, 100 % at sp, zero when not Occupied Mode."""
    if not occupied:
        return 0.0
    return min(100.0, max(0.0, 100.0 * (co2 - (sp - band)) / band))


def ref_vent(*, mode=1, tz=22.0, dat=13.0, win=0, has_occsens=0, populated=1, standby_ok=0, has_co2=0, co2=600.0,
             t24=0, vbz_a=20.0, vbz_p=40.0, ezc=1.0, ezh=0.8, vmin_auto=1, vmin_sched=60.0, oa100_10min=0, oa100_now=0,
             vcool_max=300.0, varea=20.0, vocc=40.0, sp621=894.0, spt24=1000.0):
    occupied = (mode == 1)
    unpop = bool(has_occsens) and not populated
    sp = spt24 if t24 else sp621
    loop = co2_loop(co2, sp, occupied) if has_co2 else 0.0
    out = dict(co2_loop=loop)
    if not t24:
        ez = ezc if dat <= tz else ezh                                   # 5.2.1.3.b
        vbza, vbzp, flag = vbz_a, vbz_p, None                            # 5.2.1.3.c normal values
        # 5.2.1.3.f, priorities high -> low
        if (not occupied) or win:                                        # f.1
            vbza, vbzp, flag = 0.0, 0.0, "zero"
        elif unpop and standby_ok:                                       # f.2
            vbza, vbzp, flag = 0.0, 0.0, "zero"
        elif unpop and not standby_ok:                                   # f.3
            vbzp, flag = 0.0, "vmin"
        elif has_co2:                                                    # f.4.iv.a
            vbzp = vbz_p * loop / 100.0
            flag = "co2"
        voz = (vbza + vbzp) / ez                                         # f
        if vmin_auto:                                                    # d
            vmin = voz if oa100_10min else (vmin_sched if oa100_now else 1.5 * voz)   # d.1 / d.3 literal Else / d.2
        else:
            vmin = vmin_sched
        if flag == "zero":
            vstar = 0.0
        elif flag == "vmin":
            vstar = vmin
        elif flag == "co2":
            top = max(vcool_max, vmin)
            vstar = vmin + (top - vmin) * loop / 100.0                   # Figure 5.2.1.3-1
        else:
            vstar = vmin                                                 # e
        out.update(ez=ez, vbza=vbza, vbzp=vbzp, voz=voz, vmin=vmin, vmin_star=vstar)
    else:
        standby_zero = unpop and standby_ok
        des = 0.0 if (win or standby_zero) else max(varea, vocc)         # 5.2.1.4.b.2
        if win or standby_zero:                                          # b.1
            ab = 0.0
        elif has_co2:
            ab = varea
        else:
            ab = des
        vmin = ab if vmin_auto else vmin_sched                           # c
        if standby_zero:                                                 # d.1
            vstar = 0.0
        elif win:                                                        # d.2
            vstar = 0.0
        elif has_co2:                                                    # d.3
            top = max(vcool_max, vmin)
            vstar = min(top, vmin + (top - vmin) * min(loop, 50.0) / 50.0)   # Figure 5.2.1.4-1
        else:
            vstar = vmin
        out.update(abs_oa_min=ab, des_oa_min=des, vmin=vmin, vmin_star=vstar)
    return out


# ---------------------------------------------------------------------------------------------------------------
# 5.2.2.1 time-averaged ventilation
# ---------------------------------------------------------------------------------------------------------------
def tav_schedule(vspt, vm, tct=900.0, op_min=90.0, rndm=0.5):
    """Return (ratio, OP, CP, first_open) in seconds, or None when not in TAV mode."""
    if not (0 < vspt < vm):
        return None
    ratio = vspt / vm
    op = max(op_min, tct * ratio)
    return ratio, op, tct - op, rndm * op


def tav_vspt_star(t, vspt, vm, **kw):
    """Vspt* t seconds after entering TAV mode with a constant Vspt."""
    s = tav_schedule(vspt, vm, **kw)
    if s is None:
        return vspt
    _, op, cp, first = s
    if t < first:
        return vm
    t -= first
    cyc = cp + op
    t = t % cyc
    return 0.0 if t < cp else vm


# ---------------------------------------------------------------------------------------------------------------
# 5.2.2.3 CO2 alarms (conditions only; timing by RefAlarm)
# ---------------------------------------------------------------------------------------------------------------
def co2_cal_condition(co2, unocc_for_s):
    return co2 < 300.0 or (unocc_for_s > 2 * 3600.0 and co2 > 600.0)


def co2_high_condition(co2, sp):
    return co2 > sp * 1.10
