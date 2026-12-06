# Security and safety

This server can command live building equipment. Read this before pointing it at a real site.

## Use it safely

- **Start read-only.** A site with an empty `write_allowlist` cannot be written. Use the mocks (`sims/mock_optergy.py`), then a bench unit, before any occupied building.
- **Keep the allowlist short.** Only `device:OBJECT` entries listed under a site's `write_allowlist` can be written. Analog points need `min` and `max`. Prefer dedicated test points and program-read setpoints/enables over raw outputs.
- **Priorities 1 to 7 are never written.** `safety.min_priority` cannot be set below 8. Life-safety and critical sequences must never depend on this tool.
- **Keep Claude Desktop's approval on** for `confirm`, and never let a client call `confirm` in the same turn as the preview.
- **Release what you set.** `active_overrides` lists overrides this server placed. The P864 and P442 APIs document no relinquish, so releases go over BACnet unless you have proven the P864 REST release on a bench unit.
- **Head-end security settings are not exposed.** The Optergy API can add, edit and remove users and groups; this server only reads them.
- **BACnet/IP has no authentication.** Use it on the controls network or a VPN you trust, never across the internet.
- **Secrets stay out of files.** API passwords, controller logins and Cloudflare Access service tokens are read from environment variables named in `config.yaml`. The Optergy API sends its password as an MD5 hash, which is not encryption: use HTTPS.
- **Remote access.** If a head-end is published through a tunnel (for example Cloudflare Tunnel), put Cloudflare Access in front of it and give this server a service token, rather than exposing the web UI openly.

## What not to commit

`config.yaml`, `data/` (point names, values, history, change log and generated files from a real site), captured displays and any third-party graphics kit. `.gitignore` excludes the usual ones. Check `git status` before every push.

## Reporting a problem

If you find a way to write outside the allowlist or the limits, write at a priority below 8, or replay a token, open a private security advisory at <https://github.com/neilcarruthers/optergy-mcp/security/advisories/new> rather than a public issue.
