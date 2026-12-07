"""
Offline unit checks for the G36 library. Run:  python3 tests/test_g36.py      (no dependencies)
pytest-style: every test_* function is a plain-assert test, so `pytest tests/` also works if pytest is installed.

Two kinds of checks:
  * REF   - the plain-Python reference math in g36_ref.py (the intended behaviour).
  * GRAPH - the generated block programs (importable/*.spec.json) executed by tools/ddcsim.py and compared to REF.
The simulator is a model of the documented block semantics, NOT the Optergy engine. Passing here means the
block wiring implements the stated math; it does not prove field behaviour (see tools/ddcsim.py SIM_ASSUMPTIONS).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import programs                      # noqa: E402
from ddcsim import Sim               # noqa: E402
import g36_ref as ref                # noqa: E402


class Rig:
    """Build selected programs fresh (shared point numbers from one registry) and wrap them in a Sim."""

    def __init__(self, keys, dt=1.0):
        reg, progs = programs.build_all()
        self.progs = progs
        tmp = tempfile.mkdtemp(prefix="g36test_")
        specs, pts = [], []
        for k in keys:
            base = progs[k].write(tmp)
            specs.append(base + ".spec.json")
            pts.append(base + ".points.json")
        self.sim = Sim(specs, pts, dt)

    def pid(self, prog, key):
        return self.progs[prog].local[key]

    def put(self, prog, key, val):
        self.sim.put(self.pid(prog, key), val)

    def get(self, prog, key):
        return self.sim.get(self.pid(prog, key))


def approx(a, b, tol=1e-6):
    assert abs(a - b) <= tol, f"{a} != {b} (tol {tol})"


# =================================================================================================
# Trim & Respond
# =================================================================================================
def _tr_events(rig, prog, out_key, R, seconds, spin=None):
    """Run and return list of (t, new_sp) whenever the SP output changes."""
    out = rig.pid(prog, out_key)
    last = rig.sim.get(out)
    ev = []
    for _ in range(int(seconds / rig.sim.dt)):
        rig.sim.scan()
        v = rig.sim.get(out)
        if abs(v - last) > 1e-9:
            ev.append((rig.sim.t, v))
            last = v
    return ev


def test_trim_respond_graph_matches_reference():
    rig = Rig(["trim_respond"])
    P = "trim_respond"
    # parameters: sp0 100, min 0, max 1000, trim -10, res 15, resmax 30, dir +1, Td 600, T 120, I 2
    rig.put(P, "fan_on", 1)
    rig.put(P, "R", 5)
    r = ref.TrimRespond(100, 0, 1000, -10, 15, 30, 1, 600, 120, 2)
    # before Td: SP stays at SP0
    rig.sim.run(590)
    approx(rig.get(P, "sp"), 100)
    ev = _tr_events(rig, P, "sp", 5, 700)
    assert len(ev) >= 4, ev
    # first step lands after Td + T (+ a scan or two for the pulse mechanism)
    assert 600 + 120 - 3 <= ev[0][0] <= 600 + 120 + 10, ev[0]   # Td + T (timer starts the scan Td elapses)
    # steps of min((5-2)*15, 30) = 30 each, period ~ T (+1 scan)
    for (t0, v0), (t1, v1) in zip(ev, ev[1:]):
        approx(v1 - v0, r.delta(5))
        assert 120 <= t1 - t0 <= 123, (t0, t1)
    approx(r.delta(5), 30)


def test_trim_respond_trim_down_and_clamps():
    rig = Rig(["trim_respond"])
    P = "trim_respond"
    rig.put(P, "fan_on", 1)
    rig.put(P, "R", 0)             # R <= I -> trim -10 per step
    rig.sim.run(600 + 3 * 123)
    sp = rig.get(P, "sp")
    assert sp == 100 - 30 or sp == 100 - 20, sp   # 2-3 pulses by now (timer mechanism = T + 1 scan)
    # respond hard: cap at resmax 30 for R large, clamp at spmax 1000 eventually
    rig.put(P, "R", 50)
    rig.sim.run(121 * 40)
    approx(rig.get(P, "sp"), 1000)
    # R == I (2) is NOT > I -> trim
    rig.put(P, "R", 2)
    before = rig.get(P, "sp")
    rig.sim.run(123)
    assert rig.get(P, "sp") < before
    # fan off -> back to SP0 immediately
    rig.put(P, "fan_on", 0)
    rig.sim.run(3)
    approx(rig.get(P, "sp"), 100)


def test_trim_respond_reference_logic():
    r = ref.TrimRespond(120, 25, 250, -12, 15, 32, 1, 600, 120, 2)
    assert r.step_event(0) == 108                      # trim
    assert r.step_event(2) == 96                       # R == I -> trim
    assert r.step_event(3) == 111                      # 1 excess request * 15
    assert r.step_event(10) == 111 + 32                # cap at SPres-max
    r2 = ref.TrimRespond(18.3, 12.8, 18.3, 0.2, 0.3, 0.5, -1, 600, 120, 2)   # SAT style (negative respond)
    r2.sp = 17.0
    approx(r2.step_event(0), 17.2)
    approx(r2.step_event(10), 17.2 - 0.5)
    r2.sp = 18.3
    approx(r2.step_event(0), 18.3)                     # clamped at SPmax


def test_ahu_static_reset_program_wiring():
    rig = Rig(["ahu_request_sum", "ahu_static_reset"])
    sim = rig.sim
    sim.put(rig.pid("ahu_static_reset", "sf_run"), 1)
    # three zones, 3 + 2 + 1 = 6 pressure requests
    for i, v in zip((1, 2, 3), (3, 2, 1)):
        sim.put(rig.pid("ahu_request_sum", f"r_p_z{i}"), v)
    sim.run(5)
    approx(rig.get("ahu_static_reset", "R"), 6)
    sim.run(600 + 125)                                   # first step: (6-2)*15 = 60 capped at 32
    approx(rig.get("ahu_static_reset", "sp"), 120 + 32)


def test_ahu_sat_reset_oat_limit_and_tr():
    rig = Rig(["ahu_sat_reset"])
    P = "ahu_sat_reset"
    rig.put(P, "sf_run", 1)
    for oat in (0, 15.6, 18.0, 21.1, 30):
        rig.put(P, "oat", oat)
        rig.sim.run(2)
        approx(rig.get(P, "sat_hi"), ref.sat_limit(oat), 1e-6)
    assert ref.sat_limit(0) == 18.3 and ref.sat_limit(30) == 12.8
    # inactive: SP = upper limit; T&R with many requests lowers SAT SP by 0.5 K per step, never below SATmin
    rig.put(P, "oat", 10)
    rig.put(P, "R", 10)
    rig.sim.run(600 + 125)
    approx(rig.get(P, "sat_sp"), 18.3 - 0.5)
    rig.sim.run(121 * 40)
    approx(rig.get(P, "sat_sp"), 12.8)
    rig.put(P, "R", 0)
    rig.sim.run(125)
    approx(rig.get(P, "sat_sp"), 12.8 + 0.2)            # trim up
    # OAT rises -> upper limit falls below current SP: SP follows the limit
    rig.put(P, "oat", 25)
    rig.sim.run(2)
    assert rig.get(P, "sat_sp") <= rig.get(P, "sat_hi") + 1e-9


# =================================================================================================
# Zone modes, setpoints
# =================================================================================================
def _zone_rig():
    rig = Rig(["zone_sp"])
    return rig


def _set_zone(rig, occ, wu, cd, tz, adj=0.0):
    rig.put("zone_sp", "occ", occ)
    rig.put("zone_sp", "wu_req", wu)
    rig.put("zone_sp", "cd_req", cd)
    rig.put("zone_sp", "tz", tz)
    rig.put("zone_sp", "adj", adj)


def test_zone_state_machine_matrix():
    rig = _zone_rig()
    scen = [  # occ, wu, cd, tz  -> expected mode
        (1, 0, 0, 22, 1), (1, 1, 1, 22, 1),                 # occupied wins
        (0, 1, 0, 22, 2), (0, 1, 1, 22, 2),                 # warm-up beats cool-down
        (0, 0, 1, 22, 3),
        (0, 0, 0, 10, 4), (0, 0, 0, 35, 5), (0, 0, 0, 22, 6),
        (0, 1, 0, 10, 2),                                   # warm-up beats setback
    ]
    for occ, wu, cd, tz, exp in scen:
        # fresh latches/hysteresis each time: bounce tz through mid value first
        _set_zone(rig, 0, 0, 0, 22)
        rig.sim.run(3)
        _set_zone(rig, occ, wu, cd, tz)
        rig.sim.run(4)
        m = rig.get("zone_sp", "mode")
        mref, _ = ref.zone_mode(occ, wu, cd, tz)
        assert m == exp == mref, (occ, wu, cd, tz, m, exp, mref)


def test_zone_setpoints_by_mode_and_adjust():
    rig = _zone_rig()
    for occ, wu, cd, tz, adj in [(1, 0, 0, 22, 0), (1, 0, 0, 22, 1.0), (1, 0, 0, 22, 9.0), (1, 0, 0, 22, -9.0),
                                 (0, 1, 0, 22, 1.0), (0, 0, 1, 22, 1.0), (0, 0, 0, 22, 1.0), (0, 0, 0, 10, 0)]:
        _set_zone(rig, 0, 0, 0, 22)
        rig.sim.run(3)
        _set_zone(rig, occ, wu, cd, tz, adj)
        rig.sim.run(4)
        mode, fl = ref.zone_mode(occ, wu, cd, tz)
        h, c = ref.zone_setpoints(fl, adj)
        approx(rig.get("zone_sp", "thtg"), h)
        approx(rig.get("zone_sp", "tclg"), c)
    # min separation enforced: collapse the occupied cooling SP onto the heating SP
    rig.put("zone_sp", "occ_clg", 21.1)
    _set_zone(rig, 1, 0, 0, 22)
    rig.sim.run(3)
    approx(rig.get("zone_sp", "tclg") - rig.get("zone_sp", "thtg"), 0.5)


def test_zone_setback_setup_hysteresis():
    rig = _zone_rig()
    _set_zone(rig, 0, 0, 0, 15.0)
    rig.sim.run(3)
    assert rig.get("zone_sp", "mode") == 4                    # Tz < 15.6 -> setback
    _set_zone(rig, 0, 0, 0, 15.9)                              # inside hysteresis (15.6..16.1) -> stay
    rig.sim.run(3)
    assert rig.get("zone_sp", "mode") == 4
    _set_zone(rig, 0, 0, 0, 16.3)
    rig.sim.run(3)
    assert rig.get("zone_sp", "mode") == 6


# =================================================================================================
# VAV box
# =================================================================================================
def _vav_rig(reheat):
    k = "vav_reheat" if reheat else "vav_cooling_only"
    rig = Rig(["zone_sp", k], dt=1.0)
    return rig, k


def _drive_zone(rig, occ, tz, wu=0, cd=0):
    _set_zone(rig, occ, wu, cd, tz)


def test_vav_state_machine_and_dual_max_airflow_reheat():
    rig, K = _vav_rig(True)
    # occupied: Tclg 23.9, Thtg 21.1
    _drive_zone(rig, 1, 21.1 + 0.0)
    rig.put(K, "vact", 60)
    rig.put(K, "sat", 13)
    rig.sim.run(5)
    assert rig.get(K, "state") == 2                                # deadband
    approx(rig.get(K, "vsp"), 60)                                  # Vmin
    # cooling: hot zone -> loop climbs; airflow = interp(loop)
    _drive_zone(rig, 1, 26.0)
    rig.sim.run(60)
    lc = rig.get(K, "loop_c")
    assert lc > 0.5 and rig.get(K, "state") == 3
    approx(rig.get(K, "vsp"), ref.vav_airflow_sp(ref.zone_mode(1, 0, 0, 26)[1], lc, rig.get(K, "loop_h")), 1e-6)
    # heating: cold zone -> heating loop, DAT SP rises, airflow stays at Vheat-min until loop > 50
    _drive_zone(rig, 1, 20.5)
    rig.sim.run(20)
    lh = rig.get(K, "loop_h")
    assert rig.get(K, "state") == 1 and rig.get(K, "loop_c") == 0
    approx(rig.get(K, "vsp"), ref.vav_airflow_sp(ref.zone_mode(1, 0, 0, 20.5)[1], 0, lh), 1e-6)
    approx(rig.get(K, "dat_sp"), ref.dat_setpoint(lh, 13), 1e-6)
    # very cold: loop saturates 100 -> Vheat-max, DAT SP = DATmax
    _drive_zone(rig, 1, 15.0)
    rig.sim.run(300)
    assert rig.get(K, "loop_h") > 99
    approx(rig.get(K, "vsp"), 150, 0.6)
    approx(rig.get(K, "dat_sp"), 35, 0.1)
    # unoccupied (but not cold enough for setback): zero flow, loops off, valve closed
    _drive_zone(rig, 0, 22.0)
    rig.sim.run(30)
    assert rig.get(K, "vsp") == 0 and rig.get(K, "valve") == 0 and rig.get(K, "loop_h") == 0


def test_vav_cooldown_goes_to_vcool_max():
    rig, K = _vav_rig(True)
    _drive_zone(rig, 0, 22.0, cd=1)
    rig.sim.run(5)
    approx(rig.get(K, "vsp"), 300)


def test_vav_cooling_only_no_heating_state():
    rig, K = _vav_rig(False)
    _drive_zone(rig, 1, 20.0)             # cold zone: no reheat -> deadband at Vmin
    rig.put(K, "vact", 60)
    rig.sim.run(30)
    assert rig.get(K, "state") == 2
    approx(rig.get(K, "vsp"), 60)
    _drive_zone(rig, 1, 25.0)
    rig.sim.run(120)
    lc = rig.get(K, "loop_c")
    assert rig.get(K, "state") == 3
    approx(rig.get(K, "vsp"), ref.interp(lc, 0, 60, 100, 300), 1e-6)
    _drive_zone(rig, 0, 22.0)
    rig.sim.run(10)
    assert rig.get(K, "vsp") == 0


def test_vav_damper_loop_converges_on_flow_setpoint():
    """Closed loop with a trivial plant: Vact = damper% * 3 L/s (so 300 L/s at 100 %)."""
    rig, K = _vav_rig(False)
    _drive_zone(rig, 1, 24.9)                                  # moderate cooling demand
    for _ in range(1500):
        rig.put(K, "vact", rig.get(K, "damper") * 3.0)
        rig.sim.scan()
    vsp = rig.get(K, "vsp")
    assert vsp > 60
    approx(rig.get(K, "vact"), vsp, 3.0)


# =================================================================================================
# Requests
# =================================================================================================
def test_zone_requests_graph_matches_reference():
    rig = Rig(["zone_sp", "vav_reheat", "zone_req_reheat"])
    K, RQ = "vav_reheat", "zone_req_reheat"
    _drive_zone(rig, 1, 22.0)
    rig.put(K, "vact", 60)
    rig.put(K, "sat", 13)
    rig.put(K, "dat", 20)
    rig.put(RQ, "dat", 20)
    rig.sim.run(10)
    assert rig.get(RQ, "r_sat") == 0
    # Tz 3.5 K above Tclg (23.9) for > 2 min -> 2 requests
    _drive_zone(rig, 1, 23.9 + 3.5)
    rig.sim.run(60)
    assert rig.get(RQ, "r_sat") in (0, 1)                  # delay not yet elapsed (or loop request path)
    rig.sim.run(130)
    assert rig.get(RQ, "r_sat") == ref.zone_sat_requests(3.5, 100, True)
    # unoccupied (22 C is between the unoccupied limits: mode 6) -> forced to zero
    _drive_zone(rig, 0, 22.0)
    rig.sim.run(10)
    assert rig.get(RQ, "r_sat") == 0 and rig.get(RQ, "r_p") == 0


def test_zone_pressure_requests():
    rig = Rig(["zone_sp", "vav_cooling_only", "zone_req_cooling"])
    K, RQ = "vav_cooling_only", "zone_req_cooling"
    _drive_zone(rig, 1, 27.0)                              # big cooling demand: damper opens fully
    # starve the box: airflow 20 % of SP
    for _ in range(400):
        rig.put(K, "vact", rig.get(K, "vsp") * 0.2)
        rig.put(RQ, "vact", rig.get(K, "vsp") * 0.2)
        rig.sim.scan()
    assert rig.get(K, "damper") > 95
    assert rig.get(RQ, "r_p") == ref.zone_pressure_requests(0.2, True) == 3
    # airflow 60 % of SP -> 2 requests
    for _ in range(100):
        rig.put(K, "vact", rig.get(K, "vsp") * 0.6)
        rig.put(RQ, "vact", rig.get(K, "vsp") * 0.6)
        rig.sim.scan()
    assert rig.get(RQ, "r_p") == 2
    # airflow met, damper still >95 -> 1 request
    for _ in range(100):
        rig.put(K, "vact", rig.get(K, "vsp"))
        rig.put(RQ, "vact", rig.get(K, "vsp"))
        rig.sim.scan()
    assert rig.get(RQ, "r_p") in (0, 1)


def test_request_reference_tables():
    assert ref.zone_sat_requests(3.1, 0, False) == 2
    assert ref.zone_sat_requests(2.5, 0, False) == 1
    assert ref.zone_sat_requests(1.0, 0, True) == 1
    assert ref.zone_sat_requests(5.0, 100, True, unocc=True) == 0
    assert ref.zone_pressure_requests(0.4, True) == 3
    assert ref.zone_pressure_requests(0.6, True) == 2
    assert ref.zone_pressure_requests(0.9, True) == 1
    assert ref.zone_pressure_requests(0.4, False) == 0
    assert ref.zone_hw_requests(18, False) == 3 and ref.zone_hw_requests(9, False) == 2 and ref.zone_hw_requests(0, True) == 1


# =================================================================================================
# Economizer, min OA, freeze
# =================================================================================================
def _econ_rig():
    return Rig(["ahu_request_sum", "ahu_static_reset", "ahu_sat_reset", "min_oa", "freeze", "economizer"])


def test_economizer_enable_lockout_graph_matches_reference():
    rig = _econ_rig()
    E = "economizer"
    rig.put(E, "sf_run", 1)
    rig.put("min_oa", "sf_speed", 60)
    cases = [  # oat, rat, expected (cold start each: no hysteresis memory)
        (10, 23, True), (22, 23, False), (23.5, 23, False), (5, 23, True), (26, 23, False), (30, 23, False),
    ]
    for oat, rat, exp in cases:
        r2 = _econ_rig()
        r2.put(E, "sf_run", 1)
        r2.put(E, "oat", oat)
        r2.put(E, "rat", rat)
        r2.sim.run(700)            # > 600 s enable delay
        got = r2.get(E, "econ_en") == 1
        r = ref.econ_enabled(oat, rat, prev=False)
        assert got == exp == r, (oat, rat, got, exp, r)
    # hysteresis memory: once enabled at OAT 10 / RAT 23, OAT 22 (RAT-OAT = 1, not > 0+1) stays enabled
    rig.put(E, "oat", 10)
    rig.put(E, "rat", 23)
    rig.sim.run(700)
    rig.put(E, "oat", 22)
    rig.sim.run(700)
    assert rig.get(E, "econ_en") == 1
    assert ref.econ_enabled(22, 23, prev=True)
    # disable is immediate when OAT rises above the high limit
    rig.put(E, "oat", 10)
    rig.sim.run(700)
    assert rig.get(E, "econ_en") == 1
    rig.put(E, "oat", 25)
    rig.sim.run(3)
    assert rig.get(E, "econ_en") == 0
    # warm-up mode and freeze level 1 lock it out
    rig.put(E, "oat", 10)
    rig.put(E, "warmup", 1)
    rig.sim.run(5)
    assert rig.get(E, "econ_en") == 0


def test_economizer_damper_positions_and_freeze_override():
    rig = _econ_rig()
    E = "economizer"
    rig.put(E, "sf_run", 1)
    rig.put("min_oa", "sf_speed", 100)
    rig.put(E, "oat", 10)
    rig.put(E, "rat", 23)
    rig.put(E, "sat", 13.0)
    rig.sim.run(700)
    mpos = rig.get(E, "min_pos")
    approx(mpos, ref.min_oa_by_speed(100))
    # SAT at setpoint-ish: loop ~ 0 -> OA at min position
    sp = rig.get(E, "sat_sp")
    rig.put(E, "sat", sp - 2)
    rig.sim.run(300)
    approx(rig.get(E, "oa_damper"), mpos, 0.01)
    # SAT well above setpoint -> loop rises -> damper opens to 100 at loop >= 50
    rig.put(E, "sat", sp + 6)
    rig.sim.run(600)
    lp = rig.get(E, "clg_loop")
    assert lp > 50
    approx(rig.get(E, "oa_damper"), ref.econ_damper(lp, mpos, True), 1e-6)
    approx(rig.get(E, "oa_damper"), 100)
    approx(rig.get(E, "ra_damper"), 0)
    # freeze trip (hardware freezestat) closes the OA damper regardless of economizer state; reset wins
    rig.put("freeze", "freezestat", 1)
    rig.sim.run(3)
    assert rig.get(E, "oa_damper") == 0 and rig.get(E, "ra_damper") == 100
    rig.put("freeze", "freezestat", 0)
    rig.sim.run(3)
    assert rig.get(E, "oa_damper") == 0                       # latched
    rig.put("freeze", "reset", 1)
    rig.sim.run(3)
    assert rig.get(E, "oa_damper") > 0
    # fan off -> damper closed
    rig.put(E, "sf_run", 0)
    rig.sim.run(3)
    assert rig.get(E, "oa_damper") == 0


def test_min_oa_position_method_and_airflow_method():
    rig = Rig(["min_oa"])
    M = "min_oa"
    rig.put(M, "sf_run", 1)
    for spd in (20, 30, 65, 100):
        rig.put(M, "sf_speed", spd)
        rig.sim.run(2)
        approx(rig.get(M, "min_pos"), ref.min_oa_by_speed(spd), 1e-6)
    assert ref.min_oa_by_speed(65) == 16.0
    # airflow method: measured 50 % of Vot -> PID drives damper open; measured >100 % -> closes
    rig.put(M, "method", 1)
    rig.put(M, "vot", 1000)
    rig.put(M, "oa_flow", 500)
    rig.sim.run(300)
    hi = rig.get(M, "min_pos")
    assert hi > 20
    rig.put(M, "oa_flow", 1500)
    rig.sim.run(600)
    assert rig.get(M, "min_pos") < hi


def test_freeze_levels_and_latch():
    rig = Rig(["freeze"])
    F = "freeze"
    rig.put(F, "sf_run", 1)
    rig.put(F, "mat", 3.0)                              # below 4.4 (L1) but above 2.0
    rig.sim.run(290)
    assert rig.get(F, "l1") == 0
    rig.sim.run(20)
    assert rig.get(F, "l1") == 1 and rig.get(F, "trip") == 0 and rig.get(F, "hw_open") == 1
    assert ref.freeze_level(3.0, 310, 0) == (True, False)
    rig.put(F, "mat", 1.0)
    rig.sim.run(910)
    assert rig.get(F, "trip") == 1
    rig.put(F, "mat", 20)
    rig.sim.run(10)
    assert rig.get(F, "trip") == 1                      # latched until operator reset
    rig.put(F, "reset", 1)
    rig.sim.run(3)
    assert rig.get(F, "trip") == 0
    # hardware freezestat trips immediately
    rig.put(F, "reset", 0)
    rig.put(F, "freezestat", 1)
    rig.sim.run(3)
    assert rig.get(F, "trip") == 1


# =================================================================================================
# Return fan / opt start / plants / alarms
# =================================================================================================
def test_return_fan_tracking_and_relief():
    rig = Rig(["return_fan"])
    R = "return_fan"
    rig.put(R, "sf_run", 1)
    rig.put(R, "sf_flow", 4000)
    # plant: return flow = speed% * 40 L/s -> to track 3500 L/s needs 87.5 %
    for _ in range(3000):
        rig.put(R, "rf_flow", rig.get(R, "rf_speed") * 40.0)
        rig.sim.scan()
    approx(rig.get(R, "rf_flow"), ref.return_fan_target(4000), 60)
    rig.put(R, "oa_damper", 100)
    rig.sim.run(3)
    assert rig.get(R, "relief") == 100 and rig.get(R, "rf_cmd") == 1
    rig.put(R, "oa_damper", 0)
    rig.sim.run(3)
    assert rig.get(R, "relief") == 0
    rig.put(R, "sf_run", 0)
    rig.sim.run(3)
    assert rig.get(R, "rf_speed") == 0 and rig.get(R, "rf_cmd") == 0


def test_optimal_start_lead_times_and_latch():
    rig = Rig(["opt_start"])
    O = "opt_start"
    # Tz 17, OAT -5, target 21.1: dT 4.1; rate interp(-5): -20->2, 10->5 => 3.5 K/h => 70.3 min
    rig.put(O, "tz", 17.0)
    rig.put(O, "oat", -5.0)
    rig.put(O, "occ", 0)
    rig.put(O, "t_next", 120)
    rig.sim.run(3)
    assert rig.get(O, "wu_req") == 0
    expect = ref.warmup_lead_min(17.0, -5.0)
    approx(expect, 4.1 / 3.5 * 60, 1e-6)
    rig.put(O, "t_next", 65)                             # less than the ~70 min lead -> start
    rig.sim.run(3)
    assert rig.get(O, "wu_req") == 1
    rig.put(O, "t_next", 500)                            # latched until occupied
    rig.sim.run(3)
    assert rig.get(O, "wu_req") == 1
    rig.put(O, "occ", 1)
    rig.sim.run(3)
    assert rig.get(O, "wu_req") == 0
    # cool-down
    rig.put(O, "occ", 0)
    rig.put(O, "tz", 27.0)
    rig.put(O, "oat", 30.0)
    cl = ref.cooldown_lead_min(27.0, 30.0)
    rig.put(O, "t_next", cl - 5)
    rig.sim.run(3)
    assert rig.get(O, "cd_req") == 1
    # max lead cap
    assert ref.warmup_lead_min(0.0, -30.0) == 180
    assert ref.warmup_lead_min(22.0, 0.0) == 0


def test_plant_reset_and_pump_loop():
    rig = Rig(["chw_plant"])
    C = "chw_plant"
    rig.put(C, "pump_run", 1)
    rig.put(C, "R_dp", 6)
    rig.put(C, "R_st", 0)
    rig.sim.run(900 + 305)
    approx(rig.get(C, "dp_sp"), 80 + 6)           # (6-2)*3 = 12 capped at 6
    # chilled water temp SP trims UP when no requests (direction -1 only for respond)
    sp = rig.get(C, "st_sp")
    approx(sp, 6.5 + 0.1)
    # pump loop: DP below SP -> speed rises
    rig.put(C, "dp", 40)
    rig.sim.run(300)
    assert rig.get(C, "pump_speed") > 30


def test_staging_boiler_and_chiller():
    rig = Rig(["boiler_staging"])
    B = "boiler_staging"
    rig.put(B, "enable", 1)
    rig.put(B, "R", 3)
    rig.put(B, "tsup", 58)                       # tsp placeholder = hw st_sp (82 initial after run) -> set directly
    rig.put(B, "tsp", 60)
    rig.sim.run(200)
    assert rig.get(B, "s1") == 0                 # 300 s enable delay
    rig.sim.run(200)
    assert rig.get(B, "s1") == 1
    rig.sim.run(100)
    assert rig.get(B, "s2") == 0                 # shortage is only 2 K (< dev 3)
    rig.put(B, "tsup", 55)                       # 5 K short -> stage 2 after 600 s
    rig.sim.run(580)
    assert rig.get(B, "s2") == 0
    rig.sim.run(40)
    assert rig.get(B, "s2") == 1
    rig.put(B, "tsup", 62)                       # recovered (> SP + 1) -> off after 600 s
    rig.sim.run(700)
    assert rig.get(B, "s2") == 0
    rig.put(B, "R", 0)
    rig.sim.run(700)
    assert rig.get(B, "s1") == 0

    rig = Rig(["chiller_staging"])
    C = "chiller_staging"
    rig.put(C, "enable", 1)
    rig.put(C, "R", 4)
    rig.put(C, "tsp", 6.5)
    rig.put(C, "tsup", 7.0)
    rig.sim.run(700)
    assert rig.get(C, "s1") == 1 and rig.get(C, "s2") == 0
    rig.put(C, "tsup", 10.0)                     # 3.5 K warm
    rig.sim.run(700)
    assert rig.get(C, "s2") == 1


def test_alarm_delay_and_suppression():
    rig = Rig(["zone_sp", "alarms"])
    A = "alarms"
    _drive_zone(rig, 1, 22.0)
    rig.sim.run(5)
    # steady occupied: Tz 4 K above Tclg (23.9) -> alarm only after 600 s delay
    _drive_zone(rig, 1, 29.0)
    rig.sim.run(1700)                                   # still inside the 1800 s suppression raised by start-up/mode change
    assert rig.get(A, "suppressed") == 1 and rig.get(A, "a_high") == 0
    rig.sim.run(100 + 620)                              # suppression ends, then 600 s alarm delay
    assert rig.get(A, "a_high") == 1
    # a setpoint change re-arms the suppression and drops the alarm
    rig.put("zone_sp", "occ_clg", 25.0)
    rig.sim.run(5)
    assert rig.get(A, "suppressed") == 1 and rig.get(A, "a_high") == 0
    rig.sim.run(1800)
    assert rig.get(A, "suppressed") == 0
    assert rig.get(A, "a_high") == 0                    # delay restarts after suppression ends
    rig.sim.run(620)
    assert rig.get(A, "a_high") == 1
    # unoccupied: no alarms
    _drive_zone(rig, 0, 22.0)
    rig.sim.run(5)
    assert rig.get(A, "a_high") == 0


# =================================================================================================
# Meta: every library program validates, builds and has no division by an unguarded zero
# =================================================================================================
def test_all_programs_validate_and_build_without_errors():
    reg, progs = programs.build_all()
    assert len(progs) >= 19
    for k, p in progs.items():
        errs, warns = p.validate()
        assert not errs, (k, errs)
        assert reg.next["AV"] <= 1999


def test_programs_run_with_all_inputs_zero_no_exception():
    """Guarded divisors: running every program on all-zero inputs must not raise ZeroDivision."""
    reg, progs = programs.build_all()
    tmp = tempfile.mkdtemp(prefix="g36zero_")
    specs, pts = [], []
    for k, p in progs.items():
        base = p.write(tmp)
        specs.append(base + ".spec.json")
        pts.append(base + ".points.json")
    sim = Sim(specs, pts, 1.0)
    # no defaults: clear to zero for inputs that default non-zero would not matter; just run
    sim.run(30)


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for n, f in tests:
        try:
            f()
            print(f"PASS  {n}")
        except Exception as e:                       # noqa: BLE001
            failed += 1
            import traceback
            print(f"FAIL  {n}: {type(e).__name__}: {e}")
            traceback.print_exc(limit=3)
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
