"""
docs_ahu_b.py - writes the ahu_b program specs (specs/ahu_b_*.md) and the interface document (interfaces/ahu_b.md)
from the generated programs, so the point schedules and block tables can never drift from the code.
Usage:  python3 tools/docs_ahu_b.py        (offline; writes only under g36v2/specs and g36v2/interfaces)
Narrative (clause-numbered logic steps) is hand-written below; page numbers are PRINTED pages of Guideline 36-2021.
"""
import os
import sys
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prog_ahu_b as B  # noqa: E402

ROOT = os.path.dirname(HERE)
TODAY = "2026-10-25"
PLUGIN = "optergy-ddc-programming plugin"

# ------------------------------------------------------------------------------------------------------------
# narratives: program key -> (title, source, [(clause, page, step text)], [live-mode test rows], [open items])
# ------------------------------------------------------------------------------------------------------------
N = {}
N["vent"] = (
    "Outdoor air setpoints (62.1 / Title 24) and zone aggregation", "5.16.3, 5.16.4.1-.2, 5.16.5.1-.2, 5.16.6.1-.2, 5.16.11.2 fractions; 3.1.4.2, 3.2.1.3",
    [("5.16.3.1.b / 3.1.4.2.a", "p.115, 10-11", "Design inputs DesVou, DesVot (AV parameters; the standard gives no numeric default - placeholders)."),
     ("5.16.3.1.c.1", "p.115", "Vou = MIN(DesVou, sum(Vbz-A* + Vbz-P*)) over Occupied-Mode zones (Occupied flag x value per zone slot)."),
     ("5.16.3.1.d", "p.115", "Vps = sum of Vpz of Occupied zones (exported as ahu.vps_occ; ahu.vps is ahu_a's all-zone total)."),
     ("5.16.3.1.e", "p.115", "Zpz = Voz / Vpz per occupied zone (divisor guarded >= 0.1 L/s: implementation)."),
     ("5.16.3.1.f", "p.115", "Zp = max(Zpz) (chain of HLL max blocks)."),
     ("5.16.3.1.g", "p.116", "Ev = 1 + Vou/Vps - Zp (Vps guarded >= 0.1 L/s)."),
     ("5.16.3.1.h", "p.116", "MinOAsp = MIN(Vou / Ev, DesVot) (Ev guarded >= 0.05: implementation)."),
     ("5.16.3.2.c.1/.2", "p.116", "AbsMinOA* = MIN(AbsMinOA, sum Zone-Abs-OA-min of Occupied zones); DesMinOA* likewise."),
     ("5.16.5.2.c / 5.16.6.2.c", "p.121, 124", "Title 24: MinOAsp reset by the highest zone CO2 loop signal, AbsMinOA* at 50 % to DesMinOA* at 100 % (clamped 50..100)."),
     ("5.16.4.1.c", "p.117", "62.1: MinDPsp = DesMinDP x (MinOAsp / DesVot)^2."),
     ("5.16.4.2.d-e", "p.117", "Title 24: AbsDPsp* = AbsMinDP x (AbsMinOA*/AbsMinOA)^2, DesDPsp* likewise; MinDPsp reset AbsDPsp* @50 % .. DesDPsp* @100 % of the highest CO2 loop."),
     ("5.16.11.2.a/.b", "p.130", "Occupied fractions for S-R-DIFF*: sum Vbz-A (occupied) / sum Vbz-A (all); sum Varea-min (occupied) / sum (all). Both 0 when no zone is occupied.")],
    [("Zones 1-8 per tests/test_ahu_b.py::test_vent_62_1_and_dp", "MinOAsp, Ev, MinDPsp as in the reference model"),
     ("Title 24: CO2 loop 0/50/75/100 %", "MinOAsp/MinDPsp as test_vent_title24")],
    ["Zone slots are local mirror points: re-point to the zone programs (or build with a larger nz).",
     "Design values (DesVou, DesVot, AbsMinOA, DesMinOA, DesMinDP, AbsMinDP) are PLACEHOLDERS - set from the AHU schedule / TAB report."])

