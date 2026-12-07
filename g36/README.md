# ASHRAE Guideline 36-2021 sequences for the Optergy Proton - v2 (conformance rewrite, offline)

> **Before anything goes on a controller:** read `bench/LIVE_TEST_RESULTS.md` and `bench/RUNBOOK.md` section 0b. The first live run of the
> bench probes stopped the Proton's programming engine (a backup restore fixed it; cause not found). Import with Programming Tool > Import
> Project only, publish one program at a time, and check the Programming Tool log after each one. Run `python3 tools/deploy_check.py` on
> a build first: it reports the load per device and flags anything risky. The full 98-program reference job is laid out for one
> controller per logical device, not for all of it on the Proton's own engine.

Pre-configured Programming Tool (PT) programs for a multiple-zone VAV air handler with VAV terminal units (cooling-only and reheat) and a hot-water boiler plant,
written clause by clause from G36-2021 and assembled into one numbered system. **Offline work only: nothing here has been sent to, imported into, or run on any
controller.** Read `CONFORMANCE_BRIEF.md` (rules the six area authors followed), `CONVENTIONS.md` (naming, units, priorities, idioms), `INTEGRATION.md` (how the areas
were unified), `POINTS_MAP.md` (numbering, point counts, hand steps) and `conformance/SUMMARY.md` (what can honestly be claimed).

## Status in one paragraph

Six areas, 1136 matrix rows (959 FULL, 116 PARTIAL, 28 NOT-IN-PT, 33 not applicable / out of scope - parsed from the matrices into `conformance/SUMMARY.md`), 212 area
tests plus 19 system tests (all passing, section "Verified"), 194 program checks by the generator validator with 0 errors, and a static interface check with 0 errors on the
98-program, 8-zone reference job. **Not verified:** any behaviour on an Optergy engine, the PT import of these zips, block semantics the plugin marks UNCONFIRMED, the cross-program
execution order, retention across power loss, and every item in the matrices that is not FULL. See `GAPS.md` (older, partly superseded register) and `INTEGRATION.md` section 7.

## Index of importable files by area

`importable/<area>/` = the area built **standalone** (area-local instance numbers, what each `tests/test_<area>.py` exercises). `importable/system/<device>/` = the numbered
**system** (global numbering, section "System build"). Each program has `<name>.zip` (PT import), `<name>.spec.json` (generator input) and `<name>.points.json` (point sidecar).

| Area | Standard sections | Programs | Source | Interface | Specs | Matrix | Tests | Importable (standalone) |
|---|---|---|---|---|---|---|---|---|
| general | 5.1, 5.4 | 14: trim_respond, request_channel, zone_group, zone_group_member, staging_pump2, staging_boiler2, lead_standby, oat_global, sp_change_suppress, alarm_conventions, loop_conventions, equip_proof, vfd_min_speed, econ_high_limit (macros + templates; the job uses oat_global, zone_group, zone_group_member) | `tools/prog_general.py` | `interfaces/general.md` | `specs/general_*.md` | `conformance/general_matrix.md` | `tests/test_general.py` | `importable/general/` |
| zones | 5.2, 5.3 | 5 per zone: zone_sp, zone_loops, zone_alarm, zone_vent, zone_tav | `tools/prog_zones.py` | `interfaces/zones.md` | `specs/zones_*.md` | `conformance/zones_matrix.md` | `tests/test_zones.py` | `importable/zones/` |
| vav | 5.5, 5.6 | 3 per box type: loops, alarms, requests (`co` cooling-only `vc.*`, `rh` reheat `vr.*`) | `tools/prog_vav.py` | `interfaces/vav.md` | `specs/vav_*.md` | `conformance/vav_matrix.md` | `tests/test_vav.py` | `importable/vav/{co,rh}/` |
| ahu_a | 5.15, 5.16.1, 5.16.2 | 3: mode_fan, sp_reset, sat_reset | `tools/prog_ahu_a.py` | `interfaces/ahu_a.md` | `specs/ahu_a_*.md` | `conformance/ahu_a_matrix.md` | `tests/test_ahu_a.py` | `importable/ahu_a/` |
| ahu_b | 5.16.3 - 5.16.15 | 9: vent, econ, freeze, minoa, map, bp, req, alarm, afdd | `tools/prog_ahu_b.py` | `interfaces/ahu_b.md` | `specs/ahu_b_*.md` | `conformance/ahu_b_matrix.md` | `tests/test_ahu_b.py` | `importable/ahu_b/` |
| hwplant | 5.21 | 11: requests, enable, staging, boilers, pumps, dpremote, secpumps, bypass, alarms, monitor, afdd | `tools/prog_hwplant.py` | `interfaces/hwplant.md` | `specs/hwplant_*.md` | `conformance/hwplant_matrix.md` | `tests/test_hwplant.py` | `importable/hwplant/` |
| system glue | - | 1: `g36_sys_ahu_glue` (OA-100 % flag, VFD binding) | `tools/build_system.py` | `POINTS_MAP.md` | - | - | `tests/test_system.py` | `importable/system/AHU1/` |

Combined: `conformance/SUMMARY.md` (counts, every non-FULL row by cause, claim statement), `POINTS.csv` (every object of the whole system, per device), `POINTS_MAP.md`.

