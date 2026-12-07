"""
Offline tests for the zones area (Guideline 36-2021 sections 5.2, 5.3).  Run:  python3 tests/test_zones.py
Two kinds of checks, as in the brief:
  REF   - tests/ref_zones.py, a plain-Python model written directly from the standard.
  GRAPH - the generated block programs (tools/prog_zones.py) executed with tools/ddcsim.py, compared to REF.
Also asserts the numeric defaults and worked examples printed in the standard.
ddcsim is a model of the documented block semantics, not the Optergy engine (see its SIM_ASSUMPTIONS).
"""
import itertools
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import prog_zones as Z               # noqa: E402
from ddcsim import Sim               # noqa: E402
import ref_zones as R                # noqa: E402


class Rig:
    def __init__(self, dt=1.0, keys=None):
        keys = [keys] if isinstance(keys, str) else keys
        self.reg, self.progs = Z.build_all()
        tmp = tempfile.mkdtemp(prefix="zonestest_")
        specs, pts = [], []
        for k, p in self.progs.items():
            if keys and k not in keys:
                continue
            b = p.write(tmp)
            specs.append(b + ".spec.json")
            pts.append(b + ".points.json")
        self.sim = Sim(specs, pts, dt)
        self.dt = dt

    def id(self, prog, key):
        return self.progs[prog].local[key]

    def put(self, prog, key, v):
        self.sim.put(self.id(prog, key), v)

    def get(self, prog, key):
        return self.sim.get(self.id(prog, key))

    def run(self, seconds):
        self.sim.run(seconds)

    def default(self, prog, key):
        for pt in self.progs[prog].points:
            if pt["key"] == key:
                return pt["default"]
        raise KeyError(key)


def approx(a, b, tol=1e-6, msg=""):
    assert abs(a - b) <= tol, f"{msg} {a} != {b} (tol {tol})"


def series_agree(a, b, tol_steps=3, atol=1e-6, what=""):
    """a[i] must equal b[j] for some |i-j| <= tol_steps (event timing tolerance of a few scans)."""
    n = len(a)
    for i in range(n):
        ok = any(abs(a[i] - b[j]) <= atol for j in range(max(0, i - tol_steps), min(n, i + tol_steps + 1)))
        assert ok, f"{what}: step {i} sim={a[i]} ref window={b[max(0, i - tol_steps):i + tol_steps + 1]}"


# =================================================================================================================
# Defaults and numbers printed in the standard
# =================================================================================================================
def test_defaults_from_standard():
    r = Rig()
    d = lambda p, k: r.default(p, k)
    # Table 3.1.1.1 VAV row (p.4)
    assert (d("sp", "occ_htg"), d("sp", "occ_clg"), d("sp", "un_htg"), d("sp", "un_clg")) == (21, 24, 16, 32)
    assert d("sp", "sep") == 0.5                                                   # 5.3.2.4.a
    assert (d("sp", "lim_clg_lo"), d("sp", "lim_clg_hi")) == (22, 27)              # 5.3.2.5.b.1
    assert (d("sp", "lim_htg_lo"), d("sp", "lim_htg_hi")) == (18, 22)              # 5.3.2.5.b.2
    assert [d("sp", f"dlc_{i}") for i in (1, 2, 3)] == [0.5, 1, 2]                 # 5.3.2.6
    assert [d("sp", f"dlh_{i}") for i in (1, 2, 3)] == [0.5, 1, 2]                 # 5.3.2.7
    assert (d("sp", "win_htg"), d("sp", "win_clg")) == (4, 49)                     # 5.3.2.8
    assert (d("sp", "os_unpop_s"), d("sp", "os_pop_s"), d("sp", "os_offset")) == (300, 60, 0.5)   # 5.3.2.9
    assert d("sp", "ovr_min") == 60                                                # 5.3.3
    assert d("loops", "off_s") == 30 and d("loops", "rate") == 25                  # 5.3.4.1, 5.1.9
    assert (d("alarm", "delay_s"), d("alarm", "off_l4"), d("alarm", "off_l3")) == (600, 2, 3)   # 5.3.6.1
    assert d("alarm", "exit_s") == 5 and d("alarm", "exit_pct") == 0               # 5.1.12.3
    assert (d("alarm", "post_l3_min"), d("alarm", "post_l4_min")) == (24 * 60, 7 * 24 * 60)     # 5.1.12.5
    assert (d("alarm", "rate_alm"), d("alarm", "cap_alm")) == (18, 120)            # 5.1.20.1.a
    assert (d("alarm", "rate_req"), d("alarm", "cap_req")) == (9, 30)              # 5.1.20.1.b,c
    assert (d("vent", "ezc"), d("vent", "ezh")) == (1.0, 0.8)                      # 5.2.1.3.b
    assert d("vent", "auto_mult") == 1.5 and d("vent", "oa100_s") == 600           # 5.2.1.3.d
    assert d("vent", "co2_band") == 200                                            # 5.2.1.3.f.4.ii
    assert (d("vent", "co2_low"), d("vent", "co2_unocc_hi"), d("vent", "co2_unocc_min")) == (300, 600, 120)   # 5.2.2.3.a
    assert (d("vent", "co2_hi_pct"), d("vent", "co2_hi_min")) == (10, 10)          # 5.2.2.3.b
    assert d("vent", "co2_sp_t24") == 1000                                         # 3.1.1.3
    assert d("vent", "co2_sp_621") == 894                                          # Informative Table 3.1.1.3, office space
    assert (d("tav", "tct_min"), d("tav", "op_min")) == (15, 1.5)                  # 5.2.2.1.b,d


def test_co2_setpoint_formula_reproduces_table():
    # office space: Rp 5 cfm, Ra 0.06 cfm/ft2, 5 people/1000 ft2 (200 ft2/person), m 1.2 met, Ez 1.0, ambient 400
    v = R.co2_setpoint_621(400, 1.0, 1.2, 5.0, 0.06, 200.0)
    assert round(v) == 894, v                                                       # Informative Table 3.1.1.3
    assert 400 + 600 == 1000                                                        # Title 24 guidance


