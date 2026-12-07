# g36_zone_vent  - Zone minimum outdoor air, Vmin*, CO2 DCV and CO2 alarms
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one program instance per zone (VAV box)
Source SOO: ASHRAE Guideline 36-2021 5.2.1.1-5.2.1.4 (p.57-63), Figures 5.2.1.3-1, 5.2.1.4-1 (p.59, 62); 5.2.2.3 (p.64); 3.1.1.2-3.1.1.3 (p.4-6)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not run on a controller
Program file: tools/prog_zones.py (`g36_zone_vent`), 84 logic blocks, validator errors 0, warnings 4 (all intentional one-scan lags, see section 5)

## 0. Logic steps with clause numbers
| Clause | Logic step |
|---|---|
| 5.2.1.3.b | Ez = EzC (default 1.0) when DAT <= Tz, else EzH (default 0.8). Within block is inclusive. |
| 5.2.1.3.f.1 | Mode other than Occupied, or window open: Vbz-P* = Vbz-A* = Vmin* = 0 (highest priority). |
| 5.2.1.3.f.2 | Occupancy sensor present, unpopulated, occupied-standby permitted: all three zero. |
| 5.2.1.3.f.3 | Occupancy sensor present, unpopulated, standby not permitted: Vbz-P* = 0, Vmin* = Vmin. |
| 5.2.1.3.f.4.ii/iii | CO2 loop: P-only 0 % at setpoint - 200 ppm to 100 % at setpoint; zero when not in Occupied Mode. |
| 5.2.1.3.f.4.iv.a | Vmin* from Vmin (0 %) to Vcool-max (100 %) and Vbz-P* from 0 to Vbz-P, in parallel. |
| 5.2.1.3.f | Voz = (Vbz-A* + Vbz-P*) / Ez. |
| 5.2.1.3.d | Vmin: scheduled value, or AUTO = Voz after the AHU has been on 100 % OA for 600 s, else, if the AHU is not on 100 % OA, 1.5 x Voz; AUTO with the AHU on 100 % OA for less than 10 min takes the scheduled Vmin (literal Else d.3, R7). |
| 5.2.1.3.e | Vmin* = Vmin except as f modifies it. |
| 5.2.1.4.b | Title 24: Zone-Abs-OA-min and Zone-Des-OA-min from window, standby, CO2 sensor, Varea-min, Vocc-min. |
| 5.2.1.4.c/d | Title 24: Vmin = Zone-Abs-OA-min if AUTO; Vmin* = 0 for standby/window, else CO2 reset Vmin..Vcool-max over 0..50 % loop. |
| 5.2.1.2/3.1.2 | vent_t24 switch selects 62.1 (0) or Title 24 (1); both are built, the switch makes them mutually exclusive as the editor note requires. |
| 5.2.2.3.a | Level 3 calibration alarm: CO2 < 300 ppm, or Unoccupied (mode 6) for 2 h and CO2 > 600 ppm. |
| 5.2.2.3.b | Level 3 alarm: CO2 > setpoint + 10 % for 10 min. |

