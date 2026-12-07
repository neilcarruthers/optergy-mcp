# G36 CHW plant reset (pump DP + supply temp), simplified  (`g36_chw_plant_reset`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: CHW plant reset (simplified): loop DP setpoint reset and CHW supply temperature reset by Trim & Respond, plus a pump speed loop  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_chw_plant_reset.zip` (+ `.spec.json`, `.points.json`)

Two T&R instances (DP and supply temperature) plus a PID pump speed loop.

## 0. Requirements implemented

1. DP SP: SP0 80, 30..150 kPa, trim -2, respond +3/request, cap 6, Td 15 min, T 5 min, I 2.
2. CHWST SP: SP0 6.5 C, 5.5..9 C, trim +0.1 K, respond -0.2 K/request (cap 0.4), Td 15 min, T 5 min, I 2.
3. Pump PID holds DP at the DP SP; min 30 %; zero when pump not proven.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-466 | IN | Valve/DP requests from AHUs | # | 0 |  |
| AV-467 | IN | Supply temp requests from AHUs | # | 0 |  |
| AV-468 | IN | Loop differential pressure | kPa | 0 |  |
| BV-205 | IN | Lead pump proven |  | 0 |  |
| AV-469 | PAR | SP0 initial setpoint [dp] (Default Value - 80 kPa) | kPa | 80 |  |
| AV-470 | PAR | SPmin [dp] (Default Value - 30 kPa) | kPa | 30 |  |
| AV-471 | PAR | SPmax [dp] (Default Value - 150 kPa) | kPa | 150 |  |
| AV-472 | PAR | SPtrim (signed, per step with R<=I) [dp] (Default Value - -2 kPa) | kPa | -2 |  |
| AV-473 | PAR | SPres (magnitude per excess request) [dp] (Default Value - 3 kPa) | kPa | 3 |  |
| AV-474 | PAR | SPres-max (magnitude cap per step) [dp] (Default Value - 6 kPa) | kPa | 6 |  |
| AV-475 | PAR | Dir (+1 respond raises SP, -1 lowers) [dp] (Default Value - 1) |  | 1 |  |
| AV-476 | PAR | Td initial hold after fan on [dp] (Default Value - 900 s) | s | 900 |  |
| AV-477 | PAR | T time step [dp] (Default Value - 300 s) | s | 300 |  |
| AV-478 | PAR | I requests ignored [dp] (Default Value - 2) |  | 2 |  |
| AV-488 | PAR | Pump speed Kp (Default Value - 0.5 units/kPa) | units/kPa | 0.5 |  |
| AV-489 | PAR | Pump speed Ki (Default Value - 1 units/min/kPa) | units/min/kPa | 1 |  |
| AV-490 | PAR | Pump min speed (Default Value - 30 %) | % | 30 |  |
| AV-496 | PAR | SP0 initial setpoint [st] (Default Value - 6.5 C) | C | 6.5 |  |
| AV-497 | PAR | SPmin [st] (Default Value - 5.5 C) | C | 5.5 |  |
| AV-498 | PAR | SPmax [st] (Default Value - 9 C) | C | 9 |  |
| AV-499 | PAR | SPtrim (signed, per step with R<=I) [st] (Default Value - 0.1 C) | C | 0.1 |  |
| AV-500 | PAR | SPres (magnitude per excess request) [st] (Default Value - 0.2 C) | C | 0.2 |  |
| AV-501 | PAR | SPres-max (magnitude cap per step) [st] (Default Value - 0.4 C) | C | 0.4 |  |
| AV-502 | PAR | Dir (+1 respond raises SP, -1 lowers) [st] (Default Value - -1) |  | -1 |  |
| AV-503 | PAR | Td initial hold after fan on [st] (Default Value - 900 s) | s | 900 |  |
| AV-504 | PAR | T time step [st] (Default Value - 300 s) | s | 300 |  |
| AV-505 | PAR | I requests ignored [st] (Default Value - 2) |  | 2 |  |
| AV-479 | OUT | Loop DP setpoint | kPa |  |  |
| AV-495 | OUT | Pump speed command | % |  |  |
| AV-506 | OUT | CHW supply temp setpoint | C |  |  |
| AV-480 | scratch | R - I |  |  |  |
| AV-481 | scratch | (R-I) x SPres |  |  |  |
| AV-482 | scratch | cap at SPres-max, floor 0 |  |  |  |
| AV-483 | scratch | signed respond amount |  |  |  |
| AV-484 | scratch | step = respond if R>I else trim |  |  |  |
| AV-485 | scratch | step x pulse |  |  |  |
| AV-486 | scratch | SP + step (self feedback) |  |  |  |
| AV-487 | scratch | clamp SPmin..SPmax |  |  |  |
| AV-491 | scratch | Switch 140 |  |  |  |
| AV-492 | scratch | pump PID (E = DPsp - DP) |  |  |  |
| AV-493 | scratch | 2P-LC 160 |  |  |  |
| AV-494 | scratch | HLL 170 |  |  |  |
| AV-507 | scratch | R - I |  |  |  |
| AV-508 | scratch | (R-I) x SPres |  |  |  |
| AV-509 | scratch | cap at SPres-max, floor 0 |  |  |  |
| AV-510 | scratch | signed respond amount |  |  |  |
| AV-511 | scratch | step = respond if R>I else trim |  |  |  |
| AV-512 | scratch | step x pulse |  |  |  |
| AV-513 | scratch | SP + step (self feedback) |  |  |  |
| AV-514 | scratch | clamp SPmin..SPmax |  |  |  |
| BV-206 | scratch | dp_T&R active (fan on > Td) |  |  |  |
| BV-207 | scratch | dp_T&R step pulse (1 scan every T) |  |  |  |
| BV-208 | scratch | timer run gate |  |  |  |
| BV-209 | scratch | R > I (requests exceed ignore) |  |  |  |
| BV-210 | scratch | st_T&R active (fan on > Td) |  |  |  |
| BV-211 | scratch | st_T&R step pulse (1 scan every T) |  |  |  |
| BV-212 | scratch | timer run gate |  |  |  |
| BV-213 | scratch | R > I (requests exceed ignore) |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-130 | 13 |
| pump_loop | 140-180 | 5 |
| temp_reset | 190-310 | 13 |

