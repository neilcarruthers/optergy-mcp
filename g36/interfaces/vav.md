# Interface: VAV terminal unit area (G36-2021 5.5 cooling only, 5.6 reheat)

Programs per box type, executed in this order each scan (producer before consumer): `loops` -> `alarms` -> `requests`.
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


## Cooling-only box (5.5)

### IN (shared, supplied by other areas or field wiring)

| Key | Point | Name | Units | Default | Used by | Expected producer |
|---|---|---|---|---|---|---|
| `ahu.sat` | AV-105 | AHU supply air temperature (measured) | C | 13 | loops | AHU area (ahu_a) |
| `ahu.sf_run` | BV-100 | AHU supply fan proven ON |  | 1 | alarms, loops | AHU area (ahu_a) |
| `ahu.system_ok` | BV-154 | AHU SystemOK (5.1.19) |  | 1 | alarms | AHU area (ahu_a) |
| `vc.vact` | AV-104 | Discharge airflow (measured) | L/s | 0 | alarms, loops, requests | field AI (4.1/4.2 hardwired) |
| `zg.ovr_damper` | AV-167 | Zone Group override: damper | enum | 0 | loops | zones area (zone-group switches 5.4.5) |
| `zg.ovr_flow` | AV-163 | Zone Group override: airflow setpoint | enum | 0 | loops | zones area (zone-group switches 5.4.5) |
| `zg.rh_reset_p` | BV-251 | Zone Group / global request-hours reset: static pressure |  | 0 | requests | zones area (zone-group switches 5.4.5) |
| `zg.rh_reset_sat` | BV-232 | Zone Group / global request-hours reset: cooling SAT |  | 0 | requests | zones area (zone-group switches 5.4.5) |
| `zone.Tclg` | AV-101 | Zone cooling setpoint (active) | C | 24 | loops, requests | zones area |
| `zone.Thtg` | AV-102 | Zone heating setpoint (active) | C | 21 | loops | zones area |
| `zone.Tz` | AV-100 | Zone temperature | C | 21 | loops, requests | zones area |
| `zone.loop_c` | AV-110 | Cooling loop output from the zones area (used when ext_loops = 1) | % | 0 | loops | zones area |
| `zone.loop_h` | AV-111 | Heating loop output from the zones area (used when ext_loops = 1) | % | 0 | loops | zones area |
| `zone.maint` | BV-155 | Terminal unit in maintenance mode (suppresses all alarms of this box) |  | 0 | alarms, requests | zones area |
| `zone.mode` | AV-103 | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 1 | loops, requests | zones area |
| `zone.sup_req_clg` | BV-201 | Cooling request suppression from the zones area (used when ext_sup = 1) |  | 0 | requests | zones area |
| `zone.tav_active` | BV-101 | Time-averaged ventilation (PWM) active, 5.2.2 |  | 0 | loops | zones area |
| `zone.tav_closed` | BV-102 | TAV closed period active (5.2.2.1.f) |  | 0 | loops | zones area |
| `zone.tav_last_pos` | AV-109 | Damper position of the previous TAV open period (5.2.2.1.f) | % | 0 | loops | zones area |
| `zone.vmin` | AV-106 | Zone minimum airflow Vmin (from 5.2 ventilation) | L/s | 0 | loops | zones area |
| `zone.vmin_star` | AV-107 | Occupied minimum airflow Vmin* (from 5.2 ventilation) | L/s | 0 | loops | zones area |
| `zone.vspt_star` | AV-108 | TAV airflow setpoint Vspt* (5.2.2.2) | L/s | 0 | loops | zones area |

### OUT (produced here; other areas read these)

