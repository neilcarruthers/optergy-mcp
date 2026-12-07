# Conformance matrix: zones area (ASHRAE Guideline 36-2021 sections 5.2 and 5.3)

Scope: multiple-zone VAV AHU with cooling-only and reheat VAV terminal units. Basis: the printed standard (PDF page = printed page + 2), clause by clause.
Status: FULL = implemented with the standard's default values, equations, delays and conditional logic; PARTIAL / NOT-IN-PT / NOT-APPLICABLE-OUT-OF-SCOPE say why.
Verification: block graphs in tools/prog_zones.py executed with tools/ddcsim.py and compared with tests/ref_zones.py (tests/test_zones.py). ddcsim models the documented block semantics, NOT the Optergy engine; nothing was run on a controller.

Totals (138 clauses): FULL 118, PARTIAL 14, NOT-IN-PT 0, NOT-APPLICABLE-OUT-OF-SCOPE 6.

Programs: g36_zone_sp, g36_zone_loops, g36_zone_alarm, g36_zone_vent, g36_zone_tav (one instance per zone). Shared points: interfaces/zones.md.

## Section 3.1.1 values the zones depend on (p.4-6)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 3.1.1.1.a | Default zone setpoints by zone type per Table 3.1.1.1 (VAV 21/24/16/32 C). | FULL | g36_zone_sp: par occ_htg, occ_clg, un_htg, un_clg | VAV row is the default. Mechanical/electrical (18/29/18/29) and networking (18/24/18/24) rows are applied by editing the four parameters of that zone. CAVEAT: has_adj defaults to 1, so the 22-27 C / 18-22 C limits of 5.3.2.5.b clip the scheduled occupied value (R1); a zone configured with the mechanical/electrical row (occ_clg 29) or networking row must also set has_adj = 0 (or widen the limits), otherwise 29 C is clipped to 27 C. [Integration] un_htg / un_clg are shared keys zone.un_htg / zone.un_clg read by g36_zone_group_member (single source). |
| 3.1.1.2.a.1-2 | 62.1: designer gives Vbz-A (Az x Ra) and Vbz-P (Pz x Rp). | FULL | g36_zone_vent: par vbz_a, vbz_p | Designer values; defaults 20 and 40 L/s are placeholders. |
| 3.1.1.2.a.3-4 | 62.1: designer gives EzH and EzC. | FULL | g36_zone_vent: par ezh, ezc | Defaults 0.8 and 1.0 (5.2.1.3.b). |
| 3.1.1.2.a.5 | 62.1: designer indicates where occupied-standby is allowed. | FULL | g36_zone_vent: par standby_ok | Per zone BV. |
| 3.1.1.2.b.1-3 | Title 24: designer gives Vocc-min, Varea-min and where standby is allowed. | FULL | g36_zone_vent: par vocc_min, varea_min, standby_ok | Placeholders 40 and 20 L/s. |
| 3.1.1.2 (note) | Occupied-standby is a zonal subset of Occupied Mode, not a zone-group mode. | FULL | g36_zone_vent: standby handled inside f.2/f.3, mode input unchanged |  |
| 3.1.1.2 (editor) | Engineer selects 62.1 or Title 24 logic, delete the other. | FULL | g36_zone_vent: par vent_t24 | Both implemented behind one configuration switch (BV). Known limitation: both calculation chains always run; the unused option's published outputs (62.1: zone.voz, ez, vbza_star, vbzp_star; Title 24: zone.abs_oa_min, des_oa_min) are not forced to 0, so an AHU consumer must read only the set matching vent_t24. |
| 3.1.1.3 | CO2 setpoints are the designer's; guidance formula and Informative Table 3.1.1.3 / Title 24 1000 ppm. | PARTIAL | g36_zone_vent: par co2_sp_621 (default 894 = office), co2_sp_t24 (default 1000) | Setpoint is a per-zone parameter; the 0.9(COA + 8400 Ez m/(Rp + Ra Az/Pz)) design calculation is NOT in the PT (designer step), reproduced in tests/ref_zones.py and checked against the office value 894. |

