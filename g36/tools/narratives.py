"""Hand-written text for each spec; tables are generated from the program definitions (make_docs.py)."""

N = {}

N["trim_respond"] = dict(
    topic="Trim & Respond setpoint reset logic (generic building block; reused by the static-pressure, SAT and plant resets)",
    summary="Template program for any T&R reset. The same block pattern is emitted by trim_respond() in tools/programs.py "
            "for g36_ahu_static_reset, g36_ahu_sat_reset and the CHW/HW plant resets, so this spec is the reference for all of them.",
    reqs=[
        "Device off (fan/pump not proven): output SP = SP0.",
        "Device proven for Td seconds: T&R becomes active.",
        "While active, every T seconds: if R <= I (I = requests ignored) then SP += SPtrim, else "
        "SP += Dir x min((R - I) x SPres, SPres-max). Dir = +1 when responding raises SP, -1 when it lowers SP.",
        "SP is clamped to [SPmin, SPmax] after every step.",
        "R is the already-summed request count (see g36_ahu_request_sum).",
    ],
    logic=[
        "DOM(Td, fan_on) -> `active`.",
        "Pulse generator: And(NOT pulse, active) -> DOM(T) whose output is `pulse` itself. The DOM output reads its own previous-scan value "
        "through the negated And input, so pulse is high for exactly one scan every T seconds + 1 scan (self-feedback, relies on the "
        "documented one-scan lag; the validator warns about it by design).",
        "Rnet = R - I. Comparator(Plus = Rnet, Minus = 0.5) = `R > I` (requests are integers so 0.5 avoids the equal-input hold state).",
        "respond = HLL(High = SPres-max, Input = Rnet x SPres, Low = 0) x Dir.",
        "step = Switch(R > I, respond, SPtrim); step x pulse (BV feeds Multiplication) so SP only moves on the pulse.",
        "Addition(SP_out, step) reads SP_out BEFORE it is rewritten later in the same scan (accumulator pattern, same as the zzd_energy kWh counters).",
        "HLL(SPmax, sum, SPmin) -> Switch(active, limited, SP0) -> SP_out. When inactive the output is forced to SP0 every scan.",
    ],
    live=[
        ("1", "fan_on = 1, R = 5 (defaults)", "SP stays 100 until about Td + T = 720 s, then +30 (= min((5-2)x15, 30)) about every 121 s"),
        ("2", "R = 0", "SP -10 per step"),
        ("3", "R = 2", "R is not > I: trim, not respond"),
        ("4", "fan_on = 0", "SP = SP0 on the next scan"),
    ],
    gaps=[
        "DOM behaviour with the exact timer reset on a falling input and the 'count' pin are UNCONFIRMED in the plugin (gaps.md item 1). "
        "The pulse period is T + one scan; at the measured ~200 ms Proton cycle that is negligible.",
        "If the program cycle is stretched (offline remote device), the pulse is still one scan but timing stretches with the real clock only "
        "if the DOM uses wall time; the plugin does not state whether DOM counts wall time or scans (field-verify on a bench).",
        "Parameters are placeholders (SP0 100, trim -10, respond 15, cap 30) for a generic template.",
    ],
)

N["opt_start"] = dict(
    topic="Optimal start: warm-up and cool-down time estimation (simplified, no learning)",
    summary="Computes the lead time needed to bring the zone group from its current temperature to the occupied setpoint, from a "
            "two-point OAT-dependent heating/cooling rate, and raises a latched warm-up or cool-down request when the minutes to the "
            "next occupancy fall below that lead. Outputs feed g36_zone_sp (zone mode).",
    reqs=[
        "Warm-up request when unoccupied, Tz below occupied heating SP by more than a deadband, and minutes-to-occupancy <= lead_wu.",
        "lead_wu = (Thtg_occ - Tz) / rate_wu(OAT) x 60, clamped 0..Max warm-up; rate interpolated between a cold and a mild OAT point.",
        "Cool-down likewise from Tz - Tclg_occ and rate_cd(OAT), clamped 0..Max cool-down.",
        "Each request latches until the zone group becomes occupied.",
    ],
    logic=[
        "dT = Subtraction; rate = Two-Point LC on OAT then max(rate, Min rate) (HLL guard, also prevents divide by zero).",
        "lead = Division(dT, rate) x 60 -> HLL(Max, lead, 0).",
        "Comparator(lead > minutes-to-occupancy); And(dT > deadband, due, NOT occupied) = start condition.",
        "Latch Gate: SET = start condition, RESET = occupied schedule -> request output.",
    ],
    live=[
        ("1", "Tz 17, OAT -5, t_next 120, occ 0", "no request (lead = 4.1/3.5 h = 70.3 min)"),
        ("2", "t_next 65", "wu_req = 1 (latched)"),
        ("3", "t_next 500", "wu_req stays 1"),
        ("4", "occ = 1", "wu_req = 0"),
    ],
    gaps=[
        "SPEC-ONLY pieces: no self-learning of the rates (G36 allows adaptive/learned coefficients; not implementable with the blocks in the catalogue "
        "except by hand-built accumulators). The OSS block (P864 v7: 'almost identical' to OEP optimum start) is a possible replacement; its pins are UNCONFIRMED "
        "(plugin gaps.md item 12).",
        "`t_next` (minutes to next occupancy) must come from the Schedule block 'Time to Next Start' (units UNCONFIRMED) or an external value; "
        "a schedule hosted on the Proton cannot be read by the P864 Schedule block (hosted-on-P864 requirement).",
        "Rates are placeholders. Optimal STOP / early shutdown is not provided.",
        "Group aggregation (worst/average zone) is not done here: feed Tz with the group value.",
    ],
)

