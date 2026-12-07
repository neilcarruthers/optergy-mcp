"""
Tests for the G36-2021 VAV terminal unit area (5.5 cooling only, 5.6 with reheat).  Run:  python3 tests/test_vav.py
(plain asserts; also pytest-compatible).

Two independent halves:
  REF   - the reference model below was written directly from the standard's text/tables (clause cited on every function),
          without looking at the block graph.
  GRAPH - the generated Optergy block programs (tools/prog_vav.py) executed by tools/ddcsim.py (+ a Restrictor model added
          here) and compared with REF.
The simulator is a model of documented block semantics, NOT the Optergy engine; UNCONFIRMED block behaviour is listed in
GAPS at the bottom of conformance/vav_matrix.md.
"""
import itertools
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import prog_vav                      # noqa: E402
from ddcsim import Sim, gen, BIN_TYPES   # noqa: E402

_PARSE = {}


# =================================================================================================
# REFERENCE MODEL (from the standard)
# =================================================================================================
MODES = ("occ", "cd", "su", "wu", "sb", "un")      # Occupied, Cooldown, Setup, Warmup, Setback, Unoccupied (columns of Tables 5.5.4/5.6.4)

MODE_NUM = dict(occ=1, wu=2, cd=3, sb=4, su=5, un=6)     # zone group mode enumeration (CONVENTIONS.md)

# Table 5.5.4 (printed p.71)
T554 = {
    "cmax": dict(occ="Vcool-max", cd="Vcool-max", su="Vcool-max", wu="0", sb="0", un="0"),
    "min":  dict(occ="Vmin*", cd="0", su="0", wu="0", sb="0", un="0"),
    "hmax": dict(occ="Vheat-max", cd="0", su="0", wu="Vcool-max", sb="Vcool-max", un="0"),
}
# Table 5.6.4 (printed p.73)
T564 = {
    "cmax": dict(occ="Vcool-max", cd="Vcool-max", su="Vcool-max", wu="0", sb="0", un="0"),
    "cmin": dict(occ="Vmin*", cd="0", su="0", wu="0", sb="0", un="0"),
    "min":  dict(occ="Vmin*", cd="0", su="0", wu="0", sb="0", un="0"),
    "hmin": dict(occ="Max(Vheat-min,Vmin*)", cd="Vheat-min", su="0", wu="Vheat-max", sb="Vheat-max", un="0"),
    "hmax": dict(occ="Max(Vheat-max,Vmin*)", cd="Vheat-max", su="0", wu="Vcool-max", sb="Vcool-max", un="0"),
}


def _val(sym, V):
    if sym == "0":
        return 0.0
    if sym.startswith("Max("):
        a, b = sym[4:-1].split(",")
        return max(_val(a, V), _val(b, V))
    return V[sym]


def endpoints(table, mode, V):
    return {k: _val(row[mode], V) for k, row in table.items()}


def zone_state(lc, lh):                                     # 5.3.5
    if lh != 0 and lc == 0:
        return "heating"
    if lc != 0 and lh == 0:
        return "cooling"
    return "deadband"


def vspt_cooling_only(mode, lc, lh, V, sat, tz, margin=3.0):   # 5.5.5.1-5.5.5.3
    ep = endpoints(T554, mode, V)
    st = zone_state(lc, lh)
    if st == "cooling":
        v = ep["min"] + lc / 100.0 * (ep["cmax"] - ep["min"])
        if sat > tz:                                          # 5.5.5.1.a
            v = min(v, ep["min"])
    elif st == "deadband":
        v = ep["min"]                                         # 5.5.5.2
    else:
        v = ep["min"] + lh / 100.0 * (ep["hmax"] - ep["min"])
        if sat < tz + margin:                                 # 5.5.5.3.a
            v = min(v, ep["min"])
    return v


def vspt_reheat(mode, lc, lh, V, sat, tz, dat, margin=3.0):   # 5.6.5.1-5.6.5.3
    ep = endpoints(T564, mode, V)
    st = zone_state(lc, lh)
    if st == "cooling":
        v = ep["cmin"] + lc / 100.0 * (ep["cmax"] - ep["cmin"])
        if sat > tz:                                          # 5.6.5.1.a
            v = min(v, ep["min"])
    elif st == "deadband":
        v = ep["min"]                                         # 5.6.5.2
    else:                                                     # 5.6.5.3.a/b (51..100 % read as continuous 50..100 %)
        v = ep["hmin"]
        if lh > 50 and dat > tz + margin:
            v = ep["hmin"] + (lh - 50) / 50.0 * (ep["hmax"] - ep["hmin"])
    return v


def dat_setpoint(state, mode, lh, sat_sp, thtg, maxT=11.0, dat_min=10.0):   # 5.6.5.3.a, 5.6.5.4
    if state == "heating":
        top = thtg + maxT
        sat_sp = min(sat_sp, top)                 # reset cannot start above its own maximum
        sp = sat_sp + (top - sat_sp) * min(lh, 50.0) / 50.0
    else:
        sp = dat_min
    if mode == "occ":
        sp = max(sp, dat_min)
    return sp


def suppression_seconds(tz, new_sp):                         # 5.1.20.1.b: 9 min per K, <= 30 min
    return min(30.0, 9.0 * abs(tz - new_sp)) * 60.0


class ReqRef:
    """Step-wise reference of the request rules (5.5.8 / 5.6.8), 1 s steps."""

    def __init__(self):
        self.t3 = self.t2 = 0.0
        self.lat_c = self.lat_p = self.lat_h = self.lat_pl = False
        self.p3 = self.p2 = 0.0
        self.h3 = self.h2 = 0.0

    @staticmethod
    def _timer(t, cond, dt):
        return (t + dt) if cond else 0.0

    def sat(self, dt, tz, tclg, loop, suppressed):           # 5.5.8.1
        self.t3 = self._timer(self.t3, tz - tclg > 3, dt)
        self.t2 = self._timer(self.t2, tz - tclg > 2, dt)
        if loop > 95:
            self.lat_c = True
        elif loop < 85:
            self.lat_c = False
        if self.t3 >= 120 and not suppressed:
            return 3
        if self.t2 >= 120 and not suppressed:
            return 2
        return 1 if self.lat_c else 0

    def pressure(self, dt, vact, vspt, damper):              # 5.5.8.2
        self.p3 = self._timer(self.p3, vact < 0.5 * vspt and vspt > 0 and damper > 95, dt)
        self.p2 = self._timer(self.p2, vact < 0.7 * vspt and vspt > 0 and damper > 95, dt)
        if damper > 95:
            self.lat_p = True
        elif damper < 85:
            self.lat_p = False
        if self.p3 >= 60:
            return 3
        if self.p2 >= 60:
            return 2
        return 1 if self.lat_p else 0

    def hw(self, dt, dat_sp, dat, valve, enabled=True):      # 5.6.8.3, 5.6.8.4
        self.h3 = self._timer(self.h3, enabled and dat_sp - dat > 17, dt)
        self.h2 = self._timer(self.h2, enabled and dat_sp - dat > 8, dt)
        if valve > 95:
            self.lat_h = True
        elif valve < 85:
            self.lat_h = False
        if valve > 95:
            self.lat_pl = True
        elif valve < 10:
            self.lat_pl = False
        r = 3 if self.h3 >= 300 else 2 if self.h2 >= 300 else (1 if self.lat_h else 0)
        return r, (1 if self.lat_pl else 0)


