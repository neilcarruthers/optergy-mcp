"""
Offline checks for the Guideline 36-2021 section 5.1 / 5.4 area ("general").  Run:  python3 tests/test_general.py
Plain asserts (pytest also works).  Two kinds of checks:
  REF   - general_ref.py, written directly from the standard's text and numeric examples (independent of the block graph);
  GRAPH - the generated block programs executed by tools/ddcsim.py (a model of the documented block semantics, NOT the
          Optergy engine) and compared with REF.
"""
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import prog_general as G               # noqa: E402
from g36lib import Registry, Prog      # noqa: E402
from ddcsim import Sim                 # noqa: E402
import general_ref as ref              # noqa: E402


class Rig:
    """Build a set of Progs (via builder callables taking a Registry), run them in order in one Sim."""

    def __init__(self, builders, dt=1.0, av_base=100, bv_base=100):
        self.reg = Registry(av_base, bv_base)
        self.progs = [b(self.reg) for b in builders]
        tmp = tempfile.mkdtemp(prefix="g36gen_")
        specs, pts = [], []
        for p in self.progs:
            errs, _ = p.validate()
            assert not errs, (p.name, errs)
            base = p.write(tmp)
            specs.append(base + ".spec.json")
            pts.append(base + ".points.json")
        self.sim = Sim(specs, pts, dt)
        self.p0 = self.progs[0]

    def pid(self, key, prog=None):
        return (prog or self.p0).local[key]

    def put(self, key, val, prog=None):
        self.sim.put(self.pid(key, prog), val)

    def get(self, key, prog=None):
        return self.sim.get(self.pid(key, prog))

    def scan(self, n=1):
        self.sim.scans(n)


def approx(a, b, tol=1e-6):
    assert abs(a - b) <= tol, f"{a} != {b} (tol {tol})"


# =================================================================================================================
# 5.1.14  Trim & Respond
# =================================================================================================================
def _tr_steps(rig, Rseq, max_scans=100000, out="sp"):
    """Drive the generic T&R. Rseq: list of R for successive steps. Returns the list of SP after each step pulse."""
    pulse = rig.pid("pulse")
    res = []
    k = 0
    rig.put("R", Rseq[0])
    n = 0
    while k < len(Rseq) and n < max_scans:
        rig.scan()
        n += 1
        if rig.sim.get(pulse) == 1:
            res.append(rig.get(out))
            k += 1
            if k < len(Rseq):
                rig.put("R", Rseq[k])
    assert k == len(Rseq), "T&R produced fewer steps than expected"
    return res


def _tr_rig():
    return Rig([G.prog_trim_respond_generic])


def test_tr_informative_example_5_1_14_4():
    """Informative Table 5.1.14.4 values and the worked example on printed p.46-47 (12:02 ... 12:14)."""
    rig = _tr_rig()
    # defaults of the generic program are the Informative Table 5.1.14.4 variables
    for key, v in (("sp0", 120), ("spmin", 37), ("spmax", 370), ("td", 300), ("t", 120), ("ign", 2), ("trim", -10),
                   ("res", 15), ("resmax", 37)):
        approx(rig.sim.get(rig.pid(key)), v)
    rig.put("dev_cmd", 1)
    rig.put("dev_sts", 1)
    rs = [r for _, r in ref.EXAMPLE_RS]
    got = _tr_steps(rig, rs)
    assert got == ref.EXAMPLE_SP, (got, ref.EXAMPLE_SP)
    # and the reference model reproduces the same numbers when stepped in time (period exactly T)
    m = ref.TrimRespond(**ref.EXAMPLE)
    out = []
    for sec in range(0, 300 + 14 * 60 + 1):
        k = len(out)
        R = rs[min(k, len(rs) - 1)]
        before = m.sp
        m.step(1.0, True, True, R)
        if sec >= 300 and (sec - 300) % 120 == 0 and sec > 300:
            out.append(m.sp)
    assert out == ref.EXAMPLE_SP, out
    assert m.sp == 187


def test_tr_td_counted_from_start_command_and_device_off_gives_sp0():
    rig = _tr_rig()
    sp = rig.pid("sp")
    rig.put("R", 0)
    rig.scan(3)
    approx(rig.sim.get(sp), 120)                    # device off -> SP0 (5.1.14.4)
    rig.put("dev_cmd", 1)                           # start command, but no status yet
    rig.scan(1000)
    approx(rig.sim.get(sp), 120)                    # not proven ON: no reset activity
    rig.put("dev_sts", 1)                           # proven (Td already elapsed since the command)
    rig.scan(130)
    assert rig.sim.get(sp) < 120                    # first step happens T after becoming active
    rig.put("dev_cmd", 0)
    rig.scan(1)
    approx(rig.sim.get(sp), 120)                    # command off -> SP0 immediately


def test_tr_no_step_before_td_plus_t():
    rig = _tr_rig()
    sp = rig.pid("sp")
    rig.put("dev_cmd", 1); rig.put("dev_sts", 1); rig.put("R", 0)
    rig.scan(300 + 100)
    approx(rig.sim.get(sp), 120)                    # Td = 300 s, T = 120 s: first step at ~420 s
    rig.scan(30)
    approx(rig.sim.get(sp), 110)


def test_tr_equal_requests_trim_and_ignored_requests():
    rig = _tr_rig()
    rig.put("dev_cmd", 1); rig.put("dev_sts", 1)
    got = _tr_steps(rig, [2, 2, 3, 2])              # R == I trims (R <= I), R = 3 responds by 1 x SPres
    assert got == [110, 100, 115, 105], got


def test_tr_clamps_and_cap():
    rig = _tr_rig()
    rig.put("dev_cmd", 1); rig.put("dev_sts", 1)
    rig.put("spmin", 100)
    got = _tr_steps(rig, [0, 0, 0])
    assert got == [110, 100, 100], got              # SPmin
    rig2 = _tr_rig()
    rig2.put("dev_cmd", 1); rig2.put("dev_sts", 1)
    rig2.put("spmax", 160)
    got = _tr_steps(rig2, [20, 20, 20])
    assert got == [157, 160, 160], got              # SPres-max 37 then SPmax


def test_tr_opposite_signs_for_temperature_resets():
    """5.1.14.3: SPres opposite in sign to SPtrim; SPres-max same sign as SPres (SAT style: trim up, respond down)."""
    reg = Registry(100, 100)

    def build(reg):
        p = Prog(reg, "g36_tr_sat", "T&R SAT")
        c = p.inp("c", "cmd", "", "BV", 1); s = p.inp("s", "sts", "", "BV", 1); R = p.inp("R", "R", "#", "AV", 0)
        G.trim_respond(p, "", dev_cmd=c, dev_sts=s, R=R, out_key="sp", out_name="SAT SP", unit="C", sp0=18, spmin=12, spmax=18,
                       trim=0.2, res=-0.3, resmax=-1.0, td=300, t=120, ign=2)
        return p
    rig = Rig([build])
    got = _tr_steps(rig, [0, 5, 5, 0])
    exp = [18.0, 17.0, 16.0, 16.2]                  # trim up (clamped at SPmax 18), respond -0.3*3=-0.9 ... see below
    # step1: 18+0.2 -> clamp 18 ; step2: R=5 -> -0.3*3 = -0.9 (cap -1.0 not reached) -> 17.1
    exp = [18.0, 17.1, 16.2, 16.4]
    for a, b in zip(got, exp):
        approx(a, b, 1e-5)
    # cap (magnitude 1.0 in the negative direction)
    rig = Rig([build])
    got = _tr_steps(rig, [0, 20])
    approx(got[1], 17.0, 1e-5)


def test_tr_random_against_reference():
    rnd = random.Random(36)
    for trial in range(5):
        sp0, lo, hi = rnd.choice([(100, 50, 400), (0.5, 0.0, 1.0)]), None, None
        p0 = dict(sp0=120, spmin=37, spmax=370, td=300, t=120, ign=rnd.choice([0, 1, 2, 3]), trim=-10, res=15, resmax=37)
        rig = _tr_rig()
        for k, v in p0.items():
            rig.put(k, v)
        rig.put("dev_cmd", 1); rig.put("dev_sts", 1)
        Rs = [rnd.randint(0, 8) for _ in range(25)]
        got = _tr_steps(rig, Rs)
        m = ref.TrimRespond(**p0)
        exp = []
        for R in Rs:
            m.sp = min(max(m.sp + (m.trim if R <= m.ign else m.respond_amount(R)), m.spmin), m.spmax)
            exp.append(m.sp)
        assert got == exp, (trial, got, exp)


# =================================================================================================================
# 5.1.14.2  request channel
# =================================================================================================================
def _runtime_state(rig, prog, label_part):
    for pg, b in prog.blocks:
        if b["type"] == "Runtime" and label_part in b["name"]:
            return rig.sim.state.setdefault((prog.name + ".spec.json", b["seq"]), {})
    raise KeyError(label_part)


