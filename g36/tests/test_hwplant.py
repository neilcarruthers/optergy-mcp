"""
Offline tests for the hot-water-plant programs (ASHRAE Guideline 36-2021 Section 5.21), tools/prog_hwplant.py.

Run:  python3 tests/test_hwplant.py        (plain asserts; every test_* function is also pytest-compatible)

Two kinds of checks:
  REF   - Python reference models written directly from the standard (clause numbers in comments).  They do not
          look at the block graph.
  GRAPH - the generated block programs executed by tools/ddcsim.py (a model of the documented block semantics, NOT the
          Optergy engine) and compared with REF and with the numeric examples/defaults printed in the standard.
Nothing here connects to a controller.
"""
import math
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "vendor"))
import build_p864_project as gen          # noqa: E402

_ORIG_PARSE = gen.parse_param
_PCACHE = {}


def _fast_parse(raw, allow_unverified=False):
    k = (raw, allow_unverified)
    r = _PCACHE.get(k)
    if r is None:
        r = _PCACHE[k] = _ORIG_PARSE(raw, allow_unverified)
    return r


gen.parse_param = _fast_parse             # simulator speed only (pure function of the text)
import ddcsim                             # noqa: E402
import prog_hwplant as hw                 # noqa: E402
from prog_hwplant import dF, F2C, psi, KQ  # noqa: E402

# =====================================================================================================
# Harness
# =====================================================================================================


class Rig:
    def __init__(self, keys, dt=1.0, **par):
        self.reg, self.progs = hw.build_all()
        tmp = tempfile.mkdtemp(prefix="hwplant_")
        specs, pts = [], []
        for k in keys:
            b = self.progs[k].write(tmp)
            specs.append(b + ".spec.json")
            pts.append(b + ".points.json")
        self.sim = ddcsim.Sim(specs, pts, dt)
        self.dt = dt
        for k, v in par.items():
            self.put(k, v)

    def id(self, name):
        for key in ("hw." + name, name):
            if key in self.reg.shared:
                return self.reg.shared[key]["id"]
        raise KeyError(name)

    def put(self, name, v):
        self.sim.put(self.id(name), v)

    def get(self, name):
        return self.sim.get(self.id(name))

    def loc(self, prog, key):
        return self.progs[prog].local[key]

    def run(self, secs, hook=None):
        for _ in range(int(round(secs / self.dt))):
            if hook:
                hook(self)
            self.sim.scan()

    def set_runtime(self, prog, label, hours):
        p = self.progs[prog]
        seq = [b["seq"] for _, b in p.blocks if b["type"] == "Runtime" and b["name"] == label]
        assert len(seq) == 1, (label, seq)
        self.sim.state.setdefault((prog + "", seq[0]), {})
        self.sim.state[(f"{p.name}.spec.json", seq[0])] = {"h": float(hours)}


def approx(a, b, tol=1e-6):
    assert abs(a - b) <= tol, f"{a} != {b} (tol {tol})"


def events(rig, name, secs, hook=None, tol=1e-9):
    """list of (t, value) each time `name` changes during the run"""
    last = rig.get(name)
    ev = []
    for _ in range(int(round(secs / rig.dt))):
        if hook:
            hook(rig)
        rig.sim.scan()
        v = rig.get(name)
        if abs(v - last) > tol:
            ev.append((rig.sim.t, v))
            last = v
    return ev


# =====================================================================================================
# REF: Trim & Respond (5.1.14.4) and the example of Informative Table 5.1.14.4
# =====================================================================================================
class RefTR:
    """Every T (after Td with the device proven on): R <= I -> SP += SPtrim; else SP += SPres*(R-I) limited to
    SPres-max (same sign as SPres); SP kept within SPmin..SPmax; SP0 while the device is off."""

    def __init__(self, sp0, spmin, spmax, trim, res, resmax, td, t, ign):
        self.__dict__.update(locals())
        self.sp = sp0

    def step(self, R):
        if R <= self.ign:
            d = self.trim
        else:
            raw = self.res * (R - self.ign)
            d = min(raw, self.resmax) if self.res > 0 else max(raw, self.resmax)
        self.sp = max(self.spmin, min(self.spmax, self.sp + d))
        return self.sp


def test_tr_informative_example_5_1_14_4():
    """Numbers of the worked example on p.46-47 (Pa): SP0 120, SPmin 37, SPmax 370, Td 5 min, T 2 min, I 2,
    SPtrim -10, SPres 15, SPres-max 37."""
    r = RefTR(120, 37, 370, -10, 15, 37, 300, 120, 2)
    assert [r.step(R) for R in (1, 2, 3, 4, 6, 3, 0)] == [110, 100, 115, 145, 182, 197, 187]
    # same example through the block graph (the builder used for the HWST loop, parameters overridden)
    reg = hw.Reg(1000, 1000)
    p = hw.Prog(reg, "g36hw_trtest", "T&R example")
    dev = p.inp("dev", "device", "", "BV", 0)
    R = p.inp("R", "requests", "#", "AV", 0)
    prm = {k: p.par(k, k, "", v) for k, v in dict(sp0=120, spmin=37, spmax=370, trim=-10, res=15, resmax=37,
                                                  td=300, t=120, ign=2).items()}
    out = p.out("sp", "sp", "", default=120)
    hw.trim_respond(p, "t_", device=dev, R=R, out=out, sp0=prm["sp0"], spmin=prm["spmin"], spmax=prm["spmax"],
                    trim=prm["trim"], res=prm["res"], resmax=prm["resmax"], td=prm["td"], t=prm["t"], ign=prm["ign"])
    tmp = tempfile.mkdtemp()
    b = p.write(tmp)
    sim = ddcsim.Sim([b + ".spec.json"], [b + ".points.json"], 1.0)
    sim.put(dev, 1)
    seq = [1, 2, 3, 4, 6, 3, 0]
    res = []
    sim.run(299)
    assert sim.get(out) == 120                       # Td not yet elapsed: SP0
    for k, Rv in enumerate(seq):
        sim.put(R, Rv)
        t0 = sim.t
        last = sim.get(out)
        for _ in range(130):
            sim.scan()
            if sim.get(out) != last:
                res.append(sim.get(out))
                break
    assert res == [110, 100, 115, 145, 182, 197, 187], res
    sim.put(dev, 0)
    sim.scan()
    assert sim.get(out) == 120                       # device off -> SP0


# =====================================================================================================
# REF: plant enable / disable (5.21.2)
# =====================================================================================================
class RefEnable:
    """5.21.2.2-.3: enable when disabled >= 15 min and R > I and OAT < HW-LOT and schedule active;
    disable when enabled >= 15 min and (R <= I for 3 min or OAT > HW-LOT + 1 F or schedule inactive)."""

    def __init__(self, ign=0, lot=23.9, hys=dF(1)):
        self.ign, self.lot, self.hys = ign, lot, hys
        self.en = False
        self.t_off = 0.0       # time disabled (starts at power-up, like the block timer)
        self.t_on = 0.0
        self.t_rle = 0.0

    def step(self, dt, R, oat, sched):
        self.t_rle = self.t_rle + dt if R <= self.ign else 0.0
        if self.en:
            self.t_on += dt
            if self.t_on >= 900 and (self.t_rle >= 180 or oat > self.lot + self.hys or not sched):
                self.en = False
                self.t_off = 0.0
        else:
            self.t_off += dt
            if self.t_off >= 900 and R > self.ign and oat < self.lot and sched:
                self.en = True
                self.t_on = 0.0
        return self.en


def _run_enable(script, dt=2.0, **par):
    """script: list of (t_start, R, oat, sched, manual). returns (graph_en_series, ref_en_series)"""
    rig = Rig(["enable"], dt, **par)
    ref = RefEnable(ign=par.get("ign", 0))
    g, r = [], []
    t_end = script[-1][0] + 1
    idx = 0
    for k in range(int(t_end / dt)):
        t = k * dt
        while idx + 1 < len(script) and t >= script[idx + 1][0]:
            idx += 1
        _, R, oat, sched, man = script[idx]
        rig.put("R_plant", R)
        rig.sim.put(rig.loc("enable", "oat"), oat)
        rig.put("sched", sched)
        rig.put("man_req", man)
        rig.sim.scan()
        g.append(rig.get("en"))
        r.append(1.0 if ref.step(dt, R + man, oat, sched) else 0.0)
    return g, r


def test_plant_enable_disable_matches_reference():
    script = [(0, 1, 5, 1, 0),             # request, cold: enable after 15 min disabled
              (1200, 0, 5, 1, 0),          # requests drop: disable after 3 min (enabled >= 15 min)
              (1800, 2, 5, 1, 0),          # request again but disabled < 15 min -> waits
              (3600, 2, 25, 1, 0),         # OAT above lockout 23.9 C: stays off
              (4200, 2, 5, 1, 0),          # enable
              (6000, 2, 24.5, 1, 0),       # OAT > LOT + 1 F (24.456 C): disable
              (7500, 2, 5, 0, 0),          # schedule inactive: stays off
              (8500, 2, 5, 1, 0),          # schedule active again: enable after the 15 min off time
              (10500, 0, 5, 1, 1),         # manual request keeps it enabled (R = 0 + 1)
              (12000, 0, 5, 1, 0),
              (13000, 0, 5, 1, 0)]
    g, r = _run_enable(script)
    # block graph and reference are allowed one scan of difference at transitions
    diff = sum(1 for a, b in zip(g, r) if a != b)
    assert diff <= 12, diff
    # explicit values from the standard
    assert g[int(890 / 2)] == 0 and g[int(910 / 2)] == 1             # 15 min disabled before enable (5.21.2.2)
    en_ev = [k * 2 for k in range(1, len(g)) if g[k] != g[k - 1]]
    assert 896 <= en_ev[0] <= 904, en_ev
    assert 898 + 900 - 4 <= en_ev[1] <= 898 + 900 + 4, en_ev         # R <= I since 1200 but min enabled time 15 min (5.21.2.3)
    assert 12000 + 180 - 6 <= en_ev[-1] <= 12000 + 190, en_ev        # R <= I for 3 min (5.21.2.3.a)


def test_plant_enable_ignores_and_lockout_hysteresis():
    # I = 2 (adjustable): R = 2 is not > I -> no enable; R = 3 enables
    g, _ = _run_enable([(0, 2, 5, 1, 0), (1000, 3, 5, 1, 0), (2000, 3, 5, 1, 0)], ign=2)
    assert g[400] == 0 and g[-1] == 1
    # lockout: OAT exactly between LOT and LOT+1F keeps an enabled plant on (hysteresis), above LOT+1F disables
    g, _ = _run_enable([(0, 1, 5, 1, 0), (1000, 1, 24.2, 1, 0), (2000, 1, 24.2, 1, 0), (2100, 1, 24.6, 1, 0), (3200, 1, 24.6, 1, 0)])
    assert g[int(1500 / 2)] == 1 and g[int(2050 / 2)] == 1 and g[-1] == 0


def test_interface_defaults_of_5_21_2():
    rig = Rig(["enable"])
    approx(rig.get("ign"), 0)                          # I defaults to 0 (5.21.2.2.a)
    approx(rig.get("sched"), 1)                        # default schedule 24/7 (5.21.2.1)
    approx(rig.get("t_off_min"), 900)                  # 15 min
    approx(rig.get("t_on_min"), 900)
    approx(rig.get("t_req_off"), 180)                  # 3 min
    approx(rig.get("lot_hys"), 5 / 9, 1e-3)            # 1 F