# =================================================================================================
# simulator with Restrictor support (ddcsim does not model it)
# =================================================================================================
class VSim(Sim):
    def __init__(self, specs, points=None, dt=1.0):
        super().__init__(specs, points, dt)
        segs = []
        for name, blks in self.blocks:
            cur = []
            for b in blks:
                if b["type"] == "RestrictorBlock":
                    if cur:
                        segs.append((name, cur))
                        cur = []
                    segs.append((name, [b]))
                else:
                    cur.append(b)
            if cur:
                segs.append((name, cur))
        self._segs = segs

    def _read(self, raw):             # same as Sim._read with memoised parameter parsing (speed only)
        p = _PARSE.get(raw)
        if p is None:
            p = _PARSE[raw] = gen.parse_param(raw)
        if p["kind"] == "unused":
            return 0.0
        if p["kind"] == "const":
            x = float(p["value"])
            return (1.0 - x if x in (0.0, 1.0) else 100 - x) if p["negate"] else x
        if p["kind"] == "point":
            x = self.v.get(f"{p['type']}-{p['instance']}", 0.0)
            if p["negate"]:
                x = (0.0 if x else 1.0) if p["type"] in BIN_TYPES else 100.0 - x
            return x
        raise ValueError("branch not supported")

    def scan(self):
        t0 = self.t
        for name, blks in self._segs:
            if len(blks) == 1 and blks[0]["type"] == "RestrictorBlock":
                self._restrictor(name, blks[0])
            else:
                self.blocks = [(name, blks)]
                super().scan()
        self.t = t0 + self.dt

    def _restrictor(self, name, b):   # model: zero while Reset FALSE, else slew toward input at max up/down per second
        ins = {k: v for k, v in b["inputs"]}
        outs = dict(b["outputs"])
        st = self.state.setdefault((name, b["seq"]), {})
        x = self._read(ins["Analog Data Input"])
        rst = self._read(ins["Binary Reset Input"]) != 0
        up, dn = self._read(ins["Maximum Up Count"]), self._read(ins["Maximum Down Count"])
        o = st.get("o", 0.0)
        if not rst:
            o = 0.0
        elif x > o:
            o = min(x, o + up * self.dt)
        else:
            o = max(x, o - dn * self.dt)
        st["o"] = o
        self._write(outs["Output"], o)


class Rig:
    def __init__(self, box, which=("loops", "alarms", "requests"), dt=1.0, fast=True):
        self.box = box
        reg, self.progs = prog_vav.build(box)
        tmp = tempfile.mkdtemp(prefix="vavtest_")
        specs, pts = [], []
        for k in ("loops", "alarms", "requests"):
            if k in which:
                b = self.progs[k].write(tmp)
                specs.append(b + ".spec.json")
                pts.append(b + ".points.json")
        self.sim = VSim(specs, pts, dt)
        self.which = which
        if fast and "loops" in which:      # P-only loops, no rate limit: loop % = 2*Kp*E = 50*E
            self.put("ki_c", 0)
            self.put("ki_h", 0)
            self.put("rate", 1e5)
            self.put("ki_d", 0)
            if box == "rh":
                self.put("ki_v", 0)

    def _prog(self, key):
        for w in self.which:
            if key in self.progs[w].local:
                return self.progs[w]
        raise KeyError(key)

    def pid(self, key, prog=None):
        return (self.progs[prog] if prog else self._prog(key)).local[key]

    def put(self, key, v, prog=None):
        self.sim.put(self.pid(key, prog), v)

    def get(self, key, prog=None):
        return self.sim.get(self.pid(key, prog))

    def run(self, s):
        self.sim.run(s)

    def mode(self, m):
        self.put("mode", MODE_NUM[m])


def approx(a, b, tol=1e-6):
    assert abs(a - b) <= tol, f"{a} != {b} (tol {tol})"


def param_default(prog, key):
    for pt in prog.points:
        if pt["key"] == key:
            return pt["default"]
    raise KeyError(key)


# =================================================================================================
# GRAPH vs REF: endpoints, airflow, state
# =================================================================================================
TZ, TCLG, THTG = 25.0, 24.0, 21.0


def _drive(rig, kind, E):
    """Set Tz so that the requested loop = 50*E % (Kp 25, P only). kind 'c' cooling, 'h' heating, 'd' deadband."""
    rig.put("tclg", TCLG)
    rig.put("thtg", THTG)
    if kind == "c":
        rig.put("tz", TCLG + E)
    elif kind == "h":
        rig.put("tz", THTG - E)
    else:
        rig.put("tz", 22.5)


def _settle(rig, n=40):
    rig.run(n)


def test_p_only_loop_formula():
    """Loop % = 2*(Kp*E) with Ki = 0 (PID 50..100 mapped to 0..100); zero on the wrong side of setpoint (5.3.4.2/.3)."""
    rig = Rig("co", ("loops",))
    rig.mode("occ")
    for E, exp in ((0.2, 10.0), (0.5, 25.0), (1.0, 50.0), (2.0, 100.0), (3.0, 100.0)):
        _drive(rig, "c", E)
        _settle(rig)
        approx(rig.get("loop_c"), exp, 1e-6)
        approx(rig.get("loop_h"), 0.0)
    for E, exp in ((0.5, 25.0), (2.0, 100.0)):
        _drive(rig, "h", E)
        _settle(rig, 80)
        approx(rig.get("loop_h"), exp, 1e-6)
        approx(rig.get("loop_c"), 0.0)


def test_tables_and_airflow_cooling_only():
    V = {"Vcool-max": 300.0, "Vheat-max": 150.0, "Vmin*": 60.0}
    rig = Rig("co", ("loops",))
    rig.put("vc_max", 300)
    rig.put("vh_max", 150)
    rig.put("vmin", 60)
    rig.put("vh_sched", 1)
    rig.put("sat", 13)
    n = 0
    for mode in MODES:
        rig.mode(mode)
        ep_ref = endpoints(T554, mode, V)
        for kind, E in (("d", 0), ("c", 0.5), ("c", 1.0), ("c", 2.0), ("h", 0.5), ("h", 1.0), ("h", 2.0)):
            _drive(rig, kind, E)
            # heating SAT must exceed room + 3 K so the 5.5.5.3.a cap does not apply; cooling needs SAT < room
            rig.put("sat", 13 if kind != "h" else rig.sim.get(rig.pid("tz")) + 10)
            _settle(rig)
            lc, lh = rig.get("loop_c"), rig.get("loop_h")
            tz = rig.get("tz")
            for k, key in (("cmax", "ep_cmax"), ("min", "ep_min"), ("hmax", "ep_hmax")):
                approx(rig.get(key), ep_ref[k])
            approx(rig.get("vspt"), vspt_cooling_only(mode, lc, lh, V, rig.get("sat"), tz), 1e-6)
            n += 1
    assert n == 42
    # spot values straight from the table
    rig.mode("wu")
    _drive(rig, "h", 2.0)
    rig.put("sat", 40)
    _settle(rig)
    approx(rig.get("vspt"), 300.0)             # Warmup: heating loop 100 % -> Vcool-max (Table 5.5.4)
    rig.mode("occ")
    _settle(rig)
    approx(rig.get("vspt"), 150.0)             # Occupied: heating loop 100 % -> Vheat-max
    rig.mode("cd")
    _settle(rig)
    approx(rig.get("vspt"), 0.0)               # Cooldown: heating maximum 0, minimum 0
    rig.mode("un")
    _drive(rig, "c", 2.0)
    rig.put("sat", 13)
    _settle(rig)
    approx(rig.get("vspt"), 0.0)               # Unoccupied: everything 0


