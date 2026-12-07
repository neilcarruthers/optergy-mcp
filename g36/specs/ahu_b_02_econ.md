# g36_ahub_econ - Economizer high limits (ASHRAE 90.1-2019 / Title 24-2019)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.1.17.1-.3, 3.1.4.3, 5.1.5.1   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_econ.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 150   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 3.1.4.3 / 5.1.17.1 | p.11-12, 52 | Parameters: code basis (1 = 90.1, 2 = Title 24), climate zone code, high-limit device type 1..5. Setpoints are selected automatically from the tables. |
| 5.1.17.2 fixed dry bulb | p.53 | 90.1: TOA > 24 C in 1b,2b,3b,3c,4b,4c,5b,5c,6b,7,8; > 21 C in 5a,6a; > 18 C in 1a,2a,3a,4a. |
| 5.1.17.2 differential dry bulb | p.53 | 90.1: TOA > TRA, allowed only in 1b,2b,3b,3c,4b,4c,5a,5b,5c,6a,6b,7,8. |
| 5.1.17.2 enthalpy rows | p.53 | Fixed enthalpy + fixed DB: hOA > 66 kJ/kg or TOA > 24 C (all zones). Differential enthalpy + fixed DB: hOA > hRA or TOA > 24 C. |
| 5.1.17.3 | p.53 | Title 24: fixed DB 24 C (CZ 1,3,5,11-16), 23 C (2,4,10), 22 C (6,8,9), 21 C (7); differential DB TOA > TRA - 0/1/2/3 K by the same groups; fixed enthalpy as above; no differential enthalpy. |
| 3.1.4.3.a.2.iii | p.11 | Device 3 = fixed DB + differential DB: economizer OFF when either is exceeded. |
| 5.1.17.1 (config) | p.52 | A device/zone pairing the table does not allow ('Allowed only in these zones') sets cfg_err and locks the economizer out (fail safe: implementation). |
| 5.1.5.1 | p.41 | AHU-intake OAT valid only with the supply fan proven ON and the AHU in Occupied, Cooldown or Setup mode (modes with the economizer enabled). |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-400 | IN (shared) | AHU mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 |  |
| AV-406 | IN (shared) | Outdoor air temperature | C | 10 | 4.6 AI: outdoor air temperature |
| AV-2217 | IN | Return air temperature | C | 23 |  |
| AV-2218 | IN | Outdoor air enthalpy (external Enthalpy block) | kJ/kg | 0 | enthalpy block not in catalogue: compute outside (PT Enthalpy) - UNCONFIRMED units |
| AV-2219 | IN | Return air enthalpy (external Enthalpy block) | kJ/kg | 0 |  |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| AV-2220 | PAR | Economizer code basis (1 = ASHRAE 90.1-2019, 2 = Title 24-2019) (Default Value - 1) |  | 1 | 3.1.4.3 (engineer) |
| AV-2221 | PAR | Climate zone code (ASHRAE: 11=1a 12=1b ... 70=7 80=8; Title 24: 1..16) (Default Value - 52) |  | 52 | 3.1.4.3.a.1 / b.1 |
| AV-2222 | PAR | High-limit device (1 fixed DB, 2 diff DB, 3 fixed+diff DB, 4 fixed enth+DB, 5 diff enth+DB) (Default Value - 1) |  | 1 | 3.1.4.3.a.2 / b.2 |
| AV-2223 | PAR | High-limit exit deadband (0 = none, as standard) (Default Value - 0 K) | K | 0 | 5.1.17 gives no hysteresis; default 0 = literal |
| BV-2091 | OUT | Economizer high-limit configuration invalid (economizer locked out) |  |  |  |
| BV-2105 | OUT | Economizer high-limit conditions exceeded (5.1.17) |  |  |  |
| BV-2110 | OUT | AHU OAT sensor valid (5.1.5.1) |  |  |  |
| AV-2224 | scratch | CZ 1b |  |  |  |
| AV-2225 | scratch | CZ 2b |  |  |  |
| AV-2226 | scratch | CZ 3b |  |  |  |
| AV-2227 | scratch | CZ 3c |  |  |  |
| AV-2228 | scratch | CZ 4b |  |  |  |
| AV-2229 | scratch | CZ 4c |  |  |  |
| AV-2230 | scratch | CZ 5b |  |  |  |
| AV-2231 | scratch | CZ 5c |  |  |  |
| AV-2232 | scratch | CZ 6b |  |  |  |
| AV-2233 | scratch | CZ 7 |  |  |  |
| AV-2234 | scratch | CZ 8 |  |  |  |
| AV-2235 | scratch | CZ 5a |  |  |  |
| AV-2236 | scratch | CZ 6a |  |  |  |
| AV-2237 | scratch | CZ 1a |  |  |  |
| AV-2238 | scratch | CZ 2a |  |  |  |
| AV-2239 | scratch | CZ 3a |  |  |  |
| AV-2240 | scratch | CZ 4a |  |  |  |
| AV-2241 | scratch | 90.1 fixed DB limit part |  |  |  |
| AV-2242 | scratch | 90.1 fixed DB limit part |  |  |  |
| AV-2243 | scratch | 90.1 fixed DB limit |  |  |  |
| AV-2244 | scratch | CA CZ 1 |  |  |  |
| AV-2245 | scratch | CA CZ 3 |  |  |  |
| AV-2246 | scratch | CA CZ 5 |  |  |  |
| AV-2247 | scratch | CA CZ 11 |  |  |  |
| AV-2248 | scratch | CA CZ 12 |  |  |  |
| AV-2249 | scratch | CA CZ 13 |  |  |  |
| AV-2250 | scratch | CA CZ 14 |  |  |  |
| AV-2251 | scratch | CA CZ 15 |  |  |  |
| AV-2252 | scratch | CA CZ 16 |  |  |  |
| AV-2253 | scratch | CA CZ 2 |  |  |  |
| AV-2254 | scratch | CA CZ 4 |  |  |  |
| AV-2255 | scratch | CA CZ 10 |  |  |  |
| AV-2256 | scratch | CA CZ 6 |  |  |  |
| AV-2257 | scratch | CA CZ 8 |  |  |  |
| AV-2258 | scratch | CA CZ 9 |  |  |  |
| AV-2259 | scratch | CA CZ 7 |  |  |  |
| AV-2260 | scratch | Title 24 fixed DB limit |  |  |  |
| AV-2261 | scratch | fixed dry-bulb limit by code and zone |  |  |  |
| AV-2262 | scratch | CA CZ 2 offset |  |  |  |
| AV-2263 | scratch | CA CZ 4 offset |  |  |  |
| AV-2264 | scratch | CA CZ 10 offset |  |  |  |
| AV-2265 | scratch | CA CZ 6 offset |  |  |  |
| AV-2266 | scratch | CA CZ 8 offset |  |  |  |
| AV-2267 | scratch | CA CZ 9 offset |  |  |  |
| AV-2268 | scratch | CA CZ 7 offset |  |  |  |
| AV-2269 | scratch | Title 24 differential offset |  |  |  |
| AV-2270 | scratch | differential offset (0 for 90.1) |  |  |  |
| AV-2271 | scratch | TRA - offset |  |  |  |
| BV-2009 | scratch | basis is 90.1 |  |  |  |
| BV-2010 | scratch | basis is Title 24 |  |  |  |
| BV-2011 | scratch | == 12 |  |  |  |
| BV-2012 | scratch | == 22 |  |  |  |
| BV-2013 | scratch | == 32 |  |  |  |
| BV-2014 | scratch | == 33 |  |  |  |
| BV-2015 | scratch | == 42 |  |  |  |
| BV-2016 | scratch | == 43 |  |  |  |
| BV-2017 | scratch | == 52 |  |  |  |
| BV-2018 | scratch | == 53 |  |  |  |
| BV-2019 | scratch | == 62 |  |  |  |
| BV-2020 | scratch | == 70 |  |  |  |
| BV-2021 | scratch | == 80 |  |  |  |
| BV-2022 | scratch | == 51 |  |  |  |
| BV-2023 | scratch | == 61 |  |  |  |
| BV-2024 | scratch | == 11 |  |  |  |
| BV-2025 | scratch | == 21 |  |  |  |
| BV-2026 | scratch | == 31 |  |  |  |
| BV-2027 | scratch | == 41 |  |  |  |
| BV-2028 | scratch | == 1 |  |  |  |
| BV-2029 | scratch | == 3 |  |  |  |
| BV-2030 | scratch | == 5 |  |  |  |
| BV-2031 | scratch | == 11 |  |  |  |
| BV-2032 | scratch | == 12 |  |  |  |
| BV-2033 | scratch | == 13 |  |  |  |
| BV-2034 | scratch | == 14 |  |  |  |
| BV-2035 | scratch | == 15 |  |  |  |
| BV-2036 | scratch | == 16 |  |  |  |
| BV-2037 | scratch | == 2 |  |  |  |
| BV-2038 | scratch | == 4 |  |  |  |
| BV-2039 | scratch | == 10 |  |  |  |
| BV-2040 | scratch | == 6 |  |  |  |
| BV-2041 | scratch | == 8 |  |  |  |
| BV-2042 | scratch | == 9 |  |  |  |
| BV-2043 | scratch | == 7 |  |  |  |
| BV-2044 | scratch | == 2 |  |  |  |
| BV-2045 | scratch | == 4 |  |  |  |
| BV-2046 | scratch | == 10 |  |  |  |
| BV-2047 | scratch | == 6 |  |  |  |
| BV-2048 | scratch | == 8 |  |  |  |
| BV-2049 | scratch | == 9 |  |  |  |
| BV-2050 | scratch | == 7 |  |  |  |
| BV-2051 | scratch | 90.1 diff allowed zone == 12 |  |  |  |
| BV-2052 | scratch | 90.1 diff allowed zone == 22 |  |  |  |
| BV-2053 | scratch | 90.1 diff allowed zone == 32 |  |  |  |
| BV-2054 | scratch | 90.1 diff allowed zone == 33 |  |  |  |
| BV-2055 | scratch | 90.1 diff allowed zone == 42 |  |  |  |
| BV-2056 | scratch | 90.1 diff allowed zone == 43 |  |  |  |
| BV-2057 | scratch | 90.1 diff allowed zone == 51 |  |  |  |
| BV-2058 | scratch | 90.1 diff allowed zone == 52 |  |  |  |
| BV-2059 | scratch | 90.1 diff allowed zone == 53 |  |  |  |
| BV-2060 | scratch | 90.1 diff allowed zone == 61 |  |  |  |
| BV-2061 | scratch | 90.1 diff allowed zone == 62 |  |  |  |
| BV-2062 | scratch | 90.1 diff allowed zone == 70 |  |  |  |
| BV-2063 | scratch | 90.1 diff allowed zone == 80 |  |  |  |
| BV-2064 | scratch | 90.1 diff allowed zone |  |  |  |
| BV-2065 | scratch | device 1 |  |  |  |
| BV-2066 | scratch | device 2 |  |  |  |
| BV-2067 | scratch | device 3 |  |  |  |
| BV-2068 | scratch | device 4 |  |  |  |
| BV-2069 | scratch | device 5 |  |  |  |
| BV-2070 | scratch | zone-table fixed DB part used (types 1,3) |  |  |  |
| BV-2071 | scratch | 24 C fixed DB part of the enthalpy types (4,5) |  |  |  |
| BV-2072 | scratch | differential DB used (types 2,3) |  |  |  |
| BV-2073 | scratch | diff DB in a disallowed zone |  |  |  |
| BV-2074 | scratch | in set == 1 |  |  |  |
| BV-2075 | scratch | in set == 2 |  |  |  |
| BV-2076 | scratch | in set == 3 |  |  |  |
| BV-2077 | scratch | in set == 4 |  |  |  |
| BV-2078 | scratch | in set == 5 |  |  |  |
| BV-2079 | scratch | in set |  |  |  |
| BV-2080 | scratch | 90.1 invalid |  |  |  |
| BV-2081 | scratch | 90.1 config invalid |  |  |  |
| BV-2082 | scratch | in set == 1 |  |  |  |
| BV-2083 | scratch | in set == 2 |  |  |  |
| BV-2084 | scratch | in set == 3 |  |  |  |
| BV-2085 | scratch | in set == 4 |  |  |  |
| BV-2086 | scratch | in set == 5 |  |  |  |
| BV-2087 | scratch | in set |  |  |  |
| BV-2088 | scratch | T24 invalid |  |  |  |
| BV-2089 | scratch | Title 24 config invalid |  |  |  |
| BV-2090 | scratch | code basis not selected |  |  |  |
| BV-2092 | scratch | TOA > fixed limit |  |  |  |
| BV-2093 | scratch | TOA > TRA - offset |  |  |  |
| BV-2094 | scratch | hOA > 66 kJ/kg (28 Btu/lb) (<=) |  |  |  |
| BV-2095 | scratch | hOA > 66 kJ/kg (28 Btu/lb) |  |  |  |
| BV-2096 | scratch | hOA > hRA (<=) |  |  |  |
| BV-2097 | scratch | hOA > hRA |  |  |  |
| BV-2098 | scratch | TOA > 24 C (75 F) |  |  |  |
| BV-2099 | scratch | fixed DB exceeded |  |  |  |
| BV-2100 | scratch | 24 C exceeded (enthalpy types) |  |  |  |
| BV-2101 | scratch | diff DB exceeded |  |  |  |
| BV-2102 | scratch | fixed enthalpy exceeded |  |  |  |
| BV-2103 | scratch | diff enthalpy exceeded |  |  |  |
| BV-2104 | scratch | any high-limit condition |  |  |  |
| BV-2106 | scratch | mode with economizer enabled (Occ/Cooldown/Setup) == 1 |  |  |  |
| BV-2107 | scratch | mode with economizer enabled (Occ/Cooldown/Setup) == 3 |  |  |  |
| BV-2108 | scratch | mode with economizer enabled (Occ/Cooldown/Setup) == 5 |  |  |  |
| BV-2109 | scratch | mode with economizer enabled (Occ/Cooldown/Setup) |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 130 (seq 10-1300) |
| conditions | 15 (seq 1310-1450) |
| oat_valid | 5 (seq 1460-1500) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | AHU mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-400 | | |
| main | — | Input | Outdoor air temperature | Output → AV-406 | | |
| main | — | Input | Return air temperature | Output → AV-2217 | | |
| main | — | Input | Outdoor air enthalpy (external Enthalpy block) | Output → AV-2218 | | |
| main | — | Input | Return air enthalpy (external Enthalpy block) | Output → AV-2219 | | |
| main | — | Input | Economizer code basis (1 = ASHRAE 90.1-2019, 2 = Title 24-2019) (Default Value - 1) | Output → AV-2220 | | |
| main | — | Input | Climate zone code (ASHRAE: 11=1a 12=1b ... 70=7 80=8; Title 24: 1..16) (Default Value - 52) | Output → AV-2221 | | |
| main | — | Input | High-limit device (1 fixed DB, 2 diff DB, 3 fixed+diff DB, 4 fixed enth+DB, 5 diff enth+DB) (Default Value - 1) | Output → AV-2222 | | |
| main | — | Input | High-limit exit deadband (0 = none, as standard) (Default Value - 0) | Output → AV-2223 | | |
| main | 10 | Within | basis is 90.1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2220 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2009 |  |  |
| main | 20 | Within | basis is Title 24 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2220 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2010 |  |  |
| main | 30 | Within | == 12 | High Limit → 12 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 12 |  |  |
|  |  |  |  | Output → BV-2011 |  |  |
| main | 40 | Multiplication | CZ 1b | Input → BV-2011 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2224 |  |  |
| main | 50 | Within | == 22 | High Limit → 22 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 22 |  |  |
|  |  |  |  | Output → BV-2012 |  |  |
| main | 60 | Multiplication | CZ 2b | Input → BV-2012 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2225 |  |  |
| main | 70 | Within | == 32 | High Limit → 32 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 32 |  |  |
|  |  |  |  | Output → BV-2013 |  |  |
| main | 80 | Multiplication | CZ 3b | Input → BV-2013 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2226 |  |  |
| main | 90 | Within | == 33 | High Limit → 33 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 33 |  |  |
|  |  |  |  | Output → BV-2014 |  |  |
| main | 100 | Multiplication | CZ 3c | Input → BV-2014 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2227 |  |  |
| main | 110 | Within | == 42 | High Limit → 42 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 42 |  |  |
|  |  |  |  | Output → BV-2015 |  |  |
| main | 120 | Multiplication | CZ 4b | Input → BV-2015 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2228 |  |  |
| main | 130 | Within | == 43 | High Limit → 43 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 43 |  |  |
|  |  |  |  | Output → BV-2016 |  |  |
| main | 140 | Multiplication | CZ 4c | Input → BV-2016 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2229 |  |  |
| main | 150 | Within | == 52 | High Limit → 52 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 52 |  |  |
|  |  |  |  | Output → BV-2017 |  |  |
| main | 160 | Multiplication | CZ 5b | Input → BV-2017 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2230 |  |  |
| main | 170 | Within | == 53 | High Limit → 53 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 53 |  |  |
|  |  |  |  | Output → BV-2018 |  |  |
| main | 180 | Multiplication | CZ 5c | Input → BV-2018 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2231 |  |  |
| main | 190 | Within | == 62 | High Limit → 62 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 62 |  |  |
|  |  |  |  | Output → BV-2019 |  |  |
| main | 200 | Multiplication | CZ 6b | Input → BV-2019 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2232 |  |  |
| main | 210 | Within | == 70 | High Limit → 70 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 70 |  |  |
|  |  |  |  | Output → BV-2020 |  |  |
| main | 220 | Multiplication | CZ 7 | Input → BV-2020 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2233 |  |  |
| main | 230 | Within | == 80 | High Limit → 80 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 80 |  |  |
|  |  |  |  | Output → BV-2021 |  |  |
| main | 240 | Multiplication | CZ 8 | Input → BV-2021 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2234 |  |  |
| main | 250 | Within | == 51 | High Limit → 51 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 51 |  |  |
|  |  |  |  | Output → BV-2022 |  |  |
| main | 260 | Multiplication | CZ 5a | Input → BV-2022 |  |  |
|  |  |  |  | Multiplier → 21 |  |  |
|  |  |  |  | Output → AV-2235 |  |  |
| main | 270 | Within | == 61 | High Limit → 61 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 61 |  |  |
|  |  |  |  | Output → BV-2023 |  |  |
| main | 280 | Multiplication | CZ 6a | Input → BV-2023 |  |  |
|  |  |  |  | Multiplier → 21 |  |  |
|  |  |  |  | Output → AV-2236 |  |  |
| main | 290 | Within | == 11 | High Limit → 11 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 11 |  |  |
|  |  |  |  | Output → BV-2024 |  |  |
| main | 300 | Multiplication | CZ 1a | Input → BV-2024 |  |  |
|  |  |  |  | Multiplier → 18 |  |  |
|  |  |  |  | Output → AV-2237 |  |  |
| main | 310 | Within | == 21 | High Limit → 21 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 21 |  |  |
|  |  |  |  | Output → BV-2025 |  |  |
| main | 320 | Multiplication | CZ 2a | Input → BV-2025 |  |  |
|  |  |  |  | Multiplier → 18 |  |  |
|  |  |  |  | Output → AV-2238 |  |  |
| main | 330 | Within | == 31 | High Limit → 31 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 31 |  |  |
|  |  |  |  | Output → BV-2026 |  |  |
| main | 340 | Multiplication | CZ 3a | Input → BV-2026 |  |  |
|  |  |  |  | Multiplier → 18 |  |  |
|  |  |  |  | Output → AV-2239 |  |  |
| main | 350 | Within | == 41 | High Limit → 41 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 41 |  |  |
|  |  |  |  | Output → BV-2027 |  |  |
| main | 360 | Multiplication | CZ 4a | Input → BV-2027 |  |  |
|  |  |  |  | Multiplier → 18 |  |  |
|  |  |  |  | Output → AV-2240 |  |  |
| main | 370 | Addition | 90.1 fixed DB limit part | Input 1 → AV-2224 |  |  |
|  |  |  |  | Input 2 → AV-2225 |  |  |
|  |  |  |  | Input 3 → AV-2226 |  |  |
|  |  |  |  | Input 4 → AV-2227 |  |  |
|  |  |  |  | Input 5 → AV-2228 |  |  |
|  |  |  |  | Input 6 → AV-2229 |  |  |
|  |  |  |  | Input 7 → AV-2230 |  |  |
|  |  |  |  | Input 8 → AV-2231 |  |  |
|  |  |  |  | Input 9 → AV-2232 |  |  |
|  |  |  |  | Output → AV-2241 |  |  |
| main | 380 | Addition | 90.1 fixed DB limit part | Input 1 → AV-2233 |  |  |
|  |  |  |  | Input 2 → AV-2234 |  |  |
|  |  |  |  | Input 3 → AV-2235 |  |  |
|  |  |  |  | Input 4 → AV-2236 |  |  |
|  |  |  |  | Input 5 → AV-2237 |  |  |
|  |  |  |  | Input 6 → AV-2238 |  |  |
|  |  |  |  | Input 7 → AV-2239 |  |  |
|  |  |  |  | Input 8 → AV-2240 |  |  |
|  |  |  |  | Output → AV-2242 |  |  |
| main | 390 | Addition | 90.1 fixed DB limit | Input 1 → AV-2241 |  |  |
|  |  |  |  | Input 2 → AV-2242 |  |  |
|  |  |  |  | Output → AV-2243 |  |  |
| main | 400 | Within | == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2028 |  |  |
| main | 410 | Multiplication | CA CZ 1 | Input → BV-2028 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2244 |  |  |
| main | 420 | Within | == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2029 |  |  |
| main | 430 | Multiplication | CA CZ 3 | Input → BV-2029 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2245 |  |  |
| main | 440 | Within | == 5 | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-2030 |  |  |
| main | 450 | Multiplication | CA CZ 5 | Input → BV-2030 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2246 |  |  |
| main | 460 | Within | == 11 | High Limit → 11 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 11 |  |  |
|  |  |  |  | Output → BV-2031 |  |  |
| main | 470 | Multiplication | CA CZ 11 | Input → BV-2031 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2247 |  |  |
| main | 480 | Within | == 12 | High Limit → 12 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 12 |  |  |
|  |  |  |  | Output → BV-2032 |  |  |
| main | 490 | Multiplication | CA CZ 12 | Input → BV-2032 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2248 |  |  |
| main | 500 | Within | == 13 | High Limit → 13 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 13 |  |  |
|  |  |  |  | Output → BV-2033 |  |  |
| main | 510 | Multiplication | CA CZ 13 | Input → BV-2033 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2249 |  |  |
| main | 520 | Within | == 14 | High Limit → 14 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 14 |  |  |
|  |  |  |  | Output → BV-2034 |  |  |
| main | 530 | Multiplication | CA CZ 14 | Input → BV-2034 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2250 |  |  |
| main | 540 | Within | == 15 | High Limit → 15 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 15 |  |  |
|  |  |  |  | Output → BV-2035 |  |  |
| main | 550 | Multiplication | CA CZ 15 | Input → BV-2035 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2251 |  |  |
| main | 560 | Within | == 16 | High Limit → 16 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 16 |  |  |
|  |  |  |  | Output → BV-2036 |  |  |
| main | 570 | Multiplication | CA CZ 16 | Input → BV-2036 |  |  |
|  |  |  |  | Multiplier → 24 |  |  |
|  |  |  |  | Output → AV-2252 |  |  |
| main | 580 | Within | == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2037 |  |  |
| main | 590 | Multiplication | CA CZ 2 | Input → BV-2037 |  |  |
|  |  |  |  | Multiplier → 23 |  |  |
|  |  |  |  | Output → AV-2253 |  |  |
| main | 600 | Within | == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2038 |  |  |
| main | 610 | Multiplication | CA CZ 4 | Input → BV-2038 |  |  |
|  |  |  |  | Multiplier → 23 |  |  |
|  |  |  |  | Output → AV-2254 |  |  |
| main | 620 | Within | == 10 | High Limit → 10 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 10 |  |  |
|  |  |  |  | Output → BV-2039 |  |  |
| main | 630 | Multiplication | CA CZ 10 | Input → BV-2039 |  |  |
|  |  |  |  | Multiplier → 23 |  |  |
|  |  |  |  | Output → AV-2255 |  |  |
| main | 640 | Within | == 6 | High Limit → 6 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 6 |  |  |
|  |  |  |  | Output → BV-2040 |  |  |
| main | 650 | Multiplication | CA CZ 6 | Input → BV-2040 |  |  |
|  |  |  |  | Multiplier → 22 |  |  |
|  |  |  |  | Output → AV-2256 |  |  |
| main | 660 | Within | == 8 | High Limit → 8 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 8 |  |  |
|  |  |  |  | Output → BV-2041 |  |  |
| main | 670 | Multiplication | CA CZ 8 | Input → BV-2041 |  |  |
|  |  |  |  | Multiplier → 22 |  |  |
|  |  |  |  | Output → AV-2257 |  |  |
| main | 680 | Within | == 9 | High Limit → 9 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 9 |  |  |
|  |  |  |  | Output → BV-2042 |  |  |
| main | 690 | Multiplication | CA CZ 9 | Input → BV-2042 |  |  |
|  |  |  |  | Multiplier → 22 |  |  |
|  |  |  |  | Output → AV-2258 |  |  |
| main | 700 | Within | == 7 | High Limit → 7 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 7 |  |  |
|  |  |  |  | Output → BV-2043 |  |  |
| main | 710 | Multiplication | CA CZ 7 | Input → BV-2043 |  |  |
|  |  |  |  | Multiplier → 21 |  |  |
|  |  |  |  | Output → AV-2259 |  |  |
| main | 720 | Addition | Title 24 fixed DB limit | Input 1 → AV-2244 |  |  |
|  |  |  |  | Input 2 → AV-2245 |  |  |
|  |  |  |  | Input 3 → AV-2246 |  |  |
|  |  |  |  | Input 4 → AV-2247 |  |  |
|  |  |  |  | Input 5 → AV-2248 |  |  |
|  |  |  |  | Input 6 → AV-2249 |  |  |
|  |  |  |  | Input 7 → AV-2250 |  |  |
|  |  |  |  | Input 8 → AV-2251 |  |  |
|  |  |  |  | Input 9 → AV-2252 |  |  |
|  |  |  |  | Input 10 → AV-2253 |  |  |
|  |  |  |  | Input 11 → AV-2254 |  |  |
|  |  |  |  | Input 12 → AV-2255 |  |  |
|  |  |  |  | Input 13 → AV-2256 |  |  |
|  |  |  |  | Input 14 → AV-2257 |  |  |
|  |  |  |  | Input 15 → AV-2258 |  |  |
|  |  |  |  | Input 16 → AV-2259 |  |  |
|  |  |  |  | Output → AV-2260 |  |  |
| main | 730 | Switch | fixed dry-bulb limit by code and zone | Control → BV-2010 |  |  |
|  |  |  |  | ON → AV-2260 |  |  |
|  |  |  |  | OFF → AV-2243 |  |  |
|  |  |  |  | Output → AV-2261 |  |  |
| main | 740 | Within | == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2044 |  |  |
| main | 750 | Multiplication | CA CZ 2 offset | Input → BV-2044 |  |  |
|  |  |  |  | Multiplier → 1 |  |  |
|  |  |  |  | Output → AV-2262 |  |  |
| main | 760 | Within | == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2045 |  |  |
| main | 770 | Multiplication | CA CZ 4 offset | Input → BV-2045 |  |  |
|  |  |  |  | Multiplier → 1 |  |  |
|  |  |  |  | Output → AV-2263 |  |  |
| main | 780 | Within | == 10 | High Limit → 10 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 10 |  |  |
|  |  |  |  | Output → BV-2046 |  |  |
| main | 790 | Multiplication | CA CZ 10 offset | Input → BV-2046 |  |  |
|  |  |  |  | Multiplier → 1 |  |  |
|  |  |  |  | Output → AV-2264 |  |  |
| main | 800 | Within | == 6 | High Limit → 6 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 6 |  |  |
|  |  |  |  | Output → BV-2047 |  |  |
| main | 810 | Multiplication | CA CZ 6 offset | Input → BV-2047 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-2265 |  |  |
| main | 820 | Within | == 8 | High Limit → 8 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 8 |  |  |
|  |  |  |  | Output → BV-2048 |  |  |
| main | 830 | Multiplication | CA CZ 8 offset | Input → BV-2048 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-2266 |  |  |
| main | 840 | Within | == 9 | High Limit → 9 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 9 |  |  |
|  |  |  |  | Output → BV-2049 |  |  |
| main | 850 | Multiplication | CA CZ 9 offset | Input → BV-2049 |  |  |
|  |  |  |  | Multiplier → 2 |  |  |
|  |  |  |  | Output → AV-2267 |  |  |
| main | 860 | Within | == 7 | High Limit → 7 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 7 |  |  |
|  |  |  |  | Output → BV-2050 |  |  |
| main | 870 | Multiplication | CA CZ 7 offset | Input → BV-2050 |  |  |
|  |  |  |  | Multiplier → 3 |  |  |
|  |  |  |  | Output → AV-2268 |  |  |
| main | 880 | Addition | Title 24 differential offset | Input 1 → AV-2262 |  |  |
|  |  |  |  | Input 2 → AV-2263 |  |  |
|  |  |  |  | Input 3 → AV-2264 |  |  |
|  |  |  |  | Input 4 → AV-2265 |  |  |
|  |  |  |  | Input 5 → AV-2266 |  |  |
|  |  |  |  | Input 6 → AV-2267 |  |  |
|  |  |  |  | Input 7 → AV-2268 |  |  |
|  |  |  |  | Output → AV-2269 |  |  |
| main | 890 | Multiplication | differential offset (0 for 90.1) | Input → AV-2269 |  |  |
|  |  |  |  | Multiplier → BV-2010 |  |  |
|  |  |  |  | Output → AV-2270 |  |  |
| main | 900 | Within | 90.1 diff allowed zone == 12 | High Limit → 12 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 12 |  |  |
|  |  |  |  | Output → BV-2051 |  |  |
| main | 910 | Within | 90.1 diff allowed zone == 22 | High Limit → 22 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 22 |  |  |
|  |  |  |  | Output → BV-2052 |  |  |
| main | 920 | Within | 90.1 diff allowed zone == 32 | High Limit → 32 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 32 |  |  |
|  |  |  |  | Output → BV-2053 |  |  |
| main | 930 | Within | 90.1 diff allowed zone == 33 | High Limit → 33 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 33 |  |  |
|  |  |  |  | Output → BV-2054 |  |  |
| main | 940 | Within | 90.1 diff allowed zone == 42 | High Limit → 42 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 42 |  |  |
|  |  |  |  | Output → BV-2055 |  |  |
| main | 950 | Within | 90.1 diff allowed zone == 43 | High Limit → 43 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 43 |  |  |
|  |  |  |  | Output → BV-2056 |  |  |
| main | 960 | Within | 90.1 diff allowed zone == 51 | High Limit → 51 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 51 |  |  |
|  |  |  |  | Output → BV-2057 |  |  |
| main | 970 | Within | 90.1 diff allowed zone == 52 | High Limit → 52 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 52 |  |  |
|  |  |  |  | Output → BV-2058 |  |  |
| main | 980 | Within | 90.1 diff allowed zone == 53 | High Limit → 53 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 53 |  |  |
|  |  |  |  | Output → BV-2059 |  |  |
| main | 990 | Within | 90.1 diff allowed zone == 61 | High Limit → 61 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 61 |  |  |
|  |  |  |  | Output → BV-2060 |  |  |
| main | 1000 | Within | 90.1 diff allowed zone == 62 | High Limit → 62 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 62 |  |  |
|  |  |  |  | Output → BV-2061 |  |  |
| main | 1010 | Within | 90.1 diff allowed zone == 70 | High Limit → 70 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 70 |  |  |
|  |  |  |  | Output → BV-2062 |  |  |
| main | 1020 | Within | 90.1 diff allowed zone == 80 | High Limit → 80 |  |  |
|  |  |  |  | Input → AV-2221 |  |  |
|  |  |  |  | Low Limit → 80 |  |  |
|  |  |  |  | Output → BV-2063 |  |  |
| main | 1030 | Or | 90.1 diff allowed zone | Input 1 → BV-2051 |  |  |
|  |  |  |  | Input 2 → BV-2052 |  |  |
|  |  |  |  | Input 3 → BV-2053 |  |  |
|  |  |  |  | Input 4 → BV-2054 |  |  |
|  |  |  |  | Input 5 → BV-2055 |  |  |
|  |  |  |  | Input 6 → BV-2056 |  |  |
|  |  |  |  | Input 7 → BV-2057 |  |  |
|  |  |  |  | Input 8 → BV-2058 |  |  |
|  |  |  |  | Input 9 → BV-2059 |  |  |
|  |  |  |  | Input 10 → BV-2060 |  |  |
|  |  |  |  | Input 11 → BV-2061 |  |  |
|  |  |  |  | Input 12 → BV-2062 |  |  |
|  |  |  |  | Input 13 → BV-2063 |  |  |
|  |  |  |  | Output → BV-2064 |  |  |
| main | 1040 | Within | device 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2065 |  |  |
| main | 1050 | Within | device 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2066 |  |  |
| main | 1060 | Within | device 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2067 |  |  |
| main | 1070 | Within | device 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2068 |  |  |
| main | 1080 | Within | device 5 | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-2069 |  |  |
| main | 1090 | Or | zone-table fixed DB part used (types 1,3) | Input 1 → BV-2065 |  |  |
|  |  |  |  | Input 2 → BV-2067 |  |  |
|  |  |  |  | Output → BV-2070 |  |  |
| main | 1100 | Or | 24 C fixed DB part of the enthalpy types (4,5) | Input 1 → BV-2068 |  |  |
|  |  |  |  | Input 2 → BV-2069 |  |  |
|  |  |  |  | Output → BV-2071 |  |  |
| main | 1110 | Or | differential DB used (types 2,3) | Input 1 → BV-2066 |  |  |
|  |  |  |  | Input 2 → BV-2067 |  |  |
|  |  |  |  | Output → BV-2072 |  |  |
| main | 1120 | And | diff DB in a disallowed zone | Input 1 → BV-2072 |  |  |
|  |  |  |  | Input 2 → BV-2064 | ✓ |  |
|  |  |  |  | Output → BV-2073 |  |  |
| main | 1130 | Within | in set == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2074 |  |  |
| main | 1140 | Within | in set == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2075 |  |  |
| main | 1150 | Within | in set == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2076 |  |  |
| main | 1160 | Within | in set == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2077 |  |  |
| main | 1170 | Within | in set == 5 | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-2078 |  |  |
| main | 1180 | Or | in set | Input 1 → BV-2074 |  |  |
|  |  |  |  | Input 2 → BV-2075 |  |  |
|  |  |  |  | Input 3 → BV-2076 |  |  |
|  |  |  |  | Input 4 → BV-2077 |  |  |
|  |  |  |  | Input 5 → BV-2078 |  |  |
|  |  |  |  | Output → BV-2079 |  |  |
| main | 1190 | Or | 90.1 invalid | Input 1 → BV-2073 |  |  |
|  |  |  |  | Input 2 → BV-2079 | ✓ |  |
|  |  |  |  | Output → BV-2080 |  |  |
| main | 1200 | And | 90.1 config invalid | Input 1 → BV-2009 |  |  |
|  |  |  |  | Input 2 → BV-2080 |  |  |
|  |  |  |  | Output → BV-2081 |  |  |
| main | 1210 | Within | in set == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2082 |  |  |
| main | 1220 | Within | in set == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2083 |  |  |
| main | 1230 | Within | in set == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2084 |  |  |
| main | 1240 | Within | in set == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2085 |  |  |
| main | 1250 | Within | in set == 5 | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-2222 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-2086 |  |  |
| main | 1260 | Or | in set | Input 1 → BV-2082 |  |  |
|  |  |  |  | Input 2 → BV-2083 |  |  |
|  |  |  |  | Input 3 → BV-2084 |  |  |
|  |  |  |  | Input 4 → BV-2085 |  |  |
|  |  |  |  | Input 5 → BV-2086 |  |  |
|  |  |  |  | Output → BV-2087 |  |  |
| main | 1270 | Or | T24 invalid | Input 1 → BV-2069 |  |  |
|  |  |  |  | Input 2 → BV-2087 | ✓ |  |
|  |  |  |  | Output → BV-2088 |  |  |
| main | 1280 | And | Title 24 config invalid | Input 1 → BV-2010 |  |  |
|  |  |  |  | Input 2 → BV-2088 |  |  |
|  |  |  |  | Output → BV-2089 |  |  |
| main | 1290 | And | code basis not selected | Input 1 → BV-2009 | ✓ |  |
|  |  |  |  | Input 2 → BV-2010 | ✓ |  |
|  |  |  |  | Output → BV-2090 |  |  |
| main | — | Output | Economizer high-limit configuration invalid (economizer locked out) | In → BV-2091 | | |
| main | 1300 | Or | configuration error | Input 1 → BV-2081 |  |  |
|  |  |  |  | Input 2 → BV-2089 |  |  |
|  |  |  |  | Input 3 → BV-2090 |  |  |
|  |  |  |  | Output → BV-2091 |  |  |
| conditions | 1310 | Comparator | TOA > fixed limit | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-406 |  |  |
|  |  |  |  | Minus Input → AV-2261 |  |  |
|  |  |  |  | Reset DB → AV-2223 |  |  |
|  |  |  |  | Output → BV-2092 |  |  |
| conditions | 1320 | Subtraction | TRA - offset | Input 1 → AV-2217 |  |  |
|  |  |  |  | Input 2 → AV-2270 |  |  |
|  |  |  |  | Output → AV-2271 |  |  |
| conditions | 1330 | Comparator | TOA > TRA - offset | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-406 |  |  |
|  |  |  |  | Minus Input → AV-2271 |  |  |
|  |  |  |  | Reset DB → AV-2223 |  |  |
|  |  |  |  | Output → BV-2093 |  |  |
| conditions | 1340 | Within | hOA > 66 kJ/kg (28 Btu/lb) (<=) | High Limit → 66 |  |  |
|  |  |  |  | Input → AV-2218 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2094 |  |  |
| conditions | 1350 | Transfer | hOA > 66 kJ/kg (28 Btu/lb) | Input → BV-2094 | ✓ |  |
|  |  |  |  | Output → BV-2095 |  |  |
| conditions | 1360 | Within | hOA > hRA (<=) | High Limit → AV-2219 |  |  |
|  |  |  |  | Input → AV-2218 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2096 |  |  |
| conditions | 1370 | Transfer | hOA > hRA | Input → BV-2096 | ✓ |  |
|  |  |  |  | Output → BV-2097 |  |  |
| conditions | 1380 | Comparator | TOA > 24 C (75 F) | Trigger DB → 0 |  |  |
|  |  |  |  | Plus Input → AV-406 |  |  |
|  |  |  |  | Minus Input → 24 |  |  |
|  |  |  |  | Reset DB → AV-2223 |  |  |
|  |  |  |  | Output → BV-2098 |  |  |
| conditions | 1390 | And | fixed DB exceeded | Input 1 → BV-2070 |  |  |
|  |  |  |  | Input 2 → BV-2092 |  |  |
|  |  |  |  | Output → BV-2099 |  |  |
| conditions | 1400 | And | 24 C exceeded (enthalpy types) | Input 1 → BV-2071 |  |  |
|  |  |  |  | Input 2 → BV-2098 |  |  |
|  |  |  |  | Output → BV-2100 |  |  |
| conditions | 1410 | And | diff DB exceeded | Input 1 → BV-2072 |  |  |
|  |  |  |  | Input 2 → BV-2093 |  |  |
|  |  |  |  | Output → BV-2101 |  |  |
| conditions | 1420 | And | fixed enthalpy exceeded | Input 1 → BV-2068 |  |  |
|  |  |  |  | Input 2 → BV-2095 |  |  |
|  |  |  |  | Output → BV-2102 |  |  |
| conditions | 1430 | And | diff enthalpy exceeded | Input 1 → BV-2069 |  |  |
|  |  |  |  | Input 2 → BV-2097 |  |  |
|  |  |  |  | Output → BV-2103 |  |  |
| conditions | 1440 | Or | any high-limit condition | Input 1 → BV-2099 |  |  |
|  |  |  |  | Input 2 → BV-2100 |  |  |
|  |  |  |  | Input 3 → BV-2101 |  |  |
|  |  |  |  | Input 4 → BV-2102 |  |  |
|  |  |  |  | Input 5 → BV-2103 |  |  |
|  |  |  |  | Output → BV-2104 |  |  |
| conditions | — | Output | Economizer high-limit conditions exceeded (5.1.17) | In → BV-2105 | | |
| conditions | 1450 | Or | exceeded or invalid configuration (fail safe) | Input 1 → BV-2104 |  |  |
|  |  |  |  | Input 2 → BV-2091 |  |  |
|  |  |  |  | Output → BV-2105 |  |  |
| oat_valid | 1460 | Within | mode with economizer enabled (Occ/Cooldown/Setup) == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-400 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2106 |  |  |
| oat_valid | 1470 | Within | mode with economizer enabled (Occ/Cooldown/Setup) == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-400 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2107 |  |  |
| oat_valid | 1480 | Within | mode with economizer enabled (Occ/Cooldown/Setup) == 5 | High Limit → 5 |  |  |
|  |  |  |  | Input → AV-400 |  |  |
|  |  |  |  | Low Limit → 5 |  |  |
|  |  |  |  | Output → BV-2108 |  |  |
| oat_valid | 1490 | Or | mode with economizer enabled (Occ/Cooldown/Setup) | Input 1 → BV-2106 |  |  |
|  |  |  |  | Input 2 → BV-2107 |  |  |
|  |  |  |  | Input 3 → BV-2108 |  |  |
|  |  |  |  | Output → BV-2109 |  |  |
| oat_valid | — | Output | AHU OAT sensor valid (5.1.5.1) | In → BV-2110 | | |
| oat_valid | 1500 | And | valid: fan proven ON and Occ or economizer mode | Input 1 → BV-407 |  |  |
|  |  |  |  | Input 2 → BV-2109 |  |  |
|  |  |  |  | Output → BV-2110 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_econ_high_limit_all_tables | all zones x devices x temperatures agree with the printed tables |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- Enthalpy inputs (site.oa_h, ahu.ra_h) must be computed outside (PT Enthalpy block is not in the generator catalogue).
- Comparator behaviour at exact equality is UNCONFIRMED; the high-limit exit deadband parameter is 0 (literal: no hysteresis).
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
