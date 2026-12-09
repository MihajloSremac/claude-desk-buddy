"""The animation for each state: a list of (draw function, duration in ms) per frame."""

import math

from buddy.config import BG, BLUE, CREAM, DIM, GREEN, ORANGE, RED, TRACK, W, YELLOW, mix
from buddy.eggs import EGGS
from buddy.render.canvas import GROUND, NOTE_ROWS, P, S, SCENE_Y, draw_shadow, pixel_sprite, spark
from buddy.render.fonts import font
from buddy.render.frame import drawing
from buddy.render.header import HELPER
from buddy.render.dogs import draw_dog
from buddy.render.mascot import PROP_COLORS, draw_mascot, draw_prop, prop_rows
from buddy.render.moments import bird_on_head, draw_backpack, draw_shooting_star, draw_ufo, head_top
from buddy.render.scenery import (
    BUG_COLORS, BUG_LEGS, BUG_SPRITE, DUST_FADE, DUST_SPECKS, draw_calendar, draw_confetti, draw_hourglass,
    draw_blanket, draw_easter_eggs, draw_mug, draw_paper_pile, draw_tree, draw_tumbleweed, draw_wall, hop_squish, make_confetti,
    nap_corner, walk_plan,
)
from buddy.render.sky import RAIN_C, SCARE, SNOW_C, SPLASH, draw_breath, draw_umbrella, puddle_spans
from buddy.weather import RAINY, busy_sky


FLASH_SHADE = (26, 26, 40)                  # the mascot, dark against the lightning's flash


