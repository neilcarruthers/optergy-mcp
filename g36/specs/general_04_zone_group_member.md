# g36_zone_group_member  - Zone-group member contributions and optimal start time (per zone)
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.4.6.2-5.4.6.5 and Setup (p.70); 5.1.5.2 (p.41); Table 3.1.1.1 (p.4)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_zone_group_member`), 90 logic blocks, validator errors 0, warnings 20 (20 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Runs in each zone's controller. Computes the zone's flags for the group counts and the zone's required warm-up and cooldown time.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.4.6.4 | c_below = member AND Tz < unoccupied heating SP; c_sbclr = member AND Tz <= unoccupied heating SP + 1 K (release margin read from the group). |
| 5.4.6.5 | c_fzb = Tz < 4 C; c_fzclr = Tz <= 7 C (thresholds read from the group program). |
| Setup (p.70) | c_suval = member AND window closed; c_suab = valid AND Tz > unoccupied cooling SP; c_suclr = valid AND Tz >= unoccupied cooling SP - 1 K; plus Tz and SP sums for the averages. |
| 5.4.6.1.c | c_ovr = member AND local override timer running (`zone.ovr_active`). |
| 5.4.6.2 | Warm-up time = M [min/K] x (occupied heating SP - Tz)+ x F(OAT); F = clamp((occupied heating SP - OAT)/20 K, 0.5, 2). Zones with an open window report 0 (ignored). |
| 5.4.6.3 | Cooldown time = M x (Tz - occupied cooling SP)+ x clamp((OAT - occupied cooling SP)/20 K, 0.5, 2). OAT = global outdoor air temperature (5.1.5.2; informative note p.70 recommends a global OAT). |
| 5.4.6.2/.3 | Mass/capacity factor M: manual parameter (default 15 min/K) or self-tuned. Self-tuning switch (default off): at the end of warm-up/cooldown, M raised 10 % if the occupied setpoint (+/-0.2 K) was not reached, lowered 10 % if it was reached more than 15 min early; limited 2..60 min/K. |
| Table 3.1.1.1 | Default inputs for a VAV zone: occupied 21 / 24 C, unoccupied 16 / 32 C (p.4). |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-148 | IN (shared) | Setback/setup release margin beyond unoccupied setpoint (Default Value - 1 K) | K | 1 |  |
| AV-149 | IN (shared) | Freeze-protection setback: any zone below (Default Value - 4 C) | C | 4 |  |
| AV-150 | IN (shared) | Freeze-protection setback released when all zones above (Default Value - 7 C) | C | 7 |  |
| AV-257 | IN | Zone temperature | C | 21 |  |
| AV-258 | IN | Zone unoccupied heating setpoint | C | 16 | Table 3.1.1.1 VAV default |
| AV-259 | IN | Zone unoccupied cooling setpoint | C | 32 | Table 3.1.1.1 VAV default |
| AV-260 | IN | Zone occupied heating setpoint incl. local adjustment | C | 21 |  |
| AV-261 | IN | Zone occupied cooling setpoint incl. local adjustment | C | 24 |  |
| AV-262 | IN | Global outdoor air temperature (5.1.5.2) | C | 10 |  |
| BV-275 | IN (shared) | Mode flag Warm-up |  | 0 |  |
| BV-276 | IN (shared) | Mode flag Cooldown |  | 0 |  |
| BV-319 | IN | Zone window switch (1 = open) |  | 0 |  |
| BV-320 | IN | Zone local override active (timer nonzero) |  | 0 |  |
| AV-269 | PAR | Warm-up mass/capacity factor (Default Value - 15 min/K) | min/K | 15 | manual, or self-tuned when tuning switch is on |
| AV-270 | PAR | Cooldown mass/capacity factor (Default Value - 15 min/K) | min/K | 15 | manual, or self-tuned when tuning switch is on |
| AV-271 | PAR | Reference indoor-outdoor temperature difference (Default Value - 20 K) | K | 20 |  |
| AV-272 | PAR | Outdoor factor minimum (Default Value - 0.5) |  | 0.5 |  |
| AV-273 | PAR | Outdoor factor maximum (Default Value - 2.0) |  | 2.0 |  |
| AV-274 | PAR | Self-tuning step (Default Value - 10 %) | % | 10 |  |
| AV-275 | PAR | Mass factor lower limit (Default Value - 2 min/K) | min/K | 2 |  |
| AV-276 | PAR | Mass factor upper limit (Default Value - 60 min/K) | min/K | 60 |  |
| AV-277 | PAR | Reached-early margin for tuning down (Default Value - 15 min) | min | 15 |  |
| AV-278 | PAR | Setpoint reached tolerance (Default Value - 0.2 K) | K | 0.2 |  |
| BV-321 | PAR | Zone is a member of the zone group (Default Value - 1) |  | 1 |  |
| BV-339 | PAR | Self-tuning on (1) / off (0) (Default Value - 0) |  | 0 |  |
| AV-265 | OUT | Tz x member | C |  |  |
| AV-266 | OUT | Unocc heating SP x member | C |  |  |
| AV-267 | OUT | Tz x setup-valid | C |  |  |
| AV-268 | OUT | Unocc cooling SP x setup-valid | C |  |  |
| AV-289 | OUT | Required warm-up time | min |  |  |
| AV-292 | OUT | Required cooldown time | min |  |  |
| BV-322 | OUT | Below unoccupied heating SP |  |  |  |
| BV-325 | OUT | Not yet above unocc htg SP + margin |  |  |  |
| BV-327 | OUT | Below freeze-protection limit |  |  |  |
| BV-330 | OUT | Not above freeze release |  |  |  |
| BV-332 | OUT | Valid for setup (member, window closed) |  |  |  |
| BV-333 | OUT | Above unoccupied cooling SP (window closed) |  |  |  |
| BV-336 | OUT | Not yet below unocc clg SP - margin |  |  |  |
| BV-338 | OUT | Local override timer nonzero |  |  |  |
| AV-263 | scratch | uh + margin |  |  |  |
| AV-264 | scratch | uc - margin |  |  |  |
| AV-279 | scratch | oh - Tz |  |  |  |
| AV-280 | scratch | warm-up deficit |  |  |  |
| AV-281 | scratch | oh - OAT |  |  |  |
| AV-282 | scratch | (oh-OAT)/ref |  |  |  |
| AV-283 | scratch | warm-up outdoor factor |  |  |  |
| AV-284 | scratch | Tz - oc |  |  |  |
| AV-285 | scratch | cooldown excess |  |  |  |
| AV-286 | scratch | OAT - oc |  |  |  |
| AV-287 | scratch | (OAT-oc)/ref |  |  |  |
| AV-288 | scratch | cooldown outdoor factor |  |  |  |
| AV-290 | scratch | M x deficit |  |  |  |
| AV-291 | scratch | x factor |  |  |  |
| AV-293 | scratch | M x excess |  |  |  |
| AV-294 | scratch | x factor |  |  |  |
| AV-295 | scratch | oh - tol |  |  |  |
| AV-296 | scratch | oc + tol |  |  |  |
| AV-297 | scratch | wu runtime baseline | h |  |  |
| AV-298 | scratch | wu time since reached (h, total) | h |  |  |
| AV-299 | scratch | wu hours since reached |  |  |  |
| AV-300 | scratch | wu minutes since reached |  |  |  |
| AV-301 | scratch | wu step/100 |  |  |  |
| AV-302 | scratch | wu 1+step |  |  |  |
| AV-303 | scratch | wu step/100 b |  |  |  |
| AV-304 | scratch | wu 1-step |  |  |  |
| AV-305 | scratch | wu M up |  |  |  |
| AV-306 | scratch | wu M down |  |  |  |
| AV-307 | scratch | wu keep |  |  |  |
| AV-308 | scratch | wu new M |  |  |  |
| AV-309 | scratch | cd runtime baseline | h |  |  |
| AV-310 | scratch | cd time since reached (h, total) | h |  |  |
| AV-311 | scratch | cd hours since reached |  |  |  |
| AV-312 | scratch | cd minutes since reached |  |  |  |
| AV-313 | scratch | cd step/100 |  |  |  |
| AV-314 | scratch | cd 1+step |  |  |  |
| AV-315 | scratch | cd step/100 b |  |  |  |
| AV-316 | scratch | cd 1-step |  |  |  |
| AV-317 | scratch | cd M up |  |  |  |
| AV-318 | scratch | cd M down |  |  |  |
| AV-319 | scratch | cd keep |  |  |  |
| AV-320 | scratch | cd new M |  |  |  |
| BV-323 | scratch | x >= y |  |  |  |
| BV-324 | scratch | Tz < unocc htg |  |  |  |
| BV-326 | scratch | Tz <= uh + margin |  |  |  |
| BV-328 | scratch | x >= y |  |  |  |
| BV-329 | scratch | Tz < 4 |  |  |  |
| BV-331 | scratch | Tz <= 7 |  |  |  |
| BV-334 | scratch | x <= y |  |  |  |
| BV-335 | scratch | Tz > unocc clg |  |  |  |
| BV-337 | scratch | Tz >= uc - margin |  |  |  |
| BV-340 | scratch | member and window closed |  |  |  |
| BV-341 | scratch | Tz >= oh - tol |  |  |  |
| BV-342 | scratch | Tz <= oc + tol |  |  |  |
| BV-343 | scratch | wu mode previous scan |  |  |  |
| BV-344 | scratch | wu reached setpoint during mode |  |  |  |
| BV-345 | scratch | wu mode ended (tuning) |  |  |  |
| BV-346 | scratch | wu missed target -> raise M |  |  |  |
| BV-347 | scratch | x <= y |  |  |  |
| BV-348 | scratch | wu reached early |  |  |  |
| BV-349 | scratch | wu reached early -> lower M |  |  |  |
| BV-350 | scratch | wu hit now |  |  |  |
| BV-351 | scratch | wu mode idle |  |  |  |
| BV-352 | scratch | wu reached and active |  |  |  |
| BV-353 | scratch | cd mode previous scan |  |  |  |
| BV-354 | scratch | cd reached setpoint during mode |  |  |  |
| BV-355 | scratch | cd mode ended (tuning) |  |  |  |
| BV-356 | scratch | cd missed target -> raise M |  |  |  |
| BV-357 | scratch | x <= y |  |  |  |
| BV-358 | scratch | cd reached early |  |  |  |
| BV-359 | scratch | cd reached early -> lower M |  |  |  |
| BV-360 | scratch | cd hit now |  |  |  |
| BV-361 | scratch | cd mode idle |  |  |  |
| BV-362 | scratch | cd reached and active |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-900 | 90 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-257 | | |
| main | — | Input | Zone unoccupied heating setpoint | Output → AV-258 | | |
| main | — | Input | Zone unoccupied cooling setpoint | Output → AV-259 | | |
| main | — | Input | Zone occupied heating setpoint incl. local adjustment | Output → AV-260 | | |
| main | — | Input | Zone occupied cooling setpoint incl. local adjustment | Output → AV-261 | | |
| main | — | Input | Zone window switch (1 = open) | Output → BV-319 | | |
| main | — | Input | Zone local override active (timer nonzero) | Output → BV-320 | | |
| main | — | Input | Global outdoor air temperature (5.1.5.2) | Output → AV-262 | | |
| main | — | Input | Zone group warm-up | Output → BV-275 | | |
| main | — | Input | Zone group cooldown | Output → BV-276 | | |
| main | — | Input | Setback/setup release margin | Output → AV-148 | | |
| main | — | Input | Freeze setback threshold | Output → AV-149 | | |
| main | — | Input | Freeze setback release | Output → AV-150 | | |
| main | — | Input | Zone is a member of the zone group (Default Value - 1) | Output → BV-321 | | |
| main | — | Output | Below unoccupied heating SP | In → BV-322 | | |
| main | 10 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → AV-258 |  |  |
|  |  |  |  | Output → BV-323 |  |  |
| main | 20 | Transfer | Tz < unocc htg | Input → BV-323 | ✓ |  |
|  |  |  |  | Output → BV-324 |  |  |
| main | 30 | And | below flag | Input 1 → BV-321 |  |  |
|  |  |  |  | Input 2 → BV-324 |  |  |
|  |  |  |  | Output → BV-322 |  |  |
| main | — | Output | Not yet above unocc htg SP + margin | In → BV-325 | | |
| main | 40 | Addition | uh + margin | Input 1 → AV-258 |  |  |
|  |  |  |  | Input 2 → AV-148 |  |  |
|  |  |  |  | Output → AV-263 |  |  |
| main | 50 | Within | Tz <= uh + margin | High Limit → AV-263 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-326 |  |  |
| main | 60 | And | not cleared (setback) | Input 1 → BV-321 |  |  |
|  |  |  |  | Input 2 → BV-326 |  |  |
|  |  |  |  | Output → BV-325 |  |  |
| main | — | Output | Below freeze-protection limit | In → BV-327 | | |
| main | 70 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → AV-149 |  |  |
|  |  |  |  | Output → BV-328 |  |  |
| main | 80 | Transfer | Tz < 4 | Input → BV-328 | ✓ |  |
|  |  |  |  | Output → BV-329 |  |  |
| main | 90 | And | freeze flag | Input 1 → BV-321 |  |  |
|  |  |  |  | Input 2 → BV-329 |  |  |
|  |  |  |  | Output → BV-327 |  |  |
| main | — | Output | Not above freeze release | In → BV-330 | | |
| main | 100 | Within | Tz <= 7 | High Limit → AV-150 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-331 |  |  |
| main | 110 | And | freeze not cleared | Input 1 → BV-321 |  |  |
|  |  |  |  | Input 2 → BV-331 |  |  |
|  |  |  |  | Output → BV-330 |  |  |
| main | — | Output | Valid for setup (member, window closed) | In → BV-332 | | |
| main | 120 | And | setup valid | Input 1 → BV-321 |  |  |
|  |  |  |  | Input 2 → BV-319 | ✓ |  |
|  |  |  |  | Output → BV-332 |  |  |
| main | — | Output | Above unoccupied cooling SP (window closed) | In → BV-333 | | |
| main | 130 | Within | x <= y | High Limit → AV-259 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-334 |  |  |
| main | 140 | Transfer | Tz > unocc clg | Input → BV-334 | ✓ |  |
|  |  |  |  | Output → BV-335 |  |  |
| main | 150 | And | above flag | Input 1 → BV-332 |  |  |
|  |  |  |  | Input 2 → BV-335 |  |  |
|  |  |  |  | Output → BV-333 |  |  |
| main | — | Output | Not yet below unocc clg SP - margin | In → BV-336 | | |
| main | 160 | Subtraction | uc - margin | Input 1 → AV-259 |  |  |
|  |  |  |  | Input 2 → AV-148 |  |  |
|  |  |  |  | Output → AV-264 |  |  |
| main | 170 | Within | Tz >= uc - margin | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → AV-264 |  |  |
|  |  |  |  | Output → BV-337 |  |  |
| main | 180 | And | not cleared (setup) | Input 1 → BV-332 |  |  |
|  |  |  |  | Input 2 → BV-337 |  |  |
|  |  |  |  | Output → BV-336 |  |  |
| main | — | Output | Tz x member | In → AV-265 | | |
| main | 190 | Multiplication | Tz x member | Input → AV-257 |  |  |
|  |  |  |  | Multiplier → BV-321 |  |  |
|  |  |  |  | Output → AV-265 |  |  |
| main | — | Output | Unocc heating SP x member | In → AV-266 | | |
| main | 200 | Multiplication | uh x member | Input → AV-258 |  |  |
|  |  |  |  | Multiplier → BV-321 |  |  |
|  |  |  |  | Output → AV-266 |  |  |
| main | — | Output | Tz x setup-valid | In → AV-267 | | |
| main | 210 | Multiplication | Tz x setup valid | Input → AV-257 |  |  |
|  |  |  |  | Multiplier → BV-332 |  |  |
|  |  |  |  | Output → AV-267 |  |  |
| main | — | Output | Unocc cooling SP x setup-valid | In → AV-268 | | |
| main | 220 | Multiplication | uc x setup valid | Input → AV-259 |  |  |
|  |  |  |  | Multiplier → BV-332 |  |  |
|  |  |  |  | Output → AV-268 |  |  |
| main | — | Output | Local override timer nonzero | In → BV-338 | | |
| main | 230 | And | override running | Input 1 → BV-321 |  |  |
|  |  |  |  | Input 2 → BV-320 |  |  |
|  |  |  |  | Output → BV-338 |  |  |
| main | — | Input | Warm-up mass/capacity factor (Default Value - 15) | Output → AV-269 | | |
| main | — | Input | Cooldown mass/capacity factor (Default Value - 15) | Output → AV-270 | | |
| main | — | Input | Reference indoor-outdoor temperature difference (Default Value - 20) | Output → AV-271 | | |
| main | — | Input | Outdoor factor minimum (Default Value - 0.5) | Output → AV-272 | | |
| main | — | Input | Outdoor factor maximum (Default Value - 2.0) | Output → AV-273 | | |
| main | — | Input | Self-tuning on (1) / off (0) (Default Value - 0) | Output → BV-339 | | |
| main | — | Input | Self-tuning step (Default Value - 10) | Output → AV-274 | | |
| main | — | Input | Mass factor lower limit (Default Value - 2) | Output → AV-275 | | |
| main | — | Input | Mass factor upper limit (Default Value - 60) | Output → AV-276 | | |
| main | — | Input | Reached-early margin for tuning down (Default Value - 15) | Output → AV-277 | | |
| main | — | Input | Setpoint reached tolerance (Default Value - 0.2) | Output → AV-278 | | |
| main | 240 | Subtraction | oh - Tz | Input 1 → AV-260 |  |  |
|  |  |  |  | Input 2 → AV-257 |  |  |
|  |  |  |  | Output → AV-279 |  |  |
| main | 250 | HLL | warm-up deficit | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-279 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-280 |  |  |
| main | 260 | Subtraction | oh - OAT | Input 1 → AV-260 |  |  |
|  |  |  |  | Input 2 → AV-262 |  |  |
|  |  |  |  | Output → AV-281 |  |  |
| main | 270 | Division | (oh-OAT)/ref | Input → AV-281 |  |  |
|  |  |  |  | Divisor → AV-271 |  |  |
|  |  |  |  | Output → AV-282 |  |  |
| main | 280 | HLL | warm-up outdoor factor | High Limit → AV-273 |  |  |
|  |  |  |  | Input → AV-282 |  |  |
|  |  |  |  | Low Limit → AV-272 |  |  |
|  |  |  |  | Output → AV-283 |  |  |
| main | 290 | Subtraction | Tz - oc | Input 1 → AV-257 |  |  |
|  |  |  |  | Input 2 → AV-261 |  |  |
|  |  |  |  | Output → AV-284 |  |  |
| main | 300 | HLL | cooldown excess | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-284 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-285 |  |  |
| main | 310 | Subtraction | OAT - oc | Input 1 → AV-262 |  |  |
|  |  |  |  | Input 2 → AV-261 |  |  |
|  |  |  |  | Output → AV-286 |  |  |
| main | 320 | Division | (OAT-oc)/ref | Input → AV-286 |  |  |
|  |  |  |  | Divisor → AV-271 |  |  |
|  |  |  |  | Output → AV-287 |  |  |
| main | 330 | HLL | cooldown outdoor factor | High Limit → AV-273 |  |  |
|  |  |  |  | Input → AV-287 |  |  |
|  |  |  |  | Low Limit → AV-272 |  |  |
|  |  |  |  | Output → AV-288 |  |  |
| main | 340 | And | member and window closed | Input 1 → BV-321 |  |  |
|  |  |  |  | Input 2 → BV-319 | ✓ |  |
|  |  |  |  | Output → BV-340 |  |  |
| main | — | Output | Required warm-up time | In → AV-289 | | |
| main | 350 | Multiplication | M x deficit | Input → AV-269 |  |  |
|  |  |  |  | Multiplier → AV-280 |  |  |
|  |  |  |  | Output → AV-290 |  |  |
| main | 360 | Multiplication | x factor | Input → AV-290 |  |  |
|  |  |  |  | Multiplier → AV-283 |  |  |
|  |  |  |  | Output → AV-291 |  |  |
| main | 370 | Multiplication | warm-up time | Input → AV-291 |  |  |
|  |  |  |  | Multiplier → BV-340 |  |  |
|  |  |  |  | Output → AV-289 |  |  |
| main | — | Output | Required cooldown time | In → AV-292 | | |
| main | 380 | Multiplication | M x excess | Input → AV-270 |  |  |
|  |  |  |  | Multiplier → AV-285 |  |  |
|  |  |  |  | Output → AV-293 |  |  |
| main | 390 | Multiplication | x factor | Input → AV-293 |  |  |
|  |  |  |  | Multiplier → AV-288 |  |  |
|  |  |  |  | Output → AV-294 |  |  |
| main | 400 | Multiplication | cooldown time | Input → AV-294 |  |  |
|  |  |  |  | Multiplier → BV-340 |  |  |
|  |  |  |  | Output → AV-292 |  |  |
| main | 410 | Subtraction | oh - tol | Input 1 → AV-260 |  |  |
|  |  |  |  | Input 2 → AV-278 |  |  |
|  |  |  |  | Output → AV-295 |  |  |
| main | 420 | Within | Tz >= oh - tol | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → AV-295 |  |  |
|  |  |  |  | Output → BV-341 |  |  |
| main | 430 | Addition | oc + tol | Input 1 → AV-261 |  |  |
|  |  |  |  | Input 2 → AV-278 |  |  |
|  |  |  |  | Output → AV-296 |  |  |
| main | 440 | Within | Tz <= oc + tol | High Limit → AV-296 |  |  |
|  |  |  |  | Input → AV-257 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-342 |  |  |
| main | 450 | And | wu mode ended (tuning) | Input 1 → BV-343 |  |  |
|  |  |  |  | Input 2 → BV-275 | ✓ |  |
|  |  |  |  | Input 3 → BV-339 |  |  |
|  |  |  |  | Output → BV-345 |  |  |
| main | 460 | Subtraction | wu hours since reached | Input 1 → AV-298 |  |  |
|  |  |  |  | Input 2 → AV-297 |  |  |
|  |  |  |  | Output → AV-299 |  |  |
| main | 470 | Multiplication | wu minutes since reached | Input → AV-299 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-300 |  |  |
| main | 480 | And | wu missed target -> raise M | Input 1 → BV-345 |  |  |
|  |  |  |  | Input 2 → BV-344 | ✓ |  |
|  |  |  |  | Output → BV-346 |  |  |
| main | 490 | Within | x <= y | High Limit → AV-277 |  |  |
|  |  |  |  | Input → AV-300 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-347 |  |  |
| main | 500 | Transfer | wu reached early | Input → BV-347 | ✓ |  |
|  |  |  |  | Output → BV-348 |  |  |
| main | 510 | And | wu reached early -> lower M | Input 1 → BV-345 |  |  |
|  |  |  |  | Input 2 → BV-344 |  |  |
|  |  |  |  | Input 3 → BV-348 |  |  |
|  |  |  |  | Output → BV-349 |  |  |
| main | 520 | Division | wu step/100 | Input → AV-274 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-301 |  |  |
| main | 530 | Addition | wu 1+step | Input 1 → 1 |  |  |
|  |  |  |  | Input 2 → AV-301 |  |  |
|  |  |  |  | Output → AV-302 |  |  |
| main | 540 | Division | wu step/100 b | Input → AV-274 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-303 |  |  |
| main | 550 | Subtraction | wu 1-step | Input 1 → 1 |  |  |
|  |  |  |  | Input 2 → AV-303 |  |  |
|  |  |  |  | Output → AV-304 |  |  |
| main | 560 | Multiplication | wu M up | Input → AV-269 |  |  |
|  |  |  |  | Multiplier → AV-302 |  |  |
|  |  |  |  | Output → AV-305 |  |  |
| main | 570 | Multiplication | wu M down | Input → AV-269 |  |  |
|  |  |  |  | Multiplier → AV-304 |  |  |
|  |  |  |  | Output → AV-306 |  |  |
| main | 580 | Switch | wu keep | Control → BV-349 |  |  |
|  |  |  |  | ON → AV-306 |  |  |
|  |  |  |  | OFF → AV-269 |  |  |
|  |  |  |  | Output → AV-307 |  |  |
| main | 590 | Switch | wu new M | Control → BV-346 |  |  |
|  |  |  |  | ON → AV-305 |  |  |
|  |  |  |  | OFF → AV-307 |  |  |
|  |  |  |  | Output → AV-308 |  |  |
| main | 600 | HLL | wu M clamped | High Limit → AV-276 |  |  |
|  |  |  |  | Input → AV-308 |  |  |
|  |  |  |  | Low Limit → AV-275 |  |  |
|  |  |  |  | Output → AV-269 |  |  |
| main | 610 | And | wu hit now | Input 1 → BV-275 |  |  |
|  |  |  |  | Input 2 → BV-341 |  |  |
|  |  |  |  | Output → BV-350 |  |  |
| main | 620 | And | wu mode idle | Input 1 → BV-275 | ✓ |  |
|  |  |  |  | Input 2 → BV-343 | ✓ |  |
|  |  |  |  | Output → BV-351 |  |  |
| main | 630 | Latch | wu reached latch | SET → BV-350 |  |  |
|  |  |  |  | RESET → BV-351 |  |  |
|  |  |  |  | Output → BV-344 |  |  |
| main | 640 | And | wu reached and active | Input 1 → BV-275 |  |  |
|  |  |  |  | Input 2 → BV-344 |  |  |
|  |  |  |  | Output → BV-352 |  |  |
| main | 650 | Runtime | wu time since reached (h) | Input → BV-352 |  |  |
|  |  |  |  | Output → AV-298 |  |  |
| main | 660 | Switch | wu baseline follows until reached | Control → BV-344 |  |  |
|  |  |  |  | ON → AV-297 |  |  |
|  |  |  |  | OFF → AV-298 |  |  |
|  |  |  |  | Output → AV-297 |  |  |
| main | 670 | Transfer | wu store previous (last) | Input → BV-275 |  |  |
|  |  |  |  | Output → BV-343 |  |  |
| main | 680 | And | cd mode ended (tuning) | Input 1 → BV-353 |  |  |
|  |  |  |  | Input 2 → BV-276 | ✓ |  |
|  |  |  |  | Input 3 → BV-339 |  |  |
|  |  |  |  | Output → BV-355 |  |  |
| main | 690 | Subtraction | cd hours since reached | Input 1 → AV-310 |  |  |
|  |  |  |  | Input 2 → AV-309 |  |  |
|  |  |  |  | Output → AV-311 |  |  |
| main | 700 | Multiplication | cd minutes since reached | Input → AV-311 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-312 |  |  |
| main | 710 | And | cd missed target -> raise M | Input 1 → BV-355 |  |  |
|  |  |  |  | Input 2 → BV-354 | ✓ |  |
|  |  |  |  | Output → BV-356 |  |  |
| main | 720 | Within | x <= y | High Limit → AV-277 |  |  |
|  |  |  |  | Input → AV-312 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-357 |  |  |
| main | 730 | Transfer | cd reached early | Input → BV-357 | ✓ |  |
|  |  |  |  | Output → BV-358 |  |  |
| main | 740 | And | cd reached early -> lower M | Input 1 → BV-355 |  |  |
|  |  |  |  | Input 2 → BV-354 |  |  |
|  |  |  |  | Input 3 → BV-358 |  |  |
|  |  |  |  | Output → BV-359 |  |  |
| main | 750 | Division | cd step/100 | Input → AV-274 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-313 |  |  |
| main | 760 | Addition | cd 1+step | Input 1 → 1 |  |  |
|  |  |  |  | Input 2 → AV-313 |  |  |
|  |  |  |  | Output → AV-314 |  |  |
| main | 770 | Division | cd step/100 b | Input → AV-274 |  |  |
|  |  |  |  | Divisor → 100 |  |  |
|  |  |  |  | Output → AV-315 |  |  |
| main | 780 | Subtraction | cd 1-step | Input 1 → 1 |  |  |
|  |  |  |  | Input 2 → AV-315 |  |  |
|  |  |  |  | Output → AV-316 |  |  |
| main | 790 | Multiplication | cd M up | Input → AV-270 |  |  |
|  |  |  |  | Multiplier → AV-314 |  |  |
|  |  |  |  | Output → AV-317 |  |  |
| main | 800 | Multiplication | cd M down | Input → AV-270 |  |  |
|  |  |  |  | Multiplier → AV-316 |  |  |
|  |  |  |  | Output → AV-318 |  |  |
| main | 810 | Switch | cd keep | Control → BV-359 |  |  |
|  |  |  |  | ON → AV-318 |  |  |
|  |  |  |  | OFF → AV-270 |  |  |
|  |  |  |  | Output → AV-319 |  |  |
| main | 820 | Switch | cd new M | Control → BV-356 |  |  |
|  |  |  |  | ON → AV-317 |  |  |
|  |  |  |  | OFF → AV-319 |  |  |
|  |  |  |  | Output → AV-320 |  |  |
| main | 830 | HLL | cd M clamped | High Limit → AV-276 |  |  |
|  |  |  |  | Input → AV-320 |  |  |
|  |  |  |  | Low Limit → AV-275 |  |  |
|  |  |  |  | Output → AV-270 |  |  |
| main | 840 | And | cd hit now | Input 1 → BV-276 |  |  |
|  |  |  |  | Input 2 → BV-342 |  |  |
|  |  |  |  | Output → BV-360 |  |  |
| main | 850 | And | cd mode idle | Input 1 → BV-276 | ✓ |  |
|  |  |  |  | Input 2 → BV-353 | ✓ |  |
|  |  |  |  | Output → BV-361 |  |  |
| main | 860 | Latch | cd reached latch | SET → BV-360 |  |  |
|  |  |  |  | RESET → BV-361 |  |  |
|  |  |  |  | Output → BV-354 |  |  |
| main | 870 | And | cd reached and active | Input 1 → BV-276 |  |  |
|  |  |  |  | Input 2 → BV-354 |  |  |
|  |  |  |  | Output → BV-362 |  |  |
| main | 880 | Runtime | cd time since reached (h) | Input → BV-362 |  |  |
|  |  |  |  | Output → AV-310 |  |  |
| main | 890 | Switch | cd baseline follows until reached | Control → BV-354 |  |  |
|  |  |  |  | ON → AV-309 |  |  |
|  |  |  |  | OFF → AV-310 |  |  |
|  |  |  |  | Output → AV-309 |  |  |
| main | 900 | Transfer | cd store previous (last) | Input → BV-276 |  |  |
|  |  |  |  | Output → BV-353 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | Tz 15, occupied heating 21, OAT -10 | wu_min = 15 x 6 x 1.55 = 139.5 min |
| 2 | window open | wu_min = 0, c_suval = 0 |
| 3 | tune on, warm-up ends with Tz < target | m_wu x 1.1 |
| 4 | reached 20 min before the end | m_wu x 0.9 |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. The standard states WHAT the time is based on (setpoint, Tz, OAT, mass factor) and the 3 h limit, not an equation, a default mass factor or a tuning algorithm. The model and tuning rule here are this library's own choices and are not G36 defaults.
- 2. Needs from the zones area: `zone.un_htg`, `zone.un_clg` (unoccupied setpoints; the zones area keeps them as non-shared parameters).
- 3. Self-tuning writes its own parameter (m_wu / m_cd); persistence across power cycle UNCONFIRMED.
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