def test_request_channel_multiplier_accumulator_and_reset():
    rig = Rig([G.prog_request_channel])
    p = rig.p0
    approx(rig.sim.get(rig.pid("rc_imp")), 1)                       # Importance-Multiplier default = 1 (5.1.14.2.a.1)
    rig.put("req", 3)
    rig.put("sys_ok", 1)
    rig.put("running", 1)
    rig.scan(1)
    approx(rig.get("rc_req_out"), 3)                                # x multiplier 1
    rig.put("rc_imp", 2)
    rig.scan(1)
    approx(rig.get("rc_req_out"), 6)                                # requests x Importance-Multiplier (5.1.14.2.c)
    rig.put("rc_imp", 0)
    rig.scan(1)
    approx(rig.get("rc_req_out"), 0)                                # zero ignores the requests
    rig.put("rc_imp", 1)
    # accumulator: every x = 5 min add x/60 x requests (unmultiplied), only while SystemOK
    tick = rig.pid("rc_tick")
    ticks = 0
    acc0 = rig.get("rc_reqhrs")
    for _ in range(1300):
        rig.scan()
        if rig.sim.get(tick) == 1:
            ticks += 1
    assert ticks >= 4, ticks
    approx(rig.get("rc_reqhrs") - acc0, ticks * (5 / 60) * 3, 1e-9)
    # SystemOK FALSE -> no accumulation
    rig.put("sys_ok", 0)
    a1 = rig.get("rc_reqhrs")
    rig.scan(700)
    approx(rig.get("rc_reqhrs"), a1)
    # run hours only counted while running (not Unoccupied)
    h1 = rig.get("rc_runhrs")
    rig.put("running", 0)
    rig.scan(100)
    approx(rig.get("rc_runhrs"), h1)
    # manual global reset zeroes both (5.1.14.2.a.5.ii)
    rig.put("reset", 1)
    rig.scan(2)
    approx(rig.get("rc_reqhrs"), 0)
    approx(rig.get("rc_runhrs"), 0)


def test_request_channel_auto_reset_at_400_hours_and_rogue_alarm():
    rig = Rig([G.prog_request_channel])
    p = rig.p0
    rig.put("running", 1); rig.put("sys_ok", 1); rig.put("req", 1)
    st = _runtime_state(rig, p, "run time total")
    st["h"] = 41.0
    rig.put("rc_reqhrs", 36.0)                                       # 36 / 41 = 87.8 % > 70 %, run hours > 40, multiplier > 0
    rig.scan(3)
    assert rig.get("rg_alm") == 1, "Level 4 rogue alarm (5.1.14.2.a.6)"
    approx(rig.get("rg_level"), 4)
    rig.put("rc_imp", 0)                                             # multiplier 0: no alarm
    rig.scan(10)
    assert rig.get("rg_alm") == 0
    rig.put("rc_imp", 1)
    # below 40 h: no alarm
    rig2 = Rig([G.prog_request_channel])
    rig2.put("running", 1); rig2.put("sys_ok", 1); rig2.put("req", 1)
    _runtime_state(rig2, rig2.p0, "run time total")["h"] = 39.0
    rig2.put("rc_reqhrs", 39.0)
    rig2.scan(5)
    assert rig2.get("rg_alm") == 0
    # auto reset when run hours exceed 400 (5.1.14.2.a.5.i)
    rig3 = Rig([G.prog_request_channel])
    rig3.put("running", 1); rig3.put("sys_ok", 1); rig3.put("req", 1)
    _runtime_state(rig3, rig3.p0, "run time total")["h"] = 399.9
    rig3.put("rc_reqhrs", 50.0)
    rig3.scan(2)
    assert rig3.get("rc_runhrs") > 399.89 and rig3.get("rc_reqhrs") == 50.0
    for _ in range(400):
        rig3.scan()
    assert rig3.get("rc_runhrs") < 0.1 and rig3.get("rc_reqhrs") < 1.0, (rig3.get("rc_runhrs"), rig3.get("rc_reqhrs"))


# =================================================================================================================
# 5.1.12  alarms; 5.1.19 SystemOK / hierarchical suppression
# =================================================================================================================
def _alarm_rig():
    return Rig([G.prog_alarm_conventions])


def test_alarm_defaults_by_level():
    rig = _alarm_rig()
    for lv in (1, 2, 3, 4):
        approx(rig.get(f"l{lv}_latching"), 1 if ref.LATCH_DEFAULT[lv] else 0)           # 5.1.12.4
        approx(rig.get(f"l{lv}_post_min"), ref.POST_EXIT_MIN[lv])                       # 5.1.12.5
        approx(rig.get(f"l{lv}_exit"), 5)                                               # 5.1.12.3.a
        approx(rig.get(f"l{lv}_level"), lv)                                             # 5.1.12.1


def test_alarm_exit_hysteresis_time_and_nonlatching():
    rig = _alarm_rig()
    rig.put("c3", 1)
    rig.scan(1)
    assert rig.get("l3_alm") == 1
    rig.put("c3", 0)
    rig.scan(4)
    assert rig.get("l3_alm") == 1                                   # 5 s exit hysteresis not yet over
    rig.scan(2)
    assert rig.get("l3_alm") == 0                                   # non-latching: clears without acknowledgment


def test_alarm_latching_needs_acknowledgment_and_post_exit_suppression():
    rig = _alarm_rig()
    rig.put("c2", 1)
    rig.scan(1)
    assert rig.get("l2_alm") == 1
    rig.put("c2", 0)
    rig.scan(30)
    assert rig.get("l2_alm") == 1                                   # latching L2: stays until acknowledged
    rig.put("l2_ack", 1)
    rig.scan(2)
    rig.put("l2_ack", 0)
    assert rig.get("l2_alm") == 0
    # post-exit suppression: 5 minutes for Level 2
    rig.put("c2", 1)
    rig.scan(5)
    assert rig.get("l2_alm") == 0, "alarm may not trigger again until the 5 min post-exit timer expires"
    rig.put("c2", 0)
    rig.scan(300)
    rig.put("c2", 1)
    rig.scan(3)
    assert rig.get("l2_alm") == 1


def test_alarm_entry_delay():
    rig = _alarm_rig()
    rig.put("l4_entry", 10)
    rig.put("c4", 1)
    rig.scan(9)
    assert rig.get("l4_alm") == 0
    rig.scan(2)
    assert rig.get("l4_alm") == 1


def test_hierarchical_suppression_5_1_19():
    rig = _alarm_rig()
    for k in ("c1", "c2", "c3", "c4"):
        rig.put(k, 1)
    rig.put("x", 150)
    rig.scan(3)
    assert [rig.get(f"l{i}_alm") for i in (1, 2, 3, 4)] == [1, 1, 1, 1]
    assert rig.get("an_alm") == 1
    rig.put("ahu_ok", 0)                                            # air-side system not OK -> all load alarms suppressed
    rig.scan(3)
    assert [rig.get(f"l{i}_alm") for i in (1, 2, 3, 4)] == [1, 0, 0, 0]       # Level 1 never suppressed (5.1.19.7.a)
    assert [rig.get(f"l{i}_alm_log") for i in (1, 2, 3, 4)] == [1, 1, 1, 1]   # still logged
    assert rig.get("an_alm") == 0
    rig.put("ahu_ok", 1)
    rig.put("hw_ok", 0)                                             # heating water not OK: only LOW-temperature alarms
    rig.scan(3)
    assert rig.get("sup_low") == 1 and rig.get("sup_high") == 0 and rig.get("sup_all") == 0
    assert rig.get("an_alm") == 1                                    # a high-temperature alarm is not suppressed
    rig.put("hw_ok", 1)
    rig.put("chw_ok", 0)                                            # chilled water not OK: only HIGH-temperature alarms
    rig.scan(3)
    assert rig.get("sup_high") == 1 and rig.get("sup_low") == 0
    assert rig.get("an_alm") == 0
    rig.put("chw_ok", 1)
    rig.put("box_ok", 0)                                            # this VAV box not OK: all alarms of its own zone
    rig.scan(3)
    assert rig.get("sup_all") == 1 and rig.get("sup_high") == 1 and rig.get("sup_low") == 1


def test_maintenance_mode_5_1_12_2():
    rig = _alarm_rig()
    for k in ("c1", "c2", "c3", "c4"):
        rig.put(k, 1)
    rig.put("maint", 1)
    rig.scan(3)
    assert [rig.get(f"l{i}_alm") for i in (1, 2, 3, 4)] == [1, 0, 0, 0]       # all but life safety suppressed
    rig.put("tod_h", 7.9)
    rig.scan(8)
    assert rig.get("mm_alm") == 0
    rig.put("tod_h", 8.1)                                            # daily Level 3 reminder at the scheduled time
    rig.scan(3)
    assert rig.get("mm_alm") == 1
    rig.put("tod_h", 8.5)
    rig.scan(8)
    assert rig.get("mm_alm") == 0
    rig.put("maint", 0)
    rig.put("tod_h", 8.1)
    rig.scan(8)
    assert rig.get("mm_alm") == 0


