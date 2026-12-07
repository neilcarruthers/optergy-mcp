# g36_ahub_vent - Outdoor air setpoints (62.1 / Title 24) and zone aggregation

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.3, 5.16.4.1-.2, 5.16.5.1-.2, 5.16.6.1-.2, 5.16.11.2 fractions; 3.1.4.2, 3.2.1.3   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_vent.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 136   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.16.3.1.b / 3.1.4.2.a | p.115, 10-11 | Design inputs DesVou, DesVot (AV parameters; the standard gives no numeric default - placeholders). |
| 5.16.3.1.c.1 | p.115 | Vou = MIN(DesVou, sum(Vbz-A* + Vbz-P*)) over Occupied-Mode zones (Occupied flag x value per zone slot). |
| 5.16.3.1.d | p.115 | Vps = sum of Vpz of Occupied zones (exported as ahu.vps_occ; ahu.vps is ahu_a's all-zone total). |
| 5.16.3.1.e | p.115 | Zpz = Voz / Vpz per occupied zone (divisor guarded >= 0.1 L/s: implementation). |
| 5.16.3.1.f | p.115 | Zp = max(Zpz) (chain of HLL max blocks). |
| 5.16.3.1.g | p.116 | Ev = 1 + Vou/Vps - Zp (Vps guarded >= 0.1 L/s). |
| 5.16.3.1.h | p.116 | MinOAsp = MIN(Vou / Ev, DesVot) (Ev guarded >= 0.05: implementation). |
| 5.16.3.2.c.1/.2 | p.116 | AbsMinOA* = MIN(AbsMinOA, sum Zone-Abs-OA-min of Occupied zones); DesMinOA* likewise. |
| 5.16.5.2.c / 5.16.6.2.c | p.121, 124 | Title 24: MinOAsp reset by the highest zone CO2 loop signal, AbsMinOA* at 50 % to DesMinOA* at 100 % (clamped 50..100). |
| 5.16.4.1.c | p.117 | 62.1: MinDPsp = DesMinDP x (MinOAsp / DesVot)^2. |
| 5.16.4.2.d-e | p.117 | Title 24: AbsDPsp* = AbsMinDP x (AbsMinOA*/AbsMinOA)^2, DesDPsp* likewise; MinDPsp reset AbsDPsp* @50 % .. DesDPsp* @100 % of the highest CO2 loop. |
| 5.16.11.2.a/.b | p.130 | Occupied fractions for S-R-DIFF*: sum Vbz-A (occupied) / sum Vbz-A (all); sum Varea-min (occupied) / sum (all). Both 0 when no zone is occupied. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-2009 | IN | Zone 1 Vbz-A nominal | L/s | 0 |  |
| AV-2010 | IN | Zone 1 Vbz-A* | L/s | 0 |  |
| AV-2011 | IN | Zone 1 Vbz-P* | L/s | 0 |  |
| AV-2012 | IN | Zone 1 Voz | L/s | 0 |  |
| AV-2013 | IN | Zone 1 primary airflow Vpz | L/s | 0 |  |
| AV-2014 | IN | Zone 1 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2015 | IN | Zone 1 Zone-Des-OA-min | L/s | 0 |  |
| AV-2016 | IN | Zone 1 Varea-min | L/s | 0 |  |
| AV-2017 | IN | Zone 1 CO2 control loop signal | % | 0 |  |
| AV-2018 | IN | Zone 2 Vbz-A nominal | L/s | 0 |  |
| AV-2019 | IN | Zone 2 Vbz-A* | L/s | 0 |  |
| AV-2020 | IN | Zone 2 Vbz-P* | L/s | 0 |  |
| AV-2021 | IN | Zone 2 Voz | L/s | 0 |  |
| AV-2022 | IN | Zone 2 primary airflow Vpz | L/s | 0 |  |
| AV-2023 | IN | Zone 2 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2024 | IN | Zone 2 Zone-Des-OA-min | L/s | 0 |  |
| AV-2025 | IN | Zone 2 Varea-min | L/s | 0 |  |
| AV-2026 | IN | Zone 2 CO2 control loop signal | % | 0 |  |
| AV-2027 | IN | Zone 3 Vbz-A nominal | L/s | 0 |  |
| AV-2028 | IN | Zone 3 Vbz-A* | L/s | 0 |  |
| AV-2029 | IN | Zone 3 Vbz-P* | L/s | 0 |  |
| AV-2030 | IN | Zone 3 Voz | L/s | 0 |  |
| AV-2031 | IN | Zone 3 primary airflow Vpz | L/s | 0 |  |
| AV-2032 | IN | Zone 3 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2033 | IN | Zone 3 Zone-Des-OA-min | L/s | 0 |  |
| AV-2034 | IN | Zone 3 Varea-min | L/s | 0 |  |
| AV-2035 | IN | Zone 3 CO2 control loop signal | % | 0 |  |
| AV-2036 | IN | Zone 4 Vbz-A nominal | L/s | 0 |  |
| AV-2037 | IN | Zone 4 Vbz-A* | L/s | 0 |  |
| AV-2038 | IN | Zone 4 Vbz-P* | L/s | 0 |  |
| AV-2039 | IN | Zone 4 Voz | L/s | 0 |  |
| AV-2040 | IN | Zone 4 primary airflow Vpz | L/s | 0 |  |
| AV-2041 | IN | Zone 4 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2042 | IN | Zone 4 Zone-Des-OA-min | L/s | 0 |  |
| AV-2043 | IN | Zone 4 Varea-min | L/s | 0 |  |
| AV-2044 | IN | Zone 4 CO2 control loop signal | % | 0 |  |
| AV-2045 | IN | Zone 5 Vbz-A nominal | L/s | 0 |  |
| AV-2046 | IN | Zone 5 Vbz-A* | L/s | 0 |  |
| AV-2047 | IN | Zone 5 Vbz-P* | L/s | 0 |  |
| AV-2048 | IN | Zone 5 Voz | L/s | 0 |  |
| AV-2049 | IN | Zone 5 primary airflow Vpz | L/s | 0 |  |
| AV-2050 | IN | Zone 5 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2051 | IN | Zone 5 Zone-Des-OA-min | L/s | 0 |  |
| AV-2052 | IN | Zone 5 Varea-min | L/s | 0 |  |
| AV-2053 | IN | Zone 5 CO2 control loop signal | % | 0 |  |
| AV-2054 | IN | Zone 6 Vbz-A nominal | L/s | 0 |  |
| AV-2055 | IN | Zone 6 Vbz-A* | L/s | 0 |  |
| AV-2056 | IN | Zone 6 Vbz-P* | L/s | 0 |  |
| AV-2057 | IN | Zone 6 Voz | L/s | 0 |  |
| AV-2058 | IN | Zone 6 primary airflow Vpz | L/s | 0 |  |
| AV-2059 | IN | Zone 6 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2060 | IN | Zone 6 Zone-Des-OA-min | L/s | 0 |  |
| AV-2061 | IN | Zone 6 Varea-min | L/s | 0 |  |
| AV-2062 | IN | Zone 6 CO2 control loop signal | % | 0 |  |
| AV-2063 | IN | Zone 7 Vbz-A nominal | L/s | 0 |  |
| AV-2064 | IN | Zone 7 Vbz-A* | L/s | 0 |  |
| AV-2065 | IN | Zone 7 Vbz-P* | L/s | 0 |  |
| AV-2066 | IN | Zone 7 Voz | L/s | 0 |  |
| AV-2067 | IN | Zone 7 primary airflow Vpz | L/s | 0 |  |
| AV-2068 | IN | Zone 7 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2069 | IN | Zone 7 Zone-Des-OA-min | L/s | 0 |  |
| AV-2070 | IN | Zone 7 Varea-min | L/s | 0 |  |
| AV-2071 | IN | Zone 7 CO2 control loop signal | % | 0 |  |
| AV-2072 | IN | Zone 8 Vbz-A nominal | L/s | 0 |  |
| AV-2073 | IN | Zone 8 Vbz-A* | L/s | 0 |  |
| AV-2074 | IN | Zone 8 Vbz-P* | L/s | 0 |  |
| AV-2075 | IN | Zone 8 Voz | L/s | 0 |  |
| AV-2076 | IN | Zone 8 primary airflow Vpz | L/s | 0 |  |
| AV-2077 | IN | Zone 8 Zone-Abs-OA-min | L/s | 0 |  |
| AV-2078 | IN | Zone 8 Zone-Des-OA-min | L/s | 0 |  |
| AV-2079 | IN | Zone 8 Varea-min | L/s | 0 |  |
| AV-2080 | IN | Zone 8 CO2 control loop signal | % | 0 |  |
| BV-2001 | IN | Zone 1 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| BV-2002 | IN | Zone 2 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| BV-2003 | IN | Zone 3 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| BV-2004 | IN | Zone 4 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| BV-2005 | IN | Zone 5 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| BV-2006 | IN | Zone 6 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| BV-2007 | IN | Zone 7 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| BV-2008 | IN | Zone 8 in Occupied Mode (Zone Group occupied) |  | 0 | local mirror; re-point to zone program |
| AV-2000 | PAR | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) |  | 2 | 5.16.3 selection; 3.2.1.3 |
| AV-2001 | PAR | DesVou design uncorrected OA rate (Default Value - 600 L/s) | L/s | 600 | 3.1.4.2.a.1 design value - PLACEHOLDER |
| AV-2002 | PAR | DesVot design total OA rate (Default Value - 800 L/s) | L/s | 800 | 3.1.4.2.a.2 - PLACEHOLDER |
| AV-2003 | PAR | AbsMinOA absolute minimum OA (Title 24) (Default Value - 100 L/s) | L/s | 100 | 3.1.4.2.b.1 - PLACEHOLDER |
| AV-2004 | PAR | DesMinOA design minimum OA (Title 24) (Default Value - 700 L/s) | L/s | 700 | 3.1.4.2.b.2 - PLACEHOLDER |
| AV-2005 | PAR | DesMinDP design min OA damper DP (Default Value - 40 Pa) | Pa | 40 | 3.2.1.3 (TAB) - PLACEHOLDER |
| AV-2006 | PAR | AbsMinDP absolute min OA damper DP (Title 24) (Default Value - 5 Pa) | Pa | 5 | 3.2.1.3.b.1 (TAB) - PLACEHOLDER |
| AV-2007 | PAR | Division guard for flows (implementation) (Default Value - 0.1 L/s) | L/s | 0.1 | not in standard |
| AV-2008 | PAR | Division guard for Ev (implementation) (Default Value - 0.05) |  | 0.05 | not in standard |
| BV-2000 | PAR | Ventilation basis (0 = ASHRAE 62.1, 1 = California Title 24) (Default Value - 0) |  | 0 | 3.1.4.2 / 5.16.3 selection (engineer) |
| AV-2146 | OUT | System ventilation efficiency Ev |  |  |  |
| AV-2147 | OUT | Vps: primary airflow total of Occupied-Mode zones (5.16.3.1.d) | L/s |  |  |
| AV-2186 | OUT | Minimum outdoor airflow setpoint MinOAsp | L/s |  |  |
| AV-2191 | OUT | Minimum OA damper DP setpoint MinDPsp | Pa |  |  |
| AV-2202 | OUT | Occupied fraction of area-component OA (62.1) |  |  |  |
| AV-2214 | OUT | Occupied fraction of Varea-min (Title 24) |  |  |  |
| AV-2216 | OUT | Highest zone CO2 loop signal | % |  |  |
| AV-2081 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2082 | scratch | x occupied |  |  |  |
| AV-2083 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2084 | scratch | x occupied |  |  |  |
| AV-2085 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2086 | scratch | x occupied |  |  |  |
| AV-2087 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2088 | scratch | x occupied |  |  |  |
| AV-2089 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2090 | scratch | x occupied |  |  |  |
| AV-2091 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2092 | scratch | x occupied |  |  |  |
| AV-2093 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2094 | scratch | x occupied |  |  |  |
| AV-2095 | scratch | Vbz-A*+Vbz-P* |  |  |  |
| AV-2096 | scratch | x occupied |  |  |  |
| AV-2097 | scratch | sum(Vbz-A*+Vbz-P*) occupied |  |  |  |
| AV-2098 | scratch | Vou = MIN(DesVou, sum) |  |  |  |
| AV-2099 | scratch | Vpz x occ |  |  |  |
| AV-2100 | scratch | Vpz x occ |  |  |  |
| AV-2101 | scratch | Vpz x occ |  |  |  |
| AV-2102 | scratch | Vpz x occ |  |  |  |
| AV-2103 | scratch | Vpz x occ |  |  |  |
| AV-2104 | scratch | Vpz x occ |  |  |  |
| AV-2105 | scratch | Vpz x occ |  |  |  |
| AV-2106 | scratch | Vpz x occ |  |  |  |
| AV-2107 | scratch | Vps |  |  |  |
| AV-2108 | scratch | Vpz guard |  |  |  |
| AV-2109 | scratch | Voz/Vpz |  |  |  |
| AV-2110 | scratch | Zpz (occupied) |  |  |  |
| AV-2111 | scratch | Vpz guard |  |  |  |
| AV-2112 | scratch | Voz/Vpz |  |  |  |
| AV-2113 | scratch | Zpz (occupied) |  |  |  |
| AV-2114 | scratch | Vpz guard |  |  |  |
| AV-2115 | scratch | Voz/Vpz |  |  |  |
| AV-2116 | scratch | Zpz (occupied) |  |  |  |
| AV-2117 | scratch | Vpz guard |  |  |  |
| AV-2118 | scratch | Voz/Vpz |  |  |  |
| AV-2119 | scratch | Zpz (occupied) |  |  |  |
| AV-2120 | scratch | Vpz guard |  |  |  |
| AV-2121 | scratch | Voz/Vpz |  |  |  |
| AV-2122 | scratch | Zpz (occupied) |  |  |  |
| AV-2123 | scratch | Vpz guard |  |  |  |
| AV-2124 | scratch | Voz/Vpz |  |  |  |
| AV-2125 | scratch | Zpz (occupied) |  |  |  |
| AV-2126 | scratch | Vpz guard |  |  |  |
| AV-2127 | scratch | Voz/Vpz |  |  |  |
| AV-2128 | scratch | Zpz (occupied) |  |  |  |
| AV-2129 | scratch | Vpz guard |  |  |  |
| AV-2130 | scratch | Voz/Vpz |  |  |  |
| AV-2131 | scratch | Zpz (occupied) |  |  |  |
| AV-2132 | scratch | Zp = max(Zpz) |  |  |  |
| AV-2133 | scratch | Zp = max(Zpz) |  |  |  |
| AV-2134 | scratch | Zp = max(Zpz) |  |  |  |
| AV-2135 | scratch | Zp = max(Zpz) |  |  |  |
| AV-2136 | scratch | Zp = max(Zpz) |  |  |  |
| AV-2137 | scratch | Zp = max(Zpz) |  |  |  |
| AV-2138 | scratch | Zp = max(Zpz) |  |  |  |
| AV-2139 | scratch | Vps guard |  |  |  |
| AV-2140 | scratch | Vou/Vps |  |  |  |
| AV-2141 | scratch | 1+Vou/Vps |  |  |  |
| AV-2142 | scratch | Ev = 1 + Vou/Vps - Zp |  |  |  |
| AV-2143 | scratch | Ev guard |  |  |  |
| AV-2144 | scratch | Vou/Ev |  |  |  |
| AV-2145 | scratch | MinOAsp(62.1) = MIN(Vou/Ev, DesVot) |  |  |  |
| AV-2148 | scratch | Abs x occ |  |  |  |
| AV-2149 | scratch | Abs x occ |  |  |  |
| AV-2150 | scratch | Abs x occ |  |  |  |
| AV-2151 | scratch | Abs x occ |  |  |  |
| AV-2152 | scratch | Abs x occ |  |  |  |
| AV-2153 | scratch | Abs x occ |  |  |  |
| AV-2154 | scratch | Abs x occ |  |  |  |
| AV-2155 | scratch | Abs x occ |  |  |  |
| AV-2156 | scratch | sum Zone-Abs-OA-min occupied |  |  |  |
| AV-2157 | scratch | AbsMinOA* = MIN(AbsMinOA, sum) |  |  |  |
| AV-2158 | scratch | Des x occ |  |  |  |
| AV-2159 | scratch | Des x occ |  |  |  |
| AV-2160 | scratch | Des x occ |  |  |  |
| AV-2161 | scratch | Des x occ |  |  |  |
| AV-2162 | scratch | Des x occ |  |  |  |
| AV-2163 | scratch | Des x occ |  |  |  |
| AV-2164 | scratch | Des x occ |  |  |  |
| AV-2165 | scratch | Des x occ |  |  |  |
| AV-2166 | scratch | sum Zone-Des-OA-min occupied |  |  |  |
| AV-2167 | scratch | DesMinOA* = MIN(DesMinOA, sum) |  |  |  |
| AV-2168 | scratch | highest zone CO2 loop signal |  |  |  |
| AV-2169 | scratch | highest zone CO2 loop signal |  |  |  |
| AV-2170 | scratch | highest zone CO2 loop signal |  |  |  |
| AV-2171 | scratch | highest zone CO2 loop signal |  |  |  |
| AV-2172 | scratch | highest zone CO2 loop signal |  |  |  |
| AV-2173 | scratch | highest zone CO2 loop signal |  |  |  |
| AV-2174 | scratch | highest zone CO2 loop signal |  |  |  |
| AV-2175 | scratch | CO2 signal clamp 50..100 |  |  |  |
| AV-2176 | scratch | MinOAsp(T24): AbsMinOA* @50% .. DesMinOA* @100% |  |  |  |
| AV-2177 | scratch | AbsMinOA guard |  |  |  |
| AV-2178 | scratch | AbsMinOA*/AbsMinOA |  |  |  |
| AV-2179 | scratch | DesMinOA guard |  |  |  |
| AV-2180 | scratch | DesMinOA*/DesMinOA |  |  |  |
| AV-2181 | scratch | ratio^2 |  |  |  |
| AV-2182 | scratch | AbsDPsp* = AbsMinDP*(.)^2 |  |  |  |
| AV-2183 | scratch | ratio^2 |  |  |  |
| AV-2184 | scratch | DesDPsp* = DesMinDP*(.)^2 |  |  |  |
| AV-2185 | scratch | MinDPsp(T24): AbsDPsp* @50% .. DesDPsp* @100% |  |  |  |
| AV-2187 | scratch | DesVot guard |  |  |  |
| AV-2188 | scratch | MinOAsp/DesVot |  |  |  |
| AV-2189 | scratch | ratio^2 |  |  |  |
| AV-2190 | scratch | MinDPsp(62.1) = DesMinDP*(MinOAsp/DesVot)^2 |  |  |  |
| AV-2192 | scratch | Vbz-A x occ |  |  |  |
| AV-2193 | scratch | Vbz-A x occ |  |  |  |
| AV-2194 | scratch | Vbz-A x occ |  |  |  |
| AV-2195 | scratch | Vbz-A x occ |  |  |  |
| AV-2196 | scratch | Vbz-A x occ |  |  |  |
| AV-2197 | scratch | Vbz-A x occ |  |  |  |
| AV-2198 | scratch | Vbz-A x occ |  |  |  |
| AV-2199 | scratch | Vbz-A x occ |  |  |  |
| AV-2200 | scratch | sum Vbz-A occupied |  |  |  |
| AV-2201 | scratch | sum Vbz-A all zones |  |  |  |
| AV-2203 | scratch | guard |  |  |  |
| AV-2204 | scratch | Varea x occ |  |  |  |
| AV-2205 | scratch | Varea x occ |  |  |  |
| AV-2206 | scratch | Varea x occ |  |  |  |
| AV-2207 | scratch | Varea x occ |  |  |  |
| AV-2208 | scratch | Varea x occ |  |  |  |
| AV-2209 | scratch | Varea x occ |  |  |  |
| AV-2210 | scratch | Varea x occ |  |  |  |
| AV-2211 | scratch | Varea x occ |  |  |  |
| AV-2212 | scratch | sum Varea-min occupied |  |  |  |
| AV-2213 | scratch | sum Varea-min all zones |  |  |  |
| AV-2215 | scratch | guard |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 0 (seq -) |
| std62_1 | 67 (seq 10-670) |
| title24 | 38 (seq 680-1050) |
| select | 6 (seq 1060-1110) |
| srdiff_fractions | 25 (seq 1120-1360) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Ventilation basis (0 = ASHRAE 62.1, 1 = California Title 24) (Default Value - 0) | Output → BV-2000 | | |
| main | — | Input | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) | Output → AV-2000 | | |
| main | — | Input | DesVou design uncorrected OA rate (Default Value - 600) | Output → AV-2001 | | |
| main | — | Input | DesVot design total OA rate (Default Value - 800) | Output → AV-2002 | | |
| main | — | Input | AbsMinOA absolute minimum OA (Title 24) (Default Value - 100) | Output → AV-2003 | | |
| main | — | Input | DesMinOA design minimum OA (Title 24) (Default Value - 700) | Output → AV-2004 | | |
| main | — | Input | DesMinDP design min OA damper DP (Default Value - 40) | Output → AV-2005 | | |
| main | — | Input | AbsMinDP absolute min OA damper DP (Title 24) (Default Value - 5) | Output → AV-2006 | | |
| main | — | Input | Division guard for flows (implementation) (Default Value - 0.1) | Output → AV-2007 | | |
| main | — | Input | Division guard for Ev (implementation) (Default Value - 0.05) | Output → AV-2008 | | |
| main | — | Input | Zone 1 in Occupied Mode (Zone Group occupied) | Output → BV-2001 | | |
| main | — | Input | Zone 1 Vbz-A nominal | Output → AV-2009 | | |
| main | — | Input | Zone 1 Vbz-A* | Output → AV-2010 | | |
| main | — | Input | Zone 1 Vbz-P* | Output → AV-2011 | | |
| main | — | Input | Zone 1 Voz | Output → AV-2012 | | |
| main | — | Input | Zone 1 primary airflow Vpz | Output → AV-2013 | | |
| main | — | Input | Zone 1 Zone-Abs-OA-min | Output → AV-2014 | | |
| main | — | Input | Zone 1 Zone-Des-OA-min | Output → AV-2015 | | |
| main | — | Input | Zone 1 Varea-min | Output → AV-2016 | | |
| main | — | Input | Zone 1 CO2 control loop signal | Output → AV-2017 | | |
| main | — | Input | Zone 2 in Occupied Mode (Zone Group occupied) | Output → BV-2002 | | |
| main | — | Input | Zone 2 Vbz-A nominal | Output → AV-2018 | | |
| main | — | Input | Zone 2 Vbz-A* | Output → AV-2019 | | |
| main | — | Input | Zone 2 Vbz-P* | Output → AV-2020 | | |
| main | — | Input | Zone 2 Voz | Output → AV-2021 | | |
| main | — | Input | Zone 2 primary airflow Vpz | Output → AV-2022 | | |
| main | — | Input | Zone 2 Zone-Abs-OA-min | Output → AV-2023 | | |
| main | — | Input | Zone 2 Zone-Des-OA-min | Output → AV-2024 | | |
| main | — | Input | Zone 2 Varea-min | Output → AV-2025 | | |
| main | — | Input | Zone 2 CO2 control loop signal | Output → AV-2026 | | |
| main | — | Input | Zone 3 in Occupied Mode (Zone Group occupied) | Output → BV-2003 | | |
| main | — | Input | Zone 3 Vbz-A nominal | Output → AV-2027 | | |
| main | — | Input | Zone 3 Vbz-A* | Output → AV-2028 | | |
| main | — | Input | Zone 3 Vbz-P* | Output → AV-2029 | | |
| main | — | Input | Zone 3 Voz | Output → AV-2030 | | |
| main | — | Input | Zone 3 primary airflow Vpz | Output → AV-2031 | | |
| main | — | Input | Zone 3 Zone-Abs-OA-min | Output → AV-2032 | | |
| main | — | Input | Zone 3 Zone-Des-OA-min | Output → AV-2033 | | |
| main | — | Input | Zone 3 Varea-min | Output → AV-2034 | | |
| main | — | Input | Zone 3 CO2 control loop signal | Output → AV-2035 | | |
| main | — | Input | Zone 4 in Occupied Mode (Zone Group occupied) | Output → BV-2004 | | |
| main | — | Input | Zone 4 Vbz-A nominal | Output → AV-2036 | | |
| main | — | Input | Zone 4 Vbz-A* | Output → AV-2037 | | |
| main | — | Input | Zone 4 Vbz-P* | Output → AV-2038 | | |
| main | — | Input | Zone 4 Voz | Output → AV-2039 | | |
| main | — | Input | Zone 4 primary airflow Vpz | Output → AV-2040 | | |
| main | — | Input | Zone 4 Zone-Abs-OA-min | Output → AV-2041 | | |
| main | — | Input | Zone 4 Zone-Des-OA-min | Output → AV-2042 | | |
| main | — | Input | Zone 4 Varea-min | Output → AV-2043 | | |
| main | — | Input | Zone 4 CO2 control loop signal | Output → AV-2044 | | |
| main | — | Input | Zone 5 in Occupied Mode (Zone Group occupied) | Output → BV-2005 | | |
| main | — | Input | Zone 5 Vbz-A nominal | Output → AV-2045 | | |
| main | — | Input | Zone 5 Vbz-A* | Output → AV-2046 | | |
| main | — | Input | Zone 5 Vbz-P* | Output → AV-2047 | | |
| main | — | Input | Zone 5 Voz | Output → AV-2048 | | |
| main | — | Input | Zone 5 primary airflow Vpz | Output → AV-2049 | | |
| main | — | Input | Zone 5 Zone-Abs-OA-min | Output → AV-2050 | | |
| main | — | Input | Zone 5 Zone-Des-OA-min | Output → AV-2051 | | |
| main | — | Input | Zone 5 Varea-min | Output → AV-2052 | | |
| main | — | Input | Zone 5 CO2 control loop signal | Output → AV-2053 | | |
| main | — | Input | Zone 6 in Occupied Mode (Zone Group occupied) | Output → BV-2006 | | |
| main | — | Input | Zone 6 Vbz-A nominal | Output → AV-2054 | | |
| main | — | Input | Zone 6 Vbz-A* | Output → AV-2055 | | |
| main | — | Input | Zone 6 Vbz-P* | Output → AV-2056 | | |
| main | — | Input | Zone 6 Voz | Output → AV-2057 | | |
| main | — | Input | Zone 6 primary airflow Vpz | Output → AV-2058 | | |
| main | — | Input | Zone 6 Zone-Abs-OA-min | Output → AV-2059 | | |
| main | — | Input | Zone 6 Zone-Des-OA-min | Output → AV-2060 | | |
| main | — | Input | Zone 6 Varea-min | Output → AV-2061 | | |
| main | — | Input | Zone 6 CO2 control loop signal | Output → AV-2062 | | |
| main | — | Input | Zone 7 in Occupied Mode (Zone Group occupied) | Output → BV-2007 | | |
| main | — | Input | Zone 7 Vbz-A nominal | Output → AV-2063 | | |
| main | — | Input | Zone 7 Vbz-A* | Output → AV-2064 | | |
| main | — | Input | Zone 7 Vbz-P* | Output → AV-2065 | | |
| main | — | Input | Zone 7 Voz | Output → AV-2066 | | |
| main | — | Input | Zone 7 primary airflow Vpz | Output → AV-2067 | | |
| main | — | Input | Zone 7 Zone-Abs-OA-min | Output → AV-2068 | | |
| main | — | Input | Zone 7 Zone-Des-OA-min | Output → AV-2069 | | |
| main | — | Input | Zone 7 Varea-min | Output → AV-2070 | | |
| main | — | Input | Zone 7 CO2 control loop signal | Output → AV-2071 | | |
| main | — | Input | Zone 8 in Occupied Mode (Zone Group occupied) | Output → BV-2008 | | |
| main | — | Input | Zone 8 Vbz-A nominal | Output → AV-2072 | | |
| main | — | Input | Zone 8 Vbz-A* | Output → AV-2073 | | |
| main | — | Input | Zone 8 Vbz-P* | Output → AV-2074 | | |
| main | — | Input | Zone 8 Voz | Output → AV-2075 | | |
| main | — | Input | Zone 8 primary airflow Vpz | Output → AV-2076 | | |
| main | — | Input | Zone 8 Zone-Abs-OA-min | Output → AV-2077 | | |
| main | — | Input | Zone 8 Zone-Des-OA-min | Output → AV-2078 | | |
| main | — | Input | Zone 8 Varea-min | Output → AV-2079 | | |
| main | — | Input | Zone 8 CO2 control loop signal | Output → AV-2080 | | |
| std62_1 | 10 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2010 |  |  |
|  |  |  |  | Input 2 → AV-2011 |  |  |
|  |  |  |  | Output → AV-2081 |  |  |
| std62_1 | 20 | Multiplication | x occupied | Input → AV-2081 |  |  |
|  |  |  |  | Multiplier → BV-2001 |  |  |
|  |  |  |  | Output → AV-2082 |  |  |
| std62_1 | 30 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2019 |  |  |
|  |  |  |  | Input 2 → AV-2020 |  |  |
|  |  |  |  | Output → AV-2083 |  |  |
| std62_1 | 40 | Multiplication | x occupied | Input → AV-2083 |  |  |
|  |  |  |  | Multiplier → BV-2002 |  |  |
|  |  |  |  | Output → AV-2084 |  |  |
| std62_1 | 50 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2028 |  |  |
|  |  |  |  | Input 2 → AV-2029 |  |  |
|  |  |  |  | Output → AV-2085 |  |  |
| std62_1 | 60 | Multiplication | x occupied | Input → AV-2085 |  |  |
|  |  |  |  | Multiplier → BV-2003 |  |  |
|  |  |  |  | Output → AV-2086 |  |  |
| std62_1 | 70 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2037 |  |  |
|  |  |  |  | Input 2 → AV-2038 |  |  |
|  |  |  |  | Output → AV-2087 |  |  |
| std62_1 | 80 | Multiplication | x occupied | Input → AV-2087 |  |  |
|  |  |  |  | Multiplier → BV-2004 |  |  |
|  |  |  |  | Output → AV-2088 |  |  |
| std62_1 | 90 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2046 |  |  |
|  |  |  |  | Input 2 → AV-2047 |  |  |
|  |  |  |  | Output → AV-2089 |  |  |
| std62_1 | 100 | Multiplication | x occupied | Input → AV-2089 |  |  |
|  |  |  |  | Multiplier → BV-2005 |  |  |
|  |  |  |  | Output → AV-2090 |  |  |
| std62_1 | 110 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2055 |  |  |
|  |  |  |  | Input 2 → AV-2056 |  |  |
|  |  |  |  | Output → AV-2091 |  |  |
| std62_1 | 120 | Multiplication | x occupied | Input → AV-2091 |  |  |
|  |  |  |  | Multiplier → BV-2006 |  |  |
|  |  |  |  | Output → AV-2092 |  |  |
| std62_1 | 130 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2064 |  |  |
|  |  |  |  | Input 2 → AV-2065 |  |  |
|  |  |  |  | Output → AV-2093 |  |  |
| std62_1 | 140 | Multiplication | x occupied | Input → AV-2093 |  |  |
|  |  |  |  | Multiplier → BV-2007 |  |  |
|  |  |  |  | Output → AV-2094 |  |  |
| std62_1 | 150 | Addition | Vbz-A*+Vbz-P* | Input 1 → AV-2073 |  |  |
|  |  |  |  | Input 2 → AV-2074 |  |  |
|  |  |  |  | Output → AV-2095 |  |  |
| std62_1 | 160 | Multiplication | x occupied | Input → AV-2095 |  |  |
|  |  |  |  | Multiplier → BV-2008 |  |  |
|  |  |  |  | Output → AV-2096 |  |  |
| std62_1 | 170 | Addition | sum(Vbz-A*+Vbz-P*) occupied | Input 1 → AV-2082 |  |  |
|  |  |  |  | Input 2 → AV-2084 |  |  |
|  |  |  |  | Input 3 → AV-2086 |  |  |
|  |  |  |  | Input 4 → AV-2088 |  |  |
|  |  |  |  | Input 5 → AV-2090 |  |  |
|  |  |  |  | Input 6 → AV-2092 |  |  |
|  |  |  |  | Input 7 → AV-2094 |  |  |
|  |  |  |  | Input 8 → AV-2096 |  |  |
|  |  |  |  | Output → AV-2097 |  |  |
| std62_1 | 180 | HLL | Vou = MIN(DesVou, sum) | High Limit → AV-2001 |  |  |
|  |  |  |  | Input → AV-2097 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2098 |  |  |
| std62_1 | 190 | Multiplication | Vpz x occ | Input → AV-2013 |  |  |
|  |  |  |  | Multiplier → BV-2001 |  |  |
|  |  |  |  | Output → AV-2099 |  |  |
| std62_1 | 200 | Multiplication | Vpz x occ | Input → AV-2022 |  |  |
|  |  |  |  | Multiplier → BV-2002 |  |  |
|  |  |  |  | Output → AV-2100 |  |  |
| std62_1 | 210 | Multiplication | Vpz x occ | Input → AV-2031 |  |  |
|  |  |  |  | Multiplier → BV-2003 |  |  |
|  |  |  |  | Output → AV-2101 |  |  |
| std62_1 | 220 | Multiplication | Vpz x occ | Input → AV-2040 |  |  |
|  |  |  |  | Multiplier → BV-2004 |  |  |
|  |  |  |  | Output → AV-2102 |  |  |
| std62_1 | 230 | Multiplication | Vpz x occ | Input → AV-2049 |  |  |
|  |  |  |  | Multiplier → BV-2005 |  |  |
|  |  |  |  | Output → AV-2103 |  |  |
| std62_1 | 240 | Multiplication | Vpz x occ | Input → AV-2058 |  |  |
|  |  |  |  | Multiplier → BV-2006 |  |  |
|  |  |  |  | Output → AV-2104 |  |  |
| std62_1 | 250 | Multiplication | Vpz x occ | Input → AV-2067 |  |  |
|  |  |  |  | Multiplier → BV-2007 |  |  |
|  |  |  |  | Output → AV-2105 |  |  |
| std62_1 | 260 | Multiplication | Vpz x occ | Input → AV-2076 |  |  |
|  |  |  |  | Multiplier → BV-2008 |  |  |
|  |  |  |  | Output → AV-2106 |  |  |
| std62_1 | 270 | Addition | Vps | Input 1 → AV-2099 |  |  |
|  |  |  |  | Input 2 → AV-2100 |  |  |
|  |  |  |  | Input 3 → AV-2101 |  |  |
|  |  |  |  | Input 4 → AV-2102 |  |  |
|  |  |  |  | Input 5 → AV-2103 |  |  |
|  |  |  |  | Input 6 → AV-2104 |  |  |
|  |  |  |  | Input 7 → AV-2105 |  |  |
|  |  |  |  | Input 8 → AV-2106 |  |  |
|  |  |  |  | Output → AV-2107 |  |  |
| std62_1 | 280 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2013 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2108 |  |  |
| std62_1 | 290 | Division | Voz/Vpz | Input → AV-2012 |  |  |
|  |  |  |  | Divisor → AV-2108 |  |  |
|  |  |  |  | Output → AV-2109 |  |  |
| std62_1 | 300 | Multiplication | Zpz (occupied) | Input → BV-2001 |  |  |
|  |  |  |  | Multiplier → AV-2109 |  |  |
|  |  |  |  | Output → AV-2110 |  |  |
| std62_1 | 310 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2022 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2111 |  |  |
| std62_1 | 320 | Division | Voz/Vpz | Input → AV-2021 |  |  |
|  |  |  |  | Divisor → AV-2111 |  |  |
|  |  |  |  | Output → AV-2112 |  |  |
| std62_1 | 330 | Multiplication | Zpz (occupied) | Input → BV-2002 |  |  |
|  |  |  |  | Multiplier → AV-2112 |  |  |
|  |  |  |  | Output → AV-2113 |  |  |
| std62_1 | 340 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2031 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2114 |  |  |
| std62_1 | 350 | Division | Voz/Vpz | Input → AV-2030 |  |  |
|  |  |  |  | Divisor → AV-2114 |  |  |
|  |  |  |  | Output → AV-2115 |  |  |
| std62_1 | 360 | Multiplication | Zpz (occupied) | Input → BV-2003 |  |  |
|  |  |  |  | Multiplier → AV-2115 |  |  |
|  |  |  |  | Output → AV-2116 |  |  |
| std62_1 | 370 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2040 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2117 |  |  |
| std62_1 | 380 | Division | Voz/Vpz | Input → AV-2039 |  |  |
|  |  |  |  | Divisor → AV-2117 |  |  |
|  |  |  |  | Output → AV-2118 |  |  |
| std62_1 | 390 | Multiplication | Zpz (occupied) | Input → BV-2004 |  |  |
|  |  |  |  | Multiplier → AV-2118 |  |  |
|  |  |  |  | Output → AV-2119 |  |  |
| std62_1 | 400 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2049 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2120 |  |  |
| std62_1 | 410 | Division | Voz/Vpz | Input → AV-2048 |  |  |
|  |  |  |  | Divisor → AV-2120 |  |  |
|  |  |  |  | Output → AV-2121 |  |  |
| std62_1 | 420 | Multiplication | Zpz (occupied) | Input → BV-2005 |  |  |
|  |  |  |  | Multiplier → AV-2121 |  |  |
|  |  |  |  | Output → AV-2122 |  |  |
| std62_1 | 430 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2058 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2123 |  |  |
| std62_1 | 440 | Division | Voz/Vpz | Input → AV-2057 |  |  |
|  |  |  |  | Divisor → AV-2123 |  |  |
|  |  |  |  | Output → AV-2124 |  |  |
| std62_1 | 450 | Multiplication | Zpz (occupied) | Input → BV-2006 |  |  |
|  |  |  |  | Multiplier → AV-2124 |  |  |
|  |  |  |  | Output → AV-2125 |  |  |
| std62_1 | 460 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2067 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2126 |  |  |
| std62_1 | 470 | Division | Voz/Vpz | Input → AV-2066 |  |  |
|  |  |  |  | Divisor → AV-2126 |  |  |
|  |  |  |  | Output → AV-2127 |  |  |
| std62_1 | 480 | Multiplication | Zpz (occupied) | Input → BV-2007 |  |  |
|  |  |  |  | Multiplier → AV-2127 |  |  |
|  |  |  |  | Output → AV-2128 |  |  |
| std62_1 | 490 | HLL | Vpz guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2076 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2129 |  |  |
| std62_1 | 500 | Division | Voz/Vpz | Input → AV-2075 |  |  |
|  |  |  |  | Divisor → AV-2129 |  |  |
|  |  |  |  | Output → AV-2130 |  |  |
| std62_1 | 510 | Multiplication | Zpz (occupied) | Input → BV-2008 |  |  |
|  |  |  |  | Multiplier → AV-2130 |  |  |
|  |  |  |  | Output → AV-2131 |  |  |
| std62_1 | 520 | HLL | Zp = max(Zpz) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2110 |  |  |
|  |  |  |  | Low Limit → AV-2113 |  |  |
|  |  |  |  | Output → AV-2132 |  |  |
| std62_1 | 530 | HLL | Zp = max(Zpz) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2132 |  |  |
|  |  |  |  | Low Limit → AV-2116 |  |  |
|  |  |  |  | Output → AV-2133 |  |  |
| std62_1 | 540 | HLL | Zp = max(Zpz) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2133 |  |  |
|  |  |  |  | Low Limit → AV-2119 |  |  |
|  |  |  |  | Output → AV-2134 |  |  |
| std62_1 | 550 | HLL | Zp = max(Zpz) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2134 |  |  |
|  |  |  |  | Low Limit → AV-2122 |  |  |
|  |  |  |  | Output → AV-2135 |  |  |
| std62_1 | 560 | HLL | Zp = max(Zpz) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2135 |  |  |
|  |  |  |  | Low Limit → AV-2125 |  |  |
|  |  |  |  | Output → AV-2136 |  |  |
| std62_1 | 570 | HLL | Zp = max(Zpz) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2136 |  |  |
|  |  |  |  | Low Limit → AV-2128 |  |  |
|  |  |  |  | Output → AV-2137 |  |  |
| std62_1 | 580 | HLL | Zp = max(Zpz) | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2137 |  |  |
|  |  |  |  | Low Limit → AV-2131 |  |  |
|  |  |  |  | Output → AV-2138 |  |  |
| std62_1 | 590 | HLL | Vps guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2107 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2139 |  |  |
| std62_1 | 600 | Division | Vou/Vps | Input → AV-2098 |  |  |
|  |  |  |  | Divisor → AV-2139 |  |  |
|  |  |  |  | Output → AV-2140 |  |  |
| std62_1 | 610 | Addition | 1+Vou/Vps | Input 1 → 1 |  |  |
|  |  |  |  | Input 2 → AV-2140 |  |  |
|  |  |  |  | Output → AV-2141 |  |  |
| std62_1 | 620 | Subtraction | Ev = 1 + Vou/Vps - Zp | Input 1 → AV-2141 |  |  |
|  |  |  |  | Input 2 → AV-2138 |  |  |
|  |  |  |  | Output → AV-2142 |  |  |
| std62_1 | 630 | HLL | Ev guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2142 |  |  |
|  |  |  |  | Low Limit → AV-2008 |  |  |
|  |  |  |  | Output → AV-2143 |  |  |
| std62_1 | 640 | Division | Vou/Ev | Input → AV-2098 |  |  |
|  |  |  |  | Divisor → AV-2143 |  |  |
|  |  |  |  | Output → AV-2144 |  |  |
| std62_1 | 650 | HLL | MinOAsp(62.1) = MIN(Vou/Ev, DesVot) | High Limit → AV-2002 |  |  |
|  |  |  |  | Input → AV-2144 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2145 |  |  |
| std62_1 | — | Output | System ventilation efficiency Ev | In → AV-2146 | | |
| std62_1 | 660 | Transfer | export Ev | Input → AV-2142 |  |  |
|  |  |  |  | Output → AV-2146 |  |  |
| std62_1 | — | Output | Vps: primary airflow total of Occupied-Mode zones (5.16.3.1.d) | In → AV-2147 | | |
| std62_1 | 670 | Transfer | export Vps | Input → AV-2107 |  |  |
|  |  |  |  | Output → AV-2147 |  |  |
| title24 | 680 | Multiplication | Abs x occ | Input → AV-2014 |  |  |
|  |  |  |  | Multiplier → BV-2001 |  |  |
|  |  |  |  | Output → AV-2148 |  |  |
| title24 | 690 | Multiplication | Abs x occ | Input → AV-2023 |  |  |
|  |  |  |  | Multiplier → BV-2002 |  |  |
|  |  |  |  | Output → AV-2149 |  |  |
| title24 | 700 | Multiplication | Abs x occ | Input → AV-2032 |  |  |
|  |  |  |  | Multiplier → BV-2003 |  |  |
|  |  |  |  | Output → AV-2150 |  |  |
| title24 | 710 | Multiplication | Abs x occ | Input → AV-2041 |  |  |
|  |  |  |  | Multiplier → BV-2004 |  |  |
|  |  |  |  | Output → AV-2151 |  |  |
| title24 | 720 | Multiplication | Abs x occ | Input → AV-2050 |  |  |
|  |  |  |  | Multiplier → BV-2005 |  |  |
|  |  |  |  | Output → AV-2152 |  |  |
| title24 | 730 | Multiplication | Abs x occ | Input → AV-2059 |  |  |
|  |  |  |  | Multiplier → BV-2006 |  |  |
|  |  |  |  | Output → AV-2153 |  |  |
| title24 | 740 | Multiplication | Abs x occ | Input → AV-2068 |  |  |
|  |  |  |  | Multiplier → BV-2007 |  |  |
|  |  |  |  | Output → AV-2154 |  |  |
| title24 | 750 | Multiplication | Abs x occ | Input → AV-2077 |  |  |
|  |  |  |  | Multiplier → BV-2008 |  |  |
|  |  |  |  | Output → AV-2155 |  |  |
| title24 | 760 | Addition | sum Zone-Abs-OA-min occupied | Input 1 → AV-2148 |  |  |
|  |  |  |  | Input 2 → AV-2149 |  |  |
|  |  |  |  | Input 3 → AV-2150 |  |  |
|  |  |  |  | Input 4 → AV-2151 |  |  |
|  |  |  |  | Input 5 → AV-2152 |  |  |
|  |  |  |  | Input 6 → AV-2153 |  |  |
|  |  |  |  | Input 7 → AV-2154 |  |  |
|  |  |  |  | Input 8 → AV-2155 |  |  |
|  |  |  |  | Output → AV-2156 |  |  |
| title24 | 770 | HLL | AbsMinOA* = MIN(AbsMinOA, sum) | High Limit → AV-2003 |  |  |
|  |  |  |  | Input → AV-2156 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2157 |  |  |
| title24 | 780 | Multiplication | Des x occ | Input → AV-2015 |  |  |
|  |  |  |  | Multiplier → BV-2001 |  |  |
|  |  |  |  | Output → AV-2158 |  |  |
| title24 | 790 | Multiplication | Des x occ | Input → AV-2024 |  |  |
|  |  |  |  | Multiplier → BV-2002 |  |  |
|  |  |  |  | Output → AV-2159 |  |  |
| title24 | 800 | Multiplication | Des x occ | Input → AV-2033 |  |  |
|  |  |  |  | Multiplier → BV-2003 |  |  |
|  |  |  |  | Output → AV-2160 |  |  |
| title24 | 810 | Multiplication | Des x occ | Input → AV-2042 |  |  |
|  |  |  |  | Multiplier → BV-2004 |  |  |
|  |  |  |  | Output → AV-2161 |  |  |
| title24 | 820 | Multiplication | Des x occ | Input → AV-2051 |  |  |
|  |  |  |  | Multiplier → BV-2005 |  |  |
|  |  |  |  | Output → AV-2162 |  |  |
| title24 | 830 | Multiplication | Des x occ | Input → AV-2060 |  |  |
|  |  |  |  | Multiplier → BV-2006 |  |  |
|  |  |  |  | Output → AV-2163 |  |  |
| title24 | 840 | Multiplication | Des x occ | Input → AV-2069 |  |  |
|  |  |  |  | Multiplier → BV-2007 |  |  |
|  |  |  |  | Output → AV-2164 |  |  |
| title24 | 850 | Multiplication | Des x occ | Input → AV-2078 |  |  |
|  |  |  |  | Multiplier → BV-2008 |  |  |
|  |  |  |  | Output → AV-2165 |  |  |
| title24 | 860 | Addition | sum Zone-Des-OA-min occupied | Input 1 → AV-2158 |  |  |
|  |  |  |  | Input 2 → AV-2159 |  |  |
|  |  |  |  | Input 3 → AV-2160 |  |  |
|  |  |  |  | Input 4 → AV-2161 |  |  |
|  |  |  |  | Input 5 → AV-2162 |  |  |
|  |  |  |  | Input 6 → AV-2163 |  |  |
|  |  |  |  | Input 7 → AV-2164 |  |  |
|  |  |  |  | Input 8 → AV-2165 |  |  |
|  |  |  |  | Output → AV-2166 |  |  |
| title24 | 870 | HLL | DesMinOA* = MIN(DesMinOA, sum) | High Limit → AV-2004 |  |  |
|  |  |  |  | Input → AV-2166 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-2167 |  |  |
| title24 | 880 | HLL | highest zone CO2 loop signal | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2017 |  |  |
|  |  |  |  | Low Limit → AV-2026 |  |  |
|  |  |  |  | Output → AV-2168 |  |  |
| title24 | 890 | HLL | highest zone CO2 loop signal | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2168 |  |  |
|  |  |  |  | Low Limit → AV-2035 |  |  |
|  |  |  |  | Output → AV-2169 |  |  |
| title24 | 900 | HLL | highest zone CO2 loop signal | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2169 |  |  |
|  |  |  |  | Low Limit → AV-2044 |  |  |
|  |  |  |  | Output → AV-2170 |  |  |
| title24 | 910 | HLL | highest zone CO2 loop signal | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2170 |  |  |
|  |  |  |  | Low Limit → AV-2053 |  |  |
|  |  |  |  | Output → AV-2171 |  |  |
| title24 | 920 | HLL | highest zone CO2 loop signal | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2171 |  |  |
|  |  |  |  | Low Limit → AV-2062 |  |  |
|  |  |  |  | Output → AV-2172 |  |  |
| title24 | 930 | HLL | highest zone CO2 loop signal | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2172 |  |  |
|  |  |  |  | Low Limit → AV-2071 |  |  |
|  |  |  |  | Output → AV-2173 |  |  |
| title24 | 940 | HLL | highest zone CO2 loop signal | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2173 |  |  |
|  |  |  |  | Low Limit → AV-2080 |  |  |
|  |  |  |  | Output → AV-2174 |  |  |
| title24 | 950 | HLL | CO2 signal clamp 50..100 | High Limit → 100 |  |  |
|  |  |  |  | Input → AV-2174 |  |  |
|  |  |  |  | Low Limit → 50 |  |  |
|  |  |  |  | Output → AV-2175 |  |  |
| title24 | 960 | 2P-LC | MinOAsp(T24): AbsMinOA* @50% .. DesMinOA* @100% | Input → AV-2175 |  |  |
|  |  |  |  | OUT1 → AV-2157 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → AV-2167 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-2176 |  |  |
| title24 | 970 | HLL | AbsMinOA guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2003 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2177 |  |  |
| title24 | 980 | Division | AbsMinOA*/AbsMinOA | Input → AV-2157 |  |  |
|  |  |  |  | Divisor → AV-2177 |  |  |
|  |  |  |  | Output → AV-2178 |  |  |
| title24 | 990 | HLL | DesMinOA guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2004 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2179 |  |  |
| title24 | 1000 | Division | DesMinOA*/DesMinOA | Input → AV-2167 |  |  |
|  |  |  |  | Divisor → AV-2179 |  |  |
|  |  |  |  | Output → AV-2180 |  |  |
| title24 | 1010 | Multiplication | ratio^2 | Input → AV-2178 |  |  |
|  |  |  |  | Multiplier → AV-2178 |  |  |
|  |  |  |  | Output → AV-2181 |  |  |
| title24 | 1020 | Multiplication | AbsDPsp* = AbsMinDP*(.)^2 | Input → AV-2006 |  |  |
|  |  |  |  | Multiplier → AV-2181 |  |  |
|  |  |  |  | Output → AV-2182 |  |  |
| title24 | 1030 | Multiplication | ratio^2 | Input → AV-2180 |  |  |
|  |  |  |  | Multiplier → AV-2180 |  |  |
|  |  |  |  | Output → AV-2183 |  |  |
| title24 | 1040 | Multiplication | DesDPsp* = DesMinDP*(.)^2 | Input → AV-2005 |  |  |
|  |  |  |  | Multiplier → AV-2183 |  |  |
|  |  |  |  | Output → AV-2184 |  |  |
| title24 | 1050 | 2P-LC | MinDPsp(T24): AbsDPsp* @50% .. DesDPsp* @100% | Input → AV-2175 |  |  |
|  |  |  |  | OUT1 → AV-2182 |  |  |
|  |  |  |  | IN1 → 50 |  |  |
|  |  |  |  | OUT2 → AV-2184 |  |  |
|  |  |  |  | IN2 → 100 |  |  |
|  |  |  |  | Output → AV-2185 |  |  |
| select | — | Output | Minimum outdoor airflow setpoint MinOAsp | In → AV-2186 | | |
| select | 1060 | Switch | MinOAsp: Title 24 or 62.1 | Control → BV-2000 |  |  |
|  |  |  |  | ON → AV-2176 |  |  |
|  |  |  |  | OFF → AV-2145 |  |  |
|  |  |  |  | Output → AV-2186 |  |  |
| select | 1070 | HLL | DesVot guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2002 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2187 |  |  |
| select | 1080 | Division | MinOAsp/DesVot | Input → AV-2186 |  |  |
|  |  |  |  | Divisor → AV-2187 |  |  |
|  |  |  |  | Output → AV-2188 |  |  |
| select | 1090 | Multiplication | ratio^2 | Input → AV-2188 |  |  |
|  |  |  |  | Multiplier → AV-2188 |  |  |
|  |  |  |  | Output → AV-2189 |  |  |
| select | 1100 | Multiplication | MinDPsp(62.1) = DesMinDP*(MinOAsp/DesVot)^2 | Input → AV-2005 |  |  |
|  |  |  |  | Multiplier → AV-2189 |  |  |
|  |  |  |  | Output → AV-2190 |  |  |
| select | — | Output | Minimum OA damper DP setpoint MinDPsp | In → AV-2191 | | |
| select | 1110 | Switch | MinDPsp: Title 24 or 62.1 | Control → BV-2000 |  |  |
|  |  |  |  | ON → AV-2185 |  |  |
|  |  |  |  | OFF → AV-2190 |  |  |
|  |  |  |  | Output → AV-2191 |  |  |
| srdiff_fractions | 1120 | Multiplication | Vbz-A x occ | Input → AV-2009 |  |  |
|  |  |  |  | Multiplier → BV-2001 |  |  |
|  |  |  |  | Output → AV-2192 |  |  |
| srdiff_fractions | 1130 | Multiplication | Vbz-A x occ | Input → AV-2018 |  |  |
|  |  |  |  | Multiplier → BV-2002 |  |  |
|  |  |  |  | Output → AV-2193 |  |  |
| srdiff_fractions | 1140 | Multiplication | Vbz-A x occ | Input → AV-2027 |  |  |
|  |  |  |  | Multiplier → BV-2003 |  |  |
|  |  |  |  | Output → AV-2194 |  |  |
| srdiff_fractions | 1150 | Multiplication | Vbz-A x occ | Input → AV-2036 |  |  |
|  |  |  |  | Multiplier → BV-2004 |  |  |
|  |  |  |  | Output → AV-2195 |  |  |
| srdiff_fractions | 1160 | Multiplication | Vbz-A x occ | Input → AV-2045 |  |  |
|  |  |  |  | Multiplier → BV-2005 |  |  |
|  |  |  |  | Output → AV-2196 |  |  |
| srdiff_fractions | 1170 | Multiplication | Vbz-A x occ | Input → AV-2054 |  |  |
|  |  |  |  | Multiplier → BV-2006 |  |  |
|  |  |  |  | Output → AV-2197 |  |  |
| srdiff_fractions | 1180 | Multiplication | Vbz-A x occ | Input → AV-2063 |  |  |
|  |  |  |  | Multiplier → BV-2007 |  |  |
|  |  |  |  | Output → AV-2198 |  |  |
| srdiff_fractions | 1190 | Multiplication | Vbz-A x occ | Input → AV-2072 |  |  |
|  |  |  |  | Multiplier → BV-2008 |  |  |
|  |  |  |  | Output → AV-2199 |  |  |
| srdiff_fractions | 1200 | Addition | sum Vbz-A occupied | Input 1 → AV-2192 |  |  |
|  |  |  |  | Input 2 → AV-2193 |  |  |
|  |  |  |  | Input 3 → AV-2194 |  |  |
|  |  |  |  | Input 4 → AV-2195 |  |  |
|  |  |  |  | Input 5 → AV-2196 |  |  |
|  |  |  |  | Input 6 → AV-2197 |  |  |
|  |  |  |  | Input 7 → AV-2198 |  |  |
|  |  |  |  | Input 8 → AV-2199 |  |  |
|  |  |  |  | Output → AV-2200 |  |  |
| srdiff_fractions | 1210 | Addition | sum Vbz-A all zones | Input 1 → AV-2009 |  |  |
|  |  |  |  | Input 2 → AV-2018 |  |  |
|  |  |  |  | Input 3 → AV-2027 |  |  |
|  |  |  |  | Input 4 → AV-2036 |  |  |
|  |  |  |  | Input 5 → AV-2045 |  |  |
|  |  |  |  | Input 6 → AV-2054 |  |  |
|  |  |  |  | Input 7 → AV-2063 |  |  |
|  |  |  |  | Input 8 → AV-2072 |  |  |
|  |  |  |  | Output → AV-2201 |  |  |
| srdiff_fractions | — | Output | Occupied fraction of area-component OA (62.1) | In → AV-2202 | | |
| srdiff_fractions | 1220 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2201 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2203 |  |  |
| srdiff_fractions | 1230 | Division | sum occupied Vbz-A / sum all Vbz-A | Input → AV-2200 |  |  |
|  |  |  |  | Divisor → AV-2203 |  |  |
|  |  |  |  | Output → AV-2202 |  |  |
| srdiff_fractions | 1240 | Multiplication | Varea x occ | Input → AV-2016 |  |  |
|  |  |  |  | Multiplier → BV-2001 |  |  |
|  |  |  |  | Output → AV-2204 |  |  |
| srdiff_fractions | 1250 | Multiplication | Varea x occ | Input → AV-2025 |  |  |
|  |  |  |  | Multiplier → BV-2002 |  |  |
|  |  |  |  | Output → AV-2205 |  |  |
| srdiff_fractions | 1260 | Multiplication | Varea x occ | Input → AV-2034 |  |  |
|  |  |  |  | Multiplier → BV-2003 |  |  |
|  |  |  |  | Output → AV-2206 |  |  |
| srdiff_fractions | 1270 | Multiplication | Varea x occ | Input → AV-2043 |  |  |
|  |  |  |  | Multiplier → BV-2004 |  |  |
|  |  |  |  | Output → AV-2207 |  |  |
| srdiff_fractions | 1280 | Multiplication | Varea x occ | Input → AV-2052 |  |  |
|  |  |  |  | Multiplier → BV-2005 |  |  |
|  |  |  |  | Output → AV-2208 |  |  |
| srdiff_fractions | 1290 | Multiplication | Varea x occ | Input → AV-2061 |  |  |
|  |  |  |  | Multiplier → BV-2006 |  |  |
|  |  |  |  | Output → AV-2209 |  |  |
| srdiff_fractions | 1300 | Multiplication | Varea x occ | Input → AV-2070 |  |  |
|  |  |  |  | Multiplier → BV-2007 |  |  |
|  |  |  |  | Output → AV-2210 |  |  |
| srdiff_fractions | 1310 | Multiplication | Varea x occ | Input → AV-2079 |  |  |
|  |  |  |  | Multiplier → BV-2008 |  |  |
|  |  |  |  | Output → AV-2211 |  |  |
| srdiff_fractions | 1320 | Addition | sum Varea-min occupied | Input 1 → AV-2204 |  |  |
|  |  |  |  | Input 2 → AV-2205 |  |  |
|  |  |  |  | Input 3 → AV-2206 |  |  |
|  |  |  |  | Input 4 → AV-2207 |  |  |
|  |  |  |  | Input 5 → AV-2208 |  |  |
|  |  |  |  | Input 6 → AV-2209 |  |  |
|  |  |  |  | Input 7 → AV-2210 |  |  |
|  |  |  |  | Input 8 → AV-2211 |  |  |
|  |  |  |  | Output → AV-2212 |  |  |
| srdiff_fractions | 1330 | Addition | sum Varea-min all zones | Input 1 → AV-2016 |  |  |
|  |  |  |  | Input 2 → AV-2025 |  |  |
|  |  |  |  | Input 3 → AV-2034 |  |  |
|  |  |  |  | Input 4 → AV-2043 |  |  |
|  |  |  |  | Input 5 → AV-2052 |  |  |
|  |  |  |  | Input 6 → AV-2061 |  |  |
|  |  |  |  | Input 7 → AV-2070 |  |  |
|  |  |  |  | Input 8 → AV-2079 |  |  |
|  |  |  |  | Output → AV-2213 |  |  |
| srdiff_fractions | — | Output | Occupied fraction of Varea-min (Title 24) | In → AV-2214 | | |
| srdiff_fractions | 1340 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2213 |  |  |
|  |  |  |  | Low Limit → AV-2007 |  |  |
|  |  |  |  | Output → AV-2215 |  |  |
| srdiff_fractions | 1350 | Division | sum occupied Varea-min / sum all | Input → AV-2212 |  |  |
|  |  |  |  | Divisor → AV-2215 |  |  |
|  |  |  |  | Output → AV-2214 |  |  |
| srdiff_fractions | — | Output | Highest zone CO2 loop signal | In → AV-2216 | | |
| srdiff_fractions | 1360 | Transfer | export highest CO2 loop | Input → AV-2174 |  |  |
|  |  |  |  | Output → AV-2216 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | Zones 1-8 per tests/test_ahu_b.py::test_vent_62_1_and_dp | MinOAsp, Ev, MinDPsp as in the reference model |
| 2 | Title 24: CO2 loop 0/50/75/100 % | MinOAsp/MinDPsp as test_vent_title24 |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- Zone slots are local mirror points: re-point to the zone programs (or build with a larger nz).
- Design values (DesVou, DesVot, AbsMinOA, DesMinOA, DesMinDP, AbsMinDP) are PLACEHOLDERS - set from the AHU schedule / TAB report.
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
