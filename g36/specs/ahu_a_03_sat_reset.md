# g36_ahu_sat_reset
Target: Enterprise/Proton PT (P864 PT format)   Tool: PT   Device instance(s): Local Device
Source SOO: ASHRAE Guideline 36-2021 (printed page numbers; PDF page = printed + 2), area ahu_a   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published

Purpose: Supply air temperature setpoint (OAT reset up to T-max, T-max by T&R, mode overrides), SAT control loop with enable/deadband, heating and cooling coil legs of the loop map.

## 0. Clause trace (every logic step carries its clause in the block Label)
| Clause | Requirement (paraphrase) | Blocks |
|---|---|---|
| 5.1.14.2.a.1, .c | R = sum of zone cooling SAT requests x Importance-Multiplier | as in sp_reset -> `ahu.R_sat` |
| 5.16.2.2.b.1 / Table 5.16.2.2 (p.111) | T-max by T&R: SP0 = SPmax = Max_ClgSAT, SPmin = Min_ClgSAT, Td 10 min, T 2 min, I 2, SPtrim +0.1 K, SPres -0.2 K, SPres-max -0.6 K | `tr_block` -> `ahu.tmax` |
| 5.16.2.2.a-b (p.110-111) | Occupied/Setup SAT SP = Min_ClgSAT at OAT >= OAT_Max, proportional up to T-max at OAT <= OAT_Min | 2P-LC (OAT) + HLL Min_ClgSAT..T-max |
| 5.16.2.2.c (p.112) | Cooldown SP = Min_ClgSAT | Switch on `ahu.f_cd` |
| 5.16.2.2.d (p.112) | Warmup and Setback SP = 35 C | Switch on Or(f_wu,f_sb) and `ahu.sat_wusb35` |
| 5.16.2.1 (p.110) | loop enabled when supply fan proven ON; otherwise disabled with output at deadband (no heating, minimum economizer) | Switch(`ahu.sf_run`, PID, X1) |
| 5.16.2.3 / Figure 5.16.2.3 (p.112-114) | loop output (0-100 %) mapped to heating coil, economizer, return damper, cooling coil; separate gains per section | SAT PID with 3 gain sets by section of the previous signal; heating leg 100 %->0 % over 0..X1; cooling leg 0 %->100 % over X2..100; damper legs are ahu_b's |

