#!/usr/bin/env python3
"""verify_bench - offline verification of the bench deliverables (tier 1 probes and tier 2 smoke).
  1. plugin validator: 0 errors on every zip (decoded) and every spec; warnings printed as counts.
  2. instance ranges: every point referenced by any program/manifest/CSV is an AV or BV inside its band; no AI/AO/BI/BO, no
     remote device, no explicit write priority; probe sub-ranges do not overlap; demo ranges untouched.
  3. ddcsim (+Restrictor) re-runs every stimulus read from probes.json / system_smoke.json and compares with the expected tables;
     the timing-sensitive readings are re-run with every wait shortened and lengthened (jitter) and must still match.
Exit code 1 on any failure. OFFLINE ONLY."""
import csv
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import runner                                   # noqa: E402
from benchsim import gen                        # noqa: E402

fails = []


def fail(msg):
    fails.append(msg)
    print("FAIL", msg)


def refs_of_spec(spec):
    """all point references (type, instance, device, priority) used by any pin of a (decoded or loaded) spec"""
    out = []
    for pg in spec["pages"]:
        for b in pg["blocks"]:
            if b["type"] == "Comment":
                continue
            if b["type"] in ("Input", "Output"):
                raws = [b.get("point")]
            else:
                raws = [v for _, v in b["inputs"]] + [v for _, v in b["outputs"]]
            for raw in raws:
                pp = gen.parse_param(raw)
                if pp["kind"] == "point":
                    out.append(pp)
                elif pp["kind"] == "branch":
                    out.append(pp)
    return out


def check_zip_dir(zdir, band_av, band_bv, label):
    n = 0
    for z in sorted(glob.glob(os.path.join(zdir, "*.zip"))):
        n += 1
        name = os.path.basename(z)
        dec = gen.decode_zip(z)
        e, w = gen.validate(dec)
        if e:
            fail(f"{label} {name}: validator errors {e}")
        sp = gen.load_spec(z[:-4] + ".spec.json")
        e2, w2 = gen.validate(sp)
        if e2:
            fail(f"{label} {name}: spec validator errors {e2}")
        for spec, src in ((dec, "zip"), (sp, "spec")):
            for pp in refs_of_spec(spec):
                if pp["kind"] != "point":
                    fail(f"{label} {name} ({src}): branch point used")
                    continue
                if pp["type"] not in ("AV", "BV"):
                    fail(f"{label} {name} ({src}): physical/other object {pp['type']}-{pp['instance']}")
                lo, hi = band_av if pp["type"] == "AV" else band_bv
                if not lo <= pp["instance"] <= hi:
                    fail(f"{label} {name} ({src}): {pp['type']}-{pp['instance']} outside {lo}-{hi}")
                if pp["device"] != -1:
                    fail(f"{label} {name} ({src}): remote device reference")
                if pp["priority"] != -1:
                    fail(f"{label} {name} ({src}): explicit priority")
        print(f"  {label} {name:30s} validator errors 0, warnings {len(w)}")
    return n


def compare(pj, zdir, label):
    nread = 0
    base, snaps = runner.run_probe(pj, zdir)
    runs = [("nominal", base, snaps)]
    # every wait shortened / lengthened by 0.5 s (systematic), and alternately +-2 s (each wait up to 30 % off, max 2 s)
    for j, alt in ((+0.5, False), (-0.5, False), (+2.0, True), (-2.0, True)):
        rd, sn = runner.run_probe(pj, zdir, jitter=j, alt=alt)
        runs.append((f"jitter {j:+.0f}s{' alternating' if alt else ' all waits'}", rd, sn))
    for rname, rd, sn in runs:
        for st in pj["steps"]:
            for r in st["read"]:
                val = rd[st["id"]][r["key"]]
                m = r["mode"]
                tol = max(r["tol"], 1e-6)
                if m == "record":
                    continue
                if m == "match":
                    obs = val
                elif m == "delta":
                    obs = val - sn[r["ref_id"]][r["key"]]
                elif m == "same_as":
                    obs = val - sn[r["ref_id"]][r["key"]]
                    exp = 0.0
                    if abs(obs - exp) > tol:
                        fail(f"{label} {st['id']} {r['key']} [{rname}]: not equal to reference ({obs})")
                    continue
                exp = r["expect"]
                if abs(obs - exp) > tol + 1e-9:
                    # a jittered run may legitimately miss a reading whose tolerance is not meant for it; report as failure to retune
                    fail(f"{label} {st['id']} {r['key']} [{rname}]: model {obs:g} vs expected {exp:g} +-{tol:g}")
                if rname == "nominal":
                    nread += 1
    return nread


