#!/usr/bin/env python3
"""Generate specs/zones_*.md and interfaces/zones.md for the zones area from tools/prog_zones.py. OFFLINE ONLY.
Run:  python3 tools/make_docs_zones.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prog_zones as Z  # noqa: E402

ROOT = os.path.dirname(HERE)

N = {}
N["sp"] = dict(
    clauses="5.3.2.1-5.3.2.10, 5.3.3 (printed p.65-67); Table 3.1.1.1 (p.4)",
    steps=[
        ("5.3.2.1/5.3.2.2", "Four parameters per zone: occupied and unoccupied heating and cooling setpoints. Defaults = Table 3.1.1.1 VAV row: 21 / 24 / 16 / 32 C (p.4)."),
        ("5.3.2.3.a", "Mode 1, 2, 3 (Occupied, Warm-up, Cool-down) select the occupied setpoint pair (Within block on the zone-group mode)."),
        ("5.3.2.3.b", "Mode 4, 5, 6 (Setback, Setup, Unoccupied) select the unoccupied pair."),
        ("5.3.2.4.b/c", "Effective unoccupied heating = min(unocc htg, occ htg); effective unoccupied cooling = max(unocc clg, occ clg)."),
        ("5.3.2.5.a", "Local adjustment offsets are input points (AV); persistence is a property of the AV (UNCONFIRMED across restart)."),
        ("5.3.2.5.b", "With has_adj = 1 the active occupied cooling setpoint (scheduled + offset) is limited to 22..27 C and heating to 18..22 C (HLL blocks, parameters)."),
        ("5.3.2.5.c", "Heating and cooling offsets are independent; single_adj = 1 uses one offset for both."),
        ("5.3.2.5.d", "Offsets enter only the occupied pair, which is selected only in modes 1-3; modes 4-6 ignore them."),
        ("5.3.2.5.e", "While a demand limit is in effect for the zone, the offsets are held at their last value (Switch with self feedback)."),
        ("5.3.2.6", "Demand-limit level 1/2/3 raises the cooling setpoint 0.5 / 1 / 2 K; the level selects ONE value (not cumulative); dl_exempt = 1 exempts the zone."),
        ("5.3.2.7", "Demand-limit level 1/2/3 lowers the heating setpoint 0.5 / 1 / 2 K, same rules."),
        ("5.3.2.8", "Window switch open: Thtg = 4 C, Tclg = 49 C (overrides everything below it in the hierarchy). The Level 4 alarm is in g36_zone_alarm."),
        ("5.3.2.9.a", "has_occsens = 1: unpopulated for 300 s continuously in Occupied Mode sets the occupancy offset: Thtg - 0.5 K, Tclg + 0.5 K."),
        ("5.3.2.9.b", "Populated for 60 s continuously restores the setpoints (latch reset); leaving Occupied Mode also clears it (reading R3, matrix)."),
        ("5.3.2.10", "Order: scheduled by mode, + local adjustment (limited), then demand limit and occupancy offsets added, then window override, last the overlap rule."),
        ("5.3.2.4.a", "Thtg = min(Thtg, Tclg - 0.5 K) after everything else (highest priority). The heating setpoint gives way (reading R2, matrix)."),
        ("5.3.3", "Override button rising edge starts a 60 min timer; the call for Occupied Mode (zone.ovr_active) is held until it expires; a new press restarts it."),
    ],
    live=[("1", "mode = 1; all adj 0", "Thtg 21, Tclg 24"), ("2", "mode = 4/5/6", "Thtg 16, Tclg 32"),
          ("3", "mode 1, adj_clg +3, adj_htg +3", "Tclg 27, Thtg 22 (limits)"), ("4", "dl_level = 2", "Tclg +1 K, Thtg -1 K"),
          ("5", "win_open = 1", "Thtg 4, Tclg 49"), ("6", "has_occsens = 1, populated = 0 for 5 min in mode 1", "Tclg 24.5, Thtg 20.5; populated 1 min restores"),
          ("7", "ovr_btn pulse", "ovr_active = 1 for 60 min")],
)
N["loops"] = dict(
    clauses="5.3.4.1-5.3.4.5, 5.3.5.1-5.3.5.3 (p.67-68); 5.1.2, 5.1.3, 5.1.8, 5.1.9 (p.41)",
    steps=[
        ("5.3.4.1.b", "Cooling loop enabled when Tz > Tclg; disabled when Tz < Tclg and the loop output has been zero for 30 s (Latch + DOM)."),
        ("5.3.4.1.a", "Heating loop enabled when Tz < Thtg; disabled when Tz > Thtg and the loop output has been zero for 30 s."),
        ("5.1.2/5.1.3", "Ki is switched to 0 while a loop is disabled, which parks the integral at the neutral value (STUP = 0); the output is forced to 0."),
        ("5.3.4.2/5.3.4.3", "PID output 50..100 maps to loop 0..100 % (0 = no cooling/heating, 100 = full)."),
        ("5.3.4.4/5.1.8.2", "PI only: Kd = 0, Kp and Ki are operator parameters; defaults are tuning placeholders (the standard gives none)."),
        ("5.1.9", "Output rate limit, default 25 %/min, adjustable: update every tick_s seconds by at most rate*tick/60 percent."),
        ("5.3.5.1", "Heating state: heating loop nonzero and cooling loop zero."),
        ("5.3.5.2", "Cooling state: cooling loop nonzero and heating loop zero."),
        ("5.3.5.3", "Deadband: otherwise (including both loops nonzero)."),
    ],
    live=[("1", "Tz = Tclg", "loops 0, state 2"), ("2", "Tz = Tclg + 2 K", "loop_c rises <= 25 %/min, state 3"),
          ("3", "Tz = Thtg - 1 K", "loop_h rises, loop_c decays, state 1"), ("4", "Tz between setpoints for > 30 s after loops reach 0", "both 0, state 2")],
)
N["alarm"] = dict(
    clauses="5.3.6.1.a-c (p.68); 5.3.2.8 alarm (p.66); 5.1.20.1 (p.56-57); 5.1.12.1-.5 (p.42-43); 5.1.19.5 (p.56)",
    steps=[
        ("5.1.20.1", "Detect any change of Tclg or Thtg (>= chg_tol); sample Tz at that instant; suppression minutes = rate x |Tz - new setpoint|, capped; a further change restarts it. Power-up is ignored for 5 s."),
        ("5.1.20.1.a", "Alarm suppression: 18 min per K, max 120 min (sup_alm_clg / sup_alm_htg)."),
        ("5.1.20.1.b/c", "Request suppression: 9 min per K, max 30 min (sup_req_clg / sup_req_htg), exported for the zone-request program."),
        ("5.3.6.1.a.1", "High alarm Level 4: Tz > Tclg + 2 K for 600 s."),
        ("5.3.6.1.a.2", "High alarm Level 3: Tz > Tclg + 3 K for 600 s."),
        ("5.3.6.1.b.1", "Low alarm Level 4: Tz < Thtg - 2 K for 600 s."),
        ("5.3.6.1.b.2", "Low alarm Level 3: Tz < Thtg - 3 K for 600 s."),
        ("5.3.6.1.c.1", "Announcement suppressed while the matching 5.1.20.1.a suppression is active."),
        ("5.3.6.1.c.2", "Suppressed while the zone group is in Warm-up or Cool-down (mode 2 or 3); NOT suppressed in Setback, Setup or Unoccupied."),
        ("5.1.19.5.a/b/c", "High-temperature alarms also suppressed when chw.system_ok = 0; low-temperature when hw.system_ok = 0; all when ahu.system_ok = 0."),
        ("5.1.12.2", "zone.maint = 1 suppresses every alarm of this zone (daily Level 3 reminder not implemented)."),
        ("5.1.12.3", "Exit hysteresis: DOB 5 s; analog exit hysteresis = exit_pct percent of the deviation (default 0)."),
        ("5.1.12.4", "Levels 3 and 4 are non-latching: no latch."),
        ("5.1.12.5", "Post-exit suppression: Level 3 1440 min, Level 4 10080 min (DOM on the exit pulse)."),
        ("5.3.2.8", "Window open while the zone group mode is not Occupied: Level 4 alarm (no entry delay, exit 5 s, post-exit 7 days)."),
    ],
    live=[("1", "Tz = Tclg + 2.5 K for 10 min", "alm_hi4 = 1, alm_hi3 = 0"), ("2", "Tz = Tclg + 3.5 K for 10 min", "alm_hi3 = 1 too"),
          ("3", "mode = 2 or 3 with Tz = Tclg + 4 K", "no alarm announced"), ("4", "mode = 6 with Tz = Tclg + 4 K", "alarm after 10 min"),
          ("5", "Tclg 20 -> 21 with Tz 20.2", "sup_alm_clg 14.4 min, sup_req_clg 7.2 min")],
)
N["vent"] = dict(
    clauses="5.2.1.1-5.2.1.4 (p.57-63), Figures 5.2.1.3-1, 5.2.1.4-1 (p.59, 62); 5.2.2.3 (p.64); 3.1.1.2-3.1.1.3 (p.4-6)",
    steps=[
        ("5.2.1.3.b", "Ez = EzC (default 1.0) when DAT <= Tz, else EzH (default 0.8). Within block is inclusive."),
        ("5.2.1.3.f.1", "Mode other than Occupied, or window open: Vbz-P* = Vbz-A* = Vmin* = 0 (highest priority)."),
        ("5.2.1.3.f.2", "Occupancy sensor present, unpopulated, occupied-standby permitted: all three zero."),
        ("5.2.1.3.f.3", "Occupancy sensor present, unpopulated, standby not permitted: Vbz-P* = 0, Vmin* = Vmin."),
        ("5.2.1.3.f.4.ii/iii", "CO2 loop: P-only 0 % at setpoint - 200 ppm to 100 % at setpoint; zero when not in Occupied Mode."),
        ("5.2.1.3.f.4.iv.a", "Vmin* from Vmin (0 %) to Vcool-max (100 %) and Vbz-P* from 0 to Vbz-P, in parallel."),
        ("5.2.1.3.f", "Voz = (Vbz-A* + Vbz-P*) / Ez."),
        ("5.2.1.3.d", "Vmin: scheduled value, or AUTO = Voz after the AHU has been on 100 % OA for 600 s, else, if the AHU is not on 100 % OA, 1.5 x Voz; AUTO with the AHU on 100 % OA for less than 10 min takes the scheduled Vmin (literal Else d.3, R7)."),
        ("5.2.1.3.e", "Vmin* = Vmin except as f modifies it."),
        ("5.2.1.4.b", "Title 24: Zone-Abs-OA-min and Zone-Des-OA-min from window, standby, CO2 sensor, Varea-min, Vocc-min."),
        ("5.2.1.4.c/d", "Title 24: Vmin = Zone-Abs-OA-min if AUTO; Vmin* = 0 for standby/window, else CO2 reset Vmin..Vcool-max over 0..50 % loop."),
        ("5.2.1.2/3.1.2", "vent_t24 switch selects 62.1 (0) or Title 24 (1); both are built, the switch makes them mutually exclusive as the editor note requires."),
        ("5.2.2.3.a", "Level 3 calibration alarm: CO2 < 300 ppm, or Unoccupied (mode 6) for 2 h and CO2 > 600 ppm."),
        ("5.2.2.3.b", "Level 3 alarm: CO2 > setpoint + 10 % for 10 min."),
    ],
    live=[("1", "mode 1, DAT 13, Tz 22, Vbz-A 20, Vbz-P 40", "Voz 60, Vmin* 90"), ("2", "DAT 30", "Ez 0.8, Voz 75"),
          ("3", "mode 6 or win_open = 1", "Voz 0, Vmin* 0"), ("4", "has_co2, CO2 = SP-100", "loop 50 %")],
)
N["tav"] = dict(
    clauses="5.2.2.1.a-h, 5.2.2.2 (p.64)",
    steps=[
        ("5.2.2.1", "TAV mode when 0 < Vspt < Vm (and tav_enable)."),
        ("5.2.2.1.a", "TAVratio = Vspt / Vm."),
        ("5.2.2.1.b", "TCT = 15 min, adjustable."),
        ("5.2.2.1.c-e", "Open period OP = max(1.5 min, TCT x ratio); Vspt* = Vm while open."),
        ("5.2.2.1.f", "Closed period CP = TCT - OP, Vspt* = 0; tav_closed tells the VAV program to disable the damper loop with output 0; tav_last_pos holds the damper position of the open period."),
        ("5.2.2.1.g", "Open and closed periods alternate until Vspt > Vm."),
        ("5.2.2.1.h", "First open period = RNDM x OP, RNDM fixed per terminal unit (manual option the standard allows)."),
        ("5.2.2.2", "In TAV mode vspt_star replaces Vspt; otherwise it equals Vspt."),
    ],
    live=[("1", "Vm 40, Vspt 10, RNDM 0.5", "open 112.5 s, closed 675 s, open 225 s ..."), ("2", "Vspt 2", "OP 90 s, CP 810 s"), ("3", "Vspt >= Vm or 0", "vspt_star = Vspt")],
)

TITLES = dict(sp="Zone setpoints, adjustments, demand limit, window, occupancy sensor, local override", loops="Zone control loops and zone state",
              alarm="Zone temperature alarms and time-based suppression", vent="Zone minimum outdoor air, Vmin*, CO2 DCV and CO2 alarms",
              tav="Time-averaged ventilation")
OPEN = [
    "Comparator boundary (equality) behaviour is UNCONFIRMED; no logic here depends on exact equality except `above/below` thresholds, which are read as strictly greater/less.",
    "Within is inclusive (documented); used for `DAT <= Tz`, mode selection and `output is zero` tests.",
    "DOM delay of 86400 s (Level 3 post-exit) and 604800 s (Level 4 post-exit) is longer than any documented sample: UNCONFIRMED that the block accepts it.",
    "Single Shot is a one-scan pulse (documented); latch retention through power cycle UNCONFIRMED.",
    "Intentional one-scan-lag validator warnings: previous-value copies, state/timer feedback, rate-limiter self reads. No other lag warnings.",
    "Local adjustment offsets are AV inputs: persistence across restart is UNCONFIRMED.",
    "Defaults for Kp/Ki, Vbz-A, Vbz-P, Vmin, Vm, Varea-min, Vocc-min, RNDM are placeholders, not standard values.",
    "Nothing here has been run on a controller.",
]


def pages_table(p):
    rows = ["| Page | Seq band | Blocks |", "|---|---|---|"]
    for pg in p.pages:
        seqs = [b["seq"] for pgn, b in p.blocks if pgn == pg and b["type"] not in ("Input", "Output")]
        if seqs:
            rows.append(f"| {pg} | {min(seqs)}-{max(seqs)} | {len(seqs)} |")
    return "\n".join(rows)


def spec_md(key, p):
    n = N[key]
    errs, warns = p.validate()
    nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
    live = ["| Step | Force / condition | Expect |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in n["live"]]
    steps = ["| Clause | Logic step |", "|---|---|"] + [f"| {c} | {t} |" for c, t in n["steps"]]
    return f"""# {p.name}  - {TITLES[key]}
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one program instance per zone (VAV box)
Source SOO: ASHRAE Guideline 36-2021 {n['clauses']}   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not run on a controller
Program file: tools/prog_zones.py (`{p.name}`), {nb} logic blocks, validator errors {len(errs)}, warnings {len(warns)} (all intentional one-scan lags, see section 5)