N["zone_sp"] = dict(
    topic="Zone setpoints and occupancy modes (Occupied / Warm-up / Cool-down / Setback / Setup / Unoccupied)",
    summary="Resolves the zone mode from the schedule and optimal-start requests plus zone temperature, then selects heating/cooling setpoints, "
            "applies the occupant adjustment (occupied only) and enforces a minimum heating-cooling separation.",
    reqs=[
        "Mode precedence: Occupied > Warm-up > Cool-down > Setback > Setup > Unoccupied.",
        "Setback when unoccupied and Tz < unoccupied heating SP (0.5 K release hysteresis); Setup when Tz > unoccupied cooling SP.",
        "Occupied: Thtg = occ htg + adj, Tclg = occ clg + adj; |adj| limited to Max adjustment; adjustment only while occupied.",
        "Warm-up: heating = occupied heating SP, cooling = unoccupied cooling SP. Cool-down: cooling = occupied cooling SP, heating = unoccupied heating SP. "
        "Setback/Setup/Unoccupied: unoccupied pair. (Mapping of WU/CD pair UNVERIFIED against the standard.)",
        "Tclg >= Thtg + minimum separation at all times.",
    ],
    logic=[
        "Eff. flags by And with NOT of higher-priority flags (wu, cd, sb, su, un) -> six BV flags exported as shared points.",
        "Mode number via nested Switch chain (innermost = Unoccupied).",
        "Adjustment: HLL(+max, adj, -max) -> Switch(occupied, adj, 0).",
        "Heating base = Switch(Or(occ, wu), occ htg, unocc htg); cooling base = Switch(Or(occ, cd), occ clg, unocc clg).",
        "Thtg = base + adj; Tclg = max(raw, Thtg + separation) via HLL(9999, x, floor).",
    ],
    live=[
        ("1", "occ = 1, Tz 22", "mode 1, Thtg 21.1, Tclg 23.9"),
        ("2", "occ = 0, wu_req = 1", "mode 2, Thtg 21.1, Tclg 29.4"),
        ("3", "occ = 0, Tz 15.0", "mode 4 (setback), Thtg 15.6"),
        ("4", "Tz 15.9 (inside hysteresis)", "stays mode 4; Tz 16.3 -> mode 6"),
        ("5", "occ clg = 21.1 (collapse)", "Tclg - Thtg = 0.5"),
    ],
    gaps=[
        "G36 decides Setback/Setup and Warm-up/Cool-down at ZONE GROUP level (any zone triggers); this template evaluates Setback/Setup per zone "
        "from the local Tz and takes wu/cd requests as group inputs. Group-level aggregation needs remote points (reads of all zones) - spec-only.",
        "Not included: occupied-standby mode, demand-limit setpoint adjustment, window/occupancy-sensor resets, Zone-group 'hand' (override) timers.",
        "Local adjustment limits and deadband are placeholders.",
    ],
)

_VAV_COMMON_GAPS = [
    "UNVERIFIED against the licensed G36 text: airflow setpoints in Warm-up / Setback / Setup (this library uses the heating/cooling loop-based flow with "
    "no minimum, i.e. 0 in deadband) and Cool-down (Vcool-max); occupied-mode mapping follows the common dual-maximum description.",
    "Loop gains/integral times are placeholders; PID Ki is per minute (Optergy PID), Kd = 0. Tune on site.",
    "Not included: occupied minimum resets (CO2/occupancy/window), state-change min-time delays, sensor-fault fallbacks, "
    "'Vmin > Vcool-max' sanity checks, airflow sensor K-factor (use the box velocity-pressure block outside this program).",
    "Damper loop uses a PID on airflow normalised to % of the box maximum (Division guarded by max(flow, 1)); damper output is analog 0-100 %. "
    "For a floating (3-point) actuator add an FMC block (Dead Band, Input, Motor Time) after the damper command - not generated.",
    "Outputs are AV points; drive the physical AO/BO by Transfer or re-point the Output tag in PT.",
]

