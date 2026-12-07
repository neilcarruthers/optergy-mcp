# g36_ahub_freeze - Freeze protection stages 1-3

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.12.1-.3   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_freeze.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 42   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.16.12.1 | p.131 | Stage 1: SAT < 4.4 C for 5 min -> two HW plant requests, economizer locked out (OA damper to minimum), heating coil holds SAT >= 6 C; exit when SAT > 7 C for 5 min. |
| 5.16.12.2 | p.131 | Stage 2: SAT < 3.3 C for 5 min -> close economizer and minimum OA dampers for 1 hour (Level 3 alarm in g36_ahub_alarm); after 1 h min OA resumes and stage 1 is the previous stage; re-entry needs 5 min below 3.3 C again. |
| 5.16.12.3 | p.131 | Stage 3: freeze-stat, OR SAT < 3.3 C for 15 min, OR SAT < 1 C for 5 min -> ahu.sf_lockout (supply and return/relief fans off), OA dampers closed, CHW valve 100 % and CHW pump request, two HW requests, coil holds higher of SAT/MAT at 27 C, Level 2 alarm. |
| 5.16.12.3.a | p.131 | Temperature trips latch until the operator software reset; a freeze-stat trip follows the physical input and has no software reset. |
| 5.16.12.1-.3 (gate) | p.131 | Parameter gate_fan (default 0 = literal): 1 evaluates the stages only while the supply fan is proven ON. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-405 | IN (shared) | Supply air temperature | C | 13 | 4.6 AI: supply air temperature |
| AV-2272 | IN | Mixed air temperature | C | 15 |  |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-2111 | IN | Freeze-stat tripped (1 = tripped; physical-reset type) |  | 0 | 5.16.12.3 'if installed' |
| BV-2112 | IN | Freeze protection software reset (operator workstation) |  | 0 | 5.16.12.3.a |
| AV-2273 | PAR | Stage 1 enter: SAT below (Default Value - 4.4 C) | C | 4.4 | 5.16.12.1 (p.131) 4.4 C (40 F) |
| AV-2274 | PAR | Stage 1 enter delay (Default Value - 300 s) | s | 300 | 5.16.12.1: 5 min |
| AV-2275 | PAR | Stage 1 coil holds SAT at least (Default Value - 6 C) | C | 6 | 5.16.12.1: 6 C (42 F) |
| AV-2276 | PAR | Stage 1 exit: SAT above (Default Value - 7 C) | C | 7 | 5.16.12.1: 7 C (45 F) |
| AV-2277 | PAR | Stage 1 exit delay (Default Value - 300 s) | s | 300 | 5.16.12.1: 5 min |
| AV-2278 | PAR | Stage 2 enter: SAT below (Default Value - 3.3 C) | C | 3.3 | 5.16.12.2 3.3 C (38 F) |
| AV-2279 | PAR | Stage 2 enter delay (Default Value - 300 s) | s | 300 | 5.16.12.2: 5 min |
| AV-2280 | PAR | Stage 2 hold time (Default Value - 3600 s) | s | 3600 | 5.16.12.2: 1 hour |
| AV-2281 | PAR | Stage 3 enter (a): SAT below (Default Value - 3.3 C) | C | 3.3 | 5.16.12.3 3.3 C (38 F) |
| AV-2282 | PAR | Stage 3 enter (a) delay (Default Value - 900 s) | s | 900 | 5.16.12.3: 15 min |
| AV-2283 | PAR | Stage 3 enter (b): SAT below (Default Value - 1 C) | C | 1 | 5.16.12.3 1 C (34 F) |
| AV-2284 | PAR | Stage 3 enter (b) delay (Default Value - 300 s) | s | 300 | 5.16.12.3: 5 min |
| AV-2285 | PAR | Stage 3 coil holds higher of SAT/MAT at (Default Value - 27 C) | C | 27 | 5.16.12.3: 27 C (80 F) |
| AV-2286 | PAR | Hot-water plant requests sent in stage 1 and 3 (Default Value - 2 #) | # | 2 | 5.16.12.1/.3: two (or more) |
| AV-2287 | PAR | Stage 1 coil loop Kp (Default Value - 20 %/K) | %/K | 20 | tuning placeholder (no value in standard) |
| AV-2288 | PAR | Stage 1 coil loop Ki (Default Value - 10 %/min/K) | %/min/K | 10 | tuning placeholder |
| AV-2289 | PAR | Stage 3 coil loop Kp (Default Value - 20 %/K) | %/K | 20 | tuning placeholder |
| AV-2290 | PAR | Stage 3 coil loop Ki (Default Value - 10 %/min/K) | %/min/K | 10 | tuning placeholder |
| BV-418 | PAR (shared) | AHU has a heating coil (1 yes) |  | 1 | 5.16.2.3 'heating coil (if applicable)' |
| BV-2113 | PAR | Evaluate stages 1-2 and stage 3 temperature triggers only while fan proven ON (1/0) (Default Value - 0) |  | 0 | standard silent: 0 = literal; 1 avoids nuisance trips with the fan off |
| AV-2298 | OUT | Freeze protection heating coil command | % |  |  |
| AV-2299 | OUT | Freeze protection hot-water plant requests | # |  |  |
| BV-408 | OUT (shared) | Supply fan forced off by protection (freeze stage 3, high static etc.) |  |  | from ahu_b freeze protection (5.16.12.3) / other safeties |
| BV-2126 | OUT | Freeze stage 3 active (unit shut down) |  |  |  |
| BV-2127 | OUT | Freeze: energize CHW pump system and open cooling valve |  |  |  |
| BV-2133 | OUT | Freeze stage 2 active (OA dampers closed 1 h) |  |  |  |
| BV-2142 | OUT | Freeze stage 1 active (economizer locked out, coil holds SAT) |  |  |  |
| AV-2291 | scratch | 5.16.12.1 coil loop SAT >= 6 C Ki gated |  |  |  |
| AV-2292 | scratch | 5.16.12.1 coil loop SAT >= 6 C PID (E = sp - pv) |  |  |  |
| AV-2293 | scratch | 5.16.12.1 coil loop SAT >= 6 C output (init when disabled) |  |  |  |
| AV-2294 | scratch | higher of SAT and MAT |  |  |  |
| AV-2295 | scratch | 5.16.12.3 coil loop max(SAT,MAT) = 27 C Ki gated |  |  |  |
| AV-2296 | scratch | 5.16.12.3 coil loop max(SAT,MAT) = 27 C PID (E = sp - pv) |  |  |  |
| AV-2297 | scratch | 5.16.12.3 coil loop max(SAT,MAT) = 27 C output (init when disabled) |  |  |  |
| BV-2114 | scratch | evaluation permitted (gate_fan) |  |  |  |
| BV-2115 | scratch | Stage 3 active (temperature latch or freeze-stat) |  |  |  |
| BV-2116 | scratch | SAT < 3.3 C (<=) |  |  |  |
| BV-2117 | scratch | SAT < 3.3 C |  |  |  |
| BV-2118 | scratch | 5.16.12.3 SAT < 3.3 C (timer holds while tripped) |  |  |  |
| BV-2119 | scratch | SAT < 1 C (<=) |  |  |  |
| BV-2120 | scratch | SAT < 1 C |  |  |  |
| BV-2121 | scratch | 5.16.12.3 SAT < 1 C |  |  |  |
| BV-2122 | scratch | 5.16.12.3 SAT < 3.3 C for 15 min |  |  |  |
| BV-2123 | scratch | 5.16.12.3 SAT < 1 C for 5 min |  |  |  |
| BV-2124 | scratch | temperature trip |  |  |  |
| BV-2125 | scratch | 5.16.12.3.a temperature trip latch (software reset) |  |  |  |
| BV-2128 | scratch | Stage 2 active (1 h) |  |  |  |
| BV-2129 | scratch | SAT < 3.3 C (<=) |  |  |  |
| BV-2130 | scratch | SAT < 3.3 C |  |  |  |
| BV-2131 | scratch | 5.16.12.2 SAT < 3.3 C (timer holds in stage 2) |  |  |  |
| BV-2132 | scratch | 5.16.12.2 SAT < 3.3 C for 5 min |  |  |  |
| BV-2134 | scratch | SAT < 4.4 C (<=) |  |  |  |
| BV-2135 | scratch | SAT < 4.4 C |  |  |  |
| BV-2136 | scratch | 5.16.12.1 SAT < 4.4 C |  |  |  |
| BV-2137 | scratch | 5.16.12.1 SAT < 4.4 C for 5 min |  |  |  |
| BV-2138 | scratch | SAT > 7 C (<=) |  |  |  |
| BV-2139 | scratch | SAT > 7 C |  |  |  |
| BV-2140 | scratch | 5.16.12.1 SAT > 7 C for 5 min |  |  |  |
| BV-2141 | scratch | 5.16.12.1 stage 1 (exit when SAT > 7 C for 5 min) |  |  |  |
| BV-2143 | scratch | stage 1 coil loop enabled |  |  |  |
| BV-2144 | scratch | stage 3 coil loop enabled |  |  |  |
| BV-2145 | scratch | stage 1 or 3 |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 1 (seq 10-10) |
| stage3 | 14 (seq 20-150) |
| stage2 | 6 (seq 160-210) |
| stage1 | 21 (seq 220-420) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | Supply air temperature | Output → AV-405 | | |
| main | — | Input | Mixed air temperature | Output → AV-2272 | | |
| main | — | Input | Freeze-stat tripped (1 = tripped; physical-reset type) | Output → BV-2111 | | |
| main | — | Input | Freeze protection software reset (operator workstation) | Output → BV-2112 | | |
| main | — | Input | AHU has a heating coil (1 yes) | Output → BV-418 | | |
| main | — | Input | Stage 1 enter: SAT below (Default Value - 4.4) | Output → AV-2273 | | |
| main | — | Input | Stage 1 enter delay (Default Value - 300) | Output → AV-2274 | | |
| main | — | Input | Stage 1 coil holds SAT at least (Default Value - 6) | Output → AV-2275 | | |
| main | — | Input | Stage 1 exit: SAT above (Default Value - 7) | Output → AV-2276 | | |
| main | — | Input | Stage 1 exit delay (Default Value - 300) | Output → AV-2277 | | |
| main | — | Input | Stage 2 enter: SAT below (Default Value - 3.3) | Output → AV-2278 | | |
| main | — | Input | Stage 2 enter delay (Default Value - 300) | Output → AV-2279 | | |
| main | — | Input | Stage 2 hold time (Default Value - 3600) | Output → AV-2280 | | |
| main | — | Input | Stage 3 enter (a): SAT below (Default Value - 3.3) | Output → AV-2281 | | |
| main | — | Input | Stage 3 enter (a) delay (Default Value - 900) | Output → AV-2282 | | |
| main | — | Input | Stage 3 enter (b): SAT below (Default Value - 1) | Output → AV-2283 | | |
| main | — | Input | Stage 3 enter (b) delay (Default Value - 300) | Output → AV-2284 | | |
| main | — | Input | Stage 3 coil holds higher of SAT/MAT at (Default Value - 27) | Output → AV-2285 | | |
| main | — | Input | Hot-water plant requests sent in stage 1 and 3 (Default Value - 2) | Output → AV-2286 | | |
| main | — | Input | Evaluate stages 1-2 and stage 3 temperature triggers only while fan proven ON (1/0) (Default Value - 0) | Output → BV-2113 | | |
| main | — | Input | Stage 1 coil loop Kp (Default Value - 20) | Output → AV-2287 | | |
| main | — | Input | Stage 1 coil loop Ki (Default Value - 10) | Output → AV-2288 | | |
| main | — | Input | Stage 3 coil loop Kp (Default Value - 20) | Output → AV-2289 | | |
| main | — | Input | Stage 3 coil loop Ki (Default Value - 10) | Output → AV-2290 | | |
| main | 10 | Or | evaluation permitted (gate_fan) | Input 1 → BV-2113 | ✓ |  |
|  |  |  |  | Input 2 → BV-407 |  |  |
|  |  |  |  | Output → BV-2114 |  |  |
| stage3 | 20 | Within | SAT < 3.3 C (<=) | High Limit → AV-405 |  |  |
|  |  |  |  | Input → AV-2281 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2116 |  |  |
| stage3 | 30 | Transfer | SAT < 3.3 C | Input → BV-2116 | ✓ |  |
|  |  |  |  | Output → BV-2117 |  |  |
| stage3 | 40 | And | 5.16.12.3 SAT < 3.3 C (timer holds while tripped) | Input 1 → BV-2117 |  |  |
|  |  |  |  | Input 2 → BV-2114 |  |  |
|  |  |  |  | Input 3 → BV-2115 | ✓ |  |
|  |  |  |  | Output → BV-2118 |  |  |
| stage3 | 50 | Within | SAT < 1 C (<=) | High Limit → AV-405 |  |  |
|  |  |  |  | Input → AV-2283 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2119 |  |  |
| stage3 | 60 | Transfer | SAT < 1 C | Input → BV-2119 | ✓ |  |
|  |  |  |  | Output → BV-2120 |  |  |
| stage3 | 70 | And | 5.16.12.3 SAT < 1 C | Input 1 → BV-2120 |  |  |
|  |  |  |  | Input 2 → BV-2114 |  |  |
|  |  |  |  | Input 3 → BV-2115 | ✓ |  |
|  |  |  |  | Output → BV-2121 |  |  |
| stage3 | 80 | DOM | 5.16.12.3 SAT < 3.3 C for 15 min | Delay (sec) → AV-2282 |  |  |
|  |  |  |  | Input → BV-2118 |  |  |
|  |  |  |  | Output → BV-2122 |  |  |
| stage3 | 90 | DOM | 5.16.12.3 SAT < 1 C for 5 min | Delay (sec) → AV-2284 |  |  |
|  |  |  |  | Input → BV-2121 |  |  |
|  |  |  |  | Output → BV-2123 |  |  |
| stage3 | 100 | Or | temperature trip | Input 1 → BV-2122 |  |  |
|  |  |  |  | Input 2 → BV-2123 |  |  |
|  |  |  |  | Output → BV-2124 |  |  |
| stage3 | 110 | Latch | 5.16.12.3.a temperature trip latch (software reset) | SET → BV-2124 |  |  |
|  |  |  |  | RESET → BV-2112 |  |  |
|  |  |  |  | Output → BV-2125 |  |  |
| stage3 | — | Output | Freeze stage 3 active (unit shut down) | In → BV-2126 | | |
| stage3 | 120 | Or | 5.16.12.3 stage 3 = latch or freeze-stat (no software reset for freeze-stat) | Input 1 → BV-2125 |  |  |
|  |  |  |  | Input 2 → BV-2111 |  |  |
|  |  |  |  | Output → BV-2115 |  |  |
| stage3 | 130 | Transfer | export stage 3 | Input → BV-2115 |  |  |
|  |  |  |  | Output → BV-2126 |  |  |
| stage3 | — | Output | Supply fan forced off by protection | In → BV-408 | | |
| stage3 | 140 | Transfer | 5.16.12.3 shut down supply and return/relief fans | Input → BV-2115 |  |  |
|  |  |  |  | Output → BV-408 |  |  |
| stage3 | — | Output | Freeze: energize CHW pump system and open cooling valve | In → BV-2127 | | |
| stage3 | 150 | Transfer | 5.16.12.3 energize CHW pump system (valve 100 % in map program) | Input → BV-2115 |  |  |
|  |  |  |  | Output → BV-2127 |  |  |
| stage2 | 160 | Within | SAT < 3.3 C (<=) | High Limit → AV-405 |  |  |
|  |  |  |  | Input → AV-2278 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2129 |  |  |
| stage2 | 170 | Transfer | SAT < 3.3 C | Input → BV-2129 | ✓ |  |
|  |  |  |  | Output → BV-2130 |  |  |
| stage2 | 180 | And | 5.16.12.2 SAT < 3.3 C (timer holds in stage 2) | Input 1 → BV-2130 |  |  |
|  |  |  |  | Input 2 → BV-2114 |  |  |
|  |  |  |  | Input 3 → BV-2128 | ✓ |  |
|  |  |  |  | Output → BV-2131 |  |  |
| stage2 | 190 | DOM | 5.16.12.2 SAT < 3.3 C for 5 min | Delay (sec) → AV-2279 |  |  |
|  |  |  |  | Input → BV-2131 |  |  |
|  |  |  |  | Output → BV-2132 |  |  |
| stage2 | 200 | DOB | 5.16.12.2 hold OA closed for 1 hour | Delay (sec) → AV-2280 |  |  |
|  |  |  |  | Input → BV-2132 |  |  |
|  |  |  |  | Output → BV-2128 |  |  |
| stage2 | — | Output | Freeze stage 2 active (OA dampers closed 1 h) | In → BV-2133 | | |
| stage2 | 210 | Transfer | export stage 2 | Input → BV-2128 |  |  |
|  |  |  |  | Output → BV-2133 |  |  |
| stage1 | 220 | Within | SAT < 4.4 C (<=) | High Limit → AV-405 |  |  |
|  |  |  |  | Input → AV-2273 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2134 |  |  |
| stage1 | 230 | Transfer | SAT < 4.4 C | Input → BV-2134 | ✓ |  |
|  |  |  |  | Output → BV-2135 |  |  |
| stage1 | 240 | And | 5.16.12.1 SAT < 4.4 C | Input 1 → BV-2135 |  |  |
|  |  |  |  | Input 2 → BV-2114 |  |  |
|  |  |  |  | Output → BV-2136 |  |  |
| stage1 | 250 | DOM | 5.16.12.1 SAT < 4.4 C for 5 min | Delay (sec) → AV-2274 |  |  |
|  |  |  |  | Input → BV-2136 |  |  |
|  |  |  |  | Output → BV-2137 |  |  |
| stage1 | 260 | Within | SAT > 7 C (<=) | High Limit → AV-2276 |  |  |
|  |  |  |  | Input → AV-405 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2138 |  |  |
| stage1 | 270 | Transfer | SAT > 7 C | Input → BV-2138 | ✓ |  |
|  |  |  |  | Output → BV-2139 |  |  |
| stage1 | 280 | DOM | 5.16.12.1 SAT > 7 C for 5 min | Delay (sec) → AV-2277 |  |  |
|  |  |  |  | Input → BV-2139 |  |  |
|  |  |  |  | Output → BV-2140 |  |  |
| stage1 | 290 | Latch | 5.16.12.1 stage 1 (exit when SAT > 7 C for 5 min) | SET → BV-2137 |  |  |
|  |  |  |  | RESET → BV-2140 |  |  |
|  |  |  |  | Output → BV-2141 |  |  |
| stage1 | — | Output | Freeze stage 1 active (economizer locked out, coil holds SAT) | In → BV-2142 | | |
| stage1 | 300 | Transfer | export stage 1 | Input → BV-2141 |  |  |
|  |  |  |  | Output → BV-2142 |  |  |
| stage1 | 310 | And | stage 1 coil loop enabled | Input 1 → BV-2141 |  |  |
|  |  |  |  | Input 2 → BV-2115 | ✓ |  |
|  |  |  |  | Input 3 → BV-418 |  |  |
|  |  |  |  | Output → BV-2143 |  |  |
| stage1 | 320 | Switch | 5.16.12.1 coil loop SAT >= 6 C Ki gated | Control → BV-2143 |  |  |
|  |  |  |  | ON → AV-2288 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2291 |  |  |
| stage1 | 330 | PID | 5.16.12.1 coil loop SAT >= 6 C PID (E = sp - pv) | Kp → AV-2287 |  |  |
|  |  |  |  | Ki → AV-2291 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-405 |  |  |
|  |  |  |  | FB → AV-2275 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → -50.0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-2292 |  |  |
| stage1 | 340 | Switch | 5.16.12.1 coil loop SAT >= 6 C output (init when disabled) | Control → BV-2143 |  |  |
|  |  |  |  | ON → AV-2292 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2293 |  |  |
| stage1 | 350 | And | stage 3 coil loop enabled | Input 1 → BV-2115 |  |  |
|  |  |  |  | Input 2 → BV-418 |  |  |
|  |  |  |  | Output → BV-2144 |  |  |
| stage1 | 360 | HLL | higher of SAT and MAT | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-405 |  |  |
|  |  |  |  | Low Limit → AV-2272 |  |  |
|  |  |  |  | Output → AV-2294 |  |  |
| stage1 | 370 | Switch | 5.16.12.3 coil loop max(SAT,MAT) = 27 C Ki gated | Control → BV-2144 |  |  |
|  |  |  |  | ON → AV-2290 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2295 |  |  |
| stage1 | 380 | PID | 5.16.12.3 coil loop max(SAT,MAT) = 27 C PID (E = sp - pv) | Kp → AV-2289 |  |  |
|  |  |  |  | Ki → AV-2295 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-2294 |  |  |
|  |  |  |  | FB → AV-2285 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → -50.0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-2296 |  |  |
| stage1 | 390 | Switch | 5.16.12.3 coil loop max(SAT,MAT) = 27 C output (init when disabled) | Control → BV-2144 |  |  |
|  |  |  |  | ON → AV-2296 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2297 |  |  |
| stage1 | — | Output | Freeze protection heating coil command | In → AV-2298 | | |
| stage1 | 400 | HLL | 5.16.12.1/.3 heating coil command = larger of stage loops | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2293 |  |  |
|  |  |  |  | Low Limit → AV-2297 |  |  |
|  |  |  |  | Output → AV-2298 |  |  |
| stage1 | — | Output | Freeze protection hot-water plant requests | In → AV-2299 | | |
| stage1 | 410 | Or | stage 1 or 3 | Input 1 → BV-2141 |  |  |
|  |  |  |  | Input 2 → BV-2115 |  |  |
|  |  |  |  | Output → BV-2145 |  |  |
| stage1 | 420 | Multiplication | 5.16.12.1/.3 two or more HW plant requests | Input → AV-2286 |  |  |
|  |  |  |  | Multiplier → BV-2145 |  |  |
|  |  |  |  | Output → AV-2299 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_freeze_* | timelines agree with the stepwise reference (5 min, 15 min, 1 h, 7 C exit, latch/reset) |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- Heating-coil loop gains (Kp 20, Ki 10) are placeholders (not in the standard).
- The stage 3 'energize CHW pump system' is a signal (ahu.frz_chw) that the CHW plant program must honour.
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
