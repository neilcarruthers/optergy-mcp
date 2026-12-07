# Conformance matrix, area ahu_b - G36-2021 5.16 Multiple-Zone VAV AHU, second half

Scope: 5.16.2.3 damper legs, 5.16.3-5.16.16 (outdoor air setpoints, minimum OA control in all three options, relief/return fan control in all four methods, freeze protection, alarms, AFDD, overrides, plant requests) plus the Section 3 and 5.1 rules they use. 5.15 and 5.16.1-5.16.2.2 (modes, fan, static pressure and SAT reset, SAT loop and coil legs) are area `ahu_a`.

Sources: standard `High-Performance-Sequences-of-Operation-for-HVAC-Systems.pdf` (PDF page = printed page + 2). Programs: `tools/prog_ahu_b.py` (nine programs `g36_ahub_*`); tests `tests/test_ahu_b.py`; specs `specs/ahu_b_*.md`; interface `interfaces/ahu_b.md`. Offline only: nothing was imported into or run on a controller; the simulator `tools/ddcsim.py` models the documented block semantics, not the Optergy engine.

**Counts (350 rows): FULL 307, PARTIAL 36, NOT-IN-PT 2, NOT-APPLICABLE-OUT-OF-SCOPE 5.**

Status key: FULL = implemented with the standard's defaults, equations, delays and conditional logic (design inputs the standard leaves to the project are parameters with placeholder values, noted). PARTIAL = implemented with a stated restriction or interpretation. Default values for design inputs (DesVot, DesMinDP, RFDSPmin, S-R-DIFF, loop gains) are PLACEHOLDERS: the standard gives none.

