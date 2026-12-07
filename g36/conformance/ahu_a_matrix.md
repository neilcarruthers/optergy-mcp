# Conformance matrix - area ahu_a (ASHRAE Guideline 36-2021)

Scope: 5.15 AHU System Modes (printed p.109); 5.16.1 Supply Fan Control, 5.16.2.1-5.16.2.3 (SAT control and reset) of the Multiple-Zone VAV AHU (p.109-114); the
Section 3 design values and Section 4.6 points those clauses use; the generic Section 5.1 clauses they depend on (T&R 5.1.14, loop rules). Sibling `ahu_b` owns 5.16.3 onward and the damper legs
of 5.16.2.3 (marked OUT-OF-SCOPE here = outside the ahu_a split, not "not applicable to a G36 AHU").
Programs: `g36_ahu_mode_fan` (M), `g36_ahu_sp_reset` (S), `g36_ahu_sat_reset` (T) in tools/prog_ahu_a.py; tests tests/test_ahu_a.py (all 18 tests pass). Pages are printed pages.
**Counts (91 rows): FULL 59, PARTIAL 20, NOT-IN-PT 3, NOT-APPLICABLE-OUT-OF-SCOPE 9.**
Status words: FULL / PARTIAL / NOT-IN-PT / NOT-APPLICABLE-OUT-OF-SCOPE. "Verified" below means exercised by the block-level simulation (ddcsim, a model of documented block semantics, not the Optergy engine),
not on hardware.

## 5.15 AHU System Modes
| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.15.1 | AHU mode equals the Zone Group mode; with several zone groups the highest in the hierarchy sets it | PARTIAL | M page main: Within/Or/And chain -> `ahu.mode`, `ahu.f_*` | Exact logic; capacity limit: 4 zone-group mode input slots (unused = 6). Zone-group modes come from the zone agent as local mirror AVs [Review fix] Known limitation: 4 zone-group slots. |
| 5.15.1.a | Occupied Mode (highest) | FULL | M `5.15.1.a Occupied` -> `ahu.f_occ` | Exhaustive 1296-combination test |
| 5.15.1.b | Cooldown Mode | FULL | M `ahu.f_cd` | Below Occupied only |
| 5.15.1.c | Setup Mode | FULL | M `ahu.f_su` | Above Warmup (v1 had this order wrong) |
| 5.15.1.d | Warmup Mode | FULL | M `ahu.f_wu` | |
| 5.15.1.e | Setback Mode | FULL | M `ahu.f_sb` | Freeze-protection setback (5.4.6.5) arrives as Setback from the zone agent |
| 5.15.1.f | Unoccupied Mode (lowest) | FULL | M `ahu.f_un` | |