# =====================================================================================================
# HWST reset (5.21.4.1)
# =====================================================================================================
def test_hwst_reset_parameters_and_behaviour():
    rig = Rig(["enable"], 1.0)
    # table 5.21.4.1 converted exactly
    approx(rig.get("spmin_c"), 32.2222, 1e-3)          # 90 F condensing and hybrid
    approx(rig.get("spmin_n"), 68.3333, 1e-3)          # 155 F non-condensing
    approx(rig.get("tr_td"), 600)                      # Td 10 min
    approx(rig.get("tr_t"), 300)                       # T 5 min
    approx(rig.get("tr_i"), 2)                         # I 2
    approx(rig.get("tr_trim"), -2 * 5 / 9, 1e-3)       # SPtrim -2 F
    approx(rig.get("tr_res"), 3 * 5 / 9, 1e-3)         # SPres +3 F
    approx(rig.get("tr_resmax"), 7 * 5 / 9, 1e-3)      # SPres-max +7 F
    hmax = rig.get("hwstmax")
    # condensing plant: start at SP0 = SPmax, trim down by 2 F each 5 min after Td while R <= I
    rig.put("dist_run", 1)
    rig.put("R_reset", 0)
    rig.run(10)
    approx(rig.get("st_sp"), hmax)                      # before Td: SP0 = SPmax
    ref = RefTR(hmax, F2C(90), hmax, -dF(2), dF(3), dF(7), 600, 300, 2)
    ev = events(rig, "st_sp", 600 + 300 * 4 + 20)
    exp = [ref.step(0) for _ in range(4)]
    assert len(ev) >= 4, ev
    for (t, v), e in zip(ev, exp):
        approx(v, e, 1e-3)
    # first trim lands Td + T after the device proved on (device on at t = 0)
    assert 600 + 300 - 4 <= ev[0][0] <= 600 + 300 + 4, ev[0]
    # respond: R = 6 -> (6-2)*3 F = 12 F capped at 7 F per step
    rig.put("R_reset", 6)
    ev = events(rig, "st_sp", 700)
    approx(ev[0][1] - exp[3], dF(7), 1e-3)
    # device off -> SP0
    rig.put("dist_run", 0)
    rig.run(3)
    approx(rig.get("st_sp"), hmax)


def test_hwst_spmin_for_plant_types_and_hybrid_setpoints():
    # non-condensing plant: SPmin 155 F (68.33 C); trim cannot go below it
    rig = Rig(["enable"], 5.0, n_cond=0, n_nc=2, hwstmax=82.2)
    rig.put("dist_run", 1)
    rig.put("tr_td", 0)
    rig.run(3600 * 2)
    approx(rig.get("st_sp"), F2C(155), 1e-3)
    approx(rig.get("sp_nc"), F2C(155), 1e-3)
    # hybrid: SPmin 90 F until a non-condensing boiler runs, then 155 F (5.21.4.3.b); condensing SP = min(HWSTmax-cond, SP-10F)
    rig = Rig(["enable"], 5.0, n_cond=2, n_nc=1, hwstmax=82.2, hwstmax_c=70.0)
    rig.put("dist_run", 1)
    rig.put("tr_td", 0)
    rig.put("tr_t", 60)
    rig.run(3600 * 3)
    approx(rig.get("st_sp"), F2C(90), 1e-3)
    approx(rig.get("sp_cond"), F2C(90), 1e-3)           # only condensing boilers: condensing SP = plant SP (5.21.4.2)
    rig.put("nc_run", 1)
    rig.run(10)
    approx(rig.get("st_sp"), F2C(155), 1e-3)            # SPmin raised immediately
    approx(rig.get("sp_nc"), rig.get("st_sp"), 1e-9)    # 5.21.4.3.a
    approx(rig.get("sp_cond"), min(70.0, F2C(155) - dF(10)), 1e-3)      # 5.21.4.3.c
    rig.put("hwstmax_c", 90.0)
    rig.run(2)
    approx(rig.get("sp_cond"), F2C(155) - dF(10), 1e-3)  # the 10 F offset binds when it is the lesser
    rig.put("nc_run", 0)                                  # 5.21.3.16.a: lead NC boiler disabled -> condensing setpoint is the plant setpoint
    rig.run(10)
    approx(rig.get("sp_cond"), rig.get("st_sp"), 1e-9)


def test_units_conversion_of_qrequired_constant():
    # 100 gpm, 20 F: 0.49*100*20 = 980 kBtu/h = 287.2 kW ; SI constant must reproduce it exactly
    q_ip = 0.49 * 100 * 20
    q_kw = q_ip * 0.29307107
    flow = 100 * 0.0630902
    dT = 20 * 5 / 9
    approx(KQ * flow * dT, q_kw, 1e-6)
    approx(q_kw, 287.2, 0.05)


# =====================================================================================================
# REF: Qrequired (5.21.3.5/.6), B-STAGEMIN (5.21.3.7), staging (5.21.3.8-.9), min flow (5.21.8.1)
# =====================================================================================================
def ref_qrequired(flow_lps, hwstsp, hwrt):
    """0.49 * FLOW[gpm] * (HWSTSP - HWRT)[F] kBtu/h evaluated in IP units, returned in kW."""
    gpm = flow_lps / 0.0630902
    dTF = (hwstsp - hwrt) * 1.8
    return 0.49 * gpm * dTF * 0.29307107


class RefStaging:
    """Boiler staging written from 5.21.3.8-5.21.3.9 for equal boilers in two groups (condensing first, then
    non-condensing), stage s = first s boilers.  Time-stepped with the same dt as the simulator."""

    def __init__(self, dt, Nc=2, Nn=0, qb_c=1000., fm_c=20., df_c=12., mf_c=3., qb_n=1000., fm_n=20., df_n=12., mf_n=3.,
                 po=True, has_bypass=True, q_period=25.0, samples=12):
        self.__dict__.update(locals())
        self.n_per = int(math.ceil(q_period / dt)) + 1          # DOM delay + the pulse scan
        self.buf = [0.0] * samples
        self.k = 0
        self.S = 0
        self.t = 0.0
        self.busy_until = -1.0
        self.timers = {}
        self.q = 0.0

    # --- stage data
    def counts(self, s):
        nc = min(s, self.Nc)
        nn = max(0, min(s - self.Nc, self.Nn))
        return nc, nn

    def cap(self, s):
        nc, nn = self.counts(s)
        return nc * self.qb_c + nn * self.qb_n

    def stagemin(self, s):                                      # 5.21.3.7
        nc, nn = self.counts(s)
        fm = max(self.fm_c if nc else 0, self.fm_n if nn else 0)
        return fm / 100.0 * self.cap(s)

    def minflow(self, nc, nn):                                  # 5.21.8.1
        ratios = []
        if nc:
            ratios.append(self.mf_c / self.df_c)
        if nn:
            ratios.append(self.mf_n / self.df_n)
        return (max(ratios) if ratios else 0) * (nc * self.df_c + nn * self.df_n)

    def available(self, s, healthy_c, healthy_n):
        if s < 1 or s > self.Nc + self.Nn:
            return False
        nc, nn = self.counts(s)
        return healthy_c >= nc and healthy_n >= nn

    def _tm(self, name, cond, delay):
        if cond:
            self.timers[name] = self.timers.get(name, 0.0) + self.dt
        else:
            self.timers[name] = 0.0
        return self.timers[name] >= delay

    def step(self, en, flow_p, hwrt, st_sp, hwst, byp=0.0, at_min=False, hwrt_p=None, hwrt_s=None,
             healthy_c=None, healthy_n=None, q_override=None):
        dt = self.dt
        healthy_c = self.Nc if healthy_c is None else healthy_c
        healthy_n = self.Nn if healthy_n is None else healthy_n
        # Qrequired: 5-minute rolling average of samples taken at least every 30 s
        inst = ref_qrequired(flow_p, st_sp, hwrt) if q_override is None else q_override
        self.k += 1
        if self.k >= self.n_per:
            self.k = 0
            self.buf = self.buf[1:] + [inst]
        self.q = sum(self.buf) / len(self.buf)
        Q = self.q
        S = self.S
        N = self.Nc + self.Nn
        busy = self.t < self.busy_until
        ok = en and not busy
        av = [None] + [self.available(s, healthy_c, healthy_n) for s in range(1, 5)]
        ups = [s for s in range(S + 1, N + 1) if av[s]]
        dns = [s for s in range(1, S) if av[s]]
        s_up = ups[0] if ups else 0
        s_dn = dns[-1] if dns else 0
        # failsafe: HWST 10 F below setpoint for 15 min
        fs = self._tm("fs", ok and hwst < st_sp - dF(10), 900)
        minrun = self._tm("minrun", (not busy) and S > 0, 600)
        new = S
        if not en:
            new = 0
            self.timers = {}
        elif S == 0:
            firsts = [s for s in range(1, N + 1) if av[s]]
            new = firsts[0] if firsts else 0
        else:
            nn_up = self.counts(s_up)[1] if s_up else 0
            nn_cur = self.counts(S)[1]
            # stage up
            mult = 2.0 if (self.po and self.Nn == 0) else 1.5
            ec = self._tm("ec", ok and s_up and Q > mult * self.stagemin(s_up), 600) and \
                flow_p > self.minflow(*self.counts(s_up)) if s_up else False
            if not s_up:
                self._tm("ec", False, 1)
            enc = self._tm("enc", ok and Q > 0.9 * self.cap(S), 600)
            eff = ec if (s_up and nn_up == 0) else enc
            avail_up = (not av[S]) and s_up
            up = s_up and (avail_up or (minrun and (eff or fs)))
            # stage down
            use_po = self.po and self.Nn == 0
            d1a = self._tm("d1a", ok and Q < 1.1 * self.stagemin(S), 300)
            if use_po:
                d1b = self._tm("d1b", ok and self.has_bypass and byp > 0, 300)
            else:
                d1b = self._tm("d1b", ok and at_min and (hwrt_p - hwrt_s) > dF(3), 300)
            cap_dn = self.cap(s_dn)
            d3c = self._tm("d3c", ok and s_dn and Q < 0.8 * cap_dn, 300)
            d3n = self._tm("d3n", ok and s_dn and Q < 0.8 * cap_dn, 600)
            dn_c = (d1a or d1b) and d3c
            dn = s_dn and minrun and not fs and (dn_c if nn_cur == 0 else d3n)
            if up:
                new = s_up
            elif dn:
                new = s_dn
        if new != S:
            # stage change completes when the lag boiler is enabled (30 s) or the valve/pump is closed (3 min)
            self.busy_until = self.t + (180.0 if new < S else (30.0 if S > 0 else 0.0)) + 2 * dt
            self.timers = {k: 0.0 for k in self.timers}
            if new == 0:
                self.busy_until = self.t + 180.0 + 2 * dt
        self.S = new
        self.t += dt
        return new


def _staging_rig(dt=2.0, **par):
    rig = Rig(["staging", "boilers"], dt, **par)
    rig.put("en", 1)
    rig.put("pri_run", 1)
    rig.put("sec_run", 1)
    return rig


def _drive_staging(rig, ref, script, secs, hwst_fn=None):
    """script: list of (t_start, dict(Q=kW or flow/hwrt, ...)).  Q is realised as flow 12 L/s and a return temperature."""
    state = dict(cur={}, idx=0)
    res_g, res_r = [], []
    st_sp = rig.get("st_sp") or 82.2
    rig.put("st_sp", 82.2)
    st_sp = 82.2
    for k in range(int(secs / rig.dt)):
        t = k * rig.dt
        while state["idx"] < len(script) and t >= script[state["idx"]][0]:
            state["cur"].update(script[state["idx"]][1])
            state["idx"] += 1
        c = state["cur"]
        flow = c.get("flow", 12.0)
        Q = c.get("Q", 0.0)
        hwrt = st_sp - Q / (KQ * flow) if flow > 0 else 60.0
        hwst = c.get("hwst", st_sp)
        byp = c.get("byp", 0.0)
        atmin = c.get("at_min", 0)
        rig.put("flow_p", flow)
        rig.put("hwrt", hwrt)
        rig.put("shwrt", c.get("shwrt", hwrt))
        rig.put("hwst", hwst)
        rig.put("byp_cmd", byp)
        rig.put("pri_at_min", atmin)
        for i in range(1, 5):
            rig.put(f"b_alm{i}", 1 if c.get("alm", {}).get(i) else 0)
        rig.sim.scan()
        res_g.append(rig.get("stage"))
        hc = sum(1 for i in range(1, ref.Nc + 1) if not c.get("alm", {}).get(i))
        hn = sum(1 for i in range(ref.Nc + 1, ref.Nc + ref.Nn + 1) if not c.get("alm", {}).get(i))
        res_r.append(ref.step(1, flow, hwrt, st_sp, hwst, byp, bool(atmin), hwrt_p=hwrt, hwrt_s=c.get("shwrt", hwrt),
                              healthy_c=hc, healthy_n=hn))
    return res_g, res_r


def _stage_events(series, dt):
    ev = []
    for k in range(1, len(series)):
        if series[k] != series[k - 1]:
            ev.append((k * dt, series[k]))
    return ev


def _compare_events(g, r, dt, tol=12.0):
    eg, er = _stage_events(g, dt), _stage_events(r, dt)
    assert [v for _, v in eg] == [v for _, v in er], (eg, er)
    for (tg, _), (tr, _) in zip(eg, er):
        assert abs(tg - tr) <= tol, (eg, er)
    return eg


