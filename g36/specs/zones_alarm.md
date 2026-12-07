# g36_zone_alarm  - Zone temperature alarms and time-based suppression
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one program instance per zone (VAV box)
Source SOO: ASHRAE Guideline 36-2021 5.3.6.1.a-c (p.68); 5.3.2.8 alarm (p.66); 5.1.20.1 (p.56-57); 5.1.12.1-.5 (p.42-43); 5.1.19.5 (p.56)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not run on a controller
Program file: tools/prog_zones.py (`g36_zone_alarm`), 115 logic blocks, validator errors 0, warnings 16 (all intentional one-scan lags, see section 5)

## 0. Logic steps with clause numbers
| Clause | Logic step |
|---|---|
| 5.1.20.1 | Detect any change of Tclg or Thtg (>= chg_tol); sample Tz at that instant; suppression minutes = rate x |Tz - new setpoint|, capped; a further change restarts it. Power-up is ignored for 5 s. |
| 5.1.20.1.a | Alarm suppression: 18 min per K, max 120 min (sup_alm_clg / sup_alm_htg). |
| 5.1.20.1.b/c | Request suppression: 9 min per K, max 30 min (sup_req_clg / sup_req_htg), exported for the zone-request program. |
| 5.3.6.1.a.1 | High alarm Level 4: Tz > Tclg + 2 K for 600 s. |
| 5.3.6.1.a.2 | High alarm Level 3: Tz > Tclg + 3 K for 600 s. |
| 5.3.6.1.b.1 | Low alarm Level 4: Tz < Thtg - 2 K for 600 s. |
| 5.3.6.1.b.2 | Low alarm Level 3: Tz < Thtg - 3 K for 600 s. |
| 5.3.6.1.c.1 | Announcement suppressed while the matching 5.1.20.1.a suppression is active. |
| 5.3.6.1.c.2 | Suppressed while the zone group is in Warm-up or Cool-down (mode 2 or 3); NOT suppressed in Setback, Setup or Unoccupied. |
| 5.1.19.5.a/b/c | High-temperature alarms also suppressed when chw.system_ok = 0; low-temperature when hw.system_ok = 0; all when ahu.system_ok = 0. |
| 5.1.12.2 | zone.maint = 1 suppresses every alarm of this zone (daily Level 3 reminder not implemented). |
| 5.1.12.3 | Exit hysteresis: DOB 5 s; analog exit hysteresis = exit_pct percent of the deviation (default 0). |
| 5.1.12.4 | Levels 3 and 4 are non-latching: no latch. |
| 5.1.12.5 | Post-exit suppression: Level 3 1440 min, Level 4 10080 min (DOM on the exit pulse). |
| 5.3.2.8 | Window open while the zone group mode is not Occupied: Level 4 alarm (no entry delay, exit 5 s, post-exit 7 days). |

