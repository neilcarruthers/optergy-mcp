# G36 optimal start warm-up / cool-down (simplified)  (`g36_opt_start`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Optimal start: warm-up and cool-down time estimation (simplified, no learning)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_opt_start.zip` (+ `.spec.json`, `.points.json`)

Computes the lead time needed to bring the zone group from its current temperature to the occupied setpoint, from a two-point OAT-dependent heating/cooling rate, and raises a latched warm-up or cool-down request when the minutes to the next occupancy fall below that lead. Outputs feed g36_zone_sp (zone mode).

## 0. Requirements implemented

1. Warm-up request when unoccupied, Tz below occupied heating SP by more than a deadband, and minutes-to-occupancy <= lead_wu.
2. lead_wu = (Thtg_occ - Tz) / rate_wu(OAT) x 60, clamped 0..Max warm-up; rate interpolated between a cold and a mild OAT point.
3. Cool-down likewise from Tz - Tclg_occ and rate_cd(OAT), clamped 0..Max cool-down.
4. Each request latches until the zone group becomes occupied.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-120 | IN | Zone group temperature (avg or worst) | C | 21 |  |
| AV-121 | IN | Outdoor air temperature | C | 10 |  |
| AV-122 | IN | Minutes to next scheduled occupancy | min | 9999 | from Schedule block 'Time to Next Start' (units GAP) or external; 9999 = none |
| BV-105 | IN | Occupancy schedule (1 = occupied) |  | 0 |  |
| AV-123 | PAR | Occupied heating SP (target) (Default Value - 21.1 C) | C | 21.1 |  |
| AV-124 | PAR | Occupied cooling SP (target) (Default Value - 23.9 C) | C | 23.9 |  |
| AV-125 | PAR | Max warm-up lead (Default Value - 180 min) | min | 180 |  |
| AV-126 | PAR | Max cool-down lead (Default Value - 180 min) | min | 180 |  |
| AV-127 | PAR | Warm-up rate at cold OAT (Default Value - 2.0 K/h) | K/h | 2.0 | placeholder; no learning (GAP) |
| AV-128 | PAR | OAT for cold rate (Default Value - -20 C) | C | -20 |  |
| AV-129 | PAR | Warm-up rate at mild OAT (Default Value - 5.0 K/h) | K/h | 5.0 |  |
| AV-130 | PAR | OAT for mild rate (Default Value - 10 C) | C | 10 |  |
| AV-131 | PAR | Cool-down rate at hot OAT (Default Value - 2.0 K/h) | K/h | 2.0 |  |
| AV-132 | PAR | OAT for hot rate (Default Value - 35 C) | C | 35 |  |
| AV-133 | PAR | Cool-down rate at mild OAT (Default Value - 4.0 K/h) | K/h | 4.0 |  |
| AV-134 | PAR | OAT for mild rate (Default Value - 20 C) | C | 20 |  |
| AV-135 | PAR | Minimum rate (guard divide by zero) (Default Value - 0.5 K/h) | K/h | 0.5 |  |
| AV-136 | PAR | Start deadband (dT below which no pre-condition) (Default Value - 0.3 K) | K | 0.3 |  |
| BV-109 | OUT | Warm-up request (to zone group) |  |  |  |
| BV-113 | OUT | Cool-down request (to zone group) |  |  |  |
| AV-137 | scratch | warm-up dT = occ htg SP - Tz |  |  |  |
| AV-138 | scratch | warm-up rate vs OAT |  |  |  |
| AV-139 | scratch | rate >= min |  |  |  |
| AV-140 | scratch | dT / rate (h) |  |  |  |
| AV-141 | scratch | lead minutes |  |  |  |
| AV-142 | scratch | lead 0..max |  |  |  |
| AV-143 | scratch | cool-down dT = Tz - occ clg SP |  |  |  |
| AV-144 | scratch | cool-down rate vs OAT |  |  |  |
| AV-145 | scratch | rate >= min |  |  |  |
| AV-146 | scratch | dT / rate (h) |  |  |  |
| AV-147 | scratch | lead minutes |  |  |  |
| AV-148 | scratch | lead 0..max |  |  |  |
| BV-106 | scratch | dT > db |  |  |  |
| BV-107 | scratch | lead > minutes to occupancy |  |  |  |
| BV-108 | scratch | warm-up start condition |  |  |  |
| BV-110 | scratch | dT > db |  |  |  |
| BV-111 | scratch | lead > minutes to occupancy |  |  |  |
| BV-112 | scratch | cool-down start condition |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| warmup | 10-100 | 10 |
| cooldown | 110-200 | 10 |

