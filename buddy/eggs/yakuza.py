"""Like a Dragon easter egg art: Kamurocho, the karaoke room, the ramen yatai, the Okinawa beach,
the disco, the shiba, Kiryu's colours (and Majima's), and which scene shows when."""

import math
import re

from buddy.config import BG, CREAM, DIM, ORANGE, W, mix
from buddy.eggs.base import Egg
from buddy.render.canvas import GROUND, NOTE_ROWS, S, SCENE_Y, pixel_sprite
from buddy.render.fonts import font
from buddy.render.dogs import draw_dog
from buddy.render.mascot import HAT_COLORS, HATS, OUTFITS, Outfit, draw_mascot

SUIT, SHIRT = (172, 172, 180), (175, 25, 40)        # Kiryu: grey suit, crimson shirt


NEON_PINK, NEON_CYAN, NEON_GOLD = (255, 60, 160), (40, 220, 230), (250, 200, 40)
GATE_RED = (190, 30, 40)


def _glyph(seed):
    """A made-up sign character: 5x5 strokes that read as lettering from afar."""
    rows, v = [], seed * 2654435761
    for r in range(5):
        v = (v * 1103515245 + 12345) & 0x7FFFFFFF
        bits = v >> 8
        rows.append("".join("k" if (bits >> c) & 1 or (r in (0, 2, 4) and c == 2) else "." for c in range(5)))
    return rows


def draw_neon_sign(d, x, y, n_chars, col, on=True, seed=1, vertical=True, p=2):
    """A neon sign: a glowing outline and a few made-up characters."""
    c = col if on else mix(col, BG, 0.65)
    w, h = (5 * p + 6, n_chars * (6 * p) + 4) if vertical else (n_chars * (6 * p) + 4, 5 * p + 6)
    d.rectangle([x, y, x + w, y + h], outline=c, width=2)
    for k in range(n_chars):
        gx, gy = (x + 4, y + 4 + k * 6 * p) if vertical else (x + 4 + k * 6 * p, y + 4)
        pixel_sprite(d, gx, gy, _glyph(seed * 7 + k), {"k": c}, p)