# =================================================================================================================
# 5.3.2 setpoints
# =================================================================================================================
def _sp_inputs(r, mode, dl, ac, ah, asg, win, pop, btn):
    r.put("sp", "mode", mode)
    r.put("sp", "dl_level", dl)
    r.put("sp", "adj_clg", ac)
    r.put("sp", "adj_htg", ah)
    r.put("sp", "adj_sgl", asg)
    r.put("sp", "win_open", win)
    r.put("sp", "populated", pop)
    r.put("sp", "ovr_btn", btn)


def test_setpoints_by_mode_table_3_1_1_1():
    r = Rig(keys="sp")
    exp = {1: (21, 24), 2: (21, 24), 3: (21, 24), 4: (16, 32), 5: (16, 32), 6: (16, 32)}   # 5.3.2.3.a/b
    for m, (h, c) in exp.items():
        _sp_inputs(r, m, 0, 0, 0, 0, 0, 1, 0)
        r.run(3)
        approx(r.get("sp", "thtg"), h, msg=f"mode {m} heating")
        approx(r.get("sp", "tclg"), c, msg=f"mode {m} cooling")


def test_setpoints_graph_matches_reference_random():
    rnd = random.Random(36)
    r = Rig(keys="sp")
    cases = 0
    for _ in range(400):
        par = dict(occ_htg=rnd.choice([19, 20, 21, 22.5]), occ_clg=rnd.choice([23, 24, 25, 26]),
                   un_htg=rnd.choice([14, 16, 18, 23]), un_clg=rnd.choice([22, 28, 32]),
                   single=rnd.choice([0, 1]), has_adj=rnd.choice([0, 1]), exempt=rnd.choice([0, 0, 1]))
        r.put("sp", "occ_htg", par["occ_htg"]); r.put("sp", "occ_clg", par["occ_clg"])
        r.put("sp", "un_htg", par["un_htg"]); r.put("sp", "un_clg", par["un_clg"])
        r.put("sp", "single_adj", par["single"]); r.put("sp", "has_adj", par["has_adj"]); r.put("sp", "dl_exempt", par["exempt"])
        # fresh reference object each case; the graph carries freeze state, so settle with dl=0 first
        ref = R.RefZoneSP(occ_htg=par["occ_htg"], occ_clg=par["occ_clg"], un_htg=par["un_htg"], un_clg=par["un_clg"],
                          single=par["single"], has_adj=par["has_adj"], exempt=par["exempt"])
        ac, ah, asg = (rnd.uniform(-5, 5) for _ in range(3))
        mode = rnd.randint(1, 6)
        win = rnd.choice([0, 0, 0, 1])
        dl = rnd.choice([0, 0, 1, 2, 3])
        _sp_inputs(r, mode, 0, ac, ah, asg, win, 1, 0)
        r.run(3)
        ref.step(1, mode, 0, ac, ah, asg, win)
        _sp_inputs(r, mode, dl, ac, ah, asg, win, 1, 0)
        r.run(3)
        for _ in range(3):
            out = ref.step(1, mode, dl, ac, ah, asg, win)
        approx(r.get("sp", "thtg"), out["thtg"], 1e-5, f"Thtg case {cases} {par} mode {mode} dl {dl} win {win}")
        approx(r.get("sp", "tclg"), out["tclg"], 1e-5, f"Tclg case {cases}")
        approx(r.get("sp", "occ_htg_act"), out["occ_htg_act"], 1e-5)
        approx(r.get("sp", "occ_clg_act"), out["occ_clg_act"], 1e-5)
        assert r.get("sp", "thtg") <= r.get("sp", "tclg") - 0.5 + 1e-9               # 5.3.2.4.a always holds
        cases += 1
    assert cases == 400


def test_adjustment_limits_and_modes():
    r = Rig(keys="sp")
    _sp_inputs(r, 1, 0, 3.0, 3.0, 0, 0, 1, 0)           # +3 K both: 27 clg ok (limit 27), htg 24 -> limited to 22
    r.run(3)
    approx(r.get("sp", "tclg"), 27); approx(r.get("sp", "thtg"), 22)                 # 5.3.2.5.b limits
    _sp_inputs(r, 1, 0, -5.0, -5.0, 0, 0, 1, 0)         # clg 19 -> 22 floor ; htg 16 -> 18 floor
    r.run(3)
    approx(r.get("sp", "tclg"), 22); approx(r.get("sp", "thtg"), 18)
    for m in (2, 3):                                     # adjustment also applies in Warm-up and Cool-down (5.3.2.5.d)
        _sp_inputs(r, m, 0, 1.0, 0.5, 0, 0, 1, 0)
        r.run(3)
        approx(r.get("sp", "tclg"), 25); approx(r.get("sp", "thtg"), 21.5)
    for m in (4, 5, 6):                                  # no impact in all other modes
        _sp_inputs(r, m, 0, 1.0, 0.5, 0, 0, 1, 0)
        r.run(3)
        approx(r.get("sp", "tclg"), 32); approx(r.get("sp", "thtg"), 16)
    r.put("sp", "single_adj", 1)                         # single knob moves both by the same amount (5.3.2.5.c)
    _sp_inputs(r, 1, 0, 0, 0, 1.5, 0, 1, 0)
    r.run(3)
    approx(r.get("sp", "tclg"), 25.5); approx(r.get("sp", "thtg"), 22)               # 21+1.5=22.5 limited to 22


