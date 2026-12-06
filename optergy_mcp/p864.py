"""Optergy P864 REST API client (Optergy API Documentation (P864) Rev 1.0).

- POST /authorize {username, password} -> {"token": JWT}; send "Authorization: Bearer <JWT>".
- GET /version, GET/PUT /api/device/config, GET /api/device/system-time.
- GET /api/{ai,ao,av,bi,bo,bv}[/:instance].
- POST /api/<type>/:instance {property, value (string), arrayIndex} - the caller picks the priority slot.
- POST /api/ai/:instance/mode {"mode": "2" | "6" | "3|min|max" | "4|weight" ...}.

The document's scope is P864 firmware 5.6.8. Behaviour on 6.x/7.x is not documented,
relinquish is not documented, and there are no schedule/trend/alarm/DDC endpoints.
"""

from __future__ import annotations

import httpx

from .config import Device, env
from .transport import OptergyError, check, client

TYPES = ("ai", "ao", "av", "bi", "bo", "bv")
_TOKENS: dict[str, str] = {}


def _norm(o: dict) -> dict:
    """Responses quote numbers as strings and vary objectType between number and name."""
    out = dict(o)
    pv = out.get("presentValue")
    if isinstance(pv, str):
        try:
            out["presentValue"] = float(pv)
        except ValueError:
            pass
    return out


class P864Client:
    def __init__(self, dev: Device):
        if dev.kind != "p864":
            raise OptergyError(f"{dev.key} is a {dev.kind}, not a P864")
        self.dev = dev

    def _login(self, c: httpx.Client) -> str:
        r = c.post("/authorize", json={
            "username": env(self.dev.username_env, f"{self.dev.key} username"),
            "password": env(self.dev.password_env, f"{self.dev.key} password"),
        })
        check(r, f"{self.dev.key} /authorize")
        tok = (r.json() or {}).get("token")
        if not tok:
            raise OptergyError(f"{self.dev.key} /authorize returned no token")
        _TOKENS[self.dev.key] = tok
        return tok

    def _req(self, method: str, path: str, **kw):
        with client(self.dev) as c:
            tok = _TOKENS.get(self.dev.key) or self._login(c)
            r = c.request(method, path, headers={"Authorization": f"Bearer {tok}"}, **kw)
            if r.status_code == 401:  # expired JWT: log in once more
                tok = self._login(c)
                r = c.request(method, path, headers={"Authorization": f"Bearer {tok}"}, **kw)
            check(r, f"{self.dev.key} {method} {path}")
            return r.json() if r.content else {}

    def version(self) -> str:
        with client(self.dev) as c:
            r = check(c.get("/version"), f"{self.dev.key} /version")
            return (r.json() or {}).get("version", "")

    def device_config(self) -> dict:
        return self._req("GET", "/api/device/config")

    def system_time(self) -> dict:
        return self._req("GET", "/api/device/system-time")

    def objects(self, typ: str) -> list[dict]:
        typ = typ.lower()
        if typ not in TYPES:
            raise OptergyError(f"object type must be one of {TYPES}")
        d = self._req("GET", f"/api/{typ}")
        items = d if isinstance(d, list) else d.get("data") or d.get(typ) or d.get("objects") or []
        if isinstance(d, dict) and not items:
            items = [v for v in d.values() if isinstance(v, dict) and "instance" in v]
        return [_norm(o) for o in items]

    def object(self, typ: str, instance: int) -> dict:
        return _norm(self._req("GET", f"/api/{typ.lower()}/{int(instance)}"))

    def write(self, typ: str, instance: int, value, array_index: int, prop: str = "presentValue") -> dict:
        """Write one property at a chosen priority slot. Callers go through safety.py first."""
        if not 1 <= int(array_index) <= 16:
            raise OptergyError("arrayIndex must be 1..16")
        body = {"property": prop, "value": "Null" if value is None else str(value), "arrayIndex": int(array_index)}
        return _norm(self._req("POST", f"/api/{typ.lower()}/{int(instance)}", json=body))

    def set_ai_mode(self, instance: int, mode: str) -> dict:
        return self._req("POST", f"/api/ai/{int(instance)}/mode", json={"mode": str(mode)})


def priority_array(obj: dict) -> list:
    pa = obj.get("priorityArray") or []
    return [None if (v is None or str(v).lower() == "null") else v for v in pa]
