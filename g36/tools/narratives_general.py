"""Narratives for the 'general' area specs (clause-numbered logic steps, live-mode checks, open items).
Printed page numbers are Guideline 36-2021 printed pages (PDF page = printed + 2)."""

N = {}

N["trim_respond"] = dict(
    file="general_01_trim_respond", short="Trim & Respond macro and generic program",
    src="ASHRAE Guideline 36-2021 5.1.14.1-5.1.14.4, Table 5.1.14.3, Informative Table 5.1.14.4 and worked example (p.44-47); 5.1.6 (p.41)",
    summary="Generic T&R reset program. The macro `trim_respond()` in tools/prog_general.py is the reference implementation that the AHU and plant "
            "areas can import; this program instantiates it with the numbers of Informative Table 5.1.14.4 (VAV static pressure example, SI).",
    steps=[
        ("5.1.14.4", "Device OFF (start command off) -> setpoint = SP0. First scan after power-up also gives SP0 (init latch placed last)."),
        ("5.1.6", "Proven ON = start command AND status both ON (status matches command). A device without status: wire the command to both."),
        ("5.1.14.4", "Reset logic active while proven ON, starting Td after the START COMMAND (DOM on the command, ANDed with proven ON). Td default 300 s = 5 min (Informative Table 5.1.14.4, p.46)."),
        ("5.1.14.4", "Every time step T while active (T = 120 s = 2 min, p.46): one step pulse (DOM timer on its own inverted output, so the period is T plus one PT cycle)."),
        ("5.1.14.4", "If R <= I (I = 2, p.46) the step is SPtrim (-10 Pa). R <= I is the Within block R-I in [-big, 0], exact at equality (Comparator would hold state)."),
        ("5.1.14.4", "If R > I the step is SPres x (R - I) (SPres = 15 Pa) limited to SPres-max (37 Pa). Only one of trim / response is applied per step (see open item 1)."),
        ("Table 5.1.14.3", "SPres has the opposite sign to SPtrim and SPres-max the same sign as SPres: the limit is applied on the magnitude in the direction of SPres (two HLL blocks selected by the sign of SPres). There is no separate direction parameter."),
        ("5.1.14.4", "New SP = clamp(SP + step, SPmin = 37 Pa, SPmax = 370 Pa); SP0 = 120 Pa (p.46)."),
        ("5.1.14.3", "All of SP0, SPmin, SPmax, Td, T, I, SPtrim, SPres, SPres-max are parameter AVs (5.1.10). Informative note: I is set to 0 for critical zones/air handlers."),
    ],
    live=[
        ("1", "dev_cmd = 0", "sp = 120 (SP0)"),
        ("2", "dev_cmd = 1, dev_sts = 0 for 10 min", "sp stays 120 (not proven ON)"),
        ("3", "dev_cmd = dev_sts = 1; R = 1, 2, 3, 4, 6, 3, 0 on successive steps", "sp = 110, 100, 115, 145, 182, 197, 187 (worked example p.46-47)"),
        ("4", "R = 2 (equal to I)", "trim by -10, not respond"),
        ("5", "dev_cmd = 0", "sp = 120 at once"),
    ],
    open=[
        "1. Ambiguity: 5.1.14.4 says 'if R <= I trim; if more than I requests respond'. The worked example text says the trim component also acts when R > I, but every net result "
        "printed in the example (110, 100, 115, 145, 182, 197, 187) equals trim-OR-respond. The most literal reading (either/or) is implemented and reproduces all printed numbers.",
        "2. Td and T are given in minutes in Informative Table 5.1.14.4; stored here in seconds (DOM takes seconds).",
        "3. Step period = T + one PT cycle (about 0.2 s on the Proton, 0.17 % of 120 s).",
        "4. Within block inclusive bounds are documented in the plugin block library but not field verified.",
    ])

