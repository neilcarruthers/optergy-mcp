#!/usr/bin/env python3
"""Generate specs/general_*.md and interfaces/general.md from the 'general' program definitions. OFFLINE ONLY.
Run:  python3 tools/make_docs_general.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prog_general as G                  # noqa: E402
from narratives_general import N          # noqa: E402

ROOT = os.path.dirname(HERE)
SPECS = os.path.join(ROOT, "specs")
IFACE = os.path.join(ROOT, "interfaces")
os.makedirs(SPECS, exist_ok=True)
os.makedirs(IFACE, exist_ok=True)


def pages_table(p):
    rows = ["| Page | Seq band | Blocks |", "|---|---|---|"]
    for pg in p.pages:
        seqs = [b["seq"] for pgn, b in p.blocks if pgn == pg and b["type"] not in ("Input", "Output")]
        if seqs:
            rows.append(f"| {pg} | {min(seqs)}-{max(seqs)} | {len(seqs)} |")
    return "\n".join(rows)


def spec_md(key, p, n):
    errs, warns = p.validate()
    nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
    lag = [w for w in warns if "one-scan lag" in w]
    md = [f"# {p.name}  - {n['short']}",
          "Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted",
          f"Source SOO: {n['src']}   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller",
          f"Program file: tools/prog_general.py (`{p.name}`), {nb} logic blocks, validator errors {len(errs)}, warnings {len(warns)} "
          f"({len(lag)} are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)",
          "", n["summary"], "",
          "## 0. Logic steps with clause numbers", "", "| Clause | Logic step |", "|---|---|"]
    for c, s in n["steps"]:
        md.append(f"| {c} | {s} |")
    md += ["", "## 1. Point schedule", "",
           "Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point "
           "(interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with "
           "the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.", "",
           p.point_table(), "",
           "## 2. Pages", "", pages_table(p), "",
           "## 3. Block table (spec-template format; one row per pin)", "", p.block_table(), "",
           "## 4. Expected Live-Mode / unit-test results", "", "| Step | Force / condition | Expect |", "|---|---|---|"]
    for s, f, e in n["live"]:
        md.append(f"| {s} | {f} | {e} |")
    md += ["", "Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` "
           "(a plain-Python model written from the standard's text).", "",
           "## 5. Open items / UNCONFIRMED behaviour", ""]
    md += [f"- {o}" for o in n["open"]]
    md += ["- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, "
           "timer basis (wall time vs scans).",
           "- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.", ""]
    return "\n".join(md)


def iface_md(reg, progs):
    produced, consumed, ext_in = {}, {}, {}
    by_id = {}
    for key, p in progs.items():
        for pt in p.points:
            by_id.setdefault(pt["id"], []).append((p.name, pt["role"]))
    for k, v in reg.shared.items():
        roles = by_id.get(v["id"], [])
        consumed[k] = sorted({nm for nm, r in roles if r in ("in", "in*", "par*")})
        prod = [nm for nm, r in roles if r.startswith("out") or r.startswith("par")]
        if prod:
            produced[k] = dict(v, program=prod[0])
        else:
            ext_in[k] = v
    L = ["# Interface: general area (G36-2021 5.1 General, 5.4 Zone Groups)", "",
         "Programs in `tools/prog_general.py`; build all with `prog_general.build_general(reg)` into ONE `g36lib.Registry` so shared keys get one instance number. "
         f"Units SI. The KEY is the contract; instance numbers below are offline placeholders (default band when built alone: AV 100-{reg.next['AV'] - 1}, BV 100-{reg.next['BV'] - 1}; "
         "pass `av_base`/`bv_base` to `build_general` to move it) that the integrator remaps.",
         "Enumerations: `zone.mode` 1 Occupied, 2 Warm-up, 3 Cooldown, 4 Setback, 5 Setup, 6 Unoccupied (freeze-protection setback is mode 4 with `zg.freeze_sb` = 1).", "",
         "## A. Shared points this area PRODUCES", "",
         "| Key | Point | Name | Units | Kind | Default | Producer | Consumers in this area |", "|---|---|---|---|---|---|---|---|"]
    for k in sorted(produced):
        v = produced[k]
        L.append(f"| `{k}` | {v['id']} | {v['name']} | {v['unit']} | {v['kind']} | {'' if v['default'] is None else v['default']} | {v['program']} | {', '.join(consumed.get(k, [])) or '-'} |")
    L += ["", "## B. Shared points this area NEEDS (IN shared)", "",
          "| Key | Point | Name | Units | Kind | Default | Consumer | Expected producer |", "|---|---|---|---|---|---|---|---|"]
    prod_hint = {"zone.Tz": "zones area (field AI)", "zone.Tclg": "zones area `g36_zone_sp`", "zone.Thtg": "zones area `g36_zone_sp`", "zone.occ_htg_act": "zones area `g36_zone_sp`", "zone.occ_clg_act": "zones area `g36_zone_sp`",
                 "zone.un_htg": "zones area (REQUEST: share the unoccupied heating setpoint parameter)",
                 "zone.un_clg": "zones area (REQUEST: share the unoccupied cooling setpoint parameter)",
                 "zone.win_open": "zones area (window switch DI)", "zone.ovr_active": "zones area `g36_zone_sp` (local override 60 min)",
                 "ahu.system_ok": "AHU area (use `system_ok()` macro)",
                 "hw.system_ok": "HW plant area (use `system_ok()` macro)", "chw.system_ok": "none in scope (default 1)",
                 "zone.system_ok": "VAV area (use `system_ok()` macro)", "site.tod_h": "Schedule block 'Current Time' / clock", "site.dow": "Schedule block / clock",
                 "ahu.oat": "AHU area (outdoor air temperature)", "ahu.rat": "AHU area (return air temperature)",
                 "tr.dev_cmd": "plant / AHU (T&R device command)", "tr.dev_sts": "plant / AHU (T&R device status)", "tr.R": "request summation of the AHU / plant area",
                 "rc.req": "zone/AHU request logic", "rc.sys_ok": "SystemOK", "rc.running": "NOT zg.f_un", "rc.reset": "zg.rh_reset_*", "zg.sched_occ": "Schedule block / BV",
                 "zg.occ_override": "occupant override system", "zg.t_next": "Schedule block 'Time to Next Start' (units UNCONFIRMED)", "zg.pre_max": "this area"}
    for k in sorted(ext_in):
        v = ext_in[k]
        L.append(f"| `{k}` | {v['id']} | {v['name']} | {v['unit']} | {v['kind']} | {'' if v['default'] is None else v['default']} | {', '.join(consumed.get(k, [v['program']]))} | {prod_hint.get(k, '')} |")
    L += ["", "## C. Macros other areas can import from `tools/prog_general.py`", "",
          "| Function | Clause | Purpose |", "|---|---|---|",
          "| `trim_respond(p, ns, *, R, out_key, out_name, unit, dev_cmd, dev_sts, sp0, spmin, spmax, trim, res, resmax, td, t, ign, share_out)` | 5.1.14.4 | T&R loop (td, t in seconds; signed trim/res; returns `(sp, active, pulse)`) |",
          "| `request_channel(p, ns, req, system_ok_pt, running, manual_reset)` | 5.1.14.2 | Importance-Multiplier, Request-Hours, Run-Hours, Cumulative %, rogue alarm |",
          "| `alarm_channel(p, ns, cond, level, name, ...)`, `alarm_cmp_high/low`, `maintenance_mode` | 5.1.12 | level, entry delay, exit hysteresis, latching, post-exit suppression, maintenance mode |",
          "| `system_ok(...)`, `hier_suppress(...)` | 5.1.19 | SystemOK and the three suppression flags |",
          "| `sp_change_suppress(p, ns, sp, pv, k_min_per_k, max_min)` | 5.1.20 | suppression after setpoint changes |",
          "| `oat_global(p, n)` | 5.1.5 | sensor validity, global and equipment OAT |",
          "| `loop_pi`, `rate_limit`, `vfd_decel` | 5.1.2-5.1.9, 5.1.15.4.b.1 | loop enable/neutral start, 25 %/min output limit, deceleration limit |",
          "| `equip_proof`, `boiler_fault` | 5.1.6, 5.1.15.5 | proof, fan/pump fault, hand operation, boiler fault |",
          "| `staging(p, ns, n, ...)`, `lead_standby_continuous(...)` | 5.1.15 | lead/lag rotation with Staging Runtime, fault and hand handling |",
          "| `econ_high_limit(...)` | 5.1.17 | economizer high-limit disable |",
          "| `zone_override_follow(p, ns, zone_sw, grp_chg, grp_val)` | 5.4.5 | zone-level switch follows the zone-group switch on change |",
          "| helpers `le ge lt gt eq_int rising sum_ any_ all_ max_chain min_chain abs_` | - | exact comparisons (Within block), n-ary logic |", "",
          "## D. Integration notes", "",
          "1. **Scan order** (producer before consumer): `g36_oat_global` -> zone programs -> `g36_zone_group_member` (each zone) -> mirror -> `g36_zone_group` -> zone/VAV/AHU programs. "
          "The mode flags reach the zones one scan (200 ms) later: harmless.",
          "2. **Member -> group transport** is a cross-controller mirror (hand step). Per zone slot i of `g36_zone_group` the inputs are: `en`, `below`, `sbclr`, `fzb`, `fzclr`, `suab`, `suclr`, `suval`, `tz_en`, `uh_en`, `tz_su`, `uc_su`, `ovr`, `wu`, `cd` "
          "<- the member outputs `en` (par), `c_below`, `c_sbclr`, `c_fzb`, `c_fzclr`, `c_suab`, `c_suclr`, `c_suval`, `c_tz_en`, `c_uh_en`, `c_tz_su`, `c_uc_su`, `c_ovr`, `wu_min`, `cd_min`. "
          "The group parameters `zg.sb_rel`, `zg.fz_on`, `zg.fz_off` and the flags `zg.f_wu`, `zg.f_cd` go the other way. `tests/test_general.py` (class ZGHarness) is the reference wiring.",
          "3. **`ahu_a` zone group slots** (`zone.mode1..4`) are fed from the `zone.mode` of each zone group program.",
          "4. **Request-hours `running` input**: NOT `zg.f_un` (any mode other than Unoccupied, 5.1.14.2.a.3). **Reset inputs**: `zg.rh_reset_p / _sat / _hw` (global operator command, 5.1.14.2.a.5.ii).",
          "5. **Differences to the T&R copies in other areas**: this macro takes the start command and the status separately (Td counted from the command, active only while proven ON), "
          "starts at SP0 on the first scan, tests R <= I exactly at equality (Within, not a 0.5 offset on the Comparator) and has no direction parameter (signs of SPtrim/SPres/SPres-max per Table 5.1.14.3).",
          "6. **Zone-level override copy** (5.4.5): the VAV area copies `zg.ovr_flow`, `zg.ovr_damper`, `zg.ovr_htg_off`, `zg.rh_reset_*` to its zone switches when the group switch changes (`zg.<switch>_chg` pulses are also published); `zone_override_follow()` is the equivalent macro.",
          "7. **Requests to other areas**: zones: share `zone.un_htg` / `zone.un_clg`; AHU, HW plant, VAV: compute `ahu.system_ok`, `hw.system_ok`, `zone.system_ok` with `system_ok()` instead of defaulting to 1, and "
          "announce alarms through `alarm_channel()` with the suppression flags of `hier_suppress()` (programs `g36_alarm_conventions`).", ""]
    return "\n".join(L)


def main():
    reg, progs = G.build_general()
    for key, p in progs.items():
        n = N[key]
        with open(os.path.join(SPECS, n["file"] + ".md"), "w") as f:
            f.write(spec_md(key, p, n))
    with open(os.path.join(IFACE, "general.md"), "w") as f:
        f.write(iface_md(reg, progs))
    print("wrote", len(progs), "specs + interfaces/general.md")


if __name__ == "__main__":
    main()