def test_tables_and_airflow_reheat():
    V = {"Vcool-max": 300.0, "Vheat-max": 150.0, "Vmin*": 60.0, "Vheat-min": 80.0}
    rig = Rig("rh", ("loops",))
    rig.put("vc_max", 300)
    rig.put("vh_max", 150)
    rig.put("vmin", 60)
    rig.put("vh_min", 80)
    n = 0
    for mode in MODES:
        rig.mode(mode)
        ep_ref = endpoints(T564, mode, V)
        for kind, E in (("d", 0), ("c", 0.5), ("c", 2.0), ("h", 0.3), ("h", 0.5), ("h", 0.75), ("h", 1.0), ("h", 2.0)):
            for dat_hot in (True, False):
                _drive(rig, kind, E)
                tz = rig.get("tz")
                rig.put("sat", 13 if kind != "h" else 13)
                rig.put("dat", tz + 10 if dat_hot else tz + 1)
                _settle(rig)
                lc, lh = rig.get("loop_c"), rig.get("loop_h")
                for k, key in (("cmax", "ep_cmax"), ("min", "ep_min"), ("hmax", "ep_hmax"), ("hmin", "ep_hmin")):
                    approx(rig.get(key), ep_ref[k])
                approx(rig.get("vspt"), vspt_reheat(mode, lc, lh, V, 13, tz, rig.get("dat")), 1e-6)
                n += 1
    assert n == 96
    # Table 5.6.4 spot values
    rig.mode("occ")
    _drive(rig, "h", 0.5)               # heating loop 25 % -> airflow = heating minimum = Max(Vheat-min, Vmin*) = 80
    rig.put("dat", 40)
    _settle(rig)
    approx(rig.get("vspt"), 80.0)
    _drive(rig, "h", 2.0)               # 100 % with DAT > Tz + 3 -> Max(Vheat-max, Vmin*) = 150
    _settle(rig)
    approx(rig.get("vspt"), 150.0)
    rig.mode("wu")
    _settle(rig)
    approx(rig.get("vspt"), 300.0)      # Warmup heating loop 100 %: heating max = Vcool-max
    _drive(rig, "h", 0.5)               # Warmup heating loop 25 %: heating minimum = Vheat-max = 150
    _settle(rig)
    approx(rig.get("vspt"), 150.0)
    rig.mode("cd")                       # Cooldown heating: Vheat-min..Vheat-max
    _drive(rig, "h", 0.5)
    _settle(rig)
    approx(rig.get("vspt"), 80.0)
    rig.mode("su")
    _settle(rig)
    approx(rig.get("vspt"), 0.0)


def test_vmin_star_in_occupied_and_max_rule():
    rig = Rig("rh", ("loops",))
    rig.put("vmin_ext", 1)
    rig.put("vmin_star_in", 120)
    rig.put("vmin_in", 100)
    rig.put("vh_min", 40)
    rig.put("vh_max", 100)
    rig.mode("occ")
    _drive(rig, "d", 0)
    _settle(rig)
    approx(rig.get("ep_min"), 120)                    # Vmin* in Occupied
    approx(rig.get("ep_hmin"), 120)                   # Max(Vheat-min, Vmin*)
    approx(rig.get("ep_hmax"), 120)                   # Max(Vheat-max, Vmin*)
    approx(rig.get("vspt"), 120)                      # deadband = minimum endpoint
    rig.mode("cd")
    _settle(rig)
    approx(rig.get("ep_min"), 0)
    approx(rig.get("ep_hmin"), 40)                    # Vheat-min in Cooldown
    approx(rig.get("ep_hmax"), 100)


def test_cooling_only_vheat_max_unscheduled_equals_vcool_max():   # 3.1.2.1.b
    rig = Rig("co", ("loops",))
    rig.put("vc_max", 300)
    rig.put("vh_max", 150)
    rig.put("vh_sched", 0)
    rig.mode("occ")
    _drive(rig, "d", 0)
    _settle(rig)
    approx(rig.get("ep_hmax"), 300)
    rig.put("vh_sched", 1)
    _settle(rig)
    approx(rig.get("ep_hmax"), 150)


def test_supply_air_caps():
    # 5.5.5.1.a / 5.5.5.3.a (cooling-only)
    rig = Rig("co", ("loops",))
    rig.mode("occ")
    _drive(rig, "c", 2.0)
    rig.put("sat", 30)                                 # SAT > room (25): cooling airflow limited to minimum
    _settle(rig)
    approx(rig.get("vspt"), 60)
    rig.put("sat", 13)
    _settle(rig)
    approx(rig.get("vspt"), 300)
    rig.put("vh_sched", 1)
    _drive(rig, "h", 2.0)
    rig.put("sat", 21.99)                              # room 19: SAT below 19 + 3 K -> limited to minimum (5.5.5.3.a)
    _settle(rig)
    approx(rig.get("vspt"), 60)
    rig.put("sat", 22.0)                               # exactly room + 3 K is not "less than": no limit
    _settle(rig)
    approx(rig.get("vspt"), 150)
    # 5.6.5.1.a (reheat) and 5.6.5.3.b DAT gate
    rig = Rig("rh", ("loops",))
    rig.mode("occ")
    _drive(rig, "c", 2.0)
    rig.put("sat", 30)
    _settle(rig)
    approx(rig.get("vspt"), 60)
    _drive(rig, "h", 2.0)
    rig.put("sat", 13)
    rig.put("dat", 22.0)                               # room 19 + 3 = 22 -> not greater: stays at heating minimum
    _settle(rig)
    approx(rig.get("vspt"), rig.get("ep_hmin"))
    rig.put("dat", 22.5)
    _settle(rig)
    approx(rig.get("vspt"), rig.get("ep_hmax"))


def test_dat_setpoint_and_coil():
    rig = Rig("rh", ("loops",))
    rig.put("maxT", 11)
    rig.put("sat_sp", 13)
    rig.put("kp_v", 5)
    rig.mode("occ")
    # 5.6.5.3.a: 0 % -> AHU SAT setpoint ... 50 % -> Thtg + MaxT (21 + 11 = 32 C, the 90.1 example on p.75)
    for E, exp in ((0.0001, 13.0), (0.5, 13 + (32 - 13) * 0.5), (1.0, 32.0), (2.0, 32.0)):
        _drive(rig, "h", E)
        rig.put("dat", 20)
        _settle(rig, 80)
        lh = rig.get("loop_h")
        approx(rig.get("dat_sp"), dat_setpoint("heating", "occ", lh, 13, 21), 1e-4)
        if E >= 1.0:
            approx(rig.get("dat_sp"), 32.0, 1e-9)
    # coil modulates DAT to setpoint (5.6.5.3.c): E = 32 - 20 = 12 K, Kp 5 -> 50 + 60 -> clamp 100 -> valve 100 %
    approx(rig.get("valve"), 100.0)
    rig.put("dat", 32)
    _settle(rig)
    approx(rig.get("valve"), 0.0)
    rig.put("dat", 31)                                 # 1 K below: PID 55 -> 10 %
    _settle(rig)
    approx(rig.get("valve"), 10.0, 1e-6)
    # 5.6.5.4: Occupied deadband keeps DAT no lower than 10 C; cooling the same; heating coil otherwise disabled
    _drive(rig, "d", 0)
    rig.put("dat", 8)
    _settle(rig, 80)
    approx(rig.get("dat_sp"), 10.0)
    approx(rig.get("valve_en"), 1)
    approx(rig.get("valve"), 2 * 5 * 2.0, 1e-6)        # E = 2 K -> PID 60 -> valve 20 %
    rig.put("dat", 12)
    _settle(rig)
    approx(rig.get("valve"), 0.0)
    _drive(rig, "c", 1.0)
    rig.put("dat", 8)
    _settle(rig)
    approx(rig.get("valve_en"), 1)                     # Occupied cooling: coil enabled only for the DAT-minimum guard
    # not Occupied and not heating: coil disabled (5.6.5.1 / 5.6.5.2)
    rig.mode("cd")
    _settle(rig)
    approx(rig.get("valve_en"), 0)
    approx(rig.get("valve"), 0.0)
    # non-Occupied heating: coil enabled, DAT setpoint from the loop with no 10 C floor requirement
    rig.mode("wu")
    _drive(rig, "h", 2.0)
    rig.put("dat", 20)
    _settle(rig, 80)
    approx(rig.get("valve_en"), 1)
    # 5.6.7.f force heating off
    rig.mode("occ")
    rig.put("ovr_htg_off", 1)
    _settle(rig)
    approx(rig.get("valve_en"), 0)
    approx(rig.get("valve"), 0.0)
    rig.put("ovr_htg_off", 0)
    # 5.6.5.3.c.1: coil disabled with output 0 immediately in TAV closed periods
    _settle(rig)
    assert rig.get("valve") > 0
    rig.put("tav_closed", 1)
    rig.run(2)
    approx(rig.get("valve"), 0.0)


