# Changelog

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