def draw_kamurocho(d, i, dim=False):
    """Kamurocho at night: the street under the gate's arch of red bulbs, buildings plastered with signs,
    billboards, a globe street lamp, trash bags, a wet street. dim: the same, faded, behind a working mascot."""
    f = 0.62 if dim else 0.0

    def c(col, extra=0.0):
        return mix(col, BG, min(1.0, f + extra))
    if not dim:
        d.rectangle([0, SCENE_Y, W, GROUND - 1], fill=(12, 10, 18))
    d.rectangle([60, SCENE_Y + 30, 180, GROUND - 1], fill=c((26, 22, 34)))          # the street beyond the gate
    for fx, fy, col in ((84, 50, NEON_PINK), (98, 44, NEON_GOLD), (140, 48, NEON_CYAN),
                        (152, 42, (60, 200, 90)), (120, 52, GATE_RED), (110, 40, (235, 235, 235))):
        d.rectangle([fx, SCENE_Y + fy - 10, fx + 3, SCENE_Y + fy], fill=c(col, 0.35))  # little signs far away
    for bx, bw in ((0, 58), (182, 58)):                           # buildings on both sides
        d.rectangle([bx, SCENE_Y, bx + bw, GROUND - 1], fill=c((30, 26, 38)))
        for wy in range(SCENE_Y + 30, GROUND - 8, 8):
            for wx in range(bx + 3, bx + bw - 3, 7):
                if (wx * 5 + wy * 3) % 7 < 2:
                    d.rectangle([wx, wy, wx + 2, wy + 2], fill=c((130, 104, 56)))
    flick = dim or (i % 29) not in (6, 8)                         # vertical signs, stacked up the buildings
    for sx, sy, n, col, on in ((4, 2, 4, (240, 150, 40), True), (22, 10, 3, (235, 235, 235), True),
                               (40, 4, 4, NEON_PINK, flick), (186, 22, 3, (235, 235, 235), True),
                               (204, 26, 4, NEON_GOLD, True), (222, 20, 3, NEON_CYAN, True)):
        draw_neon_sign(d, sx, SCENE_Y + sy, n, c(col), on, seed=sx + sy)
    for k, (bx0, col) in enumerate(((186, (40, 170, 90)), (212, (220, 40, 50)))):  # billboards with bulbs on top
        d.rectangle([bx0, SCENE_Y + 2, bx0 + 24, SCENE_Y + 16], fill=c(col))
        pixel_sprite(d, bx0 + 3, SCENE_Y + 5, _glyph(40 + k), {"k": c((245, 245, 245))}, 2)
        for lx in range(bx0 + 2, bx0 + 24, 5):
            d.rectangle([lx, SCENE_Y, lx + 1, SCENE_Y + 1], fill=c((255, 240, 180)))
    ax0, ax1, top = 64, 176, SCENE_Y + 3                          # the gate: an arch of red bulbs on two posts
    for px in (ax0, ax1 - 4):
        d.rectangle([px, SCENE_Y + 16, px + 4, GROUND - 1], fill=c((120, 20, 28)))
        for by in range(SCENE_Y + 18, GROUND - 2, 5):
            d.rectangle([px + 1, by, px + 2, by + 1], fill=c((255, 70, 70)))
    for k in range(0, 113, 4):
        u = k / 112
        ax = ax0 + 2 + int(u * (ax1 - ax0 - 4))
        ay = top + int(14 * (2 * u - 1) ** 2)
        lit = (255, 80, 80) if dim or (k // 4 + i // 6) % 5 else (255, 200, 200)
        d.rectangle([ax - 1, ay - 1, ax + 2, ay + 2], fill=c((150, 20, 30)))
        d.rectangle([ax, ay, ax + 1, ay + 1], fill=c(lit))
    d.rectangle([100, top + 1, 140, top + 10], fill=c((240, 235, 225)))              # the white sign in the middle
    for k in range(3):
        pixel_sprite(d, 103 + k * 12, top + 3, _glyph(60 + k), {"k": c(GATE_RED)}, 1)
    lpx = 178                                                     # a street lamp with round globes
    d.rectangle([lpx, SCENE_Y + 20, lpx + 1, GROUND - 1], fill=c((70, 70, 76)))
    d.rectangle([lpx - 8, SCENE_Y + 22, lpx + 9, SCENE_Y + 22], fill=c((70, 70, 76)))
    for gx, gy in ((lpx - 9, SCENE_Y + 18), (lpx + 8, SCENE_Y + 18), (lpx - 1, SCENE_Y + 15)):
        d.rectangle([gx - 2, gy - 2, gx + 3, gy + 3], fill=c((255, 245, 215)))
    for tx, ty, tw, th, col in ((8, 10, 10, 8, (40, 70, 140)), (16, 7, 9, 7, (34, 32, 36)), (24, 9, 11, 9, (50, 80, 150)),
                                (34, 6, 8, 6, (120, 96, 60))):                    # trash bags and a crate
        d.rectangle([tx, GROUND - ty, tx + tw, GROUND - ty + th], fill=c(col))
    d.rectangle([0, GROUND - 3, W, GROUND - 1], fill=c((34, 30, 40)))              # the wet street, neon in it
    for rx, col in ((10, (240, 150, 40)), (44, NEON_PINK), (100, GATE_RED), (138, GATE_RED), (210, NEON_GOLD)):
        if dim or (i // 8 + rx) % 4:
            d.rectangle([rx, GROUND - 2, rx + 6, GROUND - 2], fill=c(col, 0.45))


YAKUZA_IDLE = ("ramen", "smoke", "karaoke", "beach", "disco")   # idle scenes, taking turns
YAKUZA_BACK = ("street", "ramen", "karaoke", "beach", "disco")  # dimmed behind the mascot while it works (same slots)
YAKUZA_EVERY = 600                               # seconds per scene
CAT = (["k.k......", "kkk.....t", "kkkkkkkkt", ".kkkkkkk.", ".k.k.k.k."],      # a stray cat walking (facing left)
       ["k.k......", "kkk......", "kkkkkkkkt", ".kkkkkkkt", "k.k...k.k"])
CAT_SIT = ["k.k...", "kkk...", "kkk..t", "kkkkkt", "kkkkk."]


_ROT = {"t0": None, "first": 0, "seen": 0.0}     # when the Yakuza theme started, and on which scene
YAKUZA_GAP = 60                                  # a pause this short (between two songs) doesn't restart it


def yakuza_scene(view, now):
    """Which Kamurocho scene to show: each time the theme starts it picks one at random, then moves on to
    the next every ten minutes."""
    import random
    if _ROT["t0"] is None or now - _ROT["seen"] > YAKUZA_GAP:
        _ROT["t0"], _ROT["first"] = now, random.randrange(len(YAKUZA_IDLE))
    _ROT["seen"] = now
    k = _ROT["first"] + int((now - _ROT["t0"]) // YAKUZA_EVERY)
    seq = YAKUZA_IDLE if view["state"] == "idle" else YAKUZA_BACK
    return seq[k % len(seq)]


def _dim(f):
    return lambda col, extra=0.0: mix(col, BG, min(1.0, f + extra))


def draw_karaoke_room(d, i, dim=False):
    """A karaoke box: a TV with lyrics and rhythm circles, a mirror ball, a sofa, drinks on a little table."""
    c = _dim(0.62 if dim else 0.0)
    d.rectangle([0, SCENE_Y, W, GROUND - 1], fill=c((34, 22, 44)))
    for wx in range(6, W, 24):                                    # padded wall panels
        d.rectangle([wx, SCENE_Y, wx + 1, GROUND - 1], fill=c((46, 30, 58)))
    d.rectangle([2, GROUND - 30, 52, GROUND - 14], fill=c((150, 30, 50)))         # the sofa
    d.rectangle([0, GROUND - 16, 58, GROUND - 1], fill=c((118, 22, 40)))
    tx0, ty0, tx1, ty1 = 142, SCENE_Y + 8, 234, SCENE_Y + 54      # the TV
    d.rectangle([tx0 - 3, ty0 - 3, tx1 + 3, ty1 + 3], fill=c((16, 16, 20)))
    for r in range(ty0, ty1, 2):
        d.rectangle([tx0, r, tx1, r + 1], fill=c(mix((30, 60, 165), (110, 40, 150), (r - ty0) / (ty1 - ty0))))
    sung = 6 if dim else (i % 32) * 7 // 32                       # lyrics, turning gold as they're sung
    for k in range(6):
        pixel_sprite(d, tx0 + 6 + k * 14, ty0 + 6, _glyph(80 + k), {"k": c((255, 205, 60) if k < sung else (240, 240, 240))}, 2)
    for k in range(5):
        pixel_sprite(d, tx0 + 13 + k * 14, ty0 + 19, _glyph(90 + k), {"k": c((200, 200, 215))}, 2)
    ry = ty1 - 9                                                  # the rhythm track: circles slide into the ring
    d.rectangle([tx0 + 4, ry + 3, tx1 - 4, ry + 3], fill=c((90, 90, 140)))
    d.rectangle([tx0 + 6, ry - 1, tx0 + 13, ry + 6], outline=c((255, 255, 255)))
    for k, col in enumerate(((255, 80, 120), (80, 220, 255), (255, 210, 60))):
        cx = tx1 - 10 - ((0 if dim else i) * 3 + k * 26) % 78
        hit = cx < tx0 + 16
        d.rectangle([cx, ry, cx + 5, ry + 5], fill=c((255, 255, 255) if hit else col))
    d.rectangle([184, ty1 + 3, 192, GROUND - 16], fill=c((26, 26, 30)))          # its stand
    d.rectangle([118, GROUND - 16, 168, GROUND - 13], fill=c((96, 60, 38)))       # a little table: drinks, a tambourine
    d.rectangle([124, GROUND - 13, 127, GROUND - 1], fill=c((70, 44, 28)))
    d.rectangle([160, GROUND - 13, 163, GROUND - 1], fill=c((70, 44, 28)))
    for gx in (130, 140):
        d.rectangle([gx, GROUND - 24, gx + 5, GROUND - 17], fill=c((150, 200, 230)))
        d.rectangle([gx + 4, GROUND - 28, gx + 4, GROUND - 22], fill=c((255, 80, 120)))
    d.ellipse([150, GROUND - 22, 164, GROUND - 16], outline=c((235, 190, 60)), width=2)
    bx, by = 126, SCENE_Y + 9                                     # the mirror ball, and its light flying round
    d.line([(bx + 4, SCENE_Y), (bx + 4, by - 5)], fill=c((120, 120, 130)))
    d.ellipse([bx - 2, by - 6, bx + 10, by + 6], fill=c((185, 185, 200)))
    for k in range(3):
        d.rectangle([bx + k * 4 - 1, by - 3 + (k % 2) * 4, bx + k * 4, by - 2 + (k % 2) * 4], fill=c((255, 255, 255)))
    if not dim:
        for k, col in enumerate(((255, 90, 170), (80, 220, 255), (255, 220, 80), (255, 255, 255))):
            for j in range(2):
                sx = (k * 61 + j * 120 + (i // 4) * 16) % W          # they hop every few frames (size)
                sy = SCENE_Y + 6 + (k * 17 + j * 29) % 60
                d.rectangle([sx, sy, sx + 1, sy + 1], fill=col)


def draw_yatai(d, i, dim=False):
    """A ramen stall: a roof, noren curtains swaying, red lanterns, a counter and a steaming pot."""
    c = _dim(0.62 if dim else 0.0)
    x0 = 96
    d.rectangle([x0 - 8, SCENE_Y + 4, W, SCENE_Y + 11], fill=c((96, 52, 34)))     # the roof
    d.rectangle([x0 - 10, SCENE_Y + 11, W, SCENE_Y + 13], fill=c((62, 34, 22)))
    for px in (x0 - 2, 233):
        d.rectangle([px, SCENE_Y + 13, px + 3, GROUND - 1], fill=c((82, 48, 30)))
    for k in range(5):                                            # noren, the bottoms swaying
        nx = x0 + 6 + k * 27
        sway = 0 if dim else ((i // 6 + k) % 2)
        d.rectangle([nx, SCENE_Y + 13, nx + 23, SCENE_Y + 27 + sway], fill=c((42, 54, 124)))
        if k == 2:
            pixel_sprite(d, nx + 6, SCENE_Y + 16, _glyph(70), {"k": c((240, 240, 240))}, 2)
    for lx in (182, 212):                                         # red paper lanterns over the counter
        ly = SCENE_Y + 29
        d.line([(lx + 5, SCENE_Y + 27), (lx + 5, ly)], fill=c((40, 30, 26)))
        if not dim:
            d.rectangle([lx - 4, ly - 2, lx + 15, ly + 19], fill=mix((230, 60, 40), BG, 0.8))
        d.rectangle([lx, ly + 1, lx + 11, ly + 16], fill=c((225, 55, 40)))
        d.rectangle([lx + 1, ly, lx + 10, ly + 1], fill=c((40, 30, 26)))
        d.rectangle([lx + 1, ly + 16, lx + 10, ly + 17], fill=c((40, 30, 26)))
        pixel_sprite(d, lx + 3, ly + 5, _glyph(75), {"k": c((40, 20, 20))}, 1)
    d.rectangle([x0 - 12, GROUND - 27, W, GROUND - 24], fill=c((160, 108, 62)))   # the counter
    d.rectangle([x0 - 8, GROUND - 24, W, GROUND - 1], fill=c((112, 70, 42)))
    for px in range(x0, W, 24):
        d.rectangle([px, GROUND - 24, px + 1, GROUND - 1], fill=c((90, 54, 32)))
    d.rectangle([146, GROUND - 36, 170, GROUND - 27], fill=c((150, 150, 158)))    # the pot, steaming
    if not dim:
        for k in range(3):
            t = (i + k * 7) % 21
            d.rectangle([150 + k * 7 + (t // 4) % 2, GROUND - 38 - t * 2, 152 + k * 7 + (t // 4) % 2, GROUND - 37 - t * 2],
                        fill=mix((220, 220, 225), BG, t / 24))


ALOHA, ALOHA_LIT, ALOHA_FLOWER = (190, 36, 42), (225, 90, 85), (240, 205, 180)
WHITE_PANTS, BROWN_SHOES = (222, 220, 212), (110, 70, 42)
BEACH_STARS = [((k * 53 + 11) % W, SCENE_Y + 3 + (k * 37) % 40) for k in range(26)]


def draw_okinawa_beach(d, i, dim=False):
    """Okinawa at night: stars and wispy clouds, utility poles strung with wires, a low house half hidden by
    bushes, a water tank on its stand, a banana palm, and a wide stretch of moonlit sand."""
    c = _dim(0.6 if dim else 0.0)
    for y0, y1, col in ((SCENE_Y, SCENE_Y + 18, (10, 14, 36)), (SCENE_Y + 18, SCENE_Y + 34, (16, 20, 48)),
                        (SCENE_Y + 34, GROUND - 26, (22, 26, 58))):
        d.rectangle([0, y0, W, y1], fill=c(col))
    for cx, cy, cw in ((20, SCENE_Y + 10, 60), (120, SCENE_Y + 6, 46), (150, SCENE_Y + 22, 70)):   # wispy clouds
        d.rectangle([cx, cy, cx + cw, cy + 2], fill=c((30, 34, 66)))
        d.rectangle([cx + 10, cy - 2, cx + cw - 14, cy], fill=c((26, 30, 60)))
    for k, (sx, sy) in enumerate(BEACH_STARS):                    # stars, a few twinkling
        bright = dim or (k % 5) or (i // 4 + k) % 3
        d.rectangle([sx, sy, sx, sy], fill=c((235, 235, 250) if bright else (90, 90, 120)))
    if not dim and 40 <= i < 46:                                  # now and then, a shooting star
        t = i - 40
        sx, sy = 30 + t * 16, SCENE_Y + 4 + t * 3
        d.line([(sx, sy), (sx - 12, sy - 3)], fill=(220, 225, 255), width=1)
    d.polygon([(0, GROUND - 26), (0, GROUND - 36), (70, GROUND - 40), (150, GROUND - 46), (W, GROUND - 50),
               (W, GROUND - 26)], fill=c((20, 34, 28)))           # the hill
    hx = 66                                                        # the low house, mostly roof over the bushes
    d.rectangle([hx, GROUND - 40, hx + 50, GROUND - 30], fill=c((58, 48, 42)))
    d.polygon([(hx - 6, GROUND - 40), (hx + 4, GROUND - 47), (hx + 46, GROUND - 47), (hx + 56, GROUND - 40)],
              fill=c((64, 40, 34)))
    for rx in range(hx - 2, hx + 54, 5):
        d.line([(rx, GROUND - 40), (rx + 3, GROUND - 46)], fill=c((50, 30, 26)))
    d.rectangle([hx + 10, GROUND - 38, hx + 16, GROUND - 33], fill=c((205, 160, 80)))
    tx0 = 188                                                      # the water tank, up on its stand
    for lx in (tx0 + 1, tx0 + 13):
        d.line([(lx, GROUND - 58), (lx, GROUND - 34)], fill=c((70, 72, 80)))
    d.line([(tx0 + 1, GROUND - 46), (tx0 + 13, GROUND - 40)], fill=c((70, 72, 80)))
    d.rectangle([tx0 - 2, GROUND - 68, tx0 + 16, GROUND - 58], fill=c((110, 114, 124)))
    d.rectangle([tx0 - 2, GROUND - 68, tx0 + 16, GROUND - 67], fill=c((140, 144, 154)))
    for k, bx in enumerate(range(-6, W, 14)):                     # dense bushes along the back of the beach
        bh = 9 + (k * 5) % 7
        d.ellipse([bx, GROUND - 26 - bh, bx + 18, GROUND - 22], fill=c((26, 46, 34) if k % 2 else (32, 54, 38)))
    for gx in range(0, W, 4):                                     # tall grass between them, leaning in the breeze
        lean = 0 if dim else ((i // 8 + gx // 4) % 3 == 0)
        d.line([(gx, GROUND - 22), (gx + lean, GROUND - 28 - (gx * 3) % 5)], fill=c((44, 70, 48)))
    for px, top, h in ((44, SCENE_Y + 14, 52), (204, SCENE_Y + 2, 70)):   # utility poles: crossbars, insulators
        d.rectangle([px, top, px + 2, top + h], fill=c((36, 36, 44)))
        d.rectangle([px - 8, top + 4, px + 10, top + 5], fill=c((36, 36, 44)))
        for ix in (px - 7, px + 8):
            d.rectangle([ix, top + 2, ix + 1, top + 3], fill=c((150, 150, 160)))
    for (x0, y0), (x1, y1), sag in ((( -10, SCENE_Y + 30), (37, SCENE_Y + 17), 3), ((52, SCENE_Y + 17), (196, SCENE_Y + 5), 8),
                                    ((212, SCENE_Y + 5), (W + 10, SCENE_Y - 2), 3), ((52, SCENE_Y + 19), (196, SCENE_Y + 7), 10)):
        for t in range(0, 101, 2):                                # wires, running diagonally across the sky
            u = t / 100
            wx = x0 + (x1 - x0) * u
            wy = y0 + (y1 - y0) * u + sag * (1 - (2 * u - 1) ** 2)
            d.rectangle([wx, wy, wx, wy], fill=c((50, 50, 66)))
    px, py = 230, GROUND - 26                                     # a banana palm at the edge, swaying
    for k in range(7):
        d.rectangle([px - k // 3, py - k * 6, px + 2 - k // 3, py + 5 - k * 6], fill=c((64, 54, 42)))
    sway = 0 if dim else (1 if (i // 10) % 2 else -1)
    hx2, hy2 = px - 2, py - 42
    for dx, dy in ((-18, 8), (-12, -4), (0, -10), (10, -4), (14, 9), (-6, 12)):
        d.line([(hx2, hy2), (hx2 + dx + sway, hy2 + dy)], fill=c((28, 64, 40)), width=4)
    d.rectangle([0, GROUND - 22, W, GROUND - 1], fill=c((86, 84, 124)))   # a wide stretch of moonlit sand
    d.rectangle([0, GROUND - 22, W, GROUND - 20], fill=c((66, 64, 96)))
    for k in range(0, W, 7):
        d.rectangle([k + (k * 7) % 5, GROUND - 17 + (k * 3) % 14, k + (k * 7) % 5, GROUND - 17 + (k * 3) % 14],
                    fill=c((118, 116, 156)))


TILES = ((250, 214, 90), (235, 45, 70), (170, 70, 230), (235, 45, 70))   # yellow, red, purple, red
GROUT, WOOD, WOOD_LIT = (44, 14, 44), (104, 50, 34), (150, 82, 50)
SIGN_PINK, SIGN_GLOW = (255, 110, 200), (120, 30, 90)
FLOOR_TOP = GROUND - 20                                           # the dance floor: three rows of tiles
FLOOR_ROWS = ((FLOOR_TOP, FLOOR_TOP + 4), (FLOOR_TOP + 6, FLOOR_TOP + 11), (FLOOR_TOP + 13, GROUND - 1))


def _chevrons(d, c, x0, x1, y0, y1):
    """Gold chevrons on the wall behind the floor, like rooftops stacked up (clipped to the panel)."""
    cx, gold = (x0 + x1) // 2, c((128, 98, 44))
    for top in range(y0 - (x1 - x0) // 2, y1, 7):
        pts = []
        for dx in range(0, (x1 - x0) // 2 + 1):
            y = top + dx
            if y0 <= y <= y1:
                pts += [(cx - dx, y), (cx + dx, y)]
        if pts:
            d.point(pts, fill=gold)


def draw_disco(d, i, dim=False):
    """A disco on a Friday night: a floor of lit tiles rippling out from the middle on every beat, a red neon
    arch over gold chevrons, wooden pillars, a chase of bulbs along the edge of the floor, the FRIDAY NIGHT sign."""
    c = _dim(0.62 if dim else 0.0)
    beat = 0 if dim else i // 4
    d.rectangle([0, SCENE_Y, W, GROUND - 1], fill=c((54, 20, 58)))                # a plum wall: the black suit shows
    _chevrons(d, c, 44, 196, SCENE_Y + 22, FLOOR_TOP - 4)
    for px in (6, 220):                                          # wooden pillars at the sides
        d.rectangle([px, SCENE_Y, px + 13, FLOOR_TOP - 1], fill=c(WOOD))
        d.rectangle([px + 3, SCENE_Y, px + 4, FLOOR_TOP - 1], fill=c(WOOD_LIT))
        d.rectangle([px - 2, FLOOR_TOP - 5, px + 15, FLOOR_TOP - 1], fill=c(WOOD_LIT))
    arch = [(int(32 + 176 * k / 40), SCENE_Y + 20 + int(18 * (2 * k / 40 - 1) ** 2)) for k in range(41)]
    arch = [(32, FLOOR_TOP - 3)] + arch + [(208, FLOOR_TOP - 3)]   # a neon tube, down to the floor at both ends
    d.line(arch, fill=c((120, 20, 40)), width=4)
    d.line(arch, fill=c((255, 80, 80)), width=2)
    for k, bx in enumerate(range(24, 218, 6)):                   # bulbs along the edge of the floor, chasing
        lit = dim or (k + beat) % 3 == 0
        d.rectangle([bx, FLOOR_TOP - 3, bx + 1, FLOOR_TOP - 2], fill=c((255, 226, 150) if lit else (120, 90, 60)))
    for row, (y0, y1) in enumerate(FLOOR_ROWS):
        d.rectangle([0, y0 - 1, W, y1], fill=c(GROUT))
        for col in range(20):                                    # the tiles: rings of colour moving outwards
            ring = abs(col * 2 - 19) // 2
            d.rectangle([col * 12 + 1, y0, col * 12 + 11, y1], fill=c(TILES[(ring - beat + row) % 4]))
    on = dim or i % 32 not in (21, 23)                           # the sign: one word stutters now and then
    for word, wx, lit in (("FRIDAY", 117, True), ("NIGHT", 123, on)):
        anchor = "rm" if wx < 120 else "lm"
        for gx, gy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            d.text((wx + gx, SCENE_Y + 9 + gy), word, fill=c(SIGN_GLOW), font=font(11), anchor=anchor)
        d.text((wx, SCENE_Y + 9), word, fill=c(SIGN_PINK if lit else (110, 50, 90)), font=font(11), anchor=anchor)
    if not dim:                                                  # light off the floor glinting in the air
        for k in range(6):
            v = (beat * 7 + k * 13) * 2654435761 & 0xFFFF
            sx, sy = 24 + v % 192, SCENE_Y + 24 + (v >> 8) % 36
            d.rectangle([sx, sy, sx + 1, sy + 1], fill=(255, 250, 230))


DISCO_WHITE, DISCO_SHIRT, DISCO_COLLAR = (238, 234, 226), (205, 118, 40), (240, 150, 60)
MAJIMA_SUIT, MAJIMA_LAPEL, MAJIMA_SHIRT = (30, 30, 36), (70, 70, 84), (240, 238, 232)


class _DiscoSuit(Outfit):
    jacket = trousers = DISCO_WHITE  # a white double-breasted suit over an orange shirt, its collar out wide
    shoes = (196, 192, 184)

    def body(self, m):
        cell = m.cell
        cell(5, m.top + 3, DISCO_SHIRT, 4, 1)
        cell(6, m.top + 4, DISCO_SHIRT, 2, 1)
        cell(3.5, m.top + 3, DISCO_COLLAR, 1.5, 0.5); cell(9, m.top + 3, DISCO_COLLAR, 1.5, 0.5)
        for bx in (5, 8.5):                                      # two rows of buttons
            for by in (4.6, 5.6):
                cell(bx, m.top + by, (60, 50, 50), 0.5, 0.5)


class _Majima(Outfit):
    jacket = trousers = MAJIMA_SUIT  # a black suit and an open white shirt, an eyepatch and a ponytail
    shoes = (12, 12, 14)

    def body(self, m):
        cell = m.cell
        cell(5, m.top + 3, MAJIMA_SHIRT, 4, 1)
        cell(6, m.top + 4, MAJIMA_SHIRT, 2, 1)
        cell(4.5, m.top + 3, MAJIMA_LAPEL, 0.5, 2); cell(9, m.top + 3, MAJIMA_LAPEL, 0.5, 2)

    def face(self, m):               # the eyepatch over his left eye, its strap across the forehead
        ex, ey = 8 + m.look, m.top + 1
        m.cell(ex - 0.25, ey, (14, 14, 16), 1.75, 2)
        x0, y0 = m.x + (ex - 0.25) * m.s, m.oy + ey * m.s
        m.d.line([(x0, y0 + 1), (x0 - 2 * m.s, m.oy + m.top * m.s)], fill=(14, 14, 16), width=1)

    def finish(self, m):             # the ponytail, down the back of his head
        if not m.look:
            return
        s, y0 = m.s, m.oy + m.top * m.s
        px = m.x + 12 * s - s // 3 if m.look < 0 else m.x + s + s // 3
        m.d.rectangle([px, y0 - 2, px + s - 1, y0 + 3 * s], fill=HAT_COLORS["J"])
        m.d.rectangle([px, y0 + s - 1, px + s - 1, y0 + s], fill=(130, 130, 145))      # the tie


OUTFITS["disco"], OUTFITS["majima"] = _DiscoSuit(), _Majima()
_MAJIMA_HAIR = ['....................', '......JJJJJJJJJ.....', '...JJJJhhhJJJJJJJ...', '..JJJJJJJJhhhJJJJJJ.',
                '.JJJJJJJJJJJJJJJJJJJ', '.J................JJ']
HATS.update({"majima_l": (0, _MAJIMA_HAIR, 2), "majima_r": (0, [r[::-1] for r in _MAJIMA_HAIR], 2)})


def _point(d, x, y, side, col, s=S):
    """An arm thrown up and out at a slant, the finger pointing at the sky (side 1: the right arm)."""
    sx = x + 14 * s if side > 0 else x - s
    hx = x + 15 * s if side > 0 else x - 2 * s
    d.rectangle([sx, y + 1 * s, sx + s - 1, y + 2 * s - 1], fill=col)
    d.rectangle([hx, y, hx + s - 1, y + s - 1], fill=col)
    d.rectangle([hx + (2 if side > 0 else 1), y - 5, hx + (4 if side > 0 else 3), y - 1], fill=ORANGE)


DANCE_S = 4                                                       # the dancers: two-thirds size, the floor wide
DANCE_FEET = GROUND - 6                                           # standing on the middle row of tiles
DANCE_X = (40, 144)                                               # Kiryu, Majima


def disco_moves(i):
    """Both dancers' moves at frame i of 64 (16 beats of 4 frames), as Kiryu's: (dx, dy, kw, point). Majima
    mirrors them. Four bars: the point, the low step, a spin with the arms up, then face to face."""
    b, sub = divmod(i, 4)
    bar, bb = divmod(b, 4)
    kw, point, dx, dy = {"look": 1}, False, 0, 0
    if bar == 0:                                                 # the point: up on the beat, down to the hip
        point = bb % 2 == 0
        kw.update(legs=1 if point else 0, arm_dy=(1, -1) if point else (0, 0), eyes="open")
        dx = (0, -2, 0, 2)[bb] if not point else 0
    elif bar == 1:                                               # low and slinky: knees bent, stepping in
        dx = (0, 3, 6, 3)[bb]
        kw.update(squish=4, legs="ab"[bb % 2] if sub < 2 else "p", arm_dy=(0.5, -0.5) if bb % 2 else (-0.5, 0.5),
                  eyes="closed" if bb == 2 else "open")
    elif bar == 2:                                               # a spin, arms up, a hop on the beat
        kw.update(look=(1, 0, -1, 0)[(i // 2) % 4], arms="up", eyes="happy")
        dy = -2 if sub == 0 else 0
    else:                                                        # face to face, elbows out, then the last point
        if bb < 3:
            dx = (2, 4, 6)[bb]
            kw.update(arms="half", legs="p" if sub < 2 else 0, squish=-2 if sub < 2 else 0, arm_dy=(0, -0.5))
        else:
            point = True
            kw.update(legs=1, arm_dy=(1, -1), eyes="happy")
    return dx, dy, kw, point


SHIBA, SHIBA_DARK, SHIBA_CREAM = (222, 140, 58), (170, 96, 38), (248, 228, 196)


def draw_shiba(d, x, ground, pose="stand", facing=1, step=0, wag=0, ball=False, u=2):
    """A little shiba (a homage to Kiryu's dog pals), in blocks of u px. x: its left edge; ground: where its paws
    rest. pose: stand / trot / sit / lie / hop. facing 1 = right. step: trot leg phase; wag: tail phase."""
    span = 17

    def r(cx, cy, w, h, c):                       # cx, cy in units from the left / from the ground (up)
        if facing < 0:
            cx = span - cx - w
        d.rectangle([x + cx * u, ground - (cy + h) * u, x + (cx + w) * u - 1, ground - cy * u - 1], fill=c)
    lift = 3 if pose == "hop" else 0
    if pose in ("stand", "trot", "hop"):
        body_y, head_y = 4 + lift, 8 + lift
        r(3, body_y, 11, 5, SHIBA)                                   # body
        r(4, body_y, 9, 1, SHIBA_CREAM)                              # belly
        for k, lx in enumerate((4, 6, 10, 12)):                       # legs, cream socks
            up = 1 if pose == "trot" and (k % 2) == (step % 2) else 0
            ln = 4 if pose != "hop" else 3
            r(lx, lift + up, 1, ln - up + (1 if pose == "hop" else 0), SHIBA)
            r(lx, lift + up, 1, 1, SHIBA_CREAM)
    elif pose == "sit":
        body_y, head_y = 2, 9
        r(4, 0, 7, 7, SHIBA)                                         # haunches, sitting up
        r(9, 4, 4, 5, SHIBA)                                         # chest up to the neck
        r(10, 4, 3, 4, SHIBA_CREAM)                                  # cream chest
        r(10, 0, 1, 4, SHIBA); r(12, 0, 1, 4, SHIBA)                 # front legs, straight
        r(10, 0, 1, 1, SHIBA_CREAM); r(12, 0, 1, 1, SHIBA_CREAM)
        r(3, 0, 3, 1, SHIBA_CREAM)                                   # a back paw tucked in front
    else:                                                            # lie: flat, chin down on the paws
        body_y, head_y = 0, 2
        r(3, 0, 11, 4, SHIBA)
        r(13, 0, 4, 1, SHIBA_CREAM)                                  # front paws out
    hx = 11                                                          # the head
    r(hx, head_y, 5, 5, SHIBA)
    r(hx, head_y + 5, 1, 2, SHIBA); r(hx + 3, head_y + 5, 1, 2, SHIBA)   # pointy ears
    r(hx, head_y + 6, 1, 1, SHIBA_DARK); r(hx + 3, head_y + 6, 1, 1, SHIBA_DARK)
    r(hx + 3, head_y, 3, 2, SHIBA_CREAM)                             # cream muzzle...
    r(hx + 1, head_y, 2, 1, SHIBA_CREAM)                             # ...and cheeks
    r(hx + 5, head_y + 1, 1, 1, (30, 24, 24))                        # nose
    eye = (30, 24, 24)
    r(hx + 3, head_y + 3, 1, 1, eye)                                 # eye
    if pose != "lie":
        r(hx - 1, head_y - 1, 3, 1, (200, 40, 40))                   # red collar
    if ball:
        r(hx + 5, head_y - 1, 2, 2, (120, 200, 90))                  # a ball in its mouth
    tx, ty = (0, body_y + 3) if pose != "sit" else (1, 4)            # the curled tail, wagging
    tx += 1 if wag % 2 else 0
    r(tx, ty, 3, 3, SHIBA)
    r(tx + 1, ty + 1, 1, 1, SHIBA_CREAM)
    r(tx + 2, ty - 1 if pose != "sit" else ty, 1, 1, SHIBA)


HEART_ROWS = [".h.h.", "hhhhh", "hhhhh", ".hhh.", "..h.."]


def draw_mic(d, x, y):
    d.line([(x, y + 8), (x + 3, y + 1)], fill=(30, 30, 34), width=3)
    d.rectangle([x + 1, y - 4, x + 6, y + 1], fill=(170, 170, 180))
    d.rectangle([x + 2, y - 3, x + 3, y - 2], fill=(235, 235, 240))


HATS.update({
    "kiryu_r": (0, ['......J..J.JJ.J.....', '....JJJ.JJJJhhJJ....', '...JJJJJJJhhJJhhJJ..', '..JJJJJJhhJJhhJJJJJ.', '.JJJJJhhJJhhJJJJJJJ.', '..JJJJJJJJJJJJJJJJ..', '..J.........J.JJ....'], 2),          # Kiryu: tall, spiky, slicked back (facing right)
    "kiryu_l": (0, ['.....J.JJ.J..J......', '....JJhhJJJJ.JJJ....', '..JJhhJJhhJJJJJJJ...', '.JJJJJhhJJhhJJJJJJ..', '.JJJJJJJhhJJhhJJJJJ.', '..JJJJJJJJJJJJJJJJ..', '....JJ.J.........J..'], 2),
})


class _Suit(Outfit):
    jacket = trousers = SUIT        # Kiryu's grey suit, black shoes
    shoes = (28, 26, 26)

    def body(self, m):              # the jacket hangs open over a crimson shirt
        m.cell(5, m.top + 3, SHIRT, 4, 1)                # just a crimson V at the open neck
        m.cell(6, m.top + 4, SHIRT, 2, 1)
        m.d.rectangle([m.x + 2 * m.s - m.widen, m.y + (m.top + m.bh) * m.s - 4, m.x + 12 * m.s - 1 + m.widen,
                       m.y + (m.top + m.bh) * m.s - 2], fill=(30, 28, 28))          # and a black belt


class _Aloha(Outfit):
    jacket, trousers, shoes = ALOHA, WHITE_PANTS, BROWN_SHOES   # Okinawa: aloha shirt, white trousers

    def body(self, m):              # a red aloha shirt with pale flowers, open at the neck
        d, x, y, oy, s, top, bh, cell, color = m.d, m.x, m.y, m.oy, m.s, m.top, m.bh, m.cell, m.color
        for k, (fx, fy) in enumerate(((2.6, 3.9), (5.2, 5.1), (8.6, 4.2), (10.3, 5.8), (3.4, 6.2), (7.1, 6.6))):
            px, py = x + int(fx * s), oy + int((top + fy) * s)
            if py + 2 > y + (top + bh) * s - 1:
                continue
            d.rectangle([px + 1, py, px + 1, py + 2], fill=ALOHA_FLOWER)          # a little blossom...
            d.rectangle([px, py + 1, px + 2, py + 1], fill=ALOHA_FLOWER)
            d.rectangle([px + 1, py + 1, px + 1, py + 1], fill=(240, 170, 60))
            d.rectangle([px + 3, py + 2, px + 4, py + 3], fill=ALOHA_LIT)          # ...and a leaf
        cell(5.5, top + 3, color, 3, 0.5); cell(6.5, top + 3.5, color, 1, 0.5)
        cell(4.5, top + 3, ALOHA_LIT, 1, 0.5); cell(8.5, top + 3, ALOHA_LIT, 1, 0.5)


OUTFITS["yakuza"], OUTFITS["okinawa"] = _Suit(), _Aloha()

SCENE_LINES = {"karaoke": "Kamurocho · karaoke night", "ramen": "Kamurocho · a late bowl of ramen",
               "smoke": "Kamurocho · a quiet smoke", "beach": "Okinawa · a quiet night on the beach",
               "disco": "Kamurocho · Friday night at the disco"}


class LikeADragon(Egg):
    key, name = "yakuza", "Like a Dragon"
    line = "Back in Kamurocho"
    music = re.compile('yakuza|like\\s*a\\s*dragon|ryu\\s*ga\\s*gotoku|龍が如く|kamurocho|神室町|kiryu|桐生|majima|真島|ichiban\\s*kasuga|春日一番|baka\\s*mitai|ばかみたい|24\\s*-?\\s*hour\\s*cinderella|machine\\s*-?\\s*gun\\s*kiss|judgement\\s*-?\\s*(shinpan|審判)|hidenori\\s*shoji|庄司英徳|takaya\\s*kuroda|黒田崇矢|lost\\s*judgment|judge\\s*eyes|ジャッジアイズ|ロストジャッジメント|infinite\\s*wealth|man\\s*who\\s*erased\\s*his\\s*name|dragon\\s*gaiden|yakuza\\s*kiwami|\\bkiwami\\s*2?\\s*(ost|soundtrack|theme)|dojima|堂島|tojo\\s*clan|東城会|sotenbori|蒼天堀|ijincho|異人町|nishikiyama|錦山|ryuji\\s*goda|郷田龍司|hawaii\\s*pirate|pirate\\s*yakuza|ishin!?\\s*(ost|soundtrack)|kuze|daidoji', re.I)
    programs = re.compile('yakuza|likeadragon|ryugagotoku|lostjudgment|judgment')
    titles = re.compile('^\\W*(yakuza|like\\s*a\\s*dragon|ryu\\s*ga\\s*gotoku|龍が如く|lost\\s*judgment|judgment|judge\\s*eyes)', re.I)
    game_names = {'yakuza0': 'Yakuza 0', 'yakuzakiwami': 'Yakuza Kiwami', 'yakuzakiwami2': 'Yakuza Kiwami 2', 'yakuzalikeadragon': 'Yakuza: Like a Dragon', 'likeadragon8': 'Infinite Wealth', 'likeadragongaiden': 'Like a Dragon Gaiden', 'yakuza3': 'Yakuza 3', 'yakuza4': 'Yakuza 4', 'yakuza5': 'Yakuza 5', 'yakuza6': 'Yakuza 6', 'likeadragonishin': 'Like a Dragon: Ishin!', 'judgment': 'Judgment', 'lostjudgment': 'Lost Judgment'}

    def subtitle(self, view):
        return SCENE_LINES.get(view.get("eggscene"), self.line)

    def scene(self, view, now):
        return yakuza_scene(view, now)

    def outdoor(self, view):                             # the street, the yatai and the beach (not the karaoke or disco)
        return (view.get("eggscene") or "ramen") in ("ramen", "smoke", "street", "beach")

    def starry(self, view):                              # Kamurocho and Okinawa: always night
        return True

    def dress(self, k, view):
        k["hat"] = "kiryu_r" if k.get("look", 0) >= 0 else "kiryu_l"   # slicked back, away from its face
        if view.get("eggscene") == "beach":
            k["outfit"] = "okinawa"                      # Okinawa: the aloha shirt and white trousers
        elif view.get("eggscene") == "disco":
            k["outfit"] = "disco"                        # the disco: the white suit
        k["scarf"] = False                               # Kiryu doesn't do scarves

    def idle(self, st):
        view, mascot, base_y, frames = st.view, st.mascot, st.base_y, []
        sc, dog = view.get("eggscene") or "ramen", view.get("dog")
        for i in range(64):
            def f(d, i=i):
                if sc == "karaoke":                                                     # singing his heart out
                    draw_karaoke_room(d, i)
                    x = 44 + (-2, 0, 2, 0)[(i // 8) % 4]
                    chorus = 32 <= i < 48
                    mascot(d, x, base_y + (1 if (i // 4) % 2 else 0), look=1,
                           eyes="worried" if chorus else "closed",
                           arm_dy=(-1.5 if chorus else 0, -1.5))
                    draw_mic(d, x + 12 * S + 2, base_y + 2 * S)
                    for k in range(2):                                                  # notes drifting up
                        p = ((i + k * 8) % 16) / 16
                        pixel_sprite(d, x + 14 * S + 2 + int(p * 18), base_y + 4 - int(p * 22), NOTE_ROWS[k],
                                     {"y": (255, 205, 60) if p < 0.6 else DIM}, 2)
                elif sc == "ramen":                                                     # a bowl at the yatai
                    draw_kamurocho(d, i, dim=True)
                    draw_yatai(d, i)
                    x = 40
                    if dog:                                                             # your dog, asleep by the stool
                        draw_dog(d, 0, GROUND, dog, "curl", 1, breathe=(i // 8) % 2)
                    lift = 16 <= i < 24 or 44 <= i < 52
                    slurp = 24 <= i < 32 or 52 <= i < 60
                    d.rectangle([x + 3 * S, GROUND - 6, x + 11 * S, GROUND - 4], fill=(60, 40, 30))   # the stool
                    for lx in (x + 4 * S, x + 10 * S):
                        d.rectangle([lx, GROUND - 4, lx + 2, GROUND - 1], fill=(60, 40, 30))
                    mascot(d, x, base_y + (1 if (i // 10) % 2 else 0), sit=True, look=1,
                           eyes="happy" if slurp else "closed" if lift else "open", arm_dy=(0, -1 if lift else 0))
                    bx, by = x + 14 * S + 4, GROUND - 33                                # the bowl, steaming
                    d.rectangle([bx, by, bx + 15, by + 5], fill=(235, 230, 220))
                    d.rectangle([bx, by + 2, bx + 15, by + 3], fill=(200, 40, 40))
                    d.rectangle([bx + 2, by - 1, bx + 13, by], fill=(235, 200, 90))
                    for k in range(2):
                        t = (i + k * 9) % 18
                        d.rectangle([bx + 4 + k * 6, by - 4 - t, bx + 5 + k * 6, by - 3 - t], fill=mix((225, 225, 230), BG, t / 20))
                    hx, hy = x + 13 * S, base_y + 2 * S + 3 * S                         # chopsticks
                    tip = (bx + 6, by - 14) if lift else (bx + 7, by)
                    d.line([(hx, hy - 2), tip], fill=(150, 100, 60), width=1)
                    d.line([(hx + 2, hy - 2), (tip[0] + 2, tip[1])], fill=(150, 100, 60), width=1)
                    if lift:                                                            # noodles on the way up
                        for k in range(3):
                            d.line([(tip[0] + k, tip[1]), (bx + 4 + k * 3, by)], fill=(240, 205, 90))
                    if slurp:
                        d.text((x + 14 * S - 2, base_y + 2 * S + 6), "~", fill=CREAM, font=font(12), anchor="mm")
                elif sc == "disco":                                                     # dancing with Majima
                    draw_disco(d, i)
                    dx, dy, kw, point = disco_moves(i)
                    y = DANCE_FEET - 10 * DANCE_S + dy
                    for who, x, look in (("disco", DANCE_X[0] + dx, kw["look"]), ("majima", DANCE_X[1] - dx, -kw["look"])):
                        k = dict(kw, look=look, s=DANCE_S, outfit=who)
                        if who == "majima":                                             # Majima mirrors him
                            k["arm_dy"] = tuple(reversed(kw.get("arm_dy", (0, 0))))
                            k["hat"] = "majima_r" if look > 0 else "majima_l"
                        else:
                            k["hat"] = "kiryu_r" if look >= 0 else "kiryu_l"
                        draw_mascot(d, x, y, **k)
                        if point:
                            _point(d, x, y + k.get("squish", 0), look, DISCO_WHITE if who == "disco" else MAJIMA_SUIT,
                                   DANCE_S)
                elif sc == "beach":                                                     # Okinawa: sitting on the beach at night
                    draw_okinawa_beach(d, i)
                    x, home, dg = 140, 106, GROUND - 3                                  # Kiryu, the dog's spot, its paws
                    rest = (98, dg - 4)                                                 # where the ball lies between throws
                    pet = 38 <= i < 50
                    throw = i in (12, 13)
                    eyes = "happy" if pet or 50 <= i < 56 else "blink" if i in (6, 7) else "open"
                    arm = (-1.5, 0) if throw else (1, 0) if pet and (i // 3) % 2 else (0.5, 0) if pet else (0, 0)
                    mascot(d, x, base_y + 2 + (1 if (i // 12) % 2 else 0), sit=True, look=-1, eyes=eyes, arm_dy=arm)
                    ball = None
                    if dog:                                                             # your dog races the shiba for it
                        dx_, pose, face = 50, "curl", 1                                 # (and never gets there first)
                        if 12 <= i < 14:
                            pose, face = "stand", -1
                        elif 14 <= i < 24:
                            dx_, pose, face = int(50 - (i - 14) / 9 * 44), "trot", -1
                        elif 24 <= i < 26:
                            dx_, pose = 6, "stand"
                        elif 26 <= i < 38:
                            dx_, pose = int(6 + (i - 26) / 11 * 44), "trot"
                        draw_dog(d, dx_, dg, dog, pose, face, step=i, wag=i if pose != "curl" else 0,
                                 breathe=(i // 8) % 2)
                    if i < 12 or i >= 38:                                               # napping by his side / back home
                        pose = "lie" if i < 12 or i >= 56 else "hop" if 50 <= i < 56 and i % 3 == 0 else "sit"
                        draw_shiba(d, home, dg, pose, 1, wag=i // 2 if pose != "lie" else i // 4)
                        if i >= 38 or i < 11:
                            ball = rest
                    elif i < 14:                                                        # up, as he throws
                        draw_shiba(d, home, dg, "stand", -1, wag=i)
                        ball = (x + 3, base_y + 2 + 3 * S)                              # in his raised hand
                    elif i < 24:                                                        # off down the beach after it
                        t = (i - 14) / 9
                        draw_shiba(d, int(home - t * 80), dg, "trot", -1, step=i, wag=i)
                        if i < 18:                                                      # the ball flies well ahead...
                            u = (i - 13) / 5
                            ball = (int(x + 3 - u * 111), int(base_y + 2 + 3 * S - 150 * u * (1 - u) + u * 36))
                        else:                                                           # ...bounces, rolls to a stop
                            ball = (36 - min(i - 18, 4) * 3, dg - 4 - (5 if i == 18 else 2 if i == 19 else 0))
                    elif i < 26:                                                        # got it
                        draw_shiba(d, home - 80, dg, "stand", -1, wag=i, ball=True)
                    else:                                                               # trotting back, ball in its mouth
                        t = (i - 26) / 11
                        draw_shiba(d, int(home - 80 + t * 80), dg, "trot", 1, step=i, wag=i, ball=True)
                    if ball:
                        d.rectangle([ball[0], ball[1], ball[0] + 3, ball[1] + 3], fill=(120, 200, 90))
                    if 40 <= i < 48:                                                    # a little heart
                        pixel_sprite(d, home + 26, dg - 34 - (i - 40), HEART_ROWS, {"h": (240, 80, 110)}, 2)
                else:                                                                   # a smoke under the gate, and a cat
                    draw_kamurocho(d, i)
                    x = 70
                    if dog:                                                             # your dog, sitting by; up when the cat comes
                        cat_here = 16 <= i < 48
                        draw_dog(d, 18, GROUND, dog, "stand" if cat_here else "sit", 1, wag=i if cat_here else i // 3)
                    puff = 10 <= i < 18 or 42 <= i < 50
                    cat_x = 250 - i * 6 if i < 16 else 154 if i < 48 else 154 + (i - 48) * 6
                    lift = -1.5 if puff else 0                                          # the hand up to his mouth
                    mascot(d, x, base_y, look=1, arm_dy=(0, lift), eyes="closed" if puff else "open")
                    tipx, tipy = x + 12 * S + 2, base_y + int((3 + lift) * S) + 2       # the cigarette, in that hand
                    d.rectangle([tipx, tipy, tipx + 6, tipy + 1], fill=(235, 230, 220))
                    d.rectangle([tipx + 6, tipy, tipx + 7, tipy + 1], fill=(255, 120, 40) if puff or i % 4 < 2 else (190, 70, 30))
                    for k in range(5):                                                  # smoke curling up
                        t = (i + k * 5) % 25
                        sx = tipx + 7 + t // 2 + int(2 * math.sin(t / 3 + k))
                        d.rectangle([sx, tipy - 2 - t * 2, sx + 2 + (t > 12), tipy - t * 2 + (t > 12)],
                                    fill=mix((230, 230, 235), (12, 10, 18), t / 34))
                    if 18 <= i < 24 or 50 <= i < 56:                                    # and a slow exhale
                        r = (i % 32 - 17) * 2
                        d.ellipse([tipx - 2, tipy - r, tipx + 4 + r, tipy + 2], outline=mix((200, 200, 205), (12, 10, 18), 0.4))
                    walking = i < 16 or i >= 48
                    rows = CAT[(i // 2) % 2] if walking else CAT_SIT
                    if i >= 48:
                        rows = [r[::-1] for r in rows]                                  # heading off the other way
                    tail = "t" if walking or (i // 4) % 2 else "."
                    pixel_sprite(d, cat_x, GROUND - 15, [r.replace("t", tail) for r in rows],
                                 {"k": (205, 190, 168), "t": (205, 190, 168)}, 3)
            frames.append((f, 150 if sc == "beach" else 120))         # the disco: 125 beats a minute
        return frames

    def backdrop(self, d, view, n):                      # a dim Kamurocho (or the beach) behind it
        back = view.get("eggscene") or "street"
        if back == "karaoke":
            draw_karaoke_room(d, n, dim=True)
        elif back == "beach":
            draw_okinawa_beach(d, n, dim=True)
        elif back == "disco":
            draw_disco(d, n, dim=True)
        else:
            draw_kamurocho(d, n, dim=True)
            if back == "ramen":
                draw_yatai(d, n, dim=True)


EGG = LikeADragon()
