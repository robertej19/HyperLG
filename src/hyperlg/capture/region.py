"""
TV region definition (normalized 0–1) for cropping the wide-angle view to the TV only.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TVRegion:
    """Normalized rectangle (0–1) defining the TV in the camera frame. Static camera = set once."""
    left: float
    top: float
    right: float
    bottom: float

    def __post_init__(self) -> None:
        if not (0 <= self.left < self.right <= 1 and 0 <= self.top < self.bottom <= 1):
            raise ValueError("Region must be 0 <= left < right <= 1 and 0 <= top < bottom <= 1")

    def to_pixel_crop(self, height: int, width: int) -> tuple[int, int, int, int]:
        """Return (y1, y2, x1, x2) for numpy slicing frame[y1:y2, x1:x2]."""
        x1 = int(self.left * width)
        x2 = int(self.right * width)
        y1 = int(self.top * height)
        y2 = int(self.bottom * height)
        return y1, y2, x1, x2


def load_tv_region(config_path: Path | None = None) -> TVRegion | None:
    """
    Load TV region from JSON config. Returns None if file missing or invalid.
    Config format: {"left": 0.2, "top": 0.15, "right": 0.8, "bottom": 0.7}
    """
    path = config_path or Path.cwd() / "tv_region.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    try:
        return TVRegion(
            left=float(data["left"]),
            top=float(data["top"]),
            right=float(data["right"]),
            bottom=float(data["bottom"]),
        )
    except (KeyError, TypeError, ValueError):
        return None


def save_tv_region(
    region: TVRegion,
    config_path: Path | None = None,
) -> Path:
    """Write TV region to JSON. Returns path written."""
    path = config_path or Path.cwd() / "tv_region.json"
    path.write_text(
        json.dumps(
            {
                "left": region.left,
                "top": region.top,
                "right": region.right,
                "bottom": region.bottom,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return path