N["request_channel"] = dict(
    file="general_02_request_channel", short="Importance-Multiplier, Request-Hours and rogue-zone alarm",
    src="ASHRAE Guideline 36-2021 5.1.14.2.a-c (p.44-45), 5.1.19 SystemOK (p.55)",
    summary="One request channel for one request type of one zone or system. Other areas call `request_channel()` once per request type.",
    steps=[
        ("5.1.14.2.a.1", "Importance-Multiplier parameter, default 1 (0 ignores the requests)."),
        ("5.1.14.2.c", "Requests sent upstream = requests x Importance-Multiplier."),
        ("5.1.14.2.a.2", "Request-Hours Accumulator: every x = 5 min, only while SystemOK is TRUE, add x/60 x (unmultiplied) current requests."),
        ("5.1.14.2.a.3", "System Run-Hours Total: Runtime of the `running` input (any mode other than Unoccupied: wire NOT zg.f_un). Resettable by a baseline (Runtime has no reset)."),
        ("5.1.14.2.a.4", "Cumulative%-Request-Hours = 100 x Request-Hours / Run-Hours."),
        ("5.1.14.2.a.5.i", "Automatic reset of Request-Hours and Run-Hours when Run-Hours exceed 400 h (p.45)."),
        ("5.1.14.2.a.5.ii", "Manual global reset (BV `reset`, driven by the zone-group switch zg.rh_reset_* of the zone-group program)."),
        ("5.1.14.2.a.6", "Level 4 alarm when multiplier > 0 AND Cumulative% > 70 % AND Run-Hours > 40 h (alarm channel with Level 4 defaults)."),
    ],
    live=[("1", "req = 3, imp = 2", "req_out = 6"), ("2", "running, sys_ok = 1 for 2 ticks", "reqhrs += 2 x (5/60) x 3"),
          ("3", "sys_ok = 0", "reqhrs unchanged"), ("4", "run hours 41, reqhrs 36", "Level 4 alarm"), ("5", "run hours > 400", "both accumulators reset")],
    open=["1. Accumulation tick period is x plus one PT cycle (0.07 % at x = 5 min).",
          "2. Runtime persistence across power cycle UNCONFIRMED (plugin gaps); the 400 h reset and 70 % test depend on it.",
          "3. Zone and AHU areas currently implement their own request-hours points; use this macro or re-check them against 5.1.14.2."])

N["zone_group"] = dict(
    file="general_03_zone_group", short="Zone-group operating modes (5.4)",
    src="ASHRAE Guideline 36-2021 5.4.1-5.4.6, Setup paragraph (p.69-70); 3.1.3 (p.9-10)",
    summary="Mode logic of ONE zone group of up to n zone slots (default 8; builder argument). Per-zone contributions (flags, sums, warm-up/cool-down times) arrive from "
            "`g36_zone_group_member`, one per zone. The group program only counts, averages and takes maxima, so it scales to many zones (about 2 logic blocks per slot plus 15 input tags).",
    steps=[
        ("5.4.1/5.4.2", "One program instance per Zone Group (zones served by one air handler); each has its own schedule inputs and its own mode."),
        ("5.4.6.1.a-c", "Occupied = scheduled occupied OR occupant override OR any member zone's local override timer running (BV from member)."),
        ("5.4.6.2", "Warm-up: starts when the longest member warm-up time (windows-open zones already excluded by the member) >= minutes to next scheduled start, but no earlier than 180 min before it (p.70); ends at the scheduled occupied start (latch reset by Occupied)."),
        ("5.4.6.3", "Cooldown: same with the longest cooldown time. If both are due the larger required time wins (tie: warm-up); once latched the other cannot start (see open item 2)."),
        ("5.4.6.4", "Setback (during unoccupied): count of zones below their unoccupied heating SP >= min(5, members) OR average zone temperature < average unoccupied heating SP. Released when every member zone is 1 K above its unoccupied heating SP."),
        ("5.4.6.5", "Freeze-protection setback: any member zone below 4 C -> setback until all members above 7 C; Level 3 alarm (not suppressible)."),
        ("Setup (p.70)", "Setup (during unoccupied): count of zones above their unoccupied cooling SP >= min(5, valid zones) OR average above average unoccupied cooling SP; zones with an open window are ignored (excluded by the member); released when all valid zones are 1 K below their unoccupied cooling SP."),
        ("5.4.3/5.4.4", "Exactly one mode flag is TRUE at any time (priority of the outputs: Occupied, Warm-up, Cooldown, Setback, Setup, Unoccupied). The mode enum `zone.mode` and the flags `zg.f_*` are the shared outputs for every zone and the AHU."),
        ("5.4.5", "Six zone-group commissioning switches (airflow setpoint override, damper override, force heating off, three request-hours resets) with a change pulse each (`zg.<switch>_chg`); zone programs copy the new value to their zone-level switch when the pulse occurs and may then differ."),
        ("5.3.2.6/.7", "`zone.dl_level` parameter (0-3) carries the demand-limit level imposed on the zone group to the zone programs."),
    ],
    live=[("1", "all inputs 0", "mode 6, f_un = 1"), ("2", "sched_occ = 1", "mode 1"), ("3", "member 2 override active", "mode 1 for the whole group"),
          ("4", "unoccupied, wu_max = 94.5 min, t_next = 120 then 94", "unoccupied, then warm-up (mode 2)"),
          ("5", "4 of 8 zones below unocc heating SP, then 5", "unoccupied, then setback (mode 4)"),
          ("6", "one zone at 3.9 C", "setback, freeze flag, Level 3 alarm until all zones > 7 C"),
          ("7", "5 zones above unocc cooling SP", "setup (mode 5) until all 1 K below")],
    open=["1. `t_next` (minutes to next scheduled occupied start) and `sched_occ` come from the Schedule block / schedule object (not in the generator catalogue, GAPS item 4): an input here.",
          "2. Standard silent when a cold zone and a hot zone both need pre-conditioning, and when a setback and setup condition coexist. Implemented: larger required time wins; setback beats setup.",
          "3. Member-to-group transport is a cross-controller mirror (hand step, CONVENTIONS section 3). 14 mirrored points per zone slot.",
          "4. 5.4.6.2/.3 'start based on the zone with the longest requirement': the member time model is documented in g36_zone_group_member (the standard gives no equation)."])