## 5.16.1 Supply Fan Control
| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.1.1.a | Fan runs in Cooldown, Setup or Occupied Mode | FULL | M page supply_fan `5.16.1.1.a` -> `ahu.sf_cmd` | Command also ANDed with `ahu.sf_lockout` (protection from ahu_b); that is an addition, not a deviation |
| 5.16.1.1.b | With any VAV-reheat boxes on perimeter zones, fan also runs in Setback or Warmup | FULL | M `5.16.1.1.b` (BV `ahu.perim_reheat`, default 1) | Editor-note option offered as a configuration BV |
| 5.16.1.1.c | Totalize VAV box airflow to software point Vps | PARTIAL | M page vps `ahu.vps` | Exact sum; limited to 8 zone slots (chain Additions for more). BV `ahu.use_afms` selects a supply AFMS instead (the clause may be deleted with an AFMS). Zone airflows are local mirrors to re-point [Review fix] Known limitation: AHUs with more than 8 boxes under-read Vps (which feeds ahu_b ventilation and the gain schedule); extend NZ in the generator. The clause note about deleting it for dual-duct boxes without hot-duct sensors is not applied. |
| 5.16.1.2.a | Static pressure setpoint reset by T&R with Table 5.16.1.2 parameters | FULL | S page reset `tr_block` -> `ahu.dsp_sp` | T&R rule of 5.1.14.4 reproduced, graph verified against reference and the printed worked example [Integration] T&R is now the general area macro prog_general.trim_respond() through a thin adapter (tr_block); this matrix row re-verified with tests/test_ahu_a.py after the change. |
| Table 5.16.1.2 Device | Device = supply fan | FULL | S `Td after start cmd` uses `ahu.sf_cmd`, active uses `ahu.sf_run` | |
| Table 5.16.1.2 SP0 | 120 Pa | FULL | S par `sp_sp0` = 120 | p.110 Literal (Gemini round): SP0 is a fixed table value and 5.1.14.4 says 'when the device is OFF the setpoint shall be SP0'. The earlier clamp of SP0 to SPmax is REMOVED: with Max_DSP < 120 Pa the OFF setpoint stays 120 Pa (fan off, nothing is controlled); once the fan is proven ON the T&R logic keeps the setpoint within SPmin..SPmax. Test test_fan_start_without_deadlock_and_no_windup. |
| Table 5.16.1.2 SPmin | 25 Pa | FULL | S par `sp_spmin` = 25 | p.110 |
| Table 5.16.1.2 SPmax | Max_DSP (3.2.1.1) | PARTIAL | S uses shared par `ahu.max_dsp` | Standard gives no number; library default 250 Pa is a PLACEHOLDER that the project must replace [Review fix] Downgraded: the value is a project input. A commissioning flag `max_dsp_placeholder` (S local BV) is 1 while Max_DSP still equals the 250 Pa placeholder. |
| Table 5.16.1.2 Td | 10 minutes | FULL | S par `sp_td` = 600 s | |
| Table 5.16.1.2 T | 2 minutes | FULL | S par `sp_t` = 120 s | Step period is T plus one scan (about 0.2 s) because the pulse timer restarts after the pulse |
| Table 5.16.1.2 I | 2 | FULL | S par `sp_ign` = 2 | |
| Table 5.16.1.2 R | Zone static pressure reset requests | PARTIAL | S page requests: `ahu.R_sp` = sum(`zone.r_pN` x `ahu.mult_pN`) | Request generation is the zone agent's; 8 zone slots; inputs are local mirrors [Integration] System build: R = sum(zone.r_pN) of the box outputs (already multiplied). |
| Table 5.16.1.2 SPtrim | -12 Pa | FULL | S par `sp_trim` = -12 | |
| Table 5.16.1.2 SPres | +15 Pa | FULL | S par `sp_res` = 15 | |
| Table 5.16.1.2 SPres-max | +32 Pa | FULL | S par `sp_resmax` = 32 | |
| 5.16.1.3.a | Fan speed holds DSP at setpoint while fan proven ON; multiple gain sets vs load indicator for small zone groups | PARTIAL | S page fan_loop: PID, gain set 1/2 selected by Vps with hysteresis (BV `gain_sched`, default off) | Loop gains are tuning placeholders (standard gives none). Multiple gain sets are an option switch because the clause applies only to small zone groups. High-pressure trip handling is not part of this clause [Review fix] Downgraded: gain scheduling is an option that is OFF by default (BV `gain_sched` = 0 so a single gain set runs), both gain sets are invented placeholders and there is no gain set for the high-pressure case; set per project size. Start-up: speed is held at minimum while the fan is commanded but not yet proven (a VFD status DI that asserts only with a non-zero reference would otherwise deadlock; the standard's literal text controls speed only once proven). Windup: PID 0..100 now maps to min..100 % with I starting at -50 = minimum speed, so the integral cannot wind below the minimum-speed point (before: 50..100 mapping let I reach -50 while clamped). Assumes the VFD status/run feedback asserts for a running drive at minimum speed; no proving timeout in the library (add one in the alarm program). |

## 5.16.2 Supply Air Temperature Control
| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.16.2.1 | SAT loop enabled when supply fan proven ON; otherwise disabled with output at deadband (no heating, minimum economizer) | FULL | T page sat_loop: `5.16.2.1` Switch(`ahu.sf_run`, PID, X1) -> `ahu.sat_loop` | Deadband output is X1 where the heating leg is 0 and the economizer leg is at minimum (Figure 5.16.2.3). Coils then read 0 %. ahu_b must hold its economizer at minimum when `ahu.sat_loop` <= X1 |
| 5.16.2.2 | SAT setpoint | FULL | T page setpoint -> `ahu.sat_sp` | See sub-clauses |
| 5.16.2.2.a | Min_ClgSAT, Max_ClgSAT, OAT_Min, OAT_Max from 3.1.4.1 | FULL | T shared pars `ahu.min_clg_sat`, `ahu.max_clg_sat`, `ahu.oat_min`, `ahu.oat_max` | Defaults 12/18/16/21 C are the Figure 5.16.2.2 example (p.111); the standard leaves them to the project (designer schedule) |
| 5.16.2.2.b | Occupied and Setup: setpoint from Min_ClgSAT at OAT >= OAT_Max, proportionally up to T-max at OAT <= OAT_Min | FULL | T `5.16.2.2.b` 2P-LC + HLL (Min_ClgSAT..T-max) | Test points: OAT 21 -> 12; 16 -> T-max; 18.5 with T-max 18 -> 15. Requires OAT_Min < OAT_Max. OAT validity rule 5.1.5.1 is not applied (see 5.1.5.1 row) [Review fix] OAT_Max is guarded to at least OAT_Min + 0.1 K, so OAT_Min = OAT_Max no longer divides by zero (step at the common value). test_sat_setpoint_oat_range_guard. |
| 5.16.2.2.b.1 | T-max reset by T&R between Min_ClgSAT and Max_ClgSAT using Table 5.16.2.2 | FULL | T page tmax `tr_block` -> `ahu.tmax` | [Integration] T&R is now the general area macro prog_general.trim_respond() through a thin adapter (tr_block); this matrix row re-verified with tests/test_ahu_a.py after the change. |
| Table 5.16.2.2 Device | Supply fan | FULL | T `tm_` Td/active on `ahu.sf_cmd` / `ahu.sf_run` | |
| Table 5.16.2.2 SP0 | SPmax (= Max_ClgSAT) | FULL | T sp0 is the same point as `ahu.max_clg_sat` | |
| Table 5.16.2.2 SPmin | Min_ClgSAT | FULL | T spmin is the `ahu.min_clg_sat` point | |
| Table 5.16.2.2 SPmax | Max_ClgSAT | FULL | T spmax is the `ahu.max_clg_sat` point | |
| Table 5.16.2.2 Td | 10 minutes | FULL | T par `tm_td` = 600 s | |
| Table 5.16.2.2 T | 2 minutes | FULL | T par `tm_t` = 120 s | |
| Table 5.16.2.2 I | 2 | FULL | T par `tm_ign` = 2 | |
| Table 5.16.2.2 R | Zone cooling SAT requests | PARTIAL | T `ahu.R_sat` = sum(`zone.r_satN` x `ahu.mult_satN`) | Request generation is the zone agent's; 8 zone slots; local mirrors [Integration] System build: R = sum(zone.r_satN) of the box outputs (already multiplied). |
| Table 5.16.2.2 SPtrim | +0.1 C (+0.2 F) | FULL | T par `tm_trim` = 0.1 | v1 had 0.2 (F value used as C) |
| Table 5.16.2.2 SPres | -0.2 C (-0.3 F) | FULL | T par `tm_res` = -0.2 | |
| Table 5.16.2.2 SPres-max | -0.6 C (-1.0 F) | FULL | T par `tm_resmax` = -0.6 | |
| 5.16.2.2.c | Cooldown Mode: setpoint = Min_ClgSAT | FULL | T `5.16.2.2.c` Switch on `ahu.f_cd` | |
| 5.16.2.2.d | Warmup and Setback Mode: setpoint 35 C (95 F) | FULL | T `5.16.2.2.d`, par `ahu.sat_wusb_sp` = 35, BV `ahu.sat_wusb35` default 1 | BV = 0 selects the editor-note exception (dual-fan dual-duct or fan-powered-box AHU that is off in Warmup/Setback): setpoint then follows the Occupied curve |
| 5.16.2.2 (Unoccupied) | Setpoint in Unoccupied Mode is not specified | NOT-APPLICABLE-OUT-OF-SCOPE | T keeps the Occupied curve | Fan is off in Unoccupied (5.16.1.1), loop disabled; recorded for completeness, not a numbered clause |
| 5.16.2.3 | SAT loop output mapped in sequence to heating coil, OA damper, return damper, cooling coil (Figure 5.16.2.3) | PARTIAL | T page sat_loop: `ahu.sat_loop`, coil legs `ahu.htg_coil_loop`, `ahu.clg_coil_loop` | ahu_a implements the loop and the heating and cooling coil legs; damper legs are ahu_b's and must use `ahu.sat_x1` / `ahu.sat_x2` [Review fix] Coil legs are identical in Figs 5.16.2.3-1, -2 and -3. For return-fan AHUs (Figs -2/-3) the economizer damper is fully open whenever the AHU is on, so the 'minimum economizer' deadband statement applies to the relief variant (Fig -1) only; that damper behaviour is ahu_b's. |
| 5.16.2.3.a | Units with return fans | NOT-APPLICABLE-OUT-OF-SCOPE | ahu_b | Damper logic |
| 5.16.2.3.a.1 | Return damper MaxRA-P modulated for minimum OA volume | NOT-APPLICABLE-OUT-OF-SCOPE | ahu_b | |
| 5.16.2.3.b | Units with relief dampers or relief fans | NOT-APPLICABLE-OUT-OF-SCOPE | ahu_b | |
| 5.16.2.3.b.1 | MinOA-P and/or MaxRA-P modulated for minimum OA volume | NOT-APPLICABLE-OUT-OF-SCOPE | ahu_b | |
| 5.16.2.3.b.2 | Separate min OA damper: MinOA-P = 0, MaxRA-P modulated | NOT-APPLICABLE-OUT-OF-SCOPE | ahu_b | |
| 5.16.2.3.b.3 | Single common damper: MaxRA-P and MinOA-P modulated, MaxOA-P limited | NOT-APPLICABLE-OUT-OF-SCOPE | ahu_b | |
| 5.16.2.3.c | Transition points are representative; separate gains per control-map section (heating coil, economizer, cooling coil); contractor adjusts thresholds | PARTIAL | T three Kp/Ki sets chosen by the section of the previous loop signal; thresholds `ahu.sat_x1`, `ahu.sat_x2` | Gains/thresholds are placeholders (standard gives none). Heating and cooling sections done here; the economizer-section gain set exists in T but the economizer damper itself is ahu_b's, which must adopt the same X1/X2 [Review fix] Default X2 = 60 is not the figure's: Figs 5.16.2.3-1/-2/-3 start the cooling coil at about 70-73 % of the axis (heating ends about 30 %, X1 = 30 matches); ahu_b must place its damper legs inside X1..X2 (30..60) or raise X2. |
| Figure 5.16.2.3 heating coil | Heating coil 100 % at signal 0 falling to 0 % at the end of the heating section | FULL | T `heating leg` -> `ahu.htg_coil_loop` | Linear leg 100 % at 0 -> 0 % at X1; multiplied by BV `ahu.has_htg` ("if applicable") |
| Figure 5.16.2.3 cooling coil | Cooling coil 0 % rising to 100 % at signal 100 after the damper legs | FULL | T `cooling leg` -> `ahu.clg_coil_loop` | Linear leg 0 % at X2 -> 100 % at 100 |

## Section 3 values used
| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 3.1.4.1.a | Min_ClgSAT | FULL | T par `ahu.min_clg_sat` AV-416 | Design input, example default only |
| 3.1.4.1.b | Max_ClgSAT (typical 18 C, <= 16 C humid) | FULL | T par `ahu.max_clg_sat` AV-417 | Design input |
| 3.1.4.1.c | OAT_Min | FULL | T par `ahu.oat_min` AV-418 | Typical 16 C |
| 3.1.4.1.d | OAT_Max | FULL | T par `ahu.oat_max` AV-419 | Typical 21 C; lower range 18/13 C alternative selectable by editing the two points |
| 3.2.1.1 | Max_DSP duct design maximum static pressure | FULL | S par `ahu.max_dsp` AV-420 | Design input; 250 Pa placeholder [Review fix] `max_dsp_placeholder` flag, see Table 5.16.1.2 SPmax. |
| 3.2.1.2.a.1 | Supply fan minimum speed set by TAB | FULL | S par `ahu.min_fan_spd` AV-421 | 10 % (6 Hz) is the TAB-procedure starting value in the standard's informative text |

## Section 4.6 points (Multiple-Zone VAV AHU, p.29-30) used by ahu_a
| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 4.6 Supply fan start/stop (DO, required) | Fan run command | FULL | M `ahu.sf_cmd` BV-406 | Re-point Output tag to the BO |
| 4.6 Supply fan high static alarm reset (DO, optional) | Reset contact for hardware high-static trip | NOT-IN-PT | none | Optional point; no hardware trip logic in ahu_a |
| 4.6 Supply fan speed (AO, required) | VFD speed | FULL | S `ahu.sf_speed` AV-404 | 0 % = 0 Hz (5.1.13.1) is a drive configuration item [Review fix] Speed is 0 only when the fan is not commanded; minimum speed from start command until proven (see 5.16.1.3.a). |
| 4.6 Supply fan status (DI, optional) | VFD status | FULL | M `ahu.sf_status` BV-410, `ahu.has_sf_status` | Without a status DI proven follows the command |
| 4.6 Supply air temperature (AI, required) | SAT | FULL | T `ahu.sat` AV-405 | |
| 4.6 Duct static pressure (AI, required) | DSP | FULL | S `ahu.dsp` AV-402 | |
| 4.6 Outdoor air temperature (AI, required) | OAT | FULL | T `site.oat` AV-406 | |
| 4.6 Cooling signal (AO, required) | CHW valve | FULL | T `ahu.clg_coil_loop` AV-413 | Pre-override value; final command after freeze override is ahu_b's |
| 4.6 Heating signal (AO, as required) | HW valve / electric coil | FULL | T `ahu.htg_coil_loop` AV-412 | |
| 4.6 other AHU points (filter DP, heating-coil SAT, dampers, MAT, RAT, OA flow, relief, return) | | NOT-APPLICABLE-OUT-OF-SCOPE | ahu_b | |

## Section 5.1 clauses ahu_a depends on (generic logic used by 5.16.1/5.16.2)
| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.1.2 | Control loops enabled/disabled by status of controlled system to prevent windup | PARTIAL | S, T: Ki switched to 0 when `ahu.sf_run` false | Ki = 0 parks the integral (UNCONFIRMED on hardware, plugin gaps 10) [Review fix] Windup below minimum speed removed (see 5.16.1.3.a). Ki = 0 -> I = STUP is an assumption of the simulator (ddcsim) and UNCONFIRMED on the Optergy engine. Gemini round: downgraded from FULL until the Ki = 0 behaviour is confirmed on the Optergy engine. |
| 5.1.3 | On enable, loop and its constituents set to a neutral value | PARTIAL | S, T: integral term starts at neutral (STUP) | The proportional term acts on the present error at once (cannot be neutral); literal reading of "all constituents" |
| 5.1.4 | Neutral = minimum control effect (VFD at minimum speed, valves closed) | FULL | S: integral neutral -> minimum speed; T: STUP = X1 -> heating 0 / cooling 0 | Same caveat as 5.1.3 for the P term |
| 5.1.5.1 | OA temperature valid only when supply fan proven ON and Occupied (or economizer enabled) | NOT-IN-PT | none | `site.oat` used as given. Effect on 5.16.2.2.b: only in Setup mode with economizer disabled [Review fix] `site.oat` must be the global 5.1.5.2 OAT point, not an AHU-intake sensor; with an intake sensor the validity rule is silently skipped. |
| 5.1.6 | Proven = DI status matches DO command | FULL | M `5.1.6 supply fan proven ON` | |
| 5.1.7 | Software points for values not hardware points | FULL | `ahu.sf_cmd`, `ahu.vps` etc. are software BV/AV; Output tag re-pointed to the BO | |
| 5.1.8.1 | Loops use PI (P and I) | FULL | S `fan_loop`, T `sat_loop` PID blocks | |
| 5.1.8.2 | No derivative term | FULL | PID Kd = 0 in both loops | |
| 5.1.11 | All hardware points overridable via a software point | FULL | outputs are software points (`ahu.sf_cmd`, `ahu.sf_speed`, coil loops) re-pointed to BO/AO | Inputs are software mirror points re-pointed to the AI/DI |
| 5.1.9 | Loop output limited by adjustable max rate of change, default 25 %/min | NOT-IN-PT | none | Restrictor block exists but is not in the simulator and not used; applies to every loop here |
| 5.1.10 | All setpoints, timers, gains are adjustable software points; no embedded fixed numbers except constants/conversions | PARTIAL | all parameters are AVs/BVs | Embedded constants: 0, 1, 50/100 (PID output mapping), 60 (min to s), -1 and 0.001 (comparison/divide guards), clamps at 0 and 100 %. These are structural, not setpoints |
| 5.1.13.2 | Min speed stored in a single software point; read from the drive every 60 min and rewritten with Level 4 alarm on mismatch | PARTIAL | S `ahu.min_fan_spd` single point | No network read-back of the drive minimum |
| 5.1.14.2.a.1 | Importance-Multiplier per zone and request type, default 1 | PARTIAL | S `ahu.mult_pN`, T `ahu.mult_satN` | [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. [Review fix] Downgraded from FULL: logic exists only in the standalone ahu_a build (LOCAL_RH = True); in the integrated system it is not in this area, see conformance/vav_matrix.md. The AHU as a request-generating system for upstream plants is ahu_b's (5.16.16). |
| 5.1.14.2.a.2 | Request-hours accumulator: every x min (default 5) add x/60 times current requests, only while SystemOK | PARTIAL | S, T `rh_*` points | Raw requests (before multiplier). SystemOK is a plain BV input (default 1); 5.1.19 itself is not implemented here [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. [Review fix] Downgraded from FULL: logic exists only in the standalone ahu_a build (LOCAL_RH = True); in the integrated system it is not in this area, see conformance/vav_matrix.md. The AHU as a request-generating system for upstream plants is ahu_b's (5.16.16). |
| 5.1.14.2.a.3 | System run-hours total: hours in any mode other than Unoccupied | PARTIAL | S, T `run_hours` | Counted from the AHU mode, not each zone group's own mode; 5-minute resolution [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. |
| 5.1.14.2.a.4 | Cumulative %-Request-Hours = request-hours / run-hours x 100 | PARTIAL | S `cum_pN`, T `cum_satN` | Divisor guarded at 0.001 h [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. [Review fix] Downgraded from FULL: logic exists only in the standalone ahu_a build (LOCAL_RH = True); in the integrated system it is not in this area, see conformance/vav_matrix.md. The AHU as a request-generating system for upstream plants is ahu_b's (5.16.16). |
| 5.1.14.2.a.5.i | Auto reset when run-hours exceed 400 | PARTIAL | S, T `5.1.14.2.a.5.i` | Strict greater-than via Within [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. [Review fix] Downgraded from FULL: logic exists only in the standalone ahu_a build (LOCAL_RH = True); in the integrated system it is not in this area, see conformance/vav_matrix.md. The AHU as a request-generating system for upstream plants is ahu_b's (5.16.16). |
| 5.1.14.2.a.5.ii | Manual global operator reset | PARTIAL | `ahu.rh_reset` BV-411 | One BV shared by both programs [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. [Review fix] Downgraded from FULL: logic exists only in the standalone ahu_a build (LOCAL_RH = True); in the integrated system it is not in this area, see conformance/vav_matrix.md. The AHU as a request-generating system for upstream plants is ahu_b's (5.16.16). |
| 5.1.14.2.a.6 | Level 4 alarm if multiplier > 0, Cum% > 70 and run-hours > 40 | PARTIAL | S `ahu.alm_rh_sp`, T `ahu.alm_rh_sat` | Condition exact (verified: alarm appears when run-hours pass 40); alarm level, text and routing belong to the alarm system, only a BV per request type is produced [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. |
| 5.1.14.2.b | See zone/AHU sequences for generating requests | NOT-APPLICABLE-OUT-OF-SCOPE | zone agents | |
| 5.1.14.2.c | Multiply requests by Importance-Multiplier and send to the system | PARTIAL | S `ahu.R_sp`, T `ahu.R_sat` | Exact; 8 zone slots; zone requests are local mirror inputs re-pointed by hand [Integration] System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build. |
| 5.1.14.3 | T&R variable set Device/SP0/SPmin/SPmax/Td/T/I/R/SPtrim/SPres/SPres-max | FULL | `tr_block` / `tr_pars` | All variables are separate points [Integration] T&R is now the general area macro prog_general.trim_respond() through a thin adapter (tr_block); this matrix row re-verified with tests/test_ahu_a.py after the change. |
| 5.1.14.4 | Reset within SPmin..SPmax; SP0 when device off; active while proven ON starting Td after start command; every T trim if R <= I else respond (R-I)*SPres capped by SPres-max | FULL | S, T `tr_block` | Verified against the printed worked example (p.46-47) and 120 random steps. v1's report called the example inconsistent with the rule; it is consistent (either/or). Step period T + one scan [Integration] T&R is now the general area macro prog_general.trim_respond() through a thin adapter (tr_block); this matrix row re-verified with tests/test_ahu_a.py after the change. |
