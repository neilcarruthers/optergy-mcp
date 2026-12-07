# G36 zone temperature alarms with delay and suppression  (`g36_alarm_suppress`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Alarm time delay and suppression (zone high/low temperature alarms)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_alarm_suppress.zip` (+ `.spec.json`, `.points.json`)

Zone temperature alarms with a delay, suppressed for a time after any setpoint or mode change, and disabled when unoccupied or the enable input is off.

## 0. Requirements implemented

1. High alarm: Tz > Tclg + 3 K for 10 min (0.5 K release); low alarm: Tz < Thtg - 3 K for 10 min.
2. Suppress both for 30 min after any change in Tclg, Thtg or zone mode (change detected by comparing with the previous scan value); initial power-up counts as a change.
3. No alarms in Unoccupied mode or when the enable input is 0.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-120 | IN (shared) | Zone group temperature (avg or worst) | C | 21 |  |
| AV-159 | IN (shared) | Zone mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 0 |  |
| AV-165 | IN (shared) | Zone heating setpoint | C | 0 |  |
| AV-168 | IN (shared) | Zone cooling setpoint | C | 0 |  |
| BV-126 | IN (shared) | Mode flag Unoccupied |  | 0 |  |
| BV-245 | IN | Alarm enable (e.g. AHU running) |  | 1 |  |
| AV-588 | PAR | Alarm deviation from setpoint (Default Value - 3 K) | K | 3 |  |
| AV-589 | PAR | Alarm delay (Default Value - 600 s) | s | 600 |  |
| AV-590 | PAR | Suppress time after SP/mode change (Default Value - 1800 s) | s | 1800 |  |
| AV-591 | PAR | Change detect threshold (Default Value - 0.1 K / mode step) | K / mode step | 0.1 |  |
| AV-592 | PAR | Alarm clear hysteresis (Default Value - 0.5 K) | K | 0.5 |  |
| BV-250 | OUT | Alarms suppressed |  |  |  |
| BV-253 | OUT | Zone high temperature alarm |  |  |  |
| BV-256 | OUT | Zone low temperature alarm |  |  |  |
| AV-593 | scratch | previous Tclg |  |  |  |
| AV-594 | scratch | Tclg - previous |  |  |  |
| AV-595 | scratch | Multiplication 20 |  |  |  |
| AV-596 | scratch | |Tclg change| |  |  |  |
| AV-597 | scratch | previous Thtg |  |  |  |
| AV-598 | scratch | Thtg - previous |  |  |  |
| AV-599 | scratch | Multiplication 60 |  |  |  |
| AV-600 | scratch | |Thtg change| |  |  |  |
| AV-601 | scratch | previous mode |  |  |  |
| AV-602 | scratch | mode - previous |  |  |  |
| AV-603 | scratch | Multiplication 100 |  |  |  |
| AV-604 | scratch | |mode change| |  |  |  |
| AV-605 | scratch | Addition 160 |  |  |  |
| AV-606 | scratch | Subtraction 200 |  |  |  |
| BV-246 | scratch | Tclg changed |  |  |  |
| BV-247 | scratch | Thtg changed |  |  |  |
| BV-248 | scratch | mode changed |  |  |  |
| BV-249 | scratch | any setpoint/mode change |  |  |  |
| BV-251 | scratch | alarm armed |  |  |  |
| BV-252 | scratch | Tz > Tclg + dev |  |  |  |
| BV-254 | scratch | And 180 |  |  |  |
| BV-255 | scratch | Tz < Thtg - dev |  |  |  |
| BV-257 | scratch | And 220 |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| suppress | 10-140 | 14 |
| alarms | 150-230 | 9 |
| history | 240-260 | 3 |

## 3. Logic, step by step

