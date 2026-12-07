#!/usr/bin/env python3
"""check_interfaces.py - static interface check of the assembled Guideline 36 system (offline only).

Reads what build_system.py wrote under importable/system/ (system_map.json, <device>/<program>.spec.json and
<program>.points.json) and checks, from the PROGRAM FILES themselves:

  R1  every `IN (shared)` key (a point read through an Input tag of one program and also known to other programs / the
      system map) is produced by EXACTLY ONE program output (a block output bound to it), or is a parameter owned by a
      program (PAR, designer/operator value), or matches a declared external source (physical input, operator command,
      schedule, unused slot ...) in system_map.json "external_rules".  Produced AND declared external is an error;
      a point with two producing programs is an error.
  R2  instance numbers are unique per object type (AV, BV) within each logical device; every instance <= 1999; a key
      has the same instance number on every device where it appears (one instance system-wide).
  R3  no block writes an AI/BI point or any point that a program only declares as an Input (IN tag, not Output tag).
  R4  no two programs write the same output point (a single program may re-write its own scratch/self-feedback point).
  R5  the sequence numbers inside every program are unique (the generator validator is the authority; re-checked here).
  R6  info only: outputs nobody reads (kept, they are trend / operator points).

Usage:  python3 tools/check_interfaces.py [--dir importable/system] [--verbose]
Exit code 0 only when R1-R5 have no errors.
"""
import argparse
import collections
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = re.compile(r"^!?((?:AV|BV|AI|BI|AO|BO)-\d+)$")


def load(d):
    sysmap = json.load(open(os.path.join(d, "system_map.json")))
    progs = []
    for pr in sysmap["programs"]:
        base = os.path.join(d, pr["device"], pr["name"])
        spec = json.load(open(base + ".spec.json"))
        pts = json.load(open(base + ".points.json"))
        progs.append((pr, spec, pts))
    return sysmap, progs


def block_io(spec):
    """returns (writes: {point: [seq,...]}, reads: set, in_tags: set, out_tags: set, seqs: list)"""
    writes, reads, in_tags, out_tags, seqs = collections.defaultdict(list), set(), set(), set(), []
    for pg in spec["pages"]:
        for b in pg["blocks"]:
            t = b["type"]
            if t == "Input":
                in_tags.add(b["point"])
                continue
            if t == "Output":
                out_tags.add(b["point"])
                continue
            if t == "Comment":
                continue
            seqs.append(b["seq"])
            for v in b.get("inputs", {}).values():
                m = REF.match(str(v))
                if m:
                    reads.add(m.group(1))
            for v in b.get("outputs", {}).values():
                m = REF.match(str(v))
                if m:
                    writes[m.group(1)].append(b["seq"])
    return writes, reads, in_tags, out_tags, seqs


def run(d, verbose=False):
    sysmap, progs = load(d)
    ext_rules = [(re.compile(r), c, desc) for r, c, desc in sysmap["external_rules"]]

    def ext_of(canon):
        for rx, c, desc in ext_rules:
            if rx.search(canon):
                return c
        return None

    errors, warns = [], []
    writers = collections.defaultdict(set)         # canon -> {program}
    readers = collections.defaultdict(set)
    owners = collections.defaultdict(set)
    in_decl = collections.defaultdict(set)         # canon -> programs declaring it as an IN
    id_of = {}                                     # (device, id) -> canon
    canon_ids = collections.defaultdict(set)       # canon -> {id}
    n_prog = n_pts = 0
    by_id_all = {}
    for pr, spec, pts in progs:
        n_prog += 1
        writes, reads, in_tags, out_tags, seqs = block_io(spec)
        if len(seqs) != len(set(seqs)):
            errors.append(f"R5 {pr['name']}: duplicate block sequence numbers")
        by_id = {}
        for q in pts:
            by_id.setdefault(q["id"], []).append(q)
        by_id_all[pr["name"]] = by_id
        for pid, qs in by_id.items():
            canons = {q["canon"] for q in qs}
            if len(canons) > 1:
                errors.append(f"R2 {pr['name']}: {pid} carries several keys {sorted(canons)}")
            c = next(iter(canons))
            n_pts += 1
            key = (pr["device"], pid)
            if key in id_of and id_of[key] != c:
                errors.append(f"R2 device {pr['device']}: {pid} used by two different points: {id_of[key]} and {c} ({pr['name']})")
            id_of[key] = c
            canon_ids[c].add(pid)
            kind, inst = pid.split("-")
            if int(inst) > 1999:
                errors.append(f"R2 {pr['name']}: {pid} exceeds instance 1999")
            roles = {q["role"].rstrip("*") for q in qs}
            if "in" in roles:
                in_decl[c].add(pr["name"])
            if "par" in roles:
                owners[c].add(pr["name"])
        for pid in writes:
            if pid.split("-")[0] in ("AI", "BI"):
                errors.append(f"R3 {pr['name']}: block writes {pid} (AI/BI)")
            c = id_of.get((pr["device"], pid))
            if c is None:
                errors.append(f"R3 {pr['name']}: block writes {pid} which is not in the program's point list")
                continue
            writers[c].add(pr["name"])
            if pid in in_tags and pid not in out_tags and "in" in {q["role"].rstrip("*") for q in by_id_all[pr["name"]].get(pid, [])}:
                errors.append(f"R3 {pr['name']}: block writes {pid} ({c}) which the program declares only as an Input")
        for pid in reads:
            c = id_of.get((pr["device"], pid))
            if c:
                readers[c].add(pr["name"])
    # R2: one instance number per key system-wide
    for c, ids in canon_ids.items():
        if len(ids) > 1:
            errors.append(f"R2 key {c} has several instance numbers {sorted(ids)}")
    # R4 / R1
    pts_meta = {p["canon"]: p for p in sysmap["points"]}
    for c, w in sorted(writers.items()):
        if len(w) > 1:
            errors.append(f"R4 {c}: written by {len(w)} programs: {sorted(w)}")
    n_in = n_ext = n_prod = n_own = 0
    for c, ins in sorted(in_decl.items()):
        # only keys that are real shared keys matter; private inputs (name has a program prefix) are checked the same way
        n_in += 1
        w = writers.get(c, set())
        own = owners.get(c, set())
        ex = ext_of(c)
        if w:
            n_prod += 1
            if ex:
                errors.append(f"R1 {c}: produced by {sorted(w)} AND declared external ({ex})")
        elif own:
            n_own += 1
        elif ex:
            n_ext += 1
        else:
            errors.append(f"R1 {c}: IN of {sorted(ins)[:3]}{'...' if len(ins) > 3 else ''} has no producer and is not a declared external")
    # info: unread outputs
    unread = [c for c in writers if not readers.get(c) and not in_decl.get(c)]
    return dict(errors=errors, warns=warns, programs=n_prog, points=len(canon_ids), ins=n_in, produced=n_prod,
                par_owned=n_own, external=n_ext, unread_outputs=len(unread), sysmap=sysmap)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(ROOT, "importable", "system"))
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    r = run(a.dir, a.verbose)
    for e in r["errors"]:
        print("ERROR", e)
    print(f"programs {r['programs']}  distinct points {r['points']}  IN keys {r['ins']} "
          f"(produced by a program {r['produced']}, parameter-owned {r['par_owned']}, declared external {r['external']})  "
          f"unread outputs (info) {r['unread_outputs']}")
    print(f"interface check: {len(r['errors'])} error(s)")
    return 1 if r["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
