# G36 VAV terminal unit with reheat  (`g36_vav_reheat`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: VAV terminal unit with reheat: heating/cooling loops, zone state machine, dual-maximum airflow, DAT reset and valve control  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_vav_reheat.zip` (+ `.spec.json`, `.points.json`)

Adds a heating PID, Heating state, a separate Vheat-max (dual maximum), and a DAT setpoint reset with a DAT-controlled reheat valve. Heating loop 0-50 % raises the discharge air temperature setpoint from AHU SAT to max DAT at heating-min airflow; 50-100 % raises airflow from Vheat-min to Vheat-max at max DAT.

## 0. Requirements implemented

1. Cooling and heating loops as in the cooling-only VAV; state = Cooling (3) / Heating (1) / Deadband (2); cooling checked first.
2. Occupied: cooling flow Vcool-min..Vcool-max over cooling loop 0..100; heating flow Vheat-min..Vheat-max over heating loop 50..100; Vmin in deadband.
3. DAT SP = SAT (AHU) at heating loop 0, rising linearly to max DAT at loop 50, held above; limited to [SAT, DATmax].
4. Reheat valve PID on DAT vs DAT SP, enabled only in Heating state, 0 otherwise.
5. Cool-down: Vcool-max. Unoccupied: 0 and loops off. Warm-up/Setback: heating-loop flow with no minimum.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-120 | IN (shared) | Zone group temperature (avg or worst) | C | 21 |  |
| AV-165 | IN (shared) | Zone heating setpoint | C | 0 |  |
| AV-168 | IN (shared) | Zone cooling setpoint | C | 0 |  |
| AV-202 | IN | Measured box airflow | L/s | 0 | airflow input (AI-97/99 style) |
| AV-203 | IN | Discharge air temperature | C | 18 |  |
| AV-204 | IN | AHU supply air temperature (lower bound for DAT SP) | C | 13 |  |
| BV-121 | IN (shared) | Mode flag Occupied |  | 0 |  |
| BV-123 | IN (shared) | Mode flag Cool-down |  | 0 |  |
| BV-126 | IN (shared) | Mode flag Unoccupied |  | 0 |  |
| AV-205 | PAR | Cooling loop Kp (Default Value - 25 units/K) | units/K | 25 |  |
| AV-206 | PAR | Cooling loop Ki (Default Value - 2 units/min/K) | units/min/K | 2 |  |
| AV-207 | PAR | Vcool-max (Default Value - 300 L/s) | L/s | 300 |  |
| AV-208 | PAR | Vcool-min (Default Value - 60 L/s) | L/s | 60 |  |
| AV-209 | PAR | Vmin (occupied minimum, ventilation) (Default Value - 60 L/s) | L/s | 60 |  |
| AV-210 | PAR | Loop threshold for active state (Default Value - 0.5 %) | % | 0.5 |  |
| AV-211 | PAR | Damper airflow loop Kp (Default Value - 0.5 units/%) | units/% | 0.5 |  |
| AV-212 | PAR | Damper airflow loop Ki (Default Value - 2 units/min/%) | units/min/% | 2 |  |
| AV-213 | PAR | Heating loop Kp (Default Value - 25 units/K) | units/K | 25 |  |
| AV-214 | PAR | Heating loop Ki (Default Value - 2 units/min/K) | units/min/K | 2 |  |
| AV-215 | PAR | Vheat-max (Default Value - 150 L/s) | L/s | 150 |  |
| AV-216 | PAR | Vheat-min (Default Value - 60 L/s) | L/s | 60 |  |
| AV-217 | PAR | Max DAT (Default Value - 35 C) | C | 35 |  |
| AV-218 | PAR | Reheat valve Kp (Default Value - 5 units/K) | units/K | 5 |  |
| AV-219 | PAR | Reheat valve Ki (Default Value - 3 units/min/K) | units/min/K | 3 |  |
| AV-224 | OUT | Cooling loop | % |  |  |
| AV-229 | OUT | Heating loop | % |  |  |
| AV-230 | OUT | Zone state (1 Heating, 2 Deadband, 3 Cooling) | enum |  |  |
| AV-243 | OUT | Airflow setpoint | L/s |  |  |
| AV-253 | OUT | Damper command | % |  |  |
| AV-255 | OUT | Discharge air temp setpoint | C |  |  |
| AV-260 | OUT | Reheat valve command | % |  |  |
| BV-131 | OUT | Cooling state flag |  |  |  |
| BV-132 | OUT | Heating state flag |  |  |  |
| AV-220 | scratch | Ki gated by loop enable |  |  |  |
| AV-221 | scratch | cooling PID (E = Tz - Tclg) |  |  |  |
| AV-222 | scratch | PID 50..100 -> 0..100 % |  |  |  |
| AV-223 | scratch | clamp |  |  |  |
| AV-225 | scratch | Ki gated |  |  |  |
| AV-226 | scratch | heating PID (E = Thtg - Tz) |  |  |  |
| AV-227 | scratch | PID 50..100 -> 0..100 % |  |  |  |
| AV-228 | scratch | clamp |  |  |  |
| AV-231 | scratch | Switch 130 |  |  |  |
| AV-232 | scratch | cooling flow: Vcmin..Vcmax over loop 0..100 |  |  |  |
| AV-233 | scratch | heating flow: Vhmin..Vhmax over loop 50..100 |  |  |  |
| AV-234 | scratch | clamp (loop<50 -> Vhmin) |  |  |  |
| AV-235 | scratch | Switch 180 |  |  |  |
| AV-236 | scratch | occupied flow: clg/htg/deadband(Vmin) |  |  |  |
| AV-237 | scratch | Switch 200 |  |  |  |
| AV-238 | scratch | loop flow, no minimum (WU/SB/SU) |  |  |  |
| AV-239 | scratch | max flow limit |  |  |  |
| AV-240 | scratch | unoccupied -> 0 |  |  |  |
| AV-241 | scratch | cool-down -> Vcool-max |  |  |  |
| AV-242 | scratch | by mode |  |  |  |
| AV-244 | scratch | normalising flow |  |  |  |
| AV-245 | scratch | Division 280 |  |  |  |
| AV-246 | scratch | Vsp % |  |  |  |
| AV-247 | scratch | Division 300 |  |  |  |
| AV-248 | scratch | Vact % |  |  |  |
| AV-249 | scratch | Ki gated |  |  |  |
| AV-250 | scratch | damper PID (E = Vsp% - Vact%) |  |  |  |
| AV-251 | scratch | 2P-LC 350 |  |  |  |
| AV-252 | scratch | damper % clamp |  |  |  |
| AV-254 | scratch | DAT SP: SAT..DATmax over loop 0..50 |  |  |  |
| AV-256 | scratch | Ki gated by heating state |  |  |  |
| AV-257 | scratch | valve PID (E = DATsp - DAT) |  |  |  |
| AV-258 | scratch | 2P-LC 420 |  |  |  |
| AV-259 | scratch | valve % clamp |  |  |  |
| BV-133 | scratch | airflow SP > 0.5 L/s |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| loops | 10-140 | 14 |
| airflow | 150-260 | 12 |
| damper | 270-370 | 11 |
| reheat | 380-440 | 7 |

