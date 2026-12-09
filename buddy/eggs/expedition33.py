"""Clair Obscur: Expedition 33 easter egg art: Verso's coat, gold chains and purple sash; Monoco the Gestral with
his bell staff; Esquie in his sunburst; the Monolith with its number; the petals of the Gommage. Homages in the
mascot's own pixel style."""

import math
import re

from buddy.config import BG, W, mix
from buddy.eggs.base import Egg
from buddy.render.canvas import GROUND, S, SCENE_Y, pixel_sprite
from buddy.render.dogs import draw_dog
from buddy.render.mascot import HAT_COLORS, HATS, OUTFITS, Outfit
from buddy.render.scenery import DIGITS

COAT, FUR, GOLD = (36, 36, 42), (178, 178, 186), (226, 178, 70)
SASH, SASH_DK, NAVY, BOOT = (138, 74, 204), (98, 50, 156), (40, 44, 76), (22, 22, 26)
STEEL, STEEL_DK, GRIP = (196, 202, 212), (120, 126, 138), (226, 222, 210)
SKY = ((28, 26, 60), (54, 38, 86), (100, 54, 98), (164, 82, 88), (224, 146, 86))    # dusk, painted in bands
HORIZON = GROUND - 24
MONO, MONO_LIT, NUMBER = (34, 26, 46), (62, 46, 76), (250, 214, 130)
PETALS = ((218, 40, 54), (242, 238, 230))                 # the Gommage: red and white petals, drifting up
HATS.update({                                             # Verso: black waves, a silver streak in the fringe
    "verso_r": (0, ["....JJJJJJJJJJJ.....", "..JJJJJJJJJVVJJJJ...", ".JJJhJJJJJJJVVJJJJ..", "JJJJJJJJJJJJJVvJJJJ.",
                    "JJJhJJJJJJJJJJVVJJJJ", "JJJJJJJJJJJJJJJVvJJJ", "JJJ.JJJ..J.J...JVJJJ"], 2),
})
HATS["verso_l"] = (0, [r[::-1] for r in HATS["verso_r"][1]], 2)
HAT_COLORS.update({"V": (224, 228, 238), "v": (158, 164, 182)})


def shade(c, dim):
    return mix(c, BG, dim) if dim else c


def _box(d, x0, y0, x1, y1, col):
    """A rectangle from fractional edges: at least a pixel, never inside out."""
    x0, y0 = round(x0), round(y0)
    d.rectangle([x0, y0, max(x0, round(x1) - 1), max(y0, round(y1) - 1)], fill=col)


def draw_sky(d, dim=0.0):
    """Dusk over the Continent, in painted bands: indigo above, gold at the horizon."""
    band = (HORIZON - SCENE_Y) / len(SKY)
    for k, c in enumerate(SKY):
        d.rectangle([0, SCENE_Y + int(k * band), W, SCENE_Y + int((k + 1) * band)], fill=shade(c, dim))
    for k, (x0, y0, w) in enumerate(((20, 10, 34), (120, 6, 46), (64, 20, 28), (168, 18, 30))):   # streaks of cloud
        d.rectangle([x0, SCENE_Y + y0, x0 + w, SCENE_Y + y0 + 1], fill=shade(mix(SKY[1 + k % 2], SKY[4], 0.35), dim))


def draw_monolith(d, x, dim=0.0):
    """The Monolith on the horizon, the year's number painted on it."""
    top, bot = SCENE_Y + 3, HORIZON + 2
    for y in range(top, bot):
        t = (y - top) / (bot - top)
        half = int(7 + 4 * t)
        d.line([x - half, y, x + half, y], fill=shade(MONO, dim))
        d.point((x + half - 1, y), fill=shade(MONO_LIT, dim))
    d.line([x - 2, top, x + 1, top - 3, x + 3, top], fill=shade(MONO, dim))          # its broken tip
    for k in range(2):                                                                   # "33", in light
        pixel_sprite(d, x - 6 + k * 7, top + 7, DIGITS["3"], {"k": shade(NUMBER, dim)}, 2)


