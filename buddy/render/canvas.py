"""Screen geometry and the drawing primitives every scene uses."""

import math

from buddy.config import CREAM, EYE, RED, SOFT, TRACK, YELLOW

# The mascot: a blocky little creature on a grid of S-pixel cells.
S = 6
BODY_H = 7                     # body height in cells


P = 3   # prop pixel size


def spark(d, cx, cy, r, color, w=2):
    for a in range(8):
        t = a * math.pi / 4
        rr = r if a % 2 == 0 else r * 0.7
        d.line([cx, cy, cx + rr * math.cos(t), cy + rr * math.sin(t)], fill=color, width=w)
NOTE_ROWS = (["..yy", "..y.", "..y.", "yyy.", "yy.."], ["...y", "...y", "...y", ".yyy", ".yy."])


SCENE_Y = 32                         # mascot scene band
GROUND = 110
CLOCK_X = 64                         # centre of the napping clock
LIMIT_C = {"f": CREAM, "g": SOFT, "s": YELLOW, "r": RED, "c": CREAM, "k": EYE, "e": (150, 147, 138),
           "t": (215, 160, 85), "o": SOFT}


def pixel_sprite(d, x, y, rows, colors=None, p=P):
    """Draw a sprite of characters on the p-pixel grid with its top-left at x, y."""
    colors = colors or LIMIT_C
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != ".":
                d.rectangle([x + rx * p, y + ry * p, x + rx * p + p - 1, y + ry * p + p - 1], fill=colors[ch])


def draw_shadow(d, cx, h, width=72):
    """A flat shadow on the ground that shrinks as the mascot rises."""
    if h <= 0:
        return
    w = max(16, width - h * 3) // 2
    d.ellipse([cx - w, GROUND - 2, cx + w, GROUND + 3], fill=TRACK)