1. For each tracked value: Subtraction(cur, prev) -> abs via HLL(9999, d, -d) -> Comparator(> threshold). Or of the three -> DOB(suppress time) = suppressed.
2. Alarm: Comparator -> And(armed) -> DOM(delay). Previous-value Transfer blocks are LAST in sequence (read-before-write is the intended mechanism).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-120 | | |
| main | — | Input | Zone cooling setpoint | Output → AV-168 | | |
| main | — | Input | Zone heating setpoint | Output → AV-165 | | |
| main | — | Input | Zone mode | Output → AV-159 | | |
| main | — | Input | Zone unoccupied flag | Output → BV-126 | | |
| main | — | Input | Alarm enable (e.g. AHU running) | Output → BV-245 | | |
| main | — | Input | Alarm deviation from setpoint (Default Value - 3) | Output → AV-588 | | |
| main | — | Input | Alarm delay (Default Value - 600) | Output → AV-589 | | |
| main | — | Input | Suppress time after SP/mode change (Default Value - 1800) | Output → AV-590 | | |
| main | — | Input | Change detect threshold (Default Value - 0.1) | Output → AV-591 | | |
| main | — | Input | Alarm clear hysteresis (Default Value - 0.5) | Output → AV-592 | | |
| suppress | 10 | Subtraction | Tclg - previous | Input 1 → AV-168 |  |  |
|  |  |  |  | Input 2 → AV-593 |  |  |
|  |  |  |  | Output → AV-594 |  |  |
| suppress | 20 | Multiplication |  | Input → AV-594 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-595 |  |  |
| suppress | 30 | HLL | |Tclg change| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-594 |  |  |
|  |  |  |  | Low Limit → AV-595 |  |  |
|  |  |  |  | Output → AV-596 |  |  |
| suppress | 40 | Comparator | Tclg changed | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-596 |  |  |
|  |  |  |  | Minus Input → AV-591 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-246 |  |  |
| suppress | 50 | Subtraction | Thtg - previous | Input 1 → AV-165 |  |  |
|  |  |  |  | Input 2 → AV-597 |  |  |
|  |  |  |  | Output → AV-598 |  |  |
| suppress | 60 | Multiplication |  | Input → AV-598 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-599 |  |  |
| suppress | 70 | HLL | |Thtg change| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-598 |  |  |
|  |  |  |  | Low Limit → AV-599 |  |  |
|  |  |  |  | Output → AV-600 |  |  |
| suppress | 80 | Comparator | Thtg changed | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-600 |  |  |
|  |  |  |  | Minus Input → AV-591 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-247 |  |  |
| suppress | 90 | Subtraction | mode - previous | Input 1 → AV-159 |  |  |
|  |  |  |  | Input 2 → AV-601 |  |  |
|  |  |  |  | Output → AV-602 |  |  |
| suppress | 100 | Multiplication |  | Input → AV-602 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-603 |  |  |
| suppress | 110 | HLL | |mode change| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-602 |  |  |
|  |  |  |  | Low Limit → AV-603 |  |  |
|  |  |  |  | Output → AV-604 |  |  |
| suppress | 120 | Comparator | mode changed | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-604 |  |  |
|  |  |  |  | Minus Input → AV-591 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-248 |  |  |
| suppress | 130 | Or | any setpoint/mode change | Input 1 → BV-246 |  |  |
|  |  |  |  | Input 2 → BV-247 |  |  |
|  |  |  |  | Input 3 → BV-248 |  |  |
|  |  |  |  | Output → BV-249 |  |  |
| suppress | — | Output | Alarms suppressed | In → BV-250 | | |
| suppress | 140 | DOB | suppress for T after change | Delay (sec) → AV-590 |  |  |
|  |  |  |  | Input → BV-249 |  |  |
|  |  |  |  | Output → BV-250 |  |  |
| alarms | 150 | And | alarm armed | Input 1 → BV-245 |  |  |
|  |  |  |  | Input 2 → BV-250 | ✓ |  |
|  |  |  |  | Input 3 → BV-126 | ✓ |  |
|  |  |  |  | Output → BV-251 |  |  |
| alarms | 160 | Addition |  | Input 1 → AV-168 |  |  |
|  |  |  |  | Input 2 → AV-588 |  |  |
|  |  |  |  | Output → AV-605 |  |  |
| alarms | 170 | Comparator | Tz > Tclg + dev | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-120 |  |  |
|  |  |  |  | Minus Input → AV-605 |  |  |
|  |  |  |  | Reset DB → AV-592 |  |  |
|  |  |  |  | Output → BV-252 |  |  |
| alarms | — | Output | Zone high temperature alarm | In → BV-253 | | |
| alarms | 180 | And |  | Input 1 → BV-252 |  |  |
|  |  |  |  | Input 2 → BV-251 |  |  |
|  |  |  |  | Output → BV-254 |  |  |
| alarms | 190 | DOM | high alarm after delay | Delay (sec) → AV-589 |  |  |
|  |  |  |  | Input → BV-254 |  |  |
|  |  |  |  | Output → BV-253 |  |  |
| alarms | 200 | Subtraction |  | Input 1 → AV-165 |  |  |
|  |  |  |  | Input 2 → AV-588 |  |  |
|  |  |  |  | Output → AV-606 |  |  |
| alarms | 210 | Comparator | Tz < Thtg - dev | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-606 |  |  |
|  |  |  |  | Minus Input → AV-120 |  |  |
|  |  |  |  | Reset DB → AV-592 |  |  |
|  |  |  |  | Output → BV-255 |  |  |
| alarms | — | Output | Zone low temperature alarm | In → BV-256 | | |
| alarms | 220 | And |  | Input 1 → BV-255 |  |  |
|  |  |  |  | Input 2 → BV-251 |  |  |
|  |  |  |  | Output → BV-257 |  |  |
| alarms | 230 | DOM | low alarm after delay | Delay (sec) → AV-589 |  |  |
|  |  |  |  | Input → BV-257 |  |  |
|  |  |  |  | Output → BV-256 |  |  |
| history | 240 | Transfer | store previous | Input → AV-168 |  |  |
|  |  |  |  | Output → AV-593 |  |  |
| history | 250 | Transfer | store previous | Input → AV-165 |  |  |
|  |  |  |  | Output → AV-597 |  |  |
| history | 260 | Transfer | store previous | Input → AV-159 |  |  |
|  |  |  |  | Output → AV-601 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | occ, Tz 29 (Tclg 23.9) | suppressed ~30 min after start, then a_high after a further 10 min |
| 2 | change occ clg | suppressed = 1, a_high = 0, delay restarts afterwards |
| 3 | unoccupied | a_high = 0 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- Suppression times, delays and deviations are placeholders; G36 defines alarm levels (1-4) and per-alarm suppression rules - only the temperature alarms are implemented.
- Alarm routing/acknowledge is handled by the Proton alarm system, not by this program: create alarm definitions on the BVs.
- Validator: 26 logic blocks, 0 errors, 3 warnings (3 are the intended one-scan-lag self-feedback reads).
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
