"""Metro easter egg art: the Spartan helmet, the Ranger vest, the rifle, the rucksack, the hand-crank charger,
the surface, МЕТРО."""

import math
import re

from buddy.config import W, mix
from buddy.eggs.base import Egg
from buddy.render.canvas import GROUND, P, S, SCENE_Y, pixel_sprite
from buddy.render.dogs import draw_dog
from buddy.render.mascot import OUTFITS, Outfit
from buddy.render.moments import draw_backpack

HELM, HELM_LIT, RIM, SNOUT = (72, 80, 66), (120, 128, 108), (160, 160, 150), (50, 54, 48)
GLASS, GLASS_FOG, SPARTAN_RED = (28, 44, 48), (205, 212, 212), (200, 28, 28)
RANGER, STRAP = (64, 72, 50), (110, 78, 45)


def draw_spartan(d, x, oy, top, look, eyes, fog, s):
    """The Spartan helmet: a gunmetal dome with the red mark, a goggle visor, a respirator with twin filters."""
    def X(c):
        return x + int(c * s)

    def Y(r):
        return oy + int((top + r) * s)
    f = look * 0.5                                               # the face turns a little with the eyes
    for r0, c0_, c1_ in ((-2, 4.5, 9.5), (-1.5, 3.5, 10.5), (-1, 2.5, 11.5), (-0.5, 2, 12)):   # a rounded dome
        d.rectangle([X(c0_), Y(r0), X(c1_) - 1, Y(1.5)], fill=HELM)
    d.rectangle([X(4.5), Y(-2) + 2, X(7), Y(-2) + 3], fill=HELM_LIT)                 # a sheen on top
    d.rectangle([X(3.5), Y(-1.5) + 2, X(4.5), Y(-1.5) + 3], fill=HELM_LIT)
    for rx, ry in ((3, -0.6), (5, -1.3), (9.6, -1.3), (11.3, -0.6), (2.5, 0.6), (11.5, 0.6)):   # rivets
        d.rectangle([X(rx), Y(ry), X(rx) + 1, Y(ry) + 1], fill=HELM_LIT)
    zx, zy = X(7 + f), Y(-1.6)                                   # the red Spartan mark, a jagged bolt
    d.line([(zx - 7, zy), (zx + 1, zy + 6), (zx - 2, zy + 6), (zx + 7, zy + 13)], fill=SPARTAN_RED, width=3)
    d.rectangle([X(2), Y(1), X(3) - 1, Y(4.5)], fill=HELM)       # cheek guards
    d.rectangle([X(11), Y(1), X(12) - 1, Y(4.5)], fill=HELM)
    c0, c1 = 3 + f, 11 + f                                        # the goggle visor: a metal rim, dark glass
    d.rectangle([X(c0) - 2, Y(1) - 2, X(c1) + 1, Y(3) + 1], fill=RIM)
    d.rectangle([X(c0), Y(1), X(c1) - 1, Y(3) - 1], fill=mix(GLASS, GLASS_FOG, fog))
    for rx in range(X(c0) + 2, X(c1) - 1, 8):                     # rivets along the rim
        d.rectangle([rx, Y(1) - 2, rx + 1, Y(1) - 1], fill=HELM)
    if fog < 0.5:
        if eyes not in ("closed", "peek", "happy"):                # eyes, just glinting behind the glass
            for ex in (4 + look, 8 + look):
                d.rectangle([X(ex) + 1, Y(1.5), X(ex) + 3, Y(2.5)], fill=(80, 110, 112))
        d.line([(X(c0) + 5, Y(3) - 2), (X(c0) + 11, Y(1) + 1)], fill=(110, 140, 148), width=2)   # a reflection
    sx0 = 5 + f                                                   # the respirator, with a filter either side
    d.rectangle([X(sx0), Y(3), X(sx0 + 4) - 1, Y(4.7)], fill=SNOUT)
    for gy in (Y(3.5), Y(4.1)):
        d.rectangle([X(sx0) + 3, gy, X(sx0 + 4) - 4, gy], fill=(95, 98, 100))
    small, big = (sx0 - 1.4, sx0 + 4.0) if look >= 0 else (sx0 + 4.0, sx0 - 2.4)
    d.rectangle([X(small), Y(3.4), X(small + 1.3) - 1, Y(4.9)], fill=(44, 46, 44))          # a small filter...
    d.rectangle([X(big), Y(3.0), X(big + 2.4) - 1, Y(5.4)], fill=FILTER_BIG)                  # ...and a big green one
    for ry in range(Y(3.0) + 2, Y(5.4) - 1, 3):
        d.rectangle([X(big) + 1, ry, X(big + 2.4) - 2, ry], fill=(120, 142, 80))
    d.rectangle([X(big + 2.4) - 2, Y(3.0) + 1, X(big + 2.4) - 1, Y(5.4) - 1], fill=(60, 74, 40))


