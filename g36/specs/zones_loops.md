# g36_zone_loops  - Zone control loops and zone state
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one program instance per zone (VAV box)
Source SOO: ASHRAE Guideline 36-2021 5.3.4.1-5.3.4.5, 5.3.5.1-5.3.5.3 (p.67-68); 5.1.2, 5.1.3, 5.1.8, 5.1.9 (p.41)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not run on a controller
Program file: tools/prog_zones.py (`g36_zone_loops`), 37 logic blocks, validator errors 0, warnings 9 (all intentional one-scan lags, see section 5)

## 0. Logic steps with clause numbers
| Clause | Logic step |
|---|---|
| 5.3.4.1.b | Cooling loop enabled when Tz > Tclg; disabled when Tz < Tclg and the loop output has been zero for 30 s (Latch + DOM). |
| 5.3.4.1.a | Heating loop enabled when Tz < Thtg; disabled when Tz > Thtg and the loop output has been zero for 30 s. |
| 5.1.2/5.1.3 | Ki is switched to 0 while a loop is disabled, which parks the integral at the neutral value (STUP = 0); the output is forced to 0. |
| 5.3.4.2/5.3.4.3 | PID output 50..100 maps to loop 0..100 % (0 = no cooling/heating, 100 = full). |
| 5.3.4.4/5.1.8.2 | PI only: Kd = 0, Kp and Ki are operator parameters; defaults are tuning placeholders (the standard gives none). |
| 5.1.9 | Output rate limit, default 25 %/min, adjustable: update every tick_s seconds by at most rate*tick/60 percent. |
| 5.3.5.1 | Heating state: heating loop nonzero and cooling loop zero. |
| 5.3.5.2 | Cooling state: cooling loop nonzero and heating loop zero. |
| 5.3.5.3 | Deadband: otherwise (including both loops nonzero). |

## 1. Point schedule
Instance numbers are allocated by the offline registry (`build_all(av_base, bv_base)`); `IN (shared)` / `OUT (shared)` rows share one instance across the zones programs. Keys (interfaces/zones.md) are the cross-area contract, instance numbers are assigned at integration. Defaults are the standard's values with the printed-page citation in the clause column of section 0, except rows noted DESIGNER VALUE / placeholder.
| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-151 | IN (shared) | Zone cooling setpoint | C | 24 |  |
| AV-152 | IN (shared) | Zone heating setpoint | C | 21 |  |
| AV-155 | IN | Zone temperature | C | 22 |  |
| AV-156 | PAR | Cooling loop Kp (PID units per K; loop % = 2x) (Default Value - 25 units/K) | units/K | 25 | tuning placeholder; G36 gives no value |
| AV-157 | PAR | Cooling loop Ki (small vs Kp, 5.3.4.4) (Default Value - 2 units/min/K) | units/min/K | 2 | tuning placeholder |
| AV-158 | PAR | Heating loop Kp (PID units per K; loop % = 2x) (Default Value - 25 units/K) | units/K | 25 | tuning placeholder |
| AV-159 | PAR | Heating loop Ki (small vs Kp, 5.3.4.4) (Default Value - 2 units/min/K) | units/min/K | 2 | tuning placeholder |
| AV-160 | PAR | Loop output max rate of change (5.1.9) (Default Value - 25 %/min) | %/min | 25 |  |
| AV-161 | PAR | Rate limiter update interval (Default Value - 5 s) | s | 5 |  |
| AV-162 | PAR | Loop disable delay at zero output (5.3.4.1) (Default Value - 30 s) | s | 30 |  |
| AV-166 | OUT | Cooling loop output | % |  |  |
| AV-175 | OUT | Heating loop output | % |  |  |
| AV-184 | OUT | Zone state (1 Heating, 2 Deadband, 3 Cooling) | enum |  |  |
| BV-137 | OUT | Zone state cooling flag |  |  |  |
| BV-138 | OUT | Zone state heating flag |  |  |  |
| AV-163 | scratch | rate x interval |  |  |  |
| AV-164 | scratch | max step per update (%) |  |  |  |
| AV-165 | scratch | -step |  |  |  |
| AV-167 | scratch | clg Ki gated; parks integral at neutral (5.1.3) |  |  |  |
| AV-168 | scratch | clg PID (PI only, Kd = 0; 5.3.4.4, 5.1.8.2) |  |  |  |
| AV-169 | scratch | clg PID 50..100 -> 0..100 % |  |  |  |
| AV-170 | scratch | clg loop demand 0..100 % |  |  |  |
| AV-171 | scratch | clg demand - output |  |  |  |
| AV-172 | scratch | clg limited change |  |  |  |
| AV-173 | scratch | clg rate-limited value |  |  |  |
| AV-174 | scratch | clg update on tick (5.1.9) |  |  |  |
| AV-176 | scratch | htg Ki gated; parks integral at neutral (5.1.3) |  |  |  |
| AV-177 | scratch | htg PID (PI only, Kd = 0; 5.3.4.4, 5.1.8.2) |  |  |  |
| AV-178 | scratch | htg PID 50..100 -> 0..100 % |  |  |  |
| AV-179 | scratch | htg loop demand 0..100 % |  |  |  |
| AV-180 | scratch | htg demand - output |  |  |  |
| AV-181 | scratch | htg limited change |  |  |  |
| AV-182 | scratch | htg rate-limited value |  |  |  |
| AV-183 | scratch | htg update on tick (5.1.9) |  |  |  |
| AV-185 | scratch | heating or deadband |  |  |  |
| BV-125 | scratch | Rate limiter step pulse |  |  |  |
| BV-126 | scratch | tick timer gate |  |  |  |
| BV-127 | scratch | Tz above Tclg |  |  |  |
| BV-128 | scratch | clg loop output is zero |  |  |  |
| BV-129 | scratch | clg below setpoint and zero |  |  |  |
| BV-130 | scratch | clg zero for 30 s (5.3.4.1) |  |  |  |
| BV-131 | scratch | clg loop enabled (5.3.4.1) |  |  |  |
| BV-132 | scratch | Tz below Thtg |  |  |  |
| BV-133 | scratch | htg loop output is zero |  |  |  |
| BV-134 | scratch | htg below setpoint and zero |  |  |  |
| BV-135 | scratch | htg zero for 30 s (5.3.4.1) |  |  |  |
| BV-136 | scratch | htg loop enabled (5.3.4.1) |  |  |  |

