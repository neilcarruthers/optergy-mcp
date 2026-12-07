# g36_zone_sp  - Zone setpoints, adjustments, demand limit, window, occupancy sensor, local override
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one program instance per zone (VAV box)
Source SOO: ASHRAE Guideline 36-2021 5.3.2.1-5.3.2.10, 5.3.3 (printed p.65-67); Table 3.1.1.1 (p.4)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not run on a controller
Program file: tools/prog_zones.py (`g36_zone_sp`), 47 logic blocks, validator errors 0, warnings 1 (all intentional one-scan lags, see section 5)

## 0. Logic steps with clause numbers
| Clause | Logic step |
|---|---|
| 5.3.2.1/5.3.2.2 | Four parameters per zone: occupied and unoccupied heating and cooling setpoints. Defaults = Table 3.1.1.1 VAV row: 21 / 24 / 16 / 32 C (p.4). |
| 5.3.2.3.a | Mode 1, 2, 3 (Occupied, Warm-up, Cool-down) select the occupied setpoint pair (Within block on the zone-group mode). |
| 5.3.2.3.b | Mode 4, 5, 6 (Setback, Setup, Unoccupied) select the unoccupied pair. |
| 5.3.2.4.b/c | Effective unoccupied heating = min(unocc htg, occ htg); effective unoccupied cooling = max(unocc clg, occ clg). |
| 5.3.2.5.a | Local adjustment offsets are input points (AV); persistence is a property of the AV (UNCONFIRMED across restart). |
| 5.3.2.5.b | With has_adj = 1 the active occupied cooling setpoint (scheduled + offset) is limited to 22..27 C and heating to 18..22 C (HLL blocks, parameters). |
| 5.3.2.5.c | Heating and cooling offsets are independent; single_adj = 1 uses one offset for both. |
| 5.3.2.5.d | Offsets enter only the occupied pair, which is selected only in modes 1-3; modes 4-6 ignore them. |
| 5.3.2.5.e | While a demand limit is in effect for the zone, the offsets are held at their last value (Switch with self feedback). |
| 5.3.2.6 | Demand-limit level 1/2/3 raises the cooling setpoint 0.5 / 1 / 2 K; the level selects ONE value (not cumulative); dl_exempt = 1 exempts the zone. |
| 5.3.2.7 | Demand-limit level 1/2/3 lowers the heating setpoint 0.5 / 1 / 2 K, same rules. |
| 5.3.2.8 | Window switch open: Thtg = 4 C, Tclg = 49 C (overrides everything below it in the hierarchy). The Level 4 alarm is in g36_zone_alarm. |
| 5.3.2.9.a | has_occsens = 1: unpopulated for 300 s continuously in Occupied Mode sets the occupancy offset: Thtg - 0.5 K, Tclg + 0.5 K. |
| 5.3.2.9.b | Populated for 60 s continuously restores the setpoints (latch reset); leaving Occupied Mode also clears it (reading R3, matrix). |
| 5.3.2.10 | Order: scheduled by mode, + local adjustment (limited), then demand limit and occupancy offsets added, then window override, last the overlap rule. |
| 5.3.2.4.a | Thtg = min(Thtg, Tclg - 0.5 K) after everything else (highest priority). The heating setpoint gives way (reading R2, matrix). |
| 5.3.3 | Override button rising edge starts a 60 min timer; the call for Occupied Mode (zone.ovr_active) is held until it expires; a new press restarts it. |

