#!/usr/bin/env python3
"""Write conformance/general_matrix.md (clause-by-clause matrix for G36-2021 5.1, 5.4 and the Section 3 items they depend on).
Run: python3 tools/make_matrix_general.py"""
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

F, P_, X, O = "FULL", "PARTIAL", "NOT-IN-PT", "NOT-APPLICABLE-OUT-OF-SCOPE"
PG = "prog_general.py"

R = []   # (clause, requirement, status, implemented in, note)


def r(c, req, st, impl, note=""):
    R.append((c, req, st, impl, note))


# ------------------------------------------------------------------------------------------------ Section 3
r("3.1.1.1.a / Table 3.1.1.1", "Default zone setpoints by zone type; VAV: 21/24 C occupied, 16/32 C unoccupied (p.4)", O,
  "zones area owns the setpoints; g36_zone_group_member IN defaults",
  "This area only consumes the zone setpoints (`zone.occ_htg_act`, `zone.un_htg`...). Member IN defaults are the VAV values (21, 24, 16, 32 C).")
r("3.1.3 (guidance 1-8)", "Zone Group assignment rules: single-zone AHU = own group, 24/7 rooms in one group, no floor spanning, <= 2300 m2, one group per zone", O,
  "g36_zone_group (one instance per group)",
  "Engineering assignment table (Informative Table 3.1.3, p.10). The programs take one instance per group; the rules are for the designer. Equipment (exhaust fans) in groups is not modelled.")
r("3.2.1.2.a", "Minimum speed setpoints of VFD equipment come from TAB (supply, return, relief fans)", P_,
  "g36_vfd_min_speed `sw_min`", "One software point holds the value (see 5.1.13.2); the TAB procedure and the per-fan instantiation belong to the AHU area.")

# ------------------------------------------------------------------------------------------------ 5.1
r("5.1.1", "Sequences are performance based; equal functional result acceptable (p.40)", F, "all programs", "Deviations from the literal text are recorded in the Note column of the rows concerned.")
r("5.1.2", "Control loops enabled/disabled by the status of the controlled system to prevent windup (p.41)", P_,
  f"{PG} `loop_pi()`; g36_loop_conventions",
  "Macro and template only; this area contains no operating loop. Every loop of the other areas must use it or be audited in that area's matrix.")
r("5.1.3", "On (re)enable a loop and all its constituents start at a neutral value", P_, f"{PG} `loop_pi()`",
  "Ki switched to 0 and Reset held while disabled so the integral parks at STUP = 0; output 0 % while disabled. Proportional term has no state. Same adoption note as 5.1.2.")
r("5.1.4", "Neutral = minimum control effect (valves/dampers closed, VFD minimum)", P_, f"{PG} `loop_pi()`", "Output 0 % when disabled / integral 0. Adoption by other areas' loops not verified here.")
r("5.1.5", "With several OAT sensors use the valid sensor that best represents the equipment (p.41)", F, f"{PG} `oat_global()`; g36_oat_global",
  "Designated sensor index per equipment, falls back to the global average when that sensor is not valid. Test: test_oat_intake_sensor_validity_5_1_5_1.")
r("5.1.5.1", "AHU intake OAT sensor valid only when supply fan proven ON and unit Occupied or economizer enabled", F, "`oat_global()` per-sensor validity blocks",
  "Per-sensor BV `intake` switch plus fan / occupied / economizer inputs.")
r("5.1.5.2", "OAT for optimum start, plant lockout etc. = average of valid sensors; drop highest and lowest if >= 4 valid", F, "`oat_global()` -> `site.oat_global`",
  "Tested against general_ref.global_oat (random). With no valid sensor the last value is held (standard silent).")
