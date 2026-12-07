# optergy-mcp

A local [Model Context Protocol](https://modelcontextprotocol.io) server that lets Claude Desktop (or another MCP client) work with **Optergy** building automation:

- **Head-ends** (Proton, Enterprise, Axon): trendlog and energylog data, users and groups, through the Optergy API
- **P864 and P442 controllers**: device config, live I/O values and DDC engine state through their REST APIs
- **BACnet/IP** where the site network is reachable: any property, priority arrays, releases, schedules
- **Confirmed writes**: allowlist, priority 8–16 only, two-step preview then confirm, full change log
- **DDC programming**: read Programming Tool `.zip` and Studio/P442 `.ddc` programs, and build importable P864 projects from a block spec
- **ASHRAE Guideline 36-2021**: a generator for complete G36 program sets (multiple-zone VAV AHU, VAV boxes, hot-water plant), 98 programs for the reference job, with conformance matrices, 231 offline tests, a block simulator and a pre-deployment check
- **Graphics**: 102 3D equipment sprites with live animation overlays (fans and pumps spin, pipes flow, burners glow, alarm halos, hand/off/auto badges, valve gauges, colour by value), floor plans with zones coloured against setpoint, phone layouts, live-display XML in the Proton 3.0.4 format, deploy bundles and previews
- **Tagging**: Haystack markers and Brick classes from point names, with a coverage report

> **Safety first.** This tool can command live building equipment. Writes are limited to an allowlist, priority 8 or lower, and a two-step confirm, but you are responsible for what it is pointed at. Start read-only, then use dedicated test points on a bench unit. See [SECURITY.md](SECURITY.md).

**Requirements:** Python 3.11+ (tested on 3.13), Claude Desktop or another MCP client, and at least one of: an Optergy head-end with the **Optergy API** licence add-on, a P864, or a P442.

```
Claude Desktop ──stdio──> optergy_mcp.server ──HTTPS──> Proton / Enterprise / Axon   (Optergy API: /AuroraAPI.xml)
                               │              ──HTTPS──> P864 (JWT)  /  P442 (login)
                               │              ──UDP 47808──> BACnet/IP (site LAN or VPN only)
                               └── data/optergy.db <── optergy_mcp.poller (values, trend sync, tags)
```

## What each Optergy interface can and cannot do

This shapes everything else, so it comes first. From Optergy's API documents:

| Interface | Reads | Writes | Not available |
|---|---|---|---|
| **Optergy API** (Enterprise/Proton/Axon, licensed add-on) | users, groups, trendlog list + data, energylog list + data | users and groups only | point values, overrides, alarms, schedules, DDC, displays |
| **P864 REST API** (doc scope: firmware 5.6.8) | device config, system time, AI/AO/AV/BI/BO/BV with priority arrays | any property at a chosen `arrayIndex` (priority) | relinquish (undocumented), schedules, trends, alarms, DDC upload |
| **P442 REST API** | config, DDC engine state, AI (BIs read as 0/1), AO, BO, AV/BV one at a time, Modbus map | AV/BV value (doc shows priority 16), DDC start/stop, reboot, reset | relinquish, priority choice, schedules, `.ddc` upload |
| **BACnet/IP** | anything | anything, at an explicit priority | — but UDP only: not through an HTTP tunnel |

So on a head-end reached over the internet (for example through a Cloudflare Tunnel), you get trend and energy data and users. Live point values and overrides need a controller's REST API or BACnet on the site network.

## Get it running

**1. Install**

```
git clone https://github.com/neilcarruthers/optergy-mcp.git C:\optergy-mcp
```

Windows: double-click `setup.bat`. Linux/macOS: `./setup.sh`. Both create `.venv`, install the pinned packages, run the offline tests and copy `config.example.yaml` to `config.yaml`.

**2. Prepare the devices**

- Head-end: licence the **Optergy API** add-on, then System Configuration > Optergy API: enable it and set a read and a write password.
- P864 / P442: create a web user for this tool (Technician role is enough to read and write I/O on the P864).

**3. Configure** — edit `config.yaml`. Each site lists its devices and a `write_allowlist` (empty = read-only). Secrets are environment variables named in the file, never the file itself. If a hostname is behind **Cloudflare Access**, create a service token and give its two variables under `cf_access`; without it the server reports the Access login redirect.

**4. Prove each layer**

```
.venv\Scripts\python.exe -m optergy_mcp.poller --once
```

It prints how many values or trend records each device returned, or the error for each one.

**5. Add to Claude Desktop** — merge `claude_desktop_config.example.json` into Claude Desktop's config (Settings > Developer > Edit Config), with your paths and variables, and restart Claude Desktop.

**6. Keep the store current (optional)** — run `run_poller.bat` (or `python -m optergy_mcp.poller`) in the background. Live tools work without it; `get_points`, `tag_coverage` and stored trends need it.

## Try it without hardware

```
python sims/mock_optergy.py      # mock head-end :8701, P864 :8702, P442 :8703
python -m pytest -q              # the test suite runs against the same mocks
```

The mocks follow Optergy's documented request and response shapes. They test this code, not real firmware.

## Tools

| Area | Tools |
|---|---|
| Inventory | `list_devices`, `device_info` |
| Points | `read_points`, `read_point`, `get_points`, `poll_now`, `bacnet_read`, `bacnet_who_is` |
| Head-end | `list_trendlogs`, `trend_data`, `list_energylogs`, `energy_data`, `list_users` |
| P442 | `p442_modbus_map` |
| Writes | `prepare_write`, `prepare_release`, `read_schedule`, `prepare_schedule_edit`, `confirm`, `active_overrides`, `change_log` |
| DDC | `ddc_blocks`, `ddc_validate`, `ddc_build_p864`, `ddc_read` |
| Guideline 36 | `g36_build`, `g36_conformance` |
| Graphics | `list_sprites`, `compose_animated_display`, `list_assets`, `build_display`, `build_equipment_page`, `preview_display`, `read_display` |
| Tagging | `tag_coverage` |

## How writes are kept safe

1. The object must be on the site's `write_allowlist` (`p864:BV-10`, `p864:SCH-1`; analog points as `{point: p864:AV-90, min: 40, max: 80}`, and values outside the range are refused). Inputs are never written.
2. Priority must be 8–16 (`safety.min_priority` cannot be set below 8). P8 is where Optergy puts graphic and operator overrides, and DDC writes default to P9, so a P8 write beats the program until released and never beats an operator.
3. `prepare_*` reads the current value and priority array, and returns a preview and a token. Nothing is written.
4. `confirm(token)` writes, reads back, logs before/after, and records the override as active until released. Tokens expire (`confirm_ttl_s`) and work once.

Per path: **P864 REST** writes at the `arrayIndex` you choose. **P442 REST** AV/BV writes have no priority field; Optergy's document shows priority 16, so they are logged as 16 and flagged as inferred. **P442 AO/BO overrides** are refused (priority undocumented). **Releases** go over BACnet; the P864 REST release (`"Null"` at the same index) is off until you prove it on a bench unit and set `p864_rest_release: true`. **Schedules** are BACnet only.

## DDC programs

- `ddc_read` decodes a Programming Tool project `.zip` (zip of JSON) or a Studio/P442 `.ddc` (MessagePack) into pages and blocks, with a cross-reference of which blocks read and write each object.
- `ddc_build_p864` turns a block spec into an importable P864 project. It validates first: known block types and exact port names, every input filled, outputs only to AV/BV/AO/BO, unique sequence numbers, ≤ 500 blocks per page. Pass `project_template` (an export of the target controller's project) so its 864 IO configuration is kept.
- `.ddc` files are read-only here: their checksums use an unknown algorithm. For a P442, build the P864 zip and convert it in Studio.
- Block catalogue: `ddc_blocks`. Only block types seen in Optergy's sample programs are generated.

**Status:** generated projects have imported and validated cleanly in the Proton 3.0.4 Programming Tool, but none has run on a P864 yet. Always import, open every page and Validate before any Publish or Send to Controller.

## ASHRAE Guideline 36 programs

`g36/` generates Guideline 36-2021 sequences as Programming Tool projects, written clause by clause. It covers general rules (5.1, 5.4), zones (5.2, 5.3), VAV boxes (5.5, 5.6), a multiple-zone VAV AHU (5.15, 5.16) and a hot-water plant (5.21). The reference job (one AHU, 8 zones, one plant) is 98 programs on 11 logical devices, about 10,400 blocks. `g36_build` produces any job shape (zones, cooling-only or reheat boxes, zones per device; Proton-hosted or P864) and runs `deploy_check` on it.

Conformance: 1151 clause rows, 945 FULL (82 %), 142 PARTIAL, 28 not possible in the Programming Tool, 36 not applicable (`g36_conformance`, `g36/conformance/`). Verified offline by 231 tests against reference models written from the standard, a block simulator, the generator's validator (0 errors) and a static interface check (0 errors). The CHW plant (5.20) is not built.

**Not verified on an engine.** The first live run of the bench probes stopped the Proton's programming engine until a backup was restored (`g36/bench/LIVE_TEST_RESULTS.md`). The runbook now requires Programming Tool > Import Project only (that run uploaded files with the Remote File Manager instead), one program per publish, and a check of the Programming Tool log after each one.

## Graphics

### 3D animated displays (optergy-library)

![Offline preview of examples/heating_plant_layout.json](docs/heating_plant_preview.jpg)

`compose_animated_display` places 3D-rendered equipment sprites on a canvas, routes piping between their nozzles, bakes panels and text into the background, and binds animations to live points. Fans and pumps spin in the equipment's own perspective, pipes flow around bends, burners and coils glow with firing rate or valve position, LEDs light green or alarm red, and stacks smoke.

It writes a background image, a read-only animation overlay, the display XML, an offline `preview.html` with simulated values, and a deploy zip laid out as `Images/<folder>/` and `Displays/<folder>/`:

- **Read-only overlay.** It polls the Proton's own `/compiler/XMLRequestListener.html` and never writes. Each animation goes dark if its own point stops answering, and polling pauses while the tab is hidden.
- **Pipes snap to nozzles.** A pipe can name `"B1.supply"`; it snaps to the visible nozzle tip, found from the sprite's alpha mask, and routes orthogonally.
- **Versioned file names.** Changed images always get new names, because the Proton silently refuses to replace an image of the same name.
- **QA on every compose.** It flags overlapping controls, off-canvas items, writable boxes under 125 px and heavy backgrounds.

Layout reference, options and the changes from the original library are in [`optergy_mcp/optanim/README.md`](optergy_mcp/optanim/README.md). `list_sprites` shows the sprites and their anchors. More sprite folders can be added through `asset_dirs`.

### Display XML

`build_display` takes a widget list and writes display XML in the element set and order Proton 3.0.4 saves:

| Widget | Proton tool | Notes |
|---|---|---|
| `value` | Live Value (`XMLText`) | writable when a `write` level is given (the Proton override dialog) |
| `boolean` | Boolean lamp | active/inactive colours; `"alarm": true` = red when active |
| `checkbox` | Check Box | writes at an explicit `priority` 8–16 |
| `html` | HTML | animation overlays and helpers |
| `label`, `image`, `group`, `button` | Label, Image, Group Box, Button | prefer `link.svg` hot-spots over buttons for navigation |
| `snippet` | anything else | captured from a Display Tool save (Range, Spectrum Overlay, Live Trends ...); see `assets/builtin/snippets/README.md` |

`build_equipment_page` builds a standard page from a short description: header, Home/Back navigation, symbols, and side panels (Status, Temperatures, Setpoints, Pumps & Fans, Tuning). It uses lamps for read-only binaries, check boxes for writable ones, and read/write levels of setpoints 4, plant 6 and tuning 8. `preview_display` renders a rough PNG of the layout to catch overlaps and clipped text. It is not Optergy's renderer. A small set of animated GIF symbols in `assets/builtin` is kept for simple pages.

Deploy (each step is a live write): back up with Display Files + Images, upload with Remote File Manager (`/tools/RemoteFileManager.html`, one file per submit, new file names for changed images), then Display Manager > **Scan** and answer **No** to removing non-existent displays.

## What has been tested, and what has not

| Tested | Not yet tested |
|---|---|
| Generated P864 projects imported and validated with 0 errors in the Proton 3.0.4 Programming Tool (four AHU programs, Oct 2026) | Those programs running on a P864 |
| Display XML in this format uploaded, scanned and opened on a Proton 3.0.4 | Live values with the controllers online; the animation overlay polling a live Proton |
| Every client path against mocks built from Optergy's API documents | The REST and Optergy API clients against a real Proton, Enterprise, Axon, P864 or P442 |
| Optergy API body/query fallback, MD5 auth, error handling, Cloudflare Access redirect detection | Optergy API on v6.x head-ends (the document is from 2017) |
| Two-step writes, allowlist, priority limits, expiry, change log | P864 REST release; P442 write priority; P864 API on 6.x/7.x firmware |
| DDC generator round trip against Optergy's FCU sample; `.ddc` decode of the same sample | BACnet schedule writes on Optergy devices |
| Composer output (background, piping, overlay, widgets) rendered offline in Chrome with simulated values | |

## Files

```
optergy_mcp/
  server.py      MCP tools                 poller.py   value polling, trend sync, tagging
  config.py      config.yaml loader        safety.py   allowlist, priorities, confirm, change log
  aurora.py      Optergy API client        p864.py     P864 REST client     p442.py   P442 REST client
  bacnet.py      BACnet/IP (bacpypes3)     db.py       SQLite store
  ddc_p864.py    P864 project builder/validator/decoder      ddc_studio.py   .ddc reader
  display.py     display XML build/read    graphics.py equipment pages, preview     assets.py  GIFs, asset index, bundles
  optanim/       3D sprite library, animation overlay composer, link/comms helper SVGs
  tagger.py      Haystack/Brick tagging
sims/mock_optergy.py   mock head-end, P864, P442
tests/                 pytest suite and DDC fixtures
assets/builtin/        original animated and static symbols; snippets/ for captured tools
```

## Contributing, security and licence

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). MIT licence. Not affiliated with or endorsed by Optergy; product names belong to their owners.
