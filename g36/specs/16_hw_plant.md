# G36 HW plant reset (pump DP + supply temp), simplified  (`g36_hw_plant_reset`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: HW plant reset (simplified): loop DP setpoint reset and HW supply temperature reset by Trim & Respond, plus a pump speed loop  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_hw_plant_reset.zip` (+ `.spec.json`, `.points.json`)

As the CHW plant with HWST: more requests RAISE the supply temperature setpoint.

## 0. Requirements implemented

1. DP SP as CHW; HWST SP: SP0 82 C, 50..82 C, trim -0.5 K, respond +1.0 K/request (cap 2.0), Td 15 min, T 5 min, I 2.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-515 | IN | Valve/DP requests from AHUs | # | 0 |  |
| AV-516 | IN | Supply temp requests from AHUs | # | 0 |  |
| AV-517 | IN | Loop differential pressure | kPa | 0 |  |
| BV-214 | IN | Lead pump proven |  | 0 |  |
| AV-518 | PAR | SP0 initial setpoint [dp] (Default Value - 80 kPa) | kPa | 80 |  |
| AV-519 | PAR | SPmin [dp] (Default Value - 30 kPa) | kPa | 30 |  |
| AV-520 | PAR | SPmax [dp] (Default Value - 150 kPa) | kPa | 150 |  |
| AV-521 | PAR | SPtrim (signed, per step with R<=I) [dp] (Default Value - -2 kPa) | kPa | -2 |  |
| AV-522 | PAR | SPres (magnitude per excess request) [dp] (Default Value - 3 kPa) | kPa | 3 |  |
| AV-523 | PAR | SPres-max (magnitude cap per step) [dp] (Default Value - 6 kPa) | kPa | 6 |  |
| AV-524 | PAR | Dir (+1 respond raises SP, -1 lowers) [dp] (Default Value - 1) |  | 1 |  |
| AV-525 | PAR | Td initial hold after fan on [dp] (Default Value - 900 s) | s | 900 |  |
| AV-526 | PAR | T time step [dp] (Default Value - 300 s) | s | 300 |  |
| AV-527 | PAR | I requests ignored [dp] (Default Value - 2) |  | 2 |  |
| AV-537 | PAR | Pump speed Kp (Default Value - 0.5 units/kPa) | units/kPa | 0.5 |  |
| AV-538 | PAR | Pump speed Ki (Default Value - 1 units/min/kPa) | units/min/kPa | 1 |  |
| AV-539 | PAR | Pump min speed (Default Value - 30 %) | % | 30 |  |
| AV-545 | PAR | SP0 initial setpoint [st] (Default Value - 82 C) | C | 82 |  |
| AV-546 | PAR | SPmin [st] (Default Value - 50 C) | C | 50 |  |
| AV-547 | PAR | SPmax [st] (Default Value - 82 C) | C | 82 |  |
| AV-548 | PAR | SPtrim (signed, per step with R<=I) [st] (Default Value - -0.5 C) | C | -0.5 |  |
| AV-549 | PAR | SPres (magnitude per excess request) [st] (Default Value - 1.0 C) | C | 1.0 |  |
| AV-550 | PAR | SPres-max (magnitude cap per step) [st] (Default Value - 2.0 C) | C | 2.0 |  |
| AV-551 | PAR | Dir (+1 respond raises SP, -1 lowers) [st] (Default Value - 1) |  | 1 |  |
| AV-552 | PAR | Td initial hold after fan on [st] (Default Value - 900 s) | s | 900 |  |
| AV-553 | PAR | T time step [st] (Default Value - 300 s) | s | 300 |  |
| AV-554 | PAR | I requests ignored [st] (Default Value - 2) |  | 2 |  |
| AV-528 | OUT | Loop DP setpoint | kPa |  |  |
| AV-544 | OUT | Pump speed command | % |  |  |
| AV-555 | OUT | HW supply temp setpoint | C |  |  |
| AV-529 | scratch | R - I |  |  |  |
| AV-530 | scratch | (R-I) x SPres |  |  |  |
| AV-531 | scratch | cap at SPres-max, floor 0 |  |  |  |
| AV-532 | scratch | signed respond amount |  |  |  |
| AV-533 | scratch | step = respond if R>I else trim |  |  |  |
| AV-534 | scratch | step x pulse |  |  |  |
| AV-535 | scratch | SP + step (self feedback) |  |  |  |
| AV-536 | scratch | clamp SPmin..SPmax |  |  |  |
| AV-540 | scratch | Switch 140 |  |  |  |
| AV-541 | scratch | pump PID (E = DPsp - DP) |  |  |  |
| AV-542 | scratch | 2P-LC 160 |  |  |  |
| AV-543 | scratch | HLL 170 |  |  |  |
| AV-556 | scratch | R - I |  |  |  |
| AV-557 | scratch | (R-I) x SPres |  |  |  |
| AV-558 | scratch | cap at SPres-max, floor 0 |  |  |  |
| AV-559 | scratch | signed respond amount |  |  |  |
| AV-560 | scratch | step = respond if R>I else trim |  |  |  |
| AV-561 | scratch | step x pulse |  |  |  |
| AV-562 | scratch | SP + step (self feedback) |  |  |  |
| AV-563 | scratch | clamp SPmin..SPmax |  |  |  |
| BV-215 | scratch | dp_T&R active (fan on > Td) |  |  |  |
| BV-216 | scratch | dp_T&R step pulse (1 scan every T) |  |  |  |
| BV-217 | scratch | timer run gate |  |  |  |
| BV-218 | scratch | R > I (requests exceed ignore) |  |  |  |
| BV-219 | scratch | st_T&R active (fan on > Td) |  |  |  |
| BV-220 | scratch | st_T&R step pulse (1 scan every T) |  |  |  |
| BV-221 | scratch | timer run gate |  |  |  |
| BV-222 | scratch | R > I (requests exceed ignore) |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-130 | 13 |
| pump_loop | 140-180 | 5 |
| temp_reset | 190-310 | 13 |

