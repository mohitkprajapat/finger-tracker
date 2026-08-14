"""
Simple GUI editor for config.toml.

Run this file directly (python config.py) to open a small window with
every tunable setting from config.toml, grouped by section, with a short
description under each. Change what you want and hit Save -- it writes
config.toml back out in the same commented format. hand_pointer.py reads
whatever's there the next time it starts.

This doesn't touch hand_pointer.py's own defaults: any field left as-is
here just keeps whatever was already in config.toml (or the built-in
default, if the file doesn't exist yet).
"""

import tomllib
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

CONFIG_PATH = Path(__file__).resolve().parent / "config.toml"

# (section, key, kind, default, label, help)
# kind is one of "float", "int", "bool", "str".
SCHEMA = [
    ("camera", "index", "int", 0,
     "Camera index",
     "Which webcam to use. If the wrong one opens, try 1, 2, etc."),

    ("movement", "gain", "float", 1.5,
     "Movement gain",
     "Cursor sensitivity. 1.0 = matches your hand's on-screen movement %; "
     "higher moves the cursor further for the same hand movement."),
    ("movement", "smoothing", "float", 0.4,
     "Movement smoothing",
     "0 = max smoothing/lag, 1 = raw/jittery."),

    ("pinky", "raise_margin", "float", 0.03,
     "Pinky raise margin",
     "How far the pinky tip must rise above its knuckle to count as "
     "\"raised\" (pauses tracking). Raise if it triggers too easily."),

    ("pinch", "threshold", "float", 0.35,
     "Pinch threshold",
     "Thumb-to-index distance below which a pinch (tap/drag) is detected."),
    ("pinch", "arm_threshold", "float", 0.55,
     "Pinch arm threshold",
     "Thumb-to-index distance below which the cursor freezes just before "
     "a pinch registers, so the final finger motion can't drag it off "
     "target. Must stay larger than \"Pinch threshold\" above."),
    ("pinch", "drag_hold_seconds", "float", 0.25,
     "Drag hold time (s)",
     "How long a pinch must be held before it escalates from a tap "
     "(click) to a drag."),
    ("pinch", "drag_move_px", "int", 15,
     "Drag move distance (px)",
     "Moving the cursor this many pixels while pinching escalates to a "
     "drag immediately, even before the hold time above elapses."),
    ("pinch", "release_debounce_frames", "int", 4,
     "Pinch release debounce (frames)",
     "A pinch only counts as released after failing to detect for this "
     "many consecutive frames, to absorb brief mis-detections."),

    ("click", "right_click_threshold", "float", 0.35,
     "Right-click threshold",
     "Thumb-to-middle-finger distance below which a right click fires."),
    ("click", "double_click_window", "float", 0.35,
     "Double-click window (s)",
     "A second tap within this long of the first becomes a double click."),
    ("click", "double_click_max_move_px", "int", 25,
     "Double-click max move (px)",
     "The second tap must land within this many pixels of the first."),

    ("pair", "together_threshold", "float", 0.30,
     "Pair (scroll) threshold",
     "Index-to-middle fingertip distance below which the scroll gesture "
     "is detected."),
    ("pair", "release_debounce_frames", "int", 4,
     "Pair release debounce (frames)",
     "Same idea as pinch's debounce, for the scroll gesture."),

    ("fist", "curl_count", "int", 4,
     "Fist curl count",
     "How many non-thumb fingers must curl inward to count as a fist "
     "(logged only, no action bound to it)."),

    ("scroll", "deadzone", "float", 0.035,
     "Scroll deadzone",
     "How far your hand must move from the scroll anchor before "
     "scrolling starts."),
    ("scroll", "max_clicks_per_tick", "int", 1,
     "Max wheel notches per tick",
     "Cap on notches sent in a single scroll event. Leave at 1 for "
     "smooth scrolling; higher makes it chunkier."),
    ("scroll", "max_rate", "float", 50.0,
     "Max scroll rate (clicks/sec)",
     "Scroll speed once you've pulled far enough from the anchor."),
    ("scroll", "indicator_max_offset", "float", 0.25,
     "Scroll \"fully pulled\" distance",
     "Normalized pull distance that counts as fully pulled -- both for "
     "the on-screen indicator and for reaching max scroll speed."),
    ("scroll", "indicator_max_px", "int", 150,
     "Scroll indicator length (px)",
     "On-screen length of the scroll indicator line at full pull."),
    ("scroll", "horizontal_invert", "bool", True,
     "Invert horizontal scroll",
     "Flip left/right scroll direction if it comes out backwards."),

    ("overlay", "dot_radius", "int", 10,
     "Overlay indicator radius (px)",
     "Size of the scroll indicator's anchor ring/dot."),

    ("logging", "gesture_log_file", "str", "gesture_log.txt",
     "Gesture log file",
     "Where detected gestures get logged, relative to the working "
     "directory you run the app from."),
]


def load_config():
    if not CONFIG_PATH.exists():
        return {}
    try:
        with open(CONFIG_PATH, "rb") as f:
            return tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as e:
        messagebox.showwarning(
            "Config",
            f"Couldn't read {CONFIG_PATH.name} ({e}).\nStarting from defaults.",
        )
        return {}


