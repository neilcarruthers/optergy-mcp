# G36 return fan and relief damper (airflow tracking / building pressure)  (`g36_return_fan_relief`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Return fan (airflow tracking or building-pressure control) and relief damper  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_return_fan_relief.zip` (+ `.spec.json`, `.points.json`)

Return fan speed tracks supply airflow minus an offset, or holds building pressure; relief damper opens with the return fan and OA damper.

## 0. Requirements implemented

1. Method 0: return flow target = max(supply flow - offset, 0); PID on % of design flow.
2. Method 1: PID on building static pressure vs SP (direct: more speed when pressure is high).
3. Speed min 20 %, zero when supply fan is off; return fan starts with the supply fan.
4. Relief damper 100 % when return fan commanded and OA damper > 5 % (2 % hysteresis), else 0.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-436 | IN (shared) | OA damper command | % | 0 |  |
| AV-438 | IN | Supply airflow | L/s | 0 |  |
| AV-439 | IN | Return airflow | L/s | 0 |  |
| AV-440 | IN | Building static pressure (+ = positive) | Pa | 0 |  |
| BV-167 | IN (shared) | Supply fan proven |  | 0 |  |
| AV-441 | PAR | Tracking offset (supply - return) (Default Value - 500 L/s) | L/s | 500 |  |
| AV-442 | PAR | Design supply flow (normalising) (Default Value - 5000 L/s) | L/s | 5000 |  |
| AV-443 | PAR | Return fan min speed (Default Value - 20 %) | % | 20 |  |
| AV-444 | PAR | Tracking loop Kp (Default Value - 0.5 units/%) | units/% | 0.5 |  |
| AV-445 | PAR | Tracking loop Ki (Default Value - 2 units/min/%) | units/min/% | 2 |  |
| AV-446 | PAR | Building pressure SP (Default Value - 12 Pa) | Pa | 12 |  |
| AV-447 | PAR | Bldg pressure loop Kp (Default Value - 1 units/Pa) | units/Pa | 1 |  |
| AV-448 | PAR | Bldg pressure loop Ki (Default Value - 1 units/min/Pa) | units/min/Pa | 1 |  |
| BV-199 | PAR | Method (0 = airflow tracking, 1 = building pressure) (Default Value - 0) |  | 0 |  |
| AV-464 | OUT | Return fan speed command | % |  |  |
| AV-465 | OUT | Relief damper command | % |  |  |
| BV-202 | OUT | Return fan start command |  |  |  |
| AV-449 | scratch | Subtraction 10 |  |  |  |
| AV-450 | scratch | return flow target = supply - offset |  |  |  |
| AV-451 | scratch | HLL 30 |  |  |  |
| AV-452 | scratch | Division 40 |  |  |  |
| AV-453 | scratch | target % |  |  |  |
| AV-454 | scratch | Division 60 |  |  |  |
| AV-455 | scratch | return flow % |  |  |  |
| AV-456 | scratch | Ki gated (tracking) |  |  |  |
| AV-457 | scratch | tracking PID (E = target% - return%) |  |  |  |
| AV-458 | scratch | 2P-LC 110 |  |  |  |
| AV-459 | scratch | Ki gated (bldg pressure) |  |  |  |
| AV-460 | scratch | bldg pressure PID (E = Pb - SP) |  |  |  |
| AV-461 | scratch | 2P-LC 150 |  |  |  |
| AV-462 | scratch | Switch 160 |  |  |  |
| AV-463 | scratch | speed mn..100 |  |  |  |
| BV-200 | scratch | And 80 |  |  |  |
| BV-201 | scratch | And 120 |  |  |  |
| BV-203 | scratch | OA damper > 5 % |  |  |  |
| BV-204 | scratch | And 210 |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-220 | 22 |

## 3. Logic, step by step

