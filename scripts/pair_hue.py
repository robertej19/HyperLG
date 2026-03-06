from __future__ import annotations

import argparse
import asyncio

from rich import print

from hyperlg.discovery.hue import register_app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ip", required=True, help="Hue bridge IP address")
    parser.add_argument("--app-name", default="hyperlg")
    parser.add_argument("--device-name", default="raspberrypi")
    return parser.parse_args()


async def main() -> None:
    args = parse_args()

    print("[yellow]Press the physical button on the Hue bridge, then press Enter here.[/yellow]")
    input()

    username = await register_app(
        bridge_ip=args.ip,
        app_name=args.app_name,
        device_name=args.device_name,
    )

    print("[green]Hue registration successful.[/green]")
    print(f"[bold cyan]HUE_APP_KEY={username}[/bold cyan]")


if __name__ == "__main__":
    asyncio.run(main())
