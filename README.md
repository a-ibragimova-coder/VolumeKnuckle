# VolumeKnuckle (day03_starter.py)

A webcam-based volume control app that uses MediaPipe hand tracking and Windows audio API (pycaw).

## Features

- Detects a fully closed fist (both hands support via handedness).
- Maps vertical fist position to system volume level.
- Dead zones at screen top/bottom to prevent accidental changes.
- Current volume percentage shown on screen.

## Requirements

- Python 3.10+
- Windows (pycaw works on Windows audio stack)
- Webcam

## Install dependencies

```bash
cd C:\Users\Asemay\Desktop\VolumeKnuckle
python -m pip install -r requirements.txt
```

## Run

```bash
python day03_starter.py
```

Press `q` to exit.

## How it works

- Reads webcam frames via OpenCV.
- Uses MediaPipe Hands (1 hand max) to extract 21 landmarks.
- `is_fist()` checks that thumb + fingers are fully curled.
- Volume is set through `pycaw` (uses `devices.EndpointVolume`).

## Tuning

- Adjust dead-zone in script:
  - `dead_zone_percent = 10` (10% top/bottom, change as needed)
- Eye detection not used in this script; this is hand-only.

## Troubleshooting

- `ModuleNotFoundError: comtypes` -> `pip install comtypes`
- If no webcam, ensure it is not blocked by another app and try index 1 in `VideoCapture(1)`.
- For noisy detection, enforce a tighter fist in `is_fist()` conditions.