def draw_land(d, sea=False, dim=0.0):
    """Far hills, then a meadow (or the sea and a shore)."""
    for k, (x0, w, h) in enumerate(((0, 70, 6), (52, 90, 9), (130, 60, 5), (176, 70, 8))):
        d.ellipse([x0, HORIZON - h, x0 + w, HORIZON + h], fill=shade((52, 40, 70), dim))
    if sea:
        d.rectangle([0, HORIZON, W, GROUND - 9], fill=shade((52, 66, 112), dim))
        for k, (x0, y0) in enumerate(((14, 3), (70, 7), (130, 4), (186, 9), (40, 11), (160, 12))):
            d.rectangle([x0, HORIZON + y0, x0 + 12, HORIZON + y0], fill=shade((206, 140, 96), dim))   # sunset on it
        d.rectangle([0, GROUND - 9, W, GROUND - 1], fill=shade((128, 104, 76), dim))
        d.rectangle([0, GROUND - 9, W, GROUND - 8], fill=shade((176, 150, 110), dim))
    else:
        d.rectangle([0, HORIZON, W, GROUND - 1], fill=shade((44, 58, 54), dim))
        for k in range(0, W, 9):                                                         # grass tufts
            gy = HORIZON + 6 + (k * 7) % 14
            d.rectangle([k, gy, k + 1, gy + 2], fill=shade((70, 92, 74), dim))


