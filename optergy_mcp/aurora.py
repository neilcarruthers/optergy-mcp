"""Optergy API ("AuroraAPI.xml") client for Enterprise / Proton / Axon head-ends.

What the API covers, per Optergy's API documentation (Rev 2.0): users, groups,
trendlog and energylog lists, and trendlog / energylog data. It has no point
read/write, alarm, schedule, DDC or display calls. It is a licensed add-on
(System Configuration > Optergy API sets a read and a write password).

Every call is an HTTP POST to /AuroraAPI.xml?<action>; `authentication` is the
read or write password hashed with MD5. The document says parameters go in the
body but its examples put them in the query string, so this client sends the
body first and falls back to the query string once, remembering what worked.
"""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from datetime import datetime

from .config import Device, env
from .transport import OptergyError, check, client

READ_ACTIONS = {"getUser", "getGroup", "getTrendlog", "getTrendlogData", "getEnergylog", "getEnergylogData"}
WRITE_ACTIONS = {"addUser", "editUser", "removeUser", "addGroup", "editGroup", "removeGroup"}

ENERGY_PARAMETERS = {
    0: "Active Energy", 1: "Apparent Energy", 2: "Reactive Energy", 3: "Active Energy (export)",
    4: "Apparent Energy (export)", 5: "Reactive Energy (export)", 6: "Water", 7: "Water (export)",
    8: "Gas", 9: "Gas (export)", 10: "Waste", 11: "Waste (export)", 12: "Diesel", 13: "Diesel (export)",
}
UTILITY_TYPES = {0: "Electricity", 1: "Gas", 2: "Water", 3: "Fluid Energy", 4: "Diesel", 5: "Waste"}

_MODE: dict[str, str] = {}  # device key -> "body" | "query"


def md5(pw: str) -> str:
    return hashlib.md5(pw.encode("utf-8")).hexdigest()


def req_date(dt: datetime) -> tuple[str, str]:
    """Requests take date DD/MM/YYYY and time HH:MM (responses return YYYY-MM-DD HH:MM)."""
    return dt.strftime("%d/%m/%Y"), dt.strftime("%H:%M")


def _xml_to_obj(el: ET.Element):
    kids = list(el)
    if not kids:
        return (el.text or "").strip()
    out: dict = {}
    for k in kids:
        v = _xml_to_obj(k)
        if k.tag in out:
            if not isinstance(out[k.tag], list):
                out[k.tag] = [out[k.tag]]
            out[k.tag].append(v)
        else:
            out[k.tag] = v
    return out


def _as_list(v) -> list:
    if v is None or v == "":
        return []
    return v if isinstance(v, list) else [v]


class AuroraClient:
    def __init__(self, dev: Device):
        if dev.kind not in {"proton", "enterprise", "axon"}:
            raise OptergyError(f"{dev.key}: the Optergy API is on Enterprise/Proton/Axon, not {dev.kind}")
        self.dev = dev

    def call(self, action: str, **params) -> dict:
        if action in READ_ACTIONS:
            pw = env(self.dev.api_read_env, f"{self.dev.key} Optergy API read password")
        elif action in WRITE_ACTIONS:
            pw = env(self.dev.api_write_env, f"{self.dev.key} Optergy API write password")
        else:
            raise OptergyError(f"unknown Optergy API action {action}")
        form = {"authentication": md5(pw), **{k: str(v) for k, v in params.items() if v is not None}}
        modes = [_MODE[self.dev.key]] if self.dev.key in _MODE else ["body", "query"]
        last: Exception | None = None
        with client(self.dev) as c:
            for mode in modes:
                try:
                    if mode == "body":
                        r = c.post(f"/AuroraAPI.xml?{action}", data=form)
                    else:
                        r = c.post("/AuroraAPI.xml", params=[(action, "")] + list(form.items()))
                    check(r, f"{self.dev.key} {action}")
                    doc = self._parse(r.text, action)
                    _MODE[self.dev.key] = mode
                    return doc
                except OptergyError as exc:
                    last = exc
                    # an auth error is the same either way; don't hammer the server
                    if "password" in str(exc).lower():
                        break
        raise last or OptergyError(f"{action} failed")

    def _parse(self, text: str, action: str) -> dict:
        try:
            root = ET.fromstring(text)
        except ET.ParseError:
            raise OptergyError(f"{self.dev.key} {action}: response is not XML (is the Optergy API licensed and "
                               f"enabled under System Configuration > Optergy API?): {text[:200]!r}") from None
        doc = _xml_to_obj(root)
        if not isinstance(doc, dict):
            doc = {}
        if doc.get("error"):
            raise OptergyError(f"{self.dev.key} {action}: {doc['error']}")
        return doc

    # ------------------------------------------------------------ reads
    def users(self, id: int | None = None) -> list[dict]:
        users = _as_list(self.call("getUser", id=id).get("user"))
        for u in users:
            u["group"] = _as_list(u.get("group"))
        return users

    def groups(self, id: int | None = None) -> dict:
        d = self.call("getGroup", id=id)
        return {"groups": _as_list(d.get("group")), "memberships": _as_list(d.get("groupMembership"))}

    def trendlogs(self) -> list[dict]:
        return _as_list(self.call("getTrendlog").get("trendlog"))

    def energylogs(self) -> list[dict]:
        logs = _as_list(self.call("getEnergylog").get("energylog"))
        for e in logs:
            e["utilityTypeName"] = UTILITY_TYPES.get(_int(e.get("utilityType")))
            e["parameterName"] = ENERGY_PARAMETERS.get(_int(e.get("parameter")))
        return logs

    def trendlog_data(self, host: int, instance: int, start: datetime, end: datetime) -> list[dict]:
        sd, st = req_date(start)
        ed, et = req_date(end)
        d = self.call("getTrendlogData", host=host, instance=instance,
                      startDate=sd, startTime=st, endDate=ed, endTime=et)
        return [{"time": r.get("time"), "value": _num(r.get("value"))} for r in _as_list(d.get("record"))]

    def energylog_data(self, host: int, instance: int, parameter: int, start: datetime, end: datetime) -> list[dict]:
        sd, st = req_date(start)
        ed, et = req_date(end)
        d = self.call("getEnergylogData", host=host, instance=instance, parameter=parameter,
                      startDate=sd, startTime=st, endDate=ed, endTime=et)
        return [{"time": r.get("time"), "value": _num(r.get("value")), "unit": r.get("unit")}
                for r in _as_list(d.get("record"))]


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() and "." not in str(v) else f
    except (TypeError, ValueError):
        return v
