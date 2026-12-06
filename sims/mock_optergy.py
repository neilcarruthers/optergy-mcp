"""Mock Optergy devices for tests and demos: a head-end (Optergy API), a P864 and a P442.

Request and response shapes follow Optergy's API documents. It is a stand-in for
testing this repo's code paths, not a reproduction of real firmware behaviour.

    python sims/mock_optergy.py            # head-end :8701, P864 :8702, P442 :8703 (plain HTTP)
"""

from __future__ import annotations

import base64
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

READ_PW, WRITE_PW = "readpw", "writepw"
USER, PASS = "tech", "techpw"
MD5 = {hashlib.md5(READ_PW.encode()).hexdigest(): "read", hashlib.md5(WRITE_PW.encode()).hexdigest(): "write"}


def _pa(val=None, slot=None):
    a = [None] * 16
    if slot:
        a[slot - 1] = val
    return a


class State:
    def __init__(self):
        self.p864 = {
            ("ai", 1): {"instance": 1, "objectName": "Analog Input 1", "description": "HWS Temp", "presentValue": "61.5", "units": 62, "mode": "2|62"},
            ("ai", 2): {"instance": 2, "objectName": "Analog Input 2", "description": "HWR Temp", "presentValue": "48.0", "units": 62, "mode": "2|62"},
            ("ao", 1): {"instance": 1, "objectName": "Analog Output 1", "description": "Mixing Valve", "presentValue": "35.0", "units": 98, "priorityArray": _pa("35", 9), "relinquishDefault": "Null"},
            ("av", 90): {"instance": 90, "objectName": "HWS Setpoint", "description": "HWS SP", "presentValue": "60.0", "units": 62, "priorityArray": _pa(), "relinquishDefault": "60"},
            ("bi", 1): {"instance": 1, "objectName": "Binary Input 1", "description": "Boiler Status", "presentValue": "Active"},
            ("bo", 1): {"instance": 1, "objectName": "Binary Output 1", "description": "Boiler Enable", "presentValue": "Active", "priorityArray": _pa("Active", 9), "relinquishDefault": "Inactive"},
            ("bo", 2): {"instance": 2, "objectName": "Binary Output 2", "description": "HW Pump S/S", "presentValue": "Active", "priorityArray": _pa("Active", 9), "relinquishDefault": "Inactive"},
            ("bv", 10): {"instance": 10, "objectName": "MCP Test Cmd", "description": "test", "presentValue": "Inactive", "priorityArray": _pa(), "relinquishDefault": "Inactive"},
        }
        self.p442_av = {1: {"objType": 2, "objName": "Zone SP", "num": 1, "value": 21.5, "priority": 16}}
        self.p442_bv = {1: {"objType": 5, "objName": "Occ Cmd", "num": 1, "value": 1, "priority": 16}}
        self.ddc_state = 2
        self.writes: list = []


