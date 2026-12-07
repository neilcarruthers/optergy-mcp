"""
probes_def - definitions of the live-test probe programs (g36t_*) and their stimulus tables.
OFFLINE ONLY. Each probe: one or more PT programs built with tools/g36lib (the plugin generator), a point list, and
ordered stimulus steps. Expected readings are NOT typed in here: build_bench.py runs the steps through benchsim
(ddcsim + Restrictor) and records what the MODEL says. A reading flagged `unc` is the live measurement of a behaviour
that CONVENTIONS.md / the plugin gaps.md list as UNCONFIRMED.
"""
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), "tools")
sys.path.insert(0, TOOLS)
from g36lib import Prog                              # noqa: E402
import prog_general as G                             # noqa: E402

# ---------------------------------------------------------------------------------------------------------------
# UNCONFIRMED items measured (ids used in probes.json)
# ---------------------------------------------------------------------------------------------------------------
UNCONFIRMED = {
    "U01": "Comparator exact boundary: Plus == Minus + TDB (turn on) and Plus == Minus - RDB (turn off); model: strict, so hold at equality",
    "U02": "Within: inclusive at Low and High; behaviour when Low > High; High = Low (equality idiom)",
    "U03": "Delay on Make / Break: delay unit is seconds; DOB rises immediately; timers restart/retrigger; delay 0 passes at once",
    "U04": "Long delays: values above 16-bit / 32-bit-ms limits do not wrap (32778, 65546, 86400 = 24 h, 604800 = 7 d, 4294977); lowering the delay while timing cuts the timer short; (optional soak) 24 h and 7 d actually expire",
    "U05": "Restrictor: Max Up / Max Down are per SECOND (not per cycle); output is 0 while Reset is FALSE and ramps from 0 when Reset goes TRUE; floors at the input",
    "U06": "PID: Ki = 0 parks the integral at STUP; swapped-pin idiom (SP <- measured, FB <- required) gives Out = 50 + Kp*(req - meas); Ki is per minute; I max rate limit; Out clamped 0..100",
    "U07": "PID neutral restart used by every library loop: Ki switched to 0 and Reset = NOT enable, then re-enable starts from the neutral integral",
    "U08": "Two-Point Linear Converter and Linear Converter beyond the defined range: extrapolate (model) or clamp",
    "U09": "Latch Gate truth table (Reset wins), and the constant-input init latch used by T&R (SET=1, RESET=0)",
    "U10": "Runtime: counts real-time hours (compare with wall clock), holds when input is FALSE, and whether writing the output resets it",
    "U11": "Anti-Short-Cycle: pin meaning (On = minimum ON, Off = minimum OFF) and units (seconds)",
    "U12": "PT scan (cycle) time: scans per second of a counter incremented once per scan; model 0.2 s",
    "U13": "Execution order between programs sharing a point: does a consumer see the producer's value the same scan or the next, and is the order set by program order or by sequence number",
    "U14": "Values written to an AV by a program (and Runtime / Latch / tester parameters) are preserved when the program is republished",
    "U15": "Switch / High-Low Limiter (min, max, High < Low) / arithmetic blocks / BV used as 0-1 in Multiplication / Single Shot count behave as the model",
    "U16": "T&R timer pattern DOM(T, NOT pulse AND active) -> pulse gives a one-scan pulse every T seconds (no lock-up, no double pulse)",
}

NOT_TESTED = [
    "Retention over power loss (Latch Gate, Runtime, Increment, held AVs): CANNOT be tested live in this session (needs a controller power cycle); marked NOT TESTED.",
    "Delay-block Count ('Show Timer') pin: units and AV binding (the generator leaves it empty; not exercised).",
    "Full 24 h / 7 day expiry of a delay inside a 3 minute probe: only the optional soak step (g36t_dlong, deferred 24 h and 7 d) can show it; the in-probe steps only prove no wrap/early fire.",
    "Divide-by-zero result and Two-Point LC with IN1 == IN2 (library guards every divisor; deliberately not probed).",
    "Floating Motor, PWM, Increment/Decrement, State Detector (not used by the library).",
    "Write-priority of PT output writes (P9 assumed): the probes read present values only.",
]


class TP(Prog):
    """Prog whose point names are prefixed with the program name (so every created object is recognisably g36t_*)."""

    def _pt(self, role, key, name, unit="", default=None, kind="AV", share=None, note=""):
        if not name.startswith(self.name):
            name = f"{self.name} - {name}"
        assert len(name) <= 64, (len(name), name)
        return super()._pt(role, key, name, unit, default, kind, share, note)

    def alias(self, pid, key, name):
        for q in self.points:
            if q["id"] == pid and q["role"] in ("scr", "out"):
                q["key"] = key
                q["name"] = f"{self.name} - {name}"
                break
        else:
            raise KeyError(pid)
        self.local[key] = pid
        return pid


# ---------------------------------------------------------------------------------------------------------------
# step / reading helpers
# ---------------------------------------------------------------------------------------------------------------
def R(key, tol=0.0, unc=None, mode="match", note="", ref=None):
    """mode: match (|obs-expect|<=tol), record (just record; model value shown for comparison), delta (obs minus the
    reading of the same key at step tagged `ref`), same_as (obs equals the reading at step `ref`)."""
    return dict(key=key, tol=tol, unc=unc, mode=mode, note=note, ref=ref)


def S(wait=0, writes=None, read=None, measures="", op=None, tag=None, coarse=False, defer=None):
    return dict(wait=wait, writes=writes or {}, read=read or [], measures=measures, op=op, tag=tag, coarse=coarse,
                defer=defer)


PROBES = []


def probe(pid, title, builder, steps, unc, rules, notes="", extra_writable=(), order=None):
    PROBES.append(dict(id=pid, title=title, builder=builder, steps=steps, unc=unc, rules=rules, notes=notes,
                       extra_writable=list(extra_writable), order=order))


# ===============================================================================================================
# 01 comparator
# ===============================================================================================================
def b_cmp(reg):
    p = TP(reg, "g36t_cmp", "G36 live probe - Comparator boundary")
    plus = p.inp("plus", "plus input", "", default=5)
    minus = p.inp("minus", "minus input", "", default=10)
    tdb = p.inp("tdb", "trigger deadband", "", default=0)
    rdb = p.inp("rdb", "reset deadband", "", default=0)
    q = p.out("q", "comparator output", "", "BV")
    p.cmp(plus, minus, tdb, rdb, out=q, label="comparator")
    return [p]


