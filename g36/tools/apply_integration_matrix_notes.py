#!/usr/bin/env python3
"""apply_integration_matrix_notes.py - integration-time edits of the per-area conformance matrices (offline, idempotent).

The matrices are generated from row data by the area tools (vav_docs.py, make_matrix_zones.py, matrix_ahu_b.py,
make_matrix_general.py, make_hwplant_docs.py). The integration decisions of INTEGRATION.md change the Note (and, where verified
by tests/test_system.py, the Status) of a few rows. This script re-applies those edits after any regeneration and recomputes the
count line of every matrix. Run:  python3 tools/apply_integration_matrix_notes.py
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONF = os.path.join(ROOT, "conformance")
TAG = "[Integration]"

STD = "NOT-APPLICABLE-OUT-OF-SCOPE"
ST = ("FULL", "PARTIAL", "NOT-IN-PT", STD)

# (area, clause, new status or None, note appended to the Note cell)
EDITS = [
    ("zones", "5.2.2.1.f", None, "Consumer half is in g36_vav_*_loops (damper loop enabled only when Vspt>0 AND NOT zone.tav_closed; PID start = zone.tav_last_pos/2, no rate limit in TAV). tav_last_pos is held through the first scan of every open period so the result does not depend on the program order. Verified on the assembled programs, both scan orders: tests/test_system.py test_tav_damper_handoff_*. Status: PARTIAL for the zones area alone (it only publishes the flags); FULL for the integrated system (zones + VAV)."),
    ("zones", "5.2.2.2", None, "g36_vav_*_loops uses zone.vspt_star as the active airflow setpoint while zone.tav_active (checked in tests/test_system.py test_tav_damper_handoff_*). PARTIAL for the zones area alone, FULL for the integrated system."),
    ("zones", "5.1.19.5.a", None, "System: chw.system_ok is an external designer input (no CHW plant in scope), ahu.system_ok is produced by g36_ahub_alarm, hw.system_ok by g36hw_alarms, the terminal-unit flag (zone.system_ok) and zone.box_in_alarm by the VAV box; the cascade uses the general macro hier_suppress(). tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19."),
    ("zones", "5.1.19.5.b", None, "System: chw.system_ok is an external designer input (no CHW plant in scope), ahu.system_ok is produced by g36_ahub_alarm, hw.system_ok by g36hw_alarms, the terminal-unit flag (zone.system_ok) and zone.box_in_alarm by the VAV box; the cascade uses the general macro hier_suppress(). tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19."),
    ("zones", "5.1.19.5.c", None, "System: chw.system_ok is an external designer input (no CHW plant in scope), ahu.system_ok is produced by g36_ahub_alarm, hw.system_ok by g36hw_alarms, the terminal-unit flag (zone.system_ok) and zone.box_in_alarm by the VAV box; the cascade uses the general macro hier_suppress(). tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19."),
    ("zones", "5.1.20.1.b", None, "System: consumed by g36_vav_*_requests (PAR ext_sup = 1 in the system build); the VAV box own timer is not used."),
    ("zones", "3.1.1.1.a", None, "un_htg / un_clg are shared keys zone.un_htg / zone.un_clg read by g36_zone_group_member (single source)."),
    ("vav", "3.1.2.1.c", "FULL", "In the integrated system vmin_ext = 1 (AUTO from g36_zone_vent) is the default and the scheduled Vmin remains selectable; verified by tests/test_system.py test_vmin_comes_from_the_zone_ventilation_program. The VAV programs alone support only the scheduled value, so FULL here is for the integrated system build only (standalone it is PARTIAL)."),
    ("vav", "3.1.2.2.b", "FULL", "As 3.1.2.1.c."),
    ("vav", "5.1.19.6 last bullet", "FULL", "g36_zone_alarm now has the inputs (zone.system_ok = box SystemOK, zone.box_in_alarm = in_alarm) and ORs them into its suppression; tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19."),
    ("vav", "5.1.20.1.b", None, "System build: ext_sup = 1, the zones-area flag is used."),
    ("vav", "5.3.4.1.a", None, "System build: ext_loops = 1, the loops come from g36_zone_loops (single source); the own-loop path remains as the standalone fallback."),
    ("vav", "5.3.4.1.b", None, "As 5.3.4.1.a."),
    ("vav", "5.2.2.1.f (consumer side)", None, "The damper loop is now also disabled by NOT zone.tav_closed explicitly (previously only through Vspt* = 0). Verified in tests/test_system.py."),
    ("vav", "5.1.14.2.a.1", None, "System: this box is the single place of the Importance-Multiplier, Request-Hours and rogue-zone alarm; the AHU sums the already multiplied r_p / r_sat (ahu_a LOCAL_RH = False), the plant takes r_hw / r_hwp."),
    ("vav", "5.1.14.2.c", None, "System: this box is the single place of the Importance-Multiplier, Request-Hours and rogue-zone alarm; the AHU sums the already multiplied r_p / r_sat (ahu_a LOCAL_RH = False), the plant takes r_hw / r_hwp."),
] + [("ahu_a", c, None, "System build: not generated here (LOCAL_RH = False). 5.1.14.2 puts these on the zone that generates the requests, i.e. the VAV box (conformance/vav_matrix.md); the AHU sums the multiplied zone requests. Row status applies to the standalone ahu_a build.")
     for c in ("5.1.14.2.a.1", "5.1.14.2.a.2", "5.1.14.2.a.3", "5.1.14.2.a.4", "5.1.14.2.a.5.i", "5.1.14.2.a.5.ii", "5.1.14.2.a.6", "5.1.14.2.c")] + [
    ("ahu_a", "Table 5.16.1.2 R", None, "System build: R = sum(zone.r_pN) of the box outputs (already multiplied)."),
    ("ahu_a", "Table 5.16.2.2 R", None, "System build: R = sum(zone.r_satN) of the box outputs (already multiplied)."),
] + [("ahu_a", c, None, "T&R is now the general area macro prog_general.trim_respond() through a thin adapter (tr_block); this matrix row re-verified with tests/test_ahu_a.py after the change.")
     for c in ("5.16.1.2.a", "5.16.2.2.b.1", "5.1.14.3", "5.1.14.4")] + [
    ("ahu_b", "5.1.19.5.c", "FULL", "ahu.system_ok is read by every zone alarm program and VAV alarm program of the assembled system; tests/test_system.py test_hierarchical_alarm_suppression_chain_5_1_19 (AHU not OK suppresses the zone alarms)."),
    ("general", "5.4.5", "FULL", "Zone side verified on the assembled system (flow, damper and heating-off switches of the 5.5/5.6 boxes, 3 devices): tests/test_system.py test_zone_group_switch_reaches_every_box. Gemini round: checked; request-hours resets are momentary pass-through, not copy-on-change."),
    ("general", "5.1.19.2", None, "Adopted: ahu.system_ok (g36_ahub_alarm), hw.system_ok (g36hw_alarms) and the box flag (VAV) are the single chain; zone alarms use hier_suppress(); chw.system_ok is an external input (out of scope)."),
] + [("general", c, None, "Single T&R implementation: also used by g36_ahu_sp_reset, g36_ahu_sat_reset (T-max), g36hw_enable (HWST) and g36hw_pumps (primary speed); tests/test_system.py test_single_trim_respond_implementation.")
     for c in ("5.1.14.3 / Table 5.1.14.3", "5.1.14.4")] + [
    ("hwplant", c, None, "trim_respond() is now an adapter to the general macro prog_general.trim_respond(); row re-verified with tests/test_hwplant.py after the change.")
    for c in ("5.21.4.1 (p.242)", "5.21.6.16 (p.247)", "5.1.14.3 (p.45)", "5.1.14.4 (p.45)")]


def apply_edit(lines, clause, status, note):
    for i, l in enumerate(lines):
        if not l.startswith("| "):
            continue
        first = l[2:].split(" | ")[0].strip()
        if first != clause:
            continue
        if status:
            m = re.search(r" \| (%s) \| " % "|".join(ST), l)
            if m and m.group(1) != status:
                l = l[:m.start()] + f" | {status} | " + l[m.end():]
        if note and (TAG + " " + note) not in l:
            assert l.endswith(" |"), (clause, l[-40:])
            l = l[:-2].rstrip() + f" {TAG} {note} |"
        lines[i] = l
        return True
    return False


def parse_status(path):
    rows, hdr = [], False
    for line in open(path):
        if not line.startswith("|"):
            continue
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if cells and cells[0].lower().startswith("clause"):
            hdr = True
            continue
        if not hdr or set(cells[0]) <= set("-: "):
            continue
        idx = next((i for i in range(2, len(cells)) if cells[i] in ST), None)
        if idx is not None:
            rows.append(cells[idx])
    return rows


def recount(area, text):
    c = collections.Counter(parse_status(os.path.join(CONF, f"{area}_matrix.md")))
    n = sum(c.values())
    F, P, N, O = c["FULL"], c["PARTIAL"], c["NOT-IN-PT"], c[STD]
    pats = [(r"\*\*Counts \(\d+ rows\): FULL \d+, PARTIAL \d+, NOT-IN-PT \d+, NOT-APPLICABLE-OUT-OF-SCOPE \d+\.\*\*",
             f"**Counts ({n} rows): FULL {F}, PARTIAL {P}, NOT-IN-PT {N}, NOT-APPLICABLE-OUT-OF-SCOPE {O}.**"),
            (r"\*\*Counts \(\d+ rows\):\*\* FULL \d+, PARTIAL \d+, NOT-IN-PT \d+, NOT-APPLICABLE-OUT-OF-SCOPE \d+\.",
             f"**Counts ({n} rows):** FULL {F}, PARTIAL {P}, NOT-IN-PT {N}, NOT-APPLICABLE-OUT-OF-SCOPE {O}."),
            (r"Counts: FULL \d+, PARTIAL \d+, NOT-IN-PT \d+, NOT-APPLICABLE-OUT-OF-SCOPE \d+ \(total \d+\)\.",
             f"Counts: FULL {F}, PARTIAL {P}, NOT-IN-PT {N}, NOT-APPLICABLE-OUT-OF-SCOPE {O} (total {n})."),
            (r"Totals \(\d+ clauses\): FULL \d+, PARTIAL \d+, NOT-IN-PT \d+, NOT-APPLICABLE-OUT-OF-SCOPE \d+\.",
             f"Totals ({n} clauses): FULL {F}, PARTIAL {P}, NOT-IN-PT {N}, NOT-APPLICABLE-OUT-OF-SCOPE {O}.")]
    for pat, new in pats:
        text, k = re.subn(pat, new, text, count=1)
        if k:
            break
    return text


def main():
    by_area = collections.defaultdict(list)
    for e in EDITS:
        by_area[e[0]].append(e)
    for area in sorted({os.path.basename(f).replace("_matrix.md", "") for f in os.listdir(CONF) if f.endswith("_matrix.md")}):
        path = os.path.join(CONF, f"{area}_matrix.md")
        lines = open(path).read().split("\n")
        for _, clause, status, note in by_area.get(area, []):
            if not apply_edit(lines, clause, status, note):
                raise SystemExit(f"row not found: {area} {clause}")
        open(path, "w").write("\n".join(lines))
        text = open(path).read()
        new_text = recount(area, text)      # compute before reopening for write (open("w") truncates the file recount parses)
        open(path, "w").write(new_text)
        c = collections.Counter(parse_status(path))
        print(f"{area:8s} rows {sum(c.values()):4d}  FULL {c['FULL']:4d}  PARTIAL {c['PARTIAL']:3d}  NOT-IN-PT {c['NOT-IN-PT']:3d}  N/A-OUT-OF-SCOPE {c[STD]:3d}")


if __name__ == "__main__":
    main()
