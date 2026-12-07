#!/usr/bin/env python3
"""Generate conformance/vav_matrix.md, interfaces/vav.md and specs/vav_*.md for the VAV area. OFFLINE ONLY.
Run from g36v2/:  python3 tools/vav_docs.py
The matrix rows below are the single source for the status counts reported in the matrix header."""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prog_vav  # noqa: E402

ROOT = os.path.dirname(HERE)
F, P, N, X = "FULL", "PARTIAL", "NOT-IN-PT", "NOT-APPLICABLE-OUT-OF-SCOPE"

# programs: <b>_loops / <b>_alarms / <b>_requests with b = co (5.5) or rh (5.6)
# page names in the programs: modes, loops, zone_state, endpoints, airflow, overrides, damper, reheat | alarms, systemok |
# suppression, sat_requests, pressure_requests, hw_requests, request_hours


def rows_box(sec, b):
    """Rows for section 5.5 (b = 'co') or 5.6 (b = 'rh')."""
    rh = b == "rh"
    L, A, R = f"g36_vav_{b}_loops", f"g36_vav_{b}_alarms", f"g36_vav_{b}_requests"
    s = sec
    cal, leak = (("6.3", "6.4") if rh else ("6.2", "6.3"))
    ov = lambda c: f"{s}.7.{c}"
    rows = []
    a = rows.append
    a((f"{s}.1", "Setpoints, loops, control modes and alarms follow the Generic Thermal Zones section (the text cites 5.2.2.3; thermal zones are 5.3).",
       P, f"{L}: loops page (5.3.4), zone_state page (5.3.5)",
       "Loops and Zone State are implemented here. Setpoints 5.3.2, local override 5.3.3, zone temperature alarms 5.3.6 belong to the zones area."))
    a((f"{s}.2", "Zone minimum outdoor airflow is calculated per the Generic Ventilation Zones section (5.2).", X,
       f"IN `zone.vmin`, `zone.vmin_star` read by {L} endpoints page",
       "Vmin / Vmin* are produced by the zones area (5.2). With `vmin_ext` = 0 the scheduled Vmin is used for both (valid only when no 5.2 reset applies)."))
    a((f"{s}.3", "Vmin, Vcool-max and Vheat-max" + (", Vheat-min, MaxT" if rh else "") + " come from the design information.", F,
       f"{L}: PAR vc_max, vh_max, vmin, vmin_ext" + (", vh_min, maxT" if rh else ", vh_sched"),
       "Designer values: defaults in the generated files are PLACEHOLDERS (300/150/60 L/s etc.), not project values."))
    a((f"{s}.4 Table {s}.4 row Cooling maximum", "Cooling maximum endpoint: Vcool-max in Occupied, Cooldown, Setup; 0 in Warmup, Setback, Unoccupied.", F,
       f"{L} endpoints: ep_cmax", "All six modes tested against the table (tests/test_vav.py)."))
    if rh:
        a((f"{s}.4 Table {s}.4 row Cooling minimum", "Cooling minimum endpoint: Vmin* in Occupied, 0 in every other mode.", F, f"{L} endpoints: cooling loop mapped from ep_min",
           "Table rows 'Cooling minimum' and 'Minimum' are identical in every column; one endpoint (ep_min) serves both."))
    a((f"{s}.4 Table {s}.4 row Minimum", "Minimum endpoint: Vmin* in Occupied, 0 in every other mode.", F, f"{L} endpoints: ep_min",
       "Vmin* comes from the zones area (5.2.1.3.e/f) when `vmin_ext` = 1."))
    if rh:
        a((f"{s}.4 Table {s}.4 row Heating minimum", "Heating minimum: Max(Vheat-min,Vmin*) Occupied; Vheat-min Cooldown; 0 Setup; Vheat-max Warmup and Setback; 0 Unoccupied.", F,
           f"{L} endpoints: ep_hmin", "The table prints 'min*' in the Occupied cells; read as Vmin*."))
        a((f"{s}.4 Table {s}.4 row Heating maximum", "Heating maximum: Max(Vheat-max,Vmin*) Occupied; Vheat-max Cooldown; 0 Setup; Vcool-max Warmup and Setback; 0 Unoccupied.", F,
           f"{L} endpoints: ep_hmax", "Same Vmin* reading."))
    else:
        a((f"{s}.4 Table {s}.4 row Heating maximum", "Heating maximum: Vheat-max Occupied; 0 Cooldown, Setup, Unoccupied; Vcool-max Warmup and Setback.", F,
           f"{L} endpoints: ep_hmax", "If Vheat-max is not scheduled it equals Vcool-max (3.1.2.1.b): switch `vh_sched`."))
    a((f"{s}.5", "Control logic follows the schematic figure (airflow setpoint versus heating loop, deadband and cooling loop)", F,
       f"{L} airflow page: vspt", "Shape reproduced and compared with an independent reference over 120 random scenarios."))
    cmin = "cooling minimum" if rh else "minimum"
    a((f"{s}.5.1", f"Zone State cooling: cooling loop output maps to the active airflow setpoint from the {cmin} endpoint to the cooling maximum endpoint.", F,
       f"{L} airflow: lc2 on loop_c", ""))
    a((f"{s}.5.1.a", "If AHU supply air temperature exceeds room temperature, the active setpoint is capped at the minimum endpoint.", F,
       f"{L} airflow: SAT > Tz test (`ahu.sat`)", "Strict '>' (exact equality is not 'greater'). Uses measured AHU SAT, not DAT."))
    a((f"{s}.5.2", "Zone State deadband: active airflow setpoint is the minimum endpoint.", F, f"{L} airflow", ""))
    if rh:
        a((f"{s}.5.3", "Zone State heating: the heating loop maintains space temperature by the sequence in a-c below.", F, f"{L} airflow + reheat pages", "See 5.6.5.3.a-c."))
        a((f"{s}.5.3.a", "Heating loop 0-50 % resets the DAT setpoint from the current AHU SAT setpoint up to MaxT above the space (heating) setpoint; airflow = heating minimum.", F,
           f"{L} reheat: dat_sp; airflow: heating minimum below 50 %", "AHU SAT setpoint read from `ahu.sat_sp`; space setpoint read as the active heating setpoint Thtg. Example 21 C + 11 K = 32 C tested. If the AHU SAT setpoint is above Thtg + MaxT (e.g. AHU in warm-up) it is capped at Thtg + MaxT so the setpoint never exceeds the maximum (tested)."))
        a((f"{s}.5.3.b", "Heating loop 51-100 %, if DAT exceeds room temperature + 3 K, resets airflow setpoint from heating minimum to heating maximum.", F,
           f"{L} airflow: lc2 on loop 50..100, DAT test", "AMBIGUITY: '51 to 100 %' implemented as the continuous map 50..100 %; below the DAT test the setpoint stays at heating minimum (Figure 5.6.5)."))
        a((f"{s}.5.3.c", "Heating coil is modulated to hold the discharge temperature at setpoint (not directly from the zone loop).", F,
           f"{L} reheat: coil PI on DAT vs dat_sp -> valve", "Gains are tuning values (no standard values)."))
        a((f"{s}.5.3.c.1", "When the airflow setpoint is pulse-width modulated (5.2.2) the coil and its PID are disabled with output 0 in closed periods.", F,
           f"{L} reheat: valve_en AND NOT `zone.tav_closed`; rate limiter reset", "Coil enable also requires `ahu.sf_run` (5.1.2). Conditional on the zones-area TAV program supplying `zone.tav_closed`."))
        a((f"{s}.5.4", "In Occupied Mode the coil modulates to keep DAT no lower than 10 C (50 F).", F, f"{L} reheat: dat_min, dat_sp", "Also gives 5.6.5.1/.2 'coil disabled unless DAT below the minimum setpoint'."))
        a((f"{s}.5.5", "The VAV damper is modulated by a control loop to hold measured airflow at the active setpoint.", F, f"{L} damper page",
           "Extra rule: setpoint 0 closes the damper immediately; loop output is rate-limited (5.1.9). Loop enabled only while Vspt > 0, not in a TAV closed period and the AHU supply fan is proven ON (`ahu.sf_run`, 5.1.2): disabled output 0, no windup (tested)."))
        a((f"{s}.5.1 (second sentence)", "In cooling the heating coil is disabled unless DAT is below the minimum setpoint (5.6.5.4).", F, f"{L} reheat: valve_en", ""))
        a((f"{s}.5.2 (second sentence)", "In deadband the heating coil is disabled unless DAT is below the minimum setpoint (5.6.5.4).", F, f"{L} reheat: valve_en", ""))
    else:
        a((f"{s}.5.3", "Zone State heating: the heating loop maps to the active airflow setpoint from the minimum endpoint to the heating maximum endpoint.", F, f"{L} airflow: lc2 on loop_h", ""))
        a((f"{s}.5.3.a", "If AHU SAT is less than room temperature + 3 K, the active setpoint is capped at the minimum endpoint.", F,
           f"{L} airflow: SAT < Tz + sat_dt test", "Strict '<'; margin is parameter `sat_dt` (default 3 K)."))
        a((f"{s}.5.4", "The VAV damper is modulated by a control loop to hold measured airflow at the active setpoint.", F, f"{L} damper page",
           "Extra rule: setpoint 0 closes the damper immediately; loop output is rate-limited (5.1.9); a software PI on % of Vcool-max."))
    # alarms
    a((f"{s}.6.1.a", "Level 4 alarm if airflow is below 70 % of setpoint for 10 min while setpoint > 0.", F, f"{A}: alm_lowflow4", "Entry delay, exit hysteresis 5 s, post-exit suppression 7 d (5.1.12 defaults) included."))
    a((f"{s}.6.1.b", "Level 3 alarm if airflow is below 50 % of setpoint for 10 min while setpoint > 0.", F, f"{A}: alm_lowflow3", "Post-exit suppression 24 h."))
    a((f"{s}.6.1.c", "Low-airflow alarms are suppressed for a zone whose static-pressure-reset Importance-Multiplier is 0.", F, f"{A}: PAR mult_p", "The multiplier lives in this program set (also in ahu_a); keep both equal."))
    if rh:
        a((f"{s}.6.2.a", "Level 4 alarm if HW plant is proven ON and DAT is 8.3 K (15 F) below setpoint for 10 min.", F, f"{A}: alm_lowdat4", "Uses `hw.plant_on`; evaluated only while the coil control is enabled (setpoint exists)."))
        a((f"{s}.6.2.b", "Level 3 alarm if HW plant is proven ON and DAT is 17 K (30 F) below setpoint for 10 min.", F, f"{A}: alm_lowdat3", "Strict '>' on the shortfall."))
        a((f"{s}.6.2.c", "Low-DAT alarms are suppressed for a zone whose hot-water-reset Importance-Multiplier is 0.", F, f"{A}: PAR mult_hw", ""))
    a((f"{s}.{cal}", "If the fan serving the zone is OFF and airflow exceeds the larger of 10 % of Vcool-max or 50 cfm for 30 min: Level 3 alarm.", F, f"{A}: alm_flowcal",
       "'Fan serving the zone' = AHU supply fan proven (`ahu.sf_run`). 50 cfm = 23.6 L/s."))
    a((f"{s}.{leak}", "If damper position is 0 % and airflow exceeds the same threshold for 10 min with the fan proven ON: Level 4 alarm.", F, f"{A}: alm_leakdmp",
       "Damper position = command (analog actuator, 5.1.18.2.a)."))
    if rh:
        a((f"{s}.6.5", "If valve position is 0 % for 15 min, DAT exceeds AHU SAT by 3 K and the fan is proven ON: Level 4 alarm.", F, f"{A}: alm_leakvlv",
           "AMBIGUITY: the 15 min is applied to the three conditions together."))
    # overrides
    a((f"{s}.7", "Provide software switches that interlock to a system-level point (zone group, 5.4.5).", P, f"{L} overrides page",
       "Zone-level switches copy the zone-group switch (`zg.*`, from the zones/AHU area) when it changes, then may be set locally. Group-level points are not created here. Operator writes must be P8."))
    a((ov("a"), "Override: force zone airflow setpoint to zero.", F, f"{L}: ovr_flow = 1", ""))
    a((ov("b"), "Override: force zone airflow setpoint to Vcool-max.", F, f"{L}: ovr_flow = 2", ""))
    a((ov("c"), "Override: force zone airflow setpoint to Vmin.", F, f"{L}: ovr_flow = 3", "Uses Vmin (scheduled or `zone.vmin`), not Vmin*."))
    if rh:
        a((ov("d"), "Override: force zone airflow setpoint to Vheat-max.", F, f"{L}: ovr_flow = 4", ""))
        a((ov("e"), "Override: force damper fully closed / open.", F, f"{L}: ovr_damper = 1 / 2", ""))
        a((ov("f"), "Override: force heating OFF/closed.", F, f"{L}: ovr_htg_off", ""))
        a((ov("g"), "Override: reset request-hours accumulator (one point per reset type).", F, f"{R}: PAR rh_reset_sat / rh_reset_p / rh_reset_hw; IN zg.rh_reset_*", "Edge-triggered (momentary)."))
    else:
        a((ov("d"), "Override: force damper fully closed / open.", F, f"{L}: ovr_damper = 1 / 2", ""))
        a((ov("e"), "Override: reset request-hours accumulator (one point per reset type).", F, f"{R}: PAR rh_reset_sat / rh_reset_p; IN zg.rh_reset_*", "Edge-triggered (momentary)."))
    # requests
    a((f"{s}.8.1.a", "Zone temperature exceeds cooling setpoint by 3 K (5 F) for 2 min, after setpoint-change suppression: 3 requests.", F, f"{R} sat_requests: r_sat_raw", "Strict '>'; 2 min = DOM 120 s."))
    a((f"{s}.8.1.b", "Else exceeds by 2 K (3 F) for 2 min, after suppression: 2 requests.", F, f"{R} sat_requests", ""))
    a((f"{s}.8.1.c", "Else cooling loop above 95 %: 1 request until loop below 85 %.", F, f"{R} sat_requests: hysteresis comparator", "No time delay, not subject to suppression."))
    a((f"{s}.8.1.d", "Else cooling loop below 95 %: 0 requests.", F, f"{R} sat_requests", "Between 85 and 95 % after the 1-request state is entered the request stays 1 (c)."))
    a((f"{s}.8.2.a", "Airflow below 50 % of setpoint (setpoint > 0) and damper above 95 % for 1 min: 3 requests.", F, f"{R} pressure_requests: r_p_raw", ""))
    a((f"{s}.8.2.b", "Else airflow below 70 % of setpoint (setpoint > 0) and damper above 95 % for 1 min: 2 requests.", F, f"{R} pressure_requests", ""))
    a((f"{s}.8.2.c", "Else damper above 95 %: 1 request until damper below 85 %.", F, f"{R} pressure_requests", "No delay (the 1 min applies to a and b only)."))
    a((f"{s}.8.2.d", "Else damper below 95 %: 0 requests.", F, f"{R} pressure_requests", ""))
    if rh:
        a((f"{s}.8.3.a", "DAT 17 K (30 F) below setpoint for 5 min: 3 hot-water reset requests.", F, f"{R} hw_requests: r_hw_raw", "Evaluated while coil control is enabled."))
        a((f"{s}.8.3.b", "Else DAT 8 K (15 F) below setpoint for 5 min: 2 requests.", F, f"{R} hw_requests", "The standard prints 8 C (15 F); 15 F is 8.33 K, the printed SI value 8 is used."))
        a((f"{s}.8.3.c", "Else HW valve above 95 %: 1 request until valve below 85 %.", F, f"{R} hw_requests", ""))
        a((f"{s}.8.3.d", "Else HW valve below 95 %: 0 requests.", F, f"{R} hw_requests", ""))
        a((f"{s}.8.4.a", "HW valve above 95 %: 1 heating hot-water plant request until valve below 10 %.", F, f"{R} hw_requests: r_hwp", "Interpretation: plant request is an on/off call, sent unmultiplied (5.1.14.2.a speaks of reset requests)."))
        a((f"{s}.8.4.b", "Else valve below 95 %: 0 plant requests.", F, f"{R} hw_requests: r_hwp", ""))
    return rows