probe("cmp", "Comparator at exact equality and at the TDB / RDB edges", b_cmp, [
    S(3, dict(plus=5, minus=10, tdb=0, rdb=0), [R("q")], "start state: Plus below Minus -> FALSE", tag="init"),
    S(3, dict(plus=10), [R("q", unc="U01", note="Plus == Minus, TDB 0: model strict '>' keeps FALSE; '>=' would give TRUE")],
      "U01 equality turn-on boundary"),
    S(3, dict(plus=10.5), [R("q")], "clearly above: TRUE"),
    S(3, dict(plus=10), [R("q", unc="U01", note="Plus == Minus - RDB(0) while TRUE: model strict '<' holds TRUE; '<=' would reset to FALSE")],
      "U01 equality turn-off boundary"),
    S(3, dict(plus=9.5), [R("q")], "clearly below: FALSE"),
    S(3, dict(tdb=1, plus=11), [R("q", unc="U01", note="Plus == Minus + TDB exactly; model keeps FALSE")], "U01 TDB edge"),
    S(3, dict(plus=11.5), [R("q")], "above Minus+TDB: TRUE"),
    S(3, dict(rdb=1, plus=9), [R("q", unc="U01", note="Plus == Minus - RDB exactly while TRUE; model holds TRUE")], "U01 RDB edge"),
    S(3, dict(plus=8.5), [R("q")], "below Minus-RDB: FALSE"),
    S(3, dict(plus=10.5), [R("q", note="inside the dead band while FALSE: holds FALSE")], "hysteresis hold (FALSE side)"),
], ["U01"], [
    "Steps without an `unc` flag must match the model exactly; if one does not, STOP and report (operator error or a different problem).",
    "U01 readings: observed == model => strict inequalities confirmed. Observed != model => record which equality case flipped (>= or <=).",
], "Float equality of 10 and 11 is exact, so the equality cases are reliable.")


# ===============================================================================================================
# 02 within
# ===============================================================================================================
def b_within(reg):
    p = TP(reg, "g36t_within", "G36 live probe - Within")
    hi = p.inp("hi", "high limit", "", default=10)
    x = p.inp("x", "input", "", default=7)
    lo = p.inp("lo", "low limit", "", default=5)
    w = p.out("w", "Within(High, x, Low)", "", "BV")
    p.blk("Within", [hi, x, lo], out=w, label="within")
    w2 = p.blk("Within", {"High Limit": hi, "Input": x, "Low Limit": "-99999"}, label="x <= hi helper", kind="BV")
    gt = p.out("gt", "x > hi (NOT Within(hi, x, -99999))", "", "BV")
    p.or_("!" + w2, "0", out=gt, label="x > hi")
    eq5 = p.out("eq5", "x == 5 (Within 5.5 .. 4.5)", "", "BV")
    p.blk("Within", ["5.5", x, "4.5"], out=eq5, label="x == 5")
    return [p]


probe("within", "Within inclusivity, Low > High and the library's > / == idioms", b_within, [
    S(3, dict(hi=10, lo=5, x=7), [R("w"), R("gt"), R("eq5")], "inside", tag="init"),
    S(2, dict(x=5), [R("w", unc="U02", note="x == Low: inclusive -> TRUE"), R("eq5")], "U02 equals Low"),
    S(2, dict(x=10), [R("w", unc="U02", note="x == High: inclusive -> TRUE"), R("gt", unc="U02", note="gt is FALSE only if Within is inclusive at High")],
      "U02 equals High"),
    S(2, dict(x=10.001), [R("w"), R("gt", note="10.001 > 10 -> TRUE")], "just above High"),
    S(2, dict(x=4.999), [R("w"), R("eq5")], "just below Low"),
    S(2, dict(hi=3, lo=8, x=5), [R("w", unc="U02", note="Low (8) > High (3): model FALSE for any x; engine might swap")], "U02 Low > High, x between"),
    S(2, dict(x=3), [R("w", unc="U02", note="x == High with Low > High; model FALSE")], "U02 Low > High, x == High"),
    S(2, dict(hi=5, lo=5, x=5), [R("w", unc="U02", note="High == Low == x: equality idiom, model TRUE")], "U02 High == Low == x"),
    S(2, dict(x=5.2), [R("w")], "High == Low, x off by 0.2: FALSE"),
], ["U02"], ["Unflagged readings must match; U02 readings: record observed vs model."])


# ===============================================================================================================
# 03 delay units (DOM / DOB)
# ===============================================================================================================
def b_delay(reg):
    p = TP(reg, "g36t_delay", "G36 live probe - Delay on Make / Break units")
    inn = p.inp("in", "input", "", "BV", default=0)
    dly = p.inp("dly", "delay (sec)", "s", default=10)
    dom = p.out("dom", "Delay on Make out", "", "BV")
    dob = p.out("dob", "Delay on Break out", "", "BV")
    p.dom(dly, inn, out=dom, label="DOM")
    p.dob(dly, inn, out=dob, label="DOB")
    return [p]


probe("delay", "Delay on Make / Break units, restart/retrigger and zero delay", b_delay, [
    S(2, {"in": 0, "dly": 10}, [R("dom"), R("dob")], "idle", tag="init"),
    S(4, {"in": 1}, [R("dom", unc="U03", note="4 s into a 10 s delay: still FALSE (a ms unit would already be TRUE)"),
                     R("dob", unc="U03", note="DOB follows a rising input immediately")], "U03 DOM not yet / DOB immediate"),
    S(11, {}, [R("dom", unc="U03", note="15 s after the rise: TRUE if the unit is seconds (FALSE if minutes)"), R("dob")],
      "U03 DOM expired at ~10 s"),
    S(4, {"in": 0}, [R("dom", unc="U03", note="DOM drops immediately"),
                     R("dob", unc="U03", note="4 s into the 10 s break delay: still TRUE")], "U03 DOM immediate drop / DOB holding"),
    S(11, {}, [R("dob", unc="U03", note="15 s after the fall: FALSE")], "U03 DOB expired at ~10 s"),
    S(6, {"in": 1}, [R("dom"), R("dob")], "restart test: first high period, 6 s"),
    S(2, {"in": 0}, [R("dom"), R("dob", note="DOB holding")], "input drops for 2 s before DOM expired"),
    S(6, {"in": 1}, [R("dom", unc="U03", note="6 s into the SECOND high period; a timer that kept its elapsed time would be TRUE (12 s)"),
                     R("dob", unc="U03", note="DOB was retriggered; it never dropped")], "U03 DOM restart + DOB retrigger"),
    S(9, {}, [R("dom", unc="U03", note="15 s into the second high period: TRUE")], "U03 DOM expires after restart"),
    S(6, {"in": 0}, [R("dob", note="6 s into break delay: still TRUE")], "DOB break, 6 s"),
    S(2, {"in": 1}, [R("dob")], "input returns before DOB expired"),
    S(6, {"in": 0}, [R("dob", unc="U03", note="6 s into a NEW break delay; a timer that kept its elapsed time would be FALSE (12 s)")], "U03 DOB retrigger restarts"),
    S(9, {}, [R("dob", unc="U03", note="15 s into the break delay: FALSE")], "U03 DOB expires again"),
    S(2, {"dly": 0, "in": 0}, [R("dom"), R("dob")], "zero delay, idle", tag="z0"),
    S(2, {"in": 1}, [R("dom", unc="U03", note="delay 0: DOM passes at once"), R("dob")], "U03 zero delay DOM"),
    S(2, {"in": 0}, [R("dom"), R("dob", unc="U03", note="delay 0: DOB drops at once")], "U03 zero delay DOB"),
], ["U03"], [
    "If the first U03 DOM reading is TRUE at 4 s the unit is not seconds (record the time it rose) and the rest of the probe is meaningless: record, stop this probe, continue with the next.",
    "If DOM is still FALSE at 15 s, record the rising time (stopwatch) to identify the unit (e.g. minutes).",
], "dly = 10 s. All time checks have >= 3 s margin; hold the waits within +-2 s.")


# ===============================================================================================================
# 04 long delays
# ===============================================================================================================
LONG_VALUES = (32778, 65546, 86400, 604800, 4294977)
LONG_NOTE = {32778: "16-bit signed wrap would fire at once", 65546: "16-bit unsigned wrap (= 10 s) would fire at 10 s",
             86400: "24 h value", 604800: "7 d value", 4294977: "32-bit millisecond wrap (= 9.7 s) would fire at ~10 s"}