| Key | Point | Name | Units | Producer | Consumer / note |
|---|---|---|---|---|---|
| `vc.loop_c` | AV-125 | Cooling loop output | % | g36_vav_co_loops | trend |
| `vc.loop_h` | AV-126 | Heating loop output | % | g36_vav_co_loops | trend |
| `vc.s_clg` | BV-106 | Zone State is cooling |  | g36_vav_co_loops |  |
| `vc.s_htg` | BV-107 | Zone State is heating |  | g36_vav_co_loops |  |
| `vc.state` | AV-127 | Zone State (1 Heating, 2 Deadband, 3 Cooling) | enum | g36_vav_co_loops | trend / zones area |
| `vc.ep_cmax` | AV-128 | Endpoint: cooling maximum | L/s | g36_vav_co_loops |  |
| `vc.ep_min` | AV-129 | Endpoint: minimum | L/s | g36_vav_co_loops |  |
| `vc.ep_hmax` | AV-130 | Endpoint: heating maximum | L/s | g36_vav_co_loops |  |
| `vc.vspt` | AV-131 | Active airflow setpoint | L/s | g36_vav_co_loops | requests, alarms; damper loop |
| `zone.damper` | AV-132 | VAV damper position command | % | g36_vav_co_loops | zones `g36_zone_tav` (`zone.damper`); AO command |
| `zone.vspt` | AV-160 | Active airflow setpoint before TAV (to zones area TAV program) | L/s | g36_vav_co_loops | zones `g36_zone_tav` (`zone.vspt`) |
| `vc.alm_lowflow4` | BV-165 | Low airflow alarm (Level 4) |  | g36_vav_co_alarms |  |
| `vc.alm_lowflow3` | BV-173 | Low airflow alarm (Level 3) |  | g36_vav_co_alarms |  |
| `vc.alm_flowcal` | BV-181 | Airflow sensor calibration alarm (Level 3) |  | g36_vav_co_alarms |  |
| `vc.alm_leakdmp` | BV-191 | Leaking damper alarm (Level 4) |  | g36_vav_co_alarms |  |
| `vc.systemok` | BV-197 | VAV box SystemOK |  | g36_vav_co_alarms | request-hours accumulation; downstream suppression |
| `vc.in_alarm` | BV-199 | VAV box in alarm (suppresses zone alarms for this zone only) |  | g36_vav_co_alarms | zones area: suppress that zone's alarms (5.1.19.6 last bullet) |
| `vc.r_sat_raw` | AV-219 | Cooling SAT requests before multiplier | # | g36_vav_co_requests | ahu_a zone request slot (before its own multiplier) |
| `vc.r_sat` | AV-220 | Cooling SAT reset requests (to AHU) | # | g36_vav_co_requests | AHU SAT reset T&R (ahu_a `ahu.R_sat`): requests after multiplier |
| `vc.r_p_raw` | AV-221 | Static pressure requests before multiplier | # | g36_vav_co_requests | ahu_a zone request slot (before its own multiplier) |
| `vc.r_p` | AV-222 | Static pressure reset requests (to AHU) | # | g36_vav_co_requests | AHU static pressure T&R: requests after multiplier |
| `vc.sup_sp` | BV-202 | Setpoint-change suppression active |  | g36_vav_co_requests |  |
| `vc.alm_rh_sat` | BV-245 | Request-hours alarm cooling SAT (Level 4) |  | g36_vav_co_requests |  |
| `vc.alm_rh_p` | BV-264 | Request-hours alarm static pressure (Level 4) |  | g36_vav_co_requests |  |

### Operator / commissioning points written or read here (zone-level)

| Point | Name | Program | Note |
|---|---|---|---|
| AV-162 | Override: airflow setpoint (0 none, 1 zero, 2 Vcool-max, 3 Vmin) | g36_vav_co_loops | zone-level override switch (copied from `zg.*` when that changes; write at P8) |
| AV-166 | Override: damper (0 none, 1 closed, 2 open) | g36_vav_co_loops | zone-level override switch (copied from `zg.*` when that changes; write at P8) |
| AV-244 | Request-hours accumulator: cooling SAT | g36_vav_co_requests | accumulator output (AV, keep) |
| AV-245 | System run-hours total (cooling SAT accumulator) | g36_vav_co_requests | accumulator output (AV, keep) |
| AV-246 | Cumulative % request-hours: cooling SAT | g36_vav_co_requests | accumulator output (AV, keep) |
| AV-257 | Request-hours accumulator: static pressure | g36_vav_co_requests | accumulator output (AV, keep) |
| AV-258 | System run-hours total (static pressure accumulator) | g36_vav_co_requests | accumulator output (AV, keep) |
| AV-259 | Cumulative % request-hours: static pressure | g36_vav_co_requests | accumulator output (AV, keep) |

### PAR (design values and standard defaults)

