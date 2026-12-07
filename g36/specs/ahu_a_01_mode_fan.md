# g36_ahu_mode_fan
Target: Enterprise/Proton PT (P864 PT format)   Tool: PT   Device instance(s): Local Device
Source SOO: ASHRAE Guideline 36-2021 (printed page numbers; PDF page = printed + 2), area ahu_a   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published

Purpose: AHU system mode state machine (5.15) and supply fan start/stop with Vps totalisation (5.16.1.1).

## 0. Clause trace (every logic step carries its clause in the block Label)
| Clause | Requirement (paraphrase) | Blocks |
|---|---|---|
| 5.15.1 (p.109) | AHU mode = highest zone-group mode by hierarchy Occupied > Cooldown > Setup > Warmup > Setback > Unoccupied | five Within-any-zone-group blocks, exclusive flags by And/Negate chain, Switch chain -> `ahu.mode` |
| 5.16.1.1.a (p.109) | fan runs in Cooldown, Setup, Occupied | Or(f_occ, f_cd, f_su) |
| 5.16.1.1.b (p.109) | with perimeter VAV-reheat boxes fan also runs in Setback and Warmup | And(`ahu.perim_reheat`, Or(f_wu, f_sb)) |
| 5.16.1.1 / 5.1.6 | command = request and not locked out; proven = status matches command | And(request, !`ahu.sf_lockout`) -> `ahu.sf_cmd`; And(cmd, Or(status, !has_status)) -> `ahu.sf_run` |
| 5.16.1.1.c (p.109) | Vps = sum of VAV box airflows (or supply AFMS when selected) | 8-input Addition; Switch on `ahu.use_afms` |