def _toml_value(kind, value):
    if kind == "bool":
        return "true" if value else "false"
    if kind == "str":
        escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return str(value)


def render_config_toml(values, monitor_override):
    """Rebuild config.toml's text from `values` (a {(section, key): raw
    value} dict) plus whatever [monitors] override was already on disk
    (this editor doesn't offer a UI for that one -- it's a list-of-lists,
    edit it by hand in config.toml if you need it)."""
    lines = [
        "# Finger Tracker configuration.",
        "#",
        "# This file is entirely optional -- if it's missing, or a section/key is",
        "# missing from it, hand_pointer.py falls back to its built-in defaults.",
        "# Generated/edited by config.py -- feel free to hand-edit too.",
        "#",
        "# Distances/offsets marked \"normalized\" are relative to your palm size",
        "# (wrist-to-middle-knuckle), so they work the same regardless of how",
        "# close/far your hand is from the camera.",
        "",
    ]

    sections = list(dict.fromkeys(s for s, *_ in SCHEMA))  # preserve order, unique
    for section in sections:
        lines.append(f"[{section}]")
        for sec, key, kind, default, label, help_text in SCHEMA:
            if sec != section:
                continue
            for wrapped in _wrap(help_text, 78):
                lines.append(f"# {wrapped}")
            value = values.get((sec, key), default)
            lines.append(f"{key} = {_toml_value(kind, value)}")
        if section == "camera":
            # [monitors] isn't part of SCHEMA (it's a list-of-lists, not a
            # simple scalar) -- preserve whatever was already there.
            lines.append("")
            lines.append("[monitors]")
            lines.append("# By default, monitor layout/resolution is auto-detected. If your")
            lines.append("# multi-monitor setup gets detected wrong, override it here instead --")
            lines.append("# one [x, y, width, height] entry per monitor, in physical pixels.")
            lines.append("# Edit this by hand; this editor doesn't have a UI for it.")
            if monitor_override:
                lines.append("override = [")
                for m in monitor_override:
                    lines.append(f"    {list(m)},".replace("'", ""))
                lines.append("]")
            else:
                lines.append("# override = [")
                lines.append("#     [0, 0, 1920, 1080],")
                lines.append("#     [1920, 0, 1920, 1080],")
                lines.append("# ]")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _wrap(text, width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


class ConfigEditor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Finger Tracker - Config")
        self.geometry("560x640")

        self._config = load_config()
        self._vars = {}

        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)

        scroll_frame.bind(
            "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-event.delta / 120), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self._build_fields(scroll_frame)

        button_row = ttk.Frame(self)
        button_row.pack(fill="x", padx=10, pady=8)
        ttk.Button(button_row, text="Reset to defaults", command=self._reset_defaults).pack(side="left")
        self.status = ttk.Label(button_row, text="")
        self.status.pack(side="left", padx=12)
        ttk.Button(button_row, text="Save", command=self._save).pack(side="right")
        ttk.Button(button_row, text="Close", command=self.destroy).pack(side="right", padx=6)

    def _build_fields(self, parent):
        current_section = None
        section_frame = None
        for section, key, kind, default, label, help_text in SCHEMA:
            if section != current_section:
                current_section = section
                section_frame = ttk.LabelFrame(parent, text=section, padding=8)
                section_frame.pack(fill="x", padx=10, pady=6)

            row = ttk.Frame(section_frame)
            row.pack(fill="x", pady=3)

            current_value = self._config.get(section, {}).get(key, default)

            if kind == "bool":
                var = tk.BooleanVar(value=bool(current_value))
                ttk.Checkbutton(row, text=label, variable=var).pack(anchor="w")
            else:
                ttk.Label(row, text=label).pack(anchor="w")
                var = tk.StringVar(value=str(current_value))
                ttk.Entry(row, textvariable=var, width=20).pack(anchor="w")

            ttk.Label(
                row, text=help_text, foreground="gray40", wraplength=480, justify="left"
            ).pack(anchor="w")

            self._vars[(section, key)] = (kind, var)

    def _reset_defaults(self):
        for section, key, kind, default, label, help_text in SCHEMA:
            _, var = self._vars[(section, key)]
            if kind == "bool":
                var.set(bool(default))
            else:
                var.set(str(default))
        self.status.config(text="Fields reset to defaults (not saved yet).")

    def _collect_values(self):
        values = {}
        for section, key, kind, default, label, help_text in SCHEMA:
            _, var = self._vars[(section, key)]
            raw = var.get()
            try:
                if kind == "int":
                    values[(section, key)] = int(raw)
                elif kind == "float":
                    values[(section, key)] = float(raw)
                elif kind == "bool":
                    values[(section, key)] = bool(raw)
                else:
                    values[(section, key)] = raw
            except ValueError:
                raise ValueError(f"\"{label}\" needs a {kind}, got \"{raw}\".")
        return values

    def _save(self):
        try:
            values = self._collect_values()
        except ValueError as e:
            messagebox.showerror("Config", str(e))
            return

        monitor_override = self._config.get("monitors", {}).get("override")
        text = render_config_toml(values, monitor_override)
        CONFIG_PATH.write_text(text, encoding="utf-8")
        self.status.config(text=f"Saved to {CONFIG_PATH.name}.")


if __name__ == "__main__":
    ConfigEditor().mainloop()
