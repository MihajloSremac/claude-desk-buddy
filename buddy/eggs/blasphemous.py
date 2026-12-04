"""Blasphemous easter egg art: the cathedral, the sword, the prie-dieu, red drips."""

import re

from buddy.config import BG, W, mix
from buddy.eggs.base import Egg
from buddy.render.canvas import GROUND, S, SCENE_Y
from buddy.render.mascot import HATS, HAT_COLORS, OUTFITS, Outfit

ROBE, ARMOR, SASH = (62, 42, 66), (80, 140, 136), (205, 25, 35)        # Blasphemous: robe, steel arms, red sash


BLOOD = (200, 20, 30)
GOLD, GOLD_DIM = (215, 170, 60), (120, 90, 35)


def red_drips(d, n, L, drops, top=None):
    """Drops of red falling once per loop at (x, phase 0..1), splashing on the floor."""
    top = SCENE_Y if top is None else top
    for dx_, ph in drops:
        t = (n / L + ph) % 1.0
        if t < 0.55:
            q = t / 0.55
            dy = top + int(q * q * (GROUND - 8 - top))
            d.rectangle([dx_, dy, dx_ + 2, dy + 4], fill=BLOOD)
            d.rectangle([dx_ + 1, dy - 3, dx_ + 1, dy - 1], fill=BLOOD)
        elif t < 0.7:
            c = mix(BLOOD, (48, 30, 28), (t - 0.55) / 0.15)
            d.rectangle([dx_ - 4, GROUND - 5, dx_ + 6, GROUND - 4], fill=c)
            d.rectangle([dx_ - 1, GROUND - 7, dx_ + 3, GROUND - 6], fill=c)