## 0. Logic steps with clause numbers
{chr(10).join(steps)}

## 1. Point schedule
Instance numbers are allocated by the offline registry (`build_all(av_base, bv_base)`); `IN (shared)` / `OUT (shared)` rows share one instance across the zones programs. Keys (interfaces/zones.md) are the cross-area contract, instance numbers are assigned at integration. Defaults are the standard's values with the printed-page citation in the clause column of section 0, except rows noted DESIGNER VALUE / placeholder.
{p.point_table()}

## 2. Pages
{pages_table(p)}

## 3. Block table
{p.block_table()}

## 4. Expected Live-Mode results (test script; mirrors tests/test_zones.py)
{chr(10).join(live)}

## 5. Open items / UNCONFIRMED behaviour to check before publish
{chr(10).join('- ' + o for o in OPEN)}
"""


def interface_md(progs):
    # collect shared points by key across programs
    rows = {}
    for k, p in progs.items():
        for pt in p.points:
            if pt["role"].rstrip("*") == "scr":
                continue
            role = pt["role"].rstrip("*")
            sh = None
            for s, sp in p.reg.shared.items():
                if sp["id"] == pt["id"]:
                    sh = s
            if sh is None:
                continue
            r = rows.setdefault(sh, dict(name=pt["name"], unit=pt["unit"], kind=pt["kind"], default=pt["default"], prod=[], cons=[], id=pt["id"], role=role))
            (r["prod"] if role == "out" else r["cons"]).append(p.name.replace("g36_zone_", ""))
    produced = {k: v for k, v in rows.items() if v["prod"]}
    needed = {k: v for k, v in rows.items() if not v["prod"]}
    def tbl(d, cols):
        out = ["| Key | Point (offline instance) | Name | Units | Kind | Default | " + cols + " |", "|---|---|---|---|---|---|---|"]
        for k in sorted(d):
            v = d[k]
            out.append(f"| `{k}` | {v['id']} | {v['name']} | {v['unit']} | {v['kind']} | {'' if v['default'] is None else v['default']} | " +
                       (", ".join(sorted(set(v['prod']))) if cols.startswith("Producer") else ", ".join(sorted(set(v['cons'])))) + " |")
        return "\n".join(out)
    per = []
    for k, p in progs.items():
        ins = [pt for pt in p.points if pt["role"] in ("in",)]
        pars = [pt for pt in p.points if pt["role"] in ("par",)]
        outs = [pt for pt in p.points if pt["role"] in ("out",)]
        per.append(f"### {p.name}\n- OUT (this program writes): " + (", ".join(f"`{x['key']}`" for x in outs) or "none") +
                   "\n- IN: " + (", ".join(f"`{x['key']}`" for x in ins) or "none") +
                   "\n- PAR: " + (", ".join(f"`{x['key']}`" for x in pars) or "none"))
    return f"""# Interface: zones area (G36-2021 5.2 generic ventilation zones, 5.3 generic thermal zones)

