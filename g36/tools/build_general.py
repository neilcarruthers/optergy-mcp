#!/usr/bin/env python3
"""Build the 'general' (G36 5.1 / 5.4) programs: spec JSON, points JSON and Programming Tool import zips. OFFLINE ONLY.
Usage:  python3 tools/build_general.py [outdir]     (default: ../importable/general)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prog_general as G      # noqa: E402
import g36lib                 # noqa: E402

gen = g36lib.gen
ROOT = os.path.dirname(HERE)


def main(out=None):
    out = out or os.path.join(ROOT, "importable", "general")
    reg, progs = G.build_general()
    manifest = []
    for key, p in progs.items():
        errs, warns = p.build_zip(out)
        dec = gen.decode_zip(os.path.join(out, p.name + ".zip"))
        derrs, _ = gen.validate(dec)
        assert not derrs, (p.name, derrs)
        nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
        manifest.append(dict(key=key, project=p.name, title=p.title, logic_blocks=nb, validator_errors=len(errs),
                             roundtrip_errors=len(derrs), warnings=len(warns)))
        print(f"{p.name:32s} blocks {nb:4d} errors {len(errs)} warnings {len(warns)}")
    json.dump({"av_next": reg.next["AV"], "bv_next": reg.next["BV"], "programs": manifest},
              open(os.path.join(out, "manifest_general.json"), "w"), indent=1)
    return progs


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
