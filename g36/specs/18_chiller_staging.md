# G36-style 2-stage chiller staging (simplified)  (`g36_chiller_staging`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Chiller staging (simplified two-stage, request- and temperature-based)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_chiller_staging.zip` (+ `.spec.json`, `.points.json`)

Same as the boiler version with the temperature sense reversed.

## 0. Requirements implemented

1. Stage 2 requested when Tsup - Tsp > deviation (3 K) for 10 min; releases when Tsup < Tsp - 1 K for 10 min.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-506 | IN (shared) | CHW supply temp setpoint | C |  |  |
| AV-576 | IN | Plant requests | # | 0 |  |
| AV-577 | IN | Plant supply temperature | C | 20 |  |
| BV-234 | IN | Plant enable (schedule/OAT lockout) |  | 0 |  |
| AV-578 | PAR | Stage-up temperature deviation (Default Value - 3 K) | K | 3 |  |
| AV-579 | PAR | Stage-down recovery band (Default Value - 1 K) | K | 1 |  |
| AV-580 | PAR | Stage 1 enable delay (Default Value - 300 s) | s | 300 |  |
| AV-581 | PAR | Stage 1 disable delay (Default Value - 300 s) | s | 300 |  |
| AV-582 | PAR | Stage 2 on delay (Default Value - 600 s) | s | 600 |  |
| AV-583 | PAR | Stage 2 off delay (Default Value - 600 s) | s | 600 |  |
| AV-584 | PAR | Min on time (ASC, units UNCONFIRMED: seconds assumed) (Default Value - 300 s) | s | 300 |  |
| AV-585 | PAR | Min off time (ASC) (Default Value - 300 s) | s | 300 |  |
| AV-586 | PAR | Requests ignored (Default Value - 0 #) | # | 0 |  |
| BV-239 | OUT | Stage 1 command |  |  |  |
| BV-244 | OUT | Stage 2 command |  |  |  |
| AV-587 | scratch | Subtraction 10 |  |  |  |
| BV-235 | scratch | requests > I |  |  |  |
| BV-236 | scratch | plant wanted |  |  |  |
| BV-237 | scratch | DOM 40 |  |  |  |
| BV-238 | scratch | enable delay / disable delay |  |  |  |
| BV-240 | scratch | Tsup above SP by dev (on) / below SP-rec (off) |  |  |  |
| BV-241 | scratch | And 80 |  |  |  |
| BV-242 | scratch | DOM 90 |  |  |  |
| BV-243 | scratch | stage 2 on/off delays |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-110 | 11 |

## 3. Logic, step by step

1. Comparator(Plus = Tsup, Minus = Tsp, TDB = deviation, RDB = recovery); DOM/DOB; ASC.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Plant enable (schedule/OAT lockout) | Output → BV-234 | | |
| main | — | Input | Plant requests | Output → AV-576 | | |
| main | — | Input | Plant supply temperature | Output → AV-577 | | |
| main | — | Input | Plant supply temp setpoint | Output → AV-506 | | |
| main | — | Input | Stage-up temperature deviation (Default Value - 3) | Output → AV-578 | | |
| main | — | Input | Stage-down recovery band (Default Value - 1) | Output → AV-579 | | |
| main | — | Input | Stage 1 enable delay (Default Value - 300) | Output → AV-580 | | |
| main | — | Input | Stage 1 disable delay (Default Value - 300) | Output → AV-581 | | |
| main | — | Input | Stage 2 on delay (Default Value - 600) | Output → AV-582 | | |
| main | — | Input | Stage 2 off delay (Default Value - 600) | Output → AV-583 | | |
| main | — | Input | Min on time (ASC, units UNCONFIRMED: seconds assumed) (Default Value - 300) | Output → AV-584 | | |
| main | — | Input | Min off time (ASC) (Default Value - 300) | Output → AV-585 | | |
| main | — | Input | Requests ignored (Default Value - 0) | Output → AV-586 | | |
| main | 10 | Subtraction |  | Input 1 → AV-576 |  |  |
|  |  |  |  | Input 2 → AV-586 |  |  |
|  |  |  |  | Output → AV-587 |  |  |
| main | 20 | Comparator | requests > I | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-587 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-235 |  |  |
| main | 30 | And | plant wanted | Input 1 → BV-234 |  |  |
|  |  |  |  | Input 2 → BV-235 |  |  |
|  |  |  |  | Output → BV-236 |  |  |
| main | 40 | DOM |  | Delay (sec) → AV-580 |  |  |
|  |  |  |  | Input → BV-236 |  |  |
|  |  |  |  | Output → BV-237 |  |  |
| main | 50 | DOB | enable delay / disable delay | Delay (sec) → AV-581 |  |  |
|  |  |  |  | Input → BV-237 |  |  |
|  |  |  |  | Output → BV-238 |  |  |
| main | — | Output | Stage 1 command | In → BV-239 | | |
| main | 60 | ASC | stage 1 min on/off | On → AV-584 |  |  |
|  |  |  |  | In → BV-238 |  |  |
|  |  |  |  | Off → AV-585 |  |  |
|  |  |  |  | Output → BV-239 |  |  |
| main | 70 | Comparator | Tsup above SP by dev (on) / below SP-rec (off) | Trigger DB → AV-578 |  |  |
|  |  |  |  | Plus Input → AV-577 |  |  |
|  |  |  |  | Minus Input → AV-506 |  |  |
|  |  |  |  | Reset DB → AV-579 |  |  |
|  |  |  |  | Output → BV-240 |  |  |
| main | 80 | And |  | Input 1 → BV-239 |  |  |
|  |  |  |  | Input 2 → BV-240 |  |  |
|  |  |  |  | Output → BV-241 |  |  |
| main | 90 | DOM |  | Delay (sec) → AV-582 |  |  |
|  |  |  |  | Input → BV-241 |  |  |
|  |  |  |  | Output → BV-242 |  |  |
| main | 100 | DOB | stage 2 on/off delays | Delay (sec) → AV-583 |  |  |
|  |  |  |  | Input → BV-242 |  |  |
|  |  |  |  | Output → BV-243 |  |  |
| main | — | Output | Stage 2 command | In → BV-244 | | |
| main | 110 | ASC | stage 2 min on/off | On → AV-584 |  |  |
|  |  |  |  | In → BV-243 |  |  |
|  |  |  |  | Off → AV-585 |  |  |
|  |  |  |  | Output → BV-244 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | enable, R 4, Tsup 7.0 vs 6.5 | stage 1 on, stage 2 off |
| 2 | Tsup 10.0 | stage 2 on after ~10 min |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- As the boiler version; real chiller staging should use plant load (flow x delta T) rather than temperature error alone - spec-only.
- Validator: 11 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
