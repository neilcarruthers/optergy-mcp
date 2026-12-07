# g36_ahub_map - Damper legs of Figure 5.16.2.3, final damper and valve arbitration, commissioning overrides

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.2.3 (damper legs), 5.16.12 overrides, 5.16.15, 5.1.17.1   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_map.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 46   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.16.2.3.a/b, Figures 5.16.2.3-1..-3 | p.112-114 | Relief units: economizer MinOA-P -> MaxOA-P from X1 to X1 + 0.68(X2-X1); return damper MaxRA-P -> 0 from X1 + 0.5(X2-X1) to X2. Return-fan units: economizer fully open whenever the AHU is on; return damper MaxRA-P -> 0 from X1 to X2. X1/X2 are ahu_a's SAT-loop signal breakpoints (heating ends / cooling starts); fractions are adjustable (5.16.2.3.c). |
| 5.1.17.1 / 5.16.12.1 | p.52, 131 | Economizer disabled (high limit exceeded, OAT invalid, config error, freeze stage 1): relief units hold economizer at MinOA-P and return at MaxRA-P; return-fan units hold return at MaxRA-P. |
| 5.16.4.4.a.3.i-.ii | p.118 | Min OA control: return damper forced to 100 %, economizer forced to 0 % when commanded by g36_ahub_minoa; mc_ret_direct sets return = MaxRA-P. |
| 5.16.12.2 / 5.16.12.3 | p.131 | Freeze stage 2 or 3: economizer and minimum OA dampers 0 % (last in the chain). |
| 5.16.15.a-d | p.143 | Software switches force HW / CHW valve full open or full closed (closed wins over open); freeze protection adds heat after the forcing (safety last). |
| 5.16.12.3 | p.131 | Stage 3: CHW valve 100 %. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-411 | IN (shared) | SAT control loop signal 0-100 (Figure 5.16.2.3 x-axis; deadband = X1) | % | 30 |  |
| AV-412 | IN (shared) | Heating coil command from SAT loop (before freeze override) | % | 0 |  |
| AV-413 | IN (shared) | Cooling coil command from SAT loop (before freeze override) | % | 0 |  |
| AV-414 | IN (shared) | SAT loop signal X1: heating coil reaches 0 % (= deadband, economizer at minimum) | % | 30 | 5.16.2.3.c: representative, contractor adjusts; ahu_b starts the economizer leg here |
| AV-415 | IN (shared) | SAT loop signal X2: cooling coil starts opening (economizer/return legs finished) | % | 60 | 5.16.2.3.c: representative, contractor adjusts; ahu_b must finish its damper legs by here |
| AV-2298 | IN (shared) | Freeze protection heating coil command | % | 0 |  |
| AV-2341 | IN (shared) | Return air damper maximum position MaxRA-P | % | 0 |  |
| AV-2345 | IN (shared) | Economizer damper minimum position MinOA-P | % | 0 |  |
| AV-2348 | IN (shared) | Economizer damper maximum position MaxOA-P | % | 0 |  |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-2105 | IN (shared) | Economizer high-limit conditions exceeded (5.1.17) |  | 0 |  |
| BV-2110 | IN (shared) | AHU OAT sensor valid (5.1.5.1) |  | 0 |  |
| BV-2126 | IN (shared) | Freeze stage 3 active (unit shut down) |  | 0 |  |
| BV-2133 | IN (shared) | Freeze stage 2 active (OA dampers closed 1 h) |  | 0 |  |
| BV-2142 | IN (shared) | Freeze stage 1 active (economizer locked out, coil holds SAT) |  | 0 |  |
| BV-2158 | IN (shared) | Minimum OA damper open command |  | 0 |  |
| BV-2182 | IN (shared) | Min OA control: close economizer damper |  | 0 |  |
| BV-2196 | IN (shared) | Return damper forced fully open (min OA control sequence) |  | 0 |  |
| BV-2198 | IN (shared) | Return damper directly controlled to MaxRA-P |  | 0 |  |
| BV-2202 | IN | Commissioning: force HW valve full open |  | 0 | 5.16.15.a |
| BV-2203 | IN | Commissioning: force HW valve full closed |  | 0 | 5.16.15.b |
| BV-2204 | IN | Commissioning: force CHW valve full open |  | 0 | 5.16.15.c |
| BV-2205 | IN | Commissioning: force CHW valve full closed |  | 0 | 5.16.15.d |
| AV-2000 | PAR (shared) | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) |  | 2 | 5.16.3 selection; 3.2.1.3 |
| AV-2300 | PAR (shared) | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) |  | 1 |  |
| AV-2351 | PAR | Relief units: economizer leg ends at X1 + frac x (X2-X1) (Default Value - 0.68) |  | 0.68 | 5.16.2.3.c representative; 0.68 read from Figure 5.16.2.3-1 geometry |
| AV-2352 | PAR | Relief units: return-damper leg starts at X1 + frac x (X2-X1) (Default Value - 0.5) |  | 0.5 | 5.16.2.3.c representative; Figure 5.16.2.3-1 (return falls over the second half) |
| AV-2353 | PAR | Return-fan units: return-damper leg starts at X1 + frac x (X2-X1) (Default Value - 0.0) |  | 0.0 | 5.16.2.3.c representative; Figures 5.16.2.3-2/-3 (falls across X1..X2) |
| AV-2354 | PAR | Division guard (Default Value - 1) |  | 1 | implementation: span >= 1 % |
| BV-418 | PAR (shared) | AHU has a heating coil (1 yes) |  | 1 | 5.16.2.3 'heating coil (if applicable)' |
| BV-2201 | PAR | AHU has a chilled-water cooling coil (1 yes) (Default Value - 1) |  | 1 |  |
| AV-2303 | OUT (shared) | Return air damper position (commanded) | % |  |  |
| AV-2304 | OUT (shared) | Economizer OA damper position (commanded) | % |  |  |
| AV-2378 | OUT | Minimum OA damper command | % |  |  |
| AV-2382 | OUT | Heating coil (HW) valve command | % |  |  |
| AV-2385 | OUT | Cooling coil (CHW) valve command | % |  |  |
| AV-2355 | scratch | X2 - X1 |  |  |  |
| AV-2356 | scratch | span guard |  |  |  |
| AV-2357 | scratch | frac x span |  |  |  |
| AV-2358 | scratch | economizer leg end (relief) |  |  |  |
| AV-2359 | scratch | X1 + 0.01 |  |  |  |
| AV-2360 | scratch | economizer leg end guard (> X1) |  |  |  |
| AV-2361 | scratch | return leg start fraction |  |  |  |
| AV-2362 | scratch | frac x span |  |  |  |
| AV-2363 | scratch | return leg start |  |  |  |
| AV-2364 | scratch | X2 - 0.01 |  |  |  |
| AV-2365 | scratch | return leg start guard (< X2) |  |  |  |
| AV-2366 | scratch | economizer leg MinOA-P @X1 .. MaxOA-P @end |  |  |  |
| AV-2367 | scratch | 5.16.2.3.b economizer damper (relief units) |  |  |  |
| AV-2368 | scratch | 5.16.2.3.a economizer open fully whenever AHU on (return-fan units) |  |  |  |
| AV-2369 | scratch | economizer damper by unit type |  |  |  |
| AV-2370 | scratch | return leg MaxRA-P .. 0 % @X2 |  |  |  |
| AV-2371 | scratch | return damper leg limited by MaxRA-P |  |  |  |
| AV-2372 | scratch | disabled: minimum (return-fan units keep 5.16.2.3.a leg unless freeze stage 1 overrides to minimum) |  |  |  |
| AV-2373 | scratch | economizer gate |  |  |  |
| AV-2374 | scratch | return damper gate |  |  |  |
| AV-2375 | scratch | 5.16.4.4.a.3.ii economizer damper closed by min OA control |  |  |  |
| AV-2376 | scratch | return = MaxRA-P when directly controlled |  |  |  |
| AV-2377 | scratch | 5.16.4.4.a.3.i return damper fully open |  |  |  |
| AV-2379 | scratch | open = 100 % |  |  |  |
| AV-2380 | scratch | force HW full open |  |  |  |
| AV-2381 | scratch | force HW full closed |  |  |  |
| AV-2383 | scratch | forced/loop x coil present |  |  |  |
| AV-2384 | scratch | freeze heating adds |  |  |  |
| AV-2386 | scratch | force CHW full open |  |  |  |
| AV-2387 | scratch | force CHW full closed |  |  |  |
| AV-2388 | scratch | stage 3: open cooling-coil valve 100 % |  |  |  |
| BV-2206 | scratch | unit has return fan (5.16.2.3.a) == 3 |  |  |  |
| BV-2207 | scratch | unit has return fan (5.16.2.3.a) == 4 |  |  |  |
| BV-2208 | scratch | unit has return fan (5.16.2.3.a) |  |  |  |
| BV-2209 | scratch | economizer disabled: high limit, OAT invalid, freeze stage 1 |  |  |  |
| BV-2210 | scratch | return-fan unit, not freeze stage 1 |  |  |  |
| BV-2211 | scratch | freeze stage 2 or 3: close OA dampers |  |  |  |
| BV-2212 | scratch | separate damper == 1 |  |  |  |
| BV-2213 | scratch | separate damper == 2 |  |  |  |
| BV-2214 | scratch | separate damper |  |  |  |
| BV-2215 | scratch | open when separate damper |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 3 (seq 10-30) |
| damper_legs | 25 (seq 40-280) |
| outputs | 18 (seq 290-460) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | SAT control loop signal 0-100 (Figure 5.16.2.3 x-axis; deadband = X1) | Output → AV-411 | | |
| main | — | Input | SAT loop signal X1: heating coil reaches 0 % (= deadband, economizer at minimum) | Output → AV-414 | | |
| main | — | Input | SAT loop signal X2: cooling coil starts opening (economizer/return legs finished) | Output → AV-415 | | |
| main | — | Input | Heating coil command from SAT loop (before freeze override) | Output → AV-412 | | |
| main | — | Input | Cooling coil command from SAT loop (before freeze override) | Output → AV-413 | | |
| main | — | Input | AHU has a heating coil (1 yes) | Output → BV-418 | | |
| main | — | Input | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) | Output → AV-2300 | | |
| main | — | Input | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) | Output → AV-2000 | | |
| main | — | Input | AHU has a chilled-water cooling coil (1 yes) (Default Value - 1) | Output → BV-2201 | | |
| main | — | Input | Relief units: economizer leg ends at X1 + frac x (X2-X1) (Default Value - 0.68) | Output → AV-2351 | | |
| main | — | Input | Relief units: return-damper leg starts at X1 + frac x (X2-X1) (Default Value - 0.5) | Output → AV-2352 | | |
| main | — | Input | Return-fan units: return-damper leg starts at X1 + frac x (X2-X1) (Default Value - 0.0) | Output → AV-2353 | | |
| main | — | Input | Economizer high-limit conditions exceeded (5.1.17) | Output → BV-2105 | | |
| main | — | Input | AHU OAT sensor valid (5.1.5.1) | Output → BV-2110 | | |
| main | — | Input | Freeze stage 1 active | Output → BV-2142 | | |
| main | — | Input | Freeze stage 2 active | Output → BV-2133 | | |
| main | — | Input | Freeze stage 3 active | Output → BV-2126 | | |
| main | — | Input | Freeze protection heating coil command | Output → AV-2298 | | |
| main | — | Input | Min OA control: close economizer damper | Output → BV-2182 | | |
| main | — | Input | Return damper forced fully open | Output → BV-2196 | | |
| main | — | Input | Return damper directly controlled to MaxRA-P | Output → BV-2198 | | |
| main | — | Input | Return air damper maximum position MaxRA-P | Output → AV-2341 | | |
| main | — | Input | Economizer damper minimum position MinOA-P | Output → AV-2345 | | |
| main | — | Input | Economizer damper maximum position MaxOA-P | Output → AV-2348 | | |
| main | — | Input | Minimum OA damper open command | Output → BV-2158 | | |
| main | — | Input | Commissioning: force HW valve full open | Output → BV-2202 | | |
| main | — | Input | Commissioning: force HW valve full closed | Output → BV-2203 | | |
| main | — | Input | Commissioning: force CHW valve full open | Output → BV-2204 | | |
| main | — | Input | Commissioning: force CHW valve full closed | Output → BV-2205 | | |
| main | — | Input | Division guard (Default Value - 1) | Output → AV-2354 | | |
| main | 10 | Within | unit has return fan (5.16.2.3.a) == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2206 |  |  |
| main | 20 | Within | unit has return fan (5.16.2.3.a) == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2207 |  |  |
| main | 30 | Or | unit has return fan (5.16.2.3.a) | Input 1 → BV-2206 |  |  |
|  |  |  |  | Input 2 → BV-2207 |  |  |
|  |  |  |  | Output → BV-2208 |  |  |
| damper_legs | 40 | Subtraction | X2 - X1 | Input 1 → AV-415 |  |  |
|  |  |  |  | Input 2 → AV-414 |  |  |
|  |  |  |  | Output → AV-2355 |  |  |
| damper_legs | 50 | HLL | span guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2355 |  |  |
|  |  |  |  | Low Limit → AV-2354 |  |  |
|  |  |  |  | Output → AV-2356 |  |  |
| damper_legs | 60 | Multiplication | frac x span | Input → AV-2351 |  |  |
|  |  |  |  | Multiplier → AV-2356 |  |  |
|  |  |  |  | Output → AV-2357 |  |  |
| damper_legs | 70 | Addition | economizer leg end (relief) | Input 1 → AV-414 |  |  |
|  |  |  |  | Input 2 → AV-2357 |  |  |
|  |  |  |  | Output → AV-2358 |  |  |
| damper_legs | 80 | Addition | X1 + 0.01 | Input 1 → AV-414 |  |  |
|  |  |  |  | Input 2 → 0.01 |  |  |
|  |  |  |  | Output → AV-2359 |  |  |
| damper_legs | 90 | HLL | economizer leg end guard (> X1) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2358 |  |  |
|  |  |  |  | Low Limit → AV-2359 |  |  |
|  |  |  |  | Output → AV-2360 |  |  |
| damper_legs | 100 | Switch | return leg start fraction | Control → BV-2208 |  |  |
|  |  |  |  | ON → AV-2353 |  |  |
|  |  |  |  | OFF → AV-2352 |  |  |
|  |  |  |  | Output → AV-2361 |  |  |
| damper_legs | 110 | Multiplication | frac x span | Input → AV-2361 |  |  |
|  |  |  |  | Multiplier → AV-2356 |  |  |
|  |  |  |  | Output → AV-2362 |  |  |
| damper_legs | 120 | Addition | return leg start | Input 1 → AV-414 |  |  |
|  |  |  |  | Input 2 → AV-2362 |  |  |
|  |  |  |  | Output → AV-2363 |  |  |
| damper_legs | 130 | Subtraction | X2 - 0.01 | Input 1 → AV-415 |  |  |
|  |  |  |  | Input 2 → 0.01 |  |  |
|  |  |  |  | Output → AV-2364 |  |  |
| damper_legs | 140 | HLL | return leg start guard (< X2) | High Limit → AV-2364 |  |  |
|  |  |  |  | Input → AV-2363 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2365 |  |  |
| damper_legs | 150 | 2P-LC | economizer leg MinOA-P @X1 .. MaxOA-P @end | Input → AV-411 |  |  |
|  |  |  |  | OUT1 → AV-2345 |  |  |
|  |  |  |  | IN1 → AV-414 |  |  |
|  |  |  |  | OUT2 → AV-2348 |  |  |
|  |  |  |  | IN2 → AV-2360 |  |  |
|  |  |  |  | Output → AV-2366 |  |  |
| damper_legs | 160 | HLL | 5.16.2.3.b economizer damper (relief units) | High Limit → AV-2348 |  |  |
|  |  |  |  | Input → AV-2366 |  |  |
|  |  |  |  | Low Limit → AV-2345 |  |  |
|  |  |  |  | Output → AV-2367 |  |  |
| damper_legs | 170 | Multiplication | 5.16.2.3.a economizer open fully whenever AHU on (return-fan units) | Input → BV-407 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-2368 |  |  |
| damper_legs | 180 | Switch | economizer damper by unit type | Control → BV-2208 |  |  |
|  |  |  |  | ON → AV-2368 |  |  |
|  |  |  |  | OFF → AV-2367 |  |  |
|  |  |  |  | Output → AV-2369 |  |  |
| damper_legs | 190 | 2P-LC | return leg MaxRA-P .. 0 % @X2 | Input → AV-411 |  |  |
|  |  |  |  | OUT1 → AV-2341 |  |  |
|  |  |  |  | IN1 → AV-2365 |  |  |
|  |  |  |  | OUT2 → 0 |  |  |
|  |  |  |  | IN2 → AV-415 |  |  |
|  |  |  |  | Output → AV-2370 |  |  |
| damper_legs | 200 | HLL | return damper leg limited by MaxRA-P | High Limit → AV-2341 |  |  |
|  |  |  |  | Input → AV-2370 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2371 |  |  |
| damper_legs | 210 | Or | economizer disabled: high limit, OAT invalid, freeze stage 1 | Input 1 → BV-2105 |  |  |
|  |  |  |  | Input 2 → BV-2110 | ✓ |  |
|  |  |  |  | Input 3 → BV-2142 |  |  |
|  |  |  |  | Output → BV-2209 |  |  |
| damper_legs | 220 | And | return-fan unit, not freeze stage 1 | Input 1 → BV-2208 |  |  |
|  |  |  |  | Input 2 → BV-2142 | ✓ |  |
|  |  |  |  | Output → BV-2210 |  |  |
| damper_legs | 230 | Switch | disabled: minimum (return-fan units keep 5.16.2.3.a leg unless freeze stage 1 overrides to minimum) | Control → BV-2210 |  |  |
|  |  |  |  | ON → AV-2368 |  |  |
|  |  |  |  | OFF → AV-2345 |  |  |
|  |  |  |  | Output → AV-2372 |  |  |
| damper_legs | 240 | Switch | economizer gate | Control → BV-2209 |  |  |
|  |  |  |  | ON → AV-2372 |  |  |
|  |  |  |  | OFF → AV-2369 |  |  |
|  |  |  |  | Output → AV-2373 |  |  |
| damper_legs | 250 | Switch | return damper gate | Control → BV-2209 |  |  |
|  |  |  |  | ON → AV-2341 |  |  |
|  |  |  |  | OFF → AV-2371 |  |  |
|  |  |  |  | Output → AV-2374 |  |  |
| damper_legs | 260 | Switch | 5.16.4.4.a.3.ii economizer damper closed by min OA control | Control → BV-2182 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2373 |  |  |
|  |  |  |  | Output → AV-2375 |  |  |
| damper_legs | 270 | Switch | return = MaxRA-P when directly controlled | Control → BV-2198 |  |  |
|  |  |  |  | ON → AV-2341 |  |  |
|  |  |  |  | OFF → AV-2374 |  |  |
|  |  |  |  | Output → AV-2376 |  |  |
| damper_legs | 280 | Switch | 5.16.4.4.a.3.i return damper fully open | Control → BV-2196 |  |  |
|  |  |  |  | ON → 100 |  |  |
|  |  |  |  | OFF → AV-2376 |  |  |
|  |  |  |  | Output → AV-2377 |  |  |
| outputs | 290 | Or | freeze stage 2 or 3: close OA dampers | Input 1 → BV-2133 |  |  |
|  |  |  |  | Input 2 → BV-2126 |  |  |
|  |  |  |  | Output → BV-2211 |  |  |
| outputs | — | Output | Economizer OA damper command | In → AV-2304 | | |
| outputs | 300 | Switch | 5.16.12.2/.3 economizer damper closed (LAST) | Control → BV-2211 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2375 |  |  |
|  |  |  |  | Output → AV-2304 |  |  |
| outputs | — | Output | Minimum OA damper command | In → AV-2378 | | |
| outputs | 310 | Within | separate damper == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2000 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2212 |  |  |
| outputs | 320 | Within | separate damper == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2000 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2213 |  |  |
| outputs | 330 | Or | separate damper | Input 1 → BV-2212 |  |  |
|  |  |  |  | Input 2 → BV-2213 |  |  |
|  |  |  |  | Output → BV-2214 |  |  |
| outputs | 340 | And | open when separate damper | Input 1 → BV-2158 |  |  |
|  |  |  |  | Input 2 → BV-2214 |  |  |
|  |  |  |  | Output → BV-2215 |  |  |
| outputs | 350 | Multiplication | open = 100 % | Input → BV-2215 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-2379 |  |  |
| outputs | 360 | Switch | 5.16.4.3/5.16.5.3 + 5.16.12.2/.3 min OA damper (LAST) | Control → BV-2211 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2379 |  |  |
|  |  |  |  | Output → AV-2378 |  |  |
| outputs | — | Output | Return air damper command | In → AV-2303 | | |
| outputs | 370 | Transfer | return air damper command | Input → AV-2377 |  |  |
|  |  |  |  | Output → AV-2303 |  |  |
| outputs | 380 | Switch | force HW full open | Control → BV-2202 |  |  |
|  |  |  |  | ON → 100 |  |  |
|  |  |  |  | OFF → AV-412 |  |  |
|  |  |  |  | Output → AV-2380 |  |  |
| outputs | 390 | Switch | force HW full closed | Control → BV-2203 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2380 |  |  |
|  |  |  |  | Output → AV-2381 |  |  |
| outputs | — | Output | Heating coil (HW) valve command | In → AV-2382 | | |
| outputs | 400 | Multiplication | forced/loop x coil present | Input → AV-2381 |  |  |
|  |  |  |  | Multiplier → BV-418 |  |  |
|  |  |  |  | Output → AV-2383 |  |  |
| outputs | 410 | HLL | freeze heating adds | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2383 |  |  |
|  |  |  |  | Low Limit → AV-2298 |  |  |
|  |  |  |  | Output → AV-2384 |  |  |
| outputs | 420 | Multiplication | 5.16.15.a/b + 5.16.12.1/.3 HW valve | Input → AV-2384 |  |  |
|  |  |  |  | Multiplier → BV-418 |  |  |
|  |  |  |  | Output → AV-2382 |  |  |
| outputs | — | Output | Cooling coil (CHW) valve command | In → AV-2385 | | |
| outputs | 430 | Switch | force CHW full open | Control → BV-2204 |  |  |
|  |  |  |  | ON → 100 |  |  |
|  |  |  |  | OFF → AV-413 |  |  |
|  |  |  |  | Output → AV-2386 |  |  |
| outputs | 440 | Switch | force CHW full closed | Control → BV-2205 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2386 |  |  |
|  |  |  |  | Output → AV-2387 |  |  |
| outputs | 450 | Switch | stage 3: open cooling-coil valve 100 % | Control → BV-2126 |  |  |
|  |  |  |  | ON → 100 |  |  |
|  |  |  |  | OFF → AV-2387 |  |  |
|  |  |  |  | Output → AV-2388 |  |  |
| outputs | 460 | Multiplication | 5.16.15.c/d + 5.16.12.3 CHW valve (LAST) | Input → AV-2388 |  |  |
|  |  |  |  | Multiplier → BV-2201 |  |  |
|  |  |  |  | Output → AV-2385 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_map_* | legs, overrides and arbitration |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- Breakpoint fractions 0.68 / 0.5 / 0 are read from the geometry of Figures 5.16.2.3-1..-3; the standard says they are representative and contractor-adjusted.
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