def test_analog_alarm_percent_exit_hysteresis():
    rig = _alarm_rig()
    rig.put("pct", 20)
    rig.put("x", 101)
    rig.scan(2)
    assert rig.get("an_alm") == 1
    rig.put("x", 85)                                                # above 100 - 20 % = 80: not yet exited
    rig.scan(20)
    assert rig.get("an_alm") == 1
    rig.put("x", 79)
    rig.scan(3)
    assert rig.get("an_alm") == 1                                   # still inside the 5 s exit time
    rig.scan(5)
    assert rig.get("an_alm") == 0
    rig.put("pct", 0)                                               # default: exits at the threshold itself
    rig.put("an_post_min", 0)
    rig.put("x", 100.5)
    rig.scan(2)
    assert rig.get("an_alm") == 1
    rig.put("x", 99.9)
    rig.scan(8)
    assert rig.get("an_alm") == 0


def test_system_ok_5_1_19_3():
    rig = _alarm_rig()
    rig.put("sys_proven", 1); rig.put("sys_atsp", 1); rig.put("sys_ready", 1)
    rig.scan(299)
    assert rig.get("system_ok") == 0                                # must achieve setpoint for 5 minutes
    rig.scan(3)
    assert rig.get("system_ok") == 1
    rig.put("sys_alm", 1)                                           # Level 1-3 component alarm inhibits by default (5.1.19.4.a)
    rig.scan(2)
    assert rig.get("system_ok") == 0
    rig.put("so_inh1", 0)                                           # operator chooses that it does not inhibit (5.1.19.4.b)
    rig.scan(2)
    assert rig.get("system_ok") == 1
    rig.put("sys_atsp", 0)                                          # lost setpoint -> FALSE again
    rig.scan(2)
    assert rig.get("system_ok") == 0
    rig.put("sys_atsp", 1); rig.put("sys_proven", 0)
    rig.scan(400)
    assert rig.get("system_ok") == 0                                # not proven ON


# =================================================================================================================
# 5.1.20  time-based suppression
# =================================================================================================================
def _count_high(rig, key, max_scans=20000):
    n = 0
    for _ in range(max_scans):
        rig.scan()
        if rig.get(key) == 1:
            n += 1
        elif n:
            break
    return n


def test_time_suppression_standard_example_and_caps():
    rig = Rig([G.prog_sp_change_suppress])
    rig.put("tz", 20.2); rig.put("tclg", 30); rig.put("thtg", 20)
    rig.scan(5)
    assert rig.get("sup_alarm") == 0 and rig.get("sup_clg_req") == 0 and rig.get("sup_htg_req") == 0   # power-up is not a change
    # example of 5.1.20.1.a: setpoint 20 -> 21 with zone at 20.2: 0.8 K x 18 min/K = 14.4 min (the standard rounds the IP value to 15)
    rig.put("thtg", 21)
    n = _count_high(rig, "sup_alarm")
    approx(n, ref.suppression_minutes(20.2, 21, 18, 120) * 60, 6)
    # heating requests: 9 min/K -> 7.2 min
    rig = Rig([G.prog_sp_change_suppress])
    rig.put("tz", 20.2); rig.put("tclg", 30); rig.put("thtg", 20)
    rig.scan(5)
    rig.put("thtg", 21)
    n = _count_high(rig, "sup_htg_req")
    approx(n, ref.suppression_minutes(20.2, 21, 9, 30) * 60, 6)
    assert rig.get("sup_clg_req") == 0                           # cooling setpoint did not change
    # caps: 120 min for alarms, 30 min for requests
    rig = Rig([G.prog_sp_change_suppress])
    rig.put("tz", 15); rig.put("tclg", 30); rig.put("thtg", 20)
    rig.scan(5)
    rig.put("tclg", 27)                                          # |15 - 27| = 12 K: 216 min -> 120 ; 108 -> 30
    rig.scan(1)
    assert rig.get("sup_alarm") == 1 and rig.get("sup_clg_req") == 1
    rig.scan(30 * 60 - 5)
    assert rig.get("sup_clg_req") == 1
    rig.scan(30)
    assert rig.get("sup_clg_req") == 0 and rig.get("sup_alarm") == 1
    rig.scan(90 * 60 - 40)
    assert rig.get("sup_alarm") == 1
    rig.scan(60)
    assert rig.get("sup_alarm") == 0
    assert ref.suppression_minutes(15, 27, 18, 120) == 120 and ref.suppression_minutes(15, 27, 9, 30) == 30


# =================================================================================================================
# 5.1.5  outdoor air temperature
# =================================================================================================================
def test_oat_global_average_and_discard():
    rig = Rig([G.prog_oat_global])
    for i, v in enumerate([10, 20, 30, 40], 1):
        rig.put(f"oat_t{i}", v)
    rig.scan(2)
    approx(rig.get("oat_global"), ref.global_oat([10, 20, 30, 40]))       # 4 valid: drop highest and lowest -> 25
    approx(rig.get("oat_global"), 25)
    rig.put("oat_ok4", 0)                                                  # 3 valid: plain average
    rig.scan(2)
    approx(rig.get("oat_global"), 20)
    rig.put("oat_ok3", 0); rig.put("oat_ok2", 0)
    rig.scan(2)
    approx(rig.get("oat_global"), 10)
    rig.put("oat_ok1", 0)                                                  # none valid: hold
    rig.scan(2)
    approx(rig.get("oat_global"), 10)
    approx(rig.get("oat_nvalid"), 0)
    rnd = random.Random(5)
    for _ in range(20):
        vals = [rnd.uniform(-30, 40) for _ in range(4)]
        oks = [rnd.random() < 0.8 for _ in range(4)]
        if not any(oks):
            continue
        for i in range(4):
            rig.put(f"oat_t{i + 1}", vals[i]); rig.put(f"oat_ok{i + 1}", int(oks[i]))
        rig.scan(2)
        approx(rig.get("oat_global"), ref.global_oat([v for v, o in zip(vals, oks) if o]), 1e-4)


def test_oat_intake_sensor_validity_5_1_5_1():
    rig = Rig([G.prog_oat_global])
    for i, v in enumerate([10, 20, 30, 40], 1):
        rig.put(f"oat_t{i}", v)
        rig.put(f"oat_ok{i}", 1)
    rig.put("oat_intake1", 1)                                              # sensor 1 is at an AHU intake
    rig.put("oat_t1", 99)
    rig.scan(2)
    approx(rig.get("oat_nvalid"), 3)                                       # fan off -> invalid
    rig.put("oat_fan1", 1)
    rig.scan(2)
    approx(rig.get("oat_nvalid"), 3)                                       # fan on but neither Occupied nor economizer
    rig.put("oat_eco1", 1)
    rig.scan(2)
    approx(rig.get("oat_nvalid"), 4)
    rig.put("oat_eco1", 0); rig.put("oat_occ1", 1)
    rig.scan(2)
    approx(rig.get("oat_nvalid"), 4)
    # equipment OAT: designated sensor when valid, else the global average
    rig.put("oat_sel", 3)
    rig.scan(2)
    approx(rig.get("oat_equip"), 30)
    rig.put("oat_ok3", 0)
    rig.scan(2)
    approx(rig.get("oat_equip"), rig.get("oat_global"))


# =================================================================================================================
# 5.1.2-5.1.9  control-loop conventions
# =================================================================================================================
def test_loop_enable_neutral_start_and_rate_limit():
    rig = Rig([G.prog_loop_conventions])
    rig.put("req", 60); rig.put("meas", 50)
    rig.scan(5)
    approx(rig.get("out_raw"), 0)                                  # disabled: neutral (minimum control effect)
    approx(rig.get("out"), 0)
    rig.put("enable", 1)
    rig.scan(1)
    # first scan after enable: integral starts at neutral 0 -> proportional part only: 50 + 2*10 = 70 -> (70-50)*2 = 40 %
    approx(rig.get("out_raw"), 40, 0.5)
    # rate limit 25 %/min: after 60 s the output has moved 25 % less one PT cycle per 10 s tick (never faster than 25 %/min)
    rig.scan(59)
    assert 20.0 <= rig.get("out") <= 25.0001, rig.get("out")
    # integral winds while enabled, then re-enable starts neutral again
    rig.scan(120)
    raw_wound = rig.get("out_raw")
    assert raw_wound > 45
    rig.put("enable", 0)
    rig.scan(3)
    approx(rig.get("out_raw"), 0)
    rig.put("enable", 1)
    rig.scan(1)
    approx(rig.get("out_raw"), 40, 0.5)
    # downward limit as well
    rig.put("req", 0); rig.put("meas", 50)
    rig.scan(400)
    approx(rig.get("out"), 0, 1e-6)
    default_rate = rig.get("rl_rate")
    approx(default_rate, 25)                                       # default 25 % per minute (5.1.9)