Programs, one instance per zone/VAV box, executed in this order each scan: `g36_zone_sp`, `g36_zone_loops`, `g36_zone_alarm`, `g36_zone_vent`, `g36_zone_tav`
(each producer sits before its consumers). Units SI: C, K, L/s, %, ppm, s. Enumerations: zone group mode `zone.mode` = 1 Occupied, 2 Warm-up, 3 Cool-down,
4 Setback, 5 Setup, 6 Unoccupied (CONVENTIONS.md); zone state `zone.state` = 1 Heating, 2 Deadband, 3 Cooling.
Instance numbers in the tables are offline-registry placeholders from `prog_zones.build_all()`; the KEY is the contract. Every shared key must be mapped to one
instance when the areas are integrated.

## A. What this area PRODUCES (other areas read these)
{tbl(produced, "Producer program")}

Notes for the consumers
- `zone.Tclg`, `zone.Thtg`: active setpoints (5.3.2). The VAV program, the zone-request program and the optimal-start program must read these, not the parameters.
- `zone.occ_htg_act`, `zone.occ_clg_act`: occupied setpoints including local adjustment (what optimal start / warm-up / cool-down (5.4.6.2/.3) should target).
- `zone.ovr_active`: local-override call for Occupied Mode, 60 min (5.3.3); the zone-group mode logic ORs it into the occupied-mode request (5.4.6.1).
- `zone.state`, `zone.st_clg`, `zone.st_htg`: 5.3.5. `zone.loop_c`, `zone.loop_h`: 5.3.4 loop outputs 0-100 %.
- `zone.vmin_star`: occupied minimum airflow Vmin* for the VAV airflow tables (Table 5.5.4 / 5.6.4); NOT clamped to Vcool-max (the standard does not clamp).
- `zone.vbza_star`, `zone.vbzp_star`, `zone.voz`, `zone.ez`: per-zone terms for the AHU multiple-zone equation (5.16.3.1); zero when the zone group is not Occupied (5.2.1.3.f.1).
- `zone.abs_oa_min`, `zone.des_oa_min`: Title 24 terms for 5.16.3.2 (sum over zones in occupied zone groups). `zone.co2_loop`: loop 0-100 %; the AHU uses 50-100 % for Title 24 (5.2.1.4.d.3.iv.a).
- `zone.vspt_star`, `zone.tav_closed`, `zone.tav_last_pos`: the VAV damper program must use `vspt_star` as the active airflow setpoint; while `tav_closed` = 1 it must disable the damper
  loop with output 0, and at the end of the closed period command `tav_last_pos` before re-enabling the loop (5.2.2.1.f). This last step lives in the VAV program, not here.
