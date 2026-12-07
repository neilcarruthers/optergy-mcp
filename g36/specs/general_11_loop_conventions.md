# g36_loop_conventions  - Control loop conventions: enable, neutral start, rate limit
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.2-5.1.4, 5.1.8.1, 5.1.8.2, 5.1.9 (p.41)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_loop_conventions`), 16 logic blocks, validator errors 0, warnings 3 (3 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Template for `loop_pi()` and `rate_limit()`. Other areas can reuse the macros.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.2 | Loop enabled by the status of the controlled system (enable input). |
| 5.1.3/5.1.4 | On (re)enable Ki is restored and the integral starts at the neutral value 0 (STUP = 0 held by Reset while disabled); the output is 0 % (minimum control effect) while disabled. |
| 5.1.8.2 | Kd = 0. |
| 5.1.8.1 | `p_only=True` builds a limiting loop with Ki = 0. |
| 5.1.9 | Output rate limit: parameter %/min (default 25) applied by a 10 s stepper built from DOM/HLL/Switch blocks. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-557 | IN | Measured value |  | 0 |  |
| AV-558 | IN | Required value |  | 0 |  |
| BV-778 | IN | Loop enable (status of the controlled system) |  | 0 |  |
| AV-559 | PAR | Proportional gain (Default Value - 2 %/unit) | %/unit | 2 |  |
| AV-560 | PAR | Integral gain (Default Value - 1 %/min/unit) | %/min/unit | 1 |  |
| AV-568 | PAR | Output max rate of change [rl] (Default Value - 25 %/min) | %/min | 25 |  |
| AV-569 | PAR | Rate limiter update interval [rl] (Default Value - 10.0 s) | s | 10.0 |  |
| AV-566 | OUT | Loop output before the rate limiter | % |  |  |
| AV-567 | OUT | Loop output (rate limited) | % |  |  |
| AV-561 | scratch | lp_Ki (0 when disabled) |  |  |  |
| AV-562 | scratch | lp_PID |  |  |  |
| AV-563 | scratch | lp_50..100 -> 0..100 |  |  |  |
| AV-564 | scratch | lp_clamp 0..100 |  |  |  |
| AV-565 | scratch | lp_loop output (0 when disabled) |  |  |  |
| AV-570 | scratch | rl_rate-limited output | % |  |  |
| AV-571 | scratch | rl_%/s |  |  |  |
| AV-572 | scratch | rl_max step |  |  |  |
| AV-573 | scratch | rl_-max step |  |  |  |
| AV-574 | scratch | rl_x - out |  |  |  |
| AV-575 | scratch | rl_limited step |  |  |  |
| AV-576 | scratch | rl_next |  |  |  |
| BV-779 | scratch | rl_rate limiter tick |  |  |  |
| BV-780 | scratch | rl_not tick |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-160 | 16 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Loop enable (status of the controlled system) | Output → BV-778 | | |
| main | — | Input | Measured value | Output → AV-557 | | |
| main | — | Input | Required value | Output → AV-558 | | |
| main | — | Input | Proportional gain (Default Value - 2) | Output → AV-559 | | |
| main | — | Input | Integral gain (Default Value - 1) | Output → AV-560 | | |
| main | 10 | Switch | lp_Ki (0 when disabled) | Control → BV-778 |  |  |
|  |  |  |  | ON → AV-560 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-561 |  |  |
| main | 20 | PID | lp_PID | Kp → AV-559 |  |  |
|  |  |  |  | Ki → AV-561 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-557 |  |  |
|  |  |  |  | FB → AV-558 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 0 |  |  |
|  |  |  |  | Reset → BV-778 | ✓ |  |
|  |  |  |  | Output → AV-562 |  |  |
| main | 30 | 2P-LC | lp_50..100 -> 0..100 | Input → AV-562 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-563 |  |  |
| main | 40 | HLL | lp_clamp 0..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-563 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-564 |  |  |
| main | 50 | Multiplication | lp_loop output (0 when disabled) | Input → AV-564 |  |  |
|  |  |  |  | Multiplier → BV-778 |  |  |
|  |  |  |  | Output → AV-565 |  |  |
| main | — | Output | Loop output before the rate limiter | In → AV-566 | | |
| main | 60 | Transfer | loop output (unlimited) | Input → AV-565 |  |  |
|  |  |  |  | Output → AV-566 |  |  |
| main | — | Output | Loop output (rate limited) | In → AV-567 | | |
| main | — | Input | Output max rate of change [rl] (Default Value - 25) | Output → AV-568 | | |
| main | — | Input | Rate limiter update interval [rl] (Default Value - 10.0) | Output → AV-569 | | |
| main | 70 | Transfer | rl_not tick | Input → BV-779 | ✓ |  |
|  |  |  |  | Output → BV-780 |  |  |
| main | 80 | DOM | rl_tick timer | Delay (sec) → AV-569 |  |  |
|  |  |  |  | Input → BV-780 |  |  |
|  |  |  |  | Output → BV-779 |  |  |
| main | 90 | Division | rl_%/s | Input → AV-568 |  |  |
|  |  |  |  | Divisor → 60 |  |  |
|  |  |  |  | Output → AV-571 |  |  |
| main | 100 | Multiplication | rl_max step | Input → AV-571 |  |  |
|  |  |  |  | Multiplier → AV-569 |  |  |
|  |  |  |  | Output → AV-572 |  |  |
| main | 110 | Multiplication | rl_-max step | Input → AV-572 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-573 |  |  |
| main | 120 | Subtraction | rl_x - out | Input 1 → AV-565 |  |  |
|  |  |  |  | Input 2 → AV-570 |  |  |
|  |  |  |  | Output → AV-574 |  |  |
| main | 130 | HLL | rl_limited step | High Limit → AV-572 |  |  |
|  |  |  |  | Input → AV-574 |  |  |
|  |  |  |  | Low Limit → AV-573 |  |  |
|  |  |  |  | Output → AV-575 |  |  |
| main | 140 | Addition | rl_next | Input 1 → AV-570 |  |  |
|  |  |  |  | Input 2 → AV-575 |  |  |
|  |  |  |  | Output → AV-576 |  |  |
| main | 150 | Switch | rate-limited | Control → BV-779 |  |  |
|  |  |  |  | ON → AV-576 |  |  |
|  |  |  |  | OFF → AV-570 |  |  |
|  |  |  |  | Output → AV-570 |  |  |
| main | 160 | Transfer | loop output | Input → AV-570 |  |  |
|  |  |  |  | Output → AV-567 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | enable 0, error 10 | out 0 |
| 2 | enable 1 | out_raw 40 (P only), out rises <= 25 %/min |
| 3 | disable then enable | integral restarts from 0 |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Update interval 10 s -> actual rate up to 9 % slower than set (one PT cycle per tick): a maximum rate, so conservative.
- 2. Loops of the other areas are covered by their own matrices; this area only supplies the macro.
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