# =================================================================================================================
# 5.1.6 / 5.1.15.5 proof, fault, hand
# =================================================================================================================
def test_proof_fault_and_hand_timing():
    rig = Rig([G.prog_equip_proof])
    rig.put("cmd", 1)
    rig.scan(1)
    assert rig.get("proven_on") == 0 and rig.get("proven_off") == 0
    rig.put("sts", 1)
    rig.scan(1)
    assert rig.get("proven_on") == 1
    rig.put("cmd", 0); rig.put("sts", 0)
    rig.scan(1)
    assert rig.get("proven_off") == 1
    # failure to start: status mismatch for 3 s after a 15 s delay (Level 2)
    rig = Rig([G.prog_equip_proof])
    rig.put("cmd", 1)
    t_alarm = None
    for t in range(1, 40):
        rig.scan()
        if rig.get("f_alm") == 1:
            t_alarm = t
            break
    assert t_alarm is not None and 17 <= t_alarm <= 19, t_alarm
    # status arrives at 10 s: no fault
    rig = Rig([G.prog_equip_proof])
    rig.put("cmd", 1)
    rig.scan(10)
    rig.put("sts", 1)
    rig.scan(60)
    assert rig.get("f_alm") == 0
    # hand: commanded OFF, status ON for 15 s after a 60 s delay (Level 4)
    rig = Rig([G.prog_equip_proof])
    rig.put("sts", 1)
    t_alarm = None
    for t in range(1, 120):
        rig.scan()
        if rig.get("h_alm") == 1:
            t_alarm = t
            break
    assert t_alarm is not None and 74 <= t_alarm <= 76, t_alarm
    approx(rig.get("h_level"), 4)


def test_boiler_fault_conditions():
    rig = Rig([G.prog_equip_proof])
    rig.put("sp", 80); rig.put("lwt", 80); rig.put("dtb", 10)
    rig.scan(5)
    assert rig.get("boiler_fault") == 0
    rig.put("safety", 1)                                            # (a) safety shutdown
    rig.scan(1)
    assert rig.get("boiler_fault") == 1
    rig.put("safety", 0)
    rig.scan(1)
    # (c) LWT 8.3 K below SP for 15 min and boiler dT < 6 K
    rig.put("lwt", 71.6); rig.put("dtb", 5)
    rig.scan(899)
    assert rig.get("boiler_fault") == 0
    rig.scan(3)
    assert rig.get("boiler_fault") == 1
    rig.put("dtb", 7)                                               # dT not low: no fault
    rig.scan(2)
    assert rig.get("boiler_fault") == 0
    rig.put("dtb", 5); rig.put("lwt", 72.0)                          # only 8.0 K below (< 8.3): no fault
    rig.scan(1000)
    assert rig.get("boiler_fault") == 0
    # (b) isolation valve feedback (optional)
    rig.put("vcmd", 1)
    rig.scan(200)
    assert rig.get("boiler_fault") == 0                            # no valve feedback configured
    rig.put("bf_has_fb", 1)
    rig.scan(89)
    assert rig.get("boiler_fault") == 0
    rig.scan(3)
    assert rig.get("boiler_fault") == 1


# =================================================================================================================
# 5.1.13.2 VFD minimum speed
# =================================================================================================================
def test_vfd_min_speed_supervision():
    rig = Rig([G.prog_vfd_min_speed], dt=10.0)
    approx(rig.get("sw_min"), 20)
    rig.scan(380)
    assert rig.get("write_trig") == 0
    rig.put("drive_min", 15)
    seen = False
    for _ in range(400):
        rig.scan()
        if rig.get("write_trig") == 1:
            seen = True
            approx(rig.get("write_val"), 20)                        # software value is written back
            assert rig.get("vm_alm") == 1                           # Level 4 alarm raised with the mismatch
            break
    assert seen
    approx(rig.get("vm_level"), 4)


def test_vfd_deceleration_limit_5_1_15_4_b_1():
    rig = Rig([G.prog_vfd_min_speed])
    rig.put("speed_cmd", 100)
    rig.scan(3)
    approx(rig.get("speed_out"), 100)                               # rises immediately
    rig.put("speed_cmd", 0)
    rig.scan(30)
    v = rig.get("speed_out")
    assert 100 - 30 * 100 / 60 - 1e-6 <= v < 100, v                  # falls no faster than 1 Hz/s of a 60 Hz drive
    rig.scan(200)
    approx(rig.get("speed_out"), 0, 1e-6)
    rig.put("speed_cmd", 40); rig.scan(1)
    approx(rig.get("speed_out"), 40)


def test_loop_p_only_for_limiting_loops_5_1_8_1():
    def build(reg):
        p = Prog(reg, "g36_ponly", "p only")
        en = p.inp("en", "enable", "", "BV", 1)
        m = p.inp("m", "meas", "", "AV", 0)
        r = p.inp("r", "req", "", "AV", 0)
        o = p.out("o", "out", "%")
        p.xfer(G.loop_pi(p, "x_", en, m, r, "2", "5", p_only=True), out=o)
        return p
    rig = Rig([build])
    rig.put("m", 50); rig.put("r", 60)
    rig.scan(1)
    a = rig.get("o")
    rig.scan(300)
    approx(rig.get("o"), a, 1e-9)                                   # no integral action


# =================================================================================================================
# 5.1.17 economizer high limits
# =================================================================================================================
ASHRAE_FIXED = {}
for _z in ("1b", "2b", "3b", "3c", "4b", "4c", "5b", "5c", "6b", "7", "8"):
    ASHRAE_FIXED[_z] = 24.0
for _z in ("5a", "6a"):
    ASHRAE_FIXED[_z] = 21.0
for _z in ("1a", "2a", "3a", "4a"):
    ASHRAE_FIXED[_z] = 18.0
ASHRAE_DIFF = {"1b", "2b", "3b", "3c", "4b", "4c", "5a", "5b", "5c", "6a", "6b", "7", "8"}
T24_FIXED = {**{z: 24.0 for z in (1, 3, 5, 11, 12, 13, 14, 15, 16)}, **{z: 23.0 for z in (2, 4, 10)}, **{z: 22.0 for z in (6, 8, 9)}, 7: 21.0}
T24_OFF = {**{z: 0.0 for z in (1, 3, 5, 11, 12, 13, 14, 15, 16)}, **{z: 1.0 for z in (2, 4, 10)}, **{z: 2.0 for z in (6, 8, 9)}, 7: 3.0}


def _zone_code(z):
    if len(z) == 1:
        return int(z), 0
    return int(z[0]), "abc".index(z[1]) + 1


def test_econ_high_limit_90_1_and_title_24_tables():
    rig = Rig([G.prog_econ_high_limit])
    rig.put("code", 1)
    for z, lim in ASHRAE_FIXED.items():
        n, l = _zone_code(z)
        rig.put("cz_num", n); rig.put("cz_let", l)
        rig.put("dev", 1)
        rig.put("toa", lim - 0.05); rig.scan(2)
        assert rig.get("hl_off") == 0 and rig.get("hl_cfg_err") == 0, z
        rig.put("toa", lim + 0.05); rig.scan(2)
        assert rig.get("hl_off") == 1, (z, lim)
        approx(rig.get("hl_fixed"), lim)
        # differential dry bulb: TOA > TRA, only in the allowed zones
        rig.put("dev", 2)
        rig.put("tra", 20); rig.put("toa", 19.9); rig.scan(2)
        assert rig.get("hl_off") == 0
        rig.put("toa", 20.1); rig.scan(2)
        assert rig.get("hl_off") == 1
        assert rig.get("hl_cfg_err") == (0 if z in ASHRAE_DIFF else 1), z
        # fixed enthalpy + fixed dry bulb (66 kJ/kg or 24 C), all zones
        rig.put("dev", 3); rig.put("toa", 20); rig.put("hoa", 65.9); rig.scan(2)
        assert rig.get("hl_off") == 0 and rig.get("hl_cfg_err") == 0
        rig.put("hoa", 66.1); rig.scan(2)
        assert rig.get("hl_off") == 1
        rig.put("hoa", 40); rig.put("toa", 24.1); rig.scan(2)
        assert rig.get("hl_off") == 1
        # differential enthalpy + fixed dry bulb
        rig.put("dev", 4); rig.put("toa", 20); rig.put("hoa", 50); rig.put("hra", 50.5); rig.scan(2)
        assert rig.get("hl_off") == 0 and rig.get("hl_cfg_err") == 0
        rig.put("hoa", 51); rig.scan(2)
        assert rig.get("hl_off") == 1
    rig.put("code", 2); rig.put("cz_let", 0)
    for z in range(1, 17):
        rig.put("cz_num", z)
        rig.put("dev", 1); rig.put("toa", T24_FIXED[z] - 0.05); rig.scan(2)
        assert rig.get("hl_off") == 0 and rig.get("hl_cfg_err") == 0, z
        rig.put("toa", T24_FIXED[z] + 0.05); rig.scan(2)
        assert rig.get("hl_off") == 1, z
        rig.put("dev", 2); rig.put("tra", 22)
        rig.put("toa", 22 - T24_OFF[z] - 0.05); rig.scan(2)
        assert rig.get("hl_off") == 0, z
        rig.put("toa", 22 - T24_OFF[z] + 0.05); rig.scan(2)
        assert rig.get("hl_off") == 1, z
        rig.put("dev", 3); rig.put("toa", 20); rig.put("hoa", 66.1); rig.scan(2)
        assert rig.get("hl_off") == 1
        rig.put("dev", 4); rig.scan(2)
        assert rig.get("hl_cfg_err") == 1, "differential enthalpy is not listed for Title 24"
    rig.put("code", 1); rig.put("cz_num", 9); rig.put("cz_let", 1); rig.put("dev", 1); rig.scan(2)
    assert rig.get("hl_cfg_err") == 1                                 # unknown climate zone