## 1. Point schedule
Instance numbers are allocated by the offline registry (`build_all(av_base, bv_base)`); `IN (shared)` / `OUT (shared)` rows share one instance across the zones programs. Keys (interfaces/zones.md) are the cross-area contract, instance numbers are assigned at integration. Defaults are the standard's values with the printed-page citation in the clause column of section 0, except rows noted DESIGNER VALUE / placeholder.
| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-100 | IN | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 1 | from the zone-group mode logic (5.4.6); same value for every zone of the group |
| AV-101 | IN | Zone group demand-limit level (0 none, 1, 2, 3) |  | 0 |  |
| AV-102 | IN | Local cooling setpoint adjustment offset | K | 0 | persistent software point (5.3.2.5.a) |
| AV-103 | IN | Local heating setpoint adjustment offset | K | 0 |  |
| AV-104 | IN | Local single-knob setpoint adjustment offset | K | 0 |  |
| BV-100 | IN | Window switch open (1 = open) |  | 0 |  |
| BV-101 | IN | Occupancy sensor populated (1 = people present) |  | 1 |  |
| BV-102 | IN | Thermostat override button pressed |  | 0 |  |
| AV-105 | PAR | Occupied heating setpoint (Default Value - 21 C) | C | 21 |  |
| AV-106 | PAR | Occupied cooling setpoint (Default Value - 24 C) | C | 24 |  |
| AV-107 | PAR | Unoccupied heating setpoint (Default Value - 16 C) | C | 16 |  |
| AV-108 | PAR | Unoccupied cooling setpoint (Default Value - 32 C) | C | 32 |  |
| AV-109 | PAR | Minimum heating/cooling setpoint separation (5.3.2.4.a) (Default Value - 0.5 K) | K | 0.5 |  |
| AV-110 | PAR | Occupied cooling setpoint limit low (5.3.2.5.b.1) (Default Value - 22 C) | C | 22 |  |
| AV-111 | PAR | Occupied cooling setpoint limit high (5.3.2.5.b.1) (Default Value - 27 C) | C | 27 |  |
| AV-112 | PAR | Occupied heating setpoint limit low (5.3.2.5.b.2) (Default Value - 18 C) | C | 18 |  |
| AV-113 | PAR | Occupied heating setpoint limit high (5.3.2.5.b.2) (Default Value - 22 C) | C | 22 |  |
| AV-114 | PAR | Demand limit L1 cooling setpoint increase (Default Value - 0.5 K) | K | 0.5 |  |
| AV-115 | PAR | Demand limit L2 cooling setpoint increase (Default Value - 1 K) | K | 1 |  |
| AV-116 | PAR | Demand limit L3 cooling setpoint increase (Default Value - 2 K) | K | 2 |  |
| AV-117 | PAR | Demand limit L1 heating setpoint decrease (Default Value - 0.5 K) | K | 0.5 |  |
| AV-118 | PAR | Demand limit L2 heating setpoint decrease (Default Value - 1 K) | K | 1 |  |
| AV-119 | PAR | Demand limit L3 heating setpoint decrease (Default Value - 2 K) | K | 2 |  |
| AV-120 | PAR | Window open heating setpoint (Default Value - 4 C) | C | 4 |  |
| AV-121 | PAR | Window open cooling setpoint (Default Value - 49 C) | C | 49 |  |
| AV-122 | PAR | Occupancy sensor unpopulated time before setback (Default Value - 300 s) | s | 300 |  |
| AV-123 | PAR | Occupancy sensor populated time before restore (Default Value - 60 s) | s | 60 |  |
| AV-124 | PAR | Occupancy sensor setback/setup offset (Default Value - 0.5 K) | K | 0.5 |  |
| AV-125 | PAR | Local override duration (Default Value - 60 min) | min | 60 |  |
| BV-103 | PAR | Zone has local setpoint adjustment (1 = yes, limits apply) (Default Value - 1) |  | 1 |  |
| BV-104 | PAR | Thermostat has a single setpoint adjustment (1 = yes) (Default Value - 0) |  | 0 |  |
| BV-105 | PAR | Zone exempt from demand-limit adjustment (1 = exempt) (Default Value - 0) |  | 0 |  |
| BV-106 | PAR | Zone has occupancy sensor (1 = yes) (Default Value - 0) |  | 0 |  |
| AV-136 | OUT | Occupied heating setpoint incl. local adjustment | C |  |  |
| AV-137 | OUT | Occupied cooling setpoint incl. local adjustment | C |  |  |
| AV-151 | OUT | Zone cooling setpoint | C |  |  |
| AV-152 | OUT | Zone heating setpoint | C |  |  |
| BV-122 | OUT | Local override active (call for Occupied Mode to zone group) |  |  |  |
| AV-126 | scratch | unocc htg <= occ htg (5.3.2.4.b) |  |  |  |
| AV-127 | scratch | unocc clg >= occ clg (5.3.2.4.c) |  |  |  |
| AV-128 | scratch | heating adj source (5.3.2.5.c) |  |  |  |
| AV-129 | scratch | cooling adj source (5.3.2.5.c) |  |  |  |
| AV-130 | scratch | Local heating adjustment (frozen at demand-limit onset) | K |  |  |
| AV-131 | scratch | Local cooling adjustment (frozen at demand-limit onset) | K |  |  |
| AV-132 | scratch | occ htg + adj |  |  |  |
| AV-133 | scratch | limit occupied heating (5.3.2.5.b.2) |  |  |  |
| AV-134 | scratch | occ clg + adj |  |  |  |
| AV-135 | scratch | limit occupied cooling (5.3.2.5.b.1) |  |  |  |
| AV-138 | scratch | scheduled heating by mode (5.3.2.3) |  |  |  |
| AV-139 | scratch | scheduled cooling by mode (5.3.2.3) |  |  |  |
| AV-140 | scratch | Switch 210 |  |  |  |
| AV-141 | scratch | cooling increase for level (5.3.2.6, not cumulative) |  |  |  |
| AV-142 | scratch | Switch 250 |  |  |  |
| AV-143 | scratch | heating decrease for level (5.3.2.7, not cumulative) |  |  |  |
| AV-144 | scratch | cooling demand-limit offset |  |  |  |
| AV-145 | scratch | heating demand-limit offset |  |  |  |
| AV-146 | scratch | occupancy offset |  |  |  |
| AV-147 | scratch | minus demand limit |  |  |  |
| AV-148 | scratch | minus occupancy offset (added to demand limit, 5.3.2.10.d.1) |  |  |  |
| AV-149 | scratch | plus demand limit and occupancy offset |  |  |  |
| AV-150 | scratch | window open heating setpoint (5.3.2.8) |  |  |  |
| AV-153 | scratch | Tclg - separation |  |  |  |
| AV-154 | scratch | override seconds |  |  |  |
| BV-107 | scratch | occupied setpoints active (Occ/WarmUp/CoolDown) 5.3.2.3.a |  |  |  |
| BV-108 | scratch | Occupied Mode |  |  |  |
| BV-109 | scratch | demand limit level > 0 |  |  |  |
| BV-110 | scratch | demand limit in effect for this zone |  |  |  |
| BV-111 | scratch | Comparator 190 |  |  |  |
| BV-112 | scratch | Comparator 200 |  |  |  |
| BV-113 | scratch | Comparator 230 |  |  |  |
| BV-114 | scratch | Comparator 240 |  |  |  |
| BV-115 | scratch | unpopulated |  |  |  |
| BV-116 | scratch | unpopulated in Occupied Mode |  |  |  |
| BV-117 | scratch | unpopulated 5 min (5.3.2.9.a) |  |  |  |
| BV-118 | scratch | populated 1 min (5.3.2.9.b) |  |  |  |
| BV-119 | scratch | restore or leave Occupied Mode |  |  |  |
| BV-120 | scratch | occupancy setback active |  |  |  |
| BV-121 | scratch | override button pressed |  |  |  |
| BV-123 | scratch | override run gate |  |  |  |
| BV-124 | scratch | override timer 60 min (5.3.3) |  |  |  |

