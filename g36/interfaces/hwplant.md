# Interface: hot water plant (area `hwplant`)

Standard: ASHRAE Guideline 36-2021 Section 5.21 (printed p.233-259), 4.11 (p.38-39), 3.1.8 / 3.2.4. Generator `tools/prog_hwplant.py`; offline instance numbers come from `build_all(av_base=700, bv_base=700)` and are consistent only inside this area: **re-base the band when merging with the other areas** (names are the contract, instance numbers are not).

## 1. Programs, scan order and size

Programs execute in ascending sequence number; producers precede consumers. Reads of a point written later in the scan see the previous scan's value (intended: feedback between staging, boilers, pumps and bypass).

| Order | Program | Seq base | Logic blocks | Points IN / PAR / OUT / scratch | Purpose |
|---|---|---|---|---|---|
| 1 | `g36hw_requests` | 5010 | 19 | 32 / 16 / 3 / 16 | Request summation (AHU and zone hot-water requests -> plant inputs) |
| 2 | `g36hw_enable` | 10010 | 43 | 5 / 25 / 4 / 39 | Plant enable / disable and HWST reset (5.21.2, 5.21.4) |
| 3 | `g36hw_staging` | 20010 | 378 | 30 / 27 / 21 / 357 | Boiler staging: Qrequired, stage tables, availability, stage up/down (5.21.3) |
| 4 | `g36hw_boilers` | 25010 | 279 | 33 / 18 / 18 / 261 | Boiler lead/lag, enable sequencing, isolation valves / dedicated pumps, minimum flow setpoint (5.21.3) |
| 5 | `g36hw_pumps` | 30010 | 252 | 33 / 22 / 15 / 237 | Primary hot water pumps and the HW DP loop (5.21.6) |
| 6 | `g36hw_dpremote` | 32010 | 7 | 4 / 4 / 3 / 4 | Remote DP loops that reset the local DP setpoint (5.21.6.7-.9, 5.21.7.7-.9) |
| 7 | `g36hw_secpumps` | 35010 | 222 | 20 / 12 / 12 / 210 | Secondary hot water pumps (5.21.7) |
| 8 | `g36hw_bypass` | 40010 | 24 | 6 / 10 / 4 / 20 | Condensation control and minimum flow bypass valve (5.21.5, 5.21.8) |
| 9 | `g36hw_alarms` | 50010 | 332 | 75 / 30 / 78 / 254 | Alarms, equipment fault / hand detection, SystemOK (5.21.10, 5.1.15.5, 5.1.19) |
| 10 | `g36hw_monitor` | 60010 | 237 | 30 / 8 / 46 / 191 | Performance monitoring (5.21.9) |
| 11 | `g36hw_afdd` | 70010 | 340 | 34 / 38 / 14 / 326 | Automatic fault detection and diagnostics (5.21.11) |

Block counts above 400 may exceed the practical program size of a P442; the plant belongs on a P864 (Proton). Each secondary loop needs its own copy of `g36hw_secpumps` (5.21.7 'create a unique copy ... for each').

## 2. What this area NEEDS from other areas (IN)

| Key | Point | Name | Units | Default | Expected producer |
|---|---|---|---|---|---|
| `site.oat` | AV-753 | Outdoor air temperature | C | 10 | field AI (4.6 outdoor air temperature); shared with the AHU area |
| `hw.sched` | BV-721 | Boiler plant enable schedule active (BV) |  | 1 | Optergy schedule object (default 24/7 = 1) |
| `hw.rq_reset1` | AV-700 | Hot-Water Reset Requests of load 1..16 (rq_reset1..16) | # | 0 | VAV area `vr.r_hw` (per reheat box, after Importance-Multiplier) and AHU area `ahu.r_hw` (5.16.16.3 / 5.17.6.1, includes freeze requests) |
| `hw.rq_plant1` | AV-701 | Heating HW Plant Requests of load 1..16 (rq_plant1..16) | # | 0 | VAV area `vr.r_hwp` (5.6.8.4) and AHU area `ahu.r_hw_plant` (5.16.16.4) |

**Request inputs (VAV / AHU areas).** The plant counts requests, not areas. Each of up to 16 loads (reheat boxes served directly by the plant and air handlers with hot-water coils) is wired to one slot pair `hw.rq_resetN` (3/2/1/0 requests, 5.6.8.3 / 5.16.16.3) and `hw.rq_plantN` (1/0, 5.6.8.4 / 5.16.16.4). The values must already include the sender's Importance-Multiplier (5.1.14.2.c). `g36hw_requests` adds them to `hw.R_reset` (HWST Trim & Respond, R) and `hw.R_plant` (plant enable, 5.21.2.2.a); `hw.R_plant_sec` sums the slots whose parameter `hw.rq_secN` = 1 and enables the lead secondary pump (5.21.7.2). Instead of `g36hw_requests` any area may write `hw.R_reset`, `hw.R_plant` and `hw.R_plant_sec` directly. For critical valves of unknown position set `hw.man_req` = 1 (5.21.2 note).

## 3. What this area PROVIDES to other areas (OUT)

| Key | Point | Name | Units | Consumer |
|---|---|---|---|---|
| `hw.plant_on` | BV-1719 | Heating hot-water plant proven ON |  | VAV area `hw.plant_on` input (alarm suppression) |
| `hw.system_ok` | BV-1729 | Heating hot-water SystemOK (5.1.19) |  | zones (`hw.system_ok`), VAV, AHU areas |
| `hw.en` | BV-724 | Boiler plant enabled |  | informational; AHU area may use it as 'heating water available' |
| `hw.st_sp` | AV-774 | Plant hot water supply temperature setpoint | C | informational (graphics, AHU HW coil alarms) |

`hw.system_ok` is TRUE while the plant is proven on, HWST (and the DP of the DP-controlled loop) have been within the band of setpoint for 5 minutes, at least `hw.sok_min_boilers` boilers are healthy and no control sensor has failed (5.1.19.3-.4). The band (default 5 F, 2 psi) and the boiler threshold are designer values with placeholder defaults.

## 4. Shared points by group

### Field inputs (AI / BI) and operator inputs

