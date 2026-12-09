"""Small scene pieces shared by several states: walls, hourglass, calendar, bug, confetti, walking."""

import math

from buddy.config import EYE, W
from buddy.render.canvas import GROUND, P, SCENE_Y, pixel_sprite

BRICK, MORTAR, BRICK_TOP = (185, 70, 48), (120, 48, 34), (215, 105, 70)
# pixel hourglass, 5x7, sand running from top to bottom in four steps
HOURGLASS = [["fffff", "gsssg", ".gsg.", "..g..", ".g.g.", "g...g", "fffff"],
             ["fffff", "g...g", ".gsg.", "..s..", ".g.g.", "g.s.g", "fffff"],
             ["fffff", "g...g", ".g.g.", "..s..", ".gsg.", "gsssg", "fffff"],
             ["fffff", "g...g", ".g.g.", "..g..", ".gsg.", "gsssg", "fffff"]]
TUMBLEWEED = ([".ttt.", "t.t.t", "tt.tt", "t.t.t", ".ttt."], [".ttt.", "tt.tt", "t.t.t", "tt.tt", ".ttt."])
DIGITS = {"0": ["kkk", "k.k", "k.k", "k.k", "kkk"], "1": [".k.", "kk.", ".k.", ".k.", "kkk"],
          "2": ["kkk", "..k", "kkk", "k..", "kkk"], "3": ["kkk", "..k", ".kk", "..k", "kkk"],
          "4": ["k.k", "k.k", "kkk", "..k", "..k"], "5": ["kkk", "k..", "kkk", "..k", "kkk"],
          "6": ["kkk", "k..", "kkk", "k.k", "kkk"], "7": ["kkk", "..k", ".k.", ".k.", ".k."],
          "8": ["kkk", "k.k", "kkk", "k.k", "kkk"], "9": ["kkk", "k.k", "kkk", "..k", "kkk"]}