## 3. Logic, step by step

1. As cooling-only for the cooling loop; heating PID (SP = Tz, FB = Thtg: E = Thtg - Tz) -> same map -> heating loop & state.
2. vh = HLL(Vheat-max, 2P-LC(loop_h, 50->Vheat-min, 100->Vheat-max), Vheat-min).
3. Vocc = Switch(cool, Vclg, Switch(heat, vh, Vmin)); Vloop = same with 0 in deadband; mode Switch chain; Vsp = HLL(max(Vcool-max, Vheat-max), ..., 0).
4. DAT SP = HLL(DATmax, 2P-LC(loop_h, 0->SAT, 50->DATmax), SAT).
5. Valve: PID(SP = DAT, FB = DATsp), mapped 0..100; Ki gated by Heating state; Switch(heating state, valve, 0).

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
| main | — | Input | Measured box airflow | Output → AV-202 | | |
| main | — | Input | Discharge air temperature | Output → AV-203 | | |
| main | — | Input | AHU supply air temperature (lower bound for DAT SP) | Output → AV-204 | | |
| main | — | Input | Cooling loop Kp (Default Value - 25) | Output → AV-205 | | |
| main | — | Input | Cooling loop Ki (Default Value - 2) | Output → AV-206 | | |
| main | — | Input | Vcool-max (Default Value - 300) | Output → AV-207 | | |
| main | — | Input | Vcool-min (Default Value - 60) | Output → AV-208 | | |
| main | — | Input | Vmin (occupied minimum, ventilation) (Default Value - 60) | Output → AV-209 | | |
| main | — | Input | Loop threshold for active state (Default Value - 0.5) | Output → AV-210 | | |
| main | — | Input | Damper airflow loop Kp (Default Value - 0.5) | Output → AV-211 | | |
| main | — | Input | Damper airflow loop Ki (Default Value - 2) | Output → AV-212 | | |
| main | — | Input | Heating loop Kp (Default Value - 25) | Output → AV-213 | | |
| main | — | Input | Heating loop Ki (Default Value - 2) | Output → AV-214 | | |
| main | — | Input | Vheat-max (Default Value - 150) | Output → AV-215 | | |
| main | — | Input | Vheat-min (Default Value - 60) | Output → AV-216 | | |
| main | — | Input | Max DAT (Default Value - 35) | Output → AV-217 | | |
| main | — | Input | Reheat valve Kp (Default Value - 5) | Output → AV-218 | | |
| main | — | Input | Reheat valve Ki (Default Value - 3) | Output → AV-219 | | |
| loops | 10 | Switch | Ki gated by loop enable | Control → BV-126 | ✓ |  |
|  |  |  |  | ON → AV-206 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-220 |  |  |
| loops | 20 | PID | cooling PID (E = Tz - Tclg) | Kp → AV-205 |  |  |
|  |  |  |  | Ki → AV-220 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-168 |  |  |
|  |  |  |  | FB → AV-120 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-221 |  |  |
| loops | 30 | 2P-LC | PID 50..100 -> 0..100 % | Input → AV-221 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-222 |  |  |
| loops | 40 | HLL | clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-222 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-223 |  |  |
| loops | — | Output | Cooling loop | In → AV-224 | | |
| loops | 50 | Switch | cooling loop (0 when unoccupied) | Control → BV-126 | ✓ |  |
|  |  |  |  | ON → AV-223 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-224 |  |  |
| loops | — | Output | Cooling state flag | In → BV-131 | | |
| loops | 60 | Comparator | cooling state: loop > thr | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-224 |  |  |
|  |  |  |  | Minus Input → AV-210 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-131 |  |  |
| loops | 70 | Switch | Ki gated | Control → BV-126 | ✓ |  |
|  |  |  |  | ON → AV-214 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-225 |  |  |
| loops | 80 | PID | heating PID (E = Thtg - Tz) | Kp → AV-213 |  |  |
|  |  |  |  | Ki → AV-225 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-120 |  |  |
|  |  |  |  | FB → AV-165 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-226 |  |  |
| loops | 90 | 2P-LC | PID 50..100 -> 0..100 % | Input → AV-226 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-227 |  |  |
| loops | 100 | HLL | clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-227 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-228 |  |  |
| loops | — | Output | Heating loop | In → AV-229 | | |
| loops | 110 | Switch | heating loop | Control → BV-126 | ✓ |  |
|  |  |  |  | ON → AV-228 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-229 |  |  |
| loops | — | Output | Heating state flag | In → BV-132 | | |
| loops | 120 | Comparator | heating state: loop > thr | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-229 |  |  |
|  |  |  |  | Minus Input → AV-210 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-132 |  |  |
| loops | — | Output | Zone state (1 Heating, 2 Deadband, 3 Cooling) | In → AV-230 | | |
| loops | 130 | Switch |  | Control → BV-132 |  |  |
|  |  |  |  | ON → 1 |  |  |
|  |  |  |  | OFF → 2 |  |  |
|  |  |  |  | Output → AV-231 |  |  |
| loops | 140 | Switch | zone state machine | Control → BV-131 |  |  |
|  |  |  |  | ON → 3 |  |  |
|  |  |  |  | OFF → AV-231 |  |  |
|  |  |  |  | Output → AV-230 |  |  |
| airflow | 150 | 2P-LC | cooling flow: Vcmin..Vcmax over loop 0..100 | Input → AV-224 |  |  |
|  |  |  |  | OUT1 → AV-208 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → AV-207 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-232 |  |  |
| airflow | 160 | 2P-LC | heating flow: Vhmin..Vhmax over loop 50..100 | Input → AV-229 |  |  |
|  |  |  |  | OUT1 → AV-216 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → AV-215 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-233 |  |  |
| airflow | 170 | HLL | clamp (loop<50 -> Vhmin) | High Limit → AV-215 |  |  |
|  |  |  |  | Input → AV-233 |  |  |
|  |  |  |  | Low Limit → AV-216 |  |  |
|  |  |  |  | Output → AV-234 |  |  |
| airflow | 180 | Switch |  | Control → BV-132 |  |  |
|  |  |  |  | ON → AV-234 |  |  |
|  |  |  |  | OFF → AV-209 |  |  |
|  |  |  |  | Output → AV-235 |  |  |
| airflow | 190 | Switch | occupied flow: clg/htg/deadband(Vmin) | Control → BV-131 |  |  |
|  |  |  |  | ON → AV-232 |  |  |
|  |  |  |  | OFF → AV-235 |  |  |
|  |  |  |  | Output → AV-236 |  |  |
| airflow | 200 | Switch |  | Control → BV-132 |  |  |
|  |  |  |  | ON → AV-234 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-237 |  |  |
| airflow | 210 | Switch | loop flow, no minimum (WU/SB/SU) | Control → BV-131 |  |  |
|  |  |  |  | ON → AV-232 |  |  |
|  |  |  |  | OFF → AV-237 |  |  |
|  |  |  |  | Output → AV-238 |  |  |
| airflow | 220 | HLL | max flow limit | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-207 |  |  |
|  |  |  |  | Low Limit → AV-215 |  |  |
|  |  |  |  | Output → AV-239 |  |  |
| airflow | 230 | Switch | unoccupied -> 0 | Control → BV-126 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-238 |  |  |
|  |  |  |  | Output → AV-240 |  |  |
| airflow | 240 | Switch | cool-down -> Vcool-max | Control → BV-123 |  |  |
|  |  |  |  | ON → AV-207 |  |  |
|  |  |  |  | OFF → AV-240 |  |  |
|  |  |  |  | Output → AV-241 |  |  |
| airflow | 250 | Switch | by mode | Control → BV-121 |  |  |
|  |  |  |  | ON → AV-236 |  |  |
|  |  |  |  | OFF → AV-241 |  |  |
|  |  |  |  | Output → AV-242 |  |  |
| airflow | — | Output | Airflow setpoint | In → AV-243 | | |
| airflow | 260 | HLL | Vsp clamp | High Limit → AV-239 |  |  |
|  |  |  |  | Input → AV-242 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-243 |  |  |
| damper | 270 | HLL | normalising flow | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-239 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-244 |  |  |
| damper | 280 | Division |  | Input → AV-243 |  |  |
|  |  |  |  | Divisor → AV-244 |  |  |
|  |  |  |  | Output → AV-245 |  |  |
| damper | 290 | Multiplication | Vsp % | Input → AV-245 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-246 |  |  |
| damper | 300 | Division |  | Input → AV-202 |  |  |
|  |  |  |  | Divisor → AV-244 |  |  |
|  |  |  |  | Output → AV-247 |  |  |
| damper | 310 | Multiplication | Vact % | Input → AV-247 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-248 |  |  |
| damper | 320 | Comparator | airflow SP > 0.5 L/s | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-243 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-133 |  |  |
| damper | 330 | Switch | Ki gated | Control → BV-133 |  |  |
|  |  |  |  | ON → AV-212 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-249 |  |  |
| damper | 340 | PID | damper PID (E = Vsp% - Vact%) | Kp → AV-211 |  |  |
|  |  |  |  | Ki → AV-249 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-248 |  |  |
|  |  |  |  | FB → AV-246 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-250 |  |  |
| damper | 350 | 2P-LC |  | Input → AV-250 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-251 |  |  |
| damper | 360 | HLL | damper % clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-251 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-252 |  |  |
| damper | — | Output | Damper command | In → AV-253 | | |
| damper | 370 | Switch | damper cmd (0 when no flow SP) | Control → BV-133 |  |  |
|  |  |  |  | ON → AV-252 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-253 |  |  |
| reheat | 380 | 2P-LC | DAT SP: SAT..DATmax over loop 0..50 | Input → AV-229 |  |  |
|  |  |  |  | OUT1 → AV-204 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → AV-217 |  |  |
|  |  |  |  | IN2 → 50 |  |  |
|  |  |  |  | Output → AV-254 |  |  |
| reheat | — | Output | Discharge air temp setpoint | In → AV-255 | | |
| reheat | 390 | HLL | DAT SP clamp | High Limit → AV-217 |  |  |
|  |  |  |  | Input → AV-254 |  |  |
|  |  |  |  | Low Limit → AV-204 |  |  |
|  |  |  |  | Output → AV-255 |  |  |
| reheat | 400 | Switch | Ki gated by heating state | Control → BV-132 |  |  |
|  |  |  |  | ON → AV-219 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-256 |  |  |
| reheat | 410 | PID | valve PID (E = DATsp - DAT) | Kp → AV-218 |  |  |
|  |  |  |  | Ki → AV-256 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-203 |  |  |
|  |  |  |  | FB → AV-255 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-257 |  |  |
| reheat | 420 | 2P-LC |  | Input → AV-257 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-258 |  |  |
| reheat | 430 | HLL | valve % clamp | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-258 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-259 |  |  |
| reheat | — | Output | Reheat valve command | In → AV-260 | | |
| reheat | 440 | Switch | valve cmd (0 unless heating state) | Control → BV-132 |  |  |
|  |  |  |  | ON → AV-259 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-260 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | occ, Tz = 20.5 (heating) | state 1, cooling loop 0, Vsp = Vheat-min until loop > 50, DAT SP = interp(loop_h) |
| 2 | Tz = 15.0 for 5 min | loop_h -> 100, Vsp -> 150, DAT SP -> 35 |
| 3 | Tz = 26 | state 3, Vsp follows cooling loop (reference model match) |
| 4 | unoccupied, Tz 22 | Vsp 0, valve 0, heating loop 0 |
| 5 | cool-down request | Vsp = 300 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- UNVERIFIED against the licensed G36 text: airflow setpoints in Warm-up / Setback / Setup (this library uses the heating/cooling loop-based flow with no minimum, i.e. 0 in deadband) and Cool-down (Vcool-max); occupied-mode mapping follows the common dual-maximum description.
- Loop gains/integral times are placeholders; PID Ki is per minute (Optergy PID), Kd = 0. Tune on site.
- Not included: occupied minimum resets (CO2/occupancy/window), state-change min-time delays, sensor-fault fallbacks, 'Vmin > Vcool-max' sanity checks, airflow sensor K-factor (use the box velocity-pressure block outside this program).
- Damper loop uses a PID on airflow normalised to % of the box maximum (Division guarded by max(flow, 1)); damper output is analog 0-100 %. For a floating (3-point) actuator add an FMC block (Dead Band, Input, Motor Time) after the damper command - not generated.
- Outputs are AV points; drive the physical AO/BO by Transfer or re-point the Output tag in PT.
- Max DAT is an absolute parameter (G36 uses a delta over zone temperature or an absolute limit - UNVERIFIED which).
- Validator: 44 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