METRO_FONT = {**{}, "М": ["k...k", "kk.kk", "k.k.k", "k...k", "k...k"], "Е": ["kkkkk", "k....", "kkkk.", "k....", "kkkkk"],
              "Т": ["kkkkk", "..k..", "..k..", "..k..", "..k.."], "Р": ["kkkk.", "k...k", "kkkk.", "k....", "k...."],
              "О": [".kkk.", "k...k", "k...k", "k...k", ".kkk."]}


def draw_metro_sign(d):
    """МЕТРО in the top left corner, the М in red like the Moscow metro's sign."""
    tx = 8
    for k, ch in enumerate("МЕТРО"):
        pixel_sprite(d, tx, SCENE_Y + 5, METRO_FONT[ch], {"k": SPARTAN_RED if k == 0 else (235, 230, 215)})
        tx += 6 * P


POUCH, POUCH_LIT, BUCKLE = (50, 56, 38), (92, 100, 68), (160, 160, 150)
FILTER_BIG = (90, 112, 58)
CROW = (["k...k", ".k.k.", "..k.."], [".....", "kk.kk", "..k.."])


def draw_ranger_vest(d, x, oy, y, top, bh, look, widen, s):
    """A tactical vest over the Ranger jacket: shoulder straps, three pouches with buckles, a belt."""
    vy0, vy1 = oy + (top + 5) * s, y + (top + bh) * s - 1
    for sx in (x + 3 * s, x + 10 * s):                           # shoulder straps
        d.rectangle([sx, vy0, sx + 3, max(vy0, vy1 - 3)], fill=STRAP)    # (flat out at a wall: no strap to see)
    for k, cx in enumerate((3.4, 6.2, 9.0)):                     # pouches
        px = x + int(cx * s)
        d.rectangle([px, vy0 + 3, px + int(1.8 * s), vy0 + 3 + int(1.4 * s)], fill=POUCH)
        d.rectangle([px, vy0 + 3, px + int(1.8 * s), vy0 + 4], fill=POUCH_LIT)
        d.rectangle([px + int(0.9 * s) - 1, vy0 + 5, px + int(0.9 * s), vy0 + 6], fill=BUCKLE)
    d.rectangle([x + 2 * s - widen, vy1 - 3, x + 12 * s - 1 + widen, vy1], fill=(42, 42, 36))   # belt and buckle
    d.rectangle([x + 7 * s - 3, vy1 - 3, x + 7 * s + 2, vy1], fill=BUCKLE)


GUN_LINE, STEEL, BARREL, MAG = (16, 16, 14), (96, 98, 104), (146, 148, 154), (58, 58, 62)
GUN_WOOD, GUN_WOOD_LIT = (112, 64, 32), (138, 82, 42)
# The rifle standing up, muzzle at the top, in 2 px blocks: (x, y, w, h, colour) in blocks; the magazine is on the right.
RIFLE = ((2, 0, 1, 9, BARREL), (1, 2, 3, 1, STEEL),                       # barrel, front sight
         (3, 6, 1, 3, STEEL),                                              # gas tube
         (1, 9, 3, 5, GUN_WOOD), (1, 9, 1, 5, GUN_WOOD_LIT),               # wooden handguard
         (1, 14, 3, 6, STEEL),                                             # receiver
         (4, 15, 1, 3, MAG), (5, 17, 1, 3, MAG),                           # the curved magazine
         (1, 20, 3, 7, GUN_WOOD), (1, 20, 1, 7, GUN_WOOD_LIT))             # wooden stock
RIFLE_W, RIFLE_H = 7, 27


def draw_rifle_upright(d, x, y, flip=False, p=2):
    """The rifle standing upright, top-left at (x, y), each part outlined in black; flip: the magazine on the left."""
    def box(bx, by, w, h, col, grow=0):
        if flip:
            bx = RIFLE_W - bx - w
        d.rectangle([x + (bx - grow) * p, y + (by - grow) * p, x + (bx + w + grow) * p - 1, y + (by + h + grow) * p - 1],
                    fill=col)
    for part in RIFLE:                                            # the outline first, a block all round
        box(*part[:4], GUN_LINE, grow=1)
    for part in RIFLE:
        box(*part)


