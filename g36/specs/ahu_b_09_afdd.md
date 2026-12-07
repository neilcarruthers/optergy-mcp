# g36_ahub_afdd - Automatic fault detection and diagnostics (FC#1-FC#15)

Target: Enterprise/Proton PT (P864-format project zip)   Tool: PT   Device instance(s): Local Device (any P864/Proton)
Source SOO: ASHRAE Guideline 36-2021, 5.16.14.1-.15, Tables 5.16.14.2-.4, .7, .8   Prepared: 2026-10-25   Status: DRAFT - offline only, not imported, not published
Files: `importable/ahu_b/g36_ahub_afdd.zip` (+ `.spec.json`, `.points.json`)   Logic blocks: 659   Area: ahu_b (see conformance/ahu_b_matrix.md, interfaces/ahu_b.md)

All defaults are the standard's values (SI as printed) with the printed page of the standard; values the standard does not give are marked PLACEHOLDER or 'tuning placeholder'.

## 0. Requirements implemented (clause-numbered logic steps)

| Clause | Page (printed) | Step / default |
|---|---|---|
| 5.16.14.1/.12 | p.133 | Evaluated continuously for this AHU; faults not applicable to the current operating state are not evaluated. |
| 5.16.14.2-.4 | p.133-135 | Operating state OS#1-#5 from commanded HC, CC and return damper (return fan) / economizer damper (relief, separate or common damper) per Tables 5.16.14.2-.4. |
| 5.16.14.6.a | p.136 | Rolling 5-min averages, 1-min sampling (5-sample shift registers), sampling period adjustable per point. |
| 5.16.14.6.b-d | p.136-137 | %OA = (MAT-RAT)/(OAT-RAT) (or AFMS); %OAmin = MinOAsp / airflow; OS = changes in the previous 60 minutes (59 one-minute bins + current). |
| 5.16.14.7, Table 5.16.14.7 | p.137-138 | TSF 1 K, TMIN 6 K, eps_SAT 1, eps_RAT 1, eps_MAT 3, eps_OAT 1, eps_F 30 %, eps_VFDSPD 5 %, eps_DSP 25 Pa, OSMAX 7, ModeDelay 30, AlarmDelay 30, TestModeDelay 120 min; all operator-adjustable. |
| 5.16.14.8, Table 5.16.14.8 | p.138-141 | FC#1..FC#15 equations exactly as printed (>= / <= / > as printed; square roots by Newton iteration). |
| 5.16.14.9 | p.141-142 | FC set applicable to each OS; FC#2,3,5,8,10,12 omitted without a MAT sensor, FC#7 without a heating coil. |
| 5.16.14.10 | p.143 | Operator can suppress the alarm of any fault condition (announcement; still logged). |
| 5.16.14.11 | p.143 | Evaluation suspended when the AHU is not operating and for ModeDelay after a mode change of any Zone Group. |
| 5.16.14.13 | p.143 | A fault must be TRUE continuously for AlarmDelay before it is reported (alarm entry delay). |
| 5.16.14.14 | p.143 | Test mode: ModeDelay = AlarmDelay = 0 for TestModeDelay minutes after the operator command. |
| 5.16.14.15 / 5.1.19.5 | p.143, 56 | Level 3 alarms. FC#5, #7 (low temperature) suppressed when the HW system is not OK; FC#12, #13 (high temperature) when the CHW system is not OK. |

## 1. Point schedule

