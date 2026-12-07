# G36 zone request counting (cooling only)  (`g36_zone_requests_cooling_only`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Request counting: zone to AHU (cooling SAT requests and static-pressure requests), cooling-only box  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_zone_requests_cooling_only.zip` (+ `.spec.json`, `.points.json`)

Converts zone conditions to integer requests for the AHU T&R resets.

## 0. Requirements implemented

1. Cooling SAT requests: Tz > Tclg + 3 K for 2 min -> 2; else Tz > Tclg + 2 K for 2 min -> 1; else cooling loop > 95 % -> 1 until < 85 %.
2. Static-pressure requests: damper > 95 % (release < 85 %) AND airflow < 50 % of SP for 1 min -> 3; < 70 % -> 2; damper > 95 % alone for 1 min -> 1.
3. All requests forced to 0 while the zone is Unoccupied.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-120 | IN (shared) | Zone group temperature (avg or worst) | C | 21 |  |
| AV-168 | IN (shared) | Zone cooling setpoint | C | 0 |  |
| AV-169 | IN (shared) | Measured box airflow | L/s | 0 | airflow input (AI-97/99 style) |
| AV-182 | IN (shared) | Cooling loop | % | 0 |  |
| AV-191 | IN (shared) | Airflow setpoint | L/s | 0 |  |
| AV-201 | IN (shared) | Damper command | % | 0 |  |
| BV-126 | IN (shared) | Mode flag Unoccupied |  | 0 |  |
| AV-261 | PAR | Cooling req2: Tz above Tclg by (Default Value - 3 K) | K | 3 |  |
| AV-262 | PAR | Cooling req1: Tz above Tclg by (Default Value - 2 K) | K | 2 |  |
| AV-263 | PAR | Temperature request delay (Default Value - 120 s) | s | 120 |  |
| AV-264 | PAR | Temperature compare hysteresis (library addition) (Default Value - 0.3 K) | K | 0.3 |  |
| AV-265 | PAR | Loop/damper/valve request mid-band (Default Value - 90 %) | % | 90 | 95 on / 85 off = mid 90, band 5 |
| AV-266 | PAR | Loop/damper/valve request half-band (Default Value - 5 %) | % | 5 |  |
| AV-267 | PAR | Cooling-loop request delay (Default Value - 0 s) | s | 0 | GAP: verify whether G36 applies a delay |
| AV-268 | PAR | Airflow-ratio request delay (Default Value - 60 s) | s | 60 |  |
| AV-273 | OUT | Cooling SAT requests | # |  |  |
| AV-280 | OUT | Static pressure requests | # |  |  |
| AV-269 | scratch | Tz - Tclg |  |  |  |
| AV-270 | scratch | Multiplication 80 |  |  |  |
| AV-271 | scratch | HLL 90 |  |  |  |
| AV-272 | scratch | max(2*c2, c1, cl) |  |  |  |
| AV-274 | scratch | HLL 130 |  |  |  |
| AV-275 | scratch | Vact / Vsp |  |  |  |
| AV-276 | scratch | Multiplication 220 |  |  |  |
| AV-277 | scratch | Multiplication 230 |  |  |  |
| AV-278 | scratch | HLL 240 |  |  |  |
| AV-279 | scratch | max(3*a3, 2*a2, a1) |  |  |  |
| BV-134 | scratch | Comparator 20 |  |  |  |
| BV-135 | scratch | >3K for 2 min |  |  |  |
| BV-136 | scratch | Comparator 40 |  |  |  |
| BV-137 | scratch | >2K for 2 min |  |  |  |
| BV-138 | scratch | Comparator 60 |  |  |  |
| BV-139 | scratch | cooling loop >95 on / <85 off |  |  |  |
| BV-140 | scratch | damper >95 on / <85 off |  |  |  |
| BV-141 | scratch | ratio < 0.5 |  |  |  |
| BV-142 | scratch | ratio < 0.7 |  |  |  |
| BV-143 | scratch | And 170 |  |  |  |
| BV-144 | scratch | ratio<50% & damper>95 for 1 min |  |  |  |
| BV-145 | scratch | And 190 |  |  |  |
| BV-146 | scratch | ratio<70% & damper>95 for 1 min |  |  |  |
| BV-147 | scratch | damper>95 for 1 min |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| sat_requests | 10-110 | 11 |
| pressure_requests | 120-260 | 15 |

