# Interface: zones area (G36-2021 5.2 generic ventilation zones, 5.3 generic thermal zones)

Programs, one instance per zone/VAV box, executed in this order each scan: `g36_zone_sp`, `g36_zone_loops`, `g36_zone_alarm`, `g36_zone_vent`, `g36_zone_tav`
(each producer sits before its consumers). Units SI: C, K, L/s, %, ppm, s. Enumerations: zone group mode `zone.mode` = 1 Occupied, 2 Warm-up, 3 Cool-down,
4 Setback, 5 Setup, 6 Unoccupied (CONVENTIONS.md); zone state `zone.state` = 1 Heating, 2 Deadband, 3 Cooling.
Instance numbers in the tables are offline-registry placeholders from `prog_zones.build_all()`; the KEY is the contract. Every shared key must be mapped to one
instance when the areas are integrated.

## A. What this area PRODUCES (other areas read these)
| Key | Point (offline instance) | Name | Units | Kind | Default | Producer program |
|---|---|---|---|---|---|---|
| `zone.Tclg` | AV-151 | Zone cooling setpoint | C | AV | 24 | sp |
| `zone.Thtg` | AV-152 | Zone heating setpoint | C | AV | 21 | sp |
| `zone.abs_oa_min` | AV-293 | Zone-Abs-OA-min | L/s | AV | 0 | vent |
| `zone.alm_co2_cal` | BV-249 | CO2 sensor may be out of calibration (Level 3) |  | BV | 0 | vent |
| `zone.alm_co2_hi` | BV-259 | CO2 above setpoint plus 10 percent (Level 3) |  | BV | 0 | vent |
| `zone.alm_hi3` | BV-192 | Zone high temperature alarm L3 (Level 3) |  | BV | 0 | alarm |
| `zone.alm_hi4` | BV-183 | Zone high temperature alarm L4 (Level 4) |  | BV | 0 | alarm |
| `zone.alm_lo3` | BV-210 | Zone low temperature alarm L3 (Level 3) |  | BV | 0 | alarm |
| `zone.alm_lo4` | BV-201 | Zone low temperature alarm L4 (Level 4) |  | BV | 0 | alarm |
| `zone.alm_win` | BV-219 | Window open outside occupied mode (Level 4) |  | BV | 0 | alarm |
| `zone.co2_loop` | AV-264 | Zone CO2 control loop output | % | AV | 0 | vent |
| `zone.des_oa_min` | AV-292 | Zone-Des-OA-min | L/s | AV | 0 | vent |
| `zone.ez` | AV-273 | Zone air distribution effectiveness Ez |  | AV | 1 | vent |
| `zone.loop_c` | AV-166 | Cooling loop output | % | AV | 0 | loops |
| `zone.loop_h` | AV-175 | Heating loop output | % | AV | 0 | loops |
| `zone.occ_clg_act` | AV-137 | Occupied cooling setpoint incl. local adjustment | C | AV | 24 | sp |
| `zone.occ_htg_act` | AV-136 | Occupied heating setpoint incl. local adjustment | C | AV | 21 | sp |
| `zone.ovr_active` | BV-122 | Local override active (call for Occupied Mode to zone group) |  | BV | 0 | sp |
| `zone.st_clg` | BV-137 | Zone state cooling flag |  | BV | 0 | loops |
| `zone.st_htg` | BV-138 | Zone state heating flag |  | BV | 0 | loops |
| `zone.state` | AV-184 | Zone state (1 Heating, 2 Deadband, 3 Cooling) | enum | AV | 2 | loops |
| `zone.sup_alm_clg` | BV-164 | Cooling-setpoint alarm suppression active (5.1.20.1.a) |  | BV | 0 | alarm |
| `zone.sup_alm_htg` | BV-165 | Heating-setpoint alarm suppression active (5.1.20.1.a) |  | BV | 0 | alarm |
| `zone.sup_req_clg` | BV-162 | Cooling request suppression active (5.1.20.1.b) |  | BV | 0 | alarm |
| `zone.sup_req_htg` | BV-163 | Heating request suppression active (5.1.20.1.c) |  | BV | 0 | alarm |
| `zone.tav_active` | BV-265 | TAV mode active (Vspt nonzero and below Vm) |  | BV | 0 | tav |
| `zone.tav_closed` | BV-275 | TAV closed period (disable damper loop, output 0) |  | BV | 0 | tav |
| `zone.tav_last_pos` | AV-327 | Damper position held from the previous open period | % | AV | 0 | tav |
| `zone.vbza_star` | AV-266 | Vbz-A* adjusted area component | L/s | AV | 0 | vent |
| `zone.vbzp_star` | AV-267 | Vbz-P* adjusted population component | L/s | AV | 0 | vent |
| `zone.vmin` | AV-301 | Vmin (AUTO or scheduled) | L/s | AV | 0 | vent |
| `zone.vmin_star` | AV-302 | Occupied minimum airflow setpoint Vmin* | L/s | AV | 0 | vent |
| `zone.voz` | AV-274 | Zone outdoor airflow Voz | L/s | AV | 0 | vent |
| `zone.vspt_star` | AV-325 | TAV airflow setpoint Vspt* (use instead of Vspt) | L/s | AV | 0 | tav |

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
| Key | Point (offline instance) | Name | Units | Kind | Default | Consumer program |
|---|---|---|---|---|---|---|
| `ahu.oa100` | BV-220 | AHU supplying 100 % outdoor air now (OA damper fully open, RA damper fully closed) |  | BV | 0 | vent |
| `ahu.system_ok` | BV-139 | Air-side SystemOK (AHU serving this zone) |  | BV | 1 | alarm, vent |
| `chw.system_ok` | BV-140 | Cooling-water SystemOK |  | BV | 1 | alarm |
| `hw.system_ok` | BV-141 | Heating-water SystemOK |  | BV | 1 | alarm |
| `zone.Tz` | AV-155 | Zone temperature | C | AV | 22 | alarm, loops, vent |
| `zone.box_in_alarm` | BV-143 | VAV box in alarm (suppresses all alarms of this zone only, 5.1.19.6 example) |  | BV | 0 | alarm, vent |
| `zone.co2` | AV-239 | Zone CO2 | ppm | AV | 600 | vent |
| `zone.damper` | AV-310 | Damper command (from the VAV program) | % | AV | 0 | tav |
| `zone.dat` | AV-238 | Terminal unit discharge air temperature (cooling-only box: AHU supply air temp) | C | AV | 13 | vent |
| `zone.dl_level` | AV-101 | Zone group demand-limit level (0 none, 1, 2, 3) |  | AV | 0 | sp |
| `zone.has_occsens` | BV-106 | Zone has occupancy sensor (1 = yes) (Default Value - 0) |  | BV | 0 | sp, vent |
| `zone.maint` | BV-144 | Zone terminal unit in maintenance mode (1 = yes) |  | BV | 0 | alarm, vent |
| `zone.mode` | AV-100 | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | AV | 1 | alarm, sp, vent |
| `zone.populated` | BV-101 | Occupancy sensor populated (1 = people present) |  | BV | 1 | sp, vent |
| `zone.system_ok` | BV-142 | Terminal unit (VAV box) SystemOK (5.1.19) |  | BV | 1 | alarm, vent |
| `zone.un_clg` | AV-108 | Unoccupied cooling setpoint (Default Value - 32 C) | C | AV | 32 | sp |
| `zone.un_htg` | AV-107 | Unoccupied heating setpoint (Default Value - 16 C) | C | AV | 16 | sp |
| `zone.varea_min` | AV-248 | Varea-min (Title 24 area-based minimum OA) (Default Value - 20 L/s) | L/s | AV | 20 | vent |
| `zone.vbza_nom` | AV-241 | Vbz-A area component (Az x Ra) (Default Value - 20 L/s) | L/s | AV | 20 | vent |
| `zone.vcool_max` | AV-240 | Zone maximum cooling airflow Vcool-max | L/s | AV | 300 | vent |
| `zone.vspt` | AV-309 | Active airflow setpoint Vspt (from the VAV program) | L/s | AV | 0 | tav |
| `zone.win_open` | BV-100 | Window switch open (1 = open) |  | BV | 0 | alarm, sp, vent |