## 1. Point schedule
Shared points (IN/OUT with `*`) have fixed instance numbers; see interfaces/ahu_a.md. Defaults are the standard's where it gives one (cited in matrix), otherwise project inputs/placeholders as flagged in Notes.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-405 | IN (shared) | Supply air temperature | C | 13 | 4.6 AI: supply air temperature |
| AV-406 | IN (shared) | Outdoor air temperature | C | 10 | 4.6 AI: outdoor air temperature |
| AV-460 | IN (shared) | Zone 1 cooling SAT reset requests | # | 0 |  |
| AV-461 | IN (shared) | Zone 2 cooling SAT reset requests | # | 0 |  |
| AV-462 | IN (shared) | Zone 3 cooling SAT reset requests | # | 0 |  |
| AV-463 | IN (shared) | Zone 4 cooling SAT reset requests | # | 0 |  |
| AV-464 | IN (shared) | Zone 5 cooling SAT reset requests | # | 0 |  |
| AV-465 | IN (shared) | Zone 6 cooling SAT reset requests | # | 0 |  |
| AV-466 | IN (shared) | Zone 7 cooling SAT reset requests | # | 0 |  |
| AV-467 | IN (shared) | Zone 8 cooling SAT reset requests | # | 0 |  |
| BV-401 | IN (shared) | AHU mode flag Cooldown (exclusive, 5.15.1 hierarchy) |  | 0 |  |
| BV-403 | IN (shared) | AHU mode flag Warmup (exclusive, 5.15.1 hierarchy) |  | 0 |  |
| BV-404 | IN (shared) | AHU mode flag Setback (exclusive, 5.15.1 hierarchy) |  | 0 |  |
| BV-405 | IN (shared) | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) |  | 0 |  |
| BV-406 | IN (shared) | Supply fan start/stop command |  | 0 | 4.6 DO: supply fan start/stop |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-409 | IN (shared) | SystemOK (5.1.19) for request-hours accumulators |  | 1 | default TRUE; 5.1.19 hierarchical alarm suppression is not implemented in ahu_a |
| BV-411 | IN (shared) | Request-hours global reset command (5.1.14.2.a.5.ii) |  | 0 |  |
| AV-414 | PAR (shared) | SAT loop signal X1: heating coil reaches 0 % (= deadband, economizer at minimum) | % | 30 | 5.16.2.3.c: representative, contractor adjusts; ahu_b starts the economizer leg here |
| AV-415 | PAR (shared) | SAT loop signal X2: cooling coil starts opening (economizer/return legs finished) | % | 60 | 5.16.2.3.c: representative, contractor adjusts; ahu_b must finish its damper legs by here |
| AV-416 | PAR (shared) | Min_ClgSAT lowest cooling SAT setpoint | C | 12 | 3.1.4.1.a design input; default = Figure 5.16.2.2 example (p.111) |
| AV-417 | PAR (shared) | Max_ClgSAT highest cooling SAT setpoint | C | 18 | 3.1.4.1.b; default = Figure 5.16.2.2 example |
| AV-418 | PAR (shared) | OAT_Min lower end of OAT reset range | C | 16 | 3.1.4.1.c; 16 C (60 F) typical |
| AV-419 | PAR (shared) | OAT_Max upper end of OAT reset range | C | 21 | 3.1.4.1.d; 21 C (70 F) typical |
| AV-423 | PAR (shared) | Warmup/Setback SAT setpoint | C | 35 | 5.16.2.2.d: 35 C (95 F) |
| AV-480 | PAR (shared) | Importance-Multiplier zone 1 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-481 | PAR (shared) | Importance-Multiplier zone 2 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-482 | PAR (shared) | Importance-Multiplier zone 3 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-483 | PAR (shared) | Importance-Multiplier zone 4 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-484 | PAR (shared) | Importance-Multiplier zone 5 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-485 | PAR (shared) | Importance-Multiplier zone 6 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-486 | PAR (shared) | Importance-Multiplier zone 7 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-487 | PAR (shared) | Importance-Multiplier zone 8 cooling SAT requests | x | 1 | 5.1.14.2.a.1 |
| AV-613 | PAR | Request-hours update interval x (Default Value - 5 min) | min | 5 |  |
| AV-614 | PAR | Request-hours auto reset at run-hours (Default Value - 400 h) | h | 400 |  |
| AV-615 | PAR | Cumulative %-Request-Hours alarm threshold (Default Value - 70 %) | % | 70 |  |
| AV-616 | PAR | Run-hours threshold for alarm (Default Value - 40 h) | h | 40 |  |
| AV-688 | PAR | SPtrim [tm] (Default Value - 0.1 C) | C | 0.1 |  |
| AV-689 | PAR | SPres [tm] (Default Value - -0.2 C) | C | -0.2 |  |
| AV-690 | PAR | SPres-max [tm] (Default Value - -0.6 C) | C | -0.6 |  |
| AV-691 | PAR | Td [tm] (Default Value - 600 s) | s | 600 |  |
| AV-692 | PAR | T [tm] (Default Value - 120 s) | s | 120 |  |
| AV-693 | PAR | I (ignored requests) [tm] (Default Value - 2 #) | # | 2 |  |
| AV-709 | PAR | SAT loop Kp, htg section (Default Value - 8 %/K) | %/K | 8 | tuning placeholder (5.16.2.3.c: separate gains per section) |
| AV-710 | PAR | SAT loop Ki, htg section (Default Value - 4 %/min/K) | %/min/K | 4 | tuning placeholder |
| AV-711 | PAR | SAT loop Kp, eco section (Default Value - 5 %/K) | %/K | 5 | tuning placeholder (5.16.2.3.c: separate gains per section) |
| AV-712 | PAR | SAT loop Ki, eco section (Default Value - 3 %/min/K) | %/min/K | 3 | tuning placeholder |
| AV-713 | PAR | SAT loop Kp, clg section (Default Value - 8 %/K) | %/K | 8 | tuning placeholder (5.16.2.3.c: separate gains per section) |
| AV-714 | PAR | SAT loop Ki, clg section (Default Value - 4 %/min/K) | %/min/K | 4 | tuning placeholder |
| BV-417 | PAR (shared) | Warmup/Setback SAT setpoint = 35 C (1 yes; 0 for DFDD / fan-powered-box AHU off in warmup) |  | 1 | 5.16.2.2.d editor note |
| BV-418 | PAR (shared) | AHU has a heating coil (1 yes) |  | 1 | 5.16.2.3 'heating coil (if applicable)' |
| AV-408 | OUT (shared) | AHU total cooling SAT reset requests R (after multipliers) | # |  | also what ahu_b sends upstream as AHU system requests is NOT this value (see 5.16.16) |
| AV-409 | OUT (shared) | Supply air temperature setpoint | C |  | 5.16.2.2 |
| AV-410 | OUT (shared) | T-max (T&R output between Min_ClgSAT and Max_ClgSAT) | C |  | 5.16.2.2.b.1 |
| AV-411 | OUT (shared) | SAT control loop signal 0-100 (Figure 5.16.2.3 x-axis; deadband = X1) | % |  |  |
| AV-412 | OUT (shared) | Heating coil command from SAT loop (before freeze override) | % |  |  |
| AV-413 | OUT (shared) | Cooling coil command from SAT loop (before freeze override) | % |  |  |
| AV-632 | OUT | Request-Hours zone 1 cooling SAT | h |  |  |
| AV-638 | OUT | Cumulative %-Request-Hours zone 1 cooling SAT | % |  |  |
| AV-639 | OUT | Request-Hours zone 2 cooling SAT | h |  |  |
| AV-645 | OUT | Cumulative %-Request-Hours zone 2 cooling SAT | % |  |  |
| AV-646 | OUT | Request-Hours zone 3 cooling SAT | h |  |  |
| AV-652 | OUT | Cumulative %-Request-Hours zone 3 cooling SAT | % |  |  |
| AV-653 | OUT | Request-Hours zone 4 cooling SAT | h |  |  |
| AV-659 | OUT | Cumulative %-Request-Hours zone 4 cooling SAT | % |  |  |
| AV-660 | OUT | Request-Hours zone 5 cooling SAT | h |  |  |
| AV-666 | OUT | Cumulative %-Request-Hours zone 5 cooling SAT | % |  |  |
| AV-667 | OUT | Request-Hours zone 6 cooling SAT | h |  |  |
| AV-673 | OUT | Cumulative %-Request-Hours zone 6 cooling SAT | % |  |  |
| AV-674 | OUT | Request-Hours zone 7 cooling SAT | h |  |  |
| AV-680 | OUT | Cumulative %-Request-Hours zone 7 cooling SAT | % |  |  |
| AV-681 | OUT | Request-Hours zone 8 cooling SAT | h |  |  |
| AV-687 | OUT | Cumulative %-Request-Hours zone 8 cooling SAT | % |  |  |
| BV-413 | OUT (shared) | Level 4 alarm: a zone drives cooling SAT requests (Cum%RH > 70) |  |  |  |
| AV-612 | scratch | mode not Unoccupied |  |  |  |
| AV-617 | scratch | 5.1.14.2.a.2 x in s |  |  |  |
| AV-618 | scratch | x/60 (hours per update) |  |  |  |
| AV-619 | scratch | hours increment on pulse |  |  |  |
| AV-620 | scratch | 5.1.14.2.a.2 increment only if SystemOK |  |  |  |
| AV-621 | scratch | 5.1.14.2.a.3 run-hours step (mode not Unoccupied) |  |  |  |
| AV-622 | scratch | 5.1.14.2.a.3 System run-hours total | h |  |  |
| AV-623 | scratch | run-hours + step |  |  |  |
| AV-624 | scratch | 5.1.14.2.c zone 1 requests x multiplier |  |  |  |
| AV-625 | scratch | 5.1.14.2.c zone 2 requests x multiplier |  |  |  |
| AV-626 | scratch | 5.1.14.2.c zone 3 requests x multiplier |  |  |  |
| AV-627 | scratch | 5.1.14.2.c zone 4 requests x multiplier |  |  |  |
| AV-628 | scratch | 5.1.14.2.c zone 5 requests x multiplier |  |  |  |
| AV-629 | scratch | 5.1.14.2.c zone 6 requests x multiplier |  |  |  |
| AV-630 | scratch | 5.1.14.2.c zone 7 requests x multiplier |  |  |  |
| AV-631 | scratch | 5.1.14.2.c zone 8 requests x multiplier |  |  |  |
| AV-633 | scratch | 5.1.14.2.a.2 zone 1 requests x x/60 |  |  |  |
| AV-634 | scratch | zone 1 accumulator + step |  |  |  |
| AV-635 | scratch | zone 1 RH x 100 |  |  |  |
| AV-636 | scratch | run-hours guard |  |  |  |
| AV-637 | scratch | 5.1.14.2.a.4 zone 1 Cum%-Request-Hours |  |  |  |
| AV-640 | scratch | 5.1.14.2.a.2 zone 2 requests x x/60 |  |  |  |
| AV-641 | scratch | zone 2 accumulator + step |  |  |  |
| AV-642 | scratch | zone 2 RH x 100 |  |  |  |
| AV-643 | scratch | run-hours guard |  |  |  |
| AV-644 | scratch | 5.1.14.2.a.4 zone 2 Cum%-Request-Hours |  |  |  |
| AV-647 | scratch | 5.1.14.2.a.2 zone 3 requests x x/60 |  |  |  |
| AV-648 | scratch | zone 3 accumulator + step |  |  |  |
| AV-649 | scratch | zone 3 RH x 100 |  |  |  |
| AV-650 | scratch | run-hours guard |  |  |  |
| AV-651 | scratch | 5.1.14.2.a.4 zone 3 Cum%-Request-Hours |  |  |  |
| AV-654 | scratch | 5.1.14.2.a.2 zone 4 requests x x/60 |  |  |  |
| AV-655 | scratch | zone 4 accumulator + step |  |  |  |
| AV-656 | scratch | zone 4 RH x 100 |  |  |  |
| AV-657 | scratch | run-hours guard |  |  |  |
| AV-658 | scratch | 5.1.14.2.a.4 zone 4 Cum%-Request-Hours |  |  |  |
| AV-661 | scratch | 5.1.14.2.a.2 zone 5 requests x x/60 |  |  |  |
| AV-662 | scratch | zone 5 accumulator + step |  |  |  |
| AV-663 | scratch | zone 5 RH x 100 |  |  |  |
| AV-664 | scratch | run-hours guard |  |  |  |
| AV-665 | scratch | 5.1.14.2.a.4 zone 5 Cum%-Request-Hours |  |  |  |
| AV-668 | scratch | 5.1.14.2.a.2 zone 6 requests x x/60 |  |  |  |
| AV-669 | scratch | zone 6 accumulator + step |  |  |  |
| AV-670 | scratch | zone 6 RH x 100 |  |  |  |
| AV-671 | scratch | run-hours guard |  |  |  |
| AV-672 | scratch | 5.1.14.2.a.4 zone 6 Cum%-Request-Hours |  |  |  |
| AV-675 | scratch | 5.1.14.2.a.2 zone 7 requests x x/60 |  |  |  |
| AV-676 | scratch | zone 7 accumulator + step |  |  |  |
| AV-677 | scratch | zone 7 RH x 100 |  |  |  |
| AV-678 | scratch | run-hours guard |  |  |  |
| AV-679 | scratch | 5.1.14.2.a.4 zone 7 Cum%-Request-Hours |  |  |  |
| AV-682 | scratch | 5.1.14.2.a.2 zone 8 requests x x/60 |  |  |  |
| AV-683 | scratch | zone 8 accumulator + step |  |  |  |
| AV-684 | scratch | zone 8 RH x 100 |  |  |  |
| AV-685 | scratch | run-hours guard |  |  |  |
| AV-686 | scratch | 5.1.14.2.a.4 zone 8 Cum%-Request-Hours |  |  |  |
| AV-694 | scratch | tm_R - I |  |  |  |
| AV-695 | scratch | tm_max(R-I,0) |  |  |  |
| AV-696 | scratch | tm_(R-I) x SPres |  |  |  |
| AV-697 | scratch | tm_cap high side (SPres>0) |  |  |  |
| AV-698 | scratch | tm_cap low side (SPres<0) |  |  |  |
| AV-699 | scratch | tm_response limited by SPres-max |  |  |  |
| AV-700 | scratch | tm_step = trim if R<=I else response |  |  |  |
| AV-701 | scratch | tm_step x pulse |  |  |  |
| AV-702 | scratch | tm_SP + step (self feedback) |  |  |  |
| AV-703 | scratch | tm_clamp SPmin..SPmax |  |  |  |
| AV-704 | scratch | OAT_Min + 0.1 K |  |  |  |
| AV-705 | scratch | guard: OAT_Max >= OAT_Min + 0.1 (no divide by zero) |  |  |  |
| AV-706 | scratch | 5.16.2.2.b OAT reset line (T-max at OAT_Min, Min_ClgSAT at OAT_Max) |  |  |  |
| AV-707 | scratch | 5.16.2.2.b clamp Min_ClgSAT..T-max |  |  |  |
| AV-708 | scratch | 5.16.2.2.c Cooldown = Min_ClgSAT else Occupied/Setup reset |  |  |  |
| AV-715 | scratch | Kp clg/eco |  |  |  |
| AV-716 | scratch | 5.16.2.3.c Kp by section |  |  |  |
| AV-717 | scratch | Ki clg/eco |  |  |  |
| AV-718 | scratch | 5.16.2.3.c Ki by section |  |  |  |
| AV-719 | scratch | 5.16.2.1 loop enabled when supply fan proven ON (Ki=0 parks I) |  |  |  |
| AV-720 | scratch | 5.1.3 neutral start: PID 50 + I = X1 (deadband) |  |  |  |
| AV-721 | scratch | 5.16.2.3 SAT PID (E = SAT - SATsp) |  |  |  |
| AV-722 | scratch | heating leg 100 % at 0 -> 0 % at X1 |  |  |  |
| AV-723 | scratch | heating leg clamp |  |  |  |
| AV-724 | scratch | cooling leg 0 % at X2 -> 100 % at 100 |  |  |  |
| BV-498 | scratch | 5.1.14.2.a.2 update pulse |  |  |  |
| BV-499 | scratch | 5.1.14.2.a.5.i run-hours > limit |  |  |  |
| BV-500 | scratch | 5.1.14.2.a.5 reset condition (auto or manual) |  |  |  |
| BV-501 | scratch | zone 1 multiplier > 0 |  |  |  |
| BV-502 | scratch | zone 1 Cum% > threshold |  |  |  |
| BV-503 | scratch | run-hours > threshold |  |  |  |
| BV-504 | scratch | 5.1.14.2.a.6 zone 1 cooling SAT Level 4 alarm |  |  |  |
| BV-505 | scratch | zone 2 multiplier > 0 |  |  |  |
| BV-506 | scratch | zone 2 Cum% > threshold |  |  |  |
| BV-507 | scratch | run-hours > threshold |  |  |  |
| BV-508 | scratch | 5.1.14.2.a.6 zone 2 cooling SAT Level 4 alarm |  |  |  |
| BV-509 | scratch | zone 3 multiplier > 0 |  |  |  |
| BV-510 | scratch | zone 3 Cum% > threshold |  |  |  |
| BV-511 | scratch | run-hours > threshold |  |  |  |
| BV-512 | scratch | 5.1.14.2.a.6 zone 3 cooling SAT Level 4 alarm |  |  |  |
| BV-513 | scratch | zone 4 multiplier > 0 |  |  |  |
| BV-514 | scratch | zone 4 Cum% > threshold |  |  |  |
| BV-515 | scratch | run-hours > threshold |  |  |  |
| BV-516 | scratch | 5.1.14.2.a.6 zone 4 cooling SAT Level 4 alarm |  |  |  |
| BV-517 | scratch | zone 5 multiplier > 0 |  |  |  |
| BV-518 | scratch | zone 5 Cum% > threshold |  |  |  |
| BV-519 | scratch | run-hours > threshold |  |  |  |
| BV-520 | scratch | 5.1.14.2.a.6 zone 5 cooling SAT Level 4 alarm |  |  |  |
| BV-521 | scratch | zone 6 multiplier > 0 |  |  |  |
| BV-522 | scratch | zone 6 Cum% > threshold |  |  |  |
| BV-523 | scratch | run-hours > threshold |  |  |  |
| BV-524 | scratch | 5.1.14.2.a.6 zone 6 cooling SAT Level 4 alarm |  |  |  |
| BV-525 | scratch | zone 7 multiplier > 0 |  |  |  |
| BV-526 | scratch | zone 7 Cum% > threshold |  |  |  |
| BV-527 | scratch | run-hours > threshold |  |  |  |
| BV-528 | scratch | 5.1.14.2.a.6 zone 7 cooling SAT Level 4 alarm |  |  |  |
| BV-529 | scratch | zone 8 multiplier > 0 |  |  |  |
| BV-530 | scratch | zone 8 Cum% > threshold |  |  |  |
| BV-531 | scratch | run-hours > threshold |  |  |  |
| BV-532 | scratch | 5.1.14.2.a.6 zone 8 cooling SAT Level 4 alarm |  |  |  |
| BV-533 | scratch | tm_device proven ON (5.1.6) |  |  |  |
| BV-534 | scratch | tm_Td after start command |  |  |  |
| BV-535 | scratch | tm_T&R active |  |  |  |
| BV-536 | scratch | tm_T&R step pulse (1 scan every T) |  |  |  |
| BV-537 | scratch | tm_timer run gate |  |  |  |
| BV-538 | scratch | tm_R <= I -> trim |  |  |  |
| BV-539 | scratch | tm_SPres >= 0 |  |  |  |
| BV-540 | scratch | tm_initialised (set after first scan) |  |  |  |
| BV-541 | scratch | tm_device ON and initialised |  |  |  |
| BV-542 | scratch | Warmup or Setback |  |  |  |
| BV-543 | scratch | 5.16.2.2.d Warmup/Setback active |  |  |  |
| BV-544 | scratch | 5.16.2.3.c previous signal in heating section |  |  |  |
| BV-545 | scratch | 5.16.2.3.c previous signal in cooling section |  |  |  |

## 2. Pages
| Page | Seq band | Purpose |
|---|---|---|
| main | 0-0 | main |
| requests | 10-1090 | requests |
| tmax | 1100-1290 | tmax |
| setpoint | 1300-1370 | setpoint |
| sat_loop | 1380-1520 | sat loop |

Logic blocks: 152. Sequence numbers are unique within the program; the three programs must run in the order mode_fan, sp_reset, sat_reset.

## 3. Block table

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan start/stop command | Output → BV-406 | | |
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) | Output → BV-405 | | |
| main | — | Input | AHU mode flag Cooldown (exclusive, 5.15.1 hierarchy) | Output → BV-401 | | |
| main | — | Input | AHU mode flag Warmup (exclusive, 5.15.1 hierarchy) | Output → BV-403 | | |
| main | — | Input | AHU mode flag Setback (exclusive, 5.15.1 hierarchy) | Output → BV-404 | | |
| requests | 10 | Transfer | mode not Unoccupied | Input → BV-405 | ✓ |  |
|  |  |  |  | Output → AV-612 |  |  |
| requests | — | Input | Request-hours update interval x (Default Value - 5) | Output → AV-613 | | |
| requests | — | Input | Request-hours auto reset at run-hours (Default Value - 400) | Output → AV-614 | | |
| requests | — | Input | Cumulative %-Request-Hours alarm threshold (Default Value - 70) | Output → AV-615 | | |
| requests | — | Input | Run-hours threshold for alarm (Default Value - 40) | Output → AV-616 | | |
| requests | — | Input | Request-hours global reset command (5.1.14.2.a.5.ii) | Output → BV-411 | | |
| requests | — | Input | SystemOK (5.1.19) for request-hours accumulators | Output → BV-409 | | |
| requests | 20 | Multiplication | 5.1.14.2.a.2 x in s | Input → AV-613 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-617 |  |  |
| requests | 30 | DOM | 5.1.14.2.a.2 x-minute timer -> pulse | Delay (sec) → AV-617 |  |  |
|  |  |  |  | Input → BV-498 | ✓ |  |
|  |  |  |  | Output → BV-498 |  |  |
| requests | 40 | Division | x/60 (hours per update) | Input → AV-613 |  |  |
|  |  |  |  | Divisor → 60 |  |  |
|  |  |  |  | Output → AV-618 |  |  |
| requests | 50 | Multiplication | hours increment on pulse | Input → AV-618 |  |  |
|  |  |  |  | Multiplier → BV-498 |  |  |
|  |  |  |  | Output → AV-619 |  |  |
| requests | 60 | Multiplication | 5.1.14.2.a.2 increment only if SystemOK | Input → AV-619 |  |  |
|  |  |  |  | Multiplier → BV-409 |  |  |
|  |  |  |  | Output → AV-620 |  |  |
| requests | 70 | Multiplication | 5.1.14.2.a.3 run-hours step (mode not Unoccupied) | Input → AV-619 |  |  |
|  |  |  |  | Multiplier → AV-612 |  |  |
|  |  |  |  | Output → AV-621 |  |  |
| requests | 80 | Within | 5.1.14.2.a.5.i run-hours > limit | High Limit → AV-614 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-499 |  |  |
| requests | 90 | Or | 5.1.14.2.a.5 reset condition (auto or manual) | Input 1 → BV-499 | ✓ |  |
|  |  |  |  | Input 2 → BV-411 |  |  |
|  |  |  |  | Output → BV-500 |  |  |
| requests | 100 | Addition | run-hours + step | Input 1 → AV-622 |  |  |
|  |  |  |  | Input 2 → AV-621 |  |  |
|  |  |  |  | Output → AV-623 |  |  |
| requests | 110 | Switch | 5.1.14.2.a.3/.5 run-hours with reset | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-623 |  |  |
|  |  |  |  | Output → AV-622 |  |  |
| requests | — | Input | Zone 1 cooling SAT reset requests | Output → AV-460 | | |
| requests | — | Input | Zone 2 cooling SAT reset requests | Output → AV-461 | | |
| requests | — | Input | Zone 3 cooling SAT reset requests | Output → AV-462 | | |
| requests | — | Input | Zone 4 cooling SAT reset requests | Output → AV-463 | | |
| requests | — | Input | Zone 5 cooling SAT reset requests | Output → AV-464 | | |
| requests | — | Input | Zone 6 cooling SAT reset requests | Output → AV-465 | | |
| requests | — | Input | Zone 7 cooling SAT reset requests | Output → AV-466 | | |
| requests | — | Input | Zone 8 cooling SAT reset requests | Output → AV-467 | | |
| requests | — | Input | Importance-Multiplier zone 1 cooling SAT requests | Output → AV-480 | | |
| requests | — | Input | Importance-Multiplier zone 2 cooling SAT requests | Output → AV-481 | | |
| requests | — | Input | Importance-Multiplier zone 3 cooling SAT requests | Output → AV-482 | | |
| requests | — | Input | Importance-Multiplier zone 4 cooling SAT requests | Output → AV-483 | | |
| requests | — | Input | Importance-Multiplier zone 5 cooling SAT requests | Output → AV-484 | | |
| requests | — | Input | Importance-Multiplier zone 6 cooling SAT requests | Output → AV-485 | | |
| requests | — | Input | Importance-Multiplier zone 7 cooling SAT requests | Output → AV-486 | | |
| requests | — | Input | Importance-Multiplier zone 8 cooling SAT requests | Output → AV-487 | | |
| requests | 120 | Multiplication | 5.1.14.2.c zone 1 requests x multiplier | Input → AV-460 |  |  |
|  |  |  |  | Multiplier → AV-480 |  |  |
|  |  |  |  | Output → AV-624 |  |  |
| requests | 130 | Multiplication | 5.1.14.2.c zone 2 requests x multiplier | Input → AV-461 |  |  |
|  |  |  |  | Multiplier → AV-481 |  |  |
|  |  |  |  | Output → AV-625 |  |  |
| requests | 140 | Multiplication | 5.1.14.2.c zone 3 requests x multiplier | Input → AV-462 |  |  |
|  |  |  |  | Multiplier → AV-482 |  |  |
|  |  |  |  | Output → AV-626 |  |  |
| requests | 150 | Multiplication | 5.1.14.2.c zone 4 requests x multiplier | Input → AV-463 |  |  |
|  |  |  |  | Multiplier → AV-483 |  |  |
|  |  |  |  | Output → AV-627 |  |  |
| requests | 160 | Multiplication | 5.1.14.2.c zone 5 requests x multiplier | Input → AV-464 |  |  |
|  |  |  |  | Multiplier → AV-484 |  |  |
|  |  |  |  | Output → AV-628 |  |  |
| requests | 170 | Multiplication | 5.1.14.2.c zone 6 requests x multiplier | Input → AV-465 |  |  |
|  |  |  |  | Multiplier → AV-485 |  |  |
|  |  |  |  | Output → AV-629 |  |  |
| requests | 180 | Multiplication | 5.1.14.2.c zone 7 requests x multiplier | Input → AV-466 |  |  |
|  |  |  |  | Multiplier → AV-486 |  |  |
|  |  |  |  | Output → AV-630 |  |  |
| requests | 190 | Multiplication | 5.1.14.2.c zone 8 requests x multiplier | Input → AV-467 |  |  |
|  |  |  |  | Multiplier → AV-487 |  |  |
|  |  |  |  | Output → AV-631 |  |  |
| requests | — | Output | AHU total cooling SAT reset requests R (after multipliers) | In → AV-408 | | |
| requests | 200 | Addition | 5.1.14.2.c R = sum of weighted cooling SAT requests | Input 1 → AV-624 |  |  |
|  |  |  |  | Input 2 → AV-625 |  |  |
|  |  |  |  | Input 3 → AV-626 |  |  |
|  |  |  |  | Input 4 → AV-627 |  |  |
|  |  |  |  | Input 5 → AV-628 |  |  |
|  |  |  |  | Input 6 → AV-629 |  |  |
|  |  |  |  | Input 7 → AV-630 |  |  |
|  |  |  |  | Input 8 → AV-631 |  |  |
|  |  |  |  | Output → AV-408 |  |  |
| requests | — | Output | Request-Hours zone 1 cooling SAT | In → AV-632 | | |
| requests | 210 | Multiplication | 5.1.14.2.a.2 zone 1 requests x x/60 | Input → AV-460 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-633 |  |  |
| requests | 220 | Addition | zone 1 accumulator + step | Input 1 → AV-632 |  |  |
|  |  |  |  | Input 2 → AV-633 |  |  |
|  |  |  |  | Output → AV-634 |  |  |
| requests | 230 | Switch | 5.1.14.2.a.2/.5 zone 1 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-634 |  |  |
|  |  |  |  | Output → AV-632 |  |  |
| requests | 240 | Multiplication | zone 1 RH x 100 | Input → AV-632 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-635 |  |  |
| requests | 250 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-636 |  |  |
| requests | 260 | Division | 5.1.14.2.a.4 zone 1 Cum%-Request-Hours | Input → AV-635 |  |  |
|  |  |  |  | Divisor → AV-636 |  |  |
|  |  |  |  | Output → AV-637 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 1 cooling SAT | In → AV-638 | | |
| requests | 270 | Transfer | zone 1 Cum% out | Input → AV-637 |  |  |
|  |  |  |  | Output → AV-638 |  |  |
| requests | 280 | Within | zone 1 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-480 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-501 |  |  |
| requests | 290 | Within | zone 1 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-637 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-502 |  |  |
| requests | 300 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-503 |  |  |
| requests | 310 | And | 5.1.14.2.a.6 zone 1 cooling SAT Level 4 alarm | Input 1 → BV-501 | ✓ |  |
|  |  |  |  | Input 2 → BV-502 | ✓ |  |
|  |  |  |  | Input 3 → BV-503 | ✓ |  |
|  |  |  |  | Output → BV-504 |  |  |
| requests | — | Output | Request-Hours zone 2 cooling SAT | In → AV-639 | | |
| requests | 320 | Multiplication | 5.1.14.2.a.2 zone 2 requests x x/60 | Input → AV-461 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-640 |  |  |
| requests | 330 | Addition | zone 2 accumulator + step | Input 1 → AV-639 |  |  |
|  |  |  |  | Input 2 → AV-640 |  |  |
|  |  |  |  | Output → AV-641 |  |  |
| requests | 340 | Switch | 5.1.14.2.a.2/.5 zone 2 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-641 |  |  |
|  |  |  |  | Output → AV-639 |  |  |
| requests | 350 | Multiplication | zone 2 RH x 100 | Input → AV-639 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-642 |  |  |
| requests | 360 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-643 |  |  |
| requests | 370 | Division | 5.1.14.2.a.4 zone 2 Cum%-Request-Hours | Input → AV-642 |  |  |
|  |  |  |  | Divisor → AV-643 |  |  |
|  |  |  |  | Output → AV-644 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 2 cooling SAT | In → AV-645 | | |
| requests | 380 | Transfer | zone 2 Cum% out | Input → AV-644 |  |  |
|  |  |  |  | Output → AV-645 |  |  |
| requests | 390 | Within | zone 2 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-481 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-505 |  |  |
| requests | 400 | Within | zone 2 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-644 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-506 |  |  |
| requests | 410 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-507 |  |  |
| requests | 420 | And | 5.1.14.2.a.6 zone 2 cooling SAT Level 4 alarm | Input 1 → BV-505 | ✓ |  |
|  |  |  |  | Input 2 → BV-506 | ✓ |  |
|  |  |  |  | Input 3 → BV-507 | ✓ |  |
|  |  |  |  | Output → BV-508 |  |  |
| requests | — | Output | Request-Hours zone 3 cooling SAT | In → AV-646 | | |
| requests | 430 | Multiplication | 5.1.14.2.a.2 zone 3 requests x x/60 | Input → AV-462 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-647 |  |  |
| requests | 440 | Addition | zone 3 accumulator + step | Input 1 → AV-646 |  |  |
|  |  |  |  | Input 2 → AV-647 |  |  |
|  |  |  |  | Output → AV-648 |  |  |
| requests | 450 | Switch | 5.1.14.2.a.2/.5 zone 3 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-648 |  |  |
|  |  |  |  | Output → AV-646 |  |  |
| requests | 460 | Multiplication | zone 3 RH x 100 | Input → AV-646 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-649 |  |  |
| requests | 470 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-650 |  |  |
| requests | 480 | Division | 5.1.14.2.a.4 zone 3 Cum%-Request-Hours | Input → AV-649 |  |  |
|  |  |  |  | Divisor → AV-650 |  |  |
|  |  |  |  | Output → AV-651 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 3 cooling SAT | In → AV-652 | | |
| requests | 490 | Transfer | zone 3 Cum% out | Input → AV-651 |  |  |
|  |  |  |  | Output → AV-652 |  |  |
| requests | 500 | Within | zone 3 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-482 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-509 |  |  |
| requests | 510 | Within | zone 3 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-651 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-510 |  |  |
| requests | 520 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-511 |  |  |
| requests | 530 | And | 5.1.14.2.a.6 zone 3 cooling SAT Level 4 alarm | Input 1 → BV-509 | ✓ |  |
|  |  |  |  | Input 2 → BV-510 | ✓ |  |
|  |  |  |  | Input 3 → BV-511 | ✓ |  |
|  |  |  |  | Output → BV-512 |  |  |
| requests | — | Output | Request-Hours zone 4 cooling SAT | In → AV-653 | | |
| requests | 540 | Multiplication | 5.1.14.2.a.2 zone 4 requests x x/60 | Input → AV-463 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-654 |  |  |
| requests | 550 | Addition | zone 4 accumulator + step | Input 1 → AV-653 |  |  |
|  |  |  |  | Input 2 → AV-654 |  |  |
|  |  |  |  | Output → AV-655 |  |  |
| requests | 560 | Switch | 5.1.14.2.a.2/.5 zone 4 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-655 |  |  |
|  |  |  |  | Output → AV-653 |  |  |
| requests | 570 | Multiplication | zone 4 RH x 100 | Input → AV-653 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-656 |  |  |
| requests | 580 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-657 |  |  |
| requests | 590 | Division | 5.1.14.2.a.4 zone 4 Cum%-Request-Hours | Input → AV-656 |  |  |
|  |  |  |  | Divisor → AV-657 |  |  |
|  |  |  |  | Output → AV-658 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 4 cooling SAT | In → AV-659 | | |
| requests | 600 | Transfer | zone 4 Cum% out | Input → AV-658 |  |  |
|  |  |  |  | Output → AV-659 |  |  |
| requests | 610 | Within | zone 4 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-483 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-513 |  |  |
| requests | 620 | Within | zone 4 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-658 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-514 |  |  |
| requests | 630 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-515 |  |  |
| requests | 640 | And | 5.1.14.2.a.6 zone 4 cooling SAT Level 4 alarm | Input 1 → BV-513 | ✓ |  |
|  |  |  |  | Input 2 → BV-514 | ✓ |  |
|  |  |  |  | Input 3 → BV-515 | ✓ |  |
|  |  |  |  | Output → BV-516 |  |  |
| requests | — | Output | Request-Hours zone 5 cooling SAT | In → AV-660 | | |
| requests | 650 | Multiplication | 5.1.14.2.a.2 zone 5 requests x x/60 | Input → AV-464 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-661 |  |  |
| requests | 660 | Addition | zone 5 accumulator + step | Input 1 → AV-660 |  |  |
|  |  |  |  | Input 2 → AV-661 |  |  |
|  |  |  |  | Output → AV-662 |  |  |
| requests | 670 | Switch | 5.1.14.2.a.2/.5 zone 5 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-662 |  |  |
|  |  |  |  | Output → AV-660 |  |  |
| requests | 680 | Multiplication | zone 5 RH x 100 | Input → AV-660 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-663 |  |  |
| requests | 690 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-664 |  |  |
| requests | 700 | Division | 5.1.14.2.a.4 zone 5 Cum%-Request-Hours | Input → AV-663 |  |  |
|  |  |  |  | Divisor → AV-664 |  |  |
|  |  |  |  | Output → AV-665 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 5 cooling SAT | In → AV-666 | | |
| requests | 710 | Transfer | zone 5 Cum% out | Input → AV-665 |  |  |
|  |  |  |  | Output → AV-666 |  |  |
| requests | 720 | Within | zone 5 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-484 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-517 |  |  |
| requests | 730 | Within | zone 5 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-665 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-518 |  |  |
| requests | 740 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-519 |  |  |
| requests | 750 | And | 5.1.14.2.a.6 zone 5 cooling SAT Level 4 alarm | Input 1 → BV-517 | ✓ |  |
|  |  |  |  | Input 2 → BV-518 | ✓ |  |
|  |  |  |  | Input 3 → BV-519 | ✓ |  |
|  |  |  |  | Output → BV-520 |  |  |
| requests | — | Output | Request-Hours zone 6 cooling SAT | In → AV-667 | | |
| requests | 760 | Multiplication | 5.1.14.2.a.2 zone 6 requests x x/60 | Input → AV-465 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-668 |  |  |
| requests | 770 | Addition | zone 6 accumulator + step | Input 1 → AV-667 |  |  |
|  |  |  |  | Input 2 → AV-668 |  |  |
|  |  |  |  | Output → AV-669 |  |  |
| requests | 780 | Switch | 5.1.14.2.a.2/.5 zone 6 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-669 |  |  |
|  |  |  |  | Output → AV-667 |  |  |
| requests | 790 | Multiplication | zone 6 RH x 100 | Input → AV-667 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-670 |  |  |
| requests | 800 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-671 |  |  |
| requests | 810 | Division | 5.1.14.2.a.4 zone 6 Cum%-Request-Hours | Input → AV-670 |  |  |
|  |  |  |  | Divisor → AV-671 |  |  |
|  |  |  |  | Output → AV-672 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 6 cooling SAT | In → AV-673 | | |
| requests | 820 | Transfer | zone 6 Cum% out | Input → AV-672 |  |  |
|  |  |  |  | Output → AV-673 |  |  |
| requests | 830 | Within | zone 6 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-485 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-521 |  |  |
| requests | 840 | Within | zone 6 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-672 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-522 |  |  |
| requests | 850 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-523 |  |  |
| requests | 860 | And | 5.1.14.2.a.6 zone 6 cooling SAT Level 4 alarm | Input 1 → BV-521 | ✓ |  |
|  |  |  |  | Input 2 → BV-522 | ✓ |  |
|  |  |  |  | Input 3 → BV-523 | ✓ |  |
|  |  |  |  | Output → BV-524 |  |  |
| requests | — | Output | Request-Hours zone 7 cooling SAT | In → AV-674 | | |
| requests | 870 | Multiplication | 5.1.14.2.a.2 zone 7 requests x x/60 | Input → AV-466 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-675 |  |  |
| requests | 880 | Addition | zone 7 accumulator + step | Input 1 → AV-674 |  |  |
|  |  |  |  | Input 2 → AV-675 |  |  |
|  |  |  |  | Output → AV-676 |  |  |
| requests | 890 | Switch | 5.1.14.2.a.2/.5 zone 7 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-676 |  |  |
|  |  |  |  | Output → AV-674 |  |  |
| requests | 900 | Multiplication | zone 7 RH x 100 | Input → AV-674 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-677 |  |  |
| requests | 910 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-678 |  |  |
| requests | 920 | Division | 5.1.14.2.a.4 zone 7 Cum%-Request-Hours | Input → AV-677 |  |  |
|  |  |  |  | Divisor → AV-678 |  |  |
|  |  |  |  | Output → AV-679 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 7 cooling SAT | In → AV-680 | | |
| requests | 930 | Transfer | zone 7 Cum% out | Input → AV-679 |  |  |
|  |  |  |  | Output → AV-680 |  |  |
| requests | 940 | Within | zone 7 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-486 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-525 |  |  |
| requests | 950 | Within | zone 7 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-679 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-526 |  |  |
| requests | 960 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-527 |  |  |
| requests | 970 | And | 5.1.14.2.a.6 zone 7 cooling SAT Level 4 alarm | Input 1 → BV-525 | ✓ |  |
|  |  |  |  | Input 2 → BV-526 | ✓ |  |
|  |  |  |  | Input 3 → BV-527 | ✓ |  |
|  |  |  |  | Output → BV-528 |  |  |
| requests | — | Output | Request-Hours zone 8 cooling SAT | In → AV-681 | | |
| requests | 980 | Multiplication | 5.1.14.2.a.2 zone 8 requests x x/60 | Input → AV-467 |  |  |
|  |  |  |  | Multiplier → AV-620 |  |  |
|  |  |  |  | Output → AV-682 |  |  |
| requests | 990 | Addition | zone 8 accumulator + step | Input 1 → AV-681 |  |  |
|  |  |  |  | Input 2 → AV-682 |  |  |
|  |  |  |  | Output → AV-683 |  |  |
| requests | 1000 | Switch | 5.1.14.2.a.2/.5 zone 8 cooling SAT request-hours | Control → BV-500 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-683 |  |  |
|  |  |  |  | Output → AV-681 |  |  |
| requests | 1010 | Multiplication | zone 8 RH x 100 | Input → AV-681 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-684 |  |  |
| requests | 1020 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-685 |  |  |
| requests | 1030 | Division | 5.1.14.2.a.4 zone 8 Cum%-Request-Hours | Input → AV-684 |  |  |
|  |  |  |  | Divisor → AV-685 |  |  |
|  |  |  |  | Output → AV-686 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 8 cooling SAT | In → AV-687 | | |
| requests | 1040 | Transfer | zone 8 Cum% out | Input → AV-686 |  |  |
|  |  |  |  | Output → AV-687 |  |  |
| requests | 1050 | Within | zone 8 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-487 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-529 |  |  |
| requests | 1060 | Within | zone 8 Cum% > threshold | High Limit → AV-615 |  |  |
|  |  |  |  | Input → AV-686 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-530 |  |  |
| requests | 1070 | Within | run-hours > threshold | High Limit → AV-616 |  |  |
|  |  |  |  | Input → AV-622 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-531 |  |  |
| requests | 1080 | And | 5.1.14.2.a.6 zone 8 cooling SAT Level 4 alarm | Input 1 → BV-529 | ✓ |  |
|  |  |  |  | Input 2 → BV-530 | ✓ |  |
|  |  |  |  | Input 3 → BV-531 | ✓ |  |
|  |  |  |  | Output → BV-532 |  |  |
| requests | — | Output | Level 4 alarm: a zone drives cooling SAT requests (Cum%RH > 70) | In → BV-413 | | |
| requests | 1090 | Or | 5.1.14.2.a.6 any zone Level 4 alarm | Input 1 → BV-504 |  |  |
|  |  |  |  | Input 2 → BV-508 |  |  |
|  |  |  |  | Input 3 → BV-512 |  |  |
|  |  |  |  | Input 4 → BV-516 |  |  |
|  |  |  |  | Input 5 → BV-520 |  |  |
|  |  |  |  | Input 6 → BV-524 |  |  |
|  |  |  |  | Input 7 → BV-528 |  |  |
|  |  |  |  | Input 8 → BV-532 |  |  |
|  |  |  |  | Output → BV-413 |  |  |
| tmax | — | Input | Min_ClgSAT lowest cooling SAT setpoint | Output → AV-416 | | |
| tmax | — | Input | Max_ClgSAT highest cooling SAT setpoint | Output → AV-417 | | |
| tmax | — | Input | SPtrim [tm] (Default Value - 0.1) | Output → AV-688 | | |
| tmax | — | Input | SPres [tm] (Default Value - -0.2) | Output → AV-689 | | |
| tmax | — | Input | SPres-max [tm] (Default Value - -0.6) | Output → AV-690 | | |
| tmax | — | Input | Td [tm] (Default Value - 600) | Output → AV-691 | | |
| tmax | — | Input | T [tm] (Default Value - 120) | Output → AV-692 | | |
| tmax | — | Input | I (ignored requests) [tm] (Default Value - 2) | Output → AV-693 | | |
| tmax | — | Output | T-max (T&R output between Min_ClgSAT and Max_ClgSAT) | In → AV-410 | | |
| tmax | 1100 | And | tm_device proven ON (5.1.6) | Input 1 → BV-406 |  |  |
|  |  |  |  | Input 2 → BV-407 |  |  |
|  |  |  |  | Output → BV-533 |  |  |
| tmax | 1110 | DOM | tm_Td after start command | Delay (sec) → AV-691 |  |  |
|  |  |  |  | Input → BV-406 |  |  |
|  |  |  |  | Output → BV-534 |  |  |
| tmax | 1120 | And | tm_T&R active | Input 1 → BV-533 |  |  |
|  |  |  |  | Input 2 → BV-534 |  |  |
|  |  |  |  | Output → BV-535 |  |  |
| tmax | 1130 | And | tm_timer run gate | Input 1 → BV-536 | ✓ |  |
|  |  |  |  | Input 2 → BV-535 |  |  |
|  |  |  |  | Output → BV-537 |  |  |
| tmax | 1140 | DOM | tm_T&R step timer -> pulse | Delay (sec) → AV-692 |  |  |
|  |  |  |  | Input → BV-537 |  |  |
|  |  |  |  | Output → BV-536 |  |  |
| tmax | 1150 | Subtraction | tm_R - I | Input 1 → AV-408 |  |  |
|  |  |  |  | Input 2 → AV-693 |  |  |
|  |  |  |  | Output → AV-694 |  |  |
| tmax | 1160 | Within | tm_R <= I -> trim | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-694 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-538 |  |  |
| tmax | 1170 | HLL | tm_max(R-I,0) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-694 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-695 |  |  |
| tmax | 1180 | Multiplication | tm_(R-I) x SPres | Input → AV-695 |  |  |
|  |  |  |  | Multiplier → AV-689 |  |  |
|  |  |  |  | Output → AV-696 |  |  |
| tmax | 1190 | Within | tm_SPres >= 0 | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-689 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → BV-539 |  |  |
| tmax | 1200 | HLL | tm_cap high side (SPres>0) | High Limit → AV-690 |  |  |
|  |  |  |  | Input → AV-696 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-697 |  |  |
| tmax | 1210 | HLL | tm_cap low side (SPres<0) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-696 |  |  |
|  |  |  |  | Low Limit → AV-690 |  |  |
|  |  |  |  | Output → AV-698 |  |  |
| tmax | 1220 | Switch | tm_response limited by SPres-max | Control → BV-539 |  |  |
|  |  |  |  | ON → AV-697 |  |  |
|  |  |  |  | OFF → AV-698 |  |  |
|  |  |  |  | Output → AV-699 |  |  |
| tmax | 1230 | Switch | tm_step = trim if R<=I else response | Control → BV-538 |  |  |
|  |  |  |  | ON → AV-688 |  |  |
|  |  |  |  | OFF → AV-699 |  |  |
|  |  |  |  | Output → AV-700 |  |  |
| tmax | 1240 | Multiplication | tm_step x pulse | Input → AV-700 |  |  |
|  |  |  |  | Multiplier → BV-536 |  |  |
|  |  |  |  | Output → AV-701 |  |  |
| tmax | 1250 | Addition | tm_SP + step (self feedback) | Input 1 → AV-410 |  |  |
|  |  |  |  | Input 2 → AV-701 |  |  |
|  |  |  |  | Output → AV-702 |  |  |
| tmax | 1260 | HLL | tm_clamp SPmin..SPmax | High Limit → AV-417 |  |  |
|  |  |  |  | Input → AV-702 |  |  |
|  |  |  |  | Low Limit → AV-416 |  |  |
|  |  |  |  | Output → AV-703 |  |  |
| tmax | 1270 | And | tm_device ON and initialised | Input 1 → BV-406 |  |  |
|  |  |  |  | Input 2 → BV-540 |  |  |
|  |  |  |  | Output → BV-541 |  |  |
| tmax | 1280 | Switch | tm_SP = reset value if device ON else SP0 | Control → BV-541 |  |  |
|  |  |  |  | ON → AV-703 |  |  |
|  |  |  |  | OFF → AV-417 |  |  |
|  |  |  |  | Output → AV-410 |  |  |
| tmax | 1290 | Latch | tm_init latch (last): SP0 on the first scan after power-up | SET → 1 |  |  |
|  |  |  |  | RESET → 0 |  |  |
|  |  |  |  | Output → BV-540 |  |  |
| setpoint | — | Input | Outdoor air temperature | Output → AV-406 | | |
| setpoint | — | Input | OAT_Min lower end of OAT reset range | Output → AV-418 | | |
| setpoint | — | Input | OAT_Max upper end of OAT reset range | Output → AV-419 | | |
| setpoint | 1300 | Addition | OAT_Min + 0.1 K | Input 1 → AV-418 |  |  |
|  |  |  |  | Input 2 → 0.1 |  |  |
|  |  |  |  | Output → AV-704 |  |  |
| setpoint | 1310 | HLL | guard: OAT_Max >= OAT_Min + 0.1 (no divide by zero) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-419 |  |  |
|  |  |  |  | Low Limit → AV-704 |  |  |
|  |  |  |  | Output → AV-705 |  |  |
| setpoint | 1320 | 2P-LC | 5.16.2.2.b OAT reset line (T-max at OAT_Min, Min_ClgSAT at OAT_Max) | Input → AV-406 |  |  |
|  |  |  |  | OUT1 → AV-410 |  |  |
|  |  |  |  | IN1 → AV-418 |  |  |
|  |  |  |  | OUT2 → AV-416 |  |  |
|  |  |  |  | IN2 → AV-705 |  |  |
|  |  |  |  | Output → AV-706 |  |  |
| setpoint | 1330 | HLL | 5.16.2.2.b clamp Min_ClgSAT..T-max | High Limit → AV-410 |  |  |
|  |  |  |  | Input → AV-706 |  |  |
|  |  |  |  | Low Limit → AV-416 |  |  |
|  |  |  |  | Output → AV-707 |  |  |
| setpoint | — | Input | Warmup/Setback SAT setpoint | Output → AV-423 | | |
| setpoint | — | Input | Warmup/Setback SAT setpoint = 35 C (1 yes; 0 for DFDD / fan-powered-box AHU off in warmup) | Output → BV-417 | | |
| setpoint | 1340 | Or | Warmup or Setback | Input 1 → BV-403 |  |  |
|  |  |  |  | Input 2 → BV-404 |  |  |
|  |  |  |  | Output → BV-542 |  |  |
| setpoint | 1350 | And | 5.16.2.2.d Warmup/Setback active | Input 1 → BV-542 |  |  |
|  |  |  |  | Input 2 → BV-417 |  |  |
|  |  |  |  | Output → BV-543 |  |  |
| setpoint | 1360 | Switch | 5.16.2.2.c Cooldown = Min_ClgSAT else Occupied/Setup reset | Control → BV-401 |  |  |
|  |  |  |  | ON → AV-416 |  |  |
|  |  |  |  | OFF → AV-707 |  |  |
|  |  |  |  | Output → AV-708 |  |  |
| setpoint | — | Output | Supply air temperature setpoint | In → AV-409 | | |
| setpoint | 1370 | Switch | 5.16.2.2.d Warmup/Setback = 35 C | Control → BV-543 |  |  |
|  |  |  |  | ON → AV-423 |  |  |
|  |  |  |  | OFF → AV-708 |  |  |
|  |  |  |  | Output → AV-409 |  |  |
| sat_loop | — | Input | Supply air temperature | Output → AV-405 | | |
| sat_loop | — | Input | SAT loop signal X1: heating coil reaches 0 % (= deadband, economizer at minimum) | Output → AV-414 | | |
| sat_loop | — | Input | SAT loop signal X2: cooling coil starts opening (economizer/return legs finished) | Output → AV-415 | | |
| sat_loop | — | Input | SAT loop Kp, htg section (Default Value - 8) | Output → AV-709 | | |
| sat_loop | — | Input | SAT loop Ki, htg section (Default Value - 4) | Output → AV-710 | | |
| sat_loop | — | Input | SAT loop Kp, eco section (Default Value - 5) | Output → AV-711 | | |
| sat_loop | — | Input | SAT loop Ki, eco section (Default Value - 3) | Output → AV-712 | | |
| sat_loop | — | Input | SAT loop Kp, clg section (Default Value - 8) | Output → AV-713 | | |
| sat_loop | — | Input | SAT loop Ki, clg section (Default Value - 4) | Output → AV-714 | | |
| sat_loop | — | Output | SAT control loop signal 0-100 (Figure 5.16.2.3 x-axis; deadband = X1) | In → AV-411 | | |
| sat_loop | 1380 | Comparator | 5.16.2.3.c previous signal in heating section | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-414 |  |  |
|  |  |  |  | Minus Input → AV-411 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-544 |  |  |
| sat_loop | 1390 | Comparator | 5.16.2.3.c previous signal in cooling section | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-411 |  |  |
|  |  |  |  | Minus Input → AV-415 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-545 |  |  |
| sat_loop | 1400 | Switch | Kp clg/eco | Control → BV-545 |  |  |
|  |  |  |  | ON → AV-713 |  |  |
|  |  |  |  | OFF → AV-711 |  |  |
|  |  |  |  | Output → AV-715 |  |  |
| sat_loop | 1410 | Switch | 5.16.2.3.c Kp by section | Control → BV-544 |  |  |
|  |  |  |  | ON → AV-709 |  |  |
|  |  |  |  | OFF → AV-715 |  |  |
|  |  |  |  | Output → AV-716 |  |  |
| sat_loop | 1420 | Switch | Ki clg/eco | Control → BV-545 |  |  |
|  |  |  |  | ON → AV-714 |  |  |
|  |  |  |  | OFF → AV-712 |  |  |
|  |  |  |  | Output → AV-717 |  |  |
| sat_loop | 1430 | Switch | 5.16.2.3.c Ki by section | Control → BV-544 |  |  |
|  |  |  |  | ON → AV-710 |  |  |
|  |  |  |  | OFF → AV-717 |  |  |
|  |  |  |  | Output → AV-718 |  |  |
| sat_loop | 1440 | Switch | 5.16.2.1 loop enabled when supply fan proven ON (Ki=0 parks I) | Control → BV-407 |  |  |
|  |  |  |  | ON → AV-718 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-719 |  |  |
| sat_loop | 1450 | Subtraction | 5.1.3 neutral start: PID 50 + I = X1 (deadband) | Input 1 → AV-414 |  |  |
|  |  |  |  | Input 2 → 50 |  |  |
|  |  |  |  | Output → AV-720 |  |  |
| sat_loop | 1460 | PID | 5.16.2.3 SAT PID (E = SAT - SATsp) | Kp → AV-716 |  |  |
|  |  |  |  | Ki → AV-719 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-409 |  |  |
|  |  |  |  | FB → AV-405 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → AV-720 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-721 |  |  |
| sat_loop | 1470 | Switch | 5.16.2.1 disabled: output = deadband X1 (no heating, minimum economizer) | Control → BV-407 |  |  |
|  |  |  |  | ON → AV-721 |  |  |
|  |  |  |  | OFF → AV-414 |  |  |
|  |  |  |  | Output → AV-411 |  |  |
| sat_loop | — | Input | AHU has a heating coil (1 yes) | Output → BV-418 | | |
| sat_loop | 1480 | 2P-LC | heating leg 100 % at 0 -> 0 % at X1 | Input → AV-411 |  |  |
|  |  |  |  | OUT1 → 100 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → 0 |  |  |
|  |  |  |  | IN2 → AV-414 |  |  |
|  |  |  |  | Output → AV-722 |  |  |
| sat_loop | 1490 | HLL | heating leg clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-722 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-723 |  |  |
| sat_loop | — | Output | Heating coil command from SAT loop (before freeze override) | In → AV-412 | | |
| sat_loop | 1500 | Multiplication | 5.16.2.3 heating coil (if applicable) | Input → AV-723 |  |  |
|  |  |  |  | Multiplier → BV-418 |  |  |
|  |  |  |  | Output → AV-412 |  |  |
| sat_loop | 1510 | 2P-LC | cooling leg 0 % at X2 -> 100 % at 100 | Input → AV-411 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → AV-415 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-724 |  |  |
| sat_loop | — | Output | Cooling coil command from SAT loop (before freeze override) | In → AV-413 | | |
| sat_loop | 1520 | HLL | 5.16.2.3 cooling coil | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-724 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-413 |  |  |

