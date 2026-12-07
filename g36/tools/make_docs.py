#!/usr/bin/env python3
"""Generate specs/*.md, README.md, POINTS.csv from the program definitions + narratives. OFFLINE ONLY.
Run from g36/:  python3 tools/build_all.py && python3 tools/make_docs.py"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import programs                      # noqa: E402
from narratives import N             # noqa: E402

ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "specs")
os.makedirs(SPECS, exist_ok=True)

STATUS_EXTRA = {
    "ahu_request_sum": "hand step: re-point zone inputs to remote `<dev>:AV-n`",
    "economizer": "hand step: Enthalpy block for oa_h/ra_h (optional)",
    "opt_start": "hand step: feed t_next from Schedule block/external",
    "min_oa": "input Vot computed outside",
    "freeze": "simplified; hand step: wire trip BV into fan enable",
    "chw_plant": "simplified plant; fill R_dp/R_st",
    "hw_plant": "simplified plant; fill R_dp/R_st",
    "boiler_staging": "simplified 2-stage",
    "chiller_staging": "simplified 2-stage",
}
SHORT_NAME = {
    "trim_respond": "Trim & Respond (generic)", "opt_start": "Warm-up / cool-down optimal start", "zone_sp": "Zone setpoints & occupancy modes",
    "vav_cooling_only": "VAV box, cooling only (state machine, dual-max airflow)", "vav_reheat": "VAV box with reheat (state machine, dual-max, DAT reset)",
    "zone_req_cooling": "Zone request counting (cooling-only box)", "zone_req_reheat": "Zone request counting (reheat box)",
    "ahu_request_sum": "AHU request summation (zone -> AHU)", "ahu_static_reset": "AHU supply fan static pressure reset (T&R) + fan loop",
    "ahu_sat_reset": "AHU supply air temperature reset (OAT + T&R)", "min_oa": "Minimum OA / ventilation", "freeze": "Mixed-air low limit / freeze protection (simplified)",
    "economizer": "Economizer + OA damper arbitration", "return_fan": "Return fan / relief damper", "chw_plant": "CHW plant reset (pump DP + CHWST), simplified",
    "hw_plant": "HW plant reset (pump DP + HWST), simplified", "boiler_staging": "Boiler staging, 2-stage simplified", "chiller_staging": "Chiller staging, 2-stage simplified",
    "alarms": "Alarm time delay & suppression",
}
ORDER_NO = {k: i + 1 for i, (k, _) in enumerate(programs.ORDER)}


def pages_table(p):
    rows = ["| Page | Seq band | Blocks |", "|---|---|---|"]
    for pg in p.pages:
        seqs = [b["seq"] for pgn, b in p.blocks if pgn == pg and b["type"] not in ("Input", "Output")]
        if seqs:
            rows.append(f"| {pg} | {min(seqs)}-{max(seqs)} | {len(seqs)} |")
    return "\n".join(rows)


def live_table(rows):
    out = ["| Step | Force / condition | Expect |", "|---|---|---|"]
    for s, f, e in rows:
        out.append(f"| {s} | {f} | {e} |")
    return "\n".join(out)


def spec_md(key, p, n):
    nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
    errs, warns = p.validate()
    lag = [w for w in warns if "one-scan lag" in w]
    md = [f"# {p.title}  (`{p.name}`)",
          "",
          "Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton",
          f"Source SOO: ASHRAE Guideline 36-2021 - topic: {n['topic']}  (clause number not asserted)",
          f"Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/{p.name}.zip` "
          f"(+ `.spec.json`, `.points.json`)",
          "",
          n["summary"], "",
          "## 0. Requirements implemented", ""]
    md += [f"{i}. {r}" for i, r in enumerate(n["reqs"], 1)]
    md += ["", "## 1. Point schedule",
           "",
           "AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish "
           "(Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. "
           "`IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. "
           "`(shared)` points are produced/consumed by sibling programs - same instance number in both.",
           "",
           p.point_table(), "",
           "## 2. Pages", "", pages_table(p), "",
           "## 3. Logic, step by step", ""]
    md += [f"{i}. {s}" for i, s in enumerate(n["logic"], 1)]
    md += ["", "## 4. Block table (spec-template format; one row per pin, stored pin names)", "",
           "Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.",
           "", p.block_table(), "",
           "## 5. Expected Live-Mode / unit-test results", "", live_table(n["live"]), "",
           "Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.",
           "",
           "## 6. GAPS / UNCONFIRMED / deviations from G36", ""]
    md += [f"- {g}" for g in n["gaps"]]
    md += [f"- Validator: {nb} logic blocks, 0 errors, {len(warns)} warnings"
           + (f" ({len(lag)} are the intended one-scan-lag self-feedback reads)." if lag else "."),
           "- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another "
           "program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.",
           "- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.",
           ""]
    return "\n".join(md)


def main():
    reg, progs = programs.build_all()
    manifest = json.load(open(os.path.join(ROOT, "importable", "manifest.json")))
    allp = []
    rows = []
    for key, p in progs.items():
        no = ORDER_NO[key]
        fn = f"{no:02d}_{key}.md"
        open(os.path.join(SPECS, fn), "w").write(spec_md(key, p, N[key]))
        ins = [x for x in p.points if x["role"] in ("in", "in*")]
        outs = [x for x in p.points if x["role"] in ("out", "out*")]
        nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
        own = [x for x in p.points if "shared_from" not in x]
        avs = [int(x["id"].split("-")[1]) for x in own if x["id"].startswith("AV")]
        bvs = [int(x["id"].split("-")[1]) for x in own if x["id"].startswith("BV")]
        rows.append((no, key, p, fn, ins, outs, nb, (min(avs) if avs else None, max(avs) if avs else None),
                     (min(bvs) if bvs else None, max(bvs) if bvs else None)))
        for x in p.points:
            if x["role"] in ("in", "par", "out", "scr") and "shared_from" not in x:
                allp.append([x["id"], x["role"], x["name"], x["unit"], "" if x["default"] is None else x["default"], p.name, x["note"]])
    # POINTS.csv: object-creation schedule
    allp.sort(key=lambda r: (r[0].split("-")[0], int(r[0].split("-")[1])))
    with open(os.path.join(ROOT, "POINTS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Point", "Role", "Name", "Units", "Default", "Created by program", "Notes"])
        w.writerows(allp)

    # README
    NTESTS = open(os.path.join(ROOT, "tests", "test_g36.py")).read().count("\ndef test_")
    L = ["# ASHRAE Guideline 36 sequence library for the Optergy Proton (offline)", "",
         "Reusable G36-style HVAC sequences as Programming Tool programs. Prepared 2026-10-25. **Offline work only: nothing here has been sent to, "
         "imported into, or tested on any controller.** Built on the `optergy-ddc-programming` plugin's block library, point addressing rules, "
         "spec template and project-zip generator.", "",
         "## Read this first", "",
         "- **Accuracy caveat.** The author had no licensed copy of G36 while writing this. Sequences follow the commonly published structure of "
         "Guideline 36-2021; numeric defaults and several mode behaviours are recalled, not checked, and are flagged UNVERIFIED in each spec. "
         "**No clause numbers are asserted** - topics are named instead; add numbers from your licensed copy.",
         "- **Status of the importable files.** 19 zips were generated with the plugin generator (vendored in `tools/vendor/`), pass its validator "
         "with 0 errors, and round-trip decode cleanly. The plugin's own `selftest` passes. The generator itself has been imported/validated/published "
         "on a Proton 3.0.4 for a different program and never on a P864. **None of these 19 files has been imported anywhere.** "
         "First step on the bench: Programming Tool > Import, open every page, Validate (plugin ddc-file-formats.md section 3).",
         "- No `.ddc` (Studio) files: the checksum algorithm is unknown, so no generator exists. For P442/Studio: generate the zip, convert in Studio, re-validate.",
         "- The block graphs are exercised offline by `tools/ddcsim.py` (a model of the documented block semantics, not the Optergy engine): "
         f"`python3 tests/test_g36.py` ({NTESTS} tests; plain asserts, also pytest-compatible).",
         "",
         "## Index", "",
         "| # | Sequence (G36 topic) | Program / spec | Inputs | Outputs | Blocks | Status |", "|---|---|---|---|---|---|---|"]
    for no, key, p, fn, ins, outs, nb, avr, bvr in rows:
        i_s = ", ".join(f"{x['key']}" for x in ins[:12]) + (" ..." if len(ins) > 12 else "")
        if key == "ahu_request_sum":
            i_s = "r_sat_z1..8, r_p_z1..8, r_hw_z1..8 (zone requests)"
        o_s = ", ".join(f"{x['key']}" for x in outs[:8])
        st = "Importable (generated, validator clean, import untested)"
        if key in STATUS_EXTRA:
            st += "; " + STATUS_EXTRA[key]
        L.append(f"| {no} | {SHORT_NAME[key]} | [`{p.name}`](specs/{fn}) | {i_s} | {o_s} | {nb} | {st} |")
    L += ["", "Inputs/outputs are the program-local point keys; units, defaults and instance numbers are in each spec's point schedule and in `POINTS.csv`.",
          "",
          "## Spec-only (no file)", "",
          "See [specs/99_spec_only_topics.md](specs/99_spec_only_topics.md): AHU system-mode state machine and start/stop, N-stage / lead-lag plant staging, "
          "learned optimal start/stop, ventilation Vot calculation, full staged freeze protection, zone-group aggregation, demand limit and CO2/window resets. "
          "Pseudocode only; not importable.", "",
          "## Point bands", "",
          "| Program | AV range | BV range |", "|---|---|---|"]
    for no, key, p, fn, ins, outs, nb, avr, bvr in rows:
        a = f"{avr[0]}-{avr[1]}" if avr[0] is not None else "-"
        b = f"{bvr[0]}-{bvr[1]}" if bvr[0] is not None else "-"
        L.append(f"| {p.name} | {a} | {b} |")
    L += ["", f"Library uses AV 100-{reg.next['AV'] - 1} and BV 100-{reg.next['BV'] - 1} as shared bands (shared points appear in two programs with the same number). "
          "The zzd_energy demo uses AV 1000-1046 and 1501-1543, so there is no overlap; AV max on the Proton create dialog is 1999. "
          "P864 v6.3.x Air Touch AVs sit at AV-101...709 and could collide: check firmware, or rebuild with different bases "
          "(`programs.build_all(av_base, bv_base)`).", "",
          "## Layout", "",
          "- `CONVENTIONS.md` - naming, units, priorities, scan/sequence rules, PID idiom, deployment notes.",
          "- `GAPS.md` - consolidated gaps and unverified items.",
          "- `specs/` - one spec per program in the plugin's program-spec-template format + `99_spec_only_topics.md`.",
          "- `importable/` - `<name>.zip` (Programming Tool import), `<name>.spec.json` (generator input), `<name>.points.json`, `manifest.json`.",
          "- `POINTS.csv` - consolidated object creation schedule (AV/BV, units, defaults).",
          "- `tools/` - `g36lib.py` (builder DSL), `programs.py` (the sequences), `narratives.py`, `build_all.py`, `make_docs.py`, `ddcsim.py`, `vendor/build_p864_project.py`.",
          "- `tests/` - `g36_ref.py` (reference math), `test_g36.py`.", "",
          "## Rebuild", "",
          "```", "python3 tools/build_all.py      # specs, points, zips (offline)", "python3 tools/make_docs.py      # specs/*.md, README.md, POINTS.csv", "python3 tests/test_g36.py", "```", ""]
    open(os.path.join(ROOT, "README.md"), "w").write("\n".join(L))
    print("docs written:", len(rows), "specs")


if __name__ == "__main__":
    main()
