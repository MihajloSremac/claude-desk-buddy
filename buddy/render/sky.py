"""Weather drawn into the scene (rain, snow, fog, wind, puddles, thunder) and the mascot's weather gear."""

import math

from buddy.config import BG, CREAM, H, W, YELLOW, mix
from buddy.render.canvas import GROUND, P, S, SCENE_Y
from buddy.render.frame import drawing
from buddy.render.mascot import HATS
from buddy.render.scenery import nap_corner

SCARE = (0, 1, 2, 3, 4, 5, 6, 7)      # frames after a flash the mascot spends startled
FLASH_SKY, BOLT = (52, 52, 68), (250, 245, 200)
BOLT_H = 47


def flashing(n):
    """Is frame n one of the lightning's two flashes (flash, dark, flash)?"""
    return drawing.flash is not None and n - drawing.flash in (0, 2)


def flash_scene(fr):
    """Lightning over an easter egg's own scene: the whole of it lights up for a moment."""
    from PIL import Image
    band = fr.crop((0, SCENE_Y, W, GROUND))
    fr.paste(Image.blend(band, Image.new("RGB", band.size, (205, 210, 235)), 0.35), (0, SCENE_Y))


def draw_bolt(fr, L):
    """The bolt, drawn once the scene is: in the widest stretch of open sky (so the mascot, the clock or an
    umbrella never hide it), and only over sky, so it still stays behind them."""
    from PIL import Image, ImageChops, ImageDraw
    band = fr.crop((0, SCENE_Y, W, SCENE_Y + BOLT_H))
    sky = ImageChops.difference(band, Image.new("RGB", band.size, FLASH_SKY)).convert("L").point(
        lambda v: 255 if v == 0 else 0)
    px = sky.load()
    cols = [sum(1 for y in range(BOLT_H) if px[x, y]) for x in range(W)]        # open sky in each column
    pref = 40 + (L * 37) % 150                                       # where it strikes when there's room anywhere
    bx = max(range(18, W - 12, 2), key=lambda b: (sum(cols[b - 10:b + 7]), -abs(b - pref)))
    bolt = Image.new("L", band.size, 0)
    ImageDraw.Draw(bolt).line([bx, 0, bx - 8, 18, bx + 4, 22, bx - 6, BOLT_H - 1], fill=255, width=3)
    fr.paste(BOLT, (0, SCENE_Y), ImageChops.multiply(bolt, sky))
RAIN_C, SNOW_C, ICE_C, SLEET_C = (110, 145, 215), (225, 230, 240), (175, 215, 245), (190, 220, 250)
PUDDLE_C, SPLASH = (55, 80, 130), ((160, 195, 245), (120, 155, 220), (85, 110, 165))
LEAF_C = ((205, 125, 40), (175, 90, 30), (150, 165, 60))
UMBRELLA = {3: ["...yyyyyyy...", ".yyyyyyyyyyy.", "yyYyyYyyYyyYy", "Y..Y..Y..Y..Y"],
            2: ["..yyy..", ".yyyyy.", "yyyyyyy", "Y..Y..Y"],
            1: [".y.", "yyy", "yYy", ".Y."]}            # 1 folded, 2 opening, 3 open
UMBRELLA_C = {"y": YELLOW, "Y": (215, 140, 0)}


def _cyc(v0, n, L, span, speed):
    """Position moving at ~speed px/frame that wraps round `span` and comes back exactly after L frames."""
    k = max(1, round(speed * L / span))
    return (v0 + n * span * k / L) % span


def _wave(n, L, period, ph):
    return math.sin(2 * math.pi * max(1, round(L / period)) * n / L + ph)