N["vav_cooling_only"] = dict(
    topic="VAV terminal unit, cooling only: cooling loop, zone state machine, airflow setpoint, damper control",
    summary="Cooling PID produces a 0-100 % cooling loop; state machine = Cooling when loop > 0.5 %, otherwise Deadband (no heating); "
            "airflow setpoint runs Vcool-min..Vcool-max with the loop, Vmin in deadband; damper PID tracks airflow.",
    reqs=[
        "Cooling loop = PID on Tz vs Tclg, 50..100 PID output mapped to 0..100 %, zero when mode is Unoccupied.",
        "State: Cooling (3) if loop > threshold; else Deadband (2).",
        "Occupied: Vsp = Vcool-min + loop x (Vcool-max - Vcool-min) when Cooling; Vmin in Deadband.",
        "Cool-down: Vsp = Vcool-max. Unoccupied: 0. Setup/Warm-up/Setback: loop-based flow with no minimum (0 unless cooling).",
        "Damper: PID on Vact vs Vsp (both as % of max); closed when Vsp = 0.",
    ],
    logic=[
        "Page loops: Ki Switch (gated by NOT unoccupied) -> PID(Kp, Ki, SP = Tclg, FB = Tz) -> 2P-LC(50->0, 100->100) -> HLL(0..100) -> Switch(enable) = cooling loop.",
        "Comparator(loop > thr) = cooling state; Switch chain = state number.",
        "Page airflow: 2P-LC(loop, 0->Vcool-min, 100->Vcool-max); Switch chain by cooling state and mode flags; HLL clamp 0..Vmax -> Vsp.",
        "Page damper: normalise by max(Vmax, 1); PID(SP = Vact%, FB = Vsp%) so E = Vsp - Vact (positive = open); 2P-LC, HLL; Switch(Vsp > 0.5, damper, 0).",
    ],
    live=[
        ("1", "occ, Tz = Thtg (deadband)", "state 2, Vsp = Vmin (60)"),
        ("2", "Tz = 25.0 for 2 min", "state 3, loop > 0, Vsp = interp(loop, 0..100 -> 60..300)"),
        ("3", "unoccupied, Tz 22", "Vsp 0, damper 0"),
        ("4", "closed loop: Vact = 3 x damper%", "Vact converges to Vsp within 3 L/s"),
    ],
    gaps=_VAV_COMMON_GAPS,
)

N["vav_reheat"] = dict(
    topic="VAV terminal unit with reheat: heating/cooling loops, zone state machine, dual-maximum airflow, DAT reset and valve control",
    summary="Adds a heating PID, Heating state, a separate Vheat-max (dual maximum), and a DAT setpoint reset with a DAT-controlled reheat valve. "
            "Heating loop 0-50 % raises the discharge air temperature setpoint from AHU SAT to max DAT at heating-min airflow; "
            "50-100 % raises airflow from Vheat-min to Vheat-max at max DAT.",
    reqs=[
        "Cooling and heating loops as in the cooling-only VAV; state = Cooling (3) / Heating (1) / Deadband (2); cooling checked first.",
        "Occupied: cooling flow Vcool-min..Vcool-max over cooling loop 0..100; heating flow Vheat-min..Vheat-max over heating loop 50..100; Vmin in deadband.",
        "DAT SP = SAT (AHU) at heating loop 0, rising linearly to max DAT at loop 50, held above; limited to [SAT, DATmax].",
        "Reheat valve PID on DAT vs DAT SP, enabled only in Heating state, 0 otherwise.",
        "Cool-down: Vcool-max. Unoccupied: 0 and loops off. Warm-up/Setback: heating-loop flow with no minimum.",
    ],
    logic=[
        "As cooling-only for the cooling loop; heating PID (SP = Tz, FB = Thtg: E = Thtg - Tz) -> same map -> heating loop & state.",
        "vh = HLL(Vheat-max, 2P-LC(loop_h, 50->Vheat-min, 100->Vheat-max), Vheat-min).",
        "Vocc = Switch(cool, Vclg, Switch(heat, vh, Vmin)); Vloop = same with 0 in deadband; mode Switch chain; Vsp = HLL(max(Vcool-max, Vheat-max), ..., 0).",
        "DAT SP = HLL(DATmax, 2P-LC(loop_h, 0->SAT, 50->DATmax), SAT).",
        "Valve: PID(SP = DAT, FB = DATsp), mapped 0..100; Ki gated by Heating state; Switch(heating state, valve, 0).",
    ],
    live=[
        ("1", "occ, Tz = 20.5 (heating)", "state 1, cooling loop 0, Vsp = Vheat-min until loop > 50, DAT SP = interp(loop_h)"),
        ("2", "Tz = 15.0 for 5 min", "loop_h -> 100, Vsp -> 150, DAT SP -> 35"),
        ("3", "Tz = 26", "state 3, Vsp follows cooling loop (reference model match)"),
        ("4", "unoccupied, Tz 22", "Vsp 0, valve 0, heating loop 0"),
        ("5", "cool-down request", "Vsp = 300"),
    ],
    gaps=_VAV_COMMON_GAPS + ["Max DAT is an absolute parameter (G36 uses a delta over zone temperature or an absolute limit - UNVERIFIED which)."],
)

