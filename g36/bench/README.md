# bench/ - offline pre-work for the live test of the Guideline 36 library on the Optergy Proton

> **Read `LIVE_TEST_RESULTS.md` and RUNBOOK section 0b first.** A first live run (2026-10-25/26) stopped the Proton's programming engine; a backup
> restore fixed it. Retest one program at a time, with Programming Tool > Import Project only, checking the Programming Tool log after each publish.

**Everything here was produced and verified offline.** No file in this folder has been sent to, imported into or run on any controller; nothing here
connected to a controller or a browser. The programs are small probes (`g36t_<probe>`) that each isolate ONE behaviour the G36 programs depend on and that
the plugin (`gaps.md`, `block-library.md`) or `CONVENTIONS.md` marks UNCONFIRMED, plus a second tier (`system_smoke/`) of three real library programs.

## Files

| File | What |
|---|---|
| `probes.json` | machine-readable manifest: points, ordered stimulus steps, model readings, tolerances, `unconfirmed` flags, pass rules, timing |
| `points.csv` | every AV/BV to create for the probes (AV/BV 1800-1899, Local Device) with initial values |
| `zips/g36t_*.zip` | PT import zips (+ `.spec.json` generator input, `.points.json` sidecar); built with tools/g36lib + the plugin generator |
| `RUNBOOK.md` | operator runbook (pre-flight, safety, order, reading results, rollback, cleanup list) |
| `RESULTS_TEMPLATE.md` | results sheet: one row per probe step |
| `system_smoke.md`, `system_smoke/` | tier 2: smoke test of 3 real library programs in AV/BV 1600-1799 (zips, manifest, points) |
| `build_bench.py`, `build_smoke.py`, `probes_def.py`, `runner.py`, `benchsim.py` | generators / model (ddcsim + Restrictor) |
| `verify_bench.py` | offline verification (validator, ddcsim vs expected tables incl. timing jitter, instance-range checks) |

## Bands (nothing else is touched)

* Probes: **AV 1800-1899 and BV 1800-1899** (Local Device only), one distinct sub-range per probe (table below). The demo uses AV 1000-1046 and 1501-1543.
* Smoke tier: **AV/BV 1600-1799** (see `system_smoke.md`).
* Every probe reads only its own tester-written input points and writes only its own output/scratch points. No probe references AI/AO/BI/BO, a remote device, or any point outside its band (checked programmatically by `verify_bench.py`).

## Probes

| # | Probe (program) | AV range | BV range | Measures (UNCONFIRMED items) | Steps | Est. s |
|---|---|---|---|---|---|---|
| 1 | **cmp** (g36t_cmp) | 1800-1803 | 1800-1800 | Comparator at exact equality and at the TDB / RDB edges (U01) | 10 | 110 |
| 2 | **within** (g36t_within) | 1804-1806 | 1801-1804 | Within inclusivity, Low > High and the library's > / == idioms (U02) | 9 | 97 |
| 3 | **delay** (g36t_delay) | 1807-1807 | 1805-1807 | Delay on Make / Break units, restart/retrigger and zero delay (U03) | 16 | 172 |
| 4 | **dlong** (g36t_dlong) | 1808-1817 | 1808-1822 | Delay blocks with 16-bit/32-bit wrap values, 24 h and 7 d (plus optional soak) (U04) | 5 | 67 |
| 5 | **restr** (g36t_restr) | 1818-1821 | 1823-1823 | Restrictor: units (per second vs per cycle), reset behaviour, start value (U05) | 10 | 129 |
| 6 | **pid** (g36t_pid) | 1822-1831 | 1824-1824 | PID: Ki = 0 parks the integral at STUP, swapped-pin idiom, Ki/min, I max, clamping (U06) | 10 | 143 |
| 7 | **pidloop** (g36t_pidloop) | 1832-1845 | 1825-1825 | Library loop_pi: disabled output 0, neutral integral on re-enable, forward and reverse (U07) | 9 | 110 |
| 8 | **lc2** (g36t_lc2) | 1846-1849 | - | Two-Point Linear Converter and Linear Converter beyond their defined range (U08) | 8 | 64 |
| 9 | **latch** (g36t_latch) | - | 1826-1829 | Latch Gate truth table (Reset wins) and the constant init latch (U09) | 10 | 89 |
| 10 | **runtime** (g36t_runtime) | 1850-1853 | 1830-1830 | Runtime: rate vs wall clock, hold, reset attempt (U10) | 7 | 122 |
| 11 | **asc** (g36t_asc) | 1854-1855 | 1831-1832 | Anti-Short-Cycle pin meaning and units (On=20 s, Off=25 s) (U11) | 9 | 150 |
| 12 | **scan** (g36t_scan) | 1856-1860 | 1833-1834 | PT scan (cycle) time: counter increments per second (U12) | 5 | 97 |
| 13 | **order** (g36t_ord_a, g36t_ord_b, g36t_ord_c) | - | 1835-1853 | Cross-program execution order: same-scan or next-scan, program order or sequence number (U13) | 4 | 29 |
| 14 | **repub** (g36t_repub) | 1861-1867 | 1854-1858 | Values kept when the program is republished (output, counter, Runtime, latch, tester value) (U14) | 12 | 113 |
| 15 | **arith** (g36t_arith) | 1868-1883 | 1859-1866 | Switch, min/max (HLL), HLL with High < Low, arithmetic, BV as 0/1, Single Shot count (U15) | 11 | 149 |
| 16 | **pulse** (g36t_pulse) | 1884-1887 | 1867-1870 | T&R timer pattern: DOM(T, NOT pulse AND active) -> one-scan pulse every T (U16) | 7 | 146 |