N["zone_group_member"] = dict(
    file="general_04_zone_group_member", short="Zone-group member contributions and optimal start time (per zone)",
    src="ASHRAE Guideline 36-2021 5.4.6.2-5.4.6.5 and Setup (p.70); 5.1.5.2 (p.41); Table 3.1.1.1 (p.4)",
    summary="Runs in each zone's controller. Computes the zone's flags for the group counts and the zone's required warm-up and cooldown time.",
    steps=[
        ("5.4.6.4", "c_below = member AND Tz < unoccupied heating SP; c_sbclr = member AND Tz <= unoccupied heating SP + 1 K (release margin read from the group)."),
        ("5.4.6.5", "c_fzb = Tz < 4 C; c_fzclr = Tz <= 7 C (thresholds read from the group program)."),
        ("Setup (p.70)", "c_suval = member AND window closed; c_suab = valid AND Tz > unoccupied cooling SP; c_suclr = valid AND Tz >= unoccupied cooling SP - 1 K; plus Tz and SP sums for the averages."),
        ("5.4.6.1.c", "c_ovr = member AND local override timer running (`zone.ovr_active`)."),
        ("5.4.6.2", "Warm-up time = M [min/K] x (occupied heating SP - Tz)+ x F(OAT); F = clamp((occupied heating SP - OAT)/20 K, 0.5, 2). Zones with an open window report 0 (ignored)."),
        ("5.4.6.3", "Cooldown time = M x (Tz - occupied cooling SP)+ x clamp((OAT - occupied cooling SP)/20 K, 0.5, 2). OAT = global outdoor air temperature (5.1.5.2; informative note p.70 recommends a global OAT)."),
        ("5.4.6.2/.3", "Mass/capacity factor M: manual parameter (default 15 min/K) or self-tuned. Self-tuning switch (default off): at the end of warm-up/cooldown, M raised 10 % if the occupied setpoint (+/-0.2 K) was not reached, lowered 10 % if it was reached more than 15 min early; limited 2..60 min/K."),
        ("Table 3.1.1.1", "Default inputs for a VAV zone: occupied 21 / 24 C, unoccupied 16 / 32 C (p.4)."),
    ],
    live=[("1", "Tz 15, occupied heating 21, OAT -10", "wu_min = 15 x 6 x 1.55 = 139.5 min"), ("2", "window open", "wu_min = 0, c_suval = 0"),
          ("3", "tune on, warm-up ends with Tz < target", "m_wu x 1.1"), ("4", "reached 20 min before the end", "m_wu x 0.9")],
    open=["1. The standard states WHAT the time is based on (setpoint, Tz, OAT, mass factor) and the 3 h limit, not an equation, a default mass factor or a tuning algorithm. "
          "The model and tuning rule here are this library's own choices and are not G36 defaults.",
          "2. Needs from the zones area: `zone.un_htg`, `zone.un_clg` (unoccupied setpoints; the zones area keeps them as non-shared parameters).",
          "3. Self-tuning writes its own parameter (m_wu / m_cd); persistence across power cycle UNCONFIRMED."])