N["econ"] = (
    "Economizer high limits (ASHRAE 90.1-2019 / Title 24-2019)", "5.1.17.1-.3, 3.1.4.3, 5.1.5.1",
    [("3.1.4.3 / 5.1.17.1", "p.11-12, 52", "Parameters: code basis (1 = 90.1, 2 = Title 24), climate zone code, high-limit device type 1..5. Setpoints are selected automatically from the tables."),
     ("5.1.17.2 fixed dry bulb", "p.53", "90.1: TOA > 24 C in 1b,2b,3b,3c,4b,4c,5b,5c,6b,7,8; > 21 C in 5a,6a; > 18 C in 1a,2a,3a,4a."),
     ("5.1.17.2 differential dry bulb", "p.53", "90.1: TOA > TRA, allowed only in 1b,2b,3b,3c,4b,4c,5a,5b,5c,6a,6b,7,8."),
     ("5.1.17.2 enthalpy rows", "p.53", "Fixed enthalpy + fixed DB: hOA > 66 kJ/kg or TOA > 24 C (all zones). Differential enthalpy + fixed DB: hOA > hRA or TOA > 24 C."),
     ("5.1.17.3", "p.53", "Title 24: fixed DB 24 C (CZ 1,3,5,11-16), 23 C (2,4,10), 22 C (6,8,9), 21 C (7); differential DB TOA > TRA - 0/1/2/3 K by the same groups; fixed enthalpy as above; no differential enthalpy."),
     ("3.1.4.3.a.2.iii", "p.11", "Device 3 = fixed DB + differential DB: economizer OFF when either is exceeded."),
     ("5.1.17.1 (config)", "p.52", "A device/zone pairing the table does not allow ('Allowed only in these zones') sets cfg_err and locks the economizer out (fail safe: implementation)."),
     ("5.1.5.1", "p.41", "AHU-intake OAT valid only with the supply fan proven ON and the AHU in Occupied, Cooldown or Setup mode (modes with the economizer enabled).")],
    [("tests/test_ahu_b.py::test_econ_high_limit_all_tables", "all zones x devices x temperatures agree with the printed tables")],
    ["Enthalpy inputs (site.oa_h, ahu.ra_h) must be computed outside (PT Enthalpy block is not in the generator catalogue).",
     "Comparator behaviour at exact equality is UNCONFIRMED; the high-limit exit deadband parameter is 0 (literal: no hysteresis)."])

N["freeze"] = (
    "Freeze protection stages 1-3", "5.16.12.1-.3",
    [("5.16.12.1", "p.131", "Stage 1: SAT < 4.4 C for 5 min -> two HW plant requests, economizer locked out (OA damper to minimum), heating coil holds SAT >= 6 C; exit when SAT > 7 C for 5 min."),
     ("5.16.12.2", "p.131", "Stage 2: SAT < 3.3 C for 5 min -> close economizer and minimum OA dampers for 1 hour (Level 3 alarm in g36_ahub_alarm); after 1 h min OA resumes and stage 1 is the previous stage; re-entry needs 5 min below 3.3 C again."),
     ("5.16.12.3", "p.131", "Stage 3: freeze-stat, OR SAT < 3.3 C for 15 min, OR SAT < 1 C for 5 min -> ahu.sf_lockout (supply and return/relief fans off), OA dampers closed, CHW valve 100 % and CHW pump request, two HW requests, coil holds higher of SAT/MAT at 27 C, Level 2 alarm."),
     ("5.16.12.3.a", "p.131", "Temperature trips latch until the operator software reset; a freeze-stat trip follows the physical input and has no software reset."),
     ("5.16.12.1-.3 (gate)", "p.131", "Parameter gate_fan (default 0 = literal): 1 evaluates the stages only while the supply fan is proven ON.")],
    [("tests/test_ahu_b.py::test_freeze_*", "timelines agree with the stepwise reference (5 min, 15 min, 1 h, 7 C exit, latch/reset)")],
    ["Heating-coil loop gains (Kp 20, Ki 10) are placeholders (not in the standard).",
     "The stage 3 'energize CHW pump system' is a signal (ahu.frz_chw) that the CHW plant program must honour."])

