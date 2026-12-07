# g36_ahub_alarm - AHU alarms, alarm rules, hierarchical suppression, SystemOK

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.13.1-.5, 5.1.12.1-.5, 5.1.19.2-.7, 5.1.14.2.a.6, 5.16.12.2/.3 alarms   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_alarm.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 259   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.1.12.1 | p.42 | Levels 1-4 carried in each alarm name; Level 2 = critical equipment, 3 = urgent, 4 = normal. |
| 5.1.12.3.a | p.42 | Exit hysteresis (time) default 5 s on every alarm (DOB). |
| 5.1.12.4 | p.43 | Latching default: L1, L2 latching (acknowledge required); L3, L4 non-latching. Parameter per alarm. |
| 5.1.12.5 | p.43 | Post-exit suppression defaults L1 0, L2 5 min, L3 24 h, L4 7 d; parameter per alarm. |
| 5.1.12.2.a/b | p.42 | Maintenance mode suppresses announcement of all alarms except Level 1 (still logged: *_log points); daily Level 3 reminder from a Schedule-block trigger. |
| 5.16.13.1 | p.132 | Fan runtime (Runtime block) above 1500 h -> Level 4; count restarts when acknowledged. |
| 5.16.13.2 | p.132 | Status differs from command for 15 s: commanded on / status off Level 2; commanded off / status on Level 4. Same rule applied to return and relief fans. |
| 5.16.13.3 | p.132 | Filter DP > MAX(DP100 x x^1.4, 12.5 Pa) for 10 min with airflow (or speed) > 20 %: Level 4 (x^1.4 piecewise-linear, < 0.5 % error). |
| 5.16.13.4/.5 | p.132 | Building pressure > 25 Pa for 5 min Level 3; < 0 Pa for 5 min Level 4. |
| 5.16.12.2/.3 | p.131 | Freeze stage 2 Level 3 (minimum ventilation interrupted); stage 3 Level 2 (unit shut down by freeze protection). |
| 5.1.19.2-.4 | p.55 | SystemOK = fan proven ON and SAT/DSP within tolerance of setpoint for 5 min and no inhibiting Level 1-3 alarm (inhibit flag per alarm; Level 4 do not inhibit by default). |
| 5.1.19.7 | p.56 | Fan failure-to-start / failure-to-stop alarms are never hierarchically suppressed. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-401 | IN (shared) | Supply airflow Vps (sum of VAV box airflow or AFMS) | L/s | 0 | 5.16.1.1.c |
| AV-402 | IN (shared) | Duct static pressure (DSP) | Pa | 0 | 4.6 AI: duct static pressure |
| AV-403 | IN (shared) | Duct static pressure setpoint | Pa | 120 | T&R output, Table 5.16.1.2 |
| AV-404 | IN (shared) | Supply fan speed command | % | 0 | 4.6 AO: supply fan speed |
| AV-405 | IN (shared) | Supply air temperature | C | 13 | 4.6 AI: supply air temperature |
| AV-409 | IN (shared) | Supply air temperature setpoint | C | 18 | 5.16.2.2 |
| AV-2502 | IN (shared) | Building static pressure (5-min average, highest sensor) | Pa | 0 |  |
| AV-2627 | IN | Filter differential pressure | Pa | 0 |  |
| BV-406 | IN (shared) | Supply fan start/stop command |  | 0 | 4.6 DO: supply fan start/stop |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-410 | IN (shared) | Supply fan status (DI, VFD status) |  | 0 | 4.6 DI: supply fan status |
| BV-2126 | IN (shared) | Freeze stage 3 active (unit shut down) |  | 0 |  |
| BV-2133 | IN (shared) | Freeze stage 2 active (OA dampers closed 1 h) |  | 0 |  |
| BV-2217 | IN (shared) | Return fan status (proven ON) |  | 0 |  |
| BV-2218 | IN (shared) | Relief fan 1 status |  | 0 |  |
| BV-2219 | IN (shared) | Relief fan 2 status |  | 0 |  |
| BV-2237 | IN (shared) | Return fan start command |  | 0 |  |
| BV-2277 | IN (shared) | Relief fan 1 start command |  | 0 |  |
| BV-2286 | IN (shared) | Relief fan 2 start command |  | 0 |  |
| BV-2324 | IN (shared) | CHW request-hours Level 4 alarm condition |  | 0 |  |
| BV-2332 | IN (shared) | HW request-hours Level 4 alarm condition |  | 0 |  |
| BV-2339 | IN | Any AFDD fault alarm active |  | 0 |  |
| BV-2340 | IN | Operator alarm acknowledge |  | 0 |  |
| BV-2341 | IN | AHU in maintenance mode |  | 0 | 5.1.12.2 |
| BV-2342 | IN | Daily maintenance-mode reminder trigger (Schedule block pulse) |  | 0 | 5.1.12.2.b scheduled time: from a Schedule block, not in the catalogue |
| BV-2343 | IN | CHW plant system SystemOK |  | 1 |  |
| BV-2344 | IN | HW plant system SystemOK |  | 1 |  |
| AV-2300 | PAR (shared) | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) |  | 1 |  |
| AV-2628 | PAR | Maintenance interval (Default Value - 1500 h) | h | 1500 | 5.16.13.1: 1500 hours |
| AV-2629 | PAR | Fan alarm delay (Default Value - 15 s) | s | 15 | 5.16.13.2: 15 s |
| AV-2630 | PAR | DP100 filter high-limit DP at design airflow (Default Value - 250 Pa) | Pa | 250 | 3.1.4.4 (filter manufacturer) PLACEHOLDER |
| AV-2631 | PAR | Filter DP constant threshold (transducer accuracy) (Default Value - 12.5 Pa) | Pa | 12.5 | 5.16.13.3: 12.5 Pa (0.05 in.) or transducer accuracy |
| AV-2632 | PAR | Design supply airflow (Default Value - 1000 L/s) | L/s | 1000 | design value for % airflow; PLACEHOLDER |
| AV-2633 | PAR | Filter alarm only above airflow fraction (Default Value - 0.2) |  | 0.2 | 5.16.13.3: 20 % |
| AV-2634 | PAR | Filter alarm delay (Default Value - 600 s) | s | 600 | 5.16.13.3: 10 minutes |
| AV-2635 | PAR | High building pressure alarm limit (Default Value - 25 Pa) | Pa | 25 | 5.16.13.4: 25 Pa (0.10 in.) |
| AV-2636 | PAR | Low building pressure alarm limit (Default Value - 0 Pa) | Pa | 0 | 5.16.13.5: 0 Pa |
| AV-2637 | PAR | Building pressure alarm delay (Default Value - 300 s) | s | 300 | 5.16.13.4/.5: 5 minutes |
| AV-2638 | PAR | SystemOK: SAT tolerance (Default Value - 1 K) | K | 1 | 5.1.19.3.b: threshold not defined; Table 5.16.14.7 eps_SAT |
| AV-2639 | PAR | SystemOK: duct static pressure tolerance (Default Value - 25 Pa) | Pa | 25 | 5.1.19.3.b: Table 5.16.14.7 eps_DSP |
| AV-2640 | PAR | SystemOK: achieving setpoint for at least (Default Value - 300 s) | s | 300 | 5.1.19.3.b: 5 minutes |
| AV-2644 | PAR | AHU fan maintenance interval exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2645 | PAR | AHU fan maintenance interval post-exit suppression (Default Value - 604800 s) | s | 604800 |  |
| AV-2646 | PAR | AHU fan maintenance interval entry delay (Default Value - 0 s) | s | 0 |  |
| AV-2647 | PAR | AHU fan commanded on, status off exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2648 | PAR | AHU fan commanded on, status off post-exit suppression (Default Value - 300 s) | s | 300 |  |
| AV-2649 | PAR | AHU fan commanded on, status off entry delay (Default Value - 15 s) | s | 15 |  |
| AV-2650 | PAR | AHU fan commanded off, status on exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2651 | PAR | AHU fan commanded off, status on post-exit suppression (Default Value - 604800 s) | s | 604800 |  |
| AV-2652 | PAR | AHU fan commanded off, status on entry delay (Default Value - 15 s) | s | 15 |  |
| AV-2653 | PAR | Return fan commanded on, status off exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2654 | PAR | Return fan commanded on, status off post-exit suppression (Default Value - 300 s) | s | 300 |  |
| AV-2655 | PAR | Return fan commanded on, status off entry delay (Default Value - 15 s) | s | 15 |  |
| AV-2656 | PAR | Relief fan 1 commanded on, status off exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2657 | PAR | Relief fan 1 commanded on, status off post-exit suppression (Default Value - 300 s) | s | 300 |  |
| AV-2658 | PAR | Relief fan 1 commanded on, status off entry delay (Default Value - 15 s) | s | 15 |  |
| AV-2659 | PAR | Relief fan 2 commanded on, status off exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2660 | PAR | Relief fan 2 commanded on, status off post-exit suppression (Default Value - 300 s) | s | 300 |  |
| AV-2661 | PAR | Relief fan 2 commanded on, status off entry delay (Default Value - 15 s) | s | 15 |  |
| AV-2732 | PAR | Filter pressure drop high exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2733 | PAR | Filter pressure drop high post-exit suppression (Default Value - 604800 s) | s | 604800 |  |
| AV-2734 | PAR | Filter pressure drop high entry delay (Default Value - 600 s) | s | 600 |  |
| AV-2735 | PAR | High building pressure exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2736 | PAR | High building pressure post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-2737 | PAR | High building pressure entry delay (Default Value - 300 s) | s | 300 |  |
| AV-2738 | PAR | Low building pressure exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2739 | PAR | Low building pressure post-exit suppression (Default Value - 604800 s) | s | 604800 |  |
| AV-2740 | PAR | Low building pressure entry delay (Default Value - 300 s) | s | 300 |  |
| AV-2741 | PAR | Freeze stage 2: minimum ventilation interrupted exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2742 | PAR | Freeze stage 2: minimum ventilation interrupted post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-2743 | PAR | Freeze stage 2: minimum ventilation interrupted entry delay (Default Value - 0 s) | s | 0 |  |
| AV-2744 | PAR | Freeze stage 3: unit shut down by freeze protection exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2745 | PAR | Freeze stage 3: unit shut down by freeze protection post-exit suppression (Default Value - 300 s) | s | 300 |  |
| AV-2746 | PAR | Freeze stage 3: unit shut down by freeze protection entry delay (Default Value - 0 s) | s | 0 |  |
| AV-2747 | PAR | CHW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2748 | PAR | CHW reset requests driven by this AHU (Cum%-Request-Hours) post-exit suppression (Default Value - 604800 s) | s | 604800 |  |
| AV-2749 | PAR | CHW reset requests driven by this AHU (Cum%-Request-Hours) entry delay (Default Value - 0 s) | s | 0 |  |
| AV-2750 | PAR | HW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-2751 | PAR | HW reset requests driven by this AHU (Cum%-Request-Hours) post-exit suppression (Default Value - 604800 s) | s | 604800 |  |
| AV-2752 | PAR | HW reset requests driven by this AHU (Cum%-Request-Hours) entry delay (Default Value - 0 s) | s | 0 |  |
| BV-2345 | PAR | Use fan speed as airflow indicator (1 = total airflow not known) (Default Value - 0) |  | 0 | 5.16.13.3 |
| BV-2355 | PAR | AHU fan maintenance interval latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2368 | PAR | AHU fan commanded on, status off latching (1/0) (Default Value - 1) |  | 1 |  |
| BV-2380 | PAR | AHU fan commanded off, status on latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2392 | PAR | Return fan commanded on, status off latching (1/0) (Default Value - 1) |  | 1 |  |
| BV-2404 | PAR | Relief fan 1 commanded on, status off latching (1/0) (Default Value - 1) |  | 1 |  |
| BV-2416 | PAR | Relief fan 2 commanded on, status off latching (1/0) (Default Value - 1) |  | 1 |  |
| BV-2432 | PAR | Filter pressure drop high latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2450 | PAR | High building pressure latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2464 | PAR | Low building pressure latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2475 | PAR | Freeze stage 2: minimum ventilation interrupted latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2486 | PAR | Freeze stage 3: unit shut down by freeze protection latching (1/0) (Default Value - 1) |  | 1 |  |
| BV-2497 | PAR | CHW reset requests driven by this AHU (Cum%-Request-Hours) latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2508 | PAR | HW reset requests driven by this AHU (Cum%-Request-Hours) latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2525 | PAR | Alarm inhibits SystemOK: supply fan failure to start (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2527 | PAR | Alarm inhibits SystemOK: return fan failure (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2529 | PAR | Alarm inhibits SystemOK: relief fan 1 failure (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2531 | PAR | Alarm inhibits SystemOK: relief fan 2 failure (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2533 | PAR | Alarm inhibits SystemOK: freeze stage 2 (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2535 | PAR | Alarm inhibits SystemOK: freeze stage 3 (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2537 | PAR | Alarm inhibits SystemOK: high building pressure (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2539 | PAR | Alarm inhibits SystemOK: AFDD fault (1/0) (Default Value - 1) |  | 1 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2541 | PAR | Alarm inhibits SystemOK: supply fan failure to stop (1/0) (Default Value - 0) |  | 0 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2543 | PAR | Alarm inhibits SystemOK: fan maintenance interval (1/0) (Default Value - 0) |  | 0 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2545 | PAR | Alarm inhibits SystemOK: filter (1/0) (Default Value - 0) |  | 0 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| BV-2547 | PAR | Alarm inhibits SystemOK: low building pressure (1/0) (Default Value - 0) |  | 0 | 5.1.19.4.a: Level 1-3 inhibit by default; 5.1.19.4.b operator choice |
| AV-2730 | OUT | Filter DP alarm limit (larger of DP100*x^1.4 and 12.5 Pa) | Pa |  |  |
| BV-409 | OUT (shared) | SystemOK (5.1.19) for request-hours accumulators |  |  | default TRUE; 5.1.19 hierarchical alarm suppression is not implemented in ahu_a |
| BV-2220 | OUT (shared) | Relief fan 1 Level 2 fan alarm |  |  |  |
| BV-2221 | OUT (shared) | Relief fan 2 Level 2 fan alarm |  |  |  |
| BV-2353 | OUT | AHU fan maintenance interval (Level 4, logged, unsuppressed) |  |  |  |
| BV-2358 | OUT | AHU fan maintenance interval (Level 4) |  |  |  |
| BV-2366 | OUT | AHU fan commanded on, status off (Level 2, logged, unsuppressed) |  |  |  |
| BV-2371 | OUT | AHU fan commanded on, status off (Level 2) |  |  |  |
| BV-2378 | OUT | AHU fan commanded off, status on (Level 4, logged, unsuppressed) |  |  |  |
| BV-2383 | OUT | AHU fan commanded off, status on (Level 4) |  |  |  |
| BV-2390 | OUT | Return fan commanded on, status off (Level 2, logged, unsuppressed) |  |  |  |
| BV-2395 | OUT | Return fan commanded on, status off (Level 2) |  |  |  |
| BV-2402 | OUT | Relief fan 1 commanded on, status off (Level 2, logged, unsuppressed) |  |  |  |
| BV-2407 | OUT | Relief fan 1 commanded on, status off (Level 2) |  |  |  |
| BV-2414 | OUT | Relief fan 2 commanded on, status off (Level 2, logged, unsuppressed) |  |  |  |
| BV-2419 | OUT | Relief fan 2 commanded on, status off (Level 2) |  |  |  |
| BV-2430 | OUT | Filter pressure drop high (Level 4, logged, unsuppressed) |  |  |  |
| BV-2435 | OUT | Filter pressure drop high (Level 4) |  |  |  |
| BV-2448 | OUT | High building pressure (Level 3, logged, unsuppressed) |  |  |  |
| BV-2453 | OUT | High building pressure (Level 3) |  |  |  |
| BV-2462 | OUT | Low building pressure (Level 4, logged, unsuppressed) |  |  |  |
| BV-2467 | OUT | Low building pressure (Level 4) |  |  |  |
| BV-2473 | OUT | Freeze stage 2: minimum ventilation interrupted (Level 3, logged, unsuppressed) |  |  |  |
| BV-2478 | OUT | Freeze stage 2: minimum ventilation interrupted (Level 3) |  |  |  |
| BV-2484 | OUT | Freeze stage 3: unit shut down by freeze protection (Level 2, logged, unsuppressed) |  |  |  |
| BV-2489 | OUT | Freeze stage 3: unit shut down by freeze protection (Level 2) |  |  |  |
| BV-2495 | OUT | CHW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4, logged, unsuppressed) |  |  |  |
| BV-2500 | OUT | CHW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4) |  |  |  |
| BV-2506 | OUT | HW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4, logged, unsuppressed) |  |  |  |
| BV-2511 | OUT | HW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4) |  |  |  |
| BV-2512 | OUT | Device still in maintenance mode (daily, Level 3) |  |  |  |
| AV-2641 | scratch | supply fan runtime (h) |  |  |  |
| AV-2642 | scratch | runtime at last acknowledge |  |  |  |
| AV-2643 | scratch | hours since interval reset |  |  |  |
| AV-2662 | scratch | speed fraction |  |  |  |
| AV-2663 | scratch | guard |  |  |  |
| AV-2664 | scratch | airflow fraction |  |  |  |
| AV-2665 | scratch | airflow fraction x |  |  |  |
| AV-2666 | scratch | x clamped to 0.2..1.2 |  |  |  |
| AV-2667 | scratch | x - 0.2 |  |  |  |
| AV-2668 | scratch | hinge 0.2 |  |  |  |
| AV-2669 | scratch | x - 0.25 |  |  |  |
| AV-2670 | scratch | hinge 0.25 |  |  |  |
| AV-2671 | scratch | x - 0.3 |  |  |  |
| AV-2672 | scratch | hinge 0.3 |  |  |  |
| AV-2673 | scratch | x - 0.35 |  |  |  |
| AV-2674 | scratch | hinge 0.35 |  |  |  |
| AV-2675 | scratch | x - 0.4 |  |  |  |
| AV-2676 | scratch | hinge 0.4 |  |  |  |
| AV-2677 | scratch | x - 0.45 |  |  |  |
| AV-2678 | scratch | hinge 0.45 |  |  |  |
| AV-2679 | scratch | x - 0.5 |  |  |  |
| AV-2680 | scratch | hinge 0.5 |  |  |  |
| AV-2681 | scratch | x - 0.55 |  |  |  |
| AV-2682 | scratch | hinge 0.55 |  |  |  |
| AV-2683 | scratch | x - 0.6 |  |  |  |
| AV-2684 | scratch | hinge 0.6 |  |  |  |
| AV-2685 | scratch | x - 0.65 |  |  |  |
| AV-2686 | scratch | hinge 0.65 |  |  |  |
| AV-2687 | scratch | x - 0.7 |  |  |  |
| AV-2688 | scratch | hinge 0.7 |  |  |  |
| AV-2689 | scratch | x - 0.75 |  |  |  |
| AV-2690 | scratch | hinge 0.75 |  |  |  |
| AV-2691 | scratch | x - 0.8 |  |  |  |
| AV-2692 | scratch | hinge 0.8 |  |  |  |
| AV-2693 | scratch | x - 0.85 |  |  |  |
| AV-2694 | scratch | hinge 0.85 |  |  |  |
| AV-2695 | scratch | x - 0.9 |  |  |  |
| AV-2696 | scratch | hinge 0.9 |  |  |  |
| AV-2697 | scratch | x - 0.95 |  |  |  |
| AV-2698 | scratch | hinge 0.95 |  |  |  |
| AV-2699 | scratch | x - 1.0 |  |  |  |
| AV-2700 | scratch | hinge 1.0 |  |  |  |
| AV-2701 | scratch | x - 1.05 |  |  |  |
| AV-2702 | scratch | hinge 1.05 |  |  |  |
| AV-2703 | scratch | x - 1.1 |  |  |  |
| AV-2704 | scratch | hinge 1.1 |  |  |  |
| AV-2705 | scratch | x - 1.15 |  |  |  |
| AV-2706 | scratch | hinge 1.15 |  |  |  |
| AV-2707 | scratch | slope increment |  |  |  |
| AV-2708 | scratch | slope increment |  |  |  |
| AV-2709 | scratch | slope increment |  |  |  |
| AV-2710 | scratch | slope increment |  |  |  |
| AV-2711 | scratch | slope increment |  |  |  |
| AV-2712 | scratch | slope increment |  |  |  |
| AV-2713 | scratch | slope increment |  |  |  |
| AV-2714 | scratch | slope increment |  |  |  |
| AV-2715 | scratch | slope increment |  |  |  |
| AV-2716 | scratch | slope increment |  |  |  |
| AV-2717 | scratch | slope increment |  |  |  |
| AV-2718 | scratch | slope increment |  |  |  |
| AV-2719 | scratch | slope increment |  |  |  |
| AV-2720 | scratch | slope increment |  |  |  |
| AV-2721 | scratch | slope increment |  |  |  |
| AV-2722 | scratch | slope increment |  |  |  |
| AV-2723 | scratch | slope increment |  |  |  |
| AV-2724 | scratch | slope increment |  |  |  |
| AV-2725 | scratch | slope increment |  |  |  |
| AV-2726 | scratch | slope increment |  |  |  |
| AV-2727 | scratch | x^1.4 (piecewise-linear) part |  |  |  |
| AV-2728 | scratch | x^1.4 (piecewise-linear) part |  |  |  |
| AV-2729 | scratch | x^1.4 (piecewise-linear) |  |  |  |
| AV-2731 | scratch | DPx = DP100 * x^1.4 |  |  |  |
| AV-2753 | scratch | SATsp + tol |  |  |  |
| AV-2754 | scratch | SATsp - tol |  |  |  |
| AV-2755 | scratch | DSPsp + tol |  |  |  |
| AV-2756 | scratch | DSPsp - tol |  |  |  |
| BV-2346 | scratch | hours > 1500 (<=) |  |  |  |
| BV-2347 | scratch | hours > 1500 |  |  |  |
| BV-2348 | scratch | AHU fan maintenance interval post-exit suppression active |  |  |  |
| BV-2349 | scratch | AHU fan maintenance interval condition armed |  |  |  |
| BV-2350 | scratch | AHU fan maintenance interval entry delay |  |  |  |
| BV-2351 | scratch | AHU fan maintenance interval exit hysteresis |  |  |  |
| BV-2352 | scratch | AHU fan maintenance interval post-exit timer |  |  |  |
| BV-2354 | scratch | AHU fan maintenance interval announced |  |  |  |
| BV-2356 | scratch | AHU fan maintenance interval acknowledged and cleared |  |  |  |
| BV-2357 | scratch | AHU fan maintenance interval latch |  |  |  |
| BV-2359 | scratch | acknowledged while alarm active |  |  |  |
| BV-2360 | scratch | cmd on, status off |  |  |  |
| BV-2361 | scratch | AHU fan commanded on, status off post-exit suppression active |  |  |  |
| BV-2362 | scratch | AHU fan commanded on, status off condition armed |  |  |  |
| BV-2363 | scratch | AHU fan commanded on, status off entry delay |  |  |  |
| BV-2364 | scratch | AHU fan commanded on, status off exit hysteresis |  |  |  |
| BV-2365 | scratch | AHU fan commanded on, status off post-exit timer |  |  |  |
| BV-2367 | scratch | AHU fan commanded on, status off announced |  |  |  |
| BV-2369 | scratch | AHU fan commanded on, status off acknowledged and cleared |  |  |  |
| BV-2370 | scratch | AHU fan commanded on, status off latch |  |  |  |
| BV-2372 | scratch | cmd off, status on |  |  |  |
| BV-2373 | scratch | AHU fan commanded off, status on post-exit suppression active |  |  |  |
| BV-2374 | scratch | AHU fan commanded off, status on condition armed |  |  |  |
| BV-2375 | scratch | AHU fan commanded off, status on entry delay |  |  |  |
| BV-2376 | scratch | AHU fan commanded off, status on exit hysteresis |  |  |  |
| BV-2377 | scratch | AHU fan commanded off, status on post-exit timer |  |  |  |
| BV-2379 | scratch | AHU fan commanded off, status on announced |  |  |  |
| BV-2381 | scratch | AHU fan commanded off, status on acknowledged and cleared |  |  |  |
| BV-2382 | scratch | AHU fan commanded off, status on latch |  |  |  |
| BV-2384 | scratch | RF cmd on, status off |  |  |  |
| BV-2385 | scratch | Return fan commanded on, status off post-exit suppression active |  |  |  |
| BV-2386 | scratch | Return fan commanded on, status off condition armed |  |  |  |
| BV-2387 | scratch | Return fan commanded on, status off entry delay |  |  |  |
| BV-2388 | scratch | Return fan commanded on, status off exit hysteresis |  |  |  |
| BV-2389 | scratch | Return fan commanded on, status off post-exit timer |  |  |  |
| BV-2391 | scratch | Return fan commanded on, status off announced |  |  |  |
| BV-2393 | scratch | Return fan commanded on, status off acknowledged and cleared |  |  |  |
| BV-2394 | scratch | Return fan commanded on, status off latch |  |  |  |
| BV-2396 | scratch | RLF1 cmd on, status off |  |  |  |
| BV-2397 | scratch | Relief fan 1 commanded on, status off post-exit suppression active |  |  |  |
| BV-2398 | scratch | Relief fan 1 commanded on, status off condition armed |  |  |  |
| BV-2399 | scratch | Relief fan 1 commanded on, status off entry delay |  |  |  |
| BV-2400 | scratch | Relief fan 1 commanded on, status off exit hysteresis |  |  |  |
| BV-2401 | scratch | Relief fan 1 commanded on, status off post-exit timer |  |  |  |
| BV-2403 | scratch | Relief fan 1 commanded on, status off announced |  |  |  |
| BV-2405 | scratch | Relief fan 1 commanded on, status off acknowledged and cleared |  |  |  |
| BV-2406 | scratch | Relief fan 1 commanded on, status off latch |  |  |  |
| BV-2408 | scratch | RLF2 cmd on, status off |  |  |  |
| BV-2409 | scratch | Relief fan 2 commanded on, status off post-exit suppression active |  |  |  |
| BV-2410 | scratch | Relief fan 2 commanded on, status off condition armed |  |  |  |
| BV-2411 | scratch | Relief fan 2 commanded on, status off entry delay |  |  |  |
| BV-2412 | scratch | Relief fan 2 commanded on, status off exit hysteresis |  |  |  |
| BV-2413 | scratch | Relief fan 2 commanded on, status off post-exit timer |  |  |  |
| BV-2415 | scratch | Relief fan 2 commanded on, status off announced |  |  |  |
| BV-2417 | scratch | Relief fan 2 commanded on, status off acknowledged and cleared |  |  |  |
| BV-2418 | scratch | Relief fan 2 commanded on, status off latch |  |  |  |
| BV-2420 | scratch | filter DP > limit (<=) |  |  |  |
| BV-2421 | scratch | filter DP > limit |  |  |  |
| BV-2422 | scratch | airflow > 20 % (<=) |  |  |  |
| BV-2423 | scratch | airflow > 20 % |  |  |  |
| BV-2424 | scratch | filter condition |  |  |  |
| BV-2425 | scratch | Filter pressure drop high post-exit suppression active |  |  |  |
| BV-2426 | scratch | Filter pressure drop high condition armed |  |  |  |
| BV-2427 | scratch | Filter pressure drop high entry delay |  |  |  |
| BV-2428 | scratch | Filter pressure drop high exit hysteresis |  |  |  |
| BV-2429 | scratch | Filter pressure drop high post-exit timer |  |  |  |
| BV-2431 | scratch | Filter pressure drop high announced |  |  |  |
| BV-2433 | scratch | Filter pressure drop high acknowledged and cleared |  |  |  |
| BV-2434 | scratch | Filter pressure drop high latch |  |  |  |
| BV-2436 | scratch | building pressure sensor required (5.16.7 options) == 1 |  |  |  |
| BV-2437 | scratch | building pressure sensor required (5.16.7 options) == 2 |  |  |  |
| BV-2438 | scratch | building pressure sensor required (5.16.7 options) == 3 |  |  |  |
| BV-2439 | scratch | building pressure sensor required (5.16.7 options) |  |  |  |
| BV-2440 | scratch | Pb > 25 Pa (<=) |  |  |  |
| BV-2441 | scratch | Pb > 25 Pa |  |  |  |
| BV-2442 | scratch | high |  |  |  |
| BV-2443 | scratch | High building pressure post-exit suppression active |  |  |  |
| BV-2444 | scratch | High building pressure condition armed |  |  |  |
| BV-2445 | scratch | High building pressure entry delay |  |  |  |
| BV-2446 | scratch | High building pressure exit hysteresis |  |  |  |
| BV-2447 | scratch | High building pressure post-exit timer |  |  |  |
| BV-2449 | scratch | High building pressure announced |  |  |  |
| BV-2451 | scratch | High building pressure acknowledged and cleared |  |  |  |
| BV-2452 | scratch | High building pressure latch |  |  |  |
| BV-2454 | scratch | Pb < 0 Pa (<=) |  |  |  |
| BV-2455 | scratch | Pb < 0 Pa |  |  |  |
| BV-2456 | scratch | low |  |  |  |
| BV-2457 | scratch | Low building pressure post-exit suppression active |  |  |  |
| BV-2458 | scratch | Low building pressure condition armed |  |  |  |
| BV-2459 | scratch | Low building pressure entry delay |  |  |  |
| BV-2460 | scratch | Low building pressure exit hysteresis |  |  |  |
| BV-2461 | scratch | Low building pressure post-exit timer |  |  |  |
| BV-2463 | scratch | Low building pressure announced |  |  |  |
| BV-2465 | scratch | Low building pressure acknowledged and cleared |  |  |  |
| BV-2466 | scratch | Low building pressure latch |  |  |  |
| BV-2468 | scratch | Freeze stage 2: minimum ventilation interrupted post-exit suppression active |  |  |  |
| BV-2469 | scratch | Freeze stage 2: minimum ventilation interrupted condition armed |  |  |  |
| BV-2470 | scratch | Freeze stage 2: minimum ventilation interrupted entry delay |  |  |  |
| BV-2471 | scratch | Freeze stage 2: minimum ventilation interrupted exit hysteresis |  |  |  |
| BV-2472 | scratch | Freeze stage 2: minimum ventilation interrupted post-exit timer |  |  |  |
| BV-2474 | scratch | Freeze stage 2: minimum ventilation interrupted announced |  |  |  |
| BV-2476 | scratch | Freeze stage 2: minimum ventilation interrupted acknowledged and cleared |  |  |  |
| BV-2477 | scratch | Freeze stage 2: minimum ventilation interrupted latch |  |  |  |
| BV-2479 | scratch | Freeze stage 3: unit shut down by freeze protection post-exit suppression active |  |  |  |
| BV-2480 | scratch | Freeze stage 3: unit shut down by freeze protection condition armed |  |  |  |
| BV-2481 | scratch | Freeze stage 3: unit shut down by freeze protection entry delay |  |  |  |
| BV-2482 | scratch | Freeze stage 3: unit shut down by freeze protection exit hysteresis |  |  |  |
| BV-2483 | scratch | Freeze stage 3: unit shut down by freeze protection post-exit timer |  |  |  |
| BV-2485 | scratch | Freeze stage 3: unit shut down by freeze protection announced |  |  |  |
| BV-2487 | scratch | Freeze stage 3: unit shut down by freeze protection acknowledged and cleared |  |  |  |
| BV-2488 | scratch | Freeze stage 3: unit shut down by freeze protection latch |  |  |  |
| BV-2490 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) post-exit suppression active |  |  |  |
| BV-2491 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) condition armed |  |  |  |
| BV-2492 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) entry delay |  |  |  |
| BV-2493 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis |  |  |  |
| BV-2494 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) post-exit timer |  |  |  |
| BV-2496 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) announced |  |  |  |
| BV-2498 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) acknowledged and cleared |  |  |  |
| BV-2499 | scratch | CHW reset requests driven by this AHU (Cum%-Request-Hours) latch |  |  |  |
| BV-2501 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) post-exit suppression active |  |  |  |
| BV-2502 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) condition armed |  |  |  |
| BV-2503 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) entry delay |  |  |  |
| BV-2504 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis |  |  |  |
| BV-2505 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) post-exit timer |  |  |  |
| BV-2507 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) announced |  |  |  |
| BV-2509 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) acknowledged and cleared |  |  |  |
| BV-2510 | scratch | HW reset requests driven by this AHU (Cum%-Request-Hours) latch |  |  |  |
| BV-2513 | scratch | SAT below SP + tol (<=) |  |  |  |
| BV-2514 | scratch | SAT below SP + tol |  |  |  |
| BV-2515 | scratch | SAT above SP - tol (<=) |  |  |  |
| BV-2516 | scratch | SAT above SP - tol |  |  |  |
| BV-2517 | scratch | SAT within tolerance |  |  |  |
| BV-2518 | scratch | DSP below SP + tol (<=) |  |  |  |
| BV-2519 | scratch | DSP below SP + tol |  |  |  |
| BV-2520 | scratch | DSP above SP - tol (<=) |  |  |  |
| BV-2521 | scratch | DSP above SP - tol |  |  |  |
| BV-2522 | scratch | DSP within tolerance |  |  |  |
| BV-2523 | scratch | proven ON and at setpoints |  |  |  |
| BV-2524 | scratch | 5.1.19.3.a/b achieving setpoints for 5 min |  |  |  |
| BV-2526 | scratch | supply fan failure to start inhibits SystemOK |  |  |  |
| BV-2528 | scratch | return fan failure inhibits SystemOK |  |  |  |
| BV-2530 | scratch | relief fan 1 failure inhibits SystemOK |  |  |  |
| BV-2532 | scratch | relief fan 2 failure inhibits SystemOK |  |  |  |
| BV-2534 | scratch | freeze stage 2 inhibits SystemOK |  |  |  |
| BV-2536 | scratch | freeze stage 3 inhibits SystemOK |  |  |  |
| BV-2538 | scratch | high building pressure inhibits SystemOK |  |  |  |
| BV-2540 | scratch | AFDD fault inhibits SystemOK |  |  |  |
| BV-2542 | scratch | supply fan failure to stop inhibits SystemOK |  |  |  |
| BV-2544 | scratch | fan maintenance interval inhibits SystemOK |  |  |  |
| BV-2546 | scratch | filter inhibits SystemOK |  |  |  |
| BV-2548 | scratch | low building pressure inhibits SystemOK |  |  |  |
| BV-2549 | scratch | any inhibiting alarm |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 0 (seq -) |
| maintenance_interval | 16 (seq 10-160) |
| fan_alarms | 57 (seq 170-730) |
| filter | 85 (seq 740-1580) |
| building_pressure | 30 (seq 1590-1880) |
| freeze_alarms | 20 (seq 1890-2080) |
| request_hours_alarms | 20 (seq 2090-2280) |
| maintenance_mode | 1 (seq 2290-2290) |
| system_ok | 30 (seq 2300-2590) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | Supply fan start/stop command | Output → BV-406 | | |
| main | — | Input | Supply fan status (DI, VFD status) | Output → BV-410 | | |
| main | — | Input | Supply air temperature | Output → AV-405 | | |
| main | — | Input | Supply air temperature setpoint | Output → AV-409 | | |
| main | — | Input | Duct static pressure (DSP) | Output → AV-402 | | |
| main | — | Input | Duct static pressure setpoint | Output → AV-403 | | |
| main | — | Input | Supply fan speed command | Output → AV-404 | | |
| main | — | Input | Supply airflow Vps (sum of VAV box airflow or AFMS) | Output → AV-401 | | |
| main | — | Input | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) | Output → AV-2300 | | |
| main | — | Input | Building static pressure (5-min average) | Output → AV-2502 | | |
| main | — | Input | Filter differential pressure | Output → AV-2627 | | |
| main | — | Input | Freeze stage 2 active | Output → BV-2133 | | |
| main | — | Input | Freeze stage 3 active | Output → BV-2126 | | |
| main | — | Input | Return fan start command | Output → BV-2237 | | |
| main | — | Input | Return fan status | Output → BV-2217 | | |
| main | — | Input | Relief fan 1 start command | Output → BV-2277 | | |
| main | — | Input | Relief fan 2 start command | Output → BV-2286 | | |
| main | — | Input | Relief fan 1 status | Output → BV-2218 | | |
| main | — | Input | Relief fan 2 status | Output → BV-2219 | | |
| main | — | Input | CHW request-hours Level 4 condition | Output → BV-2324 | | |
| main | — | Input | HW request-hours Level 4 condition | Output → BV-2332 | | |
| main | — | Input | Any AFDD fault alarm active | Output → BV-2339 | | |
| main | — | Input | Operator alarm acknowledge | Output → BV-2340 | | |
| main | — | Input | AHU in maintenance mode | Output → BV-2341 | | |
| main | — | Input | Daily maintenance-mode reminder trigger (Schedule block pulse) | Output → BV-2342 | | |
| main | — | Input | CHW plant system SystemOK | Output → BV-2343 | | |
| main | — | Input | HW plant system SystemOK | Output → BV-2344 | | |
| main | — | Input | Maintenance interval (Default Value - 1500) | Output → AV-2628 | | |
| main | — | Input | Fan alarm delay (Default Value - 15) | Output → AV-2629 | | |
| main | — | Input | DP100 filter high-limit DP at design airflow (Default Value - 250) | Output → AV-2630 | | |
| main | — | Input | Filter DP constant threshold (transducer accuracy) (Default Value - 12.5) | Output → AV-2631 | | |
| main | — | Input | Design supply airflow (Default Value - 1000) | Output → AV-2632 | | |
| main | — | Input | Use fan speed as airflow indicator (1 = total airflow not known) (Default Value - 0) | Output → BV-2345 | | |
| main | — | Input | Filter alarm only above airflow fraction (Default Value - 0.2) | Output → AV-2633 | | |
| main | — | Input | Filter alarm delay (Default Value - 600) | Output → AV-2634 | | |
| main | — | Input | High building pressure alarm limit (Default Value - 25) | Output → AV-2635 | | |
| main | — | Input | Low building pressure alarm limit (Default Value - 0) | Output → AV-2636 | | |
| main | — | Input | Building pressure alarm delay (Default Value - 300) | Output → AV-2637 | | |
| main | — | Input | SystemOK: SAT tolerance (Default Value - 1) | Output → AV-2638 | | |
| main | — | Input | SystemOK: duct static pressure tolerance (Default Value - 25) | Output → AV-2639 | | |
| main | — | Input | SystemOK: achieving setpoint for at least (Default Value - 300) | Output → AV-2640 | | |
| maintenance_interval | 10 | Runtime | supply fan runtime (h) | Input → BV-407 |  |  |
|  |  |  |  | Output → AV-2641 |  |  |
| maintenance_interval | 20 | Subtraction | hours since interval reset | Input 1 → AV-2641 |  |  |
|  |  |  |  | Input 2 → AV-2642 |  |  |
|  |  |  |  | Output → AV-2643 |  |  |
| maintenance_interval | 30 | Within | hours > 1500 (<=) | High Limit → AV-2628 |  |  |
|  |  |  |  | Input → AV-2643 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2346 |  |  |
| maintenance_interval | 40 | Transfer | hours > 1500 | Input → BV-2346 | ✓ |  |
|  |  |  |  | Output → BV-2347 |  |  |
| maintenance_interval | — | Input | AHU fan maintenance interval exit hysteresis (Default Value - 5) | Output → AV-2644 | | |
| maintenance_interval | — | Input | AHU fan maintenance interval post-exit suppression (Default Value - 604800) | Output → AV-2645 | | |
| maintenance_interval | — | Input | AHU fan maintenance interval entry delay (Default Value - 0) | Output → AV-2646 | | |
| maintenance_interval | 50 | And | AHU fan maintenance interval condition armed | Input 1 → BV-2347 |  |  |
|  |  |  |  | Input 2 → BV-2348 | ✓ |  |
|  |  |  |  | Output → BV-2349 |  |  |
| maintenance_interval | 60 | DOM | AHU fan maintenance interval entry delay | Delay (sec) → AV-2646 |  |  |
|  |  |  |  | Input → BV-2349 |  |  |
|  |  |  |  | Output → BV-2350 |  |  |
| maintenance_interval | 70 | DOB | AHU fan maintenance interval exit hysteresis | Delay (sec) → AV-2644 |  |  |
|  |  |  |  | Input → BV-2350 |  |  |
|  |  |  |  | Output → BV-2351 |  |  |
| maintenance_interval | 80 | DOB | AHU fan maintenance interval post-exit timer | Delay (sec) → AV-2645 |  |  |
|  |  |  |  | Input → BV-2351 |  |  |
|  |  |  |  | Output → BV-2352 |  |  |
| maintenance_interval | 90 | And | AHU fan maintenance interval suppressed after exit | Input 1 → BV-2352 |  |  |
|  |  |  |  | Input 2 → BV-2351 | ✓ |  |
|  |  |  |  | Output → BV-2348 |  |  |
| maintenance_interval | — | Output | AHU fan maintenance interval (Level 4, logged, unsuppressed) | In → BV-2353 | | |
| maintenance_interval | 100 | Transfer | AHU fan maintenance interval logged | Input → BV-2351 |  |  |
|  |  |  |  | Output → BV-2353 |  |  |
| maintenance_interval | 110 | And | AHU fan maintenance interval announced | Input 1 → BV-2351 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2354 |  |  |
| maintenance_interval | — | Input | AHU fan maintenance interval latching (1/0) (Default Value - 0) | Output → BV-2355 | | |
| maintenance_interval | 120 | And | AHU fan maintenance interval acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2354 | ✓ |  |
|  |  |  |  | Output → BV-2356 |  |  |
| maintenance_interval | 130 | Latch | AHU fan maintenance interval latch | SET → BV-2354 |  |  |
|  |  |  |  | RESET → BV-2356 |  |  |
|  |  |  |  | Output → BV-2357 |  |  |
| maintenance_interval | — | Output | AHU fan maintenance interval (Level 4) | In → BV-2358 | | |
| maintenance_interval | 140 | Switch | AHU fan maintenance interval output (latching switch) | Control → BV-2355 |  |  |
|  |  |  |  | ON → BV-2357 |  |  |
|  |  |  |  | OFF → BV-2354 |  |  |
|  |  |  |  | Output → BV-2358 |  |  |
| maintenance_interval | 150 | And | acknowledged while alarm active | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2358 |  |  |
|  |  |  |  | Output → BV-2359 |  |  |
| maintenance_interval | 160 | Switch | 5.16.13.1 reset interval count when alarm acknowledged | Control → BV-2359 |  |  |
|  |  |  |  | ON → AV-2641 |  |  |
|  |  |  |  | OFF → AV-2642 |  |  |
|  |  |  |  | Output → AV-2642 |  |  |
| fan_alarms | 170 | And | cmd on, status off | Input 1 → BV-406 |  |  |
|  |  |  |  | Input 2 → BV-410 | ✓ |  |
|  |  |  |  | Output → BV-2360 |  |  |
| fan_alarms | — | Input | AHU fan commanded on, status off exit hysteresis (Default Value - 5) | Output → AV-2647 | | |
| fan_alarms | — | Input | AHU fan commanded on, status off post-exit suppression (Default Value - 300) | Output → AV-2648 | | |
| fan_alarms | — | Input | AHU fan commanded on, status off entry delay (Default Value - 15) | Output → AV-2649 | | |
| fan_alarms | 180 | And | AHU fan commanded on, status off condition armed | Input 1 → BV-2360 |  |  |
|  |  |  |  | Input 2 → BV-2361 | ✓ |  |
|  |  |  |  | Output → BV-2362 |  |  |
| fan_alarms | 190 | DOM | AHU fan commanded on, status off entry delay | Delay (sec) → AV-2649 |  |  |
|  |  |  |  | Input → BV-2362 |  |  |
|  |  |  |  | Output → BV-2363 |  |  |
| fan_alarms | 200 | DOB | AHU fan commanded on, status off exit hysteresis | Delay (sec) → AV-2647 |  |  |
|  |  |  |  | Input → BV-2363 |  |  |
|  |  |  |  | Output → BV-2364 |  |  |
| fan_alarms | 210 | DOB | AHU fan commanded on, status off post-exit timer | Delay (sec) → AV-2648 |  |  |
|  |  |  |  | Input → BV-2364 |  |  |
|  |  |  |  | Output → BV-2365 |  |  |
| fan_alarms | 220 | And | AHU fan commanded on, status off suppressed after exit | Input 1 → BV-2365 |  |  |
|  |  |  |  | Input 2 → BV-2364 | ✓ |  |
|  |  |  |  | Output → BV-2361 |  |  |
| fan_alarms | — | Output | AHU fan commanded on, status off (Level 2, logged, unsuppressed) | In → BV-2366 | | |
| fan_alarms | 230 | Transfer | AHU fan commanded on, status off logged | Input → BV-2364 |  |  |
|  |  |  |  | Output → BV-2366 |  |  |
| fan_alarms | 240 | And | AHU fan commanded on, status off announced | Input 1 → BV-2364 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2367 |  |  |
| fan_alarms | — | Input | AHU fan commanded on, status off latching (1/0) (Default Value - 1) | Output → BV-2368 | | |
| fan_alarms | 250 | And | AHU fan commanded on, status off acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2367 | ✓ |  |
|  |  |  |  | Output → BV-2369 |  |  |
| fan_alarms | 260 | Latch | AHU fan commanded on, status off latch | SET → BV-2367 |  |  |
|  |  |  |  | RESET → BV-2369 |  |  |
|  |  |  |  | Output → BV-2370 |  |  |
| fan_alarms | — | Output | AHU fan commanded on, status off (Level 2) | In → BV-2371 | | |
| fan_alarms | 270 | Switch | AHU fan commanded on, status off output (latching switch) | Control → BV-2368 |  |  |
|  |  |  |  | ON → BV-2370 |  |  |
|  |  |  |  | OFF → BV-2367 |  |  |
|  |  |  |  | Output → BV-2371 |  |  |
| fan_alarms | 280 | And | cmd off, status on | Input 1 → BV-406 | ✓ |  |
|  |  |  |  | Input 2 → BV-410 |  |  |
|  |  |  |  | Output → BV-2372 |  |  |
| fan_alarms | — | Input | AHU fan commanded off, status on exit hysteresis (Default Value - 5) | Output → AV-2650 | | |
| fan_alarms | — | Input | AHU fan commanded off, status on post-exit suppression (Default Value - 604800) | Output → AV-2651 | | |
| fan_alarms | — | Input | AHU fan commanded off, status on entry delay (Default Value - 15) | Output → AV-2652 | | |
| fan_alarms | 290 | And | AHU fan commanded off, status on condition armed | Input 1 → BV-2372 |  |  |
|  |  |  |  | Input 2 → BV-2373 | ✓ |  |
|  |  |  |  | Output → BV-2374 |  |  |
| fan_alarms | 300 | DOM | AHU fan commanded off, status on entry delay | Delay (sec) → AV-2652 |  |  |
|  |  |  |  | Input → BV-2374 |  |  |
|  |  |  |  | Output → BV-2375 |  |  |
| fan_alarms | 310 | DOB | AHU fan commanded off, status on exit hysteresis | Delay (sec) → AV-2650 |  |  |
|  |  |  |  | Input → BV-2375 |  |  |
|  |  |  |  | Output → BV-2376 |  |  |
| fan_alarms | 320 | DOB | AHU fan commanded off, status on post-exit timer | Delay (sec) → AV-2651 |  |  |
|  |  |  |  | Input → BV-2376 |  |  |
|  |  |  |  | Output → BV-2377 |  |  |
| fan_alarms | 330 | And | AHU fan commanded off, status on suppressed after exit | Input 1 → BV-2377 |  |  |
|  |  |  |  | Input 2 → BV-2376 | ✓ |  |
|  |  |  |  | Output → BV-2373 |  |  |
| fan_alarms | — | Output | AHU fan commanded off, status on (Level 4, logged, unsuppressed) | In → BV-2378 | | |
| fan_alarms | 340 | Transfer | AHU fan commanded off, status on logged | Input → BV-2376 |  |  |
|  |  |  |  | Output → BV-2378 |  |  |
| fan_alarms | 350 | And | AHU fan commanded off, status on announced | Input 1 → BV-2376 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2379 |  |  |
| fan_alarms | — | Input | AHU fan commanded off, status on latching (1/0) (Default Value - 0) | Output → BV-2380 | | |
| fan_alarms | 360 | And | AHU fan commanded off, status on acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2379 | ✓ |  |
|  |  |  |  | Output → BV-2381 |  |  |
| fan_alarms | 370 | Latch | AHU fan commanded off, status on latch | SET → BV-2379 |  |  |
|  |  |  |  | RESET → BV-2381 |  |  |
|  |  |  |  | Output → BV-2382 |  |  |
| fan_alarms | — | Output | AHU fan commanded off, status on (Level 4) | In → BV-2383 | | |
| fan_alarms | 380 | Switch | AHU fan commanded off, status on output (latching switch) | Control → BV-2380 |  |  |
|  |  |  |  | ON → BV-2382 |  |  |
|  |  |  |  | OFF → BV-2379 |  |  |
|  |  |  |  | Output → BV-2383 |  |  |
| fan_alarms | 390 | And | RF cmd on, status off | Input 1 → BV-2237 |  |  |
|  |  |  |  | Input 2 → BV-2217 | ✓ |  |
|  |  |  |  | Output → BV-2384 |  |  |
| fan_alarms | — | Input | Return fan commanded on, status off exit hysteresis (Default Value - 5) | Output → AV-2653 | | |
| fan_alarms | — | Input | Return fan commanded on, status off post-exit suppression (Default Value - 300) | Output → AV-2654 | | |
| fan_alarms | — | Input | Return fan commanded on, status off entry delay (Default Value - 15) | Output → AV-2655 | | |
| fan_alarms | 400 | And | Return fan commanded on, status off condition armed | Input 1 → BV-2384 |  |  |
|  |  |  |  | Input 2 → BV-2385 | ✓ |  |
|  |  |  |  | Output → BV-2386 |  |  |
| fan_alarms | 410 | DOM | Return fan commanded on, status off entry delay | Delay (sec) → AV-2655 |  |  |
|  |  |  |  | Input → BV-2386 |  |  |
|  |  |  |  | Output → BV-2387 |  |  |
| fan_alarms | 420 | DOB | Return fan commanded on, status off exit hysteresis | Delay (sec) → AV-2653 |  |  |
|  |  |  |  | Input → BV-2387 |  |  |
|  |  |  |  | Output → BV-2388 |  |  |
| fan_alarms | 430 | DOB | Return fan commanded on, status off post-exit timer | Delay (sec) → AV-2654 |  |  |
|  |  |  |  | Input → BV-2388 |  |  |
|  |  |  |  | Output → BV-2389 |  |  |
| fan_alarms | 440 | And | Return fan commanded on, status off suppressed after exit | Input 1 → BV-2389 |  |  |
|  |  |  |  | Input 2 → BV-2388 | ✓ |  |
|  |  |  |  | Output → BV-2385 |  |  |
| fan_alarms | — | Output | Return fan commanded on, status off (Level 2, logged, unsuppressed) | In → BV-2390 | | |
| fan_alarms | 450 | Transfer | Return fan commanded on, status off logged | Input → BV-2388 |  |  |
|  |  |  |  | Output → BV-2390 |  |  |
| fan_alarms | 460 | And | Return fan commanded on, status off announced | Input 1 → BV-2388 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2391 |  |  |
| fan_alarms | — | Input | Return fan commanded on, status off latching (1/0) (Default Value - 1) | Output → BV-2392 | | |
| fan_alarms | 470 | And | Return fan commanded on, status off acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2391 | ✓ |  |
|  |  |  |  | Output → BV-2393 |  |  |
| fan_alarms | 480 | Latch | Return fan commanded on, status off latch | SET → BV-2391 |  |  |
|  |  |  |  | RESET → BV-2393 |  |  |
|  |  |  |  | Output → BV-2394 |  |  |
| fan_alarms | — | Output | Return fan commanded on, status off (Level 2) | In → BV-2395 | | |
| fan_alarms | 490 | Switch | Return fan commanded on, status off output (latching switch) | Control → BV-2392 |  |  |
|  |  |  |  | ON → BV-2394 |  |  |
|  |  |  |  | OFF → BV-2391 |  |  |
|  |  |  |  | Output → BV-2395 |  |  |
| fan_alarms | 500 | And | RLF1 cmd on, status off | Input 1 → BV-2277 |  |  |
|  |  |  |  | Input 2 → BV-2218 | ✓ |  |
|  |  |  |  | Output → BV-2396 |  |  |
| fan_alarms | — | Input | Relief fan 1 commanded on, status off exit hysteresis (Default Value - 5) | Output → AV-2656 | | |
| fan_alarms | — | Input | Relief fan 1 commanded on, status off post-exit suppression (Default Value - 300) | Output → AV-2657 | | |
| fan_alarms | — | Input | Relief fan 1 commanded on, status off entry delay (Default Value - 15) | Output → AV-2658 | | |
| fan_alarms | 510 | And | Relief fan 1 commanded on, status off condition armed | Input 1 → BV-2396 |  |  |
|  |  |  |  | Input 2 → BV-2397 | ✓ |  |
|  |  |  |  | Output → BV-2398 |  |  |
| fan_alarms | 520 | DOM | Relief fan 1 commanded on, status off entry delay | Delay (sec) → AV-2658 |  |  |
|  |  |  |  | Input → BV-2398 |  |  |
|  |  |  |  | Output → BV-2399 |  |  |
| fan_alarms | 530 | DOB | Relief fan 1 commanded on, status off exit hysteresis | Delay (sec) → AV-2656 |  |  |
|  |  |  |  | Input → BV-2399 |  |  |
|  |  |  |  | Output → BV-2400 |  |  |
| fan_alarms | 540 | DOB | Relief fan 1 commanded on, status off post-exit timer | Delay (sec) → AV-2657 |  |  |
|  |  |  |  | Input → BV-2400 |  |  |
|  |  |  |  | Output → BV-2401 |  |  |
| fan_alarms | 550 | And | Relief fan 1 commanded on, status off suppressed after exit | Input 1 → BV-2401 |  |  |
|  |  |  |  | Input 2 → BV-2400 | ✓ |  |
|  |  |  |  | Output → BV-2397 |  |  |
| fan_alarms | — | Output | Relief fan 1 commanded on, status off (Level 2, logged, unsuppressed) | In → BV-2402 | | |
| fan_alarms | 560 | Transfer | Relief fan 1 commanded on, status off logged | Input → BV-2400 |  |  |
|  |  |  |  | Output → BV-2402 |  |  |
| fan_alarms | 570 | And | Relief fan 1 commanded on, status off announced | Input 1 → BV-2400 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2403 |  |  |
| fan_alarms | — | Input | Relief fan 1 commanded on, status off latching (1/0) (Default Value - 1) | Output → BV-2404 | | |
| fan_alarms | 580 | And | Relief fan 1 commanded on, status off acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2403 | ✓ |  |
|  |  |  |  | Output → BV-2405 |  |  |
| fan_alarms | 590 | Latch | Relief fan 1 commanded on, status off latch | SET → BV-2403 |  |  |
|  |  |  |  | RESET → BV-2405 |  |  |
|  |  |  |  | Output → BV-2406 |  |  |
| fan_alarms | — | Output | Relief fan 1 commanded on, status off (Level 2) | In → BV-2407 | | |
| fan_alarms | 600 | Switch | Relief fan 1 commanded on, status off output (latching switch) | Control → BV-2404 |  |  |
|  |  |  |  | ON → BV-2406 |  |  |
|  |  |  |  | OFF → BV-2403 |  |  |
|  |  |  |  | Output → BV-2407 |  |  |
| fan_alarms | — | Output | Relief fan 1 Level 2 fan alarm (to relief staging) | In → BV-2220 | | |
| fan_alarms | 610 | Transfer | export relief fan 1 alarm | Input → BV-2407 |  |  |
|  |  |  |  | Output → BV-2220 |  |  |
| fan_alarms | 620 | And | RLF2 cmd on, status off | Input 1 → BV-2286 |  |  |
|  |  |  |  | Input 2 → BV-2219 | ✓ |  |
|  |  |  |  | Output → BV-2408 |  |  |
| fan_alarms | — | Input | Relief fan 2 commanded on, status off exit hysteresis (Default Value - 5) | Output → AV-2659 | | |
| fan_alarms | — | Input | Relief fan 2 commanded on, status off post-exit suppression (Default Value - 300) | Output → AV-2660 | | |
| fan_alarms | — | Input | Relief fan 2 commanded on, status off entry delay (Default Value - 15) | Output → AV-2661 | | |
| fan_alarms | 630 | And | Relief fan 2 commanded on, status off condition armed | Input 1 → BV-2408 |  |  |
|  |  |  |  | Input 2 → BV-2409 | ✓ |  |
|  |  |  |  | Output → BV-2410 |  |  |
| fan_alarms | 640 | DOM | Relief fan 2 commanded on, status off entry delay | Delay (sec) → AV-2661 |  |  |
|  |  |  |  | Input → BV-2410 |  |  |
|  |  |  |  | Output → BV-2411 |  |  |
| fan_alarms | 650 | DOB | Relief fan 2 commanded on, status off exit hysteresis | Delay (sec) → AV-2659 |  |  |
|  |  |  |  | Input → BV-2411 |  |  |
|  |  |  |  | Output → BV-2412 |  |  |
| fan_alarms | 660 | DOB | Relief fan 2 commanded on, status off post-exit timer | Delay (sec) → AV-2660 |  |  |
|  |  |  |  | Input → BV-2412 |  |  |
|  |  |  |  | Output → BV-2413 |  |  |
| fan_alarms | 670 | And | Relief fan 2 commanded on, status off suppressed after exit | Input 1 → BV-2413 |  |  |
|  |  |  |  | Input 2 → BV-2412 | ✓ |  |
|  |  |  |  | Output → BV-2409 |  |  |
| fan_alarms | — | Output | Relief fan 2 commanded on, status off (Level 2, logged, unsuppressed) | In → BV-2414 | | |
| fan_alarms | 680 | Transfer | Relief fan 2 commanded on, status off logged | Input → BV-2412 |  |  |
|  |  |  |  | Output → BV-2414 |  |  |
| fan_alarms | 690 | And | Relief fan 2 commanded on, status off announced | Input 1 → BV-2412 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2415 |  |  |
| fan_alarms | — | Input | Relief fan 2 commanded on, status off latching (1/0) (Default Value - 1) | Output → BV-2416 | | |
| fan_alarms | 700 | And | Relief fan 2 commanded on, status off acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2415 | ✓ |  |
|  |  |  |  | Output → BV-2417 |  |  |
| fan_alarms | 710 | Latch | Relief fan 2 commanded on, status off latch | SET → BV-2415 |  |  |
|  |  |  |  | RESET → BV-2417 |  |  |
|  |  |  |  | Output → BV-2418 |  |  |
| fan_alarms | — | Output | Relief fan 2 commanded on, status off (Level 2) | In → BV-2419 | | |
| fan_alarms | 720 | Switch | Relief fan 2 commanded on, status off output (latching switch) | Control → BV-2416 |  |  |
|  |  |  |  | ON → BV-2418 |  |  |
|  |  |  |  | OFF → BV-2415 |  |  |
|  |  |  |  | Output → BV-2419 |  |  |
| fan_alarms | — | Output | Relief fan 2 Level 2 fan alarm (to relief staging) | In → BV-2221 | | |
| fan_alarms | 730 | Transfer | export relief fan 2 alarm | Input → BV-2419 |  |  |
|  |  |  |  | Output → BV-2221 |  |  |
| filter | 740 | Division | speed fraction | Input → AV-404 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-2662 |  |  |
| filter | 750 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2632 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-2663 |  |  |
| filter | 760 | Division | airflow fraction | Input → AV-401 |  |  |
|  |  |  |  | Divisor → AV-2663 |  |  |
|  |  |  |  | Output → AV-2664 |  |  |
| filter | 770 | Switch | airflow fraction x | Control → BV-2345 |  |  |
|  |  |  |  | ON → AV-2662 |  |  |
|  |  |  |  | OFF → AV-2664 |  |  |
|  |  |  |  | Output → AV-2665 |  |  |
| filter | 780 | HLL | x clamped to 0.2..1.2 | High Limit → 1.2 |  |  |
|  |  |  |  | Input → AV-2665 |  |  |
|  |  |  |  | Low Limit → 0.2 |  |  |
|  |  |  |  | Output → AV-2666 |  |  |
| filter | 790 | Subtraction | x - 0.2 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.2 |  |  |
|  |  |  |  | Output → AV-2667 |  |  |
| filter | 800 | HLL | hinge 0.2 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2667 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2668 |  |  |
| filter | 810 | Subtraction | x - 0.25 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.25 |  |  |
|  |  |  |  | Output → AV-2669 |  |  |
| filter | 820 | HLL | hinge 0.25 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2669 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2670 |  |  |
| filter | 830 | Subtraction | x - 0.3 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.3 |  |  |
|  |  |  |  | Output → AV-2671 |  |  |
| filter | 840 | HLL | hinge 0.3 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2671 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2672 |  |  |
| filter | 850 | Subtraction | x - 0.35 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.35 |  |  |
|  |  |  |  | Output → AV-2673 |  |  |
| filter | 860 | HLL | hinge 0.35 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2673 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2674 |  |  |
| filter | 870 | Subtraction | x - 0.4 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.4 |  |  |
|  |  |  |  | Output → AV-2675 |  |  |
| filter | 880 | HLL | hinge 0.4 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2675 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2676 |  |  |
| filter | 890 | Subtraction | x - 0.45 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.45 |  |  |
|  |  |  |  | Output → AV-2677 |  |  |
| filter | 900 | HLL | hinge 0.45 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2677 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2678 |  |  |
| filter | 910 | Subtraction | x - 0.5 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.5 |  |  |
|  |  |  |  | Output → AV-2679 |  |  |
| filter | 920 | HLL | hinge 0.5 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2679 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2680 |  |  |
| filter | 930 | Subtraction | x - 0.55 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.55 |  |  |
|  |  |  |  | Output → AV-2681 |  |  |
| filter | 940 | HLL | hinge 0.55 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2681 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2682 |  |  |
| filter | 950 | Subtraction | x - 0.6 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.6 |  |  |
|  |  |  |  | Output → AV-2683 |  |  |
| filter | 960 | HLL | hinge 0.6 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2683 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2684 |  |  |
| filter | 970 | Subtraction | x - 0.65 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.65 |  |  |
|  |  |  |  | Output → AV-2685 |  |  |
| filter | 980 | HLL | hinge 0.65 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2685 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2686 |  |  |
| filter | 990 | Subtraction | x - 0.7 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.7 |  |  |
|  |  |  |  | Output → AV-2687 |  |  |
| filter | 1000 | HLL | hinge 0.7 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2687 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2688 |  |  |
| filter | 1010 | Subtraction | x - 0.75 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.75 |  |  |
|  |  |  |  | Output → AV-2689 |  |  |
| filter | 1020 | HLL | hinge 0.75 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2689 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2690 |  |  |
| filter | 1030 | Subtraction | x - 0.8 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.8 |  |  |
|  |  |  |  | Output → AV-2691 |  |  |
| filter | 1040 | HLL | hinge 0.8 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2691 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2692 |  |  |
| filter | 1050 | Subtraction | x - 0.85 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.85 |  |  |
|  |  |  |  | Output → AV-2693 |  |  |
| filter | 1060 | HLL | hinge 0.85 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2693 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2694 |  |  |
| filter | 1070 | Subtraction | x - 0.9 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.9 |  |  |
|  |  |  |  | Output → AV-2695 |  |  |
| filter | 1080 | HLL | hinge 0.9 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2695 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2696 |  |  |
| filter | 1090 | Subtraction | x - 0.95 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 0.95 |  |  |
|  |  |  |  | Output → AV-2697 |  |  |
| filter | 1100 | HLL | hinge 0.95 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2697 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2698 |  |  |
| filter | 1110 | Subtraction | x - 1.0 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 1.0 |  |  |
|  |  |  |  | Output → AV-2699 |  |  |
| filter | 1120 | HLL | hinge 1.0 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2699 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2700 |  |  |
| filter | 1130 | Subtraction | x - 1.05 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 1.05 |  |  |
|  |  |  |  | Output → AV-2701 |  |  |
| filter | 1140 | HLL | hinge 1.05 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2701 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2702 |  |  |
| filter | 1150 | Subtraction | x - 1.1 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 1.1 |  |  |
|  |  |  |  | Output → AV-2703 |  |  |
| filter | 1160 | HLL | hinge 1.1 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2703 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2704 |  |  |
| filter | 1170 | Subtraction | x - 1.15 | Input 1 → AV-2666 |  |  |
|  |  |  |  | Input 2 → 1.15 |  |  |
|  |  |  |  | Output → AV-2705 |  |  |
| filter | 1180 | HLL | hinge 1.15 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2705 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2706 |  |  |
| filter | 1190 | Multiplication | slope increment | Input → AV-2668 |  |  |
|  |  |  |  | Multiplier → 0.770523644 |  |  |
|  |  |  |  | Output → AV-2707 |  |  |
| filter | 1200 | Multiplication | slope increment | Input → AV-2670 |  |  |
|  |  |  |  | Multiplier → 0.064535572 |  |  |
|  |  |  |  | Output → AV-2708 |  |  |
| filter | 1210 | Multiplication | slope increment | Input → AV-2672 |  |  |
|  |  |  |  | Multiplier → 0.057790674 |  |  |
|  |  |  |  | Output → AV-2709 |  |  |
| filter | 1220 | Multiplication | slope increment | Input → AV-2674 |  |  |
|  |  |  |  | Multiplier → 0.052653862 |  |  |
|  |  |  |  | Output → AV-2710 |  |  |
| filter | 1230 | Multiplication | slope increment | Input → AV-2676 |  |  |
|  |  |  |  | Multiplier → 0.048581087 |  |  |
|  |  |  |  | Output → AV-2711 |  |  |
| filter | 1240 | Multiplication | slope increment | Input → AV-2678 |  |  |
|  |  |  |  | Multiplier → 0.04525441 |  |  |
|  |  |  |  | Output → AV-2712 |  |  |
| filter | 1250 | Multiplication | slope increment | Input → AV-2680 |  |  |
|  |  |  |  | Multiplier → 0.042474122 |  |  |
|  |  |  |  | Output → AV-2713 |  |  |
| filter | 1260 | Multiplication | slope increment | Input → AV-2682 |  |  |
|  |  |  |  | Multiplier → 0.040107741 |  |  |
|  |  |  |  | Output → AV-2714 |  |  |
| filter | 1270 | Multiplication | slope increment | Input → AV-2684 |  |  |
|  |  |  |  | Multiplier → 0.038063526 |  |  |
|  |  |  |  | Output → AV-2715 |  |  |
| filter | 1280 | Multiplication | slope increment | Input → AV-2686 |  |  |
|  |  |  |  | Multiplier → 0.036275711 |  |  |
|  |  |  |  | Output → AV-2716 |  |  |
| filter | 1290 | Multiplication | slope increment | Input → AV-2688 |  |  |
|  |  |  |  | Multiplier → 0.034695785 |  |  |
|  |  |  |  | Output → AV-2717 |  |  |
| filter | 1300 | Multiplication | slope increment | Input → AV-2690 |  |  |
|  |  |  |  | Multiplier → 0.033287094 |  |  |
|  |  |  |  | Output → AV-2718 |  |  |
| filter | 1310 | Multiplication | slope increment | Input → AV-2692 |  |  |
|  |  |  |  | Multiplier → 0.032021369 |  |  |
|  |  |  |  | Output → AV-2719 |  |  |
| filter | 1320 | Multiplication | slope increment | Input → AV-2694 |  |  |
|  |  |  |  | Multiplier → 0.030876425 |  |  |
|  |  |  |  | Output → AV-2720 |  |  |
| filter | 1330 | Multiplication | slope increment | Input → AV-2696 |  |  |
|  |  |  |  | Multiplier → 0.029834575 |  |  |
|  |  |  |  | Output → AV-2721 |  |  |
| filter | 1340 | Multiplication | slope increment | Input → AV-2698 |  |  |
|  |  |  |  | Multiplier → 0.028881529 |  |  |
|  |  |  |  | Output → AV-2722 |  |  |
| filter | 1350 | Multiplication | slope increment | Input → AV-2700 |  |  |
|  |  |  |  | Multiplier → 0.028005604 |  |  |
|  |  |  |  | Output → AV-2723 |  |  |
| filter | 1360 | Multiplication | slope increment | Input → AV-2702 |  |  |
|  |  |  |  | Multiplier → 0.027197143 |  |  |
|  |  |  |  | Output → AV-2724 |  |  |
| filter | 1370 | Multiplication | slope increment | Input → AV-2704 |  |  |
|  |  |  |  | Multiplier → 0.026448086 |  |  |
|  |  |  |  | Output → AV-2725 |  |  |
| filter | 1380 | Multiplication | slope increment | Input → AV-2706 |  |  |
|  |  |  |  | Multiplier → 0.025751649 |  |  |
|  |  |  |  | Output → AV-2726 |  |  |
| filter | 1390 | Addition | x^1.4 (piecewise-linear) part | Input 1 → 0.105061112 |  |  |
|  |  |  |  | Input 2 → AV-2707 |  |  |
|  |  |  |  | Input 3 → AV-2708 |  |  |
|  |  |  |  | Input 4 → AV-2709 |  |  |
|  |  |  |  | Input 5 → AV-2710 |  |  |
|  |  |  |  | Input 6 → AV-2711 |  |  |
|  |  |  |  | Input 7 → AV-2712 |  |  |
|  |  |  |  | Input 8 → AV-2713 |  |  |
|  |  |  |  | Input 9 → AV-2714 |  |  |
|  |  |  |  | Input 10 → AV-2715 |  |  |
|  |  |  |  | Input 11 → AV-2716 |  |  |
|  |  |  |  | Output → AV-2727 |  |  |
| filter | 1400 | Addition | x^1.4 (piecewise-linear) part | Input 1 → AV-2717 |  |  |
|  |  |  |  | Input 2 → AV-2718 |  |  |
|  |  |  |  | Input 3 → AV-2719 |  |  |
|  |  |  |  | Input 4 → AV-2720 |  |  |
|  |  |  |  | Input 5 → AV-2721 |  |  |
|  |  |  |  | Input 6 → AV-2722 |  |  |
|  |  |  |  | Input 7 → AV-2723 |  |  |
|  |  |  |  | Input 8 → AV-2724 |  |  |
|  |  |  |  | Input 9 → AV-2725 |  |  |
|  |  |  |  | Input 10 → AV-2726 |  |  |
|  |  |  |  | Output → AV-2728 |  |  |
| filter | 1410 | Addition | x^1.4 (piecewise-linear) | Input 1 → AV-2727 |  |  |
|  |  |  |  | Input 2 → AV-2728 |  |  |
|  |  |  |  | Output → AV-2729 |  |  |
| filter | — | Output | Filter DP alarm limit (larger of DP100*x^1.4 and 12.5 Pa) | In → AV-2730 | | |
| filter | 1420 | Multiplication | DPx = DP100 * x^1.4 | Input → AV-2630 |  |  |
|  |  |  |  | Multiplier → AV-2729 |  |  |
|  |  |  |  | Output → AV-2731 |  |  |
| filter | 1430 | HLL | larger of alarm limit and 12.5 Pa | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2731 |  |  |
|  |  |  |  | Low Limit → AV-2631 |  |  |
|  |  |  |  | Output → AV-2730 |  |  |
| filter | 1440 | Within | filter DP > limit (<=) | High Limit → AV-2730 |  |  |
|  |  |  |  | Input → AV-2627 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2420 |  |  |
| filter | 1450 | Transfer | filter DP > limit | Input → BV-2420 | ✓ |  |
|  |  |  |  | Output → BV-2421 |  |  |
| filter | 1460 | Within | airflow > 20 % (<=) | High Limit → AV-2633 |  |  |
|  |  |  |  | Input → AV-2665 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2422 |  |  |
| filter | 1470 | Transfer | airflow > 20 % | Input → BV-2422 | ✓ |  |
|  |  |  |  | Output → BV-2423 |  |  |
| filter | 1480 | And | filter condition | Input 1 → BV-2421 |  |  |
|  |  |  |  | Input 2 → BV-2423 |  |  |
|  |  |  |  | Input 3 → BV-407 |  |  |
|  |  |  |  | Output → BV-2424 |  |  |
| filter | — | Input | Filter pressure drop high exit hysteresis (Default Value - 5) | Output → AV-2732 | | |
| filter | — | Input | Filter pressure drop high post-exit suppression (Default Value - 604800) | Output → AV-2733 | | |
| filter | — | Input | Filter pressure drop high entry delay (Default Value - 600) | Output → AV-2734 | | |
| filter | 1490 | And | Filter pressure drop high condition armed | Input 1 → BV-2424 |  |  |
|  |  |  |  | Input 2 → BV-2425 | ✓ |  |
|  |  |  |  | Output → BV-2426 |  |  |
| filter | 1500 | DOM | Filter pressure drop high entry delay | Delay (sec) → AV-2734 |  |  |
|  |  |  |  | Input → BV-2426 |  |  |
|  |  |  |  | Output → BV-2427 |  |  |
| filter | 1510 | DOB | Filter pressure drop high exit hysteresis | Delay (sec) → AV-2732 |  |  |
|  |  |  |  | Input → BV-2427 |  |  |
|  |  |  |  | Output → BV-2428 |  |  |
| filter | 1520 | DOB | Filter pressure drop high post-exit timer | Delay (sec) → AV-2733 |  |  |
|  |  |  |  | Input → BV-2428 |  |  |
|  |  |  |  | Output → BV-2429 |  |  |
| filter | 1530 | And | Filter pressure drop high suppressed after exit | Input 1 → BV-2429 |  |  |
|  |  |  |  | Input 2 → BV-2428 | ✓ |  |
|  |  |  |  | Output → BV-2425 |  |  |
| filter | — | Output | Filter pressure drop high (Level 4, logged, unsuppressed) | In → BV-2430 | | |
| filter | 1540 | Transfer | Filter pressure drop high logged | Input → BV-2428 |  |  |
|  |  |  |  | Output → BV-2430 |  |  |
| filter | 1550 | And | Filter pressure drop high announced | Input 1 → BV-2428 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2431 |  |  |
| filter | — | Input | Filter pressure drop high latching (1/0) (Default Value - 0) | Output → BV-2432 | | |
| filter | 1560 | And | Filter pressure drop high acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2431 | ✓ |  |
|  |  |  |  | Output → BV-2433 |  |  |
| filter | 1570 | Latch | Filter pressure drop high latch | SET → BV-2431 |  |  |
|  |  |  |  | RESET → BV-2433 |  |  |
|  |  |  |  | Output → BV-2434 |  |  |
| filter | — | Output | Filter pressure drop high (Level 4) | In → BV-2435 | | |
| filter | 1580 | Switch | Filter pressure drop high output (latching switch) | Control → BV-2432 |  |  |
|  |  |  |  | ON → BV-2434 |  |  |
|  |  |  |  | OFF → BV-2431 |  |  |
|  |  |  |  | Output → BV-2435 |  |  |
| building_pressure | 1590 | Within | building pressure sensor required (5.16.7 options) == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2436 |  |  |
| building_pressure | 1600 | Within | building pressure sensor required (5.16.7 options) == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2437 |  |  |
| building_pressure | 1610 | Within | building pressure sensor required (5.16.7 options) == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2438 |  |  |
| building_pressure | 1620 | Or | building pressure sensor required (5.16.7 options) | Input 1 → BV-2436 |  |  |
|  |  |  |  | Input 2 → BV-2437 |  |  |
|  |  |  |  | Input 3 → BV-2438 |  |  |
|  |  |  |  | Output → BV-2439 |  |  |
| building_pressure | 1630 | Within | Pb > 25 Pa (<=) | High Limit → AV-2635 |  |  |
|  |  |  |  | Input → AV-2502 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2440 |  |  |
| building_pressure | 1640 | Transfer | Pb > 25 Pa | Input → BV-2440 | ✓ |  |
|  |  |  |  | Output → BV-2441 |  |  |
| building_pressure | 1650 | And | high | Input 1 → BV-2441 |  |  |
|  |  |  |  | Input 2 → BV-2439 |  |  |
|  |  |  |  | Input 3 → BV-407 |  |  |
|  |  |  |  | Output → BV-2442 |  |  |
| building_pressure | — | Input | High building pressure exit hysteresis (Default Value - 5) | Output → AV-2735 | | |
| building_pressure | — | Input | High building pressure post-exit suppression (Default Value - 86400) | Output → AV-2736 | | |
| building_pressure | — | Input | High building pressure entry delay (Default Value - 300) | Output → AV-2737 | | |
| building_pressure | 1660 | And | High building pressure condition armed | Input 1 → BV-2442 |  |  |
|  |  |  |  | Input 2 → BV-2443 | ✓ |  |
|  |  |  |  | Output → BV-2444 |  |  |
| building_pressure | 1670 | DOM | High building pressure entry delay | Delay (sec) → AV-2737 |  |  |
|  |  |  |  | Input → BV-2444 |  |  |
|  |  |  |  | Output → BV-2445 |  |  |
| building_pressure | 1680 | DOB | High building pressure exit hysteresis | Delay (sec) → AV-2735 |  |  |
|  |  |  |  | Input → BV-2445 |  |  |
|  |  |  |  | Output → BV-2446 |  |  |
| building_pressure | 1690 | DOB | High building pressure post-exit timer | Delay (sec) → AV-2736 |  |  |
|  |  |  |  | Input → BV-2446 |  |  |
|  |  |  |  | Output → BV-2447 |  |  |
| building_pressure | 1700 | And | High building pressure suppressed after exit | Input 1 → BV-2447 |  |  |
|  |  |  |  | Input 2 → BV-2446 | ✓ |  |
|  |  |  |  | Output → BV-2443 |  |  |
| building_pressure | — | Output | High building pressure (Level 3, logged, unsuppressed) | In → BV-2448 | | |
| building_pressure | 1710 | Transfer | High building pressure logged | Input → BV-2446 |  |  |
|  |  |  |  | Output → BV-2448 |  |  |
| building_pressure | 1720 | And | High building pressure announced | Input 1 → BV-2446 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2449 |  |  |
| building_pressure | — | Input | High building pressure latching (1/0) (Default Value - 0) | Output → BV-2450 | | |
| building_pressure | 1730 | And | High building pressure acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2449 | ✓ |  |
|  |  |  |  | Output → BV-2451 |  |  |
| building_pressure | 1740 | Latch | High building pressure latch | SET → BV-2449 |  |  |
|  |  |  |  | RESET → BV-2451 |  |  |
|  |  |  |  | Output → BV-2452 |  |  |
| building_pressure | — | Output | High building pressure (Level 3) | In → BV-2453 | | |
| building_pressure | 1750 | Switch | High building pressure output (latching switch) | Control → BV-2450 |  |  |
|  |  |  |  | ON → BV-2452 |  |  |
|  |  |  |  | OFF → BV-2449 |  |  |
|  |  |  |  | Output → BV-2453 |  |  |
| building_pressure | 1760 | Within | Pb < 0 Pa (<=) | High Limit → AV-2502 |  |  |
|  |  |  |  | Input → AV-2636 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2454 |  |  |
| building_pressure | 1770 | Transfer | Pb < 0 Pa | Input → BV-2454 | ✓ |  |
|  |  |  |  | Output → BV-2455 |  |  |
| building_pressure | 1780 | And | low | Input 1 → BV-2455 |  |  |
|  |  |  |  | Input 2 → BV-2439 |  |  |
|  |  |  |  | Input 3 → BV-407 |  |  |
|  |  |  |  | Output → BV-2456 |  |  |
| building_pressure | — | Input | Low building pressure exit hysteresis (Default Value - 5) | Output → AV-2738 | | |
| building_pressure | — | Input | Low building pressure post-exit suppression (Default Value - 604800) | Output → AV-2739 | | |
| building_pressure | — | Input | Low building pressure entry delay (Default Value - 300) | Output → AV-2740 | | |
| building_pressure | 1790 | And | Low building pressure condition armed | Input 1 → BV-2456 |  |  |
|  |  |  |  | Input 2 → BV-2457 | ✓ |  |
|  |  |  |  | Output → BV-2458 |  |  |
| building_pressure | 1800 | DOM | Low building pressure entry delay | Delay (sec) → AV-2740 |  |  |
|  |  |  |  | Input → BV-2458 |  |  |
|  |  |  |  | Output → BV-2459 |  |  |
| building_pressure | 1810 | DOB | Low building pressure exit hysteresis | Delay (sec) → AV-2738 |  |  |
|  |  |  |  | Input → BV-2459 |  |  |
|  |  |  |  | Output → BV-2460 |  |  |
| building_pressure | 1820 | DOB | Low building pressure post-exit timer | Delay (sec) → AV-2739 |  |  |
|  |  |  |  | Input → BV-2460 |  |  |
|  |  |  |  | Output → BV-2461 |  |  |
| building_pressure | 1830 | And | Low building pressure suppressed after exit | Input 1 → BV-2461 |  |  |
|  |  |  |  | Input 2 → BV-2460 | ✓ |  |
|  |  |  |  | Output → BV-2457 |  |  |
| building_pressure | — | Output | Low building pressure (Level 4, logged, unsuppressed) | In → BV-2462 | | |
| building_pressure | 1840 | Transfer | Low building pressure logged | Input → BV-2460 |  |  |
|  |  |  |  | Output → BV-2462 |  |  |
| building_pressure | 1850 | And | Low building pressure announced | Input 1 → BV-2460 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2463 |  |  |
| building_pressure | — | Input | Low building pressure latching (1/0) (Default Value - 0) | Output → BV-2464 | | |
| building_pressure | 1860 | And | Low building pressure acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2463 | ✓ |  |
|  |  |  |  | Output → BV-2465 |  |  |
| building_pressure | 1870 | Latch | Low building pressure latch | SET → BV-2463 |  |  |
|  |  |  |  | RESET → BV-2465 |  |  |
|  |  |  |  | Output → BV-2466 |  |  |
| building_pressure | — | Output | Low building pressure (Level 4) | In → BV-2467 | | |
| building_pressure | 1880 | Switch | Low building pressure output (latching switch) | Control → BV-2464 |  |  |
|  |  |  |  | ON → BV-2466 |  |  |
|  |  |  |  | OFF → BV-2463 |  |  |
|  |  |  |  | Output → BV-2467 |  |  |
| freeze_alarms | — | Input | Freeze stage 2: minimum ventilation interrupted exit hysteresis (Default Value - 5) | Output → AV-2741 | | |
| freeze_alarms | — | Input | Freeze stage 2: minimum ventilation interrupted post-exit suppression (Default Value - 86400) | Output → AV-2742 | | |
| freeze_alarms | — | Input | Freeze stage 2: minimum ventilation interrupted entry delay (Default Value - 0) | Output → AV-2743 | | |
| freeze_alarms | 1890 | And | Freeze stage 2: minimum ventilation interrupted condition armed | Input 1 → BV-2133 |  |  |
|  |  |  |  | Input 2 → BV-2468 | ✓ |  |
|  |  |  |  | Output → BV-2469 |  |  |
| freeze_alarms | 1900 | DOM | Freeze stage 2: minimum ventilation interrupted entry delay | Delay (sec) → AV-2743 |  |  |
|  |  |  |  | Input → BV-2469 |  |  |
|  |  |  |  | Output → BV-2470 |  |  |
| freeze_alarms | 1910 | DOB | Freeze stage 2: minimum ventilation interrupted exit hysteresis | Delay (sec) → AV-2741 |  |  |
|  |  |  |  | Input → BV-2470 |  |  |
|  |  |  |  | Output → BV-2471 |  |  |
| freeze_alarms | 1920 | DOB | Freeze stage 2: minimum ventilation interrupted post-exit timer | Delay (sec) → AV-2742 |  |  |
|  |  |  |  | Input → BV-2471 |  |  |
|  |  |  |  | Output → BV-2472 |  |  |
| freeze_alarms | 1930 | And | Freeze stage 2: minimum ventilation interrupted suppressed after exit | Input 1 → BV-2472 |  |  |
|  |  |  |  | Input 2 → BV-2471 | ✓ |  |
|  |  |  |  | Output → BV-2468 |  |  |
| freeze_alarms | — | Output | Freeze stage 2: minimum ventilation interrupted (Level 3, logged, unsuppressed) | In → BV-2473 | | |
| freeze_alarms | 1940 | Transfer | Freeze stage 2: minimum ventilation interrupted logged | Input → BV-2471 |  |  |
|  |  |  |  | Output → BV-2473 |  |  |
| freeze_alarms | 1950 | And | Freeze stage 2: minimum ventilation interrupted announced | Input 1 → BV-2471 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2474 |  |  |
| freeze_alarms | — | Input | Freeze stage 2: minimum ventilation interrupted latching (1/0) (Default Value - 0) | Output → BV-2475 | | |
| freeze_alarms | 1960 | And | Freeze stage 2: minimum ventilation interrupted acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2474 | ✓ |  |
|  |  |  |  | Output → BV-2476 |  |  |
| freeze_alarms | 1970 | Latch | Freeze stage 2: minimum ventilation interrupted latch | SET → BV-2474 |  |  |
|  |  |  |  | RESET → BV-2476 |  |  |
|  |  |  |  | Output → BV-2477 |  |  |
| freeze_alarms | — | Output | Freeze stage 2: minimum ventilation interrupted (Level 3) | In → BV-2478 | | |
| freeze_alarms | 1980 | Switch | Freeze stage 2: minimum ventilation interrupted output (latching switch) | Control → BV-2475 |  |  |
|  |  |  |  | ON → BV-2477 |  |  |
|  |  |  |  | OFF → BV-2474 |  |  |
|  |  |  |  | Output → BV-2478 |  |  |
| freeze_alarms | — | Input | Freeze stage 3: unit shut down by freeze protection exit hysteresis (Default Value - 5) | Output → AV-2744 | | |
| freeze_alarms | — | Input | Freeze stage 3: unit shut down by freeze protection post-exit suppression (Default Value - 300) | Output → AV-2745 | | |
| freeze_alarms | — | Input | Freeze stage 3: unit shut down by freeze protection entry delay (Default Value - 0) | Output → AV-2746 | | |
| freeze_alarms | 1990 | And | Freeze stage 3: unit shut down by freeze protection condition armed | Input 1 → BV-2126 |  |  |
|  |  |  |  | Input 2 → BV-2479 | ✓ |  |
|  |  |  |  | Output → BV-2480 |  |  |
| freeze_alarms | 2000 | DOM | Freeze stage 3: unit shut down by freeze protection entry delay | Delay (sec) → AV-2746 |  |  |
|  |  |  |  | Input → BV-2480 |  |  |
|  |  |  |  | Output → BV-2481 |  |  |
| freeze_alarms | 2010 | DOB | Freeze stage 3: unit shut down by freeze protection exit hysteresis | Delay (sec) → AV-2744 |  |  |
|  |  |  |  | Input → BV-2481 |  |  |
|  |  |  |  | Output → BV-2482 |  |  |
| freeze_alarms | 2020 | DOB | Freeze stage 3: unit shut down by freeze protection post-exit timer | Delay (sec) → AV-2745 |  |  |
|  |  |  |  | Input → BV-2482 |  |  |
|  |  |  |  | Output → BV-2483 |  |  |
| freeze_alarms | 2030 | And | Freeze stage 3: unit shut down by freeze protection suppressed after exit | Input 1 → BV-2483 |  |  |
|  |  |  |  | Input 2 → BV-2482 | ✓ |  |
|  |  |  |  | Output → BV-2479 |  |  |
| freeze_alarms | — | Output | Freeze stage 3: unit shut down by freeze protection (Level 2, logged, unsuppressed) | In → BV-2484 | | |
| freeze_alarms | 2040 | Transfer | Freeze stage 3: unit shut down by freeze protection logged | Input → BV-2482 |  |  |
|  |  |  |  | Output → BV-2484 |  |  |
| freeze_alarms | 2050 | And | Freeze stage 3: unit shut down by freeze protection announced | Input 1 → BV-2482 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2485 |  |  |
| freeze_alarms | — | Input | Freeze stage 3: unit shut down by freeze protection latching (1/0) (Default Value - 1) | Output → BV-2486 | | |
| freeze_alarms | 2060 | And | Freeze stage 3: unit shut down by freeze protection acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2485 | ✓ |  |
|  |  |  |  | Output → BV-2487 |  |  |
| freeze_alarms | 2070 | Latch | Freeze stage 3: unit shut down by freeze protection latch | SET → BV-2485 |  |  |
|  |  |  |  | RESET → BV-2487 |  |  |
|  |  |  |  | Output → BV-2488 |  |  |
| freeze_alarms | — | Output | Freeze stage 3: unit shut down by freeze protection (Level 2) | In → BV-2489 | | |
| freeze_alarms | 2080 | Switch | Freeze stage 3: unit shut down by freeze protection output (latching switch) | Control → BV-2486 |  |  |
|  |  |  |  | ON → BV-2488 |  |  |
|  |  |  |  | OFF → BV-2485 |  |  |
|  |  |  |  | Output → BV-2489 |  |  |
| request_hours_alarms | — | Input | CHW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis (Default Value - 5) | Output → AV-2747 | | |
| request_hours_alarms | — | Input | CHW reset requests driven by this AHU (Cum%-Request-Hours) post-exit suppression (Default Value - 604800) | Output → AV-2748 | | |
| request_hours_alarms | — | Input | CHW reset requests driven by this AHU (Cum%-Request-Hours) entry delay (Default Value - 0) | Output → AV-2749 | | |
| request_hours_alarms | 2090 | And | CHW reset requests driven by this AHU (Cum%-Request-Hours) condition armed | Input 1 → BV-2324 |  |  |
|  |  |  |  | Input 2 → BV-2490 | ✓ |  |
|  |  |  |  | Output → BV-2491 |  |  |
| request_hours_alarms | 2100 | DOM | CHW reset requests driven by this AHU (Cum%-Request-Hours) entry delay | Delay (sec) → AV-2749 |  |  |
|  |  |  |  | Input → BV-2491 |  |  |
|  |  |  |  | Output → BV-2492 |  |  |
| request_hours_alarms | 2110 | DOB | CHW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis | Delay (sec) → AV-2747 |  |  |
|  |  |  |  | Input → BV-2492 |  |  |
|  |  |  |  | Output → BV-2493 |  |  |
| request_hours_alarms | 2120 | DOB | CHW reset requests driven by this AHU (Cum%-Request-Hours) post-exit timer | Delay (sec) → AV-2748 |  |  |
|  |  |  |  | Input → BV-2493 |  |  |
|  |  |  |  | Output → BV-2494 |  |  |
| request_hours_alarms | 2130 | And | CHW reset requests driven by this AHU (Cum%-Request-Hours) suppressed after exit | Input 1 → BV-2494 |  |  |
|  |  |  |  | Input 2 → BV-2493 | ✓ |  |
|  |  |  |  | Output → BV-2490 |  |  |
| request_hours_alarms | — | Output | CHW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4, logged, unsuppressed) | In → BV-2495 | | |
| request_hours_alarms | 2140 | Transfer | CHW reset requests driven by this AHU (Cum%-Request-Hours) logged | Input → BV-2493 |  |  |
|  |  |  |  | Output → BV-2495 |  |  |
| request_hours_alarms | 2150 | And | CHW reset requests driven by this AHU (Cum%-Request-Hours) announced | Input 1 → BV-2493 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2496 |  |  |
| request_hours_alarms | — | Input | CHW reset requests driven by this AHU (Cum%-Request-Hours) latching (1/0) (Default Value - 0) | Output → BV-2497 | | |
| request_hours_alarms | 2160 | And | CHW reset requests driven by this AHU (Cum%-Request-Hours) acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2496 | ✓ |  |
|  |  |  |  | Output → BV-2498 |  |  |
| request_hours_alarms | 2170 | Latch | CHW reset requests driven by this AHU (Cum%-Request-Hours) latch | SET → BV-2496 |  |  |
|  |  |  |  | RESET → BV-2498 |  |  |
|  |  |  |  | Output → BV-2499 |  |  |
| request_hours_alarms | — | Output | CHW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4) | In → BV-2500 | | |
| request_hours_alarms | 2180 | Switch | CHW reset requests driven by this AHU (Cum%-Request-Hours) output (latching switch) | Control → BV-2497 |  |  |
|  |  |  |  | ON → BV-2499 |  |  |
|  |  |  |  | OFF → BV-2496 |  |  |
|  |  |  |  | Output → BV-2500 |  |  |
| request_hours_alarms | — | Input | HW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis (Default Value - 5) | Output → AV-2750 | | |
| request_hours_alarms | — | Input | HW reset requests driven by this AHU (Cum%-Request-Hours) post-exit suppression (Default Value - 604800) | Output → AV-2751 | | |
| request_hours_alarms | — | Input | HW reset requests driven by this AHU (Cum%-Request-Hours) entry delay (Default Value - 0) | Output → AV-2752 | | |
| request_hours_alarms | 2190 | And | HW reset requests driven by this AHU (Cum%-Request-Hours) condition armed | Input 1 → BV-2332 |  |  |
|  |  |  |  | Input 2 → BV-2501 | ✓ |  |
|  |  |  |  | Output → BV-2502 |  |  |
| request_hours_alarms | 2200 | DOM | HW reset requests driven by this AHU (Cum%-Request-Hours) entry delay | Delay (sec) → AV-2752 |  |  |
|  |  |  |  | Input → BV-2502 |  |  |
|  |  |  |  | Output → BV-2503 |  |  |
| request_hours_alarms | 2210 | DOB | HW reset requests driven by this AHU (Cum%-Request-Hours) exit hysteresis | Delay (sec) → AV-2750 |  |  |
|  |  |  |  | Input → BV-2503 |  |  |
|  |  |  |  | Output → BV-2504 |  |  |
| request_hours_alarms | 2220 | DOB | HW reset requests driven by this AHU (Cum%-Request-Hours) post-exit timer | Delay (sec) → AV-2751 |  |  |
|  |  |  |  | Input → BV-2504 |  |  |
|  |  |  |  | Output → BV-2505 |  |  |
| request_hours_alarms | 2230 | And | HW reset requests driven by this AHU (Cum%-Request-Hours) suppressed after exit | Input 1 → BV-2505 |  |  |
|  |  |  |  | Input 2 → BV-2504 | ✓ |  |
|  |  |  |  | Output → BV-2501 |  |  |
| request_hours_alarms | — | Output | HW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4, logged, unsuppressed) | In → BV-2506 | | |
| request_hours_alarms | 2240 | Transfer | HW reset requests driven by this AHU (Cum%-Request-Hours) logged | Input → BV-2504 |  |  |
|  |  |  |  | Output → BV-2506 |  |  |
| request_hours_alarms | 2250 | And | HW reset requests driven by this AHU (Cum%-Request-Hours) announced | Input 1 → BV-2504 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Output → BV-2507 |  |  |
| request_hours_alarms | — | Input | HW reset requests driven by this AHU (Cum%-Request-Hours) latching (1/0) (Default Value - 0) | Output → BV-2508 | | |
| request_hours_alarms | 2260 | And | HW reset requests driven by this AHU (Cum%-Request-Hours) acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2507 | ✓ |  |
|  |  |  |  | Output → BV-2509 |  |  |
| request_hours_alarms | 2270 | Latch | HW reset requests driven by this AHU (Cum%-Request-Hours) latch | SET → BV-2507 |  |  |
|  |  |  |  | RESET → BV-2509 |  |  |
|  |  |  |  | Output → BV-2510 |  |  |
| request_hours_alarms | — | Output | HW reset requests driven by this AHU (Cum%-Request-Hours) (Level 4) | In → BV-2511 | | |
| request_hours_alarms | 2280 | Switch | HW reset requests driven by this AHU (Cum%-Request-Hours) output (latching switch) | Control → BV-2508 |  |  |
|  |  |  |  | ON → BV-2510 |  |  |
|  |  |  |  | OFF → BV-2507 |  |  |
|  |  |  |  | Output → BV-2511 |  |  |
| maintenance_mode | — | Output | Device still in maintenance mode (daily, Level 3) | In → BV-2512 | | |
| maintenance_mode | 2290 | And | 5.1.12.2.b daily Level 3 reminder at the scheduled time | Input 1 → BV-2341 |  |  |
|  |  |  |  | Input 2 → BV-2342 |  |  |
|  |  |  |  | Output → BV-2512 |  |  |
| system_ok | 2300 | Addition | SATsp + tol | Input 1 → AV-409 |  |  |
|  |  |  |  | Input 2 → AV-2638 |  |  |
|  |  |  |  | Output → AV-2753 |  |  |
| system_ok | 2310 | Within | SAT below SP + tol (<=) | High Limit → AV-405 |  |  |
|  |  |  |  | Input → AV-2753 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2513 |  |  |
| system_ok | 2320 | Transfer | SAT below SP + tol | Input → BV-2513 | ✓ |  |
|  |  |  |  | Output → BV-2514 |  |  |
| system_ok | 2330 | Subtraction | SATsp - tol | Input 1 → AV-409 |  |  |
|  |  |  |  | Input 2 → AV-2638 |  |  |
|  |  |  |  | Output → AV-2754 |  |  |
| system_ok | 2340 | Within | SAT above SP - tol (<=) | High Limit → AV-2754 |  |  |
|  |  |  |  | Input → AV-405 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2515 |  |  |
| system_ok | 2350 | Transfer | SAT above SP - tol | Input → BV-2515 | ✓ |  |
|  |  |  |  | Output → BV-2516 |  |  |
| system_ok | 2360 | And | SAT within tolerance | Input 1 → BV-2514 |  |  |
|  |  |  |  | Input 2 → BV-2516 |  |  |
|  |  |  |  | Output → BV-2517 |  |  |
| system_ok | 2370 | Addition | DSPsp + tol | Input 1 → AV-403 |  |  |
|  |  |  |  | Input 2 → AV-2639 |  |  |
|  |  |  |  | Output → AV-2755 |  |  |
| system_ok | 2380 | Within | DSP below SP + tol (<=) | High Limit → AV-402 |  |  |
|  |  |  |  | Input → AV-2755 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2518 |  |  |
| system_ok | 2390 | Transfer | DSP below SP + tol | Input → BV-2518 | ✓ |  |
|  |  |  |  | Output → BV-2519 |  |  |
| system_ok | 2400 | Subtraction | DSPsp - tol | Input 1 → AV-403 |  |  |
|  |  |  |  | Input 2 → AV-2639 |  |  |
|  |  |  |  | Output → AV-2756 |  |  |
| system_ok | 2410 | Within | DSP above SP - tol (<=) | High Limit → AV-2756 |  |  |
|  |  |  |  | Input → AV-402 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2520 |  |  |
| system_ok | 2420 | Transfer | DSP above SP - tol | Input → BV-2520 | ✓ |  |
|  |  |  |  | Output → BV-2521 |  |  |
| system_ok | 2430 | And | DSP within tolerance | Input 1 → BV-2519 |  |  |
|  |  |  |  | Input 2 → BV-2521 |  |  |
|  |  |  |  | Output → BV-2522 |  |  |
| system_ok | 2440 | And | proven ON and at setpoints | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2517 |  |  |
|  |  |  |  | Input 3 → BV-2522 |  |  |
|  |  |  |  | Output → BV-2523 |  |  |
| system_ok | 2450 | DOM | 5.1.19.3.a/b achieving setpoints for 5 min | Delay (sec) → AV-2640 |  |  |
|  |  |  |  | Input → BV-2523 |  |  |
|  |  |  |  | Output → BV-2524 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: supply fan failure to start (1/0) (Default Value - 1) | Output → BV-2525 | | |
| system_ok | 2460 | And | supply fan failure to start inhibits SystemOK | Input 1 → BV-2371 |  |  |
|  |  |  |  | Input 2 → BV-2525 |  |  |
|  |  |  |  | Output → BV-2526 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: return fan failure (1/0) (Default Value - 1) | Output → BV-2527 | | |
| system_ok | 2470 | And | return fan failure inhibits SystemOK | Input 1 → BV-2395 |  |  |
|  |  |  |  | Input 2 → BV-2527 |  |  |
|  |  |  |  | Output → BV-2528 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: relief fan 1 failure (1/0) (Default Value - 1) | Output → BV-2529 | | |
| system_ok | 2480 | And | relief fan 1 failure inhibits SystemOK | Input 1 → BV-2407 |  |  |
|  |  |  |  | Input 2 → BV-2529 |  |  |
|  |  |  |  | Output → BV-2530 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: relief fan 2 failure (1/0) (Default Value - 1) | Output → BV-2531 | | |
| system_ok | 2490 | And | relief fan 2 failure inhibits SystemOK | Input 1 → BV-2419 |  |  |
|  |  |  |  | Input 2 → BV-2531 |  |  |
|  |  |  |  | Output → BV-2532 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: freeze stage 2 (1/0) (Default Value - 1) | Output → BV-2533 | | |
| system_ok | 2500 | And | freeze stage 2 inhibits SystemOK | Input 1 → BV-2478 |  |  |
|  |  |  |  | Input 2 → BV-2533 |  |  |
|  |  |  |  | Output → BV-2534 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: freeze stage 3 (1/0) (Default Value - 1) | Output → BV-2535 | | |
| system_ok | 2510 | And | freeze stage 3 inhibits SystemOK | Input 1 → BV-2489 |  |  |
|  |  |  |  | Input 2 → BV-2535 |  |  |
|  |  |  |  | Output → BV-2536 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: high building pressure (1/0) (Default Value - 1) | Output → BV-2537 | | |
| system_ok | 2520 | And | high building pressure inhibits SystemOK | Input 1 → BV-2453 |  |  |
|  |  |  |  | Input 2 → BV-2537 |  |  |
|  |  |  |  | Output → BV-2538 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: AFDD fault (1/0) (Default Value - 1) | Output → BV-2539 | | |
| system_ok | 2530 | And | AFDD fault inhibits SystemOK | Input 1 → BV-2339 |  |  |
|  |  |  |  | Input 2 → BV-2539 |  |  |
|  |  |  |  | Output → BV-2540 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: supply fan failure to stop (1/0) (Default Value - 0) | Output → BV-2541 | | |
| system_ok | 2540 | And | supply fan failure to stop inhibits SystemOK | Input 1 → BV-2383 |  |  |
|  |  |  |  | Input 2 → BV-2541 |  |  |
|  |  |  |  | Output → BV-2542 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: fan maintenance interval (1/0) (Default Value - 0) | Output → BV-2543 | | |
| system_ok | 2550 | And | fan maintenance interval inhibits SystemOK | Input 1 → BV-2358 |  |  |
|  |  |  |  | Input 2 → BV-2543 |  |  |
|  |  |  |  | Output → BV-2544 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: filter (1/0) (Default Value - 0) | Output → BV-2545 | | |
| system_ok | 2560 | And | filter inhibits SystemOK | Input 1 → BV-2435 |  |  |
|  |  |  |  | Input 2 → BV-2545 |  |  |
|  |  |  |  | Output → BV-2546 |  |  |
| system_ok | — | Input | Alarm inhibits SystemOK: low building pressure (1/0) (Default Value - 0) | Output → BV-2547 | | |
| system_ok | 2570 | And | low building pressure inhibits SystemOK | Input 1 → BV-2467 |  |  |
|  |  |  |  | Input 2 → BV-2547 |  |  |
|  |  |  |  | Output → BV-2548 |  |  |
| system_ok | — | Output | AHU SystemOK (5.1.19) | In → BV-409 | | |
| system_ok | 2580 | Or | any inhibiting alarm | Input 1 → BV-2526 |  |  |
|  |  |  |  | Input 2 → BV-2528 |  |  |
|  |  |  |  | Input 3 → BV-2530 |  |  |
|  |  |  |  | Input 4 → BV-2532 |  |  |
|  |  |  |  | Input 5 → BV-2534 |  |  |
|  |  |  |  | Input 6 → BV-2536 |  |  |
|  |  |  |  | Input 7 → BV-2538 |  |  |
|  |  |  |  | Input 8 → BV-2540 |  |  |
|  |  |  |  | Input 9 → BV-2542 |  |  |
|  |  |  |  | Input 10 → BV-2544 |  |  |
|  |  |  |  | Input 11 → BV-2546 |  |  |
|  |  |  |  | Input 12 → BV-2548 |  |  |
|  |  |  |  | Output → BV-2549 |  |  |
| system_ok | 2590 | And | 5.1.19.3 SystemOK: proven ON, at setpoints 5 min, ready to serve | Input 1 → BV-2524 |  |  |
|  |  |  |  | Input 2 → BV-2549 | ✓ |  |
|  |  |  |  | Output → BV-409 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_alarm_*, test_system_ok_5_1_19 | timers, latching, post-exit suppression, maintenance mode, SystemOK |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- Percent-of-limit exit hysteresis (5.1.12.3.b) is not implemented (default 0 % is equivalent).
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