def puddle_spans(sky):
    """(x0, x1) of each puddle on the ground; they grow while it rains and dry up after."""
    wet = (sky or {}).get("wet", 0)
    if wet < 0.2:
        return []
    return [(cx - int(w * wet) // 2, cx + int(w * wet) // 2) for cx, w in ((40, 34), (168, 42))]


def weather_layer(fr, view, sky, n, L, front, over=False):
    """Draw the weather into the scene band of frame `fr`: behind the mascot (front=False) or in front.
    over: on top of an easter egg's scene, which has its own sky (no stars or moon; the flash is flash_scene)."""
    import random
    from PIL import Image, ImageDraw
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    kind, level, band = sky["kind"], sky.get("level", 1), GROUND - SCENE_Y
    rnd = random.Random(11)
    if not front:
        if sky.get("glow") and not over:                              # dawn / dusk on the horizon
            nap = bool(view.get("clock"))
            draw_glow(d, sky, 120 if nap else 0, SUN_NAP if nap else (184, 14, 0))
        if sky.get("snowman") and not over:                           # built out of the snow on the ground
            nap = bool(view.get("clock"))
            if not nap:                                               # (at work the papers pile up on the left)
                draw_snowman(d, W - 26 if view.get("pile") and view.get("state") == "working" else 4, GROUND + 1,
                             sky["snowman"])
            elif nap_corner(view) == "snowman":                       # (one thing fits beside the nap)
                draw_snowman(d, 216, GROUND + 1, sky["snowman"])
        if sky.get("night") and kind == "clear" and not over:      # a starry evening and a little moon
            g = sky["glow"][1] if sky.get("glow") else 0
            for j in range(26):
                sx, sy = rnd.randrange(4, W - 4), rnd.randrange(SCENE_Y + 4, SCENE_Y + 46)
                if g and sy > SCENE_Y + 46 - int(g * 40):
                    continue                                     # (the first stars only, high up, while it's light)
                twinkle = (n // 4 + j) % 6 == 0
                d.rectangle([sx, sy, sx + 1, sy + 1], fill=(85, 85, 95) if twinkle else (225, 222, 200))
            if "moon" in sky:
                draw_moon(d, 213, 36, sky["moon"], sky.get("south", False))
            else:
                d.ellipse([214, 38, 228, 52], fill=CREAM)
                d.ellipse([218, 35, 232, 49], fill=BG)
        if flashing(n) and not over:                                      # lightning: flash, dark, flash
            d.rectangle([0, SCENE_Y, W, GROUND], fill=FLASH_SKY)            # (the bolt: draw_bolt, after the scene)
        if kind in ("rain", "storm", "freezing"):
            lvl = 3 if kind == "storm" else 2 if kind == "freezing" else level
            count, spd = {1: 10, 2: 18, 3: 28}[lvl], {1: 5, 2: 8, 3: 11}[lvl]
            slant, length, width = (1, 3, 6)[sky.get("wind", 0)], 4 if lvl == 1 else 7, 1 if lvl == 1 else 2
            if view.get("state") == "working" or over:            # lighter while busy (or over a busy scene): smaller uploads
                count, width = count * 3 // 5, 1
            for j in range(count):
                x0, y0 = rnd.randrange(W + 20), rnd.randrange(band)
                yy = _cyc(y0, n, L, band, spd)
                x = (x0 + int(yy * slant / 8)) % (W + 20) - 10
                y = SCENE_Y + yy
                drop = SLEET_C if kind == "freezing" else RAIN_C
                d.line([x, y, x + slant, y + length], fill=drop, width=width)
                if band - yy < spd:                                # splash where it lands
                    d.rectangle([x - 2, GROUND - 3, x - 1, GROUND - 2], fill=drop)
                    d.rectangle([x + 3, GROUND - 3, x + 4, GROUND - 2], fill=drop)
            if kind == "freezing":                                 # some of it is already ice: pellets that bounce
                for j in range(4 if view.get("state") == "working" else 8):
                    x0, y0 = rnd.randrange(W), rnd.randrange(band)
                    yy = _cyc(y0, n, L, band, 7)
                    y = SCENE_Y + yy if band - yy > 7 else GROUND - 4 - (3 if (n + j) % 2 else 0)
                    d.rectangle([x0, y, x0 + 2, y + 2], fill=ICE_C)
        if kind == "snow":
            count, spd = {1: 12, 2: 20, 3: 30}[level], {1: 1.5, 2: 2.0, 3: 2.6}[level]
            for j in range(count):
                x0, y0, ph, sz = rnd.randrange(W), rnd.randrange(band), rnd.random() * 6.3, rnd.choice((2, 2, 3))
                yy = _cyc(y0, n, L, band, spd)
                x = (x0 + 3 * _wave(n, L, 14, ph) + yy * sky.get("wind", 0) * 0.4) % W
                d.rectangle([x, SCENE_Y + yy, x + sz - 1, SCENE_Y + yy + sz - 1], fill=SNOW_C)
            d.rectangle([0, GROUND - 1 - level, W, GROUND + 1], fill=(205, 210, 222))     # snow on the ground
        if sky.get("cover") and kind != "snow":                    # snow still lying after it stopped
            depth = 1 + int(sky["cover"] * 3)
            d.rectangle([0, GROUND - depth, W, GROUND + 1], fill=(205, 210, 222))
            for x in range(3, W, 17):                                # a few drifts
                d.rectangle([x, GROUND - depth - 1, x + 5 + (x % 3) * 2, GROUND - depth], fill=(220, 224, 234))
        if kind == "hail":
            for j in range(12):
                x0, y0 = rnd.randrange(W), rnd.randrange(band)
                yy = _cyc(y0, n, L, band, 9)
                y = SCENE_Y + yy if band - yy > 9 else GROUND - 4 - (3 if n % 2 else 0)   # bounce
                d.rectangle([x0, y, x0 + 2, y + 2], fill=(232, 236, 245))
        if kind == "fog":
            for fy, sp in ((52, 0.6), (74, 1.0)):
                haze(d, fy, _cyc(0, n, L, 72, sp), 2 + level)
        if sky.get("wind"):                                       # leaves and bits blowing past
            strong = sky["wind"] == 2
            for j in range(9 if strong else 5):
                x0, y0, ph = rnd.randrange(W + 30), rnd.randrange(SCENE_Y + 6, GROUND - 6), rnd.random() * 6.3
                x = _cyc(x0, n, L, W + 30, 11 if strong else 7) - 15
                y = y0 + 5 * _wave(n, L, 10, ph)
                w, h = (5, 3) if (n + j) % 4 < 2 else (3, 5)          # tumbling
                d.rectangle([x, y, x + w - 1, y + h - 1], fill=LEAF_C[j % 3])
            if strong:                                            # the Košava howls
                for j in range(3):
                    y = SCENE_Y + 14 + j * 22
                    x = _cyc(j * 70, n, L, W + 40, 16) - 20
                    d.line([x, y, x + 16, y], fill=(95, 95, 100), width=1)
        if sky.get("temp") == "hot" and sky.get("sunny"):          # heat shimmer over the ground
            for j, sx in enumerate((24, 76, 132, 190)):
                y = GROUND - 4 - _cyc(j * 4, n, L, 16, 0.7)
                d.line([sx, y, sx + 3, y - 1, sx + 6, y, sx + 9, y - 1], fill=(160, 140, 90), width=1)
        for x0, x1 in puddle_spans(sky):                          # puddles
            d.rectangle([x0, GROUND - 1, x1, GROUND + 1], fill=PUDDLE_C)
            d.line([x0 + (x1 - x0) // 3, GROUND - 1, x0 + (x1 - x0) // 2, GROUND - 1], fill=SPLASH[1])
        if kind == "freezing":
            d.line([0, GROUND - 1, W, GROUND - 1], fill=ICE_C)        # icy ground
    else:
        if kind == "freezing":                                    # icicles along the top, with a glint
            for k, x in enumerate(range(8, W, 16)):
                ln = 5 + (x * 7) % 7
                d.polygon([(x - 3, SCENE_Y), (x + 3, SCENE_Y), (x, SCENE_Y + ln)], fill=ICE_C)
                if (n // 3) % 15 == k % 15:
                    d.rectangle([x - 1, SCENE_Y + ln - 2, x, SCENE_Y + ln - 1], fill=(255, 255, 255))
        if kind == "fog":                                         # one bank of fog in front
            haze(d, 96, _cyc(30, n, L, 72, 1.4), 3)
    if view.get("clock"):                                         # keep the clock and date readable
        d.rectangle([0, 44, 126, 104], fill=(0, 0, 0, 0))
    band_img = lay.crop((0, SCENE_Y, W, GROUND + 3))
    fr.paste(band_img, (0, SCENE_Y), band_img)


MOON_LIT, MOON_SHADE, MOON_DARK = CREAM, (196, 190, 160), (44, 44, 58)
MOON_CRATERS = ((2, 2), (5, 4), (3, 5))                     # (cells, from the top left) a little darker


def draw_moon(d, x, y, phase, south=False, p=2, cells=8):
    """The moon as it is tonight, in cells of p px: phase 0..27 (0 new, 14 full). The unlit part is still
    faintly there, so a new moon or a thin crescent reads as the moon."""
    a = 2 * math.pi * phase / 28
    r = cells / 2
    for row in range(cells):
        cy = row + 0.5 - r
        half = math.sqrt(max(0.0, r * r - cy * cy))
        for col in range(cells):
            cx = col + 0.5 - r
            if abs(cx) > half + 0.15:
                continue
            u = -cx if south else cx                      # (lit from the right while waxing, up north)
            lit = u >= half * math.cos(a) if phase <= 14 else u <= -half * math.cos(a)
            c = MOON_DARK
            if lit:
                c = MOON_SHADE if (col, row) in MOON_CRATERS else MOON_LIT
            d.rectangle([x + col * p, y + row * p, x + col * p + p - 1, y + row * p + p - 1], fill=c)


DUSK = ((62, 36, 92), (150, 52, 110), (222, 84, 84), (246, 140, 52))    # high up to the horizon
DAWN = ((70, 66, 122), (170, 96, 150), (240, 140, 130), (252, 196, 110))
SUN_LOW = (255, 170, 60)


def draw_glow(d, sky, x0=0, sun_at=(188, 14, 0)):
    """Dawn or dusk: stepped pixel bands of colour above the horizon (stronger nearer it), the sun low on the
    right while it's up. sky["glow"] = [kind, strength 0..1, ten-minute steps from sunrise/sunset]. x0: where it
    starts (napping, the clock is on the left), fading in over the first 40 px."""
    kind, g, step = sky["glow"]
    cols = DAWN if kind == "dawn" else DUSK
    clouded = sky.get("kind") != "clear"
    top = GROUND - int(14 + 30 * g)
    rows = GROUND - top
    for k in range(0, rows, 4):
        f = k / max(1, rows)                              # 0 high up .. 1 at the horizon
        c = cols[min(3, int(f * 4))]
        if clouded:
            c = mix(c, (110, 110, 120), 0.45)
        a = g * (0.35 + 0.65 * f)
        y0, y1 = top + k, min(GROUND - 1, top + k + 3)
        for x in range(x0, x0 + 40 if x0 else 0, 4):        # (fading in from the clock, in 4 px steps)
            d.rectangle([x, y0, x + 3, y1], fill=c + (int(255 * a * (x - x0 + 4) / 44),))
        d.rectangle([x0 + 40 if x0 else 0, y0, W, y1], fill=c + (int(255 * a),))
    if not clouded:                                       # the sun itself, low over the horizon
        lift = -step if kind == "dusk" else step          # (up before sunset / after sunrise, below otherwise)
        draw_sun(d, sun_at[0], GROUND - 1 - lift * 4 + sun_at[2], sun_at[1], g)


SUN_TOP, SUN_BOTTOM = (255, 222, 110), (244, 104, 52)
SUN_NAP = (233, 14, 0)        # napping: at the right edge, clear of the mascot (centre x, radius, sunk below the horizon)


def draw_sun(d, cx, cy, r, g=1.0, p=2):
    """A pixel sun (cells of p px) centred at cx, cy, radius r: yellow at the top to orange-red below, with the
    retro gaps across its lower half, and cut off by the horizon."""
    cells = r // p
    for row in range(-cells, cells):
        y = cy + row * p
        if y >= GROUND - 1:
            break
        f = (row + cells) / (2 * cells)
        if row >= -1 and (row + 1) % 3 == 2:               # the gaps: across the lower half, every third row
            continue
        half = int(((cells * cells - (row + 0.5) ** 2) ** 0.5)) if cells * cells > (row + 0.5) ** 2 else 0
        if half <= 0:
            continue
        c = mix(SUN_TOP, SUN_BOTTOM, f) + (int(255 * min(1.0, g + 0.25)),)
        d.rectangle([cx - half * p, y, cx + half * p - 1, min(GROUND - 2, y + p - 1)], fill=c)


SNOWMAN = ["....kkk....",           # a top hat, coal eyes, a carrot, a red scarf, stick arms, coal buttons
           "...kkkkk...",
           "....www....",
           "...wkwkw...",
           "...wwwoo...",
           "....www....",
           "...rrrrr...",
           "a.wwwkwww.a",
           ".awwwwwwwa.",
           "..wwwkwww..",
           "...wwwww...",
           "..wwwwwww..",
           ".wwwwwwwww.",
           ".wwwwwwwww.",
           ".wwwwwwwww.",
           "..wwwwwww.."]
SNOWMAN_C = {"w": (236, 240, 250), "k": (30, 30, 36), "o": (250, 130, 30), "r": (214, 52, 60), "a": (120, 80, 50)}


def snowman_rows(stage):
    """The snowman as built so far: 1 the big ball, 2 two balls, 3 the lot, 4 thawing (head slipping, hat off,
    arms gone, the bottom slumping)."""
    if stage == 1:
        return SNOWMAN[11:]
    if stage == 2:
        return [r.replace("a", ".") for r in SNOWMAN[7:]]
    if stage == 3:
        return SNOWMAN
    head = ["." + r[:-1] for r in SNOWMAN[2:6]]                    # slid over a little
    body = [r.replace("a", ".") for r in SNOWMAN[6:11]]
    return head + body + [".wwwwwwwww.", "wwwwwwwwwww", "wwwwwwwwwww", ".wwwwwwwww."]


def draw_snowman(d, x, ground, stage, p=2):
    rows = snowman_rows(stage)
    y = ground - len(rows) * p
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != ".":
                d.rectangle([x + rx * p, y + ry * p, x + rx * p + p - 1, y + ry * p + p - 1], fill=SNOWMAN_C[ch])
    if stage == 4:                                                  # its hat, fallen in the snow beside it
        hx = x - 11 if x > W // 2 else x + 23                          # (on whichever side has room)
        d.rectangle([hx, ground - 4, hx + 9, ground - 1], fill=SNOWMAN_C["k"])
        d.rectangle([hx + 2, ground - 8, hx + 7, ground - 4], fill=SNOWMAN_C["k"])


def haze(d, y, off, rows):
    """A drifting bank of fog: soft clumps of dotted pixels, `rows` dots tall."""
    for cx in range(-72, W + 72, 72):
        for k, (dx, w) in enumerate(((0, 34), (40, 22))):
            x0 = int(cx + off + dx)
            for r in range(rows):
                for px in range(x0 + (r % 2) * 2, x0 + w - abs(r - rows // 2) * 4, 4):
                    d.rectangle([px, y + r * 2, px + 1, y + r * 2 + 1], fill=(105, 105, 112))


def draw_umbrella(d, x, oy, look, sit, stage, hat=""):
    """The mascot's umbrella, held in the back hand above its head (and above any hat)."""
    rows = UMBRELLA[stage]
    top = oy + (2 if sit else 0) * S
    lift = min(4, (len(HATS[hat][1]) - HATS[hat][2]) * (S // 2)) if hat in HATS else 0
    bottom = top - lift - 4                                   # held in front: it may overlap the top of a hat
    back = x + S + 3 if look >= 0 else x + 13 * S - 3
    d.rectangle([back - 1, bottom, back, top + 3 * S], fill=(130, 130, 135))     # the stick
    x0, y0 = back - len(rows[0]) * P // 2, bottom - len(rows) * P
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != ".":
                d.rectangle([x0 + rx * P, y0 + ry * P, x0 + rx * P + P - 1, y0 + ry * P + P - 1], fill=UMBRELLA_C[ch])


def draw_breath(d, x, oy, look, sit, phase):
    """A little cloud of frosty breath; phase 0..4."""
    fx = x + 13 * S + 2 if look >= 0 else x + S - 2
    fy = oy + ((2 if sit else 0) + 4) * S
    col = mix((215, 225, 240), BG, phase / 5)
    for k, (dx, dy, sz) in enumerate(((0, 0, 3), (4, -3, 3), (8, -2, 2))):
        if k <= phase:
            sx = fx + (1 if look >= 0 else -1) * (dx + phase * 3)
            d.rectangle([sx, fy + dy - phase * 2, sx + sz - 1, fy + dy - phase * 2 + sz - 1], fill=col)