def test_zone_state_and_loop_enable():
    rig = Rig("rh", ("loops",), fast=False)            # defaults: rate limit 25 %/min, Ki 2
    rig.put("ki_c", 0)
    rig.put("ki_h", 0)
    rig.mode("occ")
    _drive(rig, "d", 0)
    rig.run(60)
    assert rig.get("state") == 2 and rig.get("loop_c") == 0 and rig.get("loop_h") == 0
    # 5.1.9 default: loop output limited to 25 % per minute
    _drive(rig, "c", 2.0)
    rig.run(60)
    approx(rig.get("loop_c"), 25.0, 0.5)
    assert rig.get("state") == 3
    rig.run(300)
    approx(rig.get("loop_c"), 100.0)
    # overlap while the rate-limited cooling loop decays and the heating loop rises: both nonzero -> deadband (5.3.5.3)
    _drive(rig, "h", 2.0)
    rig.run(20)
    assert rig.get("loop_c") > 0 and rig.get("loop_h") > 0
    assert rig.get("state") == 2 and rig.get("s_clg") == 0 and rig.get("s_htg") == 0
    rig.run(300)
    assert rig.get("loop_c") == 0 and rig.get("state") == 1 and rig.get("s_htg") == 1
    # 5.3.4.1: heating loop disabled once above the heating setpoint and output zero for 30 s
    _drive(rig, "d", 0)
    rig.run(300)
    assert rig.get("loop_h") == 0 and rig.get("state") == 2


def test_loop_neutral_on_reenable():
    """5.1.3: on (re)enable the integral starts neutral, so the loop output starts near 2*Kp*E, not at the old integral."""
    rig = Rig("co", ("loops",))
    rig.put("ki_c", 40)                                  # strong integral
    rig.mode("occ")
    _drive(rig, "c", 0.2)
    rig.run(120)
    assert rig.get("loop_c") > 10.0 + 5                  # integral has wound up
    _drive(rig, "d", 0)
    rig.run(60)                                          # disabled after 30 s of zero output
    approx(rig.get("loop_c"), 0.0)
    _drive(rig, "c", 0.2)
    rig.run(1)
    approx(rig.get("loop_c"), 10.0, 1.0)


def test_damper_loop_and_overrides():
    rig = Rig("co", ("loops",))
    rig.put("kp_d", 0.5)
    rig.mode("occ")
    _drive(rig, "c", 2.0)
    rig.put("sat", 13)
    rig.put("vact", 0)
    _settle(rig)
    approx(rig.get("vspt"), 300)
    # Vspt 300 = 100 % of Vcool-max, Vact 0: E = 100 %, Kp 0.5 -> 100 % damper
    approx(rig.get("damper"), 100.0)
    rig.put("vact", 300)                                 # on setpoint, P-only: PID 50 -> 0 %
    _settle(rig)
    approx(rig.get("damper"), 0.0)
    rig.put("vact", 270)                                 # 10 % below: PID 50 + 5 -> 10 %
    _settle(rig)
    approx(rig.get("damper"), 10.0)
    rig.mode("un")
    _settle(rig)
    approx(rig.get("vspt"), 0.0)
    approx(rig.get("damper"), 0.0)                       # setpoint 0: closed
    # 5.5.7: zone-level override switches follow a zone group change, then may be changed locally (5.4.5)
    rig.mode("occ")
    rig.put("g_ovr_flow", 2)
    rig.run(2)
    approx(rig.get("ovr_flow"), 2)
    approx(rig.get("vspt"), 300.0)                       # force Vcool-max
    rig.put("g_ovr_flow", 3)
    rig.run(2)
    approx(rig.get("vspt"), 60.0)                        # force Vmin
    rig.put("ovr_flow", 1)                               # zone-level changed to a different value; group unchanged
    rig.run(5)
    approx(rig.get("ovr_flow"), 1)
    approx(rig.get("vspt"), 0.0)                         # force zero
    rig.put("ovr_flow", 0)
    rig.run(2)
    approx(rig.get("vspt"), 300.0)                       # back to loop-driven (cooling loop 100 %)
    rig.put("g_ovr_damper", 1)
    rig.run(2)
    approx(rig.get("damper"), 0.0)                       # force closed
    rig.put("g_ovr_damper", 2)
    rig.run(2)
    approx(rig.get("damper"), 100.0)                     # force open
    rig.put("ovr_damper", 0)
    rig.put("vact", 300)
    rig.run(2)
    approx(rig.get("damper"), 0.0)


def test_reheat_override_vheat_max_and_group_heating_off():
    rig = Rig("rh", ("loops",))
    rig.put("vh_max", 130)
    rig.mode("occ")
    _drive(rig, "d", 0)
    rig.put("g_ovr_flow", 4)
    rig.run(3)
    approx(rig.get("vspt"), 130)                         # 5.6.7.d
    rig.put("g_ovr_htg_off", 1)
    rig.run(3)
    approx(rig.get("ovr_htg_off"), 1)
    approx(rig.get("valve_en"), 0)


# =================================================================================================
# GRAPH vs REF: requests
# =================================================================================================
def _req_rig(box):
    rig = Rig(box, ("requests",), fast=False)
    rig.put("systemok", 1)
    rig.put("tz", 24)
    rig.put("tclg", 24)
    rig.put("vspt", 0)
    rig.put("damper", 0)
    rig.put("loop_c", 0)
    if box == "rh":
        rig.put("valve", 0)
        rig.put("valve_en", 1)
        rig.put("dat_sp", 30)
        rig.put("dat", 30)
    rig.sim.dt = 60.0
    rig.run(2400)                                        # let the power-up setpoint "change" suppression expire (30 min)
    rig.sim.dt = 1.0
    return rig


