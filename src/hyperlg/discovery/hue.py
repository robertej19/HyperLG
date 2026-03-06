from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import aiohttp


DISCOVERY_URL = "https://discovery.meethue.com/"


@dataclass(frozen=True)
class HueBridge:
    ip: str
    bridge_id: str | None = None
    name: str | None = None

    @classmethod
    def from_discovery_payload(cls, payload: dict[str, Any]) -> "HueBridge":
        return cls(
            ip=payload.get("internalipaddress", ""),
            bridge_id=payload.get("id"),
            name=payload.get("name"),
        )


async def discover_hue_bridges(timeout_seconds: float = 5.0) -> list[HueBridge]:
    """
    Discover Hue bridges using the official meethue discovery endpoint.
    """
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(DISCOVERY_URL, ssl=False) as response:
            response.raise_for_status()
            payload = await response.json()

    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected Hue discovery payload: {payload!r}")

    bridges: list[HueBridge] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        bridge = HueBridge.from_discovery_payload(item)
        if bridge.ip:
            bridges.append(bridge)

    return bridges


async def fetch_bridge_config(bridge_ip: str, timeout_seconds: float = 5.0) -> dict[str, Any]:
    """
    Fetch unauthenticated config info from a local Hue bridge.
    Useful for validating connectivity to a discovered bridge.
    """
    url = f"http://{bridge_ip}/api/config"
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url) as response:
            response.raise_for_status()
            payload: dict[str, Any] = await response.json()

    return payload


async def register_app(
    bridge_ip: str,
    app_name: str = "hyperlg",
    device_name: str = "raspberrypi",
    timeout_seconds: float = 10.0,
) -> str:
    """
    Register a local app with the Hue bridge.

    The user must press the physical button on the bridge shortly before
    calling this function.

    Returns the generated app key / username.
    """
    url = f"http://{bridge_ip}/api"
    payload = {
        "devicetype": f"{app_name}#{device_name}",
    }

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload) as response:
            response.raise_for_status()
            data = await response.json()

    if not isinstance(data, list) or not data:
        raise RuntimeError(f"Unexpected Hue registration response: {data!r}")

    first = data[0]

    if "success" in first and "username" in first["success"]:
        return first["success"]["username"]

    if "error" in first:
        description = first["error"].get("description", "Unknown Hue error")
        raise RuntimeError(description)

    raise RuntimeError(f"Unexpected Hue registration response: {data!r}")
