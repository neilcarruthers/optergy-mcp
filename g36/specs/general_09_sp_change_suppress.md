# g36_sp_change_suppress  - Time-based suppression after a setpoint change
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.20.1.a-c (p.56-57)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_sp_change_suppress`), 63 logic blocks, validator errors 0, warnings 8 (8 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Reference macro `sp_change_suppress()` for the zone area; one instance per setpoint and per suppression kind.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.20.1 | Any change of the setpoint (change detection threshold 0.01 K, power-up excluded) starts a timer. |
| 5.1.20.1.a | Alarm suppression: 18 min per K of |zone temperature at the time of change - new setpoint|, max 120 min (example: 0.8 K -> 14.4 min, the standard rounds its IP value to 15). |
| 5.1.20.1.b/c | Cooling and heating request suppression: 9 min per K, max 30 min. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-257 | IN (shared) | Zone temperature | C | 21 |  |
| AV-462 | IN | Zone cooling setpoint | C | 24 |  |
| AV-463 | IN | Zone heating setpoint | C | 21 |  |
| AV-464 | PAR | Suppression minutes per K [ac] (Default Value - 18 min/K) | min/K | 18 |  |
| AV-465 | PAR | Suppression maximum [ac] (Default Value - 120 min) | min | 120 |  |
| AV-466 | PAR | Setpoint change detection threshold [ac] (Default Value - 0.01 K) | K | 0.01 |  |
| AV-477 | PAR | Suppression minutes per K [ah] (Default Value - 18 min/K) | min/K | 18 |  |
| AV-478 | PAR | Suppression maximum [ah] (Default Value - 120 min) | min | 120 |  |
| AV-479 | PAR | Setpoint change detection threshold [ah] (Default Value - 0.01 K) | K | 0.01 |  |
| AV-490 | PAR | Suppression minutes per K [rc] (Default Value - 9 min/K) | min/K | 9 |  |
| AV-491 | PAR | Suppression maximum [rc] (Default Value - 30 min) | min | 30 |  |
| AV-492 | PAR | Setpoint change detection threshold [rc] (Default Value - 0.01 K) | K | 0.01 |  |
| AV-503 | PAR | Suppression minutes per K [rh] (Default Value - 9 min/K) | min/K | 9 |  |
| AV-504 | PAR | Suppression maximum [rh] (Default Value - 30 min) | min | 30 |  |
| AV-505 | PAR | Setpoint change detection threshold [rh] (Default Value - 0.01 K) | K | 0.01 |  |
| BV-636 | OUT | Suppression after setpoint change [ac] |  |  |  |
| BV-641 | OUT | Suppression after setpoint change [ah] |  |  |  |
| BV-646 | OUT | Suppression after setpoint change [rc] |  |  |  |
| BV-651 | OUT | Suppression after setpoint change [rh] |  |  |  |
| BV-652 | OUT | Zone temperature alarms suppressed (setpoint change) |  |  |  |
| BV-653 | OUT | Cooling requests suppressed (setpoint change) |  |  |  |
| BV-654 | OUT | Heating requests suppressed (setpoint change) |  |  |  |
| AV-467 | scratch | ac_previous setpoint |  |  |  |
| AV-468 | scratch | ac_sp - previous sp |  |  |  |
| AV-469 | scratch | ac_-eps |  |  |  |
| AV-470 | scratch | ac_pv - sp |  |  |  |
| AV-471 | scratch | -x |  |  |  |
| AV-472 | scratch | ac_|pv - sp| |  |  |  |
| AV-473 | scratch | ac_dev x min/K |  |  |  |
| AV-474 | scratch | ac_limited to max |  |  |  |
| AV-475 | scratch | ac_new delay s |  |  |  |
| AV-476 | scratch | ac_captured delay s |  |  |  |
| AV-480 | scratch | ah_previous setpoint |  |  |  |
| AV-481 | scratch | ah_sp - previous sp |  |  |  |
| AV-482 | scratch | ah_-eps |  |  |  |
| AV-483 | scratch | ah_pv - sp |  |  |  |
| AV-484 | scratch | -x |  |  |  |
| AV-485 | scratch | ah_|pv - sp| |  |  |  |
| AV-486 | scratch | ah_dev x min/K |  |  |  |
| AV-487 | scratch | ah_limited to max |  |  |  |
| AV-488 | scratch | ah_new delay s |  |  |  |
| AV-489 | scratch | ah_captured delay s |  |  |  |
| AV-493 | scratch | rc_previous setpoint |  |  |  |
| AV-494 | scratch | rc_sp - previous sp |  |  |  |
| AV-495 | scratch | rc_-eps |  |  |  |
| AV-496 | scratch | rc_pv - sp |  |  |  |
| AV-497 | scratch | -x |  |  |  |
| AV-498 | scratch | rc_|pv - sp| |  |  |  |
| AV-499 | scratch | rc_dev x min/K |  |  |  |
| AV-500 | scratch | rc_limited to max |  |  |  |
| AV-501 | scratch | rc_new delay s |  |  |  |
| AV-502 | scratch | rc_captured delay s |  |  |  |
| AV-506 | scratch | rh_previous setpoint |  |  |  |
| AV-507 | scratch | rh_sp - previous sp |  |  |  |
| AV-508 | scratch | rh_-eps |  |  |  |
| AV-509 | scratch | rh_pv - sp |  |  |  |
| AV-510 | scratch | -x |  |  |  |
| AV-511 | scratch | rh_|pv - sp| |  |  |  |
| AV-512 | scratch | rh_dev x min/K |  |  |  |
| AV-513 | scratch | rh_limited to max |  |  |  |
| AV-514 | scratch | rh_new delay s |  |  |  |
| AV-515 | scratch | rh_captured delay s |  |  |  |
| BV-632 | scratch | ac_initialised (set after first scan) |  |  |  |
| BV-633 | scratch | ac_|change| <= eps |  |  |  |
| BV-634 | scratch | ac_setpoint changed |  |  |  |
| BV-635 | scratch | ac_suppression timer |  |  |  |
| BV-637 | scratch | ah_initialised (set after first scan) |  |  |  |
| BV-638 | scratch | ah_|change| <= eps |  |  |  |
| BV-639 | scratch | ah_setpoint changed |  |  |  |
| BV-640 | scratch | ah_suppression timer |  |  |  |
| BV-642 | scratch | rc_initialised (set after first scan) |  |  |  |
| BV-643 | scratch | rc_|change| <= eps |  |  |  |
| BV-644 | scratch | rc_setpoint changed |  |  |  |
| BV-645 | scratch | rc_suppression timer |  |  |  |
| BV-647 | scratch | rh_initialised (set after first scan) |  |  |  |
| BV-648 | scratch | rh_|change| <= eps |  |  |  |
| BV-649 | scratch | rh_setpoint changed |  |  |  |
| BV-650 | scratch | rh_suppression timer |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-630 | 63 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-257 | | |
| main | — | Input | Zone cooling setpoint | Output → AV-462 | | |
| main | — | Input | Zone heating setpoint | Output → AV-463 | | |
| main | — | Input | Suppression minutes per K [ac] (Default Value - 18) | Output → AV-464 | | |
| main | — | Input | Suppression maximum [ac] (Default Value - 120) | Output → AV-465 | | |
| main | — | Input | Setpoint change detection threshold [ac] (Default Value - 0.01) | Output → AV-466 | | |
| main | 10 | Subtraction | ac_sp - previous sp | Input 1 → AV-462 |  |  |
|  |  |  |  | Input 2 → AV-467 |  |  |
|  |  |  |  | Output → AV-468 |  |  |
| main | 20 | Multiplication | ac_-eps | Input → AV-466 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-469 |  |  |
| main | 30 | Within | ac_|change| <= eps | High Limit → AV-466 |  |  |
|  |  |  |  | Input → AV-468 |  |  |
|  |  |  |  | Low Limit → AV-469 |  |  |
|  |  |  |  | Output → BV-633 |  |  |
| main | 40 | And | ac_setpoint changed | Input 1 → BV-633 | ✓ |  |
|  |  |  |  | Input 2 → BV-632 |  |  |
|  |  |  |  | Output → BV-634 |  |  |
| main | 50 | Subtraction | ac_pv - sp | Input 1 → AV-257 |  |  |
|  |  |  |  | Input 2 → AV-462 |  |  |
|  |  |  |  | Output → AV-470 |  |  |
| main | 60 | Multiplication | -x | Input → AV-470 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-471 |  |  |
| main | 70 | HLL | ac_|pv - sp| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-470 |  |  |
|  |  |  |  | Low Limit → AV-471 |  |  |
|  |  |  |  | Output → AV-472 |  |  |
| main | 80 | Multiplication | ac_dev x min/K | Input → AV-472 |  |  |
|  |  |  |  | Multiplier → AV-464 |  |  |
|  |  |  |  | Output → AV-473 |  |  |
| main | 90 | HLL | ac_limited to max | High Limit → AV-465 |  |  |
|  |  |  |  | Input → AV-473 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-474 |  |  |
| main | 100 | Multiplication | ac_new delay s | Input → AV-474 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-475 |  |  |
| main | 110 | Switch | ac_capture delay at change | Control → BV-634 |  |  |
|  |  |  |  | ON → AV-475 |  |  |
|  |  |  |  | OFF → AV-476 |  |  |
|  |  |  |  | Output → AV-476 |  |  |
| main | 120 | DOB | ac_suppression timer | Delay (sec) → AV-476 |  |  |
|  |  |  |  | Input → BV-634 |  |  |
|  |  |  |  | Output → BV-635 |  |  |
| main | — | Output | Suppression after setpoint change [ac] | In → BV-636 | | |
| main | 130 | Transfer | ac_suppression out | Input → BV-635 |  |  |
|  |  |  |  | Output → BV-636 |  |  |
| main | 140 | Transfer | ac_store previous sp (last) | Input → AV-462 |  |  |
|  |  |  |  | Output → AV-467 |  |  |
| main | 150 | Latch | ac_init latch (last) | SET → 1 |  |  |
|  |  |  |  | RESET → 0 |  |  |
|  |  |  |  | Output → BV-632 |  |  |
| main | — | Input | Suppression minutes per K [ah] (Default Value - 18) | Output → AV-477 | | |
| main | — | Input | Suppression maximum [ah] (Default Value - 120) | Output → AV-478 | | |
| main | — | Input | Setpoint change detection threshold [ah] (Default Value - 0.01) | Output → AV-479 | | |
| main | 160 | Subtraction | ah_sp - previous sp | Input 1 → AV-463 |  |  |
|  |  |  |  | Input 2 → AV-480 |  |  |
|  |  |  |  | Output → AV-481 |  |  |
| main | 170 | Multiplication | ah_-eps | Input → AV-479 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-482 |  |  |
| main | 180 | Within | ah_|change| <= eps | High Limit → AV-479 |  |  |
|  |  |  |  | Input → AV-481 |  |  |
|  |  |  |  | Low Limit → AV-482 |  |  |
|  |  |  |  | Output → BV-638 |  |  |
| main | 190 | And | ah_setpoint changed | Input 1 → BV-638 | ✓ |  |
|  |  |  |  | Input 2 → BV-637 |  |  |
|  |  |  |  | Output → BV-639 |  |  |
| main | 200 | Subtraction | ah_pv - sp | Input 1 → AV-257 |  |  |
|  |  |  |  | Input 2 → AV-463 |  |  |
|  |  |  |  | Output → AV-483 |  |  |
| main | 210 | Multiplication | -x | Input → AV-483 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-484 |  |  |
| main | 220 | HLL | ah_|pv - sp| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-483 |  |  |
|  |  |  |  | Low Limit → AV-484 |  |  |
|  |  |  |  | Output → AV-485 |  |  |
| main | 230 | Multiplication | ah_dev x min/K | Input → AV-485 |  |  |
|  |  |  |  | Multiplier → AV-477 |  |  |
|  |  |  |  | Output → AV-486 |  |  |
| main | 240 | HLL | ah_limited to max | High Limit → AV-478 |  |  |
|  |  |  |  | Input → AV-486 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-487 |  |  |
| main | 250 | Multiplication | ah_new delay s | Input → AV-487 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-488 |  |  |
| main | 260 | Switch | ah_capture delay at change | Control → BV-639 |  |  |
|  |  |  |  | ON → AV-488 |  |  |
|  |  |  |  | OFF → AV-489 |  |  |
|  |  |  |  | Output → AV-489 |  |  |
| main | 270 | DOB | ah_suppression timer | Delay (sec) → AV-489 |  |  |
|  |  |  |  | Input → BV-639 |  |  |
|  |  |  |  | Output → BV-640 |  |  |
| main | — | Output | Suppression after setpoint change [ah] | In → BV-641 | | |
| main | 280 | Transfer | ah_suppression out | Input → BV-640 |  |  |
|  |  |  |  | Output → BV-641 |  |  |
| main | 290 | Transfer | ah_store previous sp (last) | Input → AV-463 |  |  |
|  |  |  |  | Output → AV-480 |  |  |
| main | 300 | Latch | ah_init latch (last) | SET → 1 |  |  |
|  |  |  |  | RESET → 0 |  |  |
|  |  |  |  | Output → BV-637 |  |  |
| main | — | Input | Suppression minutes per K [rc] (Default Value - 9) | Output → AV-490 | | |
| main | — | Input | Suppression maximum [rc] (Default Value - 30) | Output → AV-491 | | |
| main | — | Input | Setpoint change detection threshold [rc] (Default Value - 0.01) | Output → AV-492 | | |
| main | 310 | Subtraction | rc_sp - previous sp | Input 1 → AV-462 |  |  |
|  |  |  |  | Input 2 → AV-493 |  |  |
|  |  |  |  | Output → AV-494 |  |  |
| main | 320 | Multiplication | rc_-eps | Input → AV-492 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-495 |  |  |
| main | 330 | Within | rc_|change| <= eps | High Limit → AV-492 |  |  |
|  |  |  |  | Input → AV-494 |  |  |
|  |  |  |  | Low Limit → AV-495 |  |  |
|  |  |  |  | Output → BV-643 |  |  |
| main | 340 | And | rc_setpoint changed | Input 1 → BV-643 | ✓ |  |
|  |  |  |  | Input 2 → BV-642 |  |  |
|  |  |  |  | Output → BV-644 |  |  |
| main | 350 | Subtraction | rc_pv - sp | Input 1 → AV-257 |  |  |
|  |  |  |  | Input 2 → AV-462 |  |  |
|  |  |  |  | Output → AV-496 |  |  |
| main | 360 | Multiplication | -x | Input → AV-496 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-497 |  |  |
| main | 370 | HLL | rc_|pv - sp| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-496 |  |  |
|  |  |  |  | Low Limit → AV-497 |  |  |
|  |  |  |  | Output → AV-498 |  |  |
| main | 380 | Multiplication | rc_dev x min/K | Input → AV-498 |  |  |
|  |  |  |  | Multiplier → AV-490 |  |  |
|  |  |  |  | Output → AV-499 |  |  |
| main | 390 | HLL | rc_limited to max | High Limit → AV-491 |  |  |
|  |  |  |  | Input → AV-499 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-500 |  |  |
| main | 400 | Multiplication | rc_new delay s | Input → AV-500 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-501 |  |  |
| main | 410 | Switch | rc_capture delay at change | Control → BV-644 |  |  |
|  |  |  |  | ON → AV-501 |  |  |
|  |  |  |  | OFF → AV-502 |  |  |
|  |  |  |  | Output → AV-502 |  |  |
| main | 420 | DOB | rc_suppression timer | Delay (sec) → AV-502 |  |  |
|  |  |  |  | Input → BV-644 |  |  |
|  |  |  |  | Output → BV-645 |  |  |
| main | — | Output | Suppression after setpoint change [rc] | In → BV-646 | | |
| main | 430 | Transfer | rc_suppression out | Input → BV-645 |  |  |
|  |  |  |  | Output → BV-646 |  |  |
| main | 440 | Transfer | rc_store previous sp (last) | Input → AV-462 |  |  |
|  |  |  |  | Output → AV-493 |  |  |
| main | 450 | Latch | rc_init latch (last) | SET → 1 |  |  |
|  |  |  |  | RESET → 0 |  |  |
|  |  |  |  | Output → BV-642 |  |  |
| main | — | Input | Suppression minutes per K [rh] (Default Value - 9) | Output → AV-503 | | |
| main | — | Input | Suppression maximum [rh] (Default Value - 30) | Output → AV-504 | | |
| main | — | Input | Setpoint change detection threshold [rh] (Default Value - 0.01) | Output → AV-505 | | |
| main | 460 | Subtraction | rh_sp - previous sp | Input 1 → AV-463 |  |  |
|  |  |  |  | Input 2 → AV-506 |  |  |
|  |  |  |  | Output → AV-507 |  |  |
| main | 470 | Multiplication | rh_-eps | Input → AV-505 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-508 |  |  |
| main | 480 | Within | rh_|change| <= eps | High Limit → AV-505 |  |  |
|  |  |  |  | Input → AV-507 |  |  |
|  |  |  |  | Low Limit → AV-508 |  |  |
|  |  |  |  | Output → BV-648 |  |  |
| main | 490 | And | rh_setpoint changed | Input 1 → BV-648 | ✓ |  |
|  |  |  |  | Input 2 → BV-647 |  |  |
|  |  |  |  | Output → BV-649 |  |  |
| main | 500 | Subtraction | rh_pv - sp | Input 1 → AV-257 |  |  |
|  |  |  |  | Input 2 → AV-463 |  |  |
|  |  |  |  | Output → AV-509 |  |  |
| main | 510 | Multiplication | -x | Input → AV-509 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-510 |  |  |
| main | 520 | HLL | rh_|pv - sp| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-509 |  |  |
|  |  |  |  | Low Limit → AV-510 |  |  |
|  |  |  |  | Output → AV-511 |  |  |
| main | 530 | Multiplication | rh_dev x min/K | Input → AV-511 |  |  |
|  |  |  |  | Multiplier → AV-503 |  |  |
|  |  |  |  | Output → AV-512 |  |  |
| main | 540 | HLL | rh_limited to max | High Limit → AV-504 |  |  |
|  |  |  |  | Input → AV-512 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-513 |  |  |
| main | 550 | Multiplication | rh_new delay s | Input → AV-513 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-514 |  |  |
| main | 560 | Switch | rh_capture delay at change | Control → BV-649 |  |  |
|  |  |  |  | ON → AV-514 |  |  |
|  |  |  |  | OFF → AV-515 |  |  |
|  |  |  |  | Output → AV-515 |  |  |
| main | 570 | DOB | rh_suppression timer | Delay (sec) → AV-515 |  |  |
|  |  |  |  | Input → BV-649 |  |  |
|  |  |  |  | Output → BV-650 |  |  |
| main | — | Output | Suppression after setpoint change [rh] | In → BV-651 | | |
| main | 580 | Transfer | rh_suppression out | Input → BV-650 |  |  |
|  |  |  |  | Output → BV-651 |  |  |
| main | 590 | Transfer | rh_store previous sp (last) | Input → AV-463 |  |  |
|  |  |  |  | Output → AV-506 |  |  |
| main | 600 | Latch | rh_init latch (last) | SET → 1 |  |  |
|  |  |  |  | RESET → 0 |  |  |
|  |  |  |  | Output → BV-647 |  |  |
| main | — | Output | Zone temperature alarms suppressed (setpoint change) | In → BV-652 | | |
| main | 610 | Or | zone alarm suppression | Input 1 → BV-636 |  |  |
|  |  |  |  | Input 2 → BV-641 |  |  |
|  |  |  |  | Output → BV-652 |  |  |
| main | — | Output | Cooling requests suppressed (setpoint change) | In → BV-653 | | |
| main | 620 | Transfer | cooling request suppression | Input → BV-646 |  |  |
|  |  |  |  | Output → BV-653 |  |  |
| main | — | Output | Heating requests suppressed (setpoint change) | In → BV-654 | | |
| main | 630 | Transfer | heating request suppression | Input → BV-651 |  |  |
|  |  |  |  | Output → BV-654 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | Thtg 20 -> 21 with Tz 20.2 | alarm suppression 864 s, heating request suppression 432 s, cooling flags 0 |
| 2 | |dev| 12 K | alarms 120 min, requests 30 min |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. The zones area has its own implementation (zone.sup_req_*); either may be wired.
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
