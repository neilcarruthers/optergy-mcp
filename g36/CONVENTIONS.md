# Conventions - G36 library for the Optergy Proton

Applies to every program in `importable/` and every spec in `specs/`. Sources: the `optergy-ddc-programming` plugin references (block-library.md,
points-and-addressing.md, program-spec-template.md, ddc-file-formats.md). Items the plugin marks UNCONFIRMED stay UNCONFIRMED here.

## 1. Target and tool
- Legacy web Programming Tool (PT) on Enterprise/Proton (and the P864 PT format). Program names are lower case with underscores, prefix `g36_`
  (PT derives the file name that way; never a plain number). Optergy's `Template-` prefix is for programs sent to many units: the zone/VAV programs are
  templates - give each zone its own point base (`programs.build_all(av_base, bv_base)`) or copy/Repeat in PT.
- Demo context (zzd_energy): PT program on **Local Device**; **AV instance max 1999** in the Add dialog; **AV/BV objects must be created explicitly** before
  Publish (Publish does not create them). Library bands start at AV/BV 100 and stop below 1000, so they do not collide with the demo's AV 1000-1046 and 1501-1543.
- Execution: ascending sequence number; PT cycle measured ~200 ms on the Proton (one measurement, UI-settable, slows if a referenced remote device is offline).

## 2. Units (SI)
| Quantity | Unit | G36 (IP) equivalent |
|---|---|---|
| Temperature | degC | 1 F = 0.5556 K difference; 75 F = 23.9 C |
| Temperature difference / trim amounts | K | |
| Static pressure | Pa (duct/building), kPa (plant DP) | 1 inWC = 249 Pa; 1 psi = 6.895 kPa |
| Airflow | L/s | 1 cfm = 0.4719 L/s |
| Loops, dampers, valves, speeds | % (0-100) | |
| Time | s for delays/timers, min for lead times and "minutes to occupancy" | |
| Enthalpy | kJ/kg (enthalpy block units/selection UNCONFIRMED) | |
Every parameter carries its unit in the point Name and in the spec. Defaults are PLACEHOLDERS typical of published G36 values converted to SI; they are
not verified against the standard and are not project design values.

## 3. Point naming and addressing
- Program-local KEY (snake_case, used in code/tests): `tz`, `tclg`, `sf_run`, `loop_c`. Object Name (what the headend sees; becomes the BACnet Description when
  published "with Point Description"): plain English, e.g. `Zone cooling setpoint`.
- Operator-adjustable parameters: AV named `<Description> (Default Value - <x> <unit>)` (Optergy training convention). Set the AV's initial value to that default.
- Binary flags are BV; counts, enums and analogs are AV. Enum encodings are listed in the point name (e.g. `Zone mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc)`).
- ALL program I/O is virtual (AV/BV). To use physical I/O re-point the Input/Output tag to AI/BI/AO/BO or add a Transfer Data to the physical output.
  Inputs are never written by a block (validator: no AI/BI writes).
- Every block output is bound to a scratch AV/BV (the 3.1.0 sample-project pattern; BR points are invisible in PT Live Mode). Scratch points are listed in each
  point schedule as `scratch` and can be trended while commissioning.
- Shared points carry the same instance number in every program that uses them (`IN (shared)` / `OUT (shared)`). Key namespaces: `zone.*` (zone), `vc.*` / `vr.*`
  (cooling-only / reheat box), `ahu.*`, `site.*`, `chw.*` / `hw.*`, `alarm.*`.
- Reserved ranges (plugin points-and-addressing.md): AV 1-5000 are DDC-use on P864 v7; P864 v6.3.x Air Touch AVs at AV-101...709; 20xxx diagnostics; 26xxx/27xxx wireless;
  AV/BV 5000-5087 VAV app. Check firmware before keeping the 100-band on a P864.
- Multi-zone aggregation reads other controllers with `<dev>:AV-n` - the generator has no verified encoding for that, so those pins are local mirrors you re-point in PT.

