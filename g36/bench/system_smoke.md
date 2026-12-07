# system_smoke - tier 2: minimal live smoke test of three real library programs

**Offline pre-work; nothing here has been sent to any controller.** Do tier 1 (RUNBOOK.md) first: this tier assumes the delay, Comparator, Within, PID, 2P-LC, Latch, Restrictor and execution-order behaviours were measured there.

## What and where

Three real programs of the library, built with the library's own functions with base parameters (`Registry(1600, 1600)`) so they sit in **AV 1600-1761 and BV 1600-1689** (inside the smoke band AV/BV 1600-1799, free of the demo's AV 1000-1046 / 1501-1543 and of the tier-1 band 1800-1899):

| Order | Program (zip in `system_smoke/`) | Library source | Standard |
|---|---|---|---|
| 1 | `g36_trim_respond` | tools/prog_general.py `prog_trim_respond_generic` | 5.1.14 Trim & Respond (Informative Table 5.1.14.4 values) |
| 2 | `g36_zone_sp` | tools/prog_zones.py `prog_zone_sp` | 5.3.2-5.3.3 zone setpoints, adjustment, demand limit, window |
| 3 | `g36_vav_co_loops` | tools/prog_vav.py `prog_loops(reg, False)` | 5.3.4-5.3.5 loops/state, 5.5 airflow, damper (cooling-only box) |

Objects to create: **162 AV + 90 BV** (`system_smoke/points_smoke.csv`; shared points such as Zone temperature/setpoints/mode are created once). Per-program sidecars: `system_smoke/*.points.json`. Validator: 0 errors on all three zips (`verify_bench.py`); warnings are the library's intentional one-scan-lag notes.

## Safety rules (same as RUNBOOK.md section 0)

1. Only AV/BV 1600-1799 (this tier) and 1800-1899 (tier 1). Nothing outside; never touch the demo points or programs.
2. No physical I/O: these programs reference only AV/BV (checked). Do not re-point any input/output to AI/AO/BI/BO. No Send to Controller / Activate DDC. Publish to **Local Device** only, with the owner's OK naming the three programs.
3. Never delete anything. Mistakes go on the cleanup list.
4. Stop and report on any surprise: Validate/Publish error, demo values changing, a reading that does not match its Expected cell (these are NOT unconfirmed-measurements unless flagged), a value outside the band.
5. Pre-flight identical to RUNBOOK section 1 (fresh backup, program list, confirm AV/BV 1600-1799 unused). Release every P8 test write at the end (`null`).

## Order