## 1. Point schedule
Shared points (IN/OUT with `*`) have fixed instance numbers; see interfaces/ahu_a.md. Defaults are the standard's where it gives one (cited in matrix), otherwise project inputs/placeholders as flagged in Notes.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-422 | IN (shared) | Supply AFMS airflow (optional) | L/s | 0 |  |
| AV-430 | IN (shared) | Zone group 1 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-431 | IN (shared) | Zone group 2 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-432 | IN (shared) | Zone group 3 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-433 | IN (shared) | Zone group 4 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-440 | IN (shared) | Zone 1 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| AV-441 | IN (shared) | Zone 2 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| AV-442 | IN (shared) | Zone 3 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| AV-443 | IN (shared) | Zone 4 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| AV-444 | IN (shared) | Zone 5 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| AV-445 | IN (shared) | Zone 6 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| AV-446 | IN (shared) | Zone 7 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| AV-447 | IN (shared) | Zone 8 measured box airflow | L/s | 0 | re-point to remote <dev>:AV-n |
| BV-408 | IN (shared) | Supply fan forced off by protection (freeze stage 3, high static etc.) |  | 0 | from ahu_b freeze protection (5.16.12.3) / other safeties |
| BV-410 | IN (shared) | Supply fan status (DI, VFD status) |  | 0 | 4.6 DI: supply fan status |
| BV-414 | PAR (shared) | VAV-reheat boxes on perimeter zones (1 yes) |  | 1 | 5.16.1.1.b: fan also runs in Setback/Warmup when 1 |
| BV-415 | PAR (shared) | Supply fan status DI installed (1 yes, 0 = proven follows command) |  | 1 |  |
| BV-416 | PAR (shared) | Use supply AFMS for Vps instead of VAV box totalisation |  | 0 | 5.16.1.1.c may be deleted when a supply AFMS exists |
| AV-400 | OUT (shared) | AHU mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum |  |  |
| AV-401 | OUT (shared) | Supply airflow Vps (sum of VAV box airflow or AFMS) | L/s |  | 5.16.1.1.c |
| BV-400 | OUT (shared) | AHU mode flag Occupied (exclusive, 5.15.1 hierarchy) |  |  |  |
| BV-401 | OUT (shared) | AHU mode flag Cooldown (exclusive, 5.15.1 hierarchy) |  |  |  |
| BV-402 | OUT (shared) | AHU mode flag Setup (exclusive, 5.15.1 hierarchy) |  |  |  |
| BV-403 | OUT (shared) | AHU mode flag Warmup (exclusive, 5.15.1 hierarchy) |  |  |  |
| BV-404 | OUT (shared) | AHU mode flag Setback (exclusive, 5.15.1 hierarchy) |  |  |  |
| BV-405 | OUT (shared) | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) |  |  |  |
| BV-406 | OUT (shared) | Supply fan start/stop command |  |  | 4.6 DO: supply fan start/stop |
| BV-407 | OUT (shared) | Supply fan proven ON |  |  | 5.1.6: status matches command |
| AV-500 | scratch | mode: Setback else Unocc |  |  |  |
| AV-501 | scratch | mode: Warmup |  |  |  |
| AV-502 | scratch | mode: Setup |  |  |  |
| AV-503 | scratch | mode: Cooldown |  |  |  |
| AV-504 | scratch | 5.16.1.1.c sum of VAV box airflow |  |  |  |
| BV-420 | scratch | 5.15.1 zone group 1 in Occupied |  |  |  |
| BV-421 | scratch | 5.15.1 zone group 2 in Occupied |  |  |  |
| BV-422 | scratch | 5.15.1 zone group 3 in Occupied |  |  |  |
| BV-423 | scratch | 5.15.1 zone group 4 in Occupied |  |  |  |
| BV-424 | scratch | 5.15.1 any zone group in Occupied |  |  |  |
| BV-425 | scratch | 5.15.1 zone group 1 in Cooldown |  |  |  |
| BV-426 | scratch | 5.15.1 zone group 2 in Cooldown |  |  |  |
| BV-427 | scratch | 5.15.1 zone group 3 in Cooldown |  |  |  |
| BV-428 | scratch | 5.15.1 zone group 4 in Cooldown |  |  |  |
| BV-429 | scratch | 5.15.1 any zone group in Cooldown |  |  |  |
| BV-430 | scratch | 5.15.1 zone group 1 in Setup |  |  |  |
| BV-431 | scratch | 5.15.1 zone group 2 in Setup |  |  |  |
| BV-432 | scratch | 5.15.1 zone group 3 in Setup |  |  |  |
| BV-433 | scratch | 5.15.1 zone group 4 in Setup |  |  |  |
| BV-434 | scratch | 5.15.1 any zone group in Setup |  |  |  |
| BV-435 | scratch | 5.15.1 zone group 1 in Warmup |  |  |  |
| BV-436 | scratch | 5.15.1 zone group 2 in Warmup |  |  |  |
| BV-437 | scratch | 5.15.1 zone group 3 in Warmup |  |  |  |
| BV-438 | scratch | 5.15.1 zone group 4 in Warmup |  |  |  |
| BV-439 | scratch | 5.15.1 any zone group in Warmup |  |  |  |
| BV-440 | scratch | 5.15.1 zone group 1 in Setback |  |  |  |
| BV-441 | scratch | 5.15.1 zone group 2 in Setback |  |  |  |
| BV-442 | scratch | 5.15.1 zone group 3 in Setback |  |  |  |
| BV-443 | scratch | 5.15.1 zone group 4 in Setback |  |  |  |
| BV-444 | scratch | 5.15.1 any zone group in Setback |  |  |  |
| BV-445 | scratch | 5.16.1.1.a run in Occupied/Cooldown/Setup |  |  |  |
| BV-446 | scratch | Warmup or Setback |  |  |  |
| BV-447 | scratch | 5.16.1.1.b perimeter reheat: also Setback/Warmup |  |  |  |
| BV-448 | scratch | 5.16.1.1 supply fan run request |  |  |  |
| BV-449 | scratch | 5.1.6 status OK (or no status DI) |  |  |  |

## 2. Pages
| Page | Seq band | Purpose |
|---|---|---|
| main | 10-360 | main |
| supply_fan | 370-430 | supply fan |
| vps | 440-450 | vps |

Logic blocks: 45. Sequence numbers are unique within the program; the three programs must run in the order mode_fan, sp_reset, sat_reset.

