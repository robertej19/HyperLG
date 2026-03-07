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

## Next checkpoints (planned)

- **Checkpoint 2:** Camera capture + dominant/edge color extraction (test on Pi).
- **Checkpoint 3:** Hue Entertainment streaming (start/stop + send colors).
- **Checkpoint 4:** Main sync loop (camera → colors → Hue; optional Twinkly later).

## `.env` reference

| Variable | Purpose |
|----------|---------|
| `HUE_BRIDGE_IP` | Hue bridge IP (from discovery or router). |
| `HUE_APP_KEY` | App key from pairing/bootstrap. |
| `HUE_CLIENT_KEY` | Client key for Entertainment DTLS (from bootstrap only). |
| `HUE_ENTERTAINMENT_ID` | UUID of the entertainment area to use (e.g. TVZ). |
| `TWINKLY_IP` | Twinkly device IP (for later). |
| `LOG_LEVEL` | Optional; e.g. `INFO`. |
