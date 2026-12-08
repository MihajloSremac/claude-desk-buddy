"""Drawing the moments (buddy/moments.py decides when): a bird on its head, a UFO, a shooting star, and the
season's leaves, blossoms and fireflies. All of it loops: a GIF ends where it began."""

import math
import random

from buddy.config import CREAM, EYE, W, YELLOW, mix
from buddy.render.canvas import GROUND, S, SCENE_Y, pixel_sprite
from buddy.render.mascot import HATS

BIRD_C = {"b": (150, 112, 82), "r": (244, 112, 50), "y": YELLOW, "k": EYE, "l": (90, 70, 56)}
BIRD = {"sit":  ["...bbb.", "..bbbky", "bbbbrr.", ".bbbrr.", "..bbr..", "...l.l."],    # a round little robin
        "peck": [".......", "...bb..", "bbbbbb.", ".bbrrbk", "..brr.y", "...l.l."],    # facing right
        "up":   [".b..b..", "..bbbb.", "..bbbky", "bbbrr..", "..rr...", "......."],   # flying: wings up...
        "down": [".......", "...bbb.", "bbbbbky", "..brr..", ".bb.b..", "......."]}   # ...and down
UFO = ["...ccc...", "..cccc..", ".sssssss.", "sLsLsLsLs", ".sssssss."]
UFO_C = {"c": (150, 215, 225), "s": (175, 178, 190), "L": YELLOW, "l": (120, 95, 30)}
BEAM = (96, 118, 70)
LEAF_C = ((214, 122, 40), (190, 70, 36), (226, 168, 52))
PETAL_C = ((246, 176, 196), (250, 214, 224))
FIREFLY, FIREFLY_GLOW = (240, 255, 150), (150, 185, 60)
FIREWORK_C = ((255, 70, 70), (255, 214, 60), (90, 170, 255), (110, 235, 120), (240, 110, 255), (255, 150, 40))
ROCKET, RISE, BURST = (255, 228, 170), 6, 16                 # a rocket climbs for RISE frames, bursts for BURST


