# GAPS / UNCONFIRMED register - G36 library (2026-10-25)

Plugin-level gaps (gaps.md items) are referenced by number; they are not restated. Close library gaps by bench test on a non-live controller or by checking
the licensed G36-2021 text.

## A. Format / tooling
1. **No file in `importable/` has been imported anywhere.** Generator verified on Proton 3.0.4 for another program only; P864 target untested (plugin gaps 21-22).
2. Zips carry a default IO config (`iT "0"`); rebuild with `--project-template <export of target>` (plugin ddc-file-formats.md assumption 3).
3. Remote references (`<dev>:AV-n`) and explicit priorities have no observed encoding -> cross-controller aggregation is hand-edited in PT (plugin gaps 23).
4. Blocks never seen in a sample file are not generated: High/Low Selector, Gated Transfer, Power Of, PWM, Enthalpy, Velocity, State Detector, OSS, Schedule,
   Subroutine caller. Consequences: enthalpy economizer inputs, selector-based lead/lag, OSS, Schedule time-to-next-start are hand steps.
5. No Studio `.ddc` output (checksum unknown, plugin gaps 24).

## B. Block behaviour the logic depends on (UNCONFIRMED in the plugin)
6. Delay on Make with Delay = 0 (request-loop delay default, zone_req_*). Replace by Transfer if it misbehaves.
7. DOM/DOB timing basis (wall time vs scans) - the T&R pulse and every delay rely on it (plugin gaps 1). Measure on a bench.
8. Comparator boundary equality (plugin gaps 9): thresholds chosen to avoid ties except the Comparator(`R-I` > 0.5) integer trick.
9. Anti-Short-Cycle minimum on/off units (plugin gaps 5), P864 >= 6.3.0 needed.
10. Latch retention and Runtime-based quantities across power cycle (plugin gaps 2-3).
11. Division by zero result (plugin gaps 8): avoided by guards. PID behaviour with STUP/Ki = 0 relied on for loop disable (plugin gaps 10).
12. 2P-LC outside its range is not documented as clamped: every use is followed by an HLL (or uses the extrapolation intentionally and is clamped).

## C. G36 content not verified against the standard
13. All numeric defaults (SI conversions of recalled values), request thresholds/delays, T&R parameter sets, OAT-SAT limits, freeze levels.
14. Mode-dependent airflow setpoints (warm-up, setback, setup, cool-down), dual-maximum heating split at loop 50 %, max DAT definition.
15. WU/CD setpoint pairing in `g36_zone_sp`; zone-group vs per-zone mode decisions.
16. Whether zone requests are suppressed in modes other than Unoccupied; whether the cooling-loop 95 % request has a time delay.
17. Economizer loop segmentation ('full at 50 %'), enable delay, hysteresis values, high-limit table.
18. Freeze protection staging (placeholder, not G36), return-fan method defaults, plant sequences (simplified).
19. **No clause numbers asserted anywhere.** (The brief mentioned 5.1.x for the VAV box; not confirmed here.)

## D. Not implemented
Occupied-standby, demand limit, CO2/window/occupancy resets, sensor-failure fallbacks (65535.0 on an open AI is not trapped), state-change timers, AHU mode
machine, N-stage plant logic, learning optimal start, OA flow setpoint calculation, supply-fan start/stop & ramp, high-static trips, alarm routing. See
`specs/99_spec_only_topics.md`.

## E. Simulator limits
`tools/ddcsim.py` models the documented block semantics; it cannot reveal engine differences (items 6-12). Passing tests = the wiring implements the stated math.