## 3. Block table

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone group 1 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-430 | | |
| main | — | Input | Zone group 2 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-431 | | |
| main | — | Input | Zone group 3 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-432 | | |
| main | — | Input | Zone group 4 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-433 | | |
| main | — | Input | VAV-reheat boxes on perimeter zones (1 yes) | Output → BV-414 | | |
| main | — | Input | Supply fan status DI installed (1 yes, 0 = proven follows command) | Output → BV-415 | | |
| main | — | Input | Supply fan forced off by protection (freeze stage 3, high static etc.) | Output → BV-408 | | |
| main | — | Input | Supply fan status (DI, VFD status) | Output → BV-410 | | |
| main | 10 | Within | 5.15.1 zone group 1 in Occupied | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-430 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-420 |  |  |
| main | 20 | Within | 5.15.1 zone group 2 in Occupied | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-431 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-421 |  |  |
| main | 30 | Within | 5.15.1 zone group 3 in Occupied | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-432 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-422 |  |  |
| main | 40 | Within | 5.15.1 zone group 4 in Occupied | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-433 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-423 |  |  |
| main | 50 | Or | 5.15.1 any zone group in Occupied | Input 1 → BV-420 |  |  |
|  |  |  |  | Input 2 → BV-421 |  |  |
|  |  |  |  | Input 3 → BV-422 |  |  |
|  |  |  |  | Input 4 → BV-423 |  |  |
|  |  |  |  | Output → BV-424 |  |  |
| main | 60 | Within | 5.15.1 zone group 1 in Cooldown | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-430 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-425 |  |  |
| main | 70 | Within | 5.15.1 zone group 2 in Cooldown | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-431 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-426 |  |  |
| main | 80 | Within | 5.15.1 zone group 3 in Cooldown | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-432 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-427 |  |  |
| main | 90 | Within | 5.15.1 zone group 4 in Cooldown | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-433 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-428 |  |  |
| main | 100 | Or | 5.15.1 any zone group in Cooldown | Input 1 → BV-425 |  |  |
|  |  |  |  | Input 2 → BV-426 |  |  |
|  |  |  |  | Input 3 → BV-427 |  |  |
|  |  |  |  | Input 4 → BV-428 |  |  |
|  |  |  |  | Output → BV-429 |  |  |
| main | 110 | Within | 5.15.1 zone group 1 in Setup | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-430 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-430 |  |  |
| main | 120 | Within | 5.15.1 zone group 2 in Setup | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-431 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-431 |  |  |
| main | 130 | Within | 5.15.1 zone group 3 in Setup | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-432 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-432 |  |  |
| main | 140 | Within | 5.15.1 zone group 4 in Setup | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-433 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-433 |  |  |
| main | 150 | Or | 5.15.1 any zone group in Setup | Input 1 → BV-430 |  |  |
|  |  |  |  | Input 2 → BV-431 |  |  |
|  |  |  |  | Input 3 → BV-432 |  |  |
|  |  |  |  | Input 4 → BV-433 |  |  |
|  |  |  |  | Output → BV-434 |  |  |
| main | 160 | Within | 5.15.1 zone group 1 in Warmup | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-430 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-435 |  |  |
| main | 170 | Within | 5.15.1 zone group 2 in Warmup | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-431 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-436 |  |  |
| main | 180 | Within | 5.15.1 zone group 3 in Warmup | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-432 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-437 |  |  |
| main | 190 | Within | 5.15.1 zone group 4 in Warmup | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-433 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-438 |  |  |
| main | 200 | Or | 5.15.1 any zone group in Warmup | Input 1 → BV-435 |  |  |
|  |  |  |  | Input 2 → BV-436 |  |  |
|  |  |  |  | Input 3 → BV-437 |  |  |
|  |  |  |  | Input 4 → BV-438 |  |  |
|  |  |  |  | Output → BV-439 |  |  |
| main | 210 | Within | 5.15.1 zone group 1 in Setback | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-430 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-440 |  |  |
| main | 220 | Within | 5.15.1 zone group 2 in Setback | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-431 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-441 |  |  |
| main | 230 | Within | 5.15.1 zone group 3 in Setback | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-432 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-442 |  |  |
| main | 240 | Within | 5.15.1 zone group 4 in Setback | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-433 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-443 |  |  |
| main | 250 | Or | 5.15.1 any zone group in Setback | Input 1 → BV-440 |  |  |
|  |  |  |  | Input 2 → BV-441 |  |  |
|  |  |  |  | Input 3 → BV-442 |  |  |
|  |  |  |  | Input 4 → BV-443 |  |  |
|  |  |  |  | Output → BV-444 |  |  |
| main | — | Output | AHU mode flag Occupied (exclusive, 5.15.1 hierarchy) | In → BV-400 | | |
| main | 260 | Transfer | 5.15.1.a Occupied (highest) | Input → BV-424 |  |  |
|  |  |  |  | Output → BV-400 |  |  |
| main | — | Output | AHU mode flag Cooldown (exclusive, 5.15.1 hierarchy) | In → BV-401 | | |
| main | 270 | And | 5.15.1.b Cooldown | Input 1 → BV-429 |  |  |
|  |  |  |  | Input 2 → BV-400 | ✓ |  |
|  |  |  |  | Output → BV-401 |  |  |
| main | — | Output | AHU mode flag Setup (exclusive, 5.15.1 hierarchy) | In → BV-402 | | |
| main | 280 | And | 5.15.1.c Setup | Input 1 → BV-434 |  |  |
|  |  |  |  | Input 2 → BV-400 | ✓ |  |
|  |  |  |  | Input 3 → BV-401 | ✓ |  |
|  |  |  |  | Output → BV-402 |  |  |
| main | — | Output | AHU mode flag Warmup (exclusive, 5.15.1 hierarchy) | In → BV-403 | | |
| main | 290 | And | 5.15.1.d Warmup | Input 1 → BV-439 |  |  |
|  |  |  |  | Input 2 → BV-400 | ✓ |  |
|  |  |  |  | Input 3 → BV-401 | ✓ |  |
|  |  |  |  | Input 4 → BV-402 | ✓ |  |
|  |  |  |  | Output → BV-403 |  |  |
| main | — | Output | AHU mode flag Setback (exclusive, 5.15.1 hierarchy) | In → BV-404 | | |
| main | 300 | And | 5.15.1.e Setback | Input 1 → BV-444 |  |  |
|  |  |  |  | Input 2 → BV-400 | ✓ |  |
|  |  |  |  | Input 3 → BV-401 | ✓ |  |
|  |  |  |  | Input 4 → BV-402 | ✓ |  |
|  |  |  |  | Input 5 → BV-403 | ✓ |  |
|  |  |  |  | Output → BV-404 |  |  |
| main | — | Output | AHU mode flag Unoccupied (exclusive, 5.15.1 hierarchy) | In → BV-405 | | |
| main | 310 | And | 5.15.1.f Unoccupied | Input 1 → BV-400 | ✓ |  |
|  |  |  |  | Input 2 → BV-401 | ✓ |  |
|  |  |  |  | Input 3 → BV-402 | ✓ |  |
|  |  |  |  | Input 4 → BV-403 | ✓ |  |
|  |  |  |  | Input 5 → BV-404 | ✓ |  |
|  |  |  |  | Output → BV-405 |  |  |
| main | 320 | Switch | mode: Setback else Unocc | Control → BV-404 |  |  |
|  |  |  |  | ON → 4 |  |  |
|  |  |  |  | OFF → 6 |  |  |
|  |  |  |  | Output → AV-500 |  |  |
| main | 330 | Switch | mode: Warmup | Control → BV-403 |  |  |
|  |  |  |  | ON → 2 |  |  |
|  |  |  |  | OFF → AV-500 |  |  |
|  |  |  |  | Output → AV-501 |  |  |
| main | 340 | Switch | mode: Setup | Control → BV-402 |  |  |
|  |  |  |  | ON → 5 |  |  |
|  |  |  |  | OFF → AV-501 |  |  |
|  |  |  |  | Output → AV-502 |  |  |
| main | 350 | Switch | mode: Cooldown | Control → BV-401 |  |  |
|  |  |  |  | ON → 3 |  |  |
|  |  |  |  | OFF → AV-502 |  |  |
|  |  |  |  | Output → AV-503 |  |  |
| main | — | Output | AHU mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | In → AV-400 | | |
| main | 360 | Switch | 5.15.1 AHU mode enum | Control → BV-400 |  |  |
|  |  |  |  | ON → 1 |  |  |
|  |  |  |  | OFF → AV-503 |  |  |
|  |  |  |  | Output → AV-400 |  |  |
| supply_fan | 370 | Or | 5.16.1.1.a run in Occupied/Cooldown/Setup | Input 1 → BV-400 |  |  |
|  |  |  |  | Input 2 → BV-401 |  |  |
|  |  |  |  | Input 3 → BV-402 |  |  |
|  |  |  |  | Output → BV-445 |  |  |
| supply_fan | 380 | Or | Warmup or Setback | Input 1 → BV-403 |  |  |
|  |  |  |  | Input 2 → BV-404 |  |  |
|  |  |  |  | Output → BV-446 |  |  |
| supply_fan | 390 | And | 5.16.1.1.b perimeter reheat: also Setback/Warmup | Input 1 → BV-414 |  |  |
|  |  |  |  | Input 2 → BV-446 |  |  |
|  |  |  |  | Output → BV-447 |  |  |
| supply_fan | 400 | Or | 5.16.1.1 supply fan run request | Input 1 → BV-445 |  |  |
|  |  |  |  | Input 2 → BV-447 |  |  |
|  |  |  |  | Output → BV-448 |  |  |
| supply_fan | — | Output | Supply fan start/stop command | In → BV-406 | | |
| supply_fan | 410 | And | 5.16.1.1 command = request and no protection lockout | Input 1 → BV-448 |  |  |
|  |  |  |  | Input 2 → BV-408 | ✓ |  |
|  |  |  |  | Output → BV-406 |  |  |
| supply_fan | 420 | Or | 5.1.6 status OK (or no status DI) | Input 1 → BV-410 |  |  |
|  |  |  |  | Input 2 → BV-415 | ✓ |  |
|  |  |  |  | Output → BV-449 |  |  |
| supply_fan | — | Output | Supply fan proven ON | In → BV-407 | | |
| supply_fan | 430 | And | 5.1.6 supply fan proven ON | Input 1 → BV-406 |  |  |
|  |  |  |  | Input 2 → BV-449 |  |  |
|  |  |  |  | Output → BV-407 |  |  |
| vps | — | Input | Zone 1 measured box airflow | Output → AV-440 | | |
| vps | — | Input | Zone 2 measured box airflow | Output → AV-441 | | |
| vps | — | Input | Zone 3 measured box airflow | Output → AV-442 | | |
| vps | — | Input | Zone 4 measured box airflow | Output → AV-443 | | |
| vps | — | Input | Zone 5 measured box airflow | Output → AV-444 | | |
| vps | — | Input | Zone 6 measured box airflow | Output → AV-445 | | |
| vps | — | Input | Zone 7 measured box airflow | Output → AV-446 | | |
| vps | — | Input | Zone 8 measured box airflow | Output → AV-447 | | |
| vps | 440 | Addition | 5.16.1.1.c sum of VAV box airflow | Input 1 → AV-440 |  |  |
|  |  |  |  | Input 2 → AV-441 |  |  |
|  |  |  |  | Input 3 → AV-442 |  |  |
|  |  |  |  | Input 4 → AV-443 |  |  |
|  |  |  |  | Input 5 → AV-444 |  |  |
|  |  |  |  | Input 6 → AV-445 |  |  |
|  |  |  |  | Input 7 → AV-446 |  |  |
|  |  |  |  | Input 8 → AV-447 |  |  |
|  |  |  |  | Output → AV-504 |  |  |
| vps | — | Input | Supply AFMS airflow (optional) | Output → AV-422 | | |
| vps | — | Input | Use supply AFMS for Vps instead of VAV box totalisation | Output → BV-416 | | |
| vps | — | Output | Supply airflow Vps (sum of VAV box airflow or AFMS) | In → AV-401 | | |
| vps | 450 | Switch | 5.16.1.1.c Vps (box sum, or AFMS if selected) | Control → BV-416 |  |  |
|  |  |  |  | ON → AV-422 |  |  |
|  |  |  |  | OFF → AV-504 |  |  |
|  |  |  |  | Output → AV-401 |  |  |

