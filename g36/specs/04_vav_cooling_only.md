# G36 VAV terminal unit cooling only  (`g36_vav_cooling_only`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: VAV terminal unit, cooling only: cooling loop, zone state machine, airflow setpoint, damper control  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_vav_cooling_only.zip` (+ `.spec.json`, `.points.json`)

Cooling PID produces a 0-100 % cooling loop; state machine = Cooling when loop > 0.5 %, otherwise Deadband (no heating); airflow setpoint runs Vcool-min..Vcool-max with the loop, Vmin in deadband; damper PID tracks airflow.

## 0. Requirements implemented

1. Cooling loop = PID on Tz vs Tclg, 50..100 PID output mapped to 0..100 %, zero when mode is Unoccupied.
2. State: Cooling (3) if loop > threshold; else Deadband (2).
3. Occupied: Vsp = Vcool-min + loop x (Vcool-max - Vcool-min) when Cooling; Vmin in Deadband.
4. Cool-down: Vsp = Vcool-max. Unoccupied: 0. Setup/Warm-up/Setback: loop-based flow with no minimum (0 unless cooling).
5. Damper: PID on Vact vs Vsp (both as % of max); closed when Vsp = 0.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-120 | IN (shared) | Zone group temperature (avg or worst) | C | 21 |  |
| AV-165 | IN (shared) | Zone heating setpoint | C | 0 |  |
| AV-168 | IN (shared) | Zone cooling setpoint | C | 0 |  |
| AV-169 | IN | Measured box airflow | L/s | 0 | airflow input (AI-97/99 style) |
| BV-121 | IN (shared) | Mode flag Occupied |  | 0 |  |
| BV-123 | IN (shared) | Mode flag Cool-down |  | 0 |  |
| BV-126 | IN (shared) | Mode flag Unoccupied |  | 0 |  |
| AV-170 | PAR | Cooling loop Kp (Default Value - 25 units/K) | units/K | 25 |  |
| AV-171 | PAR | Cooling loop Ki (Default Value - 2 units/min/K) | units/min/K | 2 |  |
| AV-172 | PAR | Vcool-max (Default Value - 300 L/s) | L/s | 300 |  |
| AV-173 | PAR | Vcool-min (Default Value - 60 L/s) | L/s | 60 |  |
| AV-174 | PAR | Vmin (occupied minimum, ventilation) (Default Value - 60 L/s) | L/s | 60 |  |
| AV-175 | PAR | Loop threshold for active state (Default Value - 0.5 %) | % | 0.5 |  |
| AV-176 | PAR | Damper airflow loop Kp (Default Value - 0.5 units/%) | units/% | 0.5 |  |
| AV-177 | PAR | Damper airflow loop Ki (Default Value - 2 units/min/%) | units/min/% | 2 |  |
| AV-182 | OUT | Cooling loop | % |  |  |
| AV-183 | OUT | Zone state (1 Heating, 2 Deadband, 3 Cooling) | enum |  |  |
| AV-191 | OUT | Airflow setpoint | L/s |  |  |
| AV-201 | OUT | Damper command | % |  |  |
| BV-129 | OUT | Cooling state flag |  |  |  |
| AV-178 | scratch | Ki gated by loop enable |  |  |  |
| AV-179 | scratch | cooling PID (E = Tz - Tclg) |  |  |  |
| AV-180 | scratch | PID 50..100 -> 0..100 % |  |  |  |
| AV-181 | scratch | clamp |  |  |  |
| AV-184 | scratch | cooling flow: Vcmin..Vcmax over loop 0..100 |  |  |  |
| AV-185 | scratch | occupied flow: clg / deadband(Vmin) |  |  |  |
| AV-186 | scratch | loop flow, no minimum |  |  |  |
| AV-187 | scratch | max flow limit |  |  |  |
| AV-188 | scratch | unoccupied -> 0 |  |  |  |
| AV-189 | scratch | cool-down -> Vcool-max |  |  |  |
| AV-190 | scratch | by mode |  |  |  |
| AV-192 | scratch | normalising flow |  |  |  |
| AV-193 | scratch | Division 170 |  |  |  |
| AV-194 | scratch | Vsp % |  |  |  |
| AV-195 | scratch | Division 190 |  |  |  |
| AV-196 | scratch | Vact % |  |  |  |
| AV-197 | scratch | Ki gated |  |  |  |
| AV-198 | scratch | damper PID (E = Vsp% - Vact%) |  |  |  |
| AV-199 | scratch | 2P-LC 240 |  |  |  |
| AV-200 | scratch | damper % clamp |  |  |  |
| BV-130 | scratch | airflow SP > 0.5 L/s |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| loops | 10-70 | 7 |
| airflow | 80-150 | 8 |
| damper | 160-260 | 11 |