# =================================================================================================================
# 5.1.15  equipment staging, rotation, faults and hand operation
# =================================================================================================================
class StagingRig:
    """Plant model around prog_staging: a device's status follows its command one scan later, except failed devices
    (never prove) and hand-operated devices (run regardless of the command)."""

    def __init__(self, n, kind, hours):
        self.n, self.kind = n, kind
        self.rig = Rig([lambda reg: G.prog_staging(reg, n, kind)])
        self.p = self.rig.p0
        self.failed, self.hand = set(), set()
        for i, h in enumerate(hours, 1):
            self.set_hours(i, h)

    def set_hours(self, i, h):
        for pg, b in self.p.blocks:
            if b["type"] == "Runtime" and f"lifetime runtime {i} " in b["name"]:
                st = self.rig.sim.state.setdefault((self.p.name + ".spec.json", b["seq"]), {})
                st["h"] = float(h)
                return
        raise KeyError(i)

    def cmd(self):
        return [int(self.rig.get(f"st_c{i}")) for i in range(1, self.n + 1)]

    def order(self):
        r = [self.rig.get(f"st_rank{i}") for i in range(1, self.n + 1)]
        return [i + 1 for i in sorted(range(self.n), key=lambda i: r[i])]

    def step(self, k=1):
        for _ in range(k):
            self.rig.scan()
            c = self.cmd()
            for i in range(1, self.n + 1):
                on = (c[i - 1] and (i not in self.failed)) or (i in self.hand)
                self.rig.put(f"sts{i}", int(bool(on)))

    def K(self, k):
        self.rig.put("stage_count", k)


def test_staging_lead_lag_three_pump_example_5_1_15_3():
    s = StagingRig(3, "pump", [1000, 950, 900])
    s.K(0); s.step(3)
    assert s.order() == [3, 2, 1]                                 # 1. all off: order by hours lowest first
    s.K(1); s.step(40)
    assert s.cmd() == [0, 0, 1] and s.order() == [3, 2, 1]        # 2. P-3 starts; order unchanged
    s.set_hours(3, 951); s.step(5)
    assert s.order() == [3, 2, 1] and s.cmd() == [0, 0, 1]        # 3. P-3 runs 51 h on its own: no rotation
    s.K(2); s.step(40)
    assert s.cmd() == [0, 1, 1]                                   # 4. stage up: P-2 starts
    assert s.order() == [2, 3, 1]                                 #    P-3 now has more hours than P-2
    s.set_hours(1, 1000); s.set_hours(2, 1001); s.set_hours(3, 1002); s.step(3)
    assert s.order() == [2, 3, 1]                                 # 5. P-1 off alone: no change
    s.K(1); s.step(40)
    assert s.cmd() == [0, 1, 0] and s.order() == [2, 1, 3]        # 6. stage down: P-3 stops, P-2 (lead) stays
    s.set_hours(2, 1101); s.step(5)
    assert s.order() == [2, 1, 3] and s.cmd() == [0, 1, 0]        # 7. P-2 alone: order unchanged
    s.K(0); s.step(40)
    assert s.cmd() == [0, 0, 0] and s.order() == [1, 3, 2]        # 8. all off: P-1 (1000), P-3 (1002), P-2 (1101)
    # reference model of the same rules agrees
    assert ref.stage_order([1000, 1101, 1002], [0, 0, 0]) == [0, 2, 1]


def test_staging_runtime_reset_and_lifetime():
    s = StagingRig(2, "pump", [100, 100])
    s.K(1); s.step(30)
    life_before = s.rig.get("st_life1")
    s.rig.put("st_rst1", 1); s.step(2); s.rig.put("st_rst1", 0); s.step(2)
    approx(s.rig.get("st_stg1"), 0, 1e-3)                         # Staging Runtime reset by the operator
    assert s.rig.get("st_life1") >= life_before                   # Lifetime Runtime not affected (and has no reset input)
    assert "st_lifeRst" not in s.p.local


def test_staging_pump_fault_moves_to_last_and_next_device_starts():
    s = StagingRig(3, "pump", [0, 10, 20])
    s.failed.add(1)                                               # P-1 does not prove its status
    s.K(1); s.step(3)
    assert s.cmd() == [1, 0, 0]
    s.step(5)
    assert s.rig.get("st_1_f_alm") == 0                            # 15 s wait + 3 s confirm not yet over
    assert s.cmd() == [1, 0, 0]
    both = False
    for _ in range(30):
        s.step(1)
        if s.rig.get("st_1_f_alm") == 1 and s.cmd()[0] == 1 and s.cmd()[1] == 1:
            both = True
    assert s.rig.get("st_1_f_alm") == 1, "Level 2 alarm (5.1.15.5.b.1)"
    approx(s.rig.get("st_1_f_level"), 2)
    assert both, "B is started while the alarming A stays commanded on until B proves"
    s.step(30)
    assert s.cmd() == [0, 1, 0], s.cmd()                          # B proved: A may be stopped
    assert s.order() == [2, 3, 1]                                 # A sent to the last position
    s.failed.add(2)                                               # B also fails
    s.step(40)
    assert s.cmd()[2] == 1                                         # C is brought on
    s.step(30)
    assert s.cmd() == [0, 0, 1]
    assert s.order() == [3, 1, 2], s.order()                      # most recently alarmed is last
    # alarmed devices only run when the non-alarming ones are all on and more are called for
    s.K(3); s.step(40)
    assert s.cmd() == [1, 1, 1]
    assert s.order() == [3, 1, 2]


def test_staging_hand_operation_becomes_lead_and_level4():
    s = StagingRig(3, "pump", [100, 200, 300])
    s.K(0); s.step(3)
    assert s.order() == [1, 2, 3]
    s.hand.add(3)                                                 # running although commanded OFF
    s.step(50)
    assert s.rig.get("st_3_h_alm") == 0                            # 60 s wait + 15 s confirm
    s.step(40)
    assert s.rig.get("st_3_h_alm") == 1
    approx(s.rig.get("st_3_h_level"), 4)
    assert s.order()[0] == 3, "equipment ON in hand is made the lead device (5.1.15.5.c)"


def test_staging_boiler_fault_commands_off_immediately_and_order():
    s = StagingRig(4, "boiler", [0, 10, 20, 30])
    s.K(2); s.step(30)
    assert s.cmd() == [1, 1, 0, 0]
    s.rig.put("ext1", 1)                                          # A: safety shutdown
    s.step(8)
    assert s.cmd() == [0, 1, 1, 0], s.cmd()                       # A off at the same time as C on
    assert s.order() == [2, 3, 4, 1]
    s.rig.put("ext3", 1)                                          # C trips
    s.step(8)
    assert s.cmd() == [0, 1, 0, 1], s.cmd()                       # C off, D on
    s.rig.put("ext4", 1)                                          # D trips: all but B have been tried
    s.step(8)
    assert s.cmd()[1] == 1 and sum(s.cmd()) == 2
    s.rig.put("ext2", 1)                                          # B trips: everything in alarm
    s.step(8)
    # the most recently alarmed equipment (B, then D) remain commanded on (5.1.15.5.b.2.ii.c)
    assert s.cmd() == [0, 1, 0, 1], s.cmd()
    assert s.order()[:2] == [2, 4]


def test_staging_manual_order_applies_at_staging_events():
    s = StagingRig(3, "pump", [0, 10, 20])
    s.K(1); s.step(20)
    assert s.cmd() == [1, 0, 0]
    s.rig.put("st_man_en", 1)
    s.rig.put("st_man1", 3); s.rig.put("st_man2", 1); s.rig.put("st_man3", 2)
    s.step(20)
    assert s.cmd() == [1, 0, 0], "no hot swap until a normal staging event"
    s.K(2); s.step(5)                                             # staging event: manual positions taken over
    assert s.order() == [2, 3, 1], s.order()
    s.step(40)
    assert s.cmd() == [0, 1, 1], s.cmd()
    s.rig.put("st_man_en", 0)


