# g36_ahub_minoa - Minimum outdoor air control (DP / AFMS / common damper)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.4.3-.4, 5.16.5.3-.4, 5.16.6.3, 5.16.2.3.a.1/b.1-3   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_minoa.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 88   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.16.4.3 / 5.16.5.3 | p.117, 121 | Open the minimum OA damper (100 %) when the supply fan is proven ON, Occupied and MinDPsp (DP) / MinOAsp (AFMS) > 0; closed otherwise. |
| 5.16.4.4.a.1 / b.1-b.2 | p.118-119 | MRA-P scales 95 % at 100 % fan speed to 20 % at minimum speed; MOA-P 5 % to 80 %; 100 % / 0 % when not calculated. |
| 5.16.4.4.a.2 / b.3 | p.118-119 | Enable when Occupied and, for 10 min, (i) high limit exceeded or (ii) return damper > MRA-P (return fan) / economizer < MOA-P (relief) with min OA damper open. |
| 5.16.4.4.a.4 / b.5 | p.118-120 | Disable when not Occupied, or both for 10 min: high limit not exceeded and (min damper closed or return damper 10 % below MRA-P). |
| 5.16.4.4.a.3 / b.4 | p.118-120 | Sequence on enable: return damper fully open; after 15 s economizer closed; after a further 3 min return released to the SAT loop; MaxRA-P modulated 100 -> 0 % to hold MinDPsp / MinOAsp. |
| 5.16.4.4.a.5 / b.6 | p.119-120 | On disable MaxRA-P = 100 % and the economizer is fully open (return-fan units) / SAT loop control. |
| 5.16.6.3.a | p.124 | Common damper: loop enabled when the fan is proven ON and Occupied; output zero otherwise. |
| 5.16.6.3.b | p.124 | Return-fan unit: direct-acting loop -> MaxRA-P; after 10 min of high limit the return damper is driven directly to MaxRA-P (economizer open); released after 10 min not exceeded or when not Occupied. |
| 5.16.6.3.c | p.125 | Relief unit: reverse-acting loop -> MinOA-P (0..100 % over 0..50 %) and MaxRA-P (100..0 % over 50..100 %) per Figure 5.16.6.3; after 10 min of high limit: return open, +15 s MaxOA-P = MinOA-P, +3 min return = MaxRA-P; release: MaxOA-P = 100 %. |
| 5.16.2.3.b.2 | p.112 | Separate min OA damper: MinOA-P = 0 %. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-404 | IN (shared) | Supply fan speed command | % | 0 | 4.6 AO: supply fan speed |
| AV-421 | IN (shared) | Supply fan minimum speed (TAB) | % | 10 | 3.2.1.2 TAB value; 10 % (6 Hz) is the standard's TAB-procedure starting value |
| AV-2186 | IN (shared) | Minimum outdoor airflow setpoint MinOAsp | L/s | 0 |  |
| AV-2191 | IN (shared) | Minimum OA damper DP setpoint MinDPsp | Pa | 0 |  |
| AV-2301 | IN | Outdoor airflow measurement (AFMS) | L/s | 0 |  |
| AV-2302 | IN | DP across minimum OA damper | Pa | 0 |  |
| AV-2303 | IN | Return air damper position (commanded) | % | 100 |  |
| AV-2304 | IN | Economizer OA damper position (commanded) | % | 0 |  |
| BV-400 | IN (shared) | AHU mode flag Occupied (exclusive, 5.15.1 hierarchy) |  | 0 |  |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-2105 | IN (shared) | Economizer high-limit conditions exceeded (5.1.17) |  | 0 |  |
| AV-2000 | PAR (shared) | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) |  | 2 | 5.16.3 selection; 3.2.1.3 |
| AV-2300 | PAR | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) |  | 1 |  |
| AV-2305 | PAR | Enable/disable persistence (Default Value - 600 s) | s | 600 | 5.16.4.4.a.2/.4 etc.: 10 minutes |
| AV-2306 | PAR | Wait before closing economizer damper (Default Value - 15 s) | s | 15 | 5.16.4.4.a.3.ii: 15 s |
| AV-2307 | PAR | Wait before releasing return damper (Default Value - 180 s) | s | 180 | 5.16.4.4.a.3.iii: 3 minutes |
| AV-2308 | PAR | MRA-P at 100 % fan speed (Default Value - 95 %) | % | 95 | 5.16.4.4.a.1: 95 % |
| AV-2309 | PAR | MRA-P at minimum fan speed (Default Value - 20 %) | % | 20 | 5.16.4.4.a.1: 20 % |
| AV-2310 | PAR | MOA-P at 100 % fan speed (Default Value - 5 %) | % | 5 | 5.16.4.4.b.1: 5 % |
| AV-2311 | PAR | MOA-P at minimum fan speed (Default Value - 80 %) | % | 80 | 5.16.4.4.b.1: 80 % |
| AV-2312 | PAR | Return damper margin below MRA-P for disable (Default Value - 10 %) | % | 10 | 5.16.4.4.a.4.ii: 10 % |
| AV-2313 | PAR | Min OA loop Kp (MaxRA-P) (Default Value - 2.0 %/unit) | %/unit | 2.0 | tuning placeholder (units: L/s or Pa) |
| AV-2314 | PAR | Min OA loop Ki (MaxRA-P) (Default Value - 2.0 %/min/unit) | %/min/unit | 2.0 | tuning placeholder |
| AV-2315 | PAR | Common-damper loop Kp (Default Value - 0.5 %/L/s) | %/L/s | 0.5 | tuning placeholder |
| AV-2316 | PAR | Common-damper loop Ki (Default Value - 0.5 %/min/L/s) | %/min/L/s | 0.5 | tuning placeholder |
| AV-2317 | PAR | Min speed guard (speed < 100) (Default Value - 99 %) | % | 99 | implementation: keeps the scaling line defined |
| AV-2323 | OUT | MRA-P return damper threshold | % |  |  |
| AV-2325 | OUT | MOA-P economizer damper threshold | % |  |  |
| AV-2341 | OUT | Return air damper maximum position MaxRA-P | % |  |  |
| AV-2345 | OUT | Economizer damper minimum position MinOA-P | % |  |  |
| AV-2348 | OUT | Economizer damper maximum position MaxOA-P | % |  |  |
| BV-2158 | OUT | Minimum OA damper open command |  |  |  |
| BV-2177 | OUT | Minimum OA control enabled (5.16.4.4 / 5.16.5.4) |  |  |  |
| BV-2182 | OUT | Min OA control: close economizer damper |  |  |  |
| BV-2196 | OUT | Return damper forced fully open (min OA control sequence) |  |  |  |
| BV-2198 | OUT | Return damper directly controlled to MaxRA-P |  |  |  |
| AV-2318 | scratch | controlled setpoint: MinDPsp or MinOAsp |  |  |  |
| AV-2319 | scratch | measurement: DP or airflow |  |  |  |
| AV-2320 | scratch | min speed guard |  |  |  |
| AV-2321 | scratch | fan speed clamped min..100 |  |  |  |
| AV-2322 | scratch | min speed (guarded) |  |  |  |
| AV-2324 | scratch | MRA-P scale 95 % @100 % speed .. 20 % @min |  |  |  |
| AV-2326 | scratch | MOA-P scale 5 % @100 % speed .. 80 % @min |  |  |  |
| AV-2327 | scratch | MRA-P - margin |  |  |  |
| AV-2328 | scratch | 5.16.4.4.a.3.iv MaxRA-P loop 100 -> 0 % Ki gated |  |  |  |
| AV-2329 | scratch | 5.16.4.4.a.3.iv MaxRA-P loop 100 -> 0 % PID (E = pv - sp) |  |  |  |
| AV-2330 | scratch | 5.16.4.4.a.3.iv MaxRA-P loop 100 -> 0 % output (init when disabled) |  |  |  |
| AV-2331 | scratch | 5.16.6.3.b.1 direct-acting loop -> MaxRA-P Ki gated |  |  |  |
| AV-2332 | scratch | 5.16.6.3.b.1 direct-acting loop -> MaxRA-P PID (E = pv - sp) |  |  |  |
| AV-2333 | scratch | 5.16.6.3.b.1 direct-acting loop -> MaxRA-P output (init when disabled) |  |  |  |
| AV-2334 | scratch | 5.16.6.3.c.1 reverse-acting loop -> MinOA-P / MaxRA-P (Figure 5.16.6.3) Ki gated |  |  |  |
| AV-2335 | scratch | 5.16.6.3.c.1 reverse-acting loop -> MinOA-P / MaxRA-P (Figure 5.16.6.3) PID (E = sp - pv) |  |  |  |
| AV-2336 | scratch | 5.16.6.3.c.1 reverse-acting loop -> MinOA-P / MaxRA-P (Figure 5.16.6.3) output (init when disabled) |  |  |  |
| AV-2337 | scratch | MinOA-P: 0 % @0 .. 100 % @50 % output |  |  |  |
| AV-2338 | scratch | Figure 5.16.6.3 MinOA-P |  |  |  |
| AV-2339 | scratch | MaxRA-P: 100 % @50 .. 0 % @100 % output |  |  |  |
| AV-2340 | scratch | Figure 5.16.6.3 MaxRA-P |  |  |  |
| AV-2342 | scratch | common damper: MaxRA-P by unit type |  |  |  |
| AV-2343 | scratch | separate damper: loop or 100 % |  |  |  |
| AV-2344 | scratch | common damper disabled: 100 % |  |  |  |
| AV-2346 | scratch | MinOA-P loop value when enabled |  |  |  |
| AV-2347 | scratch | return fan: 0 |  |  |  |
| AV-2349 | scratch | 5.16.6.3.c.2.ii MaxOA-P = MinOA-P |  |  |  |
| AV-2350 | scratch | return fan common damper: economizer stays open |  |  |  |
| BV-2146 | scratch | separate min OA damper (5.16.4/5.16.5) == 1 |  |  |  |
| BV-2147 | scratch | separate min OA damper (5.16.4/5.16.5) == 2 |  |  |  |
| BV-2148 | scratch | separate min OA damper (5.16.4/5.16.5) |  |  |  |
| BV-2149 | scratch | single common damper (5.16.6) |  |  |  |
| BV-2150 | scratch | DP control (5.16.4) |  |  |  |
| BV-2151 | scratch | unit has return fan == 3 |  |  |  |
| BV-2152 | scratch | unit has return fan == 4 |  |  |  |
| BV-2153 | scratch | unit has return fan |  |  |  |
| BV-2154 | scratch | Occupied and supply fan proven ON |  |  |  |
| BV-2155 | scratch | setpoint > 0 (<=) |  |  |  |
| BV-2156 | scratch | setpoint > 0 |  |  |  |
| BV-2157 | scratch | 5.16.4.3/5.16.5.3 calculate / open |  |  |  |
| BV-2159 | scratch | MinOAsp > 0 (<=) |  |  |  |
| BV-2160 | scratch | MinOAsp > 0 |  |  |  |
| BV-2161 | scratch | common damper at/above min |  |  |  |
| BV-2162 | scratch | Occupied, high limit exceeded |  |  |  |
| BV-2163 | scratch | 5.16.4.4.a.2.i high limit exceeded 10 min |  |  |  |
| BV-2164 | scratch | return damper > MRA-P (<=) |  |  |  |
| BV-2165 | scratch | return damper > MRA-P |  |  |  |
| BV-2166 | scratch | economizer damper < MOA-P (<=) |  |  |  |
| BV-2167 | scratch | economizer damper < MOA-P |  |  |  |
| BV-2168 | scratch | condition ii: return > MRA-P (return fan) / economizer < MOA-P (relief) |  |  |  |
| BV-2169 | scratch | Occupied, min OA open, condition ii |  |  |  |
| BV-2170 | scratch | 5.16.4.4.a.2.ii / b.3.ii for 10 min |  |  |  |
| BV-2171 | scratch | enable condition |  |  |  |
| BV-2172 | scratch | return damper 10 % below MRA-P (<=) |  |  |  |
| BV-2173 | scratch | return damper 10 % below MRA-P |  |  |  |
| BV-2174 | scratch | min damper closed or return 10 % below MRA-P |  |  |  |
| BV-2175 | scratch | disable conditions i and ii |  |  |  |
| BV-2176 | scratch | 5.16.4.4.a.4 / b.5 disable conditions for 10 min |  |  |  |
| BV-2178 | scratch | enable and Occupied |  |  |  |
| BV-2179 | scratch | not Occupied or disable 10 min |  |  |  |
| BV-2180 | scratch | 5.16.4.4.a.3.ii wait 15 s |  |  |  |
| BV-2181 | scratch | 5.16.4.4.a.3.iii wait 3 minutes |  |  |  |
| BV-2183 | scratch | 5.16.4.4.a.3.i return damper fully open until released |  |  |  |
| BV-2184 | scratch | released: MaxRA-P loop runs |  |  |  |
| BV-2185 | scratch | 5.16.6.3.a loop enabled: fan proven ON, Occupied |  |  |  |
| BV-2186 | scratch | Occupied, high limit exceeded, common damper |  |  |  |
| BV-2187 | scratch | 5.16.6.3.b.2/c.2 exceeded 10 min |  |  |  |
| BV-2188 | scratch | not exceeded, common damper |  |  |  |
| BV-2189 | scratch | 5.16.6.3.b.3/c.3 not exceeded 10 min |  |  |  |
| BV-2190 | scratch | not exceeded 10 min or not Occupied |  |  |  |
| BV-2191 | scratch | direct damper control active (5.16.6.3) |  |  |  |
| BV-2192 | scratch | relief, direct control |  |  |  |
| BV-2193 | scratch | 5.16.6.3.c.2.ii wait 15 s |  |  |  |
| BV-2194 | scratch | 5.16.6.3.c.2.iii wait 3 minutes |  |  |  |
| BV-2195 | scratch | relief: 15 s elapsed |  |  |  |
| BV-2197 | scratch | 5.16.6.3.c.2.i/iii return fully open until 3 min |  |  |  |
| BV-2199 | scratch | relief: after 3 min |  |  |  |
| BV-2200 | scratch | direct control by unit type |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 10 (seq 10-100) |
| open | 15 (seq 110-250) |
| enable | 19 (seq 260-440) |
| sequence | 8 (seq 450-520) |
| common_damper | 20 (seq 530-720) |
| outputs | 16 (seq 730-880) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | AHU mode flag Occupied (exclusive, 5.15.1 hierarchy) | Output → BV-400 | | |
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | Supply fan speed command | Output → AV-404 | | |
| main | — | Input | Supply fan minimum speed (TAB) | Output → AV-421 | | |
| main | — | Input | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) | Output → AV-2000 | | |
| main | — | Input | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) | Output → AV-2300 | | |
| main | — | Input | Minimum outdoor airflow setpoint MinOAsp | Output → AV-2186 | | |
| main | — | Input | Minimum OA damper DP setpoint MinDPsp | Output → AV-2191 | | |
| main | — | Input | Outdoor airflow measurement (AFMS) | Output → AV-2301 | | |
| main | — | Input | DP across minimum OA damper | Output → AV-2302 | | |
| main | — | Input | Economizer high-limit conditions exceeded (5.1.17) | Output → BV-2105 | | |
| main | — | Input | Return air damper position (commanded) | Output → AV-2303 | | |
| main | — | Input | Economizer OA damper position (commanded) | Output → AV-2304 | | |
| main | — | Input | Enable/disable persistence (Default Value - 600) | Output → AV-2305 | | |
| main | — | Input | Wait before closing economizer damper (Default Value - 15) | Output → AV-2306 | | |
| main | — | Input | Wait before releasing return damper (Default Value - 180) | Output → AV-2307 | | |
| main | — | Input | MRA-P at 100 % fan speed (Default Value - 95) | Output → AV-2308 | | |
| main | — | Input | MRA-P at minimum fan speed (Default Value - 20) | Output → AV-2309 | | |
| main | — | Input | MOA-P at 100 % fan speed (Default Value - 5) | Output → AV-2310 | | |
| main | — | Input | MOA-P at minimum fan speed (Default Value - 80) | Output → AV-2311 | | |
| main | — | Input | Return damper margin below MRA-P for disable (Default Value - 10) | Output → AV-2312 | | |
| main | — | Input | Min OA loop Kp (MaxRA-P) (Default Value - 2.0) | Output → AV-2313 | | |
| main | — | Input | Min OA loop Ki (MaxRA-P) (Default Value - 2.0) | Output → AV-2314 | | |
| main | — | Input | Common-damper loop Kp (Default Value - 0.5) | Output → AV-2315 | | |
| main | — | Input | Common-damper loop Ki (Default Value - 0.5) | Output → AV-2316 | | |
| main | — | Input | Min speed guard (speed < 100) (Default Value - 99) | Output → AV-2317 | | |
| main | 10 | Within | separate min OA damper (5.16.4/5.16.5) == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2000 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2146 |  |  |
| main | 20 | Within | separate min OA damper (5.16.4/5.16.5) == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2000 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2147 |  |  |
| main | 30 | Or | separate min OA damper (5.16.4/5.16.5) | Input 1 → BV-2146 |  |  |
|  |  |  |  | Input 2 → BV-2147 |  |  |
|  |  |  |  | Output → BV-2148 |  |  |
| main | 40 | Within | single common damper (5.16.6) | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2000 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2149 |  |  |
| main | 50 | Within | DP control (5.16.4) | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2000 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2150 |  |  |
| main | 60 | Within | unit has return fan == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2151 |  |  |
| main | 70 | Within | unit has return fan == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2152 |  |  |
| main | 80 | Or | unit has return fan | Input 1 → BV-2151 |  |  |
|  |  |  |  | Input 2 → BV-2152 |  |  |
|  |  |  |  | Output → BV-2153 |  |  |
| main | 90 | Switch | controlled setpoint: MinDPsp or MinOAsp | Control → BV-2150 |  |  |
|  |  |  |  | ON → AV-2191 |  |  |
|  |  |  |  | OFF → AV-2186 |  |  |
|  |  |  |  | Output → AV-2318 |  |  |
| main | 100 | Switch | measurement: DP or airflow | Control → BV-2150 |  |  |
|  |  |  |  | ON → AV-2302 |  |  |
|  |  |  |  | OFF → AV-2301 |  |  |
|  |  |  |  | Output → AV-2319 |  |  |
| open | 110 | And | Occupied and supply fan proven ON | Input 1 → BV-400 |  |  |
|  |  |  |  | Input 2 → BV-407 |  |  |
|  |  |  |  | Output → BV-2154 |  |  |
| open | 120 | Within | setpoint > 0 (<=) | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-2318 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2155 |  |  |
| open | 130 | Transfer | setpoint > 0 | Input → BV-2155 | ✓ |  |
|  |  |  |  | Output → BV-2156 |  |  |
| open | 140 | And | 5.16.4.3/5.16.5.3 calculate / open | Input 1 → BV-2154 |  |  |
|  |  |  |  | Input 2 → BV-2156 |  |  |
|  |  |  |  | Input 3 → BV-2148 |  |  |
|  |  |  |  | Output → BV-2157 |  |  |
| open | — | Output | Minimum OA damper open command | In → BV-2158 | | |
| open | 150 | Within | MinOAsp > 0 (<=) | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-2186 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2159 |  |  |
| open | 160 | Transfer | MinOAsp > 0 | Input → BV-2159 | ✓ |  |
|  |  |  |  | Output → BV-2160 |  |  |
| open | 170 | And | common damper at/above min | Input 1 → BV-2154 |  |  |
|  |  |  |  | Input 2 → BV-2149 |  |  |
|  |  |  |  | Input 3 → BV-2160 |  |  |
|  |  |  |  | Output → BV-2161 |  |  |
| open | 180 | Or | 5.16.4.3/5.16.5.3 min OA open (separate damper) / common damper in minimum OA service | Input 1 → BV-2157 |  |  |
|  |  |  |  | Input 2 → BV-2161 |  |  |
|  |  |  |  | Output → BV-2158 |  |  |
| open | 190 | HLL | min speed guard | High Limit → AV-2317 |  |  |
|  |  |  |  | Input → AV-421 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2320 |  |  |
| open | 200 | HLL | fan speed clamped min..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-404 |  |  |
|  |  |  |  | Low Limit → AV-2320 |  |  |
|  |  |  |  | Output → AV-2321 |  |  |
| open | 210 | HLL | min speed (guarded) | High Limit → AV-2317 |  |  |
|  |  |  |  | Input → AV-421 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2322 |  |  |
| open | — | Output | MRA-P return damper threshold | In → AV-2323 | | |
| open | 220 | 2P-LC | MRA-P scale 95 % @100 % speed .. 20 % @min | Input → AV-2321 |  |  |
|  |  |  |  | OUT1 → AV-2308 |  |  |
|  |  |  |  | IN1 → 100 |  |  |
|  |  |  |  | OUT2 → AV-2309 |  |  |
|  |  |  |  | IN2 → AV-2322 |  |  |
|  |  |  |  | Output → AV-2324 |  |  |
| open | 230 | Switch | 5.16.4.4.a.1/b.2 MRA-P (100 % when not calculated) | Control → BV-2157 |  |  |
|  |  |  |  | ON → AV-2324 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2323 |  |  |
| open | — | Output | MOA-P economizer damper threshold | In → AV-2325 | | |
| open | 240 | 2P-LC | MOA-P scale 5 % @100 % speed .. 80 % @min | Input → AV-2321 |  |  |
|  |  |  |  | OUT1 → AV-2310 |  |  |
|  |  |  |  | IN1 → 100 |  |  |
|  |  |  |  | OUT2 → AV-2311 |  |  |
|  |  |  |  | IN2 → AV-2322 |  |  |
|  |  |  |  | Output → AV-2326 |  |  |
| open | 250 | Switch | 5.16.4.4.b.1 MOA-P (0 % when not calculated) | Control → BV-2157 |  |  |
|  |  |  |  | ON → AV-2326 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2325 |  |  |
| enable | 260 | And | Occupied, high limit exceeded | Input 1 → BV-400 |  |  |
|  |  |  |  | Input 2 → BV-2105 |  |  |
|  |  |  |  | Input 3 → BV-2148 |  |  |
|  |  |  |  | Output → BV-2162 |  |  |
| enable | 270 | DOM | 5.16.4.4.a.2.i high limit exceeded 10 min | Delay (sec) → AV-2305 |  |  |
|  |  |  |  | Input → BV-2162 |  |  |
|  |  |  |  | Output → BV-2163 |  |  |
| enable | 280 | Within | return damper > MRA-P (<=) | High Limit → AV-2323 |  |  |
|  |  |  |  | Input → AV-2303 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2164 |  |  |
| enable | 290 | Transfer | return damper > MRA-P | Input → BV-2164 | ✓ |  |
|  |  |  |  | Output → BV-2165 |  |  |
| enable | 300 | Within | economizer damper < MOA-P (<=) | High Limit → AV-2304 |  |  |
|  |  |  |  | Input → AV-2325 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2166 |  |  |
| enable | 310 | Transfer | economizer damper < MOA-P | Input → BV-2166 | ✓ |  |
|  |  |  |  | Output → BV-2167 |  |  |
| enable | 320 | Switch | condition ii: return > MRA-P (return fan) / economizer < MOA-P (relief) | Control → BV-2153 |  |  |
|  |  |  |  | ON → BV-2165 |  |  |
|  |  |  |  | OFF → BV-2167 |  |  |
|  |  |  |  | Output → BV-2168 |  |  |
| enable | 330 | And | Occupied, min OA open, condition ii | Input 1 → BV-400 |  |  |
|  |  |  |  | Input 2 → BV-2158 |  |  |
|  |  |  |  | Input 3 → BV-2168 |  |  |
|  |  |  |  | Input 4 → BV-2148 |  |  |
|  |  |  |  | Output → BV-2169 |  |  |
| enable | 340 | DOM | 5.16.4.4.a.2.ii / b.3.ii for 10 min | Delay (sec) → AV-2305 |  |  |
|  |  |  |  | Input → BV-2169 |  |  |
|  |  |  |  | Output → BV-2170 |  |  |
| enable | 350 | Or | enable condition | Input 1 → BV-2163 |  |  |
|  |  |  |  | Input 2 → BV-2170 |  |  |
|  |  |  |  | Output → BV-2171 |  |  |
| enable | 360 | Subtraction | MRA-P - margin | Input 1 → AV-2323 |  |  |
|  |  |  |  | Input 2 → AV-2312 |  |  |
|  |  |  |  | Output → AV-2327 |  |  |
| enable | 370 | Within | return damper 10 % below MRA-P (<=) | High Limit → AV-2303 |  |  |
|  |  |  |  | Input → AV-2327 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2172 |  |  |
| enable | 380 | Transfer | return damper 10 % below MRA-P | Input → BV-2172 | ✓ |  |
|  |  |  |  | Output → BV-2173 |  |  |
| enable | 390 | Or | min damper closed or return 10 % below MRA-P | Input 1 → BV-2158 | ✓ |  |
|  |  |  |  | Input 2 → BV-2173 |  |  |
|  |  |  |  | Output → BV-2174 |  |  |
| enable | 400 | And | disable conditions i and ii | Input 1 → BV-2148 |  |  |
|  |  |  |  | Input 2 → BV-2105 | ✓ |  |
|  |  |  |  | Input 3 → BV-2174 |  |  |
|  |  |  |  | Output → BV-2175 |  |  |
| enable | 410 | DOM | 5.16.4.4.a.4 / b.5 disable conditions for 10 min | Delay (sec) → AV-2305 |  |  |
|  |  |  |  | Input → BV-2175 |  |  |
|  |  |  |  | Output → BV-2176 |  |  |
| enable | — | Output | Minimum OA control enabled (5.16.4.4 / 5.16.5.4) | In → BV-2177 | | |
| enable | 420 | And | enable and Occupied | Input 1 → BV-2171 |  |  |
|  |  |  |  | Input 2 → BV-400 |  |  |
|  |  |  |  | Output → BV-2178 |  |  |
| enable | 430 | Or | not Occupied or disable 10 min | Input 1 → BV-400 | ✓ |  |
|  |  |  |  | Input 2 → BV-2176 |  |  |
|  |  |  |  | Output → BV-2179 |  |  |
| enable | 440 | Latch | 5.16.4.4.a.2/.4 minimum outdoor air control enabled (disable wins) | SET → BV-2178 |  |  |
|  |  |  |  | RESET → BV-2179 |  |  |
|  |  |  |  | Output → BV-2177 |  |  |
| sequence | 450 | DOM | 5.16.4.4.a.3.ii wait 15 s | Delay (sec) → AV-2306 |  |  |
|  |  |  |  | Input → BV-2177 |  |  |
|  |  |  |  | Output → BV-2180 |  |  |
| sequence | 460 | DOM | 5.16.4.4.a.3.iii wait 3 minutes | Delay (sec) → AV-2307 |  |  |
|  |  |  |  | Input → BV-2180 |  |  |
|  |  |  |  | Output → BV-2181 |  |  |
| sequence | — | Output | Min OA control: close economizer damper | In → BV-2182 | | |
| sequence | 470 | And | 5.16.4.4.a.3.ii economizer damper closed (stays closed while enabled) | Input 1 → BV-2180 |  |  |
|  |  |  |  | Input 2 → BV-2177 |  |  |
|  |  |  |  | Output → BV-2182 |  |  |
| sequence | 480 | And | 5.16.4.4.a.3.i return damper fully open until released | Input 1 → BV-2177 |  |  |
|  |  |  |  | Input 2 → BV-2181 | ✓ |  |
|  |  |  |  | Output → BV-2183 |  |  |
| sequence | 490 | And | released: MaxRA-P loop runs | Input 1 → BV-2177 |  |  |
|  |  |  |  | Input 2 → BV-2181 |  |  |
|  |  |  |  | Output → BV-2184 |  |  |
| sequence | 500 | Switch | 5.16.4.4.a.3.iv MaxRA-P loop 100 -> 0 % Ki gated | Control → BV-2184 |  |  |
|  |  |  |  | ON → AV-2314 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2328 |  |  |
| sequence | 510 | PID | 5.16.4.4.a.3.iv MaxRA-P loop 100 -> 0 % PID (E = pv - sp) | Kp → AV-2313 |  |  |
|  |  |  |  | Ki → AV-2328 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-2318 |  |  |
|  |  |  |  | FB → AV-2319 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 50.0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-2329 |  |  |
| sequence | 520 | Switch | 5.16.4.4.a.3.iv MaxRA-P loop 100 -> 0 % output (init when disabled) | Control → BV-2184 |  |  |
|  |  |  |  | ON → AV-2329 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2330 |  |  |
| common_damper | 530 | And | 5.16.6.3.a loop enabled: fan proven ON, Occupied | Input 1 → BV-400 |  |  |
|  |  |  |  | Input 2 → BV-407 |  |  |
|  |  |  |  | Input 3 → BV-2149 |  |  |
|  |  |  |  | Output → BV-2185 |  |  |
| common_damper | 540 | Switch | 5.16.6.3.b.1 direct-acting loop -> MaxRA-P Ki gated | Control → BV-2185 |  |  |
|  |  |  |  | ON → AV-2316 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2331 |  |  |
| common_damper | 550 | PID | 5.16.6.3.b.1 direct-acting loop -> MaxRA-P PID (E = pv - sp) | Kp → AV-2315 |  |  |
|  |  |  |  | Ki → AV-2331 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-2186 |  |  |
|  |  |  |  | FB → AV-2301 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → 50.0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-2332 |  |  |
| common_damper | 560 | Switch | 5.16.6.3.b.1 direct-acting loop -> MaxRA-P output (init when disabled) | Control → BV-2185 |  |  |
|  |  |  |  | ON → AV-2332 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2333 |  |  |
| common_damper | 570 | Switch | 5.16.6.3.c.1 reverse-acting loop -> MinOA-P / MaxRA-P (Figure 5.16.6.3) Ki gated | Control → BV-2185 |  |  |
|  |  |  |  | ON → AV-2316 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2334 |  |  |
| common_damper | 580 | PID | 5.16.6.3.c.1 reverse-acting loop -> MinOA-P / MaxRA-P (Figure 5.16.6.3) PID (E = sp - pv) | Kp → AV-2315 |  |  |
|  |  |  |  | Ki → AV-2334 |  |  |
|  |  |  |  | Kd → 0 |  |  |
|  |  |  |  | SP → AV-2301 |  |  |
|  |  |  |  | FB → AV-2186 |  |  |
|  |  |  |  | I max → 50 |  |  |
|  |  |  |  | I lim → 50 |  |  |
|  |  |  |  | STUP → -50.0 |  |  |
|  |  |  |  | Reset → 0 |  |  |
|  |  |  |  | Output → AV-2335 |  |  |
| common_damper | 590 | Switch | 5.16.6.3.c.1 reverse-acting loop -> MinOA-P / MaxRA-P (Figure 5.16.6.3) output (init when disabled) | Control → BV-2185 |  |  |
|  |  |  |  | ON → AV-2335 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2336 |  |  |
| common_damper | 600 | And | Occupied, high limit exceeded, common damper | Input 1 → BV-400 |  |  |
|  |  |  |  | Input 2 → BV-2105 |  |  |
|  |  |  |  | Input 3 → BV-2149 |  |  |
|  |  |  |  | Output → BV-2186 |  |  |
| common_damper | 610 | DOM | 5.16.6.3.b.2/c.2 exceeded 10 min | Delay (sec) → AV-2305 |  |  |
|  |  |  |  | Input → BV-2186 |  |  |
|  |  |  |  | Output → BV-2187 |  |  |
| common_damper | 620 | And | not exceeded, common damper | Input 1 → BV-2105 | ✓ |  |
|  |  |  |  | Input 2 → BV-2149 |  |  |
|  |  |  |  | Output → BV-2188 |  |  |
| common_damper | 630 | DOM | 5.16.6.3.b.3/c.3 not exceeded 10 min | Delay (sec) → AV-2305 |  |  |
|  |  |  |  | Input → BV-2188 |  |  |
|  |  |  |  | Output → BV-2189 |  |  |
| common_damper | 640 | Or | not exceeded 10 min or not Occupied | Input 1 → BV-2189 |  |  |
|  |  |  |  | Input 2 → BV-400 | ✓ |  |
|  |  |  |  | Output → BV-2190 |  |  |
| common_damper | 650 | Latch | direct damper control active (5.16.6.3) | SET → BV-2187 |  |  |
|  |  |  |  | RESET → BV-2190 |  |  |
|  |  |  |  | Output → BV-2191 |  |  |
| common_damper | 660 | And | relief, direct control | Input 1 → BV-2191 |  |  |
|  |  |  |  | Input 2 → BV-2153 | ✓ |  |
|  |  |  |  | Output → BV-2192 |  |  |
| common_damper | 670 | DOM | 5.16.6.3.c.2.ii wait 15 s | Delay (sec) → AV-2306 |  |  |
|  |  |  |  | Input → BV-2192 |  |  |
|  |  |  |  | Output → BV-2193 |  |  |
| common_damper | 680 | DOM | 5.16.6.3.c.2.iii wait 3 minutes | Delay (sec) → AV-2307 |  |  |
|  |  |  |  | Input → BV-2193 |  |  |
|  |  |  |  | Output → BV-2194 |  |  |
| common_damper | 690 | 2P-LC | MinOA-P: 0 % @0 .. 100 % @50 % output | Input → AV-2336 |  |  |
|  |  |  |  | OUT1 → 0 |  |  |
|  |  |  |  | IN1 → 0 |  |  |
|  |  |  |  | OUT2 → 100 |  |  |
|  |  |  |  | IN2 → 50 |  |  |
|  |  |  |  | Output → AV-2337 |  |  |
| common_damper | 700 | HLL | Figure 5.16.6.3 MinOA-P | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2337 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2338 |  |  |
| common_damper | 710 | 2P-LC | MaxRA-P: 100 % @50 .. 0 % @100 % output | Input → AV-2336 |  |  |
|  |  |  |  | OUT1 → 100 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → 0 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-2339 |  |  |
| common_damper | 720 | HLL | Figure 5.16.6.3 MaxRA-P | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2339 |  |  |
|  |  |  |  | Low Limit → 0 |  |  |
|  |  |  |  | Output → AV-2340 |  |  |
| outputs | — | Output | Return air damper maximum position MaxRA-P | In → AV-2341 | | |
| outputs | 730 | Switch | common damper: MaxRA-P by unit type | Control → BV-2153 |  |  |
|  |  |  |  | ON → AV-2333 |  |  |
|  |  |  |  | OFF → AV-2340 |  |  |
|  |  |  |  | Output → AV-2342 |  |  |
| outputs | 740 | Switch | separate damper: loop or 100 % | Control → BV-2184 |  |  |
|  |  |  |  | ON → AV-2330 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2343 |  |  |
| outputs | 750 | Switch | common damper disabled: 100 % | Control → BV-2185 |  |  |
|  |  |  |  | ON → AV-2342 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2344 |  |  |
| outputs | 760 | Switch | MaxRA-P (5.16.2.3 / 5.16.4-6) | Control → BV-2148 |  |  |
|  |  |  |  | ON → AV-2343 |  |  |
|  |  |  |  | OFF → AV-2344 |  |  |
|  |  |  |  | Output → AV-2341 |  |  |
| outputs | — | Output | Economizer damper minimum position MinOA-P | In → AV-2345 | | |
| outputs | 770 | Multiplication | MinOA-P loop value when enabled | Input → AV-2338 |  |  |
|  |  |  |  | Multiplier → BV-2185 |  |  |
|  |  |  |  | Output → AV-2346 |  |  |
| outputs | 780 | Switch | return fan: 0 | Control → BV-2153 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2346 |  |  |
|  |  |  |  | Output → AV-2347 |  |  |
| outputs | 790 | Switch | MinOA-P: 0 % for separate damper (5.16.2.3.b.2) | Control → BV-2148 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-2347 |  |  |
|  |  |  |  | Output → AV-2345 |  |  |
| outputs | — | Output | Economizer damper maximum position MaxOA-P | In → AV-2348 | | |
| outputs | 800 | And | relief: 15 s elapsed | Input 1 → BV-2191 |  |  |
|  |  |  |  | Input 2 → BV-2193 |  |  |
|  |  |  |  | Output → BV-2195 |  |  |
| outputs | 810 | Switch | 5.16.6.3.c.2.ii MaxOA-P = MinOA-P | Control → BV-2195 |  |  |
|  |  |  |  | ON → AV-2345 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2349 |  |  |
| outputs | 820 | Switch | return fan common damper: economizer stays open | Control → BV-2153 |  |  |
|  |  |  |  | ON → 100 |  |  |
|  |  |  |  | OFF → AV-2349 |  |  |
|  |  |  |  | Output → AV-2350 |  |  |
| outputs | 830 | Switch | MaxOA-P (5.16.6.3) | Control → BV-2148 |  |  |
|  |  |  |  | ON → 100 |  |  |
|  |  |  |  | OFF → AV-2350 |  |  |
|  |  |  |  | Output → AV-2348 |  |  |
| outputs | — | Output | Return damper forced fully open (min OA control sequence) | In → BV-2196 | | |
| outputs | 840 | And | 5.16.6.3.c.2.i/iii return fully open until 3 min | Input 1 → BV-2191 |  |  |
|  |  |  |  | Input 2 → BV-2153 | ✓ |  |
|  |  |  |  | Input 3 → BV-2194 | ✓ |  |
|  |  |  |  | Output → BV-2197 |  |  |
| outputs | 850 | Switch | return damper forced open | Control → BV-2148 |  |  |
|  |  |  |  | ON → BV-2183 |  |  |
|  |  |  |  | OFF → BV-2197 |  |  |
|  |  |  |  | Output → BV-2196 |  |  |
| outputs | — | Output | Return damper directly controlled to MaxRA-P | In → BV-2198 | | |
| outputs | 860 | And | relief: after 3 min | Input 1 → BV-2191 |  |  |
|  |  |  |  | Input 2 → BV-2194 |  |  |
|  |  |  |  | Output → BV-2199 |  |  |
| outputs | 870 | Switch | direct control by unit type | Control → BV-2153 |  |  |
|  |  |  |  | ON → BV-2191 |  |  |
|  |  |  |  | OFF → BV-2199 |  |  |
|  |  |  |  | Output → BV-2200 |  |  |
| outputs | 880 | Switch | 5.16.6.3.b.2 / c.2.iii return damper = MaxRA-P | Control → BV-2148 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → BV-2200 |  |  |
|  |  |  |  | Output → BV-2198 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_minoa_* | scaling, enable/disable timers, sequence timing, Figure 5.16.6.3 points |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- Loop gains are placeholders (the standard gives none).
- 5.16.5.4.a.4.i prints 'are exceeded' for the disable condition; implemented as 'not exceeded' (see matrix Note).
- Return-fan common-damper loop: initial output 100 % (5.1.3 neutral) although 5.16.6.3.a says output zero when disabled (see matrix Note).
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
