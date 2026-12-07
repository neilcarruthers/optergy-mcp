"""
prog_general.py - ASHRAE Guideline 36-2021 section 5.1 (General) and 5.4 (Zone Groups), written FROM the standard.

Offline only. Built on g36lib (not modified) and the plugin generator's block catalogue only.
Everything here is either
  * a MACRO  (function taking a Prog and adding blocks; other areas import and call it), or
  * a PROGRAM builder (prog_*), collected by build_general(reg).

Clause numbers in comments are Guideline 36-2021 clause numbers; printed page numbers are in the specs.

Idioms (see ../CONVENTIONS.md): every block output is bound to a scratch AV/BV; exact comparisons are made with
the Within block (documented as inclusive: Low <= Input <= High) because the Comparator holds its state at equality;
x <= y  = Within(High=y, Input=x, Low=-BIG); x >= y = Within(High=BIG, Input=x, Low=y); strict tests are the negation.
The +-9999 / BIG constants are neutral clamp limits (not tunable setpoints, clause 5.1.10 exception for conversion
factors/physical constants is claimed for them).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from g36lib import Registry, Prog          # noqa: E402

BIG = "10000000"
NBIG = "-10000000"
C = "C"


# ===================================================================================================
# small helpers
# ===================================================================================================
def _isref(v):
    return isinstance(v, str) and v[:3] in ("AV-", "BV-", "AI-", "BI-", "AO-", "BO-") or \
        (isinstance(v, str) and v[:4] in ("!AV-", "!BV-"))


def P(p, key, name, unit, v, kind="AV", share=None, note=""):
    """Parameter point, or pass-through when v is already a point reference."""
    if _isref(v):
        return v
    return p.par(key, name, unit, v, kind=kind, share=share, note=note)


def le(p, x, y, label=None):
    """BV: x <= y (exact)."""
    return p.blk("Within", [y, x, NBIG], label=label or "x <= y")


def ge(p, x, y, label=None):
    """BV: x >= y (exact)."""
    return p.blk("Within", [BIG, x, y], label=label or "x >= y")


def _not(p, w, label=None):
    return p.blk("TransferData", ["!" + w], kind="BV", label=label or "NOT")


def gt(p, x, y, label=None):
    """BV: x > y (exact)."""
    return _not(p, le(p, x, y), label=label or "x > y")


def lt(p, x, y, label=None):
    """BV: x < y (exact)."""
    return _not(p, ge(p, x, y), label=label or "x < y")


def eq_int(p, x, k, label=None):
    """BV: x == k for an integer-valued x."""
    return p.blk("Within", [str(k), x, str(k)], label=label or f"x == {k}")


def rising(p, x, label=None):
    return p.blk("SingleShot", [x], label=label or "rising edge")


def sum_(p, xs, label=None):
    """Addition over any number of inputs (generator allows 2..16 per block; chunked)."""
    xs = list(xs)
    if len(xs) == 1:
        return xs[0]
    while len(xs) > 16:
        head, xs = xs[:16], xs[16:]
        xs.insert(0, p.add(*head, label=label))
    return p.add(*xs, label=label)


def any_(p, xs, label=None):
    xs = list(xs)
    if len(xs) == 1:
        return xs[0]
    while len(xs) > 16:
        head, xs = xs[:16], xs[16:]
        xs.insert(0, p.or_(*head, label=label))
    return p.or_(*xs, label=label)


def all_(p, xs, label=None):
    xs = list(xs)
    if len(xs) == 1:
        return xs[0]
    while len(xs) > 16:
        head, xs = xs[:16], xs[16:]
        xs.insert(0, p.and_(*head, label=label))
    return p.and_(*xs, label=label)


def max_chain(p, xs, label="max"):
    cur = xs[0]
    for x in xs[1:]:
        cur = p.blk("HighLowLimiter", ["9999", cur, x], label=label)       # max(cur, x) with x a point
    return cur


def min_chain(p, xs, label="min"):
    cur = xs[0]
    for x in xs[1:]:
        cur = p.blk("HighLowLimiter", [x, cur, "-9999"], label=label)      # min(cur, x)
    return cur


def abs_(p, x, label="abs"):
    neg = p.mul(x, "-1", label="-x")
    return p.blk("HighLowLimiter", ["9999", x, neg], label=label)


def self_hold(p, key, name, unit="", kind="AV", default=0):
    """Scratch point whose own previous value is read back (one-scan-lag self feedback, documented intent)."""
    return p._pt("scr", key, name, unit, default, kind)


# ===================================================================================================
# 5.1.14  TRIM & RESPOND
# ===================================================================================================
def PP(p, key, name, unit, v):
    """Parameter point for a number; pass-through for any string (point id or constant)."""
    return v if isinstance(v, str) else P(p, key, name, unit, v)


def trim_respond(p, ns, *, R, out_key, out_name, unit, dev_cmd=None, dev_sts=None, fan_on=None, share_out=None,
                 sp0, spmin, spmax, trim, res, resmax, td=300, t=120, ign=2, out=None):
    """Trim & Respond per 5.1.14.4 / Table 5.1.14.3.

    dev_cmd  BV: the associated device START COMMAND ("device OFF" = command off -> SP0)
    dev_sts  BV: device status; the device is "proven ON" (5.1.6) when command AND status are on.
             If the device has no status point pass None: proof is then taken equal to the command.
    fan_on   legacy alias: used as both dev_cmd and dev_sts when those are None.
    R        number of requests (already multiplied by the Importance-Multiplier, 5.1.14.2.c)
    Parameters (number -> parameter AV with that default, or an existing point reference):
      sp0, spmin, spmax, trim (SPtrim, signed), res (SPres, opposite sign to SPtrim), resmax (SPres-max, same sign as
      SPres), td (s; the standard's Td is given in minutes in the example: 5 min = 300 s), t (s; 2 min = 120 s), ign (I).
    Behaviour: device command off -> SP = SP0. Reset active while device proven ON, starting Td after the START
    COMMAND. Every T while active: R <= I -> SP += SPtrim ; else SP += SPres*(R-I) limited to SPres-max (magnitude
    limit in the direction of SPres). SP clamped to SPmin..SPmax.
    out      optional existing point id of the setpoint (declared by the caller, e.g. a shared OUT); else created here.
    Numbers become parameter points; strings are used as given (a point id or a constant such as "-2").
    Returns (out_point, active_point, pulse_point).
    """
    if dev_cmd is None:
        dev_cmd = fan_on
    if dev_sts is None:
        dev_sts = fan_on if fan_on is not None else dev_cmd
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    sp0 = PP(p, f"{ns}sp0", f"SP0 initial setpoint{tag}", unit, sp0)
    spmin = PP(p, f"{ns}spmin", f"SPmin{tag}", unit, spmin)
    spmax = PP(p, f"{ns}spmax", f"SPmax{tag}", unit, spmax)
    trim = PP(p, f"{ns}trim", f"SPtrim (trim amount, signed){tag}", unit, trim)
    res = PP(p, f"{ns}res", f"SPres (respond amount, opposite sign to SPtrim){tag}", unit, res)
    resmax = PP(p, f"{ns}resmax", f"SPres-max (max response per step, same sign as SPres){tag}", unit, resmax)
    td_ = PP(p, f"{ns}td", f"Td delay timer{tag}", "s", td)
    t_ = PP(p, f"{ns}t", f"T time step{tag}", "s", t)
    ign_ = PP(p, f"{ns}ign", f"I number of ignored requests{tag}", "#", ign)
    if out is None:
        out = p.out(out_key, out_name, unit, share=share_out, default=None)
    proven = p.and_(dev_cmd, dev_sts, label=f"{ns}device proven ON (5.1.6)")
    since = p.dom(td_, dev_cmd, label=f"{ns}Td after start command")
    active = p.and_(proven, since, label=f"{ns}T&R active")
    pulse = p._pt("scr", f"{ns}pulse", f"{ns}T&R step pulse (1 scan every T)", "", 0, "BV")
    gate = p.and_("!" + pulse, active, label=f"{ns}timer run gate")
    p.dom(t_, gate, out=pulse, label=f"{ns}T&R step timer -> pulse")
    x = p.sub(R, ign_, label=f"{ns}R - I")
    is_trim = p.blk("Within", ["0", x, NBIG], label=f"{ns}R <= I -> trim")          # inclusive: R-I <= 0
    xr = p.mx(x, "0", label=f"{ns}max(R-I,0)")
    raw = p.mul(xr, res, label=f"{ns}(R-I) x SPres")
    pos = p.blk("Within", [BIG, res, "0"], label=f"{ns}SPres >= 0")
    capp = p.mn(raw, resmax, label=f"{ns}cap high side (SPres>0)")
    capn = p.mx(raw, resmax, label=f"{ns}cap low side (SPres<0)")
    cap = p.sw(pos, capp, capn, label=f"{ns}response limited by SPres-max")
    step = p.sw(is_trim, trim, cap, label=f"{ns}step = trim if R<=I else response")
    stepg = p.mul(step, pulse, label=f"{ns}step x pulse")
    sm = p.add(out, stepg, label=f"{ns}SP + step (self feedback)")
    lim = p.hll(spmax, sm, spmin, label=f"{ns}clamp SPmin..SPmax")
    init = self_hold(p, f"{ns}init", f"{ns}initialised (set after first scan)", "", "BV")
    p.sw(p.and_(dev_cmd, init, label=f"{ns}device ON and initialised"), lim, sp0, out=out,
         label=f"{ns}SP = reset value if device ON else SP0")
    p.latch("1", "0", out=init, label=f"{ns}init latch (last): SP0 on the first scan after power-up")
    return out, active, pulse


def prog_trim_respond_generic(reg):
    """Generic T&R using the numbers of Informative Table 5.1.14.4 (VAV static-pressure example, SI)."""
    p = Prog(reg, "g36_trim_respond", "G36 5.1.14 Trim and Respond (generic, Informative Table 5.1.14.4 values)")
    cmd = p.inp("dev_cmd", "Device start command (fan/pump)", "", "BV", 0, share="tr.dev_cmd")
    sts = p.inp("dev_sts", "Device status (proof)", "", "BV", 0, share="tr.dev_sts")
    R = p.inp("R", "Requests R (after Importance-Multiplier)", "#", "AV", 0, share="tr.R")
    trim_respond(p, "", dev_cmd=cmd, dev_sts=sts, R=R, out_key="sp", out_name="T&R setpoint output", unit="Pa",
                 share_out="tr.sp", sp0=120, spmin=37, spmax=370, trim=-10, res=15, resmax=37, td=300, t=120, ign=2)
    return p


# ===================================================================================================
# 5.1.12  ALARMS (levels, entry delay, exit hysteresis, latching, post-exit suppression, maintenance mode)
# ===================================================================================================
ALARM_LATCH_DEFAULT = {1: 1, 2: 1, 3: 0, 4: 0}                    # 5.1.12.4
ALARM_POST_EXIT_MIN_DEFAULT = {1: 0, 2: 5, 3: 24 * 60, 4: 7 * 24 * 60}   # 5.1.12.5 (minutes)


def alarm_channel(p, ns, cond, level, name, *, entry_delay_s=0, exit_s=5, inhibit=None, suppress=None, maint=None,
                  ack=None, never_suppress=False, post_min=None, share_alm=None, share_log=None):
    """One alarm with the 5.1.12 conventions. Returns (alarm_annunciated, alarm_logged).

    cond        BV: alarm condition (already includes any analog-threshold test; see alarm_cmp_high/low)
    level       1..4 (5.1.12.1) - fixed per channel; also exposed as a parameter AV for the headend
    entry_delay_s  parameter (s); exit_s time-based exit hysteresis, default 5 s (5.1.12.3.a)
    inhibit     BV: condition gate (time-based suppression 5.1.20: the alarm timer does not run while inhibiting)
    suppress    BV: hierarchical suppression 5.1.19.5 (alarm still LOGGED, not ANNUNCIATED) - ignored for Level 1 and
                for channels flagged never_suppress (5.1.19.7: Level 1, failure-to-start, failure-to-stop/hand)
    maint       BV: equipment in maintenance mode (5.1.12.2.a): all alarms except life safety (Level 1) suppressed. Honoured
                for EVERY level above 1, also for never_suppress channels: 5.1.19.7 limits only the hierarchical suppression.
    post_min    optional override of the post-exit suppression default (minutes) of the level (5.1.12.5)
    ack         BV: operator acknowledgment (used when the channel is latching, 5.1.12.4)
    Latching default and post-exit suppression period default come from the level (5.1.12.4, 5.1.12.5).
    """
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    if ack is None:
        ack = p.inp(f"{ns}ack", f"Acknowledge alarm{tag}", "", "BV", 0)
    lvl = P(p, f"{ns}level", f"Alarm level (1 life safety,2 critical,3 urgent,4 normal){tag}", "", level)
    ed = P(p, f"{ns}entry", f"Alarm entry delay{tag}", "s", entry_delay_s)
    xd = P(p, f"{ns}exit", f"Alarm exit hysteresis time{tag}", "s", exit_s)
    lat = P(p, f"{ns}latching", f"Alarm latching (1 = needs acknowledgment){tag}", "", ALARM_LATCH_DEFAULT[level], kind="BV")
    post = P(p, f"{ns}post_min", f"Alarm post-exit suppression period{tag}", "min", ALARM_POST_EXIT_MIN_DEFAULT[level] if post_min is None else post_min)
    post_s = p.mul(post, "60", label=f"{ns}post-exit period s")
    stp = self_hold(p, f"{ns}state", f"{ns}alarm state (self feedback)", "", "BV")
    post_run = p.dob(post_s, stp, label=f"{ns}post-exit suppression timer")
    blocked = p.and_(post_run, "!" + stp, label=f"{ns}in post-exit suppression")
    g = [cond, "!" + blocked]
    if inhibit is not None:
        g.append("!" + inhibit)
    gated = p.and_(*g, label=f"{ns}condition gated")
    entered = p.dom(ed, gated, label=f"{ns}entry delay")
    held = p.dob(xd, entered, label=f"{ns}exit hysteresis")
    # an acknowledgment given while the alarm is still active is remembered (5.1.12.4: acknowledged before it returns to normal)
    ack_mem = self_hold(p, f"{ns}ack_mem", f"{ns}acknowledged while active (self feedback)", "", "BV")
    rst = p.and_(p.or_(ack, ack_mem, label=f"{ns}ack now or earlier"), "!" + held, label=f"{ns}acknowledged and cleared")
    lt_ = p.latch(held, rst, label=f"{ns}latched alarm")
    p.latch(p.and_(ack, held, label=f"{ns}ack while active"), "!" + lt_, out=ack_mem, label=f"{ns}ack memory")
    logged = p.sw(lat, lt_, held, out=stp, label=f"{ns}alarm logged state")
    sup = []
    if level != 1:
        if suppress is not None and not never_suppress:
            sup.append(suppress)                                  # 5.1.19.5 hierarchical suppression (not 5.1.19.7 alarms)
        if maint is not None:
            sup.append(maint)                                     # 5.1.12.2.a maintenance mode (everything but life safety)
    ann_in = [logged] + ["!" + s for s in sup]
    ann = p.and_(*ann_in, label=f"{ns}alarm announced") if len(ann_in) > 1 else logged
    outa = p.out(f"{ns}alm", f"{name} alarm (announced)", "", "BV", share=share_alm)
    p.xfer(ann, out=outa, label=f"{ns}announced out")
    outl = p.out(f"{ns}alm_log", f"{name} alarm (logged, including suppressed)", "", "BV", share=share_log)
    p.xfer(logged, out=outl, label=f"{ns}logged out")
    return outa, outl


def alarm_cmp_high(p, ns, x, thr, pct_hyst, label="high alarm"):
    """BV: on when x > thr; off when x < thr - pct_hyst% of thr (5.1.12.3.b, default 0 %)."""
    rdb = p.mul(abs_(p, thr, label=f"{ns}|thr|"), p.div(pct_hyst, "100", label=f"{ns}pct/100"), label=f"{ns}exit band")
    return p.cmp(x, thr, "0", rdb, label=label)


def alarm_cmp_low(p, ns, x, thr, pct_hyst, label="low alarm"):
    """BV: on when x < thr; off when x > thr + pct_hyst% of thr."""
    rdb = p.mul(abs_(p, thr, label=f"{ns}|thr|"), p.div(pct_hyst, "100", label=f"{ns}pct/100"), label=f"{ns}exit band")
    return p.cmp(thr, x, "0", rdb, label=label)


def maintenance_mode(p, ns, maint, tod_h, *, remind_h=8.0, window_h=0.25):
    """5.1.12.2.b: while a device is in maintenance mode issue a daily Level 3 alarm at a scheduled time.
    tod_h = time of day in hours (0..24) from a Schedule-block 'Current Time' or other clock (units UNCONFIRMED).
    The alarm is active for window_h after the reminder time. Returns the BV condition (feed to alarm_channel L3)."""
    rh = P(p, f"{ns}remind_h", "Maintenance-mode reminder time of day", "h", remind_h)
    wh = P(p, f"{ns}remind_win", "Maintenance-mode reminder duration", "h", window_h)
    end = p.add(rh, wh, label=f"{ns}reminder end")
    a = ge(p, tod_h, rh, label=f"{ns}tod >= reminder time")
    b = lt(p, tod_h, end, label=f"{ns}tod < reminder end")
    return p.and_(maint, a, b, label=f"{ns}maintenance reminder condition")


# ===================================================================================================
# 5.1.19  SystemOK and hierarchical suppression
# ===================================================================================================
def system_ok(p, ns, proven_on, at_setpoint, ready=None, comp_alarms=(), delay_s=300):
    """SystemOK (5.1.19.2-4): TRUE when proven ON, achieving setpoint for >= 5 min (5.1.19.3.b) and ready/able to
    serve its load. FALSE while starting up or when components are unavailable.
    ready        BV (design-engineer threshold for 'enough components available'); None = TRUE
    comp_alarms  iterable of BVs of component alarms of Level 1-3; by default they inhibit SystemOK, each through an
                 operator-selectable 'inhibits' BV (5.1.19.4.a-b). Level 4 alarms must not be passed in.
    Returns BV."""
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    d = P(p, f"{ns}ok_delay", f"SystemOK setpoint-achieved time{tag}", "s", delay_s)
    held = p.dom(d, at_setpoint, label=f"{ns}achieving setpoint >= 5 min")
    inh = []
    for i, a in enumerate(comp_alarms, 1):
        en = P(p, f"{ns}inh{i}", f"Component alarm {i} inhibits SystemOK{tag}", "", 1, kind="BV")
        inh.append(p.and_(a, en, label=f"{ns}alarm {i} inhibiting"))
    g = [proven_on, held]
    if ready is not None:
        g.append(ready)
    if inh:
        g.append("!" + any_(p, inh, label=f"{ns}any inhibiting alarm"))
    return p.and_(*g, label=f"{ns}SystemOK")


def hier_suppress(p, ns, *, ahu_ok, box_ok="1", hw_ok="1", chw_ok="1", ct_ok="1"):
    """5.1.19.5/.6: suppression flags for the alarms of a load (zone/box) from the SystemOK of its sources,
    cascading: cooling-tower/chilled-water FALSE -> suppress HIGH-temperature alarms; heating-water FALSE -> LOW-temperature
    alarms; air-side (AHU, box) FALSE -> ALL alarms. Returns (supp_all, supp_high, supp_low) BVs."""
    def nots(*pts):                                  # "!x" terms; a constant-TRUE source ("1") contributes nothing
        return ["!" + x for x in pts if x != "1"]
    a = nots(ahu_ok, box_ok)
    s_all = p.or_(*a, label=f"{ns}air-side not OK -> suppress all") if len(a) > 1 else (a[0] if a else "0")
    h = nots(chw_ok, ct_ok)
    s_high = p.or_(s_all, *h, label=f"{ns}suppress high-temperature alarms") if h else s_all
    l = nots(hw_ok)
    s_low = p.or_(s_all, *l, label=f"{ns}suppress low-temperature alarms") if l else s_all
    return s_all, s_high, s_low


# ===================================================================================================
# 5.1.20  time-based suppression after a setpoint change
# ===================================================================================================
def sp_change_suppress(p, ns, sp, pv, k_min_per_k, max_min, eps=0.01):
    """5.1.20.1: after ANY change in setpoint sp, suppress for k_min_per_k minutes per K of |pv - sp| measured at the time of
    the change, no longer than max_min. Returns the BV 'suppressing'. (Power-up initialisation is not counted as a change.)"""
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    k = P(p, f"{ns}k", f"Suppression minutes per K{tag}", "min/K", k_min_per_k)
    mx_ = P(p, f"{ns}max", f"Suppression maximum{tag}", "min", max_min)
    e = P(p, f"{ns}eps", f"Setpoint change detection threshold{tag}", "K", eps)
    prev = self_hold(p, f"{ns}prev", f"{ns}previous setpoint", "")
    init = self_hold(p, f"{ns}init", f"{ns}initialised (set after first scan)", "", "BV")
    d = p.sub(sp, prev, label=f"{ns}sp - previous sp")
    ne = p.mul(e, "-1", label=f"{ns}-eps")
    same = p.blk("Within", [e, d, ne], label=f"{ns}|change| <= eps")
    chg = p.and_("!" + same, init, label=f"{ns}setpoint changed")
    dev = abs_(p, p.sub(pv, sp, label=f"{ns}pv - sp"), label=f"{ns}|pv - sp|")
    mins = p.mn(p.mul(dev, k, label=f"{ns}dev x min/K"), mx_, label=f"{ns}limited to max")
    secs_new = p.mul(mins, "60", label=f"{ns}new delay s")
    held = self_hold(p, f"{ns}secs", f"{ns}captured delay s")
    p.sw(chg, secs_new, held, out=held, label=f"{ns}capture delay at change")
    sup = p.dob(held, chg, label=f"{ns}suppression timer")
    supo = p.out(f"{ns}sup", f"Suppression after setpoint change{tag}", "", "BV")
    p.xfer(sup, out=supo, label=f"{ns}suppression out")
    p.xfer(sp, out=prev, label=f"{ns}store previous sp (last)")
    p.latch("1", "0", out=init, label=f"{ns}init latch (last)")
    return supo


# ===================================================================================================
# 5.1.5  outdoor air temperature
# ===================================================================================================
def oat_global(p, n, ns="oat_"):
    """5.1.5.1/.2: per-sensor validity, global OAT = average of valid sensors (discard highest and lowest when >= 4 valid),
    and the equipment OAT = designated sensor when valid else the global value. n sensors (<= 8)."""
    ins = []
    for i in range(1, n + 1):
        t = p.inp(f"{ns}t{i}", f"OAT sensor {i}", C, default=10)
        ok = p.inp(f"{ns}ok{i}", f"OAT sensor {i} healthy", "", "BV", 1)
        ak = P(p, f"{ns}intake{i}", f"OAT sensor {i} is an AHU intake sensor", "", 0, kind="BV")
        fan = p.inp(f"{ns}fan{i}", f"Sensor {i} AHU supply fan proven ON", "", "BV", 0)
        occ = p.inp(f"{ns}occ{i}", f"Sensor {i} AHU in Occupied Mode", "", "BV", 0)
        eco = p.inp(f"{ns}eco{i}", f"Sensor {i} AHU economizer enabled", "", "BV", 0)
        mode_ok = p.or_(occ, eco, label=f"{ns}{i} occupied or econ")
        intake_ok = p.and_(fan, mode_ok, label=f"{ns}{i} intake conditions")
        cond = p.or_("!" + ak, intake_ok, label=f"{ns}{i} not intake or conditions met")
        valid = p.and_(ok, cond, label=f"{ns}{i} valid (5.1.5.1)")
        ins.append((t, valid))
    cnt = sum_(p, [v for _, v in ins], label=f"{ns}valid count")
    tot = sum_(p, [p.mul(t, v, label=f"{ns}t x valid") for t, v in ins], label=f"{ns}sum of valid")
    hi_c = [p.sw(v, t, "-9999", label=f"{ns}hi cand") for t, v in ins]
    lo_c = [p.sw(v, t, "9999", label=f"{ns}lo cand") for t, v in ins]
    tmax = max_chain(p, hi_c, label=f"{ns}max valid")
    tmin = min_chain(p, lo_c, label=f"{ns}min valid")
    n4 = ge(p, cnt, "4", label=f"{ns}>= 4 valid")
    den_all = p.mx(cnt, "1", label=f"{ns}count >= 1")
    avg_all = p.div(tot, den_all, label=f"{ns}average of all valid")
    den_trim = p.mx(p.sub(cnt, "2", label=f"{ns}count - 2"), "1", label=f"{ns}count-2 >= 1")
    avg_trim = p.div(p.sub(p.sub(tot, tmax, label=f"{ns}sum - max"), tmin, label=f"{ns}sum - max - min"), den_trim,
                     label=f"{ns}trimmed average")
    avg = p.sw(n4, avg_trim, avg_all, label=f"{ns}avg (discard hi/lo when >= 4)")
    anyv = gt(p, cnt, "0", label=f"{ns}any valid")
    g = p.out(f"{ns}global", "Global outdoor air temperature (5.1.5.2)", C, share="site.oat_global", default=10)
    p.sw(anyv, avg, g, out=g, label=f"{ns}global OAT (hold last if none valid)")
    nv = p.out(f"{ns}nvalid", "Number of valid OAT sensors", "#")
    p.xfer(cnt, out=nv, label=f"{ns}valid count out")
    idx = P(p, f"{ns}sel", "Designated OAT sensor for this equipment (index)", "#", 1)
    picks = [eq_int(p, idx, i, label=f"{ns}pick {i}") for i in range(1, n + 1)]
    sel_t = sum_(p, [p.mul(pk, t, label=f"{ns}pick x t") for pk, (t, _) in zip(picks, ins)], label=f"{ns}selected t")
    sel_v = sum_(p, [p.mul(pk, v, label=f"{ns}pick x valid") for pk, (_, v) in zip(picks, ins)], label=f"{ns}selected valid")
    eq = p.out(f"{ns}equip", "OAT for the equipment being controlled (5.1.5)", C, share=None)
    p.sw(gt(p, sel_v, "0", label=f"{ns}selected valid?"), sel_t, g, out=eq, label=f"{ns}equipment OAT")
    return g, eq


# ===================================================================================================
# 5.1.2 - 5.1.4, 5.1.9  control-loop conventions
# ===================================================================================================
def rate_limit(p, ns, x, pct_per_min, tick_s=10.0, out=None, label="rate-limited"):
    """5.1.9: limit the rate of change of a loop output (%/min, default 25). Implemented as a 'tick' stepper using only
    DOM/HLL/Switch blocks (the Restrictor block would also do; its semantics are UNCONFIRMED).
    out(k+1) = out(k) + clamp(x - out(k), -r, +r) once per tick, r = pct_per_min/60*tick."""
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    rpm = P(p, f"{ns}rate", f"Output max rate of change{tag}", "%/min", pct_per_min)
    tk = P(p, f"{ns}tick", f"Rate limiter update interval{tag}", "s", tick_s)
    o = out or self_hold(p, f"{ns}rl_out", f"{ns}rate-limited output", "%")
    pulse = p._pt("scr", f"{ns}rl_pulse", f"{ns}rate limiter tick", "", 0, "BV")
    gate = p.blk("TransferData", ["!" + pulse], kind="BV", label=f"{ns}not tick")
    p.dom(tk, gate, out=pulse, label=f"{ns}tick timer")
    r = p.mul(p.div(rpm, "60", label=f"{ns}%/s"), tk, label=f"{ns}max step")
    nr = p.mul(r, "-1", label=f"{ns}-max step")
    d = p.sub(x, o, label=f"{ns}x - out")
    dl = p.hll(r, d, nr, label=f"{ns}limited step")
    nxt = p.add(o, dl, label=f"{ns}next")
    p.sw(pulse, nxt, o, out=o, label=label)
    return o


def vfd_decel(p, ns, speed, hz_per_s=1.0, max_hz=60.0, tick_s=1.0):
    """5.1.15.4.b.1 (variable-speed fans/pumps): when disabled the speed command may not fall faster than 1 Hz/s (default,
    relative to the drive's maximum speed, max_hz = 60 Hz -> 1.667 %/s). Increases are passed immediately. Returns the limited %."""
    hz = P(p, f"{ns}hz", "Deceleration rate limit", "Hz/s", hz_per_s)
    mh = P(p, f"{ns}maxhz", "Drive maximum speed (100 %)", "Hz", max_hz)
    tk = P(p, f"{ns}tick", "Deceleration limiter update interval", "s", tick_s)
    o = self_hold(p, f"{ns}out", f"{ns}limited speed command", "%")
    pulse = p._pt("scr", f"{ns}pulse", f"{ns}limiter tick", "", 0, "BV")
    gate = p.blk("TransferData", ["!" + pulse], kind="BV", label=f"{ns}not tick")
    p.dom(tk, gate, out=pulse, label=f"{ns}tick timer")
    step = p.mul(p.div(p.mul(hz, "100", label=f"{ns}Hz/s x 100"), p.mx(mh, "1", label=f"{ns}max Hz >= 1"), label=f"{ns}%/s"), tk,
                 label=f"{ns}max decrease per tick")
    held = p.mx(speed, o, label=f"{ns}hold or rise")
    dec = p.mx(speed, p.sub(o, step, label=f"{ns}out - step"), label=f"{ns}fall by one step")
    p.sw(pulse, dec, held, out=o, label=f"{ns}speed command (5.1.15.4.b.1)")
    return o


def loop_pi(p, ns, enable, meas, required, kp, ki, *, reverse=False, p_only=False):
    """5.1.2-5.1.4 + library PID idiom: loop output 0..100 % (positive error = act more). The loop is enabled by the
    status of the system it controls; on (re)enable the integral term starts at the neutral value 0 (Ki is switched to 0
    and the Reset pin held while disabled; with STUP = 0 the integral parks at 0) and the output is forced to 0 % (neutral
    = minimum control effect) while disabled. meas/required: the loop acts to bring `meas` up to `required`
    (reverse=True: acts when meas > required). Returns the 0..100 % point."""
    kie = "0" if p_only else p.sw(enable, ki, "0", label=f"{ns}Ki (0 when disabled)")      # 5.1.8.1 limiting loops: P-only
    sp, fb = (required, meas) if reverse else (meas, required)
    raw = p.pid(kp, kie, sp, fb, reset="!" + enable, label=f"{ns}PID")
    m = p.lc2(raw, "0", "50", "100", "100", label=f"{ns}50..100 -> 0..100")
    c = p.hll("100", m, "0", label=f"{ns}clamp 0..100")
    return p.mul(c, enable, label=f"{ns}loop output (0 when disabled)")


# ===================================================================================================
# 5.1.6, 5.1.15.5  proof, faults and hand operation
# ===================================================================================================
def equip_proof(p, ns, cmd, sts, *, t_fail_wait=15, t_fail_confirm=3, t_hand_wait=60, t_hand_confirm=15):
    """5.1.6 proven ON/OFF and 5.1.15.5.b.1.i / 5.1.15.5.c.1.i fan/pump fault and hand-operation detection.
    Returns (proven_on, proven_off, fault, hand) BVs."""
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    a = P(p, f"{ns}fw", f"Fault: wait after command ON{tag}", "s", t_fail_wait)
    b = P(p, f"{ns}fc", f"Fault: status mismatch confirm{tag}", "s", t_fail_confirm)
    c_ = P(p, f"{ns}hw", f"Hand: wait after command OFF{tag}", "s", t_hand_wait)
    d = P(p, f"{ns}hc", f"Hand: status ON confirm{tag}", "s", t_hand_confirm)
    pon = p.and_(cmd, sts, label=f"{ns}proven ON")
    poff = p.and_("!" + cmd, "!" + sts, label=f"{ns}proven OFF")
    waited = p.dom(a, cmd, label=f"{ns}commanded ON for wait")
    fault = p.dom(b, p.and_(waited, "!" + sts, label=f"{ns}mismatch after wait"), label=f"{ns}fault")
    hw = p.dom(c_, "!" + cmd, label=f"{ns}commanded OFF for wait")
    hand = p.dom(d, p.and_(hw, sts, label=f"{ns}running after wait"), label=f"{ns}hand operation")
    return pon, poff, fault, hand


def boiler_fault(p, ns, *, safety, lwt, sp, dt_boiler, valve_cmd="0", valve_open_fb="0", has_valve_fb=0,
                 below_k=8.3, below_min=15, dt_min=6, valve_s=90):
    """5.1.15.5.b.1.iii boiler fault: (a) safety shutdown, (b) isolation valve not open 90 s after open command (only
    when valve feedback exists), (c) leaving water 8.3 K below setpoint for 15 min AND boiler delta-T < 6 K."""
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    hv = P(p, f"{ns}has_fb", f"Boiler has HW isolation valve feedback{tag}", "", has_valve_fb, kind="BV")
    vs = P(p, f"{ns}vs", f"Valve not-open time{tag}", "s", valve_s)
    bk = P(p, f"{ns}bk", f"LWT below setpoint by{tag}", "K", below_k)
    bm = P(p, f"{ns}bm", f"LWT below setpoint time{tag}", "min", below_min)
    dm = P(p, f"{ns}dtm", f"Boiler delta-T less than{tag}", "K", dt_min)
    vb = p.dom(vs, p.and_(valve_cmd, "!" + valve_open_fb, hv, label=f"{ns}valve not open"), label=f"{ns}valve fault (b)")
    below = lt(p, lwt, p.sub(sp, bk, label=f"{ns}sp - 8.3"), label=f"{ns}LWT below sp - 8.3")
    bt = p.dom(p.mul(bm, "60", label=f"{ns}min->s"), below, label=f"{ns}below for 15 min")
    c_ = p.and_(bt, lt(p, dt_boiler, dm, label=f"{ns}dT < 6"), label=f"{ns}low output fault (c)")
    return p.or_(safety, vb, c_, label=f"{ns}boiler fault")


# ===================================================================================================
# 5.1.13.2  VFD minimum speed supervision
# ===================================================================================================
def vfd_min_speed_check(p, ns, sw_min, drive_min, eps=0.1, period_min=60):
    """Every 60 min compare the drive's active minimum speed with the software point; on mismatch request a write-back
    of the software value and raise a Level 4 alarm. Returns (write_value, write_trigger, alarm_cond)."""
    per = P(p, f"{ns}per", "VFD minimum speed read period", "min", period_min)
    e = P(p, f"{ns}eps", "VFD minimum speed mismatch tolerance", "%", eps)
    ne = p.mul(e, "-1", label=f"{ns}-eps")
    tk = p._pt("scr", f"{ns}tick", f"{ns}read period tick", "", 0, "BV")
    gate = p.blk("TransferData", ["!" + tk], kind="BV", label=f"{ns}not tick")
    p.dom(p.mul(per, "60", label=f"{ns}min->s"), gate, out=tk, label=f"{ns}period timer")
    d = p.sub(drive_min, sw_min, label=f"{ns}drive - software")
    mism = p.blk("Within", [e, d, ne], label=f"{ns}within tolerance")
    trig = p.and_(tk, "!" + mism, label=f"{ns}mismatch at read")
    return sw_min, trig, trig


# ===================================================================================================
# 5.1.17  economizer high limits
# ===================================================================================================
def econ_high_limit(p, ns, toa, tra, hoa, hra, code, dev, cz_num, cz_let):
    """5.1.17: economizer OFF conditions by energy standard (1 = ASHRAE 90.1-2019, 2 = Title 24-2019), device type
    (1 fixed dry bulb, 2 differential dry bulb, 3 fixed enthalpy + fixed dry bulb, 4 differential enthalpy + fixed dry bulb)
    and climate zone (ASHRAE: number 1-8 and letter 1=a 2=b 3=c, 0 for 7 and 8; Title 24: zone number 1-16).
    Returns (off BV, config_error BV, fixed_limit AV, tra_offset AV)."""
    t24 = eq_int(p, code, 2, label=f"{ns}code = Title 24")
    idx = p.add(p.mul(cz_num, "10", label=f"{ns}num x 10"), cz_let, label=f"{ns}ASHRAE zone index")

    def memb(key, vals, base):
        return any_(p, [eq_int(p, base, v, label=f"{ns}{key}=={v}") for v in vals], label=f"{ns}in {key}")
    a24 = memb("a24", [12, 22, 32, 33, 42, 43, 52, 53, 62, 70, 80], idx)
    a21 = memb("a21", [51, 61], idx)
    a18 = memb("a18", [11, 21, 31, 41], idx)
    adiff = memb("adiff", [12, 22, 32, 33, 42, 43, 51, 52, 53, 61, 62, 70, 80], idx)
    t24_24 = memb("t24_24", [1, 3, 5, 11, 12, 13, 14, 15, 16], cz_num)
    t24_23 = memb("t24_23", [2, 4, 10], cz_num)
    t24_22 = memb("t24_22", [6, 8, 9], cz_num)
    t24_21 = memb("t24_21", [7], cz_num)
    v24 = P(p, f"{ns}v24", "Fixed dry-bulb high limit, 90.1 CZ group 24", C, 24)
    v21 = P(p, f"{ns}v21", "Fixed dry-bulb high limit, 90.1 CZ 5a/6a", C, 21)
    v18 = P(p, f"{ns}v18", "Fixed dry-bulb high limit, 90.1 CZ 1a-4a", C, 18)
    w23 = P(p, f"{ns}w23", "Title 24 high limit, CZ 2/4/10", C, 23)
    w22 = P(p, f"{ns}w22", "Title 24 high limit, CZ 6/8/9", C, 22)
    w21 = P(p, f"{ns}w21", "Title 24 high limit, CZ 7", C, 21)
    hfix = P(p, f"{ns}h66", "Fixed enthalpy high limit", "kJ/kg", 66)
    o1 = P(p, f"{ns}o1", "Title 24 differential offset, CZ 2/4/10", "K", 1)
    o2 = P(p, f"{ns}o2", "Title 24 differential offset, CZ 6/8/9", "K", 2)
    o3 = P(p, f"{ns}o3", "Title 24 differential offset, CZ 7", "K", 3)
    fx901 = p.add(p.mul(a24, v24), p.mul(a21, v21), p.mul(a18, v18), label=f"{ns}90.1 fixed limit")
    fx24 = p.add(p.mul(t24_24, v24), p.mul(t24_23, w23), p.mul(t24_22, w22), p.mul(t24_21, w21), label=f"{ns}T24 fixed limit")
    fixed = p.out(f"{ns}fixed", "Fixed dry-bulb limit in effect", C)
    p.sw(t24, fx24, fx901, out=fixed, label=f"{ns}fixed limit")
    off24 = p.add(p.mul(t24_23, o1), p.mul(t24_22, o2), p.mul(t24_21, o3), label=f"{ns}T24 offset")
    offs = p.out(f"{ns}diff_off", "Differential dry-bulb offset in effect", "K")
    p.sw(t24, off24, "0", out=offs, label=f"{ns}differential offset")
    # the 24 C dry-bulb in the enthalpy options is the 'group 24' value in both standards
    dev1, dev2, dev3, dev4 = (eq_int(p, dev, k, label=f"{ns}dev=={k}") for k in (1, 2, 3, 4))
    c1 = gt(p, toa, fixed, label=f"{ns}TOA > fixed limit")
    c2 = gt(p, toa, p.sub(tra, offs, label=f"{ns}TRA - offset"), label=f"{ns}TOA > TRA - offset")
    c3 = p.or_(gt(p, hoa, hfix, label=f"{ns}hOA > 66"), gt(p, toa, v24, label=f"{ns}TOA > 24"), label=f"{ns}enth fixed or DB")
    c4 = p.or_(gt(p, hoa, hra, label=f"{ns}hOA > hRA"), gt(p, toa, v24, label=f"{ns}TOA > 24 (b)"), label=f"{ns}diff enth or DB")
    off = p.out(f"{ns}off", "Economizer disabled by high limit (5.1.17)", "", "BV")
    p.or_(p.and_(dev1, c1), p.and_(dev2, c2), p.and_(dev3, c3), p.and_(dev4, c4), out=off, label=f"{ns}economizer OFF")
    known_a = any_(p, [a24, a21, a18], label=f"{ns}known ASHRAE zone")
    known_t = any_(p, [t24_24, t24_23, t24_22, t24_21], label=f"{ns}known T24 zone")
    known = p.sw(t24, known_t, known_a, label=f"{ns}zone known", kind="BV")
    allowed = p.sw(t24, p.or_(dev1, dev2, dev3, label=f"{ns}T24 device types"), p.or_(dev1, p.and_(dev2, adiff), dev3, dev4,
                                                                                   label=f"{ns}90.1 allowed"), label=f"{ns}device allowed", kind="BV")
    err = p.out(f"{ns}cfg_err", "Economizer high-limit configuration error", "", "BV")
    p.or_("!" + known, "!" + allowed, out=err, label=f"{ns}config error")
    return off, err, fixed, offs


# ===================================================================================================
# 5.1.14.2  request channel: Importance-Multiplier, Request-Hours, run hours, rogue-zone alarm
# ===================================================================================================
def request_channel(p, ns, req, system_ok_pt, running, *, manual_reset="0", name="Requests"):
    """5.1.14.2.a-c for ONE request type of ONE zone/system.
    req            AV: number of requests generated by the zone/system logic (before the multiplier)
    system_ok_pt   BV: SystemOK of the zone/system (accumulation only while TRUE)
    running        BV: zone/system operating in any mode other than Unoccupied
    Returns (requests_out AV (= req x Importance-Multiplier), cumulative% AV, alarm_cond BV, importance AV).
    Points: Importance-Multiplier (default 1), Request-Hours accumulator, System Run-Hours total, Cumulative%-Request-Hours."""
    tag = f" [{ns.rstrip('_')}]" if ns else ""
    imp = P(p, f"{ns}imp", f"Importance-Multiplier{tag}", "", 1)
    x = P(p, f"{ns}x", f"Request-Hours accumulation interval{tag}", "min", 5)
    lim = P(p, f"{ns}auto_h", f"Auto-reset run-hours limit{tag}", "h", 400)
    cpl = P(p, f"{ns}cum_lim", f"Rogue alarm: Cumulative% limit{tag}", "%", 70)
    hlim = P(p, f"{ns}run_lim", f"Rogue alarm: run-hours limit{tag}", "h", 40)
    rout = p.out(f"{ns}req_out", f"{name} sent upstream (x Importance-Multiplier)", "#")
    p.mul(req, imp, out=rout, label=f"{ns}requests x importance (5.1.14.2.c)")
    # run hours (resettable via baseline; the Runtime block has no documented reset)
    rt = p.blk("Runtime", [running], label=f"{ns}run time total (h)")
    base = self_hold(p, f"{ns}base", f"{ns}run-hours baseline", "h")
    runh = p.out(f"{ns}runhrs", f"System Run-Hours Total{tag}", "h")
    p.sub(rt, base, out=runh, label=f"{ns}run hours since reset")
    # accumulator every x minutes
    xs = p.mul(x, "60", label=f"{ns}x in s")
    tk = p._pt("scr", f"{ns}tick", f"{ns}accumulate tick", "", 0, "BV")
    gate = p.blk("TransferData", ["!" + tk], kind="BV", label=f"{ns}not tick")
    p.dom(xs, gate, out=tk, label=f"{ns}x timer")
    inc = p.mul(p.mul(p.div(x, "60", label=f"{ns}x/60"), req, label=f"{ns}x/60 x requests"),
                p.and_(tk, system_ok_pt, label=f"{ns}tick and SystemOK"), label=f"{ns}increment")
    auto = gt(p, runh, lim, label=f"{ns}run hours > limit")
    rst = p.or_(auto, manual_reset, label=f"{ns}reset (auto or manual)")
    acc = p.out(f"{ns}reqhrs", f"Request-Hours Accumulator{tag}", "h")
    p.sw(rst, "0", p.add(acc, inc, label=f"{ns}acc + inc"), out=acc, label=f"{ns}Request-Hours")
    p.sw(rst, rt, base, out=base, label=f"{ns}baseline reset")
    cum = p.out(f"{ns}cumpct", f"Cumulative%-Request-Hours{tag}", "%")
    p.div(p.mul(acc, "100", label=f"{ns}acc x 100"), p.mx(runh, "0.001", label=f"{ns}run hours floor"), out=cum,
          label=f"{ns}cumulative %")
    cond = p.and_(gt(p, imp, "0", label=f"{ns}multiplier > 0"), gt(p, cum, cpl, label=f"{ns}cum% > limit"),
                  gt(p, runh, hlim, label=f"{ns}run hours > 40"), label=f"{ns}rogue condition")
    return rout, cum, cond, imp


def prog_request_channel(reg):
    p = Prog(reg, "g36_request_channel", "G36 5.1.14.2 request channel (Importance-Multiplier, Request-Hours, rogue alarm)")
    req = p.inp("req", "Requests generated by zone/system logic", "#", "AV", 0, share="rc.req")
    ok = p.inp("sys_ok", "SystemOK of the zone/system", "", "BV", 1, share="rc.sys_ok")
    run = p.inp("running", "Zone/system in a mode other than Unoccupied", "", "BV", 0, share="rc.running")
    rst = p.inp("reset", "Global operator reset of Request-Hours", "", "BV", 0, share="rc.reset")
    rout, cum, cond, imp = request_channel(p, "rc_", req, ok, running=run, manual_reset=rst)
    mt = p.inp("maint", "Equipment in maintenance mode (5.1.12.2.a)", "", "BV", 0)
    alarm_channel(p, "rg_", cond, 4, "Rogue zone/system (Request-Hours)", never_suppress=False, maint=mt)
    return p


# ===================================================================================================
# 5.1.15  equipment staging, rotation, faults (n devices)
# ===================================================================================================
def staging(p, ns, n, *, stage_count, sts, ext_fault=None, kind="pump", ack=None, alarm_order=None, maint=None):
    """5.1.15.1-5.1.15.5. n identical parallel devices (n >= 2), lead/lag or lead/standby order from Staging Runtime.
    stage_count  AV: number of devices called for by the current stage
    sts          list of n BV status points (proof)
    ext_fault    list of n BV external fault conditions (e.g. boiler safety shutdown) or None
    kind         'pump' (fans, pumps, towers: the alarming device stays on until the next proves, hand operation detected)
                 or 'boiler' (chillers/boilers: the alarming device is commanded off at once; no hand detection, 5.1.15.5.c)
    Order (5.1.15.3/.4): hand-operated devices first (lead), then normal devices, alarming devices last. Within the normal
    class: devices that are ON precede devices that are OFF; among devices in the same state, fewer Staging Runtime hours
    first (ties: lower index). Alarming devices are ordered by when they alarmed.
    Returns dict of points."""
    assert n >= 2
    ao = alarm_order or ("oldest_first" if kind == "pump" else "newest_first")
    K = stage_count
    pump = kind == "pump"
    cmd = [self_hold(p, f"{ns}cmd{i}", f"{ns}command {i}", "", "BV") for i in range(1, n + 1)]
    life, stg, alm, hand = [], [], [], []
    for i in range(1, n + 1):
        s = sts[i - 1]
        t = f"{ns}{i}_"
        life_i = p.out(f"{ns}life{i}", f"Lifetime Runtime {i}", "h")
        p.blk("Runtime", [s], out=life_i, label=f"{ns}lifetime runtime {i} (not resettable)")
        rst = p.inp(f"{ns}rst{i}", f"Reset Staging Runtime {i}", "", "BV", 0)
        base = self_hold(p, f"{ns}base{i}", f"{ns}staging baseline {i}", "h")
        stg_i = p.out(f"{ns}stg{i}", f"Staging Runtime {i}", "h")
        p.sub(life_i, base, out=stg_i, label=f"{ns}staging runtime {i}")
        p.sw(rst, life_i, base, out=base, label=f"{ns}staging baseline {i} (operator reset)")
        fl = None
        hd = None
        if pump:
            _, _, fl, hd = equip_proof(p, t, cmd[i - 1], s)
        if ext_fault is not None:
            fl = p.or_(fl, ext_fault[i - 1], label=f"{t}fault incl. external") if fl is not None else ext_fault[i - 1]
        fa, fa_log = alarm_channel(p, t + "f_", fl, 2, f"Equipment {i} fault", never_suppress=True, ack=ack, maint=maint)
        if pump:
            alarm_channel(p, t + "h_", hd, 4, f"Equipment {i} hand operation", never_suppress=True, maint=maint)
        life.append(life_i); stg.append(stg_i); alm.append(fa_log); hand.append(hd)
    # alarm chronology: a counter bumped by every new alarm; each alarming device keeps the value it got when it alarmed
    ctr = self_hold(p, f"{ns}ctr", f"{ns}alarm counter")
    ev = [rising(p, a, label=f"{ns}alarm {i + 1} rising") for i, a in enumerate(alm)]
    p.add(ctr, sum_(p, ev), out=ctr, label=f"{ns}alarm counter + new alarms")
    seq = []
    for i, a in enumerate(alm, 1):
        sq = self_hold(p, f"{ns}seq{i}", f"{ns}alarm sequence {i}")
        had = gt(p, sq, "0", label=f"{ns}seq {i} already set")
        newv = p.sw(had, sq, p.add(ctr, "1", label=f"{ns}ctr + 1"), label=f"{ns}seq {i} value")
        p.sw(a, newv, "0", out=sq, label=f"{ns}alarm sequence {i}")
        seq.append(sq)
    # manual staging order (5.1.15.5.a): positions are taken over at staging events (stage count changes)
    man_en = p.inp(f"{ns}man_en", "Manual staging order enable", "", "BV", 0)
    kprev = self_hold(p, f"{ns}kprev", f"{ns}previous stage count")
    kchg = p.or_(gt(p, K, kprev), lt(p, K, kprev), label=f"{ns}stage count changed")
    man_eff = []
    for i in range(1, n + 1):
        mp = P(p, f"{ns}man{i}", f"Manual staging position {i}", "#", i)
        me = p.out(f"{ns}maneff{i}", f"Manual staging position {i} in effect (initial value {i})", "#", default=i)
        p.sw(kchg, mp, me, out=me, label=f"{ns}manual position {i} at staging event")
        man_eff.append(me)
    on = cmd
    prec = {}
    for i in range(n):
        for j in range(i):                                   # precedes(j, i) for j < i; the reverse is its negation
            a_diff = p.xor(alm[j], alm[i], label=f"{ns}{j + 1}/{i + 1} alarm state differs")
            if pump:
                h_diff = p.xor(hand[j], hand[i], label=f"{ns}{j + 1}/{i + 1} hand state differs")
                hj_first = p.and_(hand[j], "!" + hand[i], label=f"{ns}{j + 1} hand, {i + 1} not")
                neither = p.and_("!" + hand[j], "!" + hand[i], label=f"{ns}neither in hand")
                cls_lt = p.or_(hj_first, p.and_(neither, "!" + alm[j], alm[i], label=f"{ns}j normal, i alarming"),
                               label=f"{ns}class j < class i")
                same_cls = p.and_("!" + h_diff, "!" + a_diff, label=f"{ns}same class")
            else:
                cls_lt = p.and_("!" + alm[j], alm[i], label=f"{ns}j normal, i alarming")
                same_cls = _not(p, a_diff, label=f"{ns}same class")
            if ao == "oldest_first":
                a_ord = le(p, seq[j], seq[i], label=f"{ns}alarmed earlier or same")
            else:
                a_ord = ge(p, seq[j], seq[i], label=f"{ns}alarmed later or same")
            man_ord = le(p, man_eff[j], man_eff[i], label=f"{ns}manual position j <= i")
            on_j_only = p.and_(on[j], "!" + on[i], label=f"{ns}j on, i off")
            on_same = _not(p, p.xor(on[j], on[i], label=f"{ns}on/off differs"), label=f"{ns}same on/off state")
            hrs_ord = le(p, stg[j], stg[i], label=f"{ns}staging hours j <= i")
            auto_ord = p.or_(on_j_only, p.and_(on_same, hrs_ord, label=f"{ns}same state, fewer hours"), label=f"{ns}automatic order")
            norm_ord = p.sw(man_en, man_ord, auto_ord, label=f"{ns}normal-class order", kind="BV")
            wi = p.sw(alm[i], a_ord, norm_ord, label=f"{ns}within-class order", kind="BV")
            prec[(j, i)] = p.or_(cls_lt, p.and_(same_cls, wi, label=f"{ns}same class and ordered"),
                                 label=f"{ns}{j + 1} precedes {i + 1}")
    rank = []
    for i in range(n):
        terms = []
        for j in range(n):
            if j == i:
                continue
            terms.append(prec[(j, i)] if j < i else _not(p, prec[(i, j)], label=f"{ns}{j + 1} precedes {i + 1} (reversed)"))
        r = p.out(f"{ns}rank{i + 1}", f"Staging order position of device {i + 1} (1 = lead)", "#")
        p.add(sum_(p, terms, label=f"{ns}predecessors of {i + 1}"), "1", out=r, label=f"{ns}rank {i + 1}")
        rank.append(r)
    okc = sum_(p, [p.and_(sts[i], "!" + alm[i], label=f"{ns}{i + 1} proven and not in alarm") for i in range(n)],
               label=f"{ns}proven non-alarming count")
    for i in range(n):
        called = le(p, rank[i], K, label=f"{ns}{i + 1} within called quantity")
        if pump:
            keep = p.and_(alm[i], cmd[i], lt(p, okc, K, label=f"{ns}fewer proven than called"), label=f"{ns}{i + 1} alarming stays on")
            p.or_(called, keep, out=cmd[i], label=f"{ns}command {i + 1}")
        else:
            p.xfer(called, out=cmd[i], label=f"{ns}command {i + 1}")
    cmd_out = []
    for i in range(n):
        o = p.out(f"{ns}c{i + 1}", f"Equipment {i + 1} start command", "", "BV")
        p.xfer(cmd[i], out=o, label=f"{ns}command out {i + 1}")
        cmd_out.append(o)
    p.xfer(K, out=kprev, label=f"{ns}store stage count (last)")
    return dict(cmd=cmd_out, rank=rank, stg=stg, life=life, fault=alm, hand=hand, seq=seq, ctr=ctr)


def prog_staging(reg, n=2, kind="pump", name=None):
    nm = name or f"g36_staging_{kind}{n}"
    p = Prog(reg, nm, f"G36 5.1.15 equipment staging, rotation and fault/hand handling ({n} x {kind})")
    K = p.inp("stage_count", "Number of devices called for by the current stage", "#", "AV", 0)
    sts = [p.inp(f"sts{i}", f"Equipment {i} status", "", "BV", 0) for i in range(1, n + 1)]
    ack = p.inp("ack", "Operator alarm acknowledgment", "", "BV", 0)
    ext = [p.inp(f"ext{i}", f"Equipment {i} external fault", "", "BV", 0) for i in range(1, n + 1)] if kind != "pump" else None
    mt = p.inp("maint", "Equipment in maintenance mode (5.1.12.2.a)", "", "BV", 0)
    staging(p, "st_", n, stage_count=K, sts=sts, ext_fault=ext, kind=kind, ack=ack, maint=mt)
    return p


# ===================================================================================================
# 5.4  ZONE GROUPS
# ===================================================================================================
# 5.4.5 / 5.5.7 / 5.6.7: zone-group testing/commissioning switches. Keys and encodings follow interfaces/vav.md.
ZG_OVERRIDES = [("ovr_flow", "airflow setpoint (0 none, 1 zero, 2 Vcool-max, 3 Vmin, 4 Vheat-max)", "AV"),
                ("ovr_damper", "damper (0 none, 1 full closed, 2 full open)", "AV"),
                ("ovr_htg_off", "force heating OFF/closed", "BV"),
                ("rh_reset_p", "reset request-hours: static pressure", "BV"),
                ("rh_reset_sat", "reset request-hours: cooling SAT", "BV"),
                ("rh_reset_hw", "reset request-hours: hot water", "BV")]


def zone_override_follow(p, ns, zone_sw, grp_chg, grp_val):
    """5.4.5: when the zone-group switch changes, the zone-level switch takes the same value; afterwards the zone-level
    switch may differ. zone_sw is the zone's operator-writable switch BV (read back and rewritten unchanged)."""
    return p.sw(grp_chg, grp_val, zone_sw, out=zone_sw, label=f"{ns}zone switch follows group on change")


def prog_zone_group(reg, n=8):
    """Zone-group operating mode logic for ONE zone group of up to n zone slots (5.4.1-5.4.6).
    Per-zone contributions come from g36_zone_group_member (one per zone, running in the zone's controller)."""
    p = Prog(reg, "g36_zone_group", f"G36 5.4 zone group operating modes ({n} zone slots)")
    # group inputs
    sched = p.inp("sched_occ", "Zone group scheduled occupied (between start and stop)", "", "BV", 0, share="zg.sched_occ")
    occovr = p.inp("occ_override", "Occupant override system requests Occupied", "", "BV", 0, share="zg.occ_override")
    tnext = p.inp("t_next", "Minutes to next scheduled occupied start", "min", "AV", 9999, share="zg.t_next",
                  note="Schedule block 'Time to Next Start' (units UNCONFIRMED) or external")
    # group parameters (read by the member programs)
    pre = P(p, "pre_max", "Warm-up/cooldown earliest start before occupancy", "min", 180, share="zg.pre_max")
    nz = P(p, "nz", "Zones that must violate setback/setup (all if fewer)", "#", 5, share="zg.nz")
    sbr = P(p, "sb_rel", "Setback/setup release margin beyond unoccupied setpoint", "K", 1, share="zg.sb_rel")
    fzon = P(p, "fz_on", "Freeze-protection setback: any zone below", C, 4, share="zg.fz_on")
    fzoff = P(p, "fz_off", "Freeze-protection setback released when all zones above", C, 7, share="zg.fz_off")
    dl = P(p, "dl_level", "Demand-limit level imposed on the zone group (0-3)", "#", 0, share="zone.dl_level")
    # slots
    S = {k: [] for k in ("en", "below", "sbclr", "fzb", "fzclr", "suab", "suclr", "suval", "tz_en", "uh_en", "tz_su", "uc_su",
                         "ovr", "wu", "cd")}
    for i in range(1, n + 1):
        S["en"].append(p.inp(f"en{i}", f"Zone {i} in group", "", "BV", 0))
        S["below"].append(p.inp(f"below{i}", f"Zone {i} below unoccupied heating SP", "", "BV", 0))
        S["sbclr"].append(p.inp(f"sbclr{i}", f"Zone {i} not yet SB-release margin above unocc heating SP", "", "BV", 0))
        S["fzb"].append(p.inp(f"fzb{i}", f"Zone {i} below freeze limit", "", "BV", 0))
        S["fzclr"].append(p.inp(f"fzclr{i}", f"Zone {i} not above freeze release", "", "BV", 0))
        S["suab"].append(p.inp(f"suab{i}", f"Zone {i} above unoccupied cooling SP (window closed)", "", "BV", 0))
        S["suclr"].append(p.inp(f"suclr{i}", f"Zone {i} not below setup release", "", "BV", 0))
        S["suval"].append(p.inp(f"suval{i}", f"Zone {i} valid for setup (window closed)", "", "BV", 0))
        S["tz_en"].append(p.inp(f"tz_en{i}", f"Zone {i} temperature x member", C, "AV", 0))
        S["uh_en"].append(p.inp(f"uh_en{i}", f"Zone {i} unocc heating SP x member", C, "AV", 0))
        S["tz_su"].append(p.inp(f"tz_su{i}", f"Zone {i} temperature x setup-valid", C, "AV", 0))
        S["uc_su"].append(p.inp(f"uc_su{i}", f"Zone {i} unocc cooling SP x setup-valid", C, "AV", 0))
        S["ovr"].append(p.inp(f"ovr{i}", f"Zone {i} local override timer running", "", "BV", 0))
        S["wu"].append(p.inp(f"wu{i}", f"Zone {i} required warm-up time", "min", "AV", 0))
        S["cd"].append(p.inp(f"cd{i}", f"Zone {i} required cooldown time", "min", "AV", 0))
    # --- aggregation
    n_en = sum_(p, S["en"], label="members")
    n_su = sum_(p, S["suval"], label="setup-valid zones")
    c_below = sum_(p, S["below"], label="zones below unocc htg")
    c_sbclr = sum_(p, S["sbclr"], label="zones not cleared (setback)")
    c_fzb = sum_(p, S["fzb"], label="zones below freeze limit")
    c_fzclr = sum_(p, S["fzclr"], label="zones not above freeze release")
    c_suab = sum_(p, S["suab"], label="zones above unocc clg")
    c_suclr = sum_(p, S["suclr"], label="zones not cleared (setup)")
    any_ovr = gt(p, sum_(p, S["ovr"], label="override timers running"), "0", label="any local override timer")
    wu_max = max_chain(p, S["wu"], label="longest warm-up")
    cd_max = max_chain(p, S["cd"], label="longest cooldown")
    # --- 5.4.6.1 occupied
    occ = p.or_(sched, occovr, any_ovr, label="5.4.6.1 Occupied Mode")
    # --- 5.4.6.2 / 5.4.6.3 warm-up and cooldown (start from the longest zone time, not before pre_max min)
    wu_l = self_hold(p, "wu_latch", "warm-up latch", "", "BV")
    cd_l = self_hold(p, "cd_latch", "cooldown latch", "", "BV")
    inwin = le(p, tnext, pre, label="within 3 h of occupancy")
    wu_go = p.and_(inwin, gt(p, wu_max, "0", label="warm-up needed"), le(p, tnext, wu_max, label="time to occ <= warm-up time"),
                   label="warm-up due")
    cd_go = p.and_(inwin, gt(p, cd_max, "0", label="cooldown needed"), le(p, tnext, cd_max, label="time to occ <= cooldown time"),
                   label="cooldown due")
    wu_pref = ge(p, wu_max, cd_max, label="warm-up time >= cooldown time")
    wu_set = p.and_("!" + occ, wu_go, p.or_("!" + cd_go, wu_pref, label="wu wins"), "!" + cd_l, label="warm-up start")
    cd_set = p.and_("!" + occ, cd_go, p.or_("!" + wu_go, "!" + wu_pref, label="cd wins"), "!" + wu_l, label="cooldown start")
    p.latch(wu_set, occ, out=wu_l, label="warm-up latch (ends at occupied start)")
    p.latch(cd_set, occ, out=cd_l, label="cooldown latch (ends at occupied start)")
    unocc_base = p.and_("!" + occ, "!" + wu_l, "!" + cd_l, label="unoccupied (no WU/CD)")
    # --- 5.4.6.4 setback
    have = gt(p, n_en, "0", label="members > 0")
    thr_sb = p.mn(nz, n_en, label="min(5, zones)")
    cnt_ok = p.and_(have, ge(p, c_below, thr_sb, label="enough zones below"), label="enough zones below unocc htg")
    s_en = p.mx(n_en, "1", label="members floor")
    avg_tz = p.div(sum_(p, S["tz_en"], label="sum Tz"), s_en, label="average zone temperature")
    avg_uh = p.div(sum_(p, S["uh_en"], label="sum unocc htg"), s_en, label="average unocc heating SP")
    avg_lo = p.and_(have, lt(p, avg_tz, avg_uh, label="avg Tz < avg unocc htg"), label="average below")
    sb_set = p.and_(unocc_base, p.or_(cnt_ok, avg_lo, label="setback trigger"), label="setback set")
    sb_clear = le(p, c_sbclr, "0", label="all zones beyond release margin")
    sb_l = self_hold(p, "sb_latch", "setback latch", "", "BV")
    p.latch(sb_set, p.or_(sb_clear, "!" + unocc_base, label="setback reset"), out=sb_l, label="setback latch")
    # --- 5.4.6.5 freeze protection setback
    fz_set = p.and_(unocc_base, have, gt(p, c_fzb, "0", label="any zone below freeze"), label="freeze set")
    fz_clear = le(p, c_fzclr, "0", label="all zones above freeze release")
    fz_l = self_hold(p, "fz_latch", "freeze setback latch", "", "BV")
    p.latch(fz_set, p.or_(fz_clear, "!" + unocc_base, label="freeze reset"), out=fz_l, label="freeze setback latch")
    sb_act = p.or_(sb_l, fz_l, label="setback mode active")
    # --- setup (unnumbered paragraph after 5.4.6.5)
    thr_su = p.mn(nz, n_su, label="min(5, setup-valid zones)")
    have_su = gt(p, n_su, "0", label="setup-valid zones > 0")
    su_cnt = p.and_(have_su, ge(p, c_suab, thr_su, label="enough zones above"), label="enough zones above unocc clg")
    s_su = p.mx(n_su, "1", label="setup-valid floor")
    avg_tzs = p.div(sum_(p, S["tz_su"], label="sum Tz (setup)"), s_su, label="average Tz (windows closed)")
    avg_ucs = p.div(sum_(p, S["uc_su"], label="sum unocc clg"), s_su, label="average unocc clg SP")
    su_avg = p.and_(have_su, gt(p, avg_tzs, avg_ucs, label="avg Tz > avg unocc clg"), label="average above")
    su_set = p.and_(unocc_base, "!" + sb_act, p.or_(su_cnt, su_avg, label="setup trigger"), label="setup set")
    su_clear = le(p, c_suclr, "0", label="all zones below release margin")
    su_l = self_hold(p, "su_latch", "setup latch", "", "BV")
    p.latch(su_set, p.or_(su_clear, "!" + unocc_base, label="setup reset"), out=su_l, label="setup latch")
    # --- 5.4.3/5.4.4: one mode
    f_occ = occ
    f_wu = p.and_("!" + occ, wu_l, label="mode flag warm-up")
    f_cd = p.and_("!" + occ, "!" + wu_l, cd_l, label="mode flag cooldown")
    f_sb = p.and_(unocc_base, sb_act, label="mode flag setback")
    f_su = p.and_(unocc_base, "!" + sb_act, su_l, label="mode flag setup")
    f_un = p.and_(unocc_base, "!" + sb_act, "!" + su_l, label="mode flag unoccupied")
    m5 = p.sw(f_su, "5", "6")
    m4 = p.sw(f_sb, "4", m5)
    m3 = p.sw(f_cd, "3", m4)
    m2 = p.sw(f_wu, "2", m3)
    mode = p.out("mode", "Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc)", "enum", share="zone.mode")
    p.sw(f_occ, "1", m2, out=mode, label="zone group mode")
    for key, nm, pt in (("f_occ", "Mode flag Occupied", f_occ), ("f_wu", "Mode flag Warm-up", f_wu),
                        ("f_cd", "Mode flag Cooldown", f_cd), ("f_sb", "Mode flag Setback", f_sb),
                        ("f_su", "Mode flag Setup", f_su), ("f_un", "Mode flag Unoccupied", f_un)):
        o = p.out(key, nm, "", "BV", share=f"zg.{key}")
        p.xfer(pt, out=o, label=nm)
    fzo = p.out("freeze_sb", "Freeze-protection setback active", "", "BV", share="zg.freeze_sb")
    p.and_(fz_l, f_sb, out=fzo, label="freeze flag")
    sched_rise = p.out("sched_start", "Scheduled occupied start (1 scan)", "", "BV", share="zg.sched_start")
    p.blk("SingleShot", [sched], out=sched_rise, label="scheduled start pulse")
    wo = p.out("wu_max", "Longest required warm-up time", "min", share="zg.wu_max")
    p.xfer(wu_max, out=wo, label="wu max out")
    co = p.out("cd_max", "Longest required cooldown time", "min", share="zg.cd_max")
    p.xfer(cd_max, out=co, label="cd max out")
    mt = p.par("maint", "Zone group in maintenance mode (operator switch, 5.1.12.2.a)", "", 0, kind="BV")
    alarm_channel(p, "fz_", fz_l, 3, "Freeze-protection setback (L3)", never_suppress=True, maint=mt)
    # --- 5.4.5 override switches
    for key, desc, kd in ZG_OVERRIDES:
        sw_ = p.par(key, f"Zone group override: {desc}", "", 0, kind=kd, share=f"zg.{key}")
        prev = self_hold(p, f"{key}_prev", f"previous {key}", "", kd)
        d = p.sub(sw_, prev, label=f"{key} - previous")
        same = p.blk("Within", ["0.5", d, "-0.5"], label=f"{key} unchanged")
        chg = p.out(f"{key}_chg", f"Zone group override '{key}' changed (1 scan)", "", "BV", share=f"zg.{key}_chg")
        p.xfer("!" + same, out=chg, label=f"{key} changed")
        p.xfer(sw_, out=prev, label=f"{key} store previous (last)")
    return p


def prog_zone_group_member(reg):
    """Per-zone contributions to its zone group (5.4.6) and the zone's warm-up / cooldown time calculation (5.4.6.2/.3).
    Runs in the zone's controller. INs are zone-area shared names; OUTs are `zgm.*` and are mirrored into the zone
    group program's slot inputs (cross-controller mirror = hand step, CONVENTIONS section 3)."""
    p = Prog(reg, "g36_zone_group_member", "G36 5.4 zone-group member contributions + optimal start time (per zone)")
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=21)
    uh = p.inp("uh", "Zone unoccupied heating setpoint", C, share="zone.un_htg", default=16, note="Table 3.1.1.1 VAV default")
    uc = p.inp("uc", "Zone unoccupied cooling setpoint", C, share="zone.un_clg", default=32, note="Table 3.1.1.1 VAV default")
    oh = p.inp("oh", "Zone occupied heating setpoint incl. local adjustment", C, share="zone.occ_htg_act", default=21)
    oc = p.inp("oc", "Zone occupied cooling setpoint incl. local adjustment", C, share="zone.occ_clg_act", default=24)
    win = p.inp("win", "Zone window switch (1 = open)", "", "BV", 0, share="zone.win_open")
    ovr = p.inp("ovr", "Zone local override active (timer nonzero)", "", "BV", 0, share="zone.ovr_active")
    oat = p.inp("oat", "Global outdoor air temperature (5.1.5.2)", C, share="site.oat_global", default=10)
    f_wu = p.inp("f_wu", "Zone group warm-up", "", "BV", 0, share="zg.f_wu")
    f_cd = p.inp("f_cd", "Zone group cooldown", "", "BV", 0, share="zg.f_cd")
    sb_rel = p.inp("sb_rel", "Setback/setup release margin", "K", "AV", 1, share="zg.sb_rel")
    fz_on = p.inp("fz_on", "Freeze setback threshold", C, "AV", 4, share="zg.fz_on")
    fz_off = p.inp("fz_off", "Freeze setback release", C, "AV", 7, share="zg.fz_off")
    en = p.par("en", "Zone is a member of the zone group", "", 1, kind="BV")
    # contributions
    o = lambda k, nm, u="", kind="BV": p.out(k, nm, u, kind)
    below = o("c_below", "Below unoccupied heating SP")
    p.and_(en, lt(p, tz, uh, label="Tz < unocc htg"), out=below, label="below flag")
    sbclr = o("c_sbclr", "Not yet above unocc htg SP + margin")
    p.and_(en, le(p, tz, p.add(uh, sb_rel, label="uh + margin"), label="Tz <= uh + margin"), out=sbclr, label="not cleared (setback)")
    fzb = o("c_fzb", "Below freeze-protection limit")
    p.and_(en, lt(p, tz, fz_on, label="Tz < 4"), out=fzb, label="freeze flag")
    fzclr = o("c_fzclr", "Not above freeze release")
    p.and_(en, le(p, tz, fz_off, label="Tz <= 7"), out=fzclr, label="freeze not cleared")
    suval = o("c_suval", "Valid for setup (member, window closed)")
    p.and_(en, "!" + win, out=suval, label="setup valid")
    suab = o("c_suab", "Above unoccupied cooling SP (window closed)")
    p.and_(suval, gt(p, tz, uc, label="Tz > unocc clg"), out=suab, label="above flag")
    suclr = o("c_suclr", "Not yet below unocc clg SP - margin")
    p.and_(suval, ge(p, tz, p.sub(uc, sb_rel, label="uc - margin"), label="Tz >= uc - margin"), out=suclr, label="not cleared (setup)")
    tzen = o("c_tz_en", "Tz x member", C, "AV")
    p.mul(tz, en, out=tzen, label="Tz x member")
    uhen = o("c_uh_en", "Unocc heating SP x member", C, "AV")
    p.mul(uh, en, out=uhen, label="uh x member")
    tzsu = o("c_tz_su", "Tz x setup-valid", C, "AV")
    p.mul(tz, suval, out=tzsu, label="Tz x setup valid")
    ucsu = o("c_uc_su", "Unocc cooling SP x setup-valid", C, "AV")
    p.mul(uc, suval, out=ucsu, label="uc x setup valid")
    ovrr = o("c_ovr", "Local override timer nonzero")
    p.and_(en, ovr, out=ovrr, label="override running")
    # optimal start time (5.4.6.2/.3): t = M [min/K] x deficit x F(OAT); window-open zones ignored
    mw = p.par("m_wu", "Warm-up mass/capacity factor", "min/K", 15, note="manual, or self-tuned when tuning switch is on")
    mc = p.par("m_cd", "Cooldown mass/capacity factor", "min/K", 15, note="manual, or self-tuned when tuning switch is on")
    dtr = p.par("dt_ref", "Reference indoor-outdoor temperature difference", "K", 20)
    fmin = p.par("f_min", "Outdoor factor minimum", "", 0.5)
    fmax = p.par("f_max", "Outdoor factor maximum", "", 2.0)
    tune = p.par("tune", "Self-tuning on (1) / off (0)", "", 0, kind="BV")
    stp = p.par("tune_step", "Self-tuning step", "%", 10)
    mmin = p.par("m_lo", "Mass factor lower limit", "min/K", 2)
    mmax = p.par("m_hi", "Mass factor upper limit", "min/K", 60)
    early = p.par("early_min", "Reached-early margin for tuning down", "min", 15)
    tol = p.par("reach_tol", "Setpoint reached tolerance", "K", 0.2)
    defw = p.mx(p.sub(oh, tz, label="oh - Tz"), "0", label="warm-up deficit")
    fw = p.hll(fmax, p.div(p.sub(oh, oat, label="oh - OAT"), dtr, label="(oh-OAT)/ref"), fmin, label="warm-up outdoor factor")
    defc = p.mx(p.sub(tz, oc, label="Tz - oc"), "0", label="cooldown excess")
    fc = p.hll(fmax, p.div(p.sub(oat, oc, label="OAT - oc"), dtr, label="(OAT-oc)/ref"), fmin, label="cooldown outdoor factor")
    ok_ = p.and_(en, "!" + win, label="member and window closed")
    wut = p.out("wu_min", "Required warm-up time", "min")
    p.mul(p.mul(p.mul(mw, defw, label="M x deficit"), fw, label="x factor"), ok_, out=wut, label="warm-up time")
    cdt = p.out("cd_min", "Required cooldown time", "min")
    p.mul(p.mul(p.mul(mc, defc, label="M x excess"), fc, label="x factor"), ok_, out=cdt, label="cooldown time")
    # self tuning (switchable): when the mode ends (scheduled occupied start)
    for tag, f, m, target_hit in (("wu", f_wu, mw, ge(p, tz, p.sub(oh, tol, label="oh - tol"), label="Tz >= oh - tol")),
                                  ("cd", f_cd, mc, le(p, tz, p.add(oc, tol, label="oc + tol"), label="Tz <= oc + tol"))):
        prevf = self_hold(p, f"{tag}_prev", f"{tag} mode previous scan", "", "BV")
        hit = self_hold(p, f"{tag}_hit", f"{tag} reached setpoint during mode", "", "BV")
        base = self_hold(p, f"{tag}_base", f"{tag} runtime baseline", "h")
        rt = self_hold(p, f"{tag}_rt", f"{tag} time since reached (h, total)", "h")
        ended = p.and_(prevf, "!" + f, tune, label=f"{tag} mode ended (tuning)")
        early_min = p.mul(p.sub(rt, base, label=f"{tag} hours since reached"), "60", label=f"{tag} minutes since reached")
        up = p.and_(ended, "!" + hit, label=f"{tag} missed target -> raise M")
        dn = p.and_(ended, hit, gt(p, early_min, early, label=f"{tag} reached early"), label=f"{tag} reached early -> lower M")
        f_up = p.add("1", p.div(stp, "100", label=f"{tag} step/100"), label=f"{tag} 1+step")
        f_dn = p.sub("1", p.div(stp, "100", label=f"{tag} step/100 b"), label=f"{tag} 1-step")
        newm = p.sw(up, p.mul(m, f_up, label=f"{tag} M up"), p.sw(dn, p.mul(m, f_dn, label=f"{tag} M down"), m, label=f"{tag} keep"),
                    label=f"{tag} new M")
        p.hll(mmax, newm, mmin, out=m, label=f"{tag} M clamped")
        # reached-setpoint latch: reset two scans after the mode ended so 'ended' still sees it
        p.latch(p.and_(f, target_hit, label=f"{tag} hit now"), p.and_("!" + f, "!" + prevf, label=f"{tag} mode idle"), out=hit,
                label=f"{tag} reached latch")
        p.blk("Runtime", [p.and_(f, hit, label=f"{tag} reached and active")], out=rt, label=f"{tag} time since reached (h)")
        p.sw(hit, base, rt, out=base, label=f"{tag} baseline follows until reached")
        p.xfer(f, out=prevf, label=f"{tag} store previous (last)")
    return p


# ===================================================================================================
# remaining program builders
# ===================================================================================================
def prog_oat_global(reg, n=4):
    p = Prog(reg, "g36_oat_global", f"G36 5.1.5 outdoor air temperature validity and averaging ({n} sensors)")
    oat_global(p, n)
    return p


def prog_sp_change_suppress(reg):
    """5.1.20: zone alarms (18 min/K, max 120 min) and cooling / heating requests (9 min/K, max 30 min)."""
    p = Prog(reg, "g36_sp_change_suppress", "G36 5.1.20 time-based suppression after a setpoint change")
    tz = p.inp("tz", "Zone temperature", C, share="zone.Tz", default=21)
    tc = p.inp("tclg", "Zone cooling setpoint", C, share="zone.Tclg", default=24)
    th = p.inp("thtg", "Zone heating setpoint", C, share="zone.Thtg", default=21)
    ac = sp_change_suppress(p, "ac_", tc, tz, 18, 120)
    ah = sp_change_suppress(p, "ah_", th, tz, 18, 120)
    rc = sp_change_suppress(p, "rc_", tc, tz, 9, 30)
    rh = sp_change_suppress(p, "rh_", th, tz, 9, 30)
    a = p.out("sup_alarm", "Zone temperature alarms suppressed (setpoint change)", "", "BV", share="zone.sup_alarm")
    p.or_(ac, ah, out=a, label="zone alarm suppression")
    rc_ = p.out("sup_clg_req", "Cooling requests suppressed (setpoint change)", "", "BV", share="zone.sup_clg_req")
    p.xfer(rc, out=rc_, label="cooling request suppression")
    rh_ = p.out("sup_htg_req", "Heating requests suppressed (setpoint change)", "", "BV", share="zone.sup_htg_req")
    p.xfer(rh, out=rh_, label="heating request suppression")
    return p


def prog_alarm_conventions(reg):
    """Template: one alarm channel per level, an analog alarm with percent exit hysteresis, maintenance mode with the daily
    Level 3 reminder, SystemOK and the hierarchical suppression flags (5.1.12, 5.1.19)."""
    p = Prog(reg, "g36_alarm_conventions", "G36 5.1.12 / 5.1.19 alarm conventions, SystemOK and hierarchical suppression")
    maint = p.inp("maint", "Equipment in maintenance mode", "", "BV", 0)
    tod = p.inp("tod_h", "Time of day", "h", "AV", 0, share="site.tod_h")
    ahu_ok = p.inp("ahu_ok", "AHU SystemOK", "", "BV", 1, share="ahu.system_ok")
    box_ok = p.inp("box_ok", "Terminal unit SystemOK", "", "BV", 1, share="zone.system_ok")
    hw_ok = p.inp("hw_ok", "Hot-water plant SystemOK", "", "BV", 1, share="hw.system_ok")
    chw_ok = p.inp("chw_ok", "Chilled-water plant SystemOK", "", "BV", 1, share="chw.system_ok")
    s_all, s_high, s_low = hier_suppress(p, "hs_", ahu_ok=ahu_ok, box_ok=box_ok, hw_ok=hw_ok, chw_ok=chw_ok)
    for nm, s in (("sup_all", s_all), ("sup_high", s_high), ("sup_low", s_low)):
        o = p.out(nm, {"sup_all": "Suppress all load alarms (air-side not OK)", "sup_high": "Suppress high-temperature alarms",
                       "sup_low": "Suppress low-temperature alarms"}[nm], "", "BV", share=f"alm.{nm}")
        p.xfer(s, out=o, label=nm)
    for lv in (1, 2, 3, 4):
        c = p.inp(f"c{lv}", f"Level {lv} test condition", "", "BV", 0)
        alarm_channel(p, f"l{lv}_", c, lv, f"Level {lv} test", suppress=s_all, maint=maint)
    x = p.inp("x", "Analog value under alarm", "", "AV", 0)
    thr = p.par("thr", "High alarm threshold", "", 100)
    pct = p.par("pct", "Exit hysteresis, percent of limit", "%", 0)
    hi = alarm_cmp_high(p, "an_", x, thr, pct)
    alarm_channel(p, "an_", hi, 4, "Analog high", suppress=s_high, maint=maint)
    rem = maintenance_mode(p, "mm_", maint, tod)
    alarm_channel(p, "mm_", rem, 3, "Maintenance mode reminder", never_suppress=True, post_min=0)
    pr = p.inp("sys_proven", "System proven ON", "", "BV", 0)
    at = p.inp("sys_atsp", "System achieving setpoint", "", "BV", 0)
    rd = p.inp("sys_ready", "System ready and able to serve its load", "", "BV", 1)
    ca = p.inp("sys_alm", "Component alarm (Level 1-3)", "", "BV", 0)
    ok = system_ok(p, "so_", pr, at, rd, [ca])
    o = p.out("system_ok", "SystemOK of this system", "", "BV", share="alm.system_ok")
    p.xfer(ok, out=o, label="SystemOK out")
    return p


def prog_loop_conventions(reg):
    """Template of the 5.1.2-5.1.4/5.1.9 loop conventions: enable by system status, neutral start, 25 %/min output limit."""
    p = Prog(reg, "g36_loop_conventions", "G36 5.1.2-5.1.9 control loop conventions (template)")
    en = p.inp("enable", "Loop enable (status of the controlled system)", "", "BV", 0)
    m = p.inp("meas", "Measured value", "", "AV", 0)
    r = p.inp("req", "Required value", "", "AV", 0)
    kp = p.par("kp", "Proportional gain", "%/unit", 2)
    ki = p.par("ki", "Integral gain", "%/min/unit", 1)
    out = loop_pi(p, "lp_", en, m, r, kp, ki)
    raw = p.out("out_raw", "Loop output before the rate limiter", "%")
    p.xfer(out, out=raw, label="loop output (unlimited)")
    o = p.out("out", "Loop output (rate limited)", "%")
    rl = rate_limit(p, "rl_", out, 25)
    p.xfer(rl, out=o, label="loop output")
    return p


def prog_equip_proof(reg):
    p = Prog(reg, "g36_equip_proof", "G36 5.1.6 / 5.1.15.5 proof, fan-pump fault and hand operation, boiler fault")
    cmd = p.inp("cmd", "Equipment command", "", "BV", 0)
    sts = p.inp("sts", "Equipment status", "", "BV", 0)
    pon, poff, fault, hand = equip_proof(p, "eq_", cmd, sts)
    for k, nm, v in (("proven_on", "Proven ON", pon), ("proven_off", "Proven OFF", poff)):
        o = p.out(k, nm, "", "BV")
        p.xfer(v, out=o, label=nm)
    mt = p.inp("maint", "Equipment in maintenance mode (5.1.12.2.a)", "", "BV", 0)
    alarm_channel(p, "f_", fault, 2, "Fan/pump fault", never_suppress=True, maint=mt)
    alarm_channel(p, "h_", hand, 4, "Fan/pump hand operation", never_suppress=True, maint=mt)
    safety = p.inp("safety", "Boiler safety shutdown", "", "BV", 0)
    lwt = p.inp("lwt", "Boiler leaving water temperature", C, "AV", 80)
    sp = p.inp("sp", "Boiler leaving water setpoint", C, "AV", 80)
    dtb = p.inp("dtb", "Boiler delta-T (supply - return)", "K", "AV", 10)
    vcmd = p.inp("vcmd", "Boiler isolation valve open command", "", "BV", 0)
    vfb = p.inp("vfb", "Boiler isolation valve open feedback", "", "BV", 0)
    bf = boiler_fault(p, "bf_", safety=safety, lwt=lwt, sp=sp, dt_boiler=dtb, valve_cmd=vcmd, valve_open_fb=vfb)
    o = p.out("boiler_fault", "Boiler fault (5.1.15.5.b.1.iii)", "", "BV")
    p.xfer(bf, out=o, label="boiler fault out")
    return p


def prog_vfd_min_speed(reg):
    p = Prog(reg, "g36_vfd_min_speed", "G36 5.1.13.2 VFD minimum speed supervision")
    sw_min = p.par("sw_min", "Minimum speed (software point)", "%", 20)
    drv = p.inp("drive_min", "Drive active minimum speed (network read)", "%", "AV", 20)
    wv, trig, cond = vfd_min_speed_check(p, "vm_", sw_min, drv)
    o = p.out("write_val", "Minimum speed to write back to the drive", "%")
    p.xfer(wv, out=o, label="write value")
    t = p.out("write_trig", "Write-back trigger (1 scan per mismatch read)", "", "BV")
    p.xfer(trig, out=t, label="write trigger")
    mt = p.inp("maint", "Equipment in maintenance mode (5.1.12.2.a)", "", "BV", 0)
    alarm_channel(p, "vm_", cond, 4, "VFD minimum speed changed at drive", maint=mt)
    spd = p.inp("speed_cmd", "Speed command from the sequence", "%", "AV", 0)
    lim = vfd_decel(p, "dc_", spd)
    o2 = p.out("speed_out", "Speed command to the drive (deceleration limited)", "%")
    p.xfer(lim, out=o2, label="speed out")
    return p


def prog_econ_high_limit(reg):
    p = Prog(reg, "g36_econ_high_limit", "G36 5.1.17 economizer high limits")
    toa = p.inp("toa", "Outdoor air temperature", C, share="ahu.oat", default=15)
    tra = p.inp("tra", "Return air temperature", C, share="ahu.rat", default=22)
    hoa = p.inp("hoa", "Outdoor air enthalpy", "kJ/kg", "AV", 40)
    hra = p.inp("hra", "Return air enthalpy", "kJ/kg", "AV", 50)
    code = p.par("code", "Energy standard (1 = ASHRAE 90.1-2019, 2 = Title 24-2019)", "", 1)
    dev = p.par("dev", "High-limit device (1 fixed DB, 2 diff DB, 3 fixed enth+DB, 4 diff enth+DB)", "", 1)
    czn = p.par("cz_num", "Climate zone number (ASHRAE 1-8, Title 24 1-16)", "", 5)
    czl = p.par("cz_let", "ASHRAE moisture letter (1 = a, 2 = b, 3 = c, 0 for zones 7-8)", "", 2)
    off, err, fixed, offs = econ_high_limit(p, "hl_", toa, tra, hoa, hra, code, dev, czn, czl)
    return p


def lead_standby_continuous(p, ns, *, run_req, sts1, sts2, stg1, stg2, dow, tod_h):
    """5.1.15.4.b: equipment that runs continuously. At an adjustable day of week and time the lead and standby positions
    switch (based on Staging Runtime): the standby is started and proven ON first, then the former lead is shut off.
    Returns (cmd1, cmd2, lead_is_1)."""
    sd = P(p, f"{ns}swap_dow", "Lead/standby swap day of week (1 = Sunday)", "", 3)
    sh = P(p, f"{ns}swap_h", "Lead/standby swap time of day", "h", 10)
    L = p.out(f"{ns}L", "Equipment 1 is the lead (initial value 1)", "", "BV", default=1)
    pend = self_hold(p, f"{ns}pend", f"{ns}swap pending (standby starting)", "", "BV")
    tm = p.and_(p.blk("Within", [sd, dow, sd], label=f"{ns}dow == swap day"),
                ge(p, tod_h, sh, label=f"{ns}time >= swap time"), label=f"{ns}swap time reached")
    ev = rising(p, tm, label=f"{ns}swap time event")
    lead_h = p.sw(L, stg1, stg2, label=f"{ns}lead staging hours")
    stby_h = p.sw(L, stg2, stg1, label=f"{ns}standby staging hours")
    need = gt(p, lead_h, stby_h, label=f"{ns}lead has more hours")
    sb_sts = p.sw(L, sts2, sts1, label=f"{ns}standby status", kind="BV")
    flip = p.and_(pend, sb_sts, label=f"{ns}standby proven: swap now")
    p.sw(flip, "!" + L, L, out=L, label=f"{ns}lead position")
    p.latch(p.and_(ev, need, run_req, label=f"{ns}start swap"), flip, out=pend, label=f"{ns}swap pending")
    c1 = p.out(f"{ns}c1", "Equipment 1 start command", "", "BV")
    p.and_(run_req, p.or_(L, pend), out=c1, label=f"{ns}command 1")
    c2 = p.out(f"{ns}c2", "Equipment 2 start command", "", "BV")
    p.and_(run_req, p.or_("!" + L, pend), out=c2, label=f"{ns}command 2")
    return c1, c2, L


def prog_lead_standby(reg):
    p = Prog(reg, "g36_lead_standby", "G36 5.1.15.4.b lead/standby for continuously running equipment (2 devices)")
    run = p.inp("run_req", "Plant requires the equipment", "", "BV", 0)
    s1 = p.inp("sts1", "Equipment 1 status", "", "BV", 0)
    s2 = p.inp("sts2", "Equipment 2 status", "", "BV", 0)
    dow = p.inp("dow", "Day of week (1 = Sunday)", "", "AV", 1, share="site.dow")
    tod = p.inp("tod_h", "Time of day", "h", "AV", 0, share="site.tod_h")
    hrs = []
    for i, s_ in ((1, s1), (2, s2)):
        life = p.blk("Runtime", [s_], label=f"lifetime runtime {i}")
        rst = p.inp(f"rst{i}", f"Reset Staging Runtime {i}", "", "BV", 0)
        base = self_hold(p, f"base{i}", f"staging baseline {i}", "h")
        stg = p.out(f"stg{i}", f"Staging Runtime {i}", "h")
        p.sub(life, base, out=stg, label=f"staging runtime {i}")
        p.sw(rst, life, base, out=base, label=f"baseline {i} reset")
        hrs.append(stg)
    lead_standby_continuous(p, "ls_", run_req=run, sts1=s1, sts2=s2, stg1=hrs[0], stg2=hrs[1], dow=dow, tod_h=tod)
    return p


# ===================================================================================================
def build_general(reg=None, av_base=100, bv_base=100, n_zones=8, oat_sensors=4):
    """Build every program of this area into one Registry. Returns (reg, {key: Prog})."""
    reg = reg or Registry(av_base, bv_base)
    progs = {}
    progs["trim_respond"] = prog_trim_respond_generic(reg)
    progs["request_channel"] = prog_request_channel(reg)
    progs["zone_group"] = prog_zone_group(reg, n_zones)
    progs["zone_group_member"] = prog_zone_group_member(reg)
    progs["staging_pump2"] = prog_staging(reg, 2, "pump")
    progs["staging_boiler2"] = prog_staging(reg, 2, "boiler")
    progs["lead_standby"] = prog_lead_standby(reg)
    progs["oat_global"] = prog_oat_global(reg, oat_sensors)
    progs["sp_change_suppress"] = prog_sp_change_suppress(reg)
    progs["alarm_conventions"] = prog_alarm_conventions(reg)
    progs["loop_conventions"] = prog_loop_conventions(reg)
    progs["equip_proof"] = prog_equip_proof(reg)
    progs["vfd_min_speed"] = prog_vfd_min_speed(reg)
    progs["econ_high_limit"] = prog_econ_high_limit(reg)
    return reg, progs
