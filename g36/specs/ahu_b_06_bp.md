# g36_ahub_bp - Building pressure, relief damper, relief fans, return fan

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.8, 5.16.9, 5.16.10, 5.16.11; 3.2.1.2.a.2-3, 3.2.1.4, 3.2.1.5   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_bp.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 220   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.16.9.5 / 5.16.10.4 | p.127-128 | Building pressure averaged over 20 samples at 15 s (5-min sliding window, shift register); highest of the sensors (a). |
| 5.16.8.1/.2 | p.126 | Method 1: P-only loop holds 12 Pa; relief damper = loop output when the supply fan is proven, closed otherwise. |
| 5.16.9.4-.7 | p.127-128 | Method 2: loop enabled with the supply fan; one speed signal = MAX(loop, minimum speed) to all operating fans; Stage 0 dampers open above 5 % (closed after 5 min at 0 %); stage up each 7 min above min speed + 15 %; stage down each 5 min below min speed. |
| 5.16.9.7.b.1/.2 | p.127-128 | Shared inlet plenum: non-operating fans' dampers closed above stage 0; otherwise they stay open while the supply fan is proven. |
| 5.16.9.2 / 5.1.15.3 | p.127, 48 | Two relief fans lead/lag by Staging Runtime (order changes only when both on or both off). |
| 5.16.9.8 | p.128 | Fan in Level 2 alarm with status OFF: discharge damper closed above stage 0. |
| 5.16.10.2/.3/.5 | p.128-129 | Method 3: return fan runs with the supply fan; loop enabled with supply and return fans proven and min OA damper open; 0-50 % loop output -> exhaust 0-100 %; 50-100 % resets RFDSP RFDSPmin -> RFDSPmax; return fan PI holds the discharge static pressure. |
| 5.16.11.1-.3 | p.130 | Method 4: S-R-DIFF* = S-R-DIFF x occupied fraction (62.1 area / Title 24 Varea-min); return fan holds return airflow = supply airflow - S-R-DIFF*. |
| 5.16.11.4 | p.130 | Reverse-acting P-only loop, setpoint Vrf-max + S-R-DIFF*, output 0-100 % = maximum supply fan speed (ahu.sf_speed_lim = MIN(command, maximum)). |
| 5.16.11.5 | p.130 | Exhaust dampers enabled with supply and return fans proven; position = 100 % - return damper. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-401 | IN (shared) | Supply airflow Vps (sum of VAV box airflow or AFMS) | L/s | 0 | 5.16.1.1.c |
| AV-404 | IN (shared) | Supply fan speed command | % | 0 | 4.6 AO: supply fan speed |
| AV-2202 | IN (shared) | Occupied fraction of area-component OA (62.1) |  | 0 |  |
| AV-2214 | IN (shared) | Occupied fraction of Varea-min (Title 24) |  | 0 |  |
| AV-2303 | IN (shared) | Return air damper position (commanded) | % | 100 |  |
| AV-2389 | IN | Building static pressure sensor 1 | Pa | 12 |  |
| AV-2390 | IN | Building static pressure sensor 2 | Pa | 12 |  |
| AV-2391 | IN | Return airflow | L/s | 0 | AFMS or estimated from fan speed |
| AV-2392 | IN | Return-fan discharge static pressure | Pa | 0 |  |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-2158 | IN (shared) | Minimum OA damper open command |  | 0 |  |
| BV-2217 | IN | Return fan status (proven ON) |  | 0 |  |
| BV-2218 | IN | Relief fan 1 status |  | 0 |  |
| BV-2219 | IN | Relief fan 2 status |  | 0 |  |
| BV-2220 | IN | Relief fan 1 Level 2 fan alarm |  | 0 |  |
| BV-2221 | IN | Relief fan 2 Level 2 fan alarm |  | 0 |  |
| BV-2222 | IN | Relief fan Staging Runtime reset (operator) |  | 0 |  |
| AV-2300 | PAR (shared) | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) |  | 1 |  |
| AV-2393 | PAR | Building static pressure setpoint (Default Value - 12 Pa) | Pa | 12 | 5.16.8.2 / 5.16.9.6 / 5.16.10.5: 12 Pa (0.05 in. wc) |
| AV-2394 | PAR | Building pressure P-only loop gain (Default Value - 5 %/Pa) | %/Pa | 5 | tuning placeholder; 5.16.10.4 note: loop 1/5 as fast as RF loop |
| AV-2395 | PAR | Building pressure P-only loop bias (output at setpoint) (Default Value - 0 %) | % | 0 | not in standard: P-only needs a bias |
| AV-2396 | PAR | RFDSPmin return-fan discharge SP at 50 % loop output (Default Value - 50 Pa) | Pa | 50 | 3.2.1.4.a (TAB); must be >= 2.4 Pa; PLACEHOLDER |
| AV-2397 | PAR | RFDSPmax return-fan discharge SP at 100 % loop output (Default Value - 250 Pa) | Pa | 250 | 3.2.1.4.b (TAB) PLACEHOLDER |
| AV-2398 | PAR | Return fan loop Kp (Default Value - 0.5 %/Pa) | %/Pa | 0.5 | tuning placeholder |
| AV-2399 | PAR | Return fan loop Ki (Default Value - 1.0 %/min/Pa) | %/min/Pa | 1.0 | tuning placeholder |
| AV-2400 | PAR | Return fan tracking loop Kp (Default Value - 0.05 %/(L/s)) | %/(L/s) | 0.05 | tuning placeholder |
| AV-2401 | PAR | Return fan tracking loop Ki (Default Value - 0.1 %/min/(L/s)) | %/min/(L/s) | 0.1 | tuning placeholder |
| AV-2402 | PAR | Return fan minimum speed (Default Value - 10 %) | % | 10 | 3.2.1.2.a.2 TAB; 10 % (6 Hz) starting value |
| AV-2403 | PAR | S-R-DIFF supply-return airflow differential (Default Value - 100 L/s) | L/s | 100 | 3.2.1.5.a (TAB) PLACEHOLDER |
| AV-2404 | PAR | Vrf-max maximum return fan airflow (Default Value - 1000 L/s) | L/s | 1000 | 3.2.1.5.b PLACEHOLDER |
| AV-2405 | PAR | Supply fan max-speed P-only loop gain (Default Value - 0.1 %/(L/s)) | %/(L/s) | 0.1 | 5.16.11.4 tuning placeholder |
| AV-2406 | PAR | Relief fan minimum speed (Default Value - 20 %) | % | 20 | 3.2.1.2.a.3 TAB; PLACEHOLDER (10 % starting value in TAB example) |
| AV-2407 | PAR | Stage-up timer (Default Value - 420 s) | s | 420 | 5.16.9.7.b: 7 minutes |
| AV-2408 | PAR | Stage-down timer (Default Value - 300 s) | s | 300 | 5.16.9.7.c: 5 minutes |
| AV-2409 | PAR | Stage 0 damper close delay at 0 % output (Default Value - 300 s) | s | 300 | 5.16.9.7.a: 5 minutes |
| AV-2410 | PAR | Stage-up threshold above minimum speed (Default Value - 15 %) | % | 15 | 5.16.9.7.b: minimum speed plus 15 % |
| AV-2411 | PAR | Stage 0: open dampers above loop output (Default Value - 5 %) | % | 5 | 5.16.9.7.a: 5 % |
| AV-2412 | PAR | Division guard (Default Value - 1) |  | 1 |  |
| BV-2000 | PAR (shared) | Ventilation basis (0 = ASHRAE 62.1, 1 = California Title 24) (Default Value - 0) |  | 0 | 3.1.4.2 / 5.16.3 selection (engineer) |
| BV-2216 | PAR | Second building pressure sensor installed (1 yes) (Default Value - 0) |  | 0 | 5.16.9.5.a / 5.16.10.4.a |
| BV-2223 | PAR | Relief fans share a common inlet plenum (1/0) (Default Value - 1) |  | 1 | 5.16.9.7.b.1/.2 |
| AV-2502 | OUT | Building static pressure (5-min average, highest sensor) | Pa |  |  |
| AV-2507 | OUT | Building pressure loop output | % |  |  |
| AV-2514 | OUT | Return-fan discharge static pressure setpoint | Pa |  |  |
| AV-2522 | OUT | Active differential airflow S-R-DIFF* | L/s |  |  |
| AV-2529 | OUT | Supply fan maximum speed (airflow tracking limit) | % |  |  |
| AV-2535 | OUT | Supply fan speed command after airflow-tracking limit | % |  |  |
| AV-2538 | OUT | Return fan speed command | % |  |  |
| AV-2558 | OUT | Relief fan speed signal (all operating fans) | % |  |  |
| AV-2559 | OUT | Relief fan stage |  |  |  |
| AV-2560 | OUT | Relief / exhaust damper command | % |  |  |
| BV-2237 | OUT | Return fan start command |  |  |  |
| BV-2277 | OUT | Relief fan 1 start command |  |  |  |
| BV-2282 | OUT | Relief fan 1 discharge damper command |  |  |  |
| BV-2286 | OUT | Relief fan 2 start command |  |  |  |
| BV-2291 | OUT | Relief fan 2 discharge damper command |  |  |  |
| AV-2413 | scratch | bldg sensor 1 sample 20 |  |  |  |
| AV-2414 | scratch | bldg sensor 1 sample 19 |  |  |  |
| AV-2415 | scratch | bldg sensor 1 sample 18 |  |  |  |
| AV-2416 | scratch | bldg sensor 1 sample 17 |  |  |  |
| AV-2417 | scratch | bldg sensor 1 sample 16 |  |  |  |
| AV-2418 | scratch | bldg sensor 1 sample 15 |  |  |  |
| AV-2419 | scratch | bldg sensor 1 sample 14 |  |  |  |
| AV-2420 | scratch | bldg sensor 1 sample 13 |  |  |  |
| AV-2421 | scratch | bldg sensor 1 sample 12 |  |  |  |
| AV-2422 | scratch | bldg sensor 1 sample 11 |  |  |  |
| AV-2423 | scratch | bldg sensor 1 sample 10 |  |  |  |
| AV-2424 | scratch | bldg sensor 1 sample 9 |  |  |  |
| AV-2425 | scratch | bldg sensor 1 sample 8 |  |  |  |
| AV-2426 | scratch | bldg sensor 1 sample 7 |  |  |  |
| AV-2427 | scratch | bldg sensor 1 sample 6 |  |  |  |
| AV-2428 | scratch | bldg sensor 1 sample 5 |  |  |  |
| AV-2429 | scratch | bldg sensor 1 sample 4 |  |  |  |
| AV-2430 | scratch | bldg sensor 1 sample 3 |  |  |  |
| AV-2431 | scratch | bldg sensor 1 sample 2 |  |  |  |
| AV-2432 | scratch | bldg sensor 1 sample 1 |  |  |  |
| AV-2433 | scratch | bldg sensor 1 shift 20 |  |  |  |
| AV-2434 | scratch | bldg sensor 1 shift 19 |  |  |  |
| AV-2435 | scratch | bldg sensor 1 shift 18 |  |  |  |
| AV-2436 | scratch | bldg sensor 1 shift 17 |  |  |  |
| AV-2437 | scratch | bldg sensor 1 shift 16 |  |  |  |
| AV-2438 | scratch | bldg sensor 1 shift 15 |  |  |  |
| AV-2439 | scratch | bldg sensor 1 shift 14 |  |  |  |
| AV-2440 | scratch | bldg sensor 1 shift 13 |  |  |  |
| AV-2441 | scratch | bldg sensor 1 shift 12 |  |  |  |
| AV-2442 | scratch | bldg sensor 1 shift 11 |  |  |  |
| AV-2443 | scratch | bldg sensor 1 shift 10 |  |  |  |
| AV-2444 | scratch | bldg sensor 1 shift 9 |  |  |  |
| AV-2445 | scratch | bldg sensor 1 shift 8 |  |  |  |
| AV-2446 | scratch | bldg sensor 1 shift 7 |  |  |  |
| AV-2447 | scratch | bldg sensor 1 shift 6 |  |  |  |
| AV-2448 | scratch | bldg sensor 1 shift 5 |  |  |  |
| AV-2449 | scratch | bldg sensor 1 shift 4 |  |  |  |
| AV-2450 | scratch | bldg sensor 1 shift 3 |  |  |  |
| AV-2451 | scratch | bldg sensor 1 shift 2 |  |  |  |
| AV-2452 | scratch | bldg sensor 1 shift 1 |  |  |  |
| AV-2453 | scratch | bldg sensor 1 sum part |  |  |  |
| AV-2454 | scratch | bldg sensor 1 sum part |  |  |  |
| AV-2455 | scratch | bldg sensor 1 sum |  |  |  |
| AV-2456 | scratch | bldg sensor 1 average |  |  |  |
| AV-2457 | scratch | sensor 2 (or copy of sensor 1) |  |  |  |
| AV-2458 | scratch | bldg sensor 2 sample 20 |  |  |  |
| AV-2459 | scratch | bldg sensor 2 sample 19 |  |  |  |
| AV-2460 | scratch | bldg sensor 2 sample 18 |  |  |  |
| AV-2461 | scratch | bldg sensor 2 sample 17 |  |  |  |
| AV-2462 | scratch | bldg sensor 2 sample 16 |  |  |  |
| AV-2463 | scratch | bldg sensor 2 sample 15 |  |  |  |
| AV-2464 | scratch | bldg sensor 2 sample 14 |  |  |  |
| AV-2465 | scratch | bldg sensor 2 sample 13 |  |  |  |
| AV-2466 | scratch | bldg sensor 2 sample 12 |  |  |  |
| AV-2467 | scratch | bldg sensor 2 sample 11 |  |  |  |
| AV-2468 | scratch | bldg sensor 2 sample 10 |  |  |  |
| AV-2469 | scratch | bldg sensor 2 sample 9 |  |  |  |
| AV-2470 | scratch | bldg sensor 2 sample 8 |  |  |  |
| AV-2471 | scratch | bldg sensor 2 sample 7 |  |  |  |
| AV-2472 | scratch | bldg sensor 2 sample 6 |  |  |  |
| AV-2473 | scratch | bldg sensor 2 sample 5 |  |  |  |
| AV-2474 | scratch | bldg sensor 2 sample 4 |  |  |  |
| AV-2475 | scratch | bldg sensor 2 sample 3 |  |  |  |
| AV-2476 | scratch | bldg sensor 2 sample 2 |  |  |  |
| AV-2477 | scratch | bldg sensor 2 sample 1 |  |  |  |
| AV-2478 | scratch | bldg sensor 2 shift 20 |  |  |  |
| AV-2479 | scratch | bldg sensor 2 shift 19 |  |  |  |
| AV-2480 | scratch | bldg sensor 2 shift 18 |  |  |  |
| AV-2481 | scratch | bldg sensor 2 shift 17 |  |  |  |
| AV-2482 | scratch | bldg sensor 2 shift 16 |  |  |  |
| AV-2483 | scratch | bldg sensor 2 shift 15 |  |  |  |
| AV-2484 | scratch | bldg sensor 2 shift 14 |  |  |  |
| AV-2485 | scratch | bldg sensor 2 shift 13 |  |  |  |
| AV-2486 | scratch | bldg sensor 2 shift 12 |  |  |  |
| AV-2487 | scratch | bldg sensor 2 shift 11 |  |  |  |
| AV-2488 | scratch | bldg sensor 2 shift 10 |  |  |  |
| AV-2489 | scratch | bldg sensor 2 shift 9 |  |  |  |
| AV-2490 | scratch | bldg sensor 2 shift 8 |  |  |  |
| AV-2491 | scratch | bldg sensor 2 shift 7 |  |  |  |
| AV-2492 | scratch | bldg sensor 2 shift 6 |  |  |  |
| AV-2493 | scratch | bldg sensor 2 shift 5 |  |  |  |
| AV-2494 | scratch | bldg sensor 2 shift 4 |  |  |  |
| AV-2495 | scratch | bldg sensor 2 shift 3 |  |  |  |
| AV-2496 | scratch | bldg sensor 2 shift 2 |  |  |  |
| AV-2497 | scratch | bldg sensor 2 shift 1 |  |  |  |
| AV-2498 | scratch | bldg sensor 2 sum part |  |  |  |
| AV-2499 | scratch | bldg sensor 2 sum part |  |  |  |
| AV-2500 | scratch | bldg sensor 2 sum |  |  |  |
| AV-2501 | scratch | bldg sensor 2 average |  |  |  |
| AV-2503 | scratch | building pressure loop error |  |  |  |
| AV-2504 | scratch | building pressure loop Kp*e |  |  |  |
| AV-2505 | scratch | building pressure loop bias+Kp*e |  |  |  |
| AV-2506 | scratch | building pressure loop 0..100 |  |  |  |
| AV-2508 | scratch | 5.16.8.2 relief damper = loop output (closed when disabled) |  |  |  |
| AV-2509 | scratch | 0..50 % -> 0..100 % open |  |  |  |
| AV-2510 | scratch | 5.16.10.5.a exhaust damper |  |  |  |
| AV-2511 | scratch | m3 and enabled |  |  |  |
| AV-2512 | scratch | exhaust closed when disabled (5.16.10.5) |  |  |  |
| AV-2513 | scratch | loop 50..100 |  |  |  |
| AV-2515 | scratch | 3.2.1.4.a RFDSPmin >= 2.4 Pa (0.01 in. wc) |  |  |  |
| AV-2516 | scratch | 5.16.10.3 return fan speed holds discharge SP Ki gated |  |  |  |
| AV-2517 | scratch | 5.16.10.3 return fan speed holds discharge SP STUP = init-50 |  |  |  |
| AV-2518 | scratch | 5.16.10.3 return fan speed holds discharge SP PID (E = sp - pv) |  |  |  |
| AV-2519 | scratch | 5.16.10.3 return fan speed holds discharge SP output (init when disabled) |  |  |  |
| AV-2520 | scratch | occupied fraction: Title 24 or 62.1 |  |  |  |
| AV-2521 | scratch | 5.16.11.2 S-R-DIFF* = S-R-DIFF x fraction |  |  |  |
| AV-2523 | scratch | supply - S-R-DIFF* |  |  |  |
| AV-2524 | scratch | 5.16.11.3 return airflow target |  |  |  |
| AV-2525 | scratch | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* Ki gated |  |  |  |
| AV-2526 | scratch | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* STUP = init-50 |  |  |  |
| AV-2527 | scratch | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* PID (E = sp - pv) |  |  |  |
| AV-2528 | scratch | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* output (init when disabled) |  |  |  |
| AV-2530 | scratch | Vrf-max + S-R-DIFF* |  |  |  |
| AV-2531 | scratch | supply airflow limit error |  |  |  |
| AV-2532 | scratch | supply airflow limit Kp*e |  |  |  |
| AV-2533 | scratch | supply airflow limit bias+Kp*e |  |  |  |
| AV-2534 | scratch | supply airflow limit 0..100 |  |  |  |
| AV-2536 | scratch | 100 - return damper |  |  |  |
| AV-2537 | scratch | 5.16.11.5 exhaust = inverse of return damper |  |  |  |
| AV-2539 | scratch | RF speed by method |  |  |  |
| AV-2540 | scratch | min speed floor |  |  |  |
| AV-2541 | scratch | 5.16.9.7 signal >= minimum speed |  |  |  |
| AV-2542 | scratch | relief fan speed signal |  |  |  |
| AV-2543 | scratch | minimum speed + 15 % |  |  |  |
| AV-2544 | scratch | Relief fan stage (0..2) |  |  |  |
| AV-2545 | scratch | up - down |  |  |  |
| AV-2546 | scratch | stage + up - down |  |  |  |
| AV-2547 | scratch | stage clamp 0..2 |  |  |  |
| AV-2548 | scratch | relief fan 1 runtime (h) |  |  |  |
| AV-2549 | scratch | relief fan 2 runtime (h) |  |  |  |
| AV-2550 | scratch | fan 1 runtime at last reset |  |  |  |
| AV-2551 | scratch | fan 2 runtime at last reset |  |  |  |
| AV-2552 | scratch | fan 1 Staging Runtime |  |  |  |
| AV-2553 | scratch | fan 2 Staging Runtime |  |  |  |
| AV-2554 | scratch | fan 1 position in staging order |  |  |  |
| AV-2555 | scratch | fan 2 position in staging order |  |  |  |
| AV-2556 | scratch | posA - 0.5 |  |  |  |
| AV-2557 | scratch | posB - 0.5 |  |  |  |
| BV-2224 | scratch | 15 s sampling pulse |  |  |  |
| BV-2225 | scratch | preload window while supply fan off |  |  |  |
| BV-2226 | scratch | method 1 |  |  |  |
| BV-2227 | scratch | method 2 |  |  |  |
| BV-2228 | scratch | method 3 |  |  |  |
| BV-2229 | scratch | method 4 |  |  |  |
| BV-2230 | scratch | 5.16.10.5 RF, supply fan proven and min OA damper open |  |  |  |
| BV-2231 | scratch | method enable |  |  |  |
| BV-2232 | scratch | 5.16.8.1 / 5.16.9.6 / 5.16.10.5 loop enabled |  |  |  |
| BV-2233 | scratch | RF DSP loop enabled |  |  |  |
| BV-2234 | scratch | tracking loop enabled |  |  |  |
| BV-2235 | scratch | tracking active |  |  |  |
| BV-2236 | scratch | supply and return fans proven (5.16.11.5) |  |  |  |
| BV-2238 | scratch | return-fan method |  |  |  |
| BV-2239 | scratch | 5.16.9.4 relief fans enabled with supply fan proven ON |  |  |  |
| BV-2240 | scratch | stage-up pulse |  |  |  |
| BV-2241 | scratch | stage-down pulse |  |  |  |
| BV-2242 | scratch | loop > min + 15 % (<=) |  |  |  |
| BV-2243 | scratch | loop > min + 15 % |  |  |  |
| BV-2244 | scratch | stage < 2 (<=) |  |  |  |
| BV-2245 | scratch | stage < 2 |  |  |  |
| BV-2246 | scratch | 5.16.9.7.b stage-up timer runs |  |  |  |
| BV-2247 | scratch | loop < minimum speed (<=) |  |  |  |
| BV-2248 | scratch | loop < minimum speed |  |  |  |
| BV-2249 | scratch | stage > 0 (<=) |  |  |  |
| BV-2250 | scratch | stage > 0 |  |  |  |
| BV-2251 | scratch | 5.16.9.7.c stage-down timer runs |  |  |  |
| BV-2252 | scratch | relief fan 1 command |  |  |  |
| BV-2253 | scratch | relief fan 2 command |  |  |  |
| BV-2254 | scratch | exactly one on |  |  |  |
| BV-2255 | scratch | both on or both off (5.1.15.3) |  |  |  |
| BV-2256 | scratch | fan 1 hours > fan 2 (<=) |  |  |  |
| BV-2257 | scratch | fan 1 hours > fan 2 |  |  |  |
| BV-2258 | scratch | fan 2 becomes lead |  |  |  |
| BV-2259 | scratch | fan 2 hours > fan 1 (<=) |  |  |  |
| BV-2260 | scratch | fan 2 hours > fan 1 |  |  |  |
| BV-2261 | scratch | fan 1 becomes lead |  |  |  |
| BV-2262 | scratch | 5.16.9.2 / 5.1.15.3 lead/lag order (1 = fan 2 is lead) |  |  |  |
| BV-2263 | scratch | stage >= fan 1 position (<=) |  |  |  |
| BV-2264 | scratch | stage >= fan 1 position |  |  |  |
| BV-2265 | scratch | stage >= fan 2 position (<=) |  |  |  |
| BV-2266 | scratch | stage >= fan 2 position |  |  |  |
| BV-2267 | scratch | loop > 5 % (<=) |  |  |  |
| BV-2268 | scratch | loop > 5 % |  |  |  |
| BV-2269 | scratch | stage 0 open condition |  |  |  |
| BV-2270 | scratch | loop = 0 % (<=) |  |  |  |
| BV-2271 | scratch | loop = 0 % |  |  |  |
| BV-2272 | scratch | loop at 0 % for 5 min |  |  |  |
| BV-2273 | scratch | 5.16.9.7.a stage 0 dampers open |  |  |  |
| BV-2274 | scratch | stage >= 1 (<=) |  |  |  |
| BV-2275 | scratch | stage >= 1 |  |  |  |
| BV-2276 | scratch | stage 0 with dampers open |  |  |  |
| BV-2278 | scratch | stage >= 1 (<=) |  |  |  |
| BV-2279 | scratch | stage >= 1 |  |  |  |
| BV-2280 | scratch | 5.16.9.7.b.2 dampers stay open (no common plenum) |  |  |  |
| BV-2281 | scratch | relief fan 1 damper open request |  |  |  |
| BV-2283 | scratch | stage >= 1 (<=) |  |  |  |
| BV-2284 | scratch | stage >= 1 |  |  |  |
| BV-2285 | scratch | 5.16.9.8 L2 alarm and status OFF above stage 0 |  |  |  |
| BV-2287 | scratch | stage >= 1 (<=) |  |  |  |
| BV-2288 | scratch | stage >= 1 |  |  |  |
| BV-2289 | scratch | 5.16.9.7.b.2 dampers stay open (no common plenum) |  |  |  |
| BV-2290 | scratch | relief fan 2 damper open request |  |  |  |
| BV-2292 | scratch | stage >= 1 (<=) |  |  |  |
| BV-2293 | scratch | stage >= 1 |  |  |  |
| BV-2294 | scratch | 5.16.9.8 L2 alarm and status OFF above stage 0 |  |  |  |
| BV-2295 | scratch | any relief fan on |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 0 (seq -) |
| pressure_average | 92 (seq 10-920) |
| pressure_loop | 12 (seq 930-1040) |
| relief_damper | 1 (seq 1050-1050) |
| rf_building_pressure | 12 (seq 1060-1170) |
| rf_airflow_tracking | 26 (seq 1180-1430) |
| relief_fans | 76 (seq 1440-2190) |
| exhaust_output | 1 (seq 2200-2200) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | Supply airflow Vps (sum of VAV box airflow or AFMS) | Output → AV-401 | | |
| main | — | Input | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) | Output → AV-2300 | | |
| main | — | Input | Ventilation basis (0 = ASHRAE 62.1, 1 = California Title 24) (Default Value - 0) | Output → BV-2000 | | |
| main | — | Input | Building static pressure sensor 1 | Output → AV-2389 | | |
| main | — | Input | Building static pressure sensor 2 | Output → AV-2390 | | |
| main | — | Input | Second building pressure sensor installed (1 yes) (Default Value - 0) | Output → BV-2216 | | |
| main | — | Input | Return fan status (proven ON) | Output → BV-2217 | | |
| main | — | Input | Minimum OA damper open command | Output → BV-2158 | | |
| main | — | Input | Return air damper position (commanded) | Output → AV-2303 | | |
| main | — | Input | Return airflow | Output → AV-2391 | | |
| main | — | Input | Return-fan discharge static pressure | Output → AV-2392 | | |
| main | — | Input | Occupied fraction of area-component OA (62.1) | Output → AV-2202 | | |
| main | — | Input | Occupied fraction of Varea-min (Title 24) | Output → AV-2214 | | |
| main | — | Input | Relief fan 1 status | Output → BV-2218 | | |
| main | — | Input | Relief fan 2 status | Output → BV-2219 | | |
| main | — | Input | Relief fan 1 Level 2 fan alarm | Output → BV-2220 | | |
| main | — | Input | Relief fan 2 Level 2 fan alarm | Output → BV-2221 | | |
| main | — | Input | Relief fan Staging Runtime reset (operator) | Output → BV-2222 | | |
| main | — | Input | Building static pressure setpoint (Default Value - 12) | Output → AV-2393 | | |
| main | — | Input | Building pressure P-only loop gain (Default Value - 5) | Output → AV-2394 | | |
| main | — | Input | Building pressure P-only loop bias (output at setpoint) (Default Value - 0) | Output → AV-2395 | | |
| main | — | Input | RFDSPmin return-fan discharge SP at 50 % loop output (Default Value - 50) | Output → AV-2396 | | |
| main | — | Input | RFDSPmax return-fan discharge SP at 100 % loop output (Default Value - 250) | Output → AV-2397 | | |
| main | — | Input | Return fan loop Kp (Default Value - 0.5) | Output → AV-2398 | | |
| main | — | Input | Return fan loop Ki (Default Value - 1.0) | Output → AV-2399 | | |
| main | — | Input | Return fan tracking loop Kp (Default Value - 0.05) | Output → AV-2400 | | |
| main | — | Input | Return fan tracking loop Ki (Default Value - 0.1) | Output → AV-2401 | | |
| main | — | Input | Return fan minimum speed (Default Value - 10) | Output → AV-2402 | | |
| main | — | Input | S-R-DIFF supply-return airflow differential (Default Value - 100) | Output → AV-2403 | | |
| main | — | Input | Vrf-max maximum return fan airflow (Default Value - 1000) | Output → AV-2404 | | |
| main | — | Input | Supply fan max-speed P-only loop gain (Default Value - 0.1) | Output → AV-2405 | | |
| main | — | Input | Relief fan minimum speed (Default Value - 20) | Output → AV-2406 | | |
| main | — | Input | Relief fans share a common inlet plenum (1/0) (Default Value - 1) | Output → BV-2223 | | |
| main | — | Input | Stage-up timer (Default Value - 420) | Output → AV-2407 | | |
| main | — | Input | Stage-down timer (Default Value - 300) | Output → AV-2408 | | |
| main | — | Input | Stage 0 damper close delay at 0 % output (Default Value - 300) | Output → AV-2409 | | |
| main | — | Input | Stage-up threshold above minimum speed (Default Value - 15) | Output → AV-2410 | | |
| main | — | Input | Stage 0: open dampers above loop output (Default Value - 5) | Output → AV-2411 | | |
| main | — | Input | Division guard (Default Value - 1) | Output → AV-2412 | | |
| pressure_average | 10 | DOM | 15 s sampling pulse | Delay (sec) → 15 |  |  |
|  |  |  |  | Input → BV-2224 | ✓ |  |
|  |  |  |  | Output → BV-2224 |  |  |
| pressure_average | 20 | Transfer | preload window while supply fan off | Input → BV-407 | ✓ |  |
|  |  |  |  | Output → BV-2225 |  |  |
| pressure_average | 30 | Switch | bldg sensor 1 shift 20 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2414 |  |  |
|  |  |  |  | OFF → AV-2413 |  |  |
|  |  |  |  | Output → AV-2433 |  |  |
| pressure_average | 40 | Switch | bldg sensor 1 preload 20 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2433 |  |  |
|  |  |  |  | Output → AV-2413 |  |  |
| pressure_average | 50 | Switch | bldg sensor 1 shift 19 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2415 |  |  |
|  |  |  |  | OFF → AV-2414 |  |  |
|  |  |  |  | Output → AV-2434 |  |  |
| pressure_average | 60 | Switch | bldg sensor 1 preload 19 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2434 |  |  |
|  |  |  |  | Output → AV-2414 |  |  |
| pressure_average | 70 | Switch | bldg sensor 1 shift 18 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2416 |  |  |
|  |  |  |  | OFF → AV-2415 |  |  |
|  |  |  |  | Output → AV-2435 |  |  |
| pressure_average | 80 | Switch | bldg sensor 1 preload 18 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2435 |  |  |
|  |  |  |  | Output → AV-2415 |  |  |
| pressure_average | 90 | Switch | bldg sensor 1 shift 17 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2417 |  |  |
|  |  |  |  | OFF → AV-2416 |  |  |
|  |  |  |  | Output → AV-2436 |  |  |
| pressure_average | 100 | Switch | bldg sensor 1 preload 17 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2436 |  |  |
|  |  |  |  | Output → AV-2416 |  |  |
| pressure_average | 110 | Switch | bldg sensor 1 shift 16 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2418 |  |  |
|  |  |  |  | OFF → AV-2417 |  |  |
|  |  |  |  | Output → AV-2437 |  |  |
| pressure_average | 120 | Switch | bldg sensor 1 preload 16 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2437 |  |  |
|  |  |  |  | Output → AV-2417 |  |  |
| pressure_average | 130 | Switch | bldg sensor 1 shift 15 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2419 |  |  |
|  |  |  |  | OFF → AV-2418 |  |  |
|  |  |  |  | Output → AV-2438 |  |  |
| pressure_average | 140 | Switch | bldg sensor 1 preload 15 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2438 |  |  |
|  |  |  |  | Output → AV-2418 |  |  |
| pressure_average | 150 | Switch | bldg sensor 1 shift 14 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2420 |  |  |
|  |  |  |  | OFF → AV-2419 |  |  |
|  |  |  |  | Output → AV-2439 |  |  |
| pressure_average | 160 | Switch | bldg sensor 1 preload 14 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2439 |  |  |
|  |  |  |  | Output → AV-2419 |  |  |
| pressure_average | 170 | Switch | bldg sensor 1 shift 13 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2421 |  |  |
|  |  |  |  | OFF → AV-2420 |  |  |
|  |  |  |  | Output → AV-2440 |  |  |
| pressure_average | 180 | Switch | bldg sensor 1 preload 13 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2440 |  |  |
|  |  |  |  | Output → AV-2420 |  |  |
| pressure_average | 190 | Switch | bldg sensor 1 shift 12 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2422 |  |  |
|  |  |  |  | OFF → AV-2421 |  |  |
|  |  |  |  | Output → AV-2441 |  |  |
| pressure_average | 200 | Switch | bldg sensor 1 preload 12 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2441 |  |  |
|  |  |  |  | Output → AV-2421 |  |  |
| pressure_average | 210 | Switch | bldg sensor 1 shift 11 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2423 |  |  |
|  |  |  |  | OFF → AV-2422 |  |  |
|  |  |  |  | Output → AV-2442 |  |  |
| pressure_average | 220 | Switch | bldg sensor 1 preload 11 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2442 |  |  |
|  |  |  |  | Output → AV-2422 |  |  |
| pressure_average | 230 | Switch | bldg sensor 1 shift 10 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2424 |  |  |
|  |  |  |  | OFF → AV-2423 |  |  |
|  |  |  |  | Output → AV-2443 |  |  |
| pressure_average | 240 | Switch | bldg sensor 1 preload 10 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2443 |  |  |
|  |  |  |  | Output → AV-2423 |  |  |
| pressure_average | 250 | Switch | bldg sensor 1 shift 9 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2425 |  |  |
|  |  |  |  | OFF → AV-2424 |  |  |
|  |  |  |  | Output → AV-2444 |  |  |
| pressure_average | 260 | Switch | bldg sensor 1 preload 9 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2444 |  |  |
|  |  |  |  | Output → AV-2424 |  |  |
| pressure_average | 270 | Switch | bldg sensor 1 shift 8 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2426 |  |  |
|  |  |  |  | OFF → AV-2425 |  |  |
|  |  |  |  | Output → AV-2445 |  |  |
| pressure_average | 280 | Switch | bldg sensor 1 preload 8 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2445 |  |  |
|  |  |  |  | Output → AV-2425 |  |  |
| pressure_average | 290 | Switch | bldg sensor 1 shift 7 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2427 |  |  |
|  |  |  |  | OFF → AV-2426 |  |  |
|  |  |  |  | Output → AV-2446 |  |  |
| pressure_average | 300 | Switch | bldg sensor 1 preload 7 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2446 |  |  |
|  |  |  |  | Output → AV-2426 |  |  |
| pressure_average | 310 | Switch | bldg sensor 1 shift 6 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2428 |  |  |
|  |  |  |  | OFF → AV-2427 |  |  |
|  |  |  |  | Output → AV-2447 |  |  |
| pressure_average | 320 | Switch | bldg sensor 1 preload 6 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2447 |  |  |
|  |  |  |  | Output → AV-2427 |  |  |
| pressure_average | 330 | Switch | bldg sensor 1 shift 5 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2429 |  |  |
|  |  |  |  | OFF → AV-2428 |  |  |
|  |  |  |  | Output → AV-2448 |  |  |
| pressure_average | 340 | Switch | bldg sensor 1 preload 5 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2448 |  |  |
|  |  |  |  | Output → AV-2428 |  |  |
| pressure_average | 350 | Switch | bldg sensor 1 shift 4 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2430 |  |  |
|  |  |  |  | OFF → AV-2429 |  |  |
|  |  |  |  | Output → AV-2449 |  |  |
| pressure_average | 360 | Switch | bldg sensor 1 preload 4 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2449 |  |  |
|  |  |  |  | Output → AV-2429 |  |  |
| pressure_average | 370 | Switch | bldg sensor 1 shift 3 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2431 |  |  |
|  |  |  |  | OFF → AV-2430 |  |  |
|  |  |  |  | Output → AV-2450 |  |  |
| pressure_average | 380 | Switch | bldg sensor 1 preload 3 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2450 |  |  |
|  |  |  |  | Output → AV-2430 |  |  |
| pressure_average | 390 | Switch | bldg sensor 1 shift 2 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2432 |  |  |
|  |  |  |  | OFF → AV-2431 |  |  |
|  |  |  |  | Output → AV-2451 |  |  |
| pressure_average | 400 | Switch | bldg sensor 1 preload 2 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2451 |  |  |
|  |  |  |  | Output → AV-2431 |  |  |
| pressure_average | 410 | Switch | bldg sensor 1 shift 1 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2432 |  |  |
|  |  |  |  | Output → AV-2452 |  |  |
| pressure_average | 420 | Switch | bldg sensor 1 preload 1 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2389 |  |  |
|  |  |  |  | OFF → AV-2452 |  |  |
|  |  |  |  | Output → AV-2432 |  |  |
| pressure_average | 430 | Addition | bldg sensor 1 sum part | Input 1 → AV-2432 |  |  |
|  |  |  |  | Input 2 → AV-2431 |  |  |
|  |  |  |  | Input 3 → AV-2430 |  |  |
|  |  |  |  | Input 4 → AV-2429 |  |  |
|  |  |  |  | Input 5 → AV-2428 |  |  |
|  |  |  |  | Input 6 → AV-2427 |  |  |
|  |  |  |  | Input 7 → AV-2426 |  |  |
|  |  |  |  | Input 8 → AV-2425 |  |  |
|  |  |  |  | Input 9 → AV-2424 |  |  |
|  |  |  |  | Input 10 → AV-2423 |  |  |
|  |  |  |  | Output → AV-2453 |  |  |
| pressure_average | 440 | Addition | bldg sensor 1 sum part | Input 1 → AV-2422 |  |  |
|  |  |  |  | Input 2 → AV-2421 |  |  |
|  |  |  |  | Input 3 → AV-2420 |  |  |
|  |  |  |  | Input 4 → AV-2419 |  |  |
|  |  |  |  | Input 5 → AV-2418 |  |  |
|  |  |  |  | Input 6 → AV-2417 |  |  |
|  |  |  |  | Input 7 → AV-2416 |  |  |
|  |  |  |  | Input 8 → AV-2415 |  |  |
|  |  |  |  | Input 9 → AV-2414 |  |  |
|  |  |  |  | Input 10 → AV-2413 |  |  |
|  |  |  |  | Output → AV-2454 |  |  |
| pressure_average | 450 | Addition | bldg sensor 1 sum | Input 1 → AV-2453 |  |  |
|  |  |  |  | Input 2 → AV-2454 |  |  |
|  |  |  |  | Output → AV-2455 |  |  |
| pressure_average | 460 | Division | bldg sensor 1 average | Input → AV-2455 |  |  |
|  |  |  |  | Divisor → 20 |  |  |
|  |  |  |  | Output → AV-2456 |  |  |
| pressure_average | 470 | Switch | sensor 2 (or copy of sensor 1) | Control → BV-2216 |  |  |
|  |  |  |  | ON → AV-2390 |  |  |
|  |  |  |  | OFF → AV-2389 |  |  |
|  |  |  |  | Output → AV-2457 |  |  |
| pressure_average | 480 | Switch | bldg sensor 2 shift 20 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2459 |  |  |
|  |  |  |  | OFF → AV-2458 |  |  |
|  |  |  |  | Output → AV-2478 |  |  |
| pressure_average | 490 | Switch | bldg sensor 2 preload 20 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2478 |  |  |
|  |  |  |  | Output → AV-2458 |  |  |
| pressure_average | 500 | Switch | bldg sensor 2 shift 19 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2460 |  |  |
|  |  |  |  | OFF → AV-2459 |  |  |
|  |  |  |  | Output → AV-2479 |  |  |
| pressure_average | 510 | Switch | bldg sensor 2 preload 19 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2479 |  |  |
|  |  |  |  | Output → AV-2459 |  |  |
| pressure_average | 520 | Switch | bldg sensor 2 shift 18 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2461 |  |  |
|  |  |  |  | OFF → AV-2460 |  |  |
|  |  |  |  | Output → AV-2480 |  |  |
| pressure_average | 530 | Switch | bldg sensor 2 preload 18 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2480 |  |  |
|  |  |  |  | Output → AV-2460 |  |  |
| pressure_average | 540 | Switch | bldg sensor 2 shift 17 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2462 |  |  |
|  |  |  |  | OFF → AV-2461 |  |  |
|  |  |  |  | Output → AV-2481 |  |  |
| pressure_average | 550 | Switch | bldg sensor 2 preload 17 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2481 |  |  |
|  |  |  |  | Output → AV-2461 |  |  |
| pressure_average | 560 | Switch | bldg sensor 2 shift 16 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2463 |  |  |
|  |  |  |  | OFF → AV-2462 |  |  |
|  |  |  |  | Output → AV-2482 |  |  |
| pressure_average | 570 | Switch | bldg sensor 2 preload 16 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2482 |  |  |
|  |  |  |  | Output → AV-2462 |  |  |
| pressure_average | 580 | Switch | bldg sensor 2 shift 15 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2464 |  |  |
|  |  |  |  | OFF → AV-2463 |  |  |
|  |  |  |  | Output → AV-2483 |  |  |
| pressure_average | 590 | Switch | bldg sensor 2 preload 15 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2483 |  |  |
|  |  |  |  | Output → AV-2463 |  |  |
| pressure_average | 600 | Switch | bldg sensor 2 shift 14 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2465 |  |  |
|  |  |  |  | OFF → AV-2464 |  |  |
|  |  |  |  | Output → AV-2484 |  |  |
| pressure_average | 610 | Switch | bldg sensor 2 preload 14 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2484 |  |  |
|  |  |  |  | Output → AV-2464 |  |  |
| pressure_average | 620 | Switch | bldg sensor 2 shift 13 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2466 |  |  |
|  |  |  |  | OFF → AV-2465 |  |  |
|  |  |  |  | Output → AV-2485 |  |  |
| pressure_average | 630 | Switch | bldg sensor 2 preload 13 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2485 |  |  |
|  |  |  |  | Output → AV-2465 |  |  |
| pressure_average | 640 | Switch | bldg sensor 2 shift 12 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2467 |  |  |
|  |  |  |  | OFF → AV-2466 |  |  |
|  |  |  |  | Output → AV-2486 |  |  |
| pressure_average | 650 | Switch | bldg sensor 2 preload 12 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2486 |  |  |
|  |  |  |  | Output → AV-2466 |  |  |
| pressure_average | 660 | Switch | bldg sensor 2 shift 11 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2468 |  |  |
|  |  |  |  | OFF → AV-2467 |  |  |
|  |  |  |  | Output → AV-2487 |  |  |
| pressure_average | 670 | Switch | bldg sensor 2 preload 11 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2487 |  |  |
|  |  |  |  | Output → AV-2467 |  |  |
| pressure_average | 680 | Switch | bldg sensor 2 shift 10 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2469 |  |  |
|  |  |  |  | OFF → AV-2468 |  |  |
|  |  |  |  | Output → AV-2488 |  |  |
| pressure_average | 690 | Switch | bldg sensor 2 preload 10 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2488 |  |  |
|  |  |  |  | Output → AV-2468 |  |  |
| pressure_average | 700 | Switch | bldg sensor 2 shift 9 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2470 |  |  |
|  |  |  |  | OFF → AV-2469 |  |  |
|  |  |  |  | Output → AV-2489 |  |  |
| pressure_average | 710 | Switch | bldg sensor 2 preload 9 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2489 |  |  |
|  |  |  |  | Output → AV-2469 |  |  |
| pressure_average | 720 | Switch | bldg sensor 2 shift 8 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2471 |  |  |
|  |  |  |  | OFF → AV-2470 |  |  |
|  |  |  |  | Output → AV-2490 |  |  |
| pressure_average | 730 | Switch | bldg sensor 2 preload 8 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2490 |  |  |
|  |  |  |  | Output → AV-2470 |  |  |
| pressure_average | 740 | Switch | bldg sensor 2 shift 7 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2472 |  |  |
|  |  |  |  | OFF → AV-2471 |  |  |
|  |  |  |  | Output → AV-2491 |  |  |
| pressure_average | 750 | Switch | bldg sensor 2 preload 7 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2491 |  |  |
|  |  |  |  | Output → AV-2471 |  |  |
| pressure_average | 760 | Switch | bldg sensor 2 shift 6 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2473 |  |  |
|  |  |  |  | OFF → AV-2472 |  |  |
|  |  |  |  | Output → AV-2492 |  |  |
| pressure_average | 770 | Switch | bldg sensor 2 preload 6 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2492 |  |  |
|  |  |  |  | Output → AV-2472 |  |  |
| pressure_average | 780 | Switch | bldg sensor 2 shift 5 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2474 |  |  |
|  |  |  |  | OFF → AV-2473 |  |  |
|  |  |  |  | Output → AV-2493 |  |  |
| pressure_average | 790 | Switch | bldg sensor 2 preload 5 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2493 |  |  |
|  |  |  |  | Output → AV-2473 |  |  |
| pressure_average | 800 | Switch | bldg sensor 2 shift 4 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2475 |  |  |
|  |  |  |  | OFF → AV-2474 |  |  |
|  |  |  |  | Output → AV-2494 |  |  |
| pressure_average | 810 | Switch | bldg sensor 2 preload 4 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2494 |  |  |
|  |  |  |  | Output → AV-2474 |  |  |
| pressure_average | 820 | Switch | bldg sensor 2 shift 3 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2476 |  |  |
|  |  |  |  | OFF → AV-2475 |  |  |
|  |  |  |  | Output → AV-2495 |  |  |
| pressure_average | 830 | Switch | bldg sensor 2 preload 3 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2495 |  |  |
|  |  |  |  | Output → AV-2475 |  |  |
| pressure_average | 840 | Switch | bldg sensor 2 shift 2 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2477 |  |  |
|  |  |  |  | OFF → AV-2476 |  |  |
|  |  |  |  | Output → AV-2496 |  |  |
| pressure_average | 850 | Switch | bldg sensor 2 preload 2 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2496 |  |  |
|  |  |  |  | Output → AV-2476 |  |  |
| pressure_average | 860 | Switch | bldg sensor 2 shift 1 | Control → BV-2224 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2477 |  |  |
|  |  |  |  | Output → AV-2497 |  |  |
| pressure_average | 870 | Switch | bldg sensor 2 preload 1 | Control → BV-2225 |  |  |
|  |  |  |  | ON → AV-2457 |  |  |
|  |  |  |  | OFF → AV-2497 |  |  |
|  |  |  |  | Output → AV-2477 |  |  |
| pressure_average | 880 | Addition | bldg sensor 2 sum part | Input 1 → AV-2477 |  |  |
|  |  |  |  | Input 2 → AV-2476 |  |  |
|  |  |  |  | Input 3 → AV-2475 |  |  |
|  |  |  |  | Input 4 → AV-2474 |  |  |
|  |  |  |  | Input 5 → AV-2473 |  |  |
|  |  |  |  | Input 6 → AV-2472 |  |  |
|  |  |  |  | Input 7 → AV-2471 |  |  |
|  |  |  |  | Input 8 → AV-2470 |  |  |
|  |  |  |  | Input 9 → AV-2469 |  |  |
|  |  |  |  | Input 10 → AV-2468 |  |  |
|  |  |  |  | Output → AV-2498 |  |  |
| pressure_average | 890 | Addition | bldg sensor 2 sum part | Input 1 → AV-2467 |  |  |
|  |  |  |  | Input 2 → AV-2466 |  |  |
|  |  |  |  | Input 3 → AV-2465 |  |  |
|  |  |  |  | Input 4 → AV-2464 |  |  |
|  |  |  |  | Input 5 → AV-2463 |  |  |
|  |  |  |  | Input 6 → AV-2462 |  |  |
|  |  |  |  | Input 7 → AV-2461 |  |  |
|  |  |  |  | Input 8 → AV-2460 |  |  |
|  |  |  |  | Input 9 → AV-2459 |  |  |
|  |  |  |  | Input 10 → AV-2458 |  |  |
|  |  |  |  | Output → AV-2499 |  |  |
| pressure_average | 900 | Addition | bldg sensor 2 sum | Input 1 → AV-2498 |  |  |
|  |  |  |  | Input 2 → AV-2499 |  |  |
|  |  |  |  | Output → AV-2500 |  |  |
| pressure_average | 910 | Division | bldg sensor 2 average | Input → AV-2500 |  |  |
|  |  |  |  | Divisor → 20 |  |  |
|  |  |  |  | Output → AV-2501 |  |  |
| pressure_average | — | Output | Building static pressure (5-min average, highest sensor) | In → AV-2502 | | |
| pressure_average | 920 | HLL | 5.16.9.5.a / 5.16.10.4.a highest of averaged sensors | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2456 |  |  |
|  |  |  |  | Low Limit → AV-2501 |  |  |
|  |  |  |  | Output → AV-2502 |  |  |
| pressure_loop | 930 | Within | method 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2226 |  |  |
| pressure_loop | 940 | Within | method 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2227 |  |  |
| pressure_loop | 950 | Within | method 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2228 |  |  |
| pressure_loop | 960 | Within | method 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2229 |  |  |
| pressure_loop | 970 | And | 5.16.10.5 RF, supply fan proven and min OA damper open | Input 1 → BV-2228 |  |  |
|  |  |  |  | Input 2 → BV-2217 |  |  |
|  |  |  |  | Input 3 → BV-2158 |  |  |
|  |  |  |  | Output → BV-2230 |  |  |
| pressure_loop | 980 | Or | method enable | Input 1 → BV-2226 |  |  |
|  |  |  |  | Input 2 → BV-2227 |  |  |
|  |  |  |  | Input 3 → BV-2230 |  |  |
|  |  |  |  | Output → BV-2231 |  |  |
| pressure_loop | 990 | And | 5.16.8.1 / 5.16.9.6 / 5.16.10.5 loop enabled | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2231 |  |  |
|  |  |  |  | Output → BV-2232 |  |  |
| pressure_loop | 1000 | Subtraction | building pressure loop error | Input 1 → AV-2502 |  |  |
|  |  |  |  | Input 2 → AV-2393 |  |  |
|  |  |  |  | Output → AV-2503 |  |  |
| pressure_loop | 1010 | Multiplication | building pressure loop Kp*e | Input → AV-2394 |  |  |
|  |  |  |  | Multiplier → AV-2503 |  |  |
|  |  |  |  | Output → AV-2504 |  |  |
| pressure_loop | 1020 | Addition | building pressure loop bias+Kp*e | Input 1 → AV-2395 |  |  |
|  |  |  |  | Input 2 → AV-2504 |  |  |
|  |  |  |  | Output → AV-2505 |  |  |
| pressure_loop | 1030 | HLL | building pressure loop 0..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2505 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2506 |  |  |
| pressure_loop | — | Output | Building pressure loop output | In → AV-2507 | | |
| pressure_loop | 1040 | Switch | loop output (0 when disabled) | Control → BV-2232 |  |  |
|  |  |  |  | ON → AV-2506 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2507 |  |  |
| relief_damper | 1050 | Multiplication | 5.16.8.2 relief damper = loop output (closed when disabled) | Input → BV-2226 |  |  |
|  |  |  |  | Multiplier → AV-2507 |  |  |
|  |  |  |  | Output → AV-2508 |  |  |
| rf_building_pressure | 1060 | 2P-LC | 0..50 % -> 0..100 % open | Input → AV-2507 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 50 |  |  |
|  |  |  |  | Output → AV-2509 |  |  |
| rf_building_pressure | 1070 | HLL | 5.16.10.5.a exhaust damper | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2509 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2510 |  |  |
| rf_building_pressure | 1080 | Multiplication | m3 and enabled | Input → BV-2228 |  |  |
|  |  |  |  | Multiplier → BV-2232 |  |  |
|  |  |  |  | Output → AV-2511 |  |  |
| rf_building_pressure | 1090 | Multiplication | exhaust closed when disabled (5.16.10.5) | Input → AV-2510 |  |  |
|  |  |  |  | Multiplier → AV-2511 |  |  |
|  |  |  |  | Output → AV-2512 |  |  |
| rf_building_pressure | 1100 | HLL | loop 50..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2507 |  |  |
|  |  |  |  | Low Limit → 50 |  |  |
|  |  |  |  | Output → AV-2513 |  |  |
| rf_building_pressure | — | Output | Return-fan discharge static pressure setpoint | In → AV-2514 | | |
| rf_building_pressure | 1110 | HLL | 3.2.1.4.a RFDSPmin >= 2.4 Pa (0.01 in. wc) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2396 |  |  |
|  |  |  |  | Low Limit → 2.4 |  |  |
|  |  |  |  | Output → AV-2515 |  |  |
| rf_building_pressure | 1120 | 2P-LC | 5.16.10.5.b RFDSPmin @50 % .. RFDSPmax @100 % | Input → AV-2513 |  |  |
|  |  |  |  | OUT1 → AV-2515 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → AV-2397 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-2514 |  |  |
| rf_building_pressure | 1130 | And | RF DSP loop enabled | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2228 |  |  |
|  |  |  |  | Output → BV-2233 |  |  |
| rf_building_pressure | 1140 | Switch | 5.16.10.3 return fan speed holds discharge SP Ki gated | Control → BV-2233 |  |  |
|  |  |  |  | ON → AV-2399 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2516 |  |  |
| rf_building_pressure | 1150 | Subtraction | 5.16.10.3 return fan speed holds discharge SP STUP = init-50 | Input 1 → AV-2402 |  |  |
|  |  |  |  | Input 2 → 50 |  |  |
|  |  |  |  | Output → AV-2517 |  |  |
| rf_building_pressure | 1160 | PID | 5.16.10.3 return fan speed holds discharge SP PID (E = sp - pv) | Kp → AV-2398 |  |  |
|  |  |  |  | Ki → AV-2516 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-2392 |  |  |
|  |  |  |  | FB → AV-2514 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → AV-2517 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-2518 |  |  |
| rf_building_pressure | 1170 | Switch | 5.16.10.3 return fan speed holds discharge SP output (init when disabled) | Control → BV-2233 |  |  |
|  |  |  |  | ON → AV-2518 |  |  |
|  |  |  |  | OFF → AV-2402 |  |  |
|  |  |  |  | Output → AV-2519 |  |  |
| rf_airflow_tracking | 1180 | Switch | occupied fraction: Title 24 or 62.1 | Control → BV-2000 |  |  |
|  |  |  |  | ON → AV-2214 |  |  |
|  |  |  |  | OFF → AV-2202 |  |  |
|  |  |  |  | Output → AV-2520 |  |  |
| rf_airflow_tracking | 1190 | Multiplication | 5.16.11.2 S-R-DIFF* = S-R-DIFF x fraction | Input → AV-2403 |  |  |
|  |  |  |  | Multiplier → AV-2520 |  |  |
|  |  |  |  | Output → AV-2521 |  |  |
| rf_airflow_tracking | — | Output | Active differential airflow S-R-DIFF* | In → AV-2522 | | |
| rf_airflow_tracking | 1200 | Transfer | export S-R-DIFF* | Input → AV-2521 |  |  |
|  |  |  |  | Output → AV-2522 |  |  |
| rf_airflow_tracking | 1210 | Subtraction | supply - S-R-DIFF* | Input 1 → AV-401 |  |  |
|  |  |  |  | Input 2 → AV-2521 |  |  |
|  |  |  |  | Output → AV-2523 |  |  |
| rf_airflow_tracking | 1220 | HLL | 5.16.11.3 return airflow target | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2523 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2524 |  |  |
| rf_airflow_tracking | 1230 | And | tracking loop enabled | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2229 |  |  |
|  |  |  |  | Output → BV-2234 |  |  |
| rf_airflow_tracking | 1240 | Switch | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* Ki gated | Control → BV-2234 |  |  |
|  |  |  |  | ON → AV-2401 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2525 |  |  |
| rf_airflow_tracking | 1250 | Subtraction | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* STUP = init-50 | Input 1 → AV-2402 |  |  |
|  |  |  |  | Input 2 → 50 |  |  |
|  |  |  |  | Output → AV-2526 |  |  |
| rf_airflow_tracking | 1260 | PID | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* PID (E = sp - pv) | Kp → AV-2400 |  |  |
|  |  |  |  | Ki → AV-2525 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-2391 |  |  |
|  |  |  |  | FB → AV-2524 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → AV-2526 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-2527 |  |  |
| rf_airflow_tracking | 1270 | Switch | 5.16.11.3 return fan speed holds return airflow = supply - S-R-DIFF* output (init when disabled) | Control → BV-2234 |  |  |
|  |  |  |  | ON → AV-2527 |  |  |
|  |  |  |  | OFF → AV-2402 |  |  |
|  |  |  |  | Output → AV-2528 |  |  |
| rf_airflow_tracking | — | Output | Supply fan maximum speed (airflow tracking limit) | In → AV-2529 | | |
| rf_airflow_tracking | 1280 | Addition | Vrf-max + S-R-DIFF* | Input 1 → AV-2404 |  |  |
|  |  |  |  | Input 2 → AV-2521 |  |  |
|  |  |  |  | Output → AV-2530 |  |  |
| rf_airflow_tracking | 1290 | Subtraction | supply airflow limit error | Input 1 → AV-2530 |  |  |
|  |  |  |  | Input 2 → AV-401 |  |  |
|  |  |  |  | Output → AV-2531 |  |  |
| rf_airflow_tracking | 1300 | Multiplication | supply airflow limit Kp*e | Input → AV-2405 |  |  |
|  |  |  |  | Multiplier → AV-2531 |  |  |
|  |  |  |  | Output → AV-2532 |  |  |
| rf_airflow_tracking | 1310 | Addition | supply airflow limit bias+Kp*e | Input 1 → 100 |  |  |
|  |  |  |  | Input 2 → AV-2532 |  |  |
|  |  |  |  | Output → AV-2533 |  |  |
| rf_airflow_tracking | 1320 | HLL | supply airflow limit 0..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2533 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2534 |  |  |
| rf_airflow_tracking | 1330 | And | tracking active | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2229 |  |  |
|  |  |  |  | Output → BV-2235 |  |  |
| rf_airflow_tracking | 1340 | Switch | 5.16.11.4 reverse-acting P-only supply fan max speed | Control → BV-2235 |  |  |
|  |  |  |  | ON → AV-2534 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2529 |  |  |
| rf_airflow_tracking | — | Input | Supply fan speed command | Output → AV-404 | | |
| rf_airflow_tracking | — | Output | Supply fan speed command after airflow-tracking limit | In → AV-2535 | | |
| rf_airflow_tracking | 1350 | HLL | 5.16.11.4 supply fan speed = MIN(speed command, maximum speed): bind the VFD AO to this point | High Limit → AV-2529 |  |  |
|  |  |  |  | Input → AV-404 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2535 |  |  |
| rf_airflow_tracking | 1360 | And | supply and return fans proven (5.16.11.5) | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2217 |  |  |
|  |  |  |  | Input 3 → BV-2229 |  |  |
|  |  |  |  | Output → BV-2236 |  |  |
| rf_airflow_tracking | 1370 | Subtraction | 100 - return damper | Input 1 → 100 |  |  |
|  |  |  |  | Input 2 → AV-2303 |  |  |
|  |  |  |  | Output → AV-2536 |  |  |
| rf_airflow_tracking | 1380 | Multiplication | 5.16.11.5 exhaust = inverse of return damper | Input → BV-2236 |  |  |
|  |  |  |  | Multiplier → AV-2536 |  |  |
|  |  |  |  | Output → AV-2537 |  |  |
| rf_airflow_tracking | — | Output | Return fan start command | In → BV-2237 | | |
| rf_airflow_tracking | 1390 | Or | return-fan method | Input 1 → BV-2228 |  |  |
|  |  |  |  | Input 2 → BV-2229 |  |  |
|  |  |  |  | Output → BV-2238 |  |  |
| rf_airflow_tracking | 1400 | And | 5.16.10.2 / 5.16.11.1 return fan runs when supply fan proven ON | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2238 |  |  |
|  |  |  |  | Output → BV-2237 |  |  |
| rf_airflow_tracking | — | Output | Return fan speed command | In → AV-2538 | | |
| rf_airflow_tracking | 1410 | Switch | RF speed by method | Control → BV-2228 |  |  |
|  |  |  |  | ON → AV-2519 |  |  |
|  |  |  |  | OFF → AV-2528 |  |  |
|  |  |  |  | Output → AV-2539 |  |  |
| rf_airflow_tracking | 1420 | HLL | min speed floor | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2539 |  |  |
|  |  |  |  | Low Limit → AV-2402 |  |  |
|  |  |  |  | Output → AV-2540 |  |  |
| rf_airflow_tracking | 1430 | Multiplication | return fan speed (0 when off) | Input → AV-2540 |  |  |
|  |  |  |  | Multiplier → BV-2237 |  |  |
|  |  |  |  | Output → AV-2538 |  |  |
| relief_fans | 1440 | And | 5.16.9.4 relief fans enabled with supply fan proven ON | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2227 |  |  |
|  |  |  |  | Output → BV-2239 |  |  |
| relief_fans | 1450 | HLL | 5.16.9.7 signal >= minimum speed | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2507 |  |  |
|  |  |  |  | Low Limit → AV-2406 |  |  |
|  |  |  |  | Output → AV-2541 |  |  |
| relief_fans | 1460 | Multiplication | relief fan speed signal | Input → AV-2541 |  |  |
|  |  |  |  | Multiplier → BV-2239 |  |  |
|  |  |  |  | Output → AV-2542 |  |  |
| relief_fans | 1470 | Addition | minimum speed + 15 % | Input 1 → AV-2406 |  |  |
|  |  |  |  | Input 2 → AV-2410 |  |  |
|  |  |  |  | Output → AV-2543 |  |  |
| relief_fans | 1480 | Within | loop > min + 15 % (<=) | High Limit → AV-2543 |  |  |
|  |  |  |  | Input → AV-2507 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2242 |  |  |
| relief_fans | 1490 | Transfer | loop > min + 15 % | Input → BV-2242 | ✓ |  |
|  |  |  |  | Output → BV-2243 |  |  |
| relief_fans | 1500 | Within | stage < 2 (<=) | High Limit → AV-2544 |  |  |
|  |  |  |  | Input → 2 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2244 |  |  |
| relief_fans | 1510 | Transfer | stage < 2 | Input → BV-2244 | ✓ |  |
|  |  |  |  | Output → BV-2245 |  |  |
| relief_fans | 1520 | And | 5.16.9.7.b stage-up timer runs | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2243 |  |  |
|  |  |  |  | Input 3 → BV-2245 |  |  |
|  |  |  |  | Input 4 → BV-2240 | ✓ |  |
|  |  |  |  | Output → BV-2246 |  |  |
| relief_fans | 1530 | DOM | 5.16.9.7.b each 7 min start next relief fan | Delay (sec) → AV-2407 |  |  |
|  |  |  |  | Input → BV-2246 |  |  |
|  |  |  |  | Output → BV-2240 |  |  |
| relief_fans | 1540 | Within | loop < minimum speed (<=) | High Limit → AV-2507 |  |  |
|  |  |  |  | Input → AV-2406 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2247 |  |  |
| relief_fans | 1550 | Transfer | loop < minimum speed | Input → BV-2247 | ✓ |  |
|  |  |  |  | Output → BV-2248 |  |  |
| relief_fans | 1560 | Within | stage > 0 (<=) | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2249 |  |  |
| relief_fans | 1570 | Transfer | stage > 0 | Input → BV-2249 | ✓ |  |
|  |  |  |  | Output → BV-2250 |  |  |
| relief_fans | 1580 | And | 5.16.9.7.c stage-down timer runs | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2248 |  |  |
|  |  |  |  | Input 3 → BV-2250 |  |  |
|  |  |  |  | Input 4 → BV-2241 | ✓ |  |
|  |  |  |  | Output → BV-2251 |  |  |
| relief_fans | 1590 | DOM | 5.16.9.7.c each 5 min shut off lag fan | Delay (sec) → AV-2408 |  |  |
|  |  |  |  | Input → BV-2251 |  |  |
|  |  |  |  | Output → BV-2241 |  |  |
| relief_fans | 1600 | Subtraction | up - down | Input 1 → BV-2240 |  |  |
|  |  |  |  | Input 2 → BV-2241 |  |  |
|  |  |  |  | Output → AV-2545 |  |  |
| relief_fans | 1610 | Addition | stage + up - down | Input 1 → AV-2544 |  |  |
|  |  |  |  | Input 2 → AV-2545 |  |  |
|  |  |  |  | Output → AV-2546 |  |  |
| relief_fans | 1620 | HLL | stage clamp 0..2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2546 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2547 |  |  |
| relief_fans | 1630 | Switch | stage (0 when relief system disabled) | Control → BV-2239 |  |  |
|  |  |  |  | ON → AV-2547 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2544 |  |  |
| relief_fans | 1640 | Runtime | relief fan 1 runtime (h) | Input → BV-2252 |  |  |
|  |  |  |  | Output → AV-2548 |  |  |
| relief_fans | 1650 | Runtime | relief fan 2 runtime (h) | Input → BV-2253 |  |  |
|  |  |  |  | Output → AV-2549 |  |  |
| relief_fans | 1660 | Switch | Staging Runtime baseline 1 | Control → BV-2222 |  |  |
|  |  |  |  | ON → AV-2548 |  |  |
|  |  |  |  | OFF → AV-2550 |  |  |
|  |  |  |  | Output → AV-2550 |  |  |
| relief_fans | 1670 | Switch | Staging Runtime baseline 2 | Control → BV-2222 |  |  |
|  |  |  |  | ON → AV-2549 |  |  |
|  |  |  |  | OFF → AV-2551 |  |  |
|  |  |  |  | Output → AV-2551 |  |  |
| relief_fans | 1680 | Subtraction | fan 1 Staging Runtime | Input 1 → AV-2548 |  |  |
|  |  |  |  | Input 2 → AV-2550 |  |  |
|  |  |  |  | Output → AV-2552 |  |  |
| relief_fans | 1690 | Subtraction | fan 2 Staging Runtime | Input 1 → AV-2549 |  |  |
|  |  |  |  | Input 2 → AV-2551 |  |  |
|  |  |  |  | Output → AV-2553 |  |  |
| relief_fans | 1700 | Xor | exactly one on | Input 1 → BV-2252 |  |  |
|  |  |  |  | Input 2 → BV-2253 |  |  |
|  |  |  |  | Output → BV-2254 |  |  |
| relief_fans | 1710 | Transfer | both on or both off (5.1.15.3) | Input → BV-2254 | ✓ |  |
|  |  |  |  | Output → BV-2255 |  |  |
| relief_fans | 1720 | Within | fan 1 hours > fan 2 (<=) | High Limit → AV-2553 |  |  |
|  |  |  |  | Input → AV-2552 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2256 |  |  |
| relief_fans | 1730 | Transfer | fan 1 hours > fan 2 | Input → BV-2256 | ✓ |  |
|  |  |  |  | Output → BV-2257 |  |  |
| relief_fans | 1740 | And | fan 2 becomes lead | Input 1 → BV-2255 |  |  |
|  |  |  |  | Input 2 → BV-2257 |  |  |
|  |  |  |  | Output → BV-2258 |  |  |
| relief_fans | 1750 | Within | fan 2 hours > fan 1 (<=) | High Limit → AV-2552 |  |  |
|  |  |  |  | Input → AV-2553 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2259 |  |  |
| relief_fans | 1760 | Transfer | fan 2 hours > fan 1 | Input → BV-2259 | ✓ |  |
|  |  |  |  | Output → BV-2260 |  |  |
| relief_fans | 1770 | And | fan 1 becomes lead | Input 1 → BV-2255 |  |  |
|  |  |  |  | Input 2 → BV-2260 |  |  |
|  |  |  |  | Output → BV-2261 |  |  |
| relief_fans | 1780 | Latch | 5.16.9.2 / 5.1.15.3 lead/lag order (1 = fan 2 is lead) | SET → BV-2258 |  |  |
|  |  |  |  | RESET → BV-2261 |  |  |
|  |  |  |  | Output → BV-2262 |  |  |
| relief_fans | 1790 | Addition | fan 1 position in staging order | Input 1 → 1 |  |  |
|  |  |  |  | Input 2 → BV-2262 |  |  |
|  |  |  |  | Output → AV-2554 |  |  |
| relief_fans | 1800 | Subtraction | fan 2 position in staging order | Input 1 → 2 |  |  |
|  |  |  |  | Input 2 → BV-2262 |  |  |
|  |  |  |  | Output → AV-2555 |  |  |
| relief_fans | 1810 | Subtraction | posA - 0.5 | Input 1 → AV-2554 |  |  |
|  |  |  |  | Input 2 → 0.5 |  |  |
|  |  |  |  | Output → AV-2556 |  |  |
| relief_fans | 1820 | Within | stage >= fan 1 position (<=) | High Limit → AV-2556 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2263 |  |  |
| relief_fans | 1830 | Transfer | stage >= fan 1 position | Input → BV-2263 | ✓ |  |
|  |  |  |  | Output → BV-2264 |  |  |
| relief_fans | 1840 | And | fan 1 command | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2264 |  |  |
|  |  |  |  | Output → BV-2252 |  |  |
| relief_fans | 1850 | Subtraction | posB - 0.5 | Input 1 → AV-2555 |  |  |
|  |  |  |  | Input 2 → 0.5 |  |  |
|  |  |  |  | Output → AV-2557 |  |  |
| relief_fans | 1860 | Within | stage >= fan 2 position (<=) | High Limit → AV-2557 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2265 |  |  |
| relief_fans | 1870 | Transfer | stage >= fan 2 position | Input → BV-2265 | ✓ |  |
|  |  |  |  | Output → BV-2266 |  |  |
| relief_fans | 1880 | And | fan 2 command | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2266 |  |  |
|  |  |  |  | Output → BV-2253 |  |  |
| relief_fans | 1890 | Within | loop > 5 % (<=) | High Limit → AV-2411 |  |  |
|  |  |  |  | Input → AV-2507 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2267 |  |  |
| relief_fans | 1900 | Transfer | loop > 5 % | Input → BV-2267 | ✓ |  |
|  |  |  |  | Output → BV-2268 |  |  |
| relief_fans | 1910 | And | stage 0 open condition | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2268 |  |  |
|  |  |  |  | Output → BV-2269 |  |  |
| relief_fans | 1920 | Within | loop = 0 % (<=) | High Limit → AV-2507 |  |  |
|  |  |  |  | Input → 0.001 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2270 |  |  |
| relief_fans | 1930 | Transfer | loop = 0 % | Input → BV-2270 | ✓ |  |
|  |  |  |  | Output → BV-2271 |  |  |
| relief_fans | 1940 | DOM | loop at 0 % for 5 min | Delay (sec) → AV-2409 |  |  |
|  |  |  |  | Input → BV-2271 |  |  |
|  |  |  |  | Output → BV-2272 |  |  |
| relief_fans | 1950 | Latch | 5.16.9.7.a stage 0 dampers open | SET → BV-2269 |  |  |
|  |  |  |  | RESET → BV-2272 |  |  |
|  |  |  |  | Output → BV-2273 |  |  |
| relief_fans | 1960 | Within | stage >= 1 (<=) | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2274 |  |  |
| relief_fans | 1970 | Transfer | stage >= 1 | Input → BV-2274 | ✓ |  |
|  |  |  |  | Output → BV-2275 |  |  |
| relief_fans | 1980 | And | stage 0 with dampers open | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2275 | ✓ |  |
|  |  |  |  | Input 3 → BV-2273 |  |  |
|  |  |  |  | Output → BV-2276 |  |  |
| relief_fans | — | Output | Relief fan 1 start command | In → BV-2277 | | |
| relief_fans | 1990 | Transfer | relief fan 1 command out | Input → BV-2252 |  |  |
|  |  |  |  | Output → BV-2277 |  |  |
| relief_fans | 2000 | Within | stage >= 1 (<=) | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2278 |  |  |
| relief_fans | 2010 | Transfer | stage >= 1 | Input → BV-2278 | ✓ |  |
|  |  |  |  | Output → BV-2279 |  |  |
| relief_fans | 2020 | And | 5.16.9.7.b.2 dampers stay open (no common plenum) | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2223 | ✓ |  |
|  |  |  |  | Input 3 → BV-2279 |  |  |
|  |  |  |  | Output → BV-2280 |  |  |
| relief_fans | 2030 | Or | relief fan 1 damper open request | Input 1 → BV-2276 |  |  |
|  |  |  |  | Input 2 → BV-2252 |  |  |
|  |  |  |  | Input 3 → BV-2280 |  |  |
|  |  |  |  | Output → BV-2281 |  |  |
| relief_fans | — | Output | Relief fan 1 discharge damper command | In → BV-2282 | | |
| relief_fans | 2040 | Within | stage >= 1 (<=) | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2283 |  |  |
| relief_fans | 2050 | Transfer | stage >= 1 | Input → BV-2283 | ✓ |  |
|  |  |  |  | Output → BV-2284 |  |  |
| relief_fans | 2060 | And | 5.16.9.8 L2 alarm and status OFF above stage 0 | Input 1 → BV-2220 |  |  |
|  |  |  |  | Input 2 → BV-2218 | ✓ |  |
|  |  |  |  | Input 3 → BV-2284 |  |  |
|  |  |  |  | Output → BV-2285 |  |  |
| relief_fans | 2070 | And | 5.16.9.7 / 5.16.9.8 relief fan 1 discharge damper | Input 1 → BV-2281 |  |  |
|  |  |  |  | Input 2 → BV-2285 | ✓ |  |
|  |  |  |  | Input 3 → BV-2239 |  |  |
|  |  |  |  | Output → BV-2282 |  |  |
| relief_fans | — | Output | Relief fan 2 start command | In → BV-2286 | | |
| relief_fans | 2080 | Transfer | relief fan 2 command out | Input → BV-2253 |  |  |
|  |  |  |  | Output → BV-2286 |  |  |
| relief_fans | 2090 | Within | stage >= 1 (<=) | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2287 |  |  |
| relief_fans | 2100 | Transfer | stage >= 1 | Input → BV-2287 | ✓ |  |
|  |  |  |  | Output → BV-2288 |  |  |
| relief_fans | 2110 | And | 5.16.9.7.b.2 dampers stay open (no common plenum) | Input 1 → BV-2239 |  |  |
|  |  |  |  | Input 2 → BV-2223 | ✓ |  |
|  |  |  |  | Input 3 → BV-2288 |  |  |
|  |  |  |  | Output → BV-2289 |  |  |
| relief_fans | 2120 | Or | relief fan 2 damper open request | Input 1 → BV-2276 |  |  |
|  |  |  |  | Input 2 → BV-2253 |  |  |
|  |  |  |  | Input 3 → BV-2289 |  |  |
|  |  |  |  | Output → BV-2290 |  |  |
| relief_fans | — | Output | Relief fan 2 discharge damper command | In → BV-2291 | | |
| relief_fans | 2130 | Within | stage >= 1 (<=) | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-2544 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2292 |  |  |
| relief_fans | 2140 | Transfer | stage >= 1 | Input → BV-2292 | ✓ |  |
|  |  |  |  | Output → BV-2293 |  |  |
| relief_fans | 2150 | And | 5.16.9.8 L2 alarm and status OFF above stage 0 | Input 1 → BV-2221 |  |  |
|  |  |  |  | Input 2 → BV-2219 | ✓ |  |
|  |  |  |  | Input 3 → BV-2293 |  |  |
|  |  |  |  | Output → BV-2294 |  |  |
| relief_fans | 2160 | And | 5.16.9.7 / 5.16.9.8 relief fan 2 discharge damper | Input 1 → BV-2290 |  |  |
|  |  |  |  | Input 2 → BV-2294 | ✓ |  |
|  |  |  |  | Input 3 → BV-2239 |  |  |
|  |  |  |  | Output → BV-2291 |  |  |
| relief_fans | — | Output | Relief fan speed signal (all operating fans) | In → AV-2558 | | |
| relief_fans | 2170 | Or | any relief fan on | Input 1 → BV-2252 |  |  |
|  |  |  |  | Input 2 → BV-2253 |  |  |
|  |  |  |  | Output → BV-2295 |  |  |
| relief_fans | 2180 | Switch | 5.16.9.3 / 5.16.9.7 same speed signal to all operating fans | Control → BV-2295 |  |  |
|  |  |  |  | ON → AV-2542 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2558 |  |  |
| relief_fans | — | Output | Relief fan stage | In → AV-2559 | | |
| relief_fans | 2190 | Transfer | export stage | Input → AV-2544 |  |  |
|  |  |  |  | Output → AV-2559 |  |  |
| exhaust_output | — | Output | Relief / exhaust damper command | In → AV-2560 | | |
| exhaust_output | 2200 | Addition | relief/exhaust damper (method selects one term) | Input 1 → AV-2508 |  |  |
|  |  |  |  | Input 2 → AV-2512 |  |  |
|  |  |  |  | Input 3 → AV-2537 |  |  |
|  |  |  |  | Output → AV-2560 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_bp_* | window average, each method, staging timers, lead/lag |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- Building-pressure loop gain, bias, RFDSPmin/max, S-R-DIFF, Vrf-max, minimum speeds are placeholders for TAB values (3.2.1.2/.4/.5).
- Relief-fan staging is generated for exactly two fans.
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
