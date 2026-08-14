import math
import time

import pyautogui

from .config import (
    GAIN,
    PAIR_RELEASE_DEBOUNCE_FRAMES,
    POS_SMOOTHING,
    SCREEN_H,
    SCREEN_W,
    SCROLL_DEADZONE,
    SCROLL_HORIZONTAL_INVERT,
    SCROLL_INDICATOR_MAX_OFFSET,
    SCROLL_MAX_CLICKS_PER_TICK,
    SCROLL_MAX_RATE,
    VIRTUAL_BOTTOM,
    VIRTUAL_LEFT,
    VIRTUAL_RIGHT,
    VIRTUAL_TOP,
)
from .gestures import classify_pointer_gestures, dist, is_pinky_raised, log_action, log_gesture
from .os_input import WHEEL_DELTA, hscroll
from .state import pointer_state


class DominantHandTracker:
    def __init__(self):
        self.current_x = VIRTUAL_LEFT + float(SCREEN_W) / 2
        self.current_y = VIRTUAL_TOP + float(SCREEN_H) / 2

        self.smooth_nx = None
        self.smooth_ny = None
        self.last_nx = None
        self.last_ny = None

        self.pointer_gestures = set()

        self.pair_active = False
        self.pair_missing_frames = 0
        self.pair_anchor_nx = None
        self.pair_anchor_ny = None
        self.scroll_accum_x = 0.0
        self.scroll_accum_y = 0.0
        self.last_scroll_time = None

    def process(self, lm):
        palm_size = dist(lm[0], lm[9]) or 1e-6

        paused = is_pinky_raised(lm)

        current_gestures = classify_pointer_gestures(lm, palm_size) if not paused else set()
        for g in current_gestures - self.pointer_gestures:
            log_gesture(g)
        self.pointer_gestures = current_gestures

        scrolling = self._update_pair_state(current_gestures, paused)
        self._update_cursor_position(lm, paused, scrolling)

        if scrolling:
            self._update_scroll(lm)
        else:
            self._reset_scroll_state()

        pointer_state["visible"] = True
        pointer_state["scrolling"] = scrolling

        if not (paused or scrolling):
            pyautogui.moveTo(int(self.current_x), int(self.current_y))

        return paused

    def on_hand_missing(self):
        if self.pair_active:
            self.pair_missing_frames += 1
            if self.pair_missing_frames >= PAIR_RELEASE_DEBOUNCE_FRAMES:
                self.pair_active = False
                self.pair_missing_frames = 0
                self._reset_scroll_state()

        self.smooth_nx, self.smooth_ny = None, None
        self.last_nx, self.last_ny = None, None
        self.pointer_gestures = set()

        pointer_state["visible"] = False
        pointer_state["scrolling"] = False
        pointer_state["scroll_offset_x"] = 0.0
        pointer_state["scroll_offset_y"] = 0.0
        pointer_state["scroll_axis"] = None

    def _update_pair_state(self, current_gestures, paused):
        pair_now = "pair" in current_gestures
        if pair_now:
            self.pair_missing_frames = 0
            self.pair_active = True
        elif self.pair_active:
            self.pair_missing_frames += 1
            if paused or self.pair_missing_frames >= PAIR_RELEASE_DEBOUNCE_FRAMES:
                self.pair_active = False
                self.pair_missing_frames = 0
        return self.pair_active

    def _update_cursor_position(self, lm, paused, scrolling):
        index_tip = lm[8]

        if self.smooth_nx is None:
            self.smooth_nx, self.smooth_ny = index_tip.x, index_tip.y
        else:
            self.smooth_nx += (index_tip.x - self.smooth_nx) * POS_SMOOTHING
            self.smooth_ny += (index_tip.y - self.smooth_ny) * POS_SMOOTHING

        if paused or scrolling:
            self.last_nx, self.last_ny = None, None
        else:
            if self.last_nx is not None:
                dx = (self.smooth_nx - self.last_nx) * SCREEN_W * GAIN
                dy = (self.smooth_ny - self.last_ny) * SCREEN_H * GAIN
                self.current_x = min(max(self.current_x + dx, VIRTUAL_LEFT), VIRTUAL_RIGHT)
                self.current_y = min(max(self.current_y + dy, VIRTUAL_TOP), VIRTUAL_BOTTOM)
            self.last_nx, self.last_ny = self.smooth_nx, self.smooth_ny

    def _update_scroll(self, lm):
        pair_nx = (lm[8].x + lm[12].x) / 2
        pair_ny = (lm[8].y + lm[12].y) / 2
        now = time.time()
        if self.pair_anchor_ny is None:
            self.pair_anchor_nx = pair_nx
            self.pair_anchor_ny = pair_ny
            self.scroll_accum_x = 0.0
            self.scroll_accum_y = 0.0
            self.last_scroll_time = now
            pointer_state["scroll_anchor_x"] = int(self.current_x)
            pointer_state["scroll_anchor_y"] = int(self.current_y)
            pointer_state["scroll_offset_x"] = 0.0
            pointer_state["scroll_offset_y"] = 0.0
            return

        offset_x = pair_nx - self.pair_anchor_nx
        offset_y = pair_ny - self.pair_anchor_ny
        pointer_state["scroll_offset_x"] = offset_x
        pointer_state["scroll_offset_y"] = offset_y
        dt = now - self.last_scroll_time
        self.last_scroll_time = now

        horizontal = abs(offset_x) >= abs(offset_y)
        pointer_state["scroll_axis"] = "x" if horizontal else "y"

        span = max(SCROLL_INDICATOR_MAX_OFFSET - SCROLL_DEADZONE, 1e-6)

        if horizontal:
            self.scroll_accum_y = 0.0
            if abs(offset_x) > SCROLL_DEADZONE:
                beyond_x = abs(offset_x) - SCROLL_DEADZONE
                rate_x = min(1.0, beyond_x / span) * SCROLL_MAX_RATE
                self.scroll_accum_x += math.copysign(rate_x * dt, offset_x)
        else:
            self.scroll_accum_x = 0.0
            if abs(offset_y) > SCROLL_DEADZONE:
                beyond_y = abs(offset_y) - SCROLL_DEADZONE
                rate_y = min(1.0, beyond_y / span) * SCROLL_MAX_RATE
                self.scroll_accum_y += math.copysign(rate_y * dt, offset_y)

        whole_x = max(-SCROLL_MAX_CLICKS_PER_TICK, min(SCROLL_MAX_CLICKS_PER_TICK, int(self.scroll_accum_x)))
        if whole_x != 0:
            notches_x = -whole_x if SCROLL_HORIZONTAL_INVERT else whole_x
            hscroll(notches_x * WHEEL_DELTA)
            log_action("hscroll", f"{notches_x} notch(es)")
            self.scroll_accum_x -= whole_x

        whole_y = max(-SCROLL_MAX_CLICKS_PER_TICK, min(SCROLL_MAX_CLICKS_PER_TICK, int(self.scroll_accum_y)))
        if whole_y != 0:
            pyautogui.scroll(whole_y * WHEEL_DELTA)
            log_action("vscroll", f"{whole_y} notch(es)")
            self.scroll_accum_y -= whole_y

    def _reset_scroll_state(self):
        self.pair_anchor_nx = None
        self.pair_anchor_ny = None
        self.scroll_accum_x = 0.0
        self.scroll_accum_y = 0.0
        self.last_scroll_time = None
        pointer_state["scroll_offset_x"] = 0.0
        pointer_state["scroll_offset_y"] = 0.0
        pointer_state["scroll_axis"] = None
