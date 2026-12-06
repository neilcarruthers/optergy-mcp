"""Two-step confirmed writes.

prepare_*() checks the allowlist and the priority, reads the current state, stores a
pending command and returns a one-time token with a plain-English summary. Nothing is
written until confirm(token) is called within confirm_ttl_s. Every write and release is
logged to `changes`; every override that is still in place sits in `active_overrides`.

Priority rule: a write may only use priority min_priority (default 8) through 16.
P8 is where Optergy puts operator/graphic overrides, so nothing here can beat them.

Per path:
- P864 REST: the caller picks arrayIndex -> checked against the rule.
- P442 REST AV/BV: no priority field; Optergy's doc shows priority 16 on the object -> allowed,
  but logged as 16 (inferred) and flagged as such.
- BACnet: the priority is sent explicitly -> checked against the rule.
- P442 AO/BO "override" field: priority not documented -> refused unless
  safety.allow_unconfirmed_priority is true.
"""

from __future__ import annotations

import json
import secrets
import time

from . import bacnet, db
from .config import OBJ_RE, Config, Device
from .p442 import P442Client
from .p864 import P864Client, priority_array
from .transport import OptergyError

WRITABLE = {"AO", "AV", "BO", "BV"}


class SafetyError(OptergyError):
    pass


def _check_target(cfg: Config, dev: Device, obj: str) -> tuple[str, int]:
    m = OBJ_RE.match(obj.upper())
    if not m:
        raise SafetyError(f"bad object {obj!r} (use AV-90)")
    typ, inst = m.group(1), int(m.group(2))
    if typ not in WRITABLE:
        raise SafetyError(f"{obj} is an input; inputs are not written")
    site = cfg.sites[dev.site]
    if f"{dev.name}:{typ}-{inst}" not in site.write_allowlist:
        raise SafetyError(f"{dev.key} {obj} is not on site {dev.site}'s write_allowlist in config.yaml. "
                          f"Add '{dev.name}:{typ}-{inst}' there if this point is meant to be written.")
    return typ, inst


def _check_priority(cfg: Config, priority: int) -> int:
    p = int(priority)
    if not cfg.min_priority <= p <= 16:
        raise SafetyError(f"priority {p} refused: writes are limited to {cfg.min_priority}..16")
    return p


def _route(dev: Device, typ: str, via: str | None) -> str:
    if via:
        return via
    if dev.kind == "p864" and dev.base_url:
        return "p864-rest"
    if dev.kind == "p442" and dev.base_url and typ in ("AV", "BV"):
        return "p442-rest"
    if dev.bacnet_address:
        return "bacnet"
    raise SafetyError(f"{dev.key}: no write path for {typ} (P442 AO/BO need BACnet; head-ends need BACnet)")


def read_state(dev: Device, typ: str, inst: int, route: str) -> dict:
    if route == "p864-rest":
        o = P864Client(dev).object(typ, inst)
        return {"value": o.get("presentValue"), "priority_array": priority_array(o)}
    if route == "p442-rest":
        o = P442Client(dev).value(typ, inst)
        return {"value": o.get("value"), "priority": o.get("priority")}
    ref = f"{typ}-{inst}"
    st = {"value": bacnet.read(dev.bacnet_address, ref)}
    if typ in WRITABLE:
        try:
            st["priority_array"] = bacnet.priority_array(dev.bacnet_address, ref)
        except OptergyError:
            pass
    return st


def _store(conn, cfg: Config, payload: dict) -> str:
    tok = secrets.token_hex(4)
    now = time.time()
    conn.execute("DELETE FROM pending WHERE expires < ?", (now,))
    conn.execute("INSERT INTO pending VALUES(?,?,?,?)", (tok, now, now + cfg.confirm_ttl_s, json.dumps(payload)))
    conn.commit()
    return tok


def prepare_write(conn, cfg: Config, dev: Device, obj: str, value, priority: int = 8, via: str | None = None) -> dict:
    typ, inst = _check_target(cfg, dev, obj)
    route = _route(dev, typ, via)
    if route == "p442-rest":
        priority = 16  # not selectable on the P442 API
        note = "P442 API has no priority field; Optergy's doc shows priority 16 (inferred, verify on a bench unit)"
    else:
        note = None
    pri = _check_priority(cfg, priority)
    if value is None:
        raise SafetyError("use prepare_release to release; value may not be empty")
    lim = cfg.sites[dev.site].limits.get(f"{dev.name}:{typ}-{inst}")
    if lim:
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise SafetyError(f"{typ}-{inst} is analog; {value!r} is not a number") from None
        if not lim[0] <= v <= lim[1]:
            raise SafetyError(f"{value} is outside the allowed range {lim[0]}..{lim[1]} for {dev.key} {typ}-{inst}")
    elif typ in ("BO", "BV") and str(value).lower() not in ("active", "inactive", "1", "0", "on", "off", "true", "false"):
        raise SafetyError(f"{typ}-{inst} is binary; use Active/Inactive")
    state = read_state(dev, typ, inst, route)
    payload = {"op": "write", "device": dev.key, "obj": f"{typ}-{inst}", "value": value,
               "priority": pri, "route": route, "before": state}
    tok = _store(conn, cfg, payload)
    return {"token": tok, "expires_in_s": cfg.confirm_ttl_s,
            "summary": f"Write {value} to {dev.key} {typ}-{inst} at priority {pri} via {route}. "
                       f"Current value {state.get('value')}.",
            "before": state, "note": note}


