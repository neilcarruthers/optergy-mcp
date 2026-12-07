# g36_ahub_req - Plant requests and request-hours

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.16.1-.4, 5.1.14.2   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_req.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 93   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.16.16.1.a-d | p.143 | CHW reset requests: SAT exceeds SATsp by 3 K for 2 min -> 3; else by 2 K for 2 min -> 2; else CHW valve > 95 % until < 85 % -> 1; else 0. |
| 5.16.16.2.a-b | p.144 | Chiller plant request: CHW valve > 95 % until < 10 % -> 1 else 0. |
| 5.16.16.3.a-d | p.144 | HW reset requests: SAT 17 K below setpoint for 5 min -> 3; 8 K -> 2; else HW valve > 95 % until < 85 % -> 1; else 0 (only with a heating coil). |
| 5.16.16.4.a-b | p.144 | Heating plant request: HW valve > 95 % until < 10 % -> 1 else 0. |
| 5.1.14.2.a.1 / c | p.44-45 | Importance-Multiplier (default 1) x requests before they are sent (reset requests only). |
| 5.1.14.2.a.2-.5 | p.44-45 | Request-Hours accumulator every x = 5 min while SystemOK; run-hours = hours not Unoccupied; reset automatically above 400 run-hours or by the operator. |
| 5.1.14.2.a.4/.6 | p.44-45 | Cumulative % = request-hours / run-hours; Level 4 alarm condition when multiplier > 0, Cum% > 70 and run-hours > 40 (alarm in g36_ahub_alarm). |
| 5.16.12.1/.3 | p.131 | Freeze stages 1/3 add two (or more) HW requests and a heating plant request. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-405 | IN (shared) | Supply air temperature | C | 13 | 4.6 AI: supply air temperature |
| AV-409 | IN (shared) | Supply air temperature setpoint | C | 18 | 5.16.2.2 |
| AV-2299 | IN (shared) | Freeze protection hot-water plant requests | # | 0 |  |
| AV-2382 | IN (shared) | Heating coil (HW) valve command | % | 0 |  |
| AV-2385 | IN (shared) | Cooling coil (CHW) valve command | % | 0 |  |
| BV-405 | IN (shared) | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) |  | 0 |  |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-409 | IN (shared) | SystemOK (5.1.19) for request-hours accumulators |  | 1 | default TRUE; 5.1.19 hierarchical alarm suppression is not implemented in ahu_a |
| BV-411 | IN (shared) | Request-hours global reset command (5.1.14.2.a.5.ii) |  | 0 |  |
| BV-2126 | IN (shared) | Freeze stage 3 active (unit shut down) |  | 0 |  |
| BV-2142 | IN (shared) | Freeze stage 1 active (economizer locked out, coil holds SAT) |  | 0 |  |
| AV-2561 | PAR | Importance-Multiplier, CHW reset requests (Default Value - 1 x) | x | 1 | 5.1.14.2.a.1 default 1 |
| AV-2562 | PAR | Importance-Multiplier, HW reset requests (Default Value - 1 x) | x | 1 | 5.1.14.2.a.1 default 1 |
| AV-2563 | PAR | CHW 3 requests: SAT above setpoint by (Default Value - 3 K) | K | 3 | 5.16.16.1.a: 3 C (5 F) |
| AV-2564 | PAR | CHW 2 requests: SAT above setpoint by (Default Value - 2 K) | K | 2 | 5.16.16.1.b: 2 C (3 F) |
| AV-2565 | PAR | CHW SAT request delay (Default Value - 120 s) | s | 120 | 5.16.16.1.a/b: 2 minutes |
| AV-2566 | PAR | HW 3 requests: SAT below setpoint by (Default Value - 17 K) | K | 17 | 5.16.16.3.a: 17 C (30 F) |
| AV-2567 | PAR | HW 2 requests: SAT below setpoint by (Default Value - 8 K) | K | 8 | 5.16.16.3.b: 8 C (15 F) |
| AV-2568 | PAR | HW SAT request delay (Default Value - 300 s) | s | 300 | 5.16.16.3.a/b: 5 minutes |
| AV-2569 | PAR | Valve request on above (Default Value - 95 %) | % | 95 | 5.16.16.1.c / 5.16.16.3.c / 5.16.16.2.a / 5.16.16.4.a |
| AV-2570 | PAR | Valve request off below (reset requests) (Default Value - 85 %) | % | 85 | 5.16.16.1.c / .3.c: 85 % |
| AV-2571 | PAR | Valve request off below (plant requests) (Default Value - 10 %) | % | 10 | 5.16.16.2.a / .4.a: 10 % |
| AV-2603 | PAR | Request-Hours accumulator step x (Default Value - 5 min) | min | 5 | 5.1.14.2.a.2 default 5 min |
| AV-2604 | PAR | Automatic reset when run-hours exceed (Default Value - 400 h) | h | 400 | 5.1.14.2.a.5.i |
| AV-2605 | PAR | Level 4 alarm Cum%-Request-Hours above (Default Value - 70 %) | % | 70 | 5.1.14.2.a.6 |
| AV-2606 | PAR | Level 4 alarm run-hours above (Default Value - 40 h) | h | 40 | 5.1.14.2.a.6 |
| BV-418 | PAR (shared) | AHU has a heating coil (1 yes) |  | 1 | 5.16.2.3 'heating coil (if applicable)' |
| BV-2296 | PAR | Generate requests only while supply fan proven ON (1/0) (Default Value - 0) |  | 0 | standard silent: 0 = literal reading (default); 1 stops requests from an idle unit's SAT |
| AV-2583 | OUT | AHU CHW reset requests before multiplier | # |  |  |
| AV-2584 | OUT | AHU CHW reset requests (after Importance-Multiplier) | # |  |  |
| AV-2590 | OUT | Chiller plant request | # |  |  |
| AV-2598 | OUT | AHU HW reset requests before multiplier | # |  |  |
| AV-2599 | OUT | AHU HW reset requests (after multiplier, with freeze protection requests) | # |  |  |
| AV-2601 | OUT | Heating hot-water plant request | # |  |  |
| AV-2611 | OUT | Request-Hours CHW reset requests | h |  |  |
| AV-2616 | OUT | Cumulative %-Request-Hours CHW | % |  |  |
| AV-2619 | OUT | Request-Hours HW reset requests | h |  |  |
| AV-2624 | OUT | Cumulative %-Request-Hours HW | % |  |  |
| BV-2324 | OUT | CHW request-hours Level 4 alarm condition |  |  |  |
| BV-2332 | OUT | HW request-hours Level 4 alarm condition |  |  |  |
| AV-2572 | scratch | SAT - SATsp |  |  |  |
| AV-2573 | scratch | 95-85 |  |  |  |
| AV-2574 | scratch | half band |  |  |  |
| AV-2575 | scratch | band centre |  |  |  |
| AV-2576 | scratch | 95-85 |  |  |  |
| AV-2577 | scratch | half band |  |  |  |
| AV-2578 | scratch | 3 requests |  |  |  |
| AV-2579 | scratch | 2 requests |  |  |  |
| AV-2580 | scratch | max(3,2) |  |  |  |
| AV-2581 | scratch | valve request |  |  |  |
| AV-2582 | scratch | 5.16.16.1 requests (else-if chain) |  |  |  |
| AV-2585 | scratch | 95-10 |  |  |  |
| AV-2586 | scratch | half |  |  |  |
| AV-2587 | scratch | plant band centre |  |  |  |
| AV-2588 | scratch | 95-10 |  |  |  |
| AV-2589 | scratch | plant half band |  |  |  |
| AV-2591 | scratch | SATsp - SAT |  |  |  |
| AV-2592 | scratch | 3 requests |  |  |  |
| AV-2593 | scratch | 2 requests |  |  |  |
| AV-2594 | scratch | max(3,2) |  |  |  |
| AV-2595 | scratch | g |  |  |  |
| AV-2596 | scratch | valve request |  |  |  |
| AV-2597 | scratch | 5.16.16.3 requests (else-if chain) |  |  |  |
| AV-2600 | scratch | 5.1.14.2.c requests x Importance-Multiplier |  |  |  |
| AV-2602 | scratch | freeze |  |  |  |
| AV-2607 | scratch | x in seconds |  |  |  |
| AV-2608 | scratch | system run-hours since commissioning (h) |  |  |  |
| AV-2609 | scratch | run-hours at last reset |  |  |  |
| AV-2610 | scratch | 5.1.14.2.a.3 System Run-Hours Total |  |  |  |
| AV-2612 | scratch | requests x tick |  |  |  |
| AV-2613 | scratch | x/60 h |  |  |  |
| AV-2614 | scratch | requests x x/60 |  |  |  |
| AV-2615 | scratch | accumulator + step |  |  |  |
| AV-2617 | scratch | x 100 |  |  |  |
| AV-2618 | scratch | run-hours guard |  |  |  |
| AV-2620 | scratch | requests x tick |  |  |  |
| AV-2621 | scratch | x/60 h |  |  |  |
| AV-2622 | scratch | requests x x/60 |  |  |  |
| AV-2623 | scratch | accumulator + step |  |  |  |
| AV-2625 | scratch | x 100 |  |  |  |
| AV-2626 | scratch | run-hours guard |  |  |  |
| BV-2297 | scratch | requests permitted (gate_fan) |  |  |  |
| BV-2298 | scratch | SAT exceeds SP by 3 K (<=) |  |  |  |
| BV-2299 | scratch | SAT exceeds SP by 3 K |  |  |  |
| BV-2300 | scratch | gate |  |  |  |
| BV-2301 | scratch | 5.16.16.1.a 3 K for 2 min |  |  |  |
| BV-2302 | scratch | SAT exceeds SP by 2 K (<=) |  |  |  |
| BV-2303 | scratch | SAT exceeds SP by 2 K |  |  |  |
| BV-2304 | scratch | gate |  |  |  |
| BV-2305 | scratch | 5.16.16.1.b 2 K for 2 min |  |  |  |
| BV-2306 | scratch | 5.16.16.1.c CHW valve > 95 % until < 85 % |  |  |  |
| BV-2307 | scratch | SAT below SP by 17 K (<=) |  |  |  |
| BV-2308 | scratch | SAT below SP by 17 K |  |  |  |
| BV-2309 | scratch | gate |  |  |  |
| BV-2310 | scratch | 5.16.16.3.a 17 K for 5 min |  |  |  |
| BV-2311 | scratch | SAT below SP by 8 K (<=) |  |  |  |
| BV-2312 | scratch | SAT below SP by 8 K |  |  |  |
| BV-2313 | scratch | gate |  |  |  |
| BV-2314 | scratch | 5.16.16.3.b 8 K for 5 min |  |  |  |
| BV-2315 | scratch | 5.16.16.3.c HW valve > 95 % until < 85 % |  |  |  |
| BV-2316 | scratch | 5.16.16.4 HW valve > 95 % until < 10 % |  |  |  |
| BV-2317 | scratch | freeze stage 1 or 3 (5.16.12.1/.3) |  |  |  |
| BV-2318 | scratch | x-minute tick pulse |  |  |  |
| BV-2319 | scratch | mode other than Unoccupied |  |  |  |
| BV-2320 | scratch | run-hours > 400 (<=) |  |  |  |
| BV-2321 | scratch | run-hours > 400 |  |  |  |
| BV-2322 | scratch | 5.1.14.2.a.5 automatic or operator reset |  |  |  |
| BV-2323 | scratch | tick while SystemOK |  |  |  |
| BV-2325 | scratch | multiplier > 0 (<=) |  |  |  |
| BV-2326 | scratch | multiplier > 0 |  |  |  |
| BV-2327 | scratch | Cum% > 70 (<=) |  |  |  |
| BV-2328 | scratch | Cum% > 70 |  |  |  |
| BV-2329 | scratch | run-hours > 40 (<=) |  |  |  |
| BV-2330 | scratch | run-hours > 40 |  |  |  |
| BV-2331 | scratch | tick while SystemOK |  |  |  |
| BV-2333 | scratch | multiplier > 0 (<=) |  |  |  |
| BV-2334 | scratch | multiplier > 0 |  |  |  |
| BV-2335 | scratch | Cum% > 70 (<=) |  |  |  |
| BV-2336 | scratch | Cum% > 70 |  |  |  |
| BV-2337 | scratch | run-hours > 40 (<=) |  |  |  |
| BV-2338 | scratch | run-hours > 40 |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 1 (seq 10-10) |
| chw | 28 (seq 20-290) |
| hw | 23 (seq 300-520) |
| request_hours | 41 (seq 530-930) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | Supply air temperature | Output → AV-405 | | |
| main | — | Input | Supply air temperature setpoint | Output → AV-409 | | |
| main | — | Input | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) | Output → BV-405 | | |
| main | — | Input | Request-hours global reset command (5.1.14.2.a.5.ii) | Output → BV-411 | | |
| main | — | Input | SystemOK (5.1.19) for request-hours accumulators | Output → BV-409 | | |
| main | — | Input | AHU has a heating coil (1 yes) | Output → BV-418 | | |
| main | — | Input | Cooling coil (CHW) valve position | Output → AV-2385 | | |
| main | — | Input | Heating coil (HW) valve position | Output → AV-2382 | | |
| main | — | Input | Freeze protection hot-water plant requests | Output → AV-2299 | | |
| main | — | Input | Freeze stage 1 active | Output → BV-2142 | | |
| main | — | Input | Freeze stage 3 active (incl. freeze-stat trip) | Output → BV-2126 | | |
| main | — | Input | Generate requests only while supply fan proven ON (1/0) (Default Value - 0) | Output → BV-2296 | | |
| main | — | Input | Importance-Multiplier, CHW reset requests (Default Value - 1) | Output → AV-2561 | | |
| main | — | Input | Importance-Multiplier, HW reset requests (Default Value - 1) | Output → AV-2562 | | |
| main | — | Input | CHW 3 requests: SAT above setpoint by (Default Value - 3) | Output → AV-2563 | | |
| main | — | Input | CHW 2 requests: SAT above setpoint by (Default Value - 2) | Output → AV-2564 | | |
| main | — | Input | CHW SAT request delay (Default Value - 120) | Output → AV-2565 | | |
| main | — | Input | HW 3 requests: SAT below setpoint by (Default Value - 17) | Output → AV-2566 | | |
| main | — | Input | HW 2 requests: SAT below setpoint by (Default Value - 8) | Output → AV-2567 | | |
| main | — | Input | HW SAT request delay (Default Value - 300) | Output → AV-2568 | | |
| main | — | Input | Valve request on above (Default Value - 95) | Output → AV-2569 | | |
| main | — | Input | Valve request off below (reset requests) (Default Value - 85) | Output → AV-2570 | | |
| main | — | Input | Valve request off below (plant requests) (Default Value - 10) | Output → AV-2571 | | |
| main | 10 | Or | requests permitted (gate_fan) | Input 1 → BV-2296 | ✓ |  |
|  |  |  |  | Input 2 → BV-407 |  |  |
|  |  |  |  | Output → BV-2297 |  |  |
| chw | 20 | Subtraction | SAT - SATsp | Input 1 → AV-405 |  |  |
|  |  |  |  | Input 2 → AV-409 |  |  |
|  |  |  |  | Output → AV-2572 |  |  |
| chw | 30 | Within | SAT exceeds SP by 3 K (<=) | High Limit → AV-2563 |  |  |
|  |  |  |  | Input → AV-2572 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2298 |  |  |
| chw | 40 | Transfer | SAT exceeds SP by 3 K | Input → BV-2298 | ✓ |  |
|  |  |  |  | Output → BV-2299 |  |  |
| chw | 50 | And | gate | Input 1 → BV-2299 |  |  |
|  |  |  |  | Input 2 → BV-2297 |  |  |
|  |  |  |  | Output → BV-2300 |  |  |
| chw | 60 | DOM | 5.16.16.1.a 3 K for 2 min | Delay (sec) → AV-2565 |  |  |
|  |  |  |  | Input → BV-2300 |  |  |
|  |  |  |  | Output → BV-2301 |  |  |
| chw | 70 | Within | SAT exceeds SP by 2 K (<=) | High Limit → AV-2564 |  |  |
|  |  |  |  | Input → AV-2572 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2302 |  |  |
| chw | 80 | Transfer | SAT exceeds SP by 2 K | Input → BV-2302 | ✓ |  |
|  |  |  |  | Output → BV-2303 |  |  |
| chw | 90 | And | gate | Input 1 → BV-2303 |  |  |
|  |  |  |  | Input 2 → BV-2297 |  |  |
|  |  |  |  | Output → BV-2304 |  |  |
| chw | 100 | DOM | 5.16.16.1.b 2 K for 2 min | Delay (sec) → AV-2565 |  |  |
|  |  |  |  | Input → BV-2304 |  |  |
|  |  |  |  | Output → BV-2305 |  |  |
| chw | 110 | Subtraction | 95-85 | Input 1 → AV-2569 |  |  |
|  |  |  |  | Input 2 → AV-2570 |  |  |
|  |  |  |  | Output → AV-2573 |  |  |
| chw | 120 | Multiplication | half band | Input → AV-2573 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-2574 |  |  |
| chw | 130 | Subtraction | band centre | Input 1 → AV-2569 |  |  |
|  |  |  |  | Input 2 → AV-2574 |  |  |
|  |  |  |  | Output → AV-2575 |  |  |
| chw | 140 | Subtraction | 95-85 | Input 1 → AV-2569 |  |  |
|  |  |  |  | Input 2 → AV-2570 |  |  |
|  |  |  |  | Output → AV-2576 |  |  |
| chw | 150 | Multiplication | half band | Input → AV-2576 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-2577 |  |  |
| chw | 160 | Comparator | 5.16.16.1.c CHW valve > 95 % until < 85 % | Trigger DB → AV-2577 |  |  |
|  |  |  |  | Plus Input → AV-2385 |  |  |
|  |  |  |  | Minus Input → AV-2575 |  |  |
|  |  |  |  | Reset DB → AV-2577 |  |  |
|  |  |  |  | Output → BV-2306 |  |  |
| chw | 170 | Multiplication | 3 requests | Input → BV-2301 |  |  |
|  |  |  |  | Multiplier → 3 |  |  |
|  |  |  |  | Output → AV-2578 |  |  |
| chw | 180 | Multiplication | 2 requests | Input → BV-2305 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-2579 |  |  |
| chw | 190 | HLL | max(3,2) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2578 |  |  |
|  |  |  |  | Low Limit → AV-2579 |  |  |
|  |  |  |  | Output → AV-2580 |  |  |
| chw | 200 | Multiplication | valve request | Input → BV-2306 |  |  |
|  |  |  |  | Multiplier → BV-2297 |  |  |
|  |  |  |  | Output → AV-2581 |  |  |
| chw | 210 | HLL | 5.16.16.1 requests (else-if chain) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2580 |  |  |
|  |  |  |  | Low Limit → AV-2581 |  |  |
|  |  |  |  | Output → AV-2582 |  |  |
| chw | — | Output | AHU CHW reset requests before multiplier | In → AV-2583 | | |
| chw | 220 | Transfer | requests before multiplier | Input → AV-2582 |  |  |
|  |  |  |  | Output → AV-2583 |  |  |
| chw | — | Output | AHU CHW reset requests (after Importance-Multiplier) | In → AV-2584 | | |
| chw | 230 | Multiplication | 5.1.14.2.c requests x Importance-Multiplier | Input → AV-2583 |  |  |
|  |  |  |  | Multiplier → AV-2561 |  |  |
|  |  |  |  | Output → AV-2584 |  |  |
| chw | 240 | Subtraction | 95-10 | Input 1 → AV-2569 |  |  |
|  |  |  |  | Input 2 → AV-2571 |  |  |
|  |  |  |  | Output → AV-2585 |  |  |
| chw | 250 | Multiplication | half | Input → AV-2585 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-2586 |  |  |
| chw | 260 | Addition | plant band centre | Input 1 → AV-2571 |  |  |
|  |  |  |  | Input 2 → AV-2586 |  |  |
|  |  |  |  | Output → AV-2587 |  |  |
| chw | 270 | Subtraction | 95-10 | Input 1 → AV-2569 |  |  |
|  |  |  |  | Input 2 → AV-2571 |  |  |
|  |  |  |  | Output → AV-2588 |  |  |
| chw | 280 | Multiplication | plant half band | Input → AV-2588 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-2589 |  |  |
| chw | — | Output | Chiller plant request | In → AV-2590 | | |
| chw | 290 | Comparator | 5.16.16.2 CHW valve > 95 % until < 10 % (chiller plant request) | Trigger DB → AV-2589 |  |  |
|  |  |  |  | Plus Input → AV-2385 |  |  |
|  |  |  |  | Minus Input → AV-2587 |  |  |
|  |  |  |  | Reset DB → AV-2589 |  |  |
|  |  |  |  | Output → AV-2590 |  |  |
| hw | 300 | Subtraction | SATsp - SAT | Input 1 → AV-409 |  |  |
|  |  |  |  | Input 2 → AV-405 |  |  |
|  |  |  |  | Output → AV-2591 |  |  |
| hw | 310 | Within | SAT below SP by 17 K (<=) | High Limit → AV-2566 |  |  |
|  |  |  |  | Input → AV-2591 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2307 |  |  |
| hw | 320 | Transfer | SAT below SP by 17 K | Input → BV-2307 | ✓ |  |
|  |  |  |  | Output → BV-2308 |  |  |
| hw | 330 | And | gate | Input 1 → BV-2308 |  |  |
|  |  |  |  | Input 2 → BV-2297 |  |  |
|  |  |  |  | Input 3 → BV-418 |  |  |
|  |  |  |  | Output → BV-2309 |  |  |
| hw | 340 | DOM | 5.16.16.3.a 17 K for 5 min | Delay (sec) → AV-2568 |  |  |
|  |  |  |  | Input → BV-2309 |  |  |
|  |  |  |  | Output → BV-2310 |  |  |
| hw | 350 | Within | SAT below SP by 8 K (<=) | High Limit → AV-2567 |  |  |
|  |  |  |  | Input → AV-2591 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2311 |  |  |
| hw | 360 | Transfer | SAT below SP by 8 K | Input → BV-2311 | ✓ |  |
|  |  |  |  | Output → BV-2312 |  |  |
| hw | 370 | And | gate | Input 1 → BV-2312 |  |  |
|  |  |  |  | Input 2 → BV-2297 |  |  |
|  |  |  |  | Input 3 → BV-418 |  |  |
|  |  |  |  | Output → BV-2313 |  |  |
| hw | 380 | DOM | 5.16.16.3.b 8 K for 5 min | Delay (sec) → AV-2568 |  |  |
|  |  |  |  | Input → BV-2313 |  |  |
|  |  |  |  | Output → BV-2314 |  |  |
| hw | 390 | Comparator | 5.16.16.3.c HW valve > 95 % until < 85 % | Trigger DB → AV-2577 |  |  |
|  |  |  |  | Plus Input → AV-2382 |  |  |
|  |  |  |  | Minus Input → AV-2575 |  |  |
|  |  |  |  | Reset DB → AV-2577 |  |  |
|  |  |  |  | Output → BV-2315 |  |  |
| hw | 400 | Multiplication | 3 requests | Input → BV-2310 |  |  |
|  |  |  |  | Multiplier → 3 |  |  |
|  |  |  |  | Output → AV-2592 |  |  |
| hw | 410 | Multiplication | 2 requests | Input → BV-2314 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-2593 |  |  |
| hw | 420 | HLL | max(3,2) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2592 |  |  |
|  |  |  |  | Low Limit → AV-2593 |  |  |
|  |  |  |  | Output → AV-2594 |  |  |
| hw | 430 | Multiplication | g | Input → BV-2315 |  |  |
|  |  |  |  | Multiplier → BV-2297 |  |  |
|  |  |  |  | Output → AV-2595 |  |  |
| hw | 440 | Multiplication | valve request | Input → AV-2595 |  |  |
|  |  |  |  | Multiplier → BV-418 |  |  |
|  |  |  |  | Output → AV-2596 |  |  |
| hw | 450 | HLL | 5.16.16.3 requests (else-if chain) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2594 |  |  |
|  |  |  |  | Low Limit → AV-2596 |  |  |
|  |  |  |  | Output → AV-2597 |  |  |
| hw | — | Output | AHU HW reset requests before multiplier | In → AV-2598 | | |
| hw | 460 | Transfer | requests before multiplier | Input → AV-2597 |  |  |
|  |  |  |  | Output → AV-2598 |  |  |
| hw | — | Output | AHU HW reset requests (after multiplier, with freeze protection requests) | In → AV-2599 | | |
| hw | 470 | Multiplication | 5.1.14.2.c requests x Importance-Multiplier | Input → AV-2598 |  |  |
|  |  |  |  | Multiplier → AV-2562 |  |  |
|  |  |  |  | Output → AV-2600 |  |  |
| hw | 480 | HLL | 5.1.14.2.c + 5.16.12.1/.3 HW reset requests (freeze adds two or more) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2600 |  |  |
|  |  |  |  | Low Limit → AV-2299 |  |  |
|  |  |  |  | Output → AV-2599 |  |  |
| hw | — | Output | Heating hot-water plant request | In → AV-2601 | | |
| hw | 490 | Comparator | 5.16.16.4 HW valve > 95 % until < 10 % | Trigger DB → AV-2589 |  |  |
|  |  |  |  | Plus Input → AV-2382 |  |  |
|  |  |  |  | Minus Input → AV-2587 |  |  |
|  |  |  |  | Reset DB → AV-2589 |  |  |
|  |  |  |  | Output → BV-2316 |  |  |
| hw | 500 | Or | freeze stage 1 or 3 (5.16.12.1/.3) | Input 1 → BV-2142 |  |  |
|  |  |  |  | Input 2 → BV-2126 |  |  |
|  |  |  |  | Output → BV-2317 |  |  |
| hw | 510 | Multiplication | freeze | Input → BV-2317 |  |  |
|  |  |  |  | Multiplier → 1 |  |  |
|  |  |  |  | Output → AV-2602 |  |  |
| hw | 520 | HLL | 5.16.16.4 heating plant request (and freeze protection: plant active) | High Limit → 9999 |  |  |
|  |  |  |  | Input → BV-2316 |  |  |
|  |  |  |  | Low Limit → AV-2602 |  |  |
|  |  |  |  | Output → AV-2601 |  |  |
| request_hours | — | Input | Request-Hours accumulator step x (Default Value - 5) | Output → AV-2603 | | |
| request_hours | — | Input | Automatic reset when run-hours exceed (Default Value - 400) | Output → AV-2604 | | |
| request_hours | — | Input | Level 4 alarm Cum%-Request-Hours above (Default Value - 70) | Output → AV-2605 | | |
| request_hours | — | Input | Level 4 alarm run-hours above (Default Value - 40) | Output → AV-2606 | | |
| request_hours | 530 | Multiplication | x in seconds | Input → AV-2603 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-2607 |  |  |
| request_hours | 540 | DOM | x-minute tick pulse | Delay (sec) → AV-2607 |  |  |
|  |  |  |  | Input → BV-2318 | ✓ |  |
|  |  |  |  | Output → BV-2318 |  |  |
| request_hours | 550 | Transfer | mode other than Unoccupied | Input → BV-405 | ✓ |  |
|  |  |  |  | Output → BV-2319 |  |  |
| request_hours | 560 | Runtime | system run-hours since commissioning (h) | Input → BV-2319 |  |  |
|  |  |  |  | Output → AV-2608 |  |  |
| request_hours | 570 | Subtraction | 5.1.14.2.a.3 System Run-Hours Total | Input 1 → AV-2608 |  |  |
|  |  |  |  | Input 2 → AV-2609 |  |  |
|  |  |  |  | Output → AV-2610 |  |  |
| request_hours | 580 | Within | run-hours > 400 (<=) | High Limit → AV-2604 |  |  |
|  |  |  |  | Input → AV-2610 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2320 |  |  |
| request_hours | 590 | Transfer | run-hours > 400 | Input → BV-2320 | ✓ |  |
|  |  |  |  | Output → BV-2321 |  |  |
| request_hours | 600 | Or | 5.1.14.2.a.5 automatic or operator reset | Input 1 → BV-2321 |  |  |
|  |  |  |  | Input 2 → BV-411 |  |  |
|  |  |  |  | Output → BV-2322 |  |  |
| request_hours | 610 | Switch | run-hours baseline (reset) | Control → BV-2322 |  |  |
|  |  |  |  | ON → AV-2608 |  |  |
|  |  |  |  | OFF → AV-2609 |  |  |
|  |  |  |  | Output → AV-2609 |  |  |
| request_hours | — | Output | Request-Hours CHW reset requests | In → AV-2611 | | |
| request_hours | 620 | And | tick while SystemOK | Input 1 → BV-2318 |  |  |
|  |  |  |  | Input 2 → BV-409 |  |  |
|  |  |  |  | Output → BV-2323 |  |  |
| request_hours | 630 | Multiplication | requests x tick | Input → AV-2583 |  |  |
|  |  |  |  | Multiplier → BV-2323 |  |  |
|  |  |  |  | Output → AV-2612 |  |  |
| request_hours | 640 | Division | x/60 h | Input → AV-2603 |  |  |
|  |  |  |  | Divisor → 60 |  |  |
|  |  |  |  | Output → AV-2613 |  |  |
| request_hours | 650 | Multiplication | requests x x/60 | Input → AV-2612 |  |  |
|  |  |  |  | Multiplier → AV-2613 |  |  |
|  |  |  |  | Output → AV-2614 |  |  |
| request_hours | 660 | Addition | accumulator + step | Input 1 → AV-2611 |  |  |
|  |  |  |  | Input 2 → AV-2614 |  |  |
|  |  |  |  | Output → AV-2615 |  |  |
| request_hours | 670 | Switch | 5.1.14.2.a.2/.5 CHW Request-Hours accumulator | Control → BV-2322 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2615 |  |  |
|  |  |  |  | Output → AV-2611 |  |  |
| request_hours | — | Output | Cumulative %-Request-Hours CHW | In → AV-2616 | | |
| request_hours | 680 | Multiplication | x 100 | Input → AV-2611 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-2617 |  |  |
| request_hours | 690 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2610 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-2618 |  |  |
| request_hours | 700 | Division | 5.1.14.2.a.4 CHW Cum%-Request-Hours | Input → AV-2617 |  |  |
|  |  |  |  | Divisor → AV-2618 |  |  |
|  |  |  |  | Output → AV-2616 |  |  |
| request_hours | — | Output | CHW request-hours Level 4 alarm condition | In → BV-2324 | | |
| request_hours | 710 | Within | multiplier > 0 (<=) | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-2561 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2325 |  |  |
| request_hours | 720 | Transfer | multiplier > 0 | Input → BV-2325 | ✓ |  |
|  |  |  |  | Output → BV-2326 |  |  |
| request_hours | 730 | Within | Cum% > 70 (<=) | High Limit → AV-2605 |  |  |
|  |  |  |  | Input → AV-2616 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2327 |  |  |
| request_hours | 740 | Transfer | Cum% > 70 | Input → BV-2327 | ✓ |  |
|  |  |  |  | Output → BV-2328 |  |  |
| request_hours | 750 | Within | run-hours > 40 (<=) | High Limit → AV-2606 |  |  |
|  |  |  |  | Input → AV-2610 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2329 |  |  |
| request_hours | 760 | Transfer | run-hours > 40 | Input → BV-2329 | ✓ |  |
|  |  |  |  | Output → BV-2330 |  |  |
| request_hours | 770 | And | 5.1.14.2.a.6 CHW alarm condition | Input 1 → BV-2326 |  |  |
|  |  |  |  | Input 2 → BV-2328 |  |  |
|  |  |  |  | Input 3 → BV-2330 |  |  |
|  |  |  |  | Output → BV-2324 |  |  |
| request_hours | — | Output | Request-Hours HW reset requests | In → AV-2619 | | |
| request_hours | 780 | And | tick while SystemOK | Input 1 → BV-2318 |  |  |
|  |  |  |  | Input 2 → BV-409 |  |  |
|  |  |  |  | Output → BV-2331 |  |  |
| request_hours | 790 | Multiplication | requests x tick | Input → AV-2598 |  |  |
|  |  |  |  | Multiplier → BV-2331 |  |  |
|  |  |  |  | Output → AV-2620 |  |  |
| request_hours | 800 | Division | x/60 h | Input → AV-2603 |  |  |
|  |  |  |  | Divisor → 60 |  |  |
|  |  |  |  | Output → AV-2621 |  |  |
| request_hours | 810 | Multiplication | requests x x/60 | Input → AV-2620 |  |  |
|  |  |  |  | Multiplier → AV-2621 |  |  |
|  |  |  |  | Output → AV-2622 |  |  |
| request_hours | 820 | Addition | accumulator + step | Input 1 → AV-2619 |  |  |
|  |  |  |  | Input 2 → AV-2622 |  |  |
|  |  |  |  | Output → AV-2623 |  |  |
| request_hours | 830 | Switch | 5.1.14.2.a.2/.5 HW Request-Hours accumulator | Control → BV-2322 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2623 |  |  |
|  |  |  |  | Output → AV-2619 |  |  |
| request_hours | — | Output | Cumulative %-Request-Hours HW | In → AV-2624 | | |
| request_hours | 840 | Multiplication | x 100 | Input → AV-2619 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-2625 |  |  |
| request_hours | 850 | HLL | run-hours guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2610 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-2626 |  |  |
| request_hours | 860 | Division | 5.1.14.2.a.4 HW Cum%-Request-Hours | Input → AV-2625 |  |  |
|  |  |  |  | Divisor → AV-2626 |  |  |
|  |  |  |  | Output → AV-2624 |  |  |
| request_hours | — | Output | HW request-hours Level 4 alarm condition | In → BV-2332 | | |
| request_hours | 870 | Within | multiplier > 0 (<=) | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-2562 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2333 |  |  |
| request_hours | 880 | Transfer | multiplier > 0 | Input → BV-2333 | ✓ |  |
|  |  |  |  | Output → BV-2334 |  |  |
| request_hours | 890 | Within | Cum% > 70 (<=) | High Limit → AV-2605 |  |  |
|  |  |  |  | Input → AV-2624 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2335 |  |  |
| request_hours | 900 | Transfer | Cum% > 70 | Input → BV-2335 | ✓ |  |
|  |  |  |  | Output → BV-2336 |  |  |
| request_hours | 910 | Within | run-hours > 40 (<=) | High Limit → AV-2606 |  |  |
|  |  |  |  | Input → AV-2610 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2337 |  |  |
| request_hours | 920 | Transfer | run-hours > 40 | Input → BV-2337 | ✓ |  |
|  |  |  |  | Output → BV-2338 |  |  |
| request_hours | 930 | And | 5.1.14.2.a.6 HW alarm condition | Input 1 → BV-2334 |  |  |
|  |  |  |  | Input 2 → BV-2336 |  |  |
|  |  |  |  | Input 3 → BV-2338 |  |  |
|  |  |  |  | Output → BV-2332 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_requests_*, test_request_hours_* | timelines agree with the stepwise reference |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- gate_fan = 0 reproduces the literal text (no supply-fan condition); set 1 to stop requests from an idle unit.
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