## 1. Point schedule
Instance numbers are allocated by the offline registry (`build_all(av_base, bv_base)`); `IN (shared)` / `OUT (shared)` rows share one instance across the zones programs. Keys (interfaces/zones.md) are the cross-area contract, instance numbers are assigned at integration. Defaults are the standard's values with the printed-page citation in the clause column of section 0, except rows noted DESIGNER VALUE / placeholder.
| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-100 | IN (shared) | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 1 | from the zone-group mode logic (5.4.6); same value for every zone of the group |
| AV-151 | IN (shared) | Zone cooling setpoint | C | 24 |  |
| AV-152 | IN (shared) | Zone heating setpoint | C | 21 |  |
| AV-155 | IN (shared) | Zone temperature | C | 22 |  |
| BV-100 | IN (shared) | Window switch open (1 = open) |  | 0 |  |
| BV-139 | IN | Air-side SystemOK (AHU serving this zone) |  | 1 |  |
| BV-140 | IN | Cooling-water SystemOK |  | 1 |  |
| BV-141 | IN | Heating-water SystemOK |  | 1 |  |
| BV-142 | IN | Terminal unit (VAV box) SystemOK (5.1.19) |  | 1 | source of this room in the 5.1.19.1 hierarchy; produced by the VAV area (SystemOK of the box) |
| BV-143 | IN | VAV box in alarm (suppresses all alarms of this zone only, 5.1.19.6 example) |  | 0 | produced by the VAV area (in_alarm) |
| BV-144 | IN | Zone terminal unit in maintenance mode (1 = yes) |  | 0 |  |
| AV-186 | PAR | Zone temperature alarm delay (5.3.6.1) (Default Value - 600 s) | s | 600 |  |
| AV-187 | PAR | Level 4 deviation from setpoint (Default Value - 2 K) | K | 2 |  |
| AV-188 | PAR | Level 3 deviation from setpoint (Default Value - 3 K) | K | 3 |  |
| AV-189 | PAR | Alarm exit time hysteresis (5.1.12.3.a) (Default Value - 5 s) | s | 5 |  |
| AV-190 | PAR | Analog alarm exit hysteresis, percent of deviation (5.1.12.3.b) (Default Value - 0 %) | % | 0 |  |
| AV-191 | PAR | Level 3 post-exit suppression (5.1.12.5.c) (Default Value - 1440 min) | min | 1440 |  |
| AV-192 | PAR | Level 4 post-exit suppression (5.1.12.5.d) (Default Value - 10080 min) | min | 10080 |  |
| AV-193 | PAR | Alarm suppression after setpoint change (5.1.20.1.a) (Default Value - 18 min/K) | min/K | 18 |  |
| AV-194 | PAR | Alarm suppression cap (5.1.20.1.a) (Default Value - 120 min) | min | 120 |  |
| AV-195 | PAR | Request suppression after setpoint change (5.1.20.1.b,c) (Default Value - 9 min/K) | min/K | 9 |  |
| AV-196 | PAR | Request suppression cap (5.1.20.1.b,c) (Default Value - 30 min) | min | 30 |  |
| AV-197 | PAR | Setpoint change detection threshold (Default Value - 0.01 K) | K | 0.01 |  |
| BV-162 | OUT | Cooling request suppression active (5.1.20.1.b) |  |  |  |
| BV-163 | OUT | Heating request suppression active (5.1.20.1.c) |  |  |  |
| BV-164 | OUT | Cooling-setpoint alarm suppression active (5.1.20.1.a) |  |  |  |
| BV-165 | OUT | Heating-setpoint alarm suppression active (5.1.20.1.a) |  |  |  |
| BV-183 | OUT | Zone high temperature alarm L4 (Level 4) |  |  |  |
| BV-192 | OUT | Zone high temperature alarm L3 (Level 3) |  |  |  |
| BV-201 | OUT | Zone low temperature alarm L4 (Level 4) |  |  |  |
| BV-210 | OUT | Zone low temperature alarm L3 (Level 3) |  |  |  |
| BV-219 | OUT | Window open outside occupied mode (Level 4) |  |  |  |
| AV-198 | scratch | clg previous setpoint | C |  |  |
| AV-199 | scratch | clg sp - previous |  |  |  |
| AV-200 | scratch | Multiplication 30 |  |  |  |
| AV-201 | scratch | clg zone temp at change | C |  |  |
| AV-202 | scratch | Subtraction 70 |  |  |  |
| AV-203 | scratch | Multiplication 80 |  |  |  |
| AV-204 | scratch | clg |Tz@change - new sp| |  |  |  |
| AV-205 | scratch | htg previous setpoint | C |  |  |
| AV-206 | scratch | htg sp - previous |  |  |  |
| AV-207 | scratch | Multiplication 110 |  |  |  |
| AV-208 | scratch | htg zone temp at change | C |  |  |
| AV-209 | scratch | Subtraction 150 |  |  |  |
| AV-210 | scratch | Multiplication 160 |  |  |  |
| AV-211 | scratch | htg |Tz@change - new sp| |  |  |  |
| AV-212 | scratch | Multiplication 180 |  |  |  |
| AV-213 | scratch | alm_clg suppression minutes |  |  |  |
| AV-214 | scratch | alm_clg suppression seconds |  |  |  |
| AV-215 | scratch | Multiplication 240 |  |  |  |
| AV-216 | scratch | alm_htg suppression minutes |  |  |  |
| AV-217 | scratch | alm_htg suppression seconds |  |  |  |
| AV-218 | scratch | Multiplication 300 |  |  |  |
| AV-219 | scratch | req_clg suppression minutes |  |  |  |
| AV-220 | scratch | req_clg suppression seconds |  |  |  |
| AV-221 | scratch | Multiplication 360 |  |  |  |
| AV-222 | scratch | req_htg suppression minutes |  |  |  |
| AV-223 | scratch | req_htg suppression seconds |  |  |  |
| AV-224 | scratch | L3 post-exit s |  |  |  |
| AV-225 | scratch | L4 post-exit s |  |  |  |
| AV-226 | scratch | hi4 threshold Tclg + dev |  |  |  |
| AV-227 | scratch | Multiplication 580 |  |  |  |
| AV-228 | scratch | hi4 exit hysteresis K |  |  |  |
| AV-229 | scratch | hi3 threshold Tclg + dev |  |  |  |
| AV-230 | scratch | Multiplication 690 |  |  |  |
| AV-231 | scratch | hi3 exit hysteresis K |  |  |  |
| AV-232 | scratch | lo4 threshold Thtg - dev |  |  |  |
| AV-233 | scratch | Multiplication 800 |  |  |  |
| AV-234 | scratch | lo4 exit hysteresis K |  |  |  |
| AV-235 | scratch | lo3 threshold Thtg - dev |  |  |  |
| AV-236 | scratch | Multiplication 910 |  |  |  |
| AV-237 | scratch | lo3 exit hysteresis K |  |  |  |
| BV-145 | scratch | startup guard: ignore power-up as a setpoint change |  |  |  |
| BV-146 | scratch | clg sp unchanged |  |  |  |
| BV-147 | scratch | clg setpoint changed (pulse) |  |  |  |
| BV-148 | scratch | htg sp unchanged |  |  |  |
| BV-149 | scratch | htg setpoint changed (pulse) |  |  |  |
| BV-150 | scratch | alm_clg suppression active |  |  |  |
| BV-151 | scratch | And 210 |  |  |  |
| BV-152 | scratch | alm_clg suppression timer |  |  |  |
| BV-153 | scratch | alm_htg suppression active |  |  |  |
| BV-154 | scratch | And 270 |  |  |  |
| BV-155 | scratch | alm_htg suppression timer |  |  |  |
| BV-156 | scratch | req_clg suppression active |  |  |  |
| BV-157 | scratch | And 330 |  |  |  |
| BV-158 | scratch | req_clg suppression timer |  |  |  |
| BV-159 | scratch | req_htg suppression active |  |  |  |
| BV-160 | scratch | And 390 |  |  |  |
| BV-161 | scratch | req_htg suppression timer |  |  |  |
| BV-166 | scratch | Zone Group in Warm-up or Cool-down (5.3.6.1.c.2) |  |  |  |
| BV-167 | scratch | terminal unit OK and not in alarm |  |  |  |
| BV-168 | scratch | hs_air-side not OK -> suppress all |  |  |  |
| BV-169 | scratch | hs_suppress high-temperature alarms |  |  |  |
| BV-170 | scratch | hs_suppress low-temperature alarms |  |  |  |
| BV-171 | scratch | any setpoint change (cooling or heating) delays zone temperature alarms (5.3.6.1.c.1, 5.1.20.1) |  |  |  |
| BV-172 | scratch | suppress high-temp alarms (5.3.6.1.c, 5.1.19.5.a/c, 5.1.12.2) |  |  |  |
| BV-173 | scratch | suppress low-temp alarms (5.3.6.1.c, 5.1.19.5.b/c, 5.1.12.2) |  |  |  |
| BV-174 | scratch | suppress window alarm (5.1.19.5.c, 5.1.12.2) |  |  |  |
| BV-175 | scratch | hi4 Tz above threshold |  |  |  |
| BV-176 | scratch | hi4 entry delay |  |  |  |
| BV-177 | scratch | hi4 exit hysteresis (5.1.12.3.a) |  |  |  |
| BV-178 | scratch | Zone high temperature alarm L4 previous state |  |  |  |
| BV-179 | scratch | hi4 alarm exit pulse |  |  |  |
| BV-180 | scratch | Zone high temperature alarm L4 post-exit suppression active |  |  |  |
| BV-181 | scratch | hi4 ps timer gate |  |  |  |
| BV-182 | scratch | hi4 post-exit timer (5.1.12.5) |  |  |  |
| BV-184 | scratch | hi3 Tz above threshold |  |  |  |
| BV-185 | scratch | hi3 entry delay |  |  |  |
| BV-186 | scratch | hi3 exit hysteresis (5.1.12.3.a) |  |  |  |
| BV-187 | scratch | Zone high temperature alarm L3 previous state |  |  |  |
| BV-188 | scratch | hi3 alarm exit pulse |  |  |  |
| BV-189 | scratch | Zone high temperature alarm L3 post-exit suppression active |  |  |  |
| BV-190 | scratch | hi3 ps timer gate |  |  |  |
| BV-191 | scratch | hi3 post-exit timer (5.1.12.5) |  |  |  |
| BV-193 | scratch | lo4 Tz below threshold |  |  |  |
| BV-194 | scratch | lo4 entry delay |  |  |  |
| BV-195 | scratch | lo4 exit hysteresis (5.1.12.3.a) |  |  |  |
| BV-196 | scratch | Zone low temperature alarm L4 previous state |  |  |  |
| BV-197 | scratch | lo4 alarm exit pulse |  |  |  |
| BV-198 | scratch | Zone low temperature alarm L4 post-exit suppression active |  |  |  |
| BV-199 | scratch | lo4 ps timer gate |  |  |  |
| BV-200 | scratch | lo4 post-exit timer (5.1.12.5) |  |  |  |
| BV-202 | scratch | lo3 Tz below threshold |  |  |  |
| BV-203 | scratch | lo3 entry delay |  |  |  |
| BV-204 | scratch | lo3 exit hysteresis (5.1.12.3.a) |  |  |  |
| BV-205 | scratch | Zone low temperature alarm L3 previous state |  |  |  |
| BV-206 | scratch | lo3 alarm exit pulse |  |  |  |
| BV-207 | scratch | Zone low temperature alarm L3 post-exit suppression active |  |  |  |
| BV-208 | scratch | lo3 ps timer gate |  |  |  |
| BV-209 | scratch | lo3 post-exit timer (5.1.12.5) |  |  |  |
| BV-211 | scratch | Occupied Mode |  |  |  |
| BV-212 | scratch | window open outside Occupied Mode (5.3.2.8) |  |  |  |
| BV-213 | scratch | win exit hysteresis (5.1.12.3.a) |  |  |  |
| BV-214 | scratch | Window open outside occupied mode previous state |  |  |  |
| BV-215 | scratch | win alarm exit pulse |  |  |  |
| BV-216 | scratch | Window open outside occupied mode post-exit suppression active |  |  |  |
| BV-217 | scratch | win ps timer gate |  |  |  |
| BV-218 | scratch | win post-exit timer (5.1.12.5) |  |  |  |

