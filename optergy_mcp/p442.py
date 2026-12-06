"""Optergy P442 REST API client (Optergy API Documentation (P442) Rev 1.0, DC-58).

- POST /login with Basic auth; the doc says to carry the returned bearer token but its
  example body shows none, so this client keeps whatever comes back (Authorization header,
  a token field, or session cookies) and sends it on.
- GET /api/config, GET/POST /api/ddc/status ({"state":1} start, {"state":5} stop).
- GET /api/ai (BIs read through /api/ai as 0/1), /api/ao, /api/bo; GET/POST /api/av/<n>, /api/bv/<n>.
- GET /api/modbus/map.
- AV/BV POSTs carry no priority; the doc's GET examples show "priority": 16.
"""

from __future__ import annotations

import base64

from .config import Device, env
from .transport import OptergyError, check, client

DDC_STATES = {0: "idle", 1: "loading", 2: "run", 3: "halt", 4: "restarting", 5: "unloading"}
_SESS: dict[str, dict] = {}


class P442Client:
    def __init__(self, dev: Device):
        if dev.kind != "p442":
            raise OptergyError(f"{dev.key} is a {dev.kind}, not a P442")
        self.dev = dev

    def _login(self, c) -> dict:
        u = env(self.dev.username_env, f"{self.dev.key} username")
        p = env(self.dev.password_env, f"{self.dev.key} password")
        basic = base64.b64encode(f"{u}:{p}".encode()).decode()
        r = check(c.post("/login", headers={"Authorization": f"Basic {basic}",
                                            "Content-Type": "application/json"}), f"{self.dev.key} /login")
        sess: dict = {"cookies": dict(r.cookies), "headers": {}}
        auth = r.headers.get("authorization") or r.headers.get("x-auth-token")
        try:
            body = r.json() or {}
        except ValueError:
            body = {}
        tok = body.get("token") or body.get("accessToken")
        if auth:
            sess["headers"]["Authorization"] = auth if " " in auth else f"Bearer {auth}"
        elif tok:
            sess["headers"]["Authorization"] = f"Bearer {tok}"
        sess["login"] = body
        _SESS[self.dev.key] = sess
        return sess

    def _req(self, method: str, path: str, **kw):
        with client(self.dev) as c:
            sess = _SESS.get(self.dev.key) or self._login(c)
            c.cookies.update(sess["cookies"])
            r = c.request(method, path, headers=sess["headers"], **kw)
            if r.status_code == 401:
                sess = self._login(c)
                c.cookies.update(sess["cookies"])
                r = c.request(method, path, headers=sess["headers"], **kw)
            check(r, f"{self.dev.key} {method} {path}")
            return r.json() if r.content else {}

    def config(self) -> dict:
        return self._req("GET", "/api/config")

    def ddc_status(self) -> dict:
        d = self._req("GET", "/api/ddc/status")
        d["stateName"] = DDC_STATES.get(d.get("state"), "unknown")
        return d

    def set_ddc_state(self, start: bool) -> dict:
        return self._req("POST", "/api/ddc/status", json={"state": 1 if start else 5})

    def inputs(self) -> list[dict]:
        return self._req("GET", "/api/ai").get("ai", [])

    def outputs(self, typ: str) -> list[dict]:
        typ = typ.lower()
        if typ not in ("ao", "bo"):
            raise OptergyError("outputs are ao or bo")
        return self._req("GET", f"/api/{typ}").get(typ, [])

    def value(self, typ: str, n: int) -> dict:
        typ = typ.lower()
        if typ not in ("av", "bv"):
            raise OptergyError("value objects are av or bv")
        return self._req("GET", f"/api/{typ}/{int(n)}")

    def write_value(self, typ: str, n: int, value) -> dict:
        """AV/BV write. Priority is not selectable; the doc's GET examples show 16."""
        cur = self.value(typ, n)
        body = {"objType": 2 if typ.lower() == "av" else 5, "objName": cur.get("objName", ""),
                "num": int(n), "value": value}
        return self._req("POST", f"/api/{typ.lower()}/{int(n)}", json=body)

    def modbus_map(self) -> list[dict]:
        return self._req("GET", "/api/modbus/map").get("data", [])