class Stage:
    """What a scene gets: the view, where to stand, and the mascot dressed for today. st.mascot(d, x, y, **kw)
    draws it (kw as draw_mascot's, plus umbrella=) in today's hat, the easter egg's outfit and the weather's
    gear (scarf, shades, umbrella, frosty breath) and plays the thunder fright; st.ground(d) draws the ground
    line; st.sweat(d, x, y, i) a drop of sweat when a limit is over 80%."""

    def __init__(self, view):
        self.view, self.state = view, view["state"]
        self.sky = view.get("sky") or {}
        self.mx_c = (W - 14 * S) // 2                   # standing in the middle
        self.base_y = GROUND - 10 * S                   # feet on the ground

    def mascot(self, d, *a, **k):                       # every mascot wears today's hat, and dresses for the weather
        view, sky = self.view, self.sky
        k.setdefault("hat", view.get("hat", ""))
        k.setdefault("tired", view.get("tired", 0))
        umb = k.pop("umbrella", None)                    # None: open it if it's raining; 0: no; 1..3: folded..open
        if umb is None and self.state == "idle" and view.get("egg"):
            umb = 0                                      # an easter egg's scene keeps its own pose, rain or not
        main = k.get("s", S) == S
        n = drawing.index
        if main:
            egg = view.get("egg") or ""
            k.setdefault("outfit", egg)
            k.setdefault("phones", bool(view.get("music")) and not egg)    # an outfit shows the music already
            if egg in EGGS:
                EGGS[egg].dress(k, view)                         # its hat, outfit...
        cold = main and sky.get("temp") == "cold"
        if main and sky:
            k.setdefault("scarf", cold)
            k.setdefault("shades", sky.get("temp") == "hot" and bool(sky.get("sunny")))
            if sky.get("wind") == 2:
                k.setdefault("hat_dx", 1 if n % 2 else -1)        # holding on to its hat in the Košava
            if cold and n % 30 in (0, 1):
                a = (a[0] + (1 if n % 2 else -1),) + tuple(a[1:])  # a shiver
        scare = main and drawing.flash is not None and n - drawing.flash in SCARE
        if main and drawing.flash is not None and n - drawing.flash in (0, 2):   # lit from behind by the lightning
            k["color"] = mix(k.get("color", ORANGE), FLASH_SHADE, 0.5)
        if scare:                                          # thunder! jump, wide eyes, then a shiver
            t = n - drawing.flash
            jump = (0, 7, 9, 5, 0, 0, 0, 0)[t]
            a = (a[0] + ((1 if t % 2 else -1) if t >= 4 else 0), a[1] - jump) + tuple(a[2:])
            k["eyes"] = "worried" if not k.get("sit") or t < 6 else "blink"
            k.pop("yawn", None)
            if not k.get("sit"):
                k["arms"], k["legs"] = ("up" if t < 4 else "down"), 0
        if main and view.get("egg") in EGGS:
            EGGS[view["egg"]].behind(d, view, a[0], a[1] + k.get("squish", 0), k)    # what it carries on its back
        heavy = main and view.get("heavy") and not view.get("egg")             # context nearly full: a backpack
        if heavy:
            draw_backpack(d, a[0], a[1], k.get("look", 0), k.get("sit", False), k.get("squish", 0))
        draw_mascot(d, *a, **k)
        if heavy:
            draw_backpack(d, a[0], a[1], k.get("look", 0), k.get("sit", False), k.get("squish", 0), front=True)
        if not main:
            return
        x, y, look, sit = a[0], a[1] + k.get("squish", 0), k.get("look", 0), k.get("sit", False)
        drawing.head = head_top(a[0], a[1], sit, k.get("squish", 0), k.get("hat", ""), k.get("hat_dx", 0))
        if umb is None:
            umb = 3 if sky.get("kind") in RAINY else 0
        if umb:
            draw_umbrella(d, x, y, look, sit, umb, k.get("hat", ""))
        if cold and n % 16 < 5:
            draw_breath(d, x, y, look, sit, n % 16)
        if view.get("moment") == "bird" and not umb:              # a bird has landed on it
            bird_on_head(d, x, a[1], k, self.state == "idle" and sit, n, drawing.length)
        if scare and n - drawing.flash < 4:                       # "!" on the side it faces, clear of the umbrella
            ex = x + 14 * S + 6 if look >= 0 else x - 6
            d.text((ex, y + (2 if sit else 0) * S - 2), "!", fill=YELLOW, font=font(16), anchor="mm")

    def ground(self, d, off=0):
        for gx in range(-12, W + 12, 12):
            x = gx + off % 12
            d.line([x, GROUND, x + 5, GROUND], fill=TRACK, width=2)

    def sweat(self, d, x, y, i, look=1):
        """A cartoon sweat drop on the back corner of its head (clear of whatever it holds): it beads up, swells,
        hangs there, slides down the side of the head and drips off."""
        if not self.view["sweaty"]:
            return
        k = i % SWEAT_LOOP
        if k >= 20:
            return                                       # (a moment before the next one)
        side = -1 if look >= 0 else 1                    # the back of its head
        rows = SWEAT_DROP[0] if k < 2 else SWEAT_DROP[1] if k < 4 else SWEAT_DROP[2]
        w = len(rows[0]) * 2
        dx = x + 2 * S - w // 2 - 1 if side < 0 else x + 12 * S - w // 2 + 1     # half off the edge: reads on dark too
        dy = y + 2 + (0 if k < 10 else (k - 10) * 3 if k < 16 else 18 + (k - 16) * 7)
        if k >= 16:
            dx += side * (k - 15) * 2                     # dripping off, away from the body
        pixel_sprite(d, dx + (w - len(rows[0]) * 2) // 2, dy + (14 - len(rows) * 2), rows, SWEAT_C, 2)


SWEAT_DROP = (["..o..", ".obo."],                                               # beading up
              ["..o..", ".obo.", ".obo.", "..o.."],                             # swelling
              ["..o..", ".obo.", "obwbo", "obwbo", "obbbo", "obbbo", ".ooo."])  # a fat drop, catching the light
SWEAT_C = {"o": (36, 84, 170), "b": (120, 200, 255), "w": (240, 250, 255)}
SWEAT_LOOP = 26
DOG_GAP = 64                                          # how far behind the mascot your dog trots (px of path)


def working(st):
    """Working."""
    view, mascot, base_y, ground, sweat = st.view, st.mascot, st.base_y, st.ground, st.sweat
    frames = []
    tired = view.get("tired", 0)
    prop = view.get("prop") or ""
    plan = walk_plan(14, W - 14 * S - 14)
    # sub-agent helpers follow the mascot's path at a fixed distance behind it
    cum, x_prev = [], plan[-1]["x"]
    for fr in plan:
        cum.append((cum[-1] if cum else 0) + abs(fr["x"] - x_prev))
        x_prev = fr["x"]
    total = cum[-1] or 1

    def path_at(dist):
        """(x, dir) of the mascot when it had walked `dist` px (wrapping round the loop)."""
        dist %= total
        for j, c in enumerate(cum):
            if c >= dist:
                return plan[j]["x"], plan[j]["dir"]
        return plan[-1]["x"], plan[-1]["dir"]

    n_help = max(view.get("agents", 0), 1 if prop == "buddy" else 0)
    dog = view.get("dog")
    steps, kicks, puddles = 0, [], puddle_spans(view.get("sky"))
    for i, fr in enumerate(plan):
        x, dr, kind, k = fr["x"], fr["dir"], fr["kind"], fr.get("k", 0)
        face, legs, bob, arm, eyes, dur = dr, 0, 0, (0, 0), "open", 90
        yawn = False
        if kind == "walk":
            legs = "apbp"[steps % 4]
            steps += 1
            bob = -2 if legs == "p" else 0                    # highest while the legs pass
            swing = {"a": 0.5, "b": -0.5}.get(legs, 0)        # arms swing against the legs
            arm = (swing, -swing)
            eyes = "blink" if steps % 23 == 11 else "open"
        elif kind == "look":                                  # at the edge: stop, look around, turn
            face = dr if k < 2 else 0 if k < 5 else -dr
            eyes = "blink" if k == 4 else "open"
            yawn = tired and 2 <= k < 6 and (tired >= 2 or dr > 0)
            dur = 120
        elif kind == "act":
            dur = 110
        if kind == "walk" and legs in ("a", "b"):            # a foot lands: remember where its heel is
            heel = x + 3 * S - 2 if dr > 0 else x + 11 * S + 2
            wet = any(a <= heel <= b for a, b in puddles)
            kicks.append((i, heel, dr, len(kicks) % 2, wet))
        dust = [(i - j, fx, kd, alt, wet) for j, fx, kd, alt, wet in kicks if 0 <= i - j < len(DUST_FADE)]

        def f(d, i=i, x=x, dr=dr, kind=kind, k=k, face=face, legs=legs, bob=bob, arm=arm, eyes=eyes,
              yawn=yawn, dust=dust):
            ground(d)
            if view.get("pile"):                              # uncommitted work, piling up where it turns round
                draw_paper_pile(d, 2, view["pile"], i)
            for age, fx, kd, alt, wet in dust:                # specks kicked up behind the heel (splashes in a puddle)
                col = (SPLASH if wet else DUST_FADE)[age]
                for n, (ddx, ddy, size) in enumerate(DUST_SPECKS):
                    sz = size - age // 2
                    if sz <= 0:
                        continue
                    if alt:                                   # every other step kicks up a mirrored puff
                        ddy = DUST_SPECKS[-1 - n][1]
                    px = fx - kd * (ddx + age * (3 + n))
                    py = GROUND - 2 - ddy * (2 if wet else 1) - age * (2 if n else 1) * (2 if wet else 1)
                    d.rectangle([px, py - sz + 1, px + sz - 1, py], fill=col)
            for h in range(n_help):                           # helpers walk the same route in a back row
                off = total * (h + 1) / (n_help + 1)
                hx, hd = path_at(cum[i] + off)
                hl = "apbp"[int((cum[i] + off) // 6) % 4] if kind == "walk" else 0
                draw_mascot(d, hx + 21, GROUND - 8 - 10 * 3 - (1 if hl == "p" else 0), legs=hl, look=hd, s=3,
                            hat=view.get("hat", ""), color=HELPER)
            if dog:                                           # your dog trots along behind, waits when it stops
                gone = cum[i] - DOG_GAP
                gx, gd = path_at(gone)
                moving = kind == "walk"
                draw_dog(d, gx + 7 * S - 21, GROUND, dog, "trot" if moving else "stand", gd,
                         step=int(gone // 7), wag=0 if moving else i // 2)
            y = base_y + bob
            if kind == "act":
                act(d, x, y, k)
                return
            mascot(d, x, y, legs=legs, look=face, eyes=eyes, arm_dy=arm, yawn=yawn)
            if prop != "buddy":
                front = arm[1] if face >= 0 else arm[0]
                draw_prop(d, prop, x, y, face, dy=int(front * S), frame=i)
            sweat(d, x, y, i, face)
        frames.append((f, dur))

    def act(d, x, y, k):
        """Stopped halfway: use the tool for a moment."""
        hx = x + 14 * S                                       # just right of the front arm
        if prop == "pencil":                                  # scribble on a little note
            px0, py0 = hx + 2, base_y + 2 * S
            d.rectangle([px0, py0, px0 + 20, py0 + 24], fill=CREAM)
            line, prog = min(2, k // 4), (k % 4) / 3
            for ln in range(line + 1):
                ln_len = 14 if ln < line else int(14 * prog)
                if ln_len:
                    d.line([px0 + 3, py0 + 6 + 6 * ln, px0 + 3 + ln_len, py0 + 6 + 6 * ln], fill=(80, 78, 72), width=2)
            tip_x, tip_y = px0 + 3 + (14 if k // 4 > 2 else int(14 * prog)), py0 + 6 + 6 * line
            mascot(d, x, y, look=1, arm_dy=(0, -0.5 if k % 2 else 0))
            draw_prop(d, "pencil", x, y, 1, at=(tip_x - 4, tip_y - 9 * P + 1))
        elif prop == "magnifier":                             # lean in and peer
            lean = 3 if k < 9 else 0
            mascot(d, x + lean, y, look=1, eyes="blink" if k == 6 else "open", arm_dy=(0, -1))
            draw_prop(d, "magnifier", x + lean, y, 1, dx=(0, 2, 4, 2)[k % 4], dy=-3)
        elif prop == "terminal":                              # type a command
            mascot(d, x, y, look=1, arm_dy=(0.5 if k % 2 else 0, 0 if k % 2 else 0.5))
            draw_prop(d, "terminal", x, y, 1, rows=prop_rows("terminal", k=k))
        elif prop == "globe":                                 # give it a spin
            mascot(d, x, y, look=1, eyes="happy" if 3 <= k < 8 else "open")
            draw_prop(d, "globe", x, y, 1, rows=prop_rows("globe", k=k))
        elif prop == "wrench":                                # tighten something
            mascot(d, x, y, look=1, arm_dy=(0, -0.5 if (k // 2) % 2 else 0))
            draw_prop(d, "wrench", x, y, 1, rows=prop_rows("wrench", k=k))
        elif prop == "coffee":                                # a sip
            sip = 3 <= k < 8
            mascot(d, x, y, look=1, eyes="closed" if sip else "open", arm_dy=(0, -1.5 if sip else 0))
            draw_prop(d, "coffee", x, y, 1, dx=-8 if sip else 0, dy=-2 * S if sip else 0, frame=k)
        else:                                                 # buddy: look back at the helpers
            mascot(d, x, y, look=-1 if 2 <= k < 8 else 1, eyes="blink" if k == 5 else "open")
        sweat(d, x, y, k)
    return frames


def thinking(st):
    """Thinking."""
    view, mascot, base_y, mx_c, ground, sweat = st.view, st.mascot, st.base_y, st.mx_c, st.ground, st.sweat
    frames = []
    n = 24
    for i in range(n * (2 if view.get("tired") else 1)):
        bob = int(round(3 * math.sin(i / n * 2 * math.pi)))
        dots = (i // 4) % 4
        yawn = 30 <= i < 38

        def f(d, bob=bob, dots=dots, i=i, yawn=yawn):
            ground(d)
            if view.get("dog"):                               # sitting by, looking up at it
                draw_dog(d, mx_c - 44, GROUND, view["dog"], "sit", 1, wag=i // 3)
            if view.get("pile"):
                draw_paper_pile(d, mx_c + 14 * S + 30, view["pile"], i)
            mascot(d, mx_c, base_y + bob, eyes="blink" if i % 24 == 17 else "up", look=1, yawn=yawn)
            for k in range(dots):
                r = 3 + k * 2
                cx, cy = mx_c + 14 * S + 6 + k * 12, base_y + 8 - k * 8
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CREAM)
            sweat(d, mx_c, base_y + bob, i)
        frames.append((f, 110))
    return frames


def needs_you(st):
    """Needs you."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    n = 24                                                  # one slow 2.4 s breath
    for i in range(n):
        k = (1 - math.cos(i / n * 2 * math.pi)) / 2         # 0 → 1 → 0
        glow = mix(TRACK, ORANGE, k)
        arms = ("down", "down", "half", "up", "up", "half", "up", "up", "half", "down", "down", "down")[i % 12]

        def f(d, glow=glow, arms=arms, k=k, i=i):
            d.rounded_rectangle([1, SCENE_Y, W - 2, GROUND + 6], 8, outline=glow, width=3)
            ground(d)
            mascot(d, mx_c, base_y, arms=arms, eyes="blink" if i == 20 else "open")
            bx, by = mx_c + 14 * S + 6, base_y - 14
            d.rounded_rectangle([bx, by, bx + 22, by + 26], 5, fill=ORANGE)
            d.text((bx + 11, by + 13), "!", fill=BG, font=font(20), anchor="mm")
        frames.append((f, 100))
    return frames


def done(st):
    """Done."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    hops = [0, 4, 8, 10, 8, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    for i, h in enumerate(hops):
        sq = hop_squish(hops, i)

        def f(d, h=h, i=i, sq=sq):
            ground(d)
            if st.view.get("pile"):
                draw_paper_pile(d, mx_c + 14 * S + 30, st.view["pile"], i)
            draw_shadow(d, mx_c + 7 * S, h)
            mascot(d, mx_c, base_y - h, eyes="happy", arms="up" if h else "down", squish=sq)
            for k, (sx, sy) in enumerate(((mx_c - 14, base_y + 6), (mx_c + 14 * S + 10, base_y - 2), (mx_c + 20, base_y - 10))):
                if (i + k * 5) % 16 < 8:
                    spark(d, sx, sy, 5, YELLOW, 1)
        frames.append((f, 110))
    return frames


def hit_the_wall(st):
    """Just hit a usage wall."""
    view, mascot, base_y, ground = st.view, st.mascot, st.base_y, st.ground
    frames = []
    weekly = view.get("limit") == "7d"
    wx0, wx1 = (196, 236) if weekly else (192, 222)
    wall_h = GROUND - SCENE_Y - 6 if weekly else 30
    stop = wx0 - 14 * S                                    # where the front arm touches the wall
    n = 40 if weekly else 36
    for i in range(n):
        if i < 8:
            phase, x, dur = "walk", 40 + (stop - 40) * i // 8, 90
        elif i == 8:
            phase, x, dur = "bonk", stop - 4, 200
        elif weekly and i < 13:
            phase, x, dur = "slide", stop - 4, 120
        elif not weekly and i < 17:
            phase, x, dur = "dazed", stop - 4 + (-1, 0, 1, 0)[i % 4], 110
        else:
            phase, x, dur = "sit", stop - 4, 140

        def f(d, i=i, phase=phase, x=x):
            ground(d)
            draw_wall(d, wx0, wx1, wall_h)
            if weekly:
                flap = {24: 0.35, 25: 0.75, 26: 1.0, 27: 0.4}.get(i, 0)
                draw_calendar(d, wx0 + 9, SCENE_Y + 16, view.get("days_left") or 7, flap)
            else:
                draw_hourglass(d, (wx0 + wx1) // 2, GROUND - wall_h, i / n)
            if phase == "walk":
                mascot(d, x, base_y - (2 if i % 2 else 0), legs="apbp"[i % 4], look=1)
            elif phase == "bonk":
                mascot(d, x, base_y, eyes="closed", look=1, squish=6 if weekly else 4)
                spark(d, wx0 - 1, base_y + 3 * S, 9, YELLOW, 2)
            elif phase == "dazed":                         # stars circling the head
                mascot(d, x, base_y, eyes="worried")
                for k in range(3):
                    a = i * 0.9 + k * 2.09
                    spark(d, x + 7 * S + 26 * math.cos(a), base_y - 6 + 6 * math.sin(a), 4, YELLOW, 1)
            elif phase == "slide":                          # slides down the wall into a sit
                sq = (2, 4, 7, 9)[i - 9]
                mascot(d, x, base_y, eyes="closed", squish=sq, arms="up" if i < 11 else "down")
            else:
                if weekly:                                  # the long wait: a tumbleweed rolls by
                    eyes = "closed" if i <= 20 else "blink" if i == 33 else "open"     # sigh, then watch it roll
                    mascot(d, x, base_y, sit=True, eyes=eyes, look=-1 if i > 20 else 0)
                    t = (i - 13) / (n - 13)
                    tx = -14 + int((x - 30) * t)
                    draw_tumbleweed(d, tx, GROUND - 9 - abs(int(6 * math.sin(t * 9))), 9, t * 14)
                else:                                       # watching the sand run
                    mascot(d, x, base_y, sit=True, eyes="blink" if i == 26 else "up", look=1)
                    dy = (i * 3) % 24
                    d.rectangle([x + 2, base_y + 12 + dy, x + 5, base_y + 18 + dy], fill=BLUE)
        frames.append((f, dur))
    return frames


def party(st):
    """Commit / push landed."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    confetti = make_confetti(7, 26, (ORANGE, YELLOW, GREEN, BLUE, CREAM))
    hops = [0, 5, 10, 13, 10, 5, 0, 0]
    for i in range(16):
        h, sq = hops[i % 8], hop_squish(hops, i % 8)

        def f(d, h=h, i=i, sq=sq):
            draw_confetti(d, confetti, i)
            ground(d)
            draw_shadow(d, mx_c + 7 * S, h)
            mascot(d, mx_c, base_y - h, eyes="happy", arms="up", squish=sq)
        frames.append((f, 90))
    return frames


def bug(st):
    """A command failed: a bug scuttles out, the stomp misses."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    mx = mx_c
    # per frame: mascot x offset, hop height, squish, eyes, bug x offset (None = still hidden)
    script = [(0, 0, 0, "open", None), (0, 0, 0, "open", 50), (0, 0, 0, "worried", 64),
              (-6, 6, -3, "open", 78), (-12, 10, -3, "open", 90), (-14, 4, 0, "open", 100),   # startled: jump back
              (-14, 0, 5, "open", 108), (-14, 0, 2, "worried", 114), (-14, 0, 0, "worried", 114),
              (-14, 0, 4, "worried", 114),                                                   # crouch...
              (-4, 10, -3, "worried", 114), (16, 14, -3, "worried", 128), (30, 6, 0, "worried", 150),  # ...pounce
              (34, 0, 6, "closed", 176), (34, 0, 3, "closed", 202), (34, 0, 0, "worried", 230),       # stomp! missed
              (34, 0, 0, "worried", None), (34, 0, 0, "blink", None), (34, 0, 0, "worried", None),
              (34, 0, 0, "worried", None)]
    for i, (dx, h, sq, eyes, bx) in enumerate(script):

        def f(d, i=i, dx=dx, h=h, sq=sq, eyes=eyes, bx=bx):
            ground(d)
            if bx is not None:                            # the bug, legs scuttling
                rows = BUG_SPRITE[:-1] + [BUG_LEGS[i % 2]]
                for ry, row in enumerate(rows):
                    for rx, ch in enumerate(row):
                        if ch != ".":
                            px, py = mx + bx + rx * P, GROUND - len(rows) * P + ry * P
                            d.rectangle([px, py, px + P - 1, py + P - 1], fill=BUG_COLORS[ch])
            draw_shadow(d, mx + dx + 7 * S, h)
            mascot(d, mx + dx, base_y - h, eyes=eyes, look=1 if bx is not None or i > 12 else 0, squish=sq,
                   arms="up" if 3 <= i <= 5 else "down")
            if i == 13:                                   # stomp: dust flies out both sides
                for side in (-1, 1):
                    for k, (ox, oy, sz) in enumerate(((6, 2, 4), (12, 6, 3), (17, 3, 2))):
                        cx = mx + dx + 7 * S + side * (5 * S + ox)
                        d.rectangle([cx, GROUND - oy - sz, cx + sz - 1, GROUND - oy - 1], fill=DUST_FADE[0])
            if i == 3:                                    # "!" of surprise
                d.text((mx + dx + 14 * S + 8, base_y - h - 4), "!", fill=YELLOW, font=font(16), anchor="mm")
        frames.append((f, 120 if i in (9, 13) else 100))
    return frames


def compacting(st):
    """Sweeping up the conversation."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    for i in range(24):
        sweep = (-1, 0, 1, 0)[(i // 3) % 4]
        look = 1 if (i // 12) % 2 == 0 else -1

        def f(d, i=i, sweep=sweep, look=look):
            ground(d)
            mascot(d, mx_c, base_y, look=look)
            hx = mx_c + 14 * S + 4 if look > 0 else mx_c - 4
            bx = hx + sweep * 6 * look                        # bristles swish along the ground
            d.line([hx, base_y + 4 * S, bx, GROUND - 8], fill=PROP_COLORS["t"], width=3)
            d.polygon([(bx - 6, GROUND - 8), (bx + 6, GROUND - 8), (bx + 8, GROUND - 1), (bx - 8, GROUND - 1)],
                      fill=PROP_COLORS["y"])
            for k in range(3):                                # dust puffs
                p = ((i + k * 8) % 24) / 24
                px = bx + look * (10 + int(p * 30))
                py = GROUND - 4 - int(p * 14)
                r = 2 + int(p * 3)
                d.ellipse([px - r, py - r, px + r, py + r], fill=mix(DIM, BG, p))
        frames.append((f, 110))
    return frames


def tableflip(st):
    """Three failures in a row."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    for i in range(20):
        t = min(1.0, i / 10)

        def f(d, i=i, t=t):
            ground(d)
            x = mx_c - 30
            angry = i < 12
            mascot(d, x, base_y, arms="up" if 2 <= i < 10 else "down", eyes="worried" if angry else "closed")
            # the table: flies up and to the right, turning over
            tx = x + 14 * S + 6 + int(t * 40)
            ty = GROUND - 22 - int(math.sin(t * math.pi) * 34) + int(t * 8)
            wood, legs_down = PROP_COLORS["t"], t < 0.5
            d.rectangle([tx, ty, tx + 40, ty + 5], fill=wood)
            for lx in (tx + 3, tx + 33):
                if legs_down:
                    d.rectangle([lx, ty + 5, lx + 3, ty + 20], fill=wood)
                else:
                    d.rectangle([lx, ty - 15, lx + 3, ty], fill=wood)
            if i >= 12:
                d.text((x + 14 * S + 2, base_y - 2), "#!", fill=RED, font=font(14), anchor="mm")
        frames.append((f, 110))
    return frames


def weather_turned(st):
    """The weather just turned: look up, feel it, celebrate."""
    state, mascot, base_y, mx_c, ground = st.state, st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    rain = state == "rainstart"
    hops = [0] * 16 + [0, 4, 8, 10, 8, 4, 0, 0]
    for i in range(24):
        h, sq = hops[i], hop_squish(hops, i) if i >= 16 else 0

        def f(d, i=i, h=h, sq=sq):
            ground(d)
            draw_shadow(d, mx_c + 7 * S, h)
            eyes = "up" if i < 12 else "happy"
            umb = (0 if i < 12 else min(3, i - 11)) if rain else 0
            mascot(d, mx_c, base_y - h, eyes=eyes, look=0 if i < 6 else 1, squish=sq,
                   arm_dy=(0, -1) if 6 <= i < 16 else (0, 0), arms="up" if h and not rain else "down", umbrella=umb)
            hx, hy = mx_c + 13 * S, base_y + 2 * S                # the outstretched hand
            if rain and i in (8, 9, 11):                          # a drop lands on it
                d.rectangle([hx - 3, hy - 3, hx - 2, hy - 2], fill=RAIN_C)
                d.rectangle([hx + 2, hy - 4, hx + 3, hy - 3], fill=RAIN_C)
            if not rain and 6 <= i < 16:                          # a flake drifts down onto it
                fy = min(hy - 3, SCENE_Y + (i - 6) * 7)
                d.rectangle([hx - 1, fy, hx + 1, fy + 2], fill=SNOW_C)
        frames.append((f, 110))
    return frames


def tests_passed(st):
    """Tests went green (after a rough patch: confetti too)."""
    state, mascot, base_y, mx_c, ground = st.state, st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    hops = [0, 4, 7, 8, 7, 4, 0, 0] if state == "passed" else [0, 6, 12, 15, 12, 6, 0, 0]
    confetti = make_confetti(3, 22 if state == "comeback" else 0, (GREEN, YELLOW, CREAM, BLUE))
    for i in range(16):
        h, sq = hops[i % 8], hop_squish(hops, i % 8)

        def f(d, h=h, i=i, sq=sq):
            draw_confetti(d, confetti, i)
            ground(d)
            draw_shadow(d, mx_c + 7 * S, h)
            mascot(d, mx_c, base_y - h, eyes="happy", arms="up" if h else "down", squish=sq)
            bx, by = mx_c + 14 * S + 6, base_y - 14 - h // 2
            d.rounded_rectangle([bx, by, bx + 26, by + 26], 5, fill=GREEN)
            d.line([bx + 6, by + 13, bx + 11, by + 19, bx + 20, by + 7], fill=BG, width=4)   # check mark
            for k, (sx, sy) in enumerate(((mx_c - 14, base_y + 6), (mx_c - 4, base_y - 14))):
                if (i + k * 5) % 16 < 8:
                    spark(d, sx, sy, 5, GREEN, 1)
        frames.append((f, 100))
    return frames


def fresh(st):
    """5h limit just reset."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    for i in range(16):
        stretch = (0, 1, 2, 2, 1, 0, 0, 0)[i % 8]

        def f(d, stretch=stretch, i=i):
            ground(d)
            draw_shadow(d, mx_c + 7 * S, stretch * 4)
            mascot(d, mx_c, base_y - stretch * 4, eyes="happy" if stretch else "open",
                   arms="up" if stretch else "down", squish=-2 * stretch)
            for k, (sx, sy) in enumerate(((mx_c - 16, base_y + 4), (mx_c + 14 * S + 12, base_y), (mx_c + 42, base_y - 12))):
                if (i + k * 5) % 16 < 9:
                    spark(d, sx, sy, 6, YELLOW, 1)
        frames.append((f, 110))
    return frames


def listening(st):
    """Music on: awake, headphones, nodding along."""
    view, mascot, base_y, mx_c, ground = st.view, st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    ix = 130 if view.get("clock") else mx_c
    busy = busy_sky(view.get("sky")) or bool(view.get("season") or view.get("fireworks"))
    n_m, dur = (96, 100) if busy else (32, 125)
    for i in range(n_m):
        def f(d, i=i):
            ground(d)
            beat = (i // 2) % 2
            mascot(d, ix, base_y + beat, sit=True, eyes="happy" if (i // 8) % 4 == 3 else "closed",
                   arm_dy=(0, -1 if (i // 4) % 2 else 0))
            for k in range(2):                                                      # notes instead of z's
                p = ((i + k * 8) % 16) / 16
                pixel_sprite(d, ix + 14 * S - 4 + int(p * 22) + (2 if beat else 0), base_y + 8 - int(p * 26),
                             NOTE_ROWS[k], {"y": YELLOW if p < 0.6 else DIM}, 2)
        frames.append((f, dur))
    return frames


def napping(st):
    """Idle: sleeping - one minute with a peek, a stretch and a roll-over in it."""
    view, state, mascot, base_y, mx_c, ground = st.view, st.state, st.mascot, st.base_y, st.mx_c, st.ground
    frames = []
    ix = 130 if view.get("clock") else mx_c                 # make room for the clock
    lim = view.get("limit") if state == "limited" else ""   # napping against the wall it hit
    if lim and view.get("clock"):
        ix -= 4                                             # room for the wall on the right
    wx0 = ix + 14 * S + 2
    busy = busy_sky(view.get("sky")) or bool(view.get("season") or view.get("fireworks"))   # (leaves change every frame too)
    moment, dog = view.get("moment"), view.get("dog")
    corner = nap_corner(view)                               # the one thing in the corner on its right
    dog_x = 198 if corner == "dog" else 92 if view.get("clock") else 30      # (lost the corner: curls up on its left)
    # Rain etc. changes every pixel, so that loop is shorter (~10 s instead of a minute) but plays at 10 fps
    # so the rain looks like rain; the mascot itself keeps its sleepy pace (`slow` frames per step).
    n_nap, slow = (96, 2) if busy else (240, 1)
    flap_at = int(n_nap * 0.42)
    for i in range(n_nap):
        fr_ = i / n_nap
        peek, stretch = 0.25 <= fr_ < 0.30, 0.50 <= fr_ < 0.55
        look = -1 if 0.62 <= fr_ < 0.87 else 0

        def f(d, i=i, peek=peek, stretch=stretch, look=look):
            ground(d)
            if moment == "star":
                draw_shooting_star(d, i, n_nap)
            elif moment == "ufo":
                draw_ufo(d, ix + 7 * S, head_top(ix, base_y, True, hat=view.get("hat", ""))[1], i, n_nap)
            if lim == "7d":
                draw_wall(d, wx0, wx0 + 22, GROUND - SCENE_Y - 6)
                draw_calendar(d, wx0 + 1, SCENE_Y + 18, view.get("days_left") or 7,
                              {flap_at: 0.35, flap_at + 1: 0.75, flap_at + 2: 1.0, flap_at + 3: 0.4}.get(i, 0), w=20, h=20)
            elif lim:
                draw_wall(d, wx0, wx0 + 22, 30)
                draw_hourglass(d, wx0 + 11, GROUND - 30, i / n_nap)
            breathe = 1 if (i // (6 * slow)) % 2 else 0
            if corner == "tree":                              # a Christmas tree, its lights in time with its breath
                draw_tree(d, 218, GROUND, i // (6 * slow), presents=view["tree"] == "presents")
            elif corner == "easter":                          # a basket of painted eggs
                draw_easter_eggs(d, 213, GROUND, i // slow)
            if stretch:
                mascot(d, ix, base_y - 2, sit=True, arms="up", yawn=True)
            else:
                mascot(d, ix, base_y + breathe, sit=True, eyes="peek" if peek else "closed", look=look)
            if view.get("weekend") and not lim:              # a lazy weekend morning: blanket, coffee
                draw_blanket(d, ix, base_y + (0 if stretch else breathe))
                if dog_x == 198 or not dog:                   # (the dog curled up on that side has the spot)
                    draw_mug(d, ix - 13, GROUND, breathe)
            if corner == "pile":                              # uncommitted work, piling up beside it
                draw_paper_pile(d, 216, view["pile"], i)
            if dog and not lim:                               # curled up beside it, head towards it
                draw_dog(d, dog_x, GROUND, dog, "curl", -1 if dog_x == 198 else 1, breathe=breathe,
                         wag=i if peek or stretch else 0)
            if peek or stretch or (drawing.flash is not None and 0 <= i - drawing.flash < len(SCARE)):
                return                                      # no z's while peeking, stretching or startled
            for k in range(3):
                p = ((i + k * 8 * slow) % (24 * slow)) / (24 * slow)
                zx = ix + 14 * S - 6 + int(p * 26) if not lim else ix + 5 * S + int(p * 8)   # by the wall: straight up
                zy = base_y + 10 - int(p * 24)
                d.text((zx, zy), "z", fill=DIM if p > 0.6 else CREAM, font=font(9 + int(p * 8)), anchor="mm")
        frames.append((f, 100 if busy else 250))   # slow, sleepy (rain needs 10 fps)
    return frames


def take_a_break(st):
    """Every 30 min of nonstop work: a stretch, a lean each way, a couple of squats, and a glass of water."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c - 16, st.ground
    frames = []
    for i in range(32):
        part, k = divmod(i, 8)
        if part == 0:                                     # reach up tall
            dx, sq, look, arms, eyes = 0, (-1, -2, -3, -3, -3, -2, -1, 0)[k], 0, "up", "closed" if 1 < k < 6 else "open"
        elif part == 1:                                   # lean left...
            dx, sq, look, arms, eyes = -(0, 2, 4, 4, 4, 4, 2, 0)[k], 0, -1, "up", "happy"
        elif part == 2:                                   # ...and right
            dx, sq, look, arms, eyes = (0, 2, 4, 4, 4, 4, 2, 0)[k], 0, 1, "up", "happy"
        else:                                             # two squats
            dx, sq, look, arms, eyes = 0, (0, 4, 7, 4, 0, 4, 7, 4)[k], 0, "half", "open"

        def f(d, i=i, dx=dx, sq=sq, look=look, arms=arms, eyes=eyes):
            ground(d)
            mascot(d, mx_c + dx, base_y, squish=sq, look=look, arms=arms, eyes=eyes)
            bx, by = mx_c + 14 * S + 14, base_y - 10            # a thought bubble with a glass of water in it
            d.rounded_rectangle([bx, by, bx + 30, by + 32], 7, fill=CREAM)
            d.polygon([(bx + 4, by + 26), (bx - 6, by + 38), (bx + 12, by + 30)], fill=CREAM)
            gx, gy = bx + 8, by + 6
            d.polygon([(gx, gy), (gx + 14, gy), (gx + 12, gy + 20), (gx + 2, gy + 20)], fill=(205, 210, 215))
            lvl = 8 + (i // 4) % 2                                  # the water sloshes a little
            d.polygon([(gx + 1, gy + lvl), (gx + 13, gy + lvl), (gx + 11, gy + 19), (gx + 3, gy + 19)], fill=BLUE)
            d.rectangle([gx + 3, gy + 2, gx + 4, gy + 15], fill=(240, 242, 245))          # a glint
        frames.append((f, 120))
    return frames


def friday_push(st):
    """Pushed on a Friday afternoon: sweat, shake, check the calendar... it's probably fine."""
    mascot, base_y, mx_c, ground = st.mascot, st.base_y, st.mx_c - 18, st.ground
    frames = []
    hops = [0] * 14 + [0, 4, 7, 8, 7, 4, 0, 0]
    for i in range(22):
        h, sq = hops[i], hop_squish(hops, i) if i >= 14 else 0

        def f(d, i=i, h=h, sq=sq):
            ground(d)
            draw_shadow(d, mx_c + 7 * S, h)
            cx, cy = mx_c + 14 * S + 16, base_y - 8                    # the calendar: FRI, in red
            d.rounded_rectangle([cx, cy, cx + 34, cy + 34], 4, fill=CREAM)
            d.rectangle([cx, cy, cx + 34, cy + 9], fill=RED)
            for rx in (cx + 8, cx + 25):
                d.rectangle([rx, cy - 3, rx + 1, cy + 2], fill=DIM)
            d.text((cx + 17, cy + 22), "FRI", fill=BG, font=font(13), anchor="mm")
            if i < 10:                                              # oh no: shaking, sweating, eyes on the date
                shake = 1 if i % 2 else -1
                mascot(d, mx_c + shake, base_y, eyes="worried", look=1, arms="half" if i % 4 < 2 else "down")
                for k, (sx, sy) in enumerate(((mx_c + 2, base_y + 4), (mx_c + 14 * S - 2, base_y + 2))):
                    dy = ((i + k * 3) * 4) % 16
                    d.rectangle([sx, sy + dy, sx + 3, sy + dy + 5], fill=BLUE)
                if i < 4:
                    d.text((cx + 40, cy + 2), "!", fill=YELLOW, font=font(16), anchor="mm")
            elif i < 14:                                            # a deep breath...
                mascot(d, mx_c, base_y, eyes="closed", squish=(-1, -2, -2, -1)[i - 10])
            else:                                                   # ...it's fine. It's fine!
                mascot(d, mx_c, base_y - h, eyes="happy", arms="up" if h else "down", squish=sq)
        frames.append((f, 110))
    return frames


def recap(st):
    """The end of the day, the first nap after 18:00: a little card with what got done today."""
    view, mascot, base_y, ground = st.view, st.mascot, st.base_y, st.ground
    r = view.get("recap") or {}
    ix = 144
    rows = [(GREEN, f"{r.get('commits', 0)} commit{'s' * (r.get('commits', 0) != 1)}"),
            (YELLOW, f"{r.get('tools', 0)} tools"),
            (BLUE, f"{r.get('time') or '-'} active"),
            (ORANGE, f"{r.get('sessions', 0)} session{'s' * (r.get('sessions', 0) != 1)}")]
    title = "TODAY"
    if r.get("week"):                                     # Friday: the week instead
        title = "THIS WEEK"
        rows = [(BLUE, f"{r.get('time') or '-'} active"),
                (GREEN, f"{r.get('commits', 0)} commit{'s' * (r.get('commits', 0) != 1)}"),
                (YELLOW, f"Busiest: {r['busiest'][:3]}" if r.get("busiest") else f"{r.get('sessions', 0)} sessions"),
                (ORANGE, f"Limit: {r['limit']}%" if r.get("limit") is not None else f"{r.get('sessions', 0)} sessions")]
    frames = []
    for i in range(24):
        def f(d, i=i):
            ground(d)
            d.text((12, SCENE_Y + 6), title, fill=DIM, font=font(11), anchor="lm")
            for k, (c, text) in enumerate(rows):
                y = SCENE_Y + 21 + k * 15
                d.rectangle([12, y - 3, 17, y + 2], fill=c)
                d.text((25, y), text, fill=CREAM, font=font(13), anchor="lm")
            proud = (i // 6) % 4 == 1
            mascot(d, ix, base_y, sit=True, eyes="happy" if i % 12 < 9 else "closed", arms="up" if proud else "down")
            for k, (sx, sy) in enumerate(((ix + 4, base_y - 2), (ix + 14 * S + 6, base_y + 2), (ix + 70, base_y - 8))):
                if (i + k * 4) % 12 < 6:
                    spark(d, sx, sy, 5, YELLOW, 1)
        frames.append((f, 150))
    return frames


# Scenes by state. The rest are decided in scene_frames: hitting a limit (until it naps against the wall),
# an easter egg's own scene, listening to music, and napping.
SCENES = {"working": working, "thinking": thinking, "needs_you": needs_you, "done": done, "party": party,
          "bug": bug, "compacting": compacting, "tableflip": tableflip, "rainstart": weather_turned,
          "snowstart": weather_turned, "passed": tests_passed, "comeback": tests_passed, "fresh": fresh,
          "stretch": take_a_break, "friday": friday_push, "recap": recap,
          "ci_passed": tests_passed, "ci_failed": bug}


def scene_frames(view):
    """The animation for a view: [(draw_fn(d), duration_ms), ...], one per frame."""
    st = Stage(view)
    state = view["state"]
    if state in SCENES:
        return SCENES[state](st)
    if state == "limited" and not view.get("napping"):
        return hit_the_wall(st)
    if state == "idle" and view.get("egg") in EGGS:
        return EGGS[view["egg"]].idle(st)               # an easter egg's own scene (buddy/eggs/)
    if state == "idle" and view.get("music"):
        return listening(st)
    return napping(st)                                  # idle, or napping against the wall it hit
