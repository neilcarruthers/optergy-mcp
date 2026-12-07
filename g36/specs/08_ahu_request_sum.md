# G36 AHU request summation (8 zone slots)  (`g36_ahu_request_sum`)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance: Local Device (demo) or any P864/Proton
Source SOO: ASHRAE Guideline 36-2021 - topic: Request counting: summation of zone requests at the AHU  (clause number not asserted)
Prepared: 2026-10-25   Status: DRAFT - not published, not imported. File: `importable/g36_ahu_request_sum.zip` (+ `.spec.json`, `.points.json`)

Adds up to 8 zone request AVs per request type into AHU totals R used by the T&R resets. Slots read 0 when unused.

## 0. Requirements implemented

1. R = sum of all zone requests of the type (cooling SAT, static pressure, hot water).
2. Unused slots read 0.

## 1. Point schedule

AV/BV instances are the library default band (see ../README.md); every AV/BV must be created before Publish (Analog Values > Add; start instance <= 1999 on the Proton dialog). Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI (re-point the Input tag) or to another program's output. `(shared)` points are produced/consumed by sibling programs - same instance number in both.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-311 | IN | Zone 1 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-312 | IN | Zone 2 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-313 | IN | Zone 3 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-314 | IN | Zone 4 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-315 | IN | Zone 5 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-316 | IN | Zone 6 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-317 | IN | Zone 7 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-318 | IN | Zone 8 SAT requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-320 | IN | Zone 1 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-321 | IN | Zone 2 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-322 | IN | Zone 3 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-323 | IN | Zone 4 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-324 | IN | Zone 5 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-325 | IN | Zone 6 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-326 | IN | Zone 7 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-327 | IN | Zone 8 Static pressure requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-329 | IN | Zone 1 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-330 | IN | Zone 2 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-331 | IN | Zone 3 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-332 | IN | Zone 4 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-333 | IN | Zone 5 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-334 | IN | Zone 6 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-335 | IN | Zone 7 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-336 | IN | Zone 8 Hot water requests | # | 0 | local mirror AV; in PT re-point to remote '<dev>:AV-n' of each zone VAV |
| AV-319 | OUT | AHU total SAT requests | # |  |  |
| AV-328 | OUT | AHU total Static pressure requests | # |  |  |
| AV-337 | OUT | AHU total Hot water requests | # |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-30 | 3 |

## 3. Logic, step by step

1. One Addition block per request type (Addition takes 2-16 inputs). For > 16 zones sum in two stages (Addition of Additions).

