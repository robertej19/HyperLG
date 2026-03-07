"""
HyperLG CLI — discovery, entertainment areas, and manual color test.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich import print
from rich.console import Console
from rich.table import Table

from hyperlg import __version__
from hyperlg.discovery.hue import (
    discover_hue_bridges,
    fetch_entertainment_areas,
    fetch_entertainment_light_ids,
    fetch_lights,
    set_light_color,
    summarize_entertainment_area,
)


def _load_env() -> None:
    load_dotenv(Path.cwd() / ".env")


def _require_hue_env() -> tuple[str, str]:
    _load_env()
    bridge_ip = os.getenv("HUE_BRIDGE_IP")
    app_key = os.getenv("HUE_APP_KEY")
    if not bridge_ip:
        print("[bold red]Missing HUE_BRIDGE_IP in .env[/bold red]")
        sys.exit(1)
    if not app_key:
        print("[bold red]Missing HUE_APP_KEY in .env[/bold red]")
        sys.exit(1)
    return bridge_ip, app_key


def _require_sync_env() -> tuple[str, str, str]:
    """Return (bridge_ip, app_key, entertainment_id) for sync. Exits if env incomplete."""
    _load_env()
    bridge_ip = os.getenv("HUE_BRIDGE_IP")
    app_key = os.getenv("HUE_APP_KEY")
    entertainment_id = os.getenv("HUE_ENTERTAINMENT_ID")
    if not bridge_ip:
        print("[bold red]Missing HUE_BRIDGE_IP in .env[/bold red]")
        sys.exit(1)
    if not app_key:
        print("[bold red]Missing HUE_APP_KEY in .env[/bold red]")
        sys.exit(1)
    if not entertainment_id:
        print("[bold red]Missing HUE_ENTERTAINMENT_ID in .env[/bold red]")
        sys.exit(1)
    return bridge_ip, app_key, entertainment_id


async def cmd_hue_discover(_: argparse.Namespace) -> None:
    """Discover Hue bridges on the network."""
    print("[bold cyan]Discovering Hue bridges...[/bold cyan]\n")
    bridges = await discover_hue_bridges()
    if not bridges:
        print("[yellow]No Hue bridges found.[/yellow]")
        return
    table = Table(title="Hue bridges")
    table.add_column("IP", style="cyan")
    table.add_column("Bridge ID", style="dim")
    table.add_column("Name", style="green")
    for b in bridges:
        table.add_row(b.ip, b.bridge_id or "—", b.name or "—")
    Console().print(table)
    print("\n[dim]Add HUE_BRIDGE_IP and HUE_APP_KEY to .env (use scripts/pair_hue.py or bootstrap_hue_entertainment.py).[/dim]")


async def cmd_hue_areas(_: argparse.Namespace) -> None:
    """List Hue entertainment areas (requires .env)."""
    bridge_ip, app_key = _require_hue_env()
    print(f"[cyan]Fetching entertainment areas from {bridge_ip}...[/cyan]\n")
    areas = await fetch_entertainment_areas(bridge_ip=bridge_ip, app_key=app_key)
    if not areas:
        print("[yellow]No entertainment areas found. Create one in the Hue app.[/yellow]")
        return
    for area in areas:
        info = summarize_entertainment_area(area)
        print("[bold green]" + str(info.get("name", "?")) + "[/bold green]")
        for k, v in info.items():
            if k != "name":
                print(f"  [dim]{k}:[/dim] {v}")
        print()


async def cmd_hue_set_color(args: argparse.Namespace) -> None:
    """Set all (or one) Hue light(s) to an RGB color (requires .env)."""
    bridge_ip, app_key = _require_hue_env()
    lights = await fetch_lights(bridge_ip=bridge_ip, app_key=app_key)
    if not lights:
        print("[yellow]No Hue lights found.[/yellow]")
        return
    if args.name:
        lights = [l for l in lights if l.get("metadata", {}).get("name") == args.name]
        if not lights:
            print(f"[red]No light named '{args.name}'.[/red]")
            sys.exit(1)
    r, g, b = args.r, args.g, args.b
    print(f"[cyan]Setting {len(lights)} light(s) to RGB({r}, {g}, {b})...[/cyan]")
    for light in lights:
        await set_light_color(
            bridge_ip=bridge_ip,
            app_key=app_key,
            light_id=light["id"],
            r=r, g=g, b=b,
        )
        print(f"  [green]✓[/green] {light.get('metadata', {}).get('name', light['id'])}")
    print("[bold green]Done.[/bold green]")


async def cmd_sync(args: argparse.Namespace) -> None:
    """REST sync loop: capture TV crop → dominant color → set all lights in entertainment area."""
    from hyperlg.capture import (
        close_camera_session,
        capture_frame_from_session,
        crop_frame_to_region,
        get_dominant_color,
        load_tv_region,
        open_camera_session,
    )

    bridge_ip, app_key, entertainment_id = _require_sync_env()

    print("[cyan]Resolving entertainment area lights...[/cyan]")
    light_ids = await fetch_entertainment_light_ids(
        bridge_ip=bridge_ip,
        app_key=app_key,
        entertainment_id=entertainment_id,
    )
    if not light_ids:
        print("[bold red]No lights in that entertainment area.[/bold red]")
        sys.exit(1)
    print(f"[green]Using {len(light_ids)} light(s)[/green]")

    region = load_tv_region()
    if region is None:
        print("[yellow]No tv_region.json — using full frame.[/yellow]")

    fps = getattr(args, "fps", 5) or 5
    interval = 1.0 / fps

    print("[cyan]Opening camera (one session for whole sync)...[/cyan]")
    cam = open_camera_session()
    try:
        print(f"[cyan]Sync running at {fps} Hz (Ctrl+C to stop)[/cyan]\n")
        while True:
            frame = capture_frame_from_session(cam)
            if region is not None:
                frame = crop_frame_to_region(frame, region)
            r, g, b = get_dominant_color(frame)
            await asyncio.gather(
                *[
                    set_light_color(
                        bridge_ip=bridge_ip,
                        app_key=app_key,
                        light_id=lid,
                        r=r,
                        g=g,
                        b=b,
                    )
                    for lid in light_ids
                ]
            )
            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        pass
    except KeyboardInterrupt:
        pass
    finally:
        close_camera_session(cam)
    print("\n[dim]Sync stopped.[/dim]")


def cmd_calibrate_tv_snapshot(_: argparse.Namespace) -> None:
    """Capture a snapshot so you can define the TV region (run on Pi)."""
    from hyperlg.capture import capture_calibration_snapshot, CALIBRATION_SNAPSHOT_NAME
    print("[bold cyan]Capturing calibration snapshot...[/bold cyan]")
    path = capture_calibration_snapshot()
    print(f"[green]Saved:[/green] {path}")
    print("\n[dim]Next: open this image and decide the TV rectangle (normalized 0–1).[/dim]")
    print("[dim]Then run:[/dim]")
    print("  [cyan]hyperlg calibrate-tv set --left L --top T --right R --bottom B[/cyan]")
    print("[dim]Example (TV in center 20–80% horizontal, 15–70% vertical):[/dim]")
    print("  [cyan]hyperlg calibrate-tv set --left 0.2 --top 0.15 --right 0.8 --bottom 0.7[/cyan]")


def cmd_calibrate_tv_set(args: argparse.Namespace) -> None:
    """Save TV region from normalized coords (after inspecting calibration_snapshot.jpg)."""
    from hyperlg.capture import save_tv_region, TV_REGION_CONFIG_NAME
    path = save_tv_region(
        left=args.left,
        top=args.top,
        right=args.right,
        bottom=args.bottom,
    )
    print(f"[green]Saved TV region to[/green] {path}")
    print(f"[dim]Region: left={args.left} top={args.top} right={args.right} bottom={args.bottom}[/dim]")


def cmd_capture_test(args: argparse.Namespace) -> None:
    """Capture once, crop to TV region, print dominant RGB. Use to verify camera + calibration."""
    from pathlib import Path
    from hyperlg.capture import (
        capture_frame,
        load_tv_region,
        crop_frame_to_region,
        get_dominant_color,
    )
    print("[bold cyan]Capturing frame...[/bold cyan]")
    frame = capture_frame()
    region = load_tv_region()
    if region is None:
        print("[yellow]No tv_region.json found. Run calibrate-tv snapshot then calibrate-tv set.[/yellow]")
        print("[dim]Using full frame for this run.[/dim]")
        tv_frame = frame
    else:
        tv_frame = crop_frame_to_region(frame, region)
    r, g, b = get_dominant_color(tv_frame)
    print(f"[bold green]Dominant RGB:[/bold green] ({r}, {g}, {b})")
    if args.save_crop:
        out = Path(args.save_crop)
        try:
            from PIL import Image
            Image.fromarray(tv_frame).save(out, quality=90)
            print(f"[dim]Cropped TV region saved to {out}[/dim]")
        except Exception as e:
            print(f"[red]Could not save crop: {e}[/red]")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="hyperlg",
        description="HyperLG — ambient lighting for Hue (and later Twinkly) from Pi camera.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", help="Commands")

    # hue discover
    sub.add_parser("hue-discover", help="Discover Hue bridges on the network")

    # hue areas
    sub.add_parser("hue-areas", help="List Hue entertainment areas (needs .env)")

    # hue set-color
    p_set = sub.add_parser("hue-set-color", help="Set light(s) to RGB (needs .env)")
    p_set.add_argument("--r", type=int, required=True, help="Red 0–255")
    p_set.add_argument("--g", type=int, required=True, help="Green 0–255")
    p_set.add_argument("--b", type=int, required=True, help="Blue 0–255")
    p_set.add_argument("--name", type=str, default=None, help="Optional: exact light name (default: all lights)")

    # calibrate-tv (sub-subparsers)
    p_cal = sub.add_parser("calibrate-tv", help="Define TV region for wide-angle camera (one-time)")
    cal_sub = p_cal.add_subparsers(dest="cal_subcommand", required=True)
    cal_sub.add_parser("snapshot", help="Capture calibration_snapshot.jpg")
    p_set_region = cal_sub.add_parser("set", help="Save TV region (normalized 0–1)")
    p_set_region.add_argument("--left", type=float, required=True)
    p_set_region.add_argument("--top", type=float, required=True)
    p_set_region.add_argument("--right", type=float, required=True)
    p_set_region.add_argument("--bottom", type=float, required=True)

    # capture-test
    p_cap = sub.add_parser("capture-test", help="Capture once, crop to TV, print dominant RGB")
    p_cap.add_argument("--save-crop", type=str, default=None, help="Optional: save cropped TV image to path")

    # sync (REST loop)
    p_sync = sub.add_parser("sync", help="Run REST sync: camera → TV crop → dominant color → Hue lights")
    p_sync.add_argument("--fps", type=float, default=5.0, help="Updates per second (default: 5)")

    return parser.parse_args()


async def _main_async() -> None:
    args = _parse_args()
    if not args.command:
        # No subcommand: show help and suggest first steps
        print("[bold]HyperLG[/bold] — Pi camera → Hue (and later Twinkly) ambient sync\n")
        print("Commands:")
        print("  [cyan]hyperlg hue-discover[/cyan]   Find your Hue bridge (no .env needed)")
        print("  [cyan]hyperlg hue-areas[/cyan]     List entertainment areas (needs HUE_* in .env)")
        print("  [cyan]hyperlg hue-set-color --r 255 --g 0 --b 0[/cyan]   Test: set lights to red")
        print("  [cyan]hyperlg sync[/cyan]   Run REST sync (camera → lights)\n")
        print("First time: run [bold]hyperlg hue-discover[/bold], then use scripts/bootstrap_hue_entertainment.py to create .env.")
        return

    # Sync handlers (capture runs in main thread)
    sync_handlers = {
        "calibrate-tv": None,  # handled by cal_subcommand
        "capture-test": cmd_capture_test,
    }
    if args.command == "calibrate-tv":
        if args.cal_subcommand == "snapshot":
            cmd_calibrate_tv_snapshot(args)
        elif args.cal_subcommand == "set":
            cmd_calibrate_tv_set(args)
        return
    if args.command in sync_handlers and sync_handlers[args.command] is not None:
        sync_handlers[args.command](args)
        return

    async_handlers = {
        "hue-discover": cmd_hue_discover,
        "hue-areas": cmd_hue_areas,
        "hue-set-color": cmd_hue_set_color,
        "sync": cmd_sync,
    }
    handler = async_handlers.get(args.command)
    if handler:
        await handler(args)
    else:
        print(f"[red]Unknown command: {args.command}[/red]")
        sys.exit(1)


def main() -> None:
    asyncio.run(_main_async())


if __name__ == "__main__":
    main()