def rows_all():
    rows = []
    a = rows.append
    # --- 3 design values --------------------------------------------------------------------------
    a(("3.1.2.1.a", "Cooling-only box: schedule zone maximum cooling airflow Vcool-max.", F, "g36_vav_co_loops: PAR vc_max", "Placeholder default 300 L/s."))
    a(("3.1.2.1.b", "Cooling-only box: Vheat-max (no more than Vcool-max); if not scheduled, Vheat-max = Vcool-max.", F, "g36_vav_co_loops: PAR vh_max, vh_sched", "`vh_sched` = 0 means unscheduled."))
    a(("3.1.2.1.c", "Vmin is optional; if unscheduled or 'AUTO' it is calculated automatically and dynamically.", P, "g36_vav_co_loops: PAR vmin, vmin_ext; IN zone.vmin / zone.vmin_star",
       "Scheduled value supported here; AUTO calculation (5.2.1.3.d) is the zones area's `g36_zone_vent`. Wire `vmin_ext` = 1 for AUTO."))
    a(("3.1.2.2.a", "Reheat box: Vcool-max.", F, "g36_vav_rh_loops: PAR vc_max", ""))
    a(("3.1.2.2.b", "Reheat box: Vmin optional, AUTO allowed.", P, "g36_vav_rh_loops: PAR vmin, vmin_ext", "As 3.1.2.1.c."))
    a(("3.1.2.2.c", "Reheat box: Vheat-max sized for the design heating load at DAT = heating setpoint + MaxT.", F, "g36_vav_rh_loops: PAR vh_max", "Designer value; sizing itself is outside the controller."))
    a(("3.1.2.2.d", "Reheat box: maximum DAT above heating setpoint MaxT (<= 11 K per 90.1 for ceiling supply).", F, "g36_vav_rh_loops: PAR maxT", "Placeholder 11 K (the maximum), the standard gives no default; <8 K improves Ez."))
    a(("3.1.2.2.e", "Reheat box: heating minimum airflow Vheat-min; zero for coils without a minimum-flow need (HW coils).", F, "g36_vav_rh_loops: PAR vh_min", "Default 0."))
    # --- 4 hardwired points -----------------------------------------------------------------------
    a(("4.1 R damper", "Cooling-only: VAV box damper position, AO modulating actuator OR two DOs floating.", P, "g36_vav_co_loops: OUT damper (zone.damper)",
       "AO (modulating) supported by mapping the AV to an AO. Floating (two DO) variant: FMC block not wired in this library (NOT-IN-PT for that option)."))
    a(("4.1 R airflow", "Cooling-only: discharge airflow AI from a DP transducer on the flow sensor.", F, "g36_vav_co_loops: IN vact", "Re-point to the AI (velocity-pressure conversion is project-specific)."))
    a(("4.1 R zone temp", "Cooling-only: zone temperature AI (room sensor).", X, "IN zone.Tz", "Hardwired point belongs to the zones area."))
    a(("4.1 A override/occupancy/window/adjust/CO2", "Cooling-only optional points: local override DI, occupancy DI, window DI, setpoint adjustment AI, zone CO2 AI.", X, "zones area", "Consumed by the zones programs, not by the VAV box programs."))
    a(("4.2 R damper", "Reheat: VAV box damper position (AO or two DOs floating).", P, "g36_vav_rh_loops: OUT damper", "As 4.1; floating variant not in the PT."))
    a(("4.2 R heating", "Reheat: heating signal AO (modulating valve), or two DOs floating, or modulating electric coil.", P, "g36_vav_rh_loops: OUT valve",
       "Modulating AO / SCR supported; floating valve variant not in the PT. Staged electric coils are not covered by the standard point list."))
    a(("4.2 R airflow", "Reheat: discharge airflow AI.", F, "g36_vav_rh_loops: IN vact", ""))
    a(("4.2 R DAT", "Reheat: discharge air temperature AI (duct sensor).", F, "g36_vav_rh_loops: IN dat (zone.dat)", "Sensor placement note on p.26 is an installation matter."))
    a(("4.2 R zone temp + A points", "Reheat: zone temperature AI and optional override / occupancy / window / adjustment / CO2 points.", X, "zones area", "As 4.1."))
    # --- referenced 5.1/5.3/5.4 -------------------------------------------------------------------
    a(("5.3.4.1", "Two separate loops, Cooling Loop and Heating Loop, hold space temperature at setpoint.", F, "*_loops loops page", "Both box types; cooling-only box also has the heating loop (needed for 5.5.5.3)."))
    a(("5.3.4.1.a", "Heating loop enabled when Tz is below the heating setpoint; disabled when above it and the output has been zero for 30 s.", F, "*_loops: en_h latch, disable timer", "Own-loop path. The 30 s is PAR en_dly."))
    a(("5.3.4.1.b", "Cooling loop enabled when Tz is above the cooling setpoint; disabled when below it and the output has been zero for 30 s.", F, "*_loops: en_c latch, disable timer", ""))
    a(("5.3.4.2", "Cooling Loop output is a software point 0 % (no cooling) to 100 %.", F, "*_loops: OUT loop_c", ""))
    a(("5.3.4.3", "Heating Loop output is a software point 0 % to 100 %.", F, "*_loops: OUT loop_h", ""))
    a(("5.3.4.4", "Loops are PI (P-only not acceptable), integral small relative to proportional, gains operator-adjustable.", F, "*_loops: PAR kp_c, ki_c, kp_h, ki_h", "Defaults Kp 25 %/K (PID 50..100 mapped to 0..100 gives 2x), Ki 2 %/min/K are tuning values, not from the standard."))
    a(("5.3.4.5", "Other sections define how loop outputs are used.", X, "-", "Cross-reference only."))
    a(("5.3.5.1", "Zone State heating: heating loop nonzero and cooling loop zero.", F, "*_loops zone_state: s_htg", ""))
    a(("5.3.5.2", "Zone State cooling: cooling loop nonzero and heating loop zero.", F, "*_loops zone_state: s_clg", ""))
    a(("5.3.5.3", "Zone State deadband: otherwise (including both loops nonzero while a rate-limited loop is unwinding).", F, "*_loops zone_state: state", "Tested: overlap of a decaying and a rising loop gives deadband."))
    a(("5.1.3", "On (re)enable a loop and its constituents start at a neutral value.", F, "*_loops: Ki gated to 0 when disabled", "Zero Ki parks the PID integral at STUP = 0 (block-library note; damper loop STUP = last TAV position when TAV is active)."))
    a(("5.1.2", "Unless otherwise indicated, control loops are enabled and disabled on the status of the system being controlled to prevent windup.", F, "*_loops: damper loop (d_en) and coil loop (valve_en) include IN ahu.sf_run; cooling/heating loops are gated by Tz vs setpoint (5.3.4.1)",
       "Damper airflow loop and reheat coil loop are disabled (output 0, Ki 0, restrictor reset) while the AHU supply fan is not proven ON, so the integral cannot wind up against zero airflow; they restart from neutral when the fan starts (5.1.3). Tested: tests/test_vav.py test_loops_disabled_while_ahu_fan_off_no_windup. Standalone default sf_run = 1."))
    a(("5.1.4", "A loop in neutral applies the minimum control effect (dampers/valves closed).", F, "*_loops", "Output 0 % when disabled."))
    a(("5.1.8.2", "No derivative term unless field tuning is impossible without it.", F, "*_loops: Kd = 0", ""))
    a(("5.1.9", "Every loop output has a user-adjustable maximum rate of change, default 25 % per minute.", F, "*_loops: PAR rate, Restrictor blocks on cooling, heating, damper and coil loops",
       "RestrictorBlock semantics (units per second, output 0 while Reset FALSE) are UNCONFIRMED on hardware and modelled in the test sim. Set `rate` high to disable."))
    a(("5.1.10", "All setpoints, timers, deadbands and gains are adjustable software points; no embedded scalars.", P, "all programs: PAR points", "Gains, thresholds, timers, deadbands and setpoints are PARs. NOT adjustable (embedded): the PID Imax/Ilim literals 50/50 (integral rate/limit, tuning values tied to the 0..100 output map), the 0.5 enum change tolerance, and structural constants 0, 1, 50, 100, 60 s/min, request counts 3/2/1, enum codes; plus guard limits (+-9999/99999, 0.001 h, 1 L/s) used for min/max and divide-by-zero protection."))
    a(("5.1.11", "All points including hardware points can be overridden; hardware points are equated to software points.", P, "all programs", "All program points are AV/BV (overridable at P8). Mapping of AI/AO to those points is the integrator's step."))
    a(("5.1.12.1", "Four alarm levels.", F, "*_alarms", "Levels 3 and 4 are used by this area; Levels 1 and 2 are not generated (none is required by 5.5/5.6)."))
    a(("5.1.12.2.a", "Maintenance mode suppresses all alarms of the device.", F, "*_alarms, *_requests: IN zone.maint", "Flag comes from the zones area."))
    a(("5.1.12.2.b", "A device in maintenance mode issues a daily Level 3 alarm.", N, "-", "Needs a schedule/time-of-day source; not built."))
    a(("5.1.12.3.a", "Time-based exit hysteresis, default 5 s.", F, "*_alarms: PAR exit_s", ""))
    a(("5.1.12.3.b", "Analog percent-of-limit exit hysteresis, default 0 %.", P, "-", "Default 0 % means no logic is needed; a non-zero option is not offered."))
    a(("5.1.12.4", "Default latching: Level 1-2 latching, Level 3-4 nonlatching.", F, "*_alarms", "Only L3/L4 exist here; both nonlatching."))
    a(("5.1.12.5.c/.d", "Post-exit suppression default 24 h for Level 3 and 7 days for Level 4.", F, "*_alarms: PAR post3_s, post4_s", "DOB with 604800 s: maximum accepted delay is UNCONFIRMED."))
    a(("5.1.14.2.a.1", "Importance-Multiplier (default 1) for each reset request type of the zone.", F, "*_requests: PAR mult_sat, mult_p" + (", mult_hw" if True else ""), "Reheat box has mult_hw as well."))
    a(("5.1.14.2.a.2", "Request-Hours accumulator: every x min (default 5) add x/60 times current requests, while SystemOK is TRUE.", F, "*_requests request_hours: rh_*", "Accumulates raw requests (before the multiplier). Retention of AV values over power loss is UNCONFIRMED."))
    a(("5.1.14.2.a.3", "System Run-Hours Total: hours in any mode other than Unoccupied.", F, "*_requests: run_*", "Quantised to x min."))
    a(("5.1.14.2.a.4", "Cumulative % Request-Hours = Request-Hours / run-hours x 100.", F, "*_requests: cum_*", ""))
    a(("5.1.14.2.a.5.i", "Accumulators reset automatically when run-hours exceed 400 h.", F, "*_requests: PAR rh_reset_h", ""))
    a(("5.1.14.2.a.5.ii", "Manual global operator command resets Request-Hours of all zones.", F, "*_requests: IN zg.rh_reset_*", "The global switch itself is outside this area (zones/AHU)."))
    a(("5.1.14.2.a.6", "Level 4 alarm when multiplier > 0, Cumulative % > 70 % and run-hours > 40.", F, "*_requests: alm_rh_sat / alm_rh_p / alm_rh_hw", "No entry delay (none is given)."))
    a(("5.1.14.2.c", "Requests from zone logic are multiplied by the Importance-Multiplier before being sent upstream.", F, "*_requests: r_sat, r_p, r_hw (after), *_raw (before)",
       "Interpretation: 5.1.14.2.c literally covers requests to the plant too, but the plant request (5.6.8.4, r_hwp) is a 0/1 on-off call, not a reset request, so it is sent unmultiplied (the multiplier would only matter if it were 0). Hot-water reset requests ARE multiplied (tested). ahu_a also applies per-zone multipliers: wire it to the *_raw outputs (or wire r_* and set its multipliers to 1); do not apply both."))
    a(("5.1.18.1/.2.a", "Damper and valve position are known; for analog actuators position equals the signal.", F, "*_loops: damper, valve", "Floating actuators (5.1.18.2.b) not supported (see 4.1/4.2)."))
    a(("5.1.19.2", "Each system (here: the VAV box) has a SystemOK flag.", F, "*_alarms: systemok", ""))
    a(("5.1.19.3", "SystemOK is TRUE when the system is proven ON, achieving setpoints for 5 min and ready to serve its load.", P, "*_alarms systemok",
       "Implemented as: AHU fan proven and no Level 3 alarm for 5 min. A temperature/pressure 'achieving setpoint' test is not defined for a box."))
    a(("5.1.19.4.a", "Level 1-3 alarms inhibit SystemOK; Level 4 does not.", F, "*_alarms systemok", "Tested."))
    a(("5.1.19.4.b", "Operator can choose which component alarms inhibit SystemOK.", N, "-", "Fixed: all Level 3 alarms of this box inhibit."))
    a(("5.1.19.5.b", "If a heating-water system is not OK, only low-temperature load alarms are suppressed.", F, "g36_vav_rh_alarms: IN hw.system_ok", "Low-DAT alarms only."))
    a(("5.1.19.5.c", "If an air-side system is not OK, all alarms of its loads are suppressed.", F, "*_alarms: IN ahu.system_ok", ""))
    a(("5.1.19.6 last bullet", "A VAV box in alarm suppresses all alarms (e.g. zone temperature) of its own zone only.", P, "*_alarms: OUT in_alarm", "Output provided; the zones area must OR it into its suppression (its program has no such input yet)."))
    a(("5.1.20.1.b", "Cooling-request suppression after any setpoint change: 9 min per K (5 per F) of difference between zone temperature at the change and the new setpoint, max 30 min.", F, "*_requests suppression page: sup_sp",
       "Change threshold 0.01 K (PAR sp_eps). The zones area also produces `zone.sup_req_clg`; select with PAR ext_sup. Power-up counts as a change."))
    a(("5.1.20.1.c", "Heating-request suppression after a setpoint change.", X, "-", "Neither 5.5.8 nor 5.6.8 has a temperature-based heating request."))
    a(("5.4.5", "Zone-level override switches follow the zone-group switch when it changes, then may be changed locally.", F, "*_loops overrides page", "For the switches listed in 5.5.7 / 5.6.7."))
    a(("5.2.2.1.f (consumer side)", "After a TAV closed period the damper is commanded to the last open-period position before the loop is re-enabled; coil disabled.", F, "*_loops damper page: STUP = zone.tav_last_pos, no rate limit in TAV",
       "Producer (`g36_zone_tav`) is the zones area. This is the consumer half named in interfaces/zones.md."))
    rows += rows_box("5.5", "co")
    rows += rows_box("5.6", "rh")
    return rows


