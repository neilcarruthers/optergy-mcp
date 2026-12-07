"""
prog_hwplant - ASHRAE Guideline 36-2021 Section 5.21 Hot Water Plant, written FROM THE STANDARD (clause by clause).

Programs (all offline; nothing here connects to a controller):
  g36hw_enable    5.21.2 plant enable/disable + lockout, 5.21.4 HWST Trim & Respond reset (+ hybrid setpoints)
  g36hw_staging   5.21.3 Qrequired, B-STAGEMIN, stage tables, availability, stage up/down, boiler lead/lag,
                  boiler isolation valve / dedicated pump / enable sequencing, min-flow setpoint (5.21.8.1)
  g36hw_pumps     5.21.6 primary and 5.21.7 secondary pumps: lead/lag, enable, staging, DP speed control
  g36hw_bypass    5.21.5 condensation control + 5.21.8 minimum flow bypass valve
  g36hw_alarms    5.21.10 alarms + 5.1.15.5 pump/boiler fault and hand-operation detection
  g36hw_monitor   5.21.9 performance monitoring (instantaneous plant/boiler load, gas use, efficiency, totals)
  g36hw_afdd      5.21.11 automatic fault detection and diagnostics (FC#1-#14)

Units: SI (degC, K, kPa, L/s, kW, %, s). IP values of the standard are converted exactly (see constants below).
Idioms: tools/programs.py and ../CONVENTIONS.md (PID E = FB - SP, Out = 50 + Kp*E + I; Ki gated to 0 when off;
self-feedback = one-scan lag, intentional).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from g36lib import Registry, Prog  # noqa: E402
import prog_general as _G  # noqa: E402

# ------------------------------------------------------------------------------------------------
# Unit conversions (exact), IP value of the standard -> SI
# ------------------------------------------------------------------------------------------------
K_PER_F = 5.0 / 9.0
GPM_TO_LS = 0.0630902
KBTUH_TO_KW = 0.29307107
PSI_TO_KPA = 6.894757


def dF(x):
    """temperature DIFFERENCE in F -> K"""
    return round(x * K_PER_F, 4)


def F2C(x):
    """absolute temperature F -> degC"""
    return round((x - 32.0) * K_PER_F, 4)


def psi(x):
    return round(x * PSI_TO_KPA, 3)


# Qrequired = 0.49 * FLOW[gpm] * dT[F] kBtu/h   ->   KQ * FLOW[L/s] * dT[K]  kW
KQ = 0.49 * 1.8 * KBTUH_TO_KW / GPM_TO_LS
KQS = repr(round(KQ, 5))           # block constant text
GAS_BTU_PER_FT3 = 1000.0           # 5.21.9.2 default
# 1000 Btu/ft3 -> kW per (m3/h):  1000 Btu = 1055.056 kJ ; 1 ft3 = 0.0283168 m3
GAS_KW_PER_M3H = GAS_BTU_PER_FT3 * 1.055056 / 0.0283168 / 3600.0

MAXB = 4          # boilers (total) supported
MAXP = 4          # pumps per group supported
NSTG = MAXB       # stages (equal boilers per group: stage = number of boilers)
C = "C"


class Reg(Registry):
    """Registry with a configurable AV ceiling (Proton create dialog clamps at 1999; P864 DDC AV range is 1-5000)."""

    def __init__(self, av_base, bv_base, av_max=4999):
        super().__init__(av_base, bv_base)
        self.av_max = av_max

    def alloc(self, kind):
        n = self.next[kind]
        self.next[kind] += 1
        if kind == "AV" and n > self.av_max:
            raise RuntimeError(f"AV instance {n} > {self.av_max}")
        return n


# ------------------------------------------------------------------------------------------------
# Generic helper blocks (additive; this module only)
# ------------------------------------------------------------------------------------------------
def SH(key):
    return "hw." + key


def eqc(p, x, c, **k):
    """x == c for integer-valued x (Within c-0.5 .. c+0.5)"""
    return p.blk("Within", [repr(c + 0.5), x, repr(c - 0.5)], **k)


def hmax(p, *xs, **k):
    acc = xs[0]
    for x in xs[1:]:
        acc = p.mx(acc, x, **k)
    return acc


def hmin(p, *xs, **k):
    acc = xs[0]
    for x in xs[1:]:
        acc = p.mn(acc, x, **k)
    return acc


def mux(p, idx, vals, default="0", label="mux", kind=None):
    """vals[k-1] when idx == k (k = 1..n), else default."""
    acc = default
    for k in range(len(vals), 0, -1):
        acc = p.sw(eqc(p, idx, k, label=f"{label} idx=={k}"), vals[k - 1], acc, label=f"{label} sel{k}", kind=kind)
    return acc


def gti(p, a, b, **k):
    """a > b for integer-valued a, b (no Comparator hold band at equality)"""
    return p.cmp(p.sub(a, b), "0.5", **k)


def gei(p, a, b, **k):
    """a >= b for integer-valued a, b"""
    return p.cmp(p.sub(a, b), "-0.5", **k)


def sbv(p, key, name, unit="", default=0):
    """scratch BV with a chosen key (for self-referencing outputs)"""
    return p._pt("scr", key, name, unit, default, "BV")


def sav(p, key, name, unit="", default=0):
    return p._pt("scr", key, name, unit, default, "AV")


def pulse_gen(p, key, period, gate=None, label="pulse"):
    """one-scan pulse every `period` s while gate is true (DOM on its own inverted output; one-scan lag intended)."""
    pls = sbv(p, key, f"{label} (1 scan every period)")
    inp = p.and_("!" + pls, gate, label=f"{label} gate") if gate else "!" + pls
    p.dom(period, inp, out=pls, label=label)
    return pls


def latch_bv(p, s, r, key, name, share=None, label=None):
    o = p.out(key, name, "", "BV", share=share) if share else sbv(p, key, name)
    p.latch(s, r, out=o, label=label or name)
    return o


def trim_respond(p, ns, *, device, R, out, sp0, spmin, spmax, trim, res, resmax, td, t, ign, cmd=None):
    """G36 5.1.14.4 Trim & Respond.  Integration decision (INTEGRATION.md D4): the single T&R implementation of the
    library is the general area's macro `prog_general.trim_respond`; this is a thin adapter. All arguments are points
    or constants (text); `out` is the (already declared) setpoint point. `device` is the proven-ON status of the
    associated device (also used as its start command, this plant has no separate command for it).
    Returns the 'T&R active' point."""
    return _G.trim_respond(p, ns, R=R, out=out, out_key=None, out_name=None, unit="", dev_cmd=(cmd if cmd is not None else device), dev_sts=device,
                           sp0=sp0, spmin=spmin, spmax=spmax, trim=trim, res=res, resmax=resmax, td=td, t=t, ign=ign)[1]


def roll_avg(p, ns, x, period, n, unit="", pls=None):
    """n-sample rolling average (sample every `period` s): shift register of Switch blocks (oldest first).
    `pls` = shared sample pulse (else one is generated)."""
    if pls is None:
        pls = pulse_gen(p, f"{ns}pls", period, label=f"{ns}sample pulse")
    slots = [sav(p, f"{ns}s{k}", f"{ns}sample {k}", unit) for k in range(1, n + 1)]
    for k in range(n, 0, -1):                       # oldest first so each slot reads its neighbour's OLD value
        src = x if k == 1 else slots[k - 2]
        p.sw(pls, src, slots[k - 1], out=slots[k - 1], label=f"{ns}slot {k}")
    tot = p.add(*slots, label=f"{ns}sum") if n >= 2 else slots[0]
    return p.div(tot, repr(float(n)), label=f"{ns}rolling average")


def rank_order(p, ns, items, valid=None, grp=None, cls=None):
    """Lead/lag rank (5.1.15.3 with the 5.1.15.5 exceptions): within each group (same grp value) order by class
    (smaller first: hand-operated, healthy-on, healthy-off, faulted ...), then Staging Runtime hours (smaller
    first), ties by index.  items = staging-runtime hour points; valid/grp/cls = lists of points (None = all
    valid / one group / one class).  Returns a list of AV points: rank 0 = lead.
    Integer class and hour differences are compared with a half-unit margin so equality never relies on the
    Comparator hold band."""
    n = len(items)
    before, sg = {}, {}
    for i in range(n):
        for j in range(i):
            dh = p.sub(items[j], items[i], label=f"{ns}h{j+1}-h{i+1}")
            hgt = p.cmp(dh, "0.0005", label=f"{ns}h{j+1} > h{i+1}")
            if cls is not None:
                dc = p.sub(cls[i], cls[j], label=f"{ns}cls{i+1}-cls{j+1}")
                lt = p.cmp(dc, "0.5", label=f"{ns}cls{j+1}<cls{i+1}")
                gt = p.cmp("-0.5", dc, label=f"{ns}cls{j+1}>cls{i+1}")
                tie = p.and_("!" + gt, "!" + hgt, label=f"{ns}tie-> {j+1} first")
                before[(j, i)] = p.or_(lt, tie, label=f"{ns}{j+1} before {i+1}")
            else:
                before[(j, i)] = p.and_("!" + hgt, "!" + hgt, label=f"{ns}{j+1} before {i+1}")
            if grp is not None:
                x = p.xor(grp[j], grp[i], label=f"{ns}grp differ {j+1},{i+1}")
                sg[(j, i)] = p.and_(valid[j], valid[i], "!" + x, label=f"{ns}same group {j+1},{i+1}")
            elif valid is not None:
                sg[(j, i)] = p.and_(valid[j], valid[i], label=f"{ns}both valid {j+1},{i+1}")
            else:
                sg[(j, i)] = "1"
    ranks = []
    for i in range(n):
        terms = []
        for j in range(n):
            if j == i:
                continue
            if j < i:
                terms.append(p.and_(sg[(j, i)], before[(j, i)], label=f"{ns}{j+1} ahead of {i+1}"))
            else:
                terms.append(p.and_(sg[(i, j)], "!" + before[(i, j)], label=f"{ns}{j+1} ahead of {i+1}"))
        ranks.append(p.add(*terms, label=f"{ns}rank of {i+1}") if len(terms) > 1 else terms[0])
    return ranks


def stg_runtime(p, ns, i, running, reset):
    """Lifetime runtime (Runtime block, h) and operator-resettable Staging Runtime (5.1.15.2): offset latches the
    lifetime value on `reset`.  Returns (lifetime, staging)."""
    life = p.blk("Runtime", [running], label=f"{ns}{i} lifetime runtime", unit="h")
    off = sav(p, f"{ns}off{i}", f"{ns}{i} staging runtime offset", "h")
    p.sw(reset, life, off, out=off, label=f"{ns}{i} offset latch on reset")
    stg = p.sub(life, off, label=f"{ns}{i} staging runtime", unit="h")
    return life, stg


_NAMES = {}          # shared key -> best (first real) object name, collected by a dry build so every declaration agrees


def _nm(key, name):
    if name != "n":
        _NAMES.setdefault(key, name)
    return _NAMES.get(key, name)


def _decl(p):
    return p.__dict__.setdefault("_hw_decl", {})


def par(p, key, name, unit, default, shared=True, kind="AV", note=""):
    d = _decl(p)
    if shared and key in d:
        return d[key]                  # already declared in this program (one tag per point per program)
    pid = p.par(key, _nm(key, name) if shared else name, unit, default, kind=kind, note=note, share=SH(key) if shared else None)
    if shared:
        d[key] = pid
    return pid


def inp(p, key, name, unit="", default=0, kind="AV", shared=True, note=""):
    d = _decl(p)
    if shared and key in d:
        return d[key]
    pid = p.inp(key, _nm(key, name) if shared else name, unit, kind=kind, default=default, share=SH(key) if shared else None, note=note)
    if shared:
        d[key] = pid
    return pid


def outp(p, key, name, unit="", kind="AV", default=0, shared=True, note=""):
    d = _decl(p)
    if shared and key in d:
        return d[key]
    pid = p.out(key, _nm(key, name) if shared else name, unit, kind=kind, share=SH(key) if shared else None, default=default, note=note)
    if shared:
        d[key] = pid
    return pid


# ================================================================================================
# P0  g36hw_requests : sums the hot-water requests of the AHUs and reheat boxes (VAV / AHU areas) into the plant inputs
# ================================================================================================
NSLOT = 16


def prog_requests(reg, base=5000):
    p = Prog(reg, "g36hw_requests", "G36 hot water plant request summation (AHU and zone requests -> plant)")
    p.seq = base
    rr, rp, sec = [], [], []
    for i in range(1, NSLOT + 1):
        rr.append(inp(p, f"rq_reset{i}", f"Hot-Water Reset Requests from load {i} (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw)", "#", 0))
        rp.append(inp(p, f"rq_plant{i}", f"Heating HW Plant Requests from load {i} (AHU ahu.r_hw_plant or box vr.r_hwp)", "#", 0))
        sec.append(par(p, f"rq_sec{i}", f"Load {i} is served by the secondary pumps (primary-secondary)", "", 1, kind="BV"))
    p.new_page("sum")
    p.add(*rr, out=outp(p, "R_reset", "Hot-Water Reset Requests (sum of AHU and zone requests, after Importance-Multiplier)", "#"), label="sum of reset requests")
    p.add(*rp, out=outp(p, "R_plant", "Heating Hot-Water Plant Requests (sum of AHU and zone requests, after Importance-Multiplier)", "#"), label="sum of plant requests")
    p.add(*[p.mul(rp[i], sec[i], label=f"plant request {i+1} on secondary") for i in range(NSLOT)],
          out=outp(p, "R_plant_sec", "Heating HW Plant Requests from loads served by the secondary pumps", "#"), label="sum of secondary-loop plant requests")
    return p


# ================================================================================================
# P1  g36hw_enable : plant configuration, 5.21.2 enable/disable, 5.21.4 HWST reset
# ================================================================================================
def declare_config(p):
    """Plant configuration parameters (owner: g36hw_enable).  Project data of Sections 3.1.8 / 3.2.4 and the
    designer's configuration switches (the standard's bold 'retain ... delete otherwise' notes)."""
    c = {}
    c["n_cond"] = par(p, "n_cond", "Number of condensing boilers (0-4; total with non-condensing <= 4)", "", 2,
                      note="plant type: only condensing / only non-condensing / hybrid follows from the two counts")
    c["n_nc"] = par(p, "n_nc", "Number of non-condensing boilers (0-4)", "", 0)
    c["loop"] = par(p, "cfg_po", "Primary-only plant? (1 = primary-only, 0 = primary-secondary)", "", 1, kind="BV")
    c["ded"] = par(p, "cfg_ded", "Dedicated primary pumps? (1 = pump per boiler, 0 = headered pumps)", "", 0, kind="BV")
    c["pvsd"] = par(p, "cfg_pri_vsd", "Primary pumps variable speed? (1/0)", "", 1, kind="BV")
    c["svsd"] = par(p, "cfg_sec_vsd", "Secondary pumps variable speed? (1/0; primary-secondary only)", "", 1, kind="BV")
    return c


def prog_enable(reg, base=10000):
    p = Prog(reg, "g36hw_enable", "G36 5.21.2 HW plant enable/lockout + 5.21.4 HWST reset")
    p.seq = base
    cfg = declare_config(p)
    # ---- inputs
    oat = p.inp("oat", "Outdoor air temperature", C, default=10, share="site.oat")
    rpl = inp(p, "R_plant", "Heating Hot-Water Plant Requests (sum of AHU and zone requests, after Importance-Multiplier)", "#", 0)
    man = par(p, "man_req", "Manual Heating HW Plant Request (1 = plant enabled on OAT lockout and schedule only; 5.21.2 note)", "", 0, kind="BV")
    sch = par(p, "sched", "Boiler plant enable schedule active (default 24/7; written by the operator schedule)", "", 1, kind="BV")
    rrs = inp(p, "R_reset", "Hot-Water Reset Requests (sum of AHU and zone requests, after Importance-Multiplier)", "#", 0)
    dist = inp(p, "dist_run", "Any HW pump distribution loop pump proven on", "", 0, kind="BV")
    ncrun = inp(p, "nc_run", "Any non-condensing boiler enabled", "", 0, kind="BV")
    # ---- parameters (5.21.2)
    ign = par(p, "ign", "I - ignored Heating HW Plant Requests", "#", 0)
    lot = par(p, "lot", "HW-LOT outdoor lockout temperature (project value; typical 75 F with zone reheat)", C, 23.9)
    hys = par(p, "lot_hys", "Lockout disable hysteresis (1 F)", "K", dF(1))
    offm = par(p, "t_off_min", "Plant minimum disabled time before enable (15 min)", "s", 900)
    onm = par(p, "t_on_min", "Plant minimum enabled time before disable (15 min)", "s", 900)
    r3 = par(p, "t_req_off", "Requests <= I delay before disable (3 min)", "s", 180)
    # ---- 5.21.2.2 / 5.21.2.3
    p.new_page("enable")
    en = p.out("en", "Boiler plant enabled", "", "BV", share=SH("en"))
    off_ok = p.dom(offm, "!" + en, label="5.21.2.2 disabled >= 15 min")
    on_ok = p.dom(onm, en, label="5.21.2.3 enabled >= 15 min")
    reff = p.add(rpl, man, label="requests incl. manual 1")
    call = p.cmp(p.sub(reff, ign, label="R - I"), "0.5", label="5.21.2.2.a R > I")
    oat_ok = p.cmp(lot, oat, label="5.21.2.2.b OAT < HW-LOT")
    oat_hi = p.cmp(oat, p.add(lot, hys, label="LOT + 1 F"), label="5.21.2.3.b OAT > LOT+1F")
    setv = p.and_(off_ok, call, oat_ok, sch, label="enable condition")
    rle = p.dom(r3, "!" + call, label="5.21.2.3.a R <= I for 3 min")
    rst = p.and_(on_ok, p.or_(rle, oat_hi, "!" + sch, label="disable cause"), label="disable condition")
    p.latch(setv, rst, out=en, label="plant enable latch (reset wins)")
    # ---- 5.21.4 HWST reset (T&R)
    p.new_page("hwst_reset")
    hmax_ = par(p, "hwstmax", "HWSTmax highest HW supply temp setpoint (project value)", C, 82.2)
    hmaxc = par(p, "hwstmax_c", "HWSTmax-cond design HWST of condensing boilers (hybrid; project value)", C, 82.2)
    spc = par(p, "spmin_c", "SPmin condensing/hybrid (90 F)", C, F2C(90))
    spn = par(p, "spmin_n", "SPmin non-condensing / hybrid with non-condensing running (155 F)", C, F2C(155))
    td = par(p, "tr_td", "T&R Td (10 min)", "s", 600)
    tt = par(p, "tr_t", "T&R T (5 min)", "s", 300)
    ti = par(p, "tr_i", "T&R I ignored requests (2)", "#", 2)
    trim = par(p, "tr_trim", "T&R SPtrim (-2 F)", "K", -dF(2))
    res = par(p, "tr_res", "T&R SPres (+3 F)", "K", dF(3))
    rmx = par(p, "tr_resmax", "T&R SPres-max (+7 F)", "K", dF(7))
    off = par(p, "cond_off", "Condensing boiler SP offset below plant SP when non-condensing run (10 F)", "K", dF(10))
    sp = p.out("st_sp", "Plant hot water supply temperature setpoint", C, share=SH("st_sp"), default=82.2)
    # SPmin selection: non-condensing-only plant -> 155 F; hybrid -> 155 F while any non-condensing boiler runs
    nn_pos = p.cmp(cfg["n_nc"], "0.5", label="has non-condensing boilers")
    nc_zero = p.cmp("0.5", cfg["n_cond"], label="no condensing boilers")
    use_n = p.and_(nn_pos, p.or_(nc_zero, ncrun, label="NC-only or NC running"), label="SPmin = 155 F?")
    spmin = p.sw(use_n, spn, spc, label="5.21.4.1 / 5.21.4.3.b SPmin")
    trim_respond(p, "hwst_", device=dist, R=rrs, out=sp, sp0=hmax_, spmin=spmin, spmax=hmax_, trim=trim, res=res,
                 resmax=rmx, td=td, t=tt, ign=ti)
    # ---- 5.21.4.2 / .3 boiler setpoints
    p.new_page("boiler_sp")
    lim_c = p.mn(hmaxc, p.sub(sp, off, label="plant SP - 10 F"), label="min(HWSTmax-cond, SP - 10F)")
    sp_c = p.out("sp_cond", "Condensing boiler HWST setpoint", C, share=SH("sp_cond"))
    p.sw(p.and_(nn_pos, ncrun, label="non-condensing running in hybrid"), lim_c, sp, out=sp_c,
         label="5.21.4.2/.3.c condensing boiler setpoint")
    sp_n = p.out("sp_nc", "Non-condensing boiler HWST setpoint", C, share=SH("sp_nc"))
    p.xfer(sp, out=sp_n, label="5.21.4.3.a non-condensing boiler setpoint = plant SP")
    return p


# ================================================================================================
# P2  g36hw_staging : 5.21.3 boiler staging (+ 5.21.8.1 stage minimum flow setpoint, 5.21.10.2 runtime alarm)
# ================================================================================================
def stage_vals(p, nc, nn, ps, tag):
    """Capacity, B-STAGEMIN, design flow sum and HW-MinFlowSP for a boiler set of nc condensing + nn non-condensing
    boilers (equal boilers within a group):
        cap      = sum QbX                                  (5.21.3.9 / QbX of 3.1.8.4)
        B-STAGEMIN = largest B-FiringMinX x cap             (5.21.3.7)
        HW-MinFlowSP = MinFlowRatio x sum HW-DesFlowX       (5.21.8.1.a-b)"""
    hc = p.cmp(nc, "0.5", label=f"{tag} has condensing")
    hn = p.cmp(nn, "0.5", label=f"{tag} has non-condensing")
    cap = p.add(p.mul(nc, ps["qb_c"], label=f"{tag} nc*Qb_c"), p.mul(nn, ps["qb_n"], label=f"{tag} nn*Qb_n"),
                label=f"{tag} capacity QbX sum", unit="kW")
    fm = p.mx(p.sw(hc, ps["fm_c"], "0", label=f"{tag} FiringMin c"), p.sw(hn, ps["fm_n"], "0", label=f"{tag} FiringMin n"),
              label=f"{tag} largest B-FiringMin (%)")
    stmin = p.mul(p.mul(fm, cap, label=f"{tag} FiringMin%*cap"), "0.01", label=f"{tag} B-STAGEMIN", unit="kW")
    ratio = p.mx(p.sw(hc, ps["ratio_c"], "0", label=f"{tag} ratio c"), p.sw(hn, ps["ratio_n"], "0", label=f"{tag} ratio n"),
                 label=f"{tag} MinFlowRatio")
    des = p.add(p.mul(nc, ps["df_c"], label=f"{tag} nc*DesFlow_c"), p.mul(nn, ps["df_n"], label=f"{tag} nn*DesFlow_n"),
                label=f"{tag} sum HW-DesFlowX", unit="L/s")
    fmin = p.mul(ratio, des, label=f"{tag} HW-MinFlowSP", unit="L/s")
    return dict(cap=cap, stmin=stmin, fmin=fmin)


def prog_staging(reg, base=20000):
    p = Prog(reg, "g36hw_staging", "G36 5.21.3 boiler staging and sequencing")
    p.seq = base
    ps = {}
    # ---- plant data (Sections 3.1.8 / 3.2.4; project values, no standard defaults) ---------------
    nc = par(p, "n_cond", "n", "", 2)
    nn = par(p, "n_nc", "n", "", 0)
    po = par(p, "cfg_po", "n", "", 1, kind="BV")
    ps["qb_c"] = par(p, "qb_c", "QbX design output of each condensing boiler (project value)", "kW", 1000)
    ps["fm_c"] = par(p, "fm_c", "B-FiringMinX of condensing boilers, % of full firing rate (project value; 20% = 5:1)", "%", 20)
    ps["df_c"] = par(p, "df_c", "HW-DesFlowX design flow per condensing boiler (project value)", "L/s", 12)
    ps["mf_c"] = par(p, "mf_c", "HW-MinFlowX manufacturer minimum flow per condensing boiler (project value)", "L/s", 3)
    ps["qb_n"] = par(p, "qb_n", "QbX design output of each non-condensing boiler (project value)", "kW", 1000)
    ps["fm_n"] = par(p, "fm_n", "B-FiringMinX of non-condensing boilers, % (project value)", "%", 20)
    ps["df_n"] = par(p, "df_n", "HW-DesFlowX design flow per non-condensing boiler (project value)", "L/s", 12)
    ps["mf_n"] = par(p, "mf_n", "HW-MinFlowX manufacturer minimum flow per non-condensing boiler (project value)", "L/s", 3)
    qsec = par(p, "q_sec", "Qrequired from secondary flow meter? (1 = 5.21.3.6, 0 = primary flow meter 5.21.3.5)", "", 0, kind="BV")
    hbyp = par(p, "has_bypass", "Min-flow bypass valve provided (primary-only)", "", 1, kind="BV")
    # timers / thresholds of 5.21.3.9 (standard defaults)
    t_min = par(p, "t_minrun", "Stage minimum runtime (10 min)", "s", 600)
    t_cu = par(p, "t_c_up", "Condensing efficiency stage-up delay (10 min)", "s", 600)
    t_cd = par(p, "t_c_dn", "Condensing stage-down delays (5 min)", "s", 300)
    t_nu = par(p, "t_n_up", "Non-condensing stage-up delay (10 min)", "s", 600)
    t_nd = par(p, "t_n_dn", "Non-condensing stage-down delay (10 min)", "s", 600)
    t_fs = par(p, "t_fs", "Failsafe delay (15 min)", "s", 900)
    pct_po = par(p, "pct_up_po", "Condensing primary-only stage-up threshold, x B-STAGEMIN (200%)", "x", 2.0)
    pct_vv = par(p, "pct_up_vv", "Condensing var/var and hybrid stage-up threshold, x B-STAGEMIN (150%)", "x", 1.5)
    pct_sd = par(p, "pct_dn_min", "Condensing stage-down threshold, x B-STAGEMIN of current stage (110%)", "x", 1.1)
    pct_cp = par(p, "pct_dn_cap", "Stage-down threshold, x QbX of next lower stage (80%)", "x", 0.8)
    pct_nu = par(p, "pct_up_nc", "Non-condensing stage-up threshold, x QbX of current stage (90%)", "x", 0.9)
    fsdev = par(p, "fs_dev", "Failsafe: HWST below setpoint by (10 F)", "K", dF(10))
    hdif = par(p, "hwrt_diff", "Var/var stage-down: primary HWRT above secondary HWRT by (3 F)", "K", dF(3))
    # ---- inputs ----------------------------------------------------------------------------------
    en = inp(p, "en", "Boiler plant enabled", "", 0, kind="BV")
    st_sp = inp(p, "st_sp", "Plant HWST setpoint", C, 82.2)
    hwst = inp(p, "hwst", "Common HW supply temperature (HWST), hardwired to plant controller", C, 80)
    hwrt = inp(p, "hwrt", "Primary HW return temperature / boiler entering (HWRT)", C, 60)
    shwrt = inp(p, "shwrt", "Secondary HW return temperature (SHWRT)", C, 60)
    flow_p = inp(p, "flow_p", "Primary circuit HW flow FLOWp", "L/s", 0)
    flow_s = inp(p, "flow_s", "Secondary circuit HW flow FLOWs", "L/s", 0)
    at_min = inp(p, "pri_at_min", "Primary pumps at B-MinPriPumpSpdStage", "", 0, kind="BV")
    byp = inp(p, "byp_cmd", "Min-flow bypass valve command", "%", 0)
    alm, bpf, bvf, vlv, ben = [], [], [], [], []
    for i in range(1, MAXB + 1):
        alm.append(inp(p, f"b_alm{i}", f"Boiler {i} in alarm (safety shutdown / network alarm)", "", 0, kind="BV"))
        bpf.append(inp(p, f"bp_flt{i}", f"Boiler {i} dedicated primary pump faulted", "", 0, kind="BV"))
        bvf.append(inp(p, f"bv_flt{i}", f"Boiler {i} isolation valve faulted / boiler low-temperature fault", "", 0, kind="BV"))
        vlv.append(inp(p, f"b_vlv{i}", f"Boiler {i} isolation valve / dedicated pump command", "", 0, kind="BV"))
        ben.append(inp(p, f"b_en{i}", f"Boiler {i} enable", "", 0, kind="BV"))
    stage = outp(p, "stage", "Boiler plant stage (0 = off)", "", "AV")
    qreq = outp(p, "q_req", "Qrequired (5-min rolling average)", "kW", "AV")
    hwst_u = inp(p, "hwst_used", "HWST used in staging logic", C, 80)
    busy = outp(p, "stg_busy", "Stage change in progress", "", "BV")
    # ---- Qrequired (5.21.3.5 / 5.21.3.6) ----------------------------------------------------------
    p.new_page("qrequired")
    fsel = p.sw(qsec, flow_s, flow_p, label="flow meter used")
    rsel = p.sw(qsec, shwrt, hwrt, label="return temp used")
    inst = p.mul(p.mul(fsel, p.sub(st_sp, rsel, label="HWSTsp - HWRT", unit="K"), label="FLOW*dT"), KQS,
                 label="Qrequired instantaneous (0.49*FLOW*dT in SI)", unit="kW")
    qper = par(p, "q_period", "Qrequired sample period (sampled at least every 30 s; 12 samples = 5 min)", "s", 25)
    q = roll_avg(p, "q_", inst, qper, 12, "kW")
    p.xfer(q, out=qreq, label="Qrequired = 5-min rolling avg of >= 30 s samples")
    # ---- stage tables -----------------------------------------------------------------------------
    p.new_page("tables")
    ntot = p.add(nc, nn, label="total boilers")
    ps["ratio_c"] = p.div(ps["mf_c"], p.mx(ps["df_c"], "0.001", label="guard"), label="MinFlow/DesFlow condensing")
    ps["ratio_n"] = p.div(ps["mf_n"], p.mx(ps["df_n"], "0.001", label="guard"), label="MinFlow/DesFlow non-condensing")
    ncs, nns, tab, valid_s = [], [], [], []
    for s in range(1, NSTG + 1):
        ncs.append(p.mn(repr(float(s)), nc, label=f"stage {s} condensing boilers"))
        nns.append(p.hll(nn, p.sub(repr(float(s)), nc, label=f"stage {s} - Nc"), "0", label=f"stage {s} non-condensing boilers"))
        tab.append(stage_vals(p, ncs[-1], nns[-1], ps, f"stg{s}"))
        valid_s.append(p.cmp(ntot, repr(s - 0.5), label=f"stage {s} exists"))
    cnt_s = [p.add(ncs[k], nns[k], label=f"stage {k+1} boiler count") for k in range(NSTG)]
    # ---- boiler flags, availability (5.21.3.8) ----------------------------------------------------
    p.new_page("availability")
    valid, isc, flt, hlt = [], [], [], []
    for i in range(1, MAXB + 1):
        valid.append(p.cmp(ntot, repr(i - 0.5), label=f"boiler {i} exists"))
        isc.append(p.cmp(nc, repr(i - 0.5), label=f"boiler {i} is condensing"))
        flt.append(p.or_(alm[i - 1], bpf[i - 1], bvf[i - 1], label=f"boiler {i} faulted (5.1.15.5.b.1.iii / .i)"))
        hlt.append(p.and_(valid[-1], "!" + flt[-1], label=f"boiler {i} healthy"))
    hc = p.add(*[p.and_(isc[k], hlt[k], label=f"healthy cond {k+1}") for k in range(MAXB)], label="healthy condensing count")
    hn = p.add(*[p.and_("!" + isc[k], hlt[k], label=f"healthy non-cond {k+1}") for k in range(MAXB)], label="healthy non-condensing count")
    avail = []
    for s in range(NSTG):
        avail.append(p.and_(valid_s[s], gei(p, hc, ncs[s], label=f"stage {s+1} cond boilers available"),
                            gei(p, hn, nns[s], label=f"stage {s+1} non-cond boilers available"),
                            label=f"stage {s+1} available"))
    S = stage          # self-referencing register (written in the 'stage' page)
    Sgt0 = p.cmp(S, "0.5", label="S > 0")
    # next available stage above S, next lower available stage, lowest available stage
    cu = [p.sw(p.and_(avail[k], gti(p, repr(float(k + 1)), S, label=f"s{k+1} > S"), label=f"stage {k+1} candidate up"),
               repr(float(k + 1)), "99", label=f"up cand {k+1}") for k in range(NSTG)]
    up_raw = hmin(p, *cu, label="min up candidate")
    has_up = p.cmp("50", up_raw, label="next available stage above exists")
    s_up = p.sw(has_up, up_raw, "0", label="S_up")
    cd = [p.sw(p.and_(avail[k], gti(p, S, repr(float(k + 1)), label=f"S > s{k+1}"), label=f"stage {k+1} candidate down"),
               repr(float(k + 1)), "0", label=f"down cand {k+1}") for k in range(NSTG)]
    s_dn = hmax(p, *cd, label="S_dn next lower available")
    has_dn = p.cmp(s_dn, "0.5", label="next lower available stage exists")
    cf = [p.sw(avail[k], repr(float(k + 1)), "99", label=f"first cand {k+1}") for k in range(NSTG)]
    f_raw = hmin(p, *cf, label="min first candidate")
    s_first = p.sw(p.cmp("50", f_raw, label="a stage is available"), f_raw, "0", label="lowest available stage")
    avail_S = mux(p, S, avail, default="0", label="avail(S)", kind="BV")
    # ---- stage-change status ('busy' = not yet complete) -------------------------------------------
    p.new_page("conditions")
    req_cnt = mux(p, S, cnt_s, default="0", label="boilers in stage S")
    en_cnt = p.add(*ben, label="boilers enabled count")
    mism = p.blk("Within", ["0.5", p.sub(req_cnt, en_cnt, label="stage boilers - enabled"), "-0.5"], label="counts equal")
    pend = [p.and_(vlv[k], "!" + ben[k], label=f"boiler {k+1} valve/pump open, not enabled (sequence pending)") for k in range(MAXB)]
    p.or_("!" + mism, *pend, out=busy, label="stage change in progress")
    nb_en = p.and_("!" + busy, en, label="not busy and plant enabled")
    p.new_page("lookups")
    cur = {k: mux(p, S, [t[k] for t in tab], label=f"{k}(S)") for k in ("cap", "stmin")}
    nxt = {k: mux(p, s_up, [t[k] for t in tab], label=f"{k}(S_up)") for k in ("stmin", "fmin")}
    dwn = {"cap": mux(p, s_dn, [t["cap"] for t in tab], label="cap(S_dn)")}
    nn_cur = mux(p, S, nns, label="nn(S)")
    nn_up = mux(p, s_up, nns, label="nn(S_up)")
    nonc_none = p.cmp("0.5", nn, label="no non-condensing boilers in plant")
    use_po = p.and_(po, nonc_none, label="primary-only condensing logic (f/g)")
    mult = p.sw(use_po, pct_po, pct_vv, label="stage-up multiple of B-STAGEMIN (200% / 150%)")
    # failsafe
    p.new_page("failsafe_runtime")
    fs_in = p.and_(nb_en, p.cmp(p.sub(st_sp, fsdev, label="SP - 10F"), hwst_u, label="HWST < SP - 10 F"), label="failsafe cond")
    fs = p.dom(t_fs, fs_in, label="5.21.3.9 failsafe (15 min)")
    minrun = p.dom(t_min, p.and_("!" + busy, Sgt0, label="stage settled"), label="5.21.3.9.a minimum stage runtime")
    # stage-up efficiency
    p.new_page("stage_up")
    ec_in = p.and_(p.cmp(q, p.mul(nxt["stmin"], mult, label="mult*B-STAGEMIN(next)"), label="Q > mult*B-STAGEMIN"), nb_en, has_up, Sgt0, label="cond eff in")
    ec = p.and_(p.dom(t_cu, ec_in, label="cond eff 10 min"), p.cmp(flow_p, nxt["fmin"], label="flow > min flow of next stage"), label="cond efficiency")
    en_in = p.and_(p.cmp(q, p.mul(cur["cap"], pct_nu, label="90% QbX(S)"), label="Q > 90% QbX"), nb_en, Sgt0, label="nc eff in")
    enc = p.dom(t_nu, en_in, label="non-cond efficiency 10 min")
    sel_up_c = p.cmp("0.5", nn_up, label="all boilers of next stage condensing")
    eff_up = p.sw(sel_up_c, ec, enc, label="efficiency condition (f/h/l vs j/n)", kind="BV")
    up_trig = p.and_(en, Sgt0, has_up, p.or_("!" + avail_S, p.and_(minrun, p.or_(eff_up, fs, label="eff or failsafe"), label="min runtime & (eff|fs)"), label="avail | ..."), label="stage up trigger")
    # stage-down
    p.new_page("stage_down")
    d1a_in = p.and_(p.cmp(p.mul(cur["stmin"], pct_sd, label="110% B-STAGEMIN"), q, label="Q < 110% B-STAGEMIN(S)"), nb_en, Sgt0, label="d1a in")
    d1a = p.dom(t_cd, d1a_in, label="Q < 110% B-STAGEMIN 5 min")
    d1b_po = p.dom(t_cd, p.and_(hbyp, p.cmp(byp, "0.01", label="bypass > 0%"), nb_en, Sgt0, label="d1b po in"), label="bypass > 0% 5 min")
    d1b_vv = p.dom(t_cd, p.and_(at_min, p.cmp(p.sub(hwrt, shwrt, label="HWRTp - HWRTs"), hdif, label="primary HWRT > secondary + 3F"),
                                nb_en, Sgt0, label="d1b vv in"), label="pumps at min & HWRT diff 5 min")
    d1 = p.or_(d1a, p.sw(use_po, d1b_po, d1b_vv, label="min-flow-based condition", kind="BV"), label="5.21.3.9.g.1/i.1/m.1")
    d3_in = p.and_(p.cmp(p.mul(dwn["cap"], pct_cp, label="80% QbX(S_dn)"), q, label="Q < 80% QbX(S_dn)"), nb_en, has_dn, label="d3 in")
    d3c = p.dom(t_cd, d3_in, label="Q < 80% QbX next lower 5 min")
    d3n = p.dom(t_nd, d3_in, label="Q < 80% QbX next lower 10 min")
    sel_dn_c = p.cmp("0.5", nn_cur, label="all boilers of current stage condensing")
    dn_c = p.and_(d1, d3c, label="condensing stage-down")
    dn_trig = p.and_(en, Sgt0, has_dn, minrun, "!" + fs, p.sw(sel_dn_c, dn_c, d3n, label="down condition (g/i/m vs k/o)", kind="BV"),
                     label="stage down trigger")
    # ---- stage register -----------------------------------------------------------------------------
    p.new_page("stage")
    s_a = p.sw(dn_trig, s_dn, S, label="S: down")
    s_b = p.sw(up_trig, s_up, s_a, label="S: up")
    s_is0 = p.cmp("0.5", S, label="S = 0")
    s_c = p.sw(s_is0, s_first, s_b, label="S: lowest available stage on enable")
    p.sw(en, s_c, "0", out=stage, label="Boiler plant stage")
    # ---- exports to the boiler sequencing program ------------------------------------------------------
    p.new_page("exports")
    for k in range(MAXB):
        i = k + 1
        p.xfer(valid[k], out=outp(p, f"b_valid{i}", f"Boiler {i} exists", "", "BV"), label=f"export valid {i}")
        p.xfer(isc[k], out=outp(p, f"b_isc{i}", f"Boiler {i} is condensing", "", "BV"), label=f"export condensing {i}")
        p.xfer(flt[k], out=outp(p, f"b_flt{i}", f"Boiler {i} faulted", "", "BV"), label=f"export faulted {i}")
        p.xfer(hlt[k], out=outp(p, f"b_hlt{i}", f"Boiler {i} healthy", "", "BV"), label=f"export healthy {i}")
    p.xfer(mux(p, S, ncs, label="condensing boilers wanted"), out=outp(p, "k_cond", "Condensing boilers called by the current stage", "#"), label="export Nc(S)")
    p.xfer(mux(p, S, nns, label="non-condensing boilers wanted"), out=outp(p, "k_nc", "Non-condensing boilers called by the current stage", "#"), label="export Nn(S)")
    p.local.update(dict(S=S, q=q, avail=avail, busy=busy, up_trig=up_trig, dn_trig=dn_trig, fs=fs, minrun=minrun, tab=tab,
                        s_up=s_up, s_dn=s_dn, s_first=s_first))
    return p


def prog_boilers(reg, base=25000):
    p = Prog(reg, "g36hw_boilers", "G36 5.21.3 boiler lead/lag, enable sequencing, isolation valves / dedicated pumps")
    p.seq = base
    ps = {}
    nc = par(p, "n_cond", "n", "", 2)
    nn = par(p, "n_nc", "n", "", 0)
    ded = par(p, "cfg_ded", "n", "", 0, kind="BV")
    po = par(p, "cfg_po", "n", "", 1, kind="BV")
    for k_, u_, d_ in (("qb_c", "kW", 1000), ("fm_c", "%", 20), ("df_c", "L/s", 12), ("mf_c", "L/s", 3), ("qb_n", "kW", 1000),
                       ("fm_n", "%", 20), ("df_n", "L/s", 12), ("mf_n", "L/s", 3)):
        ps[k_] = par(p, k_, "n", u_, d_)
    wavg = par(p, "hwst_wavg", "n", "", 0, kind="BV")
    t_vlv = par(p, "t_vlv_off", "n", "s", 180)
    t_lag = par(p, "t_lag_en", "n", "s", 30)
    t_hy = par(p, "t_hyb_wait", "n", "s", 300)
    t_hy_c = par(p, "t_hyb_temp", "n", C, F2C(140))
    mnt_b = par(p, "mnt_boiler_h", "n", "h", 2000)
    en = inp(p, "en", "Boiler plant enabled", "", 0, kind="BV")
    S = inp(p, "stage", "Boiler plant stage (0 = off)", "", 0)
    hwst = inp(p, "hwst", "Common HW supply temperature", C, 80)
    tncup = inp(p, "t_nc_up", "HW supply temperature upstream of the non-condensing loop return connection (hybrid)", C, 80)
    prirun = inp(p, "pri_run", "Any primary HW pump proven on", "", 0, kind="BV")
    secrun = inp(p, "sec_run", "Any secondary HW pump proven on", "", 0, kind="BV")
    ack = inp(p, "mnt_ack", "Maintenance alarm acknowledge (operator)", "", 0, kind="BV")
    kc = inp(p, "k_cond", "n", "#", 0)
    kn = inp(p, "k_nc", "n", "#", 0)
    valid, isc, flt, hlt, bps, tb, vlv, ben, mal = [], [], [], [], [], [], [], [], []
    for i in range(1, MAXB + 1):
        valid.append(inp(p, f"b_valid{i}", "n", "", 0, kind="BV"))
        isc.append(inp(p, f"b_isc{i}", "n", "", 0, kind="BV"))
        flt.append(inp(p, f"b_flt{i}", "n", "", 0, kind="BV"))
        hlt.append(inp(p, f"b_hlt{i}", "n", "", 0, kind="BV"))
        bps.append(inp(p, f"bp_st{i}", "n", "", 0, kind="BV"))
        tb.append(inp(p, f"bt{i}", "n", C, 80))
        vlv.append(outp(p, f"b_vlv{i}", f"Boiler {i} isolation valve / dedicated pump command", "", "BV"))
        ben.append(outp(p, f"b_en{i}", f"Boiler {i} enable", "", "BV"))
        mal.append(outp(p, f"b_mal{i}", f"Boiler {i} maintenance interval alarm (Level 4)", "", "BV"))
    mfsp = outp(p, "minflow_sp", "HW-MinFlowSP effective minimum flow setpoint", "L/s", "AV")
    ncrun = outp(p, "nc_run", "Any non-condensing boiler enabled", "", "BV")
    anyv = outp(p, "any_vlv", "Any boiler isolation valve commanded open", "", "BV")
    nvlv = outp(p, "n_vlv", "Number of boiler isolation valves/dedicated pumps commanded open", "#", "AV")
    hwst_u = outp(p, "hwst_used", "HWST used in staging logic", C, "AV")
    hwst_pr = outp(p, "hwst_prv", "Primary HWST weighted by design flow, boilers proven on (5.21.6.15)", C, "AV")
    p.new_page("tables")
    ps["ratio_c"] = p.div(ps["mf_c"], p.mx(ps["df_c"], "0.001", label="guard"), label="MinFlow/DesFlow condensing")
    ps["ratio_n"] = p.div(ps["mf_n"], p.mx(ps["df_n"], "0.001", label="guard"), label="MinFlow/DesFlow non-condensing")
    # ---- boiler ranking (5.21.3.2, 5.1.15.3) ---------------------------------------------------------
    p.new_page("runtime")
    mnt_rst = [sbv(p, f"mrst{i}", f"boiler {i} staging runtime reset") for i in range(1, MAXB + 1)]
    life, stg = [], []
    for i in range(1, MAXB + 1):
        l_, s_ = stg_runtime(p, "b", i, ben[i - 1], mnt_rst[i - 1])
        life.append(l_)
        stg.append(s_)
    p.new_page("rank")
    cls = [p.add(p.mul(flt[k], "2", label=f"2*faulted {k+1}"), p.sw(ben[k], "0", "1", label=f"off {k+1}"), label=f"class {k+1}")
           for k in range(MAXB)]
    rank = rank_order(p, "bo_", stg, valid, isc, cls)
    p.new_page("wanted")
    wanted = []
    for k in range(MAXB):
        pick = p.or_(p.and_(isc[k], gti(p, kc, rank[k], label=f"rank {k+1} < nc")), p.and_("!" + isc[k], gti(p, kn, rank[k], label=f"rank {k+1} < nn")),
                     label=f"boiler {k+1} within stage count")
        wanted.append(p.and_(en, hlt[k], pick, label=f"boiler {k+1} wanted"))
    # ---- sequencing: valve/pump, 30 s, enable; 3-min shutdown (5.21.3.3/.4, 5.21.3.10/.11, 5.21.2.4/.5) ------
    p.new_page("sequence")
    hyb = p.and_(p.cmp(nc, "0.5", label="plant has condensing boilers"), p.cmp(nn, "0.5", label="plant has non-condensing boilers"), label="hybrid plant")
    hot = p.cmp(tncup, t_hy_c, label="HWST upstream of NC loop > 140 F")
    for k in range(MAXB):
        oth_nc = p.or_(*[p.and_("!" + isc[j], vlv[j], label=f"NC valve {j+1} open") for j in range(MAXB) if j != k], label=f"another NC boiler open ({k+1})")
        first_nc = p.and_("!" + isc[k], hyb, "!" + oth_nc, label=f"boiler {k+1} is first non-condensing (5.21.3.13)")
        rel = p.or_("!" + first_nc, hot, p.dom(t_hy, wanted[k], label=f"boiler {k+1} 5 min wait"), label=f"boiler {k+1} released")
        p.dob(t_vlv, p.and_(wanted[k], rel, label=f"boiler {k+1} valve/pump wanted"), out=vlv[k], label=f"boiler {k+1} valve/pump (3 min off delay)")
        others = [ben[j] for j in range(MAXB) if j != k]
        dly = p.sw(p.or_(*others, label=f"other boilers on {k+1}"), t_lag, "0", label=f"boiler {k+1} enable delay (30 s lag / 0 lead)")
        pok = p.and_(p.or_(p.and_(ded, bps[k]), p.and_("!" + ded, prirun), label=f"boiler {k+1} primary pump proven"),
                     p.or_(po, secrun, label="primary-only or secondary pump proven"), label=f"boiler {k+1} lead pumps proven (5.21.2.4.c)")
        p.and_(wanted[k], p.dom(dly, vlv[k], label=f"boiler {k+1} delay"), pok, out=ben[k], label=f"boiler {k+1} enable")
    p.new_page("outputs")
    p.or_(*[p.and_("!" + isc[k], ben[k], label=f"NC boiler {k+1} on") for k in range(MAXB)], out=ncrun, label="any non-condensing boiler enabled")
    p.or_(*vlv, out=anyv, label="any isolation valve open")
    p.add(*vlv, out=nvlv, label="valves open count")
    noc = p.add(*[p.and_(isc[k], vlv[k], label=f"open cond {k+1}") for k in range(MAXB)], label="open condensing")
    non = p.add(*[p.and_("!" + isc[k], valid[k], vlv[k], label=f"open nc {k+1}") for k in range(MAXB)], label="open non-condensing")
    sv = stage_vals(p, noc, non, ps, "open")
    p.xfer(sv["fmin"], out=mfsp, label="HW-MinFlowSP for boilers with open valves (5.21.8.1, .3.10.b, .3.11.f)")
    # weighted supply temperatures
    p.new_page("weighted_temps")
    w = [p.sw(isc[k], ps["df_c"], ps["df_n"], label=f"weight {k+1}") for k in range(MAXB)]
    wv = [p.mul(vlv[k], w[k], label=f"valve-open weight {k+1}") for k in range(MAXB)]
    wn = [p.mul(ben[k], w[k], label=f"enabled weight {k+1}") for k in range(MAXB)]
    avg_v = p.div(p.add(*[p.mul(wv[k], tb[k]) for k in range(MAXB)], label="sum w*T (valves open)"),
                  p.mx(p.add(*wv, label="sum w"), "0.001", label="guard"), label="weighted avg HWST (valves open)")
    avg_p = p.div(p.add(*[p.mul(wn[k], tb[k]) for k in range(MAXB)], label="sum w*T (proven on)"),
                  p.mx(p.add(*wn, label="sum w"), "0.001", label="guard"), label="weighted avg HWST (boilers on)")
    p.sw(wavg, avg_v, hwst, out=hwst_u, label="HWST used in staging (5.21.3.9.d/.e)")
    p.xfer(avg_p, out=hwst_pr, label="primary HWST for 5.21.6.14-15")
    # ---- maintenance interval alarms (5.21.10.2) --------------------------------------------------------
    p.new_page("maintenance")
    for k in range(MAXB):
        p.cmp(stg[k], mnt_b, out=mal[k], label=f"boiler {k+1} > 2000 h Staging Runtime")
        p.and_(mal[k], ack, out=mnt_rst[k], label=f"boiler {k+1} reset Staging Runtime on acknowledge")
    p.local.update(dict(ben=ben, vlv=vlv, wanted=wanted, rank=rank, stg=stg, life=life))
    return p




# ================================================================================================
# P3  g36hw_pumps : 5.21.6 primary and 5.21.7 secondary pumps
# ================================================================================================
def flow_stage_register(p, ns, lead_on, flow, design, n_design, n_inst, t_s=600):
    """5.21.6.4 / 5.21.7.3: start the next lag pump when FR > Nop/N - 0.03 for 10 min, stop the last lag pump when
    FR < (Nop-1)/N - 0.03 for 10 min.  Timers restart after every pump count change.  Returns the AV register Nop."""
    nreg = sav(p, f"{ns}nreg", f"{ns}number of pumps called by flow staging", "#")
    fr = p.div(flow, p.mx(design, "0.001", label=f"{ns}guard"), label=f"{ns}flow ratio FR")
    up_c = p.cmp(fr, p.sub(p.div(nreg, p.mx(n_design, "1", label=f"{ns}N guard")), "0.03", label=f"{ns}Nop/N-0.03"), label=f"{ns}FR > Nop/N-0.03")
    dn_c = p.cmp(p.sub(p.div(p.sub(nreg, "1", label=f"{ns}Nop-1"), p.mx(n_design, "1", label=f"{ns}N guard2")), "0.03", label=f"{ns}(Nop-1)/N-0.03"),
                 fr, label=f"{ns}FR < (Nop-1)/N-0.03")
    up_p = sbv(p, f"{ns}up_p", f"{ns}stage-up event")
    dn_p = sbv(p, f"{ns}dn_p", f"{ns}stage-down event")
    chg = p.or_(up_p, dn_p, label=f"{ns}count changed last scan")
    up_d = p.dom(t_s, p.and_(up_c, lead_on, gti(p, n_inst, nreg), "!" + chg, label=f"{ns}up in"), label=f"{ns}start next lag pump (10 min)")
    dn_d = p.dom(t_s, p.and_(dn_c, lead_on, gti(p, nreg, "1"), "!" + chg, label=f"{ns}dn in"), label=f"{ns}stop last lag pump (10 min)")
    p.blk("SingleShot", [up_d], out=up_p, label=f"{ns}up event")
    p.blk("SingleShot", [dn_d], out=dn_p, label=f"{ns}dn event")
    nxt = p.sub(p.add(nreg, up_p, label=f"{ns}n+up"), dn_p, label=f"{ns}n+up-dn")
    p.sw(lead_on, p.hll(n_inst, nxt, "1", label=f"{ns}clamp 1..N installed"), "0", out=nreg, label=f"{ns}Nop register")
    return nreg


def speed_stage_register(p, ns, lead_on, spd, n_inst):
    """5.21.7.4: stage up when speed > 90% for 5 min or > 99% for 1 min; stage down when speed < 40% for 10 min."""
    nreg = sav(p, f"{ns}nreg", f"{ns}number of pumps called by speed staging", "#")
    up_p = sbv(p, f"{ns}up_p", f"{ns}stage-up event")
    dn_p = sbv(p, f"{ns}dn_p", f"{ns}stage-down event")
    chg = p.or_(up_p, dn_p, label=f"{ns}count changed last scan")
    ok = p.and_("!" + chg, lead_on, label=f"{ns}armed")
    u1 = p.dom("300", p.and_(p.cmp(spd, "90"), ok, gti(p, n_inst, nreg), label=f"{ns}>90 in"), label=f"{ns}speed > 90% 5 min")
    u2 = p.dom("60", p.and_(p.cmp(spd, "99"), ok, gti(p, n_inst, nreg), label=f"{ns}>99 in"), label=f"{ns}speed > 99% 1 min")
    dn = p.dom("600", p.and_(p.cmp("40", spd), ok, gti(p, nreg, "1"), label=f"{ns}<40 in"), label=f"{ns}speed < 40% 10 min")
    p.blk("SingleShot", [p.or_(u1, u2, label=f"{ns}up any")], out=up_p, label=f"{ns}up event")
    p.blk("SingleShot", [dn], out=dn_p, label=f"{ns}dn event")
    nxt = p.sub(p.add(nreg, up_p, label=f"{ns}n+up"), dn_p, label=f"{ns}n+up-dn")
    p.sw(lead_on, p.hll(n_inst, nxt, "1", label=f"{ns}clamp 1..N installed"), "0", out=nreg, label=f"{ns}Nop register")
    return nreg


def pump_group(p, ns, tag, lead_on, n_req, n_inst, ack, mnt_h, cmd_key, st_key, flt_key, hand_key, mal_key):
    """Lead/lag pump group (5.1.15.3 / 5.1.15.5.b.2.i): returns dict with cmd list, proven_any, n_called, n_proven_ok."""
    cmd, st, flt, hand, mal = [], [], [], [], []
    for i in range(1, MAXP + 1):
        cmd.append(outp(p, f"{cmd_key}{i}", f"{tag} pump {i} command", "", "BV"))
        st.append(inp(p, f"{st_key}{i}", f"{tag} pump {i} status", "", 0, kind="BV"))
        flt.append(inp(p, f"{flt_key}{i}", f"{tag} pump {i} faulted (latched; 5.1.15.5.b.1.i)", "", 0, kind="BV"))
        hand.append(inp(p, f"{hand_key}{i}", f"{tag} pump {i} on in hand (5.1.15.5.c)", "", 0, kind="BV"))
        mal.append(outp(p, f"{mal_key}{i}", f"{tag} pump {i} maintenance interval alarm (Level 4)", "", "BV"))
    valid = [p.cmp(n_inst, repr(i - 0.5), label=f"{tag} pump {i} exists") for i in range(1, MAXP + 1)]
    rst = [sbv(p, f"{ns}rst{i}", f"{tag} pump {i} staging runtime reset") for i in range(1, MAXP + 1)]
    stg = []
    for i in range(1, MAXP + 1):
        _, s_ = stg_runtime(p, f"{ns}", i, p.and_(cmd[i - 1], st[i - 1], label=f"{tag} pump {i} running"), rst[i - 1])
        stg.append(s_)
        p.cmp(s_, mnt_h, out=mal[i - 1], label=f"{tag} pump {i} > 3000 h Staging Runtime")
        p.and_(mal[i - 1], ack, out=rst[i - 1], label=f"{tag} pump {i} reset on acknowledge")
    cls = [p.sw(hand[k], "0", p.add("1", p.mul(flt[k], "2"), p.sw(cmd[k], "0", "1")), label=f"{tag} pump {k+1} class") for k in range(MAXP)]
    rank = rank_order(p, f"{ns}r_", stg, valid, None, cls)
    n_eff = p.sw(lead_on, p.mx(n_req, "1", label=f"{tag} at least lead"), "0", label=f"{tag} pumps called")
    ok_run = [p.and_(cmd[k], st[k], "!" + flt[k], label=f"{tag} pump {k+1} proven healthy") for k in range(MAXP)]
    n_ok = p.add(*ok_run, label=f"{tag} proven healthy count")
    short = gti(p, n_eff, n_ok, label=f"{tag} replacement not yet proven")
    for k in range(MAXP):
        pick = p.and_(valid[k], gti(p, n_eff, rank[k], label=f"{tag} rank {k+1} < called"), label=f"{tag} pump {k+1} in order")
        hold = p.and_(cmd[k], flt[k], short, label=f"{tag} pump {k+1} faulted, stays on until replacement proves")
        p.or_(pick, hold, out=cmd[k], label=f"{tag} pump {k+1} command")
    anyp = p.or_(*[p.and_(cmd[k], st[k], label=f"{tag} pump {k+1} on & proven") for k in range(MAXP)], label=f"{tag} any pump proven")
    return dict(cmd=cmd, st=st, proven=anyp, n_eff=n_eff, rank=rank, stg=stg)


def dp_loops(p, ns, proven, out=None):
    """5.21.6.5-.9 / 5.21.7.5-.9: reverse-acting PID(s) on HW-DPmax with high-signal select (hardwired sensors), or the
    local PID that follows the highest local DP setpoint received from the remote loops of g36hw_dpremote (remote sensor
    not hardwired to this controller).  Returns the loop output 0..100 %."""
    dpmax = par(p, "dp_max", "HW-DPmax maximum HW differential pressure setpoint (project value, TAB 3.2.4.1)", "kPa", psi(10))
    casc = par(p, "dp_casc", "Remote DP not hardwired: local loop follows the remote loops' setpoints (1) / hardwired DP sensors (0)", "", 0, kind="BV")
    kp = par(p, "dp_kp", "HW DP loop Kp (tuned in the field; no standard value)", "%/kPa", 2.0)
    ki = par(p, "dp_ki", "HW DP loop Ki (tuned in the field; no standard value)", "%/min per kPa", 4.0)
    kig = p.sw(proven, ki, "0", label=f"{ns}Ki gated by pump proven")
    dploc_m = inp(p, "dp_local", "Local plant differential pressure (cascade mode)", "kPa", 0)
    outs, sps = [], []
    for k in range(1, 4):
        en = par(p, f"dp_en{k}", f"DP sensor {k} in use", "", 1 if k == 1 else 0, kind="BV")
        dp = inp(p, f"dp{k}", f"HW differential pressure sensor {k}", "kPa", 0)
        pid = p.pid(kp, kig, dp, dpmax, stup="-50", label=f"{ns}DP loop {k} (reverse acting: E = DPmax - DP)")
        outs.append(p.sw(en, pid, "0", label=f"{ns}loop {k} output if sensor in use"))
        rsp = inp(p, f"dp_rsp{k}", f"Local DP setpoint from remote loop {k}", "kPa", 0)
        sps.append(p.sw(en, rsp, "0", label=f"{ns}local SP {k} if in use"))
    direct = hmax(p, *outs, label=f"{ns}high signal select")
    locsp = hmax(p, *sps, label=f"{ns}highest local DP setpoint")
    lpid = p.pid(kp, kig, dploc_m, locsp, stup="-50", label=f"{ns}local DP loop (E = local SP - local DP)")
    return p.sw(casc, lpid, direct, out=out, label=f"{ns}DP loop output 0-100%")


def prog_dpremote(reg, base=32000):
    """5.21.6.7 / 5.21.7.7: the reverse acting PID that holds the REMOTE DP at HW-DPmax and resets the local DP setpoint from
    5 psi (0 %) to LocalHW-DPmax (100 %).  Runs in the controller to which the remote sensor is wired."""
    p = Prog(reg, "g36hw_dpremote", "G36 5.21.6.7 / 5.21.7.7 remote DP loops (run in the controller wired to the remote sensors)")
    p.seq = base
    dpmax = par(p, "dp_max", "n", "kPa", psi(10))
    dploc = par(p, "dp_loc_max", "LocalHW-DPmax local plant DP maximum setpoint (project value, TAB 3.2.4.2)", "kPa", psi(15))
    kp = par(p, "dp_kp", "n", "%/kPa", 2.0)
    ki = par(p, "dp_ki", "n", "%/min per kPa", 4.0)
    proven = inp(p, "dp_proven", "DP-controlled pump group proven on", "", 0, kind="BV")
    kig = p.sw(proven, ki, "0", label="Ki gated by pump proven")
    p.new_page("remote_loops")
    for k in range(1, 4):
        dpr = inp(p, f"dp_r{k}", f"Remote HW differential pressure sensor {k}", "kPa", 0)
        pid = p.pid(kp, kig, dpr, dpmax, stup="-50", label=f"remote DP loop {k} (reverse acting: E = DPmax - DP)")
        p.lc2(pid, psi(5), "0", dploc, "100", out=outp(p, f"dp_rsp{k}", f"Local DP setpoint from remote loop {k}", "kPa"),
              label=f"local DP setpoint {k}: 5 psi at 0 % .. LocalHW-DPmax at 100 %")
    return p


def decel_when_disabled(p, ns, speed, enabled, hz_per_s=1.0, max_hz=60.0, tick_s=1.0):
    """5.1.15.4.b.1 (variable speed pumps): when DISABLED the speed command may not fall faster than 1 Hz/s (1.667 %/s of a
    60 Hz drive).  While `enabled` the command passes unchanged (loop dynamics are not limited); once disabled the output
    steps down from its last value by at most hz/maxhz*100*tick per tick, then holds `speed` (0).  Same block idiom as
    prog_general.vfd_decel, which limits every fall and so is not used here."""
    hz = _G.P(p, f"{ns}hz", "Deceleration rate limit when disabled (5.1.15.4.b.1)", "Hz/s", hz_per_s)
    mh = _G.P(p, f"{ns}maxhz", "Drive maximum speed (100 %)", "Hz", max_hz)
    tk = _G.P(p, f"{ns}tick", "Deceleration limiter update interval", "s", tick_s)
    o = _G.self_hold(p, f"{ns}out", f"{ns}limited speed command", "%")
    pulse = p._pt("scr", f"{ns}pulse", f"{ns}limiter tick", "", 0, "BV")
    gate = p.blk("TransferData", ["!" + pulse], kind="BV", label=f"{ns}not tick")
    p.dom(tk, gate, out=pulse, label=f"{ns}tick timer")
    step = p.mul(p.div(p.mul(hz, "100", label=f"{ns}Hz/s x 100"), p.mx(mh, "1", label=f"{ns}max Hz >= 1"), label=f"{ns}%/s"), tk,
                 label=f"{ns}max decrease per tick")
    fall = p.mx(speed, p.sub(o, step, label=f"{ns}out - step"), label=f"{ns}fall by one step")
    dis = p.sw(pulse, fall, o, label=f"{ns}disabled: step down on tick, else hold")
    p.sw(enabled, speed, p.mx(speed, dis, label=f"{ns}never above hold"), out=o, label=f"{ns}speed command (5.1.15.4.b.1)")
    return o


def prog_pumps(reg, base=30000):
    p = Prog(reg, "g36hw_pumps", "G36 5.21.6 primary hot water pumps + HW DP loop")
    p.seq = base
    po = par(p, "cfg_po", "n", "", 1, kind="BV")
    ded = par(p, "cfg_ded", "n", "", 0, kind="BV")
    pvsd = par(p, "cfg_pri_vsd", "n", "", 1, kind="BV")
    npp = par(p, "np_p", "Number of installed primary HW pumps (headered; 1-4)", "#", 2)
    nph = par(p, "n_phwp", "N-PHWP primary pumps operating at design conditions (headered)", "#", 2)
    pfd = par(p, "phwf_design", "PHWFdesign design primary loop flow (project value)", "L/s", 24)
    pmin = par(p, "pri_min_spd", "Primary pump minimum speed (TAB 3.2.4.4; 6 Hz = 10% example)", "%", 10)
    bmin = par(p, "bmin_spd", "B-MinPriPumpSpdStage (TAB 3.2.4.3, project value)", "%", 30)
    dmode = par(p, "dec_mode", "Variable primary pump speed method (1 decoupler flow meter, 2 FLOWp-FLOWs, 3 supply-temperature requests)", "", 1)
    dkp = par(p, "dec_kp", "Decoupler flow loop Kp (field tuned)", "%/(L/s)", 5.0)
    dki = par(p, "dec_ki", "Decoupler flow loop Ki (field tuned)", "%/min per (L/s)", 5.0)
    mnt = par(p, "mnt_pump_h", "Pump maintenance interval (3000 h of Staging Runtime)", "h", 3000)
    anyv = inp(p, "any_vlv", "Any boiler isolation valve commanded open", "", 0, kind="BV")
    nvlv = inp(p, "n_vlv", "Boilers/valves commanded open", "#", 0)
    flow_p = inp(p, "flow_p", "Primary circuit HW flow FLOWp", "L/s", 0)
    flow_s = inp(p, "flow_s", "Secondary circuit HW flow FLOWs", "L/s", 0)
    dec_f = inp(p, "dec_flow", "Decoupler flow (+ = supply to return)", "L/s", 0)
    hwst_p = inp(p, "hwst_prv", "Primary HWST (weighted)", C, 80)
    t_sec = inp(p, "t_sec_dec", "Secondary loop temperature immediately downstream of decoupler", C, 80)
    ack = inp(p, "mnt_ack", "Maintenance alarm acknowledge (operator)", "", 0, kind="BV")
    bps = [inp(p, f"bp_st{i}", f"Boiler {i} dedicated primary pump status", "", 0, kind="BV") for i in range(1, MAXB + 1)]
    mincs = inp(p, "min_pri_cond_spd", "MinPriCondSpd (5.21.5.5.a)", "%", 0)
    pri_spd = outp(p, "pri_spd", "Primary HW pump speed command (same signal to all pumps)", "%")
    pri_run = outp(p, "pri_run", "Any primary HW pump proven on", "", "BV")
    sec_run = inp(p, "sec_run", "Any secondary HW pump proven on", "", 0, kind="BV")
    atmin = outp(p, "pri_at_min", "Primary pumps at B-MinPriPumpSpdStage", "", "BV")
    pp_n = outp(p, "pp_n", "Primary pumps called", "#")
    # ---------------- primary pumps (headered) -----------------------------------------------------
    p.new_page("primary_lead")
    lead_p = p.and_("!" + ded, anyv, label="5.21.6.2 lead primary pump on when any isolation valve open")
    nA = flow_stage_register(p, "pa_", lead_p, flow_p, pfd, nph, npp)
    n_req_p = p.sw(p.and_(po, pvsd, label="primary-only with variable speed pumps"), nA, nvlv,
                   label="primary pumps called (flow-staged only primary-only headered VS 5.21.6.4 / with boilers 5.21.6.10)")
    inst_p = p.sw(ded, "0", npp, label="headered primary pumps installed")
    p.new_page("primary_group")
    G = pump_group(p, "pp_", "Primary", lead_p, n_req_p, inst_p, ack, mnt, "pp_cmd", "pp_st", "pp_flt", "pp_hand", "pp_mal")
    p.sw(ded, p.or_(*bps, label="dedicated pump proven"), G["proven"], out=pri_run, label="Any primary pump proven")
    p.xfer(G["n_eff"], out=pp_n, label="primary pumps called")
    # ---------------- DP loops (primary-only: drives primary pumps; primary-secondary: secondary pumps) ----
    p.new_page("dp_control")
    dpg = p.sw(po, pri_run, sec_run, out=outp(p, "dp_proven", "DP-controlled pump group proven on", "", "BV"), label="DP-controlled group proven")
    dp_pri = dp_loops(p, "dp_", dpg, outp(p, "dp_loop", "HW DP loop output 0-100% (high signal of DP loops)", "%"))
    # ---------------- primary pump speed ------------------------------------------------------------
    p.new_page("primary_speed")
    # decoupler flow loop (5.21.6.12/.13): reverse acting, holds decoupler flow at 0
    dflow = p.sw(p.cmp(dmode, "1.5", label="mode 2/3"), p.sub(flow_p, flow_s, label="FLOWp - FLOWs"), dec_f, label="decoupler flow (meter or calculated)")
    dki_g = p.sw(pri_run, dki, "0", label="Ki gated")
    dpid = p.pid(dkp, dki_g, dflow, "0", stup="-50", label="decoupler flow loop (E = 0 - flow)")
    dspd = p.lc2(dpid, bmin, "0", "100", "100", label="5.21.6.12/.13 B-MinPriPumpSpdStage..100%")
    # supply-temperature requests (5.21.6.14-.16)
    dT = p.sub(hwst_p, t_sec, label="primary HWST - secondary downstream temp")
    c2 = p.cmp(dT, repr(dF(2)), "0", repr(round(dF(2) - dF(1.2), 4)), label="dT > 2 F until < 1.2 F")
    c1 = p.cmp(dT, repr(dF(1)), "0", repr(round(dF(1) - dF(0.2), 4)), label="dT > 1 F until < 0.2 F")
    rq = p.sw(c2, "2", p.sw(c1, "1", "0", label="1 request"), label="5.21.6.14 Primary Pump Speed Reset Requests")
    trs = p.out("tr_spd", "Primary pump speed T&R setpoint (5.21.6.16)", "%", default=100)
    cmd_any_p = p.or_(*G["cmd"], p.and_(ded, p.or_(*bps)), label="any primary pump commanded")
    trim_respond(p, "pst_", device=pri_run, cmd=cmd_any_p, R=rq, out=trs, sp0="100", spmin=bmin, spmax="100", trim="-2", res="3", resmax="6",
                 td="900", t="120", ign="0")   # command = pumps commanded, status = proven (5.1.14.4 / 5.1.6)
    vspd = p.sw(p.cmp(dmode, "2.5", label="mode 3"), trs, dspd, label="variable primary speed command")
    spd_p = p.sw(po, p.lc2(dp_pri, pmin, "0", "100", "100", label="5.21.6.5 min..max speed"),
                 p.mx(vspd, mincs, label="5.21.6.17 max(loop, MinPriCondSpd)"), label="primary speed (loop)")
    out_p = p.sw(pvsd, p.sw(cmd_any_p, p.sw(pri_run, spd_p, p.sw(po, pmin, bmin, label="start speed")), "0", label="speed or 0"), p.sw(cmd_any_p, "100", "0"),
                 label="primary speed command (VSD) / run at 100% (constant speed)")
    lim_p = decel_when_disabled(p, "pdc_", out_p, cmd_any_p)     # 5.1.15.4.b.1
    p.xfer(p.sw(pvsd, lim_p, out_p, label="VS: decel-limited; CS: on/off"), out=pri_spd, label="Primary HW pump speed")
    p.and_(pri_run, p.cmp(p.add(bmin, "0.5", label="Bmin + 0.5"), pri_spd, label="speed <= B-MinPriPumpSpdStage"), out=atmin, label="primary pumps at B-MinPriPumpSpdStage")
    p.local.update(dict(G=G, dp_pri=dp_pri, dflow=dflow, rq=rq, trs=trs))
    return p


def prog_secpumps(reg, base=35000):
    p = Prog(reg, "g36hw_secpumps", "G36 5.21.7 secondary hot water pumps")
    p.seq = base
    po = par(p, "cfg_po", "n", "", 1, kind="BV")
    svsd = par(p, "cfg_sec_vsd", "n", "", 1, kind="BV")
    nps = par(p, "np_s", "Number of installed secondary HW pumps (1-4)", "#", 2)
    nsh = par(p, "n_shwp", "N-SHWP secondary pumps operating at design conditions", "#", 2)
    sfd = par(p, "shwf_design", "SHWFdesign design secondary loop flow (project value)", "L/s", 24)
    sflow = par(p, "cfg_sec_flow", "Secondary loop has a flow meter (1) / not (0)", "", 1, kind="BV")
    smin = par(p, "sec_min_spd", "Secondary pump minimum speed (TAB 3.2.4.4; 6 Hz = 10% example)", "%", 10)
    mnt = par(p, "mnt_pump_h", "n", "h", 3000)
    en = inp(p, "en", "Boiler plant enabled", "", 0, kind="BV")
    rsec = inp(p, "R_plant_sec", "Heating HW Plant Requests from loads served by the secondary pumps", "#", 0)
    man = par(p, "man_req", "n", "", 0, kind="BV")
    flow_s = inp(p, "flow_s", "Secondary circuit HW flow FLOWs", "L/s", 0)
    ack = inp(p, "mnt_ack", "Maintenance alarm acknowledge (operator)", "", 0, kind="BV")
    maxcs = inp(p, "max_sec_cond_spd", "MaxSecCondSpd (5.21.5.3 / .5.b)", "%", 100)
    dpl = inp(p, "dp_loop", "HW DP loop output 0-100%", "%", 0)
    pp_n = inp(p, "pp_n", "Primary pumps called", "#", 0)
    pri_run = inp(p, "pri_run", "Any primary HW pump proven on", "", 0, kind="BV")
    sec_spd = outp(p, "sec_spd", "Secondary HW pump speed command (same signal to all pumps)", "%")
    sec_run = outp(p, "sec_run", "Any secondary HW pump proven on", "", "BV")
    dist = outp(p, "dist_run", "Any HW pump distribution loop pump proven on", "", "BV")
    sec_en = outp(p, "sec_cmd_any", "Any secondary pump commanded", "", "BV")
    # ---------------- secondary pumps ---------------------------------------------------------------
    p.new_page("secondary_lead")
    rsec_pos = p.cmp(p.add(rsec, man, label="requests incl. manual 1"), "0.5", label="a load served is requesting")
    lead_s = p.and_("!" + po, en, rsec_pos, label="5.21.7.2 lead secondary pump")
    nS_f = flow_stage_register(p, "sf_", lead_s, flow_s, sfd, nsh, nps)
    nS_s = speed_stage_register(p, "ss_", lead_s, sec_spd, nps)
    n_req_s = p.sw(svsd, p.sw(sflow, nS_f, nS_s, label="variable speed: flow-staged with meter (5.21.7.3) / by speed (5.21.7.4)"), pp_n,
                   label="secondary pumps called (constant speed: staged with primary pumps 5.21.7.11)")
    p.new_page("secondary_group")
    GS = pump_group(p, "sp_", "Secondary", lead_s, n_req_s, nps, ack, mnt, "sp_cmd", "sp_st", "sp_flt", "sp_hand", "sp_mal")
    p.xfer(GS["proven"], out=sec_run, label="Any secondary pump proven")
    p.new_page("secondary_speed")
    cmd_any_s = p.or_(*GS["cmd"], out=sec_en, label="any secondary pump commanded")
    sloop = p.lc2(dpl, smin, "0", "100", "100", label="5.21.7.5 min..max speed")
    sloop = p.mn(sloop, maxcs, label="5.21.7.10 min(loop, MaxSecCondSpd)")
    sloop = p.mx(sloop, smin, label="not below minimum speed")
    outs = p.sw(svsd, p.sw(cmd_any_s, p.sw(sec_run, sloop, smin), "0"), p.sw(cmd_any_s, "100", "0"), label="secondary speed command")
    lim_s = decel_when_disabled(p, "sdc_", outs, cmd_any_s)      # 5.1.15.4.b.1
    p.xfer(p.sw(svsd, lim_s, outs, label="VS: decel-limited; CS: on/off"), out=sec_spd, label="Secondary HW pump speed")
    p.or_(p.and_(po, pri_run, label="po"), p.and_("!" + po, sec_run, label="ps"), out=dist, label="Any distribution-loop pump proven (T&R device)")
    p.local.update(dict(GS=GS))
    return p




# ================================================================================================
# P4  g36hw_bypass : 5.21.5 condensation control, 5.21.8 minimum flow bypass valve
# ================================================================================================
def prog_bypass(reg, base=40000):
    p = Prog(reg, "g36hw_bypass", "G36 5.21.5 non-condensing boiler condensation control + 5.21.8 min-flow bypass")
    p.seq = base
    po = par(p, "cfg_po", "n", "", 1, kind="BV")
    pvsd = par(p, "cfg_pri_vsd", "n", "", 1, kind="BV")
    svsd = par(p, "cfg_sec_vsd", "n", "", 1, kind="BV")
    hbyp = par(p, "has_bypass", "n", "", 1, kind="BV")
    bmin = par(p, "bmin_spd", "n", "%", 30)
    smin = par(p, "sec_min_spd", "n", "%", 10)
    t_hi = par(p, "cond_t_hi", "Condensation control: 0% output at boiler entering temperature (140 F)", C, F2C(140))
    t_lo = par(p, "cond_t_lo", "Condensation control: 100% output at boiler entering temperature (135 F)", C, F2C(135))
    kp = par(p, "byp_kp", "Min-flow bypass loop Kp (0 = integral-only so the biased start is exactly 100%; field tuned)", "%/(L/s)", 0.0)
    ki = par(p, "byp_ki", "Min-flow bypass loop Ki (field tuned)", "%/min per (L/s)", 10.0)
    tent = inp(p, "t_ent", "Boiler entering water temperature (condensation control)", C, 60)
    nc_run = inp(p, "nc_run", "Any non-condensing boiler enabled", "", 0, kind="BV")
    pri_run = inp(p, "pri_run", "Any primary HW pump proven on", "", 0, kind="BV")
    sec_en = inp(p, "sec_cmd_any", "Any secondary pump commanded", "", 0, kind="BV")
    flow_p = inp(p, "flow_p", "Primary circuit HW flow FLOWp (plant side of bypass)", "L/s", 0)
    mfsp = inp(p, "minflow_sp", "HW-MinFlowSP", "L/s", 0)
    byp = outp(p, "byp_cmd", "Min-flow bypass valve command", "%")
    mcv = outp(p, "min_cond_vlv", "MinCondVlvPos required minimum bypass valve position", "%")
    mpc = outp(p, "min_pri_cond_spd", "MinPriCondSpd allowable minimum primary pump speed", "%")
    msc = outp(p, "max_sec_cond_spd", "MaxSecCondSpd allowable maximum secondary pump speed", "%", default=100)
    p.new_page("condensation")
    # reverse-acting P-only loop: 0% at 140 F, 100% at 135 F entering temperature
    loop = p.hll("100", p.lc2(tent, "0", t_hi, "100", t_lo, label="reverse P-only: 0% @140F .. 100% @135F"), "0", label="condensation loop 0-100%")
    # 5.21.5.1/.2 primary-only: MinCondVlvPos, loop enabled while any non-condensing boiler enabled
    p.sw(p.and_(po, nc_run, label="po & NC enabled"), loop, "0", out=mcv, label="MinCondVlvPos")
    # 5.21.5.5/.6 primary-secondary, variable-speed primary: loop enabled by NC; 0-50% -> MinPriCondSpd, 50-100% -> MaxSecCondSpd
    lp_en = p.sw(nc_run, loop, "0", label="loop output if non-condensing enabled")
    d_min = p.hll("100", p.lc2(lp_en, bmin, "0", "100", "50", label="0-50%: B-MinPriPumpSpdStage..100%"), bmin, label="MinPriCondSpd (5.21.5.5.a)")
    d_max = p.hll("100", p.lc2(lp_en, "100", "50", smin, "100", label="50-100%: 100%..min speed"), smin, label="MaxSecCondSpd (5.21.5.5.b)")
    # 5.21.5.3/.4 primary-secondary, constant-speed primary, variable-speed secondary
    c_raw = p.hll("100", p.lc2(tent, "100", t_hi, smin, t_lo, label="reverse P-only: 100% @140F .. min speed @135F"), smin, label="condensation limit")
    c_max = p.sw(p.and_(sec_en, nc_run, label="secondary enabled & NC enabled"), c_raw, "100", label="MaxSecCondSpd (5.21.5.3/.4)")
    ps_var = p.and_("!" + po, pvsd, label="p-s with variable primary")
    p.sw(ps_var, d_min, "0", out=mpc, label="MinPriCondSpd (disabled: B-MinPriPumpSpd; 0 = no limit)")
    ps_const = p.and_("!" + po, "!" + pvsd, svsd, label="p-s constant primary, variable secondary")
    p.sw(ps_var, d_max, p.sw(ps_const, c_max, "100"), out=msc, label="MaxSecCondSpd")
    p.new_page("bypass")
    kig = p.sw(pri_run, ki, "0", label="Ki gated: loop enabled when any HW pump proven")
    pid = p.pid(kp, kig, flow_p, mfsp, stup="50", label="5.21.8.3 reverse acting flow loop, biased 100% at enable (E = SP - flow)")
    pos = p.mx(pid, mcv, label="5.21.8.5 larger of MinFlowVlvPos and MinCondVlvPos")
    p.sw(p.and_(po, hbyp, label="primary-only with bypass"), p.sw(pri_run, pos, "100", label="5.21.8.6 open when no pump proven"), "0", out=byp,
         label="Min-flow bypass valve command")
    return p


# ================================================================================================
# P5  g36hw_alarms : 5.21.10 alarms; 5.1.15.5 fault and hand-operation detection feeding rotation
# ================================================================================================
def prog_alarms(reg, base=50000):
    p = Prog(reg, "g36hw_alarms", "G36 5.21.10 alarms and 5.1.15.5 equipment fault / hand detection")
    p.seq = base
    nc = par(p, "n_cond", "n", "", 2)
    ded = par(p, "cfg_ded", "n", "", 0, kind="BV")
    fb_end = par(p, "cfg_vlv_endsw", "Boiler isolation valves have open/closed end-switch feedback", "", 0, kind="BV")
    sensc = {}
    rst = inp(p, "flt_reset", "Operator reset of latched equipment faults / hand flags", "", 0, kind="BV")
    st_sp = inp(p, "st_sp", "Plant HWST setpoint", C, 82.2)
    sp_c = inp(p, "sp_cond", "Condensing boiler setpoint", C, 82.2)
    sp_n = inp(p, "sp_nc", "Non-condensing boiler setpoint", C, 82.2)
    dtb = par(p, "bflt_dt", "Boiler low-temperature fault: boiler dT below (10 F)", "K", dF(10))
    low = par(p, "blow_dev", "Boiler leaving temp low deviation (15 F)", "K", dF(15))
    p.new_page("pumps")
    groups = [("Primary", "pp", "pp_cmd", "pp_st"), ("Secondary", "sp", "sp_cmd", "sp_st")]

    def pump_alarm(tag, cmd, st, ns, i):
        # 5.21.10.5.a commanded on, status off: Level 2 (evaluated after 15 s commanded, status wrong for 15 s)
        a2 = p.dom("15", p.and_(p.dom("15", cmd, label=f"{tag} commanded on 15 s"), "!" + st, label=f"{tag} on & no status"), out=outp(p, f"{ns}_a2_{i}", f"{tag} pump alarm: commanded on, status off (Level 2)", "", "BV"), label=f"{tag} L2")
        # 5.21.10.5.b commanded off, status on: Level 4 (evaluated after 60 s commanded off, 15 s)
        a4 = p.dom("15", p.and_(p.dom("60", "!" + cmd, label=f"{tag} commanded off 60 s"), st, label=f"{tag} off & status"), out=outp(p, f"{ns}_a4_{i}", f"{tag} pump alarm: commanded off, status on (Level 4)", "", "BV"), label=f"{tag} L4")
        # 5.1.15.5.b.1.i faulted: status mismatch for 3 s after 15 s while commanded on (latched until operator reset)
        f_in = p.dom("3", p.and_(p.dom("15", cmd, label=f"{tag} commanded 15 s (fault)"), "!" + st, label=f"{tag} fault in"), label=f"{tag} fault 3 s")
        flt = outp(p, f"{ns}_flt{i}", f"{tag} pump faulted (latched)", "", "BV")
        p.latch(f_in, rst, out=flt, label=f"{tag} fault latch")
        # 5.1.15.5.c hand operation: status on 15 s after 60 s commanded off (latched until operator reset)
        h_in = p.dom("15", p.and_(p.dom("60", "!" + cmd, label=f"{tag} off 60 s (hand)"), st, label=f"{tag} hand in"), label=f"{tag} hand 15 s")
        hnd = outp(p, f"{ns}_hand{i}", f"{tag} pump on in hand (latched; Level 4)", "", "BV")
        p.latch(h_in, rst, out=hnd, label=f"{tag} hand latch")

    for tag, ns, ck, sk in groups:
        for i in range(1, MAXP + 1):
            cmd = inp(p, f"{ck}{i}", f"{tag} pump {i} command", "", 0, kind="BV")
            st = inp(p, f"{sk}{i}", f"{tag} pump {i} status", "", 0, kind="BV")
            pump_alarm(f"{tag} {i}", cmd, st, ns, i)
    p.new_page("boilers")
    for i in range(1, MAXB + 1):
        vlv = inp(p, f"b_vlv{i}", f"Boiler {i} isolation valve / dedicated pump command", "", 0, kind="BV")
        ben = inp(p, f"b_en{i}", f"Boiler {i} enable", "", 0, kind="BV")
        bps = inp(p, f"bp_st{i}", f"Boiler {i} dedicated primary pump status", "", 0, kind="BV")
        alm = inp(p, f"b_alm{i}", f"Boiler {i} in alarm", "", 0, kind="BV")
        vo = inp(p, f"bv_open{i}", f"Boiler {i} isolation valve open end switch", "", 0, kind="BV")
        vc = inp(p, f"bv_clsd{i}", f"Boiler {i} isolation valve closed end switch", "", 0, kind="BV")
        bt = inp(p, f"bt{i}", f"Boiler {i} supply temperature", C, 80)
        br = inp(p, f"bret{i}", f"Boiler {i} entering (return) temperature", C, 60)
        isc = p.cmp(nc, repr(i - 0.5), label=f"boiler {i} condensing")
        # dedicated primary pump (cmd = valve/pump command)
        dcmd = p.and_(ded, vlv, label=f"boiler {i} dedicated pump command")
        f_in = p.dom("3", p.and_(p.dom("15", dcmd, label=f"b{i} pump cmd 15 s"), "!" + bps, label=f"b{i} pump no status"), label=f"b{i} pump fault 3 s")
        pf = outp(p, f"bp_flt{i}", f"Boiler {i} dedicated primary pump faulted (latched)", "", "BV")
        p.latch(f_in, rst, out=pf, label=f"b{i} pump fault latch")
        a2 = p.dom("15", p.and_(p.dom("15", dcmd, label=f"b{i} p on 15"), "!" + bps), out=outp(p, f"bp_a2_{i}", f"Boiler {i} dedicated pump alarm: commanded on, status off (Level 2)", "", "BV"), label=f"b{i} pump L2")
        a4 = p.dom("15", p.and_(p.dom("60", p.and_(ded, "!" + vlv, label=f"b{i} pump cmd off"), label=f"b{i} p off 60"), bps), out=outp(p, f"bp_a4_{i}", f"Boiler {i} dedicated pump alarm: commanded off, status on (Level 4)", "", "BV"), label=f"b{i} pump L4")
        # boiler alarm Level 2 (5.21.10.3)
        p.xfer(alm, out=outp(p, f"b_a2_{i}", f"Boiler {i} alarm (Level 2)", "", "BV"), label=f"b{i} boiler alarm L2")
        # isolation valve end-switch alarms (5.21.10.6): status differs from command for 90 s, evaluated after 90 s commanded
        vcmd = p.and_("!" + ded, vlv, fb_end, label=f"b{i} valve cmd open (end switches)")
        vopen_c = p.and_(p.dom("90", vcmd, label=f"b{i} v cmd open 90"), "!" + vo, label=f"b{i} valve not open")
        p.dom("90", vopen_c, out=outp(p, f"bv_a2_{i}", f"Boiler {i} isolation valve alarm: commanded open, not open (Level 2)", "", "BV"), label=f"b{i} valve L2")
        vcl_c = p.and_(p.dom("90", p.and_("!" + ded, "!" + vlv, fb_end), label=f"b{i} v cmd closed 90"), "!" + vc, label=f"b{i} valve not closed")
        p.dom("90", vcl_c, out=outp(p, f"bv_a4_{i}", f"Boiler {i} isolation valve alarm: commanded closed, not closed (Level 4)", "", "BV"), label=f"b{i} valve L4")
        # boiler low leaving temperature: 15 F below setpoint for 15 min and enabled > 15 min (Level 3, 5.21.10.4);
        # with boiler dT < 10 F it is also a boiler fault (5.1.15.5.b.1.iii.c); valve not open 90 s after command is a fault (.b)
        spb = p.sw(isc, sp_c, sp_n, label=f"boiler {i} setpoint")
        lowc = p.cmp(p.sub(spb, low, label=f"b{i} SP-15F"), bt, label=f"b{i} leaving temp 15 F low")
        lowt15 = p.dom("900", p.and_(lowc, ben, label=f"b{i} low & enabled"), label=f"b{i} low temp 15 min")
        lowt = p.and_(lowt15, p.dom("900", ben, label=f"b{i} enabled 15 min"), label=f"b{i} 5.21.10.4 condition")
        p.xfer(lowt, out=outp(p, f"b_a3_{i}", f"Boiler {i} low leaving HW temperature (Level 3)", "", "BV"), label=f"b{i} L3")
        lowdt = p.cmp(dtb, p.sub(bt, br, label=f"b{i} dT"), label=f"b{i} dT < 10 F")
        bf_in = p.or_(p.and_(lowt15, lowdt, label=f"b{i} low temp & low dT"), vopen_c, label=f"b{i} boiler/valve fault in")
        bf = outp(p, f"bv_flt{i}", f"Boiler {i} isolation valve faulted / boiler low-temperature fault (latched)", "", "BV")
        p.latch(bf_in, rst, out=bf, label=f"b{i} boiler fault latch")
    p.new_page("valves")
    byp = inp(p, "byp_cmd", "Min-flow bypass valve command", "%", 0)
    bfb = inp(p, "byp_fb", "Min-flow bypass valve position feedback", "%", 0)
    d = p.sub(byp, bfb, label="bypass cmd - feedback")
    ad = p.mx(d, p.mul(d, "-1"), label="|cmd - feedback|")
    p.dom("90", p.cmp(ad, "10"), out=outp(p, "byp_a2", "Bypass valve alarm: position feedback differs from command by > 10% for 90 s (Level 2)", "", "BV"), label="5.21.10.7 valve position alarm")
    p.new_page("sensors")
    sens = [("hwst", "Common HWST", True), ("hwrt", "Primary HWRT", True), ("shwrt", "Secondary HWRT", False), ("t_ent", "Boiler entering temp", True),
            ("t_sec_dec", "Secondary temp downstream of decoupler", False)] + [(f"bt{i}", f"Boiler {i} supply temp", False) for i in range(1, MAXB + 1)]
    l2, l3 = [], []
    for key, nm, ctl in sens:
        t = inp(p, key, nm, C, 60)
        used = par(p, f"sf_ctl_{key}", f"{nm} used for control (1) / monitoring only (0)", "", 1 if ctl else 0, kind="BV")
        fail = p.cmp(repr(F2C(0)), t, label=f"{nm} < 0 F")
        f = outp(p, f"sf_{key}", f"{nm} sensor failure (reading < 0 F)", "", "BV")
        p.xfer(fail, out=f, label=f"{nm} failed")
        l2.append(p.and_(f, used, label=f"{nm} L2"))
        l3.append(p.and_(f, "!" + used, label=f"{nm} L3"))
    for key, nm in (("dp1", "HW DP sensor 1"), ("dp2", "HW DP sensor 2"), ("dp3", "HW DP sensor 3"), ("dp_local", "Local HW DP sensor"),
                    ("flow_p", "Primary flow meter"), ("flow_s", "Secondary flow meter"), ("dec_flow", "Decoupler flow meter")):
        m = inp(p, f"ma_lo_{key}", f"{nm} feedback < 2 mA (from AI diagnostic)", "", 0, kind="BV")
        used = par(p, f"sf_ctl_{key}", f"{nm} used for control (1) / monitoring only (0)", "", 1, kind="BV")
        l2.append(p.and_(m, used, label=f"{nm} L2"))
        l3.append(p.and_(m, "!" + used, label=f"{nm} L3"))
    sens_a2_pt = outp(p, "sens_a2", "Sensor failure, sensor used for control (Level 2)", "", "BV")
    p.or_(*l2, out=sens_a2_pt, label="any control sensor failed")
    p.or_(*l3, out=outp(p, "sens_a3", "Sensor failure, monitoring-only sensor (Level 3)", "", "BV"), label="any monitoring sensor failed")
    # ---- SystemOK (5.1.19.2-.4) and plant proven on : consumed by the zone / VAV / AHU areas for hierarchical suppression ----
    p.new_page("system_ok")
    en = inp(p, "en", "Boiler plant enabled", "", 0, kind="BV")
    dist = inp(p, "dist_run", "Any HW pump distribution loop pump proven on", "", 0, kind="BV")
    hwst = inp(p, "hwst", "Common HWST", C, 80)
    band = par(p, "sok_band", "SystemOK: HWST must be within this of the setpoint (designer value; default eHWT 5 F)", "K", dF(5))
    dband = par(p, "sok_dp_band", "SystemOK: DP must be within this of HW-DPmax (designer value; default eDP 2 psi)", "kPa", psi(2))
    dpuse = par(p, "sok_use_dp", "SystemOK: plant is DP controlled (include DP in 'achieving setpoint')", "", 1, kind="BV")
    minb = par(p, "sok_min_boilers", "SystemOK: minimum number of healthy boilers needed to serve the load (designer threshold)", "#", 1)
    inh = par(p, "sok_inh_sens", "SystemOK: a failed control sensor (Level 2) inhibits SystemOK", "", 1, kind="BV")
    dpmax = par(p, "dp_max", "n", "kPa", psi(10))
    hlt = [inp(p, f"b_hlt{i}", f"Boiler {i} healthy", "", 0, kind="BV") for i in range(1, MAXB + 1)]
    bens = [inp(p, f"b_en{i}", f"Boiler {i} enable", "", 0, kind="BV") for i in range(1, MAXB + 1)]
    dpok = []
    for k in range(1, 4):
        dpe = par(p, f"dp_en{k}", "n", "", 1 if k == 1 else 0, kind="BV")
        dpk = inp(p, f"dp{k}", f"HW differential pressure sensor {k}", "kPa", 0)
        dpok.append(p.or_("!" + dpe, p.cmp(dpk, p.sub(dpmax, dband, label=f"DPmax - band {k}"), label=f"DP{k} achieving setpoint"), label=f"DP sensor {k} satisfied"))
    plant_on = outp(p, "plant_on", "Heating hot-water plant proven ON (enabled, a boiler enabled, a distribution pump proven)", "", "BV")
    p.and_(en, p.or_(*bens, label="a boiler enabled"), dist, out=plant_on, label="5.1.19.3.a proven ON")
    achieving = p.and_(p.cmp(hwst, p.sub(st_sp, band, label="SP - band"), label="HWST achieving setpoint"), p.or_("!" + dpuse, p.and_(*dpok, label="all DP sensors satisfied")), label="achieving setpoints")
    ach5 = p.dom("300", p.and_(achieving, plant_on, label="achieving & on"), label="5.1.19.3.b achieving setpoint for 5 minutes")
    healthy_ok = gei(p, p.add(*hlt, label="healthy boilers"), minb, label="enough boilers available (5.1.19.4)")
    p.and_(plant_on, ach5, healthy_ok, "!" + p.and_(inh, sens_a2_pt, label="sensor failure inhibits"),
           out=outp(p, "system_ok", "Heating hot-water SystemOK (5.1.19)", "", "BV", default=1), label="5.1.19.3 SystemOK")
    return p


# ================================================================================================
# P6  g36hw_monitor : 5.21.9 performance monitoring
# ================================================================================================
def accumulate(p, ns, label, pls, add_val, roll, reset_all, peak=False, unit=""):
    """Year-to-date accumulator and previous-year register.  Every sample pulse the YTD value grows by `add_val`
    (peak: max with the value).  `roll` (year rollover, operator/schedule BV) copies YTD to previous-year and zeros
    YTD; `reset_all` zeros both (operator)."""
    ytd = sav(p, f"{ns}ytd_reg", f"{label} year-to-date", unit)
    prev = sav(p, f"{ns}prev_reg", f"{label} previous year", unit)
    if peak:
        grown = p.mx(ytd, add_val, label=f"{label} peak")
        nxt = p.sw(pls, grown, ytd, label=f"{label} sample")
    else:
        nxt = p.sw(pls, p.add(ytd, add_val, label=f"{label} + sample"), ytd, label=f"{label} sample")
    p.sw(roll, ytd, p.sw(reset_all, "0", prev, label=f"{label} prev reset"), out=prev, label=f"{label} previous-year register")  # prev <- old ytd
    p.sw(p.or_(roll, reset_all, label=f"{label} roll or reset"), "0", nxt, out=ytd, label=f"{label} YTD register")
    return ytd, prev


def prog_monitor(reg, base=60000):
    p = Prog(reg, "g36hw_monitor", "G36 5.21.9 performance monitoring")
    p.seq = base
    nc = par(p, "n_cond", "n", "", 2)
    qsec = par(p, "q_sec", "n", "", 0, kind="BV")
    ps_df_c = par(p, "df_c", "n", "L/s", 12)
    ps_df_n = par(p, "df_n", "n", "L/s", 12)
    gcf = par(p, "gas_cf", "Gas heating value conversion (default 1000 Btu/ft3 = 10.349 kW per m3/h)", "kW per m3/h", round(GAS_KW_PER_M3H, 4))
    bfm = par(p, "bflow_mode", "FLOWB: 1 = individual boiler flow meters, 2 = proportional to design flow from primary meter, 3 = design flow", "", 2)
    t_s = par(p, "mon_period", "Calculation/sample delay (calculations at least every 30 s; the pulse adds one PT scan)", "s", 29)
    scan = par(p, "scan_time", "PT program cycle time (s), used to integrate over the sample period", "s", 0.2)
    hwst = inp(p, "hwst", "Common HW supply temperature (PHWST)", C, 80)
    hwrt = inp(p, "hwrt", "Primary HW return temperature (PHWRT)", C, 60)
    shwst = inp(p, "shwst", "Secondary HW supply temperature leaving plant (SHWST)", C, 80)
    shwrt = inp(p, "shwrt", "Secondary HW return temperature (SHWRT)", C, 60)
    flow_p = inp(p, "flow_p", "Primary circuit HW flow FLOWp", "L/s", 0)
    flow_s = inp(p, "flow_s", "Secondary circuit HW flow FLOWs", "L/s", 0)
    gas = inp(p, "gas_rate", "Natural gas flow (from pulse meter), m3/h", "m3/h", 0)
    roll = inp(p, "stat_year_roll", "Year rollover trigger (copy year-to-date to previous year)", "", 0, kind="BV")
    rst = inp(p, "stat_reset", "Operator reset of all statistics", "", 0, kind="BV")
    qd = outp(p, "q_actual", "Total plant load Qactual", "kW")
    gk = outp(p, "gas_kw", "Total plant gas use", "kW")
    eff = outp(p, "plant_eff", "Plant thermal efficiency (load / gas use)", "kW/kW")
    en = inp(p, "en", "Boiler plant enabled", "", 0, kind="BV")
    p.new_page("plant")
    # 5.21.9.2 gas use
    p.mul(gas, gcf, out=gk, label="5.21.9.2 gas use (kW)")
    # 5.21.9.3 / .4 plant load
    fl = p.sw(qsec, flow_s, flow_p, label="flow meter used")
    dT = p.sw(qsec, p.sub(shwst, shwrt, label="SHWST - SHWRT"), p.sub(hwst, hwrt, label="PHWST - PHWRT"), label="plant dT")
    p.mul(p.mul(fl, dT), KQS, out=qd, label="5.21.9.3/.4 Qactual = 0.49*FLOW*dT (SI)")
    # 5.21.9.6 efficiency
    p.div(qd, p.mx(gk, "0.001", label="guard"), out=eff, label="5.21.9.6 thermal efficiency")
    pls = pulse_gen(p, "mpls", t_s, label="monitoring sample pulse")
    roll = p.blk("SingleShot", [roll], label="year rollover edge")
    rst = p.blk("SingleShot", [rst], label="operator reset edge")
    h = p.div(p.add(t_s, scan, label="sample period incl. one scan"), "3600", label="sample period in hours")
    qpos = p.mx(qd, "0", label="Q >= 0")
    # 5.21.9.7.b plant statistics
    p.new_page("plant_stats")
    for key, lab, val, pk, un in (("rt", "Plant runtime", p.sw(en, h, "0", label="runtime increment"), False, "h"),
                                  ("en", "Plant energy use", p.mul(gk, h, label="gas kWh increment"), False, "kWh"),
                                  ("ld", "Plant cumulative load", p.mul(qpos, h, label="load kWh increment"), False, "kWh"),
                                  ("pk", "Plant peak demand", qpos, True, "kW")):
        y, pr = accumulate(p, f"pl_{key}_", lab, pls, val, roll, rst, peak=pk, unit=un)
        outp(p, f"pl_{key}_ytd", f"{lab} year-to-date", un)
        p.xfer(y, out=p.local[f"pl_{key}_ytd"], label=f"{lab} YTD out")
        outp(p, f"pl_{key}_prev", f"{lab} previous year", un)
        p.xfer(pr, out=p.local[f"pl_{key}_prev"], label=f"{lab} previous-year out")
    for sfx in ("ytd", "prev"):
        e_ = p.div(p.local[f"pl_ld_{sfx}"], p.mx(p.local[f"pl_en_{sfx}"], "0.001", label="guard"), label=f"actual efficiency {sfx}")
        p.xfer(e_, out=outp(p, f"pl_eff_{sfx}", f"Plant actual efficiency {'year-to-date' if sfx == 'ytd' else 'previous year'}", "kWh/kWh"), label=f"efficiency {sfx} out")
    avg_ytd = p.div(p.local["pl_ld_ytd"], p.mx(p.local["pl_rt_ytd"], "0.001", label="guard"), label="avg demand")
    p.xfer(avg_ytd, out=outp(p, "pl_avg_ytd", "Plant average demand year-to-date", "kW"), label="plant avg demand YTD")
    p.new_page("boilers")
    # 5.21.9.5 boiler load
    isc = []
    ben, vlv, bt, br, bfl = [], [], [], [], []
    for i in range(1, MAXB + 1):
        ben.append(inp(p, f"b_en{i}", f"Boiler {i} enable", "", 0, kind="BV"))
        vlv.append(inp(p, f"b_vlv{i}", f"Boiler {i} isolation valve / dedicated pump command", "", 0, kind="BV"))
        bt.append(inp(p, f"bt{i}", f"Boiler {i} supply temperature", C, 80))
        br.append(inp(p, f"bret{i}", f"Boiler {i} entering temperature", C, 60))
        bfl.append(inp(p, f"bflow{i}", f"Boiler {i} flow meter", "L/s", 0))
        isc.append(p.cmp(nc, repr(i - 0.5), label=f"boiler {i} condensing"))
    w = [p.mul(vlv[k], p.sw(isc[k], ps_df_c, ps_df_n), label=f"design flow of open boiler {k+1}") for k in range(MAXB)]
    wsum = p.mx(p.add(*w, label="sum design flows of operating boilers"), "0.001", label="guard")
    for k in range(MAXB):
        i = k + 1
        prop = p.mul(flow_p, p.div(w[k], wsum, label=f"b{i} share"), label=f"b{i} FLOWB proportional to design flow")
        fb = p.sw(p.cmp(bfm, "1.5"), p.sw(p.cmp(bfm, "2.5"), w[k], prop, label=f"b{i} FLOWB mode 2/3"), bfl[k], label=f"b{i} FLOWB")
        qb = outp(p, f"qb{i}", f"Boiler {i} load", "kW")
        p.mul(p.mul(p.sw(ben[k], fb, "0"), p.sub(bt[k], br[k]), label=f"b{i} FLOW*dT"), KQS, out=qb, label=f"b{i} 5.21.9.5 QD")
        for key, lab, val, pk, un in ((f"b{i}rt", f"Boiler {i} runtime", p.sw(ben[k], h, "0"), False, "h"),
                                      (f"b{i}ld", f"Boiler {i} cumulative load", p.mul(p.mx(qb, "0"), h), False, "kWh"),
                                      (f"b{i}pk", f"Boiler {i} peak demand", p.mx(qb, "0"), True, "kW")):
            y, pr = accumulate(p, f"{key}_", lab, pls, val, roll, rst, peak=pk, unit=un)
            outp(p, f"{key}_ytd", f"{lab} year-to-date", un)
            p.xfer(y, out=p.local[f"{key}_ytd"], label=f"{lab} YTD out")
            outp(p, f"{key}_prev", f"{lab} previous year", un)
            p.xfer(pr, out=p.local[f"{key}_prev"], label=f"{lab} previous-year out")
        avg = p.div(p.local[f"b{i}ld_ytd"], p.mx(p.local[f"b{i}rt_ytd"], "0.001"), label=f"b{i} avg demand")
        p.xfer(avg, out=outp(p, f"b{i}avg_ytd", f"Boiler {i} average demand year-to-date", "kW"), label=f"b{i} avg demand YTD")
    return p


# ================================================================================================
# P7  g36hw_afdd : 5.21.11 automatic fault detection and diagnostics (FC#1 - FC#14)
# ================================================================================================
def window_count(p, ns, event, pls, nbins=12, label=""):
    """Number of events in the previous 60 minutes, kept as 12 five-minute bins (moving window of 5-min
    granularity).  `pls` = 5-min pulse.  Returns the total including the current bin."""
    cur = sav(p, f"{ns}cur", f"{label} events in current bin")
    bins = [sav(p, f"{ns}b{k}", f"{label} bin {k}") for k in range(1, nbins)]
    for k in range(nbins - 1, 0, -1):
        src = cur if k == 1 else bins[k - 2]
        p.sw(pls, src, bins[k - 1], out=bins[k - 1], label=f"{label} bin {k}")
    p.sw(pls, event, p.add(cur, event, label=f"{label} bin + event"), out=cur, label=f"{label} current bin")
    return p.add(cur, *bins, label=f"{label} events in last 60 min")


def prog_afdd(reg, base=70000):
    p = Prog(reg, "g36hw_afdd", "G36 5.21.11 hot water plant AFDD")
    p.seq = base
    nc = par(p, "n_cond", "n", "", 2)
    nn = par(p, "n_nc", "n", "", 0)
    po = par(p, "cfg_po", "n", "", 1, kind="BV")
    hbyp = par(p, "has_bypass", "n", "", 1, kind="BV")
    sflow = par(p, "cfg_sec_flow", "n", "", 1, kind="BV")
    dpmax = par(p, "dp_max", "n", "kPa", psi(10))
    # operator-adjustable internal variables (5.21.11.5), standard defaults
    e_t = par(p, "afdd_e_hwt", "eHWT temperature error threshold (5 F)", "K", dF(5))
    e_dp = par(p, "afdd_e_dp", "eDP differential pressure error threshold (2 psi)", "kPa", psi(2))
    e_fm = par(p, "afdd_e_fm", "eFM flow error threshold (20 gpm)", "L/s", round(20 * GPM_TO_LS, 4))
    e_sp = par(p, "afdd_e_vfd", "eVFDSPD VFD speed error threshold", "%", 5)
    e_bv = par(p, "afdd_e_mfbv", "eMFBVP bypass valve position error threshold", "%", 5)
    etp = par(p, "afdd_etprecharge", "ETPreChargePress expansion tank pre-charge pressure (mechanical schedule)", "kPa", psi(12))
    cdt = par(p, "afdd_condtemp", "CondTemp boiler condensing temperature threshold (135 F)", C, F2C(135))
    bsm = par(p, "afdd_bstartsmax", "BStartsMAX (2)", "#", 2)
    osm = par(p, "afdd_osmax", "OSMAX (2)", "#", 2)
    sgm = par(p, "afdd_stagemax", "StageMAX (2)", "#", 2)
    sdel = par(p, "afdd_stagedelay", "StageDelay (30 min)", "min", 30)
    adel = par(p, "afdd_alarmdelay", "AlarmDelay (30 min)", "min", 30)
    tmd = par(p, "afdd_testdelay", "TestModeDelay (120 min)", "min", 120)
    smp = par(p, "afdd_sample_s", "AFDD rolling-average sampling period (1 min; the 5-sample window follows)", "s", 60)
    gauge_on = par(p, "afdd_has_gauge", "System gauge pressure is monitored", "", 0, kind="BV")
    # inputs
    hwst = inp(p, "hwst", "Common HWST", C, 80)
    hwrt = inp(p, "hwrt", "HWRT average boiler entering water temperature", C, 60)
    st_sp = inp(p, "st_sp", "HWST setpoint", C, 82.2)
    flow_p = inp(p, "flow_p", "FLOWp", "L/s", 0)
    flow_s = inp(p, "flow_s", "FLOWs", "L/s", 0)
    gauge = inp(p, "gauge", "HW system gauge pressure", "kPa", 0)
    byp = inp(p, "byp_cmd", "MFBPV", "%", 0)
    mfsp = inp(p, "minflow_sp", "HW-MinFlowSP", "L/s", 0)
    pri_run = inp(p, "pri_run", "StatusPHWP", "", 0, kind="BV")
    sec_run = inp(p, "sec_run", "StatusSHWP", "", 0, kind="BV")
    pspd = inp(p, "pri_spd", "Primary pump speed", "%", 0)
    sspd = inp(p, "sec_spd", "Secondary pump speed", "%", 0)
    stage = inp(p, "stage", "Plant stage", "", 0)
    maint = inp(p, "afdd_maint", "All associated equipment in maintenance mode (suspends evaluation)", "", 0, kind="BV")
    test = inp(p, "afdd_test", "AFDD test mode request", "", 0, kind="BV")
    dps, dpe = [], []
    for k in range(1, 4):
        dps.append(inp(p, f"dp{k}", f"HW differential pressure sensor {k}", "kPa", 0))
        dpe.append(par(p, f"dp_en{k}", "n", "", 1 if k == 1 else 0, kind="BV"))
    vlv, ben, bt, br = [], [], [], []
    for i in range(1, MAXB + 1):
        vlv.append(inp(p, f"b_vlv{i}", f"Boiler {i} isolation valve / pump command", "", 0, kind="BV"))
        ben.append(inp(p, f"b_en{i}", f"Boiler {i} enable", "", 0, kind="BV"))
        bt.append(inp(p, f"bt{i}", f"Boiler {i} supply temperature", C, 80))
        br.append(inp(p, f"bret{i}", f"Boiler {i} entering temperature", C, 60))
    sup = [par(p, f"fc_sup{n}", f"AFDD FC#{n} alarm suppressed by operator", "", 0, kind="BV") for n in range(1, 15)]
    # ---- Operating State (5.21.11.2) ---------------------------------------------------------------
    p.new_page("state")
    nopen = p.add(*vlv, label="boilers with open valve / running pump")
    dp_run = p.sw(po, pri_run, sec_run, label="DP-controlled group pumps", kind="BV")
    any_pump = p.sw(po, pri_run, sec_run, label="OS pump status: PHW if primary-only, SHW if primary-secondary (5.21.11.2)", kind="BV")
    os1 = p.and_(p.cmp("0.5", nopen, label="no valve open"), "!" + any_pump, label="OS#1 disabled")
    os2 = p.and_(eqc(p, nopen, 1, label="one open"), any_pump, label="OS#2 one boiler enabled")
    os3 = p.and_(p.cmp(nopen, "1.5", label="more than one open"), any_pump, label="OS#3 more than one boiler enabled")
    osn = p.add(p.mul(os2, "2"), p.mul(os3, "3"), os1, label="Operating State number (0 = transitional)")
    # sampling: 1-minute sampling, 5-minute rolling average
    spl = pulse_gen(p, "spl", smp, label="AFDD sample pulse (1 min)")
    hwstA = roll_avg(p, "a_hwst_", hwst, 60, 5, C, pls=spl)
    hwrtA = roll_avg(p, "a_hwrt_", hwrt, 60, 5, C, pls=spl)
    flowpA = roll_avg(p, "a_fp_", flow_p, 60, 5, "L/s", pls=spl)
    flowsA = roll_avg(p, "a_fs_", flow_s, 60, 5, "L/s", pls=spl)
    gaugeA = roll_avg(p, "a_pg_", gauge, 60, 5, "kPa", pls=spl)
    dpA = [roll_avg(p, f"a_dp{k}_", dps[k - 1], 60, 5, "kPa", pls=spl) for k in (1, 2, 3)]
    btA = [roll_avg(p, f"a_bt{i}_", bt[i - 1], 60, 5, C, pls=spl) for i in range(1, MAXB + 1)]
    brA = [roll_avg(p, f"a_br{i}_", br[i - 1], 60, 5, C, pls=spl) for i in range(1, MAXB + 1)]
    # ---- counters (60-min moving window, 5-min bins) --------------------------------------------------
    p.new_page("counters")
    pls5 = pulse_gen(p, "p5", 300, label="5-min bin pulse")
    osprev = sav(p, "osprev", "previous Operating State")
    os_chg = p.cmp(p.mx(p.sub(osn, osprev), p.mul(p.sub(osn, osprev), "-1")), "0.5", label="OS changed")
    os_ev = p.blk("SingleShot", [os_chg], label="OS change event")
    stprev = sav(p, "stprev", "previous stage")
    st_chg = p.cmp(p.mx(p.sub(stage, stprev), p.mul(p.sub(stage, stprev), "-1")), "0.5", label="stage changed")
    st_ev = p.blk("SingleShot", [st_chg], label="stage change event")
    n_os = window_count(p, "wos_", os_ev, pls5, label="OS changes")
    n_st = window_count(p, "wst_", st_ev, pls5, label="stage changes")
    n_bs = [window_count(p, f"wb{i}_", p.blk("SingleShot", [ben[i - 1]], label=f"boiler {i} start"), pls5, label=f"boiler {i} starts") for i in range(1, MAXB + 1)]
    # suspension (5.21.11.9)
    p.new_page("suspend")
    tr = p.blk("SingleShot", [test], label="test mode request edge")
    tmode = p.dob(p.mul(tmd, "60"), tr, label="test mode window (TestModeDelay)")
    sdel_s = p.sw(tmode, "0", p.mul(sdel, "60"), label="StageDelay (s)")
    adel_s = p.sw(tmode, "0", p.mul(adel, "60"), label="AlarmDelay (s)")
    stage_susp = p.dob(sdel_s, st_ev, label="suspend StageDelay after a stage change")
    base_ok = p.and_("!" + maint, "!" + stage_susp, label="evaluation not suspended (maintenance, stage change)")
    pumps_on_ok = p.and_(base_ok, any_pump, label="not suspended and pumps operating (5.21.11.9.a)")
    # ---- fault conditions (5.21.11.6) ------------------------------------------------------------------
    p.new_page("faults")
    outs = {}

    def fault(n, name, cond, applies, extra_ok=None, ok=None):
        """AlarmDelay confirmation (5.21.11.11), OS applicability (5.21.11.10) and operator suppression."""
        chk = p.and_(cond, applies, ok if ok is not None else pumps_on_ok, "!" + sup[n - 1], label=f"FC#{n} armed") if extra_ok is None else \
            p.and_(cond, applies, ok if ok is not None else pumps_on_ok, extra_ok, "!" + sup[n - 1], label=f"FC#{n} armed")
        o = outp(p, f"fc{n}", f"AFDD FC#{n}: {name} (Level 3)", "", "BV")
        p.dom(adel_s, chk, out=o, label=f"FC#{n} confirmed for AlarmDelay")
        outs[n] = o
        return o

    os23 = p.or_(os2, os3, label="OS#2 or OS#3")
    os123 = p.or_(os1, os2, os3, label="OS#1-#3")
    # FC#1 DP high with pumps off (each DP sensor) : OS 1  (exempt from 'pumps operating' suspension - equation needs pumps off)
    fc1 = []
    for k in range(1, 4):
        c = p.and_(p.cmp(dpA[k - 1], e_dp, label=f"DPavg{k} > eDP"), "!" + dp_run, dpe[k - 1], label=f"FC1 sensor {k}")
        fc1.append(c)
    fault(1, "differential pressure too high with the hot water pumps off", p.or_(*fc1, label="FC1 any sensor"), os1, ok=base_ok)
    fault(2, "primary hot water flow too high with the pumps off", p.cmp(flowpA, e_fm, label="FLOWp avg > eFM"), p.and_(os1, "!" + pri_run, label="OS1 & primary off"), ok=base_ok)
    fault(3, "secondary hot water flow too high with the secondary pumps off",
          p.cmp(flowsA, e_fm, label="FLOWs avg > eFM"), p.and_(os1, "!" + sec_run, "!" + po, sflow, label="OS1 & secondary off"), ok=base_ok)
    spd = p.sw(po, pspd, sspd, label="SpeedHWP")
    fc4 = []
    for k in range(1, 4):
        c = p.and_(p.cmp(p.sub(dpmax, e_dp), dpA[k - 1], label=f"DPavg{k} < DPsp - eDP"),
                   p.cmp(spd, p.sub("99", e_sp), label="Speed >= 99% - eVFD"), dpe[k - 1], label=f"FC4 sensor {k}")
        fc4.append(c)
    fault(4, "differential pressure too low with pumps at full speed", p.or_(*fc4, label="FC4 any sensor"), os23)
    fault(5, "primary flow too low with the minimum flow bypass valve fully open",
          p.and_(p.cmp(p.sub(mfsp, e_fm), flowpA, label="FLOWp avg < MinFlowSP - eFM"), p.cmp(byp, p.sub("99", e_bv), label="MFBPV >= 99% - eMFBVP"),
                 po, hbyp, label="FC5 cond"), os23)
    fault(6, "hot water supply temperature too low", p.cmp(st_sp, p.add(hwstA, e_t, label="HWST avg + eHWT"), label="HWSTavg + eHWT < HWSTSP"), os23)
    fault(7, "hot water system gauge pressure too low", p.cmp(p.mul(etp, "0.9"), gaugeA, label="PGAUGE avg < 0.9 ETPreCharge"), os123, extra_ok=gauge_on, ok=base_ok)
    nc_pos = p.cmp(nc, "0.5", label="plant has condensing boilers")
    nn_pos = p.cmp(nn, "0.5", label="plant has non-condensing boilers")
    fault(8, "hot water return temperature too high for condensing to occur", p.cmp(p.sub(hwrtA, e_t), cdt, label="HWRTavg - eHWT > CondTemp"), os23, extra_ok=nc_pos)
    fault(9, "hot water return temperature too low, condensing likely", p.cmp(cdt, p.add(hwrtA, e_t), label="HWRTavg + eHWT < CondTemp"), os23, extra_ok=nn_pos)
    # FC#10 / FC#11: flag-weighted active boiler temperature vs common sensor (flags = valve open / pump on)
    nfl = p.mx(p.add(*vlv, label="sum flags"), "0.5", label="guard")
    avg_bt = p.div(p.add(*[p.mul(vlv[i], btA[i]) for i in range(MAXB)], label="sum flag*HWSTb"), nfl, label="flag-weighted boiler HWST")
    avg_br = p.div(p.add(*[p.mul(vlv[i], brA[i]) for i in range(MAXB)], label="sum flag*HWRTb"), nfl, label="flag-weighted boiler HWRT")
    d10 = p.sub(avg_bt, hwstA)
    d11 = p.sub(avg_br, hwrtA)
    fault(10, "active boiler HWST deviates from the common HWST", p.cmp(p.mx(d10, p.mul(d10, "-1")), e_t, label="|dev| > eHWT"), os2)
    fault(11, "active boiler HWRT deviates from the common boiler entering temperature", p.cmp(p.mx(d11, p.mul(d11, "-1")), e_t, label="|dev| > eHWT"), os2)
    fault(12, "too many changes in operating state", p.cmp(n_os, osm, label="OS > OSMAX"), os123, ok=base_ok)
    bs_any = p.or_(*[p.cmp(n_bs[i], bsm, label=f"StartsB{i+1} > BStartsMAX") for i in range(MAXB)], label="any boiler too many starts")
    fault(13, "too many boiler starts", bs_any, os23)
    fault(14, "too many stage changes", p.cmp(n_st, sgm, label="Stage > StageMAX"), os123, ok=base_ok)
    # keep previous values last
    p.new_page("history")
    p.xfer(osn, out=osprev, label="store previous OS")
    p.xfer(stage, out=stprev, label="store previous stage")
    p.local.update(dict(osn=osn, outs=outs, n_os=n_os, n_st=n_st, n_bs=n_bs))
    return p


# ================================================================================================
ORDER = [("requests", prog_requests), ("enable", prog_enable), ("staging", prog_staging), ("boilers", prog_boilers), ("pumps", prog_pumps), ("dpremote", prog_dpremote), ("secpumps", prog_secpumps), ("bypass", prog_bypass),
         ("alarms", prog_alarms), ("monitor", prog_monitor), ("afdd", prog_afdd)]


def _build(av_base, bv_base):
    reg = Reg(av_base, bv_base)
    out = {}
    for key, fn in ORDER:
        out[key] = fn(reg)
    return reg, out


def build_all(av_base=700, bv_base=700):
    """Build every hot-water-plant program with one registry (shared points get one instance number)."""
    if not _NAMES:
        _build(av_base, bv_base)       # dry pass: collect the first real name of every shared key
    reg = Reg(av_base, bv_base)
    out = {}
    for key, fn in ORDER:
        out[key] = fn(reg)
    return reg, out


if __name__ == "__main__":
    # standalone build of the hot-water plant area (area-local instance numbers AV/BV 700-): importable/hwplant/
    _out = os.path.join(os.path.dirname(HERE), "importable", "hwplant")
    _reg, _progs = build_all()
    for _k, _p in _progs.items():
        _errs, _warns = _p.build_zip(_out)
        _nb = sum(1 for _, b in _p.blocks if b["type"] not in ("Input", "Output", "Comment"))
        print(f"{_p.name:20s} blocks {_nb:4d} points {len(_p.points):4d} errors {len(_errs)} warnings {len(_warns)}")
    print("next AV", _reg.next["AV"], "next BV", _reg.next["BV"])
