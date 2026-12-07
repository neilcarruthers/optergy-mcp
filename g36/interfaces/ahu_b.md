# Interface of area `ahu_b` (G36-2021 5.16 second half: damper arbitration, minimum OA, relief/return, freeze, alarms, AFDD)

Generated 2026-10-25 by tools/docs_ahu_b.py from the programs themselves. Shared names follow CONVENTIONS.md (`ahu.*`, `site.*`, `zone.*`, `chw.*`, `hw.*`, `alarm.*`).

## 1. Programs and recommended execution order

| # | Program | Clauses | Blocks |
|---|---|---|---|
| 1 | `g36_ahub_vent` | 5.16.3, 5.16.4.1-.2, 5.16.5.1-.2, 5.16.6.1-.2, 5.16.11.2 fractions; 3.1.4.2, 3.2.1.3 | 136 |
| 2 | `g36_ahub_econ` | 5.1.17.1-.3, 3.1.4.3, 5.1.5.1 | 150 |
| 3 | `g36_ahub_freeze` | 5.16.12.1-.3 | 42 |
| 4 | `g36_ahub_minoa` | 5.16.4.3-.4, 5.16.5.3-.4, 5.16.6.3, 5.16.2.3.a.1/b.1-3 | 88 |
| 5 | `g36_ahub_map` | 5.16.2.3 (damper legs), 5.16.12 overrides, 5.16.15, 5.1.17.1 | 46 |
| 6 | `g36_ahub_bp` | 5.16.8, 5.16.9, 5.16.10, 5.16.11; 3.2.1.2.a.2-3, 3.2.1.4, 3.2.1.5 | 220 |
| 7 | `g36_ahub_req` | 5.16.16.1-.4, 5.1.14.2 | 93 |
| 8 | `g36_ahub_alarm` | 5.16.13.1-.5, 5.1.12.1-.5, 5.1.19.2-.7, 5.1.14.2.a.6, 5.16.12.2/.3 alarms | 259 |
| 9 | `g36_ahub_afdd` | 5.16.14.1-.15, Tables 5.16.14.2-.4, .7, .8 | 659 |

Programs run in separate PT projects. Producer -> consumer links that point backwards in this order (minoa <-> map, req -> alarm -> afdd) are one-scan lag by design and have no stability impact.

## 2. Configuration switches (parameters; engineer selections)

| Parameter (shared key) | Values | Standard |
|---|---|---|
| `ahu.bp_method` | 0 barometric relief only, 1 relief damper without fan (5.16.8), 2 relief fan(s) (5.16.9), 3 return fan with direct building pressure (5.16.10), 4 return fan with airflow tracking (5.16.11) | 5.16.7 selection note (p.126) |
| `ahu.oa_ctl` | 1 separate min OA damper + DP (5.16.4), 2 separate damper + AFMS (5.16.5), 3 single common damper + AFMS (5.16.6); common damper with DP is not supported by the standard | 5.16.3 selection note (p.116) |
| `ahu.vent_t24` | 0 ASHRAE 62.1, 1 California Title 24 | 5.16.3 |
| `ahu.econ_basis` | 1 ASHRAE 90.1-2019, 2 California Title 24-2019 | 3.1.4.3 (p.11) |
| econ `cz` | ASHRAE: 11=1a 12=1b 21=2a 22=2b 31=3a 32=3b 33=3c 41=4a 42=4b 43=4c 51=5a 52=5b 53=5c 61=6a 62=6b 70=7 80=8; Title 24: 1..16 | 5.1.17.2/.3 (p.53) |
| `ahu.econ_dev` | 1 fixed dry bulb, 2 differential dry bulb, 3 fixed + differential dry bulb, 4 fixed enthalpy + fixed dry bulb, 5 differential enthalpy + fixed dry bulb (90.1 only) | 3.1.4.3.a.2 / b.2 (p.11-12) |
| `ahu.has_htg` (ahu_a), `ahu.has_clg`, `ahu.has_mat` | coil / sensor presence | 5.16.2.3, 5.16.14.8 table notes |

Return-fan units are `bp_method` 3 or 4; relief damper / relief fan units are 1 or 2; 0 is barometric relief with a return-damper-position sequence only (relief dampers follow no loop).

## 3. OUT (shared): points ahu_b produces

