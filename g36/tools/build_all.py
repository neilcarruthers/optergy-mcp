#!/usr/bin/env python3
"""Regenerate every importable program (spec JSON, points JSON, PT import zip) and the manifest.
OFFLINE ONLY. Usage: python3 tools/build_all.py   (from g36/)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import programs
import g36lib
gen = g36lib.gen

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "importable")


def main():
    reg, progs = programs.build_all()
    manifest = []
    for key, p in progs.items():
        errs, warns = p.build_zip(OUT)
        # round trip: decode the zip we just wrote and validate the decoded spec again
        dec = gen.decode_zip(os.path.join(OUT, p.name + ".zip"))
        derrs, _ = gen.validate(dec)
        assert not derrs, (p.name, derrs)
        nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
        manifest.append({"key": key, "project": p.name, "title": p.title, "logic_blocks": nb,
                         "validator_errors": len(errs), "roundtrip_decode_errors": len(derrs),
                         "validator_warnings": warns})
        print(f"{p.name:34s} blocks {nb:3d}  errors {len(errs)}  warnings {len(warns)}")
    json.dump({"av_next": reg.next["AV"], "bv_next": reg.next["BV"], "programs": manifest},
              open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    return progs


if __name__ == "__main__":
    main()