| Point | Name (default in name) | Program | Note |
|---|---|---|---|
| AV-112 | Cooling loop Kp (Default Value - 25 %/K) | g36_vav_co_loops | tuning; 5.3.4.4 requires adjustable P and I (no value given) |
| AV-113 | Cooling loop Ki (Default Value - 2 %/min/K) | g36_vav_co_loops | small relative to Kp (5.3.4.4) |
| AV-114 | Heating loop Kp (Default Value - 25 %/K) | g36_vav_co_loops |  |
| AV-115 | Heating loop Ki (Default Value - 2 %/min/K) | g36_vav_co_loops |  |
| AV-116 | Loop output max rate of change (Default Value - 25 %/min) | g36_vav_co_loops | 5.1.9 default 25 %/min (all loops) |
| AV-117 | Loop disable delay (zero output, wrong side of setpoint) (Default Value - 30 s) | g36_vav_co_loops | 5.3.4.1 |
| AV-118 | Vcool-max (designer) (Default Value - 300 L/s) | g36_vav_co_loops | 3.1.2 designer value; PLACEHOLDER |
| AV-119 | Vheat-max (designer) (Default Value - 150 L/s) | g36_vav_co_loops | 3.1.2 designer value; PLACEHOLDER |
| AV-120 | Vmin scheduled (designer; used when ventilation inputs are not wired) (Default Value - 60 L/s) | g36_vav_co_loops | 3.1.2 designer value (or AUTO via 5.2); PLACEHOLDER |
| BV-103 | Use Vmin/Vmin* inputs from 5.2 ventilation (1) or the scheduled Vmin (0) (Default Value - 0) | g36_vav_co_loops | 1 = AUTO per 3.1.2.1.c / 5.2 |
| AV-121 | Heating SAT / DAT margin above room temperature (Default Value - 3 K) | g36_vav_co_loops | 5.5.5.3.a, 5.6.5.3.b, 5.6.6.5: 3 C (5 F) |
| AV-122 | Damper airflow loop Kp (Default Value - 0.5 %/%) | g36_vav_co_loops | 5.5.5.4 / 5.6.5.5 loop; tuning (no value given) |
| AV-123 | Damper airflow loop Ki (Default Value - 2 %/min/%) | g36_vav_co_loops |  |
| AV-124 | Damper rate limit while TAV (PWM) is active (Default Value - 100000 %/min) | g36_vav_co_loops | 5.2.2.1.f: damper returns to the last open position at once; no limit in TAV |
| BV-104 | Take cooling/heating loops from the zones area (1) or use this program's own loops (0) (Default Value - 0) | g36_vav_co_loops | the zones area also implements 5.3.4; choose ONE source |
| BV-105 | Vheat-max is scheduled (1) / not scheduled so Vheat-max = Vcool-max (0) (Default Value - 0) | g36_vav_co_loops | 3.1.2.1.b |
| AV-189 | Importance-Multiplier: static pressure reset requests (Default Value - 1) | g36_vav_co_alarms | 5.1.14.2.a.1 |
| AV-190 | Alarm exit hysteresis time (Default Value - 5 s) | g36_vav_co_alarms | 5.1.12.3.a |
| AV-191 | Level 3 post-exit suppression period (Default Value - 86400 s) | g36_vav_co_alarms | 5.1.12.5.c: 24 h |
| AV-192 | Level 4 post-exit suppression period (Default Value - 604800 s) | g36_vav_co_alarms | 5.1.12.5.d: 7 days |
| AV-193 | Low airflow Level 4 threshold (fraction of setpoint) (Default Value - 0.7) | g36_vav_co_alarms | 5.5.6.1.a |
| AV-194 | Low airflow Level 3 threshold (fraction of setpoint) (Default Value - 0.5) | g36_vav_co_alarms | 5.5.6.1.b |
| AV-195 | Low airflow alarm delay (Default Value - 600 s) | g36_vav_co_alarms | 5.5.6.1.a/b: 10 min |
| AV-196 | Sensor calibration / leaking damper threshold (fraction of Vcool-max) (Default Value - 0.1) | g36_vav_co_alarms | 5.5.6.2 |
| AV-197 | Sensor calibration / leaking damper threshold (absolute) (Default Value - 23.6 L/s) | g36_vav_co_alarms | 50 cfm = 23.6 L/s |
| AV-198 | Airflow sensor calibration alarm delay (Default Value - 1800 s) | g36_vav_co_alarms | 5.5.6.2: 30 min |
| AV-199 | Leaking damper alarm delay (Default Value - 600 s) | g36_vav_co_alarms | 5.5.6.3: 10 min |
| AV-200 | Box SystemOK: time achieving setpoints (Default Value - 300 s) | g36_vav_co_alarms | 5.1.19.3.b: 5 min |
| AV-205 | Importance-Multiplier: cooling SAT reset requests (Default Value - 1) | g36_vav_co_requests | 5.1.14.2.a.1 |
| AV-206 | Cooling SAT request: Tz above Tclg by (3 requests) (Default Value - 3 K) | g36_vav_co_requests | 5.5.8.1.a: 3 C (5 F) |
| AV-207 | Cooling SAT request: Tz above Tclg by (2 requests) (Default Value - 2 K) | g36_vav_co_requests | 5.5.8.1.b: 2 C (3 F) |
| AV-208 | Cooling SAT request time delay (Default Value - 120 s) | g36_vav_co_requests | 5.5.8.1.a/b: 2 min |
| AV-209 | Request on above (loop / damper / valve) (Default Value - 95 %) | g36_vav_co_requests | 8.1.c, 8.2.c, 8.3.c, 8.4.a |
| AV-210 | Request off below (loop / damper / valve) (Default Value - 85 %) | g36_vav_co_requests | 8.1.c, 8.2.c, 8.3.c |
| AV-211 | Static pressure request time delay (Default Value - 60 s) | g36_vav_co_requests | 5.5.8.2.a/b: 1 min |
| AV-212 | Setpoint-change suppression per K of difference (Default Value - 9 min/K) | g36_vav_co_requests | 5.1.20.1.b: 9 min per C (5 min per F) |
| AV-213 | Setpoint-change suppression maximum (Default Value - 30 min) | g36_vav_co_requests | 5.1.20.1.b: 30 min |
| AV-214 | Setpoint change detection threshold (Default Value - 0.01 K) | g36_vav_co_requests | 'any change' (5.1.20.1); small threshold to ignore AI noise |
| AV-215 | Request-hours accumulation interval x (Default Value - 5 min) | g36_vav_co_requests | 5.1.14.2.a.2: 5 min |
| AV-216 | Run-hours at which accumulators auto-reset (Default Value - 400 h) | g36_vav_co_requests | 5.1.14.2.a.5.i |
| AV-217 | Request-hours alarm: run-hours above (Default Value - 40 h) | g36_vav_co_requests | 5.1.14.2.a.6 |
| AV-218 | Request-hours alarm: cumulative % above (Default Value - 70 %) | g36_vav_co_requests | 5.1.14.2.a.6 |
| BV-200 | Take setpoint-change suppression from the zones area (1) or this program (0) (Default Value - 0) | g36_vav_co_requests | zone.sup_req_clg (zones area 5.1.20.1.b) vs. own timer |
| BV-231 | Reset request-hours accumulator: cooling SAT (momentary) (Default Value - 0) | g36_vav_co_requests | 5.5.7.e |
| BV-250 | Reset request-hours accumulator: static pressure (momentary) (Default Value - 0) | g36_vav_co_requests | 5.5.7.e |