def test_sat_requests_levels_and_delay():
    rig = _req_rig("co")
    ref = ReqRef()
    assert rig.get("sup_sp") == 0 and rig.get("r_sat") == 0
    seq = []
    rig.put("tz", 24 + 3.5)
    for t in range(1, 400):
        rig.run(1)
        exp = ref.sat(1.0, 27.5, 24.0, 0.0, False)
        seq.append((t, rig.get("r_sat"), exp))
        assert abs(rig.get("r_sat") - exp) < 1e-9, (t, rig.get("r_sat"), exp)
    assert seq[100][1] == 0 and seq[125][1] == 3             # 2-minute delay, then 3 requests
    # 2 K < excess <= 3 K -> 2 requests after 2 minutes
    rig.put("tz", 24 + 2.5)
    for t in range(1, 200):
        rig.run(1)
        exp = ref.sat(1.0, 26.5, 24.0, 0.0, False)
        assert abs(rig.get("r_sat") - exp) < 1e-9, (t, rig.get("r_sat"), exp)
    approx(rig.get("r_sat"), 2)
    # below 2 K: (c) loop > 95 -> 1 request until loop < 85, else 0
    rig.put("tz", 24.5)
    rig.put("loop_c", 96)
    rig.run(3)
    approx(rig.get("r_sat"), 1)
    rig.put("loop_c", 90)
    rig.run(3)
    approx(rig.get("r_sat"), 1)
    rig.put("loop_c", 84.9)
    rig.run(3)
    approx(rig.get("r_sat"), 0)
    rig.put("loop_c", 95)
    rig.run(3)
    approx(rig.get("r_sat"), 0)                              # exactly 95 is not "greater than 95"
    # multiplier (5.1.14.2.c)
    rig.put("loop_c", 100)
    rig.put("mult_sat", 3)
    rig.run(3)
    approx(rig.get("r_sat_raw"), 1)
    approx(rig.get("r_sat"), 3)
    rig.put("mult_sat", 0)
    rig.run(3)
    approx(rig.get("r_sat"), 0)


def test_setpoint_change_suppression():
    rig = _req_rig("co")
    # Tz 25 when the setpoint moves 24 -> 26: |25 - 26| = 1 K -> 9 min = 540 s of suppression
    rig.put("tz", 25.0)
    rig.run(10)
    ref = ReqRef()
    rig.put("tclg", 26.0)
    rig.run(1)                                                # change seen with Tz = 25
    assert rig.get("sup_sp") == 1
    approx(rig.get("sup_hold"), 540.0)
    rig.put("tz", 30.0)                                       # then 4 K above the new setpoint, held
    for t in range(1, 700):
        rig.run(1)
        exp = ref.sat(1.0, 30.0, 26.0, 0.0, t < 540)
        # reference: timers run during suppression, requests released when suppression ends (+-2 scans of edge alignment)
        got = rig.get("r_sat")
        if abs(t - 540) > 2:
            assert got == exp, (t, got, exp)
    # maximum 30 min (5.1.20.1.b): 10 K gap -> 90 min capped to 30 min
    rig.put("tz", 24.0)
    rig.put("tclg", 24.0)
    rig.run(2000)
    rig.put("tclg", 34.0)
    rig.put("tz", 24.0)
    rig.run(1)
    approx(rig.get("sup_hold"), 1800.0)
    # reference function
    approx(suppression_seconds(25, 26), 540.0)
    approx(suppression_seconds(24, 34), 1800.0)
    approx(suppression_seconds(24, 24.5), 270.0)


def test_pressure_requests():
    rig = _req_rig("co")
    ref = ReqRef()
    rig.put("vspt", 100)
    rig.put("damper", 100)
    rig.put("vact", 40)                                       # < 50 % of setpoint with damper > 95 %
    for t in range(1, 80):
        rig.run(1)
        exp = ref.pressure(1.0, 40, 100, 100)
        assert rig.get("r_p") == exp, (t, rig.get("r_p"), exp)
    approx(rig.get("r_p"), 3)
    rig.put("vact", 60)                                       # < 70 %
    for t in range(1, 80):
        rig.run(1)
        exp = ref.pressure(1.0, 60, 100, 100)
        assert rig.get("r_p") == exp, (t, rig.get("r_p"), exp)
    approx(rig.get("r_p"), 2)
    rig.put("vact", 80)                                       # adequate flow: (c) damper > 95 -> 1 request, no delay
    rig.run(2)
    approx(rig.get("r_p"), 1)
    rig.put("damper", 90)                                     # still 1 until < 85
    rig.run(2)
    approx(rig.get("r_p"), 1)
    rig.put("damper", 84)
    rig.run(2)
    approx(rig.get("r_p"), 0)
    # (c) has no delay (verified above: 2 s), and setpoint 0 disables (a)/(b)
    rig.put("vspt", 0)
    rig.put("vact", 0)
    rig.put("damper", 100)
    rig.run(100)
    approx(rig.get("r_p"), 1)
    rig.put("mult_p", 2)
    rig.run(2)
    approx(rig.get("r_p"), 2)


def test_hw_requests_and_plant_request():
    rig = _req_rig("rh")
    ref = ReqRef()
    rig.put("dat_sp", 35)
    rig.put("dat", 15)                                        # 20 K low
    for t in range(1, 310):
        rig.run(1)
        r, pl = ref.hw(1.0, 35, 15, 0)
        assert rig.get("r_hw") == r, (t, rig.get("r_hw"), r)
    approx(rig.get("r_hw"), 3)
    rig.put("dat", 25)                                        # 10 K low -> 2 after 5 min
    for t in range(1, 310):
        rig.run(1)
        r, pl = ref.hw(1.0, 35, 25, 0)
        assert rig.get("r_hw") == r, (t, rig.get("r_hw"), r)
    approx(rig.get("r_hw"), 2)
    rig.put("dat", 35)
    rig.run(2)
    approx(rig.get("r_hw"), 0)
    # valve (c) 95/85 and plant request 95/10 (5.6.8.4)
    rig.put("valve", 96)
    rig.run(2)
    approx(rig.get("r_hw"), 1)
    approx(rig.get("r_hwp"), 1)
    rig.put("valve", 60)
    rig.run(2)
    approx(rig.get("r_hw"), 0)                                # below 85: HW reset request drops
    approx(rig.get("r_hwp"), 1)                               # plant request holds until < 10 %
    rig.put("valve", 10)
    rig.run(2)
    approx(rig.get("r_hwp"), 1)
    rig.put("valve", 9.9)
    rig.run(2)
    approx(rig.get("r_hwp"), 0)
    # SAT and pressure requests are present in the reheat program too (5.6.8.1/5.6.8.2)
    rig.put("loop_c", 100)
    rig.run(2)
    approx(rig.get("r_sat"), 1)
    # request coil disabled -> no DAT-based request (setpoint does not exist)
    rig.put("valve_en", 0)
    rig.put("dat_sp", 40)
    rig.put("dat", 10)
    rig.run(400)
    approx(rig.get("r_hw"), 0)