N["zone_req_cooling"] = dict(
    topic="Request counting: zone to AHU (cooling SAT requests and static-pressure requests), cooling-only box",
    summary="Converts zone conditions to integer requests for the AHU T&R resets.",
    reqs=[
        "Cooling SAT requests: Tz > Tclg + 3 K for 2 min -> 2; else Tz > Tclg + 2 K for 2 min -> 1; else cooling loop > 95 % -> 1 until < 85 %.",
        "Static-pressure requests: damper > 95 % (release < 85 %) AND airflow < 50 % of SP for 1 min -> 3; < 70 % -> 2; damper > 95 % alone for 1 min -> 1.",
        "All requests forced to 0 while the zone is Unoccupied.",
    ],
    logic=[
        "dT = Tz - Tclg; Comparators (threshold, hysteresis param) -> DOM(120 s) -> 2 x, 1 x; loop comparator with TDB = RDB = 5 about a 90 % mid -> on at 95, off at 85.",
        "Combine with max() = HLL(9999, x, floor); multiply by NOT unoccupied.",
        "Ratio = Division(Vact, max(Vsp, 1)); Comparator(0.5 > ratio) and (0.7 > ratio) with 0.02 release; And with damper flag; DOM(60 s); max(3a, 2b, c).",
    ],
    live=[
        ("1", "Tz = Tclg + 3.5 for > 2 min", "r_sat = 2"),
        ("2", "damper > 95 %, Vact = 0.2 x Vsp for > 60 s", "r_p = 3"),
        ("3", "Vact = 0.6 x Vsp", "r_p = 2"),
        ("4", "unoccupied", "r_sat = r_p = 0"),
    ],
    gaps=[
        "Thresholds (3 K/2 K, 95/85 %, 50/70 %, delays 2 min/1 min) are the commonly published G36 values recalled by the author, NOT checked against the licensed text.",
        "Whether the cooling-loop 95 % request carries a time delay is UNVERIFIED (parameter defaults to 0 s). DOM with Delay 0 is UNCONFIRMED on the engine; "
        "if it misbehaves replace that DOM by a Transfer.",
        "The temperature comparators carry a 0.3 K release hysteresis that is a library addition, not in G36.",
        "Requests are suppressed only in Unoccupied mode (G36 may also suppress during other modes - UNVERIFIED).",
    ],
)

N["zone_req_reheat"] = dict(
    topic="Request counting: zone to AHU/plant (cooling SAT, static pressure and hot-water requests), reheat box",
    summary="As the cooling-only variant plus hot-water requests for the HW plant reset.",
    reqs=[
        "Cooling SAT and static-pressure requests exactly as the cooling-only variant.",
        "HW requests: DAT more than 17 K below DAT SP for 5 min -> 3; more than 8 K for 5 min -> 2; reheat valve > 95 % (release < 85 %) -> 1.",
        "All requests zero while Unoccupied.",
    ],
    logic=["See cooling-only variant; HW page: dd = DATsp - DAT; Comparators -> DOM(300 s); valve comparator 95/85; max(3a, 2b, c) x NOT unoccupied."],
    live=[("1", "valve > 95 %", "r_hw = 1"), ("2", "DAT 18 K below SP for 5 min", "r_hw = 3"), ("3", "DAT 9 K below SP for 5 min", "r_hw = 2")],
    gaps=["As the cooling-only variant; HW thresholds UNVERIFIED against the licensed text."],
)

