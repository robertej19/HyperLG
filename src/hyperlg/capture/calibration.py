"""
One-time TV region calibration for wide-angle camera. Saves snapshot and TV region config.
"""
from __future__ import annotations

from pathlib import Path

from .camera import capture_frame
from .region import TVRegion, save_tv_region as _save_region


CALIBRATION_SNAPSHOT_NAME = "calibration_snapshot.jpg"
TV_REGION_CONFIG_NAME = "tv_region.json"


def capture_calibration_snapshot(output_path: Path | None = None) -> Path:
    """
    Capture one frame and save it as a JPEG so you can decide the TV crop.
    Returns the path to the saved image. Run from project root (or pass output_path).
    """
    path = output_path or Path.cwd() / CALIBRATION_SNAPSHOT_NAME
    frame = capture_frame()
    try:
        from PIL import Image
    except ImportError:
        raise RuntimeError("Pillow is required for calibration: pip install Pillow") from None
    img = Image.fromarray(frame)
    img.save(path, quality=85)
    return path


def save_tv_region(
    left: float,
    top: float,
    right: float,
    bottom: float,
    config_path: Path | None = None,
) -> Path:
    """
    Save the TV region from normalized coordinates (0–1).
    Call this after inspecting calibration_snapshot.jpg.
    """
    region = TVRegion(left=left, top=top, right=right, bottom=bottom)
    return _save_region(region, config_path)