r("5.1.6", "Proven ON/OFF = DI status matches the DO command", F, "`equip_proof()`, `trim_respond()`, `staging()`", "Proven ON = command AND status; proven OFF = neither.")
r("5.1.7", "Software points are analog/binary variables (read/write)", F, "all programs", "All program I/O is virtual AV/BV (CONVENTIONS section 3).")
r("5.1.8", "Terms: control loop / loop", F, "-", "Definition only.")
r("5.1.8.1", "Limiting loops (e.g. CO2) are proportional-only", P_, f"{PG} `loop_pi(p_only=True)`", "Option exists; use by the zone ventilation area not verified here.")
r("5.1.8.2", "No derivative term unless tuning is impossible without it", P_, f"{PG} `loop_pi()` (Kd = 0)", "All loops built with g36lib `pid()` have Kd = 0; other areas audited in their matrices.")
r("5.1.9", "Every loop output limitable by an adjustable maximum rate of change, default 25 %/min", P_, f"{PG} `rate_limit()`; g36_loop_conventions",
  "Stepper with a 10 s tick (DOM/HLL/Switch only; the Restrictor block semantics are UNCONFIRMED). Actual rate is about 2 % below the setting on the Proton. Adoption by other loops not verified here (vav matrix grades the same clause FULL via its own Restrictor blocks, ahu_a NOT-IN-PT: to be reconciled by those areas). Test: test_loop_enable_neutral_start_and_rate_limit.")
r("5.1.10", "All setpoints, timers, deadbands, gains adjustable software points; no fixed scalars except physical constants and conversion factors", F, "all programs",
  "Every tunable is a parameter AV/BV. Constants left in blocks are not tunables: +-9999 / +-1e7 limits of exact comparisons and max/min, 60 (s per min), 100 (percent), unit offsets 0/1/2, "
  "zone-index multiplier 10, sign -1. Standard values (e.g. 4 C, 7 C, 1 K, 5 zones, 180 min) are parameters. "
  "Known literals: the 4-valid-sensor threshold of `oat_global` (the standard's own number, 5.1.5.2), the 0.5 change-detect window of the zone-group override switches, the 50/100 PID midpoint in `loop_pi`, the 0.001 run-hour floor.")
r("5.1.11", "All points, also hardware points, can be overridden by the user for commissioning; otherwise equated to a software point", F, "all programs",
  "Programs read and write only AV/BV. Priority behaviour of operator overrides is the integrator's check (CONVENTIONS section 4).")
r("5.1.12 (1)", "Alarms carry a time/date stamp from the controller clock", X, "-", "Alarm record creation is a headend/alarm-engine function, not visible to the PT program; not verified.")
r("5.1.12 (2)", "Each alarm configurable in level, latching, entry delay, exit deadband, post-suppression period", F, f"{PG} `alarm_channel()`",
  "Level, latching, entry delay, exit time, post-exit period are parameters of every channel. Test: test_alarm_defaults_by_level.")
r("5.1.12 (3)", "Operator can sort alarms by level/time/status; alarm report fields a-g incl. source per 5.1.19", X, "-", "Headend feature. The level is exposed as a point; the announced/logged pair supports 5.1.19 reporting.")
r("5.1.12.1.a-d", "Four alarm levels: 1 life safety, 2 critical equipment, 3 urgent, 4 normal", F, "`alarm_channel(level=1..4)`", "Level is a parameter point per channel.")
r("5.1.12.2.a", "Device in maintenance mode: all its alarms suppressed except life safety", F, "`alarm_channel(maint=...)`", "Per-channel maintenance input; Level 1 ignores it. never_suppress (5.1.19.7) bypasses only the hierarchical suppression, NOT maintenance mode (fixed after review; the staging, equip_proof, request-channel, freeze and VFD-minimum alarms now take a `maint` input). Tests: test_maintenance_mode_5_1_12_2, test_maintenance_mode_suppresses_never_suppress_channels.")
r("5.1.12.2.b", "Daily Level 3 alarm at a scheduled time while a device is in maintenance mode", P_, "`maintenance_mode()`",
  "Needs a time-of-day input (`site.tod_h`, Schedule block 'Current Time' units UNCONFIRMED). Reminder raised for 15 min from 08:00 (parameters). The reminder channel's post-exit suppression is set to 0 (a 24 h default made it fire every second day; fixed after review, test_maintenance_reminder_fires_every_day).")
