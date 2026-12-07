# G36 AHU supply air temperature reset (OAT limits + T&R)  (`g36_ahu_sat_reset`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: AHU supply air temperature setpoint reset (OAT-based limit plus Trim & Respond on cooling requests)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_ahu_sat_reset.zip` (+ `.spec.json`, `.points.json`)

T&R lowers SAT setpoint when zones request cooling; SATmax itself slides with outdoor air temperature.

## 0. Requirements implemented

1. Upper limit SATmax_oat = 18.3 C at OAT <= 15.6 C, falling linearly to SATmin 12.8 C at OAT >= 21.1 C.
2. T&R: SP0 = upper limit, SPmin = SATmin, SPmax = upper limit, trim +0.2 K, respond -0.3 K per request, cap 0.5 K, Td 10 min, T 2 min, I = 2.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-121 | IN (shared) | Outdoor air temperature | C | 10 |  |
| AV-319 | IN (shared) | AHU total SAT requests | # | 0 |  |
| BV-167 | IN (shared) | Supply fan proven |  | 0 |  |
| AV-366 | PAR | OATmin (Default Value - 15.6 C) | C | 15.6 |  |
| AV-367 | PAR | OATmax (Default Value - 21.1 C) | C | 21.1 |  |
| AV-368 | PAR | SATmin (Default Value - 12.8 C) | C | 12.8 |  |
| AV-369 | PAR | SATmax (at OAT <= OATmin) (Default Value - 18.3 C) | C | 18.3 |  |
| AV-372 | PAR | SPtrim (signed, per step with R<=I) [st] (Default Value - 0.2 C) | C | 0.2 |  |
| AV-373 | PAR | SPres (magnitude per excess request) [st] (Default Value - 0.3 C) | C | 0.3 |  |
| AV-374 | PAR | SPres-max (magnitude cap per step) [st] (Default Value - 0.5 C) | C | 0.5 |  |
| AV-375 | PAR | Dir (+1 respond raises SP, -1 lowers) [st] (Default Value - -1) |  | -1 |  |
| AV-376 | PAR | Td initial hold after fan on [st] (Default Value - 600 s) | s | 600 |  |
| AV-377 | PAR | T time step [st] (Default Value - 120 s) | s | 120 |  |
| AV-378 | PAR | I requests ignored [st] (Default Value - 2) |  | 2 |  |
| AV-371 | OUT | SAT upper limit from OAT | C |  |  |
| AV-379 | OUT | Supply air temperature setpoint | C |  |  |
| AV-370 | scratch | SATmax vs OAT |  |  |  |
| AV-380 | scratch | R - I |  |  |  |
| AV-381 | scratch | (R-I) x SPres |  |  |  |
| AV-382 | scratch | cap at SPres-max, floor 0 |  |  |  |
| AV-383 | scratch | signed respond amount |  |  |  |
| AV-384 | scratch | step = respond if R>I else trim |  |  |  |
| AV-385 | scratch | step x pulse |  |  |  |
| AV-386 | scratch | SP + step (self feedback) |  |  |  |
| AV-387 | scratch | clamp SPmin..SPmax |  |  |  |
| BV-172 | scratch | st_T&R active (fan on > Td) |  |  |  |
| BV-173 | scratch | st_T&R step pulse (1 scan every T) |  |  |  |
| BV-174 | scratch | timer run gate |  |  |  |
| BV-175 | scratch | R > I (requests exceed ignore) |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-150 | 15 |

## 3. Logic, step by step

