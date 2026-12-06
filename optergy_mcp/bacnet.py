"""BACnet/IP access to Optergy devices (Proton/Enterprise host objects, P864, P442).

Used where the REST APIs are silent: priority arrays, releases, schedules, and any
object the APIs don't expose. BACnet is UDP 47808; it does NOT pass through an
HTTP tunnel such as Cloudflare Tunnel, so it only works on the site LAN or over a
VPN/routed link.

Opens a short-lived bacpypes3 application on a local port other than 47808
(default 47810), so it can run beside YABE or the Optergy server itself.
"""

from __future__ import annotations

import asyncio
import os
from datetime import time as dtime

from .transport import OptergyError

LOCAL = os.environ.get("OPTERGY_MCP_BACNET_LOCAL", "0.0.0.0:47810")
LOCAL_INSTANCE = int(os.environ.get("OPTERGY_MCP_BACNET_INSTANCE", "3990001"))
BACNET_TYPES = {"AI": "analog-input", "AO": "analog-output", "AV": "analog-value",
                "BI": "binary-input", "BO": "binary-output", "BV": "binary-value",
                "SCH": "schedule", "CAL": "calendar", "TL": "trend-log", "DEV": "device"}
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def objid(ref: str) -> str:
    """'AV-90' -> 'analog-value,90'."""
    t, _, n = ref.upper().partition("-")
    if t not in BACNET_TYPES or not n.isdigit():
        raise OptergyError(f"bad object reference {ref!r} (use AV-90, BO-1, SCH-1 ...)")
    return f"{BACNET_TYPES[t]},{int(n)}"


def _plain(v):
    """bacpypes3 values -> JSON-friendly Python."""
    if v is None:
        return None
    name = type(v).__name__
    if name == "Null":
        return None
    if isinstance(v, (int, float, str, bool)):
        return v
    if hasattr(v, "attr"):  # Enumerated
        return str(v)
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if hasattr(v, "_elements") or hasattr(v, "dict_contents"):
        try:
            return {k: _plain(x) for k, x in v.dict_contents().items()}
        except Exception:
            pass
    return str(v)


async def _with_app(fn):
    from bacpypes3.app import Application
    from bacpypes3.argparse import SimpleArgumentParser

    args = SimpleArgumentParser().parse_args(["--address", LOCAL, "--instance", str(LOCAL_INSTANCE),
                                              "--name", "optergy-mcp"])
    app = Application.from_args(args)
    try:
        return await fn(app)
    finally:
        app.close()


def run(fn):
    try:
        return asyncio.run(_with_app(fn))
    except OptergyError:
        raise
    except Exception as exc:  # timeouts, abort/reject PDUs
        raise OptergyError(f"BACnet: {type(exc).__name__}: {exc}") from None


def read(address: str, ref: str, prop: str = "present-value", index: int | None = None):
    async def go(app):
        return _plain(await app.read_property(address, objid(ref), prop, index))
    return run(go)


def priority_array(address: str, ref: str) -> list:
    return read(address, ref, "priority-array")


def write(address: str, ref: str, value, priority: int, prop: str = "present-value"):
    """value None = relinquish (write NULL at that priority)."""
    from bacpypes3.primitivedata import Null

    async def go(app):
        v = Null(()) if value is None else value
        if ref.upper().startswith("B") and isinstance(value, (bool, int)) and value is not None:
            v = "active" if value else "inactive"
        await app.write_property(address, objid(ref), prop, v, None, int(priority))
        return True
    return run(go)


def who_is(address: str | None = None, low: int | None = None, high: int | None = None, timeout: float = 3.0):
    async def go(app):
        from bacpypes3.pdu import Address
        res = await app.who_is(low, high, Address(address) if address else None, timeout)
        return [{"instance": r.iAmDeviceIdentifier[1], "address": str(r.pduSource),
                 "vendor": int(r.vendorID)} for r in res]
    return run(go)


# ------------------------------------------------------------------ schedules
def _t(s) -> str:
    return str(s)[:5] if not isinstance(s, dtime) else s.strftime("%H:%M")


def read_schedule(address: str, ref: str) -> dict:
    async def go(app):
        oid = objid(ref)
        weekly = await app.read_property(address, oid, "weekly-schedule")
        out = {}
        for day, ds in zip(DAYS, weekly or []):
            entries = []
            for tv in ds.daySchedule or []:
                t = tv.time
                hh = f"{t[0]:02d}:{t[1]:02d}" if isinstance(t, tuple) else _t(t)
                val = tv.value
                entries.append({"time": hh, "value": _plain(getattr(val, "value", val) if hasattr(val, "value") else val)})
            out[day] = entries
        name = _plain(await app.read_property(address, oid, "object-name"))
        try:
            default = _plain(await app.read_property(address, oid, "schedule-default"))
        except Exception:
            default = None
        return {"object": ref.upper(), "name": name, "default": default, "weekly": out}
    return run(go)


def build_weekly(weekly: dict[str, list[dict]], binary: bool):
    """Plain dict -> bacpypes3 weekly-schedule value. Kept separate so it can be unit tested."""
    from bacpypes3.basetypes import DailySchedule, TimeValue
    from bacpypes3.primitivedata import Enumerated, Null, Real, Time

    days = []
    for day in DAYS:
        tvs = []
        for e in sorted(weekly.get(day, []), key=lambda x: x["time"]):
            hh, mm = (int(x) for x in e["time"].split(":"))
            v = e["value"]
            if v is None:
                pv = Null(())
            elif binary:
                pv = Enumerated(1 if v in (1, True, "active", "on", "On") else 0)
            else:
                pv = Real(float(v))
            tvs.append(TimeValue(time=Time((hh, mm, 0, 0)), value=pv))
        days.append(DailySchedule(daySchedule=tvs))
    return days


def write_schedule(address: str, ref: str, weekly: dict[str, list[dict]], binary: bool):
    async def go(app):
        await app.write_property(address, objid(ref), "weekly-schedule", build_weekly(weekly, binary))
        return True
    return run(go)