N["ahu_request_sum"] = dict(
    topic="Request counting: summation of zone requests at the AHU",
    summary="Adds up to 8 zone request AVs per request type into AHU totals R used by the T&R resets. Slots read 0 when unused.",
    reqs=["R = sum of all zone requests of the type (cooling SAT, static pressure, hot water).", "Unused slots read 0."],
    logic=["One Addition block per request type (Addition takes 2-16 inputs). For > 16 zones sum in two stages (Addition of Additions)."],
    live=[("1", "zone1 3, zone2 2, zone3 1 pressure requests", "AHU R_p = 6")],
    gaps=[
        "The generator has NO verified encoding for remote (cross-device) references, so the inputs are local AV mirrors. In the Programming Tool, "
        "edit each pin to `<zone controller instance>:AV-n` (syntax from the Help Guide, e.g. 3001001:AI-10), or have each zone push its requests "
        "with a Transfer Data block to a remote AV. Offline zones slow the DDC cycle (plugin points-and-addressing.md).",
        "P442 allows only 5 remote points - run the summation on a P864/Proton, or use a different aggregation path for > 5 zones.",
        "G36 'ignore offline zones' handling is not implemented (a dead zone's AV holds the Programming Tool point-timeout value: Zero or Last Known Value).",
    ],
)

N["ahu_static_reset"] = dict(
    topic="AHU supply fan: duct static pressure setpoint reset (Trim & Respond) and fan speed control",
    summary="T&R on summed zone static-pressure requests, then a PID fan-speed loop on duct static vs the reset setpoint.",
    reqs=[
        "Duct static setpoint: SP0 120 Pa, SPmin 25 Pa, SPmax 250 Pa, Td 10 min, T 2 min, I = 2, trim -12 Pa, respond +15 Pa/request, cap 32 Pa.",
        "Fan speed PID holds duct static at the setpoint; min speed 20 %; zero when fan is not proven.",
    ],
    logic=["T&R macro as g36_trim_respond (Dir = +1).", "PID(SP = DSP, FB = SPsp) so E = SPsp - DSP; 2P-LC 50..100 -> 0..100; HLL(100, x, min speed); Switch(fan proven, x, 0). Ki gated by fan run."],
    live=[("1", "sf_run = 1, three zones give 6 requests", "R = 6; after ~Td + T the SP = 152 (cap 32)"), ("2", "sf_run = 0", "SP = 120, speed 0")],
    gaps=[
        "Defaults are SI conversions of commonly quoted G36 values (0.5/0.1 inWC etc.) recalled by the author, NOT verified; SPmax is the TAB-set maximum in G36.",
        "Fan start/stop, ramp, high-static trip and the AHU mode state machine are not in this program (see specs/99_spec_only_topics.md).",
        "The PT cycle (~200 ms) is far faster than a real fan loop: keep Kp/Ki small (placeholders 0.2, 1.0).",
    ],
)

N["ahu_sat_reset"] = dict(
    topic="AHU supply air temperature setpoint reset (OAT-based limit plus Trim & Respond on cooling requests)",
    summary="T&R lowers SAT setpoint when zones request cooling; SATmax itself slides with outdoor air temperature.",
    reqs=[
        "Upper limit SATmax_oat = 18.3 C at OAT <= 15.6 C, falling linearly to SATmin 12.8 C at OAT >= 21.1 C.",
        "T&R: SP0 = upper limit, SPmin = SATmin, SPmax = upper limit, trim +0.2 K, respond -0.3 K per request, cap 0.5 K, Td 10 min, T 2 min, I = 2.",
    ],
    logic=["2P-LC(OAT: 18.3 @ 15.6, 12.8 @ 21.1) -> HLL(SATmax, x, SATmin) = upper limit.", "T&R macro with Dir = -1 and SPmax = the upper limit point (clamp re-evaluated every scan, so SP follows the limit down)."],
    live=[("1", "OAT 0 / 18 / 30", "upper limit 18.3 / 15.9 / 12.8"), ("2", "R = 10 for > Td + T", "SP = 17.8 then steps -0.5 K to 12.8")],
    gaps=[
        "Defaults recalled from published G36 values (65 F / 55 F, 60-70 F OAT), converted to C, NOT verified. G36's Warm-up and 'minimum SAT in humid climates' variants are not covered.",
        "SAT control loops (heating coil / cooling coil / economizer sequencing) are only partly covered: g36_economizer exports the cooling demand loop; the coil sequencing is left to the job.",
    ],
)

