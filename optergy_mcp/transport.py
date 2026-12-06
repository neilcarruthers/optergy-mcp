"""Shared HTTP client: TLS options and Cloudflare Access headers."""

from __future__ import annotations

import httpx

from .config import Device


class OptergyError(Exception):
    """A device answered with an error, or could not be reached."""


def client(dev: Device, **kw) -> httpx.Client:
    if not dev.base_url:
        raise OptergyError(f"{dev.key}: no base_url configured")
    headers = {"User-Agent": "optergy-mcp", **dev.cf_headers(), **kw.pop("headers", {})}
    return httpx.Client(base_url=dev.base_url, verify=dev.verify_tls, timeout=dev.timeout_s,
                        headers=headers, follow_redirects=False, **kw)


def check(resp: httpx.Response, what: str) -> httpx.Response:
    if resp.status_code in (301, 302, 303, 307, 308):
        loc = resp.headers.get("location", "")
        hint = (" - this looks like a Cloudflare Access login page; add a service token (cf_access) to the device"
                if "cloudflareaccess" in loc or "/cdn-cgi/access" in loc else "")
        raise OptergyError(f"{what}: redirected to {loc}{hint}")
    if resp.status_code >= 400:
        body = resp.text[:300].replace("\n", " ")
        raise OptergyError(f"{what}: HTTP {resp.status_code} {body}")
    return resp
