#!/usr/bin/env python3
"""build_smoke - tier 2: smoke test of three REAL library programs (generic Trim and Respond, zone setpoints, one VAV loop program)
rebased to AV/BV 1600-1799 with the library's own build functions (base parameters). Writes bench/system_smoke/ (zips, spec, points,
points_smoke.csv), bench/system_smoke.json and bench/system_smoke.md. OFFLINE ONLY."""
import csv
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runner                                   # noqa: E402
from g36lib import Registry                     # noqa: E402
import prog_general as G                        # noqa: E402
import prog_zones as Z                          # noqa: E402
import prog_vav as V                            # noqa: E402

OUT = os.path.join(HERE, "system_smoke")
BASE = 1600


def R(key, tol=0.0, unc=None, mode="match", note=""):
    return dict(key=key, tol=tol, unc=unc, mode=mode, note=note, ref=None)


def S(wait, writes=None, read=None, text=""):
    return dict(wait=wait, writes=writes or {}, read=read or [], text=text)


def main():
    os.makedirs(OUT, exist_ok=True)
    reg = Registry(BASE, BASE)
    pt = G.prog_trim_respond_generic(reg)        # tools/prog_general.py  (area 'general')
    pz = Z.prog_zone_sp(reg)                     # tools/prog_zones.py    (area 'zones')
    pv = V.prog_loops(reg, False)                # tools/prog_vav.py      (area 'vav', cooling-only box, loops program)
    progs = [pt, pz, pv]
    assert reg.next["AV"] <= 1800 and reg.next["BV"] <= 1800, reg.next
    warns = {}
    for p in progs:
        errs, w = p.build_zip(OUT)
        assert not errs
        warns[p.name] = w
    print(f"smoke: AV {BASE}-{reg.next['AV'] - 1} ({reg.next['AV'] - BASE}), BV {BASE}-{reg.next['BV'] - 1} ({reg.next['BV'] - BASE})")
    # ---- points ----------------------------------------------------------------------------------
    written = set()
    for p in progs:
        for _, b in p.blocks:
            if b["type"] not in ("Input", "Output"):
                written.update(str(v) for v in b["outputs"].values())
    allp, seen = [], {}
    for p in progs:
        for q in p.points:
            if q["id"] in seen:
                continue
            seen[q["id"]] = q
            r = q["role"].rstrip("*")
            writable = q["id"] not in written and r in ("in", "par")
            init = q["default"] if (r in ("in", "par") and q["default"] is not None) else (q["default"] if q["default"] is not None else 0)
            if q["kind"] == "BV":
                init = int(bool(init))
            allp.append(dict(key=q["key"], id=q["id"], type=q["kind"], instance=int(q["id"].split("-")[1]), name=q["name"], unit=q["unit"] or "",
                             initial=init, writable=writable, role=("input" if writable else ("output" if r == "out" else "scratch")), program=p.name))
    allp.sort(key=lambda t: (t["type"], t["instance"]))
    # unique object names (BACnet object names are unique per device)
    names = {}
    for t in allp:
        names.setdefault(t["name"], []).append(t)
    for nm, ts in names.items():
        if len(ts) > 1:
            for t in ts:
                t["name"] = f"{nm} [{t['type']}-{t['instance']}]"
    with open(os.path.join(OUT, "points_smoke.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["object_type", "instance", "name", "units", "initial_value", "program", "role", "tester_writes"])
        for t in allp:
            w.writerow([t["type"], t["instance"], t["name"], t["unit"], t["initial"], t["program"], t["role"], "yes" if t["writable"] else "no"])

    import re
    anon = re.compile(r"^s\d+$")

    def keyed(progset):
        pts, ids, kid = [], set(), {}
        for p in progset:
            for q in p.points:
                if q["id"] in ids:
                    continue
                ids.add(q["id"])
                t = [x for x in allp if x["id"] == q["id"]][0]
                key = q["key"] if not anon.match(q["key"]) else f"{p.name}:{q['key']}"
                if key in kid:
                    raise AssertionError(("key clash", key))
                kid[key] = q["id"]
                pts.append(dict(t, key=key))
        for p in progset:           # shared points keep one key per id: the first program's
            pass
        return pts

    # ---- stimulus (from tests/test_general.py, tests/test_zones.py, tests/test_vav.py) --------------
    tr_steps = [
        S(3, dict(dev_cmd=0, dev_sts=0, R=2, td=10, t=10, ign=2), [R("sp", 1e-6, None, note="device off: SP0 = 120 Pa")], "init: shorten Td and T to 10 s each (defaults 300 s / 120 s)"),
        S(15, dict(dev_cmd=1, dev_sts=1), [R("sp", 1e-6, "U03", note="Td (10 s) + T (10 s) not yet elapsed: still SP0")], "device proven ON, R = 2 (= I): no step before Td + T"),
        S(10, {}, [R("sp", 1e-6, "U16", note="first step: R <= I -> SPtrim -10 -> 110")], "first T&R step (R = I = 2 trims)"),
        S(10, dict(R=3), [R("sp", 1e-6, "U16", note="R = 3: respond (3-2) x 15 = +15 -> 125")], "R = 3: one request above I responds"),
        S(10, dict(R=0), [R("sp", 1e-6, "U16", note="R = 0: trim -10 -> 115")], "R = 0 trims"),
        S(10, dict(R=25), [R("sp", 1e-6, "U16", note="(25-2) x 15 = 345 capped at SPres-max 37 -> 152")], "R = 25: response capped at SPres-max (37)"),
        S(3, dict(dev_cmd=0), [R("sp", 1e-6, None, note="command off -> SP0 immediately")], "device command off"),
        S(1, dict(td=300, t=120, R=0), [], "restore Td = 300, T = 120"),
    ]
    zs = []

    def zrow(mode, sc="", **kw):
        return S(3, dict(mode=mode, **kw), [R("thtg", 1e-5, "U01", note=sc), R("tclg", 1e-5, "U01")], f"mode {mode}")
    zs = [
        S(3, dict(mode=1, dl_level=0, adj_clg=0, adj_htg=0, adj_sgl=0, win_open=0), [R("thtg", 1e-5, None, note="occupied heating 21"), R("tclg", 1e-5, None, note="occupied cooling 24")], "Occupied Mode, no adjustment"),
        S(3, dict(mode=6), [R("thtg", 1e-5, "U02", note="unoccupied heating 16"), R("tclg", 1e-5, "U02", note="unoccupied cooling 32")], "Unoccupied Mode (6)"),
        S(3, dict(mode=2), [R("thtg", 1e-5, "U02", note="warm-up uses the occupied setpoints"), R("tclg", 1e-5, "U02")], "Warm-up Mode (2)"),
        S(3, dict(mode=3), [R("thtg", 1e-5, "U02"), R("tclg", 1e-5, "U02")], "Cool-down Mode (3)"),
        S(3, dict(mode=4), [R("thtg", 1e-5, "U02", note="setback: unoccupied setpoints"), R("tclg", 1e-5, "U02")], "Setback Mode (4)"),
        S(3, dict(mode=1, adj_clg=1), [R("thtg", 1e-5, None), R("tclg", 1e-5, None, note="24 + 1")], "local cooling adjustment +1 K"),
        S(3, dict(adj_clg=5), [R("tclg", 1e-5, None, note="limited at the occupied cooling high limit 27")], "adjustment +5 K is limited"),
        S(3, dict(adj_clg=0, dl_level=1), [R("thtg", 1e-5, None, note="21 - 0.5"), R("tclg", 1e-5, None, note="24 + 0.5")], "demand limit level 1"),
        S(3, dict(dl_level=3), [R("thtg", 1e-5, None, note="21 - 2"), R("tclg", 1e-5, None, note="24 + 2")], "demand limit level 3 (not cumulative)"),
        S(3, dict(dl_level=0, win_open=1), [R("thtg", 1e-5, None, note="window open heating setpoint 4"), R("tclg", 1e-5, None, note="window open cooling setpoint 49")], "window open"),
        S(3, dict(win_open=0, mode=1), [R("thtg", 1e-5, None), R("tclg", 1e-5, None)], "restore"),
    ]
    vs = [
        S(3, dict(mode=1, win_open=0, dl_level=0, adj_clg=0, adj_htg=0, tz=22.5, ki_c=0, ki_h=0, ki_d=0, rate=100000),
          [R("loop_c", 1e-4, None), R("loop_h", 1e-4, None), R("state", 1e-6, None, note="deadband = 2")], "occupied, Tz between 21 and 24, P-only loops, rate limit off"),
        S(8, dict(tz=25), [R("loop_c", 1e-4, "U06", note="E = 1 K x Kp 25 -> PID 75 -> 50 %"), R("loop_h", 1e-4, None), R("state", 1e-6, "U01", note="cooling = 3")], "Tz 1 K above the cooling setpoint"),
        S(8, dict(tz=26), [R("loop_c", 1e-4, "U06", note="100 % (clamped)"), R("state", 1e-6, "U01")], "Tz 2 K above"),
        S(8, dict(tz=20), [R("loop_c", 1e-4, "U06", note="wrong side of the setpoint: 0"), R("loop_h", 1e-4, "U06", note="Thtg 21 - 20 = 1 K -> 50 %"), R("state", 1e-6, "U01", note="heating = 1")], "Tz 1 K below the heating setpoint"),
        S(8, dict(tz=22.5), [R("loop_c", 1e-4, None), R("loop_h", 1e-4, None), R("state", 1e-6, None)], "back to deadband"),
        S(3, dict(rate=25, tz=26), [R("loop_c", 4.0, "U05", note="Restrictor 25 %/min = 0.417 per s: after ~3 s about 1 %")], "rate limit 25 %/min on, Tz 2 K above (start)"),
        S(30, {}, [R("loop_c", 4.0, "U05", note="~14 % after ~33 s (0.417 per second); a per-cycle Restrictor would be at 100 %")], "Restrictor slope check: 30 s later"),
        S(2, dict(rate=100000, tz=22.5), [], "release: rate limit off, deadband"),
        S(10, {}, [R("loop_c", 1e-4, None, note="back to 0"), R("loop_h", 1e-4, None), R("state", 1e-6, None)], "settle"),
    ]
    tests = []
    for tid, title, plist, steps, rules in (
        ("trim", "Generic Trim and Respond (g36_trim_respond)", [pt], tr_steps,
         ["sp must follow 120, 120, 110, 125, 115, 152, 120. Td and T are shortened to 10 s for the test and restored at the end."]),
        ("zone_sp", "Zone setpoints and modes (g36_zone_sp)", [pz], zs,
         ["thtg / tclg per Table 3.1.1.1 (21/24 occupied, 16/32 unoccupied), adjustment limits, demand limit, window."]),
        ("vav_loops", "VAV cooling-only loops fed by the zone setpoints (g36_zone_sp -> g36_vav_co_loops)", [pz, pv], vs,
         ["Loop % = 2 x Kp x E with Ki 0; state 1 heating / 2 deadband / 3 cooling; the last two steps exercise the Restrictor rate limit (U05)."])):
        pts = keyed(plist)
        for s in steps:
            for k in s["writes"]:
                assert k in {t["key"] for t in pts if t["writable"]}, (tid, k)
        keysets = {t["key"] for t in pts}
        st_json = []
        for n, s in enumerate(steps, 1):
            rds = []
            for r in s["read"]:
                assert r["key"] in keysets, (tid, r["key"])
                rds.append(dict(key=r["key"], mode="match", tol=r["tol"], unconfirmed=bool(r["unc"]), item=r["unc"], note=r["note"], ref_id=None))
            st_json.append(dict(id=f"{tid}.{n:02d}", text=s["text"], operator=None, writes=[dict(key=k, value=v) for k, v in s["writes"].items()],
                                wait_s=s["wait"], coarse=False, deferred=None, tag=None, read=rds))
        tj = dict(id=tid, title=title, programs=[p.name for p in plist], zips=[f"system_smoke/{p.name}.zip" for p in plist], points=pts,
                  steps=st_json, pass_rules=rules)
        rd, sn = runner.run_probe(tj, OUT)
        for s in tj["steps"]:
            for r in s["read"]:
                r["expect"] = round(rd[s["id"]][r["key"]], 6)
        wait = sum(s["wait_s"] for s in tj["steps"])
        nwr = sum(len(s["writes"]) for s in tj["steps"])
        est = wait + 4 * nwr + 2 * sum(1 for s in tj["steps"] if s["read"])
        tj["timing"] = dict(total_wait_s=wait, est_total_s=est, writes=nwr, steps=len(tj["steps"]))
        assert est <= 180, (tid, est)
        tests.append(tj)
        print(f"  {tid:10s} steps {len(tj['steps'])} est {est} s")
    meta = dict(band=[BASE, 1799], programs=[p.name for p in progs], av=[BASE, reg.next["AV"] - 1], bv=[BASE, reg.next["BV"] - 1],
                validator_warnings=warns, tolerance_note="analog tolerances are tight (1e-4) for P-only math; rate-limit readings use +-4",
                sim_dt_s=runner.SIM_DT)
    json.dump(dict(meta=meta, tests=tests), open(os.path.join(HERE, "system_smoke.json"), "w"), indent=1)
    write_md(meta, tests, allp)
    return 0


def fmt(v):
    return ("%g" % v) if isinstance(v, float) else str(v)


def write_md(meta, tests, allp):
    n_av = sum(1 for t in allp if t["type"] == "AV")
    n_bv = len(allp) - n_av
    L = ["# system_smoke - tier 2: minimal live smoke test of three real library programs", "",
         "**Offline pre-work; nothing here has been sent to any controller.** Do tier 1 (RUNBOOK.md) first: this tier assumes the delay, Comparator, Within, PID, 2P-LC, Latch, Restrictor and execution-order behaviours were measured there.", "",
         "## What and where", "",
         "Three real programs of the library, built with the library's own functions with base parameters (`Registry(1600, 1600)`) so they sit in **AV 1600-%d and BV 1600-%d** (inside the smoke band AV/BV 1600-1799, free of the demo's AV 1000-1046 / 1501-1543 and of the tier-1 band 1800-1899):" % (meta["av"][1], meta["bv"][1]), "",
         "| Order | Program (zip in `system_smoke/`) | Library source | Standard |", "|---|---|---|---|",
         "| 1 | `g36_trim_respond` | tools/prog_general.py `prog_trim_respond_generic` | 5.1.14 Trim & Respond (Informative Table 5.1.14.4 values) |",
         "| 2 | `g36_zone_sp` | tools/prog_zones.py `prog_zone_sp` | 5.3.2-5.3.3 zone setpoints, adjustment, demand limit, window |",
         "| 3 | `g36_vav_co_loops` | tools/prog_vav.py `prog_loops(reg, False)` | 5.3.4-5.3.5 loops/state, 5.5 airflow, damper (cooling-only box) |", "",
         f"Objects to create: **{n_av} AV + {n_bv} BV** (`system_smoke/points_smoke.csv`; shared points such as Zone temperature/setpoints/mode are created once). Per-program sidecars: `system_smoke/*.points.json`. Validator: 0 errors on all three zips (`verify_bench.py`); warnings are the library's intentional one-scan-lag notes.", "",
         "## Safety rules (same as RUNBOOK.md section 0)", "",
         "1. Only AV/BV 1600-1799 (this tier) and 1800-1899 (tier 1). Nothing outside; never touch the demo points or programs.",
         "2. No physical I/O: these programs reference only AV/BV (checked). Do not re-point any input/output to AI/AO/BI/BO. No Send to Controller / Activate DDC. Publish to **Local Device** only, with the owner's OK naming the three programs.",
         "3. Never delete anything. Mistakes go on the cleanup list.",
         "4. Stop and report on any surprise: Validate/Publish error, demo values changing, a reading that does not match its Expected cell (these are NOT unconfirmed-measurements unless flagged), a value outside the band.",
         "5. Pre-flight identical to RUNBOOK section 1 (fresh backup, program list, confirm AV/BV 1600-1799 unused). Release every P8 test write at the end (`null`).", "",
         "## Order", "",
         "1. Create the objects of `points_smoke.csv` (initial values as listed; the tester writes only `tester_writes = yes` rows).",
         "2. Import `g36_trim_respond.zip`, `g36_zone_sp.zip`, `g36_vav_co_loops.zip` (that order), Validate each (expect no errors), Publish each to Local Device (owner's OK).",
         "3. Run the three tests below (each under 3 minutes). Writes left to right; wait counted from the last write; record time and observed.", "",
         "Key names below are the library's program keys; the instance numbers and names are in `system_smoke.json` (`tests[].points`) and `points_smoke.csv`.", ""]
    for t in tests:
        L += [f"## Test {t['id']} - {t['title']}", "", "Pass rules: " + " ".join(t["pass_rules"]), f"Estimated live time: {t['timing']['est_total_s']} s.", "",
              "| Step | Writes | Wait s | Expected (model) | Observed | OK? |", "|---|---|---|---|---|---|"]
        ptid = {p["key"]: f"{p['type']}-{p['instance']}" for p in t["points"]}
        for s in t["steps"]:
            wr = "; ".join(f"{w['key']} ({ptid[w['key']]}) = {fmt(w['value'])}" for w in s["writes"]) or "-"
            rd = "; ".join(f"{r['key']} ({ptid[r['key']]}) = {fmt(r['expect'])}" + (f" +-{fmt(r['tol'])}" if r["tol"] > 1e-3 else "") + (f" [{r['item']}]" if r["item"] else "") + (f" ({r['note']})" if r["note"] else "") for r in s["read"]) or "-"
            L.append(f"| {s['id']} {s['text']} | {wr} | {fmt(s['wait_s'])} | {rd} | | |")
        L.append("")
    L += ["## Notes", "",
          "* `[U..]` marks readings that depend on a block behaviour tier 1 measures (U01 Comparator boundary, U02 Within, U03 delays, U05 Restrictor, U06 PID, U16 T&R pulse). If tier 1 showed DIFFERS for that item, a mismatch here is expected and is the knock-on effect to report.",
          "* The zone setpoint test needs no sensor; the VAV test writes Tz and the setpoints come from g36_zone_sp (shared points), so both programs must be published.",
          "* Not covered (the full system needs the 98-program build and real I/O): alarms, requests, AHU, plant, optimal start, retention over power loss.", "",
          "## Cleanup list for the owner", "",
          "Programs `g36_trim_respond`, `g36_zone_sp`, `g36_vav_co_loops`; all AV/BV in 1600-%d / 1600-%d (points_smoke.csv). Not deleted by the tester." % (meta["av"][1], meta["bv"][1]), ""]
    open(os.path.join(HERE, "system_smoke.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
