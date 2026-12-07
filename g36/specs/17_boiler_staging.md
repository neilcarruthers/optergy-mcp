# G36-style 2-stage boiler staging (simplified)  (`g36_boiler_staging`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Boiler staging (simplified two-stage, request- and temperature-based)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_boiler_staging.zip` (+ `.spec.json`, `.points.json`)

Stage 1 on requests with enable/disable delays and min on/off; Stage 2 when supply temperature is short of setpoint.

## 0. Requirements implemented

1. Plant wanted = enable AND (requests - ignore) > 0.
2. Stage 1 = Anti-Short-Cycle(DOB(off delay, DOM(on delay, wanted)), min on, min off).
3. Stage 2 requested when Stage 1 on and Tsp - Tsup > deviation (3 K) for 10 min; releases when Tsup > Tsp + 1 K for 10 min; ASC min on/off.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-555 | IN (shared) | HW supply temp setpoint | C |  |  |
| AV-564 | IN | Plant requests | # | 0 |  |
| AV-565 | IN | Plant supply temperature | C | 20 |  |
| BV-223 | IN | Plant enable (schedule/OAT lockout) |  | 0 |  |
| AV-566 | PAR | Stage-up temperature deviation (Default Value - 3 K) | K | 3 |  |
| AV-567 | PAR | Stage-down recovery band (Default Value - 1 K) | K | 1 |  |
| AV-568 | PAR | Stage 1 enable delay (Default Value - 300 s) | s | 300 |  |
| AV-569 | PAR | Stage 1 disable delay (Default Value - 300 s) | s | 300 |  |
| AV-570 | PAR | Stage 2 on delay (Default Value - 600 s) | s | 600 |  |
| AV-571 | PAR | Stage 2 off delay (Default Value - 600 s) | s | 600 |  |
| AV-572 | PAR | Min on time (ASC, units UNCONFIRMED: seconds assumed) (Default Value - 300 s) | s | 300 |  |
| AV-573 | PAR | Min off time (ASC) (Default Value - 300 s) | s | 300 |  |
| AV-574 | PAR | Requests ignored (Default Value - 0 #) | # | 0 |  |
| BV-228 | OUT | Stage 1 command |  |  |  |
| BV-233 | OUT | Stage 2 command |  |  |  |
| AV-575 | scratch | Subtraction 10 |  |  |  |
| BV-224 | scratch | requests > I |  |  |  |
| BV-225 | scratch | plant wanted |  |  |  |
| BV-226 | scratch | DOM 40 |  |  |  |
| BV-227 | scratch | enable delay / disable delay |  |  |  |
| BV-229 | scratch | Tsup below SP by dev (on) / above SP+rec (off) |  |  |  |
| BV-230 | scratch | And 80 |  |  |  |
| BV-231 | scratch | DOM 90 |  |  |  |
| BV-232 | scratch | stage 2 on/off delays |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-110 | 11 |

## 3. Logic, step by step

1. Comparator(Plus = Tsp, Minus = Tsup, TDB = deviation, RDB = recovery); DOM/DOB; ASC(On, In, Off).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Plant enable (schedule/OAT lockout) | Output → BV-223 | | |
| main | — | Input | Plant requests | Output → AV-564 | | |
| main | — | Input | Plant supply temperature | Output → AV-565 | | |
| main | — | Input | Plant supply temp setpoint | Output → AV-555 | | |
| main | — | Input | Stage-up temperature deviation (Default Value - 3) | Output → AV-566 | | |
| main | — | Input | Stage-down recovery band (Default Value - 1) | Output → AV-567 | | |
| main | — | Input | Stage 1 enable delay (Default Value - 300) | Output → AV-568 | | |
| main | — | Input | Stage 1 disable delay (Default Value - 300) | Output → AV-569 | | |
| main | — | Input | Stage 2 on delay (Default Value - 600) | Output → AV-570 | | |
| main | — | Input | Stage 2 off delay (Default Value - 600) | Output → AV-571 | | |
| main | — | Input | Min on time (ASC, units UNCONFIRMED: seconds assumed) (Default Value - 300) | Output → AV-572 | | |
| main | — | Input | Min off time (ASC) (Default Value - 300) | Output → AV-573 | | |
| main | — | Input | Requests ignored (Default Value - 0) | Output → AV-574 | | |
| main | 10 | Subtraction |  | Input 1 → AV-564 |  |  |
|  |  |  |  | Input 2 → AV-574 |  |  |
|  |  |  |  | Output → AV-575 |  |  |
| main | 20 | Comparator | requests > I | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-575 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-224 |  |  |
| main | 30 | And | plant wanted | Input 1 → BV-223 |  |  |
|  |  |  |  | Input 2 → BV-224 |  |  |
|  |  |  |  | Output → BV-225 |  |  |
| main | 40 | DOM |  | Delay (sec) → AV-568 |  |  |
|  |  |  |  | Input → BV-225 |  |  |
|  |  |  |  | Output → BV-226 |  |  |
| main | 50 | DOB | enable delay / disable delay | Delay (sec) → AV-569 |  |  |
|  |  |  |  | Input → BV-226 |  |  |
|  |  |  |  | Output → BV-227 |  |  |
| main | — | Output | Stage 1 command | In → BV-228 | | |
| main | 60 | ASC | stage 1 min on/off | On → AV-572 |  |  |
|  |  |  |  | In → BV-227 |  |  |
|  |  |  |  | Off → AV-573 |  |  |
|  |  |  |  | Output → BV-228 |  |  |
| main | 70 | Comparator | Tsup below SP by dev (on) / above SP+rec (off) | Trigger DB → AV-566 |  |  |
|  |  |  |  | Plus Input → AV-555 |  |  |
|  |  |  |  | Minus Input → AV-565 |  |  |
|  |  |  |  | Reset DB → AV-567 |  |  |
|  |  |  |  | Output → BV-229 |  |  |
| main | 80 | And |  | Input 1 → BV-228 |  |  |
|  |  |  |  | Input 2 → BV-229 |  |  |
|  |  |  |  | Output → BV-230 |  |  |
| main | 90 | DOM |  | Delay (sec) → AV-570 |  |  |
|  |  |  |  | Input → BV-230 |  |  |
|  |  |  |  | Output → BV-231 |  |  |
| main | 100 | DOB | stage 2 on/off delays | Delay (sec) → AV-571 |  |  |
|  |  |  |  | Input → BV-231 |  |  |
|  |  |  |  | Output → BV-232 |  |  |
| main | — | Output | Stage 2 command | In → BV-233 | | |
| main | 110 | ASC | stage 2 min on/off | On → AV-572 |  |  |
|  |  |  |  | In → BV-232 |  |  |
|  |  |  |  | Off → AV-573 |  |  |
|  |  |  |  | Output → BV-233 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | enable, R 3, 58 vs 60 | stage 1 on after ~5 min |
| 2 | Tsup 55 | stage 2 on after ~10 min |
| 3 | Tsup 62 | stage 2 off after ~10 min |
| 4 | R 0 | stage 1 off after delays |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Lead/lag rotation, minimum-flow, return-water protection and N-stage logic are spec-only (see specs/99_spec_only_topics.md).
- Anti-Short-Cycle min on/off units are UNCONFIRMED (seconds assumed; plugin gaps.md item 5); use P864 >= 6.3.0 (ASC bug).
- Min on/off must also be enforced by the boiler's own controls.
- Validator: 11 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
