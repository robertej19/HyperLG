from __future__ import annotations

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from rich import print

from hyperlg.discovery.hue import fetch_entertainment_areas


ENV_PATH = Path(".env")
TARGET_NAME = "TVZ"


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
    load_dotenv()

    bridge_ip = os.getenv("HUE_BRIDGE_IP")
    app_key = os.getenv("HUE_APP_KEY")

    if not bridge_ip or not app_key:
        print("[red]Missing HUE_BRIDGE_IP or HUE_APP_KEY in .env[/red]")
        raise SystemExit(1)

    print("[cyan]Fetching Hue entertainment areas...[/cyan]")

    areas = await fetch_entertainment_areas(
        bridge_ip=bridge_ip,
        app_key=app_key,
    )

    if not areas:
        print("[red]No entertainment areas found.[/red]")
        raise SystemExit(1)

    target = None

    for area in areas:
        metadata = area.get("metadata", {})
        name = metadata.get("name")

        if name == TARGET_NAME:
            target = area
            break

    if target is None:
        print(f"[red]No entertainment area named '{TARGET_NAME}' found.[/red]")
        print("Available areas:")

        for area in areas:
            metadata = area.get("metadata", {})
            print(" -", metadata.get("name"))

        raise SystemExit(1)

    area_id = target["id"]

    print("[green]Found entertainment area 'TVZ'[/green]")
    print("id =", area_id)

    upsert_env_var(ENV_PATH, "HUE_ENTERTAINMENT_ID", area_id)

    print("\n[bold green]Saved to .env[/bold green]")
    print(f"HUE_ENTERTAINMENT_ID={area_id}")


if __name__ == "__main__":
    asyncio.run(main())