## 3. Logic, step by step

1. dT = Subtraction; rate = Two-Point LC on OAT then max(rate, Min rate) (HLL guard, also prevents divide by zero).
2. lead = Division(dT, rate) x 60 -> HLL(Max, lead, 0).
3. Comparator(lead > minutes-to-occupancy); And(dT > deadband, due, NOT occupied) = start condition.
4. Latch Gate: SET = start condition, RESET = occupied schedule -> request output.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone group temperature (avg or worst) | Output → AV-120 | | |
| main | — | Input | Outdoor air temperature | Output → AV-121 | | |
| main | — | Input | Occupancy schedule (1 = occupied) | Output → BV-105 | | |
| main | — | Input | Minutes to next scheduled occupancy | Output → AV-122 | | |
| main | — | Input | Occupied heating SP (target) (Default Value - 21.1) | Output → AV-123 | | |
| main | — | Input | Occupied cooling SP (target) (Default Value - 23.9) | Output → AV-124 | | |
| main | — | Input | Max warm-up lead (Default Value - 180) | Output → AV-125 | | |
| main | — | Input | Max cool-down lead (Default Value - 180) | Output → AV-126 | | |
| main | — | Input | Warm-up rate at cold OAT (Default Value - 2.0) | Output → AV-127 | | |
| main | — | Input | OAT for cold rate (Default Value - -20) | Output → AV-128 | | |
| main | — | Input | Warm-up rate at mild OAT (Default Value - 5.0) | Output → AV-129 | | |
| main | — | Input | OAT for mild rate (Default Value - 10) | Output → AV-130 | | |
| main | — | Input | Cool-down rate at hot OAT (Default Value - 2.0) | Output → AV-131 | | |
| main | — | Input | OAT for hot rate (Default Value - 35) | Output → AV-132 | | |
| main | — | Input | Cool-down rate at mild OAT (Default Value - 4.0) | Output → AV-133 | | |
| main | — | Input | OAT for mild rate (Default Value - 20) | Output → AV-134 | | |
| main | — | Input | Minimum rate (guard divide by zero) (Default Value - 0.5) | Output → AV-135 | | |
| main | — | Input | Start deadband (dT below which no pre-condition) (Default Value - 0.3) | Output → AV-136 | | |
| warmup | 10 | Subtraction | warm-up dT = occ htg SP - Tz | Input 1 → AV-123 |  |  |
|  |  |  |  | Input 2 → AV-120 |  |  |
|  |  |  |  | Output → AV-137 |  |  |
| warmup | 20 | 2P-LC | warm-up rate vs OAT | Input → AV-121 |  |  |
|  |  |  |  | OUT1 → AV-127 |  |  |
|  |  |  |  | IN1 → AV-128 |  |  |
|  |  |  |  | OUT2 → AV-129 |  |  |
|  |  |  |  | IN2 → AV-130 |  |  |
|  |  |  |  | Output → AV-138 |  |  |
| warmup | 30 | HLL | rate >= min | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-138 |  |  |
|  |  |  |  | Low Limit → AV-135 |  |  |
|  |  |  |  | Output → AV-139 |  |  |
| warmup | 40 | Division | dT / rate (h) | Input → AV-137 |  |  |
|  |  |  |  | Divisor → AV-139 |  |  |
|  |  |  |  | Output → AV-140 |  |  |
| warmup | 50 | Multiplication | lead minutes | Input → AV-140 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-141 |  |  |
| warmup | 60 | HLL | lead 0..max | High Limit → AV-125 |  |  |
|  |  |  |  | Input → AV-141 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-142 |  |  |
| warmup | 70 | Comparator | dT > db | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-137 |  |  |
|  |  |  |  | Minus Input → AV-136 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-106 |  |  |
| warmup | 80 | Comparator | lead > minutes to occupancy | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-142 |  |  |
|  |  |  |  | Minus Input → AV-122 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-107 |  |  |
| warmup | 90 | And | warm-up start condition | Input 1 → BV-106 |  |  |
|  |  |  |  | Input 2 → BV-107 |  |  |
|  |  |  |  | Input 3 → BV-105 | ✓ |  |
|  |  |  |  | Output → BV-108 |  |  |
| warmup | — | Output | Warm-up request (to zone group) | In → BV-109 | | |
| warmup | 100 | Latch | warm-up latch (reset when occupied) | SET → BV-108 |  |  |
|  |  |  |  | RESET → BV-105 |  |  |
|  |  |  |  | Output → BV-109 |  |  |
| cooldown | 110 | Subtraction | cool-down dT = Tz - occ clg SP | Input 1 → AV-120 |  |  |
|  |  |  |  | Input 2 → AV-124 |  |  |
|  |  |  |  | Output → AV-143 |  |  |
| cooldown | 120 | 2P-LC | cool-down rate vs OAT | Input → AV-121 |  |  |
|  |  |  |  | OUT1 → AV-133 |  |  |
|  |  |  |  | IN1 → AV-134 |  |  |
|  |  |  |  | OUT2 → AV-131 |  |  |
|  |  |  |  | IN2 → AV-132 |  |  |
|  |  |  |  | Output → AV-144 |  |  |
| cooldown | 130 | HLL | rate >= min | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-144 |  |  |
|  |  |  |  | Low Limit → AV-135 |  |  |
|  |  |  |  | Output → AV-145 |  |  |
| cooldown | 140 | Division | dT / rate (h) | Input → AV-143 |  |  |
|  |  |  |  | Divisor → AV-145 |  |  |
|  |  |  |  | Output → AV-146 |  |  |
| cooldown | 150 | Multiplication | lead minutes | Input → AV-146 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-147 |  |  |
| cooldown | 160 | HLL | lead 0..max | High Limit → AV-126 |  |  |
|  |  |  |  | Input → AV-147 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-148 |  |  |
| cooldown | 170 | Comparator | dT > db | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-143 |  |  |
|  |  |  |  | Minus Input → AV-136 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-110 |  |  |
| cooldown | 180 | Comparator | lead > minutes to occupancy | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-148 |  |  |
|  |  |  |  | Minus Input → AV-122 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-111 |  |  |
| cooldown | 190 | And | cool-down start condition | Input 1 → BV-110 |  |  |
|  |  |  |  | Input 2 → BV-111 |  |  |
|  |  |  |  | Input 3 → BV-105 | ✓ |  |
|  |  |  |  | Output → BV-112 |  |  |
| cooldown | — | Output | Cool-down request (to zone group) | In → BV-113 | | |
| cooldown | 200 | Latch | cool-down latch (reset when occupied) | SET → BV-112 |  |  |
|  |  |  |  | RESET → BV-105 |  |  |
|  |  |  |  | Output → BV-113 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | Tz 17, OAT -5, t_next 120, occ 0 | no request (lead = 4.1/3.5 h = 70.3 min) |
| 2 | t_next 65 | wu_req = 1 (latched) |
| 3 | t_next 500 | wu_req stays 1 |
| 4 | occ = 1 | wu_req = 0 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- SPEC-ONLY pieces: no self-learning of the rates (G36 allows adaptive/learned coefficients; not implementable with the blocks in the catalogue except by hand-built accumulators). The OSS block (P864 v7: 'almost identical' to OEP optimum start) is a possible replacement; its pins are UNCONFIRMED (plugin gaps.md item 12).
- `t_next` (minutes to next occupancy) must come from the Schedule block 'Time to Next Start' (units UNCONFIRMED) or an external value; a schedule hosted on the Proton cannot be read by the P864 Schedule block (hosted-on-P864 requirement).
- Rates are placeholders. Optimal STOP / early shutdown is not provided.
- Group aggregation (worst/average zone) is not done here: feed Tz with the group value.
- Validator: 20 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
