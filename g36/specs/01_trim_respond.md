# G36 generic Trim and Respond  (`g36_trim_respond`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Trim & Respond setpoint reset logic (generic building block; reused by the static-pressure, SAT and plant resets)  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_trim_respond.zip` (+ `.spec.json`, `.points.json`)

Template program for any T&R reset. The same block pattern is emitted by trim_respond() in tools/programs.py for g36_ahu_static_reset, g36_ahu_sat_reset and the CHW/HW plant resets, so this spec is the reference for all of them.

## 0. Requirements implemented

1. Device off (fan/pump not proven): output SP = SP0.
2. Device proven for Td seconds: T&R becomes active.
3. While active, every T seconds: if R <= I (I = requests ignored) then SP += SPtrim, else SP += Dir x min((R - I) x SPres, SPres-max). Dir = +1 when responding raises SP, -1 when it lowers SP.
4. SP is clamped to [SPmin, SPmax] after every step.
5. R is the already-summed request count (see g36_ahu_request_sum).

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-100 | IN | Requests R (sum) | # | 0 |  |
| BV-100 | IN | Device proven on (fan/pump) |  | 0 |  |
| AV-101 | PAR | SP0 initial setpoint (Default Value - 100) |  | 100 |  |
| AV-102 | PAR | SPmin (Default Value - 0) |  | 0 |  |
| AV-103 | PAR | SPmax (Default Value - 1000) |  | 1000 |  |
| AV-104 | PAR | SPtrim (signed, per step with R<=I) (Default Value - -10) |  | -10 |  |
| AV-105 | PAR | SPres (magnitude per excess request) (Default Value - 15) |  | 15 |  |
| AV-106 | PAR | SPres-max (magnitude cap per step) (Default Value - 30) |  | 30 |  |
| AV-107 | PAR | Dir (+1 respond raises SP, -1 lowers) (Default Value - 1) |  | 1 |  |
| AV-108 | PAR | Td initial hold after fan on (Default Value - 600 s) | s | 600 |  |
| AV-109 | PAR | T time step (Default Value - 120 s) | s | 120 |  |
| AV-110 | PAR | I requests ignored (Default Value - 2) |  | 2 |  |
| AV-111 | OUT | T&R setpoint output |  |  |  |
| AV-112 | scratch | R - I |  |  |  |
| AV-113 | scratch | (R-I) x SPres |  |  |  |
| AV-114 | scratch | cap at SPres-max, floor 0 |  |  |  |
| AV-115 | scratch | signed respond amount |  |  |  |
| AV-116 | scratch | step = respond if R>I else trim |  |  |  |
| AV-117 | scratch | step x pulse |  |  |  |
| AV-118 | scratch | SP + step (self feedback) |  |  |  |
| AV-119 | scratch | clamp SPmin..SPmax |  |  |  |
| BV-101 | scratch | T&R active (fan on > Td) |  |  |  |
| BV-102 | scratch | T&R step pulse (1 scan every T) |  |  |  |
| BV-103 | scratch | timer run gate |  |  |  |
| BV-104 | scratch | R > I (requests exceed ignore) |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-130 | 13 |

## 3. Logic, step by step