## 1. Point schedule
Instance numbers are allocated by the offline registry (`build_all(av_base, bv_base)`); `IN (shared)` / `OUT (shared)` rows share one instance across the zones programs. Keys (interfaces/zones.md) are the cross-area contract, instance numbers are assigned at integration. Defaults are the standard's values with the printed-page citation in the clause column of section 0, except rows noted DESIGNER VALUE / placeholder.
| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-100 | IN (shared) | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 1 | from the zone-group mode logic (5.4.6); same value for every zone of the group |
| AV-155 | IN (shared) | Zone temperature | C | 22 |  |
| AV-238 | IN | Terminal unit discharge air temperature (cooling-only box: AHU supply air temp) | C | 13 |  |
| AV-239 | IN | Zone CO2 | ppm | 600 |  |
| AV-240 | IN | Zone maximum cooling airflow Vcool-max | L/s | 300 | terminal-unit design value, owned by the VAV program |
| BV-100 | IN (shared) | Window switch open (1 = open) |  | 0 |  |
| BV-101 | IN (shared) | Occupancy sensor populated (1 = people present) |  | 1 |  |
| BV-139 | IN (shared) | Air-side SystemOK (AHU serving this zone) |  | 1 |  |
| BV-142 | IN (shared) | Terminal unit (VAV box) SystemOK (5.1.19) |  | 1 | source of this room in the 5.1.19.1 hierarchy; produced by the VAV area (SystemOK of the box) |
| BV-143 | IN (shared) | VAV box in alarm (suppresses all alarms of this zone only, 5.1.19.6 example) |  | 0 | produced by the VAV area (in_alarm) |
| BV-144 | IN (shared) | Zone terminal unit in maintenance mode (1 = yes) |  | 0 |  |
| BV-220 | IN | AHU supplying 100 % outdoor air now (OA damper fully open, RA damper fully closed) |  | 0 |  |
| AV-241 | PAR | Vbz-A area component (Az x Ra) (Default Value - 20 L/s) | L/s | 20 | DESIGNER VALUE - placeholder |
| AV-242 | PAR | Vbz-P population component (Pz x Rp) (Default Value - 40 L/s) | L/s | 40 | DESIGNER VALUE - placeholder |
| AV-243 | PAR | Zone air distribution effectiveness EzC (cooling) (Default Value - 1.0) |  | 1.0 |  |
| AV-244 | PAR | Zone air distribution effectiveness EzH (heating) (Default Value - 0.8) |  | 0.8 |  |
| AV-245 | PAR | Scheduled Vmin (used when not AUTO) (Default Value - 60 L/s) | L/s | 60 | DESIGNER VALUE - placeholder |
| AV-246 | PAR | AUTO Vmin multiplier when AHU not on 100 % OA (5.2.1.3.d.2) (Default Value - 1.5) |  | 1.5 |  |
| AV-247 | PAR | AHU on 100 % OA time before Vmin = Voz (5.2.1.3.d.1) (Default Value - 600 s) | s | 600 |  |
| AV-248 | PAR | Varea-min (Title 24 area-based minimum OA) (Default Value - 20 L/s) | L/s | 20 | DESIGNER VALUE - placeholder |
| AV-249 | PAR | Vocc-min (Title 24 occupant-based minimum OA) (Default Value - 40 L/s) | L/s | 40 | DESIGNER VALUE - placeholder |
| AV-250 | PAR | CO2 setpoint, Standard 62.1 (Informative Table 3.1.1.3, e.g. office space 894) (Default Value - 894 ppm) | ppm | 894 |  |
| AV-251 | PAR | CO2 setpoint, Title 24 (3.1.1.3: 600 ppm above 400 ambient) (Default Value - 1000 ppm) | ppm | 1000 |  |
| AV-252 | PAR | CO2 loop proportional band (0 % at setpoint minus this) (Default Value - 200 ppm) | ppm | 200 |  |
| AV-253 | PAR | CO2 sensor low-limit alarm (5.2.2.3.a) (Default Value - 300 ppm) | ppm | 300 |  |
| AV-254 | PAR | CO2 high alarm when unoccupied (5.2.2.3.a) (Default Value - 600 ppm) | ppm | 600 |  |
| AV-255 | PAR | Unoccupied time before that alarm (5.2.2.3.a) (Default Value - 120 min) | min | 120 |  |
| AV-256 | PAR | CO2 high alarm margin over setpoint (5.2.2.3.b) (Default Value - 10 %) | % | 10 |  |
| AV-257 | PAR | CO2 high alarm delay (5.2.2.3.b) (Default Value - 10 min) | min | 10 |  |
| AV-258 | PAR | Alarm exit time hysteresis (5.1.12.3.a) (Default Value - 5 s) | s | 5 |  |
| AV-259 | PAR | Level 3 post-exit suppression (5.1.12.5.c) (Default Value - 1440 min) | min | 1440 |  |
| BV-106 | PAR (shared) | Zone has occupancy sensor (1 = yes) (Default Value - 0) |  | 0 |  |
| BV-221 | PAR | Ventilation logic (0 = ASHRAE 62.1 5.2.1.3, 1 = Title 24 5.2.1.4) (Default Value - 0) |  | 0 |  |
| BV-222 | PAR | Occupied-standby permitted for this zone (1 = yes) (Default Value - 0) |  | 0 |  |
| BV-223 | PAR | Zone has CO2 sensor (1 = yes) (Default Value - 0) |  | 0 |  |
| BV-224 | PAR | Vmin = AUTO (1) or scheduled value (0) (Default Value - 1) |  | 1 |  |
| AV-264 | OUT | Zone CO2 control loop output | % |  |  |
| AV-266 | OUT | Vbz-A* adjusted area component | L/s |  |  |
| AV-267 | OUT | Vbz-P* adjusted population component | L/s |  |  |
| AV-273 | OUT | Zone air distribution effectiveness Ez |  |  |  |
| AV-274 | OUT | Zone outdoor airflow Voz | L/s |  |  |
| AV-292 | OUT | Zone-Des-OA-min | L/s |  |  |
| AV-293 | OUT | Zone-Abs-OA-min | L/s |  |  |
| AV-301 | OUT | Vmin (AUTO or scheduled) | L/s |  |  |
| AV-302 | OUT | Occupied minimum airflow setpoint Vmin* | L/s |  |  |
| BV-249 | OUT | CO2 sensor may be out of calibration (Level 3) |  |  |  |
| BV-259 | OUT | CO2 above setpoint plus 10 percent (Level 3) |  |  |  |
| AV-260 | scratch | CO2 setpoint by option |  |  |  |
| AV-261 | scratch | setpoint - band |  |  |  |
| AV-262 | scratch | P-only reset 0 % at SP-200, 100 % at SP (5.2.1.3.f.4.ii) |  |  |  |
| AV-263 | scratch | CO2 loop 0..100 % |  |  |  |
| AV-265 | scratch | 0 when not Occupied Mode (5.2.1.3.f.4.iii) |  |  |  |
| AV-268 | scratch | Division 130 |  |  |  |
| AV-269 | scratch | Vbz-P x loop |  |  |  |
| AV-270 | scratch | Vbz-P* CO2 reset (5.2.1.3.f.4.iv.a) |  |  |  |
| AV-271 | scratch | f.3 else f.4/normal |  |  |  |
| AV-272 | scratch | DAT - Tz |  |  |  |
| AV-275 | scratch | Vbz-A* + Vbz-P* |  |  |  |
| AV-276 | scratch | Ez guard |  |  |  |
| AV-277 | scratch | 1.5 x Voz |  |  |  |
| AV-278 | scratch | d.2 not on 100 % OA, else d.3 scheduled Vmin |  |  |  |
| AV-279 | scratch | AUTO Vmin (5.2.1.3.d.1/.2/.3) |  |  |  |
| AV-280 | scratch | Vmin (5.2.1.3.d) |  |  |  |
| AV-281 | scratch | CO2 reset upper end (>= Vmin) |  |  |  |
| AV-282 | scratch | Vmin* CO2 reset Vmin..Vcool-max (5.2.1.3.f.4.iv.a) |  |  |  |
| AV-283 | scratch | Switch 320 |  |  |  |
| AV-284 | scratch | Switch 330 |  |  |  |
| AV-285 | scratch | Vmin* 62.1 |  |  |  |
| AV-286 | scratch | max(Varea-min, Vocc-min) |  |  |  |
| AV-287 | scratch | Switch 360 |  |  |  |
| AV-288 | scratch | Zone-Des-OA-min (5.2.1.4.b.2) |  |  |  |
| AV-289 | scratch | Switch 380 |  |  |  |
| AV-290 | scratch | Switch 390 |  |  |  |
| AV-291 | scratch | Zone-Abs-OA-min (5.2.1.4.b.1) |  |  |  |
| AV-294 | scratch | Vmin (5.2.1.4.c) |  |  |  |
| AV-295 | scratch | CO2 reset upper end |  |  |  |
| AV-296 | scratch | Vmin* CO2 reset Vmin..Vcool-max over 0..50 % (5.2.1.4.d.3.iv.a) |  |  |  |
| AV-297 | scratch | Vmin* limited |  |  |  |
| AV-298 | scratch | Switch 470 |  |  |  |
| AV-299 | scratch | Switch 480 |  |  |  |
| AV-300 | scratch | Vmin* Title 24 (5.2.1.4.d) |  |  |  |
| AV-303 | scratch | L3 post-exit s |  |  |  |
| AV-304 | scratch | unocc s |  |  |  |
| AV-305 | scratch | Division 700 |  |  |  |
| AV-306 | scratch | 1 + margin |  |  |  |
| AV-307 | scratch | setpoint + 10 % |  |  |  |
| AV-308 | scratch | delay s |  |  |  |
| BV-225 | scratch | Occupied Mode |  |  |  |
| BV-226 | scratch | occupancy sensor present and unpopulated |  |  |  |
| BV-227 | scratch | 5.2.1.3.f.1 not Occupied Mode or window open |  |  |  |
| BV-228 | scratch | 5.2.1.3.f.2 unpopulated and standby permitted |  |  |  |
| BV-229 | scratch | Vbz-P*=Vbz-A*=Vmin*=0 |  |  |  |
| BV-230 | scratch | 5.2.1.3.f.3 unpopulated, standby not permitted |  |  |  |
| BV-231 | scratch | DAT <= zone temperature |  |  |  |
| BV-232 | scratch | AHU on 100 % OA for 10 min (5.2.1.3.d.1) |  |  |  |
| BV-233 | scratch | terminal unit OK and not in alarm |  |  |  |
| BV-234 | scratch | hs_air-side not OK -> suppress all |  |  |  |
| BV-235 | scratch | suppress (5.1.12.2, 5.1.19.5.c, 5.1.19.6: AHU/box SystemOK false or box in alarm) |  |  |  |
| BV-236 | scratch | Unoccupied Mode |  |  |  |
| BV-237 | scratch | Unoccupied > 2 h (5.2.2.3.a) |  |  |  |
| BV-238 | scratch | CO2 < 300 ppm |  |  |  |
| BV-239 | scratch | CO2 > 600 ppm |  |  |  |
| BV-240 | scratch | And 610 |  |  |  |
| BV-241 | scratch | 5.2.2.3.a condition |  |  |  |
| BV-242 | scratch | CO2 calibration condition |  |  |  |
| BV-243 | scratch | cal exit hysteresis (5.1.12.3.a) |  |  |  |
| BV-244 | scratch | CO2 sensor may be out of calibration previous state |  |  |  |
| BV-245 | scratch | cal alarm exit pulse |  |  |  |
| BV-246 | scratch | CO2 sensor may be out of calibration post-exit suppression active |  |  |  |
| BV-247 | scratch | cal ps timer gate |  |  |  |
| BV-248 | scratch | cal post-exit timer (5.1.12.5) |  |  |  |
| BV-250 | scratch | CO2 above setpoint + 10 % |  |  |  |
| BV-251 | scratch | CO2 high condition |  |  |  |
| BV-252 | scratch | hi entry delay |  |  |  |
| BV-253 | scratch | hi exit hysteresis (5.1.12.3.a) |  |  |  |
| BV-254 | scratch | CO2 above setpoint plus 10 percent previous state |  |  |  |
| BV-255 | scratch | hi alarm exit pulse |  |  |  |
| BV-256 | scratch | CO2 above setpoint plus 10 percent post-exit suppression active |  |  |  |
| BV-257 | scratch | hi ps timer gate |  |  |  |
| BV-258 | scratch | hi post-exit timer (5.1.12.5) |  |  |  |