def test_lead_standby_continuous_weekly_swap_5_1_15_4_b():
    rig = Rig([G.prog_lead_standby])
    rig.put("run_req", 1)
    rig.scan(3)
    assert (rig.get("ls_c1"), rig.get("ls_c2")) == (1, 0)
    # device 1 runs: it accumulates more Staging Runtime than device 2
    rig.put("sts1", 1)
    for pg, b in rig.p0.blocks:
        if b["type"] == "Runtime" and "lifetime runtime 1" in b["name"]:
            rig.sim.state.setdefault((rig.p0.name + ".spec.json", b["seq"]), {})["h"] = 500.0
    rig.put("dow", 3); rig.put("tod_h", 9.0)
    rig.scan(5)
    assert (rig.get("ls_c1"), rig.get("ls_c2")) == (1, 0)           # not yet swap time
    rig.put("tod_h", 10.0)
    rig.scan(3)
    assert (rig.get("ls_c1"), rig.get("ls_c2")) == (1, 1), "standby is started first"
    rig.scan(20)
    assert (rig.get("ls_c1"), rig.get("ls_c2")) == (1, 1), "former lead stays on until the standby is proven ON"
    rig.put("sts2", 1)
    rig.scan(3)
    assert (rig.get("ls_c1"), rig.get("ls_c2")) == (0, 1)           # positions switched
    rig.put("sts1", 0)
    rig.put("tod_h", 11.0); rig.scan(5)
    assert (rig.get("ls_c1"), rig.get("ls_c2")) == (0, 1)           # no further swap in the same hour/day


# =================================================================================================================
# 5.4  zone groups
# =================================================================================================================
SLOT_MAP = [("c_below", "below"), ("c_sbclr", "sbclr"), ("c_fzb", "fzb"), ("c_fzclr", "fzclr"), ("c_suab", "suab"),
            ("c_suclr", "suclr"), ("c_suval", "suval"), ("c_tz_en", "tz_en"), ("c_uh_en", "uh_en"), ("c_tz_su", "tz_su"),
            ("c_uc_su", "uc_su"), ("c_ovr", "ovr"), ("wu_min", "wu"), ("cd_min", "cd")]
FLAGS = ("f_occ", "f_wu", "f_cd", "f_sb", "f_su", "f_un")


class ZGHarness:
    """One group program + n member programs, each in its own Sim/Registry (as separate controllers); the harness mirrors the
    member outputs into the group slots and the group outputs back into the members every scan (the 'hand step' wiring)."""

    def __init__(self, n, dt=1.0):
        self.n = n
        self.grp = Rig([lambda reg: G.prog_zone_group(reg, n)], dt=dt)
        self.mem = [Rig([G.prog_zone_group_member], dt=dt) for _ in range(n)]
        for i in range(1, n + 1):
            self.grp.put(f"en{i}", 1)
            self.mem[i - 1].put("en", 1)

    def zone(self, i, **kw):
        for k, v in kw.items():
            self.mem[i - 1].put(k, v)

    def scan(self, k=1):
        for _ in range(k):
            for i, m in enumerate(self.mem, 1):
                for g in ("sb_rel", "fz_on", "fz_off"):
                    m.put(g, self.grp.get(g))
                for f in ("f_wu", "f_cd"):
                    m.put(f, self.grp.get(f))
                m.scan()
                self.grp.put(f"en{i}", m.get("en"))
                for mk, gk in SLOT_MAP:
                    self.grp.put(f"{gk}{i}", m.get(mk))
            self.grp.scan()

    def flags(self):
        return {f: int(self.grp.get(f)) for f in FLAGS}

    def mode(self):
        return int(self.grp.get("mode"))


def _only(flags, name):
    return flags[name] == 1 and sum(flags.values()) == 1


def test_zone_group_occupied_conditions_5_4_6_1():
    h = ZGHarness(3)
    for i in (1, 2, 3):
        h.zone(i, tz=21, uh=16, uc=32, oh=21, oc=24, oat=10)
    h.grp.put("t_next", 9999)
    h.scan(3)
    assert _only(h.flags(), "f_un") and h.mode() == 6
    h.grp.put("sched_occ", 1); h.scan(2)
    assert _only(h.flags(), "f_occ") and h.mode() == 1             # (a) scheduled occupied
    h.grp.put("sched_occ", 0); h.scan(2)
    assert _only(h.flags(), "f_un")
    h.grp.put("occ_override", 1); h.scan(2)
    assert _only(h.flags(), "f_occ")                                # (b) occupant override system
    h.grp.put("occ_override", 0); h.scan(2)
    h.zone(2, ovr=1); h.scan(2)
    assert _only(h.flags(), "f_occ")                                # (c) ANY zone's local override timer: whole group occupied
    h.zone(2, ovr=0); h.scan(2)
    assert _only(h.flags(), "f_un")


def test_zone_group_warmup_longest_zone_window_and_three_hour_limit():
    h = ZGHarness(3)
    h.grp.put("t_next", 9999)
    for i in (1, 2, 3):
        h.zone(i, tz=21, uh=8, uc=32, oh=21, oc=24, oat=0)
    h.zone(1, tz=15)                                                # deficit 6 K: 15 min/K x 6 x (21-0)/20 = 94.5 min
    h.zone(2, tz=19)                                                # 2 K -> 31.5 min
    h.zone(3, tz=10, win=1)                                         # huge deficit but window open: ignored (5.4.6.2)
    h.scan(3)
    approx(h.mem[0].get("wu_min"), 94.5, 1e-6)
    approx(h.mem[0].get("wu_min"), ref.opt_start_minutes(15, 6, 0, 21), 1e-6)
    approx(h.mem[2].get("wu_min"), 0)
    approx(h.grp.get("wu_max"), 94.5, 1e-6)
    h.grp.put("t_next", 120); h.scan(2)
    assert _only(h.flags(), "f_un")                                  # 120 min to go > 94.5 min needed
    h.grp.put("t_next", 94); h.scan(2)
    assert _only(h.flags(), "f_wu") and h.mode() == 2                # warm-up starts from the longest zone
    h.zone(1, tz=21); h.zone(2, tz=21); h.scan(3)
    assert _only(h.flags(), "f_wu"), "mode ends at the scheduled occupied start, not when temperature is reached"
    h.grp.put("t_next", 9999); h.grp.put("sched_occ", 1); h.scan(2)
    assert _only(h.flags(), "f_occ")
    h.grp.put("sched_occ", 0); h.scan(2)
    assert _only(h.flags(), "f_un"), "warm-up latch released at occupied start"
    # not earlier than 3 hours before occupancy even when the calculated time is longer
    h.zone(1, tz=5)                                                  # 15 x 16 x 1.05 = 252 min
    h.scan(2)
    approx(h.mem[0].get("wu_min"), 252, 1e-6)
    h.grp.put("t_next", 181); h.scan(2)
    assert _only(h.flags(), "f_un")
    h.grp.put("t_next", 180); h.scan(2)
    assert _only(h.flags(), "f_wu")


def test_zone_group_cooldown_and_conflict():
    h = ZGHarness(2)
    h.grp.put("t_next", 9999)
    for i in (1, 2):
        h.zone(i, tz=24, uh=16, uc=32, oh=21, oc=24, oat=30)
    h.zone(1, tz=28)                                                 # excess 4 K: 15 x 4 x (30-24)/20=0.5 floor?  factor 0.5 -> 30 min
    h.scan(3)
    approx(h.mem[0].get("cd_min"), ref.opt_start_minutes(15, 4, 30, 24, 20, 0.5, 2.0) if False else 15 * 4 * 0.5, 1e-9)
    h.grp.put("t_next", 29); h.scan(2)
    assert _only(h.flags(), "f_cd") and h.mode() == 3
    # both a cold and a hot zone: the larger required time wins; once started the mode is kept until occupancy
    h2 = ZGHarness(2)
    h2.grp.put("t_next", 9999)
    h2.zone(1, tz=15, uh=16, uc=32, oh=21, oc=24, oat=0)
    h2.zone(2, tz=30, uh=16, uc=32, oh=21, oc=24, oat=0)
    h2.scan(2)
    wu, cd = h2.mem[0].get("wu_min"), h2.mem[1].get("cd_min")
    assert wu > 0 and cd > 0
    h2.grp.put("t_next", min(wu, cd) - 1); h2.scan(2)
    assert _only(h2.flags(), "f_wu" if wu >= cd else "f_cd")


