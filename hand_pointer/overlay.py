import math
import tkinter as tk

from .config import DOT_RADIUS, SCREEN_H, SCREEN_W, SCROLL_INDICATOR_MAX_OFFSET, SCROLL_INDICATOR_MAX_PX, VIRTUAL_LEFT, VIRTUAL_TOP
from .state import pointer_state


def run_overlay():
    root = tk.Tk()
    root.attributes("-topmost", True)
    root.overrideredirect(True)
    root.geometry(f"{SCREEN_W}x{SCREEN_H}+{VIRTUAL_LEFT}+{VIRTUAL_TOP}")

    root.config(bg="black")
    try:
        root.attributes("-transparentcolor", "black")
    except tk.TclError:
        try:
            root.attributes("-alpha", 0.85)
        except tk.TclError:
            pass

    canvas = tk.Canvas(root, width=SCREEN_W, height=SCREEN_H, bg="black", highlightthickness=0)
    canvas.pack()

    anchor_r = DOT_RADIUS + 4
    gap = anchor_r
    quad_r = SCROLL_INDICATOR_MAX_PX * 1.4
    quadrant_rays = [
        canvas.create_line(0, 0, 0, 0, fill="gray50", width=1, dash=(4, 4), state="hidden")
        for _ in range(4)
    ]
    scroll_anchor = canvas.create_oval(0, 0, anchor_r * 2, anchor_r * 2,
                                        outline="white", width=2, state="hidden")
    scroll_line = canvas.create_line(0, 0, 0, 0, fill="cyan", width=3, state="hidden")
    scroll_pull_dot = canvas.create_oval(0, 0, DOT_RADIUS * 1.4, DOT_RADIUS * 1.4,
                                          fill="white", outline="", state="hidden")

    def update():
        if pointer_state["quit"]:
            root.destroy()
            return

        if pointer_state["visible"] and pointer_state["scrolling"]:
            ax = pointer_state["scroll_anchor_x"] - VIRTUAL_LEFT
            ay = pointer_state["scroll_anchor_y"] - VIRTUAL_TOP
            canvas.coords(scroll_anchor, ax - anchor_r, ay - anchor_r, ax + anchor_r, ay + anchor_r)
            canvas.itemconfig(scroll_anchor, state="normal")

            diag_in = gap / math.sqrt(2)
            diag_out = quad_r / math.sqrt(2)
            for ray, (sx, sy) in zip(quadrant_rays, [(1, 1), (1, -1), (-1, 1), (-1, -1)]):
                canvas.coords(ray, ax + sx * diag_in, ay + sy * diag_in,
                              ax + sx * diag_out, ay + sy * diag_out)
                canvas.itemconfig(ray, state="normal")

            offset_x = pointer_state["scroll_offset_x"]
            offset_y = pointer_state["scroll_offset_y"]
            axis = pointer_state["scroll_axis"]
            if axis == "x":
                pull = max(-1.0, min(1.0, offset_x / SCROLL_INDICATOR_MAX_OFFSET)) * SCROLL_INDICATOR_MAX_PX
            else:
                pull = max(-1.0, min(1.0, offset_y / SCROLL_INDICATOR_MAX_OFFSET)) * SCROLL_INDICATOR_MAX_PX

            if abs(pull) > gap:
                start = math.copysign(gap, pull)
                if axis == "x":
                    sx0, sy0 = ax + start, ay
                    px, py = ax + pull, ay
                else:
                    sx0, sy0 = ax, ay + start
                    px, py = ax, ay + pull
                canvas.coords(scroll_line, sx0, sy0, px, py)
                canvas.itemconfig(scroll_line, state="normal")
                canvas.coords(scroll_pull_dot, px - DOT_RADIUS * 0.7, py - DOT_RADIUS * 0.7,
                              px + DOT_RADIUS * 0.7, py + DOT_RADIUS * 0.7)
                canvas.itemconfig(scroll_pull_dot, state="normal")
            else:
                canvas.itemconfig(scroll_line, state="hidden")
                canvas.itemconfig(scroll_pull_dot, state="hidden")
        else:
            canvas.itemconfig(scroll_anchor, state="hidden")
            for ray in quadrant_rays:
                canvas.itemconfig(ray, state="hidden")
            canvas.itemconfig(scroll_line, state="hidden")
            canvas.itemconfig(scroll_pull_dot, state="hidden")

        root.after(15, update)

    update()
    root.mainloop()
