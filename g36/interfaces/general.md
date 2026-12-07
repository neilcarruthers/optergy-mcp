# Interface: general area (G36-2021 5.1 General, 5.4 Zone Groups)

Programs in `tools/prog_general.py`; build all with `prog_general.build_general(reg)` into ONE `g36lib.Registry` so shared keys get one instance number. Units SI. The KEY is the contract; instance numbers below are offline placeholders (default band when built alone: AV 100-661, BV 100-948; pass `av_base`/`bv_base` to `build_general` to move it) that the integrator remaps.
Enumerations: `zone.mode` 1 Occupied, 2 Warm-up, 3 Cooldown, 4 Setback, 5 Setup, 6 Unoccupied (freeze-protection setback is mode 4 with `zg.freeze_sb` = 1).

## A. Shared points this area PRODUCES

| Key | Point | Name | Units | Kind | Default | Producer | Consumers in this area |
|---|---|---|---|---|---|---|---|
| `alm.sup_all` | BV-663 | Suppress all load alarms (air-side not OK) |  | BV | 0 | g36_alarm_conventions | - |
| `alm.sup_high` | BV-664 | Suppress high-temperature alarms |  | BV | 0 | g36_alarm_conventions | - |
| `alm.sup_low` | BV-665 | Suppress low-temperature alarms |  | BV | 0 | g36_alarm_conventions | - |
| `alm.system_ok` | BV-777 | SystemOK of this system |  | BV | 0 | g36_alarm_conventions | - |
| `site.oat_global` | AV-262 | Global outdoor air temperature (5.1.5.2) | C | AV | 10 | g36_oat_global | g36_zone_group_member |
| `tr.sp` | AV-110 | T&R setpoint output | Pa | AV |  | g36_trim_respond | - |
| `zg.cd_max` | AV-241 | Longest required cooldown time | min | AV | 0 | g36_zone_group | - |
| `zg.f_cd` | BV-276 | Mode flag Cooldown |  | BV | 0 | g36_zone_group | g36_zone_group_member |
| `zg.f_occ` | BV-274 | Mode flag Occupied |  | BV | 0 | g36_zone_group | - |
| `zg.f_sb` | BV-277 | Mode flag Setback |  | BV | 0 | g36_zone_group | - |
| `zg.f_su` | BV-278 | Mode flag Setup |  | BV | 0 | g36_zone_group | - |
| `zg.f_un` | BV-279 | Mode flag Unoccupied |  | BV | 0 | g36_zone_group | - |
| `zg.f_wu` | BV-275 | Mode flag Warm-up |  | BV | 0 | g36_zone_group | g36_zone_group_member |
| `zg.freeze_sb` | BV-280 | Freeze-protection setback active |  | BV | 0 | g36_zone_group | - |
| `zg.fz_off` | AV-150 | Freeze-protection setback released when all zones above (Default Value - 7 C) | C | AV | 7 | g36_zone_group | g36_zone_group_member |
| `zg.fz_on` | AV-149 | Freeze-protection setback: any zone below (Default Value - 4 C) | C | AV | 4 | g36_zone_group | g36_zone_group_member |
| `zg.nz` | AV-147 | Zones that must violate setback/setup (all if fewer) (Default Value - 5 #) | # | AV | 5 | g36_zone_group | - |
| `zg.ovr_damper` | AV-250 | Zone group override: damper (0 none, 1 full closed, 2 full open) (Default Value - 0) |  | AV | 0 | g36_zone_group | - |
| `zg.ovr_damper_chg` | BV-302 | Zone group override 'ovr_damper' changed (1 scan) |  | BV | 0 | g36_zone_group | - |
| `zg.ovr_flow` | AV-247 | Zone group override: airflow setpoint (0 none, 1 zero, 2 Vcool-max, 3 Vmin, 4 Vheat-max) (Default Value - 0) |  | AV | 0 | g36_zone_group | - |
| `zg.ovr_flow_chg` | BV-300 | Zone group override 'ovr_flow' changed (1 scan) |  | BV | 0 | g36_zone_group | - |
| `zg.ovr_htg_off` | BV-303 | Zone group override: force heating OFF/closed (Default Value - 0) |  | BV | 0 | g36_zone_group | - |
| `zg.ovr_htg_off_chg` | BV-306 | Zone group override 'ovr_htg_off' changed (1 scan) |  | BV | 0 | g36_zone_group | - |
| `zg.pre_max` | AV-146 | Warm-up/cooldown earliest start before occupancy (Default Value - 180 min) | min | AV | 180 | g36_zone_group | - |
| `zg.rh_reset_hw` | BV-315 | Zone group override: reset request-hours: hot water (Default Value - 0) |  | BV | 0 | g36_zone_group | - |
| `zg.rh_reset_hw_chg` | BV-318 | Zone group override 'rh_reset_hw' changed (1 scan) |  | BV | 0 | g36_zone_group | - |
| `zg.rh_reset_p` | BV-307 | Zone group override: reset request-hours: static pressure (Default Value - 0) |  | BV | 0 | g36_zone_group | - |
| `zg.rh_reset_p_chg` | BV-310 | Zone group override 'rh_reset_p' changed (1 scan) |  | BV | 0 | g36_zone_group | - |
| `zg.rh_reset_sat` | BV-311 | Zone group override: reset request-hours: cooling SAT (Default Value - 0) |  | BV | 0 | g36_zone_group | - |
| `zg.rh_reset_sat_chg` | BV-314 | Zone group override 'rh_reset_sat' changed (1 scan) |  | BV | 0 | g36_zone_group | - |
| `zg.sb_rel` | AV-148 | Setback/setup release margin beyond unoccupied setpoint (Default Value - 1 K) | K | AV | 1 | g36_zone_group | g36_zone_group_member |
| `zg.sched_start` | BV-281 | Scheduled occupied start (1 scan) |  | BV | 0 | g36_zone_group | - |
| `zg.wu_max` | AV-240 | Longest required warm-up time | min | AV | 0 | g36_zone_group | - |
| `zone.dl_level` | AV-151 | Demand-limit level imposed on the zone group (0-3) (Default Value - 0 #) | # | AV | 0 | g36_zone_group | - |
| `zone.mode` | AV-239 | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | AV | 0 | g36_zone_group | - |
| `zone.sup_alarm` | BV-652 | Zone temperature alarms suppressed (setpoint change) |  | BV | 0 | g36_sp_change_suppress | - |
| `zone.sup_clg_req` | BV-653 | Cooling requests suppressed (setpoint change) |  | BV | 0 | g36_sp_change_suppress | - |
| `zone.sup_htg_req` | BV-654 | Heating requests suppressed (setpoint change) |  | BV | 0 | g36_sp_change_suppress | - |

## B. Shared points this area NEEDS (IN shared)

| Key | Point | Name | Units | Kind | Default | Consumer | Expected producer |
|---|---|---|---|---|---|---|---|
| `ahu.oat` | AV-626 | Outdoor air temperature | C | AV | 15 | g36_econ_high_limit | AHU area (outdoor air temperature) |
| `ahu.rat` | AV-627 | Return air temperature | C | AV | 22 | g36_econ_high_limit | AHU area (return air temperature) |
| `ahu.system_ok` | BV-656 | AHU SystemOK |  | BV | 1 | g36_alarm_conventions | AHU area (use `system_ok()` macro) |
| `chw.system_ok` | BV-659 | Chilled-water plant SystemOK |  | BV | 1 | g36_alarm_conventions | none in scope (default 1) |
| `hw.system_ok` | BV-658 | Hot-water plant SystemOK |  | BV | 1 | g36_alarm_conventions | HW plant area (use `system_ok()` macro) |
| `rc.req` | AV-121 | Requests generated by zone/system logic | # | AV | 0 | g36_request_channel | zone/AHU request logic |
| `rc.reset` | BV-113 | Global operator reset of Request-Hours |  | BV | 0 | g36_request_channel | zg.rh_reset_* |
| `rc.running` | BV-112 | Zone/system in a mode other than Unoccupied |  | BV | 0 | g36_request_channel | NOT zg.f_un |
| `rc.sys_ok` | BV-111 | SystemOK of the zone/system |  | BV | 1 | g36_request_channel | SystemOK |
| `site.dow` | AV-405 | Day of week (1 = Sunday) |  | AV | 1 | g36_lead_standby | Schedule block / clock |
| `site.tod_h` | AV-406 | Time of day | h | AV | 0 | g36_alarm_conventions, g36_lead_standby | Schedule block 'Current Time' / clock |
| `tr.R` | AV-100 | Requests R (after Importance-Multiplier) | # | AV | 0 | g36_trim_respond | request summation of the AHU / plant area |
| `tr.dev_cmd` | BV-100 | Device start command (fan/pump) |  | BV | 0 | g36_trim_respond | plant / AHU (T&R device command) |
| `tr.dev_sts` | BV-101 | Device status (proof) |  | BV | 0 | g36_trim_respond | plant / AHU (T&R device status) |
| `zg.occ_override` | BV-145 | Occupant override system requests Occupied |  | BV | 0 | g36_zone_group | occupant override system |
| `zg.sched_occ` | BV-144 | Zone group scheduled occupied (between start and stop) |  | BV | 0 | g36_zone_group | Schedule block / BV |
| `zg.t_next` | AV-145 | Minutes to next scheduled occupied start | min | AV | 9999 | g36_zone_group | Schedule block 'Time to Next Start' (units UNCONFIRMED) |
| `zone.Tclg` | AV-462 | Zone cooling setpoint | C | AV | 24 | g36_sp_change_suppress | zones area `g36_zone_sp` |
| `zone.Thtg` | AV-463 | Zone heating setpoint | C | AV | 21 | g36_sp_change_suppress | zones area `g36_zone_sp` |
| `zone.Tz` | AV-257 | Zone temperature | C | AV | 21 | g36_sp_change_suppress, g36_zone_group_member | zones area (field AI) |
| `zone.occ_clg_act` | AV-261 | Zone occupied cooling setpoint incl. local adjustment | C | AV | 24 | g36_zone_group_member | zones area `g36_zone_sp` |
| `zone.occ_htg_act` | AV-260 | Zone occupied heating setpoint incl. local adjustment | C | AV | 21 | g36_zone_group_member | zones area `g36_zone_sp` |
| `zone.ovr_active` | BV-320 | Zone local override active (timer nonzero) |  | BV | 0 | g36_zone_group_member | zones area `g36_zone_sp` (local override 60 min) |
| `zone.system_ok` | BV-657 | Terminal unit SystemOK |  | BV | 1 | g36_alarm_conventions | VAV area (use `system_ok()` macro) |
| `zone.un_clg` | AV-259 | Zone unoccupied cooling setpoint | C | AV | 32 | g36_zone_group_member | zones area (REQUEST: share the unoccupied cooling setpoint parameter) |
| `zone.un_htg` | AV-258 | Zone unoccupied heating setpoint | C | AV | 16 | g36_zone_group_member | zones area (REQUEST: share the unoccupied heating setpoint parameter) |
| `zone.win_open` | BV-319 | Zone window switch (1 = open) |  | BV | 0 | g36_zone_group_member | zones area (window switch DI) |

## C. Macros other areas can import from `tools/prog_general.py`

| Function | Clause | Purpose |
|---|---|---|
| `trim_respond(p, ns, *, R, out_key, out_name, unit, dev_cmd, dev_sts, sp0, spmin, spmax, trim, res, resmax, td, t, ign, share_out)` | 5.1.14.4 | T&R loop (td, t in seconds; signed trim/res; returns `(sp, active, pulse)`) |
| `request_channel(p, ns, req, system_ok_pt, running, manual_reset)` | 5.1.14.2 | Importance-Multiplier, Request-Hours, Run-Hours, Cumulative %, rogue alarm |
| `alarm_channel(p, ns, cond, level, name, ...)`, `alarm_cmp_high/low`, `maintenance_mode` | 5.1.12 | level, entry delay, exit hysteresis, latching, post-exit suppression, maintenance mode |
| `system_ok(...)`, `hier_suppress(...)` | 5.1.19 | SystemOK and the three suppression flags |
| `sp_change_suppress(p, ns, sp, pv, k_min_per_k, max_min)` | 5.1.20 | suppression after setpoint changes |
| `oat_global(p, n)` | 5.1.5 | sensor validity, global and equipment OAT |
| `loop_pi`, `rate_limit`, `vfd_decel` | 5.1.2-5.1.9, 5.1.15.4.b.1 | loop enable/neutral start, 25 %/min output limit, deceleration limit |
| `equip_proof`, `boiler_fault` | 5.1.6, 5.1.15.5 | proof, fan/pump fault, hand operation, boiler fault |
| `staging(p, ns, n, ...)`, `lead_standby_continuous(...)` | 5.1.15 | lead/lag rotation with Staging Runtime, fault and hand handling |
| `econ_high_limit(...)` | 5.1.17 | economizer high-limit disable |
| `zone_override_follow(p, ns, zone_sw, grp_chg, grp_val)` | 5.4.5 | zone-level switch follows the zone-group switch on change |
| helpers `le ge lt gt eq_int rising sum_ any_ all_ max_chain min_chain abs_` | - | exact comparisons (Within block), n-ary logic |

## D. Integration notes

1. **Scan order** (producer before consumer): `g36_oat_global` -> zone programs -> `g36_zone_group_member` (each zone) -> mirror -> `g36_zone_group` -> zone/VAV/AHU programs. The mode flags reach the zones one scan (200 ms) later: harmless.
2. **Member -> group transport** is a cross-controller mirror (hand step). Per zone slot i of `g36_zone_group` the inputs are: `en`, `below`, `sbclr`, `fzb`, `fzclr`, `suab`, `suclr`, `suval`, `tz_en`, `uh_en`, `tz_su`, `uc_su`, `ovr`, `wu`, `cd` <- the member outputs `en` (par), `c_below`, `c_sbclr`, `c_fzb`, `c_fzclr`, `c_suab`, `c_suclr`, `c_suval`, `c_tz_en`, `c_uh_en`, `c_tz_su`, `c_uc_su`, `c_ovr`, `wu_min`, `cd_min`. The group parameters `zg.sb_rel`, `zg.fz_on`, `zg.fz_off` and the flags `zg.f_wu`, `zg.f_cd` go the other way. `tests/test_general.py` (class ZGHarness) is the reference wiring.
3. **`ahu_a` zone group slots** (`zone.mode1..4`) are fed from the `zone.mode` of each zone group program.
4. **Request-hours `running` input**: NOT `zg.f_un` (any mode other than Unoccupied, 5.1.14.2.a.3). **Reset inputs**: `zg.rh_reset_p / _sat / _hw` (global operator command, 5.1.14.2.a.5.ii).
5. **Differences to the T&R copies in other areas**: this macro takes the start command and the status separately (Td counted from the command, active only while proven ON), starts at SP0 on the first scan, tests R <= I exactly at equality (Within, not a 0.5 offset on the Comparator) and has no direction parameter (signs of SPtrim/SPres/SPres-max per Table 5.1.14.3).
6. **Zone-level override copy** (5.4.5): the VAV area copies `zg.ovr_flow`, `zg.ovr_damper`, `zg.ovr_htg_off`, `zg.rh_reset_*` to its zone switches when the group switch changes (`zg.<switch>_chg` pulses are also published); `zone_override_follow()` is the equivalent macro.
7. **Requests to other areas**: zones: share `zone.un_htg` / `zone.un_clg`; AHU, HW plant, VAV: compute `ahu.system_ok`, `hw.system_ok`, `zone.system_ok` with `system_ok()` instead of defaulting to 1, and announce alarms through `alarm_channel()` with the suppression flags of `hier_suppress()` (programs `g36_alarm_conventions`).
