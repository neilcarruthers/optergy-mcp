# G36 zone setpoints and occupancy modes  (`g36_zone_sp`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Zone setpoints and occupancy modes (Occupied / Warm-up / Cool-down / Setback / Setup / Unoccupied)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_zone_sp.zip` (+ `.spec.json`, `.points.json`)

Resolves the zone mode from the schedule and optimal-start requests plus zone temperature, then selects heating/cooling setpoints, applies the occupant adjustment (occupied only) and enforces a minimum heating-cooling separation.

## 0. Requirements implemented

1. Mode precedence: Occupied > Warm-up > Cool-down > Setback > Setup > Unoccupied.
2. Setback when unoccupied and Tz < unoccupied heating SP (0.5 K release hysteresis); Setup when Tz > unoccupied cooling SP.
3. Occupied: Thtg = occ htg + adj, Tclg = occ clg + adj; |adj| limited to Max adjustment; adjustment only while occupied.
4. Warm-up: heating = occupied heating SP, cooling = unoccupied cooling SP. Cool-down: cooling = occupied cooling SP, heating = unoccupied heating SP. Setback/Setup/Unoccupied: unoccupied pair. (Mapping of WU/CD pair UNVERIFIED against the standard.)
5. Tclg >= Thtg + minimum separation at all times.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-120 | IN (shared) | Zone group temperature (avg or worst) | C | 21 |  |
| AV-149 | IN | Occupant setpoint adjustment (+/-) | K | 0 | wall-module offset |
| BV-105 | IN (shared) | Occupancy schedule (1 = occupied) |  | 0 |  |
| BV-109 | IN (shared) | Warm-up request (to zone group) |  | 0 |  |
| BV-113 | IN (shared) | Cool-down request (to zone group) |  | 0 |  |
| AV-123 | PAR (shared) | Occupied heating SP (target) (Default Value - 21.1 C) | C | 21.1 |  |
| AV-124 | PAR (shared) | Occupied cooling SP (target) (Default Value - 23.9 C) | C | 23.9 |  |
| AV-150 | PAR | Unoccupied cooling SP (Default Value - 29.4 C) | C | 29.4 |  |
| AV-151 | PAR | Unoccupied heating SP (Default Value - 15.6 C) | C | 15.6 |  |
| AV-152 | PAR | Max occupant adjustment (Default Value - 1.5 K) | K | 1.5 |  |
| AV-153 | PAR | Min cooling-heating SP separation (Default Value - 0.5 K) | K | 0.5 |  |
| AV-154 | PAR | Setback/setup hysteresis (Default Value - 0.5 K) | K | 0.5 |  |
| AV-159 | OUT | Zone mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum |  |  |
| AV-165 | OUT | Zone heating setpoint | C |  |  |
| AV-168 | OUT | Zone cooling setpoint | C |  |  |
| BV-121 | OUT | Mode flag Occupied |  |  |  |
| BV-122 | OUT | Mode flag Warm-up |  |  |  |
| BV-123 | OUT | Mode flag Cool-down |  |  |  |
| BV-124 | OUT | Mode flag Setback |  |  |  |
| BV-125 | OUT | Mode flag Setup |  |  |  |
| BV-126 | OUT | Mode flag Unoccupied |  |  |  |
| AV-155 | scratch | Switch 80 |  |  |  |
| AV-156 | scratch | Switch 90 |  |  |  |
| AV-157 | scratch | Switch 100 |  |  |  |
| AV-158 | scratch | Switch 110 |  |  |  |
| AV-160 | scratch | -adj_max |  |  |  |
| AV-161 | scratch | limit adjustment |  |  |  |
| AV-162 | scratch | adjustment only when occupied |  |  |  |
| AV-163 | scratch | heating base (occ/warm-up -> occ SP) |  |  |  |
| AV-164 | scratch | cooling base (occ/cool-down -> occ SP) |  |  |  |
| AV-166 | scratch | Tclg raw = base + adj |  |  |  |
| AV-167 | scratch | Thtg + min separation |  |  |  |
| BV-114 | scratch | warm-up eff |  |  |  |
| BV-115 | scratch | cool-down eff |  |  |  |
| BV-116 | scratch | Tz < unocc htg SP (hyst) |  |  |  |
| BV-117 | scratch | setback |  |  |  |
| BV-118 | scratch | Tz > unocc clg SP (hyst) |  |  |  |
| BV-119 | scratch | setup |  |  |  |
| BV-120 | scratch | unoccupied |  |  |  |
| BV-127 | scratch | Or 220 |  |  |  |
| BV-128 | scratch | Or 240 |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-290 | 29 |

## 3. Logic, step by step