## 4. Expected results (reference test script; automated in tests/test_ahu_a.py)
| Step | Force | Expect |
|---|---|---|
| 1 | zone.mode1..4 = every combination of 1..6 (1296) | `ahu.mode` and the six flags equal the highest-priority mode; flags exclusive |
| 2 | mode x perim_reheat x lockout x has_status x status | `ahu.sf_cmd` / `ahu.sf_run` per 5.16.1.1.a-b and 5.1.6 |
| 3 | zone.vact1..8 = 120,80,55,0,300,42.5,10,7.5; then AFMS=999 with use_afms=1 | Vps = 615 L/s; then 999 |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- Only 4 zone-group slots and 8 VAV-box slots per program; extend by re-running the generator with larger NZG/NZ (Addition is limited to 16 inputs).
- Zone-group modes arrive as local mirror AVs (`zone.mode1..4`); re-point to the zone agent's outputs / remote `<dev>:AV-n` by hand.
- Supply-fan manual/commissioning overrides (5.16.15) are not in this program.
- Self-feedback reads (T&R `SP + step`, accumulators, run-hours, T&R pulse gate, SAT-section comparators) are intentional one-scan lags; the validator reports them as warnings.
- DOM/DOB timing basis, Comparator boundary behaviour, PID STUP/Ki=0 behaviour: plugin gaps.md items 1, 9, 10 (UNCONFIRMED on hardware).
- Strict `>` tests that must not hold state at equality use Within (inclusive) negated instead of Comparator.