r("5.1.12.3.a", "Time-based exit hysteresis, default 5 s", F, "`alarm_channel()` DOB", "Default 5 s. Test: test_alarm_exit_hysteresis_time_and_nonlatching.")
r("5.1.12.3.b", "Analog alarms: percent-of-limit exit hysteresis, default 0 %", F, "`alarm_cmp_high/low()`", "Exit band = percent x |threshold| (magnitude, so negative thresholds work; a zero threshold has no band). Tests: test_analog_alarm_percent_exit_hysteresis (20 % and 0 %), test_analog_alarm_negative_threshold_hysteresis.")
r("5.1.12.4.a", "Level 1 alarms latching by default", F, "`alarm_channel()`", "Latch Gate, reset by acknowledge once the condition has cleared; an acknowledgment given while the alarm is still active is remembered (test_alarm_ack_while_active_is_remembered).")
r("5.1.12.4.b", "Level 2 alarms latching by default", F, "`alarm_channel()`", "")
r("5.1.12.4.c", "Level 3 alarms non-latching by default", F, "`alarm_channel()`", "")
r("5.1.12.4.d", "Level 4 alarms non-latching by default", F, "`alarm_channel()`", "")
r("5.1.12.5.a", "Post-exit suppression Level 1: 0 min", F, "`alarm_channel()`", "")
r("5.1.12.5.b", "Post-exit suppression Level 2: 5 min", F, "`alarm_channel()`", "Test: test_alarm_latching_needs_acknowledgment_and_post_exit_suppression.")
r("5.1.12.5.c", "Post-exit suppression Level 3: 24 h", P_, "`alarm_channel()`", "86400 s in a Delay-on-Break block: accepted range of the block UNCONFIRMED (simulated only).")
r("5.1.12.5.d", "Post-exit suppression Level 4: 7 days", P_, "`alarm_channel()`", "604800 s in a Delay-on-Break block: accepted range UNCONFIRMED. The timer is per alarm instance as the standard requires.")
r("5.1.13", "VFD speed points: 0 % = 0 Hz, 100 % = drive maximum", P_, "-", "Drive/AO scaling is commissioning configuration, not program logic.")
r("5.1.13.1", "Speed AO configured so 0 % = 0 Hz and 100 % = configured maximum", P_, "-", "Commissioning item; all library speed commands are 0-100 %.")
r("5.1.13.2", "Minimum speed in one software point; read the drive's value every 60 min, rewrite on mismatch and raise a Level 4 alarm", P_,
  f"{PG} `vfd_min_speed_check()`; g36_vfd_min_speed",
  "Software point, 60 min compare, 0.1 % tolerance, Level 4 alarm, write value and one-scan trigger are produced. The write to the drive is a gated transfer to a network point, not in the generator catalogue (hand step).")
r("5.1.14", "Trim & Respond reset of a setpoint by upstream requests (description)", F, f"{PG} `trim_respond()`", "")
r("5.1.14.1", "T&R logic and zone/system requests implemented as described", F, f"{PG} `trim_respond()`, `request_channel()`", "")
r("5.1.14.2", "A request is a call to reset a pressure or temperature setpoint, sent upstream", F, "`request_channel()`", "Requests are generated by the zone/AHU areas.")
r("5.1.14.2.a.1", "Importance-Multiplier software point per zone/system and request type, default 1", F, "`request_channel()` `imp`", "One channel per request type; instantiation in the zone/AHU areas.")
r("5.1.14.2.a.2", "Request-Hours accumulator: while SystemOK, every x min (default 5) add x/60 x current requests", F, "`request_channel()` accumulator",
  "Unmultiplied requests as the informative note says. Tick period x plus one PT cycle. Test: test_request_channel_multiplier_accumulator_and_reset.")