N["minoa"] = (
    "Minimum outdoor air control (DP / AFMS / common damper)", "5.16.4.3-.4, 5.16.5.3-.4, 5.16.6.3, 5.16.2.3.a.1/b.1-3",
    [("5.16.4.3 / 5.16.5.3", "p.117, 121", "Open the minimum OA damper (100 %) when the supply fan is proven ON, Occupied and MinDPsp (DP) / MinOAsp (AFMS) > 0; closed otherwise."),
     ("5.16.4.4.a.1 / b.1-b.2", "p.118-119", "MRA-P scales 95 % at 100 % fan speed to 20 % at minimum speed; MOA-P 5 % to 80 %; 100 % / 0 % when not calculated."),
     ("5.16.4.4.a.2 / b.3", "p.118-119", "Enable when Occupied and, for 10 min, (i) high limit exceeded or (ii) return damper > MRA-P (return fan) / economizer < MOA-P (relief) with min OA damper open."),
     ("5.16.4.4.a.4 / b.5", "p.118-120", "Disable when not Occupied, or both for 10 min: high limit not exceeded and (min damper closed or return damper 10 % below MRA-P)."),
     ("5.16.4.4.a.3 / b.4", "p.118-120", "Sequence on enable: return damper fully open; after 15 s economizer closed; after a further 3 min return released to the SAT loop; MaxRA-P modulated 100 -> 0 % to hold MinDPsp / MinOAsp."),
     ("5.16.4.4.a.5 / b.6", "p.119-120", "On disable MaxRA-P = 100 % and the economizer is fully open (return-fan units) / SAT loop control."),
     ("5.16.6.3.a", "p.124", "Common damper: loop enabled when the fan is proven ON and Occupied; output zero otherwise."),
     ("5.16.6.3.b", "p.124", "Return-fan unit: direct-acting loop -> MaxRA-P; after 10 min of high limit the return damper is driven directly to MaxRA-P (economizer open); released after 10 min not exceeded or when not Occupied."),
     ("5.16.6.3.c", "p.125", "Relief unit: reverse-acting loop -> MinOA-P (0..100 % over 0..50 %) and MaxRA-P (100..0 % over 50..100 %) per Figure 5.16.6.3; after 10 min of high limit: return open, +15 s MaxOA-P = MinOA-P, +3 min return = MaxRA-P; release: MaxOA-P = 100 %."),
     ("5.16.2.3.b.2", "p.112", "Separate min OA damper: MinOA-P = 0 %.")],
    [("tests/test_ahu_b.py::test_minoa_*", "scaling, enable/disable timers, sequence timing, Figure 5.16.6.3 points")],
    ["Loop gains are placeholders (the standard gives none).",
     "5.16.5.4.a.4.i prints 'are exceeded' for the disable condition; implemented as 'not exceeded' (see matrix Note).",
     "Return-fan common-damper loop: initial output 100 % (5.1.3 neutral) although 5.16.6.3.a says output zero when disabled (see matrix Note)."])

N["map"] = (
    "Damper legs of Figure 5.16.2.3, final damper and valve arbitration, commissioning overrides",
    "5.16.2.3 (damper legs), 5.16.12 overrides, 5.16.15, 5.1.17.1",
    [("5.16.2.3.a/b, Figures 5.16.2.3-1..-3", "p.112-114", "Relief units: economizer MinOA-P -> MaxOA-P from X1 to X1 + 0.68(X2-X1); return damper MaxRA-P -> 0 from X1 + 0.5(X2-X1) to X2. Return-fan units: economizer fully open whenever the AHU is on; return damper MaxRA-P -> 0 from X1 to X2. X1/X2 are ahu_a's SAT-loop signal breakpoints (heating ends / cooling starts); fractions are adjustable (5.16.2.3.c)."),
     ("5.1.17.1 / 5.16.12.1", "p.52, 131", "Economizer disabled (high limit exceeded, OAT invalid, config error, freeze stage 1): relief units hold economizer at MinOA-P and return at MaxRA-P; return-fan units hold return at MaxRA-P."),
     ("5.16.4.4.a.3.i-.ii", "p.118", "Min OA control: return damper forced to 100 %, economizer forced to 0 % when commanded by g36_ahub_minoa; mc_ret_direct sets return = MaxRA-P."),
     ("5.16.12.2 / 5.16.12.3", "p.131", "Freeze stage 2 or 3: economizer and minimum OA dampers 0 % (last in the chain)."),
     ("5.16.15.a-d", "p.143", "Software switches force HW / CHW valve full open or full closed (closed wins over open); freeze protection adds heat after the forcing (safety last)."),
     ("5.16.12.3", "p.131", "Stage 3: CHW valve 100 %.")],
    [("tests/test_ahu_b.py::test_map_*", "legs, overrides and arbitration")],
    ["Breakpoint fractions 0.68 / 0.5 / 0 are read from the geometry of Figures 5.16.2.3-1..-3; the standard says they are representative and contractor-adjusted."])

