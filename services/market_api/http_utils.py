"""Shared urllib helpers (SSL CA bundle for macOS / minimal Python installs)."""

from __future__ import annotations

import json
import ssl
import urllib.request
from typing import Any

import certifi


def urlopen_json_value(url: str, *, user_agent: str, timeout: int = 25) -> Any:
    ctx = ssl.create_default_context(cafile=certifi.where())
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:  # noqa: S310
        return json.loads(resp.read().decode())


def urlopen_json(url: str, *, user_agent: str, timeout: int = 25) -> dict:
    v = urlopen_json_value(url, user_agent=user_agent, timeout=timeout)
    return v if isinstance(v, dict) else {}