def b_dlong(reg):
    p = TP(reg, "g36t_dlong", "G36 live probe - long delays")
    inn = p.inp("in", "input", "", "BV", default=0)
    for i, v in enumerate(LONG_VALUES, 1):
        d = p.inp(f"d{i}", f"delay {i} = {v} s", "s", default=v)
        p.dom(d, inn, out=p.out(f"dom{i}", f"DOM {v} s out", "", "BV"), label=f"DOM {v}")
        p.dob(d, inn, out=p.out(f"dob{i}", f"DOB {v} s out", "", "BV"), label=f"DOB {v}")
    dly = p.inp("dly", "delay for the lowering test (s)", "s", default=604800)
    p.dom(dly, inn, out=p.out("dom_cut", "DOM lowered while timing", "", "BV"), label="DOM lowered mid-timer")
    # optional soak (24 h and 7 day values the zones / general areas use)
    soak = p.inp("soak_in", "soak input (optional 24 h / 7 d)", "", "BV", default=0)
    d24 = p.inp("d24", "soak delay 24 h (s)", "s", default=86400)
    d7 = p.inp("d7", "soak delay 7 d (s)", "s", default=604800)
    p.dom(d24, soak, out=p.out("soak24", "soak DOM 86400 s out", "", "BV"), label="DOM 24 h")
    p.dom(d7, soak, out=p.out("soak7", "soak DOM 604800 s out", "", "BV"), label="DOM 7 d")
    rt = p.blk("Runtime", [soak], label="soak runtime h")
    clk = p.out("soak_clk_s", "soak elapsed (Runtime x 3600)", "s")
    p.mul(rt, "3600", out=clk, label="soak seconds")
    return [p]


_doms = [R(f"dom{i}", unc="U04", note=f"{v} s: no early fire after 12 s ({LONG_NOTE[v]})") for i, v in enumerate(LONG_VALUES, 1)]
_dobs_hold = [R(f"dob{i}", unc="U04", note=f"{v} s: DOB still TRUE 12 s after the fall ({LONG_NOTE[v]})") for i, v in enumerate(LONG_VALUES, 1)]
_steps = [
    S(3, {"in": 0, "soak_in": 0, "dly": 604800}, [R("dom_cut"), R(f"dom1"), R("dob1", mode="record", note="record only: DOB output state at first start is not defined")], "idle", tag="init"),
    S(12, {"in": 1}, _doms + [R(f"dob{i}", unc="U04", note="DOB follows the rising input at once") for i in range(1, 6)] + [R("dom_cut", unc="U04", note="7 d delay, 12 s: FALSE")],
      "U04 five long DOM values, no early fire after 12 s; DOB all TRUE", tag="run"),
    S(3, {"dly": 5}, [R("dom_cut", unc="U04", note="delay lowered to 5 s while 15 s have elapsed: cuts the timer short -> TRUE; if FALSE the engine reloads or ignores the elapsed time")],
      "U04 lower the delay while timing", tag="cut"),
    S(12, {"in": 0}, _dobs_hold + [R("dom_cut", note="DOM drops with the input")], "U04 five long DOB values: still holding 12 s after the fall"),
    S(1, {"dly": 604800}, [], "restore"),
    # optional deferred soak: 24 h and 7 days
    S(5, {"soak_in": 1}, [R("soak24", unc="U04"), R("soak7", unc="U04"), R("soak_clk_s", mode="record", note="baseline (Runtime cannot be reset; later readings are deltas)")],
      "OPTIONAL SOAK start (leave running)", tag="soak0"),
    S(86400 + 300, {}, [R("soak24", unc="U04", note="24 h 5 min after soak start: TRUE"), R("soak7", unc="U04", note="still FALSE"),
                         R("soak_clk_s", mode="delta", ref="soak0", tol=900, note="~ 24 h 5 min elapsed")],
      "OPTIONAL SOAK +24 h 5 min", defer="24 h", coarse=True),
    S(604800 - 86400, {}, [R("soak24", unc="U04"), R("soak7", unc="U04", note="7 d 5 min after soak start: TRUE")],
      "OPTIONAL SOAK +7 d 5 min", defer="7 d", coarse=True),
    S(0, {"soak_in": 0}, [], "OPTIONAL SOAK end: set soak_in = 0 (releases the timers)"),
]
probe("dlong", "Delay blocks with 16-bit/32-bit wrap values, 24 h and 7 d (plus optional soak)", b_dlong, _steps, ["U04"], [
    "Readings flagged U04 must equal the model (no early fire / no early drop). Any early fire => that delay value is NOT usable; record the value.",
    "Lowering the delay mid-timer: record observed; the library never lowers a running delay but the T&R / alarm delays are AV parameters an operator can edit.",
    "Soak steps are OPTIONAL and deferred (not part of the 3 minute run): start the soak at the end of the session, leave g36t_dlong running and read soak24 after 24 h 5 min and soak7 after 7 d 5 min.",
], "All five long values run in parallel on one input. A full 24 h / 7 d expiry cannot be shown inside the probe; only the optional soak shows it.")


# ===============================================================================================================
# 05 restrictor
# ===============================================================================================================
def b_restr(reg):
    p = TP(reg, "g36t_restr", "G36 live probe - Restrictor")
    x = p.inp("x", "analog input", "", default=50)
    rst = p.inp("rst", "reset input (TRUE = run)", "", "BV", default=0)
    up = p.inp("up", "max up count", "", default=2)
    dn = p.inp("dn", "max down count", "", default=2)
    y = p.out("y", "restrictor output", "")
    p.blk("RestrictorBlock", [x, rst, up, dn], out=y, label="restrictor")
    return [p]


probe("restr", "Restrictor: units (per second vs per cycle), reset behaviour, start value", b_restr, [
    S(3, {"x": 50, "rst": 0, "up": 2, "dn": 2}, [R("y", unc="U05", note="Reset FALSE: output forced to 0 (as printed in the Help Guide)")], "U05 output while Reset FALSE", tag="init"),
    S(5, {"rst": 1}, [R("y", tol=4, unc="U05", note="5 s after Reset TRUE with Max Up 2: ~10 if per second (50 at once or ~250 limited by input if per cycle); also shows whether it starts from 0")], "U05 ramp up 5 s", tag="r5"),
    S(5, {}, [R("y", tol=7, unc="U05", note="~20 (slope 2 per second)")], "U05 ramp up 10 s", tag="r10"),
    S(10, {}, [R("y", tol=10, unc="U05", note="~40")], "U05 ramp up 20 s"),
    S(5, {"x": 0}, [R("y", tol=10, unc="U05", note="down at 2 per second from ~40: ~30")], "U05 ramp down 5 s"),
    S(20, {}, [R("y", unc="U05", note="floored at the input (0)")], "U05 reaches the input and stops"),
    S(2, {"x": 30, "up": 5}, [R("y", tol=10, unc="U05", note="Max Up changed to 5: ~10-12 after 2-3 s")], "U05 rate change picked up"),
    S(10, {}, [R("y", unc="U05", note="reaches the input 30 and holds")], "reaches 30"),
    S(2, {"rst": 0}, [R("y", unc="U05", note="Reset FALSE again: output 0 at once")], "U05 reset FALSE clears output"),
    S(3, {"up": 2, "rst": 1}, [R("y", tol=5, unc="U05", note="restarts from 0 (not from the old value 30 and not at the input): ~6")], "U05 restart from 0"),
], ["U05"], [
    "Compute the slope from two readings and the wall-clock time between them (results sheet has a time column): model slope = Max Up (2) per second.",
    "U05 pass = observed within tolerance of the model. If the output jumps to the input at once, Max Up/Down are per CYCLE (about 5 cycles per second): record the slope (value change per second divided by 2).",
], "Note which unit: the VAV loops (rate limit 25 %/min = 0.4167/s) rely on per-second counts.")