Requests to other areas
- Zone-group mode logic (5.4): `zone.mode` and `zone.dl_level` (0-3). `zone.win_open`, `zone.populated`, `zone.co2`, `zone.dat`, `zone.Tz`: field inputs (wire AI/BI to the same virtual point).
- AHU area: `ahu.oa100` = AHU supplying 100 % outdoor air (OA damper fully open, RA damper fully closed); `ahu.system_ok`, `chw.system_ok`, `hw.system_ok` = SystemOK flags (5.1.19). Unwired defaults are 1 (TRUE).
- VAV area: `zone.vcool_max` (Vcool-max, L/s), `zone.vspt` (active airflow setpoint before TAV), `zone.damper` (damper command, %).
- `zone.maint`: maintenance-mode flag of the terminal unit (5.1.12.2), default 0.
- For a cooling-only box with no discharge sensor wire `zone.dat` to the AHU supply air temperature (reading recorded in the matrix, 5.2.1.3.b).

## C. Per-program point lists
### g36_zone_sp
- OUT (this program writes): `occ_htg_act`, `occ_clg_act`, `tclg`, `thtg`, `ovr_active`
- IN: `mode`, `dl_level`, `adj_clg`, `adj_htg`, `adj_sgl`, `win_open`, `populated`, `ovr_btn`
- PAR: `occ_htg`, `occ_clg`, `un_htg`, `un_clg`, `sep`, `has_adj`, `single_adj`, `lim_clg_lo`, `lim_clg_hi`, `lim_htg_lo`, `lim_htg_hi`, `dl_exempt`, `dlc_1`, `dlc_2`, `dlc_3`, `dlh_1`, `dlh_2`, `dlh_3`, `win_htg`, `win_clg`, `has_occsens`, `os_unpop_s`, `os_pop_s`, `os_offset`, `ovr_min`
### g36_zone_loops
- OUT (this program writes): `loop_c`, `loop_h`, `st_clg`, `st_htg`, `state`
- IN: `tz`
- PAR: `kp_c`, `ki_c`, `kp_h`, `ki_h`, `rate`, `tick_s`, `off_s`
### g36_zone_alarm
- OUT (this program writes): `sup_req_clg`, `sup_req_htg`, `sup_alm_clg`, `sup_alm_htg`, `alm_hi4`, `alm_hi3`, `alm_lo4`, `alm_lo3`, `alm_win`
- IN: `ahu_ok`, `chw_ok`, `hw_ok`, `box_ok`, `box_alarm`, `maint`
- PAR: `delay_s`, `off_l4`, `off_l3`, `exit_s`, `exit_pct`, `post_l3_min`, `post_l4_min`, `rate_alm`, `cap_alm`, `rate_req`, `cap_req`, `chg_tol`
### g36_zone_vent
- OUT (this program writes): `co2_loop`, `vbza_star`, `vbzp_star`, `ez`, `voz`, `des_oa_min`, `abs_oa_min`, `vmin`, `vmin_star`, `alm_co2_cal`, `alm_co2_hi`
- IN: `dat`, `co2`, `oa100`, `vcool_max`
- PAR: `vent_t24`, `vbz_a`, `vbz_p`, `ezc`, `ezh`, `standby_ok`, `has_co2`, `vmin_auto`, `vmin_sched`, `auto_mult`, `oa100_s`, `varea_min`, `vocc_min`, `co2_sp_621`, `co2_sp_t24`, `co2_band`, `co2_low`, `co2_unocc_hi`, `co2_unocc_min`, `co2_hi_pct`, `co2_hi_min`, `exit_s`, `post_l3_min`
### g36_zone_tav
- OUT (this program writes): `tav_active`, `vspt_star`, `tav_closed`, `tav_last_pos`
- IN: `vspt`, `damper`
- PAR: `vm`, `tct_min`, `op_min`, `rndm`, `tav_enable`

See specs/zones_*.md for full point schedules (including parameters and defaults) and block tables.
