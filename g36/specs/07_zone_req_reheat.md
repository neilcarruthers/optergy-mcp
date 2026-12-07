# G36 zone request counting (reheat)  (`g36_zone_requests_reheat`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Request counting: zone to AHU/plant (cooling SAT, static pressure and hot-water requests), reheat box  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_zone_requests_reheat.zip` (+ `.spec.json`, `.points.json`)

As the cooling-only variant plus hot-water requests for the HW plant reset.

## 0. Requirements implemented

1. Cooling SAT and static-pressure requests exactly as the cooling-only variant.
2. HW requests: DAT more than 17 K below DAT SP for 5 min -> 3; more than 8 K for 5 min -> 2; reheat valve > 95 % (release < 85 %) -> 1.
3. All requests zero while Unoccupied.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-120 | IN (shared) | Zone group temperature (avg or worst) | C | 21 |  |
| AV-168 | IN (shared) | Zone cooling setpoint | C | 0 |  |
| AV-202 | IN (shared) | Measured box airflow | L/s | 0 | airflow input (AI-97/99 style) |
| AV-224 | IN (shared) | Cooling loop | % | 0 |  |
| AV-243 | IN (shared) | Airflow setpoint | L/s | 0 |  |
| AV-253 | IN (shared) | Damper command | % | 0 |  |
| AV-255 | IN (shared) | Discharge air temp setpoint | C | 0 |  |
| AV-260 | IN (shared) | Reheat valve command | % | 0 |  |
| AV-301 | IN | Discharge air temperature | C | 0 |  |
| BV-126 | IN (shared) | Mode flag Unoccupied |  | 0 |  |
| AV-281 | PAR | Cooling req2: Tz above Tclg by (Default Value - 3 K) | K | 3 |  |
| AV-282 | PAR | Cooling req1: Tz above Tclg by (Default Value - 2 K) | K | 2 |  |
| AV-283 | PAR | Temperature request delay (Default Value - 120 s) | s | 120 |  |
| AV-284 | PAR | Temperature compare hysteresis (library addition) (Default Value - 0.3 K) | K | 0.3 |  |
| AV-285 | PAR | Loop/damper/valve request mid-band (Default Value - 90 %) | % | 90 | 95 on / 85 off = mid 90, band 5 |
| AV-286 | PAR | Loop/damper/valve request half-band (Default Value - 5 %) | % | 5 |  |
| AV-287 | PAR | Cooling-loop request delay (Default Value - 0 s) | s | 0 | GAP: verify whether G36 applies a delay |
| AV-288 | PAR | Airflow-ratio request delay (Default Value - 60 s) | s | 60 |  |
| AV-302 | PAR | HW req3: DAT below SP by (Default Value - 17 K) | K | 17 |  |
| AV-303 | PAR | HW req2: DAT below SP by (Default Value - 8 K) | K | 8 |  |
| AV-304 | PAR | HW temp request delay (Default Value - 300 s) | s | 300 |  |
| AV-293 | OUT | Cooling SAT requests | # |  |  |
| AV-300 | OUT | Static pressure requests | # |  |  |
| AV-310 | OUT | Hot-water requests | # |  |  |
| AV-289 | scratch | Tz - Tclg |  |  |  |
| AV-290 | scratch | Multiplication 80 |  |  |  |
| AV-291 | scratch | HLL 90 |  |  |  |
| AV-292 | scratch | max(2*c2, c1, cl) |  |  |  |
| AV-294 | scratch | HLL 130 |  |  |  |
| AV-295 | scratch | Vact / Vsp |  |  |  |
| AV-296 | scratch | Multiplication 220 |  |  |  |
| AV-297 | scratch | Multiplication 230 |  |  |  |
| AV-298 | scratch | HLL 240 |  |  |  |
| AV-299 | scratch | max(3*a3, 2*a2, a1) |  |  |  |
| AV-305 | scratch | DATsp - DAT |  |  |  |
| AV-306 | scratch | Multiplication 330 |  |  |  |
| AV-307 | scratch | Multiplication 340 |  |  |  |
| AV-308 | scratch | HLL 350 |  |  |  |
| AV-309 | scratch | max(3*h3, 2*h2, h1) |  |  |  |
| BV-148 | scratch | Comparator 20 |  |  |  |
| BV-149 | scratch | >3K for 2 min |  |  |  |
| BV-150 | scratch | Comparator 40 |  |  |  |
| BV-151 | scratch | >2K for 2 min |  |  |  |
| BV-152 | scratch | Comparator 60 |  |  |  |
| BV-153 | scratch | cooling loop >95 on / <85 off |  |  |  |
| BV-154 | scratch | damper >95 on / <85 off |  |  |  |
| BV-155 | scratch | ratio < 0.5 |  |  |  |
| BV-156 | scratch | ratio < 0.7 |  |  |  |
| BV-157 | scratch | And 170 |  |  |  |
| BV-158 | scratch | ratio<50% & damper>95 for 1 min |  |  |  |
| BV-159 | scratch | And 190 |  |  |  |
| BV-160 | scratch | ratio<70% & damper>95 for 1 min |  |  |  |
| BV-161 | scratch | damper>95 for 1 min |  |  |  |
| BV-162 | scratch | Comparator 280 |  |  |  |
| BV-163 | scratch | DAT 17K low for 5 min |  |  |  |
| BV-164 | scratch | Comparator 300 |  |  |  |
| BV-165 | scratch | DAT 8K low for 5 min |  |  |  |
| BV-166 | scratch | valve >95 on / <85 off |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| sat_requests | 10-110 | 11 |
| pressure_requests | 120-260 | 15 |
| hw_requests | 270-370 | 11 |

