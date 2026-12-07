# Interface of area ahu_a (programs g36_ahu_mode_fan, g36_ahu_sp_reset, g36_ahu_sat_reset)

Shared points use FIXED instances, reserved by this area: **AV 400-487 and BV 400-418** (local scratch/params start at AV 500 / BV 420 and stay below 1000; other agents must not allocate in AV 400-499 / BV 400-419 or must reuse these numbers). A consumer pre-seeds its registry with the same instances (`prog_ahu_a.IFACE` is the machine-readable source). Units SI. Enum for modes: 1 Occ, 2 WarmUp, 3 CoolDown, 4 Setback, 5 Setup, 6 Unocc.

## Work split with ahu_b

- ahu_a: 5.15, 5.16.1 (fan start/stop, Vps, static-pressure reset and control), 5.16.2.1, 5.16.2.2 (SAT setpoint + T-max T&R), the SAT control loop itself and the heating-coil / cooling-coil legs of Figure 5.16.2.3, the AHU-side summation of zone requests with Importance-Multiplier and request-hours (5.1.14.2).
- ahu_b: damper legs of 5.16.2.3 (economizer, return, relief) and everything from 5.16.3 on (OA setpoints, min OA control, relief/return fans, freeze protection, alarms 5.16.13, AFDD 5.16.14, overrides 5.16.15, plant requests 5.16.16). ahu_b must read `ahu.sat_loop`, `ahu.sat_x1`, `ahu.sat_x2` for its damper legs (economizer leg starts at X1 from minimum, all damper legs finish by X2 where the cooling coil starts) and `ahu.f_*`/`ahu.mode`/`ahu.sf_run`.
- ahu_b must write the final coil outputs after freeze override from `ahu.htg_coil_loop` / `ahu.clg_coil_loop`, and must drive `ahu.sf_lockout` (freeze stage 3 fan shutdown, high-static trip) which ahu_a ANDs into the supply fan command.

## Shared points (fixed addresses)

### OUT (produced by ahu_a, consumed by others)

| Key | Point | Name | Unit | Default | Role | Producer / consumer | Note |
|---|---|---|---|---|---|---|---|
| `ahu.f_occ` | BV-400 | AHU mode flag Occupied (exclusive, 5.15.1 hierarchy) |  | 0 | OUT | g36_ahu_mode_fan |  |
| `ahu.f_cd` | BV-401 | AHU mode flag Cooldown (exclusive, 5.15.1 hierarchy) |  | 0 | OUT | g36_ahu_mode_fan |  |
| `ahu.f_su` | BV-402 | AHU mode flag Setup (exclusive, 5.15.1 hierarchy) |  | 0 | OUT | g36_ahu_mode_fan |  |
| `ahu.f_wu` | BV-403 | AHU mode flag Warmup (exclusive, 5.15.1 hierarchy) |  | 0 | OUT | g36_ahu_mode_fan |  |
| `ahu.f_sb` | BV-404 | AHU mode flag Setback (exclusive, 5.15.1 hierarchy) |  | 0 | OUT | g36_ahu_mode_fan |  |
| `ahu.f_un` | BV-405 | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) |  | 0 | OUT | g36_ahu_mode_fan |  |
| `ahu.sf_cmd` | BV-406 | Supply fan start/stop command |  | 0 | OUT | g36_ahu_mode_fan | 4.6 DO: supply fan start/stop |
| `ahu.sf_run` | BV-407 | Supply fan proven ON |  | 0 | OUT | g36_ahu_mode_fan | 5.1.6: status matches command |
| `ahu.alm_rh_sp` | BV-412 | Level 4 alarm: a zone drives static pressure requests (Cum%RH > 70) |  | 0 | OUT | g36_ahu_sp_reset |  |
| `ahu.alm_rh_sat` | BV-413 | Level 4 alarm: a zone drives cooling SAT requests (Cum%RH > 70) |  | 0 | OUT | g36_ahu_sat_reset |  |
| `ahu.mode` | AV-400 | AHU mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | OUT | g36_ahu_mode_fan |  |
| `ahu.vps` | AV-401 | Supply airflow Vps (sum of VAV box airflow or AFMS) | L/s | 0 | OUT | g36_ahu_mode_fan | 5.16.1.1.c |
| `ahu.dsp_sp` | AV-403 | Duct static pressure setpoint | Pa | 120 | OUT | g36_ahu_sp_reset | T&R output, Table 5.16.1.2 |
| `ahu.sf_speed` | AV-404 | Supply fan speed command | % | 0 | OUT | g36_ahu_sp_reset | 4.6 AO: supply fan speed |
| `ahu.R_sp` | AV-407 | AHU total static pressure reset requests R (after multipliers) | # | 0 | OUT | g36_ahu_sp_reset |  |
| `ahu.R_sat` | AV-408 | AHU total cooling SAT reset requests R (after multipliers) | # | 0 | OUT | g36_ahu_sat_reset | also what ahu_b sends upstream as AHU system requests is NOT this value (see 5.16.16) |
| `ahu.sat_sp` | AV-409 | Supply air temperature setpoint | C | 18 | OUT | g36_ahu_sat_reset | 5.16.2.2 |
| `ahu.tmax` | AV-410 | T-max (T&R output between Min_ClgSAT and Max_ClgSAT) | C | 18 | OUT | g36_ahu_sat_reset | 5.16.2.2.b.1 |
| `ahu.sat_loop` | AV-411 | SAT control loop signal 0-100 (Figure 5.16.2.3 x-axis; deadband = X1) | % | 30 | OUT | g36_ahu_sat_reset |  |
| `ahu.htg_coil_loop` | AV-412 | Heating coil command from SAT loop (before freeze override) | % | 0 | OUT | g36_ahu_sat_reset |  |
| `ahu.clg_coil_loop` | AV-413 | Cooling coil command from SAT loop (before freeze override) | % | 0 | OUT | g36_ahu_sat_reset |  |