STATE = State()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json", headers=None):
        data = body if isinstance(body, bytes) else (json.dumps(body) if ctype == "application/json" else body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def _route(self, method):
        mode = self.server.mode
        if mode == "head":
            return self._aurora()
        if mode == "p864":
            return self._p864(method)
        return self._p442(method)

    # ---------------------------------------------------------- Optergy API
    def _aurora(self):
        if not self.headers.get("CF-Access-Client-Id"):  # stands in for a Cloudflare Access-protected hostname
            return self._send(302, "", "text/plain", {"Location": "https://team.cloudflareaccess.com/cdn-cgi/access/login"})
        u = urlsplit(self.path)
        if u.path != "/AuroraAPI.xml":
            return self._send(404, "not found", "text/plain")
        q = parse_qsl(u.query, keep_blank_values=True)
        action = q[0][0] if q else ""
        params = dict(q[1:])
        params.update(dict(parse_qsl(self._body().decode())))
        kind = MD5.get(params.get("authentication", ""))
        def xml(inner):
            return self._send(200, f"<response><action>{action}</action><requestTime>2026-12-06 12:00</requestTime>{inner}</response>",
                              "text/xml")
        if action.startswith("get") and kind not in ("read",):
            return xml("<error>Invalid MD5 hashed read password</error>")
        if action == "getTrendlog":
            return xml("<count>2</count><trendlog><host>1001</host><instance>1</instance><description>HWS Temp</description>"
                       "<loggedHost>8641</loggedHost><loggedInstance>AI-1</loggedInstance></trendlog>"
                       "<trendlog><host>1001</host><instance>2</instance><description>HWR Temp</description>"
                       "<loggedHost>8641</loggedHost><loggedInstance>AI-2</loggedInstance></trendlog>")
        if action == "getTrendlogData":
            if not all(k in params for k in ("host", "instance", "startDate", "endDate")):
                return xml("<error>Missing parameter</error>")
            d, m, y = params["startDate"].split("/")
            recs = "".join(f"<record><time>{y}-{m}-{d} {h:02d}:00</time><value>{60 + h / 10:.1f}</value></record>" for h in range(3))
            return xml(f"<host>{params['host']}</host><instance>{params['instance']}</instance><count>3</count>{recs}")
        if action == "getEnergylog":
            return xml("<count>1</count><energylog><name>Main</name><description>Main meter</description><host>1001</host>"
                       "<instance>5</instance><utilityType>0</utilityType><parameter>0</parameter></energylog>")
        if action == "getEnergylogData":
            return xml("<host>1001</host><instance>5</instance><parameter>0</parameter><count>1</count>"
                       "<record><time>2026-12-06 00:00</time><value>12.5</value><unit>kWh</unit></record>")
        if action == "getUser":
            return xml("<user><id>1</id><username>admin</username><firstname>A</firstname><lastname>B</lastname>"
                       "<group>Administrators</group></user><user><id>2</id><username>graphic</username><firstname>G</firstname>"
                       "<lastname>U</lastname><group>View Only</group></user>")
        if action == "getGroup":
            return xml("<group><id>1</id><name>Administrators</name></group><groupMembership><userId>1</userId><groupId>1</groupId></groupMembership>")
        return xml("<error>Unknown action</error>")

    # ---------------------------------------------------------- P864
    def _p864(self, method):
        p = urlsplit(self.path).path
        if p == "/version":
            return self._send(200, {"version": "1.1.7"})
        if p == "/authorize" and method == "POST":
            b = json.loads(self._body() or b"{}")
            if b.get("username") == USER and b.get("password") == PASS:
                return self._send(200, {"token": "jwt-mock"})
            return self._send(401, {"statusCode": 401, "error": "Unauthorized", "message": "Unauthorized."})
        if self.headers.get("Authorization") != "Bearer jwt-mock":
            return self._send(401, {"statusCode": 401, "error": "Unauthorized", "message": "Unauthorized."})
        if p == "/api/device/config":
            return self._send(200, {"deviceInstance": 8641, "bacnetMode": "Segregated", "ipAddress": "192.168.1.50",
                                    "softwareVersion": "7.1.0", "units": "Metric", "baud": "auto"})
        parts = p.strip("/").split("/")
        if len(parts) >= 2 and parts[0] == "api" and parts[1] in ("ai", "ao", "av", "bi", "bo", "bv"):
            t = parts[1]
            if len(parts) == 2:
                return self._send(200, [o for (tt, _), o in STATE.p864.items() if tt == t])
            key = (t, int(parts[2]))
            if key not in STATE.p864:
                return self._send(404, {"statusCode": 404, "error": "Not Found", "message": "No such object"})
            o = STATE.p864[key]
            if method == "POST":
                b = json.loads(self._body() or b"{}")
                STATE.writes.append(("p864", key, b))
                if b.get("property") == "presentValue" and "priorityArray" in o:
                    v = None if str(b["value"]).lower() == "null" else b["value"]
                    o["priorityArray"][int(b["arrayIndex"]) - 1] = v
                    active = next((x for x in o["priorityArray"] if x is not None), o.get("relinquishDefault"))
                    o["presentValue"] = active
            return self._send(200, o)
        return self._send(404, {"statusCode": 404, "error": "Not Found", "message": p})

    # ---------------------------------------------------------- P442
    def _p442(self, method):
        p = urlsplit(self.path).path
        if p == "/login" and method == "POST":
            want = "Basic " + base64.b64encode(f"{USER}:{PASS}".encode()).decode()
            if self.headers.get("Authorization") == want:
                return self._send(200, {"username": USER, "default": 0}, headers={"Set-Cookie": "sid=mock; Path=/"})
            return self._send(401, {"statusCode": 401, "error": "Unauthorized", "message": "Unauthorized."})
        if "sid=mock" not in (self.headers.get("Cookie") or ""):
            return self._send(401, {"statusCode": 401, "error": "Unauthorized", "message": "Unauthorized."})
        if p == "/api/config":
            return self._send(200, {"softwareVersion": "2.0.0", "deviceInstance": 4421, "bacnetMode": 0, "ipAddress": "192.168.1.51"})
        if p == "/api/ddc/status":
            if method == "POST":
                STATE.ddc_state = json.loads(self._body())["state"]
            return self._send(200, {"state": STATE.ddc_state, "project": "fcu1", "errMsg": ""})
        if p == "/api/ai":
            return self._send(200, {"ai": [{"objType": 0, "num": 1, "value": 21.2, "type": 0, "units": 62, "description": "Zone Temp"},
                                           {"objType": 0, "num": 2, "value": 1, "type": 1, "units": 95, "description": "Fan Status"}]})
        if p == "/api/ao":
            return self._send(200, {"ao": [{"objType": 1, "num": 1, "value": 40, "type": 0, "description": "HW Valve", "override": ""}]})
        if p == "/api/bo":
            return self._send(200, {"bo": [{"objType": 4, "num": 1, "value": 1, "description": "Fan S/S", "override": 0}]})
        if p == "/api/modbus/map":
            return self._send(200, {"data": []})
        parts = p.strip("/").split("/")
        if len(parts) == 3 and parts[1] in ("av", "bv"):
            store = STATE.p442_av if parts[1] == "av" else STATE.p442_bv
            n = int(parts[2])
            if method == "POST":
                b = json.loads(self._body())
                STATE.writes.append(("p442", (parts[1], n), b))
                store[n]["value"] = b["value"]
            return self._send(200, store[n])
        return self._send(404, {"statusCode": 404, "error": "Not Found", "message": p})


def start(port: int, mode: str) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.mode = mode
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    import time
    for port, mode in ((8701, "head"), (8702, "p864"), (8703, "p442")):
        start(port, mode)
        print(f"{mode} on http://127.0.0.1:{port}")
    while True:
        time.sleep(3600)