## 5.2.1 Zone minimum outdoor air and minimum airflow setpoints (p.57-63)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.2.1.1 | Zone minimum outdoor airflows and setpoints are calculated per the governing standard. | FULL | g36_zone_vent |  |
| 5.2.1.2 | Vmin comes from Section 3.1.2 (scheduled value or AUTO). | FULL | g36_zone_vent: par vmin_auto, vmin_sched; out vmin | Terminal-unit design values Vcool-max etc. are owned by the VAV program (IN zone.vcool_max). |
| 5.2.1.3.a | 62.1: use the zone ventilation setpoints of 3.1.1.2. | FULL | g36_zone_vent |  |
| 5.2.1.3.b.1 | DAT <= zone temperature: Ez = EzC (default 1.0). | FULL | g36_zone_vent: Within(DAT-Tz <= 0) -> ez | Equality selects EzC (R9). Cooling-only box has no DAT sensor: wire IN zone.dat to the AHU supply air temperature (R12). |
| 5.2.1.3.b.2 | DAT > zone temperature: Ez = EzH (default 0.8). | FULL | g36_zone_vent: ez | Same. |
| 5.2.1.3.c | Normal values Vbz-P* = Vbz-P and Vbz-A* = Vbz-A. | FULL | g36_zone_vent: vbzp_star, vbza_star |  |
| 5.2.1.3.d.1 | AUTO Vmin = Voz when the AHU has supplied 100 % OA for 10 min. | FULL | g36_zone_vent: DOM 600 s on IN ahu.oa100 | Needs the AHU area to publish ahu.oa100 (OA damper fully open and RA damper fully closed). |
| 5.2.1.3.d.2 | AUTO Vmin = 1.5 x Voz when the AHU is not supplying 100 % OA. | FULL | g36_zone_vent: par auto_mult | Literal: d.2 applies only while the AHU is NOT on 100 % OA; AUTO with the AHU on 100 % OA for less than 10 min falls through to d.3 (scheduled Vmin = par vmin_sched), see R7. Gemini round: aligned. |
| 5.2.1.3.d.3 | Otherwise Vmin is the entered value. | FULL | g36_zone_vent: par vmin_sched when vmin_auto = 0 |  |
| 5.2.1.3.e | Vmin* equals Vmin except as 5.2.1.3.f modifies it. | FULL | g36_zone_vent: vmin_star | Not clamped to Vcool-max (R14), the standard does not clamp. |
| 5.2.1.3.f | Voz = (Vbz-A* + Vbz-P*)/Ez with the modifications below in priority order. | FULL | g36_zone_vent: voz | Ez guarded at >= 0.01 against divide by zero. |
| 5.2.1.3.f.1 | Mode other than Occupied, or window open: Vbz-P* = Vbz-A* = Vmin* = 0. | FULL | g36_zone_vent: z12 | Mode is the zone-group mode (IN zone.mode). |
| 5.2.1.3.f.2 | Occupancy sensor, unpopulated, standby permitted: all zero. | FULL | g36_zone_vent: z2 |  |
| 5.2.1.3.f.3 | Occupancy sensor, unpopulated, standby not permitted: Vbz-P* = 0, Vmin* = Vmin. | FULL | g36_zone_vent: z3 |  |
| 5.2.1.3.f.4.i | Zone with CO2 sensor uses the 3.1.1.2 CO2 setpoints. | FULL | g36_zone_vent: par has_co2, co2_sp_621 | 5.2.1.3.f.4.i cites 3.1.1.2.b.3 but CO2 setpoints are 3.1.1.3; implemented per 3.1.1.3. |
| 5.2.1.3.f.4.ii | Occupied: P-only loop, 0 % at setpoint - 200 ppm to 100 % at setpoint. | FULL | g36_zone_vent: 2P-LC + HLL -> co2_loop |  |
| 5.2.1.3.f.4.iii | Loop disabled, output zero when not Occupied Mode. | FULL | g36_zone_vent: multiply by Occupied flag |  |
| 5.2.1.3.f.4.iv | Cooling-only, reheat, series FPB, dual-duct terminal types use the series/parallel reset (iv). | PARTIAL | g36_zone_vent | Implemented for cooling-only and reheat boxes (the scope). Series fan-powered and dual-duct types are out of scope; the logic is the same. |
| 5.2.1.3.f.4.iv.a | CO2 loop resets Vmin* (Vmin to Vcool-max) and Vbz-P* (0 to Vbz-P) in parallel, 0-100 %. | FULL | g36_zone_vent: vco2, pnorm | Figure 5.2.1.3-1 endpoints verified in tests. Known limitation: AUTO Vmin = Voz and Voz contains the CO2-reset Vbz-P*, so the lower end of the Vmin* reset moves with the CO2 loop (the standard is silent; mathematically consistent). |
| 5.2.1.3.f.4.v | Parallel fan-powered units: VCO2-max depends on zone state and fan airflow. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Parallel fan-powered boxes are not in scope. |
| 5.2.1.3.f.4.vi | SZVAV AHUs: MinOAsp = Voz, CO2 resets Vbz-P*. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Single-zone VAV is not in scope. |
| Fig 5.2.1.3-1/2/3 | Reset graphs of Vmin* and Vbz-P* against CO2 loop output. | PARTIAL | g36_zone_vent | Figure 5.2.1.3-1 (VAV) is FULL; -2 (parallel FPB) and -3 (SZVAV) are out of scope. |
| 5.2.1.4.a | Title 24: use the zone ventilation setpoints of 3.1.1.2. | FULL | g36_zone_vent |  |
| 5.2.1.4.b.1.i | Zone-Abs-OA-min is zero when the window is open. | FULL | g36_zone_vent: zabs | No mode condition (literal); the same holds for Vmin* of 5.2.1.4.d (see there). |
| 5.2.1.4.b.1.ii | Zero when occupancy sensor unpopulated and standby permitted. | FULL | g36_zone_vent: zabs |  |
| 5.2.1.4.b.1.iii | Varea-min if the zone has a CO2 sensor. | FULL | g36_zone_vent: zabs |  |
| 5.2.1.4.b.1.iv | Zone-Des-OA-min otherwise. | FULL | g36_zone_vent: zabs |  |
| 5.2.1.4.b.2.i | Zone-Des-OA-min zero when the window is open. | FULL | g36_zone_vent: zdes |  |
| 5.2.1.4.b.2.ii | Zero when unpopulated and standby permitted. | FULL | g36_zone_vent: zdes |  |
| 5.2.1.4.b.2.iii | Otherwise the larger of Varea-min and Vocc-min. | FULL | g36_zone_vent: zdes |  |
| 5.2.1.4.c.1-2 | Vmin = Zone-Abs-OA-min if AUTO, else entered value. | FULL | g36_zone_vent: vmin24 |  |
| 5.2.1.4.d (lead) | Vmin* = Vmin except as noted, in priority order. | FULL | g36_zone_vent: v24 |  |
| 5.2.1.4.d.1 | Occupancy sensor and standby permitted: Vmin* = 0 when unpopulated. | FULL | g36_zone_vent: v24 |  |
| 5.2.1.4.d.2 | Window switch: Vmin* = 0 when open. | FULL | g36_zone_vent: v24 |  |
| 5.2.1.4.d.3.i | CO2 sensor uses the CO2 setpoints (1000 ppm, 3.1.1.3). | FULL | g36_zone_vent: par co2_sp_t24 |  |
| 5.2.1.4.d.3.ii | Occupied: P-only loop 0 % at setpoint - 200 ppm to 100 % at setpoint. | FULL | g36_zone_vent: co2_loop |  |
| 5.2.1.4.d.3.iii | Loop disabled and zero when not Occupied Mode. | FULL | g36_zone_vent: co2_loop |  |
| 5.2.1.4.d.3.iv | Terminal types covered by the cooling-only/reheat reset (iv). | PARTIAL | g36_zone_vent | Cooling-only and reheat implemented; series FPB and dual-duct out of scope. |
| 5.2.1.4.d.3.iv.a | Vmin* from Vmin (0 %) to Vcool-max (50 %); 50-100 % used by the AHU. | FULL | g36_zone_vent: v24c; co2_loop exported | Figure 5.2.1.4-1 verified in tests. The AHU consumes zone.co2_loop (AHU area). 5.2.1.4.d has no mode condition (literal reading): Vmin* is not zeroed outside Occupied Mode here; the VAV tables (5.5.4/5.6.4) must zero Vmin in Unoccupied Mode. |
| 5.2.1.4.d.3.v | Parallel fan-powered units. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Out of scope. |
| 5.2.1.4.d.3.vi | SZVAV: MinOAsp reset from CO2 loop. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Out of scope. |