N["bp"] = (
    "Building pressure, relief damper, relief fans, return fan",
    "5.16.8, 5.16.9, 5.16.10, 5.16.11; 3.2.1.2.a.2-3, 3.2.1.4, 3.2.1.5",
    [("5.16.9.5 / 5.16.10.4", "p.127-128", "Building pressure averaged over 20 samples at 15 s (5-min sliding window, shift register); highest of the sensors (a)."),
     ("5.16.8.1/.2", "p.126", "Method 1: P-only loop holds 12 Pa; relief damper = loop output when the supply fan is proven, closed otherwise."),
     ("5.16.9.4-.7", "p.127-128", "Method 2: loop enabled with the supply fan; one speed signal = MAX(loop, minimum speed) to all operating fans; Stage 0 dampers open above 5 % (closed after 5 min at 0 %); stage up each 7 min above min speed + 15 %; stage down each 5 min below min speed."),
     ("5.16.9.7.b.1/.2", "p.127-128", "Shared inlet plenum: non-operating fans' dampers closed above stage 0; otherwise they stay open while the supply fan is proven."),
     ("5.16.9.2 / 5.1.15.3", "p.127, 48", "Two relief fans lead/lag by Staging Runtime (order changes only when both on or both off)."),
     ("5.16.9.8", "p.128", "Fan in Level 2 alarm with status OFF: discharge damper closed above stage 0."),
     ("5.16.10.2/.3/.5", "p.128-129", "Method 3: return fan runs with the supply fan; loop enabled with supply and return fans proven and min OA damper open; 0-50 % loop output -> exhaust 0-100 %; 50-100 % resets RFDSP RFDSPmin -> RFDSPmax; return fan PI holds the discharge static pressure."),
     ("5.16.11.1-.3", "p.130", "Method 4: S-R-DIFF* = S-R-DIFF x occupied fraction (62.1 area / Title 24 Varea-min); return fan holds return airflow = supply airflow - S-R-DIFF*."),
     ("5.16.11.4", "p.130", "Reverse-acting P-only loop, setpoint Vrf-max + S-R-DIFF*, output 0-100 % = maximum supply fan speed (ahu.sf_speed_lim = MIN(command, maximum))."),
     ("5.16.11.5", "p.130", "Exhaust dampers enabled with supply and return fans proven; position = 100 % - return damper.")],
    [("tests/test_ahu_b.py::test_bp_*", "window average, each method, staging timers, lead/lag")],
    ["Building-pressure loop gain, bias, RFDSPmin/max, S-R-DIFF, Vrf-max, minimum speeds are placeholders for TAB values (3.2.1.2/.4/.5).",
     "Relief-fan staging is generated for exactly two fans."])

N["req"] = (
    "Plant requests and request-hours", "5.16.16.1-.4, 5.1.14.2",
    [("5.16.16.1.a-d", "p.143", "CHW reset requests: SAT exceeds SATsp by 3 K for 2 min -> 3; else by 2 K for 2 min -> 2; else CHW valve > 95 % until < 85 % -> 1; else 0."),
     ("5.16.16.2.a-b", "p.144", "Chiller plant request: CHW valve > 95 % until < 10 % -> 1 else 0."),
     ("5.16.16.3.a-d", "p.144", "HW reset requests: SAT 17 K below setpoint for 5 min -> 3; 8 K -> 2; else HW valve > 95 % until < 85 % -> 1; else 0 (only with a heating coil)."),
     ("5.16.16.4.a-b", "p.144", "Heating plant request: HW valve > 95 % until < 10 % -> 1 else 0."),
     ("5.1.14.2.a.1 / c", "p.44-45", "Importance-Multiplier (default 1) x requests before they are sent (reset requests only)."),
     ("5.1.14.2.a.2-.5", "p.44-45", "Request-Hours accumulator every x = 5 min while SystemOK; run-hours = hours not Unoccupied; reset automatically above 400 run-hours or by the operator."),
     ("5.1.14.2.a.4/.6", "p.44-45", "Cumulative % = request-hours / run-hours; Level 4 alarm condition when multiplier > 0, Cum% > 70 and run-hours > 40 (alarm in g36_ahub_alarm)."),
     ("5.16.12.1/.3", "p.131", "Freeze stages 1/3 add two (or more) HW requests and a heating plant request.")],
    [("tests/test_ahu_b.py::test_requests_*, test_request_hours_*", "timelines agree with the stepwise reference")],
    ["gate_fan = 0 reproduces the literal text (no supply-fan condition); set 1 to stop requests from an idle unit."])

