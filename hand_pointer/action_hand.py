import math
import time

import pyautogui

from .config import (
    DRAG_HOLD_SECONDS,
    DRAG_MOVE_PX,
    PINCH_RELEASE_DEBOUNCE_FRAMES,
)
from .gestures import classify_action_gestures, dist, log_action, log_gesture


class NonDominantHandTracker:
    def __init__(self):
        self.action_gestures = set()

        self.pinch_active = False
        self.pinch_start_time = None
        self.pinch_start_pos = None
        self.dragging = False
        self.pinch_missing_frames = 0

    def process(self, lm, cursor_pos):
        palm_size = dist(lm[0], lm[9]) or 1e-6
        current_gestures = classify_action_gestures(lm, palm_size)

        newly_active = current_gestures - self.action_gestures
        for g in newly_active:
            log_gesture(g)
        if "right_click" in newly_active:
            pyautogui.rightClick()
            log_action("right_click", f"at {int(cursor_pos[0])},{int(cursor_pos[1])}")
        if "double_click_touch" in newly_active:
            pyautogui.doubleClick(x=int(cursor_pos[0]), y=int(cursor_pos[1]), interval=0.1)
            log_action("double_click", f"at {int(cursor_pos[0])},{int(cursor_pos[1])}")
        self.action_gestures = current_gestures

        pinch_now = "pinch" in current_gestures
        if pinch_now:
            self.pinch_missing_frames = 0
            if not self.pinch_active:
                self.pinch_active = True
                self.pinch_start_time = time.time()
                self.pinch_start_pos = cursor_pos
            elif not self.dragging:
                held_for = time.time() - self.pinch_start_time
                moved_px = math.hypot(cursor_pos[0] - self.pinch_start_pos[0], cursor_pos[1] - self.pinch_start_pos[1])
                if moved_px >= DRAG_MOVE_PX or held_for >= DRAG_HOLD_SECONDS:
                    pyautogui.mouseDown()
                    log_action("drag_start", f"at {int(cursor_pos[0])},{int(cursor_pos[1])}")
                    self.dragging = True
        elif self.pinch_active:
            self.pinch_missing_frames += 1
            if self.pinch_missing_frames >= PINCH_RELEASE_DEBOUNCE_FRAMES:
                self._release_pinch(cursor_pos)

        return self.action_gestures

    def on_hand_missing(self):
        if self.pinch_active:
            self.pinch_missing_frames += 1
            if self.pinch_missing_frames >= PINCH_RELEASE_DEBOUNCE_FRAMES:
                if self.dragging:
                    pyautogui.mouseUp()
                    log_action("drag_end", "(hand lost mid-drag)")
                self.pinch_active = False
                self.dragging = False
                self.pinch_missing_frames = 0
        self.action_gestures = set()

    def _release_pinch(self, cursor_pos):
        if self.dragging:
            pyautogui.mouseUp()
            log_action("drag_end", f"at {int(cursor_pos[0])},{int(cursor_pos[1])}")
        else:
            pyautogui.click()
            log_action("click", f"at {int(cursor_pos[0])},{int(cursor_pos[1])}")
        self.pinch_active = False
        self.dragging = False
        self.pinch_missing_frames = 0
