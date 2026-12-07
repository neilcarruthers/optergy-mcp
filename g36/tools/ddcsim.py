"""
ddcsim - minimal offline interpreter for the Optergy Programming Tool block subset used by this library.

Purpose: run a generated program spec (<name>.spec.json) scan by scan so the BLOCK GRAPH (not just a Python
re-statement) can be unit-checked offline against the reference math in tests/g36_ref.py.

Semantics follow references/block-library.md of the optergy-ddc-programming plugin (source ranking noted there).
Everything the plugin marks UNCONFIRMED is modelled with the most likely reading and listed in SIM_ASSUMPTIONS.
This is NOT the Optergy engine: it cannot prove field behaviour (e.g. Comparator boundary, DOM/DOB units).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor"))
import build_p864_project as gen  # noqa: E402

SIM_ASSUMPTIONS = [
    "Scan = ascending sequence number across ALL programs in the order given; a read before the writer in the same "
    "scan sees last scan's value (one-scan lag), exactly like the engine.",
    "Comparator: Plus > Minus+TDB -> true; Plus < Minus-RDB -> false; else hold (strict inequalities; boundary UNCONFIRMED).",
    "Delay on Make / Break and Anti-Short-Cycle delays are in seconds of simulated time (ASC units UNCONFIRMED).",
    "PID: E=FB-SP, Out=50+Kp*E+I (+D), 0..100; I += E*Ki/60*dt, rate-limited to Imax/60*dt, |I|<=Ilim; Ki==0 -> I=STUP.",
    "Negate: binary -> inverted, analog -> 100-x (never used on analog in this library).",
    "Division by zero raises (the engine's result is undocumented); the library guards every divisor.",
]

BIN_TYPES = ("BV", "BI", "BO")


class Sim:
    def __init__(self, specs, points=None, dt=1.0):
        """specs: list of spec .json paths (executed in this order each scan); points: list of points.json paths."""
        self.dt = dt
        self.t = 0.0
        self.v = {}
        self.blocks = []
        self.state = {}
        for sp_path in specs:
            spec = gen.load_spec(sp_path)
            blks = []
            for pg in spec["pages"]:
                for b in pg["blocks"]:
                    if b["type"] in ("Input", "Output", "Comment"):
                        continue
                    blks.append(b)
            blks.sort(key=lambda b: b["seq"])
            self.blocks.append((os.path.basename(sp_path), blks))
        for pp in points or []:
            for p in json.load(open(pp)):
                if p.get("default") is not None and p["role"].rstrip("*") in ("in", "par", "out") and p["id"] not in self.v:
                    self.v[p["id"]] = float(p["default"])

    # -- access ----------------------------------------------------------------------------
    def set(self, **kw):
        for k, val in kw.items():
            self.v[k.replace("_", "-", 1)] = float(val)

    def put(self, pid, val):
        self.v[pid] = float(val)

    def get(self, pid):
        return self.v.get(pid, 0.0)

    def _read(self, raw):
        p = gen.parse_param(raw)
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

    def _write(self, raw, x):
        p = gen.parse_param(raw)
        self.v[f"{p['type']}-{p['instance']}"] = float(x)

    # -- scan ------------------------------------------------------------------------------
    def scan(self):
        dt = self.dt
        for pname, blks in self.blocks:
            for b in blks:
                ins = {k: v for k, v in b["inputs"]}
                outs = {k: v for k, v in b["outputs"]}
                key = (pname, b["seq"])
                st = self.state.setdefault(key, {})
                t = b["type"]
                R = lambda pin: self._read(ins[pin])
                multi = [self._read(v) for k, v in b["inputs"]]
                o = None
                if t == "Addition":
                    o = sum(multi)
                elif t == "Subtraction":
                    o = R("Input 1") - R("Input 2")
                elif t == "Multiplication":
                    o = R("Input") * R("Multiplier")
                elif t == "Division":
                    d = R("Divisor")
                    if d == 0:
                        raise ZeroDivisionError(f"{pname} seq {b['seq']} divisor is 0")
                    o = R("Input") / d
                elif t == "AndGate":
                    o = 1.0 if all(x != 0 for x in multi) else 0.0
                elif t == "OrGate":
                    o = 1.0 if any(x != 0 for x in multi) else 0.0
                elif t == "ExclusiveOr":
                    o = 1.0 if (multi[0] != 0) != (multi[1] != 0) else 0.0
                elif t == "Switch":
                    o = R("ON") if R("Control") != 0 else R("OFF")
                elif t == "HighLowLimiter":
                    hi, x, lo = R("High Limit"), R("Input"), R("Low Limit")
                    o = hi if hi < lo else min(max(x, lo), hi)
                elif t == "Within":
                    o = 1.0 if R("Low Limit") <= R("Input") <= R("High Limit") else 0.0
                elif t == "LinearConverter":
                    o = R("Zero") + R("Input") * R("Slope")
                elif t == "TwoPointLinearConverter":
                    i1, i2, o1, o2 = R("IN1"), R("IN2"), R("OUT1"), R("OUT2")
                    if i1 == i2:
                        raise ZeroDivisionError(f"{pname} seq {b['seq']} 2P-LC IN1 == IN2")
                    o = o1 + (R("Input") - i1) * (o2 - o1) / (i2 - i1)
                elif t == "TransferData":
                    o = R("Input")
                elif t == "Comparator":
                    plus, minus, tdb, rdb = R("Plus Input"), R("Minus Input"), R("Trigger DB"), R("Reset DB")
                    s = st.get("s", 0.0)
                    if plus > minus + tdb:
                        s = 1.0
                    elif plus < minus - rdb:
                        s = 0.0
                    st["s"] = s
                    o = s
                elif t == "DelayOnMake":
                    d, x = R("Delay (sec)"), R("Input") != 0
                    if x:
                        st["t"] = st.get("t", 0.0) + dt
                        o = 1.0 if st["t"] >= d else 0.0
                    else:
                        st["t"] = 0.0
                        o = 0.0
                elif t == "DelayOnBreak":
                    d, x = R("Delay (sec)"), R("Input") != 0
                    if x:
                        st["t"], st["o"] = 0.0, 1.0
                    elif st.get("o", 0.0):
                        st["t"] = st.get("t", 0.0) + dt
                        if st["t"] >= d:
                            st["o"] = 0.0
                    o = st.get("o", 0.0)
                elif t == "LatchGate":
                    s, r = R("SET") != 0, R("RESET") != 0
                    cur = st.get("o", 0.0)
                    if r:
                        cur = 0.0
                    elif s:
                        cur = 1.0
                    st["o"] = cur
                    o = cur
                elif t == "SingleShot":
                    x = R("Input") != 0
                    o = 1.0 if (x and not st.get("p", False)) else 0.0
                    st["p"] = x
                elif t == "Runtime":
                    if R("Input") != 0:
                        st["h"] = st.get("h", 0.0) + dt / 3600.0
                    o = st.get("h", 0.0)
                elif t == "AntiShortCycle":
                    want = R("In") != 0
                    cur = st.get("o", False)
                    age = st.get("age", 1e9) + dt
                    if want != cur and age >= (R("Off") if not cur else R("On")):
                        cur, age = want, 0.0
                    st["o"], st["age"] = cur, age
                    o = 1.0 if cur else 0.0
                elif t == "PID":
                    kp, ki, kd = R("Kp"), R("Ki"), R("Kd")
                    sp, fb = R("SP"), R("FB")
                    imax, ilim, stup, rst = R("I max"), R("I lim"), R("STUP"), R("Reset") != 0
                    e = fb - sp
                    i = st.get("i", stup)
                    if ki == 0 or (rst and not st.get("r", False)):
                        i = stup
                    else:
                        di = e * ki / 60.0 * dt
                        lim = imax / 60.0 * dt
                        di = max(-lim, min(lim, di))
                        i = max(-ilim, min(ilim, i + di))
                    st["r"] = rst
                    d = kd * (e - st.get("e", e))
                    st["e"], st["i"] = e, i
                    o = max(0.0, min(100.0, 50.0 + kp * e + i + d))
                else:
                    raise NotImplementedError(t)
                self._write(outs["Output"], o)
        self.t += dt

    def run(self, seconds, **forced):
        n = int(round(seconds / self.dt))
        for _ in range(n):
            self.scan()

    def scans(self, n):
        for _ in range(n):
            self.scan()