## 5.2.2 Time-averaged ventilation (p.64)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.2.2.1 (lead) | When Vspt is nonzero and below the lowest controllable setpoint Vm, PWM the setpoint. | FULL | g36_zone_tav: tav_active | Vm is a per-box design value (placeholder 20 L/s). |
| 5.2.2.1.a | TAVratio = Vspt/Vm. | FULL | g36_zone_tav |  |
| 5.2.2.1.b | Total cycle time 15 min (adjustable). | FULL | g36_zone_tav: par tct_min |  |
| 5.2.2.1.c | Open period: Vspt* = Vm for OP, the larger of items d and e. | FULL | g36_zone_tav: op |  |
| 5.2.2.1.d | 1.5 min. | FULL | g36_zone_tav: par op_min |  |
| 5.2.2.1.e | TCT x TAVratio. | FULL | g36_zone_tav |  |
| 5.2.2.1.f | Closed period CP = TCT - OP, Vspt* = 0, damper loop disabled with output 0; last open position restored before re-enabling the loop. | PARTIAL | g36_zone_tav: vspt_star, tav_closed, tav_last_pos | This program publishes the closed flag and the held position. Disabling the damper loop and re-commanding the held position must be done in the VAV damper program (other area), see interfaces/zones.md. [Integration] Consumer half is in g36_vav_*_loops (damper loop enabled only when Vspt>0 AND NOT zone.tav_closed; PID start = zone.tav_last_pos/2, no rate limit in TAV). tav_last_pos is held through the first scan of every open period so the result does not depend on the program order. Verified on the assembled programs, both scan orders: tests/test_system.py test_tav_damper_handoff_*. Status: PARTIAL for the zones area alone (it only publishes the flags); FULL for the integrated system (zones + VAV). |
| 5.2.2.1.g | Open and closed periods alternate until Vspt exceeds Vm. | FULL | g36_zone_tav: open/closed latch | Exit is Vspt >= Vm (the standard says until Vspt is greater than Vm); at equality TAVratio = 1, OP = TCT, i.e. effectively open: immaterial. |
| 5.2.2.1.h | First open period RNDM x OP, RNDM random 0-1 or fixed manually per unit. | FULL | g36_zone_tav: par rndm | Manual (fixed per unit) option the standard permits; no random generator in the PT. RNDM = 0 gives a 1-2 scan open pulse at entry (R13). Set distinct values 0-1 per box. |
| 5.2.2.2 | In TAV mode the active airflow setpoint is overridden to Vspt*. | PARTIAL | g36_zone_tav: vspt_star | Output provided; the VAV program must use it as the active setpoint. [Integration] g36_vav_*_loops uses zone.vspt_star as the active airflow setpoint while zone.tav_active (checked in tests/test_system.py test_tav_damper_handoff_*). PARTIAL for the zones area alone, FULL for the integrated system. |
| 5.2.2.3.a | CO2 < 300 ppm, or Unoccupied > 2 h and CO2 > 600 ppm: Level 3 alarm identifying the sensor as possibly uncalibrated. | PARTIAL | g36_zone_vent: alm_co2_cal | Logic FULL. Alarm text and sensor identification come from the point Name and the Proton alarm configuration, not from this program. 'Unoccupied Mode' read as mode 6 only (R11); the < 300 ppm branch has no entry delay (5 s exit hysteresis only). |
| 5.2.2.3.b | CO2 > setpoint + 10 % for 10 min: Level 3 alarm. | FULL | g36_zone_vent: alm_co2_hi | Suppressed by maintenance mode, air-side SystemOK (AHU, box) false and box in alarm (5.1.19.5.c, 5.1.19.6; inputs ahu.system_ok, zone.system_ok, zone.box_in_alarm); tests/test_zones.py test_co2_alarms_suppressed_by_air_side_and_box_5_1_19. |

