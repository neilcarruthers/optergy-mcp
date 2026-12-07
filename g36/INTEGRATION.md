# INTEGRATION - how the six areas become one system (offline)

Scope: one air handler, up to 8 VAV zones, one hot-water plant, built from the six independently rewritten areas (general, zones, vav, ahu_a, ahu_b, hwplant).
**Nothing here has been imported into or run on an Optergy controller.** Tools: `tools/build_system.py` (assembly), `tools/check_interfaces.py` (static
interface check), `tools/validate_all.py` (generator validator on every program), `tools/make_summary.py` + `tools/apply_integration_matrix_notes.py`
(conformance summary), tests in `tests/test_system.py`. Numbering and counts: `POINTS_MAP.md`. Conformance: `conformance/SUMMARY.md`.

## 1. Method

1. Every area is built **once as a template** by its own builder (own registry and base instances, unchanged tests). `build_system.py` records the `share=` key of
   every point (an additive wrapper around `g36lib.Prog._pt`; `g36lib.py` itself is untouched).
2. The job is assembled from the templates: `SYS` (oat_global, zone_group), `AHU1` (ahu_a, ahu_b, glue), `HWP1` (11 plant programs) and one device per zone with the
   nine zone programs (`stamp_zone`: 5 zones + 3 VAV + 1 zone-group member). 98 programs for 8 zones.
3. Each point gets a **canonical key**: shared keys keep their name (`ahu.sf_run`), per-zone keys become `zKK.<key>`, private points `program:key`. Two area keys
   that mean the same thing are mapped to one canonical key (`ALIAS`, `SLOT_RE`, `KeyMap.wire`, `KeyMap.resolve_share`); the table is section 3.
4. Numbers are assigned from the canonical key map (interface bank, then per-device local bank), the programs are re-written with the new numbers, validated
   (round trip) and zipped under `importable/system/<device>/`; `system_map.json` carries producers/consumers/externals, `manifest.json` the program list.
5. `check_interfaces.py` re-reads the generated files and checks the contract (section 6).

## 2. Decisions on the duplicated functions

One source is chosen, the others are wired to it. "Standalone" = the area's own build and tests (unchanged behaviour unless stated).

| # | Function | Single source in the system | How the others are wired | Code change |
|---|---|---|---|---|
| D1 | 5.3.4 loops, 5.3.5 zone state | `g36_zone_loops` (zones) | VAV `ext_loops` = 1: `vr.loop_c/h` select `zone.loop_c/h`; the VAV own PI loops stay as the standalone fallback and keep running unused | `prog_vav.SWITCH_DEFAULTS` (default 0 standalone; the system build sets 1) |
| D2 | 5.1.20.1.b request suppression (and .a alarm suppression) | `g36_zone_alarm` (`zone.sup_req_clg`, `sup_alm_*`) | VAV `ext_sup` = 1; general `g36_sp_change_suppress` is a library program, not part of the job | `SWITCH_DEFAULTS` |
| D3 | Importance-Multiplier, Request-Hours, run-hours, rogue-zone alarm (5.1.14.2.a/c) | the **VAV box**, which generates the requests: 5.1.14.2.a/c puts the points on the downstream zone/system and says to multiply before sending | `ahu.R_sp`, `ahu.R_sat` = sum of the box outputs `vr.r_p`, `vr.r_sat` (already multiplied, once); ahu_a builds no per-slot multiplier / accumulator / alarm; the plant sums `vr.r_hw`, `vr.r_hwp` | `prog_ahu_a.LOCAL_RH` (default True standalone; False in the system build) |
| D4 | Trim & Respond (5.1.14.3/.4) | `prog_general.trim_respond()` | ahu_a `tr_block` (SP and T-max loops) and hwplant `trim_respond` (HWST reset, primary speed reset) are now thin adapters | macro gained `out=` (existing point) and passes string arguments through; `tests/test_ahu_a.py`, `tests/test_hwplant.py` re-run: all pass |
| D5 | SystemOK chain, hierarchical suppression (5.1.19) | `ahu.system_ok` <- `g36_ahub_alarm`; `hw.system_ok` <- `g36hw_alarms`; box `vr.systemok` / `vr.in_alarm` <- VAV alarms; `chw.system_ok` external (no CHW plant) | consumers read the producers' points (no `default 1` source left except the declared external); `g36_zone_alarm` now uses `hier_suppress()` and has two new inputs (`zone.system_ok` = box SystemOK, `zone.box_in_alarm`) | `prog_zones.prog_zone_alarm`; `hier_suppress` skips constant-TRUE sources |
| D6 | TAV damper hand-off (5.2.2.1.f/.2) | zones `g36_zone_tav` produces, VAV consumes | VAV uses `zone.vspt_star`; damper loop disabled while `zone.tav_closed` = 1 (now explicit: `Vspt>0 AND NOT tav_closed`); restart from `zone.tav_last_pos` | VAV `d_en`; **bug fixed in `g36_zone_tav`** (see section 4) |
| D7 | Vmin / Vmin* | `g36_zone_vent` (`zone.vmin`, `zone.vmin_star`) | VAV `vmin_ext` = 1 | `SWITCH_DEFAULTS` |
| D8 | Unoccupied setpoints | `g36_zone_sp` | `zone.un_htg`, `zone.un_clg` are shared keys now; read by `g36_zone_group_member`. Also shared: `zone.vbza_nom`, `zone.varea_min` (read by ahu_b ventilation) | `prog_zones` `share=` on four parameters |
| D9 | Outdoor air temperature | `g36_oat_global` | AHU programs `site.oat` = the equipment OAT (designated sensor, global fallback); plant `site.oat` = `site.oat_global`; general `ahu.oat` = `site.oat` | alias only |
| D10 | Supply-fan VFD (5.16.11.4, `bp_method` = 4) | `ahu.sf_speed_lim` | glue output `ahu.sf_vfd` = `ahu.sf_speed_lim`; **bind the drive AO to `ahu.sf_vfd` for every `bp_method`** (the limit is 100 % unless the airflow-tracking method is active, so the value equals `ahu.sf_speed` then) | glue program `g36_sys_ahu_glue` |
| D11 | OA 100 % flag read by every zone (5.2.1.3.f) | glue | `ahu.oa100` = OA damper commanded >= 99 % (tolerance parameter) AND return damper <= 1 % | glue program |

