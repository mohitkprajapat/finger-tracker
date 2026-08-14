# Finger Tracker

Control your mouse with hand gestures via webcam, using [MediaPipe](https://developers.google.com/mediapipe) hand tracking. No mouse, no touchpad — just your hands.

## How it works

Two-hand control: one hand drives the pointer and scrolling, the other handles clicks and drags, so no single hand has to juggle everything at once.

- **Dominant hand** — moves the cursor (tracks your index fingertip, trackpad-style), scrolls (hold index + middle fingertip together), and pauses tracking (raise your pinky).
- **Non-dominant hand** — click (pinch thumb + index), drag (hold the pinch), right-click (thumb + middle), double-click (thumb + pinky).

Which hand is dominant is configurable. See [gestures.txt](gestures.txt) for the full gesture reference, including timing/debounce details.

## Setup

Requires Python 3.11+ and a webcam.

```bash
uv sync
uv run main.py
```

(Or `pip install -e .` / install the dependencies in [pyproject.toml](pyproject.toml) into your own environment, then `python main.py`.)

## Configuration

All tuning lives in [config.toml](config.toml) — camera index, monitor layout, cursor sensitivity/smoothing, gesture thresholds, scroll speed, etc. The file is optional; anything missing falls back to built-in defaults. It's hand-editable, or can be generated/edited via [config.py](hand_pointer/config.py).

Set `SHOW_WEBCAM_FEED = False` in [main.py](main.py) to hide the debug webcam window.

## Project layout

- [main.py](main.py) — entry point; starts hand tracking and the overlay
- [hand_pointer/tracking.py](hand_pointer/tracking.py) — webcam capture + MediaPipe hand landmark tracking
- [hand_pointer/gestures.py](hand_pointer/gestures.py) — gesture detection logic
- [hand_pointer/action_hand.py](hand_pointer/action_hand.py) — non-dominant hand click/drag actions
- [hand_pointer/dominant_hand.py](hand_pointer/dominant_hand.py) — dominant hand pointer/scroll logic
- [hand_pointer/os_input.py](hand_pointer/os_input.py) — OS-level mouse/scroll input (incl. Windows horizontal scroll fix)
- [hand_pointer/overlay.py](hand_pointer/overlay.py) — on-screen scroll indicator overlay
- [hand_pointer/state.py](hand_pointer/state.py) — shared state between tracking and overlay threads
- [hand_pointer/config.py](hand_pointer/config.py) — config.toml loading
