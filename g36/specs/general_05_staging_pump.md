# g36_staging_pump2  - Equipment staging, rotation, fault and hand handling (fans/pumps/towers)
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.15.1-5.1.15.5 (p.48-52), 5.1.12 alarms, 5.1.19.7 (p.56)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_staging_pump2`), 141 logic blocks, validator errors 0, warnings 34 (34 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

`staging()` macro for n >= 2 identical parallel devices; this instance is 2 pumps (the test suite also runs 3 and 4 devices). Command outputs follow the staging order and the stage count.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.15.2.a | Lifetime Runtime per device: Runtime block on the status; no reset input. |
| 5.1.15.2.b | Staging Runtime per device = Lifetime - baseline; the operator reset BV copies Lifetime into the baseline. |
| 5.1.15.3/.4.a | Order: devices ON precede devices OFF; among devices in the same state fewer Staging Runtime hours first (ties: lower index). Rank is recomputed continuously, so ON devices are never swapped for runtime equalisation; the 3-pump example of p.48-49 is reproduced. |
| 5.1.15.5.b.1.i | Fan/pump fault: status not matching the command for 3 s after a 15 s delay while commanded ON -> Level 2 alarm (latching default, not suppressible by 5.1.19.7.b). |
| 5.1.15.5.b.2.i.a-b | Next device in the order is commanded ON while the alarming device stays ON, until the number of proven non-alarming devices reaches the stage count. |
| 5.1.15.5.b.2.i.c-e | Alarming devices go to the last positions, older alarms first (reverse chronological: most recent last); non-alarming follow the even-wear rule; an alarming device runs when the order and stage count call for it. |
| 5.1.15.5.c.1.i | Hand operation: status ON for 15 s after 60 s with the command OFF -> Level 4 alarm and the device is made the lead device. |
| 5.1.15.5.a | Manual staging order (enable BV + position per device) overrides the even-wear order only inside the normal class; the positions are taken over when the stage count changes (normal staging event). Alarm and hand logic still prevail. |
| 5.1.15.1 | Command = rank <= stage count (OR alarming device kept on as above). |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-321 | IN | Number of devices called for by the current stage | # | 0 |  |
| BV-363 | IN | Equipment 1 status |  | 0 |  |
| BV-364 | IN | Equipment 2 status |  | 0 |  |
| BV-365 | IN | Operator alarm acknowledgment |  | 0 |  |
| BV-366 | IN | Equipment in maintenance mode (5.1.12.2.a) |  | 0 |  |
| BV-369 | IN | Reset Staging Runtime 1 |  | 0 |  |
| BV-393 | IN | Acknowledge alarm [st_1_h] |  | 0 |  |
| BV-409 | IN | Reset Staging Runtime 2 |  | 0 |  |
| BV-433 | IN | Acknowledge alarm [st_2_h] |  | 0 |  |
| BV-455 | IN | Manual staging order enable |  | 0 |  |
| AV-325 | PAR | Fault: wait after command ON [st_1] (Default Value - 15 s) | s | 15 |  |
| AV-326 | PAR | Fault: status mismatch confirm [st_1] (Default Value - 3 s) | s | 3 |  |
| AV-327 | PAR | Hand: wait after command OFF [st_1] (Default Value - 60 s) | s | 60 |  |
| AV-328 | PAR | Hand: status ON confirm [st_1] (Default Value - 15 s) | s | 15 |  |
| AV-329 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_1_f] (Default Value - 2) |  | 2 |  |
| AV-330 | PAR | Alarm entry delay [st_1_f] (Default Value - 0 s) | s | 0 |  |
| AV-331 | PAR | Alarm exit hysteresis time [st_1_f] (Default Value - 5 s) | s | 5 |  |
| AV-332 | PAR | Alarm post-exit suppression period [st_1_f] (Default Value - 5 min) | min | 5 |  |
| AV-334 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_1_h] (Default Value - 4) |  | 4 |  |
| AV-335 | PAR | Alarm entry delay [st_1_h] (Default Value - 0 s) | s | 0 |  |
| AV-336 | PAR | Alarm exit hysteresis time [st_1_h] (Default Value - 5 s) | s | 5 |  |
| AV-337 | PAR | Alarm post-exit suppression period [st_1_h] (Default Value - 10080 min) | min | 10080 |  |
| AV-342 | PAR | Fault: wait after command ON [st_2] (Default Value - 15 s) | s | 15 |  |
| AV-343 | PAR | Fault: status mismatch confirm [st_2] (Default Value - 3 s) | s | 3 |  |
| AV-344 | PAR | Hand: wait after command OFF [st_2] (Default Value - 60 s) | s | 60 |  |
| AV-345 | PAR | Hand: status ON confirm [st_2] (Default Value - 15 s) | s | 15 |  |
| AV-346 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_2_f] (Default Value - 2) |  | 2 |  |
| AV-347 | PAR | Alarm entry delay [st_2_f] (Default Value - 0 s) | s | 0 |  |
| AV-348 | PAR | Alarm exit hysteresis time [st_2_f] (Default Value - 5 s) | s | 5 |  |
| AV-349 | PAR | Alarm post-exit suppression period [st_2_f] (Default Value - 5 min) | min | 5 |  |
| AV-351 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_2_h] (Default Value - 4) |  | 4 |  |
| AV-352 | PAR | Alarm entry delay [st_2_h] (Default Value - 0 s) | s | 0 |  |
| AV-353 | PAR | Alarm exit hysteresis time [st_2_h] (Default Value - 5 s) | s | 5 |  |
| AV-354 | PAR | Alarm post-exit suppression period [st_2_h] (Default Value - 10080 min) | min | 10080 |  |
| AV-365 | PAR | Manual staging position 1 (Default Value - 1 #) | # | 1 |  |
| AV-367 | PAR | Manual staging position 2 (Default Value - 2 #) | # | 2 |  |
| BV-378 | PAR | Alarm latching (1 = needs acknowledgment) [st_1_f] (Default Value - 1) |  | 1 |  |
| BV-394 | PAR | Alarm latching (1 = needs acknowledgment) [st_1_h] (Default Value - 0) |  | 0 |  |
| BV-418 | PAR | Alarm latching (1 = needs acknowledgment) [st_2_f] (Default Value - 1) |  | 1 |  |
| BV-434 | PAR | Alarm latching (1 = needs acknowledgment) [st_2_h] (Default Value - 0) |  | 0 |  |
| AV-322 | OUT | Lifetime Runtime 1 | h |  |  |
| AV-324 | OUT | Staging Runtime 1 | h |  |  |
| AV-339 | OUT | Lifetime Runtime 2 | h |  |  |
| AV-341 | OUT | Staging Runtime 2 | h |  |  |
| AV-366 | OUT | Manual staging position 1 in effect (initial value 1) | # |  |  |
| AV-368 | OUT | Manual staging position 2 in effect (initial value 2) | # |  |  |
| AV-369 | OUT | Staging order position of device 1 (1 = lead) | # |  |  |
| AV-370 | OUT | Staging order position of device 2 (1 = lead) | # |  |  |
| BV-391 | OUT | Equipment 1 fault alarm (announced) |  |  |  |
| BV-392 | OUT | Equipment 1 fault alarm (logged, including suppressed) |  |  |  |
| BV-407 | OUT | Equipment 1 hand operation alarm (announced) |  |  |  |
| BV-408 | OUT | Equipment 1 hand operation alarm (logged, including suppressed) |  |  |  |
| BV-431 | OUT | Equipment 2 fault alarm (announced) |  |  |  |
| BV-432 | OUT | Equipment 2 fault alarm (logged, including suppressed) |  |  |  |
| BV-447 | OUT | Equipment 2 hand operation alarm (announced) |  |  |  |
| BV-448 | OUT | Equipment 2 hand operation alarm (logged, including suppressed) |  |  |  |
| BV-491 | OUT | Equipment 1 start command |  |  |  |
| BV-492 | OUT | Equipment 2 start command |  |  |  |
| AV-323 | scratch | st_staging baseline 1 | h |  |  |
| AV-333 | scratch | st_1_f_post-exit period s |  |  |  |
| AV-338 | scratch | st_1_h_post-exit period s |  |  |  |
| AV-340 | scratch | st_staging baseline 2 | h |  |  |
| AV-350 | scratch | st_2_f_post-exit period s |  |  |  |
| AV-355 | scratch | st_2_h_post-exit period s |  |  |  |
| AV-356 | scratch | st_alarm counter |  |  |  |
| AV-357 | scratch | Addition 850 |  |  |  |
| AV-358 | scratch | st_alarm sequence 1 |  |  |  |
| AV-359 | scratch | st_ctr + 1 |  |  |  |
| AV-360 | scratch | st_seq 1 value |  |  |  |
| AV-361 | scratch | st_alarm sequence 2 |  |  |  |
| AV-362 | scratch | st_ctr + 1 |  |  |  |
| AV-363 | scratch | st_seq 2 value |  |  |  |
| AV-364 | scratch | st_previous stage count |  |  |  |
| AV-371 | scratch | st_proven non-alarming count |  |  |  |
| BV-367 | scratch | st_command 1 |  |  |  |
| BV-368 | scratch | st_command 2 |  |  |  |
| BV-370 | scratch | st_1_proven ON |  |  |  |
| BV-371 | scratch | st_1_proven OFF |  |  |  |
| BV-372 | scratch | st_1_commanded ON for wait |  |  |  |
| BV-373 | scratch | st_1_mismatch after wait |  |  |  |
| BV-374 | scratch | st_1_fault |  |  |  |
| BV-375 | scratch | st_1_commanded OFF for wait |  |  |  |
| BV-376 | scratch | st_1_running after wait |  |  |  |
| BV-377 | scratch | st_1_hand operation |  |  |  |
| BV-379 | scratch | st_1_f_alarm state (self feedback) |  |  |  |
| BV-380 | scratch | st_1_f_post-exit suppression timer |  |  |  |
| BV-381 | scratch | st_1_f_in post-exit suppression |  |  |  |
| BV-382 | scratch | st_1_f_condition gated |  |  |  |
| BV-383 | scratch | st_1_f_entry delay |  |  |  |
| BV-384 | scratch | st_1_f_exit hysteresis |  |  |  |
| BV-385 | scratch | st_1_f_acknowledged while active (self feedback) |  |  |  |
| BV-386 | scratch | st_1_f_ack now or earlier |  |  |  |
| BV-387 | scratch | st_1_f_acknowledged and cleared |  |  |  |
| BV-388 | scratch | st_1_f_latched alarm |  |  |  |
| BV-389 | scratch | st_1_f_ack while active |  |  |  |
| BV-390 | scratch | st_1_f_alarm announced |  |  |  |
| BV-395 | scratch | st_1_h_alarm state (self feedback) |  |  |  |
| BV-396 | scratch | st_1_h_post-exit suppression timer |  |  |  |
| BV-397 | scratch | st_1_h_in post-exit suppression |  |  |  |
| BV-398 | scratch | st_1_h_condition gated |  |  |  |
| BV-399 | scratch | st_1_h_entry delay |  |  |  |
| BV-400 | scratch | st_1_h_exit hysteresis |  |  |  |
| BV-401 | scratch | st_1_h_acknowledged while active (self feedback) |  |  |  |
| BV-402 | scratch | st_1_h_ack now or earlier |  |  |  |
| BV-403 | scratch | st_1_h_acknowledged and cleared |  |  |  |
| BV-404 | scratch | st_1_h_latched alarm |  |  |  |
| BV-405 | scratch | st_1_h_ack while active |  |  |  |
| BV-406 | scratch | st_1_h_alarm announced |  |  |  |
| BV-410 | scratch | st_2_proven ON |  |  |  |
| BV-411 | scratch | st_2_proven OFF |  |  |  |
| BV-412 | scratch | st_2_commanded ON for wait |  |  |  |
| BV-413 | scratch | st_2_mismatch after wait |  |  |  |
| BV-414 | scratch | st_2_fault |  |  |  |
| BV-415 | scratch | st_2_commanded OFF for wait |  |  |  |
| BV-416 | scratch | st_2_running after wait |  |  |  |
| BV-417 | scratch | st_2_hand operation |  |  |  |
| BV-419 | scratch | st_2_f_alarm state (self feedback) |  |  |  |
| BV-420 | scratch | st_2_f_post-exit suppression timer |  |  |  |
| BV-421 | scratch | st_2_f_in post-exit suppression |  |  |  |
| BV-422 | scratch | st_2_f_condition gated |  |  |  |
| BV-423 | scratch | st_2_f_entry delay |  |  |  |
| BV-424 | scratch | st_2_f_exit hysteresis |  |  |  |
| BV-425 | scratch | st_2_f_acknowledged while active (self feedback) |  |  |  |
| BV-426 | scratch | st_2_f_ack now or earlier |  |  |  |
| BV-427 | scratch | st_2_f_acknowledged and cleared |  |  |  |
| BV-428 | scratch | st_2_f_latched alarm |  |  |  |
| BV-429 | scratch | st_2_f_ack while active |  |  |  |
| BV-430 | scratch | st_2_f_alarm announced |  |  |  |
| BV-435 | scratch | st_2_h_alarm state (self feedback) |  |  |  |
| BV-436 | scratch | st_2_h_post-exit suppression timer |  |  |  |
| BV-437 | scratch | st_2_h_in post-exit suppression |  |  |  |
| BV-438 | scratch | st_2_h_condition gated |  |  |  |
| BV-439 | scratch | st_2_h_entry delay |  |  |  |
| BV-440 | scratch | st_2_h_exit hysteresis |  |  |  |
| BV-441 | scratch | st_2_h_acknowledged while active (self feedback) |  |  |  |
| BV-442 | scratch | st_2_h_ack now or earlier |  |  |  |
| BV-443 | scratch | st_2_h_acknowledged and cleared |  |  |  |
| BV-444 | scratch | st_2_h_latched alarm |  |  |  |
| BV-445 | scratch | st_2_h_ack while active |  |  |  |
| BV-446 | scratch | st_2_h_alarm announced |  |  |  |
| BV-449 | scratch | st_alarm 1 rising |  |  |  |
| BV-450 | scratch | st_alarm 2 rising |  |  |  |
| BV-451 | scratch | x <= y |  |  |  |
| BV-452 | scratch | st_seq 1 already set |  |  |  |
| BV-453 | scratch | x <= y |  |  |  |
| BV-454 | scratch | st_seq 2 already set |  |  |  |
| BV-456 | scratch | x <= y |  |  |  |
| BV-457 | scratch | x > y |  |  |  |
| BV-458 | scratch | x >= y |  |  |  |
| BV-459 | scratch | x < y |  |  |  |
| BV-460 | scratch | st_stage count changed |  |  |  |
| BV-461 | scratch | st_1/2 alarm state differs |  |  |  |
| BV-462 | scratch | st_1/2 hand state differs |  |  |  |
| BV-463 | scratch | st_1 hand, 2 not |  |  |  |
| BV-464 | scratch | st_neither in hand |  |  |  |
| BV-465 | scratch | st_j normal, i alarming |  |  |  |
| BV-466 | scratch | st_class j < class i |  |  |  |
| BV-467 | scratch | st_same class |  |  |  |
| BV-468 | scratch | st_alarmed earlier or same |  |  |  |
| BV-469 | scratch | st_manual position j <= i |  |  |  |
| BV-470 | scratch | st_j on, i off |  |  |  |
| BV-471 | scratch | st_on/off differs |  |  |  |
| BV-472 | scratch | st_same on/off state |  |  |  |
| BV-473 | scratch | st_staging hours j <= i |  |  |  |
| BV-474 | scratch | st_same state, fewer hours |  |  |  |
| BV-475 | scratch | st_automatic order |  |  |  |
| BV-476 | scratch | st_normal-class order |  |  |  |
| BV-477 | scratch | st_within-class order |  |  |  |
| BV-478 | scratch | st_same class and ordered |  |  |  |
| BV-479 | scratch | st_1 precedes 2 |  |  |  |
| BV-480 | scratch | st_2 precedes 1 (reversed) |  |  |  |
| BV-481 | scratch | st_1 proven and not in alarm |  |  |  |
| BV-482 | scratch | st_2 proven and not in alarm |  |  |  |
| BV-483 | scratch | st_1 within called quantity |  |  |  |
| BV-484 | scratch | x >= y |  |  |  |
| BV-485 | scratch | st_fewer proven than called |  |  |  |
| BV-486 | scratch | st_1 alarming stays on |  |  |  |
| BV-487 | scratch | st_2 within called quantity |  |  |  |
| BV-488 | scratch | x >= y |  |  |  |
| BV-489 | scratch | st_fewer proven than called |  |  |  |
| BV-490 | scratch | st_2 alarming stays on |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-1410 | 141 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Number of devices called for by the current stage | Output → AV-321 | | |
| main | — | Input | Equipment 1 status | Output → BV-363 | | |
| main | — | Input | Equipment 2 status | Output → BV-364 | | |
| main | — | Input | Operator alarm acknowledgment | Output → BV-365 | | |
| main | — | Input | Equipment in maintenance mode (5.1.12.2.a) | Output → BV-366 | | |
| main | — | Output | Lifetime Runtime 1 | In → AV-322 | | |
| main | 10 | Runtime | st_lifetime runtime 1 (not resettable) | Input → BV-363 |  |  |
|  |  |  |  | Output → AV-322 |  |  |
| main | — | Input | Reset Staging Runtime 1 | Output → BV-369 | | |
| main | — | Output | Staging Runtime 1 | In → AV-324 | | |
| main | 20 | Subtraction | st_staging runtime 1 | Input 1 → AV-322 |  |  |
|  |  |  |  | Input 2 → AV-323 |  |  |
|  |  |  |  | Output → AV-324 |  |  |
| main | 30 | Switch | st_staging baseline 1 (operator reset) | Control → BV-369 |  |  |
|  |  |  |  | ON → AV-322 |  |  |
|  |  |  |  | OFF → AV-323 |  |  |
|  |  |  |  | Output → AV-323 |  |  |
| main | — | Input | Fault: wait after command ON [st_1] (Default Value - 15) | Output → AV-325 | | |
| main | — | Input | Fault: status mismatch confirm [st_1] (Default Value - 3) | Output → AV-326 | | |
| main | — | Input | Hand: wait after command OFF [st_1] (Default Value - 60) | Output → AV-327 | | |
| main | — | Input | Hand: status ON confirm [st_1] (Default Value - 15) | Output → AV-328 | | |
| main | 40 | And | st_1_proven ON | Input 1 → BV-367 |  |  |
|  |  |  |  | Input 2 → BV-363 |  |  |
|  |  |  |  | Output → BV-370 |  |  |
| main | 50 | And | st_1_proven OFF | Input 1 → BV-367 | ✓ |  |
|  |  |  |  | Input 2 → BV-363 | ✓ |  |
|  |  |  |  | Output → BV-371 |  |  |
| main | 60 | DOM | st_1_commanded ON for wait | Delay (sec) → AV-325 |  |  |
|  |  |  |  | Input → BV-367 |  |  |
|  |  |  |  | Output → BV-372 |  |  |
| main | 70 | And | st_1_mismatch after wait | Input 1 → BV-372 |  |  |
|  |  |  |  | Input 2 → BV-363 | ✓ |  |
|  |  |  |  | Output → BV-373 |  |  |
| main | 80 | DOM | st_1_fault | Delay (sec) → AV-326 |  |  |
|  |  |  |  | Input → BV-373 |  |  |
|  |  |  |  | Output → BV-374 |  |  |
| main | 90 | DOM | st_1_commanded OFF for wait | Delay (sec) → AV-327 |  |  |
|  |  |  |  | Input → BV-367 | ✓ |  |
|  |  |  |  | Output → BV-375 |  |  |
| main | 100 | And | st_1_running after wait | Input 1 → BV-375 |  |  |
|  |  |  |  | Input 2 → BV-363 |  |  |
|  |  |  |  | Output → BV-376 |  |  |
| main | 110 | DOM | st_1_hand operation | Delay (sec) → AV-328 |  |  |
|  |  |  |  | Input → BV-376 |  |  |
|  |  |  |  | Output → BV-377 |  |  |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_1_f] (Default Value - 2) | Output → AV-329 | | |
| main | — | Input | Alarm entry delay [st_1_f] (Default Value - 0) | Output → AV-330 | | |
| main | — | Input | Alarm exit hysteresis time [st_1_f] (Default Value - 5) | Output → AV-331 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [st_1_f] (Default Value - 1) | Output → BV-378 | | |
| main | — | Input | Alarm post-exit suppression period [st_1_f] (Default Value - 5) | Output → AV-332 | | |
| main | 120 | Multiplication | st_1_f_post-exit period s | Input → AV-332 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-333 |  |  |
| main | 130 | DOB | st_1_f_post-exit suppression timer | Delay (sec) → AV-333 |  |  |
|  |  |  |  | Input → BV-379 |  |  |
|  |  |  |  | Output → BV-380 |  |  |
| main | 140 | And | st_1_f_in post-exit suppression | Input 1 → BV-380 |  |  |
|  |  |  |  | Input 2 → BV-379 | ✓ |  |
|  |  |  |  | Output → BV-381 |  |  |
| main | 150 | And | st_1_f_condition gated | Input 1 → BV-374 |  |  |
|  |  |  |  | Input 2 → BV-381 | ✓ |  |
|  |  |  |  | Output → BV-382 |  |  |
| main | 160 | DOM | st_1_f_entry delay | Delay (sec) → AV-330 |  |  |
|  |  |  |  | Input → BV-382 |  |  |
|  |  |  |  | Output → BV-383 |  |  |
| main | 170 | DOB | st_1_f_exit hysteresis | Delay (sec) → AV-331 |  |  |
|  |  |  |  | Input → BV-383 |  |  |
|  |  |  |  | Output → BV-384 |  |  |
| main | 180 | Or | st_1_f_ack now or earlier | Input 1 → BV-365 |  |  |
|  |  |  |  | Input 2 → BV-385 |  |  |
|  |  |  |  | Output → BV-386 |  |  |
| main | 190 | And | st_1_f_acknowledged and cleared | Input 1 → BV-386 |  |  |
|  |  |  |  | Input 2 → BV-384 | ✓ |  |
|  |  |  |  | Output → BV-387 |  |  |
| main | 200 | Latch | st_1_f_latched alarm | SET → BV-384 |  |  |
|  |  |  |  | RESET → BV-387 |  |  |
|  |  |  |  | Output → BV-388 |  |  |
| main | 210 | And | st_1_f_ack while active | Input 1 → BV-365 |  |  |
|  |  |  |  | Input 2 → BV-384 |  |  |
|  |  |  |  | Output → BV-389 |  |  |
| main | 220 | Latch | st_1_f_ack memory | SET → BV-389 |  |  |
|  |  |  |  | RESET → BV-388 | ✓ |  |
|  |  |  |  | Output → BV-385 |  |  |
| main | 230 | Switch | st_1_f_alarm logged state | Control → BV-378 |  |  |
|  |  |  |  | ON → BV-388 |  |  |
|  |  |  |  | OFF → BV-384 |  |  |
|  |  |  |  | Output → BV-379 |  |  |
| main | 240 | And | st_1_f_alarm announced | Input 1 → BV-379 |  |  |
|  |  |  |  | Input 2 → BV-366 | ✓ |  |
|  |  |  |  | Output → BV-390 |  |  |
| main | — | Output | Equipment 1 fault alarm (announced) | In → BV-391 | | |
| main | 250 | Transfer | st_1_f_announced out | Input → BV-390 |  |  |
|  |  |  |  | Output → BV-391 |  |  |
| main | — | Output | Equipment 1 fault alarm (logged, including suppressed) | In → BV-392 | | |
| main | 260 | Transfer | st_1_f_logged out | Input → BV-379 |  |  |
|  |  |  |  | Output → BV-392 |  |  |
| main | — | Input | Acknowledge alarm [st_1_h] | Output → BV-393 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_1_h] (Default Value - 4) | Output → AV-334 | | |
| main | — | Input | Alarm entry delay [st_1_h] (Default Value - 0) | Output → AV-335 | | |
| main | — | Input | Alarm exit hysteresis time [st_1_h] (Default Value - 5) | Output → AV-336 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [st_1_h] (Default Value - 0) | Output → BV-394 | | |
| main | — | Input | Alarm post-exit suppression period [st_1_h] (Default Value - 10080) | Output → AV-337 | | |
| main | 270 | Multiplication | st_1_h_post-exit period s | Input → AV-337 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-338 |  |  |
| main | 280 | DOB | st_1_h_post-exit suppression timer | Delay (sec) → AV-338 |  |  |
|  |  |  |  | Input → BV-395 |  |  |
|  |  |  |  | Output → BV-396 |  |  |
| main | 290 | And | st_1_h_in post-exit suppression | Input 1 → BV-396 |  |  |
|  |  |  |  | Input 2 → BV-395 | ✓ |  |
|  |  |  |  | Output → BV-397 |  |  |
| main | 300 | And | st_1_h_condition gated | Input 1 → BV-377 |  |  |
|  |  |  |  | Input 2 → BV-397 | ✓ |  |
|  |  |  |  | Output → BV-398 |  |  |
| main | 310 | DOM | st_1_h_entry delay | Delay (sec) → AV-335 |  |  |
|  |  |  |  | Input → BV-398 |  |  |
|  |  |  |  | Output → BV-399 |  |  |
| main | 320 | DOB | st_1_h_exit hysteresis | Delay (sec) → AV-336 |  |  |
|  |  |  |  | Input → BV-399 |  |  |
|  |  |  |  | Output → BV-400 |  |  |
| main | 330 | Or | st_1_h_ack now or earlier | Input 1 → BV-393 |  |  |
|  |  |  |  | Input 2 → BV-401 |  |  |
|  |  |  |  | Output → BV-402 |  |  |
| main | 340 | And | st_1_h_acknowledged and cleared | Input 1 → BV-402 |  |  |
|  |  |  |  | Input 2 → BV-400 | ✓ |  |
|  |  |  |  | Output → BV-403 |  |  |
| main | 350 | Latch | st_1_h_latched alarm | SET → BV-400 |  |  |
|  |  |  |  | RESET → BV-403 |  |  |
|  |  |  |  | Output → BV-404 |  |  |
| main | 360 | And | st_1_h_ack while active | Input 1 → BV-393 |  |  |
|  |  |  |  | Input 2 → BV-400 |  |  |
|  |  |  |  | Output → BV-405 |  |  |
| main | 370 | Latch | st_1_h_ack memory | SET → BV-405 |  |  |
|  |  |  |  | RESET → BV-404 | ✓ |  |
|  |  |  |  | Output → BV-401 |  |  |
| main | 380 | Switch | st_1_h_alarm logged state | Control → BV-394 |  |  |
|  |  |  |  | ON → BV-404 |  |  |
|  |  |  |  | OFF → BV-400 |  |  |
|  |  |  |  | Output → BV-395 |  |  |
| main | 390 | And | st_1_h_alarm announced | Input 1 → BV-395 |  |  |
|  |  |  |  | Input 2 → BV-366 | ✓ |  |
|  |  |  |  | Output → BV-406 |  |  |
| main | — | Output | Equipment 1 hand operation alarm (announced) | In → BV-407 | | |
| main | 400 | Transfer | st_1_h_announced out | Input → BV-406 |  |  |
|  |  |  |  | Output → BV-407 |  |  |
| main | — | Output | Equipment 1 hand operation alarm (logged, including suppressed) | In → BV-408 | | |
| main | 410 | Transfer | st_1_h_logged out | Input → BV-395 |  |  |
|  |  |  |  | Output → BV-408 |  |  |
| main | — | Output | Lifetime Runtime 2 | In → AV-339 | | |
| main | 420 | Runtime | st_lifetime runtime 2 (not resettable) | Input → BV-364 |  |  |
|  |  |  |  | Output → AV-339 |  |  |
| main | — | Input | Reset Staging Runtime 2 | Output → BV-409 | | |
| main | — | Output | Staging Runtime 2 | In → AV-341 | | |
| main | 430 | Subtraction | st_staging runtime 2 | Input 1 → AV-339 |  |  |
|  |  |  |  | Input 2 → AV-340 |  |  |
|  |  |  |  | Output → AV-341 |  |  |
| main | 440 | Switch | st_staging baseline 2 (operator reset) | Control → BV-409 |  |  |
|  |  |  |  | ON → AV-339 |  |  |
|  |  |  |  | OFF → AV-340 |  |  |
|  |  |  |  | Output → AV-340 |  |  |
| main | — | Input | Fault: wait after command ON [st_2] (Default Value - 15) | Output → AV-342 | | |
| main | — | Input | Fault: status mismatch confirm [st_2] (Default Value - 3) | Output → AV-343 | | |
| main | — | Input | Hand: wait after command OFF [st_2] (Default Value - 60) | Output → AV-344 | | |
| main | — | Input | Hand: status ON confirm [st_2] (Default Value - 15) | Output → AV-345 | | |
| main | 450 | And | st_2_proven ON | Input 1 → BV-368 |  |  |
|  |  |  |  | Input 2 → BV-364 |  |  |
|  |  |  |  | Output → BV-410 |  |  |
| main | 460 | And | st_2_proven OFF | Input 1 → BV-368 | ✓ |  |
|  |  |  |  | Input 2 → BV-364 | ✓ |  |
|  |  |  |  | Output → BV-411 |  |  |
| main | 470 | DOM | st_2_commanded ON for wait | Delay (sec) → AV-342 |  |  |
|  |  |  |  | Input → BV-368 |  |  |
|  |  |  |  | Output → BV-412 |  |  |
| main | 480 | And | st_2_mismatch after wait | Input 1 → BV-412 |  |  |
|  |  |  |  | Input 2 → BV-364 | ✓ |  |
|  |  |  |  | Output → BV-413 |  |  |
| main | 490 | DOM | st_2_fault | Delay (sec) → AV-343 |  |  |
|  |  |  |  | Input → BV-413 |  |  |
|  |  |  |  | Output → BV-414 |  |  |
| main | 500 | DOM | st_2_commanded OFF for wait | Delay (sec) → AV-344 |  |  |
|  |  |  |  | Input → BV-368 | ✓ |  |
|  |  |  |  | Output → BV-415 |  |  |
| main | 510 | And | st_2_running after wait | Input 1 → BV-415 |  |  |
|  |  |  |  | Input 2 → BV-364 |  |  |
|  |  |  |  | Output → BV-416 |  |  |
| main | 520 | DOM | st_2_hand operation | Delay (sec) → AV-345 |  |  |
|  |  |  |  | Input → BV-416 |  |  |
|  |  |  |  | Output → BV-417 |  |  |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_2_f] (Default Value - 2) | Output → AV-346 | | |
| main | — | Input | Alarm entry delay [st_2_f] (Default Value - 0) | Output → AV-347 | | |
| main | — | Input | Alarm exit hysteresis time [st_2_f] (Default Value - 5) | Output → AV-348 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [st_2_f] (Default Value - 1) | Output → BV-418 | | |
| main | — | Input | Alarm post-exit suppression period [st_2_f] (Default Value - 5) | Output → AV-349 | | |
| main | 530 | Multiplication | st_2_f_post-exit period s | Input → AV-349 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-350 |  |  |
| main | 540 | DOB | st_2_f_post-exit suppression timer | Delay (sec) → AV-350 |  |  |
|  |  |  |  | Input → BV-419 |  |  |
|  |  |  |  | Output → BV-420 |  |  |
| main | 550 | And | st_2_f_in post-exit suppression | Input 1 → BV-420 |  |  |
|  |  |  |  | Input 2 → BV-419 | ✓ |  |
|  |  |  |  | Output → BV-421 |  |  |
| main | 560 | And | st_2_f_condition gated | Input 1 → BV-414 |  |  |
|  |  |  |  | Input 2 → BV-421 | ✓ |  |
|  |  |  |  | Output → BV-422 |  |  |
| main | 570 | DOM | st_2_f_entry delay | Delay (sec) → AV-347 |  |  |
|  |  |  |  | Input → BV-422 |  |  |
|  |  |  |  | Output → BV-423 |  |  |
| main | 580 | DOB | st_2_f_exit hysteresis | Delay (sec) → AV-348 |  |  |
|  |  |  |  | Input → BV-423 |  |  |
|  |  |  |  | Output → BV-424 |  |  |
| main | 590 | Or | st_2_f_ack now or earlier | Input 1 → BV-365 |  |  |
|  |  |  |  | Input 2 → BV-425 |  |  |
|  |  |  |  | Output → BV-426 |  |  |
| main | 600 | And | st_2_f_acknowledged and cleared | Input 1 → BV-426 |  |  |
|  |  |  |  | Input 2 → BV-424 | ✓ |  |
|  |  |  |  | Output → BV-427 |  |  |
| main | 610 | Latch | st_2_f_latched alarm | SET → BV-424 |  |  |
|  |  |  |  | RESET → BV-427 |  |  |
|  |  |  |  | Output → BV-428 |  |  |
| main | 620 | And | st_2_f_ack while active | Input 1 → BV-365 |  |  |
|  |  |  |  | Input 2 → BV-424 |  |  |
|  |  |  |  | Output → BV-429 |  |  |
| main | 630 | Latch | st_2_f_ack memory | SET → BV-429 |  |  |
|  |  |  |  | RESET → BV-428 | ✓ |  |
|  |  |  |  | Output → BV-425 |  |  |
| main | 640 | Switch | st_2_f_alarm logged state | Control → BV-418 |  |  |
|  |  |  |  | ON → BV-428 |  |  |
|  |  |  |  | OFF → BV-424 |  |  |
|  |  |  |  | Output → BV-419 |  |  |
| main | 650 | And | st_2_f_alarm announced | Input 1 → BV-419 |  |  |
|  |  |  |  | Input 2 → BV-366 | ✓ |  |
|  |  |  |  | Output → BV-430 |  |  |
| main | — | Output | Equipment 2 fault alarm (announced) | In → BV-431 | | |
| main | 660 | Transfer | st_2_f_announced out | Input → BV-430 |  |  |
|  |  |  |  | Output → BV-431 |  |  |
| main | — | Output | Equipment 2 fault alarm (logged, including suppressed) | In → BV-432 | | |
| main | 670 | Transfer | st_2_f_logged out | Input → BV-419 |  |  |
|  |  |  |  | Output → BV-432 |  |  |
| main | — | Input | Acknowledge alarm [st_2_h] | Output → BV-433 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [st_2_h] (Default Value - 4) | Output → AV-351 | | |
| main | — | Input | Alarm entry delay [st_2_h] (Default Value - 0) | Output → AV-352 | | |
| main | — | Input | Alarm exit hysteresis time [st_2_h] (Default Value - 5) | Output → AV-353 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [st_2_h] (Default Value - 0) | Output → BV-434 | | |
| main | — | Input | Alarm post-exit suppression period [st_2_h] (Default Value - 10080) | Output → AV-354 | | |
| main | 680 | Multiplication | st_2_h_post-exit period s | Input → AV-354 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-355 |  |  |
| main | 690 | DOB | st_2_h_post-exit suppression timer | Delay (sec) → AV-355 |  |  |
|  |  |  |  | Input → BV-435 |  |  |
|  |  |  |  | Output → BV-436 |  |  |
| main | 700 | And | st_2_h_in post-exit suppression | Input 1 → BV-436 |  |  |
|  |  |  |  | Input 2 → BV-435 | ✓ |  |
|  |  |  |  | Output → BV-437 |  |  |
| main | 710 | And | st_2_h_condition gated | Input 1 → BV-417 |  |  |
|  |  |  |  | Input 2 → BV-437 | ✓ |  |
|  |  |  |  | Output → BV-438 |  |  |
| main | 720 | DOM | st_2_h_entry delay | Delay (sec) → AV-352 |  |  |
|  |  |  |  | Input → BV-438 |  |  |
|  |  |  |  | Output → BV-439 |  |  |
| main | 730 | DOB | st_2_h_exit hysteresis | Delay (sec) → AV-353 |  |  |
|  |  |  |  | Input → BV-439 |  |  |
|  |  |  |  | Output → BV-440 |  |  |
| main | 740 | Or | st_2_h_ack now or earlier | Input 1 → BV-433 |  |  |
|  |  |  |  | Input 2 → BV-441 |  |  |
|  |  |  |  | Output → BV-442 |  |  |
| main | 750 | And | st_2_h_acknowledged and cleared | Input 1 → BV-442 |  |  |
|  |  |  |  | Input 2 → BV-440 | ✓ |  |
|  |  |  |  | Output → BV-443 |  |  |
| main | 760 | Latch | st_2_h_latched alarm | SET → BV-440 |  |  |
|  |  |  |  | RESET → BV-443 |  |  |
|  |  |  |  | Output → BV-444 |  |  |
| main | 770 | And | st_2_h_ack while active | Input 1 → BV-433 |  |  |
|  |  |  |  | Input 2 → BV-440 |  |  |
|  |  |  |  | Output → BV-445 |  |  |
| main | 780 | Latch | st_2_h_ack memory | SET → BV-445 |  |  |
|  |  |  |  | RESET → BV-444 | ✓ |  |
|  |  |  |  | Output → BV-441 |  |  |
| main | 790 | Switch | st_2_h_alarm logged state | Control → BV-434 |  |  |
|  |  |  |  | ON → BV-444 |  |  |
|  |  |  |  | OFF → BV-440 |  |  |
|  |  |  |  | Output → BV-435 |  |  |
| main | 800 | And | st_2_h_alarm announced | Input 1 → BV-435 |  |  |
|  |  |  |  | Input 2 → BV-366 | ✓ |  |
|  |  |  |  | Output → BV-446 |  |  |
| main | — | Output | Equipment 2 hand operation alarm (announced) | In → BV-447 | | |
| main | 810 | Transfer | st_2_h_announced out | Input → BV-446 |  |  |
|  |  |  |  | Output → BV-447 |  |  |
| main | — | Output | Equipment 2 hand operation alarm (logged, including suppressed) | In → BV-448 | | |
| main | 820 | Transfer | st_2_h_logged out | Input → BV-435 |  |  |
|  |  |  |  | Output → BV-448 |  |  |
| main | 830 | SingleShot | st_alarm 1 rising | Input → BV-392 |  |  |
|  |  |  |  | Output → BV-449 |  |  |
| main | 840 | SingleShot | st_alarm 2 rising | Input → BV-432 |  |  |
|  |  |  |  | Output → BV-450 |  |  |
| main | 850 | Addition |  | Input 1 → BV-449 |  |  |
|  |  |  |  | Input 2 → BV-450 |  |  |
|  |  |  |  | Output → AV-357 |  |  |
| main | 860 | Addition | st_alarm counter + new alarms | Input 1 → AV-356 |  |  |
|  |  |  |  | Input 2 → AV-357 |  |  |
|  |  |  |  | Output → AV-356 |  |  |
| main | 870 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-358 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-451 |  |  |
| main | 880 | Transfer | st_seq 1 already set | Input → BV-451 | ✓ |  |
|  |  |  |  | Output → BV-452 |  |  |
| main | 890 | Addition | st_ctr + 1 | Input 1 → AV-356 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-359 |  |  |
| main | 900 | Switch | st_seq 1 value | Control → BV-452 |  |  |
|  |  |  |  | ON → AV-358 |  |  |
|  |  |  |  | OFF → AV-359 |  |  |
|  |  |  |  | Output → AV-360 |  |  |
| main | 910 | Switch | st_alarm sequence 1 | Control → BV-392 |  |  |
|  |  |  |  | ON → AV-360 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-358 |  |  |
| main | 920 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-361 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-453 |  |  |
| main | 930 | Transfer | st_seq 2 already set | Input → BV-453 | ✓ |  |
|  |  |  |  | Output → BV-454 |  |  |
| main | 940 | Addition | st_ctr + 1 | Input 1 → AV-356 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-362 |  |  |
| main | 950 | Switch | st_seq 2 value | Control → BV-454 |  |  |
|  |  |  |  | ON → AV-361 |  |  |
|  |  |  |  | OFF → AV-362 |  |  |
|  |  |  |  | Output → AV-363 |  |  |
| main | 960 | Switch | st_alarm sequence 2 | Control → BV-432 |  |  |
|  |  |  |  | ON → AV-363 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-361 |  |  |
| main | — | Input | Manual staging order enable | Output → BV-455 | | |
| main | 970 | Within | x <= y | High Limit → AV-364 |  |  |
|  |  |  |  | Input → AV-321 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-456 |  |  |
| main | 980 | Transfer | x > y | Input → BV-456 | ✓ |  |
|  |  |  |  | Output → BV-457 |  |  |
| main | 990 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-321 |  |  |
|  |  |  |  | Low Limit → AV-364 |  |  |
|  |  |  |  | Output → BV-458 |  |  |
| main | 1000 | Transfer | x < y | Input → BV-458 | ✓ |  |
|  |  |  |  | Output → BV-459 |  |  |
| main | 1010 | Or | st_stage count changed | Input 1 → BV-457 |  |  |
|  |  |  |  | Input 2 → BV-459 |  |  |
|  |  |  |  | Output → BV-460 |  |  |
| main | — | Input | Manual staging position 1 (Default Value - 1) | Output → AV-365 | | |
| main | — | Output | Manual staging position 1 in effect (initial value 1) | In → AV-366 | | |
| main | 1020 | Switch | st_manual position 1 at staging event | Control → BV-460 |  |  |
|  |  |  |  | ON → AV-365 |  |  |
|  |  |  |  | OFF → AV-366 |  |  |
|  |  |  |  | Output → AV-366 |  |  |
| main | — | Input | Manual staging position 2 (Default Value - 2) | Output → AV-367 | | |
| main | — | Output | Manual staging position 2 in effect (initial value 2) | In → AV-368 | | |
| main | 1030 | Switch | st_manual position 2 at staging event | Control → BV-460 |  |  |
|  |  |  |  | ON → AV-367 |  |  |
|  |  |  |  | OFF → AV-368 |  |  |
|  |  |  |  | Output → AV-368 |  |  |
| main | 1040 | Xor | st_1/2 alarm state differs | Input 1 → BV-392 |  |  |
|  |  |  |  | Input 2 → BV-432 |  |  |
|  |  |  |  | Output → BV-461 |  |  |
| main | 1050 | Xor | st_1/2 hand state differs | Input 1 → BV-377 |  |  |
|  |  |  |  | Input 2 → BV-417 |  |  |
|  |  |  |  | Output → BV-462 |  |  |
| main | 1060 | And | st_1 hand, 2 not | Input 1 → BV-377 |  |  |
|  |  |  |  | Input 2 → BV-417 | ✓ |  |
|  |  |  |  | Output → BV-463 |  |  |
| main | 1070 | And | st_neither in hand | Input 1 → BV-377 | ✓ |  |
|  |  |  |  | Input 2 → BV-417 | ✓ |  |
|  |  |  |  | Output → BV-464 |  |  |
| main | 1080 | And | st_j normal, i alarming | Input 1 → BV-464 |  |  |
|  |  |  |  | Input 2 → BV-392 | ✓ |  |
|  |  |  |  | Input 3 → BV-432 |  |  |
|  |  |  |  | Output → BV-465 |  |  |
| main | 1090 | Or | st_class j < class i | Input 1 → BV-463 |  |  |
|  |  |  |  | Input 2 → BV-465 |  |  |
|  |  |  |  | Output → BV-466 |  |  |
| main | 1100 | And | st_same class | Input 1 → BV-462 | ✓ |  |
|  |  |  |  | Input 2 → BV-461 | ✓ |  |
|  |  |  |  | Output → BV-467 |  |  |
| main | 1110 | Within | st_alarmed earlier or same | High Limit → AV-361 |  |  |
|  |  |  |  | Input → AV-358 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-468 |  |  |
| main | 1120 | Within | st_manual position j <= i | High Limit → AV-368 |  |  |
|  |  |  |  | Input → AV-366 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-469 |  |  |
| main | 1130 | And | st_j on, i off | Input 1 → BV-367 |  |  |
|  |  |  |  | Input 2 → BV-368 | ✓ |  |
|  |  |  |  | Output → BV-470 |  |  |
| main | 1140 | Xor | st_on/off differs | Input 1 → BV-367 |  |  |
|  |  |  |  | Input 2 → BV-368 |  |  |
|  |  |  |  | Output → BV-471 |  |  |
| main | 1150 | Transfer | st_same on/off state | Input → BV-471 | ✓ |  |
|  |  |  |  | Output → BV-472 |  |  |
| main | 1160 | Within | st_staging hours j <= i | High Limit → AV-341 |  |  |
|  |  |  |  | Input → AV-324 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-473 |  |  |
| main | 1170 | And | st_same state, fewer hours | Input 1 → BV-472 |  |  |
|  |  |  |  | Input 2 → BV-473 |  |  |
|  |  |  |  | Output → BV-474 |  |  |
| main | 1180 | Or | st_automatic order | Input 1 → BV-470 |  |  |
|  |  |  |  | Input 2 → BV-474 |  |  |
|  |  |  |  | Output → BV-475 |  |  |
| main | 1190 | Switch | st_normal-class order | Control → BV-455 |  |  |
|  |  |  |  | ON → BV-469 |  |  |
|  |  |  |  | OFF → BV-475 |  |  |
|  |  |  |  | Output → BV-476 |  |  |
| main | 1200 | Switch | st_within-class order | Control → BV-432 |  |  |
|  |  |  |  | ON → BV-468 |  |  |
|  |  |  |  | OFF → BV-476 |  |  |
|  |  |  |  | Output → BV-477 |  |  |
| main | 1210 | And | st_same class and ordered | Input 1 → BV-467 |  |  |
|  |  |  |  | Input 2 → BV-477 |  |  |
|  |  |  |  | Output → BV-478 |  |  |
| main | 1220 | Or | st_1 precedes 2 | Input 1 → BV-466 |  |  |
|  |  |  |  | Input 2 → BV-478 |  |  |
|  |  |  |  | Output → BV-479 |  |  |
| main | 1230 | Transfer | st_2 precedes 1 (reversed) | Input → BV-479 | ✓ |  |
|  |  |  |  | Output → BV-480 |  |  |
| main | — | Output | Staging order position of device 1 (1 = lead) | In → AV-369 | | |
| main | 1240 | Addition | st_rank 1 | Input 1 → BV-480 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-369 |  |  |
| main | — | Output | Staging order position of device 2 (1 = lead) | In → AV-370 | | |
| main | 1250 | Addition | st_rank 2 | Input 1 → BV-479 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-370 |  |  |
| main | 1260 | And | st_1 proven and not in alarm | Input 1 → BV-363 |  |  |
|  |  |  |  | Input 2 → BV-392 | ✓ |  |
|  |  |  |  | Output → BV-481 |  |  |
| main | 1270 | And | st_2 proven and not in alarm | Input 1 → BV-364 |  |  |
|  |  |  |  | Input 2 → BV-432 | ✓ |  |
|  |  |  |  | Output → BV-482 |  |  |
| main | 1280 | Addition | st_proven non-alarming count | Input 1 → BV-481 |  |  |
|  |  |  |  | Input 2 → BV-482 |  |  |
|  |  |  |  | Output → AV-371 |  |  |
| main | 1290 | Within | st_1 within called quantity | High Limit → AV-321 |  |  |
|  |  |  |  | Input → AV-369 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-483 |  |  |
| main | 1300 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-371 |  |  |
|  |  |  |  | Low Limit → AV-321 |  |  |
|  |  |  |  | Output → BV-484 |  |  |
| main | 1310 | Transfer | st_fewer proven than called | Input → BV-484 | ✓ |  |
|  |  |  |  | Output → BV-485 |  |  |
| main | 1320 | And | st_1 alarming stays on | Input 1 → BV-392 |  |  |
|  |  |  |  | Input 2 → BV-367 |  |  |
|  |  |  |  | Input 3 → BV-485 |  |  |
|  |  |  |  | Output → BV-486 |  |  |
| main | 1330 | Or | st_command 1 | Input 1 → BV-483 |  |  |
|  |  |  |  | Input 2 → BV-486 |  |  |
|  |  |  |  | Output → BV-367 |  |  |
| main | 1340 | Within | st_2 within called quantity | High Limit → AV-321 |  |  |
|  |  |  |  | Input → AV-370 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-487 |  |  |
| main | 1350 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-371 |  |  |
|  |  |  |  | Low Limit → AV-321 |  |  |
|  |  |  |  | Output → BV-488 |  |  |
| main | 1360 | Transfer | st_fewer proven than called | Input → BV-488 | ✓ |  |
|  |  |  |  | Output → BV-489 |  |  |
| main | 1370 | And | st_2 alarming stays on | Input 1 → BV-432 |  |  |
|  |  |  |  | Input 2 → BV-368 |  |  |
|  |  |  |  | Input 3 → BV-489 |  |  |
|  |  |  |  | Output → BV-490 |  |  |
| main | 1380 | Or | st_command 2 | Input 1 → BV-487 |  |  |
|  |  |  |  | Input 2 → BV-490 |  |  |
|  |  |  |  | Output → BV-368 |  |  |
| main | — | Output | Equipment 1 start command | In → BV-491 | | |
| main | 1390 | Transfer | st_command out 1 | Input → BV-367 |  |  |
|  |  |  |  | Output → BV-491 |  |  |
| main | — | Output | Equipment 2 start command | In → BV-492 | | |
| main | 1400 | Transfer | st_command out 2 | Input → BV-368 |  |  |
|  |  |  |  | Output → BV-492 |  |  |
| main | 1410 | Transfer | st_store stage count (last) | Input → AV-321 |  |  |
|  |  |  |  | Output → AV-364 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | 3 pumps, hours 1000/950/900, stage 0 | order 3,2,1 |
| 2 | stage 1 then 2; set hours 1001/1002 | order 2,3,1 then (stage 1) 2,1,3 |
| 3 | P-1 status stays OFF after command | after ~18 s Level 2 alarm; P-2 on, P-1 off once P-2 proven; order 2,3,1 |
| 4 | P-3 status ON with command OFF for 75 s | Level 4 alarm; P-3 first in order |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Chillers and cooling towers are outside the product scope (hot water plant first); only fans/pumps and boilers are built.
- 2. Stage count is an input: the plant staging sequence of the plant area decides it.
- 3. The Runtime block's behaviour across power cycles is UNCONFIRMED; Lifetime Runtime 'stored on the server' (informative note p.48) is a headend duty.
- 4. Level 2 fault alarm is latching (5.1.12.4.b); the device stays in the alarm class until acknowledged.
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
