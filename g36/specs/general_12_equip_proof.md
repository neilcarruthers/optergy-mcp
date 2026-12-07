# g36_equip_proof  - Proof, fan/pump fault, hand operation, boiler fault
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.6 (p.41), 5.1.15.5.b.1 and 5.1.15.5.c (p.49-51)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_equip_proof`), 52 logic blocks, validator errors 0, warnings 6 (6 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

`equip_proof()` and `boiler_fault()` macros with their alarms.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.6 | Proven ON / OFF: status matches command. |
| 5.1.15.5.b.1.i | Fault: mismatch for 3 s after 15 s while commanded ON (Level 2). |
| 5.1.15.5.c.1.i | Hand: status ON for 15 s after 60 s while commanded OFF (Level 4). |
| 5.1.15.5.b.1.iii | Boiler fault: (a) safety shutdown; (b) isolation valve not open 90 s after the open command (only if feedback exists, BV switch); (c) leaving water 8.3 K below setpoint for 15 min AND boiler delta-T < 6 K. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-591 | IN | Boiler leaving water temperature | C | 80 |  |
| AV-592 | IN | Boiler leaving water setpoint | C | 80 |  |
| AV-593 | IN | Boiler delta-T (supply - return) | K | 10 |  |
| BV-781 | IN | Equipment command |  | 0 |  |
| BV-782 | IN | Equipment status |  | 0 |  |
| BV-793 | IN | Equipment in maintenance mode (5.1.12.2.a) |  | 0 |  |
| BV-794 | IN | Acknowledge alarm [f] |  | 0 |  |
| BV-810 | IN | Acknowledge alarm [h] |  | 0 |  |
| BV-826 | IN | Boiler safety shutdown |  | 0 |  |
| BV-827 | IN | Boiler isolation valve open command |  | 0 |  |
| BV-828 | IN | Boiler isolation valve open feedback |  | 0 |  |
| AV-577 | PAR | Fault: wait after command ON [eq] (Default Value - 15 s) | s | 15 |  |
| AV-578 | PAR | Fault: status mismatch confirm [eq] (Default Value - 3 s) | s | 3 |  |
| AV-579 | PAR | Hand: wait after command OFF [eq] (Default Value - 60 s) | s | 60 |  |
| AV-580 | PAR | Hand: status ON confirm [eq] (Default Value - 15 s) | s | 15 |  |
| AV-581 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [f] (Default Value - 2) |  | 2 |  |
| AV-582 | PAR | Alarm entry delay [f] (Default Value - 0 s) | s | 0 |  |
| AV-583 | PAR | Alarm exit hysteresis time [f] (Default Value - 5 s) | s | 5 |  |
| AV-584 | PAR | Alarm post-exit suppression period [f] (Default Value - 5 min) | min | 5 |  |
| AV-586 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [h] (Default Value - 4) |  | 4 |  |
| AV-587 | PAR | Alarm entry delay [h] (Default Value - 0 s) | s | 0 |  |
| AV-588 | PAR | Alarm exit hysteresis time [h] (Default Value - 5 s) | s | 5 |  |
| AV-589 | PAR | Alarm post-exit suppression period [h] (Default Value - 10080 min) | min | 10080 |  |
| AV-594 | PAR | Valve not-open time [bf] (Default Value - 90 s) | s | 90 |  |
| AV-595 | PAR | LWT below setpoint by [bf] (Default Value - 8.3 K) | K | 8.3 |  |
| AV-596 | PAR | LWT below setpoint time [bf] (Default Value - 15 min) | min | 15 |  |
| AV-597 | PAR | Boiler delta-T less than [bf] (Default Value - 6 K) | K | 6 |  |
| BV-795 | PAR | Alarm latching (1 = needs acknowledgment) [f] (Default Value - 1) |  | 1 |  |
| BV-811 | PAR | Alarm latching (1 = needs acknowledgment) [h] (Default Value - 0) |  | 0 |  |
| BV-829 | PAR | Boiler has HW isolation valve feedback [bf] (Default Value - 0) |  | 0 |  |
| BV-791 | OUT | Proven ON |  |  |  |
| BV-792 | OUT | Proven OFF |  |  |  |
| BV-808 | OUT | Fan/pump fault alarm (announced) |  |  |  |
| BV-809 | OUT | Fan/pump fault alarm (logged, including suppressed) |  |  |  |
| BV-824 | OUT | Fan/pump hand operation alarm (announced) |  |  |  |
| BV-825 | OUT | Fan/pump hand operation alarm (logged, including suppressed) |  |  |  |
| BV-839 | OUT | Boiler fault (5.1.15.5.b.1.iii) |  |  |  |
| AV-585 | scratch | f_post-exit period s |  |  |  |
| AV-590 | scratch | h_post-exit period s |  |  |  |
| AV-598 | scratch | bf_sp - 8.3 |  |  |  |
| AV-599 | scratch | bf_min->s |  |  |  |
| BV-783 | scratch | eq_proven ON |  |  |  |
| BV-784 | scratch | eq_proven OFF |  |  |  |
| BV-785 | scratch | eq_commanded ON for wait |  |  |  |
| BV-786 | scratch | eq_mismatch after wait |  |  |  |
| BV-787 | scratch | eq_fault |  |  |  |
| BV-788 | scratch | eq_commanded OFF for wait |  |  |  |
| BV-789 | scratch | eq_running after wait |  |  |  |
| BV-790 | scratch | eq_hand operation |  |  |  |
| BV-796 | scratch | f_alarm state (self feedback) |  |  |  |
| BV-797 | scratch | f_post-exit suppression timer |  |  |  |
| BV-798 | scratch | f_in post-exit suppression |  |  |  |
| BV-799 | scratch | f_condition gated |  |  |  |
| BV-800 | scratch | f_entry delay |  |  |  |
| BV-801 | scratch | f_exit hysteresis |  |  |  |
| BV-802 | scratch | f_acknowledged while active (self feedback) |  |  |  |
| BV-803 | scratch | f_ack now or earlier |  |  |  |
| BV-804 | scratch | f_acknowledged and cleared |  |  |  |
| BV-805 | scratch | f_latched alarm |  |  |  |
| BV-806 | scratch | f_ack while active |  |  |  |
| BV-807 | scratch | f_alarm announced |  |  |  |
| BV-812 | scratch | h_alarm state (self feedback) |  |  |  |
| BV-813 | scratch | h_post-exit suppression timer |  |  |  |
| BV-814 | scratch | h_in post-exit suppression |  |  |  |
| BV-815 | scratch | h_condition gated |  |  |  |
| BV-816 | scratch | h_entry delay |  |  |  |
| BV-817 | scratch | h_exit hysteresis |  |  |  |
| BV-818 | scratch | h_acknowledged while active (self feedback) |  |  |  |
| BV-819 | scratch | h_ack now or earlier |  |  |  |
| BV-820 | scratch | h_acknowledged and cleared |  |  |  |
| BV-821 | scratch | h_latched alarm |  |  |  |
| BV-822 | scratch | h_ack while active |  |  |  |
| BV-823 | scratch | h_alarm announced |  |  |  |
| BV-830 | scratch | bf_valve not open |  |  |  |
| BV-831 | scratch | bf_valve fault (b) |  |  |  |
| BV-832 | scratch | x >= y |  |  |  |
| BV-833 | scratch | bf_LWT below sp - 8.3 |  |  |  |
| BV-834 | scratch | bf_below for 15 min |  |  |  |
| BV-835 | scratch | x >= y |  |  |  |
| BV-836 | scratch | bf_dT < 6 |  |  |  |
| BV-837 | scratch | bf_low output fault (c) |  |  |  |
| BV-838 | scratch | bf_boiler fault |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-520 | 52 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Equipment command | Output → BV-781 | | |
| main | — | Input | Equipment status | Output → BV-782 | | |
| main | — | Input | Fault: wait after command ON [eq] (Default Value - 15) | Output → AV-577 | | |
| main | — | Input | Fault: status mismatch confirm [eq] (Default Value - 3) | Output → AV-578 | | |
| main | — | Input | Hand: wait after command OFF [eq] (Default Value - 60) | Output → AV-579 | | |
| main | — | Input | Hand: status ON confirm [eq] (Default Value - 15) | Output → AV-580 | | |
| main | 10 | And | eq_proven ON | Input 1 → BV-781 |  |  |
|  |  |  |  | Input 2 → BV-782 |  |  |
|  |  |  |  | Output → BV-783 |  |  |
| main | 20 | And | eq_proven OFF | Input 1 → BV-781 | ✓ |  |
|  |  |  |  | Input 2 → BV-782 | ✓ |  |
|  |  |  |  | Output → BV-784 |  |  |
| main | 30 | DOM | eq_commanded ON for wait | Delay (sec) → AV-577 |  |  |
|  |  |  |  | Input → BV-781 |  |  |
|  |  |  |  | Output → BV-785 |  |  |
| main | 40 | And | eq_mismatch after wait | Input 1 → BV-785 |  |  |
|  |  |  |  | Input 2 → BV-782 | ✓ |  |
|  |  |  |  | Output → BV-786 |  |  |
| main | 50 | DOM | eq_fault | Delay (sec) → AV-578 |  |  |
|  |  |  |  | Input → BV-786 |  |  |
|  |  |  |  | Output → BV-787 |  |  |
| main | 60 | DOM | eq_commanded OFF for wait | Delay (sec) → AV-579 |  |  |
|  |  |  |  | Input → BV-781 | ✓ |  |
|  |  |  |  | Output → BV-788 |  |  |
| main | 70 | And | eq_running after wait | Input 1 → BV-788 |  |  |
|  |  |  |  | Input 2 → BV-782 |  |  |
|  |  |  |  | Output → BV-789 |  |  |
| main | 80 | DOM | eq_hand operation | Delay (sec) → AV-580 |  |  |
|  |  |  |  | Input → BV-789 |  |  |
|  |  |  |  | Output → BV-790 |  |  |
| main | — | Output | Proven ON | In → BV-791 | | |
| main | 90 | Transfer | Proven ON | Input → BV-783 |  |  |
|  |  |  |  | Output → BV-791 |  |  |
| main | — | Output | Proven OFF | In → BV-792 | | |
| main | 100 | Transfer | Proven OFF | Input → BV-784 |  |  |
|  |  |  |  | Output → BV-792 |  |  |
| main | — | Input | Equipment in maintenance mode (5.1.12.2.a) | Output → BV-793 | | |
| main | — | Input | Acknowledge alarm [f] | Output → BV-794 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [f] (Default Value - 2) | Output → AV-581 | | |
| main | — | Input | Alarm entry delay [f] (Default Value - 0) | Output → AV-582 | | |
| main | — | Input | Alarm exit hysteresis time [f] (Default Value - 5) | Output → AV-583 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [f] (Default Value - 1) | Output → BV-795 | | |
| main | — | Input | Alarm post-exit suppression period [f] (Default Value - 5) | Output → AV-584 | | |
| main | 110 | Multiplication | f_post-exit period s | Input → AV-584 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-585 |  |  |
| main | 120 | DOB | f_post-exit suppression timer | Delay (sec) → AV-585 |  |  |
|  |  |  |  | Input → BV-796 |  |  |
|  |  |  |  | Output → BV-797 |  |  |
| main | 130 | And | f_in post-exit suppression | Input 1 → BV-797 |  |  |
|  |  |  |  | Input 2 → BV-796 | ✓ |  |
|  |  |  |  | Output → BV-798 |  |  |
| main | 140 | And | f_condition gated | Input 1 → BV-787 |  |  |
|  |  |  |  | Input 2 → BV-798 | ✓ |  |
|  |  |  |  | Output → BV-799 |  |  |
| main | 150 | DOM | f_entry delay | Delay (sec) → AV-582 |  |  |
|  |  |  |  | Input → BV-799 |  |  |
|  |  |  |  | Output → BV-800 |  |  |
| main | 160 | DOB | f_exit hysteresis | Delay (sec) → AV-583 |  |  |
|  |  |  |  | Input → BV-800 |  |  |
|  |  |  |  | Output → BV-801 |  |  |
| main | 170 | Or | f_ack now or earlier | Input 1 → BV-794 |  |  |
|  |  |  |  | Input 2 → BV-802 |  |  |
|  |  |  |  | Output → BV-803 |  |  |
| main | 180 | And | f_acknowledged and cleared | Input 1 → BV-803 |  |  |
|  |  |  |  | Input 2 → BV-801 | ✓ |  |
|  |  |  |  | Output → BV-804 |  |  |
| main | 190 | Latch | f_latched alarm | SET → BV-801 |  |  |
|  |  |  |  | RESET → BV-804 |  |  |
|  |  |  |  | Output → BV-805 |  |  |
| main | 200 | And | f_ack while active | Input 1 → BV-794 |  |  |
|  |  |  |  | Input 2 → BV-801 |  |  |
|  |  |  |  | Output → BV-806 |  |  |
| main | 210 | Latch | f_ack memory | SET → BV-806 |  |  |
|  |  |  |  | RESET → BV-805 | ✓ |  |
|  |  |  |  | Output → BV-802 |  |  |
| main | 220 | Switch | f_alarm logged state | Control → BV-795 |  |  |
|  |  |  |  | ON → BV-805 |  |  |
|  |  |  |  | OFF → BV-801 |  |  |
|  |  |  |  | Output → BV-796 |  |  |
| main | 230 | And | f_alarm announced | Input 1 → BV-796 |  |  |
|  |  |  |  | Input 2 → BV-793 | ✓ |  |
|  |  |  |  | Output → BV-807 |  |  |
| main | — | Output | Fan/pump fault alarm (announced) | In → BV-808 | | |
| main | 240 | Transfer | f_announced out | Input → BV-807 |  |  |
|  |  |  |  | Output → BV-808 |  |  |
| main | — | Output | Fan/pump fault alarm (logged, including suppressed) | In → BV-809 | | |
| main | 250 | Transfer | f_logged out | Input → BV-796 |  |  |
|  |  |  |  | Output → BV-809 |  |  |
| main | — | Input | Acknowledge alarm [h] | Output → BV-810 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [h] (Default Value - 4) | Output → AV-586 | | |
| main | — | Input | Alarm entry delay [h] (Default Value - 0) | Output → AV-587 | | |
| main | — | Input | Alarm exit hysteresis time [h] (Default Value - 5) | Output → AV-588 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [h] (Default Value - 0) | Output → BV-811 | | |
| main | — | Input | Alarm post-exit suppression period [h] (Default Value - 10080) | Output → AV-589 | | |
| main | 260 | Multiplication | h_post-exit period s | Input → AV-589 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-590 |  |  |
| main | 270 | DOB | h_post-exit suppression timer | Delay (sec) → AV-590 |  |  |
|  |  |  |  | Input → BV-812 |  |  |
|  |  |  |  | Output → BV-813 |  |  |
| main | 280 | And | h_in post-exit suppression | Input 1 → BV-813 |  |  |
|  |  |  |  | Input 2 → BV-812 | ✓ |  |
|  |  |  |  | Output → BV-814 |  |  |
| main | 290 | And | h_condition gated | Input 1 → BV-790 |  |  |
|  |  |  |  | Input 2 → BV-814 | ✓ |  |
|  |  |  |  | Output → BV-815 |  |  |
| main | 300 | DOM | h_entry delay | Delay (sec) → AV-587 |  |  |
|  |  |  |  | Input → BV-815 |  |  |
|  |  |  |  | Output → BV-816 |  |  |
| main | 310 | DOB | h_exit hysteresis | Delay (sec) → AV-588 |  |  |
|  |  |  |  | Input → BV-816 |  |  |
|  |  |  |  | Output → BV-817 |  |  |
| main | 320 | Or | h_ack now or earlier | Input 1 → BV-810 |  |  |
|  |  |  |  | Input 2 → BV-818 |  |  |
|  |  |  |  | Output → BV-819 |  |  |
| main | 330 | And | h_acknowledged and cleared | Input 1 → BV-819 |  |  |
|  |  |  |  | Input 2 → BV-817 | ✓ |  |
|  |  |  |  | Output → BV-820 |  |  |
| main | 340 | Latch | h_latched alarm | SET → BV-817 |  |  |
|  |  |  |  | RESET → BV-820 |  |  |
|  |  |  |  | Output → BV-821 |  |  |
| main | 350 | And | h_ack while active | Input 1 → BV-810 |  |  |
|  |  |  |  | Input 2 → BV-817 |  |  |
|  |  |  |  | Output → BV-822 |  |  |
| main | 360 | Latch | h_ack memory | SET → BV-822 |  |  |
|  |  |  |  | RESET → BV-821 | ✓ |  |
|  |  |  |  | Output → BV-818 |  |  |
| main | 370 | Switch | h_alarm logged state | Control → BV-811 |  |  |
|  |  |  |  | ON → BV-821 |  |  |
|  |  |  |  | OFF → BV-817 |  |  |
|  |  |  |  | Output → BV-812 |  |  |
| main | 380 | And | h_alarm announced | Input 1 → BV-812 |  |  |
|  |  |  |  | Input 2 → BV-793 | ✓ |  |
|  |  |  |  | Output → BV-823 |  |  |
| main | — | Output | Fan/pump hand operation alarm (announced) | In → BV-824 | | |
| main | 390 | Transfer | h_announced out | Input → BV-823 |  |  |
|  |  |  |  | Output → BV-824 |  |  |
| main | — | Output | Fan/pump hand operation alarm (logged, including suppressed) | In → BV-825 | | |
| main | 400 | Transfer | h_logged out | Input → BV-812 |  |  |
|  |  |  |  | Output → BV-825 |  |  |
| main | — | Input | Boiler safety shutdown | Output → BV-826 | | |
| main | — | Input | Boiler leaving water temperature | Output → AV-591 | | |
| main | — | Input | Boiler leaving water setpoint | Output → AV-592 | | |
| main | — | Input | Boiler delta-T (supply - return) | Output → AV-593 | | |
| main | — | Input | Boiler isolation valve open command | Output → BV-827 | | |
| main | — | Input | Boiler isolation valve open feedback | Output → BV-828 | | |
| main | — | Input | Boiler has HW isolation valve feedback [bf] (Default Value - 0) | Output → BV-829 | | |
| main | — | Input | Valve not-open time [bf] (Default Value - 90) | Output → AV-594 | | |
| main | — | Input | LWT below setpoint by [bf] (Default Value - 8.3) | Output → AV-595 | | |
| main | — | Input | LWT below setpoint time [bf] (Default Value - 15) | Output → AV-596 | | |
| main | — | Input | Boiler delta-T less than [bf] (Default Value - 6) | Output → AV-597 | | |
| main | 410 | And | bf_valve not open | Input 1 → BV-827 |  |  |
|  |  |  |  | Input 2 → BV-828 | ✓ |  |
|  |  |  |  | Input 3 → BV-829 |  |  |
|  |  |  |  | Output → BV-830 |  |  |
| main | 420 | DOM | bf_valve fault (b) | Delay (sec) → AV-594 |  |  |
|  |  |  |  | Input → BV-830 |  |  |
|  |  |  |  | Output → BV-831 |  |  |
| main | 430 | Subtraction | bf_sp - 8.3 | Input 1 → AV-592 |  |  |
|  |  |  |  | Input 2 → AV-595 |  |  |
|  |  |  |  | Output → AV-598 |  |  |
| main | 440 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-591 |  |  |
|  |  |  |  | Low Limit → AV-598 |  |  |
|  |  |  |  | Output → BV-832 |  |  |
| main | 450 | Transfer | bf_LWT below sp - 8.3 | Input → BV-832 | ✓ |  |
|  |  |  |  | Output → BV-833 |  |  |
| main | 460 | Multiplication | bf_min->s | Input → AV-596 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-599 |  |  |
| main | 470 | DOM | bf_below for 15 min | Delay (sec) → AV-599 |  |  |
|  |  |  |  | Input → BV-833 |  |  |
|  |  |  |  | Output → BV-834 |  |  |
| main | 480 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-593 |  |  |
|  |  |  |  | Low Limit → AV-597 |  |  |
|  |  |  |  | Output → BV-835 |  |  |
| main | 490 | Transfer | bf_dT < 6 | Input → BV-835 | ✓ |  |
|  |  |  |  | Output → BV-836 |  |  |
| main | 500 | And | bf_low output fault (c) | Input 1 → BV-834 |  |  |
|  |  |  |  | Input 2 → BV-836 |  |  |
|  |  |  |  | Output → BV-837 |  |  |
| main | 510 | Or | bf_boiler fault | Input 1 → BV-826 |  |  |
|  |  |  |  | Input 2 → BV-831 |  |  |
|  |  |  |  | Input 3 → BV-837 |  |  |
|  |  |  |  | Output → BV-838 |  |  |
| main | — | Output | Boiler fault (5.1.15.5.b.1.iii) | In → BV-839 | | |
| main | 520 | Transfer | boiler fault out | Input → BV-838 |  |  |
|  |  |  |  | Output → BV-839 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | cmd 1, sts 0 | f_alm after ~18 s |
| 2 | cmd 0, sts 1 | h_alm after ~75 s |
| 3 | lwt = sp - 8.4, dT 5 for 15 min | boiler_fault = 1 |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Chiller and cooling-tower faults (5.1.15.5.b.1.ii, iv) are out of the product scope.
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
