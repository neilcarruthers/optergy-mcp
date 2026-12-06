"""Keep the SQLite store current: point values from the P864/P442 REST APIs and
trendlog data from the head-end's Optergy API.

    python -m optergy_mcp.poller --once      # one pass, then exit
    python -m optergy_mcp.poller             # loop (interval from config, default 60 s)
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timedelta

from . import db, tagger
from .aurora import AuroraClient
from .config import Config, Device, load
from .p442 import P442Client
from .p864 import TYPES, P864Client
from .transport import OptergyError


def log(msg: str) -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", file=sys.stderr, flush=True)


def poll_p864(conn, dev: Device) -> int:
    c = P864Client(dev)
    n = 0
    for t in TYPES:
        for o in c.objects(t):
            obj = f"{t.upper()}-{o.get('instance')}"
            db.upsert_point(conn, dev.key, obj, name=o.get("objectName"), description=o.get("description"),
                            units=o.get("units"), value=o.get("presentValue"), out_of_service=o.get("outOfService"),
                            source="p864-rest")
            n += 1
    return n


def poll_p442(conn, dev: Device) -> int:
    c = P442Client(dev)
    n = 0
    for o in c.inputs():
        db.upsert_point(conn, dev.key, f"AI-{o.get('num')}", description=o.get("description"),
                        units=o.get("units"), value=o.get("value"), source="p442-rest")
        n += 1
    for t in ("ao", "bo"):
        for o in c.outputs(t):
            db.upsert_point(conn, dev.key, f"{t.upper()}-{o.get('num')}", description=o.get("description"),
                            value=o.get("value"), source="p442-rest")
            n += 1
    # AV/BV can only be read one by one; poll the ones named in config (values: [AV-1, BV-3])
    for ref in dev.raw.get("values") or []:
        t, _, i = ref.partition("-")
        o = c.value(t, int(i))
        db.upsert_point(conn, dev.key, ref.upper(), name=o.get("objName"), value=o.get("value"), source="p442-rest")
        n += 1
    return n


def sync_trends(conn, dev: Device, hours: float = 24) -> int:
    c = AuroraClient(dev)
    n = 0
    end = datetime.now()
    for t in c.trendlogs():
        host, inst = int(t["host"]), int(t["instance"])
        conn.execute("INSERT OR REPLACE INTO trendlogs VALUES(?,?,?,?,?,?)",
                     (dev.key, host, inst, t.get("description"), _i(t.get("loggedHost")), t.get("loggedInstance")))
        last = conn.execute("SELECT MAX(time) FROM trend_records WHERE device=? AND host=? AND instance=?",
                            (dev.key, host, inst)).fetchone()[0]
        start = end - timedelta(hours=hours)
        if last:
            try:
                start = max(start, datetime.strptime(last[:16], "%Y-%m-%d %H:%M"))
            except ValueError:
                pass
        for r in c.trendlog_data(host, inst, start, end):
            conn.execute("INSERT OR IGNORE INTO trend_records VALUES(?,?,?,?,?)",
                         (dev.key, host, inst, r["time"], r["value"] if isinstance(r["value"], (int, float)) else None))
            n += 1
    return n


def _i(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def retag(conn) -> None:
    import json
    for r in conn.execute("SELECT device, obj, name, description FROM points").fetchall():
        t = tagger.tag(r["obj"], r["name"], r["description"])
        conn.execute("UPDATE points SET tags=? WHERE device=? AND obj=?",
                     (json.dumps({"haystack": t["haystack"], "brick": t["brick"]}), r["device"], r["obj"]))


def once(cfg: Config) -> dict:
    conn = db.connect(cfg.data_dir)
    out = {}
    for site in cfg.sites.values():
        for dev in site.devices.values():
            if not dev.base_url:
                continue
            try:
                if dev.kind == "p864":
                    n = poll_p864(conn, dev)
                elif dev.kind == "p442":
                    n = poll_p442(conn, dev)
                elif dev.api_read_env:
                    n = sync_trends(conn, dev, float(dev.raw.get("trend_hours", 24)))
                else:
                    continue
                conn.execute("INSERT OR REPLACE INTO heartbeat VALUES(?,?,?,?)", (dev.key, time.time(), 1, f"{n} values"))
                out[dev.key] = n
            except OptergyError as exc:
                conn.execute("INSERT OR REPLACE INTO heartbeat VALUES(?,?,?,?)", (dev.key, time.time(), 0, str(exc)))
                out[dev.key] = f"error: {exc}"
                log(f"{dev.key}: {exc}")
    retag(conn)
    conn.commit()
    conn.close()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--interval", type=float, default=60)
    ap.add_argument("--config")
    a = ap.parse_args(argv)
    cfg = load(a.config)
    while True:
        log(str(once(cfg)))
        if a.once:
            return 0
        time.sleep(a.interval)


if __name__ == "__main__":
    sys.exit(main())
