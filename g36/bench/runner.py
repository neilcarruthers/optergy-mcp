"""runner - runs a probe (as described in probes.json) through benchsim and returns the model readings.
Used by build_bench.py (to fill the expected values) and verify_bench.py (to check them again, with timing jitter).
OFFLINE ONLY."""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from benchsim import BenchSim                       # noqa: E402

SIM_DT = 0.2          # modelled PT cycle (s)
WRITE_GAP = 1.0       # the operator writes points seconds apart: the sim runs 1 s between consecutive writes
SETTLE = 3.0          # publish -> first step


def run_probe(pj, zdir, jitter=0.0, order=None, coarse_dt=60.0, alt=False):
    """Return (readings, snaps). readings[step_id][key] = model value at the end of the step; snaps[step_id] = all values."""
    progs = order or pj["programs"]
    specs = [os.path.join(zdir, p + ".spec.json") for p in progs]
    pts = [os.path.join(zdir, p + ".points.json") for p in progs]
    sim = BenchSim(specs, pts, SIM_DT)
    kid = {p["key"]: p["id"] for p in pj["points"]}
    sim.advance(SETTLE)
    readings, snaps = {}, {}
    for n_st, st in enumerate(pj["steps"]):
        sgn = (1 if n_st % 2 == 0 else -1) if alt else 1
        items = list(st["writes"].items()) if isinstance(st["writes"], dict) else [(w["key"], w["value"]) for w in st["writes"]]
        for i, (k, v) in enumerate(items):
            if i:
                sim.advance(WRITE_GAP)
            sim.put(kid[k], v)
        w = st["wait_s"]
        if jitter and not st.get("coarse") and w > 0:
            w = max(SIM_DT, w + sgn * (1 if jitter > 0 else -1) * min(abs(jitter), 0.3 * w))
        if w > 0:
            sim.advance(w, coarse_dt if st.get("coarse") else None)
        snaps[st["id"]] = {k: sim.get(i) for k, i in kid.items()}
        readings[st["id"]] = {r["key"]: sim.get(kid[r["key"]]) for r in st["read"]}
    return readings, snaps


def expected_for(rd, snaps, val):
    """expected value of one reading given the model value `val`."""
    if rd["mode"] == "delta":
        return val - snaps[rd["ref_id"]][rd["key"]]
    if rd["mode"] == "same_as":
        return snaps[rd["ref_id"]][rd["key"]]
    return val
