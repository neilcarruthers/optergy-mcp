#!/usr/bin/env python3
"""make_summary.py - write conformance/SUMMARY.md from the six per-area matrices (parsed, not retyped). Offline.
Run: python3 tools/make_summary.py   (after any change of a matrix: python3 tools/apply_integration_matrix_notes.py first)"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONF = os.path.join(ROOT, "conformance")
STD = "NOT-APPLICABLE-OUT-OF-SCOPE"
ST = ("FULL", "PARTIAL", "NOT-IN-PT", STD)
AREAS = [("general", "general (5.1, 5.4)"), ("zones", "zones (5.2, 5.3)"), ("vav", "vav (5.5, 5.6)"),
         ("ahu_a", "ahu_a (5.15, 5.16.1-5.16.2)"), ("ahu_b", "ahu_b (5.16.3-5.16.15)"), ("hwplant", "hwplant (5.21)")]

CAUSES = ["Proton / Programming-Tool limitation",
          "Hand step (installation, wiring, commissioning)",
          "Designer choice, designer value or option not generated",
          "Ambiguity in the standard (most literal reading taken)",
          "Standard erratum (apparent printing error)",
          "Out-of-scope equipment",
          "Not a controller requirement / belongs to another area",
          "Not implemented in this release (option or configuration not generated)"]


def parse(path):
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
        if idx is None:
            continue
        rows.append(dict(clause=cells[0], req=" | ".join(cells[1:idx]), status=cells[idx],
                         impl=cells[idx + 1] if len(cells) > idx + 1 else "", note=" | ".join(cells[idx + 2:])))
    return rows


# explicit assignments (area, clause prefix) -> cause index (see CAUSES). Checked first; the keyword rules below are the fallback.
OVERRIDE = [
    ("ahu_b", "5.16.5.4.a.4.i", 4), ("hwplant", "5.21.11.6 FC#1 (", 4),
    ("general", "5.1.15.5.b.2.ii.c", 3),
    # general
    ("general", "3.2.1.2.a", 1), ("general", "5.1.2", 6), ("general", "5.1.3", 6), ("general", "5.1.4", 6), ("general", "5.1.8", 6),
    ("general", "5.1.15.4.b", 7), ("general", "5.1.16", 6),
    # zones
    ("zones", "3.1.1.3", 2), ("zones", "5.1.10", 3), ("zones", "5.1.12.2", 0), ("zones", "5.2.2.3.a", 3),
    # vav
    ("vav", "4.1 R damper", 7), ("vav", "4.2 R damper", 7), ("vav", "4.2 R heating", 7), ("vav", "5.1.12.2.b", 0),
    ("vav", "5.1.12.3.b", 7), ("vav", "5.1.19.3", 3), ("vav", "5.1.19.4.b", 7), ("vav", "5.5.7", 6), ("vav", "5.6.7", 6),
    # ahu_a
    ("ahu_a", "4.6 Supply fan high static", 7), ("ahu_a", "5.1.5.1", 7), ("ahu_a", "5.1.10", 3), ("ahu_a", "5.1.14.2.a.3", 7),
    ("ahu_a", "5.1.14.2.a.6", 0), ("ahu_a", "5.16.2.3.c", 2), ("ahu_a", "5.16.2.3", 6), ("ahu_a", "5.1.9", 0),
    # ahu_b
    ("ahu_b", "3.1.4.5", 7), ("ahu_b", "5.16.9.1", 7), ("ahu_b", "5.16.10.1", 7), ("ahu_b", "5.16.9.3", 7), ("ahu_b", "5.16.10.5", 7),
    ("ahu_b", "5.1.12.3.b", 7), ("ahu_b", "5.1.15.3", 7), ("ahu_b", "5.16.9.2", 7), ("ahu_b", "5.16.9.7", 7), ("ahu_b", "5.1.15.5.a", 7),
    ("ahu_b", "5.1.19.3.b", 3), ("ahu_b", "5.1.19.5", 3), ("ahu_b", "5.1.19.6", 3), ("ahu_b", "5.16.6.3.a", 3), ("ahu_b", "5.16.12.3", 5),
    ("ahu_b", "5.16.15", 6), ("ahu_b", "5.1.5.1", 3),
    # hwplant
    ("hwplant", "3.1.8", 7), ("hwplant", "4.11.1 (p.38)", 7), ("hwplant", "4.11.2", 7), ("hwplant", "4.11.3", 7),
    ("hwplant", "5.21.2.5.c", 3), ("hwplant", "5.21.6.3", 3), ("hwplant", "5.21.3.1 ", 5), ("hwplant", "5.21.3.9.c.1", 7),
    ("hwplant", "5.21.3.10", 5), ("hwplant", "5.21.3.11", 5), ("hwplant", "5.21.8.2", 5),
    ("hwplant", "5.21.3.12.b", 7), ("hwplant", "5.21.3.13.c", 7), ("hwplant", "5.21.3.14.b", 7), ("hwplant", "5.21.3.15.c", 7),
    ("hwplant", "5.21.3.16.c", 7), ("hwplant", "5.21.3.17.c", 7),
    ("hwplant", "5.21.9.7", 0), ("hwplant", "5.21.11.2", 7), ("hwplant", "5.21.11.4.a", 0), ("hwplant", "5.21.11.4.c", 0),
    ("hwplant", "5.21.11.4.d", 0), ("hwplant", "5.21.11.4.e", 0), ("hwplant", "5.21.11.6 FC#4 (", 7), ("hwplant", "5.21.11.8", 7),
    ("hwplant", "5.21.11.9.b", 7), ("hwplant", "5.21.11.13", 0), ("hwplant", "5.1.15.5.a", 7), ("hwplant", "5.1.15.5.b ", 7),
    ("hwplant", "5.1.15.5.c", 3), ("hwplant", "5.1.19.2-4", 2),
    ("hwplant", "5.21.11.6 FC#6 (", 7), ("hwplant", "5.21.11.6 FC#10 (", 7), ("hwplant", "5.21.11.6 FC#11 (", 7),
]
# the hand-written 'Hand step' and 'PT limitation' hints below are used when no override matches


def cause(area, r):
    for oa, pre, ci in OVERRIDE:
        if oa == area and (r["clause"].startswith(pre) if pre.endswith(" ") is False else r["clause"].startswith(pre)):
            return ci
    t = (r["note"] + " " + r["impl"] + " " + r["req"]).lower()
    n = r["note"].lower()
    if "erratum" in n or "printed 'edsp'" in n:
        return 4
    if "ambigu" in n or "interpretation" in n or "literal reading" in n or "read as" in n:
        return 3
    if r["status"] == STD:
        if any(w in t for w in ("chiller", "cooling tower", "fan-powered", "szvav", "single-zone vav", "floating", "thermostatic mixing",
                                "parallel fan", "not in the product scope", "dual-duct")):
            return 5
        return 6
    if any(w in n for w in ("chiller", "cooling tower", "fan-powered", "series fpb", "dual-duct", "szvav")):
        return 5
    if any(w in n for w in ("unconfirmed", "not in the generator catalogue", "block catalogue", "not in the block", "headend", "alarm engine",
                            "alarm-engine", "bas user-interface", "user-interface", "historian", "trend", "no power block", "piecewise",
                            "restrictor", "retention", "persistence", "schedule block", "not visible to the pt", "fixed at 5 samples",
                            "window fixed", "5-sample window", "5 minute granularity", "5-minute bin", "5-minute resolution",
                            "float precision", "fmc block", "floating", "alarm record", "alarm text", "time/date stamp")):
        return 0
    if any(w in n for w in ("hand step", "re-point", "local mirror", "commissioning", "installation mapping", "mapping of", "wire ",
                            "outside the program", "outside this area", "ai diagnostic", "pulse", "drive/ao", "tab procedure",
                            "network read", "write to the drive", "must be done in the vav", "zone agent", "integrator")):
        return 1
    if any(w in n for w in ("zones area", "other area", "belongs to", "cross-reference", "reference to", "ahu_b", "plant area", "owned by",
                            "site-level", "engineering assignment", "for the designer")):
        return 6
    return 2


def review_counts(area):
    sv, fx = collections.Counter(), collections.Counter()
    for l in open(os.path.join(ROOT, "review", f"{area}_review.md")):
        if l.startswith("|") and not l.startswith("|---") and not l.lower().startswith(("| clause", "| #")):
            m = re.findall(r"\b(WRONG|GAP|STATUS|NOTE)\b", " ".join(l.split("|")[:5]))
            if m:
                sv[m[0]] += 1
    for l in open(os.path.join(ROOT, "review", f"{area}_fixlog.md")):
        if re.match(r"\s*(-|\d+\.|\|)", l):
            m = re.search(r"(NOT-A-BUG|DEFERRED|FIXED)", l)
            if m:
                fx[m.group(1)] += 1
    return sv, fx


def main():
    data = {a: parse(os.path.join(CONF, f"{a}_matrix.md")) for a, _ in AREAS}
    tot = collections.Counter()
    L = []
    w = L.append
    w("# Combined conformance summary - Guideline 36-2021 library for the Optergy Proton (offline)")
    w("")
    w("Generated by `tools/make_summary.py` from the six per-area matrices in this folder (parsed, not retyped). **Nothing in the library has been "
      "imported into or run on an Optergy controller**; every status below means 'implemented in the block graph and checked by the offline reference "
      "tests / the ddcsim model', not 'verified on hardware'. ddcsim is a model of the documented block semantics, not the Optergy engine.")
    w("")
    w("## 1. Counts per area (from the matrices)")
    w("")
    w("| Area | Rows | FULL | PARTIAL | NOT-IN-PT | NOT-APPLICABLE-OUT-OF-SCOPE | FULL % |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for a, label in AREAS:
        c = collections.Counter(r["status"] for r in data[a])
        n = len(data[a])
        tot.update(c)
        w(f"| {label} | {n} | {c['FULL']} | {c['PARTIAL']} | {c['NOT-IN-PT']} | {c[STD]} | {100.0 * c['FULL'] / max(n, 1):.0f} % |")
    n = sum(tot.values())
    w(f"| **All areas** | **{n}** | **{tot['FULL']}** | **{tot['PARTIAL']}** | **{tot['NOT-IN-PT']}** | **{tot[STD]}** | **{100.0 * tot['FULL'] / max(n, 1):.0f} %** |")
    w("")
    w("Rows are clauses (to the lowest numbered level) *as the area authors defined them*; the same clause can appear in more than one matrix "
      "(for example the 5.1.x generic rules are audited again in each area), so the total is a row count, not a count of distinct clauses of the "
      "standard. FULL means: the standard's default values, equations, delays and conditional logic are in the block graph and a Python reference "
      "model written from the standard agrees with the simulated graph.")
    w("")
    ints = [(a, r) for a, _ in AREAS for r in data[a] if "[Integration]" in r["note"]]
    w(f"Rows touched by the integration work ({len(ints)}; see `INTEGRATION.md`): a status was **raised** to FULL only where `tests/test_system.py` "
      "verifies the cross-area half on the assembled programs; the others only received a note.")
    w("")
    w("The eight ahu_a rows of 5.1.14.2.a/c (Importance-Multiplier, Request-Hours, run-hours, alarm) are FULL/PARTIAL for the **standalone** ahu_a build; in the system build the same "
      "clauses are provided by the VAV box (vav matrix rows 5.1.14.2.a.* and c) and ahu_a builds no copy, so they must not be counted twice for a system claim.")
    w("")
    w("| Area | Clause | Status now |")
    w("|---|---|---|")
    import apply_integration_matrix_notes as AN
    raised = [(a, c) for a, c, st, _ in AN.EDITS if st]
    for a, c in raised:
        w(f"| {a} | {c} | FULL (raised from PARTIAL by the integration tests) |")
    w("")
    w("## 2. Every non-FULL row, grouped by cause")
    w("")
    w("The cause is assigned by keyword rules on the matrix Note plus a few explicit overrides (`OVERRIDE` in `tools/make_summary.py`); read the "
      "reason text, which is the area author's own. Where a row has more than one cause the first matching rule wins.")
    w("")
    groups = collections.defaultdict(list)
    for a, label in AREAS:
        for r in data[a]:
            if r["status"] != "FULL":
                groups[cause(a, r)].append((a, r))
    for ci, name in enumerate(CAUSES):
        lst = groups.get(ci, [])
        w(f"### 2.{ci + 1} {name} ({len(lst)} rows)")
        w("")
        if not lst:
            w("(none)")
            w("")
            continue
        w("| Area | Clause | Status | Requirement | Reason (area note) |")
        w("|---|---|---|---|---|")
        for a, r in lst:
            note = re.sub(r"\s*\[Integration\].*$", "", r["note"])
            note = re.sub(r"\s*\[tests?:[^\]]*\]", "", note).strip()
            note = (note[:330] + "...") if len(note) > 333 else note
            req = (r["req"][:120] + "...") if len(r["req"]) > 123 else r["req"]
            w(f"| {a} | {r['clause']} | {r['status']} | {req.replace('|', '/')} | {note.replace('|', '/') or '-'} |")
        w("")
    w("## 3. Independent review round")
    w("")
    w("An independent Claude review of all six areas was done (`review/<area>_review.md`; reviewers did not write the area) and the findings were fixed or "
      "dispositioned by the area owners (`review/<area>_fixlog.md`); the system was then rebuilt and re-tested. **A Gemini round followed (section 3a).** Counts are parsed from the review tables (severity column) and from the fix-log entries (an entry may cover several findings or one "
      "finding may be split over several entries, so the two sides are indicative, not a one-to-one match).")
    w("")
    w("| Area | WRONG | GAP | STATUS | NOTE | Fix-log entries: FIXED | DEFERRED | NOT-A-BUG |")
    w("|---|---:|---:|---:|---:|---:|---:|---:|")
    rt = collections.Counter()
    for a, label in AREAS:
        sv, fx = review_counts(a)
        rt.update(sv)
        rt.update(fx)
        w(f"| {label} | {sv['WRONG']} | {sv['GAP']} | {sv['STATUS']} | {sv['NOTE']} | {fx['FIXED']} | {fx['DEFERRED']} | {fx['NOT-A-BUG']} |")
    w(f"| **All areas** | **{rt['WRONG']}** | **{rt['GAP']}** | **{rt['STATUS']}** | **{rt['NOTE']}** | **{rt['FIXED']}** | **{rt['DEFERRED']}** | **{rt['NOT-A-BUG']}** |")
    w("")
    w("WRONG = behaviour contradicts the standard; GAP = requirement without implementation or matrix row; STATUS = matrix status overstated (mostly downgraded "
      "FULL to PARTIAL, which is why the FULL counts in section 1 fell); NOTE = interpretation / documentation point. DEFERRED items are recorded as known "
      "limitations in the matrices.")
    w("")
    w("### 3a. Gemini review round")
    w("")
    w("Gemini Flash saw only the six matrices (not the code) and a PDF slice of the standard; each claim was re-checked against the standard text by the "
      "maintainer (`review/gemini_fixlog.md`). Result: 8 claims checked, 5 valid (fixed or downgraded), 3 invalid or already documented.")
    w("")
    w("| # | Area | Claim | Valid? | Action |")
    w("|---|---|---|---|---|")
    w("| 1 | zones 5.1.20.1.a | no 120 min cap in the standard | NO - p.56 prints 'no longer than 120 minutes' | none (cap kept, test asserts it) |")
    w("| 2 | zones 5.2.1.3.d | AUTO, 100 % OA < 10 min must take Else d.3 | YES (literal) | scheduled Vmin now used in that window; test + matrix R7 |")
    w("| 3 | zones 5.3.2.10 | (b)/(c) inverted | NO - documented reading R4 (b limits the local adjustment only) | notes sharpened |")
    w("| 4 | zones 5.3.6.1.c.1 | any setpoint change suppresses both high and low alarms | YES | either timer now suppresses both; new test |")
    w("| 5 | ahu_a Table 5.16.1.2 SP0 / 5.1.2 | SP0 fixed 120 Pa; 5.1.2 FULL too generous | YES / YES | clamp removed (OFF = SP0 literal, ON = within SPmin..SPmax); 5.1.2 PARTIAL |")
    w("| 6 | general 5.1.15.5.c.1.i / 5.4.5 | hand alarm delay wrong; 5.4.5 unverified | NO / NO - delay is 60 + 15 = 75 s (the 18 s was the ON-fault row), zone side tested in test_system | test tightened, notes |")
    w("| 7 | hwplant FC#6 | hybrid duplication not done | YES | FC#6 (and FC#10, FC#11, same duplication wording) to PARTIAL |")
    w("| 8 | ahu_b 5.16.16.2-4 | unverified (slice ended early) | rows checked against p.143-144: all match | none |")
    w("")
    w("## 4. What 'full conformance' can honestly be claimed for")
    w("")
    w(CLAIM)
    open(os.path.join(CONF, "SUMMARY.md"), "w").write("\n".join(L) + "\n")
    c2 = collections.Counter({CAUSES[k]: len(v) for k, v in groups.items()})
    for name in CAUSES:
        print(f"{c2[name]:4d}  {name}")
    print("total", n, dict(tot))


CLAIM = """**Not claimable today:** 'the Proton is certified/fully conformant to ASHRAE Guideline 36-2021'. Reasons that apply to every system: (a) no program has been
imported into, run on, or measured on an Optergy controller (block semantics marked UNCONFIRMED in `CONVENTIONS.md` / the matrices are modelled, not observed;
the PT cycle time, Delay-on-Break range, Latch/Runtime retention, Comparator boundaries, Restrictor and the cross-program execution order are all unconfirmed);
(b) the statuses were assigned by the authors of each area and checked against Python reference models written by the same authors from the same reading of the
standard; one independent Claude clause-by-clause review of all six areas has been done and its findings fixed (section 3), a Gemini review is in progress and a review by a
human engineer has not been done; (c) 5.1.12 alarm presentation, time stamps, sorting and
reports, the daily maintenance-mode reminder and several retention / network-read items depend on the alarm engine, the headend or on blocks that are not in the
Programming Tool; (d) the design values the standard leaves to the designer (Section 3 values, zone Vbz terms, boiler sizes, TAB minimum speeds, SystemOK thresholds)
are placeholders and must be replaced per project; (e) the points are virtual: every physical input / output, every cross-controller mirror and every operator /
schedule point is a hand step listed in `POINTS_MAP.md` and `importable/system/system_map.json` (declared externals).