def test_qrequired_rolling_average_and_formula():
    rig = _staging_rig(1.0)
    rig.put("st_sp", 82.2)
    rig.put("flow_p", 10.0)
    rig.put("hwrt", 62.2)
    inst = KQ * 10.0 * 20.0
    approx(inst, ref_qrequired(10.0, 82.2, 62.2), 1e-3)
    rig.run(330)
    # 12 samples at 26 s spacing (25 s delay + 1 scan): after ~5 min the average equals the instantaneous value
    approx(rig.get("q_req"), inst, 1e-3)
    # step change: average moves in 1/12 steps (rolling average over 12 samples)
    rig.put("flow_p", 0.0)
    rig.run(27)
    approx(rig.get("q_req"), inst * 11 / 12, 1e-3)
    rig.run(26 * 11)
    approx(rig.get("q_req"), 0.0, 1e-6)


def test_qrequired_secondary_meter_form_5_21_3_6():
    rig = _staging_rig(1.0, q_sec=1)
    rig.put("st_sp", 80.0)
    rig.put("flow_p", 99.0)          # ignored
    rig.put("hwrt", 20.0)            # ignored
    rig.put("flow_s", 8.0)
    rig.put("shwrt", 60.0)
    rig.run(320)
    approx(rig.get("q_req"), ref_qrequired(8.0, 80.0, 60.0), 1e-2)


def test_stage_tables_bstagemin_and_minflow():
    # unequal data per group, hybrid: 2 condensing (Qb 500, FM 25%, des 8, min 2) + 2 non-condensing (Qb 800, FM 10%, des 10, min 4)
    rig = _staging_rig(1.0, n_cond=2, n_nc=2, qb_c=500, fm_c=25, df_c=8, mf_c=2, qb_n=800, fm_n=10, df_n=10, mf_n=4)
    rig.run(3)
    ref = RefStaging(1.0, Nc=2, Nn=2, qb_c=500, fm_c=25, df_c=8, mf_c=2, qb_n=800, fm_n=10, df_n=10, mf_n=4)
    tab = rig.progs["staging"].local["tab"]
    for s in range(1, 5):
        approx(rig.sim.get(tab[s - 1]["cap"]), ref.cap(s))
        approx(rig.sim.get(tab[s - 1]["stmin"]), ref.stagemin(s), 1e-6)       # largest B-FiringMin x capacity (5.21.3.7)
        nc, nn = ref.counts(s)
        approx(rig.sim.get(tab[s - 1]["fmin"]), ref.minflow(nc, nn), 1e-6)    # MinFlowRatio x sum DesFlow (5.21.8.1)
    # explicit numbers: stage 3 = 2 condensing + 1 non-condensing: STAGEMIN = max(25%,10%) x (1000+800) = 450 kW
    approx(ref.stagemin(3), 450.0)
    # MinFlowRatio = max(2/8, 4/10) = 0.4 ; sum DesFlow = 8+8+10 = 26 -> 10.4 L/s
    approx(ref.minflow(2, 1), 10.4)


def _run_staging_case(dt, ref_kw, par, script, secs):
    rig = _staging_rig(dt, **par)
    ref = RefStaging(dt, **ref_kw)
    g, r = _drive_staging(rig, ref, script, secs)
    ev = _compare_events(g, r, dt, tol=2 * 12.0)
    return rig, ev, g


def test_staging_condensing_primary_only_5_21_3_9_f_g():
    """200% of B-STAGEMIN of the next stage for 10 min + flow > next-stage minimum flow; down on 110% of the current
    B-STAGEMIN (or bypass > 0%) for 5 min and < 80% of QbX of the next lower stage."""
    par = dict(n_cond=3, n_nc=0, cfg_po=1, qb_c=1000, fm_c=20, df_c=12, mf_c=3)
    kw = dict(Nc=3, Nn=0, po=True)
    script = [(0, dict(Q=300)), (1800, dict(Q=1100)), (5400, dict(Q=1900)), (9000, dict(Q=400))]
    rig, ev, g = _run_staging_case(5.0, kw, par, script, 13000)
    seq = [v for _, v in ev]
    assert seq == [2, 3, 2, 1], ev
    # 790 kW is 197% of STAGEMIN(2) = 400 -> below 200%: no stage up; 810 kW is above
    rig, ev, g = _run_staging_case(5.0, kw, par, [(0, dict(Q=790))], 4000)
    assert [v for _, v in ev] == []
    rig, ev, g = _run_staging_case(5.0, kw, par, [(0, dict(Q=810))], 4000)
    assert [v for _, v in ev] == [2]
    # flow below the minimum flow of the next stage (2 boilers x 3 L/s = 6 L/s) blocks the efficiency stage-up
    rig, ev, g = _run_staging_case(5.0, kw, par, [(0, dict(Q=1500, flow=5.0))], 4000)
    assert [v for _, v in ev] == []


def test_staging_condensing_bypass_stage_down():
    par = dict(n_cond=2, n_nc=0, cfg_po=1)
    kw = dict(Nc=2, Nn=0, po=True)
    # Q = 700: above 110% of STAGEMIN(2) = 440 (no down on the first test), below 80% of QbX(1) = 800.
    script = [(0, dict(Q=1100)), (3000, dict(Q=700)), (5000, dict(Q=700, byp=15.0))]
    rig, ev, g = _run_staging_case(5.0, kw, par, script, 8000)
    assert [v for _, v in ev] == [2, 1], ev
    assert ev[1][0] >= 5000 + 300 - 20            # bypass > 0% for 5 min is the cause (not Q)


def test_staging_condensing_variable_primary_secondary_5_21_3_9_h_i():
    par = dict(n_cond=2, n_nc=0, cfg_po=0)
    kw = dict(Nc=2, Nn=0, po=False)
    # 150% of STAGEMIN(2) = 600 -> Q = 700 stages up here (primary-only would need 800)
    script = [(0, dict(Q=700)), (3000, dict(Q=700, at_min=1, shwrt=None))]
    script[1][1].pop("shwrt")
    rig, ev, g = _run_staging_case(5.0, kw, par, script, 3000)
    assert [v for _, v in ev] == [2], ev
    # stage down by primary pumps at minimum speed and primary HWRT 3 F above secondary HWRT for 5 min
    script = [(0, dict(Q=700)), (3000, dict(Q=700, at_min=1, shwrt=40.0))]
    rig, ev, g = _run_staging_case(5.0, kw, par, script, 4000)
    assert [v for _, v in ev] == [2, 1], ev
    assert 3000 + 300 - 25 <= ev[1][0] <= 3000 + 300 + 30, ev     # 5 min of pumps-at-minimum and dT > 3 F


def test_staging_non_condensing_5_21_3_9_j_k():
    par = dict(n_cond=0, n_nc=3, cfg_po=1)
    kw = dict(Nc=0, Nn=3, po=True)
    # up: Q > 90% of QbX of the boilers in the current stage for 10 min ; down: Q < 80% of QbX of the next lower stage
    script = [(0, dict(Q=850)), (2400, dict(Q=955)), (6000, dict(Q=1905)), (9600, dict(Q=1500)), (13000, dict(Q=700))]
    rig, ev, g = _run_staging_case(5.0, kw, par, script, 17000)
    assert [v for _, v in ev] == [2, 3, 2, 1], ev
    # explicit: stage 1->2 only above 900 kW (90% of one 1000 kW boiler)
    rig, ev, g = _run_staging_case(5.0, kw, par, [(0, dict(Q=890))], 4000)
    assert [v for _, v in ev] == []


def test_staging_hybrid_5_21_3_9_l_to_o():
    par = dict(n_cond=2, n_nc=1, cfg_po=0, qb_c=1000, qb_n=1000)
    kw = dict(Nc=2, Nn=1, po=False)
    # stage 1->2: next stage all condensing -> 150% of B-STAGEMIN (600 kW) ; 2->3 next stage has a non-condensing boiler -> 90% of QbX(2) = 1800
    script = [(0, dict(Q=700)), (3000, dict(Q=1700)), (6000, dict(Q=1905)), (11000, dict(Q=1500)), (15000, dict(Q=400))]
    rig, ev, g = _run_staging_case(5.0, kw, par, script, 19000)
    assert [v for _, v in ev] == [2, 3, 2, 1], ev


def test_staging_failsafe_10F_15min():
    par = dict(n_cond=2, n_nc=0, cfg_po=1)
    kw = dict(Nc=2, Nn=0, po=True)
    # HWST 11 F (6.1 K) below setpoint, load low: failsafe stages up 15 min after the previous stage change completed
    script = [(0, dict(Q=300, hwst=82.2 - 6.1)), ]
    rig, ev, g = _run_staging_case(5.0, kw, par, script, 1400)
    assert [v for _, v in ev] == [2], ev
    assert 900 - 30 <= ev[0][0] <= 900 + 40, ev
    # 9 F below (5.0 K): not a failsafe
    rig, ev, g = _run_staging_case(5.0, kw, par, [(0, dict(Q=300, hwst=82.2 - 5.0))], 3000)
    assert [v for _, v in ev] == [], ev


def test_staging_minimum_runtime_and_timer_reset():
    par = dict(n_cond=2, n_nc=0, cfg_po=1)
    kw = dict(Nc=2, Nn=0, po=True)
    # heavy load from t = 0: stage 1 completes at once; the 10 min efficiency timer starts after the 5 min average has
    # risen; the 10 min minimum runtime must also have passed
    rig = _staging_rig(2.0, **par)
    ref = RefStaging(2.0, **kw)
    g, r = _drive_staging(rig, ref, [(0, dict(Q=2000))], 3000)
    ev = _stage_events(g, 2.0)
    assert [v for _, v in ev] == [2], ev
    assert ev[0][0] >= 600, ev
    # after the stage change, the next stage-down can happen no earlier than 10 min of runtime + 5 min timers
    g2, r2 = _drive_staging(rig, ref, [(0, dict(Q=100))], 3000)
    ev2 = _stage_events(g2, 2.0)
    assert [v for _, v in ev2] == [1], ev2
    assert 450 <= ev2[0][0] <= 700, ev2


def test_boiler_rotation_lead_lag_5_1_15_3_and_faulted_boiler():
    par = dict(n_cond=3, n_nc=0, cfg_po=1)
    rig = _staging_rig(2.0, **par)
    P = "boilers"
    # runtimes: B1 1000 h, B2 950 h, B3 900 h -> order 3, 2, 1
    for i, h in ((1, 1000), (2, 950), (3, 900)):
        rig.set_runtime(P, f"b{i} lifetime runtime", h)
    rig.put("st_sp", 82.2)
    rig.put("flow_p", 12.0)
    rig.put("hwrt", 82.2 - 800 / (KQ * 12.0))
    rig.run(20)
    assert rig.get("b_en3") == 1 and rig.get("b_en1") == 0 and rig.get("b_en2") == 0     # lowest hours is lead
    approx(rig.sim.get(rig.progs["boilers"].local["rank"][2]), 0)
    approx(rig.sim.get(rig.progs["boilers"].local["rank"][1]), 1)
    approx(rig.sim.get(rig.progs["boilers"].local["rank"][0]), 2)
    # a lead boiler fault: it is disabled and the next boiler in order takes over (5.1.15.5.b.2.ii)
    rig.put("b_alm3", 1)
    rig.run(120)
    assert rig.get("b_en3") == 0 and rig.get("b_en2") == 1
    assert rig.get("b_vlv3") == 1                            # valve open until 3 min after the boiler was disabled
    rig.run(200)
    assert rig.get("b_vlv3") == 0                            # 5.21.3.3 / .4: closed after 3 minutes
    # the faulted boiler is last in the order
    approx(rig.sim.get(rig.progs["boilers"].local["rank"][2]), 2)
    # operating boiler keeps lead position while alone (no hot swap): B2 stays on although B1 has the lower hours? B1 1000 > B2 950
    assert rig.get("b_en2") == 1 and rig.get("b_en1") == 0


# =====================================================================================================
# Pumps (5.21.6 / 5.21.7)
# =====================================================================================================
def blk_out(rig, prog, label):
    """output point of the (unique) block labelled `label` in program `prog`"""
    hits = [b for _, b in rig.progs[prog].blocks if b.get("name") == label and b["type"] not in ("Input", "Output")]
    assert len(hits) == 1, (label, len(hits))
    return list(hits[0]["outputs"].values())[0]