## System build (the reference job)

One AHU, 8 zones, one hot-water plant = **98 programs** on 11 logical devices (`SYS`, `AHU1`, `HWP1`, `Z01`-`Z08`), 10,297 logic blocks, 12,073 distinct points
(6,664 AV + 5,867 BV objects when mirrors are counted per device), all instances <= 1999 per device. Details and the per-device table: `POINTS_MAP.md`. Files:
`importable/system/<device>/g36_*.zip|.spec.json|.points.json`, `importable/system/manifest.json` (programs, order, block/point counts, validator results),
`importable/system/system_map.json` (every point: key, instance, devices, producers, consumers, external class).

```
python3 tools/build_system.py                                  # 8 reheat zones -> importable/system/, POINTS.csv, POINTS_MAP.md
python3 tools/build_system.py --zones 4 --boxes rh,rh,co,co     # other job shapes (<= 8 zones per AHU)
python3 tools/build_system.py --zone-devices 1:Z01,2:Z01,3:Z01,4:Z02,5:Z02,6:Z02 --boxes rh,rh,rh,rh,rh,rh
python3 tools/check_interfaces.py                               # static interface check (exit 1 on any error)
python3 tools/validate_all.py                                   # generator validator on every program (templates + all importable folders)
python3 tools/make_summary.py                                   # conformance/SUMMARY.md from the matrices
```

**Stamping zones.** The nine per-zone programs are templates; `stamp_zone()` in `tools/build_system.py` (driven by `--zones/--boxes/--zone-devices`) creates zone k with the
program names `g36_zKK_*`, the keys `zKK.*`, a block of the interface bank at `zone_start + (k-1) x stride` and local numbers from its device's bank, so zones never collide, also
when several zones share a device (3 reheat or 4 cooling-only zones per device at most). Standalone templates for a single box can still be built with
`prog_vav.build(box, av_base, bv_base)` (area-local numbering).

## Rebuild the standalone area folders and documents

```
python3 tools/prog_zones.py; python3 tools/prog_vav.py; python3 tools/prog_ahu_a.py; python3 tools/prog_ahu_b.py; python3 tools/prog_hwplant.py; python3 tools/build_general.py
python3 tools/make_docs_zones.py; python3 tools/vav_docs.py; python3 tools/make_docs_ahu_a.py; python3 tools/make_docs_general.py; python3 tools/docs_ahu_b.py
HW_STD_TXT=<pdftotext of the standard> python3 tools/make_hwplant_docs.py
python3 tools/apply_integration_matrix_notes.py                 # re-applies the integration edits to the matrices (idempotent) and recounts
python3 tools/make_summary.py
```

## Verified, and what that means

Run each with `python3 tests/test_<name>.py` (plain asserts; the area files take 1-6 minutes, run them in parallel):

| Test file | Tests | What it checks |
|---|---:|---|
| `test_general.py` | 45 | macros of 5.1 / 5.4 against a Python reference written from the standard + block-graph simulation |
| `test_zones.py` | 33 | 5.2 / 5.3 |
| `test_vav.py` | 27 | 5.5 / 5.6 (+ a Restrictor model) |
| `test_ahu_a.py` | 16 | 5.15, 5.16.1, 5.16.2 (re-run after the T&R and request-hours integration) |
| `test_ahu_b.py` | 43 | 5.16.3 - 5.16.15 |
| `test_hwplant.py` | 48 | 5.21 (re-run after the T&R integration) |
| `test_system.py` | 19 | interface checker (incl. injected faults), numbering invariants for several job shapes, validator/manifest, single sources, closed-loop co-simulation of all devices (mode propagation, request chains, OA-100 %, VFD binding, Vmin, TAV hand-off in both scan orders, hierarchical alarm suppression, zone-group switches) |

`tests/test_g36.py` is the test of the **v1 draft** (kept unchanged; see below). The simulator `tools/ddcsim.py` models the documented block semantics; it is not the Optergy engine.
Not verified anywhere: import into the PT, real block behaviour, timing (PT cycle 200 ms was measured once), the hand steps (physical I/O, cross-device mirrors, schedules,
enthalpy, pulse meters), retention, and the cross-program scan order.

## Hand steps before any bench test

1. Create the objects of `POINTS.csv` on each device (Role column shows producer, mirror, external class); set parameter defaults.
2. Import each zip, open every page, Validate. Rebuild with `--project-template` from the target if the IO config is in doubt (CONVENTIONS section 7).
3. Re-point the declared externals (physical AI/BI, operator, schedule) and the mirrors; bind the supply-fan VFD AO to `ahu.sf_vfd`.
4. Replace every placeholder design value (Section 3 values, Vbz, Vcool-max, boiler data, SystemOK thresholds, tuning). 5. Bench test with forced values (P8) before any publish.

## Legacy v1 draft (unchanged, superseded)

`tools/programs.py`, `tools/build_all.py`, `tools/make_docs.py`, `tools/narratives.py`, `tests/test_g36.py`, `tests/g36_ref.py`, `specs/01_*.md` - `specs/19_*.md`, `specs/99_spec_only_topics.md`, `GAPS.md`
and `verify/*.md` belong to the first draft that the conformance brief found wrong in many places; they are kept for reference and are not part of the system build.
