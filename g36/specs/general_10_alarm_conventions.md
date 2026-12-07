# g36_alarm_conventions  - Alarm levels, latching, post-exit suppression, SystemOK and hierarchical suppression
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.12.1-5.1.12.5 (p.42-43), 5.1.19.1-5.1.19.7 (p.54-56)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_alarm_conventions`), 108 logic blocks, validator errors 0, warnings 18 (18 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Template exercising `alarm_channel()` once per level, an analog alarm with percent exit hysteresis, maintenance mode with its daily reminder, `system_ok()` and `hier_suppress()`. Other areas call the macros.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.12.1 | Four levels: Level exposed as parameter AV for the headend. |
| 5.1.12.3.a | Exit hysteresis: DOB 5 s (default). |
| 5.1.12.3.b | Analog alarms: `alarm_cmp_high/low` with an exit band of pct x threshold (default 0 %). |
| 5.1.12.4 | Latching default: Levels 1-2 latching (acknowledge BV), Levels 3-4 not. |
| 5.1.12.5 | Post-exit suppression defaults: L1 0, L2 5 min, L3 24 h, L4 7 d; the condition is blocked while the timer runs after the alarm exits. |
| 5.1.12.2 | Maintenance mode input suppresses every alarm but Level 1; a daily Level 3 reminder is raised for 15 min from the reminder time of day (08:00 default; the standard says 'a scheduled time'). |
| 5.1.19.2-.4 | SystemOK = proven ON AND achieving setpoint for 5 min (DOM 300 s) AND ready AND no inhibiting component alarm of Level 1-3 (per-alarm inhibit BV, default 1). |
| 5.1.19.5/.6 | Suppression flags from the sources' SystemOK: air-side (AHU, box) FALSE -> all; heating water FALSE -> low-temperature; cooling water / tower FALSE -> high-temperature; cascading as they are ORed. |
| 5.1.19.7 | Level 1, failure-to-start and failure-to-stop/hand alarms ignore the suppression input; suppression only stops ANNOUNCING (the logged output remains). |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-406 | IN (shared) | Time of day | h | 0 |  |
| AV-536 | IN | Analog value under alarm |  | 0 |  |
| BV-655 | IN | Equipment in maintenance mode |  | 0 |  |
| BV-656 | IN | AHU SystemOK |  | 1 |  |
| BV-657 | IN | Terminal unit SystemOK |  | 1 |  |
| BV-658 | IN | Hot-water plant SystemOK |  | 1 |  |
| BV-659 | IN | Chilled-water plant SystemOK |  | 1 |  |
| BV-666 | IN | Level 1 test condition |  | 0 |  |
| BV-667 | IN | Acknowledge alarm [l1] |  | 0 |  |
| BV-682 | IN | Level 2 test condition |  | 0 |  |
| BV-683 | IN | Acknowledge alarm [l2] |  | 0 |  |
| BV-699 | IN | Level 3 test condition |  | 0 |  |
| BV-700 | IN | Acknowledge alarm [l3] |  | 0 |  |
| BV-716 | IN | Level 4 test condition |  | 0 |  |
| BV-717 | IN | Acknowledge alarm [l4] |  | 0 |  |
| BV-734 | IN | Acknowledge alarm [an] |  | 0 |  |
| BV-754 | IN | Acknowledge alarm [mm] |  | 0 |  |
| BV-769 | IN | System proven ON |  | 0 |  |
| BV-770 | IN | System achieving setpoint |  | 0 |  |
| BV-771 | IN | System ready and able to serve its load |  | 1 |  |
| BV-772 | IN | Component alarm (Level 1-3) |  | 0 |  |
| AV-516 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l1] (Default Value - 1) |  | 1 |  |
| AV-517 | PAR | Alarm entry delay [l1] (Default Value - 0 s) | s | 0 |  |
| AV-518 | PAR | Alarm exit hysteresis time [l1] (Default Value - 5 s) | s | 5 |  |
| AV-519 | PAR | Alarm post-exit suppression period [l1] (Default Value - 0 min) | min | 0 |  |
| AV-521 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l2] (Default Value - 2) |  | 2 |  |
| AV-522 | PAR | Alarm entry delay [l2] (Default Value - 0 s) | s | 0 |  |
| AV-523 | PAR | Alarm exit hysteresis time [l2] (Default Value - 5 s) | s | 5 |  |
| AV-524 | PAR | Alarm post-exit suppression period [l2] (Default Value - 5 min) | min | 5 |  |
| AV-526 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l3] (Default Value - 3) |  | 3 |  |
| AV-527 | PAR | Alarm entry delay [l3] (Default Value - 0 s) | s | 0 |  |
| AV-528 | PAR | Alarm exit hysteresis time [l3] (Default Value - 5 s) | s | 5 |  |
| AV-529 | PAR | Alarm post-exit suppression period [l3] (Default Value - 1440 min) | min | 1440 |  |
| AV-531 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l4] (Default Value - 4) |  | 4 |  |
| AV-532 | PAR | Alarm entry delay [l4] (Default Value - 0 s) | s | 0 |  |
| AV-533 | PAR | Alarm exit hysteresis time [l4] (Default Value - 5 s) | s | 5 |  |
| AV-534 | PAR | Alarm post-exit suppression period [l4] (Default Value - 10080 min) | min | 10080 |  |
| AV-537 | PAR | High alarm threshold (Default Value - 100) |  | 100 |  |
| AV-538 | PAR | Exit hysteresis, percent of limit (Default Value - 0 %) | % | 0 |  |
| AV-543 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [an] (Default Value - 4) |  | 4 |  |
| AV-544 | PAR | Alarm entry delay [an] (Default Value - 0 s) | s | 0 |  |
| AV-545 | PAR | Alarm exit hysteresis time [an] (Default Value - 5 s) | s | 5 |  |
| AV-546 | PAR | Alarm post-exit suppression period [an] (Default Value - 10080 min) | min | 10080 |  |
| AV-548 | PAR | Maintenance-mode reminder time of day (Default Value - 8.0 h) | h | 8.0 |  |
| AV-549 | PAR | Maintenance-mode reminder duration (Default Value - 0.25 h) | h | 0.25 |  |
| AV-551 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [mm] (Default Value - 3) |  | 3 |  |
| AV-552 | PAR | Alarm entry delay [mm] (Default Value - 0 s) | s | 0 |  |
| AV-553 | PAR | Alarm exit hysteresis time [mm] (Default Value - 5 s) | s | 5 |  |
| AV-554 | PAR | Alarm post-exit suppression period [mm] (Default Value - 0 min) | min | 0 |  |
| AV-556 | PAR | SystemOK setpoint-achieved time [so] (Default Value - 300 s) | s | 300 |  |
| BV-668 | PAR | Alarm latching (1 = needs acknowledgment) [l1] (Default Value - 1) |  | 1 |  |
| BV-684 | PAR | Alarm latching (1 = needs acknowledgment) [l2] (Default Value - 1) |  | 1 |  |
| BV-701 | PAR | Alarm latching (1 = needs acknowledgment) [l3] (Default Value - 0) |  | 0 |  |
| BV-718 | PAR | Alarm latching (1 = needs acknowledgment) [l4] (Default Value - 0) |  | 0 |  |
| BV-735 | PAR | Alarm latching (1 = needs acknowledgment) [an] (Default Value - 0) |  | 0 |  |
| BV-755 | PAR | Alarm latching (1 = needs acknowledgment) [mm] (Default Value - 0) |  | 0 |  |
| BV-774 | PAR | Component alarm 1 inhibits SystemOK [so] (Default Value - 1) |  | 1 |  |
| BV-663 | OUT | Suppress all load alarms (air-side not OK) |  |  |  |
| BV-664 | OUT | Suppress high-temperature alarms |  |  |  |
| BV-665 | OUT | Suppress low-temperature alarms |  |  |  |
| BV-680 | OUT | Level 1 test alarm (announced) |  |  |  |
| BV-681 | OUT | Level 1 test alarm (logged, including suppressed) |  |  |  |
| BV-697 | OUT | Level 2 test alarm (announced) |  |  |  |
| BV-698 | OUT | Level 2 test alarm (logged, including suppressed) |  |  |  |
| BV-714 | OUT | Level 3 test alarm (announced) |  |  |  |
| BV-715 | OUT | Level 3 test alarm (logged, including suppressed) |  |  |  |
| BV-731 | OUT | Level 4 test alarm (announced) |  |  |  |
| BV-732 | OUT | Level 4 test alarm (logged, including suppressed) |  |  |  |
| BV-748 | OUT | Analog high alarm (announced) |  |  |  |
| BV-749 | OUT | Analog high alarm (logged, including suppressed) |  |  |  |
| BV-767 | OUT | Maintenance mode reminder alarm (announced) |  |  |  |
| BV-768 | OUT | Maintenance mode reminder alarm (logged, including suppressed) |  |  |  |
| BV-777 | OUT | SystemOK of this system |  |  |  |
| AV-520 | scratch | l1_post-exit period s |  |  |  |
| AV-525 | scratch | l2_post-exit period s |  |  |  |
| AV-530 | scratch | l3_post-exit period s |  |  |  |
| AV-535 | scratch | l4_post-exit period s |  |  |  |
| AV-539 | scratch | -x |  |  |  |
| AV-540 | scratch | an_|thr| |  |  |  |
| AV-541 | scratch | an_pct/100 |  |  |  |
| AV-542 | scratch | an_exit band |  |  |  |
| AV-547 | scratch | an_post-exit period s |  |  |  |
| AV-550 | scratch | mm_reminder end |  |  |  |
| AV-555 | scratch | mm_post-exit period s |  |  |  |
| BV-660 | scratch | hs_air-side not OK -> suppress all |  |  |  |
| BV-661 | scratch | hs_suppress high-temperature alarms |  |  |  |
| BV-662 | scratch | hs_suppress low-temperature alarms |  |  |  |
| BV-669 | scratch | l1_alarm state (self feedback) |  |  |  |
| BV-670 | scratch | l1_post-exit suppression timer |  |  |  |
| BV-671 | scratch | l1_in post-exit suppression |  |  |  |
| BV-672 | scratch | l1_condition gated |  |  |  |
| BV-673 | scratch | l1_entry delay |  |  |  |
| BV-674 | scratch | l1_exit hysteresis |  |  |  |
| BV-675 | scratch | l1_acknowledged while active (self feedback) |  |  |  |
| BV-676 | scratch | l1_ack now or earlier |  |  |  |
| BV-677 | scratch | l1_acknowledged and cleared |  |  |  |
| BV-678 | scratch | l1_latched alarm |  |  |  |
| BV-679 | scratch | l1_ack while active |  |  |  |
| BV-685 | scratch | l2_alarm state (self feedback) |  |  |  |
| BV-686 | scratch | l2_post-exit suppression timer |  |  |  |
| BV-687 | scratch | l2_in post-exit suppression |  |  |  |
| BV-688 | scratch | l2_condition gated |  |  |  |
| BV-689 | scratch | l2_entry delay |  |  |  |
| BV-690 | scratch | l2_exit hysteresis |  |  |  |
| BV-691 | scratch | l2_acknowledged while active (self feedback) |  |  |  |
| BV-692 | scratch | l2_ack now or earlier |  |  |  |
| BV-693 | scratch | l2_acknowledged and cleared |  |  |  |
| BV-694 | scratch | l2_latched alarm |  |  |  |
| BV-695 | scratch | l2_ack while active |  |  |  |
| BV-696 | scratch | l2_alarm announced |  |  |  |
| BV-702 | scratch | l3_alarm state (self feedback) |  |  |  |
| BV-703 | scratch | l3_post-exit suppression timer |  |  |  |
| BV-704 | scratch | l3_in post-exit suppression |  |  |  |
| BV-705 | scratch | l3_condition gated |  |  |  |
| BV-706 | scratch | l3_entry delay |  |  |  |
| BV-707 | scratch | l3_exit hysteresis |  |  |  |
| BV-708 | scratch | l3_acknowledged while active (self feedback) |  |  |  |
| BV-709 | scratch | l3_ack now or earlier |  |  |  |
| BV-710 | scratch | l3_acknowledged and cleared |  |  |  |
| BV-711 | scratch | l3_latched alarm |  |  |  |
| BV-712 | scratch | l3_ack while active |  |  |  |
| BV-713 | scratch | l3_alarm announced |  |  |  |
| BV-719 | scratch | l4_alarm state (self feedback) |  |  |  |
| BV-720 | scratch | l4_post-exit suppression timer |  |  |  |
| BV-721 | scratch | l4_in post-exit suppression |  |  |  |
| BV-722 | scratch | l4_condition gated |  |  |  |
| BV-723 | scratch | l4_entry delay |  |  |  |
| BV-724 | scratch | l4_exit hysteresis |  |  |  |
| BV-725 | scratch | l4_acknowledged while active (self feedback) |  |  |  |
| BV-726 | scratch | l4_ack now or earlier |  |  |  |
| BV-727 | scratch | l4_acknowledged and cleared |  |  |  |
| BV-728 | scratch | l4_latched alarm |  |  |  |
| BV-729 | scratch | l4_ack while active |  |  |  |
| BV-730 | scratch | l4_alarm announced |  |  |  |
| BV-733 | scratch | high alarm |  |  |  |
| BV-736 | scratch | an_alarm state (self feedback) |  |  |  |
| BV-737 | scratch | an_post-exit suppression timer |  |  |  |
| BV-738 | scratch | an_in post-exit suppression |  |  |  |
| BV-739 | scratch | an_condition gated |  |  |  |
| BV-740 | scratch | an_entry delay |  |  |  |
| BV-741 | scratch | an_exit hysteresis |  |  |  |
| BV-742 | scratch | an_acknowledged while active (self feedback) |  |  |  |
| BV-743 | scratch | an_ack now or earlier |  |  |  |
| BV-744 | scratch | an_acknowledged and cleared |  |  |  |
| BV-745 | scratch | an_latched alarm |  |  |  |
| BV-746 | scratch | an_ack while active |  |  |  |
| BV-747 | scratch | an_alarm announced |  |  |  |
| BV-750 | scratch | mm_tod >= reminder time |  |  |  |
| BV-751 | scratch | x >= y |  |  |  |
| BV-752 | scratch | mm_tod < reminder end |  |  |  |
| BV-753 | scratch | mm_maintenance reminder condition |  |  |  |
| BV-756 | scratch | mm_alarm state (self feedback) |  |  |  |
| BV-757 | scratch | mm_post-exit suppression timer |  |  |  |
| BV-758 | scratch | mm_in post-exit suppression |  |  |  |
| BV-759 | scratch | mm_condition gated |  |  |  |
| BV-760 | scratch | mm_entry delay |  |  |  |
| BV-761 | scratch | mm_exit hysteresis |  |  |  |
| BV-762 | scratch | mm_acknowledged while active (self feedback) |  |  |  |
| BV-763 | scratch | mm_ack now or earlier |  |  |  |
| BV-764 | scratch | mm_acknowledged and cleared |  |  |  |
| BV-765 | scratch | mm_latched alarm |  |  |  |
| BV-766 | scratch | mm_ack while active |  |  |  |
| BV-773 | scratch | so_achieving setpoint >= 5 min |  |  |  |
| BV-775 | scratch | so_alarm 1 inhibiting |  |  |  |
| BV-776 | scratch | so_SystemOK |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-1080 | 108 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Equipment in maintenance mode | Output → BV-655 | | |
| main | — | Input | Time of day | Output → AV-406 | | |
| main | — | Input | AHU SystemOK | Output → BV-656 | | |
| main | — | Input | Terminal unit SystemOK | Output → BV-657 | | |
| main | — | Input | Hot-water plant SystemOK | Output → BV-658 | | |
| main | — | Input | Chilled-water plant SystemOK | Output → BV-659 | | |
| main | 10 | Or | hs_air-side not OK -> suppress all | Input 1 → BV-656 | ✓ |  |
|  |  |  |  | Input 2 → BV-657 | ✓ |  |
|  |  |  |  | Output → BV-660 |  |  |
| main | 20 | Or | hs_suppress high-temperature alarms | Input 1 → BV-660 |  |  |
|  |  |  |  | Input 2 → BV-659 | ✓ |  |
|  |  |  |  | Output → BV-661 |  |  |
| main | 30 | Or | hs_suppress low-temperature alarms | Input 1 → BV-660 |  |  |
|  |  |  |  | Input 2 → BV-658 | ✓ |  |
|  |  |  |  | Output → BV-662 |  |  |
| main | — | Output | Suppress all load alarms (air-side not OK) | In → BV-663 | | |
| main | 40 | Transfer | sup_all | Input → BV-660 |  |  |
|  |  |  |  | Output → BV-663 |  |  |
| main | — | Output | Suppress high-temperature alarms | In → BV-664 | | |
| main | 50 | Transfer | sup_high | Input → BV-661 |  |  |
|  |  |  |  | Output → BV-664 |  |  |
| main | — | Output | Suppress low-temperature alarms | In → BV-665 | | |
| main | 60 | Transfer | sup_low | Input → BV-662 |  |  |
|  |  |  |  | Output → BV-665 |  |  |
| main | — | Input | Level 1 test condition | Output → BV-666 | | |
| main | — | Input | Acknowledge alarm [l1] | Output → BV-667 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l1] (Default Value - 1) | Output → AV-516 | | |
| main | — | Input | Alarm entry delay [l1] (Default Value - 0) | Output → AV-517 | | |
| main | — | Input | Alarm exit hysteresis time [l1] (Default Value - 5) | Output → AV-518 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [l1] (Default Value - 1) | Output → BV-668 | | |
| main | — | Input | Alarm post-exit suppression period [l1] (Default Value - 0) | Output → AV-519 | | |
| main | 70 | Multiplication | l1_post-exit period s | Input → AV-519 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-520 |  |  |
| main | 80 | DOB | l1_post-exit suppression timer | Delay (sec) → AV-520 |  |  |
|  |  |  |  | Input → BV-669 |  |  |
|  |  |  |  | Output → BV-670 |  |  |
| main | 90 | And | l1_in post-exit suppression | Input 1 → BV-670 |  |  |
|  |  |  |  | Input 2 → BV-669 | ✓ |  |
|  |  |  |  | Output → BV-671 |  |  |
| main | 100 | And | l1_condition gated | Input 1 → BV-666 |  |  |
|  |  |  |  | Input 2 → BV-671 | ✓ |  |
|  |  |  |  | Output → BV-672 |  |  |
| main | 110 | DOM | l1_entry delay | Delay (sec) → AV-517 |  |  |
|  |  |  |  | Input → BV-672 |  |  |
|  |  |  |  | Output → BV-673 |  |  |
| main | 120 | DOB | l1_exit hysteresis | Delay (sec) → AV-518 |  |  |
|  |  |  |  | Input → BV-673 |  |  |
|  |  |  |  | Output → BV-674 |  |  |
| main | 130 | Or | l1_ack now or earlier | Input 1 → BV-667 |  |  |
|  |  |  |  | Input 2 → BV-675 |  |  |
|  |  |  |  | Output → BV-676 |  |  |
| main | 140 | And | l1_acknowledged and cleared | Input 1 → BV-676 |  |  |
|  |  |  |  | Input 2 → BV-674 | ✓ |  |
|  |  |  |  | Output → BV-677 |  |  |
| main | 150 | Latch | l1_latched alarm | SET → BV-674 |  |  |
|  |  |  |  | RESET → BV-677 |  |  |
|  |  |  |  | Output → BV-678 |  |  |
| main | 160 | And | l1_ack while active | Input 1 → BV-667 |  |  |
|  |  |  |  | Input 2 → BV-674 |  |  |
|  |  |  |  | Output → BV-679 |  |  |
| main | 170 | Latch | l1_ack memory | SET → BV-679 |  |  |
|  |  |  |  | RESET → BV-678 | ✓ |  |
|  |  |  |  | Output → BV-675 |  |  |
| main | 180 | Switch | l1_alarm logged state | Control → BV-668 |  |  |
|  |  |  |  | ON → BV-678 |  |  |
|  |  |  |  | OFF → BV-674 |  |  |
|  |  |  |  | Output → BV-669 |  |  |
| main | — | Output | Level 1 test alarm (announced) | In → BV-680 | | |
| main | 190 | Transfer | l1_announced out | Input → BV-669 |  |  |
|  |  |  |  | Output → BV-680 |  |  |
| main | — | Output | Level 1 test alarm (logged, including suppressed) | In → BV-681 | | |
| main | 200 | Transfer | l1_logged out | Input → BV-669 |  |  |
|  |  |  |  | Output → BV-681 |  |  |
| main | — | Input | Level 2 test condition | Output → BV-682 | | |
| main | — | Input | Acknowledge alarm [l2] | Output → BV-683 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l2] (Default Value - 2) | Output → AV-521 | | |
| main | — | Input | Alarm entry delay [l2] (Default Value - 0) | Output → AV-522 | | |
| main | — | Input | Alarm exit hysteresis time [l2] (Default Value - 5) | Output → AV-523 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [l2] (Default Value - 1) | Output → BV-684 | | |
| main | — | Input | Alarm post-exit suppression period [l2] (Default Value - 5) | Output → AV-524 | | |
| main | 210 | Multiplication | l2_post-exit period s | Input → AV-524 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-525 |  |  |
| main | 220 | DOB | l2_post-exit suppression timer | Delay (sec) → AV-525 |  |  |
|  |  |  |  | Input → BV-685 |  |  |
|  |  |  |  | Output → BV-686 |  |  |
| main | 230 | And | l2_in post-exit suppression | Input 1 → BV-686 |  |  |
|  |  |  |  | Input 2 → BV-685 | ✓ |  |
|  |  |  |  | Output → BV-687 |  |  |
| main | 240 | And | l2_condition gated | Input 1 → BV-682 |  |  |
|  |  |  |  | Input 2 → BV-687 | ✓ |  |
|  |  |  |  | Output → BV-688 |  |  |
| main | 250 | DOM | l2_entry delay | Delay (sec) → AV-522 |  |  |
|  |  |  |  | Input → BV-688 |  |  |
|  |  |  |  | Output → BV-689 |  |  |
| main | 260 | DOB | l2_exit hysteresis | Delay (sec) → AV-523 |  |  |
|  |  |  |  | Input → BV-689 |  |  |
|  |  |  |  | Output → BV-690 |  |  |
| main | 270 | Or | l2_ack now or earlier | Input 1 → BV-683 |  |  |
|  |  |  |  | Input 2 → BV-691 |  |  |
|  |  |  |  | Output → BV-692 |  |  |
| main | 280 | And | l2_acknowledged and cleared | Input 1 → BV-692 |  |  |
|  |  |  |  | Input 2 → BV-690 | ✓ |  |
|  |  |  |  | Output → BV-693 |  |  |
| main | 290 | Latch | l2_latched alarm | SET → BV-690 |  |  |
|  |  |  |  | RESET → BV-693 |  |  |
|  |  |  |  | Output → BV-694 |  |  |
| main | 300 | And | l2_ack while active | Input 1 → BV-683 |  |  |
|  |  |  |  | Input 2 → BV-690 |  |  |
|  |  |  |  | Output → BV-695 |  |  |
| main | 310 | Latch | l2_ack memory | SET → BV-695 |  |  |
|  |  |  |  | RESET → BV-694 | ✓ |  |
|  |  |  |  | Output → BV-691 |  |  |
| main | 320 | Switch | l2_alarm logged state | Control → BV-684 |  |  |
|  |  |  |  | ON → BV-694 |  |  |
|  |  |  |  | OFF → BV-690 |  |  |
|  |  |  |  | Output → BV-685 |  |  |
| main | 330 | And | l2_alarm announced | Input 1 → BV-685 |  |  |
|  |  |  |  | Input 2 → BV-660 | ✓ |  |
|  |  |  |  | Input 3 → BV-655 | ✓ |  |
|  |  |  |  | Output → BV-696 |  |  |
| main | — | Output | Level 2 test alarm (announced) | In → BV-697 | | |
| main | 340 | Transfer | l2_announced out | Input → BV-696 |  |  |
|  |  |  |  | Output → BV-697 |  |  |
| main | — | Output | Level 2 test alarm (logged, including suppressed) | In → BV-698 | | |
| main | 350 | Transfer | l2_logged out | Input → BV-685 |  |  |
|  |  |  |  | Output → BV-698 |  |  |
| main | — | Input | Level 3 test condition | Output → BV-699 | | |
| main | — | Input | Acknowledge alarm [l3] | Output → BV-700 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l3] (Default Value - 3) | Output → AV-526 | | |
| main | — | Input | Alarm entry delay [l3] (Default Value - 0) | Output → AV-527 | | |
| main | — | Input | Alarm exit hysteresis time [l3] (Default Value - 5) | Output → AV-528 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [l3] (Default Value - 0) | Output → BV-701 | | |
| main | — | Input | Alarm post-exit suppression period [l3] (Default Value - 1440) | Output → AV-529 | | |
| main | 360 | Multiplication | l3_post-exit period s | Input → AV-529 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-530 |  |  |
| main | 370 | DOB | l3_post-exit suppression timer | Delay (sec) → AV-530 |  |  |
|  |  |  |  | Input → BV-702 |  |  |
|  |  |  |  | Output → BV-703 |  |  |
| main | 380 | And | l3_in post-exit suppression | Input 1 → BV-703 |  |  |
|  |  |  |  | Input 2 → BV-702 | ✓ |  |
|  |  |  |  | Output → BV-704 |  |  |
| main | 390 | And | l3_condition gated | Input 1 → BV-699 |  |  |
|  |  |  |  | Input 2 → BV-704 | ✓ |  |
|  |  |  |  | Output → BV-705 |  |  |
| main | 400 | DOM | l3_entry delay | Delay (sec) → AV-527 |  |  |
|  |  |  |  | Input → BV-705 |  |  |
|  |  |  |  | Output → BV-706 |  |  |
| main | 410 | DOB | l3_exit hysteresis | Delay (sec) → AV-528 |  |  |
|  |  |  |  | Input → BV-706 |  |  |
|  |  |  |  | Output → BV-707 |  |  |
| main | 420 | Or | l3_ack now or earlier | Input 1 → BV-700 |  |  |
|  |  |  |  | Input 2 → BV-708 |  |  |
|  |  |  |  | Output → BV-709 |  |  |
| main | 430 | And | l3_acknowledged and cleared | Input 1 → BV-709 |  |  |
|  |  |  |  | Input 2 → BV-707 | ✓ |  |
|  |  |  |  | Output → BV-710 |  |  |
| main | 440 | Latch | l3_latched alarm | SET → BV-707 |  |  |
|  |  |  |  | RESET → BV-710 |  |  |
|  |  |  |  | Output → BV-711 |  |  |
| main | 450 | And | l3_ack while active | Input 1 → BV-700 |  |  |
|  |  |  |  | Input 2 → BV-707 |  |  |
|  |  |  |  | Output → BV-712 |  |  |
| main | 460 | Latch | l3_ack memory | SET → BV-712 |  |  |
|  |  |  |  | RESET → BV-711 | ✓ |  |
|  |  |  |  | Output → BV-708 |  |  |
| main | 470 | Switch | l3_alarm logged state | Control → BV-701 |  |  |
|  |  |  |  | ON → BV-711 |  |  |
|  |  |  |  | OFF → BV-707 |  |  |
|  |  |  |  | Output → BV-702 |  |  |
| main | 480 | And | l3_alarm announced | Input 1 → BV-702 |  |  |
|  |  |  |  | Input 2 → BV-660 | ✓ |  |
|  |  |  |  | Input 3 → BV-655 | ✓ |  |
|  |  |  |  | Output → BV-713 |  |  |
| main | — | Output | Level 3 test alarm (announced) | In → BV-714 | | |
| main | 490 | Transfer | l3_announced out | Input → BV-713 |  |  |
|  |  |  |  | Output → BV-714 |  |  |
| main | — | Output | Level 3 test alarm (logged, including suppressed) | In → BV-715 | | |
| main | 500 | Transfer | l3_logged out | Input → BV-702 |  |  |
|  |  |  |  | Output → BV-715 |  |  |
| main | — | Input | Level 4 test condition | Output → BV-716 | | |
| main | — | Input | Acknowledge alarm [l4] | Output → BV-717 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [l4] (Default Value - 4) | Output → AV-531 | | |
| main | — | Input | Alarm entry delay [l4] (Default Value - 0) | Output → AV-532 | | |
| main | — | Input | Alarm exit hysteresis time [l4] (Default Value - 5) | Output → AV-533 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [l4] (Default Value - 0) | Output → BV-718 | | |
| main | — | Input | Alarm post-exit suppression period [l4] (Default Value - 10080) | Output → AV-534 | | |
| main | 510 | Multiplication | l4_post-exit period s | Input → AV-534 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-535 |  |  |
| main | 520 | DOB | l4_post-exit suppression timer | Delay (sec) → AV-535 |  |  |
|  |  |  |  | Input → BV-719 |  |  |
|  |  |  |  | Output → BV-720 |  |  |
| main | 530 | And | l4_in post-exit suppression | Input 1 → BV-720 |  |  |
|  |  |  |  | Input 2 → BV-719 | ✓ |  |
|  |  |  |  | Output → BV-721 |  |  |
| main | 540 | And | l4_condition gated | Input 1 → BV-716 |  |  |
|  |  |  |  | Input 2 → BV-721 | ✓ |  |
|  |  |  |  | Output → BV-722 |  |  |
| main | 550 | DOM | l4_entry delay | Delay (sec) → AV-532 |  |  |
|  |  |  |  | Input → BV-722 |  |  |
|  |  |  |  | Output → BV-723 |  |  |
| main | 560 | DOB | l4_exit hysteresis | Delay (sec) → AV-533 |  |  |
|  |  |  |  | Input → BV-723 |  |  |
|  |  |  |  | Output → BV-724 |  |  |
| main | 570 | Or | l4_ack now or earlier | Input 1 → BV-717 |  |  |
|  |  |  |  | Input 2 → BV-725 |  |  |
|  |  |  |  | Output → BV-726 |  |  |
| main | 580 | And | l4_acknowledged and cleared | Input 1 → BV-726 |  |  |
|  |  |  |  | Input 2 → BV-724 | ✓ |  |
|  |  |  |  | Output → BV-727 |  |  |
| main | 590 | Latch | l4_latched alarm | SET → BV-724 |  |  |
|  |  |  |  | RESET → BV-727 |  |  |
|  |  |  |  | Output → BV-728 |  |  |
| main | 600 | And | l4_ack while active | Input 1 → BV-717 |  |  |
|  |  |  |  | Input 2 → BV-724 |  |  |
|  |  |  |  | Output → BV-729 |  |  |
| main | 610 | Latch | l4_ack memory | SET → BV-729 |  |  |
|  |  |  |  | RESET → BV-728 | ✓ |  |
|  |  |  |  | Output → BV-725 |  |  |
| main | 620 | Switch | l4_alarm logged state | Control → BV-718 |  |  |
|  |  |  |  | ON → BV-728 |  |  |
|  |  |  |  | OFF → BV-724 |  |  |
|  |  |  |  | Output → BV-719 |  |  |
| main | 630 | And | l4_alarm announced | Input 1 → BV-719 |  |  |
|  |  |  |  | Input 2 → BV-660 | ✓ |  |
|  |  |  |  | Input 3 → BV-655 | ✓ |  |
|  |  |  |  | Output → BV-730 |  |  |
| main | — | Output | Level 4 test alarm (announced) | In → BV-731 | | |
| main | 640 | Transfer | l4_announced out | Input → BV-730 |  |  |
|  |  |  |  | Output → BV-731 |  |  |
| main | — | Output | Level 4 test alarm (logged, including suppressed) | In → BV-732 | | |
| main | 650 | Transfer | l4_logged out | Input → BV-719 |  |  |
|  |  |  |  | Output → BV-732 |  |  |
| main | — | Input | Analog value under alarm | Output → AV-536 | | |
| main | — | Input | High alarm threshold (Default Value - 100) | Output → AV-537 | | |
| main | — | Input | Exit hysteresis, percent of limit (Default Value - 0) | Output → AV-538 | | |
| main | 660 | Multiplication | -x | Input → AV-537 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-539 |  |  |
| main | 670 | HLL | an_|thr| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-537 |  |  |
|  |  |  |  | Low Limit → AV-539 |  |  |
|  |  |  |  | Output → AV-540 |  |  |
| main | 680 | Division | an_pct/100 | Input → AV-538 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-541 |  |  |
| main | 690 | Multiplication | an_exit band | Input → AV-540 |  |  |
|  |  |  |  | Multiplier → AV-541 |  |  |
|  |  |  |  | Output → AV-542 |  |  |
| main | 700 | Comparator | high alarm | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-536 |  |  |
|  |  |  |  | Minus Input → AV-537 |  |  |
|  |  |  |  | Reset DB → AV-542 |  |  |
|  |  |  |  | Output → BV-733 |  |  |
| main | — | Input | Acknowledge alarm [an] | Output → BV-734 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [an] (Default Value - 4) | Output → AV-543 | | |
| main | — | Input | Alarm entry delay [an] (Default Value - 0) | Output → AV-544 | | |
| main | — | Input | Alarm exit hysteresis time [an] (Default Value - 5) | Output → AV-545 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [an] (Default Value - 0) | Output → BV-735 | | |
| main | — | Input | Alarm post-exit suppression period [an] (Default Value - 10080) | Output → AV-546 | | |
| main | 710 | Multiplication | an_post-exit period s | Input → AV-546 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-547 |  |  |
| main | 720 | DOB | an_post-exit suppression timer | Delay (sec) → AV-547 |  |  |
|  |  |  |  | Input → BV-736 |  |  |
|  |  |  |  | Output → BV-737 |  |  |
| main | 730 | And | an_in post-exit suppression | Input 1 → BV-737 |  |  |
|  |  |  |  | Input 2 → BV-736 | ✓ |  |
|  |  |  |  | Output → BV-738 |  |  |
| main | 740 | And | an_condition gated | Input 1 → BV-733 |  |  |
|  |  |  |  | Input 2 → BV-738 | ✓ |  |
|  |  |  |  | Output → BV-739 |  |  |
| main | 750 | DOM | an_entry delay | Delay (sec) → AV-544 |  |  |
|  |  |  |  | Input → BV-739 |  |  |
|  |  |  |  | Output → BV-740 |  |  |
| main | 760 | DOB | an_exit hysteresis | Delay (sec) → AV-545 |  |  |
|  |  |  |  | Input → BV-740 |  |  |
|  |  |  |  | Output → BV-741 |  |  |
| main | 770 | Or | an_ack now or earlier | Input 1 → BV-734 |  |  |
|  |  |  |  | Input 2 → BV-742 |  |  |
|  |  |  |  | Output → BV-743 |  |  |
| main | 780 | And | an_acknowledged and cleared | Input 1 → BV-743 |  |  |
|  |  |  |  | Input 2 → BV-741 | ✓ |  |
|  |  |  |  | Output → BV-744 |  |  |
| main | 790 | Latch | an_latched alarm | SET → BV-741 |  |  |
|  |  |  |  | RESET → BV-744 |  |  |
|  |  |  |  | Output → BV-745 |  |  |
| main | 800 | And | an_ack while active | Input 1 → BV-734 |  |  |
|  |  |  |  | Input 2 → BV-741 |  |  |
|  |  |  |  | Output → BV-746 |  |  |
| main | 810 | Latch | an_ack memory | SET → BV-746 |  |  |
|  |  |  |  | RESET → BV-745 | ✓ |  |
|  |  |  |  | Output → BV-742 |  |  |
| main | 820 | Switch | an_alarm logged state | Control → BV-735 |  |  |
|  |  |  |  | ON → BV-745 |  |  |
|  |  |  |  | OFF → BV-741 |  |  |
|  |  |  |  | Output → BV-736 |  |  |
| main | 830 | And | an_alarm announced | Input 1 → BV-736 |  |  |
|  |  |  |  | Input 2 → BV-661 | ✓ |  |
|  |  |  |  | Input 3 → BV-655 | ✓ |  |
|  |  |  |  | Output → BV-747 |  |  |
| main | — | Output | Analog high alarm (announced) | In → BV-748 | | |
| main | 840 | Transfer | an_announced out | Input → BV-747 |  |  |
|  |  |  |  | Output → BV-748 |  |  |
| main | — | Output | Analog high alarm (logged, including suppressed) | In → BV-749 | | |
| main | 850 | Transfer | an_logged out | Input → BV-736 |  |  |
|  |  |  |  | Output → BV-749 |  |  |
| main | — | Input | Maintenance-mode reminder time of day (Default Value - 8.0) | Output → AV-548 | | |
| main | — | Input | Maintenance-mode reminder duration (Default Value - 0.25) | Output → AV-549 | | |
| main | 860 | Addition | mm_reminder end | Input 1 → AV-548 |  |  |
|  |  |  |  | Input 2 → AV-549 |  |  |
|  |  |  |  | Output → AV-550 |  |  |
| main | 870 | Within | mm_tod >= reminder time | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-406 |  |  |
|  |  |  |  | Low Limit → AV-548 |  |  |
|  |  |  |  | Output → BV-750 |  |  |
| main | 880 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-406 |  |  |
|  |  |  |  | Low Limit → AV-550 |  |  |
|  |  |  |  | Output → BV-751 |  |  |
| main | 890 | Transfer | mm_tod < reminder end | Input → BV-751 | ✓ |  |
|  |  |  |  | Output → BV-752 |  |  |
| main | 900 | And | mm_maintenance reminder condition | Input 1 → BV-655 |  |  |
|  |  |  |  | Input 2 → BV-750 |  |  |
|  |  |  |  | Input 3 → BV-752 |  |  |
|  |  |  |  | Output → BV-753 |  |  |
| main | — | Input | Acknowledge alarm [mm] | Output → BV-754 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [mm] (Default Value - 3) | Output → AV-551 | | |
| main | — | Input | Alarm entry delay [mm] (Default Value - 0) | Output → AV-552 | | |
| main | — | Input | Alarm exit hysteresis time [mm] (Default Value - 5) | Output → AV-553 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [mm] (Default Value - 0) | Output → BV-755 | | |
| main | — | Input | Alarm post-exit suppression period [mm] (Default Value - 0) | Output → AV-554 | | |
| main | 910 | Multiplication | mm_post-exit period s | Input → AV-554 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-555 |  |  |
| main | 920 | DOB | mm_post-exit suppression timer | Delay (sec) → AV-555 |  |  |
|  |  |  |  | Input → BV-756 |  |  |
|  |  |  |  | Output → BV-757 |  |  |
| main | 930 | And | mm_in post-exit suppression | Input 1 → BV-757 |  |  |
|  |  |  |  | Input 2 → BV-756 | ✓ |  |
|  |  |  |  | Output → BV-758 |  |  |
| main | 940 | And | mm_condition gated | Input 1 → BV-753 |  |  |
|  |  |  |  | Input 2 → BV-758 | ✓ |  |
|  |  |  |  | Output → BV-759 |  |  |
| main | 950 | DOM | mm_entry delay | Delay (sec) → AV-552 |  |  |
|  |  |  |  | Input → BV-759 |  |  |
|  |  |  |  | Output → BV-760 |  |  |
| main | 960 | DOB | mm_exit hysteresis | Delay (sec) → AV-553 |  |  |
|  |  |  |  | Input → BV-760 |  |  |
|  |  |  |  | Output → BV-761 |  |  |
| main | 970 | Or | mm_ack now or earlier | Input 1 → BV-754 |  |  |
|  |  |  |  | Input 2 → BV-762 |  |  |
|  |  |  |  | Output → BV-763 |  |  |
| main | 980 | And | mm_acknowledged and cleared | Input 1 → BV-763 |  |  |
|  |  |  |  | Input 2 → BV-761 | ✓ |  |
|  |  |  |  | Output → BV-764 |  |  |
| main | 990 | Latch | mm_latched alarm | SET → BV-761 |  |  |
|  |  |  |  | RESET → BV-764 |  |  |
|  |  |  |  | Output → BV-765 |  |  |
| main | 1000 | And | mm_ack while active | Input 1 → BV-754 |  |  |
|  |  |  |  | Input 2 → BV-761 |  |  |
|  |  |  |  | Output → BV-766 |  |  |
| main | 1010 | Latch | mm_ack memory | SET → BV-766 |  |  |
|  |  |  |  | RESET → BV-765 | ✓ |  |
|  |  |  |  | Output → BV-762 |  |  |
| main | 1020 | Switch | mm_alarm logged state | Control → BV-755 |  |  |
|  |  |  |  | ON → BV-765 |  |  |
|  |  |  |  | OFF → BV-761 |  |  |
|  |  |  |  | Output → BV-756 |  |  |
| main | — | Output | Maintenance mode reminder alarm (announced) | In → BV-767 | | |
| main | 1030 | Transfer | mm_announced out | Input → BV-756 |  |  |
|  |  |  |  | Output → BV-767 |  |  |
| main | — | Output | Maintenance mode reminder alarm (logged, including suppressed) | In → BV-768 | | |
| main | 1040 | Transfer | mm_logged out | Input → BV-756 |  |  |
|  |  |  |  | Output → BV-768 |  |  |
| main | — | Input | System proven ON | Output → BV-769 | | |
| main | — | Input | System achieving setpoint | Output → BV-770 | | |
| main | — | Input | System ready and able to serve its load | Output → BV-771 | | |
| main | — | Input | Component alarm (Level 1-3) | Output → BV-772 | | |
| main | — | Input | SystemOK setpoint-achieved time [so] (Default Value - 300) | Output → AV-556 | | |
| main | 1050 | DOM | so_achieving setpoint >= 5 min | Delay (sec) → AV-556 |  |  |
|  |  |  |  | Input → BV-770 |  |  |
|  |  |  |  | Output → BV-773 |  |  |
| main | — | Input | Component alarm 1 inhibits SystemOK [so] (Default Value - 1) | Output → BV-774 | | |
| main | 1060 | And | so_alarm 1 inhibiting | Input 1 → BV-772 |  |  |
|  |  |  |  | Input 2 → BV-774 |  |  |
|  |  |  |  | Output → BV-775 |  |  |
| main | 1070 | And | so_SystemOK | Input 1 → BV-769 |  |  |
|  |  |  |  | Input 2 → BV-773 |  |  |
|  |  |  |  | Input 3 → BV-771 |  |  |
|  |  |  |  | Input 4 → BV-775 | ✓ |  |
|  |  |  |  | Output → BV-776 |  |  |
| main | — | Output | SystemOK of this system | In → BV-777 | | |
| main | 1080 | Transfer | SystemOK out | Input → BV-776 |  |  |
|  |  |  |  | Output → BV-777 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | c3 = 1 | l3_alm = 1 at once; 5 s after c3 = 0 it clears |
| 2 | c2 = 1 then 0 | l2_alm stays until l2_ack |
| 3 | ahu_ok = 0 | L2-L4 announced 0, logged 1, L1 still 1 |
| 4 | hw_ok = 0 | sup_low = 1 only |
| 5 | maint = 1, tod 8.1 h | L2-L4 suppressed; mm_alm = 1 (L3 reminder) |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Post-exit periods of 86400 s and 604800 s rely on the DOB block accepting such delays (range UNCONFIRMED).
- 2. The daily reminder needs a time-of-day input (`site.tod_h`); Schedule block 'Current Time' units UNCONFIRMED.
- 3. Time/date stamping, sorting and the 'source per 5.1.19' column of 5.1.12 are headend/alarm-engine functions (not verified).
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