def draw_cathedral(d, i, glow=0.0):
    """Stained glass, stone columns, candelabras and a tiled floor, all very dim."""
    for wx in (12, 198):                                         # pointed gothic windows, crimson and gold
        x0, x1, y0, y1 = wx, wx + 30, SCENE_Y + 4, GROUND - 26
        lit = 0.55 - 0.25 * glow
        pane = mix((150, 25, 35), BG, lit)
        lead = mix(GOLD, BG, lit + 0.1)
        for k in range(8):                                       # the arch, stepped in pixels
            w = min(15, 3 + k * 2)
            d.rectangle([wx + 15 - w, y0 + k * 2, wx + 15 + w - 1, y0 + k * 2 + 1], fill=pane)
        d.rectangle([x0, y0 + 16, x1 - 1, y1], fill=pane)
        d.rectangle([wx + 14, y0 + 2, wx + 15, y1], fill=lead)                    # leading
        d.rectangle([x0, y0 + 24, x1 - 1, y0 + 25], fill=lead)
        d.rectangle([x0, y0 + 38, x1 - 1, y0 + 39], fill=lead)
        d.rectangle([wx + 9, y0 + 10, wx + 20, y0 + 15], fill=mix(GOLD, BG, lit))  # a rose at the top
    for cx in (2, 237):                                          # stone columns framing the scene
        d.rectangle([cx - 4, SCENE_Y, cx + 4, GROUND - 4], fill=(40, 36, 38))
        d.rectangle([cx - 6, SCENE_Y + 6, cx + 6, SCENE_Y + 9], fill=(52, 47, 49))
    for row, ty in enumerate((GROUND - 6, GROUND - 3)):          # a floor of worn ochre bricks
        for tx in range(-6 * row, W, 12):
            d.rectangle([tx, ty, tx + 10, ty + 1], fill=(120, 96, 50) if (tx // 12 + row) % 2 else (95, 75, 40))
    for cx, heights in ((27, (22, 30, 24)), (213, (24, 32, 22))):   # candelabras: three candles each
        d.rectangle([cx - 9, GROUND - 6, cx + 9, GROUND - 5], fill=GOLD_DIM)
        d.rectangle([cx - 1, GROUND - 18, cx + 1, GROUND - 6], fill=GOLD_DIM)
        d.rectangle([cx - 9, GROUND - 19, cx + 9, GROUND - 18], fill=GOLD_DIM)
        for k, h in enumerate(heights):
            px = cx - 7 + k * 7
            top_y = GROUND - 19 - h + 12
            d.rectangle([px - 1, top_y, px + 1, GROUND - 20], fill=(225, 215, 190))
            fl = (i + k * 2 + cx) % 3
            d.rectangle([px - 2, top_y - 9, px + 2, top_y - 2], fill=mix((250, 170, 30), BG, 0.88))   # glow
            d.rectangle([px - (fl == 1), top_y - 6 + fl, px + (fl == 2), top_y - 1], fill=(250, 165, 25))
            d.rectangle([px, top_y - 8 + fl, px, top_y - 5 + fl], fill=(255, 235, 130))


BLADE, BLADE_LIT, HILT = (150, 200, 190), (215, 240, 230), (45, 60, 58)


def draw_blade(d, x, ground):
    """A long pale sword planted in a small pool of red, its dark hilt wrapped in thorns."""
    d.rectangle([x - 9, ground - 1, x + 11, ground + 1], fill=(150, 15, 25))     # a pool of red
    d.rectangle([x - 5, ground - 2, x + 6, ground - 2], fill=BLOOD)
    d.rectangle([x - 2, ground - 46, x + 2, ground - 1], fill=BLADE)             # blade, with a bright edge
    d.rectangle([x - 2, ground - 46, x - 1, ground - 3], fill=BLADE_LIT)
    d.rectangle([x - 8, ground - 50, x + 8, ground - 47], fill=HILT)             # crossguard, thorny tips
    d.rectangle([x - 10, ground - 52, x - 9, ground - 51], fill=HILT)
    d.rectangle([x + 9, ground - 52, x + 10, ground - 51], fill=HILT)
    d.rectangle([x - 2, ground - 62, x + 2, ground - 51], fill=HILT)             # grip
    for k, ty in enumerate(range(ground - 61, ground - 51, 3)):                  # thorns, and a twist of red
        d.rectangle([x - 4 if k % 2 else x + 3, ty, x - 3 if k % 2 else x + 4, ty + 1], fill=(120, 90, 70))
        d.rectangle([x - 2, ty + 1, x + 2, ty + 1], fill=SASH)
    d.rectangle([x - 3, ground - 67, x + 3, ground - 63], fill=HILT)             # pommel
    d.rectangle([x - 1, ground - 66, x + 1, ground - 64], fill=SASH)


def draw_back_sword(d, x, y, look):
    """The sword slung on its back: just the dark, thorny hilt shows over the back shoulder."""
    hx = x + 3 * S if look >= 0 else x + 11 * S - 1
    d.rectangle([hx - 1, y, hx + 1, y + 6 * S], fill=BLADE)                     # (hidden behind the body)
    d.rectangle([hx - 6, y - 3, hx + 6, y - 1], fill=HILT)                      # crossguard on the shoulder
    d.rectangle([hx - 8, y - 5, hx - 7, y - 4], fill=HILT)
    d.rectangle([hx + 7, y - 5, hx + 8, y - 4], fill=HILT)
    d.rectangle([hx - 1, y - 13, hx + 1, y - 4], fill=HILT)                     # grip, with a twist of red
    d.rectangle([hx - 1, y - 10, hx + 1, y - 9], fill=SASH)
    d.rectangle([hx - 2, y - 17, hx + 2, y - 14], fill=HILT)                    # pommel
    d.rectangle([hx, y - 16, hx, y - 15], fill=SASH)


def draw_prie_dieu(d, x, glow=0.0):
    """The kneeler it prays at: a dark wooden stand with a gold-edged rest that glows while it prays."""
    wood, edge = (90, 55, 40), mix(GOLD, (255, 240, 170), glow)
    d.rectangle([x + 2, GROUND - 30, x + 6, GROUND - 1], fill=wood)              # the upright
    d.rectangle([x + 14, GROUND - 22, x + 17, GROUND - 1], fill=wood)
    d.rectangle([x - 2, GROUND - 34, x + 18, GROUND - 30], fill=wood)            # the slanted rest
    d.rectangle([x - 2, GROUND - 35, x + 18, GROUND - 35], fill=edge)
    d.rectangle([x - 4, GROUND - 6, x + 20, GROUND - 3], fill=(110, 30, 40))     # a red cushion to kneel on
    page = mix((225, 215, 190), (255, 240, 160), glow)           # an open prayer book, glowing while it prays
    d.rectangle([x + 1, GROUND - 38, x + 7, GROUND - 36], fill=page)
    d.rectangle([x + 9, GROUND - 38, x + 15, GROUND - 36], fill=page)
    d.rectangle([x + 8, GROUND - 38, x + 8, GROUND - 36], fill=(120, 30, 35))
    if glow:
        d.rectangle([x + 3, GROUND - 41, x + 13, GROUND - 39], fill=mix((255, 215, 90), BG, 1 - glow * 0.6))


HAT_COLORS.update({"m": (70, 130, 128), "l": (165, 215, 205), "T": (175, 145, 115), "c": (95, 72, 55)})
HATS.update({
    "capirote": (5, ["....l.....", "....lm....", "...Tlm....", "....lmT...", "...Tlmm...", "....lmmT..",
                     "...Tlmmm..", "...lmmmmT.", "..lmmmmmm.", "TcTccTccTc", ".cTccccTc."], 1),
    "capirote_s": (5, ["....l.....", "...Tlm....", "....lmT...", "...Tlmm...", "..lmmmmm..",
                       "TcTccTccTc", ".cTccccTc."], 1),                          # shorter, for standing poses
})


class _Robe(Outfit):
    jacket, sleeves = ROBE, ARMOR   # a penitent's robe with a red belt; steel arms

    def body(self, m):
        m.d.rectangle([m.x + 2 * m.s - m.widen, m.oy + (m.top + 5) * m.s - 1, m.x + 12 * m.s - 1 + m.widen,
                       m.oy + (m.top + 5) * m.s + 2], fill=SASH)

    def finish(self, m):            # the red sash hanging down the middle
        x, y, oy, s, top, bh, sit, d = m.x, m.y, m.oy, m.s, m.top, m.bh, m.sit, m.d
        sx0 = x + 6 * s + 1
        d.rectangle([sx0, oy + (top + 5) * s, sx0 + 2 * s - 3, y + (top + bh + (0 if sit else 2)) * s - 1], fill=SASH)
        d.rectangle([sx0 + 2, oy + (top + 5) * s + 3, sx0 + 4, y + (top + bh + (0 if sit else 2)) * s - 1],
                    fill=(150, 15, 25))


OUTFITS["blasphemous"] = _Robe()


class Blasphemous(Egg):
    key, name = "blasphemous", "Blasphemous"
    line = "Penance, in silence"
    music = re.compile('blasphemous|carlos\\s+viola', re.I)
    programs = re.compile('blasphemous')
    titles = re.compile('^\\W*blasphemous', re.I)
    game_names = {'blasphemous2': 'Blasphemous 2'}

    def dress(self, k, view):                            # the tall helmet when it kneels, a shorter one standing
        k["hat"] = "capirote" if k.get("sit") else "capirote_s"

    def behind(self, d, view, x, y, k):                  # the sword on its back
        if k.get("outfit") == "blasphemous" and not k.get("sit"):
            draw_back_sword(d, x, y, k.get("look", 0))

    def idle(self, st):
        mascot, base_y, frames = st.mascot, st.base_y, []
        x = 74                                                # the mascot kneels facing the prie-dieu on its right
        n_b = 48
        for i in range(n_b):
            def f(d, i=i):
                glow = max(0.0, 1 - abs(i - 24) / 9) if 15 <= i <= 33 else 0.0   # the prayer takes, then fades
                draw_cathedral(d, i, glow)
                red_drips(d, i, n_b, ((46, 0.0), (188, 0.35), (151, 0.7)), top=SCENE_Y)   # behind it
                draw_blade(d, 62, GROUND - 2)                                      # the sword, planted beside it
                eyes = "up" if 20 <= i <= 28 else "closed"
                mascot(d, x, base_y + (1 if (i // 12) % 2 else 0), sit=True, arms="half", eyes=eyes, look=1)
                draw_prie_dieu(d, x + 14 * S + 2, glow)
                for k in range(6):                                                 # golden motes rise while it prays
                    t = i - 15 - k * 2
                    if glow and 0 <= t < 14:
                        mx_ = x + 14 * S + 8 + ((k * 7) % 15)
                        my_ = GROUND - 28 - t * 3
                        d.rectangle([mx_, my_, mx_ + 1, my_ + 1], fill=mix((255, 215, 90), BG, t / 16))
            frames.append((f, 140))
        return frames

    def backdrop(self, d, view, n):                      # the cathedral from its prayer, candles flickering slower
        draw_cathedral(d, n // 4)

    def overlay(self, d, view, n, length):               # a few drops of red, now and then
        red_drips(d, n, length, ((22, 0.1), (214, 0.6)))


EGG = Blasphemous()