## 5.3.2 Setpoints (p.65-67)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.3.1 | Applies to single-zone systems and subzones such as VAV boxes. | FULL | all zone programs | VAV boxes only (scope). |
| 5.3.2.1 | Zone setpoints per 3.1.1.1. | FULL | g36_zone_sp |  |
| 5.3.2.2 | Separate occupied and unoccupied heating and cooling setpoints per zone. | FULL | g36_zone_sp: 4 parameters |  |
| 5.3.2.3 (lead) | Active setpoints determined by the Zone Group operating mode. | FULL | g36_zone_sp: IN zone.mode | The mode itself is produced by the zone-group (5.4.6) area. |
| 5.3.2.3.a | Occupied setpoints in Occupied, Warm-up and Cool-down. | FULL | g36_zone_sp: occset |  |
| 5.3.2.3.b | Unoccupied setpoints in Unoccupied, Setback and Setup. | FULL | g36_zone_sp: occset |  |
| 5.3.2.4.a | Heating setpoint may not exceed cooling setpoint minus 0.5 C. | FULL | g36_zone_sp: thtg = min(h3, tclg - sep) | Heating gives way (R2). Applied last, highest priority (5.3.2.10.a). |
| 5.3.2.4.b | Unoccupied heating setpoint may not exceed occupied heating setpoint. | FULL | g36_zone_sp: un_h | Reading: compared with the scheduled occupied value, not the active (locally adjusted) one; e.g. with the Networking row (24/24) an occupant raising occupied cooling to 27 C leaves unoccupied cooling at 24 C. |
| 5.3.2.4.c | Unoccupied cooling setpoint may not be below occupied cooling setpoint. | FULL | g36_zone_sp: un_c | Same. |
| 5.3.2.5 (lead) | Where the zone has a local adjustment knob/button. | FULL | g36_zone_sp: par has_adj |  |
| 5.3.2.5.a | Occupant offsets are persistent software points; used offset adjusted by limits and modes. | PARTIAL | g36_zone_sp: IN adj_clg, adj_htg, adj_sgl | Used offset is limited and mode-gated. Persistence across a restart depends on the AV store (UNCONFIRMED); the points are not reset by the program. |
| 5.3.2.5.b | Adjustment limitable in software. | FULL | g36_zone_sp: limit parameters | Limits applied to the active occupied setpoint when has_adj = 1 (R1). |
| 5.3.2.5.b.1 | Default active occupied cooling limited 22-27 C. | FULL | g36_zone_sp: lim_clg_lo, lim_clg_hi |  |
| 5.3.2.5.b.2 | Default active occupied heating limited 18-22 C. | FULL | g36_zone_sp: lim_htg_lo, lim_htg_hi |  |
| 5.3.2.5.c | Heating and cooling independently adjustable; single-setpoint stat moves both equally within limits. | FULL | g36_zone_sp: par single_adj |  |
| 5.3.2.5.d | Adjustment affects occupied setpoints in Occupied, Warm-up, Cool-down only. | FULL | g36_zone_sp: h1/c1 select |  |
| 5.3.2.5.e | At onset of demand limiting the local adjustment is frozen for the event. | FULL | g36_zone_sp: hold_h, hold_c |  |
| 5.3.2.6 | Cooling setpoints increased at demand limit; operator can exempt a zone; not cumulative. | FULL | g36_zone_sp: IN dl_level, par dl_exempt | Demand-limit level (0-3) is produced by the zone-group/building area. Applies in every mode (R10). |
| 5.3.2.6.a | Level 1: +0.5 C. | FULL | g36_zone_sp: par dlc_1 |  |
| 5.3.2.6.b | Level 2: +1 C. | FULL | g36_zone_sp: par dlc_2 |  |
| 5.3.2.6.c | Level 3: +2 C. | FULL | g36_zone_sp: par dlc_3 |  |
| 5.3.2.7 | Heating setpoints decreased at demand limit; exemption; not cumulative. | FULL | g36_zone_sp |  |
| 5.3.2.7.a | Level 1: -0.5 C. | FULL | g36_zone_sp: par dlh_1 |  |
| 5.3.2.7.b | Level 2: -1 C. | FULL | g36_zone_sp: par dlh_2 |  |
| 5.3.2.7.c | Level 3: -2 C. | FULL | g36_zone_sp: par dlh_3 |  |
| 5.3.2.8 | Window open: heating setpoint 4 C, cooling 49 C; Level 4 alarm when open outside Occupied Mode. | FULL | g36_zone_sp: win; g36_zone_alarm: alm_win | Alarm has no entry delay, 5 s exit, 7 day post-exit suppression. |
| 5.3.2.9 (lead) | Zones with an occupancy switch. | FULL | g36_zone_sp: par has_occsens |  |
| 5.3.2.9.a | Unpopulated 5 min continuously in Occupied Mode: heating -0.5 C, cooling +0.5 C. | FULL | g36_zone_sp: os_on | Offset cleared when the mode leaves Occupied (R3). |
| 5.3.2.9.b | Populated 1 min continuously: restore previous setpoints. | FULL | g36_zone_sp: t_pop -> latch reset |  |
| 5.3.2.10.a | Overlap restriction has highest priority. | FULL | g36_zone_sp: last block |  |
| 5.3.2.10.b | Absolute limits on local adjustment. | FULL | g36_zone_sp | FULL under reading R4: the list order a > b > c > d > e is kept (overlap restriction is applied last = highest priority; limits b clamp the local-adjustment stage; window c sits above demand limit d and below b). b is a limit ON LOCAL ADJUSTMENT, so it does not clip the window setpoint (49 C) or demand-limit raises above 27 C (a literal clip would defeat 5.3.2.8). Gemini round: documented reading, no code change. |
| 5.3.2.10.c | Window switches. | FULL | g36_zone_sp | Overrides demand limit, occupancy and adjustment (reading R4: the absolute limits of b do not clip it). Gemini round: documented reading, not an inversion of the list order. |
| 5.3.2.10.d | Demand limit. | FULL | g36_zone_sp |  |
| 5.3.2.10.d.1 | Occupancy-sensor change is added to demand-limit change. | FULL | g36_zone_sp: h2, c2 |  |
| 5.3.2.10.d.2 | Local adjustment frozen at onset of demand limiting; further changes ignored. | FULL | g36_zone_sp: hold_h, hold_c |  |
| 5.3.2.10.e | Scheduled setpoints by Zone Group mode (lowest priority). | FULL | g36_zone_sp: h1, c1 |  |
| 5.3.3 | Thermostat override buttons call Occupied Mode for the Zone Group for 60 min. | FULL | g36_zone_sp: ovr_active | Re-press restarts the 60 min. The zone-group area ORs zone.ovr_active into the occupied-mode call (5.4.6.1). |

