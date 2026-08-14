import ctypes

import pyautogui

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

WHEEL_DELTA = 120

_MOUSEEVENTF_HWHEEL = 0x01000


def hscroll(clicks):
    if clicks:
        ctypes.windll.user32.mouse_event(_MOUSEEVENTF_HWHEEL, 0, 0, int(clicks), 0)
