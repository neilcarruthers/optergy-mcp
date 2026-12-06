# Contributing

Thanks for helping. A few ground rules keep this safe to run against real buildings.

## Before you open a pull request

1. `python -m pytest -q` must pass (it runs against the mock devices in `sims/`).
2. `ruff check .`
3. Never commit a `config.yaml`, a database, generated output or displays from a real site, or a third-party graphics kit.

## Rules for write-path changes

Changes to `safety.py`, `confirm`, or any client `write*` method need a test that proves the rules still hold: allowlist, analog limits, priority floor, one-time expiring tokens and read-back.

## Facts about Optergy

Anything this code assumes about an Optergy API, file format or behaviour should come from Optergy's documentation or an observation on real equipment. Say which in a comment, and mark guesses as unverified. When you confirm something on hardware (a release, a write priority, a display element), update the README's "tested" table in the same PR.

## Style

- Python 3.11+, type hints on public functions.
- `server.py` must never print to stdout (it is the MCP transport). Log to stderr.
- Error messages are shown to the operator as written, so make them plain and actionable.
