"""
Camera capture and TV-region color extraction for ambient sync.
"""
from .camera import (
    TVRegion,
    capture_frame,
    crop_frame_to_region,
    get_dominant_color,
)
from .region import load_tv_region
from .calibration import (
    CALIBRATION_SNAPSHOT_NAME,
    TV_REGION_CONFIG_NAME,
    capture_calibration_snapshot,
    save_tv_region,
)

__all__ = [
    "TVRegion",
    "capture_frame",
    "crop_frame_to_region",
    "get_dominant_color",
    "load_tv_region",
    "CALIBRATION_SNAPSHOT_NAME",
    "TV_REGION_CONFIG_NAME",
    "capture_calibration_snapshot",
    "save_tv_region",
]