r("5.1.14.2.a.3", "System Run-Hours Total = hours in any mode other than Unoccupied", F, "`request_channel()` Runtime with baseline", "`running` = NOT zg.f_un.")
r("5.1.14.2.a.4", "Cumulative%-Request-Hours = Request-Hours / run-hours x 100 %", F, "`request_channel()` `cumpct`", "Run hours floored at 0.001 h in the division.")
r("5.1.14.2.a.5.i", "Accumulators auto-reset when run-hours exceed 400 h", F, "`request_channel()`", "Test: test_request_channel_auto_reset_at_400_hours_and_rogue_alarm (Runtime state preset).")
r("5.1.14.2.a.5.ii", "Manual global operator reset of all zones' Request-Hours", F, "`request_channel(manual_reset)`; g36_zone_group `zg.rh_reset_*`", "")
r("5.1.14.2.a.6", "Level 4 alarm when multiplier > 0, Cumulative% > 70 % and run-hours > 40", F, "`request_channel()` + `alarm_channel()` L4", "Limits 70 % and 40 h are parameters.")
r("5.1.14.2.b", "Zone and air-handling sequences generate the requests", O, "-", "Reference to the zone/AHU areas.")
r("5.1.14.2.c", "Requests x Importance-Multiplier sent to the serving system/plant", F, "`request_channel()` `req_out`", "")
r("5.1.14.3 / Table 5.1.14.3", "T&R variables: Device, SP0, SPmin, SPmax, Td, T, I, R, SPtrim, SPres (opposite sign), SPres-max (same sign as SPres); I = 0 for critical zones/AHUs (note)", F,
  f"{PG} `trim_respond()`", "All are parameters; SPres/SPres-max signs handled for either polarity (test_tr_opposite_signs_for_temperature_resets).")
r("5.1.14.4", "SP within SPmin..SPmax; device OFF -> SP0; active while proven ON starting Td after the start command; every T: R <= I trim by SPtrim, else respond SPres x (R - I) limited to SPres-max", F,
  f"{PG} `trim_respond()`; g36_trim_respond",
  "Cross-area: hwplant calls the macro with dev_sts = command, so proof is not used there (hwplant should pass the pump status point); ahu_a passes proven. Either/or reading of trim vs respond reproduces every printed number of the example (AMBIGUITY recorded: the example prose says trim also acts when R > I). "
  "Step period = T + one PT cycle. SP0 on the first scan after power-up. Td/T stored in seconds.")
r("Informative Table 5.1.14.4 and example", "Static pressure example: SP0 120 Pa, SPmin 37, SPmax 370, Td 5 min, T 2 min, I 2, SPtrim -10, SPres 15, SPres-max 37; steps 110,100,115,145,182,197,187 (p.46-47)", F,
  "g36_trim_respond defaults", "Test: test_tr_informative_example_5_1_14_4 (graph and reference model). Informative, not a requirement.")
r("5.1.15.1", "Parallel equipment lead/lag or lead/standby rotated for even wear", F, f"{PG} `staging()`", "n >= 2; tested with 2, 3 and 4 devices.")
r("5.1.15.2.a", "Lifetime Runtime per equipment, not readily resettable", P_, "`staging()` Runtime block", "No reset input exists. Persistence across power cycle and server storage (informative) UNCONFIRMED: a Runtime block is assumed to keep its value over a power cycle (same grade as ahu_b). Staging Runtime = Runtime - baseline, the baseline in a scratch point; if one is cleared and the other not the hours are wrong.")
r("5.1.15.2.b", "Staging Runtime per equipment, operator resettable", F, "`staging()` baseline subtraction", "Reset BV per device. Test: test_staging_runtime_reset_and_lifetime.")
r("5.1.15.3", "Lead/lag: with more than one off or on, most Staging Runtime = last stage, least = lead; no hot swapping", F, "`staging()` rank blocks",
  "Rank = ON before OFF, then hours ascending. The 3-pump example (8 steps, p.48-49) is reproduced exactly: test_staging_lead_lag_three_pump_example_5_1_15_3.")
r("5.1.15.4.a", "Lead/standby (100 % redundant, not continuous): same ordering by Staging Runtime", F, "`staging()`", "Same ordering function as 5.1.15.3.")
r("5.1.15.4.b", "Continuously running lead/standby: switch positions weekly at an adjustable day/time by Staging Runtime; start standby and prove before stopping the former lead", P_,
  f"{PG} `lead_standby_continuous()`; g36_lead_standby", "Two devices only; day of week and time of day are inputs from a clock/Schedule block. Test: test_lead_standby_continuous_weekly_swap_5_1_15_4_b.")