## Reheat box (5.6)

### IN (shared, supplied by other areas or field wiring)

| Key | Point | Name | Units | Default | Used by | Expected producer |
|---|---|---|---|---|---|---|
| `ahu.sat` | AV-105 | AHU supply air temperature (measured) | C | 13 | alarms, loops | AHU area (ahu_a) |
| `ahu.sat_sp` | AV-113 | AHU supply air temperature setpoint (current) | C | 13 | loops | AHU area (ahu_a) |
| `ahu.sf_run` | BV-100 | AHU supply fan proven ON |  | 1 | alarms, loops | AHU area (ahu_a) |
| `ahu.system_ok` | BV-160 | AHU SystemOK (5.1.19) |  | 1 | alarms | AHU area (ahu_a) |
| `hw.plant_on` | BV-163 | Heating hot-water plant proven ON |  | 0 | alarms | HW plant area |
| `hw.system_ok` | BV-162 | Heating hot-water SystemOK (5.1.19) |  | 1 | alarms | HW plant area |
| `vr.vact` | AV-104 | Discharge airflow (measured) | L/s | 0 | alarms, loops, requests | field AI (4.1/4.2 hardwired) |
| `zg.ovr_damper` | AV-181 | Zone Group override: damper | enum | 0 | loops | zones area (zone-group switches 5.4.5) |
| `zg.ovr_flow` | AV-177 | Zone Group override: airflow setpoint | enum | 0 | loops | zones area (zone-group switches 5.4.5) |
| `zg.ovr_htg_off` | BV-147 | Zone Group override: heating off |  | 0 | loops | zones area (zone-group switches 5.4.5) |
| `zg.rh_reset_hw` | BV-318 | Zone Group / global request-hours reset: hot-water |  | 0 | requests | zones area (zone-group switches 5.4.5) |
| `zg.rh_reset_p` | BV-299 | Zone Group / global request-hours reset: static pressure |  | 0 | requests | zones area (zone-group switches 5.4.5) |
| `zg.rh_reset_sat` | BV-280 | Zone Group / global request-hours reset: cooling SAT |  | 0 | requests | zones area (zone-group switches 5.4.5) |
| `zone.Tclg` | AV-101 | Zone cooling setpoint (active) | C | 24 | loops, requests | zones area |
| `zone.Thtg` | AV-102 | Zone heating setpoint (active) | C | 21 | loops | zones area |
| `zone.Tz` | AV-100 | Zone temperature | C | 21 | loops, requests | zones area |
| `zone.dat` | AV-112 | Discharge air temperature | C | 18 | alarms, loops, requests | field AI (reheat DAT; cooling-only: not used) |
| `zone.loop_c` | AV-110 | Cooling loop output from the zones area (used when ext_loops = 1) | % | 0 | loops | zones area |
| `zone.loop_h` | AV-111 | Heating loop output from the zones area (used when ext_loops = 1) | % | 0 | loops | zones area |
| `zone.maint` | BV-161 | Terminal unit in maintenance mode (suppresses all alarms of this box) |  | 0 | alarms, requests | zones area |
| `zone.mode` | AV-103 | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 1 | loops, requests | zones area |
| `zone.sup_req_clg` | BV-239 | Cooling request suppression from the zones area (used when ext_sup = 1) |  | 0 | requests | zones area |
| `zone.tav_active` | BV-101 | Time-averaged ventilation (PWM) active, 5.2.2 |  | 0 | loops | zones area |
| `zone.tav_closed` | BV-102 | TAV closed period active (5.2.2.1.f) |  | 0 | loops | zones area |
| `zone.tav_last_pos` | AV-109 | Damper position of the previous TAV open period (5.2.2.1.f) | % | 0 | loops | zones area |
| `zone.vmin` | AV-106 | Zone minimum airflow Vmin (from 5.2 ventilation) | L/s | 0 | loops | zones area |
| `zone.vmin_star` | AV-107 | Occupied minimum airflow Vmin* (from 5.2 ventilation) | L/s | 0 | loops | zones area |
| `zone.vspt_star` | AV-108 | TAV airflow setpoint Vspt* (5.2.2.2) | L/s | 0 | loops | zones area |