def main():
    pr = json.load(open(os.path.join(HERE, "probes.json")))
    print("== 1/2 validator + ranges (tier 1)")
    nz = check_zip_dir(os.path.join(HERE, "zips"), (1800, 1899), (1800, 1899), "probe")
    # per-probe ranges and CSV
    seen = {}
    for p in pr["probes"]:
        for pt in p["points"]:
            key = (pt["type"], pt["instance"])
            if key in seen:
                fail(f"point {key} used by probes {seen[key]} and {p['id']}")
            seen[key] = p["id"]
            ar = p["av_range"] if pt["type"] == "AV" else p["bv_range"]
            if not ar or not ar[0] <= pt["instance"] <= ar[1]:
                fail(f"{p['id']}: {key} outside its sub-range {ar}")
            if not 1800 <= pt["instance"] <= 1899:
                fail(f"{p['id']}: {key} outside 1800-1899")
    rows = list(csv.DictReader(open(os.path.join(HERE, "points.csv"))))
    csvkeys = {(r["object_type"], int(r["instance"])) for r in rows}
    if len(csvkeys) != len(rows):
        fail("points.csv has duplicate (type, instance)")
    if csvkeys != set(seen):
        fail(f"points.csv differs from probes.json: {sorted(csvkeys ^ set(seen))[:5]}")
    for t, i in csvkeys:
        if not 1800 <= i <= 1899:
            fail(f"points.csv {t}-{i} outside band")
        if t not in ("AV", "BV"):
            fail(f"points.csv type {t}")
    sub = sorted((p["av_range"] for p in pr["probes"] if p["av_range"]))
    for a, b in zip(sub, sub[1:]):
        if a[1] >= b[0]:
            fail(f"AV sub-ranges overlap {a} {b}")
    sub = sorted((p["bv_range"] for p in pr["probes"] if p["bv_range"]))
    for a, b in zip(sub, sub[1:]):
        if a[1] >= b[0]:
            fail(f"BV sub-ranges overlap {a} {b}")
    demo = [(1000, 1046), (1501, 1543)]
    for t, i in csvkeys:
        for lo, hi in demo:
            if lo <= i <= hi:
                fail(f"{t}-{i} overlaps the demo band {lo}-{hi}")
    print(f"  {nz} probe zips, {len(csvkeys)} points, all inside AV/BV 1800-1899; sub-ranges disjoint")
    print("== 3 ddcsim vs expected tables (tier 1), nominal + timing jitter (all waits +-0.5 s; alternating +-2 s)")
    tot = 0
    for p in pr["probes"]:
        before = len(fails)
        n = compare(p, os.path.join(HERE, "zips"), p["id"])
        tot += n
        print(f"  {p['id']:8s} {n:3d} readings checked, {'OK' if len(fails) == before else 'FAILURES'}  est {p['timing']['est_total_s']} s")
        # steps write only tester-writable points
        wr = {pt["key"] for pt in p["points"] if pt["writable"]}
        for st in p["steps"]:
            for w in st["writes"]:
                if w["key"] not in wr:
                    fail(f"{p['id']} {st['id']} writes non-writable {w['key']}")
        if p["timing"]["est_total_s"] > 180:
            fail(f"{p['id']} too long")
    print(f"  total readings compared (nominal): {tot}")
    # tier 2
    sm = os.path.join(HERE, "system_smoke.json")
    if os.path.exists(sm):
        s = json.load(open(sm))
        print("== tier 2 (system_smoke, band AV/BV 1600-1799)")
        nz2 = check_zip_dir(os.path.join(HERE, "system_smoke"), (1600, 1799), (1600, 1799), "smoke")
        for t in s["tests"]:
            before = len(fails)
            n = compare(t, os.path.join(HERE, "system_smoke"), "smoke " + t["id"])
            print(f"  {t['id']:10s} {n:3d} readings checked, {'OK' if len(fails) == before else 'FAILURES'}")
        rows = list(csv.DictReader(open(os.path.join(HERE, "system_smoke", "points_smoke.csv"))))
        for r in rows:
            i = int(r["instance"])
            if not 1600 <= i <= 1799 or r["object_type"] not in ("AV", "BV"):
                fail(f"points_smoke.csv {r['object_type']}-{i} outside band")
            for lo, hi in demo:
                if lo <= i <= hi:
                    fail(f"smoke {i} overlaps demo")
        print(f"  {nz2} smoke zips, {len(rows)} points")
    print("RESULT:", "ALL CHECKS PASSED" if not fails else f"{len(fails)} FAILURE(S)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