r("5.1.15.4.b.1", "Variable speed fans/pumps: deceleration 1 Hz/s or slower when disabled", F, f"{PG} `vfd_decel()`", "Optional (variable-speed plants). Limits EVERY decrease, not only the disable event (more conservative than the text); 1 Hz/s of a 60 Hz drive = 1.667 %/s; actual rate slightly lower (PT cycle per tick).")
r("5.1.15.5.a", "Operator can manually command staging order, not overriding alarm/hand logic; applied at normal staging events; stays until released", F, "`staging()` manual order",
  "Positions taken over when the stage count changes. Test: test_staging_manual_order_applies_at_staging_events.")
r("5.1.15.5.b.1", "Faulted equipment (commanded but not running / unable): Level 2 alarm and response", F, "`staging()` + `alarm_channel()` L2", "")
r("5.1.15.5.b.1.i", "Fans and pumps: status not matching the command for 3 s after a 15 s delay while commanded ON", F, "`equip_proof()`", "Test: test_proof_fault_and_hand_timing (alarm at about 18 s).")
r("5.1.15.5.b.1.ii", "Chiller fault conditions (a)-(g)", O, "-", "Chiller plant is not in the product scope (hot water plant first).")
r("5.1.15.5.b.1.iii.a", "Boiler: safety shutdown alarm through network or hardwired contact", F, "`staging(ext_fault=...)`, `boiler_fault()`", "External fault BV per boiler.")
r("5.1.15.5.b.1.iii.b", "Boiler: HW isolation valve feedback not open 90 s after open command (only with valve feedback)", F, "`boiler_fault()`", "Enabled by BV `has_fb`. Test: test_boiler_fault_conditions.")
r("5.1.15.5.b.1.iii.c", "Boiler: leaving water 8.3 K below setpoint for 15 min and boiler delta-T < 6 K", F, "`boiler_fault()`", "Test: test_boiler_fault_conditions. Interpretation: delta-T < 6 K is tested at the instant the 15 min timer expires, not over the period; strict < on both limits.")
r("5.1.15.5.b.1.iv", "Cooling tower fault conditions (a)-(c)", O, "-", "Cooling towers are not in the product scope.")
r("5.1.15.5.b.2.i.a", "Fans/pumps/towers: next equipment commanded ON while the alarming one stays ON", F, "`staging(kind='pump')`", "Test: test_staging_pump_fault_moves_to_last_and_next_device_starts.")
r("5.1.15.5.b.2.i.b", "If the next also fails to prove, repeat until the called quantity has proven or none left", F, "`staging(kind='pump')`", "Condition: proven non-alarming devices < stage count keeps alarming devices ON.")
r("5.1.15.5.b.2.i.c", "Alarming equipment moved to the last positions, most recent alarm last", F, "`staging()` alarm sequence counter", "Alarm class sorts after normal devices; oldest first among alarming.")
r("5.1.15.5.b.2.i.d", "Non-alarming equipment follows even wear; alarming equipment moves up only when another alarms", F, "`staging()`", "")
r("5.1.15.5.b.2.i.e", "Equipment in alarm runs if the order and stage call for it", F, "`staging()`", "Rank <= stage count.")
r("5.1.15.5.b.2.ii.a", "Chillers/boilers: next equipment ON while the alarming one is commanded OFF and sent to last", F, "`staging(kind='boiler')`", "Test: test_staging_boiler_fault_commands_off_immediately_and_order.")
r("5.1.15.5.b.2.ii.b", "Repeat if that one also fails until the called quantity has proven or all tried", F, "`staging(kind='boiler')`", "")
r("5.1.15.5.b.2.ii.c", "If all tried and non-alarming < called, the most recently alarmed stays commanded ON", P_, "`staging(kind='boiler')` newest-first among alarming",
  "AMBIGUITY: the standard's own 4-boiler example ends in order B, D, A, C; the implemented newest-first order gives B, D, C, A. The set that stays ON (B and D) matches. Known limitation: a rule reproducing the example (kept-ON devices newest first, then the remaining alarming devices oldest first) was not adopted; the test asserts only the first two positions.")