## 4. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. `Seq` is unique across the project. Tags have no sequence number.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone 1 SAT requests | Output → AV-311 | | |
| main | — | Input | Zone 2 SAT requests | Output → AV-312 | | |
| main | — | Input | Zone 3 SAT requests | Output → AV-313 | | |
| main | — | Input | Zone 4 SAT requests | Output → AV-314 | | |
| main | — | Input | Zone 5 SAT requests | Output → AV-315 | | |
| main | — | Input | Zone 6 SAT requests | Output → AV-316 | | |
| main | — | Input | Zone 7 SAT requests | Output → AV-317 | | |
| main | — | Input | Zone 8 SAT requests | Output → AV-318 | | |
| main | — | Output | AHU total SAT requests | In → AV-319 | | |
| main | 10 | Addition | sum SAT requests | Input 1 → AV-311 |  |  |
|  |  |  |  | Input 2 → AV-312 |  |  |
|  |  |  |  | Input 3 → AV-313 |  |  |
|  |  |  |  | Input 4 → AV-314 |  |  |
|  |  |  |  | Input 5 → AV-315 |  |  |
|  |  |  |  | Input 6 → AV-316 |  |  |
|  |  |  |  | Input 7 → AV-317 |  |  |
|  |  |  |  | Input 8 → AV-318 |  |  |
|  |  |  |  | Output → AV-319 |  |  |
| main | — | Input | Zone 1 Static pressure requests | Output → AV-320 | | |
| main | — | Input | Zone 2 Static pressure requests | Output → AV-321 | | |
| main | — | Input | Zone 3 Static pressure requests | Output → AV-322 | | |
| main | — | Input | Zone 4 Static pressure requests | Output → AV-323 | | |
| main | — | Input | Zone 5 Static pressure requests | Output → AV-324 | | |
| main | — | Input | Zone 6 Static pressure requests | Output → AV-325 | | |
| main | — | Input | Zone 7 Static pressure requests | Output → AV-326 | | |
| main | — | Input | Zone 8 Static pressure requests | Output → AV-327 | | |
| main | — | Output | AHU total Static pressure requests | In → AV-328 | | |
| main | 20 | Addition | sum Static pressure requests | Input 1 → AV-320 |  |  |
|  |  |  |  | Input 2 → AV-321 |  |  |
|  |  |  |  | Input 3 → AV-322 |  |  |
|  |  |  |  | Input 4 → AV-323 |  |  |
|  |  |  |  | Input 5 → AV-324 |  |  |
|  |  |  |  | Input 6 → AV-325 |  |  |
|  |  |  |  | Input 7 → AV-326 |  |  |
|  |  |  |  | Input 8 → AV-327 |  |  |
|  |  |  |  | Output → AV-328 |  |  |
| main | — | Input | Zone 1 Hot water requests | Output → AV-329 | | |
| main | — | Input | Zone 2 Hot water requests | Output → AV-330 | | |
| main | — | Input | Zone 3 Hot water requests | Output → AV-331 | | |
| main | — | Input | Zone 4 Hot water requests | Output → AV-332 | | |
| main | — | Input | Zone 5 Hot water requests | Output → AV-333 | | |
| main | — | Input | Zone 6 Hot water requests | Output → AV-334 | | |
| main | — | Input | Zone 7 Hot water requests | Output → AV-335 | | |
| main | — | Input | Zone 8 Hot water requests | Output → AV-336 | | |
| main | — | Output | AHU total Hot water requests | In → AV-337 | | |
| main | 30 | Addition | sum Hot water requests | Input 1 → AV-329 |  |  |
|  |  |  |  | Input 2 → AV-330 |  |  |
|  |  |  |  | Input 3 → AV-331 |  |  |
|  |  |  |  | Input 4 → AV-332 |  |  |
|  |  |  |  | Input 5 → AV-333 |  |  |
|  |  |  |  | Input 6 → AV-334 |  |  |
|  |  |  |  | Input 7 → AV-335 |  |  |
|  |  |  |  | Input 8 → AV-336 |  |  |
|  |  |  |  | Output → AV-337 |  |  |

## 5. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | zone1 3, zone2 2, zone3 1 pressure requests | AHU R_p = 6 |

Offline check: `python3 tests/test_g36.py` runs this program through `tools/ddcsim.py` and compares with `tests/g36_ref.py`.

## 6. GAPS / UNCONFIRMED / deviations from G36

- The generator has NO verified encoding for remote (cross-device) references, so the inputs are local AV mirrors. In the Programming Tool, edit each pin to `<zone controller instance>:AV-n` (syntax from the Help Guide, e.g. 3001001:AI-10), or have each zone push its requests with a Transfer Data block to a remote AV. Offline zones slow the DDC cycle (plugin points-and-addressing.md).
- P442 allows only 5 remote points - run the summation on a P864/Proton, or use a different aggregation path for > 5 zones.
- G36 'ignore offline zones' handling is not implemented (a dead zone's AV holds the Programming Tool point-timeout value: Zero or Last Known Value).
- Validator: 3 logic blocks, 0 errors, 0 warnings.
- Build status: generated by the plugin generator logic (vendored); the generator is field-verified only on Proton 3.0.4 for another program and untested on a P864. No default IO config template used: pass `--project-template` from the target when rebuilding.
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