def draw_back_rifle(d, x, y, look, sit=False):
    """The rifle strapped upright to the outside of the rucksack, its muzzle up past the helmet, magazine out."""
    top = y + (2 if sit else 0) * S
    bottom = top + 5 * S + 4                                      # the stock rests at the bottom of the pack
    ry = bottom - RIFLE_H * 2
    if look > 0:
        draw_rifle_upright(d, x + 2 * S - 22, ry, flip=True)
    elif look < 0:
        draw_rifle_upright(d, x + 12 * S + 6, ry)
    else:                                                         # face on: over the left shoulder, behind it
        draw_rifle_upright(d, x + 2 * S - 8, ry, flip=True)


RUCK = ((116, 108, 70), (86, 80, 52), (140, 132, 88))          # canvas khaki: body, pocket, flap
BEDROLL, BEDROLL_TIE = (104, 108, 116), (52, 46, 36)


def draw_rucksack(d, x, y, look, sit=False):
    """A Ranger's rucksack on its back, a rolled blanket strapped across the top (y: the body's top, squish in)."""
    draw_backpack(d, x, y, look, sit, cols=RUCK)
    top = y + (2 if sit else 0) * S + 4
    if look:
        x0 = x + 2 * S - 21 if look > 0 else x + 12 * S - 3
        x1 = x0 + 23
    else:                                                        # face on: its ends peek out past the shoulders
        x0, x1 = x + 2 * S - 5, x + 12 * S + 4
    d.rounded_rectangle([x0, top - 9, x1, top - 2], 3, fill=BEDROLL)
    for tx in (x0 + 5, x1 - 7):
        d.rectangle([tx, top - 9, tx + 1, top - 2], fill=BEDROLL_TIE)


CHARGER, CHARGER_LIT, GAUGE = (78, 82, 70), (112, 118, 100), (20, 24, 22)
CRANK = ((0, -6), (5, -3), (5, 3), (0, 6), (-5, 3), (-5, -3))   # the handle's knob round the pivot, a turn in six


def charger_level(i):
    """How charged the hand-crank charger is at frame i of 64: cranked up over frames 52..13, then running down."""
    t = (i - 52) % 64
    return min(1.0, t / 14) if t < 26 else max(0.0, 1 - (t - 26) / 30)


def draw_charger(d, x, y, turn, charge, side=1):
    """A hand-crank charger held in front (x, y: its top-left): a box with a gauge, a bulb glowing as it charges,
    and the crank on its outer side (side 1: the right), its knob at step `turn` (None: resting)."""
    d.rectangle([x - 1, y - 1, x + 14, y + 11], fill=GUN_LINE)                    # the box, outlined
    d.rectangle([x, y, x + 13, y + 10], fill=CHARGER)
    d.rectangle([x, y, x + 13, y + 1], fill=CHARGER_LIT)
    d.rectangle([x + 2, y + 4, x + 9, y + 7], fill=GAUGE)                         # the gauge filling up
    if charge > 0.05:
        d.rectangle([x + 3, y + 5, x + 3 + int(5 * charge), y + 6], fill=mix((60, 90, 40), (120, 220, 90), charge))
    bx, by = (x + 10 if side > 0 else x + 1), y - 5                             # the bulb on top
    lit = mix((70, 64, 40), (255, 226, 120), charge)
    if charge > 0.6:                                                             # glowing
        d.rectangle([bx - 2, by - 2, bx + 4, by + 4], fill=mix(lit, (40, 44, 40), 0.55))
    d.rectangle([bx - 1, by - 1, bx + 3, by + 3], fill=GUN_LINE)
    d.rectangle([bx, by, bx + 2, by + 2], fill=lit)
    px, py = (x + 15 if side > 0 else x - 2), y + 5                             # the crank
    kx, ky = CRANK[turn % 6] if turn is not None else CRANK[3]
    kx *= side
    d.line([(px, py), (px + kx, py + ky)], fill=GUN_LINE, width=3)
    d.line([(px, py), (px + kx, py + ky)], fill=BARREL, width=1)
    d.rectangle([px + kx - 1, py + ky - 1, px + kx + 2, py + ky + 2], fill=GUN_WOOD)


