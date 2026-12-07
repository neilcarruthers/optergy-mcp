# g36_ahu_sp_reset
Target: Enterprise/Proton PT (P864 PT format)   Tool: PT   Device instance(s): Local Device
Source SOO: ASHRAE Guideline 36-2021 (printed page numbers; PDF page = printed + 2), area ahu_a   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published

Purpose: Static pressure setpoint reset by Trim & Respond (Table 5.16.1.2) and supply fan speed control; zone static pressure request summation with Importance-Multiplier and request-hours (5.1.14.2).

## 0. Clause trace (every logic step carries its clause in the block Label)
| Clause | Requirement (paraphrase) | Blocks |
|---|---|---|
| 5.1.14.2.a.1, .c | R = sum over zones of requests x Importance-Multiplier (default 1) | 8 Multiplication + Addition -> `ahu.R_sp` |
| 5.1.14.2.a.2-.6 | request-hours accumulator (x = 5 min, only while SystemOK), run-hours, Cum%, resets at 400 h / global command, Level 4 alarm (mult>0, Cum%>70, run-hours>40) | x-minute DOM pulse; per-zone accumulator with reset; Within-based strict comparisons |
| 5.16.1.2.a / Table 5.16.1.2 (p.109-110) | T&R with SP0 120 Pa, SPmin 25 Pa, SPmax Max_DSP, Td 10 min, T 2 min, I 2, SPtrim -12 Pa, SPres +15 Pa, SPres-max 32 Pa | `tr_block` (5.1.14.3-.4): device cmd -> Td DOM, proven AND -> active, T pulse, trim/respond Switch, clamp, SP0 when off |
| 5.16.1.3.a (p.110) | fan speed holds DSP at setpoint when proven ON; multiple gain sets vs load indicator (Vps) | PID (SP<-DSP, FB<-setpoint), Comparator with hysteresis on Vps selects gain set 1/2, 2P-LC PID 0..100 -> min..100 % (I starts at -50 = minimum speed); speed = minimum while commanded but not yet proven (VFD-status deadlock avoidance), 0 when not commanded |
| 5.1.2-5.1.4 | loop enabled with the fan, I term neutral on enable, neutral = minimum speed | Ki gated to 0 (parks I at STUP=-50 = minimum speed, so no windup below minimum); output clamped to TAB minimum speed (3.2.1.2) |