- `zone.sup_req_clg`, `zone.sup_req_htg`: 5.1.20.1.b/c request-suppression flags for the cooling/heating request counters (5.5.8 / 5.6.8): requests (a) and (b) are sent only while the flag is 0.
- `zone.alm_*`: announced alarms with the levels shown. `zone.sup_alm_*`: 5.1.20.1.a flags (informational).

## B. What this area NEEDS (IN shared - other areas must supply or wire them)
{tbl(needed, "Consumer program")}

Requests to other areas
- Zone-group mode logic (5.4): `zone.mode` and `zone.dl_level` (0-3). `zone.win_open`, `zone.populated`, `zone.co2`, `zone.dat`, `zone.Tz`: field inputs (wire AI/BI to the same virtual point).
- AHU area: `ahu.oa100` = AHU supplying 100 % outdoor air (OA damper fully open, RA damper fully closed); `ahu.system_ok`, `chw.system_ok`, `hw.system_ok` = SystemOK flags (5.1.19). Unwired defaults are 1 (TRUE).
- VAV area: `zone.vcool_max` (Vcool-max, L/s), `zone.vspt` (active airflow setpoint before TAV), `zone.damper` (damper command, %).
- `zone.maint`: maintenance-mode flag of the terminal unit (5.1.12.2), default 0.
- For a cooling-only box with no discharge sensor wire `zone.dat` to the AHU supply air temperature (reading recorded in the matrix, 5.2.1.3.b).

## C. Per-program point lists
{chr(10).join(per)}

See specs/zones_*.md for full point schedules (including parameters and defaults) and block tables.
"""


def main():
    reg, progs = Z.build_all()
    os.makedirs(os.path.join(ROOT, "specs"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "interfaces"), exist_ok=True)
    names = dict(sp="zones_sp", loops="zones_loops", alarm="zones_alarm", vent="zones_vent", tav="zones_tav")
    for k, p in progs.items():
        with open(os.path.join(ROOT, "specs", names[k] + ".md"), "w") as f:
            f.write(spec_md(k, p))
    with open(os.path.join(ROOT, "interfaces", "zones.md"), "w") as f:
        f.write(interface_md(progs))
    print("wrote", ", ".join(names.values()), "and interfaces/zones.md")


if __name__ == "__main__":
    main()
