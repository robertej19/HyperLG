# HyperLG

Ambient lighting controller for **Philips Hue** (and later **Twinkly**) from a Raspberry Pi with a camera pointed at the TV. Designed to work with or alongside HyperHDR-style capture → color → light sync.

## Setup

- **Python:** 3.11+
- **Device:** Raspberry Pi (e.g. Model B) with camera; Hue bridge on the same network.

```bash
# Clone and install (use uv or pip)
cd HyperLG
uv sync   # or: pip install -e .
```

## Checkpoint 1: Hue discovery and CLI

This checkpoint lets you verify the Pi can see your Hue bridge and list entertainment areas. No camera or sync loop yet.

### 1. Discover the bridge

```bash
uv run hyperlg hue-discover
# or, if installed: hyperlg hue-discover
```

If you see a table with your bridge IP, note it. (If you get `429 Too Many Requests`, the Hue discovery service is rate-limiting; wait a minute or use the bridge IP you already know.)

### 2. Create `.env` (Hue app key + entertainment)

Either:

- **Option A — Entertainment (recommended for future sync):**  
  Run the bootstrap script (press the physical button on the Hue bridge when prompted):

  ```bash
  uv run python scripts/bootstrap_hue_entertainment.py
  ```

  This writes `HUE_BRIDGE_IP`, `HUE_APP_KEY`, `HUE_CLIENT_KEY`, and `HUE_ENTERTAINMENT_ID` to `.env`.

- **Option B — REST only:**  
  Use `scripts/pair_hue.py` with your bridge IP to get an app key, then set `HUE_BRIDGE_IP` and `HUE_APP_KEY` in `.env` manually.

### 3. List entertainment areas and test lights

```bash
uv run hyperlg hue-areas
uv run hyperlg hue-set-color --r 255 --g 0 --b 0   # set all lights red
uv run hyperlg hue-set-color --r 0 --g 100 --b 200 --name "Left Lamp"  # one light by name
```

### Scripts (unchanged)

- `scripts/bootstrap_hue_entertainment.py` — Discover bridge, register for entertainment, find area "TVZ", write `.env`.
- `scripts/pair_hue.py` — Register app with bridge (REST key only): `--ip <bridge_ip>`.
- `scripts/test_hue_discovery.py` — Discovery test.
- `scripts/test_hue_entertainment_areas.py` — List entertainment areas.
- `scripts/test_hue_set_color.py` — Set lights by RGB (alternative to `hyperlg hue-set-color`).

**Zone used for color sync:** the **TVZ** entertainment configuration (7 lights, 13 channels, with locations). Set `HUE_ENTERTAINMENT_ID` in `.env` to its id, e.g. `ff9d04fd-8192-4656-ab10-211c498d4799` (bootstrap writes this when you choose TVZ).

## Checkpoint 2: Camera + TV region + dominant color

The camera is **wide-angle**, so the frame includes more than the TV. We define the **TV region once** (static camera); if the camera is bumped, re-run calibration.

**On the Pi** (camera attached). The camera stack (`picamera2` + `libcamera`) is provided by the **system**, not PyPI. So you must use a venv that can see system packages:

1. Install the system camera stack:
   ```bash
   sudo apt install -y python3-picamera2
   ```
2. Create (or recreate) the venv **with system site-packages** so it can see that stack:
   ```bash
   deactivate
   rm -rf .venv
   uv venv --system-site-packages
   uv sync
   ```
   (The project pins `numpy<2` so the venv’s numpy matches the system `simplejpeg` used by picamera2.)

3. Do **not** run `uv pip install picamera2` — the venv will use the system `picamera2` and `libcamera`.

If you already have a normal venv and get `ModuleNotFoundError: No module named 'libcamera'`, recreate the venv with the steps above.

### 1. Capture a calibration snapshot

```bash
uv run hyperlg calibrate-tv snapshot
```

This saves `calibration_snapshot.jpg` in the project directory. Open it (on the Pi or copy to another machine) and note roughly where the TV sits in the frame.

### 2. Set the TV region (normalized 0–1)

Coordinates are fractions of the frame: **left**, **top**, **right**, **bottom** (0 = left/top edge, 1 = right/bottom edge). Example: if the TV fills the center 20–80% horizontally and 15–70% vertically:

```bash
uv run hyperlg calibrate-tv set --left 0.2 --top 0.15 --right 0.8 --bottom 0.7
```

This writes `tv_region.json`. You only need to re-run if the camera moves.

### 3. Test capture and dominant color

```bash
uv run hyperlg capture-test
```

Prints the dominant RGB from the cropped TV area. Optionally save the cropped image to verify the region:

```bash
uv run hyperlg capture-test --save-crop tv_crop.jpg
```

## REST sync (camera → lights)

With the TV region calibrated and `.env` set (including `HUE_ENTERTAINMENT_ID`), run the sync loop on the Pi:

```bash
hyperlg sync
```

This captures frames at the configured rate, crops to the TV region, computes the dominant color, and updates all lights in the entertainment area in parallel. Press **Ctrl+C** to stop.

- **`--fps`** — Updates per second (default: 5). Example: `hyperlg sync --fps 8`.

Latency is typically a few hundred ms (capture + network + light ramp). For lower latency later, a DTLS entertainment stream can be added.

## Next (optional)

- **DTLS entertainment streaming** — Lower latency sync via the Hue Entertainment protocol.
- **Twinkly** — Add Twinkly lights to the same sync.

## `.env` reference

| Variable | Purpose |
|----------|---------|
| `HUE_BRIDGE_IP` | Hue bridge IP (from discovery or router). |
| `HUE_APP_KEY` | App key from pairing/bootstrap. |
| `HUE_CLIENT_KEY` | Client key for Entertainment DTLS (from bootstrap only). |
| `HUE_ENTERTAINMENT_ID` | UUID of the entertainment area to use (e.g. TVZ). |
| `TWINKLY_IP` | Twinkly device IP (for later). |
| `LOG_LEVEL` | Optional; e.g. `INFO`. |