**Claimable, as 'implemented and offline-verified against the clause text, ready for bench testing' - for this configuration only:**

* one single-duct multiple-zone VAV air handler (supply fan with VFD, static-pressure reset, supply-air-temperature reset, heating coil optional, cooling coil,
  economizer with any of the return / relief arrangements of 5.16.x, minimum outdoor air, freeze protection, AFDD) serving **up to 8 VAV terminal units**
  (cooling-only 5.5 or with reheat 5.6, hot-water or modulating electric coil) in **one zone group** (the AHU and zone-group programs are built with 8 zone slots
  and 4 zone-group mode slots; more zones need a second AHU/zone-group instance or a larger build, not a configuration change);
* a hot-water plant with **up to 4 boilers of two groups (condensing / non-condensing, identical boilers within a group), up to 16 request sources, primary-only
  or primary-secondary, dedicated or headered pumps, constant or variable speed** (5.21), without pony boilers or unequal-size swaps;
* the generic rules of 5.1 as macros used by those programs (trim & respond, request channel / importance multiplier / request hours, alarm conventions, SystemOK
  and hierarchical suppression, loop conventions), and the zone-group modes of 5.4 for the zone-group sizes above.

**Options inside that configuration:** supply-air-temperature / static-pressure reset parameters, ASHRAE 62.1 or Title 24 ventilation, CO2 demand control, TAV
(PWM) for low airflow, window / occupancy / local-override features, return/relief by any of bp_method 0-4, economizer high-limit basis. Where the standard
offers a choice the program carries a switch; **only the options listed as FULL in the matrices are claimed**. The rows in section 2 list what is *not* claimed:
chilled-water plants and cooling towers, fan-powered and dual-duct boxes, single-zone VAV AHUs, floating actuators, pony boilers, more than two relief fans,
more than one pressure zone across AHUs, separate condensing / non-condensing pump groups, per-boiler suppression, and every 'hand step' or 'UNCONFIRMED' item.

**Do not state** a percentage of 'the standard' as implemented: the FULL % in section 1 is a share of the matrix rows the authors chose to write, and one row
can be FULL while a feature around it is a hand step. A claim to a customer should read: 'Programs implementing the listed Guideline 36-2021 sequences, verified
offline by simulation against reference models, to be commissioned and bench-tested on site', plus the list of non-FULL rows relevant to that project."""

if __name__ == "__main__":
    main()