N["alarm"] = (
    "AHU alarms, alarm rules, hierarchical suppression, SystemOK", "5.16.13.1-.5, 5.1.12.1-.5, 5.1.19.2-.7, 5.1.14.2.a.6, 5.16.12.2/.3 alarms",
    [("5.1.12.1", "p.42", "Levels 1-4 carried in each alarm name; Level 2 = critical equipment, 3 = urgent, 4 = normal."),
     ("5.1.12.3.a", "p.42", "Exit hysteresis (time) default 5 s on every alarm (DOB)."),
     ("5.1.12.4", "p.43", "Latching default: L1, L2 latching (acknowledge required); L3, L4 non-latching. Parameter per alarm."),
     ("5.1.12.5", "p.43", "Post-exit suppression defaults L1 0, L2 5 min, L3 24 h, L4 7 d; parameter per alarm."),
     ("5.1.12.2.a/b", "p.42", "Maintenance mode suppresses announcement of all alarms except Level 1 (still logged: *_log points); daily Level 3 reminder from a Schedule-block trigger."),
     ("5.16.13.1", "p.132", "Fan runtime (Runtime block) above 1500 h -> Level 4; count restarts when acknowledged."),
     ("5.16.13.2", "p.132", "Status differs from command for 15 s: commanded on / status off Level 2; commanded off / status on Level 4. Same rule applied to return and relief fans."),
     ("5.16.13.3", "p.132", "Filter DP > MAX(DP100 x x^1.4, 12.5 Pa) for 10 min with airflow (or speed) > 20 %: Level 4 (x^1.4 piecewise-linear, < 0.5 % error)."),
     ("5.16.13.4/.5", "p.132", "Building pressure > 25 Pa for 5 min Level 3; < 0 Pa for 5 min Level 4."),
     ("5.16.12.2/.3", "p.131", "Freeze stage 2 Level 3 (minimum ventilation interrupted); stage 3 Level 2 (unit shut down by freeze protection)."),
     ("5.1.19.2-.4", "p.55", "SystemOK = fan proven ON and SAT/DSP within tolerance of setpoint for 5 min and no inhibiting Level 1-3 alarm (inhibit flag per alarm; Level 4 do not inhibit by default)."),
     ("5.1.19.7", "p.56", "Fan failure-to-start / failure-to-stop alarms are never hierarchically suppressed.")],
    [("tests/test_ahu_b.py::test_alarm_*, test_system_ok_5_1_19", "timers, latching, post-exit suppression, maintenance mode, SystemOK")],
    ["Percent-of-limit exit hysteresis (5.1.12.3.b) is not implemented (default 0 % is equivalent)."])

N["afdd"] = (
    "Automatic fault detection and diagnostics (FC#1-FC#15)", "5.16.14.1-.15, Tables 5.16.14.2-.4, .7, .8",
    [("5.16.14.1/.12", "p.133", "Evaluated continuously for this AHU; faults not applicable to the current operating state are not evaluated."),
     ("5.16.14.2-.4", "p.133-135", "Operating state OS#1-#5 from commanded HC, CC and return damper (return fan) / economizer damper (relief, separate or common damper) per Tables 5.16.14.2-.4."),
     ("5.16.14.6.a", "p.136", "Rolling 5-min averages, 1-min sampling (5-sample shift registers), sampling period adjustable per point."),
     ("5.16.14.6.b-d", "p.136-137", "%OA = (MAT-RAT)/(OAT-RAT) (or AFMS); %OAmin = MinOAsp / airflow; OS = changes in the previous 60 minutes (59 one-minute bins + current)."),
     ("5.16.14.7, Table 5.16.14.7", "p.137-138", "TSF 1 K, TMIN 6 K, eps_SAT 1, eps_RAT 1, eps_MAT 3, eps_OAT 1, eps_F 30 %, eps_VFDSPD 5 %, eps_DSP 25 Pa, OSMAX 7, ModeDelay 30, AlarmDelay 30, TestModeDelay 120 min; all operator-adjustable."),
     ("5.16.14.8, Table 5.16.14.8", "p.138-141", "FC#1..FC#15 equations exactly as printed (>= / <= / > as printed; square roots by Newton iteration)."),
     ("5.16.14.9", "p.141-142", "FC set applicable to each OS; FC#2,3,5,8,10,12 omitted without a MAT sensor, FC#7 without a heating coil."),
     ("5.16.14.10", "p.143", "Operator can suppress the alarm of any fault condition (announcement; still logged)."),
     ("5.16.14.11", "p.143", "Evaluation suspended when the AHU is not operating and for ModeDelay after a mode change of any Zone Group."),
     ("5.16.14.13", "p.143", "A fault must be TRUE continuously for AlarmDelay before it is reported (alarm entry delay)."),
     ("5.16.14.14", "p.143", "Test mode: ModeDelay = AlarmDelay = 0 for TestModeDelay minutes after the operator command."),
     ("5.16.14.15 / 5.1.19.5", "p.143, 56", "Level 3 alarms. FC#5, #7 (low temperature) suppressed when the HW system is not OK; FC#12, #13 (high temperature) when the CHW system is not OK.")],
    [("tests/test_ahu_b.py::test_afdd_*", "operating states, 260 random scenarios against Table 5.16.14.8, boundaries, FC#4 window, delays, suppression")],
    ["The possible-diagnosis lists of Table 5.16.14.8 are documented here, not carried in the alarm text (BACnet description only).",
     "Which FCs are high/low temperature alarms for 5.1.19.5 is an interpretation."])