def draw_wall(d, x0, x1, top):
    """A chunky pixel brick wall on the ground from x0 to x1, about `top` px high (3 px grid)."""
    cols, rows = max(1, (x1 - x0 + 1) // P), max(2, top // P)
    y0 = GROUND - rows * P
    for j in range(rows):                                       # from the top: a cap row, then 2 brick rows + mortar
        for i in range(cols):
            if j == 0:
                c = BRICK_TOP
            else:
                course, r = divmod(j - 1, 3)
                c = MORTAR if r == 2 or (i + (2 if course % 2 else 0)) % 5 == 4 else BRICK
            d.rectangle([x0 + i * P, y0 + j * P, x0 + i * P + P - 1, y0 + j * P + P - 1], fill=c)


def draw_hourglass(d, cx, bottom, t):
    """Pixel hourglass standing on `bottom`; t = 0..1 how much sand has run through."""
    rows = HOURGLASS[min(3, int(t * 4))]
    pixel_sprite(d, cx - len(rows[0]) * P // 2, bottom - len(rows) * P, rows)


def draw_calendar(d, x, y, days, lift=0.0, **_):
    """Pixel tear-off calendar (7x8 cells) showing `days` left; lift 0..1 = the top page flapping up."""
    rows = ["rorrror", "rrrrrrr"] + ["ccccccc"] * 6
    rows = [list(r) for r in rows]
    if lift <= 0:                                              # the number, in a tiny pixel font
        digit = DIGITS[str(min(9, max(0, days)))]
        for ry, line in enumerate(digit):
            for rx, ch in enumerate(line):
                if ch == "k":
                    rows[2 + ry][2 + rx] = "k"
    else:                                                      # page lifting: its edge moves up, blank page below
        edge = 7 - min(5, int(lift * 5))
        rows[edge] = list("eeeeeee")
    pixel_sprite(d, x, y, ["".join(r) for r in rows])


def draw_tumbleweed(d, cx, cy, r, ang):
    rows = TUMBLEWEED[int(ang * 2) % 2]
    pixel_sprite(d, cx - 7, cy - 7, rows)


BUG_SPRITE = ["....w.w",                                # a little pixel beetle, facing right
              "..gggg.",
              ".ggggkg",
              "gggggg.",
              ".w.w.w."]
BUG_LEGS = (".w.w.w.", "w.w.w..")                       # alternating legs while it scuttles
BUG_COLORS = {"g": (60, 200, 90), "k": EYE, "w": (175, 175, 180)}

DUST_FADE = ((175, 170, 158), (125, 122, 113), (80, 78, 72))   # one colour per frame of a puff's life
DUST_SPECKS = ((1, 0, 3), (4, 2, 2), (2, 4, 2))                 # (back, up, size px) of each speck at landing


def walk_plan(left, right):
    """One working loop: walk right, stop halfway to use the tool, walk on, look around at the edge, walk back,
    look around again. Each frame is {"x", "dir", "kind": walk|act|look, "k": step within act/look}."""
    plan = []

    def walk(x0, x1, dr):
        dist = abs(x1 - x0)
        ease = [2, 4]                                          # speed up / slow down instead of sliding
        cruise, rest = divmod(dist - 2 * sum(ease), 6)
        x = x0
        for st in ease + [6] * cruise + ([rest] if rest else []) + ease[::-1]:
            x += st * dr
            plan.append({"x": x, "dir": dr, "kind": "walk"})

    def hold(x, dr, kind, n):
        plan.extend({"x": x, "dir": dr, "kind": kind, "k": k} for k in range(n))

    mid = (left + right) // 2
    walk(left, mid, 1)
    hold(mid, 1, "act", 12)
    walk(mid, right, 1)
    hold(right, 1, "look", 8)
    walk(right, left, -1)
    hold(left, -1, "look", 8)
    return plan


def hop_squish(hops, i):
    """Squash before take-off and on landing, stretch while moving fast: pixels for draw_mascot(squish=)."""
    n = len(hops)
    h, prev, nxt = hops[i], hops[i - 1], hops[(i + 1) % n]
    if h == 0 and nxt > 0:
        return 4                                               # crouch to jump
    if h == 0 and prev > 0:
        return 5                                               # land
    if h == 0 and hops[i - 2] > 0:
        return 2                                               # settle
    if h > 0 and h != max(hops):
        return -3                                              # stretched in the air
    return 0


def make_confetti(seed, n, colours):
    import random
    rnd = random.Random(seed)
    return [(rnd.randrange(8, W - 8), rnd.randrange(-80, 0), rnd.choice(colours), rnd.randrange(3, 6),
             rnd.random() * 6.28) for _ in range(n)]


def draw_confetti(d, pieces, i):
    """Falling pieces that sway sideways and flip between square and sliver as they tumble."""
    for cx0, cy0, col, sp, ph in pieces:
        cy = SCENE_Y + (cy0 + i * sp * 2) % (GROUND - SCENE_Y + 40)
        if not SCENE_Y < cy < GROUND:
            continue
        cx = cx0 + int(3 * math.sin(i * 0.6 + ph))
        shape = int(i / 2 + ph) % 3
        w, h = ((3, 3), (4, 1), (1, 4))[shape]
        d.rectangle([cx, cy, cx + w, cy + h], fill=col)


PAPER, PAPER_EDGE, NOTE_C = (236, 232, 220), (160, 155, 142), (250, 170, 40)
PILE_OFFS = (0, 2, -1, 1, -2, 1, 0, 2, -1, 1, 3, -1, 0)


def draw_paper_pile(d, x, size, n=0):
    """Uncommitted work piling up: a stack of papers on the ground, x its left edge; size 1..3. Now and then the
    top sheet lifts in a draught."""
    y = GROUND
    for k in range((4, 8, 13)[size - 1]):
        off, y = PILE_OFFS[k], y - 3
        d.rectangle([x + off, y, x + off + 21, y + 2], fill=PAPER)
        d.line([x + off, y + 2, x + off + 21, y + 2], fill=PAPER_EDGE)
    if size >= 2:                                             # a sticky note poking out
        d.rectangle([x + 18, y + 7, x + 24, y + 10], fill=NOTE_C)
    if size >= 3:                                             # one sheet already slid off
        d.polygon([(x + 24, GROUND - 1), (x + 40, GROUND - 3), (x + 41, GROUND - 1)], fill=PAPER)
    lift = (0, 1, 3, 4, 3, 1)[(n // 2) % 6] if n % 40 < 12 else 0
    d.polygon([(x + 1, y - 1), (x + 22, y - 1 - lift), (x + 22, y + 1 - lift), (x + 1, y + 1)], fill=PAPER)


TREE = ["....s....",                     # a little fir with a star, lights (L) and a trunk; cells of 2 px
        "...sss...",
        "....g....",
        "...gLg...",
        "..ggggg..",
        "...gdg...",
        "..gLgdg..",
        ".ggggLgg.",
        "..gdggg..",
        ".gggLggd.",
        "gLgdgggLg",
        ".ggggdg..",
        "gggLggggg",
        "gdgggLgdg",
        "ggLgggggL",
        "....t....",
        "....t...."]
TREE_C = {"s": (255, 214, 60), "g": (40, 150, 70), "d": (24, 104, 52), "t": (120, 74, 40)}
LIGHTS = ((255, 70, 70), (255, 214, 60), (90, 170, 255), (250, 250, 240))
PRESENTS = (((214, 52, 60), (255, 214, 60)), ((70, 120, 230), (250, 250, 240)), ((120, 60, 170), (255, 170, 60)))


def draw_tree(d, x, ground, blink=0, presents=False, p=2):
    """A Christmas tree (18 px wide, 34 tall) standing on the ground at x; its lights take turns (blink: the
    phase), and presents=True puts three wrapped boxes under it."""
    y = ground - len(TREE) * p
    k = 0
    for ry, row in enumerate(TREE):
        for rx, ch in enumerate(row):
            if ch == ".":
                continue
            if ch == "L":
                c, k = LIGHTS[(k + blink) % len(LIGHTS)], k + 1
            else:
                c = TREE_C[ch]
            d.rectangle([x + rx * p, y + ry * p, x + rx * p + p - 1, y + ry * p + p - 1], fill=c)
    if presents:
        for j, (bx, w, h) in enumerate(((-6, 9, 7), (11, 8, 6), (3, 7, 9))):
            box, ribbon = PRESENTS[j]
            px0 = x + bx
            d.rectangle([px0, ground - h, px0 + w - 1, ground - 1], fill=box)
            d.rectangle([px0 + w // 2 - 1, ground - h, px0 + w // 2, ground - 1], fill=ribbon)     # the ribbon
            d.rectangle([px0, ground - h + h // 2 - 1, px0 + w - 1, ground - h + h // 2], fill=ribbon)
            d.rectangle([px0 + w // 2 - 2, ground - h - 2, px0 + w // 2 + 1, ground - h - 1], fill=ribbon)  # bow


def nap_corner(view):
    """The one thing standing in the narrow corner right of the napping mascot (there's room for one): the Easter
    eggs, else the pile of unpushed papers, the Christmas tree, the snowman, your dog; "" for none. Against a
    limit's wall the wall stands there; listening to music only the snowman does."""
    if view.get("limit") or view.get("egg") or view.get("state") != "idle":
        return ""
    sky = view.get("sky") or {}
    if view.get("music"):
        return "snowman" if sky.get("snowman") else ""
    for key in ("easter", "pile", "tree"):
        if view.get(key):
            return key
    return "snowman" if sky.get("snowman") else "dog" if view.get("dog") else ""


WICKER, WICKER_DK = (204, 158, 92), (146, 102, 56)
EGGS = (((214, 30, 40), (250, 230, 220), "dots"), ((70, 130, 230), (250, 250, 240), "band"),       # (red first: the
        ((214, 30, 40), (255, 210, 70), "zigzag"), ((246, 196, 40), (214, 30, 40), "dots"),        # first egg is red)
        ((80, 178, 90), (250, 250, 240), "band"))


def draw_egg(d, x, y, colour, pattern, kind):
    """A painted egg, 7 x 9 px, top-left at x, y."""
    d.ellipse([x, y, x + 6, y + 8], fill=colour)
    if kind == "dots":
        for px, py in ((2, 2), (4, 4), (2, 6)):
            d.point((x + px, y + py), fill=pattern)
    elif kind == "band":
        d.rectangle([x + 1, y + 4, x + 5, y + 5], fill=pattern)
    else:
        d.line([x + 1, y + 5, x + 2, y + 3, x + 3, y + 5, x + 4, y + 3, x + 5, y + 5], fill=pattern)


def draw_easter_eggs(d, x, ground, n=0):
    """Easter: a wicker basket of painted eggs (x: its left edge, 26 px wide), one red egg on the ground beside it,
    catching the light now and then."""
    d.arc([x + 3, ground - 30, x + 21, ground - 6], 180, 360, fill=WICKER_DK, width=2)      # the handle
    for k, (ex, ey) in enumerate(((5, 19), (10, 21), (14, 18), (8, 16), (13, 15))):      # eggs heaped in it
        colour, pattern, kind = EGGS[k]
        draw_egg(d, x + ex - 1, ground - ey, colour, pattern, kind)
    d.polygon([(x + 2, ground - 11), (x + 22, ground - 11), (x + 19, ground - 1), (x + 5, ground - 1)], fill=WICKER)
    for k, wy in enumerate(range(ground - 9, ground - 1, 3)):                              # the weave
        d.line([x + 4 + k, wy, x + 20 - k, wy], fill=WICKER_DK)
    for wx in range(x + 6, x + 20, 4):
        d.line([wx, ground - 11, wx, ground - 2], fill=WICKER_DK)
    d.rectangle([x + 1, ground - 12, x + 23, ground - 11], fill=WICKER_DK)                # the rim
    draw_egg(d, x + 19, ground - 9, *EGGS[0])                                            # one rolled out
    if n % 24 < 3:                                                                         # a glint
        d.point((x + 21, ground - 7), fill=(255, 250, 240))


PLAID = ((196, 52, 56), (150, 34, 40), (236, 214, 180))         # red, dark red, cream


def draw_blanket(d, x, y, s=6):
    """A plaid blanket draped over the lap of the mascot sitting at x, y (its 14x10 cell box): over its legs and
    down past its sides, its top edge folded over."""
    y0, y1 = y + 7 * s + 2, y + 10 * s - 1
    left, right = x + 2 * s - 3, x + 12 * s + 2
    d.polygon([(left + 2, y0), (right - 2, y0), (right + 3, y1), (left - 3, y1)], fill=PLAID[0])   # (draping out)
    for gx in range(left + 3, right, 10):                         # the checks
        d.rectangle([gx, y0 + 3, gx + 2, y1], fill=PLAID[1])
    d.rectangle([left - 1, y0 + 9, right + 1, y0 + 10], fill=PLAID[2])
    d.rectangle([left + 2, y0, right - 2, y0 + 2], fill=PLAID[2])   # the folded-over edge


MUG, COFFEE, STEAM = (236, 232, 220), (96, 58, 34), (150, 150, 160)


def draw_mug(d, x, ground, phase=0):
    """A mug of coffee on the ground (x: its left edge), steam curling up from it (phase: which way it curls)."""
    d.rectangle([x, ground - 10, x + 7, ground - 1], fill=MUG)
    d.rectangle([x + 1, ground - 10, x + 6, ground - 9], fill=COFFEE)
    d.rectangle([x + 8, ground - 8, x + 10, ground - 4], fill=MUG)
    d.rectangle([x + 8, ground - 7, x + 8, ground - 5], fill=(30, 30, 30))   # (the hole in the handle)
    for k in range(3):
        sx = x + 2 + (k + phase) % 2 * 2
        d.rectangle([sx, ground - 14 - k * 4, sx + 1, ground - 13 - k * 4], fill=STEAM)