## 2. Pages
| Page | Seq band | Blocks |
|---|---|---|
| suppression | 10-560 | 56 |
| temperature_alarms | 570-1000 | 44 |
| window_alarm | 1010-1150 | 15 |

## 3. Block table
| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone temperature | Output → AV-155 | | |
| main | — | Input | Zone cooling setpoint | Output → AV-151 | | |
| main | — | Input | Zone heating setpoint | Output → AV-152 | | |
| main | — | Input | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-100 | | |
| main | — | Input | Window switch open (1 = open) | Output → BV-100 | | |
| main | — | Input | Air-side SystemOK (AHU serving this zone) | Output → BV-139 | | |
| main | — | Input | Cooling-water SystemOK | Output → BV-140 | | |
| main | — | Input | Heating-water SystemOK | Output → BV-141 | | |
| main | — | Input | Terminal unit (VAV box) SystemOK (5.1.19) | Output → BV-142 | | |
| main | — | Input | VAV box in alarm (suppresses all alarms of this zone only, 5.1.19.6 example) | Output → BV-143 | | |
| main | — | Input | Zone terminal unit in maintenance mode (1 = yes) | Output → BV-144 | | |
| main | — | Input | Zone temperature alarm delay (5.3.6.1) (Default Value - 600) | Output → AV-186 | | |
| main | — | Input | Level 4 deviation from setpoint (Default Value - 2) | Output → AV-187 | | |
| main | — | Input | Level 3 deviation from setpoint (Default Value - 3) | Output → AV-188 | | |
| main | — | Input | Alarm exit time hysteresis (5.1.12.3.a) (Default Value - 5) | Output → AV-189 | | |
| main | — | Input | Analog alarm exit hysteresis, percent of deviation (5.1.12.3.b) (Default Value - 0) | Output → AV-190 | | |
| main | — | Input | Level 3 post-exit suppression (5.1.12.5.c) (Default Value - 1440) | Output → AV-191 | | |
| main | — | Input | Level 4 post-exit suppression (5.1.12.5.d) (Default Value - 10080) | Output → AV-192 | | |
| main | — | Input | Alarm suppression after setpoint change (5.1.20.1.a) (Default Value - 18) | Output → AV-193 | | |
| main | — | Input | Alarm suppression cap (5.1.20.1.a) (Default Value - 120) | Output → AV-194 | | |
| main | — | Input | Request suppression after setpoint change (5.1.20.1.b,c) (Default Value - 9) | Output → AV-195 | | |
| main | — | Input | Request suppression cap (5.1.20.1.b,c) (Default Value - 30) | Output → AV-196 | | |
| main | — | Input | Setpoint change detection threshold (Default Value - 0.01) | Output → AV-197 | | |
| suppression | 10 | DOM | startup guard: ignore power-up as a setpoint change | Delay (sec) → 5 |  |  |
|  |  |  |  | Input → 1 |  |  |
|  |  |  |  | Output → BV-145 |  |  |
| suppression | 20 | Subtraction | clg sp - previous | Input 1 → AV-151 |  |  |
|  |  |  |  | Input 2 → AV-198 |  |  |
|  |  |  |  | Output → AV-199 |  |  |
| suppression | 30 | Multiplication |  | Input → AV-197 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-200 |  |  |
| suppression | 40 | Within | clg sp unchanged | High Limit → AV-197 |  |  |
|  |  |  |  | Input → AV-199 |  |  |
|  |  |  |  | Low Limit → AV-200 |  |  |
|  |  |  |  | Output → BV-146 |  |  |
| suppression | 50 | And | clg setpoint changed (pulse) | Input 1 → BV-146 | ✓ |  |
|  |  |  |  | Input 2 → BV-145 |  |  |
|  |  |  |  | Output → BV-147 |  |  |
| suppression | 60 | Switch | clg sample zone temp at change | Control → BV-147 |  |  |
|  |  |  |  | ON → AV-155 |  |  |
|  |  |  |  | OFF → AV-201 |  |  |
|  |  |  |  | Output → AV-201 |  |  |
| suppression | 70 | Subtraction |  | Input 1 → AV-201 |  |  |
|  |  |  |  | Input 2 → AV-151 |  |  |
|  |  |  |  | Output → AV-202 |  |  |
| suppression | 80 | Multiplication |  | Input → AV-202 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-203 |  |  |
| suppression | 90 | HLL | clg |Tz@change - new sp| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-202 |  |  |
|  |  |  |  | Low Limit → AV-203 |  |  |
|  |  |  |  | Output → AV-204 |  |  |
| suppression | 100 | Subtraction | htg sp - previous | Input 1 → AV-152 |  |  |
|  |  |  |  | Input 2 → AV-205 |  |  |
|  |  |  |  | Output → AV-206 |  |  |
| suppression | 110 | Multiplication |  | Input → AV-197 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-207 |  |  |
| suppression | 120 | Within | htg sp unchanged | High Limit → AV-197 |  |  |
|  |  |  |  | Input → AV-206 |  |  |
|  |  |  |  | Low Limit → AV-207 |  |  |
|  |  |  |  | Output → BV-148 |  |  |
| suppression | 130 | And | htg setpoint changed (pulse) | Input 1 → BV-148 | ✓ |  |
|  |  |  |  | Input 2 → BV-145 |  |  |
|  |  |  |  | Output → BV-149 |  |  |
| suppression | 140 | Switch | htg sample zone temp at change | Control → BV-149 |  |  |
|  |  |  |  | ON → AV-155 |  |  |
|  |  |  |  | OFF → AV-208 |  |  |
|  |  |  |  | Output → AV-208 |  |  |
| suppression | 150 | Subtraction |  | Input 1 → AV-208 |  |  |
|  |  |  |  | Input 2 → AV-152 |  |  |
|  |  |  |  | Output → AV-209 |  |  |
| suppression | 160 | Multiplication |  | Input → AV-209 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-210 |  |  |
| suppression | 170 | HLL | htg |Tz@change - new sp| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-209 |  |  |
|  |  |  |  | Low Limit → AV-210 |  |  |
|  |  |  |  | Output → AV-211 |  |  |
| suppression | 180 | Multiplication |  | Input → AV-204 |  |  |
|  |  |  |  | Multiplier → AV-193 |  |  |
|  |  |  |  | Output → AV-212 |  |  |
| suppression | 190 | HLL | alm_clg suppression minutes | High Limit → AV-194 |  |  |
|  |  |  |  | Input → AV-212 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-213 |  |  |
| suppression | 200 | Multiplication | alm_clg suppression seconds | Input → AV-213 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-214 |  |  |
| suppression | 210 | And |  | Input 1 → BV-150 |  |  |
|  |  |  |  | Input 2 → BV-147 | ✓ |  |
|  |  |  |  | Output → BV-151 |  |  |
| suppression | 220 | DOM | alm_clg suppression timer | Delay (sec) → AV-214 |  |  |
|  |  |  |  | Input → BV-151 |  |  |
|  |  |  |  | Output → BV-152 |  |  |
| suppression | 230 | Latch | alm_clg suppression latch | SET → BV-147 |  |  |
|  |  |  |  | RESET → BV-152 |  |  |
|  |  |  |  | Output → BV-150 |  |  |
| suppression | 240 | Multiplication |  | Input → AV-211 |  |  |
|  |  |  |  | Multiplier → AV-193 |  |  |
|  |  |  |  | Output → AV-215 |  |  |
| suppression | 250 | HLL | alm_htg suppression minutes | High Limit → AV-194 |  |  |
|  |  |  |  | Input → AV-215 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-216 |  |  |
| suppression | 260 | Multiplication | alm_htg suppression seconds | Input → AV-216 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-217 |  |  |
| suppression | 270 | And |  | Input 1 → BV-153 |  |  |
|  |  |  |  | Input 2 → BV-149 | ✓ |  |
|  |  |  |  | Output → BV-154 |  |  |
| suppression | 280 | DOM | alm_htg suppression timer | Delay (sec) → AV-217 |  |  |
|  |  |  |  | Input → BV-154 |  |  |
|  |  |  |  | Output → BV-155 |  |  |
| suppression | 290 | Latch | alm_htg suppression latch | SET → BV-149 |  |  |
|  |  |  |  | RESET → BV-155 |  |  |
|  |  |  |  | Output → BV-153 |  |  |
| suppression | 300 | Multiplication |  | Input → AV-204 |  |  |
|  |  |  |  | Multiplier → AV-195 |  |  |
|  |  |  |  | Output → AV-218 |  |  |
| suppression | 310 | HLL | req_clg suppression minutes | High Limit → AV-196 |  |  |
|  |  |  |  | Input → AV-218 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-219 |  |  |
| suppression | 320 | Multiplication | req_clg suppression seconds | Input → AV-219 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-220 |  |  |
| suppression | 330 | And |  | Input 1 → BV-156 |  |  |
|  |  |  |  | Input 2 → BV-147 | ✓ |  |
|  |  |  |  | Output → BV-157 |  |  |
| suppression | 340 | DOM | req_clg suppression timer | Delay (sec) → AV-220 |  |  |
|  |  |  |  | Input → BV-157 |  |  |
|  |  |  |  | Output → BV-158 |  |  |
| suppression | 350 | Latch | req_clg suppression latch | SET → BV-147 |  |  |
|  |  |  |  | RESET → BV-158 |  |  |
|  |  |  |  | Output → BV-156 |  |  |
| suppression | 360 | Multiplication |  | Input → AV-211 |  |  |
|  |  |  |  | Multiplier → AV-195 |  |  |
|  |  |  |  | Output → AV-221 |  |  |
| suppression | 370 | HLL | req_htg suppression minutes | High Limit → AV-196 |  |  |
|  |  |  |  | Input → AV-221 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-222 |  |  |
| suppression | 380 | Multiplication | req_htg suppression seconds | Input → AV-222 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-223 |  |  |
| suppression | 390 | And |  | Input 1 → BV-159 |  |  |
|  |  |  |  | Input 2 → BV-149 | ✓ |  |
|  |  |  |  | Output → BV-160 |  |  |
| suppression | 400 | DOM | req_htg suppression timer | Delay (sec) → AV-223 |  |  |
|  |  |  |  | Input → BV-160 |  |  |
|  |  |  |  | Output → BV-161 |  |  |
| suppression | 410 | Latch | req_htg suppression latch | SET → BV-149 |  |  |
|  |  |  |  | RESET → BV-161 |  |  |
|  |  |  |  | Output → BV-159 |  |  |
| suppression | — | Output | Cooling request suppression active (5.1.20.1.b) | In → BV-162 | | |
| suppression | 420 | Transfer | Cooling request suppression active (5.1.20.1.b) | Input → BV-156 |  |  |
|  |  |  |  | Output → BV-162 |  |  |
| suppression | — | Output | Heating request suppression active (5.1.20.1.c) | In → BV-163 | | |
| suppression | 430 | Transfer | Heating request suppression active (5.1.20.1.c) | Input → BV-159 |  |  |
|  |  |  |  | Output → BV-163 |  |  |
| suppression | — | Output | Cooling-setpoint alarm suppression active (5.1.20.1.a) | In → BV-164 | | |
| suppression | 440 | Transfer | Cooling-setpoint alarm suppression active (5.1.20.1.a) | Input → BV-150 |  |  |
|  |  |  |  | Output → BV-164 |  |  |
| suppression | — | Output | Heating-setpoint alarm suppression active (5.1.20.1.a) | In → BV-165 | | |
| suppression | 450 | Transfer | Heating-setpoint alarm suppression active (5.1.20.1.a) | Input → BV-153 |  |  |
|  |  |  |  | Output → BV-165 |  |  |
| suppression | 460 | Within | Zone Group in Warm-up or Cool-down (5.3.6.1.c.2) | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-100 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-166 |  |  |
| suppression | 470 | And | terminal unit OK and not in alarm | Input 1 → BV-142 |  |  |
|  |  |  |  | Input 2 → BV-143 | ✓ |  |
|  |  |  |  | Output → BV-167 |  |  |
| suppression | 480 | Or | hs_air-side not OK -> suppress all | Input 1 → BV-139 | ✓ |  |
|  |  |  |  | Input 2 → BV-167 | ✓ |  |
|  |  |  |  | Output → BV-168 |  |  |
| suppression | 490 | Or | hs_suppress high-temperature alarms | Input 1 → BV-168 |  |  |
|  |  |  |  | Input 2 → BV-140 | ✓ |  |
|  |  |  |  | Output → BV-169 |  |  |
| suppression | 500 | Or | hs_suppress low-temperature alarms | Input 1 → BV-168 |  |  |
|  |  |  |  | Input 2 → BV-141 | ✓ |  |
|  |  |  |  | Output → BV-170 |  |  |
| suppression | 510 | Or | any setpoint change (cooling or heating) delays zone temperature alarms (5.3.6.1.c.1, 5.1.20.1) | Input 1 → BV-150 |  |  |
|  |  |  |  | Input 2 → BV-153 |  |  |
|  |  |  |  | Output → BV-171 |  |  |
| suppression | 520 | Or | suppress high-temp alarms (5.3.6.1.c, 5.1.19.5.a/c, 5.1.12.2) | Input 1 → BV-171 |  |  |
|  |  |  |  | Input 2 → BV-166 |  |  |
|  |  |  |  | Input 3 → BV-144 |  |  |
|  |  |  |  | Input 4 → BV-169 |  |  |
|  |  |  |  | Output → BV-172 |  |  |
| suppression | 530 | Or | suppress low-temp alarms (5.3.6.1.c, 5.1.19.5.b/c, 5.1.12.2) | Input 1 → BV-171 |  |  |
|  |  |  |  | Input 2 → BV-166 |  |  |
|  |  |  |  | Input 3 → BV-144 |  |  |
|  |  |  |  | Input 4 → BV-170 |  |  |
|  |  |  |  | Output → BV-173 |  |  |
| suppression | 540 | Or | suppress window alarm (5.1.19.5.c, 5.1.12.2) | Input 1 → BV-144 |  |  |
|  |  |  |  | Input 2 → BV-168 |  |  |
|  |  |  |  | Output → BV-174 |  |  |
| suppression | 550 | Multiplication | L3 post-exit s | Input → AV-191 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-224 |  |  |
| suppression | 560 | Multiplication | L4 post-exit s | Input → AV-192 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-225 |  |  |
| temperature_alarms | 570 | Addition | hi4 threshold Tclg + dev | Input 1 → AV-151 |  |  |
|  |  |  |  | Input 2 → AV-187 |  |  |
|  |  |  |  | Output → AV-226 |  |  |
| temperature_alarms | 580 | Multiplication |  | Input → AV-187 |  |  |
|  |  |  |  | Multiplier → AV-190 |  |  |
|  |  |  |  | Output → AV-227 |  |  |
| temperature_alarms | 590 | Multiplication | hi4 exit hysteresis K | Input → AV-227 |  |  |
|  |  |  |  | Multiplier → 0.01 |  |  |
|  |  |  |  | Output → AV-228 |  |  |
| temperature_alarms | 600 | Comparator | hi4 Tz above threshold | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-155 |  |  |
|  |  |  |  | Minus Input → AV-226 |  |  |
|  |  |  |  | Reset DB → AV-228 |  |  |
|  |  |  |  | Output → BV-175 |  |  |
| temperature_alarms | 610 | DOM | hi4 entry delay | Delay (sec) → AV-186 |  |  |
|  |  |  |  | Input → BV-175 |  |  |
|  |  |  |  | Output → BV-176 |  |  |
| temperature_alarms | 620 | DOB | hi4 exit hysteresis (5.1.12.3.a) | Delay (sec) → AV-189 |  |  |
|  |  |  |  | Input → BV-176 |  |  |
|  |  |  |  | Output → BV-177 |  |  |
| temperature_alarms | 630 | And | hi4 alarm exit pulse | Input 1 → BV-177 | ✓ |  |
|  |  |  |  | Input 2 → BV-178 |  |  |
|  |  |  |  | Output → BV-179 |  |  |
| temperature_alarms | 640 | And | hi4 ps timer gate | Input 1 → BV-180 |  |  |
|  |  |  |  | Input 2 → BV-179 | ✓ |  |
|  |  |  |  | Output → BV-181 |  |  |
| temperature_alarms | 650 | DOM | hi4 post-exit timer (5.1.12.5) | Delay (sec) → AV-225 |  |  |
|  |  |  |  | Input → BV-181 |  |  |
|  |  |  |  | Output → BV-182 |  |  |
| temperature_alarms | 660 | Latch | hi4 post-exit suppression latch | SET → BV-179 |  |  |
|  |  |  |  | RESET → BV-182 |  |  |
|  |  |  |  | Output → BV-180 |  |  |
| temperature_alarms | — | Output | Zone high temperature alarm L4 (Level 4) | In → BV-183 | | |
| temperature_alarms | 670 | And | Zone high temperature alarm L4 output | Input 1 → BV-177 |  |  |
|  |  |  |  | Input 2 → BV-180 | ✓ |  |
|  |  |  |  | Input 3 → BV-172 | ✓ |  |
|  |  |  |  | Output → BV-183 |  |  |
| temperature_alarms | 680 | Addition | hi3 threshold Tclg + dev | Input 1 → AV-151 |  |  |
|  |  |  |  | Input 2 → AV-188 |  |  |
|  |  |  |  | Output → AV-229 |  |  |
| temperature_alarms | 690 | Multiplication |  | Input → AV-188 |  |  |
|  |  |  |  | Multiplier → AV-190 |  |  |
|  |  |  |  | Output → AV-230 |  |  |
| temperature_alarms | 700 | Multiplication | hi3 exit hysteresis K | Input → AV-230 |  |  |
|  |  |  |  | Multiplier → 0.01 |  |  |
|  |  |  |  | Output → AV-231 |  |  |
| temperature_alarms | 710 | Comparator | hi3 Tz above threshold | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-155 |  |  |
|  |  |  |  | Minus Input → AV-229 |  |  |
|  |  |  |  | Reset DB → AV-231 |  |  |
|  |  |  |  | Output → BV-184 |  |  |
| temperature_alarms | 720 | DOM | hi3 entry delay | Delay (sec) → AV-186 |  |  |
|  |  |  |  | Input → BV-184 |  |  |
|  |  |  |  | Output → BV-185 |  |  |
| temperature_alarms | 730 | DOB | hi3 exit hysteresis (5.1.12.3.a) | Delay (sec) → AV-189 |  |  |
|  |  |  |  | Input → BV-185 |  |  |
|  |  |  |  | Output → BV-186 |  |  |
| temperature_alarms | 740 | And | hi3 alarm exit pulse | Input 1 → BV-186 | ✓ |  |
|  |  |  |  | Input 2 → BV-187 |  |  |
|  |  |  |  | Output → BV-188 |  |  |
| temperature_alarms | 750 | And | hi3 ps timer gate | Input 1 → BV-189 |  |  |
|  |  |  |  | Input 2 → BV-188 | ✓ |  |
|  |  |  |  | Output → BV-190 |  |  |
| temperature_alarms | 760 | DOM | hi3 post-exit timer (5.1.12.5) | Delay (sec) → AV-224 |  |  |
|  |  |  |  | Input → BV-190 |  |  |
|  |  |  |  | Output → BV-191 |  |  |
| temperature_alarms | 770 | Latch | hi3 post-exit suppression latch | SET → BV-188 |  |  |
|  |  |  |  | RESET → BV-191 |  |  |
|  |  |  |  | Output → BV-189 |  |  |
| temperature_alarms | — | Output | Zone high temperature alarm L3 (Level 3) | In → BV-192 | | |
| temperature_alarms | 780 | And | Zone high temperature alarm L3 output | Input 1 → BV-186 |  |  |
|  |  |  |  | Input 2 → BV-189 | ✓ |  |
|  |  |  |  | Input 3 → BV-172 | ✓ |  |
|  |  |  |  | Output → BV-192 |  |  |
| temperature_alarms | 790 | Subtraction | lo4 threshold Thtg - dev | Input 1 → AV-152 |  |  |
|  |  |  |  | Input 2 → AV-187 |  |  |
|  |  |  |  | Output → AV-232 |  |  |
| temperature_alarms | 800 | Multiplication |  | Input → AV-187 |  |  |
|  |  |  |  | Multiplier → AV-190 |  |  |
|  |  |  |  | Output → AV-233 |  |  |
| temperature_alarms | 810 | Multiplication | lo4 exit hysteresis K | Input → AV-233 |  |  |
|  |  |  |  | Multiplier → 0.01 |  |  |
|  |  |  |  | Output → AV-234 |  |  |
| temperature_alarms | 820 | Comparator | lo4 Tz below threshold | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-232 |  |  |
|  |  |  |  | Minus Input → AV-155 |  |  |
|  |  |  |  | Reset DB → AV-234 |  |  |
|  |  |  |  | Output → BV-193 |  |  |
| temperature_alarms | 830 | DOM | lo4 entry delay | Delay (sec) → AV-186 |  |  |
|  |  |  |  | Input → BV-193 |  |  |
|  |  |  |  | Output → BV-194 |  |  |
| temperature_alarms | 840 | DOB | lo4 exit hysteresis (5.1.12.3.a) | Delay (sec) → AV-189 |  |  |
|  |  |  |  | Input → BV-194 |  |  |
|  |  |  |  | Output → BV-195 |  |  |
| temperature_alarms | 850 | And | lo4 alarm exit pulse | Input 1 → BV-195 | ✓ |  |
|  |  |  |  | Input 2 → BV-196 |  |  |
|  |  |  |  | Output → BV-197 |  |  |
| temperature_alarms | 860 | And | lo4 ps timer gate | Input 1 → BV-198 |  |  |
|  |  |  |  | Input 2 → BV-197 | ✓ |  |
|  |  |  |  | Output → BV-199 |  |  |
| temperature_alarms | 870 | DOM | lo4 post-exit timer (5.1.12.5) | Delay (sec) → AV-225 |  |  |
|  |  |  |  | Input → BV-199 |  |  |
|  |  |  |  | Output → BV-200 |  |  |
| temperature_alarms | 880 | Latch | lo4 post-exit suppression latch | SET → BV-197 |  |  |
|  |  |  |  | RESET → BV-200 |  |  |
|  |  |  |  | Output → BV-198 |  |  |
| temperature_alarms | — | Output | Zone low temperature alarm L4 (Level 4) | In → BV-201 | | |
| temperature_alarms | 890 | And | Zone low temperature alarm L4 output | Input 1 → BV-195 |  |  |
|  |  |  |  | Input 2 → BV-198 | ✓ |  |
|  |  |  |  | Input 3 → BV-173 | ✓ |  |
|  |  |  |  | Output → BV-201 |  |  |
| temperature_alarms | 900 | Subtraction | lo3 threshold Thtg - dev | Input 1 → AV-152 |  |  |
|  |  |  |  | Input 2 → AV-188 |  |  |
|  |  |  |  | Output → AV-235 |  |  |
| temperature_alarms | 910 | Multiplication |  | Input → AV-188 |  |  |
|  |  |  |  | Multiplier → AV-190 |  |  |
|  |  |  |  | Output → AV-236 |  |  |
| temperature_alarms | 920 | Multiplication | lo3 exit hysteresis K | Input → AV-236 |  |  |
|  |  |  |  | Multiplier → 0.01 |  |  |
|  |  |  |  | Output → AV-237 |  |  |
| temperature_alarms | 930 | Comparator | lo3 Tz below threshold | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-235 |  |  |
|  |  |  |  | Minus Input → AV-155 |  |  |
|  |  |  |  | Reset DB → AV-237 |  |  |
|  |  |  |  | Output → BV-202 |  |  |
| temperature_alarms | 940 | DOM | lo3 entry delay | Delay (sec) → AV-186 |  |  |
|  |  |  |  | Input → BV-202 |  |  |
|  |  |  |  | Output → BV-203 |  |  |
| temperature_alarms | 950 | DOB | lo3 exit hysteresis (5.1.12.3.a) | Delay (sec) → AV-189 |  |  |
|  |  |  |  | Input → BV-203 |  |  |
|  |  |  |  | Output → BV-204 |  |  |
| temperature_alarms | 960 | And | lo3 alarm exit pulse | Input 1 → BV-204 | ✓ |  |
|  |  |  |  | Input 2 → BV-205 |  |  |
|  |  |  |  | Output → BV-206 |  |  |
| temperature_alarms | 970 | And | lo3 ps timer gate | Input 1 → BV-207 |  |  |
|  |  |  |  | Input 2 → BV-206 | ✓ |  |
|  |  |  |  | Output → BV-208 |  |  |
| temperature_alarms | 980 | DOM | lo3 post-exit timer (5.1.12.5) | Delay (sec) → AV-224 |  |  |
|  |  |  |  | Input → BV-208 |  |  |
|  |  |  |  | Output → BV-209 |  |  |
| temperature_alarms | 990 | Latch | lo3 post-exit suppression latch | SET → BV-206 |  |  |
|  |  |  |  | RESET → BV-209 |  |  |
|  |  |  |  | Output → BV-207 |  |  |
| temperature_alarms | — | Output | Zone low temperature alarm L3 (Level 3) | In → BV-210 | | |
| temperature_alarms | 1000 | And | Zone low temperature alarm L3 output | Input 1 → BV-204 |  |  |
|  |  |  |  | Input 2 → BV-207 | ✓ |  |
|  |  |  |  | Input 3 → BV-173 | ✓ |  |
|  |  |  |  | Output → BV-210 |  |  |
| window_alarm | 1010 | Within | Occupied Mode | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-100 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-211 |  |  |
| window_alarm | 1020 | And | window open outside Occupied Mode (5.3.2.8) | Input 1 → BV-100 |  |  |
|  |  |  |  | Input 2 → BV-211 | ✓ |  |
|  |  |  |  | Output → BV-212 |  |  |
| window_alarm | 1030 | DOB | win exit hysteresis (5.1.12.3.a) | Delay (sec) → AV-189 |  |  |
|  |  |  |  | Input → BV-212 |  |  |
|  |  |  |  | Output → BV-213 |  |  |
| window_alarm | 1040 | And | win alarm exit pulse | Input 1 → BV-213 | ✓ |  |
|  |  |  |  | Input 2 → BV-214 |  |  |
|  |  |  |  | Output → BV-215 |  |  |
| window_alarm | 1050 | And | win ps timer gate | Input 1 → BV-216 |  |  |
|  |  |  |  | Input 2 → BV-215 | ✓ |  |
|  |  |  |  | Output → BV-217 |  |  |
| window_alarm | 1060 | DOM | win post-exit timer (5.1.12.5) | Delay (sec) → AV-225 |  |  |
|  |  |  |  | Input → BV-217 |  |  |
|  |  |  |  | Output → BV-218 |  |  |
| window_alarm | 1070 | Latch | win post-exit suppression latch | SET → BV-215 |  |  |
|  |  |  |  | RESET → BV-218 |  |  |
|  |  |  |  | Output → BV-216 |  |  |
| window_alarm | — | Output | Window open outside occupied mode (Level 4) | In → BV-219 | | |
| window_alarm | 1080 | And | Window open outside occupied mode output | Input 1 → BV-213 |  |  |
|  |  |  |  | Input 2 → BV-216 | ✓ |  |
|  |  |  |  | Input 3 → BV-174 | ✓ |  |
|  |  |  |  | Output → BV-219 |  |  |
| window_alarm | 1090 | Transfer | prev-value copy | Input → AV-151 |  |  |
|  |  |  |  | Output → AV-198 |  |  |
| window_alarm | 1100 | Transfer | prev-value copy | Input → AV-152 |  |  |
|  |  |  |  | Output → AV-205 |  |  |
| window_alarm | 1110 | Transfer | prev-value copy | Input → BV-177 |  |  |
|  |  |  |  | Output → BV-178 |  |  |
| window_alarm | 1120 | Transfer | prev-value copy | Input → BV-186 |  |  |
|  |  |  |  | Output → BV-187 |  |  |
| window_alarm | 1130 | Transfer | prev-value copy | Input → BV-195 |  |  |
|  |  |  |  | Output → BV-196 |  |  |
| window_alarm | 1140 | Transfer | prev-value copy | Input → BV-204 |  |  |
|  |  |  |  | Output → BV-205 |  |  |
| window_alarm | 1150 | Transfer | prev-value copy | Input → BV-213 |  |  |
|  |  |  |  | Output → BV-214 |  |  |