def draw_petals(d, n, L, count=12, dim=0.0):
    """Petals rising and swaying, red and white: they loop with the GIF."""
    import random
    rnd = random.Random(33)
    band = GROUND - SCENE_Y
    for j in range(count):
        x0, y0, spd = rnd.randrange(W), rnd.randrange(band), rnd.choice((1, 2))
        k = max(1, round(spd * L / band))
        y = GROUND - (y0 + n * band * k / L) % band
        x = (x0 + 6 * math.sin(2 * math.pi * (n / L) * 2 + j)) % W
        c = shade(PETALS[j % 2], dim)
        if (n // 3 + j) % 2:
            d.rectangle([int(x), int(y), int(x) + 2, int(y) + 1], fill=c)
        else:
            d.rectangle([int(x), int(y), int(x) + 1, int(y) + 2], fill=c)


WOOD, WOOD_LIT, KEYS = (60, 34, 30), (96, 56, 42), (236, 232, 222)


def draw_piano(d, x, flame=0):
    """An upright piano seen from the side, its keyboard towards the right, a candle burning on top."""
    d.rectangle([x, GROUND - 46, x + 22, GROUND - 1], fill=WOOD)
    d.rectangle([x + 20, GROUND - 46, x + 22, GROUND - 1], fill=WOOD_LIT)
    d.rectangle([x + 22, GROUND - 28, x + 36, GROUND - 24], fill=WOOD)                    # the keyboard
    d.rectangle([x + 22, GROUND - 29, x + 36, GROUND - 28], fill=KEYS)
    d.rectangle([x + 23, GROUND - 24, x + 25, GROUND - 1], fill=WOOD)                     # a leg
    d.rectangle([x + 18, GROUND - 40, x + 26, GROUND - 34], fill=(230, 220, 196))          # the music, on its stand
    d.rectangle([x + 6, GROUND - 52, x + 8, GROUND - 47], fill=(238, 232, 214))           # the candle
    d.rectangle([x + 6, GROUND - 56 + flame, x + 8, GROUND - 53], fill=(255, 196, 70))
    d.point((x + 7, GROUND - 57 + flame), fill=(255, 244, 200))


def draw_bench(d, x):
    d.rectangle([x, GROUND - 7, x + 60, GROUND - 5], fill=WOOD_LIT)
    for lx in (x + 3, x + 55):
        d.rectangle([lx, GROUND - 5, lx + 2, GROUND - 1], fill=WOOD)


FUR_M, FUR_DK, MASK, RUNE = (232, 232, 236), (184, 184, 194), (200, 36, 42), (24, 20, 22)
ARM_W, ARM_DK, WIRE = (178, 166, 148), (126, 116, 102), (212, 168, 64)
PLAQUE, CHALK, SKIRT, SKIRT_DK = (110, 80, 54), (236, 232, 222), (82, 110, 84), (58, 80, 62)
BAND, BAND_DK, LOG, LOG_DK, LOG_END = (198, 188, 166), (140, 130, 112), (122, 86, 54), (88, 60, 40), (176, 136, 92)
STAFF, BELL, BELL_RIM = (126, 92, 60), (236, 232, 222), (204, 162, 70)


def draw_monoco(d, x, ground, n=0, facing=1, ring=False, u=2):
    """Monoco the Gestral: a white shaggy mane with a tall red mask, a belt of rune tiles, a green ragged skirt,
    wooden arms bound in wire, bandaged legs, logs strapped on his back, and his staff with a bell. x: left edge
    (about 44 px wide with the staff); facing 1: right."""
    span = 21

    def r(cx, cy, w, h, col):
        if facing < 0:
            cx = span - cx - w
        _box(d, x + cx * u, ground - (cy + h) * u, x + (cx + w) * u, ground - cy * u, col)

    for k, cy in enumerate((25, 27, 29)):                                  # the logs, sticking out either side
        r(-1 + k, cy, 19 - k, 2, LOG if k % 2 else LOG_DK)
        r(-1 + k, cy, 1, 2, LOG_END)
        r(17, cy, 1, 2, LOG_END)
    for lx in (5, 10):                                                     # bandaged legs on wooden feet
        r(lx, 0, 3, 8, BAND)
        for by in (1.5, 3.5, 5.5):
            r(lx, by, 3, 0.5, BAND_DK)
        r(lx - 1, 0, 4, 1, ARM_DK)
    r(3, 7, 12, 6, SKIRT)                                                  # the ragged skirt
    for k in range(0, 12, 2):
        r(3 + k, 6, 1, 1, SKIRT)
    for fx in (5, 9, 13):
        r(fx, 7, 1, 5, SKIRT_DK)
    r(3, 12, 12, 3, PLAQUE)                                                # the belt of rune tiles
    for k in range(5):
        r(3.2 + k * 2.4, 12, 0.4, 3, (72, 52, 36))
        r(4.2 + k * 2.4, 13, 1, 1, CHALK)
    bx0, by0 = (x, ground - 29 * u) if facing > 0 else (x + (span - 18) * u, ground - 29 * u)
    mx, my, rx, ry = bx0 + 9 * u, (by0 + ground - 13 * u) / 2, 9 * u, 8 * u
    d.ellipse([bx0, by0, bx0 + 18 * u - 1, ground - 13 * u], fill=FUR_M)    # the mane: white, shaggy
    sx0 = bx0 if facing > 0 else bx0 + 12 * u
    d.ellipse([sx0, by0 + 4 * u, sx0 + 6 * u, ground - 13 * u], fill=FUR_DK)
    for k in range(26):                                                    # tufts all round it
        a = math.pi * (1.15 + 1.7 * k / 25)
        out = 2 + (k % 3)
        tx, ty = mx + (rx + out - 2) * math.cos(a), my + (ry + out - 2) * math.sin(a)
        d.rectangle([int(tx) - 1, int(ty) - 1, int(tx) + 1, int(ty) + 1], fill=FUR_M if k % 4 else FUR_DK)
    for k in range(9):                                                     # and hanging over the belt
        r(1 + 2 * k, 12 + (k % 2) * 0.5, 1, 1.5, FUR_M if k % 3 else FUR_DK)
    r(7.5, 17, 3, 10, MASK)                                                # the tall red mask, runes on it
    r(8.5, 16, 1, 1, MASK)
    for ry in (18.5, 21, 23.5):
        r(8.5, ry, 1, 1.2, RUNE)
    r(0, 7, 2, 7, ARM_W)                                                   # wooden arms, wire round them
    r(16, 7, 2, 7, ARM_W)
    for ax in (0, 16):
        r(ax, 10, 2, 0.6, ARM_DK)
        r(ax, 8, 2, 0.5, WIRE)
        r(ax, 11.5, 2, 0.5, WIRE)
    r(-0.5, 5.5, 3, 2, ARM_W)
    r(16, 6, 3, 2, ARM_W)
    r(18.5, 0, 1, 33, STAFF)                                               # the staff, forked at the top
    r(17, 32, 4, 1, STAFF)
    r(17, 33, 1, 1.5, STAFF)
    r(20, 33, 1, 1.5, STAFF)
    sway = (0, 0.5, 0, -0.5)[n % 4] if ring else 0
    r(20 + sway, 29.5, 0.5, 2.5, (150, 130, 100))                          # its bell, on a cord
    r(19.5 + sway, 27.5, 2, 2, BELL)
    r(19 + sway, 25.5, 3, 2, BELL)
    r(18.5 + sway, 25, 4, 1, BELL_RIM)
    if ring and n % 4 < 2:                                                 # ding
        r(23 + sway, 27, 1, 0.5, CHALK)
        r(23.5 + sway, 25, 1, 0.5, CHALK)


ESQ, ESQ_DK, TAN, MAROON, MAROON_DK = (150, 102, 66), (112, 74, 48), (216, 172, 112), (122, 34, 54), (90, 22, 40)
RAY, RAY_DK, FACE, FACE_DK, MARK, HAND, BEAD = ((236, 186, 80), (184, 132, 52), (244, 240, 230), (222, 218, 208),
                                                 (130, 130, 140), (106, 70, 48), (190, 50, 50))


def draw_esquie(d, x, ground, n=0, lift=0, u=2):
    """Esquie: a big round body in a woven pattern, a maroon banner with gold marks down his front, huge ribbed
    arms, little striped legs, and a white mask in a sunburst of golden rays. x: left edge (54 px wide); lift: how
    high he floats."""
    gy = ground - lift

    def r(cx, cy, w, h, col):
        _box(d, x + cx * u, gy - (cy + h) * u, x + (cx + w) * u, gy - cy * u, col)

    def e(cx, cy, w, h, col):
        d.ellipse([x + int(cx * u), gy - int((cy + h) * u), x + int((cx + w) * u) - 1, gy - int(cy * u) - 1], fill=col)

    for lx in (9, 15):                                                     # little striped legs
        r(lx, 0, 3, 4, TAN)
        r(lx, 1, 3, 1, ESQ_DK)
        r(lx, 3, 3, 1, ESQ_DK)
    e(6, 2, 15, 8, MAROON)                                                 # the bloomers
    e(3, 6, 21, 18, ESQ)                                                   # the round body, its woven pattern
    for k, cy in enumerate((9, 12.5, 16, 19.5)):
        for cx in range(5 + k % 2, 23, 2):
            if 4 < cx < 22 or 10 < cy < 19:
                r(cx, cy, 1, 1, ESQ_DK)
    r(11, 4, 5, 17, MAROON)                                                # the banner, gold marks on it
    r(11, 4, 0.5, 17, RAY_DK)
    r(15.5, 4, 0.5, 17, RAY_DK)
    for cy, rows in ((16, ["..k..", ".k.k.", "kkkkk"]), (11, ["..k..", ".kkk.", "kk.kk", ".kkk.", "..k.."]),
                     (6, ["k.k.k", ".kkk.", "..k.."])):
        pixel_sprite(d, x + 11 * u + 2, gy - (cy + len(rows) * 0.5) * u - 2, rows, {"k": RAY}, 2)
    for side, ax in ((-1, 0), (1, 21)):                                    # the huge ribbed arms
        for k, cy in enumerate(range(9, 22, 2)):
            e(ax, cy, 6, 3, TAN if k % 2 == 0 else ESQ)
        e(ax + 0.5, 6, 5, 4.5, HAND)
        for bx in range(2):
            r(ax + 1.5 + bx * 2, 9.5, 1, 1, BEAD)
    cx, cy = x + 13.5 * u, gy - 27 * u                                     # the sunburst...
    for k in range(16):
        a = 2 * math.pi * k / 16 + 0.1
        ln = (19 if k % 2 == 0 else 14)
        d.line([cx + 9 * math.cos(a), cy + 9 * math.sin(a), cx + ln * math.cos(a), cy + ln * math.sin(a)],
               fill=RAY if k % 2 == 0 else RAY_DK, width=3)
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=FACE)             # ...and the mask, its two halves
    d.pieslice([cx - 10, cy - 10, cx + 10, cy + 10], -90, 90, fill=FACE_DK)
    blink = n % 40 in (17, 18)
    for ex in (-6, 2):
        d.rectangle([cx + ex, cy - 4, cx + ex + 4, cy - 4], fill=MARK)      # its brows
        d.rectangle([cx + ex, cy - 1, cx + ex + 4, cy if not blink else cy - 1], fill=(28, 26, 30))
        d.rectangle([cx + ex + 1, cy + 2, cx + ex + 1, cy + 6], fill=MARK)  # the painted lines under its eyes
    d.rectangle([cx - 1, cy + 6, cx + 1, cy + 7], fill=(28, 26, 30))