def draw_fireworks(d, n, L, area):
    """New Year's fireworks: rockets climb from the ground and burst into rings of sparks that spread, droop and fade,
    one after another in their own colours. area: (x0, y0, x1, y1) where they burst. Loops seamlessly."""
    rnd = random.Random(2027)
    x0, y0, x1, y1 = area
    count = max(3, L // 16)
    for b in range(count):
        start = b * L // count + rnd.randrange(max(1, L // count // 3))
        cx, cy = rnd.randrange(x0, x1), rnd.randrange(y0, y1)
        col, sparks, size = FIREWORK_C[b % len(FIREWORK_C)], rnd.choice((12, 14, 16)), rnd.choice((18, 22, 26))
        turn = rnd.random()
        t = (n - start) % L
        if t < RISE:                                            # the rocket, its trail behind it
            ry = int(GROUND - (GROUND - cy) * (t + 1) / RISE)
            d.rectangle([cx, ry, cx + 1, ry + 2], fill=ROCKET)
            d.rectangle([cx, ry + 4, cx + 1, ry + 5], fill=mix(ROCKET, (20, 20, 19), 0.6))
            continue
        k = t - RISE
        if k >= BURST:
            continue
        a = k / BURST
        r = size * (1 - (1 - a) ** 2.2)                         # fast out, then slowing
        c = mix(col, (20, 20, 19), max(0.0, a - 0.35) / 0.65)   # fading towards the night
        if k < 2:                                               # the bang
            d.rectangle([cx - 2, cy - 2, cx + 2, cy + 2], fill=(255, 250, 230))
        inner = mix(c, (255, 250, 230), 0.45)                   # a second, lighter ring inside the first
        for ring, rr, n_s, colour in ((0, r, sparks, c), (1, r * 0.55, sparks // 2, inner)):
            for s in range(n_s):
                ang = 2 * math.pi * (s + turn + ring * 0.5) / n_s
                px, py = cx + rr * math.cos(ang), cy + rr * math.sin(ang) + 9 * a * a      # (they droop as they fall)
                sz = 2 if a < 0.75 else 1
                d.rectangle([int(px), int(py), int(px) + sz - 1, int(py) + sz - 1], fill=colour)
                if ring == 0 and 0.1 < a < 0.7:                 # a short tail behind each spark
                    tx, ty = cx + rr * 0.8 * math.cos(ang), cy + rr * 0.8 * math.sin(ang) + 9 * a * a * 0.8
                    d.rectangle([int(tx), int(ty), int(tx) + 1, int(ty)], fill=mix(c, (20, 20, 19), 0.45))


def draw_bird(d, x, y, pose="sit", facing=1, p=2):
    rows = BIRD[pose]
    if facing < 0:
        rows = [r[::-1] for r in rows]
    pixel_sprite(d, x, y, rows, BIRD_C, p)


def head_top(x, y, sit=False, squish=0, hat="", hat_dx=0, s=S):
    """Where something can perch on the mascot drawn at x, y: (centre x, top y) of its head, or of its hat."""
    top_y, cx = y + squish + (2 if sit else 0) * s, x + 7 * s
    if hat in HATS:
        off, rows, sink = HATS[hat]
        u = lambda k: round(k * s / 2)                        # (half-cells, as draw_mascot draws hats)
        top_y += u(sink) - u(len(rows))
        cols = [i for i, ch in enumerate(rows[0]) if ch != "."]
        cx = x + 2 * s + u(off) + hat_dx + (u(cols[0]) + u(cols[-1] + 1)) // 2
    return cx, top_y


def bird_on_head(d, x, y, kw, napping, n, L):
    """The bird moment, on the mascot just drawn at x, y. Napping: it flies in, sits a while, and is startled
    away by the stretch. Awake: it rides along, now and then pecking."""
    cx, ty = head_top(x, y, kw.get("sit", False), kw.get("squish", 0), kw.get("hat", ""), kw.get("hat_dx", 0))
    face = -1 if kw.get("look", 0) < 0 else 1
    px, py = cx - 7, ty - 11                                  # sitting: 14 px wide, 12 tall (its feet on the hat)
    if not napping:
        draw_bird(d, px, py - (2 if n % 14 == 6 else 0), "peck" if n % 14 in (10, 11) else "sit", face)
        return
    t = n / L
    if t < 0.08 or t >= 0.6:
        return
    if t < 0.15:                                              # gliding down from the top right
        a = (t - 0.08) / 0.07
        bx, by = px + int((1 - a) * 70), py - int((1 - a) ** 2 * 30)
        draw_bird(d, bx, by, "up" if n % 2 else "down", -1)
    elif t < 0.5:                                             # sitting, looking about, pecking at the hat
        k = int((t - 0.15) / 0.35 * 40)
        draw_bird(d, px, py, "peck" if k % 10 in (6, 7) else "sit", -1 if (k // 10) % 2 else 1)
    else:                                                     # the stretch: away it goes
        a = (t - 0.5) / 0.1
        draw_bird(d, px + int(a * 60), py - int(a * 40), "up" if n % 2 else "down", 1)
        if a < 0.3:
            d.text((px + 10, py - 4), "!", fill=YELLOW)


def draw_ufo(d, mx, my, n, L, aside=False):
    """A UFO stopping over the napping mascot (mx: its centre, my: the top of its head). aside: no sky over its
    head (an easter egg's scene): it stops off to one side instead and shines its beam down to the ground."""
    t = n / L
    if not 0.15 <= t < 0.42:
        return
    hover_x, hover_y = mx - 13, SCENE_Y + 1
    if aside:
        hover_x = mx + 52 if mx < W // 2 else mx - 80
        my = GROUND - 2
    if t < 0.22:                                              # swooping in from the right
        a = (t - 0.15) / 0.07
        x, y = hover_x + int((1 - a) * 90), hover_y + int(math.sin(a * math.pi) * 4)
    elif t < 0.34:                                            # hovering, bobbing, beam on while it peeks
        x, y = hover_x, hover_y + (1 if (n // 3) % 2 else 0)
        if 0.24 <= t < 0.31:                                  # a beam of light down onto its head
            d.polygon([(x + 9, y + 15), (x + 18, y + 15), (x + 24, my + 2), (x + 3, my + 2)], fill=BEAM)
            for j in range(3):                                # specks floating up it
                sy = my - ((n * 3 + j * 7) % max(1, my - y - 16))
                d.rectangle([x + 9 + j * 4, sy, x + 10 + j * 4, sy + 1], fill=(220, 240, 170))
    else:                                                     # and off, up and away
        a = (t - 0.34) / 0.08
        x, y = hover_x + int(a * 40), hover_y - int(a * a * 30)
    lights = {"L": YELLOW if (n // 2) % 2 else UFO_C["l"]}
    rows = UFO if (n // 2) % 2 else [r.replace("L", "l") for r in UFO]
    pixel_sprite(d, x, y, rows, {**UFO_C, **lights}, 3)


def draw_shooting_star(d, n, L):
    """Twice a loop, a streak across the night sky on the right (the clock is on the left)."""
    for t0 in (0.3, 0.78):
        k = n - int(t0 * L)
        if not 0 <= k < 7:
            continue
        hx, hy = 228 - k * 12, SCENE_Y + 4 + k * 5
        for j in range(5):                                    # the tail, fading
            tx, ty = hx + j * 5, hy - j * 2
            d.line([tx, ty, tx + 5, ty - 2], fill=mix(CREAM, (17, 17, 17), j / 5), width=2 if j < 2 else 1)
        d.rectangle([hx - 1, hy - 1, hx + 1, hy + 1], fill=(255, 255, 235))


def _cyc(v0, n, L, span, speed):
    k = max(1, round(speed * L / span))
    return (v0 + n * span * k / L) % span


def season_layer(d, view, n, L, frame_ms):
    """Leaves, blossoms or fireflies drifting through the scene, in front of the mascot; napping, they keep to
    the sky right of the clock."""
    kind = view.get("season")
    if not kind:
        return
    rnd = random.Random(23)
    band = GROUND - SCENE_Y
    per_s = frame_ms / 1000                                   # the same pace whatever the frame rate

    x_lo = 128 if view.get("clock") else 0                  # napping: the open sky right of the clock
    span = W - x_lo

    if kind in ("autumn", "spring"):
        count, fall = (6, 10) if kind == "autumn" else (8, 8)
        for j in range(count):
            x0, y0, ph = rnd.randrange(span), rnd.randrange(band), rnd.random() * 6.3
            yy = _cyc(y0, n, L, band, fall * per_s)
            x = x_lo + (x0 + 6 * math.sin(2 * math.pi * max(1, round(L * per_s / 3)) * n / L + ph) - yy * 0.3) % span
            y = SCENE_Y + yy
            if kind == "autumn":
                c = LEAF_C[j % 3]
                w, h = (6, 4) if (n // max(1, round(0.4 / per_s)) + j) % 2 else (4, 6)    # tumbling
                d.rectangle([x, y, x + w - 1, y + h - 1], fill=c)
                d.rectangle([x + w - 2, y, x + w - 1, y + 1], fill=mix(c, (60, 40, 20), 0.5))   # the stem
            else:
                d.rectangle([x, y, x + 3, y + 2], fill=PETAL_C[j % 2])
                d.point((x + 3, y), fill=(255, 236, 242))
    elif kind == "fireflies":
        for j in range(7):
            x0, y0, ph = x_lo + rnd.randrange(6, span - 6), rnd.randrange(SCENE_Y + 6, GROUND - 6), rnd.random() * 6.3
            cyc = max(1, round(L * per_s / 4))
            x = x0 + 8 * math.sin(2 * math.pi * cyc * n / L + ph)
            y = y0 + 5 * math.sin(2 * math.pi * cyc * 2 * n / L + ph * 2)
            glow = math.sin(2 * math.pi * cyc * n / L + j * 1.7)
            if glow > 0.2:
                if glow > 0.5:                                # at its brightest, a little halo
                    d.rectangle([x - 2, y, x + 3, y + 1], fill=FIREFLY_GLOW)
                    d.rectangle([x, y - 2, x + 1, y + 3], fill=FIREFLY_GLOW)
                d.rectangle([x, y, x + 1, y + 1], fill=FIREFLY)


PACK, PACK_DK, PACK_FLAP, STRAP = (132, 98, 62), (98, 72, 46), (166, 126, 82), (70, 52, 34)


def draw_backpack(d, x, y, look, sit=False, squish=0, front=False, s=S, cols=(PACK, PACK_DK, PACK_FLAP)):
    """A bulging backpack for a nearly full context window: behind the body (front=False), then its straps over
    the shoulders (front=True). It sits on the side the mascot faces away from; seen face on (turning round), it's
    hidden behind the body: both straps and a sliver of it past each shoulder. cols: body, pocket, flap."""
    pack, pocket, flap = cols
    top = y + squish + (2 if sit else 0) * s + 4
    sides = (-1,) if look > 0 else (1,) if look < 0 else (-1, 1)
    for side in sides:
        if front:                                             # a strap down the shoulder
            sx = x + 2 * s + 3 if side < 0 else x + 12 * s - 6
            d.rectangle([sx, top - 4, sx + 3, top + 2 * s], fill=STRAP)
            continue
        if not look:                                          # face on: just its edges peek out
            x0 = x + 2 * s - 4 if side < 0 else x + 12 * s - 3
            d.rounded_rectangle([x0, top - 3, x0 + 6, top + 5 * s - 6], 2, fill=flap)
            d.rectangle([x0 + (0 if side < 0 else 3), top + 8, x0 + (3 if side < 0 else 6), top + 5 * s - 8],
                        fill=pack)
            continue
        x0 = x + 2 * s - 20 if side < 0 else x + 12 * s - 2
        d.rounded_rectangle([x0, top, x0 + 21, top + 5 * s], 4, fill=pack)
        d.rounded_rectangle([x0, top - 3, x0 + 21, top + 10], 4, fill=flap)      # the flap, stuffed shut
        px = x0 + 2 if side < 0 else x0 + 12
        d.rectangle([px, top + 3 * s, px + 7, top + 4 * s + 2], fill=pocket)           # a side pocket
