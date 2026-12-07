#!/usr/bin/env python3
"""Pre-deployment check for a G36 system build: what will load each engine, and what to watch while publishing.

    python3 tools/deploy_check.py [importable/system] [--target proton|p864] [--json]

Reports, per logical device: programs, logic blocks, AV/BV objects and the publish order. Flags:
- everything on one Proton: Optergy describes Proton/Enterprise-hosted objects as "suitable in small numbers where there is no
  dedicated controller, or for non-critical items", and DDC cycle time grows with block count (Help Guide 15.2);
- delay constants above 2,147,483 s (2^31 ms), which a signed 32-bit millisecond timer cannot hold (unconfirmed engine behaviour;
  the bench probe g36t_dlong tests it);
- points written by more than one program on the same device (last writer in the scan wins);
- programs flagged for the wrong target ("864":1 zips do not publish on a Proton; "864":0 zips are not P864 programs).
Offline only: reads the build folder, never talks to a controller.
"""

from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAX_MS_SIGNED = 2 ** 31 - 1
DELAY_PORTS = {"Delay (sec)"}


def _refs(block, side):
    return {k: v for k, v in (block.get(side) or {}).items() if isinstance(v, str)}


def check(build_dir: str, target: str = "proton") -> dict:
    man_path = os.path.join(build_dir, "manifest.json")
    if not os.path.exists(man_path):
        raise SystemExit(f"{man_path} not found - run tools/build_system.py first")
    man = json.load(open(man_path))
    devices = man["devices"]
    progs = sorted(man["programs"], key=lambda p: (p["device"], p.get("order", 0), p["name"]))
    findings: list[dict] = []
    writers: dict[tuple, list] = collections.defaultdict(list)
    flags = collections.Counter()
    for p in progs:
        base = os.path.join(build_dir, p["file"][:-4])
        spec = json.load(open(base + ".spec.json"))
        with zipfile.ZipFile(base + ".zip") as z:
            flag = json.loads(z.read("project.json")).get("864")
        flags[flag] += 1
        want = 0 if target == "proton" else 1
        if flag != want:
            findings.append({"level": "error", "program": p["name"],
                             "issue": f'project.json "864":{flag} but target is {target} (needs "864":{want})'})
        for pg in spec["pages"]:
            for b in pg["blocks"]:
                for port, v in _refs(b, "inputs").items():
                    if port in DELAY_PORTS and re.fullmatch(r"-?\d+(\.\d+)?", v) and float(v) * 1000 > MAX_MS_SIGNED:
                        findings.append({"level": "warn", "program": p["name"],
                                         "issue": f"{b['type']} seq {b.get('seq')} delay {v} s exceeds 2^31 ms (engine timer behaviour unconfirmed)"})
                for v in _refs(b, "outputs").values():
                    if re.fullmatch(r"(AV|BV|AO|BO)-\d+", v):
                        writers[(p["device"], v)].append(p["name"])
    multi = {f"{d} {pt}": sorted(set(w)) for (d, pt), w in writers.items() if len(set(w)) > 1}
    for k, w in sorted(multi.items()):
        findings.append({"level": "info", "program": ", ".join(w), "issue": f"{k} written by {len(w)} programs (last in scan wins)"})
    total_blocks = sum(d["blocks"] for d in devices.values())
    if target == "proton" and len(devices) > 1:
        findings.insert(0, {"level": "warn", "program": "*",
                            "issue": f"{len(devices)} logical devices and {total_blocks} blocks would all run on the Proton's own engine. "
                                     "Optergy positions Proton-hosted objects for small numbers or non-critical items, and cycle time grows "
                                     "with block count. Deploy one logical device per P864 (build with G36_P864=1), or pilot one device on "
                                     "the Proton and read the Programming Tool log cycle time before adding more."})
    order = [{"step": i + 1, "device": p["device"], "program": p["name"], "blocks": p["blocks"]} for i, p in enumerate(progs)]
    return {"target": target, "devices": devices, "total_blocks": total_blocks, "programs": len(progs),
            "project_flags": dict(flags), "findings": findings, "publish_order": order,
            "after_each_publish": ["Activity and Monitoring > Log Viewer > Programming Tool log: new 'Sequence ... Total ...' lines keep "
                                   "arriving and Total stays under the cycle time",
                                   "a known running program (e.g. an energy accumulator) still changes",
                                   "on failure: stop, restore the backup, report the last program published"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("build", nargs="?", default=os.path.join(ROOT, "importable", "system"))
    ap.add_argument("--target", choices=("proton", "p864"), default="proton")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    r = check(a.build, a.target)
    if a.json:
        print(json.dumps(r, indent=1))
        return 0
    print(f"{r['programs']} programs, {r['total_blocks']} blocks, target {r['target']}, project flags {r['project_flags']}")
    print("device  programs  blocks    AV    BV")
    for d, v in r["devices"].items():
        print(f"{d:6} {v['programs']:6} {v['blocks']:8} {v['AV']:5} {v['BV']:5}")
    for f in r["findings"]:
        print(f"[{f['level']}] {f['program']}: {f['issue']}")
    return 1 if any(f["level"] == "error" for f in r["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