## 1. Point schedule
Shared points (IN/OUT with `*`) have fixed instance numbers; see interfaces/ahu_a.md. Defaults are the standard's where it gives one (cited in matrix), otherwise project inputs/placeholders as flagged in Notes.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-401 | IN (shared) | Supply airflow Vps (sum of VAV box airflow or AFMS) | L/s | 0 | 5.16.1.1.c |
| AV-402 | IN (shared) | Duct static pressure (DSP) | Pa | 0 | 4.6 AI: duct static pressure |
| AV-450 | IN (shared) | Zone 1 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| AV-451 | IN (shared) | Zone 2 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| AV-452 | IN (shared) | Zone 3 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| AV-453 | IN (shared) | Zone 4 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| AV-454 | IN (shared) | Zone 5 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| AV-455 | IN (shared) | Zone 6 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| AV-456 | IN (shared) | Zone 7 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| AV-457 | IN (shared) | Zone 8 static pressure reset requests | # | 0 | 5.14.x / 5.6 request output |
| BV-405 | IN (shared) | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) |  | 0 |  |
| BV-406 | IN (shared) | Supply fan start/stop command |  | 0 | 4.6 DO: supply fan start/stop |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-409 | IN (shared) | SystemOK (5.1.19) for request-hours accumulators |  | 1 | default TRUE; 5.1.19 hierarchical alarm suppression is not implemented in ahu_a |
| BV-411 | IN (shared) | Request-hours global reset command (5.1.14.2.a.5.ii) |  | 0 |  |
| AV-420 | PAR (shared) | Max_DSP duct design maximum static pressure | Pa | 250 | 3.2.1.1 design input; 250 Pa is a PLACEHOLDER, set per project |
| AV-421 | PAR (shared) | Supply fan minimum speed (TAB) | % | 10 | 3.2.1.2 TAB value; 10 % (6 Hz) is the standard's TAB-procedure starting value |
| AV-470 | PAR (shared) | Importance-Multiplier zone 1 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-471 | PAR (shared) | Importance-Multiplier zone 2 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-472 | PAR (shared) | Importance-Multiplier zone 3 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-473 | PAR (shared) | Importance-Multiplier zone 4 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-474 | PAR (shared) | Importance-Multiplier zone 5 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-475 | PAR (shared) | Importance-Multiplier zone 6 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-476 | PAR (shared) | Importance-Multiplier zone 7 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-477 | PAR (shared) | Importance-Multiplier zone 8 static pressure requests | x | 1 | 5.1.14.2.a.1 |
| AV-506 | PAR | Request-hours update interval x (Default Value - 5 min) | min | 5 |  |
| AV-507 | PAR | Request-hours auto reset at run-hours (Default Value - 400 h) | h | 400 |  |
| AV-508 | PAR | Cumulative %-Request-Hours alarm threshold (Default Value - 70 %) | % | 70 |  |
| AV-509 | PAR | Run-hours threshold for alarm (Default Value - 40 h) | h | 40 |  |
| AV-581 | PAR | SP0 [sp] (Default Value - 120 Pa) | Pa | 120 |  |
| AV-582 | PAR | SPmin [sp] (Default Value - 25 Pa) | Pa | 25 |  |
| AV-583 | PAR | SPtrim [sp] (Default Value - -12 Pa) | Pa | -12 |  |
| AV-584 | PAR | SPres [sp] (Default Value - 15 Pa) | Pa | 15 |  |
| AV-585 | PAR | SPres-max [sp] (Default Value - 32 Pa) | Pa | 32 |  |
| AV-586 | PAR | Td [sp] (Default Value - 600 s) | s | 600 |  |
| AV-587 | PAR | T [sp] (Default Value - 120 s) | s | 120 |  |
| AV-588 | PAR | I (ignored requests) [sp] (Default Value - 2 #) | # | 2 |  |
| AV-599 | PAR | Load indicator threshold (Vps) (Default Value - 1000 L/s) | L/s | 1000 |  |
| AV-600 | PAR | Load indicator hysteresis (Default Value - 100 L/s) | L/s | 100 |  |
| AV-601 | PAR | Fan loop Kp gain set 1 (normal load) (Default Value - 0.2 %/Pa) | %/Pa | 0.2 | tuning placeholder, not in the standard |
| AV-602 | PAR | Fan loop Ki gain set 1 (normal load) (Default Value - 1.0 %/min/Pa) | %/min/Pa | 1.0 | tuning placeholder |
| AV-603 | PAR | Fan loop Kp gain set 2 (low load) (Default Value - 0.1 %/Pa) | %/Pa | 0.1 | tuning placeholder |
| AV-604 | PAR | Fan loop Ki gain set 2 (low load) (Default Value - 0.5 %/min/Pa) | %/min/Pa | 0.5 | tuning placeholder |
| BV-495 | PAR | Use second gain set at low load (1 = yes) (Default Value - 0) |  | 0 | 5.16.1.3.a: multiple gain sets as a function of a load indicator (here Vps) |
| AV-403 | OUT (shared) | Duct static pressure setpoint | Pa |  | T&R output, Table 5.16.1.2 |
| AV-404 | OUT (shared) | Supply fan speed command | % |  | 4.6 AO: supply fan speed |
| AV-407 | OUT (shared) | AHU total static pressure reset requests R (after multipliers) | # |  |  |
| AV-525 | OUT | Request-Hours zone 1 static pressure | h |  |  |
| AV-531 | OUT | Cumulative %-Request-Hours zone 1 static pressure | % |  |  |
| AV-532 | OUT | Request-Hours zone 2 static pressure | h |  |  |
| AV-538 | OUT | Cumulative %-Request-Hours zone 2 static pressure | % |  |  |
| AV-539 | OUT | Request-Hours zone 3 static pressure | h |  |  |
| AV-545 | OUT | Cumulative %-Request-Hours zone 3 static pressure | % |  |  |
| AV-546 | OUT | Request-Hours zone 4 static pressure | h |  |  |
| AV-552 | OUT | Cumulative %-Request-Hours zone 4 static pressure | % |  |  |
| AV-553 | OUT | Request-Hours zone 5 static pressure | h |  |  |
| AV-559 | OUT | Cumulative %-Request-Hours zone 5 static pressure | % |  |  |
| AV-560 | OUT | Request-Hours zone 6 static pressure | h |  |  |
| AV-566 | OUT | Cumulative %-Request-Hours zone 6 static pressure | % |  |  |
| AV-567 | OUT | Request-Hours zone 7 static pressure | h |  |  |
| AV-573 | OUT | Cumulative %-Request-Hours zone 7 static pressure | % |  |  |
| AV-574 | OUT | Request-Hours zone 8 static pressure | h |  |  |
| AV-580 | OUT | Cumulative %-Request-Hours zone 8 static pressure | % |  |  |
| BV-412 | OUT (shared) | Level 4 alarm: a zone drives static pressure requests (Cum%RH > 70) |  |  |  |
| BV-485 | OUT | Commissioning flag: Max_DSP still equals the 250 Pa library placeholder |  |  |  |
| AV-505 | scratch | mode not Unoccupied |  |  |  |
| AV-510 | scratch | 5.1.14.2.a.2 x in s |  |  |  |
| AV-511 | scratch | x/60 (hours per update) |  |  |  |
| AV-512 | scratch | hours increment on pulse |  |  |  |
| AV-513 | scratch | 5.1.14.2.a.2 increment only if SystemOK |  |  |  |
| AV-514 | scratch | 5.1.14.2.a.3 run-hours step (mode not Unoccupied) |  |  |  |
| AV-515 | scratch | 5.1.14.2.a.3 System run-hours total | h |  |  |
| AV-516 | scratch | run-hours + step |  |  |  |
| AV-517 | scratch | 5.1.14.2.c zone 1 requests x multiplier |  |  |  |
| AV-518 | scratch | 5.1.14.2.c zone 2 requests x multiplier |  |  |  |
| AV-519 | scratch | 5.1.14.2.c zone 3 requests x multiplier |  |  |  |
| AV-520 | scratch | 5.1.14.2.c zone 4 requests x multiplier |  |  |  |
| AV-521 | scratch | 5.1.14.2.c zone 5 requests x multiplier |  |  |  |
| AV-522 | scratch | 5.1.14.2.c zone 6 requests x multiplier |  |  |  |
| AV-523 | scratch | 5.1.14.2.c zone 7 requests x multiplier |  |  |  |
| AV-524 | scratch | 5.1.14.2.c zone 8 requests x multiplier |  |  |  |
| AV-526 | scratch | 5.1.14.2.a.2 zone 1 requests x x/60 |  |  |  |
| AV-527 | scratch | zone 1 accumulator + step |  |  |  |
| AV-528 | scratch | zone 1 RH x 100 |  |  |  |
| AV-529 | scratch | run-hours guard |  |  |  |
| AV-530 | scratch | 5.1.14.2.a.4 zone 1 Cum%-Request-Hours |  |  |  |
| AV-533 | scratch | 5.1.14.2.a.2 zone 2 requests x x/60 |  |  |  |
| AV-534 | scratch | zone 2 accumulator + step |  |  |  |
| AV-535 | scratch | zone 2 RH x 100 |  |  |  |
| AV-536 | scratch | run-hours guard |  |  |  |
| AV-537 | scratch | 5.1.14.2.a.4 zone 2 Cum%-Request-Hours |  |  |  |
| AV-540 | scratch | 5.1.14.2.a.2 zone 3 requests x x/60 |  |  |  |
| AV-541 | scratch | zone 3 accumulator + step |  |  |  |
| AV-542 | scratch | zone 3 RH x 100 |  |  |  |
| AV-543 | scratch | run-hours guard |  |  |  |
| AV-544 | scratch | 5.1.14.2.a.4 zone 3 Cum%-Request-Hours |  |  |  |
| AV-547 | scratch | 5.1.14.2.a.2 zone 4 requests x x/60 |  |  |  |
| AV-548 | scratch | zone 4 accumulator + step |  |  |  |
| AV-549 | scratch | zone 4 RH x 100 |  |  |  |
| AV-550 | scratch | run-hours guard |  |  |  |
| AV-551 | scratch | 5.1.14.2.a.4 zone 4 Cum%-Request-Hours |  |  |  |
| AV-554 | scratch | 5.1.14.2.a.2 zone 5 requests x x/60 |  |  |  |
| AV-555 | scratch | zone 5 accumulator + step |  |  |  |
| AV-556 | scratch | zone 5 RH x 100 |  |  |  |
| AV-557 | scratch | run-hours guard |  |  |  |
| AV-558 | scratch | 5.1.14.2.a.4 zone 5 Cum%-Request-Hours |  |  |  |
| AV-561 | scratch | 5.1.14.2.a.2 zone 6 requests x x/60 |  |  |  |
| AV-562 | scratch | zone 6 accumulator + step |  |  |  |
| AV-563 | scratch | zone 6 RH x 100 |  |  |  |
| AV-564 | scratch | run-hours guard |  |  |  |
| AV-565 | scratch | 5.1.14.2.a.4 zone 6 Cum%-Request-Hours |  |  |  |
| AV-568 | scratch | 5.1.14.2.a.2 zone 7 requests x x/60 |  |  |  |
| AV-569 | scratch | zone 7 accumulator + step |  |  |  |
| AV-570 | scratch | zone 7 RH x 100 |  |  |  |
| AV-571 | scratch | run-hours guard |  |  |  |
| AV-572 | scratch | 5.1.14.2.a.4 zone 7 Cum%-Request-Hours |  |  |  |
| AV-575 | scratch | 5.1.14.2.a.2 zone 8 requests x x/60 |  |  |  |
| AV-576 | scratch | zone 8 accumulator + step |  |  |  |
| AV-577 | scratch | zone 8 RH x 100 |  |  |  |
| AV-578 | scratch | run-hours guard |  |  |  |
| AV-579 | scratch | 5.1.14.2.a.4 zone 8 Cum%-Request-Hours |  |  |  |
| AV-589 | scratch | sp_R - I |  |  |  |
| AV-590 | scratch | sp_max(R-I,0) |  |  |  |
| AV-591 | scratch | sp_(R-I) x SPres |  |  |  |
| AV-592 | scratch | sp_cap high side (SPres>0) |  |  |  |
| AV-593 | scratch | sp_cap low side (SPres<0) |  |  |  |
| AV-594 | scratch | sp_response limited by SPres-max |  |  |  |
| AV-595 | scratch | sp_step = trim if R<=I else response |  |  |  |
| AV-596 | scratch | sp_step x pulse |  |  |  |
| AV-597 | scratch | sp_SP + step (self feedback) |  |  |  |
| AV-598 | scratch | sp_clamp SPmin..SPmax |  |  |  |
| AV-605 | scratch | 5.16.1.3.a Kp by load |  |  |  |
| AV-606 | scratch | 5.16.1.3.a Ki by load |  |  |  |
| AV-607 | scratch | 5.1.2/5.1.3 loop enabled when fan proven (Ki=0 parks I at neutral) |  |  |  |
| AV-608 | scratch | 5.16.1.3.a fan PID (E = DSPsp - DSP), neutral I = -50 |  |  |  |
| AV-609 | scratch | PID 0..100 -> min..100 % |  |  |  |
| AV-610 | scratch | 5.1.4 neutral = minimum speed |  |  |  |
| AV-611 | scratch | proven: PID, else minimum speed (start-up) |  |  |  |
| BV-450 | scratch | 5.1.14.2.a.2 update pulse |  |  |  |
| BV-451 | scratch | 5.1.14.2.a.5.i run-hours > limit |  |  |  |
| BV-452 | scratch | 5.1.14.2.a.5 reset condition (auto or manual) |  |  |  |
| BV-453 | scratch | zone 1 multiplier > 0 |  |  |  |
| BV-454 | scratch | zone 1 Cum% > threshold |  |  |  |
| BV-455 | scratch | run-hours > threshold |  |  |  |
| BV-456 | scratch | 5.1.14.2.a.6 zone 1 static pressure Level 4 alarm |  |  |  |
| BV-457 | scratch | zone 2 multiplier > 0 |  |  |  |
| BV-458 | scratch | zone 2 Cum% > threshold |  |  |  |
| BV-459 | scratch | run-hours > threshold |  |  |  |
| BV-460 | scratch | 5.1.14.2.a.6 zone 2 static pressure Level 4 alarm |  |  |  |
| BV-461 | scratch | zone 3 multiplier > 0 |  |  |  |
| BV-462 | scratch | zone 3 Cum% > threshold |  |  |  |
| BV-463 | scratch | run-hours > threshold |  |  |  |
| BV-464 | scratch | 5.1.14.2.a.6 zone 3 static pressure Level 4 alarm |  |  |  |
| BV-465 | scratch | zone 4 multiplier > 0 |  |  |  |
| BV-466 | scratch | zone 4 Cum% > threshold |  |  |  |
| BV-467 | scratch | run-hours > threshold |  |  |  |
| BV-468 | scratch | 5.1.14.2.a.6 zone 4 static pressure Level 4 alarm |  |  |  |
| BV-469 | scratch | zone 5 multiplier > 0 |  |  |  |
| BV-470 | scratch | zone 5 Cum% > threshold |  |  |  |
| BV-471 | scratch | run-hours > threshold |  |  |  |
| BV-472 | scratch | 5.1.14.2.a.6 zone 5 static pressure Level 4 alarm |  |  |  |
| BV-473 | scratch | zone 6 multiplier > 0 |  |  |  |
| BV-474 | scratch | zone 6 Cum% > threshold |  |  |  |
| BV-475 | scratch | run-hours > threshold |  |  |  |
| BV-476 | scratch | 5.1.14.2.a.6 zone 6 static pressure Level 4 alarm |  |  |  |
| BV-477 | scratch | zone 7 multiplier > 0 |  |  |  |
| BV-478 | scratch | zone 7 Cum% > threshold |  |  |  |
| BV-479 | scratch | run-hours > threshold |  |  |  |
| BV-480 | scratch | 5.1.14.2.a.6 zone 7 static pressure Level 4 alarm |  |  |  |
| BV-481 | scratch | zone 8 multiplier > 0 |  |  |  |
| BV-482 | scratch | zone 8 Cum% > threshold |  |  |  |
| BV-483 | scratch | run-hours > threshold |  |  |  |
| BV-484 | scratch | 5.1.14.2.a.6 zone 8 static pressure Level 4 alarm |  |  |  |
| BV-486 | scratch | sp_device proven ON (5.1.6) |  |  |  |
| BV-487 | scratch | sp_Td after start command |  |  |  |
| BV-488 | scratch | sp_T&R active |  |  |  |
| BV-489 | scratch | sp_T&R step pulse (1 scan every T) |  |  |  |
| BV-490 | scratch | sp_timer run gate |  |  |  |
| BV-491 | scratch | sp_R <= I -> trim |  |  |  |
| BV-492 | scratch | sp_SPres >= 0 |  |  |  |
| BV-493 | scratch | sp_initialised (set after first scan) |  |  |  |
| BV-494 | scratch | sp_device ON and initialised |  |  |  |
| BV-496 | scratch | 5.16.1.3.a load above threshold (hysteresis) |  |  |  |
| BV-497 | scratch | 5.16.1.3.a low-load gain set selected |  |  |  |

## 2. Pages
| Page | Seq band | Purpose |
|---|---|---|
| main | 0-0 | main |
| requests | 10-1090 | requests |
| reset | 1100-1300 | reset |
| fan_loop | 1310-1400 | fan loop |

Logic blocks: 140. Sequence numbers are unique within the program; the three programs must run in the order mode_fan, sp_reset, sat_reset.

## 3. Block table

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan start/stop command | Output → BV-406 | | |
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) | Output → BV-405 | | |
| requests | 10 | Transfer | mode not Unoccupied | Input → BV-405 | ✓ |  |
|  |  |  |  | Output → AV-505 |  |  |
| requests | — | Input | Request-hours update interval x (Default Value - 5) | Output → AV-506 | | |
| requests | — | Input | Request-hours auto reset at run-hours (Default Value - 400) | Output → AV-507 | | |
| requests | — | Input | Cumulative %-Request-Hours alarm threshold (Default Value - 70) | Output → AV-508 | | |
| requests | — | Input | Run-hours threshold for alarm (Default Value - 40) | Output → AV-509 | | |
| requests | — | Input | Request-hours global reset command (5.1.14.2.a.5.ii) | Output → BV-411 | | |
| requests | — | Input | SystemOK (5.1.19) for request-hours accumulators | Output → BV-409 | | |
| requests | 20 | Multiplication | 5.1.14.2.a.2 x in s | Input → AV-506 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-510 |  |  |
| requests | 30 | DOM | 5.1.14.2.a.2 x-minute timer -> pulse | Delay (sec) → AV-510 |  |  |
|  |  |  |  | Input → BV-450 | ✓ |  |
|  |  |  |  | Output → BV-450 |  |  |
| requests | 40 | Division | x/60 (hours per update) | Input → AV-506 |  |  |
|  |  |  |  | Divisor → 60 |  |  |
|  |  |  |  | Output → AV-511 |  |  |
| requests | 50 | Multiplication | hours increment on pulse | Input → AV-511 |  |  |
|  |  |  |  | Multiplier → BV-450 |  |  |
|  |  |  |  | Output → AV-512 |  |  |
| requests | 60 | Multiplication | 5.1.14.2.a.2 increment only if SystemOK | Input → AV-512 |  |  |
|  |  |  |  | Multiplier → BV-409 |  |  |
|  |  |  |  | Output → AV-513 |  |  |
| requests | 70 | Multiplication | 5.1.14.2.a.3 run-hours step (mode not Unoccupied) | Input → AV-512 |  |  |
|  |  |  |  | Multiplier → AV-505 |  |  |
|  |  |  |  | Output → AV-514 |  |  |
| requests | 80 | Within | 5.1.14.2.a.5.i run-hours > limit | High Limit → AV-507 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-451 |  |  |
| requests | 90 | Or | 5.1.14.2.a.5 reset condition (auto or manual) | Input 1 → BV-451 | ✓ |  |
|  |  |  |  | Input 2 → BV-411 |  |  |
|  |  |  |  | Output → BV-452 |  |  |
| requests | 100 | Addition | run-hours + step | Input 1 → AV-515 |  |  |
|  |  |  |  | Input 2 → AV-514 |  |  |
|  |  |  |  | Output → AV-516 |  |  |
| requests | 110 | Switch | 5.1.14.2.a.3/.5 run-hours with reset | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-516 |  |  |
|  |  |  |  | Output → AV-515 |  |  |
| requests | — | Input | Zone 1 static pressure reset requests | Output → AV-450 | | |
| requests | — | Input | Zone 2 static pressure reset requests | Output → AV-451 | | |
| requests | — | Input | Zone 3 static pressure reset requests | Output → AV-452 | | |
| requests | — | Input | Zone 4 static pressure reset requests | Output → AV-453 | | |
| requests | — | Input | Zone 5 static pressure reset requests | Output → AV-454 | | |
| requests | — | Input | Zone 6 static pressure reset requests | Output → AV-455 | | |
| requests | — | Input | Zone 7 static pressure reset requests | Output → AV-456 | | |
| requests | — | Input | Zone 8 static pressure reset requests | Output → AV-457 | | |
| requests | — | Input | Importance-Multiplier zone 1 static pressure requests | Output → AV-470 | | |
| requests | — | Input | Importance-Multiplier zone 2 static pressure requests | Output → AV-471 | | |
| requests | — | Input | Importance-Multiplier zone 3 static pressure requests | Output → AV-472 | | |
| requests | — | Input | Importance-Multiplier zone 4 static pressure requests | Output → AV-473 | | |
| requests | — | Input | Importance-Multiplier zone 5 static pressure requests | Output → AV-474 | | |
| requests | — | Input | Importance-Multiplier zone 6 static pressure requests | Output → AV-475 | | |
| requests | — | Input | Importance-Multiplier zone 7 static pressure requests | Output → AV-476 | | |
| requests | — | Input | Importance-Multiplier zone 8 static pressure requests | Output → AV-477 | | |
| requests | 120 | Multiplication | 5.1.14.2.c zone 1 requests x multiplier | Input → AV-450 |  |  |
|  |  |  |  | Multiplier → AV-470 |  |  |
|  |  |  |  | Output → AV-517 |  |  |
| requests | 130 | Multiplication | 5.1.14.2.c zone 2 requests x multiplier | Input → AV-451 |  |  |
|  |  |  |  | Multiplier → AV-471 |  |  |
|  |  |  |  | Output → AV-518 |  |  |
| requests | 140 | Multiplication | 5.1.14.2.c zone 3 requests x multiplier | Input → AV-452 |  |  |
|  |  |  |  | Multiplier → AV-472 |  |  |
|  |  |  |  | Output → AV-519 |  |  |
| requests | 150 | Multiplication | 5.1.14.2.c zone 4 requests x multiplier | Input → AV-453 |  |  |
|  |  |  |  | Multiplier → AV-473 |  |  |
|  |  |  |  | Output → AV-520 |  |  |
| requests | 160 | Multiplication | 5.1.14.2.c zone 5 requests x multiplier | Input → AV-454 |  |  |
|  |  |  |  | Multiplier → AV-474 |  |  |
|  |  |  |  | Output → AV-521 |  |  |
| requests | 170 | Multiplication | 5.1.14.2.c zone 6 requests x multiplier | Input → AV-455 |  |  |
|  |  |  |  | Multiplier → AV-475 |  |  |
|  |  |  |  | Output → AV-522 |  |  |
| requests | 180 | Multiplication | 5.1.14.2.c zone 7 requests x multiplier | Input → AV-456 |  |  |
|  |  |  |  | Multiplier → AV-476 |  |  |
|  |  |  |  | Output → AV-523 |  |  |
| requests | 190 | Multiplication | 5.1.14.2.c zone 8 requests x multiplier | Input → AV-457 |  |  |
|  |  |  |  | Multiplier → AV-477 |  |  |
|  |  |  |  | Output → AV-524 |  |  |
| requests | — | Output | AHU total static pressure reset requests R (after multipliers) | In → AV-407 | | |
| requests | 200 | Addition | 5.1.14.2.c R = sum of weighted static pressure requests | Input 1 → AV-517 |  |  |
|  |  |  |  | Input 2 → AV-518 |  |  |
|  |  |  |  | Input 3 → AV-519 |  |  |
|  |  |  |  | Input 4 → AV-520 |  |  |
|  |  |  |  | Input 5 → AV-521 |  |  |
|  |  |  |  | Input 6 → AV-522 |  |  |
|  |  |  |  | Input 7 → AV-523 |  |  |
|  |  |  |  | Input 8 → AV-524 |  |  |
|  |  |  |  | Output → AV-407 |  |  |
| requests | — | Output | Request-Hours zone 1 static pressure | In → AV-525 | | |
| requests | 210 | Multiplication | 5.1.14.2.a.2 zone 1 requests x x/60 | Input → AV-450 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-526 |  |  |
| requests | 220 | Addition | zone 1 accumulator + step | Input 1 → AV-525 |  |  |
|  |  |  |  | Input 2 → AV-526 |  |  |
|  |  |  |  | Output → AV-527 |  |  |
| requests | 230 | Switch | 5.1.14.2.a.2/.5 zone 1 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-527 |  |  |
|  |  |  |  | Output → AV-525 |  |  |
| requests | 240 | Multiplication | zone 1 RH x 100 | Input → AV-525 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-528 |  |  |
| requests | 250 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-529 |  |  |
| requests | 260 | Division | 5.1.14.2.a.4 zone 1 Cum%-Request-Hours | Input → AV-528 |  |  |
|  |  |  |  | Divisor → AV-529 |  |  |
|  |  |  |  | Output → AV-530 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 1 static pressure | In → AV-531 | | |
| requests | 270 | Transfer | zone 1 Cum% out | Input → AV-530 |  |  |
|  |  |  |  | Output → AV-531 |  |  |
| requests | 280 | Within | zone 1 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-470 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-453 |  |  |
| requests | 290 | Within | zone 1 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-530 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-454 |  |  |
| requests | 300 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-455 |  |  |
| requests | 310 | And | 5.1.14.2.a.6 zone 1 static pressure Level 4 alarm | Input 1 → BV-453 | ✓ |  |
|  |  |  |  | Input 2 → BV-454 | ✓ |  |
|  |  |  |  | Input 3 → BV-455 | ✓ |  |
|  |  |  |  | Output → BV-456 |  |  |
| requests | — | Output | Request-Hours zone 2 static pressure | In → AV-532 | | |
| requests | 320 | Multiplication | 5.1.14.2.a.2 zone 2 requests x x/60 | Input → AV-451 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-533 |  |  |
| requests | 330 | Addition | zone 2 accumulator + step | Input 1 → AV-532 |  |  |
|  |  |  |  | Input 2 → AV-533 |  |  |
|  |  |  |  | Output → AV-534 |  |  |
| requests | 340 | Switch | 5.1.14.2.a.2/.5 zone 2 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-534 |  |  |
|  |  |  |  | Output → AV-532 |  |  |
| requests | 350 | Multiplication | zone 2 RH x 100 | Input → AV-532 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-535 |  |  |
| requests | 360 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-536 |  |  |
| requests | 370 | Division | 5.1.14.2.a.4 zone 2 Cum%-Request-Hours | Input → AV-535 |  |  |
|  |  |  |  | Divisor → AV-536 |  |  |
|  |  |  |  | Output → AV-537 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 2 static pressure | In → AV-538 | | |
| requests | 380 | Transfer | zone 2 Cum% out | Input → AV-537 |  |  |
|  |  |  |  | Output → AV-538 |  |  |
| requests | 390 | Within | zone 2 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-471 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-457 |  |  |
| requests | 400 | Within | zone 2 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-537 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-458 |  |  |
| requests | 410 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-459 |  |  |
| requests | 420 | And | 5.1.14.2.a.6 zone 2 static pressure Level 4 alarm | Input 1 → BV-457 | ✓ |  |
|  |  |  |  | Input 2 → BV-458 | ✓ |  |
|  |  |  |  | Input 3 → BV-459 | ✓ |  |
|  |  |  |  | Output → BV-460 |  |  |
| requests | — | Output | Request-Hours zone 3 static pressure | In → AV-539 | | |
| requests | 430 | Multiplication | 5.1.14.2.a.2 zone 3 requests x x/60 | Input → AV-452 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-540 |  |  |
| requests | 440 | Addition | zone 3 accumulator + step | Input 1 → AV-539 |  |  |
|  |  |  |  | Input 2 → AV-540 |  |  |
|  |  |  |  | Output → AV-541 |  |  |
| requests | 450 | Switch | 5.1.14.2.a.2/.5 zone 3 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-541 |  |  |
|  |  |  |  | Output → AV-539 |  |  |
| requests | 460 | Multiplication | zone 3 RH x 100 | Input → AV-539 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-542 |  |  |
| requests | 470 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-543 |  |  |
| requests | 480 | Division | 5.1.14.2.a.4 zone 3 Cum%-Request-Hours | Input → AV-542 |  |  |
|  |  |  |  | Divisor → AV-543 |  |  |
|  |  |  |  | Output → AV-544 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 3 static pressure | In → AV-545 | | |
| requests | 490 | Transfer | zone 3 Cum% out | Input → AV-544 |  |  |
|  |  |  |  | Output → AV-545 |  |  |
| requests | 500 | Within | zone 3 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-472 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-461 |  |  |
| requests | 510 | Within | zone 3 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-544 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-462 |  |  |
| requests | 520 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-463 |  |  |
| requests | 530 | And | 5.1.14.2.a.6 zone 3 static pressure Level 4 alarm | Input 1 → BV-461 | ✓ |  |
|  |  |  |  | Input 2 → BV-462 | ✓ |  |
|  |  |  |  | Input 3 → BV-463 | ✓ |  |
|  |  |  |  | Output → BV-464 |  |  |
| requests | — | Output | Request-Hours zone 4 static pressure | In → AV-546 | | |
| requests | 540 | Multiplication | 5.1.14.2.a.2 zone 4 requests x x/60 | Input → AV-453 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-547 |  |  |
| requests | 550 | Addition | zone 4 accumulator + step | Input 1 → AV-546 |  |  |
|  |  |  |  | Input 2 → AV-547 |  |  |
|  |  |  |  | Output → AV-548 |  |  |
| requests | 560 | Switch | 5.1.14.2.a.2/.5 zone 4 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-548 |  |  |
|  |  |  |  | Output → AV-546 |  |  |
| requests | 570 | Multiplication | zone 4 RH x 100 | Input → AV-546 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-549 |  |  |
| requests | 580 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-550 |  |  |
| requests | 590 | Division | 5.1.14.2.a.4 zone 4 Cum%-Request-Hours | Input → AV-549 |  |  |
|  |  |  |  | Divisor → AV-550 |  |  |
|  |  |  |  | Output → AV-551 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 4 static pressure | In → AV-552 | | |
| requests | 600 | Transfer | zone 4 Cum% out | Input → AV-551 |  |  |
|  |  |  |  | Output → AV-552 |  |  |
| requests | 610 | Within | zone 4 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-473 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-465 |  |  |
| requests | 620 | Within | zone 4 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-551 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-466 |  |  |
| requests | 630 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-467 |  |  |
| requests | 640 | And | 5.1.14.2.a.6 zone 4 static pressure Level 4 alarm | Input 1 → BV-465 | ✓ |  |
|  |  |  |  | Input 2 → BV-466 | ✓ |  |
|  |  |  |  | Input 3 → BV-467 | ✓ |  |
|  |  |  |  | Output → BV-468 |  |  |
| requests | — | Output | Request-Hours zone 5 static pressure | In → AV-553 | | |
| requests | 650 | Multiplication | 5.1.14.2.a.2 zone 5 requests x x/60 | Input → AV-454 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-554 |  |  |
| requests | 660 | Addition | zone 5 accumulator + step | Input 1 → AV-553 |  |  |
|  |  |  |  | Input 2 → AV-554 |  |  |
|  |  |  |  | Output → AV-555 |  |  |
| requests | 670 | Switch | 5.1.14.2.a.2/.5 zone 5 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-555 |  |  |
|  |  |  |  | Output → AV-553 |  |  |
| requests | 680 | Multiplication | zone 5 RH x 100 | Input → AV-553 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-556 |  |  |
| requests | 690 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-557 |  |  |
| requests | 700 | Division | 5.1.14.2.a.4 zone 5 Cum%-Request-Hours | Input → AV-556 |  |  |
|  |  |  |  | Divisor → AV-557 |  |  |
|  |  |  |  | Output → AV-558 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 5 static pressure | In → AV-559 | | |
| requests | 710 | Transfer | zone 5 Cum% out | Input → AV-558 |  |  |
|  |  |  |  | Output → AV-559 |  |  |
| requests | 720 | Within | zone 5 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-474 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-469 |  |  |
| requests | 730 | Within | zone 5 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-558 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-470 |  |  |
| requests | 740 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-471 |  |  |
| requests | 750 | And | 5.1.14.2.a.6 zone 5 static pressure Level 4 alarm | Input 1 → BV-469 | ✓ |  |
|  |  |  |  | Input 2 → BV-470 | ✓ |  |
|  |  |  |  | Input 3 → BV-471 | ✓ |  |
|  |  |  |  | Output → BV-472 |  |  |
| requests | — | Output | Request-Hours zone 6 static pressure | In → AV-560 | | |
| requests | 760 | Multiplication | 5.1.14.2.a.2 zone 6 requests x x/60 | Input → AV-455 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-561 |  |  |
| requests | 770 | Addition | zone 6 accumulator + step | Input 1 → AV-560 |  |  |
|  |  |  |  | Input 2 → AV-561 |  |  |
|  |  |  |  | Output → AV-562 |  |  |
| requests | 780 | Switch | 5.1.14.2.a.2/.5 zone 6 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-562 |  |  |
|  |  |  |  | Output → AV-560 |  |  |
| requests | 790 | Multiplication | zone 6 RH x 100 | Input → AV-560 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-563 |  |  |
| requests | 800 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-564 |  |  |
| requests | 810 | Division | 5.1.14.2.a.4 zone 6 Cum%-Request-Hours | Input → AV-563 |  |  |
|  |  |  |  | Divisor → AV-564 |  |  |
|  |  |  |  | Output → AV-565 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 6 static pressure | In → AV-566 | | |
| requests | 820 | Transfer | zone 6 Cum% out | Input → AV-565 |  |  |
|  |  |  |  | Output → AV-566 |  |  |
| requests | 830 | Within | zone 6 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-475 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-473 |  |  |
| requests | 840 | Within | zone 6 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-565 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-474 |  |  |
| requests | 850 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-475 |  |  |
| requests | 860 | And | 5.1.14.2.a.6 zone 6 static pressure Level 4 alarm | Input 1 → BV-473 | ✓ |  |
|  |  |  |  | Input 2 → BV-474 | ✓ |  |
|  |  |  |  | Input 3 → BV-475 | ✓ |  |
|  |  |  |  | Output → BV-476 |  |  |
| requests | — | Output | Request-Hours zone 7 static pressure | In → AV-567 | | |
| requests | 870 | Multiplication | 5.1.14.2.a.2 zone 7 requests x x/60 | Input → AV-456 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-568 |  |  |
| requests | 880 | Addition | zone 7 accumulator + step | Input 1 → AV-567 |  |  |
|  |  |  |  | Input 2 → AV-568 |  |  |
|  |  |  |  | Output → AV-569 |  |  |
| requests | 890 | Switch | 5.1.14.2.a.2/.5 zone 7 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-569 |  |  |
|  |  |  |  | Output → AV-567 |  |  |
| requests | 900 | Multiplication | zone 7 RH x 100 | Input → AV-567 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-570 |  |  |
| requests | 910 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-571 |  |  |
| requests | 920 | Division | 5.1.14.2.a.4 zone 7 Cum%-Request-Hours | Input → AV-570 |  |  |
|  |  |  |  | Divisor → AV-571 |  |  |
|  |  |  |  | Output → AV-572 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 7 static pressure | In → AV-573 | | |
| requests | 930 | Transfer | zone 7 Cum% out | Input → AV-572 |  |  |
|  |  |  |  | Output → AV-573 |  |  |
| requests | 940 | Within | zone 7 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-476 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-477 |  |  |
| requests | 950 | Within | zone 7 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-572 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-478 |  |  |
| requests | 960 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-479 |  |  |
| requests | 970 | And | 5.1.14.2.a.6 zone 7 static pressure Level 4 alarm | Input 1 → BV-477 | ✓ |  |
|  |  |  |  | Input 2 → BV-478 | ✓ |  |
|  |  |  |  | Input 3 → BV-479 | ✓ |  |
|  |  |  |  | Output → BV-480 |  |  |
| requests | — | Output | Request-Hours zone 8 static pressure | In → AV-574 | | |
| requests | 980 | Multiplication | 5.1.14.2.a.2 zone 8 requests x x/60 | Input → AV-457 |  |  |
|  |  |  |  | Multiplier → AV-513 |  |  |
|  |  |  |  | Output → AV-575 |  |  |
| requests | 990 | Addition | zone 8 accumulator + step | Input 1 → AV-574 |  |  |
|  |  |  |  | Input 2 → AV-575 |  |  |
|  |  |  |  | Output → AV-576 |  |  |
| requests | 1000 | Switch | 5.1.14.2.a.2/.5 zone 8 static pressure request-hours | Control → BV-452 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-576 |  |  |
|  |  |  |  | Output → AV-574 |  |  |
| requests | 1010 | Multiplication | zone 8 RH x 100 | Input → AV-574 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-577 |  |  |
| requests | 1020 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-578 |  |  |
| requests | 1030 | Division | 5.1.14.2.a.4 zone 8 Cum%-Request-Hours | Input → AV-577 |  |  |
|  |  |  |  | Divisor → AV-578 |  |  |
|  |  |  |  | Output → AV-579 |  |  |
| requests | — | Output | Cumulative %-Request-Hours zone 8 static pressure | In → AV-580 | | |
| requests | 1040 | Transfer | zone 8 Cum% out | Input → AV-579 |  |  |
|  |  |  |  | Output → AV-580 |  |  |
| requests | 1050 | Within | zone 8 multiplier > 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-477 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-481 |  |  |
| requests | 1060 | Within | zone 8 Cum% > threshold | High Limit → AV-508 |  |  |
|  |  |  |  | Input → AV-579 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-482 |  |  |
| requests | 1070 | Within | run-hours > threshold | High Limit → AV-509 |  |  |
|  |  |  |  | Input → AV-515 |  |  |
|  |  |  |  | Low Limit → -1 |  |  |
|  |  |  |  | Output → BV-483 |  |  |
| requests | 1080 | And | 5.1.14.2.a.6 zone 8 static pressure Level 4 alarm | Input 1 → BV-481 | ✓ |  |
|  |  |  |  | Input 2 → BV-482 | ✓ |  |
|  |  |  |  | Input 3 → BV-483 | ✓ |  |
|  |  |  |  | Output → BV-484 |  |  |
| requests | — | Output | Level 4 alarm: a zone drives static pressure requests (Cum%RH > 70) | In → BV-412 | | |
| requests | 1090 | Or | 5.1.14.2.a.6 any zone Level 4 alarm | Input 1 → BV-456 |  |  |
|  |  |  |  | Input 2 → BV-460 |  |  |
|  |  |  |  | Input 3 → BV-464 |  |  |
|  |  |  |  | Input 4 → BV-468 |  |  |
|  |  |  |  | Input 5 → BV-472 |  |  |
|  |  |  |  | Input 6 → BV-476 |  |  |
|  |  |  |  | Input 7 → BV-480 |  |  |
|  |  |  |  | Input 8 → BV-484 |  |  |
|  |  |  |  | Output → BV-412 |  |  |
| reset | — | Input | Max_DSP duct design maximum static pressure | Output → AV-420 | | |
| reset | — | Input | SP0 [sp] (Default Value - 120) | Output → AV-581 | | |
| reset | — | Input | SPmin [sp] (Default Value - 25) | Output → AV-582 | | |
| reset | — | Input | SPtrim [sp] (Default Value - -12) | Output → AV-583 | | |
| reset | — | Input | SPres [sp] (Default Value - 15) | Output → AV-584 | | |
| reset | — | Input | SPres-max [sp] (Default Value - 32) | Output → AV-585 | | |
| reset | — | Input | Td [sp] (Default Value - 600) | Output → AV-586 | | |
| reset | — | Input | T [sp] (Default Value - 120) | Output → AV-587 | | |
| reset | — | Input | I (ignored requests) [sp] (Default Value - 2) | Output → AV-588 | | |
| reset | — | Output | Commissioning flag: Max_DSP still equals the 250 Pa library placeholder | In → BV-485 | | |
| reset | 1100 | Within | 3.2.1.1 flag: Max_DSP not yet set for this project | High Limit → 250 |  |  |
|  |  |  |  | Input → AV-420 |  |  |
|  |  |  |  | Low Limit → 250 |  |  |
|  |  |  |  | Output → BV-485 |  |  |
| reset | — | Output | Duct static pressure setpoint | In → AV-403 | | |
| reset | 1110 | And | sp_device proven ON (5.1.6) | Input 1 → BV-406 |  |  |
|  |  |  |  | Input 2 → BV-407 |  |  |
|  |  |  |  | Output → BV-486 |  |  |
| reset | 1120 | DOM | sp_Td after start command | Delay (sec) → AV-586 |  |  |
|  |  |  |  | Input → BV-406 |  |  |
|  |  |  |  | Output → BV-487 |  |  |
| reset | 1130 | And | sp_T&R active | Input 1 → BV-486 |  |  |
|  |  |  |  | Input 2 → BV-487 |  |  |
|  |  |  |  | Output → BV-488 |  |  |
| reset | 1140 | And | sp_timer run gate | Input 1 → BV-489 | ✓ |  |
|  |  |  |  | Input 2 → BV-488 |  |  |
|  |  |  |  | Output → BV-490 |  |  |
| reset | 1150 | DOM | sp_T&R step timer -> pulse | Delay (sec) → AV-587 |  |  |
|  |  |  |  | Input → BV-490 |  |  |
|  |  |  |  | Output → BV-489 |  |  |
| reset | 1160 | Subtraction | sp_R - I | Input 1 → AV-407 |  |  |
|  |  |  |  | Input 2 → AV-588 |  |  |
|  |  |  |  | Output → AV-589 |  |  |
| reset | 1170 | Within | sp_R <= I -> trim | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-589 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-491 |  |  |
| reset | 1180 | HLL | sp_max(R-I,0) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-589 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-590 |  |  |
| reset | 1190 | Multiplication | sp_(R-I) x SPres | Input → AV-590 |  |  |
|  |  |  |  | Multiplier → AV-584 |  |  |
|  |  |  |  | Output → AV-591 |  |  |
| reset | 1200 | Within | sp_SPres >= 0 | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-584 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → BV-492 |  |  |
| reset | 1210 | HLL | sp_cap high side (SPres>0) | High Limit → AV-585 |  |  |
|  |  |  |  | Input → AV-591 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-592 |  |  |
| reset | 1220 | HLL | sp_cap low side (SPres<0) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-591 |  |  |
|  |  |  |  | Low Limit → AV-585 |  |  |
|  |  |  |  | Output → AV-593 |  |  |
| reset | 1230 | Switch | sp_response limited by SPres-max | Control → BV-492 |  |  |
|  |  |  |  | ON → AV-592 |  |  |
|  |  |  |  | OFF → AV-593 |  |  |
|  |  |  |  | Output → AV-594 |  |  |
| reset | 1240 | Switch | sp_step = trim if R<=I else response | Control → BV-491 |  |  |
|  |  |  |  | ON → AV-583 |  |  |
|  |  |  |  | OFF → AV-594 |  |  |
|  |  |  |  | Output → AV-595 |  |  |
| reset | 1250 | Multiplication | sp_step x pulse | Input → AV-595 |  |  |
|  |  |  |  | Multiplier → BV-489 |  |  |
|  |  |  |  | Output → AV-596 |  |  |
| reset | 1260 | Addition | sp_SP + step (self feedback) | Input 1 → AV-403 |  |  |
|  |  |  |  | Input 2 → AV-596 |  |  |
|  |  |  |  | Output → AV-597 |  |  |
| reset | 1270 | HLL | sp_clamp SPmin..SPmax | High Limit → AV-420 |  |  |
|  |  |  |  | Input → AV-597 |  |  |
|  |  |  |  | Low Limit → AV-582 |  |  |
|  |  |  |  | Output → AV-598 |  |  |
| reset | 1280 | And | sp_device ON and initialised | Input 1 → BV-406 |  |  |
|  |  |  |  | Input 2 → BV-493 |  |  |
|  |  |  |  | Output → BV-494 |  |  |
| reset | 1290 | Switch | sp_SP = reset value if device ON else SP0 | Control → BV-494 |  |  |
|  |  |  |  | ON → AV-598 |  |  |
|  |  |  |  | OFF → AV-581 |  |  |
|  |  |  |  | Output → AV-403 |  |  |
| reset | 1300 | Latch | sp_init latch (last): SP0 on the first scan after power-up | SET → 1 |  |  |
|  |  |  |  | RESET → 0 |  |  |
|  |  |  |  | Output → BV-493 |  |  |
| fan_loop | — | Input | Duct static pressure (DSP) | Output → AV-402 | | |
| fan_loop | — | Input | Supply airflow Vps (sum of VAV box airflow or AFMS) | Output → AV-401 | | |
| fan_loop | — | Input | Supply fan minimum speed (TAB) | Output → AV-421 | | |
| fan_loop | — | Input | Use second gain set at low load (1 = yes) (Default Value - 0) | Output → BV-495 | | |
| fan_loop | — | Input | Load indicator threshold (Vps) (Default Value - 1000) | Output → AV-599 | | |
| fan_loop | — | Input | Load indicator hysteresis (Default Value - 100) | Output → AV-600 | | |
| fan_loop | — | Input | Fan loop Kp gain set 1 (normal load) (Default Value - 0.2) | Output → AV-601 | | |
| fan_loop | — | Input | Fan loop Ki gain set 1 (normal load) (Default Value - 1.0) | Output → AV-602 | | |
| fan_loop | — | Input | Fan loop Kp gain set 2 (low load) (Default Value - 0.1) | Output → AV-603 | | |
| fan_loop | — | Input | Fan loop Ki gain set 2 (low load) (Default Value - 0.5) | Output → AV-604 | | |
| fan_loop | 1310 | Comparator | 5.16.1.3.a load above threshold (hysteresis) | Trigger DB → AV-600 |  |  |
|  |  |  |  | Plus Input → AV-401 |  |  |
|  |  |  |  | Minus Input → AV-599 |  |  |
|  |  |  |  | Reset DB → AV-600 |  |  |
|  |  |  |  | Output → BV-496 |  |  |
| fan_loop | 1320 | And | 5.16.1.3.a low-load gain set selected | Input 1 → BV-495 |  |  |
|  |  |  |  | Input 2 → BV-496 | ✓ |  |
|  |  |  |  | Output → BV-497 |  |  |
| fan_loop | 1330 | Switch | 5.16.1.3.a Kp by load | Control → BV-497 |  |  |
|  |  |  |  | ON → AV-603 |  |  |
|  |  |  |  | OFF → AV-601 |  |  |
|  |  |  |  | Output → AV-605 |  |  |
| fan_loop | 1340 | Switch | 5.16.1.3.a Ki by load | Control → BV-497 |  |  |
|  |  |  |  | ON → AV-604 |  |  |
|  |  |  |  | OFF → AV-602 |  |  |
|  |  |  |  | Output → AV-606 |  |  |
| fan_loop | 1350 | Switch | 5.1.2/5.1.3 loop enabled when fan proven (Ki=0 parks I at neutral) | Control → BV-407 |  |  |
|  |  |  |  | ON → AV-606 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-607 |  |  |
| fan_loop | 1360 | PID | 5.16.1.3.a fan PID (E = DSPsp - DSP), neutral I = -50 | Kp → AV-605 |  |  |
|  |  |  |  | Ki → AV-607 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-402 |  |  |
|  |  |  |  | FB → AV-403 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → -50 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-608 |  |  |
| fan_loop | 1370 | 2P-LC | PID 0..100 -> min..100 % | Input → AV-608 |  |  |
|  |  |  |  | OUT1 → AV-421 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-609 |  |  |
| fan_loop | 1380 | HLL | 5.1.4 neutral = minimum speed | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-609 |  |  |
|  |  |  |  | Low Limit → AV-421 |  |  |
|  |  |  |  | Output → AV-610 |  |  |
| fan_loop | 1390 | Switch | proven: PID, else minimum speed (start-up) | Control → BV-407 |  |  |
|  |  |  |  | ON → AV-610 |  |  |
|  |  |  |  | OFF → AV-421 |  |  |
|  |  |  |  | Output → AV-611 |  |  |
| fan_loop | — | Output | Supply fan speed command | In → AV-404 | | |
| fan_loop | 1400 | Switch | 5.16.1.3.a speed: 0 when not commanded, minimum speed until proven, PID when proven | Control → BV-406 |  |  |
|  |  |  |  | ON → AV-611 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-404 |  |  |