N["staging_pump2"] = dict(
    file="general_05_staging_pump", short="Equipment staging, rotation, fault and hand handling (fans/pumps/towers)",
    src="ASHRAE Guideline 36-2021 5.1.15.1-5.1.15.5 (p.48-52), 5.1.12 alarms, 5.1.19.7 (p.56)",
    summary="`staging()` macro for n >= 2 identical parallel devices; this instance is 2 pumps (the test suite also runs 3 and 4 devices). Command outputs follow the staging order and the stage count.",
    steps=[
        ("5.1.15.2.a", "Lifetime Runtime per device: Runtime block on the status; no reset input."),
        ("5.1.15.2.b", "Staging Runtime per device = Lifetime - baseline; the operator reset BV copies Lifetime into the baseline."),
        ("5.1.15.3/.4.a", "Order: devices ON precede devices OFF; among devices in the same state fewer Staging Runtime hours first (ties: lower index). Rank is recomputed continuously, so ON devices are never swapped for runtime equalisation; the 3-pump example of p.48-49 is reproduced."),
        ("5.1.15.5.b.1.i", "Fan/pump fault: status not matching the command for 3 s after a 15 s delay while commanded ON -> Level 2 alarm (latching default, not suppressible by 5.1.19.7.b)."),
        ("5.1.15.5.b.2.i.a-b", "Next device in the order is commanded ON while the alarming device stays ON, until the number of proven non-alarming devices reaches the stage count."),
        ("5.1.15.5.b.2.i.c-e", "Alarming devices go to the last positions, older alarms first (reverse chronological: most recent last); non-alarming follow the even-wear rule; an alarming device runs when the order and stage count call for it."),
        ("5.1.15.5.c.1.i", "Hand operation: status ON for 15 s after 60 s with the command OFF -> Level 4 alarm and the device is made the lead device."),
        ("5.1.15.5.a", "Manual staging order (enable BV + position per device) overrides the even-wear order only inside the normal class; the positions are taken over when the stage count changes (normal staging event). Alarm and hand logic still prevail."),
        ("5.1.15.1", "Command = rank <= stage count (OR alarming device kept on as above)."),
    ],
    live=[("1", "3 pumps, hours 1000/950/900, stage 0", "order 3,2,1"), ("2", "stage 1 then 2; set hours 1001/1002", "order 2,3,1 then (stage 1) 2,1,3"),
          ("3", "P-1 status stays OFF after command", "after ~18 s Level 2 alarm; P-2 on, P-1 off once P-2 proven; order 2,3,1"),
          ("4", "P-3 status ON with command OFF for 75 s", "Level 4 alarm; P-3 first in order")],
    open=["1. Chillers and cooling towers are outside the product scope (hot water plant first); only fans/pumps and boilers are built.",
          "2. Stage count is an input: the plant staging sequence of the plant area decides it.",
          "3. The Runtime block's behaviour across power cycles is UNCONFIRMED; Lifetime Runtime 'stored on the server' (informative note p.48) is a headend duty.",
          "4. Level 2 fault alarm is latching (5.1.12.4.b); the device stays in the alarm class until acknowledged."])

N["staging_boiler2"] = dict(
    file="general_06_staging_boiler", short="Equipment staging (boilers/chillers behaviour)",
    src="ASHRAE Guideline 36-2021 5.1.15.5.b.1.iii, 5.1.15.5.b.2.ii (p.49-52)",
    summary="Same macro in boiler mode: external fault inputs (safety shutdown etc.), alarming boiler commanded OFF at the same moment the next one is commanded ON, no hand detection.",
    steps=[
        ("5.1.15.5.b.1.iii.a", "Boiler fault input `ext_fault_i` (safety shutdown via network or hardwired contact). Optional (b) valve feedback and (c) low-output fault: macro `boiler_fault()` (program g36_equip_proof)."),
        ("5.1.15.5.b.2.ii.a-b", "Faulted boiler is sent to the last position and commanded OFF while the next in order is commanded ON; repeats if that one also faults."),
        ("5.1.15.5.b.2.ii.c", "If every boiler has been tried the most recently alarmed ones stay commanded ON: alarming boilers are ordered newest first, so with all in alarm the most recent ones fill the called stages."),
        ("5.1.15.5.b.2.ii.d-e", "Non-alarming follow even wear; an alarming boiler runs when the order and stage call for it."),
    ],
    live=[("1", "4 boilers, stage 2, safety trip boiler 1", "cmd 1 off, boiler 3 on, order 2,3,4,1"), ("2", "all trip", "boilers 2 and 4 remain on")],
    open=["1. Ambiguity: the standard's own 4-boiler example ends with order B, D, A, C while the rule text (most recent remains ON) is implemented as newest-first (B, D, C, A). "
          "The two agree on which boilers stay ON (B and D); only the order of the two oldest alarms differs.",
          "2. Defaults for the three optional boiler fault conditions: 90 s valve, 8.3 K / 15 min, 6 K (p.50)."])