## 3. Logic, step by step

1. Two copies of the T&R macro (see g36_trim_respond); pump PID(SP = DP, FB = DPsp).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Lead pump proven | Output → BV-205 | | |
| main | — | Input | Valve/DP requests from AHUs | Output → AV-466 | | |
| main | — | Input | Supply temp requests from AHUs | Output → AV-467 | | |
| main | — | Input | Loop differential pressure | Output → AV-468 | | |
| main | — | Input | SP0 initial setpoint [dp] (Default Value - 80) | Output → AV-469 | | |
| main | — | Input | SPmin [dp] (Default Value - 30) | Output → AV-470 | | |
| main | — | Input | SPmax [dp] (Default Value - 150) | Output → AV-471 | | |
| main | — | Input | SPtrim (signed, per step with R<=I) [dp] (Default Value - -2) | Output → AV-472 | | |
| main | — | Input | SPres (magnitude per excess request) [dp] (Default Value - 3) | Output → AV-473 | | |
| main | — | Input | SPres-max (magnitude cap per step) [dp] (Default Value - 6) | Output → AV-474 | | |
| main | — | Input | Dir (+1 respond raises SP, -1 lowers) [dp] (Default Value - 1) | Output → AV-475 | | |
| main | — | Input | Td initial hold after fan on [dp] (Default Value - 900) | Output → AV-476 | | |
| main | — | Input | T time step [dp] (Default Value - 300) | Output → AV-477 | | |
| main | — | Input | I requests ignored [dp] (Default Value - 2) | Output → AV-478 | | |
| main | — | Output | Loop DP setpoint | In → AV-479 | | |
| main | 10 | DOM | dp_T&R active (fan on > Td) | Delay (sec) → AV-476 |  |  |
|  |  |  |  | Input → BV-205 |  |  |
|  |  |  |  | Output → BV-206 |  |  |
| main | 20 | And | timer run gate | Input 1 → BV-207 | ✓ |  |
|  |  |  |  | Input 2 → BV-206 |  |  |
|  |  |  |  | Output → BV-208 |  |  |
| main | 30 | DOM | T&R step timer -> pulse | Delay (sec) → AV-477 |  |  |
|  |  |  |  | Input → BV-208 |  |  |
|  |  |  |  | Output → BV-207 |  |  |
| main | 40 | Subtraction | R - I | Input 1 → AV-466 |  |  |
|  |  |  |  | Input 2 → AV-478 |  |  |
|  |  |  |  | Output → AV-480 |  |  |
| main | 50 | Comparator | R > I (requests exceed ignore) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-480 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-209 |  |  |
| main | 60 | Multiplication | (R-I) x SPres | Input → AV-480 |  |  |
|  |  |  |  | Multiplier → AV-473 |  |  |
|  |  |  |  | Output → AV-481 |  |  |
| main | 70 | HLL | cap at SPres-max, floor 0 | High Limit → AV-474 |  |  |
|  |  |  |  | Input → AV-481 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-482 |  |  |
| main | 80 | Multiplication | signed respond amount | Input → AV-482 |  |  |
|  |  |  |  | Multiplier → AV-475 |  |  |
|  |  |  |  | Output → AV-483 |  |  |
| main | 90 | Switch | step = respond if R>I else trim | Control → BV-209 |  |  |
|  |  |  |  | ON → AV-483 |  |  |
|  |  |  |  | OFF → AV-472 |  |  |
|  |  |  |  | Output → AV-484 |  |  |
| main | 100 | Multiplication | step x pulse | Input → AV-484 |  |  |
|  |  |  |  | Multiplier → BV-207 |  |  |
|  |  |  |  | Output → AV-485 |  |  |
| main | 110 | Addition | SP + step (self feedback) | Input 1 → AV-479 |  |  |
|  |  |  |  | Input 2 → AV-485 |  |  |
|  |  |  |  | Output → AV-486 |  |  |
| main | 120 | HLL | clamp SPmin..SPmax | High Limit → AV-471 |  |  |
|  |  |  |  | Input → AV-486 |  |  |
|  |  |  |  | Low Limit → AV-470 |  |  |
|  |  |  |  | Output → AV-487 |  |  |
| main | 130 | Switch | SP = limited if active else SP0 | Control → BV-206 |  |  |
|  |  |  |  | ON → AV-487 |  |  |
|  |  |  |  | OFF → AV-469 |  |  |
|  |  |  |  | Output → AV-479 |  |  |
| pump_loop | — | Input | Pump speed Kp (Default Value - 0.5) | Output → AV-488 | | |
| pump_loop | — | Input | Pump speed Ki (Default Value - 1) | Output → AV-489 | | |
| pump_loop | — | Input | Pump min speed (Default Value - 30) | Output → AV-490 | | |
| pump_loop | 140 | Switch |  | Control → BV-205 |  |  |
|  |  |  |  | ON → AV-489 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-491 |  |  |
| pump_loop | 150 | PID | pump PID (E = DPsp - DP) | Kp → AV-488 |  |  |
|  |  |  |  | Ki → AV-491 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-468 |  |  |
|  |  |  |  | FB → AV-479 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-492 |  |  |
| pump_loop | 160 | 2P-LC |  | Input → AV-492 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-493 |  |  |
| pump_loop | 170 | HLL |  | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-493 |  |  |
|  |  |  |  | Low Limit → AV-490 |  |  |
|  |  |  |  | Output → AV-494 |  |  |
| pump_loop | — | Output | Pump speed command | In → AV-495 | | |
| pump_loop | 180 | Switch | 0 when pump off | Control → BV-205 |  |  |
|  |  |  |  | ON → AV-494 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-495 |  |  |
| temp_reset | — | Input | SP0 initial setpoint [st] (Default Value - 6.5) | Output → AV-496 | | |
| temp_reset | — | Input | SPmin [st] (Default Value - 5.5) | Output → AV-497 | | |
| temp_reset | — | Input | SPmax [st] (Default Value - 9) | Output → AV-498 | | |
| temp_reset | — | Input | SPtrim (signed, per step with R<=I) [st] (Default Value - 0.1) | Output → AV-499 | | |
| temp_reset | — | Input | SPres (magnitude per excess request) [st] (Default Value - 0.2) | Output → AV-500 | | |
| temp_reset | — | Input | SPres-max (magnitude cap per step) [st] (Default Value - 0.4) | Output → AV-501 | | |
| temp_reset | — | Input | Dir (+1 respond raises SP, -1 lowers) [st] (Default Value - -1) | Output → AV-502 | | |
| temp_reset | — | Input | Td initial hold after fan on [st] (Default Value - 900) | Output → AV-503 | | |
| temp_reset | — | Input | T time step [st] (Default Value - 300) | Output → AV-504 | | |
| temp_reset | — | Input | I requests ignored [st] (Default Value - 2) | Output → AV-505 | | |
| temp_reset | — | Output | CHW supply temp setpoint | In → AV-506 | | |
| temp_reset | 190 | DOM | st_T&R active (fan on > Td) | Delay (sec) → AV-503 |  |  |
|  |  |  |  | Input → BV-205 |  |  |
|  |  |  |  | Output → BV-210 |  |  |
| temp_reset | 200 | And | timer run gate | Input 1 → BV-211 | ✓ |  |
|  |  |  |  | Input 2 → BV-210 |  |  |
|  |  |  |  | Output → BV-212 |  |  |
| temp_reset | 210 | DOM | T&R step timer -> pulse | Delay (sec) → AV-504 |  |  |
|  |  |  |  | Input → BV-212 |  |  |
|  |  |  |  | Output → BV-211 |  |  |
| temp_reset | 220 | Subtraction | R - I | Input 1 → AV-467 |  |  |
|  |  |  |  | Input 2 → AV-505 |  |  |
|  |  |  |  | Output → AV-507 |  |  |
| temp_reset | 230 | Comparator | R > I (requests exceed ignore) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-507 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-213 |  |  |
| temp_reset | 240 | Multiplication | (R-I) x SPres | Input → AV-507 |  |  |
|  |  |  |  | Multiplier → AV-500 |  |  |
|  |  |  |  | Output → AV-508 |  |  |
| temp_reset | 250 | HLL | cap at SPres-max, floor 0 | High Limit → AV-501 |  |  |
|  |  |  |  | Input → AV-508 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-509 |  |  |
| temp_reset | 260 | Multiplication | signed respond amount | Input → AV-509 |  |  |
|  |  |  |  | Multiplier → AV-502 |  |  |
|  |  |  |  | Output → AV-510 |  |  |
| temp_reset | 270 | Switch | step = respond if R>I else trim | Control → BV-213 |  |  |
|  |  |  |  | ON → AV-510 |  |  |
|  |  |  |  | OFF → AV-499 |  |  |
|  |  |  |  | Output → AV-511 |  |  |
| temp_reset | 280 | Multiplication | step x pulse | Input → AV-511 |  |  |
|  |  |  |  | Multiplier → BV-211 |  |  |
|  |  |  |  | Output → AV-512 |  |  |
| temp_reset | 290 | Addition | SP + step (self feedback) | Input 1 → AV-506 |  |  |
|  |  |  |  | Input 2 → AV-512 |  |  |
|  |  |  |  | Output → AV-513 |  |  |
| temp_reset | 300 | HLL | clamp SPmin..SPmax | High Limit → AV-498 |  |  |
|  |  |  |  | Input → AV-513 |  |  |
|  |  |  |  | Low Limit → AV-497 |  |  |
|  |  |  |  | Output → AV-514 |  |  |
| temp_reset | 310 | Switch | SP = limited if active else SP0 | Control → BV-210 |  |  |
|  |  |  |  | ON → AV-514 |  |  |
|  |  |  |  | OFF → AV-496 |  |  |
|  |  |  |  | Output → AV-506 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | pump_run 1, R_dp 6 | after ~Td + T the DP SP = 86 (cap 6) |
| 2 | R_st 0 | CHWST SP trims +0.1 to 6.6 |
| 3 | DP 40 vs SP 86 | pump speed rises |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- SIMPLIFIED versions: not the full G36 plant sequences (no pump staging by flow, bypass valve, minimum flow, chiller/boiler lead-lag rotation, CHW isolation valves, primary/secondary arrangements, condenser water).
- Request inputs R_dp / R_st are single integer AVs you must fill: e.g. the number of AHU coil valves > 95 % (for CHW) from the AHU programs.
- All defaults are plant-neutral placeholders; DP in kPa.
- Validator: 31 logic blocks, 0 errors, 4 warnings (4 are the intended one-scan-lag self-feedback reads).
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
