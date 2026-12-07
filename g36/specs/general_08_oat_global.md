# g36_oat_global  - Outdoor air temperature selection
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.5, 5.1.5.1, 5.1.5.2 (p.41)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_oat_global`), 66 logic blocks, validator errors 0, warnings 0 (0 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Validity of each OAT sensor, the global average used for optimal start / plant lockout, and the equipment OAT.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.5.1 | A sensor at an AHU outdoor air intake is valid only when that AHU's supply fan is proven ON and the unit is in Occupied Mode or another mode with the economizer enabled. |
| 5.1.5.2 | Global OAT = average of all valid sensors; when four or more are valid the highest and lowest are discarded. |
| 5.1.5 | Equipment OAT = designated sensor (index parameter) when valid, else the global value. No valid sensor: global value holds its last value. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-417 | IN | OAT sensor 1 | C | 10 |  |
| AV-418 | IN | OAT sensor 2 | C | 10 |  |
| AV-419 | IN | OAT sensor 3 | C | 10 |  |
| AV-420 | IN | OAT sensor 4 | C | 10 |  |
| BV-587 | IN | OAT sensor 1 healthy |  | 1 |  |
| BV-589 | IN | Sensor 1 AHU supply fan proven ON |  | 0 |  |
| BV-590 | IN | Sensor 1 AHU in Occupied Mode |  | 0 |  |
| BV-591 | IN | Sensor 1 AHU economizer enabled |  | 0 |  |
| BV-596 | IN | OAT sensor 2 healthy |  | 1 |  |
| BV-598 | IN | Sensor 2 AHU supply fan proven ON |  | 0 |  |
| BV-599 | IN | Sensor 2 AHU in Occupied Mode |  | 0 |  |
| BV-600 | IN | Sensor 2 AHU economizer enabled |  | 0 |  |
| BV-605 | IN | OAT sensor 3 healthy |  | 1 |  |
| BV-607 | IN | Sensor 3 AHU supply fan proven ON |  | 0 |  |
| BV-608 | IN | Sensor 3 AHU in Occupied Mode |  | 0 |  |
| BV-609 | IN | Sensor 3 AHU economizer enabled |  | 0 |  |
| BV-614 | IN | OAT sensor 4 healthy |  | 1 |  |
| BV-616 | IN | Sensor 4 AHU supply fan proven ON |  | 0 |  |
| BV-617 | IN | Sensor 4 AHU in Occupied Mode |  | 0 |  |
| BV-618 | IN | Sensor 4 AHU economizer enabled |  | 0 |  |
| AV-450 | PAR | Designated OAT sensor for this equipment (index) (Default Value - 1 #) | # | 1 |  |
| BV-588 | PAR | OAT sensor 1 is an AHU intake sensor (Default Value - 0) |  | 0 |  |
| BV-597 | PAR | OAT sensor 2 is an AHU intake sensor (Default Value - 0) |  | 0 |  |
| BV-606 | PAR | OAT sensor 3 is an AHU intake sensor (Default Value - 0) |  | 0 |  |
| BV-615 | PAR | OAT sensor 4 is an AHU intake sensor (Default Value - 0) |  | 0 |  |
| AV-262 | OUT (shared) | Global outdoor air temperature (5.1.5.2) | C |  |  |
| AV-449 | OUT | Number of valid OAT sensors | # |  |  |
| AV-461 | OUT | OAT for the equipment being controlled (5.1.5) | C |  |  |
| AV-421 | scratch | oat_valid count |  |  |  |
| AV-422 | scratch | oat_t x valid |  |  |  |
| AV-423 | scratch | oat_t x valid |  |  |  |
| AV-424 | scratch | oat_t x valid |  |  |  |
| AV-425 | scratch | oat_t x valid |  |  |  |
| AV-426 | scratch | oat_sum of valid |  |  |  |
| AV-427 | scratch | oat_hi cand |  |  |  |
| AV-428 | scratch | oat_hi cand |  |  |  |
| AV-429 | scratch | oat_hi cand |  |  |  |
| AV-430 | scratch | oat_hi cand |  |  |  |
| AV-431 | scratch | oat_lo cand |  |  |  |
| AV-432 | scratch | oat_lo cand |  |  |  |
| AV-433 | scratch | oat_lo cand |  |  |  |
| AV-434 | scratch | oat_lo cand |  |  |  |
| AV-435 | scratch | oat_max valid |  |  |  |
| AV-436 | scratch | oat_max valid |  |  |  |
| AV-437 | scratch | oat_max valid |  |  |  |
| AV-438 | scratch | oat_min valid |  |  |  |
| AV-439 | scratch | oat_min valid |  |  |  |
| AV-440 | scratch | oat_min valid |  |  |  |
| AV-441 | scratch | oat_count >= 1 |  |  |  |
| AV-442 | scratch | oat_average of all valid |  |  |  |
| AV-443 | scratch | oat_count - 2 |  |  |  |
| AV-444 | scratch | oat_count-2 >= 1 |  |  |  |
| AV-445 | scratch | oat_sum - max |  |  |  |
| AV-446 | scratch | oat_sum - max - min |  |  |  |
| AV-447 | scratch | oat_trimmed average |  |  |  |
| AV-448 | scratch | oat_avg (discard hi/lo when >= 4) |  |  |  |
| AV-451 | scratch | oat_pick x t |  |  |  |
| AV-452 | scratch | oat_pick x t |  |  |  |
| AV-453 | scratch | oat_pick x t |  |  |  |
| AV-454 | scratch | oat_pick x t |  |  |  |
| AV-455 | scratch | oat_selected t |  |  |  |
| AV-456 | scratch | oat_pick x valid |  |  |  |
| AV-457 | scratch | oat_pick x valid |  |  |  |
| AV-458 | scratch | oat_pick x valid |  |  |  |
| AV-459 | scratch | oat_pick x valid |  |  |  |
| AV-460 | scratch | oat_selected valid |  |  |  |
| BV-592 | scratch | oat_1 occupied or econ |  |  |  |
| BV-593 | scratch | oat_1 intake conditions |  |  |  |
| BV-594 | scratch | oat_1 not intake or conditions met |  |  |  |
| BV-595 | scratch | oat_1 valid (5.1.5.1) |  |  |  |
| BV-601 | scratch | oat_2 occupied or econ |  |  |  |
| BV-602 | scratch | oat_2 intake conditions |  |  |  |
| BV-603 | scratch | oat_2 not intake or conditions met |  |  |  |
| BV-604 | scratch | oat_2 valid (5.1.5.1) |  |  |  |
| BV-610 | scratch | oat_3 occupied or econ |  |  |  |
| BV-611 | scratch | oat_3 intake conditions |  |  |  |
| BV-612 | scratch | oat_3 not intake or conditions met |  |  |  |
| BV-613 | scratch | oat_3 valid (5.1.5.1) |  |  |  |
| BV-619 | scratch | oat_4 occupied or econ |  |  |  |
| BV-620 | scratch | oat_4 intake conditions |  |  |  |
| BV-621 | scratch | oat_4 not intake or conditions met |  |  |  |
| BV-622 | scratch | oat_4 valid (5.1.5.1) |  |  |  |
| BV-623 | scratch | oat_>= 4 valid |  |  |  |
| BV-624 | scratch | x <= y |  |  |  |
| BV-625 | scratch | oat_any valid |  |  |  |
| BV-626 | scratch | oat_pick 1 |  |  |  |
| BV-627 | scratch | oat_pick 2 |  |  |  |
| BV-628 | scratch | oat_pick 3 |  |  |  |
| BV-629 | scratch | oat_pick 4 |  |  |  |
| BV-630 | scratch | x <= y |  |  |  |
| BV-631 | scratch | oat_selected valid? |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-660 | 66 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | OAT sensor 1 | Output → AV-417 | | |
| main | — | Input | OAT sensor 1 healthy | Output → BV-587 | | |
| main | — | Input | OAT sensor 1 is an AHU intake sensor (Default Value - 0) | Output → BV-588 | | |
| main | — | Input | Sensor 1 AHU supply fan proven ON | Output → BV-589 | | |
| main | — | Input | Sensor 1 AHU in Occupied Mode | Output → BV-590 | | |
| main | — | Input | Sensor 1 AHU economizer enabled | Output → BV-591 | | |
| main | 10 | Or | oat_1 occupied or econ | Input 1 → BV-590 |  |  |
|  |  |  |  | Input 2 → BV-591 |  |  |
|  |  |  |  | Output → BV-592 |  |  |
| main | 20 | And | oat_1 intake conditions | Input 1 → BV-589 |  |  |
|  |  |  |  | Input 2 → BV-592 |  |  |
|  |  |  |  | Output → BV-593 |  |  |
| main | 30 | Or | oat_1 not intake or conditions met | Input 1 → BV-588 | ✓ |  |
|  |  |  |  | Input 2 → BV-593 |  |  |
|  |  |  |  | Output → BV-594 |  |  |
| main | 40 | And | oat_1 valid (5.1.5.1) | Input 1 → BV-587 |  |  |
|  |  |  |  | Input 2 → BV-594 |  |  |
|  |  |  |  | Output → BV-595 |  |  |
| main | — | Input | OAT sensor 2 | Output → AV-418 | | |
| main | — | Input | OAT sensor 2 healthy | Output → BV-596 | | |
| main | — | Input | OAT sensor 2 is an AHU intake sensor (Default Value - 0) | Output → BV-597 | | |
| main | — | Input | Sensor 2 AHU supply fan proven ON | Output → BV-598 | | |
| main | — | Input | Sensor 2 AHU in Occupied Mode | Output → BV-599 | | |
| main | — | Input | Sensor 2 AHU economizer enabled | Output → BV-600 | | |
| main | 50 | Or | oat_2 occupied or econ | Input 1 → BV-599 |  |  |
|  |  |  |  | Input 2 → BV-600 |  |  |
|  |  |  |  | Output → BV-601 |  |  |
| main | 60 | And | oat_2 intake conditions | Input 1 → BV-598 |  |  |
|  |  |  |  | Input 2 → BV-601 |  |  |
|  |  |  |  | Output → BV-602 |  |  |
| main | 70 | Or | oat_2 not intake or conditions met | Input 1 → BV-597 | ✓ |  |
|  |  |  |  | Input 2 → BV-602 |  |  |
|  |  |  |  | Output → BV-603 |  |  |
| main | 80 | And | oat_2 valid (5.1.5.1) | Input 1 → BV-596 |  |  |
|  |  |  |  | Input 2 → BV-603 |  |  |
|  |  |  |  | Output → BV-604 |  |  |
| main | — | Input | OAT sensor 3 | Output → AV-419 | | |
| main | — | Input | OAT sensor 3 healthy | Output → BV-605 | | |
| main | — | Input | OAT sensor 3 is an AHU intake sensor (Default Value - 0) | Output → BV-606 | | |
| main | — | Input | Sensor 3 AHU supply fan proven ON | Output → BV-607 | | |
| main | — | Input | Sensor 3 AHU in Occupied Mode | Output → BV-608 | | |
| main | — | Input | Sensor 3 AHU economizer enabled | Output → BV-609 | | |
| main | 90 | Or | oat_3 occupied or econ | Input 1 → BV-608 |  |  |
|  |  |  |  | Input 2 → BV-609 |  |  |
|  |  |  |  | Output → BV-610 |  |  |
| main | 100 | And | oat_3 intake conditions | Input 1 → BV-607 |  |  |
|  |  |  |  | Input 2 → BV-610 |  |  |
|  |  |  |  | Output → BV-611 |  |  |
| main | 110 | Or | oat_3 not intake or conditions met | Input 1 → BV-606 | ✓ |  |
|  |  |  |  | Input 2 → BV-611 |  |  |
|  |  |  |  | Output → BV-612 |  |  |
| main | 120 | And | oat_3 valid (5.1.5.1) | Input 1 → BV-605 |  |  |
|  |  |  |  | Input 2 → BV-612 |  |  |
|  |  |  |  | Output → BV-613 |  |  |
| main | — | Input | OAT sensor 4 | Output → AV-420 | | |
| main | — | Input | OAT sensor 4 healthy | Output → BV-614 | | |
| main | — | Input | OAT sensor 4 is an AHU intake sensor (Default Value - 0) | Output → BV-615 | | |
| main | — | Input | Sensor 4 AHU supply fan proven ON | Output → BV-616 | | |
| main | — | Input | Sensor 4 AHU in Occupied Mode | Output → BV-617 | | |
| main | — | Input | Sensor 4 AHU economizer enabled | Output → BV-618 | | |
| main | 130 | Or | oat_4 occupied or econ | Input 1 → BV-617 |  |  |
|  |  |  |  | Input 2 → BV-618 |  |  |
|  |  |  |  | Output → BV-619 |  |  |
| main | 140 | And | oat_4 intake conditions | Input 1 → BV-616 |  |  |
|  |  |  |  | Input 2 → BV-619 |  |  |
|  |  |  |  | Output → BV-620 |  |  |
| main | 150 | Or | oat_4 not intake or conditions met | Input 1 → BV-615 | ✓ |  |
|  |  |  |  | Input 2 → BV-620 |  |  |
|  |  |  |  | Output → BV-621 |  |  |
| main | 160 | And | oat_4 valid (5.1.5.1) | Input 1 → BV-614 |  |  |
|  |  |  |  | Input 2 → BV-621 |  |  |
|  |  |  |  | Output → BV-622 |  |  |
| main | 170 | Addition | oat_valid count | Input 1 → BV-595 |  |  |
|  |  |  |  | Input 2 → BV-604 |  |  |
|  |  |  |  | Input 3 → BV-613 |  |  |
|  |  |  |  | Input 4 → BV-622 |  |  |
|  |  |  |  | Output → AV-421 |  |  |
| main | 180 | Multiplication | oat_t x valid | Input → AV-417 |  |  |
|  |  |  |  | Multiplier → BV-595 |  |  |
|  |  |  |  | Output → AV-422 |  |  |
| main | 190 | Multiplication | oat_t x valid | Input → AV-418 |  |  |
|  |  |  |  | Multiplier → BV-604 |  |  |
|  |  |  |  | Output → AV-423 |  |  |
| main | 200 | Multiplication | oat_t x valid | Input → AV-419 |  |  |
|  |  |  |  | Multiplier → BV-613 |  |  |
|  |  |  |  | Output → AV-424 |  |  |
| main | 210 | Multiplication | oat_t x valid | Input → AV-420 |  |  |
|  |  |  |  | Multiplier → BV-622 |  |  |
|  |  |  |  | Output → AV-425 |  |  |
| main | 220 | Addition | oat_sum of valid | Input 1 → AV-422 |  |  |
|  |  |  |  | Input 2 → AV-423 |  |  |
|  |  |  |  | Input 3 → AV-424 |  |  |
|  |  |  |  | Input 4 → AV-425 |  |  |
|  |  |  |  | Output → AV-426 |  |  |
| main | 230 | Switch | oat_hi cand | Control → BV-595 |  |  |
|  |  |  |  | ON → AV-417 |  |  |
|  |  |  |  | OFF → -9999 |  |  |
|  |  |  |  | Output → AV-427 |  |  |
| main | 240 | Switch | oat_hi cand | Control → BV-604 |  |  |
|  |  |  |  | ON → AV-418 |  |  |
|  |  |  |  | OFF → -9999 |  |  |
|  |  |  |  | Output → AV-428 |  |  |
| main | 250 | Switch | oat_hi cand | Control → BV-613 |  |  |
|  |  |  |  | ON → AV-419 |  |  |
|  |  |  |  | OFF → -9999 |  |  |
|  |  |  |  | Output → AV-429 |  |  |
| main | 260 | Switch | oat_hi cand | Control → BV-622 |  |  |
|  |  |  |  | ON → AV-420 |  |  |
|  |  |  |  | OFF → -9999 |  |  |
|  |  |  |  | Output → AV-430 |  |  |
| main | 270 | Switch | oat_lo cand | Control → BV-595 |  |  |
|  |  |  |  | ON → AV-417 |  |  |
|  |  |  |  | OFF → 9999 |  |  |
|  |  |  |  | Output → AV-431 |  |  |
| main | 280 | Switch | oat_lo cand | Control → BV-604 |  |  |
|  |  |  |  | ON → AV-418 |  |  |
|  |  |  |  | OFF → 9999 |  |  |
|  |  |  |  | Output → AV-432 |  |  |
| main | 290 | Switch | oat_lo cand | Control → BV-613 |  |  |
|  |  |  |  | ON → AV-419 |  |  |
|  |  |  |  | OFF → 9999 |  |  |
|  |  |  |  | Output → AV-433 |  |  |
| main | 300 | Switch | oat_lo cand | Control → BV-622 |  |  |
|  |  |  |  | ON → AV-420 |  |  |
|  |  |  |  | OFF → 9999 |  |  |
|  |  |  |  | Output → AV-434 |  |  |
| main | 310 | HLL | oat_max valid | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-427 |  |  |
|  |  |  |  | Low Limit → AV-428 |  |  |
|  |  |  |  | Output → AV-435 |  |  |
| main | 320 | HLL | oat_max valid | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-435 |  |  |
|  |  |  |  | Low Limit → AV-429 |  |  |
|  |  |  |  | Output → AV-436 |  |  |
| main | 330 | HLL | oat_max valid | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-436 |  |  |
|  |  |  |  | Low Limit → AV-430 |  |  |
|  |  |  |  | Output → AV-437 |  |  |
| main | 340 | HLL | oat_min valid | High Limit → AV-432 |  |  |
|  |  |  |  | Input → AV-431 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-438 |  |  |
| main | 350 | HLL | oat_min valid | High Limit → AV-433 |  |  |
|  |  |  |  | Input → AV-438 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-439 |  |  |
| main | 360 | HLL | oat_min valid | High Limit → AV-434 |  |  |
|  |  |  |  | Input → AV-439 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-440 |  |  |
| main | 370 | Within | oat_>= 4 valid | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-421 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-623 |  |  |
| main | 380 | HLL | oat_count >= 1 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-421 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-441 |  |  |
| main | 390 | Division | oat_average of all valid | Input → AV-426 |  |  |
|  |  |  |  | Divisor → AV-441 |  |  |
|  |  |  |  | Output → AV-442 |  |  |
| main | 400 | Subtraction | oat_count - 2 | Input 1 → AV-421 |  |  |
|  |  |  |  | Input 2 → 2 |  |  |
|  |  |  |  | Output → AV-443 |  |  |
| main | 410 | HLL | oat_count-2 >= 1 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-443 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-444 |  |  |
| main | 420 | Subtraction | oat_sum - max | Input 1 → AV-426 |  |  |
|  |  |  |  | Input 2 → AV-437 |  |  |
|  |  |  |  | Output → AV-445 |  |  |
| main | 430 | Subtraction | oat_sum - max - min | Input 1 → AV-445 |  |  |
|  |  |  |  | Input 2 → AV-440 |  |  |
|  |  |  |  | Output → AV-446 |  |  |
| main | 440 | Division | oat_trimmed average | Input → AV-446 |  |  |
|  |  |  |  | Divisor → AV-444 |  |  |
|  |  |  |  | Output → AV-447 |  |  |
| main | 450 | Switch | oat_avg (discard hi/lo when >= 4) | Control → BV-623 |  |  |
|  |  |  |  | ON → AV-447 |  |  |
|  |  |  |  | OFF → AV-442 |  |  |
|  |  |  |  | Output → AV-448 |  |  |
| main | 460 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-421 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-624 |  |  |
| main | 470 | Transfer | oat_any valid | Input → BV-624 | ✓ |  |
|  |  |  |  | Output → BV-625 |  |  |
| main | — | Output | Global outdoor air temperature (5.1.5.2) | In → AV-262 | | |
| main | 480 | Switch | oat_global OAT (hold last if none valid) | Control → BV-625 |  |  |
|  |  |  |  | ON → AV-448 |  |  |
|  |  |  |  | OFF → AV-262 |  |  |
|  |  |  |  | Output → AV-262 |  |  |
| main | — | Output | Number of valid OAT sensors | In → AV-449 | | |
| main | 490 | Transfer | oat_valid count out | Input → AV-421 |  |  |
|  |  |  |  | Output → AV-449 |  |  |
| main | — | Input | Designated OAT sensor for this equipment (index) (Default Value - 1) | Output → AV-450 | | |
| main | 500 | Within | oat_pick 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-450 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-626 |  |  |
| main | 510 | Within | oat_pick 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-450 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-627 |  |  |
| main | 520 | Within | oat_pick 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-450 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-628 |  |  |
| main | 530 | Within | oat_pick 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-450 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-629 |  |  |
| main | 540 | Multiplication | oat_pick x t | Input → BV-626 |  |  |
|  |  |  |  | Multiplier → AV-417 |  |  |
|  |  |  |  | Output → AV-451 |  |  |
| main | 550 | Multiplication | oat_pick x t | Input → BV-627 |  |  |
|  |  |  |  | Multiplier → AV-418 |  |  |
|  |  |  |  | Output → AV-452 |  |  |
| main | 560 | Multiplication | oat_pick x t | Input → BV-628 |  |  |
|  |  |  |  | Multiplier → AV-419 |  |  |
|  |  |  |  | Output → AV-453 |  |  |
| main | 570 | Multiplication | oat_pick x t | Input → BV-629 |  |  |
|  |  |  |  | Multiplier → AV-420 |  |  |
|  |  |  |  | Output → AV-454 |  |  |
| main | 580 | Addition | oat_selected t | Input 1 → AV-451 |  |  |
|  |  |  |  | Input 2 → AV-452 |  |  |
|  |  |  |  | Input 3 → AV-453 |  |  |
|  |  |  |  | Input 4 → AV-454 |  |  |
|  |  |  |  | Output → AV-455 |  |  |
| main | 590 | Multiplication | oat_pick x valid | Input → BV-626 |  |  |
|  |  |  |  | Multiplier → BV-595 |  |  |
|  |  |  |  | Output → AV-456 |  |  |
| main | 600 | Multiplication | oat_pick x valid | Input → BV-627 |  |  |
|  |  |  |  | Multiplier → BV-604 |  |  |
|  |  |  |  | Output → AV-457 |  |  |
| main | 610 | Multiplication | oat_pick x valid | Input → BV-628 |  |  |
|  |  |  |  | Multiplier → BV-613 |  |  |
|  |  |  |  | Output → AV-458 |  |  |
| main | 620 | Multiplication | oat_pick x valid | Input → BV-629 |  |  |
|  |  |  |  | Multiplier → BV-622 |  |  |
|  |  |  |  | Output → AV-459 |  |  |
| main | 630 | Addition | oat_selected valid | Input 1 → AV-456 |  |  |
|  |  |  |  | Input 2 → AV-457 |  |  |
|  |  |  |  | Input 3 → AV-458 |  |  |
|  |  |  |  | Input 4 → AV-459 |  |  |
|  |  |  |  | Output → AV-460 |  |  |
| main | — | Output | OAT for the equipment being controlled (5.1.5) | In → AV-461 | | |
| main | 640 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-460 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-630 |  |  |
| main | 650 | Transfer | oat_selected valid? | Input → BV-630 | ✓ |  |
|  |  |  |  | Output → BV-631 |  |  |
| main | 660 | Switch | oat_equipment OAT | Control → BV-631 |  |  |
|  |  |  |  | ON → AV-455 |  |  |
|  |  |  |  | OFF → AV-262 |  |  |
|  |  |  |  | Output → AV-461 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | sensors 10,20,30,40 valid | global 25 |
| 2 | sensor 4 invalid | global 20 |
| 3 | intake sensor, fan off | invalid |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Sensor health (`ok_i`) is an input; no range check beyond that.
- 2. With no valid sensor the last value is held (standard silent).
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
