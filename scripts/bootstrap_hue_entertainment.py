from __future__ import annotations

import asyncio
from pathlib import Path

from rich import print

from hyperlg.discovery.hue import (
    discover_hue_bridges,
    fetch_entertainment_areas,
    register_app_for_entertainment,
)


ENV_PATH = Path(".env")
TARGET_AREA_NAME = "TVZ"


def upsert_env_var(path: Path, key: str, value: str) -> None:
    lines: list[str] = []
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()

    updated = False
    new_lines: list[str] = []

    for line in lines:
        if line.startswith(f"{key}="):
            new_lines.append(f"{key}={value}")
            updated = True
        else:
            new_lines.append(line)

    if not updated:
        new_lines.append(f"{key}={value}")

    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


async def main() -> None:
    print("[bold cyan]HyperLG Hue Entertainment bootstrap[/bold cyan]\n")
    print("Discovering Hue bridges...")

    bridges = await discover_hue_bridges()

    if not bridges:
        print("[bold red]No Hue bridges found.[/bold red]")
        raise SystemExit(1)

    if len(bridges) > 1:
        print("[bold yellow]Multiple Hue bridges found.[/bold yellow]")
        for i, bridge in enumerate(bridges, start=1):
            print(f"  {i}. ip={bridge.ip} id={bridge.bridge_id} name={bridge.name}")
        raise SystemExit(1)

    bridge = bridges[0]
    print(f"[green]Using Hue bridge at {bridge.ip}[/green]\n")

    print("[bold yellow]Human action required:[/bold yellow]")
    print("  1. Go to the Hue bridge.")
    print("  2. Press the physical button on top.")
    print("  3. Return here and press Enter.\n")
    input("Press Enter after pressing the bridge button... ")

    print("\nRegistering HyperLG for Entertainment access...")
    registration = await register_app_for_entertainment(bridge_ip=bridge.ip)

    print("[green]Registration succeeded.[/green]")
    print(f"username/app key: {registration.username}")
    print(f"client key:       {registration.clientkey}\n")

    print(f"Looking for entertainment area named '{TARGET_AREA_NAME}'...")
    areas = await fetch_entertainment_areas(
        bridge_ip=bridge.ip,
        app_key=registration.username,
    )

    target = None
    for area in areas:
        name = area.get("metadata", {}).get("name")
        if name == TARGET_AREA_NAME:
            target = area
            break

    if target is None:
        print(f"[bold red]No entertainment area named '{TARGET_AREA_NAME}' found.[/bold red]")
        print("Available areas:")
        for area in areas:
            print(f"  - {area.get('metadata', {}).get('name')}")
        raise SystemExit(1)

    entertainment_id = target["id"]

    upsert_env_var(ENV_PATH, "HUE_BRIDGE_IP", bridge.ip)
    upsert_env_var(ENV_PATH, "HUE_APP_KEY", registration.username)
    upsert_env_var(ENV_PATH, "HUE_CLIENT_KEY", registration.clientkey)
    upsert_env_var(ENV_PATH, "HUE_ENTERTAINMENT_ID", entertainment_id)

    print("\n[bold green]Saved Hue Entertainment config to .env[/bold green]")
    print(f"HUE_BRIDGE_IP={bridge.ip}")
    print(f"HUE_APP_KEY={registration.username}")
    print(f"HUE_CLIENT_KEY={registration.clientkey}")
    print(f"HUE_ENTERTAINMENT_ID={entertainment_id}")


if __name__ == "__main__":
    asyncio.run(main())