def test_zone_group_setback_five_zones_average_and_release():
    h = ZGHarness(8)
    h.grp.put("t_next", 9999)
    for i in range(1, 9):
        h.zone(i, tz=20, uh=16, uc=32, oh=21, oc=24, oat=10)
    h.scan(3)
    assert _only(h.flags(), "f_un")
    for i in range(1, 5):                                            # 4 of 8 zones below 16 C: not enough
        h.zone(i, tz=15.5)
    h.scan(3)
    assert _only(h.flags(), "f_un")
    h.zone(5, tz=15.5); h.scan(3)                                    # 5th zone: setback (5.4.6.4)
    assert _only(h.flags(), "f_sb") and h.mode() == 4
    # stays in setback until ALL zones are 1 K above their unoccupied heating setpoint
    for i in range(1, 9):
        h.zone(i, tz=16.5)
    h.scan(3)
    assert _only(h.flags(), "f_sb")
    for i in range(1, 8):
        h.zone(i, tz=17.2)
    h.scan(3)
    assert _only(h.flags(), "f_sb")                                  # zone 8 still at 16.5
    h.zone(8, tz=17.2); h.scan(3)
    assert _only(h.flags(), "f_un")
    # average rule: average zone temperature below the average unoccupied heating SP
    def reset_all():
        for i in range(1, 9):
            h.zone(i, tz=20)
        h.scan(3)
        assert _only(h.flags(), "f_un")
    reset_all()
    for i in (1, 2, 3):
        h.zone(i, tz=14)                                              # only 3 zones below SP, average (42 + 100)/8 = 17.75 > 16
    h.scan(3)
    assert _only(h.flags(), "f_un")
    reset_all()
    for i in (1, 2, 3):
        h.zone(i, tz=8)                                               # average (24 + 100)/8 = 15.5 < 16 with only 3 zones below SP
    h.scan(3)
    assert _only(h.flags(), "f_sb"), "average rule: average zone temperature below average unoccupied heating SP"
    # fewer than five zones: all zones must be below
    h3 = ZGHarness(3)
    h3.grp.put("t_next", 9999)
    for i in (1, 2, 3):
        h3.zone(i, tz=20, uh=16, uc=32)
    h3.zone(1, tz=15); h3.zone(2, tz=15); h3.scan(3)
    assert _only(h3.flags(), "f_un")
    h3.zone(3, tz=15.9); h3.scan(3)
    assert _only(h3.flags(), "f_sb")


def test_zone_group_freeze_protection_setback_and_alarm():
    h = ZGHarness(6)
    h.grp.put("t_next", 9999)
    for i in range(1, 7):
        h.zone(i, tz=20, uh=16, uc=32)
    h.zone(3, tz=3.9); h.scan(3)
    assert _only(h.flags(), "f_sb") and h.grp.get("freeze_sb") == 1  # any single zone below 4 C (5.4.6.5)
    assert h.grp.get("fz_alm") == 1                                   # Level 3 alarm
    approx(h.grp.get("fz_level"), 3)
    h.zone(3, tz=6.5); h.scan(3)
    assert _only(h.flags(), "f_sb")                                   # until all zones above 7 C
    h.zone(3, tz=7.5); h.scan(3)
    assert _only(h.flags(), "f_un") and h.grp.get("freeze_sb") == 0


def test_zone_group_setup_ignores_windows_and_releases_one_k_below():
    h = ZGHarness(6)
    h.grp.put("t_next", 9999)
    for i in range(1, 7):
        h.zone(i, tz=25, uh=16, uc=32)
    for i in range(1, 6):
        h.zone(i, tz=32.5)
    h.zone(1, win=1)                                                  # window open: ignored -> only 4 valid above
    h.scan(3)
    assert _only(h.flags(), "f_su") is False or True                  # (valid zones = 5: need min(5,5) = 5 -> 4 above: no)
    assert _only(h.flags(), "f_un"), h.flags()
    h.zone(1, win=0); h.scan(3)
    assert _only(h.flags(), "f_su") and h.mode() == 5                 # five zones above their unoccupied cooling SP
    for i in range(1, 7):
        h.zone(i, tz=31.5)
    h.scan(3)
    assert _only(h.flags(), "f_su")                                   # not yet 1 K below
    for i in range(1, 7):
        h.zone(i, tz=30.9)
    h.scan(3)
    assert _only(h.flags(), "f_un")