## 3. Logic, step by step

1. Same blocks as the CHW plant with Dir = +1 on the temperature reset.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Lead pump proven | Output → BV-214 | | |
| main | — | Input | Valve/DP requests from AHUs | Output → AV-515 | | |
| main | — | Input | Supply temp requests from AHUs | Output → AV-516 | | |
| main | — | Input | Loop differential pressure | Output → AV-517 | | |
| main | — | Input | SP0 initial setpoint [dp] (Default Value - 80) | Output → AV-518 | | |
| main | — | Input | SPmin [dp] (Default Value - 30) | Output → AV-519 | | |
| main | — | Input | SPmax [dp] (Default Value - 150) | Output → AV-520 | | |
| main | — | Input | SPtrim (signed, per step with R<=I) [dp] (Default Value - -2) | Output → AV-521 | | |
| main | — | Input | SPres (magnitude per excess request) [dp] (Default Value - 3) | Output → AV-522 | | |
| main | — | Input | SPres-max (magnitude cap per step) [dp] (Default Value - 6) | Output → AV-523 | | |
| main | — | Input | Dir (+1 respond raises SP, -1 lowers) [dp] (Default Value - 1) | Output → AV-524 | | |
| main | — | Input | Td initial hold after fan on [dp] (Default Value - 900) | Output → AV-525 | | |
| main | — | Input | T time step [dp] (Default Value - 300) | Output → AV-526 | | |
| main | — | Input | I requests ignored [dp] (Default Value - 2) | Output → AV-527 | | |
| main | — | Output | Loop DP setpoint | In → AV-528 | | |
| main | 10 | DOM | dp_T&R active (fan on > Td) | Delay (sec) → AV-525 |  |  |
|  |  |  |  | Input → BV-214 |  |  |
|  |  |  |  | Output → BV-215 |  |  |
| main | 20 | And | timer run gate | Input 1 → BV-216 | ✓ |  |
|  |  |  |  | Input 2 → BV-215 |  |  |
|  |  |  |  | Output → BV-217 |  |  |
| main | 30 | DOM | T&R step timer -> pulse | Delay (sec) → AV-526 |  |  |
|  |  |  |  | Input → BV-217 |  |  |
|  |  |  |  | Output → BV-216 |  |  |
| main | 40 | Subtraction | R - I | Input 1 → AV-515 |  |  |
|  |  |  |  | Input 2 → AV-527 |  |  |
|  |  |  |  | Output → AV-529 |  |  |
| main | 50 | Comparator | R > I (requests exceed ignore) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-529 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-218 |  |  |
| main | 60 | Multiplication | (R-I) x SPres | Input → AV-529 |  |  |
|  |  |  |  | Multiplier → AV-522 |  |  |
|  |  |  |  | Output → AV-530 |  |  |
| main | 70 | HLL | cap at SPres-max, floor 0 | High Limit → AV-523 |  |  |
|  |  |  |  | Input → AV-530 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-531 |  |  |
| main | 80 | Multiplication | signed respond amount | Input → AV-531 |  |  |
|  |  |  |  | Multiplier → AV-524 |  |  |
|  |  |  |  | Output → AV-532 |  |  |
| main | 90 | Switch | step = respond if R>I else trim | Control → BV-218 |  |  |
|  |  |  |  | ON → AV-532 |  |  |
|  |  |  |  | OFF → AV-521 |  |  |
|  |  |  |  | Output → AV-533 |  |  |
| main | 100 | Multiplication | step x pulse | Input → AV-533 |  |  |
|  |  |  |  | Multiplier → BV-216 |  |  |
|  |  |  |  | Output → AV-534 |  |  |
| main | 110 | Addition | SP + step (self feedback) | Input 1 → AV-528 |  |  |
|  |  |  |  | Input 2 → AV-534 |  |  |
|  |  |  |  | Output → AV-535 |  |  |
| main | 120 | HLL | clamp SPmin..SPmax | High Limit → AV-520 |  |  |
|  |  |  |  | Input → AV-535 |  |  |
|  |  |  |  | Low Limit → AV-519 |  |  |
|  |  |  |  | Output → AV-536 |  |  |
| main | 130 | Switch | SP = limited if active else SP0 | Control → BV-215 |  |  |
|  |  |  |  | ON → AV-536 |  |  |
|  |  |  |  | OFF → AV-518 |  |  |
|  |  |  |  | Output → AV-528 |  |  |
| pump_loop | — | Input | Pump speed Kp (Default Value - 0.5) | Output → AV-537 | | |
| pump_loop | — | Input | Pump speed Ki (Default Value - 1) | Output → AV-538 | | |
| pump_loop | — | Input | Pump min speed (Default Value - 30) | Output → AV-539 | | |
| pump_loop | 140 | Switch |  | Control → BV-214 |  |  |
|  |  |  |  | ON → AV-538 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-540 |  |  |
| pump_loop | 150 | PID | pump PID (E = DPsp - DP) | Kp → AV-537 |  |  |
|  |  |  |  | Ki → AV-540 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-517 |  |  |
|  |  |  |  | FB → AV-528 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-541 |  |  |
| pump_loop | 160 | 2P-LC |  | Input → AV-541 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-542 |  |  |
| pump_loop | 170 | HLL |  | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-542 |  |  |
|  |  |  |  | Low Limit → AV-539 |  |  |
|  |  |  |  | Output → AV-543 |  |  |
| pump_loop | — | Output | Pump speed command | In → AV-544 | | |
| pump_loop | 180 | Switch | 0 when pump off | Control → BV-214 |  |  |
|  |  |  |  | ON → AV-543 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-544 |  |  |
| temp_reset | — | Input | SP0 initial setpoint [st] (Default Value - 82) | Output → AV-545 | | |
| temp_reset | — | Input | SPmin [st] (Default Value - 50) | Output → AV-546 | | |
| temp_reset | — | Input | SPmax [st] (Default Value - 82) | Output → AV-547 | | |
| temp_reset | — | Input | SPtrim (signed, per step with R<=I) [st] (Default Value - -0.5) | Output → AV-548 | | |
| temp_reset | — | Input | SPres (magnitude per excess request) [st] (Default Value - 1.0) | Output → AV-549 | | |
| temp_reset | — | Input | SPres-max (magnitude cap per step) [st] (Default Value - 2.0) | Output → AV-550 | | |
| temp_reset | — | Input | Dir (+1 respond raises SP, -1 lowers) [st] (Default Value - 1) | Output → AV-551 | | |
| temp_reset | — | Input | Td initial hold after fan on [st] (Default Value - 900) | Output → AV-552 | | |
| temp_reset | — | Input | T time step [st] (Default Value - 300) | Output → AV-553 | | |
| temp_reset | — | Input | I requests ignored [st] (Default Value - 2) | Output → AV-554 | | |
| temp_reset | — | Output | HW supply temp setpoint | In → AV-555 | | |
| temp_reset | 190 | DOM | st_T&R active (fan on > Td) | Delay (sec) → AV-552 |  |  |
|  |  |  |  | Input → BV-214 |  |  |
|  |  |  |  | Output → BV-219 |  |  |
| temp_reset | 200 | And | timer run gate | Input 1 → BV-220 | ✓ |  |
|  |  |  |  | Input 2 → BV-219 |  |  |
|  |  |  |  | Output → BV-221 |  |  |
| temp_reset | 210 | DOM | T&R step timer -> pulse | Delay (sec) → AV-553 |  |  |
|  |  |  |  | Input → BV-221 |  |  |
|  |  |  |  | Output → BV-220 |  |  |
| temp_reset | 220 | Subtraction | R - I | Input 1 → AV-516 |  |  |
|  |  |  |  | Input 2 → AV-554 |  |  |
|  |  |  |  | Output → AV-556 |  |  |
| temp_reset | 230 | Comparator | R > I (requests exceed ignore) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-556 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-222 |  |  |
| temp_reset | 240 | Multiplication | (R-I) x SPres | Input → AV-556 |  |  |
|  |  |  |  | Multiplier → AV-549 |  |  |
|  |  |  |  | Output → AV-557 |  |  |
| temp_reset | 250 | HLL | cap at SPres-max, floor 0 | High Limit → AV-550 |  |  |
|  |  |  |  | Input → AV-557 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-558 |  |  |
| temp_reset | 260 | Multiplication | signed respond amount | Input → AV-558 |  |  |
|  |  |  |  | Multiplier → AV-551 |  |  |
|  |  |  |  | Output → AV-559 |  |  |
| temp_reset | 270 | Switch | step = respond if R>I else trim | Control → BV-222 |  |  |
|  |  |  |  | ON → AV-559 |  |  |
|  |  |  |  | OFF → AV-548 |  |  |
|  |  |  |  | Output → AV-560 |  |  |
| temp_reset | 280 | Multiplication | step x pulse | Input → AV-560 |  |  |
|  |  |  |  | Multiplier → BV-220 |  |  |
|  |  |  |  | Output → AV-561 |  |  |
| temp_reset | 290 | Addition | SP + step (self feedback) | Input 1 → AV-555 |  |  |
|  |  |  |  | Input 2 → AV-561 |  |  |
|  |  |  |  | Output → AV-562 |  |  |
| temp_reset | 300 | HLL | clamp SPmin..SPmax | High Limit → AV-547 |  |  |
|  |  |  |  | Input → AV-562 |  |  |
|  |  |  |  | Low Limit → AV-546 |  |  |
|  |  |  |  | Output → AV-563 |  |  |
| temp_reset | 310 | Switch | SP = limited if active else SP0 | Control → BV-219 |  |  |
|  |  |  |  | ON → AV-563 |  |  |
|  |  |  |  | OFF → AV-545 |  |  |
|  |  |  |  | Output → AV-555 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | pump_run 1, R_st 0 | after Td + T the HWST SP trims -0.5 K per T |
| 2 | then R_st 5 | SP steps +2.0 K per T back up, clamped at 82 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- SIMPLIFIED versions: not the full G36 plant sequences (no pump staging by flow, bypass valve, minimum flow, chiller/boiler lead-lag rotation, CHW isolation valves, primary/secondary arrangements, condenser water).
- Request inputs R_dp / R_st are single integer AVs you must fill: e.g. the number of AHU coil valves > 95 % (for CHW) from the AHU programs.
- All defaults are plant-neutral placeholders; DP in kPa.
- HWST SP0 = SPmax = 82 means a step up is clamped immediately after start; G36 starts HWST resets from a plant-specific value - set SP0 below SPmax if you want upward steps.
- Validator: 31 logic blocks, 0 errors, 4 warnings (4 are the intended one-scan-lag self-feedback reads).
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