## 4. Expected Live-Mode results (test script; mirrors tests/test_zones.py)
| Step | Force / condition | Expect |
|---|---|---|
| 1 | Tz = Tclg + 2.5 K for 10 min | alm_hi4 = 1, alm_hi3 = 0 |
| 2 | Tz = Tclg + 3.5 K for 10 min | alm_hi3 = 1 too |
| 3 | mode = 2 or 3 with Tz = Tclg + 4 K | no alarm announced |
| 4 | mode = 6 with Tz = Tclg + 4 K | alarm after 10 min |
| 5 | Tclg 20 -> 21 with Tz 20.2 | sup_alm_clg 14.4 min, sup_req_clg 7.2 min |

## 5. Open items / UNCONFIRMED behaviour to check before publish
- Comparator boundary (equality) behaviour is UNCONFIRMED; no logic here depends on exact equality except `above/below` thresholds, which are read as strictly greater/less.
- Within is inclusive (documented); used for `DAT <= Tz`, mode selection and `output is zero` tests.
- DOM delay of 86400 s (Level 3 post-exit) and 604800 s (Level 4 post-exit) is longer than any documented sample: UNCONFIRMED that the block accepts it.
- Single Shot is a one-scan pulse (documented); latch retention through power cycle UNCONFIRMED.
- Intentional one-scan-lag validator warnings: previous-value copies, state/timer feedback, rate-limiter self reads. No other lag warnings.
- Local adjustment offsets are AV inputs: persistence across restart is UNCONFIRMED.
- Defaults for Kp/Ki, Vbz-A, Vbz-P, Vmin, Vm, Varea-min, Vocc-min, RNDM are placeholders, not standard values.
- Nothing here has been run on a controller.
