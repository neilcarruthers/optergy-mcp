# g36_zone_tav  - Time-averaged ventilation
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one program instance per zone (VAV box)
Source SOO: ASHRAE Guideline 36-2021 5.2.2.1.a-h, 5.2.2.2 (p.64)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not run on a controller
Program file: tools/prog_zones.py (`g36_zone_tav`), 30 logic blocks, validator errors 0, warnings 4 (all intentional one-scan lags, see section 5)

## 0. Logic steps with clause numbers
| Clause | Logic step |
|---|---|
| 5.2.2.1 | TAV mode when 0 < Vspt < Vm (and tav_enable). |
| 5.2.2.1.a | TAVratio = Vspt / Vm. |
| 5.2.2.1.b | TCT = 15 min, adjustable. |
| 5.2.2.1.c-e | Open period OP = max(1.5 min, TCT x ratio); Vspt* = Vm while open. |
| 5.2.2.1.f | Closed period CP = TCT - OP, Vspt* = 0; tav_closed tells the VAV program to disable the damper loop with output 0; tav_last_pos holds the damper position of the open period. |
| 5.2.2.1.g | Open and closed periods alternate until Vspt > Vm. |
| 5.2.2.1.h | First open period = RNDM x OP, RNDM fixed per terminal unit (manual option the standard allows). |
| 5.2.2.2 | In TAV mode vspt_star replaces Vspt; otherwise it equals Vspt. |

## 1. Point schedule
Instance numbers are allocated by the offline registry (`build_all(av_base, bv_base)`); `IN (shared)` / `OUT (shared)` rows share one instance across the zones programs. Keys (interfaces/zones.md) are the cross-area contract, instance numbers are assigned at integration. Defaults are the standard's values with the printed-page citation in the clause column of section 0, except rows noted DESIGNER VALUE / placeholder.
| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-309 | IN | Active airflow setpoint Vspt (from the VAV program) | L/s | 0 |  |
| AV-310 | IN | Damper command (from the VAV program) | % | 0 |  |
| AV-311 | PAR | Lowest possible airflow setpoint allowed by the controls Vm (Default Value - 20 L/s) | L/s | 20 | DESIGNER VALUE - placeholder (box minimum controllable flow) |
| AV-312 | PAR | Total cycle time TCT (5.2.2.1.b) (Default Value - 15 min) | min | 15 |  |
| AV-313 | PAR | Minimum open period (5.2.2.1.d) (Default Value - 1.5 min) | min | 1.5 |  |
| AV-314 | PAR | RNDM initial open fraction 0..1 (fixed per terminal unit, 5.2.2.1.h) (Default Value - 0.5) |  | 0.5 |  |
| BV-260 | PAR | Time-averaged ventilation enabled (1 = yes) (Default Value - 1) |  | 1 |  |
| AV-325 | OUT | TAV airflow setpoint Vspt* (use instead of Vspt) | L/s |  |  |
| AV-327 | OUT | Damper position held from the previous open period | % |  |  |
| BV-265 | OUT | TAV mode active (Vspt nonzero and below Vm) |  |  |  |
| BV-275 | OUT | TAV closed period (disable damper loop, output 0) |  |  |  |
| AV-315 | scratch | Vm guard |  |  |  |
| AV-316 | scratch | TAVratio = Vspt/Vm (5.2.2.1.a) |  |  |  |
| AV-317 | scratch | TCT s |  |  |  |
| AV-318 | scratch | min open s |  |  |  |
| AV-319 | scratch | TCT x ratio |  |  |  |
| AV-320 | scratch | OP = max(1.5 min, TCT x ratio) (5.2.2.1.c-e) |  |  |  |
| AV-321 | scratch | TCT - OP |  |  |  |
| AV-322 | scratch | CP = TCT - OP (5.2.2.1.f) |  |  |  |
| AV-323 | scratch | RNDM x OP |  |  |  |
| AV-324 | scratch | open length (5.2.2.1.h) |  |  |  |
| AV-326 | scratch | Vm in open, 0 in closed |  |  |  |
| BV-261 | scratch | Vspt <= 0 |  |  |  |
| BV-262 | scratch | Vspt nonzero (exact, no comparator hold) |  |  |  |
| BV-263 | scratch | Vspt >= Vm |  |  |  |
| BV-264 | scratch | Vspt < Vm (exact) |  |  |  |
| BV-266 | scratch | First open period after entering TAV |  |  |  |
| BV-267 | scratch | TAV open period active |  |  |  |
| BV-268 | scratch | open timer gate |  |  |  |
| BV-269 | scratch | open period timer |  |  |  |
| BV-270 | scratch | closed timer gate |  |  |  |
| BV-271 | scratch | closed period timer |  |  |  |
| BV-272 | scratch | entering TAV mode |  |  |  |
| BV-273 | scratch | start open period |  |  |  |
| BV-274 | scratch | end open or leave TAV |  |  |  |
| BV-276 | scratch | TAV open period active in the previous scan |  |  |  |
| BV-277 | scratch | open period in TAV, not its first scan |  |  |  |