1. DOM(Td, fan_on) -> `active`.
2. Pulse generator: And(NOT pulse, active) -> DOM(T) whose output is `pulse` itself. The DOM output reads its own previous-scan value through the negated And input, so pulse is high for exactly one scan every T seconds + 1 scan (self-feedback, relies on the documented one-scan lag; the validator warns about it by design).
3. Rnet = R - I. Comparator(Plus = Rnet, Minus = 0.5) = `R > I` (requests are integers so 0.5 avoids the equal-input hold state).
4. respond = HLL(High = SPres-max, Input = Rnet x SPres, Low = 0) x Dir.
5. step = Switch(R > I, respond, SPtrim); step x pulse (BV feeds Multiplication) so SP only moves on the pulse.
6. Addition(SP_out, step) reads SP_out BEFORE it is rewritten later in the same scan (accumulator pattern, same as the zzd_energy kWh counters).
7. HLL(SPmax, sum, SPmin) -> Switch(active, limited, SP0) -> SP_out. When inactive the output is forced to SP0 every scan.

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Device proven on (fan/pump) | Output → BV-100 | | |
| main | — | Input | Requests R (sum) | Output → AV-100 | | |
| main | — | Input | SP0 initial setpoint (Default Value - 100) | Output → AV-101 | | |
| main | — | Input | SPmin (Default Value - 0) | Output → AV-102 | | |
| main | — | Input | SPmax (Default Value - 1000) | Output → AV-103 | | |
| main | — | Input | SPtrim (signed, per step with R<=I) (Default Value - -10) | Output → AV-104 | | |
| main | — | Input | SPres (magnitude per excess request) (Default Value - 15) | Output → AV-105 | | |
| main | — | Input | SPres-max (magnitude cap per step) (Default Value - 30) | Output → AV-106 | | |
| main | — | Input | Dir (+1 respond raises SP, -1 lowers) (Default Value - 1) | Output → AV-107 | | |
| main | — | Input | Td initial hold after fan on (Default Value - 600) | Output → AV-108 | | |
| main | — | Input | T time step (Default Value - 120) | Output → AV-109 | | |
| main | — | Input | I requests ignored (Default Value - 2) | Output → AV-110 | | |
| main | — | Output | T&R setpoint output | In → AV-111 | | |
| main | 10 | DOM | T&R active (fan on > Td) | Delay (sec) → AV-108 |  |  |
|  |  |  |  | Input → BV-100 |  |  |
|  |  |  |  | Output → BV-101 |  |  |
| main | 20 | And | timer run gate | Input 1 → BV-102 | ✓ |  |
|  |  |  |  | Input 2 → BV-101 |  |  |
|  |  |  |  | Output → BV-103 |  |  |
| main | 30 | DOM | T&R step timer -> pulse | Delay (sec) → AV-109 |  |  |
|  |  |  |  | Input → BV-103 |  |  |
|  |  |  |  | Output → BV-102 |  |  |
| main | 40 | Subtraction | R - I | Input 1 → AV-100 |  |  |
|  |  |  |  | Input 2 → AV-110 |  |  |
|  |  |  |  | Output → AV-112 |  |  |
| main | 50 | Comparator | R > I (requests exceed ignore) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-112 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-104 |  |  |
| main | 60 | Multiplication | (R-I) x SPres | Input → AV-112 |  |  |
|  |  |  |  | Multiplier → AV-105 |  |  |
|  |  |  |  | Output → AV-113 |  |  |
| main | 70 | HLL | cap at SPres-max, floor 0 | High Limit → AV-106 |  |  |
|  |  |  |  | Input → AV-113 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-114 |  |  |
| main | 80 | Multiplication | signed respond amount | Input → AV-114 |  |  |
|  |  |  |  | Multiplier → AV-107 |  |  |
|  |  |  |  | Output → AV-115 |  |  |
| main | 90 | Switch | step = respond if R>I else trim | Control → BV-104 |  |  |
|  |  |  |  | ON → AV-115 |  |  |
|  |  |  |  | OFF → AV-104 |  |  |
|  |  |  |  | Output → AV-116 |  |  |
| main | 100 | Multiplication | step x pulse | Input → AV-116 |  |  |
|  |  |  |  | Multiplier → BV-102 |  |  |
|  |  |  |  | Output → AV-117 |  |  |
| main | 110 | Addition | SP + step (self feedback) | Input 1 → AV-111 |  |  |
|  |  |  |  | Input 2 → AV-117 |  |  |
|  |  |  |  | Output → AV-118 |  |  |
| main | 120 | HLL | clamp SPmin..SPmax | High Limit → AV-103 |  |  |
|  |  |  |  | Input → AV-118 |  |  |
|  |  |  |  | Low Limit → AV-102 |  |  |
|  |  |  |  | Output → AV-119 |  |  |
| main | 130 | Switch | SP = limited if active else SP0 | Control → BV-101 |  |  |
|  |  |  |  | ON → AV-119 |  |  |
|  |  |  |  | OFF → AV-101 |  |  |
|  |  |  |  | Output → AV-111 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | fan_on = 1, R = 5 (defaults) | SP stays 100 until about Td + T = 720 s, then +30 (= min((5-2)x15, 30)) about every 121 s |
| 2 | R = 0 | SP -10 per step |
| 3 | R = 2 | R is not > I: trim, not respond |
| 4 | fan_on = 0 | SP = SP0 on the next scan |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- DOM behaviour with the exact timer reset on a falling input and the 'count' pin are UNCONFIRMED in the plugin (gaps.md item 1). The pulse period is T + one scan; at the measured ~200 ms Proton cycle that is negligible.
- If the program cycle is stretched (offline remote device), the pulse is still one scan but timing stretches with the real clock only if the DOM uses wall time; the plugin does not state whether DOM counts wall time or scans (field-verify on a bench).
- Parameters are placeholders (SP0 100, trim -10, respond 15, cap 30) for a generic template.
- Validator: 13 logic blocks, 0 errors, 2 warnings (2 are the intended one-scan-lag self-feedback reads).
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