## 3. Logic, step by step

1. dT = Tz - Tclg; Comparators (threshold, hysteresis param) -> DOM(120 s) -> 2 x, 1 x; loop comparator with TDB = RDB = 5 about a 90 % mid -> on at 95, off at 85.
2. Combine with max() = HLL(9999, x, floor); multiply by NOT unoccupied.
3. Ratio = Division(Vact, max(Vsp, 1)); Comparator(0.5 > ratio) and (0.7 > ratio) with 0.02 release; And with damper flag; DOM(60 s); max(3a, 2b, c).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-120 | | |
| main | — | Input | Zone cooling setpoint | Output → AV-168 | | |
| main | — | Input | Zone unoccupied flag | Output → BV-126 | | |
| main | — | Input | Cooling loop | Output → AV-182 | | |
| main | — | Input | Damper command | Output → AV-201 | | |
| main | — | Input | Airflow setpoint | Output → AV-191 | | |
| main | — | Input | Measured airflow | Output → AV-169 | | |
| main | — | Input | Cooling req2: Tz above Tclg by (Default Value - 3) | Output → AV-261 | | |
| main | — | Input | Cooling req1: Tz above Tclg by (Default Value - 2) | Output → AV-262 | | |
| main | — | Input | Temperature request delay (Default Value - 120) | Output → AV-263 | | |
| main | — | Input | Temperature compare hysteresis (library addition) (Default Value - 0.3) | Output → AV-264 | | |
| main | — | Input | Loop/damper/valve request mid-band (Default Value - 90) | Output → AV-265 | | |
| main | — | Input | Loop/damper/valve request half-band (Default Value - 5) | Output → AV-266 | | |
| main | — | Input | Cooling-loop request delay (Default Value - 0) | Output → AV-267 | | |
| main | — | Input | Airflow-ratio request delay (Default Value - 60) | Output → AV-268 | | |
| sat_requests | 10 | Subtraction | Tz - Tclg | Input 1 → AV-120 |  |  |
|  |  |  |  | Input 2 → AV-168 |  |  |
|  |  |  |  | Output → AV-269 |  |  |
| sat_requests | 20 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-269 |  |  |
|  |  |  |  | Minus Input → AV-261 |  |  |
|  |  |  |  | Reset DB → AV-264 |  |  |
|  |  |  |  | Output → BV-134 |  |  |
| sat_requests | 30 | DOM | >3K for 2 min | Delay (sec) → AV-263 |  |  |
|  |  |  |  | Input → BV-134 |  |  |
|  |  |  |  | Output → BV-135 |  |  |
| sat_requests | 40 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-269 |  |  |
|  |  |  |  | Minus Input → AV-262 |  |  |
|  |  |  |  | Reset DB → AV-264 |  |  |
|  |  |  |  | Output → BV-136 |  |  |
| sat_requests | 50 | DOM | >2K for 2 min | Delay (sec) → AV-263 |  |  |
|  |  |  |  | Input → BV-136 |  |  |
|  |  |  |  | Output → BV-137 |  |  |
| sat_requests | 60 | Comparator |  | Trigger DB → AV-266 |  |  |
|  |  |  |  | Plus Input → AV-182 |  |  |
|  |  |  |  | Minus Input → AV-265 |  |  |
|  |  |  |  | Reset DB → AV-266 |  |  |
|  |  |  |  | Output → BV-138 |  |  |
| sat_requests | 70 | DOM | cooling loop >95 on / <85 off | Delay (sec) → AV-267 |  |  |
|  |  |  |  | Input → BV-138 |  |  |
|  |  |  |  | Output → BV-139 |  |  |
| sat_requests | 80 | Multiplication |  | Input → BV-135 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-270 |  |  |
| sat_requests | 90 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-270 |  |  |
|  |  |  |  | Low Limit → BV-137 |  |  |
|  |  |  |  | Output → AV-271 |  |  |
| sat_requests | 100 | HLL | max(2*c2, c1, cl) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-271 |  |  |
|  |  |  |  | Low Limit → BV-139 |  |  |
|  |  |  |  | Output → AV-272 |  |  |
| sat_requests | — | Output | Cooling SAT requests | In → AV-273 | | |
| sat_requests | 110 | Multiplication | zero when unoccupied | Input → AV-272 |  |  |
|  |  |  |  | Multiplier → BV-126 | ✓ |  |
|  |  |  |  | Output → AV-273 |  |  |
| pressure_requests | 120 | Comparator | damper >95 on / <85 off | Trigger DB → AV-266 |  |  |
|  |  |  |  | Plus Input → AV-201 |  |  |
|  |  |  |  | Minus Input → AV-265 |  |  |
|  |  |  |  | Reset DB → AV-266 |  |  |
|  |  |  |  | Output → BV-140 |  |  |
| pressure_requests | 130 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-191 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-274 |  |  |
| pressure_requests | 140 | Division | Vact / Vsp | Input → AV-169 |  |  |
|  |  |  |  | Divisor → AV-274 |  |  |
|  |  |  |  | Output → AV-275 |  |  |
| pressure_requests | 150 | Comparator | ratio < 0.5 | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → 0.5 |  |  |
|  |  |  |  | Minus Input → AV-275 |  |  |
|  |  |  |  | Reset DB → 0.02 |  |  |
|  |  |  |  | Output → BV-141 |  |  |
| pressure_requests | 160 | Comparator | ratio < 0.7 | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → 0.7 |  |  |
|  |  |  |  | Minus Input → AV-275 |  |  |
|  |  |  |  | Reset DB → 0.02 |  |  |
|  |  |  |  | Output → BV-142 |  |  |
| pressure_requests | 170 | And |  | Input 1 → BV-140 |  |  |
|  |  |  |  | Input 2 → BV-141 |  |  |
|  |  |  |  | Output → BV-143 |  |  |
| pressure_requests | 180 | DOM | ratio<50% & damper>95 for 1 min | Delay (sec) → AV-268 |  |  |
|  |  |  |  | Input → BV-143 |  |  |
|  |  |  |  | Output → BV-144 |  |  |
| pressure_requests | 190 | And |  | Input 1 → BV-140 |  |  |
|  |  |  |  | Input 2 → BV-142 |  |  |
|  |  |  |  | Output → BV-145 |  |  |
| pressure_requests | 200 | DOM | ratio<70% & damper>95 for 1 min | Delay (sec) → AV-268 |  |  |
|  |  |  |  | Input → BV-145 |  |  |
|  |  |  |  | Output → BV-146 |  |  |
| pressure_requests | 210 | DOM | damper>95 for 1 min | Delay (sec) → AV-268 |  |  |
|  |  |  |  | Input → BV-140 |  |  |
|  |  |  |  | Output → BV-147 |  |  |
| pressure_requests | 220 | Multiplication |  | Input → BV-144 |  |  |
|  |  |  |  | Multiplier → 3 |  |  |
|  |  |  |  | Output → AV-276 |  |  |
| pressure_requests | 230 | Multiplication |  | Input → BV-146 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-277 |  |  |
| pressure_requests | 240 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-276 |  |  |
|  |  |  |  | Low Limit → AV-277 |  |  |
|  |  |  |  | Output → AV-278 |  |  |
| pressure_requests | 250 | HLL | max(3*a3, 2*a2, a1) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-278 |  |  |
|  |  |  |  | Low Limit → BV-147 |  |  |
|  |  |  |  | Output → AV-279 |  |  |
| pressure_requests | — | Output | Static pressure requests | In → AV-280 | | |
| pressure_requests | 260 | Multiplication | zero when unoccupied | Input → AV-279 |  |  |
|  |  |  |  | Multiplier → BV-126 | ✓ |  |
|  |  |  |  | Output → AV-280 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | Tz = Tclg + 3.5 for > 2 min | r_sat = 2 |
| 2 | damper > 95 %, Vact = 0.2 x Vsp for > 60 s | r_p = 3 |
| 3 | Vact = 0.6 x Vsp | r_p = 2 |
| 4 | unoccupied | r_sat = r_p = 0 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Thresholds (3 K/2 K, 95/85 %, 50/70 %, delays 2 min/1 min) are the commonly published G36 values recalled by the author, NOT checked against the licensed text.
- Whether the cooling-loop 95 % request carries a time delay is UNVERIFIED (parameter defaults to 0 s). DOM with Delay 0 is UNCONFIRMED on the engine; if it misbehaves replace that DOM by a Transfer.
- The temperature comparators carry a 0.3 K release hysteresis that is a library addition, not in G36.
- Requests are suppressed only in Unoccupied mode (G36 may also suppress during other modes - UNVERIFIED).
- Validator: 26 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
