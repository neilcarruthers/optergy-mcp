# G36 mixed-air low limit / freeze protection (simplified)  (`g36_freeze_protect`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Mixed-air low limit / freeze protection (simplified two-level version)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_freeze_protect.zip` (+ `.spec.json`, `.points.json`)

Level 1 blocks the economizer and requests the HW coil open; Level 2 (or a hardware freezestat) latches a trip that closes the OA damper. This is NOT the full staged G36 freeze-protection sequence.

## 0. Requirements implemented

1. L1: MAT < 4.4 C for 5 min with fan running (1 K release hysteresis).
2. L2: MAT < 2.0 C for 15 min, or hardware freezestat, latches a trip until operator reset (reset wins).
3. Outputs: L1 flag, trip flag, 'open HW coil' request (L1 or trip).

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-408 | IN | Mixed air temperature | C | 15 |  |
| BV-167 | IN (shared) | Supply fan proven |  | 0 |  |
| BV-178 | IN | Hardware freezestat tripped (1 = trip) |  | 0 |  |
| BV-179 | IN | Operator reset (1 = reset) |  | 0 |  |
| AV-409 | PAR | Level 1 MAT limit (Default Value - 4.4 C) | C | 4.4 | placeholder; G36 uses staged limits (GAP) |
| AV-410 | PAR | Level 2 trip MAT limit (Default Value - 2.0 C) | C | 2.0 |  |
| AV-411 | PAR | Level 1 delay (Default Value - 300 s) | s | 300 |  |
| AV-412 | PAR | Level 2 delay (Default Value - 900 s) | s | 900 |  |
| AV-413 | PAR | Hysteresis (Default Value - 1 K) | K | 1 |  |
| BV-182 | OUT | Freeze level 1 active (block econ, open HW valve) |  |  |  |
| BV-186 | OUT | Freeze trip (latched: fan off, OA damper closed) |  |  |  |
| BV-188 | OUT | Open HW coil to 100 % request |  |  |  |
| BV-180 | scratch | MAT below T1 |  |  |  |
| BV-181 | scratch | MAT below T2 |  |  |  |
| BV-183 | scratch | And 30 |  |  |  |
| BV-184 | scratch | And 50 |  |  |  |
| BV-185 | scratch | L2 after delay |  |  |  |
| BV-187 | scratch | Or 70 |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-90 | 9 |

## 3. Logic, step by step

1. Comparator(limit, MAT) with RDB hysteresis -> And(fan run) -> DOM(delay).
2. Latch Gate SET = Or(L2, freezestat), RESET = operator reset; Or(L1, trip) = HW open request.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven | Output → BV-167 | | |
| main | — | Input | Mixed air temperature | Output → AV-408 | | |
| main | — | Input | Hardware freezestat tripped (1 = trip) | Output → BV-178 | | |
| main | — | Input | Operator reset (1 = reset) | Output → BV-179 | | |
| main | — | Input | Level 1 MAT limit (Default Value - 4.4) | Output → AV-409 | | |
| main | — | Input | Level 2 trip MAT limit (Default Value - 2.0) | Output → AV-410 | | |
| main | — | Input | Level 1 delay (Default Value - 300) | Output → AV-411 | | |
| main | — | Input | Level 2 delay (Default Value - 900) | Output → AV-412 | | |
| main | — | Input | Hysteresis (Default Value - 1) | Output → AV-413 | | |
| main | 10 | Comparator | MAT below T1 | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-409 |  |  |
|  |  |  |  | Minus Input → AV-408 |  |  |
|  |  |  |  | Reset DB → AV-413 |  |  |
|  |  |  |  | Output → BV-180 |  |  |
| main | 20 | Comparator | MAT below T2 | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-410 |  |  |
|  |  |  |  | Minus Input → AV-408 |  |  |
|  |  |  |  | Reset DB → AV-413 |  |  |
|  |  |  |  | Output → BV-181 |  |  |
| main | — | Output | Freeze level 1 active (block econ, open HW valve) | In → BV-182 | | |
| main | 30 | And |  | Input 1 → BV-167 |  |  |
|  |  |  |  | Input 2 → BV-180 |  |  |
|  |  |  |  | Output → BV-183 |  |  |
| main | 40 | DOM | L1 after delay | Delay (sec) → AV-411 |  |  |
|  |  |  |  | Input → BV-183 |  |  |
|  |  |  |  | Output → BV-182 |  |  |
| main | 50 | And |  | Input 1 → BV-167 |  |  |
|  |  |  |  | Input 2 → BV-181 |  |  |
|  |  |  |  | Output → BV-184 |  |  |
| main | 60 | DOM | L2 after delay | Delay (sec) → AV-412 |  |  |
|  |  |  |  | Input → BV-184 |  |  |
|  |  |  |  | Output → BV-185 |  |  |
| main | — | Output | Freeze trip (latched: fan off, OA damper closed) | In → BV-186 | | |
| main | 70 | Or |  | Input 1 → BV-185 |  |  |
|  |  |  |  | Input 2 → BV-178 |  |  |
|  |  |  |  | Output → BV-187 |  |  |
| main | 80 | Latch | trip latch (reset wins) | SET → BV-187 |  |  |
|  |  |  |  | RESET → BV-179 |  |  |
|  |  |  |  | Output → BV-186 |  |  |
| main | — | Output | Open HW coil to 100 % request | In → BV-188 | | |
| main | 90 | Or | HW open request | Input 1 → BV-182 |  |  |
|  |  |  |  | Input 2 → BV-186 |  |  |
|  |  |  |  | Output → BV-188 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | MAT 3.0 for 310 s | L1 = 1, trip 0, hw_open 1 |
| 2 | MAT 1.0 for 910 s | trip = 1 |
| 3 | MAT 20 | trip stays 1 |
| 4 | reset = 1 | trip = 0 |
| 5 | freezestat = 1 | trip = 1 at once |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- G36 uses multiple freeze-protection stages with defined temperatures, SAT-based triggers and actions (fan shutdown, valve positions, alarm levels). The levels and times here are PLACEHOLDERS; do not treat as G36-compliant. Always keep a hardwired freezestat.
- Safety ordering: the OA damper close is the LAST switch in g36_economizer so no override can bypass it (plugin rule); the supply-fan shutdown action is NOT generated (wire the trip BV into the fan enable chain by hand).
- Latch retention across a power cycle is UNCONFIRMED (plugin gaps.md item 3).
- Validator: 9 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