## 4. Write priority levels
| Priority | Used by | Notes |
|---|---|---|
| 1 / 2 | BACnet manual / automatic life safety | not used; keep life-safety hardwired |
| 5 | critical equipment control | not used |
| 8 | operator: graphics and Live-Mode writes (Optergy) | beats the DDC |
| **9** | **DDC program writes (Proton PT default)** | all library outputs write at default (P9); no `-N` suffix is used anywhere (encoding unobserved) |
| 16 | relinquish default | |
Consequences: an operator P8 override from a graphic beats these programs until relinquished. Safety trips are LATCHED BVs that sit last in the output chain; they are
not a substitute for hardwired freezestat / high-static / smoke interlocks. Whether DDC writes use P9 on a P864 target is UNCONFIRMED (plugin gaps.md item 15).

## 5. Sequence numbers and scan order
- Increments of 10, unique across the project, ordered producer-before-consumer. Pages group sections of one program; the numbers run on across pages.
- Intentional one-scan-lag reads (validator warnings): T&R pulse DOM reading its own output, T&R `SP + step` accumulator reading its own output, alarm
  previous-value transfers placed LAST. Any other lag warning is a bug.
- Output tags carry no sequence number; the last block that writes an output is the arbiter (safety close is always last).

## 6. Idioms used (all from the plugin block library)
- **PID**: Optergy PID is `E = FB - SP`, `Out = 50 + Kp*E + I`, 0-100. For "positive error = act more" loops the pins are swapped (`SP` <- measured, `FB` <- required)
  so all gains are positive; Out 50..100 -> Two-Point LC (50->0, 100->100) -> HLL 0..100. Kd = 0. Ki is per minute and is Switched to 0 when the loop is disabled
  (which also parks the integral at STUP = 0). I max = I lim = 50.
- **max / min**: `max(x, f) = HLL(High 9999, x, Low f)`, `min(x, c) = HLL(High c, x, Low -9999)` (HLL with High < Low returns High).
- **Division** is always guarded by `max(divisor, floor)` (divide-by-zero result is undocumented).
- **Binary x number**: BVs feed Multiplication directly (true = 1). **Negate** is used only on binary pins.
- **Hysteresis** with the Comparator: on when `Plus > Minus + TDB`, off when `Plus < Minus - RDB`; boundary behaviour UNCONFIRMED so thresholds are chosen so
  ties do not matter. 95 %-on / 85 %-off is `Minus = 90, TDB = RDB = 5`.
- **Delays** use Delay on Make / Break in seconds.
- **Latches** use the Latch Gate (Reset wins); retention through power cycle UNCONFIRMED.

## 7. Deployment checklist (nothing here has been done)
1. Create the AV/BV objects from `POINTS.csv` (or the per-program `.points.json`) and set parameter defaults.
2. PT > Import the zip, open each page, Validate. Confirm the IO config was not changed (the zips carry a default one: rebuild with `--project-template`
   exported from the target if in doubt).
3. Re-point Input tags to the real AI/BI (or to the sibling programs' outputs), re-point outputs to AO/BO if needed.
4. Bench-test in Live Mode with forced values (P8), release them afterwards. Only then Publish, with explicit approval naming the device.

## 8. System assembly (v2, added by the integration step)
- The per-area instance numbers in `interfaces/*.md` and `specs/` are area-local placeholders. The numbers that count are those of the **system build**
  (`tools/build_system.py`; `POINTS_MAP.md`, `POINTS.csv`, `importable/system/`): logical devices, AV/BV 1-1999 per device, an interface bank (one number per key
  system-wide) from 100 and a local bank above it. Rule 3 above ("shared points carry the same instance number in every program") holds across devices through that bank.
- Zone programs are per-zone templates stamped by the assembly (`g36_zKK_*`, keys `zKK.*`); the integration decisions (single source for loops, request suppression,
  Importance-Multiplier / Request-Hours, Trim & Respond, SystemOK) are in `INTEGRATION.md`; `tools/check_interfaces.py` enforces the interface contract.
