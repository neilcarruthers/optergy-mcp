# g36_vfd_min_speed  - VFD minimum speed supervision and deceleration limit
Target: Enterprise/Proton PT (plugin generator, P864 file format)   Tool: PT   Device instance(s): one per zone group / per equipment group as noted
Source SOO: ASHRAE Guideline 36-2021 5.1.13.1-5.1.13.2 (p.43-44), 5.1.15.4.b.1 (p.49), 3.2.1.2 (p.12)   Prepared: 2026-10-25   Status: DRAFT - offline only, nothing published, not imported, not run on a controller
Program file: tools/prog_general.py (`g36_vfd_min_speed`), 35 logic blocks, validator errors 0, warnings 7 (7 are intentional one-scan-lag self-feedback reads, CONVENTIONS section 5)

Software minimum speed point, hourly comparison with the drive's active minimum, write-back request and Level 4 alarm, and the 1 Hz/s deceleration limiter.

## 0. Logic steps with clause numbers

| Clause | Logic step |
|---|---|
| 3.2.1.2/5.1.13.2 | The minimum speed lives in one software point (`sw_min`, TAB-determined). |
| 5.1.13.2 | Every 60 min the drive's value is compared (0.1 % tolerance); on mismatch: write-back trigger (one scan), value = software point, Level 4 alarm. |
| 5.1.15.4.b.1 | Speed command may fall at most 1 Hz/s of a 60 Hz drive; increases pass at once. |

## 1. Point schedule

Instance numbers come from the offline registry (`prog_general.build_general(av_base, bv_base)`, default AV/BV 100 upward); the KEY of a shared point (interfaces/general.md) is the cross-area contract, instance numbers are mapped at integration. Parameter defaults are the standard's values with the printed-page citation in section 0 unless the note says DESIGNER VALUE or LIBRARY CHOICE. Every AV/BV must be created before Publish.

| Point | Role | Name | Units | Default | Notes |
|---|---|---|---|---|---|
| AV-601 | IN | Drive active minimum speed (network read) | % | 20 |  |
| AV-613 | IN | Speed command from the sequence | % | 0 |  |
| BV-845 | IN | Equipment in maintenance mode (5.1.12.2.a) |  | 0 |  |
| BV-846 | IN | Acknowledge alarm [vm] |  | 0 |  |
| AV-600 | PAR | Minimum speed (software point) (Default Value - 20 %) | % | 20 |  |
| AV-602 | PAR | VFD minimum speed read period (Default Value - 60 min) | min | 60 |  |
| AV-603 | PAR | VFD minimum speed mismatch tolerance (Default Value - 0.1 %) | % | 0.1 |  |
| AV-608 | PAR | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [vm] (Default Value - 4) |  | 4 |  |
| AV-609 | PAR | Alarm entry delay [vm] (Default Value - 0 s) | s | 0 |  |
| AV-610 | PAR | Alarm exit hysteresis time [vm] (Default Value - 5 s) | s | 5 |  |
| AV-611 | PAR | Alarm post-exit suppression period [vm] (Default Value - 10080 min) | min | 10080 |  |
| AV-614 | PAR | Deceleration rate limit (Default Value - 1.0 Hz/s) | Hz/s | 1.0 |  |
| AV-615 | PAR | Drive maximum speed (100 %) (Default Value - 60.0 Hz) | Hz | 60.0 |  |
| AV-616 | PAR | Deceleration limiter update interval (Default Value - 1.0 s) | s | 1.0 |  |
| BV-847 | PAR | Alarm latching (1 = needs acknowledgment) [vm] (Default Value - 0) |  | 0 |  |
| AV-607 | OUT | Minimum speed to write back to the drive | % |  |  |
| AV-625 | OUT | Speed command to the drive (deceleration limited) | % |  |  |
| BV-844 | OUT | Write-back trigger (1 scan per mismatch read) |  |  |  |
| BV-860 | OUT | VFD minimum speed changed at drive alarm (announced) |  |  |  |
| BV-861 | OUT | VFD minimum speed changed at drive alarm (logged, including suppressed) |  |  |  |
| AV-604 | scratch | vm_-eps |  |  |  |
| AV-605 | scratch | vm_min->s |  |  |  |
| AV-606 | scratch | vm_drive - software |  |  |  |
| AV-612 | scratch | vm_post-exit period s |  |  |  |
| AV-617 | scratch | dc_limited speed command | % |  |  |
| AV-618 | scratch | dc_Hz/s x 100 |  |  |  |
| AV-619 | scratch | dc_max Hz >= 1 |  |  |  |
| AV-620 | scratch | dc_%/s |  |  |  |
| AV-621 | scratch | dc_max decrease per tick |  |  |  |
| AV-622 | scratch | dc_hold or rise |  |  |  |
| AV-623 | scratch | dc_out - step |  |  |  |
| AV-624 | scratch | dc_fall by one step |  |  |  |
| BV-840 | scratch | vm_read period tick |  |  |  |
| BV-841 | scratch | vm_not tick |  |  |  |
| BV-842 | scratch | vm_within tolerance |  |  |  |
| BV-843 | scratch | vm_mismatch at read |  |  |  |
| BV-848 | scratch | vm_alarm state (self feedback) |  |  |  |
| BV-849 | scratch | vm_post-exit suppression timer |  |  |  |
| BV-850 | scratch | vm_in post-exit suppression |  |  |  |
| BV-851 | scratch | vm_condition gated |  |  |  |
| BV-852 | scratch | vm_entry delay |  |  |  |
| BV-853 | scratch | vm_exit hysteresis |  |  |  |
| BV-854 | scratch | vm_acknowledged while active (self feedback) |  |  |  |
| BV-855 | scratch | vm_ack now or earlier |  |  |  |
| BV-856 | scratch | vm_acknowledged and cleared |  |  |  |
| BV-857 | scratch | vm_latched alarm |  |  |  |
| BV-858 | scratch | vm_ack while active |  |  |  |
| BV-859 | scratch | vm_alarm announced |  |  |  |
| BV-862 | scratch | dc_limiter tick |  |  |  |
| BV-863 | scratch | dc_not tick |  |  |  |