## 5.3.4 Control loops and 5.3.5 Zone state (p.67-68)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.3.4.1 | Two separate loops, Cooling Loop and Heating Loop, maintain space temperature at setpoint. | FULL | g36_zone_loops |  |
| 5.3.4.1.a | Heating loop enabled when Tz below heating setpoint, disabled when above and output zero for 30 s. | FULL | g36_zone_loops: Latch + DOM 30 s | Strict comparison (R5). |
| 5.3.4.1.b | Cooling loop enabled when Tz above cooling setpoint, disabled when below and output zero for 30 s. | FULL | g36_zone_loops |  |
| 5.3.4.2 | Cooling loop output is a software point 0 % to 100 %. | FULL | g36_zone_loops: loop_c |  |
| 5.3.4.3 | Heating loop output is a software point 0 % to 100 %. | FULL | g36_zone_loops: loop_h |  |
| 5.3.4.4 | PI (not P-only), Ki small relative to Kp, operator adjustable gains. | FULL | g36_zone_loops: par kp_c, ki_c, kp_h, ki_h | Defaults 25 and 2 are placeholders (the standard gives none); Kd = 0 per 5.1.8.2. |
| 5.3.4.5 | Other sections use the loop outputs. | FULL | g36_zone_loops: exported zone.loop_c, zone.loop_h |  |
| 5.3.5.1 | Heating: heating loop nonzero and cooling loop zero. | FULL | g36_zone_loops: st_htg |  |
| 5.3.5.2 | Cooling: cooling loop nonzero and heating loop zero. | FULL | g36_zone_loops: st_clg |  |
| 5.3.5.3 | Deadband when neither. | FULL | g36_zone_loops: state | Includes both loops nonzero. |

