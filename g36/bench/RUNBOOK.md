# RUNBOOK - live test of the G36 library blocks on the demo Proton (tier 1: g36t_* probes)

For an operator driving the Proton web UI. Written offline; the generating session never touched a controller. Target: the demo Proton, **Local Device**,
programs published to Local Device only. Estimated total: ~1.5 h including object creation; the 16 probes themselves run 1-3 minutes each.

## 0. Rules (read first)

1. **Only the bands AV 1800-1899 and BV 1800-1899.** Never write, create, edit or read-for-edit anything outside them. The demo (zzd_energy: AV 1000-1046, 1501-1543) must not be touched.
2. **No physical I/O.** The probe programs contain no AI/AO/BI/BO. Do not add any. Do not Send to Controller / Send to Multiple / Activate DDC. Publish only to **Local Device**.
3. **Never delete** an object, a program, a workspace or a file. Mistakes are left and written on the cleanup list (section 9). (The tester cannot delete objects or programs.)
4. **Stop and report on any surprise**: a Validate/Publish error you cannot explain, a point the Add dialog says already exists, a demo point changing, the demo program stopping, an unexpected value in a reading without the bold/unconfirmed flag (verdict BAD), the Proton slowing down, or anything not described here.
5. Publishing a program on the live demo needs the owner's explicit OK for that session (plugin rule). Get it once, naming: device = Local Device, programs = the 16 g36t_* (+ order a/b/c), no point descriptions beyond the names in points.csv.
6. Test writes to the probe inputs are made with **Live Mode > Input tag > Live Value** (default priority P8) or the object's Present Value editor; the programs never write these points, so the priority does not matter. **Release every P8 write at the end** (Live Value: `null`), section 8.
7. Do not run anything else on the Proton PT during a probe; stay on one browser tab (PT workspaces are last-save-wins).

## 0b. Lessons from the first attempt (2026-10-25/26) - these override anything below

The first live run stopped because the Proton's programming engine stopped executing **every** program (including the demo's kWh
accumulators AV 1514/1515) after the 18 g36t_* programs were published; it survived a reboot and republishing no-op projects, and only a
backup restore fixed it (`LIVE_TEST_RESULTS.md`). The cause was not found. Two things that run did differently from this runbook:

* **The programs were loaded by uploading files with the Remote File Manager** (folder create + FileUploader + project.json), not with
  Programming Tool > Import Project. That route was assumed to be equivalent and was never verified. The restore that fixed the engine also removed
  those uploaded folders. **Use only Programming Tool > Import Project.** Never place program files on the Proton by file upload.
* **All 18 programs were published before any check.** Publish **one program, then check, then the next**:
  1. After each Publish, open Activity and Monitoring > Log Viewer > Programming Tool log. The engine writes a line like
     `Sequence: 597.0ms, 5 Writes: 400ms, Total: 997.0ms` every cycle (Optergy Help Guide 15.2). New lines must keep arriving, and Total
     must stay under the configured cycle time. (The first attempt concluded there was no engine status view; this log is that view.)
  2. Confirm AV 1514 / 1515 are still counting (read twice, 10 s apart).
  3. If either check fails: **stop**, note the last program published, restore the backup taken in step 1.1, and report. That program
     (or the count of programs) is the finding.
* **Run `g36t_dlong` last, on its own.** It writes delay values chosen to exceed 16-bit and 32-bit millisecond counters (32778, 65546 and
  4294977 s, the last above 2^32 ms). How the engine handles that is exactly what is unconfirmed; an integer overflow in the engine's timer is
  plausible and could be engine-wide. Publish it only after every other probe has passed, and write the 4294977 value last, alone, then do the
  two checks above.

## 1. Pre-flight

1. Take a **fresh backup** of the Proton (System Administration > Backup, or the tool the owner uses) and note its file name on the results sheet. Do not start without it.
2. Note the existing **program list** (Programming Tool > Open Project): write the names, status (published colour) and count on the results sheet. Expected: zzd_energy (running), the owner's other projects. Take a screenshot.
3. Note the demo's key present values (e.g. zzd_energy AV 1501-1506 kW, AV 1540-1543) so you can show they were unaffected afterwards.
4. **Confirm the bands are unused**: Analog Values list: filter/search instance 1800-1899 and 1600-1799 -> expect none (and AV 1000-1046, 1501-1543 exist = the demo). Binary Values list: 1800-1899 and 1600-1799 -> expect none. Also Programming Tool > Points tab search `AV-18`, `BV-18`. **If anything exists in these ranges: STOP and report** (do not reuse).
5. Confirm Programming Tool Configuration: cycle time (note the value; expected ~200 ms). Open Activity and Monitoring > Log Viewer > Programming Tool log once and note a 'Sequence: ... Total: ...' line (read-only).
6. Note the clock source for timing (a wall clock with seconds, or a stopwatch). All waits are measured from the LAST write of a step, +-2 s is fine.