1. 2P-LC(OAT: 18.3 @ 15.6, 12.8 @ 21.1) -> HLL(SATmax, x, SATmin) = upper limit.
2. T&R macro with Dir = -1 and SPmax = the upper limit point (clamp re-evaluated every scan, so SP follows the limit down).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven | Output → BV-167 | | |
| main | — | Input | Cooling SAT requests | Output → AV-319 | | |
| main | — | Input | Outdoor air temperature | Output → AV-121 | | |
| main | — | Input | OATmin (Default Value - 15.6) | Output → AV-366 | | |
| main | — | Input | OATmax (Default Value - 21.1) | Output → AV-367 | | |
| main | — | Input | SATmin (Default Value - 12.8) | Output → AV-368 | | |
| main | — | Input | SATmax (at OAT <= OATmin) (Default Value - 18.3) | Output → AV-369 | | |
| main | 10 | 2P-LC | SATmax vs OAT | Input → AV-121 |  |  |
|  |  |  |  | OUT1 → AV-369 |  |  |
|  |  |  |  | IN1 → AV-366 |  |  |
|  |  |  |  | OUT2 → AV-368 |  |  |
|  |  |  |  | IN2 → AV-367 |  |  |
|  |  |  |  | Output → AV-370 |  |  |
| main | — | Output | SAT upper limit from OAT | In → AV-371 | | |
| main | 20 | HLL | clamp SATmin..SATmax | High Limit → AV-369 |  |  |
|  |  |  |  | Input → AV-370 |  |  |
|  |  |  |  | Low Limit → AV-368 |  |  |
|  |  |  |  | Output → AV-371 |  |  |
| main | — | Input | SPtrim (signed, per step with R<=I) [st] (Default Value - 0.2) | Output → AV-372 | | |
| main | — | Input | SPres (magnitude per excess request) [st] (Default Value - 0.3) | Output → AV-373 | | |
| main | — | Input | SPres-max (magnitude cap per step) [st] (Default Value - 0.5) | Output → AV-374 | | |
| main | — | Input | Dir (+1 respond raises SP, -1 lowers) [st] (Default Value - -1) | Output → AV-375 | | |
| main | — | Input | Td initial hold after fan on [st] (Default Value - 600) | Output → AV-376 | | |
| main | — | Input | T time step [st] (Default Value - 120) | Output → AV-377 | | |
| main | — | Input | I requests ignored [st] (Default Value - 2) | Output → AV-378 | | |
| main | — | Output | Supply air temperature setpoint | In → AV-379 | | |
| main | 30 | DOM | st_T&R active (fan on > Td) | Delay (sec) → AV-376 |  |  |
|  |  |  |  | Input → BV-167 |  |  |
|  |  |  |  | Output → BV-172 |  |  |
| main | 40 | And | timer run gate | Input 1 → BV-173 | ✓ |  |
|  |  |  |  | Input 2 → BV-172 |  |  |
|  |  |  |  | Output → BV-174 |  |  |
| main | 50 | DOM | T&R step timer -> pulse | Delay (sec) → AV-377 |  |  |
|  |  |  |  | Input → BV-174 |  |  |
|  |  |  |  | Output → BV-173 |  |  |
| main | 60 | Subtraction | R - I | Input 1 → AV-319 |  |  |
|  |  |  |  | Input 2 → AV-378 |  |  |
|  |  |  |  | Output → AV-380 |  |  |
| main | 70 | Comparator | R > I (requests exceed ignore) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-380 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-175 |  |  |
| main | 80 | Multiplication | (R-I) x SPres | Input → AV-380 |  |  |
|  |  |  |  | Multiplier → AV-373 |  |  |
|  |  |  |  | Output → AV-381 |  |  |
| main | 90 | HLL | cap at SPres-max, floor 0 | High Limit → AV-374 |  |  |
|  |  |  |  | Input → AV-381 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-382 |  |  |
| main | 100 | Multiplication | signed respond amount | Input → AV-382 |  |  |
|  |  |  |  | Multiplier → AV-375 |  |  |
|  |  |  |  | Output → AV-383 |  |  |
| main | 110 | Switch | step = respond if R>I else trim | Control → BV-175 |  |  |
|  |  |  |  | ON → AV-383 |  |  |
|  |  |  |  | OFF → AV-372 |  |  |
|  |  |  |  | Output → AV-384 |  |  |
| main | 120 | Multiplication | step x pulse | Input → AV-384 |  |  |
|  |  |  |  | Multiplier → BV-173 |  |  |
|  |  |  |  | Output → AV-385 |  |  |
| main | 130 | Addition | SP + step (self feedback) | Input 1 → AV-379 |  |  |
|  |  |  |  | Input 2 → AV-385 |  |  |
|  |  |  |  | Output → AV-386 |  |  |
| main | 140 | HLL | clamp SPmin..SPmax | High Limit → AV-371 |  |  |
|  |  |  |  | Input → AV-386 |  |  |
|  |  |  |  | Low Limit → AV-368 |  |  |
|  |  |  |  | Output → AV-387 |  |  |
| main | 150 | Switch | SP = limited if active else SP0 | Control → BV-172 |  |  |
|  |  |  |  | ON → AV-387 |  |  |
|  |  |  |  | OFF → AV-371 |  |  |
|  |  |  |  | Output → AV-379 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | OAT 0 / 18 / 30 | upper limit 18.3 / 15.9 / 12.8 |
| 2 | R = 10 for > Td + T | SP = 17.8 then steps -0.5 K to 12.8 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Defaults recalled from published G36 values (65 F / 55 F, 60-70 F OAT), converted to C, NOT verified. G36's Warm-up and 'minimum SAT in humid climates' variants are not covered.
- SAT control loops (heating coil / cooling coil / economizer sequencing) are only partly covered: g36_economizer exports the cooling demand loop; the coil sequencing is left to the job.
- Validator: 15 logic blocks, 0 errors, 2 warnings (2 are the intended one-scan-lag self-feedback reads).
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