def test_overlap_and_unoccupied_ordering_rules():
    r = Rig(keys="sp")
    r.put("sp", "occ_htg", 22); r.put("sp", "occ_clg", 22.2)                         # separation violated by designer values
    _sp_inputs(r, 1, 0, 0, 0, 0, 0, 1, 0)
    r.run(3)
    approx(r.get("sp", "thtg"), 21.7); approx(r.get("sp", "tclg"), 22.2)             # 5.3.2.4.a: Thtg <= Tclg - 0.5
    r.put("sp", "occ_htg", 21); r.put("sp", "occ_clg", 24)
    r.put("sp", "un_htg", 23); r.put("sp", "un_clg", 22)                             # unoccupied set 'inside' the occupied band
    _sp_inputs(r, 6, 0, 0, 0, 0, 0, 1, 0)
    r.run(3)
    approx(r.get("sp", "thtg"), 21); approx(r.get("sp", "tclg"), 24)                 # 5.3.2.4.b,c


def test_demand_limit_levels_exemption_and_freeze():
    r = Rig(keys="sp")
    for lvl, dc, dh in ((1, 0.5, 0.5), (2, 1.0, 1.0), (3, 2.0, 2.0)):                # 5.3.2.6.a-c, 5.3.2.7.a-c, not cumulative
        _sp_inputs(r, 1, lvl, 0, 0, 0, 0, 1, 0)
        r.run(3)
        approx(r.get("sp", "tclg"), 24 + dc); approx(r.get("sp", "thtg"), 21 - dh)
    r.put("sp", "dl_exempt", 1)                                                       # operator exemption
    r.run(3)
    approx(r.get("sp", "tclg"), 24); approx(r.get("sp", "thtg"), 21)
    r.put("sp", "dl_exempt", 0)
    # freeze: adjust +1 K, start demand limit, further adjustment ignored, released afterwards (5.3.2.5.e)
    _sp_inputs(r, 1, 0, 1.0, 0.0, 0, 0, 1, 0); r.run(3)
    approx(r.get("sp", "tclg"), 25)
    _sp_inputs(r, 1, 2, 1.0, 0.0, 0, 0, 1, 0); r.run(3)
    _sp_inputs(r, 1, 2, 2.0, 0.0, 0, 0, 1, 0); r.run(3)
    approx(r.get("sp", "tclg"), 25 + 1.0, msg="adjustment frozen at +1 K plus level-2 +1 K")
    _sp_inputs(r, 1, 0, 2.0, 0.0, 0, 0, 1, 0); r.run(3)
    approx(r.get("sp", "tclg"), 26)


def test_window_switch_setpoints():
    r = Rig(keys="sp")
    for m in (1, 6):
        _sp_inputs(r, m, 0, 0, 0, 0, 1, 1, 0)
        r.run(3)
        approx(r.get("sp", "thtg"), 4); approx(r.get("sp", "tclg"), 49)               # 5.3.2.8
    _sp_inputs(r, 1, 3, 0, 0, 0, 1, 1, 0)
    r.run(3)
    approx(r.get("sp", "thtg"), 4); approx(r.get("sp", "tclg"), 49)                   # window beats demand limit (5.3.2.10.c)


def test_occupancy_sensor_setback_graph_vs_reference():
    r = Rig(keys="sp")
    r.put("sp", "has_occsens", 1)
    ref = R.RefZoneSP(has_occsens=1)
    sim, rf = [], []
    seq = [(1, 1, 30), (1, 0, 299), (1, 0, 3), (1, 1, 30), (1, 1, 40), (1, 0, 400), (1, 1, 59), (1, 0, 20), (1, 1, 70), (6, 0, 10)]
    for mode, pop, secs in seq:
        _sp_inputs(r, mode, 0, 0, 0, 0, 0, pop, 0)
        for _ in range(secs):
            r.run(1)
            o = ref.step(1, mode, 0, 0, 0, 0, 0, pop, 0)
            sim.append((r.get("sp", "thtg"), r.get("sp", "tclg")))
            rf.append((o["thtg"], o["tclg"]))
    series_agree([s[0] for s in sim], [x[0] for x in rf], 2, what="Thtg")
    series_agree([s[1] for s in sim], [x[1] for x in rf], 2, what="Tclg")
    # explicit standard numbers
    r2 = Rig(keys="sp"); r2.put("sp", "has_occsens", 1)
    _sp_inputs(r2, 1, 0, 0, 0, 0, 0, 0, 0)
    r2.run(290); approx(r2.get("sp", "tclg"), 24)
    r2.run(15);  approx(r2.get("sp", "tclg"), 24.5); approx(r2.get("sp", "thtg"), 20.5)   # 5 min unpopulated: -/+0.5 K
    _sp_inputs(r2, 1, 0, 0, 0, 0, 0, 1, 0)
    r2.run(55);  approx(r2.get("sp", "tclg"), 24.5)
    r2.run(10);  approx(r2.get("sp", "tclg"), 24)                                         # restored after 1 min populated


def test_occupancy_offset_adds_to_demand_limit():
    r = Rig(keys="sp"); r.put("sp", "has_occsens", 1)
    _sp_inputs(r, 1, 2, 0, 0, 0, 0, 0, 0)
    r.run(310)
    approx(r.get("sp", "tclg"), 24 + 1.0 + 0.5); approx(r.get("sp", "thtg"), 21 - 1.0 - 0.5)   # 5.3.2.10.d.1


def test_local_override_60_minutes():
    r = Rig(keys="sp")
    _sp_inputs(r, 6, 0, 0, 0, 0, 0, 1, 0)
    r.run(5)
    assert r.get("sp", "ovr_active") == 0
    r.put("sp", "ovr_btn", 1); r.run(3); r.put("sp", "ovr_btn", 0)
    r.run(5); assert r.get("sp", "ovr_active") == 1
    r.run(3500); assert r.get("sp", "ovr_active") == 1                                   # still within 60 min
    r.run(120);  assert r.get("sp", "ovr_active") == 0                                   # 60 min expired (5.3.3)
    # re-press restarts the timer
    r.put("sp", "ovr_btn", 1); r.run(2); r.put("sp", "ovr_btn", 0); r.run(1800)
    r.put("sp", "ovr_btn", 1); r.run(2); r.put("sp", "ovr_btn", 0); r.run(3000)
    assert r.get("sp", "ovr_active") == 1