def draw_ruins(d, col, tower=True, sign=True, base=None):
    """A ruined skyline: broken blocks, a tall spire snapped near the top, a red metro M on a pole."""
    base = GROUND - 1 if base is None else base
    for bx, bw, bh, notch in ((0, 26, 30, 6), (30, 18, 20, 4), (52, 34, 38, 9), (92, 22, 26, 5), (118, 30, 34, 7),
                              (156, 20, 22, 4), (182, 16, 18, 3), (222, 20, 28, 6)):
        d.rectangle([bx, base - bh, bx + bw, base], fill=col)
        d.rectangle([bx + bw // 3, base - bh - notch, bx + bw // 3 + 5, base - bh], fill=col)   # broken top
        d.rectangle([bx + bw - 6, base - bh - notch // 2, bx + bw - 3, base - bh], fill=col)
    if tower:                                                     # the spire, its tip snapped and leaning
        tx = 204
        d.rectangle([tx - 7, base - 46, tx + 7, base], fill=col)
        d.rectangle([tx - 4, base - 62, tx + 4, base - 46], fill=col)
        d.rectangle([tx - 1, base - 74, tx + 1, base - 62], fill=col)
        d.line([(tx, base - 74), (tx + 5, base - 80)], fill=col, width=2)
    if sign:                                                      # a red M on a pole
        px = 172
        d.rectangle([px, base - 34, px + 1, base], fill=mix(col, (140, 140, 140), 0.3))
        pixel_sprite(d, px - 4, base - 44, METRO_FONT["М"], {"k": SPARTAN_RED}, 2)


def draw_surface(d, i, n):
    """The surface, Metro-style: a misty dusk, ruins, a dead tree, a wreck, mud and snow, fog drifting by."""
    for y0, y1, c in ((SCENE_Y, SCENE_Y + 22, (92, 102, 98)), (SCENE_Y + 22, SCENE_Y + 42, (108, 116, 110)),
                      (SCENE_Y + 42, GROUND, (122, 128, 120))):              # light fog: the mascot stands out dark
        d.rectangle([0, y0, W, y1], fill=c)
    draw_ruins(d, (70, 78, 74), base=GROUND - 12)
    for k, fy in enumerate((SCENE_Y + 36, SCENE_Y + 50)):        # drifting fog, seamless over the loop
        off = (i * (1 + k)) % 64
        for fx in range(-64 + off, W, 64):
            d.rectangle([fx, fy, fx + 38, fy + 2], fill=(140, 146, 138))
    tr = (30, 30, 28)                                            # a dead tree
    d.rectangle([14, SCENE_Y + 12, 17, GROUND - 1], fill=tr)
    for (ax, ay, bx2, by2) in ((16, SCENE_Y + 30, 4, SCENE_Y + 16), (16, SCENE_Y + 24, 30, SCENE_Y + 8),
                               (16, SCENE_Y + 40, 34, SCENE_Y + 28), (8, SCENE_Y + 21, 2, SCENE_Y + 12),
                               (26, SCENE_Y + 14, 34, SCENE_Y + 10)):
        d.line([(ax, ay), (bx2, by2)], fill=tr, width=2)
    wx = 186                                                      # a rusted wreck, sunk in the mud
    d.rectangle([wx, GROUND - 20, wx + 44, GROUND - 6], fill=(92, 60, 40))
    d.rectangle([wx + 8, GROUND - 28, wx + 32, GROUND - 20], fill=(80, 52, 36))
    d.rectangle([wx + 11, GROUND - 26, wx + 19, GROUND - 21], fill=(30, 34, 34))
    d.rectangle([wx + 22, GROUND - 26, wx + 29, GROUND - 21], fill=(30, 34, 34))
    for whx in (wx + 4, wx + 32):
        d.rectangle([whx, GROUND - 9, whx + 8, GROUND - 4], fill=(26, 26, 26))
    d.rectangle([0, GROUND - 6, W, GROUND - 1], fill=(46, 46, 38))   # mud, snow patches, a puddle
    for sx, sw in ((40, 18), (122, 26), (200, 14)):
        d.rectangle([sx, GROUND - 6, sx + sw, GROUND - 5], fill=(170, 172, 168))
    d.rectangle([140, GROUND - 4, 176, GROUND - 2], fill=(118, 128, 124))
    for k, (cy, ph) in enumerate(((SCENE_Y + 16, 0), (SCENE_Y + 26, 32))):   # crows, flapping across
        cx = -12 + ((i + ph) % n) * (W + 24) // n
        pixel_sprite(d, cx, cy + (1 if (i // 2) % 2 else 0), CROW[(i // 2 + k) % 2], {"k": (22, 22, 22)}, 2)


class _Ranger(Outfit):
    jacket = RANGER                 # a Ranger's jacket under a tactical vest
    jacket_top = 5                  # (under the Spartan helmet, its chin shows)
    trousers, shoes, shoe_h = (92, 98, 76), (66, 50, 36), 8     # worn field trousers tucked into leather boots

    def body(self, m):
        draw_ranger_vest(m.d, m.x, m.oy, m.y, m.top, m.bh, m.look, m.widen, m.s)

    def arms(self, m):              # a steel plate on the front shoulder
        if m.arms not in ("up", "crossed"):
            px0 = 11.5 if m.look >= 0 else 0
            m.cell(px0, m.ay - 0.5 + (m.arm_dy[1] if m.look >= 0 else m.arm_dy[0]), HELM, 2.5, 1)

    def face(self, m):              # the Spartan helmet
        draw_spartan(m.d, m.x, m.oy, m.top, m.look, m.eyes, m.fog, m.s)


OUTFITS["metro"] = _Ranger()


class Metro(Egg):
    key, name = "metro", "Metro"
    line = "Up on the surface · mind your filter"
    music = re.compile('metro\\W*(20(33|34|35|39)|last\\s*light|exodus|redux|awakening)|omelchuk|омельчук|метро\\W*20(33|34|35|39)', re.I)
    programs = re.compile('metro')
    titles = re.compile('^\\W*metro\\W*(2033|2034|2035|2039|last\\s*light|exodus|redux|awakening)', re.I)
    game_names = {'metro2033': 'Metro 2033', 'metroll': 'Metro: Last Light', 'metroexodus': 'Metro Exodus', 'metro2039': 'Metro 2039', 'metroawakening': 'Metro Awakening'}

    def outdoor(self, view):
        return True                                      # up on the surface, in whatever the sky does

    def dress(self, k, view):
        k["hat"] = ""                                    # the helmet is the hat

    def behind(self, d, view, x, y, k):                  # the rucksack, the rifle strapped to it
        if k.get("outfit") != "metro":
            return
        draw_rucksack(d, x, y, k.get("look", 0), k.get("sit", False))
        draw_back_rifle(d, x, y, k.get("look", 0), k.get("sit", False))

    def idle(self, st):
        mascot, base_y, frames = st.mascot, st.base_y, []
        x = 66
        n_m = 64
        for i in range(n_m):
            def f(d, i=i):
                draw_surface(d, i, n_m)
                if st.view.get("dog"):                                                  # your dog, keeping it company
                    draw_dog(d, 174, GROUND, st.view["dog"], "sit", -1, wag=i // 3)
                fog = (min(0.75, i / 20) if i < 16 else max(0.0, 0.75 * (1 - (i - 16) / 9)) if i < 26
                       else 0.12 * (1 + math.sin(i / 3)))                               # misting up, wiped clear
                look = -1 if 36 <= i <= 50 else 1                                       # turns to watch the crows
                cranking = i < 14 or i >= 52                                            # winding the charger up
                arm = 0.3 if cranking and i % 6 >= 3 else 0
                bob = 1 if (i // 8) % 2 else 0
                mascot(d, x, base_y + bob, look=look, fog=fog, arm_dy=(arm, 0) if look < 0 else (0, arm))
                cx = x + 12 * S + 4 if look > 0 else x + 2 * S - 18                     # in the front hand
                draw_charger(d, cx, base_y + 3 * S + bob + int(arm * S), i if cranking else None, charger_level(i),
                             side=look)
                if 16 <= i <= 25:                                                       # wiping the visor with a glove
                    gx = x + int((3 + (i - 16) * 0.9) * S)
                    d.rectangle([gx, base_y + S, gx + S + 2, base_y + 3 * S], fill=RANGER)
            frames.append((f, 120))
        return frames

    def backdrop(self, d, view, n):                      # МЕТРО, over a dim ruined skyline
        draw_ruins(d, (34, 38, 36))
        draw_metro_sign(d)


EGG = Metro()
