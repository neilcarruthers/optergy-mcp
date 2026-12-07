# G36 minimum outdoor air / ventilation (position or airflow)  (`g36_min_oa`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Minimum outdoor air / ventilation control (damper position vs fan speed, or OA airflow PID)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_min_oa.zip` (+ `.spec.json`, `.points.json`)

Two selectable methods produce the minimum OA damper position consumed by the economizer program.

## 0. Requirements implemented

1. Method 0: minimum position interpolated between a value at low and high supply fan speed and clamped to the pair.
2. Method 1: PID on measured OA airflow vs Vot (OA flow setpoint, input), output 0..100 % damper.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-365 | IN (shared) | Supply fan speed command | % | 0 |  |
| AV-388 | IN | Measured OA airflow | L/s | 0 |  |
| AV-389 | IN | System minimum OA flow setpoint Vot | L/s | 0 | from zone ventilation calc (G36 5.x ventilation) - computed outside this program (GAP) |
| BV-167 | IN (shared) | Supply fan proven |  | 0 |  |
| AV-390 | PAR | Fan speed low point (Default Value - 30 %) | % | 30 |  |
| AV-391 | PAR | Fan speed high point (Default Value - 100 %) | % | 100 |  |
| AV-392 | PAR | Min OA damper pos at low speed (Default Value - 20 %) | % | 20 |  |
| AV-393 | PAR | Min OA damper pos at high speed (Default Value - 12 %) | % | 12 |  |
| AV-394 | PAR | OA flow loop Kp (Default Value - 0.5 units/%) | units/% | 0.5 |  |
| AV-395 | PAR | OA flow loop Ki (Default Value - 2 units/min/%) | units/min/% | 2 |  |
| BV-176 | PAR | Method (0 = fan-speed position, 1 = OA airflow PID) (Default Value - 0) |  | 0 |  |
| AV-407 | OUT | Minimum OA damper position | % |  |  |
| AV-396 | scratch | min pos by fan speed |  |  |  |
| AV-397 | scratch | HLL 20 |  |  |  |
| AV-398 | scratch | HLL 30 |  |  |  |
| AV-399 | scratch | clamp between pos_lo/pos_hi |  |  |  |
| AV-400 | scratch | Vot guard |  |  |  |
| AV-401 | scratch | Division 60 |  |  |  |
| AV-402 | scratch | OA flow % of Vot |  |  |  |
| AV-403 | scratch | Ki gated by fan & method |  |  |  |
| AV-404 | scratch | OA flow PID (E = 100 - meas%) |  |  |  |
| AV-405 | scratch | 2P-LC 110 |  |  |  |
| AV-406 | scratch | clamp |  |  |  |
| BV-177 | scratch | And 80 |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-40 | 4 |
| airflow_method | 50-130 | 9 |

## 3. Logic, step by step

1. 2P-LC(fan speed) + HLL(max, x, min) = position method.
2. OA% = OAflow / max(Vot,1) x 100; PID(SP = OA%, FB = 100) (E = 100 - OA%); Ki gated by fan run AND method.
3. Switch(method, airflow result, position result) = min_pos.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven | Output → BV-167 | | |
| main | — | Input | Supply fan speed | Output → AV-365 | | |
| main | — | Input | Measured OA airflow | Output → AV-388 | | |
| main | — | Input | System minimum OA flow setpoint Vot | Output → AV-389 | | |
| main | — | Input | Method (0 = fan-speed position, 1 = OA airflow PID) (Default Value - 0) | Output → BV-176 | | |
| main | — | Input | Fan speed low point (Default Value - 30) | Output → AV-390 | | |
| main | — | Input | Fan speed high point (Default Value - 100) | Output → AV-391 | | |
| main | — | Input | Min OA damper pos at low speed (Default Value - 20) | Output → AV-392 | | |
| main | — | Input | Min OA damper pos at high speed (Default Value - 12) | Output → AV-393 | | |
| main | — | Input | OA flow loop Kp (Default Value - 0.5) | Output → AV-394 | | |
| main | — | Input | OA flow loop Ki (Default Value - 2) | Output → AV-395 | | |
| main | 10 | 2P-LC | min pos by fan speed | Input → AV-365 |  |  |
|  |  |  |  | OUT1 → AV-392 |  |  |
|  |  |  |  | IN1 → AV-390 |  |  |
|  |  |  |  | OUT2 → AV-393 |  |  |
|  |  |  |  | IN2 → AV-391 |  |  |
|  |  |  |  | Output → AV-396 |  |  |
| main | 20 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-392 |  |  |
|  |  |  |  | Low Limit → AV-393 |  |  |
|  |  |  |  | Output → AV-397 |  |  |
| main | 30 | HLL |  | High Limit → AV-393 |  |  |
|  |  |  |  | Input → AV-392 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-398 |  |  |
| main | 40 | HLL | clamp between pos_lo/pos_hi | High Limit → AV-397 |  |  |
|  |  |  |  | Input → AV-396 |  |  |
|  |  |  |  | Low Limit → AV-398 |  |  |
|  |  |  |  | Output → AV-399 |  |  |
| airflow_method | 50 | HLL | Vot guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-389 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-400 |  |  |
| airflow_method | 60 | Division |  | Input → AV-388 |  |  |
|  |  |  |  | Divisor → AV-400 |  |  |
|  |  |  |  | Output → AV-401 |  |  |
| airflow_method | 70 | Multiplication | OA flow % of Vot | Input → AV-401 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-402 |  |  |
| airflow_method | 80 | And |  | Input 1 → BV-167 |  |  |
|  |  |  |  | Input 2 → BV-176 |  |  |
|  |  |  |  | Output → BV-177 |  |  |
| airflow_method | 90 | Switch | Ki gated by fan & method | Control → BV-177 |  |  |
|  |  |  |  | ON → AV-395 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-403 |  |  |
| airflow_method | 100 | PID | OA flow PID (E = 100 - meas%) | Kp → AV-394 |  |  |
|  |  |  |  | Ki → AV-403 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-402 |  |  |
|  |  |  |  | FB → 100 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-404 |  |  |
| airflow_method | 110 | 2P-LC |  | Input → AV-404 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-405 |  |  |
| airflow_method | 120 | HLL | clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-405 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-406 |  |  |
| airflow_method | — | Output | Minimum OA damper position | In → AV-407 | | |
| airflow_method | 130 | Switch | select method | Control → BV-176 |  |  |
|  |  |  |  | ON → AV-406 |  |  |
|  |  |  |  | OFF → AV-399 |  |  |
|  |  |  |  | Output → AV-407 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | method 0, speed 20/30/65/100 | pos 20/20/16/12 |
| 2 | method 1, Vot 1000, flow 500 | pos rises; flow 1500 -> falls |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Vot (system minimum OA flow, from zone ventilation requirements) is an INPUT: its calculation is not implemented (spec-only).
- Position-method end points are placeholders; G36 defines them from TAB (minimum at design and at minimum flow).
- Division by zero is undocumented in Optergy: Vot is guarded by max(Vot, 1).
- Validator: 13 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