### OUT (produced here; other areas read these)

| Key | Point | Name | Units | Producer | Consumer / note |
|---|---|---|---|---|---|
| `vr.loop_c` | AV-132 | Cooling loop output | % | g36_vav_rh_loops | trend |
| `vr.loop_h` | AV-133 | Heating loop output | % | g36_vav_rh_loops | trend |
| `vr.s_clg` | BV-105 | Zone State is cooling |  | g36_vav_rh_loops |  |
| `vr.s_htg` | BV-106 | Zone State is heating |  | g36_vav_rh_loops |  |
| `vr.state` | AV-134 | Zone State (1 Heating, 2 Deadband, 3 Cooling) | enum | g36_vav_rh_loops | trend / zones area |
| `vr.ep_cmax` | AV-135 | Endpoint: cooling maximum | L/s | g36_vav_rh_loops |  |
| `vr.ep_min` | AV-136 | Endpoint: minimum | L/s | g36_vav_rh_loops |  |
| `vr.ep_hmax` | AV-137 | Endpoint: heating maximum | L/s | g36_vav_rh_loops |  |
| `vr.ep_hmin` | AV-138 | Endpoint: heating minimum | L/s | g36_vav_rh_loops |  |
| `vr.vspt` | AV-139 | Active airflow setpoint | L/s | g36_vav_rh_loops | requests, alarms; damper loop |
| `zone.damper` | AV-140 | VAV damper position command | % | g36_vav_rh_loops | zones `g36_zone_tav` (`zone.damper`); AO command |
| `vr.dat_sp` | AV-141 | Discharge air temperature setpoint | C | g36_vav_rh_loops | requests, alarms |
| `vr.valve_en` | BV-107 | Heating coil control enabled |  | g36_vav_rh_loops |  |
| `vr.valve` | AV-142 | Heating signal (coil/valve command) | % | g36_vav_rh_loops | AO / SCR command |
| `zone.vspt` | AV-174 | Active airflow setpoint before TAV (to zones area TAV program) | L/s | g36_vav_rh_loops | zones `g36_zone_tav` (`zone.vspt`) |
| `vr.alm_lowflow4` | BV-173 | Low airflow alarm (Level 4) |  | g36_vav_rh_alarms |  |
| `vr.alm_lowflow3` | BV-181 | Low airflow alarm (Level 3) |  | g36_vav_rh_alarms |  |
| `vr.alm_flowcal` | BV-189 | Airflow sensor calibration alarm (Level 3) |  | g36_vav_rh_alarms |  |
| `vr.alm_leakdmp` | BV-199 | Leaking damper alarm (Level 4) |  | g36_vav_rh_alarms |  |
| `vr.alm_lowdat4` | BV-211 | Low discharge air temperature alarm (Level 4) |  | g36_vav_rh_alarms |  |
| `vr.alm_lowdat3` | BV-219 | Low discharge air temperature alarm (Level 3) |  | g36_vav_rh_alarms |  |
| `vr.alm_leakvlv` | BV-229 | Leaking valve alarm (Level 4) |  | g36_vav_rh_alarms |  |
| `vr.systemok` | BV-235 | VAV box SystemOK |  | g36_vav_rh_alarms | request-hours accumulation; downstream suppression |
| `vr.in_alarm` | BV-237 | VAV box in alarm (suppresses zone alarms for this zone only) |  | g36_vav_rh_alarms | zones area: suppress that zone's alarms (5.1.19.6 last bullet) |
| `vr.r_sat_raw` | AV-256 | Cooling SAT requests before multiplier | # | g36_vav_rh_requests | ahu_a zone request slot (before its own multiplier) |
| `vr.r_sat` | AV-257 | Cooling SAT reset requests (to AHU) | # | g36_vav_rh_requests | AHU SAT reset T&R (ahu_a `ahu.R_sat`): requests after multiplier |
| `vr.r_p_raw` | AV-258 | Static pressure requests before multiplier | # | g36_vav_rh_requests | ahu_a zone request slot (before its own multiplier) |
| `vr.r_p` | AV-259 | Static pressure reset requests (to AHU) | # | g36_vav_rh_requests | AHU static pressure T&R: requests after multiplier |
| `vr.r_hw_raw` | AV-260 | Hot-water reset requests before multiplier | # | g36_vav_rh_requests | HW plant, before multiplier |
| `vr.r_hw` | AV-261 | Hot-water reset requests (to HW plant) | # | g36_vav_rh_requests | HW plant T&R (supply temperature / pump DP reset): hot-water reset requests after multiplier |
| `vr.r_hwp` | AV-262 | Heating hot-water plant requests | # | g36_vav_rh_requests | Heating hot-water plant requests (5.6.8.4), 1 or 0: plant start/stop logic |
| `vr.sup_sp` | BV-240 | Setpoint-change suppression active |  | g36_vav_rh_requests |  |
| `vr.alm_rh_sat` | BV-293 | Request-hours alarm cooling SAT (Level 4) |  | g36_vav_rh_requests |  |
| `vr.alm_rh_p` | BV-312 | Request-hours alarm static pressure (Level 4) |  | g36_vav_rh_requests |  |
| `vr.alm_rh_hw` | BV-331 | Request-hours alarm hot-water (Level 4) |  | g36_vav_rh_requests |  |

