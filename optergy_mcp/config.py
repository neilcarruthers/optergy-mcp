"""Load and check config.yaml.

A config names one or more *sites*. Each site holds one or more *devices*:
an Optergy head-end (Proton, Enterprise, Axon) and/or field controllers
(P864, P442). Secrets never live in the file: the file names environment
variables and this module reads them at call time.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
HEAD_ENDS = {"proton", "enterprise", "axon"}
CONTROLLERS = {"p864", "p442"}
KINDS = HEAD_ENDS | CONTROLLERS
OBJ_RE = re.compile(r"^(AI|AO|AV|BI|BO|BV)-(\d+)$")
ALLOW_RE = re.compile(r"^(AO|AV|BO|BV|SCH)-(\d+)$")


class ConfigError(Exception):
    pass


def env(name: str | None, what: str) -> str:
    """Read a secret from the environment, with a readable error if missing."""
    if not name:
        raise ConfigError(f"{what}: no environment variable named in config.yaml")
    val = os.environ.get(name)
    if not val:
        raise ConfigError(f"{what}: environment variable {name} is not set")
    return val


@dataclass
class Device:
    site: str
    name: str
    kind: str
    base_url: str | None = None
    verify_tls: bool | str = True
    timeout_s: float = 15.0
    username_env: str | None = None
    password_env: str | None = None
    api_read_env: str | None = None
    api_write_env: str | None = None
    cf_client_id_env: str | None = None
    cf_client_secret_env: str | None = None
    bacnet_address: str | None = None
    bacnet_instance: int | None = None
    raw: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.site}/{self.name}"

    def cf_headers(self) -> dict[str, str]:
        """Cloudflare Access service-token headers, when the site sits behind Access."""
        if not self.cf_client_id_env:
            return {}
        return {
            "CF-Access-Client-Id": env(self.cf_client_id_env, f"{self.key} Cloudflare Access client id"),
            "CF-Access-Client-Secret": env(self.cf_client_secret_env, f"{self.key} Cloudflare Access secret"),
        }


@dataclass
class Site:
    name: str
    title: str
    tz: str
    devices: dict[str, Device]
    write_allowlist: set[str]  # "device:AV-90"
    limits: dict[str, tuple[float, float]] = field(default_factory=dict)  # analog min/max per allowlist entry


@dataclass
class Config:
    path: Path
    data_dir: Path
    min_priority: int  # numerically lowest (= highest) priority a write may use
    confirm_ttl_s: int
    allow_unconfirmed_priority: bool
    p864_rest_release: bool
    asset_dirs: list[Path]
    sites: dict[str, Site]

    def device(self, ref: str) -> Device:
        """Find a device by 'site/device', or by 'device' when only one site has it."""
        if "/" in ref:
            s, d = ref.split("/", 1)
            try:
                return self.sites[s].devices[d]
            except KeyError:
                raise ConfigError(f"no device {ref!r}; known: {', '.join(self.device_keys())}") from None
        hits = [dv for st in self.sites.values() for dv in st.devices.values() if dv.name == ref]
        if len(hits) == 1:
            return hits[0]
        if not hits:
            raise ConfigError(f"no device {ref!r}; known: {', '.join(self.device_keys())}")
        raise ConfigError(f"{ref!r} is on several sites; use site/device")

    def device_keys(self) -> list[str]:
        return [d.key for s in self.sites.values() for d in s.devices.values()]


def _device(site: str, name: str, d: dict) -> Device:
    kind = str(d.get("kind", "")).lower()
    if kind not in KINDS:
        raise ConfigError(f"{site}/{name}: kind must be one of {sorted(KINDS)}")
    cf = d.get("cf_access") or {}
    api = d.get("api") or {}
    bn = d.get("bacnet") or {}
    dev = Device(
        site=site, name=name, kind=kind,
        base_url=(d.get("base_url") or "").rstrip("/") or None,
        verify_tls=d.get("verify_tls", True),
        timeout_s=float(d.get("timeout_s", 15)),
        username_env=d.get("username_env"), password_env=d.get("password_env"),
        api_read_env=api.get("read_password_env"), api_write_env=api.get("write_password_env"),
        cf_client_id_env=cf.get("client_id_env"), cf_client_secret_env=cf.get("client_secret_env"),
        bacnet_address=bn.get("address"),
        bacnet_instance=int(bn["instance"]) if bn.get("instance") is not None else None,
        raw=d,
    )
    if not dev.base_url and not dev.bacnet_address:
        raise ConfigError(f"{dev.key}: give base_url (REST/API) and/or bacnet.address")
    if bool(dev.cf_client_id_env) != bool(dev.cf_client_secret_env):
        raise ConfigError(f"{dev.key}: cf_access needs both client_id_env and client_secret_env")
    if dev.bacnet_instance is not None and not 0 <= dev.bacnet_instance <= 4194302:
        raise ConfigError(f"{dev.key}: bacnet.instance must be 0..4194302")
    return dev


def load(path: str | os.PathLike | None = None) -> Config:
    p = Path(path or os.environ.get("OPTERGY_MCP_CONFIG") or ROOT / "config.yaml")
    if not p.exists():
        raise ConfigError(f"{p} not found - copy config.example.yaml to config.yaml and edit it")
    raw: dict[str, Any] = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    safety = raw.get("safety") or {}
    min_pri = int(safety.get("min_priority", 8))
    if not 1 <= min_pri <= 16:
        raise ConfigError("safety.min_priority must be 1..16")
    if min_pri < 8:
        raise ConfigError("safety.min_priority below 8 would let writes beat operator overrides (P8); refused")
    sites: dict[str, Site] = {}
    for sname, s in (raw.get("sites") or {}).items():
        devs = {dn: _device(sname, dn, d or {}) for dn, d in (s.get("devices") or {}).items()}
        if not devs:
            raise ConfigError(f"site {sname}: no devices")
        allow, limits = set(), {}
        for entry in s.get("write_allowlist") or []:
            ref = entry.get("point") if isinstance(entry, dict) else entry
            dn, _, obj = str(ref).partition(":")
            if dn not in devs or not ALLOW_RE.match(obj):
                raise ConfigError(f"site {sname}: bad write_allowlist entry {entry!r} (use device:AV-90 or device:SCH-1)")
            key = f"{dn}:{obj}"
            allow.add(key)
            if obj.startswith(("AO", "AV")):
                if not isinstance(entry, dict) or entry.get("min") is None or entry.get("max") is None:
                    raise ConfigError(f"site {sname}: analog entry {key} needs min and max "
                                      f"(write it as {{point: {key}, min: .., max: ..}})")
                lo, hi = float(entry["min"]), float(entry["max"])
                if lo > hi:
                    raise ConfigError(f"site {sname}: {key} min is above max")
                limits[key] = (lo, hi)
        sites[sname] = Site(sname, s.get("name", sname), s.get("tz", "UTC"), devs, allow, limits)
    if not sites:
        raise ConfigError("config has no sites")
    data_dir = Path(raw.get("data_dir", "data"))
    if not data_dir.is_absolute():
        data_dir = p.parent / data_dir
    assets = [Path(a).expanduser() for a in raw.get("asset_dirs") or []]
    return Config(
        path=p, data_dir=data_dir, min_priority=min_pri,
        confirm_ttl_s=int(safety.get("confirm_ttl_s", 120)),
        allow_unconfirmed_priority=bool(safety.get("allow_unconfirmed_priority", False)),
        p864_rest_release=bool(safety.get("p864_rest_release", False)),
        asset_dirs=[ROOT / "assets" / "builtin", *assets],
        sites=sites,
    )