1. Target = HLL(9999, Sub(sf, offset), 0); percent of design (Division guarded by max(design,1)); PID(SP = return%, FB = target%).
2. Pressure PID(SP = Pb setpoint, FB = Pb); Switch(method) -> HLL(100, x, min) -> Switch(sf_run).
3. Comparator(OA damper > 5) And return fan cmd -> Switch(100, 0).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven | Output → BV-167 | | |
| main | — | Input | Supply airflow | Output → AV-438 | | |
| main | — | Input | Return airflow | Output → AV-439 | | |
| main | — | Input | Building static pressure (+ = positive) | Output → AV-440 | | |
| main | — | Input | OA damper command | Output → AV-436 | | |
| main | — | Input | Method (0 = airflow tracking, 1 = building pressure) (Default Value - 0) | Output → BV-199 | | |
| main | — | Input | Tracking offset (supply - return) (Default Value - 500) | Output → AV-441 | | |
| main | — | Input | Design supply flow (normalising) (Default Value - 5000) | Output → AV-442 | | |
| main | — | Input | Return fan min speed (Default Value - 20) | Output → AV-443 | | |
| main | — | Input | Tracking loop Kp (Default Value - 0.5) | Output → AV-444 | | |
| main | — | Input | Tracking loop Ki (Default Value - 2) | Output → AV-445 | | |
| main | — | Input | Building pressure SP (Default Value - 12) | Output → AV-446 | | |
| main | — | Input | Bldg pressure loop Kp (Default Value - 1) | Output → AV-447 | | |
| main | — | Input | Bldg pressure loop Ki (Default Value - 1) | Output → AV-448 | | |
| main | 10 | Subtraction |  | Input 1 → AV-438 |  |  |
|  |  |  |  | Input 2 → AV-441 |  |  |
|  |  |  |  | Output → AV-449 |  |  |
| main | 20 | HLL | return flow target = supply - offset | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-449 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-450 |  |  |
| main | 30 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-442 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-451 |  |  |
| main | 40 | Division |  | Input → AV-450 |  |  |
|  |  |  |  | Divisor → AV-451 |  |  |
|  |  |  |  | Output → AV-452 |  |  |
| main | 50 | Multiplication | target % | Input → AV-452 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-453 |  |  |
| main | 60 | Division |  | Input → AV-439 |  |  |
|  |  |  |  | Divisor → AV-451 |  |  |
|  |  |  |  | Output → AV-454 |  |  |
| main | 70 | Multiplication | return flow % | Input → AV-454 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-455 |  |  |
| main | 80 | And |  | Input 1 → BV-167 |  |  |
|  |  |  |  | Input 2 → BV-199 | ✓ |  |
|  |  |  |  | Output → BV-200 |  |  |
| main | 90 | Switch | Ki gated (tracking) | Control → BV-200 |  |  |
|  |  |  |  | ON → AV-445 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-456 |  |  |
| main | 100 | PID | tracking PID (E = target% - return%) | Kp → AV-444 |  |  |
|  |  |  |  | Ki → AV-456 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-455 |  |  |
|  |  |  |  | FB → AV-453 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-457 |  |  |
| main | 110 | 2P-LC |  | Input → AV-457 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-458 |  |  |
| main | 120 | And |  | Input 1 → BV-167 |  |  |
|  |  |  |  | Input 2 → BV-199 |  |  |
|  |  |  |  | Output → BV-201 |  |  |
| main | 130 | Switch | Ki gated (bldg pressure) | Control → BV-201 |  |  |
|  |  |  |  | ON → AV-448 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-459 |  |  |
| main | 140 | PID | bldg pressure PID (E = Pb - SP) | Kp → AV-447 |  |  |
|  |  |  |  | Ki → AV-459 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-446 |  |  |
|  |  |  |  | FB → AV-440 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-460 |  |  |
| main | 150 | 2P-LC |  | Input → AV-460 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-461 |  |  |
| main | 160 | Switch |  | Control → BV-199 |  |  |
|  |  |  |  | ON → AV-461 |  |  |
|  |  |  |  | OFF → AV-458 |  |  |
|  |  |  |  | Output → AV-462 |  |  |
| main | 170 | HLL | speed mn..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-462 |  |  |
|  |  |  |  | Low Limit → AV-443 |  |  |
|  |  |  |  | Output → AV-463 |  |  |
| main | — | Output | Return fan speed command | In → AV-464 | | |
| main | 180 | Switch | 0 when supply fan off | Control → BV-167 |  |  |
|  |  |  |  | ON → AV-463 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-464 |  |  |
| main | — | Output | Return fan start command | In → BV-202 | | |
| main | 190 | Transfer | return fan runs with supply fan | Input → BV-167 |  |  |
|  |  |  |  | Output → BV-202 |  |  |
| main | 200 | Comparator | OA damper > 5 % | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-436 |  |  |
|  |  |  |  | Minus Input → 5 |  |  |
|  |  |  |  | Reset DB → 2 |  |  |
|  |  |  |  | Output → BV-203 |  |  |
| main | — | Output | Relief damper command | In → AV-465 | | |
| main | 210 | And |  | Input 1 → BV-202 |  |  |
|  |  |  |  | Input 2 → BV-203 |  |  |
|  |  |  |  | Output → BV-204 |  |  |
| main | 220 | Switch | relief open when fan on & OA open | Control → BV-204 |  |  |
|  |  |  |  | ON → 100 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-465 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | sf 4000, offset 500, plant rf_flow = 40 x speed | rf_flow converges to 3500 +/- 60 |
| 2 | oa_damper 100 | relief 100 |
| 3 | sf_run 0 | speed 0, cmd 0 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Gains/offset/design flow are placeholders. Barometric relief or modulating relief damper control by building pressure is not implemented. Return fan failure and sensor-fault fallback are not implemented.
- Validator: 22 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