### Operator / commissioning points written or read here (zone-level)

| Point | Name | Program | Note |
|---|---|---|---|
| AV-176 | Override: airflow setpoint (0 none, 1 zero, 2 Vcool-max, 3 Vmin, 4 Vheat-max) | g36_vav_rh_loops | zone-level override switch (copied from `zg.*` when that changes; write at P8) |
| AV-180 | Override: damper (0 none, 1 closed, 2 open) | g36_vav_rh_loops | zone-level override switch (copied from `zg.*` when that changes; write at P8) |
| BV-146 | Override: force heating OFF/closed | g36_vav_rh_loops | zone-level override switch (copied from `zg.*` when that changes; write at P8) |
| AV-288 | Request-hours accumulator: cooling SAT | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-289 | System run-hours total (cooling SAT accumulator) | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-290 | Cumulative % request-hours: cooling SAT | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-301 | Request-hours accumulator: static pressure | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-302 | System run-hours total (static pressure accumulator) | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-303 | Cumulative % request-hours: static pressure | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-314 | Request-hours accumulator: hot-water | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-315 | System run-hours total (hot-water accumulator) | g36_vav_rh_requests | accumulator output (AV, keep) |
| AV-316 | Cumulative % request-hours: hot-water | g36_vav_rh_requests | accumulator output (AV, keep) |

### PAR (design values and standard defaults)

