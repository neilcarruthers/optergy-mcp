#!/usr/bin/env python3
"""Generate the hot-water-plant documentation from the program definitions (OFFLINE ONLY):
     conformance/hwplant_matrix.md   clause-by-clause matrix
     interfaces/hwplant.md           shared point interface
     specs/hwplant_<program>.md      program specs (plugin program-spec-template format)
Run from g36v2/:  python3 tools/make_hwplant_docs.py
Needs the extracted standard text for printed-page lookup: set HW_STD_TXT (pdftotext -layout -f 1 -l 292 <pdf> out.txt)."""
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import prog_hwplant as hw                       # noqa: E402
from hwplant_matrix_rows import ROWS            # noqa: E402

STD_TXT = os.environ.get("HW_STD_TXT", "/tmp/claude-1000/-home-neil/d5758df5-5226-4d1d-bf46-de0748eac994/scratchpad/all.txt")

# ------------------------------------------------------------------------------------------------
# printed page lookup in the standard text
# ------------------------------------------------------------------------------------------------
_LINES = open(STD_TXT, encoding="utf-8").read().replace("\x0c", "").split("\n") if os.path.exists(STD_TXT) else []
_FOOT = []
for _i, _l in enumerate(_LINES):
    m = re.match(r"^\s*ASHRAE Guideline 36-2021\s+(\d+)\s*$", _l) or re.match(r"^\s*(\d+)\s+ASHRAE Guideline 36-2021\s*$", _l)
    if m:
        _FOOT.append((_i, int(m.group(1))))


def page_of_line(i):
    for j, p in _FOOT:
        if j >= i:
            return p
    return None


_LEVEL = {"num": r"^ {{19,24}}{c}\.\s", "let": r"^ {{14,19}}{c}\.\s", "rom": r"^ {{23,29}}{c}\.\s"}
_ROMAN = {"i", "ii", "iii", "iv", "v"}


def clause_line(path, snippet=None):
    """index of the line where `path` starts (first-match descent through the printed indentation levels)"""
    m = re.match(r"^(\d+(?:\.\d+)+)(.*)$", path)
    if not m or not _LINES:
        return None
    num, rest = m.group(1), m.group(2)
    # numeric start: the line beginning with the clause number
    pat = re.compile(r"^\s*" + re.escape(num) + r"\.?\s+\S")
    start = None
    for i, l in enumerate(_LINES):
        if "...." not in l and pat.match(l):
            start = i
            break
    if start is None:
        return None
    # skip the table of contents hits (they are before line 1500) and the first match is the body heading
    idx = start
    parts = [p for p in re.split(r"\.", rest.split(" ")[0]) if p]
    prev_kind = None
    for c in parts:
        found = None
        if c.isdigit():
            pats, kind = [_LEVEL["num"].format(c=c)], "num"
        elif c in _ROMAN and prev_kind == "num":
            pats, kind = [_LEVEL["rom"].format(c=c)], "rom"
        else:
            pats, kind = [_LEVEL["let"].format(c=c)], "let"
        prev_kind = kind
        for pt in pats:
            r = re.compile(pt)
            for j in range(idx + 1, min(idx + 700, len(_LINES))):
                if r.match(_LINES[j]):
                    found = j
                    break
            if found:
                break
        if found is None:
            return idx
        idx = found
    if snippet:
        for j in range(idx, min(idx + 400, len(_LINES))):
            if snippet in _LINES[j]:
                return j
    return idx


def clause_page(path, snippet=None):
    p = path.split(" ")[0]
    if " " in path and not snippet:
        tail = path.split(" ", 1)[1]
        if tail.startswith("FC#"):
            snippet = tail
    i = clause_line(p, snippet)
    return page_of_line(i) if i is not None else None