Clauses with no sequence in this area: 5.16 contains no humidity or dehumidification control (dehumidification appears only as operating state OS#5 in 5.16.14.2); 5.16.7 is 'Not Used' (selection note only).


## Section 3 design and TAB values used by this area (p.10-12, 18-19)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 3.1.4.2.a.1 | DesVou: uncorrected design outdoor air rate (62.1 projects). | FULL | vent / par desvou | Design input: the standard gives no number; default 600 L/s is a PLACEHOLDER. |
| 3.1.4.2.a.2 | DesVot: design total outdoor air rate (62.1 projects). | FULL | vent / par desvot | Design input; default 800 L/s is a PLACEHOLDER. |
| 3.1.4.2.b.1 | AbsMinOA: design outdoor airflow with all CO2/occupancy-sensed zones unpopulated (Title 24). | FULL | vent / par absminoa | Design input; placeholder 100 L/s. |
| 3.1.4.2.b.2 | DesMinOA: design minimum outdoor airflow at design population (Title 24). | FULL | vent / par desminoa | Design input; placeholder 700 L/s. |
| 3.1.4.3.a.1 | Select ASHRAE climate zone number and suffix for the economizer high limit. | FULL | econ / par cz (code table in interfaces/ahu_b.md) | Zone coded 11=1a ... 80=8. |
| 3.1.4.3.a.2.i | 90.1 high-limit option: fixed dry bulb. | FULL | econ / par dev = 1 |  |
| 3.1.4.3.a.2.ii | 90.1 high-limit option: differential dry bulb. | FULL | econ / par dev = 2 | Zone restriction of Table 5.1.17.2 enforced (cfg_err). |
| 3.1.4.3.a.2.iii | 90.1 option: fixed plus differential dry bulb together. | FULL | econ / par dev = 3 | Economizer off when either exceeded. |
| 3.1.4.3.a.2.iv | 90.1 option: fixed enthalpy plus fixed dry bulb. | FULL | econ / par dev = 4 | Enthalpy inputs come from an external Enthalpy block (not in catalogue). |
| 3.1.4.3.a.2.v | 90.1 option: differential enthalpy plus fixed dry bulb. | FULL | econ / par dev = 5 | Same enthalpy-input remark. |
| 3.1.4.3.b.1 | Indicate California climate zone number for Title 24 high limit. | FULL | econ / par cz = 1..16, basis = 2 |  |
| 3.1.4.3.b.2.i | Title 24 option: fixed dry bulb. | FULL | econ / par dev = 1 |  |
| 3.1.4.3.b.2.ii | Title 24 option: differential dry bulb. | FULL | econ / par dev = 2 |  |
| 3.1.4.3.b.2.iii | Title 24 option: fixed plus differential dry bulb. | FULL | econ / par dev = 3 |  |
| 3.1.4.3.b.2.iv | Title 24 option: fixed enthalpy plus fixed dry bulb. | FULL | econ / par dev = 4 | Differential enthalpy (dev 5) is flagged invalid under Title 24 (not offered). |
| 3.1.4.4 | DP100: filter high-limit differential pressure at design airflow, from the filter manufacturer. | FULL | alarm / par dp100 | Placeholder 250 Pa. |
| 3.1.4.5 | Assign return/relief fans and building pressure sensors to pressure Zone Groups (table). | PARTIAL | bp (one pressure zone per AHU program set) | No multi-AHU pressure-zone table; AHUs sharing a pressure zone need one shared bp program (see 5.16.9.3). |
| 3.2.1.2.a.1 | Supply fan minimum speed set per TAB specification. | FULL | ahu_a ahu.min_fan_spd -> minoa | Value owned by ahu_a; consumed for MRA-P/MOA-P scaling. |
| 3.2.1.2.a.2 | Return fan minimum speed set per TAB specification. | FULL | bp / par rf_min_spd | Default 10 % (6 Hz), the TAB procedure's starting value (p.18). |
| 3.2.1.2.a.3 | Relief fan minimum speed set per TAB specification. | FULL | bp / par rlf_min | Default 20 % is a PLACEHOLDER. Known limitation: TAB example start is 6 Hz (10 %); 20 % default moves the stage-up threshold (min + 15 %) to 35 %. Set per TAB. |
| 3.2.1.3.a.1 | DesMinDP: design minimum OA damper DP giving DesVot (62.1). | FULL | vent / par desmindp | Placeholder 40 Pa. |
| 3.2.1.3.b.1 | AbsMinDP: absolute minimum OA damper DP (Title 24). | FULL | vent / par absmindp | Placeholder 5 Pa. |
| 3.2.1.3.b.2 | DesMinDP: design minimum OA damper DP giving DesMinOA (Title 24). | FULL | vent / par desmindp |  |
| 3.2.1.4.a | RFDSPmin: return-fan discharge SP at design return flow; not below 2.4 Pa (0.01 in. wc). | FULL | bp / par rfdsp_min with MAX(.,2.4 Pa) clamp | Default 50 Pa PLACEHOLDER; the 2.4 Pa floor is enforced in logic. |
| 3.2.1.4.b | RFDSPmax: return-fan discharge SP to hold 12 Pa at design flow on 100 % outdoor air. | FULL | bp / par rfdsp_max | Placeholder 250 Pa. |
| 3.2.1.5.a | S-R-DIFF: supply/return airflow differential to hold building pressure (TAB). | FULL | bp / par s_r_diff | Placeholder 100 L/s. |
| 3.2.1.5.b | Vrf-max: maximum return fan airflow, typically design return airflow. | FULL | bp / par vrf_max | Placeholder 1000 L/s. |

## Section 5.1 general rules this area depends on (p.41-56)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.1.3 | When a loop is enabled or re-enabled it and its terms start from a neutral value. | FULL | all loops via loop(): Ki gated to 0 and STUP = neutral output | Parking of the integral at STUP when Ki = 0 is the plugin's UNCONFIRMED PID behaviour. |
| 5.1.4 | Neutral means minimum control effect (valves/dampers closed, fans minimum speed). | FULL | minoa MaxRA-P loops init 100 %, MinOA-P loop 0 %; bp loops 0 % / min speed | Direct-acting MaxRA-P loop: neutral = 100 % (limit inactive) is the minimum effect. |
| 5.1.5.1 | AHU-intake OAT valid only with supply fan proven ON and Occupied (or other mode with economizer enabled). | PARTIAL | econ / oat_valid | Valid = fan ON and mode Occupied, Cooldown or Setup (interpretation of 'economizer enabled'); invalid is treated as economizer disabled. |
| 5.1.5.2 | OAT for optimum start, plant lockout and other global sequences is the average of valid sensors. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Site-level sequence, not an AHU function. |
| 5.1.12.1 | Four alarm levels: life safety, critical equipment, urgent, normal. | FULL | alarm, afdd / cond_alarm level parameter and name | No Level 1 alarm exists in this area. |
| 5.1.12 (list 1-3) | Alarm interface: time stamps, level/latching/delay configuration, sort and report fields. | NOT-IN-PT | - | BAS user-interface requirements; level, latching, entry delay, exit hysteresis and post-suppression ARE parameters of every alarm. |
| 5.1.12.2 | Operators can put any device in or out of maintenance mode. | FULL | alarm, afdd / BV ahu.maint |  |
| 5.1.12.2.a | Alarms of a device in maintenance mode are suppressed except life safety. | FULL | cond_alarm / maintenance gate | Announced output suppressed; unsuppressed *_log point keeps the record. |
| 5.1.12.2.b | Issue a daily Level 3 alarm at a scheduled time while in maintenance mode. | PARTIAL | alarm / a_maint_daily | Needs a daily trigger from a Schedule block (ahu.maint_daily); not in the block catalogue. |
| 5.1.12.3.a | Each alarm has an adjustable time hysteresis to exit, default 5 s. | FULL | cond_alarm / DOB, par <alarm>_exit = 5 s |  |
| 5.1.12.3.b | Analog alarms have a percent-of-limit exit hysteresis, default 0 %. | PARTIAL | - | Not implemented; the default (0 % = exit at threshold) is what the logic does. Time hysteresis only. |
| 5.1.12.4.a | Level 1 alarms latch by default. | FULL | cond_alarm / par <alarm>_lat | No Level 1 alarms generated here; mechanism present. |
| 5.1.12.4.b | Level 2 alarms latch by default (acknowledge before return to normal). | FULL | cond_alarm / Latch (ack and cleared) | Fan failure, freeze stage 3. |
| 5.1.12.4.c | Level 3 alarms are non-latching by default. | FULL | cond_alarm / par lat = 0 |  |
| 5.1.12.4.d | Level 4 alarms are non-latching by default. | FULL | cond_alarm / par lat = 0 |  |
| 5.1.12.5.a | Post-exit suppression, Level 1: 0 minutes. | FULL | cond_alarm / par <alarm>_post |  |
| 5.1.12.5.b | Post-exit suppression, Level 2: 5 minutes. | FULL | cond_alarm / par = 300 s |  |
| 5.1.12.5.c | Post-exit suppression, Level 3: 24 hours. | FULL | cond_alarm / par = 86400 s |  |
| 5.1.12.5.d | Post-exit suppression, Level 4: 7 days. | FULL | cond_alarm / par = 604800 s |  |
| 5.1.14.2.a.1 | Importance-Multiplier per system per request type, default 1. | FULL | req / pars mult_chw, mult_hw | Applies to the AHU's CHW and HW reset-request types (the two it sends upstream). |
| 5.1.14.2.a.2 | Request-Hours accumulator: every x min (5) while SystemOK add x/60 times requests. | FULL | req / request_hours page | Requests before multiplier; SystemOK from alarm program; one-scan lag on the tick. |
| 5.1.14.2.a.3 | System Run-Hours Total: hours operating in any mode other than Unoccupied. | FULL | req / Runtime on (mode not Unoccupied) minus baseline | Runtime retention over power loss UNCONFIRMED. |
| 5.1.14.2.a.4 | Cumulative %-Request-Hours = request-hours / run-hours. | FULL | req / cum_chw, cum_hw |  |
| 5.1.14.2.a.5.i | Reset accumulator and run-hours automatically above 400 run-hours. | FULL | req / reset_c |  |
| 5.1.14.2.a.5.ii | Reset manually by a global operator command. | FULL | req / ahu.rh_reset (ahu_a BV 411) | Per-AHU point; the global fan-out to all zones is the operator graphic. |
| 5.1.14.2.a.6 | Level 4 alarm if multiplier > 0, Cum% > 70 % and run-hours > 40. | FULL | req rh_cond_* -> alarm a_rh_chw / a_rh_hw |  |
| 5.1.14.2.b | Zone and air-handler sequences generate the requests. | FULL | req | Requests per 5.16.16. |
| 5.1.14.2.c | Multiply requests by the Importance-Multiplier before sending upstream. | FULL | req / r_chw, r_hw | Freeze-protection HW requests are added after the multiplier (safety). |
| 5.1.15.2.a | Lifetime Runtime point, not readily resettable, stored off-controller. | PARTIAL | bp / Runtime blocks | Controller Runtime only; server-side storage and power-loss retention are not provided. |
| 5.1.15.2.b | Staging Runtime: operator-resettable cumulative runtime. | FULL | bp / baseA, baseB, ahu.rlf_rt_reset |  |
| 5.1.15.3 | Lead/lag rotate identical parallel equipment by Staging Runtime when more than one is off or on. | PARTIAL | bp / lead_b latch | Implemented for exactly 2 relief fans; 3 or more fans not generated. |
| 5.16.4.4.a.4.iii | Min OA control (return-fan option a) is disabled when the unit is no longer Occupied, or when both disable conditions hold for 10 minutes. | FULL | minoa / mc latch reset by NOT occ | Lead-in of 5.16.4.4.a.4 (p.118); tested (test_minoa_*). |
| 5.16.4.4.b.5.iii | Relief option: control disabled when no longer Occupied or both conditions hold 10 minutes. | FULL | minoa / mc latch | Lead-in of 5.16.4.4.b.5 (p.120). |
| 5.16.5.4.a.4.iii | Option 2 return-fan: control disabled when no longer Occupied or both conditions hold 10 minutes. | FULL | minoa / mc latch | Lead-in of 5.16.5.4.a.4 (p.122). |
| 5.16.5.4.b.5.iii | Option 2 relief: control disabled when no longer Occupied or both conditions hold 10 minutes. | FULL | minoa / mc latch | Lead-in of 5.16.5.4.b.5 (p.123). |
| 5.1.15.4.b.1 | Variable speed fans and pumps decelerate at 1 Hz/s or slower when disabled (lead/standby section). | NOT-APPLICABLE-OUT-OF-SCOPE | - | Sits under lead/standby (5.1.15.4), not used by 5.16.9; return/relief fan speed outputs drop to 0 on disable (a VFD deceleration ramp should be set in the drive). Known limitation. |
| 5.1.15.4 | Lead/standby rotation for 100 % redundant equipment. | NOT-APPLICABLE-OUT-OF-SCOPE | - | 5.16.9.2 references only 5.1.15.3 for relief fans. |
| 5.1.15.5.a | Operators can manually command staging order, not overriding alarm/hand logic. | NOT-IN-PT | - | No manual staging-order point provided for the two relief fans. |
| 5.1.17.1 | Economizer disabled whenever outdoor air exceeds the high limit; setpoints chosen automatically by code, zone and device. | FULL | econ / hl; map / econ_off | Economizer off = leg held at minimum (relief) or return damper at MaxRA-P (return fan). No deadband (parameter rdb = 0). |
| 5.1.17.2 fixed DB a | 90.1 fixed dry bulb: TOA > 24 C (75 F) in zones 1b 2b 3b 3c 4b 4c 5b 5c 6b 7 8. | FULL | econ / fx90 | Verified for every zone in tests. |
| 5.1.17.2 fixed DB b | 90.1 fixed dry bulb: TOA > 21 C (70 F) in zones 5a, 6a. | FULL | econ / fx90 |  |
| 5.1.17.2 fixed DB c | 90.1 fixed dry bulb: TOA > 18 C (65 F) in zones 1a 2a 3a 4a. | FULL | econ / fx90 |  |
| 5.1.17.2 diff DB | 90.1 differential dry bulb TOA > TRA, allowed only in 1b 2b 3b 3c 4b 4c 5a 5b 5c 6a 6b 7 8. | FULL | econ / c_diff, diff_ok90 | Disallowed pairing sets cfg_err (implementation addition). |
| 5.1.17.2 fixed enth | 90.1 fixed enthalpy + fixed DB: hOA > 66 kJ/kg (28 Btu/lb) or TOA > 24 C, all zones. | FULL | econ / c_hfix, c_24 |  |
| 5.1.17.2 diff enth | 90.1 differential enthalpy + fixed DB: hOA > hRA or TOA > 24 C. | FULL | econ / c_hdif, c_24 |  |
| 5.1.17.3 fixed DB a | Title 24 fixed dry bulb: TOA > 24 C in CZ 1, 3, 5, 11-16. | FULL | econ / fx24 |  |
| 5.1.17.3 fixed DB b | Title 24 fixed dry bulb: TOA > 23 C (73 F) in CZ 2, 4, 10. | FULL | econ / fx24 |  |
| 5.1.17.3 fixed DB c | Title 24 fixed dry bulb: TOA > 22 C (71 F) in CZ 6, 8, 9. | FULL | econ / fx24 |  |
| 5.1.17.3 fixed DB d | Title 24 fixed dry bulb: TOA > 21 C (69 F) in CZ 7. | FULL | econ / fx24 |  |
| 5.1.17.3 diff DB a | Title 24 differential dry bulb: TOA > TRA in CZ 1, 3, 5, 11-16. | FULL | econ / dif_off = 0 |  |
| 5.1.17.3 diff DB b | Title 24 differential dry bulb: TOA > TRA - 1 C in CZ 2, 4, 10. | FULL | econ / off24 |  |
| 5.1.17.3 diff DB c | Title 24 differential dry bulb: TOA > TRA - 2 C in CZ 6, 8, 9. | FULL | econ / off24 |  |
| 5.1.17.3 diff DB d | Title 24 differential dry bulb: TOA > TRA - 3 C in CZ 7. | FULL | econ / off24 |  |
| 5.1.17.3 fixed enth | Title 24 fixed enthalpy + fixed DB: hOA > 66 kJ/kg or TOA > 24 C, all zones. | FULL | econ / c_hfix, c_24 |  |
| 5.1.18.1 | Damper and valve position must be known for request generation. | FULL | map outputs used as position |  |
| 5.1.18.2.a | Analog actuator: position assumed equal to the analog signal. | FULL | map / commanded AO = position | Floating actuators (5.1.18.2.b) are not generated. |
| 5.1.19.1 | Define each equipment's source / load / system relationship. | FULL | interfaces/ahu_b.md | AHU = system of one; load of CHW/HW plants; source of its VAV boxes. |
| 5.1.19.1.a | A component is a source if it supplies a downstream component. | FULL | ahu.system_ok published to zones |  |
| 5.1.19.1.b | A component is a load if it receives resources from an upstream source. | FULL | alarm/afdd consume chw.system_ok, hw.system_ok |  |
| 5.1.19.1.c | The same component may be both load and source. | FULL | AHU: load to plants, source to boxes |  |
| 5.1.19.1.d | Components sharing a common load form a system. | FULL | ahu.system_ok per AHU |  |
| 5.1.19.1.d.1 | A single source component is a system of one element. | FULL | ahu.system_ok |  |
| 5.1.19.1.d.2.i | Pumps one-to-one with equipment are part of that equipment's system. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Plant area. |
| 5.1.19.1.d.2.ii | Headered pumps may be a system between equipment and loads. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Plant area. |
| 5.1.19.2 | Each system has a SystemOK flag, TRUE or FALSE. | FULL | alarm / ahu.system_ok |  |
| 5.1.19.3.a | SystemOK TRUE requires the system proven ON. | FULL | alarm / system_ok page |  |
| 5.1.19.3.b | SystemOK TRUE requires achieving temperature/pressure setpoints for at least 5 minutes. | PARTIAL | alarm / ach (DOM 300 s) | Tolerances are not defined by the standard; eps_SAT 1 K and eps_DSP 25 Pa (Table 5.16.14.7) used. |
| 5.1.19.3.c | SystemOK TRUE requires the system ready and able to serve its load. | FULL | alarm / inhibit flags | No inhibiting alarm active. |
| 5.1.19.4 | SystemOK FALSE while starting up or when enough components are unavailable. | FULL | alarm / DOM and inhibit flags |  |
| 5.1.19.4.a | Level 1-3 component alarms inhibit SystemOK by default; Level 4 do not. | FULL | alarm / par inh_* defaults |  |
| 5.1.19.4.b | Operator chooses which component alarms inhibit SystemOK. | FULL | alarm / par inh_* (BV) |  |
| 5.1.19.5 | Suppress alarms of load components when the serving source system is not OK. | PARTIAL | afdd / hier gates; ahu.system_ok published | AHU-side gating covers the AFDD temperature faults only; other AHU alarms are not temperature alarms of a load. |
| 5.1.19.5.a | Cooling-water system not OK suppresses only high-temperature alarms of its loads. | PARTIAL | afdd / FC#12, FC#13 gated by chw.system_ok | Classification of FC#12/#13 as high-temperature alarms is an interpretation. |
| 5.1.19.5.b | Heating-water system not OK suppresses only low-temperature alarms of its loads. | PARTIAL | afdd / FC#5, FC#7 gated by hw.system_ok | Classification of FC#5/#7 as low-temperature alarms is an interpretation. |
| 5.1.19.5.c | Air-side system not OK suppresses all alarms from its loads. | FULL | alarm / ahu.system_ok output | Output provided; suppression inside the VAV zone programs is the zone area's. [Integration] ahu.system_ok is read by every zone alarm program and VAV alarm program of the assembled system; tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19 (AHU not OK suppresses the zone alarms). |
| 5.1.19.6 | Hierarchical suppression cascades through multiple load/source levels. | PARTIAL | alarm, afdd | Cascade exists only through the published SystemOK flags (plants -> AHU -> zones). |
| 5.1.19.7.a | Life safety and Level 1 alarms are never suppressed by this logic. | FULL | cond_alarm / level 1 skips maintenance gate | No Level 1 alarm here. |
| 5.1.19.7.b | Failure-to-start alarms are never suppressed. | FULL | alarm / a_fan_start, a_rf_start, a_rlf*_start never_supp | Hierarchical gate absent; maintenance mode (5.1.12.2.a) still applies. |
| 5.1.19.7.c | Failure-to-stop/hand alarms are never suppressed. | FULL | alarm / a_fan_stop never_supp |  |

## 5.16.2 SAT loop mapping: damper legs (p.112-114)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.2.3 | SAT loop output sequences heating coil, OA damper, return damper and cooling coil per Figure 5.16.2.3. | FULL | map / damper_legs, outputs (coil legs in ahu_a) | Coil legs and the loop are ahu_a's; this area supplies the damper legs between ahu.sat_x1 and ahu.sat_x2. |
| 5.16.2.3.a.1 | Return-fan units: MaxRA-P modulated to control minimum outdoor air volume. | FULL | minoa / maxra_p -> map / ret_a |  |
| 5.16.2.3.b.1 | Relief units: economizer MinOA-P and/or MaxRA-P modulated to control minimum OA. | FULL | minoa / minoa_p, maxra_p |  |
| 5.16.2.3.b.2 | Separate min OA damper: MinOA-P is 0 %, MaxRA-P modulated. | FULL | minoa / minoa_p = 0 when oa_ctl 1 or 2 |  |
| 5.16.2.3.b.3 | Common damper: MaxRA-P and MinOA-P modulated; MaxOA-P limited during min OA control. | FULL | minoa / outputs page (maxoa_p) |  |
| 5.16.2.3.c | Transition points are representative; separate gains per section or adjust the thresholds. | FULL | map / pars eco_end_frac, ret_start_rel, ret_start_rf; ahu_a X1, X2 | Defaults 0.68 / 0.5 / 0 read from the figure geometry; thresholds adjustable (the allowed alternative). |
| Fig. 5.16.2.3-1 | Relief unit map: economizer rises from MinOA-P, return falls from MaxRA-P, sequenced not complementary. | FULL | map / damper_legs |  |
| Fig. 5.16.2.3-2 | Return fan, airflow tracking: economizer open, return falls, relief/exhaust inverse to return. | FULL | map + bp / exhaust = 100 - return |  |
| Fig. 5.16.2.3-3 | Return fan, direct building pressure: economizer open, return falls. | FULL | map / damper_legs | Exhaust from the building-pressure loop (5.16.10). |

## 5.16.3 Minimum outdoor airflow setpoints (p.115-116)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.3 (selection) | Engineer selects ASHRAE 62.1 or California Title 24 ventilation logic. | FULL | vent / par vent_t24 | Both implemented; runtime switch. |
| 5.16.3.1.a | Zone outdoor air requirement Voz per 5.2.1.3. | FULL | vent / zone slot input Voz | Computed by the zone programs. |
| 5.16.3.1.b | DesVou and DesVot design setpoints per 3.1.4.2.a. | FULL | vent / pars |  |
| 5.16.3.1.c | Vou recalculated continuously from adjusted Vbz-A*, Vbz-P* of the zones served. | FULL | vent / std62_1 page | Zone slots nz = 8 per generated program (build parameter). |
| 5.16.3.1.c.1 | Vou = MIN(DesVou, sum Vbz-A* + sum Vbz-P*) over zones in Occupied Mode. | FULL | vent / vou |  |
| 5.16.3.1.d | Vps = sum of Vpz measured by VAV boxes, Occupied-Mode zones. | FULL | vent / vps (ahu.vps_occ) |  |
| 5.16.3.1.e | Zone primary OA fraction Zpz = Voz / Vpz for each occupied zone. | FULL | vent / zpz | Divisor guarded at 0.1 L/s (implementation). |
| 5.16.3.1.f | Zp = max(Zpz). | FULL | vent / zp |  |
| 5.16.3.1.g | System ventilation efficiency Ev = 1 + Vou/Vps - Zp. | FULL | vent / ev (ahu.ev) | Vps guarded at 0.1 L/s. |
| 5.16.3.1.h | MinOAsp = MIN(Vou/Ev, DesVot). | FULL | vent / vsp62 | Ev floored at 0.05 to avoid division by zero (implementation). |
| 5.16.3.2.a | Zone-Abs-OA-min and Zone-Des-OA-min per 5.2.1.4. | FULL | vent / zone slot inputs |  |
| 5.16.3.2.b | AbsMinOA and DesMinOA per 3.1.4.2.b. | FULL | vent / pars |  |
| 5.16.3.2.c | Effective AbsMinOA*/DesMinOA* recalculated continuously by zone mode. | FULL | vent / title24 page |  |
| 5.16.3.2.c.1 | AbsMinOA* = sum Zone-Abs-OA-min of Occupied zones, capped at AbsMinOA. | FULL | vent / absz |  |
| 5.16.3.2.c.2 | DesMinOA* = sum Zone-Des-OA-min of Occupied zones, capped at DesMinOA. | FULL | vent / desz |  |
| 5.16.3 (DCV note) | DCV supported in all three min OA options, Title 24 only. | FULL | vent / co2 reset in title24 page |  |

## 5.16.4 Separate minimum OA damper, DP control (p.117-120)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.4 (selection) | Select 62.1 (5.16.4.1) or Title 24 (5.16.4.2) DP setpoint logic. | FULL | vent / vent_t24 |  |
| 5.16.4.1.a | Design OA DP setpoints per 3.2.1.3.a. | FULL | vent / par desmindp |  |
| 5.16.4.1.b | Current outdoor air setpoint MinOAsp per 5.16.3.1. | FULL | vent / minoa_sp |  |
| 5.16.4.1.c | MinDPsp = DesMinDP x (MinOAsp/DesVot)^2. | FULL | vent / dp62 |  |
| 5.16.4.2.a | Design OA DP setpoints per 3.2.1.3.b. | FULL | vent / pars |  |
| 5.16.4.2.b | AbsMinOA* and DesMinOA* per 5.16.3.2. | FULL | vent / absz, desz |  |
| 5.16.4.2.c | See zone CO2 control logic under terminal unit sequences. | FULL | vent / zone CO2 loop slot inputs | Zone program supplies the loop signals. |
| 5.16.4.2.d | AbsDPsp* = AbsMinDP (AbsMinOA*/AbsMinOA)^2; DesDPsp* likewise. | FULL | vent / absdpst, desdpst |  |
| 5.16.4.2.e | MinDPsp reset by highest zone CO2 loop: AbsDPsp* at 50 % to DesDPsp* at 100 %. | FULL | vent / dp24 | Clamped to 50..100 %. |
| 5.16.4.2.f | MinOAsp reset by highest zone CO2 loop: AbsMinOA* at 50 % to DesMinOA* at 100 %. | FULL | vent / vsp24 |  |
| 5.16.4.3 | Open min OA damper when fan proven ON, Occupied and MinDPsp > 0; closed otherwise. | FULL | minoa / open page; map / minoa_damper |  |
| 5.16.4.4 (selection) | Select return-fan (a) or relief damper/fan (b) logic. | FULL | minoa / bp_method (3,4 = return fan) |  |
| 5.16.4.4.a.1 | Return fan: MRA-P scales 95 % at 100 % fan speed to 20 % at minimum speed; 100 % when not calculated. | FULL | minoa / mra_p | Speed clamped between minimum and 100 %. |
| 5.16.4.4.a.2.i | Enable min OA control when Occupied and high limit exceeded for 10 minutes. | FULL | minoa / enable page, ci |  |
| 5.16.4.4.a.2.ii | Enable when Occupied, min damper open and return damper > MRA-P for 10 minutes. | FULL | minoa / cii | Return damper position = commanded position (ahu.ret_damper). |
| 5.16.4.4.a.3.i | On enable fully open the return air damper. | FULL | minoa mc_ret_open -> map / ret_b |  |
| 5.16.4.4.a.3.ii | Wait 15 seconds, then close the economizer damper. | FULL | minoa / te DOM 15 s -> map / eco_b | Sequential-wait reading: 15 s after enable. |
| 5.16.4.4.a.3.iii | Wait 3 minutes, then release the return damper to the SAT loop; economizer stays closed. | PARTIAL | minoa / tr DOM 180 s after te | Ambiguous start of the 3 minutes; taken as after step ii (total 3 min 15 s from enable). Interpretation: the 3 minutes are timed after step ii (total 3 min 15 s from enable); the standard does not say whether they run from enable. |
| 5.16.4.4.a.3.iv | Modulate MaxRA-P 100 % to 0 % to hold MinDPsp across the min OA damper. | FULL | minoa / mloop | Direct-acting loop, gains are placeholders. |
| 5.16.4.4.a.4.i | Disable condition: economizer high limit not exceeded (10 minutes). | FULL | minoa / dis_c, dis10 |  |
| 5.16.4.4.a.4.ii | Disable condition: min damper closed or return damper 10 % below MRA-P. | FULL | minoa / ret_low | '10 % below' implemented as strictly less than MRA-P - 10 points. |
| 5.16.4.4.a.5.i | When disabled the economizer damper is fully opened. | FULL | map / eco_rf |  |
| 5.16.4.4.a.5.ii | When disabled MaxRA-P is 100 %. | FULL | minoa / maxra_p |  |
| 5.16.4.4.a.5.iii | When disabled economizer and return dampers follow the SAT loop. | FULL | map / damper_legs |  |
| 5.16.4.4.b.1 | Relief: MOA-P scales 5 % at 100 % speed to 80 % at minimum speed; 0 % when not calculated. | FULL | minoa / moa_p |  |
| 5.16.4.4.b.2 | Relief: MRA-P scales 95 % to 20 %; 100 % when not calculated. | FULL | minoa / mra_p |  |
| 5.16.4.4.b.3.i | Relief: enable when Occupied and high limit exceeded for 10 minutes. | FULL | minoa / ci |  |
| 5.16.4.4.b.3.ii | Relief: enable when min damper open and economizer damper < MOA-P for 10 minutes. | FULL | minoa / cii (eco_lo) |  |
| 5.16.4.4.b.4.i | Relief: fully open the return air damper. | FULL | minoa mc_ret_open |  |
| 5.16.4.4.b.4.ii | Relief: wait 15 seconds, then close the economizer damper. | FULL | minoa te |  |
| 5.16.4.4.b.4.iii | Relief: wait 3 minutes, then release the return damper; economizer stays closed. | PARTIAL | minoa tr | Same sequential-wait remark. |
| 5.16.4.4.b.4.iv | Relief: modulate MaxRA-P 100 % to 0 % to hold MinDPsp. | FULL | minoa mloop |  |
| 5.16.4.4.b.5.i | Relief: disable after 10 minutes with high limit not exceeded. | FULL | minoa dis10 |  |
| 5.16.4.4.b.5.ii | Relief: disable condition min damper closed or return damper 10 % below MRA-P. | FULL | minoa ret_low |  |
| 5.16.4.4.b.6.i | Relief: on disable MaxRA-P is 100 %. | FULL | minoa maxra_p |  |
| 5.16.4.4.b.6.ii | Relief: on disable economizer and return follow the SAT loop. | FULL | map |  |

## 5.16.5 Separate minimum OA damper, airflow measurement (p.120-123)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.5 (selection) | Select 62.1 (5.16.5.1) or Title 24 (5.16.5.2) outdoor airflow setpoint. | FULL | vent / vent_t24 |  |
| 5.16.5.1.a | MinOAsp per 5.16.3.1. | FULL | vent / minoa_sp |  |
| 5.16.5.2.a | AbsMinOA*, DesMinOA* per 5.16.3.2. | FULL | vent |  |
| 5.16.5.2.b | See zone CO2 control logic under terminal unit sequences. | FULL | vent / co2 slot inputs |  |
| 5.16.5.2.c | MinOAsp reset by highest zone CO2 loop, AbsMinOA* at 50 % to DesMinOA* at 100 %. | FULL | vent / vsp24 |  |
| 5.16.5.3 | Open min OA damper when fan proven ON, Occupied and MinOAsp > 0; closed otherwise. | FULL | minoa / open page |  |
| 5.16.5.4.a.1 | Return fan: MRA-P 95 % -> 20 % by fan speed, calculated when MinOAsp > 0. | FULL | minoa / mra_p |  |
| 5.16.5.4.a.2.i | Enable: Occupied and high limit exceeded 10 minutes. | FULL | minoa / ci |  |
| 5.16.5.4.a.2.ii | Enable: min damper open and return damper > MRA-P for 10 minutes. | FULL | minoa / cii |  |
| 5.16.5.4.a.3.i | Fully open the return air damper. | FULL | minoa mc_ret_open |  |
| 5.16.5.4.a.3.ii | Wait 15 seconds, then close the economizer damper. | FULL | minoa te |  |
| 5.16.5.4.a.3.iii | Wait 3 minutes, then release the return damper to the SAT loop. | PARTIAL | minoa tr | Same sequential-wait remark. |
| 5.16.5.4.a.3.iv | Modulate MaxRA-P 100 % to 0 % to hold airflow across the min OA damper at MinOAsp. | FULL | minoa mloop (PV = oa_flow) |  |
| 5.16.5.4.a.4.i | Disable condition i: printed 'high limit conditions are exceeded'. | PARTIAL | minoa / dis_c uses NOT exceeded | Apparent erratum: 5.16.4.4.a.4.i and 5.16.5.4.b.5.i say 'not exceeded'; implemented as not exceeded (the printed text would disable while enabling). |
| 5.16.5.4.a.4.ii | Disable condition ii: min damper closed or return damper 10 % below MRA-P. | FULL | minoa ret_low |  |
| 5.16.5.4.a.5.i | On disable economizer damper fully opened. | FULL | map eco_rf |  |
| 5.16.5.4.a.5.ii | On disable MaxRA-P is 100 %. | FULL | minoa |  |
| 5.16.5.4.a.5.iii | On disable damper positions follow the SAT loop. | FULL | map |  |
| 5.16.5.4.b.1 | Relief: MOA-P 5 % -> 80 % by fan speed; 0 % when not calculated. | FULL | minoa / moa_p |  |
| 5.16.5.4.b.2 | Relief: MRA-P 95 % -> 20 % by fan speed; 100 % when not calculated. | FULL | minoa / mra_p |  |
| 5.16.5.4.b.3.i | Relief: enable on high limit exceeded 10 minutes. | FULL | minoa ci |  |
| 5.16.5.4.b.3.ii | Relief: enable on min damper open and economizer < MOA-P for 10 minutes. | FULL | minoa cii |  |
| 5.16.5.4.b.4.i | Relief: fully open return damper. | FULL | minoa mc_ret_open |  |
| 5.16.5.4.b.4.ii | Relief: wait 15 seconds, close economizer damper. | FULL | minoa te |  |
| 5.16.5.4.b.4.iii | Relief: wait 3 minutes, release return damper. | PARTIAL | minoa tr | Same sequential-wait interpretation (3 min after the 15 s step). |
| 5.16.5.4.b.4.iv | Relief: modulate MaxRA-P to hold airflow at MinOAsp. | FULL | minoa mloop |  |
| 5.16.5.4.b.5.i | Relief: disable when high limit not exceeded for 10 minutes. | FULL | minoa dis10 |  |
| 5.16.5.4.b.5.ii | Relief: disable condition min damper closed or return 10 % below MRA-P. | FULL | minoa ret_low |  |
| 5.16.5.4.b.6.i | Relief: on disable MaxRA-P is 100 %. | FULL | minoa |  |
| 5.16.5.4.b.6.ii | Relief: on disable dampers follow the SAT loop. | FULL | map |  |

## 5.16.6 Single common damper, airflow measurement (p.123-125)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.6 (selection) | Select 62.1 or Title 24 outdoor airflow setpoint for the common-damper option. | FULL | vent / vent_t24 |  |
| 5.16.6.1.a | MinOAsp per 5.16.3.1. | FULL | vent |  |
| 5.16.6.2.a | AbsMinOA*, DesMinOA* per 5.16.3.2. | FULL | vent |  |
| 5.16.6.2.b | See zone CO2 control logic under terminal unit sequences. | FULL | vent co2 inputs |  |
| 5.16.6.2.c | MinOAsp reset by highest zone CO2 loop, AbsMinOA* at 50 % to DesMinOA* at 100 %. | FULL | vent vsp24 |  |
| 5.16.6.3.a | Min OA loop enabled with fan proven ON and Occupied; disabled with output zero otherwise. | PARTIAL | minoa / en6, loop l6rf, l6rl | Relief unit: output 0 when disabled. Return-fan unit: loop starts at 100 % (MaxRA-P = 100 %) because a literal 0 % output would close the return damper in non-occupied modes. |
| 5.16.6.3.b.1 | Return fan: direct-acting loop holds MinOAsp, output mapped to MaxRA-P. | FULL | minoa / l6rf -> maxra_p |  |
| 5.16.6.3.b.2 | Return fan: high limit exceeded 10 minutes while Occupied: return damper modulated directly to hold MinOAsp; economizer stays open. | FULL | minoa dc latch, mc_ret_direct; map |  |
| 5.16.6.3.b.3 | Return fan: release after 10 minutes not exceeded or not Occupied; return limited by MaxRA-P. | FULL | minoa / c10, dc reset |  |
| 5.16.6.3.c.1 | Relief: reverse-acting loop output mapped to MinOA-P and MaxRA-P per Figure 5.16.6.3. | FULL | minoa / l6rl, minoa_rl, maxra_rl | Figure points tested (0/25/50/75/100 %). |
| 5.16.6.3.c.2.i | Relief: high limit 10 minutes: fully open the return air damper. | FULL | minoa mc_ret_open |  |
| 5.16.6.3.c.2.ii | Relief: wait 15 seconds then set MaxOA-P equal to MinOA-P. | FULL | minoa / t15c -> maxoa_p |  |
| 5.16.6.3.c.2.iii | Relief: wait 3 minutes then modulate return damper to hold MinOAsp (return = MaxRA-P). | FULL | minoa / t3c -> mc_ret_direct |  |
| 5.16.6.3.c.3 | Relief: release after 10 minutes not exceeded or not Occupied; MaxOA-P = 100 %. | FULL | minoa / c10, dc reset |  |

## 5.16.7-5.16.8 Return/relief selection and relief dampers without fans (p.126)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.7 | Engineer selects relief damper, relief fan, return fan (pressure or tracking) or barometric only. | FULL | bp / par ahu.bp_method 0-4 | Runtime switch; building pressure sensor needed for 1-3. |
| 5.16.8.1 | Relief dampers enabled with supply fan proven ON, disabled otherwise. | FULL | bp / en_loop (method 1) |  |
| 5.16.8.2 | P-only loop modulates relief dampers to hold 12 Pa; damper closed when disabled. | FULL | bp / pressure_loop, relief_damper | Kp 5 %/Pa and bias 0 % are placeholders (not in the standard). |

## 5.16.9 Relief-fan control (p.126-128)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.9.1 | Pressure Zone Group assignments per 3.1.4.5. | PARTIAL | bp | One pressure zone per AHU program set. |
| 5.16.9.2 | Relief fans lead/lag alternated per 5.1.15.3. | PARTIAL | bp / lead_b | Exactly 2 relief fans. |
| 5.16.9.3 | All operating relief fans of a pressure zone run as one system, same speed, same loop, even across AHUs. | PARTIAL | bp / single speed signal rlf_speed | Same speed within this AHU's fans; fans of other AHUs in the pressure zone are not combined. |
| 5.16.9.4 | Relief fan enabled when its supply fan is proven ON, disabled otherwise. | FULL | bp / en9 |  |
| 5.16.9.5 | Building pressure time-averaged, sliding 5-minute window, 15 second sampling. | FULL | bp / pressure_average (20-sample shift register) | Sample period is 15 s plus one scan (about 15.2 s on the Proton). |
| 5.16.9.5.a | Multiple sensors: each averaged, highest used. | FULL | bp / bp1, bp2 windows, MAX | Two sensors. Limit: two sensors only (bp1, bp2; bp2 is a copy of bp1 when use_bp2 = 0), not an arbitrary number. |
| 5.16.9.6 | Single P-only loop per pressure zone holds 12 Pa, 0-100 %; enabled with any supply fan ON, zero otherwise. | PARTIAL | bp / pressure_loop | Placeholder gains. Enabled by this AHU's supply fan only; 'any supply fan within the pressure zone' (multi-AHU zone) is not represented, as in 5.16.9.3 and 5.16.10.5. |
| 5.16.9.7 | One speed signal to all operating fans = loop signal, not below minimum speed; dampers open only with the fan except Stage 0. | FULL | bp / spd9, damper logic |  |
| 5.16.9.7.a | Stage 0: barometric relief; open dampers above 5 % output, close after 5 minutes at 0 %. | FULL | bp / s0_lat |  |
| 5.16.9.7.b | Stage up: loop above minimum speed + 15 %, timer; start next fan each 7 minutes; timer reset and frozen below. | PARTIAL | bp / up_pt DOM 420 s | Two fans. |
| 5.16.9.7.b.1 | Common inlet plenum: stage 0 to 1 closes dampers of non-operating fans. | FULL | bp / par shared_plenum = 1 |  |
| 5.16.9.7.b.2 | No common plenum: non-operating fans' dampers stay open while the supply fan is proven. | FULL | bp / par shared_plenum = 0 | Read as: stay open at stages above 0. |
| 5.16.9.7.c | Stage down: loop below minimum speed; each 5 minutes shut off lag fan; frozen when above or all off. | PARTIAL | bp / dn_pt DOM 300 s | Two fans. |
| 5.16.9.8 | Fan in Level 2 alarm with status OFF: discharge damper closed above Stage 0. | FULL | bp / damper outputs, alarm / rlf_alarm | Fan alarm per 5.16.13.2 rule applied to relief fans. |

## 5.16.10 Return fan, direct building pressure (p.128-129)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.10.1 | Pressure Zone Group assignments per 3.1.4.5. | PARTIAL | bp | One pressure zone per AHU program set. |
| 5.16.10.2 | Return fan operates whenever the supply fan is proven ON. | FULL | bp / rf_cmd |  |
| 5.16.10.3 | Return fans controlled to hold return-fan discharge static pressure at setpoint. | FULL | bp / rf3 | PI loop, placeholder gains. |
| 5.16.10.4 | Building pressure time-averaged, sliding 5-minute window, 15 second sampling. | FULL | bp / pressure_average | Same 15 s + one scan remark. |
| 5.16.10.4.a | Multiple sensors: highest averaged value used. | FULL | bp / MAX | Same two-sensor limit. |
| 5.16.10.4 (note) | Building pressure loop closed-loop response at most 1/5 of the return-fan loop's. | PARTIAL | bp / kp_b vs kp_rf | Tuning criterion; checked at commissioning, not enforced in logic. |
| 5.16.10.5 | Single P-only loop holds 12 Pa; enabled with supply and return fans ON and min OA damper open; exhaust closed else. | PARTIAL | bp / en_loop (method 3) | Single AHU: setpoints of several AHUs in one pressure zone are not sequenced together. |
| 5.16.10.5.a | 0 to 50 % loop output modulates exhaust dampers 0 to 100 % open. | FULL | bp / ex_m3 |  |
| 5.16.10.5.b | 51 to 100 % output resets return-fan DP setpoint RFDSPmin at 50 % to RFDSPmax at 100 %. | FULL | bp / rfdsp_sp |  |

## 5.16.11 Return fan, airflow tracking (p.130)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.11.1 | Return fan operates whenever the supply fan is proven ON. | FULL | bp / rf_cmd |  |
| 5.16.11.2 | Active differential S-R-DIFF* = S-R-DIFF scaled by occupied-zone fraction of breathing-zone OA. | FULL | bp / srdx; vent / frac_a, frac_v | Zero when no zone is Occupied. |
| 5.16.11.2.a | 62.1: fraction = sum Vbz-A of Occupied zones / sum Vbz-A of all zones. | FULL | vent / frac_a |  |
| 5.16.11.2.b | Title 24: fraction = sum Varea-min of Occupied zones / sum of all zones. | FULL | vent / frac_v |  |
| 5.16.11.3 | Return fan speed holds return airflow = supply airflow less S-R-DIFF* (total supply of shared-return AHUs). | PARTIAL | bp / rf4 | Single AHU; shared return fan of dual-fan dual-duct units is out of scope. |
| 5.16.11.4 | Supply fan limited by reverse-acting P-only loop, setpoint Vrf-max + S-R-DIFF*, output = maximum speed. | FULL | bp / smax, sf_speed_lim | VFD AO must be bound to ahu.sf_speed_lim (interfaces/ahu_b.md). P-only bias taken as 100 % (output = 100 + Kp (sp - pv), clamped 0-100); the standard does not state a bias. |
| 5.16.11.5 | Relief/exhaust dampers enabled with supply and return fans ON; modulate inverse of the return damper. | FULL | bp / ex_m4 |  |

## 5.16.12 Freeze protection (p.130-132)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.12.1 | SAT < 4.4 C 5 min: two HW requests, OA damper to minimum, coil holds 6 C; exit above 7 C 5 min. | FULL | freeze / stage1; map / econ_off; req | 'OA damper to minimum' implemented as the economizer lockout; min OA damper unchanged. Return-fan units (methods 3/4): economizer is overridden to MinOA-P under stage 1 (map / eco_dis); relief units: economizer held at minimum. Tested: test_freeze1_return_fan_overrides_oa_to_minimum_5_16_12_1. |
| 5.16.12.2 | SAT < 3.3 C for 5 min: close economizer and min OA dampers 1 hour, Level 3 alarm; then resume and re-enter stage 1. | FULL | freeze / stage2; map; alarm / a_frz2 | Re-entry to stage 2 needs a fresh 5 minutes below 3.3 C. |
| 5.16.12.2.a | If SAT rises above 7 C with minimum ventilation, remain in stage 1 for 5 minutes then resume normal. | FULL | freeze / stage1 exit |  |
| 5.16.12.3 | Freeze-stat, SAT < 3.3 C 15 min or < 1 C 5 min: fans off, OA closed, CHW 100 %, HW requests, Level 2. | PARTIAL | freeze / stage3; map; alarm / a_frz3 | Pump energise is a signal (ahu.frz_chw) for the CHW plant program; everything else in this AHU. |
| 5.16.12.3.a | Temperature-triggered shutdown stays until software reset; no software reset for a physical freeze-stat. | FULL | freeze / s3_lat, fz_stat |  |

## 5.16.13 Alarms (p.132)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.13.1 | Maintenance interval: fan run more than 1500 hours: Level 4; interval resets on acknowledge. | FULL | alarm / maintenance_interval |  |
| 5.16.13.2 | Fan alarm: status differs from command for 15 seconds. | FULL | alarm / fan_alarms | Also applied to return and relief fans. |
| 5.16.13.2.a | Commanded on, status off: Level 2. | FULL | alarm / a_fan_start |  |
| 5.16.13.2.b | Commanded off, status on: Level 4. | FULL | alarm / a_fan_stop |  |
| 5.16.13.3 | Filter DP > larger of alarm limit or 12.5 Pa for 10 min above 20 % airflow: Level 4; limit DP100 x^1.4. | PARTIAL | alarm / filter page | x^1.4 is a piecewise-linear fit (no power block): exact at the 0.05 breakpoints, < 0.5 % error between. |
| 5.16.13.4 | Building pressure above 25 Pa for 5 minutes: Level 3. | FULL | alarm / a_bp_hi | Uses the 5-minute averaged pressure; only with a pressure sensor method (1-3). |
| 5.16.13.5 | Building pressure below 0 Pa for 5 minutes: Level 4. | FULL | alarm / a_bp_lo |  |

## 5.16.14 Automatic fault detection and diagnostics (p.132-143)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.14.1 | AFDD conditions evaluated continuously and separately for each operating AHU. | FULL | afdd (one program per AHU) |  |
| 5.16.14.2.a | Return-fan units: operating state from HC, CC and return damper per Table 5.16.14.2. | FULL | afdd / operating_state |  |
| 5.16.14.3.a | Relief with separate min OA damper: operating state from HC, CC and economizer damper per Table 5.16.14.3. | FULL | afdd / operating_state |  |
| 5.16.14.4.a | Relief with single common damper: operating state per Table 5.16.14.4. | FULL | afdd / operating_state | '=' on commanded positions uses a 0.1 % tolerance parameter. |
| 5.16.14.5.a | Point available to AFDD: SAT. | FULL | afdd / ahu.sat |  |
| 5.16.14.5.b | Point: MAT. | FULL | afdd / ahu.mat |  |
| 5.16.14.5.c | Point: RAT. | FULL | afdd / ahu.rat |  |
| 5.16.14.5.d | Point: OAT. | FULL | afdd / site.oat |  |
| 5.16.14.5.e | Point: DSP. | FULL | afdd / ahu.dsp |  |
| 5.16.14.5.f | Point: SATSP. | FULL | afdd / ahu.sat_sp |  |
| 5.16.14.5.g | Point: DSPSP. | FULL | afdd / ahu.dsp_sp |  |
| 5.16.14.5.h | Point: heating-coil valve command HC. | FULL | afdd / ahu.hw_valve |  |
| 5.16.14.5.i | Point: cooling-coil valve command CC. | FULL | afdd / ahu.chw_valve |  |
| 5.16.14.5.j | Point: fan speed command FS. | FULL | afdd / ahu.sf_speed |  |
| 5.16.14.5.k | Point: CCET (MAT or dedicated sensor). | FULL | afdd / sep_sensors, ahu.ccet |  |
| 5.16.14.5.l | Point: CCLT (SAT or dedicated sensor). | FULL | afdd / ahu.cclt |  |
| 5.16.14.5.m | Point: HCET (MAT or dedicated sensor). | FULL | afdd / ahu.hcet |  |
| 5.16.14.5.n | Point: HCLT (SAT or dedicated sensor). | FULL | afdd / ahu.hclt |  |
| 5.16.14.6.a | Five-minute rolling averages, 1-minute sampling; operator can adjust window and sampling period per point. | PARTIAL | afdd / averages page (5-sample shift register) | Sampling period adjustable per point (par per_*); window fixed at 5 samples (period x 5). |
| 5.16.14.6.a.1 | SATavg. | FULL | afdd / av_sat |  |
| 5.16.14.6.a.2 | MATavg. | FULL | afdd / av_mat |  |
| 5.16.14.6.a.3 | RATavg. | FULL | afdd / av_rat |  |
| 5.16.14.6.a.4 | OATavg. | FULL | afdd / av_oat |  |
| 5.16.14.6.a.5 | DSPavg. | FULL | afdd / av_dsp |  |
| 5.16.14.6.a.6 | CCETavg. | FULL | afdd / av_ccet |  |
| 5.16.14.6.a.7 | CCLTavg. | FULL | afdd / av_cclt |  |
| 5.16.14.6.a.8 | HCETavg. | FULL | afdd / av_hcet |  |
| 5.16.14.6.a.9 | HCLTavg. | FULL | afdd / av_hclt |  |
| 5.16.14.6.b | %OA = (MAT - RAT)/(OAT - RAT), or per airflow measurement station if available. | FULL | afdd / oa_fraction (par use_afms) | Uses the averaged temperatures; denominator guarded at 0.01 K. |
| 5.16.14.6.c | %OAmin = MinOAsp divided by actual total airflow. | FULL | afdd / pct_min | Total airflow = ahu.vps. |
| 5.16.14.6.d | OS = number of operating-state changes in the previous 60 minutes (moving window). | FULL | afdd / os_changes (59 one-minute bins + current) |  |
| 5.16.14.7 | Internal variables defined per AHU, all operator-adjustable, initial values per Table 5.16.14.7. | FULL | afdd / pars |  |
| Table 5.16.14.7 TSF | TSF, temperature rise across supply fan: 1 C. | FULL | afdd / par tsf |  |
| Table 5.16.14.7 TMIN | TMIN, minimum |OAT-RAT| to evaluate FC#6: 6 C. | FULL | afdd / par tmin |  |
| Table 5.16.14.7 eSAT | SAT sensor error threshold 1 C. | FULL | afdd / par e_sat |  |
| Table 5.16.14.7 eRAT | RAT sensor error threshold 1 C. | FULL | afdd / par e_rat |  |
| Table 5.16.14.7 eMAT | MAT sensor error threshold 3 C. | FULL | afdd / par e_mat |  |
| Table 5.16.14.7 eOAT | OAT sensor error threshold 1 C local sensor, 3 C global sensor. | FULL | afdd / par e_oat | Default 1 C (local sensor); set 3 for a global sensor. |
| Table 5.16.14.7 eF | Airflow error threshold 30 %. | FULL | afdd / par e_f |  |
| Table 5.16.14.7 eVFDSPD | VFD speed error threshold 5 %. | FULL | afdd / par e_vfd |  |
| Table 5.16.14.7 eDSP | Duct static pressure error threshold 25 Pa. | FULL | afdd / par e_dsp |  |
| Table 5.16.14.7 eCCET | Cooling-coil entering sensor error: equals eMAT or dedicated sensor error. | FULL | afdd / par e_ccet | Default 3 C = eMAT. |
| Table 5.16.14.7 eCCLT | Cooling-coil leaving sensor error: equals eSAT or dedicated. | FULL | afdd / par e_cclt | Default 1 C = eSAT. |
| Table 5.16.14.7 eHCET | Heating-coil entering sensor error: equals eMAT or dedicated. | FULL | afdd / par e_hcet |  |
| Table 5.16.14.7 eHCLT | Heating-coil leaving sensor error: equals eSAT or dedicated. | FULL | afdd / par e_hclt |  |
| Table 5.16.14.7 OSMAX | Maximum operating-state changes in 60 minutes: 7. | FULL | afdd / par os_max |  |
| Table 5.16.14.7 ModeDelay | ModeDelay: 30 minutes. | FULL | afdd / par mode_delay |  |
| Table 5.16.14.7 AlarmDelay | AlarmDelay: 30 minutes. | FULL | afdd / par alarm_delay |  |
| Table 5.16.14.7 TestModeDelay | TestModeDelay: 120 minutes. | FULL | afdd / par test_delay |  |
| 5.16.14.8 (Title 24) | To detect the Title 24 120.2(i)7 economizer faults use FC#2, #3 and #5 through #13 at a minimum. | FULL | afdd / all 15 fault conditions generated | Informational: all FCs are generated, so the minimum set is covered. |
| 5.16.14.8 | Fault conditions evaluated per operating state; TRUE equation means the fault exists. | FULL | afdd / fault_conditions page | 260 random scenarios agree with the reference model. |
| FC#1 | DSPavg < DSPSP - eDSP and VFDSPD >= 99 % - eVFDSPD. | FULL | afdd / c[1] | Fan speed is the present command, not an average. |
| FC#2 | MATavg + eMAT < min(RATavg - eRAT, OATavg - eOAT); omit without MAT sensor. | FULL | afdd / c[2], par has_mat |  |
| FC#3 | MATavg - eMAT > max(RATavg + eRAT, OATavg + eOAT); omit without MAT sensor. | FULL | afdd / c[3] |  |
| FC#4 | OS changes > OSMAX. | FULL | afdd / c[4] |  |
| FC#5 | SATavg + eSAT <= MATavg - eMAT + TSF; omit without MAT sensor. | FULL | afdd / c[5] | Inclusive comparison via Within. |
| FC#6 | |RATavg - OATavg| >= TMIN and |%OA - %OAmin| > eF. | FULL | afdd / c[6] |  |
| FC#7 | SATavg < SATSP - eSAT and HC >= 99 %; omit without heating coil. | FULL | afdd / c[7], ahu.has_htg |  |
| FC#8 | |SATavg - TSF - MATavg| > sqrt(eSAT^2 + eMAT^2); omit without MAT sensor. | FULL | afdd / c[8], sqrt_nr | Square root by 6 Newton iterations (accuracy > 1e-9 for these ranges). |
| FC#9 | OATavg - eOAT > SATSP - TSF + eSAT. | FULL | afdd / c[9] |  |
| FC#10 | |MATavg - OATavg| > sqrt(eMAT^2 + eOAT^2); omit without MAT sensor. | FULL | afdd / c[10] |  |
| FC#11 | OATavg + eOAT < SATSP - TSF - eSAT. | FULL | afdd / c[11] |  |
| FC#12 | SATavg - eSAT - TSF >= MATavg + eMAT; omit without MAT sensor. | FULL | afdd / c[12] |  |
| FC#13 | SATavg > SATSP + eSAT and CC >= 99 %. | FULL | afdd / c[13] |  |
| FC#14 | CCETavg - CCLTavg >= sqrt(eCCET^2 + eCCLT^2) + TSF*. | FULL | afdd / c[14], par fan_heat_cc | TSF* inclusion selectable (footnote). |
| FC#15 | HCLTavg - HCETavg >= sqrt(eHCET^2 + eHCLT^2) + TSF*. | FULL | afdd / c[15], par fan_heat_hc |  |
| 5.16.14.9.a | OS#1 evaluates FC#1-#7 and FC#14. | FULL | afdd / APPLIES per FC |  |
| 5.16.14.9.b | OS#2 evaluates FC#1-#4, #8, #9, #12, #14, #15. | FULL | afdd / any_of(os) |  |
| 5.16.14.9.c | OS#3 evaluates FC#1-#4, #10-#13, #15. | FULL | afdd / any_of(os) |  |
| 5.16.14.9.d | OS#4 evaluates FC#1-#4, #6, #12, #13, #15. | FULL | afdd / any_of(os) |  |
| 5.16.14.9.e | OS#5 evaluates FC#1-#4. | FULL | afdd / any_of(os) |  |
| 5.16.14.10 | Operator can suppress the alarm of any fault condition per air handler. | FULL | afdd / par sup_fc1..15 | Suppresses the announced alarm; the *_log point still records. |
| 5.16.14.11.a | Evaluation suspended when the AHU is not operating. | FULL | afdd / susp |  |
| 5.16.14.11.b | Evaluation suspended ModeDelay minutes after a Zone Group mode change. | PARTIAL | afdd / hold (4 zone-group mode inputs) | First scan after power-up counts as a mode change (previous mode unknown). Restriction: at most 4 Zone Group mode inputs (zone.mode1..4); more groups cannot be represented. |
| 5.16.14.12 | Fault conditions not applicable to the current OS are not evaluated. | FULL | afdd / app gates |  |
| 5.16.14.13 | A fault must be TRUE continuously for AlarmDelay minutes before it is reported. | FULL | afdd / cond_alarm entry_pt = AlarmDelay |  |
| 5.16.14.14 | Test mode sets ModeDelay and AlarmDelay to 0 for TestModeDelay minutes. | FULL | afdd / tst |  |
| 5.16.14.15 | Reported fault is a Level 3 alarm with the fault description and possible diagnoses. | PARTIAL | afdd / cond_alarm level 3 | Level and description (alarm name) carried; the possible-diagnosis lists are in specs/ahu_b_09_afdd.md, not in the alarm text. |

## 5.16.15 - 5.16.16 Commissioning overrides and plant requests (p.143-144)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.15.a | Software switch forces HW valve full open (interlocked at zone-group level). | PARTIAL | map / ahu.cx_hw_open | Per-AHU switch; the zone-group interlock (5.4.5) belongs to plant/zone areas. |
| 5.16.15.b | Software switch forces HW valve full closed. | PARTIAL | map / ahu.cx_hw_closed | Closed wins over open; freeze protection overrides. |
| 5.16.15.c | Software switch forces CHW valve full open. | PARTIAL | map / ahu.cx_chw_open |  |
| 5.16.15.d | Software switch forces CHW valve full closed. | PARTIAL | map / ahu.cx_chw_closed | Freeze stage 3 (100 %) overrides. |
| 5.16.16.1.a | SAT exceeds setpoint by 3 C for 2 minutes: 3 CHW reset requests. | FULL | req / t3 | No fan condition in the text: literal reading (gate_fan = 0). Deployment note: with gate_fan = 0 an idle unit whose SAT is far from setpoint raises requests after 2 min and can keep a plant running; set gate_fan = 1 to suppress. |
| 5.16.16.1.b | Else SAT exceeds setpoint by 2 C for 2 minutes: 2 requests. | FULL | req / t2 |  |
| 5.16.16.1.c | Else CHW valve > 95 %: 1 request until valve < 85 %. | FULL | req / v1 Comparator 95/85 |  |
| 5.16.16.1.d | Else CHW valve < 95 %: 0 requests. | FULL | req / n_c |  |
| 5.16.16.2.a | Chiller plant request: CHW valve > 95 % sends 1 until valve < 10 %. | FULL | req / r_chw_plant |  |
| 5.16.16.2.b | Else CHW valve < 95 %: 0 requests. | FULL | req / r_chw_plant |  |
| 5.16.16.3.a | With a HW coil: SAT 17 C below setpoint for 5 minutes: 3 HW reset requests. | FULL | req / u3 | SI value 17 C as printed (30 F). Same gate_fan deployment note (5 min); freeze stages 1-3 also run with the fan off when gate_fan = 0. |
| 5.16.16.3.b | Else SAT 8 C below setpoint for 5 minutes: 2 requests. | FULL | req / u2 | SI value 8 C as printed (15 F). |
| 5.16.16.3.c | Else HW valve > 95 %: 1 request until valve < 85 %. | FULL | req / w1 |  |
| 5.16.16.3.d | Else HW valve < 95 %: 0 requests. | FULL | req / n_h |  |
| 5.16.16.4.a | Heating plant request: HW valve > 95 % sends 1 until valve < 10 %. | FULL | req / r_hw_plant | Freeze stages also request the plant (5.16.12.1/.3). Freeze stage 1 or 3 (ahu.frz1 OR ahu.frz3, incl. freeze-stat trip) also requests the plant (5.16.12.1/.3); tested for stage 3 alone. |
| 5.16.16.4.b | Else HW valve < 95 %: 0 requests. | FULL | req / r_hw_plant |  |
