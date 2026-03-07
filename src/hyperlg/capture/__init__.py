"""
Camera capture and TV-region color extraction for ambient sync.
"""
from .camera import (
    TVRegion,
    capture_frame,
    capture_frame_from_session,
    close_camera_session,
    crop_frame_to_region,
    get_dominant_color,
    open_camera_session,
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
    "capture_frame_from_session",
    "close_camera_session",
    "crop_frame_to_region",
    "get_dominant_color",
    "load_tv_region",
    "open_camera_session",
    "CALIBRATION_SNAPSHOT_NAME",
    "TV_REGION_CONFIG_NAME",
    "capture_calibration_snapshot",
    "save_tv_region",
]