## 2. Pages
| Page | Seq band | Blocks |
|---|---|---|
| conditions | 10-60 | 6 |
| co2_loop | 70-120 | 6 |
| ashrae_62_1 | 130-340 | 22 |
| title_24 | 350-510 | 17 |
| co2_alarms | 520-840 | 33 |

## 3. Block table
| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-100 | | |
| main | — | Input | Zone temperature | Output → AV-155 | | |
| main | — | Input | Terminal unit discharge air temperature (cooling-only box: AHU supply air temp) | Output → AV-238 | | |
| main | — | Input | Window switch open (1 = open) | Output → BV-100 | | |
| main | — | Input | Occupancy sensor populated (1 = people present) | Output → BV-101 | | |
| main | — | Input | Zone CO2 | Output → AV-239 | | |
| main | — | Input | AHU supplying 100 % outdoor air now (OA damper fully open, RA damper fully closed) | Output → BV-220 | | |
| main | — | Input | Zone maximum cooling airflow Vcool-max | Output → AV-240 | | |
| main | — | Input | Air-side SystemOK (AHU serving this zone) | Output → BV-139 | | |
| main | — | Input | Zone terminal unit in maintenance mode (1 = yes) | Output → BV-144 | | |
| main | — | Input | Terminal unit (VAV box) SystemOK (5.1.19) | Output → BV-142 | | |
| main | — | Input | VAV box in alarm (suppresses all alarms of this zone only, 5.1.19.6 example) | Output → BV-143 | | |
| main | — | Input | Ventilation logic (0 = ASHRAE 62.1 5.2.1.3, 1 = Title 24 5.2.1.4) (Default Value - 0) | Output → BV-221 | | |
| main | — | Input | Vbz-A area component (Az x Ra) (Default Value - 20) | Output → AV-241 | | |
| main | — | Input | Vbz-P population component (Pz x Rp) (Default Value - 40) | Output → AV-242 | | |
| main | — | Input | Zone air distribution effectiveness EzC (cooling) (Default Value - 1.0) | Output → AV-243 | | |
| main | — | Input | Zone air distribution effectiveness EzH (heating) (Default Value - 0.8) | Output → AV-244 | | |
| main | — | Input | Occupied-standby permitted for this zone (1 = yes) (Default Value - 0) | Output → BV-222 | | |
| main | — | Input | Zone has occupancy sensor (1 = yes) (Default Value - 0) | Output → BV-106 | | |
| main | — | Input | Zone has CO2 sensor (1 = yes) (Default Value - 0) | Output → BV-223 | | |
| main | — | Input | Vmin = AUTO (1) or scheduled value (0) (Default Value - 1) | Output → BV-224 | | |
| main | — | Input | Scheduled Vmin (used when not AUTO) (Default Value - 60) | Output → AV-245 | | |
| main | — | Input | AUTO Vmin multiplier when AHU not on 100 % OA (5.2.1.3.d.2) (Default Value - 1.5) | Output → AV-246 | | |
| main | — | Input | AHU on 100 % OA time before Vmin = Voz (5.2.1.3.d.1) (Default Value - 600) | Output → AV-247 | | |
| main | — | Input | Varea-min (Title 24 area-based minimum OA) (Default Value - 20) | Output → AV-248 | | |
| main | — | Input | Vocc-min (Title 24 occupant-based minimum OA) (Default Value - 40) | Output → AV-249 | | |
| main | — | Input | CO2 setpoint, Standard 62.1 (Informative Table 3.1.1.3, e.g. office space 894) (Default Value - 894) | Output → AV-250 | | |
| main | — | Input | CO2 setpoint, Title 24 (3.1.1.3: 600 ppm above 400 ambient) (Default Value - 1000) | Output → AV-251 | | |
| main | — | Input | CO2 loop proportional band (0 % at setpoint minus this) (Default Value - 200) | Output → AV-252 | | |
| main | — | Input | CO2 sensor low-limit alarm (5.2.2.3.a) (Default Value - 300) | Output → AV-253 | | |
| main | — | Input | CO2 high alarm when unoccupied (5.2.2.3.a) (Default Value - 600) | Output → AV-254 | | |
| main | — | Input | Unoccupied time before that alarm (5.2.2.3.a) (Default Value - 120) | Output → AV-255 | | |
| main | — | Input | CO2 high alarm margin over setpoint (5.2.2.3.b) (Default Value - 10) | Output → AV-256 | | |
| main | — | Input | CO2 high alarm delay (5.2.2.3.b) (Default Value - 10) | Output → AV-257 | | |
| main | — | Input | Alarm exit time hysteresis (5.1.12.3.a) (Default Value - 5) | Output → AV-258 | | |
| main | — | Input | Level 3 post-exit suppression (5.1.12.5.c) (Default Value - 1440) | Output → AV-259 | | |
| conditions | 10 | Within | Occupied Mode | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-100 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-225 |  |  |
| conditions | 20 | And | occupancy sensor present and unpopulated | Input 1 → BV-106 |  |  |
|  |  |  |  | Input 2 → BV-101 | ✓ |  |
|  |  |  |  | Output → BV-226 |  |  |
| conditions | 30 | Or | 5.2.1.3.f.1 not Occupied Mode or window open | Input 1 → BV-225 | ✓ |  |
|  |  |  |  | Input 2 → BV-100 |  |  |
|  |  |  |  | Output → BV-227 |  |  |
| conditions | 40 | And | 5.2.1.3.f.2 unpopulated and standby permitted | Input 1 → BV-226 |  |  |
|  |  |  |  | Input 2 → BV-222 |  |  |
|  |  |  |  | Output → BV-228 |  |  |
| conditions | 50 | Or | Vbz-P*=Vbz-A*=Vmin*=0 | Input 1 → BV-227 |  |  |
|  |  |  |  | Input 2 → BV-228 |  |  |
|  |  |  |  | Output → BV-229 |  |  |
| conditions | 60 | And | 5.2.1.3.f.3 unpopulated, standby not permitted | Input 1 → BV-226 |  |  |
|  |  |  |  | Input 2 → BV-222 | ✓ |  |
|  |  |  |  | Output → BV-230 |  |  |
| co2_loop | 70 | Switch | CO2 setpoint by option | Control → BV-221 |  |  |
|  |  |  |  | ON → AV-251 |  |  |
|  |  |  |  | OFF → AV-250 |  |  |
|  |  |  |  | Output → AV-260 |  |  |
| co2_loop | 80 | Subtraction | setpoint - band | Input 1 → AV-260 |  |  |
|  |  |  |  | Input 2 → AV-252 |  |  |
|  |  |  |  | Output → AV-261 |  |  |
| co2_loop | 90 | 2P-LC | P-only reset 0 % at SP-200, 100 % at SP (5.2.1.3.f.4.ii) | Input → AV-239 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → AV-261 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → AV-260 |  |  |
|  |  |  |  | Output → AV-262 |  |  |
| co2_loop | 100 | HLL | CO2 loop 0..100 % | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-262 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-263 |  |  |
| co2_loop | — | Output | Zone CO2 control loop output | In → AV-264 | | |
| co2_loop | 110 | Multiplication | 0 when not Occupied Mode (5.2.1.3.f.4.iii) | Input → AV-263 |  |  |
|  |  |  |  | Multiplier → BV-225 |  |  |
|  |  |  |  | Output → AV-265 |  |  |
| co2_loop | 120 | Multiplication | CO2 loop | Input → AV-265 |  |  |
|  |  |  |  | Multiplier → BV-223 |  |  |
|  |  |  |  | Output → AV-264 |  |  |
| ashrae_62_1 | — | Output | Vbz-A* adjusted area component | In → AV-266 | | |
| ashrae_62_1 | — | Output | Vbz-P* adjusted population component | In → AV-267 | | |
| ashrae_62_1 | 130 | Division |  | Input → AV-264 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-268 |  |  |
| ashrae_62_1 | 140 | Multiplication | Vbz-P x loop | Input → AV-242 |  |  |
|  |  |  |  | Multiplier → AV-268 |  |  |
|  |  |  |  | Output → AV-269 |  |  |
| ashrae_62_1 | 150 | Switch | Vbz-P* CO2 reset (5.2.1.3.f.4.iv.a) | Control → BV-223 |  |  |
|  |  |  |  | ON → AV-269 |  |  |
|  |  |  |  | OFF → AV-242 |  |  |
|  |  |  |  | Output → AV-270 |  |  |
| ashrae_62_1 | 160 | Switch | f.3 else f.4/normal | Control → BV-230 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-270 |  |  |
|  |  |  |  | Output → AV-271 |  |  |
| ashrae_62_1 | 170 | Switch | Vbz-P* | Control → BV-229 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-271 |  |  |
|  |  |  |  | Output → AV-267 |  |  |
| ashrae_62_1 | 180 | Switch | Vbz-A* | Control → BV-229 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-241 |  |  |
|  |  |  |  | Output → AV-266 |  |  |
| ashrae_62_1 | 190 | Subtraction | DAT - Tz | Input 1 → AV-238 |  |  |
|  |  |  |  | Input 2 → AV-155 |  |  |
|  |  |  |  | Output → AV-272 |  |  |
| ashrae_62_1 | 200 | Within | DAT <= zone temperature | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-272 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → BV-231 |  |  |
| ashrae_62_1 | — | Output | Zone air distribution effectiveness Ez | In → AV-273 | | |
| ashrae_62_1 | 210 | Switch | Ez (5.2.1.3.b) | Control → BV-231 |  |  |
|  |  |  |  | ON → AV-243 |  |  |
|  |  |  |  | OFF → AV-244 |  |  |
|  |  |  |  | Output → AV-273 |  |  |
| ashrae_62_1 | — | Output | Zone outdoor airflow Voz | In → AV-274 | | |
| ashrae_62_1 | 220 | Addition | Vbz-A* + Vbz-P* | Input 1 → AV-266 |  |  |
|  |  |  |  | Input 2 → AV-267 |  |  |
|  |  |  |  | Output → AV-275 |  |  |
| ashrae_62_1 | 230 | HLL | Ez guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-273 |  |  |
|  |  |  |  | Low Limit → 0.01 |  |  |
|  |  |  |  | Output → AV-276 |  |  |
| ashrae_62_1 | 240 | Division | Voz = (Vbz-A*+Vbz-P*)/Ez (5.2.1.3.f) | Input → AV-275 |  |  |
|  |  |  |  | Divisor → AV-276 |  |  |
|  |  |  |  | Output → AV-274 |  |  |
| ashrae_62_1 | 250 | DOM | AHU on 100 % OA for 10 min (5.2.1.3.d.1) | Delay (sec) → AV-247 |  |  |
|  |  |  |  | Input → BV-220 |  |  |
|  |  |  |  | Output → BV-232 |  |  |
| ashrae_62_1 | 260 | Multiplication | 1.5 x Voz | Input → AV-274 |  |  |
|  |  |  |  | Multiplier → AV-246 |  |  |
|  |  |  |  | Output → AV-277 |  |  |
| ashrae_62_1 | 270 | Switch | d.2 not on 100 % OA, else d.3 scheduled Vmin | Control → BV-220 |  |  |
|  |  |  |  | ON → AV-245 |  |  |
|  |  |  |  | OFF → AV-277 |  |  |
|  |  |  |  | Output → AV-278 |  |  |
| ashrae_62_1 | 280 | Switch | AUTO Vmin (5.2.1.3.d.1/.2/.3) | Control → BV-232 |  |  |
|  |  |  |  | ON → AV-274 |  |  |
|  |  |  |  | OFF → AV-278 |  |  |
|  |  |  |  | Output → AV-279 |  |  |
| ashrae_62_1 | 290 | Switch | Vmin (5.2.1.3.d) | Control → BV-224 |  |  |
|  |  |  |  | ON → AV-279 |  |  |
|  |  |  |  | OFF → AV-245 |  |  |
|  |  |  |  | Output → AV-280 |  |  |
| ashrae_62_1 | 300 | HLL | CO2 reset upper end (>= Vmin) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-240 |  |  |
|  |  |  |  | Low Limit → AV-280 |  |  |
|  |  |  |  | Output → AV-281 |  |  |
| ashrae_62_1 | 310 | 2P-LC | Vmin* CO2 reset Vmin..Vcool-max (5.2.1.3.f.4.iv.a) | Input → AV-264 |  |  |
|  |  |  |  | OUT1 → AV-280 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → AV-281 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-282 |  |  |
| ashrae_62_1 | 320 | Switch |  | Control → BV-223 |  |  |
|  |  |  |  | ON → AV-282 |  |  |
|  |  |  |  | OFF → AV-280 |  |  |
|  |  |  |  | Output → AV-283 |  |  |
| ashrae_62_1 | 330 | Switch |  | Control → BV-230 |  |  |
|  |  |  |  | ON → AV-280 |  |  |
|  |  |  |  | OFF → AV-283 |  |  |
|  |  |  |  | Output → AV-284 |  |  |
| ashrae_62_1 | 340 | Switch | Vmin* 62.1 | Control → BV-229 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-284 |  |  |
|  |  |  |  | Output → AV-285 |  |  |
| title_24 | 350 | HLL | max(Varea-min, Vocc-min) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-248 |  |  |
|  |  |  |  | Low Limit → AV-249 |  |  |
|  |  |  |  | Output → AV-286 |  |  |
| title_24 | 360 | Switch |  | Control → BV-228 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-286 |  |  |
|  |  |  |  | Output → AV-287 |  |  |
| title_24 | 370 | Switch | Zone-Des-OA-min (5.2.1.4.b.2) | Control → BV-100 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-287 |  |  |
|  |  |  |  | Output → AV-288 |  |  |
| title_24 | 380 | Switch |  | Control → BV-223 |  |  |
|  |  |  |  | ON → AV-248 |  |  |
|  |  |  |  | OFF → AV-288 |  |  |
|  |  |  |  | Output → AV-289 |  |  |
| title_24 | 390 | Switch |  | Control → BV-228 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-289 |  |  |
|  |  |  |  | Output → AV-290 |  |  |
| title_24 | 400 | Switch | Zone-Abs-OA-min (5.2.1.4.b.1) | Control → BV-100 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-290 |  |  |
|  |  |  |  | Output → AV-291 |  |  |
| title_24 | — | Output | Zone-Des-OA-min | In → AV-292 | | |
| title_24 | 410 | Transfer | Zone-Des-OA-min out | Input → AV-288 |  |  |
|  |  |  |  | Output → AV-292 |  |  |
| title_24 | — | Output | Zone-Abs-OA-min | In → AV-293 | | |
| title_24 | 420 | Transfer | Zone-Abs-OA-min out | Input → AV-291 |  |  |
|  |  |  |  | Output → AV-293 |  |  |
| title_24 | 430 | Switch | Vmin (5.2.1.4.c) | Control → BV-224 |  |  |
|  |  |  |  | ON → AV-293 |  |  |
|  |  |  |  | OFF → AV-245 |  |  |
|  |  |  |  | Output → AV-294 |  |  |
| title_24 | 440 | HLL | CO2 reset upper end | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-240 |  |  |
|  |  |  |  | Low Limit → AV-294 |  |  |
|  |  |  |  | Output → AV-295 |  |  |
| title_24 | 450 | 2P-LC | Vmin* CO2 reset Vmin..Vcool-max over 0..50 % (5.2.1.4.d.3.iv.a) | Input → AV-264 |  |  |
|  |  |  |  | OUT1 → AV-294 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → AV-295 |  |  |
|  |  |  |  | IN2 → 50 |  |  |
|  |  |  |  | Output → AV-296 |  |  |
| title_24 | 460 | HLL | Vmin* limited | High Limit → AV-295 |  |  |
|  |  |  |  | Input → AV-296 |  |  |
|  |  |  |  | Low Limit → AV-294 |  |  |
|  |  |  |  | Output → AV-297 |  |  |
| title_24 | 470 | Switch |  | Control → BV-223 |  |  |
|  |  |  |  | ON → AV-297 |  |  |
|  |  |  |  | OFF → AV-294 |  |  |
|  |  |  |  | Output → AV-298 |  |  |
| title_24 | 480 | Switch |  | Control → BV-100 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-298 |  |  |
|  |  |  |  | Output → AV-299 |  |  |
| title_24 | 490 | Switch | Vmin* Title 24 (5.2.1.4.d) | Control → BV-228 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-299 |  |  |
|  |  |  |  | Output → AV-300 |  |  |
| title_24 | — | Output | Vmin (AUTO or scheduled) | In → AV-301 | | |
| title_24 | 500 | Switch | Vmin by option | Control → BV-221 |  |  |
|  |  |  |  | ON → AV-294 |  |  |
|  |  |  |  | OFF → AV-280 |  |  |
|  |  |  |  | Output → AV-301 |  |  |
| title_24 | — | Output | Occupied minimum airflow setpoint Vmin* | In → AV-302 | | |
| title_24 | 510 | Switch | Vmin* by option | Control → BV-221 |  |  |
|  |  |  |  | ON → AV-300 |  |  |
|  |  |  |  | OFF → AV-285 |  |  |
|  |  |  |  | Output → AV-302 |  |  |
| co2_alarms | 520 | Multiplication | L3 post-exit s | Input → AV-259 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-303 |  |  |
| co2_alarms | 530 | And | terminal unit OK and not in alarm | Input 1 → BV-142 |  |  |
|  |  |  |  | Input 2 → BV-143 | ✓ |  |
|  |  |  |  | Output → BV-233 |  |  |
| co2_alarms | 540 | Or | hs_air-side not OK -> suppress all | Input 1 → BV-139 | ✓ |  |
|  |  |  |  | Input 2 → BV-233 | ✓ |  |
|  |  |  |  | Output → BV-234 |  |  |
| co2_alarms | 550 | Or | suppress (5.1.12.2, 5.1.19.5.c, 5.1.19.6: AHU/box SystemOK false or box in alarm) | Input 1 → BV-144 |  |  |
|  |  |  |  | Input 2 → BV-234 |  |  |
|  |  |  |  | Output → BV-235 |  |  |
| co2_alarms | 560 | Within | Unoccupied Mode | High Limit → 6 |  |  |
|  |  |  |  | Input → AV-100 |  |  |
|  |  |  |  | Low Limit → 6 |  |  |
|  |  |  |  | Output → BV-236 |  |  |
| co2_alarms | 570 | Multiplication | unocc s | Input → AV-255 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-304 |  |  |
| co2_alarms | 580 | DOM | Unoccupied > 2 h (5.2.2.3.a) | Delay (sec) → AV-304 |  |  |
|  |  |  |  | Input → BV-236 |  |  |
|  |  |  |  | Output → BV-237 |  |  |
| co2_alarms | 590 | Comparator | CO2 < 300 ppm | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-253 |  |  |
|  |  |  |  | Minus Input → AV-239 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-238 |  |  |
| co2_alarms | 600 | Comparator | CO2 > 600 ppm | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-239 |  |  |
|  |  |  |  | Minus Input → AV-254 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-239 |  |  |
| co2_alarms | 610 | And |  | Input 1 → BV-237 |  |  |
|  |  |  |  | Input 2 → BV-239 |  |  |
|  |  |  |  | Output → BV-240 |  |  |
| co2_alarms | 620 | Or | 5.2.2.3.a condition | Input 1 → BV-238 |  |  |
|  |  |  |  | Input 2 → BV-240 |  |  |
|  |  |  |  | Output → BV-241 |  |  |
| co2_alarms | 630 | And | CO2 calibration condition | Input 1 → BV-223 |  |  |
|  |  |  |  | Input 2 → BV-241 |  |  |
|  |  |  |  | Output → BV-242 |  |  |
| co2_alarms | 640 | DOB | cal exit hysteresis (5.1.12.3.a) | Delay (sec) → AV-258 |  |  |
|  |  |  |  | Input → BV-242 |  |  |
|  |  |  |  | Output → BV-243 |  |  |
| co2_alarms | 650 | And | cal alarm exit pulse | Input 1 → BV-243 | ✓ |  |
|  |  |  |  | Input 2 → BV-244 |  |  |
|  |  |  |  | Output → BV-245 |  |  |
| co2_alarms | 660 | And | cal ps timer gate | Input 1 → BV-246 |  |  |
|  |  |  |  | Input 2 → BV-245 | ✓ |  |
|  |  |  |  | Output → BV-247 |  |  |
| co2_alarms | 670 | DOM | cal post-exit timer (5.1.12.5) | Delay (sec) → AV-303 |  |  |
|  |  |  |  | Input → BV-247 |  |  |
|  |  |  |  | Output → BV-248 |  |  |
| co2_alarms | 680 | Latch | cal post-exit suppression latch | SET → BV-245 |  |  |
|  |  |  |  | RESET → BV-248 |  |  |
|  |  |  |  | Output → BV-246 |  |  |
| co2_alarms | — | Output | CO2 sensor may be out of calibration (Level 3) | In → BV-249 | | |
| co2_alarms | 690 | And | CO2 sensor may be out of calibration output | Input 1 → BV-243 |  |  |
|  |  |  |  | Input 2 → BV-246 | ✓ |  |
|  |  |  |  | Input 3 → BV-235 | ✓ |  |
|  |  |  |  | Output → BV-249 |  |  |
| co2_alarms | 700 | Division |  | Input → AV-256 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-305 |  |  |
| co2_alarms | 710 | Addition | 1 + margin | Input 1 → 1 |  |  |
|  |  |  |  | Input 2 → AV-305 |  |  |
|  |  |  |  | Output → AV-306 |  |  |
| co2_alarms | 720 | Multiplication | setpoint + 10 % | Input → AV-260 |  |  |
|  |  |  |  | Multiplier → AV-306 |  |  |
|  |  |  |  | Output → AV-307 |  |  |
| co2_alarms | 730 | Comparator | CO2 above setpoint + 10 % | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-239 |  |  |
|  |  |  |  | Minus Input → AV-307 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-250 |  |  |
| co2_alarms | 740 | And | CO2 high condition | Input 1 → BV-223 |  |  |
|  |  |  |  | Input 2 → BV-250 |  |  |
|  |  |  |  | Output → BV-251 |  |  |
| co2_alarms | 750 | Multiplication | delay s | Input → AV-257 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-308 |  |  |
| co2_alarms | 760 | DOM | hi entry delay | Delay (sec) → AV-308 |  |  |
|  |  |  |  | Input → BV-251 |  |  |
|  |  |  |  | Output → BV-252 |  |  |
| co2_alarms | 770 | DOB | hi exit hysteresis (5.1.12.3.a) | Delay (sec) → AV-258 |  |  |
|  |  |  |  | Input → BV-252 |  |  |
|  |  |  |  | Output → BV-253 |  |  |
| co2_alarms | 780 | And | hi alarm exit pulse | Input 1 → BV-253 | ✓ |  |
|  |  |  |  | Input 2 → BV-254 |  |  |
|  |  |  |  | Output → BV-255 |  |  |
| co2_alarms | 790 | And | hi ps timer gate | Input 1 → BV-256 |  |  |
|  |  |  |  | Input 2 → BV-255 | ✓ |  |
|  |  |  |  | Output → BV-257 |  |  |
| co2_alarms | 800 | DOM | hi post-exit timer (5.1.12.5) | Delay (sec) → AV-303 |  |  |
|  |  |  |  | Input → BV-257 |  |  |
|  |  |  |  | Output → BV-258 |  |  |
| co2_alarms | 810 | Latch | hi post-exit suppression latch | SET → BV-255 |  |  |
|  |  |  |  | RESET → BV-258 |  |  |
|  |  |  |  | Output → BV-256 |  |  |
| co2_alarms | — | Output | CO2 above setpoint plus 10 percent (Level 3) | In → BV-259 | | |
| co2_alarms | 820 | And | CO2 above setpoint plus 10 percent output | Input 1 → BV-253 |  |  |
|  |  |  |  | Input 2 → BV-256 | ✓ |  |
|  |  |  |  | Input 3 → BV-235 | ✓ |  |
|  |  |  |  | Output → BV-259 |  |  |
| co2_alarms | 830 | Transfer | prev-value copy | Input → BV-243 |  |  |
|  |  |  |  | Output → BV-244 |  |  |
| co2_alarms | 840 | Transfer | prev-value copy | Input → BV-253 |  |  |
|  |  |  |  | Output → BV-254 |  |  |