def write_matrix(path):
    rows = rows_all()
    cnt = Counter(r[2] for r in rows)
    out = []
    out.append("# Conformance matrix: VAV terminal units (area `vav`)\n")
    out.append("Standard: ASHRAE Guideline 36-2021, sections 5.5 (cooling only, printed p.70-73), 5.6 (reheat, p.73-77), Section 3.1.2 design values, Section 4 hardwired point lists (p.26) and the 5.1/5.3/5.4 clauses they reference.\n")
    out.append("Programs: `g36_vav_co_loops`, `g36_vav_co_alarms`, `g36_vav_co_requests` (cooling only, 5.5) and `g36_vav_rh_loops`, `g36_vav_rh_alarms`, `g36_vav_rh_requests` (reheat, 5.6); `*` in a cell means both box types. Generator `tools/prog_vav.py`, tests `tests/test_vav.py`, interface `interfaces/vav.md`.\n")
    out.append("**Meaning of FULL:** implemented in the generated block graph with the standard's default values, equations, delays and conditional logic, validated by the plugin generator (0 errors) and passing the offline reference tests (a Python model written from the standard) in `tests/test_vav.py` using `tools/ddcsim.py` (plus a Restrictor model). Nothing has been imported into or run on an Optergy controller; items depending on unconfirmed block behaviour say so in the Note. PARTIAL / NOT-IN-PT / NOT-APPLICABLE rows say exactly what is missing.\n")
    out.append(f"**Counts ({len(rows)} rows):** FULL {cnt[F]}, PARTIAL {cnt[P]}, NOT-IN-PT {cnt[N]}, NOT-APPLICABLE-OUT-OF-SCOPE {cnt[X]}.\n")
    out.append("Numbering: the clause numbers are as printed; the Section 4 point lists carry no clause numbers, so 4.1 = 'VAV Terminal Unit - Cooling Only' and 4.2 = 'VAV Terminal Unit with Reheat'. Table rows are cited as `<clause> Table <n> row <endpoint>`.\n")
    out.append("| Clause | Requirement (paraphrase) | Status | Implemented in | Note |")
    out.append("|---|---|---|---|---|")
    for c, r, st, impl, note in rows:
        out.append(f"| {c} | {r} | {st} | {impl} | {note} |")
    out.append("""
## Ambiguities resolved (most literal reading)

1. 5.6.5.3.b says 'from 51 % to 100 %'; implemented as the continuous map 50..100 % -> heating minimum..maximum, gated by DAT > room + 3 K, otherwise heating minimum.
2. 5.6.5.3.a 'space temperature setpoint' read as the active heating setpoint Thtg; 'current AHU SAT setpoint' read from `ahu.sat_sp`.
3. 'Exceeds / greater than / less than' are strict inequalities, built from Within (inclusive) so no Comparator boundary hold is involved. Hysteresis requests (95/85 %, 95/10 %) use the Comparator with TDB 0 and RDB = difference.
4. Table 5.6.4 prints 'min*' in the Occupied heating cells: read as Vmin*.
5. 5.6.6.5 leaking valve: valve 0 %, DAT > SAT + 3 K and fan ON are evaluated together for 15 min.
6. 5.6.8.3.b prints 8 C (15 F): 15 F is 8.33 K; the printed SI value 8 K is used for requests (the alarm 5.6.6.2.a prints 8.3 C and 8.3 is used there).
7. The DAT-below-setpoint requests/alarms are evaluated only while the coil control is enabled, because outside that the standard defines no DAT setpoint.
8. 5.5.7.c / 5.6.7.c 'force to Vmin' uses Vmin (zone.vmin), not Vmin*.
9. 'The fan serving the zone' (5.5.6.2/.3, 5.6.6.3/.4/.5) is the AHU supply fan (`ahu.sf_run`); a box without its own fan has no other.
10. 5.1.20.1: 'any change in setpoint' uses a 0.01 K detection threshold (PAR) to ignore AI noise; the power-up scan counts as a change (30 min suppression after a restart). Deliberate addition, known limitation (the standard does not say; seeding prev from the setpoint would need first-scan detection).
11. 5.1.2: the standard gives no explicit enable condition for the airflow and coil loops; the status of the 'system being controlled' is read as the AHU supply fan proven ON (`ahu.sf_run`), consistent with ambiguity 9.
12. Known limitations (commissioning notes): Vheat-max > Vcool-max or Vmin* > Vcool-max inverts the airflow mapping (no clamp, designer must respect 3.1.2); in Setup/Unoccupied a heating state would run the coil with a closed damper (heating endpoints 0), the standard is silent; the Restrictor/Comparator/DOB timing is the authors' simulator, unconfirmed on hardware.

## Deliberate additions (not in the standard)

- Setpoint 0 closes the damper immediately (restrictor reset) instead of letting the airflow loop wind down; equal in the steady state.
- Loop and damper gains (Kp, Ki) are tuning placeholders: the standard fixes none.
- `ext_loops`, `ext_sup` switches let the integrator use the zones-area loops / suppression flag instead of the copies in this area.

## Unconfirmed block behaviour this area depends on (GAPS)

- RestrictorBlock: pin semantics (max up/down per second, output 0 while Reset false) from the plugin block library only; first on-controller check needed (used for 5.1.9, 5.6.5.3.c.1, 5.2.2.1.f).
- Delay on Break with 604800 s (7 days) and 86400 s: maximum accepted delay and whether the timer survives a power cycle are unknown (5.1.12.5).
- Request-hours / run-hours accumulators are ordinary AVs: retention over power loss is unconfirmed (5.1.14.2.a).
- Within with equal High/Low limits used as an equality test for enumerations.
- PID STUP behaviour when Ki = 0 (used for neutral start 5.1.3 and the TAV restart position).
- One-scan lags (validator warnings) are intentional: loop-output-nonzero tests, previous-value transfers, post-exit suppression, request-hours accumulators.
- Block counts per program: see the specs; all are far below the PT 500-block page limit but the PT cycle time (about 200 ms) with 6 programs per box has not been measured.
""")
    with open(path, "w") as f:
        f.write("\n".join(out))
    return cnt