def ref_flow_staging(fr, nop, n_design):
    """5.21.6.4 / 5.21.7.3: 'up' when FR > Nop/N - 0.03, 'down' when FR < (Nop-1)/N - 0.03 (each must hold 10 min)."""
    if fr > nop / n_design - 0.03:
        return "up"
    if fr < (nop - 1) / n_design - 0.03:
        return "down"
    return None


def _follow_status(rig):
    """pump status follows the command; boiler pump status too"""
    for i in range(1, 5):
        rig.put(f"pp_st{i}", rig.get(f"pp_cmd{i}"))
        rig.put(f"sp_st{i}", rig.get(f"sp_cmd{i}"))


def test_primary_pumps_lead_enable_and_flow_staging_5_21_6_2_and_6_4():
    rig = Rig(["pumps"], 2.0, cfg_po=1, np_p=2, n_phwp=2, phwf_design=24.0)
    rig.put("any_vlv", 0)
    rig.run(20, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 0
    rig.put("any_vlv", 1)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 1                    # lead pump when a valve is open (5.21.6.2)
    # FR = 12/24 = 0.5 > 1/2 - 0.03 -> start the next lag pump after 10 minutes, not before
    assert ref_flow_staging(0.5, 1, 2) == "up" and ref_flow_staging(11 / 24, 1, 2) is None
    rig.put("flow_p", 12.0)
    rig.run(590, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 1
    rig.run(30, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 2
    # Nop = 2: FR 11.4/24 = 0.475 > (2-1)/2 - 0.03 = 0.47 -> stays on 2 pumps ; 11/24 = 0.458 -> shut off the last lag pump after 10 min
    assert ref_flow_staging(11.4 / 24, 2, 2) is None and ref_flow_staging(11 / 24, 2, 2) == "down"
    rig.put("flow_p", 11.4)
    rig.run(1200, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 2
    rig.put("flow_p", 11.0)
    rig.run(590, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 2
    rig.run(30, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 1
    # all valves closed: lead pump off
    rig.put("any_vlv", 0)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 0
    assert rig.get("pri_spd") >= 0                                   # ramps down at <= 1 Hz/s (5.1.15.4.b.1), see the decel test
    rig.run(400, _follow_status)
    approx(rig.get("pri_spd"), 0)


def test_pump_dp_loop_holds_hw_dpmax_reverse_acting_5_21_6_5():
    rig = Rig(["pumps"], 2.0, cfg_po=1, np_p=2, n_phwp=2)
    rig.put("any_vlv", 1)
    state = dict(dp=0.0)

    def hook(r):
        _follow_status(r)
        state["dp"] += (0.8 * r.get("pri_spd") - state["dp"]) * 0.05       # kPa : plant gain 0.8 kPa per %
        r.put("dp1", state["dp"])
    rig.run(3000, hook)
    approx(state["dp"], rig.get("dp_max"), 1.0)                            # maintained at HW-DPmax (no reset)
    spd = rig.get("pri_spd")
    approx(spd, rig.get("dp_max") / 0.8, 3.0)
    assert rig.get("pri_min_spd") <= spd <= 100
    # DP above setpoint -> reverse acting loop drives the speed down to the minimum
    rig.put("dp1", 2 * rig.get("dp_max"))
    rig.run(600, lambda r: (_follow_status(r), r.put("dp1", 2 * r.get("dp_max"))))
    approx(rig.get("pri_spd"), rig.get("pri_min_spd"), 1e-6)
    # DP far below setpoint -> speed goes to 100 %
    rig.run(600, lambda r: (_follow_status(r), r.put("dp1", 0.0)))
    approx(rig.get("pri_spd"), 100.0, 1e-6)
    assert abs(rig.get("dp_max") - psi(10)) < 1e-3


def test_pump_dp_multiple_sensors_high_signal_select_5_21_6_6():
    def loops(dp1, dp2, en2):
        rig = Rig(["pumps"], 2.0, cfg_po=1, np_p=1, n_phwp=1, dp_en2=en2)
        rig.put("any_vlv", 1)

        def hook(r):
            _follow_status(r)
            r.put("dp1", dp1)
            r.put("dp2", dp2)
        rig.run(10, hook)
        o1 = rig.sim.get(blk_out(rig, "pumps", "dp_loop 1 output if sensor in use"))
        o2 = rig.sim.get(blk_out(rig, "pumps", "dp_loop 2 output if sensor in use"))
        return o1, o2, rig.get("dp_loop")
    dpmax = psi(10)
    o1, o2, out = loops(dpmax, dpmax - 10.0, 0)            # sensor 2 not in use: ignored
    assert o2 == 0 and abs(out - o1) < 1e-9
    o1, o2, out = loops(dpmax, dpmax - 10.0, 1)            # sensor 2 reads lower than its setpoint: it demands more
    assert o2 > o1 + 5.0 and abs(out - o2) < 1e-9          # pumps follow the high signal
    o1, o2, out = loops(dpmax - 10.0, dpmax + 10.0, 1)     # sensor 1 low, sensor 2 satisfied: sensor 1 governs
    assert o1 > o2 and abs(out - o1) < 1e-9


def test_pump_dp_cascade_local_setpoint_5_21_6_7_to_6_9():
    """Remote loops (g36hw_dpremote, run where the remote sensors are wired) reset the local DP setpoint 5 psi .. LocalHW-DPmax;
    the plant controller follows the highest setpoint with a local PID."""
    rig = Rig(["pumps", "dpremote"], 2.0, cfg_po=1, np_p=1, n_phwp=1, dp_casc=1, dp_en2=1)
    rig.put("any_vlv", 1)
    state = dict(r1=0.0, r2=0.0)

    def hook(r):
        _follow_status(r)
        r.put("dp_r1", state["r1"])
        r.put("dp_r2", state["r2"])
        r.put("dp_local", 0.0)
    # remote DP far below HW-DPmax: loop output saturates at 100 % -> LocalHW-DPmax ; far above -> 5 psi
    state.update(r1=0.0, r2=3 * rig.get("dp_max"))
    rig.run(1200, hook)
    approx(rig.get("dp_rsp1"), rig.get("dp_loc_max"), 1e-6)
    approx(rig.get("dp_rsp2"), psi(5), 1e-6)
    approx(psi(5), 34.474, 1e-3)
    # local pump loop follows the highest local setpoint (sensor 1 -> LocalHW-DPmax) : local DP below it -> speed rises to 100 %
    rig.run(600, hook)
    approx(rig.get("pri_spd"), 100.0, 1e-6)
    # local DP above the highest setpoint -> minimum speed
    rig.run(1200, lambda r: (_follow_status(r), r.put("dp_r1", 0.0), r.put("dp_r2", 0.0), r.put("dp_local", 3 * r.get("dp_loc_max"))))
    approx(rig.get("pri_spd"), rig.get("pri_min_spd"), 1e-6)


def test_primary_secondary_variable_primary_speed_5_21_6_12_to_6_17():
    rig = Rig(["pumps"], 2.0, cfg_po=0, cfg_pri_vsd=1, np_p=2, n_phwp=2, bmin_spd=30.0, dec_mode=1)
    rig.put("any_vlv", 1)
    rig.put("n_vlv", 1)
    rig.run(20, _follow_status)
    # decoupler flow positive (primary > secondary): reverse acting loop reduces speed toward B-MinPriPumpSpdStage
    rig.run(1200, lambda r: (_follow_status(r), r.put("dec_flow", 3.0)))
    approx(rig.get("pri_spd"), 30.0, 1e-6)
    assert rig.get("pri_at_min") == 1
    # negative (secondary drawing from the primary return): speed rises to 100 %
    rig.run(1200, lambda r: (_follow_status(r), r.put("dec_flow", -3.0)))
    approx(rig.get("pri_spd"), 100.0, 1e-6)
    assert rig.get("pri_at_min") == 0
    # MinPriCondSpd (5.21.6.17) takes precedence when greater than the loop command
    rig.put("min_pri_cond_spd", 70.0)
    rig.run(1200, lambda r: (_follow_status(r), r.put("dec_flow", 3.0)))
    approx(rig.get("pri_spd"), 70.0, 1e-6)
    # primary pumps are staged with the boilers (5.21.6.10): n_vlv = 2 -> two pumps
    rig.put("n_vlv", 2)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 2


def test_primary_pump_speed_requests_and_tr_5_21_6_14_to_6_16():
    rig = Rig(["pumps"], 2.0, cfg_po=0, cfg_pri_vsd=1, np_p=2, n_phwp=2, bmin_spd=30.0, dec_mode=3)
    rig.put("any_vlv", 1)
    rig.put("n_vlv", 1)
    rq = rig.progs["pumps"].local["rq"]
    rig.put("hwst_prv", 80.0)

    def req_for(dT):
        rig.put("t_sec_dec", 80.0 - dT)
        rig.run(4, _follow_status)
        return rig.sim.get(rq)
    F = lambda x: x * 5 / 9
    assert req_for(0.0) == 0
    # rising through 1 F gives 1 request, through 2 F gives 2 requests (held until < 1.2 F ; then 1 until < 0.2 F)
    assert req_for(F(0.5)) == 0
    assert req_for(F(1.2)) == 1                  # > 1 F : 1 request (until < 0.2 F)
    assert req_for(F(2.2)) == 2                  # > 2 F : 2 requests
    assert req_for(F(1.5)) == 2                  # stays 2 until dT < 1.2 F
    assert req_for(F(1.1)) == 1                  # below 1.2 F: 2 -> 1 (still above 0.2 F)
    assert req_for(F(0.5)) == 1                  # stays 1 until < 0.2 F
    assert req_for(F(0.1)) == 0
    # T&R of the pump speed: SP0 100 %, Td 15 min, T 2 min, I 0, SPtrim -2 %, SPres +3 %, SPres-max +6 %, SPmin = B-MinPriPumpSpdStage
    rig2 = Rig(["pumps"], 2.0, cfg_po=0, cfg_pri_vsd=1, np_p=2, n_phwp=2, bmin_spd=30.0, dec_mode=3)
    rig2.put("any_vlv", 1)
    rig2.put("n_vlv", 1)
    rig2.put("hwst_prv", 80.0)
    rig2.put("t_sec_dec", 80.0)
    trs = rig2.progs["pumps"].local["trs"]
    ref = RefTR(100, 30, 100, -2, 3, 6, 900, 120, 0)
    seen = []
    last = 100
    for _ in range(int((900 + 120 * 8 + 30) / 2)):
        _follow_status(rig2)
        rig2.sim.scan()
        v = rig2.sim.get(trs)
        if abs(v - last) > 1e-9:
            seen.append(v)
            last = v
    exp = [ref.step(0) for _ in range(len(seen))]
    assert len(seen) >= 8 and all(abs(a - b) < 1e-6 for a, b in zip(seen, exp)), (seen, exp)
    assert seen[0] == 98.0          # 100 - 2 %


def test_lead_lag_three_pump_example_5_1_15_3():
    """The worked example of 5.1.15.3 (printed p.48-49), through the primary headered pump group."""
    rig = Rig(["pumps"], 2.0, cfg_po=0, cfg_pri_vsd=0, np_p=3, n_phwp=3)
    P = "pumps"
    for i, h_ in ((1, 1000), (2, 950), (3, 900)):
        rig.set_runtime(P, f"pp_{i} lifetime runtime", h_)
    G = rig.progs[P].local["G"]
    order = lambda: sorted(range(3), key=lambda i: rig.sim.get(G["rank"][i]))
    rig.put("any_vlv", 0)
    rig.put("n_vlv", 0)
    rig.run(10, _follow_status)
    assert [i + 1 for i in order()] == [3, 2, 1]                       # 1. all off: order 3, 2, 1
    rig.put("any_vlv", 1)
    rig.put("n_vlv", 1)
    rig.run(10, _follow_status)
    assert [rig.get(f"pp_cmd{i}") for i in (1, 2, 3)] == [0, 0, 1]     # 2. P-3 starts
    rig.set_runtime(P, "pp_3 lifetime runtime", 951)                   # 3. P-3 runs 51 h: order does not change
    rig.run(10, _follow_status)
    assert [i + 1 for i in order()][0] == 3
    rig.put("n_vlv", 2)                                                # 4. stage up: P-2 starts, both on: order 2, 3, 1
    rig.run(10, _follow_status)
    assert [rig.get(f"pp_cmd{i}") for i in (1, 2, 3)] == [0, 1, 1]
    assert [i + 1 for i in order()] == [2, 3, 1]
    for i, h_ in ((1, 1000), (2, 1001), (3, 1002)):                    # 5. both run another 51 h
        rig.set_runtime(P, f"pp_{i} lifetime runtime", h_)
    rig.run(10, _follow_status)
    assert [i + 1 for i in order()] == [2, 3, 1]                       # P-1 is off alone: no change
    rig.put("n_vlv", 1)                                                # 6. stage down: P-3 off, order of the off pumps: 1, 3
    rig.run(10, _follow_status)
    assert [rig.get(f"pp_cmd{i}") for i in (1, 2, 3)] == [0, 1, 0]
    assert [i + 1 for i in order()] == [2, 1, 3]
    rig.set_runtime(P, "pp_2 lifetime runtime", 1101)                  # 7. P-2 runs 100 h alone: order unchanged
    rig.run(10, _follow_status)
    assert [i + 1 for i in order()] == [2, 1, 3]
    rig.put("any_vlv", 0)                                              # 8. all off: 1, 3, 2
    rig.put("n_vlv", 0)
    rig.run(10, _follow_status)
    assert [rig.get(f"pp_cmd{i}") for i in (1, 2, 3)] == [0, 0, 0]
    assert [i + 1 for i in order()] == [1, 3, 2]


def test_pump_fault_and_hand_rules_5_1_15_5():
    rig = Rig(["pumps"], 2.0, cfg_po=0, cfg_pri_vsd=0, np_p=3, n_phwp=3)
    rig.put("any_vlv", 1)
    rig.put("n_vlv", 1)
    rig.run(10, _follow_status)
    assert [rig.get(f"pp_cmd{i}") for i in (1, 2, 3)] == [1, 0, 0]
    # pump 1 faults (status not proven): next pump is commanded while the alarming pump stays on until the replacement proves
    rig.put("pp_flt1", 1)
    rig.run(4)                                                                 # replacement has not proven yet (no status)
    assert rig.get("pp_cmd1") == 1 and rig.get("pp_cmd2") == 1                # B commanded, A remains on (5.1.15.5.b.2.i.a)
    rig.run(10, _follow_status)
    assert rig.get("pp_cmd1") == 0 and rig.get("pp_cmd2") == 1                # B proven: A drops, goes last in the order
    G = rig.progs["pumps"].local["G"]
    approx(rig.sim.get(G["rank"][0]), 2)
    # hand-operated pump (status on while off) becomes the lead pump
    rig.put("pp_flt1", 0)
    rig.put("pp_hand3", 1)
    rig.run(6, _follow_status)
    approx(rig.sim.get(G["rank"][2]), 0)


def test_secondary_pumps_5_21_7():
    # lead enable: plant enabled and a load requests (5.21.7.2)
    rig = Rig(["secpumps"], 2.0, cfg_po=0, cfg_sec_vsd=1, np_s=2, n_shwp=2, shwf_design=24.0, cfg_sec_flow=1)
    rig.put("en", 1)
    rig.put("R_plant_sec", 0)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 0
    rig.put("R_plant_sec", 1)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 1
    # flow staging with a flow meter (same equations as primary)
    rig.put("flow_s", 12.0)
    rig.run(610, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 2
    # speed staging without a flow meter (5.21.7.4): > 90 % for 5 min or > 99 % for 1 min ; < 40 % for 10 min
    rig = Rig(["secpumps"], 2.0, cfg_po=0, cfg_sec_vsd=1, np_s=3, n_shwp=3, cfg_sec_flow=0)
    rig.put("en", 1)
    rig.put("R_plant_sec", 1)
    spd_pt = rig.id("sec_spd")
    # force the speed readback by driving DP loop output: dp_loop = 95 -> speed ~ 0.9*95+10 = 95.5 > 90
    rig.put("dp_loop", 95.0)
    rig.run(290, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 1
    rig.run(30, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 2             # 5 min above 90 %
    rig.put("dp_loop", 100.0)                                               # 100 % speed: > 99 % for 1 min stages up sooner
    rig.run(70, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 3
    rig.put("dp_loop", 20.0)                                                # 28 % < 40 % for 10 min -> stage down
    rig.run(590, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 3
    rig.run(40, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 2
    # MaxSecCondSpd (5.21.7.10) limits the speed below the DP loop command
    rig.put("dp_loop", 100.0)
    rig.put("max_sec_cond_spd", 55.0)
    rig.run(6, _follow_status)
    approx(rig.get("sec_spd"), 55.0, 1e-6)
    # constant-speed secondary pumps are staged with the primary pumps (5.21.7.11)
    rig = Rig(["secpumps"], 2.0, cfg_po=0, cfg_sec_vsd=0, np_s=3, n_shwp=3, cfg_sec_flow=0)
    rig.put("en", 1)
    rig.put("R_plant_sec", 1)
    rig.put("pp_n", 2)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 2
    approx(rig.get("sec_spd"), 100.0)


def test_constant_speed_secondary_staged_with_primary_even_with_flow_meter_5_21_7_11():
    # 5.21.7.3 flow staging is for VARIABLE speed secondary pumps; constant speed pumps follow the primary pumps (5.21.7.11)
    # regardless of whether a secondary flow meter exists (cfg_sec_flow = 1 is the default).
    rig = Rig(["secpumps"], 2.0, cfg_po=0, cfg_sec_vsd=0, np_s=3, n_shwp=3, shwf_design=24.0, cfg_sec_flow=1)
    rig.put("en", 1)
    rig.put("R_plant_sec", 1)
    rig.put("pp_n", 2)
    rig.put("flow_s", 0.0)                       # flow staging would call 1 pump only
    rig.run(10, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 2
    # variable speed with the meter is still flow staged (not by pp_n)
    rig = Rig(["secpumps"], 2.0, cfg_po=0, cfg_sec_vsd=1, np_s=3, n_shwp=3, shwf_design=24.0, cfg_sec_flow=1)
    rig.put("en", 1)
    rig.put("R_plant_sec", 1)
    rig.put("pp_n", 3)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"sp_cmd{i}") for i in range(1, 5)) == 1


def test_primary_only_constant_speed_pumps_staged_with_boilers_5_21_6_10():
    # flow staging 5.21.6.4 only for primary-only HEADERED VARIABLE speed pumps; constant speed primary-only: pumps = boilers
    rig = Rig(["pumps"], 2.0, cfg_po=1, cfg_pri_vsd=0, np_p=3, n_phwp=3, phwf_design=24.0)
    rig.put("any_vlv", 1)
    rig.put("n_vlv", 2)
    rig.put("flow_p", 0.0)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 2
    approx(rig.get("pri_spd"), 100.0)
    rig = Rig(["pumps"], 2.0, cfg_po=1, cfg_pri_vsd=1, np_p=3, n_phwp=3, phwf_design=24.0)
    rig.put("any_vlv", 1)
    rig.put("n_vlv", 2)
    rig.put("flow_p", 0.0)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 1       # variable speed primary-only is flow staged


def test_pump_deceleration_limit_1_hz_per_s_when_disabled_5_1_15_4_b_1():
    # primary
    rig = Rig(["pumps"], 1.0, cfg_po=1, cfg_pri_vsd=1, np_p=2, n_phwp=2, pri_min_spd=10)
    rig.put("any_vlv", 1)
    rig.run(10, _follow_status)
    rig.put("dp_loop", 100.0)
    rig.put("bp_st1", 0)
    rig.run(5, _follow_status)
    v0 = rig.get("pri_spd")
    assert v0 > 50, v0
    rig.put("any_vlv", 0)                                           # disable
    rig.run(10, _follow_status)
    v = rig.get("pri_spd")
    assert v < v0 and v >= v0 - 10 * 100.0 / 60.0 - 1e-6, (v0, v)    # no faster than 1 Hz/s of 60 Hz = 1.667 %/s
    rig.run(120, _follow_status)
    approx(rig.get("pri_spd"), 0.0, 1e-6)
    # secondary
    rig = Rig(["secpumps"], 1.0, cfg_po=0, cfg_sec_vsd=1, np_s=2, n_shwp=2, cfg_sec_flow=1)
    rig.put("en", 1)
    rig.put("R_plant_sec", 1)
    rig.put("dp_loop", 100.0)
    rig.run(10, _follow_status)
    s0 = rig.get("sec_spd")
    assert s0 > 50, s0
    rig.put("en", 0)
    rig.run(10, _follow_status)
    s = rig.get("sec_spd")
    assert s < s0 and s >= s0 - 10 * 100.0 / 60.0 - 1e-6, (s0, s)
    rig.run(120, _follow_status)
    approx(rig.get("sec_spd"), 0.0, 1e-6)



# =====================================================================================================
# Condensation control (5.21.5) and minimum flow bypass (5.21.8)
# =====================================================================================================
def ref_cond_loop(t_ent_c):
    """reverse acting P-only loop: 0 % at 140 F, 100 % at 135 F boiler entering temperature (5.21.5.1/.3/.5)"""
    tf = t_ent_c * 1.8 + 32
    return max(0.0, min(100.0, (140.0 - tf) / 5.0 * 100.0))


def test_condensation_control_primary_only_5_21_5_1_2():
    rig = Rig(["bypass"], 2.0, cfg_po=1, has_bypass=1)
    rig.put("nc_run", 1)
    for tf, exp in ((141, 0), (140, 0), (138.75, 25), (137.5, 50), (136.25, 75), (135, 100), (130, 100)):
        rig.put("t_ent", F2C(tf))
        rig.run(2)
        approx(rig.get("min_cond_vlv"), exp, 0.02)
        approx(ref_cond_loop(F2C(tf)), exp, 0.01)
    rig.put("nc_run", 0)                       # loop disabled unless a non-condensing boiler is enabled (5.21.5.2)
    rig.run(2)
    approx(rig.get("min_cond_vlv"), 0)


def test_condensation_control_secondary_and_variable_primary_5_21_5_3_to_5_8():
    # variable-speed primary: 0-50 % -> MinPriCondSpd Bmin..100 ; 50-100 % -> MaxSecCondSpd 100..min speed
    rig = Rig(["bypass"], 2.0, cfg_po=0, cfg_pri_vsd=1, cfg_sec_vsd=1, bmin_spd=30.0, sec_min_spd=10.0)
    rig.put("nc_run", 1)
    for tf, mp, ms in ((140, 30, 100), (138.75, 65, 100), (137.5, 100, 100), (136.25, 100, 55), (135, 100, 10)):
        rig.put("t_ent", F2C(tf))
        rig.run(2)
        approx(rig.get("min_pri_cond_spd"), mp, 0.02)
        approx(rig.get("max_sec_cond_spd"), ms, 0.02)
    rig.put("nc_run", 0)                       # disabled: MinPriCondSpd = B-MinPriPumpSpdStage, MaxSecCondSpd = 100 % (5.21.5.6)
    rig.run(2)
    approx(rig.get("min_pri_cond_spd"), 30.0)
    approx(rig.get("max_sec_cond_spd"), 100.0)
    # constant-speed primary, variable-speed secondary: MaxSecCondSpd 100 % at 140 F -> minimum speed at 135 F, only while a secondary pump and an NC boiler are enabled
    rig = Rig(["bypass"], 2.0, cfg_po=0, cfg_pri_vsd=0, cfg_sec_vsd=1, sec_min_spd=10.0)
    rig.put("nc_run", 1)
    rig.put("sec_cmd_any", 1)
    for tf, ms in ((140, 100), (137.5, 55), (135, 10), (120, 10)):
        rig.put("t_ent", F2C(tf))
        rig.run(2)
        approx(rig.get("max_sec_cond_spd"), ms, 0.02)
    rig.put("sec_cmd_any", 0)
    rig.run(2)
    approx(rig.get("max_sec_cond_spd"), 100.0)
    approx(rig.get("min_pri_cond_spd"), 0.0)


def test_min_flow_bypass_valve_5_21_8():
    rig = Rig(["bypass"], 2.0, cfg_po=1, has_bypass=1)
    rig.put("minflow_sp", 6.0)
    rig.put("nc_run", 0)
    rig.run(10)
    approx(rig.get("byp_cmd"), 100.0)                    # no HW pump proven: valve open (5.21.8.6)
    rig.put("pri_run", 1)
    rig.put("flow_p", 3.0)                               # below the minimum-flow setpoint: stays open (loop biased 100 %)
    rig.run(120)
    approx(rig.get("byp_cmd"), 100.0)
    rig.put("flow_p", 12.0)                              # above setpoint: valve closes (reverse acting loop)
    rig.run(600)
    approx(rig.get("byp_cmd"), 0.0)
    rig.put("flow_p", 3.0)                               # flow falls below setpoint again: valve opens
    rig.run(600)
    approx(rig.get("byp_cmd"), 100.0)
    # larger of MinFlowVlvPos and MinCondVlvPos (5.21.8.5): non-condensing boiler running, entering temp 137.5 F -> 50 %
    rig.put("flow_p", 12.0)
    rig.put("nc_run", 1)
    rig.put("t_ent", F2C(137.5))
    rig.run(700)
    approx(rig.get("byp_cmd"), 50.0, 0.02)
    # pump stops: valve opens again ; bias to 100 % when the loop is re-enabled
    rig.put("pri_run", 0)
    rig.run(4)
    approx(rig.get("byp_cmd"), 100.0)
    rig.put("nc_run", 0)
    rig.put("pri_run", 1)
    rig.run(4)
    assert rig.get("byp_cmd") > 90.0
    # no bypass valve in the plant or not primary-only: output 0
    rig = Rig(["bypass"], 2.0, cfg_po=0)
    rig.run(10)
    approx(rig.get("byp_cmd"), 0.0)


# =====================================================================================================
# Alarms (5.21.10) and fault / hand detection (5.1.15.5)
# =====================================================================================================
def _first_true(rig, name, limit, hook=None):
    for k in range(int(limit / rig.dt)):
        if hook:
            hook(rig)
        rig.sim.scan()
        if rig.get(name) > 0.5:
            return rig.sim.t
    return None


def test_pump_alarms_levels_and_delays_5_21_10_5():
    rig = Rig(["alarms"], 1.0)
    rig.put("pp_cmd1", 1)
    rig.put("pp_st1", 0)
    t_flt = _first_true(rig, "pp_flt1", 60)
    assert 17 <= t_flt <= 20, t_flt                        # 15 s after command then 3 s (5.1.15.5.b.1.i)
    t_a2 = _first_true(rig, "pp_a2_1", 60)
    assert 29 <= t_a2 <= 32, t_a2                          # not evaluated until on for 15 s ; then 15 s (Level 2)
    rig.put("pp_st1", 1)                                   # status recovers: alarm clears, fault stays latched until reset
    rig.run(3)
    assert rig.get("pp_a2_1") == 0 and rig.get("pp_flt1") == 1
    rig.put("flt_reset", 1)
    rig.run(2)
    rig.put("flt_reset", 0)
    rig.run(2)
    assert rig.get("pp_flt1") == 0
    # commanded off, status on: Level 4 after 60 s + 15 s ; also hand operation
    rig = Rig(["alarms"], 1.0)
    rig.put("sp_cmd2", 0)
    rig.put("sp_st2", 1)
    t_a4 = _first_true(rig, "sp_a4_2", 120)
    assert 74 <= t_a4 <= 78, t_a4
    assert rig.get("sp_hand2") == 1
    # a pump that is commanded on and has status raises neither
    rig = Rig(["alarms"], 1.0)
    rig.put("pp_cmd3", 1)
    rig.put("pp_st3", 1)
    rig.run(200)
    assert rig.get("pp_a2_3") == 0 and rig.get("pp_a4_3") == 0 and rig.get("pp_flt3") == 0


def test_boiler_valve_and_temperature_alarms():
    rig = Rig(["alarms"], 1.0, cfg_vlv_endsw=1, cfg_ded=0)
    rig.put("b_vlv1", 1)
    rig.put("bv_open1", 0)
    t_f = _first_true(rig, "bv_flt1", 200)
    assert 89 <= t_f <= 93, t_f                            # valve not open 90 s after command: boiler fault (5.1.15.5.b.1.iii.b)
    t_a = _first_true(rig, "bv_a2_1", 200)
    assert 179 <= t_a <= 184, t_a                          # Level 2 valve alarm: 90 s evaluation delay + 90 s (5.21.10.6.a)
    rig.put("b_vlv2", 0)
    rig.put("bv_clsd2", 0)
    t_c = _first_true(rig, "bv_a4_2", 300)
    assert 179 <= t_c <= 184, t_c                          # commanded closed, not closed: Level 4
    # boiler in alarm passes through as Level 2
    rig.put("b_alm3", 1)
    rig.run(2)
    assert rig.get("b_a2_3") == 1
    # low leaving temperature: 15 F (8.33 K) below setpoint for 15 min, boiler enabled > 15 min: Level 3
    rig = Rig(["alarms"], 5.0)
    rig.put("sp_cond", 80.0)
    rig.put("b_en1", 1)
    rig.put("bt1", 80.0 - 8.4)
    rig.put("bret1", 60.0)
    t3 = _first_true(rig, "b_a3_1", 1500)
    assert 895 <= t3 <= 910, t3
    # dT across the boiler 11.6 K (> 10 F = 5.56 K): not a fault ; dT < 5.56 K: fault (latched)
    assert rig.get("bv_flt1") == 0
    rig.put("bret1", 80.0 - 8.4 - 3.0)
    rig.run(10)
    assert rig.get("bv_flt1") == 1
    # 14 F below: no alarm
    rig = Rig(["alarms"], 5.0)
    rig.put("sp_cond", 80.0)
    rig.put("b_en1", 1)
    rig.put("bt1", 80.0 - dF(14))
    rig.run(2400)
    assert rig.get("b_a3_1") == 0


def test_bypass_valve_feedback_and_sensor_failure_alarms():
    rig = Rig(["alarms"], 1.0)
    rig.put("byp_cmd", 50.0)
    rig.put("byp_fb", 41.0)                                # 9 % difference: no alarm
    rig.run(200)
    assert rig.get("byp_a2") == 0
    rig.put("byp_fb", 38.0)                                # 12 %: Level 2 after 90 s
    t = _first_true(rig, "byp_a2", 200)
    assert 89 <= t - 200 <= 93, t
    # temperature reading below 0 F (-17.78 C) is a sensor failure ; level by use
    rig = Rig(["alarms"], 1.0)
    rig.put("hwst", F2C(-1))
    rig.put("bt2", F2C(-1))
    rig.run(2)
    assert rig.get("sf_hwst") == 1 and rig.get("sens_a2") == 1       # control sensor: Level 2
    assert rig.get("sf_bt2") == 1 and rig.get("sens_a3") == 1        # monitoring-only sensor: Level 3
    rig.put("hwst", 60.0)
    rig.put("bt2", 60.0)
    rig.run(2)
    assert rig.get("sens_a2") == 0 and rig.get("sens_a3") == 0
    rig.put("ma_lo_dp1", 1)                                # 4-20 mA transducer below 2 mA, used for control
    rig.run(2)
    assert rig.get("sens_a2") == 1


def test_maintenance_interval_alarms_3000h_2000h_and_reset_on_ack():
    rig = Rig(["boilers"], 2.0, n_cond=2)
    rig.set_runtime("boilers", "b1 lifetime runtime", 1999.9)
    rig.run(4)
    assert rig.get("b_mal1") == 0
    rig.set_runtime("boilers", "b1 lifetime runtime", 2000.5)
    rig.run(4)
    assert rig.get("b_mal1") == 1                          # > 2000 h of Staging Runtime (Level 4)
    rig.put("mnt_ack", 1)                                  # acknowledge resets the Staging Runtime counter
    rig.run(8)
    rig.put("mnt_ack", 0)
    rig.run(4)
    assert rig.get("b_mal1") == 0
    rig = Rig(["pumps"], 2.0, cfg_po=0, np_p=2)
    rig.set_runtime("pumps", "pp_2 lifetime runtime", 3000.5)
    rig.run(4)
    assert rig.get("pp_mal2") == 1 and rig.get("pp_mal1") == 0     # > 3000 h
    rig.put("mnt_ack", 1)
    rig.run(8)
    rig.put("mnt_ack", 0)
    rig.run(4)
    assert rig.get("pp_mal2") == 0


# =====================================================================================================
# Performance monitoring (5.21.9)
# =====================================================================================================
def test_performance_monitoring_5_21_9():
    rig = Rig(["monitor"], 1.0, n_cond=2, mon_period=29.0, scan_time=1.0, bflow_mode=2)
    # 5.21.9.2: 1000 Btu/ft3 default: 10 m3/h -> 103.5 kW
    rig.put("gas_rate", 10.0)
    rig.run(2)
    approx(rig.get("gas_kw"), 10.0 * 1000 * 1.055056 / 0.0283168 / 3600, 0.01)
    approx(rig.get("gas_kw"), 103.5, 0.05)
    # 5.21.9.3 primary: 0.49*FLOWp*(PHWST - PHWRT)
    rig.put("flow_p", 10.0)
    rig.put("hwst", 80.0)
    rig.put("hwrt", 60.0)
    rig.run(2)
    approx(rig.get("q_actual"), ref_qrequired(10.0, 80.0, 60.0), 0.01)
    # 5.21.9.6 efficiency = load / gas
    approx(rig.get("plant_eff"), rig.get("q_actual") / rig.get("gas_kw"), 1e-6)
    # 5.21.9.4 secondary form
    rig2 = Rig(["monitor"], 1.0, q_sec=1)
    rig2.put("flow_s", 6.0)
    rig2.put("shwst", 75.0)
    rig2.put("shwrt", 55.0)
    rig2.run(2)
    approx(rig2.get("q_actual"), ref_qrequired(6.0, 75.0, 55.0), 0.01)
    # 5.21.9.5.a boiler load, flow proportional to design flow among operating boilers (equal boilers: 20 L/s / 2)
    rig.put("b_vlv1", 1)
    rig.put("b_vlv2", 1)
    rig.put("b_en1", 1)
    rig.put("b_en2", 1)
    rig.put("flow_p", 20.0)
    for i in (1, 2):
        rig.put(f"bt{i}", 80.0)
        rig.put(f"bret{i}", 60.0)
    rig.run(2)
    approx(rig.get("qb1"), ref_qrequired(10.0, 80.0, 60.0), 0.01)
    # mode 1: individual flow meter ; mode 3: design flow (12 L/s default)
    rig.put("bflow_mode", 1)
    rig.put("bflow1", 4.0)
    rig.run(2)
    approx(rig.get("qb1"), ref_qrequired(4.0, 80.0, 60.0), 0.01)
    rig.put("bflow_mode", 3)
    rig.run(2)
    approx(rig.get("qb1"), ref_qrequired(12.0, 80.0, 60.0), 0.01)
    # statistics: runtime/energy/load/peak accumulate each sample; year rollover moves YTD to previous year
    rig = Rig(["monitor"], 1.0, n_cond=2, mon_period=29.0, scan_time=1.0)
    rig.put("en", 1)
    rig.put("gas_rate", 10.0)
    rig.put("flow_p", 10.0)
    rig.put("hwst", 80.0)
    rig.put("hwrt", 60.0)
    rig.run(3600)
    approx(rig.get("pl_rt_ytd"), 1.0, 0.02)                                  # 1 h of plant runtime
    q = ref_qrequired(10.0, 80.0, 60.0)
    approx(rig.get("pl_ld_ytd"), q * 1.0, q * 0.03)                          # kWh of load
    approx(rig.get("pl_en_ytd"), 103.5 * 1.0, 103.5 * 0.03)                  # kWh of gas
    approx(rig.get("pl_pk_ytd"), q, 0.05)                                    # peak demand kW
    approx(rig.get("pl_avg_ytd"), q, q * 0.03)
    ytd = rig.get("pl_ld_ytd")
    rig.put("stat_year_roll", 1)
    rig.run(3)
    rig.put("stat_year_roll", 0)
    rig.run(3)
    approx(rig.get("pl_ld_prev"), ytd, ytd * 0.01)
    assert rig.get("pl_ld_ytd") < 10.0
    rig.put("stat_reset", 1)
    rig.run(3)
    rig.put("stat_reset", 0)
    approx(rig.get("pl_ld_prev"), 0.0)


# =====================================================================================================
# AFDD (5.21.11)
# =====================================================================================================
def _afdd_rig(warm=True, **par):
    rig = Rig(["afdd"], 5.0, afdd_alarmdelay=par.pop("alarmdelay", 30), **par)
    dpmax = rig.get("dp_max")
    base = dict(hwst=80.0, st_sp=80.0, hwrt=60.0, flow_p=10.0, flow_s=10.0, gauge=170.0, byp_cmd=0.0, minflow_sp=6.0,
                pri_run=1, sec_run=0, pri_spd=60.0, sec_spd=0.0, dp1=dpmax, stage=1, b_vlv1=1, b_en1=1,
                bt1=80.0, bret1=60.0)
    for k, v in base.items():
        rig.put(k, v)
    if warm:
        rig.run(1850)             # the first stage change (0 -> 1 at start-up) suspends evaluation for StageDelay
    return rig


def test_afdd_operating_state_and_delays_5_21_11_2_and_11():
    rig = _afdd_rig()
    rig.run(400)
    assert rig.sim.get(rig.progs["afdd"].local["osn"]) == 2          # one boiler enabled, pump on
    rig.put("b_vlv2", 1)
    rig.run(10)
    assert rig.sim.get(rig.progs["afdd"].local["osn"]) == 3
    rig.put("b_vlv1", 0)
    rig.put("b_vlv2", 0)
    rig.put("pri_run", 0)
    rig.run(10)
    assert rig.sim.get(rig.progs["afdd"].local["osn"]) == 1          # all closed / off: disabled
    # FC#6 HWST too low: 5-minute average + 5 F < setpoint, must persist AlarmDelay (30 min) before it is reported
    rig = _afdd_rig()
    rig.run(400)
    rig.put("hwst", 80.0 - dF(6))
    rig.run(2000)                                                    # 5 min average + 30 min AlarmDelay not yet complete
    assert rig.get("fc6") == 0
    rig.run(350)
    assert rig.get("fc6") == 1
    # a 4 F deviation (< 5 F) never alarms
    rig = _afdd_rig()
    rig.run(400)
    rig.put("hwst", 80.0 - dF(4))
    rig.run(4000)
    assert rig.get("fc6") == 0


def test_afdd_fault_conditions_in_test_mode():
    """Test Mode sets StageDelay and AlarmDelay to 0 for TestModeDelay minutes (5.21.11.12)."""
    def armed(**par):
        rig = _afdd_rig(**par)
        rig.put("afdd_test", 1)
        rig.run(10)
        rig.put("afdd_test", 0)
        rig.run(400)
        return rig
    # FC#4 DP too low with pumps at full speed
    rig = armed()
    rig.put("pri_spd", 100.0)
    rig.put("dp1", rig.get("dp_max") - psi(3))
    rig.run(400)
    assert rig.get("fc4") == 1
    rig.put("dp1", rig.get("dp_max") - psi(1))                       # within eDP (2 psi): no alarm
    rig.run(400)
    assert rig.get("fc4") == 0
    # FC#5 primary flow too low with bypass valve open
    rig = armed()
    rig.put("flow_p", 6.0 - 1.5)
    rig.put("byp_cmd", 100.0)
    rig.run(400)
    assert rig.get("fc5") == 1
    rig.put("byp_cmd", 50.0)
    rig.run(400)
    assert rig.get("fc5") == 0
    # FC#8 HWRT too high for condensing (HWRTavg - 5 F > 135 F) ; FC#9 too low for non-condensing boilers
    rig = armed(n_cond=2, n_nc=0)
    rig.put("hwrt", F2C(135 + 5) + 0.3)
    rig.run(400)
    assert rig.get("fc8") == 1 and rig.get("fc9") == 0
    rig = armed(n_cond=0, n_nc=2)
    rig.put("hwrt", F2C(135 - 5) - 0.3)
    rig.run(400)
    assert rig.get("fc9") == 1 and rig.get("fc8") == 0
    # FC#7 only when gauge pressure is monitored: < 0.9 x pre-charge
    rig = armed(afdd_has_gauge=1)
    rig.put("gauge", 0.9 * rig.get("afdd_etprecharge") - 5.0)
    rig.run(400)
    assert rig.get("fc7") == 1
    rig = armed()
    rig.put("gauge", 0.0)
    rig.run(400)
    assert rig.get("fc7") == 0                                       # gauge not monitored
    # FC#10 / FC#11 boiler sensor vs common sensor deviation (OS#2 only)
    rig = armed()
    rig.put("bt1", 80.0 + dF(6))
    rig.run(400)
    assert rig.get("fc10") == 1 and rig.get("fc11") == 0
    rig.put("bt1", 80.0)
    rig.put("bret1", 60.0 + dF(6))
    rig.run(400)
    assert rig.get("fc10") == 0 and rig.get("fc11") == 1
    # FC#1-#3 in OS#1: DP / flows reading with the pumps off
    rig = armed(cfg_po=0)
    for k in ("b_vlv1", "b_en1", "pri_run", "sec_run"):
        rig.put(k, 0)
    rig.put("dp1", psi(3))
    rig.put("flow_p", 3.0)
    rig.put("flow_s", 3.0)
    rig.run(400)
    assert rig.get("fc1") == 1 and rig.get("fc2") == 1 and rig.get("fc3") == 1
    rig.put("dp1", psi(1))
    rig.put("flow_p", 0.5)
    rig.put("flow_s", 0.5)
    rig.run(400)
    assert rig.get("fc1") == 0 and rig.get("fc2") == 0 and rig.get("fc3") == 0
    # operator suppression of an individual FC
    rig = armed(fc_sup6=1)
    rig.put("hwst", 70.0)
    rig.run(400)
    assert rig.get("fc6") == 0


def test_afdd_suspension_and_counters_5_21_11_9():
    # stage change suspends evaluation for StageDelay (30 min) ; maintenance mode suspends
    rig = _afdd_rig(alarmdelay=1)
    rig.run(400)
    rig.put("hwst", 70.0)
    rig.run(500)
    assert rig.get("fc6") == 1
    rig.put("stage", 2)
    rig.run(10)
    assert rig.get("fc6") == 0
    rig.run(1700)
    assert rig.get("fc6") == 0
    rig.run(300)
    assert rig.get("fc6") == 1
    rig.put("afdd_maint", 1)
    rig.run(10)
    assert rig.get("fc6") == 0
    # FC#14: more than StageMAX (2) stage changes in 60 min
    rig = _afdd_rig(alarmdelay=1)
    rig.put("afdd_test", 1)
    rig.run(10)
    rig.put("afdd_test", 0)
    rig.run(310)
    for st in (2, 1, 2):
        rig.put("stage", st)
        rig.run(20)
    assert rig.get("fc14") == 1
    # FC#13: more than BStartsMAX (2) starts of a boiler in 60 min
    rig = _afdd_rig(alarmdelay=1)
    rig.put("afdd_test", 1)
    rig.run(10)
    rig.put("afdd_test", 0)
    rig.run(310)
    for _ in range(3):
        rig.put("b_en1", 0)
        rig.run(10)
        rig.put("b_en1", 1)
        rig.run(10)
    assert rig.get("fc13") == 1
    # FC#12: more than OSMAX (2) operating state changes in 60 min
    rig = _afdd_rig(alarmdelay=1)
    rig.put("afdd_test", 1)
    rig.run(10)
    rig.put("afdd_test", 0)
    rig.run(310)
    for _ in range(2):
        rig.put("b_vlv1", 0)
        rig.put("pri_run", 0)
        rig.run(10)
        rig.put("b_vlv1", 1)
        rig.put("pri_run", 1)
        rig.run(10)
    assert rig.get("fc12") == 1


# =====================================================================================================
# End-to-end sequences (all programs wired through the shared points)
# =====================================================================================================
def _plant_model(rig, state, load_fn, ded=False):
    """crude plant: statuses follow commands, DP ~ pump speed, flow ~ speed, return temperature from the load"""
    def hook(r):
        t = r.sim.t
        for i in range(1, 5):
            r.put(f"pp_st{i}", r.get(f"pp_cmd{i}"))
            r.put(f"sp_st{i}", r.get(f"sp_cmd{i}"))
            if ded:
                r.put(f"bp_st{i}", r.get(f"b_vlv{i}"))
        spd = r.get("pri_spd")
        state["dp"] += (0.8 * spd - state["dp"]) * 0.05
        r.put("dp1", state["dp"])
        nopen = r.get("n_vlv")
        flow = 0.3 * spd * min(1, nopen) if nopen else 0.0
        r.put("flow_p", flow)
        Q = load_fn(t) if r.get("en") else 0.0
        hwst = r.get("st_sp")
        r.put("hwst", hwst)
        r.put("hwrt", hwst - Q / (KQ * flow) if flow > 0.5 else hwst - 5.0)
        r.put("shwrt", r.get("hwrt"))
    return hook


def test_end_to_end_primary_only_condensing_sequence():
    keys = ["enable", "staging", "boilers", "pumps", "secpumps", "bypass", "alarms"]
    rig = Rig(keys, 5.0, n_cond=2, cfg_po=1, np_p=2, n_phwp=2, phwf_design=24.0, dp_ki=2.0)
    rig.sim.put(rig.loc("enable", "oat"), 3.0)
    rig.put("R_plant", 1)
    rig.put("R_reset", 0)
    state = dict(dp=0.0)
    load = lambda t: 150.0 if t < 7200 else (1400.0 if t < 14400 else 0.0)
    hook = _plant_model(rig, state, load)
    log = []
    prev = {}

    def watch(r):
        hook(r)
        for n in ("en", "stage", "b_vlv1", "b_vlv2", "b_en1", "b_en2", "pp_cmd1", "pp_cmd2", "pri_run"):
            v = r.get(n) if n != "pp_cmd1" else r.get("pp_cmd1") + r.get("pp_cmd2") * 0   # lead pump only
            if prev.get(n) != v:
                log.append((r.sim.t, n, v))
                prev[n] = v
    rig.run(7000, watch)
    L = {(n, v): t for t, n, v in log}
    # 5.21.2.2: enable after 15 min disabled ; 5.21.2.4: lead valve opens + lead pump starts ; boiler only after the pump proves
    assert 895 <= L[("en", 1.0)] <= 910
    assert L[("b_vlv1", 1.0)] >= L[("en", 1.0)]
    assert L[("pri_run", 1.0)] >= L[("b_vlv1", 1.0)]
    assert L[("b_en1", 1.0)] >= L[("pri_run", 1.0)] and L[("b_en1", 1.0)] - L[("pri_run", 1.0)] <= 20
    assert rig.get("stage") == 1 and rig.get("b_en2") == 0
    assert rig.get("pri_spd") >= rig.get("pri_min_spd")
    approx(state["dp"], rig.get("dp_max"), 3.0)                               # pump DP held at HW-DPmax
    # high load: stage 2 (200% of B-STAGEMIN(2) = 800 kW exceeded by 1400 kW) ; lag boiler 30 s after its valve opens
    log.clear()
    rig.run(7200, watch)
    assert rig.get("stage") == 2 or any(n == "stage" and v == 2.0 for _, n, v in log), log
    t2 = [t for t, n, v in log if n == "stage" and v == 2.0][0]
    tv = [t for t, n, v in log if n == "b_vlv2" and v == 1.0 or n == "b_vlv1" and v == 1.0 and t > 8000]
    t0 = rig.sim.t
    rig.put("R_plant", 0)
    log.clear()
    rig.run(1500, watch)
    t_dis = [t for t, n, v in log if n == "en" and v == 0.0][0]
    assert 170 <= t_dis - t0 <= 195, (t0, t_dis)                              # 5.21.2.3.a: requests <= I for 3 minutes
    # 5.21.2.5: boilers off at once ; valves/pumps closed 3 minutes later
    t_ben = [t for t, n, v in log if n in ("b_en1", "b_en2") and v == 0.0]
    t_vlv = [t for t, n, v in log if n in ("b_vlv1", "b_vlv2") and v == 0.0]
    assert t_ben and t_vlv
    assert 170 <= max(t_vlv) - max(t_ben) <= 195, (t_ben, t_vlv)
    rig.run(120, watch)
    assert rig.get("pp_cmd1") + rig.get("pp_cmd2") == 0                       # headered pumps off when all valves closed


def test_dedicated_pumps_sequence_5_21_2_4_and_5_21_3_10():
    rig = Rig(["staging", "boilers"], 1.0, n_cond=2, cfg_ded=1)
    rig.put("en", 1)
    rig.put("pri_run", 0)
    rig.run(5)
    assert rig.get("b_vlv1") == 1 and rig.get("b_en1") == 0               # pump started, boiler waits for proof
    rig.put("bp_st1", 1)
    rig.run(3)
    assert rig.get("b_en1") == 1                                         # lead boiler enabled once its pump has proven
    # stage up: next lag pump starts, boiler enabled 30 s later
    rig.put("flow_p", 12.0)
    rig.put("st_sp", 82.2)
    rig.put("hwrt", 82.2 - 2000 / (KQ * 12.0))
    rig.run(1500, lambda r: r.put("bp_st2", r.get("b_vlv2")))
    assert rig.get("stage") == 2 and rig.get("b_vlv2") == 1
    # stage down again: boiler disabled at once, pump off after 3 minutes
    rig.put("hwrt", 82.2 - 100 / (KQ * 12.0))
    k = 0
    t_dis = t_off = None
    for _ in range(3000):
        rig.put("bp_st1", rig.get("b_vlv1"))
        rig.put("bp_st2", rig.get("b_vlv2"))
        rig.sim.scan()
        for i in (1, 2):
            if t_dis is None and rig.get(f"b_en{i}") == 0 and rig.get("stage") == 1:
                t_dis, which = rig.sim.t, i
        if t_dis is not None and t_off is None and rig.get(f"b_vlv{which}") == 0:
            t_off = rig.sim.t
    assert t_dis is not None and t_off is not None
    assert 178 <= t_off - t_dis <= 184, (t_dis, t_off)                    # 'after 3 minutes, turn off the pump'


def test_hybrid_noncondensing_first_boiler_waits_5_21_3_13():
    rig = Rig(["staging", "boilers"], 1.0, n_cond=1, n_nc=1)
    rig.put("en", 1)
    rig.put("pri_run", 1)
    rig.put("t_nc_up", 50.0)                 # upstream temp below 140 F (60 C)
    rig.put("st_sp", 82.2)
    rig.put("flow_p", 12.0)
    rig.put("hwrt", 82.2 - 2000 / (KQ * 12.0))
    rig.put("hwst", 82.2)
    t_up = None
    for k in range(4000):
        rig.sim.scan()
        if rig.get("stage") == 2 and t_up is None:
            t_up = rig.sim.t
        if t_up is not None and rig.get("b_vlv2") == 1:
            break
    assert rig.get("b_vlv2") == 1
    assert 295 <= rig.sim.t - t_up <= 310, (t_up, rig.sim.t)           # waits 5 minutes
    # or opens at once when the upstream HWST exceeds 140 F
    rig = Rig(["staging", "boilers"], 1.0, n_cond=1, n_nc=1)
    rig.put("en", 1)
    rig.put("pri_run", 1)
    rig.put("t_nc_up", 61.0)
    rig.put("st_sp", 82.2)
    rig.put("flow_p", 12.0)
    rig.put("hwrt", 82.2 - 2000 / (KQ * 12.0))
    rig.put("hwst", 82.2)
    for k in range(4000):
        rig.sim.scan()
        if rig.get("stage") == 2:
            break
    rig.run(3)
    assert rig.get("b_vlv2") == 1


def test_system_ok_and_plant_on_5_1_19():
    rig = Rig(["alarms"], 5.0, sok_min_boilers=1)
    dpmax = rig.get("dp_max")
    for k, v in dict(en=1, dist_run=1, b_en1=1, b_hlt1=1, b_hlt2=1, st_sp=80.0, hwst=80.0, dp1=dpmax).items():
        rig.put(k, v)
    rig.run(20)
    assert rig.get("plant_on") == 1 and rig.get("system_ok") == 0           # proven on but not yet 5 minutes at setpoint
    rig.run(290)
    assert rig.get("system_ok") == 1                                         # 5 minutes achieving HWST and DP setpoints
    rig.put("hwst", 80.0 - dF(6))                                            # not achieving setpoint
    rig.run(10)
    assert rig.get("system_ok") == 0
    rig.put("hwst", 80.0)
    rig.run(310)
    assert rig.get("system_ok") == 1
    rig.put("sok_min_boilers", 2)
    rig.put("b_hlt2", 0)                                                     # only one healthy boiler: system cannot serve the load
    rig.run(10)
    assert rig.get("system_ok") == 0
    rig.put("b_hlt2", 1)
    rig.run(10)
    assert rig.get("system_ok") == 1
    rig.put("hwst", F2C(-5))                                                 # control sensor failure inhibits SystemOK (default)
    rig.run(10)
    assert rig.get("sens_a2") == 1 and rig.get("system_ok") == 0
    rig.put("hwst", 80.0)
    rig.put("en", 0)
    rig.run(10)
    assert rig.get("plant_on") == 0 and rig.get("system_ok") == 0


def test_primary_secondary_lead_boiler_waits_for_secondary_pump_5_21_2_4():
    rig = Rig(["staging", "boilers"], 1.0, n_cond=2, cfg_po=0)
    rig.put("en", 1)
    rig.put("pri_run", 1)
    rig.put("sec_run", 0)
    rig.run(10)
    assert rig.get("b_vlv1") == 1 and rig.get("b_en1") == 0
    rig.put("sec_run", 1)
    rig.run(3)
    assert rig.get("b_en1") == 1


def test_request_summation_interface():
    rig = Rig(["requests"], 1.0)
    for i, (a, b) in enumerate(((3, 1), (2, 1), (0, 0), (1, 1)), start=1):
        rig.put(f"rq_reset{i}", a)
        rig.put(f"rq_plant{i}", b)
    rig.put("rq_sec2", 0)                                    # load 2 is on another loop
    rig.run(2)
    assert rig.get("R_reset") == 6 and rig.get("R_plant") == 3 and rig.get("R_plant_sec") == 2


def test_end_to_end_primary_secondary_variable_primary_sequence():
    keys = ["enable", "staging", "boilers", "pumps", "secpumps", "bypass", "alarms"]
    rig = Rig(keys, 5.0, n_cond=2, n_nc=0, cfg_po=0, cfg_pri_vsd=1, cfg_sec_vsd=1, np_p=2, np_s=2, n_shwp=2,
              shwf_design=24.0, dec_mode=2, bmin_spd=30.0, cfg_sec_flow=1)
    rig.sim.put(rig.loc("enable", "oat"), 3.0)
    rig.put("R_plant", 1)
    rig.put("R_plant_sec", 1)
    st = dict(dp=0.0)
    log = {}

    def hook(r):
        for i in range(1, 5):
            r.put(f"pp_st{i}", r.get(f"pp_cmd{i}"))
            r.put(f"sp_st{i}", r.get(f"sp_cmd{i}"))
        sspd = r.get("sec_spd")
        st["dp"] += (0.8 * sspd - st["dp"]) * 0.05
        r.put("dp1", st["dp"])
        fs = 0.2 * sspd if r.get("sec_run") else 0.0
        r.put("flow_s", fs)
        r.put("flow_p", 0.2 * r.get("pri_spd") * min(1, r.get("n_vlv")) if r.get("pri_run") else 0.0)
        Q = 1300 if r.sim.t > 3000 else 200
        r.put("hwst", r.get("st_sp"))
        r.put("hwrt", r.get("st_sp") - Q / (KQ * max(fs, 0.5)) if r.get("sec_run") else r.get("st_sp") - 5)
        r.put("shwrt", r.get("hwrt"))
        r.put("hwst_prv", r.get("st_sp"))
        r.put("t_sec_dec", r.get("st_sp"))
        for n in ("en", "b_vlv1", "pri_run", "sec_run", "b_en1", "b_vlv2", "b_en2"):
            if r.get(n) and n not in log:
                log[n] = r.sim.t
    rig.run(4500, hook)
    assert 895 <= log["en"] <= 910
    assert log["b_vlv1"] <= log["pri_run"] + 1 and log["pri_run"] <= log["b_en1"]
    assert log["sec_run"] <= log["b_en1"]                              # lead boiler waits for primary AND secondary lead pumps (5.21.2.4.b/c)
    assert rig.get("stage") == 2 and log["b_en2"] - log["b_vlv2"] in range(25, 36)
    assert rig.get("pri_spd") >= rig.get("bmin_spd") - 1e-6            # variable primary never below B-MinPriPumpSpdStage
    assert rig.get("sec_spd") >= rig.get("sec_min_spd")
    assert rig.get("sec_cmd_any") == 1 and rig.get("dist_run") == 1


def test_hybrid_lead_lag_is_per_group_and_dedicated_primary_pumps_are_not_headered():
    rig = _staging_rig(2.0, n_cond=2, n_nc=2)
    P = "boilers"
    for i, h_ in ((1, 500), (2, 100), (3, 900), (4, 300)):
        rig.set_runtime(P, f"b{i} lifetime runtime", h_)
    rig.put("st_sp", 82.2)
    rig.put("flow_p", 12.0)
    rig.put("hwrt", 82.2 - 100 / (KQ * 12.0))
    rig.run(10)
    rank = rig.progs[P].local["rank"]
    r = [rig.sim.get(x) for x in rank]
    assert r == [1, 0, 1, 0], r                         # condensing: B2 (100 h) leads B1 ; non-condensing: B4 (300 h) leads B3 (900 h)
    assert rig.get("b_en2") == 1 and rig.get("b_en1") == 0 and rig.get("b_en3") == 0 and rig.get("b_en4") == 0
    # dedicated primary pumps: the headered primary pump group stays off, pri_run follows the boiler pump status
    rig = Rig(["pumps"], 2.0, cfg_ded=1, cfg_po=0)
    rig.put("any_vlv", 1)
    rig.put("n_vlv", 1)
    rig.run(10, _follow_status)
    assert sum(rig.get(f"pp_cmd{i}") for i in range(1, 5)) == 0 and rig.get("pri_run") == 0
    rig.put("bp_st2", 1)
    rig.run(4)
    assert rig.get("pri_run") == 1


def test_bypass_open_comparator_does_not_stick_at_zero():
    """Comparator holds its state at equality: the 'bypass > 0 %' test must release when the valve returns to exactly 0 %."""
    rig = _staging_rig(1.0, n_cond=2, cfg_po=1)
    pt = blk_out(rig, "staging", "bypass > 0%")
    rig.put("byp_cmd", 15.0)
    rig.run(4)
    assert rig.sim.get(pt) == 1
    rig.put("byp_cmd", 0.0)
    rig.run(4)
    assert rig.sim.get(pt) == 0


def test_weighted_average_supply_temperature_5_21_3_9_e_and_6_15():
    """Design-flow weighted boiler supply temperature: valves open for staging (3.9.e), boilers enabled for the pump requests (6.15)."""
    rig = Rig(["boilers"], 2.0, n_cond=2, n_nc=1, df_c=10.0, df_n=20.0, hwst_wavg=1)
    for i in (1, 2, 3):
        rig.put(f"b_valid{i}", 1)
        rig.put(f"b_hlt{i}", 1)
    rig.put("b_isc1", 1)
    rig.put("b_isc2", 1)
    rig.put("en", 1)
    rig.put("pri_run", 1)
    rig.put("stage", 3)
    rig.put("k_cond", 2)
    rig.put("k_nc", 1)
    rig.put("t_nc_up", 70.0)
    rig.put("hwst", 99.0)
    for i, t in ((1, 80.0), (2, 70.0), (3, 60.0)):
        rig.put(f"bt{i}", t)
    rig.run(200)
    assert [rig.get(f"b_en{i}") for i in (1, 2, 3)] == [1, 1, 1]
    approx(rig.get("hwst_used"), (10 * 80 + 10 * 70 + 20 * 60) / 40.0, 1e-9)      # weights = HW-DesFlowX (10, 10, 20 L/s)
    approx(rig.get("hwst_prv"), (10 * 80 + 10 * 70 + 20 * 60) / 40.0, 1e-9)
    rig.put("stage", 1)
    rig.put("k_cond", 1)
    rig.put("k_nc", 0)
    rig.run(10)
    rig.run(200)
    # one boiler left enabled: weighted average is that boiler's temperature (the other valves are closed after 3 min)
    assert sum(rig.get(f"b_en{i}") for i in (1, 2, 3)) == 1
    en_i = [i for i in (1, 2, 3) if rig.get(f"b_en{i}")][0]
    approx(rig.get("hwst_used"), {1: 80.0, 2: 70.0, 3: 60.0}[en_i], 1e-9)
    rig.put("hwst_wavg", 0)                                                         # a common sensor exists: its value is used
    rig.run(4)
    approx(rig.get("hwst_used"), 99.0, 1e-9)


# =====================================================================================================
if __name__ == "__main__":
    t0 = time.time()
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            t1 = time.time()
            fn()
            n += 1
            print(f"ok  {name}  ({time.time() - t1:.1f}s)")
    print(f"{n} tests passed in {time.time() - t0:.1f}s")
