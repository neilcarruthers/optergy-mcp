# Spec-only topics (pseudocode, NOT importable)

Prepared 2026-10-25. No file is generated for these: each needs a block the generator cannot place (Schedule/OSS, Enthalpy, remote references, subroutines), data
the library does not have, or logic that is not yet worth committing to blocks. Clause numbers not asserted; thresholds are placeholders/UNVERIFIED.

## A. AHU system-mode state machine and start/stop (multiple-zone VAV AHU)
Modes (G36 names): Occupied, Warm-up, Cool-down, Setback, Setup, Unoccupied, Freeze-protection. Pseudocode:
```
group_occ     = schedule(group) OR override
warmup_req    = any(zone.wu_req) ; cooldown_req = any(zone.cd_req)       # from g36_opt_start per zone group
setback_req   = count(zones with Tz < unocc_htg_sp) >= N_sb              # N: UNVERIFIED (G36 uses a count/percentage rule)
setup_req     = count(zones with Tz > unocc_clg_sp) >= N_su
if freeze_trip:                mode = FREEZE (fan off, OA damper closed, HW valve open)
elif group_occ:                mode = OCCUPIED
elif warmup_req:               mode = WARMUP      (OA damper closed, econ off, SAT SP = warm-up SAT)
elif cooldown_req:             mode = COOLDOWN    (min OA off per G36 rule - UNVERIFIED)
elif setback_req:              mode = SETBACK
elif setup_req:                mode = SETUP
else:                          mode = UNOCC (fan off)
supply_fan_cmd = mode != UNOCC and mode != FREEZE ;  fan start delay / minimum run time via DOM/DOB + ASC
```
Block mapping: Or/And/Switch chain exactly as g36_zone_sp; counts need remote reads (or zone pushes) -> hand-wired. Not generated because the zone-count rules and
the per-mode actions on dampers/valves are not verified.

## B. N-stage and lead/lag plant staging
```
stage_up   if (Tsup deviation > dev OR plant_load > cap_stage x stage_up_pct) for t_up and min_on elapsed
stage_down if plant_load < cap_(stage-1) x stage_down_pct for t_dn and min_off elapsed
lead rotation: every N hours (Runtime) or on fault: lead = argmin(runtime_i); lag order by runtime
```
Blocks: Comparator + DOM/DOB + Anti-Short-Cycle per stage (as g36_boiler/chiller_staging); rotation needs Runtime per device + High/Low Selector -> the selector's
stored type name was never seen in a sample file, so the generator cannot emit it. Plant load needs flow and delta-T sensors.

## C. Learned optimal start/stop
G36 allows adaptive warm-up/cool-down coefficients. Pseudocode: at each completed pre-conditioning event record (dT_start, OAT, minutes taken), update
`rate = (1-a)*rate + a*(dT/minutes*60)` per OAT bin. Needs persistent per-bin AVs and a once-per-event trigger (Single Shot) - doable by hand with Transfer/Switch,
but retention through restart is UNCONFIRMED (backup interval 10 min on P864). Alternative: the P864 v7 OSS block (pins UNCONFIRMED).

## D. Ventilation (Vot) calculation
Zone breathing-zone outdoor airflow `Vbz = Rp*Pz + Ra*Az`; zone outdoor airflow `Voz = Vbz / Ez`; uncorrected system flow
`Vou = D*sum(Rp*Pz) + sum(Ra*Az)`; `Vot = Vou / Ev` (ASHRAE 62.1 ventilation rate procedure; G36 evaluates these dynamically from zone airflow and occupancy). Needs
zone data from every box (remote reads) - spec-only. `g36_min_oa` takes Vot as an input.

## E. Full staged freeze protection
G36 defines several freeze-protection stages on SAT/MAT with specific actions (fan off, damper positions, valve positions, alarm level). `g36_freeze_protect` is a
two-level placeholder. Replace temperatures/times/actions from the licensed text before use.

## F. Zone-group aggregation, demand limit, CO2 / window / occupancy-sensor resets
Zone-group modes need data from all zones (remote reads or pushes). Demand-limit adjusts setpoints by level; CO2-based and occupancy-sensor-based minimum airflow
resets modify Vmin in the VAV program (`Vmin = Switch(occupied-standby, Vmin_standby, Vmin_occ)`); window switch forces Unoccupied-like setpoints. None are implemented.