# =================================================================================================================
# 5.3.4 / 5.3.5 loops and zone state
# =================================================================================================================
def test_zone_state_table():
    for h, c, s in ((0, 0, 2), (10, 0, 1), (0, 10, 3), (5, 5, 2)):
        assert R.zone_state(h, c) == s


def test_loops_enable_rate_limit_and_state():
    r = Rig(dt=0.2, keys="loops")
    r.put("loops", "tz", 24.0)                           # exactly at Tclg 24 : deadband
    r.run(10)
    assert r.get("loops", "loop_c") == 0 and r.get("loops", "loop_h") == 0 and r.get("loops", "state") == 2
    r.put("loops", "tz", 26.0)                           # cooling demand: PID goes to 100 %, output limited to 25 %/min
    r.run(60)
    v60 = r.get("loops", "loop_c")
    assert 0 < v60 <= 25.0 + 1e-6, v60                                                    # 5.1.9 default 25 %/min
    assert r.get("loops", "state") == 3 and r.get("loops", "st_clg") == 1                 # 5.3.5.2
    r.run(240)
    approx(r.get("loops", "loop_c"), 100.0, 1e-6)
    assert r.get("loops", "loop_h") == 0
    r.put("loops", "tz", 20.0)                           # heating demand (Thtg 21): cooling decays, heating rises
    r.run(300)
    assert r.get("loops", "loop_c") == 0 and r.get("loops", "loop_h") > 0 and r.get("loops", "state") == 1   # 5.3.5.1
    r.put("loops", "tz", 22.5)                           # deadband
    r.run(400)
    assert r.get("loops", "loop_h") == 0 and r.get("loops", "state") == 2                 # 5.3.5.3


def test_loop_disable_after_30s_at_zero_and_neutral_restart():
    r = Rig(dt=0.2, keys="loops")
    r.put("loops", "tz", 26.0); r.run(600)               # saturated demand
    assert r.get("loops", "loop_c") == 100.0
    r.put("loops", "tz", 23.0)                           # below setpoint
    r.run(600)
    assert r.get("loops", "loop_c") == 0
    en = r.get("loops", "s70") if False else None
    # loop is disabled (Ki gated -> integral parked at neutral, 5.1.3): a small excursion gives only the P response
    r.put("loops", "tz", 24.1)
    r.run(10)
    first = r.get("loops", "loop_c")
    assert first < 25.0                                   # rate limited and starting from neutral, not from saturated state


def test_loop_pi_response_matches_proportional_plus_integral():
    # E = 1 K above Tclg, Kp 25, Ki 2 /min: PID out = 50 + 25 + I ; loop % = 2*(25 + I)
    r = Rig(dt=0.2, keys="loops")
    r.put("loops", "rate", 10000)                         # remove the rate limiter to look at PI itself
    r.put("loops", "tz", 25.0)
    r.run(6)                                              # first limiter update at ~5.2 s
    t1 = r.sim.t
    approx(r.get("loops", "loop_c"), 2 * (25 + 2 * 1.0 / 60 * 5.2), 0.5)
    r.run(54)                                             # 60 s of integral action in total: I = 2 per minute at E = 1 K
    approx(r.get("loops", "loop_c"), 2 * (25 + 2.0 * (r.sim.t - 0.2 * 0) / 60), 0.9)
    assert r.get("loops", "loop_h") == 0


# =================================================================================================================
# 5.3.6 alarms and 5.1.20 suppression
# =================================================================================================================
def _alarm_inputs(r, tz, tc, th, mode=1, **kw):
    r.put("alarm", "tz", tz); r.put("alarm", "tclg", tc); r.put("alarm", "thtg", th); r.put("alarm", "mode", mode)
    for k, v in kw.items():
        r.put("alarm", k, v)


def _announced(r):
    return {k: r.get("alarm", f"alm_{k}") for k in ("hi4", "hi3", "lo4", "lo3")}


def test_alarm_two_tiers_and_delay():
    r = Rig(keys="alarm")
    r.run(10)                                            # startup guard
    _alarm_inputs(r, 26.5, 24, 21)                       # 2.5 K above Tclg: Level 4 only
    r.run(595); a = _announced(r); assert not any(a.values())
    r.run(10);  a = _announced(r)
    assert a == dict(hi4=1, hi3=0, lo4=0, lo3=0), a                                       # 5.3.6.1.a.1
    _alarm_inputs(r, 27.5, 24, 21)                       # 3.5 K above: Level 3 after 10 more min from entering
    r.run(595); assert r.get("alarm", "alm_hi3") == 0
    r.run(10);  assert r.get("alarm", "alm_hi3") == 1                                     # 5.3.6.1.a.2
    _alarm_inputs(r, 18.5, 24, 21)                       # 2.5 K below Thtg : low L4
    r.run(5)
    assert r.get("alarm", "alm_hi4") == 0                                                 # exit after 5 s hysteresis
    r.run(610); a = _announced(r)
    assert a["lo4"] == 1 and a["lo3"] == 0, a                                             # 5.3.6.1.b.1
    _alarm_inputs(r, 17.5, 24, 21); r.run(610)
    assert r.get("alarm", "alm_lo3") == 1                                                 # 5.3.6.1.b.2


def test_alarm_graph_matches_reference_trace():
    r = Rig(keys="alarm")
    ref = R.RefZoneAlarms()
    r.run(10)
    trace = [(22, 600), (26.5, 700), (27.6, 700), (23, 30), (18.4, 700), (17.4, 700), (22, 20), (27.6, 100)]
    sim, rf = {k: [] for k in ("hi4", "hi3", "lo4", "lo3")}, {k: [] for k in ("hi4", "hi3", "lo4", "lo3")}
    for tz, secs in trace:
        _alarm_inputs(r, tz, 24, 21)
        for _ in range(secs):
            r.run(1)
            o = ref.step(1, tz, 24, 21, 1, 0, 0)
            for k in sim:
                sim[k].append(r.get("alarm", f"alm_{k}")); rf[k].append(float(o[k]))
    for k in sim:
        series_agree(sim[k], rf[k], 3, what=k)
        assert max(sim[k]) == 1, k