N["lead_standby"] = dict(
    file="general_07_lead_standby", short="Lead/standby for continuously running equipment",
    src="ASHRAE Guideline 36-2021 5.1.15.4.b (p.49)", summary="Two devices that run continuously: weekly lead/standby swap based on Staging Runtime.",
    steps=[
        ("5.1.15.4.b", "At the adjustable day of week and time (defaults Tuesday 10:00 as in the standard's example; day numbering 1 = Sunday) the swap event fires once."),
        ("5.1.15.4.b", "If the lead has more Staging Runtime than the standby: start the standby first; keep the former lead ON until the standby is proven ON; then switch positions and stop the former lead."),
    ],
    live=[("1", "dow 3, tod 10:00, lead hours > standby", "both commanded; former lead stays on until sts2 = 1; then c1 = 0, c2 = 1")],
    open=["1. Day of week and time of day are inputs (`site.dow`, `site.tod_h`) from a clock/Schedule block; the Schedule block pins/units are UNCONFIRMED.",
          "2. Two devices only.", "3. A standby that never proves keeps the swap pending (no timeout in the standard)."])

N["oat_global"] = dict(
    file="general_08_oat_global", short="Outdoor air temperature selection",
    src="ASHRAE Guideline 36-2021 5.1.5, 5.1.5.1, 5.1.5.2 (p.41)",
    summary="Validity of each OAT sensor, the global average used for optimal start / plant lockout, and the equipment OAT.",
    steps=[
        ("5.1.5.1", "A sensor at an AHU outdoor air intake is valid only when that AHU's supply fan is proven ON and the unit is in Occupied Mode or another mode with the economizer enabled."),
        ("5.1.5.2", "Global OAT = average of all valid sensors; when four or more are valid the highest and lowest are discarded."),
        ("5.1.5", "Equipment OAT = designated sensor (index parameter) when valid, else the global value. No valid sensor: global value holds its last value."),
    ],
    live=[("1", "sensors 10,20,30,40 valid", "global 25"), ("2", "sensor 4 invalid", "global 20"), ("3", "intake sensor, fan off", "invalid")],
    open=["1. Sensor health (`ok_i`) is an input; no range check beyond that.", "2. With no valid sensor the last value is held (standard silent)."])

N["sp_change_suppress"] = dict(
    file="general_09_sp_change_suppress", short="Time-based suppression after a setpoint change",
    src="ASHRAE Guideline 36-2021 5.1.20.1.a-c (p.56-57)",
    summary="Reference macro `sp_change_suppress()` for the zone area; one instance per setpoint and per suppression kind.",
    steps=[
        ("5.1.20.1", "Any change of the setpoint (change detection threshold 0.01 K, power-up excluded) starts a timer."),
        ("5.1.20.1.a", "Alarm suppression: 18 min per K of |zone temperature at the time of change - new setpoint|, max 120 min (example: 0.8 K -> 14.4 min, the standard rounds its IP value to 15)."),
        ("5.1.20.1.b/c", "Cooling and heating request suppression: 9 min per K, max 30 min."),
    ],
    live=[("1", "Thtg 20 -> 21 with Tz 20.2", "alarm suppression 864 s, heating request suppression 432 s, cooling flags 0"), ("2", "|dev| 12 K", "alarms 120 min, requests 30 min")],
    open=["1. The zones area has its own implementation (zone.sup_req_*); either may be wired."])