r("5.1.15.5.b.2.ii.d", "Non-alarming follows even wear; alarming moves up only when another alarms", F, "`staging(kind='boiler')`", "")
r("5.1.15.5.b.2.ii.e", "Alarming equipment runs if the order and stage call for it", F, "`staging(kind='boiler')`", "")
r("5.1.15.5.c", "Hand operation (ON in hand): equipment becomes lead, Level 4 alarm; remains lead until (sentence incomplete in the standard)", F, "`staging(kind='pump')`",
  "Hand class sorts first while the hand condition lasts. The standard's sentence 'remains as lead until.' is truncated: released when the hand condition ends. Chillers/boilers/towers: no logic provided by the standard.")
r("5.1.15.5.c.1.i", "Fans/pumps: status not matching OFF command for 15 s after a 60 s delay", F, "`equip_proof()`", "Delay = 60 s + 15 s = 75 s (the 18 s of the ON-fault row 5.1.15.5.b.1.i is a different timer). Tests: test_proof_fault_and_hand_timing (alarm between 74 and 76 s), test_staging_hand_operation_becomes_lead_and_level4. Gemini round: claim of wrong delay checked, not a bug.")
r("5.1.16", "Not used", O, "-", "Deleted in Addendum a.")
r("5.1.17.1", "Economizer disabled when outdoor conditions exceed the high limit by standard, climate zone, device type", F, f"{PG} `econ_high_limit()`", "Test: test_econ_high_limit_90_1_and_title_24_tables (all zones, all device types).")
r("5.1.17.2", "ASHRAE 90.1-2019 limits: fixed DB 24/21/18 C by climate zone; differential DB; fixed enthalpy 66 kJ/kg + 24 C; differential enthalpy + 24 C", F, "`econ_high_limit()`", "Device types not allowed in the zone raise a configuration error flag.")
r("5.1.17.3", "Title 24-2019 limits: fixed DB 24/23/22/21 C; differential TOA > TRA - 0/1/2/3 K; fixed enthalpy + 24 C", F, "`econ_high_limit()`", "Differential enthalpy is not listed for Title 24 -> configuration error. Enthalpy inputs are external (Enthalpy block not in the catalogue).")
r("5.1.18.1", "Damper/valve position knowledge required for T&R requests", F, "convention", "All library actuators are analog; position = command.")
r("5.1.18.2.a", "Analog actuator: position = signal", F, "convention", "")
r("5.1.18.2.b.1", "Floating actuator: position feedback AI", O, "-", "Floating actuators not supported by the product configuration.")
r("5.1.18.2.b.2", "Floating actuator: position estimated by timing with autozero", O, "-", "Same.")
r("5.1.19", "Hierarchical alarm suppression principle", F, f"{PG} `hier_suppress()`, `system_ok()`", "")
r("5.1.19.1.a-d", "Define source / load / system relationships (incl. 1:1 pump rule, system of one element)", F, "interfaces/general.md",
  "Relationship for this product: HW plant (source) -> AHU (load and source) -> VAV box (load and source) -> zone; each AHU and box is a system of one.")
