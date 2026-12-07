# G36 economizer (modulating, high-limit lockout) + OA damper arbitration  (`g36_economizer`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Economizer: modulating damper control, high-limit lockout, differential dry-bulb / enthalpy, and OA damper arbitration  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_economizer.zip` (+ `.spec.json`, `.points.json`)

Enables the economizer with fixed dry-bulb high limit, optional differential dry-bulb and optional differential enthalpy; modulates the OA damper from the AHU cooling demand loop; arbitrates minimum OA, fan-off and freeze trip into the OA damper command.

## 0. Requirements implemented

1. Enable only when: fan proven, not Warm-up, freeze level 1 inactive, OAT below the high limit (1 K hysteresis), differential dry-bulb (RAT - OAT > offset, optional) and differential enthalpy (RAh - OAh > offset, optional) pass; enable after a 10 min delay, disable immediately.
2. Cooling demand loop: PID on SAT vs SAT SP (direct), 0..100 %, zero when fan off.
3. Economizer enabled: OA damper = min position at loop 0 rising linearly to 100 % at loop = 'full at' (50 %); not enabled: minimum position.
4. Fan off: OA damper 0. Freeze trip: OA damper 0 (last block in the chain). Return damper = 100 - OA damper.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-121 | IN (shared) | Outdoor air temperature | C | 10 |  |
| AV-204 | IN (shared) | AHU supply air temperature (lower bound for DAT SP) | C | 13 |  |
| AV-379 | IN (shared) | Supply air temperature setpoint | C |  |  |
| AV-407 | IN (shared) | Minimum OA damper position | % | 0 |  |
| AV-414 | IN | Return air temperature | C | 23 |  |
| AV-415 | IN | OA enthalpy (compute with PT Enthalpy block) | kJ/kg | 0 |  |
| AV-416 | IN | RA enthalpy (compute with PT Enthalpy block) | kJ/kg | 0 |  |
| BV-167 | IN (shared) | Supply fan proven |  | 0 |  |
| BV-182 | IN (shared) | Freeze level 1 active (block econ, open HW valve) |  | 0 |  |
| BV-186 | IN (shared) | Freeze trip (latched: fan off, OA damper closed) |  | 0 |  |
| BV-189 | IN | AHU warm-up mode |  | 0 |  |
| AV-417 | PAR | Fixed dry-bulb high limit (Default Value - 24 C) | C | 24 | climate-zone dependent |
| AV-418 | PAR | Lockout hysteresis (Default Value - 1 K) | K | 1 |  |
| AV-419 | PAR | Differential offset (RAT - OAT must exceed) (Default Value - 0 K) | K | 0 |  |
| AV-420 | PAR | Enthalpy offset (Default Value - 0 kJ/kg) | kJ/kg | 0 |  |
| AV-421 | PAR | Enable delay (Default Value - 600 s) | s | 600 |  |
| AV-422 | PAR | Cooling loop Kp (Default Value - 25 units/K) | units/K | 25 |  |
| AV-423 | PAR | Cooling loop Ki (Default Value - 2 units/min/K) | units/min/K | 2 |  |
| AV-424 | PAR | Loop % at which econ is fully open (Default Value - 50 %) | % | 50 | typical sequencing; verify |
| BV-190 | PAR | Use differential dry-bulb (1/0) (Default Value - 1) |  | 1 |  |
| BV-191 | PAR | Use differential enthalpy (1/0) (Default Value - 0) |  | 0 |  |
| AV-431 | OUT | AHU cooling demand loop | % |  |  |
| AV-436 | OUT | OA damper command | % |  |  |
| AV-437 | OUT | Return damper command (complement) | % |  |  |
| BV-198 | OUT | Economizer enabled |  |  |  |
| AV-425 | scratch | RAT - OAT |  |  |  |
| AV-426 | scratch | RAh - OAh |  |  |  |
| AV-427 | scratch | Ki gated by fan run |  |  |  |
| AV-428 | scratch | cooling PID (E = SAT - SATsp) |  |  |  |
| AV-429 | scratch | 2P-LC 120 |  |  |  |
| AV-430 | scratch | clamp |  |  |  |
| AV-432 | scratch | econ damper: min..100 over loop 0..full |  |  |  |
| AV-433 | scratch | clamp |  |  |  |
| AV-434 | scratch | econ pos if enabled else min pos |  |  |  |
| AV-435 | scratch | closed when fan off |  |  |  |
| BV-192 | scratch | OAT below high limit (hyst) |  |  |  |
| BV-193 | scratch | RAT-OAT above offset (hyst) |  |  |  |
| BV-194 | scratch | RAh-OAh above offset |  |  |  |
| BV-195 | scratch | diff DB passes or unused |  |  |  |
| BV-196 | scratch | enthalpy passes or unused |  |  |  |
| BV-197 | scratch | economizer conditions |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-90 | 9 |
| loop | 100-140 | 5 |
| damper | 150-200 | 6 |

