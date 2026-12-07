# Changelog

## 0.4.0 — 2026-12-06

- Sprites: 10 new (radiant manifold, zone valve, mixing valve, steam boiler, steam PRV station, condensate return unit, snow-melt slab, lighting control panel, ceiling occupancy sensor, DHW recirculation pump), rendered with the library's Blender builders; 102 in total. Connections turned toward the camera on the gas and firetube boilers, both chillers and the plate heat exchanger (they were behind the casing).
- Connection points: `ports.json` per sprite (visible nozzle tip, outward direction, real-nozzle flag), explicit `port_<anchor>` in builders, warnings for pipes ending on a casing.
- Flip a sprite (image, animations and ports).
- New states: alarm halo around the equipment outline, hand/off/auto and general value badges, valve/damper position gauge, colour by value on flows, glows, LEDs, levels and gauges.
- Floor plans: plan image, zones from polygons, rectangles or a colour mask, coloured by deviation from setpoint, occupancy grey-out, live temperatures, links, legend.
- Phone layouts: 860 px portrait `<name>_m` pages with hero crop, cropped overlay, stacked cards and the `navm.svg` viewport/nav helper.
- Fixes: setpoint and occupancy points were never polled (zones bound to a setpoint point would not have coloured on a Proton); the pipe router could double back along a line; preview drew nav, charts and alignment wrongly.
- Bench test page (`examples/bench_test_layout.json`, device 300 demo points) ready to deploy.

## 0.3.0 — 2026-12-06

- Full optergy-library sprite set: 92 sprites (air 28, plant 20, component 31, electrical 13) with metadata, catalogue and the Blender builders. Fixed 45 sprites whose metadata named a status LED anchor that does not exist (`led:status` vs `led`), in the sprites and in the builders.
- Composer: `bind` (one point drives every listed animation of a sprite), `charts`, `clocks`, `tickers`; `list_sprites` shows titles, listed animations and a category filter.
- Helpers from the deployed zz_3d_test set, generalised: `chart.svg` (time window parameter), `clock.svg` (locale), `ticker.svg` (messages from the URL instead of fixed sample text).
- ASHRAE Guideline 36 program library (`g36/`): generator, 98-program reference build for the Proton, specs, interface tables, conformance matrices, 231 tests, block simulator, bench probes. It shares the repo's single P864 project generator. New `tools/deploy_check.py` (load per device, long-delay and multiple-writer checks, target flag check, publish order) and MCP tools `g36_build` and `g36_conformance`. CI runs the G36 build, checks and all seven suites.
- Bench runbook: lessons from the first live run (Import Project only, one program per publish, Programming Tool log cycle check, `g36t_dlong` last and alone).

## 0.2.0 — 2026-12-06

- Added the optergy-library 3D graphics kit: equipment sprites with anchors, the live SVG animation overlay (spin, flow, glow, led, smoke, vapor, level), the layout composer, and the `link.svg` / `comms.svg` helpers. New tools: `list_sprites`, `compose_animated_display`.
- Improvements to the kit: binary points drive glows on/off (a BV-driven burner previously glowed at 1 %); per-point staleness instead of all-or-nothing; polling pauses in hidden tabs; reduced-motion support; `any_of`, `inv`, `poll_s`; pipes with nozzle snapping (from the sprite alpha mask) and orthogonal routing; panels and text baked into the background; Pillow instead of ImageMagick; JPG backgrounds; content-hashed file names (the Proton won't replace an image of the same name); QA warnings; offline preview with live widgets; site-neutral helpers.
- Writable values get the Proton override spinner and button; unmapped mirror points draw grey.
- Display XML now follows the Proton 3.0.4 element set and order. Added Boolean lamp, Check Box (explicit command priority) and HTML widgets. Equipment pages use lamps and check boxes for binaries.
- README: P864 projects validated on Proton 3.0.4; displays in this format uploaded and opened on Proton 3.0.4.

## 0.1.0 — 2026-12-06

First release.

- Optergy API client (Enterprise/Proton/Axon): users, groups, trendlogs, energylogs and their data; MD5 auth; body/query fallback; Cloudflare Access service tokens.
- P864 REST client (JWT) and P442 REST client (login session): config, I/O values, DDC state, Modbus map.
- BACnet/IP via bacpypes3: reads, priority arrays, releases, Who-Is, weekly schedules.
- Two-step confirmed writes with allowlist, analog limits, priority 8–16, change log and active-override tracking.
- Poller with SQLite store, trend sync and Haystack/Brick tagging.
- DDC: P864 project builder/validator/decoder and Studio `.ddc` reader.
- Graphics: display XML builder and reader, equipment pages, captured snippets, animated GIF symbol set, image bundles and layout preview.
- Mock head-end, P864 and P442 for tests.
