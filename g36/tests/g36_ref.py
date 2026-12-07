"""
g36_ref - independent plain-Python reference models of each G36 sequence in this library.
These restate the intended MATH (not the block graph) so tests can compare the generated block programs
(run through tools/ddcsim.py) against them. Defaults mirror the parameter defaults in tools/programs.py.
G36 intent items that the library could not confirm are flagged UNVERIFIED in the spec docs.
"""


def clamp(x, lo, hi):
    return hi if hi < lo else max(lo, min(hi, x))


def interp(x, x1, y1, x2, y2):
    return y1 + (x - x1) * (y2 - y1) / (x2 - x1)


# ---- Trim & Respond ---------------------------------------------------------------------------
class TrimRespond:
    """G36 T&R: every T seconds (after Td with the device on) SP += trim if R<=I else
    dir*min((R-I)*res, resmax); SP limited to [spmin, spmax]; device off -> SP0."""

    def __init__(self, sp0, spmin, spmax, trim, res, resmax, direction, td, t, ign=2):
        self.__dict__.update(locals())
        self.sp = sp0

    def delta(self, R):
        if R - self.ign > 0.5:
            return self.direction * min((R - self.ign) * self.res, self.resmax)
        return self.trim

    def step_event(self, R):
        self.sp = clamp(self.sp + self.delta(R), self.spmin, self.spmax)
        return self.sp

    def reset(self):
        self.sp = self.sp0


# ---- Zone modes and setpoints ------------------------------------------------------------------
def zone_mode(occ, wu_req, cd_req, tz, un_htg=15.6, un_clg=29.4, sb_prev=0, su_prev=0, hyst=0.5):
    """Precedence Occupied > Warm-up > Cool-down > Setback > Setup > Unoccupied. Returns (mode, flags)."""
    wu = wu_req and not occ
    cd = cd_req and not occ and not wu
    sb_raw = (tz < un_htg) or (sb_prev and not (tz > un_htg + hyst))
    su_raw = (tz > un_clg) or (su_prev and not (tz < un_clg - hyst))
    sb = sb_raw and not (occ or wu or cd)
    su = su_raw and not (occ or wu or cd or sb)
    un = not (occ or wu or cd or sb or su)
    mode = 1 if occ else 2 if wu else 3 if cd else 4 if sb else 5 if su else 6
    return mode, dict(occ=bool(occ), wu=bool(wu), cd=bool(cd), sb=bool(sb), su=bool(su), un=bool(un))


def zone_setpoints(flags, adj=0.0, oc=23.9, oh=21.1, uc=29.4, uh=15.6, adj_max=1.5, db_min=0.5):
    a = clamp(adj, -adj_max, adj_max) if flags["occ"] else 0.0
    htg = (oh if (flags["occ"] or flags["wu"]) else uh) + a
    clg = (oc if (flags["occ"] or flags["cd"]) else uc) + a
    return htg, max(clg, htg + db_min)


# ---- VAV ---------------------------------------------------------------------------------------
def vav_state(loop_c, loop_h, thr=0.5):
    if loop_c > thr:
        return 3
    if loop_h > thr:
        return 1
    return 2


def vav_airflow_sp(flags, loop_c, loop_h, reheat=True, vc_max=300, vc_min=60, vh_max=150, vh_min=60, vmin=60, thr=0.5):
    """Dual-maximum airflow setpoint as implemented in the library (see spec for UNVERIFIED mode flows)."""
    clg, htg = loop_c > thr, (reheat and loop_h > thr)
    vclg = interp(loop_c, 0, vc_min, 100, vc_max)
    vhtg = clamp(interp(loop_h, 50, vh_min, 100, vh_max), vh_min, vh_max) if reheat else 0
    vtop = max(vc_max, vh_max) if reheat else vc_max
    occ_flow = vclg if clg else (vhtg if htg else vmin)
    loop_only = vclg if clg else (vhtg if htg else 0)
    if flags["occ"]:
        v = occ_flow
    elif flags["cd"]:
        v = vc_max
    elif flags["un"]:
        v = 0
    else:
        v = loop_only
    return clamp(v, 0, vtop)