## 3. Logic, step by step

1. Comparators (TDB = hysteresis) for dry-bulb and differential; Or(NOT use_x, ok) for the optional tests; And of six conditions -> DOM(delay).
2. PID -> 2P-LC -> HLL -> Switch(fan) = cooling loop (exported).
3. 2P-LC(loop: min@0 .. 100@full) -> HLL(100, x, min) -> Switch(econ, x, min) -> Switch(fan, x, 0) -> Switch(trip, 0, x) = OA damper.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven | Output → BV-167 | | |
| main | — | Input | AHU warm-up mode | Output → BV-189 | | |
| main | — | Input | Outdoor air temperature | Output → AV-121 | | |
| main | — | Input | Return air temperature | Output → AV-414 | | |
| main | — | Input | Supply air temperature | Output → AV-204 | | |
| main | — | Input | SAT setpoint | Output → AV-379 | | |
| main | — | Input | OA enthalpy (compute with PT Enthalpy block) | Output → AV-415 | | |
| main | — | Input | RA enthalpy (compute with PT Enthalpy block) | Output → AV-416 | | |
| main | — | Input | Minimum OA damper position | Output → AV-407 | | |
| main | — | Input | Freeze level 1 | Output → BV-182 | | |
| main | — | Input | Freeze trip | Output → BV-186 | | |
| main | — | Input | Fixed dry-bulb high limit (Default Value - 24) | Output → AV-417 | | |
| main | — | Input | Lockout hysteresis (Default Value - 1) | Output → AV-418 | | |
| main | — | Input | Use differential dry-bulb (1/0) (Default Value - 1) | Output → BV-190 | | |
| main | — | Input | Differential offset (RAT - OAT must exceed) (Default Value - 0) | Output → AV-419 | | |
| main | — | Input | Use differential enthalpy (1/0) (Default Value - 0) | Output → BV-191 | | |
| main | — | Input | Enthalpy offset (Default Value - 0) | Output → AV-420 | | |
| main | — | Input | Enable delay (Default Value - 600) | Output → AV-421 | | |
| main | — | Input | Cooling loop Kp (Default Value - 25) | Output → AV-422 | | |
| main | — | Input | Cooling loop Ki (Default Value - 2) | Output → AV-423 | | |
| main | — | Input | Loop % at which econ is fully open (Default Value - 50) | Output → AV-424 | | |
| main | 10 | Comparator | OAT below high limit (hyst) | Trigger DB → AV-418 |  |  |
|  |  |  |  | Plus Input → AV-417 |  |  |
|  |  |  |  | Minus Input → AV-121 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-192 |  |  |
| main | 20 | Subtraction | RAT - OAT | Input 1 → AV-414 |  |  |
|  |  |  |  | Input 2 → AV-121 |  |  |
|  |  |  |  | Output → AV-425 |  |  |
| main | 30 | Comparator | RAT-OAT above offset (hyst) | Trigger DB → AV-418 |  |  |
|  |  |  |  | Plus Input → AV-425 |  |  |
|  |  |  |  | Minus Input → AV-419 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-193 |  |  |
| main | 40 | Subtraction | RAh - OAh | Input 1 → AV-416 |  |  |
|  |  |  |  | Input 2 → AV-415 |  |  |
|  |  |  |  | Output → AV-426 |  |  |
| main | 50 | Comparator | RAh-OAh above offset | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-426 |  |  |
|  |  |  |  | Minus Input → AV-420 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-194 |  |  |
| main | 60 | Or | diff DB passes or unused | Input 1 → BV-190 | ✓ |  |
|  |  |  |  | Input 2 → BV-193 |  |  |
|  |  |  |  | Output → BV-195 |  |  |
| main | 70 | Or | enthalpy passes or unused | Input 1 → BV-191 | ✓ |  |
|  |  |  |  | Input 2 → BV-194 |  |  |
|  |  |  |  | Output → BV-196 |  |  |
| main | 80 | And | economizer conditions | Input 1 → BV-167 |  |  |
|  |  |  |  | Input 2 → BV-189 | ✓ |  |
|  |  |  |  | Input 3 → BV-182 | ✓ |  |
|  |  |  |  | Input 4 → BV-192 |  |  |
|  |  |  |  | Input 5 → BV-195 |  |  |
|  |  |  |  | Input 6 → BV-196 |  |  |
|  |  |  |  | Output → BV-197 |  |  |
| main | — | Output | Economizer enabled | In → BV-198 | | |
| main | 90 | DOM | enable after delay, disable immediately | Delay (sec) → AV-421 |  |  |
|  |  |  |  | Input → BV-197 |  |  |
|  |  |  |  | Output → BV-198 |  |  |
| loop | 100 | Switch | Ki gated by fan run | Control → BV-167 |  |  |
|  |  |  |  | ON → AV-423 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-427 |  |  |
| loop | 110 | PID | cooling PID (E = SAT - SATsp) | Kp → AV-422 |  |  |
|  |  |  |  | Ki → AV-427 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-379 |  |  |
|  |  |  |  | FB → AV-204 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-428 |  |  |
| loop | 120 | 2P-LC |  | Input → AV-428 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-429 |  |  |
| loop | 130 | HLL | clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-429 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-430 |  |  |
| loop | — | Output | AHU cooling demand loop | In → AV-431 | | |
| loop | 140 | Switch | cooling loop (0 when off) | Control → BV-167 |  |  |
|  |  |  |  | ON → AV-430 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-431 |  |  |
| damper | 150 | 2P-LC | econ damper: min..100 over loop 0..full | Input → AV-431 |  |  |
|  |  |  |  | OUT1 → AV-407 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → AV-424 |  |  |
|  |  |  |  | Output → AV-432 |  |  |
| damper | 160 | HLL | clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-432 |  |  |
|  |  |  |  | Low Limit → AV-407 |  |  |
|  |  |  |  | Output → AV-433 |  |  |
| damper | 170 | Switch | econ pos if enabled else min pos | Control → BV-198 |  |  |
|  |  |  |  | ON → AV-433 |  |  |
|  |  |  |  | OFF → AV-407 |  |  |
|  |  |  |  | Output → AV-434 |  |  |
| damper | 180 | Switch | closed when fan off | Control → BV-167 |  |  |
|  |  |  |  | ON → AV-434 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-435 |  |  |
| damper | — | Output | OA damper command | In → AV-436 | | |
| damper | 190 | Switch | freeze trip closes OA damper (LAST) | Control → BV-186 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-435 |  |  |
|  |  |  |  | Output → AV-436 |  |  |
| damper | — | Output | Return damper command (complement) | In → AV-437 | | |
| damper | 200 | Subtraction | RA = 100 - OA | Input 1 → 100 |  |  |
|  |  |  |  | Input 2 → AV-436 |  |  |
|  |  |  |  | Output → AV-437 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | OAT 10, RAT 23, fan on, 700 s | econ_en = 1 |
| 2 | OAT 25 | econ_en = 0 next scan |
| 3 | SAT far above SP for 10 min | loop > 50, OA damper 100, RA damper 0 |
| 4 | freezestat = 1 | OA damper 0 (latched until reset) |
| 5 | fan off | OA damper 0 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Enthalpy: the Enthalpy block's stored type/pins were never seen in a sample file, so the generator cannot place it. Compute OA/RA enthalpy with the PT Enthalpy block by hand and point the oa_h / ra_h inputs at its outputs (spec-only step). Units/°C-°F selection UNCONFIRMED.
- Dry-bulb high limit (24 C) is climate-zone dependent; G36 tabulates limits - set per job.
- Coil sequencing (heating valve / cooling valve vs economizer over the loop range) is not generated; the loop is exported for that.
- 'Full at' = 50 % loop is a typical sequencing choice, UNVERIFIED against G36.
- Hardware: OA and RA dampers share the output; the complement is software only.
- Validator: 20 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
