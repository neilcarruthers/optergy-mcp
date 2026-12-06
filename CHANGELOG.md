# Changelog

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