def draw_back_sword(d, x, y, look, sit):
    """Verso's sword across his back: the hilt over the back shoulder, beside the head (the blade is hidden)."""
    oy = y + (2 * S if sit else 0)
    side = 1 if look >= 0 else -1                                          # facing right: its back is on the left
    gx, gy = (x + 2 * S + 3 if side > 0 else x + 12 * S - 4), oy + 6       # where the guard sits
    d.line([gx, gy, gx + side * 26, gy + 30], fill=STEEL_DK, width=4)      # the blade, down across the back
    ex, ey = gx - side * 9, gy - 10                                        # the grip, up and out behind the head
    d.line([gx, gy, ex, ey], fill=GRIP, width=3)
    d.line([gx - 5, gy + 4 * side, gx + 5, gy - 4 * side], fill=GOLD, width=3)   # the guard, across it
    d.rectangle([ex - 2, ey - 2, ex + 1, ey + 1], fill=GOLD)               # the pommel


class _Verso(Outfit):
    jacket = COAT                   # his black coat
    jacket_top = 4
    trousers, shoes, shoe_h = NAVY, BOOT, 12

    def body(self, m):
        d, x, s, w = m.d, m.x, m.s, m.widen
        y4 = m.oy + (m.top + 4) * s
        x0, x1 = x + 2 * s - w, x + 12 * s - 1 + w
        d.rectangle([x0 - 2, y4 - 1, x1 + 2, y4 + 3], fill=FUR)            # the grey fur collar, over the shoulders
        d.rectangle([x0 - 2, y4 + 3, x1 + 2, y4 + 3], fill=mix(FUR, COAT, 0.5))
        for tx in (x0 - 2, x1 - 1):
            d.rectangle([tx, y4 - 3, tx + 2, y4 - 1], fill=FUR)
        for k in range(16):                                                # gold chains across the chest
            t = k / 15
            d.rectangle([x + int((3.2 + 7 * t) * s), y4 + 8 + int(5 * math.sin(math.pi * t)),
                         x + int((3.2 + 7 * t) * s) + 1, y4 + 9 + int(5 * math.sin(math.pi * t))], fill=GOLD)
        ys = m.y + (m.top + m.bh) * s - s - 1                              # the purple sash
        d.rectangle([x0, ys, x1, ys + s - 2], fill=SASH)
        d.rectangle([x0, ys + s - 3, x1, ys + s - 2], fill=SASH_DK)

    def arms(self, m):              # a gold band on the front arm
        if m.arms in ("down", "half"):
            front = 12 if m.look >= 0 else 0
            m.cell(front, m.ay + 0.3 + (m.arm_dy[1] if m.look >= 0 else m.arm_dy[0]), GOLD, 2, 0.4)

    def face(self, m):              # locks of hair down the sides of the face
        J = HAT_COLORS["J"]
        back, front = (2, 11.5) if m.look >= 0 else (11, 2)
        m.cell(back, m.top, J, 1, 2.5)
        m.cell(front, m.top, J, 0.5, 1.5)

    def finish(self, m):            # the coat's long skirts, the sash's end hanging at the hip
        if m.sit:
            return
        d, x, s, w = m.d, m.x, m.s, m.widen
        yb = m.y + (m.top + m.bh) * s
        d.rectangle([x + 2 * s - w, yb, x + int(6.6 * s), yb + s + 1], fill=COAT)
        d.rectangle([x + int(7.4 * s), yb, x + 12 * s - 1 + w, yb + s + 1], fill=COAT)
        tx = x + 10 * s if m.look >= 0 else x + 3 * s
        d.rectangle([tx, yb - s + 2, tx + 3, yb + s + 4], fill=SASH)