# ===============================================================================================================
# 06 PID raw
# ===============================================================================================================
def b_pid(reg):
    p = TP(reg, "g36t_pid", "G36 live probe - PID Ki=0 parking and swapped pins")
    kp = p.inp("kp", "Kp", "", default=5)
    ki = p.inp("ki", "Ki per min (gated)", "", default=6)
    meas = p.inp("meas", "measured", "", default=20)
    req = p.inp("req", "required", "", default=22)
    stup = p.inp("stup", "STUP", "", default=0)
    en = p.inp("en", "enable (Ki gate)", "", "BV", default=0)
    kie = p.sw(en, ki, "0", label="Ki gated by enable")
    lib = p.out("lib", "PID swapped (SP=meas, FB=req)", "")
    p.pid(kp, kie, meas, req, stup=stup, out=lib, label="PID library idiom")
    dire = p.out("dir", "PID direct (SP=req, FB=meas)", "")
    p.pid(kp, kie, req, meas, stup=stup, out=dire, label="PID direct")
    m = p.lc2(lib, "0", "50", "100", "100", label="50..100 -> 0..100")
    pct = p.out("pct", "library loop % (LC2 + HLL)", "%")
    p.hll("100", m, "0", out=pct, label="clamp 0..100")
    return [p]


probe("pid", "PID: Ki = 0 parks the integral at STUP, swapped-pin idiom, Ki/min, I max, clamping", b_pid, [
    S(3, {"kp": 5, "ki": 6, "meas": 20, "req": 22, "stup": 0, "en": 0},
      [R("lib", tol=0.5, unc="U06", note="Ki gated to 0, STUP 0: Out = 50 + 5*(22-20) = 60"),
       R("dir", tol=0.5, unc="U06", note="direct wiring: Out = 50 + 5*(20-22) = 40"), R("pct", tol=0.5, unc="U06", note="(60-50)*2 = 20 %")],
      "U06 P-only, swapped vs direct", tag="init"),
    S(3, {"stup": 10}, [R("lib", tol=0.5, unc="U06", note="Ki = 0 parks I at STUP = 10 -> 70"), R("dir", tol=0.5, unc="U06", note="40 + 10 = 50")],
      "U06 STUP parking with Ki = 0"),
    S(3, {"stup": 0}, [R("lib", tol=0.5, unc="U06", note="back to 60")], "STUP back to 0"),
    S(10, {"en": 1}, [R("lib", tol=0.7, unc="U06", note="Ki 6 /min, E 2: I grows 0.2 per second -> ~62 after 10 s"), R("dir", tol=0.7, unc="U06", note="40 - 2 = 38")],
      "U06 integral rate", tag="i10"),
    S(10, {}, [R("lib", tol=0.9, unc="U06", note="~64"), R("dir", tol=0.9, unc="U06", note="~36")], "U06 integral rate (20 s)"),
    S(3, {"en": 0}, [R("lib", tol=0.5, unc="U06", note="Ki gated to 0 again: integral returns to STUP (0) -> 60"), R("dir", tol=0.5, unc="U06", note="40")],
      "U06 Ki = 0 resets I to STUP"),
    S(3, {"meas": 0, "req": 100}, [R("lib", unc="U06", note="50 + 5*100 clamps to 100"), R("dir", unc="U06", note="50 - 500 clamps to 0"), R("pct")], "U06 output clamps 0..100"),
    S(3, {"meas": 20, "req": 22}, [R("lib", tol=0.5)], "back to the 2 K error"),
    S(10, {"ki": 60, "en": 1}, [R("lib", tol=2.5, unc="U06", note="Ki 60/min would add 2 per second; I max 50/min limits it to 0.83 per second -> ~68.3"),
                                 R("dir", tol=2.5, unc="U06", note="~31.7")], "U06 I max rate limit"),
    S(3, {"en": 0, "ki": 6}, [R("lib", tol=0.5), R("dir", tol=0.5)], "restore (Ki gated off)"),
], ["U06"], [
    "U06 readings are compared with the model within the printed tolerance (tolerance covers +-2 s of operator timing for the integral steps).",
    "If STUP parking or the swap sign differs, record all four values of the first two steps; the whole library's loop idiom depends on them.",
], "Imax and Ilim are constants 50 and 50 inside the block, as in the library.")


# ===============================================================================================================
# 07 PID loop (library loop_pi verbatim)
# ===============================================================================================================
def b_pidloop(reg):
    p = TP(reg, "g36t_pidloop", "G36 live probe - library loop_pi neutral restart")
    en = p.inp("en", "loop enable", "", "BV", default=0)
    meas = p.inp("meas", "measured", "", default=20)
    req = p.inp("req", "required", "", default=21)
    kp = p.inp("kp", "Kp", "", default=25)
    ki = p.inp("ki", "Ki per min", "", default=60)
    f = G.loop_pi(p, "f_", en, meas, req, kp, ki)
    p.alias(f, "loop_f", "forward loop % (acts when meas < req)")
    r = G.loop_pi(p, "r_", en, meas, req, kp, ki, reverse=True)
    p.alias(r, "loop_r", "reverse loop % (acts when meas > req)")
    return [p]


probe("pidloop", "Library loop_pi: disabled output 0, neutral integral on re-enable, forward and reverse", b_pidloop, [
    S(3, {"en": 0, "meas": 20, "req": 21, "kp": 25, "ki": 60}, [R("loop_f", tol=0.1, unc="U07", note="disabled: 0"), R("loop_r", tol=0.1, unc="U07", note="disabled: 0")],
      "U07 disabled -> 0", tag="init"),
    S(3, {"en": 1}, [R("loop_f", tol=3, unc="U07", note="forward E = +1, Kp 25: (25 + I)*2 = ~51 % rising"), R("loop_r", unc="U07", note="reverse E = -1 -> negative -> clamped 0")],
      "U07 enabled, error 1 K"),
    S(17, {}, [R("loop_f", tol=6, unc="U07", note="20 s enabled: I limited to 0.83 per second (I max 50/min) -> ~83 %"), R("loop_r", unc="U07", note="0")],
      "U07 integral winds up", tag="wound"),
    S(3, {"en": 0}, [R("loop_f", tol=0.1, unc="U07", note="0 at once"), R("loop_r", tol=0.1, unc="U07", note="0")], "U07 disable -> 0 at once"),
    S(3, {"en": 1}, [R("loop_f", tol=5, unc="U07", note="neutral restart: ~55 %; a retained integral would show ~88 %"), R("loop_r", unc="U07", note="0")],
      "U07 neutral restart (forward)", tag="restart"),
    S(3, {"en": 0}, [R("loop_f", tol=0.1)], "disable"),
    S(2, {"meas": 22, "req": 21}, [R("loop_f", tol=0.1), R("loop_r", tol=0.1)], "swap the error sign while disabled"),
    S(3, {"en": 1}, [R("loop_f", unc="U07", note="forward E = -1 -> 0"), R("loop_r", tol=5, unc="U07", note="reverse E = +1 -> ~55 %")], "U07 reverse loop acts"),
    S(3, {"en": 0}, [R("loop_f", tol=0.1), R("loop_r", tol=0.1)], "disable (finish)"),
], ["U07"], [
    "Pass: U07 readings within tolerance of the model. The key discriminator is the 'neutral restart' step: ~55 % (model) vs ~88 % (integral retained).",
], "This probe uses tools/prog_general.loop_pi() unchanged, i.e. exactly the loop structure the zones, VAV and AHU programs use.")


