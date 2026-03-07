"""
Camera capture and color extraction. Uses picamera2 on Raspberry Pi.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from .region import TVRegion

if TYPE_CHECKING:
    import numpy as np


def _ensure_numpy() -> "np":
    import numpy as np
    return np


def _open_camera():
    try:
        from picamera2 import Picamera2
    except ImportError as e:
        msg = str(e).lower()
        if "libcamera" in msg:
            raise RuntimeError(
                "picamera2 needs the system libcamera stack, which isn't visible inside a normal venv. "
                "On Raspberry Pi: recreate the venv with system site-packages, then use system picamera2:\n"
                "  deactivate\n"
                "  uv venv --system-site-packages\n"
                "  uv sync\n"
                "  sudo apt install -y python3-picamera2\n"
                "Then run hyperlg again (do not uv pip install picamera2)."
            ) from e
        raise RuntimeError(
            "picamera2 is required for capture. On Pi use a venv with --system-site-packages and "
            "sudo apt install -y python3-picamera2 (see README)."
        ) from e
    cam = Picamera2()
    config = cam.create_preview_configuration(main={"format": "RGB888"})
    cam.configure(config)
    return cam


def capture_frame() -> "np.ndarray":
    """
    Capture one frame from the camera as RGB numpy array (height, width, 3), uint8.
    Opens and closes the camera (use session API for a long-running loop like sync).
    """
    cam = _open_camera()
    cam.start()
    try:
        arr = cam.capture_array()
    finally:
        cam.stop()
    np = _ensure_numpy()
    if arr.ndim == 2:
        arr = np.stack([arr, arr, arr], axis=-1)
    return arr


def open_camera_session():
    """
    Open and start the camera; keep it open for repeated capture_frame_from_session() calls.
    Call close_camera_session() when done. Use this for sync to avoid "device busy" errors.
    """
    cam = _open_camera()
    cam.start()
    return cam


def capture_frame_from_session(cam) -> "np.ndarray":
    """Capture one frame from an already-started camera (from open_camera_session())."""
    arr = cam.capture_array()
    np = _ensure_numpy()
    if arr.ndim == 2:
        arr = np.stack([arr, arr, arr], axis=-1)
    return arr


def close_camera_session(cam) -> None:
    """Stop the camera opened with open_camera_session()."""
    cam.stop()


def crop_frame_to_region(frame: "np.ndarray", region: TVRegion) -> "np.ndarray":
    """Crop frame to the TV rectangle. frame: (H, W, 3). Returns cropped (h, w, 3)."""
    h, w = frame.shape[0], frame.shape[1]
    y1, y2, x1, x2 = region.to_pixel_crop(h, w)
    return frame[y1:y2, x1:x2].copy()


def get_dominant_color(frame: "np.ndarray") -> tuple[int, int, int]:
    """
    Compute dominant RGB (0–255) from a frame (H, W, 3) by median per channel.
    Median is more robust to UI elements than mean.
    """
    np = _ensure_numpy()
    if frame.size == 0:
        return 0, 0, 0
    r = int(np.median(frame[:, :, 0]))
    g = int(np.median(frame[:, :, 1]))
    b = int(np.median(frame[:, :, 2]))
    return max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))