## 2. Create the objects (points.csv)

`points.csv` lists **159 objects (88 Analog Values, 71 Binary Values)**, all inside AV/BV 1800-1899. Create every one before publishing anything (Publish does not create objects):

1. Analog Values > Add (Start Instance is clamped to <= 1999; 1800-1899 is fine). Use the Name from the CSV exactly, the Units column as the description if the dialog asks, and set the **initial / present value** from the CSV (`initial_value`; 0 if blank).
2. Binary Values > Add for the BV rows. Present value 0/1 per `initial_value`. (The `rst` / reset BV inputs of scan, arith and pulse start at 1 on purpose - counters held at 0.)
3. After creation, re-read the AV and BV lists for 1800-1899 and tick off against points.csv (count, instances, names). Instances are consecutive per probe (the `AV range` / `BV range` columns of README).
4. Only `tester_writes = yes` objects are ever written by you. Everything else is written by its program.

## 3. Import and publish (per program, in this order)

Order: the 14 single-program probes in the table order, then **g36t_ord_a, g36t_ord_b, g36t_ord_c in exactly that order** (the execution-order probe depends on the import order a, b, c). For each program zip in `zips/`:
1. Programming Tool > Import Project > choose `bench/zips_proton/<name>.zip` (Proton-hosted `"864":0` copies; the `zips/` set is P864-flagged and fails to publish on a Proton). Never upload program files with the Remote File Manager (section 0b). (The zips carry the generator's default IO config - they use no physical I/O. If the import asks about IO configuration, stop and report.)
2. Open each page, **File > Validate**: expect no errors (the one-scan-lag / multiple-writer warnings listed in `probes.json` `validator_warnings` are intentional). Screenshot the Validation Log if anything shows.
3. With the owner's OK: **Publish -> Local Device**. Expect status Published. Do not tick any option that sends point descriptions.
4. Watch the demo: confirm zzd_energy still shows Published and its AVs still change, and run the two engine checks in section 0b
   (Programming Tool log keeps cycling, AV 1514/1515 counting) before the next program.
5. Do not publish the next program until the previous one shows Published. If a Publish fails (e.g. 'Failed to send input config file'), STOP and report.

## 4. Run the probes

Per probe: open `probes.json` (or RESULTS_TEMPLATE.md for the printed steps). Follow the steps in order:
1. Write the listed points (left to right, one at a time), then wait `wait_s` seconds counted from the last write, then read the listed points (Live Mode on the program page shows live values; or the AV/BV list). Record the time of each reading (hh:mm:ss) - needed for rate/slope checks.
2. Compare with the Expected column: bold = UNCONFIRMED measurement (record whatever you see; OK if equal, DIFF if different). Non-bold readings must match: if not, STOP (verdict BAD) and report.
3. Steps that say OPERATOR are manual actions (republish; release a write) - do exactly as written.
4. Each probe starts with an `init` step that writes all its inputs, so a probe can be re-run safely. A probe should take under 3 minutes; if a reading looks stuck, re-read once, record, continue.
5. After each probe: set its run/enable inputs back to 0 (the last steps do this). Do not unpublish.

### Recommended order and timing

| # | Probe | Live steps | Est. s | Key wait to respect |
|---|---|---|---|---|
| 1 | cmp | 10 | 110 | logic only: 2-3 s after each write |
| 2 | within | 9 | 97 | logic only: 2-3 s after each write |
| 3 | delay | 16 | 172 | delay 10 s (checks at 4 s and 15 s) |
| 4 | dlong | 5 | 67 | **run last (section 0b)**; write 4294977 last and alone; soak optional |
| 5 | restr | 10 | 129 | ramp 2/s: readings at 5, 10, 20 s |
| 6 | pid | 10 | 143 | integral: 10 s steps |
| 7 | pidloop | 9 | 110 | 20 s wind-up then 3 s restart |
| 8 | lc2 | 8 | 64 | logic only: 2-3 s after each write |
| 9 | latch | 10 | 89 | logic only: 2-3 s after each write |
| 10 | runtime | 7 | 122 | 30 s runs; note wall time |
| 11 | asc | 9 | 150 | On 20 s / Off 25 s |
| 12 | scan | 5 | 97 | 60 s count |
| 13 | order | 4 | 29 | 4 s run |
| 14 | repub | 12 | 113 | operator republish in the middle |
| 15 | arith | 11 | 149 | logic only: 2-3 s after each write |
| 16 | pulse | 7 | 146 | 35 s and 56 s counts |

Timing guidance: the PT cycle is ~200 ms, so a logic-only change settles in under a second; the 2-3 s printed waits give >= 10 scans of margin. Delay blocks and counters: the printed waits already include a margin of >= 3 s on each side of the model's change time, so wait the printed seconds +-2 s. If the cycle turns out to be much longer (probe `scan` shows it), re-run the timing-sensitive steps (pulse, restr, pid) with waits scaled up accordingly.

## 5. Probe `dlong` optional soak

The last steps of `dlong` start two DOM blocks of 24 h (86400 s) and 7 d (604800 s) and are NOT part of the 3 minute run. Start them at the end of the session (write `soak_in` = 1), leave the program running, and read `soak24` after 24 h 5 min (expect 1) and `soak7` after 7 d 5 min (expect 1, `soak24` stays 1), then set `soak_in` = 0. If nobody can come back, skip: record 'soak not run'.

## 6. How to read the results

* `probes.json`: for each probe `steps[].read[]` has `expect`, `tol`, `mode`, `unconfirmed`, `item` (U01-U16). `meta.reading_modes` defines match / record / delta / same_as; `meta.verdicts` defines CONFIRMED / DIFFERS / UNEXPECTED.
* Record **both** the observed value and the time. For rates (restr, runtime, scan) compute slope = (v2 - v1) / (t2 - t1).
* The `order` probe: read the six flags and look them up in `probes.json` `probes[order].decode` (or the table at the end of the results sheet). Model result: cyclic order A->B->C (programs run in import order a, b, c). The other pattern (cyclic A->C->B, e.g. C,B,A) would mean execution follows the sequence numbers (a uses 3000+, b 2000+, c 1000+). Any other string: write down the six flags and stop.
* The `scan` probe: cycle time = (rt_s at 'fin' - rt_s at 'base') / cnt; compare with the Log Viewer 'Total' time and the Programming Tool Configuration cycle.
* A **DIFFERS** is a result, not a failure: it changes how the library must be adapted (see the item text in README). **UNEXPECTED / BAD** means stop.

## 7. Stop-and-report checklist

Stop after the current step and report (do not continue) if: an object or program of the demo changes; any value appears in a band you did not create; the Proton becomes slow or the zzd_energy values stop; a Publish/Validate error; two programs report the same point twice (name clash); the probe `scan` gives a cycle outside 0.05-1.0 s; any BAD reading.

## 8. End of session

1. For every probe input you wrote through Live Mode at P8: write `null` in the Live Value row to relinquish (or confirm in each object's priority array). The list is `points.csv` rows with `tester_writes = yes`.
2. Set `run` / `enable` / `active` inputs to 0 (the probes do that in their last step) so no counter keeps counting; the programs may stay published (or the owner may unpublish them).
3. Re-check the demo: zzd_energy status and a few present values from section 1.3. Re-check the program list: only the g36t_* additions.
4. Fill in RESULTS_TEMPLATE.md and send it with the probes.json observations back.

## 9. Rollback and cleanup list (for the owner)

The tester cannot delete objects or programs and does not try. Rollback = stop writing, release overrides, unpublish (optional, owner), leave everything in place. Leave the following for the owner to delete when the findings are filed:

* **Programs** (Programming Tool projects): `g36t_cmp`, `g36t_within`, `g36t_delay`, `g36t_dlong`, `g36t_restr`, `g36t_pid`, `g36t_pidloop`, `g36t_lc2`, `g36t_latch`, `g36t_runtime`, `g36t_asc`, `g36t_scan`, `g36t_ord_a`, `g36t_ord_b`, `g36t_ord_c`, `g36t_repub`, `g36t_arith`, `g36t_pulse`.
* **Analog Values** AV 1800-1899 used range: cmp 1800-1803, within 1804-1806, delay 1807-1807, dlong 1808-1817, restr 1818-1821, pid 1822-1831, pidloop 1832-1845, lc2 1846-1849, runtime 1850-1853, asc 1854-1855, scan 1856-1860, repub 1861-1867, arith 1868-1883, pulse 1884-1887.
* **Binary Values** BV 1800-1899 used range: cmp 1800-1800, within 1801-1804, delay 1805-1807, dlong 1808-1822, restr 1823-1823, pid 1824-1824, pidloop 1825-1825, latch 1826-1829, runtime 1830-1830, asc 1831-1832, scan 1833-1834, order 1835-1853, repub 1854-1858, arith 1859-1866, pulse 1867-1870.
* Anything created by mistake (record the exact names/instances on the sheet).
* Any Runtime accumulators (g36t_runtime, g36t_scan, g36t_repub, g36t_dlong) hold non-zero values; they cannot be reset and are harmless.

Nothing in this runbook modifies the existing demo programs, points, displays or files.