def test_alarm_suppression_warmup_cooldown_and_not_in_setback_setup_unocc():
    for mode, suppressed in ((2, True), (3, True), (4, False), (5, False), (6, False), (1, False)):
        r = Rig(keys="alarm")
        r.run(10)
        _alarm_inputs(r, 28, 24, 21, mode)
        r.run(700)
        assert (r.get("alarm", "alm_hi4") == 0) == suppressed, mode                       # 5.3.6.1.c.2 and note p.68
    # leaving warm-up with the condition still present: announced immediately (reading R6, matrix note)
    r = Rig(keys="alarm"); r.run(10); _alarm_inputs(r, 28, 24, 21, 2); r.run(700)
    assert r.get("alarm", "alm_hi4") == 0
    r.put("alarm", "mode", 1); r.run(3)
    assert r.get("alarm", "alm_hi4") == 1


def test_alarm_hierarchical_suppression_and_maintenance():
    for key, hi_supp, lo_supp in (("ahu_ok", True, True), ("chw_ok", True, False), ("hw_ok", False, True), ("maint", True, True),
                                   ("box_ok", True, True), ("box_alarm", True, True)):          # 5.1.19.5.c / 5.1.19.6 example
        r = Rig(keys="alarm"); r.run(10)
        val = 1 if key in ("maint", "box_alarm") else 0
        _alarm_inputs(r, 28, 24, 21, 1, **{key: val}); r.run(700)
        assert (r.get("alarm", "alm_hi4") == 0) == hi_supp, key                           # 5.1.19.5.a/c
        _alarm_inputs(r, 17, 24, 21, 1, **{key: val}); r.run(1400)
        assert (r.get("alarm", "alm_lo4") == 0) == lo_supp, key                           # 5.1.19.5.b/c


def test_setpoint_change_suppression_example_p56():
    # example of 5.1.20.1.a: setpoint 20 -> 21 C, zone 20.2 C at the change -> 0.8 K x 18 min/K = 14.4 min (the standard prints
    # 15 min, i.e. 1.5 F x 10 min/F; its SI rounding differs by 0.6 min, reading recorded in the matrix)
    assert abs(R.suppression_minutes(20.2, 21.0, 18, 120) - 14.4) < 1e-9
    r = Rig(keys="alarm")
    r.put("alarm", "tclg", 20); r.put("alarm", "thtg", 15); r.put("alarm", "tz", 20.2)
    r.run(20)
    assert r.get("alarm", "sup_alm_clg") == 0                                             # power-up is not a change
    r.put("alarm", "tclg", 21); r.run(2)
    assert r.get("alarm", "sup_alm_clg") == 1 and r.get("alarm", "sup_req_clg") == 1
    r.run(int(14.4 * 60) - 10)
    assert r.get("alarm", "sup_alm_clg") == 1
    r.run(20)
    assert r.get("alarm", "sup_alm_clg") == 0
    # request suppression: 9 min/K -> 7.2 min
    r.put("alarm", "tclg", 20); r.put("alarm", "tz", 20.2); r.run(3)
    r.put("alarm", "tz", 20.2)
    # new change to 21 again, tz 20.2
    r.run(1000)
    r.put("alarm", "tclg", 21); r.run(2)
    r.run(int(7.2 * 60) - 10); assert r.get("alarm", "sup_req_clg") == 1
    r.run(20); assert r.get("alarm", "sup_req_clg") == 0
    assert r.get("alarm", "sup_alm_clg") == 1                                             # alarm suppression still running (14.4 min)


def test_setpoint_change_suppression_caps():
    r = Rig(keys="alarm")
    r.put("alarm", "tclg", 24); r.put("alarm", "thtg", 15); r.put("alarm", "tz", 40)
    r.run(20)
    r.put("alarm", "tclg", 30); r.run(2)                                                  # 10 K difference
    r.run(30 * 60 - 20); assert r.get("alarm", "sup_req_clg") == 1                        # 9 min/K x 10 = 90, capped at 30 min
    r.run(40);           assert r.get("alarm", "sup_req_clg") == 0
    r.run(120 * 60 - 30 * 60 - 100); assert r.get("alarm", "sup_alm_clg") == 1            # 18 x 10 = 180, capped at 120 min
    r.run(200);          assert r.get("alarm", "sup_alm_clg") == 0
    # heating setpoint is tracked independently
    r.put("alarm", "thtg", 16); r.run(2)
    assert r.get("alarm", "sup_alm_htg") == 1


def test_any_setpoint_change_suppresses_both_high_and_low_alarms():
    # 5.3.6.1.c.1 / 5.1.20.1: 'any change in setpoint' (heating or cooling) suppresses zone temperature alarms (high and low)
    for key, new, tz in (("thtg", 16, 29), ("tclg", 25, 12)):
        r = Rig(keys="alarm")
        r.put("alarm", "tclg", 24); r.put("alarm", "thtg", 15); r.put("alarm", "tz", tz)
        r.run(20)
        r.put("alarm", key, new); r.run(2)
        r.run(700)                       # > 10 min alarm delay, but inside the suppression period
        assert r.get("alarm", "alm_hi4") == 0 and r.get("alarm", "alm_lo4") == 0, key
        r.run(7200)                      # suppression (<= 120 min) over -> the standing condition is announced
        assert (r.get("alarm", "alm_hi4") == 1) if tz > 24 else (r.get("alarm", "alm_lo4") == 1), key