| Key | Point | Name | Units | Default | Producer | Consumers |
|---|---|---|---|---|---|---|
| `hw.rq_reset1` | AV-700 | Hot-Water Reset Requests from load 1 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant1` | AV-701 | Heating HW Plant Requests from load 1 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset2` | AV-702 | Hot-Water Reset Requests from load 2 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant2` | AV-703 | Heating HW Plant Requests from load 2 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset3` | AV-704 | Hot-Water Reset Requests from load 3 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant3` | AV-705 | Heating HW Plant Requests from load 3 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset4` | AV-706 | Hot-Water Reset Requests from load 4 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant4` | AV-707 | Heating HW Plant Requests from load 4 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset5` | AV-708 | Hot-Water Reset Requests from load 5 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant5` | AV-709 | Heating HW Plant Requests from load 5 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset6` | AV-710 | Hot-Water Reset Requests from load 6 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant6` | AV-711 | Heating HW Plant Requests from load 6 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset7` | AV-712 | Hot-Water Reset Requests from load 7 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant7` | AV-713 | Heating HW Plant Requests from load 7 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset8` | AV-714 | Hot-Water Reset Requests from load 8 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant8` | AV-715 | Heating HW Plant Requests from load 8 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset9` | AV-716 | Hot-Water Reset Requests from load 9 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant9` | AV-717 | Heating HW Plant Requests from load 9 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset10` | AV-718 | Hot-Water Reset Requests from load 10 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant10` | AV-719 | Heating HW Plant Requests from load 10 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset11` | AV-720 | Hot-Water Reset Requests from load 11 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant11` | AV-721 | Heating HW Plant Requests from load 11 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset12` | AV-722 | Hot-Water Reset Requests from load 12 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant12` | AV-723 | Heating HW Plant Requests from load 12 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset13` | AV-724 | Hot-Water Reset Requests from load 13 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant13` | AV-725 | Heating HW Plant Requests from load 13 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset14` | AV-726 | Hot-Water Reset Requests from load 14 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant14` | AV-727 | Heating HW Plant Requests from load 14 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset15` | AV-728 | Hot-Water Reset Requests from load 15 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant15` | AV-729 | Heating HW Plant Requests from load 15 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_reset16` | AV-730 | Hot-Water Reset Requests from load 16 (after Importance-Multiplier; AHU ahu.r_hw or box vr.r_hw) | # | 0 | field / other area | g36hw_requests |
| `hw.rq_plant16` | AV-731 | Heating HW Plant Requests from load 16 (AHU ahu.r_hw_plant or box vr.r_hwp) | # | 0 | field / other area | g36hw_requests |
| `site.oat` | AV-753 | Outdoor air temperature | C | 10 | field / other area | g36hw_enable |
| `hw.hwst` | AV-811 | Common HW supply temperature (HWST), hardwired to plant controller | C | 80 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_boilers, g36hw_monitor, g36hw_staging |
| `hw.hwrt` | AV-812 | Primary HW return temperature / boiler entering (HWRT) | C | 60 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.shwrt` | AV-813 | Secondary HW return temperature (SHWRT) | C | 60 | field / other area | g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.flow_p` | AV-814 | Primary circuit HW flow FLOWp | L/s | 0 | field / other area | g36hw_afdd, g36hw_bypass, g36hw_monitor, g36hw_pumps, g36hw_staging |
| `hw.flow_s` | AV-815 | Secondary circuit HW flow FLOWs | L/s | 0 | field / other area | g36hw_afdd, g36hw_monitor, g36hw_pumps, g36hw_secpumps, g36hw_staging |
| `hw.t_nc_up` | AV-1021 | HW supply temperature upstream of the non-condensing loop return connection (hybrid) | C | 80 | field / other area | g36hw_boilers |
| `hw.bt1` | AV-1022 | Boiler 1 supply temperature | C | 80 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_boilers, g36hw_monitor |
| `hw.bt2` | AV-1023 | Boiler 2 supply temperature | C | 80 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_boilers, g36hw_monitor |
| `hw.bt3` | AV-1024 | Boiler 3 supply temperature | C | 80 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_boilers, g36hw_monitor |
| `hw.bt4` | AV-1025 | Boiler 4 supply temperature | C | 80 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_boilers, g36hw_monitor |
| `hw.dec_flow` | AV-1139 | Decoupler flow (+ = supply to return) | L/s | 0 | field / other area | g36hw_pumps |
| `hw.t_sec_dec` | AV-1140 | Secondary loop temperature immediately downstream of decoupler | C | 80 | field / other area | g36hw_alarms, g36hw_pumps |
| `hw.dp_local` | AV-1218 | Local plant differential pressure (cascade mode) | kPa | 0 | field / other area | g36hw_pumps |
| `hw.dp1` | AV-1219 | HW differential pressure sensor 1 | kPa | 0 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_pumps |
| `hw.dp2` | AV-1224 | HW differential pressure sensor 2 | kPa | 0 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_pumps |
| `hw.dp3` | AV-1229 | HW differential pressure sensor 3 | kPa | 0 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_pumps |
| `hw.dp_r1` | AV-1283 | Remote HW differential pressure sensor 1 | kPa | 0 | field / other area | g36hw_dpremote |
| `hw.dp_r2` | AV-1285 | Remote HW differential pressure sensor 2 | kPa | 0 | field / other area | g36hw_dpremote |
| `hw.dp_r3` | AV-1287 | Remote HW differential pressure sensor 3 | kPa | 0 | field / other area | g36hw_dpremote |
| `hw.t_ent` | AV-1396 | Boiler entering water temperature (condensation control) | C | 60 | field / other area | g36hw_alarms, g36hw_bypass |
| `hw.bret1` | AV-1415 | Boiler 1 entering (return) temperature | C | 60 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_monitor |
| `hw.bret2` | AV-1419 | Boiler 2 entering (return) temperature | C | 60 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_monitor |
| `hw.bret3` | AV-1423 | Boiler 3 entering (return) temperature | C | 60 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_monitor |
| `hw.bret4` | AV-1427 | Boiler 4 entering (return) temperature | C | 60 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_monitor |
| `hw.byp_fb` | AV-1431 | Min-flow bypass valve position feedback | % | 0 | field / other area | g36hw_alarms |
| `hw.shwst` | AV-1448 | Secondary HW supply temperature leaving plant (SHWST) | C | 80 | field / other area | g36hw_monitor |
| `hw.gas_rate` | AV-1449 | Natural gas flow (from pulse meter), m3/h | m3/h | 0 | field / other area | g36hw_monitor |
| `hw.bflow1` | AV-1502 | Boiler 1 flow meter | L/s | 0 | field / other area | g36hw_monitor |
| `hw.bflow2` | AV-1503 | Boiler 2 flow meter | L/s | 0 | field / other area | g36hw_monitor |
| `hw.bflow3` | AV-1504 | Boiler 3 flow meter | L/s | 0 | field / other area | g36hw_monitor |
| `hw.bflow4` | AV-1505 | Boiler 4 flow meter | L/s | 0 | field / other area | g36hw_monitor |
| `hw.gauge` | AV-1674 | HW system gauge pressure | kPa | 0 | field / other area | g36hw_afdd |
| `hw.b_alm1` | BV-751 | Boiler 1 in alarm (safety shutdown / network alarm) |  | 0 | field / other area | g36hw_alarms, g36hw_staging |
| `hw.b_alm2` | BV-756 | Boiler 2 in alarm (safety shutdown / network alarm) |  | 0 | field / other area | g36hw_alarms, g36hw_staging |
| `hw.b_alm3` | BV-761 | Boiler 3 in alarm (safety shutdown / network alarm) |  | 0 | field / other area | g36hw_alarms, g36hw_staging |
| `hw.b_alm4` | BV-766 | Boiler 4 in alarm (safety shutdown / network alarm) |  | 0 | field / other area | g36hw_alarms, g36hw_staging |
| `hw.mnt_ack` | BV-955 | Maintenance alarm acknowledge (operator) |  | 0 | field / other area | g36hw_boilers, g36hw_pumps, g36hw_secpumps |
| `hw.bp_st1` | BV-956 | Boiler 1 dedicated primary pump status |  | 0 | field / other area | g36hw_alarms, g36hw_boilers, g36hw_pumps |
| `hw.bp_st2` | BV-958 | Boiler 2 dedicated primary pump status |  | 0 | field / other area | g36hw_alarms, g36hw_boilers, g36hw_pumps |
| `hw.bp_st3` | BV-960 | Boiler 3 dedicated primary pump status |  | 0 | field / other area | g36hw_alarms, g36hw_boilers, g36hw_pumps |
| `hw.bp_st4` | BV-962 | Boiler 4 dedicated primary pump status |  | 0 | field / other area | g36hw_alarms, g36hw_boilers, g36hw_pumps |
| `hw.pp_st1` | BV-1139 | Primary pump 1 status |  | 0 | field / other area | g36hw_alarms, g36hw_pumps |
| `hw.pp_st2` | BV-1144 | Primary pump 2 status |  | 0 | field / other area | g36hw_alarms, g36hw_pumps |
| `hw.pp_st3` | BV-1149 | Primary pump 3 status |  | 0 | field / other area | g36hw_alarms, g36hw_pumps |
| `hw.pp_st4` | BV-1154 | Primary pump 4 status |  | 0 | field / other area | g36hw_alarms, g36hw_pumps |
| `hw.sp_st1` | BV-1298 | Secondary pump 1 status |  | 0 | field / other area | g36hw_alarms, g36hw_secpumps |
| `hw.sp_st2` | BV-1303 | Secondary pump 2 status |  | 0 | field / other area | g36hw_alarms, g36hw_secpumps |
| `hw.sp_st3` | BV-1308 | Secondary pump 3 status |  | 0 | field / other area | g36hw_alarms, g36hw_secpumps |
| `hw.sp_st4` | BV-1313 | Secondary pump 4 status |  | 0 | field / other area | g36hw_alarms, g36hw_secpumps |
| `hw.flt_reset` | BV-1409 | Operator reset of latched equipment faults / hand flags |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_open1` | BV-1506 | Boiler 1 isolation valve open end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_clsd1` | BV-1507 | Boiler 1 isolation valve closed end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_open2` | BV-1538 | Boiler 2 isolation valve open end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_clsd2` | BV-1539 | Boiler 2 isolation valve closed end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_open3` | BV-1570 | Boiler 3 isolation valve open end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_clsd3` | BV-1571 | Boiler 3 isolation valve closed end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_open4` | BV-1602 | Boiler 4 isolation valve open end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.bv_clsd4` | BV-1603 | Boiler 4 isolation valve closed end switch |  | 0 | field / other area | g36hw_alarms |
| `hw.ma_lo_dp1` | BV-1681 | HW DP sensor 1 feedback < 2 mA (from AI diagnostic) |  | 0 | field / other area | g36hw_alarms |
| `hw.ma_lo_dp2` | BV-1685 | HW DP sensor 2 feedback < 2 mA (from AI diagnostic) |  | 0 | field / other area | g36hw_alarms |
| `hw.ma_lo_dp3` | BV-1689 | HW DP sensor 3 feedback < 2 mA (from AI diagnostic) |  | 0 | field / other area | g36hw_alarms |
| `hw.ma_lo_dp_local` | BV-1693 | Local HW DP sensor feedback < 2 mA (from AI diagnostic) |  | 0 | field / other area | g36hw_alarms |
| `hw.ma_lo_flow_p` | BV-1697 | Primary flow meter feedback < 2 mA (from AI diagnostic) |  | 0 | field / other area | g36hw_alarms |
| `hw.ma_lo_flow_s` | BV-1701 | Secondary flow meter feedback < 2 mA (from AI diagnostic) |  | 0 | field / other area | g36hw_alarms |
| `hw.ma_lo_dec_flow` | BV-1705 | Decoupler flow meter feedback < 2 mA (from AI diagnostic) |  | 0 | field / other area | g36hw_alarms |
| `hw.stat_year_roll` | BV-1730 | Year rollover trigger (copy year-to-date to previous year) |  | 0 | field / other area | g36hw_monitor |
| `hw.stat_reset` | BV-1731 | Operator reset of all statistics |  | 0 | field / other area | g36hw_monitor |
| `hw.afdd_maint` | BV-1764 | All associated equipment in maintenance mode (suspends evaluation) |  | 0 | field / other area | g36hw_afdd |
| `hw.afdd_test` | BV-1765 | AFDD test mode request |  | 0 | field / other area | g36hw_afdd |

