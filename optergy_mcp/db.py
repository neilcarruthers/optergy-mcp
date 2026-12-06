"""SQLite store: point snapshot, history, trendlog cache, change log, pending writes, active overrides."""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS points (
  device TEXT NOT NULL, obj TEXT NOT NULL, name TEXT, description TEXT, units TEXT,
  value REAL, text_value TEXT, out_of_service INTEGER, source TEXT, updated REAL,
  tags TEXT DEFAULT '[]', equip TEXT,
  PRIMARY KEY (device, obj));
CREATE TABLE IF NOT EXISTS history (
  device TEXT NOT NULL, obj TEXT NOT NULL, ts REAL NOT NULL, value REAL,
  PRIMARY KEY (device, obj, ts));
CREATE TABLE IF NOT EXISTS trendlogs (
  device TEXT NOT NULL, host INTEGER, instance INTEGER, description TEXT,
  logged_host INTEGER, logged_instance TEXT, PRIMARY KEY (device, host, instance));
CREATE TABLE IF NOT EXISTS trend_records (
  device TEXT NOT NULL, host INTEGER, instance INTEGER, time TEXT, value REAL,
  PRIMARY KEY (device, host, instance, time));
CREATE TABLE IF NOT EXISTS changes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, device TEXT, obj TEXT, action TEXT,
  old TEXT, new TEXT, priority INTEGER, via TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS pending (
  token TEXT PRIMARY KEY, created REAL, expires REAL, payload TEXT);
CREATE TABLE IF NOT EXISTS active_overrides (
  device TEXT, obj TEXT, priority INTEGER, value TEXT, ts REAL, via TEXT,
  PRIMARY KEY (device, obj, priority));
CREATE TABLE IF NOT EXISTS heartbeat (device TEXT PRIMARY KEY, ts REAL, ok INTEGER, message TEXT);
"""


def connect(data_dir: Path) -> sqlite3.Connection:
    data_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(data_dir / "optergy.db", timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    return conn


def upsert_point(conn, device: str, obj: str, *, name=None, description=None, units=None, value=None,
                 out_of_service=None, source="rest", keep_history=True) -> None:
    now = time.time()
    num, txt = _split(value)
    conn.execute(
        """INSERT INTO points(device,obj,name,description,units,value,text_value,out_of_service,source,updated)
           VALUES(?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(device,obj) DO UPDATE SET
             name=COALESCE(excluded.name,name), description=COALESCE(excluded.description,description),
             units=COALESCE(excluded.units,units), value=excluded.value, text_value=excluded.text_value,
             out_of_service=excluded.out_of_service, source=excluded.source, updated=excluded.updated""",
        (device, obj, name, description, None if units is None else str(units), num, txt,
         None if out_of_service is None else int(bool(out_of_service)), source, now))
    if keep_history and num is not None:
        conn.execute("INSERT OR IGNORE INTO history VALUES(?,?,?,?)", (device, obj, round(now, 1), num))


def _split(v):
    if v is None:
        return None, None
    if isinstance(v, bool):
        return float(v), None
    if isinstance(v, (int, float)):
        return float(v), None
    s = str(v)
    low = s.lower()
    if low in ("active", "on", "true"):
        return 1.0, s
    if low in ("inactive", "off", "false"):
        return 0.0, s
    try:
        return float(s), None
    except ValueError:
        return None, s


def log_change(conn, device, obj, action, old=None, new=None, priority=None, via=None, note=None) -> int:
    cur = conn.execute("INSERT INTO changes(ts,device,obj,action,old,new,priority,via,note) VALUES(?,?,?,?,?,?,?,?,?)",
                       (time.time(), device, obj, action, _j(old), _j(new), priority, via, note))
    conn.commit()
    return cur.lastrowid


def _j(v):
    return None if v is None else (v if isinstance(v, str) else json.dumps(v, default=str))


def rows(cur) -> list[dict]:
    return [dict(r) for r in cur.fetchall()]
