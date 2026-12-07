# G36 AHU supply fan static pressure reset (T&R) + fan loop  (`g36_ahu_static_reset`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: AHU supply fan: duct static pressure setpoint reset (Trim & Respond) and fan speed control  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_ahu_static_reset.zip` (+ `.spec.json`, `.points.json`)

T&R on summed zone static-pressure requests, then a PID fan-speed loop on duct static vs the reset setpoint.

## 0. Requirements implemented

1. Duct static setpoint: SP0 120 Pa, SPmin 25 Pa, SPmax 250 Pa, Td 10 min, T 2 min, I = 2, trim -12 Pa, respond +15 Pa/request, cap 32 Pa.
2. Fan speed PID holds duct static at the setpoint; min speed 20 %; zero when fan is not proven.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-328 | IN (shared) | AHU total Static pressure requests | # | 0 |  |
| AV-338 | IN | Duct static pressure | Pa | 0 |  |
| BV-167 | IN | Supply fan proven |  | 0 |  |
| AV-339 | PAR | SP0 initial setpoint [sp] (Default Value - 120 Pa) | Pa | 120 |  |
| AV-340 | PAR | SPmin [sp] (Default Value - 25 Pa) | Pa | 25 |  |
| AV-341 | PAR | SPmax [sp] (Default Value - 250 Pa) | Pa | 250 |  |
| AV-342 | PAR | SPtrim (signed, per step with R<=I) [sp] (Default Value - -12 Pa) | Pa | -12 |  |
| AV-343 | PAR | SPres (magnitude per excess request) [sp] (Default Value - 15 Pa) | Pa | 15 |  |
| AV-344 | PAR | SPres-max (magnitude cap per step) [sp] (Default Value - 32 Pa) | Pa | 32 |  |
| AV-345 | PAR | Dir (+1 respond raises SP, -1 lowers) [sp] (Default Value - 1) |  | 1 |  |
| AV-346 | PAR | Td initial hold after fan on [sp] (Default Value - 600 s) | s | 600 |  |
| AV-347 | PAR | T time step [sp] (Default Value - 120 s) | s | 120 |  |
| AV-348 | PAR | I requests ignored [sp] (Default Value - 2) |  | 2 |  |
| AV-358 | PAR | Fan speed loop Kp (Default Value - 0.2 units/Pa) | units/Pa | 0.2 |  |
| AV-359 | PAR | Fan speed loop Ki (Default Value - 1.0 units/min/Pa) | units/min/Pa | 1.0 |  |
| AV-360 | PAR | Minimum fan speed (Default Value - 20 %) | % | 20 |  |
| AV-349 | OUT | Duct static pressure setpoint | Pa |  |  |
| AV-365 | OUT | Supply fan speed command | % |  |  |
| AV-350 | scratch | R - I |  |  |  |
| AV-351 | scratch | (R-I) x SPres |  |  |  |
| AV-352 | scratch | cap at SPres-max, floor 0 |  |  |  |
| AV-353 | scratch | signed respond amount |  |  |  |
| AV-354 | scratch | step = respond if R>I else trim |  |  |  |
| AV-355 | scratch | step x pulse |  |  |  |
| AV-356 | scratch | SP + step (self feedback) |  |  |  |
| AV-357 | scratch | clamp SPmin..SPmax |  |  |  |
| AV-361 | scratch | Ki gated by fan run |  |  |  |
| AV-362 | scratch | fan PID (E = SPdsp - DSP) |  |  |  |
| AV-363 | scratch | 2P-LC 160 |  |  |  |
| AV-364 | scratch | speed clamp mn..100 |  |  |  |
| BV-168 | scratch | sp_T&R active (fan on > Td) |  |  |  |
| BV-169 | scratch | sp_T&R step pulse (1 scan every T) |  |  |  |
| BV-170 | scratch | timer run gate |  |  |  |
| BV-171 | scratch | R > I (requests exceed ignore) |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-130 | 13 |
| fan_loop | 140-180 | 5 |

## 3. Logic, step by step