### IN (ahu_a needs these from other areas / field)

| Key | Point | Name | Unit | Default | Role | Producer / consumer | Note |
|---|---|---|---|---|---|---|---|
| `ahu.sf_lockout` | BV-408 | Supply fan forced off by protection (freeze stage 3, high static etc.) |  | 0 | IN | ahu_b | from ahu_b freeze protection (5.16.12.3) / other safeties |
| `ahu.system_ok` | BV-409 | SystemOK (5.1.19) for request-hours accumulators |  | 1 | IN | operator/alarm program | default TRUE; 5.1.19 hierarchical alarm suppression is not implemented in ahu_a |
| `ahu.sf_status` | BV-410 | Supply fan status (DI, VFD status) |  | 0 | IN | field DI | 4.6 DI: supply fan status |
| `ahu.rh_reset` | BV-411 | Request-hours global reset command (5.1.14.2.a.5.ii) |  | 0 | IN | operator |  |
| `ahu.dsp` | AV-402 | Duct static pressure (DSP) | Pa | 0 | IN | field AI | 4.6 AI: duct static pressure |
| `ahu.sat` | AV-405 | Supply air temperature | C | 13 | IN | field AI | 4.6 AI: supply air temperature |
| `site.oat` | AV-406 | Outdoor air temperature | C | 10 | IN | field AI / site | 4.6 AI: outdoor air temperature |
| `ahu.sf_flow_afms` | AV-422 | Supply AFMS airflow (optional) | L/s | 0 | IN | field AI |  |
| `zone.mode1` | AV-430 | Zone group 1 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | IN | zone agent | unused slots stay at 6 (Unoccupied) |
| `zone.mode2` | AV-431 | Zone group 2 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | IN | zone agent | unused slots stay at 6 (Unoccupied) |
| `zone.mode3` | AV-432 | Zone group 3 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | IN | zone agent | unused slots stay at 6 (Unoccupied) |
| `zone.mode4` | AV-433 | Zone group 4 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | IN | zone agent | unused slots stay at 6 (Unoccupied) |
| `zone.vact1` | AV-440 | Zone 1 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p1` | AV-450 | Zone 1 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat1` | AV-460 | Zone 1 cooling SAT reset requests | # | 0 | IN | zone agent |  |
| `zone.vact2` | AV-441 | Zone 2 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p2` | AV-451 | Zone 2 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat2` | AV-461 | Zone 2 cooling SAT reset requests | # | 0 | IN | zone agent |  |
| `zone.vact3` | AV-442 | Zone 3 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p3` | AV-452 | Zone 3 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat3` | AV-462 | Zone 3 cooling SAT reset requests | # | 0 | IN | zone agent |  |
| `zone.vact4` | AV-443 | Zone 4 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p4` | AV-453 | Zone 4 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat4` | AV-463 | Zone 4 cooling SAT reset requests | # | 0 | IN | zone agent |  |
| `zone.vact5` | AV-444 | Zone 5 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p5` | AV-454 | Zone 5 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat5` | AV-464 | Zone 5 cooling SAT reset requests | # | 0 | IN | zone agent |  |
| `zone.vact6` | AV-445 | Zone 6 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p6` | AV-455 | Zone 6 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat6` | AV-465 | Zone 6 cooling SAT reset requests | # | 0 | IN | zone agent |  |
| `zone.vact7` | AV-446 | Zone 7 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p7` | AV-456 | Zone 7 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat7` | AV-466 | Zone 7 cooling SAT reset requests | # | 0 | IN | zone agent |  |
| `zone.vact8` | AV-447 | Zone 8 measured box airflow | L/s | 0 | IN | zone agent | re-point to remote <dev>:AV-n |
| `zone.r_p8` | AV-457 | Zone 8 static pressure reset requests | # | 0 | IN | zone agent | 5.14.x / 5.6 request output |
| `zone.r_sat8` | AV-467 | Zone 8 cooling SAT reset requests | # | 0 | IN | zone agent |  |

