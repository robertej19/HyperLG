from __future__ import annotations

import asyncio
from pathlib import Path

from rich import print

from hyperlg.discovery.hue import discover_hue_bridges, register_app


ENV_PATH = Path(".env")


def upsert_env_var(path: Path, key: str, value: str) -> None:
    """
    Create or update a KEY=value entry in a .env file.
    """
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
    print("[bold cyan]HyperLG Hue bootstrap[/bold cyan]")
    print("Discovering Hue bridges on your network...\n")

    bridges = await discover_hue_bridges()

    if not bridges:
        print("[bold red]No Hue bridges found.[/bold red]")
        print("Make sure:")
        print("  - the Hue Bridge is powered on")
        print("  - the Pi and bridge are on the same network")
        print("  - your network is allowing local discovery")
        raise SystemExit(1)

    if len(bridges) > 1:
        print("[bold yellow]Multiple Hue bridges found.[/bold yellow]")
        print("For safety, this script only auto-selects when exactly one bridge is present.\n")
        for i, bridge in enumerate(bridges, start=1):
            print(f"  {i}. ip={bridge.ip} id={bridge.bridge_id} name={bridge.name}")
        print("\nPlease temporarily simplify this script or add selection logic.")
        raise SystemExit(1)

    bridge = bridges[0]

    print("[bold green]Found exactly one Hue bridge.[/bold green]")
    print(f"  IP:   {bridge.ip}")
    print(f"  ID:   {bridge.bridge_id}")
    print(f"  Name: {bridge.name}\n")

    print("[bold yellow]Human action required:[/bold yellow]")
    print("  1. Walk to the Hue Bridge.")
    print("  2. Press the physical round button on top.")
    print("  3. Return here and press Enter within a few seconds.\n")
    input("Press Enter after you have pressed the bridge button... ")

    print("\nAttempting to register HyperLG with the Hue Bridge...")

    try:
        app_key = await register_app(
            bridge_ip=bridge.ip,
            app_name="hyperlg",
            device_name="raspberrypi",
        )
    except Exception as exc:
        print(f"[bold red]Hue pairing failed:[/bold red] {exc}")
        print("Usually this means the bridge button was not pressed recently enough.")
        raise SystemExit(1) from exc

    print("[bold green]Hue pairing succeeded.[/bold green]")
    print(f"Generated app key: {app_key}\n")

    upsert_env_var(ENV_PATH, "HUE_BRIDGE_IP", bridge.ip)
    upsert_env_var(ENV_PATH, "HUE_APP_KEY", app_key)

    print(f"[bold green]Saved configuration to {ENV_PATH}[/bold green]")
    print("\nCurrent Hue-related .env values:")
    print(f"  HUE_BRIDGE_IP={bridge.ip}")
    print(f"  HUE_APP_KEY={app_key}")


if __name__ == "__main__":
    asyncio.run(main())