def test_request_hours_runhours_reset_alarm():
    rig = _req_rig("co")
    rig.put("rh_reset_sat", 1)                                 # clear the accumulation done while the rig settled
    rig.run(3)
    rig.put("rh_reset_sat", 0)
    rig.run(3)
    approx(rig.get("rh_sat"), 0.0)
    rig.put("loop_c", 100)                                    # 1 request (c), constant
    rig.sim.dt = 5.0
    rig.run(3600)                                              # 1 hour
    assert abs(rig.get("rh_sat") - 1.0) <= 5 / 60 + 1e-9, rig.get("rh_sat")   # x/60 * requests per 5 min step
    assert abs(rig.get("run_sat") - 1.0) <= 5 / 60 + 1e-9
    assert abs(rig.get("cum_sat") - 100.0) <= 9.0
    rig.put("mode", 6)                                         # Unoccupied: run-hours stop accumulating
    r0 = rig.get("run_sat")
    rig.run(1800)
    approx(rig.get("run_sat"), r0)
    rig.put("mode", 1)
    # SystemOK FALSE: accumulator holds
    rig.put("systemok", 0)
    a0 = rig.get("rh_sat")
    rig.run(1800)
    approx(rig.get("rh_sat"), a0)
    rig.put("systemok", 1)
    # manual reset (momentary BV) and global reset
    rig.put("rh_reset_sat", 1)
    rig.run(10)
    rig.put("rh_reset_sat", 0)
    approx(rig.get("rh_sat"), 0.0)
    approx(rig.get("run_sat"), 0.0)
    rig.run(1000)
    assert rig.get("rh_sat") > 0
    rig.put("g_rh_reset_sat", 1)
    rig.run(10)
    approx(rig.get("rh_sat"), 0.0)
    rig.put("g_rh_reset_sat", 0)
    # automatic reset when run-hours exceed 400
    rig.put("run_sat", 399.95)
    rig.put("rh_sat", 100.0)
    rig.run(600)
    assert rig.get("run_sat") < 1.0 and rig.get("rh_sat") < 1.0
    # Level 4 alarm: multiplier > 0, cumulative % > 70, run-hours > 40
    rig.put("loop_c", 0)
    rig.put("run_sat", 50.0)
    rig.put("rh_sat", 40.0)
    rig.run(10)
    approx(rig.get("cum_sat"), 80.0, 1e-6)
    approx(rig.get("alm_rh_sat"), 1)
    rig.put("mult_sat", 0)
    rig.run(20)
    approx(rig.get("alm_rh_sat"), 0)
    rig.put("mult_sat", 1)
    rig.put("run_sat", 30.0)                                   # run-hours below 40: no alarm (but post-exit suppression 7 d anyway)
    rig.run(10)
    approx(rig.get("alm_rh_sat"), 0)


# =================================================================================================
# alarms
# =================================================================================================
def _alm_rig(box):
    rig = Rig(box, ("alarms",), fast=False)
    rig.put("vspt", 100)
    rig.put("vact", 100)
    rig.put("damper", 50)
    rig.put("sf_run", 1)
    rig.put("ahu_ok", 1)
    rig.put("vc_max", 300)
    if box == "rh":
        rig.put("hw_ok", 1)
        rig.put("hw_on", 1)
        rig.put("valve_en", 1)
        rig.put("dat_sp", 30)
        rig.put("dat", 30)
        rig.put("valve", 50)
        rig.put("sat", 13)
    rig.sim.dt = 5.0
    return rig


def _hold(rig, seconds):
    rig.run(seconds)


def test_low_airflow_alarms():
    for box in ("co", "rh"):
        rig = _alm_rig(box)
        rig.put("vact", 65)                                    # < 70 % but > 50 %
        _hold(rig, 590)
        assert rig.get("alm_lowflow4") == 0
        _hold(rig, 20)
        assert rig.get("alm_lowflow4") == 1 and rig.get("alm_lowflow3") == 0
        rig.put("vact", 45)                                    # < 50 %
        _hold(rig, 610)
        assert rig.get("alm_lowflow3") == 1 and rig.get("alm_lowflow4") == 1
        # clear: exit hysteresis 5 s
        rig.put("vact", 100)
        rig.run(5)
        rig.run(5)
        assert rig.get("alm_lowflow4") == 0 and rig.get("alm_lowflow3") == 0
        # post-exit suppression (5.1.12.5): Level 4 7 d, Level 3 24 h by default -> same alarm cannot re-trigger
        rig.put("vact", 45)
        _hold(rig, 1200)
        assert rig.get("alm_lowflow4") == 0 and rig.get("alm_lowflow3") == 0
        assert param_default(rig.progs["alarms"], "post3_s") == 86400
        assert param_default(rig.progs["alarms"], "post4_s") == 604800
    # setpoint zero: no low-airflow alarm
    rig = _alm_rig("co")
    rig.put("vspt", 0)
    rig.put("vact", 0)
    _hold(rig, 1300)
    assert rig.get("alm_lowflow4") == 0
    # suppression: importance multiplier 0 (5.5.6.1.c), AHU SystemOK false (5.1.19.5.c), maintenance mode (5.1.12.2.a)
    for how in ("mult", "ahu", "maint"):
        rig = _alm_rig("co")
        rig.put("vact", 40)
        if how == "mult":
            rig.put("mult_p", 0)
        elif how == "ahu":
            rig.put("ahu_ok", 0)
        else:
            rig.put("maint", 1)
        _hold(rig, 1300)
        assert rig.get("alm_lowflow4") == 0 and rig.get("alm_lowflow3") == 0, how


def test_flow_sensor_and_leaking_damper_alarms():
    rig = _alm_rig("co")
    rig.put("sf_run", 0)                                       # fan off
    rig.put("vspt", 0)
    rig.put("vact", 29)                                        # threshold = max(10 % x 300 = 30, 23.6 L/s) = 30
    _hold(rig, 1900)
    assert rig.get("alm_flowcal") == 0
    rig.put("vact", 31)
    _hold(rig, 1790)
    assert rig.get("alm_flowcal") == 0
    _hold(rig, 20)
    assert rig.get("alm_flowcal") == 1                          # 30 minutes
    # small box: threshold is the 50 cfm floor (23.6 L/s)
    rig = _alm_rig("co")
    rig.put("vc_max", 100)
    rig.put("sf_run", 0)
    rig.put("vspt", 0)
    rig.put("vact", 24)
    _hold(rig, 1810)
    assert rig.get("alm_flowcal") == 1
    # leaking damper: damper 0 %, flow above threshold, fan ON, 10 min
    rig = _alm_rig("co")
    rig.put("vspt", 0)
    rig.put("damper", 0)
    rig.put("vact", 40)
    _hold(rig, 590)
    assert rig.get("alm_leakdmp") == 0
    _hold(rig, 20)
    assert rig.get("alm_leakdmp") == 1
    rig = _alm_rig("co")
    rig.put("vspt", 0)
    rig.put("damper", 0)
    rig.put("vact", 40)
    rig.put("sf_run", 0)
    _hold(rig, 700)
    assert rig.get("alm_leakdmp") == 0