N["min_oa"] = dict(
    topic="Minimum outdoor air / ventilation control (damper position vs fan speed, or OA airflow PID)",
    summary="Two selectable methods produce the minimum OA damper position consumed by the economizer program.",
    reqs=[
        "Method 0: minimum position interpolated between a value at low and high supply fan speed and clamped to the pair.",
        "Method 1: PID on measured OA airflow vs Vot (OA flow setpoint, input), output 0..100 % damper.",
    ],
    logic=["2P-LC(fan speed) + HLL(max, x, min) = position method.", "OA% = OAflow / max(Vot,1) x 100; PID(SP = OA%, FB = 100) (E = 100 - OA%); Ki gated by fan run AND method.", "Switch(method, airflow result, position result) = min_pos."],
    live=[("1", "method 0, speed 20/30/65/100", "pos 20/20/16/12"), ("2", "method 1, Vot 1000, flow 500", "pos rises; flow 1500 -> falls")],
    gaps=[
        "Vot (system minimum OA flow, from zone ventilation requirements) is an INPUT: its calculation is not implemented (spec-only).",
        "Position-method end points are placeholders; G36 defines them from TAB (minimum at design and at minimum flow).",
        "Division by zero is undocumented in Optergy: Vot is guarded by max(Vot, 1).",
    ],
)

N["freeze"] = dict(
    topic="Mixed-air low limit / freeze protection (simplified two-level version)",
    summary="Level 1 blocks the economizer and requests the HW coil open; Level 2 (or a hardware freezestat) latches a trip that closes the OA damper. "
            "This is NOT the full staged G36 freeze-protection sequence.",
    reqs=[
        "L1: MAT < 4.4 C for 5 min with fan running (1 K release hysteresis).",
        "L2: MAT < 2.0 C for 15 min, or hardware freezestat, latches a trip until operator reset (reset wins).",
        "Outputs: L1 flag, trip flag, 'open HW coil' request (L1 or trip).",
    ],
    logic=["Comparator(limit, MAT) with RDB hysteresis -> And(fan run) -> DOM(delay).", "Latch Gate SET = Or(L2, freezestat), RESET = operator reset; Or(L1, trip) = HW open request."],
    live=[("1", "MAT 3.0 for 310 s", "L1 = 1, trip 0, hw_open 1"), ("2", "MAT 1.0 for 910 s", "trip = 1"), ("3", "MAT 20", "trip stays 1"), ("4", "reset = 1", "trip = 0"), ("5", "freezestat = 1", "trip = 1 at once")],
    gaps=[
        "G36 uses multiple freeze-protection stages with defined temperatures, SAT-based triggers and actions (fan shutdown, valve positions, alarm levels). The levels and "
        "times here are PLACEHOLDERS; do not treat as G36-compliant. Always keep a hardwired freezestat.",
        "Safety ordering: the OA damper close is the LAST switch in g36_economizer so no override can bypass it (plugin rule); the supply-fan shutdown action is NOT generated (wire the trip BV into the fan enable chain by hand).",
        "Latch retention across a power cycle is UNCONFIRMED (plugin gaps.md item 3).",
    ],
)

N["economizer"] = dict(
    topic="Economizer: modulating damper control, high-limit lockout, differential dry-bulb / enthalpy, and OA damper arbitration",
    summary="Enables the economizer with fixed dry-bulb high limit, optional differential dry-bulb and optional differential enthalpy; modulates the OA "
            "damper from the AHU cooling demand loop; arbitrates minimum OA, fan-off and freeze trip into the OA damper command.",
    reqs=[
        "Enable only when: fan proven, not Warm-up, freeze level 1 inactive, OAT below the high limit (1 K hysteresis), differential dry-bulb "
        "(RAT - OAT > offset, optional) and differential enthalpy (RAh - OAh > offset, optional) pass; enable after a 10 min delay, disable immediately.",
        "Cooling demand loop: PID on SAT vs SAT SP (direct), 0..100 %, zero when fan off.",
        "Economizer enabled: OA damper = min position at loop 0 rising linearly to 100 % at loop = 'full at' (50 %); not enabled: minimum position.",
        "Fan off: OA damper 0. Freeze trip: OA damper 0 (last block in the chain). Return damper = 100 - OA damper.",
    ],
    logic=["Comparators (TDB = hysteresis) for dry-bulb and differential; Or(NOT use_x, ok) for the optional tests; And of six conditions -> DOM(delay).",
           "PID -> 2P-LC -> HLL -> Switch(fan) = cooling loop (exported).",
           "2P-LC(loop: min@0 .. 100@full) -> HLL(100, x, min) -> Switch(econ, x, min) -> Switch(fan, x, 0) -> Switch(trip, 0, x) = OA damper."],
    live=[("1", "OAT 10, RAT 23, fan on, 700 s", "econ_en = 1"), ("2", "OAT 25", "econ_en = 0 next scan"), ("3", "SAT far above SP for 10 min", "loop > 50, OA damper 100, RA damper 0"),
          ("4", "freezestat = 1", "OA damper 0 (latched until reset)"), ("5", "fan off", "OA damper 0")],
    gaps=[
        "Enthalpy: the Enthalpy block's stored type/pins were never seen in a sample file, so the generator cannot place it. Compute OA/RA enthalpy with the PT "
        "Enthalpy block by hand and point the oa_h / ra_h inputs at its outputs (spec-only step). Units/°C-°F selection UNCONFIRMED.",
        "Dry-bulb high limit (24 C) is climate-zone dependent; G36 tabulates limits - set per job.",
        "Coil sequencing (heating valve / cooling valve vs economizer over the loop range) is not generated; the loop is exported for that.",
        "'Full at' = 50 % loop is a typical sequencing choice, UNVERIFIED against G36.",
        "Hardware: OA and RA dampers share the output; the complement is software only.",
    ],
)

