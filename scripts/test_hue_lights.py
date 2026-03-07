from __future__ import annotations

import asyncio
import os

from dotenv import load_dotenv
from rich import print

from hyperlg.discovery.hue import fetch_lights


async def main() -> None:
    load_dotenv()

    bridge_ip = os.getenv("HUE_BRIDGE_IP")
    app_key = os.getenv("HUE_APP_KEY")

    if not bridge_ip:
        print("[bold red]Missing HUE_BRIDGE_IP in .env[/bold red]")
        raise SystemExit(1)

    if not app_key:
        print("[bold red]Missing HUE_APP_KEY in .env[/bold red]")
        raise SystemExit(1)

    print(f"[cyan]Connecting to Hue bridge at {bridge_ip}...[/cyan]")
    lights = await fetch_lights(bridge_ip=bridge_ip, app_key=app_key)

    if not lights:
        print("[yellow]No Hue lights found.[/yellow]")
        return

    print(f"[bold green]Found {len(lights)} Hue light(s):[/bold green]")
    for i, light in enumerate(lights, start=1):
        metadata = light.get("metadata", {})
        print(
            f"{i}. "
            f"name={metadata.get('name')} "
            f"id={light.get('id')} "
            f"type={light.get('type')}"
        )


if __name__ == "__main__":
    asyncio.run(main())