# ===============================================================================================================
# 08 linear converters
# ===============================================================================================================
def b_lc2(reg):
    p = TP(reg, "g36t_lc2", "G36 live probe - linear converters beyond range")
    x = p.inp("x", "input", "", default=50)
    y1 = p.out("y1", "LC2 (50->0, 100->100)", "")
    p.lc2(x, "0", "50", "100", "100", out=y1, label="LC2 50..100 -> 0..100")
    y2 = p.out("y2", "LC2 reversed (0->100, 100->0)", "")
    p.lc2(x, "100", "0", "0", "100", out=y2, label="LC2 reversed")
    y3 = p.out("y3", "Linear Converter 2*x - 10", "")
    p.blk("LinearConverter", [x, "2", "-10"], out=y3, label="LC slope 2 zero -10")
    return [p]


_lc_steps = [S(2, {"x": 50}, [R("y1", tol=0.01), R("y2", tol=0.01), R("y3", tol=0.01)], "IN1 point", tag="init")]
for xv, nm, flag in ((75, "mid-range", False), (100, "IN2 point", False), (120, "above IN2", True), (200, "far above IN2", True),
                     (25, "below IN1", True), (0, "far below IN1", True), (-50, "negative input", True)):
    _lc_steps.append(S(2, {"x": xv}, [R("y1", tol=0.01, unc="U08" if flag else None, note="extrapolates linearly in the model; a clamping engine would stop at 0 / 100" if flag else ""),
                                      R("y2", tol=0.01, unc="U08" if flag else None), R("y3", tol=0.01, unc="U08" if flag else None)],
                       f"{'U08 ' if flag else ''}x = {xv} ({nm})"))
probe("lc2", "Two-Point Linear Converter and Linear Converter beyond their defined range", b_lc2, _lc_steps, ["U08"], [
    "Within-range readings must match; U08 readings: record whether the block extrapolates (model) or clamps. The library follows every 2P-LC with a HLL, so either answer is safe; the record decides whether the HLL is redundant.",
], "")


# ===============================================================================================================
# 09 latch
# ===============================================================================================================
def b_latch(reg):
    p = TP(reg, "g36t_latch", "G36 live probe - Latch Gate")
    s = p.inp("s", "SET", "", "BV", default=0)
    r = p.inp("r", "RESET", "", "BV", default=0)
    q = p.out("q", "latch Q", "", "BV")
    p.latch(s, r, out=q, label="latch")
    ini = p.out("init", "constant latch (SET=1, RESET=0)", "", "BV")
    p.latch("1", "0", out=ini, label="init latch as in T&R")
    return [p]


probe("latch", "Latch Gate truth table (Reset wins) and the constant init latch", b_latch, [
    S(3, {"s": 0, "r": 0}, [R("q"), R("init", unc="U09", note="SET constant 1 / RESET constant 0: TRUE after the first scan after publish")], "start", tag="init"),
    S(2, {"s": 1}, [R("q", unc="U09", note="S=1 R=0 -> TRUE")], "U09 set"),
    S(2, {"s": 0}, [R("q", unc="U09", note="S=0 R=0 -> holds TRUE")], "U09 hold TRUE"),
    S(2, {"r": 1}, [R("q", unc="U09", note="S=0 R=1 -> FALSE")], "U09 reset"),
    S(2, {"r": 0}, [R("q", unc="U09", note="holds FALSE")], "U09 hold FALSE"),
    S(2, {"s": 1}, [R("q")], "set again"),
    S(2, {"r": 1}, [R("q", unc="U09", note="S=1 R=1 -> Reset wins -> FALSE")], "U09 both true: reset wins"),
    S(2, {"r": 0}, [R("q", unc="U09", note="S=1 R=0 again -> TRUE")], "U09 set re-acts after reset drops"),
    S(2, {"s": 0, "r": 1}, [R("q")], "reset"),
    S(2, {"r": 0}, [R("q")], "finish low"),
], ["U09"], ["Pass: U09 readings equal the model. Retention through power loss is NOT TESTED."])


# ===============================================================================================================
# 10 runtime
# ===============================================================================================================
def b_runtime(reg):
    p = TP(reg, "g36t_runtime", "G36 live probe - Runtime accumulator")
    inn = p.inp("in", "input", "", "BV", default=0)
    rt = p.out("rt_h", "Runtime(input) hours", "h")
    p.blk("Runtime", [inn], out=rt, label="runtime")
    rts = p.out("rt_s", "Runtime x 3600 (s)", "s")
    p.mul(rt, "3600", out=rts, label="runtime seconds")
    ck = p.out("clk_h", "Runtime(1) free-running clock hours", "h")
    p.blk("Runtime", ["1"], out=ck, label="clock")
    cks = p.out("clk_s", "clock x 3600 (s)", "s")
    p.mul(ck, "3600", out=cks, label="clock seconds")
    return [p]


probe("runtime", "Runtime: rate vs wall clock, hold, reset attempt", b_runtime, [
    S(3, {"in": 0}, [R("rt_s", mode="record", note="baseline (Runtime is never reset: every reading below is a DELTA)"), R("clk_s", mode="record")], "baseline", tag="base"),
    S(30, {"in": 1}, [R("rt_s", mode="delta", ref="base", tol=3, unc="U10", note="30 s of TRUE input = 30 s of accumulator (read the wall time between the two readings and compare)"),
                      R("clk_s", mode="delta", ref="base", tol=3, unc="U10", note="free-running clock advances with wall time")], "U10 rate while TRUE", tag="run1"),
    S(10, {"in": 0}, [R("rt_s", mode="delta", ref="run1", tol=0.7, unc="U10", note="input FALSE: accumulator holds (delta 0)"),
                      R("clk_s", mode="delta", ref="run1", tol=3, unc="U10", note="clock keeps running: ~10 s")], "U10 hold while FALSE", tag="hold"),
    S(30, {"in": 1}, [R("rt_s", mode="delta", ref="hold", tol=3, unc="U10", note="resumes: +30 s")], "U10 resumes", tag="run2"),
    S(3, {"rt_h": 0}, [R("rt_h", mode="record", unc="U10", note="reset attempt: operator WRITES 0 to rt_h. Program rewrites each scan at P9; a UI write at a numerically lower priority (P8) masks it, so after this step RELEASE the write (relinquish) before the next reading")],
      "U10 reset attempt by writing 0 to the output", op="Write 0 to g36t_runtime rt_h, read it, then RELEASE / relinquish the write (if the UI has no priority choice, note which)", tag="wr0"),
    S(6, {}, [R("rt_s", mode="record", unc="U10", note="after releasing: does the accumulator continue (model: continues, ~ +9 s since run2) or restart near 0?")],
      "U10 result of the reset attempt"),
    S(2, {"in": 0}, [R("rt_s", mode="record")], "stop"),
], ["U10"], [
    "Rate rule: |delta(rt_s) - wall seconds between readings| <= 3 s + 2 % (clock: same). Record both timestamps for each reading.",
    "Reset rule: record only. The expectation of the model is 'writing the output does NOT reset the accumulator' (state is internal).",
    "Retention over power loss: NOT TESTED (cannot be done live).",
], "Runtime values persist and can never be reset by this probe; that is why every pass rule uses deltas. Rerunning the probe is safe.",
    extra_writable=["rt_h"])