N["alarm_conventions"] = dict(
    file="general_10_alarm_conventions", short="Alarm levels, latching, post-exit suppression, SystemOK and hierarchical suppression",
    src="ASHRAE Guideline 36-2021 5.1.12.1-5.1.12.5 (p.42-43), 5.1.19.1-5.1.19.7 (p.54-56)",
    summary="Template exercising `alarm_channel()` once per level, an analog alarm with percent exit hysteresis, maintenance mode with its daily reminder, "
            "`system_ok()` and `hier_suppress()`. Other areas call the macros.",
    steps=[
        ("5.1.12.1", "Four levels: Level exposed as parameter AV for the headend."),
        ("5.1.12.3.a", "Exit hysteresis: DOB 5 s (default)."),
        ("5.1.12.3.b", "Analog alarms: `alarm_cmp_high/low` with an exit band of pct x threshold (default 0 %)."),
        ("5.1.12.4", "Latching default: Levels 1-2 latching (acknowledge BV), Levels 3-4 not."),
        ("5.1.12.5", "Post-exit suppression defaults: L1 0, L2 5 min, L3 24 h, L4 7 d; the condition is blocked while the timer runs after the alarm exits."),
        ("5.1.12.2", "Maintenance mode input suppresses every alarm but Level 1; a daily Level 3 reminder is raised for 15 min from the reminder time of day (08:00 default; the standard says 'a scheduled time')."),
        ("5.1.19.2-.4", "SystemOK = proven ON AND achieving setpoint for 5 min (DOM 300 s) AND ready AND no inhibiting component alarm of Level 1-3 (per-alarm inhibit BV, default 1)."),
        ("5.1.19.5/.6", "Suppression flags from the sources' SystemOK: air-side (AHU, box) FALSE -> all; heating water FALSE -> low-temperature; cooling water / tower FALSE -> high-temperature; cascading as they are ORed."),
        ("5.1.19.7", "Level 1, failure-to-start and failure-to-stop/hand alarms ignore the suppression input; suppression only stops ANNOUNCING (the logged output remains)."),
    ],
    live=[("1", "c3 = 1", "l3_alm = 1 at once; 5 s after c3 = 0 it clears"), ("2", "c2 = 1 then 0", "l2_alm stays until l2_ack"), ("3", "ahu_ok = 0", "L2-L4 announced 0, logged 1, L1 still 1"),
          ("4", "hw_ok = 0", "sup_low = 1 only"), ("5", "maint = 1, tod 8.1 h", "L2-L4 suppressed; mm_alm = 1 (L3 reminder)")],
    open=["1. Post-exit periods of 86400 s and 604800 s rely on the DOB block accepting such delays (range UNCONFIRMED).",
          "2. The daily reminder needs a time-of-day input (`site.tod_h`); Schedule block 'Current Time' units UNCONFIRMED.",
          "3. Time/date stamping, sorting and the 'source per 5.1.19' column of 5.1.12 are headend/alarm-engine functions (not verified)."])

N["loop_conventions"] = dict(
    file="general_11_loop_conventions", short="Control loop conventions: enable, neutral start, rate limit",
    src="ASHRAE Guideline 36-2021 5.1.2-5.1.4, 5.1.8.1, 5.1.8.2, 5.1.9 (p.41)",
    summary="Template for `loop_pi()` and `rate_limit()`. Other areas can reuse the macros.",
    steps=[("5.1.2", "Loop enabled by the status of the controlled system (enable input)."),
           ("5.1.3/5.1.4", "On (re)enable Ki is restored and the integral starts at the neutral value 0 (STUP = 0 held by Reset while disabled); the output is 0 % (minimum control effect) while disabled."),
           ("5.1.8.2", "Kd = 0."), ("5.1.8.1", "`p_only=True` builds a limiting loop with Ki = 0."),
           ("5.1.9", "Output rate limit: parameter %/min (default 25) applied by a 10 s stepper built from DOM/HLL/Switch blocks.")],
    live=[("1", "enable 0, error 10", "out 0"), ("2", "enable 1", "out_raw 40 (P only), out rises <= 25 %/min"), ("3", "disable then enable", "integral restarts from 0")],
    open=["1. Update interval 10 s -> actual rate up to 9 % slower than set (one PT cycle per tick): a maximum rate, so conservative.",
          "2. Loops of the other areas are covered by their own matrices; this area only supplies the macro."])