### PAR (operator/design parameters, owned by ahu_a, readable by others)

| Key | Point | Name | Unit | Default | Role | Producer / consumer | Note |
|---|---|---|---|---|---|---|---|
| `ahu.perim_reheat` | BV-414 | VAV-reheat boxes on perimeter zones (1 yes) |  | 1 | PAR | g36_ahu_mode_fan | 5.16.1.1.b: fan also runs in Setback/Warmup when 1 |
| `ahu.has_sf_status` | BV-415 | Supply fan status DI installed (1 yes, 0 = proven follows command) |  | 1 | PAR | g36_ahu_mode_fan |  |
| `ahu.use_afms` | BV-416 | Use supply AFMS for Vps instead of VAV box totalisation |  | 0 | PAR | g36_ahu_mode_fan | 5.16.1.1.c may be deleted when a supply AFMS exists |
| `ahu.sat_wusb35` | BV-417 | Warmup/Setback SAT setpoint = 35 C (1 yes; 0 for DFDD / fan-powered-box AHU off in warmup) |  | 1 | PAR | g36_ahu_sat_reset | 5.16.2.2.d editor note |
| `ahu.has_htg` | BV-418 | AHU has a heating coil (1 yes) |  | 1 | PAR | g36_ahu_sat_reset | 5.16.2.3 'heating coil (if applicable)' |
| `ahu.sat_x1` | AV-414 | SAT loop signal X1: heating coil reaches 0 % (= deadband, economizer at minimum) | % | 30 | PAR | g36_ahu_sat_reset | 5.16.2.3.c: representative, contractor adjusts; ahu_b starts the economizer leg here |
| `ahu.sat_x2` | AV-415 | SAT loop signal X2: cooling coil starts opening (economizer/return legs finished) | % | 60 | PAR | g36_ahu_sat_reset | 5.16.2.3.c: representative, contractor adjusts; ahu_b must finish its damper legs by here |
| `ahu.min_clg_sat` | AV-416 | Min_ClgSAT lowest cooling SAT setpoint | C | 12 | PAR | g36_ahu_sat_reset | 3.1.4.1.a design input; default = Figure 5.16.2.2 example (p.111) |
| `ahu.max_clg_sat` | AV-417 | Max_ClgSAT highest cooling SAT setpoint | C | 18 | PAR | g36_ahu_sat_reset | 3.1.4.1.b; default = Figure 5.16.2.2 example |
| `ahu.oat_min` | AV-418 | OAT_Min lower end of OAT reset range | C | 16 | PAR | g36_ahu_sat_reset | 3.1.4.1.c; 16 C (60 F) typical |
| `ahu.oat_max` | AV-419 | OAT_Max upper end of OAT reset range | C | 21 | PAR | g36_ahu_sat_reset | 3.1.4.1.d; 21 C (70 F) typical |
| `ahu.max_dsp` | AV-420 | Max_DSP duct design maximum static pressure | Pa | 250 | PAR | g36_ahu_sp_reset | 3.2.1.1 design input; 250 Pa is a PLACEHOLDER, set per project |
| `ahu.min_fan_spd` | AV-421 | Supply fan minimum speed (TAB) | % | 10 | PAR | g36_ahu_sp_reset | 3.2.1.2 TAB value; 10 % (6 Hz) is the standard's TAB-procedure starting value |
| `ahu.sat_wusb_sp` | AV-423 | Warmup/Setback SAT setpoint | C | 35 | PAR | g36_ahu_sat_reset | 5.16.2.2.d: 35 C (95 F) |
| `ahu.mult_p1` | AV-470 | Importance-Multiplier zone 1 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat1` | AV-480 | Importance-Multiplier zone 1 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |
| `ahu.mult_p2` | AV-471 | Importance-Multiplier zone 2 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat2` | AV-481 | Importance-Multiplier zone 2 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |
| `ahu.mult_p3` | AV-472 | Importance-Multiplier zone 3 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat3` | AV-482 | Importance-Multiplier zone 3 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |
| `ahu.mult_p4` | AV-473 | Importance-Multiplier zone 4 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat4` | AV-483 | Importance-Multiplier zone 4 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |
| `ahu.mult_p5` | AV-474 | Importance-Multiplier zone 5 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat5` | AV-484 | Importance-Multiplier zone 5 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |
| `ahu.mult_p6` | AV-475 | Importance-Multiplier zone 6 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat6` | AV-485 | Importance-Multiplier zone 6 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |
| `ahu.mult_p7` | AV-476 | Importance-Multiplier zone 7 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat7` | AV-486 | Importance-Multiplier zone 7 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |
| `ahu.mult_p8` | AV-477 | Importance-Multiplier zone 8 static pressure requests | x | 1 | PAR | g36_ahu_sp_reset | 5.1.14.2.a.1 |
| `ahu.mult_sat8` | AV-487 | Importance-Multiplier zone 8 cooling SAT requests | x | 1 | PAR | g36_ahu_sat_reset | 5.1.14.2.a.1 |

## Required behaviour of the producers ahu_a depends on

- `zone.modeN`: zone-group operating mode per 5.4.6 using the enum above; unused slots 6.
- `zone.r_pN` / `zone.r_satN`: number of static-pressure / cooling-SAT requests from zone N as produced by the zone request sequences (integer 0-3 or per 5.6/5.14 rules), BEFORE the Importance-Multiplier (ahu_a applies it, 5.1.14.2.c).
- `zone.vactN`: measured box airflow (L/s) of zone N.
- `ahu.dsp`, `ahu.sat`, `site.oat`, `ahu.sf_status`: field inputs (4.6 points).
- `ahu.sf_lockout`: BV, TRUE forces the supply fan off (ahu_b freeze stage 3 / safeties).

## 4.6 point list mapping (Multiple-Zone VAV AHU, printed p.29-30)

| 4.6 point | Type | ahu_a point | Status |
|---|---|---|---|
| Supply fan start/stop | DO | `ahu.sf_cmd` BV-406 (re-point output tag to the BO) | implemented |
| Supply fan high static alarm reset (optional) | DO | none | not implemented (hardwired reset; alarm logic is outside ahu_a) |
| Supply fan speed | AO | `ahu.sf_speed` AV-404 (0 % = 0 Hz, 5.1.13.1) | implemented |
| Supply fan status | DI | `ahu.sf_status` BV-410 (+ `ahu.has_sf_status`) | consumed |
| Supply air temperature | AI | `ahu.sat` AV-405 | consumed |
| Duct static pressure | AI | `ahu.dsp` AV-402 | consumed |
| Outdoor air temperature | AI | `site.oat` AV-406 | consumed |
| Cooling signal | AO | `ahu.clg_coil_loop` AV-413 (final value after ahu_b freeze override) | implemented (loop leg) |
| Heating signal | AO | `ahu.htg_coil_loop` AV-412 | implemented (loop leg, if `ahu.has_htg`) |
| Filter pressure drop, heating coil SAT, economizer/return/min-OA dampers, MAT, RAT, OA/min-OA flow, relief and return fan points, building pressure | various | n/a | ahu_b |