## 2. Pages
| Page | Seq band | Blocks |
|---|---|---|
| base | 10-40 | 4 |
| adjust | 50-180 | 14 |
| demand_limit | 190-280 | 10 |
| occupancy_sensor | 290-350 | 7 |
| final | 360-420 | 7 |
| override | 430-470 | 5 |

## 3. Block table
| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-100 | | |
| main | — | Input | Zone group demand-limit level (0 none, 1, 2, 3) | Output → AV-101 | | |
| main | — | Input | Local cooling setpoint adjustment offset | Output → AV-102 | | |
| main | — | Input | Local heating setpoint adjustment offset | Output → AV-103 | | |
| main | — | Input | Local single-knob setpoint adjustment offset | Output → AV-104 | | |
| main | — | Input | Window switch open (1 = open) | Output → BV-100 | | |
| main | — | Input | Occupancy sensor populated (1 = people present) | Output → BV-101 | | |
| main | — | Input | Thermostat override button pressed | Output → BV-102 | | |
| main | — | Input | Occupied heating setpoint (Default Value - 21) | Output → AV-105 | | |
| main | — | Input | Occupied cooling setpoint (Default Value - 24) | Output → AV-106 | | |
| main | — | Input | Unoccupied heating setpoint (Default Value - 16) | Output → AV-107 | | |
| main | — | Input | Unoccupied cooling setpoint (Default Value - 32) | Output → AV-108 | | |
| main | — | Input | Minimum heating/cooling setpoint separation (5.3.2.4.a) (Default Value - 0.5) | Output → AV-109 | | |
| main | — | Input | Zone has local setpoint adjustment (1 = yes, limits apply) (Default Value - 1) | Output → BV-103 | | |
| main | — | Input | Thermostat has a single setpoint adjustment (1 = yes) (Default Value - 0) | Output → BV-104 | | |
| main | — | Input | Occupied cooling setpoint limit low (5.3.2.5.b.1) (Default Value - 22) | Output → AV-110 | | |
| main | — | Input | Occupied cooling setpoint limit high (5.3.2.5.b.1) (Default Value - 27) | Output → AV-111 | | |
| main | — | Input | Occupied heating setpoint limit low (5.3.2.5.b.2) (Default Value - 18) | Output → AV-112 | | |
| main | — | Input | Occupied heating setpoint limit high (5.3.2.5.b.2) (Default Value - 22) | Output → AV-113 | | |
| main | — | Input | Zone exempt from demand-limit adjustment (1 = exempt) (Default Value - 0) | Output → BV-105 | | |
| main | — | Input | Demand limit L1 cooling setpoint increase (Default Value - 0.5) | Output → AV-114 | | |
| main | — | Input | Demand limit L2 cooling setpoint increase (Default Value - 1) | Output → AV-115 | | |
| main | — | Input | Demand limit L3 cooling setpoint increase (Default Value - 2) | Output → AV-116 | | |
| main | — | Input | Demand limit L1 heating setpoint decrease (Default Value - 0.5) | Output → AV-117 | | |
| main | — | Input | Demand limit L2 heating setpoint decrease (Default Value - 1) | Output → AV-118 | | |
| main | — | Input | Demand limit L3 heating setpoint decrease (Default Value - 2) | Output → AV-119 | | |
| main | — | Input | Window open heating setpoint (Default Value - 4) | Output → AV-120 | | |
| main | — | Input | Window open cooling setpoint (Default Value - 49) | Output → AV-121 | | |
| main | — | Input | Zone has occupancy sensor (1 = yes) (Default Value - 0) | Output → BV-106 | | |
| main | — | Input | Occupancy sensor unpopulated time before setback (Default Value - 300) | Output → AV-122 | | |
| main | — | Input | Occupancy sensor populated time before restore (Default Value - 60) | Output → AV-123 | | |
| main | — | Input | Occupancy sensor setback/setup offset (Default Value - 0.5) | Output → AV-124 | | |
| main | — | Input | Local override duration (Default Value - 60) | Output → AV-125 | | |
| base | 10 | Within | occupied setpoints active (Occ/WarmUp/CoolDown) 5.3.2.3.a | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-100 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-107 |  |  |
| base | 20 | Within | Occupied Mode | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-100 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-108 |  |  |
| base | 30 | HLL | unocc htg <= occ htg (5.3.2.4.b) | High Limit → AV-105 |  |  |
|  |  |  |  | Input → AV-107 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-126 |  |  |
| base | 40 | HLL | unocc clg >= occ clg (5.3.2.4.c) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-108 |  |  |
|  |  |  |  | Low Limit → AV-106 |  |  |
|  |  |  |  | Output → AV-127 |  |  |
| adjust | 50 | Switch | heating adj source (5.3.2.5.c) | Control → BV-104 |  |  |
|  |  |  |  | ON → AV-104 |  |  |
|  |  |  |  | OFF → AV-103 |  |  |
|  |  |  |  | Output → AV-128 |  |  |
| adjust | 60 | Switch | cooling adj source (5.3.2.5.c) | Control → BV-104 |  |  |
|  |  |  |  | ON → AV-104 |  |  |
|  |  |  |  | OFF → AV-102 |  |  |
|  |  |  |  | Output → AV-129 |  |  |
| adjust | 70 | Comparator | demand limit level > 0 | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-101 |  |  |
|  |  |  |  | Minus Input → 0.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-109 |  |  |
| adjust | 80 | And | demand limit in effect for this zone | Input 1 → BV-109 |  |  |
|  |  |  |  | Input 2 → BV-105 | ✓ |  |
|  |  |  |  | Output → BV-110 |  |  |
| adjust | 90 | Switch | freeze heating adj during demand limit (5.3.2.5.e) | Control → BV-110 |  |  |
|  |  |  |  | ON → AV-130 |  |  |
|  |  |  |  | OFF → AV-128 |  |  |
|  |  |  |  | Output → AV-130 |  |  |
| adjust | 100 | Switch | freeze cooling adj during demand limit (5.3.2.5.e) | Control → BV-110 |  |  |
|  |  |  |  | ON → AV-131 |  |  |
|  |  |  |  | OFF → AV-129 |  |  |
|  |  |  |  | Output → AV-131 |  |  |
| adjust | 110 | Addition | occ htg + adj | Input 1 → AV-105 |  |  |
|  |  |  |  | Input 2 → AV-130 |  |  |
|  |  |  |  | Output → AV-132 |  |  |
| adjust | 120 | HLL | limit occupied heating (5.3.2.5.b.2) | High Limit → AV-113 |  |  |
|  |  |  |  | Input → AV-132 |  |  |
|  |  |  |  | Low Limit → AV-112 |  |  |
|  |  |  |  | Output → AV-133 |  |  |
| adjust | 130 | Addition | occ clg + adj | Input 1 → AV-106 |  |  |
|  |  |  |  | Input 2 → AV-131 |  |  |
|  |  |  |  | Output → AV-134 |  |  |
| adjust | 140 | HLL | limit occupied cooling (5.3.2.5.b.1) | High Limit → AV-111 |  |  |
|  |  |  |  | Input → AV-134 |  |  |
|  |  |  |  | Low Limit → AV-110 |  |  |
|  |  |  |  | Output → AV-135 |  |  |
| adjust | — | Output | Occupied heating setpoint incl. local adjustment | In → AV-136 | | |
| adjust | — | Output | Occupied cooling setpoint incl. local adjustment | In → AV-137 | | |
| adjust | 150 | Switch | occupied heating active | Control → BV-103 |  |  |
|  |  |  |  | ON → AV-133 |  |  |
|  |  |  |  | OFF → AV-105 |  |  |
|  |  |  |  | Output → AV-136 |  |  |
| adjust | 160 | Switch | occupied cooling active | Control → BV-103 |  |  |
|  |  |  |  | ON → AV-135 |  |  |
|  |  |  |  | OFF → AV-106 |  |  |
|  |  |  |  | Output → AV-137 |  |  |
| adjust | 170 | Switch | scheduled heating by mode (5.3.2.3) | Control → BV-107 |  |  |
|  |  |  |  | ON → AV-136 |  |  |
|  |  |  |  | OFF → AV-126 |  |  |
|  |  |  |  | Output → AV-138 |  |  |
| adjust | 180 | Switch | scheduled cooling by mode (5.3.2.3) | Control → BV-107 |  |  |
|  |  |  |  | ON → AV-137 |  |  |
|  |  |  |  | OFF → AV-127 |  |  |
|  |  |  |  | Output → AV-139 |  |  |
| demand_limit | 190 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-101 |  |  |
|  |  |  |  | Minus Input → 2.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-111 |  |  |
| demand_limit | 200 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-101 |  |  |
|  |  |  |  | Minus Input → 1.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-112 |  |  |
| demand_limit | 210 | Switch |  | Control → BV-112 |  |  |
|  |  |  |  | ON → AV-115 |  |  |
|  |  |  |  | OFF → AV-114 |  |  |
|  |  |  |  | Output → AV-140 |  |  |
| demand_limit | 220 | Switch | cooling increase for level (5.3.2.6, not cumulative) | Control → BV-111 |  |  |
|  |  |  |  | ON → AV-116 |  |  |
|  |  |  |  | OFF → AV-140 |  |  |
|  |  |  |  | Output → AV-141 |  |  |
| demand_limit | 230 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-101 |  |  |
|  |  |  |  | Minus Input → 2.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-113 |  |  |
| demand_limit | 240 | Comparator |  | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-101 |  |  |
|  |  |  |  | Minus Input → 1.5 |  |  |
|  |  |  |  | Reset DB → 0 |  |  |
|  |  |  |  | Output → BV-114 |  |  |
| demand_limit | 250 | Switch |  | Control → BV-114 |  |  |
|  |  |  |  | ON → AV-118 |  |  |
|  |  |  |  | OFF → AV-117 |  |  |
|  |  |  |  | Output → AV-142 |  |  |
| demand_limit | 260 | Switch | heating decrease for level (5.3.2.7, not cumulative) | Control → BV-113 |  |  |
|  |  |  |  | ON → AV-119 |  |  |
|  |  |  |  | OFF → AV-142 |  |  |
|  |  |  |  | Output → AV-143 |  |  |
| demand_limit | 270 | Switch | cooling demand-limit offset | Control → BV-110 |  |  |
|  |  |  |  | ON → AV-141 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-144 |  |  |
| demand_limit | 280 | Switch | heating demand-limit offset | Control → BV-110 |  |  |
|  |  |  |  | ON → AV-143 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-145 |  |  |
| occupancy_sensor | 290 | And | unpopulated | Input 1 → BV-106 |  |  |
|  |  |  |  | Input 2 → BV-101 | ✓ |  |
|  |  |  |  | Output → BV-115 |  |  |
| occupancy_sensor | 300 | And | unpopulated in Occupied Mode | Input 1 → BV-115 |  |  |
|  |  |  |  | Input 2 → BV-108 |  |  |
|  |  |  |  | Output → BV-116 |  |  |
| occupancy_sensor | 310 | DOM | unpopulated 5 min (5.3.2.9.a) | Delay (sec) → AV-122 |  |  |
|  |  |  |  | Input → BV-116 |  |  |
|  |  |  |  | Output → BV-117 |  |  |
| occupancy_sensor | 320 | DOM | populated 1 min (5.3.2.9.b) | Delay (sec) → AV-123 |  |  |
|  |  |  |  | Input → BV-101 |  |  |
|  |  |  |  | Output → BV-118 |  |  |
| occupancy_sensor | 330 | Or | restore or leave Occupied Mode | Input 1 → BV-118 |  |  |
|  |  |  |  | Input 2 → BV-108 | ✓ |  |
|  |  |  |  | Output → BV-119 |  |  |
| occupancy_sensor | 340 | Latch | occupancy setback active | SET → BV-117 |  |  |
|  |  |  |  | RESET → BV-119 |  |  |
|  |  |  |  | Output → BV-120 |  |  |
| occupancy_sensor | 350 | Switch | occupancy offset | Control → BV-120 |  |  |
|  |  |  |  | ON → AV-124 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-146 |  |  |
| final | 360 | Subtraction | minus demand limit | Input 1 → AV-138 |  |  |
|  |  |  |  | Input 2 → AV-145 |  |  |
|  |  |  |  | Output → AV-147 |  |  |
| final | 370 | Subtraction | minus occupancy offset (added to demand limit, 5.3.2.10.d.1) | Input 1 → AV-147 |  |  |
|  |  |  |  | Input 2 → AV-146 |  |  |
|  |  |  |  | Output → AV-148 |  |  |
| final | 380 | Addition | plus demand limit and occupancy offset | Input 1 → AV-139 |  |  |
|  |  |  |  | Input 2 → AV-144 |  |  |
|  |  |  |  | Input 3 → AV-146 |  |  |
|  |  |  |  | Output → AV-149 |  |  |
| final | 390 | Switch | window open heating setpoint (5.3.2.8) | Control → BV-100 |  |  |
|  |  |  |  | ON → AV-120 |  |  |
|  |  |  |  | OFF → AV-148 |  |  |
|  |  |  |  | Output → AV-150 |  |  |
| final | — | Output | Zone cooling setpoint | In → AV-151 | | |
| final | 400 | Switch | Tclg: window open cooling setpoint (5.3.2.8) | Control → BV-100 |  |  |
|  |  |  |  | ON → AV-121 |  |  |
|  |  |  |  | OFF → AV-149 |  |  |
|  |  |  |  | Output → AV-151 |  |  |
| final | — | Output | Zone heating setpoint | In → AV-152 | | |
| final | 410 | Subtraction | Tclg - separation | Input 1 → AV-151 |  |  |
|  |  |  |  | Input 2 → AV-109 |  |  |
|  |  |  |  | Output → AV-153 |  |  |
| final | 420 | HLL | Thtg limited to Tclg - 0.5 K (5.3.2.4.a, highest priority) | High Limit → AV-153 |  |  |
|  |  |  |  | Input → AV-150 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-152 |  |  |
| override | 430 | SingleShot | override button pressed | Input → BV-102 |  |  |
|  |  |  |  | Output → BV-121 |  |  |
| override | — | Output | Local override active (call for Occupied Mode to zone group) | In → BV-122 | | |
| override | 440 | Multiplication | override seconds | Input → AV-125 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-154 |  |  |
| override | 450 | And | override run gate | Input 1 → BV-122 |  |  |
|  |  |  |  | Input 2 → BV-121 | ✓ |  |
|  |  |  |  | Output → BV-123 |  |  |
| override | 460 | DOM | override timer 60 min (5.3.3) | Delay (sec) → AV-154 |  |  |
|  |  |  |  | Input → BV-123 |  |  |
|  |  |  |  | Output → BV-124 |  |  |
| override | 470 | Latch | override latch | SET → BV-121 |  |  |
|  |  |  |  | RESET → BV-124 |  |  |
|  |  |  |  | Output → BV-122 |  |  |