## 2. Pages
| Page | Seq band | Blocks |
|---|---|---|
| tick | 10-60 | 6 |
| cooling | 70-200 | 14 |
| heating | 210-330 | 13 |
| state | 340-370 | 4 |

## 3. Block table
| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-155 | | |
| main | — | Input | Zone cooling setpoint | Output → AV-151 | | |
| main | — | Input | Zone heating setpoint | Output → AV-152 | | |
| main | — | Input | Cooling loop Kp (PID units per K; loop % = 2x) (Default Value - 25) | Output → AV-156 | | |
| main | — | Input | Cooling loop Ki (small vs Kp, 5.3.4.4) (Default Value - 2) | Output → AV-157 | | |
| main | — | Input | Heating loop Kp (PID units per K; loop % = 2x) (Default Value - 25) | Output → AV-158 | | |
| main | — | Input | Heating loop Ki (small vs Kp, 5.3.4.4) (Default Value - 2) | Output → AV-159 | | |
| main | — | Input | Loop output max rate of change (5.1.9) (Default Value - 25) | Output → AV-160 | | |
| main | — | Input | Rate limiter update interval (Default Value - 5) | Output → AV-161 | | |
| main | — | Input | Loop disable delay at zero output (5.3.4.1) (Default Value - 30) | Output → AV-162 | | |
| tick | 10 | And | tick timer gate | Input 1 → BV-125 | ✓ |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → BV-126 |  |  |
| tick | 20 | DOM | tick timer -> pulse | Delay (sec) → AV-161 |  |  |
|  |  |  |  | Input → BV-126 |  |  |
|  |  |  |  | Output → BV-125 |  |  |
| tick | 30 | Multiplication | rate x interval | Input → AV-160 |  |  |
|  |  |  |  | Multiplier → AV-161 |  |  |
|  |  |  |  | Output → AV-163 |  |  |
| tick | 40 | Division | max step per update (%) | Input → AV-163 |  |  |
|  |  |  |  | Divisor → 60 |  |  |
|  |  |  |  | Output → AV-164 |  |  |
| tick | 50 | Multiplication | -step | Input → AV-164 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-165 |  |  |
| tick | 60 | Comparator | Tz above Tclg | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-155 |  |  |
|  |  |  |  | Minus Input → AV-151 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-127 |  |  |
| cooling | — | Output | Cooling loop output | In → AV-166 | | |
| cooling | 70 | Within | clg loop output is zero | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-166 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → BV-128 |  |  |
| cooling | 80 | And | clg below setpoint and zero | Input 1 → BV-127 | ✓ |  |
|  |  |  |  | Input 2 → BV-128 |  |  |
|  |  |  |  | Output → BV-129 |  |  |
| cooling | 90 | DOM | clg zero for 30 s (5.3.4.1) | Delay (sec) → AV-162 |  |  |
|  |  |  |  | Input → BV-129 |  |  |
|  |  |  |  | Output → BV-130 |  |  |
| cooling | 100 | Latch | clg loop enabled (5.3.4.1) | SET → BV-127 |  |  |
|  |  |  |  | RESET → BV-130 |  |  |
|  |  |  |  | Output → BV-131 |  |  |
| cooling | 110 | Switch | clg Ki gated; parks integral at neutral (5.1.3) | Control → BV-131 |  |  |
|  |  |  |  | ON → AV-157 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-167 |  |  |
| cooling | 120 | PID | clg PID (PI only, Kd = 0; 5.3.4.4, 5.1.8.2) | Kp → AV-156 |  |  |
|  |  |  |  | Ki → AV-167 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-151 |  |  |
|  |  |  |  | FB → AV-155 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-168 |  |  |
| cooling | 130 | 2P-LC | clg PID 50..100 -> 0..100 % | Input → AV-168 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-169 |  |  |
| cooling | 140 | HLL | clg loop demand 0..100 % | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-169 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-170 |  |  |
| cooling | 150 | Subtraction | clg demand - output | Input 1 → AV-170 |  |  |
|  |  |  |  | Input 2 → AV-166 |  |  |
|  |  |  |  | Output → AV-171 |  |  |
| cooling | 160 | HLL | clg limited change | High Limit → AV-164 |  |  |
|  |  |  |  | Input → AV-171 |  |  |
|  |  |  |  | Low Limit → AV-165 |  |  |
|  |  |  |  | Output → AV-172 |  |  |
| cooling | 170 | Addition | clg rate-limited value | Input 1 → AV-166 |  |  |
|  |  |  |  | Input 2 → AV-172 |  |  |
|  |  |  |  | Output → AV-173 |  |  |
| cooling | 180 | Switch | clg update on tick (5.1.9) | Control → BV-125 |  |  |
|  |  |  |  | ON → AV-173 |  |  |
|  |  |  |  | OFF → AV-166 |  |  |
|  |  |  |  | Output → AV-174 |  |  |
| cooling | 190 | Switch | clg loop output (0 when disabled) | Control → BV-131 |  |  |
|  |  |  |  | ON → AV-174 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-166 |  |  |
| cooling | 200 | Comparator | Tz below Thtg | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-152 |  |  |
|  |  |  |  | Minus Input → AV-155 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-132 |  |  |
| heating | — | Output | Heating loop output | In → AV-175 | | |
| heating | 210 | Within | htg loop output is zero | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-175 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → BV-133 |  |  |
| heating | 220 | And | htg below setpoint and zero | Input 1 → BV-132 | ✓ |  |
|  |  |  |  | Input 2 → BV-133 |  |  |
|  |  |  |  | Output → BV-134 |  |  |
| heating | 230 | DOM | htg zero for 30 s (5.3.4.1) | Delay (sec) → AV-162 |  |  |
|  |  |  |  | Input → BV-134 |  |  |
|  |  |  |  | Output → BV-135 |  |  |
| heating | 240 | Latch | htg loop enabled (5.3.4.1) | SET → BV-132 |  |  |
|  |  |  |  | RESET → BV-135 |  |  |
|  |  |  |  | Output → BV-136 |  |  |
| heating | 250 | Switch | htg Ki gated; parks integral at neutral (5.1.3) | Control → BV-136 |  |  |
|  |  |  |  | ON → AV-159 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-176 |  |  |
| heating | 260 | PID | htg PID (PI only, Kd = 0; 5.3.4.4, 5.1.8.2) | Kp → AV-158 |  |  |
|  |  |  |  | Ki → AV-176 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-155 |  |  |
|  |  |  |  | FB → AV-152 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-177 |  |  |
| heating | 270 | 2P-LC | htg PID 50..100 -> 0..100 % | Input → AV-177 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-178 |  |  |
| heating | 280 | HLL | htg loop demand 0..100 % | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-178 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-179 |  |  |
| heating | 290 | Subtraction | htg demand - output | Input 1 → AV-179 |  |  |
|  |  |  |  | Input 2 → AV-175 |  |  |
|  |  |  |  | Output → AV-180 |  |  |
| heating | 300 | HLL | htg limited change | High Limit → AV-164 |  |  |
|  |  |  |  | Input → AV-180 |  |  |
|  |  |  |  | Low Limit → AV-165 |  |  |
|  |  |  |  | Output → AV-181 |  |  |
| heating | 310 | Addition | htg rate-limited value | Input 1 → AV-175 |  |  |
|  |  |  |  | Input 2 → AV-181 |  |  |
|  |  |  |  | Output → AV-182 |  |  |
| heating | 320 | Switch | htg update on tick (5.1.9) | Control → BV-125 |  |  |
|  |  |  |  | ON → AV-182 |  |  |
|  |  |  |  | OFF → AV-175 |  |  |
|  |  |  |  | Output → AV-183 |  |  |
| heating | 330 | Switch | htg loop output (0 when disabled) | Control → BV-136 |  |  |
|  |  |  |  | ON → AV-183 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-175 |  |  |
| state | — | Output | Zone state cooling flag | In → BV-137 | | |
| state | 340 | And | Cooling: clg loop nonzero, htg loop zero (5.3.5.2) | Input 1 → BV-128 | ✓ |  |
|  |  |  |  | Input 2 → BV-133 |  |  |
|  |  |  |  | Output → BV-137 |  |  |
| state | — | Output | Zone state heating flag | In → BV-138 | | |
| state | 350 | And | Heating: htg loop nonzero, clg loop zero (5.3.5.1) | Input 1 → BV-133 | ✓ |  |
|  |  |  |  | Input 2 → BV-128 |  |  |
|  |  |  |  | Output → BV-138 |  |  |
| state | — | Output | Zone state (1 Heating, 2 Deadband, 3 Cooling) | In → AV-184 | | |
| state | 360 | Switch | heating or deadband | Control → BV-138 |  |  |
|  |  |  |  | ON → 1 |  |  |
|  |  |  |  | OFF → 2 |  |  |
|  |  |  |  | Output → AV-185 |  |  |
| state | 370 | Switch | Deadband otherwise (5.3.5.3) | Control → BV-137 |  |  |
|  |  |  |  | ON → 3 |  |  |
|  |  |  |  | OFF → AV-185 |  |  |
|  |  |  |  | Output → AV-184 |  |  |