# ===============================================================================================================
# 11 anti short cycle
# ===============================================================================================================
def b_asc(reg):
    p = TP(reg, "g36t_asc", "G36 live probe - Anti-Short-Cycle")
    inn = p.inp("in", "input", "", "BV", default=0)
    on = p.inp("on", "On (minimum ON time)", "s", default=20)
    off = p.inp("off", "Off (minimum OFF time)", "s", default=25)
    q = p.out("q", "ASC out", "", "BV")
    p.blk("AntiShortCycle", {"On": on, "In": inn, "Off": off}, out=q, label="ASC")
    return [p]


probe("asc", "Anti-Short-Cycle pin meaning and units (On=20 s, Off=25 s)", b_asc, [
    S(26, {"in": 0, "on": 20, "off": 25}, [R("q")], "idle 26 s (> Off) so any start-up lockout has expired", tag="init"),
    S(2, {"in": 1}, [R("q", unc="U11", note="first start after idle: passes at once")], "U11 first start"),
    S(3, {"in": 0}, [R("q", unc="U11", note="~5 s after ON: minimum ON 20 s holds the output TRUE")], "U11 min ON holds"),
    S(21, {}, [R("q", unc="U11", note="~26 s after ON: released -> FALSE (a swapped On/Off pin or a longer unit would give another result)")], "U11 min ON released at 20 s"),
    S(5, {"in": 1}, [R("q", unc="U11", note="~11 s after OFF: minimum OFF 25 s holds FALSE")], "U11 min OFF holds"),
    S(20, {}, [R("q", unc="U11", note="~31 s after OFF: released -> TRUE")], "U11 min OFF released at 25 s"),
    S(2, {"in": 0}, [R("q", unc="U11", note="~8 s after ON: min ON holds, still TRUE")], "U11 repeat"),
    S(19, {}, [R("q", unc="U11", note="~27 s after ON: FALSE")], "U11 repeat release"),
    S(2, {"in": 0}, [R("q")], "finish low"),
], ["U11"], [
    "If the output never changes within the windows the unit is not seconds (record when it does change). If the first start is delayed ~25 s the block locks out from power-up/publish: record."])


# ===============================================================================================================
# 12 scan time
# ===============================================================================================================
def b_scan(reg):
    p = TP(reg, "g36t_scan", "G36 live probe - PT scan time")
    run = p.inp("run", "run (count scans while TRUE)", "", "BV", default=0)
    rst = p.inp("rst", "reset counter to 0", "", "BV", default=1)
    cnt = p.out("cnt", "scan counter", "#")
    nx = p.add(cnt, "1", label="count + 1")
    hd = p.sw(run, nx, cnt, label="count if run")
    p.sw(rst, "0", hd, out=cnt, label="reset or count")
    rt = p.blk("Runtime", [run], label="run time h")
    rts = p.out("rt_s", "run time seconds (Runtime x 3600)", "s")
    p.mul(rt, "3600", out=rts, label="run seconds")
    return [p]


probe("scan", "PT scan (cycle) time: counter increments per second", b_scan, [
    S(3, {"run": 0, "rst": 1}, [R("cnt", note="counter reset to 0"), R("rt_s", mode="record", note="baseline")], "reset counter", tag="base"),
    S(2, {"rst": 0}, [R("cnt")], "release reset"),
    S(60, {"run": 1}, [R("cnt", mode="record", unc="U12", note="model 300 counts in 60 s at 0.2 s cycle"), R("rt_s", mode="delta", ref="base", tol=5, note="~60 s")], "U12 count for 60 s", tag="c60"),
    S(1, {"run": 0}, [], "stop counting"),
    S(3, {}, [R("cnt", mode="record", unc="U12", note="final count N"), R("rt_s", mode="delta", ref="base", tol=5, unc="U12", note="Runtime seconds T over the same interval")],
      "U12 final count and Runtime seconds", tag="fin"),
], ["U12"], [
    "cycle time = (rt_s final - rt_s at 'base') / (cnt final). Record. Model 0.2 s. Pass = between 0.05 and 1.0 s (anything else: STOP, report - timing assumptions in the library (T&R, delays) scale with it).",
    "The count freezes when run goes FALSE, so reading latency does not matter; rt_s and cnt are taken after stopping.",
], "Both counters stop at the same time (run FALSE); the interval is therefore exact.")


# ===============================================================================================================
# 13 execution order (three programs)
# ===============================================================================================================
def _ord_prog(reg, me, others, seq0):
    p = TP(reg, f"g36t_ord_{me}", f"G36 live probe - execution order, program {me.upper()}")
    p.seq = seq0
    run = p.inp(f"run", "run (toggle while TRUE)", "", "BV", default=0, share="ord.run")
    t_me = p.out(f"t_{me}", f"toggle {me.upper()}", "", "BV", share=f"ord.t_{me}")
    nt = p.xfer("!" + t_me, kind="BV", label=f"not t_{me}")
    p.sw(run, nt, t_me, out=t_me, label=f"toggle {me} while run")
    t_in = {}
    c = {}
    for o in others:
        t_in[o] = p.inp(f"t_{o}", f"toggle {o.upper()} (read)", "", "BV", share=f"ord.t_{o}", default=0)
    for o in others:
        c[o] = p.out(f"c{me}_{o}", f"{me.upper()}'s copy of toggle {o.upper()}", "", "BV", share=f"ord.c{me}_{o}")
        p.xfer(t_in[o], out=c[o], label=f"copy t_{o}")
    return p, t_in, c


def b_ord(reg):
    # sequence numbers deliberately DESCEND with program name: A 3000.., B 2000.., C 1000..
    progs = {}
    for me, others, s0 in (("a", ("b", "c"), 3000), ("b", ("a", "c"), 2000), ("c", ("a", "b"), 1000)):
        progs[me] = _ord_prog(reg, me, others, s0)
    # flags: in Z = XOR( X's copy of Y , live toggle Y ) for the two ordered pairs of the other programs
    names = {"a": ("b", "c"), "b": ("a", "c"), "c": ("a", "b")}
    for z in "abc":
        p, t_in, c_ = progs[z]
        x, y = names[z]
        # copies owned by X and Y: c{x}_{y} and c{y}_{x}
        cxy = p.inp(f"c{x}_{y}", f"{x.upper()}'s copy of toggle {y.upper()} (read)", "", "BV", share=f"ord.c{x}_{y}", default=0)
        cyx = p.inp(f"c{y}_{x}", f"{y.upper()}'s copy of toggle {x.upper()} (read)", "", "BV", share=f"ord.c{y}_{x}", default=0)
        f1 = p.out(f"f_{z}1", f"flag {z.upper()}1: {x.upper()}'s copy of {y.upper()} differs from live {y.upper()}", "", "BV")
        p.xor(cxy, t_in[y], out=f1, label=f"flag {z}1")
        f2 = p.out(f"f_{z}2", f"flag {z.upper()}2: {y.upper()}'s copy of {x.upper()} differs from live {x.upper()}", "", "BV")
        p.xor(cyx, t_in[x], out=f2, label=f"flag {z}2")
    return [progs["a"][0], progs["b"][0], progs["c"][0]]