def dat_setpoint(loop_h, sat, dat_max=35):
    return clamp(interp(loop_h, 0, sat, 50, dat_max), sat, dat_max)


# ---- Requests ----------------------------------------------------------------------------------
def zone_sat_requests(dT, loop_c, loop_on, unocc=False):
    """Steady-state requests (after delays): 2 if dT>3, 1 if dT>2, 1 if loop active (95 on/85 off)."""
    if unocc:
        return 0
    return max(2 if dT > 3 else 0, 1 if dT > 2 else 0, 1 if loop_on else 0)


def zone_pressure_requests(ratio, damper_hi):
    return max(3 if (damper_hi and ratio < 0.5) else 0, 2 if (damper_hi and ratio < 0.7) else 0, 1 if damper_hi else 0)


def zone_hw_requests(dd, valve_hi):
    return max(3 if dd > 17 else 0, 2 if dd > 8 else 0, 1 if valve_hi else 0)


# ---- AHU ---------------------------------------------------------------------------------------
def sat_limit(oat, omin=15.6, omax=21.1, smin=12.8, smax=18.3):
    return clamp(interp(oat, omin, smax, omax, smin), smin, smax)


def econ_enabled(oat, rat, run=True, warmup=False, frz_l1=False, hl=24, hys=1, use_diff=True, diff_off=0,
                 use_enth=False, oa_h=0, ra_h=0, enth_off=0, prev=False):
    """Static decision incl. hysteresis memory 'prev' for the dry-bulb lockout (delay not modelled)."""
    db_ok = (oat < hl - hys) or (prev and not (oat > hl))
    d_ok = (not use_diff) or ((rat - oat) > diff_off + hys) or (prev and not ((rat - oat) < diff_off))
    e_ok = (not use_enth) or ((ra_h - oa_h) > enth_off)
    return bool(run and not warmup and not frz_l1 and db_ok and d_ok and e_ok)


def econ_damper(loop, min_pos, enabled, run=True, trip=False, full_at=50):
    pos = clamp(interp(loop, 0, min_pos, full_at, 100), min_pos, 100) if enabled else min_pos
    pos = pos if run else 0
    return 0 if trip else pos


def min_oa_by_speed(spd, spd_lo=30, spd_hi=100, pos_lo=20, pos_hi=12):
    return clamp(interp(spd, spd_lo, pos_lo, spd_hi, pos_hi), min(pos_lo, pos_hi), max(pos_lo, pos_hi))


def freeze_level(mat, secs_below_t1, secs_below_t2, t1=4.4, t2=2.0, d1=300, d2=900, freezestat=False):
    l1 = mat < t1 and secs_below_t1 >= d1
    l2 = mat < t2 and secs_below_t2 >= d2
    return l1, (l2 or freezestat)


def return_fan_target(sf_flow, offset=500):
    return max(0, sf_flow - offset)


# ---- Optimal start ----------------------------------------------------------------------------
def warmup_lead_min(tz, oat, occ_htg=21.1, max_wu=180, rw_cold=2.0, ow_cold=-20, rw_mild=5.0, ow_mild=10, rmin=0.5):
    rate = max(interp(oat, ow_cold, rw_cold, ow_mild, rw_mild), rmin)
    return clamp((occ_htg - tz) / rate * 60, 0, max_wu)


def cooldown_lead_min(tz, oat, occ_clg=23.9, max_cd=180, rc_hot=2.0, oc_hot=35, rc_mild=4.0, oc_mild=20, rmin=0.5):
    rate = max(interp(oat, oc_mild, rc_mild, oc_hot, rc_hot), rmin)
    return clamp((tz - occ_clg) / rate * 60, 0, max_cd)