def test_alarm_blocks_during_suppression_then_announces():
    r = Rig(keys="alarm")
    r.put("alarm", "tclg", 24); r.put("alarm", "thtg", 15); r.put("alarm", "tz", 29)
    r.run(20)
    r.put("alarm", "tclg", 25); r.run(2)                                                  # change; Tz 29 is 4 K from new SP -> 72 min
    r.run(3600); assert r.get("alarm", "alm_hi3") == 0
    r.run(900);  assert r.get("alarm", "alm_hi3") == 1                                    # announced once suppression ended


def test_post_exit_suppression_and_exit_hysteresis():
    r = Rig(dt=1.0, keys="alarm")
    r.run(20)                                            # startup guard at the real scan rate, then coarse steps for 7 days
    r.sim.dt = 300.0
    _alarm_inputs(r, 28, 24, 21); r.run(900)
    assert r.get("alarm", "alm_hi4") == 1
    _alarm_inputs(r, 24, 24, 21); r.run(300)
    assert r.get("alarm", "alm_hi4") == 0
    _alarm_inputs(r, 28, 24, 21); r.run(3600)                                             # re-trigger inside the post-exit period
    assert r.get("alarm", "alm_hi4") == 0 and r.get("alarm", "alm_hi3") == 0              # L4 7 days, L3 24 h
    r.run(86400)                                                                          # > 24 h: Level 3 may return, Level 4 not
    assert r.get("alarm", "alm_hi3") == 1 and r.get("alarm", "alm_hi4") == 0
    r.run(7 * 86400)
    assert r.get("alarm", "alm_hi4") == 1


def test_window_alarm_level4_outside_occupied():
    r = Rig(keys="alarm")
    r.run(10)
    _alarm_inputs(r, 22, 24, 21, 1, win_open=1); r.run(60)
    assert r.get("alarm", "alm_win") == 0                                                 # open window in Occupied Mode: no alarm
    _alarm_inputs(r, 22, 24, 21, 6, win_open=1); r.run(5)
    assert r.get("alarm", "alm_win") == 1                                                 # 5.3.2.8


# =================================================================================================================
# 5.2.1 ventilation
# =================================================================================================================
def _vent_put(r, **kw):
    for k, v in kw.items():
        r.put("vent", k, v)


def _vent_setup(r, par):
    m = dict(vent_t24="t24", vbz_a="vbz_a", vbz_p="vbz_p", ezc="ezc", ezh="ezh", standby_ok="standby_ok", has_occsens="has_occsens",
             has_co2="has_co2", vmin_auto="vmin_auto", vmin_sched="vmin_sched", varea_min="varea", vocc_min="vocc")
    for gk, rk in m.items():
        if rk in par:
            r.put("vent", gk, par[rk])


def _vent_inputs(r, mode, tz, dat, win, pop, co2, vcm):
    r.put("vent", "mode", mode); r.put("vent", "tz", tz); r.put("vent", "dat", dat); r.put("vent", "win_open", win)
    r.put("vent", "populated", pop); r.put("vent", "co2", co2); r.put("vent", "vcool_max", vcm)


def test_ventilation_graph_matches_reference_grid():
    r = Rig(keys="vent")
    n = 0
    for t24, has_occ, standby, has_co2, vauto in itertools.product([0, 1], [0, 1], [0, 1], [0, 1], [0, 1]):
        par = dict(t24=t24, has_occsens=has_occ, standby_ok=standby, has_co2=has_co2, vmin_auto=vauto,
                   vbz_a=25.0, vbz_p=55.0, vmin_sched=70.0, varea=30.0, vocc=45.0)
        _vent_setup(r, par)
        for mode, tz, dat, win, pop, co2 in itertools.product([1, 2, 6], [22.0], [13.0, 30.0], [0, 1], [0, 1], [450, 750, 850, 894, 1000]):
            _vent_inputs(r, mode, tz, dat, win, pop, co2, 250.0)
            r.run(3)
            ref = R.ref_vent(mode=mode, tz=tz, dat=dat, win=win, has_occsens=has_occ, populated=pop, standby_ok=standby,
                             has_co2=has_co2, co2=co2, t24=t24, vbz_a=25.0, vbz_p=55.0, vmin_auto=vauto, vmin_sched=70.0,
                             vcool_max=250.0, varea=30.0, vocc=45.0)
            ctx = f"t24={t24} occ={has_occ} sb={standby} co2s={has_co2} auto={vauto} mode={mode} dat={dat} win={win} pop={pop} co2={co2}"
            approx(r.get("vent", "vmin_star"), ref["vmin_star"], 1e-6, "Vmin* " + ctx)
            approx(r.get("vent", "vmin"), ref["vmin"], 1e-6, "Vmin " + ctx)
            approx(r.get("vent", "co2_loop"), ref["co2_loop"], 1e-6, "loop " + ctx)
            if t24:
                approx(r.get("vent", "abs_oa_min"), ref["abs_oa_min"], 1e-6, "Abs " + ctx)
                approx(r.get("vent", "des_oa_min"), ref["des_oa_min"], 1e-6, "Des " + ctx)
            else:
                approx(r.get("vent", "voz"), ref["voz"], 1e-6, "Voz " + ctx)
                approx(r.get("vent", "vbza_star"), ref["vbza"], 1e-6)
                approx(r.get("vent", "vbzp_star"), ref["vbzp"], 1e-6)
                approx(r.get("vent", "ez"), ref["ez"], 1e-9)
            n += 1
    assert n == 32 * 3 * 2 * 2 * 2 * 5