# ------------------------------------------------------------------------------------------------
def share_key_map(reg):
    inv = {}
    for k, v in reg.shared.items():
        inv[v["id"]] = k
    return inv


def iface_tables(box):
    reg, progs = prog_vav.build(box)
    inv = share_key_map(reg)
    ext_prefix = ("zone.", "ahu.", "hw.", "zg.", "site.", "chw.")
    produced = {}
    for k, p in progs.items():
        for pt in p.points:
            if pt["role"] == "out":
                produced[pt["id"]] = (k, pt)
    ins = {}
    for k, p in progs.items():
        for pt in p.points:
            if pt["role"] in ("in", "in*"):
                key = inv.get(pt["id"], "")
                if pt["id"] in produced:
                    continue
                ins.setdefault(pt["id"], dict(pt=pt, key=key, users=[]))["users"].append(k)
    return reg, progs, inv, produced, ins


def write_interfaces(path):
    out = []
    out.append("# Interface: VAV terminal unit area (G36-2021 5.5 cooling only, 5.6 reheat)\n")
    out.append("""Programs per box type, executed in this order each scan (producer before consumer): `loops` -> `alarms` -> `requests`.
Cooling-only box: `g36_vav_co_loops`, `g36_vav_co_alarms`, `g36_vav_co_requests` (key prefix `vc.`). Reheat box: `g36_vav_rh_*` (prefix `vr.`).
One set per zone: give every zone its own point base (`prog_vav.build(box, av_base, bv_base)`); the shared keys below are the contract. Instance numbers in
the tables are offline-registry placeholders from `build(box)` (AV/BV 100 upward); map each KEY to one instance when areas are integrated.
Units SI (C, K, L/s, %, s, h). Enumerations: `zone.mode` 1 Occ, 2 WarmUp, 3 CoolDown, 4 Setback, 5 Setup, 6 Unocc; `state` 1 Heating, 2 Deadband, 3 Cooling.

Points this area PRODUCES under zones-area keys (read by `g36_zone_vent` / `g36_zone_tav`, see interfaces/zones.md): `zone.vcool_max` (PAR `vc_max`, Vcool-max in L/s),
`zone.vspt` (OUT `vspt_pre`, active airflow setpoint BEFORE TAV and overrides), `zone.damper` (OUT `damper`, final damper command %).
Scan order across areas: zones `g36_zone_sp`, `g36_zone_loops` (if used), `g36_zone_vent` run before `g36_vav_*_loops`; `g36_zone_tav` runs after it and its outputs
(`zone.tav_active`, `zone.vspt_star`, `zone.tav_closed`, `zone.tav_last_pos`) reach the VAV damper loop one scan later (harmless, 200 ms).

## Choosing one source for shared functions (decisions for the integrator)

| Function | Here | Also in | Rule |
|---|---|---|---|
| Cooling/heating loops, zone state (5.3.4, 5.3.5) | `*_loops` (own PI) | zones area `g36_zone_loops` (`zone.loop_c/h`) | PAR `ext_loops` = 0 uses own loops (default); 1 uses `zone.loop_c`, `zone.loop_h` |
| Cooling-request suppression (5.1.20.1.b) | `*_requests` own timer | zones area `zone.sup_req_clg` | PAR `ext_sup` = 0 own (default); 1 uses the zones flag |
| Importance-Multiplier + request-hours (5.1.14.2.a) | `*_requests` (per box) | ahu_a (per zone slot) | Use one. ahu_a wants requests BEFORE its multiplier: wire `zone.r_pN` / `zone.r_satN` to `vc.r_p_raw` / `vc.r_sat_raw`; or wire the multiplied `r_*` and set ahu_a multipliers to 1 |
| Vmin, Vmin* | read from zones `g36_zone_vent` (`zone.vmin`, `zone.vmin_star`) when PAR `vmin_ext` = 1 | | `vmin_ext` = 0 uses the scheduled Vmin for both |
| TAV (PWM) | consumes `zone.tav_active`, `zone.vspt_star`, `zone.tav_closed`, `zone.tav_last_pos`; publishes `zone.vspt`, `zone.damper` | zones `g36_zone_tav` | per interfaces/zones.md |
""")
    for box, title in (("co", "Cooling-only box (5.5)"), ("rh", "Reheat box (5.6)")):
        reg, progs, inv, produced, ins = iface_tables(box)
        out.append(f"\n## {title}\n")
        out.append("### IN (shared, supplied by other areas or field wiring)\n")
        out.append("| Key | Point | Name | Units | Default | Used by | Expected producer |")
        out.append("|---|---|---|---|---|---|---|")
        prod_hint = {"zone.": "zones area", "ahu.": "AHU area (ahu_a)", "hw.": "HW plant area", "zg.": "zones area (zone-group switches 5.4.5)", "site.": "site", "chw.": "CHW plant"}
        for pid, d in sorted(ins.items(), key=lambda kv: (kv[1]["key"] == "", kv[1]["key"] or kv[1]["pt"]["key"])):
            pt, key = d["pt"], d["key"]
            hint = next((v for k, v in prod_hint.items() if key.startswith(k)), "field AI/DI" if not key else "this area")
            if key in ("vc.vact", "vr.vact", "zone.dat"):
                hint = "field AI (4.1/4.2 hardwired)" if key != "zone.dat" else "field AI (reheat DAT; cooling-only: not used)"
            out.append(f"| `{key or pt['key']}` | {pid} | {pt['name']} | {pt['unit']} | {pt['default']} | {', '.join(sorted(set(d['users'])))} | {hint} |")
        out.append("\n### OUT (produced here; other areas read these)\n")
        out.append("| Key | Point | Name | Units | Producer | Consumer / note |")
        out.append("|---|---|---|---|---|---|")
        notes = {
            "r_sat": "AHU SAT reset T&R (ahu_a `ahu.R_sat`): requests after multiplier", "r_sat_raw": "ahu_a zone request slot (before its own multiplier)",
            "r_p": "AHU static pressure T&R: requests after multiplier", "r_p_raw": "ahu_a zone request slot (before its own multiplier)",
            "r_hw": "HW plant T&R (supply temperature / pump DP reset): hot-water reset requests after multiplier", "r_hw_raw": "HW plant, before multiplier",
            "r_hwp": "Heating hot-water plant requests (5.6.8.4), 1 or 0: plant start/stop logic",
            "in_alarm": "zones area: suppress that zone's alarms (5.1.19.6 last bullet)", "systemok": "request-hours accumulation; downstream suppression",
            "vspt_pre": "zones `g36_zone_tav` (`zone.vspt`)", "damper": "zones `g36_zone_tav` (`zone.damper`); AO command", "vspt": "requests, alarms; damper loop",
            "valve": "AO / SCR command", "dat_sp": "requests, alarms", "state": "trend / zones area", "loop_c": "trend", "loop_h": "trend",
        }
        for k, p in progs.items():
            for pt in p.points:
                if pt["role"] == "out" and not pt["key"].startswith("ovr_") and not pt["key"].startswith(("rh_", "run_", "cum_")):
                    key = inv.get(pt["id"], "")
                    out.append(f"| `{key}` | {pt['id']} | {pt['name']} | {pt['unit']} | {p.name} | {notes.get(pt['key'], '')} |")
        out.append("\n### Operator / commissioning points written or read here (zone-level)\n")
        out.append("| Point | Name | Program | Note |")
        out.append("|---|---|---|---|")
        for k, p in progs.items():
            for pt in p.points:
                if pt["role"] == "out" and (pt["key"].startswith("ovr_") or pt["key"].startswith(("rh_", "run_", "cum_"))):
                    out.append(f"| {pt['id']} | {pt['name']} | {p.name} | {'zone-level override switch (copied from `zg.*` when that changes; write at P8)' if pt['key'].startswith('ovr_') else 'accumulator output (AV, keep)'} |")
        out.append("\n### PAR (design values and standard defaults)\n")
        out.append("| Point | Name (default in name) | Program | Note |")
        out.append("|---|---|---|---|")
        seen = set()
        for k, p in progs.items():
            for pt in p.points:
                if pt["role"] == "par" and pt["id"] not in seen:
                    seen.add(pt["id"])
                    out.append(f"| {pt['id']} | {pt['name']} | {p.name} | {pt['note']} |")
        out.append("")
    out.append("""
## Hardwired point mapping (Section 4)

| Section 4 point | Type | Point here | Status |
|---|---|---|---|
| VAV box damper position | AO (or two DOs floating) | `zone.damper` (OUT `damper`): Transfer/re-point to the AO | modulating implemented; floating not in PT |
| Discharge airflow | AI | IN `vact` (`vc.vact` / `vr.vact`) | implemented (re-point to AI) |
| Heating signal (reheat) | AO (or two DOs, or modulating electric coil) | OUT `valve` | modulating implemented; floating not in PT |
| Discharge air temperature (reheat) | AI | IN `zone.dat` | implemented |
| Zone temperature, override, occupancy, window, setpoint adjustment, CO2 | AI / DI | zones area | not handled here |

## Request and plant outputs in one place (what the AHU / plant areas should read)

| Request | Cooling-only | Reheat | Counts | Consumer |
|---|---|---|---|---|
| Cooling SAT reset | `vc.r_sat` (`_raw` before multiplier) | `vr.r_sat` | 3 / 2 / 1 / 0 (5.5.8.1, 5.6.8.1) | AHU SAT T&R |
| Static pressure reset | `vc.r_p` | `vr.r_p` | 3 / 2 / 1 / 0 (5.5.8.2, 5.6.8.2) | AHU static pressure T&R |
| Hot-water reset | - | `vr.r_hw` | 3 / 2 / 1 / 0 (5.6.8.3) | HW plant T&R |
| Heating hot-water plant | - | `vr.r_hwp` | 1 / 0 (5.6.8.4) | HW plant enable |
Suppression, delays and thresholds: see conformance/vav_matrix.md rows 5.5.8 / 5.6.8 and 5.1.20.1.b.
""")
    with open(path, "w") as f:
        f.write("\n".join(out))


