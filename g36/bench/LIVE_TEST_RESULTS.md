# Live test on the demo Proton - outcome (2026-10-25/26)

**Status: not completed. The 16 probes and 3 smoke programs were not run.** The live test was stopped because the Proton's programming engine stopped executing programs after the g36t_* programs were published.

## What was done
- Fresh backup taken first (`Job-2026-10-25-20-07-04-part1.backup`).
- 159 probe points created (AV 1800-1887, BV 1800-1870) with the Add Multiple ajax endpoints; verified by BACnet-client reads.
- 18 g36t_* programs imported (RFM folder create + FileUploader + project.json upload, equivalent to PT > Import) and published to Local Device through the PT.
- A BACnet-client read/write harness was built (read/write property by object type/instance) and worked.

## Findings
1. **P864-flagged zips cannot be published on a Proton-hosted device.** Zips generated with `"864":1` make the PT try "Send to device" and fail with "Failed to send input config file". Fix: `"864":0` in project.json (`tools/proton_patch.py`; the generator now defaults to Proton-hosted, set `G36_P864=1` for P864 targets). Patched copies: `bench/zips_proton/`, `importable_proton/`.
2. **After publishing the 18 programs the engine stopped running any program.** Evidence: probe outputs stayed at their initial values after inputs were written (arith sum 13 with x=12,y=5), a scan counter stayed 0, and the demo's kWh accumulators (AV 1514/1515) stopped changing while their input (AV 1501 = 120 kW) stayed constant. It persisted through an interface restart and a full Proton reboot, and through replacing all 18 programs with empty no-op projects and republishing them.
3. **Restoring the pre-test backup fixed it**: the kWh counters count again (AV 1514 239.588 -> 239.657 in 10 s). Cause not identified: it is not one program's logic (swapping `g36t_dlong`, the 4.29-million-second-delay probe, did not help), so it is publishing of this set, the points the programs read/write, or an engine/licence state.
4. The PT has no unpublish control and Proton-hosted programs have no engine status view, which made diagnosis impossible from the UI.

## What this means for the library
- The programs are **offline-verified only** (simulator and unit tests, validator 0 errors); nothing in this library has executed on an Optergy engine. Do not describe it as certified or bench-verified.
- Next time, retest **one program at a time**: create only that probe's points, import + publish one program, check the demo counters (AV 1514/1515) after each step, and keep a backup ready. Stop at the first freeze; that identifies the cause.
- Cleanup after the restore: none needed on the Proton (the restore removed the test objects/programs). Local files only.