FLAGS = ["f_a1", "f_a2", "f_b1", "f_b2", "f_c1", "f_c2"]
probe("order", "Cross-program execution order: same-scan or next-scan, program order or sequence number", b_ord, [
    S(2, {"run": 0}, [R(k) for k in FLAGS], "stopped: all flags FALSE (toggles frozen)", tag="init"),
    S(4, {"run": 1}, [R(k, unc="U13", note="flag pattern encodes the execution order (decode table in probes.json -> decode)") for k in FLAGS], "U13 running: read all six flags, twice, 1 s apart", tag="flags"),
    S(1, {}, [R(k, unc="U13", mode="same_as", ref="flags", note="flags must not change between reads") for k in FLAGS], "U13 flags stable"),
    S(2, {"run": 0}, [R(k) for k in FLAGS], "stop: flags return to FALSE"),
], ["U13"], [
    "Decode the six flags f_a1 f_a2 f_b1 f_b2 f_c1 f_c2 (1/0) with `decode` in this probe. The flags identify the CYCLIC execution order (where a scan starts is unobservable). Model (ddcsim runs programs in the given order a, b, c): cyclic A->B->C.",
    "Programs MUST be imported/published in the order a, b, c. Cyclic A->B->C = order follows program order (import order / name); cyclic A->C->B (execution C,B,A) = order follows sequence numbers (a uses 3000+, b 2000+, c 1000+). Any other result: record the raw flags.",
    "A consumer sees the producer's value in the SAME pass on the 'fast' edges of the decoded cyclic order and a value one pass (one cycle, ~0.2 s) old on the reverse edges.",
], "The three programs share points with the same instance numbers (shared keys). Ties to the one-scan-lag warnings the library accepts.")


# ===============================================================================================================
# 14 republish
# ===============================================================================================================
def b_repub(reg):
    p = TP(reg, "g36t_repub", "G36 live probe - values kept on republish")
    setv = p.inp("setv", "tester value (never written by the program)", "", default=0)
    gate = p.inp("gate", "sample gate", "", "BV", default=0)
    run = p.inp("run", "run (count scans, Runtime)", "", "BV", default=0)
    ls = p.inp("ls", "latch SET", "", "BV", default=0)
    lr = p.inp("lr", "latch RESET", "", "BV", default=0)
    hold = p.out("hold", "sample & hold of tester value", "")
    p.sw(gate, setv, hold, out=hold, label="hold")
    ech = p.out("echo", "echo of tester value", "")
    p.xfer(setv, out=ech, label="echo")
    cnt = p.out("cnt", "scan counter (runs while run)", "#")
    nx = p.add(cnt, "1", label="count + 1")
    p.sw(run, nx, cnt, out=cnt, label="count if run")
    rt = p.blk("Runtime", [run], label="runtime h")
    rts = p.out("rt_s", "Runtime x 3600 (s)", "s")
    p.mul(rt, "3600", out=rts, label="runtime seconds")
    q = p.out("q", "latch Q", "", "BV")
    p.latch(ls, lr, out=q, label="latch")
    return [p]


probe("repub", "Values kept when the program is republished (output, counter, Runtime, latch, tester value)", b_repub, [
    S(3, {"setv": 0, "gate": 0, "run": 0, "ls": 0, "lr": 1}, [R("q")], "reset latch", tag="init"),
    S(1, {"lr": 0}, [], "release reset"),
    S(2, {"setv": 77, "gate": 1}, [R("hold", tol=0.01), R("echo", tol=0.01)], "sample tester value 77"),
    S(2, {"gate": 0, "setv": 11}, [R("hold", tol=0.01, note="held 77"), R("echo", tol=0.01, note="follows 11")], "tester value changed to 11, hold keeps 77", tag="pre"),
    S(5, {"run": 1}, [], "count for 5 s"),
    S(1, {"run": 0}, [], "stop counting"),
    S(2, {"ls": 1}, [R("q")], "latch set"),
    S(1, {"ls": 0}, [R("hold", tol=0.01, ref="pre", mode="same_as"), R("cnt", mode="record", note="N scans counted"),
                     R("rt_s", mode="record", note="Runtime seconds"), R("q"), R("setv", mode="record")],
      "BEFORE republish: record hold, cnt, rt_s, q, setv", tag="before"),
    S(10, {}, [], "OPERATOR: Publish g36t_repub again WITHOUT editing it (PT > open project > Publish). Wait 10 s after Publish succeeds.",
      op="Republish g36t_repub (no edits)", tag="republish"),
    S(2, {}, [R("hold", mode="same_as", ref="before", tol=0.01, unc="U14", note="written AV value preserved"),
              R("cnt", mode="same_as", ref="before", tol=0.5, unc="U14", note="counter preserved (not reset to its initial 0)"),
              R("rt_s", mode="same_as", ref="before", tol=1.5, unc="U14", note="Runtime preserved (documented as persisting)"),
              R("q", mode="same_as", ref="before", unc="U14", note="latch state preserved"),
              R("setv", mode="same_as", ref="before", tol=0.01, unc="U14", note="tester-written value untouched")],
      "U14 AFTER republish: values preserved?", tag="after"),
    S(5, {"run": 1}, [R("cnt", mode="delta", ref="after", tol=8, unc="U14", note="program is running again: counts ~25 scans in 5 s"),
                      R("rt_s", mode="delta", ref="after", tol=2, unc="U14", note="+5 s")], "U14 program resumes counting after republish"),
    S(1, {"run": 0}, [], "finish"),
], ["U14"], [
    "Pass: every U14 'same_as' reading equals the BEFORE reading. If a value reverted to its initial value record which; that changes how the library's counters/latches must be handled on republish.",
    "The operator step 'republish' is not simulated; the model expectation is no change.",
], "Republishing does not edit the program: it only reloads it.")