## 4. Expected Live-Mode results (test script; mirrors tests/test_zones.py)
| Step | Force / condition | Expect |
|---|---|---|
| 1 | mode = 1; all adj 0 | Thtg 21, Tclg 24 |
| 2 | mode = 4/5/6 | Thtg 16, Tclg 32 |
| 3 | mode 1, adj_clg +3, adj_htg +3 | Tclg 27, Thtg 22 (limits) |
| 4 | dl_level = 2 | Tclg +1 K, Thtg -1 K |
| 5 | win_open = 1 | Thtg 4, Tclg 49 |
| 6 | has_occsens = 1, populated = 0 for 5 min in mode 1 | Tclg 24.5, Thtg 20.5; populated 1 min restores |
| 7 | ovr_btn pulse | ovr_active = 1 for 60 min |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- Comparator boundary (equality) behaviour is UNCONFIRMED; no logic here depends on exact equality except `above/below` thresholds, which are read as strictly greater/less.
- Within is inclusive (documented); used for `DAT <= Tz`, mode selection and `output is zero` tests.
- DOM delay of 86400 s (Level 3 post-exit) and 604800 s (Level 4 post-exit) is longer than any documented sample: UNCONFIRMED that the block accepts it.
- Single Shot is a one-scan pulse (documented); latch retention through power cycle UNCONFIRMED.
- Intentional one-scan-lag validator warnings: previous-value copies, state/timer feedback, rate-limiter self reads. No other lag warnings.
- Local adjustment offsets are AV inputs: persistence across restart is UNCONFIRMED.
- Defaults for Kp/Ki, Vbz-A, Vbz-P, Vmin, Vm, Varea-min, Vocc-min, RNDM are placeholders, not standard values.
- Nothing here has been run on a controller.