# ------------------------------------------------------------------------------------------------
# test coverage map (first matching rule wins): clause regex -> test functions in tests/test_hwplant.py
# ------------------------------------------------------------------------------------------------
TESTMAP = [
    (r"^5\.21\.2\.(4|5)", "test_end_to_end_primary_only_condensing_sequence, test_dedicated_pumps_sequence_5_21_2_4_and_5_21_3_10, test_primary_secondary_lead_boiler_waits_for_secondary_pump_5_21_2_4"),
    (r"^5\.21\.2", "test_plant_enable_disable_matches_reference, test_plant_enable_ignores_and_lockout_hysteresis, test_interface_defaults_of_5_21_2"),
    (r"^5\.21\.3\.5|^5\.21\.3\.6", "test_qrequired_rolling_average_and_formula, test_qrequired_secondary_meter_form_5_21_3_6, test_units_conversion_of_qrequired_constant"),
    (r"^5\.21\.3\.7", "test_stage_tables_bstagemin_and_minflow"),
    (r"^5\.21\.3\.9\.e", "test_weighted_average_supply_temperature_5_21_3_9_e_and_6_15"),
    (r"^5\.21\.3\.9\.(a|b)", "test_staging_minimum_runtime_and_timer_reset"),
    (r"^5\.21\.3\.9\.[fg]\.1\.ii", "test_staging_condensing_bypass_stage_down, test_bypass_open_comparator_does_not_stick_at_zero"),
    (r"^5\.21\.3\.9\.[fg]", "test_staging_condensing_primary_only_5_21_3_9_f_g, test_staging_failsafe_10F_15min"),
    (r"^5\.21\.3\.9\.[hi]", "test_staging_condensing_variable_primary_secondary_5_21_3_9_h_i, test_staging_failsafe_10F_15min"),
    (r"^5\.21\.3\.9\.[jk]", "test_staging_non_condensing_5_21_3_9_j_k"),
    (r"^5\.21\.3\.9\.[l-o]", "test_staging_hybrid_5_21_3_9_l_to_o"),
    (r"^5\.21\.3\.(2|3|4|8)|^5\.21\.3\.9\.c", "test_boiler_rotation_lead_lag_5_1_15_3_and_faulted_boiler, test_hybrid_lead_lag_is_per_group_and_dedicated_primary_pumps_are_not_headered"),
    (r"^5\.21\.3\.13", "test_hybrid_noncondensing_first_boiler_waits_5_21_3_13"),
    (r"^5\.21\.3\.1(0|1|2|4|5|6|7)", "test_dedicated_pumps_sequence_5_21_2_4_and_5_21_3_10, test_end_to_end_primary_only_condensing_sequence"),
    (r"^5\.21\.3", "test_staging_*"),
    (r"^5\.21\.4\.1", "test_hwst_reset_parameters_and_behaviour, test_tr_informative_example_5_1_14_4"),
    (r"^5\.21\.4", "test_hwst_spmin_for_plant_types_and_hybrid_setpoints"),
    (r"^5\.21\.5", "test_condensation_control_primary_only_5_21_5_1_2, test_condensation_control_secondary_and_variable_primary_5_21_5_3_to_5_8"),
    (r"^5\.21\.6\.1[2-7]|^5\.21\.6\.14", "test_primary_secondary_variable_primary_speed_5_21_6_12_to_6_17, test_primary_pump_speed_requests_and_tr_5_21_6_14_to_6_16"),
    (r"^5\.21\.6\.15", "test_weighted_average_supply_temperature_5_21_3_9_e_and_6_15"),
    (r"^5\.21\.6\.[789]|^5\.21\.7\.[789]", "test_pump_dp_cascade_local_setpoint_5_21_6_7_to_6_9"),
    (r"^5\.21\.6\.6|^5\.21\.7\.6", "test_pump_dp_multiple_sensors_high_signal_select_5_21_6_6"),
    (r"^5\.21\.6\.5|^5\.21\.7\.5", "test_pump_dp_loop_holds_hw_dpmax_reverse_acting_5_21_6_5"),
    (r"^5\.21\.6\.10", "test_primary_only_constant_speed_pumps_staged_with_boilers_5_21_6_10, test_primary_pumps_lead_enable_and_flow_staging_5_21_6_2_and_6_4"),
    (r"^5\.1\.15\.4\.b\.1", "test_pump_deceleration_limit_1_hz_per_s_when_disabled_5_1_15_4_b_1"),
    (r"^5\.21\.6\.(1|2|4|10|11)", "test_primary_pumps_lead_enable_and_flow_staging_5_21_6_2_and_6_4, test_lead_lag_three_pump_example_5_1_15_3"),
    (r"^5\.21\.6\.3", "test_dedicated_pumps_sequence_5_21_2_4_and_5_21_3_10"),
    (r"^5\.21\.7\.11", "test_constant_speed_secondary_staged_with_primary_even_with_flow_meter_5_21_7_11, test_secondary_pumps_5_21_7"),
    (r"^5\.21\.7", "test_secondary_pumps_5_21_7"),
    (r"^5\.21\.8", "test_min_flow_bypass_valve_5_21_8, test_stage_tables_bstagemin_and_minflow"),
    (r"^5\.21\.9", "test_performance_monitoring_5_21_9"),
    (r"^5\.21\.10\.(1|2)$", "test_maintenance_interval_alarms_3000h_2000h_and_reset_on_ack"),
    (r"^5\.21\.10\.5", "test_pump_alarms_levels_and_delays_5_21_10_5"),
    (r"^5\.21\.10\.(3|4|6)", "test_boiler_valve_and_temperature_alarms"),
    (r"^5\.21\.10\.(7|8)", "test_bypass_valve_feedback_and_sensor_failure_alarms"),
    (r"^5\.21\.11\.(9|12|4\.(c|d|e))", "test_afdd_suspension_and_counters_5_21_11_9"),
    (r"^5\.21\.11", "test_afdd_operating_state_and_delays_5_21_11_2_and_11, test_afdd_fault_conditions_in_test_mode"),
    (r"^5\.1\.14", "test_tr_informative_example_5_1_14_4, test_hwst_reset_parameters_and_behaviour"),
    (r"^5\.1\.15\.3", "test_lead_lag_three_pump_example_5_1_15_3"),
    (r"^5\.1\.15", "test_pump_fault_and_hand_rules_5_1_15_5, test_boiler_rotation_lead_lag_5_1_15_3_and_faulted_boiler"),
    (r"^5\.1\.19", "test_system_ok_and_plant_on_5_1_19"),
]


def tests_for(clause):
    for pat, t in TESTMAP:
        if re.search(pat, clause):
            return t
    return None