## 2. Pages

| Page | Seq band | Blocks |
|---|---|---|
| main | 10-350 | 35 |

## 3. Block table (spec-template format; one row per pin)

| Page | Seq | Block | Label | Pin → Parameter | Negate | Notes |
|---|---|---|---|---|---|---|
| main | — | Input | Minimum speed (software point) (Default Value - 20) | Output → AV-600 | | |
| main | — | Input | Drive active minimum speed (network read) | Output → AV-601 | | |
| main | — | Input | VFD minimum speed read period (Default Value - 60) | Output → AV-602 | | |
| main | — | Input | VFD minimum speed mismatch tolerance (Default Value - 0.1) | Output → AV-603 | | |
| main | 10 | Multiplication | vm_-eps | Input → AV-603 |  |  |
|  |  |  |  | Multiplier → -1 |  |  |
|  |  |  |  | Output → AV-604 |  |  |
| main | 20 | Transfer | vm_not tick | Input → BV-840 | ✓ |  |
|  |  |  |  | Output → BV-841 |  |  |
| main | 30 | Multiplication | vm_min->s | Input → AV-602 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-605 |  |  |
| main | 40 | DOM | vm_period timer | Delay (sec) → AV-605 |  |  |
|  |  |  |  | Input → BV-841 |  |  |
|  |  |  |  | Output → BV-840 |  |  |
| main | 50 | Subtraction | vm_drive - software | Input 1 → AV-601 |  |  |
|  |  |  |  | Input 2 → AV-600 |  |  |
|  |  |  |  | Output → AV-606 |  |  |
| main | 60 | Within | vm_within tolerance | High Limit → AV-603 |  |  |
|  |  |  |  | Input → AV-606 |  |  |
|  |  |  |  | Low Limit → AV-604 |  |  |
|  |  |  |  | Output → BV-842 |  |  |
| main | 70 | And | vm_mismatch at read | Input 1 → BV-840 |  |  |
|  |  |  |  | Input 2 → BV-842 | ✓ |  |
|  |  |  |  | Output → BV-843 |  |  |
| main | — | Output | Minimum speed to write back to the drive | In → AV-607 | | |
| main | 80 | Transfer | write value | Input → AV-600 |  |  |
|  |  |  |  | Output → AV-607 |  |  |
| main | — | Output | Write-back trigger (1 scan per mismatch read) | In → BV-844 | | |
| main | 90 | Transfer | write trigger | Input → BV-843 |  |  |
|  |  |  |  | Output → BV-844 |  |  |
| main | — | Input | Equipment in maintenance mode (5.1.12.2.a) | Output → BV-845 | | |
| main | — | Input | Acknowledge alarm [vm] | Output → BV-846 | | |
| main | — | Input | Alarm level (1 life safety,2 critical,3 urgent,4 normal) [vm] (Default Value - 4) | Output → AV-608 | | |
| main | — | Input | Alarm entry delay [vm] (Default Value - 0) | Output → AV-609 | | |
| main | — | Input | Alarm exit hysteresis time [vm] (Default Value - 5) | Output → AV-610 | | |
| main | — | Input | Alarm latching (1 = needs acknowledgment) [vm] (Default Value - 0) | Output → BV-847 | | |
| main | — | Input | Alarm post-exit suppression period [vm] (Default Value - 10080) | Output → AV-611 | | |
| main | 100 | Multiplication | vm_post-exit period s | Input → AV-611 |  |  |
|  |  |  |  | Multiplier → 60 |  |  |
|  |  |  |  | Output → AV-612 |  |  |
| main | 110 | DOB | vm_post-exit suppression timer | Delay (sec) → AV-612 |  |  |
|  |  |  |  | Input → BV-848 |  |  |
|  |  |  |  | Output → BV-849 |  |  |
| main | 120 | And | vm_in post-exit suppression | Input 1 → BV-849 |  |  |
|  |  |  |  | Input 2 → BV-848 | ✓ |  |
|  |  |  |  | Output → BV-850 |  |  |
| main | 130 | And | vm_condition gated | Input 1 → BV-843 |  |  |
|  |  |  |  | Input 2 → BV-850 | ✓ |  |
|  |  |  |  | Output → BV-851 |  |  |
| main | 140 | DOM | vm_entry delay | Delay (sec) → AV-609 |  |  |
|  |  |  |  | Input → BV-851 |  |  |
|  |  |  |  | Output → BV-852 |  |  |
| main | 150 | DOB | vm_exit hysteresis | Delay (sec) → AV-610 |  |  |
|  |  |  |  | Input → BV-852 |  |  |
|  |  |  |  | Output → BV-853 |  |  |
| main | 160 | Or | vm_ack now or earlier | Input 1 → BV-846 |  |  |
|  |  |  |  | Input 2 → BV-854 |  |  |
|  |  |  |  | Output → BV-855 |  |  |
| main | 170 | And | vm_acknowledged and cleared | Input 1 → BV-855 |  |  |
|  |  |  |  | Input 2 → BV-853 | ✓ |  |
|  |  |  |  | Output → BV-856 |  |  |
| main | 180 | Latch | vm_latched alarm | SET → BV-853 |  |  |
|  |  |  |  | RESET → BV-856 |  |  |
|  |  |  |  | Output → BV-857 |  |  |
| main | 190 | And | vm_ack while active | Input 1 → BV-846 |  |  |
|  |  |  |  | Input 2 → BV-853 |  |  |
|  |  |  |  | Output → BV-858 |  |  |
| main | 200 | Latch | vm_ack memory | SET → BV-858 |  |  |
|  |  |  |  | RESET → BV-857 | ✓ |  |
|  |  |  |  | Output → BV-854 |  |  |
| main | 210 | Switch | vm_alarm logged state | Control → BV-847 |  |  |
|  |  |  |  | ON → BV-857 |  |  |
|  |  |  |  | OFF → BV-853 |  |  |
|  |  |  |  | Output → BV-848 |  |  |
| main | 220 | And | vm_alarm announced | Input 1 → BV-848 |  |  |
|  |  |  |  | Input 2 → BV-845 | ✓ |  |
|  |  |  |  | Output → BV-859 |  |  |
| main | — | Output | VFD minimum speed changed at drive alarm (announced) | In → BV-860 | | |
| main | 230 | Transfer | vm_announced out | Input → BV-859 |  |  |
|  |  |  |  | Output → BV-860 |  |  |
| main | — | Output | VFD minimum speed changed at drive alarm (logged, including suppressed) | In → BV-861 | | |
| main | 240 | Transfer | vm_logged out | Input → BV-848 |  |  |
|  |  |  |  | Output → BV-861 |  |  |
| main | — | Input | Speed command from the sequence | Output → AV-613 | | |
| main | — | Input | Deceleration rate limit (Default Value - 1.0) | Output → AV-614 | | |
| main | — | Input | Drive maximum speed (100 %) (Default Value - 60.0) | Output → AV-615 | | |
| main | — | Input | Deceleration limiter update interval (Default Value - 1.0) | Output → AV-616 | | |
| main | 250 | Transfer | dc_not tick | Input → BV-862 | ✓ |  |
|  |  |  |  | Output → BV-863 |  |  |
| main | 260 | DOM | dc_tick timer | Delay (sec) → AV-616 |  |  |
|  |  |  |  | Input → BV-863 |  |  |
|  |  |  |  | Output → BV-862 |  |  |
| main | 270 | Multiplication | dc_Hz/s x 100 | Input → AV-614 |  |  |
|  |  |  |  | Multiplier → 100 |  |  |
|  |  |  |  | Output → AV-618 |  |  |
| main | 280 | HLL | dc_max Hz >= 1 | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-615 |  |  |
|  |  |  |  | Low Limit → 1 |  |  |
|  |  |  |  | Output → AV-619 |  |  |
| main | 290 | Division | dc_%/s | Input → AV-618 |  |  |
|  |  |  |  | Divisor → AV-619 |  |  |
|  |  |  |  | Output → AV-620 |  |  |
| main | 300 | Multiplication | dc_max decrease per tick | Input → AV-620 |  |  |
|  |  |  |  | Multiplier → AV-616 |  |  |
|  |  |  |  | Output → AV-621 |  |  |
| main | 310 | HLL | dc_hold or rise | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-613 |  |  |
|  |  |  |  | Low Limit → AV-617 |  |  |
|  |  |  |  | Output → AV-622 |  |  |
| main | 320 | Subtraction | dc_out - step | Input 1 → AV-617 |  |  |
|  |  |  |  | Input 2 → AV-621 |  |  |
|  |  |  |  | Output → AV-623 |  |  |
| main | 330 | HLL | dc_fall by one step | High Limit → 9999 |  |  |
|  |  |  |  | Input → AV-613 |  |  |
|  |  |  |  | Low Limit → AV-623 |  |  |
|  |  |  |  | Output → AV-624 |  |  |
| main | 340 | Switch | dc_speed command (5.1.15.4.b.1) | Control → BV-862 |  |  |
|  |  |  |  | ON → AV-624 |  |  |
|  |  |  |  | OFF → AV-622 |  |  |
|  |  |  |  | Output → AV-617 |  |  |
| main | — | Output | Speed command to the drive (deceleration limited) | In → AV-625 | | |
| main | 350 | Transfer | speed out | Input → AV-617 |  |  |
|  |  |  |  | Output → AV-625 |  |  |

## 4. Expected Live-Mode / unit-test results

| Step | Force / condition | Expect |
|---|---|---|
| 1 | drive_min 15 vs 20 | write_trig pulse at the next hourly read, write_val 20, vm_alm = 1 |
| 2 | speed_cmd 100 -> 0 | falls at <= 1.67 %/s |

Offline check: `python3 tests/test_general.py` runs this program through `tools/ddcsim.py` and compares with `tests/general_ref.py` (a plain-Python model written from the standard's text).

## 5. Open items / UNCONFIRMED behaviour

- 1. The write-back to the drive is a gated transfer to a network point; no gated-transfer block in the generator catalogue: the trigger and value are outputs for a hand-made transfer.
- 2. 5.1.13.1 (0 % = 0 Hz, 100 % = drive maximum) is a drive/AO configuration item for commissioning.
- Block behaviour relied on and UNCONFIRMED in the plugin block library: DOM/DOB with delay 0 and very long delays, Within inclusive bounds, Runtime across power cycles, timer basis (wall time vs scans).
- Do NOT Publish / Send to Controller / Activate DDC without explicit approval naming the device.