## 4. Expected results (reference test script; automated in tests/test_ahu_a.py)
| Step | Force | Expect |
|---|---|---|
| 1 | Informative Table 5.1.14.4 values, R = 1,2,3,4,6,3,0 at successive steps | SP = 110,100,115,145,182,197,187 Pa (printed p.46-47); first step one T after Td |
| 2 | 120 random steps with fractional multipliers | block graph equals ref_tr_step each step |
| 3 | R=20 then R=0 | SP walks to Max_DSP (250 Pa) then to SPmin (25 Pa) |
| 4 | fan off / DSP 0 / DSP 400 Pa | speed 0 / 100 % / TAB minimum (10 %) |
| 5 | request-hours: x=5 min pulses, duty patterns, 41 h and 400 h | accumulators = sum(R x 5/60); Cum%; Level 4 alarm only for zones above 70 % after 40 h; resets |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- Max_DSP (250 Pa), min fan speed (10 %) and all PID gains are project values, not standard values.
- Run-hours use the AHU mode (not each zone group's own mode) - see matrix 5.1.14.2.a.3.
- 5.1.9 output rate limit (25 %/min default) is not implemented.
- Self-feedback reads (T&R `SP + step`, accumulators, run-hours, T&R pulse gate, SAT-section comparators) are intentional one-scan lags; the validator reports them as warnings.
- DOM/DOB timing basis, Comparator boundary behaviour, PID STUP/Ki=0 behaviour: plugin gaps.md items 1, 9, 10 (UNCONFIRMED on hardware).
- Strict `>` tests that must not hold state at equality use Within (inclusive) negated instead of Comparator.