## 5.3.6 Zone alarms (p.68)

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.3.6.1.a.1 | Tz 2 C above cooling setpoint for 10 min: Level 4. | FULL | g36_zone_alarm: alm_hi4 | 'Above' read as strictly greater (R5). |
| 5.3.6.1.a.2 | Tz 3 C above cooling setpoint for 10 min: Level 3. | FULL | g36_zone_alarm: alm_hi3 |  |
| 5.3.6.1.b.1 | Tz 2 C below heating setpoint for 10 min: Level 4. | FULL | g36_zone_alarm: alm_lo4 |  |
| 5.3.6.1.b.2 | Tz 3 C below heating setpoint for 10 min: Level 3. | FULL | g36_zone_alarm: alm_lo3 |  |
| 5.3.6.1.c.1 | Suppress after a zone setpoint change per 5.1.20. | FULL | g36_zone_alarm: sup_alm_clg/htg | Alarm state is still tracked; announcement is suppressed (R6). |
| 5.3.6.1.c.2 | Suppress while the Zone Group is in Warm-up or Cool-down. | FULL | g36_zone_alarm: wucd |  |
| 5.3.6.1 (notes) | Not suppressed in setup, setback or Unoccupied; delay may be reduced for critical zones. | FULL | g36_zone_alarm: par delay_s | Verified for modes 4, 5, 6. |

## Clauses outside 5.2/5.3 that the above depend on