# ------------------------------------------------------------------------------------------------
SPEC_TEXT = {
    "loops": ("loops, zone state, Table {s}.4 endpoints, airflow setpoint{reh}, damper loop, commissioning overrides",
              ["5.3.4.1-.4 cooling and heating loops (enable/disable, 0-100 %, PI), 5.1.3 neutral start, 5.1.9 rate limit",
               "5.3.5 zone state", "Table {s}.4 endpoints by Zone Group mode", "{s}.5.1-{s}.5.{d} airflow setpoint by Zone State, supply-air caps",
               "@RH 5.6.5.3.a DAT setpoint reset, 5.6.5.3.c coil PI, 5.6.5.4 minimum DAT, 5.6.5.3.c.1 TAV",
              "{s}.7 commissioning overrides with zone-group copy (5.4.5)", "TAV consumer hooks (5.2.2.1.f)"]),
    "alarms": ("alarms {s}.6 and box SystemOK", ["{s}.6 alarms, 5.1.12 defaults, 5.1.19.5 suppression, 5.1.19.4 SystemOK"]),
    "requests": ("system requests {s}.8, setpoint-change suppression, importance multipliers and request-hours",
                 ["{s}.8 requests", "5.1.20.1.b suppression", "5.1.14.2.a/.c multiplier, request-hours, run-hours, Level 4 alarm"]),
}