## 4. Expected Live-Mode results (test script; mirrors tests/test_zones.py)
| Step | Force / condition | Expect |
|---|---|---|
| 1 | Tz = Tclg | loops 0, state 2 |
| 2 | Tz = Tclg + 2 K | loop_c rises <= 25 %/min, state 3 |
| 3 | Tz = Thtg - 1 K | loop_h rises, loop_c decays, state 1 |
| 4 | Tz between setpoints for > 30 s after loops reach 0 | both 0, state 2 |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- Comparator boundary (equality) behaviour is UNCONFIRMED; no logic here depends on exact equality except `above/below` thresholds, which are read as strictly greater/less.
- Within is inclusive (documented); used for `DAT <= Tz`, mode selection and `output is zero` tests.
- DOM delay of 86400 s (Level 3 post-exit) and 604800 s (Level 4 post-exit) is longer than any documented sample: UNCONFIRMED that the block accepts it.
- Single Shot is a one-scan pulse (documented); latch retention through power cycle UNCONFIRMED.
- Intentional one-scan-lag validator warnings: previous-value copies, state/timer feedback, rate-limiter self reads. No other lag warnings.
- Local adjustment offsets are AV inputs: persistence across restart is UNCONFIRMED.
- Defaults for Kp/Ki, Vbz-A, Vbz-P, Vmin, Vm, Varea-min, Vocc-min, RNDM are placeholders, not standard values.
- Nothing here has been run on a controller.