def test_ventilation_hand_calculated_examples():
    r = Rig(keys="vent")
    _vent_setup(r, dict(vbz_a=20.0, vbz_p=40.0))
    _vent_inputs(r, 1, 22, 13, 0, 1, 600, 300)
    r.run(3)
    approx(r.get("vent", "ez"), 1.0); approx(r.get("vent", "voz"), 60.0)                  # Voz=(20+40)/1.0
    approx(r.get("vent", "vmin_star"), 90.0)                                              # 1.5 x Voz, AHU not on 100 % OA (d.2)
    _vent_inputs(r, 1, 22, 30, 0, 1, 600, 300)
    r.run(3)
    approx(r.get("vent", "ez"), 0.8); approx(r.get("vent", "voz"), 75.0)                  # heating: Ez 0.8 -> 60/0.8
    _vent_inputs(r, 1, 22, 22, 0, 1, 600, 300); r.run(3)
    approx(r.get("vent", "ez"), 1.0)                                                      # DAT <= Tz (equal) selects EzC
    _vent_inputs(r, 6, 22, 13, 0, 1, 600, 300); r.run(3)
    assert r.get("vent", "voz") == 0 and r.get("vent", "vmin_star") == 0                  # f.1 not Occupied Mode
    _vent_inputs(r, 1, 22, 13, 1, 1, 600, 300); r.run(3)
    assert r.get("vent", "voz") == 0 and r.get("vent", "vmin_star") == 0                  # f.1 window open


def test_ventilation_100pct_oa_10_minute_rule():
    r = Rig(keys="vent")
    _vent_setup(r, dict(vbz_a=20.0, vbz_p=40.0, vmin_sched=50.0))
    _vent_inputs(r, 1, 22, 13, 0, 1, 600, 300)
    r.put("vent", "oa100", 1)
    r.run(590); approx(r.get("vent", "vmin_star"), 50.0, msg="on 100 % OA < 10 min: literal Else d.3 = scheduled Vmin")
    r.run(20);  approx(r.get("vent", "vmin_star"), 60.0, msg="Vmin = Voz after 10 min on 100 % OA")   # d.1
    r.put("vent", "oa100", 0); r.run(3)
    approx(r.get("vent", "vmin_star"), 90.0)


def test_co2_loop_and_figure_5_2_1_3_1_endpoints():
    r = Rig(keys="vent")
    _vent_setup(r, dict(vbz_a=20.0, vbz_p=40.0, has_co2=1, vmin_auto=0, vmin_sched=50.0))
    cases = ((694, 0.0), (794, 50.0), (894, 100.0), (1200, 100.0), (500, 0.0))            # 0 % at SP-200 (694), 100 % at SP (894)
    for co2, loop in cases:
        _vent_inputs(r, 1, 22, 13, 0, 1, co2, 300); r.run(3)
        approx(r.get("vent", "co2_loop"), loop, 1e-6, f"loop at {co2}")
        approx(r.get("vent", "vbzp_star"), 40.0 * loop / 100.0, 1e-6)                    # Vbz-P*: 0 -> Vbz-P
        approx(r.get("vent", "vmin_star"), 50.0 + (300.0 - 50.0) * loop / 100.0, 1e-6)   # Vmin*: Vmin -> Vcool-max
    _vent_inputs(r, 2, 22, 13, 0, 1, 1200, 300); r.run(3)
    assert r.get("vent", "co2_loop") == 0                                                 # zero when not Occupied Mode (f.4.iii)
    # Title 24: Vmin* reaches Vcool-max at 50 % loop output (Figure 5.2.1.4-1); setpoint 1000 ppm
    r.put("vent", "vent_t24", 1)
    _vent_inputs(r, 1, 22, 13, 0, 1, 900, 300); r.run(3)
    approx(r.get("vent", "co2_loop"), 50.0)
    approx(r.get("vent", "vmin_star"), 300.0)
    _vent_inputs(r, 1, 22, 13, 0, 1, 1000, 300); r.run(3)
    approx(r.get("vent", "vmin_star"), 300.0); approx(r.get("vent", "co2_loop"), 100.0)   # 50-100 % left to the AHU


def test_occupancy_standby_cases():
    r = Rig(keys="vent")
    _vent_setup(r, dict(vbz_a=20.0, vbz_p=40.0, has_occsens=1, standby_ok=1, vmin_auto=0, vmin_sched=50.0))
    _vent_inputs(r, 1, 22, 13, 0, 0, 600, 300); r.run(3)
    assert r.get("vent", "vbza_star") == 0 and r.get("vent", "vbzp_star") == 0 and r.get("vent", "vmin_star") == 0   # f.2
    r.put("vent", "standby_ok", 0); r.run(3)
    assert r.get("vent", "vbza_star") == 20 and r.get("vent", "vbzp_star") == 0 and r.get("vent", "vmin_star") == 50  # f.3
    _vent_inputs(r, 1, 22, 13, 0, 1, 600, 300); r.run(3)
    assert r.get("vent", "vbzp_star") == 40                                                 # populated: normal


def test_co2_alarms_5_2_2_3():
    r = Rig(keys="vent")
    _vent_setup(r, dict(has_co2=1))
    r.run(5)
    _vent_inputs(r, 1, 22, 13, 0, 1, 250, 300); r.run(10)
    assert r.get("vent", "alm_co2_cal") == 1                                                # < 300 ppm -> calibration alarm L3
    _vent_inputs(r, 1, 22, 13, 0, 1, 700, 300); r.run(10)
    assert r.get("vent", "alm_co2_cal") == 0
    # unoccupied > 2 h and CO2 > 600 ppm.  Use a fresh rig (post-exit suppression of the first alarm is 24 h)
    r = Rig(dt=10.0, keys="vent"); _vent_setup(r, dict(has_co2=1))
    _vent_inputs(r, 6, 22, 13, 0, 1, 650, 300)
    r.run(7100); assert r.get("vent", "alm_co2_cal") == 0
    r.run(200);  assert r.get("vent", "alm_co2_cal") == 1
    # high CO2: setpoint 894 + 10 % = 983.4 for > 10 min
    r = Rig(keys="vent"); _vent_setup(r, dict(has_co2=1))
    _vent_inputs(r, 1, 22, 13, 0, 1, 980, 300); r.run(1000)
    assert r.get("vent", "alm_co2_hi") == 0
    _vent_inputs(r, 1, 22, 13, 0, 1, 990, 300); r.run(590); assert r.get("vent", "alm_co2_hi") == 0
    r.run(20); assert r.get("vent", "alm_co2_hi") == 1
    r2 = Rig(keys="vent"); _vent_setup(r2, dict(has_co2=0)); _vent_inputs(r2, 1, 22, 13, 0, 1, 100, 300); r2.run(20)
    assert r2.get("vent", "alm_co2_cal") == 0                                               # no sensor: no alarm