16 probes, 18 programs. Each probe's live part is planned to finish in under 3 minutes (est. = waits + 4 s per write + 2 s per read step); `dlong` has an OPTIONAL deferred soak (24 h / 7 d) that is not part of the budget.

## What each probe measures

### cmp - Comparator at exact equality and at the TDB / RDB edges

Unconfirmed items: **U01** Comparator exact boundary: Plus == Minus + TDB (turn on) and Plus == Minus - RDB (turn off); model: strict, so hold at equality.

* Steps without an `unc` flag must match the model exactly; if one does not, STOP and report (operator error or a different problem).
* U01 readings: observed == model => strict inequalities confirmed. Observed != model => record which equality case flipped (>= or <=).
* Note: Float equality of 10 and 11 is exact, so the equality cases are reliable.

### within - Within inclusivity, Low > High and the library's > / == idioms

Unconfirmed items: **U02** Within: inclusive at Low and High; behaviour when Low > High; High = Low (equality idiom).

* Unflagged readings must match; U02 readings: record observed vs model.

### delay - Delay on Make / Break units, restart/retrigger and zero delay

Unconfirmed items: **U03** Delay on Make / Break: delay unit is seconds; DOB rises immediately; timers restart/retrigger; delay 0 passes at once.

* If the first U03 DOM reading is TRUE at 4 s the unit is not seconds (record the time it rose) and the rest of the probe is meaningless: record, stop this probe, continue with the next.
* If DOM is still FALSE at 15 s, record the rising time (stopwatch) to identify the unit (e.g. minutes).
* Note: dly = 10 s. All time checks have >= 3 s margin; hold the waits within +-2 s.

### dlong - Delay blocks with 16-bit/32-bit wrap values, 24 h and 7 d (plus optional soak)

Unconfirmed items: **U04** Long delays: values above 16-bit / 32-bit-ms limits do not wrap (32778, 65546, 86400 = 24 h, 604800 = 7 d, 4294977); lowering the delay while timing cuts the timer short; (optional soak) 24 h and 7 d actually expire.

* Readings flagged U04 must equal the model (no early fire / no early drop). Any early fire => that delay value is NOT usable; record the value.
* Lowering the delay mid-timer: record observed; the library never lowers a running delay but the T&R / alarm delays are AV parameters an operator can edit.
* Soak steps are OPTIONAL and deferred (not part of the 3 minute run): start the soak at the end of the session, leave g36t_dlong running and read soak24 after 24 h 5 min and soak7 after 7 d 5 min.
* Note: All five long values run in parallel on one input. A full 24 h / 7 d expiry cannot be shown inside the probe; only the optional soak shows it.

### restr - Restrictor: units (per second vs per cycle), reset behaviour, start value

Unconfirmed items: **U05** Restrictor: Max Up / Max Down are per SECOND (not per cycle); output is 0 while Reset is FALSE and ramps from 0 when Reset goes TRUE; floors at the input.

* Compute the slope from two readings and the wall-clock time between them (results sheet has a time column): model slope = Max Up (2) per second.
* U05 pass = observed within tolerance of the model. If the output jumps to the input at once, Max Up/Down are per CYCLE (about 5 cycles per second): record the slope (value change per second divided by 2).
* Note: Note which unit: the VAV loops (rate limit 25 %/min = 0.4167/s) rely on per-second counts.

### pid - PID: Ki = 0 parks the integral at STUP, swapped-pin idiom, Ki/min, I max, clamping

Unconfirmed items: **U06** PID: Ki = 0 parks the integral at STUP; swapped-pin idiom (SP <- measured, FB <- required) gives Out = 50 + Kp*(req - meas); Ki is per minute; I max rate limit; Out clamped 0..100.

