# Conformance matrix: VAV terminal units (area `vav`)

Standard: ASHRAE Guideline 36-2021, sections 5.5 (cooling only, printed p.70-73), 5.6 (reheat, p.73-77), Section 3.1.2 design values, Section 4 hardwired point lists (p.26) and the 5.1/5.3/5.4 clauses they reference.

Programs: `g36_vav_co_loops`, `g36_vav_co_alarms`, `g36_vav_co_requests` (cooling only, 5.5) and `g36_vav_rh_loops`, `g36_vav_rh_alarms`, `g36_vav_rh_requests` (reheat, 5.6); `*` in a cell means both box types. Generator `tools/prog_vav.py`, tests `tests/test_vav.py`, interface `interfaces/vav.md`.

**Meaning of FULL:** implemented in the generated block graph with the standard's default values, equations, delays and conditional logic, validated by the plugin generator (0 errors) and passing the offline reference tests (a Python model written from the standard) in `tests/test_vav.py` using `tools/ddcsim.py` (plus a Restrictor model). Nothing has been imported into or run on an Optergy controller; items depending on unconfirmed block behaviour say so in the Note. PARTIAL / NOT-IN-PT / NOT-APPLICABLE rows say exactly what is missing.

**Counts (145 rows):** FULL 125, PARTIAL 11, NOT-IN-PT 2, NOT-APPLICABLE-OUT-OF-SCOPE 7.

Numbering: the clause numbers are as printed; the Section 4 point lists carry no clause numbers, so 4.1 = 'VAV Terminal Unit - Cooling Only' and 4.2 = 'VAV Terminal Unit with Reheat'. Table rows are cited as `<clause> Table <n> row <endpoint>`.

