# g36_zone_group  - Zone-group operating modes (5.4)
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.4.1-5.4.6, Setup paragraph (p.69-70); 3.1.3 (p.9-10)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_zone_group`), 145 logic blocks, validator errors 0, warnings 11 (11 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Mode logic of ONE zone group of up to n zone slots (default 8; builder argument). Per-zone contributions (flags, sums, warm-up/cool-down times) arrive from `g36_zone_group_member`, one per zone. The group program only counts, averages and takes maxima, so it scales to many zones (about 2 logic blocks per slot plus 15 input tags).

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 5.4.1/5.4.2 | One program instance per Zone Group (zones served by one air handler); each has its own schedule inputs and its own mode. |
| 5.4.6.1.a-c | Occupied = scheduled occupied OR occupant override OR any member zone's local override timer running (BV from member). |
| 5.4.6.2 | Warm-up: starts when the longest member warm-up time (windows-open zones already excluded by the member) >= minutes to next scheduled start, but no earlier than 180 min before it (p.70); ends at the scheduled occupied start (latch reset by Occupied). |
| 5.4.6.3 | Cooldown: same with the longest cooldown time. If both are due the larger required time wins (tie: warm-up); once latched the other cannot start (see open item 2). |
| 5.4.6.4 | Setback (during unoccupied): count of zones below their unoccupied heating SP >= min(5, members) OR average zone temperature < average unoccupied heating SP. Released when every member zone is 1 K above its unoccupied heating SP. |
| 5.4.6.5 | Freeze-protection setback: any member zone below 4 C -> setback until all members above 7 C; Level 3 alarm (not suppressible). |
| Setup (p.70) | Setup (during unoccupied): count of zones above their unoccupied cooling SP >= min(5, valid zones) OR average above average unoccupied cooling SP; zones with an open window are ignored (excluded by the member); released when all valid zones are 1 K below their unoccupied cooling SP. |
| 5.4.3/5.4.4 | Exactly one mode flag is TRUE at any time (priority of the outputs: Occupied, Warm-up, Cooldown, Setback, Setup, Unoccupied). The mode enum `zone.mode` and the flags `zg.f_*` are the shared outputs for every zone and the AHU. |
| 5.4.5 | Six zone-group commissioning switches (airflow setpoint override, damper override, force heating off, three request-hours resets) with a change pulse each (`zg.<switch>_chg`); zone programs copy the new value to their zone-level switch when the pulse occurs and may then differ. |
| 5.3.2.6/.7 | `zone.dl_level` parameter (0-3) carries the demand-limit level imposed on the zone group to the zone programs. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-145 | IN | Minutes to next scheduled occupied start | min | 9999 | Schedule block 'Time to Next Start' (units UNCONFIRMED) or external |
| AV-152 | IN | Zone 1 temperature x member | C | 0 |  |
| AV-153 | IN | Zone 1 unocc heating SP x member | C | 0 |  |
| AV-154 | IN | Zone 1 temperature x setup-valid | C | 0 |  |
| AV-155 | IN | Zone 1 unocc cooling SP x setup-valid | C | 0 |  |
| AV-156 | IN | Zone 1 required warm-up time | min | 0 |  |
| AV-157 | IN | Zone 1 required cooldown time | min | 0 |  |
| AV-158 | IN | Zone 2 temperature x member | C | 0 |  |
| AV-159 | IN | Zone 2 unocc heating SP x member | C | 0 |  |
| AV-160 | IN | Zone 2 temperature x setup-valid | C | 0 |  |
| AV-161 | IN | Zone 2 unocc cooling SP x setup-valid | C | 0 |  |
| AV-162 | IN | Zone 2 required warm-up time | min | 0 |  |
| AV-163 | IN | Zone 2 required cooldown time | min | 0 |  |
| AV-164 | IN | Zone 3 temperature x member | C | 0 |  |
| AV-165 | IN | Zone 3 unocc heating SP x member | C | 0 |  |
| AV-166 | IN | Zone 3 temperature x setup-valid | C | 0 |  |
| AV-167 | IN | Zone 3 unocc cooling SP x setup-valid | C | 0 |  |
| AV-168 | IN | Zone 3 required warm-up time | min | 0 |  |
| AV-169 | IN | Zone 3 required cooldown time | min | 0 |  |
| AV-170 | IN | Zone 4 temperature x member | C | 0 |  |
| AV-171 | IN | Zone 4 unocc heating SP x member | C | 0 |  |
| AV-172 | IN | Zone 4 temperature x setup-valid | C | 0 |  |
| AV-173 | IN | Zone 4 unocc cooling SP x setup-valid | C | 0 |  |
| AV-174 | IN | Zone 4 required warm-up time | min | 0 |  |
| AV-175 | IN | Zone 4 required cooldown time | min | 0 |  |
| AV-176 | IN | Zone 5 temperature x member | C | 0 |  |
| AV-177 | IN | Zone 5 unocc heating SP x member | C | 0 |  |
| AV-178 | IN | Zone 5 temperature x setup-valid | C | 0 |  |
| AV-179 | IN | Zone 5 unocc cooling SP x setup-valid | C | 0 |  |
| AV-180 | IN | Zone 5 required warm-up time | min | 0 |  |
| AV-181 | IN | Zone 5 required cooldown time | min | 0 |  |
| AV-182 | IN | Zone 6 temperature x member | C | 0 |  |
| AV-183 | IN | Zone 6 unocc heating SP x member | C | 0 |  |
| AV-184 | IN | Zone 6 temperature x setup-valid | C | 0 |  |
| AV-185 | IN | Zone 6 unocc cooling SP x setup-valid | C | 0 |  |
| AV-186 | IN | Zone 6 required warm-up time | min | 0 |  |
| AV-187 | IN | Zone 6 required cooldown time | min | 0 |  |
| AV-188 | IN | Zone 7 temperature x member | C | 0 |  |
| AV-189 | IN | Zone 7 unocc heating SP x member | C | 0 |  |
| AV-190 | IN | Zone 7 temperature x setup-valid | C | 0 |  |
| AV-191 | IN | Zone 7 unocc cooling SP x setup-valid | C | 0 |  |
| AV-192 | IN | Zone 7 required warm-up time | min | 0 |  |
| AV-193 | IN | Zone 7 required cooldown time | min | 0 |  |
| AV-194 | IN | Zone 8 temperature x member | C | 0 |  |
| AV-195 | IN | Zone 8 unocc heating SP x member | C | 0 |  |
| AV-196 | IN | Zone 8 temperature x setup-valid | C | 0 |  |
| AV-197 | IN | Zone 8 unocc cooling SP x setup-valid | C | 0 |  |
| AV-198 | IN | Zone 8 required warm-up time | min | 0 |  |
| AV-199 | IN | Zone 8 required cooldown time | min | 0 |  |
| BV-144 | IN | Zone group scheduled occupied (between start and stop) |  | 0 |  |
| BV-145 | IN | Occupant override system requests Occupied |  | 0 |  |
| BV-146 | IN | Zone 1 in group |  | 0 |  |
| BV-147 | IN | Zone 1 below unoccupied heating SP |  | 0 |  |
| BV-148 | IN | Zone 1 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-149 | IN | Zone 1 below freeze limit |  | 0 |  |
| BV-150 | IN | Zone 1 not above freeze release |  | 0 |  |
| BV-151 | IN | Zone 1 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-152 | IN | Zone 1 not below setup release |  | 0 |  |
| BV-153 | IN | Zone 1 valid for setup (window closed) |  | 0 |  |
| BV-154 | IN | Zone 1 local override timer running |  | 0 |  |
| BV-155 | IN | Zone 2 in group |  | 0 |  |
| BV-156 | IN | Zone 2 below unoccupied heating SP |  | 0 |  |
| BV-157 | IN | Zone 2 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-158 | IN | Zone 2 below freeze limit |  | 0 |  |
| BV-159 | IN | Zone 2 not above freeze release |  | 0 |  |
| BV-160 | IN | Zone 2 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-161 | IN | Zone 2 not below setup release |  | 0 |  |
| BV-162 | IN | Zone 2 valid for setup (window closed) |  | 0 |  |
| BV-163 | IN | Zone 2 local override timer running |  | 0 |  |
| BV-164 | IN | Zone 3 in group |  | 0 |  |
| BV-165 | IN | Zone 3 below unoccupied heating SP |  | 0 |  |
| BV-166 | IN | Zone 3 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-167 | IN | Zone 3 below freeze limit |  | 0 |  |
| BV-168 | IN | Zone 3 not above freeze release |  | 0 |  |
| BV-169 | IN | Zone 3 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-170 | IN | Zone 3 not below setup release |  | 0 |  |
| BV-171 | IN | Zone 3 valid for setup (window closed) |  | 0 |  |
| BV-172 | IN | Zone 3 local override timer running |  | 0 |  |
| BV-173 | IN | Zone 4 in group |  | 0 |  |
| BV-174 | IN | Zone 4 below unoccupied heating SP |  | 0 |  |
| BV-175 | IN | Zone 4 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-176 | IN | Zone 4 below freeze limit |  | 0 |  |
| BV-177 | IN | Zone 4 not above freeze release |  | 0 |  |
| BV-178 | IN | Zone 4 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-179 | IN | Zone 4 not below setup release |  | 0 |  |
| BV-180 | IN | Zone 4 valid for setup (window closed) |  | 0 |  |
| BV-181 | IN | Zone 4 local override timer running |  | 0 |  |
| BV-182 | IN | Zone 5 in group |  | 0 |  |
| BV-183 | IN | Zone 5 below unoccupied heating SP |  | 0 |  |
| BV-184 | IN | Zone 5 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-185 | IN | Zone 5 below freeze limit |  | 0 |  |
| BV-186 | IN | Zone 5 not above freeze release |  | 0 |  |
| BV-187 | IN | Zone 5 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-188 | IN | Zone 5 not below setup release |  | 0 |  |
| BV-189 | IN | Zone 5 valid for setup (window closed) |  | 0 |  |
| BV-190 | IN | Zone 5 local override timer running |  | 0 |  |
| BV-191 | IN | Zone 6 in group |  | 0 |  |
| BV-192 | IN | Zone 6 below unoccupied heating SP |  | 0 |  |
| BV-193 | IN | Zone 6 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-194 | IN | Zone 6 below freeze limit |  | 0 |  |
| BV-195 | IN | Zone 6 not above freeze release |  | 0 |  |
| BV-196 | IN | Zone 6 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-197 | IN | Zone 6 not below setup release |  | 0 |  |
| BV-198 | IN | Zone 6 valid for setup (window closed) |  | 0 |  |
| BV-199 | IN | Zone 6 local override timer running |  | 0 |  |
| BV-200 | IN | Zone 7 in group |  | 0 |  |
| BV-201 | IN | Zone 7 below unoccupied heating SP |  | 0 |  |
| BV-202 | IN | Zone 7 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-203 | IN | Zone 7 below freeze limit |  | 0 |  |
| BV-204 | IN | Zone 7 not above freeze release |  | 0 |  |
| BV-205 | IN | Zone 7 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-206 | IN | Zone 7 not below setup release |  | 0 |  |
| BV-207 | IN | Zone 7 valid for setup (window closed) |  | 0 |  |
| BV-208 | IN | Zone 7 local override timer running |  | 0 |  |
| BV-209 | IN | Zone 8 in group |  | 0 |  |
| BV-210 | IN | Zone 8 below unoccupied heating SP |  | 0 |  |
| BV-211 | IN | Zone 8 not yet SB-release margin above unocc heating SP |  | 0 |  |
| BV-212 | IN | Zone 8 below freeze limit |  | 0 |  |
| BV-213 | IN | Zone 8 not above freeze release |  | 0 |  |
| BV-214 | IN | Zone 8 above unoccupied cooling SP (window closed) |  | 0 |  |
| BV-215 | IN | Zone 8 not below setup release |  | 0 |  |
| BV-216 | IN | Zone 8 valid for setup (window closed) |  | 0 |  |
| BV-217 | IN | Zone 8 local override timer running |  | 0 |  |
| BV-283 | IN | Acknowledge alarm [fz] |  | 0 |  |
| AV-146 | PAR | Warm-up/cooldown earliest start before occupancy (Default Value - 180 min) | min | 180 |  |
| AV-147 | PAR | Zones that must violate setback/setup (all if fewer) (Default Value - 5 #) | # | 5 |  |
| AV-148 | PAR | Setback/setup release margin beyond unoccupied setpoint (Default Value - 1 K) | K | 1 |  |
| AV-149 | PAR | Freeze-protection setback: any zone below (Default Value - 4 C) | C | 4 |  |
| AV-150 | PAR | Freeze-protection setback released when all zones above (Default Value - 7 C) | C | 7 |  |
| AV-151 | PAR | Demand-limit level imposed on the zone group (0-3) (Default Value - 0 #) | # | 0 |  |
| AV-242 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [fz] (Default Value - 3) |  | 3 |  |
| AV-243 | PAR | Alarm entry delay [fz] (Default Value - 0 s) | s | 0 |  |
| AV-244 | PAR | Alarm exit hysteresis time [fz] (Default Value - 5 s) | s | 5 |  |
| AV-245 | PAR | Alarm post-exit suppression period [fz] (Default Value - 1440 min) | min | 1440 |  |
| AV-247 | PAR | Zone group override: airflow setpoint (0 none, 1 zero, 2 Vcool-max, 3 Vmin, 4 Vheat-max) (Default Value - 0) |  | 0 |  |
| AV-250 | PAR | Zone group override: damper (0 none, 1 full closed, 2 full open) (Default Value - 0) |  | 0 |  |
| BV-282 | PAR | Zone group in maintenance mode (operator switch, 5.1.12.2.a) (Default Value - 0) |  | 0 |  |
| BV-284 | PAR | Alarm latching (1 = needs acknowledgment) [fz] (Default Value - 0) |  | 0 |  |
| BV-303 | PAR | Zone group override: force heating OFF/closed (Default Value - 0) |  | 0 |  |
| BV-307 | PAR | Zone group override: reset request-hours: static pressure (Default Value - 0) |  | 0 |  |
| BV-311 | PAR | Zone group override: reset request-hours: cooling SAT (Default Value - 0) |  | 0 |  |
| BV-315 | PAR | Zone group override: reset request-hours: hot water (Default Value - 0) |  | 0 |  |
| AV-239 | OUT | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum |  |  |
| AV-240 | OUT | Longest required warm-up time | min |  |  |
| AV-241 | OUT | Longest required cooldown time | min |  |  |
| BV-274 | OUT | Mode flag Occupied |  |  |  |
| BV-275 | OUT | Mode flag Warm-up |  |  |  |
| BV-276 | OUT | Mode flag Cooldown |  |  |  |
| BV-277 | OUT | Mode flag Setback |  |  |  |
| BV-278 | OUT | Mode flag Setup |  |  |  |
| BV-279 | OUT | Mode flag Unoccupied |  |  |  |
| BV-280 | OUT | Freeze-protection setback active |  |  |  |
| BV-281 | OUT | Scheduled occupied start (1 scan) |  |  |  |
| BV-297 | OUT | Freeze-protection setback (L3) alarm (announced) |  |  |  |
| BV-298 | OUT | Freeze-protection setback (L3) alarm (logged, including suppressed) |  |  |  |
| BV-300 | OUT | Zone group override 'ovr_flow' changed (1 scan) |  |  |  |
| BV-302 | OUT | Zone group override 'ovr_damper' changed (1 scan) |  |  |  |
| BV-306 | OUT | Zone group override 'ovr_htg_off' changed (1 scan) |  |  |  |
| BV-310 | OUT | Zone group override 'rh_reset_p' changed (1 scan) |  |  |  |
| BV-314 | OUT | Zone group override 'rh_reset_sat' changed (1 scan) |  |  |  |
| BV-318 | OUT | Zone group override 'rh_reset_hw' changed (1 scan) |  |  |  |
| AV-200 | scratch | members |  |  |  |
| AV-201 | scratch | setup-valid zones |  |  |  |
| AV-202 | scratch | zones below unocc htg |  |  |  |
| AV-203 | scratch | zones not cleared (setback) |  |  |  |
| AV-204 | scratch | zones below freeze limit |  |  |  |
| AV-205 | scratch | zones not above freeze release |  |  |  |
| AV-206 | scratch | zones above unocc clg |  |  |  |
| AV-207 | scratch | zones not cleared (setup) |  |  |  |
| AV-208 | scratch | override timers running |  |  |  |
| AV-209 | scratch | longest warm-up |  |  |  |
| AV-210 | scratch | longest warm-up |  |  |  |
| AV-211 | scratch | longest warm-up |  |  |  |
| AV-212 | scratch | longest warm-up |  |  |  |
| AV-213 | scratch | longest warm-up |  |  |  |
| AV-214 | scratch | longest warm-up |  |  |  |
| AV-215 | scratch | longest warm-up |  |  |  |
| AV-216 | scratch | longest cooldown |  |  |  |
| AV-217 | scratch | longest cooldown |  |  |  |
| AV-218 | scratch | longest cooldown |  |  |  |
| AV-219 | scratch | longest cooldown |  |  |  |
| AV-220 | scratch | longest cooldown |  |  |  |
| AV-221 | scratch | longest cooldown |  |  |  |
| AV-222 | scratch | longest cooldown |  |  |  |
| AV-223 | scratch | min(5, zones) |  |  |  |
| AV-224 | scratch | members floor |  |  |  |
| AV-225 | scratch | sum Tz |  |  |  |
| AV-226 | scratch | average zone temperature |  |  |  |
| AV-227 | scratch | sum unocc htg |  |  |  |
| AV-228 | scratch | average unocc heating SP |  |  |  |
| AV-229 | scratch | min(5, setup-valid zones) |  |  |  |
| AV-230 | scratch | setup-valid floor |  |  |  |
| AV-231 | scratch | sum Tz (setup) |  |  |  |
| AV-232 | scratch | average Tz (windows closed) |  |  |  |
| AV-233 | scratch | sum unocc clg |  |  |  |
| AV-234 | scratch | average unocc clg SP |  |  |  |
| AV-235 | scratch | Switch 920 |  |  |  |
| AV-236 | scratch | Switch 930 |  |  |  |
| AV-237 | scratch | Switch 940 |  |  |  |
| AV-238 | scratch | Switch 950 |  |  |  |
| AV-246 | scratch | fz_post-exit period s |  |  |  |
| AV-248 | scratch | previous ovr_flow |  |  |  |
| AV-249 | scratch | ovr_flow - previous |  |  |  |
| AV-251 | scratch | previous ovr_damper |  |  |  |
| AV-252 | scratch | ovr_damper - previous |  |  |  |
| AV-253 | scratch | ovr_htg_off - previous |  |  |  |
| AV-254 | scratch | rh_reset_p - previous |  |  |  |
| AV-255 | scratch | rh_reset_sat - previous |  |  |  |
| AV-256 | scratch | rh_reset_hw - previous |  |  |  |
| BV-218 | scratch | x <= y |  |  |  |
| BV-219 | scratch | any local override timer |  |  |  |
| BV-220 | scratch | 5.4.6.1 Occupied Mode |  |  |  |
| BV-221 | scratch | warm-up latch |  |  |  |
| BV-222 | scratch | cooldown latch |  |  |  |
| BV-223 | scratch | within 3 h of occupancy |  |  |  |
| BV-224 | scratch | x <= y |  |  |  |
| BV-225 | scratch | warm-up needed |  |  |  |
| BV-226 | scratch | time to occ <= warm-up time |  |  |  |
| BV-227 | scratch | warm-up due |  |  |  |
| BV-228 | scratch | x <= y |  |  |  |
| BV-229 | scratch | cooldown needed |  |  |  |
| BV-230 | scratch | time to occ <= cooldown time |  |  |  |
| BV-231 | scratch | cooldown due |  |  |  |
| BV-232 | scratch | warm-up time >= cooldown time |  |  |  |
| BV-233 | scratch | wu wins |  |  |  |
| BV-234 | scratch | warm-up start |  |  |  |
| BV-235 | scratch | cd wins |  |  |  |
| BV-236 | scratch | cooldown start |  |  |  |
| BV-237 | scratch | unoccupied (no WU/CD) |  |  |  |
| BV-238 | scratch | x <= y |  |  |  |
| BV-239 | scratch | members > 0 |  |  |  |
| BV-240 | scratch | enough zones below |  |  |  |
| BV-241 | scratch | enough zones below unocc htg |  |  |  |
| BV-242 | scratch | x >= y |  |  |  |
| BV-243 | scratch | avg Tz < avg unocc htg |  |  |  |
| BV-244 | scratch | average below |  |  |  |
| BV-245 | scratch | setback trigger |  |  |  |
| BV-246 | scratch | setback set |  |  |  |
| BV-247 | scratch | all zones beyond release margin |  |  |  |
| BV-248 | scratch | setback latch |  |  |  |
| BV-249 | scratch | setback reset |  |  |  |
| BV-250 | scratch | x <= y |  |  |  |
| BV-251 | scratch | any zone below freeze |  |  |  |
| BV-252 | scratch | freeze set |  |  |  |
| BV-253 | scratch | all zones above freeze release |  |  |  |
| BV-254 | scratch | freeze setback latch |  |  |  |
| BV-255 | scratch | freeze reset |  |  |  |
| BV-256 | scratch | setback mode active |  |  |  |
| BV-257 | scratch | x <= y |  |  |  |
| BV-258 | scratch | setup-valid zones > 0 |  |  |  |
| BV-259 | scratch | enough zones above |  |  |  |
| BV-260 | scratch | enough zones above unocc clg |  |  |  |
| BV-261 | scratch | x <= y |  |  |  |
| BV-262 | scratch | avg Tz > avg unocc clg |  |  |  |
| BV-263 | scratch | average above |  |  |  |
| BV-264 | scratch | setup trigger |  |  |  |
| BV-265 | scratch | setup set |  |  |  |
| BV-266 | scratch | all zones below release margin |  |  |  |
| BV-267 | scratch | setup latch |  |  |  |
| BV-268 | scratch | setup reset |  |  |  |
| BV-269 | scratch | mode flag warm-up |  |  |  |
| BV-270 | scratch | mode flag cooldown |  |  |  |
| BV-271 | scratch | mode flag setback |  |  |  |
| BV-272 | scratch | mode flag setup |  |  |  |
| BV-273 | scratch | mode flag unoccupied |  |  |  |
| BV-285 | scratch | fz_alarm state (self feedback) |  |  |  |
| BV-286 | scratch | fz_post-exit suppression timer |  |  |  |
| BV-287 | scratch | fz_in post-exit suppression |  |  |  |
| BV-288 | scratch | fz_condition gated |  |  |  |
| BV-289 | scratch | fz_entry delay |  |  |  |
| BV-290 | scratch | fz_exit hysteresis |  |  |  |
| BV-291 | scratch | fz_acknowledged while active (self feedback) |  |  |  |
| BV-292 | scratch | fz_ack now or earlier |  |  |  |
| BV-293 | scratch | fz_acknowledged and cleared |  |  |  |
| BV-294 | scratch | fz_latched alarm |  |  |  |
| BV-295 | scratch | fz_ack while active |  |  |  |
| BV-296 | scratch | fz_alarm announced |  |  |  |
| BV-299 | scratch | ovr_flow unchanged |  |  |  |
| BV-301 | scratch | ovr_damper unchanged |  |  |  |
| BV-304 | scratch | previous ovr_htg_off |  |  |  |
| BV-305 | scratch | ovr_htg_off unchanged |  |  |  |
| BV-308 | scratch | previous rh_reset_p |  |  |  |
| BV-309 | scratch | rh_reset_p unchanged |  |  |  |
| BV-312 | scratch | previous rh_reset_sat |  |  |  |
| BV-313 | scratch | rh_reset_sat unchanged |  |  |  |
| BV-316 | scratch | previous rh_reset_hw |  |  |  |
| BV-317 | scratch | rh_reset_hw unchanged |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-1450 | 145 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Zone group scheduled occupied (between start and stop) | Output → BV-144 | | |
| main | — | Input | Occupant override system requests Occupied | Output → BV-145 | | |
| main | — | Input | Minutes to next scheduled occupied start | Output → AV-145 | | |
| main | — | Input | Warm-up/cooldown earliest start before occupancy (Default Value - 180) | Output → AV-146 | | |
| main | — | Input | Zones that must violate setback/setup (all if fewer) (Default Value - 5) | Output → AV-147 | | |
| main | — | Input | Setback/setup release margin beyond unoccupied setpoint (Default Value - 1) | Output → AV-148 | | |
| main | — | Input | Freeze-protection setback: any zone below (Default Value - 4) | Output → AV-149 | | |
| main | — | Input | Freeze-protection setback released when all zones above (Default Value - 7) | Output → AV-150 | | |
| main | — | Input | Demand-limit level imposed on the zone group (0-3) (Default Value - 0) | Output → AV-151 | | |
| main | — | Input | Zone 1 in group | Output → BV-146 | | |
| main | — | Input | Zone 1 below unoccupied heating SP | Output → BV-147 | | |
| main | — | Input | Zone 1 not yet SB-release margin above unocc heating SP | Output → BV-148 | | |
| main | — | Input | Zone 1 below freeze limit | Output → BV-149 | | |
| main | — | Input | Zone 1 not above freeze release | Output → BV-150 | | |
| main | — | Input | Zone 1 above unoccupied cooling SP (window closed) | Output → BV-151 | | |
| main | — | Input | Zone 1 not below setup release | Output → BV-152 | | |
| main | — | Input | Zone 1 valid for setup (window closed) | Output → BV-153 | | |
| main | — | Input | Zone 1 temperature x member | Output → AV-152 | | |
| main | — | Input | Zone 1 unocc heating SP x member | Output → AV-153 | | |
| main | — | Input | Zone 1 temperature x setup-valid | Output → AV-154 | | |
| main | — | Input | Zone 1 unocc cooling SP x setup-valid | Output → AV-155 | | |
| main | — | Input | Zone 1 local override timer running | Output → BV-154 | | |
| main | — | Input | Zone 1 required warm-up time | Output → AV-156 | | |
| main | — | Input | Zone 1 required cooldown time | Output → AV-157 | | |
| main | — | Input | Zone 2 in group | Output → BV-155 | | |
| main | — | Input | Zone 2 below unoccupied heating SP | Output → BV-156 | | |
| main | — | Input | Zone 2 not yet SB-release margin above unocc heating SP | Output → BV-157 | | |
| main | — | Input | Zone 2 below freeze limit | Output → BV-158 | | |
| main | — | Input | Zone 2 not above freeze release | Output → BV-159 | | |
| main | — | Input | Zone 2 above unoccupied cooling SP (window closed) | Output → BV-160 | | |
| main | — | Input | Zone 2 not below setup release | Output → BV-161 | | |
| main | — | Input | Zone 2 valid for setup (window closed) | Output → BV-162 | | |
| main | — | Input | Zone 2 temperature x member | Output → AV-158 | | |
| main | — | Input | Zone 2 unocc heating SP x member | Output → AV-159 | | |
| main | — | Input | Zone 2 temperature x setup-valid | Output → AV-160 | | |
| main | — | Input | Zone 2 unocc cooling SP x setup-valid | Output → AV-161 | | |
| main | — | Input | Zone 2 local override timer running | Output → BV-163 | | |
| main | — | Input | Zone 2 required warm-up time | Output → AV-162 | | |
| main | — | Input | Zone 2 required cooldown time | Output → AV-163 | | |
| main | — | Input | Zone 3 in group | Output → BV-164 | | |
| main | — | Input | Zone 3 below unoccupied heating SP | Output → BV-165 | | |
| main | — | Input | Zone 3 not yet SB-release margin above unocc heating SP | Output → BV-166 | | |
| main | — | Input | Zone 3 below freeze limit | Output → BV-167 | | |
| main | — | Input | Zone 3 not above freeze release | Output → BV-168 | | |
| main | — | Input | Zone 3 above unoccupied cooling SP (window closed) | Output → BV-169 | | |
| main | — | Input | Zone 3 not below setup release | Output → BV-170 | | |
| main | — | Input | Zone 3 valid for setup (window closed) | Output → BV-171 | | |
| main | — | Input | Zone 3 temperature x member | Output → AV-164 | | |
| main | — | Input | Zone 3 unocc heating SP x member | Output → AV-165 | | |
| main | — | Input | Zone 3 temperature x setup-valid | Output → AV-166 | | |
| main | — | Input | Zone 3 unocc cooling SP x setup-valid | Output → AV-167 | | |
| main | — | Input | Zone 3 local override timer running | Output → BV-172 | | |
| main | — | Input | Zone 3 required warm-up time | Output → AV-168 | | |
| main | — | Input | Zone 3 required cooldown time | Output → AV-169 | | |
| main | — | Input | Zone 4 in group | Output → BV-173 | | |
| main | — | Input | Zone 4 below unoccupied heating SP | Output → BV-174 | | |
| main | — | Input | Zone 4 not yet SB-release margin above unocc heating SP | Output → BV-175 | | |
| main | — | Input | Zone 4 below freeze limit | Output → BV-176 | | |
| main | — | Input | Zone 4 not above freeze release | Output → BV-177 | | |
| main | — | Input | Zone 4 above unoccupied cooling SP (window closed) | Output → BV-178 | | |
| main | — | Input | Zone 4 not below setup release | Output → BV-179 | | |
| main | — | Input | Zone 4 valid for setup (window closed) | Output → BV-180 | | |
| main | — | Input | Zone 4 temperature x member | Output → AV-170 | | |
| main | — | Input | Zone 4 unocc heating SP x member | Output → AV-171 | | |
| main | — | Input | Zone 4 temperature x setup-valid | Output → AV-172 | | |
| main | — | Input | Zone 4 unocc cooling SP x setup-valid | Output → AV-173 | | |
| main | — | Input | Zone 4 local override timer running | Output → BV-181 | | |
| main | — | Input | Zone 4 required warm-up time | Output → AV-174 | | |
| main | — | Input | Zone 4 required cooldown time | Output → AV-175 | | |
| main | — | Input | Zone 5 in group | Output → BV-182 | | |
| main | — | Input | Zone 5 below unoccupied heating SP | Output → BV-183 | | |
| main | — | Input | Zone 5 not yet SB-release margin above unocc heating SP | Output → BV-184 | | |
| main | — | Input | Zone 5 below freeze limit | Output → BV-185 | | |
| main | — | Input | Zone 5 not above freeze release | Output → BV-186 | | |
| main | — | Input | Zone 5 above unoccupied cooling SP (window closed) | Output → BV-187 | | |
| main | — | Input | Zone 5 not below setup release | Output → BV-188 | | |
| main | — | Input | Zone 5 valid for setup (window closed) | Output → BV-189 | | |
| main | — | Input | Zone 5 temperature x member | Output → AV-176 | | |
| main | — | Input | Zone 5 unocc heating SP x member | Output → AV-177 | | |
| main | — | Input | Zone 5 temperature x setup-valid | Output → AV-178 | | |
| main | — | Input | Zone 5 unocc cooling SP x setup-valid | Output → AV-179 | | |
| main | — | Input | Zone 5 local override timer running | Output → BV-190 | | |
| main | — | Input | Zone 5 required warm-up time | Output → AV-180 | | |
| main | — | Input | Zone 5 required cooldown time | Output → AV-181 | | |
| main | — | Input | Zone 6 in group | Output → BV-191 | | |
| main | — | Input | Zone 6 below unoccupied heating SP | Output → BV-192 | | |
| main | — | Input | Zone 6 not yet SB-release margin above unocc heating SP | Output → BV-193 | | |
| main | — | Input | Zone 6 below freeze limit | Output → BV-194 | | |
| main | — | Input | Zone 6 not above freeze release | Output → BV-195 | | |
| main | — | Input | Zone 6 above unoccupied cooling SP (window closed) | Output → BV-196 | | |
| main | — | Input | Zone 6 not below setup release | Output → BV-197 | | |
| main | — | Input | Zone 6 valid for setup (window closed) | Output → BV-198 | | |
| main | — | Input | Zone 6 temperature x member | Output → AV-182 | | |
| main | — | Input | Zone 6 unocc heating SP x member | Output → AV-183 | | |
| main | — | Input | Zone 6 temperature x setup-valid | Output → AV-184 | | |
| main | — | Input | Zone 6 unocc cooling SP x setup-valid | Output → AV-185 | | |
| main | — | Input | Zone 6 local override timer running | Output → BV-199 | | |
| main | — | Input | Zone 6 required warm-up time | Output → AV-186 | | |
| main | — | Input | Zone 6 required cooldown time | Output → AV-187 | | |
| main | — | Input | Zone 7 in group | Output → BV-200 | | |
| main | — | Input | Zone 7 below unoccupied heating SP | Output → BV-201 | | |
| main | — | Input | Zone 7 not yet SB-release margin above unocc heating SP | Output → BV-202 | | |
| main | — | Input | Zone 7 below freeze limit | Output → BV-203 | | |
| main | — | Input | Zone 7 not above freeze release | Output → BV-204 | | |
| main | — | Input | Zone 7 above unoccupied cooling SP (window closed) | Output → BV-205 | | |
| main | — | Input | Zone 7 not below setup release | Output → BV-206 | | |
| main | — | Input | Zone 7 valid for setup (window closed) | Output → BV-207 | | |
| main | — | Input | Zone 7 temperature x member | Output → AV-188 | | |
| main | — | Input | Zone 7 unocc heating SP x member | Output → AV-189 | | |
| main | — | Input | Zone 7 temperature x setup-valid | Output → AV-190 | | |
| main | — | Input | Zone 7 unocc cooling SP x setup-valid | Output → AV-191 | | |
| main | — | Input | Zone 7 local override timer running | Output → BV-208 | | |
| main | — | Input | Zone 7 required warm-up time | Output → AV-192 | | |
| main | — | Input | Zone 7 required cooldown time | Output → AV-193 | | |
| main | — | Input | Zone 8 in group | Output → BV-209 | | |
| main | — | Input | Zone 8 below unoccupied heating SP | Output → BV-210 | | |
| main | — | Input | Zone 8 not yet SB-release margin above unocc heating SP | Output → BV-211 | | |
| main | — | Input | Zone 8 below freeze limit | Output → BV-212 | | |
| main | — | Input | Zone 8 not above freeze release | Output → BV-213 | | |
| main | — | Input | Zone 8 above unoccupied cooling SP (window closed) | Output → BV-214 | | |
| main | — | Input | Zone 8 not below setup release | Output → BV-215 | | |
| main | — | Input | Zone 8 valid for setup (window closed) | Output → BV-216 | | |
| main | — | Input | Zone 8 temperature x member | Output → AV-194 | | |
| main | — | Input | Zone 8 unocc heating SP x member | Output → AV-195 | | |
| main | — | Input | Zone 8 temperature x setup-valid | Output → AV-196 | | |
| main | — | Input | Zone 8 unocc cooling SP x setup-valid | Output → AV-197 | | |
| main | — | Input | Zone 8 local override timer running | Output → BV-217 | | |
| main | — | Input | Zone 8 required warm-up time | Output → AV-198 | | |
| main | — | Input | Zone 8 required cooldown time | Output → AV-199 | | |
| main | 10 | Addition | members | Input 1 → BV-146 |  |  |
|  |  |  |  | Input 2 → BV-155 |  |  |
|  |  |  |  | Input 3 → BV-164 |  |  |
|  |  |  |  | Input 4 → BV-173 |  |  |
|  |  |  |  | Input 5 → BV-182 |  |  |
|  |  |  |  | Input 6 → BV-191 |  |  |
|  |  |  |  | Input 7 → BV-200 |  |  |
|  |  |  |  | Input 8 → BV-209 |  |  |
|  |  |  |  | Output → AV-200 |  |  |
| main | 20 | Addition | setup-valid zones | Input 1 → BV-153 |  |  |
|  |  |  |  | Input 2 → BV-162 |  |  |
|  |  |  |  | Input 3 → BV-171 |  |  |
|  |  |  |  | Input 4 → BV-180 |  |  |
|  |  |  |  | Input 5 → BV-189 |  |  |
|  |  |  |  | Input 6 → BV-198 |  |  |
|  |  |  |  | Input 7 → BV-207 |  |  |
|  |  |  |  | Input 8 → BV-216 |  |  |
|  |  |  |  | Output → AV-201 |  |  |
| main | 30 | Addition | zones below unocc htg | Input 1 → BV-147 |  |  |
|  |  |  |  | Input 2 → BV-156 |  |  |
|  |  |  |  | Input 3 → BV-165 |  |  |
|  |  |  |  | Input 4 → BV-174 |  |  |
|  |  |  |  | Input 5 → BV-183 |  |  |
|  |  |  |  | Input 6 → BV-192 |  |  |
|  |  |  |  | Input 7 → BV-201 |  |  |
|  |  |  |  | Input 8 → BV-210 |  |  |
|  |  |  |  | Output → AV-202 |  |  |
| main | 40 | Addition | zones not cleared (setback) | Input 1 → BV-148 |  |  |
|  |  |  |  | Input 2 → BV-157 |  |  |
|  |  |  |  | Input 3 → BV-166 |  |  |
|  |  |  |  | Input 4 → BV-175 |  |  |
|  |  |  |  | Input 5 → BV-184 |  |  |
|  |  |  |  | Input 6 → BV-193 |  |  |
|  |  |  |  | Input 7 → BV-202 |  |  |
|  |  |  |  | Input 8 → BV-211 |  |  |
|  |  |  |  | Output → AV-203 |  |  |
| main | 50 | Addition | zones below freeze limit | Input 1 → BV-149 |  |  |
|  |  |  |  | Input 2 → BV-158 |  |  |
|  |  |  |  | Input 3 → BV-167 |  |  |
|  |  |  |  | Input 4 → BV-176 |  |  |
|  |  |  |  | Input 5 → BV-185 |  |  |
|  |  |  |  | Input 6 → BV-194 |  |  |
|  |  |  |  | Input 7 → BV-203 |  |  |
|  |  |  |  | Input 8 → BV-212 |  |  |
|  |  |  |  | Output → AV-204 |  |  |
| main | 60 | Addition | zones not above freeze release | Input 1 → BV-150 |  |  |
|  |  |  |  | Input 2 → BV-159 |  |  |
|  |  |  |  | Input 3 → BV-168 |  |  |
|  |  |  |  | Input 4 → BV-177 |  |  |
|  |  |  |  | Input 5 → BV-186 |  |  |
|  |  |  |  | Input 6 → BV-195 |  |  |
|  |  |  |  | Input 7 → BV-204 |  |  |
|  |  |  |  | Input 8 → BV-213 |  |  |
|  |  |  |  | Output → AV-205 |  |  |
| main | 70 | Addition | zones above unocc clg | Input 1 → BV-151 |  |  |
|  |  |  |  | Input 2 → BV-160 |  |  |
|  |  |  |  | Input 3 → BV-169 |  |  |
|  |  |  |  | Input 4 → BV-178 |  |  |
|  |  |  |  | Input 5 → BV-187 |  |  |
|  |  |  |  | Input 6 → BV-196 |  |  |
|  |  |  |  | Input 7 → BV-205 |  |  |
|  |  |  |  | Input 8 → BV-214 |  |  |
|  |  |  |  | Output → AV-206 |  |  |
| main | 80 | Addition | zones not cleared (setup) | Input 1 → BV-152 |  |  |
|  |  |  |  | Input 2 → BV-161 |  |  |
|  |  |  |  | Input 3 → BV-170 |  |  |
|  |  |  |  | Input 4 → BV-179 |  |  |
|  |  |  |  | Input 5 → BV-188 |  |  |
|  |  |  |  | Input 6 → BV-197 |  |  |
|  |  |  |  | Input 7 → BV-206 |  |  |
|  |  |  |  | Input 8 → BV-215 |  |  |
|  |  |  |  | Output → AV-207 |  |  |
| main | 90 | Addition | override timers running | Input 1 → BV-154 |  |  |
|  |  |  |  | Input 2 → BV-163 |  |  |
|  |  |  |  | Input 3 → BV-172 |  |  |
|  |  |  |  | Input 4 → BV-181 |  |  |
|  |  |  |  | Input 5 → BV-190 |  |  |
|  |  |  |  | Input 6 → BV-199 |  |  |
|  |  |  |  | Input 7 → BV-208 |  |  |
|  |  |  |  | Input 8 → BV-217 |  |  |
|  |  |  |  | Output → AV-208 |  |  |
| main | 100 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-208 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-218 |  |  |
| main | 110 | Transfer | any local override timer | Input → BV-218 | ✓ |  |
|  |  |  |  | Output → BV-219 |  |  |
| main | 120 | HLL | longest warm-up | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-156 |  |  |
|  |  |  |  | Low Limit → AV-162 |  |  |
|  |  |  |  | Output → AV-209 |  |  |
| main | 130 | HLL | longest warm-up | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-209 |  |  |
|  |  |  |  | Low Limit → AV-168 |  |  |
|  |  |  |  | Output → AV-210 |  |  |
| main | 140 | HLL | longest warm-up | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-210 |  |  |
|  |  |  |  | Low Limit → AV-174 |  |  |
|  |  |  |  | Output → AV-211 |  |  |
| main | 150 | HLL | longest warm-up | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-211 |  |  |
|  |  |  |  | Low Limit → AV-180 |  |  |
|  |  |  |  | Output → AV-212 |  |  |
| main | 160 | HLL | longest warm-up | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-212 |  |  |
|  |  |  |  | Low Limit → AV-186 |  |  |
|  |  |  |  | Output → AV-213 |  |  |
| main | 170 | HLL | longest warm-up | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-213 |  |  |
|  |  |  |  | Low Limit → AV-192 |  |  |
|  |  |  |  | Output → AV-214 |  |  |
| main | 180 | HLL | longest warm-up | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-214 |  |  |
|  |  |  |  | Low Limit → AV-198 |  |  |
|  |  |  |  | Output → AV-215 |  |  |
| main | 190 | HLL | longest cooldown | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-157 |  |  |
|  |  |  |  | Low Limit → AV-163 |  |  |
|  |  |  |  | Output → AV-216 |  |  |
| main | 200 | HLL | longest cooldown | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-216 |  |  |
|  |  |  |  | Low Limit → AV-169 |  |  |
|  |  |  |  | Output → AV-217 |  |  |
| main | 210 | HLL | longest cooldown | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-217 |  |  |
|  |  |  |  | Low Limit → AV-175 |  |  |
|  |  |  |  | Output → AV-218 |  |  |
| main | 220 | HLL | longest cooldown | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-218 |  |  |
|  |  |  |  | Low Limit → AV-181 |  |  |
|  |  |  |  | Output → AV-219 |  |  |
| main | 230 | HLL | longest cooldown | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-219 |  |  |
|  |  |  |  | Low Limit → AV-187 |  |  |
|  |  |  |  | Output → AV-220 |  |  |
| main | 240 | HLL | longest cooldown | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-220 |  |  |
|  |  |  |  | Low Limit → AV-193 |  |  |
|  |  |  |  | Output → AV-221 |  |  |
| main | 250 | HLL | longest cooldown | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-221 |  |  |
|  |  |  |  | Low Limit → AV-199 |  |  |
|  |  |  |  | Output → AV-222 |  |  |
| main | 260 | Or | 5.4.6.1 Occupied Mode | Input 1 → BV-144 |  |  |
|  |  |  |  | Input 2 → BV-145 |  |  |
|  |  |  |  | Input 3 → BV-219 |  |  |
|  |  |  |  | Output → BV-220 |  |  |
| main | 270 | Within | within 3 h of occupancy | High Limit → AV-146 |  |  |
|  |  |  |  | Input → AV-145 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-223 |  |  |
| main | 280 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-215 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-224 |  |  |
| main | 290 | Transfer | warm-up needed | Input → BV-224 | ✓ |  |
|  |  |  |  | Output → BV-225 |  |  |
| main | 300 | Within | time to occ <= warm-up time | High Limit → AV-215 |  |  |
|  |  |  |  | Input → AV-145 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-226 |  |  |
| main | 310 | And | warm-up due | Input 1 → BV-223 |  |  |
|  |  |  |  | Input 2 → BV-225 |  |  |
|  |  |  |  | Input 3 → BV-226 |  |  |
|  |  |  |  | Output → BV-227 |  |  |
| main | 320 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-222 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-228 |  |  |
| main | 330 | Transfer | cooldown needed | Input → BV-228 | ✓ |  |
|  |  |  |  | Output → BV-229 |  |  |
| main | 340 | Within | time to occ <= cooldown time | High Limit → AV-222 |  |  |
|  |  |  |  | Input → AV-145 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-230 |  |  |
| main | 350 | And | cooldown due | Input 1 → BV-223 |  |  |
|  |  |  |  | Input 2 → BV-229 |  |  |
|  |  |  |  | Input 3 → BV-230 |  |  |
|  |  |  |  | Output → BV-231 |  |  |
| main | 360 | Within | warm-up time >= cooldown time | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-215 |  |  |
|  |  |  |  | Low Limit → AV-222 |  |  |
|  |  |  |  | Output → BV-232 |  |  |
| main | 370 | Or | wu wins | Input 1 → BV-231 | ✓ |  |
|  |  |  |  | Input 2 → BV-232 |  |  |
|  |  |  |  | Output → BV-233 |  |  |
| main | 380 | And | warm-up start | Input 1 → BV-220 | ✓ |  |
|  |  |  |  | Input 2 → BV-227 |  |  |
|  |  |  |  | Input 3 → BV-233 |  |  |
|  |  |  |  | Input 4 → BV-222 | ✓ |  |
|  |  |  |  | Output → BV-234 |  |  |
| main | 390 | Or | cd wins | Input 1 → BV-227 | ✓ |  |
|  |  |  |  | Input 2 → BV-232 | ✓ |  |
|  |  |  |  | Output → BV-235 |  |  |
| main | 400 | And | cooldown start | Input 1 → BV-220 | ✓ |  |
|  |  |  |  | Input 2 → BV-231 |  |  |
|  |  |  |  | Input 3 → BV-235 |  |  |
|  |  |  |  | Input 4 → BV-221 | ✓ |  |
|  |  |  |  | Output → BV-236 |  |  |
| main | 410 | Latch | warm-up latch (ends at occupied start) | SET → BV-234 |  |  |
|  |  |  |  | RESET → BV-220 |  |  |
|  |  |  |  | Output → BV-221 |  |  |
| main | 420 | Latch | cooldown latch (ends at occupied start) | SET → BV-236 |  |  |
|  |  |  |  | RESET → BV-220 |  |  |
|  |  |  |  | Output → BV-222 |  |  |
| main | 430 | And | unoccupied (no WU/CD) | Input 1 → BV-220 | ✓ |  |
|  |  |  |  | Input 2 → BV-221 | ✓ |  |
|  |  |  |  | Input 3 → BV-222 | ✓ |  |
|  |  |  |  | Output → BV-237 |  |  |
| main | 440 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-200 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-238 |  |  |
| main | 450 | Transfer | members > 0 | Input → BV-238 | ✓ |  |
|  |  |  |  | Output → BV-239 |  |  |
| main | 460 | HLL | min(5, zones) | High Limit → AV-200 |  |  |
|  |  |  |  | Input → AV-147 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-223 |  |  |
| main | 470 | Within | enough zones below | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-202 |  |  |
|  |  |  |  | Low Limit → AV-223 |  |  |
|  |  |  |  | Output → BV-240 |  |  |
| main | 480 | And | enough zones below unocc htg | Input 1 → BV-239 |  |  |
|  |  |  |  | Input 2 → BV-240 |  |  |
|  |  |  |  | Output → BV-241 |  |  |
| main | 490 | HLL | members floor | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-200 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-224 |  |  |
| main | 500 | Addition | sum Tz | Input 1 → AV-152 |  |  |
|  |  |  |  | Input 2 → AV-158 |  |  |
|  |  |  |  | Input 3 → AV-164 |  |  |
|  |  |  |  | Input 4 → AV-170 |  |  |
|  |  |  |  | Input 5 → AV-176 |  |  |
|  |  |  |  | Input 6 → AV-182 |  |  |
|  |  |  |  | Input 7 → AV-188 |  |  |
|  |  |  |  | Input 8 → AV-194 |  |  |
|  |  |  |  | Output → AV-225 |  |  |
| main | 510 | Division | average zone temperature | Input → AV-225 |  |  |
|  |  |  |  | Divisor → AV-224 |  |  |
|  |  |  |  | Output → AV-226 |  |  |
| main | 520 | Addition | sum unocc htg | Input 1 → AV-153 |  |  |
|  |  |  |  | Input 2 → AV-159 |  |  |
|  |  |  |  | Input 3 → AV-165 |  |  |
|  |  |  |  | Input 4 → AV-171 |  |  |
|  |  |  |  | Input 5 → AV-177 |  |  |
|  |  |  |  | Input 6 → AV-183 |  |  |
|  |  |  |  | Input 7 → AV-189 |  |  |
|  |  |  |  | Input 8 → AV-195 |  |  |
|  |  |  |  | Output → AV-227 |  |  |
| main | 530 | Division | average unocc heating SP | Input → AV-227 |  |  |
|  |  |  |  | Divisor → AV-224 |  |  |
|  |  |  |  | Output → AV-228 |  |  |
| main | 540 | Within | x >= y | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-226 |  |  |
|  |  |  |  | Low Limit → AV-228 |  |  |
|  |  |  |  | Output → BV-242 |  |  |
| main | 550 | Transfer | avg Tz < avg unocc htg | Input → BV-242 | ✓ |  |
|  |  |  |  | Output → BV-243 |  |  |
| main | 560 | And | average below | Input 1 → BV-239 |  |  |
|  |  |  |  | Input 2 → BV-243 |  |  |
|  |  |  |  | Output → BV-244 |  |  |
| main | 570 | Or | setback trigger | Input 1 → BV-241 |  |  |
|  |  |  |  | Input 2 → BV-244 |  |  |
|  |  |  |  | Output → BV-245 |  |  |
| main | 580 | And | setback set | Input 1 → BV-237 |  |  |
|  |  |  |  | Input 2 → BV-245 |  |  |
|  |  |  |  | Output → BV-246 |  |  |
| main | 590 | Within | all zones beyond release margin | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-203 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-247 |  |  |
| main | 600 | Or | setback reset | Input 1 → BV-247 |  |  |
|  |  |  |  | Input 2 → BV-237 | ✓ |  |
|  |  |  |  | Output → BV-249 |  |  |
| main | 610 | Latch | setback latch | SET → BV-246 |  |  |
|  |  |  |  | RESET → BV-249 |  |  |
|  |  |  |  | Output → BV-248 |  |  |
| main | 620 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-204 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-250 |  |  |
| main | 630 | Transfer | any zone below freeze | Input → BV-250 | ✓ |  |
|  |  |  |  | Output → BV-251 |  |  |
| main | 640 | And | freeze set | Input 1 → BV-237 |  |  |
|  |  |  |  | Input 2 → BV-239 |  |  |
|  |  |  |  | Input 3 → BV-251 |  |  |
|  |  |  |  | Output → BV-252 |  |  |
| main | 650 | Within | all zones above freeze release | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-205 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-253 |  |  |
| main | 660 | Or | freeze reset | Input 1 → BV-253 |  |  |
|  |  |  |  | Input 2 → BV-237 | ✓ |  |
|  |  |  |  | Output → BV-255 |  |  |
| main | 670 | Latch | freeze setback latch | SET → BV-252 |  |  |
|  |  |  |  | RESET → BV-255 |  |  |
|  |  |  |  | Output → BV-254 |  |  |
| main | 680 | Or | setback mode active | Input 1 → BV-248 |  |  |
|  |  |  |  | Input 2 → BV-254 |  |  |
|  |  |  |  | Output → BV-256 |  |  |
| main | 690 | HLL | min(5, setup-valid zones) | High Limit → AV-201 |  |  |
|  |  |  |  | Input → AV-147 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-229 |  |  |
| main | 700 | Within | x <= y | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-201 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-257 |  |  |
| main | 710 | Transfer | setup-valid zones > 0 | Input → BV-257 | ✓ |  |
|  |  |  |  | Output → BV-258 |  |  |
| main | 720 | Within | enough zones above | High Limit → 10000000 |  |  |
|  |  |  |  | Input → AV-206 |  |  |
|  |  |  |  | Low Limit → AV-229 |  |  |
|  |  |  |  | Output → BV-259 |  |  |
| main | 730 | And | enough zones above unocc clg | Input 1 → BV-258 |  |  |
|  |  |  |  | Input 2 → BV-259 |  |  |
|  |  |  |  | Output → BV-260 |  |  |
| main | 740 | HLL | setup-valid floor | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-201 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-230 |  |  |
| main | 750 | Addition | sum Tz (setup) | Input 1 → AV-154 |  |  |
|  |  |  |  | Input 2 → AV-160 |  |  |
|  |  |  |  | Input 3 → AV-166 |  |  |
|  |  |  |  | Input 4 → AV-172 |  |  |
|  |  |  |  | Input 5 → AV-178 |  |  |
|  |  |  |  | Input 6 → AV-184 |  |  |
|  |  |  |  | Input 7 → AV-190 |  |  |
|  |  |  |  | Input 8 → AV-196 |  |  |
|  |  |  |  | Output → AV-231 |  |  |
| main | 760 | Division | average Tz (windows closed) | Input → AV-231 |  |  |
|  |  |  |  | Divisor → AV-230 |  |  |
|  |  |  |  | Output → AV-232 |  |  |
| main | 770 | Addition | sum unocc clg | Input 1 → AV-155 |  |  |
|  |  |  |  | Input 2 → AV-161 |  |  |
|  |  |  |  | Input 3 → AV-167 |  |  |
|  |  |  |  | Input 4 → AV-173 |  |  |
|  |  |  |  | Input 5 → AV-179 |  |  |
|  |  |  |  | Input 6 → AV-185 |  |  |
|  |  |  |  | Input 7 → AV-191 |  |  |
|  |  |  |  | Input 8 → AV-197 |  |  |
|  |  |  |  | Output → AV-233 |  |  |
| main | 780 | Division | average unocc clg SP | Input → AV-233 |  |  |
|  |  |  |  | Divisor → AV-230 |  |  |
|  |  |  |  | Output → AV-234 |  |  |
| main | 790 | Within | x <= y | High Limit → AV-234 |  |  |
|  |  |  |  | Input → AV-232 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-261 |  |  |
| main | 800 | Transfer | avg Tz > avg unocc clg | Input → BV-261 | ✓ |  |
|  |  |  |  | Output → BV-262 |  |  |
| main | 810 | And | average above | Input 1 → BV-258 |  |  |
|  |  |  |  | Input 2 → BV-262 |  |  |
|  |  |  |  | Output → BV-263 |  |  |
| main | 820 | Or | setup trigger | Input 1 → BV-260 |  |  |
|  |  |  |  | Input 2 → BV-263 |  |  |
|  |  |  |  | Output → BV-264 |  |  |
| main | 830 | And | setup set | Input 1 → BV-237 |  |  |
|  |  |  |  | Input 2 → BV-256 | ✓ |  |
|  |  |  |  | Input 3 → BV-264 |  |  |
|  |  |  |  | Output → BV-265 |  |  |
| main | 840 | Within | all zones below release margin | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-207 |  |  |
|  |  |  |  | Low Limit → -10000000 |  |  |
|  |  |  |  | Output → BV-266 |  |  |
| main | 850 | Or | setup reset | Input 1 → BV-266 |  |  |
|  |  |  |  | Input 2 → BV-237 | ✓ |  |
|  |  |  |  | Output → BV-268 |  |  |
| main | 860 | Latch | setup latch | SET → BV-265 |  |  |
|  |  |  |  | RESET → BV-268 |  |  |
|  |  |  |  | Output → BV-267 |  |  |
| main | 870 | And | mode flag warm-up | Input 1 → BV-220 | ✓ |  |
|  |  |  |  | Input 2 → BV-221 |  |  |
|  |  |  |  | Output → BV-269 |  |  |
| main | 880 | And | mode flag cooldown | Input 1 → BV-220 | ✓ |  |
|  |  |  |  | Input 2 → BV-221 | ✓ |  |
|  |  |  |  | Input 3 → BV-222 |  |  |
|  |  |  |  | Output → BV-270 |  |  |
| main | 890 | And | mode flag setback | Input 1 → BV-237 |  |  |
|  |  |  |  | Input 2 → BV-256 |  |  |
|  |  |  |  | Output → BV-271 |  |  |
| main | 900 | And | mode flag setup | Input 1 → BV-237 |  |  |
|  |  |  |  | Input 2 → BV-256 | ✓ |  |
|  |  |  |  | Input 3 → BV-267 |  |  |
|  |  |  |  | Output → BV-272 |  |  |
| main | 910 | And | mode flag unoccupied | Input 1 → BV-237 |  |  |
|  |  |  |  | Input 2 → BV-256 | ✓ |  |
|  |  |  |  | Input 3 → BV-267 | ✓ |  |
|  |  |  |  | Output → BV-273 |  |  |
| main | 920 | Switch |  | Control → BV-272 |  |  |
|  |  |  |  | ON → 5 |  |  |
|  |  |  |  | OFF → 6 |  |  |
|  |  |  |  | Output → AV-235 |  |  |
| main | 930 | Switch |  | Control → BV-271 |  |  |
|  |  |  |  | ON → 4 |  |  |
|  |  |  |  | OFF → AV-235 |  |  |
|  |  |  |  | Output → AV-236 |  |  |
| main | 940 | Switch |  | Control → BV-270 |  |  |
|  |  |  |  | ON → 3 |  |  |
|  |  |  |  | OFF → AV-236 |  |  |
|  |  |  |  | Output → AV-237 |  |  |
| main | 950 | Switch |  | Control → BV-269 |  |  |
|  |  |  |  | ON → 2 |  |  |
|  |  |  |  | OFF → AV-237 |  |  |
|  |  |  |  | Output → AV-238 |  |  |
| main | — | Output | Zone group mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | In → AV-239 | | |
| main | 960 | Switch | zone group mode | Control → BV-220 |  |  |
|  |  |  |  | ON → 1 |  |  |
|  |  |  |  | OFF → AV-238 |  |  |
|  |  |  |  | Output → AV-239 |  |  |
| main | — | Output | Mode flag Occupied | In → BV-274 | | |
| main | 970 | Transfer | Mode flag Occupied | Input → BV-220 |  |  |
|  |  |  |  | Output → BV-274 |  |  |
| main | — | Output | Mode flag Warm-up | In → BV-275 | | |
| main | 980 | Transfer | Mode flag Warm-up | Input → BV-269 |  |  |
|  |  |  |  | Output → BV-275 |  |  |
| main | — | Output | Mode flag Cooldown | In → BV-276 | | |
| main | 990 | Transfer | Mode flag Cooldown | Input → BV-270 |  |  |
|  |  |  |  | Output → BV-276 |  |  |
| main | — | Output | Mode flag Setback | In → BV-277 | | |
| main | 1000 | Transfer | Mode flag Setback | Input → BV-271 |  |  |
|  |  |  |  | Output → BV-277 |  |  |
| main | — | Output | Mode flag Setup | In → BV-278 | | |
| main | 1010 | Transfer | Mode flag Setup | Input → BV-272 |  |  |
|  |  |  |  | Output → BV-278 |  |  |
| main | — | Output | Mode flag Unoccupied | In → BV-279 | | |
| main | 1020 | Transfer | Mode flag Unoccupied | Input → BV-273 |  |  |
|  |  |  |  | Output → BV-279 |  |  |
| main | — | Output | Freeze-protection setback active | In → BV-280 | | |
| main | 1030 | And | freeze flag | Input 1 → BV-254 |  |  |
|  |  |  |  | Input 2 → BV-271 |  |  |
|  |  |  |  | Output → BV-280 |  |  |
| main | — | Output | Scheduled occupied start (1 scan) | In → BV-281 | | |
| main | 1040 | SingleShot | scheduled start pulse | Input → BV-144 |  |  |
|  |  |  |  | Output → BV-281 |  |  |
| main | — | Output | Longest required warm-up time | In → AV-240 | | |
| main | 1050 | Transfer | wu max out | Input → AV-215 |  |  |
|  |  |  |  | Output → AV-240 |  |  |
| main | — | Output | Longest required cooldown time | In → AV-241 | | |
| main | 1060 | Transfer | cd max out | Input → AV-222 |  |  |
|  |  |  |  | Output → AV-241 |  |  |
| main | — | Input | Zone group in maintenance mode (operator switch, 5.1.12.2.a) (Default Value - 0) | Output → BV-282 | | |
| main | — | Input | Acknowledge alarm [fz] | Output → BV-283 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [fz] (Default Value - 3) | Output → AV-242 | | |
| main | — | Input | Alarm entry delay [fz] (Default Value - 0) | Output → AV-243 | | |
| main | — | Input | Alarm exit hysteresis time [fz] (Default Value - 5) | Output → AV-244 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [fz] (Default Value - 0) | Output → BV-284 | | |
| main | — | Input | Alarm post-exit suppression period [fz] (Default Value - 1440) | Output → AV-245 | | |
| main | 1070 | Multiplication | fz_post-exit period s | Input → AV-245 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-246 |  |  |
| main | 1080 | DOB | fz_post-exit suppression timer | Delay (sec) → AV-246 |  |  |
|  |  |  |  | Input → BV-285 |  |  |
|  |  |  |  | Output → BV-286 |  |  |
| main | 1090 | And | fz_in post-exit suppression | Input 1 → BV-286 |  |  |
|  |  |  |  | Input 2 → BV-285 | ✓ |  |
|  |  |  |  | Output → BV-287 |  |  |
| main | 1100 | And | fz_condition gated | Input 1 → BV-254 |  |  |
|  |  |  |  | Input 2 → BV-287 | ✓ |  |
|  |  |  |  | Output → BV-288 |  |  |
| main | 1110 | DOM | fz_entry delay | Delay (sec) → AV-243 |  |  |
|  |  |  |  | Input → BV-288 |  |  |
|  |  |  |  | Output → BV-289 |  |  |
| main | 1120 | DOB | fz_exit hysteresis | Delay (sec) → AV-244 |  |  |
|  |  |  |  | Input → BV-289 |  |  |
|  |  |  |  | Output → BV-290 |  |  |
| main | 1130 | Or | fz_ack now or earlier | Input 1 → BV-283 |  |  |
|  |  |  |  | Input 2 → BV-291 |  |  |
|  |  |  |  | Output → BV-292 |  |  |
| main | 1140 | And | fz_acknowledged and cleared | Input 1 → BV-292 |  |  |
|  |  |  |  | Input 2 → BV-290 | ✓ |  |
|  |  |  |  | Output → BV-293 |  |  |
| main | 1150 | Latch | fz_latched alarm | SET → BV-290 |  |  |
|  |  |  |  | RESET → BV-293 |  |  |
|  |  |  |  | Output → BV-294 |  |  |
| main | 1160 | And | fz_ack while active | Input 1 → BV-283 |  |  |
|  |  |  |  | Input 2 → BV-290 |  |  |
|  |  |  |  | Output → BV-295 |  |  |
| main | 1170 | Latch | fz_ack memory | SET → BV-295 |  |  |
|  |  |  |  | RESET → BV-294 | ✓ |  |
|  |  |  |  | Output → BV-291 |  |  |
| main | 1180 | Switch | fz_alarm logged state | Control → BV-284 |  |  |
|  |  |  |  | ON → BV-294 |  |  |
|  |  |  |  | OFF → BV-290 |  |  |
|  |  |  |  | Output → BV-285 |  |  |
| main | 1190 | And | fz_alarm announced | Input 1 → BV-285 |  |  |
|  |  |  |  | Input 2 → BV-282 | ✓ |  |
|  |  |  |  | Output → BV-296 |  |  |
| main | — | Output | Freeze-protection setback (L3) alarm (announced) | In → BV-297 | | |
| main | 1200 | Transfer | fz_announced out | Input → BV-296 |  |  |
|  |  |  |  | Output → BV-297 |  |  |
| main | — | Output | Freeze-protection setback (L3) alarm (logged, including suppressed) | In → BV-298 | | |
| main | 1210 | Transfer | fz_logged out | Input → BV-285 |  |  |
|  |  |  |  | Output → BV-298 |  |  |
| main | — | Input | Zone group override: airflow setpoint (0 none, 1 zero, 2 Vcool-max, 3 Vmin, 4 Vheat-max) (Default Value - 0) | Output → AV-247 | | |
| main | 1220 | Subtraction | ovr_flow - previous | Input 1 → AV-247 |  |  |
|  |  |  |  | Input 2 → AV-248 |  |  |
|  |  |  |  | Output → AV-249 |  |  |
| main | 1230 | Within | ovr_flow unchanged | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-249 |  |  |
|  |  |  |  | Low Limit → -0.5 |  |  |
|  |  |  |  | Output → BV-299 |  |  |
| main | — | Output | Zone group override 'ovr_flow' changed (1 scan) | In → BV-300 | | |
| main | 1240 | Transfer | ovr_flow changed | Input → BV-299 | ✓ |  |
|  |  |  |  | Output → BV-300 |  |  |
| main | 1250 | Transfer | ovr_flow store previous (last) | Input → AV-247 |  |  |
|  |  |  |  | Output → AV-248 |  |  |
| main | — | Input | Zone group override: damper (0 none, 1 full closed, 2 full open) (Default Value - 0) | Output → AV-250 | | |
| main | 1260 | Subtraction | ovr_damper - previous | Input 1 → AV-250 |  |  |
|  |  |  |  | Input 2 → AV-251 |  |  |
|  |  |  |  | Output → AV-252 |  |  |
| main | 1270 | Within | ovr_damper unchanged | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-252 |  |  |
|  |  |  |  | Low Limit → -0.5 |  |  |
|  |  |  |  | Output → BV-301 |  |  |
| main | — | Output | Zone group override 'ovr_damper' changed (1 scan) | In → BV-302 | | |
| main | 1280 | Transfer | ovr_damper changed | Input → BV-301 | ✓ |  |
|  |  |  |  | Output → BV-302 |  |  |
| main | 1290 | Transfer | ovr_damper store previous (last) | Input → AV-250 |  |  |
|  |  |  |  | Output → AV-251 |  |  |
| main | — | Input | Zone group override: force heating OFF/closed (Default Value - 0) | Output → BV-303 | | |
| main | 1300 | Subtraction | ovr_htg_off - previous | Input 1 → BV-303 |  |  |
|  |  |  |  | Input 2 → BV-304 |  |  |
|  |  |  |  | Output → AV-253 |  |  |
| main | 1310 | Within | ovr_htg_off unchanged | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-253 |  |  |
|  |  |  |  | Low Limit → -0.5 |  |  |
|  |  |  |  | Output → BV-305 |  |  |
| main | — | Output | Zone group override 'ovr_htg_off' changed (1 scan) | In → BV-306 | | |
| main | 1320 | Transfer | ovr_htg_off changed | Input → BV-305 | ✓ |  |
|  |  |  |  | Output → BV-306 |  |  |
| main | 1330 | Transfer | ovr_htg_off store previous (last) | Input → BV-303 |  |  |
|  |  |  |  | Output → BV-304 |  |  |
| main | — | Input | Zone group override: reset request-hours: static pressure (Default Value - 0) | Output → BV-307 | | |
| main | 1340 | Subtraction | rh_reset_p - previous | Input 1 → BV-307 |  |  |
|  |  |  |  | Input 2 → BV-308 |  |  |
|  |  |  |  | Output → AV-254 |  |  |
| main | 1350 | Within | rh_reset_p unchanged | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-254 |  |  |
|  |  |  |  | Low Limit → -0.5 |  |  |
|  |  |  |  | Output → BV-309 |  |  |
| main | — | Output | Zone group override 'rh_reset_p' changed (1 scan) | In → BV-310 | | |
| main | 1360 | Transfer | rh_reset_p changed | Input → BV-309 | ✓ |  |
|  |  |  |  | Output → BV-310 |  |  |
| main | 1370 | Transfer | rh_reset_p store previous (last) | Input → BV-307 |  |  |
|  |  |  |  | Output → BV-308 |  |  |
| main | — | Input | Zone group override: reset request-hours: cooling SAT (Default Value - 0) | Output → BV-311 | | |
| main | 1380 | Subtraction | rh_reset_sat - previous | Input 1 → BV-311 |  |  |
|  |  |  |  | Input 2 → BV-312 |  |  |
|  |  |  |  | Output → AV-255 |  |  |
| main | 1390 | Within | rh_reset_sat unchanged | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-255 |  |  |
|  |  |  |  | Low Limit → -0.5 |  |  |
|  |  |  |  | Output → BV-313 |  |  |
| main | — | Output | Zone group override 'rh_reset_sat' changed (1 scan) | In → BV-314 | | |
| main | 1400 | Transfer | rh_reset_sat changed | Input → BV-313 | ✓ |  |
|  |  |  |  | Output → BV-314 |  |  |
| main | 1410 | Transfer | rh_reset_sat store previous (last) | Input → BV-311 |  |  |
|  |  |  |  | Output → BV-312 |  |  |
| main | — | Input | Zone group override: reset request-hours: hot water (Default Value - 0) | Output → BV-315 | | |
| main | 1420 | Subtraction | rh_reset_hw - previous | Input 1 → BV-315 |  |  |
|  |  |  |  | Input 2 → BV-316 |  |  |
|  |  |  |  | Output → AV-256 |  |  |
| main | 1430 | Within | rh_reset_hw unchanged | High Limit → 0.5 |  |  |
|  |  |  |  | Input → AV-256 |  |  |
|  |  |  |  | Low Limit → -0.5 |  |  |
|  |  |  |  | Output → BV-317 |  |  |
| main | — | Output | Zone group override 'rh_reset_hw' changed (1 scan) | In → BV-318 | | |
| main | 1440 | Transfer | rh_reset_hw changed | Input → BV-317 | ✓ |  |
|  |  |  |  | Output → BV-318 |  |  |
| main | 1450 | Transfer | rh_reset_hw store previous (last) | Input → BV-315 |  |  |
|  |  |  |  | Output → BV-316 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | all inputs 0 | mode 6, f_un = 1 |
| 2 | sched_occ = 1 | mode 1 |
| 3 | member 2 override active | mode 1 for the whole group |
| 4 | unoccupied, wu_max = 94.5 min, t_next = 120 then 94 | unoccupied, then warm-up (mode 2) |
| 5 | 4 of 8 zones below unocc heating SP, then 5 | unoccupied, then setback (mode 4) |
| 6 | one zone at 3.9 C | setback, freeze flag, Level 3 alarm until all zones > 7 C |
| 7 | 5 zones above unocc cooling SP | setup (mode 5) until all 1 K below |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. `t_next` (minutes to next scheduled occupied start) and `sched_occ` come from the Schedule block / schedule object (not in the generator catalogue, GAPS item 4): an input here.
- 2. Standard silent when a cold zone and a hot zone both need pre-conditioning, and when a setback and setup condition coexist. Implemented: larger required time wins; setback beats setup.
- 3. Member-to-group transport is a cross-controller mirror (hand step, CONVENTIONS section 3). 14 mirrored points per zone slot.
- 4. 5.4.6.2/.3 'start based on the zone with the longest requirement': the member time model is documented in g36_zone_group_member (the standard gives no equation).
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