N["equip_proof"] = dict(
    file="general_12_equip_proof", short="Proof, fan/pump fault, hand operation, boiler fault",
    src="ASHRAE Guideline 36-2021 5.1.6 (p.41), 5.1.15.5.b.1 and 5.1.15.5.c (p.49-51)",
    summary="`equip_proof()` and `boiler_fault()` macros with their alarms.",
    steps=[("5.1.6", "Proven ON / OFF: status matches command."),
           ("5.1.15.5.b.1.i", "Fault: mismatch for 3 s after 15 s while commanded ON (Level 2)."),
           ("5.1.15.5.c.1.i", "Hand: status ON for 15 s after 60 s while commanded OFF (Level 4)."),
           ("5.1.15.5.b.1.iii", "Boiler fault: (a) safety shutdown; (b) isolation valve not open 90 s after the open command (only if feedback exists, BV switch); (c) leaving water 8.3 K below setpoint for 15 min AND boiler delta-T < 6 K.")],
    live=[("1", "cmd 1, sts 0", "f_alm after ~18 s"), ("2", "cmd 0, sts 1", "h_alm after ~75 s"), ("3", "lwt = sp - 8.4, dT 5 for 15 min", "boiler_fault = 1")],
    open=["1. Chiller and cooling-tower faults (5.1.15.5.b.1.ii, iv) are out of the product scope."])

N["vfd_min_speed"] = dict(
    file="general_13_vfd_min_speed", short="VFD minimum speed supervision and deceleration limit",
    src="ASHRAE Guideline 36-2021 5.1.13.1-5.1.13.2 (p.43-44), 5.1.15.4.b.1 (p.49), 3.2.1.2 (p.12)",
    summary="Software minimum speed point, hourly comparison with the drive's active minimum, write-back request and Level 4 alarm, and the 1 Hz/s deceleration limiter.",
    steps=[("3.2.1.2/5.1.13.2", "The minimum speed lives in one software point (`sw_min`, TAB-determined)."),
           ("5.1.13.2", "Every 60 min the drive's value is compared (0.1 % tolerance); on mismatch: write-back trigger (one scan), value = software point, Level 4 alarm."),
           ("5.1.15.4.b.1", "Speed command may fall at most 1 Hz/s of a 60 Hz drive; increases pass at once.")],
    live=[("1", "drive_min 15 vs 20", "write_trig pulse at the next hourly read, write_val 20, vm_alm = 1"), ("2", "speed_cmd 100 -> 0", "falls at <= 1.67 %/s")],
    open=["1. The write-back to the drive is a gated transfer to a network point; no gated-transfer block in the generator catalogue: the trigger and value are outputs for a hand-made transfer.",
          "2. 5.1.13.1 (0 % = 0 Hz, 100 % = drive maximum) is a drive/AO configuration item for commissioning."])

N["econ_high_limit"] = dict(
    file="general_14_econ_high_limit", short="Economizer high limits",
    src="ASHRAE Guideline 36-2021 5.1.17.1-5.1.17.3 (p.52-53)",
    summary="Economizer-OFF decision from outdoor conditions, by energy standard, high-limit device and climate zone. The AHU economizer area ORs `hl_off` into its disable conditions.",
    steps=[("5.1.17.1", "Economizer disabled when outdoor conditions exceed the high limit for the selected standard, climate zone and device."),
           ("5.1.17.2", "ASHRAE 90.1-2019: fixed dry bulb 24 C (zones 1b 2b 3b 3c 4b 4c 5b 5c 6b 7 8), 21 C (5a 6a), 18 C (1a-4a); differential dry bulb TOA > TRA (allowed zones listed in the standard); fixed enthalpy 66 kJ/kg or TOA > 24 C; differential enthalpy hOA > hRA or TOA > 24 C."),
           ("5.1.17.3", "Title 24-2019: fixed dry bulb 24/23/22/21 C by CA zone group; differential TOA > TRA - 0/1/2/3 K; fixed enthalpy 66 kJ/kg or 24 C; differential enthalpy is not listed."),
           ("5.1.17.1", "Configuration error flag when the device type is not allowed in the zone or the zone is unknown.")],
    live=[("1", "code 1, zone 5b, device 1, TOA 24.05", "hl_off = 1"), ("2", "code 2, zone 7, device 2, TRA 22, TOA 19.05", "hl_off = 1"), ("3", "code 1, zone 1a, device 2", "hl_cfg_err = 1")],
    open=["1. hOA / hRA enthalpies are inputs (Enthalpy block not in the generator catalogue).",
          "2. No hysteresis: the standard defines none at this clause (the AHU area may add its own re-enable delay per 5.16)."])