| Key | Point | Name | Unit | Owner / producer | Consumed by |
|---|---|---|---|---|---|
| `ahu.ev` | AV-2146 | System ventilation efficiency Ev |  | g36_ahub_vent | - |
| `ahu.vps_occ` | AV-2147 | Vps: primary airflow total of Occupied-Mode zones (5.16.3.1.d) | L/s | g36_ahub_vent | - |
| `ahu.minoa_sp` | AV-2186 | Minimum outdoor airflow setpoint MinOAsp | L/s | g36_ahub_vent | g36_ahub_afdd, g36_ahub_minoa |
| `ahu.mindp_sp` | AV-2191 | Minimum OA damper DP setpoint MinDPsp | Pa | g36_ahub_vent | g36_ahub_minoa |
| `ahu.frac_a` | AV-2202 | Occupied fraction of area-component OA (62.1) |  | g36_ahub_vent | g36_ahub_bp |
| `ahu.frac_v` | AV-2214 | Occupied fraction of Varea-min (Title 24) |  | g36_ahub_vent | g36_ahub_bp |
| `ahu.co2_max` | AV-2216 | Highest zone CO2 loop signal | % | g36_ahub_vent | - |
| `ahu.frz_hw_cmd` | AV-2298 | Freeze protection heating coil command | % | g36_ahub_freeze | g36_ahub_map |
| `ahu.frz_hw_req` | AV-2299 | Freeze protection hot-water plant requests | # | g36_ahub_freeze | g36_ahub_req |
| `ahu.ret_damper` | AV-2303 | Return air damper position (commanded) | % | g36_ahub_map | g36_ahub_afdd, g36_ahub_bp, g36_ahub_minoa |
| `ahu.eco_damper` | AV-2304 | Economizer OA damper position (commanded) | % | g36_ahub_map | g36_ahub_afdd, g36_ahub_minoa |
| `ahu.mra_p` | AV-2323 | MRA-P return damper threshold | % | g36_ahub_minoa | - |
| `ahu.moa_p` | AV-2325 | MOA-P economizer damper threshold | % | g36_ahub_minoa | - |
| `ahu.maxra_p` | AV-2341 | Return air damper maximum position MaxRA-P | % | g36_ahub_minoa | g36_ahub_afdd, g36_ahub_map |
| `ahu.minoa_p` | AV-2345 | Economizer damper minimum position MinOA-P | % | g36_ahub_minoa | g36_ahub_afdd, g36_ahub_map |
| `ahu.maxoa_p` | AV-2348 | Economizer damper maximum position MaxOA-P | % | g36_ahub_minoa | g36_ahub_map |
| `ahu.minoa_damper` | AV-2378 | Minimum OA damper command | % | g36_ahub_map | - |
| `ahu.hw_valve` | AV-2382 | Heating coil (HW) valve command | % | g36_ahub_map | g36_ahub_afdd, g36_ahub_req |
| `ahu.chw_valve` | AV-2385 | Cooling coil (CHW) valve command | % | g36_ahub_map | g36_ahub_afdd, g36_ahub_req |
| `ahu.bldg_dp` | AV-2502 | Building static pressure (5-min average, highest sensor) | Pa | g36_ahub_bp | g36_ahub_alarm |
| `ahu.bp_loop` | AV-2507 | Building pressure loop output | % | g36_ahub_bp | - |
| `ahu.rfdsp_sp` | AV-2514 | Return-fan discharge static pressure setpoint | Pa | g36_ahub_bp | - |
| `ahu.srdiff_star` | AV-2522 | Active differential airflow S-R-DIFF* | L/s | g36_ahub_bp | - |
| `ahu.sf_speed_max` | AV-2529 | Supply fan maximum speed (airflow tracking limit) | % | g36_ahub_bp | - |
| `ahu.sf_speed_lim` | AV-2535 | Supply fan speed command after airflow-tracking limit | % | g36_ahub_bp | - |
| `ahu.rf_speed` | AV-2538 | Return fan speed command | % | g36_ahub_bp | - |
| `ahu.rlf_speed` | AV-2558 | Relief fan speed signal (all operating fans) | % | g36_ahub_bp | - |
| `ahu.rlf_stage` | AV-2559 | Relief fan stage |  | g36_ahub_bp | - |
| `ahu.exh_damper` | AV-2560 | Relief / exhaust damper command | % | g36_ahub_bp | - |
| `ahu.raw_r_chw` | AV-2583 | AHU CHW reset requests before multiplier | # | g36_ahub_req | - |
| `ahu.r_chw` | AV-2584 | AHU CHW reset requests (after Importance-Multiplier) | # | g36_ahub_req | - |
| `ahu.r_chw_plant` | AV-2590 | Chiller plant request | # | g36_ahub_req | - |
| `ahu.raw_r_hw` | AV-2598 | AHU HW reset requests before multiplier | # | g36_ahub_req | - |
| `ahu.r_hw` | AV-2599 | AHU HW reset requests (after multiplier, with freeze protection requests) | # | g36_ahub_req | - |
| `ahu.r_hw_plant` | AV-2601 | Heating hot-water plant request | # | g36_ahub_req | - |
| `ahu.rh_chw` | AV-2611 | Request-Hours CHW reset requests | h | g36_ahub_req | - |
| `ahu.cum_chw` | AV-2616 | Cumulative %-Request-Hours CHW | % | g36_ahub_req | - |
| `ahu.rh_hw` | AV-2619 | Request-Hours HW reset requests | h | g36_ahub_req | - |
| `ahu.cum_hw` | AV-2624 | Cumulative %-Request-Hours HW | % | g36_ahub_req | - |
| `ahu.filter_lim` | AV-2730 | Filter DP alarm limit (larger of DP100*x^1.4 and 12.5 Pa) | Pa | g36_ahub_alarm | - |
| `ahu.pct_oa` | AV-2914 | Actual outdoor air fraction %OA | % | g36_ahub_afdd | - |
| `ahu.pct_oamin` | AV-2915 | Active minimum outdoor air fraction %OAmin | % | g36_ahub_afdd | - |
| `ahu.os` | AV-2929 | AHU operating state (1-5) |  | g36_ahub_afdd | - |
| `ahu.os_changes` | AV-2992 | Number of operating-state changes in the previous 60 minutes | # | g36_ahub_afdd | - |
| `ahu.sf_lockout` | BV-408 | Supply fan forced off by protection (freeze stage 3, high static etc.) |  | g36_ahub_freeze | - |
| `ahu.system_ok` | BV-409 | SystemOK (5.1.19) for request-hours accumulators |  | g36_ahub_alarm | g36_ahub_req |
| `ahu.econ_cfg_err` | BV-2091 | Economizer high-limit configuration invalid (economizer locked out) |  | g36_ahub_econ | - |
| `ahu.econ_hl` | BV-2105 | Economizer high-limit conditions exceeded (5.1.17) |  | g36_ahub_econ | g36_ahub_map, g36_ahub_minoa |
| `ahu.oat_valid` | BV-2110 | AHU OAT sensor valid (5.1.5.1) |  | g36_ahub_econ | g36_ahub_map |
| `ahu.frz3` | BV-2126 | Freeze stage 3 active (unit shut down) |  | g36_ahub_freeze | g36_ahub_alarm, g36_ahub_map, g36_ahub_req |
| `ahu.frz_chw` | BV-2127 | Freeze: energize CHW pump system and open cooling valve |  | g36_ahub_freeze | - |
| `ahu.frz2` | BV-2133 | Freeze stage 2 active (OA dampers closed 1 h) |  | g36_ahub_freeze | g36_ahub_alarm, g36_ahub_map |
| `ahu.frz1` | BV-2142 | Freeze stage 1 active (economizer locked out, coil holds SAT) |  | g36_ahub_freeze | g36_ahub_map, g36_ahub_req |
| `ahu.minoa_open` | BV-2158 | Minimum OA damper open command |  | g36_ahub_minoa | g36_ahub_bp, g36_ahub_map |
| `ahu.mc_en` | BV-2177 | Minimum OA control enabled (5.16.4.4 / 5.16.5.4) |  | g36_ahub_minoa | - |
| `ahu.mc_eco_close` | BV-2182 | Min OA control: close economizer damper |  | g36_ahub_minoa | g36_ahub_map |
| `ahu.mc_ret_open` | BV-2196 | Return damper forced fully open (min OA control sequence) |  | g36_ahub_minoa | g36_ahub_map |
| `ahu.mc_ret_direct` | BV-2198 | Return damper directly controlled to MaxRA-P |  | g36_ahub_minoa | g36_ahub_map |
| `ahu.rlf_alarm1` | BV-2220 | Relief fan 1 Level 2 fan alarm |  | g36_ahub_alarm | g36_ahub_bp |
| `ahu.rlf_alarm2` | BV-2221 | Relief fan 2 Level 2 fan alarm |  | g36_ahub_alarm | g36_ahub_bp |
| `ahu.rf_cmd` | BV-2237 | Return fan start command |  | g36_ahub_bp | g36_ahub_alarm |
| `ahu.rlf_cmd1` | BV-2277 | Relief fan 1 start command |  | g36_ahub_bp | g36_ahub_alarm |
| `ahu.rlf_damper1` | BV-2282 | Relief fan 1 discharge damper command |  | g36_ahub_bp | - |
| `ahu.rlf_cmd2` | BV-2286 | Relief fan 2 start command |  | g36_ahub_bp | g36_ahub_alarm |
| `ahu.rlf_damper2` | BV-2291 | Relief fan 2 discharge damper command |  | g36_ahub_bp | - |
| `ahu.rh_cond_chw` | BV-2324 | CHW request-hours Level 4 alarm condition |  | g36_ahub_req | g36_ahub_alarm |
| `ahu.rh_cond_hw` | BV-2332 | HW request-hours Level 4 alarm condition |  | g36_ahub_req | g36_ahub_alarm |
| `ahu.fdd_any` | BV-2339 | Any AFDD fault alarm active |  | g36_ahub_afdd | g36_ahub_alarm |
| `alarm.ahu_a_maint_log` | BV-2353 | AHU fan maintenance interval (Level 4, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_maint` | BV-2358 | AHU fan maintenance interval (Level 4) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_fan_start_log` | BV-2366 | AHU fan commanded on, status off (Level 2, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_fan_start` | BV-2371 | AHU fan commanded on, status off (Level 2) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_fan_stop_log` | BV-2378 | AHU fan commanded off, status on (Level 4, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_fan_stop` | BV-2383 | AHU fan commanded off, status on (Level 4) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rf_start_log` | BV-2390 | Return fan commanded on, status off (Level 2, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rf_start` | BV-2395 | Return fan commanded on, status off (Level 2) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rlf1_start_log` | BV-2402 | Relief fan 1 commanded on, status off (Level 2, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rlf1_start` | BV-2407 | Relief fan 1 commanded on, status off (Level 2) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rlf2_start_log` | BV-2414 | Relief fan 2 commanded on, status off (Level 2, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rlf2_start` | BV-2419 | Relief fan 2 commanded on, status off (Level 2) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_filter_log` | BV-2430 | Filter pressure drop high (Level 4, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_filter` | BV-2435 | Filter pressure drop high (Level 4) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_bp_hi_log` | BV-2448 | High building pressure (Level 3, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_bp_hi` | BV-2453 | High building pressure (Level 3) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_bp_lo_log` | BV-2462 | Low building pressure (Level 4, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_bp_lo` | BV-2467 | Low building pressure (Level 4) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_frz2_log` | BV-2473 | Freeze stage 2: minimum ventilation interrupted (Level 3, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_frz2` | BV-2478 | Freeze stage 2: minimum ventilation interrupted (Level 3) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_frz3_log` | BV-2484 | Freeze stage 3: unit shut down by freeze protection (Level 2, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_frz3` | BV-2489 | Freeze stage 3: unit shut down by freeze protection (Level 2) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rh_chw_log` | BV-2495 | CHW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rh_chw` | BV-2500 | CHW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rh_hw_log` | BV-2506 | HW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4, logged, unsuppressed) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_rh_hw` | BV-2511 | HW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4) |  | g36_ahub_alarm | - |
| `alarm.ahu_a_maint_daily` | BV-2512 | Device still in maintenance mode (daily, Level 3) |  | g36_ahub_alarm | - |
| `alarm.ahu_fc01_log` | BV-2647 | FC#1 DSP too low with fan at full speed (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc01` | BV-2652 | FC#1 DSP too low with fan at full speed (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc02_log` | BV-2660 | FC#2 MAT too low; should be between RAT and OAT (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc02` | BV-2665 | FC#2 MAT too low; should be between RAT and OAT (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc03_log` | BV-2673 | FC#3 MAT too high; should be between RAT and OAT (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc03` | BV-2678 | FC#3 MAT too high; should be between RAT and OAT (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc04_log` | BV-2686 | FC#4 Too many changes in operating state (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc04` | BV-2691 | FC#4 Too many changes in operating state (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc05_log` | BV-2701 | FC#5 SAT too low; should be higher than MAT (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc05` | BV-2706 | FC#5 SAT too low; should be higher than MAT (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc06_log` | BV-2717 | FC#6 OA fraction too low or too high; should equal %OAmin (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc06` | BV-2722 | FC#6 OA fraction too low or too high; should equal %OAmin (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc07_log` | BV-2732 | FC#7 SAT too low in full heating (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc07` | BV-2737 | FC#7 SAT too low in full heating (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc08_log` | BV-2746 | FC#8 SAT and MAT should be approximately equal (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc08` | BV-2751 | FC#8 SAT and MAT should be approximately equal (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc09_log` | BV-2760 | FC#9 OAT too high for free cooling without mechanical cooling (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc09` | BV-2765 | FC#9 OAT too high for free cooling without mechanical cooling (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc10_log` | BV-2774 | FC#10 OAT and MAT should be approximately equal (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc10` | BV-2779 | FC#10 OAT and MAT should be approximately equal (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc11_log` | BV-2788 | FC#11 OAT too low for mechanical cooling (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc11` | BV-2793 | FC#11 OAT too low for mechanical cooling (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc12_log` | BV-2806 | FC#12 SAT too high; should be less than MAT (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc12` | BV-2811 | FC#12 SAT too high; should be less than MAT (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc13_log` | BV-2823 | FC#13 SAT too high in full cooling (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc13` | BV-2828 | FC#13 SAT too high in full cooling (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc14_log` | BV-2839 | FC#14 Temperature drop across inactive cooling coil (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc14` | BV-2844 | FC#14 Temperature drop across inactive cooling coil (Level 3) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc15_log` | BV-2856 | FC#15 Temperature rise across inactive heating coil (Level 3, logged, unsuppressed) |  | g36_ahub_afdd | - |
| `alarm.ahu_fc15` | BV-2861 | FC#15 Temperature rise across inactive heating coil (Level 3) |  | g36_ahub_afdd | - |

## 4. IN (shared): points ahu_b needs from other areas or field I/O

| Key | Point | Name | Unit | Owner / producer | Consumed by |
|---|---|---|---|---|---|
| `ahu.mode` | AV-400 | AHU mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | ahu_a (g36_ahu_mode_fan) | g36_ahub_econ |
| `ahu.vps` | AV-401 | Supply airflow Vps (sum of VAV box airflow or AFMS) | L/s | ahu_a (g36_ahu_mode_fan) | g36_ahub_afdd, g36_ahub_alarm, g36_ahub_bp |
| `ahu.dsp` | AV-402 | Duct static pressure (DSP) | Pa | ahu_a (field AI) | g36_ahub_afdd, g36_ahub_alarm |
| `ahu.dsp_sp` | AV-403 | Duct static pressure setpoint | Pa | ahu_a (g36_ahu_sp_reset) | g36_ahub_afdd, g36_ahub_alarm |
| `ahu.sf_speed` | AV-404 | Supply fan speed command | % | ahu_a (g36_ahu_sp_reset) | g36_ahub_afdd, g36_ahub_alarm, g36_ahub_bp, g36_ahub_minoa |
| `ahu.sat` | AV-405 | Supply air temperature | C | ahu_a (field AI) | g36_ahub_afdd, g36_ahub_alarm, g36_ahub_freeze, g36_ahub_req |
| `site.oat` | AV-406 | Outdoor air temperature | C | ahu_a (field AI / site) | g36_ahub_afdd, g36_ahub_econ |
| `ahu.sat_sp` | AV-409 | Supply air temperature setpoint | C | ahu_a (g36_ahu_sat_reset) | g36_ahub_afdd, g36_ahub_alarm, g36_ahub_req |
| `ahu.sat_loop` | AV-411 | SAT control loop signal 0-100 (Figure 5.16.2.3 x-axis; deadband = X1) | % | ahu_a (g36_ahu_sat_reset) | g36_ahub_map |
| `ahu.htg_coil_loop` | AV-412 | Heating coil command from SAT loop (before freeze override) | % | ahu_a (g36_ahu_sat_reset) | g36_ahub_map |
| `ahu.clg_coil_loop` | AV-413 | Cooling coil command from SAT loop (before freeze override) | % | ahu_a (g36_ahu_sat_reset) | g36_ahub_map |
| `ahu.sat_x1` | AV-414 | SAT loop signal X1: heating coil reaches 0 % (= deadband, economizer at minimum) | % | ahu_a (g36_ahu_sat_reset) | g36_ahub_map |
| `ahu.sat_x2` | AV-415 | SAT loop signal X2: cooling coil starts opening (economizer/return legs finished) | % | ahu_a (g36_ahu_sat_reset) | g36_ahub_map |
| `ahu.min_fan_spd` | AV-421 | Supply fan minimum speed (TAB) | % | ahu_a (g36_ahu_sp_reset) | g36_ahub_minoa |
| `zone.mode1` | AV-430 | Zone group 1 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | ahu_a (zone agent) | g36_ahub_afdd |
| `zone.mode2` | AV-431 | Zone group 2 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | ahu_a (zone agent) | g36_ahub_afdd |
| `zone.mode3` | AV-432 | Zone group 3 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | ahu_a (zone agent) | g36_ahub_afdd |
| `zone.mode4` | AV-433 | Zone group 4 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | ahu_a (zone agent) | g36_ahub_afdd |
| `ahu.rat` | AV-2217 | Return air temperature | C | field / other area | g36_ahub_afdd, g36_ahub_econ |
| `site.oa_h` | AV-2218 | Outdoor air enthalpy (external Enthalpy block) | kJ/kg | field / other area | g36_ahub_econ |
| `ahu.ra_h` | AV-2219 | Return air enthalpy (external Enthalpy block) | kJ/kg | field / other area | g36_ahub_econ |
| `ahu.mat` | AV-2272 | Mixed air temperature | C | field / other area | g36_ahub_afdd, g36_ahub_freeze |
| `ahu.oa_flow` | AV-2301 | Outdoor airflow measurement (AFMS) | L/s | field / other area | g36_ahub_afdd, g36_ahub_minoa |
| `ahu.oa_dp` | AV-2302 | DP across minimum OA damper | Pa | field / other area | g36_ahub_minoa |
| `ahu.bldg_dp1` | AV-2389 | Building static pressure sensor 1 | Pa | field / other area | g36_ahub_bp |
| `ahu.bldg_dp2` | AV-2390 | Building static pressure sensor 2 | Pa | field / other area | g36_ahub_bp |
| `ahu.rf_flow` | AV-2391 | Return airflow | L/s | field / other area | g36_ahub_bp |
| `ahu.rf_dsp` | AV-2392 | Return-fan discharge static pressure | Pa | field / other area | g36_ahub_bp |
| `ahu.filter_dp` | AV-2627 | Filter differential pressure | Pa | field / other area | g36_ahub_alarm |
| `ahu.ccet` | AV-2757 | Cooling coil entering temperature (dedicated sensor) | C | field / other area | g36_ahub_afdd |
| `ahu.cclt` | AV-2758 | Cooling coil leaving temperature (dedicated sensor) | C | field / other area | g36_ahub_afdd |
| `ahu.hcet` | AV-2759 | Heating coil entering temperature (dedicated sensor) | C | field / other area | g36_ahub_afdd |
| `ahu.hclt` | AV-2760 | Heating coil leaving temperature (dedicated sensor) | C | field / other area | g36_ahub_afdd |
| `ahu.f_occ` | BV-400 | AHU mode flag Occupied (exclusive, 5.15.1 hierarchy) |  | ahu_a (g36_ahu_mode_fan) | g36_ahub_minoa |
| `ahu.f_un` | BV-405 | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) |  | ahu_a (g36_ahu_mode_fan) | g36_ahub_req |
| `ahu.sf_cmd` | BV-406 | Supply fan start/stop command |  | ahu_a (g36_ahu_mode_fan) | g36_ahub_alarm |
| `ahu.sf_run` | BV-407 | Supply fan proven ON |  | ahu_a (g36_ahu_mode_fan) | g36_ahub_afdd, g36_ahub_alarm, g36_ahub_bp, g36_ahub_econ, g36_ahub_freeze, g36_ahub_map, g36_ahub_minoa, g36_ahub_req |
| `ahu.sf_status` | BV-410 | Supply fan status (DI, VFD status) |  | ahu_a (field DI) | g36_ahub_alarm |
| `ahu.rh_reset` | BV-411 | Request-hours global reset command (5.1.14.2.a.5.ii) |  | ahu_a (operator) | g36_ahub_req |
| `ahu.fz_stat` | BV-2111 | Freeze-stat tripped (1 = tripped; physical-reset type) |  | field / other area | g36_ahub_freeze |
| `ahu.fz_reset` | BV-2112 | Freeze protection software reset (operator workstation) |  | operator (graphic / schedule) | g36_ahub_freeze |
| `ahu.cx_hw_open` | BV-2202 | Commissioning: force HW valve full open |  | operator (graphic / schedule) | g36_ahub_map |
| `ahu.cx_hw_closed` | BV-2203 | Commissioning: force HW valve full closed |  | operator (graphic / schedule) | g36_ahub_map |
| `ahu.cx_chw_open` | BV-2204 | Commissioning: force CHW valve full open |  | operator (graphic / schedule) | g36_ahub_map |
| `ahu.cx_chw_closed` | BV-2205 | Commissioning: force CHW valve full closed |  | operator (graphic / schedule) | g36_ahub_map |
| `ahu.rf_status` | BV-2217 | Return fan status (proven ON) |  | field / other area | g36_ahub_alarm, g36_ahub_bp |
| `ahu.rlf_status1` | BV-2218 | Relief fan 1 status |  | field / other area | g36_ahub_alarm, g36_ahub_bp |
| `ahu.rlf_status2` | BV-2219 | Relief fan 2 status |  | field / other area | g36_ahub_alarm, g36_ahub_bp |
| `ahu.rlf_rt_reset` | BV-2222 | Relief fan Staging Runtime reset (operator) |  | operator (graphic / schedule) | g36_ahub_bp |
| `ahu.alm_ack` | BV-2340 | Operator alarm acknowledge |  | operator (graphic / schedule) | g36_ahub_afdd, g36_ahub_alarm |
| `ahu.maint` | BV-2341 | AHU in maintenance mode |  | operator (graphic / schedule) | g36_ahub_afdd, g36_ahub_alarm |
| `ahu.maint_daily` | BV-2342 | Daily maintenance-mode reminder trigger (Schedule block pulse) |  | operator (graphic / schedule) | g36_ahub_alarm |
| `chw.system_ok` | BV-2343 | CHW plant system SystemOK |  | plant area (chw) | g36_ahub_afdd, g36_ahub_alarm |
| `hw.system_ok` | BV-2344 | HW plant system SystemOK |  | plant area (hw) | g36_ahub_afdd, g36_ahub_alarm |
| `ahu.fdd_test` | BV-2553 | AFDD test mode command (operator) |  | operator (graphic / schedule) | g36_ahub_afdd |

## 5. Parameters shared between ahu_b programs (and ahu_a)

| Key | Point | Name | Unit | Owner / producer | Consumed by |
|---|---|---|---|---|---|
| `ahu.oa_ctl` | AV-2000 | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) |  | engineer / operator parameter | g36_ahub_afdd, g36_ahub_map, g36_ahub_minoa, g36_ahub_vent |
| `ahu.desvot` | AV-2002 | DesVot design total OA rate (Default Value - 800 L/s) | L/s | engineer / operator parameter | g36_ahub_vent |
| `ahu.econ_basis` | AV-2220 | Economizer code basis (1 = ASHRAE 90.1-2019, 2 = Title 24-2019) (Default Value - 1) |  | engineer / operator parameter | g36_ahub_econ |
| `ahu.econ_dev` | AV-2222 | High-limit device (1 fixed DB, 2 diff DB, 3 fixed+diff DB, 4 fixed enth+DB, 5 diff enth+DB) (Default Value - 1) |  | engineer / operator parameter | g36_ahub_econ |
| `ahu.bp_method` | AV-2300 | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) |  | engineer / operator parameter | g36_ahub_afdd, g36_ahub_alarm, g36_ahub_bp, g36_ahub_map, g36_ahub_minoa |
| `ahu.has_htg` | BV-418 | AHU has a heating coil (1 yes) |  | ahu_a (g36_ahu_sat_reset) | g36_ahub_afdd, g36_ahub_freeze, g36_ahub_map, g36_ahub_req |
| `ahu.vent_t24` | BV-2000 | Ventilation basis (0 = ASHRAE 62.1, 1 = California Title 24) (Default Value - 0) |  | engineer / operator parameter | g36_ahub_bp, g36_ahub_vent |
| `ahu.has_clg` | BV-2201 | AHU has a chilled-water cooling coil (1 yes) (Default Value - 1) |  | engineer / operator parameter | g36_ahub_map |
| `ahu.has_mat` | BV-2550 | MAT sensor installed (1 yes) (Default Value - 1) |  | engineer / operator parameter | g36_ahub_afdd |

## 6. What other areas must do with ahu_b outputs

- **ahu_a**: wire `ahu.sf_lockout` (BV 408) into the supply fan command (already in ahu_a's program: command = request AND NOT lockout); read `ahu.system_ok` (BV 409) for the request-hours accumulators; bind the supply fan VFD AO to `ahu.sf_speed_lim` (not `ahu.sf_speed`) when `bp_method` = 4 (5.16.11.4 maximum speed); consume nothing else.
- **ahu_a produces** (read by ahu_b): `ahu.f_occ`, `ahu.mode`, `ahu.sf_cmd`, `ahu.sf_run`, `ahu.sf_status`, `ahu.sf_speed`, `ahu.min_fan_spd`, `ahu.vps`, `ahu.dsp`, `ahu.dsp_sp`, `ahu.sat`, `ahu.sat_sp`, `ahu.sat_loop`, `ahu.sat_x1`, `ahu.sat_x2`, `ahu.htg_coil_loop`, `ahu.clg_coil_loop`, `ahu.has_htg`, `ahu.rh_reset`, `ahu.f_un`, `zone.mode1..4`, `site.oat`.
- **Zone programs**: per zone slot i (1..8) provide to g36_ahub_vent: occupied flag, Vbz-A, Vbz-A*, Vbz-P*, Voz, Vpz, Zone-Abs-OA-min, Zone-Des-OA-min, Varea-min, CO2 loop signal; and honour `ahu.system_ok` = FALSE as 'suppress all load alarms' (5.1.19.5.c). Zone slots are local mirror points to be re-pointed (CONVENTIONS section 3).
- **HW plant**: sum `ahu.r_hw` (HW reset requests incl. freeze) into its T&R request count and `ahu.r_hw_plant` into the plant enable request count; publish `hw.system_ok`. **CHW plant**: `ahu.r_chw`, `ahu.r_chw_plant`, `ahu.frz_chw` (energize CHW pump system, 5.16.12.3); publish `chw.system_ok`.
- **Field I/O**: AHU-intake OAT (`site.oat`), RAT, MAT (averaging), OA enthalpy and RA enthalpy (external Enthalpy block), OA AFMS or damper DP, return airflow (AFMS or from fan speed), return-fan discharge static pressure, one or two building pressure sensors, relief fan status, freeze-stat, filter DP; outputs to dampers, valves, fans per section 3.

## 6b. Physical outputs to bind (AO / BO)

| Point | Bind to |
|---|---|
| `ahu.eco_damper` | economizer / OA damper actuator (AO) |
| `ahu.minoa_damper` | minimum OA damper actuator (BO, 100 % = open) |
| `ahu.ret_damper` | return air damper actuator (AO) |
| `ahu.exh_damper` | relief / exhaust damper actuator (AO) |
| `ahu.hw_valve` | heating coil valve (AO) |
| `ahu.chw_valve` | cooling coil valve (AO) |
| `ahu.rf_cmd / ahu.rf_speed` | return fan start (BO) / VFD speed (AO) |
| `ahu.rlf_cmd1,2 / ahu.rlf_speed / ahu.rlf_damper1,2` | relief fan starts (BO) / common VFD speed (AO) / discharge dampers (BO) |
| `ahu.sf_speed_lim` | supply fan VFD speed (AO) instead of ahu.sf_speed |
| `ahu.frz_chw` | CHW plant: energize pump system (5.16.12.3) |
| `alarm.ahu_*` | alarm objects (BV) with the Level in the name; *_log = unsuppressed (5.1.19) |

## 7. Point bands

AV/BV 2000 upward (inside the P864 DDC range AV 1-5000; the band is chosen to stay clear of ahu_a: 400-487 interface, 500-999 locals). Total used: AV 2000-3199, BV 2000-2861. In the demo Local Device the Add dialog clamps AV instances at 1999 (CONVENTIONS section 1): create these objects on a dedicated device or re-base with `prog_ahu_b.build(av_base, bv_base)`.