1. T&R macro as g36_trim_respond (Dir = +1).
2. PID(SP = DSP, FB = SPsp) so E = SPsp - DSP; 2P-LC 50..100 -> 0..100; HLL(100, x, min speed); Switch(fan proven, x, 0). Ki gated by fan run.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven | Output → BV-167 | | |
| main | — | Input | Static pressure requests | Output → AV-328 | | |
| main | — | Input | Duct static pressure | Output → AV-338 | | |
| main | — | Input | SP0 initial setpoint [sp] (Default Value - 120) | Output → AV-339 | | |
| main | — | Input | SPmin [sp] (Default Value - 25) | Output → AV-340 | | |
| main | — | Input | SPmax [sp] (Default Value - 250) | Output → AV-341 | | |
| main | — | Input | SPtrim (signed, per step with R<=I) [sp] (Default Value - -12) | Output → AV-342 | | |
| main | — | Input | SPres (magnitude per excess request) [sp] (Default Value - 15) | Output → AV-343 | | |
| main | — | Input | SPres-max (magnitude cap per step) [sp] (Default Value - 32) | Output → AV-344 | | |
| main | — | Input | Dir (+1 respond raises SP, -1 lowers) [sp] (Default Value - 1) | Output → AV-345 | | |
| main | — | Input | Td initial hold after fan on [sp] (Default Value - 600) | Output → AV-346 | | |
| main | — | Input | T time step [sp] (Default Value - 120) | Output → AV-347 | | |
| main | — | Input | I requests ignored [sp] (Default Value - 2) | Output → AV-348 | | |
| main | — | Output | Duct static pressure setpoint | In → AV-349 | | |
| main | 10 | DOM | sp_T&R active (fan on > Td) | Delay (sec) → AV-346 |  |  |
|  |  |  |  | Input → BV-167 |  |  |
|  |  |  |  | Output → BV-168 |  |  |
| main | 20 | And | timer run gate | Input 1 → BV-169 | ✓ |  |
|  |  |  |  | Input 2 → BV-168 |  |  |
|  |  |  |  | Output → BV-170 |  |  |
| main | 30 | DOM | T&R step timer -> pulse | Delay (sec) → AV-347 |  |  |
|  |  |  |  | Input → BV-170 |  |  |
|  |  |  |  | Output → BV-169 |  |  |
| main | 40 | Subtraction | R - I | Input 1 → AV-328 |  |  |
|  |  |  |  | Input 2 → AV-348 |  |  |
|  |  |  |  | Output → AV-350 |  |  |
| main | 50 | Comparator | R > I (requests exceed ignore) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-350 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-171 |  |  |
| main | 60 | Multiplication | (R-I) x SPres | Input → AV-350 |  |  |
|  |  |  |  | Multiplier → AV-343 |  |  |
|  |  |  |  | Output → AV-351 |  |  |
| main | 70 | HLL | cap at SPres-max, floor 0 | High Limit → AV-344 |  |  |
|  |  |  |  | Input → AV-351 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-352 |  |  |
| main | 80 | Multiplication | signed respond amount | Input → AV-352 |  |  |
|  |  |  |  | Multiplier → AV-345 |  |  |
|  |  |  |  | Output → AV-353 |  |  |
| main | 90 | Switch | step = respond if R>I else trim | Control → BV-171 |  |  |
|  |  |  |  | ON → AV-353 |  |  |
|  |  |  |  | OFF → AV-342 |  |  |
|  |  |  |  | Output → AV-354 |  |  |
| main | 100 | Multiplication | step x pulse | Input → AV-354 |  |  |
|  |  |  |  | Multiplier → BV-169 |  |  |
|  |  |  |  | Output → AV-355 |  |  |
| main | 110 | Addition | SP + step (self feedback) | Input 1 → AV-349 |  |  |
|  |  |  |  | Input 2 → AV-355 |  |  |
|  |  |  |  | Output → AV-356 |  |  |
| main | 120 | HLL | clamp SPmin..SPmax | High Limit → AV-341 |  |  |
|  |  |  |  | Input → AV-356 |  |  |
|  |  |  |  | Low Limit → AV-340 |  |  |
|  |  |  |  | Output → AV-357 |  |  |
| main | 130 | Switch | SP = limited if active else SP0 | Control → BV-168 |  |  |
|  |  |  |  | ON → AV-357 |  |  |
|  |  |  |  | OFF → AV-339 |  |  |
|  |  |  |  | Output → AV-349 |  |  |
| fan_loop | — | Input | Fan speed loop Kp (Default Value - 0.2) | Output → AV-358 | | |
| fan_loop | — | Input | Fan speed loop Ki (Default Value - 1.0) | Output → AV-359 | | |
| fan_loop | — | Input | Minimum fan speed (Default Value - 20) | Output → AV-360 | | |
| fan_loop | 140 | Switch | Ki gated by fan run | Control → BV-167 |  |  |
|  |  |  |  | ON → AV-359 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-361 |  |  |
| fan_loop | 150 | PID | fan PID (E = SPdsp - DSP) | Kp → AV-358 |  |  |
|  |  |  |  | Ki → AV-361 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-338 |  |  |
|  |  |  |  | FB → AV-349 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-362 |  |  |
| fan_loop | 160 | 2P-LC |  | Input → AV-362 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-363 |  |  |
| fan_loop | 170 | HLL | speed clamp mn..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-363 |  |  |
|  |  |  |  | Low Limit → AV-360 |  |  |
|  |  |  |  | Output → AV-364 |  |  |
| fan_loop | — | Output | Supply fan speed command | In → AV-365 | | |
| fan_loop | 180 | Switch | speed 0 when fan off | Control → BV-167 |  |  |
|  |  |  |  | ON → AV-364 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-365 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | sf_run = 1, three zones give 6 requests | R = 6; after ~Td + T the SP = 152 (cap 32) |
| 2 | sf_run = 0 | SP = 120, speed 0 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Defaults are SI conversions of commonly quoted G36 values (0.5/0.1 inWC etc.) recalled by the author, NOT verified; SPmax is the TAB-set maximum in G36.
- Fan start/stop, ramp, high-static trip and the AHU mode state machine are not in this program (see specs/99_spec_only_topics.md).
- The PT cycle (~200 ms) is far faster than a real fan loop: keep Kp/Ki small (placeholders 0.2, 1.0).
- Validator: 18 logic blocks, 0 errors, 2 warnings (2 are the intended one-scan-lag self-feedback reads).
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