LIVE = {
    "loops": [
        ("1", "mode = 1, Tz = Tclg + 1, Ki = 0, rate = 100000", "loop_c = 50 %, state = 3 (cooling), vspt = Vmin* + 0.5 x (Vcool-max - Vmin*) if SAT < Tz"),
        ("2", "mode = 2 (Warmup), Tz = Thtg - 2, SAT = 40", "loop_h = 100 %, vspt = Vcool-max (Table: heating maximum)"),
        ("3", "mode = 6 (Unoccupied)", "ep_* = 0, vspt = 0, damper = 0"),
        ("4", "ahu.sat > Tz in cooling", "vspt no higher than ep_min (5.5.5.1.a / 5.6.5.1.a)"),
        ("5", "g_ovr_flow = 2 then ovr_flow = 1 locally", "vspt = Vcool-max, then 0 (zone-level switch changed independently, 5.4.5)"),
        ("6", "Restore rate = 25, Tz step", "loop moves at most 25 %/min (5.1.9)"),
    ],
    "alarms": [
        ("1", "vspt 100, vact 65 for 10 min", "alm_lowflow4 = 1, alm_lowflow3 = 0"),
        ("2", "vact 45 for 10 min", "alm_lowflow3 = 1"),
        ("3", "ahu.system_ok = 0 or mult_p = 0", "low-airflow alarms suppressed"),
        ("4", "fan off, vact above max(10 % Vcool-max, 23.6 L/s) for 30 min", "alm_flowcal = 1"),
        ("5", "damper 0 %, vact above threshold, fan on, 10 min", "alm_leakdmp = 1"),
    ],
    "requests": [
        ("1", "Tz = Tclg + 3.5 for 2 min (after 30 min with no setpoint change)", "r_sat_raw = 3"),
        ("2", "Tclg 24 -> 26 with Tz = 25", "sup_sp = 1 for 9 min, requests (a)/(b) held"),
        ("3", "vspt 100, vact 40, damper 100 for 1 min", "r_p_raw = 3; vact 60 -> 2; vact 80 -> 1 at once"),
        ("4", "loop_c 96 then 90 then 84", "r_sat_raw 1, 1, 0"),
        ("5", "mult_p = 2", "r_p = 2 x r_p_raw"),
    ],
}