| Clause | Requirement (paraphrase) | Status | Implemented in | Note |
|---|---|---|---|---|
| 3.1.2.1.a | Cooling-only box: schedule zone maximum cooling airflow Vcool-max. | FULL | g36_vav_co_loops: PAR vc_max | Placeholder default 300 L/s. |
| 3.1.2.1.b | Cooling-only box: Vheat-max (no more than Vcool-max); if not scheduled, Vheat-max = Vcool-max. | FULL | g36_vav_co_loops: PAR vh_max, vh_sched | `vh_sched` = 0 means unscheduled. |
| 3.1.2.1.c | Vmin is optional; if unscheduled or 'AUTO' it is calculated automatically and dynamically. | FULL | g36_vav_co_loops: PAR vmin, vmin_ext; IN zone.vmin / zone.vmin_star | Scheduled value supported here; AUTO calculation (5.2.1.3.d) is the zones area's `g36_zone_vent`. Wire `vmin_ext` = 1 for AUTO. [Integration] In the integrated system vmin_ext = 1 (AUTO from g36_zone_vent) is the default and the scheduled Vmin remains selectable; verified by tests/test_system.py test_vmin_comes_from_the_zone_ventilation_program. The VAV programs alone support only the scheduled value, so FULL here is for the integrated system build only (standalone it is PARTIAL). |
| 3.1.2.2.a | Reheat box: Vcool-max. | FULL | g36_vav_rh_loops: PAR vc_max |  |
| 3.1.2.2.b | Reheat box: Vmin optional, AUTO allowed. | FULL | g36_vav_rh_loops: PAR vmin, vmin_ext | As 3.1.2.1.c. [Integration] As 3.1.2.1.c. |
| 3.1.2.2.c | Reheat box: Vheat-max sized for the design heating load at DAT = heating setpoint + MaxT. | FULL | g36_vav_rh_loops: PAR vh_max | Designer value; sizing itself is outside the controller. |
| 3.1.2.2.d | Reheat box: maximum DAT above heating setpoint MaxT (<= 11 K per 90.1 for ceiling supply). | FULL | g36_vav_rh_loops: PAR maxT | Placeholder 11 K (the maximum), the standard gives no default; <8 K improves Ez. |
| 3.1.2.2.e | Reheat box: heating minimum airflow Vheat-min; zero for coils without a minimum-flow need (HW coils). | FULL | g36_vav_rh_loops: PAR vh_min | Default 0. |
| 4.1 R damper | Cooling-only: VAV box damper position, AO modulating actuator OR two DOs floating. | PARTIAL | g36_vav_co_loops: OUT damper (zone.damper) | AO (modulating) supported by mapping the AV to an AO. Floating (two DO) variant: FMC block not wired in this library (NOT-IN-PT for that option). |
| 4.1 R airflow | Cooling-only: discharge airflow AI from a DP transducer on the flow sensor. | FULL | g36_vav_co_loops: IN vact | Re-point to the AI (velocity-pressure conversion is project-specific). |
| 4.1 R zone temp | Cooling-only: zone temperature AI (room sensor). | NOT-APPLICABLE-OUT-OF-SCOPE | IN zone.Tz | Hardwired point belongs to the zones area. |
| 4.1 A override/occupancy/window/adjust/CO2 | Cooling-only optional points: local override DI, occupancy DI, window DI, setpoint adjustment AI, zone CO2 AI. | NOT-APPLICABLE-OUT-OF-SCOPE | zones area | Consumed by the zones programs, not by the VAV box programs. |
| 4.2 R damper | Reheat: VAV box damper position (AO or two DOs floating). | PARTIAL | g36_vav_rh_loops: OUT damper | As 4.1; floating variant not in the PT. |
| 4.2 R heating | Reheat: heating signal AO (modulating valve), or two DOs floating, or modulating electric coil. | PARTIAL | g36_vav_rh_loops: OUT valve | Modulating AO / SCR supported; floating valve variant not in the PT. Staged electric coils are not covered by the standard point list. |
| 4.2 R airflow | Reheat: discharge airflow AI. | FULL | g36_vav_rh_loops: IN vact |  |
| 4.2 R DAT | Reheat: discharge air temperature AI (duct sensor). | FULL | g36_vav_rh_loops: IN dat (zone.dat) | Sensor placement note on p.26 is an installation matter. |
| 4.2 R zone temp + A points | Reheat: zone temperature AI and optional override / occupancy / window / adjustment / CO2 points. | NOT-APPLICABLE-OUT-OF-SCOPE | zones area | As 4.1. |
| 5.3.4.1 | Two separate loops, Cooling Loop and Heating Loop, hold space temperature at setpoint. | FULL | *_loops loops page | Both box types; cooling-only box also has the heating loop (needed for 5.5.5.3). |
| 5.3.4.1.a | Heating loop enabled when Tz is below the heating setpoint; disabled when above it and the output has been zero for 30 s. | FULL | *_loops: en_h latch, disable timer | Own-loop path. The 30 s is PAR en_dly. [Integration] System build: ext_loops = 1, the loops come from g36_zone_loops (single source); the own-loop path remains as the standalone fallback. |
| 5.3.4.1.b | Cooling loop enabled when Tz is above the cooling setpoint; disabled when below it and the output has been zero for 30 s. | FULL | *_loops: en_c latch, disable timer | [Integration] As 5.3.4.1.a. |
| 5.3.4.2 | Cooling Loop output is a software point 0 % (no cooling) to 100 %. | FULL | *_loops: OUT loop_c |  |
| 5.3.4.3 | Heating Loop output is a software point 0 % to 100 %. | FULL | *_loops: OUT loop_h |  |
| 5.3.4.4 | Loops are PI (P-only not acceptable), integral small relative to proportional, gains operator-adjustable. | FULL | *_loops: PAR kp_c, ki_c, kp_h, ki_h | Defaults Kp 25 %/K (PID 50..100 mapped to 0..100 gives 2x), Ki 2 %/min/K are tuning values, not from the standard. |
| 5.3.4.5 | Other sections define how loop outputs are used. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Cross-reference only. |
| 5.3.5.1 | Zone State heating: heating loop nonzero and cooling loop zero. | FULL | *_loops zone_state: s_htg |  |
| 5.3.5.2 | Zone State cooling: cooling loop nonzero and heating loop zero. | FULL | *_loops zone_state: s_clg |  |
| 5.3.5.3 | Zone State deadband: otherwise (including both loops nonzero while a rate-limited loop is unwinding). | FULL | *_loops zone_state: state | Tested: overlap of a decaying and a rising loop gives deadband. |
| 5.1.3 | On (re)enable a loop and its constituents start at a neutral value. | FULL | *_loops: Ki gated to 0 when disabled | Zero Ki parks the PID integral at STUP = 0 (block-library note; damper loop STUP = last TAV position when TAV is active). |
| 5.1.2 | Unless otherwise indicated, control loops are enabled and disabled on the status of the system being controlled to prevent windup. | FULL | *_loops: damper loop (d_en) and coil loop (valve_en) include IN ahu.sf_run; cooling/heating loops are gated by Tz vs setpoint (5.3.4.1) | Damper airflow loop and reheat coil loop are disabled (output 0, Ki 0, restrictor reset) while the AHU supply fan is not proven ON, so the integral cannot wind up against zero airflow; they restart from neutral when the fan starts (5.1.3). Tested: tests/test_vav.py test_loops_disabled_while_ahu_fan_off_no_windup. Standalone default sf_run = 1. |
| 5.1.4 | A loop in neutral applies the minimum control effect (dampers/valves closed). | FULL | *_loops | Output 0 % when disabled. |
| 5.1.8.2 | No derivative term unless field tuning is impossible without it. | FULL | *_loops: Kd = 0 |  |
| 5.1.9 | Every loop output has a user-adjustable maximum rate of change, default 25 % per minute. | FULL | *_loops: PAR rate, Restrictor blocks on cooling, heating, damper and coil loops | RestrictorBlock semantics (units per second, output 0 while Reset FALSE) are UNCONFIRMED on hardware and modelled in the test sim. Set `rate` high to disable. |
| 5.1.10 | All setpoints, timers, deadbands and gains are adjustable software points; no embedded scalars. | PARTIAL | all programs: PAR points | Gains, thresholds, timers, deadbands and setpoints are PARs. NOT adjustable (embedded): the PID Imax/Ilim literals 50/50 (integral rate/limit, tuning values tied to the 0..100 output map), the 0.5 enum change tolerance, and structural constants 0, 1, 50, 100, 60 s/min, request counts 3/2/1, enum codes; plus guard limits (+-9999/99999, 0.001 h, 1 L/s) used for min/max and divide-by-zero protection. |
| 5.1.11 | All points including hardware points can be overridden; hardware points are equated to software points. | PARTIAL | all programs | All program points are AV/BV (overridable at P8). Mapping of AI/AO to those points is the integrator's step. |
| 5.1.12.1 | Four alarm levels. | FULL | *_alarms | Levels 3 and 4 are used by this area; Levels 1 and 2 are not generated (none is required by 5.5/5.6). |
| 5.1.12.2.a | Maintenance mode suppresses all alarms of the device. | FULL | *_alarms, *_requests: IN zone.maint | Flag comes from the zones area. |
| 5.1.12.2.b | A device in maintenance mode issues a daily Level 3 alarm. | NOT-IN-PT | - | Needs a schedule/time-of-day source; not built. |
| 5.1.12.3.a | Time-based exit hysteresis, default 5 s. | FULL | *_alarms: PAR exit_s |  |
| 5.1.12.3.b | Analog percent-of-limit exit hysteresis, default 0 %. | PARTIAL | - | Default 0 % means no logic is needed; a non-zero option is not offered. |
| 5.1.12.4 | Default latching: Level 1-2 latching, Level 3-4 nonlatching. | FULL | *_alarms | Only L3/L4 exist here; both nonlatching. |
| 5.1.12.5.c/.d | Post-exit suppression default 24 h for Level 3 and 7 days for Level 4. | FULL | *_alarms: PAR post3_s, post4_s | DOB with 604800 s: maximum accepted delay is UNCONFIRMED. |
| 5.1.14.2.a.1 | Importance-Multiplier (default 1) for each reset request type of the zone. | FULL | *_requests: PAR mult_sat, mult_p, mult_hw | Reheat box has mult_hw as well. [Integration] System: this box is the single place of the Importance-Multiplier, Request-Hours and rogue-zone alarm; the AHU sums the already multiplied r_p / r_sat (ahu_a LOCAL_RH = False), the plant takes r_hw / r_hwp. |
| 5.1.14.2.a.2 | Request-Hours accumulator: every x min (default 5) add x/60 times current requests, while SystemOK is TRUE. | FULL | *_requests request_hours: rh_* | Accumulates raw requests (before the multiplier). Retention of AV values over power loss is UNCONFIRMED. |
| 5.1.14.2.a.3 | System Run-Hours Total: hours in any mode other than Unoccupied. | FULL | *_requests: run_* | Quantised to x min. |
| 5.1.14.2.a.4 | Cumulative % Request-Hours = Request-Hours / run-hours x 100. | FULL | *_requests: cum_* |  |
| 5.1.14.2.a.5.i | Accumulators reset automatically when run-hours exceed 400 h. | FULL | *_requests: PAR rh_reset_h |  |
| 5.1.14.2.a.5.ii | Manual global operator command resets Request-Hours of all zones. | FULL | *_requests: IN zg.rh_reset_* | The global switch itself is outside this area (zones/AHU). |
| 5.1.14.2.a.6 | Level 4 alarm when multiplier > 0, Cumulative % > 70 % and run-hours > 40. | FULL | *_requests: alm_rh_sat / alm_rh_p / alm_rh_hw | No entry delay (none is given). |
| 5.1.14.2.c | Requests from zone logic are multiplied by the Importance-Multiplier before being sent upstream. | FULL | *_requests: r_sat, r_p, r_hw (after), *_raw (before) | Interpretation: 5.1.14.2.c literally covers requests to the plant too, but the plant request (5.6.8.4, r_hwp) is a 0/1 on-off call, not a reset request, so it is sent unmultiplied (the multiplier would only matter if it were 0). Hot-water reset requests ARE multiplied (tested). ahu_a also applies per-zone multipliers: wire it to the *_raw outputs (or wire r_* and set its multipliers to 1); do not apply both. [Integration] System: this box is the single place of the Importance-Multiplier, Request-Hours and rogue-zone alarm; the AHU sums the already multiplied r_p / r_sat (ahu_a LOCAL_RH = False), the plant takes r_hw / r_hwp. |
| 5.1.18.1/.2.a | Damper and valve position are known; for analog actuators position equals the signal. | FULL | *_loops: damper, valve | Floating actuators (5.1.18.2.b) not supported (see 4.1/4.2). |
| 5.1.19.2 | Each system (here: the VAV box) has a SystemOK flag. | FULL | *_alarms: systemok |  |
| 5.1.19.3 | SystemOK is TRUE when the system is proven ON, achieving setpoints for 5 min and ready to serve its load. | PARTIAL | *_alarms systemok | Implemented as: AHU fan proven and no Level 3 alarm for 5 min. A temperature/pressure 'achieving setpoint' test is not defined for a box. |
| 5.1.19.4.a | Level 1-3 alarms inhibit SystemOK; Level 4 does not. | FULL | *_alarms systemok | Tested. |
| 5.1.19.4.b | Operator can choose which component alarms inhibit SystemOK. | NOT-IN-PT | - | Fixed: all Level 3 alarms of this box inhibit. |
| 5.1.19.5.b | If a heating-water system is not OK, only low-temperature load alarms are suppressed. | FULL | g36_vav_rh_alarms: IN hw.system_ok | Low-DAT alarms only. |
| 5.1.19.5.c | If an air-side system is not OK, all alarms of its loads are suppressed. | FULL | *_alarms: IN ahu.system_ok |  |
| 5.1.19.6 last bullet | A VAV box in alarm suppresses all alarms (e.g. zone temperature) of its own zone only. | FULL | *_alarms: OUT in_alarm | Output provided; the zones area must OR it into its suppression (its program has no such input yet). [Integration] g36_zone_alarm now has the inputs (zone.system_ok = box SystemOK, zone.box_in_alarm = in_alarm) and ORs them into its suppression; tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19. |
| 5.1.20.1.b | Cooling-request suppression after any setpoint change: 9 min per K (5 per F) of difference between zone temperature at the change and the new setpoint, max 30 min. | FULL | *_requests suppression page: sup_sp | Change threshold 0.01 K (PAR sp_eps). The zones area also produces `zone.sup_req_clg`; select with PAR ext_sup. Power-up counts as a change. [Integration] System build: ext_sup = 1, the zones-area flag is used. |
| 5.1.20.1.c | Heating-request suppression after a setpoint change. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Neither 5.5.8 nor 5.6.8 has a temperature-based heating request. |
| 5.4.5 | Zone-level override switches follow the zone-group switch when it changes, then may be changed locally. | FULL | *_loops overrides page | For the switches listed in 5.5.7 / 5.6.7. |
| 5.2.2.1.f (consumer side) | After a TAV closed period the damper is commanded to the last open-period position before the loop is re-enabled; coil disabled. | FULL | *_loops damper page: STUP = zone.tav_last_pos, no rate limit in TAV | Producer (`g36_zone_tav`) is the zones area. This is the consumer half named in interfaces/zones.md. [Integration] The damper loop is now also disabled by NOT zone.tav_closed explicitly (previously only through Vspt* = 0). Verified in tests/test_system.py. |
| 5.5.1 | Setpoints, loops, control modes and alarms follow the Generic Thermal Zones section (the text cites 5.2.2.3; thermal zones are 5.3). | PARTIAL | g36_vav_co_loops: loops page (5.3.4), zone_state page (5.3.5) | Loops and Zone State are implemented here. Setpoints 5.3.2, local override 5.3.3, zone temperature alarms 5.3.6 belong to the zones area. |
| 5.5.2 | Zone minimum outdoor airflow is calculated per the Generic Ventilation Zones section (5.2). | NOT-APPLICABLE-OUT-OF-SCOPE | IN `zone.vmin`, `zone.vmin_star` read by g36_vav_co_loops endpoints page | Vmin / Vmin* are produced by the zones area (5.2). With `vmin_ext` = 0 the scheduled Vmin is used for both (valid only when no 5.2 reset applies). |
| 5.5.3 | Vmin, Vcool-max and Vheat-max come from the design information. | FULL | g36_vav_co_loops: PAR vc_max, vh_max, vmin, vmin_ext, vh_sched | Designer values: defaults in the generated files are PLACEHOLDERS (300/150/60 L/s etc.), not project values. |
| 5.5.4 Table 5.5.4 row Cooling maximum | Cooling maximum endpoint: Vcool-max in Occupied, Cooldown, Setup; 0 in Warmup, Setback, Unoccupied. | FULL | g36_vav_co_loops endpoints: ep_cmax | All six modes tested against the table (tests/test_vav.py). |
| 5.5.4 Table 5.5.4 row Minimum | Minimum endpoint: Vmin* in Occupied, 0 in every other mode. | FULL | g36_vav_co_loops endpoints: ep_min | Vmin* comes from the zones area (5.2.1.3.e/f) when `vmin_ext` = 1. |
| 5.5.4 Table 5.5.4 row Heating maximum | Heating maximum: Vheat-max Occupied; 0 Cooldown, Setup, Unoccupied; Vcool-max Warmup and Setback. | FULL | g36_vav_co_loops endpoints: ep_hmax | If Vheat-max is not scheduled it equals Vcool-max (3.1.2.1.b): switch `vh_sched`. |
| 5.5.5 | Control logic follows the schematic figure (airflow setpoint versus heating loop, deadband and cooling loop) | FULL | g36_vav_co_loops airflow page: vspt | Shape reproduced and compared with an independent reference over 120 random scenarios. |
| 5.5.5.1 | Zone State cooling: cooling loop output maps to the active airflow setpoint from the minimum endpoint to the cooling maximum endpoint. | FULL | g36_vav_co_loops airflow: lc2 on loop_c |  |
| 5.5.5.1.a | If AHU supply air temperature exceeds room temperature, the active setpoint is capped at the minimum endpoint. | FULL | g36_vav_co_loops airflow: SAT > Tz test (`ahu.sat`) | Strict '>' (exact equality is not 'greater'). Uses measured AHU SAT, not DAT. |
| 5.5.5.2 | Zone State deadband: active airflow setpoint is the minimum endpoint. | FULL | g36_vav_co_loops airflow |  |
| 5.5.5.3 | Zone State heating: the heating loop maps to the active airflow setpoint from the minimum endpoint to the heating maximum endpoint. | FULL | g36_vav_co_loops airflow: lc2 on loop_h |  |
| 5.5.5.3.a | If AHU SAT is less than room temperature + 3 K, the active setpoint is capped at the minimum endpoint. | FULL | g36_vav_co_loops airflow: SAT < Tz + sat_dt test | Strict '<'; margin is parameter `sat_dt` (default 3 K). |
| 5.5.5.4 | The VAV damper is modulated by a control loop to hold measured airflow at the active setpoint. | FULL | g36_vav_co_loops damper page | Extra rule: setpoint 0 closes the damper immediately; loop output is rate-limited (5.1.9); a software PI on % of Vcool-max. |
| 5.5.6.1.a | Level 4 alarm if airflow is below 70 % of setpoint for 10 min while setpoint > 0. | FULL | g36_vav_co_alarms: alm_lowflow4 | Entry delay, exit hysteresis 5 s, post-exit suppression 7 d (5.1.12 defaults) included. |
| 5.5.6.1.b | Level 3 alarm if airflow is below 50 % of setpoint for 10 min while setpoint > 0. | FULL | g36_vav_co_alarms: alm_lowflow3 | Post-exit suppression 24 h. |
| 5.5.6.1.c | Low-airflow alarms are suppressed for a zone whose static-pressure-reset Importance-Multiplier is 0. | FULL | g36_vav_co_alarms: PAR mult_p | The multiplier lives in this program set (also in ahu_a); keep both equal. |
| 5.5.6.2 | If the fan serving the zone is OFF and airflow exceeds the larger of 10 % of Vcool-max or 50 cfm for 30 min: Level 3 alarm. | FULL | g36_vav_co_alarms: alm_flowcal | 'Fan serving the zone' = AHU supply fan proven (`ahu.sf_run`). 50 cfm = 23.6 L/s. |
| 5.5.6.3 | If damper position is 0 % and airflow exceeds the same threshold for 10 min with the fan proven ON: Level 4 alarm. | FULL | g36_vav_co_alarms: alm_leakdmp | Damper position = command (analog actuator, 5.1.18.2.a). |
| 5.5.7 | Provide software switches that interlock to a system-level point (zone group, 5.4.5). | PARTIAL | g36_vav_co_loops overrides page | Zone-level switches copy the zone-group switch (`zg.*`, from the zones/AHU area) when it changes, then may be set locally. Group-level points are not created here. Operator writes must be P8. |
| 5.5.7.a | Override: force zone airflow setpoint to zero. | FULL | g36_vav_co_loops: ovr_flow = 1 |  |
| 5.5.7.b | Override: force zone airflow setpoint to Vcool-max. | FULL | g36_vav_co_loops: ovr_flow = 2 |  |
| 5.5.7.c | Override: force zone airflow setpoint to Vmin. | FULL | g36_vav_co_loops: ovr_flow = 3 | Uses Vmin (scheduled or `zone.vmin`), not Vmin*. |
| 5.5.7.d | Override: force damper fully closed / open. | FULL | g36_vav_co_loops: ovr_damper = 1 / 2 |  |
| 5.5.7.e | Override: reset request-hours accumulator (one point per reset type). | FULL | g36_vav_co_requests: PAR rh_reset_sat / rh_reset_p; IN zg.rh_reset_* | Edge-triggered (momentary). |
| 5.5.8.1.a | Zone temperature exceeds cooling setpoint by 3 K (5 F) for 2 min, after setpoint-change suppression: 3 requests. | FULL | g36_vav_co_requests sat_requests: r_sat_raw | Strict '>'; 2 min = DOM 120 s. |
| 5.5.8.1.b | Else exceeds by 2 K (3 F) for 2 min, after suppression: 2 requests. | FULL | g36_vav_co_requests sat_requests |  |
| 5.5.8.1.c | Else cooling loop above 95 %: 1 request until loop below 85 %. | FULL | g36_vav_co_requests sat_requests: hysteresis comparator | No time delay, not subject to suppression. |
| 5.5.8.1.d | Else cooling loop below 95 %: 0 requests. | FULL | g36_vav_co_requests sat_requests | Between 85 and 95 % after the 1-request state is entered the request stays 1 (c). |
| 5.5.8.2.a | Airflow below 50 % of setpoint (setpoint > 0) and damper above 95 % for 1 min: 3 requests. | FULL | g36_vav_co_requests pressure_requests: r_p_raw |  |
| 5.5.8.2.b | Else airflow below 70 % of setpoint (setpoint > 0) and damper above 95 % for 1 min: 2 requests. | FULL | g36_vav_co_requests pressure_requests |  |
| 5.5.8.2.c | Else damper above 95 %: 1 request until damper below 85 %. | FULL | g36_vav_co_requests pressure_requests | No delay (the 1 min applies to a and b only). |
| 5.5.8.2.d | Else damper below 95 %: 0 requests. | FULL | g36_vav_co_requests pressure_requests |  |
| 5.6.1 | Setpoints, loops, control modes and alarms follow the Generic Thermal Zones section (the text cites 5.2.2.3; thermal zones are 5.3). | PARTIAL | g36_vav_rh_loops: loops page (5.3.4), zone_state page (5.3.5) | Loops and Zone State are implemented here. Setpoints 5.3.2, local override 5.3.3, zone temperature alarms 5.3.6 belong to the zones area. |
| 5.6.2 | Zone minimum outdoor airflow is calculated per the Generic Ventilation Zones section (5.2). | NOT-APPLICABLE-OUT-OF-SCOPE | IN `zone.vmin`, `zone.vmin_star` read by g36_vav_rh_loops endpoints page | Vmin / Vmin* are produced by the zones area (5.2). With `vmin_ext` = 0 the scheduled Vmin is used for both (valid only when no 5.2 reset applies). |
| 5.6.3 | Vmin, Vcool-max and Vheat-max, Vheat-min, MaxT come from the design information. | FULL | g36_vav_rh_loops: PAR vc_max, vh_max, vmin, vmin_ext, vh_min, maxT | Designer values: defaults in the generated files are PLACEHOLDERS (300/150/60 L/s etc.), not project values. |
| 5.6.4 Table 5.6.4 row Cooling maximum | Cooling maximum endpoint: Vcool-max in Occupied, Cooldown, Setup; 0 in Warmup, Setback, Unoccupied. | FULL | g36_vav_rh_loops endpoints: ep_cmax | All six modes tested against the table (tests/test_vav.py). |
| 5.6.4 Table 5.6.4 row Cooling minimum | Cooling minimum endpoint: Vmin* in Occupied, 0 in every other mode. | FULL | g36_vav_rh_loops endpoints: cooling loop mapped from ep_min | Table rows 'Cooling minimum' and 'Minimum' are identical in every column; one endpoint (ep_min) serves both. |
| 5.6.4 Table 5.6.4 row Minimum | Minimum endpoint: Vmin* in Occupied, 0 in every other mode. | FULL | g36_vav_rh_loops endpoints: ep_min | Vmin* comes from the zones area (5.2.1.3.e/f) when `vmin_ext` = 1. |
| 5.6.4 Table 5.6.4 row Heating minimum | Heating minimum: Max(Vheat-min,Vmin*) Occupied; Vheat-min Cooldown; 0 Setup; Vheat-max Warmup and Setback; 0 Unoccupied. | FULL | g36_vav_rh_loops endpoints: ep_hmin | The table prints 'min*' in the Occupied cells; read as Vmin*. |
| 5.6.4 Table 5.6.4 row Heating maximum | Heating maximum: Max(Vheat-max,Vmin*) Occupied; Vheat-max Cooldown; 0 Setup; Vcool-max Warmup and Setback; 0 Unoccupied. | FULL | g36_vav_rh_loops endpoints: ep_hmax | Same Vmin* reading. |
| 5.6.5 | Control logic follows the schematic figure (airflow setpoint versus heating loop, deadband and cooling loop) | FULL | g36_vav_rh_loops airflow page: vspt | Shape reproduced and compared with an independent reference over 120 random scenarios. |
| 5.6.5.1 | Zone State cooling: cooling loop output maps to the active airflow setpoint from the cooling minimum endpoint to the cooling maximum endpoint. | FULL | g36_vav_rh_loops airflow: lc2 on loop_c |  |
| 5.6.5.1.a | If AHU supply air temperature exceeds room temperature, the active setpoint is capped at the minimum endpoint. | FULL | g36_vav_rh_loops airflow: SAT > Tz test (`ahu.sat`) | Strict '>' (exact equality is not 'greater'). Uses measured AHU SAT, not DAT. |
| 5.6.5.2 | Zone State deadband: active airflow setpoint is the minimum endpoint. | FULL | g36_vav_rh_loops airflow |  |
| 5.6.5.3 | Zone State heating: the heating loop maintains space temperature by the sequence in a-c below. | FULL | g36_vav_rh_loops airflow + reheat pages | See 5.6.5.3.a-c. |
| 5.6.5.3.a | Heating loop 0-50 % resets the DAT setpoint from the current AHU SAT setpoint up to MaxT above the space (heating) setpoint; airflow = heating minimum. | FULL | g36_vav_rh_loops reheat: dat_sp; airflow: heating minimum below 50 % | AHU SAT setpoint read from `ahu.sat_sp`; space setpoint read as the active heating setpoint Thtg. Example 21 C + 11 K = 32 C tested. If the AHU SAT setpoint is above Thtg + MaxT (e.g. AHU in warm-up) it is capped at Thtg + MaxT so the setpoint never exceeds the maximum (tested). |
| 5.6.5.3.b | Heating loop 51-100 %, if DAT exceeds room temperature + 3 K, resets airflow setpoint from heating minimum to heating maximum. | FULL | g36_vav_rh_loops airflow: lc2 on loop 50..100, DAT test | AMBIGUITY: '51 to 100 %' implemented as the continuous map 50..100 %; below the DAT test the setpoint stays at heating minimum (Figure 5.6.5). |
| 5.6.5.3.c | Heating coil is modulated to hold the discharge temperature at setpoint (not directly from the zone loop). | FULL | g36_vav_rh_loops reheat: coil PI on DAT vs dat_sp -> valve | Gains are tuning values (no standard values). |
| 5.6.5.3.c.1 | When the airflow setpoint is pulse-width modulated (5.2.2) the coil and its PID are disabled with output 0 in closed periods. | FULL | g36_vav_rh_loops reheat: valve_en AND NOT `zone.tav_closed`; rate limiter reset | Coil enable also requires `ahu.sf_run` (5.1.2). Conditional on the zones-area TAV program supplying `zone.tav_closed`. |
| 5.6.5.4 | In Occupied Mode the coil modulates to keep DAT no lower than 10 C (50 F). | FULL | g36_vav_rh_loops reheat: dat_min, dat_sp | Also gives 5.6.5.1/.2 'coil disabled unless DAT below the minimum setpoint'. |
| 5.6.5.5 | The VAV damper is modulated by a control loop to hold measured airflow at the active setpoint. | FULL | g36_vav_rh_loops damper page | Extra rule: setpoint 0 closes the damper immediately; loop output is rate-limited (5.1.9). Loop enabled only while Vspt > 0, not in a TAV closed period and the AHU supply fan is proven ON (`ahu.sf_run`, 5.1.2): disabled output 0, no windup (tested). |
| 5.6.5.1 (second sentence) | In cooling the heating coil is disabled unless DAT is below the minimum setpoint (5.6.5.4). | FULL | g36_vav_rh_loops reheat: valve_en |  |
| 5.6.5.2 (second sentence) | In deadband the heating coil is disabled unless DAT is below the minimum setpoint (5.6.5.4). | FULL | g36_vav_rh_loops reheat: valve_en |  |
| 5.6.6.1.a | Level 4 alarm if airflow is below 70 % of setpoint for 10 min while setpoint > 0. | FULL | g36_vav_rh_alarms: alm_lowflow4 | Entry delay, exit hysteresis 5 s, post-exit suppression 7 d (5.1.12 defaults) included. |
| 5.6.6.1.b | Level 3 alarm if airflow is below 50 % of setpoint for 10 min while setpoint > 0. | FULL | g36_vav_rh_alarms: alm_lowflow3 | Post-exit suppression 24 h. |
| 5.6.6.1.c | Low-airflow alarms are suppressed for a zone whose static-pressure-reset Importance-Multiplier is 0. | FULL | g36_vav_rh_alarms: PAR mult_p | The multiplier lives in this program set (also in ahu_a); keep both equal. |
| 5.6.6.2.a | Level 4 alarm if HW plant is proven ON and DAT is 8.3 K (15 F) below setpoint for 10 min. | FULL | g36_vav_rh_alarms: alm_lowdat4 | Uses `hw.plant_on`; evaluated only while the coil control is enabled (setpoint exists). |
| 5.6.6.2.b | Level 3 alarm if HW plant is proven ON and DAT is 17 K (30 F) below setpoint for 10 min. | FULL | g36_vav_rh_alarms: alm_lowdat3 | Strict '>' on the shortfall. |
| 5.6.6.2.c | Low-DAT alarms are suppressed for a zone whose hot-water-reset Importance-Multiplier is 0. | FULL | g36_vav_rh_alarms: PAR mult_hw |  |
| 5.6.6.3 | If the fan serving the zone is OFF and airflow exceeds the larger of 10 % of Vcool-max or 50 cfm for 30 min: Level 3 alarm. | FULL | g36_vav_rh_alarms: alm_flowcal | 'Fan serving the zone' = AHU supply fan proven (`ahu.sf_run`). 50 cfm = 23.6 L/s. |
| 5.6.6.4 | If damper position is 0 % and airflow exceeds the same threshold for 10 min with the fan proven ON: Level 4 alarm. | FULL | g36_vav_rh_alarms: alm_leakdmp | Damper position = command (analog actuator, 5.1.18.2.a). |
| 5.6.6.5 | If valve position is 0 % for 15 min, DAT exceeds AHU SAT by 3 K and the fan is proven ON: Level 4 alarm. | FULL | g36_vav_rh_alarms: alm_leakvlv | AMBIGUITY: the 15 min is applied to the three conditions together. |
| 5.6.7 | Provide software switches that interlock to a system-level point (zone group, 5.4.5). | PARTIAL | g36_vav_rh_loops overrides page | Zone-level switches copy the zone-group switch (`zg.*`, from the zones/AHU area) when it changes, then may be set locally. Group-level points are not created here. Operator writes must be P8. |
| 5.6.7.a | Override: force zone airflow setpoint to zero. | FULL | g36_vav_rh_loops: ovr_flow = 1 |  |
| 5.6.7.b | Override: force zone airflow setpoint to Vcool-max. | FULL | g36_vav_rh_loops: ovr_flow = 2 |  |
| 5.6.7.c | Override: force zone airflow setpoint to Vmin. | FULL | g36_vav_rh_loops: ovr_flow = 3 | Uses Vmin (scheduled or `zone.vmin`), not Vmin*. |
| 5.6.7.d | Override: force zone airflow setpoint to Vheat-max. | FULL | g36_vav_rh_loops: ovr_flow = 4 |  |
| 5.6.7.e | Override: force damper fully closed / open. | FULL | g36_vav_rh_loops: ovr_damper = 1 / 2 |  |
| 5.6.7.f | Override: force heating OFF/closed. | FULL | g36_vav_rh_loops: ovr_htg_off |  |
| 5.6.7.g | Override: reset request-hours accumulator (one point per reset type). | FULL | g36_vav_rh_requests: PAR rh_reset_sat / rh_reset_p / rh_reset_hw; IN zg.rh_reset_* | Edge-triggered (momentary). |
| 5.6.8.1.a | Zone temperature exceeds cooling setpoint by 3 K (5 F) for 2 min, after setpoint-change suppression: 3 requests. | FULL | g36_vav_rh_requests sat_requests: r_sat_raw | Strict '>'; 2 min = DOM 120 s. |
| 5.6.8.1.b | Else exceeds by 2 K (3 F) for 2 min, after suppression: 2 requests. | FULL | g36_vav_rh_requests sat_requests |  |
| 5.6.8.1.c | Else cooling loop above 95 %: 1 request until loop below 85 %. | FULL | g36_vav_rh_requests sat_requests: hysteresis comparator | No time delay, not subject to suppression. |
| 5.6.8.1.d | Else cooling loop below 95 %: 0 requests. | FULL | g36_vav_rh_requests sat_requests | Between 85 and 95 % after the 1-request state is entered the request stays 1 (c). |
| 5.6.8.2.a | Airflow below 50 % of setpoint (setpoint > 0) and damper above 95 % for 1 min: 3 requests. | FULL | g36_vav_rh_requests pressure_requests: r_p_raw |  |
| 5.6.8.2.b | Else airflow below 70 % of setpoint (setpoint > 0) and damper above 95 % for 1 min: 2 requests. | FULL | g36_vav_rh_requests pressure_requests |  |
| 5.6.8.2.c | Else damper above 95 %: 1 request until damper below 85 %. | FULL | g36_vav_rh_requests pressure_requests | No delay (the 1 min applies to a and b only). |
| 5.6.8.2.d | Else damper below 95 %: 0 requests. | FULL | g36_vav_rh_requests pressure_requests |  |
| 5.6.8.3.a | DAT 17 K (30 F) below setpoint for 5 min: 3 hot-water reset requests. | FULL | g36_vav_rh_requests hw_requests: r_hw_raw | Evaluated while coil control is enabled. |
| 5.6.8.3.b | Else DAT 8 K (15 F) below setpoint for 5 min: 2 requests. | FULL | g36_vav_rh_requests hw_requests | The standard prints 8 C (15 F); 15 F is 8.33 K, the printed SI value 8 is used. |
| 5.6.8.3.c | Else HW valve above 95 %: 1 request until valve below 85 %. | FULL | g36_vav_rh_requests hw_requests |  |
| 5.6.8.3.d | Else HW valve below 95 %: 0 requests. | FULL | g36_vav_rh_requests hw_requests |  |
| 5.6.8.4.a | HW valve above 95 %: 1 heating hot-water plant request until valve below 10 %. | FULL | g36_vav_rh_requests hw_requests: r_hwp | Interpretation: plant request is an on/off call, sent unmultiplied (5.1.14.2.a speaks of reset requests). |
| 5.6.8.4.b | Else valve below 95 %: 0 plant requests. | FULL | g36_vav_rh_requests hw_requests: r_hwp |  |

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
