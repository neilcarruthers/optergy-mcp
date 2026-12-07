# g36_trim_respond  - Trim & Respond macro and generic program
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.14.1-5.1.14.4, Table 5.1.14.3, Informative Table 5.1.14.4 and worked example (p.44-47); 5.1.6 (p.41)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_trim_respond`), 20 logic blocks, validator errors 0, warnings 3 (3 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Generic T&R reset program. The macro `trim_respond()` in tools/prog_general.py is the reference implementation that the AHU and plant areas can import; this program instantiates it with the numbers of Informative Table 5.1.14.4 (VAV static pressure example, SI).

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.1.14.4 | Device OFF (start command off) -> setpoint = SP0. First scan after power-up also gives SP0 (init latch placed last). |
| 5.1.6 | Proven ON = start command AND status both ON (status matches command). A device without status: wire the command to both. |
| 5.1.14.4 | Reset logic active while proven ON, starting Td after the START COMMAND (DOM on the command, ANDed with proven ON). Td default 300 s = 5 min (Informative Table 5.1.14.4, p.46). |
| 5.1.14.4 | Every time step T while active (T = 120 s = 2 min, p.46): one step pulse (DOM timer on its own inverted output, so the period is T plus one PT cycle). |
| 5.1.14.4 | If R <= I (I = 2, p.46) the step is SPtrim (-10 Pa). R <= I is the Within block R-I in [-big, 0], exact at equality (Comparator would hold state). |
| 5.1.14.4 | If R > I the step is SPres x (R - I) (SPres = 15 Pa) limited to SPres-max (37 Pa). Only one of trim / response is applied per step (see open item 1). |
| Table 5.1.14.3 | SPres has the opposite sign to SPtrim and SPres-max the same sign as SPres: the limit is applied on the magnitude in the direction of SPres (two HLL blocks selected by the sign of SPres). There is no separate direction parameter. |
| 5.1.14.4 | New SP = clamp(SP + step, SPmin = 37 Pa, SPmax = 370 Pa); SP0 = 120 Pa (p.46). |
| 5.1.14.3 | All of SP0, SPmin, SPmax, Td, T, I, SPtrim, SPres, SPres-max are parameter AVs (5.1.10). Informative note: I is set to 0 for critical zones/air handlers. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-100 | IN | Requests R (after Importance-Multiplier) | # | 0 |  |
| BV-100 | IN | Device start command (fan/pump) |  | 0 |  |
| BV-101 | IN | Device status (proof) |  | 0 |  |
| AV-101 | PAR | SP0 initial setpoint (Default Value - 120 Pa) | Pa | 120 |  |
| AV-102 | PAR | SPmin (Default Value - 37 Pa) | Pa | 37 |  |
| AV-103 | PAR | SPmax (Default Value - 370 Pa) | Pa | 370 |  |
| AV-104 | PAR | SPtrim (trim amount, signed) (Default Value - -10 Pa) | Pa | -10 |  |
| AV-105 | PAR | SPres (respond amount, opposite sign to SPtrim) (Default Value - 15 Pa) | Pa | 15 |  |
| AV-106 | PAR | SPres-max (max response per step, same sign as SPres) (Default Value - 37 Pa) | Pa | 37 |  |
| AV-107 | PAR | Td delay timer (Default Value - 300 s) | s | 300 |  |
| AV-108 | PAR | T time step (Default Value - 120 s) | s | 120 |  |
| AV-109 | PAR | I number of ignored requests (Default Value - 2 #) | # | 2 |  |
| AV-110 | OUT | T&R setpoint output | Pa |  |  |
| AV-111 | scratch | R - I |  |  |  |
| AV-112 | scratch | max(R-I,0) |  |  |  |
| AV-113 | scratch | (R-I) x SPres |  |  |  |
| AV-114 | scratch | cap high side (SPres>0) |  |  |  |
| AV-115 | scratch | cap low side (SPres<0) |  |  |  |
| AV-116 | scratch | response limited by SPres-max |  |  |  |
| AV-117 | scratch | step = trim if R<=I else response |  |  |  |
| AV-118 | scratch | step x pulse |  |  |  |
| AV-119 | scratch | SP + step (self feedback) |  |  |  |
| AV-120 | scratch | clamp SPmin..SPmax |  |  |  |
| BV-102 | scratch | device proven ON (5.1.6) |  |  |  |
| BV-103 | scratch | Td after start command |  |  |  |
| BV-104 | scratch | T&R active |  |  |  |
| BV-105 | scratch | T&R step pulse (1 scan every T) |  |  |  |
| BV-106 | scratch | timer run gate |  |  |  |
| BV-107 | scratch | R <= I -> trim |  |  |  |
| BV-108 | scratch | SPres >= 0 |  |  |  |
| BV-109 | scratch | initialised (set after first scan) |  |  |  |
| BV-110 | scratch | device ON and initialised |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-200 | 20 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Device start command (fan/pump) | Output → BV-100 | | |
| main | — | Input | Device status (proof) | Output → BV-101 | | |
| main | — | Input | Requests R (after Importance-Multiplier) | Output → AV-100 | | |
| main | — | Input | SP0 initial setpoint (Default Value - 120) | Output → AV-101 | | |
| main | — | Input | SPmin (Default Value - 37) | Output → AV-102 | | |
| main | — | Input | SPmax (Default Value - 370) | Output → AV-103 | | |
| main | — | Input | SPtrim (trim amount, signed) (Default Value - -10) | Output → AV-104 | | |
| main | — | Input | SPres (respond amount, opposite sign to SPtrim) (Default Value - 15) | Output → AV-105 | | |
| main | — | Input | SPres-max (max response per step, same sign as SPres) (Default Value - 37) | Output → AV-106 | | |
| main | — | Input | Td delay timer (Default Value - 300) | Output → AV-107 | | |
| main | — | Input | T time step (Default Value - 120) | Output → AV-108 | | |
| main | — | Input | I number of ignored requests (Default Value - 2) | Output → AV-109 | | |
| main | — | Output | T&R setpoint output | In → AV-110 | | |
| main | 10 | And | device proven ON (5.1.6) | Input 1 → BV-100 |  |  |
|  |  |  |  | Input 2 → BV-101 |  |  |
|  |  |  |  | Output → BV-102 |  |  |
| main | 20 | DOM | Td after start command | Delay (sec) → AV-107 |  |  |
|  |  |  |  | Input → BV-100 |  |  |
|  |  |  |  | Output → BV-103 |  |  |
| main | 30 | And | T&R active | Input 1 → BV-102 |  |  |
|  |  |  |  | Input 2 → BV-103 |  |  |
|  |  |  |  | Output → BV-104 |  |  |
| main | 40 | And | timer run gate | Input 1 → BV-105 | ✓ |  |
|  |  |  |  | Input 2 → BV-104 |  |  |
|  |  |  |  | Output → BV-106 |  |  |
| main | 50 | DOM | T&R step timer -> pulse | Delay (sec) → AV-108 |  |  |
|  |  |  |  | Input → BV-106 |  |  |
|  |  |  |  | Output → BV-105 |  |  |
| main | 60 | Subtraction | R - I | Input 1 → AV-100 |  |  |
|  |  |  |  | Input 2 → AV-109 |  |  |
|  |  |  |  | Output → AV-111 |  |  |
| main | 70 | Within | R <= I -> trim | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-111 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-107 |  |  |
| main | 80 | HLL | max(R-I,0) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-111 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-112 |  |  |
| main | 90 | Multiplication | (R-I) x SPres | Input → AV-112 |  |  |
|  |  |  |  | Multiplier → AV-105 |  |  |
|  |  |  |  | Output → AV-113 |  |  |
| main | 100 | Within | SPres >= 0 | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-105 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → BV-108 |  |  |
| main | 110 | HLL | cap high side (SPres>0) | High Limit → AV-106 |  |  |
|  |  |  |  | Input → AV-113 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-114 |  |  |
| main | 120 | HLL | cap low side (SPres<0) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-113 |  |  |
|  |  |  |  | Low Limit → AV-106 |  |  |
|  |  |  |  | Output → AV-115 |  |  |
| main | 130 | Switch | response limited by SPres-max | Control → BV-108 |  |  |
|  |  |  |  | ON → AV-114 |  |  |
|  |  |  |  | OFF → AV-115 |  |  |
|  |  |  |  | Output → AV-116 |  |  |
| main | 140 | Switch | step = trim if R<=I else response | Control → BV-107 |  |  |
|  |  |  |  | ON → AV-104 |  |  |
|  |  |  |  | OFF → AV-116 |  |  |
|  |  |  |  | Output → AV-117 |  |  |
| main | 150 | Multiplication | step x pulse | Input → AV-117 |  |  |
|  |  |  |  | Multiplier → BV-105 |  |  |
|  |  |  |  | Output → AV-118 |  |  |
| main | 160 | Addition | SP + step (self feedback) | Input 1 → AV-110 |  |  |
|  |  |  |  | Input 2 → AV-118 |  |  |
|  |  |  |  | Output → AV-119 |  |  |
| main | 170 | HLL | clamp SPmin..SPmax | High Limit → AV-103 |  |  |
|  |  |  |  | Input → AV-119 |  |  |
|  |  |  |  | Low Limit → AV-102 |  |  |
|  |  |  |  | Output → AV-120 |  |  |
| main | 180 | And | device ON and initialised | Input 1 → BV-100 |  |  |
|  |  |  |  | Input 2 → BV-109 |  |  |
|  |  |  |  | Output → BV-110 |  |  |
| main | 190 | Switch | SP = reset value if device ON else SP0 | Control → BV-110 |  |  |
|  |  |  |  | ON → AV-120 |  |  |
|  |  |  |  | OFF → AV-101 |  |  |
|  |  |  |  | Output → AV-110 |  |  |
| main | 200 | Latch | init latch (last): SP0 on the first scan after power-up | SET → 1 |  |  |
|  |  |  |  | RESET → 0 |  |  |
|  |  |  |  | Output → BV-109 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | dev_cmd = 0 | sp = 120 (SP0) |
| 2 | dev_cmd = 1, dev_sts = 0 for 10 min | sp stays 120 (not proven ON) |
| 3 | dev_cmd = dev_sts = 1; R = 1, 2, 3, 4, 6, 3, 0 on successive steps | sp = 110, 100, 115, 145, 182, 197, 187 (worked example p.46-47) |
| 4 | R = 2 (equal to I) | trim by -10, not respond |
| 5 | dev_cmd = 0 | sp = 120 at once |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. Ambiguity: 5.1.14.4 says 'if R <= I trim; if more than I requests respond'. The worked example text says the trim component also acts when R > I, but every net result printed in the example (110, 100, 115, 145, 182, 197, 187) equals trim-OR-respond. The most literal reading (either/or) is implemented and reproduces all printed numbers.
- 2. Td and T are given in minutes in Informative Table 5.1.14.4; stored here in seconds (DOM takes seconds).
- 3. Step period = T + one PT cycle (about 0.2 s on the Proton, 0.17 % of 120 s).
- 4. Within block inclusive bounds are documented in the plugin block library but not field verified.
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
