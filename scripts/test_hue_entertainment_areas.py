from __future__ import annotations

import asyncio
import os

from dotenv import load_dotenv
from rich import print

from hyperlg.discovery.hue import (
    fetch_entertainment_areas,
    summarize_entertainment_area,
)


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

    print(f"[cyan]Querying entertainment areas from {bridge_ip}...[/cyan]")
    areas = await fetch_entertainment_areas(bridge_ip=bridge_ip, app_key=app_key)

    if not areas:
        print("[bold yellow]No entertainment areas found.[/bold yellow]")
        print("Create one first in the Hue app.")
        return

    print(f"[bold green]Found {len(areas)} entertainment area(s):[/bold green]\n")

    for i, area in enumerate(areas, start=1):
        info = summarize_entertainment_area(area)
        print(f"{i}.")
        for key, value in info.items():
            print(f"   {key}: {value}")
        print("")


if __name__ == "__main__":
    asyncio.run(main())