## 4. Expected results (reference test script; automated in tests/test_ahu_a.py)
| Step | Force | Expect |
|---|---|---|
| 1 | Table 5.16.2.2 defaults, R=5,10,3,2,0 steps | T-max 17.4, 16.8, 16.6, 16.7, 16.8 (clamped 12..18); long runs hit 12 and 18 exactly |
| 2 | OAT -10..25 x all modes | SAT SP equals ref (Figure 5.16.2.2 values: 12 at OAT >= 21, T-max at <= 16, 15 at 18.5 with T-max 18); Cooldown 12; Warmup/Setback 35 |
| 3 | fan off | loop = X1 (deadband), coils 0 |
| 4 | fan on, SAT = SP | loop starts at X1 (neutral) |
| 5 | SAT hot / cold | signal rises into cooling leg / falls into heating leg; coil outputs equal the figure legs for every sampled signal |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- X1 = 30 %, X2 = 60 % and the three gain pairs are representative values (5.16.2.3.c lets the contractor set them); the standard gives no numbers.
- OAT validity (5.1.5.1) is not implemented: `site.oat` is used as given.
- Freeze-protection overrides of the coil outputs are ahu_b's (`ahu.htg_coil_loop` / `ahu.clg_coil_loop` are the pre-override commands).
- Self-feedback reads (T&R `SP + step`, accumulators, run-hours, T&R pulse gate, SAT-section comparators) are intentional one-scan lags; the validator reports them as warnings.
- DOM/DOB timing basis, Comparator boundary behaviour, PID STUP/Ki=0 behaviour: plugin gaps.md items 1, 9, 10 (UNCONFIRMED on hardware).
- Strict `>` tests that must not hold state at equality use Within (inclusive) negated instead of Comparator.