def _instance_summary(p):
    nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output", "Comment"))
    return nb


def spec_text(key, p, reg):
    title, source, steps, tests, opens = N[key]
    nb = _instance_summary(p)
    out = []
    out.append(f"# {p.name} - {title}")
    out.append("")
    out.append(f"Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)")
    out.append(f"Source SOO: ASHRAE Guideline 36-2021, {source}   Prepared: {TODAY}   Status: DRAFT - offline only, not imported, not published")
    out.append(f"Files: `importable/ahu_b/{p.name}.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: {nb}   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)")
    out.append("")
    out.append("All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.")
    out.append("")
    out.append("## 0. Requirements implemented (clause-numbered logic steps)")
    out.append("")
    out.append("| Clause | Page (printed) | Step / default |")
    out.append("|---|---|---|")
    for c, pg, t in steps:
        out.append(f"| {c} | {pg} | {t} |")
    out.append("")
    out.append("## 1. Point schedule")
    out.append("")
    out.append("Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.")
    out.append("")
    out.append(p.point_table())
    out.append("")
    out.append("## 2. Pages")
    out.append("")
    out.append("| Page | Blocks |")
    out.append("|---|---|")
    for pg in p.pages:
        n = sum(1 for g, b in p.blocks if g == pg and b["type"] not in ("Input", "Output", "Comment"))
        seqs = [b["seq"] for g, b in p.blocks if g == pg and "seq" in b]
        band = f"{min(seqs)}-{max(seqs)}" if seqs else "-"
        out.append(f"| {pg} | {n} (seq {band}) |")
    out.append("")
    out.append("## 3. Block table (spec-template format; one row per pin, stored pin names)")
    out.append("")
    out.append("Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.")
    out.append("")
    out.append(p.block_table())
    out.append("")
    out.append("## 4. Expected Live-Mode results (test script)")
    out.append("")
    out.append("The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.")
    out.append("")
    out.append("| Step | Force / run | Expect |")
    out.append("|---|---|---|")
    for i, (a, b) in enumerate(tests, 1):
        out.append(f"| {i} | {a} | {b} |")
    out.append("")
    out.append("## 5. Open items / UNCONFIRMED behaviour to check before publish")
    out.append("")
    for o in opens:
        out.append(f"- {o}")
    out.append("- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.")
    out.append("- Nothing in this area has been imported into or tested on a controller.")
    out.append("")
    return "\n".join(out)


def roles_by_id(progs):
    """id -> {'out': [prog...], 'in': [...], 'par': [...]}"""
    d = {}
    for k, p in progs.items():
        for pt in p.points:
            r = pt["role"].rstrip("*")
            if r in ("in", "out", "par"):
                d.setdefault(pt["id"], {}).setdefault(r, []).append((k, pt))
    return d


