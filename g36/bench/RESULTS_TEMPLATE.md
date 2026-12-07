# Results sheet - Guideline 36 live probes

Operator: ____________   Date: ________   Proton / firmware: ____________   Backup file name: ______________________
Fill one row per step: wall-clock time of the reading (hh:mm:ss), observed values, verdict (OK = matches model, DIFF = unconfirmed reading differs - record, BAD = a reading without the unconfirmed flag differs - STOP and report, REC = record only, SKIP).
**Bold** readings are the live measurements of an UNCONFIRMED behaviour. Writes are made left to right, the wait counts from the LAST write.

## cmp - g36t_cmp: Comparator at exact equality and at the TDB / RDB edges

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| cmp.01 | plus=5; minus=10; tdb=0; rdb=0 - start state: Plus below Minus -> FALSE | 3 | q 0 | | | | |
| cmp.02 | plus=10 - U01 equality turn-on boundary | 3 | **q 0 [U01]** | | | | |
| cmp.03 | plus=10.5 - clearly above: TRUE | 3 | q 1 | | | | |
| cmp.04 | plus=10 - U01 equality turn-off boundary | 3 | **q 1 [U01]** | | | | |
| cmp.05 | plus=9.5 - clearly below: FALSE | 3 | q 0 | | | | |
| cmp.06 | tdb=1; plus=11 - U01 TDB edge | 3 | **q 0 [U01]** | | | | |
| cmp.07 | plus=11.5 - above Minus+TDB: TRUE | 3 | q 1 | | | | |
| cmp.08 | rdb=1; plus=9 - U01 RDB edge | 3 | **q 1 [U01]** | | | | |
| cmp.09 | plus=8.5 - below Minus-RDB: FALSE | 3 | q 0 | | | | |
| cmp.10 | plus=10.5 - hysteresis hold (FALSE side) | 3 | q 0 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## within - g36t_within: Within inclusivity, Low > High and the library's > / == idioms

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| within.01 | hi=10; lo=5; x=7 - inside | 3 | w 1; gt 0; eq5 0 | | | | |
| within.02 | x=5 - U02 equals Low | 2 | **w 1 [U02]**; eq5 1 | | | | |
| within.03 | x=10 - U02 equals High | 2 | **w 1 [U02]**; **gt 0 [U02]** | | | | |
| within.04 | x=10.001 - just above High | 2 | w 0; gt 1 | | | | |
| within.05 | x=4.999 - just below Low | 2 | w 0; eq5 1 | | | | |
| within.06 | hi=3; lo=8; x=5 - U02 Low > High, x between | 2 | **w 0 [U02]** | | | | |
| within.07 | x=3 - U02 Low > High, x == High | 2 | **w 0 [U02]** | | | | |
| within.08 | hi=5; lo=5; x=5 - U02 High == Low == x | 2 | **w 1 [U02]** | | | | |
| within.09 | x=5.2 - High == Low, x off by 0.2: FALSE | 2 | w 0 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## delay - g36t_delay: Delay on Make / Break units, restart/retrigger and zero delay

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| delay.01 | in=0; dly=10 - idle | 2 | dom 0; dob 0 | | | | |
| delay.02 | in=1 - U03 DOM not yet / DOB immediate | 4 | **dom 0 [U03]**; **dob 1 [U03]** | | | | |
| delay.03 | - - U03 DOM expired at ~10 s | 11 | **dom 1 [U03]**; dob 1 | | | | |
| delay.04 | in=0 - U03 DOM immediate drop / DOB holding | 4 | **dom 0 [U03]**; **dob 1 [U03]** | | | | |
| delay.05 | - - U03 DOB expired at ~10 s | 11 | **dob 0 [U03]** | | | | |
| delay.06 | in=1 - restart test: first high period, 6 s | 6 | dom 0; dob 1 | | | | |
| delay.07 | in=0 - input drops for 2 s before DOM expired | 2 | dom 0; dob 1 | | | | |
| delay.08 | in=1 - U03 DOM restart + DOB retrigger | 6 | **dom 0 [U03]**; **dob 1 [U03]** | | | | |
| delay.09 | - - U03 DOM expires after restart | 9 | **dom 1 [U03]** | | | | |
| delay.10 | in=0 - DOB break, 6 s | 6 | dob 1 | | | | |
| delay.11 | in=1 - input returns before DOB expired | 2 | dob 1 | | | | |
| delay.12 | in=0 - U03 DOB retrigger restarts | 6 | **dob 1 [U03]** | | | | |
| delay.13 | - - U03 DOB expires again | 9 | **dob 0 [U03]** | | | | |
| delay.14 | dly=0; in=0 - zero delay, idle | 2 | dom 0; dob 0 | | | | |
| delay.15 | in=1 - U03 zero delay DOM | 2 | **dom 1 [U03]**; dob 1 | | | | |
| delay.16 | in=0 - U03 zero delay DOB | 2 | dom 0; **dob 0 [U03]** | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## dlong - g36t_dlong: Delay blocks with 16-bit/32-bit wrap values, 24 h and 7 d (plus optional soak)

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| dlong.01 | in=0; soak_in=0; dly=604800 - idle | 3 | dom_cut 0; dom1 0; dob1 record (model 0) | | | | |
| dlong.02 | in=1 - U04 five long DOM values, no early fire after 12 s; DOB all TRUE | 12 | **dom1 0 [U04]**; **dom2 0 [U04]**; **dom3 0 [U04]**; **dom4 0 [U04]**; **dom5 0 [U04]**; **dob1 1 [U04]**; **dob2 1 [U04]**; **dob3 1 [U04]**; **dob4 1 [U04]**; **dob5 1 [U04]**; **dom_cut 0 [U04]** | | | | |
| dlong.03 | dly=5 - U04 lower the delay while timing | 3 | **dom_cut 1 [U04]** | | | | |
| dlong.04 | in=0 - U04 five long DOB values: still holding 12 s after the fall | 12 | **dob1 1 [U04]**; **dob2 1 [U04]**; **dob3 1 [U04]**; **dob4 1 [U04]**; **dob5 1 [U04]**; dom_cut 0 | | | | |
| dlong.05 | dly=604800 - restore | 1 | - | | | | |
| dlong.06 | soak_in=1 - OPTIONAL SOAK start (leave running) | 5 | **soak24 0 [U04]**; **soak7 0 [U04]**; soak_clk_s record (model 5) | | | | |
| dlong.07 | - - OPTIONAL SOAK +24 h 5 min | deferred 24 h | **soak24 1 [U04]**; **soak7 0 [U04]**; soak_clk_s delta vs dlong.06: 86700 +-900 | | | | |
| dlong.08 | - - OPTIONAL SOAK +7 d 5 min | deferred 7 d | **soak24 1 [U04]**; **soak7 1 [U04]** | | | | |
| dlong.09 | soak_in=0 - OPTIONAL SOAK end: set soak_in = 0 (releases the timers) | 0 | - | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## restr - g36t_restr: Restrictor: units (per second vs per cycle), reset behaviour, start value

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| restr.01 | x=50; rst=0; up=2; dn=2 - U05 output while Reset FALSE | 3 | **y 0 [U05]** | | | | |
| restr.02 | rst=1 - U05 ramp up 5 s | 5 | **y 10 +-4 [U05]** | | | | |
| restr.03 | - - U05 ramp up 10 s | 5 | **y 20 +-7 [U05]** | | | | |
| restr.04 | - - U05 ramp up 20 s | 10 | **y 40 +-10 [U05]** | | | | |
| restr.05 | x=0 - U05 ramp down 5 s | 5 | **y 30 +-10 [U05]** | | | | |
| restr.06 | - - U05 reaches the input and stops | 20 | **y 0 [U05]** | | | | |
| restr.07 | x=30; up=5 - U05 rate change picked up | 2 | **y 12 +-10 [U05]** | | | | |
| restr.08 | - - reaches 30 | 10 | **y 30 [U05]** | | | | |
| restr.09 | rst=0 - U05 reset FALSE clears output | 2 | **y 0 [U05]** | | | | |
| restr.10 | up=2; rst=1 - U05 restart from 0 | 3 | **y 6 +-5 [U05]** | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## pid - g36t_pid: PID: Ki = 0 parks the integral at STUP, swapped-pin idiom, Ki/min, I max, clamping

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| pid.01 | kp=5; ki=6; meas=20; req=22; stup=0; en=0 - U06 P-only, swapped vs direct | 3 | **lib 60 +-0.5 [U06]**; **dir 40 +-0.5 [U06]**; **pct 20 +-0.5 [U06]** | | | | |
| pid.02 | stup=10 - U06 STUP parking with Ki = 0 | 3 | **lib 70 +-0.5 [U06]**; **dir 50 +-0.5 [U06]** | | | | |
| pid.03 | stup=0 - STUP back to 0 | 3 | **lib 60 +-0.5 [U06]** | | | | |
| pid.04 | en=1 - U06 integral rate | 10 | **lib 62 +-0.7 [U06]**; **dir 38 +-0.7 [U06]** | | | | |
| pid.05 | - - U06 integral rate (20 s) | 10 | **lib 64 +-0.9 [U06]**; **dir 36 +-0.9 [U06]** | | | | |
| pid.06 | en=0 - U06 Ki = 0 resets I to STUP | 3 | **lib 60 +-0.5 [U06]**; **dir 40 +-0.5 [U06]** | | | | |
| pid.07 | meas=0; req=100 - U06 output clamps 0..100 | 3 | **lib 100 [U06]**; **dir 0 [U06]**; pct 100 | | | | |
| pid.08 | meas=20; req=22 - back to the 2 K error | 3 | lib 60 +-0.5 | | | | |
| pid.09 | ki=60; en=1 - U06 I max rate limit | 10 | **lib 68.3333 +-2.5 [U06]**; **dir 31.6667 +-2.5 [U06]** | | | | |
| pid.10 | en=0; ki=6 - restore (Ki gated off) | 3 | lib 60 +-0.5; dir 40 +-0.5 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## pidloop - g36t_pidloop: Library loop_pi: disabled output 0, neutral integral on re-enable, forward and reverse

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| pidloop.01 | en=0; meas=20; req=21; kp=25; ki=60 - U07 disabled -> 0 | 3 | **loop_f 0 +-0.1 [U07]**; **loop_r 0 +-0.1 [U07]** | | | | |
| pidloop.02 | en=1 - U07 enabled, error 1 K | 3 | **loop_f 55 +-3 [U07]**; **loop_r 0 [U07]** | | | | |
| pidloop.03 | - - U07 integral winds up | 17 | **loop_f 83.3333 +-6 [U07]**; **loop_r 0 [U07]** | | | | |
| pidloop.04 | en=0 - U07 disable -> 0 at once | 3 | **loop_f 0 +-0.1 [U07]**; **loop_r 0 +-0.1 [U07]** | | | | |
| pidloop.05 | en=1 - U07 neutral restart (forward) | 3 | **loop_f 55 +-5 [U07]**; **loop_r 0 [U07]** | | | | |
| pidloop.06 | en=0 - disable | 3 | loop_f 0 +-0.1 | | | | |
| pidloop.07 | meas=22; req=21 - swap the error sign while disabled | 2 | loop_f 0 +-0.1; loop_r 0 +-0.1 | | | | |
| pidloop.08 | en=1 - U07 reverse loop acts | 3 | **loop_f 0 [U07]**; **loop_r 55 +-5 [U07]** | | | | |
| pidloop.09 | en=0 - disable (finish) | 3 | loop_f 0 +-0.1; loop_r 0 +-0.1 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## lc2 - g36t_lc2: Two-Point Linear Converter and Linear Converter beyond their defined range

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| lc2.01 | x=50 - IN1 point | 2 | y1 0 +-0.01; y2 50 +-0.01; y3 90 +-0.01 | | | | |
| lc2.02 | x=75 - x = 75 (mid-range) | 2 | y1 50 +-0.01; y2 25 +-0.01; y3 140 +-0.01 | | | | |
| lc2.03 | x=100 - x = 100 (IN2 point) | 2 | y1 100 +-0.01; y2 0 +-0.01; y3 190 +-0.01 | | | | |
| lc2.04 | x=120 - U08 x = 120 (above IN2) | 2 | **y1 140 +-0.01 [U08]**; **y2 -20 +-0.01 [U08]**; **y3 230 +-0.01 [U08]** | | | | |
| lc2.05 | x=200 - U08 x = 200 (far above IN2) | 2 | **y1 300 +-0.01 [U08]**; **y2 -100 +-0.01 [U08]**; **y3 390 +-0.01 [U08]** | | | | |
| lc2.06 | x=25 - U08 x = 25 (below IN1) | 2 | **y1 -50 +-0.01 [U08]**; **y2 75 +-0.01 [U08]**; **y3 40 +-0.01 [U08]** | | | | |
| lc2.07 | x=0 - U08 x = 0 (far below IN1) | 2 | **y1 -100 +-0.01 [U08]**; **y2 100 +-0.01 [U08]**; **y3 -10 +-0.01 [U08]** | | | | |
| lc2.08 | x=-50 - U08 x = -50 (negative input) | 2 | **y1 -200 +-0.01 [U08]**; **y2 150 +-0.01 [U08]**; **y3 -110 +-0.01 [U08]** | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## latch - g36t_latch: Latch Gate truth table (Reset wins) and the constant init latch

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| latch.01 | s=0; r=0 - start | 3 | q 0; **init 1 [U09]** | | | | |
| latch.02 | s=1 - U09 set | 2 | **q 1 [U09]** | | | | |
| latch.03 | s=0 - U09 hold TRUE | 2 | **q 1 [U09]** | | | | |
| latch.04 | r=1 - U09 reset | 2 | **q 0 [U09]** | | | | |
| latch.05 | r=0 - U09 hold FALSE | 2 | **q 0 [U09]** | | | | |
| latch.06 | s=1 - set again | 2 | q 1 | | | | |
| latch.07 | r=1 - U09 both true: reset wins | 2 | **q 0 [U09]** | | | | |
| latch.08 | r=0 - U09 set re-acts after reset drops | 2 | **q 1 [U09]** | | | | |
| latch.09 | s=0; r=1 - reset | 2 | q 0 | | | | |
| latch.10 | r=0 - finish low | 2 | q 0 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## runtime - g36t_runtime: Runtime: rate vs wall clock, hold, reset attempt

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| runtime.01 | in=0 - baseline | 3 | rt_s record (model 0); clk_s record (model 6) | | | | |
| runtime.02 | in=1 - U10 rate while TRUE | 30 | **rt_s delta vs runtime.01: 30 +-3 [U10]**; **clk_s delta vs runtime.01: 30 +-3 [U10]** | | | | |
| runtime.03 | in=0 - U10 hold while FALSE | 10 | **rt_s delta vs runtime.02: 0 +-0.7 [U10]**; **clk_s delta vs runtime.02: 10 +-3 [U10]** | | | | |
| runtime.04 | in=1 - U10 resumes | 30 | **rt_s delta vs runtime.03: 30 +-3 [U10]** | | | | |
| runtime.05 | OPERATOR: Write 0 to g36t_runtime rt_h, read it, then RELEASE / relinquish the write (if the UI has no priority choice, note which) ; rt_h=0 - U10 reset attempt by writing 0 to the output | 3 | **rt_h record (model 0.0175) [U10]** | | | | |
| runtime.06 | - - U10 result of the reset attempt | 6 | **rt_s record (model 69) [U10]** | | | | |
| runtime.07 | in=0 - stop | 2 | rt_s record (model 69) | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## asc - g36t_asc: Anti-Short-Cycle pin meaning and units (On=20 s, Off=25 s)

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| asc.01 | in=0; on=20; off=25 - idle 26 s (> Off) so any start-up lockout has expired | 26 | q 0 | | | | |
| asc.02 | in=1 - U11 first start | 2 | **q 1 [U11]** | | | | |
| asc.03 | in=0 - U11 min ON holds | 3 | **q 1 [U11]** | | | | |
| asc.04 | - - U11 min ON released at 20 s | 21 | **q 0 [U11]** | | | | |
| asc.05 | in=1 - U11 min OFF holds | 5 | **q 0 [U11]** | | | | |
| asc.06 | - - U11 min OFF released at 25 s | 20 | **q 1 [U11]** | | | | |
| asc.07 | in=0 - U11 repeat | 2 | **q 1 [U11]** | | | | |
| asc.08 | - - U11 repeat release | 19 | **q 0 [U11]** | | | | |
| asc.09 | in=0 - finish low | 2 | q 0 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## scan - g36t_scan: PT scan (cycle) time: counter increments per second

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| scan.01 | run=0; rst=1 - reset counter | 3 | cnt 0; rt_s record (model 0) | | | | |
| scan.02 | rst=0 - release reset | 2 | cnt 0 | | | | |
| scan.03 | run=1 - U12 count for 60 s | 60 | **cnt record (model 300) [U12]**; rt_s delta vs scan.01: 60 +-5 | | | | |
| scan.04 | run=0 - stop counting | 1 | - | | | | |
| scan.05 | - - U12 final count and Runtime seconds | 3 | **cnt record (model 300) [U12]**; **rt_s delta vs scan.01: 60 +-5 [U12]** | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## order - g36t_ord_a (+2 more): Cross-program execution order: same-scan or next-scan, program order or sequence number

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| order.01 | run=0 - stopped: all flags FALSE (toggles frozen) | 2 | f_a1 0; f_a2 0; f_b1 0; f_b2 0; f_c1 0; f_c2 0 | | | | |
| order.02 | run=1 - U13 running: read all six flags, twice, 1 s apart | 4 | **f_a1 1 [U13]**; **f_a2 0 [U13]**; **f_b1 0 [U13]**; **f_b2 1 [U13]**; **f_c1 1 [U13]**; **f_c2 0 [U13]** | | | | |
| order.03 | - - U13 flags stable | 1 | **f_a1 = value at order.02 [U13]**; **f_a2 = value at order.02 [U13]**; **f_b1 = value at order.02 [U13]**; **f_b2 = value at order.02 [U13]**; **f_c1 = value at order.02 [U13]**; **f_c2 = value at order.02 [U13]** | | | | |
| order.04 | run=0 - stop: flags return to FALSE | 2 | f_a1 0; f_a2 0; f_b1 0; f_b2 0; f_c1 0; f_c2 0 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