| Clause | Requirement | Status | Implemented in | Note |
|---|---|---|---|---|
| 5.1.2 | Loops enabled/disabled with the status of the controlled system. | FULL | g36_zone_loops | Loop enable per 5.3.4.1. |
| 5.1.3 | A loop being enabled starts from a neutral value. | PARTIAL | g36_zone_loops: Ki gated to 0 (STUP 0); output forced to 0 while disabled | Output-level neutrality is real (output 0 while disabled). Integral reset relies on 'zero Ki parks the integral at STUP' (GAPS.md: UNCONFIRMED block behaviour); the PID Reset pin is not used. |
| 5.1.8.1 | P-only loops for limiting loops such as zone CO2. | FULL | g36_zone_vent: co2_loop |  |
| 5.1.8.2 | No derivative term. | FULL | g36_zone_loops: Kd = 0 |  |
| 5.1.9 | Loop output rate limit, adjustable, default 25 %/min. | FULL | g36_zone_loops: par rate, tick_s | Zone loops only; step update every 5 s. |
| 5.1.10 | All setpoints, timers, gains adjustable; no fixed scalars except physical constants and conversion factors. | PARTIAL | all | Embedded numbers: unit conversions (60, 100, 0.01), enum decoding (0.5/1.5/2.5), divide guards (0.001/0.01) and the 5 s power-up guard in g36_zone_alarm. |
| 5.1.12.1 | Four alarm levels. | FULL | all alarm outputs | Level is in the point name. |
| 5.1.12.2 | Maintenance mode suppresses all alarms of the device; daily Level 3 reminder. | PARTIAL | g36_zone_alarm, g36_zone_vent: IN zone.maint | Suppression implemented; daily reminder at a scheduled time is NOT implemented. |
| 5.1.12.3.a | Exit hysteresis time default 5 s. | FULL | g36_zone_alarm, g36_zone_vent: par exit_s |  |
| 5.1.12.3.b | Analog percent-of-limit exit hysteresis default 0 %. | FULL | g36_zone_alarm: par exit_pct | Known limitation: percent is applied to the deviation (2 or 3 K), not to the alarm threshold (e.g. 26 C); default 0 % so no effect today. Only the temperature alarms are analog alarms. |
| 5.1.12.4 | Latching defaults: L3 and L4 non-latching. | FULL | all alarm outputs | Only Levels 3 and 4 are used here: no latch. |
| 5.1.12.5.c | Level 3 post-exit suppression 24 h. | PARTIAL | g36_zone_alarm, g36_zone_vent | Value 24 h correct (DOM of 86400 s) but the DOM maximum delay is UNCONFIRMED on the target; PARTIAL until confirmed (alternative: chain a minute counter). |
| 5.1.12.5.d | Level 4 post-exit suppression 7 days. | PARTIAL | g36_zone_alarm | Value 7 d correct (DOM of 604800 s) but the DOM maximum delay is UNCONFIRMED on the target; PARTIAL until confirmed (alternative: chain a minute counter). |
| 5.1.19.5.a | Cooling-water SystemOK false suppresses load high-temperature alarms. | FULL | g36_zone_alarm: IN chw.system_ok | Flag produced by the CHW plant area; unwired default 1. [Integration] System: chw.system_ok is an external designer input (no CHW plant in scope), ahu.system_ok is produced by g36_ahub_alarm, hw.system_ok by g36hw_alarms, the terminal-unit flag (zone.system_ok) and zone.box_in_alarm by the VAV box; the cascade uses the general macro hier_suppress(). tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19. |
| 5.1.19.5.b | Heating-water SystemOK false suppresses load low-temperature alarms. | FULL | g36_zone_alarm: IN hw.system_ok | Same. [Integration] System: chw.system_ok is an external designer input (no CHW plant in scope), ahu.system_ok is produced by g36_ahub_alarm, hw.system_ok by g36hw_alarms, the terminal-unit flag (zone.system_ok) and zone.box_in_alarm by the VAV box; the cascade uses the general macro hier_suppress(). tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19. |
| 5.1.19.5.c | Air-side SystemOK false suppresses all load alarms. | FULL | g36_zone_alarm, g36_zone_vent: IN ahu.system_ok, zone.system_ok, zone.box_in_alarm | Same. The VAV box SystemOK / in-alarm state (5.1.19.6 example) is an air-side source and now also suppresses the CO2 alarms of g36_zone_vent (previously only ahu.system_ok did); tests/test_zones.py test_co2_alarms_suppressed_by_air_side_and_box_5_1_19. [Integration] System: chw.system_ok is an external designer input (no CHW plant in scope), ahu.system_ok is produced by g36_ahub_alarm, hw.system_ok by g36hw_alarms, the terminal-unit flag (zone.system_ok) and zone.box_in_alarm by the VAV box; the cascade uses the general macro hier_suppress(). tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19. |
| 5.1.20.1 (lead) | Time delay after any setpoint change from the difference between the controlled variable at the change and the new setpoint. | FULL | g36_zone_alarm: sp_change helper | Power-up not treated as a change (5 s guard). Reading R15 (Gemini round): any change of the cooling OR heating setpoint delays both the high and the low temperature alarms (sup_alm_clg OR sup_alm_htg); the two flags stay separate outputs. |
| 5.1.19.7 / 5.1.12.2.a | Life-safety and Level 1 alarms are never suppressed by the hierarchy / maintenance mode. | NOT-APPLICABLE-OUT-OF-SCOPE | - | This area has only Level 3 and Level 4 alarms; no life-safety alarm exists here. |
| 5.1.4 | A loop in neutral applies the minimum control effect (dampers/valves closed, etc.). | PARTIAL | g36_zone_loops: output 0 while disabled | Neutral = output 0 % for the zone loops; the downstream consumers (VAV area) map it to minimum airflow / closed valve. |
| 5.1.7 / 5.1.11 | Software points / overridable points conventions. | NOT-APPLICABLE-OUT-OF-SCOPE | - | Not checked clause by clause in this area; points are plain AV/BV with the Proton override facilities; out of scope for this matrix. |
| 5.1.20.1.a | Alarms: 18 min per C, max 120 min. | FULL | g36_zone_alarm: sup_alm_clg/htg | Example p.57 (20 to 21 C, 0.8 C -> '15 min') evaluates to 14.4 min in SI; the printed 15 min comes from 1.5 F x 10 min/F (R8). |
| 5.1.20.1.b | Cooling requests: 9 min per C, max 30 min. | FULL | g36_zone_alarm: sup_req_clg | Flag exported; applying it to request counting is the zone-request area's job. [Integration] System: consumed by g36_vav_*_requests (PAR ext_sup = 1 in the system build); the VAV box own timer is not used. |
| 5.1.20.1.c | Heating requests: 9 min per C, max 30 min. | FULL | g36_zone_alarm: sup_req_htg | Same. |

