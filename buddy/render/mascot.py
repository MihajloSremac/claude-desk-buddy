"""The mascot: body, eyes, arms, legs, hats, headphones, outfits, and the props it carries.

Outfits and some hats belong to the easter eggs (buddy/eggs/): each egg puts its Outfit in OUTFITS and its
hats in HATS / HAT_COLORS when it is imported. draw_mascot only knows the hooks, not the games."""

from buddy.config import BG, BLUE, CREAM, EYE, GREEN, ORANGE, YELLOW, mix
from buddy.render.canvas import BODY_H, P, S, pixel_sprite
from buddy.render.frame import drawing

HAT_COLORS = {"R": (225, 30, 40), "W": CREAM, "Y": YELLOW, "B": BLUE, "G": GREEN,
              "P": (255, 135, 0), "g": (40, 150, 60), "k": EYE,
              "h": (95, 95, 112), "J": (40, 40, 48)}                          # hair, and its gloss
# Drawn in half-cells over the 20-half-cell-wide body; `sink` rows overlap the body's top row (no eyes there).
HATS = {
    "santa":    (0, ["..............RRR.WW", "..........RRRRRRRRWW", "......RRRRRRRRRR....",
                     "...RRRRRRRRRRRRRR...", "WWWWWWWWWWWWWWWWWWWW", "WWWWWWWWWWWWWWWWWWWW"], 2),
    "birthday": (5, ["....Y....", "...BBB...", "...GGG...", "..BBBBB..", "..GGGGG..", ".BBBBBBB.", "YYYYYYYYY"], 1),
    "newyear":  (5, ["....W....", "...YYY...", "...RRR...", "..YYYYY..", "..RRRRR..", ".YYYYYYY.", "WWWWWWWWW"], 1),
    "pumpkin":  (4, [".....gg.....", ".PPPPggPPPP.", "PPPkPPPPkPPP", "PPPPPPPPPPPP", "PPkkkkkkkkPP", ".PPPPPPPPPP."], 0),
}
HEADPHONES = ["......bbbbbbbbbbbb......",     # 3 px pixels, 24 wide: the body spans pixels 2..21
              "....bbhhhhhhhhhhhhbb....",
              "...bh..............hb...",
              "..bh................hb..",
              ".bb..................bb.",
              ".b....................b.",
              "cck..................kcc",
              "cpk..................kpc",
              "cpk..................kpc",
              "cpk..................kpc",
              "cck..................kcc"]
PHONE_C = {"b": (120, 120, 135), "h": (185, 185, 200), "c": (45, 45, 55), "p": (235, 110, 150), "k": (25, 25, 30)}


SCARF, SCARF_DARK = (60, 140, 255), (30, 75, 175)


class Outfit:
    """How an easter egg dresses the mascot. draw_mascot calls the hooks at fixed points of its drawing order:
    body (after the jacket) → arms (after the arms) → face (after the eyes) → finish (after the legs).
    Each hook gets `m`, the body being drawn: m.d, m.x, m.y, m.oy (top, moved by squish), m.s (cell size),
    m.top / m.bh (body rows), m.widen, m.look, m.eyes, m.fog, m.sit, m.arms, m.ay (arm row), m.arm_dy,
    m.color, and m.cell(cx, cy, colour, w, h) to fill cells."""
    jacket = None       # colour of a jacket over the lower body, and of the arms (None: no jacket)
    jacket_top = 3      # body row where the jacket starts
    sleeves = None      # arm colour when it isn't the jacket's (steel arms...)
    trousers = None     # leg colour (None: the mascot's own)
    shoes = None        # colour of the bottom of each leg
    shoe_h = 3          # how far up the leg it goes (px): taller for boots

    def body(self, m):
        pass

    def arms(self, m):
        pass

    def face(self, m):
        pass

    def finish(self, m):
        pass


OUTFITS = {}            # outfit name → Outfit, filled in by the easter eggs