## 2. Pages
| Page | Seq band | Blocks |
|---|---|---|
| tav | 10-300 | 30 |

## 3. Block table
| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Active airflow setpoint Vspt (from the VAV program) | Output → AV-309 | | |
| main | — | Input | Damper command (from the VAV program) | Output → AV-310 | | |
| main | — | Input | Lowest possible airflow setpoint allowed by the controls Vm (Default Value - 20) | Output → AV-311 | | |
| main | — | Input | Total cycle time TCT (5.2.2.1.b) (Default Value - 15) | Output → AV-312 | | |
| main | — | Input | Minimum open period (5.2.2.1.d) (Default Value - 1.5) | Output → AV-313 | | |
| main | — | Input | RNDM initial open fraction 0..1 (fixed per terminal unit, 5.2.2.1.h) (Default Value - 0.5) | Output → AV-314 | | |
| main | — | Input | Time-averaged ventilation enabled (1 = yes) (Default Value - 1) | Output → BV-260 | | |
| tav | 10 | Within | Vspt <= 0 | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-309 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → BV-261 |  |  |
| tav | 20 | And | Vspt nonzero (exact, no comparator hold) | Input 1 → BV-261 | ✓ |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → BV-262 |  |  |
| tav | 30 | Within | Vspt >= Vm | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-309 |  |  |
|  |  |  |  | Low Limit → AV-311 |  |  |
|  |  |  |  | Output → BV-263 |  |  |
| tav | 40 | And | Vspt < Vm (exact) | Input 1 → BV-263 | ✓ |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → BV-264 |  |  |
| tav | — | Output | TAV mode active (Vspt nonzero and below Vm) | In → BV-265 | | |
| tav | 50 | And | TAV mode (5.2.2.1) | Input 1 → BV-262 |  |  |
|  |  |  |  | Input 2 → BV-264 |  |  |
|  |  |  |  | Input 3 → BV-260 |  |  |
|  |  |  |  | Output → BV-265 |  |  |
| tav | 60 | HLL | Vm guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-311 |  |  |
|  |  |  |  | Low Limit → 0.001 |  |  |
|  |  |  |  | Output → AV-315 |  |  |
| tav | 70 | Division | TAVratio = Vspt/Vm (5.2.2.1.a) | Input → AV-309 |  |  |
|  |  |  |  | Divisor → AV-315 |  |  |
|  |  |  |  | Output → AV-316 |  |  |
| tav | 80 | Multiplication | TCT s | Input → AV-312 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-317 |  |  |
| tav | 90 | Multiplication | min open s | Input → AV-313 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-318 |  |  |
| tav | 100 | Multiplication | TCT x ratio | Input → AV-317 |  |  |
|  |  |  |  | Multiplier → AV-316 |  |  |
|  |  |  |  | Output → AV-319 |  |  |
| tav | 110 | HLL | OP = max(1.5 min, TCT x ratio) (5.2.2.1.c-e) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-318 |  |  |
|  |  |  |  | Low Limit → AV-319 |  |  |
|  |  |  |  | Output → AV-320 |  |  |
| tav | 120 | Subtraction | TCT - OP | Input 1 → AV-317 |  |  |
|  |  |  |  | Input 2 → AV-320 |  |  |
|  |  |  |  | Output → AV-321 |  |  |
| tav | 130 | HLL | CP = TCT - OP (5.2.2.1.f) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-321 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-322 |  |  |
| tav | 140 | Multiplication | RNDM x OP | Input → AV-314 |  |  |
|  |  |  |  | Multiplier → AV-320 |  |  |
|  |  |  |  | Output → AV-323 |  |  |
| tav | 150 | Switch | open length (5.2.2.1.h) | Control → BV-266 |  |  |
|  |  |  |  | ON → AV-323 |  |  |
|  |  |  |  | OFF → AV-320 |  |  |
|  |  |  |  | Output → AV-324 |  |  |
| tav | 160 | And | open timer gate | Input 1 → BV-265 |  |  |
|  |  |  |  | Input 2 → BV-267 |  |  |
|  |  |  |  | Output → BV-268 |  |  |
| tav | 170 | DOM | open period timer | Delay (sec) → AV-324 |  |  |
|  |  |  |  | Input → BV-268 |  |  |
|  |  |  |  | Output → BV-269 |  |  |
| tav | 180 | And | closed timer gate | Input 1 → BV-265 |  |  |
|  |  |  |  | Input 2 → BV-267 | ✓ |  |
|  |  |  |  | Output → BV-270 |  |  |
| tav | 190 | DOM | closed period timer | Delay (sec) → AV-322 |  |  |
|  |  |  |  | Input → BV-270 |  |  |
|  |  |  |  | Output → BV-271 |  |  |
| tav | 200 | SingleShot | entering TAV mode | Input → BV-265 |  |  |
|  |  |  |  | Output → BV-272 |  |  |
| tav | 210 | Latch | first-cycle flag | SET → BV-272 |  |  |
|  |  |  |  | RESET → BV-269 |  |  |
|  |  |  |  | Output → BV-266 |  |  |
| tav | 220 | Or | start open period | Input 1 → BV-272 |  |  |
|  |  |  |  | Input 2 → BV-271 |  |  |
|  |  |  |  | Output → BV-273 |  |  |
| tav | 230 | Or | end open or leave TAV | Input 1 → BV-269 |  |  |
|  |  |  |  | Input 2 → BV-265 | ✓ |  |
|  |  |  |  | Output → BV-274 |  |  |
| tav | 240 | Latch | open/closed alternation (5.2.2.1.g) | SET → BV-273 |  |  |
|  |  |  |  | RESET → BV-274 |  |  |
|  |  |  |  | Output → BV-267 |  |  |
| tav | — | Output | TAV airflow setpoint Vspt* (use instead of Vspt) | In → AV-325 | | |
| tav | 250 | Switch | Vm in open, 0 in closed | Control → BV-267 |  |  |
|  |  |  |  | ON → AV-311 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-326 |  |  |
| tav | 260 | Switch | Vspt overridden in TAV mode (5.2.2.2) | Control → BV-265 |  |  |
|  |  |  |  | ON → AV-326 |  |  |
|  |  |  |  | OFF → AV-309 |  |  |
|  |  |  |  | Output → AV-325 |  |  |
| tav | — | Output | TAV closed period (disable damper loop, output 0) | In → BV-275 | | |
| tav | 270 | And | closed period (5.2.2.1.f) | Input 1 → BV-265 |  |  |
|  |  |  |  | Input 2 → BV-267 | ✓ |  |
|  |  |  |  | Output → BV-275 |  |  |
| tav | — | Output | Damper position held from the previous open period | In → AV-327 | | |
| tav | 280 | And | open period in TAV, not its first scan | Input 1 → BV-265 |  |  |
|  |  |  |  | Input 2 → BV-267 |  |  |
|  |  |  |  | Input 3 → BV-276 |  |  |
|  |  |  |  | Output → BV-277 |  |  |
| tav | 290 | Switch | track damper in open period, hold in closed and in the first open scan (5.2.2.1.f) | Control → BV-277 |  |  |
|  |  |  |  | ON → AV-310 |  |  |
|  |  |  |  | OFF → AV-327 |  |  |
|  |  |  |  | Output → AV-327 |  |  |
| tav | 300 | Transfer | prev-value copy | Input → BV-267 |  |  |
|  |  |  |  | Output → BV-276 |  |  |

