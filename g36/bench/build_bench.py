#!/usr/bin/env python3
"""build_bench - builds the g36t_* probe programs, probes.json, points.csv, README.md, RUNBOOK.md and RESULTS_TEMPLATE.md.
OFFLINE ONLY: nothing here connects to a controller or a browser. Usage:  python3 bench/build_bench.py"""
import csv
import itertools
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import probes_def as D                      # noqa: E402
import runner                               # noqa: E402
from g36lib import Registry, gen            # noqa: E402

ZDIR = os.path.join(HERE, "zips")
AV_LO, AV_HI, BV_LO, BV_HI = 1800, 1899, 1800, 1899
ANON = re.compile(r"^s\d+$")


def build_programs(base_av, base_bv, probe):
    reg = Registry(base_av, base_bv)
    progs = probe["builder"](reg)
    return reg, progs


def main():
    os.makedirs(ZDIR, exist_ok=True)
    # ---- pass 1: size each probe, then pack the sub-ranges inside AV/BV 1800-1899 -------------------------------
    sizes = []
    for pr in D.PROBES:
        reg, _ = build_programs(AV_LO, BV_LO, pr)
        sizes.append((reg.next["AV"] - AV_LO, reg.next["BV"] - BV_LO))
    av, bv = AV_LO, BV_LO
    bases = []
    for na, nb in sizes:
        bases.append((av, bv))
        av += na
        bv += nb
    if av - 1 > AV_HI or bv - 1 > BV_HI:
        raise SystemExit(f"probes need AV up to {av - 1} / BV up to {bv - 1}: exceeds the 1800-1899 bands")
    print(f"AV used {AV_LO}-{av - 1} ({av - AV_LO} of 100), BV used {BV_LO}-{bv - 1} ({bv - BV_LO} of 100)")

    out_probes = []
    all_rows = []
    for pr, (ba, bb), (na, nb) in zip(D.PROBES, bases, sizes):
        reg, progs = build_programs(ba, bb, pr)
        assert reg.next["AV"] == ba + na and reg.next["BV"] == bb + nb
        warns = {}
        for p in progs:
            errs, w = p.build_zip(ZDIR)
            assert not errs
            warns[p.name] = w
        # points (union by id)
        written = set()
        for p in progs:
            for _, b in p.blocks:
                if b["type"] in ("Input", "Output"):
                    continue
                written.update(str(v) for v in b["outputs"].values())
        pts, seen, kid = [], {}, {}
        for p in progs:
            for q in p.points:
                if q["id"] in seen:
                    kid[q["key"]] = q["id"]
                    continue
                key = q["key"] if not ANON.match(q["key"]) else f"{p.name}:{q['key']}"
                kind = q["kind"]
                inst = int(q["id"].split("-")[1])
                is_in = q["role"].rstrip("*") == "in"
                writable = (q["id"] not in written and is_in) or q["key"] in pr["extra_writable"]
                role = "input" if (q["id"] not in written and is_in) else ("output" if q["role"].rstrip("*") == "out" or q["key"] in p.local and not ANON.match(q["key"]) else "scratch")
                init = q["default"] if (is_in and q["default"] is not None) else 0
                if kind == "BV":
                    init = int(bool(init))
                u = D.TP  # noqa
                pts.append(dict(key=key, id=q["id"], type=kind, instance=inst, name=q["name"], unit=q["unit"] or "",
                                initial=init, writable=bool(writable), role=role, program=p.name))
                seen[q["id"]] = key
                kid[key] = q["id"]
        # aliases/shared keys from every program
        for p in progs:
            for k, i in p.local.items():
                if i in seen:
                    kid.setdefault(k, i)
        # make keys of the steps resolvable
        keyset = {pt["key"] for pt in pts}
        for k, i in kid.items():
            if k not in keyset:
                pass
        pts.sort(key=lambda t: (t["type"], t["instance"]))
        # ---- steps -------------------------------------------------------------------------------------------
        tag_to_id = {}
        steps = []
        for n, st in enumerate(pr["steps"], 1):
            sid = f"{pr['id']}.{n:02d}"
            if st["tag"]:
                tag_to_id[st["tag"]] = sid
            steps.append((sid, st))
        pj_steps = []
        wr_ok = {pt["key"] for pt in pts if pt["writable"]}
        for sid, st in steps:
            for k in st["writes"]:
                k2 = k
                assert k2 in wr_ok, (pr["id"], sid, k, "not tester-writable")
            reads = []
            for r in st["read"]:
                ref_id = tag_to_id.get(r["ref"]) if r["ref"] else None
                if r["mode"] in ("delta", "same_as"):
                    assert ref_id, (pr["id"], sid, r)
                reads.append(dict(key=r["key"], mode=r["mode"], tol=r["tol"], unconfirmed=bool(r["unc"]), item=r["unc"],
                                  note=r["note"], ref_id=ref_id))
            pj_steps.append(dict(id=sid, text=st["measures"], operator=st["op"],
                                 writes=[dict(key=k, value=v) for k, v in st["writes"].items()],
                                 wait_s=st["wait"], coarse=st["coarse"], deferred=st["defer"], tag=st["tag"], read=reads))
        # keys referenced in reads must exist
        names = {pt["key"] for pt in pts}
        for s in pj_steps:
            for r in s["read"]:
                assert r["key"] in names, (pr["id"], r["key"])
        pj = dict(id=pr["id"], title=pr["title"], programs=[p.name for p in progs],
                  zips=[f"zips/{p.name}.zip" for p in progs], unconfirmed=pr["unc"],
                  av_range=[ba, ba + na - 1] if na else None, bv_range=[bb, bb + nb - 1] if nb else None,
                  points=pts, steps=pj_steps, pass_rules=pr["rules"], notes=pr["notes"],
                  validator_warnings=warns)
        # ---- model run -----------------------------------------------------------------------------------------
        readings, snaps = runner.run_probe(pj, ZDIR)
        for s in pj_steps:
            for r in s["read"]:
                val = readings[s["id"]][r["key"]]
                rd = dict(r)
                exp = runner.expected_for(rd, snaps, val)
                r["expect"] = round(exp, 6)
                if r["mode"] == "match" and r["tol"] == 0:
                    r["tol"] = 1e-6
        # ---- timing --------------------------------------------------------------------------------------------
        live = [s for s in pj_steps if not s["deferred"] and not (s["text"].startswith("OPTIONAL SOAK"))]
        wait = sum(s["wait_s"] for s in live)
        nwr = sum(len(s["writes"]) for s in live)
        est = wait + 4 * nwr + 2 * sum(1 for s in live if s["read"])
        pj["timing"] = dict(total_wait_s=wait, est_total_s=est, writes=nwr, steps=len(live),
                            deferred_steps=[s["id"] for s in pj_steps if s["deferred"]],
                            guidance="PT cycle ~0.2 s: logic-only steps need ~2-3 s after the last write (>= 10 scans). Delay/ASC/Runtime steps: wait the printed seconds measured from the LAST write, +-2 s. Do not read earlier than the wait.")
        assert est <= 180, (pr["id"], est)
        if pr["id"] == "order":
            pj["decode"], pj["model_order"] = decode_order(pj)
        out_probes.append(pj)
        for pt in pts:
            all_rows.append((pr["id"], pt))

    meta = dict(generated_by="bench/build_bench.py", offline_only=True, sim="tools/ddcsim.py + Restrictor model (bench/benchsim.py)",
                sim_dt_s=runner.SIM_DT, write_gap_s=runner.WRITE_GAP,
                bands=dict(av=[AV_LO, AV_HI], bv=[BV_LO, BV_HI]), demo_points_avoided=dict(av=["1000-1046", "1501-1543"]),
                device="Local Device", publish_target="Local Device ONLY",
                reading_modes=dict(match="|observed - expect| <= tol",
                                   record="record the observed value; expect shows the model value for comparison (no pass/fail)",
                                   delta="observed(reading) - observed(reading at step ref_id) must be within tol of expect",
                                   same_as="observed must equal the observed reading at step ref_id within tol"),
                verdicts=dict(CONFIRMED="every unconfirmed reading matched the model",
                              DIFFERS="an unconfirmed reading differs from the model: record observed value, not an error",
                              UNEXPECTED="a reading WITHOUT the unconfirmed flag differs: stop, report (operator error or serious surprise)"))
    doc = dict(meta=meta, unconfirmed_items=D.UNCONFIRMED, not_tested=D.NOT_TESTED, probes=out_probes)
    with open(os.path.join(HERE, "probes.json"), "w") as f:
        json.dump(doc, f, indent=1)
    # ---- points.csv ------------------------------------------------------------------------------------------
    with open(os.path.join(HERE, "points.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["object_type", "instance", "name", "units", "initial_value", "probe", "program", "role", "tester_writes"])
        for pid, pt in sorted(all_rows, key=lambda r: (r[1]["type"], r[1]["instance"])):
            w.writerow([pt["type"], pt["instance"], pt["name"], pt["unit"], pt["initial"], pid, pt["program"], pt["role"],
                        "yes" if pt["writable"] else "no"])
    docs(doc)
    n_av = sum(1 for _, p in all_rows if p["type"] == "AV")
    n_bv = sum(1 for _, p in all_rows if p["type"] == "BV")
    print(f"{len(out_probes)} probes, {sum(len(p['programs']) for p in out_probes)} programs, {n_av} AV + {n_bv} BV points")
    for p in out_probes:
        print(f"  {p['id']:8s} AV {p['av_range']} BV {p['bv_range']} est {p['timing']['est_total_s']:4d} s  steps {len(p['steps'])}")


def decode_order(pj):
    """Run the order probe in every program order to build the flag decode table. The flags are invariant under a cyclic
    rotation of the order (where the scan starts is unobservable), so they identify the CYCLIC order: which program-to-program
    reads see the producer's value from the same pass (fast edges) and which see a value one pass old (reverse edges)."""
    table = {}
    names = {"a": "g36t_ord_a", "b": "g36t_ord_b", "c": "g36t_ord_c"}
    flag_step = [s for s in pj["steps"] if s["tag"] == "flags"][0]["id"]
    for perm in itertools.permutations("abc"):
        rd, _ = runner.run_probe(pj, ZDIR, order=[names[x] for x in perm])
        flags = "".join(str(int(rd[flag_step][k])) for k in ("f_a1", "f_a2", "f_b1", "f_b2", "f_c1", "f_c2"))
        table.setdefault(flags, []).append("".join(perm).upper())
    assert len(table) == 2, table
    out, model = {}, None
    for flags, perms in table.items():
        p0 = perms[0]
        cyc = [p0[i] + p0[(i + 1) % 3] for i in range(3)]
        rev = [p0[(i + 1) % 3] + p0[i] for i in range(3)]
        label = (f"cyclic order {p0[0]}->{p0[1]}->{p0[2]} (execution orders {', '.join(perms)}): a consumer sees the value from the SAME pass on the edges "
                 f"{', '.join(c[0] + '->' + c[1] for c in cyc)}, and the value one pass OLD on {', '.join(r[0] + '->' + r[1] for r in rev)}")
        out[flags] = label
        if "ABC" in perms:
            model = flags
    return out, model


# ===============================================================================================================
# documents
# ===============================================================================================================
def fmt(v):
    return ("%g" % v) if isinstance(v, float) else str(v)


def exp_text(r):
    m = r["mode"]
    if m == "record":
        return f"record (model {fmt(r['expect'])})"
    if m == "delta":
        return f"delta vs {r['ref_id']}: {fmt(r['expect'])} +-{fmt(r['tol'])}"
    if m == "same_as":
        return f"= value at {r['ref_id']}"
    return f"{fmt(r['expect'])}" + (f" +-{fmt(r['tol'])}" if r["tol"] > 1e-5 else "")


def step_row(s):
    act = "; ".join(f"{w['key']}={fmt(w['value'])}" for w in s["writes"]) or "-"
    if s["operator"]:
        act = "OPERATOR: " + s["operator"] + (" ; " + act if act != "-" else "")
    rd = "; ".join(("**" if r["unconfirmed"] else "") + f"{r['key']} {exp_text(r)}" + (f" [{r['item']}]**" if r["unconfirmed"] else "") for r in s["read"]) or "-"
    wait = s["deferred"] and f"deferred {s['deferred']}" or fmt(s["wait_s"])
    return act, wait, rd


def docs(doc):
    probes = doc["probes"]
    n_prog = sum(len(p["programs"]) for p in probes)
    # ------------------------------------------------------------------ README
    L = ["# bench/ - offline pre-work for the live test of the Guideline 36 library on the Optergy Proton", "",
         "**Everything here was produced and verified offline.** No file in this folder has been sent to, imported into or run on any controller; nothing here",
         "connected to a controller or a browser. The programs are small probes (`g36t_<probe>`) that each isolate ONE behaviour the G36 programs depend on and that",
         "the plugin (`gaps.md`, `block-library.md`) or `CONVENTIONS.md` marks UNCONFIRMED, plus a second tier (`system_smoke/`) of three real library programs.", "",
         "## Files", "",
         "| File | What |", "|---|---|",
         "| `probes.json` | machine-readable manifest: points, ordered stimulus steps, model readings, tolerances, `unconfirmed` flags, pass rules, timing |",
         "| `points.csv` | every AV/BV to create for the probes (AV/BV 1800-1899, Local Device) with initial values |",
         "| `zips/g36t_*.zip` | PT import zips (+ `.spec.json` generator input, `.points.json` sidecar); built with tools/g36lib + the plugin generator |",
         "| `RUNBOOK.md` | operator runbook (pre-flight, safety, order, reading results, rollback, cleanup list) |",
         "| `RESULTS_TEMPLATE.md` | results sheet: one row per probe step |",
         "| `system_smoke.md`, `system_smoke/` | tier 2: smoke test of 3 real library programs in AV/BV 1600-1799 (zips, manifest, points) |",
         "| `build_bench.py`, `build_smoke.py`, `probes_def.py`, `runner.py`, `benchsim.py` | generators / model (ddcsim + Restrictor) |",
         "| `verify_bench.py` | offline verification (validator, ddcsim vs expected tables incl. timing jitter, instance-range checks) |", "",
         "## Bands (nothing else is touched)", "",
         f"* Probes: **AV 1800-1899 and BV 1800-1899** (Local Device only), one distinct sub-range per probe (table below). The demo uses AV 1000-1046 and 1501-1543.",
         "* Smoke tier: **AV/BV 1600-1799** (see `system_smoke.md`).",
         "* Every probe reads only its own tester-written input points and writes only its own output/scratch points. No probe references AI/AO/BI/BO, a remote device, or any point outside its band (checked programmatically by `verify_bench.py`).", "",
         "## Probes", "",
         "| # | Probe (program) | AV range | BV range | Measures (UNCONFIRMED items) | Steps | Est. s |", "|---|---|---|---|---|---|---|"]
    for i, p in enumerate(probes, 1):
        ar = f"{p['av_range'][0]}-{p['av_range'][1]}" if p["av_range"] else "-"
        br = f"{p['bv_range'][0]}-{p['bv_range'][1]}" if p["bv_range"] else "-"
        its = "; ".join(f"{u}" for u in p["unconfirmed"])
        L.append(f"| {i} | **{p['id']}** ({', '.join(p['programs'])}) | {ar} | {br} | {p['title']} ({its}) | {p['timing']['steps']} | {p['timing']['est_total_s']} |")
    L += ["", f"{len(probes)} probes, {n_prog} programs. Each probe's live part is planned to finish in under 3 minutes (est. = waits + 4 s per write + 2 s per read step); `dlong` has an OPTIONAL deferred soak (24 h / 7 d) that is not part of the budget.", "",
          "## What each probe measures", ""]
    for p in probes:
        L.append(f"### {p['id']} - {p['title']}")
        L.append("")
        L.append("Unconfirmed items: " + "; ".join(f"**{u}** {doc['unconfirmed_items'][u]}" for u in p["unconfirmed"]) + ".")
        L.append("")
        for r in p["pass_rules"]:
            L.append(f"* {r}")
        if p["notes"]:
            L.append(f"* Note: {p['notes']}")
        L.append("")
    L += ["## Unconfirmed items (ids used in probes.json)", ""]
    for k, v in doc["unconfirmed_items"].items():
        L.append(f"* **{k}** - {v}")
    L += ["", "## NOT TESTED / not made testable", ""]
    for v in doc["not_tested"]:
        L.append(f"* {v}")
    L += ["", "## Model", "",
          "Expected readings are what `tools/ddcsim.py` (+ the Restrictor model of `tests/test_vav.py`, in `benchsim.py`) predicts at a 0.2 s cycle; consecutive writes of one step are modelled 1 s apart (operator speed).",
          "The model is NOT the engine: a differing observation on an `unconfirmed` reading is a FINDING (record it), not a failure. `probes.json` `meta.verdicts` defines CONFIRMED / DIFFERS / UNEXPECTED."]
    open(os.path.join(HERE, "README.md"), "w").write("\n".join(L) + "\n")

    # ------------------------------------------------------------------ RESULTS_TEMPLATE
    T = ["# Results sheet - Guideline 36 live probes", "",
         "Operator: ____________   Date: ________   Proton / firmware: ____________   Backup file name: ______________________",
         "Fill one row per step: wall-clock time of the reading (hh:mm:ss), observed values, verdict (OK = matches model, DIFF = unconfirmed reading differs - record, BAD = a reading without the unconfirmed flag differs - STOP and report, REC = record only, SKIP).",
         "**Bold** readings are the live measurements of an UNCONFIRMED behaviour. Writes are made left to right, the wait counts from the LAST write.", ""]
    for p in probes:
        T += [f"## {p['id']} - {p['programs'][0]}" + (f" (+{len(p['programs']) - 1} more)" if len(p['programs']) > 1 else "") + f": {p['title']}", "",
              "| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |", "|---|---|---|---|---|---|---|---|"]
        for s in p["steps"]:
            act, wait, rd = step_row(s)
            T.append(f"| {s['id']} | {act} {('- ' + s['text']) if s['text'] else ''} | {wait} | {rd} | | | | |")
        T += ["", f"Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________", ""]
        if p["id"] == "order":
            T += ["Decode (flags f_a1 f_a2 f_b1 f_b2 f_c1 f_c2 -> order of execution):", ""]
            for fl, lab in sorted(p["decode"].items(), key=lambda kv: kv[1]):
                T.append(f"* `{fl}` = {lab}" + ("  (MODEL, ddcsim program order a,b,c)" if fl == p["model_order"] else "  (= sequence numbers decide: c, b, a)"))
            T.append("")
    T += ["## Session end", "", "* [ ] every P8 / Live Value write released (null)   * [ ] list of leftover objects/programs handed to the owner (RUNBOOK section 9)   * [ ] no surprises / list them: ________________"]
    open(os.path.join(HERE, "RESULTS_TEMPLATE.md"), "w").write("\n".join(T) + "\n")

    # ------------------------------------------------------------------ RUNBOOK
    nav = sum(1 for _ in open(os.path.join(HERE, "points.csv"))) - 1
    R_ = ["# RUNBOOK - live test of the G36 library blocks on the demo Proton (tier 1: g36t_* probes)", "",
          "For an operator driving the Proton web UI. Written offline; the generating session never touched a controller. Target: the demo Proton, **Local Device**,",
          "programs published to Local Device only. Estimated total: ~1.5 h including object creation; the 16 probes themselves run 1-3 minutes each.", "",
          "## 0. Rules (read first)", "",
          "1. **Only the bands AV 1800-1899 and BV 1800-1899.** Never write, create, edit or read-for-edit anything outside them. The demo (zzd_energy: AV 1000-1046, 1501-1543) must not be touched.",
          "2. **No physical I/O.** The probe programs contain no AI/AO/BI/BO. Do not add any. Do not Send to Controller / Send to Multiple / Activate DDC. Publish only to **Local Device**.",
          "3. **Never delete** an object, a program, a workspace or a file. Mistakes are left and written on the cleanup list (section 9). (The tester cannot delete objects or programs.)",
          "4. **Stop and report on any surprise**: a Validate/Publish error you cannot explain, a point the Add dialog says already exists, a demo point changing, the demo program stopping, an unexpected value in a reading without the bold/unconfirmed flag (verdict BAD), the Proton slowing down, or anything not described here.",
          "5. Publishing a program on the live demo needs the owner's explicit OK for that session (plugin rule). Get it once, naming: device = Local Device, programs = the 16 g36t_* (+ order a/b/c), no point descriptions beyond the names in points.csv.",
          "6. Test writes to the probe inputs are made with **Live Mode > Input tag > Live Value** (default priority P8) or the object's Present Value editor; the programs never write these points, so the priority does not matter. **Release every P8 write at the end** (Live Value: `null`), section 8.",
          "7. Do not run anything else on the Proton PT during a probe; stay on one browser tab (PT workspaces are last-save-wins).", "",
          "## 1. Pre-flight", "",
          "1. Take a **fresh backup** of the Proton (System Administration > Backup, or the tool the owner uses) and note its file name on the results sheet. Do not start without it.",
          "2. Note the existing **program list** (Programming Tool > Open Project): write the names, status (published colour) and count on the results sheet. Expected: zzd_energy (running), the owner's other projects. Take a screenshot.",
          "3. Note the demo's key present values (e.g. zzd_energy AV 1501-1506 kW, AV 1540-1543) so you can show they were unaffected afterwards.",
          "4. **Confirm the bands are unused**: Analog Values list: filter/search instance 1800-1899 and 1600-1799 -> expect none (and AV 1000-1046, 1501-1543 exist = the demo). Binary Values list: 1800-1899 and 1600-1799 -> expect none. Also Programming Tool > Points tab search `AV-18`, `BV-18`. **If anything exists in these ranges: STOP and report** (do not reuse).",
          "5. Confirm Programming Tool Configuration: cycle time (note the value; expected ~200 ms). Open Activity and Monitoring > Log Viewer > Programming Tool log once and note a 'Sequence: ... Total: ...' line (read-only).",
          "6. Note the clock source for timing (a wall clock with seconds, or a stopwatch). All waits are measured from the LAST write of a step, +-2 s is fine.", "",
          "## 2. Create the objects (points.csv)", "",
          f"`points.csv` lists {nav} objects: {sum(1 for _, p in [(0, x) for x in []])}",
          ]
    # fix the placeholder line above (counts)
    n_av = sum(1 for r in csv.DictReader(open(os.path.join(HERE, "points.csv"))) if r["object_type"] == "AV")
    n_bv = nav - n_av
    R_[-1] = f"`points.csv` lists **{nav} objects ({n_av} Analog Values, {n_bv} Binary Values)**, all inside AV/BV 1800-1899. Create every one before publishing anything (Publish does not create objects):"
    R_ += ["",
           "1. Analog Values > Add (Start Instance is clamped to <= 1999; 1800-1899 is fine). Use the Name from the CSV exactly, the Units column as the description if the dialog asks, and set the **initial / present value** from the CSV (`initial_value`; 0 if blank).",
           "2. Binary Values > Add for the BV rows. Present value 0/1 per `initial_value`. (The `rst` / reset BV inputs of scan, arith and pulse start at 1 on purpose - counters held at 0.)",
           "3. After creation, re-read the AV and BV lists for 1800-1899 and tick off against points.csv (count, instances, names). Instances are consecutive per probe (the `AV range` / `BV range` columns of README).",
           "4. Only `tester_writes = yes` objects are ever written by you. Everything else is written by its program.", "",
           "## 3. Import and publish (per program, in this order)", "",
           "Order: the 14 single-program probes in the table order, then **g36t_ord_a, g36t_ord_b, g36t_ord_c in exactly that order** (the execution-order probe depends on the import order a, b, c). For each program zip in `zips/`:",
           "1. Programming Tool > Import Project > choose `bench/zips/<name>.zip`. (The zips carry the generator's default IO config - they use no physical I/O. If the import asks about IO configuration, stop and report.)",
           "2. Open each page, **File > Validate**: expect no errors (the one-scan-lag / multiple-writer warnings listed in `probes.json` `validator_warnings` are intentional). Screenshot the Validation Log if anything shows.",
           "3. With the owner's OK: **Publish -> Local Device**. Expect status Published. Do not tick any option that sends point descriptions.",
           "4. Watch the demo: confirm zzd_energy still shows Published and its AVs still change.",
           "5. Do not publish the next program until the previous one shows Published. If a Publish fails (e.g. 'Failed to send input config file'), STOP and report.", "",
           "## 4. Run the probes", "",
           "Per probe: open `probes.json` (or RESULTS_TEMPLATE.md for the printed steps). Follow the steps in order:",
           "1. Write the listed points (left to right, one at a time), then wait `wait_s` seconds counted from the last write, then read the listed points (Live Mode on the program page shows live values; or the AV/BV list). Record the time of each reading (hh:mm:ss) - needed for rate/slope checks.",
           "2. Compare with the Expected column: bold = UNCONFIRMED measurement (record whatever you see; OK if equal, DIFF if different). Non-bold readings must match: if not, STOP (verdict BAD) and report.",
           "3. Steps that say OPERATOR are manual actions (republish; release a write) - do exactly as written.",
           "4. Each probe starts with an `init` step that writes all its inputs, so a probe can be re-run safely. A probe should take under 3 minutes; if a reading looks stuck, re-read once, record, continue.",
           "5. After each probe: set its run/enable inputs back to 0 (the last steps do this). Do not unpublish.", ""]
    R_ += ["### Recommended order and timing", "", "| # | Probe | Live steps | Est. s | Key wait to respect |", "|---|---|---|---|---|"]
    keywait = {"delay": "delay 10 s (checks at 4 s and 15 s)", "dlong": "12 s for all five long values at once; soak optional", "restr": "ramp 2/s: readings at 5, 10, 20 s",
               "pid": "integral: 10 s steps", "pidloop": "20 s wind-up then 3 s restart", "runtime": "30 s runs; note wall time", "asc": "On 20 s / Off 25 s",
               "scan": "60 s count", "order": "4 s run", "repub": "operator republish in the middle", "pulse": "35 s and 56 s counts"}
    for i, p in enumerate(probes, 1):
        R_.append(f"| {i} | {p['id']} | {p['timing']['steps']} | {p['timing']['est_total_s']} | {keywait.get(p['id'], 'logic only: 2-3 s after each write')} |")
    R_ += ["", "Timing guidance: the PT cycle is ~200 ms, so a logic-only change settles in under a second; the 2-3 s printed waits give >= 10 scans of margin. Delay blocks and counters: the printed waits already include a margin of >= 3 s on each side of the model's change time, so wait the printed seconds +-2 s. If the cycle turns out to be much longer (probe `scan` shows it), re-run the timing-sensitive steps (pulse, restr, pid) with waits scaled up accordingly.", "",
           "## 5. Probe `dlong` optional soak", "",
           "The last steps of `dlong` start two DOM blocks of 24 h (86400 s) and 7 d (604800 s) and are NOT part of the 3 minute run. Start them at the end of the session (write `soak_in` = 1), leave the program running, and read `soak24` after 24 h 5 min (expect 1) and `soak7` after 7 d 5 min (expect 1, `soak24` stays 1), then set `soak_in` = 0. If nobody can come back, skip: record 'soak not run'.", "",
           "## 6. How to read the results", "",
           "* `probes.json`: for each probe `steps[].read[]` has `expect`, `tol`, `mode`, `unconfirmed`, `item` (U01-U16). `meta.reading_modes` defines match / record / delta / same_as; `meta.verdicts` defines CONFIRMED / DIFFERS / UNEXPECTED.",
           "* Record **both** the observed value and the time. For rates (restr, runtime, scan) compute slope = (v2 - v1) / (t2 - t1).",
           "* The `order` probe: read the six flags and look them up in `probes.json` `probes[order].decode` (or the table at the end of the results sheet). Model result: cyclic order A->B->C (programs run in import order a, b, c). The other pattern (cyclic A->C->B, e.g. C,B,A) would mean execution follows the sequence numbers (a uses 3000+, b 2000+, c 1000+). Any other string: write down the six flags and stop.",
           "* The `scan` probe: cycle time = (rt_s at 'fin' - rt_s at 'base') / cnt; compare with the Log Viewer 'Total' time and the Programming Tool Configuration cycle.",
           "* A **DIFFERS** is a result, not a failure: it changes how the library must be adapted (see the item text in README). **UNEXPECTED / BAD** means stop.", "",
           "## 7. Stop-and-report checklist", "",
           "Stop after the current step and report (do not continue) if: an object or program of the demo changes; any value appears in a band you did not create; the Proton becomes slow or the zzd_energy values stop; a Publish/Validate error; two programs report the same point twice (name clash); the probe `scan` gives a cycle outside 0.05-1.0 s; any BAD reading.", "",
           "## 8. End of session", "",
           "1. For every probe input you wrote through Live Mode at P8: write `null` in the Live Value row to relinquish (or confirm in each object's priority array). The list is `points.csv` rows with `tester_writes = yes`.",
           "2. Set `run` / `enable` / `active` inputs to 0 (the probes do that in their last step) so no counter keeps counting; the programs may stay published (or the owner may unpublish them).",
           "3. Re-check the demo: zzd_energy status and a few present values from section 1.3. Re-check the program list: only the g36t_* additions.",
           "4. Fill in RESULTS_TEMPLATE.md and send it with the probes.json observations back.", "",
           "## 9. Rollback and cleanup list (for the owner)", "",
           "The tester cannot delete objects or programs and does not try. Rollback = stop writing, release overrides, unpublish (optional, owner), leave everything in place. Leave the following for the owner to delete when the findings are filed:", "",
           "* **Programs** (Programming Tool projects): " + ", ".join(f"`{n}`" for p in probes for n in p["programs"]) + ".",
           f"* **Analog Values** AV 1800-1899 used range: " + ", ".join(f"{p['id']} {p['av_range'][0]}-{p['av_range'][1]}" for p in probes if p["av_range"]) + ".",
           f"* **Binary Values** BV 1800-1899 used range: " + ", ".join(f"{p['id']} {p['bv_range'][0]}-{p['bv_range'][1]}" for p in probes if p["bv_range"]) + ".",
           "* Anything created by mistake (record the exact names/instances on the sheet).",
           "* Any Runtime accumulators (g36t_runtime, g36t_scan, g36t_repub, g36t_dlong) hold non-zero values; they cannot be reset and are harmless.", "",
           "Nothing in this runbook modifies the existing demo programs, points, displays or files.", ""]
    open(os.path.join(HERE, "RUNBOOK.md"), "w").write("\n".join(R_) + "\n")


if __name__ == "__main__":
    main()
