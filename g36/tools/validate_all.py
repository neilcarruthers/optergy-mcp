#!/usr/bin/env python3
"""validate_all.py - run the plugin generator's validator on EVERY program of the library (offline).

  * the area templates, built the way each area's own tests build them (standalone defaults);
  * every program under importable/<area>/ and importable/system/<device>/ : spec JSON validated, and the zip decoded
    and validated again (round trip).
Prints the error / warning counts per group; exit code 1 when any validator error is found.
Usage: python3 tools/validate_all.py"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_system as B                      # noqa: E402  (installs the share-key instrumentation first)
import prog_general, prog_zones, prog_vav, prog_ahu_a, prog_ahu_b, prog_hwplant   # noqa: E402

gen = B.gen


def main():
    total = errs = warns = 0
    rows = []
    areas = {"general": prog_general.build_general()[1], "zones": prog_zones.build_all()[1],
             "vav_co": prog_vav.build("co")[1], "vav_rh": prog_vav.build("rh")[1], "ahu_a": prog_ahu_a.build()[1],
             "ahu_b": prog_ahu_b.build()[1], "hwplant": prog_hwplant.build_all()[1]}
    for a, progs in areas.items():
        e = w = 0
        for p in progs.values():
            pe, pw = p.validate()
            e += len(pe)
            w += len(pw)
            total += 1
            for x in pe:
                print("ERROR", a, p.name, x)
        rows.append((f"templates {a}", len(progs), e, w))
        errs += e
        warns += w
    for grp in sorted(glob.glob(os.path.join(ROOT, "importable", "*"))):
        zips = sorted(glob.glob(os.path.join(grp, "**", "*.zip"), recursive=True))
        if not zips:
            continue
        e = w = 0
        for z in zips:
            spec = gen.load_spec(z[:-4] + ".spec.json")
            pe, pw = gen.validate(spec)
            de, _ = gen.validate(gen.decode_zip(z))
            e += len(pe) + len(de)
            w += len(pw)
            for x in pe + de:
                print("ERROR", z, x)
        rows.append((f"importable/{os.path.relpath(grp, os.path.join(ROOT, 'importable'))}", len(zips), e, w))
        total += len(zips)
        errs += e
        warns += w
    for name, n, e, w in rows:
        print(f"{name:28s} programs {n:4d}  validator errors {e}  warnings {w}")
    print(f"TOTAL program checks {total}, validator errors {errs}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