r("5.1.19.2", "SystemOK flag per system", F, "`system_ok()`", "Adoption by AHU / HW plant / VAV areas pending: their interfaces default `*.system_ok` to 1.")
r("5.1.19.3.a-c", "SystemOK TRUE when proven ON, achieving setpoint for 5 min, ready and able to serve", F, "`system_ok()`", "Test: test_system_ok_5_1_19_3. 'Ready' threshold is a designer input BV. Interpretation: 'for at least 5 minutes' is a delay-on-make, so any momentary loss of setpoint restarts the 5 min.")
r("5.1.19.4", "SystemOK FALSE while starting up or when too many components unavailable (designer threshold)", F, "`system_ok()`", "")
r("5.1.19.4.a", "Level 1-3 component alarms inhibit SystemOK by default; Level 4 do not", F, "`system_ok()` inhibit BV per alarm (default 1)", "Only Level 1-3 alarms are passed in by the caller.")
r("5.1.19.4.b", "Operator chooses per component alarm whether it inhibits SystemOK", F, "`system_ok()` `inhN` BV", "")
r("5.1.19.5", "Suppress (not announce) load alarms when the source system's SystemOK is FALSE", F, "`hier_suppress()`, `alarm_channel(suppress=...)`", "Alarm remains in the logged output. Test: test_hierarchical_suppression_5_1_19.")
r("5.1.19.5.a", "Cooling water system FALSE: only high-temperature alarms suppressed", F, "`hier_suppress()` `sup_high`", "")
r("5.1.19.5.b", "Heating water system FALSE: only low-temperature alarms suppressed", F, "`hier_suppress()` `sup_low`", "")
r("5.1.19.5.c", "Air-side system FALSE: all alarms of the loads suppressed", F, "`hier_suppress()` `sup_all`", "")
r("5.1.19.6", "Suppression cascades through load-source levels", F, "`hier_suppress()`", "OR of the sources; a box suppresses only its own zone.")
r("5.1.19.7.a", "Life safety and Level 1 alarms never suppressed", F, "`alarm_channel()`", "")
r("5.1.19.7.b", "Failure-to-start alarms never suppressed", F, "`alarm_channel(never_suppress=True)` in `staging()`/`equip_proof()`", "")
r("5.1.19.7.c", "Failure-to-stop/hand alarms never suppressed", F, "same", "")
r("5.1.20.1", "After any setpoint change suppress for a period based on abs(controlled variable at the time of change - new setpoint)", F, f"{PG} `sp_change_suppress()`", "Change threshold 0.01 K, power-up excluded. The setpoint fed in must be the ACTIVE setpoint (zones area; not verified here). Tests: test_time_suppression_standard_example_and_caps.")
r("5.1.20.1.a", "Thermal zone temperature alarms: 18 min/K (10 min/F), max 120 min", F, "`sp_change_suppress(18, 120)`", "Example: 0.8 K -> 14.4 min (the standard rounds its IP figure to 15 min).")
r("5.1.20.1.b", "Thermal zone cooling requests: 9 min/K (5 min/F), max 30 min", F, "`sp_change_suppress(9, 30)`", "")
r("5.1.20.1.c", "Thermal zone heating requests: 9 min/K (5 min/F), max 30 min", F, "`sp_change_suppress(9, 30)`", "")

# ------------------------------------------------------------------------------------------------ 5.4
r("5.4.1", "Each system broken into Zone Groups of zones served by one air handler", F, "g36_zone_group (one per group)", "Assignment is design information (3.1.3).")
r("5.4.2", "Each Zone Group has its own occupancy schedules and operating modes", F, "g36_zone_group inputs `sched_occ`, `occ_override`, `t_next`", "Schedules are inputs; the Schedule block is not in the catalogue.")
r("5.4.3", "All zones of a group are in the same zone-group mode; occupied-standby is not a zone-group mode", F, "shared `zone.mode`, `zg.f_*`",
  "One mode output per group read by every zone. Occupied-standby is zone-level (zones area).")
r("5.4.4", "A Zone Group is in only one mode at a time", F, "g36_zone_group mode flags", "Test: test_zone_group_one_mode_at_a_time_random_against_reference (600 random steps, all six modes visited).")
r("5.4.5", "Zone-group commissioning switches for every zone-level override; changing a group switch sets all zone switches, which may then differ", P_,
  "g36_zone_group `zg.ovr_flow`, `ovr_damper`, `ovr_htg_off`, `rh_reset_p/sat/hw` + `_chg` pulses; `zone_override_follow()`",
  "Group side complete. The zone-level copy-on-change is done in the zone/VAV programs (VAV interface says it copies on change); not verified here. Switch list follows 5.5.7/5.6.7 (cooling-only and reheat boxes); the fan on/off switches added by 5.7.7-5.10.7 (fan-powered boxes) are not modelled, scope note.")
