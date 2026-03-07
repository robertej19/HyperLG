from __future__ import annotations

import argparse
import asyncio
import os

from dotenv import load_dotenv
from rich import print

from hyperlg.discovery.hue import fetch_lights, set_light_color


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--r", type=int, required=True)
    parser.add_argument("--g", type=int, required=True)
    parser.add_argument("--b", type=int, required=True)
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="Optional exact Hue light name. If omitted, all lights are updated.",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    load_dotenv()

    bridge_ip = os.getenv("HUE_BRIDGE_IP")
    app_key = os.getenv("HUE_APP_KEY")

    if not bridge_ip:
        print("[bold red]Missing HUE_BRIDGE_IP in .env[/bold red]")
        raise SystemExit(1)

    if not app_key:
        print("[bold red]Missing HUE_APP_KEY in .env[/bold red]")
        raise SystemExit(1)

    lights = await fetch_lights(bridge_ip=bridge_ip, app_key=app_key)

    if not lights:
        print("[bold yellow]No Hue lights found.[/bold yellow]")
        return

    selected_lights = lights
    if args.name is not None:
        selected_lights = [
            light
            for light in lights
            if light.get("metadata", {}).get("name") == args.name
        ]
        if not selected_lights:
            print(f"[bold red]No light found with exact name: {args.name}[/bold red]")
            print("Available lights:")
            for light in lights:
                print(f"  - {light.get('metadata', {}).get('name')}")
            raise SystemExit(1)

    print(
        f"[cyan]Setting {len(selected_lights)} light(s) to "
        f"RGB({args.r}, {args.g}, {args.b})...[/cyan]"
    )

    for light in selected_lights:
        light_id = light["id"]
        light_name = light.get("metadata", {}).get("name")
        await set_light_color(
            bridge_ip=bridge_ip,
            app_key=app_key,
            light_id=light_id,
            r=args.r,
            g=args.g,
            b=args.b,
        )
        print(f"[green]Updated:[/green] {light_name} ({light_id})")

    print("[bold green]Done.[/bold green]")


if __name__ == "__main__":
    asyncio.run(main())
