"""
benchsim - ddcsim (tools/ddcsim.py) plus the Restrictor model and a parameter-parse cache.
OFFLINE ONLY. The Restrictor model is the one used by tests/test_vav.py (VSim): output is zero while Reset is FALSE,
otherwise the output slews toward the input at Maximum Up / Maximum Down per SECOND (units UNCONFIRMED).
Nothing in this file talks to a controller.
"""
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), "tools")
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "vendor"))
import ddcsim                                   # noqa: E402
import build_p864_project as gen                # noqa: E402

BIN_TYPES = ("BV", "BI", "BO")
_PARSE = {}


class BenchSim(ddcsim.Sim):
    def __init__(self, specs, points=None, dt=0.2):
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

    def _read(self, raw):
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

    def _restrictor(self, name, b):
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

    def advance(self, seconds, dt=None):
        """Run `seconds` of simulated time (optionally at a coarser dt for the multi-hour soak steps)."""
        old = self.dt
        if dt:
            self.dt = dt
        n = max(1, int(round(seconds / self.dt)))
        for _ in range(n):
            self.scan()
        self.dt = old
