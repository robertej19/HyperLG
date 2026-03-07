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


async def fetch_entertainment_areas(
    bridge_ip: str,
    app_key: str,
    timeout_seconds: float = 5.0,
) -> list[dict[str, Any]]:
    """
    Fetch Hue entertainment configurations from the v2 API.
    """
    url = f"https://{bridge_ip}/clip/v2/resource/entertainment_configuration"
    headers = {"hue-application-key": app_key}
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url, headers=headers, ssl=False) as response:
            response.raise_for_status()
            payload: dict[str, Any] = await response.json()

    data = payload.get("data", [])
    if not isinstance(data, list):
        raise RuntimeError(f"Unexpected entertainment payload: {payload!r}")

    return data


def summarize_entertainment_area(area: dict[str, Any]) -> dict[str, Any]:
    """
    Pull out the most useful fields for printing/debugging.
    """
    metadata = area.get("metadata", {})
    channels = area.get("channels", [])
    locations = area.get("locations", {})
    light_services = area.get("light_services", [])

    return {
        "id": area.get("id"),
        "name": metadata.get("name"),
        "type": area.get("type"),
        "channel_count": len(channels) if isinstance(channels, list) else None,
        "light_count": len(light_services) if isinstance(light_services, list) else None,
        "has_locations": bool(locations),
        "status": area.get("status"),
        "active": area.get("active_streamer"),
    }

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


async def fetch_lights(
    bridge_ip: str,
    app_key: str,
    timeout_seconds: float = 5.0,
) -> list[dict[str, Any]]:
    """
    Fetch all Hue lights from the v2 API.
    """
    url = f"https://{bridge_ip}/clip/v2/resource/light"
    headers = {"hue-application-key": app_key}
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url, headers=headers, ssl=False) as response:
            response.raise_for_status()
            payload: dict[str, Any] = await response.json()

    data = payload.get("data", [])
    if not isinstance(data, list):
        raise RuntimeError(f"Unexpected Hue lights payload: {payload!r}")

    return data


async def set_light_color(
    bridge_ip: str,
    app_key: str,
    light_id: str,
    *,
    r: int,
    g: int,
    b: int,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    """
    Set a Hue light to an RGB color using the v2 API.
    """
    x, y = rgb_to_hue_xy(r, g, b)
    brightness = rgb_to_hue_brightness(r, g, b)

    url = f"https://{bridge_ip}/clip/v2/resource/light/{light_id}"
    headers = {"hue-application-key": app_key}
    payload = {
        "on": {"on": True},
        "dimming": {"brightness": brightness},
        "color": {"xy": {"x": x, "y": y}},
    }

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.put(url, headers=headers, json=payload, ssl=False) as response:
            response.raise_for_status()
            return await response.json()


def rgb_to_hue_xy(r: int, g: int, b: int) -> tuple[float, float]:
    """
    Approximate RGB -> CIE 1931 xy conversion.
    Good enough for testing.
    """
    r_f = max(0, min(255, r)) / 255.0
    g_f = max(0, min(255, g)) / 255.0
    b_f = max(0, min(255, b)) / 255.0

    def gamma_correct(c: float) -> float:
        return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92

    r_f = gamma_correct(r_f)
    g_f = gamma_correct(g_f)
    b_f = gamma_correct(b_f)

    x = r_f * 0.664511 + g_f * 0.154324 + b_f * 0.162028
    y = r_f * 0.283881 + g_f * 0.668433 + b_f * 0.047685
    z = r_f * 0.000088 + g_f * 0.072310 + b_f * 0.986039

    total = x + y + z
    if total == 0:
        return 0.3127, 0.3290

    return x / total, y / total


def rgb_to_hue_brightness(r: int, g: int, b: int) -> float:
    """
    Convert RGB max channel to Hue brightness percentage [1, 100].
    """
    max_channel = max(0, min(255, r), min(255, g), min(255, b))
    return max(1.0, (max_channel / 255.0) * 100.0)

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


@dataclass(frozen=True)
class HueRegistration:
    username: str
    clientkey: str


async def discover_hue_bridges(timeout_seconds: float = 5.0) -> list[HueBridge]:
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


async def register_app_for_entertainment(
    bridge_ip: str,
    app_name: str = "hyperlg",
    device_name: str = "raspberrypi",
    timeout_seconds: float = 10.0,
) -> HueRegistration:
    """
    Register a local app with the Hue bridge and request a client key
    for Hue Entertainment DTLS streaming.
    """
    url = f"https://{bridge_ip}/api"
    payload = {
        "devicetype": f"{app_name}#{device_name}",
        "generateclientkey": True,
    }

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload, ssl=False) as response:
            response.raise_for_status()
            data = await response.json()

    if not isinstance(data, list) or not data:
        raise RuntimeError(f"Unexpected Hue registration response: {data!r}")

    first = data[0]

    if "success" in first:
        success = first["success"]
        username = success.get("username")
        clientkey = success.get("clientkey")

        if not username or not clientkey:
            raise RuntimeError(
                "Hue registration succeeded but username/clientkey was missing."
            )

        return HueRegistration(username=username, clientkey=clientkey)

    if "error" in first:
        description = first["error"].get("description", "Unknown Hue error")
        raise RuntimeError(description)

    raise RuntimeError(f"Unexpected Hue registration response: {data!r}")


async def fetch_entertainment_areas(
    bridge_ip: str,
    app_key: str,
    timeout_seconds: float = 5.0,
) -> list[dict[str, Any]]:
    url = f"https://{bridge_ip}/clip/v2/resource/entertainment_configuration"
    headers = {"hue-application-key": app_key}
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url, headers=headers, ssl=False) as response:
            response.raise_for_status()
            payload: dict[str, Any] = await response.json()

    data = payload.get("data", [])
    if not isinstance(data, list):
        raise RuntimeError(f"Unexpected entertainment payload: {payload!r}")

    return data


async def start_entertainment_area(
    bridge_ip: str,
    app_key: str,
    entertainment_id: str,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    """
    Start streaming on an entertainment area.
    """
    url = f"https://{bridge_ip}/clip/v2/resource/entertainment_configuration/{entertainment_id}"
    headers = {"hue-application-key": app_key}
    payload = {"action": "start"}
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.put(url, headers=headers, json=payload, ssl=False) as response:
            response.raise_for_status()
            return await response.json()


async def stop_entertainment_area(
    bridge_ip: str,
    app_key: str,
    entertainment_id: str,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    url = f"https://{bridge_ip}/clip/v2/resource/entertainment_configuration/{entertainment_id}"
    headers = {"hue-application-key": app_key}
    payload = {"action": "stop"}
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.put(url, headers=headers, json=payload, ssl=False) as response:
            response.raise_for_status()
            return await response.json()