N["return_fan"] = dict(
    topic="Return fan (airflow tracking or building-pressure control) and relief damper",
    summary="Return fan speed tracks supply airflow minus an offset, or holds building pressure; relief damper opens with the return fan and OA damper.",
    reqs=[
        "Method 0: return flow target = max(supply flow - offset, 0); PID on % of design flow.",
        "Method 1: PID on building static pressure vs SP (direct: more speed when pressure is high).",
        "Speed min 20 %, zero when supply fan is off; return fan starts with the supply fan.",
        "Relief damper 100 % when return fan commanded and OA damper > 5 % (2 % hysteresis), else 0.",
    ],
    logic=["Target = HLL(9999, Sub(sf, offset), 0); percent of design (Division guarded by max(design,1)); PID(SP = return%, FB = target%).",
           "Pressure PID(SP = Pb setpoint, FB = Pb); Switch(method) -> HLL(100, x, min) -> Switch(sf_run).",
           "Comparator(OA damper > 5) And return fan cmd -> Switch(100, 0)."],
    live=[("1", "sf 4000, offset 500, plant rf_flow = 40 x speed", "rf_flow converges to 3500 +/- 60"), ("2", "oa_damper 100", "relief 100"), ("3", "sf_run 0", "speed 0, cmd 0")],
    gaps=["Gains/offset/design flow are placeholders. Barometric relief or modulating relief damper control by building pressure is not implemented. Return fan failure and "
          "sensor-fault fallback are not implemented."],
)

_PLANT_GAPS = [
    "SIMPLIFIED versions: not the full G36 plant sequences (no pump staging by flow, bypass valve, minimum flow, chiller/boiler lead-lag rotation, "
    "CHW isolation valves, primary/secondary arrangements, condenser water).",
    "Request inputs R_dp / R_st are single integer AVs you must fill: e.g. the number of AHU coil valves > 95 % (for CHW) from the AHU programs.",
    "All defaults are plant-neutral placeholders; DP in kPa.",
]

N["chw_plant"] = dict(
    topic="CHW plant reset (simplified): loop DP setpoint reset and CHW supply temperature reset by Trim & Respond, plus a pump speed loop",
    summary="Two T&R instances (DP and supply temperature) plus a PID pump speed loop.",
    reqs=["DP SP: SP0 80, 30..150 kPa, trim -2, respond +3/request, cap 6, Td 15 min, T 5 min, I 2.",
          "CHWST SP: SP0 6.5 C, 5.5..9 C, trim +0.1 K, respond -0.2 K/request (cap 0.4), Td 15 min, T 5 min, I 2.",
          "Pump PID holds DP at the DP SP; min 30 %; zero when pump not proven."],
    logic=["Two copies of the T&R macro (see g36_trim_respond); pump PID(SP = DP, FB = DPsp)."],
    live=[("1", "pump_run 1, R_dp 6", "after ~Td + T the DP SP = 86 (cap 6)"), ("2", "R_st 0", "CHWST SP trims +0.1 to 6.6"), ("3", "DP 40 vs SP 86", "pump speed rises")],
    gaps=_PLANT_GAPS,
)