def interface_text(reg, progs):
    import prog_ahu_a as A
    byid = roles_by_id(progs)
    key_by_id = {v["id"]: k for k, v in reg.shared.items()}
    rows_out, rows_in, rows_par = [], [], []
    for pid, rr in sorted(byid.items(), key=lambda kv: (kv[0].split("-")[0], int(kv[0].split("-")[1]))):
        key = key_by_id.get(pid)
        if not key:
            continue
        any_pt = next(iter(next(iter(rr.values()))))[1]
        prods = [k for k, _ in rr.get("out", [])]
        cons = [k for k, _ in rr.get("in", [])] + [k for k, _ in rr.get("par", [])]
        owner = None
        OPER = {"ahu.fz_reset", "ahu.cx_hw_open", "ahu.cx_hw_closed", "ahu.cx_chw_open", "ahu.cx_chw_closed", "ahu.rlf_rt_reset",
                "ahu.alm_ack", "ahu.maint", "ahu.maint_daily", "ahu.fdd_test"}
        if prods:
            owner = "g36_ahub_" + prods[0]
        elif key in A.IFACE:
            owner = "ahu_a (" + A.IFACE[key]["owner"] + ")"
        elif key in OPER:
            owner = "operator (graphic / schedule)"
        elif key in ("chw.system_ok", "hw.system_ok"):
            owner = "plant area (" + key.split(".")[0] + ")"
        elif "par" in rr:
            owner = "engineer / operator parameter"
        name = any_pt["name"]
        row = (key, pid, name, any_pt["unit"], owner, cons, prods)
        if "par" in rr and not prods and any(r == "par" for r in rr):
            rows_par.append(row)
        elif prods:
            rows_out.append(row)
        else:
            rows_in.append(row)
    L = []
    L.append("# Interface of area `ahu_b` (G36-2021 5.16 second half: damper arbitration, minimum OA, relief/return, freeze, alarms, AFDD)")
    L.append("")
    L.append(f"Generated {TODAY} by tools/docs_ahu_b.py from the programs themselves. Shared names follow CONVENTIONS.md (`ahu.*`, `site.*`, `zone.*`, `chw.*`, `hw.*`, `alarm.*`).")
    L.append("")
    L.append("## 1. Programs and recommended execution order")
    L.append("")
    L.append("| # | Program | Clauses | Blocks |")
    L.append("|---|---|---|---|")
    for i, (k, p) in enumerate(progs.items(), 1):
        L.append(f"| {i} | `{p.name}` | {N[k][1]} | {_instance_summary(p)} |")
    L.append("")
    L.append("Programs run in separate PT projects. Producer -> consumer links that point backwards in this order (minoa <-> map, req -> alarm -> afdd) are one-scan lag by design and have no stability impact.")
    L.append("")
    L.append("## 2. Configuration switches (parameters; engineer selections)")
    L.append("")
    L.append("| Parameter (shared key) | Values | Standard |")
    L.append("|---|---|---|")
    L.append("| `ahu.bp_method` | 0 barometric relief only, 1 relief damper without fan (5.16.8), 2 relief fan(s) (5.16.9), 3 return fan with direct building pressure (5.16.10), 4 return fan with airflow tracking (5.16.11) | 5.16.7 selection note (p.126) |")
    L.append("| `ahu.oa_ctl` | 1 separate min OA damper + DP (5.16.4), 2 separate damper + AFMS (5.16.5), 3 single common damper + AFMS (5.16.6); common damper with DP is not supported by the standard | 5.16.3 selection note (p.116) |")
    L.append("| `ahu.vent_t24` | 0 ASHRAE 62.1, 1 California Title 24 | 5.16.3 |")
    L.append("| `ahu.econ_basis` | 1 ASHRAE 90.1-2019, 2 California Title 24-2019 | 3.1.4.3 (p.11) |")
    L.append("| econ `cz` | ASHRAE: 11=1a 12=1b 21=2a 22=2b 31=3a 32=3b 33=3c 41=4a 42=4b 43=4c 51=5a 52=5b 53=5c 61=6a 62=6b 70=7 80=8; Title 24: 1..16 | 5.1.17.2/.3 (p.53) |")
    L.append("| `ahu.econ_dev` | 1 fixed dry bulb, 2 differential dry bulb, 3 fixed + differential dry bulb, 4 fixed enthalpy + fixed dry bulb, 5 differential enthalpy + fixed dry bulb (90.1 only) | 3.1.4.3.a.2 / b.2 (p.11-12) |")
    L.append("| `ahu.has_htg` (ahu_a), `ahu.has_clg`, `ahu.has_mat` | coil / sensor presence | 5.16.2.3, 5.16.14.8 table notes |")
    L.append("")
    L.append("Return-fan units are `bp_method` 3 or 4; relief damper / relief fan units are 1 or 2; 0 is barometric relief with a return-damper-position sequence only (relief dampers follow no loop).")
    L.append("")

    def table(title, rows, with_prod):
        L.append(f"## {title}")
        L.append("")
        L.append("| Key | Point | Name | Unit | Owner / producer | Consumed by |")
        L.append("|---|---|---|---|---|---|")
        for key, pid, name, unit, owner, cons, prods in rows:
            L.append(f"| `{key}` | {pid} | {name} | {unit} | {owner or 'field / other area'} | {', '.join(sorted(set('g36_ahub_' + c for c in cons))) or '-'} |")
        L.append("")

    table("3. OUT (shared): points ahu_b produces", rows_out, True)
    table("4. IN (shared): points ahu_b needs from other areas or field I/O", rows_in, False)
    table("5. Parameters shared between ahu_b programs (and ahu_a)", rows_par, False)
    L.append("## 6. What other areas must do with ahu_b outputs")
    L.append("")
    L.append("- **ahu_a**: wire `ahu.sf_lockout` (BV 408) into the supply fan command (already in ahu_a's program: command = request AND NOT lockout); read `ahu.system_ok` (BV 409) for the request-hours accumulators; bind the supply fan VFD AO to `ahu.sf_speed_lim` (not `ahu.sf_speed`) when `bp_method` = 4 (5.16.11.4 maximum speed); consume nothing else.")
    L.append("- **ahu_a produces** (read by ahu_b): `ahu.f_occ`, `ahu.mode`, `ahu.sf_cmd`, `ahu.sf_run`, `ahu.sf_status`, `ahu.sf_speed`, `ahu.min_fan_spd`, `ahu.vps`, `ahu.dsp`, `ahu.dsp_sp`, `ahu.sat`, `ahu.sat_sp`, `ahu.sat_loop`, `ahu.sat_x1`, `ahu.sat_x2`, `ahu.htg_coil_loop`, `ahu.clg_coil_loop`, `ahu.has_htg`, `ahu.rh_reset`, `ahu.f_un`, `zone.mode1..4`, `site.oat`.")
    L.append("- **Zone programs**: per zone slot i (1..8) provide to g36_ahub_vent: occupied flag, Vbz-A, Vbz-A*, Vbz-P*, Voz, Vpz, Zone-Abs-OA-min, Zone-Des-OA-min, Varea-min, CO2 loop signal; and honour `ahu.system_ok` = FALSE as 'suppress all load alarms' (5.1.19.5.c). Zone slots are local mirror points to be re-pointed (CONVENTIONS section 3).")
    L.append("- **HW plant**: sum `ahu.r_hw` (HW reset requests incl. freeze) into its T&R request count and `ahu.r_hw_plant` into the plant enable request count; publish `hw.system_ok`. **CHW plant**: `ahu.r_chw`, `ahu.r_chw_plant`, `ahu.frz_chw` (energize CHW pump system, 5.16.12.3); publish `chw.system_ok`.")
    L.append("- **Field I/O**: AHU-intake OAT (`site.oat`), RAT, MAT (averaging), OA enthalpy and RA enthalpy (external Enthalpy block), OA AFMS or damper DP, return airflow (AFMS or from fan speed), return-fan discharge static pressure, one or two building pressure sensors, relief fan status, freeze-stat, filter DP; outputs to dampers, valves, fans per section 3.")
    L.append("")
    L.append("## 6b. Physical outputs to bind (AO / BO)")
    L.append("")
    L.append("| Point | Bind to |")
    L.append("|---|---|")
    for k, t in (("ahu.eco_damper", "economizer / OA damper actuator (AO)"), ("ahu.minoa_damper", "minimum OA damper actuator (BO, 100 % = open)"),
                 ("ahu.ret_damper", "return air damper actuator (AO)"), ("ahu.exh_damper", "relief / exhaust damper actuator (AO)"),
                 ("ahu.hw_valve", "heating coil valve (AO)"), ("ahu.chw_valve", "cooling coil valve (AO)"),
                 ("ahu.rf_cmd / ahu.rf_speed", "return fan start (BO) / VFD speed (AO)"),
                 ("ahu.rlf_cmd1,2 / ahu.rlf_speed / ahu.rlf_damper1,2", "relief fan starts (BO) / common VFD speed (AO) / discharge dampers (BO)"),
                 ("ahu.sf_speed_lim", "supply fan VFD speed (AO) instead of ahu.sf_speed"),
                 ("ahu.frz_chw", "CHW plant: energize pump system (5.16.12.3)"),
                 ("alarm.ahu_*", "alarm objects (BV) with the Level in the name; *_log = unsuppressed (5.1.19)")):
        L.append(f"| `{k}` | {t} |")
    L.append("")
    L.append("## 7. Point bands")
    L.append("")
    L.append(f"AV/BV 2000 upward (inside the P864 DDC range AV 1-5000; the band is chosen to stay clear of ahu_a: 400-487 interface, 500-999 locals). Total used: AV 2000-{reg.next['AV'] - 1}, BV 2000-{reg.next['BV'] - 1}. In the demo Local Device the Add dialog clamps AV instances at 1999 (CONVENTIONS section 1): create these objects on a dedicated device or re-base with `prog_ahu_b.build(av_base, bv_base)`.")
    L.append("")
    return "\n".join(L)


def main():
    reg, progs = B.build()
    os.makedirs(os.path.join(ROOT, "specs"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "interfaces"), exist_ok=True)
    names = {"vent": "01_vent", "econ": "02_econ", "freeze": "03_freeze", "minoa": "04_minoa", "map": "05_map", "bp": "06_bp",
             "req": "07_req", "alarm": "08_alarm", "afdd": "09_afdd"}
    for k, p in progs.items():
        path = os.path.join(ROOT, "specs", f"ahu_b_{names[k]}.md")
        with open(path, "w") as f:
            f.write(spec_text(k, p, reg))
        print("wrote", path)
    path = os.path.join(ROOT, "interfaces", "ahu_b.md")
    with open(path, "w") as f:
        f.write(interface_text(reg, progs))
    print("wrote", path)


if __name__ == "__main__":
    main()
