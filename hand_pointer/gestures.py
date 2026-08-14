import math
from datetime import datetime

from .config import (
    ACTION_LOG_FILE,
    DOUBLE_CLICK_TOUCH_THRESHOLD,
    FIST_CURL_COUNT,
    GESTURE_LOG_FILE,
    PAIR_TOGETHER_THRESHOLD,
    PINCH_THRESHOLD,
    PINKY_RAISE_MARGIN,
    RIGHT_CLICK_THRESHOLD,
)


def _timestamp():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def is_pinky_raised(lm):
    return lm[20].y < lm[18].y - PINKY_RAISE_MARGIN


def classify_action_gestures(lm, palm_size):
    gestures = set()

    if dist(lm[4], lm[8]) / palm_size < PINCH_THRESHOLD:
        gestures.add("pinch")
    elif dist(lm[4], lm[12]) / palm_size < RIGHT_CLICK_THRESHOLD:
        gestures.add("right_click")
    elif dist(lm[4], lm[20]) / palm_size < DOUBLE_CLICK_TOUCH_THRESHOLD:
        gestures.add("double_click_touch")

    tip_pip_pairs = [(8, 6), (12, 10), (16, 14), (20, 18)]
    curled = 0
    for tip_idx, pip_idx in tip_pip_pairs:
        if dist(lm[tip_idx], lm[0]) < dist(lm[pip_idx], lm[0]):
            curled += 1
    if curled >= FIST_CURL_COUNT:
        gestures.add("fist")

    return gestures


def classify_pointer_gestures(lm, palm_size):
    gestures = set()

    if dist(lm[8], lm[12]) / palm_size < PAIR_TOGETHER_THRESHOLD:
        gestures.add("pair")

    return gestures


def log_gesture(name):
    line = f"[{_timestamp()}] gesture: {name}"
    try:
        with open(GESTURE_LOG_FILE, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def log_action(name, detail=""):
    suffix = f" {detail}" if detail else ""
    line = f"[{_timestamp()}] action: {name}{suffix}"
    try:
        with open(ACTION_LOG_FILE, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass
