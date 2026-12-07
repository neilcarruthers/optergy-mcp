# g36_staging_boiler2  - Equipment staging (boilers/chillers behaviour)
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.15.5.b.1.iii, 5.1.15.5.b.2.ii (p.49-52)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_staging_boiler2`), 85 logic blocks, validator errors 0, warnings 18 (18 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Same macro in boiler mode: external fault inputs (safety shutdown etc.), alarming boiler commanded OFF at the same moment the next one is commanded ON, no hand detection.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.15.5.b.1.iii.a | Boiler fault input `ext_fault_i` (safety shutdown via network or hardwired contact). Optional (b) valve feedback and (c) low-output fault: macro `boiler_fault()` (program g36_equip_proof). |
| 5.1.15.5.b.2.ii.a-b | Faulted boiler is sent to the last position and commanded OFF while the next in order is commanded ON; repeats if that one also faults. |
| 5.1.15.5.b.2.ii.c | If every boiler has been tried the most recently alarmed ones stay commanded ON: alarming boilers are ordered newest first, so with all in alarm the most recent ones fill the called stages. |
| 5.1.15.5.b.2.ii.d-e | Non-alarming follow even wear; an alarming boiler runs when the order and stage call for it. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-372 | IN | Number of devices called for by the current stage | # | 0 |  |
| BV-493 | IN | Equipment 1 status |  | 0 |  |
| BV-494 | IN | Equipment 2 status |  | 0 |  |
| BV-495 | IN | Operator alarm acknowledgment |  | 0 |  |
| BV-496 | IN | Equipment 1 external fault |  | 0 |  |
| BV-497 | IN | Equipment 2 external fault |  | 0 |  |
| BV-498 | IN | Equipment in maintenance mode (5.1.12.2.a) |  | 0 |  |
| BV-501 | IN | Reset Staging Runtime 1 |  | 0 |  |
| BV-517 | IN | Reset Staging Runtime 2 |  | 0 |  |
| BV-539 | IN | Manual staging order enable |  | 0 |  |
| AV-376 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_1_f] (Default Value - 2) |  | 2 |  |
| AV-377 | PAR | Alarm entry delay [st_1_f] (Default Value - 0 s) | s | 0 |  |
| AV-378 | PAR | Alarm exit hysteresis time [st_1_f] (Default Value - 5 s) | s | 5 |  |
| AV-379 | PAR | Alarm post-exit suppression period [st_1_f] (Default Value - 5 min) | min | 5 |  |
| AV-384 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_2_f] (Default Value - 2) |  | 2 |  |
| AV-385 | PAR | Alarm entry delay [st_2_f] (Default Value - 0 s) | s | 0 |  |
| AV-386 | PAR | Alarm exit hysteresis time [st_2_f] (Default Value - 5 s) | s | 5 |  |
| AV-387 | PAR | Alarm post-exit suppression period [st_2_f] (Default Value - 5 min) | min | 5 |  |
| AV-398 | PAR | Manual staging position 1 (Default Value - 1 #) | # | 1 |  |
| AV-400 | PAR | Manual staging position 2 (Default Value - 2 #) | # | 2 |  |
| BV-502 | PAR | Alarm latching (1 = needs acknowledgment) [st_1_f] (Default Value - 1) |  | 1 |  |
| BV-518 | PAR | Alarm latching (1 = needs acknowledgment) [st_2_f] (Default Value - 1) |  | 1 |  |
| AV-373 | OUT | Lifetime Runtime 1 | h |  |  |
| AV-375 | OUT | Staging Runtime 1 | h |  |  |
| AV-381 | OUT | Lifetime Runtime 2 | h |  |  |
| AV-383 | OUT | Staging Runtime 2 | h |  |  |
| AV-399 | OUT | Manual staging position 1 in effect (initial value 1) | # |  |  |
| AV-401 | OUT | Manual staging position 2 in effect (initial value 2) | # |  |  |
| AV-402 | OUT | Staging order position of device 1 (1 = lead) | # |  |  |
| AV-403 | OUT | Staging order position of device 2 (1 = lead) | # |  |  |
| BV-515 | OUT | Equipment 1 fault alarm (announced) |  |  |  |
| BV-516 | OUT | Equipment 1 fault alarm (logged, including suppressed) |  |  |  |
| BV-531 | OUT | Equipment 2 fault alarm (announced) |  |  |  |
| BV-532 | OUT | Equipment 2 fault alarm (logged, including suppressed) |  |  |  |
| BV-565 | OUT | Equipment 1 start command |  |  |  |
| BV-566 | OUT | Equipment 2 start command |  |  |  |
| AV-374 | scratch | st_staging baseline 1 | h |  |  |
| AV-380 | scratch | st_1_f_post-exit period s |  |  |  |
| AV-382 | scratch | st_staging baseline 2 | h |  |  |
| AV-388 | scratch | st_2_f_post-exit period s |  |  |  |
| AV-389 | scratch | st_alarm counter |  |  |  |
| AV-390 | scratch | Addition 390 |  |  |  |
| AV-391 | scratch | st_alarm sequence 1 |  |  |  |
| AV-392 | scratch | st_ctr + 1 |  |  |  |
| AV-393 | scratch | st_seq 1 value |  |  |  |
| AV-394 | scratch | st_alarm sequence 2 |  |  |  |
| AV-395 | scratch | st_ctr + 1 |  |  |  |
| AV-396 | scratch | st_seq 2 value |  |  |  |
| AV-397 | scratch | st_previous stage count |  |  |  |
| AV-404 | scratch | st_proven non-alarming count |  |  |  |
| BV-499 | scratch | st_command 1 |  |  |  |
| BV-500 | scratch | st_command 2 |  |  |  |
| BV-503 | scratch | st_1_f_alarm state (self feedback) |  |  |  |
| BV-504 | scratch | st_1_f_post-exit suppression timer |  |  |  |
| BV-505 | scratch | st_1_f_in post-exit suppression |  |  |  |
| BV-506 | scratch | st_1_f_condition gated |  |  |  |
| BV-507 | scratch | st_1_f_entry delay |  |  |  |
| BV-508 | scratch | st_1_f_exit hysteresis |  |  |  |
| BV-509 | scratch | st_1_f_acknowledged while active (self feedback) |  |  |  |
| BV-510 | scratch | st_1_f_ack now or earlier |  |  |  |
| BV-511 | scratch | st_1_f_acknowledged and cleared |  |  |  |
| BV-512 | scratch | st_1_f_latched alarm |  |  |  |
| BV-513 | scratch | st_1_f_ack while active |  |  |  |
| BV-514 | scratch | st_1_f_alarm announced |  |  |  |
| BV-519 | scratch | st_2_f_alarm state (self feedback) |  |  |  |
| BV-520 | scratch | st_2_f_post-exit suppression timer |  |  |  |
| BV-521 | scratch | st_2_f_in post-exit suppression |  |  |  |
| BV-522 | scratch | st_2_f_condition gated |  |  |  |
| BV-523 | scratch | st_2_f_entry delay |  |  |  |
| BV-524 | scratch | st_2_f_exit hysteresis |  |  |  |
| BV-525 | scratch | st_2_f_acknowledged while active (self feedback) |  |  |  |
| BV-526 | scratch | st_2_f_ack now or earlier |  |  |  |
| BV-527 | scratch | st_2_f_acknowledged and cleared |  |  |  |
| BV-528 | scratch | st_2_f_latched alarm |  |  |  |
| BV-529 | scratch | st_2_f_ack while active |  |  |  |
| BV-530 | scratch | st_2_f_alarm announced |  |  |  |
| BV-533 | scratch | st_alarm 1 rising |  |  |  |
| BV-534 | scratch | st_alarm 2 rising |  |  |  |
| BV-535 | scratch | x <= y |  |  |  |
| BV-536 | scratch | st_seq 1 already set |  |  |  |
| BV-537 | scratch | x <= y |  |  |  |
| BV-538 | scratch | st_seq 2 already set |  |  |  |
| BV-540 | scratch | x <= y |  |  |  |
| BV-541 | scratch | x > y |  |  |  |
| BV-542 | scratch | x >= y |  |  |  |
| BV-543 | scratch | x < y |  |  |  |
| BV-544 | scratch | st_stage count changed |  |  |  |
| BV-545 | scratch | st_1/2 alarm state differs |  |  |  |
| BV-546 | scratch | st_j normal, i alarming |  |  |  |
| BV-547 | scratch | st_same class |  |  |  |
| BV-548 | scratch | st_alarmed later or same |  |  |  |
| BV-549 | scratch | st_manual position j <= i |  |  |  |
| BV-550 | scratch | st_j on, i off |  |  |  |
| BV-551 | scratch | st_on/off differs |  |  |  |
| BV-552 | scratch | st_same on/off state |  |  |  |
| BV-553 | scratch | st_staging hours j <= i |  |  |  |
| BV-554 | scratch | st_same state, fewer hours |  |  |  |
| BV-555 | scratch | st_automatic order |  |  |  |
| BV-556 | scratch | st_normal-class order |  |  |  |
| BV-557 | scratch | st_within-class order |  |  |  |
| BV-558 | scratch | st_same class and ordered |  |  |  |
| BV-559 | scratch | st_1 precedes 2 |  |  |  |
| BV-560 | scratch | st_2 precedes 1 (reversed) |  |  |  |
| BV-561 | scratch | st_1 proven and not in alarm |  |  |  |
| BV-562 | scratch | st_2 proven and not in alarm |  |  |  |
| BV-563 | scratch | st_1 within called quantity |  |  |  |
| BV-564 | scratch | st_2 within called quantity |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-850 | 85 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Number of devices called for by the current stage | Output → AV-372 | | |
| main | — | Input | Equipment 1 status | Output → BV-493 | | |
| main | — | Input | Equipment 2 status | Output → BV-494 | | |
| main | — | Input | Operator alarm acknowledgment | Output → BV-495 | | |
| main | — | Input | Equipment 1 external fault | Output → BV-496 | | |
| main | — | Input | Equipment 2 external fault | Output → BV-497 | | |
| main | — | Input | Equipment in maintenance mode (5.1.12.2.a) | Output → BV-498 | | |
| main | — | Output | Lifetime Runtime 1 | In → AV-373 | | |
| main | 10 | Runtime | st_lifetime runtime 1 (not resettable) | Input → BV-493 |  |  |
|  |  |  |  | Output → AV-373 |  |  |
| main | — | Input | Reset Staging Runtime 1 | Output → BV-501 | | |
| main | — | Output | Staging Runtime 1 | In → AV-375 | | |
| main | 20 | Subtraction | st_staging runtime 1 | Input 1 → AV-373 |  |  |
|  |  |  |  | Input 2 → AV-374 |  |  |
|  |  |  |  | Output → AV-375 |  |  |
| main | 30 | Switch | st_staging baseline 1 (operator reset) | Control → BV-501 |  |  |
|  |  |  |  | ON → AV-373 |  |  |
|  |  |  |  | OFF → AV-374 |  |  |
|  |  |  |  | Output → AV-374 |  |  |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_1_f] (Default Value - 2) | Output → AV-376 | | |
| main | — | Input | Alarm entry delay [st_1_f] (Default Value - 0) | Output → AV-377 | | |
| main | — | Input | Alarm exit hysteresis time [st_1_f] (Default Value - 5) | Output → AV-378 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [st_1_f] (Default Value - 1) | Output → BV-502 | | |
| main | — | Input | Alarm post-exit suppression period [st_1_f] (Default Value - 5) | Output → AV-379 | | |
| main | 40 | Multiplication | st_1_f_post-exit period s | Input → AV-379 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-380 |  |  |
| main | 50 | DOB | st_1_f_post-exit suppression timer | Delay (sec) → AV-380 |  |  |
|  |  |  |  | Input → BV-503 |  |  |
|  |  |  |  | Output → BV-504 |  |  |
| main | 60 | And | st_1_f_in post-exit suppression | Input 1 → BV-504 |  |  |
|  |  |  |  | Input 2 → BV-503 | ✓ |  |
|  |  |  |  | Output → BV-505 |  |  |
| main | 70 | And | st_1_f_condition gated | Input 1 → BV-496 |  |  |
|  |  |  |  | Input 2 → BV-505 | ✓ |  |
|  |  |  |  | Output → BV-506 |  |  |
| main | 80 | DOM | st_1_f_entry delay | Delay (sec) → AV-377 |  |  |
|  |  |  |  | Input → BV-506 |  |  |
|  |  |  |  | Output → BV-507 |  |  |
| main | 90 | DOB | st_1_f_exit hysteresis | Delay (sec) → AV-378 |  |  |
|  |  |  |  | Input → BV-507 |  |  |
|  |  |  |  | Output → BV-508 |  |  |
| main | 100 | Or | st_1_f_ack now or earlier | Input 1 → BV-495 |  |  |
|  |  |  |  | Input 2 → BV-509 |  |  |
|  |  |  |  | Output → BV-510 |  |  |
| main | 110 | And | st_1_f_acknowledged and cleared | Input 1 → BV-510 |  |  |
|  |  |  |  | Input 2 → BV-508 | ✓ |  |
|  |  |  |  | Output → BV-511 |  |  |
| main | 120 | Latch | st_1_f_latched alarm | SET → BV-508 |  |  |
|  |  |  |  | RESET → BV-511 |  |  |
|  |  |  |  | Output → BV-512 |  |  |
| main | 130 | And | st_1_f_ack while active | Input 1 → BV-495 |  |  |
|  |  |  |  | Input 2 → BV-508 |  |  |
|  |  |  |  | Output → BV-513 |  |  |
| main | 140 | Latch | st_1_f_ack memory | SET → BV-513 |  |  |
|  |  |  |  | RESET → BV-512 | ✓ |  |
|  |  |  |  | Output → BV-509 |  |  |
| main | 150 | Switch | st_1_f_alarm logged state | Control → BV-502 |  |  |
|  |  |  |  | ON → BV-512 |  |  |
|  |  |  |  | OFF → BV-508 |  |  |
|  |  |  |  | Output → BV-503 |  |  |
| main | 160 | And | st_1_f_alarm announced | Input 1 → BV-503 |  |  |
|  |  |  |  | Input 2 → BV-498 | ✓ |  |
|  |  |  |  | Output → BV-514 |  |  |
| main | — | Output | Equipment 1 fault alarm (announced) | In → BV-515 | | |
| main | 170 | Transfer | st_1_f_announced out | Input → BV-514 |  |  |
|  |  |  |  | Output → BV-515 |  |  |
| main | — | Output | Equipment 1 fault alarm (logged, including suppressed) | In → BV-516 | | |
| main | 180 | Transfer | st_1_f_logged out | Input → BV-503 |  |  |
|  |  |  |  | Output → BV-516 |  |  |
| main | — | Output | Lifetime Runtime 2 | In → AV-381 | | |
| main | 190 | Runtime | st_lifetime runtime 2 (not resettable) | Input → BV-494 |  |  |
|  |  |  |  | Output → AV-381 |  |  |
| main | — | Input | Reset Staging Runtime 2 | Output → BV-517 | | |
| main | — | Output | Staging Runtime 2 | In → AV-383 | | |
| main | 200 | Subtraction | st_staging runtime 2 | Input 1 → AV-381 |  |  |
|  |  |  |  | Input 2 → AV-382 |  |  |
|  |  |  |  | Output → AV-383 |  |  |
| main | 210 | Switch | st_staging baseline 2 (operator reset) | Control → BV-517 |  |  |
|  |  |  |  | ON → AV-381 |  |  |
|  |  |  |  | OFF → AV-382 |  |  |
|  |  |  |  | Output → AV-382 |  |  |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_2_f] (Default Value - 2) | Output → AV-384 | | |
| main | — | Input | Alarm entry delay [st_2_f] (Default Value - 0) | Output → AV-385 | | |
| main | — | Input | Alarm exit hysteresis time [st_2_f] (Default Value - 5) | Output → AV-386 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [st_2_f] (Default Value - 1) | Output → BV-518 | | |
| main | — | Input | Alarm post-exit suppression period [st_2_f] (Default Value - 5) | Output → AV-387 | | |
| main | 220 | Multiplication | st_2_f_post-exit period s | Input → AV-387 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-388 |  |  |
| main | 230 | DOB | st_2_f_post-exit suppression timer | Delay (sec) → AV-388 |  |  |
|  |  |  |  | Input → BV-519 |  |  |
|  |  |  |  | Output → BV-520 |  |  |
| main | 240 | And | st_2_f_in post-exit suppression | Input 1 → BV-520 |  |  |
|  |  |  |  | Input 2 → BV-519 | ✓ |  |
|  |  |  |  | Output → BV-521 |  |  |
| main | 250 | And | st_2_f_condition gated | Input 1 → BV-497 |  |  |
|  |  |  |  | Input 2 → BV-521 | ✓ |  |
|  |  |  |  | Output → BV-522 |  |  |
| main | 260 | DOM | st_2_f_entry delay | Delay (sec) → AV-385 |  |  |
|  |  |  |  | Input → BV-522 |  |  |
|  |  |  |  | Output → BV-523 |  |  |
| main | 270 | DOB | st_2_f_exit hysteresis | Delay (sec) → AV-386 |  |  |
|  |  |  |  | Input → BV-523 |  |  |
|  |  |  |  | Output → BV-524 |  |  |
| main | 280 | Or | st_2_f_ack now or earlier | Input 1 → BV-495 |  |  |
|  |  |  |  | Input 2 → BV-525 |  |  |
|  |  |  |  | Output → BV-526 |  |  |
| main | 290 | And | st_2_f_acknowledged and cleared | Input 1 → BV-526 |  |  |
|  |  |  |  | Input 2 → BV-524 | ✓ |  |
|  |  |  |  | Output → BV-527 |  |  |
| main | 300 | Latch | st_2_f_latched alarm | SET → BV-524 |  |  |
|  |  |  |  | RESET → BV-527 |  |  |
|  |  |  |  | Output → BV-528 |  |  |
| main | 310 | And | st_2_f_ack while active | Input 1 → BV-495 |  |  |
|  |  |  |  | Input 2 → BV-524 |  |  |
|  |  |  |  | Output → BV-529 |  |  |
| main | 320 | Latch | st_2_f_ack memory | SET → BV-529 |  |  |
|  |  |  |  | RESET → BV-528 | ✓ |  |
|  |  |  |  | Output → BV-525 |  |  |
| main | 330 | Switch | st_2_f_alarm logged state | Control → BV-518 |  |  |
|  |  |  |  | ON → BV-528 |  |  |
|  |  |  |  | OFF → BV-524 |  |  |
|  |  |  |  | Output → BV-519 |  |  |
| main | 340 | And | st_2_f_alarm announced | Input 1 → BV-519 |  |  |
|  |  |  |  | Input 2 → BV-498 | ✓ |  |
|  |  |  |  | Output → BV-530 |  |  |
| main | — | Output | Equipment 2 fault alarm (announced) | In → BV-531 | | |
| main | 350 | Transfer | st_2_f_announced out | Input → BV-530 |  |  |
|  |  |  |  | Output → BV-531 |  |  |
| main | — | Output | Equipment 2 fault alarm (logged, including suppressed) | In → BV-532 | | |
| main | 360 | Transfer | st_2_f_logged out | Input → BV-519 |  |  |
|  |  |  |  | Output → BV-532 |  |  |
| main | 370 | SingleShot | st_alarm 1 rising | Input → BV-516 |  |  |
|  |  |  |  | Output → BV-533 |  |  |
| main | 380 | SingleShot | st_alarm 2 rising | Input → BV-532 |  |  |
|  |  |  |  | Output → BV-534 |  |  |
| main | 390 | Addition |  | Input 1 → BV-533 |  |  |
|  |  |  |  | Input 2 → BV-534 |  |  |
|  |  |  |  | Output → AV-390 |  |  |
| main | 400 | Addition | st_alarm counter + new alarms | Input 1 → AV-389 |  |  |
|  |  |  |  | Input 2 → AV-390 |  |  |
|  |  |  |  | Output → AV-389 |  |  |
| main | 410 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-391 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-535 |  |  |
| main | 420 | Transfer | st_seq 1 already set | Input → BV-535 | ✓ |  |
|  |  |  |  | Output → BV-536 |  |  |
| main | 430 | Addition | st_ctr + 1 | Input 1 → AV-389 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-392 |  |  |
| main | 440 | Switch | st_seq 1 value | Control → BV-536 |  |  |
|  |  |  |  | ON → AV-391 |  |  |
|  |  |  |  | OFF → AV-392 |  |  |
|  |  |  |  | Output → AV-393 |  |  |
| main | 450 | Switch | st_alarm sequence 1 | Control → BV-516 |  |  |
|  |  |  |  | ON → AV-393 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-391 |  |  |
| main | 460 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-394 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-537 |  |  |
| main | 470 | Transfer | st_seq 2 already set | Input → BV-537 | ✓ |  |
|  |  |  |  | Output → BV-538 |  |  |
| main | 480 | Addition | st_ctr + 1 | Input 1 → AV-389 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-395 |  |  |
| main | 490 | Switch | st_seq 2 value | Control → BV-538 |  |  |
|  |  |  |  | ON → AV-394 |  |  |
|  |  |  |  | OFF → AV-395 |  |  |
|  |  |  |  | Output → AV-396 |  |  |
| main | 500 | Switch | st_alarm sequence 2 | Control → BV-532 |  |  |
|  |  |  |  | ON → AV-396 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-394 |  |  |
| main | — | Input | Manual staging order enable | Output → BV-539 | | |
| main | 510 | Within | x <= y | High Limit → AV-397 |  |  |
|  |  |  |  | Input → AV-372 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-540 |  |  |
| main | 520 | Transfer | x > y | Input → BV-540 | ✓ |  |
|  |  |  |  | Output → BV-541 |  |  |
| main | 530 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-372 |  |  |
|  |  |  |  | Low Limit → AV-397 |  |  |
|  |  |  |  | Output → BV-542 |  |  |
| main | 540 | Transfer | x < y | Input → BV-542 | ✓ |  |
|  |  |  |  | Output → BV-543 |  |  |
| main | 550 | Or | st_stage count changed | Input 1 → BV-541 |  |  |
|  |  |  |  | Input 2 → BV-543 |  |  |
|  |  |  |  | Output → BV-544 |  |  |
| main | — | Input | Manual staging position 1 (Default Value - 1) | Output → AV-398 | | |
| main | — | Output | Manual staging position 1 in effect (initial value 1) | In → AV-399 | | |
| main | 560 | Switch | st_manual position 1 at staging event | Control → BV-544 |  |  |
|  |  |  |  | ON → AV-398 |  |  |
|  |  |  |  | OFF → AV-399 |  |  |
|  |  |  |  | Output → AV-399 |  |  |
| main | — | Input | Manual staging position 2 (Default Value - 2) | Output → AV-400 | | |
| main | — | Output | Manual staging position 2 in effect (initial value 2) | In → AV-401 | | |
| main | 570 | Switch | st_manual position 2 at staging event | Control → BV-544 |  |  |
|  |  |  |  | ON → AV-400 |  |  |
|  |  |  |  | OFF → AV-401 |  |  |
|  |  |  |  | Output → AV-401 |  |  |
| main | 580 | Xor | st_1/2 alarm state differs | Input 1 → BV-516 |  |  |
|  |  |  |  | Input 2 → BV-532 |  |  |
|  |  |  |  | Output → BV-545 |  |  |
| main | 590 | And | st_j normal, i alarming | Input 1 → BV-516 | ✓ |  |
|  |  |  |  | Input 2 → BV-532 |  |  |
|  |  |  |  | Output → BV-546 |  |  |
| main | 600 | Transfer | st_same class | Input → BV-545 | ✓ |  |
|  |  |  |  | Output → BV-547 |  |  |
| main | 610 | Within | st_alarmed later or same | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-391 |  |  |
|  |  |  |  | Low Limit → AV-394 |  |  |
|  |  |  |  | Output → BV-548 |  |  |
| main | 620 | Within | st_manual position j <= i | High Limit → AV-401 |  |  |
|  |  |  |  | Input → AV-399 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-549 |  |  |
| main | 630 | And | st_j on, i off | Input 1 → BV-499 |  |  |
|  |  |  |  | Input 2 → BV-500 | ✓ |  |
|  |  |  |  | Output → BV-550 |  |  |
| main | 640 | Xor | st_on/off differs | Input 1 → BV-499 |  |  |
|  |  |  |  | Input 2 → BV-500 |  |  |
|  |  |  |  | Output → BV-551 |  |  |
| main | 650 | Transfer | st_same on/off state | Input → BV-551 | ✓ |  |
|  |  |  |  | Output → BV-552 |  |  |
| main | 660 | Within | st_staging hours j <= i | High Limit → AV-383 |  |  |
|  |  |  |  | Input → AV-375 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-553 |  |  |
| main | 670 | And | st_same state, fewer hours | Input 1 → BV-552 |  |  |
|  |  |  |  | Input 2 → BV-553 |  |  |
|  |  |  |  | Output → BV-554 |  |  |
| main | 680 | Or | st_automatic order | Input 1 → BV-550 |  |  |
|  |  |  |  | Input 2 → BV-554 |  |  |
|  |  |  |  | Output → BV-555 |  |  |
| main | 690 | Switch | st_normal-class order | Control → BV-539 |  |  |
|  |  |  |  | ON → BV-549 |  |  |
|  |  |  |  | OFF → BV-555 |  |  |
|  |  |  |  | Output → BV-556 |  |  |
| main | 700 | Switch | st_within-class order | Control → BV-532 |  |  |
|  |  |  |  | ON → BV-548 |  |  |
|  |  |  |  | OFF → BV-556 |  |  |
|  |  |  |  | Output → BV-557 |  |  |
| main | 710 | And | st_same class and ordered | Input 1 → BV-547 |  |  |
|  |  |  |  | Input 2 → BV-557 |  |  |
|  |  |  |  | Output → BV-558 |  |  |
| main | 720 | Or | st_1 precedes 2 | Input 1 → BV-546 |  |  |
|  |  |  |  | Input 2 → BV-558 |  |  |
|  |  |  |  | Output → BV-559 |  |  |
| main | 730 | Transfer | st_2 precedes 1 (reversed) | Input → BV-559 | ✓ |  |
|  |  |  |  | Output → BV-560 |  |  |
| main | — | Output | Staging order position of device 1 (1 = lead) | In → AV-402 | | |
| main | 740 | Addition | st_rank 1 | Input 1 → BV-560 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-402 |  |  |
| main | — | Output | Staging order position of device 2 (1 = lead) | In → AV-403 | | |
| main | 750 | Addition | st_rank 2 | Input 1 → BV-559 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-403 |  |  |
| main | 760 | And | st_1 proven and not in alarm | Input 1 → BV-493 |  |  |
|  |  |  |  | Input 2 → BV-516 | ✓ |  |
|  |  |  |  | Output → BV-561 |  |  |
| main | 770 | And | st_2 proven and not in alarm | Input 1 → BV-494 |  |  |
|  |  |  |  | Input 2 → BV-532 | ✓ |  |
|  |  |  |  | Output → BV-562 |  |  |
| main | 780 | Addition | st_proven non-alarming count | Input 1 → BV-561 |  |  |
|  |  |  |  | Input 2 → BV-562 |  |  |
|  |  |  |  | Output → AV-404 |  |  |
| main | 790 | Within | st_1 within called quantity | High Limit → AV-372 |  |  |
|  |  |  |  | Input → AV-402 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-563 |  |  |
| main | 800 | Transfer | st_command 1 | Input → BV-563 |  |  |
|  |  |  |  | Output → BV-499 |  |  |
| main | 810 | Within | st_2 within called quantity | High Limit → AV-372 |  |  |
|  |  |  |  | Input → AV-403 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-564 |  |  |
| main | 820 | Transfer | st_command 2 | Input → BV-564 |  |  |
|  |  |  |  | Output → BV-500 |  |  |
| main | — | Output | Equipment 1 start command | In → BV-565 | | |
| main | 830 | Transfer | st_command out 1 | Input → BV-499 |  |  |
|  |  |  |  | Output → BV-565 |  |  |
| main | — | Output | Equipment 2 start command | In → BV-566 | | |
| main | 840 | Transfer | st_command out 2 | Input → BV-500 |  |  |
|  |  |  |  | Output → BV-566 |  |  |
| main | 850 | Transfer | st_store stage count (last) | Input → AV-372 |  |  |
|  |  |  |  | Output → AV-397 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | 4 boilers, stage 2, safety trip boiler 1 | cmd 1 off, boiler 3 on, order 2,3,4,1 |
| 2 | all trip | boilers 2 and 4 remain on |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Ambiguity: the standard's own 4-boiler example ends with order B, D, A, C while the rule text (most recent remains ON) is implemented as newest-first (B, D, C, A). The two agree on which boilers stay ON (B and D); only the order of the two oldest alarms differs.
- 2. Defaults for the three optional boiler fault conditions: 90 s valve, 8.3 K / 15 min, 6 K (p.50).
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