Not unified and not needed by the reference job (documented, see section 7): the general-area *programs* `g36_trim_respond`, `g36_request_channel`, `g36_staging_*`,
`g36_lead_standby`, `g36_sp_change_suppress`, `g36_alarm_conventions`, `g36_loop_conventions`, `g36_equip_proof`, `g36_vfd_min_speed`, `g36_econ_high_limit` are
templates / demonstrations of the macros (the macros are what the other areas import). The hot-water plant and ahu_b keep their own staging/rotation, economizer
high-limit (5.1.17), OAT-validity (5.1.5.1) and AHU-to-plant request-hours code; they are not duplicates of a function that another area also runs in the job.

## 3. Key unification (same concept, one point)

| Area key(s) | Canonical point in the job | Note |
|---|---|---|
| `zone.modeN` (N = 1) in ahu_a/ahu_b | `zone.mode` (zone-group program output) | slots 2-4 are `unused_slot.*` externals, value 6 (Unoccupied) |
| `zone.r_pN`, `zone.r_satN`, `zone.vactN` (AHU zone slots) | `zNN.vr.r_p`, `zNN.vr.r_sat`, `zNN.vr.vact` (`vc.` for cooling-only boxes) | the AHU sees the box's own output points |
| `g36_ahub_vent` slot inputs `zN_occ, _vbza_n, _vbza, _vbzp, _voz, _vpz, _abs, _des, _varea, _co2` | `zg.f_occ`, `zNN.zone.vbza_nom / vbza_star / vbzp_star / voz`, `zNN.vr.vact`, `zNN.zone.abs_oa_min / des_oa_min / varea_min / co2_loop` | |
| `g36_zone_group` slot inputs (15 per zone) | outputs of the zone's `g36_zone_group_member` | |
| `hw.rq_resetN`, `hw.rq_plantN` | slot 1 = `ahu.r_hw`, `ahu.r_hw_plant`; slots 2..9 = reheat zone 1..8 `vr.r_hw`, `vr.r_hwp` | cooling-only zones and slots 10-16 are `unused_slot.*` |
| `zone.dat` of a cooling-only box | `ahu.sat` | matrix: no DAT sensor on a cooling-only box |
| `zone.system_ok`, `zone.box_in_alarm` | `zNN.vr.systemok`, `zNN.vr.in_alarm` | |
| `ahu.oat` / `site.oat` | see D9 | |

Producers of every other shared key are the areas' own outputs; `tools/check_interfaces.py` proves each IN has exactly one producer.

## 4. Real problems found and fixed during the integration