N["hw_plant"] = dict(
    topic="HW plant reset (simplified): loop DP setpoint reset and HW supply temperature reset by Trim & Respond, plus a pump speed loop",
    summary="As the CHW plant with HWST: more requests RAISE the supply temperature setpoint.",
    reqs=["DP SP as CHW; HWST SP: SP0 82 C, 50..82 C, trim -0.5 K, respond +1.0 K/request (cap 2.0), Td 15 min, T 5 min, I 2."],
    logic=["Same blocks as the CHW plant with Dir = +1 on the temperature reset."],
    live=[("1", "pump_run 1, R_st 0", "after Td + T the HWST SP trims -0.5 K per T"), ("2", "then R_st 5", "SP steps +2.0 K per T back up, clamped at 82")],
    gaps=_PLANT_GAPS + ["HWST SP0 = SPmax = 82 means a step up is clamped immediately after start; G36 starts HWST resets from a plant-specific value - set SP0 below SPmax if you want upward steps."],
)

N["boiler_staging"] = dict(
    topic="Boiler staging (simplified two-stage, request- and temperature-based)",
    summary="Stage 1 on requests with enable/disable delays and min on/off; Stage 2 when supply temperature is short of setpoint.",
    reqs=["Plant wanted = enable AND (requests - ignore) > 0.", "Stage 1 = Anti-Short-Cycle(DOB(off delay, DOM(on delay, wanted)), min on, min off).",
          "Stage 2 requested when Stage 1 on and Tsp - Tsup > deviation (3 K) for 10 min; releases when Tsup > Tsp + 1 K for 10 min; ASC min on/off."],
    logic=["Comparator(Plus = Tsp, Minus = Tsup, TDB = deviation, RDB = recovery); DOM/DOB; ASC(On, In, Off)."],
    live=[("1", "enable, R 3, 58 vs 60", "stage 1 on after ~5 min"), ("2", "Tsup 55", "stage 2 on after ~10 min"), ("3", "Tsup 62", "stage 2 off after ~10 min"), ("4", "R 0", "stage 1 off after delays")],
    gaps=["Lead/lag rotation, minimum-flow, return-water protection and N-stage logic are spec-only (see specs/99_spec_only_topics.md).",
          "Anti-Short-Cycle min on/off units are UNCONFIRMED (seconds assumed; plugin gaps.md item 5); use P864 >= 6.3.0 (ASC bug).",
          "Min on/off must also be enforced by the boiler's own controls."],
)

N["chiller_staging"] = dict(
    topic="Chiller staging (simplified two-stage, request- and temperature-based)",
    summary="Same as the boiler version with the temperature sense reversed.",
    reqs=["Stage 2 requested when Tsup - Tsp > deviation (3 K) for 10 min; releases when Tsup < Tsp - 1 K for 10 min."],
    logic=["Comparator(Plus = Tsup, Minus = Tsp, TDB = deviation, RDB = recovery); DOM/DOB; ASC."],
    live=[("1", "enable, R 4, Tsup 7.0 vs 6.5", "stage 1 on, stage 2 off"), ("2", "Tsup 10.0", "stage 2 on after ~10 min")],
    gaps=["As the boiler version; real chiller staging should use plant load (flow x delta T) rather than temperature error alone - spec-only."],
)

N["alarms"] = dict(
    topic="Alarm time delay and suppression (zone high/low temperature alarms)",
    summary="Zone temperature alarms with a delay, suppressed for a time after any setpoint or mode change, and disabled when unoccupied or the enable input is off.",
    reqs=["High alarm: Tz > Tclg + 3 K for 10 min (0.5 K release); low alarm: Tz < Thtg - 3 K for 10 min.",
          "Suppress both for 30 min after any change in Tclg, Thtg or zone mode (change detected by comparing with the previous scan value); initial power-up counts as a change.",
          "No alarms in Unoccupied mode or when the enable input is 0."],
    logic=["For each tracked value: Subtraction(cur, prev) -> abs via HLL(9999, d, -d) -> Comparator(> threshold). Or of the three -> DOB(suppress time) = suppressed.",
           "Alarm: Comparator -> And(armed) -> DOM(delay). Previous-value Transfer blocks are LAST in sequence (read-before-write is the intended mechanism)."],
    live=[("1", "occ, Tz 29 (Tclg 23.9)", "suppressed ~30 min after start, then a_high after a further 10 min"), ("2", "change occ clg", "suppressed = 1, a_high = 0, delay restarts afterwards"), ("3", "unoccupied", "a_high = 0")],
    gaps=["Suppression times, delays and deviations are placeholders; G36 defines alarm levels (1-4) and per-alarm suppression rules - only the temperature alarms are implemented.",
          "Alarm routing/acknowledge is handled by the Proton alarm system, not by this program: create alarm definitions on the BVs."],
)
