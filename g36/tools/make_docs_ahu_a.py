#!/usr/bin/env python3
"""Generate interfaces/ahu_a.md and specs/ahu_a_*.md from tools/prog_ahu_a.py. OFFLINE ONLY.  Run: python3 tools/make_docs_ahu_a.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prog_ahu_a as A  # noqa: E402

ROOT = os.path.dirname(HERE)
STD = "ASHRAE Guideline 36-2021 (printed page numbers; PDF page = printed + 2)"

NARR = {
    "mode_fan": dict(
        file="ahu_a_01_mode_fan.md",
        purpose="AHU system mode state machine (5.15) and supply fan start/stop with Vps totalisation (5.16.1.1).",
        clauses=[
            ("5.15.1 (p.109)", "AHU mode = highest zone-group mode by hierarchy Occupied > Cooldown > Setup > Warmup > Setback > Unoccupied", "five Within-any-zone-group blocks, exclusive flags by And/Negate chain, Switch chain -> `ahu.mode`"),
            ("5.16.1.1.a (p.109)", "fan runs in Cooldown, Setup, Occupied", "Or(f_occ, f_cd, f_su)"),
            ("5.16.1.1.b (p.109)", "with perimeter VAV-reheat boxes fan also runs in Setback and Warmup", "And(`ahu.perim_reheat`, Or(f_wu, f_sb))"),
            ("5.16.1.1 / 5.1.6", "command = request and not locked out; proven = status matches command", "And(request, !`ahu.sf_lockout`) -> `ahu.sf_cmd`; And(cmd, Or(status, !has_status)) -> `ahu.sf_run`"),
            ("5.16.1.1.c (p.109)", "Vps = sum of VAV box airflows (or supply AFMS when selected)", "8-input Addition; Switch on `ahu.use_afms`"),
        ],
        tests=[
            ("zone.mode1..4 = every combination of 1..6 (1296)", "`ahu.mode` and the six flags equal the highest-priority mode; flags exclusive"),
            ("mode x perim_reheat x lockout x has_status x status", "`ahu.sf_cmd` / `ahu.sf_run` per 5.16.1.1.a-b and 5.1.6"),
            ("zone.vact1..8 = 120,80,55,0,300,42.5,10,7.5; then AFMS=999 with use_afms=1", "Vps = 615 L/s; then 999"),
        ],
        open=["Only 4 zone-group slots and 8 VAV-box slots per program; extend by re-running the generator with larger NZG/NZ (Addition is limited to 16 inputs).",
              "Zone-group modes arrive as local mirror AVs (`zone.mode1..4`); re-point to the zone agent's outputs / remote `<dev>:AV-n` by hand.",
              "Supply-fan manual/commissioning overrides (5.16.15) are not in this program."]),
    "sp_reset": dict(
        file="ahu_a_02_sp_reset.md",
        purpose="Static pressure setpoint reset by Trim & Respond (Table 5.16.1.2) and supply fan speed control; zone static pressure request summation with Importance-Multiplier and request-hours (5.1.14.2).",
        clauses=[
            ("5.1.14.2.a.1, .c", "R = sum over zones of requests x Importance-Multiplier (default 1)", "8 Multiplication + Addition -> `ahu.R_sp`"),
            ("5.1.14.2.a.2-.6", "request-hours accumulator (x = 5 min, only while SystemOK), run-hours, Cum%, resets at 400 h / global command, Level 4 alarm (mult>0, Cum%>70, run-hours>40)", "x-minute DOM pulse; per-zone accumulator with reset; Within-based strict comparisons"),
            ("5.16.1.2.a / Table 5.16.1.2 (p.109-110)", "T&R with SP0 120 Pa, SPmin 25 Pa, SPmax Max_DSP, Td 10 min, T 2 min, I 2, SPtrim -12 Pa, SPres +15 Pa, SPres-max 32 Pa", "`tr_block` (5.1.14.3-.4): device cmd -> Td DOM, proven AND -> active, T pulse, trim/respond Switch, clamp, SP0 when off"),
            ("5.16.1.3.a (p.110)", "fan speed holds DSP at setpoint when proven ON; multiple gain sets vs load indicator (Vps)", "PID (SP<-DSP, FB<-setpoint), Comparator with hysteresis on Vps selects gain set 1/2, 2P-LC PID 0..100 -> min..100 % (I starts at -50 = minimum speed); speed = minimum while commanded but not yet proven (VFD-status deadlock avoidance), 0 when not commanded"),
            ("5.1.2-5.1.4", "loop enabled with the fan, I term neutral on enable, neutral = minimum speed", "Ki gated to 0 (parks I at STUP=-50 = minimum speed, so no windup below minimum); output clamped to TAB minimum speed (3.2.1.2)"),
        ],
        tests=[
            ("Informative Table 5.1.14.4 values, R = 1,2,3,4,6,3,0 at successive steps", "SP = 110,100,115,145,182,197,187 Pa (printed p.46-47); first step one T after Td"),
            ("120 random steps with fractional multipliers", "block graph equals ref_tr_step each step"),
            ("R=20 then R=0", "SP walks to Max_DSP (250 Pa) then to SPmin (25 Pa)"),
            ("fan off / DSP 0 / DSP 400 Pa", "speed 0 / 100 % / TAB minimum (10 %)"),
            ("request-hours: x=5 min pulses, duty patterns, 41 h and 400 h", "accumulators = sum(R x 5/60); Cum%; Level 4 alarm only for zones above 70 % after 40 h; resets"),
        ],
        open=["Max_DSP (250 Pa), min fan speed (10 %) and all PID gains are project values, not standard values.",
              "Run-hours use the AHU mode (not each zone group's own mode) - see matrix 5.1.14.2.a.3.",
              "5.1.9 output rate limit (25 %/min default) is not implemented."]),
    "sat_reset": dict(
        file="ahu_a_03_sat_reset.md",
        purpose="Supply air temperature setpoint (OAT reset up to T-max, T-max by T&R, mode overrides), SAT control loop with enable/deadband, heating and cooling coil legs of the loop map.",
        clauses=[
            ("5.1.14.2.a.1, .c", "R = sum of zone cooling SAT requests x Importance-Multiplier", "as in sp_reset -> `ahu.R_sat`"),
            ("5.16.2.2.b.1 / Table 5.16.2.2 (p.111)", "T-max by T&R: SP0 = SPmax = Max_ClgSAT, SPmin = Min_ClgSAT, Td 10 min, T 2 min, I 2, SPtrim +0.1 K, SPres -0.2 K, SPres-max -0.6 K", "`tr_block` -> `ahu.tmax`"),
            ("5.16.2.2.a-b (p.110-111)", "Occupied/Setup SAT SP = Min_ClgSAT at OAT >= OAT_Max, proportional up to T-max at OAT <= OAT_Min", "2P-LC (OAT) + HLL Min_ClgSAT..T-max"),
            ("5.16.2.2.c (p.112)", "Cooldown SP = Min_ClgSAT", "Switch on `ahu.f_cd`"),
            ("5.16.2.2.d (p.112)", "Warmup and Setback SP = 35 C", "Switch on Or(f_wu,f_sb) and `ahu.sat_wusb35`"),
            ("5.16.2.1 (p.110)", "loop enabled when supply fan proven ON; otherwise disabled with output at deadband (no heating, minimum economizer)", "Switch(`ahu.sf_run`, PID, X1)"),
            ("5.16.2.3 / Figure 5.16.2.3 (p.112-114)", "loop output (0-100 %) mapped to heating coil, economizer, return damper, cooling coil; separate gains per section", "SAT PID with 3 gain sets by section of the previous signal; heating leg 100 %->0 % over 0..X1; cooling leg 0 %->100 % over X2..100; damper legs are ahu_b's"),
        ],
        tests=[
            ("Table 5.16.2.2 defaults, R=5,10,3,2,0 steps", "T-max 17.4, 16.8, 16.6, 16.7, 16.8 (clamped 12..18); long runs hit 12 and 18 exactly"),
            ("OAT -10..25 x all modes", "SAT SP equals ref (Figure 5.16.2.2 values: 12 at OAT >= 21, T-max at <= 16, 15 at 18.5 with T-max 18); Cooldown 12; Warmup/Setback 35"),
            ("fan off", "loop = X1 (deadband), coils 0"),
            ("fan on, SAT = SP", "loop starts at X1 (neutral)"),
            ("SAT hot / cold", "signal rises into cooling leg / falls into heating leg; coil outputs equal the figure legs for every sampled signal"),
        ],
        open=["X1 = 30 %, X2 = 60 % and the three gain pairs are representative values (5.16.2.3.c lets the contractor set them); the standard gives no numbers.",
              "OAT validity (5.1.5.1) is not implemented: `site.oat` is used as given.",
              "Freeze-protection overrides of the coil outputs are ahu_b's (`ahu.htg_coil_loop` / `ahu.clg_coil_loop` are the pre-override commands)."]),
}


def spec_md(key, p):
    n = NARR[key]
    nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
    pages = ", ".join(p.pages)
    out = [f"# {p.name}",
           f"Target: Enterprise/Proton PT (P864 PT format)   Tool: PT   Device instance(s): Local Device",
           f"Source SOO: {STD}, area ahu_a   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published",
           "", f"Purpose: {n['purpose']}", "",
           "## 0. Clause trace (every logic step carries its clause in the block Label)",
           "| Clause | Requirement (paraphrase) | Blocks |", "|---|---|---|"]
    out += [f"| {c} | {r} | {b} |" for c, r, b in n["clauses"]]
    out += ["", "## 1. Point schedule",
            "Shared points (IN/OUT with `*`) have fixed instance numbers; see interfaces/ahu_a.md. Defaults are the standard's where it gives one (cited in matrix), otherwise project inputs/placeholders as flagged in Notes.",
            "", p.point_table(), "", "## 2. Pages",
            "| Page | Seq band | Purpose |", "|---|---|---|"]
    seqs = {}
    for pg, b in p.blocks:
        if "seq" in b:
            seqs.setdefault(pg, []).append(b["seq"])
    for pg in p.pages:
        s = seqs.get(pg, [0])
        out.append(f"| {pg} | {min(s)}-{max(s)} | {pg.replace('_', ' ')} |")
    out += ["", f"Logic blocks: {nb}. Sequence numbers are unique within the program; the three programs must run in the order mode_fan, sp_reset, sat_reset.",
            "", "## 3. Block table", "", p.block_table(), "", "## 4. Expected results (reference test script; automated in tests/test_ahu_a.py)",
            "| Step | Force | Expect |", "|---|---|---|"]
    out += [f"| {i+1} | {f} | {e} |" for i, (f, e) in enumerate(n["tests"])]
    out += ["", "## 5. Open items / UNCONFIRMED behaviour to check before publish"]
    out += [f"- {o}" for o in n["open"]]
    out += ["- Self-feedback reads (T&R `SP + step`, accumulators, run-hours, T&R pulse gate, SAT-section comparators) are intentional one-scan lags; the validator reports them as warnings.",
            "- DOM/DOB timing basis, Comparator boundary behaviour, PID STUP/Ki=0 behaviour: plugin gaps.md items 1, 9, 10 (UNCONFIRMED on hardware).",
            "- Strict `>` tests that must not hold state at equality use Within (inclusive) negated instead of Comparator.", ""]
    return "\n".join(out)


def interface_md(progs):
    rows = ["| Key | Point | Name | Unit | Default | Role | Producer / consumer | Note |", "|---|---|---|---|---|---|---|---|"]
    groups = {"OUT": [], "IN": [], "PAR": []}
    for k, m in A.IFACE.items():
        groups[m["role"]].append((k, m))
    out = ["# Interface of area ahu_a (programs g36_ahu_mode_fan, g36_ahu_sp_reset, g36_ahu_sat_reset)", "",
           "Shared points use FIXED instances, reserved by this area: **AV 400-487 and BV 400-418** (local scratch/params start at AV 500 / BV 420 and stay below 1000; "
           "other agents must not allocate in AV 400-499 / BV 400-419 or must reuse these numbers). A consumer pre-seeds its registry with the same instances "
           "(`prog_ahu_a.IFACE` is the machine-readable source). Units SI. Enum for modes: 1 Occ, 2 WarmUp, 3 CoolDown, 4 Setback, 5 Setup, 6 Unocc.", "",
           "## Work split with ahu_b", "",
           "- ahu_a: 5.15, 5.16.1 (fan start/stop, Vps, static-pressure reset and control), 5.16.2.1, 5.16.2.2 (SAT setpoint + T-max T&R), the SAT control loop itself and the "
           "heating-coil / cooling-coil legs of Figure 5.16.2.3, the AHU-side summation of zone requests with Importance-Multiplier and request-hours (5.1.14.2).",
           "- ahu_b: damper legs of 5.16.2.3 (economizer, return, relief) and everything from 5.16.3 on (OA setpoints, min OA control, relief/return fans, freeze protection, alarms 5.16.13, "
           "AFDD 5.16.14, overrides 5.16.15, plant requests 5.16.16). ahu_b must read `ahu.sat_loop`, `ahu.sat_x1`, `ahu.sat_x2` for its damper legs "
           "(economizer leg starts at X1 from minimum, all damper legs finish by X2 where the cooling coil starts) and `ahu.f_*`/`ahu.mode`/`ahu.sf_run`.",
           "- ahu_b must write the final coil outputs after freeze override from `ahu.htg_coil_loop` / `ahu.clg_coil_loop`, and must drive `ahu.sf_lockout` (freeze stage 3 fan shutdown, "
           "high-static trip) which ahu_a ANDs into the supply fan command.", "",
           "## Shared points (fixed addresses)", "",
           "### OUT (produced by ahu_a, consumed by others)", "", rows[0], rows[1]]
    def row(k, m):
        d = m["default"]
        return f"| `{k}` | {m['kind']}-{m['inst']} | {m['name']} | {m['unit']} | {d} | {m['role']} | {m['owner']} | {m['note']} |"
    out += [row(k, m) for k, m in groups["OUT"]]
    out += ["", "### IN (ahu_a needs these from other areas / field)", "", rows[0], rows[1]]
    out += [row(k, m) for k, m in groups["IN"]]
    out += ["", "### PAR (operator/design parameters, owned by ahu_a, readable by others)", "", rows[0], rows[1]]
    out += [row(k, m) for k, m in groups["PAR"]]
    out += ["", "## Required behaviour of the producers ahu_a depends on", "",
            "- `zone.modeN`: zone-group operating mode per 5.4.6 using the enum above; unused slots 6.",
            "- `zone.r_pN` / `zone.r_satN`: number of static-pressure / cooling-SAT requests from zone N as produced by the zone request sequences (integer 0-3 or per 5.6/5.14 rules), "
            "BEFORE the Importance-Multiplier (ahu_a applies it, 5.1.14.2.c).",
            "- `zone.vactN`: measured box airflow (L/s) of zone N.",
            "- `ahu.dsp`, `ahu.sat`, `site.oat`, `ahu.sf_status`: field inputs (4.6 points).",
            "- `ahu.sf_lockout`: BV, TRUE forces the supply fan off (ahu_b freeze stage 3 / safeties).", "",
            "## 4.6 point list mapping (Multiple-Zone VAV AHU, printed p.29-30)", "",
            "| 4.6 point | Type | ahu_a point | Status |", "|---|---|---|---|",
            "| Supply fan start/stop | DO | `ahu.sf_cmd` BV-406 (re-point output tag to the BO) | implemented |",
            "| Supply fan high static alarm reset (optional) | DO | none | not implemented (hardwired reset; alarm logic is outside ahu_a) |",
            "| Supply fan speed | AO | `ahu.sf_speed` AV-404 (0 % = 0 Hz, 5.1.13.1) | implemented |",
            "| Supply fan status | DI | `ahu.sf_status` BV-410 (+ `ahu.has_sf_status`) | consumed |",
            "| Supply air temperature | AI | `ahu.sat` AV-405 | consumed |",
            "| Duct static pressure | AI | `ahu.dsp` AV-402 | consumed |",
            "| Outdoor air temperature | AI | `site.oat` AV-406 | consumed |",
            "| Cooling signal | AO | `ahu.clg_coil_loop` AV-413 (final value after ahu_b freeze override) | implemented (loop leg) |",
            "| Heating signal | AO | `ahu.htg_coil_loop` AV-412 | implemented (loop leg, if `ahu.has_htg`) |",
            "| Filter pressure drop, heating coil SAT, economizer/return/min-OA dampers, MAT, RAT, OA/min-OA flow, relief and return fan points, building pressure | various | n/a | ahu_b |", ""]
    return "\n".join(out)


def main():
    reg, progs = A.build()
    os.makedirs(os.path.join(ROOT, "specs"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "interfaces"), exist_ok=True)
    for key, p in progs.items():
        open(os.path.join(ROOT, "specs", NARR[key]["file"]), "w").write(spec_md(key, p))
    open(os.path.join(ROOT, "interfaces", "ahu_a.md"), "w").write(interface_md(progs))
    print("docs written")


if __name__ == "__main__":
    main()