def write_specs(specdir):
    os.makedirs(specdir, exist_ok=True)
    for box in ("co", "rh"):
        reg, progs = prog_vav.build(box)
        rh = box == "rh"
        s = "5.6" if rh else "5.5"
        for k, p in progs.items():
            nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
            errs, warns = p.validate()
            title, reqs = SPEC_TEXT[k]
            out = []
            out.append(f"# {p.name}  ({'VAV terminal unit with reheat' if rh else 'VAV terminal unit, cooling only'}: {title.format(s=s, reh=', DAT setpoint, coil' if rh else '')})\n")
            out.append("Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device or any Proton/P864")
            out.append(f"Source SOO: ASHRAE Guideline 36-2021 section {s} (printed p.{'73-77' if rh else '70-73'}), 5.1/5.3/5.4 as cited per block   Prepared: 2026-10-25   Status: DRAFT - offline only; not imported, not published")
            out.append(f"Generated by `tools/prog_vav.py` (`build('{box}')`); {nb} logic blocks; validator errors {len(errs)}, warnings {len(warns)} (all warnings are intentional one-scan lags: loop-output-nonzero tests, previous-value transfers, post-exit suppression, request-hours accumulators).")
            out.append("Interface and shared-point contract: `interfaces/vav.md`. Clause-by-clause status: `conformance/vav_matrix.md`. Tests: `tests/test_vav.py`.\n")
            out.append("## 0. Requirements implemented (clause numbers)\n")
            for r in reqs:
                if r.startswith("@RH"):
                    if not rh:
                        continue
                    r = r[4:]
                out.append(f"- {r.format(s=s, d='5' if rh else '4')}")
            out.append("\nEvery block row below carries its clause number in the Notes column. Standard defaults are the AV/BV initial values (Default Value in the point name); designer values (Vcool-max, Vheat-max, Vmin, Vheat-min, MaxT) are PLACEHOLDERS to be replaced from the box schedule (3.1.2).\n")
            out.append("## 1. Point schedule\n")
            out.append("AV/BV instances are the offline library band; create every AV/BV before Publish; set each parameter's initial value to its default; re-point `IN` points to the real AI/BI or to the sibling programs / other areas by key (see the interface). `(shared)` points carry the same instance in the sibling programs.\n")
            out.append(p.point_table())
            out.append("\n## 2. Pages\n")
            out.append("| Page | Seq band | Blocks |\n|---|---|---|")
            for pg in p.pages:
                seqs = [b["seq"] for pgn, b in p.blocks if pgn == pg and b["type"] not in ("Input", "Output")]
                if seqs:
                    out.append(f"| {pg} | {min(seqs)}-{max(seqs)} | {len(seqs)} |")
            out.append("\n## 3. Block table\n")
            out.append(p.block_table())
            out.append("\n## 4. Expected Live-Mode results (test script; the same cases run offline in tests/test_vav.py)\n")
            out.append("| Step | Force / condition | Expect |\n|---|---|---|")
            for stp, f, e in LIVE[k]:
                out.append(f"| {stp} | {f} | {e} |")
            out.append("\n## 5. Open items / UNCONFIRMED behaviour to check before publish\n")
            out.append("- RestrictorBlock semantics (5.1.9 rate limit, coil/damper output 0 while disabled): confirm max-up/down units and Reset behaviour on the controller.")
            out.append("- Comparator boundary behaviour is not relied on for strict inequalities (Within is used); hysteresis comparators (95/85, 95/10) rely on strict thresholds.")
            out.append("- Delay on Break with 86400 s / 604800 s (alarm post-exit suppression): maximum value and retention over power loss.")
            out.append("- PID STUP with Ki = 0 (neutral start, TAV restart position).")
            out.append("- Block count and PT cycle time with all three programs of one box per zone: measure on the target.")
            out.append("- Designer values and tuning gains are placeholders; no project values were supplied.")
            with open(os.path.join(specdir, f"vav_{box}_{k}.md"), "w") as f:
                f.write("\n".join(out))


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "conformance"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "interfaces"), exist_ok=True)
    cnt = write_matrix(os.path.join(ROOT, "conformance", "vav_matrix.md"))
    write_interfaces(os.path.join(ROOT, "interfaces", "vav.md"))
    write_specs(os.path.join(ROOT, "specs"))
    print(dict(cnt))