1. Eff. flags by And with NOT of higher-priority flags (wu, cd, sb, su, un) -> six BV flags exported as shared points.
2. Mode number via nested Switch chain (innermost = Unoccupied).
3. Adjustment: HLL(+max, adj, -max) -> Switch(occupied, adj, 0).
4. Heating base = Switch(Or(occ, wu), occ htg, unocc htg); cooling base = Switch(Or(occ, cd), occ clg, unocc clg).
5. Thtg = base + adj; Tclg = max(raw, Thtg + separation) via HLL(9999, x, floor).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-120 | | |
| main | — | Input | Occupancy schedule/override (1 = occupied) | Output → BV-105 | | |
| main | — | Input | Warm-up request | Output → BV-109 | | |
| main | — | Input | Cool-down request | Output → BV-113 | | |
| main | — | Input | Occupant setpoint adjustment (+/-) | Output → AV-149 | | |
| main | — | Input | Occupied cooling SP (Default Value - 23.9) | Output → AV-124 | | |
| main | — | Input | Occupied heating SP (Default Value - 21.1) | Output → AV-123 | | |
| main | — | Input | Unoccupied cooling SP (Default Value - 29.4) | Output → AV-150 | | |
| main | — | Input | Unoccupied heating SP (Default Value - 15.6) | Output → AV-151 | | |
| main | — | Input | Max occupant adjustment (Default Value - 1.5) | Output → AV-152 | | |
| main | — | Input | Min cooling-heating SP separation (Default Value - 0.5) | Output → AV-153 | | |
| main | — | Input | Setback/setup hysteresis (Default Value - 0.5) | Output → AV-154 | | |
| main | 10 | And | warm-up eff | Input 1 → BV-109 |  |  |
|  |  |  |  | Input 2 → BV-105 | ✓ |  |
|  |  |  |  | Output → BV-114 |  |  |
| main | 20 | And | cool-down eff | Input 1 → BV-113 |  |  |
|  |  |  |  | Input 2 → BV-105 | ✓ |  |
|  |  |  |  | Input 3 → BV-114 | ✓ |  |
|  |  |  |  | Output → BV-115 |  |  |
| main | 30 | Comparator | Tz < unocc htg SP (hyst) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-151 |  |  |
|  |  |  |  | Minus Input → AV-120 |  |  |
|  |  |  |  | Reset DB → AV-154 |  |  |
|  |  |  |  | Output → BV-116 |  |  |
| main | 40 | And | setback | Input 1 → BV-116 |  |  |
|  |  |  |  | Input 2 → BV-105 | ✓ |  |
|  |  |  |  | Input 3 → BV-114 | ✓ |  |
|  |  |  |  | Input 4 → BV-115 | ✓ |  |
|  |  |  |  | Output → BV-117 |  |  |
| main | 50 | Comparator | Tz > unocc clg SP (hyst) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-120 |  |  |
|  |  |  |  | Minus Input → AV-150 |  |  |
|  |  |  |  | Reset DB → AV-154 |  |  |
|  |  |  |  | Output → BV-118 |  |  |
| main | 60 | And | setup | Input 1 → BV-118 |  |  |
|  |  |  |  | Input 2 → BV-105 | ✓ |  |
|  |  |  |  | Input 3 → BV-114 | ✓ |  |
|  |  |  |  | Input 4 → BV-115 | ✓ |  |
|  |  |  |  | Input 5 → BV-117 | ✓ |  |
|  |  |  |  | Output → BV-119 |  |  |
| main | 70 | And | unoccupied | Input 1 → BV-105 | ✓ |  |
|  |  |  |  | Input 2 → BV-114 | ✓ |  |
|  |  |  |  | Input 3 → BV-115 | ✓ |  |
|  |  |  |  | Input 4 → BV-117 | ✓ |  |
|  |  |  |  | Input 5 → BV-119 | ✓ |  |
|  |  |  |  | Output → BV-120 |  |  |
| main | 80 | Switch |  | Control → BV-119 |  |  |
|  |  |  |  | ON → 5 |  |  |
|  |  |  |  | OFF → 6 |  |  |
|  |  |  |  | Output → AV-155 |  |  |
| main | 90 | Switch |  | Control → BV-117 |  |  |
|  |  |  |  | ON → 4 |  |  |
|  |  |  |  | OFF → AV-155 |  |  |
|  |  |  |  | Output → AV-156 |  |  |
| main | 100 | Switch |  | Control → BV-115 |  |  |
|  |  |  |  | ON → 3 |  |  |
|  |  |  |  | OFF → AV-156 |  |  |
|  |  |  |  | Output → AV-157 |  |  |
| main | 110 | Switch |  | Control → BV-114 |  |  |
|  |  |  |  | ON → 2 |  |  |
|  |  |  |  | OFF → AV-157 |  |  |
|  |  |  |  | Output → AV-158 |  |  |
| main | — | Output | Zone mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | In → AV-159 | | |
| main | 120 | Switch | zone mode | Control → BV-105 |  |  |
|  |  |  |  | ON → 1 |  |  |
|  |  |  |  | OFF → AV-158 |  |  |
|  |  |  |  | Output → AV-159 |  |  |
| main | — | Output | Mode flag Occupied | In → BV-121 | | |
| main | 130 | Transfer | Mode flag Occupied | Input → BV-105 |  |  |
|  |  |  |  | Output → BV-121 |  |  |
| main | — | Output | Mode flag Warm-up | In → BV-122 | | |
| main | 140 | Transfer | Mode flag Warm-up | Input → BV-114 |  |  |
|  |  |  |  | Output → BV-122 |  |  |
| main | — | Output | Mode flag Cool-down | In → BV-123 | | |
| main | 150 | Transfer | Mode flag Cool-down | Input → BV-115 |  |  |
|  |  |  |  | Output → BV-123 |  |  |
| main | — | Output | Mode flag Setback | In → BV-124 | | |
| main | 160 | Transfer | Mode flag Setback | Input → BV-117 |  |  |
|  |  |  |  | Output → BV-124 |  |  |
| main | — | Output | Mode flag Setup | In → BV-125 | | |
| main | 170 | Transfer | Mode flag Setup | Input → BV-119 |  |  |
|  |  |  |  | Output → BV-125 |  |  |
| main | — | Output | Mode flag Unoccupied | In → BV-126 | | |
| main | 180 | Transfer | Mode flag Unoccupied | Input → BV-120 |  |  |
|  |  |  |  | Output → BV-126 |  |  |
| main | 190 | Multiplication | -adj_max | Input → AV-152 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-160 |  |  |
| main | 200 | HLL | limit adjustment | High Limit → AV-152 |  |  |
|  |  |  |  | Input → AV-149 |  |  |
|  |  |  |  | Low Limit → AV-160 |  |  |
|  |  |  |  | Output → AV-161 |  |  |
| main | 210 | Switch | adjustment only when occupied | Control → BV-105 |  |  |
|  |  |  |  | ON → AV-161 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-162 |  |  |
| main | 220 | Or |  | Input 1 → BV-105 |  |  |
|  |  |  |  | Input 2 → BV-114 |  |  |
|  |  |  |  | Output → BV-127 |  |  |
| main | 230 | Switch | heating base (occ/warm-up -> occ SP) | Control → BV-127 |  |  |
|  |  |  |  | ON → AV-123 |  |  |
|  |  |  |  | OFF → AV-151 |  |  |
|  |  |  |  | Output → AV-163 |  |  |
| main | 240 | Or |  | Input 1 → BV-105 |  |  |
|  |  |  |  | Input 2 → BV-115 |  |  |
|  |  |  |  | Output → BV-128 |  |  |
| main | 250 | Switch | cooling base (occ/cool-down -> occ SP) | Control → BV-128 |  |  |
|  |  |  |  | ON → AV-124 |  |  |
|  |  |  |  | OFF → AV-150 |  |  |
|  |  |  |  | Output → AV-164 |  |  |
| main | — | Output | Zone heating setpoint | In → AV-165 | | |
| main | 260 | Addition | Thtg = base + adj | Input 1 → AV-163 |  |  |
|  |  |  |  | Input 2 → AV-162 |  |  |
|  |  |  |  | Output → AV-165 |  |  |
| main | 270 | Addition | Tclg raw = base + adj | Input 1 → AV-164 |  |  |
|  |  |  |  | Input 2 → AV-162 |  |  |
|  |  |  |  | Output → AV-166 |  |  |
| main | 280 | Addition | Thtg + min separation | Input 1 → AV-165 |  |  |
|  |  |  |  | Input 2 → AV-153 |  |  |
|  |  |  |  | Output → AV-167 |  |  |
| main | — | Output | Zone cooling setpoint | In → AV-168 | | |
| main | 290 | HLL | Tclg = max(raw, Thtg + sep) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-166 |  |  |
|  |  |  |  | Low Limit → AV-167 |  |  |
|  |  |  |  | Output → AV-168 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | occ = 1, Tz 22 | mode 1, Thtg 21.1, Tclg 23.9 |
| 2 | occ = 0, wu_req = 1 | mode 2, Thtg 21.1, Tclg 29.4 |
| 3 | occ = 0, Tz 15.0 | mode 4 (setback), Thtg 15.6 |
| 4 | Tz 15.9 (inside hysteresis) | stays mode 4; Tz 16.3 -> mode 6 |
| 5 | occ clg = 21.1 (collapse) | Tclg - Thtg = 0.5 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- G36 decides Setback/Setup and Warm-up/Cool-down at ZONE GROUP level (any zone triggers); this template evaluates Setback/Setup per zone from the local Tz and takes wu/cd requests as group inputs. Group-level aggregation needs remote points (reads of all zones) - spec-only.
- Not included: occupied-standby mode, demand-limit setpoint adjustment, window/occupancy-sensor resets, Zone-group 'hand' (override) timers.
- Local adjustment limits and deadband are placeholders.
- Validator: 29 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