# ===============================================================================================================
# 15 arithmetic / switch / min-max / HLL
# ===============================================================================================================
def b_arith(reg):
    p = TP(reg, "g36t_arith", "G36 live probe - Switch, min/max, HLL, arithmetic")
    x = p.inp("x", "x", "", default=7)
    y = p.inp("y", "y", "", default=3)
    h = p.inp("h", "HLL high limit", "", default=10)
    l = p.inp("l", "HLL low limit", "", default=2)
    b1 = p.inp("b1", "b1", "", "BV", default=0)
    b2 = p.inp("b2", "b2", "", "BV", default=0)
    rst = p.inp("rst", "reset event counter", "", "BV", default=1)
    p.blk("Addition", [x, y, "3"], out=p.out("add3", "x + y + 3", ""), label="add3")
    p.blk("Subtraction", [x, y], out=p.out("sub", "x - y", ""), label="sub")
    p.blk("Multiplication", [x, y], out=p.out("mul", "x * y", ""), label="mul")
    my = p.mx(y, "1", label="max(y,1)")
    p.blk("Division", [x, my], out=p.out("div", "x / max(y,1)", ""), label="div guarded")
    p.blk("Switch", [b1, x, y], out=p.out("sw", "Switch(b1, x, y)", ""), label="switch")
    p.blk("HighLowLimiter", ["9999", x, y], out=p.out("mx", "max(x,y) via HLL(9999,x,y)", ""), label="max")
    p.blk("HighLowLimiter", [y, x, "-9999"], out=p.out("mn", "min(x,y) via HLL(y,x,-9999)", ""), label="min")
    p.blk("HighLowLimiter", [h, x, l], out=p.out("hll", "HLL(h, x, l)", ""), label="hll")
    p.blk("Multiplication", [x, b1], out=p.out("mulbv", "x * b1 (BV as 0/1)", ""), label="mul by BV")
    p.blk("AndGate", [b1, b2], out=p.out("and", "b1 AND b2", "", "BV"), label="and")
    p.blk("OrGate", [b1, b2], out=p.out("or", "b1 OR b2", "", "BV"), label="or")
    p.blk("ExclusiveOr", [b1, b2], out=p.out("xor", "b1 XOR b2", "", "BV"), label="xor")
    p.blk("TransferData", ["!" + b1], out=p.out("nb", "NOT b1 (Transfer negated)", "", "BV"), label="not b1")
    ss = p.blk("SingleShot", [b1], label="single shot b1")
    cnt = p.out("ss_cnt", "rising edges of b1 (counter)", "#")
    nx = p.add(cnt, ss, label="cnt + single shot")
    p.sw(rst, "0", nx, out=cnt, label="reset or count")
    return [p]


probe("arith", "Switch, min/max (HLL), HLL with High < Low, arithmetic, BV as 0/1, Single Shot count", b_arith, [
    S(3, {"x": 7, "y": 3, "h": 10, "l": 2, "b1": 0, "b2": 0, "rst": 1},
      [R("add3", 0.001, "U15"), R("sub", 0.001, "U15"), R("mul", 0.001, "U15"), R("div", 0.001, "U15"), R("sw", 0.001, "U15", note="b1 FALSE -> OFF pin = y = 3"),
       R("mx", 0.001, "U15"), R("mn", 0.001, "U15"), R("hll", 0.001, "U15"), R("mulbv", 0.001, "U15", note="x * FALSE = 0"),
       R("and", unc="U15"), R("or", unc="U15"), R("xor", unc="U15"), R("nb", unc="U15", note="NOT FALSE = TRUE"), R("ss_cnt", unc="U15", note="reset to 0")],
      "start values", tag="init"),
    S(2, {"rst": 0, "b1": 1}, [R("sw", 0.001, "U15", note="b1 TRUE -> ON pin = x = 7"), R("mulbv", 0.001, "U15", note="x * TRUE = 7"), R("and", unc="U15"),
                                 R("or", unc="U15"), R("xor", unc="U15"), R("nb", unc="U15"), R("ss_cnt", unc="U15", note="one rising edge -> 1")], "b1 TRUE"),
    S(2, {"b2": 1}, [R("and", unc="U15"), R("or", unc="U15"), R("xor", unc="U15"), R("ss_cnt", unc="U15", note="level held, no new pulse -> still 1")], "b1 and b2 TRUE"),
    S(2, {"b1": 0, "b2": 0}, [R("ss_cnt", unc="U15", note="falling edge adds nothing")], "both FALSE"),
    S(2, {"b1": 1}, [R("ss_cnt", unc="U15", note="second rising edge -> 2")], "second rising edge"),
    S(2, {"x": 15}, [R("hll", 0.001, "U15", note="15 limited to High 10"), R("mx", 0.001, "U15"), R("mn", 0.001, "U15"), R("add3", 0.001, "U15"), R("div", 0.001, "U15")], "x above High"),
    S(2, {"x": -5}, [R("hll", 0.001, "U15", note="-5 raised to Low 2"), R("mx", 0.001, "U15"), R("mn", 0.001, "U15"), R("mul", 0.001, "U15"), R("div", 0.001, "U15")], "x below Low, negative products"),
    S(2, {"h": 1, "l": 5, "x": 3}, [R("hll", 0.001, "U15", note="High (1) < Low (5): the High limit wins (Help Guide) -> 1")], "HLL High < Low"),
    S(2, {"y": 0, "x": 7, "h": 10, "l": 2}, [R("div", 0.001, "U15", note="guard max(y,1) = 1 -> 7"), R("mx", 0.001, "U15"), R("mn", 0.001, "U15"), R("mul", 0.001, "U15")], "y = 0 guarded division"),
    S(2, {"x": 0.1, "y": 0.2}, [R("add3", 1e-4, "U15", note="3.3"), R("sub", 1e-4, "U15"), R("mul", 1e-4, "U15")], "fractions"),
    S(2, {"b1": 0, "rst": 1}, [R("ss_cnt")], "reset counter"),
], ["U15"], [
    "All readings must equal the model (tolerance printed). A mismatch in a block the library uses everywhere (Switch, HLL min/max, BV x number) is a BLOCKER: record and stop.",
], "Fractions are compared to 1e-4; the UI may round the display.")


# ===============================================================================================================
# 16 T&R pulse pattern
# ===============================================================================================================
def b_pulse(reg):
    p = TP(reg, "g36t_pulse", "G36 live probe - T&R one-scan pulse timer")
    act = p.inp("active", "active", "", "BV", default=0)
    per = p.inp("per", "T (period) s", "s", default=10)
    rst = p.inp("rst", "reset counter", "", "BV", default=1)
    pulse = p._pt("scr", "pulse", "pulse (one scan every T)", "", 0, "BV")
    gate = p.and_("!" + pulse, act, label="timer run gate")
    p.dom(per, gate, out=pulse, label="timer -> pulse")
    pm = p.mul(pulse, "1", label="pulse as number")
    cnt = p.out("cnt", "pulse counter", "#")
    nx = p.add(cnt, pm, label="cnt + pulse")
    p.sw(rst, "0", nx, out=cnt, label="reset or count")
    return [p]


probe("pulse", "T&R timer pattern: DOM(T, NOT pulse AND active) -> one-scan pulse every T", b_pulse, [
    S(3, {"active": 0, "per": 10, "rst": 1}, [R("cnt")], "reset counter", tag="init"),
    S(1, {"rst": 0}, [R("cnt")], "release reset"),
    S(35, {"active": 1}, [R("cnt", unc="U16", note="pulses at ~10.2, 20.4, 30.6 s: 3 (model); no pulses = pattern dead-locks")], "U16 3 pulses in 35 s"),
    S(3, {"active": 0}, [R("cnt", unc="U16", note="stops counting when inactive: 3")], "U16 stops when inactive"),
    S(15, {"active": 1}, [R("cnt", unc="U16", note="timer restarted: one more pulse at ~10 s -> 4")], "U16 restart gives 1 pulse in 15 s"),
    S(41, {}, [R("cnt", unc="U16", note="pulses at ~10.2 ... 51 s into this run: 5 more, 8 in total (model)")], "U16 8 pulses in total after 56 s", tag="end"),
    S(2, {"active": 0}, [R("cnt", unc="U16")], "stop"),
], ["U16"], [
    "Model counts: 3, 3, 4, 8. A count of 2x the model = the pulse lasts two scans (double count); fewer = timer misses; record the counts.",
    "Strictly a count of integer pulses, so timing slack is +-3 s per reading.",
])