def prepare_release(conn, cfg: Config, dev: Device, obj: str, priority: int = 8, via: str | None = None) -> dict:
    typ, inst = _check_target(cfg, dev, obj)
    route = via or ("bacnet" if dev.bacnet_address else _route(dev, typ, None))
    if route == "p442-rest":
        raise SafetyError("the P442 API documents no relinquish; release over BACnet (configure bacnet.address) "
                          "or from Studio / the web UI")
    if route == "p864-rest" and not cfg.p864_rest_release:
        raise SafetyError("the P864 API documents no relinquish. Configure bacnet.address for this device, or "
                          "release from the P864 web I/O page, or (after proving it on a bench unit) set "
                          "safety.p864_rest_release: true to try writing 'Null' at the same arrayIndex")
    pri = _check_priority(cfg, priority)
    state = read_state(dev, typ, inst, route)
    tok = _store(conn, cfg, {"op": "release", "device": dev.key, "obj": f"{typ}-{inst}",
                             "priority": pri, "route": route, "before": state})
    return {"token": tok, "expires_in_s": cfg.confirm_ttl_s,
            "summary": f"Release priority {pri} on {dev.key} {typ}-{inst} via {route}.", "before": state}


def prepare_schedule(conn, cfg: Config, dev: Device, sched: str, weekly: dict, binary: bool) -> dict:
    ref = sched.upper()
    if f"{dev.name}:{ref}" not in cfg.sites[dev.site].write_allowlist:
        raise SafetyError(f"{dev.key} {ref} is not on the write_allowlist (add '{dev.name}:{ref}')")
    if not dev.bacnet_address:
        raise SafetyError("Optergy's REST APIs have no schedule endpoints; schedules need bacnet.address")
    bad = [d for d in weekly if d not in bacnet.DAYS]
    if bad:
        raise SafetyError(f"unknown day(s) {bad}; use {bacnet.DAYS}")
    bacnet.build_weekly(weekly, binary)  # fail early on bad times/values
    before = bacnet.read_schedule(dev.bacnet_address, ref)
    merged = {**before["weekly"], **weekly}
    tok = _store(conn, cfg, {"op": "schedule", "device": dev.key, "obj": ref, "weekly": merged,
                             "binary": binary, "before": before, "priority": None, "route": "bacnet"})
    return {"token": tok, "expires_in_s": cfg.confirm_ttl_s,
            "summary": f"Replace the weekly schedule of {dev.key} {ref} ({before.get('name')}) on "
                       f"{', '.join(weekly)}; other days unchanged.", "before": before["weekly"], "after": merged}


def confirm(conn, cfg: Config, token: str) -> dict:
    row = conn.execute("SELECT * FROM pending WHERE token=?", (token,)).fetchone()
    if not row:
        raise SafetyError("unknown or already-used token; prepare the write again")
    conn.execute("DELETE FROM pending WHERE token=?", (token,))
    conn.commit()
    if row["expires"] < time.time():
        raise SafetyError("token expired; prepare the write again")
    p = json.loads(row["payload"])
    dev = cfg.device(p["device"])
    if p["op"] == "schedule":
        bacnet.write_schedule(dev.bacnet_address, p["obj"], p["weekly"], p["binary"])
        after = bacnet.read_schedule(dev.bacnet_address, p["obj"])
        db.log_change(conn, dev.key, p["obj"], "schedule", p["before"]["weekly"], after["weekly"], None, "bacnet")
        return {"done": "schedule", "device": dev.key, "obj": p["obj"], "after": after}
    typ, inst = p["obj"].split("-")
    inst = int(inst)
    value = p.get("value") if p["op"] == "write" else None
    route, pri = p["route"], p["priority"]
    if route == "p864-rest":
        P864Client(dev).write(typ, inst, value, pri)
    elif route == "p442-rest":
        P442Client(dev).write_value(typ, inst, value)
    elif route == "bacnet":
        bacnet.write(dev.bacnet_address, p["obj"], value, pri)
    else:
        raise SafetyError(f"unknown route {route}")
    after = read_state(dev, typ, inst, route)
    key = (dev.key, p["obj"], pri)
    if p["op"] == "write":
        conn.execute("INSERT OR REPLACE INTO active_overrides VALUES(?,?,?,?,?,?)",
                     (*key, json.dumps(value), time.time(), route))
    else:
        conn.execute("DELETE FROM active_overrides WHERE device=? AND obj=? AND priority=?", key)
    db.log_change(conn, dev.key, p["obj"], p["op"], p["before"], after, pri, route)
    return {"done": p["op"], "device": dev.key, "obj": p["obj"], "priority": pri, "route": route,
            "before": p["before"], "after": after,
            "reminder": "Release this override before leaving the site." if p["op"] == "write" else None}


def active(conn) -> list[dict]:
    return db.rows(conn.execute("SELECT * FROM active_overrides ORDER BY ts"))