1. **`tav_last_pos` was overwritten in the first scan of every open period** (zones `g36_zone_tav` tracked the damper command in that scan, which still carried the
   closed-period 0 %). With the VAV program scanned before the TAV program the restart still worked by luck (the VAV integral had already been parked); with the
   opposite order the held position was lost. The two halves had been tested only separately. Fix: the position is tracked from the second scan of the open period
   (`open_prev`). Verified on the generated programs in both scan orders (`tests/test_system.py test_tav_damper_handoff_*`).
2. The VAV damper loop did not read `zone.tav_closed` (it relied on Vspt* = 0). Now explicit.
3. The zone alarm program had no input for the terminal-unit SystemOK / box-in-alarm (the VAV matrix said "its program has no such input yet"). Added; the room
   alarms are suppressed by the box, by the AHU, by chilled water (high) and by hot water (low) through the general `hier_suppress()`.
4. `zone.un_htg/un_clg`, `zone.vbza_nom`, `zone.varea_min` were private parameters that other areas needed as shared keys.
5. `ahu.oa100` and the VFD binding of `ahu.sf_speed_lim` had no producer / no binding; hot-water request slots, AHU zone slots and zone-group slots were wired by
   name convention only. All are now explicit and checked.
6. ahu_a and the VAV box both applied the Importance-Multiplier (a double multiplication was possible by following either interface note) and both raised the
   rogue-zone alarm; now one place (D3), `tests/test_system.py test_request_chains_have_one_application_of_the_multiplier`.
7. ahu_b alone needed AV 2000-3199 (above the Proton Add-dialog limit of 1999) and the plant AV/BV 700-1895 overlapped the other bands. Splitting into devices with a
   common interface bank puts every device at AV <= 1522 / BV <= 1364 (8 reheat zones).

## 5. Scan order

Producer-before-consumer inside a program is each area's own business. Across programs the order is **unconfirmed on the engine** (plugin gaps.md). The manifest lists a
suggested order per device (`order`), the co-simulation uses SYS, zones, AHU, plant. The one hand-off whose result could depend on the order (D6) is tested both ways. Other
cross-program reads are one-scan (about 200 ms) lagged by design; `tests/test_system.py test_smoke_all_devices_run` runs all 98 programs together without a division error.

## 6. Interface check (`tools/check_interfaces.py`)

Reads `importable/system/` and checks, from the program files: R1 each input is produced by exactly one program output, or is a parameter owned by a program, or matches
a declared external (physical AI/BI, operator, schedule, unused slot, optional, out of scope); produced *and* external is an error; R2 instance numbers unique per type per
device, <= 1999, one number per key everywhere; R3 no block writes AI/BI or a point the program only declares as an input; R4 no two programs write the same output; R5 block
sequence numbers unique. Result on the 8-zone job: 98 programs, 0 errors (806 input keys: 524 produced by a program, 61 owned parameters, 221 declared externals).
`test_checker_detects_injected_faults` proves that each rule fires.

A program may write a parameter it declares (the self-tuning mass factors of `g36_zone_group_member` do); that is reported nowhere because the parameter is its own state.

## 7. Open problems after integration

* Nothing is imported or bench-tested; block semantics marked UNCONFIRMED are modelled by ddcsim only.
* Cross-controller mirrors are a hand step (no verified `<dev>:AV-n` encoding); 385 mirror copies exist in the 8-zone job.
* Fixed slot counts: 8 zones per AHU / zone group, 4 zone-group mode slots, 16 plant request slots, 2 relief fans, 4 boilers.
* Remaining functional overlaps the integration did **not** remove: hwplant has its own lead/lag staging code next to the general `staging()` macro; ahu_b has its own OAT
  validity and economizer high-limit next to `oat_global()` and `econ_high_limit()`; the VAV own loops/suppression stay in the program as unused fallback blocks when
  `ext_loops` / `ext_sup` = 1 (costing points but not behaviour).
* `chw.system_ok` has no producer (no chilled-water plant); an AHU with a cooling coil on a real CHW plant needs that flag wired.
* The program execution order across programs on a device is unconfirmed (section 5).
* Matrix statuses are the area authors' own; the only changes made here are listed in `conformance/SUMMARY.md` section 1 and carry a `[Integration]` note in the row.
  Regenerating a matrix with its generator (`vav_docs.py`, `make_matrix_*.py`, `matrix_ahu_b.py`, `make_hwplant_docs.py`) removes those edits: run
  `python3 tools/apply_integration_matrix_notes.py` afterwards, then `python3 tools/make_summary.py`.