OUTFITS["expedition33"] = _Verso()

SCENES = ("camp", "esquie")
SCENE_LINES = {"camp": "For those who come after", "esquie": "Out on the Continent with Esquie"}
EVERY = 600                         # seconds per scene


class Expedition33(Egg):
    key, name = "expedition33", "Expedition 33"
    line = "For those who come after"
    music = re.compile(r"lorien\W*testard|expedition\W*33\b|une\W+vie\W+[àa]\W+t\W?aimer|alice\W+duport", re.I)
    programs = re.compile(r"sandfall-win|expedition33")
    titles = re.compile(r"^\W*(clair\W*obscur\W+expedition|expedition\W*33\b)", re.I)

    def subtitle(self, view):
        return SCENE_LINES.get(view.get("eggscene"), self.line)

    def scene(self, view, now):     # the camp at the piano, then out with Esquie: ten minutes each
        return SCENES[int(now // EVERY) % len(SCENES)]

    def outdoor(self, view):        # out on the Continent, under whatever sky
        return True

    def dress(self, k, view):
        k["hat"] = "verso_r" if k.get("look", 0) >= 0 else "verso_l"     # the streak on the side it faces
        k["scarf"] = False                                               # the fur collar keeps him warm

    def behind(self, d, view, x, y, k):
        if k.get("outfit") == "expedition33":
            draw_back_sword(d, x, y, k.get("look", 0), k.get("sit", False))

    def idle(self, st):
        view, mascot, base_y, frames = st.view, st.mascot, st.base_y, []
        sc, dog = view.get("eggscene") or "camp", view.get("dog")
        n_m = 64
        for i in range(n_m):
            def f(d, i=i):
                draw_sky(d)
                draw_monolith(d, 214 if sc == "camp" else 200)
                draw_land(d, sea=sc == "esquie")
                draw_petals(d, i, n_m)
                if sc == "camp":                                   # Verso at the piano, Monoco listening
                    draw_piano(d, 4, flame=(i // 3) % 2)
                    draw_bench(d, 50)
                    keys = (i // 2) % 2
                    lost = 24 <= i < 40                                         # eyes closed, lost in it
                    mascot(d, 40, base_y, sit=True, look=-1, eyes="closed" if lost else "open",
                           arm_dy=(-0.4 * keys, -0.4 * (1 - keys)))
                    for k in range(2):                                          # notes drifting up
                        p = ((i + k * 16) % 32) / 32
                        nx, ny = 34 + int(p * 18) + k * 6, GROUND - 44 - int(p * 22)
                        d.rectangle([nx, ny, nx + 1, ny + 5], fill=(240, 226, 190))
                        d.rectangle([nx - 3, ny + 4, nx, ny + 6], fill=(240, 226, 190))
                    draw_monoco(d, 148, GROUND, i, facing=-1, ring=44 <= i < 52)
                    if dog:
                        draw_dog(d, 188, GROUND, dog, "sit", -1, wag=i // 3)
                else:                                              # out with Esquie, floating, by the sea
                    lift = 3 + int(round(2 * math.sin(2 * math.pi * i / 32)))
                    draw_esquie(d, 6, GROUND - 1, i, lift)
                    if dog:
                        draw_dog(d, 186, GROUND, dog, "sit", -1, wag=i // 3)
                    wave = 20 <= i < 30
                    look = 1 if 42 <= i < 56 else -1                            # a look out at the Monolith
                    mascot(d, 88, base_y + (1 if (i // 8) % 2 else 0), look=look,
                           arms="up" if wave and i % 4 < 2 else "half" if wave else "down",
                           eyes="happy" if wave else "open")
            frames.append((f, 120))
        return frames

    def backdrop(self, d, view, n):                        # the dusk and the Monolith, dimly behind
        draw_sky(d, 0.55)
        draw_land(d, dim=0.55)
        draw_monolith(d, 214, 0.45)

    def overlay(self, d, view, n, length):                 # the petals, drifting up behind it
        draw_petals(d, n, length, count=7, dim=0.25)


EGG = Expedition33()