## 3. Logic, step by step

1. See cooling-only variant; HW page: dd = DATsp - DAT; Comparators -> DOM(300 s); valve comparator 95/85; max(3a, 2b, c) x NOT unoccupied.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-120 | | |
| main | — | Input | Zone cooling setpoint | Output → AV-168 | | |
| main | — | Input | Zone unoccupied flag | Output → BV-126 | | |
| main | — | Input | Cooling loop | Output → AV-224 | | |
| main | — | Input | Damper command | Output → AV-253 | | |
| main | — | Input | Airflow setpoint | Output → AV-243 | | |
| main | — | Input | Measured airflow | Output → AV-202 | | |
| main | — | Input | Cooling req2: Tz above Tclg by (Default Value - 3) | Output → AV-281 | | |
| main | — | Input | Cooling req1: Tz above Tclg by (Default Value - 2) | Output → AV-282 | | |
| main | — | Input | Temperature request delay (Default Value - 120) | Output → AV-283 | | |
| main | — | Input | Temperature compare hysteresis (library addition) (Default Value - 0.3) | Output → AV-284 | | |
| main | — | Input | Loop/damper/valve request mid-band (Default Value - 90) | Output → AV-285 | | |
| main | — | Input | Loop/damper/valve request half-band (Default Value - 5) | Output → AV-286 | | |
| main | — | Input | Cooling-loop request delay (Default Value - 0) | Output → AV-287 | | |
| main | — | Input | Airflow-ratio request delay (Default Value - 60) | Output → AV-288 | | |
| sat_requests | 10 | Subtraction | Tz - Tclg | Input 1 → AV-120 |  |  |
|  |  |  |  | Input 2 → AV-168 |  |  |
|  |  |  |  | Output → AV-289 |  |  |
| sat_requests | 20 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-289 |  |  |
|  |  |  |  | Minus Input → AV-281 |  |  |
|  |  |  |  | Reset DB → AV-284 |  |  |
|  |  |  |  | Output → BV-148 |  |  |
| sat_requests | 30 | DOM | >3K for 2 min | Delay (sec) → AV-283 |  |  |
|  |  |  |  | Input → BV-148 |  |  |
|  |  |  |  | Output → BV-149 |  |  |
| sat_requests | 40 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-289 |  |  |
|  |  |  |  | Minus Input → AV-282 |  |  |
|  |  |  |  | Reset DB → AV-284 |  |  |
|  |  |  |  | Output → BV-150 |  |  |
| sat_requests | 50 | DOM | >2K for 2 min | Delay (sec) → AV-283 |  |  |
|  |  |  |  | Input → BV-150 |  |  |
|  |  |  |  | Output → BV-151 |  |  |
| sat_requests | 60 | Comparator |  | Trigger DB → AV-286 |  |  |
|  |  |  |  | Plus Input → AV-224 |  |  |
|  |  |  |  | Minus Input → AV-285 |  |  |
|  |  |  |  | Reset DB → AV-286 |  |  |
|  |  |  |  | Output → BV-152 |  |  |
| sat_requests | 70 | DOM | cooling loop >95 on / <85 off | Delay (sec) → AV-287 |  |  |
|  |  |  |  | Input → BV-152 |  |  |
|  |  |  |  | Output → BV-153 |  |  |
| sat_requests | 80 | Multiplication |  | Input → BV-149 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-290 |  |  |
| sat_requests | 90 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-290 |  |  |
|  |  |  |  | Low Limit → BV-151 |  |  |
|  |  |  |  | Output → AV-291 |  |  |
| sat_requests | 100 | HLL | max(2*c2, c1, cl) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-291 |  |  |
|  |  |  |  | Low Limit → BV-153 |  |  |
|  |  |  |  | Output → AV-292 |  |  |
| sat_requests | — | Output | Cooling SAT requests | In → AV-293 | | |
| sat_requests | 110 | Multiplication | zero when unoccupied | Input → AV-292 |  |  |
|  |  |  |  | Multiplier → BV-126 | ✓ |  |
|  |  |  |  | Output → AV-293 |  |  |
| pressure_requests | 120 | Comparator | damper >95 on / <85 off | Trigger DB → AV-286 |  |  |
|  |  |  |  | Plus Input → AV-253 |  |  |
|  |  |  |  | Minus Input → AV-285 |  |  |
|  |  |  |  | Reset DB → AV-286 |  |  |
|  |  |  |  | Output → BV-154 |  |  |
| pressure_requests | 130 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-243 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-294 |  |  |
| pressure_requests | 140 | Division | Vact / Vsp | Input → AV-202 |  |  |
|  |  |  |  | Divisor → AV-294 |  |  |
|  |  |  |  | Output → AV-295 |  |  |
| pressure_requests | 150 | Comparator | ratio < 0.5 | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → 0.5 |  |  |
|  |  |  |  | Minus Input → AV-295 |  |  |
|  |  |  |  | Reset DB → 0.02 |  |  |
|  |  |  |  | Output → BV-155 |  |  |
| pressure_requests | 160 | Comparator | ratio < 0.7 | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → 0.7 |  |  |
|  |  |  |  | Minus Input → AV-295 |  |  |
|  |  |  |  | Reset DB → 0.02 |  |  |
|  |  |  |  | Output → BV-156 |  |  |
| pressure_requests | 170 | And |  | Input 1 → BV-154 |  |  |
|  |  |  |  | Input 2 → BV-155 |  |  |
|  |  |  |  | Output → BV-157 |  |  |
| pressure_requests | 180 | DOM | ratio<50% & damper>95 for 1 min | Delay (sec) → AV-288 |  |  |
|  |  |  |  | Input → BV-157 |  |  |
|  |  |  |  | Output → BV-158 |  |  |
| pressure_requests | 190 | And |  | Input 1 → BV-154 |  |  |
|  |  |  |  | Input 2 → BV-156 |  |  |
|  |  |  |  | Output → BV-159 |  |  |
| pressure_requests | 200 | DOM | ratio<70% & damper>95 for 1 min | Delay (sec) → AV-288 |  |  |
|  |  |  |  | Input → BV-159 |  |  |
|  |  |  |  | Output → BV-160 |  |  |
| pressure_requests | 210 | DOM | damper>95 for 1 min | Delay (sec) → AV-288 |  |  |
|  |  |  |  | Input → BV-154 |  |  |
|  |  |  |  | Output → BV-161 |  |  |
| pressure_requests | 220 | Multiplication |  | Input → BV-158 |  |  |
|  |  |  |  | Multiplier → 3 |  |  |
|  |  |  |  | Output → AV-296 |  |  |
| pressure_requests | 230 | Multiplication |  | Input → BV-160 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-297 |  |  |
| pressure_requests | 240 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-296 |  |  |
|  |  |  |  | Low Limit → AV-297 |  |  |
|  |  |  |  | Output → AV-298 |  |  |
| pressure_requests | 250 | HLL | max(3*a3, 2*a2, a1) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-298 |  |  |
|  |  |  |  | Low Limit → BV-161 |  |  |
|  |  |  |  | Output → AV-299 |  |  |
| pressure_requests | — | Output | Static pressure requests | In → AV-300 | | |
| pressure_requests | 260 | Multiplication | zero when unoccupied | Input → AV-299 |  |  |
|  |  |  |  | Multiplier → BV-126 | ✓ |  |
|  |  |  |  | Output → AV-300 |  |  |
| hw_requests | — | Input | DAT setpoint | Output → AV-255 | | |
| hw_requests | — | Input | Discharge air temperature | Output → AV-301 | | |
| hw_requests | — | Input | Reheat valve command | Output → AV-260 | | |
| hw_requests | — | Input | HW req3: DAT below SP by (Default Value - 17) | Output → AV-302 | | |
| hw_requests | — | Input | HW req2: DAT below SP by (Default Value - 8) | Output → AV-303 | | |
| hw_requests | — | Input | HW temp request delay (Default Value - 300) | Output → AV-304 | | |
| hw_requests | 270 | Subtraction | DATsp - DAT | Input 1 → AV-255 |  |  |
|  |  |  |  | Input 2 → AV-301 |  |  |
|  |  |  |  | Output → AV-305 |  |  |
| hw_requests | 280 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-305 |  |  |
|  |  |  |  | Minus Input → AV-302 |  |  |
|  |  |  |  | Reset DB → AV-284 |  |  |
|  |  |  |  | Output → BV-162 |  |  |
| hw_requests | 290 | DOM | DAT 17K low for 5 min | Delay (sec) → AV-304 |  |  |
|  |  |  |  | Input → BV-162 |  |  |
|  |  |  |  | Output → BV-163 |  |  |
| hw_requests | 300 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-305 |  |  |
|  |  |  |  | Minus Input → AV-303 |  |  |
|  |  |  |  | Reset DB → AV-284 |  |  |
|  |  |  |  | Output → BV-164 |  |  |
| hw_requests | 310 | DOM | DAT 8K low for 5 min | Delay (sec) → AV-304 |  |  |
|  |  |  |  | Input → BV-164 |  |  |
|  |  |  |  | Output → BV-165 |  |  |
| hw_requests | 320 | Comparator | valve >95 on / <85 off | Trigger DB → AV-286 |  |  |
|  |  |  |  | Plus Input → AV-260 |  |  |
|  |  |  |  | Minus Input → AV-285 |  |  |
|  |  |  |  | Reset DB → AV-286 |  |  |
|  |  |  |  | Output → BV-166 |  |  |
| hw_requests | 330 | Multiplication |  | Input → BV-163 |  |  |
|  |  |  |  | Multiplier → 3 |  |  |
|  |  |  |  | Output → AV-306 |  |  |
| hw_requests | 340 | Multiplication |  | Input → BV-165 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-307 |  |  |
| hw_requests | 350 | HLL |  | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-306 |  |  |
|  |  |  |  | Low Limit → AV-307 |  |  |
|  |  |  |  | Output → AV-308 |  |  |
| hw_requests | 360 | HLL | max(3*h3, 2*h2, h1) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-308 |  |  |
|  |  |  |  | Low Limit → BV-166 |  |  |
|  |  |  |  | Output → AV-309 |  |  |
| hw_requests | — | Output | Hot-water requests | In → AV-310 | | |
| hw_requests | 370 | Multiplication | zero when unoccupied | Input → AV-309 |  |  |
|  |  |  |  | Multiplier → BV-126 | ✓ |  |
|  |  |  |  | Output → AV-310 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | valve > 95 % | r_hw = 1 |
| 2 | DAT 18 K below SP for 5 min | r_hw = 3 |
| 3 | DAT 9 K below SP for 5 min | r_hw = 2 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- As the cooling-only variant; HW thresholds UNVERIFIED against the licensed text.
- Validator: 37 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