## 4. Expected Live-Mode results (test script; mirrors tests/test_zones.py)
| Step | Force / condition | Expect |
|---|---|---|
| 1 | Vm 40, Vspt 10, RNDM 0.5 | open 112.5 s, closed 675 s, open 225 s ... |
| 2 | Vspt 2 | OP 90 s, CP 810 s |
| 3 | Vspt >= Vm or 0 | vspt_star = Vspt |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- Comparator boundary (equality) behaviour is UNCONFIRMED; no logic here depends on exact equality except `above/below` thresholds, which are read as strictly greater/less.
- Within is inclusive (documented); used for `DAT <= Tz`, mode selection and `output is zero` tests.
- DOM delay of 86400 s (Level 3 post-exit) and 604800 s (Level 4 post-exit) is longer than any documented sample: UNCONFIRMED that the block accepts it.
- Single Shot is a one-scan pulse (documented); latch retention through power cycle UNCONFIRMED.
- Intentional one-scan-lag validator warnings: previous-value copies, state/timer feedback, rate-limiter self reads. No other lag warnings.
- Local adjustment offsets are AV inputs: persistence across restart is UNCONFIRMED.
- Defaults for Kp/Ki, Vbz-A, Vbz-P, Vmin, Vm, Varea-min, Vocc-min, RNDM are placeholders, not standard values.
- Nothing here has been run on a controller.