* U06 readings are compared with the model within the printed tolerance (tolerance covers +-2 s of operator timing for the integral steps).
* If STUP parking or the swap sign differs, record all four values of the first two steps; the whole library's loop idiom depends on them.
* Note: Imax and Ilim are constants 50 and 50 inside the block, as in the library.

### pidloop - Library loop_pi: disabled output 0, neutral integral on re-enable, forward and reverse

Unconfirmed items: **U07** PID neutral restart used by every library loop: Ki switched to 0 and Reset = NOT enable, then re-enable starts from the neutral integral.

* Pass: U07 readings within tolerance of the model. The key discriminator is the 'neutral restart' step: ~55 % (model) vs ~88 % (integral retained).
* Note: This probe uses tools/prog_general.loop_pi() unchanged, i.e. exactly the loop structure the zones, VAV and AHU programs use.

### lc2 - Two-Point Linear Converter and Linear Converter beyond their defined range

Unconfirmed items: **U08** Two-Point Linear Converter and Linear Converter beyond the defined range: extrapolate (model) or clamp.

* Within-range readings must match; U08 readings: record whether the block extrapolates (model) or clamps. The library follows every 2P-LC with a HLL, so either answer is safe; the record decides whether the HLL is redundant.

### latch - Latch Gate truth table (Reset wins) and the constant init latch

Unconfirmed items: **U09** Latch Gate truth table (Reset wins), and the constant-input init latch used by T&R (SET=1, RESET=0).

* Pass: U09 readings equal the model. Retention through power loss is NOT TESTED.

### runtime - Runtime: rate vs wall clock, hold, reset attempt

Unconfirmed items: **U10** Runtime: counts real-time hours (compare with wall clock), holds when input is FALSE, and whether writing the output resets it.

* Rate rule: |delta(rt_s) - wall seconds between readings| <= 3 s + 2 % (clock: same). Record both timestamps for each reading.
* Reset rule: record only. The expectation of the model is 'writing the output does NOT reset the accumulator' (state is internal).
* Retention over power loss: NOT TESTED (cannot be done live).
* Note: Runtime values persist and can never be reset by this probe; that is why every pass rule uses deltas. Rerunning the probe is safe.

### asc - Anti-Short-Cycle pin meaning and units (On=20 s, Off=25 s)

Unconfirmed items: **U11** Anti-Short-Cycle: pin meaning (On = minimum ON, Off = minimum OFF) and units (seconds).

* If the output never changes within the windows the unit is not seconds (record when it does change). If the first start is delayed ~25 s the block locks out from power-up/publish: record.

### scan - PT scan (cycle) time: counter increments per second

Unconfirmed items: **U12** PT scan (cycle) time: scans per second of a counter incremented once per scan; model 0.2 s.

* cycle time = (rt_s final - rt_s at 'base') / (cnt final). Record. Model 0.2 s. Pass = between 0.05 and 1.0 s (anything else: STOP, report - timing assumptions in the library (T&R, delays) scale with it).
* The count freezes when run goes FALSE, so reading latency does not matter; rt_s and cnt are taken after stopping.
* Note: Both counters stop at the same time (run FALSE); the interval is therefore exact.

### order - Cross-program execution order: same-scan or next-scan, program order or sequence number

Unconfirmed items: **U13** Execution order between programs sharing a point: does a consumer see the producer's value the same scan or the next, and is the order set by program order or by sequence number.

* Decode the six flags f_a1 f_a2 f_b1 f_b2 f_c1 f_c2 (1/0) with `decode` in this probe. The flags identify the CYCLIC execution order (where a scan starts is unobservable). Model (ddcsim runs programs in the given order a, b, c): cyclic A->B->C.
* Programs MUST be imported/published in the order a, b, c. Cyclic A->B->C = order follows program order (import order / name); cyclic A->C->B (execution C,B,A) = order follows sequence numbers (a uses 3000+, b 2000+, c 1000+). Any other result: record the raw flags.
* A consumer sees the producer's value in the SAME pass on the 'fast' edges of the decoded cyclic order and a value one pass (one cycle, ~0.2 s) old on the reverse edges.
* Note: The three programs share points with the same instance numbers (shared keys). Ties to the one-scan-lag warnings the library accepts.

### repub - Values kept when the program is republished (output, counter, Runtime, latch, tester value)

Unconfirmed items: **U14** Values written to an AV by a program (and Runtime / Latch / tester parameters) are preserved when the program is republished.

* Pass: every U14 'same_as' reading equals the BEFORE reading. If a value reverted to its initial value record which; that changes how the library's counters/latches must be handled on republish.
* The operator step 'republish' is not simulated; the model expectation is no change.
* Note: Republishing does not edit the program: it only reloads it.