| Point | Name (default in name) | Program | Note |
|---|---|---|---|
| AV-114 | Cooling loop Kp (Default Value - 25 %/K) | g36_vav_rh_loops | tuning; 5.3.4.4 requires adjustable P and I (no value given) |
| AV-115 | Cooling loop Ki (Default Value - 2 %/min/K) | g36_vav_rh_loops | small relative to Kp (5.3.4.4) |
| AV-116 | Heating loop Kp (Default Value - 25 %/K) | g36_vav_rh_loops |  |
| AV-117 | Heating loop Ki (Default Value - 2 %/min/K) | g36_vav_rh_loops |  |
| AV-118 | Loop output max rate of change (Default Value - 25 %/min) | g36_vav_rh_loops | 5.1.9 default 25 %/min (all loops) |
| AV-119 | Loop disable delay (zero output, wrong side of setpoint) (Default Value - 30 s) | g36_vav_rh_loops | 5.3.4.1 |
| AV-120 | Vcool-max (designer) (Default Value - 300 L/s) | g36_vav_rh_loops | 3.1.2 designer value; PLACEHOLDER |
| AV-121 | Vheat-max (designer) (Default Value - 150 L/s) | g36_vav_rh_loops | 3.1.2 designer value; PLACEHOLDER |
| AV-122 | Vmin scheduled (designer; used when ventilation inputs are not wired) (Default Value - 60 L/s) | g36_vav_rh_loops | 3.1.2 designer value (or AUTO via 5.2); PLACEHOLDER |
| BV-103 | Use Vmin/Vmin* inputs from 5.2 ventilation (1) or the scheduled Vmin (0) (Default Value - 0) | g36_vav_rh_loops | 1 = AUTO per 3.1.2.1.c / 5.2 |
| AV-123 | Heating SAT / DAT margin above room temperature (Default Value - 3 K) | g36_vav_rh_loops | 5.5.5.3.a, 5.6.5.3.b, 5.6.6.5: 3 C (5 F) |
| AV-124 | Damper airflow loop Kp (Default Value - 0.5 %/%) | g36_vav_rh_loops | 5.5.5.4 / 5.6.5.5 loop; tuning (no value given) |
| AV-125 | Damper airflow loop Ki (Default Value - 2 %/min/%) | g36_vav_rh_loops |  |
| AV-126 | Damper rate limit while TAV (PWM) is active (Default Value - 100000 %/min) | g36_vav_rh_loops | 5.2.2.1.f: damper returns to the last open position at once; no limit in TAV |
| BV-104 | Take cooling/heating loops from the zones area (1) or use this program's own loops (0) (Default Value - 0) | g36_vav_rh_loops | the zones area also implements 5.3.4; choose ONE source |
| AV-127 | Vheat-min (designer) (Default Value - 0 L/s) | g36_vav_rh_loops | 3.1.2.2.e: zero for HW coils; PLACEHOLDER |
| AV-128 | MaxT: max DAT rise above heating setpoint (Default Value - 11 K) | g36_vav_rh_loops | 3.1.2.2.d designer; <=11 K per 90.1; PLACEHOLDER |
| AV-129 | Minimum DAT in Occupied Mode (Default Value - 10 C) | g36_vav_rh_loops | 5.6.5.4: 10 C (50 F) |
| AV-130 | Reheat coil loop Kp (Default Value - 5 %/K) | g36_vav_rh_loops | 5.6.5.3.c; tuning (no value given) |
| AV-131 | Reheat coil loop Ki (Default Value - 3 %/min/K) | g36_vav_rh_loops |  |
| AV-215 | Importance-Multiplier: static pressure reset requests (Default Value - 1) | g36_vav_rh_alarms | 5.1.14.2.a.1 |
| AV-216 | Alarm exit hysteresis time (Default Value - 5 s) | g36_vav_rh_alarms | 5.1.12.3.a |
| AV-217 | Level 3 post-exit suppression period (Default Value - 86400 s) | g36_vav_rh_alarms | 5.1.12.5.c: 24 h |
| AV-218 | Level 4 post-exit suppression period (Default Value - 604800 s) | g36_vav_rh_alarms | 5.1.12.5.d: 7 days |
| AV-219 | Low airflow Level 4 threshold (fraction of setpoint) (Default Value - 0.7) | g36_vav_rh_alarms | 5.6.6.1.a |
| AV-220 | Low airflow Level 3 threshold (fraction of setpoint) (Default Value - 0.5) | g36_vav_rh_alarms | 5.6.6.1.b |
| AV-221 | Low airflow alarm delay (Default Value - 600 s) | g36_vav_rh_alarms | 5.6.6.1.a/b: 10 min |
| AV-222 | Sensor calibration / leaking damper threshold (fraction of Vcool-max) (Default Value - 0.1) | g36_vav_rh_alarms | 5.6.6.3 |
| AV-223 | Sensor calibration / leaking damper threshold (absolute) (Default Value - 23.6 L/s) | g36_vav_rh_alarms | 50 cfm = 23.6 L/s |
| AV-224 | Airflow sensor calibration alarm delay (Default Value - 1800 s) | g36_vav_rh_alarms | 5.6.6.3: 30 min |
| AV-225 | Leaking damper alarm delay (Default Value - 600 s) | g36_vav_rh_alarms | 5.6.6.4: 10 min |
| AV-226 | Box SystemOK: time achieving setpoints (Default Value - 300 s) | g36_vav_rh_alarms | 5.1.19.3.b: 5 min |
| AV-227 | Importance-Multiplier: hot-water reset requests (Default Value - 1) | g36_vav_rh_alarms | 5.1.14.2.a.1 |
| AV-228 | Low DAT Level 4: DAT below setpoint by (Default Value - 8.3 K) | g36_vav_rh_alarms | 5.6.6.2.a: 8.3 C (15 F) |
| AV-229 | Low DAT Level 3: DAT below setpoint by (Default Value - 17 K) | g36_vav_rh_alarms | 5.6.6.2.b: 17 C (30 F) |
| AV-230 | Low DAT alarm delay (Default Value - 600 s) | g36_vav_rh_alarms | 5.6.6.2.a/b: 10 min |
| AV-231 | Leaking valve alarm delay (Default Value - 900 s) | g36_vav_rh_alarms | 5.6.6.5: 15 min |
| AV-238 | Importance-Multiplier: cooling SAT reset requests (Default Value - 1) | g36_vav_rh_requests | 5.1.14.2.a.1 |
| AV-239 | Cooling SAT request: Tz above Tclg by (3 requests) (Default Value - 3 K) | g36_vav_rh_requests | 5.6.8.1.a: 3 C (5 F) |
| AV-240 | Cooling SAT request: Tz above Tclg by (2 requests) (Default Value - 2 K) | g36_vav_rh_requests | 5.6.8.1.b: 2 C (3 F) |
| AV-241 | Cooling SAT request time delay (Default Value - 120 s) | g36_vav_rh_requests | 5.6.8.1.a/b: 2 min |
| AV-242 | Request on above (loop / damper / valve) (Default Value - 95 %) | g36_vav_rh_requests | 8.1.c, 8.2.c, 8.3.c, 8.4.a |
| AV-243 | Request off below (loop / damper / valve) (Default Value - 85 %) | g36_vav_rh_requests | 8.1.c, 8.2.c, 8.3.c |
| AV-244 | Static pressure request time delay (Default Value - 60 s) | g36_vav_rh_requests | 5.6.8.2.a/b: 1 min |
| AV-245 | Setpoint-change suppression per K of difference (Default Value - 9 min/K) | g36_vav_rh_requests | 5.1.20.1.b: 9 min per C (5 min per F) |
| AV-246 | Setpoint-change suppression maximum (Default Value - 30 min) | g36_vav_rh_requests | 5.1.20.1.b: 30 min |
| AV-247 | Setpoint change detection threshold (Default Value - 0.01 K) | g36_vav_rh_requests | 'any change' (5.1.20.1); small threshold to ignore AI noise |
| AV-248 | Request-hours accumulation interval x (Default Value - 5 min) | g36_vav_rh_requests | 5.1.14.2.a.2: 5 min |
| AV-249 | Run-hours at which accumulators auto-reset (Default Value - 400 h) | g36_vav_rh_requests | 5.1.14.2.a.5.i |
| AV-250 | Request-hours alarm: run-hours above (Default Value - 40 h) | g36_vav_rh_requests | 5.1.14.2.a.6 |
| AV-251 | Request-hours alarm: cumulative % above (Default Value - 70 %) | g36_vav_rh_requests | 5.1.14.2.a.6 |
| BV-238 | Take setpoint-change suppression from the zones area (1) or this program (0) (Default Value - 0) | g36_vav_rh_requests | zone.sup_req_clg (zones area 5.1.20.1.b) vs. own timer |
| AV-252 | HW request: DAT below setpoint by (3 requests) (Default Value - 17 K) | g36_vav_rh_requests | 5.6.8.3.a: 17 C (30 F) |
| AV-253 | HW request: DAT below setpoint by (2 requests) (Default Value - 8 K) | g36_vav_rh_requests | 5.6.8.3.b: 8 C printed (15 F = 8.3 K) |
| AV-254 | HW request time delay (Default Value - 300 s) | g36_vav_rh_requests | 5.6.8.3.a/b: 5 min |
| AV-255 | HW plant request off below (valve) (Default Value - 10 %) | g36_vav_rh_requests | 5.6.8.4.a: 10 % |
| BV-279 | Reset request-hours accumulator: cooling SAT (momentary) (Default Value - 0) | g36_vav_rh_requests | 5.6.7.g |
| BV-298 | Reset request-hours accumulator: static pressure (momentary) (Default Value - 0) | g36_vav_rh_requests | 5.6.7.g |
| BV-317 | Reset request-hours accumulator: hot-water (momentary) (Default Value - 0) | g36_vav_rh_requests | 5.6.7.g |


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
