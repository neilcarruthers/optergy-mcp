# g36_lead_standby  - Lead/standby for continuously running equipment
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.15.4.b (p.49)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_lead_standby`), 23 logic blocks, validator errors 0, warnings 6 (6 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Two devices that run continuously: weekly lead/standby swap based on Staging Runtime.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.15.4.b | At the adjustable day of week and time (defaults Tuesday 10:00 as in the standard's example; day numbering 1 = Sunday) the swap event fires once. |
| 5.1.15.4.b | If the lead has more Staging Runtime than the standby: start the standby first; keep the former lead ON until the standby is proven ON; then switch positions and stop the former lead. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-405 | IN | Day of week (1 = Sunday) |  | 1 |  |
| AV-406 | IN | Time of day | h | 0 |  |
| BV-567 | IN | Plant requires the equipment |  | 0 |  |
| BV-568 | IN | Equipment 1 status |  | 0 |  |
| BV-569 | IN | Equipment 2 status |  | 0 |  |
| BV-570 | IN | Reset Staging Runtime 1 |  | 0 |  |
| BV-571 | IN | Reset Staging Runtime 2 |  | 0 |  |
| AV-413 | PAR | Lead/standby swap day of week (1 = Sunday) (Default Value - 3) |  | 3 |  |
| AV-414 | PAR | Lead/standby swap time of day (Default Value - 10 h) | h | 10 |  |
| AV-409 | OUT | Staging Runtime 1 | h |  |  |
| AV-412 | OUT | Staging Runtime 2 | h |  |  |
| BV-572 | OUT | Equipment 1 is the lead (initial value 1) |  |  |  |
| BV-583 | OUT | Equipment 1 start command |  |  |  |
| BV-585 | OUT | Equipment 2 start command |  |  |  |
| AV-407 | scratch | lifetime runtime 1 |  |  |  |
| AV-408 | scratch | staging baseline 1 | h |  |  |
| AV-410 | scratch | lifetime runtime 2 |  |  |  |
| AV-411 | scratch | staging baseline 2 | h |  |  |
| AV-415 | scratch | ls_lead staging hours |  |  |  |
| AV-416 | scratch | ls_standby staging hours |  |  |  |
| BV-573 | scratch | ls_swap pending (standby starting) |  |  |  |
| BV-574 | scratch | ls_dow == swap day |  |  |  |
| BV-575 | scratch | ls_time >= swap time |  |  |  |
| BV-576 | scratch | ls_swap time reached |  |  |  |
| BV-577 | scratch | ls_swap time event |  |  |  |
| BV-578 | scratch | x <= y |  |  |  |
| BV-579 | scratch | ls_lead has more hours |  |  |  |
| BV-580 | scratch | ls_standby status |  |  |  |
| BV-581 | scratch | ls_standby proven: swap now |  |  |  |
| BV-582 | scratch | ls_start swap |  |  |  |
| BV-584 | scratch | Or 200 |  |  |  |
| BV-586 | scratch | Or 220 |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-230 | 23 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Plant requires the equipment | Output → BV-567 | | |
| main | — | Input | Equipment 1 status | Output → BV-568 | | |
| main | — | Input | Equipment 2 status | Output → BV-569 | | |
| main | — | Input | Day of week (1 = Sunday) | Output → AV-405 | | |
| main | — | Input | Time of day | Output → AV-406 | | |
| main | 10 | Runtime | lifetime runtime 1 | Input → BV-568 |  |  |
|  |  |  |  | Output → AV-407 |  |  |
| main | — | Input | Reset Staging Runtime 1 | Output → BV-570 | | |
| main | — | Output | Staging Runtime 1 | In → AV-409 | | |
| main | 20 | Subtraction | staging runtime 1 | Input 1 → AV-407 |  |  |
|  |  |  |  | Input 2 → AV-408 |  |  |
|  |  |  |  | Output → AV-409 |  |  |
| main | 30 | Switch | baseline 1 reset | Control → BV-570 |  |  |
|  |  |  |  | ON → AV-407 |  |  |
|  |  |  |  | OFF → AV-408 |  |  |
|  |  |  |  | Output → AV-408 |  |  |
| main | 40 | Runtime | lifetime runtime 2 | Input → BV-569 |  |  |
|  |  |  |  | Output → AV-410 |  |  |
| main | — | Input | Reset Staging Runtime 2 | Output → BV-571 | | |
| main | — | Output | Staging Runtime 2 | In → AV-412 | | |
| main | 50 | Subtraction | staging runtime 2 | Input 1 → AV-410 |  |  |
|  |  |  |  | Input 2 → AV-411 |  |  |
|  |  |  |  | Output → AV-412 |  |  |
| main | 60 | Switch | baseline 2 reset | Control → BV-571 |  |  |
|  |  |  |  | ON → AV-410 |  |  |
|  |  |  |  | OFF → AV-411 |  |  |
|  |  |  |  | Output → AV-411 |  |  |
| main | — | Input | Lead/standby swap day of week (1 = Sunday) (Default Value - 3) | Output → AV-413 | | |
| main | — | Input | Lead/standby swap time of day (Default Value - 10) | Output → AV-414 | | |
| main | — | Output | Equipment 1 is the lead (initial value 1) | In → BV-572 | | |
| main | 70 | Within | ls_dow == swap day | High Limit → AV-413 |  |  |
|  |  |  |  | Input → AV-405 |  |  |
|  |  |  |  | Low Limit → AV-413 |  |  |
|  |  |  |  | Output → BV-574 |  |  |
| main | 80 | Within | ls_time >= swap time | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-406 |  |  |
|  |  |  |  | Low Limit → AV-414 |  |  |
|  |  |  |  | Output → BV-575 |  |  |
| main | 90 | And | ls_swap time reached | Input 1 → BV-574 |  |  |
|  |  |  |  | Input 2 → BV-575 |  |  |
|  |  |  |  | Output → BV-576 |  |  |
| main | 100 | SingleShot | ls_swap time event | Input → BV-576 |  |  |
|  |  |  |  | Output → BV-577 |  |  |
| main | 110 | Switch | ls_lead staging hours | Control → BV-572 |  |  |
|  |  |  |  | ON → AV-409 |  |  |
|  |  |  |  | OFF → AV-412 |  |  |
|  |  |  |  | Output → AV-415 |  |  |
| main | 120 | Switch | ls_standby staging hours | Control → BV-572 |  |  |
|  |  |  |  | ON → AV-412 |  |  |
|  |  |  |  | OFF → AV-409 |  |  |
|  |  |  |  | Output → AV-416 |  |  |
| main | 130 | Within | x <= y | High Limit → AV-416 |  |  |
|  |  |  |  | Input → AV-415 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-578 |  |  |
| main | 140 | Transfer | ls_lead has more hours | Input → BV-578 | ✓ |  |
|  |  |  |  | Output → BV-579 |  |  |
| main | 150 | Switch | ls_standby status | Control → BV-572 |  |  |
|  |  |  |  | ON → BV-569 |  |  |
|  |  |  |  | OFF → BV-568 |  |  |
|  |  |  |  | Output → BV-580 |  |  |
| main | 160 | And | ls_standby proven: swap now | Input 1 → BV-573 |  |  |
|  |  |  |  | Input 2 → BV-580 |  |  |
|  |  |  |  | Output → BV-581 |  |  |
| main | 170 | Switch | ls_lead position | Control → BV-581 |  |  |
|  |  |  |  | ON → BV-572 | ✓ |  |
|  |  |  |  | OFF → BV-572 |  |  |
|  |  |  |  | Output → BV-572 |  |  |
| main | 180 | And | ls_start swap | Input 1 → BV-577 |  |  |
|  |  |  |  | Input 2 → BV-579 |  |  |
|  |  |  |  | Input 3 → BV-567 |  |  |
|  |  |  |  | Output → BV-582 |  |  |
| main | 190 | Latch | ls_swap pending | SET → BV-582 |  |  |
|  |  |  |  | RESET → BV-581 |  |  |
|  |  |  |  | Output → BV-573 |  |  |
| main | — | Output | Equipment 1 start command | In → BV-583 | | |
| main | 200 | Or |  | Input 1 → BV-572 |  |  |
|  |  |  |  | Input 2 → BV-573 |  |  |
|  |  |  |  | Output → BV-584 |  |  |
| main | 210 | And | ls_command 1 | Input 1 → BV-567 |  |  |
|  |  |  |  | Input 2 → BV-584 |  |  |
|  |  |  |  | Output → BV-583 |  |  |
| main | — | Output | Equipment 2 start command | In → BV-585 | | |
| main | 220 | Or |  | Input 1 → BV-572 | ✓ |  |
|  |  |  |  | Input 2 → BV-573 |  |  |
|  |  |  |  | Output → BV-586 |  |  |
| main | 230 | And | ls_command 2 | Input 1 → BV-567 |  |  |
|  |  |  |  | Input 2 → BV-586 |  |  |
|  |  |  |  | Output → BV-585 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | dow 3, tod 10:00, lead hours > standby | both commanded; former lead stays on until sts2 = 1; then c1 = 0, c2 = 1 |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Day of week and time of day are inputs (`site.dow`, `site.tod_h`) from a clock/Schedule block; the Schedule block pins/units are UNCONFIRMED.
- 2. Two devices only.
- 3. A standby that never proves keeps the swap pending (no timeout in the standard).
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