1. Create the objects of `points_smoke.csv` (initial values as listed; the tester writes only `tester_writes = yes` rows).
2. Import `g36_trim_respond.zip`, `g36_zone_sp.zip`, `g36_vav_co_loops.zip` (that order), Validate each (expect no errors), Publish each to Local Device (owner's OK).
3. Run the three tests below (each under 3 minutes). Writes left to right; wait counted from the last write; record time and observed.

Key names below are the library's program keys; the instance numbers and names are in `system_smoke.json` (`tests[].points`) and `points_smoke.csv`.

## Test trim - Generic Trim and Respond (g36_trim_respond)

Pass rules: sp must follow 120, 120, 110, 125, 115, 152, 120. Td and T are shortened to 10 s for the test and restored at the end.
Estimated live time: 136 s.

| Step | Writes | Wait s | Expected (model) | Observed | OK? |
|---|---|---|---|---|---|
| trim.01 init: shorten Td and T to 10 s each (defaults 300 s / 120 s) | dev_cmd (BV-1600) = 0; dev_sts (BV-1601) = 0; R (AV-1600) = 2; td (AV-1607) = 10; t (AV-1608) = 10; ign (AV-1609) = 2 | 3 | sp (AV-1610) = 120 (device off: SP0 = 120 Pa) | | |
| trim.02 device proven ON, R = 2 (= I): no step before Td + T | dev_cmd (BV-1600) = 1; dev_sts (BV-1601) = 1 | 15 | sp (AV-1610) = 120 [U03] (Td (10 s) + T (10 s) not yet elapsed: still SP0) | | |
| trim.03 first T&R step (R = I = 2 trims) | - | 10 | sp (AV-1610) = 110 [U16] (first step: R <= I -> SPtrim -10 -> 110) | | |
| trim.04 R = 3: one request above I responds | R (AV-1600) = 3 | 10 | sp (AV-1610) = 125 [U16] (R = 3: respond (3-2) x 15 = +15 -> 125) | | |
| trim.05 R = 0 trims | R (AV-1600) = 0 | 10 | sp (AV-1610) = 115 [U16] (R = 0: trim -10 -> 115) | | |
| trim.06 R = 25: response capped at SPres-max (37) | R (AV-1600) = 25 | 10 | sp (AV-1610) = 152 [U16] ((25-2) x 15 = 345 capped at SPres-max 37 -> 152) | | |
| trim.07 device command off | dev_cmd (BV-1600) = 0 | 3 | sp (AV-1610) = 120 (command off -> SP0 immediately) | | |
| trim.08 restore Td = 300, T = 120 | td (AV-1607) = 300; t (AV-1608) = 120; R (AV-1600) = 0 | 1 | - | | |

## Test zone_sp - Zone setpoints and modes (g36_zone_sp)

Pass rules: thtg / tclg per Table 3.1.1.1 (21/24 occupied, 16/32 unoccupied), adjustment limits, demand limit, window.
Estimated live time: 135 s.

| Step | Writes | Wait s | Expected (model) | Observed | OK? |
|---|---|---|---|---|---|
| zone_sp.01 Occupied Mode, no adjustment | mode (AV-1621) = 1; dl_level (AV-1622) = 0; adj_clg (AV-1623) = 0; adj_htg (AV-1624) = 0; adj_sgl (AV-1625) = 0; win_open (BV-1611) = 0 | 3 | thtg (AV-1673) = 21 (occupied heating 21); tclg (AV-1672) = 24 (occupied cooling 24) | | |
| zone_sp.02 Unoccupied Mode (6) | mode (AV-1621) = 6 | 3 | thtg (AV-1673) = 16 [U02] (unoccupied heating 16); tclg (AV-1672) = 32 [U02] (unoccupied cooling 32) | | |
| zone_sp.03 Warm-up Mode (2) | mode (AV-1621) = 2 | 3 | thtg (AV-1673) = 21 [U02] (warm-up uses the occupied setpoints); tclg (AV-1672) = 24 [U02] | | |
| zone_sp.04 Cool-down Mode (3) | mode (AV-1621) = 3 | 3 | thtg (AV-1673) = 21 [U02]; tclg (AV-1672) = 24 [U02] | | |
| zone_sp.05 Setback Mode (4) | mode (AV-1621) = 4 | 3 | thtg (AV-1673) = 16 [U02] (setback: unoccupied setpoints); tclg (AV-1672) = 32 [U02] | | |
| zone_sp.06 local cooling adjustment +1 K | mode (AV-1621) = 1; adj_clg (AV-1623) = 1 | 3 | thtg (AV-1673) = 21; tclg (AV-1672) = 25 (24 + 1) | | |
| zone_sp.07 adjustment +5 K is limited | adj_clg (AV-1623) = 5 | 3 | tclg (AV-1672) = 27 (limited at the occupied cooling high limit 27) | | |
| zone_sp.08 demand limit level 1 | adj_clg (AV-1623) = 0; dl_level (AV-1622) = 1 | 3 | thtg (AV-1673) = 20.5 (21 - 0.5); tclg (AV-1672) = 24.5 (24 + 0.5) | | |
| zone_sp.09 demand limit level 3 (not cumulative) | dl_level (AV-1622) = 3 | 3 | thtg (AV-1673) = 19 (21 - 2); tclg (AV-1672) = 26 (24 + 2) | | |
| zone_sp.10 window open | dl_level (AV-1622) = 0; win_open (BV-1611) = 1 | 3 | thtg (AV-1673) = 4 (window open heating setpoint 4); tclg (AV-1672) = 49 (window open cooling setpoint 49) | | |
| zone_sp.11 restore | win_open (BV-1611) = 0; mode (AV-1621) = 1 | 3 | thtg (AV-1673) = 21; tclg (AV-1672) = 24 | | |

## Test vav_loops - VAV cooling-only loops fed by the zone setpoints (g36_zone_sp -> g36_vav_co_loops)

Pass rules: Loop % = 2 x Kp x E with Ki 0; state 1 heating / 2 deadband / 3 cooling; the last two steps exercise the Restrictor rate limit (U05).
Estimated live time: 168 s.

| Step | Writes | Wait s | Expected (model) | Observed | OK? |
|---|---|---|---|---|---|
| vav_loops.01 occupied, Tz between 21 and 24, P-only loops, rate limit off | mode (AV-1621) = 1; win_open (BV-1611) = 0; dl_level (AV-1622) = 0; adj_clg (AV-1623) = 0; adj_htg (AV-1624) = 0; tz (AV-1676) = 22.5; ki_c (AV-1686) = 0; ki_h (AV-1688) = 0; ki_d (AV-1696) = 0; rate (AV-1689) = 100000 | 3 | loop_c (AV-1698) = 0; loop_h (AV-1699) = 0; state (AV-1700) = 2 (deadband = 2) | | |
| vav_loops.02 Tz 1 K above the cooling setpoint | tz (AV-1676) = 25 | 8 | loop_c (AV-1698) = 50 [U06] (E = 1 K x Kp 25 -> PID 75 -> 50 %); loop_h (AV-1699) = 0; state (AV-1700) = 3 [U01] (cooling = 3) | | |
| vav_loops.03 Tz 2 K above | tz (AV-1676) = 26 | 8 | loop_c (AV-1698) = 100 [U06] (100 % (clamped)); state (AV-1700) = 3 [U01] | | |
| vav_loops.04 Tz 1 K below the heating setpoint | tz (AV-1676) = 20 | 8 | loop_c (AV-1698) = 0 [U06] (wrong side of the setpoint: 0); loop_h (AV-1699) = 50 [U06] (Thtg 21 - 20 = 1 K -> 50 %); state (AV-1700) = 1 [U01] (heating = 1) | | |
| vav_loops.05 back to deadband | tz (AV-1676) = 22.5 | 8 | loop_c (AV-1698) = 0; loop_h (AV-1699) = 0; state (AV-1700) = 2 | | |
| vav_loops.06 rate limit 25 %/min on, Tz 2 K above (start) | rate (AV-1689) = 25; tz (AV-1676) = 26 | 3 | loop_c (AV-1698) = 1.25 +-4 [U05] (Restrictor 25 %/min = 0.417 per s: after ~3 s about 1 %) | | |
| vav_loops.07 Restrictor slope check: 30 s later | - | 30 | loop_c (AV-1698) = 13.75 +-4 [U05] (~14 % after ~33 s (0.417 per second); a per-cycle Restrictor would be at 100 %) | | |
| vav_loops.08 release: rate limit off, deadband | rate (AV-1689) = 100000; tz (AV-1676) = 22.5 | 2 | - | | |
| vav_loops.09 settle | - | 10 | loop_c (AV-1698) = 0 (back to 0); loop_h (AV-1699) = 0; state (AV-1700) = 2 | | |

## Notes

* `[U..]` marks readings that depend on a block behaviour tier 1 measures (U01 Comparator boundary, U02 Within, U03 delays, U05 Restrictor, U06 PID, U16 T&R pulse). If tier 1 showed DIFFERS for that item, a mismatch here is expected and is the knock-on effect to report.
* The zone setpoint test needs no sensor; the VAV test writes Tz and the setpoints come from g36_zone_sp (shared points), so both programs must be published.
* Not covered (the full system needs the 98-program build and real I/O): alarms, requests, AHU, plant, optimal start, retention over power loss.

## Cleanup list for the owner

Programs `g36_trim_respond`, `g36_zone_sp`, `g36_vav_co_loops`; all AV/BV in 1600-1761 / 1600-1689 (points_smoke.csv). Not deleted by the tester.