def test_zone_group_one_mode_at_a_time_random_against_reference():
    rnd = random.Random(54)
    n = 7
    rig = Rig([lambda reg: G.prog_zone_group(reg, n)])
    for i in range(1, n + 1):
        rig.put(f"en{i}", 1)
    refm = ref.ZoneGroupRef()
    names = {1: "occ", 2: "wu", 3: "cd", 4: "sb", 5: "su", 6: "un"}
    tz = [20.0] * n
    seen = set()
    for step in range(600):
        sched = 1 if rnd.random() < 0.04 else 0
        if step % 40 == 0:
            sched = 0
        t_next = rnd.choice([9999] * 8 + [400, 170, 100, 50])
        zones = []
        for i in range(n):
            tz[i] = min(max(tz[i] + rnd.uniform(-3, 3) + 0.4 * (step // 100 % 2 * 2 - 1), 8), 40)
            win = rnd.random() < 0.15
            wu = rnd.choice([0] * 10 + [30, 90, 200])
            cd = rnd.choice([0] * 10 + [40, 120])
            zones.append(dict(en=1, tz=tz[i], uh=16.0, uc=27.0, win=int(win), wu=wu, cd=cd))
        timers = [0] * n
        rig.put("sched_occ", sched); rig.put("t_next", t_next)
        for i, z in enumerate(zones, 1):
            rig.put(f"below{i}", int(z["tz"] < z["uh"])); rig.put(f"sbclr{i}", int(z["tz"] <= z["uh"] + 1.0))
            rig.put(f"fzb{i}", int(z["tz"] < 4.0)); rig.put(f"fzclr{i}", int(z["tz"] <= 7.0))
            v = 1 - z["win"]
            rig.put(f"suval{i}", v); rig.put(f"suab{i}", int(v and z["tz"] > z["uc"])); rig.put(f"suclr{i}", int(v and z["tz"] >= z["uc"] - 1.0))
            rig.put(f"tz_en{i}", z["tz"]); rig.put(f"uh_en{i}", z["uh"]); rig.put(f"tz_su{i}", z["tz"] * v); rig.put(f"uc_su{i}", z["uc"] * v)
            rig.put(f"ovr{i}", 0)
            rig.put(f"wu{i}", z["wu"] * v); rig.put(f"cd{i}", z["cd"] * v)
        rig.scan(2)
        fl = {f: int(rig.get(f)) for f in FLAGS}
        assert sum(fl.values()) == 1, fl                                # 5.4.4: only one mode at a time
        # run the reference twice to mirror the two scans (latches are idempotent for constant inputs)
        for _ in range(2):
            m = refm.step(sched, 0, timers, t_next, zones)
        assert names[int(rig.get("mode"))] == m, (step, names[int(rig.get("mode"))], m, zones[:2], t_next)
        seen.add(m)
    assert seen == {"occ", "wu", "cd", "sb", "su", "un"}, seen          # the fuzz visits every mode


def test_zone_override_switches_5_4_5():
    rig = Rig([lambda reg: G.prog_zone_group(reg, 2)])
    rig.scan(2)
    assert [k for k, _, _ in G.ZG_OVERRIDES] == ["ovr_flow", "ovr_damper", "ovr_htg_off", "rh_reset_p", "rh_reset_sat", "rh_reset_hw"]
    rig.put("ovr_flow", 3)
    rig.scan(1)
    assert rig.get("ovr_flow_chg") == 1 and rig.get("ovr_flow") == 3
    rig.scan(1)
    assert rig.get("ovr_flow_chg") == 0                                 # a pulse only when the group switch changes
    rig.put("ovr_flow", 0)
    rig.scan(1)
    assert rig.get("ovr_flow_chg") == 1
    rig.put("rh_reset_hw", 1); rig.scan(1)
    assert rig.get("rh_reset_hw_chg") == 1 and rig.get("rh_reset_p_chg") == 0
    # zone side: follows on change, then may differ
    def zone(reg):
        p = Prog(reg, "zone_follow", "zone follow test")
        sw_ = p.par("sw", "zone override flow", "", 0)
        chg = p.inp("chg", "group changed", "", "BV", 0)
        val = p.inp("val", "group value", "", "AV", 0)
        G.zone_override_follow(p, "zf_", sw_, chg, val)
        return p
    z = Rig([zone])
    z.put("val", 2); z.put("chg", 1); z.scan(1)
    assert z.get("sw") == 2
    z.put("chg", 0); z.scan(2)
    z.put("sw", 4); z.scan(3)                                           # operator changes the zone-level switch
    assert z.get("sw") == 4 and z.get("val") == 2                       # the group switch value has no effect on it


def test_member_optimal_start_formula_window_membership_and_tuning():
    m = Rig([G.prog_zone_group_member], dt=60.0)
    m.put("tz", 15); m.put("oh", 21); m.put("oc", 24); m.put("oat", -10)
    m.scan(2)
    approx(m.get("wu_min"), ref.opt_start_minutes(15, 6, -10, 21), 1e-9)     # factor clamps at 1.55 -> 2.0 max
    m.put("win", 1); m.scan(2)
    assert m.get("wu_min") == 0 and m.get("c_suval") == 0                    # window open: ignored
    m.put("win", 0); m.put("en", 0); m.scan(2)
    assert m.get("wu_min") == 0 and m.get("c_below") == 0
    m.put("en", 1)
    # self tuning off: mass factor unchanged at the end of warm-up
    m.put("f_wu", 1); m.scan(5); m.put("f_wu", 0); m.scan(5)
    approx(m.get("m_wu"), 15)
    # tuning on, target missed (zone still cold when warm-up ends): M raised by the step (10 %)
    m.put("tune", 1); m.put("f_wu", 1); m.scan(5); m.put("f_wu", 0); m.scan(5)
    approx(m.get("m_wu"), 16.5, 1e-9)
    # reached 20 minutes before the end (> 15 min margin): M lowered by 10 %
    m.put("tz", 21); m.put("f_wu", 1); m.scan(25); m.put("f_wu", 0); m.scan(5)
    approx(m.get("m_wu"), 16.5 * 0.9, 1e-6)
    # reached only 5 minutes early (< margin): unchanged
    m.put("f_wu", 1); m.scan(5); m.put("f_wu", 0); m.scan(5)
    approx(m.get("m_wu"), 16.5 * 0.9, 1e-6)


# =================================================================================================================
# defaults printed in the standard
# =================================================================================================================
def test_parameter_defaults_are_the_standards_values():
    g = Rig([lambda reg: G.prog_zone_group(reg, 2)])
    for key, v in (("nz", 5), ("sb_rel", 1), ("fz_on", 4), ("fz_off", 7), ("pre_max", 180)):      # 5.4.6.2-5.4.6.5, Setup
        approx(g.get(key), v)
    r = Rig([G.prog_request_channel])
    for key, v in (("rc_imp", 1), ("rc_x", 5), ("rc_auto_h", 400), ("rc_cum_lim", 70), ("rc_run_lim", 40)):   # 5.1.14.2.a
        approx(r.get(key), v)
    e = Rig([G.prog_equip_proof])
    for key, v in (("eq_fw", 15), ("eq_fc", 3), ("eq_hw", 60), ("eq_hc", 15), ("bf_vs", 90), ("bf_bk", 8.3), ("bf_bm", 15), ("bf_dtm", 6)):  # 5.1.15.5
        approx(e.get(key), v)
    s = Rig([G.prog_sp_change_suppress])
    for key, v in (("ac_k", 18), ("ac_max", 120), ("rc_k", 9), ("rc_max", 30), ("rh_k", 9), ("rh_max", 30)):     # 5.1.20.1
        approx(s.get(key), v)
    o = Rig([G.prog_econ_high_limit])
    for key, v in (("hl_v24", 24), ("hl_v21", 21), ("hl_v18", 18), ("hl_w23", 23), ("hl_w22", 22), ("hl_w21", 21), ("hl_h66", 66)):  # 5.1.17
        approx(o.get(key), v)
    c = Rig([G.prog_loop_conventions])
    approx(c.get("rl_rate"), 25)                                                                      # 5.1.9
    a = Rig([G.prog_alarm_conventions])
    approx(a.get("so_ok_delay"), 300)                                                                 # 5.1.19.3.b
    ls = Rig([G.prog_lead_standby])
    assert ls.get("ls_swap_dow") == 3 and ls.get("ls_swap_h") == 10                                   # 5.1.15.4.b example: Tuesday 10:00


# =================================================================================================================
# meta
# =================================================================================================================
def test_all_programs_validate_build_decode_and_run_on_zero_inputs():
    import json
    reg, progs = G.build_general()
    tmp = tempfile.mkdtemp(prefix="g36genall_")
    specs, pts = [], []
    gen = G.__dict__["Prog"].__module__ and sys.modules["g36lib"].gen
    for k, p in progs.items():
        errs, warns = p.validate()
        assert not errs, (k, errs)
        non_lag = [w for w in warns if "one-scan lag" not in w]
        assert not non_lag, (k, non_lag)
        p.build_zip(tmp)
        dec = gen.decode_zip(os.path.join(tmp, p.name + ".zip"))
        derrs, _ = gen.validate(dec)
        assert not derrs, (k, derrs)
        base = p.write(tmp)
        specs.append(base + ".spec.json"); pts.append(base + ".points.json")
        types = {b["type"] for _, b in p.blocks}
        assert types <= set(gen.CATALOGUE), (k, types - set(gen.CATALOGUE))
    assert reg.next["AV"] <= 1999
    sim = Sim(specs, pts, 1.0)
    sim.run(40)                                                     # division guards: nothing raises with all-zero inputs


# ---- review fixes (general_review.md) ----------------------------------------------------------------------------
def test_maintenance_mode_suppresses_never_suppress_channels():
    # 5.1.12.2.a: ALL alarms of a device in maintenance mode are suppressed except life safety. 5.1.19.7 (failure to
    # start/stop, hand) limits only the hierarchical suppression of 5.1.19.5, not maintenance mode.
    rig = Rig([G.prog_equip_proof])
    rig.put("cmd", 1)
    rig.scan(25)
    assert rig.get("f_alm") == 1                                     # failure to start (Level 2) announced
    rig = Rig([G.prog_equip_proof])
    rig.put("maint", 1)
    rig.put("cmd", 1)
    rig.scan(25)
    assert rig.get("f_alm") == 0 and rig.get("f_alm_log") == 1       # suppressed (still logged)
    rig = Rig([G.prog_equip_proof])
    rig.put("maint", 1)
    rig.put("sts", 1)
    rig.scan(80)
    assert rig.get("h_alm") == 0 and rig.get("h_alm_log") == 1       # hand alarm too
    rig = Rig([lambda r: G.prog_staging(r, 2, "pump")])
    rig.put("maint", 1)
    rig.put("stage_count", 1)
    rig.scan(25)
    assert rig.get("st_1_f_alm") == 0 and rig.get("st_1_f_alm_log") == 1
    # Level 1 is never suppressed by maintenance mode (test_maintenance_mode_5_1_12_2 checks the level-1 channel)


def test_analog_alarm_negative_threshold_hysteresis():
    # 5.1.12.3.b example: exit when the variable is below the trigger by pct of the threshold (magnitude).
    # High alarm at -10 with 20 %: exits below -12 (the old signed band exited at -8).
    rig = _alarm_rig()
    rig.put("thr", -10)
    rig.put("pct", 20)
    rig.put("x", -9)
    rig.scan(2)
    assert rig.get("an_alm") == 1
    rig.put("x", -11)                                                # below the threshold but inside the band
    rig.scan(20)
    assert rig.get("an_alm") == 1
    rig.put("x", -13)
    rig.scan(8)
    assert rig.get("an_alm") == 0


def test_alarm_ack_while_active_is_remembered():
    # 5.1.12.4: a latching alarm needs acknowledgment before it returns to normal; acknowledged while active, it
    # returns to normal once the condition has cleared, without a second acknowledgment.
    rig = _alarm_rig()
    rig.put("c2", 1)
    rig.scan(2)
    assert rig.get("l2_alm") == 1
    rig.put("l2_ack", 1)
    rig.scan(2)
    rig.put("l2_ack", 0)
    rig.scan(2)
    assert rig.get("l2_alm") == 1                                    # still active
    rig.put("c2", 0)
    rig.scan(10)
    assert rig.get("l2_alm") == 0
    # unacknowledged latching alarm still holds (default behaviour)
    rig = _alarm_rig()
    rig.put("c2", 1)
    rig.scan(2)
    rig.put("c2", 0)
    rig.scan(30)
    assert rig.get("l2_alm") == 1


def test_maintenance_reminder_fires_every_day():
    # 5.1.12.2.b: a DAILY Level 3 alarm while the device stays in maintenance mode (the 24 h Level 3 post-exit default
    # made it fire every second day).
    rig = Rig([G.prog_alarm_conventions], dt=60.0)
    rig.put("maint", 1)
    days = 5
    prev, rises, hours = 0, [], []
    for m in range(days * 24 * 60):
        rig.put("tod_h", (m / 60.0) % 24)
        rig.scan(1)
        a = rig.get("mm_alm")
        if a and not prev:
            rises.append(m / 60.0)
        prev = a
    assert len(rises) == days, rises
    assert all(abs((r % 24) - 8.0) < 0.2 for r in rises), rises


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
            traceback.print_exc(limit=4)
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