class _Body:
    """What an Outfit hook needs to know about the mascot being drawn."""
    def __init__(self, **kw):
        self.__dict__.update(kw)
WALK_LIFT = {"a": (0, 2), "b": (1, 3)}    # walk poses: which legs are lifted ("p" = passing, all down)


def draw_mascot(d, x, y, legs=0, eyes="open", look=0, arms="down", sit=False, squash=0, s=S,
                hat="", tired=0, yawn=False, squish=0, arm_dy=(0, 0), color=ORANGE, scarf=False, shades=False,
                hat_dx=0, outfit="", phones=False, fog=0.0):
    """x,y = top-left of the 14x10 cell box; ground is at y + 10*s.
    legs: 0 standing, 1 spread, or a walk pose "a" / "p" / "b" (lifted legs step towards `look`).
    squish: pixels; > 0 squashes the body down and wider, < 0 stretches it up and thinner. The feet stay put.
    arm_dy: (left, right) arm nub offsets in cells, for swinging arms. arms: "down", "half", "up" or "crossed".
    outfit: a name in OUTFITS (the easter eggs' clothes; fog 0..1 is for a visor that mists up).
    phones: headphones on."""
    oy = y + squish                                              # the upper body moves, the legs don't

    def cell(cx, cy, c, w=1, h=1):
        d.rectangle([x + cx * s, oy + cy * s, x + (cx + w) * s - 1, oy + (cy + h) * s - 1], fill=c)

    top = 2 if sit else 0
    top += squash
    bh = BODY_H - squash
    widen = max(0, squish) // 2 - max(0, -squish) // 3
    d.rectangle([x + 2 * s - widen, oy + top * s, x + 12 * s - 1 + widen, y + (top + bh) * s - 1], fill=color)  # body
    o = OUTFITS.get(outfit)
    m = _Body(d=d, x=x, y=y, oy=oy, s=s, top=top, bh=bh, widen=widen, look=look, eyes=eyes, fog=fog, sit=sit,
              arms=arms, arm_dy=arm_dy, color=color, cell=cell)
    arm_c = o.jacket if o and o.jacket else color
    if arm_c != color:                                          # a jacket over the lower body
        jt = o.jacket_top
        d.rectangle([x + 2 * s - widen, oy + (top + jt) * s, x + 12 * s - 1 + widen, y + (top + bh) * s - 1], fill=arm_c)
        o.body(m)                                               # shirt, vest, belt...
        arm_c = o.sleeves or arm_c
    ay = top + (1 if arms == "up" else 2 if arms == "half" else 3)
    if arms == "up":
        cell(0, ay - 1, arm_c, 1, 2); cell(13, ay - 1, arm_c, 1, 2)
        cell(1, ay, arm_c); cell(12, ay, arm_c)
    elif arms == "crossed":                                     # folded over the chest, hands showing
        sleeve = mix(arm_c, BG, 0.3)
        cell(2, ay + 1, sleeve, 7, 1); cell(9, ay + 1, color, 2, 1)
        cell(5, ay + 2, sleeve, 7, 1); cell(3, ay + 2, color, 2, 1)
    else:
        cell(0, ay + arm_dy[0], arm_c, 2, 2)                    # arm nubs ("left": the right arm is busy elsewhere)
        if arms != "left":
            cell(12, ay + arm_dy[1], arm_c, 2, 2)
    m.ay = ay
    if o:
        o.arms(m)
    ey = top + 1
    if yawn:
        eyes = "closed"
        if not scarf:                                           # in a scarf it yawns into the scarf instead
            cell(6, top + 4, EYE, 2, 2)                         # wide-open mouth
    for n, ex in enumerate((4 + look, 8 + look)):
        e = ("closed" if n == 0 else "open") if eyes == "peek" else eyes
        if e == "open":
            cell(ex, ey, EYE, 1, 2)
        elif e == "up":
            cell(ex, ey, EYE, 1, 1)
        elif e == "blink":
            cell(ex, ey + 1, EYE)
        elif e == "closed":
            cell(ex - 1, ey + 1, EYE, 2, 1)
        elif e == "happy":                                   # ^ ^
            cell(ex - 1, ey + 1, EYE); cell(ex, ey, EYE); cell(ex + 1, ey + 1, EYE)
        elif e == "worried":
            cell(ex, ey, EYE, 1, 2)
            cell(ex + (-1 if ex < 7 else 1), ey - 1 if top else ey, EYE)
        if tired >= 2 and e in ("open", "up", "blink"):
            cell(ex, ey + 2, mix(ORANGE, BG, 0.45))             # bags under the eyes
    if o:
        m.eyes = eyes                                           # (a yawn closes them)
        o.face(m)                                               # helmets, masks
    if shades and eyes in ("open", "up", "blink", "worried"):    # cool in the heat
        for lx in (3 + look, 7 + look):                         # two lenses and a bridge, each with a glint
            cell(lx, ey, EYE, 3, 2)
            d.rectangle([x + lx * s + 2, oy + ey * s + 2, x + lx * s + 4, oy + ey * s + 3], fill=CREAM)
        cell(6 + look, ey, EYE, 1, 1)
    if scarf:                                                    # warm in the cold: a striped scarf
        sy = oy + (top + 3) * s + s // 2                          # a gap below the eyes, wrapped round the middle
        x0, x1 = x + 2 * s - widen - 1, x + 12 * s - 1 + widen + 1
        d.rectangle([x0, sy, x1, sy + s - 1], fill=SCARF)         # blue: stands out against the orange body
        if yawn:                                                  # the jaw opening pushes the scarf out a little,
            d.rectangle([x + 5 * s, sy - 1, x + 9 * s - 1, sy + s + 1], fill=SCARF)
            d.rectangle([x + 6 * s, oy + (top + 3) * s - 1, x + 8 * s - 1, sy - 2], fill=EYE)   # and the yawn peeks over it
        for sx in range(x0 + 9, x1 - 3, 15):                      # wide darker stripes
            d.rectangle([sx, sy, sx + 3, sy + s - 1], fill=SCARF_DARK)
        tx = x0 + 3 if look >= 0 else x1 - 3 - s                  # the end hangs down at the back, with a fringe
        d.rectangle([tx, sy + s, tx + s - 1, sy + 2 * s + 1], fill=SCARF)
        d.rectangle([tx, sy + s + 3, tx + s - 1, sy + s + 5], fill=SCARF_DARK)
        for fx in range(tx, tx + s, 2):
            d.rectangle([fx, sy + 2 * s + 2, fx, sy + 2 * s + 3], fill=SCARF)
    if not sit:
        ly = y + (top + bh) * s                                   # legs hang from the body to the ground
        xs = (3, 5, 8, 10) if legs in (0, "a", "b", "p") else (2, 4, 9, 11)
        lifted = WALK_LIFT.get(legs, ())
        step = (1 if look >= 0 else -1) * (s // 2)
        for k, lx in enumerate(xs):
            lift = s // 2 if k in lifted else 0
            dx = step if k in lifted else 0
            leg_c = o.trousers if o and o.trousers else color
            d.rectangle([x + lx * s + dx, ly, x + (lx + 1) * s - 1 + dx, y + 10 * s - 1 - lift], fill=leg_c)
            if o and o.shoes:
                d.rectangle([x + lx * s + dx, y + 10 * s - o.shoe_h - lift, x + (lx + 1) * s - 1 + dx,
                             y + 10 * s - 1 - lift], fill=o.shoes)
    if o:
        o.finish(m)
    if phones:                                                  # headphones: a band arching clear of the head,
        pixel_sprite(d, x + 2 * s - 6, oy + top * s - 12, HEADPHONES, PHONE_C)   # chunky cups over the ears
    if hat in HATS:
        off, rows, sink = HATS[hat]
        hp = s / 2                                              # half-cells: odd sizes (helpers, s=3) round
        u = lambda k: round(k * hp)                             # to whole pixels, so the hat still fits the head
        hx, hy = x + 2 * s + u(off) + hat_dx, oy + top * s + u(sink) - u(len(rows))
        for ry, row in enumerate(rows):
            for rx, ch in enumerate(row):
                if ch != ".":
                    d.rectangle([hx + u(rx), hy + u(ry), hx + u(rx + 1) - 1, hy + u(ry + 1) - 1], fill=HAT_COLORS[ch])
PROP_COLORS = {"p": (235, 120, 150), "y": (250, 200, 0), "t": (225, 185, 135), "k": (20, 20, 19),
               "w": (240, 236, 224), "g": (60, 200, 90), "b": (50, 120, 240), "s": (175, 175, 180)}
PROPS = {
    "pencil":    [".p.", "yyy", "yyy", "yyy", "yyy", "yyy", "ttt", ".t.", ".k."],
    "terminal":  ["wwwwwwww", "wkkkkkkw", "wkgkkkkw", "wkkgkkkw", "wkgkgggw", "wkkkkkkw", "wwwwwwww"],
    "magnifier": [".www...", "w...w..", "w...w..", "w...w..", ".www...", "....tt.", ".....tt"],
    "globe":     ["..bbb..", ".bgbgb.", "bggbbgb", "bbbbbbb", "bgbbggb", ".bggbb.", "..bbb.."],
    "wrench":    [".s...s.", ".ss.ss.", "..sss..", "...s...", "...s...", "...s...", "...s..."],
    "coffee":    [".w..w...", "..w..w..", "........", "wwwwww..", "wttttwww", "wttttw.w", "wttttwww", "wttttw..", ".wwww..."],
}


def prop_rows(name, frame=0, k=None):
    """The prop's sprite for this frame. k = step of the 'using it' action, or None while walking."""
    rows = list(PROPS.get(name) or [])
    if name == "coffee" and (frame // 2) % 2:                  # steam drifts
        rows[0], rows[1] = rows[1], rows[0]
    if k is None:
        return rows
    if name == "terminal":                                     # typing: the command line grows, cursor blinks
        typed = min(3, k // 3)
        cells = ["g"] * typed + (["g" if k % 2 == 0 else "k"] if typed < 3 else [])
        rows[4] = "wkgk" + "".join(cells + ["k"] * (3 - len(cells))) + "w"
    elif name == "globe":                                      # spinning: the land slides round
        out = []
        for r in rows:
            inner = [c for c in r if c != "."]
            sh = k % len(inner)
            inner = inner[sh:] + inner[:sh]
            it = iter(inner)
            out.append("".join(c if c == "." else next(it) for c in r))
        rows = out
    elif name == "wrench" and (k // 2) % 2:                    # a quarter turn back and forth
        rows = ["".join(r[j] for r in reversed(rows)) for j in range(len(rows[0]))]
    return rows


def draw_prop(d, name, mx, my, look, s=S, dx=0, dy=0, rows=None, frame=0, at=None):
    if drawing.flash is not None and 0 <= drawing.index - drawing.flash < 4:
        return                                  # thunder! both arms fly up, so the tool isn't in its hand
    """Draw a prop held in the mascot's front hand (mascot box top-left at mx,my).
    dx/dy nudge it; `rows` replaces the sprite; `at` = (x, y) places it absolutely."""
    rows = rows or prop_rows(name, frame)
    if not rows:
        return
    w, h = len(rows[0]), len(rows)
    if look < 0:
        rows = [r[::-1] for r in rows]
    px = mx + 14 * s + 1 if look >= 0 else mx - w * P - 1
    py = my + 5 * s - h * P
    px, py = (at if at else (px + (dx if look >= 0 else -dx), py + dy))
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != ".":
                d.rectangle([px + rx * P, py + ry * P, px + rx * P + P - 1, py + ry * P + P - 1], fill=PROP_COLORS[ch])