r("5.4.6", "Zone groups have the modes of the following subsections", F, "g36_zone_group", "")
r("5.4.6.1.a", "Occupied when time of day is between scheduled occupied start and stop", F, "`sched_occ` input", "")
r("5.4.6.1.b", "Occupied when the schedule is overridden by the occupant override system", F, "`occ_override` input", "")
r("5.4.6.1.c", "Occupied when any zone local override timer is nonzero", F, "member `c_ovr` -> group `ovr`", "Test: test_zone_group_occupied_conditions_5_4_6_1.")
r("5.4.6.2", "Warm-up: per-zone required time from occupied heating SP, Tz, OAT and mass factor (manual or self-tuned, tuning switch); open-window zones ignored; start from the longest, not earlier than 3 h before, end at occupied start", F,
  "g36_zone_group_member (`wu_min`), g36_zone_group",
  "The standard gives no equation: t = M x deficit x clamp((SP - OAT)/20 K, 0.5, 2) is this library's model (documented). Self-tuning rule (+/-10 %) and its on/off switch are library choices. "
  "Needs `t_next` from the schedule. Tests: test_zone_group_warmup_longest_zone_window_and_three_hour_limit, test_member_optimal_start_formula_window_membership_and_tuning.")
r("5.4.6.3", "Cooldown: same with occupied cooling SP", F, "member `cd_min`, group", "Same note. Warm-up vs cooldown both due: larger time wins (standard silent).")
r("5.4.6.4", "Setback: during unoccupied, any 5 zones (all if fewer) below unoccupied heating SP, or group average below average unoccupied heating SP; until all spaces are 1 K above", F,
  "member `c_below`, `c_sbclr`; group", "Test: test_zone_group_setback_five_zones_average_and_release; 4 of 8 zones does not trigger.")
r("5.4.6.5", "Freeze protection setback: any single zone < 4 C in unoccupied -> setback until all zones > 7 C; Level 3 alarm", F, "member `c_fzb`, `c_fzclr`; group `fz_alm`", "Test: test_zone_group_freeze_protection_setback_and_alarm.")
r("Setup (unnumbered, p.70)", "Setup: during unoccupied, any 5 zones (all if fewer) above unoccupied cooling SP or average above; until all spaces 1 K below; open-window zones ignored", F,
  "member `c_suab`, `c_suclr`, `c_suval`; group", "The paragraph carries no clause number in the PDF. Test: test_zone_group_setup_ignores_windows_and_releases_one_k_below. Setback has priority over setup if both hold (standard silent).")

SCOPE = ("Scope: template program of this area; the plant, AHU and VAV programs of the system build use their own copies (only "
         "`trim_respond` and `hier_suppress` are shared, INTEGRATION.md).")
R[:] = [(c, q, st, i, (n + " " + SCOPE).strip() if (c.startswith(("5.1.12.", "5.1.15.")) and st == F and
                       ("alarm_channel" in i or "staging" in i or "alarm_cmp" in i or "vfd_decel" in i or "boiler_fault" in i or "equip_proof" in i)) else n)
        for c, q, st, i, n in R]
OUT = os.path.join(ROOT, "conformance", "general_matrix.md")
cnt = Counter(x[2] for x in R)
lines = ["# Conformance matrix: general area (ASHRAE Guideline 36-2021 5.1 General and 5.4 Zone Groups, plus Section 3 items they depend on)", "",
         "Prepared 2026-10-25. Offline only: nothing here has been imported into or run on a controller. Verification column = tests in `tests/test_general.py` "
         "(block graphs executed by `tools/ddcsim.py`, a model of the documented block semantics, compared with `tests/general_ref.py`, a model written from the standard's text).",
         "FULL = implemented with the standard's default values, equations, delays and conditional logic in the programs of this area. Cross-cutting rules that other areas must adopt "
         "(loop conventions, alarm channel, SystemOK, request channel) are FULL where this area supplies the working macro and the rows say what remains for the integrators.", "",
         f"Counts: FULL {cnt[F]}, PARTIAL {cnt[P_]}, NOT-IN-PT {cnt[X]}, NOT-APPLICABLE-OUT-OF-SCOPE {cnt[O]} (total {len(R)}).", "",
         "| Clause | Requirement | Status | Implemented in | Note |", "|---|---|---|---|---|"]
for c, q, s, i, n in R:
    lines.append(f"| {c} | {q} | {s} | {i} | {n} |")
open(OUT, "w").write("\n".join(lines) + "\n")
print(dict(cnt), len(R))