Decode (flags f_a1 f_a2 f_b1 f_b2 f_c1 f_c2 -> order of execution):

* `100110` = cyclic order A->B->C (execution orders ABC, BCA, CAB): a consumer sees the value from the SAME pass on the edges A->B, B->C, C->A, and the value one pass OLD on B->A, C->B, A->C  (MODEL, ddcsim program order a,b,c)
* `011001` = cyclic order A->C->B (execution orders ACB, BAC, CBA): a consumer sees the value from the SAME pass on the edges A->C, C->B, B->A, and the value one pass OLD on C->A, B->C, A->B  (= sequence numbers decide: c, b, a)

## repub - g36t_repub: Values kept when the program is republished (output, counter, Runtime, latch, tester value)

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| repub.01 | setv=0; gate=0; run=0; ls=0; lr=1 - reset latch | 3 | q 0 | | | | |
| repub.02 | lr=0 - release reset | 1 | - | | | | |
| repub.03 | setv=77; gate=1 - sample tester value 77 | 2 | hold 77 +-0.01; echo 77 +-0.01 | | | | |
| repub.04 | gate=0; setv=11 - tester value changed to 11, hold keeps 77 | 2 | hold 77 +-0.01; echo 11 +-0.01 | | | | |
| repub.05 | run=1 - count for 5 s | 5 | - | | | | |
| repub.06 | run=0 - stop counting | 1 | - | | | | |
| repub.07 | ls=1 - latch set | 2 | q 1 | | | | |
| repub.08 | ls=0 - BEFORE republish: record hold, cnt, rt_s, q, setv | 1 | hold = value at repub.04; cnt record (model 25); rt_s record (model 5); q 1; setv record (model 11) | | | | |
| repub.09 | OPERATOR: Republish g36t_repub (no edits) - OPERATOR: Publish g36t_repub again WITHOUT editing it (PT > open project > Publish). Wait 10 s after Publish succeeds. | 10 | - | | | | |
| repub.10 | - - U14 AFTER republish: values preserved? | 2 | **hold = value at repub.08 [U14]**; **cnt = value at repub.08 [U14]**; **rt_s = value at repub.08 [U14]**; **q = value at repub.08 [U14]**; **setv = value at repub.08 [U14]** | | | | |
| repub.11 | run=1 - U14 program resumes counting after republish | 5 | **cnt delta vs repub.10: 25 +-8 [U14]**; **rt_s delta vs repub.10: 5 +-2 [U14]** | | | | |
| repub.12 | run=0 - finish | 1 | - | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## arith - g36t_arith: Switch, min/max (HLL), HLL with High < Low, arithmetic, BV as 0/1, Single Shot count

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| arith.01 | x=7; y=3; h=10; l=2; b1=0; b2=0; rst=1 - start values | 3 | **add3 13 +-0.001 [U15]**; **sub 4 +-0.001 [U15]**; **mul 21 +-0.001 [U15]**; **div 2.33333 +-0.001 [U15]**; **sw 3 +-0.001 [U15]**; **mx 7 +-0.001 [U15]**; **mn 3 +-0.001 [U15]**; **hll 7 +-0.001 [U15]**; **mulbv 0 +-0.001 [U15]**; **and 0 [U15]**; **or 0 [U15]**; **xor 0 [U15]**; **nb 1 [U15]**; **ss_cnt 0 [U15]** | | | | |
| arith.02 | rst=0; b1=1 - b1 TRUE | 2 | **sw 7 +-0.001 [U15]**; **mulbv 7 +-0.001 [U15]**; **and 0 [U15]**; **or 1 [U15]**; **xor 1 [U15]**; **nb 0 [U15]**; **ss_cnt 1 [U15]** | | | | |
| arith.03 | b2=1 - b1 and b2 TRUE | 2 | **and 1 [U15]**; **or 1 [U15]**; **xor 0 [U15]**; **ss_cnt 1 [U15]** | | | | |
| arith.04 | b1=0; b2=0 - both FALSE | 2 | **ss_cnt 1 [U15]** | | | | |
| arith.05 | b1=1 - second rising edge | 2 | **ss_cnt 2 [U15]** | | | | |
| arith.06 | x=15 - x above High | 2 | **hll 10 +-0.001 [U15]**; **mx 15 +-0.001 [U15]**; **mn 3 +-0.001 [U15]**; **add3 21 +-0.001 [U15]**; **div 5 +-0.001 [U15]** | | | | |
| arith.07 | x=-5 - x below Low, negative products | 2 | **hll 2 +-0.001 [U15]**; **mx 3 +-0.001 [U15]**; **mn -5 +-0.001 [U15]**; **mul -15 +-0.001 [U15]**; **div -1.66667 +-0.001 [U15]** | | | | |
| arith.08 | h=1; l=5; x=3 - HLL High < Low | 2 | **hll 1 +-0.001 [U15]** | | | | |
| arith.09 | y=0; x=7; h=10; l=2 - y = 0 guarded division | 2 | **div 7 +-0.001 [U15]**; **mx 7 +-0.001 [U15]**; **mn 0 +-0.001 [U15]**; **mul 0 +-0.001 [U15]** | | | | |
| arith.10 | x=0.1; y=0.2 - fractions | 2 | **add3 3.3 +-0.0001 [U15]**; **sub -0.1 +-0.0001 [U15]**; **mul 0.02 +-0.0001 [U15]** | | | | |
| arith.11 | b1=0; rst=1 - reset counter | 2 | ss_cnt 0 | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## pulse - g36t_pulse: T&R timer pattern: DOM(T, NOT pulse AND active) -> one-scan pulse every T

| Step | Action (writes / operator) | Wait s | Expected (model) | Time hh:mm:ss | Observed | Verdict | Notes |
|---|---|---|---|---|---|---|---|
| pulse.01 | active=0; per=10; rst=1 - reset counter | 3 | cnt 0 | | | | |
| pulse.02 | rst=0 - release reset | 1 | cnt 0 | | | | |
| pulse.03 | active=1 - U16 3 pulses in 35 s | 35 | **cnt 3 [U16]** | | | | |
| pulse.04 | active=0 - U16 stops when inactive | 3 | **cnt 3 [U16]** | | | | |
| pulse.05 | active=1 - U16 restart gives 1 pulse in 15 s | 15 | **cnt 4 [U16]** | | | | |
| pulse.06 | - - U16 8 pulses in total after 56 s | 41 | **cnt 8 [U16]** | | | | |
| pulse.07 | active=0 - stop | 2 | **cnt 8 [U16]** | | | | |

Probe verdict: CONFIRMED / DIFFERS / UNEXPECTED (circle).   Findings: ______________________________

## Session end

* [ ] every P8 / Live Value write released (null)   * [ ] list of leftover objects/programs handed to the owner (RUNBOOK section 9)   * [ ] no surprises / list them: ________________