def test_reheat_alarms_low_dat_and_leaking_valve():
    rig = _alm_rig("rh")
    rig.put("dat_sp", 30)
    rig.put("dat", 21.0)                                       # 9 K below: Level 4 (8.3 K) only
    _hold(rig, 590)
    assert rig.get("alm_lowdat4") == 0
    _hold(rig, 20)
    assert rig.get("alm_lowdat4") == 1 and rig.get("alm_lowdat3") == 0
    rig.put("dat", 12.0)                                       # 18 K below: Level 3 (17 K)
    _hold(rig, 610)
    assert rig.get("alm_lowdat3") == 1
    # 8.2 K below setpoint is not enough
    rig = _alm_rig("rh")
    rig.put("dat", 30 - 8.2)
    _hold(rig, 1300)
    assert rig.get("alm_lowdat4") == 0
    # suppressed when the HW plant is not proven ON, HW SystemOK false, or hot-water multiplier 0
    for how in ("plant", "hwok", "mult"):
        rig = _alm_rig("rh")
        rig.put("dat", 5)
        {"plant": lambda: rig.put("hw_on", 0), "hwok": lambda: rig.put("hw_ok", 0), "mult": lambda: rig.put("mult_hw", 0)}[how]()
        _hold(rig, 1300)
        assert rig.get("alm_lowdat4") == 0 and rig.get("alm_lowdat3") == 0, how
    # low-temperature suppression does not suppress the leaking-damper alarm when only HW SystemOK is false
    rig = _alm_rig("rh")
    rig.put("hw_ok", 0)
    rig.put("vspt", 0)
    rig.put("damper", 0)
    rig.put("vact", 40)
    _hold(rig, 700)
    assert rig.get("alm_leakdmp") == 1
    # leaking valve: valve 0 %, DAT above AHU SAT + 3 K, fan ON, 15 min
    rig = _alm_rig("rh")
    rig.put("valve", 0)
    rig.put("valve_en", 0)
    rig.put("dat", 16.5)                                       # 13 + 3 = 16 -> above
    _hold(rig, 890)
    assert rig.get("alm_leakvlv") == 0
    _hold(rig, 20)
    assert rig.get("alm_leakvlv") == 1
    rig = _alm_rig("rh")
    rig.put("valve", 0)
    rig.put("valve_en", 0)
    rig.put("dat", 15.9)
    _hold(rig, 1000)
    assert rig.get("alm_leakvlv") == 0


def test_box_systemok_and_in_alarm():
    rig = _alm_rig("co")
    _hold(rig, 290)
    assert rig.get("systemok") == 0
    _hold(rig, 20)
    assert rig.get("systemok") == 1 and rig.get("in_alarm") == 0
    rig.put("vact", 40)
    _hold(rig, 700)
    assert rig.get("in_alarm") == 1                            # Level 4 + Level 3 low-airflow alarms
    assert rig.get("systemok") == 0                            # Level 3 inhibits SystemOK (5.1.19.4.a)
    rig = _alm_rig("co")
    rig.put("vact", 65)
    _hold(rig, 900)
    assert rig.get("alm_lowflow4") == 1 and rig.get("systemok") == 1   # Level 4 alone does not inhibit


# =================================================================================================
# defaults taken from the standard (printed pages in parentheses)
# =================================================================================================
def test_default_values_from_standard():
    for box in ("co", "rh"):
        reg, progs = prog_vav.build(box)
        L, A, R = progs["loops"], progs["alarms"], progs["requests"]
        assert param_default(L, "rate") == 25                  # 5.1.9 (p.41)
        assert param_default(L, "en_dly") == 30                # 5.3.4.1 (p.67-68)
        assert param_default(L, "sat_dt") == 3                 # 5.5.5.3.a (p.72), 5.6.5.3.b (p.75)
        assert param_default(R, "t_hi") == 3 and param_default(R, "t_lo") == 2 and param_default(R, "t_delay") == 120   # 5.5.8.1 (p.73)
        assert param_default(R, "up95") == 95 and param_default(R, "dn85") == 85
        assert param_default(R, "f50") == 0.5 and param_default(R, "f70") == 0.7 and param_default(R, "p_delay") == 60    # 5.5.8.2
        assert param_default(R, "sup_per_k") == 9 and param_default(R, "sup_max") == 30     # 5.1.20.1.b (p.57)
        assert param_default(R, "rh_x") == 5 and param_default(R, "rh_reset_h") == 400      # 5.1.14.2.a (p.44-45)
        assert param_default(R, "rh_alm_h") == 40 and param_default(R, "rh_alm_pct") == 70
        assert param_default(R, "mult_sat") == 1 and param_default(R, "mult_p") == 1
        assert param_default(A, "f70") == 0.7 and param_default(A, "f50") == 0.5 and param_default(A, "lf_delay") == 600  # 5.5.6.1
        assert param_default(A, "cal_frac") == 0.1 and abs(param_default(A, "cal_min") - 50 * 0.4719) < 0.1
        assert param_default(A, "cal_delay") == 1800 and param_default(A, "leak_delay") == 600     # 5.5.6.2/.3
        assert param_default(A, "exit_s") == 5 and param_default(A, "post3_s") == 86400 and param_default(A, "post4_s") == 604800
        if box == "rh":
            assert param_default(L, "dat_min") == 10           # 5.6.5.4 (p.75)
            assert param_default(L, "vh_min") == 0             # 3.1.2.2.e (p.8): zero for HW coils
            assert param_default(R, "h_hi") == 17 and param_default(R, "h_lo") == 8 and param_default(R, "h_delay") == 300   # 5.6.8.3 (p.77)
            assert param_default(R, "pl_dn") == 10             # 5.6.8.4
            assert param_default(R, "mult_hw") == 1
            assert param_default(A, "dat4") == 8.3 and param_default(A, "dat3") == 17 and param_default(A, "lowdat_delay") == 600  # 5.6.6.2
            assert param_default(A, "leakv_delay") == 900      # 5.6.6.5


def test_strict_thresholds_at_boundaries():
    """'exceeds' / 'greater than' are strict: exactly 3 K (2 K) above setpoint does not count (5.5.8.1.a/b)."""
    rig = _req_rig("co")
    rig.put("tz", 27.0)                                        # exactly 3 K: not > 3, but > 2 -> 2 requests
    rig.run(130)
    approx(rig.get("r_sat"), 2)
    rig.put("tz", 26.0)                                        # exactly 2 K: no request
    rig.run(130)
    approx(rig.get("r_sat"), 0)
    rig.put("tz", 27.01)
    rig.run(125)
    approx(rig.get("r_sat"), 3)
    # damper exactly 95 % is not "greater than 95 %"
    rig.put("tz", 24.0)
    rig.put("damper", 95.0)
    rig.run(5)
    approx(rig.get("r_p"), 0)
    rig.put("damper", 95.01)
    rig.run(5)
    approx(rig.get("r_p"), 1)


def test_random_agreement_with_reference_model():
    import random
    rnd = random.Random(36)
    for box in ("co", "rh"):
        rig = Rig(box, ("loops",))
        n = 0
        for _ in range(120):
            vc, vh, vm, vhn = rnd.choice((200, 300, 450)), rnd.choice((80, 150, 220)), rnd.choice((30, 60, 100)), rnd.choice((0, 40, 90))
            rig.put("vc_max", vc)
            rig.put("vh_max", vh)
            rig.put("vmin", vm)
            if box == "co":
                rig.put("vh_sched", 1)
            else:
                rig.put("vh_min", vhn)
            mode = rnd.choice(MODES)
            rig.mode(mode)
            kind, E = rnd.choice((("d", 0), ("c", rnd.uniform(0.01, 2.5)), ("h", rnd.uniform(0.01, 2.5))))
            _drive(rig, kind, E)
            tz = rig.get("tz")
            sat = rnd.choice((13.0, tz + 1.0, tz + 3.0, tz + 8.0, 40.0))
            dat = tz + rnd.choice((0.0, 2.9, 3.0, 3.1, 12.0))
            rig.put("sat", sat)
            if box == "rh":
                rig.put("dat", dat)
            _settle(rig)
            lc, lh = rig.get("loop_c"), rig.get("loop_h")
            if box == "co":
                V = {"Vcool-max": vc, "Vheat-max": vh, "Vmin*": vm}
                exp = vspt_cooling_only(mode, lc, lh, V, sat, tz)
            else:
                V = {"Vcool-max": vc, "Vheat-max": vh, "Vmin*": vm, "Vheat-min": vhn}
                exp = vspt_reheat(mode, lc, lh, V, sat, tz, dat)
            assert abs(rig.get("vspt") - exp) < 1e-6, (box, mode, kind, E, sat, dat, rig.get("vspt"), exp)
            n += 1
        assert n == 120


