# Conformance rewrite brief (applies to every agent)

Goal: Canada Controls will sell a pre-configured Proton claiming FULL conformance to ASHRAE Guideline 36-2021 for the systems in scope
(multiple-zone VAV AHU with VAV terminal units cooling-only and reheat, hot water plant first). A first draft in ../g36 (v1) was checked against the
standard and found wrong in many places (reports: ../g36/verify/A_zones_tr.md, B_ahu.md, C_plants.md; read the ones for your area). You are
rewriting your area FROM THE STANDARD, clause by clause. Do not trust v1 values. Do NOT edit ../g36 (v1 stays as is); work in ~/optergy-library/g36v2/.

Source standard: /home/neil/.claude/uploads/d5758df5-5226-4d1d-bf46-de0748eac994/fee93454-High-Performance-Sequences-of-Operation-for-HVAC-Systems.pdf
(292 pp; PDF page = printed page + 2; Read tool `pages` max 20/call; pdftotext also works: `pdftotext -layout -f A -l B file.pdf out.txt` for searching/grepping,
then read the rendered pages for tables/equations). Read ALL of your assigned sections completely, including notes, tables, footnotes, and Section 3 values you depend on.

Deliverables (each agent):
1. `conformance/<area>_matrix.md`: a clause-by-clause matrix of every numbered requirement (to the lowest numbered level, e.g. 5.16.2.4.a) in your
   sections: columns Clause | Requirement (paraphrase, <= 25 words, no long quotes) | Status (FULL / PARTIAL / NOT-IN-PT / NOT-APPLICABLE-OUT-OF-SCOPE) | Implemented in (program + block/point) | Note.
   FULL means implemented exactly with the standard's default values, equations, delays, and conditional logic. Anything not FULL must say exactly why
   (e.g. needs data the Proton does not have, block limitation, optional/designer-selected feature, which options are offered).
   Optional/mutually exclusive features (the standard's bold editor notes) are implemented as configuration switches (BV/AV parameters) where practical.
2. Program(s) in `tools/prog_<area>.py` written against `tools/g36lib.py` (read tools/programs.py and ../CONVENTIONS.md for the idiom; additive
   helper functions go in YOUR module only, do not modify g36lib.py or other agents' files). Use only block types in the plugin generator's catalogue.
   Real Optergy semantics apply: PT cycle ~200 ms, timers, PID idiom as in programs.py. If a sequence is too big for one program, split into
   several programs with documented shared points. Every program exposes a point interface (inputs/outputs/parameters) documented in
   `interfaces/<area>.md` using the shared names from CONVENTIONS.md; where your program needs a value another agent's area produces, state it as an
   IN (shared) with a clear name and units.
3. `specs/<area>*.md`: program specs in the plugin's program-spec-template format (read the plugin's
   `skills/optergy-ddc-programming/references/program-spec-template.md`; plugin root:
   /home/neil/.config/Claude/local-agent-mode-sessions/d2fe23c2-dda6-4686-ab5b-d0223efb17f3/36846e54-d359-4494-b2f3-04e4a9dab8b0/rpm/plugin_01Q9oxWhb8VwoSNxjZi36qxa),
   with a clause number on every logic step and default values taken from the standard with printed-page citations (no long quotes).
4. Tests `tests/test_<area>.py`: a Python reference model written directly from the standard (independent of the block graph) plus a block-level simulation using
   tools/ddcsim.py of your generated programs; assert they agree, and assert the specific numeric examples/defaults from the standard. Plain asserts, runnable with python3.
5. Run everything offline; nothing connects to any controller. Do not claim a status you did not verify.

Ground rules: SI units internally with the standard's IP defaults converted exactly (the standard gives SI in parentheses/tables - use its SI values where given).
Be honest in the matrix: it is the basis of a conformance claim. When the standard is ambiguous, pick the most literal reading, record the ambiguity in the matrix Note.
Finish with a reply under 200 words: counts of FULL / PARTIAL / NOT-IN-PT clauses, programs written, tests passing, and the top open problems.