### arith - Switch, min/max (HLL), HLL with High < Low, arithmetic, BV as 0/1, Single Shot count

Unconfirmed items: **U15** Switch / High-Low Limiter (min, max, High < Low) / arithmetic blocks / BV used as 0-1 in Multiplication / Single Shot count behave as the model.

* All readings must equal the model (tolerance printed). A mismatch in a block the library uses everywhere (Switch, HLL min/max, BV x number) is a BLOCKER: record and stop.
* Note: Fractions are compared to 1e-4; the UI may round the display.

### pulse - T&R timer pattern: DOM(T, NOT pulse AND active) -> one-scan pulse every T

Unconfirmed items: **U16** T&R timer pattern DOM(T, NOT pulse AND active) -> pulse gives a one-scan pulse every T seconds (no lock-up, no double pulse).

* Model counts: 3, 3, 4, 8. A count of 2x the model = the pulse lasts two scans (double count); fewer = timer misses; record the counts.
* Strictly a count of integer pulses, so timing slack is +-3 s per reading.

## Unconfirmed items (ids used in probes.json)

* **U01** - Comparator exact boundary: Plus == Minus + TDB (turn on) and Plus == Minus - RDB (turn off); model: strict, so hold at equality
* **U02** - Within: inclusive at Low and High; behaviour when Low > High; High = Low (equality idiom)
* **U03** - Delay on Make / Break: delay unit is seconds; DOB rises immediately; timers restart/retrigger; delay 0 passes at once
* **U04** - Long delays: values above 16-bit / 32-bit-ms limits do not wrap (32778, 65546, 86400 = 24 h, 604800 = 7 d, 4294977); lowering the delay while timing cuts the timer short; (optional soak) 24 h and 7 d actually expire
* **U05** - Restrictor: Max Up / Max Down are per SECOND (not per cycle); output is 0 while Reset is FALSE and ramps from 0 when Reset goes TRUE; floors at the input
* **U06** - PID: Ki = 0 parks the integral at STUP; swapped-pin idiom (SP <- measured, FB <- required) gives Out = 50 + Kp*(req - meas); Ki is per minute; I max rate limit; Out clamped 0..100
* **U07** - PID neutral restart used by every library loop: Ki switched to 0 and Reset = NOT enable, then re-enable starts from the neutral integral
* **U08** - Two-Point Linear Converter and Linear Converter beyond the defined range: extrapolate (model) or clamp
* **U09** - Latch Gate truth table (Reset wins), and the constant-input init latch used by T&R (SET=1, RESET=0)
* **U10** - Runtime: counts real-time hours (compare with wall clock), holds when input is FALSE, and whether writing the output resets it
* **U11** - Anti-Short-Cycle: pin meaning (On = minimum ON, Off = minimum OFF) and units (seconds)
* **U12** - PT scan (cycle) time: scans per second of a counter incremented once per scan; model 0.2 s
* **U13** - Execution order between programs sharing a point: does a consumer see the producer's value the same scan or the next, and is the order set by program order or by sequence number
* **U14** - Values written to an AV by a program (and Runtime / Latch / tester parameters) are preserved when the program is republished
* **U15** - Switch / High-Low Limiter (min, max, High < Low) / arithmetic blocks / BV used as 0-1 in Multiplication / Single Shot count behave as the model
* **U16** - T&R timer pattern DOM(T, NOT pulse AND active) -> pulse gives a one-scan pulse every T seconds (no lock-up, no double pulse)

## NOT TESTED / not made testable

* Retention over power loss (Latch Gate, Runtime, Increment, held AVs): CANNOT be tested live in this session (needs a controller power cycle); marked NOT TESTED.
* Delay-block Count ('Show Timer') pin: units and AV binding (the generator leaves it empty; not exercised).
* Full 24 h / 7 day expiry of a delay inside a 3 minute probe: only the optional soak step (g36t_dlong, deferred 24 h and 7 d) can show it; the in-probe steps only prove no wrap/early fire.
* Divide-by-zero result and Two-Point LC with IN1 == IN2 (library guards every divisor; deliberately not probed).
* Floating Motor, PWM, Increment/Decrement, State Detector (not used by the library).
* Write-priority of PT output writes (P9 assumed): the probes read present values only.

## Model

Expected readings are what `tools/ddcsim.py` (+ the Restrictor model of `tests/test_vav.py`, in `benchsim.py`) predicts at a 0.2 s cycle; consecutive writes of one step are modelled 1 s apart (operator speed).
The model is NOT the engine: a differing observation on an `unconfirmed` reading is a FINDING (record it), not a failure. `probes.json` `meta.verdicts` defines CONFIRMED / DIFFERS / UNEXPECTED.