def test_tav_hooks_last_position_and_vspt_star():
    """Interface to the zones-area TAV program: Vspt before TAV is published, Vspt* replaces it, damper restarts at the last open position."""
    rig = Rig("co", ("loops",))
    rig.mode("occ")
    _drive(rig, "c", 2.0)
    rig.put("sat", 13)
    _settle(rig)
    approx(rig.get("vspt_pre"), 300.0)                   # zone.vspt = Vspt before TAV
    rig.put("tav_on", 1)
    rig.put("tav_star", 0.0)                             # closed period: Vspt* = 0
    rig.put("tav_closed", 1)
    rig.run(3)
    approx(rig.get("vspt"), 0.0)
    approx(rig.get("damper"), 0.0)                       # damper loop disabled, output 0 (5.2.2.1.f)
    approx(rig.get("vspt_pre"), 300.0)
    rig.put("tav_closed", 0)
    rig.put("tav_star", 150.0)                           # open period: Vspt* = Vm
    rig.put("vact", 150.0)                               # on setpoint -> proportional action 0
    rig.put("tav_last", 40.0)
    rig.run(2)
    approx(rig.get("vspt"), 150.0)
    approx(rig.get("damper"), 40.0, 1e-6)                # restarts at the last open-period position, no rate limit
    rig.put("tav_on", 0)                                 # TAV off: Vspt is the normal one again
    rig.run(3)
    approx(rig.get("vspt"), 300.0)


def test_external_loops_switch_and_mode_derivation():
    rig = Rig("rh", ("loops",))
    rig.mode("occ")
    _drive(rig, "d", 0)
    _settle(rig)
    approx(rig.get("loop_c"), 0.0)
    rig.put("ext_loops", 1)                              # take the zones-area loops
    rig.put("zone_loop_c", 60.0)
    rig.put("zone_loop_h", 0.0)
    rig.run(2)
    approx(rig.get("loop_c"), 60.0)
    approx(rig.get("state"), 3)
    approx(rig.get("s_clg"), 1)
    rig.put("zone_loop_c", 0.0)
    rig.put("zone_loop_h", 70.0)
    rig.run(2)
    approx(rig.get("state"), 1)
    # zone group mode enumeration 1..6 -> flags: Occupied gives endpoint minimum = Vmin*, others per table
    rig.put("ext_loops", 0)
    for m, ep_min in (("occ", 60.0), ("wu", 0.0), ("cd", 0.0), ("sb", 0.0), ("su", 0.0), ("un", 0.0)):
        rig.mode(m)
        _settle(rig, 3)
        approx(rig.get("ep_min"), ep_min)


def test_external_suppression_switch():
    rig = _req_rig("co")
    rig.put("ext_sup", 1)
    rig.put("zone_sup", 1)
    rig.put("tz", 28.0)
    rig.run(200)
    approx(rig.get("r_sat"), 0)                           # zones-area suppression flag active: (a)/(b) held off
    rig.put("zone_sup", 0)
    rig.run(3)
    approx(rig.get("r_sat"), 3)


def test_block_limits_and_validation():
    for box in ("co", "rh"):
        reg, progs = prog_vav.build(box)
        for k, p in progs.items():
            errs, warns = p.validate()
            assert not errs, (p.name, errs)
            nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
            assert nb < 500, (p.name, nb)                      # PT page limit 500 blocks per page
            per_page = {}
            for pg, b in p.blocks:
                if b["type"] not in ("Input", "Output"):
                    per_page[pg] = per_page.get(pg, 0) + 1
            assert max(per_page.values()) < 500
            assert max(int(pt["id"].split("-")[1]) for pt in p.points if pt["kind"] == "AV") <= 1999


def test_loops_disabled_while_ahu_fan_off_no_windup():
    """5.1.2: loops are enabled/disabled on the status of the system being controlled to prevent windup.
    With the AHU fan off, Vspt = Vmin* > 0 and Vact = 0 must NOT wind the damper (or coil) integral up."""
    for box in ("co", "rh"):
        rig = Rig(box, ("loops",), fast=False)
        rig.put("kp_d", 0.5)
        rig.put("ki_d", 20)                                  # strong integral so windup would show quickly
        rig.mode("occ")
        _drive(rig, "d", 0)                                  # deadband: Vspt = Vmin* = 60 L/s
        rig.put("vact", 0)
        rig.put("sf_run", 0)
        rig.sim.dt = 5.0
        rig.run(600)                                         # 10 min of fan off
        approx(rig.get("vspt"), 60.0)
        approx(rig.get("damper"), 0.0)                       # loop disabled: neutral = closed
        rig.put("sf_run", 1)                                 # fan starts: restart from neutral, no wound-up integral
        rig.sim.dt = 1.0
        rig.run(1)
        # E = 20 % of Vcool-max, Kp 0.5 -> P term 10 % -> PID 60 -> damper 20 %; wound-up integral would be 100 %
        assert rig.get("damper") < 30.0, rig.get("damper")
        if box == "rh":
            rig = Rig(box, ("loops",), fast=False)
            rig.put("ki_v", 30)
            rig.put("sat_sp", 13)
            rig.mode("occ")
            _drive(rig, "d", 0)
            rig.put("dat", 5)                                # below the 10 C Occupied DAT floor: coil wants to run
            rig.put("sf_run", 0)
            rig.sim.dt = 5.0
            rig.run(600)
            approx(rig.get("valve_en"), 0)
            approx(rig.get("valve"), 0.0)
            rig.put("sf_run", 1)
            rig.sim.dt = 1.0
            rig.run(1)
            approx(rig.get("valve_en"), 1)
            assert rig.get("valve") < 40.0, rig.get("valve")   # P term 5*5*2 = 50 PID -> ~50 %; windup would be 100 %


def test_dat_setpoint_when_ahu_sat_sp_above_max_dat():
    """5.6.5.3.a: DAT setpoint resets from the AHU SAT setpoint to Thtg + MaxT; it never exceeds the maximum."""
    rig = Rig("rh", ("loops",))
    rig.put("maxT", 5)
    rig.put("sat_sp", 35)                                    # above Thtg + MaxT = 26 (e.g. AHU warm-up)
    rig.mode("occ")
    for E in (0.0001, 0.5, 1.0, 2.0):
        _drive(rig, "h", E)
        rig.put("dat", 20)
        _settle(rig, 80)
        lh = rig.get("loop_h")
        approx(rig.get("dat_sp"), dat_setpoint("heating", "occ", lh, 35, 21, maxT=5), 1e-4)
        assert rig.get("dat_sp") <= 26.0 + 1e-9


def test_hw_requests_importance_multiplier():
    """5.1.14.2.c: requests x Importance-Multiplier, hot-water requests included."""
    rig = _req_rig("rh")
    rig.put("mult_hw", 2)
    rig.put("dat_sp", 35)
    rig.put("dat", 15)
    rig.run(310)
    approx(rig.get("r_hw_raw"), 3)
    approx(rig.get("r_hw"), 6)
    rig.put("mult_hw", 0)
    rig.run(2)
    approx(rig.get("r_hw"), 0)


def main():
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for n, f in tests:
        f()
        print("PASS", n)
    print(f"{len(tests)} tests passed")


if __name__ == "__main__":
    main()