Instances are in the ahu_b band (AV/BV 2000 upward, inside the P864 DDC range AV 1-5000). `IN`/`OUT (shared)` points use the SAME instance number in every program that mentions them (ahu_a's points keep ahu_a's fixed numbers 400-487). Create every AV/BV before Publish and set each parameter's initial value to the Default shown. `IN` points are read-only here: bind to a physical AI/BI or to the producing program's output.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-401 | IN (shared) | Supply airflow Vps (sum of VAV box airflow or AFMS) | L/s | 0 | 5.16.1.1.c |
| AV-402 | IN (shared) | Duct static pressure (DSP) | Pa | 0 | 4.6 AI: duct static pressure |
| AV-403 | IN (shared) | Duct static pressure setpoint | Pa | 120 | T&R output, Table 5.16.1.2 |
| AV-404 | IN (shared) | Supply fan speed command | % | 0 | 4.6 AO: supply fan speed |
| AV-405 | IN (shared) | Supply air temperature | C | 13 | 4.6 AI: supply air temperature |
| AV-406 | IN (shared) | Outdoor air temperature | C | 10 | 4.6 AI: outdoor air temperature |
| AV-409 | IN (shared) | Supply air temperature setpoint | C | 18 | 5.16.2.2 |
| AV-430 | IN (shared) | Zone group 1 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-431 | IN (shared) | Zone group 2 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-432 | IN (shared) | Zone group 3 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-433 | IN (shared) | Zone group 4 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | enum | 6 | unused slots stay at 6 (Unoccupied) |
| AV-2186 | IN (shared) | Minimum outdoor airflow setpoint MinOAsp | L/s | 0 |  |
| AV-2217 | IN (shared) | Return air temperature | C | 23 |  |
| AV-2272 | IN (shared) | Mixed air temperature | C | 15 |  |
| AV-2301 | IN (shared) | Outdoor airflow measurement (AFMS) | L/s | 0 |  |
| AV-2303 | IN (shared) | Return air damper position (commanded) | % | 100 |  |
| AV-2304 | IN (shared) | Economizer OA damper position (commanded) | % | 0 |  |
| AV-2341 | IN (shared) | Return air damper maximum position MaxRA-P | % | 0 |  |
| AV-2345 | IN (shared) | Economizer damper minimum position MinOA-P | % | 0 |  |
| AV-2382 | IN (shared) | Heating coil (HW) valve command | % | 0 |  |
| AV-2385 | IN (shared) | Cooling coil (CHW) valve command | % | 0 |  |
| AV-2757 | IN | Cooling coil entering temperature (dedicated sensor) | C | 15 |  |
| AV-2758 | IN | Cooling coil leaving temperature (dedicated sensor) | C | 13 |  |
| AV-2759 | IN | Heating coil entering temperature (dedicated sensor) | C | 15 |  |
| AV-2760 | IN | Heating coil leaving temperature (dedicated sensor) | C | 13 |  |
| BV-407 | IN (shared) | Supply fan proven ON |  | 0 | 5.1.6: status matches command |
| BV-2340 | IN (shared) | Operator alarm acknowledge |  | 0 |  |
| BV-2341 | IN (shared) | AHU in maintenance mode |  | 0 | 5.1.12.2 |
| BV-2343 | IN (shared) | CHW plant system SystemOK |  | 1 |  |
| BV-2344 | IN (shared) | HW plant system SystemOK |  | 1 |  |
| BV-2553 | IN | AFDD test mode command (operator) |  | 0 | 5.16.14.14 |
| AV-2000 | PAR (shared) | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) |  | 2 | 5.16.3 selection; 3.2.1.3 |
| AV-2300 | PAR (shared) | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) |  | 1 |  |
| AV-2761 | PAR | TSF temperature rise across supply fan (Default Value - 1 K) | K | 1 | Table 5.16.14.7: 1 C (2 F) |
| AV-2762 | PAR | TMIN min |OAT-RAT| to evaluate FC#6 (Default Value - 6 K) | K | 6 | Table 5.16.14.7: 6 C (10 F) |
| AV-2763 | PAR | eps_SAT SAT sensor error (Default Value - 1 K) | K | 1 | Table 5.16.14.7: 1 C (2 F) |
| AV-2764 | PAR | eps_RAT RAT sensor error (Default Value - 1 K) | K | 1 | Table 5.16.14.7: 1 C (2 F) |
| AV-2765 | PAR | eps_MAT MAT sensor error (Default Value - 3 K) | K | 3 | Table 5.16.14.7: 3 C (5 F) |
| AV-2766 | PAR | eps_OAT OAT sensor error (Default Value - 1 K) | K | 1 | Table 5.16.14.7: 1 C local sensor, 3 C if global sensor |
| AV-2767 | PAR | eps_CCET cooling coil entering sensor error (Default Value - 3 K) | K | 3 | Table 5.16.14.7: equals eps_MAT (3 C) or dedicated sensor error |
| AV-2768 | PAR | eps_CCLT cooling coil leaving sensor error (Default Value - 1 K) | K | 1 | Table 5.16.14.7: equals eps_SAT (1 C) or dedicated sensor error |
| AV-2769 | PAR | eps_HCET heating coil entering sensor error (Default Value - 3 K) | K | 3 | Table 5.16.14.7: equals eps_MAT (3 C) or dedicated sensor error |
| AV-2770 | PAR | eps_HCLT heating coil leaving sensor error (Default Value - 1 K) | K | 1 | Table 5.16.14.7: equals eps_SAT (1 C) or dedicated sensor error |
| AV-2771 | PAR | eps_F airflow error threshold (Default Value - 30 %) | % | 30 | Table 5.16.14.7: 30 % |
| AV-2772 | PAR | eps_VFDSPD VFD speed error (Default Value - 5 %) | % | 5 | Table 5.16.14.7: 5 % |
| AV-2773 | PAR | eps_DSP duct static pressure error (Default Value - 25 Pa) | Pa | 25 | Table 5.16.14.7: 25 Pa (0.1 in.) |
| AV-2774 | PAR | OSMAX max operating-state changes in 60 min (Default Value - 7 #) | # | 7 | Table 5.16.14.7: 7 |
| AV-2775 | PAR | ModeDelay (Default Value - 30 min) | min | 30 | Table 5.16.14.7: 30 minutes |
| AV-2776 | PAR | AlarmDelay (Default Value - 30 min) | min | 30 | Table 5.16.14.7: 30 minutes |
| AV-2777 | PAR | TestModeDelay (Default Value - 120 min) | min | 120 | Table 5.16.14.7: 120 minutes |
| AV-2778 | PAR | Damper/valve position equality tolerance (operating state) (Default Value - 0.1 %) | % | 0.1 | implementation: '=' on commanded positions |
| AV-2779 | PAR | Averaging sample period sat (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2780 | PAR | Averaging sample period mat (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2781 | PAR | Averaging sample period rat (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2782 | PAR | Averaging sample period oat (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2783 | PAR | Averaging sample period dsp (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2784 | PAR | Averaging sample period ccet (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2785 | PAR | Averaging sample period cclt (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2786 | PAR | Averaging sample period hcet (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-2787 | PAR | Averaging sample period hclt (Default Value - 60 s) | s | 60 | 5.16.14.6.a: 1-minute sampling, 5 samples (5-minute window); adjust period to change window |
| AV-3170 | PAR | FC#1 DSP too low with fan at full speed exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3171 | PAR | FC#1 DSP too low with fan at full speed post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3172 | PAR | FC#2 MAT too low; should be between RAT and OAT exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3173 | PAR | FC#2 MAT too low; should be between RAT and OAT post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3174 | PAR | FC#3 MAT too high; should be between RAT and OAT exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3175 | PAR | FC#3 MAT too high; should be between RAT and OAT post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3176 | PAR | FC#4 Too many changes in operating state exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3177 | PAR | FC#4 Too many changes in operating state post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3178 | PAR | FC#5 SAT too low; should be higher than MAT exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3179 | PAR | FC#5 SAT too low; should be higher than MAT post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3180 | PAR | FC#6 OA fraction too low or too high; should equal %OAmin exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3181 | PAR | FC#6 OA fraction too low or too high; should equal %OAmin post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3182 | PAR | FC#7 SAT too low in full heating exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3183 | PAR | FC#7 SAT too low in full heating post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3184 | PAR | FC#8 SAT and MAT should be approximately equal exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3185 | PAR | FC#8 SAT and MAT should be approximately equal post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3186 | PAR | FC#9 OAT too high for free cooling without mechanical cooling exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3187 | PAR | FC#9 OAT too high for free cooling without mechanical cooling post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3188 | PAR | FC#10 OAT and MAT should be approximately equal exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3189 | PAR | FC#10 OAT and MAT should be approximately equal post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3190 | PAR | FC#11 OAT too low for mechanical cooling exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3191 | PAR | FC#11 OAT too low for mechanical cooling post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3192 | PAR | FC#12 SAT too high; should be less than MAT exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3193 | PAR | FC#12 SAT too high; should be less than MAT post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3194 | PAR | FC#13 SAT too high in full cooling exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3195 | PAR | FC#13 SAT too high in full cooling post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3196 | PAR | FC#14 Temperature drop across inactive cooling coil exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3197 | PAR | FC#14 Temperature drop across inactive cooling coil post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| AV-3198 | PAR | FC#15 Temperature rise across inactive heating coil exit hysteresis (Default Value - 5 s) | s | 5 |  |
| AV-3199 | PAR | FC#15 Temperature rise across inactive heating coil post-exit suppression (Default Value - 86400 s) | s | 86400 |  |
| BV-418 | PAR (shared) | AHU has a heating coil (1 yes) |  | 1 | 5.16.2.3 'heating coil (if applicable)' |
| BV-2550 | PAR | MAT sensor installed (1 yes) (Default Value - 1) |  | 1 | FC#2,3,5,8,10,12 omitted if no MAT sensor |
| BV-2551 | PAR | Dedicated coil entering/leaving sensors installed (1 yes) (Default Value - 0) |  | 0 | 5.16.14.5.k-n: else MAT/SAT |
| BV-2552 | PAR | Use outdoor-air AFMS for %OA (1) instead of (MAT-RAT)/(OAT-RAT) (0) (Default Value - 0) |  | 0 | 5.16.14.6.b |
| BV-2554 | PAR | FC#14 includes fan heat factor TSF (1/0) (Default Value - 1) |  | 1 | Table 5.16.14.8 footnote |
| BV-2555 | PAR | FC#15 includes fan heat factor TSF (1/0) (Default Value - 1) |  | 1 | Table 5.16.14.8 footnote |
| BV-2641 | PAR | Operator suppresses FC#1 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2649 | PAR | FC#1 DSP too low with fan at full speed latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2654 | PAR | Operator suppresses FC#2 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2662 | PAR | FC#2 MAT too low; should be between RAT and OAT latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2667 | PAR | Operator suppresses FC#3 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2675 | PAR | FC#3 MAT too high; should be between RAT and OAT latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2680 | PAR | Operator suppresses FC#4 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2688 | PAR | FC#4 Too many changes in operating state latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2694 | PAR | Operator suppresses FC#5 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2703 | PAR | FC#5 SAT too low; should be higher than MAT latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2711 | PAR | Operator suppresses FC#6 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2719 | PAR | FC#6 OA fraction too low or too high; should equal %OAmin latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2725 | PAR | Operator suppresses FC#7 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2734 | PAR | FC#7 SAT too low in full heating latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2740 | PAR | Operator suppresses FC#8 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2748 | PAR | FC#8 SAT and MAT should be approximately equal latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2754 | PAR | Operator suppresses FC#9 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2762 | PAR | FC#9 OAT too high for free cooling without mechanical cooling latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2768 | PAR | Operator suppresses FC#10 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2776 | PAR | FC#10 OAT and MAT should be approximately equal latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2782 | PAR | Operator suppresses FC#11 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2790 | PAR | FC#11 OAT too low for mechanical cooling latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2799 | PAR | Operator suppresses FC#12 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2808 | PAR | FC#12 SAT too high; should be less than MAT latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2816 | PAR | Operator suppresses FC#13 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2825 | PAR | FC#13 SAT too high in full cooling latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2833 | PAR | Operator suppresses FC#14 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2841 | PAR | FC#14 Temperature drop across inactive cooling coil latching (1/0) (Default Value - 0) |  | 0 |  |
| BV-2850 | PAR | Operator suppresses FC#15 alarm (1 = suppress) (Default Value - 0) |  | 0 | 5.16.14.10 |
| BV-2858 | PAR | FC#15 Temperature rise across inactive heating coil latching (1/0) (Default Value - 0) |  | 0 |  |
| AV-2914 | OUT | Actual outdoor air fraction %OA | % |  |  |
| AV-2915 | OUT | Active minimum outdoor air fraction %OAmin | % |  |  |
| AV-2929 | OUT | AHU operating state (1-5) |  |  |  |
| AV-2992 | OUT | Number of operating-state changes in the previous 60 minutes | # |  |  |
| BV-2339 | OUT (shared) | Any AFDD fault alarm active |  |  |  |
| BV-2647 | OUT | FC#1 DSP too low with fan at full speed (Level 3, logged, unsuppressed) |  |  |  |
| BV-2652 | OUT | FC#1 DSP too low with fan at full speed (Level 3) |  |  |  |
| BV-2660 | OUT | FC#2 MAT too low; should be between RAT and OAT (Level 3, logged, unsuppressed) |  |  |  |
| BV-2665 | OUT | FC#2 MAT too low; should be between RAT and OAT (Level 3) |  |  |  |
| BV-2673 | OUT | FC#3 MAT too high; should be between RAT and OAT (Level 3, logged, unsuppressed) |  |  |  |
| BV-2678 | OUT | FC#3 MAT too high; should be between RAT and OAT (Level 3) |  |  |  |
| BV-2686 | OUT | FC#4 Too many changes in operating state (Level 3, logged, unsuppressed) |  |  |  |
| BV-2691 | OUT | FC#4 Too many changes in operating state (Level 3) |  |  |  |
| BV-2701 | OUT | FC#5 SAT too low; should be higher than MAT (Level 3, logged, unsuppressed) |  |  |  |
| BV-2706 | OUT | FC#5 SAT too low; should be higher than MAT (Level 3) |  |  |  |
| BV-2717 | OUT | FC#6 OA fraction too low or too high; should equal %OAmin (Level 3, logged, unsuppressed) |  |  |  |
| BV-2722 | OUT | FC#6 OA fraction too low or too high; should equal %OAmin (Level 3) |  |  |  |
| BV-2732 | OUT | FC#7 SAT too low in full heating (Level 3, logged, unsuppressed) |  |  |  |
| BV-2737 | OUT | FC#7 SAT too low in full heating (Level 3) |  |  |  |
| BV-2746 | OUT | FC#8 SAT and MAT should be approximately equal (Level 3, logged, unsuppressed) |  |  |  |
| BV-2751 | OUT | FC#8 SAT and MAT should be approximately equal (Level 3) |  |  |  |
| BV-2760 | OUT | FC#9 OAT too high for free cooling without mechanical cooling (Level 3, logged, unsuppressed) |  |  |  |
| BV-2765 | OUT | FC#9 OAT too high for free cooling without mechanical cooling (Level 3) |  |  |  |
| BV-2774 | OUT | FC#10 OAT and MAT should be approximately equal (Level 3, logged, unsuppressed) |  |  |  |
| BV-2779 | OUT | FC#10 OAT and MAT should be approximately equal (Level 3) |  |  |  |
| BV-2788 | OUT | FC#11 OAT too low for mechanical cooling (Level 3, logged, unsuppressed) |  |  |  |
| BV-2793 | OUT | FC#11 OAT too low for mechanical cooling (Level 3) |  |  |  |
| BV-2806 | OUT | FC#12 SAT too high; should be less than MAT (Level 3, logged, unsuppressed) |  |  |  |
| BV-2811 | OUT | FC#12 SAT too high; should be less than MAT (Level 3) |  |  |  |
| BV-2823 | OUT | FC#13 SAT too high in full cooling (Level 3, logged, unsuppressed) |  |  |  |
| BV-2828 | OUT | FC#13 SAT too high in full cooling (Level 3) |  |  |  |
| BV-2839 | OUT | FC#14 Temperature drop across inactive cooling coil (Level 3, logged, unsuppressed) |  |  |  |
| BV-2844 | OUT | FC#14 Temperature drop across inactive cooling coil (Level 3) |  |  |  |
| BV-2856 | OUT | FC#15 Temperature rise across inactive heating coil (Level 3, logged, unsuppressed) |  |  |  |
| BV-2861 | OUT | FC#15 Temperature rise across inactive heating coil (Level 3) |  |  |  |
| AV-2788 | scratch | CCET: dedicated sensor or MAT |  |  |  |
| AV-2789 | scratch | CCLT: dedicated sensor or SAT |  |  |  |
| AV-2790 | scratch | HCET: dedicated sensor or MAT |  |  |  |
| AV-2791 | scratch | HCLT: dedicated sensor or SAT |  |  |  |
| AV-2792 | scratch | SATavg sample 5 |  |  |  |
| AV-2793 | scratch | SATavg sample 4 |  |  |  |
| AV-2794 | scratch | SATavg sample 3 |  |  |  |
| AV-2795 | scratch | SATavg sample 2 |  |  |  |
| AV-2796 | scratch | SATavg sample 1 |  |  |  |
| AV-2797 | scratch | SATavg shift 5 |  |  |  |
| AV-2798 | scratch | SATavg shift 4 |  |  |  |
| AV-2799 | scratch | SATavg shift 3 |  |  |  |
| AV-2800 | scratch | SATavg shift 2 |  |  |  |
| AV-2801 | scratch | SATavg shift 1 |  |  |  |
| AV-2802 | scratch | SATavg sum |  |  |  |
| AV-2803 | scratch | SATavg average |  |  |  |
| AV-2804 | scratch | MATavg sample 5 |  |  |  |
| AV-2805 | scratch | MATavg sample 4 |  |  |  |
| AV-2806 | scratch | MATavg sample 3 |  |  |  |
| AV-2807 | scratch | MATavg sample 2 |  |  |  |
| AV-2808 | scratch | MATavg sample 1 |  |  |  |
| AV-2809 | scratch | MATavg shift 5 |  |  |  |
| AV-2810 | scratch | MATavg shift 4 |  |  |  |
| AV-2811 | scratch | MATavg shift 3 |  |  |  |
| AV-2812 | scratch | MATavg shift 2 |  |  |  |
| AV-2813 | scratch | MATavg shift 1 |  |  |  |
| AV-2814 | scratch | MATavg sum |  |  |  |
| AV-2815 | scratch | MATavg average |  |  |  |
| AV-2816 | scratch | RATavg sample 5 |  |  |  |
| AV-2817 | scratch | RATavg sample 4 |  |  |  |
| AV-2818 | scratch | RATavg sample 3 |  |  |  |
| AV-2819 | scratch | RATavg sample 2 |  |  |  |
| AV-2820 | scratch | RATavg sample 1 |  |  |  |
| AV-2821 | scratch | RATavg shift 5 |  |  |  |
| AV-2822 | scratch | RATavg shift 4 |  |  |  |
| AV-2823 | scratch | RATavg shift 3 |  |  |  |
| AV-2824 | scratch | RATavg shift 2 |  |  |  |
| AV-2825 | scratch | RATavg shift 1 |  |  |  |
| AV-2826 | scratch | RATavg sum |  |  |  |
| AV-2827 | scratch | RATavg average |  |  |  |
| AV-2828 | scratch | OATavg sample 5 |  |  |  |
| AV-2829 | scratch | OATavg sample 4 |  |  |  |
| AV-2830 | scratch | OATavg sample 3 |  |  |  |
| AV-2831 | scratch | OATavg sample 2 |  |  |  |
| AV-2832 | scratch | OATavg sample 1 |  |  |  |
| AV-2833 | scratch | OATavg shift 5 |  |  |  |
| AV-2834 | scratch | OATavg shift 4 |  |  |  |
| AV-2835 | scratch | OATavg shift 3 |  |  |  |
| AV-2836 | scratch | OATavg shift 2 |  |  |  |
| AV-2837 | scratch | OATavg shift 1 |  |  |  |
| AV-2838 | scratch | OATavg sum |  |  |  |
| AV-2839 | scratch | OATavg average |  |  |  |
| AV-2840 | scratch | DSPavg sample 5 |  |  |  |
| AV-2841 | scratch | DSPavg sample 4 |  |  |  |
| AV-2842 | scratch | DSPavg sample 3 |  |  |  |
| AV-2843 | scratch | DSPavg sample 2 |  |  |  |
| AV-2844 | scratch | DSPavg sample 1 |  |  |  |
| AV-2845 | scratch | DSPavg shift 5 |  |  |  |
| AV-2846 | scratch | DSPavg shift 4 |  |  |  |
| AV-2847 | scratch | DSPavg shift 3 |  |  |  |
| AV-2848 | scratch | DSPavg shift 2 |  |  |  |
| AV-2849 | scratch | DSPavg shift 1 |  |  |  |
| AV-2850 | scratch | DSPavg sum |  |  |  |
| AV-2851 | scratch | DSPavg average |  |  |  |
| AV-2852 | scratch | CCETavg sample 5 |  |  |  |
| AV-2853 | scratch | CCETavg sample 4 |  |  |  |
| AV-2854 | scratch | CCETavg sample 3 |  |  |  |
| AV-2855 | scratch | CCETavg sample 2 |  |  |  |
| AV-2856 | scratch | CCETavg sample 1 |  |  |  |
| AV-2857 | scratch | CCETavg shift 5 |  |  |  |
| AV-2858 | scratch | CCETavg shift 4 |  |  |  |
| AV-2859 | scratch | CCETavg shift 3 |  |  |  |
| AV-2860 | scratch | CCETavg shift 2 |  |  |  |
| AV-2861 | scratch | CCETavg shift 1 |  |  |  |
| AV-2862 | scratch | CCETavg sum |  |  |  |
| AV-2863 | scratch | CCETavg average |  |  |  |
| AV-2864 | scratch | CCLTavg sample 5 |  |  |  |
| AV-2865 | scratch | CCLTavg sample 4 |  |  |  |
| AV-2866 | scratch | CCLTavg sample 3 |  |  |  |
| AV-2867 | scratch | CCLTavg sample 2 |  |  |  |
| AV-2868 | scratch | CCLTavg sample 1 |  |  |  |
| AV-2869 | scratch | CCLTavg shift 5 |  |  |  |
| AV-2870 | scratch | CCLTavg shift 4 |  |  |  |
| AV-2871 | scratch | CCLTavg shift 3 |  |  |  |
| AV-2872 | scratch | CCLTavg shift 2 |  |  |  |
| AV-2873 | scratch | CCLTavg shift 1 |  |  |  |
| AV-2874 | scratch | CCLTavg sum |  |  |  |
| AV-2875 | scratch | CCLTavg average |  |  |  |
| AV-2876 | scratch | HCETavg sample 5 |  |  |  |
| AV-2877 | scratch | HCETavg sample 4 |  |  |  |
| AV-2878 | scratch | HCETavg sample 3 |  |  |  |
| AV-2879 | scratch | HCETavg sample 2 |  |  |  |
| AV-2880 | scratch | HCETavg sample 1 |  |  |  |
| AV-2881 | scratch | HCETavg shift 5 |  |  |  |
| AV-2882 | scratch | HCETavg shift 4 |  |  |  |
| AV-2883 | scratch | HCETavg shift 3 |  |  |  |
| AV-2884 | scratch | HCETavg shift 2 |  |  |  |
| AV-2885 | scratch | HCETavg shift 1 |  |  |  |
| AV-2886 | scratch | HCETavg sum |  |  |  |
| AV-2887 | scratch | HCETavg average |  |  |  |
| AV-2888 | scratch | HCLTavg sample 5 |  |  |  |
| AV-2889 | scratch | HCLTavg sample 4 |  |  |  |
| AV-2890 | scratch | HCLTavg sample 3 |  |  |  |
| AV-2891 | scratch | HCLTavg sample 2 |  |  |  |
| AV-2892 | scratch | HCLTavg sample 1 |  |  |  |
| AV-2893 | scratch | HCLTavg shift 5 |  |  |  |
| AV-2894 | scratch | HCLTavg shift 4 |  |  |  |
| AV-2895 | scratch | HCLTavg shift 3 |  |  |  |
| AV-2896 | scratch | HCLTavg shift 2 |  |  |  |
| AV-2897 | scratch | HCLTavg shift 1 |  |  |  |
| AV-2898 | scratch | HCLTavg sum |  |  |  |
| AV-2899 | scratch | HCLTavg average |  |  |  |
| AV-2900 | scratch | OATavg - RATavg |  |  |  |
| AV-2901 | scratch | -x |  |  |  |
| AV-2902 | scratch | |x| |  |  |  |
| AV-2903 | scratch | denominator guard |  |  |  |
| AV-2904 | scratch | MATavg - RATavg |  |  |  |
| AV-2905 | scratch | (MAT-RAT)/(OAT-RAT) |  |  |  |
| AV-2906 | scratch | %OA from temperatures |  |  |  |
| AV-2907 | scratch | airflow guard |  |  |  |
| AV-2908 | scratch | OA flow / total |  |  |  |
| AV-2909 | scratch | %OA from AFMS |  |  |  |
| AV-2910 | scratch | 5.16.14.6.b %OA |  |  |  |
| AV-2911 | scratch | airflow guard |  |  |  |
| AV-2912 | scratch | MinOAsp / total airflow |  |  |  |
| AV-2913 | scratch | 5.16.14.6.c %OAmin |  |  |  |
| AV-2916 | scratch | position used for the operating state |  |  |  |
| AV-2917 | scratch | upper bound: MaxRA-P (return fan) or 100 % |  |  |  |
| AV-2918 | scratch | lower bound: MinOA-P (common) or 0 % |  |  |  |
| AV-2919 | scratch | b + tol |  |  |  |
| AV-2920 | scratch | b - tol |  |  |  |
| AV-2921 | scratch | b + tol |  |  |  |
| AV-2922 | scratch | b - tol |  |  |  |
| AV-2923 | scratch | lower + tol |  |  |  |
| AV-2924 | scratch | upper - tol |  |  |  |
| AV-2925 | scratch | OS#5 |  |  |  |
| AV-2926 | scratch | OS#3? |  |  |  |
| AV-2927 | scratch | OS#2? |  |  |  |
| AV-2928 | scratch | operating state number |  |  |  |
| AV-2930 | scratch | previous operating state |  |  |  |
| AV-2931 | scratch | OS changes in minute -59 |  |  |  |
| AV-2932 | scratch | OS changes in minute -58 |  |  |  |
| AV-2933 | scratch | OS changes in minute -57 |  |  |  |
| AV-2934 | scratch | OS changes in minute -56 |  |  |  |
| AV-2935 | scratch | OS changes in minute -55 |  |  |  |
| AV-2936 | scratch | OS changes in minute -54 |  |  |  |
| AV-2937 | scratch | OS changes in minute -53 |  |  |  |
| AV-2938 | scratch | OS changes in minute -52 |  |  |  |
| AV-2939 | scratch | OS changes in minute -51 |  |  |  |
| AV-2940 | scratch | OS changes in minute -50 |  |  |  |
| AV-2941 | scratch | OS changes in minute -49 |  |  |  |
| AV-2942 | scratch | OS changes in minute -48 |  |  |  |
| AV-2943 | scratch | OS changes in minute -47 |  |  |  |
| AV-2944 | scratch | OS changes in minute -46 |  |  |  |
| AV-2945 | scratch | OS changes in minute -45 |  |  |  |
| AV-2946 | scratch | OS changes in minute -44 |  |  |  |
| AV-2947 | scratch | OS changes in minute -43 |  |  |  |
| AV-2948 | scratch | OS changes in minute -42 |  |  |  |
| AV-2949 | scratch | OS changes in minute -41 |  |  |  |
| AV-2950 | scratch | OS changes in minute -40 |  |  |  |
| AV-2951 | scratch | OS changes in minute -39 |  |  |  |
| AV-2952 | scratch | OS changes in minute -38 |  |  |  |
| AV-2953 | scratch | OS changes in minute -37 |  |  |  |
| AV-2954 | scratch | OS changes in minute -36 |  |  |  |
| AV-2955 | scratch | OS changes in minute -35 |  |  |  |
| AV-2956 | scratch | OS changes in minute -34 |  |  |  |
| AV-2957 | scratch | OS changes in minute -33 |  |  |  |
| AV-2958 | scratch | OS changes in minute -32 |  |  |  |
| AV-2959 | scratch | OS changes in minute -31 |  |  |  |
| AV-2960 | scratch | OS changes in minute -30 |  |  |  |
| AV-2961 | scratch | OS changes in minute -29 |  |  |  |
| AV-2962 | scratch | OS changes in minute -28 |  |  |  |
| AV-2963 | scratch | OS changes in minute -27 |  |  |  |
| AV-2964 | scratch | OS changes in minute -26 |  |  |  |
| AV-2965 | scratch | OS changes in minute -25 |  |  |  |
| AV-2966 | scratch | OS changes in minute -24 |  |  |  |
| AV-2967 | scratch | OS changes in minute -23 |  |  |  |
| AV-2968 | scratch | OS changes in minute -22 |  |  |  |
| AV-2969 | scratch | OS changes in minute -21 |  |  |  |
| AV-2970 | scratch | OS changes in minute -20 |  |  |  |
| AV-2971 | scratch | OS changes in minute -19 |  |  |  |
| AV-2972 | scratch | OS changes in minute -18 |  |  |  |
| AV-2973 | scratch | OS changes in minute -17 |  |  |  |
| AV-2974 | scratch | OS changes in minute -16 |  |  |  |
| AV-2975 | scratch | OS changes in minute -15 |  |  |  |
| AV-2976 | scratch | OS changes in minute -14 |  |  |  |
| AV-2977 | scratch | OS changes in minute -13 |  |  |  |
| AV-2978 | scratch | OS changes in minute -12 |  |  |  |
| AV-2979 | scratch | OS changes in minute -11 |  |  |  |
| AV-2980 | scratch | OS changes in minute -10 |  |  |  |
| AV-2981 | scratch | OS changes in minute -9 |  |  |  |
| AV-2982 | scratch | OS changes in minute -8 |  |  |  |
| AV-2983 | scratch | OS changes in minute -7 |  |  |  |
| AV-2984 | scratch | OS changes in minute -6 |  |  |  |
| AV-2985 | scratch | OS changes in minute -5 |  |  |  |
| AV-2986 | scratch | OS changes in minute -4 |  |  |  |
| AV-2987 | scratch | OS changes in minute -3 |  |  |  |
| AV-2988 | scratch | OS changes in minute -2 |  |  |  |
| AV-2989 | scratch | OS changes in minute -1 |  |  |  |
| AV-2990 | scratch | OS changes in the current minute |  |  |  |
| AV-2991 | scratch | current + event |  |  |  |
| AV-2993 | scratch | 5.16.14.6.d sum over 60 minutes part |  |  |  |
| AV-2994 | scratch | 5.16.14.6.d sum over 60 minutes part |  |  |  |
| AV-2995 | scratch | 5.16.14.6.d sum over 60 minutes part |  |  |  |
| AV-2996 | scratch | 5.16.14.6.d sum over 60 minutes part |  |  |  |
| AV-2997 | scratch | 5.16.14.6.d sum over 60 minutes |  |  |  |
| AV-2998 | scratch | zone group 1 previous mode |  |  |  |
| AV-2999 | scratch | zone group 2 previous mode |  |  |  |
| AV-3000 | scratch | zone group 3 previous mode |  |  |  |
| AV-3001 | scratch | zone group 4 previous mode |  |  |  |
| AV-3002 | scratch | TestModeDelay s |  |  |  |
| AV-3003 | scratch | ModeDelay s |  |  |  |
| AV-3004 | scratch | ModeDelay (0 in test mode) |  |  |  |
| AV-3005 | scratch | AlarmDelay s |  |  |  |
| AV-3006 | scratch | AlarmDelay (0 in test mode) |  |  |  |
| AV-3007 | scratch | TSF* (cooling coil) |  |  |  |
| AV-3008 | scratch | TSF* (heating coil) |  |  |  |
| AV-3009 | scratch | eps_SAT^2 |  |  |  |
| AV-3010 | scratch | eps_MAT^2 |  |  |  |
| AV-3011 | scratch | eps_SAT^2+eps_MAT^2 |  |  |  |
| AV-3012 | scratch | sqrt FC#8 arg guard |  |  |  |
| AV-3013 | scratch | sqrt FC#8 a+1 |  |  |  |
| AV-3014 | scratch | sqrt FC#8 start |  |  |  |
| AV-3015 | scratch | guard |  |  |  |
| AV-3016 | scratch | sqrt FC#8 a/y |  |  |  |
| AV-3017 | scratch | sqrt FC#8 y+a/y |  |  |  |
| AV-3018 | scratch | sqrt FC#8 iteration 1 |  |  |  |
| AV-3019 | scratch | guard |  |  |  |
| AV-3020 | scratch | sqrt FC#8 a/y |  |  |  |
| AV-3021 | scratch | sqrt FC#8 y+a/y |  |  |  |
| AV-3022 | scratch | sqrt FC#8 iteration 2 |  |  |  |
| AV-3023 | scratch | guard |  |  |  |
| AV-3024 | scratch | sqrt FC#8 a/y |  |  |  |
| AV-3025 | scratch | sqrt FC#8 y+a/y |  |  |  |
| AV-3026 | scratch | sqrt FC#8 iteration 3 |  |  |  |
| AV-3027 | scratch | guard |  |  |  |
| AV-3028 | scratch | sqrt FC#8 a/y |  |  |  |
| AV-3029 | scratch | sqrt FC#8 y+a/y |  |  |  |
| AV-3030 | scratch | sqrt FC#8 iteration 4 |  |  |  |
| AV-3031 | scratch | guard |  |  |  |
| AV-3032 | scratch | sqrt FC#8 a/y |  |  |  |
| AV-3033 | scratch | sqrt FC#8 y+a/y |  |  |  |
| AV-3034 | scratch | sqrt FC#8 iteration 5 |  |  |  |
| AV-3035 | scratch | guard |  |  |  |
| AV-3036 | scratch | sqrt FC#8 a/y |  |  |  |
| AV-3037 | scratch | sqrt FC#8 y+a/y |  |  |  |
| AV-3038 | scratch | sqrt FC#8 iteration 6 |  |  |  |
| AV-3039 | scratch | eps_MAT^2 |  |  |  |
| AV-3040 | scratch | eps_OAT^2 |  |  |  |
| AV-3041 | scratch | eps_MAT^2+eps_OAT^2 |  |  |  |
| AV-3042 | scratch | sqrt FC#10 arg guard |  |  |  |
| AV-3043 | scratch | sqrt FC#10 a+1 |  |  |  |
| AV-3044 | scratch | sqrt FC#10 start |  |  |  |
| AV-3045 | scratch | guard |  |  |  |
| AV-3046 | scratch | sqrt FC#10 a/y |  |  |  |
| AV-3047 | scratch | sqrt FC#10 y+a/y |  |  |  |
| AV-3048 | scratch | sqrt FC#10 iteration 1 |  |  |  |
| AV-3049 | scratch | guard |  |  |  |
| AV-3050 | scratch | sqrt FC#10 a/y |  |  |  |
| AV-3051 | scratch | sqrt FC#10 y+a/y |  |  |  |
| AV-3052 | scratch | sqrt FC#10 iteration 2 |  |  |  |
| AV-3053 | scratch | guard |  |  |  |
| AV-3054 | scratch | sqrt FC#10 a/y |  |  |  |
| AV-3055 | scratch | sqrt FC#10 y+a/y |  |  |  |
| AV-3056 | scratch | sqrt FC#10 iteration 3 |  |  |  |
| AV-3057 | scratch | guard |  |  |  |
| AV-3058 | scratch | sqrt FC#10 a/y |  |  |  |
| AV-3059 | scratch | sqrt FC#10 y+a/y |  |  |  |
| AV-3060 | scratch | sqrt FC#10 iteration 4 |  |  |  |
| AV-3061 | scratch | guard |  |  |  |
| AV-3062 | scratch | sqrt FC#10 a/y |  |  |  |
| AV-3063 | scratch | sqrt FC#10 y+a/y |  |  |  |
| AV-3064 | scratch | sqrt FC#10 iteration 5 |  |  |  |
| AV-3065 | scratch | guard |  |  |  |
| AV-3066 | scratch | sqrt FC#10 a/y |  |  |  |
| AV-3067 | scratch | sqrt FC#10 y+a/y |  |  |  |
| AV-3068 | scratch | sqrt FC#10 iteration 6 |  |  |  |
| AV-3069 | scratch | eps_CCET^2 |  |  |  |
| AV-3070 | scratch | eps_CCLT^2 |  |  |  |
| AV-3071 | scratch | eps_CCET^2+eps_CCLT^2 |  |  |  |
| AV-3072 | scratch | sqrt FC#14 arg guard |  |  |  |
| AV-3073 | scratch | sqrt FC#14 a+1 |  |  |  |
| AV-3074 | scratch | sqrt FC#14 start |  |  |  |
| AV-3075 | scratch | guard |  |  |  |
| AV-3076 | scratch | sqrt FC#14 a/y |  |  |  |
| AV-3077 | scratch | sqrt FC#14 y+a/y |  |  |  |
| AV-3078 | scratch | sqrt FC#14 iteration 1 |  |  |  |
| AV-3079 | scratch | guard |  |  |  |
| AV-3080 | scratch | sqrt FC#14 a/y |  |  |  |
| AV-3081 | scratch | sqrt FC#14 y+a/y |  |  |  |
| AV-3082 | scratch | sqrt FC#14 iteration 2 |  |  |  |
| AV-3083 | scratch | guard |  |  |  |
| AV-3084 | scratch | sqrt FC#14 a/y |  |  |  |
| AV-3085 | scratch | sqrt FC#14 y+a/y |  |  |  |
| AV-3086 | scratch | sqrt FC#14 iteration 3 |  |  |  |
| AV-3087 | scratch | guard |  |  |  |
| AV-3088 | scratch | sqrt FC#14 a/y |  |  |  |
| AV-3089 | scratch | sqrt FC#14 y+a/y |  |  |  |
| AV-3090 | scratch | sqrt FC#14 iteration 4 |  |  |  |
| AV-3091 | scratch | guard |  |  |  |
| AV-3092 | scratch | sqrt FC#14 a/y |  |  |  |
| AV-3093 | scratch | sqrt FC#14 y+a/y |  |  |  |
| AV-3094 | scratch | sqrt FC#14 iteration 5 |  |  |  |
| AV-3095 | scratch | guard |  |  |  |
| AV-3096 | scratch | sqrt FC#14 a/y |  |  |  |
| AV-3097 | scratch | sqrt FC#14 y+a/y |  |  |  |
| AV-3098 | scratch | sqrt FC#14 iteration 6 |  |  |  |
| AV-3099 | scratch | eps_HCET^2 |  |  |  |
| AV-3100 | scratch | eps_HCLT^2 |  |  |  |
| AV-3101 | scratch | eps_HCET^2+eps_HCLT^2 |  |  |  |
| AV-3102 | scratch | sqrt FC#15 arg guard |  |  |  |
| AV-3103 | scratch | sqrt FC#15 a+1 |  |  |  |
| AV-3104 | scratch | sqrt FC#15 start |  |  |  |
| AV-3105 | scratch | guard |  |  |  |
| AV-3106 | scratch | sqrt FC#15 a/y |  |  |  |
| AV-3107 | scratch | sqrt FC#15 y+a/y |  |  |  |
| AV-3108 | scratch | sqrt FC#15 iteration 1 |  |  |  |
| AV-3109 | scratch | guard |  |  |  |
| AV-3110 | scratch | sqrt FC#15 a/y |  |  |  |
| AV-3111 | scratch | sqrt FC#15 y+a/y |  |  |  |
| AV-3112 | scratch | sqrt FC#15 iteration 2 |  |  |  |
| AV-3113 | scratch | guard |  |  |  |
| AV-3114 | scratch | sqrt FC#15 a/y |  |  |  |
| AV-3115 | scratch | sqrt FC#15 y+a/y |  |  |  |
| AV-3116 | scratch | sqrt FC#15 iteration 3 |  |  |  |
| AV-3117 | scratch | guard |  |  |  |
| AV-3118 | scratch | sqrt FC#15 a/y |  |  |  |
| AV-3119 | scratch | sqrt FC#15 y+a/y |  |  |  |
| AV-3120 | scratch | sqrt FC#15 iteration 4 |  |  |  |
| AV-3121 | scratch | guard |  |  |  |
| AV-3122 | scratch | sqrt FC#15 a/y |  |  |  |
| AV-3123 | scratch | sqrt FC#15 y+a/y |  |  |  |
| AV-3124 | scratch | sqrt FC#15 iteration 5 |  |  |  |
| AV-3125 | scratch | guard |  |  |  |
| AV-3126 | scratch | sqrt FC#15 a/y |  |  |  |
| AV-3127 | scratch | sqrt FC#15 y+a/y |  |  |  |
| AV-3128 | scratch | sqrt FC#15 iteration 6 |  |  |  |
| AV-3129 | scratch | DSPSP - eps |  |  |  |
| AV-3130 | scratch | 99 - eps_VFDSPD |  |  |  |
| AV-3131 | scratch | RATavg - eps |  |  |  |
| AV-3132 | scratch | OATavg - eps |  |  |  |
| AV-3133 | scratch | min |  |  |  |
| AV-3134 | scratch | min - eps_MAT |  |  |  |
| AV-3135 | scratch | MATavg - eps_MAT |  |  |  |
| AV-3136 | scratch | RAT+eps |  |  |  |
| AV-3137 | scratch | OAT+eps |  |  |  |
| AV-3138 | scratch | max |  |  |  |
| AV-3139 | scratch | SAT + eps_SAT |  |  |  |
| AV-3140 | scratch | MAT - eps_MAT |  |  |  |
| AV-3141 | scratch | + TSF |  |  |  |
| AV-3142 | scratch | RAT-OAT |  |  |  |
| AV-3143 | scratch | -x |  |  |  |
| AV-3144 | scratch | |RAT-OAT| |  |  |  |
| AV-3145 | scratch | %OA - %OAmin |  |  |  |
| AV-3146 | scratch | -x |  |  |  |
| AV-3147 | scratch | |%OA-%OAmin| |  |  |  |
| AV-3148 | scratch | SATSP - eps |  |  |  |
| AV-3149 | scratch | SAT - TSF |  |  |  |
| AV-3150 | scratch | SAT - TSF - MAT |  |  |  |
| AV-3151 | scratch | -x |  |  |  |
| AV-3152 | scratch | |SAT-TSF-MAT| |  |  |  |
| AV-3153 | scratch | OATavg - eps_OAT |  |  |  |
| AV-3154 | scratch | SATSP - TSF |  |  |  |
| AV-3155 | scratch | + eps_SAT |  |  |  |
| AV-3156 | scratch | MAT-OAT |  |  |  |
| AV-3157 | scratch | -x |  |  |  |
| AV-3158 | scratch | |MAT-OAT| |  |  |  |
| AV-3159 | scratch | SATSP - TSF |  |  |  |
| AV-3160 | scratch | - eps_SAT |  |  |  |
| AV-3161 | scratch | OATavg + eps_OAT |  |  |  |
| AV-3162 | scratch | SAT - eps |  |  |  |
| AV-3163 | scratch | - TSF |  |  |  |
| AV-3164 | scratch | MAT + eps |  |  |  |
| AV-3165 | scratch | SATSP + eps |  |  |  |
| AV-3166 | scratch | CCETavg - CCLTavg |  |  |  |
| AV-3167 | scratch | sqrt + TSF* |  |  |  |
| AV-3168 | scratch | HCLTavg - HCETavg |  |  |  |
| AV-3169 | scratch | sqrt + TSF* |  |  |  |
| BV-2556 | scratch | preload averages while AHU off |  |  |  |
| BV-2557 | scratch | sat sampling pulse |  |  |  |
| BV-2558 | scratch | mat sampling pulse |  |  |  |
| BV-2559 | scratch | rat sampling pulse |  |  |  |
| BV-2560 | scratch | oat sampling pulse |  |  |  |
| BV-2561 | scratch | dsp sampling pulse |  |  |  |
| BV-2562 | scratch | ccet sampling pulse |  |  |  |
| BV-2563 | scratch | cclt sampling pulse |  |  |  |
| BV-2564 | scratch | hcet sampling pulse |  |  |  |
| BV-2565 | scratch | hclt sampling pulse |  |  |  |
| BV-2566 | scratch | |den| > 0.01 (<=) |  |  |  |
| BV-2567 | scratch | |den| > 0.01 |  |  |  |
| BV-2568 | scratch | return-fan unit (5.16.14.2) == 3 |  |  |  |
| BV-2569 | scratch | return-fan unit (5.16.14.2) == 4 |  |  |  |
| BV-2570 | scratch | return-fan unit (5.16.14.2) |  |  |  |
| BV-2571 | scratch | common damper (5.16.14.4) |  |  |  |
| BV-2572 | scratch | relief, common damper |  |  |  |
| BV-2573 | scratch | position at lower bound |  |  |  |
| BV-2574 | scratch | position at upper bound |  |  |  |
| BV-2575 | scratch | minimum-OA end (return damper at MaxRA-P / economizer at minimum) |  |  |  |
| BV-2576 | scratch | full-economizer end (return damper at 0 / economizer at 100 %) |  |  |  |
| BV-2577 | scratch | position above the lower bound (<=) |  |  |  |
| BV-2578 | scratch | position above the lower bound |  |  |  |
| BV-2579 | scratch | position below the upper bound (<=) |  |  |  |
| BV-2580 | scratch | position below the upper bound |  |  |  |
| BV-2581 | scratch | strictly between the bounds |  |  |  |
| BV-2582 | scratch | HC > 0 (<=) |  |  |  |
| BV-2583 | scratch | HC > 0 |  |  |  |
| BV-2584 | scratch | CC > 0 (<=) |  |  |  |
| BV-2585 | scratch | CC > 0 |  |  |  |
| BV-2586 | scratch | OS#1 heating |  |  |  |
| BV-2587 | scratch | OS#2 free cooling, modulating OA |  |  |  |
| BV-2588 | scratch | OS#3 mechanical + economizer cooling |  |  |  |
| BV-2589 | scratch | OS#4 mechanical cooling, minimum OA |  |  |  |
| BV-2590 | scratch | OS unchanged |  |  |  |
| BV-2591 | scratch | operating state changed this scan |  |  |  |
| BV-2592 | scratch | 1-minute pulse |  |  |  |
| BV-2593 | scratch | zone group 1 mode unchanged |  |  |  |
| BV-2594 | scratch | zone group 1 mode changed |  |  |  |
| BV-2595 | scratch | zone group 2 mode unchanged |  |  |  |
| BV-2596 | scratch | zone group 2 mode changed |  |  |  |
| BV-2597 | scratch | zone group 3 mode unchanged |  |  |  |
| BV-2598 | scratch | zone group 3 mode changed |  |  |  |
| BV-2599 | scratch | zone group 4 mode unchanged |  |  |  |
| BV-2600 | scratch | zone group 4 mode changed |  |  |  |
| BV-2601 | scratch | mode of any Zone Group changed |  |  |  |
| BV-2602 | scratch | test mode command edge |  |  |  |
| BV-2603 | scratch | 5.16.14.14 test mode active |  |  |  |
| BV-2604 | scratch | 5.16.14.11.b ModeDelay after a mode change |  |  |  |
| BV-2605 | scratch | 5.16.14.11 evaluation suspended: AHU not operating or ModeDelay |  |  |  |
| BV-2606 | scratch | DSPavg < DSPSP - eps_DSP (<=) |  |  |  |
| BV-2607 | scratch | DSPavg < DSPSP - eps_DSP |  |  |  |
| BV-2608 | scratch | VFDSPD >= 99 % - eps_VFDSPD |  |  |  |
| BV-2609 | scratch | FC#1 |  |  |  |
| BV-2610 | scratch | FC#2 MATavg + eps_MAT < min(...) (<=) |  |  |  |
| BV-2611 | scratch | FC#2 MATavg + eps_MAT < min(...) |  |  |  |
| BV-2612 | scratch | FC#3 MATavg - eps_MAT > max(...) (<=) |  |  |  |
| BV-2613 | scratch | FC#3 MATavg - eps_MAT > max(...) |  |  |  |
| BV-2614 | scratch | FC#4 OS > OSMAX (<=) |  |  |  |
| BV-2615 | scratch | FC#4 OS > OSMAX |  |  |  |
| BV-2616 | scratch | FC#5 SATavg + eps_SAT <= MATavg - eps_MAT + TSF |  |  |  |
| BV-2617 | scratch | |RATavg - OATavg| >= TMIN |  |  |  |
| BV-2618 | scratch | |%OA - %OAmin| > eps_F (<=) |  |  |  |
| BV-2619 | scratch | |%OA - %OAmin| > eps_F |  |  |  |
| BV-2620 | scratch | FC#6 |  |  |  |
| BV-2621 | scratch | SATavg < SATSP - eps_SAT (<=) |  |  |  |
| BV-2622 | scratch | SATavg < SATSP - eps_SAT |  |  |  |
| BV-2623 | scratch | HC >= 99 % |  |  |  |
| BV-2624 | scratch | FC#7 |  |  |  |
| BV-2625 | scratch | FC#8 (<=) |  |  |  |
| BV-2626 | scratch | FC#8 |  |  |  |
| BV-2627 | scratch | FC#9 (<=) |  |  |  |
| BV-2628 | scratch | FC#9 |  |  |  |
| BV-2629 | scratch | FC#10 (<=) |  |  |  |
| BV-2630 | scratch | FC#10 |  |  |  |
| BV-2631 | scratch | FC#11 (<=) |  |  |  |
| BV-2632 | scratch | FC#11 |  |  |  |
| BV-2633 | scratch | FC#12 SATavg - eps_SAT - TSF >= MATavg + eps_MAT |  |  |  |
| BV-2634 | scratch | SATavg > SATSP + eps_SAT (<=) |  |  |  |
| BV-2635 | scratch | SATavg > SATSP + eps_SAT |  |  |  |
| BV-2636 | scratch | CC >= 99 % |  |  |  |
| BV-2637 | scratch | FC#13 |  |  |  |
| BV-2638 | scratch | FC#14 |  |  |  |
| BV-2639 | scratch | FC#15 |  |  |  |
| BV-2640 | scratch | FC#1 condition (applicable OS, not suspended) |  |  |  |
| BV-2642 | scratch | FC#1 DSP too low with fan at full speed post-exit suppression active |  |  |  |
| BV-2643 | scratch | FC#1 DSP too low with fan at full speed condition armed |  |  |  |
| BV-2644 | scratch | FC#1 DSP too low with fan at full speed entry delay |  |  |  |
| BV-2645 | scratch | FC#1 DSP too low with fan at full speed exit hysteresis |  |  |  |
| BV-2646 | scratch | FC#1 DSP too low with fan at full speed post-exit timer |  |  |  |
| BV-2648 | scratch | FC#1 DSP too low with fan at full speed announced |  |  |  |
| BV-2650 | scratch | FC#1 DSP too low with fan at full speed acknowledged and cleared |  |  |  |
| BV-2651 | scratch | FC#1 DSP too low with fan at full speed latch |  |  |  |
| BV-2653 | scratch | FC#2 condition (applicable OS, not suspended) |  |  |  |
| BV-2655 | scratch | FC#2 MAT too low; should be between RAT and OAT post-exit suppression active |  |  |  |
| BV-2656 | scratch | FC#2 MAT too low; should be between RAT and OAT condition armed |  |  |  |
| BV-2657 | scratch | FC#2 MAT too low; should be between RAT and OAT entry delay |  |  |  |
| BV-2658 | scratch | FC#2 MAT too low; should be between RAT and OAT exit hysteresis |  |  |  |
| BV-2659 | scratch | FC#2 MAT too low; should be between RAT and OAT post-exit timer |  |  |  |
| BV-2661 | scratch | FC#2 MAT too low; should be between RAT and OAT announced |  |  |  |
| BV-2663 | scratch | FC#2 MAT too low; should be between RAT and OAT acknowledged and cleared |  |  |  |
| BV-2664 | scratch | FC#2 MAT too low; should be between RAT and OAT latch |  |  |  |
| BV-2666 | scratch | FC#3 condition (applicable OS, not suspended) |  |  |  |
| BV-2668 | scratch | FC#3 MAT too high; should be between RAT and OAT post-exit suppression active |  |  |  |
| BV-2669 | scratch | FC#3 MAT too high; should be between RAT and OAT condition armed |  |  |  |
| BV-2670 | scratch | FC#3 MAT too high; should be between RAT and OAT entry delay |  |  |  |
| BV-2671 | scratch | FC#3 MAT too high; should be between RAT and OAT exit hysteresis |  |  |  |
| BV-2672 | scratch | FC#3 MAT too high; should be between RAT and OAT post-exit timer |  |  |  |
| BV-2674 | scratch | FC#3 MAT too high; should be between RAT and OAT announced |  |  |  |
| BV-2676 | scratch | FC#3 MAT too high; should be between RAT and OAT acknowledged and cleared |  |  |  |
| BV-2677 | scratch | FC#3 MAT too high; should be between RAT and OAT latch |  |  |  |
| BV-2679 | scratch | FC#4 condition (applicable OS, not suspended) |  |  |  |
| BV-2681 | scratch | FC#4 Too many changes in operating state post-exit suppression active |  |  |  |
| BV-2682 | scratch | FC#4 Too many changes in operating state condition armed |  |  |  |
| BV-2683 | scratch | FC#4 Too many changes in operating state entry delay |  |  |  |
| BV-2684 | scratch | FC#4 Too many changes in operating state exit hysteresis |  |  |  |
| BV-2685 | scratch | FC#4 Too many changes in operating state post-exit timer |  |  |  |
| BV-2687 | scratch | FC#4 Too many changes in operating state announced |  |  |  |
| BV-2689 | scratch | FC#4 Too many changes in operating state acknowledged and cleared |  |  |  |
| BV-2690 | scratch | FC#4 Too many changes in operating state latch |  |  |  |
| BV-2692 | scratch | FC#5 applies in OS == 1 |  |  |  |
| BV-2693 | scratch | FC#5 condition (applicable OS, not suspended) |  |  |  |
| BV-2695 | scratch | FC#5 suppressed (operator / hierarchical) |  |  |  |
| BV-2696 | scratch | FC#5 SAT too low; should be higher than MAT post-exit suppression active |  |  |  |
| BV-2697 | scratch | FC#5 SAT too low; should be higher than MAT condition armed |  |  |  |
| BV-2698 | scratch | FC#5 SAT too low; should be higher than MAT entry delay |  |  |  |
| BV-2699 | scratch | FC#5 SAT too low; should be higher than MAT exit hysteresis |  |  |  |
| BV-2700 | scratch | FC#5 SAT too low; should be higher than MAT post-exit timer |  |  |  |
| BV-2702 | scratch | FC#5 SAT too low; should be higher than MAT announced |  |  |  |
| BV-2704 | scratch | FC#5 SAT too low; should be higher than MAT acknowledged and cleared |  |  |  |
| BV-2705 | scratch | FC#5 SAT too low; should be higher than MAT latch |  |  |  |
| BV-2707 | scratch | FC#6 applies in OS == 1 |  |  |  |
| BV-2708 | scratch | FC#6 applies in OS == 4 |  |  |  |
| BV-2709 | scratch | FC#6 applies in OS |  |  |  |
| BV-2710 | scratch | FC#6 condition (applicable OS, not suspended) |  |  |  |
| BV-2712 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin post-exit suppression active |  |  |  |
| BV-2713 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin condition armed |  |  |  |
| BV-2714 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin entry delay |  |  |  |
| BV-2715 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin exit hysteresis |  |  |  |
| BV-2716 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin post-exit timer |  |  |  |
| BV-2718 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin announced |  |  |  |
| BV-2720 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin acknowledged and cleared |  |  |  |
| BV-2721 | scratch | FC#6 OA fraction too low or too high; should equal %OAmin latch |  |  |  |
| BV-2723 | scratch | FC#7 applies in OS == 1 |  |  |  |
| BV-2724 | scratch | FC#7 condition (applicable OS, not suspended) |  |  |  |
| BV-2726 | scratch | FC#7 suppressed (operator / hierarchical) |  |  |  |
| BV-2727 | scratch | FC#7 SAT too low in full heating post-exit suppression active |  |  |  |
| BV-2728 | scratch | FC#7 SAT too low in full heating condition armed |  |  |  |
| BV-2729 | scratch | FC#7 SAT too low in full heating entry delay |  |  |  |
| BV-2730 | scratch | FC#7 SAT too low in full heating exit hysteresis |  |  |  |
| BV-2731 | scratch | FC#7 SAT too low in full heating post-exit timer |  |  |  |
| BV-2733 | scratch | FC#7 SAT too low in full heating announced |  |  |  |
| BV-2735 | scratch | FC#7 SAT too low in full heating acknowledged and cleared |  |  |  |
| BV-2736 | scratch | FC#7 SAT too low in full heating latch |  |  |  |
| BV-2738 | scratch | FC#8 applies in OS == 2 |  |  |  |
| BV-2739 | scratch | FC#8 condition (applicable OS, not suspended) |  |  |  |
| BV-2741 | scratch | FC#8 SAT and MAT should be approximately equal post-exit suppression active |  |  |  |
| BV-2742 | scratch | FC#8 SAT and MAT should be approximately equal condition armed |  |  |  |
| BV-2743 | scratch | FC#8 SAT and MAT should be approximately equal entry delay |  |  |  |
| BV-2744 | scratch | FC#8 SAT and MAT should be approximately equal exit hysteresis |  |  |  |
| BV-2745 | scratch | FC#8 SAT and MAT should be approximately equal post-exit timer |  |  |  |
| BV-2747 | scratch | FC#8 SAT and MAT should be approximately equal announced |  |  |  |
| BV-2749 | scratch | FC#8 SAT and MAT should be approximately equal acknowledged and cleared |  |  |  |
| BV-2750 | scratch | FC#8 SAT and MAT should be approximately equal latch |  |  |  |
| BV-2752 | scratch | FC#9 applies in OS == 2 |  |  |  |
| BV-2753 | scratch | FC#9 condition (applicable OS, not suspended) |  |  |  |
| BV-2755 | scratch | FC#9 OAT too high for free cooling without mechanical cooling post-exit suppression active |  |  |  |
| BV-2756 | scratch | FC#9 OAT too high for free cooling without mechanical cooling condition armed |  |  |  |
| BV-2757 | scratch | FC#9 OAT too high for free cooling without mechanical cooling entry delay |  |  |  |
| BV-2758 | scratch | FC#9 OAT too high for free cooling without mechanical cooling exit hysteresis |  |  |  |
| BV-2759 | scratch | FC#9 OAT too high for free cooling without mechanical cooling post-exit timer |  |  |  |
| BV-2761 | scratch | FC#9 OAT too high for free cooling without mechanical cooling announced |  |  |  |
| BV-2763 | scratch | FC#9 OAT too high for free cooling without mechanical cooling acknowledged and cleared |  |  |  |
| BV-2764 | scratch | FC#9 OAT too high for free cooling without mechanical cooling latch |  |  |  |
| BV-2766 | scratch | FC#10 applies in OS == 3 |  |  |  |
| BV-2767 | scratch | FC#10 condition (applicable OS, not suspended) |  |  |  |
| BV-2769 | scratch | FC#10 OAT and MAT should be approximately equal post-exit suppression active |  |  |  |
| BV-2770 | scratch | FC#10 OAT and MAT should be approximately equal condition armed |  |  |  |
| BV-2771 | scratch | FC#10 OAT and MAT should be approximately equal entry delay |  |  |  |
| BV-2772 | scratch | FC#10 OAT and MAT should be approximately equal exit hysteresis |  |  |  |
| BV-2773 | scratch | FC#10 OAT and MAT should be approximately equal post-exit timer |  |  |  |
| BV-2775 | scratch | FC#10 OAT and MAT should be approximately equal announced |  |  |  |
| BV-2777 | scratch | FC#10 OAT and MAT should be approximately equal acknowledged and cleared |  |  |  |
| BV-2778 | scratch | FC#10 OAT and MAT should be approximately equal latch |  |  |  |
| BV-2780 | scratch | FC#11 applies in OS == 3 |  |  |  |
| BV-2781 | scratch | FC#11 condition (applicable OS, not suspended) |  |  |  |
| BV-2783 | scratch | FC#11 OAT too low for mechanical cooling post-exit suppression active |  |  |  |
| BV-2784 | scratch | FC#11 OAT too low for mechanical cooling condition armed |  |  |  |
| BV-2785 | scratch | FC#11 OAT too low for mechanical cooling entry delay |  |  |  |
| BV-2786 | scratch | FC#11 OAT too low for mechanical cooling exit hysteresis |  |  |  |
| BV-2787 | scratch | FC#11 OAT too low for mechanical cooling post-exit timer |  |  |  |
| BV-2789 | scratch | FC#11 OAT too low for mechanical cooling announced |  |  |  |
| BV-2791 | scratch | FC#11 OAT too low for mechanical cooling acknowledged and cleared |  |  |  |
| BV-2792 | scratch | FC#11 OAT too low for mechanical cooling latch |  |  |  |
| BV-2794 | scratch | FC#12 applies in OS == 2 |  |  |  |
| BV-2795 | scratch | FC#12 applies in OS == 3 |  |  |  |
| BV-2796 | scratch | FC#12 applies in OS == 4 |  |  |  |
| BV-2797 | scratch | FC#12 applies in OS |  |  |  |
| BV-2798 | scratch | FC#12 condition (applicable OS, not suspended) |  |  |  |
| BV-2800 | scratch | FC#12 suppressed (operator / hierarchical) |  |  |  |
| BV-2801 | scratch | FC#12 SAT too high; should be less than MAT post-exit suppression active |  |  |  |
| BV-2802 | scratch | FC#12 SAT too high; should be less than MAT condition armed |  |  |  |
| BV-2803 | scratch | FC#12 SAT too high; should be less than MAT entry delay |  |  |  |
| BV-2804 | scratch | FC#12 SAT too high; should be less than MAT exit hysteresis |  |  |  |
| BV-2805 | scratch | FC#12 SAT too high; should be less than MAT post-exit timer |  |  |  |
| BV-2807 | scratch | FC#12 SAT too high; should be less than MAT announced |  |  |  |
| BV-2809 | scratch | FC#12 SAT too high; should be less than MAT acknowledged and cleared |  |  |  |
| BV-2810 | scratch | FC#12 SAT too high; should be less than MAT latch |  |  |  |
| BV-2812 | scratch | FC#13 applies in OS == 3 |  |  |  |
| BV-2813 | scratch | FC#13 applies in OS == 4 |  |  |  |
| BV-2814 | scratch | FC#13 applies in OS |  |  |  |
| BV-2815 | scratch | FC#13 condition (applicable OS, not suspended) |  |  |  |
| BV-2817 | scratch | FC#13 suppressed (operator / hierarchical) |  |  |  |
| BV-2818 | scratch | FC#13 SAT too high in full cooling post-exit suppression active |  |  |  |
| BV-2819 | scratch | FC#13 SAT too high in full cooling condition armed |  |  |  |
| BV-2820 | scratch | FC#13 SAT too high in full cooling entry delay |  |  |  |
| BV-2821 | scratch | FC#13 SAT too high in full cooling exit hysteresis |  |  |  |
| BV-2822 | scratch | FC#13 SAT too high in full cooling post-exit timer |  |  |  |
| BV-2824 | scratch | FC#13 SAT too high in full cooling announced |  |  |  |
| BV-2826 | scratch | FC#13 SAT too high in full cooling acknowledged and cleared |  |  |  |
| BV-2827 | scratch | FC#13 SAT too high in full cooling latch |  |  |  |
| BV-2829 | scratch | FC#14 applies in OS == 1 |  |  |  |
| BV-2830 | scratch | FC#14 applies in OS == 2 |  |  |  |
| BV-2831 | scratch | FC#14 applies in OS |  |  |  |
| BV-2832 | scratch | FC#14 condition (applicable OS, not suspended) |  |  |  |
| BV-2834 | scratch | FC#14 Temperature drop across inactive cooling coil post-exit suppression active |  |  |  |
| BV-2835 | scratch | FC#14 Temperature drop across inactive cooling coil condition armed |  |  |  |
| BV-2836 | scratch | FC#14 Temperature drop across inactive cooling coil entry delay |  |  |  |
| BV-2837 | scratch | FC#14 Temperature drop across inactive cooling coil exit hysteresis |  |  |  |
| BV-2838 | scratch | FC#14 Temperature drop across inactive cooling coil post-exit timer |  |  |  |
| BV-2840 | scratch | FC#14 Temperature drop across inactive cooling coil announced |  |  |  |
| BV-2842 | scratch | FC#14 Temperature drop across inactive cooling coil acknowledged and cleared |  |  |  |
| BV-2843 | scratch | FC#14 Temperature drop across inactive cooling coil latch |  |  |  |
| BV-2845 | scratch | FC#15 applies in OS == 2 |  |  |  |
| BV-2846 | scratch | FC#15 applies in OS == 3 |  |  |  |
| BV-2847 | scratch | FC#15 applies in OS == 4 |  |  |  |
| BV-2848 | scratch | FC#15 applies in OS |  |  |  |
| BV-2849 | scratch | FC#15 condition (applicable OS, not suspended) |  |  |  |
| BV-2851 | scratch | FC#15 Temperature rise across inactive heating coil post-exit suppression active |  |  |  |
| BV-2852 | scratch | FC#15 Temperature rise across inactive heating coil condition armed |  |  |  |
| BV-2853 | scratch | FC#15 Temperature rise across inactive heating coil entry delay |  |  |  |
| BV-2854 | scratch | FC#15 Temperature rise across inactive heating coil exit hysteresis |  |  |  |
| BV-2855 | scratch | FC#15 Temperature rise across inactive heating coil post-exit timer |  |  |  |
| BV-2857 | scratch | FC#15 Temperature rise across inactive heating coil announced |  |  |  |
| BV-2859 | scratch | FC#15 Temperature rise across inactive heating coil acknowledged and cleared |  |  |  |
| BV-2860 | scratch | FC#15 Temperature rise across inactive heating coil latch |  |  |  |

## 2. Pages

| Page | Blocks |
|---|---|
| main | 0 (seq -) |
| averages | 122 (seq 10-1220) |
| oa_fraction | 18 (seq 1230-1400) |
| operating_state | 36 (seq 1410-1760) |
| os_changes | 71 (seq 1770-2470) |
| suspend | 18 (seq 2480-2650) |
| fault_conditions | 197 (seq 2660-4620) |
| fdd_alarms | 197 (seq 4630-6590) |

## 3. Block table (spec-template format; one row per pin, stored pin names)

Generated from the same definition as the importable file. Execution order inside a program is ascending sequence number; the intentional one-scan-lag reads (shift registers, self-referencing gates, previous-value transfers) are listed by the generator validator as 'one-scan lag' warnings.

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Supply fan proven ON | Output → BV-407 | | |
| main | — | Input | Supply air temperature | Output → AV-405 | | |
| main | — | Input | Supply air temperature setpoint | Output → AV-409 | | |
| main | — | Input | Duct static pressure (DSP) | Output → AV-402 | | |
| main | — | Input | Duct static pressure setpoint | Output → AV-403 | | |
| main | — | Input | Supply fan speed command | Output → AV-404 | | |
| main | — | Input | Supply airflow Vps (sum of VAV box airflow or AFMS) | Output → AV-401 | | |
| main | — | Input | Outdoor air temperature | Output → AV-406 | | |
| main | — | Input | AHU has a heating coil (1 yes) | Output → BV-418 | | |
| main | — | Input | Zone group 1 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-430 | | |
| main | — | Input | Zone group 2 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-431 | | |
| main | — | Input | Zone group 3 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-432 | | |
| main | — | Input | Zone group 4 mode (1 Occ,2 WarmUp,3 CoolDown,4 Setback,5 Setup,6 Unocc) | Output → AV-433 | | |
| main | — | Input | Mixed air temperature (averaging sensor) | Output → AV-2272 | | |
| main | — | Input | Return air temperature | Output → AV-2217 | | |
| main | — | Input | Heating coil valve command HC | Output → AV-2382 | | |
| main | — | Input | Cooling coil valve command CC | Output → AV-2385 | | |
| main | — | Input | Return air damper command | Output → AV-2303 | | |
| main | — | Input | Economizer OA damper command | Output → AV-2304 | | |
| main | — | Input | MaxRA-P | Output → AV-2341 | | |
| main | — | Input | MinOA-P | Output → AV-2345 | | |
| main | — | Input | Active minimum OA setpoint MinOAsp | Output → AV-2186 | | |
| main | — | Input | Outdoor airflow measurement (AFMS) | Output → AV-2301 | | |
| main | — | Input | Cooling coil entering temperature (dedicated sensor) | Output → AV-2757 | | |
| main | — | Input | Cooling coil leaving temperature (dedicated sensor) | Output → AV-2758 | | |
| main | — | Input | Heating coil entering temperature (dedicated sensor) | Output → AV-2759 | | |
| main | — | Input | Heating coil leaving temperature (dedicated sensor) | Output → AV-2760 | | |
| main | — | Input | Return/relief method (0 barometric, 1 relief damper, 2 relief fan, 3 RF bldg pressure, 4 RF airflow tracking) (Default Value - 1) | Output → AV-2300 | | |
| main | — | Input | Min OA control (1 sep damper+DP, 2 sep damper+AFMS, 3 common damper+AFMS) (Default Value - 2) | Output → AV-2000 | | |
| main | — | Input | MAT sensor installed (1 yes) (Default Value - 1) | Output → BV-2550 | | |
| main | — | Input | Dedicated coil entering/leaving sensors installed (1 yes) (Default Value - 0) | Output → BV-2551 | | |
| main | — | Input | Use outdoor-air AFMS for %OA (1) instead of (MAT-RAT)/(OAT-RAT) (0) (Default Value - 0) | Output → BV-2552 | | |
| main | — | Input | Operator alarm acknowledge | Output → BV-2340 | | |
| main | — | Input | AHU in maintenance mode | Output → BV-2341 | | |
| main | — | Input | CHW plant system SystemOK | Output → BV-2343 | | |
| main | — | Input | HW plant system SystemOK | Output → BV-2344 | | |
| main | — | Input | AFDD test mode command (operator) | Output → BV-2553 | | |
| main | — | Input | TSF temperature rise across supply fan (Default Value - 1) | Output → AV-2761 | | |
| main | — | Input | TMIN min |OAT-RAT| to evaluate FC#6 (Default Value - 6) | Output → AV-2762 | | |
| main | — | Input | eps_SAT SAT sensor error (Default Value - 1) | Output → AV-2763 | | |
| main | — | Input | eps_RAT RAT sensor error (Default Value - 1) | Output → AV-2764 | | |
| main | — | Input | eps_MAT MAT sensor error (Default Value - 3) | Output → AV-2765 | | |
| main | — | Input | eps_OAT OAT sensor error (Default Value - 1) | Output → AV-2766 | | |
| main | — | Input | eps_CCET cooling coil entering sensor error (Default Value - 3) | Output → AV-2767 | | |
| main | — | Input | eps_CCLT cooling coil leaving sensor error (Default Value - 1) | Output → AV-2768 | | |
| main | — | Input | eps_HCET heating coil entering sensor error (Default Value - 3) | Output → AV-2769 | | |
| main | — | Input | eps_HCLT heating coil leaving sensor error (Default Value - 1) | Output → AV-2770 | | |
| main | — | Input | eps_F airflow error threshold (Default Value - 30) | Output → AV-2771 | | |
| main | — | Input | eps_VFDSPD VFD speed error (Default Value - 5) | Output → AV-2772 | | |
| main | — | Input | eps_DSP duct static pressure error (Default Value - 25) | Output → AV-2773 | | |
| main | — | Input | OSMAX max operating-state changes in 60 min (Default Value - 7) | Output → AV-2774 | | |
| main | — | Input | ModeDelay (Default Value - 30) | Output → AV-2775 | | |
| main | — | Input | AlarmDelay (Default Value - 30) | Output → AV-2776 | | |
| main | — | Input | TestModeDelay (Default Value - 120) | Output → AV-2777 | | |
| main | — | Input | Damper/valve position equality tolerance (operating state) (Default Value - 0.1) | Output → AV-2778 | | |
| main | — | Input | Averaging sample period sat (Default Value - 60) | Output → AV-2779 | | |
| main | — | Input | Averaging sample period mat (Default Value - 60) | Output → AV-2780 | | |
| main | — | Input | Averaging sample period rat (Default Value - 60) | Output → AV-2781 | | |
| main | — | Input | Averaging sample period oat (Default Value - 60) | Output → AV-2782 | | |
| main | — | Input | Averaging sample period dsp (Default Value - 60) | Output → AV-2783 | | |
| main | — | Input | Averaging sample period ccet (Default Value - 60) | Output → AV-2784 | | |
| main | — | Input | Averaging sample period cclt (Default Value - 60) | Output → AV-2785 | | |
| main | — | Input | Averaging sample period hcet (Default Value - 60) | Output → AV-2786 | | |
| main | — | Input | Averaging sample period hclt (Default Value - 60) | Output → AV-2787 | | |
| main | — | Input | FC#14 includes fan heat factor TSF (1/0) (Default Value - 1) | Output → BV-2554 | | |
| main | — | Input | FC#15 includes fan heat factor TSF (1/0) (Default Value - 1) | Output → BV-2555 | | |
| averages | 10 | Transfer | preload averages while AHU off | Input → BV-407 | ✓ |  |
|  |  |  |  | Output → BV-2556 |  |  |
| averages | 20 | Switch | CCET: dedicated sensor or MAT | Control → BV-2551 |  |  |
|  |  |  |  | ON → AV-2757 |  |  |
|  |  |  |  | OFF → AV-2272 |  |  |
|  |  |  |  | Output → AV-2788 |  |  |
| averages | 30 | Switch | CCLT: dedicated sensor or SAT | Control → BV-2551 |  |  |
|  |  |  |  | ON → AV-2758 |  |  |
|  |  |  |  | OFF → AV-405 |  |  |
|  |  |  |  | Output → AV-2789 |  |  |
| averages | 40 | Switch | HCET: dedicated sensor or MAT | Control → BV-2551 |  |  |
|  |  |  |  | ON → AV-2759 |  |  |
|  |  |  |  | OFF → AV-2272 |  |  |
|  |  |  |  | Output → AV-2790 |  |  |
| averages | 50 | Switch | HCLT: dedicated sensor or SAT | Control → BV-2551 |  |  |
|  |  |  |  | ON → AV-2760 |  |  |
|  |  |  |  | OFF → AV-405 |  |  |
|  |  |  |  | Output → AV-2791 |  |  |
| averages | 60 | DOM | sat sampling pulse | Delay (sec) → AV-2779 |  |  |
|  |  |  |  | Input → BV-2557 | ✓ |  |
|  |  |  |  | Output → BV-2557 |  |  |
| averages | 70 | Switch | SATavg shift 5 | Control → BV-2557 |  |  |
|  |  |  |  | ON → AV-2793 |  |  |
|  |  |  |  | OFF → AV-2792 |  |  |
|  |  |  |  | Output → AV-2797 |  |  |
| averages | 80 | Switch | SATavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-405 |  |  |
|  |  |  |  | OFF → AV-2797 |  |  |
|  |  |  |  | Output → AV-2792 |  |  |
| averages | 90 | Switch | SATavg shift 4 | Control → BV-2557 |  |  |
|  |  |  |  | ON → AV-2794 |  |  |
|  |  |  |  | OFF → AV-2793 |  |  |
|  |  |  |  | Output → AV-2798 |  |  |
| averages | 100 | Switch | SATavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-405 |  |  |
|  |  |  |  | OFF → AV-2798 |  |  |
|  |  |  |  | Output → AV-2793 |  |  |
| averages | 110 | Switch | SATavg shift 3 | Control → BV-2557 |  |  |
|  |  |  |  | ON → AV-2795 |  |  |
|  |  |  |  | OFF → AV-2794 |  |  |
|  |  |  |  | Output → AV-2799 |  |  |
| averages | 120 | Switch | SATavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-405 |  |  |
|  |  |  |  | OFF → AV-2799 |  |  |
|  |  |  |  | Output → AV-2794 |  |  |
| averages | 130 | Switch | SATavg shift 2 | Control → BV-2557 |  |  |
|  |  |  |  | ON → AV-2796 |  |  |
|  |  |  |  | OFF → AV-2795 |  |  |
|  |  |  |  | Output → AV-2800 |  |  |
| averages | 140 | Switch | SATavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-405 |  |  |
|  |  |  |  | OFF → AV-2800 |  |  |
|  |  |  |  | Output → AV-2795 |  |  |
| averages | 150 | Switch | SATavg shift 1 | Control → BV-2557 |  |  |
|  |  |  |  | ON → AV-405 |  |  |
|  |  |  |  | OFF → AV-2796 |  |  |
|  |  |  |  | Output → AV-2801 |  |  |
| averages | 160 | Switch | SATavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-405 |  |  |
|  |  |  |  | OFF → AV-2801 |  |  |
|  |  |  |  | Output → AV-2796 |  |  |
| averages | 170 | Addition | SATavg sum | Input 1 → AV-2796 |  |  |
|  |  |  |  | Input 2 → AV-2795 |  |  |
|  |  |  |  | Input 3 → AV-2794 |  |  |
|  |  |  |  | Input 4 → AV-2793 |  |  |
|  |  |  |  | Input 5 → AV-2792 |  |  |
|  |  |  |  | Output → AV-2802 |  |  |
| averages | 180 | Division | SATavg average | Input → AV-2802 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2803 |  |  |
| averages | 190 | DOM | mat sampling pulse | Delay (sec) → AV-2780 |  |  |
|  |  |  |  | Input → BV-2558 | ✓ |  |
|  |  |  |  | Output → BV-2558 |  |  |
| averages | 200 | Switch | MATavg shift 5 | Control → BV-2558 |  |  |
|  |  |  |  | ON → AV-2805 |  |  |
|  |  |  |  | OFF → AV-2804 |  |  |
|  |  |  |  | Output → AV-2809 |  |  |
| averages | 210 | Switch | MATavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2272 |  |  |
|  |  |  |  | OFF → AV-2809 |  |  |
|  |  |  |  | Output → AV-2804 |  |  |
| averages | 220 | Switch | MATavg shift 4 | Control → BV-2558 |  |  |
|  |  |  |  | ON → AV-2806 |  |  |
|  |  |  |  | OFF → AV-2805 |  |  |
|  |  |  |  | Output → AV-2810 |  |  |
| averages | 230 | Switch | MATavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2272 |  |  |
|  |  |  |  | OFF → AV-2810 |  |  |
|  |  |  |  | Output → AV-2805 |  |  |
| averages | 240 | Switch | MATavg shift 3 | Control → BV-2558 |  |  |
|  |  |  |  | ON → AV-2807 |  |  |
|  |  |  |  | OFF → AV-2806 |  |  |
|  |  |  |  | Output → AV-2811 |  |  |
| averages | 250 | Switch | MATavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2272 |  |  |
|  |  |  |  | OFF → AV-2811 |  |  |
|  |  |  |  | Output → AV-2806 |  |  |
| averages | 260 | Switch | MATavg shift 2 | Control → BV-2558 |  |  |
|  |  |  |  | ON → AV-2808 |  |  |
|  |  |  |  | OFF → AV-2807 |  |  |
|  |  |  |  | Output → AV-2812 |  |  |
| averages | 270 | Switch | MATavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2272 |  |  |
|  |  |  |  | OFF → AV-2812 |  |  |
|  |  |  |  | Output → AV-2807 |  |  |
| averages | 280 | Switch | MATavg shift 1 | Control → BV-2558 |  |  |
|  |  |  |  | ON → AV-2272 |  |  |
|  |  |  |  | OFF → AV-2808 |  |  |
|  |  |  |  | Output → AV-2813 |  |  |
| averages | 290 | Switch | MATavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2272 |  |  |
|  |  |  |  | OFF → AV-2813 |  |  |
|  |  |  |  | Output → AV-2808 |  |  |
| averages | 300 | Addition | MATavg sum | Input 1 → AV-2808 |  |  |
|  |  |  |  | Input 2 → AV-2807 |  |  |
|  |  |  |  | Input 3 → AV-2806 |  |  |
|  |  |  |  | Input 4 → AV-2805 |  |  |
|  |  |  |  | Input 5 → AV-2804 |  |  |
|  |  |  |  | Output → AV-2814 |  |  |
| averages | 310 | Division | MATavg average | Input → AV-2814 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2815 |  |  |
| averages | 320 | DOM | rat sampling pulse | Delay (sec) → AV-2781 |  |  |
|  |  |  |  | Input → BV-2559 | ✓ |  |
|  |  |  |  | Output → BV-2559 |  |  |
| averages | 330 | Switch | RATavg shift 5 | Control → BV-2559 |  |  |
|  |  |  |  | ON → AV-2817 |  |  |
|  |  |  |  | OFF → AV-2816 |  |  |
|  |  |  |  | Output → AV-2821 |  |  |
| averages | 340 | Switch | RATavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2217 |  |  |
|  |  |  |  | OFF → AV-2821 |  |  |
|  |  |  |  | Output → AV-2816 |  |  |
| averages | 350 | Switch | RATavg shift 4 | Control → BV-2559 |  |  |
|  |  |  |  | ON → AV-2818 |  |  |
|  |  |  |  | OFF → AV-2817 |  |  |
|  |  |  |  | Output → AV-2822 |  |  |
| averages | 360 | Switch | RATavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2217 |  |  |
|  |  |  |  | OFF → AV-2822 |  |  |
|  |  |  |  | Output → AV-2817 |  |  |
| averages | 370 | Switch | RATavg shift 3 | Control → BV-2559 |  |  |
|  |  |  |  | ON → AV-2819 |  |  |
|  |  |  |  | OFF → AV-2818 |  |  |
|  |  |  |  | Output → AV-2823 |  |  |
| averages | 380 | Switch | RATavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2217 |  |  |
|  |  |  |  | OFF → AV-2823 |  |  |
|  |  |  |  | Output → AV-2818 |  |  |
| averages | 390 | Switch | RATavg shift 2 | Control → BV-2559 |  |  |
|  |  |  |  | ON → AV-2820 |  |  |
|  |  |  |  | OFF → AV-2819 |  |  |
|  |  |  |  | Output → AV-2824 |  |  |
| averages | 400 | Switch | RATavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2217 |  |  |
|  |  |  |  | OFF → AV-2824 |  |  |
|  |  |  |  | Output → AV-2819 |  |  |
| averages | 410 | Switch | RATavg shift 1 | Control → BV-2559 |  |  |
|  |  |  |  | ON → AV-2217 |  |  |
|  |  |  |  | OFF → AV-2820 |  |  |
|  |  |  |  | Output → AV-2825 |  |  |
| averages | 420 | Switch | RATavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2217 |  |  |
|  |  |  |  | OFF → AV-2825 |  |  |
|  |  |  |  | Output → AV-2820 |  |  |
| averages | 430 | Addition | RATavg sum | Input 1 → AV-2820 |  |  |
|  |  |  |  | Input 2 → AV-2819 |  |  |
|  |  |  |  | Input 3 → AV-2818 |  |  |
|  |  |  |  | Input 4 → AV-2817 |  |  |
|  |  |  |  | Input 5 → AV-2816 |  |  |
|  |  |  |  | Output → AV-2826 |  |  |
| averages | 440 | Division | RATavg average | Input → AV-2826 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2827 |  |  |
| averages | 450 | DOM | oat sampling pulse | Delay (sec) → AV-2782 |  |  |
|  |  |  |  | Input → BV-2560 | ✓ |  |
|  |  |  |  | Output → BV-2560 |  |  |
| averages | 460 | Switch | OATavg shift 5 | Control → BV-2560 |  |  |
|  |  |  |  | ON → AV-2829 |  |  |
|  |  |  |  | OFF → AV-2828 |  |  |
|  |  |  |  | Output → AV-2833 |  |  |
| averages | 470 | Switch | OATavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-406 |  |  |
|  |  |  |  | OFF → AV-2833 |  |  |
|  |  |  |  | Output → AV-2828 |  |  |
| averages | 480 | Switch | OATavg shift 4 | Control → BV-2560 |  |  |
|  |  |  |  | ON → AV-2830 |  |  |
|  |  |  |  | OFF → AV-2829 |  |  |
|  |  |  |  | Output → AV-2834 |  |  |
| averages | 490 | Switch | OATavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-406 |  |  |
|  |  |  |  | OFF → AV-2834 |  |  |
|  |  |  |  | Output → AV-2829 |  |  |
| averages | 500 | Switch | OATavg shift 3 | Control → BV-2560 |  |  |
|  |  |  |  | ON → AV-2831 |  |  |
|  |  |  |  | OFF → AV-2830 |  |  |
|  |  |  |  | Output → AV-2835 |  |  |
| averages | 510 | Switch | OATavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-406 |  |  |
|  |  |  |  | OFF → AV-2835 |  |  |
|  |  |  |  | Output → AV-2830 |  |  |
| averages | 520 | Switch | OATavg shift 2 | Control → BV-2560 |  |  |
|  |  |  |  | ON → AV-2832 |  |  |
|  |  |  |  | OFF → AV-2831 |  |  |
|  |  |  |  | Output → AV-2836 |  |  |
| averages | 530 | Switch | OATavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-406 |  |  |
|  |  |  |  | OFF → AV-2836 |  |  |
|  |  |  |  | Output → AV-2831 |  |  |
| averages | 540 | Switch | OATavg shift 1 | Control → BV-2560 |  |  |
|  |  |  |  | ON → AV-406 |  |  |
|  |  |  |  | OFF → AV-2832 |  |  |
|  |  |  |  | Output → AV-2837 |  |  |
| averages | 550 | Switch | OATavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-406 |  |  |
|  |  |  |  | OFF → AV-2837 |  |  |
|  |  |  |  | Output → AV-2832 |  |  |
| averages | 560 | Addition | OATavg sum | Input 1 → AV-2832 |  |  |
|  |  |  |  | Input 2 → AV-2831 |  |  |
|  |  |  |  | Input 3 → AV-2830 |  |  |
|  |  |  |  | Input 4 → AV-2829 |  |  |
|  |  |  |  | Input 5 → AV-2828 |  |  |
|  |  |  |  | Output → AV-2838 |  |  |
| averages | 570 | Division | OATavg average | Input → AV-2838 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2839 |  |  |
| averages | 580 | DOM | dsp sampling pulse | Delay (sec) → AV-2783 |  |  |
|  |  |  |  | Input → BV-2561 | ✓ |  |
|  |  |  |  | Output → BV-2561 |  |  |
| averages | 590 | Switch | DSPavg shift 5 | Control → BV-2561 |  |  |
|  |  |  |  | ON → AV-2841 |  |  |
|  |  |  |  | OFF → AV-2840 |  |  |
|  |  |  |  | Output → AV-2845 |  |  |
| averages | 600 | Switch | DSPavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-402 |  |  |
|  |  |  |  | OFF → AV-2845 |  |  |
|  |  |  |  | Output → AV-2840 |  |  |
| averages | 610 | Switch | DSPavg shift 4 | Control → BV-2561 |  |  |
|  |  |  |  | ON → AV-2842 |  |  |
|  |  |  |  | OFF → AV-2841 |  |  |
|  |  |  |  | Output → AV-2846 |  |  |
| averages | 620 | Switch | DSPavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-402 |  |  |
|  |  |  |  | OFF → AV-2846 |  |  |
|  |  |  |  | Output → AV-2841 |  |  |
| averages | 630 | Switch | DSPavg shift 3 | Control → BV-2561 |  |  |
|  |  |  |  | ON → AV-2843 |  |  |
|  |  |  |  | OFF → AV-2842 |  |  |
|  |  |  |  | Output → AV-2847 |  |  |
| averages | 640 | Switch | DSPavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-402 |  |  |
|  |  |  |  | OFF → AV-2847 |  |  |
|  |  |  |  | Output → AV-2842 |  |  |
| averages | 650 | Switch | DSPavg shift 2 | Control → BV-2561 |  |  |
|  |  |  |  | ON → AV-2844 |  |  |
|  |  |  |  | OFF → AV-2843 |  |  |
|  |  |  |  | Output → AV-2848 |  |  |
| averages | 660 | Switch | DSPavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-402 |  |  |
|  |  |  |  | OFF → AV-2848 |  |  |
|  |  |  |  | Output → AV-2843 |  |  |
| averages | 670 | Switch | DSPavg shift 1 | Control → BV-2561 |  |  |
|  |  |  |  | ON → AV-402 |  |  |
|  |  |  |  | OFF → AV-2844 |  |  |
|  |  |  |  | Output → AV-2849 |  |  |
| averages | 680 | Switch | DSPavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-402 |  |  |
|  |  |  |  | OFF → AV-2849 |  |  |
|  |  |  |  | Output → AV-2844 |  |  |
| averages | 690 | Addition | DSPavg sum | Input 1 → AV-2844 |  |  |
|  |  |  |  | Input 2 → AV-2843 |  |  |
|  |  |  |  | Input 3 → AV-2842 |  |  |
|  |  |  |  | Input 4 → AV-2841 |  |  |
|  |  |  |  | Input 5 → AV-2840 |  |  |
|  |  |  |  | Output → AV-2850 |  |  |
| averages | 700 | Division | DSPavg average | Input → AV-2850 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2851 |  |  |
| averages | 710 | DOM | ccet sampling pulse | Delay (sec) → AV-2784 |  |  |
|  |  |  |  | Input → BV-2562 | ✓ |  |
|  |  |  |  | Output → BV-2562 |  |  |
| averages | 720 | Switch | CCETavg shift 5 | Control → BV-2562 |  |  |
|  |  |  |  | ON → AV-2853 |  |  |
|  |  |  |  | OFF → AV-2852 |  |  |
|  |  |  |  | Output → AV-2857 |  |  |
| averages | 730 | Switch | CCETavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2788 |  |  |
|  |  |  |  | OFF → AV-2857 |  |  |
|  |  |  |  | Output → AV-2852 |  |  |
| averages | 740 | Switch | CCETavg shift 4 | Control → BV-2562 |  |  |
|  |  |  |  | ON → AV-2854 |  |  |
|  |  |  |  | OFF → AV-2853 |  |  |
|  |  |  |  | Output → AV-2858 |  |  |
| averages | 750 | Switch | CCETavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2788 |  |  |
|  |  |  |  | OFF → AV-2858 |  |  |
|  |  |  |  | Output → AV-2853 |  |  |
| averages | 760 | Switch | CCETavg shift 3 | Control → BV-2562 |  |  |
|  |  |  |  | ON → AV-2855 |  |  |
|  |  |  |  | OFF → AV-2854 |  |  |
|  |  |  |  | Output → AV-2859 |  |  |
| averages | 770 | Switch | CCETavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2788 |  |  |
|  |  |  |  | OFF → AV-2859 |  |  |
|  |  |  |  | Output → AV-2854 |  |  |
| averages | 780 | Switch | CCETavg shift 2 | Control → BV-2562 |  |  |
|  |  |  |  | ON → AV-2856 |  |  |
|  |  |  |  | OFF → AV-2855 |  |  |
|  |  |  |  | Output → AV-2860 |  |  |
| averages | 790 | Switch | CCETavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2788 |  |  |
|  |  |  |  | OFF → AV-2860 |  |  |
|  |  |  |  | Output → AV-2855 |  |  |
| averages | 800 | Switch | CCETavg shift 1 | Control → BV-2562 |  |  |
|  |  |  |  | ON → AV-2788 |  |  |
|  |  |  |  | OFF → AV-2856 |  |  |
|  |  |  |  | Output → AV-2861 |  |  |
| averages | 810 | Switch | CCETavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2788 |  |  |
|  |  |  |  | OFF → AV-2861 |  |  |
|  |  |  |  | Output → AV-2856 |  |  |
| averages | 820 | Addition | CCETavg sum | Input 1 → AV-2856 |  |  |
|  |  |  |  | Input 2 → AV-2855 |  |  |
|  |  |  |  | Input 3 → AV-2854 |  |  |
|  |  |  |  | Input 4 → AV-2853 |  |  |
|  |  |  |  | Input 5 → AV-2852 |  |  |
|  |  |  |  | Output → AV-2862 |  |  |
| averages | 830 | Division | CCETavg average | Input → AV-2862 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2863 |  |  |
| averages | 840 | DOM | cclt sampling pulse | Delay (sec) → AV-2785 |  |  |
|  |  |  |  | Input → BV-2563 | ✓ |  |
|  |  |  |  | Output → BV-2563 |  |  |
| averages | 850 | Switch | CCLTavg shift 5 | Control → BV-2563 |  |  |
|  |  |  |  | ON → AV-2865 |  |  |
|  |  |  |  | OFF → AV-2864 |  |  |
|  |  |  |  | Output → AV-2869 |  |  |
| averages | 860 | Switch | CCLTavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2789 |  |  |
|  |  |  |  | OFF → AV-2869 |  |  |
|  |  |  |  | Output → AV-2864 |  |  |
| averages | 870 | Switch | CCLTavg shift 4 | Control → BV-2563 |  |  |
|  |  |  |  | ON → AV-2866 |  |  |
|  |  |  |  | OFF → AV-2865 |  |  |
|  |  |  |  | Output → AV-2870 |  |  |
| averages | 880 | Switch | CCLTavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2789 |  |  |
|  |  |  |  | OFF → AV-2870 |  |  |
|  |  |  |  | Output → AV-2865 |  |  |
| averages | 890 | Switch | CCLTavg shift 3 | Control → BV-2563 |  |  |
|  |  |  |  | ON → AV-2867 |  |  |
|  |  |  |  | OFF → AV-2866 |  |  |
|  |  |  |  | Output → AV-2871 |  |  |
| averages | 900 | Switch | CCLTavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2789 |  |  |
|  |  |  |  | OFF → AV-2871 |  |  |
|  |  |  |  | Output → AV-2866 |  |  |
| averages | 910 | Switch | CCLTavg shift 2 | Control → BV-2563 |  |  |
|  |  |  |  | ON → AV-2868 |  |  |
|  |  |  |  | OFF → AV-2867 |  |  |
|  |  |  |  | Output → AV-2872 |  |  |
| averages | 920 | Switch | CCLTavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2789 |  |  |
|  |  |  |  | OFF → AV-2872 |  |  |
|  |  |  |  | Output → AV-2867 |  |  |
| averages | 930 | Switch | CCLTavg shift 1 | Control → BV-2563 |  |  |
|  |  |  |  | ON → AV-2789 |  |  |
|  |  |  |  | OFF → AV-2868 |  |  |
|  |  |  |  | Output → AV-2873 |  |  |
| averages | 940 | Switch | CCLTavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2789 |  |  |
|  |  |  |  | OFF → AV-2873 |  |  |
|  |  |  |  | Output → AV-2868 |  |  |
| averages | 950 | Addition | CCLTavg sum | Input 1 → AV-2868 |  |  |
|  |  |  |  | Input 2 → AV-2867 |  |  |
|  |  |  |  | Input 3 → AV-2866 |  |  |
|  |  |  |  | Input 4 → AV-2865 |  |  |
|  |  |  |  | Input 5 → AV-2864 |  |  |
|  |  |  |  | Output → AV-2874 |  |  |
| averages | 960 | Division | CCLTavg average | Input → AV-2874 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2875 |  |  |
| averages | 970 | DOM | hcet sampling pulse | Delay (sec) → AV-2786 |  |  |
|  |  |  |  | Input → BV-2564 | ✓ |  |
|  |  |  |  | Output → BV-2564 |  |  |
| averages | 980 | Switch | HCETavg shift 5 | Control → BV-2564 |  |  |
|  |  |  |  | ON → AV-2877 |  |  |
|  |  |  |  | OFF → AV-2876 |  |  |
|  |  |  |  | Output → AV-2881 |  |  |
| averages | 990 | Switch | HCETavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2790 |  |  |
|  |  |  |  | OFF → AV-2881 |  |  |
|  |  |  |  | Output → AV-2876 |  |  |
| averages | 1000 | Switch | HCETavg shift 4 | Control → BV-2564 |  |  |
|  |  |  |  | ON → AV-2878 |  |  |
|  |  |  |  | OFF → AV-2877 |  |  |
|  |  |  |  | Output → AV-2882 |  |  |
| averages | 1010 | Switch | HCETavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2790 |  |  |
|  |  |  |  | OFF → AV-2882 |  |  |
|  |  |  |  | Output → AV-2877 |  |  |
| averages | 1020 | Switch | HCETavg shift 3 | Control → BV-2564 |  |  |
|  |  |  |  | ON → AV-2879 |  |  |
|  |  |  |  | OFF → AV-2878 |  |  |
|  |  |  |  | Output → AV-2883 |  |  |
| averages | 1030 | Switch | HCETavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2790 |  |  |
|  |  |  |  | OFF → AV-2883 |  |  |
|  |  |  |  | Output → AV-2878 |  |  |
| averages | 1040 | Switch | HCETavg shift 2 | Control → BV-2564 |  |  |
|  |  |  |  | ON → AV-2880 |  |  |
|  |  |  |  | OFF → AV-2879 |  |  |
|  |  |  |  | Output → AV-2884 |  |  |
| averages | 1050 | Switch | HCETavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2790 |  |  |
|  |  |  |  | OFF → AV-2884 |  |  |
|  |  |  |  | Output → AV-2879 |  |  |
| averages | 1060 | Switch | HCETavg shift 1 | Control → BV-2564 |  |  |
|  |  |  |  | ON → AV-2790 |  |  |
|  |  |  |  | OFF → AV-2880 |  |  |
|  |  |  |  | Output → AV-2885 |  |  |
| averages | 1070 | Switch | HCETavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2790 |  |  |
|  |  |  |  | OFF → AV-2885 |  |  |
|  |  |  |  | Output → AV-2880 |  |  |
| averages | 1080 | Addition | HCETavg sum | Input 1 → AV-2880 |  |  |
|  |  |  |  | Input 2 → AV-2879 |  |  |
|  |  |  |  | Input 3 → AV-2878 |  |  |
|  |  |  |  | Input 4 → AV-2877 |  |  |
|  |  |  |  | Input 5 → AV-2876 |  |  |
|  |  |  |  | Output → AV-2886 |  |  |
| averages | 1090 | Division | HCETavg average | Input → AV-2886 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2887 |  |  |
| averages | 1100 | DOM | hclt sampling pulse | Delay (sec) → AV-2787 |  |  |
|  |  |  |  | Input → BV-2565 | ✓ |  |
|  |  |  |  | Output → BV-2565 |  |  |
| averages | 1110 | Switch | HCLTavg shift 5 | Control → BV-2565 |  |  |
|  |  |  |  | ON → AV-2889 |  |  |
|  |  |  |  | OFF → AV-2888 |  |  |
|  |  |  |  | Output → AV-2893 |  |  |
| averages | 1120 | Switch | HCLTavg preload 5 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2791 |  |  |
|  |  |  |  | OFF → AV-2893 |  |  |
|  |  |  |  | Output → AV-2888 |  |  |
| averages | 1130 | Switch | HCLTavg shift 4 | Control → BV-2565 |  |  |
|  |  |  |  | ON → AV-2890 |  |  |
|  |  |  |  | OFF → AV-2889 |  |  |
|  |  |  |  | Output → AV-2894 |  |  |
| averages | 1140 | Switch | HCLTavg preload 4 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2791 |  |  |
|  |  |  |  | OFF → AV-2894 |  |  |
|  |  |  |  | Output → AV-2889 |  |  |
| averages | 1150 | Switch | HCLTavg shift 3 | Control → BV-2565 |  |  |
|  |  |  |  | ON → AV-2891 |  |  |
|  |  |  |  | OFF → AV-2890 |  |  |
|  |  |  |  | Output → AV-2895 |  |  |
| averages | 1160 | Switch | HCLTavg preload 3 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2791 |  |  |
|  |  |  |  | OFF → AV-2895 |  |  |
|  |  |  |  | Output → AV-2890 |  |  |
| averages | 1170 | Switch | HCLTavg shift 2 | Control → BV-2565 |  |  |
|  |  |  |  | ON → AV-2892 |  |  |
|  |  |  |  | OFF → AV-2891 |  |  |
|  |  |  |  | Output → AV-2896 |  |  |
| averages | 1180 | Switch | HCLTavg preload 2 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2791 |  |  |
|  |  |  |  | OFF → AV-2896 |  |  |
|  |  |  |  | Output → AV-2891 |  |  |
| averages | 1190 | Switch | HCLTavg shift 1 | Control → BV-2565 |  |  |
|  |  |  |  | ON → AV-2791 |  |  |
|  |  |  |  | OFF → AV-2892 |  |  |
|  |  |  |  | Output → AV-2897 |  |  |
| averages | 1200 | Switch | HCLTavg preload 1 | Control → BV-2556 |  |  |
|  |  |  |  | ON → AV-2791 |  |  |
|  |  |  |  | OFF → AV-2897 |  |  |
|  |  |  |  | Output → AV-2892 |  |  |
| averages | 1210 | Addition | HCLTavg sum | Input 1 → AV-2892 |  |  |
|  |  |  |  | Input 2 → AV-2891 |  |  |
|  |  |  |  | Input 3 → AV-2890 |  |  |
|  |  |  |  | Input 4 → AV-2889 |  |  |
|  |  |  |  | Input 5 → AV-2888 |  |  |
|  |  |  |  | Output → AV-2898 |  |  |
| averages | 1220 | Division | HCLTavg average | Input → AV-2898 |  |  |
|  |  |  |  | Divisor → 5 |  |  |
|  |  |  |  | Output → AV-2899 |  |  |
| oa_fraction | 1230 | Subtraction | OATavg - RATavg | Input 1 → AV-2839 |  |  |
|  |  |  |  | Input 2 → AV-2827 |  |  |
|  |  |  |  | Output → AV-2900 |  |  |
| oa_fraction | 1240 | Multiplication | -x | Input → AV-2900 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-2901 |  |  |
| oa_fraction | 1250 | HLL | |x| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-2900 |  |  |
|  |  |  |  | Low Limit → AV-2901 |  |  |
|  |  |  |  | Output → AV-2902 |  |  |
| oa_fraction | 1260 | Within | |den| > 0.01 (<=) | High Limit → 0.01 |  |  |
|  |  |  |  | Input → AV-2902 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2566 |  |  |
| oa_fraction | 1270 | Transfer | |den| > 0.01 | Input → BV-2566 | ✓ |  |
|  |  |  |  | Output → BV-2567 |  |  |
| oa_fraction | 1280 | Switch | denominator guard | Control → BV-2567 |  |  |
|  |  |  |  | ON → AV-2900 |  |  |
|  |  |  |  | OFF → 0.01 |  |  |
|  |  |  |  | Output → AV-2903 |  |  |
| oa_fraction | 1290 | Subtraction | MATavg - RATavg | Input 1 → AV-2815 |  |  |
|  |  |  |  | Input 2 → AV-2827 |  |  |
|  |  |  |  | Output → AV-2904 |  |  |
| oa_fraction | 1300 | Division | (MAT-RAT)/(OAT-RAT) | Input → AV-2904 |  |  |
|  |  |  |  | Divisor → AV-2903 |  |  |
|  |  |  |  | Output → AV-2905 |  |  |
| oa_fraction | 1310 | Multiplication | %OA from temperatures | Input → AV-2905 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-2906 |  |  |
| oa_fraction | 1320 | HLL | airflow guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-401 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-2907 |  |  |
| oa_fraction | 1330 | Division | OA flow / total | Input → AV-2301 |  |  |
|  |  |  |  | Divisor → AV-2907 |  |  |
|  |  |  |  | Output → AV-2908 |  |  |
| oa_fraction | 1340 | Multiplication | %OA from AFMS | Input → AV-2908 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-2909 |  |  |
| oa_fraction | 1350 | Switch | 5.16.14.6.b %OA | Control → BV-2552 |  |  |
|  |  |  |  | ON → AV-2909 |  |  |
|  |  |  |  | OFF → AV-2906 |  |  |
|  |  |  |  | Output → AV-2910 |  |  |
| oa_fraction | 1360 | HLL | airflow guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-401 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-2911 |  |  |
| oa_fraction | 1370 | Division | MinOAsp / total airflow | Input → AV-2186 |  |  |
|  |  |  |  | Divisor → AV-2911 |  |  |
|  |  |  |  | Output → AV-2912 |  |  |
| oa_fraction | 1380 | Multiplication | 5.16.14.6.c %OAmin | Input → AV-2912 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-2913 |  |  |
| oa_fraction | — | Output | Actual outdoor air fraction %OA | In → AV-2914 | | |
| oa_fraction | 1390 | Transfer | export %OA | Input → AV-2910 |  |  |
|  |  |  |  | Output → AV-2914 |  |  |
| oa_fraction | — | Output | Active minimum outdoor air fraction %OAmin | In → AV-2915 | | |
| oa_fraction | 1400 | Transfer | export %OAmin | Input → AV-2913 |  |  |
|  |  |  |  | Output → AV-2915 |  |  |
| operating_state | 1410 | Within | return-fan unit (5.16.14.2) == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2568 |  |  |
| operating_state | 1420 | Within | return-fan unit (5.16.14.2) == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2300 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2569 |  |  |
| operating_state | 1430 | Or | return-fan unit (5.16.14.2) | Input 1 → BV-2568 |  |  |
|  |  |  |  | Input 2 → BV-2569 |  |  |
|  |  |  |  | Output → BV-2570 |  |  |
| operating_state | 1440 | Within | common damper (5.16.14.4) | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2000 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2571 |  |  |
| operating_state | 1450 | Switch | position used for the operating state | Control → BV-2570 |  |  |
|  |  |  |  | ON → AV-2303 |  |  |
|  |  |  |  | OFF → AV-2304 |  |  |
|  |  |  |  | Output → AV-2916 |  |  |
| operating_state | 1460 | Switch | upper bound: MaxRA-P (return fan) or 100 % | Control → BV-2570 |  |  |
|  |  |  |  | ON → AV-2341 |  |  |
|  |  |  |  | OFF → 100 |  |  |
|  |  |  |  | Output → AV-2917 |  |  |
| operating_state | 1470 | And | relief, common damper | Input 1 → BV-2570 | ✓ |  |
|  |  |  |  | Input 2 → BV-2571 |  |  |
|  |  |  |  | Output → BV-2572 |  |  |
| operating_state | 1480 | Switch | lower bound: MinOA-P (common) or 0 % | Control → BV-2572 |  |  |
|  |  |  |  | ON → AV-2345 |  |  |
|  |  |  |  | OFF → 0 |  |  |
|  |  |  |  | Output → AV-2918 |  |  |
| operating_state | 1490 | Addition | b + tol | Input 1 → AV-2918 |  |  |
|  |  |  |  | Input 2 → AV-2778 |  |  |
|  |  |  |  | Output → AV-2919 |  |  |
| operating_state | 1500 | Subtraction | b - tol | Input 1 → AV-2918 |  |  |
|  |  |  |  | Input 2 → AV-2778 |  |  |
|  |  |  |  | Output → AV-2920 |  |  |
| operating_state | 1510 | Within | position at lower bound | High Limit → AV-2919 |  |  |
|  |  |  |  | Input → AV-2916 |  |  |
|  |  |  |  | Low Limit → AV-2920 |  |  |
|  |  |  |  | Output → BV-2573 |  |  |
| operating_state | 1520 | Addition | b + tol | Input 1 → AV-2917 |  |  |
|  |  |  |  | Input 2 → AV-2778 |  |  |
|  |  |  |  | Output → AV-2921 |  |  |
| operating_state | 1530 | Subtraction | b - tol | Input 1 → AV-2917 |  |  |
|  |  |  |  | Input 2 → AV-2778 |  |  |
|  |  |  |  | Output → AV-2922 |  |  |
| operating_state | 1540 | Within | position at upper bound | High Limit → AV-2921 |  |  |
|  |  |  |  | Input → AV-2916 |  |  |
|  |  |  |  | Low Limit → AV-2922 |  |  |
|  |  |  |  | Output → BV-2574 |  |  |
| operating_state | 1550 | Switch | minimum-OA end (return damper at MaxRA-P / economizer at minimum) | Control → BV-2570 |  |  |
|  |  |  |  | ON → BV-2574 |  |  |
|  |  |  |  | OFF → BV-2573 |  |  |
|  |  |  |  | Output → BV-2575 |  |  |
| operating_state | 1560 | Switch | full-economizer end (return damper at 0 / economizer at 100 %) | Control → BV-2570 |  |  |
|  |  |  |  | ON → BV-2573 |  |  |
|  |  |  |  | OFF → BV-2574 |  |  |
|  |  |  |  | Output → BV-2576 |  |  |
| operating_state | 1570 | Addition | lower + tol | Input 1 → AV-2918 |  |  |
|  |  |  |  | Input 2 → AV-2778 |  |  |
|  |  |  |  | Output → AV-2923 |  |  |
| operating_state | 1580 | Within | position above the lower bound (<=) | High Limit → AV-2923 |  |  |
|  |  |  |  | Input → AV-2916 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2577 |  |  |
| operating_state | 1590 | Transfer | position above the lower bound | Input → BV-2577 | ✓ |  |
|  |  |  |  | Output → BV-2578 |  |  |
| operating_state | 1600 | Subtraction | upper - tol | Input 1 → AV-2917 |  |  |
|  |  |  |  | Input 2 → AV-2778 |  |  |
|  |  |  |  | Output → AV-2924 |  |  |
| operating_state | 1610 | Within | position below the upper bound (<=) | High Limit → AV-2916 |  |  |
|  |  |  |  | Input → AV-2924 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2579 |  |  |
| operating_state | 1620 | Transfer | position below the upper bound | Input → BV-2579 | ✓ |  |
|  |  |  |  | Output → BV-2580 |  |  |
| operating_state | 1630 | And | strictly between the bounds | Input 1 → BV-2578 |  |  |
|  |  |  |  | Input 2 → BV-2580 |  |  |
|  |  |  |  | Output → BV-2581 |  |  |
| operating_state | 1640 | Within | HC > 0 (<=) | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-2382 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2582 |  |  |
| operating_state | 1650 | Transfer | HC > 0 | Input → BV-2582 | ✓ |  |
|  |  |  |  | Output → BV-2583 |  |  |
| operating_state | 1660 | Within | CC > 0 (<=) | High Limit → 0 |  |  |
|  |  |  |  | Input → AV-2385 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2584 |  |  |
| operating_state | 1670 | Transfer | CC > 0 | Input → BV-2584 | ✓ |  |
|  |  |  |  | Output → BV-2585 |  |  |
| operating_state | 1680 | And | OS#1 heating | Input 1 → BV-2583 |  |  |
|  |  |  |  | Input 2 → BV-2585 | ✓ |  |
|  |  |  |  | Input 3 → BV-2575 |  |  |
|  |  |  |  | Output → BV-2586 |  |  |
| operating_state | 1690 | And | OS#2 free cooling, modulating OA | Input 1 → BV-2583 | ✓ |  |
|  |  |  |  | Input 2 → BV-2585 | ✓ |  |
|  |  |  |  | Input 3 → BV-2581 |  |  |
|  |  |  |  | Output → BV-2587 |  |  |
| operating_state | 1700 | And | OS#3 mechanical + economizer cooling | Input 1 → BV-2583 | ✓ |  |
|  |  |  |  | Input 2 → BV-2585 |  |  |
|  |  |  |  | Input 3 → BV-2576 |  |  |
|  |  |  |  | Output → BV-2588 |  |  |
| operating_state | 1710 | And | OS#4 mechanical cooling, minimum OA | Input 1 → BV-2583 | ✓ |  |
|  |  |  |  | Input 2 → BV-2585 |  |  |
|  |  |  |  | Input 3 → BV-2575 |  |  |
|  |  |  |  | Output → BV-2589 |  |  |
| operating_state | 1720 | Switch | OS#5 | Control → BV-2589 |  |  |
|  |  |  |  | ON → 4 |  |  |
|  |  |  |  | OFF → 5 |  |  |
|  |  |  |  | Output → AV-2925 |  |  |
| operating_state | 1730 | Switch | OS#3? | Control → BV-2588 |  |  |
|  |  |  |  | ON → 3 |  |  |
|  |  |  |  | OFF → AV-2925 |  |  |
|  |  |  |  | Output → AV-2926 |  |  |
| operating_state | 1740 | Switch | OS#2? | Control → BV-2587 |  |  |
|  |  |  |  | ON → 2 |  |  |
|  |  |  |  | OFF → AV-2926 |  |  |
|  |  |  |  | Output → AV-2927 |  |  |
| operating_state | 1750 | Switch | operating state number | Control → BV-2586 |  |  |
|  |  |  |  | ON → 1 |  |  |
|  |  |  |  | OFF → AV-2927 |  |  |
|  |  |  |  | Output → AV-2928 |  |  |
| operating_state | — | Output | AHU operating state (1-5) | In → AV-2929 | | |
| operating_state | 1760 | Transfer | export operating state | Input → AV-2928 |  |  |
|  |  |  |  | Output → AV-2929 |  |  |
| os_changes | 1770 | Within | OS unchanged | High Limit → AV-2930 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → AV-2930 |  |  |
|  |  |  |  | Output → BV-2590 |  |  |
| os_changes | 1780 | Transfer | operating state changed this scan | Input → BV-2590 | ✓ |  |
|  |  |  |  | Output → BV-2591 |  |  |
| os_changes | 1790 | DOM | 1-minute pulse | Delay (sec) → 60 |  |  |
|  |  |  |  | Input → BV-2592 | ✓ |  |
|  |  |  |  | Output → BV-2592 |  |  |
| os_changes | 1800 | Switch | OS change history minute -59 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2932 |  |  |
|  |  |  |  | OFF → AV-2931 |  |  |
|  |  |  |  | Output → AV-2931 |  |  |
| os_changes | 1810 | Switch | OS change history minute -58 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2933 |  |  |
|  |  |  |  | OFF → AV-2932 |  |  |
|  |  |  |  | Output → AV-2932 |  |  |
| os_changes | 1820 | Switch | OS change history minute -57 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2934 |  |  |
|  |  |  |  | OFF → AV-2933 |  |  |
|  |  |  |  | Output → AV-2933 |  |  |
| os_changes | 1830 | Switch | OS change history minute -56 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2935 |  |  |
|  |  |  |  | OFF → AV-2934 |  |  |
|  |  |  |  | Output → AV-2934 |  |  |
| os_changes | 1840 | Switch | OS change history minute -55 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2936 |  |  |
|  |  |  |  | OFF → AV-2935 |  |  |
|  |  |  |  | Output → AV-2935 |  |  |
| os_changes | 1850 | Switch | OS change history minute -54 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2937 |  |  |
|  |  |  |  | OFF → AV-2936 |  |  |
|  |  |  |  | Output → AV-2936 |  |  |
| os_changes | 1860 | Switch | OS change history minute -53 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2938 |  |  |
|  |  |  |  | OFF → AV-2937 |  |  |
|  |  |  |  | Output → AV-2937 |  |  |
| os_changes | 1870 | Switch | OS change history minute -52 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2939 |  |  |
|  |  |  |  | OFF → AV-2938 |  |  |
|  |  |  |  | Output → AV-2938 |  |  |
| os_changes | 1880 | Switch | OS change history minute -51 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2940 |  |  |
|  |  |  |  | OFF → AV-2939 |  |  |
|  |  |  |  | Output → AV-2939 |  |  |
| os_changes | 1890 | Switch | OS change history minute -50 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2941 |  |  |
|  |  |  |  | OFF → AV-2940 |  |  |
|  |  |  |  | Output → AV-2940 |  |  |
| os_changes | 1900 | Switch | OS change history minute -49 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2942 |  |  |
|  |  |  |  | OFF → AV-2941 |  |  |
|  |  |  |  | Output → AV-2941 |  |  |
| os_changes | 1910 | Switch | OS change history minute -48 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2943 |  |  |
|  |  |  |  | OFF → AV-2942 |  |  |
|  |  |  |  | Output → AV-2942 |  |  |
| os_changes | 1920 | Switch | OS change history minute -47 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2944 |  |  |
|  |  |  |  | OFF → AV-2943 |  |  |
|  |  |  |  | Output → AV-2943 |  |  |
| os_changes | 1930 | Switch | OS change history minute -46 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2945 |  |  |
|  |  |  |  | OFF → AV-2944 |  |  |
|  |  |  |  | Output → AV-2944 |  |  |
| os_changes | 1940 | Switch | OS change history minute -45 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2946 |  |  |
|  |  |  |  | OFF → AV-2945 |  |  |
|  |  |  |  | Output → AV-2945 |  |  |
| os_changes | 1950 | Switch | OS change history minute -44 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2947 |  |  |
|  |  |  |  | OFF → AV-2946 |  |  |
|  |  |  |  | Output → AV-2946 |  |  |
| os_changes | 1960 | Switch | OS change history minute -43 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2948 |  |  |
|  |  |  |  | OFF → AV-2947 |  |  |
|  |  |  |  | Output → AV-2947 |  |  |
| os_changes | 1970 | Switch | OS change history minute -42 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2949 |  |  |
|  |  |  |  | OFF → AV-2948 |  |  |
|  |  |  |  | Output → AV-2948 |  |  |
| os_changes | 1980 | Switch | OS change history minute -41 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2950 |  |  |
|  |  |  |  | OFF → AV-2949 |  |  |
|  |  |  |  | Output → AV-2949 |  |  |
| os_changes | 1990 | Switch | OS change history minute -40 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2951 |  |  |
|  |  |  |  | OFF → AV-2950 |  |  |
|  |  |  |  | Output → AV-2950 |  |  |
| os_changes | 2000 | Switch | OS change history minute -39 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2952 |  |  |
|  |  |  |  | OFF → AV-2951 |  |  |
|  |  |  |  | Output → AV-2951 |  |  |
| os_changes | 2010 | Switch | OS change history minute -38 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2953 |  |  |
|  |  |  |  | OFF → AV-2952 |  |  |
|  |  |  |  | Output → AV-2952 |  |  |
| os_changes | 2020 | Switch | OS change history minute -37 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2954 |  |  |
|  |  |  |  | OFF → AV-2953 |  |  |
|  |  |  |  | Output → AV-2953 |  |  |
| os_changes | 2030 | Switch | OS change history minute -36 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2955 |  |  |
|  |  |  |  | OFF → AV-2954 |  |  |
|  |  |  |  | Output → AV-2954 |  |  |
| os_changes | 2040 | Switch | OS change history minute -35 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2956 |  |  |
|  |  |  |  | OFF → AV-2955 |  |  |
|  |  |  |  | Output → AV-2955 |  |  |
| os_changes | 2050 | Switch | OS change history minute -34 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2957 |  |  |
|  |  |  |  | OFF → AV-2956 |  |  |
|  |  |  |  | Output → AV-2956 |  |  |
| os_changes | 2060 | Switch | OS change history minute -33 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2958 |  |  |
|  |  |  |  | OFF → AV-2957 |  |  |
|  |  |  |  | Output → AV-2957 |  |  |
| os_changes | 2070 | Switch | OS change history minute -32 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2959 |  |  |
|  |  |  |  | OFF → AV-2958 |  |  |
|  |  |  |  | Output → AV-2958 |  |  |
| os_changes | 2080 | Switch | OS change history minute -31 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2960 |  |  |
|  |  |  |  | OFF → AV-2959 |  |  |
|  |  |  |  | Output → AV-2959 |  |  |
| os_changes | 2090 | Switch | OS change history minute -30 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2961 |  |  |
|  |  |  |  | OFF → AV-2960 |  |  |
|  |  |  |  | Output → AV-2960 |  |  |
| os_changes | 2100 | Switch | OS change history minute -29 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2962 |  |  |
|  |  |  |  | OFF → AV-2961 |  |  |
|  |  |  |  | Output → AV-2961 |  |  |
| os_changes | 2110 | Switch | OS change history minute -28 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2963 |  |  |
|  |  |  |  | OFF → AV-2962 |  |  |
|  |  |  |  | Output → AV-2962 |  |  |
| os_changes | 2120 | Switch | OS change history minute -27 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2964 |  |  |
|  |  |  |  | OFF → AV-2963 |  |  |
|  |  |  |  | Output → AV-2963 |  |  |
| os_changes | 2130 | Switch | OS change history minute -26 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2965 |  |  |
|  |  |  |  | OFF → AV-2964 |  |  |
|  |  |  |  | Output → AV-2964 |  |  |
| os_changes | 2140 | Switch | OS change history minute -25 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2966 |  |  |
|  |  |  |  | OFF → AV-2965 |  |  |
|  |  |  |  | Output → AV-2965 |  |  |
| os_changes | 2150 | Switch | OS change history minute -24 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2967 |  |  |
|  |  |  |  | OFF → AV-2966 |  |  |
|  |  |  |  | Output → AV-2966 |  |  |
| os_changes | 2160 | Switch | OS change history minute -23 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2968 |  |  |
|  |  |  |  | OFF → AV-2967 |  |  |
|  |  |  |  | Output → AV-2967 |  |  |
| os_changes | 2170 | Switch | OS change history minute -22 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2969 |  |  |
|  |  |  |  | OFF → AV-2968 |  |  |
|  |  |  |  | Output → AV-2968 |  |  |
| os_changes | 2180 | Switch | OS change history minute -21 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2970 |  |  |
|  |  |  |  | OFF → AV-2969 |  |  |
|  |  |  |  | Output → AV-2969 |  |  |
| os_changes | 2190 | Switch | OS change history minute -20 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2971 |  |  |
|  |  |  |  | OFF → AV-2970 |  |  |
|  |  |  |  | Output → AV-2970 |  |  |
| os_changes | 2200 | Switch | OS change history minute -19 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2972 |  |  |
|  |  |  |  | OFF → AV-2971 |  |  |
|  |  |  |  | Output → AV-2971 |  |  |
| os_changes | 2210 | Switch | OS change history minute -18 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2973 |  |  |
|  |  |  |  | OFF → AV-2972 |  |  |
|  |  |  |  | Output → AV-2972 |  |  |
| os_changes | 2220 | Switch | OS change history minute -17 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2974 |  |  |
|  |  |  |  | OFF → AV-2973 |  |  |
|  |  |  |  | Output → AV-2973 |  |  |
| os_changes | 2230 | Switch | OS change history minute -16 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2975 |  |  |
|  |  |  |  | OFF → AV-2974 |  |  |
|  |  |  |  | Output → AV-2974 |  |  |
| os_changes | 2240 | Switch | OS change history minute -15 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2976 |  |  |
|  |  |  |  | OFF → AV-2975 |  |  |
|  |  |  |  | Output → AV-2975 |  |  |
| os_changes | 2250 | Switch | OS change history minute -14 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2977 |  |  |
|  |  |  |  | OFF → AV-2976 |  |  |
|  |  |  |  | Output → AV-2976 |  |  |
| os_changes | 2260 | Switch | OS change history minute -13 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2978 |  |  |
|  |  |  |  | OFF → AV-2977 |  |  |
|  |  |  |  | Output → AV-2977 |  |  |
| os_changes | 2270 | Switch | OS change history minute -12 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2979 |  |  |
|  |  |  |  | OFF → AV-2978 |  |  |
|  |  |  |  | Output → AV-2978 |  |  |
| os_changes | 2280 | Switch | OS change history minute -11 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2980 |  |  |
|  |  |  |  | OFF → AV-2979 |  |  |
|  |  |  |  | Output → AV-2979 |  |  |
| os_changes | 2290 | Switch | OS change history minute -10 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2981 |  |  |
|  |  |  |  | OFF → AV-2980 |  |  |
|  |  |  |  | Output → AV-2980 |  |  |
| os_changes | 2300 | Switch | OS change history minute -9 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2982 |  |  |
|  |  |  |  | OFF → AV-2981 |  |  |
|  |  |  |  | Output → AV-2981 |  |  |
| os_changes | 2310 | Switch | OS change history minute -8 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2983 |  |  |
|  |  |  |  | OFF → AV-2982 |  |  |
|  |  |  |  | Output → AV-2982 |  |  |
| os_changes | 2320 | Switch | OS change history minute -7 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2984 |  |  |
|  |  |  |  | OFF → AV-2983 |  |  |
|  |  |  |  | Output → AV-2983 |  |  |
| os_changes | 2330 | Switch | OS change history minute -6 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2985 |  |  |
|  |  |  |  | OFF → AV-2984 |  |  |
|  |  |  |  | Output → AV-2984 |  |  |
| os_changes | 2340 | Switch | OS change history minute -5 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2986 |  |  |
|  |  |  |  | OFF → AV-2985 |  |  |
|  |  |  |  | Output → AV-2985 |  |  |
| os_changes | 2350 | Switch | OS change history minute -4 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2987 |  |  |
|  |  |  |  | OFF → AV-2986 |  |  |
|  |  |  |  | Output → AV-2986 |  |  |
| os_changes | 2360 | Switch | OS change history minute -3 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2988 |  |  |
|  |  |  |  | OFF → AV-2987 |  |  |
|  |  |  |  | Output → AV-2987 |  |  |
| os_changes | 2370 | Switch | OS change history minute -2 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2989 |  |  |
|  |  |  |  | OFF → AV-2988 |  |  |
|  |  |  |  | Output → AV-2988 |  |  |
| os_changes | 2380 | Switch | OS change history minute -1 | Control → BV-2592 |  |  |
|  |  |  |  | ON → AV-2990 |  |  |
|  |  |  |  | OFF → AV-2989 |  |  |
|  |  |  |  | Output → AV-2989 |  |  |
| os_changes | 2390 | Addition | current + event | Input 1 → AV-2990 |  |  |
|  |  |  |  | Input 2 → BV-2591 |  |  |
|  |  |  |  | Output → AV-2991 |  |  |
| os_changes | 2400 | Switch | OS changes, current minute | Control → BV-2592 |  |  |
|  |  |  |  | ON → BV-2591 |  |  |
|  |  |  |  | OFF → AV-2991 |  |  |
|  |  |  |  | Output → AV-2990 |  |  |
| os_changes | — | Output | Number of operating-state changes in the previous 60 minutes | In → AV-2992 | | |
| os_changes | 2410 | Addition | 5.16.14.6.d sum over 60 minutes part | Input 1 → AV-2990 |  |  |
|  |  |  |  | Input 2 → AV-2989 |  |  |
|  |  |  |  | Input 3 → AV-2988 |  |  |
|  |  |  |  | Input 4 → AV-2987 |  |  |
|  |  |  |  | Input 5 → AV-2986 |  |  |
|  |  |  |  | Input 6 → AV-2985 |  |  |
|  |  |  |  | Input 7 → AV-2984 |  |  |
|  |  |  |  | Input 8 → AV-2983 |  |  |
|  |  |  |  | Input 9 → AV-2982 |  |  |
|  |  |  |  | Input 10 → AV-2981 |  |  |
|  |  |  |  | Input 11 → AV-2980 |  |  |
|  |  |  |  | Input 12 → AV-2979 |  |  |
|  |  |  |  | Input 13 → AV-2978 |  |  |
|  |  |  |  | Input 14 → AV-2977 |  |  |
|  |  |  |  | Input 15 → AV-2976 |  |  |
|  |  |  |  | Output → AV-2993 |  |  |
| os_changes | 2420 | Addition | 5.16.14.6.d sum over 60 minutes part | Input 1 → AV-2975 |  |  |
|  |  |  |  | Input 2 → AV-2974 |  |  |
|  |  |  |  | Input 3 → AV-2973 |  |  |
|  |  |  |  | Input 4 → AV-2972 |  |  |
|  |  |  |  | Input 5 → AV-2971 |  |  |
|  |  |  |  | Input 6 → AV-2970 |  |  |
|  |  |  |  | Input 7 → AV-2969 |  |  |
|  |  |  |  | Input 8 → AV-2968 |  |  |
|  |  |  |  | Input 9 → AV-2967 |  |  |
|  |  |  |  | Input 10 → AV-2966 |  |  |
|  |  |  |  | Input 11 → AV-2965 |  |  |
|  |  |  |  | Input 12 → AV-2964 |  |  |
|  |  |  |  | Input 13 → AV-2963 |  |  |
|  |  |  |  | Input 14 → AV-2962 |  |  |
|  |  |  |  | Input 15 → AV-2961 |  |  |
|  |  |  |  | Output → AV-2994 |  |  |
| os_changes | 2430 | Addition | 5.16.14.6.d sum over 60 minutes part | Input 1 → AV-2960 |  |  |
|  |  |  |  | Input 2 → AV-2959 |  |  |
|  |  |  |  | Input 3 → AV-2958 |  |  |
|  |  |  |  | Input 4 → AV-2957 |  |  |
|  |  |  |  | Input 5 → AV-2956 |  |  |
|  |  |  |  | Input 6 → AV-2955 |  |  |
|  |  |  |  | Input 7 → AV-2954 |  |  |
|  |  |  |  | Input 8 → AV-2953 |  |  |
|  |  |  |  | Input 9 → AV-2952 |  |  |
|  |  |  |  | Input 10 → AV-2951 |  |  |
|  |  |  |  | Input 11 → AV-2950 |  |  |
|  |  |  |  | Input 12 → AV-2949 |  |  |
|  |  |  |  | Input 13 → AV-2948 |  |  |
|  |  |  |  | Input 14 → AV-2947 |  |  |
|  |  |  |  | Input 15 → AV-2946 |  |  |
|  |  |  |  | Output → AV-2995 |  |  |
| os_changes | 2440 | Addition | 5.16.14.6.d sum over 60 minutes part | Input 1 → AV-2945 |  |  |
|  |  |  |  | Input 2 → AV-2944 |  |  |
|  |  |  |  | Input 3 → AV-2943 |  |  |
|  |  |  |  | Input 4 → AV-2942 |  |  |
|  |  |  |  | Input 5 → AV-2941 |  |  |
|  |  |  |  | Input 6 → AV-2940 |  |  |
|  |  |  |  | Input 7 → AV-2939 |  |  |
|  |  |  |  | Input 8 → AV-2938 |  |  |
|  |  |  |  | Input 9 → AV-2937 |  |  |
|  |  |  |  | Input 10 → AV-2936 |  |  |
|  |  |  |  | Input 11 → AV-2935 |  |  |
|  |  |  |  | Input 12 → AV-2934 |  |  |
|  |  |  |  | Input 13 → AV-2933 |  |  |
|  |  |  |  | Input 14 → AV-2932 |  |  |
|  |  |  |  | Input 15 → AV-2931 |  |  |
|  |  |  |  | Output → AV-2996 |  |  |
| os_changes | 2450 | Addition | 5.16.14.6.d sum over 60 minutes | Input 1 → AV-2993 |  |  |
|  |  |  |  | Input 2 → AV-2994 |  |  |
|  |  |  |  | Input 3 → AV-2995 |  |  |
|  |  |  |  | Input 4 → AV-2996 |  |  |
|  |  |  |  | Output → AV-2997 |  |  |
| os_changes | 2460 | Transfer | export OS changes | Input → AV-2997 |  |  |
|  |  |  |  | Output → AV-2992 |  |  |
| os_changes | 2470 | Transfer | store previous operating state (LAST) | Input → AV-2928 |  |  |
|  |  |  |  | Output → AV-2930 |  |  |
| suspend | 2480 | Within | zone group 1 mode unchanged | High Limit → AV-2998 |  |  |
|  |  |  |  | Input → AV-430 |  |  |
|  |  |  |  | Low Limit → AV-2998 |  |  |
|  |  |  |  | Output → BV-2593 |  |  |
| suspend | 2490 | Transfer | zone group 1 mode changed | Input → BV-2593 | ✓ |  |
|  |  |  |  | Output → BV-2594 |  |  |
| suspend | 2500 | Within | zone group 2 mode unchanged | High Limit → AV-2999 |  |  |
|  |  |  |  | Input → AV-431 |  |  |
|  |  |  |  | Low Limit → AV-2999 |  |  |
|  |  |  |  | Output → BV-2595 |  |  |
| suspend | 2510 | Transfer | zone group 2 mode changed | Input → BV-2595 | ✓ |  |
|  |  |  |  | Output → BV-2596 |  |  |
| suspend | 2520 | Within | zone group 3 mode unchanged | High Limit → AV-3000 |  |  |
|  |  |  |  | Input → AV-432 |  |  |
|  |  |  |  | Low Limit → AV-3000 |  |  |
|  |  |  |  | Output → BV-2597 |  |  |
| suspend | 2530 | Transfer | zone group 3 mode changed | Input → BV-2597 | ✓ |  |
|  |  |  |  | Output → BV-2598 |  |  |
| suspend | 2540 | Within | zone group 4 mode unchanged | High Limit → AV-3001 |  |  |
|  |  |  |  | Input → AV-433 |  |  |
|  |  |  |  | Low Limit → AV-3001 |  |  |
|  |  |  |  | Output → BV-2599 |  |  |
| suspend | 2550 | Transfer | zone group 4 mode changed | Input → BV-2599 | ✓ |  |
|  |  |  |  | Output → BV-2600 |  |  |
| suspend | 2560 | Or | mode of any Zone Group changed | Input 1 → BV-2594 |  |  |
|  |  |  |  | Input 2 → BV-2596 |  |  |
|  |  |  |  | Input 3 → BV-2598 |  |  |
|  |  |  |  | Input 4 → BV-2600 |  |  |
|  |  |  |  | Output → BV-2601 |  |  |
| suspend | 2570 | Multiplication | TestModeDelay s | Input → AV-2777 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-3002 |  |  |
| suspend | 2580 | SingleShot | test mode command edge | Input → BV-2553 |  |  |
|  |  |  |  | Output → BV-2602 |  |  |
| suspend | 2590 | DOB | 5.16.14.14 test mode active | Delay (sec) → AV-3002 |  |  |
|  |  |  |  | Input → BV-2602 |  |  |
|  |  |  |  | Output → BV-2603 |  |  |
| suspend | 2600 | Multiplication | ModeDelay s | Input → AV-2775 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-3003 |  |  |
| suspend | 2610 | Switch | ModeDelay (0 in test mode) | Control → BV-2603 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-3003 |  |  |
|  |  |  |  | Output → AV-3004 |  |  |
| suspend | 2620 | Multiplication | AlarmDelay s | Input → AV-2776 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-3005 |  |  |
| suspend | 2630 | Switch | AlarmDelay (0 in test mode) | Control → BV-2603 |  |  |
|  |  |  |  | ON → 0 |  |  |
|  |  |  |  | OFF → AV-3005 |  |  |
|  |  |  |  | Output → AV-3006 |  |  |
| suspend | 2640 | DOB | 5.16.14.11.b ModeDelay after a mode change | Delay (sec) → AV-3004 |  |  |
|  |  |  |  | Input → BV-2601 |  |  |
|  |  |  |  | Output → BV-2604 |  |  |
| suspend | 2650 | Or | 5.16.14.11 evaluation suspended: AHU not operating or ModeDelay | Input 1 → BV-407 | ✓ |  |
|  |  |  |  | Input 2 → BV-2604 |  |  |
|  |  |  |  | Output → BV-2605 |  |  |
| fault_conditions | 2660 | Multiplication | TSF* (cooling coil) | Input → AV-2761 |  |  |
|  |  |  |  | Multiplier → BV-2554 |  |  |
|  |  |  |  | Output → AV-3007 |  |  |
| fault_conditions | 2670 | Multiplication | TSF* (heating coil) | Input → AV-2761 |  |  |
|  |  |  |  | Multiplier → BV-2555 |  |  |
|  |  |  |  | Output → AV-3008 |  |  |
| fault_conditions | 2680 | Multiplication | eps_SAT^2 | Input → AV-2763 |  |  |
|  |  |  |  | Multiplier → AV-2763 |  |  |
|  |  |  |  | Output → AV-3009 |  |  |
| fault_conditions | 2690 | Multiplication | eps_MAT^2 | Input → AV-2765 |  |  |
|  |  |  |  | Multiplier → AV-2765 |  |  |
|  |  |  |  | Output → AV-3010 |  |  |
| fault_conditions | 2700 | Addition | eps_SAT^2+eps_MAT^2 | Input 1 → AV-3009 |  |  |
|  |  |  |  | Input 2 → AV-3010 |  |  |
|  |  |  |  | Output → AV-3011 |  |  |
| fault_conditions | 2710 | HLL | sqrt FC#8 arg guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3011 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3012 |  |  |
| fault_conditions | 2720 | Addition | sqrt FC#8 a+1 | Input 1 → AV-3012 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-3013 |  |  |
| fault_conditions | 2730 | Multiplication | sqrt FC#8 start | Input → AV-3013 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3014 |  |  |
| fault_conditions | 2740 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3014 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3015 |  |  |
| fault_conditions | 2750 | Division | sqrt FC#8 a/y | Input → AV-3012 |  |  |
|  |  |  |  | Divisor → AV-3015 |  |  |
|  |  |  |  | Output → AV-3016 |  |  |
| fault_conditions | 2760 | Addition | sqrt FC#8 y+a/y | Input 1 → AV-3014 |  |  |
|  |  |  |  | Input 2 → AV-3016 |  |  |
|  |  |  |  | Output → AV-3017 |  |  |
| fault_conditions | 2770 | Multiplication | sqrt FC#8 iteration 1 | Input → AV-3017 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3018 |  |  |
| fault_conditions | 2780 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3018 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3019 |  |  |
| fault_conditions | 2790 | Division | sqrt FC#8 a/y | Input → AV-3012 |  |  |
|  |  |  |  | Divisor → AV-3019 |  |  |
|  |  |  |  | Output → AV-3020 |  |  |
| fault_conditions | 2800 | Addition | sqrt FC#8 y+a/y | Input 1 → AV-3018 |  |  |
|  |  |  |  | Input 2 → AV-3020 |  |  |
|  |  |  |  | Output → AV-3021 |  |  |
| fault_conditions | 2810 | Multiplication | sqrt FC#8 iteration 2 | Input → AV-3021 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3022 |  |  |
| fault_conditions | 2820 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3022 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3023 |  |  |
| fault_conditions | 2830 | Division | sqrt FC#8 a/y | Input → AV-3012 |  |  |
|  |  |  |  | Divisor → AV-3023 |  |  |
|  |  |  |  | Output → AV-3024 |  |  |
| fault_conditions | 2840 | Addition | sqrt FC#8 y+a/y | Input 1 → AV-3022 |  |  |
|  |  |  |  | Input 2 → AV-3024 |  |  |
|  |  |  |  | Output → AV-3025 |  |  |
| fault_conditions | 2850 | Multiplication | sqrt FC#8 iteration 3 | Input → AV-3025 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3026 |  |  |
| fault_conditions | 2860 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3026 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3027 |  |  |
| fault_conditions | 2870 | Division | sqrt FC#8 a/y | Input → AV-3012 |  |  |
|  |  |  |  | Divisor → AV-3027 |  |  |
|  |  |  |  | Output → AV-3028 |  |  |
| fault_conditions | 2880 | Addition | sqrt FC#8 y+a/y | Input 1 → AV-3026 |  |  |
|  |  |  |  | Input 2 → AV-3028 |  |  |
|  |  |  |  | Output → AV-3029 |  |  |
| fault_conditions | 2890 | Multiplication | sqrt FC#8 iteration 4 | Input → AV-3029 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3030 |  |  |
| fault_conditions | 2900 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3030 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3031 |  |  |
| fault_conditions | 2910 | Division | sqrt FC#8 a/y | Input → AV-3012 |  |  |
|  |  |  |  | Divisor → AV-3031 |  |  |
|  |  |  |  | Output → AV-3032 |  |  |
| fault_conditions | 2920 | Addition | sqrt FC#8 y+a/y | Input 1 → AV-3030 |  |  |
|  |  |  |  | Input 2 → AV-3032 |  |  |
|  |  |  |  | Output → AV-3033 |  |  |
| fault_conditions | 2930 | Multiplication | sqrt FC#8 iteration 5 | Input → AV-3033 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3034 |  |  |
| fault_conditions | 2940 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3034 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3035 |  |  |
| fault_conditions | 2950 | Division | sqrt FC#8 a/y | Input → AV-3012 |  |  |
|  |  |  |  | Divisor → AV-3035 |  |  |
|  |  |  |  | Output → AV-3036 |  |  |
| fault_conditions | 2960 | Addition | sqrt FC#8 y+a/y | Input 1 → AV-3034 |  |  |
|  |  |  |  | Input 2 → AV-3036 |  |  |
|  |  |  |  | Output → AV-3037 |  |  |
| fault_conditions | 2970 | Multiplication | sqrt FC#8 iteration 6 | Input → AV-3037 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3038 |  |  |
| fault_conditions | 2980 | Multiplication | eps_MAT^2 | Input → AV-2765 |  |  |
|  |  |  |  | Multiplier → AV-2765 |  |  |
|  |  |  |  | Output → AV-3039 |  |  |
| fault_conditions | 2990 | Multiplication | eps_OAT^2 | Input → AV-2766 |  |  |
|  |  |  |  | Multiplier → AV-2766 |  |  |
|  |  |  |  | Output → AV-3040 |  |  |
| fault_conditions | 3000 | Addition | eps_MAT^2+eps_OAT^2 | Input 1 → AV-3039 |  |  |
|  |  |  |  | Input 2 → AV-3040 |  |  |
|  |  |  |  | Output → AV-3041 |  |  |
| fault_conditions | 3010 | HLL | sqrt FC#10 arg guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3041 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3042 |  |  |
| fault_conditions | 3020 | Addition | sqrt FC#10 a+1 | Input 1 → AV-3042 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-3043 |  |  |
| fault_conditions | 3030 | Multiplication | sqrt FC#10 start | Input → AV-3043 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3044 |  |  |
| fault_conditions | 3040 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3044 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3045 |  |  |
| fault_conditions | 3050 | Division | sqrt FC#10 a/y | Input → AV-3042 |  |  |
|  |  |  |  | Divisor → AV-3045 |  |  |
|  |  |  |  | Output → AV-3046 |  |  |
| fault_conditions | 3060 | Addition | sqrt FC#10 y+a/y | Input 1 → AV-3044 |  |  |
|  |  |  |  | Input 2 → AV-3046 |  |  |
|  |  |  |  | Output → AV-3047 |  |  |
| fault_conditions | 3070 | Multiplication | sqrt FC#10 iteration 1 | Input → AV-3047 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3048 |  |  |
| fault_conditions | 3080 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3048 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3049 |  |  |
| fault_conditions | 3090 | Division | sqrt FC#10 a/y | Input → AV-3042 |  |  |
|  |  |  |  | Divisor → AV-3049 |  |  |
|  |  |  |  | Output → AV-3050 |  |  |
| fault_conditions | 3100 | Addition | sqrt FC#10 y+a/y | Input 1 → AV-3048 |  |  |
|  |  |  |  | Input 2 → AV-3050 |  |  |
|  |  |  |  | Output → AV-3051 |  |  |
| fault_conditions | 3110 | Multiplication | sqrt FC#10 iteration 2 | Input → AV-3051 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3052 |  |  |
| fault_conditions | 3120 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3052 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3053 |  |  |
| fault_conditions | 3130 | Division | sqrt FC#10 a/y | Input → AV-3042 |  |  |
|  |  |  |  | Divisor → AV-3053 |  |  |
|  |  |  |  | Output → AV-3054 |  |  |
| fault_conditions | 3140 | Addition | sqrt FC#10 y+a/y | Input 1 → AV-3052 |  |  |
|  |  |  |  | Input 2 → AV-3054 |  |  |
|  |  |  |  | Output → AV-3055 |  |  |
| fault_conditions | 3150 | Multiplication | sqrt FC#10 iteration 3 | Input → AV-3055 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3056 |  |  |
| fault_conditions | 3160 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3056 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3057 |  |  |
| fault_conditions | 3170 | Division | sqrt FC#10 a/y | Input → AV-3042 |  |  |
|  |  |  |  | Divisor → AV-3057 |  |  |
|  |  |  |  | Output → AV-3058 |  |  |
| fault_conditions | 3180 | Addition | sqrt FC#10 y+a/y | Input 1 → AV-3056 |  |  |
|  |  |  |  | Input 2 → AV-3058 |  |  |
|  |  |  |  | Output → AV-3059 |  |  |
| fault_conditions | 3190 | Multiplication | sqrt FC#10 iteration 4 | Input → AV-3059 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3060 |  |  |
| fault_conditions | 3200 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3060 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3061 |  |  |
| fault_conditions | 3210 | Division | sqrt FC#10 a/y | Input → AV-3042 |  |  |
|  |  |  |  | Divisor → AV-3061 |  |  |
|  |  |  |  | Output → AV-3062 |  |  |
| fault_conditions | 3220 | Addition | sqrt FC#10 y+a/y | Input 1 → AV-3060 |  |  |
|  |  |  |  | Input 2 → AV-3062 |  |  |
|  |  |  |  | Output → AV-3063 |  |  |
| fault_conditions | 3230 | Multiplication | sqrt FC#10 iteration 5 | Input → AV-3063 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3064 |  |  |
| fault_conditions | 3240 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3064 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3065 |  |  |
| fault_conditions | 3250 | Division | sqrt FC#10 a/y | Input → AV-3042 |  |  |
|  |  |  |  | Divisor → AV-3065 |  |  |
|  |  |  |  | Output → AV-3066 |  |  |
| fault_conditions | 3260 | Addition | sqrt FC#10 y+a/y | Input 1 → AV-3064 |  |  |
|  |  |  |  | Input 2 → AV-3066 |  |  |
|  |  |  |  | Output → AV-3067 |  |  |
| fault_conditions | 3270 | Multiplication | sqrt FC#10 iteration 6 | Input → AV-3067 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3068 |  |  |
| fault_conditions | 3280 | Multiplication | eps_CCET^2 | Input → AV-2767 |  |  |
|  |  |  |  | Multiplier → AV-2767 |  |  |
|  |  |  |  | Output → AV-3069 |  |  |
| fault_conditions | 3290 | Multiplication | eps_CCLT^2 | Input → AV-2768 |  |  |
|  |  |  |  | Multiplier → AV-2768 |  |  |
|  |  |  |  | Output → AV-3070 |  |  |
| fault_conditions | 3300 | Addition | eps_CCET^2+eps_CCLT^2 | Input 1 → AV-3069 |  |  |
|  |  |  |  | Input 2 → AV-3070 |  |  |
|  |  |  |  | Output → AV-3071 |  |  |
| fault_conditions | 3310 | HLL | sqrt FC#14 arg guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3071 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3072 |  |  |
| fault_conditions | 3320 | Addition | sqrt FC#14 a+1 | Input 1 → AV-3072 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-3073 |  |  |
| fault_conditions | 3330 | Multiplication | sqrt FC#14 start | Input → AV-3073 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3074 |  |  |
| fault_conditions | 3340 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3074 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3075 |  |  |
| fault_conditions | 3350 | Division | sqrt FC#14 a/y | Input → AV-3072 |  |  |
|  |  |  |  | Divisor → AV-3075 |  |  |
|  |  |  |  | Output → AV-3076 |  |  |
| fault_conditions | 3360 | Addition | sqrt FC#14 y+a/y | Input 1 → AV-3074 |  |  |
|  |  |  |  | Input 2 → AV-3076 |  |  |
|  |  |  |  | Output → AV-3077 |  |  |
| fault_conditions | 3370 | Multiplication | sqrt FC#14 iteration 1 | Input → AV-3077 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3078 |  |  |
| fault_conditions | 3380 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3078 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3079 |  |  |
| fault_conditions | 3390 | Division | sqrt FC#14 a/y | Input → AV-3072 |  |  |
|  |  |  |  | Divisor → AV-3079 |  |  |
|  |  |  |  | Output → AV-3080 |  |  |
| fault_conditions | 3400 | Addition | sqrt FC#14 y+a/y | Input 1 → AV-3078 |  |  |
|  |  |  |  | Input 2 → AV-3080 |  |  |
|  |  |  |  | Output → AV-3081 |  |  |
| fault_conditions | 3410 | Multiplication | sqrt FC#14 iteration 2 | Input → AV-3081 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3082 |  |  |
| fault_conditions | 3420 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3082 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3083 |  |  |
| fault_conditions | 3430 | Division | sqrt FC#14 a/y | Input → AV-3072 |  |  |
|  |  |  |  | Divisor → AV-3083 |  |  |
|  |  |  |  | Output → AV-3084 |  |  |
| fault_conditions | 3440 | Addition | sqrt FC#14 y+a/y | Input 1 → AV-3082 |  |  |
|  |  |  |  | Input 2 → AV-3084 |  |  |
|  |  |  |  | Output → AV-3085 |  |  |
| fault_conditions | 3450 | Multiplication | sqrt FC#14 iteration 3 | Input → AV-3085 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3086 |  |  |
| fault_conditions | 3460 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3086 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3087 |  |  |
| fault_conditions | 3470 | Division | sqrt FC#14 a/y | Input → AV-3072 |  |  |
|  |  |  |  | Divisor → AV-3087 |  |  |
|  |  |  |  | Output → AV-3088 |  |  |
| fault_conditions | 3480 | Addition | sqrt FC#14 y+a/y | Input 1 → AV-3086 |  |  |
|  |  |  |  | Input 2 → AV-3088 |  |  |
|  |  |  |  | Output → AV-3089 |  |  |
| fault_conditions | 3490 | Multiplication | sqrt FC#14 iteration 4 | Input → AV-3089 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3090 |  |  |
| fault_conditions | 3500 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3090 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3091 |  |  |
| fault_conditions | 3510 | Division | sqrt FC#14 a/y | Input → AV-3072 |  |  |
|  |  |  |  | Divisor → AV-3091 |  |  |
|  |  |  |  | Output → AV-3092 |  |  |
| fault_conditions | 3520 | Addition | sqrt FC#14 y+a/y | Input 1 → AV-3090 |  |  |
|  |  |  |  | Input 2 → AV-3092 |  |  |
|  |  |  |  | Output → AV-3093 |  |  |
| fault_conditions | 3530 | Multiplication | sqrt FC#14 iteration 5 | Input → AV-3093 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3094 |  |  |
| fault_conditions | 3540 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3094 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3095 |  |  |
| fault_conditions | 3550 | Division | sqrt FC#14 a/y | Input → AV-3072 |  |  |
|  |  |  |  | Divisor → AV-3095 |  |  |
|  |  |  |  | Output → AV-3096 |  |  |
| fault_conditions | 3560 | Addition | sqrt FC#14 y+a/y | Input 1 → AV-3094 |  |  |
|  |  |  |  | Input 2 → AV-3096 |  |  |
|  |  |  |  | Output → AV-3097 |  |  |
| fault_conditions | 3570 | Multiplication | sqrt FC#14 iteration 6 | Input → AV-3097 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3098 |  |  |
| fault_conditions | 3580 | Multiplication | eps_HCET^2 | Input → AV-2769 |  |  |
|  |  |  |  | Multiplier → AV-2769 |  |  |
|  |  |  |  | Output → AV-3099 |  |  |
| fault_conditions | 3590 | Multiplication | eps_HCLT^2 | Input → AV-2770 |  |  |
|  |  |  |  | Multiplier → AV-2770 |  |  |
|  |  |  |  | Output → AV-3100 |  |  |
| fault_conditions | 3600 | Addition | eps_HCET^2+eps_HCLT^2 | Input 1 → AV-3099 |  |  |
|  |  |  |  | Input 2 → AV-3100 |  |  |
|  |  |  |  | Output → AV-3101 |  |  |
| fault_conditions | 3610 | HLL | sqrt FC#15 arg guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3101 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3102 |  |  |
| fault_conditions | 3620 | Addition | sqrt FC#15 a+1 | Input 1 → AV-3102 |  |  |
|  |  |  |  | Input 2 → 1 |  |  |
|  |  |  |  | Output → AV-3103 |  |  |
| fault_conditions | 3630 | Multiplication | sqrt FC#15 start | Input → AV-3103 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3104 |  |  |
| fault_conditions | 3640 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3104 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3105 |  |  |
| fault_conditions | 3650 | Division | sqrt FC#15 a/y | Input → AV-3102 |  |  |
|  |  |  |  | Divisor → AV-3105 |  |  |
|  |  |  |  | Output → AV-3106 |  |  |
| fault_conditions | 3660 | Addition | sqrt FC#15 y+a/y | Input 1 → AV-3104 |  |  |
|  |  |  |  | Input 2 → AV-3106 |  |  |
|  |  |  |  | Output → AV-3107 |  |  |
| fault_conditions | 3670 | Multiplication | sqrt FC#15 iteration 1 | Input → AV-3107 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3108 |  |  |
| fault_conditions | 3680 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3108 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3109 |  |  |
| fault_conditions | 3690 | Division | sqrt FC#15 a/y | Input → AV-3102 |  |  |
|  |  |  |  | Divisor → AV-3109 |  |  |
|  |  |  |  | Output → AV-3110 |  |  |
| fault_conditions | 3700 | Addition | sqrt FC#15 y+a/y | Input 1 → AV-3108 |  |  |
|  |  |  |  | Input 2 → AV-3110 |  |  |
|  |  |  |  | Output → AV-3111 |  |  |
| fault_conditions | 3710 | Multiplication | sqrt FC#15 iteration 2 | Input → AV-3111 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3112 |  |  |
| fault_conditions | 3720 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3112 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3113 |  |  |
| fault_conditions | 3730 | Division | sqrt FC#15 a/y | Input → AV-3102 |  |  |
|  |  |  |  | Divisor → AV-3113 |  |  |
|  |  |  |  | Output → AV-3114 |  |  |
| fault_conditions | 3740 | Addition | sqrt FC#15 y+a/y | Input 1 → AV-3112 |  |  |
|  |  |  |  | Input 2 → AV-3114 |  |  |
|  |  |  |  | Output → AV-3115 |  |  |
| fault_conditions | 3750 | Multiplication | sqrt FC#15 iteration 3 | Input → AV-3115 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3116 |  |  |
| fault_conditions | 3760 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3116 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3117 |  |  |
| fault_conditions | 3770 | Division | sqrt FC#15 a/y | Input → AV-3102 |  |  |
|  |  |  |  | Divisor → AV-3117 |  |  |
|  |  |  |  | Output → AV-3118 |  |  |
| fault_conditions | 3780 | Addition | sqrt FC#15 y+a/y | Input 1 → AV-3116 |  |  |
|  |  |  |  | Input 2 → AV-3118 |  |  |
|  |  |  |  | Output → AV-3119 |  |  |
| fault_conditions | 3790 | Multiplication | sqrt FC#15 iteration 4 | Input → AV-3119 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3120 |  |  |
| fault_conditions | 3800 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3120 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3121 |  |  |
| fault_conditions | 3810 | Division | sqrt FC#15 a/y | Input → AV-3102 |  |  |
|  |  |  |  | Divisor → AV-3121 |  |  |
|  |  |  |  | Output → AV-3122 |  |  |
| fault_conditions | 3820 | Addition | sqrt FC#15 y+a/y | Input 1 → AV-3120 |  |  |
|  |  |  |  | Input 2 → AV-3122 |  |  |
|  |  |  |  | Output → AV-3123 |  |  |
| fault_conditions | 3830 | Multiplication | sqrt FC#15 iteration 5 | Input → AV-3123 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3124 |  |  |
| fault_conditions | 3840 | HLL | guard | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3124 |  |  |
|  |  |  |  | Low Limit → 0.0001 |  |  |
|  |  |  |  | Output → AV-3125 |  |  |
| fault_conditions | 3850 | Division | sqrt FC#15 a/y | Input → AV-3102 |  |  |
|  |  |  |  | Divisor → AV-3125 |  |  |
|  |  |  |  | Output → AV-3126 |  |  |
| fault_conditions | 3860 | Addition | sqrt FC#15 y+a/y | Input 1 → AV-3124 |  |  |
|  |  |  |  | Input 2 → AV-3126 |  |  |
|  |  |  |  | Output → AV-3127 |  |  |
| fault_conditions | 3870 | Multiplication | sqrt FC#15 iteration 6 | Input → AV-3127 |  |  |
|  |  |  |  | Multiplier → 0.5 |  |  |
|  |  |  |  | Output → AV-3128 |  |  |
| fault_conditions | 3880 | Subtraction | DSPSP - eps | Input 1 → AV-403 |  |  |
|  |  |  |  | Input 2 → AV-2773 |  |  |
|  |  |  |  | Output → AV-3129 |  |  |
| fault_conditions | 3890 | Within | DSPavg < DSPSP - eps_DSP (<=) | High Limit → AV-2851 |  |  |
|  |  |  |  | Input → AV-3129 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2606 |  |  |
| fault_conditions | 3900 | Transfer | DSPavg < DSPSP - eps_DSP | Input → BV-2606 | ✓ |  |
|  |  |  |  | Output → BV-2607 |  |  |
| fault_conditions | 3910 | Subtraction | 99 - eps_VFDSPD | Input 1 → 99 |  |  |
|  |  |  |  | Input 2 → AV-2772 |  |  |
|  |  |  |  | Output → AV-3130 |  |  |
| fault_conditions | 3920 | Within | VFDSPD >= 99 % - eps_VFDSPD | High Limit → 99999 |  |  |
|  |  |  |  | Input → AV-404 |  |  |
|  |  |  |  | Low Limit → AV-3130 |  |  |
|  |  |  |  | Output → BV-2608 |  |  |
| fault_conditions | 3930 | And | FC#1 | Input 1 → BV-2607 |  |  |
|  |  |  |  | Input 2 → BV-2608 |  |  |
|  |  |  |  | Output → BV-2609 |  |  |
| fault_conditions | 3940 | Subtraction | RATavg - eps | Input 1 → AV-2827 |  |  |
|  |  |  |  | Input 2 → AV-2764 |  |  |
|  |  |  |  | Output → AV-3131 |  |  |
| fault_conditions | 3950 | Subtraction | OATavg - eps | Input 1 → AV-2839 |  |  |
|  |  |  |  | Input 2 → AV-2766 |  |  |
|  |  |  |  | Output → AV-3132 |  |  |
| fault_conditions | 3960 | HLL | min | High Limit → AV-3132 |  |  |
|  |  |  |  | Input → AV-3131 |  |  |
|  |  |  |  | Low Limit → -9999 |  |  |
|  |  |  |  | Output → AV-3133 |  |  |
| fault_conditions | 3970 | Subtraction | min - eps_MAT | Input 1 → AV-3133 |  |  |
|  |  |  |  | Input 2 → AV-2765 |  |  |
|  |  |  |  | Output → AV-3134 |  |  |
| fault_conditions | 3980 | Within | FC#2 MATavg + eps_MAT < min(...) (<=) | High Limit → AV-2815 |  |  |
|  |  |  |  | Input → AV-3134 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2610 |  |  |
| fault_conditions | 3990 | Transfer | FC#2 MATavg + eps_MAT < min(...) | Input → BV-2610 | ✓ |  |
|  |  |  |  | Output → BV-2611 |  |  |
| fault_conditions | 4000 | Subtraction | MATavg - eps_MAT | Input 1 → AV-2815 |  |  |
|  |  |  |  | Input 2 → AV-2765 |  |  |
|  |  |  |  | Output → AV-3135 |  |  |
| fault_conditions | 4010 | Addition | RAT+eps | Input 1 → AV-2827 |  |  |
|  |  |  |  | Input 2 → AV-2764 |  |  |
|  |  |  |  | Output → AV-3136 |  |  |
| fault_conditions | 4020 | Addition | OAT+eps | Input 1 → AV-2839 |  |  |
|  |  |  |  | Input 2 → AV-2766 |  |  |
|  |  |  |  | Output → AV-3137 |  |  |
| fault_conditions | 4030 | HLL | max | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3136 |  |  |
|  |  |  |  | Low Limit → AV-3137 |  |  |
|  |  |  |  | Output → AV-3138 |  |  |
| fault_conditions | 4040 | Within | FC#3 MATavg - eps_MAT > max(...) (<=) | High Limit → AV-3138 |  |  |
|  |  |  |  | Input → AV-3135 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2612 |  |  |
| fault_conditions | 4050 | Transfer | FC#3 MATavg - eps_MAT > max(...) | Input → BV-2612 | ✓ |  |
|  |  |  |  | Output → BV-2613 |  |  |
| fault_conditions | 4060 | Within | FC#4 OS > OSMAX (<=) | High Limit → AV-2774 |  |  |
|  |  |  |  | Input → AV-2992 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2614 |  |  |
| fault_conditions | 4070 | Transfer | FC#4 OS > OSMAX | Input → BV-2614 | ✓ |  |
|  |  |  |  | Output → BV-2615 |  |  |
| fault_conditions | 4080 | Addition | SAT + eps_SAT | Input 1 → AV-2803 |  |  |
|  |  |  |  | Input 2 → AV-2763 |  |  |
|  |  |  |  | Output → AV-3139 |  |  |
| fault_conditions | 4090 | Subtraction | MAT - eps_MAT | Input 1 → AV-2815 |  |  |
|  |  |  |  | Input 2 → AV-2765 |  |  |
|  |  |  |  | Output → AV-3140 |  |  |
| fault_conditions | 4100 | Addition | + TSF | Input 1 → AV-3140 |  |  |
|  |  |  |  | Input 2 → AV-2761 |  |  |
|  |  |  |  | Output → AV-3141 |  |  |
| fault_conditions | 4110 | Within | FC#5 SATavg + eps_SAT <= MATavg - eps_MAT + TSF | High Limit → AV-3141 |  |  |
|  |  |  |  | Input → AV-3139 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2616 |  |  |
| fault_conditions | 4120 | Subtraction | RAT-OAT | Input 1 → AV-2827 |  |  |
|  |  |  |  | Input 2 → AV-2839 |  |  |
|  |  |  |  | Output → AV-3142 |  |  |
| fault_conditions | 4130 | Multiplication | -x | Input → AV-3142 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-3143 |  |  |
| fault_conditions | 4140 | HLL | |RAT-OAT| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3142 |  |  |
|  |  |  |  | Low Limit → AV-3143 |  |  |
|  |  |  |  | Output → AV-3144 |  |  |
| fault_conditions | 4150 | Within | |RATavg - OATavg| >= TMIN | High Limit → 99999 |  |  |
|  |  |  |  | Input → AV-3144 |  |  |
|  |  |  |  | Low Limit → AV-2762 |  |  |
|  |  |  |  | Output → BV-2617 |  |  |
| fault_conditions | 4160 | Subtraction | %OA - %OAmin | Input 1 → AV-2910 |  |  |
|  |  |  |  | Input 2 → AV-2913 |  |  |
|  |  |  |  | Output → AV-3145 |  |  |
| fault_conditions | 4170 | Multiplication | -x | Input → AV-3145 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-3146 |  |  |
| fault_conditions | 4180 | HLL | |%OA-%OAmin| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3145 |  |  |
|  |  |  |  | Low Limit → AV-3146 |  |  |
|  |  |  |  | Output → AV-3147 |  |  |
| fault_conditions | 4190 | Within | |%OA - %OAmin| > eps_F (<=) | High Limit → AV-2771 |  |  |
|  |  |  |  | Input → AV-3147 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2618 |  |  |
| fault_conditions | 4200 | Transfer | |%OA - %OAmin| > eps_F | Input → BV-2618 | ✓ |  |
|  |  |  |  | Output → BV-2619 |  |  |
| fault_conditions | 4210 | And | FC#6 | Input 1 → BV-2617 |  |  |
|  |  |  |  | Input 2 → BV-2619 |  |  |
|  |  |  |  | Output → BV-2620 |  |  |
| fault_conditions | 4220 | Subtraction | SATSP - eps | Input 1 → AV-409 |  |  |
|  |  |  |  | Input 2 → AV-2763 |  |  |
|  |  |  |  | Output → AV-3148 |  |  |
| fault_conditions | 4230 | Within | SATavg < SATSP - eps_SAT (<=) | High Limit → AV-2803 |  |  |
|  |  |  |  | Input → AV-3148 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2621 |  |  |
| fault_conditions | 4240 | Transfer | SATavg < SATSP - eps_SAT | Input → BV-2621 | ✓ |  |
|  |  |  |  | Output → BV-2622 |  |  |
| fault_conditions | 4250 | Within | HC >= 99 % | High Limit → 99999 |  |  |
|  |  |  |  | Input → AV-2382 |  |  |
|  |  |  |  | Low Limit → 99 |  |  |
|  |  |  |  | Output → BV-2623 |  |  |
| fault_conditions | 4260 | And | FC#7 | Input 1 → BV-2622 |  |  |
|  |  |  |  | Input 2 → BV-2623 |  |  |
|  |  |  |  | Output → BV-2624 |  |  |
| fault_conditions | 4270 | Subtraction | SAT - TSF | Input 1 → AV-2803 |  |  |
|  |  |  |  | Input 2 → AV-2761 |  |  |
|  |  |  |  | Output → AV-3149 |  |  |
| fault_conditions | 4280 | Subtraction | SAT - TSF - MAT | Input 1 → AV-3149 |  |  |
|  |  |  |  | Input 2 → AV-2815 |  |  |
|  |  |  |  | Output → AV-3150 |  |  |
| fault_conditions | 4290 | Multiplication | -x | Input → AV-3150 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-3151 |  |  |
| fault_conditions | 4300 | HLL | |SAT-TSF-MAT| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3150 |  |  |
|  |  |  |  | Low Limit → AV-3151 |  |  |
|  |  |  |  | Output → AV-3152 |  |  |
| fault_conditions | 4310 | Within | FC#8 (<=) | High Limit → AV-3038 |  |  |
|  |  |  |  | Input → AV-3152 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2625 |  |  |
| fault_conditions | 4320 | Transfer | FC#8 | Input → BV-2625 | ✓ |  |
|  |  |  |  | Output → BV-2626 |  |  |
| fault_conditions | 4330 | Subtraction | OATavg - eps_OAT | Input 1 → AV-2839 |  |  |
|  |  |  |  | Input 2 → AV-2766 |  |  |
|  |  |  |  | Output → AV-3153 |  |  |
| fault_conditions | 4340 | Subtraction | SATSP - TSF | Input 1 → AV-409 |  |  |
|  |  |  |  | Input 2 → AV-2761 |  |  |
|  |  |  |  | Output → AV-3154 |  |  |
| fault_conditions | 4350 | Addition | + eps_SAT | Input 1 → AV-3154 |  |  |
|  |  |  |  | Input 2 → AV-2763 |  |  |
|  |  |  |  | Output → AV-3155 |  |  |
| fault_conditions | 4360 | Within | FC#9 (<=) | High Limit → AV-3155 |  |  |
|  |  |  |  | Input → AV-3153 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2627 |  |  |
| fault_conditions | 4370 | Transfer | FC#9 | Input → BV-2627 | ✓ |  |
|  |  |  |  | Output → BV-2628 |  |  |
| fault_conditions | 4380 | Subtraction | MAT-OAT | Input 1 → AV-2815 |  |  |
|  |  |  |  | Input 2 → AV-2839 |  |  |
|  |  |  |  | Output → AV-3156 |  |  |
| fault_conditions | 4390 | Multiplication | -x | Input → AV-3156 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-3157 |  |  |
| fault_conditions | 4400 | HLL | |MAT-OAT| | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-3156 |  |  |
|  |  |  |  | Low Limit → AV-3157 |  |  |
|  |  |  |  | Output → AV-3158 |  |  |
| fault_conditions | 4410 | Within | FC#10 (<=) | High Limit → AV-3068 |  |  |
|  |  |  |  | Input → AV-3158 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2629 |  |  |
| fault_conditions | 4420 | Transfer | FC#10 | Input → BV-2629 | ✓ |  |
|  |  |  |  | Output → BV-2630 |  |  |
| fault_conditions | 4430 | Subtraction | SATSP - TSF | Input 1 → AV-409 |  |  |
|  |  |  |  | Input 2 → AV-2761 |  |  |
|  |  |  |  | Output → AV-3159 |  |  |
| fault_conditions | 4440 | Subtraction | - eps_SAT | Input 1 → AV-3159 |  |  |
|  |  |  |  | Input 2 → AV-2763 |  |  |
|  |  |  |  | Output → AV-3160 |  |  |
| fault_conditions | 4450 | Addition | OATavg + eps_OAT | Input 1 → AV-2839 |  |  |
|  |  |  |  | Input 2 → AV-2766 |  |  |
|  |  |  |  | Output → AV-3161 |  |  |
| fault_conditions | 4460 | Within | FC#11 (<=) | High Limit → AV-3161 |  |  |
|  |  |  |  | Input → AV-3160 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2631 |  |  |
| fault_conditions | 4470 | Transfer | FC#11 | Input → BV-2631 | ✓ |  |
|  |  |  |  | Output → BV-2632 |  |  |
| fault_conditions | 4480 | Subtraction | SAT - eps | Input 1 → AV-2803 |  |  |
|  |  |  |  | Input 2 → AV-2763 |  |  |
|  |  |  |  | Output → AV-3162 |  |  |
| fault_conditions | 4490 | Subtraction | - TSF | Input 1 → AV-3162 |  |  |
|  |  |  |  | Input 2 → AV-2761 |  |  |
|  |  |  |  | Output → AV-3163 |  |  |
| fault_conditions | 4500 | Addition | MAT + eps | Input 1 → AV-2815 |  |  |
|  |  |  |  | Input 2 → AV-2765 |  |  |
|  |  |  |  | Output → AV-3164 |  |  |
| fault_conditions | 4510 | Within | FC#12 SATavg - eps_SAT - TSF >= MATavg + eps_MAT | High Limit → 99999 |  |  |
|  |  |  |  | Input → AV-3163 |  |  |
|  |  |  |  | Low Limit → AV-3164 |  |  |
|  |  |  |  | Output → BV-2633 |  |  |
| fault_conditions | 4520 | Addition | SATSP + eps | Input 1 → AV-409 |  |  |
|  |  |  |  | Input 2 → AV-2763 |  |  |
|  |  |  |  | Output → AV-3165 |  |  |
| fault_conditions | 4530 | Within | SATavg > SATSP + eps_SAT (<=) | High Limit → AV-3165 |  |  |
|  |  |  |  | Input → AV-2803 |  |  |
|  |  |  |  | Low Limit → -99999 |  |  |
|  |  |  |  | Output → BV-2634 |  |  |
| fault_conditions | 4540 | Transfer | SATavg > SATSP + eps_SAT | Input → BV-2634 | ✓ |  |
|  |  |  |  | Output → BV-2635 |  |  |
| fault_conditions | 4550 | Within | CC >= 99 % | High Limit → 99999 |  |  |
|  |  |  |  | Input → AV-2385 |  |  |
|  |  |  |  | Low Limit → 99 |  |  |
|  |  |  |  | Output → BV-2636 |  |  |
| fault_conditions | 4560 | And | FC#13 | Input 1 → BV-2635 |  |  |
|  |  |  |  | Input 2 → BV-2636 |  |  |
|  |  |  |  | Output → BV-2637 |  |  |
| fault_conditions | 4570 | Subtraction | CCETavg - CCLTavg | Input 1 → AV-2863 |  |  |
|  |  |  |  | Input 2 → AV-2875 |  |  |
|  |  |  |  | Output → AV-3166 |  |  |
| fault_conditions | 4580 | Addition | sqrt + TSF* | Input 1 → AV-3098 |  |  |
|  |  |  |  | Input 2 → AV-3007 |  |  |
|  |  |  |  | Output → AV-3167 |  |  |
| fault_conditions | 4590 | Within | FC#14 | High Limit → 99999 |  |  |
|  |  |  |  | Input → AV-3166 |  |  |
|  |  |  |  | Low Limit → AV-3167 |  |  |
|  |  |  |  | Output → BV-2638 |  |  |
| fault_conditions | 4600 | Subtraction | HCLTavg - HCETavg | Input 1 → AV-2899 |  |  |
|  |  |  |  | Input 2 → AV-2887 |  |  |
|  |  |  |  | Output → AV-3168 |  |  |
| fault_conditions | 4610 | Addition | sqrt + TSF* | Input 1 → AV-3128 |  |  |
|  |  |  |  | Input 2 → AV-3008 |  |  |
|  |  |  |  | Output → AV-3169 |  |  |
| fault_conditions | 4620 | Within | FC#15 | High Limit → 99999 |  |  |
|  |  |  |  | Input → AV-3168 |  |  |
|  |  |  |  | Low Limit → AV-3169 |  |  |
|  |  |  |  | Output → BV-2639 |  |  |
| fdd_alarms | 4630 | And | FC#1 condition (applicable OS, not suspended) | Input 1 → BV-2609 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Output → BV-2640 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#1 alarm (1 = suppress) (Default Value - 0) | Output → BV-2641 | | |
| fdd_alarms | — | Input | FC#1 DSP too low with fan at full speed exit hysteresis (Default Value - 5) | Output → AV-3170 | | |
| fdd_alarms | — | Input | FC#1 DSP too low with fan at full speed post-exit suppression (Default Value - 86400) | Output → AV-3171 | | |
| fdd_alarms | 4640 | And | FC#1 DSP too low with fan at full speed condition armed | Input 1 → BV-2640 |  |  |
|  |  |  |  | Input 2 → BV-2642 | ✓ |  |
|  |  |  |  | Output → BV-2643 |  |  |
| fdd_alarms | 4650 | DOM | FC#1 DSP too low with fan at full speed entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2643 |  |  |
|  |  |  |  | Output → BV-2644 |  |  |
| fdd_alarms | 4660 | DOB | FC#1 DSP too low with fan at full speed exit hysteresis | Delay (sec) → AV-3170 |  |  |
|  |  |  |  | Input → BV-2644 |  |  |
|  |  |  |  | Output → BV-2645 |  |  |
| fdd_alarms | 4670 | DOB | FC#1 DSP too low with fan at full speed post-exit timer | Delay (sec) → AV-3171 |  |  |
|  |  |  |  | Input → BV-2645 |  |  |
|  |  |  |  | Output → BV-2646 |  |  |
| fdd_alarms | 4680 | And | FC#1 DSP too low with fan at full speed suppressed after exit | Input 1 → BV-2646 |  |  |
|  |  |  |  | Input 2 → BV-2645 | ✓ |  |
|  |  |  |  | Output → BV-2642 |  |  |
| fdd_alarms | — | Output | FC#1 DSP too low with fan at full speed (Level 3, logged, unsuppressed) | In → BV-2647 | | |
| fdd_alarms | 4690 | Transfer | FC#1 DSP too low with fan at full speed logged | Input → BV-2645 |  |  |
|  |  |  |  | Output → BV-2647 |  |  |
| fdd_alarms | 4700 | And | FC#1 DSP too low with fan at full speed announced | Input 1 → BV-2645 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2641 | ✓ |  |
|  |  |  |  | Output → BV-2648 |  |  |
| fdd_alarms | — | Input | FC#1 DSP too low with fan at full speed latching (1/0) (Default Value - 0) | Output → BV-2649 | | |
| fdd_alarms | 4710 | And | FC#1 DSP too low with fan at full speed acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2648 | ✓ |  |
|  |  |  |  | Output → BV-2650 |  |  |
| fdd_alarms | 4720 | Latch | FC#1 DSP too low with fan at full speed latch | SET → BV-2648 |  |  |
|  |  |  |  | RESET → BV-2650 |  |  |
|  |  |  |  | Output → BV-2651 |  |  |
| fdd_alarms | — | Output | FC#1 DSP too low with fan at full speed (Level 3) | In → BV-2652 | | |
| fdd_alarms | 4730 | Switch | FC#1 DSP too low with fan at full speed output (latching switch) | Control → BV-2649 |  |  |
|  |  |  |  | ON → BV-2651 |  |  |
|  |  |  |  | OFF → BV-2648 |  |  |
|  |  |  |  | Output → BV-2652 |  |  |
| fdd_alarms | 4740 | And | FC#2 condition (applicable OS, not suspended) | Input 1 → BV-2611 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2550 |  |  |
|  |  |  |  | Output → BV-2653 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#2 alarm (1 = suppress) (Default Value - 0) | Output → BV-2654 | | |
| fdd_alarms | — | Input | FC#2 MAT too low; should be between RAT and OAT exit hysteresis (Default Value - 5) | Output → AV-3172 | | |
| fdd_alarms | — | Input | FC#2 MAT too low; should be between RAT and OAT post-exit suppression (Default Value - 86400) | Output → AV-3173 | | |
| fdd_alarms | 4750 | And | FC#2 MAT too low; should be between RAT and OAT condition armed | Input 1 → BV-2653 |  |  |
|  |  |  |  | Input 2 → BV-2655 | ✓ |  |
|  |  |  |  | Output → BV-2656 |  |  |
| fdd_alarms | 4760 | DOM | FC#2 MAT too low; should be between RAT and OAT entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2656 |  |  |
|  |  |  |  | Output → BV-2657 |  |  |
| fdd_alarms | 4770 | DOB | FC#2 MAT too low; should be between RAT and OAT exit hysteresis | Delay (sec) → AV-3172 |  |  |
|  |  |  |  | Input → BV-2657 |  |  |
|  |  |  |  | Output → BV-2658 |  |  |
| fdd_alarms | 4780 | DOB | FC#2 MAT too low; should be between RAT and OAT post-exit timer | Delay (sec) → AV-3173 |  |  |
|  |  |  |  | Input → BV-2658 |  |  |
|  |  |  |  | Output → BV-2659 |  |  |
| fdd_alarms | 4790 | And | FC#2 MAT too low; should be between RAT and OAT suppressed after exit | Input 1 → BV-2659 |  |  |
|  |  |  |  | Input 2 → BV-2658 | ✓ |  |
|  |  |  |  | Output → BV-2655 |  |  |
| fdd_alarms | — | Output | FC#2 MAT too low; should be between RAT and OAT (Level 3, logged, unsuppressed) | In → BV-2660 | | |
| fdd_alarms | 4800 | Transfer | FC#2 MAT too low; should be between RAT and OAT logged | Input → BV-2658 |  |  |
|  |  |  |  | Output → BV-2660 |  |  |
| fdd_alarms | 4810 | And | FC#2 MAT too low; should be between RAT and OAT announced | Input 1 → BV-2658 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2654 | ✓ |  |
|  |  |  |  | Output → BV-2661 |  |  |
| fdd_alarms | — | Input | FC#2 MAT too low; should be between RAT and OAT latching (1/0) (Default Value - 0) | Output → BV-2662 | | |
| fdd_alarms | 4820 | And | FC#2 MAT too low; should be between RAT and OAT acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2661 | ✓ |  |
|  |  |  |  | Output → BV-2663 |  |  |
| fdd_alarms | 4830 | Latch | FC#2 MAT too low; should be between RAT and OAT latch | SET → BV-2661 |  |  |
|  |  |  |  | RESET → BV-2663 |  |  |
|  |  |  |  | Output → BV-2664 |  |  |
| fdd_alarms | — | Output | FC#2 MAT too low; should be between RAT and OAT (Level 3) | In → BV-2665 | | |
| fdd_alarms | 4840 | Switch | FC#2 MAT too low; should be between RAT and OAT output (latching switch) | Control → BV-2662 |  |  |
|  |  |  |  | ON → BV-2664 |  |  |
|  |  |  |  | OFF → BV-2661 |  |  |
|  |  |  |  | Output → BV-2665 |  |  |
| fdd_alarms | 4850 | And | FC#3 condition (applicable OS, not suspended) | Input 1 → BV-2613 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2550 |  |  |
|  |  |  |  | Output → BV-2666 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#3 alarm (1 = suppress) (Default Value - 0) | Output → BV-2667 | | |
| fdd_alarms | — | Input | FC#3 MAT too high; should be between RAT and OAT exit hysteresis (Default Value - 5) | Output → AV-3174 | | |
| fdd_alarms | — | Input | FC#3 MAT too high; should be between RAT and OAT post-exit suppression (Default Value - 86400) | Output → AV-3175 | | |
| fdd_alarms | 4860 | And | FC#3 MAT too high; should be between RAT and OAT condition armed | Input 1 → BV-2666 |  |  |
|  |  |  |  | Input 2 → BV-2668 | ✓ |  |
|  |  |  |  | Output → BV-2669 |  |  |
| fdd_alarms | 4870 | DOM | FC#3 MAT too high; should be between RAT and OAT entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2669 |  |  |
|  |  |  |  | Output → BV-2670 |  |  |
| fdd_alarms | 4880 | DOB | FC#3 MAT too high; should be between RAT and OAT exit hysteresis | Delay (sec) → AV-3174 |  |  |
|  |  |  |  | Input → BV-2670 |  |  |
|  |  |  |  | Output → BV-2671 |  |  |
| fdd_alarms | 4890 | DOB | FC#3 MAT too high; should be between RAT and OAT post-exit timer | Delay (sec) → AV-3175 |  |  |
|  |  |  |  | Input → BV-2671 |  |  |
|  |  |  |  | Output → BV-2672 |  |  |
| fdd_alarms | 4900 | And | FC#3 MAT too high; should be between RAT and OAT suppressed after exit | Input 1 → BV-2672 |  |  |
|  |  |  |  | Input 2 → BV-2671 | ✓ |  |
|  |  |  |  | Output → BV-2668 |  |  |
| fdd_alarms | — | Output | FC#3 MAT too high; should be between RAT and OAT (Level 3, logged, unsuppressed) | In → BV-2673 | | |
| fdd_alarms | 4910 | Transfer | FC#3 MAT too high; should be between RAT and OAT logged | Input → BV-2671 |  |  |
|  |  |  |  | Output → BV-2673 |  |  |
| fdd_alarms | 4920 | And | FC#3 MAT too high; should be between RAT and OAT announced | Input 1 → BV-2671 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2667 | ✓ |  |
|  |  |  |  | Output → BV-2674 |  |  |
| fdd_alarms | — | Input | FC#3 MAT too high; should be between RAT and OAT latching (1/0) (Default Value - 0) | Output → BV-2675 | | |
| fdd_alarms | 4930 | And | FC#3 MAT too high; should be between RAT and OAT acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2674 | ✓ |  |
|  |  |  |  | Output → BV-2676 |  |  |
| fdd_alarms | 4940 | Latch | FC#3 MAT too high; should be between RAT and OAT latch | SET → BV-2674 |  |  |
|  |  |  |  | RESET → BV-2676 |  |  |
|  |  |  |  | Output → BV-2677 |  |  |
| fdd_alarms | — | Output | FC#3 MAT too high; should be between RAT and OAT (Level 3) | In → BV-2678 | | |
| fdd_alarms | 4950 | Switch | FC#3 MAT too high; should be between RAT and OAT output (latching switch) | Control → BV-2675 |  |  |
|  |  |  |  | ON → BV-2677 |  |  |
|  |  |  |  | OFF → BV-2674 |  |  |
|  |  |  |  | Output → BV-2678 |  |  |
| fdd_alarms | 4960 | And | FC#4 condition (applicable OS, not suspended) | Input 1 → BV-2615 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Output → BV-2679 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#4 alarm (1 = suppress) (Default Value - 0) | Output → BV-2680 | | |
| fdd_alarms | — | Input | FC#4 Too many changes in operating state exit hysteresis (Default Value - 5) | Output → AV-3176 | | |
| fdd_alarms | — | Input | FC#4 Too many changes in operating state post-exit suppression (Default Value - 86400) | Output → AV-3177 | | |
| fdd_alarms | 4970 | And | FC#4 Too many changes in operating state condition armed | Input 1 → BV-2679 |  |  |
|  |  |  |  | Input 2 → BV-2681 | ✓ |  |
|  |  |  |  | Output → BV-2682 |  |  |
| fdd_alarms | 4980 | DOM | FC#4 Too many changes in operating state entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2682 |  |  |
|  |  |  |  | Output → BV-2683 |  |  |
| fdd_alarms | 4990 | DOB | FC#4 Too many changes in operating state exit hysteresis | Delay (sec) → AV-3176 |  |  |
|  |  |  |  | Input → BV-2683 |  |  |
|  |  |  |  | Output → BV-2684 |  |  |
| fdd_alarms | 5000 | DOB | FC#4 Too many changes in operating state post-exit timer | Delay (sec) → AV-3177 |  |  |
|  |  |  |  | Input → BV-2684 |  |  |
|  |  |  |  | Output → BV-2685 |  |  |
| fdd_alarms | 5010 | And | FC#4 Too many changes in operating state suppressed after exit | Input 1 → BV-2685 |  |  |
|  |  |  |  | Input 2 → BV-2684 | ✓ |  |
|  |  |  |  | Output → BV-2681 |  |  |
| fdd_alarms | — | Output | FC#4 Too many changes in operating state (Level 3, logged, unsuppressed) | In → BV-2686 | | |
| fdd_alarms | 5020 | Transfer | FC#4 Too many changes in operating state logged | Input → BV-2684 |  |  |
|  |  |  |  | Output → BV-2686 |  |  |
| fdd_alarms | 5030 | And | FC#4 Too many changes in operating state announced | Input 1 → BV-2684 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2680 | ✓ |  |
|  |  |  |  | Output → BV-2687 |  |  |
| fdd_alarms | — | Input | FC#4 Too many changes in operating state latching (1/0) (Default Value - 0) | Output → BV-2688 | | |
| fdd_alarms | 5040 | And | FC#4 Too many changes in operating state acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2687 | ✓ |  |
|  |  |  |  | Output → BV-2689 |  |  |
| fdd_alarms | 5050 | Latch | FC#4 Too many changes in operating state latch | SET → BV-2687 |  |  |
|  |  |  |  | RESET → BV-2689 |  |  |
|  |  |  |  | Output → BV-2690 |  |  |
| fdd_alarms | — | Output | FC#4 Too many changes in operating state (Level 3) | In → BV-2691 | | |
| fdd_alarms | 5060 | Switch | FC#4 Too many changes in operating state output (latching switch) | Control → BV-2688 |  |  |
|  |  |  |  | ON → BV-2690 |  |  |
|  |  |  |  | OFF → BV-2687 |  |  |
|  |  |  |  | Output → BV-2691 |  |  |
| fdd_alarms | 5070 | Within | FC#5 applies in OS == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2692 |  |  |
| fdd_alarms | 5080 | And | FC#5 condition (applicable OS, not suspended) | Input 1 → BV-2616 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2692 |  |  |
|  |  |  |  | Input 4 → BV-2550 |  |  |
|  |  |  |  | Output → BV-2693 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#5 alarm (1 = suppress) (Default Value - 0) | Output → BV-2694 | | |
| fdd_alarms | 5090 | Or | FC#5 suppressed (operator / hierarchical) | Input 1 → BV-2694 |  |  |
|  |  |  |  | Input 2 → BV-2344 | ✓ |  |
|  |  |  |  | Output → BV-2695 |  |  |
| fdd_alarms | — | Input | FC#5 SAT too low; should be higher than MAT exit hysteresis (Default Value - 5) | Output → AV-3178 | | |
| fdd_alarms | — | Input | FC#5 SAT too low; should be higher than MAT post-exit suppression (Default Value - 86400) | Output → AV-3179 | | |
| fdd_alarms | 5100 | And | FC#5 SAT too low; should be higher than MAT condition armed | Input 1 → BV-2693 |  |  |
|  |  |  |  | Input 2 → BV-2696 | ✓ |  |
|  |  |  |  | Output → BV-2697 |  |  |
| fdd_alarms | 5110 | DOM | FC#5 SAT too low; should be higher than MAT entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2697 |  |  |
|  |  |  |  | Output → BV-2698 |  |  |
| fdd_alarms | 5120 | DOB | FC#5 SAT too low; should be higher than MAT exit hysteresis | Delay (sec) → AV-3178 |  |  |
|  |  |  |  | Input → BV-2698 |  |  |
|  |  |  |  | Output → BV-2699 |  |  |
| fdd_alarms | 5130 | DOB | FC#5 SAT too low; should be higher than MAT post-exit timer | Delay (sec) → AV-3179 |  |  |
|  |  |  |  | Input → BV-2699 |  |  |
|  |  |  |  | Output → BV-2700 |  |  |
| fdd_alarms | 5140 | And | FC#5 SAT too low; should be higher than MAT suppressed after exit | Input 1 → BV-2700 |  |  |
|  |  |  |  | Input 2 → BV-2699 | ✓ |  |
|  |  |  |  | Output → BV-2696 |  |  |
| fdd_alarms | — | Output | FC#5 SAT too low; should be higher than MAT (Level 3, logged, unsuppressed) | In → BV-2701 | | |
| fdd_alarms | 5150 | Transfer | FC#5 SAT too low; should be higher than MAT logged | Input → BV-2699 |  |  |
|  |  |  |  | Output → BV-2701 |  |  |
| fdd_alarms | 5160 | And | FC#5 SAT too low; should be higher than MAT announced | Input 1 → BV-2699 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2695 | ✓ |  |
|  |  |  |  | Output → BV-2702 |  |  |
| fdd_alarms | — | Input | FC#5 SAT too low; should be higher than MAT latching (1/0) (Default Value - 0) | Output → BV-2703 | | |
| fdd_alarms | 5170 | And | FC#5 SAT too low; should be higher than MAT acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2702 | ✓ |  |
|  |  |  |  | Output → BV-2704 |  |  |
| fdd_alarms | 5180 | Latch | FC#5 SAT too low; should be higher than MAT latch | SET → BV-2702 |  |  |
|  |  |  |  | RESET → BV-2704 |  |  |
|  |  |  |  | Output → BV-2705 |  |  |
| fdd_alarms | — | Output | FC#5 SAT too low; should be higher than MAT (Level 3) | In → BV-2706 | | |
| fdd_alarms | 5190 | Switch | FC#5 SAT too low; should be higher than MAT output (latching switch) | Control → BV-2703 |  |  |
|  |  |  |  | ON → BV-2705 |  |  |
|  |  |  |  | OFF → BV-2702 |  |  |
|  |  |  |  | Output → BV-2706 |  |  |
| fdd_alarms | 5200 | Within | FC#6 applies in OS == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2707 |  |  |
| fdd_alarms | 5210 | Within | FC#6 applies in OS == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2708 |  |  |
| fdd_alarms | 5220 | Or | FC#6 applies in OS | Input 1 → BV-2707 |  |  |
|  |  |  |  | Input 2 → BV-2708 |  |  |
|  |  |  |  | Output → BV-2709 |  |  |
| fdd_alarms | 5230 | And | FC#6 condition (applicable OS, not suspended) | Input 1 → BV-2620 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2709 |  |  |
|  |  |  |  | Output → BV-2710 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#6 alarm (1 = suppress) (Default Value - 0) | Output → BV-2711 | | |
| fdd_alarms | — | Input | FC#6 OA fraction too low or too high; should equal %OAmin exit hysteresis (Default Value - 5) | Output → AV-3180 | | |
| fdd_alarms | — | Input | FC#6 OA fraction too low or too high; should equal %OAmin post-exit suppression (Default Value - 86400) | Output → AV-3181 | | |
| fdd_alarms | 5240 | And | FC#6 OA fraction too low or too high; should equal %OAmin condition armed | Input 1 → BV-2710 |  |  |
|  |  |  |  | Input 2 → BV-2712 | ✓ |  |
|  |  |  |  | Output → BV-2713 |  |  |
| fdd_alarms | 5250 | DOM | FC#6 OA fraction too low or too high; should equal %OAmin entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2713 |  |  |
|  |  |  |  | Output → BV-2714 |  |  |
| fdd_alarms | 5260 | DOB | FC#6 OA fraction too low or too high; should equal %OAmin exit hysteresis | Delay (sec) → AV-3180 |  |  |
|  |  |  |  | Input → BV-2714 |  |  |
|  |  |  |  | Output → BV-2715 |  |  |
| fdd_alarms | 5270 | DOB | FC#6 OA fraction too low or too high; should equal %OAmin post-exit timer | Delay (sec) → AV-3181 |  |  |
|  |  |  |  | Input → BV-2715 |  |  |
|  |  |  |  | Output → BV-2716 |  |  |
| fdd_alarms | 5280 | And | FC#6 OA fraction too low or too high; should equal %OAmin suppressed after exit | Input 1 → BV-2716 |  |  |
|  |  |  |  | Input 2 → BV-2715 | ✓ |  |
|  |  |  |  | Output → BV-2712 |  |  |
| fdd_alarms | — | Output | FC#6 OA fraction too low or too high; should equal %OAmin (Level 3, logged, unsuppressed) | In → BV-2717 | | |
| fdd_alarms | 5290 | Transfer | FC#6 OA fraction too low or too high; should equal %OAmin logged | Input → BV-2715 |  |  |
|  |  |  |  | Output → BV-2717 |  |  |
| fdd_alarms | 5300 | And | FC#6 OA fraction too low or too high; should equal %OAmin announced | Input 1 → BV-2715 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2711 | ✓ |  |
|  |  |  |  | Output → BV-2718 |  |  |
| fdd_alarms | — | Input | FC#6 OA fraction too low or too high; should equal %OAmin latching (1/0) (Default Value - 0) | Output → BV-2719 | | |
| fdd_alarms | 5310 | And | FC#6 OA fraction too low or too high; should equal %OAmin acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2718 | ✓ |  |
|  |  |  |  | Output → BV-2720 |  |  |
| fdd_alarms | 5320 | Latch | FC#6 OA fraction too low or too high; should equal %OAmin latch | SET → BV-2718 |  |  |
|  |  |  |  | RESET → BV-2720 |  |  |
|  |  |  |  | Output → BV-2721 |  |  |
| fdd_alarms | — | Output | FC#6 OA fraction too low or too high; should equal %OAmin (Level 3) | In → BV-2722 | | |
| fdd_alarms | 5330 | Switch | FC#6 OA fraction too low or too high; should equal %OAmin output (latching switch) | Control → BV-2719 |  |  |
|  |  |  |  | ON → BV-2721 |  |  |
|  |  |  |  | OFF → BV-2718 |  |  |
|  |  |  |  | Output → BV-2722 |  |  |
| fdd_alarms | 5340 | Within | FC#7 applies in OS == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2723 |  |  |
| fdd_alarms | 5350 | And | FC#7 condition (applicable OS, not suspended) | Input 1 → BV-2624 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2723 |  |  |
|  |  |  |  | Input 4 → BV-418 |  |  |
|  |  |  |  | Output → BV-2724 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#7 alarm (1 = suppress) (Default Value - 0) | Output → BV-2725 | | |
| fdd_alarms | 5360 | Or | FC#7 suppressed (operator / hierarchical) | Input 1 → BV-2725 |  |  |
|  |  |  |  | Input 2 → BV-2344 | ✓ |  |
|  |  |  |  | Output → BV-2726 |  |  |
| fdd_alarms | — | Input | FC#7 SAT too low in full heating exit hysteresis (Default Value - 5) | Output → AV-3182 | | |
| fdd_alarms | — | Input | FC#7 SAT too low in full heating post-exit suppression (Default Value - 86400) | Output → AV-3183 | | |
| fdd_alarms | 5370 | And | FC#7 SAT too low in full heating condition armed | Input 1 → BV-2724 |  |  |
|  |  |  |  | Input 2 → BV-2727 | ✓ |  |
|  |  |  |  | Output → BV-2728 |  |  |
| fdd_alarms | 5380 | DOM | FC#7 SAT too low in full heating entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2728 |  |  |
|  |  |  |  | Output → BV-2729 |  |  |
| fdd_alarms | 5390 | DOB | FC#7 SAT too low in full heating exit hysteresis | Delay (sec) → AV-3182 |  |  |
|  |  |  |  | Input → BV-2729 |  |  |
|  |  |  |  | Output → BV-2730 |  |  |
| fdd_alarms | 5400 | DOB | FC#7 SAT too low in full heating post-exit timer | Delay (sec) → AV-3183 |  |  |
|  |  |  |  | Input → BV-2730 |  |  |
|  |  |  |  | Output → BV-2731 |  |  |
| fdd_alarms | 5410 | And | FC#7 SAT too low in full heating suppressed after exit | Input 1 → BV-2731 |  |  |
|  |  |  |  | Input 2 → BV-2730 | ✓ |  |
|  |  |  |  | Output → BV-2727 |  |  |
| fdd_alarms | — | Output | FC#7 SAT too low in full heating (Level 3, logged, unsuppressed) | In → BV-2732 | | |
| fdd_alarms | 5420 | Transfer | FC#7 SAT too low in full heating logged | Input → BV-2730 |  |  |
|  |  |  |  | Output → BV-2732 |  |  |
| fdd_alarms | 5430 | And | FC#7 SAT too low in full heating announced | Input 1 → BV-2730 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2726 | ✓ |  |
|  |  |  |  | Output → BV-2733 |  |  |
| fdd_alarms | — | Input | FC#7 SAT too low in full heating latching (1/0) (Default Value - 0) | Output → BV-2734 | | |
| fdd_alarms | 5440 | And | FC#7 SAT too low in full heating acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2733 | ✓ |  |
|  |  |  |  | Output → BV-2735 |  |  |
| fdd_alarms | 5450 | Latch | FC#7 SAT too low in full heating latch | SET → BV-2733 |  |  |
|  |  |  |  | RESET → BV-2735 |  |  |
|  |  |  |  | Output → BV-2736 |  |  |
| fdd_alarms | — | Output | FC#7 SAT too low in full heating (Level 3) | In → BV-2737 | | |
| fdd_alarms | 5460 | Switch | FC#7 SAT too low in full heating output (latching switch) | Control → BV-2734 |  |  |
|  |  |  |  | ON → BV-2736 |  |  |
|  |  |  |  | OFF → BV-2733 |  |  |
|  |  |  |  | Output → BV-2737 |  |  |
| fdd_alarms | 5470 | Within | FC#8 applies in OS == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2738 |  |  |
| fdd_alarms | 5480 | And | FC#8 condition (applicable OS, not suspended) | Input 1 → BV-2626 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2738 |  |  |
|  |  |  |  | Input 4 → BV-2550 |  |  |
|  |  |  |  | Output → BV-2739 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#8 alarm (1 = suppress) (Default Value - 0) | Output → BV-2740 | | |
| fdd_alarms | — | Input | FC#8 SAT and MAT should be approximately equal exit hysteresis (Default Value - 5) | Output → AV-3184 | | |
| fdd_alarms | — | Input | FC#8 SAT and MAT should be approximately equal post-exit suppression (Default Value - 86400) | Output → AV-3185 | | |
| fdd_alarms | 5490 | And | FC#8 SAT and MAT should be approximately equal condition armed | Input 1 → BV-2739 |  |  |
|  |  |  |  | Input 2 → BV-2741 | ✓ |  |
|  |  |  |  | Output → BV-2742 |  |  |
| fdd_alarms | 5500 | DOM | FC#8 SAT and MAT should be approximately equal entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2742 |  |  |
|  |  |  |  | Output → BV-2743 |  |  |
| fdd_alarms | 5510 | DOB | FC#8 SAT and MAT should be approximately equal exit hysteresis | Delay (sec) → AV-3184 |  |  |
|  |  |  |  | Input → BV-2743 |  |  |
|  |  |  |  | Output → BV-2744 |  |  |
| fdd_alarms | 5520 | DOB | FC#8 SAT and MAT should be approximately equal post-exit timer | Delay (sec) → AV-3185 |  |  |
|  |  |  |  | Input → BV-2744 |  |  |
|  |  |  |  | Output → BV-2745 |  |  |
| fdd_alarms | 5530 | And | FC#8 SAT and MAT should be approximately equal suppressed after exit | Input 1 → BV-2745 |  |  |
|  |  |  |  | Input 2 → BV-2744 | ✓ |  |
|  |  |  |  | Output → BV-2741 |  |  |
| fdd_alarms | — | Output | FC#8 SAT and MAT should be approximately equal (Level 3, logged, unsuppressed) | In → BV-2746 | | |
| fdd_alarms | 5540 | Transfer | FC#8 SAT and MAT should be approximately equal logged | Input → BV-2744 |  |  |
|  |  |  |  | Output → BV-2746 |  |  |
| fdd_alarms | 5550 | And | FC#8 SAT and MAT should be approximately equal announced | Input 1 → BV-2744 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2740 | ✓ |  |
|  |  |  |  | Output → BV-2747 |  |  |
| fdd_alarms | — | Input | FC#8 SAT and MAT should be approximately equal latching (1/0) (Default Value - 0) | Output → BV-2748 | | |
| fdd_alarms | 5560 | And | FC#8 SAT and MAT should be approximately equal acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2747 | ✓ |  |
|  |  |  |  | Output → BV-2749 |  |  |
| fdd_alarms | 5570 | Latch | FC#8 SAT and MAT should be approximately equal latch | SET → BV-2747 |  |  |
|  |  |  |  | RESET → BV-2749 |  |  |
|  |  |  |  | Output → BV-2750 |  |  |
| fdd_alarms | — | Output | FC#8 SAT and MAT should be approximately equal (Level 3) | In → BV-2751 | | |
| fdd_alarms | 5580 | Switch | FC#8 SAT and MAT should be approximately equal output (latching switch) | Control → BV-2748 |  |  |
|  |  |  |  | ON → BV-2750 |  |  |
|  |  |  |  | OFF → BV-2747 |  |  |
|  |  |  |  | Output → BV-2751 |  |  |
| fdd_alarms | 5590 | Within | FC#9 applies in OS == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2752 |  |  |
| fdd_alarms | 5600 | And | FC#9 condition (applicable OS, not suspended) | Input 1 → BV-2628 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2752 |  |  |
|  |  |  |  | Output → BV-2753 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#9 alarm (1 = suppress) (Default Value - 0) | Output → BV-2754 | | |
| fdd_alarms | — | Input | FC#9 OAT too high for free cooling without mechanical cooling exit hysteresis (Default Value - 5) | Output → AV-3186 | | |
| fdd_alarms | — | Input | FC#9 OAT too high for free cooling without mechanical cooling post-exit suppression (Default Value - 86400) | Output → AV-3187 | | |
| fdd_alarms | 5610 | And | FC#9 OAT too high for free cooling without mechanical cooling condition armed | Input 1 → BV-2753 |  |  |
|  |  |  |  | Input 2 → BV-2755 | ✓ |  |
|  |  |  |  | Output → BV-2756 |  |  |
| fdd_alarms | 5620 | DOM | FC#9 OAT too high for free cooling without mechanical cooling entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2756 |  |  |
|  |  |  |  | Output → BV-2757 |  |  |
| fdd_alarms | 5630 | DOB | FC#9 OAT too high for free cooling without mechanical cooling exit hysteresis | Delay (sec) → AV-3186 |  |  |
|  |  |  |  | Input → BV-2757 |  |  |
|  |  |  |  | Output → BV-2758 |  |  |
| fdd_alarms | 5640 | DOB | FC#9 OAT too high for free cooling without mechanical cooling post-exit timer | Delay (sec) → AV-3187 |  |  |
|  |  |  |  | Input → BV-2758 |  |  |
|  |  |  |  | Output → BV-2759 |  |  |
| fdd_alarms | 5650 | And | FC#9 OAT too high for free cooling without mechanical cooling suppressed after exit | Input 1 → BV-2759 |  |  |
|  |  |  |  | Input 2 → BV-2758 | ✓ |  |
|  |  |  |  | Output → BV-2755 |  |  |
| fdd_alarms | — | Output | FC#9 OAT too high for free cooling without mechanical cooling (Level 3, logged, unsuppressed) | In → BV-2760 | | |
| fdd_alarms | 5660 | Transfer | FC#9 OAT too high for free cooling without mechanical cooling logged | Input → BV-2758 |  |  |
|  |  |  |  | Output → BV-2760 |  |  |
| fdd_alarms | 5670 | And | FC#9 OAT too high for free cooling without mechanical cooling announced | Input 1 → BV-2758 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2754 | ✓ |  |
|  |  |  |  | Output → BV-2761 |  |  |
| fdd_alarms | — | Input | FC#9 OAT too high for free cooling without mechanical cooling latching (1/0) (Default Value - 0) | Output → BV-2762 | | |
| fdd_alarms | 5680 | And | FC#9 OAT too high for free cooling without mechanical cooling acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2761 | ✓ |  |
|  |  |  |  | Output → BV-2763 |  |  |
| fdd_alarms | 5690 | Latch | FC#9 OAT too high for free cooling without mechanical cooling latch | SET → BV-2761 |  |  |
|  |  |  |  | RESET → BV-2763 |  |  |
|  |  |  |  | Output → BV-2764 |  |  |
| fdd_alarms | — | Output | FC#9 OAT too high for free cooling without mechanical cooling (Level 3) | In → BV-2765 | | |
| fdd_alarms | 5700 | Switch | FC#9 OAT too high for free cooling without mechanical cooling output (latching switch) | Control → BV-2762 |  |  |
|  |  |  |  | ON → BV-2764 |  |  |
|  |  |  |  | OFF → BV-2761 |  |  |
|  |  |  |  | Output → BV-2765 |  |  |
| fdd_alarms | 5710 | Within | FC#10 applies in OS == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2766 |  |  |
| fdd_alarms | 5720 | And | FC#10 condition (applicable OS, not suspended) | Input 1 → BV-2630 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2766 |  |  |
|  |  |  |  | Input 4 → BV-2550 |  |  |
|  |  |  |  | Output → BV-2767 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#10 alarm (1 = suppress) (Default Value - 0) | Output → BV-2768 | | |
| fdd_alarms | — | Input | FC#10 OAT and MAT should be approximately equal exit hysteresis (Default Value - 5) | Output → AV-3188 | | |
| fdd_alarms | — | Input | FC#10 OAT and MAT should be approximately equal post-exit suppression (Default Value - 86400) | Output → AV-3189 | | |
| fdd_alarms | 5730 | And | FC#10 OAT and MAT should be approximately equal condition armed | Input 1 → BV-2767 |  |  |
|  |  |  |  | Input 2 → BV-2769 | ✓ |  |
|  |  |  |  | Output → BV-2770 |  |  |
| fdd_alarms | 5740 | DOM | FC#10 OAT and MAT should be approximately equal entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2770 |  |  |
|  |  |  |  | Output → BV-2771 |  |  |
| fdd_alarms | 5750 | DOB | FC#10 OAT and MAT should be approximately equal exit hysteresis | Delay (sec) → AV-3188 |  |  |
|  |  |  |  | Input → BV-2771 |  |  |
|  |  |  |  | Output → BV-2772 |  |  |
| fdd_alarms | 5760 | DOB | FC#10 OAT and MAT should be approximately equal post-exit timer | Delay (sec) → AV-3189 |  |  |
|  |  |  |  | Input → BV-2772 |  |  |
|  |  |  |  | Output → BV-2773 |  |  |
| fdd_alarms | 5770 | And | FC#10 OAT and MAT should be approximately equal suppressed after exit | Input 1 → BV-2773 |  |  |
|  |  |  |  | Input 2 → BV-2772 | ✓ |  |
|  |  |  |  | Output → BV-2769 |  |  |
| fdd_alarms | — | Output | FC#10 OAT and MAT should be approximately equal (Level 3, logged, unsuppressed) | In → BV-2774 | | |
| fdd_alarms | 5780 | Transfer | FC#10 OAT and MAT should be approximately equal logged | Input → BV-2772 |  |  |
|  |  |  |  | Output → BV-2774 |  |  |
| fdd_alarms | 5790 | And | FC#10 OAT and MAT should be approximately equal announced | Input 1 → BV-2772 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2768 | ✓ |  |
|  |  |  |  | Output → BV-2775 |  |  |
| fdd_alarms | — | Input | FC#10 OAT and MAT should be approximately equal latching (1/0) (Default Value - 0) | Output → BV-2776 | | |
| fdd_alarms | 5800 | And | FC#10 OAT and MAT should be approximately equal acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2775 | ✓ |  |
|  |  |  |  | Output → BV-2777 |  |  |
| fdd_alarms | 5810 | Latch | FC#10 OAT and MAT should be approximately equal latch | SET → BV-2775 |  |  |
|  |  |  |  | RESET → BV-2777 |  |  |
|  |  |  |  | Output → BV-2778 |  |  |
| fdd_alarms | — | Output | FC#10 OAT and MAT should be approximately equal (Level 3) | In → BV-2779 | | |
| fdd_alarms | 5820 | Switch | FC#10 OAT and MAT should be approximately equal output (latching switch) | Control → BV-2776 |  |  |
|  |  |  |  | ON → BV-2778 |  |  |
|  |  |  |  | OFF → BV-2775 |  |  |
|  |  |  |  | Output → BV-2779 |  |  |
| fdd_alarms | 5830 | Within | FC#11 applies in OS == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2780 |  |  |
| fdd_alarms | 5840 | And | FC#11 condition (applicable OS, not suspended) | Input 1 → BV-2632 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2780 |  |  |
|  |  |  |  | Output → BV-2781 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#11 alarm (1 = suppress) (Default Value - 0) | Output → BV-2782 | | |
| fdd_alarms | — | Input | FC#11 OAT too low for mechanical cooling exit hysteresis (Default Value - 5) | Output → AV-3190 | | |
| fdd_alarms | — | Input | FC#11 OAT too low for mechanical cooling post-exit suppression (Default Value - 86400) | Output → AV-3191 | | |
| fdd_alarms | 5850 | And | FC#11 OAT too low for mechanical cooling condition armed | Input 1 → BV-2781 |  |  |
|  |  |  |  | Input 2 → BV-2783 | ✓ |  |
|  |  |  |  | Output → BV-2784 |  |  |
| fdd_alarms | 5860 | DOM | FC#11 OAT too low for mechanical cooling entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2784 |  |  |
|  |  |  |  | Output → BV-2785 |  |  |
| fdd_alarms | 5870 | DOB | FC#11 OAT too low for mechanical cooling exit hysteresis | Delay (sec) → AV-3190 |  |  |
|  |  |  |  | Input → BV-2785 |  |  |
|  |  |  |  | Output → BV-2786 |  |  |
| fdd_alarms | 5880 | DOB | FC#11 OAT too low for mechanical cooling post-exit timer | Delay (sec) → AV-3191 |  |  |
|  |  |  |  | Input → BV-2786 |  |  |
|  |  |  |  | Output → BV-2787 |  |  |
| fdd_alarms | 5890 | And | FC#11 OAT too low for mechanical cooling suppressed after exit | Input 1 → BV-2787 |  |  |
|  |  |  |  | Input 2 → BV-2786 | ✓ |  |
|  |  |  |  | Output → BV-2783 |  |  |
| fdd_alarms | — | Output | FC#11 OAT too low for mechanical cooling (Level 3, logged, unsuppressed) | In → BV-2788 | | |
| fdd_alarms | 5900 | Transfer | FC#11 OAT too low for mechanical cooling logged | Input → BV-2786 |  |  |
|  |  |  |  | Output → BV-2788 |  |  |
| fdd_alarms | 5910 | And | FC#11 OAT too low for mechanical cooling announced | Input 1 → BV-2786 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2782 | ✓ |  |
|  |  |  |  | Output → BV-2789 |  |  |
| fdd_alarms | — | Input | FC#11 OAT too low for mechanical cooling latching (1/0) (Default Value - 0) | Output → BV-2790 | | |
| fdd_alarms | 5920 | And | FC#11 OAT too low for mechanical cooling acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2789 | ✓ |  |
|  |  |  |  | Output → BV-2791 |  |  |
| fdd_alarms | 5930 | Latch | FC#11 OAT too low for mechanical cooling latch | SET → BV-2789 |  |  |
|  |  |  |  | RESET → BV-2791 |  |  |
|  |  |  |  | Output → BV-2792 |  |  |
| fdd_alarms | — | Output | FC#11 OAT too low for mechanical cooling (Level 3) | In → BV-2793 | | |
| fdd_alarms | 5940 | Switch | FC#11 OAT too low for mechanical cooling output (latching switch) | Control → BV-2790 |  |  |
|  |  |  |  | ON → BV-2792 |  |  |
|  |  |  |  | OFF → BV-2789 |  |  |
|  |  |  |  | Output → BV-2793 |  |  |
| fdd_alarms | 5950 | Within | FC#12 applies in OS == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2794 |  |  |
| fdd_alarms | 5960 | Within | FC#12 applies in OS == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2795 |  |  |
| fdd_alarms | 5970 | Within | FC#12 applies in OS == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2796 |  |  |
| fdd_alarms | 5980 | Or | FC#12 applies in OS | Input 1 → BV-2794 |  |  |
|  |  |  |  | Input 2 → BV-2795 |  |  |
|  |  |  |  | Input 3 → BV-2796 |  |  |
|  |  |  |  | Output → BV-2797 |  |  |
| fdd_alarms | 5990 | And | FC#12 condition (applicable OS, not suspended) | Input 1 → BV-2633 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2797 |  |  |
|  |  |  |  | Input 4 → BV-2550 |  |  |
|  |  |  |  | Output → BV-2798 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#12 alarm (1 = suppress) (Default Value - 0) | Output → BV-2799 | | |
| fdd_alarms | 6000 | Or | FC#12 suppressed (operator / hierarchical) | Input 1 → BV-2799 |  |  |
|  |  |  |  | Input 2 → BV-2343 | ✓ |  |
|  |  |  |  | Output → BV-2800 |  |  |
| fdd_alarms | — | Input | FC#12 SAT too high; should be less than MAT exit hysteresis (Default Value - 5) | Output → AV-3192 | | |
| fdd_alarms | — | Input | FC#12 SAT too high; should be less than MAT post-exit suppression (Default Value - 86400) | Output → AV-3193 | | |
| fdd_alarms | 6010 | And | FC#12 SAT too high; should be less than MAT condition armed | Input 1 → BV-2798 |  |  |
|  |  |  |  | Input 2 → BV-2801 | ✓ |  |
|  |  |  |  | Output → BV-2802 |  |  |
| fdd_alarms | 6020 | DOM | FC#12 SAT too high; should be less than MAT entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2802 |  |  |
|  |  |  |  | Output → BV-2803 |  |  |
| fdd_alarms | 6030 | DOB | FC#12 SAT too high; should be less than MAT exit hysteresis | Delay (sec) → AV-3192 |  |  |
|  |  |  |  | Input → BV-2803 |  |  |
|  |  |  |  | Output → BV-2804 |  |  |
| fdd_alarms | 6040 | DOB | FC#12 SAT too high; should be less than MAT post-exit timer | Delay (sec) → AV-3193 |  |  |
|  |  |  |  | Input → BV-2804 |  |  |
|  |  |  |  | Output → BV-2805 |  |  |
| fdd_alarms | 6050 | And | FC#12 SAT too high; should be less than MAT suppressed after exit | Input 1 → BV-2805 |  |  |
|  |  |  |  | Input 2 → BV-2804 | ✓ |  |
|  |  |  |  | Output → BV-2801 |  |  |
| fdd_alarms | — | Output | FC#12 SAT too high; should be less than MAT (Level 3, logged, unsuppressed) | In → BV-2806 | | |
| fdd_alarms | 6060 | Transfer | FC#12 SAT too high; should be less than MAT logged | Input → BV-2804 |  |  |
|  |  |  |  | Output → BV-2806 |  |  |
| fdd_alarms | 6070 | And | FC#12 SAT too high; should be less than MAT announced | Input 1 → BV-2804 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2800 | ✓ |  |
|  |  |  |  | Output → BV-2807 |  |  |
| fdd_alarms | — | Input | FC#12 SAT too high; should be less than MAT latching (1/0) (Default Value - 0) | Output → BV-2808 | | |
| fdd_alarms | 6080 | And | FC#12 SAT too high; should be less than MAT acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2807 | ✓ |  |
|  |  |  |  | Output → BV-2809 |  |  |
| fdd_alarms | 6090 | Latch | FC#12 SAT too high; should be less than MAT latch | SET → BV-2807 |  |  |
|  |  |  |  | RESET → BV-2809 |  |  |
|  |  |  |  | Output → BV-2810 |  |  |
| fdd_alarms | — | Output | FC#12 SAT too high; should be less than MAT (Level 3) | In → BV-2811 | | |
| fdd_alarms | 6100 | Switch | FC#12 SAT too high; should be less than MAT output (latching switch) | Control → BV-2808 |  |  |
|  |  |  |  | ON → BV-2810 |  |  |
|  |  |  |  | OFF → BV-2807 |  |  |
|  |  |  |  | Output → BV-2811 |  |  |
| fdd_alarms | 6110 | Within | FC#13 applies in OS == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2812 |  |  |
| fdd_alarms | 6120 | Within | FC#13 applies in OS == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2813 |  |  |
| fdd_alarms | 6130 | Or | FC#13 applies in OS | Input 1 → BV-2812 |  |  |
|  |  |  |  | Input 2 → BV-2813 |  |  |
|  |  |  |  | Output → BV-2814 |  |  |
| fdd_alarms | 6140 | And | FC#13 condition (applicable OS, not suspended) | Input 1 → BV-2637 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2814 |  |  |
|  |  |  |  | Output → BV-2815 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#13 alarm (1 = suppress) (Default Value - 0) | Output → BV-2816 | | |
| fdd_alarms | 6150 | Or | FC#13 suppressed (operator / hierarchical) | Input 1 → BV-2816 |  |  |
|  |  |  |  | Input 2 → BV-2343 | ✓ |  |
|  |  |  |  | Output → BV-2817 |  |  |
| fdd_alarms | — | Input | FC#13 SAT too high in full cooling exit hysteresis (Default Value - 5) | Output → AV-3194 | | |
| fdd_alarms | — | Input | FC#13 SAT too high in full cooling post-exit suppression (Default Value - 86400) | Output → AV-3195 | | |
| fdd_alarms | 6160 | And | FC#13 SAT too high in full cooling condition armed | Input 1 → BV-2815 |  |  |
|  |  |  |  | Input 2 → BV-2818 | ✓ |  |
|  |  |  |  | Output → BV-2819 |  |  |
| fdd_alarms | 6170 | DOM | FC#13 SAT too high in full cooling entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2819 |  |  |
|  |  |  |  | Output → BV-2820 |  |  |
| fdd_alarms | 6180 | DOB | FC#13 SAT too high in full cooling exit hysteresis | Delay (sec) → AV-3194 |  |  |
|  |  |  |  | Input → BV-2820 |  |  |
|  |  |  |  | Output → BV-2821 |  |  |
| fdd_alarms | 6190 | DOB | FC#13 SAT too high in full cooling post-exit timer | Delay (sec) → AV-3195 |  |  |
|  |  |  |  | Input → BV-2821 |  |  |
|  |  |  |  | Output → BV-2822 |  |  |
| fdd_alarms | 6200 | And | FC#13 SAT too high in full cooling suppressed after exit | Input 1 → BV-2822 |  |  |
|  |  |  |  | Input 2 → BV-2821 | ✓ |  |
|  |  |  |  | Output → BV-2818 |  |  |
| fdd_alarms | — | Output | FC#13 SAT too high in full cooling (Level 3, logged, unsuppressed) | In → BV-2823 | | |
| fdd_alarms | 6210 | Transfer | FC#13 SAT too high in full cooling logged | Input → BV-2821 |  |  |
|  |  |  |  | Output → BV-2823 |  |  |
| fdd_alarms | 6220 | And | FC#13 SAT too high in full cooling announced | Input 1 → BV-2821 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2817 | ✓ |  |
|  |  |  |  | Output → BV-2824 |  |  |
| fdd_alarms | — | Input | FC#13 SAT too high in full cooling latching (1/0) (Default Value - 0) | Output → BV-2825 | | |
| fdd_alarms | 6230 | And | FC#13 SAT too high in full cooling acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2824 | ✓ |  |
|  |  |  |  | Output → BV-2826 |  |  |
| fdd_alarms | 6240 | Latch | FC#13 SAT too high in full cooling latch | SET → BV-2824 |  |  |
|  |  |  |  | RESET → BV-2826 |  |  |
|  |  |  |  | Output → BV-2827 |  |  |
| fdd_alarms | — | Output | FC#13 SAT too high in full cooling (Level 3) | In → BV-2828 | | |
| fdd_alarms | 6250 | Switch | FC#13 SAT too high in full cooling output (latching switch) | Control → BV-2825 |  |  |
|  |  |  |  | ON → BV-2827 |  |  |
|  |  |  |  | OFF → BV-2824 |  |  |
|  |  |  |  | Output → BV-2828 |  |  |
| fdd_alarms | 6260 | Within | FC#14 applies in OS == 1 | High Limit → 1 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → BV-2829 |  |  |
| fdd_alarms | 6270 | Within | FC#14 applies in OS == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2830 |  |  |
| fdd_alarms | 6280 | Or | FC#14 applies in OS | Input 1 → BV-2829 |  |  |
|  |  |  |  | Input 2 → BV-2830 |  |  |
|  |  |  |  | Output → BV-2831 |  |  |
| fdd_alarms | 6290 | And | FC#14 condition (applicable OS, not suspended) | Input 1 → BV-2638 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2831 |  |  |
|  |  |  |  | Output → BV-2832 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#14 alarm (1 = suppress) (Default Value - 0) | Output → BV-2833 | | |
| fdd_alarms | — | Input | FC#14 Temperature drop across inactive cooling coil exit hysteresis (Default Value - 5) | Output → AV-3196 | | |
| fdd_alarms | — | Input | FC#14 Temperature drop across inactive cooling coil post-exit suppression (Default Value - 86400) | Output → AV-3197 | | |
| fdd_alarms | 6300 | And | FC#14 Temperature drop across inactive cooling coil condition armed | Input 1 → BV-2832 |  |  |
|  |  |  |  | Input 2 → BV-2834 | ✓ |  |
|  |  |  |  | Output → BV-2835 |  |  |
| fdd_alarms | 6310 | DOM | FC#14 Temperature drop across inactive cooling coil entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2835 |  |  |
|  |  |  |  | Output → BV-2836 |  |  |
| fdd_alarms | 6320 | DOB | FC#14 Temperature drop across inactive cooling coil exit hysteresis | Delay (sec) → AV-3196 |  |  |
|  |  |  |  | Input → BV-2836 |  |  |
|  |  |  |  | Output → BV-2837 |  |  |
| fdd_alarms | 6330 | DOB | FC#14 Temperature drop across inactive cooling coil post-exit timer | Delay (sec) → AV-3197 |  |  |
|  |  |  |  | Input → BV-2837 |  |  |
|  |  |  |  | Output → BV-2838 |  |  |
| fdd_alarms | 6340 | And | FC#14 Temperature drop across inactive cooling coil suppressed after exit | Input 1 → BV-2838 |  |  |
|  |  |  |  | Input 2 → BV-2837 | ✓ |  |
|  |  |  |  | Output → BV-2834 |  |  |
| fdd_alarms | — | Output | FC#14 Temperature drop across inactive cooling coil (Level 3, logged, unsuppressed) | In → BV-2839 | | |
| fdd_alarms | 6350 | Transfer | FC#14 Temperature drop across inactive cooling coil logged | Input → BV-2837 |  |  |
|  |  |  |  | Output → BV-2839 |  |  |
| fdd_alarms | 6360 | And | FC#14 Temperature drop across inactive cooling coil announced | Input 1 → BV-2837 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2833 | ✓ |  |
|  |  |  |  | Output → BV-2840 |  |  |
| fdd_alarms | — | Input | FC#14 Temperature drop across inactive cooling coil latching (1/0) (Default Value - 0) | Output → BV-2841 | | |
| fdd_alarms | 6370 | And | FC#14 Temperature drop across inactive cooling coil acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2840 | ✓ |  |
|  |  |  |  | Output → BV-2842 |  |  |
| fdd_alarms | 6380 | Latch | FC#14 Temperature drop across inactive cooling coil latch | SET → BV-2840 |  |  |
|  |  |  |  | RESET → BV-2842 |  |  |
|  |  |  |  | Output → BV-2843 |  |  |
| fdd_alarms | — | Output | FC#14 Temperature drop across inactive cooling coil (Level 3) | In → BV-2844 | | |
| fdd_alarms | 6390 | Switch | FC#14 Temperature drop across inactive cooling coil output (latching switch) | Control → BV-2841 |  |  |
|  |  |  |  | ON → BV-2843 |  |  |
|  |  |  |  | OFF → BV-2840 |  |  |
|  |  |  |  | Output → BV-2844 |  |  |
| fdd_alarms | 6400 | Within | FC#15 applies in OS == 2 | High Limit → 2 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 2 |  |  |
|  |  |  |  | Output → BV-2845 |  |  |
| fdd_alarms | 6410 | Within | FC#15 applies in OS == 3 | High Limit → 3 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 3 |  |  |
|  |  |  |  | Output → BV-2846 |  |  |
| fdd_alarms | 6420 | Within | FC#15 applies in OS == 4 | High Limit → 4 |  |  |
|  |  |  |  | Input → AV-2928 |  |  |
|  |  |  |  | Low Limit → 4 |  |  |
|  |  |  |  | Output → BV-2847 |  |  |
| fdd_alarms | 6430 | Or | FC#15 applies in OS | Input 1 → BV-2845 |  |  |
|  |  |  |  | Input 2 → BV-2846 |  |  |
|  |  |  |  | Input 3 → BV-2847 |  |  |
|  |  |  |  | Output → BV-2848 |  |  |
| fdd_alarms | 6440 | And | FC#15 condition (applicable OS, not suspended) | Input 1 → BV-2639 |  |  |
|  |  |  |  | Input 2 → BV-2605 | ✓ |  |
|  |  |  |  | Input 3 → BV-2848 |  |  |
|  |  |  |  | Output → BV-2849 |  |  |
| fdd_alarms | — | Input | Operator suppresses FC#15 alarm (1 = suppress) (Default Value - 0) | Output → BV-2850 | | |
| fdd_alarms | — | Input | FC#15 Temperature rise across inactive heating coil exit hysteresis (Default Value - 5) | Output → AV-3198 | | |
| fdd_alarms | — | Input | FC#15 Temperature rise across inactive heating coil post-exit suppression (Default Value - 86400) | Output → AV-3199 | | |
| fdd_alarms | 6450 | And | FC#15 Temperature rise across inactive heating coil condition armed | Input 1 → BV-2849 |  |  |
|  |  |  |  | Input 2 → BV-2851 | ✓ |  |
|  |  |  |  | Output → BV-2852 |  |  |
| fdd_alarms | 6460 | DOM | FC#15 Temperature rise across inactive heating coil entry delay | Delay (sec) → AV-3006 |  |  |
|  |  |  |  | Input → BV-2852 |  |  |
|  |  |  |  | Output → BV-2853 |  |  |
| fdd_alarms | 6470 | DOB | FC#15 Temperature rise across inactive heating coil exit hysteresis | Delay (sec) → AV-3198 |  |  |
|  |  |  |  | Input → BV-2853 |  |  |
|  |  |  |  | Output → BV-2854 |  |  |
| fdd_alarms | 6480 | DOB | FC#15 Temperature rise across inactive heating coil post-exit timer | Delay (sec) → AV-3199 |  |  |
|  |  |  |  | Input → BV-2854 |  |  |
|  |  |  |  | Output → BV-2855 |  |  |
| fdd_alarms | 6490 | And | FC#15 Temperature rise across inactive heating coil suppressed after exit | Input 1 → BV-2855 |  |  |
|  |  |  |  | Input 2 → BV-2854 | ✓ |  |
|  |  |  |  | Output → BV-2851 |  |  |
| fdd_alarms | — | Output | FC#15 Temperature rise across inactive heating coil (Level 3, logged, unsuppressed) | In → BV-2856 | | |
| fdd_alarms | 6500 | Transfer | FC#15 Temperature rise across inactive heating coil logged | Input → BV-2854 |  |  |
|  |  |  |  | Output → BV-2856 |  |  |
| fdd_alarms | 6510 | And | FC#15 Temperature rise across inactive heating coil announced | Input 1 → BV-2854 |  |  |
|  |  |  |  | Input 2 → BV-2341 | ✓ |  |
|  |  |  |  | Input 3 → BV-2850 | ✓ |  |
|  |  |  |  | Output → BV-2857 |  |  |
| fdd_alarms | — | Input | FC#15 Temperature rise across inactive heating coil latching (1/0) (Default Value - 0) | Output → BV-2858 | | |
| fdd_alarms | 6520 | And | FC#15 Temperature rise across inactive heating coil acknowledged and cleared | Input 1 → BV-2340 |  |  |
|  |  |  |  | Input 2 → BV-2857 | ✓ |  |
|  |  |  |  | Output → BV-2859 |  |  |
| fdd_alarms | 6530 | Latch | FC#15 Temperature rise across inactive heating coil latch | SET → BV-2857 |  |  |
|  |  |  |  | RESET → BV-2859 |  |  |
|  |  |  |  | Output → BV-2860 |  |  |
| fdd_alarms | — | Output | FC#15 Temperature rise across inactive heating coil (Level 3) | In → BV-2861 | | |
| fdd_alarms | 6540 | Switch | FC#15 Temperature rise across inactive heating coil output (latching switch) | Control → BV-2858 |  |  |
|  |  |  |  | ON → BV-2860 |  |  |
|  |  |  |  | OFF → BV-2857 |  |  |
|  |  |  |  | Output → BV-2861 |  |  |
| fdd_alarms | — | Output | Any AFDD fault alarm active | In → BV-2339 | | |
| fdd_alarms | 6550 | Or | any AFDD fault alarm | Input 1 → BV-2652 |  |  |
|  |  |  |  | Input 2 → BV-2665 |  |  |
|  |  |  |  | Input 3 → BV-2678 |  |  |
|  |  |  |  | Input 4 → BV-2691 |  |  |
|  |  |  |  | Input 5 → BV-2706 |  |  |
|  |  |  |  | Input 6 → BV-2722 |  |  |
|  |  |  |  | Input 7 → BV-2737 |  |  |
|  |  |  |  | Input 8 → BV-2751 |  |  |
|  |  |  |  | Input 9 → BV-2765 |  |  |
|  |  |  |  | Input 10 → BV-2779 |  |  |
|  |  |  |  | Input 11 → BV-2793 |  |  |
|  |  |  |  | Input 12 → BV-2811 |  |  |
|  |  |  |  | Input 13 → BV-2828 |  |  |
|  |  |  |  | Input 14 → BV-2844 |  |  |
|  |  |  |  | Input 15 → BV-2861 |  |  |
|  |  |  |  | Output → BV-2339 |  |  |
| fdd_alarms | 6560 | Transfer | store previous zone group mode (LAST) | Input → AV-430 |  |  |
|  |  |  |  | Output → AV-2998 |  |  |
| fdd_alarms | 6570 | Transfer | store previous zone group mode (LAST) | Input → AV-431 |  |  |
|  |  |  |  | Output → AV-2999 |  |  |
| fdd_alarms | 6580 | Transfer | store previous zone group mode (LAST) | Input → AV-432 |  |  |
|  |  |  |  | Output → AV-3000 |  |  |
| fdd_alarms | 6590 | Transfer | store previous zone group mode (LAST) | Input → AV-433 |  |  |
|  |  |  |  | Output → AV-3001 |  |  |

## 4. Expected Live-Mode results (test script)

The offline tests (python3 tests/test_ahu_b.py) assert the following against a reference model written from the standard; repeat the same forced values (priority 8) on the bench before publishing.

| Step | Force / run | Expect |
|---|---|---|
| 1 | tests/test_ahu_b.py::test_afdd_* | operating states, 260 random scenarios against Table 5.16.14.8, boundaries, FC#4 window, delays, suppression |

## 5. Open items / UNCONFIRMED behaviour to check before publish

- The possible-diagnosis lists of Table 5.16.14.8 are documented here, not carried in the alarm text (BACnet description only).
- Which FCs are high/low temperature alarms for 5.1.19.5 is an interpretation.
- Comparator behaviour at exact equality, DOM/DOB units (seconds), Runtime output (hours), and PID parking of the integral at STUP when Ki = 0 are the plugin block library's UNCONFIRMED items; strict comparisons in this area use a stateless Within + Transfer pair instead of the Comparator.
- Nothing in this area has been imported into or tested on a controller.
