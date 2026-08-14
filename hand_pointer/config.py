import tomllib
import ctypes
from pathlib import Path

from screeninfo import get_monitors

try:
    ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
except (AttributeError, OSError):
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.toml"


def _load_config():
    if not CONFIG_PATH.exists():
        return {}
    try:
        with open(CONFIG_PATH, "rb") as f:
            return tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as e:
        print(f"Warning: couldn't read {CONFIG_PATH.name} ({e}); using built-in defaults.")
        return {}


_config = _load_config()


def _cfg(section, key, default):
    return _config.get(section, {}).get(key, default)


_monitor_override = _cfg("monitors", "override", None)
if _monitor_override:
    from screeninfo.common import Monitor
    _monitors = [Monitor(x=m[0], y=m[1], width=m[2], height=m[3]) for m in _monitor_override]
else:
    _monitors = get_monitors()

VIRTUAL_LEFT = min(m.x for m in _monitors)
VIRTUAL_TOP = min(m.y for m in _monitors)
VIRTUAL_RIGHT = max(m.x + m.width for m in _monitors)
VIRTUAL_BOTTOM = max(m.y + m.height for m in _monitors)
SCREEN_W = VIRTUAL_RIGHT - VIRTUAL_LEFT
SCREEN_H = VIRTUAL_BOTTOM - VIRTUAL_TOP

CAM_INDEX = _cfg("camera", "index", 0)
DOT_RADIUS = _cfg("overlay", "dot_radius", 10)

DOMINANT_HAND = str(_cfg("hand", "dominant", "left")).strip().lower()
if DOMINANT_HAND not in ("left", "right"):
    print(f"Warning: [hand].dominant must be \"left\" or \"right\", got {DOMINANT_HAND!r}; using \"left\".")
    DOMINANT_HAND = "left"
NON_DOMINANT_HAND = "right" if DOMINANT_HAND == "left" else "left"
DOMINANT_LABEL = DOMINANT_HAND.capitalize()
NON_DOMINANT_LABEL = NON_DOMINANT_HAND.capitalize()

GAIN = _cfg("movement", "gain", 1.5)
POS_SMOOTHING = _cfg("movement", "smoothing", 0.4)
PINKY_RAISE_MARGIN = _cfg("pinky", "raise_margin", 0.03)
GESTURE_LOG_FILE = _cfg("logging", "gesture_log_file", "gesture_log.txt")
ACTION_LOG_FILE = _cfg("logging", "action_log_file", "action_log.txt")

PINCH_THRESHOLD = _cfg("pinch", "threshold", 0.35)
DRAG_HOLD_SECONDS = _cfg("pinch", "drag_hold_seconds", 0.25)
DRAG_MOVE_PX = _cfg("pinch", "drag_move_px", 15)
PINCH_RELEASE_DEBOUNCE_FRAMES = _cfg("pinch", "release_debounce_frames", 4)

RIGHT_CLICK_THRESHOLD = _cfg("click", "right_click_threshold", 0.35)
DOUBLE_CLICK_TOUCH_THRESHOLD = _cfg("click", "double_click_touch_threshold", 0.35)

PAIR_TOGETHER_THRESHOLD = _cfg("pair", "together_threshold", 0.30)
PAIR_RELEASE_DEBOUNCE_FRAMES = _cfg("pair", "release_debounce_frames", 4)

FIST_CURL_COUNT = _cfg("fist", "curl_count", 4)

SCROLL_DEADZONE = _cfg("scroll", "deadzone", 0.035)
SCROLL_MAX_CLICKS_PER_TICK = _cfg("scroll", "max_clicks_per_tick", 1)
SCROLL_MAX_RATE = _cfg("scroll", "max_rate", 50.0)
SCROLL_INDICATOR_MAX_OFFSET = _cfg("scroll", "indicator_max_offset", 0.25)
SCROLL_INDICATOR_MAX_PX = _cfg("scroll", "indicator_max_px", 150)
SCROLL_HORIZONTAL_INVERT = _cfg("scroll", "horizontal_invert", True)