## Readings and ambiguities (referenced as Rn above)

- R1: 5.3.2.5.b limits are applied to the active occupied setpoint (scheduled + offset) whenever the zone has a local adjustment (has_adj = 1). With has_adj = 0 nothing is limited. A scheduled occupied value outside the limits is therefore clipped when has_adj = 1.
- R2: 5.3.2.4.a does not say which setpoint gives way; the text constrains the heating setpoint, so heating is reduced to cooling - 0.5 C.
- R3: 5.3.2.9 sets the offset 'during the Occupied Mode' and restores only on 1 min populated; the offset is also cleared when the mode leaves Occupied (the unoccupied pair has its own offset-free values).
- R4: 5.3.2.10 hierarchy: the absolute limits (b) restrict the local-adjustment stage only (otherwise the window setpoint of 49 C and demand-limit increases would be clipped); window (c) overrides everything below it; the overlap rule (a) is applied last.
- R5: 'above/below' alarm and loop thresholds are strictly greater/less; the Comparator boundary behaviour is UNCONFIRMED so exact ties are avoided.
- R6: Time-based and hierarchical suppression gate the ANNOUNCEMENT. The entry timer and exit hysteresis keep running, so a condition that persists is announced as soon as the suppression ends. The post-exit timer is started by the true alarm exit only.
- R7: 5.2.1.3.d literal: d.1 AUTO and 100 % OA for 10 min -> Voz; d.2 else AUTO and not on 100 % OA -> 1.5 x Voz; d.3 else the entered Vmin. AUTO with the AHU on 100 % OA for less than 10 min therefore takes d.3 and uses the scheduled Vmin (par vmin_sched) until the 10 min elapse.
- R8: the 5.1.20.1.a example gives 15 min in IP (1.5 F x 10) and 14.4 min in SI (0.8 C x 18). The SI factor is used.
- R9: DAT equal to zone temperature selects EzC ('less than or equal').
- R10: demand-limit adjustments are applied in every mode (the clauses say 'active setpoints for all zones').
- R11: 5.2.2.3.a 'Unoccupied Mode' is mode 6 only (not Setback/Setup); the 'CO2 < 300 ppm' branch has no entry delay.
- R12: 5.2.1.3.b needs the DAT at the terminal unit; a cooling-only box has no discharge sensor, so the AHU supply air temperature is wired to zone.dat.
- R13: RNDM = 0 produces a 1-2 scan open pulse at TAV entry (zero-length first open period); use RNDM > 0.
- R15: 5.1.20.1 / 5.3.6.1.c.1 'any change in setpoint': a change of either the cooling or the heating setpoint starts its own timer (18 min/K, max 120 min as printed in 5.1.20.1.a) and either timer suppresses both the high and the low temperature alarms.
- R14: Vmin* is not clamped to Vcool-max (the standard does not clamp); the VAV program applies Table 5.5.4/5.6.4 endpoints.