## 3. Logic, step by step

1. Page loops: Ki Switch (gated by NOT unoccupied) -> PID(Kp, Ki, SP = Tclg, FB = Tz) -> 2P-LC(50->0, 100->100) -> HLL(0..100) -> Switch(enable) = cooling loop.
2. Comparator(loop > thr) = cooling state; Switch chain = state number.
3. Page airflow: 2P-LC(loop, 0->Vcool-min, 100->Vcool-max); Switch chain by cooling state and mode flags; HLL clamp 0..Vmax -> Vsp.
4. Page damper: normalise by max(Vmax, 1); PID(SP = Vact%, FB = Vsp%) so E = Vsp - Vact (positive = open); 2P-LC, HLL; Switch(Vsp > 0.5, damper, 0).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-120 | | |
| main | — | Input | Zone cooling setpoint | Output → AV-168 | | |
| main | — | Input | Zone heating setpoint | Output → AV-165 | | |
| main | — | Input | Zone mode flag f_occ | Output → BV-121 | | |
| main | — | Input | Zone mode flag f_cd | Output → BV-123 | | |
| main | — | Input | Zone mode flag f_un | Output → BV-126 | | |
| main | — | Input | Measured box airflow | Output → AV-169 | | |
| main | — | Input | Cooling loop Kp (Default Value - 25) | Output → AV-170 | | |
| main | — | Input | Cooling loop Ki (Default Value - 2) | Output → AV-171 | | |
| main | — | Input | Vcool-max (Default Value - 300) | Output → AV-172 | | |
| main | — | Input | Vcool-min (Default Value - 60) | Output → AV-173 | | |
| main | — | Input | Vmin (occupied minimum, ventilation) (Default Value - 60) | Output → AV-174 | | |
| main | — | Input | Loop threshold for active state (Default Value - 0.5) | Output → AV-175 | | |
| main | — | Input | Damper airflow loop Kp (Default Value - 0.5) | Output → AV-176 | | |
| main | — | Input | Damper airflow loop Ki (Default Value - 2) | Output → AV-177 | | |
| loops | 10 | Switch | Ki gated by loop enable | Control → BV-126 | ✓ |  |
|  |  |  |  | ON → AV-171 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-178 |  |  |
| loops | 20 | PID | cooling PID (E = Tz - Tclg) | Kp → AV-170 |  |  |
|  |  |  |  | Ki → AV-178 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-168 |  |  |
|  |  |  |  | FB → AV-120 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-179 |  |  |
| loops | 30 | 2P-LC | PID 50..100 -> 0..100 % | Input → AV-179 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-180 |  |  |
| loops | 40 | HLL | clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-180 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-181 |  |  |
| loops | — | Output | Cooling loop | In → AV-182 | | |
| loops | 50 | Switch | cooling loop (0 when unoccupied) | Control → BV-126 | ✓ |  |
|  |  |  |  | ON → AV-181 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-182 |  |  |
| loops | — | Output | Cooling state flag | In → BV-129 | | |
| loops | 60 | Comparator | cooling state: loop > thr | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-182 |  |  |
|  |  |  |  | Minus Input → AV-175 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-129 |  |  |
| loops | — | Output | Zone state (1 Heating, 2 Deadband, 3 Cooling) | In → AV-183 | | |
| loops | 70 | Switch | zone state machine | Control → BV-129 |  |  |
|  |  |  |  | ON → 3 |  |  |
|  |  |  |  | OFF → 2 |  |  |
|  |  |  |  | Output → AV-183 |  |  |
| airflow | 80 | 2P-LC | cooling flow: Vcmin..Vcmax over loop 0..100 | Input → AV-182 |  |  |
|  |  |  |  | OUT1 → AV-173 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → AV-172 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-184 |  |  |
| airflow | 90 | Switch | occupied flow: clg / deadband(Vmin) | Control → BV-129 |  |  |
|  |  |  |  | ON → AV-184 |  |  |
|  |  |  |  | OFF → AV-174 |  |  |
|  |  |  |  | Output → AV-185 |  |  |
| airflow | 100 | Switch | loop flow, no minimum | Control → BV-129 |  |  |
|  |  |  |  | ON → AV-184 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-186 |  |  |
| airflow | 110 | Addition | max flow limit | Input 1 → AV-172 |  |  |
|  |  |  |  | Input 2 → 0 |  |  |
|  |  |  |  | Output → AV-187 |  |  |
| airflow | 120 | Switch | unoccupied -> 0 | Control → BV-126 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-186 |  |  |
|  |  |  |  | Output → AV-188 |  |  |
| airflow | 130 | Switch | cool-down -> Vcool-max | Control → BV-123 |  |  |
|  |  |  |  | ON → AV-172 |  |  |
|  |  |  |  | OFF → AV-188 |  |  |
|  |  |  |  | Output → AV-189 |  |  |
| airflow | 140 | Switch | by mode | Control → BV-121 |  |  |
|  |  |  |  | ON → AV-185 |  |  |
|  |  |  |  | OFF → AV-189 |  |  |
|  |  |  |  | Output → AV-190 |  |  |
| airflow | — | Output | Airflow setpoint | In → AV-191 | | |
| airflow | 150 | HLL | Vsp clamp | High Limit → AV-187 |  |  |
|  |  |  |  | Input → AV-190 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-191 |  |  |
| damper | 160 | HLL | normalising flow | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-187 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-192 |  |  |
| damper | 170 | Division |  | Input → AV-191 |  |  |
|  |  |  |  | Divisor → AV-192 |  |  |
|  |  |  |  | Output → AV-193 |  |  |
| damper | 180 | Multiplication | Vsp % | Input → AV-193 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-194 |  |  |
| damper | 190 | Division |  | Input → AV-169 |  |  |
|  |  |  |  | Divisor → AV-192 |  |  |
|  |  |  |  | Output → AV-195 |  |  |
| damper | 200 | Multiplication | Vact % | Input → AV-195 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-196 |  |  |
| damper | 210 | Comparator | airflow SP > 0.5 L/s | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-191 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-130 |  |  |
| damper | 220 | Switch | Ki gated | Control → BV-130 |  |  |
|  |  |  |  | ON → AV-177 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-197 |  |  |
| damper | 230 | PID | damper PID (E = Vsp% - Vact%) | Kp → AV-176 |  |  |
|  |  |  |  | Ki → AV-197 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-196 |  |  |
|  |  |  |  | FB → AV-194 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-198 |  |  |
| damper | 240 | 2P-LC |  | Input → AV-198 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-199 |  |  |
| damper | 250 | HLL | damper % clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-199 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-200 |  |  |
| damper | — | Output | Damper command | In → AV-201 | | |
| damper | 260 | Switch | damper cmd (0 when no flow SP) | Control → BV-130 |  |  |
|  |  |  |  | ON → AV-200 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-201 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | occ, Tz = Thtg (deadband) | state 2, Vsp = Vmin (60) |
| 2 | Tz = 25.0 for 2 min | state 3, loop > 0, Vsp = interp(loop, 0..100 -> 60..300) |
| 3 | unoccupied, Tz 22 | Vsp 0, damper 0 |
| 4 | closed loop: Vact = 3 x damper% | Vact converges to Vsp within 3 L/s |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- UNVERIFIED against the licensed G36 text: airflow setpoints in Warm-up / Setback / Setup (this library uses the heating/cooling loop-based flow with no minimum, i.e. 0 in deadband) and Cool-down (Vcool-max); occupied-mode mapping follows the common dual-maximum description.
- Loop gains/integral times are placeholders; PID Ki is per minute (Optergy PID), Kd = 0. Tune on site.
- Not included: occupied minimum resets (CO2/occupancy/window), state-change min-time delays, sensor-fault fallbacks, 'Vmin > Vcool-max' sanity checks, airflow sensor K-factor (use the box velocity-pressure block outside this program).
- Damper loop uses a PID on airflow normalised to % of the box maximum (Division guarded by max(flow, 1)); damper output is analog 0-100 %. For a floating (3-point) actuator add an FMC block (Dead Band, Input, Motor Time) after the damper command - not generated.
- Outputs are AV points; drive the physical AO/BO by Transfer or re-point the Output tag in PT.
- Validator: 26 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