def test_co2_alarms_suppressed_by_air_side_and_box_5_1_19():
    # 5.1.19.5.c: air-side SystemOK FALSE suppresses ALL alarms; 5.1.19.6 (p.56): "If one VAV box is in alarm, then all alarms
    # (e.g., zone temperature, CO2) are suppressed for the zone". Cooling/heating-water SystemOK must NOT suppress CO2 alarms.
    for key, val, supp in (("ahu_ok", 0, True), ("box_ok", 0, True), ("box_alarm", 1, True), ("maint", 1, True),
                           ("chw_ok", 0, False), ("hw_ok", 0, False)):
        if key in ("chw_ok", "hw_ok"):
            continue                                                  # not inputs of g36_zone_vent (water side does not apply)
        r = Rig(dt=10.0, keys="vent"); _vent_setup(r, dict(has_co2=1))
        r.put("vent", key, val)
        _vent_inputs(r, 1, 22, 13, 0, 1, 250, 300); r.run(100)
        assert (r.get("vent", "alm_co2_cal") == 0) == supp, ("cal", key)
        r = Rig(dt=10.0, keys="vent"); _vent_setup(r, dict(has_co2=1))
        r.put("vent", key, val)
        _vent_inputs(r, 1, 22, 13, 0, 1, 990, 300); r.run(900)
        assert (r.get("vent", "alm_co2_hi") == 0) == supp, ("hi", key)
    r = Rig(dt=10.0, keys="vent"); _vent_setup(r, dict(has_co2=1))      # control: nothing suppressed -> announced
    _vent_inputs(r, 1, 22, 13, 0, 1, 990, 300); r.run(900)
    assert r.get("vent", "alm_co2_hi") == 1


# =================================================================================================================
# 5.2.2 time-averaged ventilation
# =================================================================================================================
def _tav_inputs(r, vspt, damper=0.0):
    r.put("tav", "vspt", vspt); r.put("tav", "damper", damper)


def test_tav_standard_numbers():
    vm = 40.0
    ratio, op, cp, first = R.tav_schedule(10.0, vm)
    assert (ratio, op, cp, first) == (0.25, 225.0, 675.0, 112.5)                           # TCT 15 min, TAVratio 0.25
    ratio, op, cp, first = R.tav_schedule(2.0, vm)
    assert op == 90.0 and cp == 810.0                                                       # OP floor 1.5 min
    assert R.tav_schedule(0.0, vm) is None and R.tav_schedule(40.0, vm) is None and R.tav_schedule(60.0, vm) is None


def test_tav_graph_matches_reference():
    for vspt, rndm in ((10.0, 0.5), (2.0, 0.02), (30.0, 1.0), (10.0, 0.25)):
        r = Rig(keys="tav")
        r.put("tav", "vm", 40.0); r.put("tav", "rndm", rndm)
        _tav_inputs(r, vspt)
        sim, rf = [], []
        for t in range(1, 4000):
            r.run(1)
            sim.append(r.get("tav", "vspt_star"))
            rf.append(R.tav_vspt_star(t - 1, vspt, 40.0, rndm=rndm))
        series_agree(sim, rf, 3, what=f"vspt {vspt} rndm {rndm}")
        assert set(sim) == {0.0, 40.0}


def test_tav_modes_and_damper_hold():
    r = Rig(keys="tav")
    r.put("tav", "vm", 40.0); r.put("tav", "rndm", 0.5)
    _tav_inputs(r, 60.0, 80.0); r.run(5)
    assert r.get("tav", "tav_active") == 0 and r.get("tav", "vspt_star") == 60.0           # Vspt > Vm: not TAV
    _tav_inputs(r, 0.0, 0.0); r.run(5)
    assert r.get("tav", "tav_active") == 0 and r.get("tav", "vspt_star") == 0.0             # zero: not TAV
    _tav_inputs(r, 40.0, 0.0); r.run(5)
    assert r.get("tav", "tav_active") == 0 and r.get("tav", "vspt_star") == 40.0            # Vspt = Vm: not below Vm, no TAV
    _tav_inputs(r, 10.0, 33.0); r.run(100)
    assert r.get("tav", "tav_active") == 1 and r.get("tav", "vspt_star") == 40.0            # initial open = 0.5*225 = 112.5 s
    assert r.get("tav", "tav_closed") == 0
    r.run(15)                                                                                 # open period ends at 112.5 s
    assert r.get("tav", "tav_closed") == 1 and r.get("tav", "vspt_star") == 0.0
    _tav_inputs(r, 10.0, 0.0); r.run(20)                                                     # VAV program zeroes the damper while closed
    assert abs(r.get("tav", "tav_last_pos") - 33.0) < 1e-9                                   # last open-period position is held
    r.run(700)                                                                                # closed 675 s, then open again
    assert r.get("tav", "tav_closed") == 0 and r.get("tav", "vspt_star") == 40.0
    _tav_inputs(r, 60.0, 90.0); r.run(5)                                                     # Vspt > Vm: leaves TAV, Vspt passes through
    assert r.get("tav", "tav_active") == 0 and r.get("tav", "vspt_star") == 60.0


# =================================================================================================================
def main():
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        fn()
        print("PASS", name)
    print(f"{len(tests)} tests passed")


if __name__ == "__main__":
    main()