### Field outputs (AO / BO)

| Key | Point | Name | Units | Default | Producer | Consumers |
|---|---|---|---|---|---|---|
| `hw.sp_cond` | AV-788 | Condensing boiler HWST setpoint | C | 0 | g36hw_enable | g36hw_alarms |
| `hw.sp_nc` | AV-789 | Non-condensing boiler HWST setpoint | C | 0 | g36hw_enable | g36hw_alarms |
| `hw.byp_cmd` | AV-816 | Min-flow bypass valve command | % | 0 | g36hw_bypass | g36hw_afdd, g36hw_alarms, g36hw_staging |
| `hw.pri_spd` | AV-1142 | Primary HW pump speed command (same signal to all pumps) | % | 0 | g36hw_pumps | g36hw_afdd |
| `hw.sec_spd` | AV-1294 | Secondary HW pump speed command (same signal to all pumps) | % | 0 | g36hw_secpumps | g36hw_afdd |
| `hw.b_vlv1` | BV-754 | Boiler 1 isolation valve / dedicated pump command |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.b_en1` | BV-755 | Boiler 1 enable |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.b_vlv2` | BV-759 | Boiler 2 isolation valve / dedicated pump command |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.b_en2` | BV-760 | Boiler 2 enable |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.b_vlv3` | BV-764 | Boiler 3 isolation valve / dedicated pump command |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.b_en3` | BV-765 | Boiler 3 enable |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.b_vlv4` | BV-769 | Boiler 4 isolation valve / dedicated pump command |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.b_en4` | BV-770 | Boiler 4 enable |  | 0 | g36hw_boilers | g36hw_afdd, g36hw_alarms, g36hw_monitor, g36hw_staging |
| `hw.pp_cmd1` | BV-1138 | Primary pump 1 command |  | 0 | g36hw_pumps | g36hw_alarms |
| `hw.pp_cmd2` | BV-1143 | Primary pump 2 command |  | 0 | g36hw_pumps | g36hw_alarms |
| `hw.pp_cmd3` | BV-1148 | Primary pump 3 command |  | 0 | g36hw_pumps | g36hw_alarms |
| `hw.pp_cmd4` | BV-1153 | Primary pump 4 command |  | 0 | g36hw_pumps | g36hw_alarms |
| `hw.sp_cmd1` | BV-1297 | Secondary pump 1 command |  | 0 | g36hw_secpumps | g36hw_alarms |
| `hw.sp_cmd2` | BV-1302 | Secondary pump 2 command |  | 0 | g36hw_secpumps | g36hw_alarms |
| `hw.sp_cmd3` | BV-1307 | Secondary pump 3 command |  | 0 | g36hw_secpumps | g36hw_alarms |
| `hw.sp_cmd4` | BV-1312 | Secondary pump 4 command |  | 0 | g36hw_secpumps | g36hw_alarms |

### Alarm and status outputs

| Key | Point | Name | Units | Default | Producer | Consumers |
|---|---|---|---|---|---|---|
| `hw.bp_flt1` | BV-752 | Boiler 1 dedicated primary pump faulted |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.bv_flt1` | BV-753 | Boiler 1 isolation valve faulted / boiler low-temperature fault |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.bp_flt2` | BV-757 | Boiler 2 dedicated primary pump faulted |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.bv_flt2` | BV-758 | Boiler 2 isolation valve faulted / boiler low-temperature fault |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.bp_flt3` | BV-762 | Boiler 3 dedicated primary pump faulted |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.bv_flt3` | BV-763 | Boiler 3 isolation valve faulted / boiler low-temperature fault |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.bp_flt4` | BV-767 | Boiler 4 dedicated primary pump faulted |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.bv_flt4` | BV-768 | Boiler 4 isolation valve faulted / boiler low-temperature fault |  | 0 | g36hw_alarms | g36hw_staging |
| `hw.b_flt1` | BV-930 | Boiler 1 faulted |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_flt2` | BV-934 | Boiler 2 faulted |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_flt3` | BV-938 | Boiler 3 faulted |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_flt4` | BV-942 | Boiler 4 faulted |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_mal1` | BV-957 | Boiler 1 maintenance interval alarm (Level 4) |  | 0 | g36hw_boilers |  |
| `hw.b_mal2` | BV-959 | Boiler 2 maintenance interval alarm (Level 4) |  | 0 | g36hw_boilers |  |
| `hw.b_mal3` | BV-961 | Boiler 3 maintenance interval alarm (Level 4) |  | 0 | g36hw_boilers |  |
| `hw.b_mal4` | BV-963 | Boiler 4 maintenance interval alarm (Level 4) |  | 0 | g36hw_boilers |  |
| `hw.pp_flt1` | BV-1140 | Primary pump 1 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_hand1` | BV-1141 | Primary pump 1 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_mal1` | BV-1142 | Primary pump 1 maintenance interval alarm (Level 4) |  | 0 | g36hw_pumps |  |
| `hw.pp_flt2` | BV-1145 | Primary pump 2 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_hand2` | BV-1146 | Primary pump 2 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_mal2` | BV-1147 | Primary pump 2 maintenance interval alarm (Level 4) |  | 0 | g36hw_pumps |  |
| `hw.pp_flt3` | BV-1150 | Primary pump 3 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_hand3` | BV-1151 | Primary pump 3 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_mal3` | BV-1152 | Primary pump 3 maintenance interval alarm (Level 4) |  | 0 | g36hw_pumps |  |
| `hw.pp_flt4` | BV-1155 | Primary pump 4 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_hand4` | BV-1156 | Primary pump 4 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_pumps |
| `hw.pp_mal4` | BV-1157 | Primary pump 4 maintenance interval alarm (Level 4) |  | 0 | g36hw_pumps |  |
| `hw.sp_flt1` | BV-1299 | Secondary pump 1 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_hand1` | BV-1300 | Secondary pump 1 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_mal1` | BV-1301 | Secondary pump 1 maintenance interval alarm (Level 4) |  | 0 | g36hw_secpumps |  |
| `hw.sp_flt2` | BV-1304 | Secondary pump 2 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_hand2` | BV-1305 | Secondary pump 2 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_mal2` | BV-1306 | Secondary pump 2 maintenance interval alarm (Level 4) |  | 0 | g36hw_secpumps |  |
| `hw.sp_flt3` | BV-1309 | Secondary pump 3 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_hand3` | BV-1310 | Secondary pump 3 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_mal3` | BV-1311 | Secondary pump 3 maintenance interval alarm (Level 4) |  | 0 | g36hw_secpumps |  |
| `hw.sp_flt4` | BV-1314 | Secondary pump 4 faulted (latched; 5.1.15.5.b.1.i) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_hand4` | BV-1315 | Secondary pump 4 on in hand (5.1.15.5.c) |  | 0 | g36hw_alarms | g36hw_secpumps |
| `hw.sp_mal4` | BV-1316 | Secondary pump 4 maintenance interval alarm (Level 4) |  | 0 | g36hw_secpumps |  |
| `hw.pp_a2_1` | BV-1412 | Primary 1 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.pp_a4_1` | BV-1415 | Primary 1 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.pp_a2_2` | BV-1424 | Primary 2 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.pp_a4_2` | BV-1427 | Primary 2 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.pp_a2_3` | BV-1436 | Primary 3 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.pp_a4_3` | BV-1439 | Primary 3 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.pp_a2_4` | BV-1448 | Primary 4 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.pp_a4_4` | BV-1451 | Primary 4 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.sp_a2_1` | BV-1460 | Secondary 1 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.sp_a4_1` | BV-1463 | Secondary 1 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.sp_a2_2` | BV-1472 | Secondary 2 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.sp_a4_2` | BV-1475 | Secondary 2 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.sp_a2_3` | BV-1484 | Secondary 3 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.sp_a4_3` | BV-1487 | Secondary 3 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.sp_a2_4` | BV-1496 | Secondary 4 pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.sp_a4_4` | BV-1499 | Secondary 4 pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.bp_a2_1` | BV-1515 | Boiler 1 dedicated pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bp_a4_1` | BV-1519 | Boiler 1 dedicated pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a2_1` | BV-1520 | Boiler 1 alarm (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a2_1` | BV-1524 | Boiler 1 isolation valve alarm: commanded open, not open (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a4_1` | BV-1528 | Boiler 1 isolation valve alarm: commanded closed, not closed (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a3_1` | BV-1534 | Boiler 1 low leaving HW temperature (Level 3) |  | 0 | g36hw_alarms |  |
| `hw.bp_a2_2` | BV-1547 | Boiler 2 dedicated pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bp_a4_2` | BV-1551 | Boiler 2 dedicated pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a2_2` | BV-1552 | Boiler 2 alarm (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a2_2` | BV-1556 | Boiler 2 isolation valve alarm: commanded open, not open (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a4_2` | BV-1560 | Boiler 2 isolation valve alarm: commanded closed, not closed (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a3_2` | BV-1566 | Boiler 2 low leaving HW temperature (Level 3) |  | 0 | g36hw_alarms |  |
| `hw.bp_a2_3` | BV-1579 | Boiler 3 dedicated pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bp_a4_3` | BV-1583 | Boiler 3 dedicated pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a2_3` | BV-1584 | Boiler 3 alarm (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a2_3` | BV-1588 | Boiler 3 isolation valve alarm: commanded open, not open (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a4_3` | BV-1592 | Boiler 3 isolation valve alarm: commanded closed, not closed (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a3_3` | BV-1598 | Boiler 3 low leaving HW temperature (Level 3) |  | 0 | g36hw_alarms |  |
| `hw.bp_a2_4` | BV-1611 | Boiler 4 dedicated pump alarm: commanded on, status off (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bp_a4_4` | BV-1615 | Boiler 4 dedicated pump alarm: commanded off, status on (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a2_4` | BV-1616 | Boiler 4 alarm (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a2_4` | BV-1620 | Boiler 4 isolation valve alarm: commanded open, not open (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.bv_a4_4` | BV-1624 | Boiler 4 isolation valve alarm: commanded closed, not closed (Level 4) |  | 0 | g36hw_alarms |  |
| `hw.b_a3_4` | BV-1630 | Boiler 4 low leaving HW temperature (Level 3) |  | 0 | g36hw_alarms |  |
| `hw.byp_a2` | BV-1635 | Bypass valve alarm: position feedback differs from command by > 10% for 90 s (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.sf_hwst` | BV-1638 | Common HWST sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_hwrt` | BV-1643 | Primary HWRT sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_shwrt` | BV-1648 | Secondary HWRT sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_t_ent` | BV-1653 | Boiler entering temp sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_t_sec_dec` | BV-1658 | Secondary temp downstream of decoupler sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_bt1` | BV-1663 | Boiler 1 supply temp sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_bt2` | BV-1668 | Boiler 2 supply temp sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_bt3` | BV-1673 | Boiler 3 supply temp sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sf_bt4` | BV-1678 | Boiler 4 supply temp sensor failure (reading < 0 F) |  | 0 | g36hw_alarms |  |
| `hw.sens_a2` | BV-1709 | Sensor failure, sensor used for control (Level 2) |  | 0 | g36hw_alarms |  |
| `hw.sens_a3` | BV-1710 | Sensor failure, monitoring-only sensor (Level 3) |  | 0 | g36hw_alarms |  |
| `hw.plant_on` | BV-1719 | Heating hot-water plant proven ON (enabled, a boiler enabled, a distribution pump proven) |  | 0 | g36hw_alarms |  |
| `hw.system_ok` | BV-1729 | Heating hot-water SystemOK (5.1.19) |  | 1 | g36hw_alarms |  |
| `hw.fc1` | BV-1813 | AFDD FC#1: differential pressure too high with the hot water pumps off (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc2` | BV-1817 | AFDD FC#2: primary hot water flow too high with the pumps off (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc3` | BV-1821 | AFDD FC#3: secondary hot water flow too high with the secondary pumps off (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc4` | BV-1833 | AFDD FC#4: differential pressure too low with pumps at full speed (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc5` | BV-1838 | AFDD FC#5: primary flow too low with the minimum flow bypass valve fully open (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc6` | BV-1841 | AFDD FC#6: hot water supply temperature too low (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc7` | BV-1844 | AFDD FC#7: hot water system gauge pressure too low (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc8` | BV-1849 | AFDD FC#8: hot water return temperature too high for condensing to occur (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc9` | BV-1852 | AFDD FC#9: hot water return temperature too low, condensing likely (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc10` | BV-1855 | AFDD FC#10: active boiler HWST deviates from the common HWST (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc11` | BV-1858 | AFDD FC#11: active boiler HWRT deviates from the common boiler entering temperature (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc12` | BV-1861 | AFDD FC#12: too many changes in operating state (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc13` | BV-1868 | AFDD FC#13: too many boiler starts (Level 3) |  | 0 | g36hw_afdd |  |
| `hw.fc14` | BV-1871 | AFDD FC#14: too many stage changes (Level 3) |  | 0 | g36hw_afdd |  |

### Configuration switches and project values (PAR)

| Key | Point | Name | Units | Default | Producer | Consumers |
|---|---|---|---|---|---|---|
| `hw.n_cond` | AV-751 | Number of condensing boilers (0-4; total with non-condensing <= 4) (Default Value - 2) |  | 2 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_boilers, g36hw_enable, g36hw_monitor, g36hw_staging |
| `hw.n_nc` | AV-752 | Number of non-condensing boilers (0-4) (Default Value - 0) |  | 0 | field / other area | g36hw_afdd, g36hw_boilers, g36hw_enable, g36hw_staging |
| `hw.ign` | AV-754 | I - ignored Heating HW Plant Requests (Default Value - 0 #) | # | 0 | field / other area | g36hw_enable |
| `hw.lot` | AV-755 | HW-LOT outdoor lockout temperature (project value; typical 75 F with zone reheat) (Default Value - 23.9 C) | C | 23.9 | field / other area | g36hw_enable |
| `hw.lot_hys` | AV-756 | Lockout disable hysteresis (1 F) (Default Value - 0.5556 K) | K | 0.5556 | field / other area | g36hw_enable |
| `hw.t_off_min` | AV-757 | Plant minimum disabled time before enable (15 min) (Default Value - 900 s) | s | 900 | field / other area | g36hw_enable |
| `hw.t_on_min` | AV-758 | Plant minimum enabled time before disable (15 min) (Default Value - 900 s) | s | 900 | field / other area | g36hw_enable |
| `hw.t_req_off` | AV-759 | Requests <= I delay before disable (3 min) (Default Value - 180 s) | s | 180 | field / other area | g36hw_enable |
| `hw.hwstmax` | AV-763 | HWSTmax highest HW supply temp setpoint (project value) (Default Value - 82.2 C) | C | 82.2 | field / other area | g36hw_enable |
| `hw.hwstmax_c` | AV-764 | HWSTmax-cond design HWST of condensing boilers (hybrid; project value) (Default Value - 82.2 C) | C | 82.2 | field / other area | g36hw_enable |
| `hw.spmin_c` | AV-765 | SPmin condensing/hybrid (90 F) (Default Value - 32.2222 C) | C | 32.2222 | field / other area | g36hw_enable |
| `hw.spmin_n` | AV-766 | SPmin non-condensing / hybrid with non-condensing running (155 F) (Default Value - 68.3333 C) | C | 68.3333 | field / other area | g36hw_enable |
| `hw.tr_td` | AV-767 | T&R Td (10 min) (Default Value - 600 s) | s | 600 | field / other area | g36hw_enable |
| `hw.tr_t` | AV-768 | T&R T (5 min) (Default Value - 300 s) | s | 300 | field / other area | g36hw_enable |
| `hw.tr_i` | AV-769 | T&R I ignored requests (2) (Default Value - 2 #) | # | 2 | field / other area | g36hw_enable |
| `hw.tr_trim` | AV-770 | T&R SPtrim (-2 F) (Default Value - -1.1111 K) | K | -1.1111 | field / other area | g36hw_enable |
| `hw.tr_res` | AV-771 | T&R SPres (+3 F) (Default Value - 1.6667 K) | K | 1.6667 | field / other area | g36hw_enable |
| `hw.tr_resmax` | AV-772 | T&R SPres-max (+7 F) (Default Value - 3.8889 K) | K | 3.8889 | field / other area | g36hw_enable |
| `hw.cond_off` | AV-773 | Condensing boiler SP offset below plant SP when non-condensing run (10 F) (Default Value - 5.5556 K) | K | 5.5556 | field / other area | g36hw_enable |
| `hw.qb_c` | AV-790 | QbX design output of each condensing boiler (project value) (Default Value - 1000 kW) | kW | 1000 | field / other area | g36hw_boilers, g36hw_staging |
| `hw.fm_c` | AV-791 | B-FiringMinX of condensing boilers, % of full firing rate (project value; 20% = 5:1) (Default Value - 20 %) | % | 20 | field / other area | g36hw_boilers, g36hw_staging |
| `hw.df_c` | AV-792 | HW-DesFlowX design flow per condensing boiler (project value) (Default Value - 12 L/s) | L/s | 12 | field / other area | g36hw_boilers, g36hw_monitor, g36hw_staging |
| `hw.mf_c` | AV-793 | HW-MinFlowX manufacturer minimum flow per condensing boiler (project value) (Default Value - 3 L/s) | L/s | 3 | field / other area | g36hw_boilers, g36hw_staging |
| `hw.qb_n` | AV-794 | QbX design output of each non-condensing boiler (project value) (Default Value - 1000 kW) | kW | 1000 | field / other area | g36hw_boilers, g36hw_staging |
| `hw.fm_n` | AV-795 | B-FiringMinX of non-condensing boilers, % (project value) (Default Value - 20 %) | % | 20 | field / other area | g36hw_boilers, g36hw_staging |
| `hw.df_n` | AV-796 | HW-DesFlowX design flow per non-condensing boiler (project value) (Default Value - 12 L/s) | L/s | 12 | field / other area | g36hw_boilers, g36hw_monitor, g36hw_staging |
| `hw.mf_n` | AV-797 | HW-MinFlowX manufacturer minimum flow per non-condensing boiler (project value) (Default Value - 3 L/s) | L/s | 3 | field / other area | g36hw_boilers, g36hw_staging |
| `hw.t_minrun` | AV-798 | Stage minimum runtime (10 min) (Default Value - 600 s) | s | 600 | field / other area | g36hw_staging |
| `hw.t_c_up` | AV-799 | Condensing efficiency stage-up delay (10 min) (Default Value - 600 s) | s | 600 | field / other area | g36hw_staging |
| `hw.t_c_dn` | AV-800 | Condensing stage-down delays (5 min) (Default Value - 300 s) | s | 300 | field / other area | g36hw_staging |
| `hw.t_n_up` | AV-801 | Non-condensing stage-up delay (10 min) (Default Value - 600 s) | s | 600 | field / other area | g36hw_staging |
| `hw.t_n_dn` | AV-802 | Non-condensing stage-down delay (10 min) (Default Value - 600 s) | s | 600 | field / other area | g36hw_staging |
| `hw.t_fs` | AV-803 | Failsafe delay (15 min) (Default Value - 900 s) | s | 900 | field / other area | g36hw_staging |
| `hw.pct_up_po` | AV-804 | Condensing primary-only stage-up threshold, x B-STAGEMIN (200%) (Default Value - 2.0 x) | x | 2.0 | field / other area | g36hw_staging |
| `hw.pct_up_vv` | AV-805 | Condensing var/var and hybrid stage-up threshold, x B-STAGEMIN (150%) (Default Value - 1.5 x) | x | 1.5 | field / other area | g36hw_staging |
| `hw.pct_dn_min` | AV-806 | Condensing stage-down threshold, x B-STAGEMIN of current stage (110%) (Default Value - 1.1 x) | x | 1.1 | field / other area | g36hw_staging |
| `hw.pct_dn_cap` | AV-807 | Stage-down threshold, x QbX of next lower stage (80%) (Default Value - 0.8 x) | x | 0.8 | field / other area | g36hw_staging |
| `hw.pct_up_nc` | AV-808 | Non-condensing stage-up threshold, x QbX of current stage (90%) (Default Value - 0.9 x) | x | 0.9 | field / other area | g36hw_staging |
| `hw.fs_dev` | AV-809 | Failsafe: HWST below setpoint by (10 F) (Default Value - 5.5556 K) | K | 5.5556 | field / other area | g36hw_staging |
| `hw.hwrt_diff` | AV-810 | Var/var stage-down: primary HWRT above secondary HWRT by (3 F) (Default Value - 1.6667 K) | K | 1.6667 | field / other area | g36hw_staging |
| `hw.q_period` | AV-825 | Qrequired sample period (sampled at least every 30 s; 12 samples = 5 min) (Default Value - 25 s) | s | 25 | field / other area | g36hw_staging |
| `hw.t_vlv_off` | AV-1016 | n (Default Value - 180 s) | s | 180 | field / other area | g36hw_boilers |
| `hw.t_lag_en` | AV-1017 | n (Default Value - 30 s) | s | 30 | field / other area | g36hw_boilers |
| `hw.t_hyb_wait` | AV-1018 | n (Default Value - 300 s) | s | 300 | field / other area | g36hw_boilers |
| `hw.t_hyb_temp` | AV-1019 | n (Default Value - 60.0 C) | C | 60.0 | field / other area | g36hw_boilers |
| `hw.mnt_boiler_h` | AV-1020 | n (Default Value - 2000 h) | h | 2000 | field / other area | g36hw_boilers |
| `hw.np_p` | AV-1130 | Number of installed primary HW pumps (headered; 1-4) (Default Value - 2 #) | # | 2 | field / other area | g36hw_pumps |
| `hw.n_phwp` | AV-1131 | N-PHWP primary pumps operating at design conditions (headered) (Default Value - 2 #) | # | 2 | field / other area | g36hw_pumps |
| `hw.phwf_design` | AV-1132 | PHWFdesign design primary loop flow (project value) (Default Value - 24 L/s) | L/s | 24 | field / other area | g36hw_pumps |
| `hw.pri_min_spd` | AV-1133 | Primary pump minimum speed (TAB 3.2.4.4; 6 Hz = 10% example) (Default Value - 10 %) | % | 10 | field / other area | g36hw_pumps |
| `hw.bmin_spd` | AV-1134 | B-MinPriPumpSpdStage (TAB 3.2.4.3, project value) (Default Value - 30 %) | % | 30 | field / other area | g36hw_bypass, g36hw_pumps |
| `hw.dec_mode` | AV-1135 | Variable primary pump speed method (1 decoupler flow meter, 2 FLOWp-FLOWs, 3 supply-temperature requests) (Default Value - 1) |  | 1 | field / other area | g36hw_pumps |
| `hw.dec_kp` | AV-1136 | Decoupler flow loop Kp (field tuned) (Default Value - 5.0 %/(L/s)) | %/(L/s) | 5.0 | field / other area | g36hw_pumps |
| `hw.dec_ki` | AV-1137 | Decoupler flow loop Ki (field tuned) (Default Value - 5.0 %/min per (L/s)) | %/min per (L/s) | 5.0 | field / other area | g36hw_pumps |
| `hw.mnt_pump_h` | AV-1138 | Pump maintenance interval (3000 h of Staging Runtime) (Default Value - 3000 h) | h | 3000 | field / other area | g36hw_pumps, g36hw_secpumps |
| `hw.dp_max` | AV-1214 | HW-DPmax maximum HW differential pressure setpoint (project value, TAB 3.2.4.1) (Default Value - 68.948 kPa) | kPa | 68.948 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_dpremote, g36hw_pumps |
| `hw.dp_kp` | AV-1215 | HW DP loop Kp (tuned in the field; no standard value) (Default Value - 2.0 %/kPa) | %/kPa | 2.0 | field / other area | g36hw_dpremote, g36hw_pumps |
| `hw.dp_ki` | AV-1216 | HW DP loop Ki (tuned in the field; no standard value) (Default Value - 4.0 %/min per kPa) | %/min per kPa | 4.0 | field / other area | g36hw_dpremote, g36hw_pumps |
| `hw.dp_loc_max` | AV-1281 | LocalHW-DPmax local plant DP maximum setpoint (project value, TAB 3.2.4.2) (Default Value - 103.421 kPa) | kPa | 103.421 | field / other area | g36hw_dpremote |
| `hw.np_s` | AV-1289 | Number of installed secondary HW pumps (1-4) (Default Value - 2 #) | # | 2 | field / other area | g36hw_secpumps |
| `hw.n_shwp` | AV-1290 | N-SHWP secondary pumps operating at design conditions (Default Value - 2 #) | # | 2 | field / other area | g36hw_secpumps |
| `hw.shwf_design` | AV-1291 | SHWFdesign design secondary loop flow (project value) (Default Value - 24 L/s) | L/s | 24 | field / other area | g36hw_secpumps |
| `hw.sec_min_spd` | AV-1292 | Secondary pump minimum speed (TAB 3.2.4.4; 6 Hz = 10% example) (Default Value - 10 %) | % | 10 | field / other area | g36hw_bypass, g36hw_secpumps |
| `hw.cond_t_hi` | AV-1392 | Condensation control: 0% output at boiler entering temperature (140 F) (Default Value - 60.0 C) | C | 60.0 | field / other area | g36hw_bypass |
| `hw.cond_t_lo` | AV-1393 | Condensation control: 100% output at boiler entering temperature (135 F) (Default Value - 57.2222 C) | C | 57.2222 | field / other area | g36hw_bypass |
| `hw.byp_kp` | AV-1394 | Min-flow bypass loop Kp (0 = integral-only so the biased start is exactly 100%; field tuned) (Default Value - 0.0 %/(L/s)) | %/(L/s) | 0.0 | field / other area | g36hw_bypass |
| `hw.byp_ki` | AV-1395 | Min-flow bypass loop Ki (field tuned) (Default Value - 10.0 %/min per (L/s)) | %/min per (L/s) | 10.0 | field / other area | g36hw_bypass |
| `hw.bflt_dt` | AV-1413 | Boiler low-temperature fault: boiler dT below (10 F) (Default Value - 5.5556 K) | K | 5.5556 | field / other area | g36hw_alarms |
| `hw.blow_dev` | AV-1414 | Boiler leaving temp low deviation (15 F) (Default Value - 8.3333 K) | K | 8.3333 | field / other area | g36hw_alarms |
| `hw.sok_band` | AV-1435 | SystemOK: HWST must be within this of the setpoint (designer value; default eHWT 5 F) (Default Value - 2.7778 K) | K | 2.7778 | field / other area | g36hw_alarms |
| `hw.sok_dp_band` | AV-1436 | SystemOK: DP must be within this of HW-DPmax (designer value; default eDP 2 psi) (Default Value - 13.79 kPa) | kPa | 13.79 | field / other area | g36hw_alarms |
| `hw.sok_min_boilers` | AV-1437 | SystemOK: minimum number of healthy boilers needed to serve the load (designer threshold) (Default Value - 1 #) | # | 1 | field / other area | g36hw_alarms |
| `hw.gas_cf` | AV-1444 | Gas heating value conversion (default 1000 Btu/ft3 = 10.349 kW per m3/h) (Default Value - 10.3497 kW per m3/h) | kW per m3/h | 10.3497 | field / other area | g36hw_monitor |
| `hw.bflow_mode` | AV-1445 | FLOWB: 1 = individual boiler flow meters, 2 = proportional to design flow from primary meter, 3 = design flow (Default Value - 2) |  | 2 | field / other area | g36hw_monitor |
| `hw.mon_period` | AV-1446 | Calculation/sample delay (calculations at least every 30 s; the pulse adds one PT scan) (Default Value - 29 s) | s | 29 | field / other area | g36hw_monitor |
| `hw.scan_time` | AV-1447 | PT program cycle time (s), used to integrate over the sample period (Default Value - 0.2 s) | s | 0.2 | field / other area | g36hw_monitor |
| `hw.afdd_e_hwt` | AV-1660 | eHWT temperature error threshold (5 F) (Default Value - 2.7778 K) | K | 2.7778 | field / other area | g36hw_afdd |
| `hw.afdd_e_dp` | AV-1661 | eDP differential pressure error threshold (2 psi) (Default Value - 13.79 kPa) | kPa | 13.79 | field / other area | g36hw_afdd |
| `hw.afdd_e_fm` | AV-1662 | eFM flow error threshold (20 gpm) (Default Value - 1.2618 L/s) | L/s | 1.2618 | field / other area | g36hw_afdd |
| `hw.afdd_e_vfd` | AV-1663 | eVFDSPD VFD speed error threshold (Default Value - 5 %) | % | 5 | field / other area | g36hw_afdd |
| `hw.afdd_e_mfbv` | AV-1664 | eMFBVP bypass valve position error threshold (Default Value - 5 %) | % | 5 | field / other area | g36hw_afdd |
| `hw.afdd_etprecharge` | AV-1665 | ETPreChargePress expansion tank pre-charge pressure (mechanical schedule) (Default Value - 82.737 kPa) | kPa | 82.737 | field / other area | g36hw_afdd |
| `hw.afdd_condtemp` | AV-1666 | CondTemp boiler condensing temperature threshold (135 F) (Default Value - 57.2222 C) | C | 57.2222 | field / other area | g36hw_afdd |
| `hw.afdd_bstartsmax` | AV-1667 | BStartsMAX (2) (Default Value - 2 #) | # | 2 | field / other area | g36hw_afdd |
| `hw.afdd_osmax` | AV-1668 | OSMAX (2) (Default Value - 2 #) | # | 2 | field / other area | g36hw_afdd |
| `hw.afdd_stagemax` | AV-1669 | StageMAX (2) (Default Value - 2 #) | # | 2 | field / other area | g36hw_afdd |
| `hw.afdd_stagedelay` | AV-1670 | StageDelay (30 min) (Default Value - 30 min) | min | 30 | field / other area | g36hw_afdd |
| `hw.afdd_alarmdelay` | AV-1671 | AlarmDelay (30 min) (Default Value - 30 min) | min | 30 | field / other area | g36hw_afdd |
| `hw.afdd_testdelay` | AV-1672 | TestModeDelay (120 min) (Default Value - 120 min) | min | 120 | field / other area | g36hw_afdd |
| `hw.afdd_sample_s` | AV-1673 | AFDD rolling-average sampling period (1 min; the 5-sample window follows) (Default Value - 60 s) | s | 60 | field / other area | g36hw_afdd |
| `hw.rq_sec1` | BV-700 | Load 1 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec2` | BV-701 | Load 2 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec3` | BV-702 | Load 3 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec4` | BV-703 | Load 4 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec5` | BV-704 | Load 5 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec6` | BV-705 | Load 6 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec7` | BV-706 | Load 7 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec8` | BV-707 | Load 8 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec9` | BV-708 | Load 9 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec10` | BV-709 | Load 10 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec11` | BV-710 | Load 11 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec12` | BV-711 | Load 12 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec13` | BV-712 | Load 13 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec14` | BV-713 | Load 14 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec15` | BV-714 | Load 15 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.rq_sec16` | BV-715 | Load 16 is served by the secondary pumps (primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_requests |
| `hw.cfg_po` | BV-716 | Primary-only plant? (1 = primary-only, 0 = primary-secondary) (Default Value - 1) |  | 1 | field / other area | g36hw_afdd, g36hw_boilers, g36hw_bypass, g36hw_enable, g36hw_pumps, g36hw_secpumps, g36hw_staging |
| `hw.cfg_ded` | BV-717 | Dedicated primary pumps? (1 = pump per boiler, 0 = headered pumps) (Default Value - 0) |  | 0 | field / other area | g36hw_alarms, g36hw_boilers, g36hw_enable, g36hw_pumps |
| `hw.cfg_pri_vsd` | BV-718 | Primary pumps variable speed? (1/0) (Default Value - 1) |  | 1 | field / other area | g36hw_bypass, g36hw_enable, g36hw_pumps |
| `hw.cfg_sec_vsd` | BV-719 | Secondary pumps variable speed? (1/0; primary-secondary only) (Default Value - 1) |  | 1 | field / other area | g36hw_bypass, g36hw_enable, g36hw_secpumps |
| `hw.man_req` | BV-720 | Manual Heating HW Plant Request (1 = plant enabled on OAT lockout and schedule only; 5.21.2 note) (Default Value - 0) |  | 0 | field / other area | g36hw_enable, g36hw_secpumps |
| `hw.sched` | BV-721 | Boiler plant enable schedule active (default 24/7; written by the operator schedule) (Default Value - 1) |  | 1 | field / other area | g36hw_enable |
| `hw.q_sec` | BV-748 | Qrequired from secondary flow meter? (1 = 5.21.3.6, 0 = primary flow meter 5.21.3.5) (Default Value - 0) |  | 0 | field / other area | g36hw_monitor, g36hw_staging |
| `hw.has_bypass` | BV-749 | Min-flow bypass valve provided (primary-only) (Default Value - 1) |  | 1 | field / other area | g36hw_afdd, g36hw_bypass, g36hw_staging |
| `hw.hwst_wavg` | BV-952 | n (Default Value - 0) |  | 0 | field / other area | g36hw_boilers |
| `hw.dp_casc` | BV-1242 | Remote DP not hardwired: local loop follows the remote loops' setpoints (1) / hardwired DP sensors (0) (Default Value - 0) |  | 0 | field / other area | g36hw_pumps |
| `hw.dp_en1` | BV-1243 | DP sensor 1 in use (Default Value - 1) |  | 1 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_pumps |
| `hw.dp_en2` | BV-1244 | DP sensor 2 in use (Default Value - 0) |  | 0 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_pumps |
| `hw.dp_en3` | BV-1245 | DP sensor 3 in use (Default Value - 0) |  | 0 | field / other area | g36hw_afdd, g36hw_alarms, g36hw_pumps |
| `hw.cfg_sec_flow` | BV-1265 | Secondary loop has a flow meter (1) / not (0) (Default Value - 1) |  | 1 | field / other area | g36hw_afdd, g36hw_secpumps |
| `hw.cfg_vlv_endsw` | BV-1408 | Boiler isolation valves have open/closed end-switch feedback (Default Value - 0) |  | 0 | field / other area | g36hw_alarms |
| `hw.sf_ctl_hwst` | BV-1636 | Common HWST used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_hwrt` | BV-1641 | Primary HWRT used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_shwrt` | BV-1646 | Secondary HWRT used for control (1) / monitoring only (0) (Default Value - 0) |  | 0 | field / other area | g36hw_alarms |
| `hw.sf_ctl_t_ent` | BV-1651 | Boiler entering temp used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_t_sec_dec` | BV-1656 | Secondary temp downstream of decoupler used for control (1) / monitoring only (0) (Default Value - 0) |  | 0 | field / other area | g36hw_alarms |
| `hw.sf_ctl_bt1` | BV-1661 | Boiler 1 supply temp used for control (1) / monitoring only (0) (Default Value - 0) |  | 0 | field / other area | g36hw_alarms |
| `hw.sf_ctl_bt2` | BV-1666 | Boiler 2 supply temp used for control (1) / monitoring only (0) (Default Value - 0) |  | 0 | field / other area | g36hw_alarms |
| `hw.sf_ctl_bt3` | BV-1671 | Boiler 3 supply temp used for control (1) / monitoring only (0) (Default Value - 0) |  | 0 | field / other area | g36hw_alarms |
| `hw.sf_ctl_bt4` | BV-1676 | Boiler 4 supply temp used for control (1) / monitoring only (0) (Default Value - 0) |  | 0 | field / other area | g36hw_alarms |
| `hw.sf_ctl_dp1` | BV-1682 | HW DP sensor 1 used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_dp2` | BV-1686 | HW DP sensor 2 used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_dp3` | BV-1690 | HW DP sensor 3 used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_dp_local` | BV-1694 | Local HW DP sensor used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_flow_p` | BV-1698 | Primary flow meter used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_flow_s` | BV-1702 | Secondary flow meter used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sf_ctl_dec_flow` | BV-1706 | Decoupler flow meter used for control (1) / monitoring only (0) (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sok_use_dp` | BV-1711 | SystemOK: plant is DP controlled (include DP in 'achieving setpoint') (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.sok_inh_sens` | BV-1712 | SystemOK: a failed control sensor (Level 2) inhibits SystemOK (Default Value - 1) |  | 1 | field / other area | g36hw_alarms |
| `hw.afdd_has_gauge` | BV-1763 | System gauge pressure is monitored (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup1` | BV-1766 | AFDD FC#1 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup2` | BV-1767 | AFDD FC#2 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup3` | BV-1768 | AFDD FC#3 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup4` | BV-1769 | AFDD FC#4 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup5` | BV-1770 | AFDD FC#5 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup6` | BV-1771 | AFDD FC#6 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup7` | BV-1772 | AFDD FC#7 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup8` | BV-1773 | AFDD FC#8 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup9` | BV-1774 | AFDD FC#9 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup10` | BV-1775 | AFDD FC#10 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup11` | BV-1776 | AFDD FC#11 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup12` | BV-1777 | AFDD FC#12 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup13` | BV-1778 | AFDD FC#13 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |
| `hw.fc_sup14` | BV-1779 | AFDD FC#14 alarm suppressed by operator (Default Value - 0) |  | 0 | field / other area | g36hw_afdd |

### Internal links between the hot water programs

| Key | Point | Name | Units | Default | Producer | Consumers |
|---|---|---|---|---|---|---|
| `hw.R_reset` | AV-732 | Hot-Water Reset Requests (sum of AHU and zone requests, after Importance-Multiplier) | # | 0 | g36hw_requests | g36hw_enable |
| `hw.R_plant` | AV-733 | Heating Hot-Water Plant Requests (sum of AHU and zone requests, after Importance-Multiplier) | # | 0 | g36hw_requests | g36hw_enable |
| `hw.R_plant_sec` | AV-750 | Heating HW Plant Requests from loads served by the secondary pumps | # | 0 | g36hw_requests | g36hw_secpumps |
| `hw.st_sp` | AV-774 | Plant hot water supply temperature setpoint | C | 82.2 | g36hw_enable | g36hw_afdd, g36hw_alarms, g36hw_staging |
| `hw.stage` | AV-817 | Boiler plant stage (0 = off) |  | 0 | g36hw_staging | g36hw_afdd, g36hw_boilers |
| `hw.q_req` | AV-818 | Qrequired (5-min rolling average) | kW | 0 | g36hw_staging |  |
| `hw.hwst_used` | AV-819 | HWST used in staging logic | C | 80 | g36hw_boilers | g36hw_staging |
| `hw.k_cond` | AV-1010 | Condensing boilers called by the current stage | # | 0 | g36hw_staging | g36hw_boilers |
| `hw.k_nc` | AV-1015 | Non-condensing boilers called by the current stage | # | 0 | g36hw_staging | g36hw_boilers |
| `hw.minflow_sp` | AV-1026 | HW-MinFlowSP effective minimum flow setpoint | L/s | 0 | g36hw_boilers | g36hw_afdd, g36hw_bypass |
| `hw.n_vlv` | AV-1027 | Number of boiler isolation valves/dedicated pumps commanded open | # | 0 | g36hw_boilers | g36hw_pumps |
| `hw.hwst_prv` | AV-1028 | Primary HWST weighted by design flow, boilers proven on (5.21.6.15) | C | 0 | g36hw_boilers | g36hw_pumps |
| `hw.min_pri_cond_spd` | AV-1141 | MinPriCondSpd (5.21.5.5.a) | % | 0 | g36hw_bypass | g36hw_pumps |
| `hw.pp_n` | AV-1143 | Primary pumps called | # | 0 | g36hw_pumps | g36hw_secpumps |
| `hw.dp_loop` | AV-1213 | HW DP loop output 0-100% (high signal of DP loops) | % | 0 | g36hw_pumps | g36hw_secpumps |
| `hw.dp_rsp1` | AV-1222 | Local DP setpoint from remote loop 1 | kPa | 0 | g36hw_dpremote | g36hw_pumps |
| `hw.dp_rsp2` | AV-1227 | Local DP setpoint from remote loop 2 | kPa | 0 | g36hw_dpremote | g36hw_pumps |
| `hw.dp_rsp3` | AV-1232 | Local DP setpoint from remote loop 3 | kPa | 0 | g36hw_dpremote | g36hw_pumps |
| `hw.max_sec_cond_spd` | AV-1293 | MaxSecCondSpd (5.21.5.3 / .5.b) | % | 100 | g36hw_bypass | g36hw_secpumps |
| `hw.min_cond_vlv` | AV-1397 | MinCondVlvPos required minimum bypass valve position | % | 0 | g36hw_bypass |  |
| `hw.q_actual` | AV-1450 | Total plant load Qactual | kW | 0 | g36hw_monitor |  |
| `hw.gas_kw` | AV-1451 | Total plant gas use | kW | 0 | g36hw_monitor |  |
| `hw.plant_eff` | AV-1452 | Plant thermal efficiency (load / gas use) | kW/kW | 0 | g36hw_monitor |  |
| `hw.pl_rt_ytd` | AV-1470 | Plant runtime year-to-date | h | 0 | g36hw_monitor |  |
| `hw.pl_rt_prev` | AV-1471 | Plant runtime previous year | h | 0 | g36hw_monitor |  |
| `hw.pl_en_ytd` | AV-1477 | Plant energy use year-to-date | kWh | 0 | g36hw_monitor |  |
| `hw.pl_en_prev` | AV-1478 | Plant energy use previous year | kWh | 0 | g36hw_monitor |  |
| `hw.pl_ld_ytd` | AV-1484 | Plant cumulative load year-to-date | kWh | 0 | g36hw_monitor |  |
| `hw.pl_ld_prev` | AV-1485 | Plant cumulative load previous year | kWh | 0 | g36hw_monitor |  |
| `hw.pl_pk_ytd` | AV-1491 | Plant peak demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.pl_pk_prev` | AV-1492 | Plant peak demand previous year | kW | 0 | g36hw_monitor |  |
| `hw.pl_eff_ytd` | AV-1495 | Plant actual efficiency year-to-date | kWh/kWh | 0 | g36hw_monitor |  |
| `hw.pl_eff_prev` | AV-1498 | Plant actual efficiency previous year | kWh/kWh | 0 | g36hw_monitor |  |
| `hw.pl_avg_ytd` | AV-1501 | Plant average demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.qb1` | AV-1520 | Boiler 1 load | kW | 0 | g36hw_monitor |  |
| `hw.b1rt_ytd` | AV-1533 | Boiler 1 runtime year-to-date | h | 0 | g36hw_monitor |  |
| `hw.b1rt_prev` | AV-1534 | Boiler 1 runtime previous year | h | 0 | g36hw_monitor |  |
| `hw.b1ld_ytd` | AV-1540 | Boiler 1 cumulative load year-to-date | kWh | 0 | g36hw_monitor |  |
| `hw.b1ld_prev` | AV-1541 | Boiler 1 cumulative load previous year | kWh | 0 | g36hw_monitor |  |
| `hw.b1pk_ytd` | AV-1547 | Boiler 1 peak demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.b1pk_prev` | AV-1548 | Boiler 1 peak demand previous year | kW | 0 | g36hw_monitor |  |
| `hw.b1avg_ytd` | AV-1551 | Boiler 1 average demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.qb2` | AV-1556 | Boiler 2 load | kW | 0 | g36hw_monitor |  |
| `hw.b2rt_ytd` | AV-1569 | Boiler 2 runtime year-to-date | h | 0 | g36hw_monitor |  |
| `hw.b2rt_prev` | AV-1570 | Boiler 2 runtime previous year | h | 0 | g36hw_monitor |  |
| `hw.b2ld_ytd` | AV-1576 | Boiler 2 cumulative load year-to-date | kWh | 0 | g36hw_monitor |  |
| `hw.b2ld_prev` | AV-1577 | Boiler 2 cumulative load previous year | kWh | 0 | g36hw_monitor |  |
| `hw.b2pk_ytd` | AV-1583 | Boiler 2 peak demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.b2pk_prev` | AV-1584 | Boiler 2 peak demand previous year | kW | 0 | g36hw_monitor |  |
| `hw.b2avg_ytd` | AV-1587 | Boiler 2 average demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.qb3` | AV-1592 | Boiler 3 load | kW | 0 | g36hw_monitor |  |
| `hw.b3rt_ytd` | AV-1605 | Boiler 3 runtime year-to-date | h | 0 | g36hw_monitor |  |
| `hw.b3rt_prev` | AV-1606 | Boiler 3 runtime previous year | h | 0 | g36hw_monitor |  |
| `hw.b3ld_ytd` | AV-1612 | Boiler 3 cumulative load year-to-date | kWh | 0 | g36hw_monitor |  |
| `hw.b3ld_prev` | AV-1613 | Boiler 3 cumulative load previous year | kWh | 0 | g36hw_monitor |  |
| `hw.b3pk_ytd` | AV-1619 | Boiler 3 peak demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.b3pk_prev` | AV-1620 | Boiler 3 peak demand previous year | kW | 0 | g36hw_monitor |  |
| `hw.b3avg_ytd` | AV-1623 | Boiler 3 average demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.qb4` | AV-1628 | Boiler 4 load | kW | 0 | g36hw_monitor |  |
| `hw.b4rt_ytd` | AV-1641 | Boiler 4 runtime year-to-date | h | 0 | g36hw_monitor |  |
| `hw.b4rt_prev` | AV-1642 | Boiler 4 runtime previous year | h | 0 | g36hw_monitor |  |
| `hw.b4ld_ytd` | AV-1648 | Boiler 4 cumulative load year-to-date | kWh | 0 | g36hw_monitor |  |
| `hw.b4ld_prev` | AV-1649 | Boiler 4 cumulative load previous year | kWh | 0 | g36hw_monitor |  |
| `hw.b4pk_ytd` | AV-1655 | Boiler 4 peak demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.b4pk_prev` | AV-1656 | Boiler 4 peak demand previous year | kW | 0 | g36hw_monitor |  |
| `hw.b4avg_ytd` | AV-1659 | Boiler 4 average demand year-to-date | kW | 0 | g36hw_monitor |  |
| `hw.dist_run` | BV-722 | Any HW pump distribution loop pump proven on |  | 0 | g36hw_secpumps | g36hw_alarms, g36hw_enable |
| `hw.nc_run` | BV-723 | Any non-condensing boiler enabled |  | 0 | g36hw_boilers | g36hw_bypass, g36hw_enable |
| `hw.en` | BV-724 | Boiler plant enabled |  | 0 | g36hw_enable | g36hw_alarms, g36hw_boilers, g36hw_monitor, g36hw_secpumps, g36hw_staging |
| `hw.pri_at_min` | BV-750 | Primary pumps at B-MinPriPumpSpdStage |  | 0 | g36hw_pumps | g36hw_staging |
| `hw.stg_busy` | BV-771 | Stage change in progress |  | 0 | g36hw_staging |  |
| `hw.b_valid1` | BV-928 | Boiler 1 exists |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_isc1` | BV-929 | Boiler 1 is condensing |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_hlt1` | BV-931 | Boiler 1 healthy |  | 0 | g36hw_staging | g36hw_alarms, g36hw_boilers |
| `hw.b_valid2` | BV-932 | Boiler 2 exists |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_isc2` | BV-933 | Boiler 2 is condensing |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_hlt2` | BV-935 | Boiler 2 healthy |  | 0 | g36hw_staging | g36hw_alarms, g36hw_boilers |
| `hw.b_valid3` | BV-936 | Boiler 3 exists |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_isc3` | BV-937 | Boiler 3 is condensing |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_hlt3` | BV-939 | Boiler 3 healthy |  | 0 | g36hw_staging | g36hw_alarms, g36hw_boilers |
| `hw.b_valid4` | BV-940 | Boiler 4 exists |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_isc4` | BV-941 | Boiler 4 is condensing |  | 0 | g36hw_staging | g36hw_boilers |
| `hw.b_hlt4` | BV-943 | Boiler 4 healthy |  | 0 | g36hw_staging | g36hw_alarms, g36hw_boilers |
| `hw.pri_run` | BV-953 | Any primary HW pump proven on |  | 0 | g36hw_pumps | g36hw_afdd, g36hw_boilers, g36hw_bypass, g36hw_secpumps |
| `hw.sec_run` | BV-954 | Any secondary HW pump proven on |  | 0 | g36hw_secpumps | g36hw_afdd, g36hw_boilers, g36hw_pumps |
| `hw.any_vlv` | BV-964 | Any boiler isolation valve commanded open |  | 0 | g36hw_boilers | g36hw_pumps |
| `hw.dp_proven` | BV-1241 | DP-controlled pump group proven on |  | 0 | g36hw_pumps | g36hw_dpremote |
| `hw.sec_cmd_any` | BV-1266 | Any secondary pump commanded |  | 0 | g36hw_secpumps | g36hw_bypass |

## 5. Configuration switches (the standard's 'retain ... delete otherwise' choices)

| Switch | Values | Clauses affected |
|---|---|---|
| `hw.n_cond, hw.n_nc` | 0-4 boilers each (total <= 4); both > 0 = hybrid plant | 5.21.3.9.f-o, 5.21.4, 5.21.5, 5.21.8 |
| `hw.cfg_po` | 1 primary-only, 0 primary-secondary | 5.21.3.9.f-i, 5.21.5, 5.21.6, 5.21.7, 5.21.8 |
| `hw.cfg_ded` | 1 dedicated pump per boiler, 0 headered pumps | 5.21.2.4/.5, 5.21.3.3/.4, 5.21.6.1-.3, 5.21.6.10 |
| `hw.cfg_pri_vsd, hw.cfg_sec_vsd` | variable speed (1) or constant speed (0) primary / secondary pumps | 5.21.5.3-.8, 5.21.6.12-.17, 5.21.7.3-.11 |
| `hw.has_bypass` | min-flow bypass valve present (primary-only) | 5.21.3.9.g.1.ii, 5.21.8 |
| `hw.q_sec` | Qrequired from the secondary (1) or primary (0) flow meter | 5.21.3.5 / 5.21.3.6, 5.21.9.3 / 5.21.9.4 |
| `hw.hwst_wavg` | no common HWST sensor: design-flow weighted boiler temperatures | 5.21.3.9.e, 5.21.6.15 |
| `hw.dec_mode` | 1 decoupler meter, 2 FLOWp - FLOWs, 3 supply-temperature requests | 5.21.6.12-.16 |
| `hw.dp_casc, hw.dp_en1..3` | remote DP via local sensor (1) or hardwired (0); sensors in use | 5.21.6.5-.9, 5.21.7.5-.9 |
| `hw.cfg_sec_flow` | secondary loop flow meter present | 5.21.7.3 / 5.21.7.4 |
| `hw.cfg_vlv_endsw` | isolation valves have end switches | 5.21.10.6 |
| `hw.sok_*` | SystemOK thresholds | 5.1.19.3-.4 |

## 6. Assumptions and limits

- Boilers are identical within the condensing group and within the non-condensing group; stage s enables s boilers (hybrid: all condensing boilers first). Pony / unequal boiler tables are not supported.
- Up to 4 boilers, 4 primary pumps, 4 secondary pumps, 3 DP sensors, 16 request slots. One secondary loop per `g36hw_secpumps` copy.
- Flows are in L/s, temperatures in C (differences in K), pressure in kPa, capacity in kW. IP values of the standard are converted exactly (e.g. 0.49 kBtu/h per gpm F = 4.0971 kW per L/s K).
- Staging runtime of boilers and pumps uses the Runtime block (hours); the operator reset is the maintenance-alarm acknowledge `hw.mnt_ack`.
- Plant-specific values (HWSTmax, HW-LOT, boiler data, design flows, HW-DPmax, B-MinPriPumpSpdStage, minimum speeds) come from Sections 3.1.8 / 3.2.4 and are placeholders until set per project.
