from __future__ import annotations

import asyncio

from rich import print

from hyperlg.discovery.hue import discover_hue_bridges, fetch_bridge_config


async def main() -> None:
    print("[cyan]Discovering Hue bridges...[/cyan]")
    bridges = await discover_hue_bridges()

    if not bridges:
        print("[red]No Hue bridges found.[/red]")
        return

    print(f"[green]Found {len(bridges)} Hue bridge(s):[/green]")
    for i, bridge in enumerate(bridges, start=1):
        print(
            f"{i}. "
            f"ip={bridge.ip} "
            f"id={bridge.bridge_id} "
            f"name={bridge.name}"
        )

    first_bridge = bridges[0]
    print(f"\n[cyan]Fetching config from {first_bridge.ip}...[/cyan]")
    config = await fetch_bridge_config(first_bridge.ip)

    print("[green]Bridge config response:[/green]")
    for key in ["name", "mac", "bridgeid", "modelid", "apiversion", "swversion"]:
        if key in config:
            print(f"  {key}: {config[key]}")


if __name__ == "__main__":
    asyncio.run(main())