# ------------------------------------------------------------------------------------------------
# matrix
# ------------------------------------------------------------------------------------------------
def write_matrix():
    out = []
    cnt = Counter()
    rows = []
    for r in ROWS:
        clause, req, status, impl, note = r[:5]
        snip = r[5] if len(r) > 5 else None
        assert len(req.split()) <= 25, (clause, len(req.split()))          # paraphrase limit of the brief
        pg = clause_page(clause, snip)
        if status in ("FULL", "PARTIAL"):
            t = tests_for(clause)
            note = (note + " " if note else "") + (f"[tests: {t}]" if t else "[no dedicated test: parameter / interface point, see the point schedule in the spec]")
        rows.append((clause, pg, req, status, impl, note, snip))
        cnt[status] += 1
    n = len(rows)
    out.append("# Conformance matrix: hot water plant (area `hwplant`)\n")
    out.append("Standard: ASHRAE Guideline 36-2021, Section 5.21 Hot Water Plant (printed p.233-259) with the matching Section 4.11 point list (p.38-39), the Section 3 values it depends on "
               "(3.1.8, 3.2.4; p.16-18, 23-24) and the clauses of 5.1 it references (5.1.14, 5.1.15, 5.1.19). Clause numbers and page numbers are as printed.\n")
    out.append("Programs (generator `tools/prog_hwplant.py`, docs `tools/make_hwplant_docs.py`, tests `tests/test_hwplant.py`, interface `interfaces/hwplant.md`, specs `specs/hwplant_*.md`): "
               "`g36hw_requests` (RQ), `g36hw_enable` (EN), `g36hw_staging` (ST), `g36hw_boilers` (BO), `g36hw_pumps` (PU), `g36hw_dpremote` (DR), `g36hw_secpumps` (SP), `g36hw_bypass` (BY), `g36hw_alarms` (AL), `g36hw_monitor` (MO), `g36hw_afdd` (AF). "
               "`hw.xxx` are shared point keys (see the interface). Page names after a slash are the Programming Tool pages of that program (see the specs).\n")
    out.append("**Meaning of FULL:** implemented in the block graph exactly with the standard's default values, equations, delays and conditional logic, "
               "and exercised by the tests named in the Note column of `tests/test_hwplant.py` (Python reference models written from the standard compared with the block graph run in `tools/ddcsim.py`, plus the numeric examples printed in the standard); "
               "rows for parameters and interface points that no behavioural test needs say so. "
               "Nothing has been imported into or run on an Optergy controller; the simulator is a model of the documented block semantics, not the engine. "
               "PARTIAL / NOT-IN-PT / NOT-APPLICABLE rows state exactly what is missing.\n")
    out.append("**Counts (%d rows):** FULL %d, PARTIAL %d, NOT-IN-PT %d, NOT-APPLICABLE-OUT-OF-SCOPE %d.\n" % (
        n, cnt["FULL"], cnt["PARTIAL"], cnt["NOT-IN-PT"], cnt["NOT-APPLICABLE-OUT-OF-SCOPE"]))
    out.append("**Plant configurations offered** (switch parameters, all runtime BV/AV; the standard's 'retain ... delete otherwise' notes): "
               "plant type follows from `hw.n_cond` / `hw.n_nc` (condensing, non-condensing, hybrid; up to 4 boilers, identical within a group, stage = number of boilers, condensing boilers first); "
               "`hw.cfg_po` primary-only (1) or primary-secondary (0); `hw.cfg_ded` dedicated pumps (1) or headered (0); `hw.cfg_pri_vsd`, `hw.cfg_sec_vsd` pump speed type; "
               "`hw.has_bypass`; `hw.q_sec` Qrequired source; `hw.dec_mode` variable-primary method; `hw.dp_casc` DP sensor wiring; `hw.cfg_sec_flow`; `hw.hwst_wavg`. "
               "Not offered: pony / unequal boiler stage tables and the swap sequences (5.21.3.10.a,g, 5.21.3.11.a, 5.21.8.2), separate pump groups per hybrid loop, manual staging order override.\n")
    out.append("**Interpretations where the standard is ambiguous (most literal reading chosen):** "
               "(1) 'completion of every stage change' (5.21.3.9.b) = the lag boiler is enabled (30 s) or the valve / pump of a disabled boiler is closed (3 min); every stage-condition timer is held at zero until then. "
               "(2) The flow condition 5.21.3.9.f.2.ii / h.2.ii is evaluated without a timer; only f.2.i carries the 10 minutes. "
               "(3) 5.21.5.5 says P-only loop while the commentary speaks of a slow PID biased 100 %; the P-only mapping is implemented. "
               "(4) 5.21.11.7 lists fault conditions with numbers that differ from the table of 5.21.11.6; the table numbering and its 'applies to OS' column are used. "
               "(5) 5.21.11.9.a (suspend when no pumps operate) is applied to every pump-dependent fault condition but not to FC#1-#3, whose equations require the pumps off. "
               "(6) The 5-minute Qrequired buffer starts at zero at power-up; pump flow-staging timers restart after every pump count change. "
               "(7) With identical boilers an unavailable stage is always at the top of the stage table, so 'skip unavailable stages' (5.21.3.9.c) is degenerate; replacement of a faulted running boiler by the next boiler in order is implemented (5.1.15.5.b.2.ii). "
               "(8) The SystemOK thresholds of 5.1.19 are designer values; placeholders are provided.\n")
    out.append("| Clause | Requirement | Status | Implemented in | Note |")
    out.append("|---|---|---|---|---|")
    for clause, pg, req, status, impl, note, snip in rows:
        cl = clause + (f" (p.{pg})" if pg else "")
        esc = lambda s: s.replace("|", "\\|")
        out.append(f"| {esc(cl)} | {esc(req)} | {status} | {esc(impl)} | {esc(note)} |")
    path = os.path.join(ROOT, "conformance", "hwplant_matrix.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(out) + "\n")
    missing = [r[0] for r in rows if r[1] is None]
    return cnt, n, missing




# ------------------------------------------------------------------------------------------------
# program documentation
# ------------------------------------------------------------------------------------------------
SHORT = {"requests": "RQ", "enable": "EN", "staging": "ST", "boilers": "BO", "pumps": "PU", "dpremote": "DR", "secpumps": "SP", "bypass": "BY",
         "alarms": "AL", "monitor": "MO", "afdd": "AF"}
TITLE = {
    "requests": "Request summation (AHU and zone hot-water requests -> plant inputs)",
    "enable": "Plant enable / disable and HWST reset (5.21.2, 5.21.4)",
    "staging": "Boiler staging: Qrequired, stage tables, availability, stage up/down (5.21.3)",
    "boilers": "Boiler lead/lag, enable sequencing, isolation valves / dedicated pumps, minimum flow setpoint (5.21.3)",
    "pumps": "Primary hot water pumps and the HW DP loop (5.21.6)",
    "dpremote": "Remote DP loops that reset the local DP setpoint (5.21.6.7-.9, 5.21.7.7-.9)",
    "secpumps": "Secondary hot water pumps (5.21.7)",
    "bypass": "Condensation control and minimum flow bypass valve (5.21.5, 5.21.8)",
    "alarms": "Alarms, equipment fault / hand detection, SystemOK (5.21.10, 5.1.15.5, 5.1.19)",
    "monitor": "Performance monitoring (5.21.9)",
    "afdd": "Automatic fault detection and diagnostics (5.21.11)",
}
PAGE_CLAUSE = {
    "requests": {"sum": "interface: post-multiplier request sums (5.1.14.2.c), 5.21.2.2.a, 5.21.4.1 (R), 5.21.7.2"},
    "enable": {"enable": "5.21.2.2.a-c, 5.21.2.3.a-c", "hwst_reset": "5.21.4.1 (T&R, 5.1.14.4), 5.21.4.3.b (SPmin)", "boiler_sp": "5.21.4.2, 5.21.4.3.a, 5.21.4.3.c"},
    "staging": {"qrequired": "5.21.3.5 (primary meter) / 5.21.3.6 (secondary meter)", "tables": "5.21.3.1 (stage table), 5.21.3.7 (B-STAGEMIN), 5.21.8.1",
                "availability": "5.21.3.8 (availability), 5.21.3.9.c (skip unavailable stages)",
                "conditions": "5.21.3.9.b (timers reset at completion of a stage change)", "lookups": "5.21.3.7, 5.21.3.9.f-o (values of the current / next / lower stage)",
                "failsafe_runtime": "5.21.3.9.a (minimum runtime), 5.21.3.9.f.3 / h.3 / j.3 / l.3 / n.3 (failsafe)",
                "stage_up": "5.21.3.9.f.1-2, h.1-2, j.1-2, l.1-2, n.1-2 (availability and efficiency conditions)",
                "stage_down": "5.21.3.9.g, i, k, m, o (stage down)", "stage": "5.21.3.9 (stage change), 5.21.2.2 (lowest stage on enable)",
                "exports": "interface to g36hw_boilers"},
    "boilers": {"tables": "5.21.8.1.a (MinFlowRatio)", "runtime": "5.1.15.2 (Staging Runtime), 5.21.10.2", "rank": "5.21.3.2, 5.1.15.3, 5.1.15.5.b.2.ii (lead/lag order)",
                "wanted": "5.21.3.2, 5.21.3.3, 5.21.3.4 (boilers called by the stage, faulted boilers disabled)",
                "sequence": "5.21.2.4.a/c/e, 5.21.2.5, 5.21.3.10.c-f, 5.21.3.11.b-e, 5.21.3.13.b-c (valve / pump / 30 s / 3 min sequence)",
                "outputs": "5.21.4.3.b (non-condensing running), 5.21.6.2 (any valve open), 5.21.6.10 (valve count), 5.21.8.1.b, 5.21.3.10.b / 5.21.3.11.f (HW-MinFlowSP)",
                "weighted_temps": "5.21.3.9.e, 5.21.6.15 (design-flow weighted temperatures)", "maintenance": "5.21.10.2"},
    "pumps": {"primary_lead": "5.21.6.2 (lead pump), 5.21.6.4 (flow staging), 5.21.6.10-.11 (staged with boilers)",
              "primary_group": "5.21.6.1 (lead/lag), 5.1.15.3, 5.1.15.5.b.2.i, 5.1.15.5.c, 5.21.10.1",
              "dp_control": "5.21.6.5-.9 (DP loops, high signal, remote / local cascade)", "primary_speed": "5.21.6.12-.17 (decoupler flow, requests, T&R, MinPriCondSpd)"},
    "dpremote": {"remote_loops": "5.21.6.7, 5.21.6.9, 5.21.7.7, 5.21.7.9"},
    "secpumps": {"secondary_lead": "5.21.7.2 (lead pump), 5.21.7.3-.4 (staging), 5.21.7.11", "secondary_group": "5.21.7.1 (lead/lag), 5.1.15.3, 5.1.15.5, 5.21.10.1",
                 "secondary_speed": "5.21.7.5-.10 (DP speed, MaxSecCondSpd)"},
    "bypass": {"condensation": "5.21.5.1-.7", "bypass": "5.21.8.3-.6"},
    "alarms": {"pumps": "5.21.10.5, 5.1.15.5.b.1.i, 5.1.15.5.c", "boilers": "5.21.10.3, .4, .6, 5.1.15.5.b.1.iii", "valves": "5.21.10.7",
               "sensors": "5.21.10.8", "system_ok": "5.1.19.2-.4"},
    "monitor": {"plant": "5.21.9.2-.4, .6", "plant_stats": "5.21.9.7.b", "boilers": "5.21.9.5, 5.21.9.7.a"},
    "afdd": {"state": "5.21.11.2 (operating state), 5.21.11.4.a (rolling averages)", "counters": "5.21.11.4.c-.e (60-minute counters)",
             "suspend": "5.21.11.9, .12", "faults": "5.21.11.5-.7, .10, .11 (FC#1-#14)", "history": "internal (previous values, last in scan)"},
}
# defaults taken from the standard: parameter key -> clause
DEFAULT_CLAUSE = {
    "ign": "5.21.2.2.a", "sched": "5.21.2.1", "t_off_min": "5.21.2.2", "t_on_min": "5.21.2.3", "t_req_off": "5.21.2.3.a", "lot_hys": "5.21.2.3.b",
    "spmin_c": "5.21.4.1", "spmin_n": "5.21.4.1", "tr_td": "5.21.4.1", "tr_t": "5.21.4.1", "tr_i": "5.21.4.1", "tr_trim": "5.21.4.1", "tr_res": "5.21.4.1",
    "tr_resmax": "5.21.4.1", "cond_off": "5.21.4.3.c",
    "t_minrun": "5.21.3.9.a", "t_c_up": "5.21.3.9.f.2.i", "t_c_dn": "5.21.3.9.g.1.i", "t_n_up": "5.21.3.9.j.2", "t_n_dn": "5.21.3.9.k.1", "t_fs": "5.21.3.9.f.3",
    "pct_up_po": "5.21.3.9.f.2.i", "pct_up_vv": "5.21.3.9.h.2.i", "pct_dn_min": "5.21.3.9.g.1.i", "pct_dn_cap": "5.21.3.9.g.3", "pct_up_nc": "5.21.3.9.j.2",
    "fs_dev": "5.21.3.9.f.3", "hwrt_diff": "5.21.3.9.i.1.ii", "t_vlv_off": "5.21.3.10", "t_lag_en": "5.21.3.10.f", "t_hyb_wait": "5.21.3.13.b",
    "t_hyb_temp": "5.21.3.13.b", "mnt_boiler_h": "5.21.10.2", "mnt_pump_h": "5.21.10.1", "q_period": "5.21.3.5", "pri_min_spd": "3.2.4.4.a", "sec_min_spd": "3.2.4.4.a",
    "cond_t_hi": "5.21.5.1", "cond_t_lo": "5.21.5.1", "bflt_dt": "5.1.15.5.b.1.iii.c", "blow_dev": "5.21.10.4", "gas_cf": "5.21.9.2",
    "afdd_e_hwt": "5.21.11.5", "afdd_e_dp": "5.21.11.5", "afdd_e_fm": "5.21.11.5", "afdd_e_vfd": "5.21.11.5", "afdd_e_mfbv": "5.21.11.5", "afdd_condtemp": "5.21.11.5",
    "afdd_bstartsmax": "5.21.11.5", "afdd_osmax": "5.21.11.5", "afdd_stagemax": "5.21.11.5", "afdd_stagedelay": "5.21.11.5", "afdd_alarmdelay": "5.21.11.5",
    "afdd_testdelay": "5.21.11.5",
}
LIVE = {
    "requests": [("1", "rq_reset1 = 3, rq_reset2 = 2, rq_plant1 = 1, rq_plant2 = 1, rq_sec2 = 0", "R_reset = 5, R_plant = 2, R_plant_sec = 1")],
    "enable": [
        ("1", "R_plant = 1, OAT 5 C, sched = 1; wait", "hw.en = 1 after 15 min (900 s)"),
        ("2", "R_plant = 0 after plant enabled > 15 min", "hw.en = 0 after 3 min (180 s)"),
        ("3", "OAT = 24.6 C (> LOT + 1 F) with plant enabled > 15 min", "hw.en = 0"),
        ("4", "dist_run = 1, R_reset = 0", "st_sp = HWSTmax for Td = 10 min, then -1.11 K every 5 min down to SPmin"),
        ("5", "R_reset = 6 (I = 2)", "st_sp rises +3.89 K per step (SPres-max)"),
        ("6", "n_nc = 1, n_cond = 2, nc_run = 1", "SPmin 68.33 C; sp_cond = min(HWSTmax-cond, SP - 5.56 K)")],
    "staging": [
        ("1", "en = 1, pri_run = 1", "stage = 1 at once (lowest available stage)"),
        ("2", "Q = 1100 kW (200 % of B-STAGEMIN(2) = 800), flow 12 L/s", "stage 2 after about 15 min (5 min average + 10 min)"),
        ("3", "Q = 400 kW", "stage 1 after 5 min timers, minimum runtime 10 min and 3 min completion"),
        ("4", "hwst = st_sp - 6.1 K for 15 min, Q low", "stage up (failsafe)"),
        ("5", "boiler alarm on the running boiler", "boiler disabled, next boiler in order enabled"),
        ("6", "n_cond = 0, n_nc = 3, Q > 90 % of QbX of the current stage for 10 min", "stage up (non-condensing)")],
    "boilers": [
        ("1", "stage = 1, pri_run = 1", "b_vlv1 = 1 at once, b_en1 = 1 when the pump has proven"),
        ("2", "stage 1 -> 2", "b_vlv2 = 1, b_en2 = 1 after 30 s"),
        ("3", "stage 2 -> 1", "b_en (higher hours) = 0 at once, its b_vlv = 0 after 180 s"),
        ("4", "set runtimes B1 1000 h, B2 950 h, B3 900 h", "lead = B3, then B2, then B1"),
        ("5", "n_cond = 1, n_nc = 1, t_nc_up < 60 C", "first non-condensing valve waits 5 min; 0 s when t_nc_up > 60 C")],
    "pumps": [
        ("1", "any_vlv = 1", "one pump on (lowest hours first)"),
        ("2", "flow_p/phwf_design > 1/2 - 0.03 for 10 min", "second pump starts"),
        ("3", "dp1 below HW-DPmax", "pri_spd rises; dp1 above: falls to minimum speed"),
        ("4", "dp_casc = 1, dp1 = 0 / high", "local DP setpoint LocalHW-DPmax / 5 psi"),
        ("5", "cfg_po = 0, dec_flow > 0 / < 0", "pri_spd to B-MinPriPumpSpdStage / 100 %"),
        ("6", "the 3-pump example of 5.1.15.3", "order 3,2,1 -> 2,3,1 -> 2,1,3 -> 1,3,2")],
    "dpremote": [
        ("1", "dp_proven = 1, dp_r1 = 0 (far below HW-DPmax) for 20 min", "dp_rsp1 = LocalHW-DPmax"),
        ("2", "dp_r1 = 3 x HW-DPmax", "dp_rsp1 = 5 psi (34.47 kPa)")],
    "secpumps": [
        ("1", "en = 1, R_plant_sec = 1", "lead secondary pump on"),
        ("2", "flow_s/shwf_design > 1/2 - 0.03 for 10 min", "second pump on"),
        ("3", "cfg_sec_flow = 0, dp_loop = 95 for 5 min, 100 for 1 min, 28 % for 10 min", "stage up / up / down"),
        ("4", "max_sec_cond_spd = 55", "sec_spd limited to 55 %")],
    "bypass": [
        ("1", "t_ent = 137.5 F (58.6 C), nc_run = 1, cfg_po = 1", "min_cond_vlv = 50 %"),
        ("2", "t_ent = 135 F", "min_cond_vlv = 100 %"),
        ("3", "cfg_po = 0, pri_vsd = 1, t_ent 138.75 F / 136.25 F", "MinPriCondSpd 65 % (Bmin 30) / MaxSecCondSpd 55 %"),
        ("4", "pri_run = 0", "byp_cmd = 100 %"),
        ("5", "pri_run = 1, flow_p > minflow_sp", "byp_cmd falls to 0 %; opens again when flow_p < minflow_sp")],
    "alarms": [
        ("1", "pp_cmd1 = 1, pp_st1 = 0", "pp_flt1 at 18 s (latched), pp_a2_1 at 30 s"),
        ("2", "sp_cmd2 = 0, sp_st2 = 1", "sp_a4_2 and sp_hand2 at 75 s"),
        ("3", "b_vlv1 = 1, bv_open1 = 0, cfg_vlv_endsw = 1", "bv_flt1 at 90 s, bv_a2_1 at 180 s"),
        ("4", "b_en1 = 1 for 15 min, bt1 = setpoint - 8.4 K", "b_a3_1 at 15 min"),
        ("5", "hwst = -20 C", "sf_hwst = 1, sens_a2 = 1 (control sensor)"),
        ("6", "system conditions healthy for 5 min", "system_ok = 1")],
    "monitor": [
        ("1", "flow_p = 10 L/s, hwst 80 C, hwrt 60 C", "q_actual = 819.4 kW"),
        ("2", "gas_rate = 10 m3/h", "gas_kw = 103.5 kW"),
        ("3", "en = 1 for 1 h", "pl_rt_ytd = 1 h, pl_ld_ytd = 819 kWh"),
        ("4", "stat_year_roll pulse", "previous-year registers = old year-to-date, YTD = 0")],
    "afdd": [
        ("1", "one valve open, pump running", "OS = 2"),
        ("2", "hwst = SP - 6 F for 5 min average + 30 min", "fc6 = 1 (after AlarmDelay)"),
        ("3", "afdd_test pulse, then fault inputs", "fc1..fc11 immediately (delays 0)"),
        ("4", "stage change", "evaluation suspended 30 min"),
        ("5", "3 stage changes in 60 min", "fc14 = 1")],
}
OPEN = {
    "all": [
        "UNCONFIRMED (plugin gaps): Comparator behaviour exactly at equality (thresholds are chosen so ties do not matter; integer comparisons use a half-unit margin), "
        "Delay on Make / Break and Single Shot behaviour for delays of 0 s, Runtime block retention and reset across power cycles, Addition block with BV (0/1) inputs.",
        "Self-feedback blocks (T&R, shift registers, latches, counters) read their own output from the previous scan: the validator lists these as one-scan-lag warnings, intended.",
        "Timers use the program cycle (about 200 ms); delays of the standard are exact to within a few scans.",
        "Switch outputs are AV points even when they carry 0/1; only BV-typed points are negated.",
        "Not tested on any controller: the simulator is a model of the documented block semantics, not the Optergy engine.",
        "Gains Kp / Ki of the DP, decoupler and bypass loops have no standard value and are placeholders to tune in the field.",
    ],
}


def point_counts(p):
    c = Counter()
    for pt in p.points:
        c[pt["role"].rstrip("*")] += 1
    return c


def write_spec(key, p):
    name = p.name
    nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
    errs, warns = p.validate()
    sc = SHORT[key]
    # clause notes for blocks without a note
    cm = PAGE_CLAUSE.get(key, {})
    for pg, b in p.blocks:
        if b["type"] in ("Input", "Output"):
            continue
        if not b.get("note") and pg in cm:
            b["note"] = "cl. " + cm[pg]
    out = []
    out.append(f"# {name}: {TITLE[key]}\n")
    out.append("Target: Enterprise/Proton PT (P864-format project zip generated by tools/vendor/build_p864_project.py)   Tool: PT   Device instance(s): Local Device or any P864/Proton")
    out.append(f"Source SOO: ASHRAE Guideline 36-2021, {TITLE[key]}   Prepared: 2026-10-25   Status: DRAFT - not published, not imported; generated by `tools/prog_hwplant.py` (`prog_{key}`)\n")
    out.append(f"Blocks: {nb} logic blocks, {len(p.pages)} pages, validator errors {len(errs)} (warnings {len(warns)}: intended one-scan-lag reads of self-feedback blocks and of later-written shared points). "
               f"Sequence numbers {p.seq - 10 * nb if False else ''}increase by 10 from {min(b['seq'] for _, b in p.blocks if b['type'] not in ('Input', 'Output'))}.\n")
    out.append("## 0. Requirements implemented (clause numbers and printed pages of ASHRAE Guideline 36-2021)\n")
    out.append("| Clause | Requirement | Status | Implemented in | Note |")
    out.append("|---|---|---|---|---|")
    for r in ROWS:
        clause, req, status, impl, note = r[:5]
        if re.search(r"(^|[ /:;,(])" + sc + r"(/|:|,| |;|\)|$)", impl) or (key == "boilers" and "BO" in impl):
            snip = r[5] if len(r) > 5 else None
            pg = clause_page(clause, snip)
            esc = lambda s: s.replace("|", "\\|")
            out.append(f"| {esc(clause)}{(' (p.%s)' % pg) if pg else ''} | {esc(req)} | {status} | {esc(impl)} | {esc(note)} |")
    out.append("")
    out.append("### Parameter defaults taken from the standard\n")
    out.append("| Parameter point | Default | Units | Source clause (page) |")
    out.append("|---|---|---|---|")
    for pt in p.points:
        if pt["role"].rstrip("*") != "par":
            continue
        k = pt["key"]
        if k in DEFAULT_CLAUSE:
            cl = DEFAULT_CLAUSE[k]
            pg = clause_page(cl)
            out.append(f"| {pt['id']} {pt['name']} | {pt['default']} | {pt['unit']} | {cl} (p.{pg}) |")
    out.append("")
    out.append("Other parameters are project values from Sections 3.1.8 / 3.2.4 (no standard default; the default shown is a placeholder), configuration switches, or field-tuned loop gains.\n")
    out.append("## 1. Point schedule\n")
    out.append("Default band AV/BV 700 upward (`build_all(av_base, bv_base)`); every AV/BV must be created before Publish (Analog Values > Add; the Proton create dialog clamps AV instance numbers at 1999). "
               "Set each parameter's initial value to the Default shown. `IN` points are read-only here: bind them to the physical AI/BI or to the sibling programs' outputs. "
               "`(shared)` points are produced/consumed by sibling programs and carry the same instance number in each (see interfaces/hwplant.md). Block outputs are bound to scratch AV/BV points.\n")
    out.append(p.point_table())
    out.append("")
    out.append("## 2. Pages\n")
    out.append("| Page | Seq band | Clauses | Blocks |")
    out.append("|---|---|---|---|")
    for pg in p.pages:
        seqs = [b["seq"] for pgn, b in p.blocks if pgn == pg and b["type"] not in ("Input", "Output")]
        if seqs:
            out.append(f"| {pg} | {min(seqs)}-{max(seqs)} | {cm.get(pg, '')} | {len(seqs)} |")
    out.append("")
    out.append("## 3. Block table\n")
    out.append(p.block_table())
    out.append("")
    out.append("## 4. Expected Live-Mode results (test script; offline equivalents are in tests/test_hwplant.py)\n")
    out.append("| Step | Force (point = value @P8) | Expect |")
    out.append("|---|---|---|")
    for st, f, e in LIVE.get(key, []):
        out.append(f"| {st} | {f} | {e} |")
    out.append("")
    out.append("## 5. Open items / UNCONFIRMED behaviour to check before publish\n")
    for o in OPEN["all"]:
        out.append(f"- {o}")
    if key == "afdd":
        out.append("- Possible diagnoses reported with each fault (5.21.11.6): FC#1 DP sensor error; FC#2/#3 flow meter error; FC#4 VFD problem, pump mechanical problem, undersized pumps, DP setpoint too high, HWST too low, primary flow above the design flow of the operating boilers; "
                   "FC#5 bypass valve problem, boiler isolation valve problem, minimum loop DP setpoint too low; FC#6 boiler mechanical problem, primary flow above the design flow of the operating boilers, boiler sensor out of calibration; "
                   "FC#7 possible hot water system leak; FC#8 HWST setpoint too high, load too low (bypass raising the entering temperature), coils not designed for condensing; FC#9 HWST setpoint too low; "
                   "FC#10/#11 sensor out of calibration; FC#12 poorly tuned loop or mechanical problem; FC#13 boiler oversized or insufficient turndown, stage-up threshold too low; FC#14 staging thresholds and delays need adjustment.")
    path = os.path.join(ROOT, "specs", f"hwplant_{key}.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(out) + "\n")
    return nb, len(errs)


def write_interface(reg, progs):
    order = list(progs.keys())
    out = []
    out.append("# Interface: hot water plant (area `hwplant`)\n")
    out.append("Standard: ASHRAE Guideline 36-2021 Section 5.21 (printed p.233-259), 4.11 (p.38-39), 3.1.8 / 3.2.4. Generator `tools/prog_hwplant.py`; offline instance numbers come from "
               "`build_all(av_base=700, bv_base=700)` and are consistent only inside this area: **re-base the band when merging with the other areas** (names are the contract, instance numbers are not).\n")
    out.append("## 1. Programs, scan order and size\n")
    out.append("Programs execute in ascending sequence number; producers precede consumers. Reads of a point written later in the scan see the previous scan's value (intended: feedback between staging, boilers, pumps and bypass).\n")
    out.append("| Order | Program | Seq base | Logic blocks | Points IN / PAR / OUT / scratch | Purpose |")
    out.append("|---|---|---|---|---|---|")
    for k, p in progs.items():
        nb = sum(1 for _, b in p.blocks if b["type"] not in ("Input", "Output"))
        c = point_counts(p)
        base = min(b["seq"] for _, b in p.blocks if b["type"] not in ("Input", "Output"))
        out.append(f"| {order.index(k) + 1} | `{p.name}` | {base} | {nb} | {c['in']} / {c['par']} / {c['out']} / {c['scr']} | {TITLE[k]} |")
    out.append("")
    out.append("Block counts above 400 may exceed the practical program size of a P442; the plant belongs on a P864 (Proton). Each secondary loop needs its own copy of `g36hw_secpumps` (5.21.7 'create a unique copy ... for each').\n")
    out.append("## 2. What this area NEEDS from other areas (IN)\n")
    out.append("| Key | Point | Name | Units | Default | Expected producer |")
    out.append("|---|---|---|---|---|---|")
    need = [("site.oat", "Outdoor air temperature", "field AI (4.6 outdoor air temperature); shared with the AHU area"),
            ("hw.sched", "Boiler plant enable schedule active (BV)", "Optergy schedule object (default 24/7 = 1)"),
            ("hw.rq_reset1", "Hot-Water Reset Requests of load 1..16 (rq_reset1..16)", "VAV area `vr.r_hw` (per reheat box, after Importance-Multiplier) and AHU area `ahu.r_hw` (5.16.16.3 / 5.17.6.1, includes freeze requests)"),
            ("hw.rq_plant1", "Heating HW Plant Requests of load 1..16 (rq_plant1..16)", "VAV area `vr.r_hwp` (5.6.8.4) and AHU area `ahu.r_hw_plant` (5.16.16.4)")]
    for key, nm, prod in need:
        e = reg.shared.get(key)
        out.append(f"| `{key}` | {e['id'] if e else ''} | {nm} | {e['unit'] if e else ''} | {e['default'] if e else ''} | {prod} |")
    out.append("")
    out.append("**Request inputs (VAV / AHU areas).** The plant counts requests, not areas. Each of up to 16 loads (reheat boxes served directly by the plant and air handlers with hot-water coils) is wired to one slot pair "
               "`hw.rq_resetN` (3/2/1/0 requests, 5.6.8.3 / 5.16.16.3) and `hw.rq_plantN` (1/0, 5.6.8.4 / 5.16.16.4). The values must already include the sender's Importance-Multiplier (5.1.14.2.c). "
               "`g36hw_requests` adds them to `hw.R_reset` (HWST Trim & Respond, R) and `hw.R_plant` (plant enable, 5.21.2.2.a); `hw.R_plant_sec` sums the slots whose parameter `hw.rq_secN` = 1 and enables the lead secondary pump (5.21.7.2). "
               "Instead of `g36hw_requests` any area may write `hw.R_reset`, `hw.R_plant` and `hw.R_plant_sec` directly. For critical valves of unknown position set `hw.man_req` = 1 (5.21.2 note).\n")
    out.append("## 3. What this area PROVIDES to other areas (OUT)\n")
    out.append("| Key | Point | Name | Units | Consumer |")
    out.append("|---|---|---|---|---|")
    prov = [("hw.plant_on", "Heating hot-water plant proven ON", "VAV area `hw.plant_on` input (alarm suppression)"),
            ("hw.system_ok", "Heating hot-water SystemOK (5.1.19)", "zones (`hw.system_ok`), VAV, AHU areas"),
            ("hw.en", "Boiler plant enabled", "informational; AHU area may use it as 'heating water available'"),
            ("hw.st_sp", "Plant hot water supply temperature setpoint", "informational (graphics, AHU HW coil alarms)")]
    for key, nm, cons in prov:
        e = reg.shared.get(key)
        out.append(f"| `{key}` | {e['id'] if e else ''} | {nm} | {e['unit'] if e else ''} | {cons} |")
    out.append("")
    out.append("`hw.system_ok` is TRUE while the plant is proven on, HWST (and the DP of the DP-controlled loop) have been within the band of setpoint for 5 minutes, at least `hw.sok_min_boilers` boilers are healthy and no control sensor has failed (5.1.19.3-.4). "
               "The band (default 5 F, 2 psi) and the boiler threshold are designer values with placeholder defaults.\n")
    out.append("## 4. Shared points by group\n")
    groups = {"Field inputs (AI / BI) and operator inputs": [], "Field outputs (AO / BO)": [], "Alarm and status outputs": [], "Configuration switches and project values (PAR)": [], "Internal links between the hot water programs": []}
    for key, e in sorted(reg.shared.items(), key=lambda kv: (kv[1]["kind"], int(kv[1]["id"].split("-")[1]))):
        owner = e["program"]
        prods, cons = [], []
        for k, p in progs.items():
            for pt in p.points:
                if pt["id"] == e["id"]:
                    if pt["role"].startswith("out"):
                        prods.append(p.name)
                    else:
                        cons.append(p.name)
        row = (key, e, prods, cons)
        isout = bool(prods)
        if e["role"].rstrip("*") == "par" or (not isout and any(pt["role"].startswith("par") for p in progs.values() for pt in p.points if pt["id"] == e["id"])):
            groups["Configuration switches and project values (PAR)"].append(row)
        elif key.startswith("site.") or (not isout and not prods):
            groups["Field inputs (AI / BI) and operator inputs"].append(row)
        elif key in ("hw.b_en1", "hw.b_vlv1") or re.match(r"hw\.(b_en|b_vlv|pp_cmd|sp_cmd)\d$", key) or key in ("hw.pri_spd", "hw.sec_spd", "hw.byp_cmd", "hw.sp_cond", "hw.sp_nc"):
            groups["Field outputs (AO / BO)"].append(row)
        elif re.search(r"(_a2|_a3|_a4|_flt|_hand|_mal|^hw\.fc\d|^hw\.sf_|sens_a|plant_on|system_ok)", key):
            groups["Alarm and status outputs"].append(row)
        else:
            groups["Internal links between the hot water programs"].append(row)
    for g, rows in groups.items():
        out.append(f"### {g}\n")
        out.append("| Key | Point | Name | Units | Default | Producer | Consumers |")
        out.append("|---|---|---|---|---|---|---|")
        for key, e, prods, cons in rows:
            d = e["default"] if e["default"] is not None else ""
            out.append(f"| `{key}` | {e['id']} | {e['name'].replace('|', '/')} | {e['unit']} | {d} | {', '.join(sorted(set(prods))) or 'field / other area'} | {', '.join(sorted(set(cons)))} |")
        out.append("")
    out.append("## 5. Configuration switches (the standard's 'retain ... delete otherwise' choices)\n")
    out.append("| Switch | Values | Clauses affected |")
    out.append("|---|---|---|")
    for sw, vals, cl in (
        ("hw.n_cond, hw.n_nc", "0-4 boilers each (total <= 4); both > 0 = hybrid plant", "5.21.3.9.f-o, 5.21.4, 5.21.5, 5.21.8"),
        ("hw.cfg_po", "1 primary-only, 0 primary-secondary", "5.21.3.9.f-i, 5.21.5, 5.21.6, 5.21.7, 5.21.8"),
        ("hw.cfg_ded", "1 dedicated pump per boiler, 0 headered pumps", "5.21.2.4/.5, 5.21.3.3/.4, 5.21.6.1-.3, 5.21.6.10"),
        ("hw.cfg_pri_vsd, hw.cfg_sec_vsd", "variable speed (1) or constant speed (0) primary / secondary pumps", "5.21.5.3-.8, 5.21.6.12-.17, 5.21.7.3-.11"),
        ("hw.has_bypass", "min-flow bypass valve present (primary-only)", "5.21.3.9.g.1.ii, 5.21.8"),
        ("hw.q_sec", "Qrequired from the secondary (1) or primary (0) flow meter", "5.21.3.5 / 5.21.3.6, 5.21.9.3 / 5.21.9.4"),
        ("hw.hwst_wavg", "no common HWST sensor: design-flow weighted boiler temperatures", "5.21.3.9.e, 5.21.6.15"),
        ("hw.dec_mode", "1 decoupler meter, 2 FLOWp - FLOWs, 3 supply-temperature requests", "5.21.6.12-.16"),
        ("hw.dp_casc, hw.dp_en1..3", "remote DP via local sensor (1) or hardwired (0); sensors in use", "5.21.6.5-.9, 5.21.7.5-.9"),
        ("hw.cfg_sec_flow", "secondary loop flow meter present", "5.21.7.3 / 5.21.7.4"),
        ("hw.cfg_vlv_endsw", "isolation valves have end switches", "5.21.10.6"),
        ("hw.sok_*", "SystemOK thresholds", "5.1.19.3-.4")):
        out.append(f"| `{sw}` | {vals} | {cl} |")
    out.append("")
    out.append("## 6. Assumptions and limits\n")
    for a in ("Boilers are identical within the condensing group and within the non-condensing group; stage s enables s boilers (hybrid: all condensing boilers first). Pony / unequal boiler tables are not supported.",
              "Up to 4 boilers, 4 primary pumps, 4 secondary pumps, 3 DP sensors, 16 request slots. One secondary loop per `g36hw_secpumps` copy.",
              "Flows are in L/s, temperatures in C (differences in K), pressure in kPa, capacity in kW. IP values of the standard are converted exactly (e.g. 0.49 kBtu/h per gpm F = 4.0971 kW per L/s K).",
              "Staging runtime of boilers and pumps uses the Runtime block (hours); the operator reset is the maintenance-alarm acknowledge `hw.mnt_ack`.",
              "Plant-specific values (HWSTmax, HW-LOT, boiler data, design flows, HW-DPmax, B-MinPriPumpSpdStage, minimum speeds) come from Sections 3.1.8 / 3.2.4 and are placeholders until set per project."):
        out.append(f"- {a}")
    path = os.path.join(ROOT, "interfaces", "hwplant.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    cnt, n, missing = write_matrix()
    print("matrix rows", n, dict(cnt))
    print("rows without a resolved page:", len(missing), missing[:20])
    reg, progs = hw.build_all()
    for k, p in progs.items():
        nb, ne = write_spec(k, p)
        print(f"spec {k}: {nb} blocks, {ne} validator errors")
    write_interface(reg, progs)
    print("AV/BV next:", reg.next)