## 4. Expected Live-Mode results (test script; mirrors tests/test_zones.py)
| Step | Force / condition | Expect |
|---|---|---|
| 1 | mode 1, DAT 13, Tz 22, Vbz-A 20, Vbz-P 40 | Voz 60, Vmin* 90 |
| 2 | DAT 30 | Ez 0.8, Voz 75 |
| 3 | mode 6 or win_open = 1 | Voz 0, Vmin* 0 |
| 4 | has_co2, CO2 = SP-100 | loop 50 % |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- Comparator boundary (equality) behaviour is UNCONFIRMED; no logic here depends on exact equality except `above/below` thresholds, which are read as strictly greater/less.
- Within is inclusive (documented); used for `DAT <= Tz`, mode selection and `output is zero` tests.
- DOM delay of 86400 s (Level 3 post-exit) and 604800 s (Level 4 post-exit) is longer than any documented sample: UNCONFIRMED that the block accepts it.
- Single Shot is a one-scan pulse (documented); latch retention through power cycle UNCONFIRMED.
- Intentional one-scan-lag validator warnings: previous-value copies, state/timer feedback, rate-limiter self reads. No other lag warnings.
- Local adjustment offsets are AV inputs: persistence across restart is UNCONFIRMED.
- Defaults for Kp/Ki, Vbz-A, Vbz-P, Vmin, Vm, Varea-min, Vocc-min, RNDM are placeholders, not standard values.
- Nothing here has been run on a controller.
