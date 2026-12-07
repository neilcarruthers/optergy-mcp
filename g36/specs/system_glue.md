# Program spec: g36_sys_ahu_glue (system integration glue, AHU device)

Added by the integration step (INTEGRATION.md D10, D11); not a clause of Guideline 36 by itself. **Offline only, never imported.**

## Purpose

1. `ahu.oa100` (read by every zone's `g36_zone_vent`, 5.2.1.3.f): the AHU supplies 100 % outdoor air = OA (economizer) damper commanded >= 100 - tol and return damper <= tol (tol = 1 %, a parameter).
2. `ahu.sf_vfd`: the value to bind to the supply-fan VFD analog output. It copies `ahu.sf_speed_lim` = MIN(speed command, maximum speed) of 5.16.11.4. With any `bp_method` other than 4 the maximum speed is 100 %, so the value equals `ahu.sf_speed`; binding the AO to this one point is correct for every method.

## Point schedule (instance numbers are those of the standalone template; the system build re-numbers them)

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-100 | IN | Economizer OA damper position (commanded) | % | 0 |  |
| AV-101 | IN | Return air damper position (commanded) | % | 0 |  |
| AV-104 | IN | Supply fan speed command after airflow-tracking limit | % | 0 |  |
| AV-102 | PAR | Damper 'fully' open/closed tolerance (Default Value - 1 %) | % | 1 |  |
| AV-105 | OUT | Supply fan VFD speed command (bind to the drive AO) | % |  |  |
| BV-100 | OUT | AHU supplying 100 % outdoor air now (OA damper fully open, RA damper fully closed) |  |  |  |
| AV-103 | scratch | 100 - tolerance |  |  |  |
| BV-101 | scratch | OA damper >= 100 - tol |  |  |  |
| BV-102 | scratch | return damper <= tol |  |  |  |

## Block table

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Economizer OA damper position (commanded) | Output → AV-100 | | |
| main | — | Input | Return air damper position (commanded) | Output → AV-101 | | |
| main | — | Input | Damper 'fully' open/closed tolerance (Default Value - 1) | Output → AV-102 | | |
| main | — | Output | AHU supplying 100 % outdoor air now (OA damper fully open, RA damper fully closed) | In → BV-100 | | |
| main | 10 | Subtraction | 100 - tolerance | Input 1 → 100 |  |  |
|  |  |  |  | Input 2 → AV-102 |  |  |
|  |  |  |  | Output → AV-103 |  |  |
| main | 20 | Within | OA damper >= 100 - tol | High Limit → 1000 |  |  |
|  |  |  |  | Input → AV-100 |  |  |
|  |  |  |  | Low Limit → AV-103 |  |  |
|  |  |  |  | Output → BV-101 |  |  |
| main | 30 | Within | return damper <= tol | High Limit → AV-102 |  |  |
|  |  |  |  | Input → AV-101 |  |  |
|  |  |  |  | Low Limit → -1000 |  |  |
|  |  |  |  | Output → BV-102 |  |  |
| main | 40 | And | ahu.oa100 = OA fully open AND RA fully closed | Input 1 → BV-101 |  |  |
|  |  |  |  | Input 2 → BV-102 |  |  |
|  |  |  |  | Output → BV-100 |  |  |
| main | — | Input | Supply fan speed command after airflow-tracking limit | Output → AV-104 | | |
| main | — | Output | Supply fan VFD speed command (bind to the drive AO) | In → AV-105 | | |
| main | 50 | Transfer | VFD output = ahu.sf_speed_lim (5.16.11.4; equals ahu.sf_speed when bp_method <> 4) | Input → AV-104 |  |  |
|  |  |  |  | Output → AV-105 |  |  |
