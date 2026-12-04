"""Kino easter egg art: the constructivist poster, the КИНО logo, the crowd."""

import re

from buddy.config import EYE, W
from buddy.eggs.base import Egg
from buddy.render.canvas import GROUND, P, S, SCENE_Y, pixel_sprite
from buddy.render.mascot import HATS, OUTFITS, Outfit

KINO_FONT = {"К": ["k...k", "k..k.", "kkk..", "k..k.", "k...k"], "И": ["k...k", "k..kk", "k.k.k", "kk..k", "k...k"],
             "Н": ["k...k", "k...k", "kkkkk", "k...k", "k...k"], "О": [".kkk.", "k...k", "k...k", "k...k", ".kkk."]}


POSTER = (190, 152, 100)
COZY = ("rain", "storm", "hail", "freezing", "snow")      # real weather the gig keeps; anything else turns to snow


def draw_kino_backdrop(d):
    """A constructivist poster, like the "Gruppa Krovi" cover: beige, a black sun, a red diagonal, the name."""
    d.rectangle([0, SCENE_Y, W, GROUND - 1], fill=POSTER)
    d.ellipse([150, SCENE_Y + 5, 206, SCENE_Y + 61], fill=(28, 26, 26))
    for k in range(0, 132, 2):                                     # the diagonal, stepped like pixel art
        px, py = 100 + k, GROUND - 6 - int(k * 0.55)
        d.rectangle([px, py, px + 2, py + 2], fill=(200, 30, 40))
    tx = 8
    for ch in "КИНО":
        pixel_sprite(d, tx, SCENE_Y + 5, KINO_FONT[ch], {"k": (28, 26, 26)})
        tx += 6 * P
    d.rectangle([0, GROUND - 4, W, GROUND - 1], fill=(70, 50, 40))  # the stage edge


def draw_kino_logo(d, color=(235, 230, 215), p=P):
    """The band's name in white pixel letters, in the top left corner of the scene."""
    tx = 8
    for ch in "КИНО":
        pixel_sprite(d, tx, SCENE_Y + 5, KINO_FONT[ch], {"k": color}, p)
        tx += 6 * p


def draw_crowd(d, i):
    """Heads in front of the stage, and lighters held up, swaying."""
    for k, hx in enumerate(range(-6, W + 10, 22)):
        hy = GROUND - (2 if (k + i // 6) % 3 == 0 else 0)
        d.ellipse([hx + 1, hy - 8, hx + 13, hy + 4], fill=(36, 32, 32))
        d.rectangle([hx - 4, hy, hx + 18, hy + 4], fill=(36, 32, 32))           # shoulders
    for k, lx in enumerate((26, 112, 214)):
        sway = (-1, 0, 1, 0)[(i // 3 + k) % 4]
        ax = lx + sway * 2
        d.line([lx, GROUND - 4, ax, GROUND - 18], fill=(36, 32, 32), width=3)       # a raised arm
        d.rectangle([ax - 1, GROUND - 21, ax + 1, GROUND - 18], fill=(110, 110, 116))   # the lighter
        fl = (i + k) % 3
        d.rectangle([ax - 1, GROUND - 26 + fl, ax + 1, GROUND - 22], fill=(235, 110, 20))
        d.rectangle([ax, GROUND - 28 + fl, ax, GROUND - 25 + fl], fill=(255, 220, 90))
GUITAR_E = ["...............hh",                          # a red electric guitar, neck up to the right
            "..............nh.",
            ".............n...",
            "............n....",
            ".rr........n.....",
            "rrrr......n......",
            "rrcckk..nn.......",
            ".rcckknn.........",
            "rrrcckrr.........",
            "rrrrrrr..........",
            ".rrrrr..........."]
GUITAR_C = {"r": (205, 30, 40), "c": (235, 225, 200), "w": (200, 125, 50), "k": EYE, "n": (120, 75, 35), "h": (215, 215, 220)}


JACKET = (45, 44, 50)
HATS.update({
    "hair": (0, ["....JJ.JJJJ.JJ......", "..JJJJJJJJJJJJJJJ...", ".JJJhJJJJJJhJJJJJJ..", "JJJJJJJJJJJJJJJJJJJJ",
                 "JJJJJJJJJJJJJJJJJJJJ", "JJJ.JJJJ.JJ.JJJJ.JJJ"], 2),                # thick black hair with a fringe (Kino)
})


class _Jacket(Outfit):
    jacket = JACKET                 # a plain black jacket


OUTFITS["kino"] = _Jacket()


class Kino(Egg):
    key, name = "kino", "Kino"                           # music only: no programs, no titles
    music = re.compile('(?<!\\w)(kino|кино)(?!\\w)', re.I)

    def dress(self, k, view):
        k["hat"] = "hair"                                # thick black hair beats any hat
        if view["state"] != "idle":                     # at work, in his scarf unless it's a hot day
            k["scarf"] = (view.get("sky") or {}).get("temp") != "hot"     # (on stage: only when it's cold)

    def outdoor(self, view):                             # an open-air gig in the winter
        return True

    def own_sky(self, sky):
        """Always snowing, unless it's rain, a storm, hail or a cold fog out there: never sunny, never hot."""
        sky = dict(sky or {"night": False, "wet": 0})
        if sky.get("kind") in COZY or (sky.get("kind") == "fog" and sky.get("temp") == "cold"):
            return {**sky, "temp": "" if sky.get("temp") == "hot" else sky.get("temp", ""), "sunny": False}
        return {**sky, "kind": "snow", "level": 2, "wind": min(1, sky.get("wind", 0)), "temp": "cold",
                "sunny": False, "wet": max(0.6, sky.get("wet", 0))}

    def idle(self, st):
        mascot, base_y, frames = st.mascot, st.base_y, []
        x = 78
        for i in range(40):
            def f(d, i=i):
                draw_kino_backdrop(d)
                bob = 1 if (i // 4) % 2 else 0
                mic_x = x + 14 * S + 8                                                  # mic stand, at its mouth
                d.rectangle([mic_x, base_y + 3 * S, mic_x + 1, GROUND - 1], fill=(120, 120, 128))
                d.rectangle([mic_x - 5, GROUND - 2, mic_x + 6, GROUND - 1], fill=(120, 120, 128))
                d.rectangle([mic_x - 6, base_y + 3 * S - 3, mic_x - 1, base_y + 3 * S - 1], fill=(60, 60, 66))
                strum = (i // 2) % 2
                mascot(d, x, base_y + bob, look=1, eyes="closed" if (i // 10) % 2 else "open",
                       arm_dy=(0, -1 if strum else 0))
                pixel_sprite(d, x + 3 * S, base_y + 2 * S + bob, GUITAR_E, GUITAR_C)
                draw_crowd(d, i)
            frames.append((f, 125))
        return frames

    def backdrop(self, d, view, n):                      # КИНО in the corner, behind it all
        draw_kino_logo(d)


EGG = Kino()
